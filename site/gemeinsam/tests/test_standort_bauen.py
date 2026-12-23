"""Rezeptläufer standort_bauen.py: Abbruch ohne Schaden, sicherer Tausch, Prüfsummen; nur Quelle download.

Fremder Bezug: die Prüfsummen werden gegen GNU coreutils `sha256sum` geprüft; der Export ist hier ersetzt, damit
der Test ohne rasterio läuft."""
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


class TestStandortBauen(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.ort = self.d / "ort"; (self.ort / "data").mkdir(parents=True)
        (self.ort / "standort.json").write_text(json.dumps({"name": "p", "gpkg": "data/k.gpkg"}), encoding="utf-8")
        (self.ort / "data" / "k.gpkg").write_bytes(b"gpkg")
        self.ziel = self.d / "pakete" / "p"
        self.ziel.mkdir(parents=True); (self.ziel / "paket.json").write_text('{"name": "alt"}', encoding="utf-8")
        self.rezept = self.d / "r.json"

    def tearDown(self):
        shutil.rmtree(self.d)

    def schreibe_rezept(self, **extra):
        r = {"name": "p", "titel": "Neu", "standortordner": str(self.ort), "ziel": str(self.ziel)}
        r.update(extra)
        self.rezept.write_text(json.dumps(r), encoding="utf-8")

    def lauf(self, *args):
        def export(cmd, env):
            z = Path(cmd[cmd.index("--ziel") + 1]); z.mkdir(parents=True)
            (z / "paket.json").write_text('{"name": "Neu"}', encoding="utf-8")
            (z / "export_bericht.json").write_text(json.dumps({"zellen": [2, 2], "gebaeude": 1, "baeume": 0,
                                                               "herkunft_anteile": {}, "verwendbar": True}))
            return subprocess.CompletedProcess(cmd, 0)
        return sb.main([str(self.rezept), *args], ausfuehren=export)

    def test_nur_quelle_download(self):
        """Projektleiter 22.12.2026: andere Quellen als download brechen ab; das Ziel bleibt unberührt."""
        self.assertEqual(sb.PFLICHT, {"download": ("name", "standortordner")})
        for extra in ({"quelle": "envimet"}, {"quelle": "anders"}):
            self.schreibe_rezept(**extra)
            with self.assertRaises(SystemExit):
                self.lauf()
        self.rezept.write_text(json.dumps({"name": "p", "ziel": str(self.ziel)}), encoding="utf-8")
        with self.assertRaises(SystemExit):                                   # Pflichtfeld standortordner
            self.lauf()
        self.assertEqual(json.loads((self.ziel / "paket.json").read_text())["name"], "alt")

    def test_fehlende_eingabe_laesst_ziel_unberuehrt(self):
        (self.ort / "data" / "k.gpkg").unlink()
        self.schreibe_rezept()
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
        datei = self.ort / "data" / "k.gpkg"
        ext = subprocess.run(["sha256sum", str(datei)], capture_output=True, text=True).stdout.split()[0]
        self.assertEqual(sb.sha256(datei), ext)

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
