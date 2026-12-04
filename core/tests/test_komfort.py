import importlib.util
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.antrieb import mischungsverhaeltnis  # noqa: E402
from klimacheck_core.komfort import rh_aus_q, utci  # noqa: E402

HAT_PTC = importlib.util.find_spec("pythermalcomfort") is not None


class Feuchte(unittest.TestCase):
    def test_rh_umkehrung(self):
        for t, rh in ((20.0, 80.0), (33.0, 40.0)):
            q = mischungsverhaeltnis(t, rh, 100000.0)
            self.assertAlmostEqual(float(rh_aus_q(q, t, 100000.0)), rh, places=6)


@unittest.skipUnless(HAT_PTC, "pythermalcomfort fehlt")
class Utci(unittest.TestCase):
    def test_nan_und_monotonie(self):
        u = utci(np.array([30.0, 30.0, 30.0, np.nan]), np.array([40.0, 60.0, 80.0, 50.0]), 2.0, 40.0)
        self.assertTrue(np.isnan(u[3]))
        self.assertTrue(u[0] < u[1] < u[2])                  # mehr Strahlung, mehr Belastung

    def test_ausserhalb_polynom_nan(self):
        # 30 m/s liegt außerhalb 0,5–17 m/s: ohne Begrenzung NaN, mit Begrenzung (Vorgabe, wie PALM) 17 m/s
        self.assertTrue(np.isnan(utci(30.0, 30.0, 30.0, 40.0, wind_begrenzen=False)))
        self.assertEqual(float(utci(30.0, 30.0, 30.0, 40.0)), float(utci(30.0, 30.0, 17.0, 40.0)))
