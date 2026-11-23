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

    def test_anmeldefehler_ohne_offenlegung_des_logins(self):
        d = json.loads(self.path.read_text())
        d['zugaenge']['eigner']['aktiv'] = False
        d['zugaenge']['beob']['profil'] = 'nicht_vorhanden'
        self.path.write_text(json.dumps(za.pruefe(d)))
        for sprache, text in (('de', 'Login oder Passwort falsch'), ('en', 'Incorrect login or password')):
            for login, passwort in (('gruppe', 'falsch'), ('unbekannt', 'falsch'),
                                    ('eigner', 'eigner_passwort'), ('beob', 'beob_passwort')):
                with self.subTest(sprache=sprache, login=login):
                    code, kopf, antwort = self.req('POST', '/api/anmelden', {'login': login, 'schluessel': passwort},
                                                   cookie=f'kc_sprache={sprache}')
                    self.assertEqual(code, 403)
                    self.assertNotIn(b'set-cookie', kopf)
                    self.assertEqual(antwort, {'detail': 'Login oder Passwort falsch',
                        'message': {'code': 'msg.access.login_failed', 'params': {}, 'text': text}})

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

    def test_englische_datenschutzhinweise_und_gemeinsame_bestaetigung(self):
        q = {'login': 'gruppe', 'schluessel': 'gruppe_passwort'}
        de = self.req('GET', '/datenschutz?sprache=de', cookie="kc_sprache=en")
        en = self.req('GET', '/datenschutz', cookie="kc_sprache=en")
        self.assertEqual(de[0], 200)
        self.assertEqual(en[0], 200)
        self.assertIn(b'<html lang="de">', de[2])
        self.assertIn(b'<html lang="en">', en[2])
        self.assertIn(b'The German version is authoritative.', en[2])
        self.assertIn(b'href="/datenschutz?sprache=de"', en[2])
        self.assertEqual(self.req('POST', '/api/anmelden',
                                  {**q, 'hinweise_gelesen': True}, cookie="kc_sprache=en")[0], 200)
        self.assertEqual(self.req('POST', '/api/anmelden', q, cookie="kc_sprache=de")[0], 200)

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
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'x'},
                                     cookie=b + '; kc_sprache=en')
        self.assertEqual(code, 403)
        self.assertEqual(antwort['detail'], 'Dieser Zugang sieht alles, ändert aber nichts')
        self.assertEqual(antwort['message'], {'code': 'msg.access.observer_read_only', 'params': {},
                                              'text': 'Observers have read-only access.'})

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
        code, _, konflikt = self.req('POST', '/api/admin/zugaenge',
                                      {'aktion': 'zugang_klonen', 'revision': d['revision'],
                                       'daten': {'quelle': 'gruppe', 'login': 'gruppe3'}},
                                      admin=True, cookie='kc_sprache=en')
        self.assertEqual(code, 409)
        self.assertEqual(konflikt['message'], {'code': 'msg.access.changed_reload', 'params': {},
                                               'text': 'The accounts have changed. Reload the overview.'})
        code, _, abgewiesen = self.req('GET', '/api/admin/zugaenge', cookie='kc_sprache=en')
        self.assertEqual(code, 401)
        self.assertEqual(abgewiesen['message']['text'], 'Sign in as an administrator.')
        code, kopf, _ = self.req('POST', '/api/admin/ansicht', {'login': 'gruppe'}, admin=True)
        ansicht = kopf[b'set-cookie'].decode().split(';')[0]
        p = self.req('GET', '/api/profil', cookie=ansicht, admin=True)[2]
        self.assertEqual((p['admin'], p['ansicht_als']), (False, 'gruppe'))
        code, _, antwort = self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'y'},
                                     cookie=ansicht + '; kc_sprache=en', admin=True)
        self.assertEqual(code, 403)
        self.assertEqual(antwort['message']['code'], 'msg.access.admin_view_read_only')
        self.assertEqual(self.req('GET', '/api/admin/zugaenge', cookie=ansicht, admin=True)[0], 200)

    def test_verwaltungsfehler_in_beiden_sprachen_ohne_aenderung_der_zugangsdatei(self):
        pfad = '/api/admin/zugaenge'
        revision = self.req('GET', pfad, admin=True)[2]['revision']
        datei = self.path.read_bytes()
        faelle = (
            ('zugang_anlegen', {'login': '!', 'profil': 'unterricht'}, 'login_name_invalid',
             {'min_length': 2, 'max_length': 40}, '2 to 40 characters'),
            ('zugang_aendern', {'login': 'gruppe', 'aktiv': 'ja'}, 'msg.common.boolean_required',
             {'field': 'access.active'}, 'Active'),
            ('zugang_klonen', {'quelle': 'fehlt', 'login': 'neuer_login'}, 'admin_access_not_found',
             {'login': 'fehlt'}, 'Account fehlt was not found.'),
            ('zugang_entfernen', {'login': 'eigner'}, 'access_owns_projects',
             {'projects': ['fremd']}, 'Transfer ownership first.'),
            ('bereich_setzen', {'kennung': 'haupt', 'name': 'Haupt', 'obergruppe': 'haupt'}, 'area_parent_cycle',
             {}, 'cycle in the area hierarchy'),
            ('bereich_setzen', {'kennung': 'neu', 'name': ''}, 'area_name_length',
             {'max_length': 80}, '1 to 80 characters'),
            ('legacy_setzen', {'stamm_szenarien': []}, 'legacy_baseline_fixed', {}, 'Legacy baseline'),
            ('projekt_setzen', {'projekt': '../ungueltig'}, 'project_id_invalid', {}, 'The project ID is invalid.'),
        )
        for aktion, daten, schluessel, params, englisch in faelle:
            with self.subTest(aktion=aktion, schluessel=schluessel):
                q = {'aktion': aktion, 'revision': revision, 'daten': daten}
                de, en = (self.req('POST', pfad, q, admin=True, cookie=f'kc_sprache={lang}')
                          for lang in ('de', 'en'))
                self.assertEqual((de[0], en[0]), (400, 400), (de[2], en[2]))
                self.assertEqual(de[2]['detail'], en[2]['detail'])
                code = schluessel if schluessel.startswith('msg.') else 'msg.access.' + schluessel
                for antwort in (de[2], en[2]):
                    self.assertEqual(antwort['message']['code'], code)
                    self.assertEqual(antwort['message']['params'], params)
                self.assertNotEqual(de[2]['message']['text'], en[2]['message']['text'])
                self.assertIn(englisch, en[2]['message']['text'])
        self.assertEqual(self.path.read_bytes(), datei)

    def test_dateifehler_zeigen_die_diagnose_nur_im_protokoll(self):
        datei = self.h.r / 'benutzer_history.json'
        datei.write_text('{"version": 0, "besuche": []}')
        d = json.loads(self.path.read_text())
        d['projekte']['fremd']['bereich'] = 'unbekannter_bereich'
        with patch.object(self.h.sp, 'protokolliere') as log:
            for lang, text in (('de', 'Die Besuchsdatei ist ungültig'), ('en', 'The visit history file is invalid')):
                code, _, antwort = self.req('GET', '/api/admin/praesenz', admin=True, cookie=f'kc_sprache={lang}')
                self.assertEqual(code, 200)
                self.assertEqual(antwort['message']['code'], 'msg.access.history_file_invalid')
                self.assertEqual(antwort['message']['params'], {})
                self.assertIn(text, antwort['message']['text'])
                self.assertNotIn(str(datei), json.dumps(antwort))
            self.path.write_text(json.dumps(d))
            for lang, text in (('de', 'Die Zugangsdatei ist ungültig'), ('en', 'The account file is invalid')):
                code, _, antwort = self.req('GET', '/api/admin/zugaenge', admin=True, cookie=f'kc_sprache={lang}')
                self.assertEqual(code, 400)
                self.assertEqual(antwort['message']['code'], 'msg.access.user_file_invalid')
                self.assertEqual(antwort['message']['params'], {})
                self.assertIn(text, antwort['message']['text'])
                self.assertNotIn('unbekannter_bereich', json.dumps(antwort))
            befunde = {aufruf.kwargs.get('code'): aufruf.kwargs['nur_protokoll']['diagnostic_detail']
                       for aufruf in log.call_args_list if 'nur_protokoll' in aufruf.kwargs}
        self.assertIn('version 1', befunde['msg.access.history_file_invalid'])
        self.assertIn('unbekannter_bereich', befunde['msg.access.user_file_invalid'])
        self.assertEqual(datei.read_text(), '{"version": 0, "besuche": []}')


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
            fern = {'Cf-Connecting-Ip': '203.0.113.7'}
            code, _, antwort = self.req('GET', '/api/standorte', headers={**fern, 'Cookie': 'kc_sprache=en'})
            self.assertEqual(code, 401)
            self.assertEqual(antwort['message'], {'code': 'msg.access.lan_login_required', 'params': {},
                                                  'text': 'Sign in with the access key for this instance.'})
            self.assertEqual(self.req('GET', '/api/standorte', headers={**fern, 'X-KC-Zugang': 'geheim'})[0], 200)

    def test_lan_anmeldung_und_szenario(self):
        d = za.leer()
        d['legacy']['projekt'] = 'hof'
        datei = self.h.r / 'benutzer_profile.json'
        datei.write_text(json.dumps(za.pruefe(d)))
        fern = {'Cf-Connecting-Ip': '203.0.113.7', 'Cookie': 'kc_sprache=en'}
        with patch.dict(os.environ, {'KC_PUBLIC_MODE': '0', 'KC_ZUGANG': 'test_lan'}):
            code, kopf, antwort = self.req('POST', '/api/anmelden', {'schluessel': 'falsch'}, fern)
            self.assertEqual(code, 401)
            self.assertEqual(antwort['message']['text'], 'Incorrect access key')
            self.assertNotIn(b'set-cookie', kopf)
            code, kopf, antwort = self.req('POST', '/api/anmelden', {'schluessel': 'test_lan'}, fern)
            self.assertEqual(code, 200, antwort)
            fern['Cookie'] += '; ' + kopf[b'set-cookie'].decode().split(';')[0]
            q = {'standort': 'hof', 'name': 'lan_idee', 'typ': 'test', 'tags': ['synthetisch']}
            code, _, antwort = self.req('POST', '/api/szenario', q, {**fern, 'Origin': 'http://fremd.invalid'})
            self.assertEqual(code, 403)
            self.assertEqual(antwort['message']['code'], 'msg.access.origin_rejected')
            code, _, antwort = self.req('POST', '/api/szenario', q, fern)
            self.assertEqual(code, 200, antwort)
            code, _, antwort = self.req('GET', '/api/zustand?standort=hof&szenario=lan_idee', headers=fern)
            self.assertEqual(code, 200, antwort)
        self.assertEqual(json.loads(datei.read_text())['szenarioeigentum']['hof/lan_idee']['ersteller_id'], 'lan')

    def test_adminsperre_je_absender(self):
        a, b = {'Cf-Connecting-Ip': '203.0.113.7'}, {'Cf-Connecting-Ip': '198.51.100.9'}
        for _ in range(5):
            self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 401)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, a)[0], 429)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'falsch'}, b)[0], 401)


if __name__ == '__main__':
    unittest.main()
