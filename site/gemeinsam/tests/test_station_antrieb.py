"""station_antrieb.py: Stationsexport -> FOX, SIMX (Simple/Full Forcing), KlimaCheck-Antrieb.

Fremde Bezüge: Aufbau der FOX wie die ENVI-met-Datei try2015.FOX (<KC_DATEN>/gemeinsam/klima/try, falls vorhanden),
Simple Forcing wie in einer mit ENVI-Guide 5.9 gespeicherten SIMX (24 Werte, Index = Uhrzeit),
Feldnamen des KlimaCheck-Antriebs aus fall_bauen.ANTRIEB_FELDER."""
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
import daten  # noqa: E402

KOPF = "Name: x\nAggregation: Stunde\n\nTimeStamp;Avg;MinTime;Min;MaxTime;Max\n"
INX = ('<ENVI-MET_Datafile><locationData><location_Longitude> 8.76 </location_Longitude>'
       '<location_Latitude> 50.77 </location_Latitude><locationTimeZone_Longitude> 15.00000 '
       '</locationTimeZone_Longitude></locationData></ENVI-MET_Datafile>')
SIMX = """<ENVI-MET_Datafile>
<Header>
<checksum>0</checksum>
</Header>
  <mainData>
     <simName> a </simName>
     <INXFile> a.inx </INXFile>
     <filebaseName> a </filebaseName>
     <startDate> 01.07.2025 </startDate>
     <startTime> 05:00:00 </startTime>
     <simDuration> 24 </simDuration>
     <windSpeed> 2.00000 </windSpeed>
     <windDir> 254.23000 </windDir>
  </mainData>
  <SimpleForcing>
     <TAir> 1 </TAir>
     <Qrel> 1 </Qrel>
  </SimpleForcing>
  <TimeSteps>
  </TimeSteps>
</ENVI-MET_Datafile>
"""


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
        (self.d / "m.inx").write_text(INX, encoding="utf-8")
        (self.d / "v.simx").write_text(SIMX, encoding="utf-8")
        sa.main([str(st), "--inx", str(self.d / "m.inx"), "--vorlage", str(self.d / "v.simx"),
                 "--tage", "2026-06-26", "2026-06-27", "--ziel", str(self.d / "aus"), "--name", "n"])
        self.aus = self.d / "aus"

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_fox_wie_try(self):
        b = json.loads((self.aus / "n.FOX").read_text(encoding="utf-8"))
        self.assertEqual(len(b["timestepList"]), 48)
        try_fox = daten.gemeinsam() / "klima" / "try" / "try2015.FOX"
        if try_fox.exists():
            a = json.loads(try_fox.read_text(encoding="utf-8-sig"))
            self.assertEqual(set(a), set(b))
            self.assertEqual(set(a["timestepList"][0]), set(b["timestepList"][0]))

    def test_zeitversatz_und_stundenmittel(self):
        # Modell UTC+1, Station UTC+2: Modell 10:00 = Station 11:00; Wert zur vollen Stunde = Mittel 10-11 und 11-12
        p = json.loads((self.aus / "n_protokoll.json").read_text(encoding="utf-8"))
        s = next(x for x in p["stunden"] if x["modellzeit"] == "2026-06-27T10:00:00")
        self.assertEqual(s["stationszeit"], "2026-06-27T11:00:00")
        self.assertAlmostEqual(s["t_c"], (30 + 31) / 2)

    def test_simple_forcing_index_ist_uhrzeit(self):
        t = (self.aus / "n_simple.simx").read_text(encoding="utf-8-sig")
        tair = [float(x) for x in t.split("<TAir>")[1].split("</TAir>")[0].split(",")]
        self.assertEqual(len(tair), 24)
        self.assertAlmostEqual(tair[10] - 273.15, (30 + 31) / 2, places=4)
        self.assertIn("<startDate> 27.06.2026 </startDate>", t)
        self.assertIn("<checksum>0</checksum>", t)
        self.assertNotIn("<FullForcing>", t)

    def test_full_simx_und_wind(self):
        t = (self.aus / "n_full.simx").read_text(encoding="utf-8-sig")
        self.assertIn("<fileName> n.FOX </fileName>", t)
        self.assertNotIn("<SimpleForcing>", t)
        b = json.loads((self.aus / "n.FOX").read_text(encoding="utf-8"))
        self.assertTrue(all(x["windProfile"][0]["wSpdValue"] == 2.0 for x in b["timestepList"]))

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
