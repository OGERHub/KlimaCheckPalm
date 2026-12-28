"""Windrichtung eines Falls (Grundsatz W2, Entscheidung creu 24.12.2026; Punkt 4 und 10).

Wind über 0 ohne Richtung kommt in keiner Rechnung vor; maßgeblich ist der Rechenwind nach dem Mindestwind.
Geprüft über fallrezept.reihenkopie (gemeinsam für Webweg und Direktaufruf), fallrezept.richtung_bedarf und
antrieb.richtung_grundsatz_pruefen."""
import unittest
from datetime import datetime, timedelta

from klimacheck_core import antrieb, fallrezept
from klimacheck_core.meldungen import Meldung

TAG = "2026-07-20"


def reihe(wind=0.0, richtung=lambda t: None, kopf_richtung=None, herkunft="Windstille"):
    """Drei Tage 19.–21.07.2026 in UTC, Wind und Richtung je Stunde nach Vorgabe."""
    st = []
    for i in range(72):
        t = datetime(2026, 7, 19) + timedelta(hours=i)
        w = wind(t) if callable(wind) else wind
        h = {"utc": t.isoformat(), "t_c": 20.0, "rh": 60.0, "wind": w, "wind_gemessen": w, "p_hpa": 1000.0,
             "sw_global": 0.0, "sw_dif": 0.0, "lw": 350.0}
        r = richtung(t)
        if r is not None:
            h["richtung_gemessen"] = r
        st.append(h)
    return {"richtung": kopf_richtung, "richtung_herkunft": herkunft, "tage": ["2026-07-20"], "stunden": st}


def rechnung(modus, wind_min=None):
    return {"tag": TAG, "modus": modus, "wind_min": wind_min, "utc_versatz": 2, "palm": {}}


class RichtungDesFalls(unittest.TestCase):
    def code(self, f, *args, **kw):
        with self.assertRaises(Meldung) as m:
            f(*args, **kw)
        return m.exception.code

    def test_richtungsmittel_aufgehoben_ist_none(self):
        """A7 (creu 28.12.2026): heben sich die Vektoren bis auf Rundung auf, keine Richtung."""
        self.assertIsNone(antrieb.richtungsmittel([0.0, 180.0], [2.0, 2.0]))
        self.assertIsNone(antrieb.richtungsmittel([90.0, 270.0, 0.0, 180.0], [1.0, 1.0, 3.0, 3.0]))
        self.assertIsNone(antrieb.richtungsmittel([None, None], [1.0, 1.0]))
        self.assertEqual(antrieb.richtungsmittel([0.0, 180.0], [2.0, 1.0]), 0.0)
        self.assertEqual(antrieb.richtungsmittel([350.0, 10.0], [1.0, 1.0]), 0.0)     # N6 c: nicht 360,0

    def test_aufgehobene_winde_nicht_windstille(self):
        """N6 a (creu 28.12.2026): heben sich die Winde auf (Rechenwind über 0), „Winde heben sich auf“, Richtung
        None; LES rechnet mit der Richtung je Stunde weiter."""
        def wind(t):
            return 0.0 if t.hour in (18, 19) else 2.0
        def richtung(t):                    # 6–20 Uhr Ortszeit (UTC 4–18) und alle Stunden heben sich genau auf
            h = t.hour
            return 0.0 if 4 <= h <= 10 else 180.0 if 11 <= h <= 17 else None if h in (18, 19) else (90.0 if h % 2 else 270.0)
        r = reihe(wind=wind, richtung=richtung, herkunft="Vektormittel")
        kopie, _, _ = fallrezept.reihenkopie(r, rechnung("les"))
        self.assertEqual((kopie["richtung"], kopie["richtung_herkunft"]), (None, antrieb.RICHTUNG_AUFGEHOBEN))
        self.assertTrue(all(h.get("richtung_fall") is not None for h in kopie["stunden"] if h["wind"] > 0))

    def test_windstille_les_ohne_richtung(self):
        kopie, wmin, _ = fallrezept.reihenkopie(reihe(), rechnung("les"))
        self.assertEqual((kopie["richtung"], kopie["richtung_herkunft"], wmin), (None, "Windstille", 0.0))
        self.assertTrue(all(h.get("richtung_fall") is None for h in kopie["stunden"]))
        self.assertEqual(kopie["richtung_fall_vermerk"]["grund"], "windstille")
        antrieb.richtung_grundsatz_pruefen([h["wind"] for h in kopie["stunden"]], None,
                                           [float("nan")] * len(kopie["stunden"]))
        self.assertFalse(fallrezept.richtung_bedarf(reihe(), rechnung("les")))

    def test_windstille_mit_mindestwind_oberflaeche_und_rans(self):
        for modus in ("oberflaeche", "rans"):
            with self.subTest(modus=modus):
                self.assertEqual(self.code(fallrezept.reihenkopie, reihe(), rechnung(modus)),
                                 "msg.forcing.case_direction_required")
                self.assertTrue(fallrezept.richtung_bedarf(reihe(), rechnung(modus)))
                kopie, wmin, _ = fallrezept.reihenkopie(reihe(), rechnung(modus), feste_richtung=200)
                self.assertGreater(wmin, 0)
                self.assertEqual((kopie["richtung"], kopie["richtung_herkunft"]), (200.0, antrieb.RICHTUNG_IM_FALL))
                self.assertTrue(all(h["wind"] == wmin for h in kopie["stunden"]))

    def test_oberflaeche_mit_mindestwind_0(self):
        kopie, wmin, _ = fallrezept.reihenkopie(reihe(), rechnung("oberflaeche", 0.0))
        self.assertEqual((wmin, kopie["richtung"], kopie["richtung_herkunft"]), (0.0, None, "Windstille"))
        self.assertFalse(fallrezept.richtung_bedarf(reihe(), rechnung("oberflaeche", 0.0)))

    def test_wind_ohne_richtung_mit_und_ohne_feste_richtung(self):
        r = reihe(wind=2.0, herkunft=None)
        r.pop("richtung_herkunft")
        r["richtung_herkunft"] = "keine Richtung"
        for modus in ("les", "oberflaeche", "rans"):
            with self.subTest(modus=modus):
                self.assertEqual(self.code(fallrezept.reihenkopie, r, rechnung(modus)),
                                 "msg.forcing.case_direction_required")
                kopie, _, _ = fallrezept.reihenkopie(r, rechnung(modus), feste_richtung=90)
                self.assertEqual((kopie["richtung"], kopie["richtung_herkunft"]), (90.0, antrieb.RICHTUNG_IM_FALL))
                if modus == "les":
                    self.assertEqual(kopie["richtung_fall_vermerk"],            # fest, nicht je Stunde
                                     {"regel": "fix", "grund": "richtung_im_fall", "richtung": 90.0})

    def test_reihe_mit_richtung_lehnt_feste_richtung_ab(self):
        r = reihe(wind=2.0, richtung=lambda t: 250.0, herkunft="Vektormittel")
        self.assertEqual(self.code(fallrezept.reihenkopie, r, rechnung("oberflaeche"), feste_richtung=90),
                         "msg.forcing.case_direction_not_allowed")
        kopie, _, _ = fallrezept.reihenkopie(r, rechnung("oberflaeche"))
        self.assertAlmostEqual(kopie["richtung"], 250.0)
        self.assertIn("Falltag 6–20 Uhr Ortszeit", kopie["richtung_herkunft"])
        self.assertIn("(UTC+2)", kopie["richtung_herkunft"])

    def test_richtung_nur_nachts_und_lauftag_ohne_richtung_zwischen_tagen_mit_richtung(self):
        # Richtung nur nachts (22–2 Uhr UTC): Tagesstunden des Falltags ohne Richtung → interpoliert
        nachts = reihe(wind=2.0, richtung=lambda t: 270.0 if t.hour >= 22 or t.hour <= 2 else None, herkunft="Vektormittel")
        kopie, _, _ = fallrezept.reihenkopie(nachts, rechnung("oberflaeche"))
        self.assertEqual(kopie["richtung_herkunft"], antrieb.RICHTUNG_TAG_INTERPOLIERT)
        self.assertAlmostEqual(kopie["richtung"], 270.0, places=6)
        # Lauftag (20.07.) ganz ohne Richtung, Vortag 200°, Folgetag 220°: interpoliert zwischen den Tagen
        zwischen = reihe(wind=2.0, herkunft="Vektormittel",
                         richtung=lambda t: {19: 200.0, 21: 220.0}.get(t.day))
        kopie, _, _ = fallrezept.reihenkopie(zwischen, rechnung("rans"))
        self.assertEqual(kopie["richtung_herkunft"], antrieb.RICHTUNG_TAG_INTERPOLIERT)
        self.assertTrue(200.0 < kopie["richtung"] < 220.0, kopie["richtung"])
        les, _, _ = fallrezept.reihenkopie(zwischen, rechnung("les"))
        tag = [h for h in les["stunden"] if h["utc"].startswith("2026-07-20")]
        self.assertTrue(all(200.0 <= h["richtung_fall"] <= 220.0 for h in tag))

    def test_grundsatzpruefung(self):
        antrieb.richtung_grundsatz_pruefen([0.0, 0.0], None)                       # Windstille ohne Richtung
        antrieb.richtung_grundsatz_pruefen([2.0, 1.0], 180.0)                      # feste Richtung
        antrieb.richtung_grundsatz_pruefen([2.0, 0.0], None, [180.0, float("nan")])
        with self.assertRaises(Meldung) as m:
            antrieb.richtung_grundsatz_pruefen([2.0, 1.0, 0.0], None)
        self.assertEqual((m.exception.code, m.exception.params["hours"]), ("msg.forcing.wind_without_direction", 2))
        with self.assertRaises(Meldung) as m:
            antrieb.richtung_grundsatz_pruefen([2.0, 1.0], None, [180.0, float("nan")])
        self.assertEqual(m.exception.params["hours"], 1)
        with self.assertRaises(Meldung):
            antrieb.wind_komponenten(1.0, None)
        self.assertEqual(antrieb.wind_komponenten(0.0, None), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
