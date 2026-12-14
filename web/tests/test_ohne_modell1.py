"""Schritt C der Nutzerverwaltung (DECISIONS 13.12.2026): Modell 1 und Selbstregistrierung entfallen.

Die Zugangsdatei muss im Zugangsmodell 2 vorliegen. Fehlt sie oder liegt sie im alten Modell 1 vor, bricht
web/starten.sh mit Datei und Hinweis ab (DE/EN); zur Laufzeit gilt dasselbe als Sperre: niemand außer dem Admin.
Registrierung, Tokenanmeldung, Direktlink #token=, alte Nutzertabelle, Sammelfreigabe von Läufen und der Akteur
„lan“ gibt es nicht mehr. Nur künstliche Zugänge und Dateien.
"""
import asyncio
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from web.tests import test_profile as hilfe
from klimacheck_web import benutzer, profile, sprachmodul
from klimacheck_web import zugaenge as za

REPO = Path(__file__).resolve().parents[2]
STATIC = REPO / "web/klimacheck_web/static"
MODELL1 = {"benutzer": {"Gruppe": {"token": "t" * 22, "profil": "unterricht", "sitzungsrevision": 1,
                                   "projekt": "hof", "startszenario": "ist"}}}


class Startpruefung(unittest.TestCase):
    """web/starten.sh prüft die Zugangsdatei, bevor der Server startet."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        (self.r / "bin").mkdir()
        py = self.r / "bin/python"     # Platzhalter: startet keinen Server, prüft aber mit dem echten Python
        py.write_text(f'#!/bin/sh\nif [ "$1" = -m ]; then echo SERVERSTART; exit 0; fi\nexec {sys.executable} "$@"\n')
        py.chmod(0o700)
        self.datei = self.r / "privat/benutzer_profile.json"
        self.datei.parent.mkdir()
        profile_datei = self.r / "daten/gemeinsam/unterrichtsprofile.json"   # Schritt B: auch sie wird geprüft
        profile_datei.parent.mkdir(parents=True)
        profile_datei.write_bytes(profile.VORLAGE.read_bytes())

    def start(self, **extra):
        umgebung = self.r / "umgebung.sh"
        umgebung.write_text("export KC_HOST=127.0.0.1\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        env.update(KC_UMGEBUNG=str(umgebung), KC_VENV=str(self.r), KC_IMPRESSUM=str(self.r / "impressum.json"),
                   KC_DATEN=str(self.r / "daten"), KC_ABARBEITER="0", HOME=str(self.r),
                   KC_BENUTZER=str(self.datei), PYTHONPATH=f"{REPO / 'core'}:{REPO / 'web'}")
        env.update(hilfe.STARTGEHEIMNISSE)                                   # Härtung: Start nur mit beiden
        env.update(extra)
        p = subprocess.run(["bash", str(REPO / "web/starten.sh")], env=env, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def abbruch(self, *woerter):
        code, aus, fehler = self.start()
        self.assertEqual(code, 2, aus + fehler)
        self.assertNotIn("SERVERSTART", aus)
        self.assertIn(str(self.datei), fehler)
        self.assertIn("Start abgebrochen", fehler)                         # DE
        self.assertIn("Start aborted", fehler)                             # EN
        for wort in woerter:
            self.assertIn(wort, fehler)
        return fehler

    def test_fehlende_zugangsdatei_bricht_ab(self):
        fehler = self.abbruch("fehlt", "missing", "install/04_klimacheck.sh")
        self.assertFalse(self.datei.exists())                              # nichts still angelegt

    def test_modell1_bricht_ab(self):
        self.datei.write_text(json.dumps(MODELL1))
        fehler = self.abbruch("Modell 1", "model 1", "zugaenge_migrieren.py")
        self.assertNotIn("t" * 22, fehler)                                 # keine Inhalte der Datei

    def test_ungueltige_datei_bricht_ab(self):
        falscher_schluessel = za.leer()
        falscher_schluessel["zugaenge"]["geheimlogin"] = za.zugang_neu("anderer", "pw_nur_test", "unterricht")
        for inhalt in ("{kaputt", "[]", json.dumps({"version": 3, "zugaenge": "falsch"}), json.dumps(falscher_schluessel)):
            with self.subTest(inhalt=inhalt[:30]):
                self.datei.write_text(inhalt)
                fehler = self.abbruch("ungültig", "invalid")
                self.assertNotIn("geheimlogin", fehler)                    # Strukturfehler nennen Logins
                self.assertNotIn("anderer", fehler)

    def test_vorgabepfad_ohne_kc_benutzer(self):
        code, aus, fehler = self.start(KC_BENUTZER="")
        self.assertEqual(code, 2, aus + fehler)
        self.assertIn(str(self.r / ".config/klimacheck/benutzer_profile.json"), fehler)

    def test_modell2_bricht_ab_und_nennt_den_umstellbefehl(self):
        from klimacheck_web import mitgliedschaft as mg
        d = mg.leer2()
        d["zugaenge"]["geheimlogin"] = mg.zugang2("geheimlogin", "unterricht")
        self.datei.write_text(json.dumps(d))
        fehler = self.abbruch("Zugangsmodell 2", "access model 2", "scripts/mitgliedschaft_umstellen.py",
                              "--anwenden --freigabe")
        self.assertNotIn("geheimlogin", fehler)

    def test_modell3_startet(self):
        self.datei.write_text(json.dumps(za.leer()))
        code, aus, fehler = self.start()
        self.assertEqual(code, 0, aus + fehler)
        self.assertIn("SERVERSTART", aus)


class Laufzeit(unittest.TestCase):
    """Auch ohne starten.sh (Datei nachträglich entfernt oder ersetzt): nichts wird still zugelassen."""

    setUpClass = classmethod(hilfe.ProfilAPI.setUpClass.__func__)   # setzt cls.server und cls.start_tmp hier
    tearDownClass = classmethod(hilfe.ProfilAPI.tearDownClass.__func__)

    setUp = hilfe.ProfilAPI.setUp                     # legt eine leere Zugangsdatei in Modell 2 an
    tearDown = hilfe.ProfilAPI.tearDown
    api = hilfe.ProfilAPI.api
    zugang_cookie = hilfe.ProfilAPI.zugang_cookie
    zugang_akteur = hilfe.ProfilAPI.zugang_akteur
    TESTZUGANG = hilfe.ProfilAPI.TESTZUGANG
    testvorlage = hilfe.ProfilAPI.testvorlage

    def req(self, method, path, data=None, cookie=None, headers=None):
        return asyncio.run(hilfe.asgi(self.server.app, method, path, data, cookie, headers))

    def test_leere_modell2_datei_aus_der_testhilfe(self):
        d = json.loads((self.r / "benutzer_profile.json").read_text())
        self.assertTrue(benutzer.aktuelles_modell(d))

    def test_fehlende_oder_alte_datei_sperrt_alle_ausser_admin(self):
        cookie = self.zugang_cookie()
        datei = self.r / "benutzer_profile.json"
        self.assertEqual(self.req("GET", "/api/profil", cookie=cookie)[0], 200)
        for inhalt in (None, json.dumps(MODELL1), "{kaputt"):
            with self.subTest(inhalt=inhalt):
                if inhalt is None:
                    datei.unlink()
                else:
                    datei.write_text(inhalt)
                for c in (cookie, "kc_nutzer=" + "t" * 22, None):
                    self.assertEqual(self.req("GET", "/api/profil", cookie=c)[0], 403, c)
                code, kopf, _ = self.req("POST", "/api/anmelden", {"schluessel": "t" * 22, "hinweise_gelesen": True})
                self.assertEqual(code, 403)
                self.assertNotIn(b"set-cookie", kopf)
                self.assertEqual(self.api("GET", "/api/admin/profile", admin=True)[0], 200)
                self.assertIn(b"ui.login.password_prompt", self.req("GET", "/anmelden")[2])
                if inhalt is None:
                    self.assertFalse(datei.exists())                      # die Laufzeit legt nichts an

    def test_entfallene_routen(self):
        cookie = profile.COOKIE + "=" + self.server.profile.admin_cookie()
        for methode, pfad, daten in (("POST", "/api/registrieren", {"email": "a@b.invalid", "alias": "A",
                                                                       "hinweise_gelesen": True}),
                                     ("GET", "/api/admin/benutzer", None),
                                     ("POST", "/api/admin/benutzer", {"konfiguration": {}, "revision": ""}),
                                     ("POST", "/api/admin/benutzer/token", {}),
                                     ("GET", "/api/admin/freigaben", None),
                                     ("POST", "/api/admin/freigaben", {"faelle": []}),
                                     ("GET", "/anmeldelink.js", None),
                                     ("GET", "/freigaben.js", None)):
            with self.subTest(pfad=pfad, methode=methode):
                self.assertIn(self.req(methode, pfad, daten, cookie=cookie)[0], (404, 405))
        routen = {r.path for r in self.server.app.routes}
        for pfad in ("/api/registrieren", "/api/admin/benutzer", "/api/admin/benutzer/token", "/api/admin/freigaben"):
            self.assertNotIn(pfad, routen)

    def test_selbstloeschung_verwaltet_der_admin(self):
        code, _, antwort = self.req("DELETE", "/api/zugang", cookie=self.zugang_cookie())
        self.assertEqual(code, 403)
        self.assertEqual(antwort["message"]["code"], "msg.access.managed_by_admin")

    def test_abmelden_loescht_auch_alte_cookies(self):
        antwort = self.server.abmelden()
        namen = {v.decode().split("=", 1)[0] for k, v in antwort.raw_headers if k == b"set-cookie"}
        self.assertEqual(namen, {"kc_nutzer", "kc_zugang", profile.COOKIE, za.COOKIE, self.server.ANSICHT})

    def test_anmeldebremse_gilt_fuer_jeden_versuch(self):
        self.server._anmeldeversuche.clear()
        for nr in range(10):
            daten = {"schluessel": "falsch"} if nr % 2 else {"login": "testzugang", "schluessel": "falsch"}
            self.assertEqual(self.req("POST", "/api/anmelden", {**daten, "hinweise_gelesen": True})[0], 403)
        self.assertEqual(self.req("POST", "/api/anmelden", {"schluessel": "t" * 22, "hinweise_gelesen": True})[0], 429)
        self.server._anmeldeversuche.clear()

    def test_kein_akteur_lan(self):
        for datei in ("web/klimacheck_web/server.py", "web/klimacheck_web/benutzer.py"):
            quelltext = (REPO / datei).read_text(encoding="utf-8")
            self.assertNotRegex(quelltext, r"""["']lan["']""", datei)
        self.zugang_cookie()
        self.server.profile.AKTEUR.set({"id": "lan", "kennung": "Gemeinsamer LAN-Zugang", "admin": False})
        self.addCleanup(self.server.profile.AKTEUR.set, None)
        self.assertFalse(self.server.lauf_erlaubt("irgendein_lauf"))


class Bestand(unittest.TestCase):
    """Modell-1-Bausteine sind aus Code, Oberfläche und Sprachdateien verschwunden."""

    def test_benutzer_modul_ohne_modell1(self):
        for name in ("aufloesen", "anmelden", "anmeldung_erlaubt", "token_neu", "registrierungsdaten", "zugangs_id",
                     "freigaben", "pruefe", "pruefe_modell", "SEITE", "COOKIE", "GUELTIG_S", "_nur_modell1"):
            self.assertFalse(hasattr(benutzer, name), name)
        for name in ("registrieren", "arbeitsraum_registrieren", "speichern", "loeschen", "laeufe_freigeben"):
            self.assertFalse(hasattr(benutzer.Benutzer, name), name)
        self.assertTrue(hasattr(benutzer, "SEITE_V2"))
        self.assertFalse((REPO / "scripts/zugaenge_migrieren.py").exists())

    def test_oberflaeche_ohne_modell1(self):
        self.assertFalse((STATIC / "anmeldelink.js").exists())
        self.assertFalse((STATIC / "freigaben.js").exists())
        admin = (STATIC / "admin.html").read_text(encoding="utf-8")
        for merkmal in ('id="nutzer_alt"', 'id="nutzer_referenzbox"', 'id="nutzer_liste"', 'id="freigaben"',
                        "freigaben.js", "anmeldelink.js"):
            self.assertNotIn(merkmal, admin)
        js = (STATIC / "benutzer.js").read_text(encoding="utf-8")
        for merkmal in ("/api/admin/benutzer", "/token", "nutzer_neu", "nutzer_speichern"):
            self.assertNotIn(merkmal, js)
        self.assertIn("/api/admin/praesenz", js)                         # Besuchsübersicht bleibt
        self.assertNotIn("anmeldelink.js", benutzer.SEITE_V2)
        self.assertNotIn("registrieren", benutzer.SEITE_V2)

    def test_sprachschluessel_entfernt(self):
        for sprache in ("de", "en"):
            katalog = sprachmodul.laden(sprache)
            for key in ("ui.login.lan_key_context", "ui.login.lan_key_end", "msg.access.legacy_token_rejected",
                        "msg.access.registration_email_invalid", "ui.admin.user.new_token"):
                self.assertNotIn(key, katalog, (sprache, key))
            for key in katalog:
                self.assertFalse(re.match(r"ui\.login\.(register|registration)", key), key)


if __name__ == "__main__":
    unittest.main()
