#!/usr/bin/env python3
"""Fälle endgültig entfernen: Jobordner, Arbeitsordner in tmp, abgelegte Ergebnisse, leere beendete Batches.

  faelle_entfernen.py [--ausfuehren] <fall> [<fall> …]
  faelle_entfernen.py [--ausfuehren] --tmp-verwaist      tmp/ ohne laufenden Fall (älter als 60 min)

Ohne --ausfuehren wird nur gezeigt, was wegkäme. Laufende Fälle (starten.pid mit lebendem Prozess) und
Fälle wartender Batches werden nie entfernt. Abgelegte Ergebnisse (docs/ablage.md, Schicht 2) werden im
git des Datenordners als gelöscht eingetragen; Batches werden entfernt, wenn sie beendet sind (ENDE) und
keiner ihrer Fälle mehr existiert. Pfade aus KC_JOBS, KC_PALM_ARBEIT, KC_DATEN, KC_BATCHES (wie ablage.py).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import time
from pathlib import Path

ARBEIT = Path(os.environ.get("KC_PALM_ARBEIT") or "~/dev/_palm_runs").expanduser()
JOBS = Path(os.environ.get("KC_JOBS") or ARBEIT / "JOBS").expanduser()
DATEN = Path(os.environ.get("KC_DATEN") or "~/klimacheck_daten").expanduser()
BATCHES = Path(os.environ.get("KC_BATCHES") or DATEN / "batches").expanduser()


def lebt(pidfile: Path) -> bool:
    try:
        os.kill(int(pidfile.read_text().split()[0]), 0)
        return True
    except (OSError, ValueError, IndexError):
        return False


def batches():
    for b in sorted(BATCHES.glob("*/batch.json")):
        try:
            yield b.parent, [e["fall"] for e in json.loads(b.read_text(encoding="utf-8"))["eintraege"]]
        except (OSError, ValueError, KeyError):
            continue


def geschuetzt() -> set[str]:
    """Fälle, die laufen oder in einem nicht beendeten Batch warten."""
    aus = {j.parent.name for j in JOBS.glob("*/starten.pid") if lebt(j) and not (j.parent / "FERTIG").exists()
           and not (j.parent / "ABGEBROCHEN").exists()}
    for d, faelle in batches():
        if not (d / "ENDE").exists():
            aus |= set(faelle)
    return aus


def ergebnisse(fall: str) -> list[Path]:
    return [p for p in list(DATEN.glob(f"projekte/*/ergebnisse/{fall}")) + [DATEN / "ergebnisse" / fall] if p.is_dir()]


def entfernen(faelle: list[str], los: bool) -> None:
    schutz = geschuetzt()
    weg_ergebnis = []
    for f in faelle:
        if f in schutz:
            print(f"GESCHÜTZT {f} (läuft oder wartet in einem Batch)")
            continue
        ziele = [JOBS / f] if (JOBS / f).exists() else []
        ziele += [p for p in ARBEIT.glob("tmp/*") if p.name.startswith(f + ".") or p.name.endswith("_" + f)]
        ziele += ergebnisse(f)
        for z in ziele:
            print(("lösche " if los else "würde löschen ") + str(z))
            if los:
                shutil.rmtree(z) if z.is_dir() else z.unlink()
        weg_ergebnis += [z for z in ziele if DATEN in z.parents]
    for d, fs in batches():
        if (d / "ENDE").exists() and not any((JOBS / x).exists() for x in fs) and set(fs) & set(faelle):
            print(("lösche " if los else "würde löschen ") + f"Batch {d}")
            if los:
                shutil.rmtree(d)
    if los and weg_ergebnis and (DATEN / ".git").exists():
        rel = [str(p.relative_to(DATEN)) for p in weg_ergebnis]
        subprocess.run(["git", "-C", str(DATEN), "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", *rel])
        subprocess.run(["git", "-C", str(DATEN), "commit", "-q", "-m",
                        f"Ergebnisse entfernt: {len(rel)} Fälle (faelle_entfernen.py)", "--", *rel])
        print(f"Daten-git: {len(rel)} Ergebnisordner als gelöscht eingetragen")


def tmp_verwaist(los: bool) -> None:
    schutz = geschuetzt()
    jetzt = time.time()
    for p in sorted(ARBEIT.glob("tmp/*")):
        if any(s in p.name for s in schutz) or jetzt - p.stat().st_mtime < 3600:
            print(f"bleibt {p.name}")
            continue
        print(("lösche " if los else "würde löschen ") + str(p))
        if los:
            shutil.rmtree(p) if p.is_dir() else p.unlink()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("faelle", nargs="*")
    ap.add_argument("--tmp-verwaist", action="store_true")
    ap.add_argument("--ausfuehren", action="store_true")
    a = ap.parse_args()
    if a.faelle:
        entfernen(a.faelle, a.ausfuehren)
    if a.tmp_verwaist:
        tmp_verwaist(a.ausfuehren)
    if not a.faelle and not a.tmp_verwaist:
        ap.error("Fälle oder --tmp-verwaist angeben")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
