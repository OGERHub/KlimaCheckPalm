#!/usr/bin/env python3
"""Gesamte Pipeline rein lesend als JSON ausgeben; keine Modelle starten."""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "web"))
from klimacheck_core import ablage  # noqa: E402
from klimacheck_web.pipeline import uebersicht  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--jobs", type=Path)
    ap.add_argument("--batches", type=Path)
    ap.add_argument("--palm-arbeit", type=Path)
    a = ap.parse_args()
    print(json.dumps(uebersicht(SimpleNamespace(jobs=a.jobs or ablage.jobs(),
                                               batches=a.batches or ablage.unter("KC_BATCHES", "batches"),
                                               palm_arbeit=a.palm_arbeit or ablage.laeufe())),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
