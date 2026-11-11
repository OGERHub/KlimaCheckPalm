#!/usr/bin/env python3
"""Zwei statische PALM-Treiber vergleichen: Variablen, Attribute, Werte (Diagnose).

  python3 static_vergleich.py A_static B_static
"""
import sys

import numpy as np
from netCDF4 import Dataset


def main(a: str, b: str) -> None:
    A, B = Dataset(a), Dataset(b)
    print("globale Attribute:")
    for k in sorted(set(A.ncattrs()) | set(B.ncattrs())):
        va, vb = getattr(A, k, "—"), getattr(B, k, "—")
        if str(va) != str(vb):
            print(f"  {k}: {va!r}  |  {vb!r}")
    print("Dimensionen:", {d: len(A.dimensions[d]) for d in A.dimensions}, "|",
          {d: len(B.dimensions[d]) for d in B.dimensions})
    for n in sorted(set(A.variables) | set(B.variables)):
        if n not in A.variables or n not in B.variables:
            print(f"{n:18s} nur in {'A' if n in A.variables else 'B'}")
            continue
        va, vb = A[n], B[n]
        att = {k for k in set(va.ncattrs()) | set(vb.ncattrs())
               if str(getattr(va, k, "—")) != str(getattr(vb, k, "—"))}
        if va.shape != vb.shape:
            print(f"{n:18s} Form {va.shape} | {vb.shape}"); continue
        if not va.shape:
            print(f"{n:18s} skalar, Attribute verschieden: {sorted(att)}" if att else f"{n:18s} gleich"); continue
        xa = np.ma.masked_array(va[:]).astype(float).filled(np.nan); xb = np.ma.masked_array(vb[:]).astype(float).filled(np.nan)
        ma, mb = np.isnan(xa), np.isnan(xb)
        diff = (ma != mb) | (~ma & ~mb & (np.abs(xa - xb) > 1e-6))
        txt = f"{n:18s} {va.dtype}/{vb.dtype} fill {getattr(va, '_FillValue', '—')}/{getattr(vb, '_FillValue', '—')}: "
        txt += "gleich" if not diff.any() else f"{int(diff.sum())} Werte verschieden (davon Füllwert-Lage {int((ma != mb).sum())})"
        if att:
            txt += f"; Attribute verschieden: " + ", ".join(f"{k}={getattr(va, k, '—')!r}|{getattr(vb, k, '—')!r}" for k in sorted(att))
        if diff.any() and n not in ("building_id",):
            i = tuple(np.argwhere(diff)[0])
            txt += f"; erstes bei {i}: {xa[i]} | {xb[i]}"
        print(txt)


if __name__ == "__main__":
    main(*sys.argv[1:3])
