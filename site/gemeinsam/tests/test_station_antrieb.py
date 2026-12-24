"""station_antrieb.py: Stationsexport -> Messreihe (Protokoll) und KlimaCheck-Antrieb, Modellzeit fest MEZ.

Fremde Bezüge: Feldnamen des KlimaCheck-Antriebs aus fall_bauen.ANTRIEB_FELDER."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parents[2]
sys.path.insert(0, str(HIER.parent / "scripts"))
import station_antrieb as sa  # noqa: E402

KOPF = "Name: x\nAggregation: Stunde\n\nTimeStamp;Avg;MinTime;Min;MaxTime;Max\n"


class TestStationAntrieb(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        st = self.d / "station"; st.mkdir()
        zeilen = {"temp": [], "hum": [], "wind": []}
        import datetime as dt
        t0 = dt.datetime(2026, 6, 26, 0)
        for i in range(24 * 3):
            t = t0 + dt.timedelta(hours=i)
            s = t.strftime("%-d.%-m.%Y %H:%M:%S")
            zeilen["temp"].append(f"{s};{20 + t.hour},0;{s};0;{s};0")
            zeilen["hum"].append(f"{s};{80 - t.hour},0;{s};0;{s};0")
            zeilen["wind"].append(f"{s};0,0;{s};0;{s};0")
        for k, z in zeilen.items():
            (st / f"{k} juni 26.csv").write_text(KOPF + "\n".join(reversed(z)) + "\n", encoding="utf-8")
        self.st = st
        # durchgehend windstill: --richtung nicht verlangt; --station-utc Pflicht (creu 24.12.2026)
        sa.main([str(st), "--tage", "2026-06-26", "2026-06-27", "--ziel", str(self.d / "aus"), "--name", "n",
                 "--station-utc", "2"])
        self.aus = self.d / "aus"

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_nur_protokoll_und_antrieb_kein_inx(self):
        """Projektleiter 22.12.2026: keine Modellforcing-Dateien mehr, --inx/--vorlage/--start gibt es nicht,
        --name ist Pflicht."""
        self.assertEqual(sorted(p.name for p in self.aus.iterdir()), ["n_antrieb.json", "n_protokoll.json"])
        for alt in (["--inx", "m.inx"], ["--vorlage", "v.simx"], ["--start", "05:00:00"]):
            with self.assertRaises(SystemExit):
                sa.main([str(self.st), "--tage", "2026-06-27", "--ziel", str(self.d / "x"), "--name", "n",
                         "--station-utc", "2", *alt])
        with self.assertRaises(SystemExit):                              # --name Pflicht
            sa.main([str(self.st), "--tage", "2026-06-27", "--ziel", str(self.d / "x"), "--station-utc", "2"])
        self.assertFalse((self.d / "x").exists())

    def test_zeitbezug_mez_im_protokoll(self):
        p = json.loads((self.aus / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertEqual((sa.MODELLZEIT_UTC_H, p["zeit_modell_utc"], p["zeit_station_utc"]), (1.0, 1.0, 2.0))
        self.assertIn("MEZ (UTC+1)", p["zeitbezug"])
        self.assertIn("Projektleiter 22.12.2026", p["zeitbezug"])
        self.assertNotIn("inx", p)
        self.assertNotIn("vorlage", p)
        s = p["stunden"][0]
        self.assertEqual((s["modellzeit"], s["utc"]), ("2026-06-26T00:00:00", "2026-06-25T23:00:00"))

    def test_zeitversatz_und_stundenmittel(self):
        # Modell UTC+1, Station UTC+2: Modell 10:00 = Station 11:00; Wert zur vollen Stunde = Mittel 10-11 und 11-12
        p = json.loads((self.aus / "n_protokoll.json").read_text(encoding="utf-8"))
        s = next(x for x in p["stunden"] if x["modellzeit"] == "2026-06-27T10:00:00")
        self.assertEqual(s["stationszeit"], "2026-06-27T11:00:00")
        self.assertAlmostEqual(s["t_c"], (30 + 31) / 2)

    def test_wind_wie_gemessen(self):
        # DECISIONS W1: die Reihe hebt nichts an; Mindestwind je Fall und Rechenart
        p = json.loads((self.aus / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertTrue(all(x["wind"] == 0.0 and x["wind_gemessen"] == 0.0 for x in p["stunden"]))
        self.assertNotIn("wind_min", p)
        self.assertNotIn("wind_angehoben", p)
        with self.assertRaises(SystemExit):                        # Option entfernt
            sa.main([str(self.aus), "--tage", "2026-06-27", "--ziel", str(self.aus), "--name", "x",
                     "--station-utc", "2", "--wind-min", "2"])

    def lauf(self, *argv, sprache="de"):
        from unittest.mock import patch
        with patch.dict("os.environ", {"KC_SPRACHE": sprache}):
            return sa.main([str(self.st), "--tage", "2026-06-27", "--ziel", str(self.d / "x"), "--name", "n", *argv])

    def wind(self):
        """Stationswind überall 3 m/s statt 0 (Spalte Avg)."""
        for datei in self.st.glob("wind*.csv"):
            datei.write_text(datei.read_text(encoding="utf-8").replace(";0,0;", ";3,0;"), encoding="utf-8")

    def test_station_utc_pflicht_ohne_vorgabe(self):
        """creu 24.12.2026: keine Vorgabe 2; fehlt --station-utc, Abbruch mit Meldung de und en, kein Ziel."""
        for sprache, wort in (("de", "Es gibt keine Vorgabe"), ("en", "There is no default")):
            with self.assertRaises(SystemExit) as e:
                self.lauf("--richtung", "180", sprache=sprache)
            self.assertIn("--station-utc", str(e.exception.code))
            self.assertIn(wort, str(e.exception.code))
        self.assertFalse((self.d / "x").exists())

    def test_richtung_pflicht_bei_wind_herkunft_wie_csv(self):
        """W2: Die Station misst keine Richtung; Wind über 0 ohne --richtung bricht ab (de, en), mit --richtung steht
        die Herkunft „--richtung“ wie bei CSV im Protokoll, die Richtungsart ist „vorgegeben“."""
        from klimacheck_core import antrieb
        self.wind()
        for sprache, wort in (("de", "misst keine Windrichtung"), ("en", "measures no wind direction")):
            with self.assertRaises(SystemExit) as e:
                self.lauf("--station-utc", "2", sprache=sprache)
            self.assertIn("--richtung", str(e.exception.code))
            self.assertIn(wort, str(e.exception.code))
        self.assertFalse((self.d / "x").exists())
        self.assertEqual(self.lauf("--station-utc", "2", "--richtung", "200"), 0)
        p = json.loads((self.d / "x" / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (200.0, "--richtung"))
        self.assertEqual(p["richtung_herkunft"], antrieb.RICHTUNG_VORGEGEBEN[0])
        self.assertEqual(antrieb.richtung_art(p), "vorgegeben")
        w = json.loads((self.d / "x" / "n_antrieb.json").read_text(encoding="utf-8"))["werte"]
        self.assertEqual(w["richtung"], 200.0)

    def test_windstille_ohne_richtung(self):
        """Durchgehend windstill: keine Richtung verlangt, Richtung null mit Herkunft „Windstille“; eine angegebene
        Richtung wird angenommen (wie bei CSV, reihen_import.richtung_pruefen)."""
        from klimacheck_core import antrieb
        p = json.loads((self.aus / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (None, antrieb.RICHTUNG_WINDSTILLE))
        self.assertEqual(antrieb.richtung_art(p), "keine")
        self.assertEqual(self.lauf("--station-utc", "2", "--richtung", "90"), 0)
        p = json.loads((self.d / "x" / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertEqual((p["richtung"], p["richtung_herkunft"]), (90.0, "--richtung"))

    def test_klimacheck_felder(self):
        sys.path.insert(0, str(WURZEL / "validation" / "palm" / "les_tag"))
        try:
            from fall_bauen import ANTRIEB_FELDER
        except Exception as e:  # noqa: BLE001
            self.skipTest(f"fall_bauen nicht ladbar: {e}")
        w = json.loads((self.aus / "n_antrieb.json").read_text(encoding="utf-8"))["werte"]
        self.assertTrue(set(w) <= set(ANTRIEB_FELDER))
        self.assertEqual(w["h_t_max"], 23)


if __name__ == "__main__":
    unittest.main()
