"""Zugangsmodell 2 gegen echte ASGI-Anfragen (künstliche Zugänge; braucht FastAPI, läuft auf hal2)."""
import asyncio
import json
import os
import unittest
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import benutzer, profile
from klimacheck_web import zugaenge as za


class ZugangsmodellZwei(unittest.TestCase):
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
        env = patch.dict(os.environ, {'KC_PUBLIC_MODE': '1', 'KC_BENUTZER': str(self.path)})
        env.start()
        self.addCleanup(env.stop)
        self.h.schule()
        self.h.server._anmeldeversuche.clear()
        d = za.leer()
        d['legacy'].update(projekt='hof', stamm_szenarien=['ist'], stamm_laeufe=[])
        for login, beob in (('eigner', False), ('gruppe', False), ('beob', True)):
            d['zugaenge'][login] = za.zugang_neu(login, login + '_passwort', 'unterricht', beobachter=beob)
        self.ids = {k: z['id'] for k, z in d['zugaenge'].items()}
        d['projekte']['fremd'] = {'eigentuemer': self.ids['eigner'], 'bereich': 'haupt', 'freigabe': 'keine', 'kopie_von': None}
        self.path.write_text(json.dumps(za.pruefe(d)))

    def req(self, method, path, data=None, cookie=None, admin=False):
        if method == 'POST' and path == '/api/szenario' and isinstance(data, dict):
            data = {'typ': 'test', 'tags': ['synthetisch'], **data}
        if admin:
            cookie = profile.COOKIE + '=' + profile.admin_cookie() + ('; ' + cookie if cookie else '')
        return asyncio.run(hilfe.asgi(self.h.server.app, method, path, data, cookie))

    def anmelden(self, login):
        code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': login, 'schluessel': login + '_passwort',
                                                                  'hinweise_gelesen': True})
        self.assertEqual(code, 200, antwort)
        wert = kopf[b'set-cookie'].decode().split(';')[0]
        self.assertTrue(wert.startswith(za.COOKIE + '='))
        return wert

    def freigeben(self, freigabe):
        d = json.loads(self.path.read_text())
        d['projekte']['fremd']['freigabe'] = freigabe
        self.path.write_text(json.dumps(d))

    def test_anmeldeseite_und_falsches_passwort(self):
        code, _, seite = self.req('GET', '/anmelden')
        self.assertEqual(code, 200)
        seite = seite.decode() if isinstance(seite, bytes) else seite
        self.assertIn('autocomplete="username"', seite)
        self.assertIn('data-i18n="ui.login.password"', seite)
        status, _, katalog = self.req('GET', '/api/sprache/en')
        self.assertEqual(status, 200)
        self.assertEqual(katalog['texte']['ui.login.password'], 'Password')
        code, _, _ = self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'falsch', 'hinweise_gelesen': True})
        self.assertEqual(code, 403)
        self.assertEqual(self.req('GET', '/api/standorte')[0], 403)                     # ohne Sitzung

    def test_anmeldefehler_englisch_ohne_offenlegung_des_logins(self):
        antworten = []
        for login in ('gruppe', 'unbekannt'):
            code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': login, 'schluessel': 'falsch'},
                                            cookie='kc_sprache=en')
            self.assertEqual(code, 403)
            self.assertNotIn(b'set-cookie', kopf)
            antworten.append(antwort)
        self.assertEqual(antworten[0], antworten[1])
        self.assertEqual(antworten[0]['detail'], 'Login oder Passwort falsch')
        self.assertEqual(antworten[0]['message'], {'code': 'msg.access.login_failed', 'params': {},
                                                  'text': 'Incorrect login or password'})

    def test_startseite_ohne_sitzung_zeigt_anmeldung_modell_zwei(self):
        code, _, seite = self.req('GET', '/')
        seite = seite.decode() if isinstance(seite, bytes) else seite
        self.assertEqual(code, 403)
        self.assertIn('autocomplete="username"', seite)                                  # Login und Passwort
        self.assertNotIn('Zugangstoken', seite)                                          # nicht die Seite aus Modell 1
        self.assertEqual(self.req('POST', '/api/registrieren', {'email': 'a@b.de', 'alias': 'x',
                                                                'hinweise_gelesen': True})[0], 404)

    def test_datenschutzhinweise_einmal_je_fassung(self):
        q = {'login': 'gruppe', 'schluessel': 'gruppe_passwort'}
        code, kopf, antwort = self.req('POST', '/api/anmelden', q)
        self.assertEqual((code, antwort.get('hinweise_noetig')), (409, True))   # erst nach geprüftem Passwort
        self.assertEqual(antwort['message']['code'], 'msg.access.privacy_notice_required')
        self.assertNotIn(b'set-cookie', kopf)
        self.assertEqual(self.req('POST', '/api/anmelden', {'login': 'gruppe', 'schluessel': 'falsch'})[0], 403)
        self.anmelden('gruppe')                                                    # mit Kästchen: gespeichert
        h = json.loads(self.path.read_text())['zugaenge']['gruppe']['hinweise']
        self.assertEqual(h['fassung'], benutzer.hinweise_fassung())
        code, kopf, _ = self.req('POST', '/api/anmelden', q)
        self.assertEqual(code, 200)                                                # danach ohne Kästchen
        self.assertIn(b'set-cookie', kopf)
        seite = self.req('GET', '/anmelden')[2]
        self.assertIn('<div id="hinweisblock" hidden>', seite.decode() if isinstance(seite, bytes) else seite)

    def test_sichtbarkeit_folgt_freigabe(self):
        c = self.anmelden('gruppe')
        ids = lambda: {p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=c)[2]}
        self.assertEqual(ids(), {'hof': 'legacy'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=c)[0], 403)
        self.freigeben('alle')
        self.assertEqual(ids(), {'hof': 'legacy', 'fremd': 'referenz'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=c)[0], 200)
        code, _, a = self.req('POST', '/api/szenario', {'standort': 'fremd', 'name': 'meins'}, cookie=c)
        self.assertEqual(code, 403, a)                                                  # Vorlage nur lesend
        p = self.req('GET', '/api/profil', cookie=c)[2]
        self.assertEqual((p['modell'], p['zugang_loeschbar'], p['start']['projekt']), (2, False, 'hof'))

    def test_legacy_ableitung_bleibt_privat(self):
        g, e = self.anmelden('gruppe'), self.anmelden('eigner')
        code, _, a = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'idee'}, cookie=g)
        self.assertEqual(code, 200, a)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=idee', cookie=g)[0], 200)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=idee', cookie=e)[0], 403)
        d = json.loads(self.path.read_text())
        self.assertEqual(d['szenarioeigentum']['hof/idee']['ersteller_id'], self.ids['gruppe'])

    def test_beobachter_liest_nur(self):
        b = self.anmelden('beob')
        self.assertEqual({p['id'] for p in self.req('GET', '/api/standorte', cookie=b)[2]}, {'hof', 'fremd'})
        self.assertEqual(self.req('GET', '/api/zustand?standort=fremd&szenario=ist', cookie=b)[0], 200)
        self.assertEqual(self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'x'}, cookie=b)[0], 403)

    def test_projekt_aus_vorlage_kopieren(self):
        self.freigeben('alle')
        g = self.anmelden('gruppe')
        code, _, a = self.req('POST', '/api/arbeitsraum', {'standort': 'fremd', 'titel': 'Gruppe Süd'}, cookie=g)
        self.assertEqual(code, 200, a)
        self.assertTrue(a['id'].startswith('gruppe_sued_'))
        bereiche = {p['id']: p['bereich'] for p in self.req('GET', '/api/standorte', cookie=g)[2]}
        self.assertEqual(bereiche[a['id']], 'meine_arbeit')
        code, _, s = self.req('POST', '/api/szenario', {'standort': a['id'], 'name': 'v1'}, cookie=g)
        self.assertEqual(code, 200, s)
        d = json.loads(self.path.read_text())
        self.assertEqual(d['projekte'][a['id']]['kopie_von'], 'fremd')

    def test_admin_verwaltung_und_ansicht(self):
        code, _, d = self.req('GET', '/api/admin/zugaenge', admin=True)
        self.assertEqual(code, 200, d)
        self.assertTrue(all('passwort' not in z for z in d['zugaenge']))
        code, _, d2 = self.req('POST', '/api/admin/zugaenge', {'aktion': 'zugang_klonen', 'revision': d['revision'],
                                                               'daten': {'quelle': 'gruppe', 'login': 'gruppe2'}}, admin=True)
        self.assertEqual(code, 200, d2)
        self.assertTrue(d2['startpasswort'])
        code, _, _ = self.req('POST', '/api/admin/zugaenge', {'aktion': 'zugang_klonen', 'revision': d['revision'],
                                                              'daten': {'quelle': 'gruppe', 'login': 'gruppe3'}}, admin=True)
        self.assertEqual(code, 409)                                                     # veraltete Revision
        self.assertEqual(self.req('GET', '/api/admin/zugaenge')[0], 401)
        code, kopf, _ = self.req('POST', '/api/admin/ansicht', {'login': 'gruppe'}, admin=True)
        ansicht = kopf[b'set-cookie'].decode().split(';')[0]
        p = self.req('GET', '/api/profil', cookie=ansicht, admin=True)[2]
        self.assertEqual((p['admin'], p['ansicht_als']), (False, 'gruppe'))
        self.assertEqual(self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'y'}, cookie=ansicht, admin=True)[0], 403)
        self.assertEqual(self.req('GET', '/api/admin/zugaenge', cookie=ansicht, admin=True)[0], 200)


class TunnelSchutz(unittest.TestCase):
    """Anfragen über den Tunnel kommen von 127.0.0.1, gelten aber nie als lokal."""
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
        self.h.server._admin_versuche.clear()

    def req(self, method, path, data=None, headers=None):
        return asyncio.run(hilfe.asgi(self.h.server.app, method, path, data, None, headers))

    def test_lan_modus_ueber_tunnel_gesperrt(self):
        with patch.dict(os.environ, {'KC_PUBLIC_MODE': '0', 'KC_ZUGANG': 'geheim'}):
            self.assertEqual(self.req('GET', '/api/standorte')[0], 200)                       # am Rechner selbst
            self.assertEqual(self.req('GET', '/api/standorte', headers={'Cf-Connecting-Ip': '203.0.113.7'})[0], 401)
            self.assertEqual(self.req('GET', '/api/standorte', headers={'Cf-Connecting-Ip': '203.0.113.7',
                                                                       'X-KC-Zugang': 'geheim'})[0], 200)

    def test_adminsperre_je_absender(self):
        a, b = {'Cf-Connecting-Ip': '203.0.113.7'}, {'Cf-Connecting-Ip': '198.51.100.9'}
        for _ in range(5):
            self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 401)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 429)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, b)[0], 401)


if __name__ == '__main__':
    unittest.main()
