"""Journal ohne Adressen und Logins (Projektleiter 13.12.2026, Nacharbeit zur Härtung).

Startet den echten Server über web/starten.sh als eigenen Prozess, so wie systemd ihn startet, und fängt stdout und
stderr auf: Das ist genau das, was im Journal landet. Anfragen mit einer Absenderadresse über X-Forwarded-For (wie
hinter dem Tunnel), Anmeldeversuche mit Login, ein Admin-Fehlversuch und eine unbekannte Adresse. Danach darf die
Ausgabe weder die Absenderadresse noch einen Login noch eine Zugriffszeile enthalten; die Zugriffe stehen nur im
eigenen Zugriffsprotokoll. Nur künstliche Werte in temporären Ordnern.
"""
import json
import os
import re
import signal
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from web.tests import test_profile as hilfe
from klimacheck_web import profile
from klimacheck_web import zugaenge as za

REPO = Path(__file__).resolve().parents[2]
ADRESSE = "198.51.100.77"                    # Dokumentationsnetz (RFC 5737)
LOGIN = "journalprobe_login"
FALSCH = "journalprobe_unbekannt"
ZUGRIFF = re.compile(r'"(GET|POST|PUT|DELETE|HEAD|PATCH) ')


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class JournalOhneAdressen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        r = Path(cls.tmp.name)
        (r / "privat").mkdir()
        d = za.leer()
        d["zugaenge"][LOGIN] = za.zugang_neu(LOGIN, "journalprobe_passwort", "offen")
        (r / "privat/benutzer_profile.json").write_text(json.dumps(za.pruefe(d)))
        p = r / "daten/gemeinsam/unterrichtsprofile.json"
        p.parent.mkdir(parents=True)
        p.write_bytes(profile.VORLAGE.read_bytes())
        (r / "umgebung.sh").write_text("export KC_HOST=127.0.0.1\n")
        cls.port = _freier_port()
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        env.update(KC_UMGEBUNG=str(r / "umgebung.sh"), KC_IMPRESSUM=str(r / "impressum.json"), KC_DATEN=str(r / "daten"),
                   KC_ABARBEITER="0", KC_PORT=str(cls.port), HOME=str(r), KC_BENUTZER=str(r / "privat/benutzer_profile.json"),
                   KC_PALM_CSD=str(r / "kein_palm"), KC_ROLLE="web", KC_SPRACHE="de")
        env.update(hilfe.STARTGEHEIMNISSE)
        cls.zugriffe = r / "daten/protokoll/zugriffe.log"
        cls.proc = subprocess.Popen(["bash", str(REPO / "web/starten.sh")], env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, text=True, start_new_session=True)
        ende = time.time() + 90
        while time.time() < ende:
            if cls.proc.poll() is not None:
                break
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{cls.port}/api/sprache/de", timeout=2).read()
                break
            except urllib.error.HTTPError:
                break
            except OSError:
                time.sleep(0.3)
        cls.antworten = [cls.anfrage("GET", "/anmelden"),
                         cls.anfrage("POST", "/api/anmelden", {"login": FALSCH, "schluessel": "x", "hinweise_gelesen": True}),
                         cls.anfrage("POST", "/api/anmelden", {"login": LOGIN, "schluessel": "falsch", "hinweise_gelesen": True}),
                         cls.anfrage("POST", "/api/anmelden", {"login": LOGIN, "schluessel": "journalprobe_passwort",
                                                               "hinweise_gelesen": True}),
                         cls.anfrage("POST", "/api/admin/anmelden", {"passwort": "falsch"}),
                         cls.anfrage("GET", f"/gibt/es/nicht?login={LOGIN}")]
        time.sleep(0.5)
        os.killpg(cls.proc.pid, signal.SIGTERM)
        try:
            cls.ausgabe = cls.proc.communicate(timeout=30)[0]
        except subprocess.TimeoutExpired:
            os.killpg(cls.proc.pid, signal.SIGKILL)
            cls.ausgabe = cls.proc.communicate()[0]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    @classmethod
    def anfrage(cls, methode, pfad, daten=None):
        req = urllib.request.Request(f"http://127.0.0.1:{cls.port}{pfad}", method=methode,
                                     data=None if daten is None else json.dumps(daten).encode(),
                                     headers={"X-Forwarded-For": ADRESSE, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as a:
                return a.status
        except urllib.error.HTTPError as e:
            return e.code
        except OSError:
            return None

    def test_server_lief_und_antwortete(self):
        self.assertIn("Application startup complete", self.ausgabe, self.ausgabe[-2000:])
        self.assertNotIn(None, self.antworten, self.ausgabe[-2000:])
        self.assertEqual(self.antworten[3], 200)            # richtige Anmeldung
        self.assertEqual(self.antworten[4], 401)            # Admin-Fehlversuch

    def test_journal_ohne_adresse_login_und_zugriffszeilen(self):
        zeilen = self.ausgabe.splitlines()
        self.assertEqual([z for z in zeilen if ADRESSE in z], [])
        self.assertEqual([z for z in zeilen if LOGIN in z or FALSCH in z], [])
        self.assertEqual([z for z in zeilen if ZUGRIFF.search(z)], [])
        # Adressen überhaupt: nur die eigene Lauschadresse in den Startzeilen
        ip = re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b")
        self.assertEqual({a for z in zeilen for a in ip.findall(z)} - {"127.0.0.1"}, set())

    def test_zugriffe_nur_im_zugriffsprotokoll(self):
        text = self.zugriffe.read_text(encoding="utf-8")
        self.assertIn(ADRESSE, text)
        self.assertEqual(len([z for z in text.splitlines() if ADRESSE in z]), len(self.antworten))
        self.assertNotIn(LOGIN, text)                       # Pfad ohne Query (Nacharbeit Besuchskennung)
        self.assertNotIn("?", text)


if __name__ == "__main__":
    unittest.main()
