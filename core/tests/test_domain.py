"""Tests für vertikales Gitter und Puffer (nur numpy)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.domain import (_seiten, _zu_palm, _zu_palmmeteo, ausschneiden,  # noqa: E402
                                    fft_guenstig, h_max, mit_puffer, puffer_zellen,
                                    vertikales_gitter)
from klimacheck_core.standort import Baum, Standort  # noqa: E402


def hof(baeume=None):
    ny, nx = 6, 8
    geb = np.zeros((ny, nx)); geb[0:2, 0:3] = 12.0
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb,
                    np.full((ny, nx), 4), np.ones((ny, nx), int), baeume or [])


class Gitter(unittest.TestCase):
    def test_hmax_ueber_szenarien(self):
        a = hof(); b = hof([Baum(1003.5, 2002.5, 18.0, 4.0, 3.0, "mittel")])
        self.assertEqual(h_max([a, b]), 18.0)

    def test_regel_und_gleichheit(self):
        g = vertikales_gitter(20.0)
        self.assertEqual(g["dz_stretch_level"], 25.0)
        self.assertGreaterEqual(g["oberrand"], 150.0)
        zu = g["zu"]
        self.assertTrue(np.allclose(np.diff(zu[zu <= 25.0]), 1.0))        # fein bis 25 m
        self.assertLessEqual(np.max(np.diff(zu)), 4.0 + 1e-9)
        self.assertTrue(np.allclose(zu, _zu_palmmeteo(1.0, g["nz"], 25.0, 1.08, 4.0)))

    def test_relief(self):
        # Steinmühle 13.11.2026: Bäume bis 22,51 m auf Gelände mit 5 m Unterschied; PALM-meteo verlangt
        # Streckungsbeginn über Gelände + Oberkante + 3 Ebenen (dort 27 + 3 = 30 m), vorher 28 m
        g = vertikales_gitter(22.51, relief=5.0)
        self.assertGreaterEqual(g["dz_stretch_level"], 30.0)
        self.assertEqual(g["dz_stretch_level"], 33.0)
        self.assertGreaterEqual(g["oberrand"], 7.5 * 22.51 + 5.0)
        self.assertEqual(vertikales_gitter(22.51)["dz_stretch_level"], 28.0)          # ohne Gelände wie bisher

    def test_streckungsbeginn_mindestens_20_meter(self):
        for dz, erwartet in ((1.0, 20.0), (2.0, 20.0), (3.0, 21.0)):
            with self.subTest(dz=dz):
                g = vertikales_gitter(12.0, dz=dz)
                self.assertEqual(g["dz_stretch_level"], erwartet)
                fein = g["zu"][g["zu"] < erwartet]
                np.testing.assert_allclose(np.diff(fein), dz)

    def test_ungerader_level_waere_falsch(self):
        # Bei Level auf einer zu-Ebene (25,5) beginnen PALM und PALM-meteo eine Ebene versetzt
        a = _zu_palm(1.0, 60, 25.5, 1.08, 4.0); b = _zu_palmmeteo(1.0, 60, 25.5, 1.08, 4.0)
        self.assertGreater(np.max(np.abs(a - b)), 0.05)

    def test_faktor_grenze(self):
        with self.assertRaises(ValueError):
            vertikales_gitter(20.0, faktor=1.2)


class Puffer(unittest.TestCase):
    def test_rollen(self):
        self.assertEqual(_seiten(90.0), {"nord": "seite", "ost": "luv", "sued": "seite", "west": "lee"})
        r = _seiten(45.0)
        self.assertEqual((r["nord"], r["ost"], r["sued"], r["west"]), ("luv", "luv", "lee", "lee"))

    def test_pad_und_koordinaten(self):
        s = hof([Baum(1003.5, 2002.5, 10.0, 3.0, 2.0, "licht")])
        n, kern, info = mit_puffer(s, 90.0, luv=5, lee=10, seite=2, boden_code=3)
        self.assertEqual(n.form, (6 + 4, 8 + 15))
        self.assertEqual(kern.sum(), 48)
        self.assertEqual(n.x0, 1000.0 - 10.0)                             # West = Lee
        self.assertEqual(n.y0, 2000.0 - 2.0)
        self.assertTrue(np.all(n.boden_code[~kern] == 3))
        self.assertTrue(np.all(n.gebaeude_hoehe[~kern] == 0))
        self.assertEqual(n.baeume[0].x, 1003.5)                            # absolut, unverändert
        self.assertEqual(n.gebaeude_hoehe[2, 10], 12.0)                    # Gebäude an alter Stelle

    def test_vielfaches_rest_auf_lee(self):
        n, rolle = puffer_zellen((6, 8), 1.0, 90.0, luv=5, lee=10, seite=2, vielfaches=8)
        self.assertEqual((8 + n["west"] + n["ost"]) % 8, 0)
        self.assertEqual((6 + n["nord"] + n["sued"]) % 8, 0)
        self.assertEqual(n["ost"], 5)                                      # Luv unverändert
        self.assertEqual(n["west"], 11)                                    # Rest auf Lee
        self.assertEqual((n["nord"], n["sued"]), (5, 5))                   # 2 + Rest 6 geteilt
        s, kern, _ = mit_puffer(hof(), 90.0, luv=5, lee=10, seite=2, boden_code=3, vielfaches=8)
        self.assertEqual(s.form, (16, 24))

    def test_fft(self):
        self.assertTrue(fft_guenstig(120)); self.assertFalse(fft_guenstig(119))

    def test_ausschneiden(self):
        s = hof([Baum(1003.5, 2002.5, 10.0, 3.0, 2.0, "licht"), Baum(1100.0, 2100.0, 9.0, 2.0, 2.0, "licht")])
        a = ausschneiden(s, 1, 4, 2, 6)                                     # Zeile 0 = Norden
        self.assertEqual(a.form, (3, 4))
        self.assertEqual(a.x0, 1002.0)
        self.assertEqual(a.y0, 2002.0)                                      # 6 Zeilen, Süden bei Zeile 4
        self.assertEqual(a.gebaeude_hoehe[0, 0], 12.0)
        self.assertEqual(len(a.baeume), 1)
        with self.assertRaises(ValueError):
            ausschneiden(s, 0, 7, 0, 8)


if __name__ == "__main__":
    unittest.main()


class SchmalerRand(unittest.TestCase):
    """Schmaler Rand der Oberflächenrechnung (creu 25.12.2026, Teil 4a-B): Rasen = max(2 m, 10 m − Umgebung) je
    Seite, volle Zellen, mindestens 2; Zusatzzellen für Zerlegung und gerade Punktzahl in den Rasen."""

    def test_konstanten(self):
        from klimacheck_core import domain
        self.assertEqual((domain.RAND_ABSTAND_M, domain.RAND_RASEN_MIN_M, domain.RAND_RASEN_MIN_ZELLEN), (10.0, 2.0, 2))

    def test_schulhof_ganz_ausgewertet_zehn_meter(self):
        from klimacheck_core.domain import rand_oberflaeche
        r = rand_oberflaeche((100, 100), 1.0)
        self.assertEqual(r["zellen"], {"west": 10, "sued": 10, "ost": 10, "nord": 10})
        self.assertEqual(r["rasen_m"], {"west": 10.0, "sued": 10.0, "ost": 10.0, "nord": 10.0})

    def test_dreissig_meter_umgebung_zwei_meter(self):
        from klimacheck_core.domain import rand_oberflaeche
        r = rand_oberflaeche((160, 160), 1.0, {"west": 30, "sued": 30, "ost": 30, "nord": 30})
        self.assertEqual(r["zellen"], {"west": 2, "sued": 2, "ost": 2, "nord": 2})
        self.assertEqual(r["umgebung_m"]["west"], 30.0)

    def test_teilweise_umgebung_je_seite(self):
        from klimacheck_core.domain import rand_oberflaeche
        r = rand_oberflaeche((100, 100), 1.0, {"west": 4, "sued": 0, "ost": 9, "nord": 12})
        self.assertEqual(r["regel_zellen"], {"west": 6, "sued": 10, "ost": 2, "nord": 2})

    def test_andere_zellweiten_aufrunden_mindestens_zwei_zellen(self):
        from klimacheck_core.domain import rand_oberflaeche
        self.assertEqual(rand_oberflaeche((50, 50), 0.5)["regel_zellen"]["west"], 20)
        self.assertEqual(rand_oberflaeche((50, 50), 3.0)["regel_zellen"]["west"], 4)    # 10/3 → 4 Zellen = 12 m
        self.assertEqual(rand_oberflaeche((50, 50), 3.0, {"west": 3})["regel_zellen"]["west"], 2)   # 2 m → 1 Zelle → 2
        self.assertEqual(rand_oberflaeche((50, 50), 2.0, {"west": 4})["regel_zellen"]["west"], 2)   # 2 m = 1 Zelle → 2

    def test_zusatzzellen_gehen_in_den_rasen(self):
        from klimacheck_core.domain import rand_oberflaeche
        r = rand_oberflaeche((329, 162), 1.0, None, 8)       # Liebig: 162 × 329 Zellen
        n = r["zellen"]
        self.assertEqual(((162 + n["west"] + n["ost"]) % 8, (329 + n["sued"] + n["nord"]) % 8), (0, 0))
        self.assertEqual(n, {"west": 11, "ost": 11, "sued": 11, "nord": 12})    # ungerader Rest nach Nord
        self.assertTrue(all(n[s] >= r["regel_zellen"][s] for s in n))
        u = rand_oberflaeche((33, 33), 1.0, None, 1)          # gerade Punktzahl auch ohne Zerlegung
        self.assertEqual((33 + u["zellen"]["west"] + u["zellen"]["ost"]) % 2, 0)
