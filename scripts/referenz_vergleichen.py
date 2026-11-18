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
from klimacheck_core.referenzvergleich import palm_parallel, static_vergleichen  # noqa: E402
from klimacheck_core.referenzzustand import aufloesen  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paket", type=Path)
    parser.add_argument("--static-a", type=Path)
    parser.add_argument("--static-b", type=Path)
    parser.add_argument("--bestand", type=Path, default=REPO / "core/klimacheck_core/materialdatenbank.json")
    parser.add_argument("--dz", type=float)
    args = parser.parse_args()
    if args.static_a or args.static_b:
        if not (args.static_a and args.static_b) or args.paket or args.dz is not None:
            parser.error("--static-a und --static-b gemeinsam und ohne --paket/--dz verwenden")
        result = static_vergleichen(args.static_a, args.static_b)
    else:
        if args.paket is None or args.dz is None or not 0 < args.dz < float("inf"):
            parser.error("--paket und eine endliche positive --dz sind erforderlich")
        scene = lade_paket(args.paket)
        db = json.loads(args.bestand.read_text())
        ref = aufloesen(scene, lade_katalog(), db, herkunft={"paket": str(args.paket)})
        result = palm_parallel(scene, ref, dz=args.dz)
    print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
    return 1 if result["abweichend"] or result["fehlt"] or result.get("metadatenabweichungen") else 0


if __name__ == "__main__":
    raise SystemExit(main())
