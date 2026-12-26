"""scripts/varianten_umstellen.py (Schritt 4, Teil 4b-1 Punkt 7) mit erfundenen Beständen (keine Betriebsdaten)."""
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from web.tests import test_zugaenge_web  # noqa: F401  (Suchpfad wie die übrigen Webtests)
from klimacheck_web import zugaenge as za  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
KATALOG = {"hof": ["ist", "lehrer_plan", "gruppe_a_idee", "alt"], "frei": ["ist", "x"]}


def skript():
    spec = importlib.util.spec_from_file_location("varianten_umstellen", REPO / "scripts/varianten_umstellen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def bestand():
    """Projekt hof: Leitung, Gruppe A ohne Auswahl (sieht heute alles), Gruppe B mit Auswahl, ein Gast; Variante
    gruppe_a_idee von Gruppe A, lehrer_plan von der Leitung, alt ohne Ersteller."""
    d = za.leer()
    for i, login in enumerate(("leitung", "gruppe_a", "gruppe_b", "gast")):
        z = za.zugang_neu(login, "Startpasswort!9", "sus")
        z["id"] = f"{i:032x}"
        z["gast"] = login == "gast"
        d["zugaenge"][login] = z
    i = {k: z["id"] for k, z in d["zugaenge"].items()}
    p = za.projekt_neu("Hof", i["leitung"])
    p["mitglieder"] += [i["gruppe_a"], i["gruppe_b"], i["gast"]]
    p["variantenauswahl"] = {i["gruppe_b"]: {"sichtbar": ["ist", "lehrer_plan"], "bearbeitbar": []}}
    d["projekte"]["hof"] = p
    d["szenarioeigentum"] = {"hof/gruppe_a_idee": {"ersteller_id": i["gruppe_a"], "ersteller": "gruppe_a"},
                             "hof/lehrer_plan": {"ersteller_id": i["leitung"], "ersteller": "leitung"}}
    return za.pruefe(d)


class Varianten(unittest.TestCase):
    def setUp(self):
        self.m = skript()
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        self.datei = self.dir / "zugaenge.json"
        self.datei.write_text(json.dumps(bestand()), encoding="utf-8")
        self.katalog = patch.object(self.m, "katalog", return_value=KATALOG)
        self.katalog.start()

    def tearDown(self):
        self.katalog.stop()
        self.tmp.cleanup()

    def lauf(self, *args):
        aus, err = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(err):
            code = self.m.main(["--zugaenge", str(self.datei), "--daten", str(self.dir), *args])
        return code, aus.getvalue(), err.getvalue()

    def test_trockenlauf_vorschlag_und_anwenden(self):
        vorher = self.datei.read_bytes()
        code, aus, err = self.lauf("--plan", str(self.dir / "plan"))
        self.assertEqual(code, 0, err)
        self.assertEqual(self.datei.read_bytes(), vorher, "Trockenlauf ändert nichts")
        liste = json.loads((self.dir / "plan/aenderungsliste.json").read_text(encoding="utf-8"))
        a = next(e for e in liste["zugaenge"] if e["login"] == "gruppe_a")
        self.assertEqual(a["vorher"], KATALOG["hof"])
        self.assertEqual(a["nachher"], ["ist", "gruppe_a_idee"])
        self.assertEqual(a["verliert"], ["lehrer_plan", "alt"])
        # Gruppe B behält ihre Auswahl (gilt weiter); der Gast als Mitglied verlöre wie A (4b-1b) und steht in der Liste
        self.assertEqual([e["login"] for e in liste["zugaenge"]], ["gruppe_a", "gast"])
        g = liste["zugaenge"][1]
        self.assertTrue(g["gast"])
        self.assertEqual((g["nachher"], g["verliert"]), (["ist"], ["lehrer_plan", "gruppe_a_idee", "alt"]))
        self.assertEqual(liste["freigeben"], [{"projekt": "hof", "varianten": ["alt", "gruppe_a_idee", "lehrer_plan"]}])
        self.assertEqual(liste["leitung_nur_kopie"][0]["nur_kopie"], ["gruppe_a_idee"])
        self.assertNotIn("gruppe_a", aus.replace("gruppe_a_idee", ""), "Konsole nur mit Kennung")
        self.assertIn("Trockenlauf", aus)
        code, _, err = self.lauf("--anwenden", "--freigabe", "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("Freigabe passt nicht", err)
        self.assertEqual(self.datei.read_bytes(), vorher)
        code, aus, err = self.lauf("--anwenden", "--freigabe", liste["freigabe"])
        self.assertEqual(code, 0, err)
        d = json.loads(self.datei.read_text(encoding="utf-8"))
        self.assertTrue(d["szenarioeigentum"]["hof/lehrer_plan"]["freigegeben"])
        self.assertTrue(d["szenarioeigentum"]["hof/alt"]["freigegeben"])
        self.assertEqual(d["szenarioeigentum"]["hof/alt"]["ersteller_id"], "altbestand")
        self.assertTrue(d["szenarioeigentum"]["hof/gruppe_a_idee"]["freigegeben"])     # damit der Gast sie behält
        for login in ("gruppe_a", "gast"):
            z = d["zugaenge"][login]
            self.assertEqual([n for n in KATALOG["hof"] if za.szenario_sichtbar(d, z, "hof", n)], KATALOG["hof"])
        self.assertTrue(list((self.dir / "sicherungen").rglob("*")), "Sicherung angelegt")
        code, aus, _ = self.lauf()
        self.assertIn("Freigaben: 0", aus, "Danach nichts mehr vorzuschlagen")

    def test_betriebsdatei_abgewiesen(self):
        with patch.object(self.m.rz, "GESCHUETZT_ZUGAENGE", self.datei):
            code, _, err = self.lauf("--anwenden", "--freigabe", "0" * 64)
        self.assertEqual(code, 1)
        self.assertIn("Betriebs-Zugangsdatei", err)


if __name__ == "__main__":
    unittest.main()
