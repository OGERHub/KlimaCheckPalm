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
    from web.tests.test_profile import asgi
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


if __name__ == "__main__":
    unittest.main()
