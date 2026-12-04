"""Fassaden- und Dachbegrünung: Maßnahme -> Standort-Raster -> PALM building_fraction."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.palm_treiber import FILL_F, pids_felder  # noqa: E402
from klimacheck_core.standort import Standort, lade_katalog, pruefe  # noqa: E402
from klimacheck_core.szenario import anwenden  # noqa: E402

K = lade_katalog()


def mini():
    ny, nx = 6, 8
    geb = np.zeros((ny, nx)); geb[0:2, 0:3] = 10.0                     # Zeilen 0–1 = Norden
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    return Standort("mini", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, np.full((ny, nx), 2))


class Begruenung(unittest.TestCase):
    def setUp(self):
        self.s, _ = anwenden(mini(), [
            {"typ": "fassadengruen", "anteil": 0.4, "geschoss": "beide", "rechteck": [1000, 2004, 1002, 2006]},
            {"typ": "dachgruen", "anteil": 0.8, "art": "extensiv", "rechteck": [1002, 2004, 1003, 2006]}], K)

    def test_raster(self):
        s = self.s
        self.assertEqual(pruefe(s, K), [])
        self.assertEqual(int((s.gruen_eg > 0).sum()), 4)
        self.assertEqual(int((s.gruen_dach > 0).sum()), 2)
        self.assertEqual(set(np.unique(s.gruen_dach_art).tolist()), {0, 2})

    def test_summe_eins_und_palm_indizes(self):
        f = pids_felder(self.s, K)["felder"]
        bf = f["building_fraction"][:, ::-1, :]                           # zurück in Kartenorientierung
        typ = K["gebaeude"]["palm_building_type"]
        fenster = {1: .18, 2: .25, 3: .29, 4: .18, 5: .25, 6: .29, 7: 0.0}[typ]
        for wand, fen, gruen in ((0, 3, 6), (1, 4, 7)):                   # EG, OG
            self.assertAlmostEqual(float(bf[gruen, 0, 0]), 0.4, places=5)
            self.assertAlmostEqual(float(bf[fen, 0, 0]), fenster, places=5)
            self.assertAlmostEqual(float(bf[wand, 0, 0] + bf[fen, 0, 0] + bf[gruen, 0, 0]), 1.0, places=5)
        self.assertAlmostEqual(float(bf[8, 0, 2]), 0.8, places=5)         # Gründach
        self.assertAlmostEqual(float(bf[2, 0, 2] + bf[5, 0, 2] + bf[8, 0, 2]), 1.0, places=5)
        self.assertEqual(float(bf[6, 0, 2]), FILL_F)                       # dort keine Fassade
        self.assertEqual(float(f["building_general_pars"][1, ::-1, :][0, 2]), 2.0)

    def test_zu_viel_gruen_und_kein_gebaeude(self):
        s, _ = anwenden(mini(), [{"typ": "fassadengruen", "anteil": 0.95, "rechteck": [1000, 2004, 1001, 2006]}], K)
        with self.assertRaises(ValueError):                                 # 0,95 > 1 − Fensteranteil
            pids_felder(s, K)
        with self.assertRaises(ValueError):
            anwenden(mini(), [{"typ": "dachgruen", "anteil": 0.5, "rechteck": [1005, 2000, 1007, 2002]}], K)


if __name__ == "__main__":
    unittest.main()
