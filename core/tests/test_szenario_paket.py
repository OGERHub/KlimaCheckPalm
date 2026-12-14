"""Tests für das Szenario-Paket. Geometrie und Raster nur mit numpy; Schreiben nur mit geopandas/rasterio."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.standort import Baum, Standort, lade_katalog  # noqa: E402
from klimacheck_core.szenario import anwenden  # noqa: E402
from klimacheck_core import szenario_paket as sp  # noqa: E402

KAT = lade_katalog()
MASS = [{"typ": "belag", "material": "rasen", "rechteck": [1000, 2012, 1008, 2020]},
        {"typ": "baum", "x": 1015.5, "y": 2005.5, "hoehe": 8.0, "kronenansatz": 2.0, "kronenradius": 2.0, "dichte": "mittel"}]


def hof():
    ny, nx = 20, 30
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her,
                    [Baum(1020.5, 2005.5, 10.0, 3.0, 2.5, "mittel", "ist")])


def _modul(n):
    try:
        __import__(n); return True
    except ImportError:
        return False


class Geometrie(unittest.TestCase):
    def test_formen(self):
        self.assertEqual(sp.flaeche({"rechteck": [0, 0, 2, 1]}), [(0, 0), (2, 0), (2, 1), (0, 1), (0, 0)])
        k = sp.flaeche({"kreis": [10, 20, 3]})
        self.assertEqual(len(k), sp.KREIS_ECKEN + 1)
        self.assertEqual(k[0], k[-1])
        self.assertTrue(all(abs(np.hypot(x - 10, y - 20) - 3) < 1e-9 for x, y in k))
        self.assertIsNone(sp.flaeche({"x": 1, "y": 2}))

    def test_flaechen_und_punkte(self):
        fl, pt = sp.geometrien(MASS)
        self.assertEqual((len(fl), len(pt)), (1, 1))
        self.assertEqual(fl[0]["eigenschaften"]["form"], "rechteck")
        self.assertEqual(pt[0]["eigenschaften"]["nr"], 2)
        self.assertEqual(pt[0]["punkt"], (1015.5, 2005.5))

    def test_transform_ecken(self):
        # Zeile 0 = Norden: obere linke Ecke (0, 0) liegt bei (x0, y0 + ny*zelle)
        s = hof()
        self.assertEqual(sp.zelle_zu_welt(s, 0, 0), (1000.0, 2020.0))
        self.assertEqual(sp.zelle_zu_welt(s, 20, 30), (1030.0, 2000.0))

    def test_untersuchungsgebiet_ohne_ring(self):
        g = sp.untersuchungsgebiet(hof(), {"nord": 2, "sued": 3, "west": 4, "ost": 5})
        xs, ys = zip(*g)
        self.assertEqual((min(xs), max(xs), min(ys), max(ys)), (1004.0, 1025.0, 2003.0, 2018.0))


class Raster(unittest.TestCase):
    def test_quellbaum_bleibt_beim_neuzuweisen_an_exakter_position(self):
        baum = {**MASS[1], "x": 1015.537, "y": 2005.512,
                "quellobjekt": {"ebene": "osm_baeume", "kennung": "17", "quelle": "OpenStreetMap"}}
        szene, _ = anwenden(hof(), [baum, {**baum, "hoehe": 9}], KAT)
        zugewiesen = [b for b in szene.baeume if b.x == baum["x"]]
        self.assertEqual([(b.x, b.y, b.hoehe) for b in zugewiesen], [(1015.537, 2005.512, 9.0)])
        self.assertIn("OpenStreetMap", zugewiesen[0].herkunft)

    def test_unterschied(self):
        basis = hof()
        szene, _ = anwenden(basis, MASS[:1], KAT)
        d = sp.unterschied(sp.zustand(basis), sp.zustand(szene))
        self.assertEqual(int(d["geaendert"].sum()), 44)       # wie test_szenario: 64 Zellen minus 20 Gebäude
        self.assertEqual(float(np.abs(d["d_gebaeude_hoehe_m"]).sum()), 0.0)


@unittest.skipUnless(_modul("geopandas") and _modul("rasterio"), "geopandas/rasterio fehlen")
class Schreiben(unittest.TestCase):
    def test_importierte_flaeche_erhaelt_teilflaechen_und_loecher(self):
        gross = [[1000, 2000], [1006, 2000], [1006, 2006], [1000, 2006]]
        loch = [[1002, 2002], [1004, 2002], [1004, 2004], [1002, 2004]]
        klein = [[1008, 2000], [1010, 2000], [1010, 2002], [1008, 2002]]
        m = {"typ": "belag", "material": "rasen", "multipolygon": [[gross, loch], [klein]],
             "quellobjekt": {"ebene": "alkis_nutzung", "kennung": "AL1", "quelle": "ALKIS"}}
        basis = hof()
        szene, _ = anwenden(basis, [m], KAT)
        self.assertEqual(int((szene.boden_code != basis.boden_code).sum()), 36)
        self.assertEqual(szene.boden_code[17, 2], basis.boden_code[17, 2])
        with tempfile.TemporaryDirectory() as t:
            ziel = Path(t) / "paket"
            sp.schreiben(ziel, "x", None, [m], basis, szene, None, KAT, 1.0)
            import geopandas as gpd
            g = gpd.read_file(ziel / "massnahmen.gpkg", layer="massnahmen")
            self.assertEqual(g.geometry.iloc[0].area, 36)
            self.assertEqual(json.loads(g["quellobjekt"].iloc[0])["kennung"], "AL1")

    def test_paket(self):
        basis = hof()
        szene, _ = anwenden(basis, MASS[:1], KAT)
        with tempfile.TemporaryDirectory() as t:
            sz = Path(t) / "x_szenario.json"; sz.write_text(json.dumps({"massnahmen": MASS[:1]}))
            m = sp.schreiben(Path(t) / "paket", "x", sz, MASS[:1], basis, szene, None, KAT, 1.0)
            self.assertEqual(m["szenario_sha256"], sp.sha256(sz))
            self.assertEqual(set(m["dateien"]), {"massnahmen.gpkg", "zustand.tif", "unterschied.tif"})
            import geopandas as gpd
            g = gpd.read_file(Path(t) / "paket" / "massnahmen.gpkg", layer="massnahmen")
            self.assertAlmostEqual(float(g.geometry.area.iloc[0]), 64.0)
            with self.assertRaises(FileExistsError):
                sp.schreiben(Path(t) / "paket", "x", sz, MASS[:1], basis, szene, None, KAT, 1.0)


if __name__ == "__main__":
    unittest.main()
