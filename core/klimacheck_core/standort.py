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
    # Vegetation in Stufen (core/klimacheck_core/vegetation.py); alle optional
    veg_typ: np.ndarray | None = None        # Zellvegetation: 0 keine, 1 Baum, 2 Hecke
    veg_hoehe: np.ndarray | None = None      # Höhe der Zellvegetation [m]
    pflanzen: list[dict] = field(default_factory=list)   # PALM-Bäume: gattung, x, y, optional Maße, herkunft
    gebaeude_typ: np.ndarray | None = None   # PALM building_type je Zelle; sonst Katalogvorgabe
    # Gebäudebegrünung je Gebäudezelle (Anteil 0–1); PALM-Übersetzung in palm_treiber (building_fraction)
    gruen_eg: np.ndarray | None = None       # Fassade Erdgeschoss, Anteil der Wandfläche
    gruen_og: np.ndarray | None = None       # Fassade Obergeschosse, Anteil der Wandfläche
    gruen_dach: np.ndarray | None = None     # Dach, Anteil der Dachfläche
    gruen_dach_art: np.ndarray | None = None  # PALM green_type_roof: 2 extensiv, 1 intensiv

    @property
    def form(self) -> tuple[int, int]:
        return self.gebaeude_hoehe.shape


GRUEN = ("gruen_eg", "gruen_og", "gruen_dach", "gruen_dach_art")


def pruefe(s: Standort, katalog: dict) -> list[str]:
    """Liste von Befunden; leer heißt: für den PALM-Treiber verwendbar."""
    f: list[str] = []
    form = s.form
    for name in ("boden_code", "herkunft"):
        if getattr(s, name).shape != form:
            f.append(f"{name}: Form {getattr(s, name).shape} statt {form}")
    for name in ("gelaende", "veg_typ", "veg_hoehe", "gebaeude_typ") + GRUEN:
        a = getattr(s, name)
        if a is not None and a.shape != form:
            f.append(f"{name}: Form {a.shape} statt {form}")
    if (s.veg_typ is None) != (s.veg_hoehe is None):
        f.append("veg_typ und veg_hoehe nur gemeinsam")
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
    if s.veg_typ is not None:
        if not set(np.unique(s.veg_typ).astype(int).tolist()) <= {0, 1, 2}:
            f.append("veg_typ enthält Werte außer 0, 1, 2")
        if np.any((s.veg_typ > 0) & ~(s.veg_hoehe > 0)):
            f.append(f"{int(np.sum((s.veg_typ > 0) & ~(s.veg_hoehe > 0)))} Vegetationszellen ohne Höhe")
        if np.any((s.veg_typ > 0) & geb):
            f.append(f"{int(np.sum((s.veg_typ > 0) & geb))} Vegetationszellen auf Gebäuden")
    for name in ("gruen_eg", "gruen_og", "gruen_dach"):
        a = getattr(s, name)
        if a is None:
            continue
        if np.any((a < 0) | (a > 1)):
            f.append(f"{name}: Anteile außerhalb 0–1")
        if np.any((a > 0) & ~geb):
            f.append(f"{name}: {int(np.sum((a > 0) & ~geb))} Zellen ohne Gebäude")
    if s.gruen_dach_art is not None and not set(np.unique(s.gruen_dach_art).astype(int).tolist()) <= {0, 1, 2}:
        f.append("gruen_dach_art: nur 1 (intensiv) oder 2 (extensiv)")
    for i, p in enumerate(s.pflanzen):
        if not {"gattung", "x", "y"} <= set(p):
            f.append(f"PALM-Baum {i}: gattung, x, y nötig")
        elif any(p.get(k) is not None and not float(p[k]) > 0
                 for k in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai")):
            f.append(f"PALM-Baum {i}: Maße müssen > 0 sein")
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

    bezug = {}

    def raster(name):
        with rasterio.open(o / name) as r:
            a = r.read(1).astype(float)
            t = r.transform
            if abs(t.a - kopf["zelle_m"]) > 1e-6 or abs(t.e + kopf["zelle_m"]) > 1e-6 or t.b or t.d:
                raise ValueError(f"{name}: Raster nicht nordorientiert mit Zellgröße {kopf['zelle_m']} m")
            epsg = r.crs.to_epsg() if r.crs is not None else None
            if epsg is not None and epsg != int(kopf["epsg"]):
                raise ValueError(f"{name}: CRS EPSG:{epsg}, Paket verlangt EPSG:{kopf['epsg']}")
            if not bezug:                                   # erstes Raster (Gebäudehöhe) ist der Bezug
                bezug.update(c=t.c, f=t.f, name=name)
            elif abs(t.c - bezug["c"]) > 1e-6 or abs(t.f - bezug["f"]) > 1e-6:
                raise ValueError(f"{name}: Ursprung ({t.c}, {t.f}) weicht von {bezug['name']} "
                                 f"({bezug['c']}, {bezug['f']}) ab; Raster wären gegeneinander verschoben")
            return a, t

    geb, t = raster("gebaeude_hoehe_m.tif")
    boden, _ = raster("boden_code.tif")
    herk, _ = raster("herkunft.tif")
    gel = raster("gelaende_m.tif")[0] if (o / "gelaende_m.tif").exists() else None
    vt = raster("veg_typ.tif")[0].astype(int) if (o / "veg_typ.tif").exists() else None
    vh = raster("veg_hoehe_m.tif")[0] if (o / "veg_hoehe_m.tif").exists() else None
    gt = raster("gebaeude_typ.tif")[0].astype(int) if (o / "gebaeude_typ.tif").exists() else None
    gr = {n: (raster(f"{n}.tif")[0] if (o / f"{n}.tif").exists() else None) for n in GRUEN}
    if gr["gruen_dach_art"] is not None:
        gr["gruen_dach_art"] = gr["gruen_dach_art"].astype(int)
    pfl = (json.loads((o / "pflanzen.json").read_text(encoding="utf-8"))["pflanzen"]
           if (o / "pflanzen.json").exists() else [])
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
                    baeume=baeume, gelaende=gel, katalog_version=str(kopf.get("katalog_version", "0.1")),
                    veg_typ=vt, veg_hoehe=vh, pflanzen=pfl, gebaeude_typ=gt, **gr)


def schreibe_paket(s: Standort, ordner: str | Path, kopf_extra: dict | None = None,
                   quellen: list[dict] | None = None) -> Path:
    """Standort als Standortpaket schreiben (braucht rasterio). Gegenstück zu lade_paket."""
    import datetime as _dt

    import rasterio
    from rasterio.transform import from_origin
    o = Path(ordner)
    o.mkdir(parents=True, exist_ok=True)
    ny, nx = s.form
    tr = from_origin(s.x0, s.y0 + ny * s.zelle, s.zelle, s.zelle)
    prof = dict(driver="GTiff", width=nx, height=ny, count=1, crs=f"EPSG:{s.epsg}", transform=tr,
                compress="deflate")
    raster = {"gebaeude_hoehe_m.tif": s.gebaeude_hoehe.astype("float32"),
              "boden_code.tif": s.boden_code.astype("uint8"), "herkunft.tif": s.herkunft.astype("uint8")}
    if s.gelaende is not None:
        raster["gelaende_m.tif"] = s.gelaende.astype("float32")
    if s.veg_typ is not None:
        raster["veg_typ.tif"] = s.veg_typ.astype("uint8")
        raster["veg_hoehe_m.tif"] = s.veg_hoehe.astype("float32")
    if s.gebaeude_typ is not None:
        raster["gebaeude_typ.tif"] = s.gebaeude_typ.astype("uint8")
    for n in GRUEN:
        if getattr(s, n) is not None:
            raster[f"{n}.tif"] = getattr(s, n).astype("uint8" if n == "gruen_dach_art" else "float32")
    for name, a in raster.items():
        with rasterio.open(o / name, "w", dtype=a.dtype, **prof) as r:
            r.write(a, 1)
    if s.pflanzen:
        (o / "pflanzen.json").write_text(json.dumps({"pflanzen": s.pflanzen}, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    if s.baeume:
        import geopandas as gpd
        from shapely.geometry import Point
        gpd.GeoDataFrame({"hoehe_m": [b.hoehe for b in s.baeume],
                          "kronenansatz_m": [b.kronenansatz for b in s.baeume],
                          "kronenradius_m": [b.kronenradius for b in s.baeume],
                          "dichteklasse": [b.dichte for b in s.baeume],
                          "herkunft": [b.herkunft for b in s.baeume]},
                         geometry=[Point(b.x, b.y) for b in s.baeume], crs=f"EPSG:{s.epsg}"
                         ).to_file(o / "baeume.gpkg", driver="GPKG")
    kopf = {"schema_version": "0.1", "name": s.name, "breite": s.breite, "laenge": s.laenge,
            "zeitzone": "Europe/Berlin", "epsg": s.epsg, "zelle_m": s.zelle, "spalten": nx, "zeilen": ny,
            "nordrichtung_grad": 0, "hoehenbezug": "nur Höhen über Grund", "katalog_version": s.katalog_version,
            "erstellt": _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds"),
            "quellen": quellen or []}
    kopf.update(kopf_extra or {})
    (o / "paket.json").write_text(json.dumps(kopf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return o
