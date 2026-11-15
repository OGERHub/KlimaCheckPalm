#!/usr/bin/env python3
"""Absturz im Gebäudemodell (USM) eingrenzen: Varianten eines Falls mit geändertem Static Driver.

  $PY validation/palm/usm_bisektion.py <quellfall> [--jobs ~/dev/_palm_runs/JOBS] [--spinup 3600]

Anlass: kc_liebig_ist_2 bricht im ersten Vorlauf-Schritt mit SIGFPE in urban_surface_mod.f90:5097 ab
(rad_net_l mit t_surf_*_p**4). gebaeude_pruefen.py fand 110 Gründachzellen (Wandanteil 0, Grün-Parameter
aus der Vorgabe des Gebäudetyps) und 167 Glasdachzellen (Fensteranteil 1). Je Variante entsteht ein Jobordner
<quellfall>_u<n> mit kopiertem p3d (Vorlauf verkürzt, end_time = 0) und dynamischem Treiber und einem
geänderten Static Driver. Ausgegeben werden die palmrun-Aufrufe; gerechnet wird nichts.

  u0  Kontrolle: unverändert (muss abstürzen, sonst ist der Absturz nicht reproduzierbar)
  u1  ohne Gründach: Grünanteil Dach 0, Wand übernimmt
  u2  ohne Glasdach: Dächer mit Fensteranteil 1 werden Wand
  u3  u1 und u2
  u4  ohne eigene Gebäudeparameter: alle building_*-Felder Füllwert (Vorgaben des Gebäudetyps)
  u5  Gebäude unter 2 m auf 2 m angehoben (Liebig: 84 Zellen mit 1 m Höhe, auf 1–3 m Gelände)
"""
from __future__ import annotations

import argparse
import re
import shutil
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

FELDER = ("building_fraction", "building_heat_capacity", "building_heat_conductivity", "building_thickness",
          "building_albedo_type", "building_emissivity", "building_roughness_length", "building_transmissivity",
          "building_general_pars")
DACH, DACHFENSTER, GRUENDACH = 2, 5, 8


def ohne_gruendach(nc):
    f = nc["building_fraction"]; f.set_auto_mask(False); a = f[:]; fv = f._FillValue
    sel = (a[GRUENDACH] != fv) & (a[GRUENDACH] > 0)
    a[DACH][sel] = 1.0 - np.where(a[DACHFENSTER][sel] != fv, a[DACHFENSTER][sel], 0)
    a[GRUENDACH][sel] = 0.0
    f[:] = a
    return int(sel.sum())


def ohne_glasdach(nc):
    f = nc["building_fraction"]; f.set_auto_mask(False); a = f[:]; fv = f._FillValue
    sel = (a[DACHFENSTER] != fv) & (a[DACHFENSTER] >= 0.999)
    a[DACH][sel] = 1.0
    a[DACHFENSTER][sel] = 0.0
    a[GRUENDACH][sel & (a[GRUENDACH] != fv)] = 0.0
    f[:] = a
    return int(sel.sum())


def ohne_parameter(nc):
    n = 0
    for name in FELDER:
        if name in nc.variables:
            v = nc[name]; v.set_auto_mask(False)
            v[:] = np.full(v.shape, v._FillValue, dtype=v.dtype)
            n += 1
    return n


def niedrige_gebaeude(nc, mindest=2.0):
    v = nc["buildings_2d"]; v.set_auto_mask(False); a = v[:]
    sel = (a != v._FillValue) & (a > 0) & (a < mindest)
    a[sel] = mindest
    v[:] = a
    return int(sel.sum())


VARIANTEN = {"u0": [], "u1": [ohne_gruendach], "u2": [ohne_glasdach], "u3": [ohne_gruendach, ohne_glasdach],
             "u4": [ohne_parameter], "u5": [niedrige_gebaeude]}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("fall")
    ap.add_argument("--jobs", type=Path, default=Path("~/dev/_palm_runs/JOBS").expanduser())
    ap.add_argument("--spinup", type=float, default=3600.0, help="Vorlauf in s (Absturz kam im ersten Schritt)")
    ap.add_argument("--varianten", nargs="*", default=list(VARIANTEN))
    a = ap.parse_args()
    q = a.jobs / a.fall / "INPUT"
    for v in a.varianten:
        neu = f"{a.fall}_{v}"
        ziel = a.jobs / neu / "INPUT"
        if ziel.parent.exists():
            raise SystemExit(f"{ziel.parent} gibt es schon")
        ziel.mkdir(parents=True)
        p3d = (q / f"{a.fall}_p3d").read_text()
        p3d = re.sub(r"spinup_time\s*=\s*[\d.]+", f"spinup_time          = {a.spinup}", p3d)
        p3d = re.sub(r"end_time\s*=\s*[\d.]+", "end_time            = 0.0", p3d)
        (ziel / f"{neu}_p3d").write_text(p3d)
        if (q / f"{a.fall}_dynamic").exists():
            shutil.copy2(q / f"{a.fall}_dynamic", ziel / f"{neu}_dynamic")
        shutil.copy2(q / f"{a.fall}_static", ziel / f"{neu}_static")
        with Dataset(ziel / f"{neu}_static", "r+") as nc:
            wirkung = [f"{fn.__name__}: {fn(nc)}" for fn in VARIANTEN[v]]
        (ziel.parent / "BISEKTION.txt").write_text(f"Quelle {a.fall}; Variante {v}; {wirkung}\n")
        print(f"{neu}: {wirkung or 'unverändert'}")
    print("\nRechnen (nacheinander, je wenige Minuten bis Absturz oder Ende des Vorlaufs):")
    for v in a.varianten:
        n = f"{a.fall}_{v}"
        print(f"cd ~/dev/_palm_runs && ~/dev/_palm_build/bin/palmrun -r {n} -c gfortran_default -a \"d3#\" -X 4 -v -z "
              f"< /dev/null > {a.jobs}/{n}/palmrun.log 2>&1; grep -m1 -o 'f90:[0-9]*\\|palmrun finished' {a.jobs}/{n}/palmrun.log")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
