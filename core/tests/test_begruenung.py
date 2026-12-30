"""Fassaden- und Dachbegrünung: Maßnahme -> Standort-Raster -> PALM building_fraction."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.palm_treiber import FILL_F, pids_felder  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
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

    def test_normaler_fallbau_lehnt_zu_grossen_gruenanteil_ab(self):
        """0,95 Grün plus 0,25 Fenster ist unzulässig; nur der Diagnoseaufruf kürzt auf 0,75."""
        s, _ = anwenden(mini(), [{"typ": "fassadengruen", "anteil": 0.95,
                                 "rechteck": [1000, 2004, 1001, 2006]}], K)
        with self.assertRaises(Meldung) as fehler:
            pids_felder(s, K)
        self.assertEqual(fehler.exception.code, "msg.case_build.greening_unusable")
        bf = pids_felder(s, K, streng=False)["felder"]["building_fraction"]
        np.testing.assert_allclose(bf[[0, 3, 6], -1, 0], [0, 0.25, 0.75])
        self.assertAlmostEqual(float(s.gruen_eg[0, 0]), 0.95)

    def test_gruendach_behaelt_dachfenster_und_prueft_deren_anteil(self):
        """Eigener Fensteranteil begrenzt die verfügbare Fläche ebenso wie an der Fassade."""
        from copy import deepcopy
        s = mini()
        # Künstlicher Dachsatz; keine neuen Vorgaben für die Anwendung.
        s.materialien = {"gebaeude": {"1": {"fenster": 0.3, "fenster_palm_vorgabe": True,
            "albedo": 0.25, "emissivity": 0.93,
            "schichten": [{"dicke": 0.1, "lambda": 0.4, "rho_c": 1.0e6}] * 4}}}
        s.dach_code = np.where(s.gebaeude_hoehe > 0, 1, 0)
        s.gruen_dach = np.zeros(s.form)
        s.gruen_dach[0, 0] = 0.6
        f = pids_felder(s, K)["felder"]["building_fraction"]
        np.testing.assert_allclose(f[[2, 5, 8], -1, 0], [0.1, 0.3, 0.6], atol=1e-7)
        zu_viel = deepcopy(s)
        zu_viel.gruen_dach[0, 0] = 0.8
        with self.assertRaises(Meldung) as fehler:
            pids_felder(zu_viel, K)
        self.assertEqual(fehler.exception.code, "msg.case_build.greening_unusable")

    def test_dachart_derselben_saeule_gilt_auch_bei_fassadengruen(self):
        """PALM liest green_type_roof je Gebäudesäule auch für deren vertikale Flächen (B8)."""
        for art, typ in [("extensiv", 2), ("intensiv", 1)]:
            with self.subTest(art=art):
                s, _ = anwenden(mini(), [
                    {"typ": "fassadengruen", "anteil": 0.4, "rechteck": [1000, 2004, 1001, 2006]},
                    {"typ": "dachgruen", "anteil": 0.6, "art": art,
                     "rechteck": [1000, 2004, 1001, 2006]}], K)
                ergebnis = pids_felder(s, K)
                self.assertEqual(float(ergebnis["felder"]["building_general_pars"][1, -1, 0]), typ)
                self.assertEqual(ergebnis["bericht"].get("gruendach_bodenwerte"),
                                 "erste_flaeche" if art == "extensiv" else None)

    def test_fassade_allein_behaelt_palm_vorgabe_ohne_mischungshinweis(self):
        s, _ = anwenden(mini(), [{"typ": "fassadengruen", "anteil": 0.4,
                                 "rechteck": [1000, 2004, 1001, 2006]}], K)
        ergebnis = pids_felder(s, K)
        self.assertEqual(float(ergebnis["felder"]["building_general_pars"][1, -1, 0]), FILL_F)
        self.assertNotIn("gruendach_bodenwerte", ergebnis["bericht"])


if __name__ == "__main__":
    unittest.main()
