"""Nutzerverwaltung Schritt 3a/3b: Umstellung auf Mitgliedschaft (Zugangsmodell 3), DECISIONS 14.12.2026.

Kernaussage: Jeder Zugang sieht nach der Umstellung dieselben Projekte, Varianten und Ist-Stände und kann dieselben
Varianten bearbeiten wie vorher; Ausnahmen entstehen nur durch eine ausdrückliche Entscheidung (Projektleitung) und
stehen in der Änderungsliste.
"""
import copy
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))

from klimacheck_web import mitgliedschaft as mg, zugaenge as za  # noqa: E402

KATALOG = {"p1": ["ist", "a", "b"], "p2": ["ist", "c"], "p3": ["ist", "d"], "p4": ["ist"],
           "legacy_hof": ["ist", "eigen", "fremd"]}
szenarien = KATALOG.__getitem__
# Läufe je Projekt, Variante und Zustand, dazu einer ohne Projekt; Ersteller und Stamm setzt bestand().
LAEUFE = [{"fall": f"kc_{sid}_{sz}_{int(f)}", "projekt": sid, "szenario": sz, "fertig": f}
          for sid, namen in KATALOG.items() for sz in namen for f in (True, False)] + \
         [{"fall": "kb_ohne_projekt", "projekt": None, "szenario": None, "fertig": True}]


def bestand():
    d = mg.leer2()
    d["bereiche"]["b2"] = {"name": "Zweiter Bereich", "obergruppe": None}
    for login, bereich in (("eigner", "b2"), ("mitglied", "haupt"), ("teiler", "haupt"), ("bereichler", "b2"),
                           ("gast", "haupt"), ("autor", "haupt")):
        d["zugaenge"][login] = mg.zugang2(login, "forschung", bereich=bereich)
    d["zugaenge"]["gast"]["gast"] = True
    i = {l: z["id"] for l, z in d["zugaenge"].items()}
    d["projekte"] = {
        "p1": {"eigentuemer": i["eigner"], "bereich": "b2", "freigabe": "alle", "kopie_von": None,
               "szenariofreigaben": {i["mitglied"]: {"sichtbar": ["ist", "a"], "bearbeitbar": ["a"]},
                                     i["gast"]: {"sichtbar": ["ist"], "bearbeitbar": []}}},
        "p2": {"eigentuemer": i["eigner"], "bereich": "b2", "freigabe": "bereich", "kopie_von": None},
        "p3": {"eigentuemer": i["mitglied"], "bereich": "haupt", "freigabe": "keine", "kopie_von": "p1"},
        "verwaist": {"eigentuemer": i["teiler"], "bereich": "haupt", "freigabe": "keine", "kopie_von": None},
    }
    d["szenarioeigentum"] = {"legacy_hof/eigen": {"ersteller_id": i["autor"], "ersteller": "autor"}}
    d["legacy"]["stamm_laeufe"] = ["kc_legacy_hof_ist_1", "kc_legacy_hof_ist_0", "kc_legacy_hof_fremd_1"]
    d["laufordnung"] = {f: {"ersteller_id": i[l], "ersteller": l} for f, l in (
        ("kc_legacy_hof_eigen_0", "autor"), ("kc_p1_b_0", "eigner"), ("kc_p2_c_0", "teiler"), ("kb_ohne_projekt", "teiler"))}
    d["zugaenge"]["gast"]["startprojekt"] = "p1"
    d["zugaenge"]["teiler"]["startprojekt"] = "p3"                     # heute nicht sichtbar -> entfällt
    return mg.pruefe2(d), i


class Umstellung(unittest.TestCase):
    def setUp(self):
        self.alt, self.i = bestand()
        self.neu, self.herkunft = mg.umstellen(self.alt, list(KATALOG), szenarien)

    def test_jeder_zugang_sieht_vorher_und_nachher_dasselbe(self):
        for login, z in self.alt["zugaenge"].items():
            with self.subTest(login=login):
                vorher = mg.sicht_modell2(self.alt, z, list(KATALOG), szenarien)
                nachher = mg.sicht(self.neu, self.neu["zugaenge"][login], list(KATALOG), szenarien)
                self.assertEqual(mg.vergleich(vorher, nachher), [])
                self.assertEqual(set(vorher), set(nachher))                          # dieselben Projekte
                for sid in vorher:                                                   # Varianten, Ist, Bearbeitung
                    self.assertEqual(vorher[sid]["sichtbar"], nachher[sid]["sichtbar"])
                    # Projektleitung ändert das Ist auch geteilt oder als Kopie (creu 26.12.2026), sonst gleich
                    extra = ["ist"] if nachher[sid]["art"] == "leitung" and "ist" not in vorher[sid]["bearbeitbar"] else []
                    self.assertEqual(extra + vorher[sid]["bearbeitbar"], nachher[sid]["bearbeitbar"])
        # Die Probe ist nicht leer: jede heutige Beziehung kommt vor
        arten = {r for z in self.alt["zugaenge"].values()
                 for r in (v["art"] for v in mg.sicht_modell2(self.alt, z, list(KATALOG), szenarien).values())}
        self.assertEqual(arten, {"eigentum", "zugewiesen", "vorlage", "legacy", "legacy_stamm"})

    def test_jeder_zugang_sieht_vorher_und_nachher_dieselben_laeufe(self):
        geprueft = 0
        for login, z in self.alt["zugaenge"].items():
            n = self.neu["zugaenge"][login]
            for l in LAEUFE:
                with self.subTest(login=login, fall=l["fall"]):
                    args = (l["fall"], l["projekt"], l["szenario"], l["fertig"])
                    self.assertEqual(mg.lauf_sichtbar2(self.alt, z, *args), za.lauf_sichtbar(self.neu, n, *args))
                    geprueft += mg.lauf_sichtbar2(self.alt, z, *args)
        self.assertGreater(geprueft, 20)

    def test_eigener_lauf_eines_mitglieds_ist_die_einzige_mehrsicht(self):
        alt = copy.deepcopy(self.alt)
        alt["laufordnung"]["kc_p1_a_0"] = {"ersteller_id": self.i["mitglied"], "ersteller": "mitglied"}
        neu, _ = mg.umstellen(alt, list(KATALOG), szenarien)
        args = ("kc_p1_a_0", "p1", "a", False)
        self.assertFalse(mg.lauf_sichtbar2(alt, alt["zugaenge"]["mitglied"], *args))     # zugewiesen: nur fertige
        self.assertTrue(za.lauf_sichtbar(neu, neu["zugaenge"]["mitglied"], *args))        # Mitglied: auch eigene

    def test_datenformat(self):
        i, p = self.i, self.neu["projekte"]
        self.assertEqual(p["p1"]["projektleitung"], i["eigner"])
        self.assertEqual(p["p1"]["mitglieder"], sorted([i["eigner"], i["mitglied"], i["gast"]]))
        self.assertEqual(p["p1"]["geteilt_mit"], "alle")                           # Freigabe alle
        self.assertEqual(p["p2"]["geteilt_mit"], [i["bereichler"]])                # Freigabe Bereich: die Sehenden
        self.assertEqual(p["p3"]["geteilt_mit"], [])
        self.assertEqual((p["legacy_hof"]["projektleitung"], p["legacy_hof"]["geteilt_mit"]), (None, "alle"))
        self.assertEqual(p["legacy_hof"]["variantenauswahl"],
                         {i["gast"]: {"sichtbar": ["ist"], "bearbeitbar": []},
                          i["autor"]: {"sichtbar": ["eigen", "ist"], "bearbeitbar": ["eigen"]}})
        self.assertEqual(p["legacy_hof"]["geteilte_laeufe"], ["kc_legacy_hof_ist_1", "kc_legacy_hof_ist_0", "kc_legacy_hof_fremd_1"])
        self.assertIn("verwaist", p)                                               # bleibt bis zur Entscheidung
        self.assertNotIn("bereiche", self.neu)
        self.assertNotIn("legacy", self.neu)
        for z in self.neu["zugaenge"].values():
            self.assertFalse(set(mg.ENTFALLEN_ZUGANG) & set(z))
        self.assertTrue(self.neu["zugaenge"]["gast"]["gast"])                      # Gaststatus bleibt
        self.assertEqual(self.neu["zugaenge"]["gast"]["startprojekt"], "p1")
        self.assertIsNone(self.neu["zugaenge"]["teiler"]["startprojekt"])
        self.assertEqual(self.herkunft["p2"][i["bereichler"]], "Freigabe Bereich -> geteilt")

    def test_formatpruefung_weist_ungueltiges_ab(self):
        for aendern in (lambda d: d["projekte"]["p1"].update(projektleitung="fremd"),
                        lambda d: d["projekte"]["p1"]["mitglieder"].remove(self.i["eigner"]),
                        lambda d: d["projekte"]["p2"].update(geteilt_mit=[self.i["eigner"]]),
                        lambda d: d["projekte"]["p2"].update(geteilt_mit="bereich"),
                        lambda d: d["projekte"]["p3"]["variantenauswahl"].update({self.i["teiler"]: {"sichtbar": [], "bearbeitbar": []}}),
                        lambda d: d["zugaenge"]["eigner"].update(bereich="haupt"),
                        lambda d: d.update(legacy={})):
            d = copy.deepcopy(self.neu)
            aendern(d)
            with self.assertRaises(ValueError):
                mg.pruefe(d)

    def test_projektleitung_als_entscheidung_steht_als_unterschied_da(self):
        neu, h = mg.umstellen(self.alt, list(KATALOG), szenarien, {"p4": self.i["teiler"]})
        z = self.alt["zugaenge"]["teiler"]
        u = mg.vergleich(mg.sicht_modell2(self.alt, z, list(KATALOG), szenarien),
                         mg.sicht(neu, neu["zugaenge"]["teiler"], list(KATALOG), szenarien))
        self.assertEqual([(x["projekt"], x["nachher"], x["sichtbar_mehr"]) for x in u], [("p4", "leitung", ["ist"])])
        self.assertEqual(h["p4"][self.i["teiler"]], "Entscheidung -> Projektleitung")
        with self.assertRaises(ValueError):                                    # Projekt mit Eigentümer
            mg.umstellen(self.alt, list(KATALOG), szenarien, {"p1": self.i["teiler"]})

    def test_nur_zugewiesen_ohne_gast_wird_als_unterschied_gemeldet(self):
        alt = copy.deepcopy(self.alt)
        alt["zugaenge"]["teiler"]["nur_zugewiesen"] = True
        neu, _ = mg.umstellen(alt, list(KATALOG), szenarien)
        u = mg.vergleich(mg.sicht_modell2(alt, alt["zugaenge"]["teiler"], list(KATALOG), szenarien),
                         mg.sicht(neu, neu["zugaenge"]["teiler"], list(KATALOG), szenarien))
        self.assertTrue(u and all(x["sichtbar_mehr"] for x in u))


class Skript(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location("mitgliedschaft_umstellen", REPO / "scripts/mitgliedschaft_umstellen.py")
        self.m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.m)
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        self.zugaenge = self.r / "benutzer_profile.json"
        self.zugaenge.write_text(json.dumps(bestand()[0]))
        self.zugaenge.chmod(0o600)
        self.katalog = patch.object(self.m, "katalog", return_value=(list(KATALOG), szenarien, lambda sid: [], LAEUFE))
        self.katalog.start()

    def tearDown(self):
        self.katalog.stop()
        self.tmp.cleanup()

    def lauf(self, *args, zugaenge=None):
        aus, err = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(err):
            code = self.m.main(["--zugaenge", str(zugaenge or self.zugaenge), "--daten", str(self.r), *args])
        return code, aus.getvalue(), err.getvalue()

    def test_trockenlauf_schreibt_nichts_und_die_freigabe_ist_stabil(self):
        vorher = self.zugaenge.read_bytes()
        code, aus, _ = self.lauf("--plan", str(self.r / "plan"))
        self.assertEqual(code, 0)
        self.assertEqual(self.zugaenge.read_bytes(), vorher)
        liste = json.loads((self.r / "plan/aenderungsliste.json").read_text())
        self.assertTrue(all(z["sicht"] == "gleich" for z in liste["zugaenge"]))
        self.assertIn("andere Sicht: –", aus)
        self.assertIn(liste["freigabe"], aus)
        self.assertIn(liste["freigabe"], self.lauf()[1])                       # gleicher Bestand, gleiche Freigabe
        self.assertEqual(self.lauf("--plan", str(self.r / "plan"))[0], 1)      # Planordner nie überschreiben
        self.assertNotEqual(liste["freigabe"], self.lauf("--projektleitung", "p4=teiler")[1].split("SHA-256): ")[1][:64])
        self.assertEqual(self.lauf("--projektleitung", "p4=niemand")[0], 1)

    def test_eintraege_ohne_katalogprojekt_und_ohne_daten_entfallen(self):
        code, aus, _ = self.lauf("--plan", str(self.r / "plan"))
        self.assertEqual(code, 0)
        liste = json.loads((self.r / "plan/aenderungsliste.json").read_text())
        self.assertEqual(liste["entfallen"], ["verwaist"])
        self.assertIn("Entfallende Projekteinträge (kein Katalogprojekt, keine Daten): verwaist", aus)
        with patch.object(self.m, "katalog", return_value=(list(KATALOG), szenarien,
                                                           lambda sid: ["projekte/verwaist"] if sid == "verwaist" else [], LAEUFE)):
            code, aus, _ = self.lauf()
        self.assertIn("Entfallende Projekteinträge (kein Katalogprojekt, keine Daten): –", aus)
        with self.assertRaises(ValueError):                                     # Katalogprojekte entfallen nie
            mg.umstellen(bestand()[0], list(KATALOG), szenarien, entfernen={"p1"})

    def test_nie_auf_die_betriebsdatei(self):
        vorher = self.zugaenge.read_bytes()
        freigabe = self.lauf()[1].split("SHA-256): ")[1][:64]
        self.assertEqual(self.lauf("--anwenden", "--freigabe", "0" * 64)[0], 1)
        with patch.object(self.m, "GESCHUETZT_ZUGAENGE", self.zugaenge):
            code, _, err = self.lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 1)
        self.assertIn("Betriebs-Zugangsdatei", err)
        self.assertEqual(self.zugaenge.read_bytes(), vorher)
        self.assertFalse((self.r / "sicherungen").exists())

    def test_betriebsdateien_nur_ohne_laufenden_server_und_bei_gleicher_sicht(self):
        vorher = self.zugaenge.read_bytes()
        freigabe = self.lauf()[1].split("SHA-256): ")[1][:64]
        with patch.object(self.m, "GESCHUETZT_ZUGAENGE", self.zugaenge):
            with patch.object(self.m.betriebsdateien, "server_auf", return_value=[4711]):
                code, _, err = self.lauf("--anwenden", "--freigabe", freigabe, "--betriebsdateien")
            self.assertEqual(code, 1)
            self.assertIn("Server läuft noch", err)
            self.assertEqual(self.zugaenge.read_bytes(), vorher)
            anders = self.m.plan_erstellen
            def mit_unterschied(*a, **k):
                plan = anders(*a, **k)
                plan["liste"]["zugaenge"][0]["sicht"] = "anders"
                return plan
            with patch.object(self.m.betriebsdateien, "server_auf", return_value=[]), \
                    patch.object(self.m, "plan_erstellen", mit_unterschied):
                code, _, err = self.lauf("--anwenden", "--freigabe", freigabe, "--betriebsdateien")
            self.assertEqual(code, 1)
            self.assertIn("dieselbe Sicht", err)
            self.assertEqual(self.zugaenge.read_bytes(), vorher)
            with patch.object(self.m.betriebsdateien, "server_auf", return_value=[]):
                code, _, err = self.lauf("--anwenden", "--freigabe", freigabe, "--betriebsdateien")
            self.assertEqual(code, 0, err)
        self.assertEqual(mg.pruefe(json.loads(self.zugaenge.read_text()))["version"], 3)

    def test_anwenden_sichert_und_schreibt_modell_3(self):
        freigabe = self.lauf()[1].split("SHA-256): ")[1][:64]
        vorher = self.zugaenge.read_bytes()
        code, _, err = self.lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 0, err)
        neu = mg.pruefe(json.loads(self.zugaenge.read_text()))
        self.assertEqual(neu["version"], 3)
        self.assertNotIn("verwaist", neu["projekte"])
        self.assertEqual(oct(self.zugaenge.stat().st_mode & 0o777), "0o600")
        [ordner] = (self.r / "sicherungen").iterdir()
        self.assertRegex(ordner.name, r"^\d{8}T\d{6}Z-mitgliedschaft$")
        self.assertEqual((ordner / self.zugaenge.name).read_bytes(), vorher)
        self.assertEqual(sorted(self.r.glob("*.vor-*")), [])
        self.assertEqual(self.lauf()[0], 1)                                     # schon Modell 3: kein zweiter Lauf

if __name__ == "__main__":
    unittest.main()
