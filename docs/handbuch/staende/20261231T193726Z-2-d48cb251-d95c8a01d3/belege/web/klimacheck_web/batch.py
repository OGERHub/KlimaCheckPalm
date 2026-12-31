"""Batchläufe: mehrere Fälle (Szenario + Einstellungen), abgearbeitet über die Warteschlange.

Ablage KC_BATCHES/<name>/batch.json (Vorgabe $KC_DATEN/batches): Name, Standort, Zeitpunkt, je Eintrag Fall, Szenario,
Einstellungen und der vollständige fall_bauen.py-Befehl. Dieselbe Struktur lässt sich ohne Oberfläche anlegen
(python3 -m klimacheck_web.batch). Beim Anlegen werden alle Fälle in die Warteschlange eingereiht
(klimacheck_web.warteschlange, docs/laufverwaltung.md); es gibt kein eigenes Startskript, keinen zweiten Startschritt
und kein eigenes Protokoll mehr.

Szenario und Meteo-Profil werden beim Anlegen eingefroren (Kopie im Fallordner): spätere
Änderungen in der Oberfläche ändern einen angelegten Batch nicht.
"""
from __future__ import annotations

import json
import re
import shlex
import shutil
from datetime import datetime, timezone
from pathlib import Path

STRAHLUNG_EINFUEGEN = Path(__file__).resolve().parents[2] / "validation" / "palm" / "les_tag" / "strahlung_einfuegen.py"

NAME = re.compile(r"^[a-z0-9_]{1,32}$")
MAX_EINTRAEGE = 40
import sys  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_core import laufzeit  # noqa: E402
from klimacheck_core.laufzeit import FEST_MIN  # noqa: E402,F401
from klimacheck_core.meldungen import Meldung  # noqa: E402
from . import warteschlange as ws  # noqa: E402


WEB = Path(__file__).resolve().parents[1]          # web/: von dort findet python -m klimacheck_web


def prozesse_fuer_fall(optionen, job, fall):
    """palmrun-Optionen mit der Prozesszahl des Falls (<fall>_fall.json: palm_prozesse, laufzeit.kerne_fuer_gebiet):
    nur die Zahl bei -X wird ersetzt, nie größer als die vorhandene. Ohne das Feld unverändert."""
    from klimacheck_core import ressourcen
    try:
        n = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8")).get("palm_prozesse")
    except (OSError, ValueError):
        return optionen
    if n is None or not optionen:
        return optionen
    n = min(int(n), ressourcen.kernanforderung(optionen))
    return re.sub(r"(?<!\S)-X(\s*)\d+(?!\S)", lambda m: f"-X{m[1]}{n}", optionen, count=1)


def fall_konfig(k, fall, job, rezeptinfo=None, *, start_erforderlich=True):
    """Neue Fälle starten mit ihrer eingefrorenen Konfiguration; Altfälle unverändert. Die Prozesszahl folgt
    palm_prozesse aus <fall>_fall.json, falls vorhanden (prozesse_fuer_fall)."""
    from dataclasses import replace
    fk = _fall_konfig(k, fall, job, rezeptinfo, start_erforderlich=start_erforderlich)
    neu = prozesse_fuer_fall(fk.palmrun_optionen, job, fall)
    return fk if neu == fk.palmrun_optionen else replace(fk, palmrun_optionen=neu)


def _fall_konfig(k, fall, job, rezeptinfo=None, *, start_erforderlich=True):
    from dataclasses import replace
    from klimacheck_core import fallrezept
    p = job / f"{fall}_rezept.json"
    if not p.exists():
        if rezeptinfo:
            raise Meldung("msg.batch.case_recipe_missing", "Zugeordnetes Fallrezept fehlt", case_id=fall)
        return k
    d = fallrezept.laden(p, erwartet=(rezeptinfo or {}).get("sha256"), quellen_pruefen=False)
    if d["fall"] != fall or Path(d["jobs"]) / fall != job.resolve():
        raise Meldung("msg.batch.case_recipe_other_job", "Fallrezept gehört zu einem anderen Job", case_id=fall)
    if d["ausfuehrung"] is None:
        if not start_erforderlich:
            return k
        raise Meldung("msg.batch.case_recipe_no_start_config",
                      "Fallrezept enthält keine Startkonfiguration; neuen Fall mit Ausführung vorbereiten", case_id=fall)
    a = dict(d["ausfuehrung"])
    for name in ("palm_arbeit", "pmeteo_venv"):
        a[name] = Path(a[name])
    return replace(k, **a)


def run_control(k, job: Path) -> Path | None:
    """Zuletzt aktualisiertes RUN_CONTROL zur Konfiguration des Falls."""
    from .palmteile import arbeitskataloge

    try:
        fk = fall_konfig(k, job.name, job, start_erforderlich=False)
    except (OSError, ValueError):
        fk = k  # Für die Statusanzeige kann die Serverkonfiguration als Rückfall dienen.
    dateien = []
    for katalog in arbeitskataloge(Path(fk.palm_arbeit), getattr(fk, "palmrun_optionen", "")):
        for datei in katalog.glob(f"{job.name}.*/RUN_CONTROL"):
            try:
                dateien.append((datei.stat().st_mtime_ns, datei))
            except FileNotFoundError:
                continue  # palmrun räumt am Teilende den Arbeitsordner auf.
    return max(dateien)[1] if dateien else None


def jetzt() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def pmeteo_befehl(fall: str, job: Path) -> str:
    return f"pmeteo -c {shlex.quote(str(job / f'{fall}.yaml'))}"


def strahlung_befehl(fall: str, job: Path) -> str:
    j = shlex.quote(str(job))
    return (f"python {shlex.quote(str(STRAHLUNG_EINFUEGEN))} {j}/INPUT/{shlex.quote(fall + '_dynamic')} "
            f"{j}/{shlex.quote(fall + '_strahlung.json')}")


def palmrun_befehl(fall: str, palmrun: str, palmrun_optionen: str) -> str:
    return f"{shlex.quote(palmrun)} -r {fall} {palmrun_optionen}"


def _modus(job: Path, fall: str) -> str | None:
    bau = job / f"{fall}_fall.json"
    return json.loads(bau.read_text(encoding="utf-8")).get("modus") if bau.is_file() else None


def teile_befehl(fall: str, job: Path, palm_arbeit: Path, palmrun: str, palmrun_optionen: str,
                 fortsetzen: bool = False, verwerfen: bool = False) -> str:
    """LES in Teilen mit Sicherungspunkten (klimacheck_web.palmteile, docs/laufverwaltung.md). verwerfen: Start von
    vorn darf eine vorhandene Sicherung löschen (nur nach Bestätigung, warteschlange.einreihen)."""
    q = shlex.quote
    return (f"cd {q(str(WEB))} && {q(sys.executable)} -m klimacheck_web.palmteile {q(fall)} --job {q(str(job))} "
            f"--palm-arbeit {q(str(palm_arbeit))} --palmrun {q(palmrun)} --optionen {q(palmrun_optionen)}"
            + (" --fortsetzen" if fortsetzen else " --sicherung-verwerfen" if verwerfen else ""))


def startordner_cd(fall: str, palm_arbeit: Path, palmrun_optionen: str) -> str:
    """Shell: in den eigenen Startordner des Laufs wechseln, Verweise dabei erneuern (laufzeit.startordner, creu
    28.12.2026: gleichzeitige palmrun-Starts teilen sich sonst ./filelist). Klappt das Anlegen nicht, startet palmrun
    wie bisher aus palm_arbeit."""
    q = shlex.quote
    return (f"kc_start=\"$({q(sys.executable)} {q(str(Path(laufzeit.__file__).resolve()))} startordner "
            f"{q(str(palm_arbeit))} {q(fall)} {q(palmrun_optionen)})\" && cd \"$kc_start\" || cd {q(str(palm_arbeit))}")


def startordner_entfernen_befehl(fall: str, palm_arbeit: Path) -> str:
    """Shell: Startordner nach dem Laufende entfernen, nur wenn er außer den Verweisen leer ist."""
    q = shlex.quote
    return (f"{q(sys.executable)} {q(str(Path(laufzeit.__file__).resolve()))} startordner-entfernen "
            f"{q(str(palm_arbeit))} {q(fall)}")


def lauf_befehle(fall: str, job: Path, palm_arbeit: Path, palmrun_optionen: str, pmeteo_venv: Path,
                 pmeteo: bool, palmrun: str = "palmrun", fortsetzen: bool = False,
                 verwerfen: bool = False) -> list[str]:
    """Die Befehle eines Laufs als kopierbare Zeilen (wie in lauf_block), für Protokoll und Anzeige."""
    q = shlex.quote
    aus = []
    if pmeteo and not fortsetzen:
        aus.append(f". {q(str(pmeteo_venv / 'bin' / 'activate'))} && {pmeteo_befehl(fall, job)}")
        if (job / f"{fall}_strahlung.json").exists():
            aus.append(strahlung_befehl(fall, job))
    if _modus(job, fall) == "les":
        aus.append(teile_befehl(fall, job, palm_arbeit, palmrun, palmrun_optionen, fortsetzen, verwerfen))
    else:
        aus.append(f"{startordner_cd(fall, palm_arbeit, palmrun_optionen)} && {palmrun_befehl(fall, palmrun, palmrun_optionen)}")
    return aus


def rans_lauf_fertig(job: Path, fall: str) -> bool:
    """Prüft die Modellzeit und die frische Wind- und Profilausgabe eines RANS-Laufs."""
    from .pipeline import modellsekunden

    bau = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    start_ns = (job / ".rans-laufstart").stat().st_mtime_ns
    ende = bau["rans"]["end_time_s"]
    kontrollzeit = None
    kontrollen = (job / "MONITORING").glob(f"{fall}_rc*")
    for datei in sorted(kontrollen, key=lambda pfad: pfad.stat().st_mtime_ns, reverse=True):
        if datei.is_file() and datei.stat().st_mtime_ns >= start_ns:
            with datei.open("rb") as quelle:
                offset = max(0, datei.stat().st_size - 65536)
                quelle.seek(offset)
                zeilen = quelle.read().decode(errors="replace").splitlines()
            kontrollzeit = modellsekunden(zeilen[bool(offset):])
            if kontrollzeit is not None:
                break
    print(f"RANS RUN_CONTROL: erreicht {kontrollzeit!r} s, geplant {ende:g} s")
    if kontrollzeit is None or kontrollzeit + 0.01 < ende:
        return False
    from .ergebnisse import Dataset

    for art, variablen in (("xy", {"u_xy", "v_xy"}), ("pr", {"u", "v"})):
        dateien = (job / "OUTPUT").glob(f"{fall}_{art}*.nc")
        for datei in sorted(dateien, reverse=True):
            if datei.stat().st_mtime_ns < start_ns:
                continue
            with Dataset(datei) as nc:
                # Profilausgaben verwenden je nach PALM-Konfiguration u/v oder u*/v*.
                namen = {name.rstrip("*") for name in nc.variables}
                if variablen <= namen and len(nc.dimensions.get("time", ())) > 0:
                    break
        else:
            from . import sprachmodul
            print(sprachmodul.text("cli.batch.rans_output_missing", {"kind": art, "variables": ", ".join(sorted(variablen))},
                                   sprachmodul.kommandozeilensprache()))
            return False
    return True


def zuschnitt_befehl(job: Path) -> str:
    """Zuschnitt und Komprimierung der fertigen Ausgabe (ADR 0006, Schritt 4; klimacheck_core.zuschnitt).

    Läuft nur nach erfolgreichem letztem PALM-Teil, vor FERTIG und ablegen, damit Prüfsummen in Bericht und
    Datenablage für die zugeschnittenen Dateien gelten. Aus web/ mit core/ im Suchpfad, wie ablegen."""
    q = shlex.quote
    return (f"(cd {q(str(WEB))} && PYTHONPATH={q(str(WEB.parent / 'core'))} "
            f"{q(sys.executable)} -m klimacheck_core.zuschnitt {q(str(job))})")


def lauf_block(fall: str, job: Path, palm_arbeit: Path, palmrun_optionen: str, pmeteo_venv: Path,
               pmeteo: bool, log: str | None = None, palmrun: str = "palmrun", fortsetzen: bool = False,
               verwerfen: bool = False) -> str:
    """Bash-Abschnitt für einen Fall: pmeteo (nur LES), PALM, Ende als FERTIG, GESICHERT oder ABGEBROCHEN.
    Gemeinsam für Einzelstart und Batch, damit beide gleich enden. LES rechnet in Teilen mit Sicherungspunkten
    (palmteile); fortsetzen: ohne pmeteo ab der letzten Sicherung."""
    q = shlex.quote
    j = q(str(job))
    lg = (lambda s: f'log {s}\n') if log else (lambda s: "")
    t = f"rm -f {j}/FERTIG {j}/ABGEBROCHEN {j}/GESICHERT {j}/.protokolliert\n"
    if pmeteo and not fortsetzen:
        befehl = pmeteo_befehl(fall, job)
        t += (lg(q(f"{fall}: {befehl}")) +
              f". {q(str(pmeteo_venv / 'bin' / 'activate'))}\n"
              f"{befehl} > {j}/pmeteo.log 2>&1; rc=$?\n"
              # gemessene Strahlung (fall_bauen --antrieb-reihe) nach pmeteo in den Treiber
              f"if [ $rc -eq 0 ] && [ -f {j}/{q(fall + '_strahlung.json')} ]; then "
              f"{strahlung_befehl(fall, job)} >> {j}/pmeteo.log 2>&1; rc=$?; fi\n"
              "deactivate\n"
              f"if [ $rc -ne 0 ]; then touch {j}/ABGEBROCHEN; " +
              (f"log {q(fall + ': pmeteo oder Strahlung fehlgeschlagen, siehe pmeteo.log')}; " if log else "") +
              ("return 0; fi\n" if log else "exit 1; fi\n"))
    bau = job / f"{fall}_fall.json"
    rans = not pmeteo and bau.is_file() and json.loads(bau.read_text(encoding="utf-8")).get("modus") == "rans"
    pruefung = ""
    if rans:
        t += f"touch {j}/.rans-laufstart || exit 1\n"
        auswerten = q("import sys; from pathlib import Path; from klimacheck_web.batch import rans_lauf_fertig; "
                     "sys.exit(not rans_lauf_fertig(Path(sys.argv[1]), sys.argv[2]))")
        pruefung = (f" && [ \"$palm_rc\" -eq 0 ] && ! grep -q 'PAC0318' {j}/palmrun.log"
                    f" && (cd {q(str(WEB))} && {q(sys.executable)} -c {auswerten} {j} {q(fall)})"
                    f" >> {j}/palmrun.log 2>&1")
    befehl = palmrun_befehl(fall, palmrun, palmrun_optionen)
    bindir = str(Path(palmrun).parent) if "/" in palmrun else ""
    les = not rans and _modus(job, fall) == "les"
    if les:                                   # Teile mit Sicherungspunkten; palmteile schreibt palmrun.log selbst
        befehl = teile_befehl(fall, job, palm_arbeit, palmrun, palmrun_optionen, fortsetzen, verwerfen)
        start = f"({befehl}) < /dev/null >> {j}/palmteile.log 2>&1\npalm_rc=$?\n"
        gesichert = (f"if [ \"$palm_rc\" -eq 3 ]; then touch {j}/GESICHERT; "
                     + (f"log {q(fall + ': gesichert')}; " if log else "") + "el")
        pruefung = f" && [ \"$palm_rc\" -eq 0 ]"
    else:
        start = f"{befehl} < /dev/null > {j}/palmrun.log 2>&1\npalm_rc=$?\n"
        gesichert = ""
    t += (lg(q(f"{fall}: cd {palm_arbeit}/{laufzeit.STARTORDNER}/{fall} && {befehl}")) +
          (f"export PATH={q(bindir)}:\"$PATH\"   # palmrun ruft palmbuild u. a. aus seinem Ordner\n" if bindir else "") +
          # MPI-Start ohne Netzwerkverbindung und ohne libxml2 in hwloc (laufzeit.MPI_OHNE_NETZ, MPI_HWLOC_XML,
          # creu 27.12.2026); für LES, RANS, Oberfläche, Batch und Weiterrechnen, alle über diesen Block
          # (warteschlange und rechenknoten)
          f"{laufzeit.mpi_ohne_netz()}   # Open MPI: Start ohne Netz über lo, hwloc ohne libxml2\n" +
          # eigener Startordner je Lauf (laufzeit.startordner, creu 28.12.2026); palmteile setzt ihn für LES je Teil
          f"{startordner_cd(fall, palm_arbeit, palmrun_optionen)}\n" + start +
          f"{gesichert}if grep -q 'palmrun finished' {j}/palmrun.log{pruefung}; then "
          # Zuschnitt (ADR 0006, Schritt 4): ein Fehler lässt die Rohdateien unverändert (Rückleseprüfung vor dem
          # Ersetzen, Manifest je Datei); der Lauf bleibt fertig, die Leser nehmen je Datei die passende Kernmaske.
          f"{zuschnitt_befehl(job)} >> {j}/zuschnitt.log 2>&1 || "
          + (f"log {q(fall + ': Zuschnitt fehlgeschlagen, Ausgabe bleibt ungeschnitten, siehe zuschnitt.log')}; "
             if log else "true; ") +
          f"touch {j}/FERTIG; cd {q(str(palm_arbeit))} && {startordner_entfernen_befehl(fall, palm_arbeit)} || true; "
          + (f"log {q(fall + ': fertig')}; " if log else "") +
          # Ergebnisse in den Datenordner (docs/ablage.md, Schicht 2); Fehler stören den Lauf nicht
          f"(cd {q(str(WEB))} && {q(sys.executable)} -m klimacheck_web.ablegen {q(fall)} --git) "
          f">> {j}/ablegen.log 2>&1 || true; " +
          f"else touch {j}/ABGEBROCHEN; "
          + (f"log \"{fall}: abgebrochen: $(grep -m1 -o '[A-Za-z0-9_]*\\.f90:[0-9]*' {j}/palmrun.log)\"; "
             if log else "") + "fi\n")
    return t


def schaetzung_min(einst: dict, utc_versatz: int | None = None) -> float:
    """Rechenzeit in min. utc_versatz: Versatz des Falls (aus der Zeitzone des Standortpakets, ortszeit; creu
    24.12.2026), keine Vorgabe 2; ohne ihn kein Sonnenfenster in der Schätzung (Stunden 0)."""
    if einst.get("modus") == "oberflaeche":
        return FEST_MIN
    if einst.get("sonne_ab") is not None:
        # Sonnenfenster nach DECISIONS 21.12., S0-9 am Bezugsort Köln (Standort hier unbekannt), Tag des Falls;
        # LES und RANS ab 00:00 Ortszeit bis Sonnenuntergang (Projektleiter 22.12.2026): bei 1,5° am 20. Juli
        # 0–22 Uhr, also 22 h.
        from datetime import date
        from klimacheck_core.antrieb import les_fenster
        try:
            if utc_versatz is None:
                raise ValueError("ohne UTC-Versatz")
            von, bis, _, _ = les_fenster(50.94, 6.96, date.fromisoformat(str(einst.get("tag") or "2026-07-20")),
                                         float(einst["sonne_ab"]), int(utc_versatz),
                                         einst.get("modus", "les") in ("les", "rans"))
            stunden = float(bis - von)
        except (Meldung, ValueError):
            stunden = 0.0
    else:
        stunden = max(0, int(einst.get("bis", 18)) - int(einst.get("von", 8)))
    return laufzeit.schaetzung_min(60.0 * stunden, einst.get("puffer") or 2.0)


class Batches:
    def __init__(self, sp, ordner: Path):
        self.sp, self.ordner = sp, ordner

    def _ordner(self, name: str) -> Path:
        if not NAME.fullmatch(name or ""):
            raise Meldung("msg.batch.batch_name_invalid", "Batchname: a–z, 0–9, _ (höchstens 32 Zeichen)", max_length=32)
        return self.ordner / name

    def _lesen(self, name: str) -> dict:
        f = self._ordner(name) / "batch.json"
        if not f.exists():
            raise Meldung("msg.batch.batch_unknown", f"Batch {name!r} unbekannt", batch_id=name)
        return json.loads(f.read_text(encoding="utf-8"))

    def _zustaende(self, d: dict) -> list[str]:
        return [self.sp.lauf_status(e["fall"])["zustand"] if (self.sp.k.jobs / e["fall"]).is_dir() else "geloescht"
                for e in d["eintraege"]]

    def laeuft(self, name: str) -> bool:
        """Mindestens ein Fall wartet in der Warteschlange oder rechnet."""
        return any(z in ("wartet", "laeuft") for z in self._zustaende(self._lesen(name)))

    # --- anlegen --------------------------------------------------------------------------
    def anlegen(self, name: str, sid: str, eintraege: list[dict], notiz: str = "") -> dict:
        """eintraege: [{"szenario": "ist", "einstellungen": {...}}, ...] mit Feldern wie /api/fall."""
        self.sp.lokaler_auftrag()
        b = self._ordner(name)
        if b.exists():
            raise Meldung("msg.batch.batch_exists", f"Batch {name!r} gibt es schon", batch_id=name)
        if not eintraege:
            raise Meldung("msg.batch.no_entries", "Batch ohne Einträge")
        self.sp.palmrun_pruefen()                        # der volle Pfad steht im Skript
        if len(eintraege) > MAX_EINTRAEGE:
            raise Meldung("msg.batch.too_many_entries", f"höchstens {MAX_EINTRAEGE} Einträge je Batch",
                          max_count=MAX_EINTRAEGE)
        self.sp._sid(sid)
        from klimacheck_core.laufkennzeichnung import pruefen
        erlaubt = set(self.sp.EINSTELLUNGEN) | {"richtung_fest"}   # feste Richtung im Fall (W2, creu 24.12.2026)
        for e in eintraege:                              # erst alles prüfen, dann Ordner anlegen
            pruefen(e.get("zweck"), e.get("tags"))
            from klimacheck_core.fallrezept import von_aussen_ablehnen
            von_aussen_ablehnen(e.get("einstellungen", {}))      # Pufferstufe, Wind-/Pufferregel (23.12.2026)
            fremd = set(e.get("einstellungen", {})) - erlaubt
            if fremd:
                raise Meldung("msg.batch.settings_unknown", f"unbekannte Einstellungen {sorted(fremd)}",
                              settings=sorted(fremd))
            if e.get("szenario", "ist") != "ist":
                self.sp.szenario(sid, e["szenario"])
        b.mkdir(parents=True)
        vorbereitet = []
        try:
            for i, e in enumerate(eintraege, 1):
                v = self.sp.fall_vorbereiten(sid, e.get("szenario", "ist"), **e.get("einstellungen", {}),
                                             notizen={"batch": name}, zweck=e.get("zweck"), tags=e.get("tags"))
                vorbereitet.append({"nr": i, "fall": v["fall"], "szenario": v["szenario"], "profil": v["profil"],
                                    "einstellungen": e.get("einstellungen", {}), "befehl": v["befehl"],
                                    "laufkennzeichnung": v["laufkennzeichnung"], "fallrezept": v["fallrezept"],
                                    "schaetzung_min": round(schaetzung_min(e.get("einstellungen", {}),
                                                                           v["utc_versatz"]))})
        except Exception:
            for v in vorbereitet:                        # reservierte, ungebaute Fallordner zurücknehmen
                shutil.rmtree(self.sp.k.jobs / v["fall"], ignore_errors=True)
            shutil.rmtree(b, ignore_errors=True)
            raise
        d = {"name": name, "standort": sid, "erstellt": jetzt(), "notiz": notiz, "eintraege": vorbereitet,
             "schaetzung_min": sum(e["schaetzung_min"] for e in vorbereitet)}
        (b / "batch.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        for e in vorbereitet:                            # anlegen heißt einreihen: kein zweiter Startschritt
            ws.einreihen(self.sp.k, e["fall"], batch=name, bauen=e["befehl"])
        self.sp.protokolliere("batch_angelegt", standort=sid, batch=name, faelle=[e["fall"] for e in vorbereitet],
                              befehle=[self.sp.befehl_text(e["befehl"]) for e in vorbereitet])
        return self.status(name)

    # --- starten, Status, Liste, löschen -------------------------------------------------
    def starten(self, name: str, *, fall_pruefen=None) -> dict:
        """Nur für ältere, nie gestartete Batches: deren geplante Fälle einreihen."""
        self.sp.lokaler_auftrag()
        d = self._lesen(name)
        offen = [e for e, z in zip(d["eintraege"], self._zustaende(d)) if z == "geplant"]
        if not offen:
            raise Meldung("msg.batch.nothing_planned", f"Batch {name!r} hat keine geplanten Fälle", batch_id=name)
        if fall_pruefen is not None:
            for e in offen:
                fall_pruefen(e["fall"])
        for e in offen:
            self.sp.palmrun_pruefen(fall_konfig(self.sp.k, e["fall"], self.sp.k.jobs / e["fall"], e.get("fallrezept")))
            self.sp.sicherung_pruefen(e["fall"])         # ein Batch verwirft keine Sicherung (creu 24.12.2026)
        for e in offen:
            ws.einreihen(self.sp.k, e["fall"], batch=name, bauen=e.get("befehl"))
        self.sp.protokolliere("batch_eingereiht", standort=d["standort"], batch=name, faelle=[e["fall"] for e in offen])
        return self.status(name)

    def status(self, name: str, log_zeilen: int = 30, sprache: str = "de") -> dict:
        d = self._lesen(name)
        b = self._ordner(name)
        for e in d["eintraege"]:
            e["status"] = self.sp.lauf_status(e["fall"]) if (self.sp.k.jobs / e["fall"]).is_dir() \
                else {"zustand": "geloescht"}
        faelle = {e["fall"] for e in d["eintraege"]}
        alt = b / "batch.log"                            # Batches vor der Warteschlange
        d["log_ende"] = ((alt.read_text(errors="replace").splitlines() if alt.exists() else [])
                         + ws.protokoll_ende(self.sp.k, faelle, log_zeilen, sprache))[-log_zeilen:]
        z = [e["status"]["zustand"] for e in d["eintraege"]]
        d["laeuft"] = any(s in ("wartet", "laeuft") for s in z)
        d["beendet"] = all(s in ("fertig", "abgebrochen", "geloescht") for s in z)
        d["zaehler"] = {s: z.count(s) for s in sorted(set(z))}
        d["log"] = str(ws.ordner(self.sp.k) / "protokoll.jsonl")
        aufruf = f"cd {shlex.quote(str(WEB))} && {shlex.quote(sys.executable)} -m klimacheck_web.warteschlange"
        d["start_befehl"] = f"{aufruf} liste\n{aufruf} protokoll"
        d["skript_text"] = ""
        return d

    def liste(self, sid: str | None = None) -> list[dict]:
        aus = []
        for f in sorted(self.ordner.glob("*/batch.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if sid and d.get("standort") != sid:
                continue
            z = self._zustaende(d)
            aus.append({"name": d["name"], "standort": d["standort"], "erstellt": d["erstellt"],
                        "faelle": len(d["eintraege"]), "schaetzung_min": d.get("schaetzung_min"),
                        "laeuft": any(s in ("wartet", "laeuft") for s in z),
                        "beendet": all(s in ("fertig", "abgebrochen", "geloescht") for s in z)})
        return sorted(aus, key=lambda x: x["erstellt"], reverse=True)

    def loeschen(self, name: str) -> dict:
        """Batch löschen: wartende Fälle aus der Warteschlange nehmen, nie gebaute Fallordner zurücknehmen;
        gebaute Fälle bleiben. Ein rechnender Fall muss vorher abgebrochen werden."""
        d = self._lesen(name)
        if any(z == "laeuft" for z in self._zustaende(d)):
            raise Meldung("msg.batch.delete_while_running", f"Batch {name!r} rechnet; laufenden Fall erst abbrechen",
                          batch_id=name)
        for e in d["eintraege"]:
            if ws.eintrag(self.sp.k, e["fall"]):
                ws.entfernen(self.sp.k, e["fall"])
        weg = []
        for e in d["eintraege"]:
            job = self.sp.k.jobs / e["fall"]
            if job.is_dir() and not (job / f"{e['fall']}_fall.json").exists():
                shutil.rmtree(job); weg.append(e["fall"])
        shutil.rmtree(self._ordner(name))
        self.sp.protokolliere("batch_geloescht", standort=d["standort"], batch=name, faelle_entfernt=weg)
        return {"geloescht": name, "faelle_entfernt": weg}


def main(argv=None) -> None:
    """Batch ohne Oberfläche: python3 -m klimacheck_web.batch anlegen datei.json | starten | status | liste |
    loeschen <name> (Batchordner und nie gebaute Fallordner; gebaute Fälle bleiben)
    datei.json = {"name": ..., "standort": ..., "eintraege": [{"szenario": ..., "einstellungen": {...}}]}"""
    import argparse
    from . import sprachmodul
    s = sprachmodul.argv_sprache(argv)
    ap = argparse.ArgumentParser(description=sprachmodul.text("cli.help.batch", sprache=s))
    ap.add_argument("befehl", choices=("anlegen", "starten", "status", "liste", "loeschen"))
    ap.add_argument("ziel", nargs="?", help=sprachmodul.text("cli.help.batch_target", sprache=s))
    ap.add_argument("--sprache", choices=("de", "en"), help=sprachmodul.text("cli.help.language", sprache=s))
    a = ap.parse_args(argv)
    ws.umgebung_laden(sprache=a.sprache)         # wie web/starten.sh; meldet Quelle (docs/laufverwaltung.md)
    s = sprachmodul.kommandozeilensprache(a.sprache)
    try:
        _ausfuehren(a)
    except Meldung as m:                         # Meldung in der gewählten Sprache statt Traceback
        print(sprachmodul.meldungstext(m.code, m.params, s), file=sys.stderr)
        raise SystemExit(1)


def _ausfuehren(a) -> None:
    from .speicher import Speicher
    sp = Speicher()
    bt = Batches(sp, sp.k.batches)
    if a.befehl == "liste":
        print(json.dumps(bt.liste(), ensure_ascii=False, indent=1)); return
    if a.befehl == "anlegen":
        d = json.loads(Path(a.ziel).read_text(encoding="utf-8"))
        st = bt.anlegen(d["name"], d["standort"], d["eintraege"], d.get("notiz", ""))
        print(f"{st['name']}: {len(st['eintraege'])}"); return
    if a.befehl == "loeschen":
        print(json.dumps(bt.loeschen(a.ziel), ensure_ascii=False, indent=1)); return
    st = bt.starten(a.ziel) if a.befehl == "starten" else bt.status(a.ziel)
    st.pop("skript_text", None)
    print(json.dumps(st, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
