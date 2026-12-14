"""Härtung nach dem Sicherheitsdurchgang (Projektleiter 13.12.2026).

- `kartenwerte.js` ist ohne Anmeldung nicht mehr erreichbar (weder Anmelde- noch Admin-Seite laden es).
- Keine FastAPI-Dokumentation (`/docs`, `/redoc`, `/openapi.json`), auch nicht für Admin oder Zugänge.
- `/api/admin/session` verrät nicht mehr, ob ein Adminpasswort gesetzt ist („eingerichtet“ entfällt).
- Kein Rückfall auf das Klartext-Adminpasswort `KC_ADMIN_PASSWORT`, weder bei der Passwortprüfung noch als
  Sitzungsschlüssel. Fehlen `KC_ADMIN_PASSWORT_HASH` oder `KC_SITZUNG_SCHLUESSEL` (oder sind sie ungültig), bricht der
  Start mit Meldung ab (DE/EN, ohne Werte).
- Zugriffsprotokoll: eigene Datei mit täglicher Rotation und 14 Tagen Aufbewahrung, nicht im Journal.
- Admin-Anmeldungen und Sammeleinträge zu Fehlversuchen und Sperren in KC_PROTOKOLL, ohne Adresse und Login.
Nur künstliche Werte in temporären Ordnern.
"""
import asyncio
import json
import logging
import os
import re
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import anmeldestatistik, profile, sprachmodul, zugriffsprotokoll
from klimacheck_web import zugaenge as za

REPO = Path(__file__).resolve().parents[2]
STATIC = REPO / "web/klimacheck_web/static"
SCHLUESSEL = "s" * 40


class Geheimnisse(unittest.TestCase):
    """Nur noch Hash und eigener Sitzungsschlüssel; kein Klartext-Adminpasswort."""

    def test_kein_klartext_rueckfall_bei_der_passwortpruefung(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "klartext_nur_test", "KC_ADMIN_PASSWORT_HASH": "",
                                     "KC_SITZUNG_SCHLUESSEL": SCHLUESSEL}):
            self.assertFalse(profile.passwort_pruefen("klartext_nur_test"))
        self.assertFalse(hasattr(profile, "admin_passwort"))
        self.assertFalse(hasattr(profile, "admin_eingerichtet"))

    def test_kein_rueckfall_des_sitzungsschluessels(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "klartext_nur_test_mit_mehr_als_32_zeichen_xx",
                                     "KC_SITZUNG_SCHLUESSEL": ""}):
            self.assertEqual(profile.sitzungsschluessel(), "")
            with self.assertRaises(ValueError):
                profile.admin_cookie()
            self.assertFalse(profile.ist_admin("9999999999.abc"))

    def test_hash_und_schluessel(self):
        h = za.passwort_hash("adminpasswort1")
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT_HASH": h, "KC_SITZUNG_SCHLUESSEL": SCHLUESSEL}):
            self.assertTrue(profile.passwort_pruefen("adminpasswort1"))
            self.assertFalse(profile.passwort_pruefen("falsch"))
            self.assertTrue(profile.ist_admin(profile.admin_cookie()))

    def test_befund_ohne_werte(self):
        h = za.passwort_hash("adminpasswort1")
        faelle = (
            ({"KC_ADMIN_PASSWORT_HASH": h, "KC_SITZUNG_SCHLUESSEL": SCHLUESSEL}, []),
            ({"KC_ADMIN_PASSWORT_HASH": "", "KC_SITZUNG_SCHLUESSEL": SCHLUESSEL}, ["KC_ADMIN_PASSWORT_HASH"]),
            ({"KC_ADMIN_PASSWORT_HASH": "kein_hash", "KC_SITZUNG_SCHLUESSEL": SCHLUESSEL}, ["KC_ADMIN_PASSWORT_HASH"]),
            ({"KC_ADMIN_PASSWORT_HASH": h, "KC_SITZUNG_SCHLUESSEL": ""}, ["KC_SITZUNG_SCHLUESSEL"]),
            ({"KC_ADMIN_PASSWORT_HASH": h, "KC_SITZUNG_SCHLUESSEL": "kurz"}, ["KC_SITZUNG_SCHLUESSEL"]),
            ({"KC_ADMIN_PASSWORT_HASH": "", "KC_SITZUNG_SCHLUESSEL": ""},
             ["KC_ADMIN_PASSWORT_HASH", "KC_SITZUNG_SCHLUESSEL"]),
        )
        for env, erwartet in faelle:
            with self.subTest(env={k: bool(v) for k, v in env.items()}), patch.dict(os.environ, env):
                self.assertEqual(profile.geheimnisbefund(), erwartet)

    def test_meldungen_de_en(self):
        for name in ("KC_ADMIN_PASSWORT_HASH", "KC_SITZUNG_SCHLUESSEL"):
            for sprache in ("de", "en"):
                text = sprachmodul.text(f"cli.secrets.missing.{name}", {}, sprache)
                self.assertIn(name, text)
                self.assertIn("scripts/geheimnisse.py", text)
                self.assertIn("Start abgebrochen" if sprache == "de" else "Start aborted", text)


class Ersteinrichtung(unittest.TestCase):
    """scripts/geheimnisse.py adminpasswort --schreiben --wenn-fehlt (Installer, Release 0.2.0-rc2)."""

    def aufruf(self, umgebung, env):
        return subprocess.run([sys.executable, str(Path(__file__).resolve().parents[2] / "scripts/geheimnisse.py"),
                               "adminpasswort", "--schreiben", "--wenn-fehlt", "--umgebung", str(umgebung)],
                              env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60,
                              start_new_session=True)   # ohne Terminal: getpass liest die (leere) Standardeingabe

    def test_vorhanden_uebernahme_und_ohne_eingabe(self):
        with tempfile.TemporaryDirectory() as tmp:
            u = Path(tmp) / "umgebung.sh"
            env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")} | {"KC_SPRACHE": "de"}
            r = self.aufruf(u, env)                                   # kein Hash, keine Eingabe: Abbruch mit Hinweis
            self.assertEqual(r.returncode, 2, r.stderr)
            self.assertIn("geheimnisse.py adminpasswort --schreiben", r.stderr)
            self.assertFalse(u.exists())
            h = za.passwort_hash("adminpasswort1")
            r = self.aufruf(u, env | {"KC_ADMIN_PASSWORT_HASH": h})   # fertiger Hash wird übernommen
            self.assertEqual(r.returncode, 0, r.stderr)
            inhalt = u.read_text()
            self.assertIn(f"export KC_ADMIN_PASSWORT_HASH='{h}'", inhalt)
            self.assertIn("export KC_SITZUNG_SCHLUESSEL=", inhalt)
            self.assertNotIn(h, r.stdout + r.stderr)
            r = self.aufruf(u, env | {"KC_ADMIN_PASSWORT_HASH": za.passwort_hash("anderespasswort")})
            self.assertEqual(r.returncode, 0, r.stderr)                # vorhandener Hash bleibt
            self.assertIn("Adminpasswort vorhanden", r.stdout)
            self.assertEqual(u.read_text(), inhalt)


class Startskript(unittest.TestCase):
    """web/starten.sh bricht ohne Hash oder Sitzungsschlüssel ab und nennt keine Werte."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        (self.r / "bin").mkdir()
        py = self.r / "bin/python"
        py.write_text(f'#!/bin/sh\nif [ "$1" = -m ]; then echo SERVERSTART; exit 0; fi\nexec {sys.executable} "$@"\n')
        py.chmod(0o700)
        zugaenge = self.r / "privat/benutzer_profile.json"
        zugaenge.parent.mkdir()
        zugaenge.write_text(json.dumps(za.leer()))
        p = self.r / "daten/gemeinsam/unterrichtsprofile.json"
        p.parent.mkdir(parents=True)
        p.write_bytes(profile.VORLAGE.read_bytes())

    def start(self, **extra):
        umgebung = self.r / "umgebung.sh"
        umgebung.write_text("export KC_HOST=127.0.0.1\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        env.update(KC_UMGEBUNG=str(umgebung), KC_VENV=str(self.r), KC_IMPRESSUM=str(self.r / "impressum.json"),
                   KC_DATEN=str(self.r / "daten"), KC_ABARBEITER="0", HOME=str(self.r),
                   KC_BENUTZER=str(self.r / "privat/benutzer_profile.json"), PYTHONPATH=f"{REPO / 'core'}:{REPO / 'web'}")
        env.update(hilfe.STARTGEHEIMNISSE)
        env.update(extra)
        p = subprocess.run(["bash", str(REPO / "web/starten.sh")], env=env, capture_output=True, text=True, timeout=60)
        return p.returncode, p.stdout, p.stderr

    def test_mit_hash_und_schluessel_startet(self):
        code, aus, fehler = self.start()
        self.assertEqual(code, 0, aus + fehler)
        self.assertIn("SERVERSTART", aus)

    def test_fehlender_oder_ungueltiger_wert_bricht_ab(self):
        for extra, name in (({"KC_ADMIN_PASSWORT_HASH": ""}, "KC_ADMIN_PASSWORT_HASH"),
                            ({"KC_ADMIN_PASSWORT_HASH": "WERTX_kein_hash"}, "KC_ADMIN_PASSWORT_HASH"),
                            ({"KC_SITZUNG_SCHLUESSEL": ""}, "KC_SITZUNG_SCHLUESSEL"),
                            ({"KC_SITZUNG_SCHLUESSEL": "WERTX_kurz"}, "KC_SITZUNG_SCHLUESSEL"),
                            ({"KC_ADMIN_PASSWORT_HASH": "", "KC_ADMIN_PASSWORT": "WERTX_klartext_nur_test"},
                             "KC_ADMIN_PASSWORT_HASH")):
            with self.subTest(name=name, extra=sorted(extra)):
                code, aus, fehler = self.start(**extra)
                self.assertEqual(code, 2, aus + fehler)
                self.assertNotIn("SERVERSTART", aus)
                self.assertIn(name, fehler)
                self.assertIn("Start abgebrochen", fehler)
                self.assertIn("Start aborted", fehler)
                self.assertNotIn("WERTX", aus + fehler)
                self.assertNotIn(SCHLUESSEL, aus + fehler)


class OffeneWege(unittest.TestCase):
    setUpClass = classmethod(hilfe.ProfilAPI.setUpClass.__func__)
    tearDownClass = classmethod(hilfe.ProfilAPI.tearDownClass.__func__)
    setUp = hilfe.ProfilAPI.setUp
    tearDown = hilfe.ProfilAPI.tearDown
    api = hilfe.ProfilAPI.api
    zugang_cookie = hilfe.ProfilAPI.zugang_cookie
    TESTZUGANG = hilfe.ProfilAPI.TESTZUGANG
    testvorlage = hilfe.ProfilAPI.testvorlage

    def req(self, method, path, data=None, cookie=None, headers=None):
        return asyncio.run(hilfe.asgi(self.server.app, method, path, data, cookie, headers))

    def admin(self):
        return profile.COOKIE + "=" + profile.admin_cookie()

    def test_kartenwerte_nur_mit_anmeldung(self):
        self.assertEqual(self.req("GET", "/kartenwerte.js")[0], 403)
        self.assertEqual(self.req("GET", "/kartenwerte.js", cookie=self.zugang_cookie())[0], 200)
        for pfad in ("/sprache.js", "/benutzer.js", "/zugaenge.js", "/zugangseditor.js", "/lernpfade.js"):   # Admin-Seite vor der Anmeldung
            self.assertEqual(self.req("GET", pfad)[0], 200, pfad)

    def test_keine_api_dokumentation(self):
        self.assertIsNone(self.server.app.openapi_url)
        self.assertIsNone(self.server.app.docs_url)
        self.assertIsNone(self.server.app.redoc_url)
        for cookie in (None, self.zugang_cookie(), self.admin()):
            for pfad in ("/docs", "/redoc", "/openapi.json", "/docs/oauth2-redirect"):
                with self.subTest(pfad=pfad, angemeldet=bool(cookie)):
                    self.assertIn(self.req("GET", pfad, cookie=cookie)[0], (403, 404))
                    if cookie:
                        self.assertEqual(self.req("GET", pfad, cookie=cookie)[0], 404)

    def test_watchdog_erkennt_den_echten_sprachkatalog(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location("netz_watchdog_haertung", REPO / "scripts/netz_watchdog.py")
        w = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(w)
        code, kopf, _ = self.req("GET", "/api/sprache/de")
        self.assertEqual(code, 200)
        from fastapi.responses import JSONResponse
        self.assertTrue(JSONResponse(self.server.sprachkatalog("de")).body.startswith(w.KATALOGANFANG))

    def test_admin_session_ohne_eingerichtet(self):
        code, _, d = self.req("GET", "/api/admin/session")
        self.assertEqual(code, 200)
        self.assertEqual(set(d), {"admin", "ansicht_als"})
        self.assertFalse(d["admin"])
        self.assertTrue(self.req("GET", "/api/admin/session", cookie=self.admin())[2]["admin"])

    def test_admin_seite_und_texte_ohne_einrichtungshinweis(self):
        html = (STATIC / "admin.html").read_text(encoding="utf-8")
        self.assertNotIn("eingerichtet", html)
        self.assertNotIn("admin_setup", html)
        for sprache in ("de", "en"):
            texte = json.loads((REPO / f"web/klimacheck_web/i18n/{sprache}.json").read_text(encoding="utf-8"))
            self.assertNotIn("ui.login.admin_setup", texte)
            self.assertNotIn("msg.access.admin_password_not_set", texte)

    def test_klartextpasswort_meldet_sich_nicht_an(self):
        with patch.dict(os.environ, {"KC_ADMIN_PASSWORT": "klartext_nur_test"}):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "klartext_nur_test"})[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"})[0], 200)

    def test_admin_anmeldung_und_sperre_im_protokoll_ohne_adresse(self):
        kopf = {"cf-connecting-ip": "203.0.113.77"}
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "nur_test"}, headers=kopf)[0], 200)
        for _ in range(5):
            self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "falsch"}, headers=kopf)[0], 401)
        self.assertEqual(self.api("POST", "/api/admin/anmelden", {"passwort": "falsch"}, headers=kopf)[0], 429)
        for _ in range(11):
            self.req("POST", "/api/anmelden", {"login": "niemand_nur_test", "schluessel": "x" * 10,
                                                "hinweise_gelesen": True}, headers=kopf)
        self.server.anmeldungen.leeren()
        text = self.sp.k.protokoll.read_text(encoding="utf-8")
        eintraege = [json.loads(z) for z in text.splitlines()]
        self.assertIn("admin_angemeldet", [e["aktion"] for e in eintraege])
        [summe] = [e for e in eintraege if e["aktion"] == "anmeldeversuche"]
        self.assertEqual(summe["admin_fehlversuche"], 5)
        self.assertEqual(summe["admin_sperren"], 1)
        self.assertEqual(summe["admin_abgewiesen"], 1)
        self.assertEqual(summe["zugang_fehlversuche"], 10)
        self.assertEqual(summe["zugang_sperren"], 1)
        self.assertEqual(summe["zugang_abgewiesen"], 1)
        self.assertLess(summe["von"], summe["bis"])
        self.assertNotIn("203.0.113", text)
        self.assertNotIn("niemand_nur_test", text)


class Sammeleintrag(unittest.TestCase):
    def test_fenster_je_minute_und_leeren(self):
        geschrieben, uhr = [], [1_800_000_000.0]
        s = anmeldestatistik.Sammler(lambda aktion, **d: geschrieben.append((aktion, d)), uhr=lambda: uhr[0],
                                     zeitgeber=False)
        s.zaehlen("admin_fehlversuche")
        s.zaehlen("admin_fehlversuche")
        self.assertEqual(geschrieben, [])
        uhr[0] += 61
        s.zaehlen("zugang_fehlversuche")
        self.assertEqual(len(geschrieben), 1)
        aktion, d = geschrieben[0]
        self.assertEqual(aktion, "anmeldeversuche")
        self.assertEqual(d["admin_fehlversuche"], 2)
        self.assertEqual(d["zugang_fehlversuche"], 0)
        self.assertEqual(datetime.fromisoformat(d["bis"]) - datetime.fromisoformat(d["von"]), timedelta(seconds=60))
        s.leeren()
        self.assertEqual(geschrieben[1][1]["zugang_fehlversuche"], 1)
        s.leeren()
        self.assertEqual(len(geschrieben), 2)                                # leeres Fenster: kein Eintrag
        with self.assertRaises(ValueError):
            s.zaehlen("adresse")

    def test_zeitgeber_schreibt_ohne_weiteres_ereignis(self):
        geschrieben = []
        s = anmeldestatistik.Sammler(lambda aktion, **d: geschrieben.append(aktion), fenster_s=0.2)
        s.zaehlen("admin_sperren")
        for _ in range(50):
            if geschrieben:
                break
            time.sleep(0.05)
        self.assertEqual(geschrieben, ["anmeldeversuche"])


class Zugriffsprotokoll(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datei = Path(self.tmp.name) / "protokoll/zugriffe.log"
        logger = logging.getLogger("uvicorn.access")
        vorher = (list(logger.handlers), logger.propagate, logger.level)
        self.addCleanup(lambda: (setattr(logger, "handlers", vorher[0]), setattr(logger, "propagate", vorher[1]),
                                 logger.setLevel(vorher[2])))

    def test_aufbewahrung_und_nicht_im_journal(self):
        self.assertEqual(zugriffsprotokoll.AUFBEWAHRUNG_TAGE, 14)
        self.datei.parent.mkdir(parents=True)
        alt = self.datei.with_name("zugriffe.log.2000-01-01")
        alt.write_text("alt\n")
        jung = self.datei.with_name("zugriffe.log." + datetime.now(timezone.utc).strftime("%Y-%m-%d"))
        jung.write_text("jung\n")
        fremd = self.datei.with_name("web.jsonl")
        fremd.write_text("{}\n")
        os.utime(alt, (time.time() - 20 * 86400,) * 2)
        handler = zugriffsprotokoll.einrichten(self.datei)
        self.addCleanup(handler.close)
        self.assertFalse(alt.exists())                                        # älter als 14 Tage: gelöscht
        self.assertTrue(jung.exists())
        self.assertTrue(fremd.exists())                                       # nur eigene Dateien
        self.assertEqual(handler.backupCount, 13)                             # heute + 13 Tage
        self.assertEqual(handler.when, "MIDNIGHT")
        self.assertTrue(handler.utc)
        logger = logging.getLogger("uvicorn.access")
        self.assertFalse(logger.propagate)
        self.assertEqual(logger.handlers, [handler])                         # kein Ausgabekanal ins Journal
        logger.info('%s - "%s %s HTTP/%s" %d', "198.51.100.4:5555", "POST", "/api/admin/anmelden", "1.1", 401)
        handler.flush()
        zeile = self.datei.read_text(encoding="utf-8")
        self.assertIn("198.51.100.4", zeile)
        self.assertIn("/api/admin/anmelden", zeile)
        self.assertIn("401", zeile)
        self.assertEqual(self.datei.stat().st_mode & 0o777, 0o600)

    def test_nur_pfad_ohne_query(self):
        """Nacharbeit 13.12.2026: Kennungen in einer Query dürfen nicht neben der Adresse im Protokoll stehen."""
        handler = zugriffsprotokoll.einrichten(self.datei)
        self.addCleanup(handler.close)
        logger = logging.getLogger("uvicorn.access")
        logger.info('%s - "%s %s HTTP/%s" %d', "198.51.100.4:5555", "GET",
                    "/api/profil?besuch=0123456789abcdef&login=probe", "1.1", 200)
        logger.info('%s - "%s %s HTTP/%s" %d', "198.51.100.4:5555", "GET", "/api/sprache/de", "1.1", 200)
        handler.flush()
        zeilen = self.datei.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(zeilen), 2)
        self.assertIn('"GET /api/profil HTTP/1.1" 200', zeilen[0])
        self.assertIn('"GET /api/sprache/de HTTP/1.1" 200', zeilen[1])
        for wort in ("?", "besuch", "0123456789abcdef", "probe"):
            self.assertNotIn(wort, "\n".join(zeilen), wort)

    def test_ohne_variable_keine_einrichtung(self):
        with patch.dict(os.environ, {"KC_ZUGRIFFSPROTOKOLL": ""}):
            self.assertIsNone(zugriffsprotokoll.aus_umgebung())
        with patch.dict(os.environ, {"KC_ZUGRIFFSPROTOKOLL": str(self.datei)}):
            handler = zugriffsprotokoll.aus_umgebung()
            self.addCleanup(handler.close)
            self.assertEqual(Path(handler.baseFilename), self.datei)

    def test_starten_setzt_die_variable(self):
        text = (REPO / "web/starten.sh").read_text(encoding="utf-8")
        self.assertIn("export KC_ZUGRIFFSPROTOKOLL=${KC_ZUGRIFFSPROTOKOLL:-$(dirname \"$KC_PROTOKOLL\")/zugriffe.log}",
                      text)

    def test_datenschutzhinweise_nennen_zweck_und_frist(self):
        for sprache, woerter in (("de", ("Zugriffsprotokoll", "14 Tage", "IP-Adresse")),
                                 ("en", ("access log", "14 days", "IP address"))):
            text = (REPO / f"docs/web/{sprache}/datenschutz.md").read_text(encoding="utf-8")
            for wort in woerter:
                self.assertIn(wort, text, (sprache, wort))


class KennungenNichtInDerUrl(unittest.TestCase):
    """Nacharbeit 13.12.2026: Besuchskennung, Logins und Schlüssel stehen in keiner URL der Oberfläche."""
    MUSTER = re.compile(r"[?&](besuch|login|token|schluessel|passwort|kennung)=")

    def test_oberflaeche_ohne_kennungen_in_der_query(self):
        funde = []
        for datei in sorted((REPO / "web/klimacheck_web/static").glob("*")):
            if datei.suffix not in (".js", ".html"):
                continue
            for nr, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
                if self.MUSTER.search(zeile) or "URLSearchParams({profil:profilId,login})" in zeile:
                    funde.append(f"{datei.name}:{nr}")
        self.assertEqual(funde, [])

    def test_server_liest_besuch_nicht_aus_der_query(self):
        text = (REPO / "web/klimacheck_web/server.py").read_text(encoding="utf-8")
        self.assertNotIn('query_params.get("besuch"', text)
        self.assertIn('headers.get("x-kc-besuch"', text)


if __name__ == "__main__":
    unittest.main()
