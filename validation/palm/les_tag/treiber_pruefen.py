"""Dynamischen Treiber (PALM-meteo) auf NaN, Inf und Extremwerte prüfen.

  python3 treiber_pruefen.py <fall>_dynamic [<fall2>_dynamic]

Je Variable: Anzahl nicht endlicher Werte (Füllwerte ausgenommen), Minimum, Maximum.
Bei zwei Dateien zusätzlich die größte Abweichung je gemeinsamer Variable.
Hintergrund: calc_ol (surface_layer_fluxes_mod.f90:817) bricht unter -ffpe-trap=invalid ab, wenn
rib oder ol schon NaN sind; die NaN müssen also früher entstehen (Anfangsfelder oder Ränder).
"""
import sys

import numpy as np
from netCDF4 import Dataset


def bericht(pfad):
    aus = {}
    with Dataset(pfad) as nc:
        for n in sorted(nc.variables):
            if nc[n].dtype.kind not in "fi" or nc[n].ndim == 0:
                continue
            v = nc[n]; v.set_auto_mask(False)
            roh = np.asarray(v[:], dtype=float)
            fv = getattr(v, "_FillValue", None)
            schlecht = int((~np.isfinite(roh)).sum()) if fv is None or np.isfinite(fv) else 0
            a = roh if fv is None else np.where(roh == fv, np.nan, roh)
            gut = a[np.isfinite(a)]
            aus[n] = (schlecht, float(gut.min()) if gut.size else np.nan, float(gut.max()) if gut.size else np.nan, a)
            print(f"{n:32s} nicht endlich {schlecht:8d}  min {aus[n][1]:12.4g}  max {aus[n][2]:12.4g}  {v.shape}")
    return aus


a = bericht(sys.argv[1])
if len(sys.argv) > 2:
    print("---", sys.argv[2])
    b = bericht(sys.argv[2])
    print("--- größte Abweichung")
    for n in sorted(set(a) & set(b)):
        x, y = a[n][3], b[n][3]
        if x.shape == y.shape:
            d = np.nanmax(np.abs(x - y)) if np.isfinite(x - y).any() else np.nan
            print(f"{n:32s} {d:12.4g}")
        else:
            print(f"{n:32s} Form {x.shape} gegen {y.shape}")
