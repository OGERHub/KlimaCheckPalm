#!/usr/bin/env python3
"""Lage eines ENVI-met-Modells (INX) gegen georeferenzierte Punkte prüfen und einpassen.

    python3 envimet_lage.py <modell.inx> <referenz.gpkg> [--punkte plants3d_export] [--kennung ENVIMET_ID]
                            [--flaechen roof_sources] [--json lage.json]

Passt die 3D-Pflanzen der INX über gleiche Kennungen starr (Drehung + Verschiebung, ohne
Maßstab) auf die Referenzpunkte ein und gibt Drehung im Uhrzeigersinn und Weltlage der
Modellecke (i = 0, j = 0) aus. Mit --flaechen wird zusätzlich gezählt, wie viele
INX-Gebäudezellen in den Referenzflächen liegen, einmal mit realworldLowerLeft und einmal
mit dem eingepassten Ursprung.

Konvention wie core.standort.modell_zu_welt: x = x0 + u·cos θ + v·sin θ,
y = y0 − u·sin θ + v·cos θ, θ im Uhrzeigersinn (u Modell-Ost, v Modell-Nord, in m).
Liest GeoPackage mit sqlite3 und eigenem WKB-Leser (Punkt, Polygon, Multi*), ohne GDAL.
"""
from __future__ import annotations

import argparse
import json
import sqlite3
import struct
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envimet_inx  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core.standort import modell_zu_welt as _modell_zu_welt  # noqa: E402


# --- GeoPackage-Geometrie --------------------------------------------------------------------
def gpkg_geometrie(blob: bytes):
    """GeoPackage-Binärgeometrie -> ('P', (x, y)) | ('A', [Ringe]) | ('M', [Teile])."""
    if blob[:2] != b"GP":
        raise ValueError("keine GeoPackage-Geometrie")
    env = {0: 0, 1: 32, 2: 48, 3: 48, 4: 64}[(blob[3] >> 1) & 7]
    return _wkb(memoryview(blob)[8 + env:], 0)[0]


def _wkb(w, o):
    bo = "<" if w[o] == 1 else ">"
    typ = struct.unpack_from(bo + "I", w, o + 1)[0] % 1000
    o += 5
    if typ == 1:
        return ("P", struct.unpack_from(bo + "dd", w, o)), o + 16
    if typ == 3:
        n = struct.unpack_from(bo + "I", w, o)[0]; o += 4
        ringe = []
        for _ in range(n):
            k = struct.unpack_from(bo + "I", w, o)[0]; o += 4
            ringe.append(np.frombuffer(bytes(w[o:o + 16 * k]), dtype=bo + "f8").reshape(k, 2)); o += 16 * k
        return ("A", ringe), o
    if typ in (4, 5, 6, 7):
        n = struct.unpack_from(bo + "I", w, o)[0]; o += 4
        teile = []
        for _ in range(n):
            g, o = _wkb(w, o); teile.append(g)
        return ("M", teile), o
    raise ValueError(f"WKB-Typ {typ} nicht unterstützt")


def polygone(g):
    """Alle Polygone (Liste von Ringen) einer Geometrie."""
    if g[0] == "M":
        for t in g[1]:
            yield from polygone(t)
    elif g[0] == "A":
        yield g[1]


def in_polygon(pkt: np.ndarray, ringe: list[np.ndarray]) -> np.ndarray:
    """Gerade-Ungerade-Regel über alle Ringe (Löcher eingeschlossen)."""
    x, y = pkt[:, 0], pkt[:, 1]
    drin = np.zeros(len(pkt), bool)
    for r in ringe:
        x1, y1, x2, y2 = r[:-1, 0], r[:-1, 1], r[1:, 0], r[1:, 1]
        for a, b, c, d in zip(x1, y1, x2, y2):
            schneidet = (b > y) != (d > y)
            with np.errstate(divide="ignore", invalid="ignore"):
                xs = a + (y - b) * (c - a) / (d - b)
            drin ^= schneidet & (x < xs)
    return drin


# --- Einpassung -------------------------------------------------------------------------------
def modell_zu_welt(uv: np.ndarray, theta: float, x0: float, y0: float) -> np.ndarray:
    """Punkte (N, 2) Modell -> Welt; dieselbe Formel wie core.standort.modell_zu_welt (eine Stelle)."""
    from types import SimpleNamespace
    x, y = _modell_zu_welt(SimpleNamespace(drehung_grad=theta, x0=x0, y0=y0), uv[:, 0], uv[:, 1])
    return np.c_[x, y]


def starr(a: np.ndarray, b: np.ndarray):
    """Kleinste Quadrate a -> b mit Drehung R (det +1) und Verschiebung t: b ≈ a·Rᵀ + t (Kabsch)."""
    am, bm = a.mean(0), b.mean(0)
    u, _, vt = np.linalg.svd((a - am).T @ (b - bm))
    d = np.sign(np.linalg.det(vt.T @ u.T))
    r = vt.T @ np.diag([1.0, d]) @ u.T
    return r, bm - am @ r.T


def einpassen(uv: np.ndarray, kenn_m, welt: np.ndarray, kenn_w, theta0: float, x0: float, y0: float,
              runden: int = 30) -> dict:
    """Modellpunkte uv [m] mit Kennungen kenn_m auf Weltpunkte gleicher Kennung einpassen.

    Zuordnung je Modellpunkt: nächster Weltpunkt gleicher Kennung, wiederholt bis stabil."""
    kenn_m, kenn_w = np.asarray(kenn_m), np.asarray(kenn_w)
    w = modell_zu_welt(uv, theta0, x0, y0)
    paare = None
    for _ in range(runden):
        neu = []
        for k in range(len(w)):
            gleich = np.nonzero(kenn_w == kenn_m[k])[0]
            if len(gleich):
                d = np.hypot(*(welt[gleich] - w[k]).T)
                neu.append((k, gleich[d.argmin()]))
        neu = np.array(neu, int)
        if paare is not None and np.array_equal(neu, paare):
            break
        paare = neu
        r, t = starr(w[paare[:, 0]], welt[paare[:, 1]])
        w = w @ r.T + t
    r, t = starr(uv[paare[:, 0]], welt[paare[:, 1]])
    theta = -np.degrees(np.arctan2(r[1, 0], r[0, 0]))      # Uhrzeigersinn
    rest = np.hypot(*((uv[paare[:, 0]] @ r.T + t) - welt[paare[:, 1]]).T)
    return {"drehung_grad": float(theta), "x0": float(t[0]), "y0": float(t[1]), "paare": int(len(paare)),
            "rest_median_m": float(np.median(rest)), "rest_p90_m": float(np.percentile(rest, 90)),
            "rest_max_m": float(rest.max())}


# --- Kommandozeile ----------------------------------------------------------------------------
def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("inx", type=Path)
    p.add_argument("gpkg", type=Path)
    p.add_argument("--punkte", default="plants3d_export")
    p.add_argument("--kennung", default="ENVIMET_ID")
    p.add_argument("--flaechen", default=None)
    p.add_argument("--json", type=Path, default=None)
    a = p.parse_args(argv)
    m = envimet_inx.lies(a.inx)
    con = sqlite3.connect(f"file:{a.gpkg}?mode=ro", uri=True)
    srs = con.execute("select srs_id from gpkg_geometry_columns where table_name=?", (a.punkte,)).fetchone()
    zeilen = [(gpkg_geometrie(g)[1], k) for g, k in con.execute(
        f'select geom, "{a.kennung}" from "{a.punkte}" where geom is not null')]
    welt = np.array([z[0] for z in zeilen]); kw = [z[1] for z in zeilen]
    uv = np.array([[(q["i"] + 0.5) * m.dx, (q["j"] + 0.5) * m.dy] for q in m.pflanzen3d])
    km = [q["kennung"] for q in m.pflanzen3d]
    erg = einpassen(uv, km, welt, kw, m.rotation, m.x0, m.y0)
    erg.update({"inx": a.inx.name, "referenz": f"{a.gpkg.name}:{a.punkte}", "epsg_referenz": srs[0] if srs else None,
                "epsg_inx": m.epsg, "modelRotation": m.rotation, "realworldLowerLeft": [m.x0, m.y0]})
    t = np.radians(erg["drehung_grad"])
    d = np.array([m.x0 - erg["x0"], m.y0 - erg["y0"]])
    erg["versatz_lowerleft_m"] = float(np.hypot(*d))
    erg["lowerleft_in_modell_m"] = [float(d[0] * np.cos(t) - d[1] * np.sin(t)), float(d[0] * np.sin(t) + d[1] * np.cos(t))]
    if a.flaechen:
        z = m.raster["zTop"]; jj, ii = np.nonzero(z > 0)
        zellen = np.c_[(ii + 0.5) * m.dx, (jj + 0.5) * m.dy]
        polys = [r for (g,) in con.execute(f'select geom from "{a.flaechen}" where geom is not null')
                 for r in polygone(gpkg_geometrie(g))]
        for name, (x0, y0, th) in {"lowerleft": (m.x0, m.y0, m.rotation),
                                   "eingepasst": (erg["x0"], erg["y0"], erg["drehung_grad"])}.items():
            w = modell_zu_welt(zellen, th, x0, y0); drin = np.zeros(len(w), bool)
            for ringe in polys:
                lo, hi = np.min(ringe[0], 0), np.max(ringe[0], 0)
                sel = np.nonzero((w[:, 0] >= lo[0]) & (w[:, 0] <= hi[0]) & (w[:, 1] >= lo[1]) & (w[:, 1] <= hi[1]))[0]
                if len(sel):
                    drin[sel] |= in_polygon(w[sel], ringe)
            erg[f"gebaeudezellen_in_{a.flaechen}_{name}"] = float(drin.mean())
    print(json.dumps(erg, indent=1, ensure_ascii=False))
    if a.json:
        a.json.write_text(json.dumps(erg, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
