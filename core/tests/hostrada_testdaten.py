"""Synthetische HOSTRADA-Monatsdateien im Aufbau der Originale (Juni 2026 gelesen, Projektleiter 22.12.2026).

Dimensionen time, Y, X; X/Y float32 in m, aufsteigend, 1000 m; time float64 „days since 1949-12-01T00:00:00+00:00“,
proleptic_gregorian; Werte ganzzahlig mit scale_factor 0,1 (ps: int32 in hPa, units „Pa“ wie im Original).
"""
from __future__ import annotations

import calendar
from datetime import datetime
from pathlib import Path

import numpy as np

from klimacheck_core import hostrada

SKALA = {"tas": 0.1, "hurs": 0.1, "tdew": 0.1, "mixr": 0.1, "sfcWind": 0.1, "rsds": 0.1, "uhi": 0.1,
         "ps": None, "psl": None, "sfcWind_direction": None, "clt": None}
EINHEIT = {"ps": "Pa", "psl": "Pa", "tas": "degC", "rsds": "W m-2", "clt": "octa"}


def monat_schreiben(daten: Path, var: str, jahr: int, monat: int, wert, x0: float = 3914500.0, y0: float = 2670500.0,
                    nx: int = 5, ny: int = 5, luecke: int | None = None, fehlwert: int | None = None) -> Path:
    """wert(zeit_utc: datetime, ix, iy) → Wert in physikalischer Einheit (ps in hPa). nx und ny dürfen verschieden
    sein (Feld [time, Y, X] wie im Original); Vorgabe 5 × 5 mit der Liebig-Zelle bei ix = iy = 2, nicht quadratisch
    in test_hostrada.Zellwerte.test_nicht_quadratisches_raster_spalte_und_zeile_getrennt."""
    from netCDF4 import Dataset, date2num
    p = hostrada.wurzel(daten) / hostrada.VERZEICHNIS[var] / hostrada.dateiname(var, jahr, monat)
    p.parent.mkdir(parents=True, exist_ok=True)
    tage = calendar.monthrange(jahr, monat)[1]
    zeiten = [datetime(jahr, monat, 1 + h // 24, h % 24) for h in range(tage * 24)]
    if luecke is not None:
        zeiten.pop(luecke)
    with Dataset(p, "w") as d:
        d.createDimension("time", None)
        d.createDimension("Y", ny)
        d.createDimension("X", nx)
        d.createVariable("X", "f4", ("X",), )[:] = x0 + 1000.0 * np.arange(nx)
        d.createVariable("Y", "f4", ("Y",))[:] = y0 + 1000.0 * np.arange(ny)
        t = d.createVariable("time", "f8", ("time",))
        t.units, t.calendar = "days since 1949-12-01T00:00:00+00:00", "proleptic_gregorian"
        t[:] = date2num(zeiten, t.units, t.calendar)
        typ = "i2" if SKALA[var] else "i4"
        v = d.createVariable(var, typ, ("time", "Y", "X"), fill_value=-9999)
        v.units = EINHEIT.get(var, "1")
        v.cell_methods = "time: mean" if var == "rsds" else "time: point"
        if SKALA[var]:
            v.scale_factor = SKALA[var]
        feld = np.array([[[wert(z, ix, iy) for ix in range(nx)] for iy in range(ny)] for z in zeiten], dtype=float)
        if fehlwert is not None:
            feld[fehlwert, 2, 2] = np.nan
        v[:] = np.ma.masked_invalid(np.round(feld, 1))
    return p
