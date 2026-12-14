"""Rezeptläufer standort_bauen.py: Abbruch ohne Schaden, sicherer Tausch, Prüfsummen.

Fremder Bezug: die Prüfsummen werden gegen GNU coreutils `sha256sum` geprüft; Bauen und Schreiben
sind hier ersetzt, damit der Test ohne rasterio und ohne echte INX läuft."""
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
sys.path.insert(0, str(HIER.parents[2] / "core"))
import standort_bauen as sb  # noqa: E402


class Fake:
    name = "x"


def fake_schreiben(s, ordner, kopf, quellen=None):
    o = Path(ordner); o.mkdir(parents=True)
    (o / "paket.json").write_text(json.dumps({"name": s.name, "quellen": quellen}), encoding="utf-8")


BERICHT = {"gitter": [2, 2], "bodensaetze": {}, "gebaeudesaetze": {}, "zellen": {"gebaeude": 1},
           "baeume": 0, "warnungen": []}


class TestStandortBauen(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.inx = self.d / "m.inx"; self.inx.write_text("inx", encoding="utf-8")
        self.liste = self.d / "l.csv"; self.liste.write_text("liste", encoding="utf-8")
        self.ziel = self.d / "pakete" / "p"
        self.ziel.mkdir(parents=True); (self.ziel / "paket.json").write_text('{"name": "alt"}', encoding="utf-8")
        self.rezept = self.d / "r.json"

    def tearDown(self):
        shutil.rmtree(self.d)

    def schreibe_rezept(self, **extra):
        r = {"name": "p", "titel": "Neu", "inx": str(self.inx), "listen": [str(self.liste)], "ziel": str(self.ziel),
             "herkunft_hinweis": "Vorläufer-Skript"}
        r.update(extra)
        self.rezept.write_text(json.dumps(r), encoding="utf-8")

    def lauf(self, *args):
        with mock.patch("envimet_standort.baue", return_value=(Fake(), dict(BERICHT))), \
             mock.patch("klimacheck_core.standort.standortbefunde", return_value=[]), \
             mock.patch("klimacheck_core.standort.lade_katalog", return_value={}):
            return sb.main([str(self.rezept), *args], schreiben=fake_schreiben)

    def test_fehlende_eingabe_laesst_ziel_unberuehrt(self):
        self.schreibe_rezept(listen=[str(self.liste), str(self.d / "fehlt.csv")])
        self.assertEqual(self.lauf(), 2)
        self.assertEqual(json.loads((self.ziel / "paket.json").read_text())["name"], "alt")
        self.assertFalse((self.ziel.parent / ".sicherung").exists())

    def test_trocken_schreibt_nichts(self):
        self.schreibe_rezept()
        self.assertEqual(self.lauf("--trocken"), 0)
        self.assertEqual(json.loads((self.ziel / "paket.json").read_text())["name"], "alt")
        self.assertEqual(sorted(p.name for p in self.ziel.parent.iterdir()), ["p"])

    def test_tausch_mit_sicherung_und_protokoll(self):
        self.schreibe_rezept()
        self.assertEqual(self.lauf(), 0)
        self.assertEqual(json.loads((self.ziel / "paket.json").read_text())["name"], "Neu")
        sich = list((self.ziel.parent / ".sicherung").iterdir())
        self.assertEqual(len(sich), 1)
        self.assertEqual(json.loads((sich[0] / "paket.json").read_text())["name"], "alt")
        for n in ("rezept.json", "eingaben.sha256", "bericht.json"):
            self.assertTrue((self.ziel / n).exists(), n)
        self.assertEqual([p.name for p in self.ziel.parent.iterdir() if ".neu-" in p.name], [])

    def test_pruefsummen_wie_sha256sum(self):
        if not shutil.which("sha256sum"):
            self.skipTest("sha256sum fehlt")
        ext = subprocess.run(["sha256sum", str(self.inx)], capture_output=True, text=True).stdout.split()[0]
        self.assertEqual(sb.sha256(self.inx), ext)

    def test_misslungener_tausch_legt_altes_zurueck(self):
        neu = self.d / "pakete" / "p.neu-x"; neu.mkdir()
        echt = Path.rename

        def rename(selbst, ziel):
            if selbst == neu:
                raise OSError("simuliert")
            return echt(selbst, ziel)
        with mock.patch.object(Path, "rename", rename):
            with self.assertRaises(OSError):
                sb.tausche(neu, self.ziel, "x")
        self.assertEqual(json.loads((self.ziel / "paket.json").read_text())["name"], "alt")


class Download(unittest.TestCase):
    """Quelle download: Export als Unterprozess (hier ersetzt), dann Prüfsummen, Bericht, Tausch."""
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.ort = self.d / "projekte" / "od" / "eingaben"; (self.ort / "data").mkdir(parents=True)
        (self.ort / "standort.json").write_text(json.dumps({"name": "od", "land": "HE", "gpkg": "data/k.gpkg",
                                                            "hof": "hof.geojson"}), encoding="utf-8")
        (self.ort / "data" / "k.gpkg").write_bytes(b"gpkg"); (self.ort / "hof.geojson").write_text("{}")
        (self.d / "projekte" / "od" / "projekt.json").write_text("{}")
        self.basis = self.d / "projekte" / "od" / "basis"; self.basis.mkdir()
        self.rezept = self.basis / "standort.json"
        self.rezept.write_text(json.dumps({"name": "od", "titel": "OpenData_X", "standortordner": "../eingaben",
                                           "export": {"rand": 50}, "wasser_t": 20.0}), encoding="utf-8")
        self.aufrufe = []

    def tearDown(self):
        shutil.rmtree(self.d)

    def export(self, verwendbar=True, code=0):
        def lauf(cmd, env):
            self.aufrufe.append((cmd, env["KC_SITE_ROOT"]))
            z = Path(cmd[cmd.index("--ziel") + 1]); z.mkdir(parents=True)
            (z / "paket.json").write_text('{"name": "OpenData_X"}', encoding="utf-8")
            (z / "export_bericht.json").write_text(json.dumps(
                {"zellen": [3, 2], "gebaeude": 1, "baeume": 0, "herkunft_anteile": {}, "verwendbar": verwendbar,
                 "befunde_pruefe": [] if verwendbar else ["kaputt"]}), encoding="utf-8")
            return subprocess.CompletedProcess(cmd, code)
        return lauf

    def test_quelle_ohne_angabe(self):
        self.assertEqual(sb.lies_rezept(self.rezept)["quelle"], "download")

    def test_bau_ins_projekt(self):
        with mock.patch.dict("os.environ", {"KC_DATEN": str(self.d)}):
            self.assertEqual(sb.main([str(self.rezept)], ausfuehren=self.export()), 0)
        ziel = self.d / "projekte" / "od" / "paket"
        cmd, root = self.aufrufe[0]
        self.assertEqual(Path(root), self.ort.resolve())
        self.assertIn("--kern-ebene", cmd); self.assertEqual(cmd[cmd.index("--rand") + 1], "50")
        self.assertEqual(cmd[cmd.index("--name") + 1], "OpenData_X")
        kopf = json.loads((ziel / "paket.json").read_text())
        self.assertEqual(kopf["wasser_t"], 20.0)
        summen = (ziel / "eingaben.sha256").read_text()
        self.assertIn("k.gpkg", summen); self.assertIn("hof.geojson", summen)
        self.assertTrue((ziel / "rezept.json").exists() and (ziel / "bericht.json").exists())

    def test_export_behaelt_utm_koordinaten_des_kerns(self):
        kern = [353819.0, 5644518.0, 353919.0, 5644618.0]
        rezept = sb.lies_rezept(self.rezept)
        rezept["export"] = {"kern": kern, "rand": 100}
        cmd, _ = sb.exportbefehl(rezept, self.d / "projekte" / "od" / "paket")
        i = cmd.index("--kern") + 1
        self.assertEqual(list(map(float, cmd[i:i + 4])), kern)

    def test_befund_bricht_ab_und_raeumt(self):
        with mock.patch.dict("os.environ", {"KC_DATEN": str(self.d)}):
            self.assertEqual(sb.main([str(self.rezept)], ausfuehren=self.export(verwendbar=False, code=1)), 1)
        self.assertEqual([x.name for x in (self.d / "projekte" / "od").iterdir() if x.name.startswith("paket")], [])


if __name__ == "__main__":
    unittest.main()
