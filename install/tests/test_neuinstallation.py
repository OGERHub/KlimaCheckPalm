"""Neuinstallation ohne Altdaten (Release 0.2.0, Nutzerverwaltung Schritt 3b): Installer legt Zugangsdatei im
Zugangsmodell 3 und Profildatei an, web/starten.sh lässt den Start zu, und der Admin legt im frischen Server ein
erstes Projekt mit Projektleitung und Mitglied an.

Alles läuft in einem eigenen Prozess mit leerem HOME und eigenen Daten-, Lauf- und Jobordnern (keine Betriebsdaten,
keine Umgebungsdatei der Instanz). Nur künstliche Zugänge; Testgeheimnisse aus web/tests/test_profile.
"""
import json
import os
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "core"), str(REPO / "web")]
from web.tests import test_profile as hilfe  # noqa: E402

ABLAUF = textwrap.dedent('''
    import asyncio, json, os, sys
    sys.path[:0] = [os.environ["REPO"] + "/install"]
    import konfiguration
    from klimacheck_web import benutzer, profile
    aus = {"zugangsdatei": str(konfiguration.zugangsdatei_anlegen()), "profildatei": str(konfiguration.profildatei_anlegen())}
    aus["datei"] = json.loads(open(os.environ["KC_BENUTZER"]).read())
    aus["startpruefung"] = [benutzer.startpruefung(), profile.startpruefung()]
    from klimacheck_web import server
    from klimacheck_web.speicher import lade_standort_datei
    server.sp.lader = lade_standort_datei
    from web.tests.test_profile import asgi_getaktet as asgi
    admin = profile.COOKIE + "=" + profile.admin_cookie()
    def req(methode, pfad, daten=None, cookie=None):
        return asyncio.run(asgi(server.app, methode, pfad, daten, cookie))
    aus["standorte_vorher"] = req("GET", "/api/standorte", cookie=admin)[2]
    code, _, r = req("POST", "/api/projekt/leer", {"name": "erstes", "titel": "Erstes Projekt", "breite": 50.8,
                                                   "laenge": 8.77, "breite_m": 30, "laenge_m": 20}, cookie=admin)
    aus["leerprojekt"] = [code, r]
    def aktion(name, **daten):
        revision = req("GET", "/api/admin/zugaenge", cookie=admin)[2]["revision"]
        code, _, r = req("POST", "/api/admin/zugaenge", {"aktion": name, "daten": daten, "revision": revision},
                         cookie=admin)
        aus.setdefault("aktionen", []).append([name, code])
        return r
    for login in ("leitung1", "mitglied1"):
        aktion("zugang_anlegen", login=login, nutzervorlage="unterricht", passwort=login + "_Passwort7!")
    aktion("projekt_setzen", projekt="erstes", titel="Erstes Projekt", projektleitung="leitung1")
    uebersicht = aktion("mitglied_hinzufuegen", projekt="erstes", login="mitglied1")
    aus["projekt"] = uebersicht["projekte"]["erstes"]
    for login in ("leitung1", "mitglied1"):
        code, kopf, r = req("POST", "/api/anmelden", {"login": login, "schluessel": login + "_Passwort7!",
                                                     "hinweise_gelesen": True})
        cookie = kopf[b"set-cookie"].decode().split(";")[0]
        aus[login] = {"anmelden": code,
                      "standorte": {p["id"]: p["bereich"] for p in req("GET", "/api/standorte", cookie=cookie)[2]},
                      "ist": req("GET", "/api/zustand?standort=erstes&szenario=ist", cookie=cookie)[0],
                      "variante": req("POST", "/api/szenario", {"standort": "erstes", "name": "v_" + login, "typ": "test",
                                                                "tags": ["synthetisch"]}, cookie=cookie)[0]}
    print("ERGEBNIS " + json.dumps(aus, default=str))
''')


class Neuinstallation(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        self.env.update(hilfe.STARTGEHEIMNISSE, HOME=str(self.r), REPO=str(REPO), KC_ROLLE="gesamt",
                        KC_SPRACHE="de", KC_DATEN=str(self.r / "daten"), KC_PALM_ARBEIT=str(self.r / "palm"),
                        KC_JOBS=str(self.r / "jobs"), KC_BENUTZER=str(self.r / ".config/klimacheck/benutzer_profile.json"),
                        KC_PALM_CSD=str(self.r / "kein_palm"), KC_ABARBEITER="0", KC_IMPRESSUM=str(self.r / "impressum.json"),
                        PYTHONPATH=f"{REPO}:{REPO / 'core'}:{REPO / 'web'}")
        (self.r / "daten").mkdir()

    def test_neuinstallation_startet_und_erstes_projekt_mit_mitglied(self):
        p = subprocess.run([sys.executable, "-c", ABLAUF], env=self.env, cwd=self.r, capture_output=True, text=True,
                           timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        self.assertIn('Zugangsmodell 3', p.stdout)
        aus = json.loads(p.stdout.rsplit("ERGEBNIS ", 1)[1])
        self.assertEqual(aus["zugangsdatei"], self.env["KC_BENUTZER"])            # vom Installer angelegt
        self.assertEqual(aus["datei"], {"version": 3, "zugaenge": {}, "projekte": {}, "szenarioeigentum": {},
                                        "laufordnung": {}})
        self.assertEqual(aus["startpruefung"], [0, 0])
        self.assertEqual(aus["standorte_vorher"], [])                             # keine Altdaten
        self.assertEqual(aus["leerprojekt"][0], 200, aus["leerprojekt"])
        self.assertEqual({c for _, c in aus["aktionen"]}, {200}, aus["aktionen"])
        self.assertEqual((aus["projekt"]["projektleitung"], aus["projekt"]["mitglieder"], aus["projekt"]["titel"]),
                         ("leitung1", ["leitung1", "mitglied1"], "Erstes Projekt"))
        self.assertEqual(aus["leitung1"], {"anmelden": 200, "standorte": {"erstes": "leitung"}, "ist": 200,
                                           "variante": 200})
        self.assertEqual(aus["mitglied1"], {"anmelden": 200, "standorte": {"erstes": "mitglied"}, "ist": 200,
                                            "variante": 200})                  # Schritt 4: eigene Variante

    def test_starten_sh_laesst_die_neue_datei_zu(self):
        """Derselbe Start wie im Dienst (web/starten.sh), mit Platzhalter statt Server."""
        subprocess.run([sys.executable, "-c", "import sys; sys.path[:0]=[sys.argv[1]]; import konfiguration as k; "
                        "k.zugangsdatei_anlegen(); k.profildatei_anlegen()", str(REPO / "install")],
                       env=self.env, check=True, capture_output=True, timeout=60)
        (self.r / "bin").mkdir()
        py = self.r / "bin/python"
        py.write_text(f'#!/bin/sh\nif [ "$1" = -m ]; then echo SERVERSTART; exit 0; fi\nexec {sys.executable} "$@"\n')
        py.chmod(0o700)
        umgebung = self.r / "umgebung.sh"
        umgebung.write_text("export KC_HOST=127.0.0.1\n")
        p = subprocess.run(["bash", str(REPO / "web/starten.sh")], env={**self.env, "KC_UMGEBUNG": str(umgebung),
                                                                       "KC_VENV": str(self.r)},
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)
        self.assertIn("SERVERSTART", p.stdout)

    def test_mitgliedsvariante_sichtbarkeit_freigabe_und_ruecknahme(self):
        """Die Kurzanleitung unterscheidet Projektleitung, Ersteller und andere Mitglieder.
        Tatsächliche Anmeldung, Speicherung, Freigabe und Rücknahme mit denselben Sitzungen.
        """
        ablauf = ABLAUF + textwrap.dedent('''
            aktion("zugang_anlegen", login="mitglied2", nutzervorlage="unterricht", passwort="Mitglied2_Passwort7!")
            aktion("mitglied_hinzufuegen", projekt="erstes", login="mitglied2")
            def anmelden(login, passwort):
                code, kopf, antwort = req("POST", "/api/anmelden", {
                    "login": login, "schluessel": passwort, "hinweise_gelesen": True})
                assert code == 200, antwort
                return kopf[b"set-cookie"].decode().split(";")[0]
            cookies = {login: anmelden(login, passwort) for login, passwort in (
                ("leitung1", "leitung1_Passwort7!"), ("mitglied1", "mitglied1_Passwort7!"),
                ("mitglied2", "Mitglied2_Passwort7!"))}
            cookies["admin"] = admin
            pfad = server.sp._sz_datei("erstes", "v_mitglied1")
            vorher = pfad.read_bytes()
            def sicht():
                aus = {}
                for login, cookie in cookies.items():
                    code, _, antwort = req("GET", "/api/zustand?standort=erstes&szenario=v_mitglied1", cookie=cookie)
                    aus[login] = {"status": code}
                    if code == 200:
                        aus[login]["bearbeitbar"] = antwort["szenario_bearbeitbar"]
                return aus
            ergebnis = {"vorher": sicht(), "gespeicherte_freigaben": [], "aenderungen": []}
            for freigabe, name in ((True, "geteilt"), (False, "zurueckgenommen")):
                code, _, antwort = req("POST", "/api/szenario/freigabe", {
                    "standort": "erstes", "szenario": "v_mitglied1", "freigegeben": freigabe},
                    cookie=cookies["mitglied1"])
                ergebnis["aenderungen"].append(code)
                gespeichert = json.loads(open(os.environ["KC_BENUTZER"]).read())
                eintrag = gespeichert["szenarioeigentum"]["erstes/v_mitglied1"]
                ergebnis["gespeicherte_freigaben"].append(eintrag["freigegeben"])
                ergebnis[name] = sicht()
            ergebnis["szenariodatei_unveraendert"] = pfad.read_bytes() == vorher
            print("SICHTBARKEIT " + json.dumps(ergebnis))
        ''')
        p = subprocess.run([sys.executable, "-c", ablauf], env=self.env, cwd=self.r,
                           capture_output=True, text=True, timeout=300)
        self.assertEqual(p.returncode, 0, p.stderr[-3000:])
        aus = json.loads(p.stdout.rsplit("SICHTBARKEIT ", 1)[1])
        vorher = {login: {"status": 200, "bearbeitbar": True} for login in ("leitung1", "mitglied1", "admin")}
        vorher["mitglied2"] = {"status": 403}
        self.assertEqual(aus["vorher"], vorher)
        self.assertEqual(aus["geteilt"], {**vorher, "mitglied2": {"status": 200, "bearbeitbar": False}})
        self.assertEqual(aus["zurueckgenommen"], vorher)
        self.assertEqual(aus["aenderungen"], [200, 200])
        self.assertEqual(aus["gespeicherte_freigaben"], [True, False])
        self.assertTrue(aus["szenariodatei_unveraendert"])

    def test_erstmeldung_nennt_tatsaechliche_dateiversion_in_deutsch_und_englisch(self):
        for sprache, modelltext in [('de', 'Zugangsmodell 3'), ('en', 'access model 3')]:
            with self.subTest(sprache=sprache):
                ziel = self.r / sprache / 'zugaenge.json'
                env = self.env | {'KC_BENUTZER': str(ziel), 'KC_SPRACHE': sprache}
                p = subprocess.run([sys.executable, '-c',
                    'import sys; sys.path[:0]=[sys.argv[1]]; import konfiguration; konfiguration.zugangsdatei_anlegen()',
                    str(REPO / 'install')], env=env, cwd=self.r, capture_output=True, text=True, timeout=20)
                self.assertEqual(p.returncode, 0, p.stderr)
                self.assertEqual(json.loads(ziel.read_text())['version'], 3)
                self.assertIn(modelltext, p.stdout)


class ASGITesthilfe(unittest.IsolatedAsyncioTestCase):
    async def test_synchrone_route_verwendet_echten_thread_und_middleware(self):
        import threading
        from fastapi import FastAPI
        app = FastAPI()
        hauptthread = threading.get_ident()
        @app.get('/probe')
        def route():
            return {'thread': threading.get_ident(), 'wert': 7}
        @app.middleware('http')
        async def middleware(request, call_next):
            antwort = await call_next(request)
            antwort.headers['X-Testmiddleware'] = 'durchlaufen'
            return antwort
        status, kopf, daten = await hilfe.asgi_getaktet(app, 'GET', '/probe')
        self.assertEqual(status, 200)
        self.assertEqual(daten['wert'], 7)
        self.assertNotEqual(daten['thread'], hauptthread)
        self.assertEqual(kopf[b'x-testmiddleware'], b'durchlaufen')

    async def test_haengender_endpunkt_behaelt_das_fuenf_sekunden_zeitlimit(self):
        import asyncio
        from unittest.mock import patch
        from fastapi import FastAPI
        app = FastAPI()
        abgebrochen = asyncio.Event()
        @app.get('/haengt')
        async def route():
            try:
                await asyncio.Event().wait()
            finally:
                abgebrochen.set()
        # Der echte Abbruch läuft ab; der Beobachter ändert weder Frist noch Implementierung.
        with patch.object(asyncio, 'wait_for', wraps=asyncio.wait_for) as warten:
            with self.assertRaises(TimeoutError):
                await hilfe.asgi_getaktet(app, 'GET', '/haengt')
        self.assertTrue(abgebrochen.is_set())
        self.assertEqual(warten.call_args.args[1], 5)


if __name__ == "__main__":
    unittest.main()
