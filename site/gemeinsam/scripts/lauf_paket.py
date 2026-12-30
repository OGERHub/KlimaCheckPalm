#!/usr/bin/env python3
"""Rohausgabe eines Falls übergeben und prüfen (Schicht 3 in docs/ablage.md). Nur Standardbibliothek.

  packen  <jobordner> [--ziel <ordner>]   tar des Jobordners (ohne vergleich/ und .pid) samt Bericht;
                                          daneben <fall>_roh.sha256 (Prüfsumme des Archivs)
  pruefen <ordner> [--bericht <datei>]    jede Datei im entpackten Ordner gegen lauf.pruefsummen des Berichts

Der Übertragungsweg (Download, FTP, Freigabe) ist bewusst offen. Grundlage der Prüfung ist der Laufbericht
(<fall>_bericht.json, klimacheck_web.bericht): Er hält die SHA-256 aller Lauf-Dateien fest. Wer das Archiv
entpackt und `pruefen` mit Rückgabewert 0 abschließt, hat alle im Bericht erfassten Dateien unverändert.
Fehlende oder abweichende Dateien ergeben Rückgabewert 1.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tarfile
from pathlib import Path

def sha256(p: Path) -> str:              # bewusst eigene Kopie (ablage.sha256): läuft beim Empfänger ohne Repository
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def packen(job: Path, ziel: Path) -> Path:
    fall = job.name
    if not (job / f"{fall}_bericht.json").exists():
        raise SystemExit(f"{fall}: kein Laufbericht; zuerst python -m klimacheck_web.bericht {fall}")
    ziel.mkdir(parents=True, exist_ok=True)
    tar = ziel / f"{fall}_roh.tar"
    if tar.exists():
        raise SystemExit(f"{tar} gibt es schon")
    with tarfile.open(tar, "w") as t:
        for p in sorted(job.iterdir()):                 # alles, was der Bericht prüft, plus der Bericht selbst
            if p.name == "vergleich" or p.suffix == ".pid":
                continue
            t.add(p, arcname=f"{fall}/{p.name}")
    (ziel / f"{fall}_roh.sha256").write_text(f"{sha256(tar)}  {tar.name}\n", encoding="utf-8")
    return tar


def pruefen(ordner: Path, bericht: Path | None) -> int:
    fall = ordner.name
    bericht = bericht or ordner / f"{fall}_bericht.json"
    soll = json.loads(bericht.read_text(encoding="utf-8"))["lauf"]["pruefsummen"]
    fehlt, falsch, gut = [], [], 0
    for rel, h in soll.items():
        p = ordner / rel
        if not p.exists():
            fehlt.append(rel)
        elif sha256(p) != h:
            falsch.append(rel)
        else:
            gut += 1
    print(f"{fall}: {gut} gleich, {len(falsch)} abweichend, {len(fehlt)} fehlen (Bericht {bericht.name})")
    for r in falsch:
        print(f"  ABWEICHEND {r}")
    for r in fehlt:
        print(f"  fehlt      {r}")
    return 1 if falsch or fehlt else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    u = ap.add_subparsers(dest="was", required=True)
    a = u.add_parser("packen"); a.add_argument("job", type=Path); a.add_argument("--ziel", type=Path)
    b = u.add_parser("pruefen"); b.add_argument("ordner", type=Path); b.add_argument("--bericht", type=Path)
    x = ap.parse_args(argv)
    if x.was == "packen":
        print(packen(x.job.resolve(), (x.ziel or x.job.resolve().parents[1] / "LIEFERUNG")))
        return 0
    return pruefen(x.ordner, x.bericht)


if __name__ == "__main__":
    sys.exit(main())
