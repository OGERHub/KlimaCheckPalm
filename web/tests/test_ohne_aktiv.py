"""Schritt B der Nutzerverwaltung (DECISIONS 13.12.2026): Das „aktive Unterrichtsprofil“ entfällt.

Seit Schritt A braucht jede Anfrage einen Zugang; jeder Zugang trägt seine Nutzervorlage selbst. `aktiv` galt danach
nur noch für den Admin ohne „Ansicht als“. Jetzt:

- Die Profildatei kennt `aktiv` nicht mehr. Eine Datei mit `aktiv` oder eine fehlende Profildatei bricht den Start
  ab (web/starten.sh, profile.startpruefung, DE/EN mit Datei und Hinweis); zur Laufzeit ist sie ein Fehler, kein
  stiller Rückfall auf die mitgelieferte Vorlage.
- scripts/profildatei_umstellen.py entfernt `aktiv` (Trockenlauf, Sicherung, Prüfsummen) oder legt eine fehlende
  Datei aus der Vorlage an. Der Installer legt bei der Ersteinrichtung eine Profildatei an.
- Der Admin ohne „Ansicht als“ erhält `profil: null`, `id: null`, `lernpfad: null` und die Rechenvorgaben
  profile.RECHNUNG; die Oberfläche startet in „einfach“ mit freiem Umschalter und zeigt „Admin“.
- Kurse dürfen jedes Profil sein.
Nur künstliche Dateien in temporären Ordnern.
"""
import asyncio
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import profile, sprachmodul
from klimacheck_web import zugaenge as za

REPO = Path(__file__).resolve().parents[2]
STATIC = REPO / "web/klimacheck_web/static"
SKRIPT = REPO / "scripts/profildatei_umstellen.py"
sys.path[:0] = [str(REPO / "install")]
import konfiguration  # noqa: E402


def vorlage() -> dict:
    return json.loads(profile.VORLAGE.read_text(encoding="utf-8"))


def mit_aktiv() -> dict:
    """Profildatei im bisherigen Format: `aktiv` vor `profile`, wie sie der alte Code schrieb."""
    d = vorlage()
    return {"version": d["version"], "aktiv": "offen", **{k: v for k, v in d.items() if k != "version"}}


class Schema(unittest.TestCase):
    def test_vorlage_ohne_aktiv_ist_gueltig(self):
        d = vorlage()
        self.assertNotIn("aktiv", d)
        self.assertEqual(profile.pruefe(copy.deepcopy(d)), d)

    def test_aktiv_ist_unbekannter_schluessel(self):
        with self.assertRaises(profile.Strukturfehler):
            profile.pruefe(mit_aktiv())

    def test_kurs_darf_jedes_profil_sein(self):
        d = vorlage()
        d["kursleitungen"] = {"offen": "a" * 32}                           # früher das aktive Profil: verboten
        self.assertEqual(profile.pruefe(d)["kursleitungen"], {"offen": "a" * 32})

    def test_fehlende_datei_ist_ein_fehler(self):
        with tempfile.TemporaryDirectory() as t:
            datei = Path(t) / "unterrichtsprofile.json"
            with self.assertRaises(profile.Meldung) as m:
                profile.Profile(datei).lesen()
            self.assertEqual(m.exception.code, "msg.teaching_profile.file_missing")
            self.assertFalse(datei.exists())                                # nichts still angelegt

    def test_datei_mit_aktiv_ist_zur_laufzeit_ungueltig(self):
        with tempfile.TemporaryDirectory() as t:
            datei = Path(t) / "unterrichtsprofile.json"
            datei.write_text(json.dumps(mit_aktiv()))
            with self.assertRaises(profile.Meldung) as m:
                profile.Profile(datei).lesen()
            self.assertEqual(m.exception.code, "msg.teaching_profile.file_invalid")


class Befund(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datei = Path(self.tmp.name) / "gemeinsam/unterrichtsprofile.json"

    def test_arten(self):
        self.assertEqual(profile.befund(self.datei), "fehlt")
        self.datei.parent.mkdir()
        for inhalt, art in ((json.dumps(vorlage()), None), (json.dumps(mit_aktiv()), "mit_aktiv"),
                            ("{kaputt", "ungueltig_json"), ("[]", "ungueltig"),
                            (json.dumps({"version": 1, "profile": {}}), "ungueltig")):
            with self.subTest(art=art, inhalt=inhalt[:20]):
                self.datei.write_text(inhalt)
                self.assertEqual(profile.befund(self.datei), art)

    def test_pfad_wie_der_server(self):
        with patch.dict(os.environ, {"KC_PROFILE": "", "KC_DATEN": self.tmp.name}):
            self.assertEqual(profile.datei_pfad(), Path(self.tmp.name).resolve() / "gemeinsam/unterrichtsprofile.json")
        with patch.dict(os.environ, {"KC_PROFILE": str(self.datei)}):
            self.assertEqual(profile.datei_pfad(), self.datei)
        self.assertEqual(profile.datei_pfad(Path("/x")), Path("/x/gemeinsam/unterrichtsprofile.json"))

    def test_meldungen_de_en(self):
        for art in ("fehlt", "mit_aktiv", "ungueltig_json", "ungueltig"):
            for sprache in ("de", "en"):
                with self.subTest(art=art, sprache=sprache):
                    text = sprachmodul.text(f"cli.profile_file.{art}", {"datei": "/x/p.json"}, sprache)
                    self.assertIn("/x/p.json", text)
                    self.assertIn("Start abgebrochen" if sprache == "de" else "Start aborted", text)
        for sprache in ("de", "en"):
            self.assertIn("scripts/profildatei_umstellen.py",
                          sprachmodul.text("cli.profile_file.mit_aktiv", {"datei": "x"}, sprache))
            self.assertIn("scripts/profildatei_umstellen.py",
                          sprachmodul.text("cli.profile_file.fehlt", {"datei": "x"}, sprache))


class Startskript(unittest.TestCase):
    """web/starten.sh prüft nach der Zugangsdatei auch die Profildatei."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        (self.r / "bin").mkdir()
        py = self.r / "bin/python"     # startet keinen Server, prüft aber mit dem echten Python
        py.write_text(f'#!/bin/sh\nif [ "$1" = -m ]; then echo SERVERSTART; exit 0; fi\nexec {sys.executable} "$@"\n')
        py.chmod(0o700)
        self.zugaenge = self.r / "privat/benutzer_profile.json"
        self.zugaenge.parent.mkdir()
        self.zugaenge.write_text(json.dumps(za.leer()))
        self.datei = self.r / "daten/gemeinsam/unterrichtsprofile.json"

    def start(self, **extra):
        umgebung = self.r / "umgebung.sh"
        umgebung.write_text("export KC_HOST=127.0.0.1\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        env.update(KC_UMGEBUNG=str(umgebung), KC_VENV=str(self.r), KC_IMPRESSUM=str(self.r / "impressum.json"),
                   KC_DATEN=str(self.r / "daten"), KC_ABARBEITER="0", HOME=str(self.r),
                   KC_BENUTZER=str(self.zugaenge), PYTHONPATH=f"{REPO / 'core'}:{REPO / 'web'}")
        env.update(hilfe.STARTGEHEIMNISSE)                                   # Härtung: Start nur mit beiden
        env.update(extra)
        p = subprocess.run(["bash", str(REPO / "web/starten.sh")], env=env, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def abbruch(self, *woerter, **extra):
        code, aus, fehler = self.start(**extra)
        self.assertEqual(code, 2, aus + fehler)
        self.assertNotIn("SERVERSTART", aus)
        self.assertIn("Start abgebrochen", fehler)
        self.assertIn("Start aborted", fehler)
        for wort in woerter:
            self.assertIn(wort, fehler)
        return fehler

    def test_fehlende_profildatei_bricht_ab(self):
        self.abbruch(str(self.datei), "scripts/profildatei_umstellen.py")
        self.assertFalse(self.datei.exists())

    def test_profildatei_mit_aktiv_bricht_ab(self):
        self.datei.parent.mkdir(parents=True)
        self.datei.write_text(json.dumps(mit_aktiv()))
        vorher = self.datei.read_bytes()
        self.abbruch(str(self.datei), "aktiv", "scripts/profildatei_umstellen.py")
        self.assertEqual(self.datei.read_bytes(), vorher)

    def test_kc_profile_gilt(self):
        eigene = self.r / "eigene.json"
        eigene.write_text("{kaputt")
        self.abbruch(str(eigene), KC_PROFILE=str(eigene))

    def test_gueltige_profildatei_startet(self):
        self.datei.parent.mkdir(parents=True)
        self.datei.write_text(json.dumps(vorlage()))
        code, aus, fehler = self.start()
        self.assertEqual(code, 0, aus + fehler)
        self.assertIn("SERVERSTART", aus)


class Umstellskript(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.datei = self.r / "gemeinsam/unterrichtsprofile.json"
        self.datei.parent.mkdir()

    def lauf(self, *args, **env):
        umgebung = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        umgebung.update(env)
        return subprocess.run([sys.executable, "-I", str(SKRIPT), *args], capture_output=True, text=True,
                              timeout=60, env=umgebung)

    def sicherungen(self):
        # Sicherungsort mit 30-Tage-Frist (klimacheck_web/sicherungen.py), nicht mehr .vor-umstellung-* daneben
        self.assertEqual(sorted(self.datei.parent.glob(self.datei.name + ".vor-*")), [])
        return sorted((self.datei.parent / "sicherungen").glob("*-umstellung/" + self.datei.name))

    def test_trockenlauf_aendert_nichts(self):
        self.datei.write_text(json.dumps(mit_aktiv(), indent=2))
        vorher = self.datei.read_bytes()
        p = self.lauf(str(self.datei))
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)             # Umstellung nötig
        self.assertIn("aktiv", p.stdout)
        self.assertIn("--anwenden", p.stdout)
        self.assertEqual(self.datei.read_bytes(), vorher)
        self.assertEqual(self.sicherungen(), [])

    def test_anwenden_entfernt_nur_aktiv_mit_sicherung_und_pruefsummen(self):
        alt = mit_aktiv()
        self.datei.write_text(json.dumps(alt, ensure_ascii=False, indent=2) + "\n")
        self.datei.chmod(0o640)
        vorher = self.datei.read_bytes()
        p = self.lauf(str(self.datei), "--anwenden")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        [sicherung] = self.sicherungen()
        self.assertEqual(sicherung.read_bytes(), vorher)
        neu = json.loads(self.datei.read_text())
        self.assertEqual(neu, {k: v for k, v in alt.items() if k != "aktiv"})
        self.assertEqual(list(neu), [k for k in alt if k != "aktiv"])        # Reihenfolge bleibt
        self.assertEqual(self.datei.stat().st_mode & 0o777, 0o640)
        self.assertIsNone(profile.befund(self.datei))
        self.assertIn(hashlib.sha256(vorher).hexdigest(), p.stdout)
        self.assertIn(hashlib.sha256(self.datei.read_bytes()).hexdigest(), p.stdout)
        self.assertIn(str(sicherung), p.stdout)
        p = self.lauf(str(self.datei), "--anwenden")                       # zweiter Lauf: nichts zu tun
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(len(self.sicherungen()), 1)

    def test_fehlende_datei_wird_aus_der_vorlage_angelegt(self):
        p = self.lauf(str(self.datei))
        self.assertEqual(p.returncode, 1, p.stdout + p.stderr)
        self.assertFalse(self.datei.exists())
        p = self.lauf(str(self.datei), "--anwenden")
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertEqual(json.loads(self.datei.read_text()), vorlage())
        self.assertEqual(self.datei.stat().st_mode & 0o777, 0o600)
        self.assertIn(hashlib.sha256(self.datei.read_bytes()).hexdigest(), p.stdout)
        self.assertEqual(self.sicherungen(), [])

    def test_ungueltige_datei_bleibt_unberuehrt(self):
        kaputt_mit_aktiv = {"version": 1, "aktiv": "offen", "profile": "falsch"}
        for inhalt in ("{kaputt", "[]", json.dumps(kaputt_mit_aktiv)):
            with self.subTest(inhalt=inhalt[:20]):
                self.datei.write_text(inhalt)
                p = self.lauf(str(self.datei), "--anwenden")
                self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
                self.assertEqual(self.datei.read_text(), inhalt)
                self.assertEqual(self.sicherungen(), [])

    def test_symlink_wird_nicht_ersetzt(self):
        ziel = self.r / "anderswo.json"
        ziel.write_text(json.dumps(mit_aktiv()))
        self.datei.symlink_to(ziel)
        p = self.lauf(str(self.datei), "--anwenden")
        self.assertEqual(p.returncode, 2, p.stdout + p.stderr)
        self.assertIn("aktiv", json.loads(ziel.read_text()))

    def test_vorgabepfad_aus_der_umgebung(self):
        p = self.lauf("--anwenden", KC_DATEN=str(self.r))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue(self.datei.exists())
        eigene = self.r / "eigene.json"
        p = self.lauf("--anwenden", KC_DATEN=str(self.r), KC_PROFILE=str(eigene))
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertTrue(eigene.exists())


class Installer(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.datei = self.r / "daten/gemeinsam/unterrichtsprofile.json"

    def anlegen(self, rolle="gesamt", **env):
        werte = {"KC_ROLLE": rolle, "KC_DATEN": str(self.r / "daten"), "KC_PROFILE": "", "KC_SPRACHE": "de", **env}
        with patch.dict(os.environ, werte):
            return konfiguration.profildatei_anlegen()

    def test_ersteinrichtung_legt_vorlage_an(self):
        for rolle in ("gesamt", "web"):
            with self.subTest(rolle=rolle):
                self.datei.unlink(missing_ok=True)
                self.assertEqual(self.anlegen(rolle), self.datei)
                self.assertEqual(json.loads(self.datei.read_text()), vorlage())
                self.assertEqual(self.datei.stat().st_mode & 0o777, 0o600)
                self.assertIsNone(profile.befund(self.datei))

    def test_kc_profile_und_vorhandene_datei(self):
        eigene = self.r / "eigene.json"
        self.assertEqual(self.anlegen(KC_PROFILE=str(eigene)), eigene)
        eigene.write_text("{kaputt")
        self.assertIsNone(self.anlegen(KC_PROFILE=str(eigene)))
        self.assertEqual(eigene.read_text(), "{kaputt")                     # vorhandene Datei bleibt unberührt

    def test_rechenknoten_ohne_profildatei(self):
        self.assertIsNone(self.anlegen("rechner"))
        self.assertFalse(self.datei.exists())

    def test_aktion_umgebung_ruft_profildatei_anlegen(self):
        text = (REPO / "install/konfiguration.py").read_text(encoding="utf-8")
        block = text[text.index('args.aktion == "umgebung"'):text.index('args.aktion == "dienst"')]
        self.assertIn("profildatei_anlegen()", block)


class AdminOhneProfil(unittest.TestCase):
    setUpClass = classmethod(hilfe.ProfilAPI.setUpClass.__func__)
    tearDownClass = classmethod(hilfe.ProfilAPI.tearDownClass.__func__)
    setUp = hilfe.ProfilAPI.setUp
    tearDown = hilfe.ProfilAPI.tearDown
    api = hilfe.ProfilAPI.api
    zugang_cookie = hilfe.ProfilAPI.zugang_cookie
    TESTZUGANG = hilfe.ProfilAPI.TESTZUGANG
    testvorlage = "offen"

    def test_admin_ohne_ansicht(self):
        code, _, d = self.api("GET", "/api/profil", admin=True)
        self.assertEqual(code, 200, d)
        self.assertTrue(d["admin"])
        self.assertIsNone(d["profil"])
        self.assertIsNone(d["id"])
        self.assertIsNone(d["lernpfad"])
        self.assertEqual(d["rechnung"], profile.RECHNUNG)
        self.assertIsNotNone(d["leerprojekt"])
        self.assertTrue(d["opendata_import"])

    def test_zugang_behaelt_seine_nutzervorlage(self):
        code, _, d = self.api("GET", "/api/profil")
        self.assertEqual(code, 200, d)
        self.assertEqual(d["id"], "offen")
        self.assertEqual(d["profil"]["titel"], vorlage()["profile"]["offen"]["titel"])

    def test_profil_speichern_ohne_aktiv(self):
        _, _, d = self.api("GET", "/api/admin/profile", admin=True)
        self.assertNotIn("aktiv", d["konfiguration"])
        k = d["konfiguration"]
        k["profile"]["klasse_10"] = copy.deepcopy(k["profile"]["unterricht"])
        k["profile"]["klasse_10"]["titel"] = "Klasse 10"            # doppelte Titel weist der Server ab
        code, _, neu = self.api("POST", "/api/admin/profile", {"konfiguration": k, "revision": d["revision"]}, admin=True)
        self.assertEqual(code, 200, neu)
        self.assertNotIn("aktiv", json.loads(self.pfad.read_text()))
        code, _, alt = self.api("POST", "/api/admin/profile",
                                {"konfiguration": {**k, "aktiv": "offen"}, "revision": neu["revision"]}, admin=True)
        self.assertEqual(code, 400, alt)

    def test_kurs_auf_frueher_aktivem_profil(self):
        konfig = profile.Profile(self.pfad).lesen()
        konfig["kursleitungen"] = {"offen": "b" * 32}
        profile.Profile(self.pfad).speichern(konfig)
        self.assertEqual(profile.Profile(self.pfad).lesen()["kursleitungen"], {"offen": "b" * 32})


class Oberflaeche(unittest.TestCase):
    def test_admin_seite_ohne_auswahl_des_aktiven_profils(self):
        html = (STATIC / "admin.html").read_text(encoding="utf-8")
        self.assertNotIn('id="aktiv"', html)
        self.assertNotIn("D.aktiv", html)
        self.assertNotIn("ui.admin.active_profile", html)
        self.assertNotIn("ui.admin.save_apply", html)
        self.assertIn('data-i18n="ui.admin.save"', html)
        self.assertIn("'aktiv' in d", html)                                 # JSON-Übernahme lehnt „aktiv“ ab

    def test_profilobjekt_darf_fehlen(self):
        """Wo die Seiten `profil.unterricht`/`profil.darstellung` lesen, muss `profil` null sein dürfen."""
        for name in ("index.html", "profile.js", "fallformular.js"):
            text = (STATIC / name).read_text(encoding="utf-8")
            with self.subTest(datei=name):
                self.assertEqual(re.findall(r"\?\.profil\.(?:unterricht|darstellung)", text), [])
                self.assertEqual(re.findall(r"stand\.profil\.titel", text), [])

    def test_texte(self):
        for sprache in ("de", "en"):
            texte = json.loads((REPO / f"web/klimacheck_web/i18n/{sprache}.json").read_text(encoding="utf-8"))
            with self.subTest(sprache=sprache):
                self.assertNotIn("{profile}", texte["ui.profile_ui.identity_admin"])
                for k in ("ui.admin.active_profile", "ui.admin.active_profile_hint", "ui.admin.save_apply",
                          "ui.admin.profile_select_active", "ui.admin.profiles_saved_active"):
                    self.assertNotIn(k, texte)
                self.assertIn("ui.admin.save", texte)
                self.assertIn("aktiv)", texte["ui.admin.json_validate"])          # nennt: ohne aktiv

    def test_profile_js_admin_startet_einfach(self):
        p = subprocess.run(["node", str(REPO / "web/tests/test_profile_ui.js")], capture_output=True, text=True,
                           timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


if __name__ == "__main__":
    unittest.main()
