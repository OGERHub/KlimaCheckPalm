"""Standortkonfiguration für alle Import- und Exportskripte in site/gemeinsam/scripts.

Welcher Standort gemeint ist, entscheidet der Standortordner KC_SITE_ROOT (setzt site/standort.sh);
ohne ihn gilt site/helios-autoimport (für alte Aufrufe und Tests). Seine standort.json ersetzt die
Vorgaben unten; "land" (NRW, HE) wählt den Landesadapter.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(os.environ.get("KC_SITE_ROOT") or Path(__file__).resolve().parents[2] / "helios-autoimport").resolve()

VORGABE = {
    "name": "heliosschule_koeln",
    "titel": "Heliosschule",
    "gpkg": "data/helios_kartierung.gpkg",
    "hof": "hof_heliosschule.geojson",
    "puffer_m": 50.0,
    "land": "NRW",
    "lizenz_geobasis": "Datenlizenz Deutschland – Zero – Version 2.0 (dl-de/zero-2-0)",
}

KONFIG = dict(VORGABE)
_datei = ROOT / "standort.json"
if _datei.exists():
    KONFIG.update(json.loads(_datei.read_text(encoding="utf-8")))

GPKG = ROOT / KONFIG["gpkg"]
HOF = ROOT / KONFIG["hof"]


def gebiet(hof_ring=None, puffer=0.0, mitte=None, fenster=None) -> tuple:
    """Importgebiet (x0, y0, x1, y1) in EPSG:25832, auf ganze Meter nach außen gerundet.

    Rechteck um den Hof-Ring plus Puffer; mit fenster zusätzlich ein Quadrat dieser Kantenlänge um
    mitte (sonst um die Hofmitte). Ergebnis = umschließendes Rechteck beider."""
    import math
    boxen = []
    if hof_ring:
        xs = [q[0] for q in hof_ring]; ys = [q[1] for q in hof_ring]
        boxen.append((min(xs) - puffer, min(ys) - puffer, max(xs) + puffer, max(ys) + puffer))
    if fenster:
        if mitte is None:
            if not boxen:
                raise ValueError("fenster_m ohne mitte_epsg25832 und ohne Hof")
            b = boxen[0]; mitte = ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2)
        h = float(fenster) / 2
        boxen.append((mitte[0] - h, mitte[1] - h, mitte[0] + h, mitte[1] + h))
    if not boxen:
        raise ValueError("Weder Hof noch Mitte/Fenster: Untersuchungsgebiet unbestimmt")
    return (float(math.floor(min(b[0] for b in boxen))), float(math.floor(min(b[1] for b in boxen))),
            float(math.ceil(max(b[2] for b in boxen))), float(math.ceil(max(b[3] for b in boxen))))
