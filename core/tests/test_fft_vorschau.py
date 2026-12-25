"""Vorschau der FFT-Anpassung und Zeitschätzung (klimacheck_core.fft_vorschau, rechenzeit; creu 25.12.2026)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import fft_vorschau, rechenzeit  # noqa: E402
from klimacheck_core.domain import SEITEN, fft_guenstig, fft_zellen  # noqa: E402


class Vorschau(unittest.TestCase):
    def test_drei_varianten_wie_fallbau(self):
        """Liebig-Kern 329 × 162, h_max 25, gleichmäßig N = 2: Sollwerte des Nachtrags (kleiner 261 × 421), Puffer je
        Seite in m und h_max, FFT-Länge Punkte − 1 mit Faktoren, Zellen, Schätzung."""
        form, hm = (329, 162), 25.0
        v = fft_vorschau.vorschau(form, 1.0, fft_vorschau.breiten_gleichmaessig(2.0, hm), hm, 88)
        k, g, n = (v["varianten"][a] for a in ("kleiner", "groesser", "keine"))
        self.assertEqual((k["punkte"]["x"], k["punkte"]["y"]), (261, 421))
        self.assertEqual((g["punkte"]["x"], g["punkte"]["y"]), (265, 430))
        self.assertEqual((n["punkte"]["x"], n["punkte"]["y"]), (262, 429))
        for var in (k, g):
            for achse in ("x", "y"):
                f = var["fft"][achse]
                self.assertTrue(f["guenstig"] and fft_guenstig(f["laenge"]))
                self.assertEqual(f["laenge"], var["punkte"][achse] - 1)
                prod = 1
                for p in f["faktoren"]:
                    prod *= p
                self.assertEqual(prod, f["laenge"])
        self.assertEqual(k["zellen"], 261 * 421 * 88)
        self.assertEqual(sum(k["seiten"][s]["zellen"] for s in ("west", "ost")) + form[1], 261)
        self.assertAlmostEqual(k["seiten"]["west"]["haushoehen"], k["seiten"]["west"]["m"] / hm, places=2)
        self.assertEqual(v["gewuenscht_zellen"], {s: 50 for s in SEITEN})
        self.assertEqual(k["warnung_unter_haushoehe"], [])

    def test_drei_groessen_nach_unten_und_warnung(self):
        form, hm = (329, 162), 25.0
        v = fft_vorschau.vorschau(form, 1.0, fft_vorschau.breiten_gleichmaessig(0.5, hm), hm, 88)
        for achse in ("x", "y"):
            unten = v["unten"][achse]
            self.assertLessEqual(len(unten), 3)
            punkte = [v["varianten"]["kleiner"]["punkte"][achse]] + [u["punkte"] for u in unten]
            self.assertEqual(punkte, sorted(punkte, reverse=True))
            self.assertEqual(len(set(punkte)), len(punkte))
            for u in unten:
                self.assertTrue(u["fft"]["guenstig"])
                z, _ = fft_zellen(form, v["gewuenscht_zellen"], "kleiner", {achse: u["schritt"]})
                self.assertTrue(all(x >= 0 for x in z.values()))
        self.assertEqual(sorted(v["varianten"]["kleiner"]["warnung_unter_haushoehe"]), sorted(SEITEN))

    def test_kern_form_aus_paket(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            (p / "paket.json").write_text(json.dumps({"zelle_m": 1.0, "zeilen": 400, "spalten": 300, "drehung_grad": 10,
                                                      "dynamik_ausdehnung": [20, 349, 50, 212]}))
            self.assertEqual(fft_vorschau.kern_form(p)["form"], (329, 162))
            self.assertEqual(fft_vorschau.kern_form(p, kontext_m=10)["form"], (349, 182))
            k = fft_vorschau.kern_form(p, verfeinerung=2)
            self.assertEqual((k["form"], k["zelle"], k["drehung_grad"]), ((658, 324), 0.5, 10.0))
            self.assertEqual(fft_vorschau.relief(p), 0.0)


@unittest.skipUnless(rechenzeit.ZEITEN.is_file() and rechenzeit.EICHUNG.is_file(), "FFT-Zeiten oder Eichung fehlen")
class Schaetzung(unittest.TestCase):
    def test_eichlaeufe_innerhalb_von_zehn_prozent(self):
        e = json.loads(rechenzeit.EICHUNG.read_text())
        for l in e["laeufe"]:
            s = rechenzeit.schaetzen(l["px"], l["py"], l["nz"])
            self.assertTrue(s["schaetzung"])
            self.assertLess(abs(s["s_je_zeitschritt"] - l["s_je_zeitschritt"]) / l["s_je_zeitschritt"], 0.10, l["fall"])

    def test_ungünstige_laenge_kostet_mehr(self):
        """264 × 456 (alte Regel, FFT-Länge x 263 Primzahl) gegen 261 × 421: mehr FFT-Zeit je Schritt."""
        alt, neu = rechenzeit.schaetzen(264, 456, 88), rechenzeit.schaetzen(261, 421, 88)
        self.assertGreater(alt["fft_s"], 3 * neu["fft_s"])
        self.assertIsNone(rechenzeit.schaetzen(5000, 10, 88))       # außerhalb der Messung
