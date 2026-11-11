"""Vegetationsstufen und Adapter auf PALM-LAD (nur numpy). Erwartungen abgezählt bzw. Erhaltung."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import szenario  # noqa: E402
from klimacheck_core.domain import h_max, mit_puffer  # noqa: E402
from klimacheck_core.standort import Baum, Standort, lade_katalog, pruefe  # noqa: E402
from klimacheck_core.vegetation import Pflanzenbibliothek, lad_feld  # noqa: E402

KAT = lade_katalog()


def hof():
    ny, nx = 20, 30
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0
    boden = np.full((ny, nx), 6); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her, [])


def mini_bibliothek(ordner: Path) -> Pflanzenbibliothek:
    """3 x 3 x 2 Voxel, 3 m breit, 2 m hoch: Voxel = Gitterzelle."""
    lad = np.zeros((2, 3, 3), np.float32); lad[0, 1, 1] = 1.5; lad[1] = 0.5
    np.savez(ordner / "lad_profiles.npz", p1=lad)
    (ordner / "catalog.json").write_text(json.dumps([{"id": "T1", "key": "p1", "name": "Test", "alternative_name": "",
                                                      "height_m": 2.0, "width_m": 3.0, "park_filter": True}]))
    return Pflanzenbibliothek(ordner)


class Stufen(unittest.TestCase):
    def test_zellen_legacy_regel(self):
        s = hof()
        s.veg_typ = np.zeros(s.form, int); s.veg_hoehe = np.zeros(s.form)
        s.veg_typ[10, 10], s.veg_hoehe[10, 10] = 1, 10.0      # Baum
        s.veg_typ[12, 12], s.veg_hoehe[12, 12] = 2, 4.0       # Hecke
        zlad, lad = lad_feld(s, KAT, 1.0)
        # zlad 0; 0,5 … 9,5. Baum 0,4·10 = 4 <= z <= 10: 4,5 … 9,5 = 6 Ebenen; Hecke z <= 4: 0; 0,5 … 3,5 = 5
        self.assertEqual(int((lad[:, 10, 10] == 1.0).sum()), 6)
        self.assertEqual(int((lad[:, 12, 12] == 2.0).sum()), 5)
        self.assertEqual(int((lad > 0).any(axis=0).sum()), 2)
        self.assertEqual(h_max([s]), 10.0)

    def test_3d_pflanze_voxelgetreu(self):
        with tempfile.TemporaryDirectory() as tmp:
            bib = mini_bibliothek(Path(tmp))
            s = hof(); s.pflanzen = [{"art": "T1", "x": 1015.5, "y": 2010.5}]   # Mitte einer Zelle
            zlad, lad = lad_feld(s, KAT, 1.0, bib)
            # Blattfläche bleibt erhalten: Summe LAD · Zellvolumen = Summe Voxel · Voxelvolumen
            self.assertAlmostEqual(float(lad.sum()), float(bib.art("T1")[1].sum()), places=5)
            zeile, spalte = 20 - 1 - 10, 15
            self.assertEqual(float(lad[1, zeile, spalte]), 1.5)              # z = 0,5 -> Voxelebene 0
            self.assertEqual(int((lad[2] > 0).sum()), 9)                    # z = 1,5 -> Ebene 1, 3 x 3

    def test_kein_laub_im_gebaeude_und_puffer(self):
        s = hof()
        s.baeume = [Baum(1003.0, 2017.0, 15.0, 2.0, 4.0, "dicht")]           # Krone ragt über Gebäude
        zlad, lad = lad_feld(s, KAT, 1.0)
        geb = s.gebaeude_hoehe > 0
        self.assertTrue(np.all(lad[zlad <= 9.0][:, geb] == 0))
        self.assertTrue(np.any(lad[zlad > 9.0][:, geb] > 0))
        s.veg_typ = np.zeros(s.form, int); s.veg_hoehe = np.zeros(s.form)
        p, kern, _ = mit_puffer(s, 90.0, 5, 5, 2, 3)
        self.assertEqual(p.veg_typ.shape, p.form)
        self.assertTrue(np.all(p.veg_typ[~kern] == 0))


class Massnahmen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.alt = szenario._bib
        szenario._bib = mini_bibliothek(Path(self.tmp.name))

    def tearDown(self):
        szenario._bib = self.alt
        self.tmp.cleanup()

    def test_pinsel_und_3d(self):
        m = [{"typ": "vegetation_zellen", "art": "hecke", "hoehe": 1.5, "rechteck": [1000, 2012, 1008, 2020]},
             {"typ": "pflanze_3d", "art": "T1", "x": 1015.5, "y": 2010.5, "skalierung": 1.0},
             {"typ": "vegetation_zellen", "art": "keine", "kreis": [1007.5, 2012.5, 0.5]}]
        s, b = szenario.anwenden(hof(), m, KAT)
        self.assertEqual(b["massnahmen"][0]["zellen"], 44)                   # 64 − 20 Gebäudezellen
        self.assertEqual(int((s.veg_typ == 2).sum()), 43)                    # eine Zelle wieder entfernt
        self.assertEqual(len(s.pflanzen), 1)
        self.assertEqual(pruefe(s, KAT), [])
        s2, _ = szenario.anwenden(s, [{"typ": "pflanze_entfernen", "x": 1015.0, "y": 2010.0}], KAT)
        self.assertEqual(s2.pflanzen, [])
        self.assertIsNone(hof().veg_typ)                                     # Ist unverändert

    def test_fehler(self):
        with self.assertRaises(ValueError):
            szenario.anwenden(hof(), [{"typ": "pflanze_3d", "art": "XX", "x": 1015.0, "y": 2010.0}], KAT)
        with self.assertRaises(ValueError):                                  # Stamm im Gebäude
            szenario.anwenden(hof(), [{"typ": "pflanze_3d", "art": "T1", "x": 1001.0, "y": 2019.0}], KAT)
        with self.assertRaises(ValueError):
            szenario.anwenden(hof(), [{"typ": "vegetation_zellen", "art": "baum", "kreis": [1010, 2010, 2]}], KAT)


class Bibliothek(unittest.TestCase):
    def test_legacy_bibliothek_lesbar(self):
        bib = Pflanzenbibliothek()
        self.assertEqual(len(bib.katalog), 334)                              # import_report.json: imported 334
        m, v = bib.art("020160")
        self.assertEqual(v.shape, (m["nz"], m["ny"], m["nx"]))


if __name__ == "__main__":
    unittest.main()
