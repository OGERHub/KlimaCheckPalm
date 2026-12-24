"""antrieb_bauen.py: Rezept -> Messreihe mit DWD-Strahlung, Herkunft und sicherem Tausch (ohne INX/SIMX)."""
import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
sys.path.insert(0, str(HIER))
import antrieb_bauen as ab  # noqa: E402
from test_station_antrieb import KOPF  # noqa: E402


def tu_zip(pfad: Path) -> Path:
    import datetime as dt
    t0 = dt.datetime(2026, 6, 25)
    z = ["STATIONS_ID;MESS_DATUM;  QN;PP_10;TT_10;TM5_10;RF_10;TD_10;eor\n"]
    for i in range(24 * 6 * 4):
        t = t0 + dt.timedelta(minutes=10 * i)
        z.append(f"       1639;{t:%Y%m%d%H%M};    3;  990.0;  20.0;  20.0;  50.0;  10.0;eor\n")
    with zipfile.ZipFile(pfad, "w") as f:
        f.writestr("produkt_zehn_min_tu_20260625_20260628_01639.txt", "".join(z))
    return pfad


class TestAntriebBauen(unittest.TestCase):
    def setUp(self):
        import datetime as dt
        self.d = Path(tempfile.mkdtemp())
        st = self.d / "station"; st.mkdir()
        zeilen = {"temp": [], "hum": [], "wind": []}
        t0 = dt.datetime(2026, 6, 26, 0)
        for i in range(24 * 3):
            t = t0 + dt.timedelta(hours=i)
            s = t.strftime("%-d.%-m.%Y %H:%M:%S")
            zeilen["temp"].append(f"{s};{20 + t.hour},0;{s};0;{s};0")
            zeilen["hum"].append(f"{s};60,0;{s};0;{s};0")
            zeilen["wind"].append(f"{s};3,0;{s};0;{s};0")
        for k, z in zeilen.items():
            (st / f"{k}.csv").write_text(KOPF + "\n".join(z) + "\n", encoding="utf-8")
        # Strahlung: 25.06. 23:00 bis 27.06. reicht nicht -> eigene ZIP über drei Tage
        import datetime as dt2
        sz = self.d / "solar.zip"
        t0 = dt2.datetime(2026, 6, 25)
        z = ["STATIONS_ID;MESS_DATUM;  QN;DS_10;GS_10;SD_10;LS_10;eor\n"]
        for i in range(24 * 6 * 4):
            t = t0 + dt2.timedelta(minutes=10 * i)
            g = 6.0 if 4 <= t.hour < 18 else 0.0
            z.append(f"       1639;{t:%Y%m%d%H%M};    3;{g / 3:5.1f};{g:6.1f};0.167;  24.0;eor\n")
        with zipfile.ZipFile(sz, "w") as f:
            f.writestr("produkt_zehn_min_sd_20260625_20260628_01639.txt", "".join(z))
        tu_zip(self.d / "tu.zip")
        self.rezept = self.d / "r.json"
        self.ziel = self.d / "aus"
        self.rezept.write_text(json.dumps({
            "name": "n", "station": str(st), "tage": ["2026-06-26", "2026-06-27"], "ziel": str(self.ziel),
            "station_utc": 2, "richtung": 180,
            "standort": "steinmuehle", "station_lage": {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832},
            "messhoehen_m": {"wind": 8, "t": 2, "rh": 2},
            "dwd": {"station_id": "01639", "breite": 50.6017, "laenge": 8.6439, "abruf": "2026-11-12",
                    "strahlung": str(sz), "druck": str(self.d / "tu.zip")}}), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_fehlende_eingabe_laesst_ziel_unberuehrt(self):
        r = json.loads(self.rezept.read_text())
        r["dwd"]["druck"] = str(self.d / "fehlt.zip")
        self.rezept.write_text(json.dumps(r))
        self.assertEqual(ab.main([str(self.rezept)]), 2)
        self.assertFalse(self.ziel.exists())

    def test_trocken_schreibt_kein_ziel(self):
        self.assertEqual(ab.main([str(self.rezept), "--trocken"]), 0)
        self.assertFalse(self.ziel.exists())

    def test_bauen_strahlung_herkunft_und_sicherung(self):
        self.assertEqual(ab.main([str(self.rezept)]), 0)
        prot = json.loads((self.ziel / "n_protokoll.json").read_text(encoding="utf-8"))
        mittag = next(x for x in prot["stunden"] if x["modellzeit"] == "2026-06-26T12:00:00")
        # 6 J/cm² je 10 min = 100 W/m² global, 2 J/cm² diffus = 33,3 W/m², 24 J/cm² lang = 400 W/m²
        self.assertAlmostEqual(mittag["sw_global"], 100.0, places=0)
        self.assertAlmostEqual(mittag["sw_dif"], 33.3, places=1)
        self.assertAlmostEqual(mittag["lw"], 400.0, places=1)
        self.assertEqual(mittag["p_hpa"], 990.0)
        self.assertEqual(sorted(p.name for p in self.ziel.iterdir()),
                         ["HERKUNFT.md", "eingaben.sha256", "n_antrieb.json", "n_protokoll.json", "rezept.json"])
        h = (self.ziel / "HERKUNFT.md").read_text(encoding="utf-8")
        self.assertIn("Deutscher Wetterdienst", h)
        self.assertIn("sha256", h)
        self.assertIn("Modellzeit fest MEZ (UTC+1)", h)                    # Zeitbezug statt INX
        self.assertIn("Abstand zur Stationslage", h)
        self.assertNotIn("INX-Lage", h)
        self.assertNotIn("## Strahlung", h)                                # ohne Abweichung kein Eintrag
        self.assertIn("sw_dir (horizontal) aus den begrenzten Werten", h)
        self.assertEqual((prot["standort"], prot["messhoehen_m"]["wind"]), ("steinmuehle", 8.0))
        self.assertTrue((self.ziel / "eingaben.sha256").exists())
        self.assertEqual(ab.main([str(self.rezept)]), 0)
        self.assertEqual(len(list((self.d / ".sicherung").iterdir())), 1)


    def test_rezept_ohne_station_utc_oder_richtung_bricht_ab(self):
        """creu 24.12.2026: station_utc und richtung ohne Vorgabe; fehlt eine, Abbruch mit Meldung, Ziel unberührt.
        Mit beiden Angaben steht die Herkunft „--richtung“ im Protokoll."""
        self.assertEqual(ab.main([str(self.rezept)]), 0)
        prot = json.loads((self.ziel / "n_protokoll.json").read_text(encoding="utf-8"))
        self.assertEqual((prot["zeit_station_utc"], prot["richtung"], prot["richtung_herkunft"]), (2.0, 180.0, "--richtung"))
        vorher = sorted(p.name for p in self.ziel.iterdir())
        for feld, option in (("station_utc", "--station-utc"), ("richtung", "--richtung")):
            r = json.loads(self.rezept.read_text())
            r.pop(feld)
            self.rezept.write_text(json.dumps(r))
            with self.assertRaises(SystemExit) as e:
                ab.main([str(self.rezept)])
            self.assertIn(option, str(e.exception.code))
            self.assertEqual(sorted(p.name for p in self.ziel.iterdir()), vorher)
            r[feld] = 2 if feld == "station_utc" else 180
            self.rezept.write_text(json.dumps(r))

    def test_rezept_ohne_inx_und_vorlage_alte_felder_kein_pflicht(self):
        """PFLICHT ohne inx und vorlage; ohne station_lage kein Abstand, die Zeile „Nicht zugeordnet“ steht."""
        self.assertEqual(ab.PFLICHT, ("name", "station", "tage", "ziel"))
        r = json.loads(self.rezept.read_text())
        for k in ("standort", "station_lage", "messhoehen_m"):
            r.pop(k)
        self.rezept.write_text(json.dumps(r))
        self.assertEqual(ab.main([str(self.rezept)]), 0)
        h = (self.ziel / "HERKUNFT.md").read_text(encoding="utf-8")
        self.assertNotIn("Abstand", h)
        self.assertIn("Nicht zugeordnet", h)

if __name__ == "__main__":
    unittest.main()

    def test_strahlung_abweichung_im_stationsweg(self):
        """Nachtrag Block C (creu 24.12.2026): HERKUNFT.md des Stationswegs nennt Abweichungen der Strahlung mit derselben
        Kernfunktion (antrieb.strahlung_pruefen), Einstufung mit der projizierten Stationslage (EPSG:25832 → WGS84)."""
        import datetime as dt
        t0 = dt.datetime(2026, 6, 25)
        z = ["STATIONS_ID;MESS_DATUM;  QN;DS_10;GS_10;SD_10;LS_10;eor\n"]
        for i in range(24 * 6 * 4):
            t = t0 + dt.timedelta(minutes=10 * i)
            g = 6.0 if 4 <= t.hour < 18 else 0.0
            d = 0.6 if 20 <= t.hour <= 22 else g / 3             # 21 UTC: diffus 10 W/m² über global 0
            if 1 <= t.hour <= 3:                                 # 02 UTC: global −2, diffus −3 W/m²
                g, d = -0.12, -0.18
            z.append(f"       1639;{t:%Y%m%d%H%M};    3;{d:6.2f};{g:6.2f};0.167;  24.0;eor\n")
        with zipfile.ZipFile(self.d / "solar.zip", "w") as f:
            f.writestr("produkt_zehn_min_sd_20260625_20260628_01639.txt", "".join(z))
        self.assertEqual(ab.main([str(self.rezept)]), 0)
        h = (self.ziel / "HERKUNFT.md").read_text(encoding="utf-8")
        self.assertIn("## Strahlung", h)
        self.assertRegex(h, r"Diffus über global: [0-9]+ minimal, [1-9][0-9]* groß \(größte Differenz 10,0 W/m²; UTC ")
        prot = json.loads((self.ziel / "n_protokoll.json").read_text(encoding="utf-8"))
        nacht = next(x for x in prot["stunden"] if x["utc"] == "2026-06-26T02:00:00")
        self.assertEqual((nacht["sw_global"], nacht["sw_dif"], nacht["sw_dir"]), (-2.0, -3.0, 0.0))   # nicht 1
        self.assertIn("eigene Annahme", h)

