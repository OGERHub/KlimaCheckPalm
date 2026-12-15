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
from klimacheck_web import profile, sicherungen  # noqa: E402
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

    def test_trockenlauf_schreibt_nichts_und_niemand_bekommt_still_mehr_rechte(self):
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
        # Zugänge, denen die neue Rolle Rechte hinzufügen würde, behalten ihre bisherigen Rechte als Abweichung.
        rollen = self.m.rollenvorlagen()
        konfig, zugaenge = bestand()
        gehalten = set()
        for z in zugaenge["zugaenge"].values():
            alt = set(za.wirksames_profil(konfig["profile"][z["nutzervorlage"]], z["abweichungen"])["rechte"])
            if set(rollen[e[z["login"]]["rolle"]]["rechte"]) - alt:
                gehalten.add(z["login"])
        self.assertEqual(gehalten, {"wald", "klasse", "lehrer", "bachelor"})
        self.assertEqual({k for k, x in e.items() if x["rechte"] == "unverändert (Abweichung)"}, gehalten)
        self.assertFalse(any(x["rechte_mehr"] for x in e.values()))
        self.assertIn("batch", e["wald"]["rechte_abweichung"])
        # Wechsel der Rechnungsvorgabe je Zugang ausgewiesen (Forschung: les_standard, veränderbar)
        self.assertEqual(e["bachelor"]["rechnungsvorgabe"], "oberflaeche_standard -> les_standard")
        self.assertEqual(e["forscherin"]["rechnungsvorgabe"], "unverändert")
        self.assertNotIn("rechnung.profil", e["bachelor"]["weitere_unterschiede"])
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
        konfig_alt, zugaenge_alt = bestand()
        for login, z in d["zugaenge"].items():                                          # Rechte vorher = nachher
            alt = zugaenge_alt["zugaenge"][login]
            self.assertEqual(set(za.wirksames_profil(konfig["profile"][z["nutzervorlage"]], z["abweichungen"])["rechte"]),
                             set(za.wirksames_profil(konfig_alt["profile"][alt["nutzervorlage"]], alt["abweichungen"])["rechte"]), login)
        self.assertEqual(self.gemeinsam.read_bytes(), vorher[self.gemeinsam])          # gemeinsame Datei bytegleich
        # Sicherung nach der Regel aus der Härtung: sicherungen/ neben der Datei, Frist 30 Tage, keine .vor-*-Kopien.
        self.assertEqual(sorted(self.r.glob("*.vor-*")), [])
        ordner = list((self.r / sicherungen.ORDNER).iterdir())
        self.assertEqual(len(ordner), 1)
        self.assertRegex(ordner[0].name, r"^\d{8}T\d{6}Z-rollen-zusammenlegen$")
        self.assertEqual(sorted(p.name for p in ordner[0].iterdir()),
                         sorted([self.profile.name, self.zugaenge.name, "SHA256SUMS"]))
        self.assertEqual((ordner[0] / self.profile.name).read_bytes(), vorher[self.profile])
        self.assertEqual((ordner[0] / self.zugaenge.name).read_bytes(), vorher[self.zugaenge])
        self.assertEqual(oct((self.r / sicherungen.ORDNER).stat().st_mode & 0o777), "0o700")
        import time
        sicherungen.aufraeumen(self.r / sicherungen.ORDNER, jetzt=time.time() + 29 * 86400)
        self.assertTrue(ordner[0].exists())
        sicherungen.aufraeumen(self.r / sicherungen.ORDNER, jetzt=time.time() + 31 * 86400)
        self.assertFalse(ordner[0].exists())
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

    def test_betriebsdateien_nur_ohne_laufenden_server_und_ohne_rechteaenderung(self):
        from unittest.mock import patch
        vorher = self.stand()
        freigabe = self.m.plan_erstellen(*bestand(), {})["freigabe"]
        args = ["--profile", str(self.gemeinsam), "--zugaenge", str(self.zugaenge), "--betriebsdateien"]

        def lauf(*extra):
            aus, err = io.StringIO(), io.StringIO()
            with redirect_stdout(aus), redirect_stderr(err):
                return self.m.main([*args, *extra]), aus.getvalue(), err.getvalue()
        code, aus, _ = lauf()                                                           # Trockenlauf nennt Rechteänderungen
        self.assertEqual(code, 0)
        self.assertIn("Betrieb: Zugänge mit Rechteänderung: keine", aus)
        with patch.object(self.m.betriebsdateien, "server_auf", return_value=[4711]):
            code, _, err = lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 1)
        self.assertIn("Server läuft noch", err)
        with patch.object(self.m.betriebsdateien, "server_auf", return_value=[]), \
                patch.object(self.m, "rechteaenderungen", return_value=["00000001"]):
            code, _, err = lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 1)
        self.assertIn("Rechte gewinnen oder verlieren", err)
        self.assertEqual(self.stand(), vorher)
        with patch.object(self.m.betriebsdateien, "server_auf", return_value=[]):
            code, _, err = lauf("--anwenden", "--freigabe", freigabe)
        self.assertEqual(code, 0, err)
        self.assertEqual(set(profile.Profile(self.gemeinsam).lesen()["profile"]), set(self.m.ROLLEN))


class Betriebsdateien(unittest.TestCase):
    def test_server_auf_findet_nur_server_mit_dieser_datei(self):
        import importlib.util as iu
        spec = iu.spec_from_file_location("betriebsdateien", REPO / "scripts/betriebsdateien.py")
        b = iu.module_from_spec(spec)
        spec.loader.exec_module(b)
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            ziel = r / "home/.config/klimacheck/benutzer_profile.json"

            def prozess(pid, befehl, env):
                (r / "proc" / str(pid)).mkdir(parents=True)
                (r / "proc" / str(pid) / "cmdline").write_bytes(b"\0".join(x.encode() for x in befehl))
                (r / "proc" / str(pid) / "environ").write_bytes(b"\0".join(f"{k}={v}".encode() for k, v in env.items()))
            prozess(10, ["python", "-m", "uvicorn", "klimacheck_web.server:app"], {"HOME": str(r / "home")})    # Vorgabedatei
            prozess(11, ["python", "-m", "uvicorn", "klimacheck_web.server:app"], {"KC_BENUTZER": str(r / "andere.json")})
            prozess(12, ["bash"], {"HOME": str(r / "home")})
            prozess(13, ["python", "-m", "uvicorn", "klimacheck_web.server:app"],
                    {"KC_BENUTZER": str(r / "x.json"), "KC_DATEN": str(r / "daten")})
            (r / "proc/self").mkdir()
            self.assertEqual(b.server_auf([ziel], proc=r / "proc"), [10])
            self.assertEqual(b.server_auf([r / "daten/gemeinsam/unterrichtsprofile.json"], proc=r / "proc"), [13])
            self.assertEqual(b.server_auf([r / "frei.json"], proc=r / "proc"), [])


if __name__ == "__main__":
    unittest.main()
