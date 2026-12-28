"""Prüfbefunde Teil 3 (creu 28.12.2026), Kern: B16 relative Feuchte wie PALM-BIO begrenzt."""
import importlib.util
import unittest

import numpy as np

from klimacheck_core import komfort

MIT_PTC = importlib.util.find_spec("pythermalcomfort") is not None


@unittest.skipUnless(MIT_PTC, "pythermalcomfort fehlt")
class B16Feuchte(unittest.TestCase):
    def test_ueber_100_wie_100(self):
        u = komfort.utci([30.0] * 5, [45.0] * 5, [2.0] * 5, [100.0, 104.0, np.nan, -1.0, 50.0])
        self.assertTrue(np.isfinite(u[1]))
        self.assertEqual(u[1], u[0])                     # wie PALM (biometeorology_mod.f90 1538)
        self.assertTrue(np.isnan(u[2]) and np.isnan(u[3]))   # fehlend und negativ bleiben leer
        self.assertTrue(np.isfinite(u[4]))


if __name__ == "__main__":
    unittest.main()
