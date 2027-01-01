"""Warteschlange und Abarbeiter für Simulationsläufe.

Ersetzt Startskripte je Batch und Lauf, die Rechnersperre und die Reservierungstabelle.

Ablage im Ordner warteschlange neben KC_BATCHES (standardmäßig unter KC_DATEN):
  <nr>_<fall>.json   ein Eintrag je wartendem oder laufendem Lauf; die Reihenfolge ist der Dateiname
  protokoll.jsonl    eine Zeile je Schritt: Zeit (UTC), Fall, Schlüssel und Parameter (Befehle wörtlich);
                     angezeigt über das Sprachmodul in der gewählten Sprache (Prüfbogen 9, Abschnitt E)
  .abarbeiter.lock   höchstens ein Abarbeiter je Datenordner

Je Lauf <job>/status.json: der einzige Prozesszustand (queued, building, running, done, failed,
cancelled, saved) mit Schritt, Gründen als Meldungscodes (reasons, message), Prozess und reservierten Kernen und RAM. FERTIG und ABGEBROCHEN bleiben
als Ergebnismarker für die Leser der Ergebnisse (ablegen, bericht, schnitte, Projektwerkzeuge).

Zulassung nach klimacheck_core.ressourcen: physische Kerne und real verfügbarer RAM, rechnerabhängig;
mehrere Läufe laufen gleichzeitig, wenn Kerne und RAM reichen. Die Reihenfolge ist streng: ein Lauf,
der noch nicht passt, hält die späteren an. Manuell freigegebene Läufe kommen zuerst und zählen
anschließend als belegt.

  python3 -m klimacheck_web.warteschlange [--sprache en] liste | abarbeiten | durchgang
  python3 -m klimacheck_web.warteschlange einreihen|entfernen|abbrechen|vorn <fall>
  python3 -m klimacheck_web.warteschlange anhalten|fortsetzen|sichern|weiterrechnen <fall>

LES-Läufe rechnen in Teilen mit Sicherungspunkten (klimacheck_web.palmteile): „sichern“ beendet einen Lauf nach
einer Sicherung und gibt Kerne und RAM frei (Zustand saved), „weiterrechnen“ reiht ihn ab der letzten Sicherung
wieder ein; das geht auch nach Abbruch oder Absturz, solange eine Sicherung vorhanden ist.

Die Kommandozeile liest die Umgebungsdatei selbst (umgebung_laden), wie web/starten.sh; sie meldet bei
jedem Aufruf, woher die Pfade stammen (--sprache de|en). Überblick mit Diagramm: docs/laufverwaltung.md.
"""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shlex
import signal
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_core import laufkennung  # noqa: E402
from klimacheck_core import ressourcen as rs  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

from . import palmteile, sprachmodul, wiederanlauf  # noqa: E402

WEB = Path(__file__).resolve().parents[1]
WARTEND = "queued"
AKTIV = ("building", "running")
ENDE = ("done", "failed", "cancelled", "saved")   # saved: auf Wunsch gesichert, Fortsetzung über die Warteschlange
_KINDER: dict[int, subprocess.Popen] = {}      # vom Abarbeiter gestartete Laufprozesse (zum Einsammeln)


def jetzt() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ordner(k) -> Path:
    return Path(k.batches).parent / "warteschlange"


def _atomar(pfad: Path, daten: dict) -> None:
    wiederanlauf.json_sichern(pfad, daten)


@contextmanager
def _warteschlangensperre(k):
    """Dateisperre für Änderungen durch Webserver, CLI und Laufprozesse."""
    o = ordner(k)
    o.mkdir(parents=True, exist_ok=True)
    with (o / ".warteschlange.lock").open("a") as s:
        fcntl.flock(s, fcntl.LOCK_EX)
        yield


@contextmanager
def _statussperre(job: Path):
    with (job / ".status.lock").open("a") as s:
        fcntl.flock(s, fcntl.LOCK_EX)
        yield


def status(job: Path) -> dict | None:
    try:
        d = json.loads((job / "status.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return d if isinstance(d, dict) and d.get("zustand") else None


def status_setzen(job: Path, **felder) -> dict:
    with _statussperre(job):
        d = status(job) or {}
        d.update(felder, geaendert=jetzt())
        _atomar(job / "status.json", d)
    return d


def protokoll(k, fall: str, code: str, **params) -> None:
    """Ein Protokolleintrag als Schlüssel und Parameter (log.queue.*); Text erst beim Anzeigen."""
    o = ordner(k)
    o.mkdir(parents=True, exist_ok=True)
    eintrag = {"zeit": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "fall": fall, "code": code,
               "params": params}
    with (o / "protokoll.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(eintrag, ensure_ascii=False) + "\n")


def protokolltext(e: dict, sprache: str = "de") -> str:
    from . import sprachmodul
    params = dict(e.get("params") or {})
    for name, wert in list(params.items()):                  # verschachtelte Meldungen (reason) und Schrittnamen
        if isinstance(wert, dict) and "code" in wert:
            params[name] = sprachmodul.meldungstext(wert["code"], wert.get("params") or {}, sprache)
        elif name == "step":
            params[name] = sprachmodul.text(f"log.queue.step.{wert}", sprache=sprache)
    return f"{e.get('zeit', '')}  " + sprachmodul.text(e["code"], params, sprache)


def protokoll_ende(k, faelle=None, zeilen: int = 30, sprache: str = "de") -> list[str]:
    p = ordner(k) / "protokoll.jsonl"
    if not p.exists():
        return []
    aus = []
    for z in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            e = json.loads(z)
        except ValueError:
            continue
        if faelle is None or e.get("fall") in faelle:
            aus.append(e)
    return [protokolltext(e, sprache) for e in aus[-zeilen:]]


def eintraege(k) -> list[dict]:
    aus = []
    for p in sorted(ordner(k).glob("*.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and isinstance(d.get("fall"), str):
            aus.append(dict(d, _datei=p))
    return aus


def eintrag(k, fall: str) -> dict | None:
    return next((e for e in eintraege(k) if e["fall"] == fall), None)


def lebt(st: dict | None) -> bool:
    # PID und Prozessstart können nach einem Rechnerneustart erneut vorkommen.
    if st and st.get("systemstart"):
        boot = wiederanlauf.systemstart()
        if boot and boot != st["systemstart"]:
            return False
    return bool(st and st.get("pid") and st.get("pid_start") is not None
                and rs.prozesskennung(st["pid"]) == st["pid_start"])


def _wartehinweis(override=False) -> dict:
    if override:
        return Meldung("msg.run.override_pending", "Admin-Start ohne CPU-/RAM-Prüfung vorgemerkt").objekt()
    return Meldung("msg.run.waiting_for_check", "Warte auf Ressourcenprüfung").objekt()


def sicherung_pruefen(k, fall: str, verwerfen: bool = False) -> None:
    """Ein Start von vorn löscht die Sicherungsdaten (palmteile._altlasten_bereinigen). Hat der Fall Sicherungsdaten,
    lehnen alle Startwege ohne ausdrückliche Bestätigung ab (creu 24.12.2026): Oberfläche, Batch, Kommandozeile."""
    from .speicher import modellstunden
    job = Path(k.jobs) / fall
    if verwerfen or not palmteile.sicherungen(job, fall):
        return
    stand = (status(job) or {}).get("sicherung") or {}
    zeit, ende = stand.get("modellzeit_s"), stand.get("endzeit_s")
    if isinstance(zeit, (int, float)) and isinstance(ende, (int, float)):
        raise Meldung("msg.run.restart_discards_backup",
                      f"{fall}: Sicherung bei {modellstunden(zeit)} von {modellstunden(ende)} Modellstunden; "
                      "„Neu starten“ würde sie löschen. Weiter mit „Ab Sicherung weiterrechnen“",
                      case_id=fall, model_time=modellstunden(zeit), end_time=modellstunden(ende))
    raise Meldung("msg.run.restart_discards_backup_time_unknown",
                  f"{fall}: Sicherungsdaten vorhanden; „Neu starten“ würde sie löschen. Weiter mit „Ab Sicherung "
                  "weiterrechnen“", case_id=fall)


def einreihen(k, fall: str, *, batch: str | None = None, bauen: list[str] | None = None,
              ressourcen_override: bool = False, fortsetzen: bool = False,
              sicherung_verwerfen: bool = False) -> dict:
    with _warteschlangensperre(k):
        job = Path(k.jobs) / fall
        if not job.is_dir():
            raise Meldung("msg.run.case_unknown", f"Fall {fall!r} unbekannt", case_id=fall)
        if eintrag(k, fall):
            raise Meldung("msg.run.already_queued", f"Fall {fall!r} steht bereits in der Warteschlange", case_id=fall)
        st = status(job)
        if lebt(st):
            raise Meldung("msg.run.case_running_or_done", f"Fall {fall!r} läuft bereits oder ist fertig", case_id=fall)
        if (job / "FERTIG").exists():
            raise Meldung("msg.case_recipe.run_finished_unchanged",
                          "Abgeschlossener Lauf bleibt unverändert; für eine neue Rechnung eine Kopie verwenden")
        if fortsetzen and not palmteile.sicherungen(job, fall):
            raise Meldung("msg.run.no_restart_data", f"Fall {fall!r}: keine Sicherung zum Fortsetzen", case_id=fall)
        o = ordner(k)
        d = {"fall": fall, "batch": batch, "bauen": bauen, "eingereiht": jetzt(),
             "sprache": sprachmodul.startsprache()}                  # Logs in der Sprache der startenden Person
        if ressourcen_override:
            d["ressourcen_override"] = True
        if fortsetzen:
            d["fortsetzen"] = True
        elif sicherung_verwerfen and palmteile.sicherungen(job, fall):
            d["sicherung_verwerfen"] = True              # bestätigt (sicherung_pruefen); palmteile löscht nur damit
        _atomar(o / f"{time.time_ns():020d}_{fall}.json", d)
        status_setzen(job, zustand=WARTEND, schritt=None, reasons=[], batch=batch, eingereiht=d["eingereiht"],
                      message=_wartehinweis(ressourcen_override), pausiert=False,
                      pid=None, pid_start=None, gestartet=None, beendet=None)
        if ressourcen_override:
            protokoll(k, fall, "log.queue.override_requested", case_id=fall)
        if fortsetzen:
            protokoll(k, fall, "log.queue.queued_resume", case_id=fall,
                      model_time_s=((st or {}).get("sicherung") or {}).get("modellzeit_s"))
        elif batch:
            protokoll(k, fall, "log.queue.queued_batch", case_id=fall, batch_id=batch)
        else:
            protokoll(k, fall, "log.queue.queued", case_id=fall)
        return d


def _abschliessen(k, e: dict, zustand: str, grund: Meldung | None) -> None:
    """grund: Meldung mit Code (Prüfbogen 9) oder None bei Erfolg."""
    job = Path(k.jobs) / e["fall"]
    if job.is_dir():
        status_setzen(job, zustand=zustand, message=grund.objekt() if grund else None, reasons=[], schritt=None,
                      beendet=jetzt())
    Path(e["_datei"]).unlink(missing_ok=True)
    if zustand == "done":
        protokoll(k, e["fall"], "log.queue.done", case_id=e["fall"])
    elif zustand == "saved":
        protokoll(k, e["fall"], "log.queue.saved", case_id=e["fall"],
                  model_time_s=((status(job) or {}).get("sicherung") or {}).get("modellzeit_s"))
    else:
        protokoll(k, e["fall"], "log.queue.ended", case_id=e["fall"], reason=grund.objekt() if grund else None)


def _entfernen(k, e: dict) -> None:
    fall = e["fall"]
    if (status(Path(k.jobs) / fall) or {}).get("zustand") in AKTIV:
        raise Meldung("msg.run.running_cancel_instead", f"Fall {fall!r} läuft; abbrechen statt entfernen", case_id=fall)
    _abschliessen(k, e, "cancelled", Meldung("msg.run.removed_from_queue", "Aus der Warteschlange genommen"))


def entfernen(k, fall: str) -> None:
    with _warteschlangensperre(k):
        e = eintrag(k, fall)
        if e is None:
            raise Meldung("msg.run.not_queued", f"Fall {fall!r} steht nicht in der Warteschlange", case_id=fall)
        _entfernen(k, e)


def abbrechen(k, fall: str) -> None:
    job = Path(k.jobs) / fall
    with _warteschlangensperre(k):
        st = status(job)
        e = eintrag(k, fall)
        if st and st["zustand"] in AKTIV and lebt(st):
            grund = Meldung("msg.run.cancelled_by_hand", "Von Hand abgebrochen")
            status_setzen(job, zustand="cancelled", message=grund.objekt(), beendet=jetzt(), angehalten=None)
            _sitzung_beenden(st["pid"])
            if e:
                Path(e["_datei"]).unlink(missing_ok=True)
            protokoll(k, fall, "log.queue.ended", case_id=fall, reason=grund.objekt())
        elif e:
            _entfernen(k, e)
        else:
            raise Meldung("msg.run.not_queued_or_running", f"Fall {fall!r} wartet nicht und läuft nicht", case_id=fall)


def _sitzung_signal(pid: int, sig: int, proc: Path = Path("/proc")) -> None:
    """Signal an alle Prozesse der Sitzung des Laufprozesses (start_new_session): mpirun setzt die PALM-Ränge in
    eigene Prozessgruppen, ein killpg erreichte sie nicht direkt."""
    for p, _gruppe, sitzung in rs._prozesse(proc):
        if sitzung == pid:
            try:
                os.kill(int(p.name), sig)
            except ProcessLookupError:
                pass


def _sitzung_beenden(pid: int, proc: Path = Path("/proc")) -> None:
    """SIGTERM an die ganze Sitzung; danach SIGCONT, damit auch angehaltene Prozesse das Signal erhalten."""
    _sitzung_signal(pid, signal.SIGTERM, proc)
    _sitzung_signal(pid, signal.SIGCONT, proc)


def anhalten(k, fall: str, angehalten: bool, proc: Path = Path("/proc")) -> dict:
    """Laufenden Lauf schlafen legen (SIGSTOP an die ganze Sitzung) oder fortsetzen (SIGCONT).

    Alle Prozesse der Sitzung (Laufprozess, palmrun, mpirun, PALM-Ränge) werden gemeinsam angehalten; würden nur
    einige Ränge angehalten, warteten die übrigen aktiv und belegten die Kerne. Kerne und Arbeitsspeicher bleiben
    für die Warteschlange reserviert (Festlegung 06.12.2026): der Speicher des angehaltenen Laufs bleibt belegt.
    Die Wanduhr-Grenze von PALM (check_for_restart.f90, local_tremain.f90) zählt die Pause mit, liegt bei interaktiven
    Läufen aber bei 10 000 000 s (palmrun: cputime); die gemessene Laufzeit in MONITORING enthält die Pause."""
    job = Path(k.jobs) / fall
    with _warteschlangensperre(k):
        st = status(job)
        if not (st and st["zustand"] in AKTIV and lebt(st)):
            raise Meldung("msg.run.not_running", f"Fall {fall!r} läuft nicht", case_id=fall)
        if bool(st.get("angehalten")) == angehalten:
            return st
        if angehalten:
            _sitzung_signal(st["pid"], signal.SIGSTOP, proc)
            st = status_setzen(job, angehalten=jetzt())
            protokoll(k, fall, "log.queue.suspended", case_id=fall)
        else:
            _sitzung_signal(st["pid"], signal.SIGCONT, proc)
            seit = datetime.fromisoformat(st["angehalten"])
            pause = max(0.0, (datetime.now(timezone.utc) - seit).total_seconds())
            st = status_setzen(job, angehalten=None, pausen_s=round(float(st.get("pausen_s") or 0.0) + pause, 1))
            protokoll(k, fall, "log.queue.continued", case_id=fall)
        return st


def sichern(k, fall: str, proc: Path = Path("/proc")) -> dict:
    """Laufende LES nach einer Sicherung beenden (palmteile: DO_STOP_NOW, Restart-Daten); Kerne und RAM werden frei.

    Anders als anhalten() endet der Prozess; der Lauf steht danach im Zustand saved und wird mit weiterrechnen()
    ab der Sicherung wieder eingereiht. Ein schlafender Lauf wird dafür geweckt."""
    job = Path(k.jobs) / fall
    with _warteschlangensperre(k):
        st = status(job)
        if not (st and st["zustand"] == "running" and lebt(st)):
            raise Meldung("msg.run.not_running", f"Fall {fall!r} läuft nicht", case_id=fall)
        fj = job / f"{fall}_fall.json"
        if not fj.exists() or json.loads(fj.read_text(encoding="utf-8")).get("modus") != "les":
            raise Meldung("msg.run.save_les_only", "Sichern ist nur für LES-Läufe möglich", case_id=fall)
        if st.get("teile") is not True:              # vor dem 06.12.2026 gestartet: ohne Restart-Ausgabe
            raise Meldung("msg.run.save_not_possible",
                          "Lauf wurde ohne Sicherungspunkte gestartet; Sichern nicht möglich", case_id=fall)
        (job / palmteile.SICHERN).touch()
        if st.get("angehalten"):
            _sitzung_signal(st["pid"], signal.SIGCONT, proc)
            seit = datetime.fromisoformat(st["angehalten"])
            pause = max(0.0, (datetime.now(timezone.utc) - seit).total_seconds())
            status_setzen(job, angehalten=None, pausen_s=round(float(st.get("pausen_s") or 0.0) + pause, 1))
        st = status_setzen(job, sichern_angefordert=jetzt())
        protokoll(k, fall, "log.queue.save_requested", case_id=fall)
        return st


def weiterrechnen(k, fall: str) -> dict:
    """Lauf ab der letzten Sicherung wieder einreihen (nach sichern, Abbruch oder Absturz)."""
    return einreihen(k, fall, fortsetzen=True)


def _wartender_eintrag(k, fall: str, alle: list[dict]) -> dict:
    job = Path(k.jobs) / fall
    e = next((x for x in alle if x["fall"] == fall), None)
    if e is None or not job.is_dir() or (status(job) or {}).get("zustand") != WARTEND:
        raise Meldung("msg.run.not_queued", f"Fall {fall!r} steht nicht in der Warteschlange", case_id=fall)
    return e


def override_wartend(k, fall: str) -> None:
    with _warteschlangensperre(k):
        e = _wartender_eintrag(k, fall, eintraege(k))
        if e.get("ressourcen_override") is True:
            return
        datei = e.pop("_datei")
        e.pop("pausiert", None)
        e["ressourcen_override"] = True
        _atomar(datei, e)
        status_setzen(Path(k.jobs) / fall, reasons=[], message=_wartehinweis(True), pausiert=False)
        protokoll(k, fall, "log.queue.override_requested", case_id=fall)


def pausieren(k, fall: str, pausiert: bool) -> None:
    with _warteschlangensperre(k):
        e = _wartender_eintrag(k, fall, eintraege(k))
        if (e.get("pausiert") is True) == pausiert:
            return
        datei = e.pop("_datei")
        e.pop("ressourcen_override", None)
        e["pausiert"] = pausiert
        _atomar(datei, e)
        hinweis = (Meldung("msg.run.queue_paused", "Warteschlangeneintrag pausiert").objekt()
                   if pausiert else _wartehinweis())
        status_setzen(Path(k.jobs) / fall, reasons=[], message=hinweis, pausiert=pausiert)
        protokoll(k, fall, "log.queue.paused" if pausiert else "log.queue.resumed", case_id=fall)


def verschieben(k, fall: str, *, vorn: bool) -> None:
    with _warteschlangensperre(k):
        alle = eintraege(k)
        e = _wartender_eintrag(k, fall, alle)
        grenze = alle[0 if vorn else -1]["_datei"]
        if e["_datei"] == grenze:
            return
        rang = int(grenze.name.split("_", 1)[0]) + (-1 if vorn else 1)
        e["_datei"].rename(ordner(k) / f"{rang:020d}_{fall}.json")
        protokoll(k, fall, "log.queue.moved_up" if vorn else "log.queue.moved_back", case_id=fall)


def nach_vorn(k, fall: str) -> None:
    verschieben(k, fall, vorn=True)


def _bedarf(k, fall: str) -> tuple[int, rs.Grenzen]:
    from dataclasses import replace
    from .batch import fall_konfig
    job = Path(k.jobs) / fall
    kerne = rs.kernanforderung(fall_konfig(k, fall, job, start_erforderlich=False).palmrun_optionen)
    g = rs.Grenzen.umgebung()
    meta = job / f"{fall}_fall.json"
    if meta.exists():
        m = json.loads(meta.read_text(encoding="utf-8"))
        if m.get("zellen"):
            g = replace(g, ram_lauf=rs.speicherbedarf(m, kerne)["bytes"])
    return kerne, g


def _starten(k, e: dict, kerne: int, ram: int, reserve: int) -> dict:
    fall = e["fall"]
    job = Path(k.jobs) / fall
    umgebung = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1", MKL_NUM_THREADS="1",
                    KC_DATEN=str(k.daten), KC_PAKETE=str(k.pakete), KC_SZENARIEN=str(k.szenarien),
                    KC_PROTOKOLL=str(k.protokoll), KC_JOBS=str(k.jobs), KC_BATCHES=str(k.batches))
    umgebung = sprachmodul.mit_sprache(umgebung, e.get("sprache"))   # Fallbau, Lauf, Ablage erben KC_SPRACHE
    from dataclasses import asdict
    konfig = job / ".lauf_konfig.json"                              # dieselbe Konfiguration im Laufprozess
    _atomar(konfig, {n: str(v) for n, v in asdict(k).items()})
    with (job / "lauf.log").open("a") as log:
        log.write(laufkennung.kopf(job, fall))                     # Parameter des Laufs vorweg (creu 29.12.2026)
        log.flush()
        p = subprocess.Popen([sys.executable, "-m", "klimacheck_web.warteschlange", "lauf", fall, "--konfig",
                              str(konfig)], cwd=WEB,
                             stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=umgebung)
    _KINDER[p.pid] = p
    status_setzen(job, zustand="building", schritt=None, reasons=[], message=None, pid=p.pid,
                  pid_start=rs.prozesskennung(p.pid), kerne=kerne, ram=ram, reserve=reserve, gestartet=jetzt(),
                  systemstart=wiederanlauf.systemstart())
    protokoll(k, fall, "log.queue.started", case_id=fall, pid=p.pid, cores=kerne, ram_gib=round(ram / rs.GIB, 1))
    return {"id": fall, "gruppe": p.pid, "kerne": kerne, "ram": ram, "reserve": reserve}


def durchgang(k, proc: Path = Path("/proc")) -> None:
    """Einmal prüfen: beendete Läufe abschließen, dann in Reihenfolge starten, solange Kerne und RAM reichen."""
    with _warteschlangensperre(k):
        boot = wiederanlauf.systemstart(proc)
        for pid, p in list(_KINDER.items()):
            if p.poll() is not None:
                del _KINDER[pid]
        belegt, wartend = [], []
        gesehen = set()
        for e in eintraege(k):
            fall = e["fall"]
            if fall in gesehen:
                Path(e["_datei"]).unlink(missing_ok=True)
                continue
            gesehen.add(fall)
            job = Path(k.jobs) / fall
            st = status(job) or {}
            if not job.is_dir() or st.get("zustand") in ENDE:
                Path(e["_datei"]).unlink(missing_ok=True)
            elif st.get("zustand") in AKTIV:
                if lebt(st):
                    if boot and not st.get("systemstart"):
                        status_setzen(job, systemstart=boot)
                    belegt.append({"id": e["fall"], "gruppe": st["pid"], "kerne": st.get("kerne", 0),
                                   "ram": st.get("ram", 0), "reserve": st.get("reserve", 0)})
                elif (job / "FERTIG").exists():
                    _abschliessen(k, e, "done", None)
                elif (job / "GESICHERT").exists():
                    _abschliessen(k, e, "saved", Meldung("msg.run.saved", "Gesichert; Fortsetzung ab der Sicherung möglich"))
                elif (boot and st.get("systemstart") and st["systemstart"] != boot
                      and st.get("teile") is True and not st.get("angehalten")
                      and not st.get("sichern_angefordert") and not e.get("pausiert")
                      and not (job / palmteile.SICHERN).exists()
                      and (stand := (wiederanlauf.lesen(job, fall)
                                     or wiederanlauf.palm_fertig(job, fall))) is not None):
                    # Den Eintrag behalten und über die reguläre Ressourcenprüfung wieder starten.
                    e["fortsetzen"] = True
                    e.pop("sicherung_verwerfen", None)
                    _atomar(e["_datei"], {n: v for n, v in e.items() if n != "_datei"})
                    status_setzen(job, zustand=WARTEND, schritt=None, reasons=[], message=_wartehinweis(),
                                  pid=None, pid_start=None, beendet=None,
                                  sicherung=None if stand.get("palm_fertig") else stand,
                                  wiederaufnahme_nach_systemstart=boot)
                    if stand.get("palm_fertig"):
                        protokoll(k, fall, "log.queue.boot_finish", case_id=fall)
                    else:
                        protokoll(k, fall, "log.queue.boot_resume", case_id=fall,
                                  model_time_s=stand["modellzeit_s"])
                    wartend.append(e)
                else:
                    _abschliessen(k, e, "failed", Meldung("msg.run.process_ended_unfinished",
                                                          "Laufprozess endete ohne Abschluss", log_file="lauf.log"))
            elif e.get("pausiert") is not True:
                wartend.append(e)
        for e in sorted(wartend, key=lambda e: e.get("ressourcen_override") is not True):
            job = Path(k.jobs) / e["fall"]
            override = e.get("ressourcen_override") is True
            try:
                kerne, g = _bedarf(k, e["fall"])
                if not override:
                    info = rs.zulassung(rs.momentaufnahme(belegt, g, proc), g, kerne)
            except Meldung as x:                                        # nie erfüllbar oder ungültige Angaben
                _abschliessen(k, e, "failed", x)
                continue
            except (ValueError, OSError, KeyError) as x:
                _abschliessen(k, e, "failed", rs.ressourcenfehler("Ungültige Ressourcenangaben", repr(x)))
                continue
            if not override and not info["startbar"]:
                if (status(job) or {}).get("reasons") != info["reasons"]:
                    status_setzen(job, reasons=info["reasons"], message=None)
                break                                                   # strenge Reihenfolge
            belegt.append(_starten(k, e, kerne, g.ram_lauf, g.ram_reserve if override else info["ram_reserve"]))


def _rezeptbau(k, fall: str) -> list[str]:
    from .speicher import FALL_BAUEN
    p = Path(k.jobs) / fall / f"{fall}_rezept.json"
    if not p.exists():
        raise Meldung("msg.run.case_not_built", f"Fall {fall!r} nicht gebaut", case_id=fall)
    return [k.python, str(FALL_BAUEN), "--rezept", str(p), "--rezept-sha256", hashlib.sha256(p.read_bytes()).hexdigest()]


def _abbruchgrund(job: Path) -> Meldung:
    log = job / "palmrun.log"
    if log.exists():
        import re
        m = re.search(r"[A-Za-z0-9_]+\.f90:[0-9]+", log.read_text(errors="replace"))
        return (Meldung("msg.run.palm_aborted_at", f"PALM abgebrochen ({m.group(0)})", source_location=m.group(0))
                if m else Meldung("msg.run.palm_aborted", "PALM abgebrochen"))
    if (job / "pmeteo.log").exists():
        return Meldung("msg.run.pmeteo_failed", "pmeteo oder Strahlung fehlgeschlagen")
    return Meldung("msg.run.process_ended_unfinished", "Laufprozess endete ohne Abschluss", log_file="lauf.log")


def lauf(k, fall: str) -> int:
    """Ein Lauf im eigenen Prozess: Fall bauen (falls nötig), pmeteo, PALM, Ergebnisse ablegen."""
    from .batch import fall_konfig, lauf_befehle, lauf_block
    job = Path(k.jobs) / fall
    # Der Abarbeiter hält die Sperre, bis er PID und Startzeit gespeichert hat.
    with _warteschlangensperre(k):
        e = eintrag(k, fall)
        if e is None or (status(job) or {}).get("zustand") in ENDE:
            return 1

    def ende(zustand, grund=None):
        with _warteschlangensperre(k):
            aktuell = eintrag(k, fall)
            if aktuell is None or (status(job) or {}).get("zustand") == "cancelled":
                return 1
            if zustand not in ("done", "saved"):
                (job / "ABGEBROCHEN").touch(exist_ok=True)
            _abschliessen(k, aktuell, zustand, grund)
            return 0 if zustand == "done" else 1

    fortsetzen = e.get("fortsetzen") is True
    verwerfen = not fortsetzen and e.get("sicherung_verwerfen") is True
    try:
        if not fortsetzen and not (job / f"{fall}_fall.json").exists():
            with _warteschlangensperre(k):
                if (status(job) or {}).get("zustand") == "cancelled":
                    return 1
                befehl = e.get("bauen") or _rezeptbau(k, fall)
                status_setzen(job, zustand="building", schritt="build")
                protokoll(k, fall, "log.queue.step", case_id=fall, step="build", command=shlex.join(befehl))
                with (job / "fall_bauen.log").open("w") as log:
                    log.write(laufkennung.kopf(job, fall))          # Parameter des Laufs vorweg (creu 29.12.2026)
                    log.flush()
                    prozess = subprocess.Popen(befehl, stdout=log, stderr=subprocess.STDOUT)
            with prozess:
                rc = prozess.wait()
            if rc:
                from klimacheck_core.meldungen import prozessmeldung
                grund = prozessmeldung((job / "fall_bauen.log").read_text(encoding="utf-8", errors="replace"))
                return ende("failed", grund or Meldung("msg.case_build.build_failed", "fall_bauen fehlgeschlagen",
                                                       case_id=fall))
        fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
        fk = fall_konfig(k, fall, job, fj.get("fallrezept"))
        pmeteo = fj.get("pmeteo_noetig", True)
        # PALM-Quelltextkorrekturen auf jedem Weg über die Warteschlange (Kommandozeile, Batch, Oberfläche), je
        # fehlender Datei in USER_CODE; eine Meldung (Quelle, Konfiguration) beendet den Lauf vor PALM.
        from klimacheck_core import palm_quelltext
        for n in palm_quelltext.nachtragen(job, fall, fk.palm_arbeit, fk.palmrun_optionen) or []:
            protokoll(k, fall, "log.queue.palm_source_added", case_id=fall, file=n["datei"])
        # PALM-Fassung (creu 25.12.2026): CPU kann die Stufe (Meldung statt SIGILL), Sicherung nur mit derselben
        # Fassung; beim Start von vorn steht sie danach in fall.json palm_fassung
        from klimacheck_core import palm_stufe
        palm_stufe.vor_start(job, fall, fk.palm_arbeit, fk.palmrun_optionen, fortsetzen=fortsetzen)
        with _warteschlangensperre(k):
            if (status(job) or {}).get("zustand") == "cancelled":
                return 1
            for marke in ("FERTIG", "ABGEBROCHEN", "GESICHERT", ".protokolliert"):
                (job / marke).unlink(missing_ok=True)
            skript = job / "ausfuehren.sh"
            skript.write_text("#!/bin/bash\n# vom Abarbeiter erzeugt (klimacheck_web.warteschlange)\n" +
                              lauf_block(fall, job, fk.palm_arbeit, fk.palmrun_optionen, fk.pmeteo_venv, pmeteo,
                                         palmrun=fk.palmrun, fortsetzen=fortsetzen, verwerfen=verwerfen),
                              encoding="utf-8")
            schritt = "palm_resume" if fortsetzen else "pmeteo_palm" if pmeteo else "palm"
            status_setzen(job, zustand="running", schritt=schritt, sichern_angefordert=None, teile=None)
            for b in lauf_befehle(fall, job, fk.palm_arbeit, fk.palmrun_optionen, fk.pmeteo_venv, pmeteo,
                                  palmrun=fk.palmrun, fortsetzen=fortsetzen, verwerfen=verwerfen):
                protokoll(k, fall, "log.queue.step", case_id=fall, step=schritt, command=b)
            prozess = subprocess.Popen(["bash", str(skript)])
        with prozess:
            prozess.wait()
        if (job / "FERTIG").exists():
            return ende("done")
        if (job / "GESICHERT").exists():
            return ende("saved", Meldung("msg.run.saved", "Gesichert; Fortsetzung ab der Sicherung möglich"))
        return ende("failed", _abbruchgrund(job))
    except Meldung as x:
        return ende("failed", x)
    except Exception as x:  # noqa: BLE001 – jeder Fehler beendet nur diesen Lauf; Einzelheiten in lauf.log
        print(f"{type(x).__name__}: {x}", flush=True)
        return ende("failed", Meldung("msg.run.process_ended_unfinished", "Laufprozess endete ohne Abschluss",
                                      log_file="lauf.log"))


STAND_PRUEFEN_S = 300.0                         # Programmstand des Abarbeiters gegen die Dateien (programmstand.py)


def abarbeiten(k, intervall: float = 5.0, stop: threading.Event | None = None, wurzel: Path | None = None) -> bool:
    """Schleife des Abarbeiters; False, wenn schon einer für diesen Datenordner läuft.

    Mit der Sperre schreibt er <warteschlange>/abarbeiter.json (PID, Startkennung, Checkout, Programmstand) und
    vergleicht seinen Stand alle STAND_PRUEFEN_S mit den Dateien; geänderte Dateien meldet er einmal im Protokoll
    (log.queue.old_code) und rechnet weiter (creu 29.12.2026)."""
    from . import programmstand as ps
    o = ordner(k)
    o.mkdir(parents=True, exist_ok=True)
    sperre = (o / ".abarbeiter.lock").open("a+")
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sperre.close()
        return False
    try:
        wurzel = wurzel or ps.WURZEL
        info = {"pid": os.getpid(), "pid_start": rs.prozesskennung(os.getpid()), **ps.stand(wurzel)}
        _atomar(o / ps.DATEI, info)
        naechste, gemeldet = time.monotonic() + STAND_PRUEFEN_S, False
        while not (stop and stop.is_set()):
            try:
                durchgang(k)
            except Exception as x:  # noqa: BLE001 – der Abarbeiter bleibt stehen; Einzelheiten ins Serverprotokoll
                import logging
                logging.getLogger("klimacheck.warteschlange").exception("Fehler im Abarbeiter: %r", x)
                protokoll(k, "-", "log.queue.worker_error")
            if not gemeldet and time.monotonic() >= naechste:
                naechste = time.monotonic() + STAND_PRUEFEN_S
                platte, _ = ps.pruefsumme(wurzel)
                if platte != info["pruefsumme"]:
                    gemeldet = True
                    _atomar(o / ps.DATEI, {**info, "veraltet_seit": jetzt(), "pruefsumme_platte": platte})
                    protokoll(k, "-", "log.queue.old_code", checkout=info["checkout"], code_state=info["code_stand"],
                              started=info["gestartet"])
            if stop:
                stop.wait(intervall)
            else:
                time.sleep(intervall)
    finally:
        sperre.close()
    return True


def im_hintergrund(k) -> threading.Thread:
    t = threading.Thread(target=abarbeiten, args=(k,), daemon=True, name="abarbeiter")
    t.start()
    return t


DOKU = "docs/laufverwaltung.md"


def umgebung_laden(melden: bool = True, sprache: str | None = None) -> dict:
    """Umgebungsdatei wie web/starten.sh lesen (KC_UMGEBUNG, sonst ~/.config/klimacheck/umgebung.sh).

    Werte, die schon in der Umgebung stehen, gewinnen. Gemeldet werden nur Dateiname, Namen der gesetzten
    Variablen und der Ordner der Warteschlange, keine Werte (die Datei enthält auch Zugangsschlüssel)."""
    datei = Path(os.environ.get("KC_UMGEBUNG", "~/.config/klimacheck/umgebung.sh")).expanduser()
    gesetzt = []
    if datei.is_file():
        r = subprocess.run(["bash", "-c", 'set -a; . "$1" >/dev/null 2>&1; env -0', "_", str(datei)],
                           capture_output=True, check=True)
        for eintrag in r.stdout.split(b"\0"):
            name, _, wert = eintrag.decode(errors="replace").partition("=")
            if name.startswith("KC_") and name not in os.environ:
                os.environ[name] = wert
                gesetzt.append(name)
    if melden:
        from . import sprachmodul
        from .speicher import Konfig
        sprache = sprachmodul.kommandozeilensprache(sprache)   # KC_SPRACHE kann aus der Datei kommen
        werte = {"file": str(datei), "queue_dir": str(ordner(Konfig())), "doc": DOKU}
        if datei.is_file():
            print(sprachmodul.text("cli.env.loaded", {**werte, "names": ", ".join(sorted(gesetzt)) or "–"}, sprache),
                  file=sys.stderr)
        else:
            print(sprachmodul.text("cli.env.missing", werte, sprache), file=sys.stderr)
    return {"datei": str(datei), "gesetzt": gesetzt}


def main(argv=None) -> int:
    import argparse
    from . import sprachmodul
    s = sprachmodul.argv_sprache(argv)
    T = lambda k: sprachmodul.text(k, sprache=s)        # noqa: E731
    ap = argparse.ArgumentParser(description=T("cli.help.queue"))
    ap.add_argument("befehl", choices=("liste", "protokoll", "abarbeiten", "durchgang", "lauf", "einreihen",
                                       "entfernen", "abbrechen", "vorn", "anhalten", "fortsetzen", "sichern",
                                       "weiterrechnen"))
    ap.add_argument("fall", nargs="?", help=T("cli.help.case"))
    ap.add_argument("--konfig", type=Path, help=T("cli.help.queue_config"))
    ap.add_argument("-n", type=int, default=30, help=T("cli.help.lines"))
    ap.add_argument("--sicherung-verwerfen", action="store_true", help=T("cli.help.discard_backup"))
    ap.add_argument("--sprache", choices=("de", "en"), help=T("cli.help.language"))
    a = ap.parse_args(argv)
    from dataclasses import fields
    from .speicher import Konfig
    if not a.konfig:
        umgebung_laden(sprache=a.sprache)
    a.sprache = sprachmodul.kommandozeilensprache(a.sprache)
    if a.konfig:
        werte = json.loads(a.konfig.read_text(encoding="utf-8"))
        k = Konfig(**{f.name: (Path(werte[f.name]) if f.type in ("Path", Path) else werte[f.name])
                      for f in fields(Konfig) if f.name in werte})
    else:
        k = Konfig()
    if a.befehl == "liste":
        from . import sprachmodul
        for e in eintraege(k):
            st = status(Path(k.jobs) / e["fall"]) or {}
            print(f"{e['fall']}  {st.get('zustand')}  " + (sprachmodul.wartetext(st, a.sprache) if st.get("zustand") == WARTEND
                  else sprachmodul.text(f"log.queue.step.{st['schritt']}", sprache=a.sprache) if st.get("schritt") else "")
                  + (f"  ({e['batch']})" if e.get("batch") else ""))
        return 0
    if a.befehl == "protokoll":                  # protokoll.jsonl lesbar, optional nur ein Fall
        print("\n".join(protokoll_ende(k, {a.fall} if a.fall else None, a.n, a.sprache)))
        return 0
    if k.rolle != "gesamt":
        from .rechenknoten import nicht_verfuegbar
        m = nicht_verfuegbar()
        print(sprachmodul.meldungstext(m.code, m.params, a.sprache), file=sys.stderr)
        return 1
    if a.befehl == "abarbeiten":
        return 0 if abarbeiten(k) else 1
    if a.befehl == "durchgang":
        durchgang(k)
        return 0
    if not a.fall:
        ap.error(T("cli.help.case_missing"))
    if a.befehl == "lauf":
        return lauf(k, a.fall)
    try:
        if a.befehl == "einreihen":     # Start von vorn: Sicherung nur mit --sicherung-verwerfen löschen
            sicherung_pruefen(k, a.fall, a.sicherung_verwerfen)
            einreihen(k, a.fall, sicherung_verwerfen=a.sicherung_verwerfen)
            return 0
        {"einreihen": einreihen, "entfernen": entfernen, "abbrechen": abbrechen, "vorn": nach_vorn,
         "anhalten": lambda k, f: anhalten(k, f, True),
         "fortsetzen": lambda k, f: anhalten(k, f, False),
         "sichern": sichern, "weiterrechnen": weiterrechnen}[a.befehl](k, a.fall)
    except Meldung as m:                          # Meldung in der gewählten Sprache statt Traceback
        from . import sprachmodul
        print(sprachmodul.meldungstext(m.code, m.params, a.sprache), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
