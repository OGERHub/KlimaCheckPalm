"""Ablegen in den Datenordner (Schicht 2) und Rohpaket mit Prüfung (Schicht 3); ohne netCDF4 und rasterio."""
import json
import subprocess
import sys
import tarfile
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "site" / "gemeinsam" / "scripts"))
from klimacheck_web import ablegen, export  # noqa: E402
import lauf_paket  # noqa: E402
from test_bericht import falsches_feld, falsches_meta, job  # noqa: E402
from klimacheck_web import ergebnisse  # noqa: E402


def fertig(wurzel: Path, fall: str, sid: str = "s") -> Path:
    j = job(wurzel, fall, 0.0)
    fj = json.loads((j / f"{fall}_fall.json").read_text()); fj["standort_id"] = sid
    (j / f"{fall}_fall.json").write_text(json.dumps(fj))
    (j / "OUTPUT").mkdir(); (j / "OUTPUT" / f"{fall}_xy.000.nc").write_bytes(b"CDF\x02 roh")
    (j / "FERTIG").write_text("")
    return j


def falscher_export(sp, fall, ziel):
    Path(ziel).mkdir(parents=True); (Path(ziel) / "utci.tif").write_bytes(b"tif"); return Path(ziel)


@mock.patch.object(ergebnisse, "feld", falsches_feld)
@mock.patch.object(ergebnisse, "meta", falsches_meta)
@mock.patch.object(export, "exportieren", falscher_export)
class Ablegen(unittest.TestCase):
    def test_gleichzeitige_git_eintraege(self):
        with tempfile.TemporaryDirectory(dir="/tmp") as t:
            daten = Path(t)
            subprocess.run(["git", "init", "-q", str(daten)], check=True)
            for k, v in (("user.name", "t"), ("user.email", "t@t")):
                subprocess.run(["git", "-C", str(daten), "config", k, v], check=True)
            ziele = []
            for n in range(3):
                ziel = daten / f"fall_{n}"
                ziel.mkdir()
                (ziel / "bericht.txt").write_text(str(n))
                ziele.append(ziel)
            (daten / "fremd.txt").write_text("nicht eintragen")
            with ThreadPoolExecutor(max_workers=3) as pool:
                ergebnisse = list(pool.map(lambda z: ablegen._git(daten, z, z.name), ziele))
            self.assertEqual(ergebnisse, ["eingetragen"] * 3)
            log = subprocess.check_output(["git", "-C", str(daten), "rev-list", "--count", "HEAD"], text=True)
            self.assertEqual(log.strip(), "3")
            status = subprocess.check_output(["git", "-C", str(daten), "status", "--porcelain"], text=True)
            self.assertEqual(status.strip(), "?? fremd.txt")

    def test_projekt_einmalig_und_git(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); jobs, daten = t / "JOBS", t / "daten"
            (daten / "projekte" / "s").mkdir(parents=True)
            subprocess.run(["git", "init", "-q", str(daten)], check=True)
            for k, v in (("user.name", "t"), ("user.email", "t@t")):
                subprocess.run(["git", "-C", str(daten), "config", k, v], check=True)
            (daten / "fremd.txt").write_text("nicht anfassen")
            j = fertig(jobs, "a")
            for name in ("a_rezept.json", "a_kennzeichnung.json", "a_antrieb_reihe.json", "a_domain.nc"):
                (j / name).write_text(json.dumps({"test": name}))
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=daten))
            r = ablegen.ablegen(sp, "a", git=True)
            ziel = daten / "projekte" / "s" / "ergebnisse" / "a"
            self.assertEqual((r["status"], r["git"], r["fehler"]), ("abgelegt", "eingetragen", {}))
            m = json.loads((ziel / "ablage.json").read_text())
            self.assertIn("a_bericht.html", m["dateien"])
            self.assertIn("lauf/a_parin.000", m["dateien"])
            for name in ("a_rezept.json", "a_kennzeichnung.json", "a_antrieb_reihe.json", "a_domain.nc"):
                self.assertEqual((ziel / "lauf" / name).read_bytes(), (j / name).read_bytes())
                self.assertIn("lauf/"+name, m["dateien"])
            self.assertIn("analyse/utci.tif", m["dateien"])
            self.assertEqual(m["bericht_sha256"], ablegen.br.sha256(jobs / "a" / "a_bericht.json"))
            st = subprocess.run(["git", "-C", str(daten), "status", "--short"], capture_output=True, text=True).stdout
            self.assertEqual(st.strip(), "?? fremd.txt")          # nur der Ergebnisordner wurde eingetragen
            self.assertEqual(ablegen.ablegen(sp, "a")["status"], "schon abgelegt")

    def test_herunterladen(self):
        """lieferung.py: Stand, ZIP der Ergebnisse, Rohpaket im Hintergrund (lauf_paket.py)."""
        import time
        import zipfile
        from klimacheck_web import lieferung
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); jobs, daten = t / "JOBS", t / "daten"
            (daten / "projekte" / "s").mkdir(parents=True)
            fertig(jobs, "a")
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=daten), daten=daten,
                                 lauf_status=lambda f: {"zustand": "fertig"})
            st = lieferung.stand(sp, "a")
            self.assertFalse(st["ergebnisse"]["vorhanden"])
            with self.assertRaisesRegex(ValueError, "noch nicht abgelegt"):
                lieferung.ergebnisse_zip(sp, "a")
            ablegen.ablegen(sp, "a")
            st = lieferung.stand(sp, "a")
            self.assertEqual(st["ergebnisse"]["ordner"], "projekte/s/ergebnisse/a")
            z = lieferung.ergebnisse_zip(sp, "a")
            try:
                namen = zipfile.ZipFile(z).namelist()
            finally:
                z.unlink()
            self.assertIn("a/ablage.json", namen)
            self.assertIn("a/analyse/utci.tif", namen)
            self.assertFalse(st["rohpaket"]["fertig"])
            lieferung.roh_packen(sp, "a")
            for _ in range(100):
                if lieferung.stand(sp, "a")["rohpaket"]["fertig"]:
                    break
                time.sleep(0.1)
            r = lieferung.stand(sp, "a")["rohpaket"]
            self.assertTrue(r["fertig"], (t / "LIEFERUNG" / "a_roh.log").read_text())
            self.assertEqual(r["sha256"], lauf_paket.sha256(t / "LIEFERUNG" / "a_roh.tar"))

    def test_ohne_projekt_und_nicht_fertig(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); jobs, daten = t / "JOBS", t / "daten"
            fertig(jobs, "b", sid="fehlt")
            job(jobs, "c", 0.0)
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=daten))
            self.assertEqual(ablegen.ablegen(sp, "b")["ziel"], str(daten / "ergebnisse" / "b"))
            self.assertIn("nicht fertig", ablegen.ablegen(sp, "c")["status"])


class Auswahl(unittest.TestCase):
    def test_batch_projekt_alle(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); jobs, bat = t / "JOBS", t / "batches"
            fertig(jobs, "a", "p1"); fertig(jobs, "b", "p2"); job(jobs, "c", 0.0)
            (bat / "x").mkdir(parents=True)
            (bat / "x" / "batch.json").write_text(json.dumps({"eintraege": [{"fall": "a"}, {"fall": "c"}]}))
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, batches=bat))
            self.assertEqual(ablegen.auswahl(sp, ["x"]), ["a"])          # c ist nicht fertig
            self.assertEqual(ablegen.auswahl(sp, projekt="p2"), ["b"])
            self.assertEqual(ablegen.auswahl(sp, alle=True), ["a", "b"])
            with self.assertRaises(SystemExit):
                ablegen.auswahl(sp, ["fehlt"])


@mock.patch.object(ergebnisse, "feld", falsches_feld)
@mock.patch.object(ergebnisse, "meta", falsches_meta)
class Rohpaket(unittest.TestCase):
    def test_packen_entpacken_pruefen(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); j = fertig(t / "JOBS", "a")
            ablegen.br.bericht(j, "a")
            tar = lauf_paket.packen(j, t / "LIEFERUNG")
            self.assertIn(lauf_paket.sha256(tar), (t / "LIEFERUNG" / "a_roh.sha256").read_text())
            with tarfile.open(tar) as x:
                x.extractall(t / "empfang")
            self.assertEqual(lauf_paket.pruefen(t / "empfang" / "a", None), 0)
            (t / "empfang" / "a" / "OUTPUT" / "a_xy.000.nc").write_bytes(b"geaendert")
            self.assertEqual(lauf_paket.pruefen(t / "empfang" / "a", None), 1)


if __name__ == "__main__":
    unittest.main()
