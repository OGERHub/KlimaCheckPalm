"""Strahlung: Messwert behalten, Rechenwert begrenzen (Korrektur Block C, creu 24.12.2026).

antrieb.reihe_laden rechnet mit global ≥ 0 und diffus zwischen 0 und global; das Protokoll behält den Messwert.
antrieb.strahlung_pruefen stuft diffus über global ein (BSRN auf Stundenwerte, eigene Annahme 5 W/m²).
"""
import datetime as dt
import json
import math
import tempfile
import unittest
from pathlib import Path

from klimacheck_core import antrieb as a


def protokoll(datei: Path, g, d, lw=330.0):
    t0 = dt.datetime(2026, 6, 27, 0)
    st = [{"utc": (t0 + dt.timedelta(hours=h)).isoformat(), "t_c": 20.0, "rh": 60.0, "wind": 1.0, "p_hpa": 1000.0,
           "sw_global": g[h], "sw_dif": d[h], "lw": lw} for h in range(len(g))]
    datei.write_text(json.dumps({"richtung": 200.0, "stunden": st}))
    return datei


class Begrenzung(unittest.TestCase):
    def test_reihe_laden_begrenzt_und_protokoll_behaelt_messwert(self):
        g = [0.0, -3.0, 0.0, 400.0, 400.0, 600.0]
        d = [0.0, -2.0, 4.0, 420.0, 100.0, 200.0]
        with tempfile.TemporaryDirectory() as t:
            p = protokoll(Path(t) / "x_protokoll.json", g, d)
            roh = p.read_bytes()
            r = a.reihe_laden(p)
            self.assertEqual(p.read_bytes(), roh)                          # Messwert bleibt im Protokoll
        self.assertEqual(r.sw.tolist(), [0.0, 0.0, 0.0, 400.0, 400.0, 600.0])           # global ≥ 0
        self.assertEqual(r.sw_dif.tolist(), [0.0, 0.0, 0.0, 400.0, 100.0, 200.0])      # diffus 0 bis global
        self.assertEqual(r.lw.tolist(), [330.0] * 6)                                    # lw unverändert
        self.assertEqual((r.sw - r.sw_dif).tolist(), [0.0, 0.0, 0.0, 0.0, 300.0, 400.0])  # direkt ≥ 0

    def test_normalfall_unveraendert(self):
        g = [0.0, 120.5, 650.0, 30.0]
        d = [0.0, 80.0, 150.0, 30.0]
        with tempfile.TemporaryDirectory() as t:
            r = a.reihe_laden(protokoll(Path(t) / "x_protokoll.json", g, d))
        self.assertEqual((r.sw.tolist(), r.sw_dif.tolist()), (g, d))

    def test_palm_treiber_nie_diffus_ueber_global_oder_negativ(self):
        g = [-4.0, -1.0, 0.0, 30.0, 300.0, 700.0, 50.0]
        d = [-3.0, 2.0, 6.0, 45.0, 350.0, 100.0, 0.0]
        with tempfile.TemporaryDirectory() as t:
            r = a.reihe_laden(protokoll(Path(t) / "x_protokoll.json", g, d))
        s = a.strahlung_reihe(r, r.zeiten[0], len(g) - 1)
        for sw, dif in zip(s["rad_sw_in"], s["rad_sw_in_dif"]):
            self.assertGreaterEqual(dif, 0.0)
            self.assertLessEqual(dif, sw)
            self.assertGreaterEqual(sw, 0.0)


class Nachtrag(unittest.TestCase):
    """Nachtrag creu 24.12.2026: global −2 mit diffus −3; negative Werte vor der Einstufung auf 0; projizierte Lage."""

    def test_global_minus2_diffus_minus3(self):
        from klimacheck_core import reihen_import as ri
        sw, dif = a.strahlung_rechenwerte([-2.0], [-3.0])
        self.assertEqual((sw.tolist(), dif.tolist()), ([0.0], [0.0]))
        self.assertEqual(ri.sw_dir_begrenzt(-2.0, -3.0), 0.0)                    # nicht 1
        self.assertEqual(ri.sw_dir_begrenzt(300.0, 320.0), 0.0)
        self.assertEqual(ri.sw_dir_begrenzt(300.0, -1.0), 300.0)
        p = a.strahlung_pruefen([dt.datetime(2026, 6, 27, 1)], [-2.0], [-3.0], (50.8, 8.77))
        self.assertEqual((p["negativ"], p["begrenzt"], p["diffus_ueber_global"], p["minimal"], p["gross"]), (2, 1, 0, 0, 0))

    def test_projizierte_lage_wie_wgs84_und_ohne_lage(self):
        lage = a.lage_wgs84({"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832})
        self.assertAlmostEqual(lage[0], 50.76, places=1)
        self.assertAlmostEqual(lage[1], 8.76, places=1)
        zeiten = [dt.datetime(2026, 6, 27, 11), dt.datetime(2026, 6, 27, 1)]
        g, d = [600.0, 0.0], [640.0, 3.0]
        mit = a.strahlung_pruefen(zeiten, g, d, lage)
        self.assertEqual(mit, a.strahlung_pruefen(zeiten, g, d, a.lage_wgs84({"breite": lage[0], "laenge": lage[1]})))
        self.assertEqual((mit["einstufung"], mit["minimal"], mit["gross"]), ("bsrn_stundenwerte", 1, 1))
        ohne = a.strahlung_pruefen(zeiten, g, d, a.lage_wgs84(None))
        self.assertEqual((ohne["einstufung"], ohne["diffus_ueber_global"], ohne["max_differenz_w_m2"], ohne["minimal"]),
                         ("ohne_lage", 2, 40.0, None))
        self.assertNotIn("kurze Mittel", a.strahlung_text(mit))
        self.assertIn("nennt keine Mittelungszeit; hier auf Stundenwerte angewendet", a.strahlung_text(mit))


class Einstufung(unittest.TestCase):
    """Je ein Fall knapp unter und über 1,05, 1,10 und 5 W/m²; Zenitwinkel um 75° und 93°."""

    def test_grenzen(self):
        e = a.diffus_einstufen
        self.assertEqual(e(400.0, 400.0 * 1.049, 60.0), "minimal")
        self.assertEqual(e(400.0, 400.0 * 1.051, 60.0), "gross")
        self.assertEqual(e(400.0, 400.0 * 1.099, 80.0), "minimal")
        self.assertEqual(e(400.0, 400.0 * 1.101, 80.0), "gross")
        self.assertEqual(e(40.0, 44.9, 60.0), "minimal")              # global ≤ 50: eigene Annahme 5 W/m²
        self.assertEqual(e(40.0, 45.1, 60.0), "gross")
        self.assertEqual(e(50.0, 55.0, 30.0), "minimal")              # genau 50 W/m²: kein BSRN-Test
        self.assertEqual(e(100.0, 107.0, 94.0), "gross")              # Zenit ≥ 93°: Differenz 7 > 5
        self.assertEqual(e(100.0, 104.0, 94.0), "minimal")

    def test_zenitwinkel_um_75_und_93(self):
        e = a.diffus_einstufen
        self.assertEqual(e(400.0, 400.0 * 1.07, 74.9), "gross")       # unter 75°: Grenze 1,05
        self.assertEqual(e(400.0, 400.0 * 1.07, 75.0), "minimal")     # ab 75°: Grenze 1,10
        self.assertEqual(e(400.0, 400.0 * 1.07, 75.1), "minimal")
        self.assertEqual(e(100.0, 108.0, 92.9), "minimal")            # unter 93°: Verhältnis 1,08 < 1,10
        self.assertEqual(e(100.0, 108.0, 93.0), "gross")              # ab 93°: Differenz 8 > 5
        self.assertEqual(e(100.0, 108.0, 93.1), "gross")

    def test_konstanten(self):
        self.assertEqual((a.STRAHLUNG_MIN_W_M2, a.DIFFUS_GLOBAL_MIN_W_M2, a.DIFFUS_ZENIT_HOCH_GRAD,
                          a.DIFFUS_ZENIT_NACHT_GRAD, a.DIFFUS_VERHAELTNIS_HOCH, a.DIFFUS_VERHAELTNIS_TIEF,
                          a.DIFFUS_DIFFERENZ_EIGEN_W_M2), (-4.0, 50.0, 75.0, 93.0, 1.05, 1.10, 5.0))

    def test_pruefen_mit_lage_zenit_aus_sonnenformel(self):
        lage = (50.81, 8.77)
        t0 = dt.datetime(2026, 6, 27, 0)
        zeiten = [t0 + dt.timedelta(hours=h) for h in range(24)]
        z11 = math.degrees(math.acos(a._cos_zenit_palm(*lage, zeiten[11])))
        self.assertLess(z11, 75.0)
        g, d = [0.0] * 24, [0.0] * 24
        g[11], d[11] = 600.0, 640.0                  # 1,067 bei Zenit < 75°: groß
        g[12], d[12] = 600.0, 620.0                  # 1,033: minimal
        g[1], d[1] = -2.0, 1.0                       # Nacht, Differenz 3: minimal; ein negativer Wert
        p = a.strahlung_pruefen(zeiten, g, d, lage)
        self.assertEqual((p["negativ"], p["begrenzt"], p["diffus_ueber_global"], p["minimal"], p["gross"]),
                         (1, 3, 3, 2, 1))
        self.assertEqual((p["gross_max_differenz_w_m2"], p["gross_zeiten_utc"], p["gross_weitere"]),
                         (40.0, ["2026-06-27T11:00:00"], 0))
        ohne = a.strahlung_pruefen(zeiten, g, d, None)
        self.assertEqual((ohne["einstufung"], ohne["diffus_ueber_global"], ohne["max_differenz_w_m2"], ohne["gross"]),
                         ("ohne_lage", 3, 40.0, None))
        self.assertIn("ohne Lage nicht möglich", a.strahlung_text(ohne))

    def test_hoechstens_zehn_zeitpunkte(self):
        zeiten = [dt.datetime(2026, 1, 1, 0) + dt.timedelta(hours=h) for h in range(14)]
        p = a.strahlung_pruefen(zeiten, [0.0] * 14, [20.0] * 14, (50.8, 8.77))
        self.assertEqual((p["gross"], len(p["gross_zeiten_utc"]), p["gross_weitere"]), (14, 10, 4))
        self.assertIn("und 4 weitere", a.strahlung_text(p))
        self.assertIn("eigene Annahme", a.strahlung_text(p))


if __name__ == "__main__":
    unittest.main()
