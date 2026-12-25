"""reihe_bauen.py: TRY und eigene CSV → Messreihe (Format von antrieb_bauen.py), Zeitbezug laut TRY-Handbuch."""
import datetime as dt
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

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
        from functools import partial
        from klimacheck_core.antrieb import reihe_ausschnitt as _ausschnitt, richtung_des_falls
        # Sommer UTC+2 (MESZ); der Versatz ist Pflicht (Ortszeit, creu 24.12.2026), im Januar UTC+1 (MEZ)
        reihe_ausschnitt = partial(_ausschnitt, utc_versatz=2)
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
            self.assertEqual((richtung_des_falls(a, "2015-07-08", 2)["richtung"], a["tage"], a["gesamt"]),
                             (e["richtung"], e["tage"], False))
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
            jan = _ausschnitt(g, "2015-01-01", utc_versatz=1)["stunden"]   # Dezember davorgehängt (synthetisches Jahr)
            self.assertEqual((jan[0]["utc"], jan[-1]["utc"], len(jan)), ("2014-12-30T23:00:00", "2015-01-02T00:00:00", 50))
            self.assertEqual(jan[0]["t_c"], g["stunden"][-25]["t_c"])
            with self.assertRaises(Exception):                              # ohne Versatz keine Vorgabe 2
                _ausschnitt(g, "2015-07-08")
            with self.assertRaises(ValueError):                             # nur TRY ist ein Kreisjahr
                reihe_ausschnitt({**g, "quelle": {"art": "CSV"}}, "2015-01-01")
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["try", str(f), "--ganz", "--von", "07-08", "--ziel", str(t / "x")])


    def test_periode_kommandozeile_und_ersetzen_behaelt_merker(self):
        """Block C (creu 24.12.2026), Falltabelle Zeile 10: Periodenmerker in <name>_perioden.json neben dem Protokoll;
        das Protokoll bleibt bytegleich; --ersetzen überschreibt Protokoll und HERKUNFT.md und lässt die Merker stehen."""
        from klimacheck_core import perioden
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"KC_DATEN": t}):
            t = Path(t)
            f = try_datei(t)
            ziel = t / "ganz"
            reihe_bauen.main(["try", str(f), "--ganz", "--ziel", str(ziel)])
            prot = ziel / "ganz_protokoll.json"
            vorher = prot.read_bytes()
            reihe_bauen.main(["periode", str(prot), "--name", "Hitze", "--von", "2015-07-08", "--bis", "2015-07-10",
                              "--bemerkung", "TRY2015"])
            reihe_bauen.main(["periode", str(prot), "--name", "Spitze", "--von", "2015-07-19", "--bis", "2015-07-21"])
            self.assertEqual(prot.read_bytes(), vorher)
            self.assertEqual([m["name"] for m in perioden.lesen(prot)], ["Hitze", "Spitze"])
            merker = perioden.pfad(prot).read_bytes()
            with self.assertRaises(SystemExit):                             # Name je Reihe eindeutig
                reihe_bauen.main(["periode", str(prot), "--name", "Hitze", "--von", "2015-07-01", "--bis", "2015-07-02"])
            with self.assertRaises(SystemExit):                             # nur nutzbare Tage
                reihe_bauen.main(["periode", str(prot), "--name", "Neujahr", "--von", "2015-01-01", "--bis", "2015-01-02"])
            from klimacheck_core import reihe_tags                          # Tags (Teil 3 A) bleiben ebenso
            reihe_tags.setzen(prot, "TRY, Hitze", t)
            tags = reihe_tags.pfad(prot).read_bytes()
            reihe_bauen.main(["try", str(f), "--ganz", "--ziel", str(ziel), "--ersetzen"])
            self.assertEqual(perioden.pfad(prot).read_bytes(), merker)      # Merker bleiben
            self.assertEqual(reihe_tags.pfad(prot).read_bytes(), tags)
            self.assertEqual(prot.read_bytes(), vorher)
            reihe_bauen.main(["periode", str(prot), "--entfernen", "Hitze"])
            self.assertEqual([m["name"] for m in perioden.lesen(prot)], ["Spitze"])
            (ziel / "fremd.txt").write_text("x")                            # fremde Datei: --ersetzen lehnt ab
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["try", str(f), "--ganz", "--ziel", str(ziel), "--ersetzen"])
            tag = t / "tag"
            reihe_bauen.main(["try", str(f), "--von", "07-08", "--bis", "07-09", "--ziel", str(tag)])
            with self.assertRaises(SystemExit):                             # Merker nur in Gesamtreihen
                reihe_bauen.main(["periode", str(tag / "tag_protokoll.json"), "--name", "x", "--von", "2015-07-08",
                                  "--bis", "2015-07-08"])

    def test_kommandozeile_wie_kernmodul_und_annahmen(self):
        """Falltabelle Zeile 11 (Teil): reihe_bauen.py try --ganz schreibt genau das Protokoll von
        klimacheck_core.reihen_import.try_reihe (eine Fassung der Rechenregeln); Satz zur Richtung nach W2."""
        from klimacheck_core import reihen_import as ri
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = try_datei(t)
            reihe_bauen.main(["try", str(f), "--ganz", "--ziel", str(t / "ganz")])
            prot, herkunft = ri.try_reihe(f, "ganz", t / "ganz", ganz=True)
            self.assertEqual((t / "ganz" / "ganz_protokoll.json").read_text(), ri.protokoll_text(prot))
            h = (t / "ganz" / "HERKUNFT.md").read_text()
            self.assertIn("LES rechnet mit der Richtung je Stunde; Oberflächenmodus und RANS rechnen mit fester Richtung", h)
            self.assertNotIn("PALM rechnet heute mit fester Richtung", h)
            # Gesamtreihe: jeder Fall mittelt die feste Richtung für seinen Tag neu (Korrektur creu 24.12.2026)
            self.assertIn("Die feste Richtung mittelt jeder Fall für seinen Tag neu", h)
            self.assertIn("(Vektormittel über alle Tage) ist nur eine Übersicht", h)
            prot, herkunft = ri.try_reihe(f, "fest", t / "fest", ganz=True, richtung=180.0)
            self.assertIn("Die feste Richtung ist vorgegeben (--richtung): 180.0° in jedem Fall.", herkunft)
            prot, herkunft = ri.try_reihe(f, "tag", t / "tag", von="07-08", bis="07-09")
            self.assertNotIn("nur eine Übersicht", herkunft)

    def test_fenster_eine_stunde_frueher(self):
        """tage_mit_fenster: Vortag 0 Uhr MEZ minus 1 h bis Folgetag 1 Uhr MEZ (51 Stunden), passend zu
        antrieb.reihe_ausschnitt bei 24 h Vorlauf im Sommer; TRY bleibt 03.01. bis 30.12. (Test oben)."""
        t0 = dt.datetime(2026, 6, 26, 0)                                    # MEZ
        st = [{"mez": t0 + dt.timedelta(hours=h)} for h in range(4 * 24)]
        self.assertEqual(reihe_bauen.tage_mit_fenster(st)[0], dt.date(2026, 6, 28))
        st = [{"mez": t0 - dt.timedelta(hours=1)}] + st
        self.assertEqual(reihe_bauen.tage_mit_fenster(st)[0], dt.date(2026, 6, 27))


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

    def test_csv_strahlung_ohne_lage_und_mit_lage(self):
        """Korrektur creu 24.12.2026: -4 angenommen, Messwert im Protokoll, sw_dir ≥ 0; ohne Zuordnung nur Anzahl und
        größte Abweichung („ohne Lage nicht möglich“), mit Lage die Einstufung; Ausgabe und HERKUNFT.md gleich."""
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = self.schreiben(t)
            z = f.read_text().splitlines()
            z[3] = z[3].replace(",100,40,350", ",-4,-1,350")              # 02:00 UTC, Nacht
            z[13] = z[13].replace(",100,40,350", ",100,180,350")          # 12:00 UTC, diffus 80 W/m² über global
            f.write_text("\n".join(z) + "\n")
            aus = io.StringIO()
            with contextlib.redirect_stdout(aus):
                reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "ohne")])
            h = (t / "klima" / "ohne" / "HERKUNFT.md").read_text()
            for text in (aus.getvalue(), h):
                self.assertIn("negative Werte (global und diffus): 2", text)        # mit 0 eingestuft (Nachtrag)
                self.assertIn("Diffus über global: 1 Stunden, größte Differenz 80,0 W/m²; Einstufung ohne Lage nicht möglich.", text)
            p = json.loads((t / "klima" / "ohne" / "ohne_protokoll.json").read_text())
            self.assertEqual([(s["sw_global"], s["sw_dif"], s["sw_dir"]) for s in p["stunden"] if s["utc"] in
                              ("2026-06-25T02:00:00", "2026-06-25T12:00:00")], [(-4.0, -1.0, 0.0), (100.0, 180.0, 0.0)])
            r = reihe_laden(t / "klima" / "ohne" / "ohne_protokoll.json")
            self.assertTrue(((r.sw >= 0) & (r.sw_dif >= 0) & (r.sw_dif <= r.sw)).all())
            # Abschlusskorrektur 3: nachträgliche Zuordnung stuft mit der neuen Lage ein und vermerkt die Ersetzung
            from klimacheck_core import messreihe
            prot = t / "klima" / "ohne" / "ohne_protokoll.json"
            zu = {"standort": "hof", "station_lage": {"breite": 50.81, "laenge": 8.77},
                  "zelle_3034": {"rechtswert": 1, "hochwert": 2}, "messhoehen_m": {"wind": 10.0}}
            messreihe.zuordnen(prot, zu, "Test", t)
            h = (t / "klima" / "ohne" / "HERKUNFT.md").read_text()
            teil = h.split("## Strahlung (nach Zuordnung)", 1)[1]
            self.assertIn("ersetzt die frühere Angabe zur Strahlung", teil)
            self.assertIn("Diffus über global: 0 minimal, 1 groß (größte Differenz 80,0 W/m²; UTC 2026-06-25T12:00:00).", teil)
            self.assertIn("ohne Lage nicht möglich", h.split("## Strahlung (nach Zuordnung)", 1)[0])   # alte Angabe bleibt stehen
            (t / "glatt").mkdir()                                          # ohne begrenzte Stunden kein Eintrag
            g = self.schreiben(t / "glatt")
            reihe_bauen.main(["csv", str(g), "--ziel", str(t / "klima" / "glatt")])
            messreihe.zuordnen(t / "klima" / "glatt" / "glatt_protokoll.json", zu, "Test", t)
            self.assertNotIn("## Strahlung", (t / "klima" / "glatt" / "HERKUNFT.md").read_text())
            reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "mit"), "--standort", "hof",
                              "--lage-wgs84", "50.81", "8.77"])
            h = (t / "klima" / "mit" / "HERKUNFT.md").read_text()
            self.assertIn("Diffus über global: 0 minimal, 1 groß (größte Differenz 80,0 W/m²; UTC 2026-06-25T12:00:00).", h)
            reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "proj"), "--standort", "hof",    # projizierte Lage
                              "--lage", "482950.78", "5624263.05", "--epsg", "25832"])
            self.assertIn("Diffus über global: 0 minimal, 1 groß (größte Differenz 80,0 W/m²; UTC 2026-06-25T12:00:00).",
                          (t / "klima" / "proj" / "HERKUNFT.md").read_text())
            z[3] = z[3].replace(",-4,-1,350", ",-4.1,-1,350")
            f.write_text("\n".join(z) + "\n")
            with self.assertRaises(SystemExit) as e:
                reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "zu_tief")])
            self.assertIn("Zeile 4", str(e.exception))

    def test_csv_pruefung_mit_zeile(self):
        """Dieselbe Prüfung wie der Upload (klimacheck_core.reihen_import.csv_stunden): Meldung mit Zeilennummer."""
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = self.schreiben(t)
            z = f.read_text().splitlines()
            f.write_text("\n".join(z[:10] + z[11:]) + "\n")
            with self.assertRaises(SystemExit) as e:
                reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "x")])
            self.assertIn("Zeile 11", str(e.exception))
            self.assertFalse((t / "klima" / "x").exists())

    def test_csv_ohne_herkunft_abgelehnt(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            f = self.schreiben(t, herkunft=False)
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["csv", str(f), "--ziel", str(t / "klima" / "x")])


if __name__ == "__main__":
    unittest.main()
