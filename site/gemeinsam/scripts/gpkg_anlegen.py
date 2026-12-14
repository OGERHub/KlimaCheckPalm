#!/usr/bin/env python3
"""Legt das leere Kartierungs-GeoPackage data/helios_kartierung.gpkg an.

Das GeoPackage war nie Teil des Repositorys (data/ ist ignoriert), Importer und
Tests setzen es aber voraus. Ebenen und Felder sind aus dem QGIS-Projekt
(site/qgis-stand-2026-10-30/Helios_KlimaCheck_v01_bearbeitet.qgz) und aus den
Schreibaufrufen der Importskripte rekonstruiert. Felder ohne Angabe im
QGIS-Projekt (belag_auto, gruen_auto, verkehr_auto, alkis_nutzung) folgen den
Schreibaufrufen in land_nrw.py und land_he.py.

Inhalt beim Anlegen: nur das Untersuchungsgebiet (gebietsgrenze) und der
ausdrücklich ungeprüfte Standardbelag (basis_default, wie in README.md:
pflaster_standard, Albedo 0,22, Emissivität 0,95). Ein vorhandenes GeoPackage
wird nie überschrieben.
"""
from __future__ import annotations

import sys
from pathlib import Path

import fiona
from shapely.geometry import MultiPolygon, box, mapping

sys.path.insert(0, str(Path(__file__).parent))
import import_referenzen as imp  # noqa: E402
from standort_konfig import KONFIG  # noqa: E402
from texte import T  # noqa: E402

S, F = "str", "float"
P, L, PT = "MultiPolygon", "MultiLineString", "Point"

EBENEN = {
    "standort_anker": (PT, dict(name=S, qualitaet=S, quelle=S)),
    "gebietsgrenze": (P, dict(name=S, status=S, quelle=S, bemerkung=S)),
    "campus_edit": (P, dict(name=S, quelle=S, pruefstatus=S, notiz=S)),
    "belag_edit": (P, dict(klasse=S, material=S, albedo=F, emissivitaet=F, quelle=S,
                           pruefstatus=S, bearbeiter=S, erfasst_am=S, notiz=S)),
    "verkehr_edit": (P, dict(funktion=S, material=S, quelle=S, pruefstatus=S, notiz=S)),
    "gruen_edit": (P, dict(typ=S, vegetation=S, deckungsgrad=F, quelle=S, pruefstatus=S, notiz=S)),
    "kronen_edit": (P, dict(typ=S, hoehe_m=F, unterkante_m=F, lad_profil=S, quelle=S,
                            pruefstatus=S, notiz=S)),
    "baeume_edit": (PT, dict(art=S, hoehe_m=F, krone_m=F, stamm_m=F, quelle=S, pruefstatus=S, notiz=S)),
    "pruefung_edit": (P, dict(problem=S, prioritaet=S, status=S, quelle=S, notiz=S)),
    "luecken_berechnet": (P, dict(status=S, flaeche_m2=F, notiz=S)),
    "modell_materialien": (P, dict(klasse=S, material=S, quelle=S, status=S, flaeche_m2=F,
                                   albedo=F, emissivitaet=F)),
    "basis_default": (P, dict(klasse=S, material=S, albedo=F, emissivitaet=F, quelle=S,
                              pruefstatus=S, notiz=S)),
    "gebauede_amtlich": (P, dict(objekt_id=S, quelle=S, hoehe_m=F, pruefstatus=S, bemerkung=S)),
    "osm_flaechen": (P, dict(osm_id=S, landuse=S, natural=S, leisure=S, surface=S, highway=S,
                             quelle=S, pruefstatus=S)),
    "osm_wege": (L, dict(osm_id=S, highway=S, surface=S, width=S, name=S, quelle=S, pruefstatus=S)),
    "osm_baeume": (PT, dict(osm_id=S, art=S, hoehe_m=F, quelle=S, pruefstatus=S)),
    "stadtbaeume": (PT, dict(objekt_id=S, art=S, hoehe_m=F, krone_m=F, quelle=S, stand=S, pruefstatus=S)),
    "belag_auto": (P, dict(material=S, quelle=S, pruefstatus=S, regel=S, objekt_id=S)),
    "gruen_auto": (P, dict(material=S, quelle=S, pruefstatus=S, regel=S, objekt_id=S)),
    "verkehr_auto": (P, dict(material=S, quelle=S, pruefstatus=S, regel=S, objekt_id=S)),
    "alkis_nutzung": (P, dict(objekt_id=S, quelle=S, attribute_json=S, pruefstatus=S)),
}


def _gebiet_text() -> str:
    t = f"Hof {KONFIG['titel']} ({KONFIG['hof']}) plus {KONFIG['puffer_m']:g} m"
    if KONFIG.get("fenster_m"):
        mitte = KONFIG.get("mitte_epsg25832") or "des Hofs"
        t += f", dazu {KONFIG['fenster_m']:g} x {KONFIG['fenster_m']:g} m um die Mitte {mitte}"
    return t + "; umschließendes Rechteck"


def _anker() -> dict:
    from shapely.geometry import Point
    x, y = KONFIG["mitte_epsg25832"]
    return {"geometry": mapping(Point(float(x), float(y))), "properties": dict(
        name=f"Mitte {KONFIG['titel']}", qualitaet="beim Aufruf angegeben",
        quelle="standort.json mitte_epsg25832")}


def anlegen(pfad: Path | str | None = None, aoi=imp.AOI) -> Path:
    pfad = Path(pfad) if pfad else imp.GPKG
    if pfad.exists():
        raise FileExistsError(f"{pfad} existiert bereits; wird nicht überschrieben")
    pfad.parent.mkdir(parents=True, exist_ok=True)
    crs = "EPSG:25832"
    flaeche = MultiPolygon([box(*aoi)])
    for name, (geom, felder) in EBENEN.items():
        schema = {"geometry": geom, "properties": dict(felder)}
        with fiona.open(pfad, "w", driver="GPKG", layer=name, schema=schema, crs=crs) as db:
            if name == "gebietsgrenze":
                db.write({"geometry": mapping(flaeche), "properties": dict(
                    name=f"Untersuchungsgebiet {KONFIG['titel']}", status="provisorisch",
                    quelle="import_referenzen.AOI",
                    bemerkung=_gebiet_text())})
            elif name == "standort_anker" and KONFIG.get("mitte_epsg25832"):
                db.write(_anker())
            elif name == "basis_default":
                db.write({"geometry": mapping(flaeche), "properties": dict(
                    klasse="boden", material="pflaster_standard", albedo=0.22, emissivitaet=0.95,
                    quelle="Annahme", pruefstatus="UNGEPRUEFTE ANNAHME",
                    notiz="Standardbelag für nicht kartierte Flächen, keine Messung")})
    return pfad


def gebiet_aktualisieren(pfad: Path | str | None = None, aoi=imp.AOI) -> bool:
    """gebietsgrenze und basis_default auf das aktuelle Untersuchungsgebiet setzen.

    Eigenschaften von basis_default (Material, Albedo …) bleiben erhalten; nur die Geometrie
    wird ersetzt. Rückgabe True, wenn sich etwas geändert hat.
    """
    import sqlite3
    from shapely.geometry import shape
    pfad = Path(pfad) if pfad else imp.GPKG
    flaeche = MultiPolygon([box(*aoi)])
    with fiona.open(pfad, layer="gebietsgrenze") as db:
        alt = [shape(f["geometry"]) for f in db]
    if KONFIG.get("mitte_epsg25832"):
        with sqlite3.connect(pfad) as con:
            con.execute('DELETE FROM "standort_anker"')
        with fiona.open(pfad, "a", layer="standort_anker") as db:
            db.write(_anker())
    if len(alt) == 1 and alt[0].symmetric_difference(flaeche).area < 0.01:
        return False
    for ebene, standard in (("gebietsgrenze", dict(name=f"Untersuchungsgebiet {KONFIG['titel']}", status="provisorisch",
                                                   quelle="import_referenzen.AOI",
                                                   bemerkung=_gebiet_text())),
                            ("basis_default", None)):
        with fiona.open(pfad, layer=ebene) as db:
            props = [dict(f["properties"]) for f in db]
        p = props[0] if props else standard
        if p is None:
            raise ValueError("basis_default fehlt: GeoPackage neu anlegen")
        with sqlite3.connect(pfad) as con:
            con.execute(f'DELETE FROM "{ebene}"')
        with fiona.open(pfad, "a", layer=ebene) as db:
            db.write({"geometry": mapping(flaeche), "properties": {k: p.get(k) for k in db.schema["properties"]}})
    return True


if __name__ == "__main__":
    try:
        print(T('cli.site.created', path=str(anlegen(sys.argv[1] if len(sys.argv) > 1 else None))))
    except FileExistsError as exc:
        print(exc)
