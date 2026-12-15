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


if __name__ == "__main__":
    unittest.main()
