#!/usr/bin/env python3
"""Parallelvergleich Standort/Referenzzustand, ohne Dateien oder Modelle zu ändern.

PALM-Bäume benötigen den vorhandenen externen palm_csd-Adapter; dessen Nutzung
bedarf außerhalb des Repositorys einer konkreten Freigabe. JSON-Bericht auf stdout.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.referenzvergleich import palm_parallel  # noqa: E402
from klimacheck_core.referenzzustand import aufloesen  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket", type=Path, required=True)
    parser.add_argument("--bestand", type=Path, default=REPO / "core/klimacheck_core/materialdatenbank.json")
    parser.add_argument("--dz", type=float, required=True)
    args = parser.parse_args()
    if args.dz <= 0:
        parser.error("--dz muss positiv sein")
    scene = lade_paket(args.paket)
    db = json.loads(args.bestand.read_text())
    ref = aufloesen(scene, lade_katalog(), db, herkunft={"paket": str(args.paket)})
    result = palm_parallel(scene, ref, dz=args.dz)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if result["abweichend"] or result["fehlt"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
