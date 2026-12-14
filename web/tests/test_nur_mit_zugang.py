"""Schritt A der Nutzerverwaltung: Jede Anfrage braucht einen Zugang (oder die Admin-Anmeldung).

Der Modus ohne Anmeldung (KC_PUBLIC_MODE=0) und der LAN-Schlüssel (KC_ZUGANG) entfallen; web/starten.sh bricht
mit Altzeilen und mit KC_HOST außer 127.0.0.1 ab (DECISIONS 13.12.). Nur künstliche Bestände.
"""
import hashlib
import hmac
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "web"), str(REPO / "core")]
from web.tests import test_profile as profiltests  # noqa: E402
from klimacheck_web import benutzer, profile, zugang  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

ALTER_COOKIE = "kc_zugang"


class OhneZugangKeinZugriff(unittest.TestCase):
    setUpClass = profiltests.ProfilAPI.__dict__["setUpClass"]
    tearDownClass = profiltests.ProfilAPI.__dict__["tearDownClass"]
    tearDown = profiltests.ProfilAPI.tearDown
    api = profiltests.ProfilAPI.api
    zugang_cookie = profiltests.ProfilAPI.zugang_cookie
    zugang_akteur = profiltests.ProfilAPI.zugang_akteur
    TESTZUGANG = profiltests.ProfilAPI.TESTZUGANG
    testvorlage = profiltests.ProfilAPI.testvorlage

    def setUp(self):
        profiltests.ProfilAPI.setUp(self)
        self.assertNotIn("KC_PUBLIC_MODE", os.environ)
        d = za.leer()
        d["projekte"]["hof"] = {**za.projekt_neu(), "geteilt_mit": "alle", "geteilte_laeufe": []}
        d["zugaenge"]["schule"] = za.zugang_neu("schule", "schule_passwort", "unterricht")
        (self.r / "benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
        self.server._anmeldeversuche.clear()

    def anfrage(self, methode, url, daten=None, cookie=None, headers=None):
        return profiltests.asyncio.run(profiltests.asgi(self.server.app, methode, url, daten, cookie, headers))

    def test_ohne_zugang_auch_vom_rechner_selbst_gesperrt(self):
        for url in ("/api/profil", "/api/zustand?standort=hof&szenario=ist"):
            with self.subTest(url):
                code, _, d = self.anfrage("GET", url)
                self.assertEqual(code, 403, d)
                self.assertEqual(d["message"]["code"], "msg.access.login_required")
        code, _, seite = self.anfrage("GET", "/")
        self.assertEqual(code, 403)
        self.assertIn(b'ui.login.password_prompt', seite)                  # Kontoanmeldung (Modell 2)
        self.assertNotIn(b"Zugangsschl", seite)

    def test_alter_lan_schluessel_oeffnet_nichts(self):
        geheim = "lan_schluessel_alt"
        merkmal = hmac.new(geheim.encode(), b"klimacheck-sitzung", hashlib.sha256).hexdigest()
        with patch.dict(os.environ, {"KC_ZUGANG": geheim}):
            self.assertEqual(self.anfrage("GET", "/api/profil", cookie=f"{ALTER_COOKIE}={merkmal}")[0], 403)
            self.assertEqual(self.anfrage("GET", "/api/profil", headers={"x-kc-zugang": geheim})[0], 403)
            code, kopf, _ = self.anfrage("POST", "/api/anmelden", {"schluessel": geheim, "hinweise_gelesen": True})
            self.assertEqual(code, 403)
            self.assertNotIn(ALTER_COOKIE, kopf.get(b"set-cookie", b"").decode())

    def test_anmeldeseite_ist_kontoanmeldung(self):
        code, _, seite = self.anfrage("GET", "/anmelden")
        self.assertEqual(code, 200)
        self.assertIn(b'ui.login.password_prompt', seite)
        self.assertNotIn(b"lan_prompt", seite)

    def test_mit_zugang_und_als_admin(self):
        code, kopf, d = self.anfrage("POST", "/api/anmelden", {"login": "schule", "schluessel": "schule_passwort",
                                                               "hinweise_gelesen": True})
        self.assertEqual(code, 200, d)
        cookie = kopf[b"set-cookie"].decode().split(";")[0]
        self.assertEqual(self.anfrage("GET", "/api/profil", cookie=cookie)[0], 200)
        self.assertEqual(self.api("GET", "/api/profil", admin=True)[0], 200)

    def test_abmelden_loescht_auch_alten_lan_cookie(self):
        koepfe = []
        orig = profiltests.asgi

        async def mitschreiben(app, *a, **kw):                          # alle set-cookie-Zeilen, nicht nur die letzte
            async def app2(scope, receive, send):
                async def send2(m):
                    if m["type"] == "http.response.start":
                        koepfe.extend(v.decode() for k, v in m["headers"] if k == b"set-cookie")
                    await send(m)
                await app(scope, receive, send2)
            return await orig(app2, *a, **kw)
        self.assertEqual(profiltests.asyncio.run(mitschreiben(self.server.app, "POST", "/api/abmelden", {}))[0], 200)
        self.assertTrue(any(z.startswith(ALTER_COOKIE + "=") and "Max-Age=0" in z for z in koepfe), koepfe)

    def test_zugangsmodul_ohne_lan_schluessel(self):
        for name in ("schluessel", "merkmal", "erlaubt", "pruefen", "SEITE", "COOKIE", "KOPF", "OFFEN"):
            self.assertFalse(hasattr(zugang, name), name)
        self.assertFalse(hasattr(benutzer, "oeffentlich"))
        self.assertEqual(zugang.absender("127.0.0.1", {"cf-connecting-ip": "203.0.113.7"}), "203.0.113.7")
        self.assertTrue(zugang.lokal("127.0.0.1", {}))
        self.assertFalse(zugang.lokal("127.0.0.1", {"cf-ray": "x"}))


class Startskript(unittest.TestCase):
    """web/starten.sh: Altzeilen KC_PUBLIC_MODE/KC_ZUGANG und KC_HOST außer 127.0.0.1 brechen den Start ab."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        (self.r / "bin").mkdir()
        py = self.r / "bin/python"                  # Platzhalter-Python: startet keinen Server
        py.write_text('#!/bin/sh\nif [ "$1" = -m ]; then echo SERVERSTART; fi\nexit 0\n')
        py.chmod(0o700)
        self.umgebung = self.r / "umgebung.sh"

    def start(self, inhalt, **extra):
        self.umgebung.write_text(inhalt)
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        env.update(KC_UMGEBUNG=str(self.umgebung), KC_VENV=str(self.r), KC_IMPRESSUM=str(self.r / "impressum.json"),
                   KC_DATEN=str(self.r / "daten"), KC_ABARBEITER="0", HOME=str(self.r), **extra)
        p = subprocess.run(["bash", str(REPO / "web/starten.sh")], env=env, capture_output=True, text=True, timeout=20)
        return p.returncode, p.stdout, p.stderr

    def test_altzeilen_brechen_mit_datei_und_zeile_ab(self):
        for name, wert in (("KC_PUBLIC_MODE", "1"), ("KC_PUBLIC_MODE", "0"), ("KC_ZUGANG", "geheimer_lan_wert")):
            with self.subTest(name=name, wert=wert):
                code, aus, fehler = self.start(f"export KC_DATEN={self.r}/daten\n# Kommentar\nexport {name}={wert}\n")
                self.assertEqual(code, 2, aus + fehler)
                self.assertNotIn("SERVERSTART", aus)
                self.assertIn(f"{self.umgebung}:3", fehler)
                self.assertIn(name, fehler)
                self.assertIn("entfällt", fehler)                          # DE
                self.assertIn("no longer supported", fehler)               # EN
                self.assertIn("umgebung_bereinigen.py", fehler)
                self.assertNotIn("geheimer_lan_wert", fehler)

    def test_altvariable_aus_der_prozessumgebung(self):
        code, aus, fehler = self.start("export KC_HOST=127.0.0.1\n", KC_PUBLIC_MODE="1")
        self.assertEqual(code, 2, aus + fehler)
        self.assertIn("KC_PUBLIC_MODE", fehler)
        self.assertIn("Prozessumgebung", fehler)
        self.assertIn("process environment", fehler)

    def test_netzadresse_bricht_ab(self):
        for host in ("0.0.0.0", "192.168.1.20", "localhost", "::1"):
            with self.subTest(host):
                code, aus, fehler = self.start(f"export KC_HOST={host}\n")
                self.assertEqual(code, 2, aus + fehler)
                self.assertIn("KC_HOST", fehler)
                self.assertIn("127.0.0.1", fehler)
                self.assertIn("Tunnel", fehler)
                self.assertNotIn("SERVERSTART", aus)

    def test_saubere_umgebung_startet(self):
        code, aus, fehler = self.start("export KC_HOST=127.0.0.1\nexport KC_PORT=8099\n")
        self.assertEqual(code, 0, aus + fehler)
        self.assertIn("SERVERSTART", aus)
        self.assertIn("127.0.0.1:8099", fehler)


if __name__ == "__main__":
    unittest.main()
