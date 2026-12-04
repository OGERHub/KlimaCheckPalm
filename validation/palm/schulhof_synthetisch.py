#!/usr/bin/env python3
"""Synthetischen Schulhof als PALM-Static-Driver (PIDS) schreiben.

Prüfszene für Laufzeitmessungen im PALM-Oberflächenmodus, kein realer Standort.
Variablennamen nach dem PALM Input Data Standard (PIDS), wie sie im
Beispielskript packages/static_driver/create_basic_static_driver.py
(PALM 25.10.1) verwendet werden. Alle Maße in Metern.

Aufruf:  python3 schulhof_synthetisch.py <ausgabedatei> [--lx 100 --ly 100 --dx 1.0]
         python3 schulhof_synthetisch.py <ausgabedatei> --legacy <geometry.json>

Mit --legacy wird die Szene aus legacy/klimacheck-v0.8/app/geometry.json
(51 x 51 Patches, Rechtecke in Anwendungsreihenfolge wie in core.py) gelesen
und waagrecht auf lx x ly skaliert (nächster Nachbar); Höhen bleiben
unverändert. Zuordnung: Pflaster -> paving stones (5), Asphalt -> asphalt (2),
Rasen -> short grass (3); Baum: LAD 1,0 m2/m3 von 40 % der Höhe bis zur Höhe;
Hecke: LAD 2,0 m2/m3 vom Boden bis zur Höhe. Diese LAD-Werte sind Annahmen.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
from netCDF4 import Dataset

FILL_F, FILL_I1, FILL_I4 = -9999.0, -127, -9999


def szene(lx: float, ly: float, dx: float):
    """Felder einer L-förmigen Schule mit Hof, Rasen und drei Bäumen."""
    nx, ny = int(round(lx / dx)), int(round(ly / dx))
    x = (np.arange(nx) + 0.5) * dx
    y = (np.arange(ny) + 0.5) * dx
    X, Y = np.meshgrid(x, y)  # Felder als [y, x]

    bid = np.full((ny, nx), FILL_I4, dtype=np.int32)
    bid[(Y >= ly - 20.0)] = 1                       # Nordflügel, 20 m tief
    bid[(X < 18.0) & (Y < ly - 20.0) & (Y >= 15.0)] = 2   # Westflügel, 18 m tief
    hoehe = np.where(bid > 0, 12.0, FILL_F).astype(np.float32)
    btyp = np.where(bid > 0, 2, FILL_I1).astype(np.int8)

    frei = bid < 0
    pav = np.full((ny, nx), FILL_I1, dtype=np.int8)
    veg = np.full((ny, nx), FILL_I1, dtype=np.int8)
    rasen = frei & (X >= 70.0)
    pav[frei & ~rasen] = 1      # Asphalt
    veg[rasen] = 3              # kurzes Gras
    soil = np.where(frei, 2, FILL_I1).astype(np.int8)

    frac = np.full((3, ny, nx), FILL_F, dtype=np.float32)
    frac[:, frei] = 0.0
    frac[0, rasen] = 1.0
    frac[1, frei & ~rasen] = 1.0

    # Drei Bäume: Kronenansatz 4 m, Kronenoberkante 12 m, Radius 4 m
    zlad = np.append(0.0, np.arange(dx / 2, 13.0, dx)).astype(np.float32)  # PALM-zu: 0 und Zellmitten
    lad = np.full((len(zlad), ny, nx), FILL_F, dtype=np.float32)
    for bx, by in [(40.0, 40.0), (55.0, 40.0), (85.0, 30.0)]:
        krone = (X - bx) ** 2 + (Y - by) ** 2 <= 4.0 ** 2
        for k, z in enumerate(zlad):
            lad[k][krone] = 1.0 if 4.0 <= z <= 12.0 else 0.0
    return dict(nx=nx, ny=ny, x=x, y=y, bid=bid, hoehe=hoehe, btyp=btyp, pav=pav,
                veg=veg, soil=soil, frac=frac, zlad=zlad, lad=lad)


def szene_legacy(pfad: str, lx: float, ly: float, dx: float):
    """Legacy-Szene v0.8 einlesen und auf das PALM-Gitter skalieren."""
    n0 = 51
    P = np.arange(-25, 26)
    X0, Y0 = np.meshgrid(P, P)
    ground = np.full((n0, n0), "Pflaster", dtype="<U20")
    obj = np.full((n0, n0), "none", dtype="<U20")
    bh = np.zeros((n0, n0)); vh = np.zeros((n0, n0))
    with open(pfad, encoding="utf-8") as fh:
        rechtecke = json.load(fh)
    for x1, x2, y1, y2, g, o, _r, _w, b, v in rechtecke:
        m = (X0 >= x1) & (X0 <= x2) & (Y0 >= y1) & (Y0 <= y2)
        ground[m] = g; obj[m] = o; bh[m] = b; vh[m] = v
    nx, ny = int(round(lx / dx)), int(round(ly / dx))
    ix = np.minimum((np.arange(nx) + 0.5) * n0 // nx, n0 - 1).astype(int)
    iy = np.minimum((np.arange(ny) + 0.5) * n0 // ny, n0 - 1).astype(int)
    G, O = ground[np.ix_(iy, ix)], obj[np.ix_(iy, ix)]
    BH, VH = bh[np.ix_(iy, ix)], vh[np.ix_(iy, ix)]

    geb = O == "building"
    bid = np.full((ny, nx), FILL_I4, dtype=np.int32)
    bid[geb] = 1
    hoehe = np.where(geb, BH, FILL_F).astype(np.float32)
    btyp = np.where(geb, 2, FILL_I1).astype(np.int8)
    frei = ~geb
    pav = np.full((ny, nx), FILL_I1, dtype=np.int8)
    veg = np.full((ny, nx), FILL_I1, dtype=np.int8)
    pav[frei & (G == "Pflaster")] = 5
    pav[frei & (G == "Asphalt")] = 2
    veg[frei & ((G == "Rasen") | (G == "none"))] = 3
    soil = np.where(frei, 2, FILL_I1).astype(np.int8)
    frac = np.full((3, ny, nx), FILL_F, dtype=np.float32)
    frac[:, frei] = 0.0
    frac[0, veg > 0] = 1.0
    frac[1, pav > 0] = 1.0

    zlad = np.append(0.0, np.arange(dx / 2, float(np.ceil(VH.max())) + dx / 2, dx)).astype(np.float32)  # PALM-zu
    lad = np.full((len(zlad), ny, nx), FILL_F, dtype=np.float32)
    for k, z in enumerate(zlad):
        baum = (O == "tree") & (z >= 0.4 * VH) & (z <= VH)
        hecke = (O == "hedge") & (z <= VH)
        lad[k][(O == "tree") | (O == "hedge")] = 0.0
        lad[k][baum] = 1.0
        lad[k][hecke] = 2.0
    x = (np.arange(nx) + 0.5) * dx
    y = (np.arange(ny) + 0.5) * dx
    return dict(nx=nx, ny=ny, x=x, y=y, bid=bid, hoehe=hoehe, btyp=btyp, pav=pav,
                veg=veg, soil=soil, frac=frac, zlad=zlad, lad=lad)


def schreiben(pfad: str, f: dict, origin_time: str, lat: float, lon: float) -> None:
    nc = Dataset(pfad, "w", format="NETCDF4")
    nc.title = "KlimaCheck synthetischer Schulhof (Pruefszene)"
    nc.Conventions = "CF-1.7"
    nc.origin_lat, nc.origin_lon = lat, lon
    nc.origin_time = origin_time
    nc.origin_x = nc.origin_y = nc.origin_z = 0.0
    nc.rotation_angle = 0.0
    nc.createDimension("x", f["nx"]); nc.createDimension("y", f["ny"])
    nc.createDimension("zlad", len(f["zlad"])); nc.createDimension("nsurface_fraction", 3)
    for name, werte, achse in [("x", f["x"], "X"), ("y", f["y"], "Y")]:
        v = nc.createVariable(name, "f4", (name,)); v.units = "m"; v.axis = achse; v[:] = werte
    v = nc.createVariable("zlad", "f4", ("zlad",)); v.units = "m"; v.axis = "Z"; v.positive = "up"; v[:] = f["zlad"]
    v = nc.createVariable("nsurface_fraction", "i4", ("nsurface_fraction",)); v[:] = np.arange(3)

    def var(name, typ, dims, fill, daten, **att):
        v = nc.createVariable(name, typ, dims, fill_value=fill)
        for k, w in att.items():
            setattr(v, k, w)
        v[:] = daten

    var("zt", "f4", ("y", "x"), FILL_F, np.zeros((f["ny"], f["nx"]), np.float32), units="m", long_name="terrain height")
    var("building_id", "i4", ("y", "x"), FILL_I4, f["bid"], units="1")
    var("buildings_2d", "f4", ("y", "x"), FILL_F, f["hoehe"], units="m", lod=np.int32(1))
    var("building_type", "i1", ("y", "x"), FILL_I1, f["btyp"], units="1")
    var("pavement_type", "i1", ("y", "x"), FILL_I1, f["pav"], units="1")
    var("vegetation_type", "i1", ("y", "x"), FILL_I1, f["veg"], units="1")
    var("water_type", "i1", ("y", "x"), FILL_I1, np.full((f["ny"], f["nx"]), FILL_I1, np.int8), units="1")
    var("soil_type", "i1", ("y", "x"), FILL_I1, f["soil"], units="1", lod=np.int32(1))
    var("surface_fraction", "f4", ("nsurface_fraction", "y", "x"), FILL_F, f["frac"], units="1")
    var("lad", "f4", ("zlad", "y", "x"), FILL_F, f["lad"], units="m2 m-3", long_name="leaf area density")
    nc.close()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("ausgabe")
    ap.add_argument("--lx", type=float, default=100.0)
    ap.add_argument("--ly", type=float, default=100.0)
    ap.add_argument("--dx", type=float, default=1.0)
    ap.add_argument("--origin-time", default="2026-07-01 00:00:00 +00")
    ap.add_argument("--lat", type=float, default=50.94)
    ap.add_argument("--lon", type=float, default=6.96)
    ap.add_argument("--legacy", help="Pfad zu legacy/klimacheck-v0.8/app/geometry.json")
    a = ap.parse_args()
    f = szene_legacy(a.legacy, a.lx, a.ly, a.dx) if a.legacy else szene(a.lx, a.ly, a.dx)
    schreiben(a.ausgabe, f, a.origin_time, a.lat, a.lon)
    n_geb = int((f["bid"] > 0).sum()); n_lad = int((f["lad"] > 0).any(axis=0).sum())
    print(f"{a.ausgabe}: {f['nx']} x {f['ny']} Zellen bei {a.dx} m; Gebaeudezellen {n_geb}, Kronenzellen {n_lad}")


if __name__ == "__main__":
    main()
