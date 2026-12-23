"""reihe_bauen.py: TRY und eigene CSV → Messreihe (Format von antrieb_bauen.py), Zeitbezug laut TRY-Handbuch."""
import datetime as dt
import json
import sys
import tempfile
import unittest
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
sys.path.insert(0, str(HIER.parents[2] / "core"))
import reihe_bauen  # noqa: E402
from klimacheck_core.antrieb import reihe_laden  # noqa: E402

KOPF = "Koordinatensystem : Lambert konform konisch\nArt des TRY       : extremer Sommer\n\n RW HW MM DD HH\n***\n"


def try_datei(ordner: Path) -> Path:
    """Synthetisches TRY: t = Stunde HH (also ½ h vor HH), B = 100, D = 50, Wind aus 90° bzw. 180°."""
    zeilen = []
    tag = dt.date(2015, 1, 1)
    for _ in range(365):
        for hh in range(1, 25):
            wr = 90 if hh <= 12 else 180
            zeilen.append(f"3915500 2668500 {tag.month:2d} {tag.day:2d} {hh:2d} {hh:5.1f}  990 {wr:3d}  1.0 2 "
                          f" 8.0  50  100   50 350 -400  0")
        tag += dt.timedelta(days=1)
    f = ordner / "TRY2015_test_Somm.dat"
    f.write_text(KOPF + "\n".join(zeilen) + "\n", encoding="latin-1")
    return f


class TRY(unittest.TestCase):
    def test_zeitbezug_und_format(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = try_datei(t)
            ziel = t / "klima" / "try_test"
            reihe_bauen.main(["try", str(f), "--von", "07-08", "--bis", "07-09", "--ziel", str(ziel)])
            p = json.loads((ziel / "try_test_protokoll.json").read_text())
            s = {x["modellzeit"]: x for x in p["stunden"]}
            self.assertEqual(s["2015-07-08T12:00:00"]["t_c"], 12.5)        # Mittel der Zeilen 12 und 13
            self.assertEqual(s["2015-07-08T12:00:00"]["utc"], "2015-07-08T11:00:00")
            self.assertEqual(s["2015-07-08T12:00:00"]["sw_global"], 150.0)
            self.assertEqual(s["2015-07-08T12:00:00"]["wind"], 1.0)          # wie gemessen (DECISIONS W1)
            self.assertEqual(s["2015-07-08T12:00:00"]["wind_gemessen"], 1.0)
            self.assertEqual(p["tage"], ["2015-07-08", "2015-07-09"])
            self.assertEqual(p["richtung"], 131.2)     # MEZ 5–12 Uhr aus 90°, 13–19 Uhr aus 180°: atan2(8, -7)
            self.assertTrue((ziel / "HERKUNFT.md").exists())
            r = reihe_laden(ziel / "try_test_protokoll.json")             # liest PALM-Seite
            self.assertEqual(len(r.zeiten), len(p["stunden"]))
            with self.assertRaises(SystemExit):                             # Ziel nicht leer
                reihe_bauen.main(["try", str(f), "--von", "07-08", "--bis", "07-09", "--ziel", str(ziel)])
            reihe_bauen.main(["try", str(f), "--von", "07-08", "--bis", "07-09", "--ziel", str(ziel), "--ersetzen",
                              "--richtung", "200"])
            self.assertEqual(json.loads((ziel / "try_test_protokoll.json").read_text())["richtung"], 200.0)

    def test_gesamtreihe_und_ausschnitt(self):
        """--ganz: ganzes Jahr; der Ausschnitt eines Falls gleicht der für diesen Tag gebauten Reihe."""
        from klimacheck_core.antrieb import reihe_ausschnitt
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = try_datei(t)
            reihe_bauen.main(["try", str(f), "--ganz", "--ziel", str(t / "ganz")])
            g = json.loads((t / "ganz" / "ganz_protokoll.json").read_text())
            self.assertTrue(g["gesamt"])
            self.assertEqual(len(g["stunden"]), 365 * 24)
            self.assertEqual((g["tage"][0], g["tage"][-1]), ("2015-01-03", "2015-12-30"))   # TRY beginnt 01.01. 1 Uhr MEZ
            reihe_bauen.main(["try", str(f), "--von", "07-08", "--bis", "07-08", "--ziel", str(t / "tag")])
            e = json.loads((t / "tag" / "tag_protokoll.json").read_text())
            a = reihe_ausschnitt(g, "2015-07-08")
            self.assertEqual(a["stunden"][1:], e["stunden"])                 # eine Stunde mehr: Lauf ab 0 Uhr MESZ, Vorlauf 24 h
            self.assertEqual(a["stunden"][0]["utc"], "2015-07-06T22:00:00")
            self.assertEqual(reihe_ausschnitt(g, "2015-07-08", vorlaufdauer_h=72)["stunden"][0]["utc"], "2015-07-04T22:00:00")
            self.assertEqual((a["richtung"], a["tage"], a["gesamt"]), (e["richtung"], e["tage"], False))
            self.assertNotIn("wind_min", g)                                  # keine Anhebung in der Reihe (W1)
            self.assertNotIn("wind_angehoben", g)
            self.assertTrue(all(h["wind"] == h["wind_gemessen"] for h in g["stunden"]))
            still = reihe_ausschnitt(g, "2015-07-08", wind_min=0.0)
            self.assertEqual({h["wind"] for h in still["stunden"]}, {1.0})
            self.assertEqual(still["wind_angehoben"], 0)
            ofl = reihe_ausschnitt(g, "2015-07-08", 0.5, "vorgabe_rechenart")
            self.assertEqual({h["wind"] for h in ofl["stunden"]}, {1.0})
            rans = reihe_ausschnitt(g, "2015-07-08", 2.0, "vorgabe_rechenart")
            self.assertEqual(({h["wind"] for h in rans["stunden"]}, rans["wind_angehoben"], rans["wind_min_herkunft"]),
                             ({2.0}, len(rans["stunden"]), "vorgabe_rechenart"))
            jan = reihe_ausschnitt(g, "2015-01-01")["stunden"]              # Dezember davorgehängt (synthetisches Jahr)
            self.assertEqual((jan[0]["utc"], jan[-1]["utc"], len(jan)), ("2014-12-30T22:00:00", "2015-01-02T00:00:00", 51))
            self.assertEqual(jan[0]["t_c"], g["stunden"][-26]["t_c"])
            with self.assertRaises(ValueError):                             # nur TRY ist ein Kreisjahr
                reihe_ausschnitt({**g, "quelle": {"art": "CSV"}}, "2015-01-01")
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["try", str(f), "--ganz", "--von", "07-08", "--ziel", str(t / "x")])



class CSV(unittest.TestCase):
    def schreiben(self, t: Path, herkunft=True) -> Path:
        z = ["zeit_utc,t_c,rh,wind,richtung,p_hpa,sw_global,sw_dif,lw"]
        start = dt.datetime(2026, 6, 25, 0)
        for h in range(96):
            z.append(f"{(start + dt.timedelta(hours=h)).isoformat()},{20 + h % 24 / 2},60,3,270,1000,100,40,350")
        f = t / "roh" / "reihe.csv"
        f.parent.mkdir()
        f.write_text("\n".join(z) + "\n", encoding="utf-8")
        if herkunft:
            (f.parent / "HERKUNFT.md").write_text("Ecowitt GW2000, Dach, 8 m; Export 15.11.2026; Lizenz: eigene Daten\n")
        return f

    def test_csv_mit_herkunft(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = self.schreiben(t)
            ziel = t / "klima" / "eigen"
            reihe_bauen.main(["csv", str(f), "--ziel", str(ziel)])
            p = json.loads((ziel / "eigen_protokoll.json").read_text())
            self.assertEqual(p["richtung"], 270.0)
            self.assertIn("Ecowitt", (ziel / "HERKUNFT.md").read_text())
            self.assertEqual(len(reihe_laden(ziel / "eigen_protokoll.json").zeiten), 96)

    def test_csv_ohne_herkunft_abgelehnt(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = self.schreiben(t, herkunft=False)
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "x")])


if __name__ == "__main__":
    unittest.main()
