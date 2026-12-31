"""Tests für Antriebsprofile und optional die Winddämpfung aus dem PALM-meteo-Original."""
import math
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.antrieb import (SimpleForcing, linearer_tagesgang,  # noqa: E402
                                     mischungsverhaeltnis, stundenprofile, synthetic_yaml)
from klimacheck_core.meldungen import Meldung  # noqa: E402

BODEN_K = [295.0, 294.5, 294.0, 293.0, 292.0, 290.0, 288.0, 285.0]   # Bodentemperatur aus dem Fallbau (S0-5)


class Tagesgang(unittest.TestCase):
    """Sollwerte aus den ENVI-met-Dialogen (Bildschirmfotos des Projektleiters, 2026-11-11)."""

    def test_wasser_annahme_nach_jahreszeit(self):
        from klimacheck_core.antrieb import wasser_annahme
        self.assertEqual(wasser_annahme(1), (4.0, "winter"))
        self.assertEqual(wasser_annahme(4), (9.85, "fruehjahr"))
        self.assertEqual(wasser_annahme(7), (19.0, "sommer"))
        self.assertEqual(wasser_annahme(10), (14.43, "herbst"))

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
        y = synthetic_yaml(self.f, "kc_test", "/tmp", datetime(2026, 7, 20), 0, 24, boden_t_k=BODEN_K)
        self.assertIn("    - synthetic", y)
        self.assertEqual(y.count("                - 2026-07-20"), 4 * 24)
        self.assertIn("length: 24 h", y)


class BodenUndWind(unittest.TestCase):
    """S0-5: Treiber immer mit acht Bodenwerten; S0-6: Namelist-Windprofil = antrieb._profile."""

    def test_treiber_mit_acht_werten_auf_bodentiefen(self):
        from klimacheck_core.palm_parameter import BODENTIEFEN_M
        y = synthetic_yaml(SimpleForcing(), "kc", "/tmp", datetime(2026, 7, 20), 0, 2, boden_t_k=BODEN_K)
        z = y.splitlines()
        i = z.index("        soil_t:")
        self.assertEqual(z[i + 2], "                - [" + ", ".join(f"{t:.4f}" for t in BODEN_K) + "]")
        self.assertEqual(z[i + 3], "            heights: [" + ", ".join(f"{h:.4f}" for h in BODENTIEFEN_M) + "]")
        self.assertEqual(z[i + 6], "                - [" + ", ".join(["0.2500"] * 8) + "]")
        self.assertEqual(z[i + 7], z[i + 3])
        experte = synthetic_yaml(SimpleForcing(), "kc", "/tmp", datetime(2026, 7, 20), 0, 2, boden_t_k=BODEN_K,
                                 boden={"soil_temperature_c": [10.0] * 8}).splitlines()
        self.assertEqual(experte[i + 2], "                - [" + ", ".join(["283.1500"] * 8) + "]")
        with self.assertRaises(ValueError):
            synthetic_yaml(SimpleForcing(), "kc", "/tmp", datetime(2026, 7, 20), 0, 2, boden_t_k=BODEN_K[:4])

    def test_windprofil_namelist_wie_profile(self):
        from klimacheck_core.antrieb import _profile, windprofil_namelist
        for f in (SimpleForcing(), SimpleForcing(richtung=245.0, wind_10m=3.1, z0=0.5, z_log_max=137.0)):
            w = windprofil_namelist(f)
            self.assertEqual((w["z"][0], w["u"][0], w["v"][0]), (0.0, 0.0, 0.0))     # PAC0059/PAC0061
            self.assertEqual(w["z"][-1], f.z_log_max)
            self.assertTrue(all(h <= f.z_log_max for h in w["z"]))
            p = _profile(SimpleForcing(**{**f.__dict__, "hoehen": w["z"]}), [20.0], [50.0], [1e5], [f.wind_10m], [300.0])
            np.testing.assert_allclose(w["u"], p["u"][0], atol=1e-12)
            np.testing.assert_allclose(w["v"], p["v"][0], atol=1e-12)
            gemeinsam = [h for h in f.hoehen if h <= f.z_log_max]
            self.assertEqual(w["z"][:len(gemeinsam)], gemeinsam)        # dieselben Höhen wie _profile

    def test_messhoehe_ueber_z_log_max_trifft_messwert(self):
        """Nachauftrag 22.12.2026 (K3): 3 m/s in 150 m bei z_log_max 100 m ergibt 3 m/s in 150 m (oberhalb z_log_max
        konstant); wind_in_10m und das Namelist-Profil folgen derselben Normierung."""
        from klimacheck_core.antrieb import _profile, windform, wind_in_10m, windprofil_namelist
        f = SimpleForcing(wind_10m=3.0, wind_hoehe_m=150.0, z_log_max=100.0, z0=0.1)
        np.testing.assert_allclose(f.wind_10m * windform([150.0, 100.0, 300.0], f), [3.0, 3.0, 3.0], atol=1e-12)
        self.assertAlmostEqual(wind_in_10m(f), 3.0 * math.log(10.0 / 0.1) / math.log(100.0 / 0.1), places=12)
        w = windprofil_namelist(f)
        self.assertAlmostEqual(math.hypot(w["u"][-1], w["v"][-1]), 3.0, places=12)    # letzte Höhe z_log_max
        p = _profile(SimpleForcing(**{**f.__dict__, "hoehen": [10.0, 150.0]}), [20.0], [50.0], [1e5], [3.0], [300.0])
        self.assertAlmostEqual(math.hypot(p["u"][0][1], p["v"][0][1]), 3.0, places=12)
        g = SimpleForcing(wind_10m=3.0, wind_hoehe_m=8.0, z_log_max=100.0, z0=0.1)       # unter z_log_max unverändert
        self.assertAlmostEqual(float(g.wind_10m * windform([8.0], g)[0]), 3.0, places=12)
        with self.assertRaises(Meldung):
            windform([10.0], SimpleForcing(wind_hoehe_m=150.0, z_log_max=0.05, z0=0.1))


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
        # DECISIONS 21.12., S0-9: Beginn abgerundet, Ende aufgerundet
        self.assertEqual((von, bis), (m.floor(mitte - H / 15), m.ceil(mitte + H / 15)))

    def test_fenster_sonnenaufgang_bis_untergang_15_grad(self):
        """Vorgabe 1,5° (PALM min_stable_coszen, radiation_model_mod.f90:451): zur Stunde von höchstens 1,5°,
        zur Stunde von + 1 h darüber; symmetrisch am Ende. Gilt für Köln, Liebig und Steinmühle."""
        from datetime import date
        from klimacheck_core.antrieb import SONNE_AB_GRAD
        self.assertEqual(SONNE_AB_GRAD, 1.5)
        self.assertAlmostEqual(self.m.cos(self.m.radians(90 - 1.5)), 0.0262, places=4)
        for phi, lam, tag in ((self.phi, self.lam, self.tag), (50.80501092353062, 8.763544183521477, date(2015, 7, 10)),
                              (50.7684419, 8.7544749, date(2026, 6, 26))):
            von, bis, beginn, ende = self.les_fenster(phi, lam, tag, utc_versatz=2)
            doy = tag.timetuple().tm_yday
            h = lambda s: self.sonnenhoehe(phi, lam, doy, ((s - 2) % 24) * 3600.0)  # noqa: E731
            self.assertLessEqual(h(von), 1.5)
            self.assertGreater(h(von + 1), 1.5)
            self.assertLessEqual(h(bis), 1.5)
            self.assertGreater(h(bis - 1), 1.5)
            self.assertLessEqual(von, beginn)
            self.assertGreaterEqual(bis, ende)
        # Liebig 10.07.2015 und Steinmühle 26.06.2026: 5–22 Uhr MESZ, 17 h statt 9 h bei 30° (gerundet 9–18)
        self.assertEqual(self.les_fenster(50.80501092353062, 8.763544183521477, date(2015, 7, 10), utc_versatz=2)[:2], (5, 22))
        self.assertEqual(self.les_fenster(50.7684419, 8.7544749, date(2026, 6, 26), utc_versatz=2)[:2], (5, 22))
        with self.assertRaises(Exception):                 # keine Vorgabe 2 (Ortszeit, creu 24.12.2026)
            self.les_fenster(50.7684419, 8.7544749, date(2026, 6, 26))

    def test_les_beginn_mitternacht(self):
        """LES-Beginn 00:00 Ortszeit des Lauftags, Ende bleibt Sonnenuntergang (1,5°, aufgerundet); Projektleiter
        22.12.2026, ersetzt den Beginn aus S0-9. Ohne Schalter unverändert."""
        from datetime import date
        for phi, lam, tag in ((self.phi, self.lam, self.tag), (50.80501092353062, 8.763544183521477, date(2015, 7, 10)),
                              (50.7684419, 8.7544749, date(2026, 6, 26))):
            sonne = self.les_fenster(phi, lam, tag, utc_versatz=2)
            mitternacht = self.les_fenster(phi, lam, tag, utc_versatz=2, beginn_mitternacht=True)
            self.assertEqual(mitternacht, (0,) + sonne[1:])
        self.assertEqual(self.les_fenster(50.80501092353062, 8.763544183521477, date(2015, 7, 10), utc_versatz=2,
                                          beginn_mitternacht=True)[:2], (0, 22))


class Messhoehe(unittest.TestCase):
    """Windmesshöhe als Bezugshöhe des Log-Profils (Projektleiter 22.12.2026, Festlegung 6; Steinmühle 8 m)."""

    def test_profil_geht_durch_den_messwert(self):
        import math
        from klimacheck_core.antrieb import wind_in_10m, windform
        f = SimpleForcing(wind_10m=3.0, wind_hoehe_m=8.0)
        self.assertAlmostEqual(float(windform([8.0], f)[0]), 1.0, places=12)
        # 10-m-Wind = 3·ln(10/0,1)/ln(8/0,1) = 3·4,605170/4,382027 = 3,152767 m/s
        self.assertAlmostEqual(wind_in_10m(f), 3.0 * math.log(100.0) / math.log(80.0), places=12)
        self.assertAlmostEqual(wind_in_10m(f), 3.152767, places=6)
        self.assertEqual(wind_in_10m(SimpleForcing(wind_10m=3.0)), 3.0)          # Vorgabe 10 m unverändert

    def test_reihe_liest_messhoehe(self):
        import json
        import tempfile
        from klimacheck_core.antrieb import reihe_laden
        p = Path(tempfile.mkdtemp()) / "r_protokoll.json"
        st = [{"modellzeit": f"2026-06-27T{h:02d}:00:00", "utc": (datetime(2026, 6, 26, 23) + timedelta(hours=h)).isoformat(),
               "t_c": 20.0, "rh": 60.0, "wind": 2.0, "p_hpa": 1000.0} for h in range(24)]
        kopf = {"stunden": st, "zeit_modell_utc": 1.0, "richtung": 180.0, "wind_min": 2.0}
        p.write_text(json.dumps({**kopf, "messhoehen_m": {"wind": 8, "t": 2}}))
        self.assertEqual(reihe_laden(p).wind_hoehe_m, 8.0)
        p.write_text(json.dumps(kopf))
        self.assertEqual(reihe_laden(p).wind_hoehe_m, 10.0)


if __name__ == "__main__":
    unittest.main()


class Messreihe(unittest.TestCase):
    """Gemessener Antrieb (Reihe) gegen das einfache Profil und die PALM-Vorgaben für externe Strahlung."""

    def setUp(self):
        import json
        import tempfile
        from datetime import timedelta
        from klimacheck_core.antrieb import linearer_tagesgang
        self.f = SimpleForcing()
        t = linearer_tagesgang(self.f.t_min, self.f.h_t_min, self.f.t_max, self.f.h_t_max)
        rh = linearer_tagesgang(self.f.rh_min, self.f.h_rh_min, self.f.rh_max, self.f.h_rh_max)
        # zwei gleiche Tage in UTC; Ortszeit = UTC (utc_versatz 0), damit Index = Uhrzeit
        self.t0 = datetime(2026, 7, 19)
        stunden = []
        for i in range(48):
            sw = max(0.0, 800.0 * np.sin(np.pi * ((i % 24) - 5) / 14)) if 5 <= i % 24 <= 19 else 0.0
            stunden.append({"utc": (self.t0 + timedelta(hours=i)).isoformat(), "t_c": float(t[i % 24]),
                            "rh": float(rh[i % 24]), "wind": self.f.wind_10m, "p_hpa": self.f.p_boden / 100,
                            "sw_global": sw, "sw_dif": 0.2 * sw, "lw": 380.0})
        self.pfad = Path(tempfile.mkdtemp()) / "x_protokoll.json"
        self.pfad.write_text(json.dumps({"richtung": self.f.richtung, "stunden": stunden}))

    def test_wasser(self):
        import json
        from klimacheck_core.antrieb import reihe_laden, wasser_tagesmittel
        self.assertIsNone(reihe_laden(self.pfad).wasser)                      # ohne Sensor: None
        d = json.loads(self.pfad.read_text())
        for i, st in enumerate(d["stunden"]):
            st["wasser_c"] = 20.0 + (i % 24) / 23.0                         # 20 bis 21 °C über den Tag
        self.pfad.write_text(json.dumps(d))
        r = reihe_laden(self.pfad)
        self.assertAlmostEqual(wasser_tagesmittel(r, (self.t0 + timedelta(days=1)).date(), 0), 20.5)

    def test_reihe_gibt_tagesgang_wieder(self):
        from klimacheck_core.antrieb import reihe_laden, reihenprofile
        r = reihe_laden(self.pfad)
        a, b = stundenprofile(self.f), reihenprofile(r, self.f)
        for k in ("pt", "qv", "u", "v", "zi"):
            np.testing.assert_allclose(b[k][24:48], a[k], rtol=1e-12, atol=1e-12, err_msg=k)

    def test_kennwerte_des_ortstags(self):
        from klimacheck_core.antrieb import reihe_als_simple, reihe_laden
        g = reihe_als_simple(reihe_laden(self.pfad), datetime(2026, 7, 20).date(), 0)
        self.assertEqual((g.t_min, g.h_t_min, g.t_max, g.h_t_max), (21.0, 5, 35.0, 16))
        self.assertEqual((g.rh_max, g.h_rh_max), (75.0, 4))

    def test_konstanter_tag(self):
        import json
        from klimacheck_core.antrieb import linearer_tagesgang, reihe_als_simple, reihe_laden
        d = json.loads(self.pfad.read_text())
        for s in d["stunden"]:
            s["rh"] = 60.0
        self.pfad.write_text(json.dumps(d))
        g = reihe_als_simple(reihe_laden(self.pfad), datetime(2026, 7, 20).date(), 0)
        self.assertNotEqual(g.h_rh_min, g.h_rh_max)
        self.assertTrue(np.all(linearer_tagesgang(g.rh_min, g.h_rh_min, g.rh_max, g.h_rh_max) == 60.0))

    def test_yaml_aus_reihe(self):
        from klimacheck_core.antrieb import reihe_laden, synthetic_yaml_reihe
        r = reihe_laden(self.pfad)
        y = synthetic_yaml_reihe(r, self.f, "kc_r", "/tmp", datetime(2026, 7, 20, 6), 10, boden_t_k=BODEN_K)
        self.assertIn("origin_time: 2026-07-20 06:00:00", y)
        self.assertIn("length: 10 h", y)
        self.assertEqual(y.count("                - 2026-07-20"), 4 * 11)
        alt = synthetic_yaml(self.f, "kc_r", "/tmp", datetime(2026, 7, 20), 6, 16, boden_t_k=BODEN_K).splitlines()[1:]
        neu = y.splitlines()[1:]
        self.assertEqual(neu, alt)          # Profile wie beim einfachen Profil, Boden vom Fallbau (S0-5)
        with self.assertRaises(ValueError):
            synthetic_yaml_reihe(r, self.f, "kc_r", "/tmp", datetime(2026, 7, 20, 20), 6,
                                 boden_t_k=BODEN_K)   # über das Reihenende

    def test_strahlung_fuer_palm(self):
        from klimacheck_core.antrieb import reihe_laden, strahlung_reihe
        s = strahlung_reihe(reihe_laden(self.pfad), datetime(2026, 7, 20, 8), 10)
        self.assertEqual(s["time_rad"][0], 0.0)
        self.assertEqual(s["time_rad"][-1], 36000.0)
        self.assertEqual(len(s["rad_sw_in"]), 11)
        self.assertAlmostEqual(s["rad_sw_in_dif"][4], 0.2 * s["rad_sw_in"][4])


class DruckUndTheta(unittest.TestCase):
    """DECISIONS 21.12., S0-1/S0-2: Θ = T·(1000 hPa/p)^(R/c_p) wie PALM (R/c_p = 287/1005, p_0 = 1000 hPa)."""

    def test_umrechnung_bei_drei_druecken(self):
        from klimacheck_core.antrieb import t_aus_theta, theta_aus_t
        for p_hpa, soll in ((1000.0, 303.15), (994.0, 303.15 * (1000 / 994) ** (287 / 1005)),
                            (1013.25, 303.15 * (1000 / 1013.25) ** (287 / 1005))):
            with self.subTest(p_hpa=p_hpa):
                th = float(theta_aus_t(30.0, p_hpa * 100))
                self.assertAlmostEqual(th, soll, places=10)
                self.assertAlmostEqual(float(t_aus_theta(th, p_hpa * 100)), 30.0, places=10)
        self.assertAlmostEqual(float(theta_aus_t(30.0, 99400.0)) - 303.15, 0.5214, places=3)     # Befund B1
        self.assertAlmostEqual(float(theta_aus_t(30.0, 101325.0)) - 303.15, -1.1374, places=3)  # Befund B2

    def test_profil_am_boden_ergibt_vorgegebene_t(self):
        """PALM rechnet T = Θ·Exner(p_surf); mit p_surf = p_boden ergibt sich am Boden die vorgegebene T."""
        from dataclasses import replace
        from klimacheck_core.antrieb import t_aus_theta
        f = replace(SimpleForcing(), p_boden=99400.0)
        p = stundenprofile(f)
        t = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
        np.testing.assert_allclose(t_aus_theta(p["pt"][:, 0], f.p_boden), t, atol=1e-9)

    def test_reihenprofil_und_p_surf(self):
        """Messreihe: Θ am Boden mit dem Falldruck, p_surf im YAML ist derselbe Wert."""
        import json
        import tempfile
        from dataclasses import replace
        from klimacheck_core.antrieb import reihe_laden, reihenprofile, synthetic_yaml_reihe, t_aus_theta
        t0 = datetime(2026, 7, 19)
        stunden = [{"utc": (t0 + timedelta(hours=i)).isoformat(), "t_c": 15.0 + i % 24 * 0.5, "rh": 60.0,
                    "wind": 2.0, "p_hpa": 990.0 + (i % 5), "sw_global": 0.0, "sw_dif": 0.0, "lw": 350.0}
                   for i in range(48)]
        pfad = Path(tempfile.mkdtemp()) / "r_protokoll.json"
        pfad.write_text(json.dumps({"richtung": 200.0, "stunden": stunden}))
        r = reihe_laden(pfad)
        f = replace(SimpleForcing(), p_boden=99300.0)
        p = reihenprofile(r, f)
        np.testing.assert_allclose(t_aus_theta(p["pt"][:, 0], f.p_boden), r.t, atol=1e-9)
        yaml = synthetic_yaml_reihe(r, f, "x", "/tmp/x", datetime(2026, 7, 20, 8), 2, boden_t_k=BODEN_K)
        self.assertIn("p_surf: 99300.0", yaml)
        # Block A 23.12.2026 (S0-2 nachgezogen): q mit dem Bodendruck des Falls für jede Stunde (Vorgabe "fall"),
        # mit q_druck="stunde" wie vorher mit dem Druck je Stunde (Profilansicht älterer Fälle)
        from klimacheck_core.antrieb import mischungsverhaeltnis
        np.testing.assert_allclose(p["qv"][:, 0], mischungsverhaeltnis(r.t, r.rh, f.p_boden), rtol=1e-12)
        np.testing.assert_allclose(p["qv"][:, -1], p["qv"][:, 0], rtol=0)
        alt = reihenprofile(r, f, q_druck="stunde")
        np.testing.assert_allclose(alt["qv"][:, 0], mischungsverhaeltnis(r.t, r.rh, r.p), rtol=1e-12)
        for k in ("pt", "u", "v", "zi"):
            np.testing.assert_array_equal(alt[k], p[k], err_msg=k)
        self.assertGreater(np.abs(alt["qv"] - p["qv"]).max(), 1e-6)
        with self.assertRaises(ValueError):
            reihenprofile(r, f, q_druck="mittel")


class VorlaufLuft(unittest.TestCase):
    """DECISIONS 21.12., S0-4: Vorlauf-Luft aus den 24 h vor Rechenbeginn, PALM-Formel mit 1 h Verzug."""

    LAT, LON = 50.805, 8.7635

    def formel(self, v, beginn):
        """PALM: pt = mean + amp·cos(Zenit(τ − 1 h)), τ ∈ [beginn − 24 h, beginn], als T mit Exner(p)."""
        from klimacheck_core.antrieb import _cos_zenit_palm, exner
        n = round(v["fenster_h"])
        z = [beginn - timedelta(hours=n) + timedelta(minutes=m) for m in range(n * 60 + 1)]
        c = np.array([_cos_zenit_palm(self.LAT, self.LON, x - timedelta(hours=1)) for x in z])
        return (v["spinup_pt_mean_k"] + v["spinup_pt_amplitude_k"] * c) * float(exner(v["p_boden_pa"])) - 273.15

    def test_extreme_trifft_tmin_tmax(self):
        from klimacheck_core.antrieb import vorlauf_luft, vorlauf_stunden
        beginn = datetime(2026, 7, 20, 7)
        st = vorlauf_stunden(beginn)
        self.assertEqual((st[0], st[-1], len(st)), (beginn - timedelta(hours=24), beginn, 25))
        t = linearer_tagesgang(18.0, 5, 33.0, 16)
        werte = [float(t[(x + timedelta(hours=2)).hour]) for x in st]
        v = vorlauf_luft(st, werte, 99400.0, beginn, self.LAT, self.LON, "extreme", 2)
        f = self.formel(v, beginn)
        self.assertAlmostEqual(f.min(), min(werte), delta=0.01)
        self.assertAlmostEqual(f.max(), max(werte), delta=0.01)
        self.assertAlmostEqual(v["formel_t_min_c"], min(werte), delta=0.01)

    def test_wettergang_kleinste_quadrate(self):
        from klimacheck_core.antrieb import _cos_zenit_palm, exner, vorlauf_luft, vorlauf_stunden
        beginn = datetime(2026, 7, 20, 7)
        st = vorlauf_stunden(beginn)
        werte = [20.0 + 6 * np.sin(i / 3.0) + (i % 4) * 0.3 for i in range(len(st))]
        v = vorlauf_luft(st, werte, 100000.0, beginn, self.LAT, self.LON, "wettergang")
        c = np.array([_cos_zenit_palm(self.LAT, self.LON, x - timedelta(hours=1)) for x in st])
        ex = float(exner(100000.0))

        def ssq(m, a):
            return float((((m + a * c) * ex - 273.15 - np.array(werte)) ** 2).sum())
        best = ssq(v["spinup_pt_mean_k"], v["spinup_pt_amplitude_k"])
        for dm, da in ((0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05)):
            self.assertLess(best, ssq(v["spinup_pt_mean_k"] + dm, v["spinup_pt_amplitude_k"] + da))
        self.assertAlmostEqual(v["abweichung_mittel_k"], 0.0, places=6)

    def test_unbekanntes_verfahren(self):
        from klimacheck_core.antrieb import vorlauf_luft, vorlauf_stunden
        beginn = datetime(2026, 7, 20, 7)
        with self.assertRaises(ValueError):
            vorlauf_luft(vorlauf_stunden(beginn), [20.0] * 25, 1e5, beginn, self.LAT, self.LON, "mittel")

    def test_fenster_beide_enden_mindestens_24_h(self):
        """DECISIONS 21.12., S0-4: Stundenwerte beginn − N h … beginn, N = max(24 h, Vorlaufdauer)."""
        from klimacheck_core.antrieb import vorlauf_luft, vorlauf_stunden
        beginn = datetime(2026, 7, 20, 7)
        t = linearer_tagesgang(18.0, 5, 33.0, 16)
        for dauer, n in ((24, 24), (36, 36), (6, 24)):
            st = vorlauf_stunden(beginn, dauer)
            self.assertEqual((st[0], st[-1], len(st)), (beginn - timedelta(hours=n), beginn, n + 1))
            werte = [float(t[(x + timedelta(hours=2)).hour]) for x in st]
            v = vorlauf_luft(st, werte, 1e5, beginn, self.LAT, self.LON, "extreme", 2)
            self.assertEqual((v["fenster_h"], v["stundenwerte"]), (n, n + 1))
            self.assertEqual(v["stunden_utc"], [(beginn - timedelta(hours=n)).isoformat(), beginn.isoformat()])
            f = self.formel(v, beginn)
            self.assertAlmostEqual(f.min(), min(werte), delta=0.01)
            self.assertAlmostEqual(f.max(), max(werte), delta=0.01)
        with self.assertRaises(ValueError):                      # Stunden müssen mit dem Rechenbeginn enden
            st = vorlauf_stunden(beginn)[:-1]
            vorlauf_luft(st, [20.0] * len(st), 1e5, beginn, self.LAT, self.LON)

    def test_gegenprobe_liebig_2015(self):
        """Liebig 09./10.07.2015 (Messreihe von kc_liebig_ist_v0_2_0_1, nur gelesen), 25 Stundenwerte bis zum
        eingefrorenen Rechenbeginn: mittlere Abweichung ≈ −0,17 K."""
        import json
        from klimacheck_core.antrieb import vorlauf_luft, vorlauf_stunden
        pfad = Path("/datadisk/klimacheck_daten/0.2/jobs/kc_liebig_ist_v0_2_0_1/"
                    "kc_liebig_ist_v0_2_0_1_antrieb_reihe.json")
        if not pfad.is_file():
            self.skipTest("Liebig-Messreihe nicht vorhanden")
        z = {datetime.fromisoformat(h["utc"]): h for h in json.loads(pfad.read_text())["stunden"]}
        beginn = datetime(2015, 7, 10, 7)                      # origin_date_time des Falls (LES ab 9 Uhr MESZ)
        st = vorlauf_stunden(beginn)
        t = [z[x]["t_c"] for x in st]
        p = float(np.mean([z[x]["p_hpa"] for x in st])) * 100
        v = vorlauf_luft(st, t, p, beginn, 50.80501092353062, 8.763544183521477, "extreme", 2)
        self.assertEqual(len(st), 25)
        self.assertAlmostEqual(v["abweichung_mittel_k"], -0.17, delta=0.05)
        self.assertAlmostEqual(v["formel_t_max_c"], max(t), delta=0.01)
        self.assertAlmostEqual(v["formel_t_min_c"], min(t), delta=0.01)
        # eingefroren gebaut: 299,27 / 7,42 aus dem Lauftag (Befund A); neu deutlich anders
        self.assertGreater(abs(v["spinup_pt_amplitude_k"] - 7.42), 2.0)


class WinddaempfungOriginal(unittest.TestCase):
    def test_horizontale_abstaende_und_versetzte_windflaechen(self):
        """PALM-meteo aus PALM 25.10.1 (GPL-3.0-or-later): unveränderter Klassenkörper,
        nur Konfiguration, Laufzeitraster und Protokollierung isoliert bereitgestellt.
        Die Sollfaktoren stammen aus den Abständen des künstlichen Einzelhindernisses.
        """
        import ast
        import os
        from types import SimpleNamespace

        commit = "d0c15822d0c60a665445286b3036ac04eef7a3d6"
        wurzel = Path(os.environ.get("KC_PALM_SRC", Path.home() / "dev/_palm_src" / f"palm_model_system-{commit}"))
        quelle = wurzel / "packages/dynamic_driver/palm_meteo/palmmeteo_stdplugins/winddamp.py"
        if not quelle.is_file():
            self.skipTest("PALM-meteo-Original fehlt (KC_PALM_SRC)")
        baum = ast.parse(quelle.read_text(encoding="utf-8"))
        klasse = next(k for k in baum.body if isinstance(k, ast.ClassDef) and k.name == "WindDampPlugin")
        hindernis = np.zeros((3, 7, 9), dtype=bool)
        hindernis[1, 3, 4] = True

        def meldung(*args, **kwargs):
            self.fail(str(args))

        raum = dict(np=np, WritePluginMixin=object,
                    cfg=SimpleNamespace(winddamp=SimpleNamespace(stagger_method="minimum", damping_dist=2,
                                                               num_zeroed=1),
                                        output=SimpleNamespace(default_precision="f8")),
                    rt=SimpleNamespace(nz=3, ny=7, nx=9, obstacle_mask=hindernis),
                    log=lambda *a, **k: None, verbose=lambda *a, **k: None, die=meldung)
        exec(compile(ast.Module(body=[klasse], type_ignores=[]), str(quelle), "exec"), raum)
        plugin = raum["WindDampPlugin"]()
        plugin.check_config()
        felder = {"init_atmosphere_u": np.full((3, 7, 8), 3.),
                  "init_atmosphere_v": np.full((3, 6, 9), 4.),
                  "init_atmosphere_w": np.full((2, 7, 9), 5.),
                  "ls_forcing_left_u": np.full((2, 3, 7), 7.)}
        plugin.write_data(SimpleNamespace(variables=felder))
        faktor = np.ones_like(hindernis, dtype=float)
        for j in range(7):
            for i in range(9):
                abstand = abs(j - 3) + abs(i - 4)
                faktor[1, j, i] = 0. if abstand <= 1 else .5 if abstand == 2 else 1.
        np.testing.assert_array_equal(felder["init_atmosphere_u"],
                                      3. * np.minimum(faktor[:, :, :-1], faktor[:, :, 1:]))
        np.testing.assert_array_equal(felder["init_atmosphere_v"],
                                      4. * np.minimum(faktor[:, :-1, :], faktor[:, 1:, :]))
        np.testing.assert_array_equal(felder["init_atmosphere_w"],
                                      5. * np.minimum(faktor[:-1, :, :], faktor[1:, :, :]))
        np.testing.assert_array_equal(felder["ls_forcing_left_u"], 7.)
