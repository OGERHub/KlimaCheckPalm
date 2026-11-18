"""Materialhilfe: Schichtgrenzen gegen hinterlegtes PALM-Bodengitter."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from palm_materialwerte import GRENZEN  # noqa: E402


class Materialhilfe(unittest.TestCase):
    def test_grenzen_entsprechen_dem_belegten_palm_gitter(self):
        db = json.loads((REPO / "core/klimacheck_core/materialdatenbank.json").read_text())
        dz = db["regeln"]["palm_bodengitter"]["dicken_m"]
        np.testing.assert_allclose(GRENZEN, np.cumsum(dz), rtol=0, atol=1e-12)
        self.assertAlmostEqual(GRENZEN[-1], 2.93)

    def test_alle_angezeigten_schichten_haben_korrekte_tiefen(self):
        data = json.loads((REPO / "web/klimacheck_web/materialien_palm.json").read_text())
        count = 0
        for name, material in data["materialien"].items():
            for i, layer in enumerate(material.get("schichten", [])):
                with self.subTest(material=name, layer=i):
                    self.assertAlmostEqual(layer["bis_m"], GRENZEN[i])
                count += 1
        self.assertGreater(count, 0)


if __name__ == "__main__":
    unittest.main()
