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
    def test_fehlender_wind_bleibt_leer(self):
        wind = np.array([np.inf, -np.inf, np.nan, 0., 30.])
        vergleich = utci(30., 30., wind, 40.)
        self.assertTrue(np.isnan(vergleich[:3]).all())
        np.testing.assert_allclose(vergleich[3:], utci(30., 30., [0.5, 17.], 40.))

    def test_nan_und_monotonie(self):
        u = utci(np.array([30.0, 30.0, 30.0, np.nan]), np.array([40.0, 60.0, 80.0, 50.0]), 2.0, 40.0)
        self.assertTrue(np.isnan(u[3]))
        self.assertTrue(u[0] < u[1] < u[2])                  # mehr Strahlung, mehr Belastung

    def test_ausserhalb_polynom_nan(self):
        # 30 m/s liegt außerhalb 0,5–17 m/s: ohne Begrenzung NaN, mit Begrenzung (Vorgabe, wie PALM) 17 m/s
        self.assertTrue(np.isnan(utci(30.0, 30.0, 30.0, 40.0, wind_begrenzen=False)))
        self.assertEqual(float(utci(30.0, 30.0, 30.0, 40.0)), float(utci(30.0, 30.0, 17.0, 40.0)))


class LufttemperaturAusTheta(unittest.TestCase):
    """DECISIONS 21.12., S0-3: ta = Θ·Exner(p(z)) − 273,15 mit hydrostatischem p(z) aus dem Bodendruck des Falls."""

    def test_bei_994_hpa_ergibt_t(self):
        from klimacheck_core.antrieb import theta_aus_t
        from klimacheck_core.komfort import lufttemperatur
        th = float(theta_aus_t(30.0, 99400.0))
        ta, pz = lufttemperatur(th, 0.0, 99400.0)
        self.assertAlmostEqual(float(ta), 30.0, places=9)
        self.assertAlmostEqual(float(pz), 99400.0, places=6)
        ta, pz = lufttemperatur(np.array([th, th]), 1.5, 99400.0)      # Θ konstant: trockenadiabatisch
        np.testing.assert_allclose(ta, 30.0 - 9.81 / 1005 * 1.5, atol=1e-4)
        self.assertLess(float(pz[0]), 99400.0)

    def test_alte_faelle_unveraendert_und_1000_hpa_nahe(self):
        """Fälle vor S0 (ohne Druckangabe, S0-7) rechnen exakt wie bisher Θ − 0,0098·z mit p = 1000 hPa; mit
        1000 hPa Falldruck weicht die neue Rechnung nur um (0,0098 − g/c_p)·z ab."""
        from klimacheck_core.komfort import lufttemperatur
        th = np.array([300.0, 310.0])
        for z in (1.0, 1.5, 10.0):
            ta, pz = lufttemperatur(th, z)
            np.testing.assert_array_equal(ta, th - 273.15 - 0.0098 * z)
            self.assertEqual(pz, 100000.0)
            neu, _ = lufttemperatur(th, z, 100000.0)
            np.testing.assert_allclose(neu, th - 273.15 - 0.0098 * z, atol=5e-5 * z)


class DruckAusT(unittest.TestCase):
    """Block A 23.12.2026 (DECISIONS 21.12., S0-3 nachgezogen): Druck der 2-m-Diagnosen aus ta in der Höhe z."""

    def test_wie_lufttemperatur(self):
        """Für dasselbe Θ, z und p_boden derselbe Druck wie lufttemperatur()."""
        from klimacheck_core.komfort import druck_aus_t, lufttemperatur
        th = np.array([295.0, 303.15, 312.5])
        for z in (0.0, 1.5, 2.0, 10.0):
            for p_boden in (99400.0, 100000.0, 101325.0):
                with self.subTest(z=z, p_boden=p_boden):
                    ta, pz = lufttemperatur(th, z, p_boden)
                    np.testing.assert_allclose(druck_aus_t(ta, z, p_boden), pz, rtol=1e-12)

    def test_ohne_bodendruck_1000_hpa(self):
        from klimacheck_core.komfort import druck_aus_t, rh_aus_q
        self.assertEqual(druck_aus_t(np.array([31.0, 20.0]), 2.0), 100000.0)
        self.assertEqual(druck_aus_t(31.0, 2.0, None), 100000.0)
        q, ta = np.array(0.011), np.array(31.0)
        self.assertEqual(float(rh_aus_q(q, ta, druck_aus_t(ta, 2.0))), float(rh_aus_q(q, ta)))
