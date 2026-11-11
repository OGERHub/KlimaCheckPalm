"""Vegetation in drei Bearbeitungsstufen und ihr Adapter auf das PALM-LAD-Feld.

Das Bearbeitungsformat ist von PALM unabhängig; nur lad_feld() übersetzt nach PALM
(lad[zlad, Zeile, Spalte], Zeile 0 = Norden wie im Standortpaket; palm_treiber dreht).
Die Stufen lassen sich in einem Standort mischen:

  1 Zellvegetation (einfach, Legacy-Logik)
      Raster veg_typ (0 keine, 1 Baum, 2 Hecke) und veg_hoehe [m], mit Pinsel bemalbar.
      Übersetzung wie validation/palm/schulhof_synthetisch.py (szene_legacy):
      Baum LAD 1,0 m²/m³ für 0,4·h <= z <= h, Hecke LAD 2,0 m²/m³ für z <= h.
      Diese LAD-Werte und die 40-%-Regel sind Annahmen ohne Messgrundlage.
  2 Parameterbaum (mittel)
      standort.Baum: Höhe, Kronenansatz, Kronenradius, Dichteklasse -> Rotationsellipsoid,
      LAD aus dem Materialkatalog (kronendichte_lad_m2_m3, Annahme).
  3 3D-Pflanze (ernsthaft)
      Art aus der Pflanzenbibliothek mit LAD-Voxelmatrix [z, y, x], Position, Skalierung.
      Bibliothek: legacy/klimacheck-v0.8/app/plant_library (Import aus der ENVI-met-
      Pflanzendatenbank, siehe import_report.json). Physische Maße aus dem Datensatz
      (height_m, width_m), Voxel nächster Nachbar auf das Gitter. Lizenz der Quelle vor
      Weitergabe prüfen (offen).

Überlagerung: je Zelle und Höhe das Maximum (wie bisher in palm_treiber.kronen_lad).
LAD nur über Gebäudehöhe der Zelle.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

LEGACY_BAUM_LAD = 1.0          # m²/m³, Annahme (schulhof_synthetisch.szene_legacy)
LEGACY_BAUM_ANSATZ = 0.4       # Anteil der Höhe, Annahme
LEGACY_HECKE_LAD = 2.0         # m²/m³, Annahme
VEG_KEINE, VEG_BAUM, VEG_HECKE = 0, 1, 2
BIBLIOTHEK = Path(__file__).resolve().parents[2] / "legacy" / "klimacheck-v0.8" / "app" / "plant_library"


class Pflanzenbibliothek:
    def __init__(self, ordner: str | Path | None = None):
        o = Path(ordner) if ordner else BIBLIOTHEK
        self.ordner = o
        self.katalog = {p["id"]: p for p in json.loads((o / "catalog.json").read_text(encoding="utf-8"))}
        self._npz = np.load(o / "lad_profiles.npz", allow_pickle=False)

    def art(self, art_id: str) -> tuple[dict, np.ndarray]:
        if art_id not in self.katalog:
            raise ValueError(f"Art {art_id!r} nicht in der Pflanzenbibliothek")
        m = self.katalog[art_id]
        return m, self._npz[m["key"]]

    def liste(self, nur_park: bool = False) -> list[dict]:
        return [{k: p[k] for k in ("id", "name", "alternative_name", "height_m", "width_m", "park_filter")}
                for p in self.katalog.values() if p.get("park_filter") or not nur_park]


def zlad_achse(hoehe_max: float, dz: float) -> np.ndarray:
    """Höhen der LAD-Achse auf den PALM-Zellmitten: 0, dz/2, 3dz/2, ..."""
    n = int(np.ceil(hoehe_max / dz))
    return np.append(0.0, dz / 2 + dz * np.arange(n)).astype(np.float32)


def _zellmitten(s):
    ny, nx = s.form
    xc = s.x0 + (np.arange(nx) + 0.5) * s.zelle
    yc = s.y0 + (np.arange(ny)[::-1] + 0.5) * s.zelle            # Zeile 0 = Norden
    return np.meshgrid(xc, yc)


def hoehe_max(s, bib: Pflanzenbibliothek | None = None) -> float:
    """Höchste Vegetationsoberkante aller Stufen [m]."""
    h = [0.0]
    if s.veg_hoehe is not None and s.veg_typ is not None and np.any(s.veg_typ > 0):
        h.append(float(np.max(np.where(s.veg_typ > 0, s.veg_hoehe, 0.0))))
    h += [b.hoehe for b in s.baeume if b.hoehe is not None]
    if s.pflanzen:
        bib = bib or Pflanzenbibliothek()
        h += [bib.art(p["art"])[0]["height_m"] * p.get("skalierung", 1.0) for p in s.pflanzen]
    return max(h)


def lad_feld(s, katalog: dict, dz: float, bib: Pflanzenbibliothek | None = None):
    """(zlad, lad[z, Zeile, Spalte]) aus allen Vegetationsstufen; 0 = kein Laub."""
    ny, nx = s.form
    if s.pflanzen and bib is None:
        bib = Pflanzenbibliothek()
    zlad = zlad_achse(max(hoehe_max(s, bib), dz), dz)
    lad = np.zeros((len(zlad), ny, nx), dtype=np.float32)
    geb = s.gebaeude_hoehe

    # Stufe 1: Zellen
    if s.veg_typ is not None:
        vt, vh = s.veg_typ, s.veg_hoehe
        for k, z in enumerate(zlad):
            baum = (vt == VEG_BAUM) & (z >= LEGACY_BAUM_ANSATZ * vh) & (z <= vh)
            hecke = (vt == VEG_HECKE) & (z <= vh)
            lad[k][baum] = np.maximum(lad[k][baum], LEGACY_BAUM_LAD)
            lad[k][hecke] = np.maximum(lad[k][hecke], LEGACY_HECKE_LAD)

    X, Y = _zellmitten(s)
    # Stufe 2: Parameterbäume (Ellipsoid)
    werte = katalog["kronendichte_lad_m2_m3"]
    for b in s.baeume:
        if None in (b.hoehe, b.kronenansatz, b.kronenradius, b.dichte):
            continue
        hz = (b.hoehe - b.kronenansatz) / 2
        zc = b.kronenansatz + hz
        d2 = (X - b.x) ** 2 + (Y - b.y) ** 2
        for k, z in enumerate(zlad):
            q = 1 - ((z - zc) / hz) ** 2
            if q <= 0:
                continue
            innen = (d2 <= (b.kronenradius ** 2) * q) & (geb < z)
            lad[k][innen] = np.maximum(lad[k][innen], werte[b.dichte])

    # Stufe 3: 3D-Pflanzen (Voxel nächster Nachbar)
    for p in s.pflanzen or []:
        m, v = bib.art(p["art"])
        sc = float(p.get("skalierung", 1.0))
        nzv, nyv, nxv = v.shape
        breite, hoehe = m["width_m"] * sc, m["height_m"] * sc
        ix = np.floor((X - p["x"]) / (breite / nxv) + nxv / 2).astype(int)
        iy = np.floor((Y - p["y"]) / (breite / nyv) + nyv / 2).astype(int)   # Matrix-y nach Norden
        drin = (ix >= 0) & (ix < nxv) & (iy >= 0) & (iy < nyv)
        for k, z in enumerate(zlad):
            iz = int(np.floor(z / (hoehe / nzv)))
            if z <= 0 or iz >= nzv:
                continue
            w = np.zeros((ny, nx), dtype=np.float32)
            w[drin] = v[iz, iy[drin], ix[drin]]
            sel = (w > 0) & (geb < z)
            lad[k][sel] = np.maximum(lad[k][sel], w[sel])

    lad[:, geb > 0] = np.where(zlad[:, None] > geb[geb > 0][None, :], lad[:, geb > 0], 0.0)
    return zlad, lad
