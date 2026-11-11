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
from .vegetation import zlad_achse  # noqa: F401  (früher hier definiert)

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


def kronen_lad(s: Standort, katalog: dict, dz: float) -> tuple[np.ndarray, np.ndarray]:
    """LAD aller Vegetationsstufen; Übersetzung in vegetation.lad_feld (Adapter)."""
    from .vegetation import lad_feld
    return lad_feld(s, katalog, dz)


def kronen_lad_bad(s: Standort, katalog: dict, dz: float):
    from .vegetation import lad_bad_feld
    return lad_bad_feld(s, katalog, dz)


# Fensteranteil der Wände je PALM-Gebäudetyp 1–7 (urban_surface_mod.f90, PALM 25.10.1, Zeile 6616–6619)
FENSTER_ANTEIL = {1: 0.18, 2: 0.25, 3: 0.29, 4: 0.18, 5: 0.25, 6: 0.29, 7: 0.0}
# Indizes in building_fraction (Zeile 300–310): Wand EG/OG/Dach, Fenster EG/OG/Dach, Grün EG/OG/Dach
I_WAND, I_FENSTER, I_GRUEN = (0, 1, 2), (3, 4, 5), (6, 7, 8)


def begruenung(s: Standort, typ: np.ndarray) -> tuple[dict, list[str], dict]:
    """building_fraction (9, y, x) und building_general_pars (2, y, x) aus den Grün-Rastern.

    Je begrünter Fläche werden Wand, Fenster und Grün gemeinsam gesetzt, damit ihre Summe 1 ist
    (PALM bricht sonst mit USM0011 ab): Fenster = Vorgabe des Gebäudetyps, Grün = Anteil,
    Wand = Rest. Unbegrünte Flächen bleiben Füllwert (Vorgaben des Gebäudetyps).
    """
    ny, nx = s.form
    frac = np.full((9, ny, nx), FILL_F, np.float32)
    gen = np.full((2, ny, nx), FILL_F, np.float32)
    befunde, zellen = [], {}
    win = np.vectorize(lambda t: FENSTER_ANTEIL.get(int(t), 0.25))(typ)
    for stufe, raster in ((0, s.gruen_eg), (1, s.gruen_og)):
        if raster is None:
            continue
        sel = raster > 0
        zu = sel & (raster > 1.0 - win + 1e-6)
        if zu.any():
            befunde.append(f"Fassadengrün {'EG' if stufe == 0 else 'OG'}: {int(zu.sum())} Zellen über 1 − Fensteranteil")
        g = np.minimum(raster, 1.0 - win)
        frac[I_GRUEN[stufe]][sel] = g[sel]
        frac[I_FENSTER[stufe]][sel] = win[sel]
        frac[I_WAND[stufe]][sel] = (1.0 - win - g)[sel]
        zellen["fassade_eg" if stufe == 0 else "fassade_og"] = int(sel.sum())
    if s.gruen_dach is not None:
        sel = s.gruen_dach > 0
        frac[I_GRUEN[2]][sel] = s.gruen_dach[sel]
        frac[I_FENSTER[2]][sel] = 0.0
        frac[I_WAND[2]][sel] = 1.0 - s.gruen_dach[sel]
        if s.gruen_dach_art is not None:
            gen[1][sel] = np.where(s.gruen_dach_art[sel] > 0, s.gruen_dach_art[sel], 2)
        else:
            gen[1][sel] = 2
        zellen["dach"] = int(sel.sum())
    return {"building_fraction": frac, "building_general_pars": gen}, befunde, zellen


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
    zlad, lad, bad, vbericht = kronen_lad_bad(s, katalog, dz)
    lad = np.where(lad > 0, lad, FILL_F).astype(np.float32)
    bad = np.where(bad > 0, bad, FILL_F).astype(np.float32)
    flip = lambda a: a[..., ::-1, :]
    felder = {
        "x": (s.x0 - s.x0 + (np.arange(nx) + 0.5) * s.zelle).astype(np.float32),
        "y": ((np.arange(ny) + 0.5) * s.zelle).astype(np.float32),
        "zlad": zlad,
        "zt": flip(s.gelaende if s.gelaende is not None else np.zeros((ny, nx))).astype(np.float32),
        "building_id": flip(np.where(geb, bid, FILL_I4)).astype(np.int32),
        "buildings_2d": flip(np.where(geb, s.gebaeude_hoehe, FILL_F)).astype(np.float32),
        "building_type": flip(np.where(geb, s.gebaeude_typ if s.gebaeude_typ is not None
                                       else katalog["gebaeude"]["palm_building_type"], FILL_I1)).astype(np.int8),
        "pavement_type": flip(pav), "vegetation_type": flip(veg), "water_type": flip(wat),
        "soil_type": flip(soil), "surface_fraction": flip(frac), "lad": flip(lad),
    }
    if np.any(bad > 0):
        felder["bad"] = flip(bad)
    typ = s.gebaeude_typ if s.gebaeude_typ is not None else np.full((ny, nx), katalog["gebaeude"]["palm_building_type"])
    gfelder, gbefunde, gzellen = begruenung(s, typ)
    if gzellen:
        felder["building_fraction"] = flip(gfelder["building_fraction"])
        felder["building_general_pars"] = flip(gfelder["building_general_pars"])
    if gbefunde and streng:
        raise ValueError("Begrünung nicht verwendbar:\n  " + "\n  ".join(gbefunde))
    bericht = {
        "befunde": befunde, "zellen": [nx, ny], "zelle_m": s.zelle, "dz_m": dz,
        "gebaeude_zellen": int(geb.sum()), "gebaeude_anzahl": int(bid.max()),
        "baeume_verwendet": int(sum(None not in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte) for b in s.baeume)),
        "baeume_ausgelassen": int(sum(None in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte) for b in s.baeume)),
        "kronen_zellen": int((lad > 0).any(axis=0).sum()),
        "vegetationszellen": int((s.veg_typ > 0).sum()) if s.veg_typ is not None else 0,
        "palm_baeume": vbericht["palm_baeume"],
        "katalog_version": katalog["katalog_version"],
        "fallback_anteil": float(np.mean(s.herkunft == 3)),
        "begruenung_zellen": gzellen,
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
    if "building_fraction" in f:                      # Begrünung: Dimensionsnamen wie in usm_init
        for d, n in (("building_surface_type", 9), ("building_general_par", 2)):
            nc.createDimension(d, n)
            v = nc.createVariable(d, "i4", (d,)); v[:] = np.arange(n)
    spez = {"zt": ("f4", FILL_F, ("y", "x")), "building_id": ("i4", FILL_I4, ("y", "x")),
            "buildings_2d": ("f4", FILL_F, ("y", "x")), "building_type": ("i1", FILL_I1, ("y", "x")),
            "pavement_type": ("i1", FILL_I1, ("y", "x")), "vegetation_type": ("i1", FILL_I1, ("y", "x")),
            "water_type": ("i1", FILL_I1, ("y", "x")), "soil_type": ("i1", FILL_I1, ("y", "x")),
            "surface_fraction": ("f4", FILL_F, ("nsurface_fraction", "y", "x")),
            "lad": ("f4", FILL_F, ("zlad", "y", "x")), "bad": ("f4", FILL_F, ("zlad", "y", "x")),
            "building_fraction": ("f4", FILL_F, ("building_surface_type", "y", "x")),
            "building_general_pars": ("f4", FILL_F, ("building_general_par", "y", "x"))}
    for n, (typ, fill, dims) in spez.items():
        if n not in f:
            continue
        v = nc.createVariable(n, typ, dims, fill_value=fill); v.units = "1"
        if n in ("buildings_2d", "zt"):
            v.units = "m"
        if n in ("lad", "bad"):
            v.units = "m2 m-3"
        if n in ("buildings_2d", "soil_type"):
            v.lod = np.int32(1)
        v[:] = f[n]
    nc.close()
