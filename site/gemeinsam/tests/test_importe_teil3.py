"""Prüfbefunde Teil 3 (creu 28.12.2026): B12 Innenhöfe im Hessen-Import, B13 BuildingParts als eigene Objekte (Hessen
und NRW), B14 geschlossene OSM-Wege nur mit area=yes als Fläche,
B15 Felder ohne Wirkung. Nur neue Importe; vorhandene Pakete unverändert."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

GEMEINSAM = Path(__file__).resolve().parents[1]
SKRIPTE = GEMEINSAM / "scripts"
sys.path[:0] = [str(SKRIPTE), str(SKRIPTE / "nrw_lod2")]

import hessen_wfs as he  # noqa: E402
import citygml_import as nrw  # noqa: E402
from pyproj import Transformer  # noqa: E402
from shapely.geometry import shape  # noqa: E402
from shapely.ops import transform  # noqa: E402

X0, Y0 = 482900.0, 5624300.0
NACH_UTM = Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True).transform


def flaeche(ft):
    return transform(NACH_UTM, shape(ft["geometry"])).area


def ring(x, y, b, h, z):
    pts = [(x, y), (x + b, y), (x + b, y + h), (x, y + h), (x, y)]
    return " ".join(f"{px} {py} {z}" for px, py in pts)


def he_polygon(aussen, *innen):
    inner = "".join(f"<gml:interior><gml:LinearRing><gml:posList>{r}</gml:posList></gml:LinearRing></gml:interior>"
                    for r in innen)
    return (f'<bu:geometry><gml:Polygon srsName="EPSG:25832" srsDimension="3"><gml:exterior><gml:LinearRing>'
            f"<gml:posList>{aussen}</gml:posList></gml:LinearRing></gml:exterior>{inner}</gml:Polygon></bu:geometry>")


def he_hoehe(h):
    return f"<bu:heightAboveGround><bu:HeightAboveGround><bu:value>{h}</bu:value></bu:HeightAboveGround></bu:heightAboveGround>"


def he_seite(gebaeude):
    return ('<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0" xmlns:gml="http://www.opengis.net/gml/3.2"'
            ' xmlns:bu="urn:test:bu">' + "".join(f"<wfs:member>{g}</wfs:member>" for g in gebaeude)
            + "</wfs:FeatureCollection>")


GEBIET = (X0 - 100, Y0 - 100, X0 + 200, Y0 + 200)


class Hessen(unittest.TestCase):
    def lesen(self, text):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "page_0001.gml"
            p.write_text(text, encoding="utf-8")
            return he.parse_inspire_gml(p, GEBIET)[0]["features"]

    def test_b12_innenhof_bleibt_loch(self):
        g = ('<bu:Building gml:id="hof">' + he_polygon(ring(X0, Y0, 40, 40, 110), ring(X0 + 10, Y0 + 10, 20, 20, 110))
             + he_hoehe(10) + "</bu:Building>")
        fs = self.lesen(he_seite([g]))
        self.assertEqual(len(fs), 1)
        self.assertAlmostEqual(flaeche(fs[0]), 1200.0, delta=0.5)

    def test_b13_teile_getrennt(self):
        teile = ('<bu:parts><bu:BuildingPart gml:id="teil_hoch">' + he_polygon(ring(X0, Y0, 10, 10, 120)) + he_hoehe(20)
                 + '</bu:BuildingPart></bu:parts><bu:parts><bu:BuildingPart gml:id="teil_flach">'
                 + he_polygon(ring(X0 + 10, Y0, 10, 30, 104)) + he_hoehe(4) + "</bu:BuildingPart></bu:parts>")
        fs = self.lesen(he_seite(['<bu:Building gml:id="haus">' + teile + "</bu:Building>"]))
        self.assertEqual([(f["id"], f["properties"]["measuredHeight"]) for f in fs], [("teil_hoch", 20.0), ("teil_flach", 4.0)])
        self.assertEqual([round(flaeche(f)) for f in fs], [100, 300])
        # eigene Fläche des Gebäudes ebenso ein Objekt, nichts doppelt
        eigen = he_polygon(ring(X0 + 50, Y0, 10, 10, 108)) + he_hoehe(8)
        fs = self.lesen(he_seite(['<bu:Building gml:id="haus">' + eigen + teile + "</bu:Building>"]))
        self.assertEqual([(f["id"], round(flaeche(f))) for f in fs], [("haus", 100), ("teil_hoch", 100), ("teil_flach", 300)])
        self.assertEqual(fs[0]["properties"]["measuredHeight"], 8.0)

    def test_teilhoehe_aus_eigenen_flaechen_ohne_erben_der_elternhoehe(self):
        teile = []
        for nr, hoehe in enumerate((15, None, None)):
            x = X0 + nr * 20
            geomet = he_polygon(ring(x, Y0, 10, 10, 100))
            if nr != 2:
                geomet += he_polygon(ring(x, Y0, 10, 10, 108))
            teile.append(f'<bu:parts><bu:BuildingPart gml:id="teil_{nr}">' + geomet
                         + (he_hoehe(hoehe) if hoehe is not None else "")
                         + '</bu:BuildingPart></bu:parts>')
        fs = self.lesen(he_seite(['<bu:Building gml:id="eltern">' + he_hoehe(42)
                                 + ''.join(teile) + '</bu:Building>']))
        self.assertEqual([(f['id'], f['properties']['measuredHeight'], f['properties']['height_source']) for f in fs],
                         [('teil_0', 15., 'INSPIRE_heightAboveGround'),
                          ('teil_1', 8., 'source_xyz_range'), ('teil_2', None, 'missing')])
        self.assertTrue(all(abs(flaeche(f) - 100) < .5 for f in fs))


def nrw_flaeche(art, r):
    return (f"<bldg:boundedBy><bldg:{art}><bldg:lod2MultiSurface><gml:MultiSurface><gml:surfaceMember><gml:Polygon>"
            f'<gml:exterior><gml:LinearRing><gml:posList srsDimension="3">{r}</gml:posList></gml:LinearRing></gml:exterior>'
            f"</gml:Polygon></gml:surfaceMember></gml:MultiSurface></bldg:lod2MultiSurface></bldg:{art}></bldg:boundedBy>")


def nrw_teil(kennung, x, b, h, hoehe):
    return (f'<bldg:consistsOfBuildingPart><bldg:BuildingPart gml:id="{kennung}">'
            f'<bldg:measuredHeight uom="m">{hoehe}</bldg:measuredHeight>'
            + nrw_flaeche("GroundSurface", ring(x, Y0, b, h, 100)) + nrw_flaeche("RoofSurface", ring(x, Y0, b, h, 100 + hoehe))
            + "</bldg:BuildingPart></bldg:consistsOfBuildingPart>")


class Nrw(unittest.TestCase):
    def test_teilhoehe_nur_aus_eigenem_boden_und_dach_ohne_elternwert(self):
        teile = []
        for nr, hoehe in enumerate((15, None, None)):
            x = X0 + nr * 20
            geomet = nrw_flaeche('GroundSurface', ring(x, Y0, 10, 10, 100))
            if nr != 2:
                geomet += nrw_flaeche('RoofSurface', ring(x, Y0, 10, 10, 108))
            teile.append(f'<bldg:consistsOfBuildingPart><bldg:BuildingPart gml:id="teil_{nr}">'
                         + (f'<bldg:measuredHeight uom="m">{hoehe}</bldg:measuredHeight>' if hoehe is not None else '')
                         + geomet + '</bldg:BuildingPart></bldg:consistsOfBuildingPart>')
        text = ('<core:CityModel xmlns:core="http://www.opengis.net/citygml/2.0" '
                'xmlns:bldg="http://www.opengis.net/citygml/building/2.0" xmlns:gml="http://www.opengis.net/gml">'
                '<core:cityObjectMember><bldg:Building gml:id="eltern">'
                '<bldg:measuredHeight uom="m">42</bldg:measuredHeight>' + ''.join(teile)
                + '</bldg:Building></core:cityObjectMember></core:CityModel>')
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / 'teile.gml';p.write_text(text)
            fs = nrw.parse_file(p, aoi_bounds=GEBIET)[0]['features']
        self.assertEqual([(f['id'], f['properties']['measuredHeight'], f['properties']['height_source_citygml']) for f in fs],
                         [('teil_0', 15., 'CityGML measuredHeight'),
                          ('teil_1', 8., 'geometric_z_extent_from_roof_and_ground'), ('teil_2', None, 'missing')])
        self.assertTrue(all(abs(flaeche(f) - 100) < .5 for f in fs))

    def test_b13_teile_getrennt(self):
        text = ('<core:CityModel xmlns:core="http://www.opengis.net/citygml/2.0" '
                'xmlns:bldg="http://www.opengis.net/citygml/building/2.0" xmlns:gml="http://www.opengis.net/gml">'
                '<core:cityObjectMember><bldg:Building gml:id="haus">'
                + nrw_teil("teil_hoch", X0, 10, 10, 20) + nrw_teil("teil_flach", X0 + 10, 10, 30, 4)
                + "</bldg:Building></core:cityObjectMember></core:CityModel>")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "lod2.gml"
            p.write_text(text, encoding="utf-8")
            fc, diag = nrw.parse_file(p)
        fs = fc["features"]
        self.assertEqual([(f["id"], f["properties"]["measuredHeight"]) for f in fs], [("teil_hoch", 20.0), ("teil_flach", 4.0)])
        self.assertEqual([round(flaeche(f)) for f in fs], [100, 300])
        self.assertEqual(diag["warnings"], [])
        self.assertEqual(sorted({s["building_id"] for s in diag["surfaces"]}), ["teil_flach", "teil_hoch"])


OSM = r"""
import json
import import_referenzen as r
x0, y0, x1, y1 = r.AOI
cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
pts = [(cx - 50, cy - 50), (cx + 50, cy - 50), (cx + 50, cy + 50), (cx - 50, cy + 50), (cx - 50, cy - 50)]
geo = [dict(zip(("lon", "lat"), r.LL.transform(x, y))) for x, y in pts]
aus = []
for tags, geschlossen in (({"highway": "residential", "surface": "asphalt"}, True),
                         ({"highway": "pedestrian", "surface": "asphalt", "area": "yes"}, True),
                         ({"landuse": "grass"}, True),
                         ({"highway": "pedestrian", "area": "no"}, True),
                         ({"highway": "pedestrian", "area": "yes"}, False)):
    a, p, t = r.osm_records({"elements": [{"type": "way", "id": 1, "tags": tags, "geometry": geo if geschlossen else geo[:-1]}]})
    aus.append([len(a), len(p), round(a[0][0].area) if a else 0])
print(json.dumps(aus))
"""


class Osm(unittest.TestCase):
    def test_b14_ringstrasse_nur_mit_area_yes_flaeche(self):
        env = dict(os.environ, KC_SITE_ROOT=str(Path(__file__).resolve().parent / "standort_he"))
        aus = subprocess.run([sys.executable, "-c", OSM], cwd=SKRIPTE, env=env, capture_output=True, text=True)
        self.assertEqual(aus.returncode, 0, aus.stderr)
        ring_, fussgaenger, wiese, keine_flaeche, offen = json.loads(aus.stdout)
        self.assertEqual(ring_, [0, 1, 0])                     # Ringstraße: nur Weg
        self.assertEqual(fussgaenger[:2], [1, 1])              # area=yes: Fläche und Weg
        self.assertAlmostEqual(fussgaenger[2], 10000, delta=5)
        self.assertEqual(wiese[:2], [1, 0])                    # ohne highway unverändert
        self.assertEqual(keine_flaeche, [0, 1, 0])              # area=no bleibt Weg
        self.assertEqual(offen, [0, 1, 0])                      # area=yes schließt den Weg nicht


OHNE = r"""
import json
import modellkarte_aktualisieren as m
print(json.dumps(m.ohne_wirkung({"belag_edit": [{"material": "asphalt", "albedo": 0.1, "emissivitaet": None}],
                                 "basis_default": [{"albedo": "", "emissivitaet": 0.95}],
                                 "gruen_edit": [{"deckungsgrad": 0.5}], "baeume_edit": [{"stamm_m": 0.4}, {"stamm_m": None}]})))
"""


class OhneWirkung(unittest.TestCase):
    def test_b15_ausgefuellte_felder_genannt(self):
        env = dict(os.environ, KC_SITE_ROOT=str(Path(__file__).resolve().parent / "standort_he"))
        aus = subprocess.run([sys.executable, "-c", OHNE], cwd=SKRIPTE, env=env, capture_output=True, text=True)
        self.assertEqual(aus.returncode, 0, aus.stderr)
        self.assertEqual([(e["ebene"], e["objekt"], e["feld"], e["status"]) for e in json.loads(aus.stdout)],
                         [("belag_edit", 1, "albedo", "ohne Wirkung"), ("basis_default", 1, "emissivitaet", "ohne Wirkung"),
                          ("gruen_edit", 1, "deckungsgrad", "ohne Wirkung"), ("baeume_edit", 1, "stamm_m", "ohne Wirkung")])
        for readme in ("helios-autoimport", "steinmuehle-autoimport"):
            datei = GEMEINSAM.parent / readme / "README.md"
            if not datei.is_file():           # private Importwege fehlen in der öffentlichen Kopie (Ausschlussliste)
                continue
            self.assertIn("## Felder ohne Wirkung", datei.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
