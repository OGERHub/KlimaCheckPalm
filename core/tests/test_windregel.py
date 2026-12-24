"""Block B1 23.12.2026: Richtung je Stunde (DECISIONS W2) und Puffer je Seite (W3) auf Funktionsebene.

Falltabelle des Auftrags B1 (Antwort creu 23.12.2026): Zeilen 3, 6, 16 (vorbereiten), 19 und 22 (Lesen).
"""
import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import fallrezept  # noqa: E402
from klimacheck_core.antrieb import richtung_fall_anwenden, richtung_modellrahmen  # noqa: E402
from klimacheck_core.domain import (FFT_ZUSCHLAG_MAX, SEITEN, _seiten, fft_guenstig, fft_punkte,  # noqa: E402
                                    puffer_stetig, puffer_zellen, puffer_zellen_stetig)
from klimacheck_core.meldungen import Meldung  # noqa: E402


def _stunden(paare):
    return [{"utc": f"2026-06-27T{i:02d}:00:00", "wind": w, "wind_gemessen": w, "richtung_gemessen": r}
            for i, (w, r) in enumerate(paare)]


class RichtungJeStunde(unittest.TestCase):
    """Zeile 3 (F-c): Wind 0 → None, Lücken linear über den kürzeren Bogen, Rand mit dem nächsten Wert, Vermerk."""

    def test_luecken_innen_rand_und_ueber_null_grad(self):
        prot = {"richtung": 180.0, "richtung_herkunft": "Vektormittel", "stunden": _stunden([
            (2.0, None),        # 0 Rand vorne: nächster vorhandener Wert (350)
            (2.0, 350.0),       # 1
            (2.0, None),        # 2 Lücke 350 → 10 über 0°: 356,67
            (0.0, None),        # 3 Wind 0: keine Richtung, zählt nicht als Stützstelle
            (2.0, None),        # 4 Lücke: 3,33
            (2.0, 10.0),        # 5
            (3.0, 90.0),        # 6
            (2.0, None),        # 7 Lücke 90 → 270 genau 180°: im Uhrzeigersinn, 180
            (2.0, 270.0),       # 8
            (0.0, 200.0),       # 9 Wind 0 mit Richtung: None und keine Stützstelle
            (2.0, None),        # 10 Rand hinten: nächster vorhandener Wert (270)
        ])}
        vorher = json.dumps(prot, sort_keys=True)
        kopie, var = richtung_fall_anwenden(prot)
        self.assertTrue(var)
        self.assertEqual(json.dumps(prot, sort_keys=True), vorher)               # Eingabe unverändert
        r = [h["richtung_fall"] for h in kopie["stunden"]]
        erwartet = [350.0, 350.0, 350.0 + 20.0 / 4, None, 350.0 + 3 * 20.0 / 4 - 360.0, 10.0, 90.0, 180.0, 270.0,
                    None, 270.0]
        for i, (a, b) in enumerate(zip(r, erwartet)):
            with self.subTest(stunde=i):
                if b is None:
                    self.assertIsNone(a)
                else:
                    self.assertAlmostEqual(a, b, places=5)
        self.assertEqual([h["richtung_gemessen"] for h in kopie["stunden"]],
                         [h["richtung_gemessen"] for h in prot["stunden"]])        # übrige Felder bleiben
        v = kopie["richtung_fall_vermerk"]
        self.assertEqual((v["regel"], v["interpoliert"], v["laengste_luecke_h"]), ("var", 5, 1))
        self.assertEqual(v["uhrzeiten_utc"], [prot["stunden"][i]["utc"] for i in (0, 2, 4, 7, 10)])

    def test_laengste_luecke_und_350_nach_10(self):
        prot = {"richtung": 0.0, "stunden": _stunden([(1.0, 350.0), (1.0, None), (1.0, None), (1.0, None),
                                                     (1.0, 10.0)])}
        kopie, _ = richtung_fall_anwenden(prot)
        self.assertEqual([round(h["richtung_fall"], 6) for h in kopie["stunden"]], [350.0, 355.0, 0.0, 5.0, 10.0])
        self.assertEqual(kopie["richtung_fall_vermerk"]["laengste_luecke_h"], 3)

    def test_feste_richtung_ohne_richtung_oder_mit_vorgabe(self):
        """Zeilen 4 und 5: keine Stunde mit Richtung und Wind > 0 bzw. --richtung: kein richtung_fall, Vermerk."""
        ohne = {"richtung": 180.0, "stunden": _stunden([(2.0, None), (0.0, 90.0), (1.0, None)])}
        kopie, var = richtung_fall_anwenden(ohne)
        self.assertFalse(var)
        self.assertNotIn("richtung_fall", kopie["stunden"][0])
        self.assertEqual(kopie["richtung_fall_vermerk"], {"regel": "fix", "grund": "reihe_ohne_richtung", "richtung": 180.0})
        vorgabe = {"richtung": 210.0, "richtung_herkunft": "--richtung", "stunden": _stunden([(2.0, 90.0)])}
        kopie, var = richtung_fall_anwenden(vorgabe)
        self.assertFalse(var)
        self.assertEqual(kopie["richtung_fall_vermerk"]["grund"], "richtung_vorgegeben")
        self.assertFalse(fallrezept.richtung_je_stunde(kopie))

    def test_modellrahmen(self):
        r = richtung_modellrahmen(np.array([10.0, np.nan, 350.0]), 30.0)
        self.assertEqual((r[0], r[2]), (340.0, 320.0))
        self.assertTrue(np.isnan(r[1]))


class PufferJeSeite(unittest.TestCase):
    """Zeile 6 (F-d) und Gleichheit mit der Stufenregel an Haupt- und Zwischenrichtungen."""

    def test_210_grad_f_2(self):
        b = puffer_stetig([(2.0, 210.0)], 2.0, 1.0)["breite_m"]
        self.assertEqual([round(b[s], 2) for s in ("west", "sued", "ost", "nord")], [1.15, 2.0, 2.31, 4.0])

    def test_haupt_und_zwischenrichtungen_wie_stufig(self):
        """An Haupt- und Zwischenrichtungen gleich der Stufenregel, solange die FFT-Länge der Achse günstig ist oder
        keine günstige mit höchstens 6 % mehr Punkten erreichbar ist (mit FFT_RUNDUNG immer). Sonst, seit der
        günstigen FFT-Länge beim stetigen Puffer (creu 24.12.2026), nur die Breiten vor der Rundung gleich: die Achse
        hat fft_punkte Punkte, der Zuschlag liegt auf der Seite mit dem größeren A, bei Gleichstand je zur Hälfte.
        Gitter 30 × 40, vielfaches 1: West–Ost 58 → 61 bzw. 94 → 97, Süd–Nord 84 → 85 bzw. 48 → 49."""
        form, zelle, hm, f = (30, 40), 1.0, 9.0, 2.0
        for richtung in (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0):
            for vielfaches, fft in ((1, False), (8, True)):
                with self.subTest(richtung=richtung, vielfaches=vielfaches):
                    alt, _ = puffer_zellen(form, zelle, richtung, f * hm, 2 * f * hm, f / 2 * hm, vielfaches, fft)
                    st = puffer_stetig([(1.5, richtung)], f, hm)
                    neu = puffer_zellen_stetig(form, zelle, st["breite_m"], st["A"], vielfaches, fft)
                    erwartet = dict(alt)
                    for s0, s1, n0 in (("west", "ost", form[1]), ("sued", "nord", form[0])):
                        punkte = n0 + alt[s0] + alt[s1]
                        zuschlag = fft_punkte(punkte, vielfaches) - punkte
                        if st["A"][s0] != st["A"][s1]:
                            erwartet[s0 if st["A"][s0] > st["A"][s1] else s1] += zuschlag
                        else:
                            erwartet[s0] += zuschlag // 2
                            erwartet[s1] += zuschlag - zuschlag // 2
                    self.assertEqual(neu, erwartet)
                    if fft:
                        self.assertEqual(neu, alt)

    def test_guenstige_fft_laenge_beispiele(self):
        """Günstige FFT-Länge beim stetigen Puffer (creu 24.12.2026): erst auf VIELFACHES 8, dann die nächste günstige
        Punktzahl, wenn sie höchstens 6 % größer ist (FFT_ZUSCHLAG_MAX), sonst unverändert."""
        self.assertEqual(FFT_ZUSCHLAG_MAX, 0.06)
        for alt, neu in ((472, 496), (480, 496), (488, 496), (224, 232), (328, 344), (216, 216), (240, 240),
                         (280, 280), (296, 296), (312, 312), (352, 352), (512, 512)):
            with self.subTest(punkte=alt):
                self.assertEqual(fft_punkte(alt, 8), neu)
                self.assertTrue(fft_guenstig(neu - 1) or neu == alt)
        # Grenzfall: knapp unter 6 % genommen (536 → 568, +5,97 %), knapp über 6 % nicht (3864 → 4096 wäre +6,004 %)
        self.assertEqual(fft_punkte(536, 8), 568)
        self.assertEqual(fft_punkte(3864, 8), 3864)
        self.assertEqual(fft_punkte(3864, 8, zuschlag_max=0.061), 4096)
        self.assertEqual(fft_punkte(536, 8, zuschlag_max=0.059), 536)

    def test_guenstige_fft_laenge_rest_auf_der_abstromseite(self):
        """Liebig-Fall: Süd–Nord 480 Punkte (FFT 479, Primzahl) → 496; die 16 Zellen Zuschlag gehen auf die Seite mit dem
        größeren A, bei Gleichstand 8/8; West–Ost 216 (FFT 215 = 5·43) bleibt, weil 232 mehr als 6 % kostet."""
        breite = {"west": 20.0, "ost": 20.0, "sued": 40.0, "nord": 40.0}
        for a, sued, nord in (({"west": 0.5, "ost": 0.5, "sued": 0.9, "nord": 0.1}, 56, 40),
                              ({"west": 0.5, "ost": 0.5, "sued": 0.1, "nord": 0.9}, 40, 56),
                              ({"west": 0.5, "ost": 0.5, "sued": 0.5, "nord": 0.5}, 48, 48)):
            with self.subTest(a=a):
                n = puffer_zellen_stetig((400, 176), 1.0, breite, a, vielfaches=8)
                self.assertEqual((n["sued"], n["nord"], n["west"], n["ost"]), (sued, nord, 20, 20))
                self.assertEqual(400 + n["sued"] + n["nord"], 496)
        # stufiger Puffer unverändert: dieselbe Achse bleibt bei 480
        n, _ = puffer_zellen((400, 176), 1.0, 180.0, 40.0, 40.0, 20.0, 8, False)
        self.assertEqual(400 + n["sued"] + n["nord"], 480)

    def test_mehrere_stunden_und_windstill(self):
        st = puffer_stetig([(1.0, 180.0), (2.0, 270.0), (0.0, None), (0.0, 90.0)], 2.0, 10.0)
        self.assertEqual(st["B"], 2.0)
        self.assertEqual((st["E"]["west"], st["E"]["sued"], st["A"]["nord"], st["A"]["ost"]), (1.0, 0.5, 0.5, 1.0))
        self.assertIsNone(puffer_stetig([(0.0, 180.0), (0.0, None)], 2.0, 10.0))     # B = 0: Rückfall stufig

    def test_rest_zur_seite_mit_groesserem_a(self):
        breite = {"west": 3.0, "ost": 3.0, "sued": 3.0, "nord": 3.0}
        a = {"west": 0.2, "ost": 0.7, "sued": 0.5, "nord": 0.5}
        n = puffer_zellen_stetig((10, 9), 1.0, breite, a, vielfaches=4)
        # form = (Zeilen, Spalten): West–Ost 9 + 6 = 15 → 16, Rest 1 nach Ost (größeres A); Süd–Nord 16 ohne Rest
        self.assertEqual(n, {"west": 3, "ost": 4, "sued": 3, "nord": 3})
        n = puffer_zellen_stetig((11, 9), 1.0, breite, a, vielfaches=4)
        self.assertEqual((n["sued"], n["nord"]), (4, 5))                       # 17 → 20, Gleichstand: 1 Süd, 2 Nord
        self.assertEqual(set(SEITEN), set(_seiten(0.0)))


class Rezeptfelder(unittest.TestCase):
    """Zeilen 16 (vorbereiten), 19 (Kombinationen beim Laden), 22 (alte Rezepte lesen fix/stufig) und mit dem
    Nachtrag 23 bis 25 (Pufferstufe entfällt als Eingabe) sowie die Zuordnung an einer Stelle."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        (self.r / "paket").mkdir()
        (self.r / "paket" / "paket.json").write_text('{"zeitzone": "Europe/Berlin"}')

    def tearDown(self):
        self.tmp.cleanup()

    def _entwurf(self, fall="kc_w", **werte):
        return fallrezept.vorbereiten(fall=fall, jobs=self.r / "jobs", werte={"tag": "2026-07-20", **werte},
                                      eingaben={"paket": str(self.r / "paket")}, notizen={"standort_id": "hof"})

    def test_vorgaben_und_nachgetragen(self):
        self.assertEqual((fallrezept.VORGABEN["richtung_regel"], fallrezept.VORGABEN["puffer_regel"]), ("fix", "stufig"))
        self.assertLessEqual({"richtung_regel", "puffer_regel"}, fallrezept.NACHGETRAGEN)

    def test_altes_rezept_liest_fix_stufig(self):
        d = self._entwurf()
        alt = copy.deepcopy(d)
        for k in ("richtung_regel", "puffer_regel"):
            del alt["rechnung"][k]
        r = fallrezept.pruefen(alt)["rechnung"]
        self.assertEqual((r["richtung_regel"], r["puffer_regel"]), ("fix", "stufig"))

    def test_vorbereiten_lehnt_abweichende_werte_ab(self):
        for k, v in (("richtung_regel", "var"), ("puffer_regel", "stetig"), ("richtung_regel", "irgendwas")):
            with self.subTest(feld=k, wert=v), self.assertRaises(Meldung) as e:
                self._entwurf(**{k: v})
            self.assertEqual(e.exception.code, "msg.case_recipe.wind_rule_not_settable")
        d = self._entwurf(fall="kc_eigen", richtung_regel="fix")                 # Vorgabe: zulässig
        self.assertEqual(d["rechnung"]["puffer_regel"], "stetig")                # LES: Zuordnung wind_regeln

    def test_zuordnung_an_einer_stelle(self):
        """Nachtrag B1 Punkt 2: fallrezept.wind_regeln für alle Wege; vorbereiten setzt sie selbst."""
        mit = {"stunden": [{"wind": 2.0, "richtung_fall": 200.0}], "richtung_fall_vermerk": {"regel": "var"}}
        ohne = {"stunden": [{"wind": 2.0, "richtung_fall": None}]}
        vorgegeben = {**mit, "richtung_herkunft": "--richtung"}
        for modus, reihe, soll in (("les", None, ("fix", "stetig")), ("les", mit, ("var", "stetig")),
                                   ("les", ohne, ("fix", "stetig")), ("les", vorgegeben, ("fix", "stetig")),
                                   ("oberflaeche", mit, ("fix", "stufig")), ("rans", None, ("fix", "stufig"))):
            with self.subTest(modus=modus, reihe=reihe):
                r = fallrezept.wind_regeln(modus, reihe)
                self.assertEqual((r["richtung_regel"], r["puffer_regel"]), soll)
        for modus, soll in (("les", "stetig"), ("oberflaeche", "stufig")):
            d = self._entwurf(fall=f"kc_z_{modus}", modus=modus)
            self.assertEqual((d["rechnung"]["richtung_regel"], d["rechnung"]["puffer_regel"]), ("fix", soll))

    def test_pufferstufe_entfaellt_faktor_pflicht(self):
        """Zeilen 23–25: neue Rezepte stufe None und Faktor Pflicht; alte Rezepte mit Stufe ohne Faktor lesbar."""
        self.assertIsNone(fallrezept.VORGABEN["stufe"])
        d = self._entwurf(fall="kc_s")
        self.assertEqual((d["rechnung"]["stufe"], d["rechnung"]["puffer"]), (None, 2.0))
        for werte, code in (({"stufe": 2}, "msg.case_recipe.buffer_level_not_settable"),
                            ({"stufe": 1, "puffer": None}, "msg.case_recipe.buffer_level_not_settable"),
                            ({"puffer": None}, "msg.case_recipe.buffer_factor_required")):
            with self.subTest(werte=werte), self.assertRaises(Meldung) as e:
                self._entwurf(fall="kc_s2", **werte)
            self.assertEqual(e.exception.code, code)
        for k in ("stufe", "richtung_regel", "puffer_regel"):
            with self.subTest(von_aussen=k), self.assertRaises(Meldung) as e:
                fallrezept.von_aussen_ablehnen({k: fallrezept.VORGABEN[k]})
            self.assertEqual(e.exception.code, fallrezept.GESPERRT[k])
        for stufe in (1, 2, 3):                                               # Lesepfad alter Rezepte
            r = fallrezept.rechnung({"stufe": stufe, "puffer": None})
            self.assertEqual((r["stufe"], r["puffer"]), (stufe, None))
        with self.assertRaises(Meldung) as e:
            fallrezept.rechnung({"stufe": 4, "puffer": None})
        self.assertEqual(e.exception.code, "msg.case_recipe.mode_or_buffer_level_invalid")
        alt = copy.deepcopy(d)
        alt["rechnung"].update(stufe=2, puffer=None, richtung_regel="fix", puffer_regel="stufig")
        pfad = self.r / "alt_stufe.json"
        pfad.write_text(json.dumps(alt))
        self.assertEqual(fallrezept.laden(pfad, quellen_pruefen=False)["rechnung"]["stufe"], 2)

    def test_unzulaessige_kombinationen_beim_laden(self):
        d = self._entwurf(fall="kc_kombi")
        faelle = (({"richtung_regel": "var", "puffer_regel": "stufig"}, "var_requires_continuous_buffer"),
                  ({"modus": "oberflaeche", "puffer_regel": "stetig"}, "les_only"),
                  ({"modus": "rans", "richtung_regel": "var", "puffer_regel": "stetig"}, "les_only"),
                  ({"puffer_regel": "stetig", "puffer": None}, "buffer_factor_required"),
                  ({"richtung_regel": "egal"}, "unknown"), ({"puffer_regel": "glatt"}, "unknown"),
                  ({"richtung_regel": "var", "puffer_regel": "stetig"}, "series_required"))
        for i, (aenderung, grund) in enumerate(faelle):
            with self.subTest(grund=grund, aenderung=aenderung):
                pfad = self.r / f"rezept_{i}.json"
                kaputt = copy.deepcopy(d)
                kaputt["rechnung"].update(aenderung)
                pfad.write_text(json.dumps(kaputt))
                with self.assertRaises(Meldung) as e:
                    fallrezept.laden(pfad, quellen_pruefen=False)
                self.assertEqual(e.exception.code, f"msg.case_recipe.wind_rule_{grund}")

    def test_var_mit_reihe_ohne_richtung_je_stunde_beim_laden(self):
        reihe = self.r / "reihe.json"
        reihe.write_text(json.dumps({"richtung": 180.0, "stunden": []}))
        d = self._entwurf(fall="kc_reihe")
        d["rechnung"].update(richtung_regel="var", puffer_regel="stetig")
        d["eingaben"]["antrieb_reihe"] = str(reihe)
        d["eingaben"]["antrieb"] = None
        pfad = self.r / "rezept_reihe.json"
        pfad.write_text(json.dumps(d))
        with self.assertRaises(Meldung) as e:
            fallrezept.laden(pfad, quellen_pruefen=False)
        self.assertEqual(e.exception.code, "msg.case_recipe.wind_rule_series_without_hourly_direction")
        self.assertEqual(hashlib.sha256(reihe.read_bytes()).hexdigest(),
                         hashlib.sha256(json.dumps({"richtung": 180.0, "stunden": []}).encode()).hexdigest())


if __name__ == "__main__":
    unittest.main()
