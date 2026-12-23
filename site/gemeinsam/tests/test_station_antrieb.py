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
        sa.main([str(st), "--tage", "2026-06-26", "2026-06-27", "--ziel", str(self.d / "aus"), "--name", "n"])
        self.aus = self.d / "aus"

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_nur_protokoll_und_antrieb_kein_inx(self):
        """Projektleiter 22.12.2026: keine Modellforcing-Dateien mehr, --inx/--vorlage/--start gibt es nicht,
        --name ist Pflicht."""
        self.assertEqual(sorted(p.name for p in self.aus.iterdir()), ["n_antrieb.json", "n_protokoll.json"])
        for alt in (["--inx", "m.inx"], ["--vorlage", "v.simx"], ["--start", "05:00:00"]):
            with self.assertRaises(SystemExit):
                sa.main([str(self.st), "--tage", "2026-06-27", "--ziel", str(self.d / "x"), "--name", "n", *alt])
        with self.assertRaises(SystemExit):                              # --name Pflicht
            sa.main([str(self.st), "--tage", "2026-06-27", "--ziel", str(self.d / "x")])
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
                                  "--wind-min", "2"])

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
