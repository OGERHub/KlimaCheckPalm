"""ENVI-met-Gebietsdatei (INX) lesen: nur Geometrie und Kennungen, keine ENVI-met-Datenbank.

Die INX ist XML mit zwei Eigenheiten: Elementnamen dürfen mit einer Ziffer
beginnen (``<3Dplants>``), und Raster stehen als Textmatrix
``<name type="matrix-data" dataI=".." dataJ="..">`` mit einer Zeile je j.
Die erste Textzeile ist die nördlichste Gitterzeile (j = dataJ-1); so schreibt
geodata2ENVI-met sein GDAL-Raster (Zeile 0 oben). ``lies`` gibt alle Raster
als Feld[j, i] mit j = 0 am Südrand zurück, also in ENVI-met-Indizes.

Kennungen gelten nur zusammen mit ihrer Klasse (``0200LG`` ist PROFILE und
PLANT). Deshalb liefert ``kennungen`` Paare (Klasse, Kennung).
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# Raster der INX -> (Gruppe, Datentyp, ENVI-met-Klasse der Kennung oder None)
RASTER = {
    "zTop": ("buildings2D", float, None),
    "zBottom": ("buildings2D", float, None),
    "buildingNr": ("buildings2D", int, None),
    "fixedheight": ("buildings2D", int, None),
    "ID_plants1D": ("simpleplants2D", str, "PLANT"),
    "ID_soilprofile": ("soils2D", str, "PROFILE"),
    "terrainheight": ("dem", float, None),
    "ID_sources": ("sources2D", str, "SOURCE"),
}


@dataclass
class InxModell:
    datei: str
    version: str
    nx: int                      # grids-I
    ny: int                      # grids-J
    nz: int                      # grids-Z
    dx: float
    dy: float
    dz: float                    # dz-base
    vertikal: dict               # Teleskop-/Splitting-Angaben unverändert
    rotation: float              # modelRotation [Grad], unverändert aus der Datei
    epsg: int | None
    x0: float                    # realworldLowerLeft_X
    y0: float                    # realworldLowerLeft_Y
    breite: float
    laenge: float
    ort: str
    dem_referenz: float
    nesting: dict                # numberNestinggrids, soilProfileA/B
    vorgaben: dict               # commonWallMaterial, commonRoofMaterial
    raster: dict[str, np.ndarray] = field(default_factory=dict)   # Feld[j, i], j = 0 im Süden
    gebaeude: dict[int, dict] = field(default_factory=dict)       # BuildingInternalNr -> Angaben
    pflanzen3d: list[dict] = field(default_factory=list)          # i, j, k, kennung, name

    def wandverwendung(self) -> dict[str, dict[str, int]]:
        """WALL-Kennung -> Anzahl Gebäude, die sie als Wand bzw. als Dach verwenden."""
        aus: dict[str, dict[str, int]] = {}
        nummern = set(np.unique(self.raster.get("buildingNr", np.zeros(1, int))).tolist()) - {0}
        for nr in sorted(nummern):
            g = self.gebaeude.get(nr, {})
            for wo, feld, vorgabe in (("wand", "wand", "commonWallMaterial"), ("dach", "dach", "commonRoofMaterial")):
                k = g.get(feld) or self.vorgaben.get(vorgabe, "")
                if k:
                    aus.setdefault(k, {"wand": 0, "dach": 0})[wo] += 1
        return aus

    def kennungen(self) -> dict[tuple[str, str], int]:
        """Alle verwendeten (Klasse, Kennung) mit Anzahl Zellen bzw. Objekte."""
        n: dict[tuple[str, str], int] = {}

        def zaehle(klasse, werte):
            for k in werte:
                if k:
                    n[(klasse, k)] = n.get((klasse, k), 0) + 1

        for name, (_, _, klasse) in RASTER.items():
            if klasse and name in self.raster:
                zaehle(klasse, self.raster[name].ravel().tolist())
        nummern = set(np.unique(self.raster.get("buildingNr", np.zeros(1, int))).tolist()) - {0}
        for nr in sorted(nummern):
            g = self.gebaeude.get(nr, {})
            zaehle("WALL", [g.get("wand") or self.vorgaben.get("commonWallMaterial", "")])
            zaehle("WALL", [g.get("dach") or self.vorgaben.get("commonRoofMaterial", "")])
            zaehle("GREENING", [g.get("fassadengruen", ""), g.get("dachgruen", "")])
        zaehle("PLANT3D", [p["kennung"] for p in self.pflanzen3d])
        for k in ("soilProfileA", "soilProfileB"):
            if self.nesting.get(k):
                zaehle("PROFILE", [self.nesting[k]])
        return n


def _xml(pfad: Path) -> ET.Element:
    text = pfad.read_text(encoding="utf-8-sig", errors="strict")
    text = re.sub(r"<(/?)(\d)", r"<\1_\2", text)          # <3Dplants> -> <_3Dplants>
    return ET.fromstring(text)


def _txt(e: ET.Element | None, name: str, vorgabe: str = "") -> str:
    if e is None:
        return vorgabe
    k = e.find(name)
    return vorgabe if k is None or k.text is None else k.text.strip()


def _matrix(e: ET.Element, typ) -> np.ndarray:
    ni, nj = int(e.get("dataI")), int(e.get("dataJ"))
    zeilen = [z.strip() for z in (e.text or "").strip().splitlines() if z.strip()]
    if len(zeilen) != nj:
        raise ValueError(f"{e.tag}: {len(zeilen)} Zeilen, erwartet dataJ={nj}")
    werte = [z.split(",") for z in zeilen]
    if any(len(w) != ni for w in werte):
        raise ValueError(f"{e.tag}: Zeilenlänge ungleich dataI={ni}")
    if typ is str:
        a = np.array([[v.strip() for v in w] for w in werte], dtype=object)
    else:
        a = np.array([[typ(v) if v.strip() else 0 for v in w] for w in werte], dtype=typ)
    return a[::-1].copy()                                    # erste Textzeile = Nordrand


def lies(pfad: str | Path) -> InxModell:
    pfad = Path(pfad)
    w = _xml(pfad)
    kopf, geo, ort = w.find("Header"), w.find("modelGeometry"), w.find("locationData")
    if geo is None or ort is None:
        raise ValueError(f"{pfad.name}: keine ENVI-met-Gebietsdatei (modelGeometry/locationData fehlt)")
    proj = _txt(ort, "projectionSystem")
    m = re.fullmatch(r"EPSG:(\d+)", proj)
    modell = InxModell(
        datei=pfad.name, version=_txt(kopf, "version"),
        nx=int(_txt(geo, "grids-I")), ny=int(_txt(geo, "grids-J")), nz=int(_txt(geo, "grids-Z")),
        dx=float(_txt(geo, "dx")), dy=float(_txt(geo, "dy")), dz=float(_txt(geo, "dz-base")),
        vertikal={k: _txt(geo, k) for k in ("useTelescoping_grid", "useSplitting", "verticalStretch",
                                             "startStretch", "has3DModel", "isFull3DDesign")},
        rotation=float(_txt(ort, "modelRotation", "0")), epsg=int(m.group(1)) if m else None,
        x0=float(_txt(ort, "realworldLowerLeft_X")), y0=float(_txt(ort, "realworldLowerLeft_Y")),
        breite=float(_txt(ort, "location_Latitude")), laenge=float(_txt(ort, "location_Longitude")),
        ort=_txt(ort, "locationName"), dem_referenz=float(_txt(w.find("dem"), "DEMReference", "0")),
        nesting={k: _txt(w.find("nestingArea"), k) for k in ("numberNestinggrids", "soilProfileA", "soilProfileB")},
        vorgaben={k: _txt(w.find("defaultSettings"), k) for k in ("commonWallMaterial", "commonRoofMaterial")},
    )
    if modell.vertikal.get("isFull3DDesign") == "1" or modell.vertikal.get("has3DModel") == "1":
        raise NotImplementedError(f"{pfad.name}: 3D-Gebietsdatei; nur 2.5D-INX werden gelesen")
    for name, (gruppe, typ, _) in RASTER.items():
        g = w.find(gruppe)
        e = None if g is None else g.find(name)
        if e is None or e.get("type") != "matrix-data":
            continue
        a = _matrix(e, typ)
        if a.shape != (modell.ny, modell.nx):
            raise ValueError(f"{name}: Form {a.shape}, Gitter ({modell.ny}, {modell.nx})")
        modell.raster[name] = a
    for b in w.findall("Buildinginfo"):
        nr = int(_txt(b, "BuildingInternalNr"))
        modell.gebaeude[nr] = {"name": _txt(b, "BuildingName"), "wand": _txt(b, "BuildingWallMaterial"),
                               "dach": _txt(b, "BuildingRoofMaterial"),
                               "fassadengruen": _txt(b, "BuildingFacadeGreening"),
                               "dachgruen": _txt(b, "BuildingRoofGreening")}
    for p in w.findall("_3Dplants"):
        modell.pflanzen3d.append({"i": int(_txt(p, "rootcell_i")), "j": int(_txt(p, "rootcell_j")),
                                  "k": int(_txt(p, "rootcell_k")), "kennung": _txt(p, "plantID"),
                                  "name": _txt(p, "name")})
    return modell
