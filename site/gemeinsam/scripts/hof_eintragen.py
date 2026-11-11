#!/usr/bin/env python3
"""Hofgrenze (hof_heliosschule.geojson) in die Ebene campus_edit des Kartierungs-GeoPackages schreiben.

Ersetzt ein vorhandenes Objekt gleichen Namens, andere Objekte bleiben. Danach liefert
  standortpaket_exportieren.py --kern-ebene campus_edit
das dynamische PALM-Gebiet als umschließendes, nordorientiertes Rechteck des Hofs.
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import fiona
from shapely.geometry import MultiPolygon, mapping, shape

sys.path.insert(0, str(Path(__file__).parent))
import import_referenzen as imp  # noqa: E402
from standort_konfig import HOF, ROOT  # noqa: E402,F401


def eintragen(gpkg: Path = imp.GPKG, quelle: Path = HOF) -> dict:
    if not gpkg.exists():
        from gpkg_anlegen import anlegen
        anlegen(gpkg)
    fc = json.loads(quelle.read_text(encoding="utf-8"))
    f = fc["features"][0]
    geom = shape(f["geometry"])
    if not geom.is_valid:
        raise ValueError("Hofpolygon ungültig")
    if not geom.within(imp.BBOX):
        raise ValueError("Hof liegt nicht vollständig im Untersuchungsgebiet")
    p = f["properties"]
    with sqlite3.connect(gpkg) as con:
        con.execute('DELETE FROM "campus_edit" WHERE name = ?', (p["name"],))
    with fiona.open(gpkg, "a", layer="campus_edit") as db:
        db.write({"geometry": mapping(MultiPolygon([geom])),
                  "properties": {"name": p["name"], "quelle": p["quelle"], "pruefstatus": p["pruefstatus"],
                                 "notiz": p["notiz"]}})
    x0, y0, x1, y1 = geom.bounds
    return {"name": p["name"], "flaeche_m2": round(geom.area, 1),
            "rechteck_m": [round(x1 - x0, 1), round(y1 - y0, 1)],
            "abstand_zum_aoi_rand_m": round(min(x0 - imp.AOI[0], y0 - imp.AOI[1], imp.AOI[2] - x1, imp.AOI[3] - y1), 1)}


if __name__ == "__main__":
    print(json.dumps(eintragen(), ensure_ascii=False, indent=2))
