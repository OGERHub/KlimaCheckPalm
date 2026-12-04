"""Legacy-Hof über das Bearbeitungsformat muss dieselben PALM-Felder liefern wie der bisherige Treiber.

Vergleich gegen schulhof_synthetisch.szene_legacy, aus der kc_les_0721_static (und damit
kc_tag_v1, kc_tag_v2, kc_tag_v1_ow, kc_ofl_v1) entstand. Braucht netCDF4 und pyproj.
  python3 -m unittest validation/palm/test_legacy_standort.py
"""
import sys
import unittest
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parents[1] / "core"))
import legacy_standort as ls  # noqa: E402
import schulhof_synthetisch as sy  # noqa: E402
from klimacheck_core.palm_treiber import pids_felder  # noqa: E402
from klimacheck_core.standort import lade_katalog  # noqa: E402


@unittest.skipUnless(ls.GEOMETRIE.is_file(), "Historischer Geometrievergleich benötigt KC_LEGACY_GEOMETRIE")
class LegacyGleich(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.alt = sy.szene_legacy(str(ls.GEOMETRIE), 100.0, 100.0, 1.0)
        cls.neu = pids_felder(ls.standort_aus_legacy(), lade_katalog())["felder"]

    def gleich(self, name_neu, alt, fuell):
        a = np.where(alt == fuell, fuell, alt)
        n = np.asarray(self.neu[name_neu])
        self.assertEqual(n.shape, a.shape, name_neu)
        self.assertTrue(np.array_equal(n, a), f"{name_neu}: {int((n != a).sum())} Zellen verschieden")

    def test_flaechen(self):
        self.gleich("buildings_2d", self.alt["hoehe"], sy.FILL_F)
        self.gleich("building_type", self.alt["btyp"], sy.FILL_I1)
        self.gleich("pavement_type", self.alt["pav"], sy.FILL_I1)
        self.gleich("vegetation_type", self.alt["veg"], sy.FILL_I1)
        self.gleich("soil_type", self.alt["soil"], sy.FILL_I1)
        self.gleich("surface_fraction", self.alt["frac"], sy.FILL_F)
        self.assertTrue(np.array_equal(self.neu["building_id"] > 0, self.alt["bid"] > 0))

    def test_laub(self):
        self.assertTrue(np.allclose(self.neu["zlad"], self.alt["zlad"]))
        a = np.where(self.alt["lad"] > 0, self.alt["lad"], 0.0)
        n = np.where(self.neu["lad"] > 0, self.neu["lad"], 0.0)
        self.assertTrue(np.array_equal(n, a), f"lad: {int((n != a).sum())} Werte verschieden")
        self.assertGreater(int((n > 0).sum()), 0)


if __name__ == "__main__":
    unittest.main()
