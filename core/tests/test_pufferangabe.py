"""Puffer und Generatorkorrektur eines gebauten Laufs (Teil 3 B, creu 25.12.2026): Karte, Stufe, schmalste Seite
aus fall.json; Risiko wie in der Vorschau; Hinweis zur Generatorkorrektur nur bei LES ohne sie."""
import unittest

from klimacheck_core import pufferangabe as pa


def fall(**k):
    d = {"modus": "les", "pufferart": "gleichmaessig", "puffer_faktor": 1, "dx_m": 1.0, "h_max_m": 25.0,
         "puffer": {"zellen": {"west": 25, "sued": 25, "ost": 24, "nord": 25}},
         "windregel": {"puffer_seiten": {s: {"breite_m": 25.0} for s in ("west", "sued", "ost", "nord")}},
         "palm_quelltext": [{"grund": "stg_a33_sqrt_vectorized"}, {"grund": "stg_seed_separable_filter"}]}
    d.update(k)
    return d


class Pufferangabe(unittest.TestCase):
    def test_karte_stufe_schmalste_seite_und_risiko(self):
        # Liebig v0_2_0_3: N = 1, Ost 24 Zellen = 0,96 h_max, FFT-Verkleinerung innerhalb der Toleranz: kein Risiko
        a = pa.angabe(fall())
        self.assertEqual(a, {"karte": "verkleinert", "stufe": 1,
                             "schmalste_seite": {"seite": "ost", "m": 24.0, "haushoehen": 0.96}, "risiko": False})
        klein = fall(puffer_faktor=0.5, puffer={"zellen": {"west": 11, "sued": 12, "ost": 10, "nord": 12}},
                     windregel={"puffer_seiten": {s: {"breite_m": 12.5} for s in ("west", "sued", "ost", "nord")}})
        self.assertTrue(pa.angabe(klein)["risiko"])
        wind = fall(pufferart="wind", puffer_faktor=2.0, windregel={},
                    puffer={"zellen": {"west": 27, "sued": 101, "ost": 27, "nord": 50}})
        self.assertEqual((pa.angabe(wind)["karte"], pa.angabe(wind)["schmalste_seite"]["seite"]), ("literatur", "west"))
        alt = fall(windregel=None, puffer_faktor=2.0)
        del alt["pufferart"]
        self.assertEqual(pa.angabe(alt)["karte"], "vorher")

    def test_ohne_les_oder_ohne_angabe(self):
        self.assertIsNone(pa.angabe(fall(modus="oberflaeche")))
        self.assertIsNone(pa.angabe(fall(puffer={})))
        self.assertIsNone(pa.angabe(fall(dx_m=None)))
        self.assertIsNone(pa.angabe({}))
        self.assertIsNone(pa.angabe(fall(h_max_m=None))["schmalste_seite"]["haushoehen"])

    def test_verschieden(self):
        a = pa.angabe(fall())
        self.assertFalse(pa.verschieden(a, pa.angabe(fall())))
        self.assertTrue(pa.verschieden(a, pa.angabe(fall(puffer_faktor=2))))
        self.assertTrue(pa.verschieden(a, pa.angabe(fall(puffer={"zellen": {"west": 25, "sued": 25, "ost": 25, "nord": 25}}))))
        self.assertFalse(pa.verschieden(a, None))

    def test_generatorkorrektur(self):
        self.assertFalse(pa.generator_korrektur_fehlt(fall()))
        self.assertTrue(pa.generator_korrektur_fehlt(fall(palm_quelltext=[{"grund": "stg_a33_sqrt_vectorized"}])))
        self.assertTrue(pa.generator_korrektur_fehlt(fall(palm_quelltext=None)))
        self.assertFalse(pa.generator_korrektur_fehlt(fall(modus="rans", palm_quelltext=[])))
        from klimacheck_core import palm_quelltext
        self.assertEqual(pa.GRUND_GENERATOR, palm_quelltext.GRUND_SEED)


if __name__ == "__main__":
    unittest.main()


class Rand(unittest.TestCase):
    """Schmaler Rand der Oberflächenrechnung aus fall.json (Teil 4a-B, creu 25.12.2026)."""

    def test_rand_und_windpuffer(self):
        seiten = {"west": 10.0, "sued": 11.0, "ost": 10.0, "nord": 12.0}
        neu = {"modus": "oberflaeche", "rand_oberflaeche": {"rasen_m": seiten, "umgebung_m": dict.fromkeys(seiten, 0.0)}}
        self.assertEqual(pa.rand(neu)["rasen_m"], seiten)
        self.assertFalse(pa.oberflaeche_mit_windpuffer(neu))
        alt = {"modus": "oberflaeche", "puffer_faktor": 2.0}
        self.assertIsNone(pa.rand(alt))
        self.assertTrue(pa.oberflaeche_mit_windpuffer(alt))
        self.assertFalse(pa.oberflaeche_mit_windpuffer({"modus": "les"}))
        self.assertIsNone(pa.rand({**neu, "modus": "les"}))
        self.assertIsNone(pa.angabe(neu))                 # Pufferkarte nur bei LES
