"""Materialhilfe: Schichtgrenzen der Belagserklärung gegen das belegte PALM-Bodengitter (Materialdatenbank)."""
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import materialbestand as mb  # noqa: E402
from klimacheck_core.standort import lade_katalog  # noqa: E402


class Materialhilfe(unittest.TestCase):
    def test_alle_angezeigten_schichten_haben_die_tiefen_des_palm_gitters(self):
        grenzen = np.cumsum(mb.regel("palm_bodengitter")["dicken_m"])
        self.assertAlmostEqual(grenzen[-1], 2.93)
        count = 0
        for name, material in mb.oberflaechen(lade_katalog())["materialien"].items():
            for i, layer in enumerate(material.get("schichten", [])):
                with self.subTest(material=name, layer=i):
                    self.assertAlmostEqual(layer["bis_m"], grenzen[i])
                count += 1
        self.assertGreater(count, 0)

    def test_eigene_katalogwerte_gehen_vor(self):
        w = mb.oberflaechen(lade_katalog())["materialien"]
        self.assertEqual((w["granit_fahrbahn"]["albedo"], w["granit_fahrbahn"]["albedo_eigen"]), (0.28, True))
        self.assertEqual((w["granit_parktasche"]["albedo"], w["granit_parktasche"]["albedo_eigen"]), (0.22, True))
        self.assertEqual((w["sand"]["albedo"], w["sand"]["albedo_eigen"]), (0.43, True))
        self.assertFalse(w["rasen"]["albedo_eigen"])

    def test_granit_albedo_erreicht_treiber_bei_unveraendertem_pflastertyp(self):
        """Katalogcodes 16/17 setzen die belegte Albedo; die restliche Klasse bleibt PALM-Typ 5."""
        from klimacheck_core.palm_treiber import FILL_F, pids_felder
        from klimacheck_core.standort import Standort
        s = Standort("Katalogprobe", 50, 8, 25832, 1000, 2000, 1,
                     np.zeros((1, 3)), np.array([[6, 16, 17]]), np.ones((1, 3), int))
        f = pids_felder(s, lade_katalog())["felder"]
        np.testing.assert_array_equal(f["pavement_type"], [[5, 5, 5]])
        np.testing.assert_array_equal(f["soil_type"], [[2, 2, 2]])
        np.testing.assert_allclose(f["albedo_pars"][0, 0, 1:], [0.28, 0.22], atol=1e-7)
        self.assertEqual(float(f["albedo_pars"][0, 0, 0]), FILL_F)
        self.assertNotIn("pavement_subsurface_pars", f)  # überall derselbe native PALM-Unterbau


if __name__ == "__main__":
    unittest.main()
