"""Batchläufe: mehrere Fälle (Szenario + Einstellungen) mit gemeinsamem Ressourcenscheduler.

Ablage KC_BATCHES/<name>/ (Vorgabe $KC_DATEN/batches):

  batch.json   Name, Standort, Zeitpunkt, je Eintrag Fall, Szenario, Einstellungen und der
               vollständige fall_bauen.py-Befehl. Diese Datei ist die Schnittstelle: dieselbe
               Struktur kann ohne Oberfläche angelegt werden (python3 -m klimacheck_web.batch).
  starten.sh   Bash-Skript mit allen Befehlen im Klartext: Fall bauen, pmeteo, palmrun.
               Läuft ohne Web-Oberfläche weiter; startbar auch von Hand (Kopfzeilen im Skript).
  batch.log    Protokoll mit Zeitstempel (UTC): was wann mit welchem Befehl gestartet wurde,
               Ende und Status je Fall, Rechner, Benutzer, Repository-Stand.
  batch.pid    Prozessnummer des laufenden Skripts.

Szenario und Meteo-Profil werden beim Anlegen eingefroren (Kopie im Fallordner): spätere
Änderungen in der Oberfläche ändern einen angelegten Batch nicht.
"""
from __future__ import annotations

import json
import re
import shlex
import shutil
import subprocess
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
from klimacheck_core.ressourcen import WAITING, kernanforderung  # noqa: E402


WEB = Path(__file__).resolve().parents[1]          # web/: von dort findet python -m klimacheck_web


def ressourcen_befehl(k, fall, job, befehl):
    """Einzelstart und Batch nutzen denselben rechnerweiten Planer, auch ohne Webserver."""
    skript = WEB.parent / "scripts" / "ressourcen_starten.py"
    return shlex.join([sys.executable, str(skript), "--ordner", str(k.batches / ".ressourcen"),
                       "--key", str(job.resolve()), "--kerne", str(kernanforderung(k.palmrun_optionen)),
                       "--wartedatei", str(job / WAITING),
                       "--fallmetadaten", str(job / f"{fall}_fall.json"), "--", *befehl])


def fall_konfig(k, fall, job, rezeptinfo=None, *, start_erforderlich=True):
    """Neue Fälle starten mit ihrer eingefrorenen Konfiguration; Altfälle unverändert."""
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


def lauf_befehle(fall: str, job: Path, palm_arbeit: Path, palmrun_optionen: str, pmeteo_venv: Path,
                 pmeteo: bool, palmrun: str = "palmrun") -> list[str]:
    """Die Befehle eines Laufs als kopierbare Zeilen (wie in lauf_block), für Protokoll und Anzeige."""
    q = shlex.quote
    aus = []
    if pmeteo:
        aus.append(f". {q(str(pmeteo_venv / 'bin' / 'activate'))} && {pmeteo_befehl(fall, job)}")
        if (job / f"{fall}_strahlung.json").exists():
            aus.append(strahlung_befehl(fall, job))
    aus.append(f"cd {q(str(palm_arbeit))} && {palmrun_befehl(fall, palmrun, palmrun_optionen)}")
    return aus


def lauf_block(fall: str, job: Path, palm_arbeit: Path, palmrun_optionen: str, pmeteo_venv: Path,
               pmeteo: bool, log: str | None = None, palmrun: str = "palmrun") -> str:
    """Bash-Abschnitt für einen Fall: pmeteo (nur LES), palmrun, Ende als FERTIG oder ABGEBROCHEN.
    Gemeinsam für Einzelstart und Batch, damit beide gleich enden."""
    q = shlex.quote
    j = q(str(job))
    lg = (lambda s: f'log {s}\n') if log else (lambda s: "")
    t = f"echo $$ > {j}/starten.pid\nrm -f {j}/FERTIG {j}/ABGEBROCHEN {j}/.protokolliert\n"
    if pmeteo:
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
    else:
        t += "# Oberflächenmodus: kein dynamischer Treiber, kein pmeteo\n"
    befehl = palmrun_befehl(fall, palmrun, palmrun_optionen)
    bindir = str(Path(palmrun).parent) if "/" in palmrun else ""
    t += (lg(q(f"{fall}: cd {palm_arbeit} && {befehl}")) +
          (f"export PATH={q(bindir)}:\"$PATH\"   # palmrun ruft palmbuild u. a. aus seinem Ordner\n" if bindir else "") +
          f"cd {q(str(palm_arbeit))}\n"
          f"{befehl} < /dev/null > {j}/palmrun.log 2>&1\n"
          f"if grep -q 'palmrun finished' {j}/palmrun.log; then touch {j}/FERTIG; "
          + (f"log {q(fall + ': fertig')}; " if log else "") +
          # Ergebnisse in den Datenordner (docs/ablage.md, Schicht 2); Fehler stören den Lauf nicht
          f"(cd {q(str(WEB))} && {q(sys.executable)} -m klimacheck_web.ablegen {q(fall)} --git) "
          f">> {j}/ablegen.log 2>&1 || true; " +
          f"else touch {j}/ABGEBROCHEN; "
          + (f"log \"{fall}: abgebrochen: $(grep -m1 -o '[A-Za-z0-9_]*\\.f90:[0-9]*' {j}/palmrun.log)\"; "
             if log else "") + "fi\n")
    return t


def schaetzung_min(einst: dict) -> float:
    if einst.get("modus") == "oberflaeche":
        return FEST_MIN
    if einst.get("sonne_ab") is not None:
        stunden = 7.0                                   # Sonne über 30° im Sommer etwa 7–8 h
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

    def laeuft(self, name: str) -> bool:
        pid = self._ordner(name) / "batch.pid"
        try:
            n = int(pid.read_text().strip())
        except (OSError, ValueError):
            return False
        return Path(f"/proc/{n}").exists() and not (self._ordner(name) / "ENDE").exists()

    # --- anlegen --------------------------------------------------------------------------
    def anlegen(self, name: str, sid: str, eintraege: list[dict], notiz: str = "") -> dict:
        """eintraege: [{"szenario": "ist", "einstellungen": {...}}, ...] mit Feldern wie /api/fall."""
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
        erlaubt = set(self.sp.EINSTELLUNGEN)
        for e in eintraege:                              # erst alles prüfen, dann Ordner anlegen
            pruefen(e.get("zweck"), e.get("tags"))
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
                (v["job"] / "BATCH").write_text(name)
                vorbereitet.append({"nr": i, "fall": v["fall"], "szenario": v["szenario"], "profil": v["profil"],
                                    "einstellungen": e.get("einstellungen", {}), "befehl": v["befehl"],
                                    "laufkennzeichnung": v["laufkennzeichnung"], "fallrezept": v["fallrezept"],
                                    "schaetzung_min": round(schaetzung_min(e.get("einstellungen", {})))})
        except Exception:
            for v in vorbereitet:                        # reservierte, ungebaute Fallordner zurücknehmen
                shutil.rmtree(self.sp.k.jobs / v["fall"], ignore_errors=True)
            shutil.rmtree(b, ignore_errors=True)
            raise
        d = {"name": name, "standort": sid, "erstellt": jetzt(), "notiz": notiz, "eintraege": vorbereitet,
             "skript": str(b / "starten.sh"), "log": str(b / "batch.log"),
             "schaetzung_min": sum(e["schaetzung_min"] for e in vorbereitet),
             "start_befehl": f"nohup bash {shlex.quote(str(b / 'starten.sh'))} > "
                             f"{shlex.quote(str(b / 'starten.out'))} 2>&1 &"}
        (b / "batch.json").write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (b / "starten.sh").write_text(self.skript(d), encoding="utf-8")
        (b / "starten.sh").chmod(0o755)
        self.sp.protokolliere("batch_angelegt", standort=sid, batch=name, faelle=[e["fall"] for e in vorbereitet],
                              befehle=[f"# geplant, im Skript {d['skript']}: {self.sp.befehl_text(e['befehl'])}"
                                       for e in vorbereitet] + [d["start_befehl"]])
        return self.status(name)

    def skript(self, d: dict) -> str:
        k, q = self.sp.k, shlex.quote
        b = Path(d["skript"]).parent
        repo = Path(__file__).resolve().parents[2]
        kopf = [
            "#!/bin/bash",
            f"# KlimaCheck-Batch {d['name']} · Standort {d['standort']} · angelegt {d['erstellt']}",
            f"# {len(d['eintraege'])} Fälle, Parallelität nach freien Kernen und RAM.",
            "#",
            "# Starten (läuft ohne Web-Oberfläche weiter):",
            f"#   {d['start_befehl']}",
            "# Ablauf verfolgen:",
            f"#   tail -f {q(d['log'])}",
            "# Abbrechen (nur dieser Batch, andere PALM-Läufe bleiben):",
            f"#   kill -TERM -- -$(cat {q(str(b / 'batch.pid'))})",
            "#",
            "# Ein Fall, der abbricht, hält den Batch nicht an; der nächste Fall folgt.",
            "# Fälle dürfen parallel rechnen. Der gemeinsame Scheduler reserviert Kerne und RAM je Fall.",
            "# Bei Ressourcenmangel wird gewartet; keine automatische Beendigung wegen Speicherverbrauch.",
            "set -u",
            f"B={q(str(b))}",
            'LOG="$B/batch.log"',
            "log() { printf '%s  %s\\n' \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\" \"$*\" >> \"$LOG\"; }",
            'if [ "${1:-}" != "--fall" ]; then',
            'rm -f "$B/ENDE"',
            'echo $$ > "$B/batch.pid"',
            f"log \"BATCH START {d['name']} · pid $$ · $(hostname) · $(id -un)\"",
            f"log \"Repository {repo} · $(git -C {q(str(repo))} describe --always --dirty 2>/dev/null)\"",
            f"log {q('palmrun-Optionen: ' + k.palmrun_optionen)}",
            "trap 'log \"BATCH ABGEBROCHEN (Signal)\"; touch \"$B/ENDE\"; exit 1' TERM INT",
            "fi",
            "",
        ]
        teile = []
        for e in d["eintraege"]:
            job = k.jobs / e["fall"]
            fk = fall_konfig(k, e["fall"], job, e.get("fallrezept"))
            befehl = " ".join(q(x) for x in e["befehl"])
            teile += [
                f"# --- Fall {e['nr']}/{len(d['eintraege'])}: {e['fall']} · Szenario {e['szenario']} · "
                f"Profil {e['profil']} · {json.dumps(e['einstellungen'], ensure_ascii=False)}",
                f"fall_{e['nr']}() {{",
                f"  log {q(e['fall'] + ': Fall bauen')}",
                f"  log {q(befehl)}",
                f"  echo $$ > {q(str(job / 'starten.pid'))}",
                f"  {befehl} > {q(str(job / 'fall_bauen.log'))} 2>&1 || "
                f"{{ log {q(e['fall'] + ': Fallbau fehlgeschlagen, siehe fall_bauen.log')}; "
                f"touch {q(str(job / 'ABGEBROCHEN'))}; return 0; }}",
                f"  if grep -q '\"pmeteo_noetig\": true' {q(str(job / (e['fall'] + '_fall.json')))}; then P=1; else P=0; fi",
                "  if [ $P -eq 1 ]; then",
                "    " + lauf_block(e["fall"], job, fk.palm_arbeit, fk.palmrun_optionen, fk.pmeteo_venv, True,
                                     log="log", palmrun=fk.palmrun).replace("\n", "\n    ").rstrip(),
                "  else",
                "    " + lauf_block(e["fall"], job, fk.palm_arbeit, fk.palmrun_optionen, fk.pmeteo_venv, False,
                                     log="log", palmrun=fk.palmrun).replace("\n", "\n    ").rstrip(),
                "  fi",
                "}",
                "",
            ]
        teile += ['if [ "${1:-}" = "--fall" ]; then', '  case "${2:-}" in']
        teile += [f"    {e['nr']}) fall_{e['nr']} ;;" for e in d["eintraege"]]
        teile += ['    *) exit 2 ;;', '  esac', '  exit 0', 'fi', 'PIDS=()']
        for e in d["eintraege"]:
            job = k.jobs / e["fall"]
            fk = fall_konfig(k, e["fall"], job, e.get("fallrezept"))
            start = ressourcen_befehl(fk, e["fall"], job, ["bash", str(b / "starten.sh"), "--fall", str(e["nr"])])
            teile += [f"( {start}; rc=$?; if [ $rc -ne 0 ]; then touch {q(str(job / 'ABGEBROCHEN'))}; fi; exit $rc ) "
                      f"> {q(str(job / 'starten.log'))} 2>&1 &", 'PIDS+=("$!")']
        teile += ['for pid in "${PIDS[@]}"; do wait "$pid" || log "Fallprozess $pid fehlgeschlagen, siehe starten.log"; done']
        ende = [  # Sicherheitsnetz: legt ab, was je Fall nicht abgelegt wurde (docs/ablage.md, Schicht 2)
            f"log {q('Ergebnisse ablegen: klimacheck_web.ablegen --batch ' + d['name'])}",
            f"(cd {q(str(WEB))} && {q(sys.executable)} -m klimacheck_web.ablegen --batch {q(d['name'])} --git) "
            '>> "$B/ablegen.log" 2>&1 || log "Ablegen fehlgeschlagen, siehe ablegen.log"',
            'log "BATCH ENDE"', 'touch "$B/ENDE"', ""]
        return "\n".join(kopf + teile + ende)

    # --- starten, Status, Liste, löschen -------------------------------------------------
    def starten(self, name: str) -> dict:
        d = self._lesen(name)
        b = self._ordner(name)
        for e in d["eintraege"]:
            self.sp.palmrun_pruefen(fall_konfig(self.sp.k, e["fall"], self.sp.k.jobs / e["fall"], e.get("fallrezept")))
        if self.laeuft(name):
            raise Meldung("msg.batch.already_running", f"Batch {name!r} läuft schon", batch_id=name)
        st = self.status(name)
        if any(e["status"]["zustand"] not in ("geplant",) for e in st["eintraege"]):
            raise Meldung("msg.batch.already_started",
                          "Batch wurde schon gestartet; für einen neuen Durchgang neuen Batch anlegen")
        with (b / "starten.out").open("w") as logfile:
            p = subprocess.Popen(["bash", d["skript"]], stdout=logfile,
                                 stderr=subprocess.STDOUT, start_new_session=True)
        (b / "batch.pid").write_text(str(p.pid))
        self.sp._prozesse[f"batch:{name}"] = p
        belegt = self.sp.aktive_laeufe()
        self.sp.protokolliere("batch_gestartet", standort=d["standort"], batch=name, pid=p.pid, skript=d["skript"],
                              befehle=[f"bash {shlex.quote(d['skript'])} > {shlex.quote(str(b / 'starten.out'))} 2>&1",
                                       f"tail -f {shlex.quote(d['log'])}   # Ablauf"])
        st = self.status(name)
        if belegt:
            st["hinweis"] = f"Aktiv: {', '.join(belegt)}; Batchfälle starten bei freien Kernen und ausreichendem RAM"
            st["message"] = {"code": "msg.batch.status_active", "params": {"active_count": len(belegt)}}
        return st

    def status(self, name: str, log_zeilen: int = 30) -> dict:
        d = self._lesen(name)
        b = self._ordner(name)
        for e in d["eintraege"]:
            e["status"] = self.sp.lauf_status(e["fall"]) if (self.sp.k.jobs / e["fall"]).is_dir() \
                else {"zustand": "geloescht"}
        log = b / "batch.log"
        d["log_ende"] = log.read_text(errors="replace").splitlines()[-log_zeilen:] if log.exists() else []
        d["laeuft"] = self.laeuft(name)
        d["beendet"] = (b / "ENDE").exists()
        z = [e["status"]["zustand"] for e in d["eintraege"]]
        d["zaehler"] = {s: z.count(s) for s in sorted(set(z))}
        d["skript_text"] = (b / "starten.sh").read_text(encoding="utf-8") if (b / "starten.sh").exists() else ""
        return d

    def liste(self, sid: str | None = None) -> list[dict]:
        aus = []
        for f in sorted(self.ordner.glob("*/batch.json")):
            d = json.loads(f.read_text(encoding="utf-8"))
            if sid and d.get("standort") != sid:
                continue
            aus.append({"name": d["name"], "standort": d["standort"], "erstellt": d["erstellt"],
                        "faelle": len(d["eintraege"]), "schaetzung_min": d.get("schaetzung_min"),
                        "laeuft": self.laeuft(d["name"]), "beendet": (f.parent / "ENDE").exists()})
        return sorted(aus, key=lambda x: x["erstellt"], reverse=True)

    def loeschen(self, name: str) -> dict:
        """Batchordner löschen und nie gebaute Fallordner zurücknehmen; gebaute Fälle bleiben."""
        d = self._lesen(name)
        if self.laeuft(name):
            raise Meldung("msg.batch.delete_while_running", f"Batch {name!r} läuft; erst abbrechen (Befehl im Skriptkopf)",
                          batch_id=name)
        weg = []
        for e in d["eintraege"]:
            job = self.sp.k.jobs / e["fall"]
            if job.is_dir() and not (job / f"{e['fall']}_fall.json").exists() and (job / "BATCH").exists():
                shutil.rmtree(job); weg.append(e["fall"])
        shutil.rmtree(self._ordner(name))
        self.sp.protokolliere("batch_geloescht", standort=d["standort"], batch=name, faelle_entfernt=weg)
        return {"geloescht": name, "faelle_entfernt": weg}


def main(argv=None) -> None:
    """Batch ohne Oberfläche: python3 -m klimacheck_web.batch anlegen datei.json | starten | status | liste |
    loeschen <name> (Batchordner und nie gebaute Fallordner; gebaute Fälle bleiben)
    datei.json = {"name": ..., "standort": ..., "eintraege": [{"szenario": ..., "einstellungen": {...}}]}"""
    import argparse
    from .speicher import Speicher
    ap = argparse.ArgumentParser(description="KlimaCheck-Batch anlegen, starten, Status")
    ap.add_argument("befehl", choices=("anlegen", "starten", "status", "liste", "loeschen"))
    ap.add_argument("ziel", nargs="?", help="JSON-Datei (anlegen) oder Batchname")
    a = ap.parse_args(argv)
    sp = Speicher()
    bt = Batches(sp, sp.k.batches)
    if a.befehl == "liste":
        print(json.dumps(bt.liste(), ensure_ascii=False, indent=1)); return
    if a.befehl == "anlegen":
        d = json.loads(Path(a.ziel).read_text(encoding="utf-8"))
        st = bt.anlegen(d["name"], d["standort"], d["eintraege"], d.get("notiz", ""))
        print(f"angelegt: {st['skript']}\nstarten:  {st['start_befehl']}"); return
    if a.befehl == "loeschen":
        print(json.dumps(bt.loeschen(a.ziel), ensure_ascii=False, indent=1)); return
    st = bt.starten(a.ziel) if a.befehl == "starten" else bt.status(a.ziel)
    st.pop("skript_text", None)
    print(json.dumps(st, ensure_ascii=False, indent=1, default=str))


if __name__ == "__main__":
    main()
