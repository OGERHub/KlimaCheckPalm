#!/usr/bin/env python3
"""Gebäudeparameter eines Static Drivers auf Zustände prüfen, an denen das PALM-USM scheitern kann.

  python3 validation/palm/gebaeude_pruefen.py <fall>_static [<fall2>_static]

Anlass: kc_liebig_ist_2 bricht im ersten Vorlauf-Schritt mit SIGFPE in urban_surface_mod.f90:5097 ab
(rad_net_l mit t_surf_*_p**4). Geprüft wird je Flächenart (Index 0–8 der building_*-Felder, wie
palm_treiber.py sie schreibt: 0/1/2 Wand EG, Wand OG, Dach; +3 Fenster; +6 Grün):
  - nicht endliche Werte und Füllwerte in Zellen, deren Anteil (building_fraction) gesetzt ist;
  - Anteile, deren Summe je Ebene nicht 1 ist, und Flächen mit Wandanteil 0;
  - Zeitschrittgrenze der Wärmeleitung je Schicht, rho_c · dz² / lambda · 0,125 (wie usm_timestep,
    urban_surface_mod.f90 Z. 5326–5354). PALM berücksichtigt sie nur, wenn der Anteil > 0 ist, rechnet die
    Wandschichten aber für alle Flächen (usm_wall_heat_model, Z. 3733–3768).
"""
import sys

import numpy as np
from netCDF4 import Dataset

ART = ["Wand EG", "Wand OG", "Dach", "Fenster EG", "Fenster OG", "Dachfenster", "Grün EG", "Grün OG", "Gründach"]


def feld(nc, n):
    if n not in nc.variables:
        return None
    v = nc[n]; v.set_auto_mask(False)
    a = np.asarray(v[:], dtype=float)
    fv = getattr(v, "_FillValue", None)
    return a, (None if fv is None else float(fv))


def pruefen(pfad):
    print(f"=== {pfad}")
    with Dataset(pfad) as nc:
        fr = feld(nc, "building_fraction")
        if fr is None:
            print("keine building_fraction (Gebäudewerte aus building_type); nichts zu prüfen")
            return
        f, ffv = fr
        gesetzt = f != ffv
        for n in ("building_heat_capacity", "building_heat_conductivity", "building_thickness",
                  "building_emissivity", "building_albedo_type"):
            r = feld(nc, n)
            if r is None:
                continue
            a, fv = r
            nichtendlich = int((~np.isfinite(a)).sum())
            print(f"{n:28s} nicht endlich {nichtendlich}")
            for i in range(min(9, a.shape[0])):
                sel = gesetzt[i] & (f[i] > 0)
                if not sel.any():
                    continue
                x = a[i][..., sel] if a.ndim == 4 else a[i][sel]
                fuell = int((x == fv).sum()) if fv is not None else 0
                if fuell:
                    print(f"   {ART[i]:12s} Anteil > 0, aber Füllwert: {fuell} Werte")
        for st, (w, fe, gr) in enumerate(((0, 3, 6), (1, 4, 7), (2, 5, 8))):
            sel = gesetzt[w]
            if not sel.any():
                continue
            s = f[w][sel] + f[fe][sel] + np.where(gesetzt[gr][sel], f[gr][sel], 0)
            print(f"Ebene {ART[w]:8s}: {int(sel.sum())} Zellen, Summe≠1: {int((abs(s - 1) > 1e-4).sum())}, "
                  f"Wandanteil 0: {int((f[w][sel] == 0).sum())}, Fensteranteil 1: {int((f[fe][sel] >= 1).sum())}")
        rc, lam, th = (feld(nc, n) for n in ("building_heat_capacity", "building_heat_conductivity",
                                               "building_thickness"))
        if rc and lam and th:
            dz = th[0]          # Dicke je Schicht (PALM: zw(k) = zw(k-1) + Dicke(k)); vor 15.11.2026 kumuliert geschrieben
            dt = rc[0] / lam[0] * dz ** 2 * 0.125
            grenzen = {}
            for i in range(9):
                gueltig = gesetzt[i] & (rc[0][i] != rc[1]).all(axis=0)
                if not gueltig.any():
                    continue
                aktiv = gueltig & (f[i] > 0)
                d_alle = dt[i][:, gueltig].min()
                d_aktiv = dt[i][:, aktiv].min() if aktiv.any() else np.inf
                grenzen[i] = (d_alle, d_aktiv, int((gueltig & ~(f[i] > 0)).sum()))
                print(f"dt-Grenze {ART[i]:12s} alle Flächen {d_alle:9.3g} s, mit Anteil > 0 {d_aktiv:9.3g} s, "
                      f"Zellen ohne Anteil {grenzen[i][2]}")
            dt_palm = min(v[1] for v in grenzen.values())
            print(f"USM-Schritt nach PALM (nur Anteil > 0): {dt_palm:.3g} s; dt_lsm kann ihn weiter senken")
            for i, (d_alle, _, n0) in grenzen.items():
                if n0 and d_alle < dt_palm:
                    print(f"  WARNUNG {ART[i]}: {n0} Zellen ohne Anteil mit Grenze {d_alle:.3g} s < Schritt; "
                          "ihre Schichten werden trotzdem explizit gerechnet (instabil möglich)")


for p in sys.argv[1:]:
    pruefen(p)
