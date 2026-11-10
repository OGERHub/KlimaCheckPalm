"""Standortpaket im Speicher und Prüfung gegen die Regeln aus spec/standortpaket.md.

Raster liegen als numpy-Arrays in Kartenorientierung vor (Zeile 0 = Norden,
wie in GeoTIFF). Das Einlesen von Dateien (GeoTIFF/GeoPackage) ist in
lade_paket() gekapselt und braucht rasterio/geopandas nur dort.
"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np


@dataclass
class Baum:
    x: float                      # Rechtswert im Paket-CRS [m]
    y: float                      # Hochwert im Paket-CRS [m]
    hoehe: float | None           # Gesamthöhe [m]
    kronenansatz: float | None    # Höhe Kronenunterkante [m]
    kronenradius: float | None    # [m]
    dichte: str | None            # 'licht' | 'mittel' | 'dicht'
    herkunft: str = "unbekannt"


@dataclass
class Standort:
    name: str
    breite: float
    laenge: float
    epsg: int
    x0: float                     # Westkante des Rasters [m]
    y0: float                     # Südkante des Rasters [m]
    zelle: float                  # Zellgröße [m]
    gebaeude_hoehe: np.ndarray    # [zeilen, spalten], 0 = kein Gebäude
    boden_code: np.ndarray        # Materialcodes, 0 = Gebäude
    herkunft: np.ndarray          # 1 geprüft, 2 automatisch, 3 Fallback
    baeume: list[Baum] = field(default_factory=list)
    gelaende: np.ndarray | None = None
    katalog_version: str = "0.1"

    @property
    def form(self) -> tuple[int, int]:
        return self.gebaeude_hoehe.shape


def pruefe(s: Standort, katalog: dict) -> list[str]:
    """Liste von Befunden; leer heißt: für den PALM-Treiber verwendbar."""
    f: list[str] = []
    form = s.form
    for name in ("boden_code", "herkunft"):
        if getattr(s, name).shape != form:
            f.append(f"{name}: Form {getattr(s, name).shape} statt {form}")
    if s.gelaende is not None and s.gelaende.shape != form:
        f.append(f"gelaende: Form {s.gelaende.shape} statt {form}")
    if f:
        return f
    geb = s.gebaeude_hoehe > 0
    if np.any(np.isnan(s.gebaeude_hoehe)):
        f.append("gebaeude_hoehe enthält NaN")
    if np.any(s.boden_code[geb] != 0):
        f.append(f"{int(np.sum(s.boden_code[geb] != 0))} Gebäudezellen mit Bodenmaterial (erwartet Code 0)")
    bekannt = {int(k) for k in katalog["materialien"]}
    frei_codes = set(np.unique(s.boden_code[~geb]).astype(int).tolist())
    if 0 in frei_codes:
        f.append(f"{int(np.sum((s.boden_code == 0) & ~geb))} Zellen ohne Gebäude und ohne Material (Code 0)")
    unbekannt = sorted(frei_codes - bekannt - {0})
    if unbekannt:
        f.append(f"Materialcodes nicht im Katalog {katalog['katalog_version']}: {unbekannt}")
    if s.katalog_version != katalog["katalog_version"]:
        f.append(f"Paket nennt Katalog {s.katalog_version}, geladen ist {katalog['katalog_version']}")
    if not set(np.unique(s.herkunft).astype(int).tolist()) <= {1, 2, 3}:
        f.append("herkunft enthält Werte außer 1, 2, 3")
    dichten = set(katalog["kronendichte_lad_m2_m3"]) - {"hinweis"}
    for i, b in enumerate(s.baeume):
        fehlt = [n for n in ("hoehe", "kronenansatz", "kronenradius", "dichte") if getattr(b, n) is None]
        if fehlt:
            f.append(f"Baum {i} ({b.x:.1f}, {b.y:.1f}): fehlende Angaben {fehlt} – wird nicht ergänzt")
            continue
        if not (0 <= b.kronenansatz < b.hoehe) or b.kronenradius <= 0:
            f.append(f"Baum {i}: unplausible Maße (Höhe {b.hoehe}, Ansatz {b.kronenansatz}, Radius {b.kronenradius})")
        if b.dichte not in dichten:
            f.append(f"Baum {i}: Dichteklasse {b.dichte!r} unbekannt")
    return f


def lade_katalog(pfad: str | Path | None = None) -> dict:
    p = Path(pfad) if pfad else Path(__file__).with_name("materialkatalog_v0_1.json")
    return json.loads(p.read_text(encoding="utf-8"))


def lade_paket(ordner: str | Path) -> Standort:
    """Standortpaket aus Dateien lesen (braucht rasterio und geopandas)."""
    import rasterio
    o = Path(ordner)
    kopf = json.loads((o / "paket.json").read_text(encoding="utf-8"))

    def raster(name):
        with rasterio.open(o / name) as r:
            a = r.read(1).astype(float)
            t = r.transform
            if abs(t.a - kopf["zelle_m"]) > 1e-6 or abs(t.e + kopf["zelle_m"]) > 1e-6 or t.b or t.d:
                raise ValueError(f"{name}: Raster nicht nordorientiert mit Zellgröße {kopf['zelle_m']} m")
            return a, t

    geb, t = raster("gebaeude_hoehe_m.tif")
    boden, _ = raster("boden_code.tif")
    herk, _ = raster("herkunft.tif")
    gel = raster("gelaende_m.tif")[0] if (o / "gelaende_m.tif").exists() else None
    baeume: list[Baum] = []
    if (o / "baeume.gpkg").exists():
        import geopandas as gpd
        for _, z in gpd.read_file(o / "baeume.gpkg").iterrows():
            g = lambda k: (None if k not in z or z[k] is None or (isinstance(z[k], float) and np.isnan(z[k])) else z[k])
            baeume.append(Baum(z.geometry.x, z.geometry.y, g("hoehe_m"), g("kronenansatz_m"),
                               g("kronenradius_m"), g("dichteklasse"), str(g("herkunft") or "unbekannt")))
    return Standort(name=kopf["name"], breite=kopf["breite"], laenge=kopf["laenge"], epsg=kopf["epsg"],
                    x0=t.c, y0=t.f - geb.shape[0] * kopf["zelle_m"], zelle=kopf["zelle_m"],
                    gebaeude_hoehe=geb, boden_code=boden.astype(int), herkunft=herk.astype(int),
                    baeume=baeume, gelaende=gel, katalog_version=str(kopf.get("katalog_version", "0.1")))
