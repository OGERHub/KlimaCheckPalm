"""Tests für den Simple-Forcing-Antrieb (nur numpy)."""
import sys
import unittest
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.antrieb import (SimpleForcing, linearer_tagesgang,  # noqa: E402
                                     mischungsverhaeltnis, stundenprofile, synthetic_yaml)


class Tagesgang(unittest.TestCase):
    """Sollwerte aus den ENVI-met-Dialogen (Bildschirmfotos des Projektleiters, 2026-11-11)."""

    def test_heisser_tag_temperatur(self):
        t = linearer_tagesgang(21, 5, 35, 16)
        for h, soll in [(0, 26.38), (4, 22.08), (5, 21.00), (6, 22.27), (10, 27.36),
                        (16, 35.00), (17, 33.92), (23, 27.46)]:
            self.assertAlmostEqual(t[h], soll, places=2)

    def test_heisser_tag_feuchte(self):
        rh = linearer_tagesgang(43, 16, 75, 4)
        for h, soll in [(0, 64.33), (4, 75.00), (5, 72.33), (16, 43.00), (23, 61.67)]:
            self.assertAlmostEqual(rh[h], soll, places=2)

    def test_milder_tag(self):
        t = linearer_tagesgang(17, 5, 28, 16)
        for h, soll in [(0, 21.23), (3, 18.69), (12, 24.00), (20, 24.62)]:
            self.assertAlmostEqual(t[h], soll, places=2)

    def test_gleiche_uhrzeit_verboten(self):
        with self.assertRaises(ValueError):
            linearer_tagesgang(1, 5, 2, 5)


class Profile(unittest.TestCase):
    def setUp(self):
        self.f = SimpleForcing()
        self.p = stundenprofile(self.f)

    def test_mischungsschicht_und_parcel(self):
        z, pt, zi = self.p["z"], self.p["pt"], self.p["zi"]
        self.assertEqual(zi[5], 0.0)                           # Tmin: keine Mischungsschicht
        self.assertAlmostEqual(zi[16], 14.0 / 0.0033, places=3)
        unten = z <= zi[16]
        self.assertTrue(np.allclose(pt[16, unten], 35.0 + 273.15))
        self.assertTrue(np.all(np.diff(pt[16]) >= -1e-9))      # nirgends labil
        self.assertTrue(np.allclose(pt[16, ~unten], 294.15 + 0.0033 * z[~unten]))
        self.assertGreater(zi[8], 100.0)                       # um 8 Uhr über einem 100-m-Oberrand

    def test_feuchte(self):
        # 35 °C, 43 %: e = 0,43 * 5,62 kPa ≈ 2,42 kPa -> r ≈ 15,4 g/kg
        self.assertAlmostEqual(float(mischungsverhaeltnis(35.0, 43.0, 1e5)), 0.0154, places=3)

    def test_wind(self):
        z, u, v = self.p["z"], self.p["u"], self.p["v"]
        i10 = int(np.argmin(abs(z - 10.0)))
        self.assertAlmostEqual(u[0, i10], 0.0, places=6)       # Vorgabe 180° = aus Süden
        self.assertAlmostEqual(v[0, i10], 2.0, places=6)       # weht nach Norden
        self.assertEqual(u[0, 0], 0.0)
        p = stundenprofile(SimpleForcing(richtung=90.0))
        self.assertAlmostEqual(p["u"][0, i10], -2.0, places=6)  # 90° = aus Osten
        self.assertAlmostEqual(p["v"][0, i10], 0.0, places=6)

    def test_yaml(self):
        y = synthetic_yaml(self.f, "kc_test", "/tmp", datetime(2026, 7, 20), 0, 24)
        self.assertIn("    - synthetic", y)
        self.assertEqual(y.count("                - 2026-07-20"), 4 * 24)
        self.assertIn("length: 24 h", y)


class Sonnenstand(unittest.TestCase):
    """Identitäten der PALM-Sonnenformel: Mittagshöhe 90° − |φ − δ|, analytische Umkehr für 30°."""

    def setUp(self):
        import math
        from datetime import date
        from klimacheck_core.antrieb import les_fenster, sonnenhoehe
        self.m, self.les_fenster, self.sonnenhoehe = math, les_fenster, sonnenhoehe
        self.phi, self.lam, self.tag = 50.94, 6.96, date(2026, 7, 20)
        doy = self.tag.timetuple().tm_yday
        d2 = 2 * math.pi / 365
        self.dekl = math.degrees(math.asin(math.sin(math.radians(23.45)) * math.sin(d2 * doy - d2 * 81)))
        self.mittag_utc = (math.pi - math.radians(self.lam)) / (2 * math.pi) * 86400   # Stundenwinkel 0

    def test_mittagshoehe(self):
        doy = self.tag.timetuple().tm_yday
        h = self.sonnenhoehe(self.phi, self.lam, doy, self.mittag_utc)
        self.assertAlmostEqual(h, 90 - abs(self.phi - self.dekl), places=6)

    def test_fenster_analytisch(self):
        m = self.m
        p, d = m.radians(self.phi), m.radians(self.dekl)
        H = m.degrees(m.acos((m.sin(m.radians(30)) - m.sin(p) * m.sin(d)) / (m.cos(p) * m.cos(d))))
        mitte = self.mittag_utc / 3600 + 2                                       # MESZ
        von, bis, beginn, ende = self.les_fenster(self.phi, self.lam, self.tag, 30.0, 2)
        self.assertAlmostEqual(beginn, mitte - H / 15, delta=1 / 60)
        self.assertAlmostEqual(ende, mitte + H / 15, delta=1 / 60)
        self.assertEqual((von, bis), (round(mitte - H / 15), round(mitte + H / 15)))


if __name__ == "__main__":
    unittest.main()
