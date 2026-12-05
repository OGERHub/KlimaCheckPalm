"""Baummaßvorschläge aus dem gezeichneten Kronenkreis und dem DOM-DGM-Raster."""

from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np
import rasterio
from rasterio.errors import WindowError
from rasterio.windows import Window, from_bounds

from .meldungen import Meldung
from .standort import welt_zu_modell

RASTER = "dom_objekthoehe_m.tif"
METADATEN = "dom_baumhoehen"
# Annahmen für eine eingezeichnete Einzelkrone. Die Schwellen trennen Boden und Einzelpixel aus.
MIN_HOEHE_M = 2.0
MIN_FLAECHE_M2 = 3.0
PERZENTIL = 95


def verfuegbar(paket: Path, kopf: dict) -> bool:
    return bool(kopf.get(METADATEN)) and (paket / RASTER).is_file()


def vorschlag(paket: Path, kopf: dict, s, x: float, y: float, radius: float) -> dict:
    if not verfuegbar(paket, kopf):
        raise Meldung("msg.dom.unavailable", "Für dieses Standortpaket fehlt die DOM-DGM-Objekthöhe")
    if not all(map(math.isfinite, (x, y, radius))) or radius <= 0:
        raise Meldung("msg.dom.circle_invalid", "Zeichne einen Kreis mit positivem Radius")
    u, v = welt_zu_modell(s, x, y)
    ny, nx = s.form
    if not (radius <= u <= nx * s.zelle - radius and radius <= v <= ny * s.zelle - radius):
        raise Meldung("msg.dom.circle_outside", "Der Kronenkreis muss vollständig im Auswertekern liegen")
    if s.gebaeude_hoehe[ny - 1 - int(v / s.zelle), int(u / s.zelle)] > 0:
        raise Meldung("msg.dom.trunk_on_building", "Die Stammposition liegt auf einem Gebäude")

    p = paket / RASTER
    beleg = kopf[METADATEN]
    with p.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != beleg.get("sha256"):
            raise Meldung("msg.dom.raster_invalid", "Das DOM-DGM-Raster stimmt nicht mit seinem Beleg überein")
    with rasterio.open(p) as r:
        if r.crs is None or r.crs.to_epsg() != s.epsg or not r.transform.is_rectilinear:
            raise Meldung("msg.dom.raster_invalid", "Das DOM-DGM-Raster stimmt nicht mit seinem Beleg überein")
        a = from_bounds(x - radius, y - radius, x + radius, y + radius, r.transform)
        ix, iy = math.floor(a.col_off), math.floor(a.row_off)
        fenster = Window(ix, iy, math.ceil(a.col_off + a.width) - ix, math.ceil(a.row_off + a.height) - iy)
        try:
            fenster = fenster.intersection(Window(0, 0, r.width, r.height))
        except WindowError as exc:
            raise Meldung("msg.dom.raster_invalid", "Das Raster deckt den Auswertekern nicht ab") from exc
        hoehen = r.read(1, window=fenster, masked=True).astype("float32").filled(np.nan)
        transform = r.window_transform(fenster)
    rr, cc = np.indices(hoehen.shape)
    xx, yy = transform @ (cc + 0.5, rr + 0.5)
    im_kreis = (xx - x)**2 + (yy - y)**2 <= radius**2
    maske = im_kreis & np.isfinite(hoehen) & (hoehen >= MIN_HOEHE_M)
    u, v = welt_zu_modell(s, xx[maske], yy[maske])
    j, i = np.floor(u / s.zelle).astype(int), ny - 1 - np.floor(v / s.zelle).astype(int)
    werte = hoehen[maske][s.gebaeude_hoehe[i, j] == 0]
    flaeche = len(werte) * abs(transform.a * transform.e)
    if flaeche < MIN_FLAECHE_M2:
        raise Meldung("msg.dom.no_crown_signal", "Im Kreis gibt es zu wenig auswertbare Objekthöhe")
    return {"hoehe": round(float(np.percentile(werte, PERZENTIL)), 2),
            "kronendurchmesser": round(2 * radius, 2), "flaeche_m2": round(flaeche, 2),
            "verfahren": "dom1_minus_dgm1", "perzentil": PERZENTIL, "radius_m": radius,
            "raster_sha256": beleg["sha256"]}
