"""Abnahmetest 5: scripts/rollen_zusammenlegen.py mit synthetischen Beständen (keine Betriebsdaten)."""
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
    spec = importlib.util.spec_from_file_location("rollen_zusammenlegen", REPO / "scripts/rollen_zusammenlegen.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def bestand():
    v = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]
    p = {"offen": {**copy.deepcopy(v["offen"]), "titel": "KAM-Liebig"},
         "mof": {**copy.deepcopy(v["offen"]), "titel": "mof", "rechte": ["szenarien_bearbeiten", "exportieren"]},
         "unterricht": copy.deepcopy(v["unterricht"]),
         "bachelor_modellieren_2026": copy.deepcopy(v["bachelor_modellieren_2026"]),
         "orientierungstufe": {**copy.deepcopy(v["entdecken"]), "titel": "Sportplatz oder Chillwiese?"}}
    konfig = profile.pruefe({"version": 1, "profile": p})
    d = za.leer()
    faelle = {"forscherin": ("offen", {"rechte": {"palm_bearbeiten": True}}), "wald": ("mof", {}),
              "klasse": ("unterricht", {}), "lehrer": ("unterricht", {"rechte": {"batch": True}}),
              "bachelor": ("bachelor_modellieren_2026", {})}
    for i, (login, (nv, abw)) in enumerate(faelle.items()):
        z = za.zugang_neu(login, "Startpasswort!9", nv)
        z["id"] = f"{i:032x}"
        z["abweichungen"] = abw
        d["zugaenge"][login] = z
    return konfig, za.pruefe(d)


class Zusammenlegen(unittest.TestCase):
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
        self.gemeinsam = self.r / "gemeinsam/unterrichtsprofile.json"
        self.gemeinsam.parent.mkdir()
        self.gemeinsam.write_bytes(self.profile.read_bytes())

    def lauf(self, *args):
        aus, err = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(err):
            code = self.m.main(["--profile", str(self.profile), "--zugaenge", str(self.zugaenge), *args])
        return code, aus.getvalue(), err.getvalue()

    def stand(self):
        return {p: p.read_bytes() for p in (self.profile, self.zugaenge, self.gemeinsam)}

    def test_trockenlauf_schreibt_nichts_und_nennt_genau_die_rechteaenderungen(self):
        vorher = self.stand()
        code, aus, _ = self.lauf("--plan", str(self.r / "plan"))
        self.assertEqual(code, 0)
        self.assertEqual(self.stand(), vorher)
        liste = json.loads((self.r / "plan/aenderungsliste.json").read_text())
        e = {x["login"]: x for x in liste["zugaenge"]}
        self.assertEqual({k: x["rolle"] for k, x in e.items()},
                         {"forscherin": "forschung", "wald": "forschung", "klasse": "sus", "lehrer": "lehrkraft",
                          "bachelor": "forschung"})
        self.assertEqual((e["klasse"]["grund"], e["lehrer"]["grund"]), ("Vorschlag", "Vorschlag"))
        geaendert = {k for k, x in e.items() if x["rechte_mehr"] or x["rechte_weniger"]}
        erwartet = set()
        rollen = self.m.rollenvorlagen()
        konfig, zugaenge = bestand()
        for z in zugaenge["zugaenge"].values():
            alt = set(za.wirksames_profil(konfig["profile"][z["nutzervorlage"]], z["abweichungen"])["rechte"])
            neu = set(rollen[e[z["login"]]["rolle"]]["rechte"]) | ({"palm_bearbeiten"} & alt)
            if alt != neu:
                erwartet.add(z["login"])
        self.assertEqual(geaendert, erwartet)
        self.assertIn("batch", e["wald"]["rechte_mehr"])
        self.assertEqual(e["forscherin"]["expertenmodus"], "bleibt")
        self.assertIn("darstellung.assistent", e["bachelor"]["abweichungen"])        # Darstellung bleibt erhalten
        self.assertEqual(liste["profile_ohne_zugang"][0]["profil"], "orientierungstufe")
        # Konsole: Logins nur bei unterricht-Zugängen
        self.assertIn("klasse (unterricht)", aus)
        self.assertNotIn("forscherin", aus)
        self.assertNotIn("bachelor (", aus)
        self.assertIn(liste["freigabe"], aus)
        self.assertEqual(self.lauf("--plan", str(self.r / "plan"))[0], 1)       # Planordner nie überschreiben

    def test_entscheidung_ersetzt_vorschlag_und_aendert_die_freigabe(self):
        _, aus1, _ = self.lauf()
        _, aus2, _ = self.lauf("--entscheidung", "klasse=lehrkraft")
        self.assertIn("klasse (unterricht) -> lehrkraft [Entscheidung]", aus2)
        self.assertNotEqual(aus1.splitlines()[-2], aus2.splitlines()[-2])
        self.assertEqual(self.lauf("--entscheidung", "klasse=forschung")[0], 1)

    def test_anwenden_nur_mit_freigabe_dann_zeigt_jeder_zugang_auf_eine_rolle(self):
        vorher = self.stand()
        self.assertEqual(self.lauf("--anwenden", "--freigabe", "0" * 64)[0], 1)
        self.assertEqual(self.stand(), vorher)
        freigabe = self.m.plan_erstellen(*bestand(), {})["freigabe"]
        code, aus, err = self.lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 0, err)
        konfig = profile.Profile(self.profile).lesen()
        self.assertEqual(set(konfig["profile"]), set(self.m.ROLLEN))
        d = za.pruefe(json.loads(self.zugaenge.read_text()))
        self.assertTrue(all(z["nutzervorlage"] in self.m.ROLLEN for z in d["zugaenge"].values()))
        self.assertEqual(d["zugaenge"]["forscherin"]["abweichungen"]["rechte"], {"palm_bearbeiten": True})
        self.assertEqual(self.gemeinsam.read_bytes(), vorher[self.gemeinsam])          # gemeinsame Datei bytegleich
        sicherungen = sorted(self.r.glob("*.vor-rollen-*"))
        self.assertEqual(len(sicherungen), 2)
        self.assertEqual({s.read_bytes() for s in sicherungen}, {vorher[self.profile], vorher[self.zugaenge]})
        for z in d["zugaenge"].values():                                                # Zuordnung funktioniert
            za.zuordnung(d, z, konfig["profile"][z["nutzervorlage"]], [], lambda sid: [])

    def test_gemeinsame_profildatei_wird_abgewiesen(self):
        vorher = self.stand()
        freigabe = self.m.plan_erstellen(*bestand(), {})["freigabe"]
        aus, err = io.StringIO(), io.StringIO()
        with redirect_stdout(aus), redirect_stderr(err):
            code = self.m.main(["--profile", str(self.gemeinsam), "--zugaenge", str(self.zugaenge),
                                "--anwenden", "--freigabe", freigabe])
        self.assertEqual(code, 1)
        self.assertIn("gemeinsame Profildatei", err.getvalue())
        self.assertEqual(self.stand(), vorher)


if __name__ == "__main__":
    unittest.main()
