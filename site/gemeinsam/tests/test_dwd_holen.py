"""dwd_holen.py gegen ein nachgebautes CDC-Verzeichnis (kein Netz).

Fremde Bezüge: Verzeichnisaufbau, Dateinamen und Stationsliste wie auf opendata.dwd.de
(10_minutes/<produkt>/{recent,historical}/, *_<SID>_akt.zip, *Beschreibung_Stationen.txt),
Abruf 12.11.2026 (<KC_DATEN>/gemeinsam/dwd/01639/herkunft.json)."""
import datetime as dt
import io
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
import dwd_holen as dh  # noqa: E402
from test_station_antrieb import KOPF  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

B = dh.BASIS
LISTE = ("Stations_id von_datum bis_datum Stationshoehe geoBreite geoLaenge Stationsname Bundesland Abgabe\n"
         "----------- --------- --------- ------------- --------- --------- ------- ------- ------\n"
         "01111 19961010 20260101            300     50.7600    8.7500 Nah aber zu kurz            Hessen   Frei\n"
         "01639 19961010 20261112            203     50.6017    8.6439 Gießen/Wettenberg           Hessen   Frei\n"
         "09999 19961010 20261112             10     53.5000   10.0000 Weit weg                    Hamburg  Frei\n")


def produkt_zip(kurz: str, kopf: str, zeile) -> bytes:
    t0 = dt.datetime(2026, 6, 24)
    z = [kopf]
    for i in range(24 * 6 * 6):
        t = t0 + dt.timedelta(minutes=10 * i)
        z.append(zeile(t))
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as f:
        f.writestr(f"produkt_zehn_min_{kurz}_20250511_20261111_01639.txt", "".join(z))
    return b.getvalue()


def baum() -> dict:
    sd = produkt_zip("sd", "STATIONS_ID;MESS_DATUM;  QN;DS_10;GS_10;SD_10;LS_10;eor\n",
                     lambda t: f"       1639;{t:%Y%m%d%H%M};    3;  2.0;  {6.0 if 4 <= t.hour < 18 else 0.0:4.1f};0.167;  24.0;eor\n")
    tu = produkt_zip("tu", "STATIONS_ID;MESS_DATUM;  QN;PP_10;TT_10;TM5_10;RF_10;TD_10;eor\n",
                     lambda t: f"       1639;{t:%Y%m%d%H%M};    3;  990.0;  20.0;  20.0;  50.0;  10.0;eor\n")
    def html(*n):
        return "".join(f'<a href="{x}">{x}</a>' for x in ("../",) + n).encode()
    lst = LISTE.encode("latin-1")
    return {
        B + "solar/": html("historical/", "recent/", "DESCRIPTION_obsgermany_climate_10min_solar_en.pdf"),
        B + "solar/DESCRIPTION_obsgermany_climate_10min_solar_en.pdf": b"%PDF solar",
        B + "solar/recent/": html("10minutenwerte_SOLAR_01639_akt.zip", "10minutenwerte_SOLAR_09999_akt.zip",
                                  "zehn_min_sd_Beschreibung_Stationen.txt"),
        B + "solar/recent/zehn_min_sd_Beschreibung_Stationen.txt": lst,
        B + "solar/recent/10minutenwerte_SOLAR_01639_akt.zip": sd,
        B + "solar/historical/": html(),
        B + "air_temperature/": html("historical/", "recent/", "DESCRIPTION_obsgermany_climate_10min_air_temperature_en.pdf"),
        B + "air_temperature/DESCRIPTION_obsgermany_climate_10min_air_temperature_en.pdf": b"%PDF tu",
        B + "air_temperature/recent/": html("10minutenwerte_TU_01639_akt.zip", "zehn_min_tu_Beschreibung_Stationen.txt"),
        B + "air_temperature/recent/zehn_min_tu_Beschreibung_Stationen.txt": lst,
        B + "air_temperature/recent/10minutenwerte_TU_01639_akt.zip": tu,
        B + "air_temperature/historical/": html(),
    }


class TestDwdHolen(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.b = baum()
        self.abgerufen = []

        def holer(url):
            self.abgerufen.append(url)
            return self.b[url], {"last_modified": "Thu, 12 Nov 2026 01:20:01 GMT", "status": 200}
        self.holer = holer

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_naechste_station_mit_zeitraum(self):
        h = dh.holen((50.77, 8.76), dt.date(2026, 6, 25), dt.date(2026, 6, 27), self.d, holer=self.holer)
        self.assertEqual(h["station_id"], "01639")            # 01111 liegt näher, endet aber 2026-01-01
        self.assertAlmostEqual(h["abstand_km"], 20.4, places=1)
        o = self.d / "01639"
        for n in ("10minutenwerte_SOLAR_01639_akt.zip", "10minutenwerte_TU_01639_akt.zip", "herkunft.json",
                  "HERKUNFT.md", "DESCRIPTION_obsgermany_climate_10min_solar_en.pdf",
                  "solar_recent_zehn_min_sd_Beschreibung_Stationen.txt"):
            self.assertTrue((o / n).exists(), n)
        j = json.loads((o / "herkunft.json").read_text(encoding="utf-8"))
        self.assertEqual(j["zips"]["solar"], ["10minutenwerte_SOLAR_01639_akt.zip"])
        self.assertEqual(len(j["dateien"]["10minutenwerte_TU_01639_akt.zip"]["sha256"]), 64)
        self.assertIn("CC BY 4.0", j["lizenz"])
        self.assertNotIn(B + "solar/recent/10minutenwerte_SOLAR_09999_akt.zip", self.abgerufen)

    def test_zweiter_abruf_meldet_unveraendert(self):
        dh.holen((50.77, 8.76), dt.date(2026, 6, 25), dt.date(2026, 6, 27), self.d, holer=self.holer)
        h = dh.holen((50.77, 8.76), dt.date(2026, 6, 25), dt.date(2026, 6, 27), self.d, holer=self.holer)
        self.assertEqual(h["dateien"]["10minutenwerte_SOLAR_01639_akt.zip"]["vorher"], "unverändert")

    def test_kein_kandidat(self):
        with self.assertRaises(SystemExit):
            dh.holen((50.77, 8.76), dt.date(2027, 1, 1), dt.date(2027, 1, 2), self.d, holer=self.holer)

    def test_antrieb_bauen_mit_holen(self):
        st = self.d / "station"; st.mkdir()
        z = {"temp": [], "hum": [], "wind": []}
        for i in range(24 * 3):
            t = dt.datetime(2026, 6, 26) + dt.timedelta(hours=i)
            s = t.strftime("%-d.%-m.%Y %H:%M:%S")
            z["temp"].append(f"{s};25,0;{s};0;{s};0"); z["hum"].append(f"{s};60,0;{s};0;{s};0")
            z["wind"].append(f"{s};3,0;{s};0;{s};0")
        for k, v in z.items():
            (st / f"{k}.csv").write_text(KOPF + "\n".join(v) + "\n", encoding="utf-8")
        rez = self.d / "r.json"
        rez.write_text(json.dumps({"name": "n", "station": str(st), "tage": ["2026-06-26", "2026-06-27"],
                                   "station_lage": {"breite": 50.77, "laenge": 8.76}, "standort": "x",
                                   "ziel": str(self.d / "aus"), "dwd": {"ordner": str(self.d / "dwd")},
                                   "station_utc": 2, "richtung": 180}))
        self.assertEqual(ab.main([str(rez), "--holen"], holer=self.holer), 0)
        prot = json.loads((self.d / "aus" / "n_protokoll.json").read_text(encoding="utf-8"))
        m = next(x for x in prot["stunden"] if x["modellzeit"] == "2026-06-26T12:00:00")
        self.assertAlmostEqual(m["sw_global"], 100.0, places=0)
        self.assertEqual(m["p_hpa"], 990.0)
        self.assertIn("01639", (self.d / "aus" / "HERKUNFT.md").read_text(encoding="utf-8"))
        # ohne --holen: liest die vorhandene herkunft.json
        self.assertEqual(ab.main([str(rez)]), 0)


    def test_rezept_lage_aus_station_lage(self):
        """Projektleiter 22.12.2026: --rezept nimmt die Lage aus station_lage (WGS84 oder Rechts-/Hochwert mit EPSG),
        ohne station_lage Abbruch mit Meldung."""
        from klimacheck_core.standort import nach_wgs84
        rez = self.d / "r.json"
        basis = {"name": "n", "station": "st", "tage": ["2026-06-26", "2026-06-27"], "ziel": "aus",
                 "dwd": {"ordner": str(self.d / "dwd")}}
        rez.write_text(json.dumps({**basis, "station_lage": {"breite": 50.77, "laenge": 8.76}}))
        lage, von, bis, ziel, _, _ = dh.aus_rezept(rez)
        self.assertEqual((lage, von, bis, ziel), ((50.77, 8.76), dt.date(2026, 6, 25), dt.date(2026, 6, 27),
                                                  self.d / "dwd"))
        utm = {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832}
        rez.write_text(json.dumps({**basis, "station_lage": utm}))
        self.assertEqual(dh.aus_rezept(rez)[0], nach_wgs84(482950.78, 5624263.05, 25832))
        rez.write_text(json.dumps({**basis, "inx": "alt.inx"}))                 # INX wird nicht mehr gelesen
        with self.assertRaises(Meldung) as m:
            dh.main(["--rezept", str(rez)], holer=self.holer)
        self.assertEqual(m.exception.code, "msg.forcing.dwd_recipe_location_required")
        self.assertEqual(self.abgerufen, [])

if __name__ == "__main__":
    unittest.main()
