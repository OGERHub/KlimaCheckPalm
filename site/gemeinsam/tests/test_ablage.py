"""Datenablage (docs/ablage.md): daten.py, daten_manifest.py und die Prüfungen von projekt.py.

Keine fremden Bezüge; alle Daten werden im Temporärordner erzeugt."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from io import StringIO
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
import daten  # noqa: E402
import daten_manifest as dm  # noqa: E402
import projekt  # noqa: E402


class MitDatenordner(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()).resolve()
        self.alt = os.environ.get("KC_DATEN")
        os.environ["KC_DATEN"] = str(self.d)
        self.p = self.d / "projekte" / "p1"
        (self.p / "basis").mkdir(parents=True)
        (self.p / "eingaben").mkdir()
        (self.d / "gemeinsam" / "listen").mkdir(parents=True)

    def tearDown(self):
        if self.alt is None:
            os.environ.pop("KC_DATEN", None)
        else:
            os.environ["KC_DATEN"] = self.alt
        shutil.rmtree(self.d)

    @staticmethod
    def still(f, *a):
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            return f(*a)


class Daten(MitDatenordner):
    def test_pfade_und_schluessel(self):
        self.assertEqual(daten.wurzel(), self.d)
        self.assertEqual(daten.projekt("p1"), self.p)
        self.assertEqual(daten.gemeinsam(), self.d / "gemeinsam")
        self.assertEqual(daten.projekt_von(self.p / "basis" / "standort.json"), self.p)
        self.assertIsNone(daten.projekt_von(self.d / "gemeinsam" / "listen" / "a.csv"))
        self.assertEqual(daten.schluessel(self.p / "eingaben" / "m.inx"), "daten:projekte/p1/eingaben/m.inx")
        self.assertEqual(daten.schluessel(daten.CODE / "docs" / "ablage.md"), "docs/ablage.md")


class Manifest(MitDatenordner):
    def test_schreiben_pruefen(self):
        gross = self.p / "eingaben" / "m.tif"
        gross.write_bytes(b"tif")
        (self.p / "basis" / "standort.json").write_text("{}", encoding="utf-8")
        self.assertEqual(self.still(dm.pruefen, self.p), 1)              # nicht gelistet
        self.still(dm.schreiben, self.p)
        zeilen = (self.p / dm.NAME).read_text(encoding="utf-8").splitlines()
        self.assertEqual([z.split("  ")[1] for z in zeilen], ["eingaben/m.tif"])   # nur große Dateien
        self.assertEqual(self.still(dm.pruefen, self.p), 0)
        gross.write_bytes(b"anders")
        self.assertEqual(self.still(dm.pruefen, self.p), 1)              # geändert
        gross.unlink()
        self.assertEqual(self.still(dm.pruefen, self.p), 1)              # fehlt

    def test_bereiche(self):
        (self.d / "pakete" / "alt").mkdir(parents=True)
        self.assertEqual(dm.bereiche([]), [self.p, self.d / "gemeinsam", self.d / "pakete" / "alt"])

    def test_gitignore(self):
        self.assertEqual(self.still(dm.gitignore), 0)
        text = (self.d / ".gitignore").read_text(encoding="utf-8")
        self.assertIn("*.inx\n", text)
        self.assertIn("\narchiv/\n", text)                                  # Archiv nicht in git (H5, 23.12.2026)
        self.assertIn(".sicherung/\n", text)
        self.assertEqual(self.still(dm.gitignore), 0)                    # gleich: nichts zu tun
        (self.d / ".gitignore").write_text("eigen\n", encoding="utf-8")
        self.assertEqual(self.still(dm.gitignore), 1)                    # abweichend: bleibt stehen
        self.assertEqual((self.d / ".gitignore").read_text(encoding="utf-8"), "eigen\n")


class Projekt(MitDatenordner):
    def rezept(self, **k):
        r = {"titel": "T", "klima": [{"name": "h", "art": "ideal", "profil": "heisser_tag", "tag": "2026-07-20"}],
             "rechnung": ["oberflaeche_standard"]}
        r.update(k)
        (self.p / "projekt.json").write_text(json.dumps(r), encoding="utf-8")

    def test_lies_mit_vorgaben(self):
        self.rezept()
        r = projekt.lies("p1")
        self.assertEqual((r["name"], r["basis"], r["varianten"], r["batch"]),
                         ("p1", "basis/standort.json", [], "p1_projekt"))
        self.assertEqual(projekt.lies(str(self.p / "projekt.json"))["_ordner"], self.p)

    def test_faelle(self):
        self.rezept(varianten=["v1"], rechnung=["oberflaeche_standard", "les_standard"])
        f = projekt.faelle(projekt.lies("p1"))
        self.assertEqual(len(f), 2 * 1 * 2)
        e = f[0]["einstellungen"]
        self.assertEqual((f[0]["szenario"], e["antrieb"], e["tag"], e["modus"]),
                         ("ist", "heisser_tag", "2026-07-20", "oberflaeche"))

    def test_vergleichbar_nach_umzug(self):
        # Batches speichern den absoluten Pfad der Messreihe; nach einem Umzug zählt nur der Dateiname
        alt = {"modus": "les", "antrieb_reihe": "/home/a/dev/klimacheck_daten/projekte/p/klima/x/r_protokoll.json"}
        neu = dict(alt, antrieb_reihe="/daten/projekte/p/klima/x/r_protokoll.json")
        self.assertEqual(projekt.vergleichbar(alt), projekt.vergleichbar(neu))
        self.assertEqual(projekt.vergleichbar({"modus": "les"}), {"modus": "les"})

    def test_abgelehnt(self):
        for k in ({"varianten": ["ist"]},
                  {"klima": [{"name": "h", "art": "ideal", "profil": "x", "werte": {"t_max": 30}}]},
                  {"klima": [{"name": "m", "art": "messung"}]},
                  {"klima": [{"name": "m", "art": "messung", "rezept": "klima/a.json", "reihe": "klima/m/m_protokoll.json"}]},
                  {"rechnung": ["gibt_es_nicht"]},
                  {"rechnung": []}):
            self.rezept(**k)
            with self.assertRaises(SystemExit, msg=k):
                projekt.lies("p1")
        with self.assertRaises(SystemExit):
            projekt.lies("fehlt")

    def test_fertige_reihe(self):
        kl = {"name": "m", "art": "messung", "reihe": "klima/m/m_protokoll.json", "tag": "2015-07-09"}
        self.rezept(klima=[kl])
        r = projekt.lies("p1")
        self.assertEqual(projekt.messreihe(r, r["klima"][0]), self.p / "klima" / "m" / "m_protokoll.json")
        self.assertNotIn("wind_min", projekt.einstellungen(r, r["klima"][0], "oberflaeche_standard"))
        self.rezept(klima=[dict(kl, wind_min=0)])
        r = projekt.lies("p1")
        self.assertEqual(projekt.einstellungen(r, r["klima"][0], "oberflaeche_standard")["wind_min"], 0.0)
        self.rezept(klima=[{"name": "h", "art": "ideal", "profil": "x", "tag": "2026-07-20", "wind_min": 0}])
        with self.assertRaises(SystemExit):
            projekt.lies("p1")

    def test_entfallene_reihe_meldet_beim_laden(self):
        # DECISIONS W6: Verweis auf einen mit dem Schnitt 0.2 entfallenen TRY-Auszug: Meldung, keine Umstellung
        kl = {"name": "alt", "art": "messung", "reihe": "../liebig/klima/try2015_hitze/try2015_hitze_protokoll.json",
              "tag": "2015-07-10"}
        self.rezept(klima=[kl, {"name": "m", "art": "messung", "reihe": "klima/m/m_protokoll.json", "tag": "2015-07-09"}])
        fehler = StringIO()
        with redirect_stdout(StringIO()), redirect_stderr(fehler):
            r = projekt.lies("p1")
        self.assertEqual(fehler.getvalue().count("Reihe mit dem Schnitt 0.2 entfallen, Gesamtreihe mit Periode verwenden"), 1)
        self.assertIn("../liebig/klima/try2015_hitze/try2015_hitze_protokoll.json", fehler.getvalue())
        self.assertEqual(r["klima"][0], kl)                          # nicht umgestellt
        self.assertEqual(json.loads((self.p / "projekt.json").read_text(encoding="utf-8"))["klima"][0], kl)


if __name__ == "__main__":
    unittest.main()
