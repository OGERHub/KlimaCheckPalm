"""dwd_cdc.py: CDC-10-min-ZIP lesen, prüfen, Stundenwerte.

Fremde Bezüge: Spaltenaufbau und Konventionen (UTC, Summe der vorangegangenen 10 min, J/cm²,
-999) aus DESCRIPTION_obsgermany_climate_10min_solar_en.pdf des DWD (<KC_DATEN>/gemeinsam/dwd/01639/)."""
import datetime as dt
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
import dwd_cdc as d  # noqa: E402

KOPF = "STATIONS_ID;MESS_DATUM;  QN;DS_10;GS_10;SD_10;LS_10;eor\n"


def solar_zip(pfad: Path, sid: int = 1639, wert=lambda t: 6.0, inhalt_sid=None) -> Path:
    t0 = dt.datetime(2026, 6, 26)
    z = [KOPF]
    for i in range(24 * 6):
        t = t0 + dt.timedelta(minutes=10 * i)
        g = wert(t)
        z.append(f"{inhalt_sid or sid:11d};{t:%Y%m%d%H%M};    3;  1.0;{g:6.1f};0.167;  24.0;eor\n")
    with zipfile.ZipFile(pfad, "w") as f:
        f.writestr(f"produkt_zehn_min_sd_20260626_20260626_{sid:05d}.txt", "".join(z))
    return pfad


class TestDwdCdc(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_einheit_und_herkunft(self):
        w, h = d.lies(solar_zip(self.d / "a.zip"))
        self.assertEqual(h["station_id"], "01639")
        self.assertEqual(h["zeilen"], 144)
        self.assertEqual(len(h["sha256"]), 64)
        # 6 J/cm² je 10 min = 6e4 J/m² / 600 s = 100 W/m²
        self.assertAlmostEqual(d.stundenwert(w, dt.datetime(2026, 6, 26, 12), "GS_10"), 100.0)

    def test_fenster_stempel_ist_intervallende(self):
        # nur der Stempel 12:30 (Intervall 12:20-12:30) gehört noch zu 12:00, 11:30 (11:20-11:30) nicht mehr
        w, _ = d.lies(solar_zip(self.d / "b.zip", wert=lambda t: 60.0 if t.strftime("%H%M") == "1230" else 0.0))
        self.assertAlmostEqual(d.stundenwert(w, dt.datetime(2026, 6, 26, 12), "GS_10"), 60 / 6 * 1e4 / 600)
        w, _ = d.lies(solar_zip(self.d / "c.zip", wert=lambda t: 60.0 if t.strftime("%H%M") == "1130" else 0.0))
        self.assertAlmostEqual(d.stundenwert(w, dt.datetime(2026, 6, 26, 12), "GS_10"), 0.0)

    def test_fehlwert_bricht_ab(self):
        w, _ = d.lies(solar_zip(self.d / "e.zip", wert=lambda t: -999.0 if t.hour == 12 else 5.0))
        with self.assertRaises(SystemExit):
            d.stundenwert(w, dt.datetime(2026, 6, 26, 12), "GS_10")
        self.assertIsNone(w[dt.datetime(2026, 6, 26, 12)]["GS_10"])

    def test_stations_id_muss_passen(self):
        with self.assertRaises(SystemExit):
            d.lies(solar_zip(self.d / "f.zip", inhalt_sid=4711))

    def test_augenblickswert(self):
        w = {dt.datetime(2026, 6, 26, 12): {"PP_10": 993.1}}
        self.assertEqual(d.stundenwert(w, dt.datetime(2026, 6, 26, 12), "PP_10"), 993.1)


if __name__ == "__main__":
    unittest.main()
