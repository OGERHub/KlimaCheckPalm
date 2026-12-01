#!/usr/bin/env python3
"""Fälle endgültig entfernen: Jobordner, Arbeitsordner in tmp, abgelegte Ergebnisse, leere beendete Batches.

  faelle_entfernen.py [--ausfuehren] <fall> [<fall> …]
  faelle_entfernen.py [--ausfuehren] --tmp-verwaist      tmp/ ohne laufenden Fall (älter als 60 min)

Ohne --ausfuehren wird nur gezeigt, was wegkäme. Fälle in der Warteschlange, laufende Fälle (status.json
mit lebendem Prozess, docs/laufverwaltung.md; ältere starten.pid) und Fälle älterer, nicht beendeter
Batches (ohne ENDE, nicht über die Warteschlange) werden nie entfernt. Abgelegte Ergebnisse
(docs/ablage.md, Schicht 2) werden im git des Datenordners als gelöscht eingetragen; Batches werden
entfernt, wenn keiner ihrer Fälle mehr existiert. Pfade aus KC_JOBS, KC_PALM_ARBEIT, KC_DATEN, KC_BATCHES (wie ablage.py).
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "web"))
from klimacheck_web import sprachmodul  # noqa: E402

SPRACHE = "de"                                       # --sprache, sonst KC_SPRACHE (Prüfbogen 10)


def T(schluessel: str, **params) -> str:
    return sprachmodul.text(schluessel, params, SPRACHE)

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


def warteschlange() -> set[str]:
    """Fälle mit Eintrag in KC_DATEN/warteschlange oder mit laufendem Prozess laut status.json."""
    aus = set()
    for e in (BATCHES.parent / "warteschlange").glob("*.json"):
        try:
            aus.add(json.loads(e.read_text(encoding="utf-8"))["fall"])
        except (OSError, ValueError, KeyError):
            continue
    for sf in JOBS.glob("*/status.json"):
        try:
            st = json.loads(sf.read_text(encoding="utf-8"))
            if st.get("zustand") in ("building", "running") and st.get("pid"):
                os.kill(int(st["pid"]), 0)
                aus.add(sf.parent.name)
        except (OSError, ValueError, TypeError):
            continue
    return aus


def geschuetzt() -> set[str]:
    """Fälle, die warten oder laufen; dazu Fälle älterer Batches ohne ENDE, die nicht über die Warteschlange
    laufen (vor 01.12.2026 angelegt)."""
    aus = warteschlange()
    aus |= {j.parent.name for j in JOBS.glob("*/starten.pid") if lebt(j) and not (j.parent / "FERTIG").exists()
            and not (j.parent / "ABGEBROCHEN").exists()}
    for d, faelle in batches():
        if not (d / "ENDE").exists() and not any((JOBS / f / "status.json").exists() for f in faelle):
            aus |= set(faelle)
    return aus


def ergebnisse(fall: str) -> list[Path]:
    return [p for p in list(DATEN.glob(f"projekte/*/ergebnisse/{fall}")) + [DATEN / "ergebnisse" / fall] if p.is_dir()]


def entfernen(faelle: list[str], los: bool) -> None:
    schutz = geschuetzt()
    weg_ergebnis = []
    for f in faelle:
        if f in schutz:
            print(T("cli.cleanup.protected", case_id=f))
            continue
        ziele = [JOBS / f] if (JOBS / f).exists() else []
        ziele += [p for p in ARBEIT.glob("tmp/*") if p.name.startswith(f + ".") or p.name.endswith("_" + f)]
        ziele += ergebnisse(f)
        for z in ziele:
            print(T("cli.cleanup.deleting" if los else "cli.cleanup.would_delete", path=z))
            if los:
                shutil.rmtree(z) if z.is_dir() else z.unlink()
        weg_ergebnis += [z for z in ziele if DATEN in z.parents]
    for d, fs in batches():
        if not any((JOBS / x).exists() for x in fs) and set(fs) & set(faelle):
            print(T("cli.cleanup.deleting" if los else "cli.cleanup.would_delete", path=T("cli.cleanup.batch", path=d)))
            if los:
                shutil.rmtree(d)
    if los and weg_ergebnis and (DATEN / ".git").exists():
        rel = [str(p.relative_to(DATEN)) for p in weg_ergebnis]
        subprocess.run(["git", "-C", str(DATEN), "rm", "-r", "-q", "--cached", "--ignore-unmatch", "--", *rel])
        subprocess.run(["git", "-C", str(DATEN), "commit", "-q", "-m",
                        f"Ergebnisse entfernt: {len(rel)} Fälle (faelle_entfernen.py)", "--", *rel])
        print(T("cli.cleanup.data_git", count=len(rel)))


def tmp_verwaist(los: bool) -> None:
    schutz = geschuetzt()
    jetzt = time.time()
    for p in sorted(ARBEIT.glob("tmp/*")):
        if any(s in p.name for s in schutz) or jetzt - p.stat().st_mtime < 3600:
            print(T("cli.cleanup.kept", name=p.name))
            continue
        print(T("cli.cleanup.deleting" if los else "cli.cleanup.would_delete", path=p))
        if los:
            shutil.rmtree(p) if p.is_dir() else p.unlink()


def main() -> int:
    global SPRACHE
    SPRACHE = sprachmodul.argv_sprache()
    ap = argparse.ArgumentParser(description=T("cli.help.cleanup"))
    ap.add_argument("faelle", nargs="*", help=T("cli.help.cleanup_cases"))
    ap.add_argument("--tmp-verwaist", action="store_true", help=T("cli.help.cleanup_tmp"))
    ap.add_argument("--ausfuehren", action="store_true", help=T("cli.help.cleanup_execute"))
    ap.add_argument("--sprache", choices=("de", "en"), help=T("cli.help.language"))
    a = ap.parse_args()
    SPRACHE = sprachmodul.kommandozeilensprache(a.sprache)
    if a.faelle:
        entfernen(a.faelle, a.ausfuehren)
    if a.tmp_verwaist:
        tmp_verwaist(a.ausfuehren)
    if not a.faelle and not a.tmp_verwaist:
        ap.error(T("cli.help.cleanup_nothing"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
