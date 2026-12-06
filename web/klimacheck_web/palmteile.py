"""PALM-LES in Teilen rechnen: Sicherungspunkte gegen Abstürze, „Anhalten und sichern“, Fortsetzen ab Sicherung.

Jeder LES-Lauf schreibt Restart-Daten (palmrun -a "d3# restart svfout"; palmrun setzt dann write_binary, PALM
schreibt am Ende jedes Teils RESTART/<fall>_d3d.<zyklus>, palm.f90). Nach SICHERUNG_MIN Minuten Wandzeit legt
dieser Treiber DO_STOP_NOW in den Arbeitsordner des Laufs ($fast_io_catalog/<fall>.<id>); PALM sichert dann und
endet sauber ohne CONTINUE_RUN (check_for_restart.f90). Der nächste Teil liest die Restart-Daten
(-a "d3r restart svfin", INPUT/<fall>_p3dr mit initializing_actions = 'read_restart_data', unverändertem
end_time; parin.f90: kein zweiter Vorlauf) und rechnet weiter, bis die Modellzeit im Laufprotokoll
(MONITORING/<fall>_rc*) end_time erreicht. Gemessen am Restart-Test vom 06.12.2026
(validation/palm/restart_test.sh): Initialisierung eines Fortsetzungsteils 1 s, gleicher Zeitschritt.

Behalten wird nur die jüngste Sicherung; nach dem Ende des Laufs werden Restart-Daten und Sichtfaktoren gelöscht.
Wird der Lauf abgebrochen oder stürzt er ab, bleibt die letzte Sicherung für „Fortsetzen ab Sicherung“.
Jeder Teil schreibt eigene Ausgabedateien (<fall>_3d.000.nc, .001.nc …); ausgabe.py setzt sie zusammen.
Restart-Daten von PALM 25.10 sind an die Prozesszahl gebunden (restart_data_format 'mpi_shared_memory'): eine
Fortsetzung läuft mit denselben palmrun-Optionen wie der Anfang (eingefroren im Fallrezept).

  python3 -m klimacheck_web.palmteile <fall> --job J --palm-arbeit P --palmrun X --optionen "..." [--fortsetzen]
Rückgabe: 0 Lauf bis end_time gerechnet, 3 auf Wunsch gesichert und beendet, 1 Fehler.
Überblick: docs/laufverwaltung.md (Abschnitt Sicherungspunkte).
"""
from __future__ import annotations

import argparse
import os
import re
import shlex
import subprocess
import sys
import time
from pathlib import Path

from . import sprachmodul

SICHERUNG_MIN_VORGABE = 60.0          # Festlegung 06.12.2026: höchstens eine Stunde Rechnung verloren
GESICHERT = 3                         # Rückgabewert: auf Wunsch („Anhalten und sichern“) gesichert und beendet
SICHERN = ".sichern"                  # Merker im Jobordner: nach dem laufenden Teil sichern und beenden
PRUEF_S = 5.0


def sicherung_min() -> float:
    """Abstand der Sicherungspunkte in Minuten Wandzeit (KC_SICHERUNG_MIN, Vorgabe 60)."""
    try:
        w = float(os.environ.get("KC_SICHERUNG_MIN", SICHERUNG_MIN_VORGABE))
    except ValueError:
        return SICHERUNG_MIN_VORGABE
    return w if w > 0 else SICHERUNG_MIN_VORGABE


def aktivierung(optionen: str, fortsetzung: bool, svf_vorhanden: bool = True) -> list[str]:
    """palmrun-Optionen eines Teils: Aktivierung d3# bzw. d3r, dazu restart und svfout bzw. svfin."""
    teile = shlex.split(optionen)
    if "-a" in teile:
        i = teile.index("-a")
        alt = teile[i + 1].split() if i + 1 < len(teile) else []
        del teile[i:i + 2]
    else:
        alt = ["d3#"]
    neu = [w for w in alt if w not in ("d3#", "d3r", "restart", "svfout", "svfin")]
    if fortsetzung:
        neu = ["d3r", *neu, "restart"] + (["svfin"] if svf_vorhanden else [])
    else:
        neu = ["d3#", *neu, "restart", "svfout"]
    return [*teile, "-a", " ".join(neu)]


def endzeit_s(job: Path, fall: str) -> float:
    t = (job / "INPUT" / f"{fall}_p3d").read_text(encoding="utf-8")
    m = re.search(r"^\s*end_time\s*=\s*([0-9.eEdD+-]+)", t, re.MULTILINE)
    if not m:
        raise ValueError(f"{fall}_p3d: end_time fehlt")
    return float(m.group(1).replace("d", "e").replace("D", "e"))


def p3dr_schreiben(job: Path, fall: str) -> Path:
    """Namelist der Fortsetzung: wie _p3d, aber initializing_actions = 'read_restart_data' (end_time bleibt)."""
    quelle, ziel = job / "INPUT" / f"{fall}_p3d", job / "INPUT" / f"{fall}_p3dr"
    t, n = re.subn(r"initializing_actions\s*=\s*'[^']*'", "initializing_actions = 'read_restart_data'",
                   quelle.read_text(encoding="utf-8"))
    if n != 1:
        raise ValueError(f"{fall}_p3d: initializing_actions nicht eindeutig ({n})")
    if not ziel.exists() or ziel.read_text(encoding="utf-8") != t:
        ziel.write_text(t, encoding="utf-8")
    return ziel


def sicherungen(job: Path, fall: str) -> list[Path]:
    """Restart-Dateien nach Zyklus (RESTART/<fall>_d3d.NNN), älteste zuerst."""
    d = job / "RESTART"
    return sorted(p for p in d.glob(f"{fall}_d3d*") if p.is_file()) if d.is_dir() else []


def modellzeit_s(job: Path, fall: str, seit_ns: int = 0) -> float | None:
    """Letzte Modellzeit im PALM-Laufprotokoll (MONITORING/<fall>_rc*), nur Dateien ab seit_ns."""
    from .pipeline import modellsekunden
    dateien = [p for p in (job / "MONITORING").glob(f"{fall}_rc*") if p.is_file() and p.stat().st_mtime_ns >= seit_ns]
    for p in sorted(dateien, key=lambda p: p.stat().st_mtime_ns, reverse=True):
        with p.open("rb") as f:
            groesse = p.stat().st_size
            f.seek(max(0, groesse - 65536))
            zeilen = f.read().decode(errors="replace").splitlines()
        t = modellsekunden(zeilen[1:] if groesse > 65536 else zeilen)
        if t is not None:
            return t
    return None


def arbeitsordner(palm_arbeit: Path, optionen: str, fall: str) -> list[Path]:
    """Laufende Arbeitsordner von palmrun: $fast_io_catalog/<fall>.<id> aus .palm.config.<konfiguration>."""
    teile = shlex.split(optionen)
    konf = teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"
    katalog = palm_arbeit / "tmp"
    datei = palm_arbeit / f".palm.config.{konf}"
    if datei.is_file():
        for z in datei.read_text(errors="replace").splitlines():
            if z.startswith("%fast_io_catalog"):
                katalog = Path(os.path.expanduser(os.path.expandvars(z.split(None, 1)[1].strip())))
    return [d for d in katalog.glob(f"{fall}.*") if d.is_dir()] if katalog.is_dir() else []


def stopp_anfordern(palm_arbeit: Path, optionen: str, fall: str) -> int:
    n = 0
    for d in arbeitsordner(palm_arbeit, optionen, fall):
        (d / "DO_STOP_NOW").touch()
        n += 1
    return n


def _status(job: Path, **felder) -> None:
    from . import warteschlange as ws
    if (job / "status.json").exists():
        ws.status_setzen(job, **felder)


def aufraeumen_ende(job: Path, fall: str) -> None:
    """Nach dem vollständigen Lauf: Restart-Daten und Sichtfaktoren werden nicht mehr gebraucht."""
    for d, muster in (("RESTART", f"{fall}_d3d*"), ("SVF", f"{fall}_svf*")):
        for p in (job / d).glob(muster):
            p.unlink(missing_ok=True)


def rechnen(fall: str, job: Path, palm_arbeit: Path, palmrun: str, optionen: str, *, fortsetzen: bool = False,
            minuten: float | None = None, log: Path | None = None, sprache: str | None = None) -> int:
    sprache = sprachmodul.kommandozeilensprache(sprache)
    T = lambda k, **p: sprachmodul.text(f"log.palm_parts.{k}", p, sprache)   # noqa: E731
    log = log or job / "palmrun.log"
    minuten = minuten or sicherung_min()
    (job / SICHERN).unlink(missing_ok=True)
    _status(job, teile=True)                          # nur solche Läufe lassen sich sichern (warteschlange.sichern)
    teil = 0
    if fortsetzen:
        if not sicherungen(job, fall):
            with log.open("a") as f:
                f.write(T("no_restart_data") + "\n")
            return 1
        teil = 1
    modus = "a" if fortsetzen else "w"
    while True:
        svf = any((job / "SVF").glob(f"{fall}_svf*"))
        if teil:
            p3dr_schreiben(job, fall)
        befehl = [palmrun, "-r", fall, *aktivierung(optionen, teil > 0, svf)]
        start_ns = time.time_ns()
        with log.open(modus) as f:
            f.write(T("part_start", part=teil, command=shlex.join(befehl), minutes=f"{minuten:g}") + "\n")
            f.flush()
            beginn = f.tell()
            p = subprocess.Popen(befehl, cwd=palm_arbeit, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
            angefordert = False
            gestartet = time.monotonic()
            while True:
                try:
                    rc = p.wait(timeout=PRUEF_S)
                    break
                except subprocess.TimeoutExpired:
                    pass
                if not angefordert and ((job / SICHERN).exists() or time.monotonic() - gestartet >= minuten * 60):
                    angefordert = stopp_anfordern(palm_arbeit, optionen, fall) > 0
        modus = "a"
        with log.open("rb") as f:
            f.seek(beginn)
            ausgabe = f.read().decode(errors="replace")
        if "palmrun finished" not in ausgabe or "palmrun crashed" in ausgabe or rc:
            return 1
        if not angefordert:                          # ohne Stoppanforderung endet PALM nur bei end_time
            aufraeumen_ende(job, fall)
            _status(job, sicherung=None, teil=teil)
            return 0
        ende = endzeit_s(job, fall)
        t = modellzeit_s(job, fall, start_ns)
        if t is not None and t + 0.01 >= ende:
            aufraeumen_ende(job, fall)
            _status(job, sicherung=None, teil=teil)
            return 0
        neu = [s for s in sicherungen(job, fall) if s.stat().st_mtime_ns >= start_ns]
        if not neu or t is None:
            with log.open("a") as f:
                f.write(T("restart_missing", part=teil) + "\n")
            return 1
        for alt in sicherungen(job, fall):
            if alt != neu[-1]:
                alt.unlink(missing_ok=True)            # erst nach vollständig geschriebener neuer Sicherung
        stand = {"modellzeit_s": round(t, 2), "endzeit_s": ende, "datei": neu[-1].name, "teil": teil,
                 "zeit": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        _status(job, sicherung=stand, teil=teil)
        with log.open("a") as f:
            f.write(T("saved", part=teil, model_time=f"{t:.0f}", end_time=f"{ende:.0f}", file=neu[-1].name) + "\n")
        if (job / SICHERN).exists():
            (job / SICHERN).unlink(missing_ok=True)
            return GESICHERT
        teil += 1


def main(argv=None) -> int:
    s = sprachmodul.argv_sprache(argv)
    T = lambda k: sprachmodul.text(f"cli.palm_parts.{k}", sprache=s)   # noqa: E731
    ap = argparse.ArgumentParser(description=T("description"))
    ap.add_argument("fall", help=T("case"))
    ap.add_argument("--job", type=Path, required=True, help=T("job"))
    ap.add_argument("--palm-arbeit", type=Path, required=True, help=T("palm_work"))
    ap.add_argument("--palmrun", required=True, help=T("palmrun"))
    ap.add_argument("--optionen", required=True, help=T("options"))
    ap.add_argument("--fortsetzen", action="store_true", help=T("resume"))
    ap.add_argument("--minuten", type=float, help=T("minutes"))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=s))
    a = ap.parse_args(argv)
    return rechnen(a.fall, a.job, a.palm_arbeit, a.palmrun, a.optionen, fortsetzen=a.fortsetzen,
                   minuten=a.minuten, sprache=a.sprache)


if __name__ == "__main__":
    raise SystemExit(main())
