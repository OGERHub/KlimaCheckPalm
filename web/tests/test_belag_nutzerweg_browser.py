"""Ende-zu-Ende: eigener Belag vom Materialeditor bis zur Zuweisung im echten Browser (künstliche Daten).

Eigener Server (uvicorn) mit temporärem Datenordner, eigener Zugangsdatei (KC_BENUTZER) und eigener Profildatei
(KC_PROFILE) aus den Fixtures von test_profile; den Testzugang legt der Test an. Die Bedienung macht
belag_nutzerweg_browser.js mit Playwright: anmelden, Szenario öffnen, neuen Belag mit einem zufällig gewählten
angebotenen Bodenprofil anlegen und speichern, Werkzeug Belag, zuweisen; dazu ein unvollständiger Belag, der
ausgegraut mit Grund erscheint. Danach prüft der Test die gespeicherte Maßnahme im Szenario.
"""
import asyncio
import copy
import json
import os
import random
import shutil
import socket
import subprocess
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import profile
from klimacheck_web import zugaenge as za

NODE = shutil.which('node')
CHROME = shutil.which('google-chrome') or shutil.which('chromium')
SKRIPT = Path(__file__).with_name('belag_nutzerweg_browser.js')


def _playwright():
    return bool(NODE) and subprocess.run([NODE, '-e', "require('playwright')"], capture_output=True).returncode == 0


FEHLT = [n for n, da in (('node', NODE), ('Chrome/Chromium', CHROME), ('Playwright für Node', _playwright())) if not da]


@unittest.skipIf(FEHLT, 'Headless-Browser unvollständig, es fehlt: ' + ', '.join(FEHLT))
class BelagNutzerweg(unittest.TestCase):
    LOGIN, PASSWORT = 'gruppe_e2e', 'Künstlich-E2E-7!'
    LESEN, LESEPASSWORT = 'gruppe_lesen_e2e', 'Künstlich-Lesen-8!'   # wie testzugang2: ohne Materialrecht

    @classmethod
    def setUpClass(cls):
        hilfe.ProfilAPI.setUpClass()

    @classmethod
    def tearDownClass(cls):
        hilfe.ProfilAPI.tearDownClass()

    def setUp(self):
        self.h = hilfe.ProfilAPI('test_localhost_ist_kein_admin')
        self.h.setUp()
        self.addCleanup(self.h.tearDown)
        self.path = self.h.r / 'benutzer_profile.json'
        env = patch.dict(os.environ, {'KC_BENUTZER': str(self.path)})
        env.start()
        self.addCleanup(env.stop)
        # Betriebsnahes Profil: Unterricht mit eingeschränkter Materialauswahl und dem Recht, Materialien zu bearbeiten
        p = self.h.schule()
        p['rechte'] = sorted(set(p['rechte']) | {'materialien_bearbeiten'})
        self.assertIsNotNone(p['unterricht']['materialien'])
        lesen = copy.deepcopy(p)
        lesen['rechte'] = [r for r in p['rechte'] if r != 'materialien_bearbeiten']
        lesen['titel'] = 'Schulhof lesen'                        # doppelte Titel weist der Server ab
        self.h.d['profile']['unterricht_lesen'] = lesen
        profile.Profile(self.h.pfad).speichern(self.h.d)
        self.h.server._anmeldeversuche.clear()
        d = za.leer()
        d['projekte']['hof'] = za.projekt_neu('Hof')
        d['zugaenge'][self.LOGIN] = za.zugang_neu(self.LOGIN, self.PASSWORT, 'unterricht')
        d['zugaenge'][self.LESEN] = za.zugang_neu(self.LESEN, self.LESEPASSWORT, 'unterricht_lesen')
        d['projekte']['hof'].update(projektleitung=d['zugaenge'][self.LOGIN]['id'],
                                    mitglieder=[d['zugaenge'][l]['id'] for l in (self.LOGIN, self.LESEN)])
        self.path.write_text(json.dumps(za.pruefe(d)))
        # Eigenes Szenario des Zugangs (Vorbereitung; geöffnet wird es im Browser)
        code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': self.LOGIN, 'schluessel': self.PASSWORT,
                                                                 'hinweise_gelesen': True})
        self.assertEqual(code, 200, antwort)
        cookie = kopf[b'set-cookie'].decode().split(';')[0]
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'plan', 'kopie_von': 'ist',
                                                              'typ': 'test', 'tags': ['synthetisch']}, cookie)
        self.assertEqual(code, 200, antwort)
        self.h.server._anmeldeversuche.clear()

    def req(self, method, pfad, daten=None, cookie=None):
        return asyncio.run(hilfe.asgi(self.h.server.app, method, pfad, daten, cookie))

    def test_neuer_belag_vom_editor_bis_zur_zuweisung(self):
        import uvicorn
        sock = socket.socket()
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
        webserver = uvicorn.Server(uvicorn.Config(self.h.server.app, log_level='error', access_log=False, lifespan='off'))
        startwert = os.environ.get('KC_TEST_STARTWERT') or str(random.randrange(10**6))
        with patch.object(self.h.sp, 'gattungen', return_value=[]):
            thread = threading.Thread(target=webserver.run, kwargs={'sockets': [sock]}, daemon=True)
            thread.start()
            try:
                for _ in range(300):
                    if webserver.started:
                        break
                    time.sleep(.01)
                self.assertTrue(webserver.started)
                r = subprocess.run([NODE, str(SKRIPT), f'http://127.0.0.1:{port}', self.LOGIN, self.PASSWORT, startwert,
                                    CHROME, self.LESEN, self.LESEPASSWORT], capture_output=True, text=True, timeout=240)
            finally:
                webserver.should_exit = True
                thread.join(timeout=5)
                sock.close()
        ausgabe = r.stdout + r.stderr
        self.assertEqual(r.returncode, 0, f'Startwert {startwert}\n' + ausgabe[-4000:])
        ergebnis = json.loads(next(z for z in r.stdout.splitlines() if z.startswith('ERGEBNIS '))[9:])
        print(f"\nE2E Belag: Bodenprofil {ergebnis['bodenprofil']} (Startwert {startwert})")
        # Gespeichert: genau die Zuweisung des neuen Belags, mit seinem Stand und dem gewählten Bodenprofil
        massnahmen = self.h.sp.szenario('hof', 'plan')['massnahmen']
        self.assertEqual(len(massnahmen), 1, massnahmen)
        bindung = massnahmen[0]['materialbindungen']['material']
        self.assertEqual(bindung['stand']['wurzel'], ergebnis['id'])
        wurzel = bindung['stand']['eintraege'][ergebnis['id']]
        self.assertEqual(wurzel['referenzen']['bodenprofil'], ergebnis['bodenprofil'])
        self.assertEqual(wurzel['zuordnungen'], {'art': 'pavement', 'pavement_type': 2, 'soil_type': 2})
        self.assertNotIn(ergebnis['unvollstaendig'], json.dumps(massnahmen))
        self.assertEqual(len(list((self.h.r / 'gemeinsam/materialien').glob('*/entwurf.json'))), 2)


if __name__ == '__main__':
    unittest.main()
