"""Datenbezug (Projektleiter 22.12.2026): reihe_bauen.py hostrada, csv mit Zuordnung, zuordnen, hostrada_holen.py
(nur --trocken). Synthetische HOSTRADA-Dateien, kein Netz."""
import datetime as dt
import json
import math
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
sys.path.insert(0, str(HIER.parents[2] / "core"))
sys.path.insert(0, str(HIER.parents[2] / "core" / "tests"))
import hostrada_holen  # noqa: E402
import reihe_bauen  # noqa: E402
from hostrada_testdaten import monat_schreiben  # noqa: E402
from klimacheck_core import hostrada  # noqa: E402
from klimacheck_core.antrieb import reihe_laden  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

LIEBIG = (3916500, 2672500)
WERTE = {"tas": lambda z, ix, iy: 20.0 + z.hour / 2, "hurs": lambda z, ix, iy: 55.0,
         "sfcWind": lambda z, ix, iy: 1.5 + (z.hour % 3), "sfcWind_direction": lambda z, ix, iy: 360 if z.hour < 12 else 180,
         "ps": lambda z, ix, iy: 990 + iy, "tdew": lambda z, ix, iy: 10.0, "clt": lambda z, ix, iy: 4,
         "rsds": lambda z, ix, iy: max(0.0, 100.0 * (z.hour - 5)) if z.hour <= 18 else 0.0}


# Direktanteil je Sonnenhöhenklasse (< 10°, 10–30°, ≥ 30°) in der klassierten TRY: B, D
KLASSEN_BD = ((20, 80), (50, 50), (80, 20))


def try_der_zelle(daten: Path, klassiert: bool = False) -> Path:
    """TRY2015 Jahr der Zelle Liebig, N = 4 in allen Stunden, B = 100, D = 50 → Direktanteil 2/3; klassiert: B und D
    nach der Sonnenhöhe in der Mitte der Vorstunde an der Zellmitte (KLASSEN_BD), wie hostrada.direktanteil_tabelle."""
    from klimacheck_core.antrieb import sonnenhoehe
    from klimacheck_core.standort import nach_wgs84
    breite, laenge = nach_wgs84(*LIEBIG, 3034)
    k = daten / "gemeinsam" / "klima" / "try" / "508068087732"
    k.mkdir(parents=True)
    z = ["Rechtswert        : 3916500 Meter", "Hochwert          : 2672500 Meter", "***"]
    tag = dt.date(2015, 1, 1)
    for n in range(365):
        for hh in range(1, 25):
            b, d = 100, 50
            if klassiert:
                h = sonnenhoehe(breite, laenge, n + 1, ((hh - 1.5) * 3600.0) % 86400.0)
                b, d = KLASSEN_BD[int(np.searchsorted((10.0, 30.0), h, side="right"))]
            z.append(f"3916500 2672500 {tag.month} {tag.day} {hh} 20.0 990 180 2.0 4 8.0 60 {b} {d} 350 -400 1")
        tag += dt.timedelta(days=1)
    p = k / "TRY2015_508068087732_Jahr.dat"
    p.write_text("\n".join(z) + "\n", encoding="latin-1")
    return p


class Hostrada(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.daten = Path(self.tmp.name) / "daten"
        for var, f in WERTE.items():
            monat_schreiben(self.daten, var, 2026, 6, f)
        try_der_zelle(self.daten, klassiert=self._testMethodName == "test_standardweg_n_sonnenhoehe")
        self.beschreibungen()
        self.env = mock.patch.dict(os.environ, {"KC_DATEN": str(self.daten)})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        self.tmp.cleanup()

    def beschreibungen(self):
        """Datensatzbeschreibungen (Platzhalterinhalt) mit SHA-256 in SHA256SUMS, wie im Archiv."""
        import hashlib
        w = hostrada.wurzel(self.daten)
        zeilen = []
        for n in hostrada.BESCHREIBUNGEN:
            (w / n).write_bytes(b"%PDF-Platzhalter " + n.encode())
            zeilen.append(f"{hashlib.sha256((w / n).read_bytes()).hexdigest()}  ./{n}")
        (w / "SHA256SUMS").write_text("\n".join(zeilen) + "\n")

    def bauen(self, *weiter, ziel="h"):
        ziel = Path(self.tmp.name) / ziel
        reihe_bauen.main(["hostrada", "--zelle", *map(str, LIEBIG), "--von", "2026-06-10", "--bis", "2026-06-10",
                          "--direktanteil", "n", "--ziel", str(ziel), *weiter])
        return ziel, json.loads((ziel / f"{ziel.name}_protokoll.json").read_text())

    def test_reihe_strahlung_und_herkunft(self):
        ziel, p = self.bauen()
        st = p["stunden"]
        # 24 h vor dem 10.06. um 0 Uhr MESZ bis zum Folgetag um 1 Uhr MEZ.
        self.assertEqual((st[0]["utc"], st[-1]["utc"], len(st)), ("2026-06-08T22:00:00", "2026-06-11T00:00:00", 51))
        s = next(h for h in st if h["utc"] == "2026-06-10T10:00:00")
        self.assertEqual((s["t_c"], s["rh"], s["p_hpa"]), (25.0, 55.0, 992.0))       # ps in hPa trotz units „Pa“
        # rsds(10) = 500, rsds(11) = 600 → Global um 10 UTC = 550; Diffus = 550·(1 − 2/3)
        self.assertAlmostEqual(s["sw_global"], 550.0, places=6)
        self.assertAlmostEqual(s["sw_dif"], round(550.0 * (1 - round(100 / 150, 4)), 1), places=6)
        self.assertAlmostEqual(s["lw"], round(float(hostrada.gegenstrahlung([25.0], [10.0], [4])[0]), 1), places=6)
        self.assertEqual(s["bedeckung_achtel"], 4)
        self.assertEqual(p["quelle"]["art"], "HOSTRADA")
        self.assertEqual(p["zelle_3034"], {"rechtswert": LIEBIG[0], "hochwert": LIEBIG[1]})
        # Windhöhe 10 m laut Datensatzbeschreibung, ohne --wind-hoehe (Projektleiter 22.12.2026)
        self.assertEqual(p["messhoehen_m"], {"wind": 10.0, "t": 2.0, "rh": 2.0})
        self.assertEqual(p["messhoehen_herkunft"], hostrada.MESSHOEHEN_FUNDSTELLE)
        self.assertEqual(p["direktanteil"]["werte"], {"4": round(100 / 150, 4)})
        h = (ziel / "HERKUNFT.md").read_text()
        for teil in (hostrada.ZITIERWEISE, "GeoNutzV", "Vorgängerraster 1995–2012", "tas_1hr_HOSTRADA-v1-0_BE_gn_2026060100",
                     "time_bnds der Datei [t, t+1 h) falsch", "Flerchinger", "at 10m height",
                     "DESCRIPTION_gridsgermany_hourly_hostrada_en.pdf"):
            self.assertIn(teil, h)
        r = reihe_laden(ziel / "h_protokoll.json")
        beginn = dt.datetime(2026, 6, 10) - dt.timedelta(hours=2)
        self.assertEqual(r.index(beginn - dt.timedelta(hours=24)), 0)
        self.assertIn("2026-06-08 22:00 bis 2026-06-11 00:00 UTC", h)
        self.assertEqual(r.wind_hoehe_m, 10.0)

    def test_monat_fehlt_bricht_ab(self):
        with self.assertRaises(Meldung) as m:
            reihe_bauen.main(["hostrada", "--zelle", *map(str, LIEBIG), "--von", "2026-06-30", "--bis", "2026-06-30",
                              "--wind-hoehe", "10", "--direktanteil", "n", "--ziel", str(Path(self.tmp.name) / "x")])
        self.assertEqual((m.exception.code, m.exception.params["month"]), ("msg.forcing.hostrada_month_missing", "2026-07"))

    def test_vorgaben_und_ueberschreiben(self):
        """Ohne Angaben: Direktanteil n_sonnenhoehe, Wind 10 m; --wind-hoehe und --direktanteil n überschreiben,
        --wind-hoehe geprüft wie die Messhöhen eigener Reihen (über 0 bis 200 m, endlich)."""
        self.assertEqual(hostrada.DIREKTANTEIL_VORGABE, "n_sonnenhoehe")
        ziel, p = self.bauen("--wind-hoehe", "12", ziel="u")
        self.assertEqual((p["messhoehen_m"]["wind"], p["messhoehen_herkunft"]), (12.0, "überschrieben mit --wind-hoehe"))
        self.assertIn("Auflösung n", p["strahlung_ableitung"]["sw_dif"])
        for falsch in ("0", "-3", "inf", "nan", "250"):
            with self.subTest(wind_hoehe=falsch), self.assertRaises(Meldung) as m:
                self.bauen("--wind-hoehe", falsch, ziel="f")
            self.assertEqual(m.exception.code, "msg.forcing.measurement_height_invalid")
        with self.assertRaises(SystemExit):
            reihe_bauen.main(["hostrada", "--zelle", *map(str, LIEBIG), "--von", "2026-06-10", "--bis", "2026-06-10",
                              "--direktanteil", "monat", "--ziel", str(Path(self.tmp.name) / "w")])

    def test_standardweg_n_sonnenhoehe(self):
        """Korrektur 22.12.2026 (D3): ohne --direktanteil die Klassen N × Sonnenhöhe aus der TRY der Zelle; jede
        Stunde mit Globalstrahlung bekommt den Anteil ihrer Sonnenhöhenklasse (Sonnenhöhe zur vollen UTC-Stunde)."""
        from klimacheck_core.antrieb import sonnenhoehe
        from klimacheck_core.standort import nach_wgs84
        # Globalstrahlung auch bei tiefer Sonne (03–20 UTC), damit alle drei Sonnenhöhenklassen vorkommen
        monat_schreiben(self.daten, "rsds", 2026, 6, lambda z, ix, iy: 300.0 if 3 <= z.hour <= 20 else 0.0)
        ziel = Path(self.tmp.name) / "s"
        reihe_bauen.main(["hostrada", "--zelle", *map(str, LIEBIG), "--von", "2026-06-10", "--bis", "2026-06-10",
                          "--ziel", str(ziel)])
        p = json.loads((ziel / "s_protokoll.json").read_text())
        anteil = {f"4|{i}": round(b / (b + d), 4) for i, (b, d) in enumerate(KLASSEN_BD)}
        self.assertEqual(p["direktanteil"]["aufloesung"], "n_sonnenhoehe")
        self.assertEqual(p["direktanteil"]["werte"], anteil)
        breite, laenge = nach_wgs84(*LIEBIG, 3034)
        gesehen = set()
        for s in p["stunden"]:
            if s["sw_global"] <= 0:
                continue
            z = dt.datetime.fromisoformat(s["utc"])
            h = sonnenhoehe(breite, laenge, z.timetuple().tm_yday, z.hour * 3600.0)
            k = f"4|{int(np.searchsorted((10.0, 30.0), h, side='right'))}"
            gesehen.add(k)
            self.assertAlmostEqual(s["sw_dif"], round(s["sw_global"] * (1 - anteil[k]), 1), places=6, msg=s["utc"])
        self.assertEqual(gesehen, set(anteil))           # alle drei Klassen kommen am 10.06. vor

    def test_beschreibung_fehlt_bricht_ab(self):
        """Korrektur 22.12.2026 (B9): fehlt eine Datensatzbeschreibung oder ihre SHA-256, kein Reihenbau."""
        w = hostrada.wurzel(self.daten)
        summen = (w / "SHA256SUMS").read_text()
        (w / "SHA256SUMS").write_text(summen.splitlines()[0] + "\n")
        with self.assertRaises(Meldung) as m:
            self.bauen(ziel="b1")
        self.assertEqual((m.exception.code, m.exception.params["file"]),
                         ("msg.forcing.hostrada_description_missing", hostrada.BESCHREIBUNGEN[1]))
        (w / "SHA256SUMS").write_text(summen)
        (w / hostrada.BESCHREIBUNGEN[0]).unlink()
        with self.assertRaises(Meldung) as m:
            self.bauen(ziel="b2")
        self.assertEqual(m.exception.params["file"], hostrada.BESCHREIBUNGEN[0])
        self.assertFalse((Path(self.tmp.name) / "b2").exists())

    def test_holen_trocken_ueberspringt_vorhandene(self):
        w = hostrada.wurzel(self.daten)
        p = hostrada.datei(self.daten, "tas", 2026, 6)
        (w / "SHA256SUMS").write_text(f"{'0' * 64}  ./air_temperature_mean/{p.name}\n")
        with mock.patch("sys.stdout") as aus:
            hostrada_holen.main(["--von", "2026-06", "--bis", "2026-07", "--parameter", "tas", "--trocken"])
        text = "".join(c.args[0] for c in aus.write.call_args_list)
        self.assertIn("1 Datei(en) zu laden", text)
        self.assertIn("tas_1hr_HOSTRADA-v1-0_BE_gn_2026070100-2026073123.nc", text)
        self.assertNotIn("2026060100", text)
        self.assertEqual(hostrada_holen.monatsliste("2025-11", "2026-02"), [(2025, 11), (2025, 12), (2026, 1), (2026, 2)])


class Messreihe(unittest.TestCase):
    def csv(self, t: Path) -> Path:
        z = ["zeit_utc,t_c,rh,wind,richtung,p_hpa"]
        start = dt.datetime(2026, 6, 25, 0)
        z += [f"{(start + dt.timedelta(hours=h)).isoformat()},{20 + h % 24 / 2},60,3,270,1000" for h in range(96)]
        f = t / "roh" / "reihe.csv"
        f.parent.mkdir()
        f.write_text("\n".join(z) + "\n", encoding="utf-8")
        (f.parent / "HERKUNFT.md").write_text("Station Steinmühle, Wind 8 m, T/rF 2 m\n")
        return f

    def test_csv_mit_zuordnung_und_messhoehe(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            ziel = t / "klima" / "st"
            reihe_bauen.main(["csv", str(self.csv(t)), "--ziel", str(ziel), "--standort", "steinmuehle",
                              "--lage", "482950.78", "5624263.05", "--epsg", "25832",
                              "--messhoehe", "wind=8", "--messhoehe", "t=2", "--messhoehe", "rh=2"])
            p = json.loads((ziel / "st_protokoll.json").read_text())
            self.assertEqual((p["standort"], p["zelle_3034"], p["messhoehen_m"]),
                             ("steinmuehle", {"rechtswert": 3915500, "hochwert": 2668500}, {"wind": 8.0, "t": 2.0, "rh": 2.0}))
            self.assertIn("## Standort und Stationslage", (ziel / "HERKUNFT.md").read_text())
            r = reihe_laden(ziel / "st_protokoll.json")
            self.assertEqual(r.wind_hoehe_m, 8.0)
            with self.assertRaises(SystemExit):                              # Lage ohne Standort
                reihe_bauen.main(["csv", str(t / "roh" / "reihe.csv"), "--ziel", str(t / "klima" / "z"),
                                  "--lage-wgs84", "50.8", "8.7"])

    def test_zuordnen_dann_import_ersetzen(self):
        """Nachauftrag 22.12.2026 (K8): nach einer Zuordnung liegen im Ordner nur Protokoll und HERKUNFT.md (keine
        Sperr- oder Zwischendatei); derselbe CSV-Import mit --ersetzen läuft danach ohne Abbruch."""
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"KC_DATEN": t}):
            t = Path(t)
            ziel = t / "klima" / "st"
            import_ = ["csv", str(self.csv(t)), "--ziel", str(ziel)]
            reihe_bauen.main(import_)
            prot = ziel / "st_protokoll.json"
            reihe_bauen.main(["zuordnen", str(prot), "--standort", "steinmuehle", "--lage-wgs84", "50.7576", "8.7586",
                              "--messhoehe", "wind=8", "--angaben", "HERKUNFT.md der Station"])
            self.assertEqual(sorted(p.name for p in ziel.iterdir()), ["HERKUNFT.md", "st_protokoll.json"])
            reihe_bauen.main(import_ + ["--ersetzen"])                       # kein SystemExit „nicht leer“
            self.assertEqual(sorted(p.name for p in ziel.iterdir()), ["HERKUNFT.md", "st_protokoll.json"])
            self.assertNotIn("zelle_3034", json.loads(prot.read_text()))     # neu importiert, Zuordnung ersetzt

    def test_nachtraeglich_zuordnen(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {"KC_DATEN": t}):
            t = Path(t)
            ziel = t / "klima" / "ohne"
            reihe_bauen.main(["csv", str(self.csv(t)), "--ziel", str(ziel)])
            prot = ziel / "ohne_protokoll.json"
            self.assertNotIn("zelle_3034", json.loads(prot.read_text()))
            self.assertIn("Nicht zugeordnet", (ziel / "HERKUNFT.md").read_text())
            reihe_bauen.main(["zuordnen", str(prot), "--standort", "steinmuehle", "--lage-wgs84", "50.7576", "8.7586",
                              "--messhoehe", "wind=8", "--angaben", "HERKUNFT.md der Station"])
            p = json.loads(prot.read_text())
            self.assertEqual((p["standort"], p["messhoehen_m"]["wind"]), ("steinmuehle", 8.0))
            self.assertIn("zuordnung_am", p)
            p["quelle"]["art"] = "TRY"
            prot.write_text(json.dumps(p))
            with self.assertRaises(SystemExit):
                reihe_bauen.main(["zuordnen", str(prot), "--standort", "x", "--lage-wgs84", "50.8", "8.7",
                                  "--angaben", "y"])


class Antriebsrezept(unittest.TestCase):
    """antrieb_bauen.argumente reicht die Zuordnungsfelder des Rezepts weiter (Festlegung 6, 22.12.2026), ohne inx und
    vorlage (Projektleiter 22.12.2026)."""

    def test_argumente_mit_zuordnung_ohne_inx(self):
        import antrieb_bauen
        r = {"name": "n", "station": "/st", "tage": ["2026-06-26", "2026-06-27"], "ziel": "/z",
             "station_utc": 2, "standort": "steinmuehle",
             "station_lage": {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832},
             "messhoehen_m": {"wind": 8, "t": 2, "rh": 2}}
        a = antrieb_bauen.argumente(r, Path("/neu"))
        self.assertEqual(a, ["/st", "--tage", "2026-06-26", "2026-06-27", "--ziel", "/neu", "--name", "n",
                             "--station-utc", "2", "--standort", "steinmuehle",
                             "--lage", "482950.78", "5624263.05", "--epsg", "25832",
                             "--messhoehe", "wind=8", "--messhoehe", "t=2", "--messhoehe", "rh=2"])
        self.assertTrue(not any(x in a for x in ("--inx", "--vorlage", "--start", "--wind-min")))
        with self.assertRaises(SystemExit):                        # Rezeptfeld wind_min entfällt (DECISIONS W1)
            antrieb_bauen.argumente({**r, "wind_min": 2.0}, Path("/neu"))
        wgs = antrieb_bauen.argumente({**r, "station_lage": {"breite": 50.7576, "laenge": 8.7586}}, Path("/neu"))
        self.assertIn("--lage-wgs84", wgs)
        self.assertEqual(wgs[wgs.index("--lage-wgs84") + 1:wgs.index("--lage-wgs84") + 3], ["50.7576", "8.7586"])
        ohne = antrieb_bauen.argumente({k: v for k, v in r.items()
                                        if k not in ("standort", "station_lage", "messhoehen_m")}, Path("/neu"))
        self.assertNotIn("--standort", ohne)


class ZuordnenSicher(unittest.TestCase):
    """Korrektur 22.12.2026 (C5): messreihe.zuordnen schreibt nur innerhalb KC_DATEN (Symlinks aufgelöst) und
    Protokoll und HERKUNFT.md gemeinsam; bei einem Fehler bleibt beides unverändert."""

    def setUp(self):
        from klimacheck_core import messreihe
        self.m = messreihe
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = Path(self.tmp.name)
        self.daten, self.aussen = r / "daten", r / "aussen"
        self.k = self.daten / "projekte" / "p" / "klima" / "st"
        self.k.mkdir(parents=True)
        self.aussen.mkdir()
        self.prot = self.k / "st_protokoll.json"
        self.prot.write_text(json.dumps({"stunden": []}))
        self.z = messreihe.zuordnung("p", {"breite": 50.8, "laenge": 8.77}, {"wind": 8})

    def test_symlink_nach_aussen_abgelehnt(self):
        (self.aussen / "HERKUNFT.md").write_text("fremd\n")
        (self.k / "HERKUNFT.md").symlink_to(self.aussen / "HERKUNFT.md")
        vorher = self.prot.read_bytes()
        with self.assertRaises(Meldung) as m:
            self.m.zuordnen(self.prot, self.z, "Angaben", self.daten)
        self.assertEqual(m.exception.code, "msg.forcing.series_path_outside_data")
        self.assertEqual((self.prot.read_bytes(), (self.aussen / "HERKUNFT.md").read_text()), (vorher, "fremd\n"))
        (self.k / "HERKUNFT.md").unlink()
        verlinkt = self.k / "link_protokoll.json"
        (self.aussen / "x_protokoll.json").write_text("{}")
        verlinkt.symlink_to(self.aussen / "x_protokoll.json")
        with self.assertRaises(Meldung):
            self.m.zuordnen(verlinkt, self.z, "Angaben", self.daten)
        self.assertEqual((self.aussen / "x_protokoll.json").read_text(), "{}")

    def test_schreibfehler_keine_halbe_zuordnung(self):
        (self.k / "HERKUNFT.md").write_text("# Herkunft\n")
        vorher = (self.prot.read_bytes(), (self.k / "HERKUNFT.md").read_bytes())
        echt, aufrufe = os.replace, []

        def zweites_scheitert(a, b):
            aufrufe.append(b)
            if len(aufrufe) == 2:
                raise OSError("Platte voll")
            return echt(a, b)
        with mock.patch("os.replace", zweites_scheitert), self.assertRaises(OSError):
            self.m.zuordnen(self.prot, self.z, "Angaben", self.daten)
        self.assertEqual(len(aufrufe), 3)                   # Protokoll, HERKUNFT.md (scheitert), Protokoll zurück
        self.assertEqual((self.prot.read_bytes(), (self.k / "HERKUNFT.md").read_bytes()), vorher)
        self.assertEqual(sorted(p.name for p in self.k.iterdir()),                  # keine Zwischen-/Sperrdatei
                         ["HERKUNFT.md", "st_protokoll.json"])
        self.m.zuordnen(self.prot, self.z, "Angaben", self.daten)
        self.assertEqual(json.loads(self.prot.read_text())["standort"], "p")

    def test_ueberlappende_zuordnungen_gesperrt(self):
        """Nachauftrag 22.12.2026 (K7): zwei überlappende Zuordnungen in zwei Threads. Beide lesen in herkunft_text
        nach dem Lesen der Dateien eine Pause lang; ohne Sperre ginge ein Block verloren (beide lesen denselben
        Altstand). Danach: beide Blöcke in HERKUNFT.md, der letzte nennt den Standort des Protokolls."""
        import threading
        import time
        (self.k / "HERKUNFT.md").write_text("# Herkunft\n")
        echt = self.m.herkunft_text

        def langsam(z, woher):
            time.sleep(0.3)
            return echt(z, woher)
        zs = [self.m.zuordnung(name, {"breite": 50.8, "laenge": 8.77}, {"wind": 8}) for name in ("a", "b")]
        fehler = []

        def lauf(z):
            try:
                self.m.zuordnen(self.prot, z, "Angaben", self.daten)
            except BaseException as e:      # im Thread nicht verlieren
                fehler.append(e)
        with mock.patch.object(self.m, "herkunft_text", langsam):
            t = [threading.Thread(target=lauf, args=(z,)) for z in zs]
            for x in t:
                x.start()
                time.sleep(0.05)
            for x in t:
                x.join()
        self.assertEqual(fehler, [])
        herkunft = (self.k / "HERKUNFT.md").read_text()
        bloecke = [b.split("\n", 1)[0] for b in herkunft.split("- Standort: ")[1:]]
        self.assertEqual(sorted(bloecke), ["a", "b"])
        self.assertEqual(json.loads(self.prot.read_text())["standort"], bloecke[-1])
        self.assertEqual(sorted(p.name for p in self.k.iterdir()), ["HERKUNFT.md", "st_protokoll.json"])   # K8

    def test_windhoehe_fehlt_in_herkunft_vermerkt(self):
        """Korrektur 22.12.2026 (A3): ohne Windmesshöhe nennt HERKUNFT.md die Annahme 10 m."""
        z = self.m.zuordnung("p", {"breite": 50.8, "laenge": 8.77}, {"t": 2})
        self.m.zuordnen(self.prot, z, "Angaben", self.daten)
        self.assertIn("Windmesshöhe fehlt: im Fallbau gilt die Annahme 10 m", (self.k / "HERKUNFT.md").read_text())
        self.m.zuordnen(self.prot, self.z, "Angaben", self.daten)
        self.assertEqual((self.k / "HERKUNFT.md").read_text().count("Annahme 10 m"), 1)


if __name__ == "__main__":
    unittest.main()
