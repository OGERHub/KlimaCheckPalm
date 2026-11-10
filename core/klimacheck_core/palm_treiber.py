"""Standortpaket -> PALM-Static-Driver (PIDS).

Orientierung: Das Standortpaket speichert Raster in Kartenorientierung
(Zeile 0 = Norden). PALM erwartet Felder [y, x] mit y von Süden nach Norden.
Deshalb wird jede Zeilenachse gespiegelt. Variablennamen nach dem PALM Input
Data Standard, wie sie das PALM-Beispiel create_basic_static_driver.py
(PALM 25.10.1) schreibt. Alle Zuordnungen von Materialien und Kronendichten
stammen aus dem Materialkatalog und sind dort als Annahmen gekennzeichnet.
"""
from __future__ import annotations

from collections import deque

import numpy as np

from .standort import Standort, pruefe

FILL_F, FILL_I1, FILL_I4 = -9999.0, -127, -9999


def gebaeude_ids(maske: np.ndarray) -> np.ndarray:
    """Zusammenhängende Gebäudeflächen (4er-Nachbarschaft) durchnummerieren."""
    ids = np.zeros(maske.shape, dtype=np.int32)
    n = 0
    for start in zip(*np.nonzero(maske)):
        if ids[start]:
            continue
        n += 1
        ids[start] = n
        q = deque([start])
        while q:
            i, j = q.popleft()
            for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
                if 0 <= a < maske.shape[0] and 0 <= b < maske.shape[1] and maske[a, b] and not ids[a, b]:
                    ids[a, b] = n
                    q.append((a, b))
    return ids


def zlad_achse(hoehe_max: float, dz: float) -> np.ndarray:
    """Höhen der LAD-Achse auf den PALM-Zellmitten: 0, dz/2, 3dz/2, ..."""
    n = int(np.ceil(hoehe_max / dz))
    return np.append(0.0, dz / 2 + dz * np.arange(n)).astype(np.float32)


def kronen_lad(s: Standort, katalog: dict, dz: float) -> tuple[np.ndarray, np.ndarray]:
    """Ellipsoidische Kronen je Baum; LAD aus der Dichteklasse (Annahme)."""
    werte = katalog["kronendichte_lad_m2_m3"]
    ny, nx = s.form
    ok = [b for b in s.baeume if None not in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte)]
    zlad = zlad_achse(max([b.hoehe for b in ok], default=dz), dz)
    lad = np.zeros((len(zlad), ny, nx), dtype=np.float32)
    xc = s.x0 + (np.arange(nx) + 0.5) * s.zelle
    yc = s.y0 + (np.arange(ny)[::-1] + 0.5) * s.zelle   # Kartenorientierung: Zeile 0 im Norden
    X, Y = np.meshgrid(xc, yc)
    for b in ok:
        hz = (b.hoehe - b.kronenansatz) / 2
        zc = b.kronenansatz + hz
        d2 = (X - b.x) ** 2 + (Y - b.y) ** 2
        for k, z in enumerate(zlad):
            q = 1 - ((z - zc) / hz) ** 2
            if q <= 0:
                continue
            innen = (d2 <= (b.kronenradius ** 2) * q) & (s.gebaeude_hoehe < z)
            lad[k][innen] = np.maximum(lad[k][innen], werte[b.dichte])
    return zlad, lad


def pids_felder(s: Standort, katalog: dict, dz: float | None = None, streng: bool = True) -> dict:
    """Alle Felder des Static Drivers in PALM-Orientierung, plus Bericht."""
    befunde = pruefe(s, katalog)
    if befunde and streng:
        raise ValueError("Standortpaket nicht verwendbar:\n  " + "\n  ".join(befunde))
    dz = dz or s.zelle
    ny, nx = s.form
    geb = s.gebaeude_hoehe > 0
    pav = np.full((ny, nx), FILL_I1, np.int8)
    veg = np.full((ny, nx), FILL_I1, np.int8)
    wat = np.full((ny, nx), FILL_I1, np.int8)
    soil = np.full((ny, nx), FILL_I1, np.int8)
    for code, m in katalog["materialien"].items():
        sel = (s.boden_code == int(code)) & ~geb
        p = m["palm"]
        if "pavement_type" in p:
            pav[sel] = p["pavement_type"]
            soil[sel] = katalog["unterbau_belag"]["soil_type"]
        if "vegetation_type" in p:
            veg[sel] = p["vegetation_type"]
            soil[sel] = p.get("soil_type", 2)
        if "water_type" in p:
            wat[sel] = p["water_type"]
    frac = np.full((3, ny, nx), FILL_F, np.float32)
    frac[:, ~geb] = 0.0
    frac[0][veg > 0] = 1.0
    frac[1][pav > 0] = 1.0
    frac[2][wat > 0] = 1.0
    bid = gebaeude_ids(geb)
    zlad, lad = kronen_lad(s, katalog, dz)
    lad = np.where(lad > 0, lad, FILL_F).astype(np.float32)
    flip = lambda a: a[..., ::-1, :]
    felder = {
        "x": (s.x0 - s.x0 + (np.arange(nx) + 0.5) * s.zelle).astype(np.float32),
        "y": ((np.arange(ny) + 0.5) * s.zelle).astype(np.float32),
        "zlad": zlad,
        "zt": flip(s.gelaende if s.gelaende is not None else np.zeros((ny, nx))).astype(np.float32),
        "building_id": flip(np.where(geb, bid, FILL_I4)).astype(np.int32),
        "buildings_2d": flip(np.where(geb, s.gebaeude_hoehe, FILL_F)).astype(np.float32),
        "building_type": flip(np.where(geb, katalog["gebaeude"]["palm_building_type"], FILL_I1)).astype(np.int8),
        "pavement_type": flip(pav), "vegetation_type": flip(veg), "water_type": flip(wat),
        "soil_type": flip(soil), "surface_fraction": flip(frac), "lad": flip(lad),
    }
    bericht = {
        "befunde": befunde, "zellen": [nx, ny], "zelle_m": s.zelle, "dz_m": dz,
        "gebaeude_zellen": int(geb.sum()), "gebaeude_anzahl": int(bid.max()),
        "baeume_verwendet": int(sum(None not in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte) for b in s.baeume)),
        "baeume_ausgelassen": int(sum(None in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte) for b in s.baeume)),
        "kronen_zellen": int((lad > 0).any(axis=0).sum()),
        "katalog_version": katalog["katalog_version"],
        "fallback_anteil": float(np.mean(s.herkunft == 3)),
    }
    return {"felder": felder, "bericht": bericht,
            "meta": {"origin_lat": s.breite, "origin_lon": s.laenge, "origin_x": s.x0, "origin_y": s.y0,
                     "epsg": s.epsg, "title": f"KlimaCheck {s.name}"}}


def schreibe_static(pfad: str, ergebnis: dict, origin_time: str) -> None:
    """Static Driver als NetCDF schreiben (braucht netCDF4)."""
    from netCDF4 import Dataset
    f, m = ergebnis["felder"], ergebnis["meta"]
    nc = Dataset(pfad, "w", format="NETCDF4")
    nc.title = m["title"]; nc.Conventions = "CF-1.7"
    nc.origin_lat, nc.origin_lon = m["origin_lat"], m["origin_lon"]
    nc.origin_x, nc.origin_y, nc.origin_z = m["origin_x"], m["origin_y"], 0.0
    nc.origin_time = origin_time; nc.rotation_angle = 0.0
    nc.source = f"KlimaCheck core palm_treiber, Katalog {ergebnis['bericht']['katalog_version']}"
    nc.createDimension("x", len(f["x"])); nc.createDimension("y", len(f["y"]))
    nc.createDimension("zlad", len(f["zlad"])); nc.createDimension("nsurface_fraction", 3)
    for n, achse in (("x", "X"), ("y", "Y"), ("zlad", "Z")):
        v = nc.createVariable(n, "f4", (n,)); v.units = "m"; v.axis = achse; v[:] = f[n]
    v = nc.createVariable("nsurface_fraction", "i4", ("nsurface_fraction",)); v[:] = np.arange(3)
    spez = {"zt": ("f4", FILL_F, ("y", "x")), "building_id": ("i4", FILL_I4, ("y", "x")),
            "buildings_2d": ("f4", FILL_F, ("y", "x")), "building_type": ("i1", FILL_I1, ("y", "x")),
            "pavement_type": ("i1", FILL_I1, ("y", "x")), "vegetation_type": ("i1", FILL_I1, ("y", "x")),
            "water_type": ("i1", FILL_I1, ("y", "x")), "soil_type": ("i1", FILL_I1, ("y", "x")),
            "surface_fraction": ("f4", FILL_F, ("nsurface_fraction", "y", "x")),
            "lad": ("f4", FILL_F, ("zlad", "y", "x"))}
    for n, (typ, fill, dims) in spez.items():
        v = nc.createVariable(n, typ, dims, fill_value=fill); v.units = "1"
        if n in ("buildings_2d", "zt"):
            v.units = "m"
        if n == "lad":
            v.units = "m2 m-3"
        if n in ("buildings_2d", "soil_type"):
            v.lod = np.int32(1)
        v[:] = f[n]
    nc.close()
