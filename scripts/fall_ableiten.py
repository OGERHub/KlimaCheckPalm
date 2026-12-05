#!/usr/bin/env python3
"""Neuen Fall aus dem eingefrorenen Rezept eines vorhandenen Falls ableiten (z. B. Strahlungslauf zu einer LES).

Alle Rechenwerte und Eingaben bleiben gleich; geändert werden nur Fallkennung und die ausdrücklich
genannten Werte (``--modus``). Das Laden prüft die Prüfsummen der Eingaben: Haben sich Paket, Szenario
oder Antrieb seit dem Ausgangsfall geändert, bricht es ab, statt einen scheinbar gleichen Fall zu bauen.

    $PY scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche

Danach rechnen wie jeden gebauten Fall (Weboberfläche oder Batch).
"""
from __future__ import annotations

import argparse
import copy
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "core"), str(REPO / "web"), str(REPO / "validation/palm/les_tag")]
from klimacheck_core import fallrezept  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402


def ableiten(rezept: dict, fall: str, *, modus: str | None = None) -> dict:
    d = copy.deepcopy(rezept)
    if fall == d["fall"]:
        raise ValueError(sprachmodul.text("cli.derive.new_id_required", sprache=sprachmodul.kommandozeilensprache()))
    d["notizen"] = {**d["notizen"], "abgeleitet_von": d["fall"]}
    d["fall"] = fall
    if modus is not None:
        d["rechnung"]["modus"] = modus
    return fallrezept.pruefen(d)


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)
    text = lambda k, **p: sprachmodul.text(f"cli.derive.{k}", p, sprache)
    a = argparse.ArgumentParser(description=text("description"))
    a.add_argument("--von", required=True, help=text("from_case"))
    a.add_argument("--fall", required=True, help=text("case"))
    a.add_argument("--modus", choices=("les", "oberflaeche"), help=text("mode"))
    a.add_argument("--jobs", default=os.environ.get("KC_JOBS"), help=text("jobs"))
    a.add_argument("--nur-rezept", action="store_true", help=text("recipe_only"))
    a.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    o = a.parse_args(argv)
    sprache = sprachmodul.kommandozeilensprache(o.sprache)
    jobs = Path(o.jobs or "~/dev/_palm_runs/JOBS").expanduser()
    quelle = jobs / o.von / f"{o.von}_rezept.json"
    d = ableiten(fallrezept.laden(quelle), o.fall, modus=o.modus)
    if (jobs / o.fall / f"{o.fall}_fall.json").exists():
        raise SystemExit(text("already_built"))
    pfad = fallrezept.speichern(d)
    print(text("recipe_written", path=str(pfad), source=o.von, mode=d["rechnung"]["modus"]))
    if o.nur_rezept:
        return 0
    import fall_bauen
    bau_args = ["--rezept", str(pfad)] + (["--sprache", o.sprache] if o.sprache else [])
    fall_bauen.main(bau_args)
    return 0


if __name__ == "__main__":
    sys.exit(main())
