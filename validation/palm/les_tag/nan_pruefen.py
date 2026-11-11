#!/usr/bin/env python3
"""NaN/Inf und Extremwerte je Ausgabezeit in einer PALM-xy-Datei zählen (Absturzdiagnose).

  python3 nan_pruefen.py <datei_xy.nc> [variable ...]
"""
import sys

import numpy as np
from netCDF4 import Dataset

d = Dataset(sys.argv[1])
namen = sys.argv[2:] or [n for n in d.variables if n.endswith("_xy") and d[n].ndim >= 3]
t = d["time"][:]
for n in namen:
    v = d[n]
    for i in range(len(t)):
        a = np.ma.filled(v[i], np.nan).astype(float)
        fuell = np.abs(a) > 1e5
        a[fuell] = np.nan
        nan = int(np.isnan(np.ma.filled(v[i], 0.0).astype(float)).sum())
        ok = a[np.isfinite(a)]
        print(f"{n:14s} t={float(t[i]):9.0f} s  NaN {nan:6d}  min {ok.min() if ok.size else float('nan'):9.2f}  "
              f"max {ok.max() if ok.size else float('nan'):9.2f}")
