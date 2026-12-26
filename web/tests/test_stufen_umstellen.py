"""scripts/stufen_umstellen.py (Teil 4a-C Punkt 8) mit erfundenen Beständen (keine Betriebsdaten)."""
import copy
import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from web.tests import test_zugaenge_web  # noqa: F401  (Suchpfad wie die übrigen Webtests)
from klimacheck_web import profile  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def skript():
    spec = importlib.util.spec_from_file_location("stufen_umstellen", REPO / "scripts/stufen_umstellen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def bestand():
    """Rollen wie vor Teil 4a-C: Lehrkraft mit „wahl“ und LES, SuS im Unterricht mit LES, dazu ein eigenes Profil mit
    fester LES im Unterricht, ein Profil ohne Stufe und ein Kurs mit fester LES."""
    v = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]
    lehrkraft = copy.deepcopy(v["lehrkraft"])
    lehrkraft["darstellung"]["ablauf"] = "wahl"
    lehrkraft["rechnung"] = {"profil": "les_standard", "werte": {}, "veraenderbar": None}
    lehrkraft.pop("expertenmodus", None)
    sus = copy.deepcopy(v["sus"])
    sus["darstellung"]["ablauf"] = "unterricht"
    sus["rechnung"] = {"profil": "les_standard", "werte": {}, "veraenderbar": []}
    klasse7 = {**copy.deepcopy(v["sus"]), "titel": "Klasse 7 Stadtklima"}
    klasse7["darstellung"]["ablauf"] = "unterricht"
    klasse7["rechnung"] = {"profil": "les_standard", "werte": {"modus": "les", "ensemble": 2}, "veraenderbar": []}
    werkstatt = {**copy.deepcopy(v["offen"]), "titel": "Werkstatt"}
    kurs = {**copy.deepcopy(v["sus"]), "titel": "Kursentwurf"}
    kurs["darstellung"].update(ablauf="unterricht", lernpfad={"id": "schulhof_hitze", "projekt": "hof", "basis": "ist_1", "massnahme": "rasen_1"})
    kurs["rechnung"] = {"profil": "les_standard", "werte": {}, "veraenderbar": []}
    p = {"forschung": copy.deepcopy(v["forschung"]), "lehrkraft": lehrkraft, "sus": sus, "klasse7": klasse7,
         "werkstatt": werkstatt, "kurs_entwurf": kurs}
    konfig = {"version": 1, "profile": p}
    d = za.leer()
    faelle = {"forscherin": ("forschung", {"rechte": {"palm_bearbeiten": True}}),
              "lehrer": ("lehrkraft", {}),
              "kind": ("sus", {}),
              "kind_wahl": ("sus", {"profil": {"darstellung": {"ablauf": "wahl"}}}),
              "siebte": ("klasse7", {})}
    for i, (login, (nv, abw)) in enumerate(faelle.items()):
        z = za.zugang_neu(login, "Startpasswort!9", nv)
        z["id"] = f"{i:032x}"
        z["abweichungen"] = abw
        d["zugaenge"][login] = z
    return konfig, d


class Stufen(unittest.TestCase):
    def setUp(self):
        self.m = skript()
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        konfig, zugaenge = bestand()
        self.profile = self.r / "unterrichtsprofile.entwicklung.json"
        self.zugaenge = self.r / "benutzer_profile.entwicklung.json"
        self.profile.write_text(json.dumps(konfig, ensure_ascii=False, indent=1))
        self.zugaenge.write_text(json.dumps(zugaenge, indent=1))

    def lauf(self, *args):
        aus, fehler = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(fehler):
            code = self.m.main(["--profile", str(self.profile), "--zugaenge", str(self.zugaenge), *args])
        return code, aus.getvalue(), fehler.getvalue()

    def test_trockenlauf_liste_und_anwenden(self):
        vorher = self.profile.read_bytes(), self.zugaenge.read_bytes()
        code, aus, fehler = self.lauf("--plan", str(self.r / "plan"))
        self.assertEqual(code, 0, fehler)
        self.assertEqual((self.profile.read_bytes(), self.zugaenge.read_bytes()), vorher)   # Trockenlauf
        liste = json.loads((self.r / "plan/aenderungsliste.json").read_text())
        profile_ = {p["profil"]: p for p in liste["profile"]}
        # mitgelieferte Rollen an die Vorlage angeglichen, jedes Feld genannt
        self.assertEqual({f["feld"] for f in profile_["lehrkraft"]["felder"]} >= {"darstellung.ablauf", "rechnung.profil",
                         "rechnung.veraenderbar", "expertenmodus"}, True)
        self.assertEqual(profile_["sus"]["stufe_nachher"], "einfach")
        # eigenes Profil mit fester LES im Unterricht: Oberflächenrechnung, modus fällt weg, übrige Werte bleiben
        k7 = {f["feld"]: f["nachher"] for f in profile_["klasse7"]["felder"]}
        self.assertEqual(k7, {"rechnung.profil": "oberflaeche_standard", "rechnung.werte": {"ensemble": 2}})
        self.assertNotIn("forschung", profile_)
        # Kurs nur genannt, Profil ohne Stufe einzeln, unverändert
        self.assertEqual([k["profil"] for k in liste["kurse_mit_les"]], ["kurs_entwurf"])
        self.assertNotIn("kurs_entwurf", profile_)
        self.assertEqual([p["profil"] for p in liste["profile_ohne_stufe"]], ["werkstatt"])
        self.assertNotIn("werkstatt", profile_)
        # Zugänge: verlorene LES, Abweichung „wahl“ einzeln, Forscherin unverändert
        z = {e["login"]: e for e in liste["zugaenge"]}
        self.assertEqual(z["lehrer"]["verliert"], ["les"])
        self.assertEqual(z["lehrer"]["stufen"], ["einfach", "unterricht"])
        self.assertEqual(z["kind"]["verliert"], ["les"])
        self.assertIn("wahl", z["kind_wahl"]["hinweis"])
        self.assertEqual(z["siebte"]["verliert"], ["les"])
        self.assertNotIn("forscherin", z)
        # Konsole ohne Logins
        for login in ("forscherin", "lehrer", "kind", "siebte"):
            self.assertNotIn(login, aus)
        freigabe = liste["freigabe"]
        self.assertEqual(self.lauf("--anwenden", "--freigabe", "0" * 64)[0], 1)
        self.assertEqual(self.profile.read_bytes(), vorher[0])
        code, aus, fehler = self.lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 0, fehler)
        neu = json.loads(self.profile.read_text())["profile"]
        self.assertEqual(neu["klasse7"]["rechnung"]["profil"], "oberflaeche_standard")
        self.assertEqual(profile.stufe(neu["lehrkraft"]), "unterricht")
        self.assertTrue(neu["lehrkraft"]["expertenmodus"])
        self.assertEqual(neu["kurs_entwurf"]["rechnung"]["profil"], "les_standard")
        self.assertEqual(self.zugaenge.read_bytes(), vorher[1])          # Zugangsdatei nur gelesen
        self.assertTrue(any((self.r / "sicherungen").iterdir()))
        # zweiter Lauf: nichts mehr umzustellen außer den Hinweisen
        liste2 = self.m.plan_erstellen(profile.pruefe(json.loads(self.profile.read_text())),
                                       json.loads(self.zugaenge.read_text()))["liste"]
        self.assertEqual(liste2["profile"], [])

    def test_gemeinsame_profildatei_abgewiesen(self):
        gemeinsam = self.r / "gemeinsam/unterrichtsprofile.json"
        gemeinsam.parent.mkdir()
        gemeinsam.write_bytes(self.profile.read_bytes())
        aus, fehler = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(fehler):
            code = self.m.main(["--profile", str(gemeinsam), "--zugaenge", str(self.zugaenge),
                                "--anwenden", "--freigabe", "0" * 64])
        self.assertEqual(code, 1)
        self.assertIn("gemeinsame Profildatei", fehler.getvalue())


if __name__ == "__main__":
    unittest.main()
