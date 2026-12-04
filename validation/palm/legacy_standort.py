#!/usr/bin/env python3
"""Legacy-Hof v0.8 (geometry.json) als Standort bzw. Standortpaket.

Gleiche Lesart und Skalierung wie schulhof_synthetisch.szene_legacy (51 x 51 Patches,
Rechtecke in Anwendungsreihenfolge, nächster Nachbar auf lx x ly), aber in das
Bearbeitungsformat des Standorts statt direkt in PALM-Felder:

  Gebäude        gebaeude_hoehe, gebaeude_typ = 2 (wie bisher im Legacy-Treiber)
  Boden          Pflaster -> pflaster (6), Asphalt -> asphalt (4), Rasen/none -> rasen (3)
  Vegetation     Stufe 1 (Zellen): tree -> Baum, hedge -> Hecke, Höhe aus der Szene
  Herkunft       1 (Szene vorgegeben, kein Fallback)

Damit liefert core.palm_treiber für den Ist-Zustand dieselben PALM-Felder wie der
bisherige Treiber kc_les_0721_static (geprüft in test_legacy_standort.py); Szenarien
können Beläge, Zellvegetation, Parameterbäume und 3D-Pflanzen ergänzen.

  python3 legacy_standort.py --ziel $KC_DATEN/pakete/legacy_hof
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.standort import Standort, schreibe_paket  # noqa: E402

GEOMETRIE = Path(os.environ.get("KC_LEGACY_GEOMETRIE") or
                REPO / "legacy/klimacheck-v0.8/app/geometry.json").expanduser()
BODEN = {"Pflaster": 6, "Asphalt": 4, "Rasen": 3, "none": 3}
LEGACY_GEBAEUDETYP = 2


def standort_aus_legacy(pfad=GEOMETRIE, lx=100.0, ly=100.0, dx=1.0, lat=50.94, lon=6.96) -> Standort:
    n0 = 51
    P = np.arange(-25, 26)
    X0, Y0 = np.meshgrid(P, P)                                 # Zeile 0 = Süden (y = −25)
    ground = np.full((n0, n0), "Pflaster", dtype="<U20")
    obj = np.full((n0, n0), "none", dtype="<U20")
    bh = np.zeros((n0, n0)); vh = np.zeros((n0, n0))
    for x1, x2, y1, y2, g, o, _r, _w, b, v in json.loads(Path(pfad).read_text(encoding="utf-8")):
        m = (X0 >= x1) & (X0 <= x2) & (Y0 >= y1) & (Y0 <= y2)
        ground[m] = g; obj[m] = o; bh[m] = b; vh[m] = v
    nx, ny = int(round(lx / dx)), int(round(ly / dx))
    ix = np.minimum((np.arange(nx) + 0.5) * n0 // nx, n0 - 1).astype(int)
    iy = np.minimum((np.arange(ny) + 0.5) * n0 // ny, n0 - 1).astype(int)
    nord = lambda a: a[np.ix_(iy, ix)][::-1].copy()            # Kartenorientierung, Zeile 0 = Norden
    G, O, BH, VH = nord(ground), nord(obj), nord(bh), nord(vh)
    unbekannt = sorted(set(np.unique(G)) - set(BODEN))
    if unbekannt:
        raise ValueError(f"Legacy-Bodenarten ohne Zuordnung: {unbekannt}")
    geb = O == "building"
    boden = np.vectorize(BODEN.get)(G).astype(int)
    boden[geb] = 0
    veg_typ = np.where(O == "tree", 1, np.where(O == "hedge", 2, 0))
    from pyproj import Transformer
    x0, y0 = Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True).transform(lon, lat)
    return Standort("legacy_hof_v08", lat, lon, 25832, float(x0), float(y0), dx,
                    np.where(geb, BH, 0.0), boden, np.ones((ny, nx), int), [],
                    veg_typ=veg_typ, veg_hoehe=np.where(veg_typ > 0, VH, 0.0),
                    gebaeude_typ=np.where(geb, LEGACY_GEBAEUDETYP, 0))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ziel", required=True)
    ap.add_argument("--geometrie", default=str(GEOMETRIE))
    a = ap.parse_args()
    s = standort_aus_legacy(a.geometrie)
    schreibe_paket(s, Path(a.ziel).expanduser(), quellen=[
        {"inhalt": "Szene", "quelle": "legacy/klimacheck-v0.8/app/geometry.json (synthetischer Hof, kein realer Standort)"}],
        kopf_extra={"lage_synthetisch": True, "lage_bezug": "Südwestecke; Lage wie bisheriger Legacy-Treiber (50,94° N, 6,96° O)"})
    print(f"Standortpaket {a.ziel}: {s.form[1]} x {s.form[0]} Zellen, Gebäudezellen {int((s.gebaeude_hoehe > 0).sum())}, "
          f"Vegetationszellen {int((s.veg_typ > 0).sum())}")


if __name__ == "__main__":
    main()
