"""scripts/vorlauf_luft_vergleich.py gegen eine Handrechnung der PALM-Vorlauf-Luft (time_integration_spinup.f90:269–277,
Deklinationskonstanten radiation_model_mod.f90:2490–2492); nur synthetische Daten in TMPDIR."""
import importlib.util
import json
import math
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_s = importlib.util.spec_from_file_location("vorlauf_luft_vergleich_test", REPO / "scripts/vorlauf_luft_vergleich.py")
w = importlib.util.module_from_spec(_s)
_s.loader.exec_module(w)


def cos_zenit_hand(breite, laenge, t_utc):
    """PALM solar_angle von Hand: decl = asin(sin 23,45° · sin(2π/365 · Tag − 2π/365 · 81)), Stundenwinkel
    2π · s/86400 + λ − π."""
    d2 = 2 * math.pi / 365
    dekl = math.asin(math.sin(math.radians(23.45)) * math.sin(d2 * t_utc.timetuple().tm_yday - d2 * 81))
    s = t_utc.hour * 3600 + t_utc.minute * 60
    h = 2 * math.pi * s / 86400 + math.radians(laenge) - math.pi
    phi = math.radians(breite)
    return math.sin(phi) * math.sin(dekl) + math.cos(phi) * math.cos(dekl) * math.cos(h)


class VorlaufLuftVergleich(unittest.TestCase):
    B, L = 50.8, 8.76

    def reihe(self, d):
        """48 Stundenwerte UTC ab 2015-07-08 00:00 mit wechselnden Tagen; p 990 hPa."""
        st = []
        for i in range(72):
            z = datetime(2015, 7, 8) + timedelta(hours=i)
            t = 20 + 8 * math.sin(2 * math.pi * (z.hour - 9) / 24) + (3 if z.day == 9 else 0)
            st.append({"utc": z.isoformat(), "t_c": round(t, 2), "rh": 60.0, "wind": 2.0, "p_hpa": 990.0})
        p = Path(d) / "r_antrieb_reihe.json"
        p.write_text(json.dumps({"richtung": 180.0, "stunden": st}))
        return p, {datetime.fromisoformat(s["utc"]): s["t_c"] for s in st}

    def test_druck_wie_fallbau(self):
        """Messreihe: Mittel über Vorlauf und Rechenfenster (Vorlaufende + 1 h … Sonnenuntergang 1,5°, aufgerundet),
        wie fall_bauen.py (S0-2); Liebig 10.07.2015 Fenster 0–22 Uhr MESZ."""
        with tempfile.TemporaryDirectory() as d:
            pfad, _ = self.reihe(d)
            daten = json.loads(pfad.read_text())
            for i, st in enumerate(daten["stunden"]):
                st["p_hpa"] = 990.0 + 0.1 * i
            pfad.write_text(json.dumps(daten))
            e = w.vergleichen(vorlaufende_ortszeit=datetime(2015, 7, 10, 0), tag=date(2015, 7, 10), breite=self.B,
                              laenge=self.L, utc_versatz=2, reihe_pfad=pfad)
        start = datetime(2015, 7, 8)
        zeiten = [datetime(2015, 7, 8, 22) + timedelta(hours=k) for k in range(25 + 22)]
        erwartet = sum(99000.0 + 10.0 * ((z - start) // timedelta(hours=1)) for z in zeiten) / len(zeiten)
        self.assertEqual(e["druck_quelle"], "mittel_vorlauf_und_rechenfenster")
        self.assertEqual(e["druck_stunden_utc"], ["2015-07-08T22:00:00", "2015-07-10T20:00:00"])
        self.assertAlmostEqual(e["p_pa"], erwartet, places=2)

    def test_bewertung_gegen_handrechnung(self):
        with tempfile.TemporaryDirectory() as d:
            pfad, t_von = self.reihe(d)
            e = w.vergleichen(vorlaufende_ortszeit=datetime(2015, 7, 10, 0), tag=date(2015, 7, 10), breite=self.B,
                              laenge=self.L, utc_versatz=2, reihe_pfad=pfad)
        beginn = datetime(2015, 7, 9, 22)
        stunden = [beginn - timedelta(hours=24 - k) for k in range(25)]
        self.assertEqual(e["stunden_utc"], [stunden[0].isoformat(), stunden[-1].isoformat()])
        self.assertEqual(e["stundenwerte"], 25)
        ex = (99000.0 / 100000.0) ** (287.0 / 1005.0)
        self.assertAlmostEqual(e["p_pa"], 99000.0, places=6)
        for name, b in e["belegungen"].items():
            with self.subTest(belegung=name):
                abw = [(b["spinup_pt_mean_k"] + b["spinup_pt_amplitude_k"]
                        * cos_zenit_hand(self.B, self.L, z - timedelta(hours=1))) * ex - 273.15 - t_von[z]
                       for z in stunden]
                i = max(range(25), key=lambda k: abs(abw[k]))
                self.assertAlmostEqual(b["abweichung_mittel_k"], sum(abw) / 25, delta=6e-3)
                self.assertAlmostEqual(b["abweichung_vorlaufende_k"], abw[-1], delta=6e-3)
                self.assertAlmostEqual(b["abweichung_letzte_6h_k"], sum(abw[-6:]) / 6, delta=6e-3)
                self.assertAlmostEqual(b["abweichung_max_k"], abw[i], delta=6e-3)
                self.assertEqual(b["abweichung_max_ortszeit"], (stunden[i] + timedelta(hours=2)).strftime("%Y-%m-%d %H:%M"))
        # wettergang: kleinste Quadrate mit Achsenabschnitt, mittlere Abweichung 0
        self.assertAlmostEqual(e["belegungen"]["wettergang"]["abweichung_mittel_k"], 0.0, delta=2e-3)
        # alt: Kennwerte des Lauftags 10.07. Ortszeit (UTC 09.07. 22:00 … 10.07. 21:00), Mittel + 273,15 K
        lauftag = [t_von[datetime(2015, 7, 9, 22) + timedelta(hours=h)] for h in range(24)]
        alt = e["belegungen"]["alt"]
        self.assertAlmostEqual(alt["spinup_pt_mean_k"], (min(lauftag) + max(lauftag)) / 2 + 273.15, places=3)
        self.assertAlmostEqual(alt["spinup_pt_amplitude_k"], (max(lauftag) - min(lauftag)) / 2, places=3)

    def test_idealtag_extreme_trifft_tmin_tmax(self):
        """Idealtag (heisser_tag, linearer periodischer Tagesgang): extreme trifft Tmin und Tmax des Fensters."""
        from klimacheck_core.antrieb import SimpleForcing
        f = SimpleForcing()
        e = w.vergleichen(vorlaufende_ortszeit=datetime(2015, 7, 10, 0), tag=date(2015, 7, 10), breite=self.B,
                          laenge=self.L, utc_versatz=2, ideal=f, ideal_name="heisser_tag")
        self.assertEqual((e["t_min_c"], e["t_max_c"]), (f.t_min, f.t_max))
        self.assertEqual(e["p_pa"], 100000.0)
        b = e["belegungen"]["extreme"]
        gitter = [datetime(2015, 7, 8, 22) + timedelta(minutes=m) for m in range(24 * 60 + 1)]
        werte = [b["spinup_pt_mean_k"] + b["spinup_pt_amplitude_k"] * cos_zenit_hand(self.B, self.L, z - timedelta(hours=1))
                 - 273.15 for z in gitter]
        self.assertAlmostEqual(min(werte), f.t_min, delta=0.01)
        self.assertAlmostEqual(max(werte), f.t_max, delta=0.01)
        self.assertEqual(e["belegungen"]["alt"]["spinup_pt_mean_k"], round((f.t_min + f.t_max) / 2 + 273.15, 4))

    def test_aufruf_text_und_json(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as d:
            pfad, _ = self.reihe(d)
            for extra in ([], ["--json"]):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    self.assertEqual(w.main(["--reihe", str(pfad), "--breite", str(self.B), "--laenge", str(self.L),
                                             "--tag", "2015-07-10", "--vorlaufende", "2015-07-10T00:00", "--utc-versatz", "2", *extra]), 0)
                if extra:
                    self.assertEqual(set(json.loads(out.getvalue())["belegungen"]), {"extreme", "wettergang", "alt"})
                else:
                    self.assertIn("| wettergang |", out.getvalue())


if __name__ == "__main__":
    unittest.main()
