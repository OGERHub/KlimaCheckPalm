#!/usr/bin/env python3
"""Parameter eines Laufs aus seinem Namen oder seiner Kennung; mit zwei Läufen die Unterschiede (creu 29.12.2026).

  PYTHONPATH=core:web python scripts/kennung.py <lauf|kennung> [<zweiter lauf|kennung>] [--sprache en]

Quelle ist das Rezept im Laufordner, sonst in der Ablage (lauf/), sonst das Register
<KC_DATEN>/laufkennungen/<kennung>.json. Die Zeilen sind dieselben wie im Knopf „Parameter“ der Oberfläche und in
<fall>_kennung.txt (Speicher.kennung_text). Mit zwei Läufen folgen die Rechenparameter, in denen sich der zweite
vom ersten unterscheidet (erster → zweiter). Auch alte Laufnamen (kc_…_<n>): die Kennung wird aus dem Rezept
berechnet. Schreibt nichts.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

from klimacheck_core import laufkennung as lk  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402


def _name(sp, x: str) -> str:
    """Eine reine Kennung über das Register in den Laufnamen übersetzen."""
    e = lk.register_lesen(sp.daten, x) if lk.KENNUNG.match(x) else None
    return e["fall"] if e else x


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)

    def text(key, **params):
        return sprachmodul.text(key, params, sprache)

    ap = argparse.ArgumentParser(description=text("cli.run_id.description"))
    ap.add_argument("lauf", help=text("cli.run_id.run"))
    ap.add_argument("zweiter", nargs="?", help=text("cli.run_id.other"))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(), help=text("cli.help.language"))
    a = ap.parse_args(argv)
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    try:
        erster = _name(sp, a.lauf)
        e = sp._kennung_eintrag(erster)
        print(sp.kennung_text(e, e.get("fall_json"), sprache), end="")
        if a.zweiter:
            zweiter = _name(sp, a.zweiter)
            d = sp.lauf_kennung(zweiter, erster, sprache)
            print()
            if not d["unterschiede"]:
                print(text("ui.run_id.no_differences", case_id=erster))
            else:
                print(f"{erster} → {zweiter}")
                breite = max(len(u["feld"]) for u in d["unterschiede"])
                for u in d["unterschiede"]:
                    print(f"{u['feld']:<{breite}}  {u['b']} → {u['a']}")
    except Meldung as m:
        print(sprachmodul.meldungstext(m.code, m.params, sprache), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
