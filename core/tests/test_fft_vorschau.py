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
class UngueltigeVariante(unittest.TestCase):
    def test_ungueltige_variante_einzeln_mit_grund(self):
        """Prüfbericht C2 (creu 25.12.2026): Kern 101 × 103 ohne Puffer: „kleiner“ müsste den Puffer unter null
        verkleinern; diese Variante steht mit Grund da, „größer“ und „keine“ werden angezeigt, nichts bricht ab."""
        v = fft_vorschau.vorschau((101, 103), 1.0, {s: 0.0 for s in SEITEN}, 10.0, 48)
        k = v["varianten"]["kleiner"]
        self.assertEqual((k["ungueltig"], k["grund"], k["anpassung"]), (True, "puffer_unter_null", "kleiner"))
        self.assertIn("unter 0 Zellen", k["text"])
        self.assertEqual(v["varianten"]["groesser"]["punkte"]["x"], 105)
        self.assertEqual(v["varianten"]["keine"]["punkte"]["x"], 103)
        self.assertIs(v["gewaehlt"], k)                                   # Wahl „kleiner“: mit Grund
        self.assertEqual(v["groessen_unten"], {"x": [], "y": []})
        self.assertEqual(v["unten"], {"x": [], "y": []})
        g = fft_vorschau.vorschau((101, 103), 1.0, {s: 0.0 for s in SEITEN}, 10.0, 48, anpassung="groesser")
        self.assertFalse(g["gewaehlt"].get("ungueltig"))


class UmgebungUndSzene(unittest.TestCase):
    def test_umgebung_je_seite_aus_dem_paketkopf(self):
        """Prüfbericht C10: Umgebung je Seite in m aus dynamik_ausdehnung (Zeile 0 Nord) und Paketgröße."""
        kopf = {"zelle_m": 0.5, "zeilen": 100, "spalten": 120, "dynamik_ausdehnung": [10, 80, 20, 110]}
        self.assertEqual(fft_vorschau.umgebung_m(kopf), {"west": 10.0, "sued": 10.0, "ost": 5.0, "nord": 5.0})
        self.assertEqual(set(fft_vorschau.umgebung_m({"zelle_m": 1, "zeilen": 5, "spalten": 5}).values()), {0.0})


class Risiko(unittest.TestCase):
    """Pufferkarten (creu 25.12.2026): Risiko, wenn die schmalste Seite der gerechneten Modelldomain unter 1 h_max liegt;
    FFT-Verkleinerungen bis 0,1 h_max unter einen gewünschten Puffer ab 1 h_max zählen nicht. Dauer als Spanne aus dem
    Zeitschritt 0,22 bis 0,28 s, nur bei 1 m Gitter."""

    def test_risiko_und_schmalste_seite(self):
        form, hm = (329, 162), 25.0
        for n, risiko in ((0.25, True), (0.5, True), (0.75, True), (1.0, False), (2.0, False)):
            v = fft_vorschau.vorschau(form, 1.0, fft_vorschau.breiten_gleichmaessig(n, hm), hm, 88)
            k = v["varianten"]["kleiner"]
            self.assertEqual(k["risiko"], risiko, n)
            self.assertEqual(k["schmalste_seite"]["zellen"], min(k["seiten"][s]["zellen"] for s in SEITEN))
            self.assertIs(v["gewaehlt"], k)
        seiten = {s: {"zellen": 23} for s in SEITEN}                  # 0,92 h_max statt gewünscht 1,0
        self.assertFalse(fft_vorschau.risiko(seiten, {s: 25 for s in SEITEN}, 1.0, 25.0))
        seiten = {s: {"zellen": 22} for s in SEITEN}                  # 0,88 h_max: mehr als 0,1 darunter
        self.assertTrue(fft_vorschau.risiko(seiten, {s: 25 for s in SEITEN}, 1.0, 25.0))

    def test_gewaehlt_mit_schritten_nach_unten(self):
        form, hm = (329, 162), 25.0
        v = fft_vorschau.vorschau(form, 1.0, fft_vorschau.breiten_gleichmaessig(2.0, hm), hm, 88,
                                  anpassung="kleiner", fft_unten={"x": 1})
        self.assertEqual(v["gewaehlt"]["punkte"]["x"], v["unten"]["x"][0]["punkte"])
        self.assertEqual(v["gewaehlt"]["punkte"]["y"], v["varianten"]["kleiner"]["punkte"]["y"])
        self.assertIs(fft_vorschau.vorschau(form, 1.0, fft_vorschau.breiten_gleichmaessig(2.0, hm), hm, 88,
                                            anpassung="groesser", fft_unten={"x": 1})["gewaehlt"]["anpassung"], "groesser")

    def test_dauer_spanne(self):
        s = {"s_je_zeitschritt": 1.5}
        d = fft_vorschau.dauer_spanne(s, 79200.0, 1.0)
        self.assertEqual((d["von_s"], d["bis_s"]), (round(1.5 * 79200 / 0.28), round(1.5 * 79200 / 0.22)))
        self.assertTrue(d["schaetzung"])
        self.assertIsNone(fft_vorschau.dauer_spanne(s, 79200.0, 2.0))
        self.assertIsNone(fft_vorschau.dauer_spanne(s, 79200.0, 1.0, dz=2.0))
        self.assertIsNone(fft_vorschau.dauer_spanne(None, 79200.0, 1.0))


class Schaetzung(unittest.TestCase):
    def test_eichlaeufe_innerhalb_von_zehn_prozent(self):
        e = json.loads(rechenzeit.EICHUNG.read_text())
        for l in e["laeufe"]:
            s = rechenzeit.schaetzen(l["px"], l["py"], l["nz"])
            self.assertTrue(s["schaetzung"])
            self.assertLess(abs(s["s_je_zeitschritt"] - l["s_je_zeitschritt"]) / l["s_je_zeitschritt"], 0.10, l["fall"])

    def test_kerne_je_variante(self):
        """Gittervorschau: Gebiet nx x ny und Kernzahl nach laufzeit.kerne_fuer_gebiet (creu 28.12.2026)."""
        from klimacheck_core.laufzeit import kerne_fuer_gebiet
        v = fft_vorschau.vorschau((329, 162), 1.0, fft_vorschau.breiten_gleichmaessig(2.0, 25.0), 25.0, 88)
        self.assertNotIn("kerne", fft_vorschau.kerne_eintragen(v, None)["gewaehlt"])
        g = fft_vorschau.kerne_eintragen(v, 16)["gewaehlt"]
        self.assertEqual((g["kerne"]["nx"], g["kerne"]["ny"], g["kerne"]["n"]), (261, 421, 16))
        self.assertEqual(g["kerne"], {"nx": g["punkte"]["x"], "ny": g["punkte"]["y"],
                                      "n": kerne_fuer_gebiet(g["punkte"]["x"], g["punkte"]["y"], 16)})

    def test_ungünstige_laenge_kostet_mehr(self):
        """264 × 456 (alte Regel, FFT-Länge x 263 Primzahl) gegen 261 × 421: mehr FFT-Zeit je Schritt."""
        alt, neu = rechenzeit.schaetzen(264, 456, 88), rechenzeit.schaetzen(261, 421, 88)
        self.assertGreater(alt["fft_s"], 3 * neu["fft_s"])
        self.assertIsNone(rechenzeit.schaetzen(5000, 10, 88))       # außerhalb der Messung
