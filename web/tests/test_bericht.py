"""Berichte mit künstlichen Feldern und räumliche Vergleiche mit echten NetCDF-Eingaben."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_web import bericht as b  # noqa: E402
from klimacheck_web import ergebnisse  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

RAUM = {"epsg": 25832, "x0": 350000., "y0": 5630000., "dx_m": 1., "drehung_grad": 0.}

CPU = "\n total                       1340.540 100.00       1   1340.54   1340.54     0.00\n"
HEADER = " ******************************\n * PALM 25.10.1               *\n"


def job(wurzel: Path, fall: str, versatz: float) -> Path:
    j = wurzel / fall
    (j / "MONITORING").mkdir(parents=True)
    (j / "MONITORING" / f"{fall}_cpu.000").write_text(CPU)
    (j / "MONITORING" / f"{fall}_header.000").write_text(HEADER)
    (j / "MONITORING" / f"{fall}_parin.000").write_text("&initialization_parameters\n dx = 1.0,\n/\n")
    (j / f"{fall}_fall.json").write_text(json.dumps({"fall": fall, "standort_id": "s", "antrieb_name": "h",
                                                     "modus": "les", "zeit_null_ortszeit": 9, "palm_anpassungen": ["Rauigkeit begrenzt"],
                                                     "versatz": versatz}))
    (j / f"{fall}_szenario.json").write_text(json.dumps({"massnahmen": [{"typ": "baum", "x": 1, "y": 2}]}))
    return j


def falsches_meta(job, fall):
    return {"groessen": {"utci": "UTCI (°C)"}, "art": {"utci": "xy"}, "zeiten": {"xy": [3600.0, 7200.0]}}


def falsches_feld(job, fall, g, i):
    v = json.loads((job / f"{fall}_fall.json").read_text())["versatz"]
    f = np.full((4, 5), 30.0 + i + v); f[0, 0] = np.nan
    return f, 3600.0 * (i + 1)


class Bericht(unittest.TestCase):
    def test_hilfen(self):
        self.assertEqual(b.rechenzeit_s(CPU), 1340.54)
        self.assertEqual(b.palm_version(HEADER), "PALM 25.10.1")
        s = b.statistik(np.array([1.0, 2.0, np.nan, 3.0]))
        self.assertEqual((s["zellen"], s["mittel"], s["max"]), (3, 2.0, 3.0))
        a = b.utci_anteile(np.array([20.0, 30.0, 30.0, 40.0]))
        self.assertEqual(a["mäßige Wärmebelastung"], 0.5)
        self.assertAlmostEqual(sum(a.values()), 1.0)

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", falsches_meta)
    def test_lauf_und_vergleich(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", -1.5)
            h, j, s = b.bericht(ja, "a")
            d = json.loads(j.read_text())
            z = d["kennzahlen"]["groessen"]["utci"]["zeiten"]
            self.assertEqual([round(x["mittel"], 3) for x in z], [30.0, 31.0])
            self.assertEqual(z[0]["zellen"], 19)
            self.assertEqual([x["ortszeit_h"] for x in z], [10.0, 11.0])
            self.assertIn("MONITORING/a_parin.000", d["lauf"]["pruefsummen"])
            self.assertNotIn("a_bericht.html", d["lauf"]["pruefsummen"])
            self.assertIn(b.sha256(h), s.read_text())
            self.assertIn("Rauigkeit begrenzt", h.read_text())
            with self.assertRaises(FileExistsError):
                b.bericht(ja, "a")
            alt = ja / "vergleich" / "a__b.html"
            alt.parent.mkdir()
            alt.write_text("Archivierter Vergleich B − A", encoding="utf-8")
            with mock.patch("builtins.print"):
                self.assertEqual(b.main(["a", "--vergleich", "b", "--jobs", t]), 0)
            h_de = alt.with_name("a__b_vergleich.de.html")
            h_en = alt.with_name("a__b_vergleich.en.html")
            j2 = alt.with_name("a__b_vergleich.json")
            s2 = alt.with_name("a__b_vergleich.sha256")
            bericht = json.loads(j2.read_text())
            self.assertEqual(bericht["comparison"], {
                "base_run": "a", "scenario_run": "b",
                "direction": "base_minus_scenario", "time_pairing": "local_time",
            })
            u = bericht["unterschiede"]["utci"]
            self.assertEqual([r["d_mittel"] for r in u], [1.5, 1.5])
            self.assertEqual((u[0]["d_p95"], u[0]["d_max"], u[0]["zelle"]["min"]), (1.5, 1.5, 1.5))
            self.assertEqual((u[0]["anteil_kuehler_1K"], u[0]["anteil_waermer_1K"]), (1.0, 0.0))
            self.assertEqual((u[0]["ortszeit_h"], u[0]["scenario_local_time_h"]), (10.0, 10.0))
            self.assertEqual([(r["index_a"], r["index_b"]) for r in u], [(0, 0), (1, 1)])
            self.assertNotIn("ohne_partner", bericht["unterschiede"])
            html_de, html_en = h_de.read_text(), h_en.read_text()
            self.assertIn('<html lang="de">', html_de)
            self.assertIn("Vergleichsbericht Basislauf − Szenariolauf: a − b", html_de)
            self.assertIn("Ortszeit Szenariolauf (h)", html_de)
            self.assertIn("Abkühlung", html_de)
            self.assertNotIn("Oberflächenmodus:", html_de)
            self.assertIn('<html lang="en">', html_en)
            self.assertIn("Comparison report Base run − Scenario run: a − b", html_en)
            self.assertIn("Local time scenario run (h)", html_en)
            self.assertIn("cooling", html_en)
            self.assertNotIn("Surface mode:", html_en)
            for erwartet in ("1.50", "10.00", "11.00", "100.00"):
                self.assertIn(erwartet, html_de)
                self.assertIn(erwartet, html_en)
            manifest = s2.read_text()
            for datei in (h_de, h_en, j2):
                self.assertIn(f"{b.sha256(datei)}  {datei.name}", manifest)
            geprueft = b.pruefe_vergleichsbericht(alt.parent, "a", "b")
            self.assertEqual(set(geprueft), {"de.html", "en.html", "json", "sha256"})
            self.assertEqual(alt.read_text(), "Archivierter Vergleich B − A")
            with self.assertRaises(FileExistsError):
                b.vergleich(ja, "a", jb, "b")

            _, _, umgekehrt, _ = b.vergleich(jb, "b", ja, "a")
            differenz = json.loads(umgekehrt.read_text())["unterschiede"]["utci"][0]
            self.assertEqual(differenz["d_mittel"], -1.5)
            self.assertEqual((differenz["anteil_kuehler_1K"], differenz["anteil_waermer_1K"]), (0.0, 1.0))

    def test_pruefe_vergleichsbericht_altbestand_und_manipulation(self):
        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t)
            h = ordner / "alt__neu_ist_minus_soll.html"
            j = ordner / "alt__neu_ist_minus_soll.json"
            s = ordner / "alt__neu_ist_minus_soll.sha256"
            h.write_text("<h1>Altbestand</h1>", encoding="utf-8")
            j.write_text('{"ok": true}\n', encoding="utf-8")
            s.write_text(f"{b.sha256(h)}  {h.name}\n{b.sha256(j)}  {j.name}\n", encoding="utf-8")
            geprueft = b.pruefe_vergleichsbericht(ordner, "alt", "neu")
            self.assertEqual(geprueft["html"], h)
            h.write_text("<h1>Manipuliert</h1>", encoding="utf-8")
            with self.assertRaises(Meldung) as fehler:
                b.pruefe_vergleichsbericht(ordner, "alt", "neu")
            self.assertEqual(fehler.exception.code, "msg.run.comparison_report_corrupt")

    def test_vergleichsbericht_setzt_unterbrochene_veroeffentlichung_fort(self):
        name = "basis__szenario_vergleich"
        hardlink_to = Path.hardlink_to

        def einmal_abbrechen(pfad, quelle):
            if pfad.name.endswith(".en.html"):
                raise OSError("Schreibvorgang unterbrochen")
            hardlink_to(pfad, quelle)

        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t)
            with mock.patch.object(Path, "hardlink_to", einmal_abbrechen):
                with self.assertRaisesRegex(OSError, "unterbrochen"):
                    b._schreiben_zweisprachig(ordner, name, "Deutsch", "English", {"wert": 2.5})
            self.assertIsNone(b.pruefe_vergleichsbericht(ordner, "basis", "szenario"))
            self.assertTrue((ordner / f"{name}.de.html").is_file())

            dateien = b._schreiben_zweisprachig(ordner, name, "neu", "new", {"wert": 3.0})
            self.assertEqual(set(b.pruefe_vergleichsbericht(ordner, "basis", "szenario").values()), set(dateien))
            self.assertEqual(dateien[0].read_text(), "Deutsch")
            self.assertEqual(dateien[1].read_text(), "English")
            self.assertEqual(json.loads(dateien[2].read_text()), {"wert": 2.5})
            with self.assertRaises(FileExistsError):
                b._schreiben_zweisprachig(ordner, name, "neu", "new", {})

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "meta", falsches_meta)
    def test_ausgabeluecke_verschiebt_zellvergleich_nicht(self):
        def feld(jobordner, fall, groesse, index):
            if fall == "ist" and index == 0:
                raise ValueError("Ausgabe fehlt")
            return falsches_feld(jobordner, fall, groesse, index)

        with tempfile.TemporaryDirectory() as t, mock.patch.object(ergebnisse, "feld", feld):
            ja, jb = job(Path(t), "ist", 0.0), job(Path(t), "plan", -1.5)
            _, _, datei, _ = b.vergleich(ja, "ist", jb, "plan")
            zeilen = json.loads(datei.read_text())["unterschiede"]["utci"]
            self.assertEqual(len(zeilen), 1)
            self.assertEqual((zeilen[0]["index_a"], zeilen[0]["index_b"]), (1, 1))
            self.assertEqual(zeilen[0]["zelle"]["mittel"], 1.5)


ZEITEN = {"a": [0.0, 3600.0, 7200.0], "b": [0.0, 7200.0, 14400.0]}       # A stündlich, B zweistündlich ab 12 Uhr


def meta_zeiten(job, fall):
    return {"groessen": {"utci": "UTCI (°C)"}, "art": {"utci": "xy"}, "zeiten": {"xy": ZEITEN[job.name]}}


def feld_nach_ortszeit(job, fall, g, i):
    """Dieselbe Temperaturfunktion der Ortszeit in beiden Läufen."""
    t = ZEITEN[job.name][i]
    return np.full((4, 5), 20.0 + 12.0 + t / 3600.0), t


class Ortszeitpaarung(unittest.TestCase):
    """Vergleichsbericht paart nach Ortszeit (creu 28.12.2026), nicht nach Listenposition."""
    def fall(self, wurzel, name, nullzeit=12.0, **mehr):
        j = job(wurzel, name, 0.0)
        kopf = j / f"{name}_fall.json"
        kopf.write_text(json.dumps({**json.loads(kopf.read_text()), "zeit_null_ortszeit": nullzeit, **mehr}))
        return j

    def test_zeitpaare(self):
        self.assertEqual(b.zeitpaare([12.0, 13.0, 14.0], [12.0, 14.0, 16.0], 936), [(0, 0), (2, 1)])
        self.assertEqual(b.zeitpaare([12.0, 12.1], [12.05], 936), [(0, 0)])             # B höchstens einmal
        self.assertEqual(b.zeitpaare([12.0], [12.26], 936), [(0, 0)])
        self.assertEqual(b.zeitpaare([12.0], [12.27], 936), [])
        self.assertEqual(b.zeitpaare([23.5, None], [23.5, 0.0], 936), [(0, 0)])          # ohne Modulo 24

    def test_zeitpaare_gegenseitig_naechste(self):
        """N1 (creu 28.12.2026): ein Paar nur, wenn beide gegenseitig die nächste Ausgabe sind."""
        ha, hb = [12.0, 12.25, 12.5, 12.75], [12.25, 12.5, 12.75, 13.0]
        paare = b.zeitpaare(ha, hb, 936)
        self.assertEqual(paare, [(1, 0), (2, 1), (3, 2)])
        self.assertEqual([abs(ha[i] - hb[j]) for i, j in paare], [0.0, 0.0, 0.0])    # 12:00 (A), 13:00 (B) ohne
        minuten_a = [12 + k / 60 for k in range(61)]                                # 12:00 bis 13:00
        minuten_b = [12 + (k + 5) / 60 for k in range(61)]                          # 12:05 bis 13:05
        paare = b.zeitpaare(minuten_a, minuten_b, 936)
        self.assertEqual(len(paare), 56)
        self.assertEqual(paare[0], (5, 0)); self.assertEqual(paare[-1], (60, 55))
        self.assertTrue(all(abs(minuten_a[i] - minuten_b[j]) * 3600 < 1e-6 for i, j in paare))

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", feld_nach_ortszeit)
    @mock.patch.object(ergebnisse, "meta", meta_zeiten)
    def test_stuendlich_gegen_zweistuendlich(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = self.fall(Path(t), "a"), self.fall(Path(t), "b")
            h_de, h_en, datei, _ = b.vergleich(ja, "a", jb, "b")
            d = json.loads(datei.read_text())
            self.assertEqual(d["comparison"]["time_pairing"], "local_time")
            u = d["unterschiede"]["utci"]
            self.assertEqual([(r["index_a"], r["index_b"]) for r in u], [(0, 0), (2, 1)])
            self.assertEqual([(r["ortszeit_h"], r["scenario_local_time_h"]) for r in u], [(12.0, 12.0), (14.0, 14.0)])
            self.assertEqual([r["d_mittel"] for r in u], [0.0, 0.0])
            self.assertEqual([r["zelle"]["max"] for r in u], [0.0, 0.0])
            rest = d["unterschiede"]["ohne_partner"]["utci"]
            self.assertEqual([x["ortszeit_h"] for x in rest["a"]], [13.0])
            self.assertEqual([x["ortszeit_h"] for x in rest["b"]], [16.0])
            self.assertIn("Basislauf 1 (13:00), Szenariolauf 1 (16:00)", h_de.read_text())
            self.assertIn("base run 1 (13:00), scenario run 1 (16:00)", h_en.read_text())
            self.assertNotIn("verschiedene Tage", h_de.read_text())              # ohne Tagesangabe kein Hinweis

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", feld_nach_ortszeit)
    @mock.patch.object(ergebnisse, "meta", meta_zeiten)
    def test_ohne_paar_text_statt_tabelle(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = self.fall(Path(t), "a"), self.fall(Path(t), "b", nullzeit=18.0)   # B 18, 20, 22 Uhr
            h_de, h_en, datei, _ = b.vergleich(ja, "a", jb, "b")
            d = json.loads(datei.read_text())
            self.assertEqual(d["unterschiede"]["utci"], [])
            self.assertEqual(len(d["unterschiede"]["ohne_partner"]["utci"]["a"]), 3)
            self.assertIn("Keine Ausgabe des Szenariolaufs liegt in Ortszeit höchstens 936 s", h_de.read_text())
            self.assertNotIn("Nr Basislauf", h_de.read_text())
            self.assertIn("No output of the scenario run lies within 936 s", h_en.read_text())

    @mock.patch.object(ergebnisse, "raumbezug", mock.Mock(return_value=RAUM))
    @mock.patch.object(ergebnisse, "feld", feld_nach_ortszeit)
    @mock.patch.object(ergebnisse, "meta", meta_zeiten)
    def test_verschiedene_tage_nur_hinweis(self):
        with tempfile.TemporaryDirectory() as t:
            ja = self.fall(Path(t), "a", origin_utc="2026-07-20 10:00:00", ortszeit={"utc_versatz": 2})
            jb = self.fall(Path(t), "b", origin_utc="2045-08-09 22:00:00", ortszeit={"utc_versatz": 2})
            h_de, h_en, datei, _ = b.vergleich(ja, "a", jb, "b")
            d = json.loads(datei.read_text())
            self.assertIn({"code": "day_differs", "a": "2026-07-20", "b": "2045-08-10"}, d["unterschiede"]["hinweise"])
            self.assertEqual(len(d["unterschiede"]["utci"]), 2)                    # keine Sperre
            self.assertIn("Die Läufe rechnen verschiedene Tage: 2026-07-20 gegenüber 2045-08-10.", h_de.read_text())
            self.assertIn("The runs compute different days: 2026-07-20 versus 2045-08-10.", h_en.read_text())


class VerschiedeneTage(unittest.TestCase):
    """Hinweis day_differs: Tag aus origin_utc und utc_versatz, nur Hinweis (creu 28.12.2026)."""
    def test_lauftag(self):
        self.assertEqual(ergebnisse.lauftag({"origin_utc": "2045-08-09 22:00:00", "ortszeit": {"utc_versatz": 2}}),
                         "2045-08-10")
        self.assertEqual(ergebnisse.lauftag({"origin_utc": "2026-07-20 11:00:00", "ortszeit": {"utc_versatz": 2}}),
                         "2026-07-20")
        for fj in ({}, {"origin_utc": "2026-07-20 11:00:00"}, {"origin_utc": "2026-07-20 11:00:00", "ortszeit": None},
                   {"origin_utc": "kaputt", "ortszeit": {"utc_versatz": 2}}):
            self.assertIsNone(ergebnisse.lauftag(fj), fj)

    def test_hinweis(self):
        def hinweise(tag_a, tag_b):
            return [h for h in ergebnisse.pruefe_vergleichsgitter(RAUM, None, RAUM, None, regel_a={"tag": tag_a},
                                                                 regel_b={"tag": tag_b}) if h["code"] == "day_differs"]
        self.assertEqual(hinweise("2026-07-20", "2045-08-10"), [{"code": "day_differs", "a": "2026-07-20", "b": "2045-08-10"}])
        self.assertEqual(hinweise("2026-07-20", "2026-07-20"), [])
        self.assertEqual(hinweise("2026-07-20", None), [])
        self.assertEqual(hinweise(None, None), [])
        h = {"code": "day_differs", "a": "2026-07-20", "b": "2045-08-10"}
        for praefix in ("ui.comparison", "comparison_report"):
            self.assertEqual(ergebnisse.hinweistext(h, "de", praefix), "Die Läufe rechnen verschiedene Tage: 2026-07-20 "
                             "gegenüber 2045-08-10. Der Unterschied kann auch daher kommen.")
            self.assertEqual(ergebnisse.hinweistext(h, "en", praefix), "The runs compute different days: 2026-07-20 "
                             "versus 2045-08-10. The difference can also come from this.")

    def test_windregel_gibt_tag_mit(self):
        with tempfile.TemporaryDirectory() as t:
            j = job(Path(t), "a", 0.0)
            self.assertIsNone(ergebnisse.windregel(j, "a")["tag"])
            kopf = j / "a_fall.json"
            kopf.write_text(json.dumps({**json.loads(kopf.read_text()), "origin_utc": "2045-08-09 22:00:00",
                                        "ortszeit": {"utc_versatz": 2}}))
            self.assertEqual(ergebnisse.windregel(j, "a")["tag"], "2045-08-10")


@unittest.skipUnless(importlib.util.find_spec("netCDF4"), "netCDF4 fehlt")
class Vergleichsgitter(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def fall(self, name, kelvin, *, x0=350000., y0=5630000., dx=1., winkel=0., epsg=25832,
             form=(2, 3), rand=1):
        from netCDF4 import Dataset

        p = job(self.root, name, 0.)
        kopf = p / f"{name}_fall.json"
        kopf.write_text(json.dumps({**json.loads(kopf.read_text()), "dx_m": dx}))
        ny, nx = form
        kern = np.zeros((ny + 2 * rand, nx + 2 * rand), bool)
        kern[rand:rand + ny, rand:rand + nx] = True
        np.save(p / f"{name}_kern.npy", kern)
        (p / "INPUT").mkdir()
        (p / "OUTPUT").mkdir()
        with Dataset(p / "INPUT" / f"{name}_static", "w") as nc:
            nc.origin_x, nc.origin_y, nc.rotation_angle = x0, y0, winkel
            nc.createVariable("crs", "i4").epsg_code = f"EPSG:{epsg}"
        with Dataset(p / "OUTPUT" / f"{name}_xy.000.nc", "w") as nc:
            for dim, n in (("time", 1), ("y", kern.shape[0]), ("x", kern.shape[1])):
                nc.createDimension(dim, n)
            nc.createVariable("time", "f8", ("time",))[:] = [1800.]
            v = nc.createVariable("tsurf*_xy", "f4", ("time", "y", "x"))
            v.units = "K"
            v[:] = kelvin
        return p

    def test_orte_in_weltkoordinaten_je_lauf(self):
        """A6 (creu 28.12.2026): Messpunkte in Weltkoordinaten je Lauf in Zeile und Spalte; außerhalb markiert."""
        a = self.fall("ist", 303.)                          # Kern 2 x 3 ab 350001 / 5630001, dx 1 m
        orte = ergebnisse.orte_im_lauf(a, "ist", [
            {"name": "P1", "x": 350001.5, "y": 5630001.5}, {"name": "P2", "x": 350010.0, "y": 5630001.5},
            {"name": "F1", "x0": 350001.5, "y0": 5630002.5, "x1": 350003.5, "y1": 5630001.5},
            {"name": "alt", "i": 0, "j": 0}])
        self.assertEqual((orte[0]["i"], orte[0]["j"]), (1, 0))
        self.assertTrue(orte[1]["ausserhalb"]); self.assertNotIn("i", orte[1])
        self.assertEqual((orte[2]["i0"], orte[2]["j0"], orte[2]["i1"], orte[2]["j1"]), (0, 0, 1, 2))
        self.assertEqual(orte[3], {"name": "alt", "i": 0, "j": 0})

    def test_flaeche_mit_aussenkanten_je_gitter(self):
        """N4 (creu 28.12.2026): Fläche mit Außenkanten; je Lauf alle Zellen mit Mitte darin; Zellkanten 1e-9."""
        def raum(dx, ny, nx, dreh=0.0, x0=1000.0, y0=2000.0):
            return mock.Mock(return_value={"x0": x0, "y0": y0, "dx_m": dx, "drehung_grad": dreh, "epsg": 25832,
                                           "form": (ny, nx)})
        f = {"name": "F1", "kante": True, "x0": 1000.0, "y0": 2004.0, "x1": 1002.0, "y1": 2002.0}   # 2 x 2 zu 1 m
        with mock.patch.object(ergebnisse, "raumbezug", raum(0.5, 8, 12)):
            o = ergebnisse.orte_im_lauf(Path("."), "fein", [f])[0]
        self.assertEqual((o["i0"], o["j0"], o["i1"], o["j1"]), (0, 0, 3, 3))
        with mock.patch.object(ergebnisse, "raumbezug", raum(1.0, 4, 6)):
            o = ergebnisse.orte_im_lauf(Path("."), "grob", [f])[0]
        self.assertEqual((o["i0"], o["j0"], o["i1"], o["j1"]), (0, 0, 1, 1))
        # Punkt auf der Zellkante bei 74 Grad Drehung: dieselbe Zelle wie index.html weltZuZelle (Test in JavaScript)
        with mock.patch.object(ergebnisse, "raumbezug", raum(1.0, 8, 12, 74.0, 483210.4, 5627310.7)):
            o = ergebnisse.orte_im_lauf(Path("."), "dreh", [{"name": "P1", "x": 483213.5594224436, "y": 5627310.565650372}])[0]
        self.assertEqual((o["i"], o["j"]), (4, 1))

    def test_identischer_kern_auch_bei_verschiedenem_puffer(self):
        a = self.fall("ist", 303.)
        # Derselbe 2 x 3 m große Kern: Ursprung um eine Zelle versetzt, kein Puffer.
        z = self.fall("soll", 299., x0=350001., y0=5630001., rand=0)
        self.assertEqual(ergebnisse.raumbezug(a, "ist")["x0"], 350001.)
        self.assertEqual(ergebnisse.raumbezug(z, "soll")["y0"], 5630001.)
        _, _, datei, _ = b.vergleich(a, "ist", z, "soll")
        r = json.loads(datei.read_text())["unterschiede"]["tsurf"][0]
        self.assertEqual(r["zelle"]["zellen"], 6)
        self.assertEqual(r["zelle"]["mittel"], 4.)
        self.assertEqual(r["anteil_kuehler_1K"], 1.)

    def test_versatz_drehung_crs_zellgroesse_und_form_sperren_bericht(self):
        a = self.fall("ist", 303.)
        for i, parameter in enumerate(({"x0": 351000.}, {"y0": 5630001.}, {"winkel": 90.},
                                       {"epsg": 25833}, {"dx": 2.}, {"form": (3, 2)})):
            with self.subTest(parameter=parameter):
                name = f"soll_{i}"
                z = self.fall(name, 299., **parameter)
                with self.assertRaises(Meldung) as fehler:
                    b.vergleich(a, "ist", z, name)
                self.assertEqual(fehler.exception.code, "msg.results.cores_differ" if "form" in parameter
                                 else "msg.results.comparison_grid_mismatch")
                self.assertFalse((a / "vergleich").exists())

    def test_fehlender_static_oder_kern_sperrt_bericht(self):
        a = self.fall("ist", 303.)
        for i, fehlt in enumerate(("INPUT/{name}_static", "{name}_kern.npy")):
            with self.subTest(fehlt=fehlt):
                name = f"soll_{i}"
                z = self.fall(name, 299.)
                (z / fehlt.format(name=name)).unlink()
                with self.assertRaises(Meldung) as fehler:
                    b.vergleich(a, "ist", z, name)
                self.assertEqual(fehler.exception.code, "msg.results.georeference_unavailable")
                self.assertFalse((a / "vergleich").exists())

    def test_cli_meldet_versatz_ohne_bericht(self):
        a = self.fall("ist", 303.)
        self.fall("soll", 299., x0=351000.)
        with self.assertRaisesRegex(SystemExit, "unterschiedlichen Gittern"):
            b.main(["ist", "--vergleich", "soll", "--jobs", str(self.root)])
        self.assertFalse((a / "vergleich").exists())

    @unittest.skipUnless(importlib.util.find_spec("fastapi"), "FastAPI fehlt")
    def test_kartenroute_prueft_denselben_raumbezug(self):
        import importlib
        from netCDF4 import Dataset
        from klimacheck_web.speicher import Konfig, Speicher

        self.fall("ist", 303.)
        z = self.fall("soll", 299.)
        sp = Speicher(Konfig(daten=self.root, jobs=self.root, pakete=self.root / "pakete",
                             protokoll=self.root / "web.jsonl", batches=self.root / "batches"))
        with mock.patch("klimacheck_web.speicher.Speicher", return_value=sp):
            server = importlib.import_module("klimacheck_web.server")
        with mock.patch.object(server, "sp", sp):
            r = server.ergebnis("ist", "tsurf", vergleich="soll")
            self.assertEqual(r["differenz"], [[4.] * 3] * 2)
            reihe = server.Reihe(fall='ist', vergleich='soll', groesse='tsurf', orte=[{'i':0,'j':0}])
            self.assertEqual(server.ergebnis_reihe(reihe)['differenz'], [[4.]])
            with Dataset(z / "INPUT/soll_static", "a") as nc:
                nc.origin_x = 351000.
            with self.assertRaises(Meldung) as fehler:
                server.ergebnis("ist", "tsurf", vergleich="soll")
            self.assertEqual(fehler.exception.code, "msg.results.comparison_grid_mismatch")
            with self.assertRaises(Meldung) as fehler:
                server.ergebnis_reihe(reihe)
            self.assertEqual(fehler.exception.code, 'msg.results.comparison_grid_mismatch')


class Oberflaeche(unittest.TestCase):
    def test_modus_erkannt(self):
        with tempfile.TemporaryDirectory() as t:
            j = Path(t)
            (j / "f_fall.json").write_text(json.dumps({"modus": "oberflaeche"}))
            self.assertTrue(ergebnisse._oberflaeche(j, "f"))
            self.assertFalse(ergebnisse._oberflaeche(j, "fehlt"))
            self.assertIn("ta_2m*", ergebnisse.OFL_ANFANGSWERT)


if __name__ == "__main__":
    unittest.main()
