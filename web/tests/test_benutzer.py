"""Tokenzugang gegen echte ASGI-Anfragen; nur künstliche Nutzer, Profile und Jobs."""
import asyncio
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from web.tests import test_profile as hilfe
from klimacheck_web import benutzer, besuche, profile, zugang
from klimacheck_web import zugaenge as za


class NutzerAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        hilfe.ProfilAPI.setUpClass()

    @classmethod
    def tearDownClass(cls):
        hilfe.ProfilAPI.tearDownClass()

    def setUp(self):
        self.h = hilfe.ProfilAPI('test_localhost_ist_kein_admin')
        self.h.setUp()
        self.path = self.h.r / 'benutzer_profile.json'
        self.env = patch.dict(os.environ, {'KC_PUBLIC_MODE': '1', 'KC_BENUTZER': str(self.path), 'KC_ZUGANG': 'lan_alt'})
        self.env.start()
        self.h.schule()
        kontakte = patch.object(self.h.server, 'kontakte', besuche.Besuche())
        kontakte.start()
        self.addCleanup(kontakte.stop)
        self.store = benutzer.Benutzer(self.path)
        self.token = benutzer.token_neu()
        self.d = {'benutzer': {'Gruppe Ä': {'token': self.token, 'profil': 'unterricht', 'sitzungsrevision': 1,
                                          'projekt': 'hof', 'startszenario': 'ist'}}}
        self.save(self.d)
        n = self.store.lesen()['benutzer']['Gruppe Ä']
        self.h.akteur_fixture = {'id': n['zugangs_id'], 'kennung':'Gruppe Ä', 'admin':False}

    def tearDown(self):
        self.env.stop()
        self.h.tearDown()
        self.h.doCleanups()

    def req(self, method, path, data=None, cookie=None, admin=False, headers=None):
        if method == 'POST' and path in ('/api/szenario','/api/szenario/import') and isinstance(data,dict):
            data = {'typ':'test','tags':['synthetisch'],**data}
        if admin:
            cookie = profile.COOKIE + '=' + profile.admin_cookie()
        if method == 'POST' and path == '/api/anmelden' and data is not None:
            data = dict(data)
            data.setdefault('hinweise_gelesen', True)
        return asyncio.run(hilfe.asgi(self.h.server.app, method, path, data, cookie, headers))

    def save(self, d, revision=None):
        if revision is None:
            revision = profile.revision(self.store.lesen())
        code, _, antwort = self.req('POST', '/api/admin/benutzer', {'konfiguration': d, 'revision': revision}, admin=True)
        self.assertEqual(code, 200, antwort)
        return antwort

    def login(self):
        code, headers, antwort = self.req('POST', '/api/anmelden', {'schluessel': self.token})
        self.assertEqual(code, 200, antwort)
        return headers[b'set-cookie'].decode().split(';', 1)[0]

    def registrierung(self, adresse, alias):
        status, _, antwort = self.req('POST', '/api/registrieren',
                                      {'email': adresse, 'alias': alias, 'hinweise_gelesen': True})
        self.assertEqual(status, 202, antwort)
        self.assertEqual(set(antwort), {'meldung'})
        d = self.store.lesen()
        return next((k, n) for k, n in d['benutzer'].items()
                    if n.get('konto', {}).get('email') == adresse.strip().lower())

    def konto_login(self, n):
        status, h, antwort = self.req('POST', '/api/anmelden', {'schluessel': n['token']})
        self.assertEqual(status, 200, antwort)
        return h[b'set-cookie'].decode().split(';', 1)[0]

    def test_registriertes_konto_braucht_freigabe_aber_kein_startprojekt(self):
        k, n = self.registrierung('Person@Beispiel.invalid', 'Hofplanerin')
        self.assertEqual(self.req('POST', '/api/anmelden', {'schluessel': n['token']})[0], 403)
        self.assertEqual(self.registrierung('person@beispiel.invalid', 'anderer Alias')[0], k)
        self.assertEqual(self.store.lesen()['benutzer'][k]['konto']['alias'], 'Hofplanerin')
        d = self.store.lesen()
        d['benutzer'][k]['konto']['freigegeben'] = True
        self.save(d)
        cookie = self.konto_login(n)
        status, _, p = self.req('GET', '/api/profil', cookie=cookie)
        self.assertEqual(status, 200, p)
        self.assertEqual(p['alias'], 'Hofplanerin')
        self.assertIsNone(p['login'])
        self.assertIs(p['arbeitsuebersicht'], True)
        self.assertNotIn('person@beispiel.invalid', json.dumps(p))
        self.assertIsNone(p['start']['projekt'])
        self.assertEqual(self.req('GET', '/api/meine-arbeit', cookie=cookie)[2], {'raeume': []})

    def test_registrierungsfehler_in_englischer_oberflaeche(self):
        for adresse, alias, meldung, text in (
            ("ungültig", "Probe", "registration_email_invalid", "Enter a valid email address."),
            ("probe@beispiel.invalid", "<Probe>", "alias_invalid",
             "The alias must be 1 to 60 characters long. Email addresses and HTML are not allowed."),
        ):
            status, _, antwort = self.req("POST", "/api/registrieren",
                                          {"email": adresse, "alias": alias, "hinweise_gelesen": True},
                                          headers={"cookie": "kc_sprache=en"})
            self.assertEqual(status, 400, antwort)
            self.assertEqual(antwort["message"]["code"], "msg.access." + meldung)
            self.assertEqual(antwort["message"]["text"], text)

    def test_eigener_arbeitsraum_referenz_und_alias_von_anderem_konto_getrennt(self):
        a, na = self.registrierung('a@beispiel.invalid', 'Plan A')
        b, nb = self.registrierung('b@beispiel.invalid', 'Plan B')
        d = self.store.lesen()
        for k in (a, b):
            d['benutzer'][k]['profil'] = 'offen'
            d['benutzer'][k]['konto']['freigegeben'] = True
        d['referenzen'] = ['hof']
        self.save(d)
        ca, cb = self.konto_login(na), self.konto_login(nb)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof&szenario=ist', cookie=ca)[0], 200)
        self.assertEqual(self.req('POST', '/api/szenario', {'standort':'hof','name':'privat'}, cookie=ca)[0], 403)
        self.assertEqual(self.req('POST', '/api/arbeitsraum', {'standort':'fremd','titel':'Fremd'}, cookie=ca)[0], 403)
        code, _, r = self.req('POST', '/api/arbeitsraum', {'standort':'hof','titel':'Mein Hof'}, cookie=ca)
        self.assertEqual(code, 200, r)
        sid = r['id']
        self.assertEqual(self.req('POST', f'/api/plan?standort={sid}&datei=plan.tif', cookie=ca)[0], 403)
        self.assertEqual(self.req('POST', '/api/szenario', {'standort':sid,'name':'variante'}, cookie=ca)[0], 200)
        self.assertEqual(self.req('GET', f'/api/zustand?standort={sid}&szenario=variante', cookie=cb)[0], 403)
        self.assertEqual(self.req('GET', f'/api/zustand?standort={sid}&szenario=variante', admin=True)[0], 200)

        def fertiger_fall(fall, standort, szenario):
            job = self.h.sp.k.jobs / fall
            job.mkdir(parents=True)
            (job / f'{fall}_fall.json').write_text(json.dumps({
                'standort_id': standort, 'szenario_name': szenario, 'modus': 'les',
            }))
            (job / 'FERTIG').touch()

        fertiger_fall('kc_hof_ist_1', 'hof', 'ist')
        fertiger_fall('kc_hof_ist_2', sid, 'variante')
        self.store.lauf_registrieren({'id': na['zugangs_id'], 'kennung': a, 'alias': 'Plan A'}, 'kc_hof_ist_2')
        self.assertEqual(self.req('GET', '/api/lauf?fall=kc_hof_ist_1', cookie=cb)[0], 200)
        self.assertEqual(self.req('GET', '/api/lauf?fall=kc_hof_ist_2', cookie=cb)[0], 403)
        self.assertEqual(self.req('GET', '/api/lauf?fall=kc_hof_ist_2', cookie=ca)[0], 200)
        arbeit = self.req('GET', '/api/meine-arbeit', cookie=ca)[2]
        self.assertEqual(arbeit['raeume'][0]['szenarien'], ['variante'])
        self.assertEqual(arbeit['raeume'][0]['laeufe'][0]['stand'], 'fertig')   # Code, Text über ui.my_work.stand.*
        self.assertTrue(arbeit['raeume'][0]['laeufe'][0]['ergebnis'])
        self.assertFalse(arbeit['raeume'][0]['laeufe'][0]['ergebniszip'])
        ablage = self.h.sp.daten / 'projekte' / sid / 'ergebnisse' / 'kc_hof_ist_2'
        ablage.mkdir(parents=True)
        (ablage / 'ablage.json').write_text('{}')
        self.assertTrue(self.req('GET', '/api/meine-arbeit', cookie=ca)[2]['raeume'][0]['laeufe'][0]['ergebniszip'])
        self.assertEqual(self.req('GET', '/api/lieferung/ergebnisse?fall=kc_hof_ist_2', cookie=cb)[0], 403)
        self.assertEqual(self.req('GET', '/api/meine-arbeit', cookie=cb)[2], {'raeume': []})
        d = self.store.lesen()
        e = d['szenarioeigentum'][sid+'/variante']
        self.assertEqual(e['ersteller'], 'Plan A')
        self.assertEqual(e['ersteller_id'], na['zugangs_id'])
        d['referenzen'] = []
        self.save(d)
        self.assertEqual(self.req('GET', f'/api/zustand?standort={sid}&szenario=variante', cookie=ca)[0], 200)
        self.assertEqual(self.req('GET', '/api/zustand?standort=hof', cookie=ca)[0], 403)

    def zweiter_zugang(self):
        d=self.store.lesen();d['benutzer']['Gruppe Ä']['profil']='offen'
        token=benutzer.token_neu()
        d['benutzer']['Andere Gruppe']={'token':token,'profil':'offen','sitzungsrevision':1,'projekt':'hof','startszenario':'ist','projekte':['hof']}
        self.save(d)
        code,h,_=self.req('POST','/api/anmelden',{'schluessel':token})
        self.assertEqual(code,200)
        return self.login(),h[b'set-cookie'].decode().split(';',1)[0]

    def test_meine_arbeit_zeigt_gruppenzugaengen_nur_eigene_arbeiten(self):
        a, b = self.zweiter_zugang()
        self.assertIs(self.req('GET', '/api/profil', cookie=a)[2]['arbeitsuebersicht'], True)
        self.assertEqual(self.req('POST', '/api/szenario', {'standort': 'hof', 'name': 'eigene_variante'}, cookie=a)[0], 200)
        self.assertEqual(self.req('GET', '/api/meine-arbeit', cookie=a)[2]['raeume'][0]['szenarien'], ['eigene_variante'])
        self.assertEqual(self.req('GET', '/api/meine-arbeit', cookie=b)[2]['raeume'][0]['szenarien'], [])

    def test_neuigkeiten_nur_publiziert_und_nur_admin_schreibt(self):
        cookie=self.login()
        self.assertEqual(self.req('GET','/api/neuigkeiten')[0],403)
        self.assertIsNone(self.req('GET','/api/neuigkeiten',cookie=cookie)[2]['neuigkeit'])
        d=self.req('GET','/api/admin/neuigkeiten',admin=True)[2]
        body={'entwurf':d['konfiguration']['entwurf'],'revision':d['revision'],'aktion':'veroeffentlichen'}
        self.assertEqual(self.req('POST','/api/admin/neuigkeiten',body,cookie=cookie)[0],401)
        code,_,neu=self.req('POST','/api/admin/neuigkeiten',body,admin=True)
        self.assertEqual(code,200,neu)
        self.assertEqual(self.req('POST','/api/admin/neuigkeiten',body,admin=True)[0],409)
        n=self.req('GET','/api/neuigkeiten',cookie=cookie)[2]
        self.assertEqual(set(n),{'neuigkeit'})
        self.assertEqual(n['neuigkeit'],neu['konfiguration']['veroeffentlicht'])

    def test_zugang_entfernen_entfernt_erstellername_aber_keine_arbeit(self):
        a,b=self.zweiter_zugang()
        self.assertEqual(self.req('POST','/api/szenario',{'standort':'hof','name':'bleibt'},cookie=a)[0],200)
        datei=self.h.sp._sz_datei('hof','bleibt');vorher=datei.read_bytes()
        job=self.h.job('fertig');(job/'FERTIG').touch()
        uid=self.store.lesen()['szenarioeigentum']['hof/bleibt']['ersteller_id']
        self.assertEqual(self.req('DELETE','/api/zugang',cookie=a)[0],200)
        d=self.store.lesen()
        for e in (d['szenarioeigentum']['hof/bleibt'],d['laufordnung']['fertig']):
            self.assertEqual(e['ersteller'],'Ehemaliger Zugang');self.assertEqual(e['ersteller_id'],uid)
        self.assertEqual(datei.read_bytes(),vorher)
        self.assertEqual(self.req('GET','/api/zustand?standort=hof&szenario=bleibt',cookie=b)[0],403)

    def test_neue_szenarien_privates_eigentum_und_fremde_referenzen(self):
        a,b=self.zweiter_zugang()
        code,_,z=self.req('POST','/api/szenario',{'standort':'hof','name':'mein_modell'},cookie=a)
        self.assertEqual(code,200,z);self.assertTrue(z['szenario_bearbeitbar'])
        datei=self.h.sp._sz_datei('hof','mein_modell');original=datei.read_bytes()
        self.assertEqual(self.req('GET','/api/zustand?standort=hof&szenario=mein_modell',cookie=b)[0],403)
        self.assertNotIn('mein_modell',self.req('GET','/api/zustand?standort=hof',cookie=b)[2]['szenarien'])
        d=self.store.lesen();uid=d['benutzer']['Gruppe Ä']['zugangs_id']
        self.assertEqual(d['szenarioeigentum']['hof/mein_modell']['ersteller_id'],uid)
        self.assertNotIn(uid.encode(),original,'Private Erstellerkennung gehört nicht in exportierte Geometrie')
        d['benutzer']['Andere Gruppe']['szenarien']={'hof':{'sichtbar':['ist','mein_modell'],'bearbeitbar':[]}}
        self.save(d)
        code,_,z=self.req('GET','/api/zustand?standort=hof&szenario=mein_modell',cookie=b)
        self.assertEqual(code,200);self.assertFalse(z['szenario_bearbeitbar'])
        for method,url,data in [('POST','/api/szenario/beschreibung',{'standort':'hof','szenario':'mein_modell','beschreibung':'kaputt','fokus':''}),
                ('POST','/api/rueckgaengig',{'standort':'hof','szenario':'mein_modell'}),
                ('POST','/api/massnahme',{'standort':'hof','szenario':'mein_modell','massnahme':{'typ':'belag','material':'rasen','rechteck':[1000,2000,1002,2002]}}),
                ('DELETE','/api/szenario?standort=hof&szenario=mein_modell',None)]:
            self.assertEqual(self.req(method,url,data,cookie=b)[0],403,url)
        self.assertEqual(datei.read_bytes(),original)
        code,_,kopie=self.req('POST','/api/szenario',{'standort':'hof','name':'eigene_kopie','kopie_von':'mein_modell'},cookie=b)
        self.assertEqual(code,200,kopie);self.assertTrue(kopie['szenario_bearbeitbar'])
        self.assertEqual(self.req('GET','/api/zustand?standort=hof&szenario=eigene_kopie',cookie=a)[0],403)
        self.assertEqual(datei.read_bytes(),original)
        d=self.store.lesen();d['benutzer']['Andere Gruppe']['szenarien']['hof']['bearbeitbar'].append('mein_modell')
        vorher=self.path.read_bytes()
        self.assertEqual(self.req('POST','/api/admin/benutzer',{'konfiguration':d,'revision':profile.revision(self.store.lesen())},cookie=b)[0],401)
        self.assertEqual(self.path.read_bytes(),vorher)
        self.save(d)
        self.assertTrue(self.req('GET','/api/zustand?standort=hof&szenario=mein_modell',cookie=b)[2]['szenario_bearbeitbar'])
        self.assertEqual(self.req('POST','/api/szenario/beschreibung',{'standort':'hof','szenario':'mein_modell','beschreibung':'Gemeinsam bearbeitet','fokus':''},cookie=b)[0],200)
        self.assertEqual(self.store.lesen()['szenarioeigentum']['hof/mein_modell']['ersteller_id'],uid)
        d=self.store.lesen();d['benutzer']['Andere Gruppe']['szenarien']['hof']['bearbeitbar'].remove('mein_modell');self.save(d)
        self.assertEqual(self.req('POST','/api/rueckgaengig',{'standort':'hof','szenario':'mein_modell'},cookie=b)[0],403)

    def test_altbestand_teil_und_testlaeufe_sichtbar_ohne_private_neuarbeit_zu_oeffnen(self):
        a,b=self.zweiter_zugang()
        j=self.h.job('alter_test');(j/'FERTIG').touch()
        d=self.store.lesen();del d['laufordnung']['alter_test'];self.store._schreiben(d)
        self.assertIn('alter_test',[f['fall'] for f in self.req('GET','/api/faelle?standort=hof',cookie=b)[2]])
        self.assertEqual(self.req('GET','/api/lauf?fall=alter_test',cookie=b)[0],200)
        self.assertEqual(self.req('POST','/api/lauf',{'fall':'alter_test'},cookie=b)[0],403)
        self.assertEqual(self.req('POST','/api/fall/archiv',{'fall':'alter_test'},admin=True)[0],200)
        self.assertEqual(self.req('GET','/api/lauf?fall=alter_test',cookie=b)[0],200,'Archivieren entzieht keine Lesesichtbarkeit')
        ohne=self.h.job('alter_ohne_projekt');meta=ohne/'alter_ohne_projekt_fall.json';f=json.loads(meta.read_text());del f['standort_id'];meta.write_text(json.dumps(f));(ohne/'FERTIG').touch()
        code,_,liste=self.req('GET','/api/faelle',admin=True);self.assertEqual(code,200,liste)
        self.assertIn('alter_ohne_projekt',[f['fall'] for f in liste])
        self.assertNotIn('alter_ohne_projekt',[f['fall'] for f in self.req('GET','/api/faelle',cookie=b)[2]])
        teil=self.h.job('teiltest');(teil/'ABGEBROCHEN').touch();(teil/'OUTPUT').mkdir();(teil/'OUTPUT'/'teiltest_xy.000.nc').touch()
        self.assertEqual(self.req('GET','/api/lauf?fall=teiltest',cookie=b)[0],403)
        code,_,eingang=self.req('GET','/api/admin/freigaben',admin=True);self.assertEqual(code,200,eingang)
        self.assertIn('Teilausgabe',next(f for f in eingang['faelle'] if f['fall']=='teiltest')['zustand'])
        self.assertEqual(self.req('POST','/api/admin/freigaben',{'faelle':['teiltest']},admin=True)[0],200)
        self.assertEqual(self.req('GET','/api/lauf?fall=teiltest',cookie=b)[0],200)

    def test_fertige_lauefe_sammelfreigabe_und_archiv_ohne_datenverlust(self):
        a,b=self.zweiter_zugang();job=self.h.job('kostbarer_lauf',status='gebaut')
        (job/'FERTIG').write_text('fertig');(job/'kostbare_daten.bin').write_bytes(b'originale synthetische Modelldaten')
        vorher={p.name:p.read_bytes() for p in job.iterdir() if p.is_file()}
        self.assertEqual(self.req('GET','/api/lauf?fall=kostbarer_lauf',cookie=b)[0],403)
        self.assertEqual(self.req('GET','/api/admin/freigaben',cookie=b)[0],401)
        self.assertEqual(self.req('POST','/api/admin/freigaben',{'faelle':['kostbarer_lauf']},admin=True)[0],200)
        self.assertEqual(self.req('GET','/api/lauf?fall=kostbarer_lauf',cookie=b)[0],200)
        self.assertEqual(self.req('POST','/api/lauf',{'fall':'kostbarer_lauf'},cookie=b)[0],403)
        with patch.object(self.h.sp,'palmrun_pruefen') as starten:
            status,_,antwort=self.req('POST','/api/lauf',{'fall':'kostbarer_lauf'},cookie=a)
            self.assertEqual(status,403,antwort)  # vorbereiteter Altfall ohne Webprofil: Start nur durch Admin (1a)
            self.assertEqual(antwort['message']['code'],'msg.teaching_profile.legacy_case_start_restricted')
            starten.assert_not_called()
        for kw in ({'cookie':a},{'admin':True}):
            self.assertEqual(self.req('DELETE','/api/fall?fall=kostbarer_lauf',**kw)[0],403)
        self.assertEqual(self.req('POST','/api/fall/archiv',{'fall':'kostbarer_lauf'},cookie=a)[0],200)
        self.assertTrue(self.store.lesen()['laufordnung']['kostbarer_lauf']['archiviert'])
        self.assertEqual(vorher,{p.name:p.read_bytes() for p in job.iterdir() if p.is_file()})
        dvor=self.path.read_bytes()
        self.assertEqual(self.req('POST','/api/admin/freigaben',{'faelle':['kostbarer_lauf','fehlt'],'freigegeben':False},admin=True)[0],400)
        self.assertEqual(self.path.read_bytes(),dvor,'Eine ungültige Sammelauswahl darf nichts teilweise freigeben/entziehen')
        self.assertEqual(self.req('POST','/api/admin/freigaben',{'faelle':['kostbarer_lauf'],'freigegeben':False},admin=True)[0],200)
        self.assertEqual(self.req('GET','/api/lauf?fall=kostbarer_lauf',cookie=b)[0],403)

    def test_versionensicherung_pflichttags_und_wiederherstellung_als_kopie(self):
        a,b=self.zweiter_zugang()
        self.assertEqual(self.req('POST','/api/szenario',{'standort':'hof','name':'arbeit'},cookie=a)[0],200)
        path=self.h.sp._sz_datei('hof','arbeit');alt=path.read_bytes()
        self.assertEqual(self.req('POST','/api/szenario/beschreibung',{'standort':'hof','szenario':'arbeit','beschreibung':'neue Beschreibung','fokus':'Frage'},cookie=a)[0],200)
        code,_,v=self.req('GET','/api/szenario/versionen?standort=hof&szenario=arbeit',cookie=a)
        self.assertEqual(code,200);self.assertEqual(v['gesamt'],1)
        version=v['versionen'][0]['id'];sicherung=path.parent/'.verlauf'/'arbeit'/(version+'.json')
        self.assertEqual(sicherung.read_bytes(),alt)
        code,_,rest=self.req('POST','/api/szenario',{'standort':'hof','name':'wiederhergestellt','kopie_von':'arbeit','version':version},cookie=a)
        self.assertEqual(code,200,rest);self.assertNotIn('neue Beschreibung',json.dumps(rest))
        self.assertIn('neue Beschreibung',path.read_text())
        original=path.read_bytes()
        with patch('os.link',side_effect=OSError('Sicherung nicht möglich')):
            self.assertEqual(self.req('POST','/api/szenario/beschreibung',{'standort':'hof','szenario':'arbeit','beschreibung':'verloren','fokus':''},cookie=a)[0],500)
        self.assertEqual(path.read_bytes(),original)
        for payload in ({'standort':'hof','name':'ohne_metadaten'}, {'standort':'hof','name':'ohne_tags','typ':'test','tags':[]}):
            cookie=a
            code,_,_=asyncio.run(hilfe.asgi(self.h.server.app,'POST','/api/szenario',payload,cookie))
            self.assertIn(code,(400,422));self.assertFalse(self.h.sp._sz_datei('hof',payload['name']).exists())
        d=self.store.lesen();d['benutzer']['Andere Gruppe']['szenarien']={'hof':{'sichtbar':['ist','arbeit'],'bearbeitbar':[]}};self.save(d)
        self.assertEqual(self.req('GET','/api/szenario/versionen?standort=hof&szenario=arbeit',cookie=b)[0],403)
        sicherung.write_text('{}')
        self.assertEqual(self.req('POST','/api/szenario',{'standort':'hof','name':'kaputte_kopie','kopie_von':'arbeit','version':version},cookie=a)[0],400)
        self.assertFalse(self.h.sp._sz_datei('hof','kaputte_kopie').exists())

    def test_private_kopie_rollback_und_stabile_erstellerkennung(self):
        a,_=self.zweiter_zugang();vorher=self.path.read_bytes()
        with patch.object(benutzer.Benutzer,'_schreiben',side_effect=OSError('Registry nicht schreibbar')):
            self.assertEqual(self.req('POST','/api/szenario',{'standort':'hof','name':'abgebrochen'},cookie=a)[0],500)
        self.assertFalse(self.h.sp._sz_datei('hof','abgebrochen').exists());self.assertEqual(self.path.read_bytes(),vorher)
        self.assertEqual(self.req('POST','/api/szenario',{'standort':'hof','name':'dauerhaft'},cookie=a)[0],200)
        d=self.store.lesen();uid=d['benutzer']['Gruppe Ä']['zugangs_id'];self.token=benutzer.token_neu();d['benutzer']['Gruppe Ä']['token']=self.token;self.save(d)
        self.assertEqual(self.store.lesen()['benutzer']['Gruppe Ä']['zugangs_id'],uid)
        self.assertTrue(self.req('GET','/api/zustand?standort=hof&szenario=dauerhaft',cookie=self.login())[2]['szenario_bearbeitbar'])

    def test_post_anmeldung_cookie_und_identisches_profil(self):
        code, headers, _ = self.req('POST', '/api/anmelden', {'schluessel': self.token})
        self.assertEqual(code, 200)
        cookie = headers[b'set-cookie'].decode()
        for merkmal in ('HttpOnly', 'Secure', 'SameSite=lax', 'Max-Age=28800'):
            self.assertIn(merkmal, cookie)
        self.assertNotIn(self.token, cookie)
        cookie = cookie.split(';', 1)[0]
        code, _, p = self.req('GET', '/api/profil', cookie=cookie)
        self.assertEqual(code, 200)
        self.assertFalse(p['admin'])
        self.assertEqual(p['id'], 'unterricht')
        self.assertEqual(p['profil'], self.h.d['profile']['unterricht'])
        self.assertEqual(p['start'], {'projekt': 'hof', 'szenario': 'ist', 'projekte':['hof']})
        self.assertEqual(self.req('GET', '/api/admin/benutzer', cookie=cookie)[0], 401)
        self.assertEqual(self.req('GET', '/api/befehle', cookie=cookie)[0], 403)

    def test_datenschutz_oeffentlich_und_kenntnisnahme_pflicht(self):
        code, _, seite = self.req('GET', '/datenschutz')
        self.assertEqual(code, 200)
        self.assertIn(b'Christoph Reudenbach', seite)
        self.assertIn(b'90 Tagen', seite)
        login = self.req('GET', '/anmelden')[2].decode()
        self.assertIn('href="/datenschutz"', login)
        self.assertIn('<div id="hinweisblock" hidden>', login)                 # Kästchen erst auf Nachfrage
        self.assertNotRegex(login, r'<input[^>]*id="hinweise"[^>]*\bchecked\b')   # nie vorbelegt
        for wert in (None, False, 'true'):
            d = {'schluessel': self.token}
            if wert is not None:
                d['hinweise_gelesen'] = wert
            code, headers, antwort = asyncio.run(hilfe.asgi(self.h.server.app, 'POST', '/api/anmelden', d))
            self.assertIn(code, (409, 422))
            self.assertNotIn(b'set-cookie', headers)
        code, _, antwort = asyncio.run(hilfe.asgi(self.h.server.app, 'POST', '/api/anmelden', {'schluessel': 'falsch'}))
        self.assertEqual(code, 403)                                    # falsches Token: keine Nachfrage, nichts verraten
        self.assertEqual(self.req('POST', '/api/anmelden', {'schluessel': self.token, 'hinweise_gelesen':True})[0], 200)
        eintrag = next(n for n in json.loads(self.path.read_text())['benutzer'].values() if n['token'] == self.token)
        self.assertEqual(eintrag['hinweise']['fassung'], benutzer.hinweise_fassung())
        code, headers, _ = asyncio.run(hilfe.asgi(self.h.server.app, 'POST', '/api/anmelden', {'schluessel': self.token}))
        self.assertEqual(code, 200)                                    # einmal bestätigt: ohne Kästchen
        self.assertIn(b'set-cookie', headers)
        with patch.object(benutzer, 'hinweise_fassung', return_value='neue_fassung'):
            code, _, antwort = asyncio.run(hilfe.asgi(self.h.server.app, 'POST', '/api/anmelden', {'schluessel': self.token}))
            self.assertEqual(code, 409)                                # geänderte Hinweise: erneut nachfragen
            self.assertIn('geändert', antwort['detail'] if isinstance(antwort, dict) else antwort.decode())

    def test_abmelden_loescht_alle_zugangscookies_ohne_datenaenderung(self):
        vorher = self.path.read_bytes()
        self.assertEqual(self.req('POST', '/api/abmelden')[0], 200)
        antwort = self.h.server.abmelden()
        cookies = [v.decode() for k, v in antwort.raw_headers if k == b'set-cookie']
        self.assertEqual(len(cookies), 5)                     # dazu Zugangsmodell 2 und Admin-Ansicht
        for name in (benutzer.COOKIE, profile.COOKIE, zugang.COOKIE, za.COOKIE, self.h.server.ANSICHT):
            c = next(c for c in cookies if c.startswith(name+'='))
            for merkmal in ('Max-Age=0', 'Path=/', 'HttpOnly', 'Secure'):
                self.assertIn(merkmal, c)
        self.assertEqual(self.path.read_bytes(), vorher)
        self.assertEqual(self.req('POST', '/api/abmelden', headers={'Origin':'https://fremd.example'})[0], 403)

    def test_selbstloeschung_nur_eigener_zugang_projektdaten_bleiben(self):
        d = copy.deepcopy(self.d)
        d['benutzer']['Andere Gruppe'] = dict(d['benutzer']['Gruppe Ä'], token=benutzer.token_neu())
        self.save(d)
        cookie = self.login()
        self.req('GET', '/api/profil?besuch=neu', cookie=cookie)
        self.assertTrue(self.req('GET', '/api/profil', cookie=cookie)[2]['zugang_loeschbar'])
        dateien = {p:p.read_bytes() for p in self.h.r.rglob('*') if p.is_file() and p != self.path}
        alt = profile.revision(self.store.lesen())
        # Frei übergebene Zielkennung darf keine andere Gruppe auswählen.
        code, _, _ = self.req('DELETE', '/api/zugang?kennung=Andere%20Gruppe', cookie=cookie)
        self.assertEqual(code, 200)
        self.assertEqual(set(self.store.lesen()['benutzer']), {'Andere Gruppe'})
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.assertEqual(self.req('POST', '/api/anmelden', {'schluessel':self.token})[0], 403)
        self.assertEqual({p:p.read_bytes() for p in self.h.r.rglob('*') if p.is_file() and p != self.path}, dateien)
        with self.assertRaises(profile.Konflikt):
            self.store.speichern(d, alt, self.h.d)

    def test_selbstloeschung_braucht_nutzercookie_und_eigenen_ursprung(self):
        vorher = self.path.read_bytes()
        for cookie in (None, 'kc_nutzer=ungueltig'):
            self.assertEqual(self.req('DELETE', '/api/zugang', cookie=cookie)[0], 403)
        self.assertEqual(self.req('DELETE', '/api/zugang', admin=True)[0], 403)
        self.assertEqual(self.path.read_bytes(), vorher)
        cookie = self.login()
        vorher = self.path.read_bytes()            # erste Anmeldung speichert die Kenntnisnahme der Datenschutzhinweise
        self.assertEqual(self.req('DELETE', '/api/zugang', cookie=cookie, headers={'Origin':'https://fremd.example'})[0], 403)
        self.assertEqual(self.path.read_bytes(), vorher)
        with patch.dict(os.environ, {'KC_PUBLIC_MODE':'0'}):
            self.assertEqual(self.req('DELETE', '/api/zugang', cookie=cookie)[0], 403)

    def test_alle_lan_umgehungen_und_query_token_abgelehnt(self):
        for cookie, headers in ((None, None), (zugang.COOKIE+'='+zugang.merkmal('lan_alt'), None),
                                (None, {'X-KC-Zugang': 'lan_alt'})):
            self.assertEqual(self.req('GET', '/api/profil', cookie=cookie, headers=headers)[0], 403)
        self.assertEqual(self.req('GET', '/?token='+self.token)[0], 403)
        self.assertEqual(self.req('GET', '/api/anmelden?token='+self.token)[0], 405)
        self.assertEqual(self.req('POST', '/api/anmelden', {'schluessel': 'lan_alt'})[0], 403)
        for path in ('/anmelden', '/admin', '/benutzer.js', '/anmeldelink.js', '/api/admin/session'):
            self.assertEqual(self.req('GET', path)[0], 200, path)
        self.assertEqual(self.req('POST', '/api/admin/anmelden', {'passwort': 'nur_test'})[0], 200)

    def test_entfernen_tokenwechsel_erneutes_anlegen_und_jobs_unberuehrt(self):
        job = self.h.job('geschuetzt', status='laeuft')
        vorher = {p.name: p.read_bytes() for p in job.iterdir() if p.is_file()}
        cookie = self.login()
        d = self.store.lesen()
        d['benutzer']['Gruppe Ä']['token'] = benutzer.token_neu()
        a = self.save(d)
        self.assertEqual(a['konfiguration']['benutzer']['Gruppe Ä']['sitzungsrevision'], 2)
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.token = d['benutzer']['Gruppe Ä']['token']
        cookie_neu = self.login()
        self.save({'benutzer': {}})
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie_neu)[0], 403)
        d['benutzer']['Gruppe Ä']['token'] = benutzer.token_neu()
        self.save(d)
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie_neu)[0], 403)
        self.assertEqual(vorher, {p.name: p.read_bytes() for p in job.iterdir() if p.is_file()})

    def test_profilwechsel_gilt_in_api_und_antwort_ohne_neuanmeldung(self):
        cookie = self.login()
        a = self.req('GET', '/api/profil', cookie=cookie)[2]
        d = self.store.lesen(); d['benutzer']['Gruppe Ä']['profil'] = 'offen'
        self.save(d)
        code, _, b = self.req('GET', '/api/profil', cookie=cookie)
        self.assertEqual(code, 200)
        self.assertEqual(b['id'], 'offen')
        self.assertNotEqual(a['revision'], b['revision'])
        self.assertEqual(self.req('GET', '/api/befehle', cookie=cookie)[0], 200)
        self.assertFalse(b['admin'])
        self.assertEqual(self.req('GET', '/api/admin/benutzer', cookie=cookie)[0], 401)

    def test_fehlende_kaputte_datei_und_entferntes_profil_sperren(self):
        cookie = self.login()
        self.path.unlink()
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.path.write_text('{kaputt')
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.path.write_text(json.dumps(self.d))
        d = copy.deepcopy(self.h.d); d['aktiv'] = 'offen'; del d['profile']['unterricht']
        profile.Profile(self.h.pfad).speichern(d)
        self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)
        self.assertEqual(self.req('GET', '/api/admin/profile', admin=True)[0], 200)

    def test_konkurrenz_und_ungueltige_zuordnung_schreiben_nichts(self):
        alt = self.store.lesen(); rev = profile.revision(alt)
        neu = copy.deepcopy(alt); neu['benutzer']['Gruppe Ä']['profil'] = 'offen'
        self.save(neu, rev)
        code, _, _ = self.req('POST', '/api/admin/benutzer', {'konfiguration': alt, 'revision': rev}, admin=True)
        self.assertEqual(code, 409)
        vorher = self.path.read_bytes()
        neu['benutzer']['Gruppe Ä']['profil'] = 'nicht_vorhanden'
        code, _, _ = self.req('POST', '/api/admin/benutzer', {'konfiguration': neu,
            'revision': profile.revision(self.store.lesen())}, admin=True)
        self.assertEqual(code, 400)
        self.assertEqual(vorher, self.path.read_bytes())
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)

    def test_ablauf_manipulation_namespace_und_neustart(self):
        with patch.object(benutzer.time, 'time', return_value=100000):
            cookie = self.login()
        with patch.object(benutzer.time, 'time', return_value=100001):
            wert = cookie.split('=', 1)[1]
            neu = benutzer.Benutzer(self.path)
            self.assertEqual(benutzer.aufloesen(neu.lesen(), wert, self.h.d)['id'], 'unterricht')
            kaputt = cookie[:-1] + ('0' if cookie[-1] != '0' else '1')
            self.assertEqual(self.req('GET', '/api/profil', cookie=kaputt)[0], 403)
            self.assertEqual(self.req('GET', '/api/profil', cookie=benutzer.COOKIE+'='+profile.admin_cookie())[0], 403)
            self.assertEqual(self.req('GET', '/api/admin/benutzer', cookie=profile.COOKIE+'='+wert)[0], 401)
        with patch.object(benutzer.time, 'time', return_value=100000+benutzer.GUELTIG_S):
            self.assertEqual(self.req('GET', '/api/profil', cookie=cookie)[0], 403)

    def test_defekte_zugangsverwaltung_sperrt_auch_lan_szenariozugriff(self):
        self.path.write_text('keine Nutzerdatei')
        with patch.dict(os.environ, {'KC_PUBLIC_MODE': '0'}):
            self.assertEqual(self.req('GET', '/api/profil')[0], 403)
            self.assertEqual(zugang.SEITE.encode(), self.req('GET', '/anmelden')[2])
            code, headers, _ = self.req('POST', '/api/anmelden', {'schluessel': 'lan_alt'})
            self.assertEqual(code, 200)
            self.assertTrue(headers[b'set-cookie'].decode().startswith(zugang.COOKIE+'='))

    def test_token_generierung_ohne_speichern_und_admin_cookie_secure(self):
        vorher = self.path.read_bytes()
        with patch.object(benutzer.secrets, 'token_urlsafe', wraps=benutzer.secrets.token_urlsafe) as zufall:
            code, _, d = self.req('POST', '/api/admin/benutzer/token', {}, admin=True)
            self.assertEqual(code, 200)
            zufall.assert_called_once_with(16)
            self.assertEqual(len(d['token']), 22)
        self.assertEqual(vorher, self.path.read_bytes())
        code, headers, _ = self.req('POST', '/api/admin/anmelden', {'passwort': 'nur_test'})
        self.assertEqual(code, 200)
        self.assertIn(b'Secure', headers[b'set-cookie'])

    def test_standardpfad_im_konfigurationsverzeichnis_ohne_dateianlage(self):
        with patch.dict(os.environ, {'HOME': str(self.h.r)}):
            os.environ.pop('KC_BENUTZER', None)
            p = self.h.r / '.config/klimacheck/benutzer_profile.json'
            store = self.h.server.benutzer_speicher()
            self.assertEqual(store.datei, p)
            self.assertEqual(store.lesen(), {'benutzer': {}})
            self.assertFalse(p.parent.exists())
        os.environ['KC_BENUTZER'] = str(self.path)

    def test_zwei_tokens_trennen_projekte_auch_bei_offenem_profil(self):
        d = self.store.lesen()
        d['benutzer']['Gruppe Ä']['profil'] = 'offen'
        token_b = benutzer.token_neu()
        d['benutzer']['Gruppe B'] = {'token': token_b, 'profil': 'offen', 'sitzungsrevision': 1,
                                    'projekt': 'fremd', 'startszenario': 'ist'}
        self.save(d)
        a = self.login()
        self.token = token_b; b = self.login()
        async def gleichzeitig():
            return await asyncio.gather(*[hilfe.asgi(self.h.server.app, 'GET', '/api/standorte', cookie=c) for c in (a,b)])
        antworten = asyncio.run(gleichzeitig())
        self.assertEqual([[p['id'] for p in r[2]] for r in antworten], [['hof'], ['fremd']])
        for cookie, eigen, fremd in ((a,'hof','fremd'), (b,'fremd','hof')):
            self.assertEqual(self.req('GET', '/api/zustand?standort='+eigen, cookie=cookie)[0], 200)
            self.assertEqual(self.req('GET', '/api/zustand?standort='+fremd, cookie=cookie)[0], 403)
            self.assertEqual(self.req('POST', '/api/szenario', {'standort':eigen,'name':'gruppe_plan'}, cookie=cookie)[0], 200)
            self.assertEqual(self.req('POST', '/api/szenario', {'standort':fremd,'name':'unerlaubt'}, cookie=cookie)[0], 403)
            self.assertEqual(self.req('POST', '/api/projekt', {'name':'anderes','standort':eigen}, cookie=cookie)[0], 403)
        self.assertEqual(len(self.req('GET','/api/standorte',admin=True)[2]), 2)
        self.assertEqual(self.req('GET','/api/profil',admin=True)[2]['start'], None)

    def test_erbprojekt_und_startwechsel_ohne_tokenwechsel(self):
        self.h.sp.projekt_anlegen('gruppe', 'hof', 'Gruppe am Hof')
        self.h.sp.neues_szenario('gruppe', 'startplan')
        d = self.store.lesen(); d['benutzer']['Gruppe Ä'].update(projekt='gruppe', startszenario='startplan',projekte=['gruppe'])
        self.save(d)
        cookie = self.login()
        p = self.req('GET','/api/profil',cookie=cookie)[2]
        self.assertEqual(p['start'], {'projekt':'gruppe','szenario':'startplan','projekte':['gruppe']})
        self.assertEqual([p['id'] for p in self.req('GET','/api/standorte',cookie=cookie)[2]], ['gruppe'])
        d['benutzer']['Gruppe Ä']['startszenario'] = 'ist'; self.save(d)
        neu = self.req('GET','/api/profil',cookie=cookie)[2]
        self.assertNotEqual(p['revision'], neu['revision'])
        self.assertEqual(neu['start']['szenario'], 'ist')

    def test_fremde_faelle_und_batches_gesperrt(self):
        d = self.store.lesen(); d['benutzer']['Gruppe Ä']['profil'] = 'offen'; self.save(d)
        cookie = self.login(); self.h.job('fremder_fall', sid='fremd')
        for methode, url, daten in [('GET','/api/lauf?fall=fremder_fall',None),
                ('POST','/api/lauf',{'fall':'fremder_fall'}),
                ('GET','/api/ergebnis?fall=fremder_fall&groesse=utci',None),
                ('GET','/api/ergebnis?fall=alt&vergleich=fremder_fall',None)]:
            if 'fall=alt' in url:self.h.job('alt',sid='hof')
            self.assertEqual(self.req(methode,url,daten,cookie=cookie)[0],403,url)
        with patch.object(self.h.server.bt,'_lesen',return_value={'standort':'fremd'}):
            self.assertEqual(self.req('GET','/api/batch?name=andere',cookie=cookie)[0],403)

    def test_altdatei_ohne_zuordnung_bleibt_editierbar_aber_gesperrt(self):
        d = copy.deepcopy(self.d)
        del d['benutzer']['Gruppe Ä']['projekt']; del d['benutzer']['Gruppe Ä']['startszenario']
        self.path.write_text(json.dumps(d)); vorher = self.path.read_bytes()
        code, _, a = self.req('GET','/api/admin/benutzer',admin=True)
        self.assertEqual(code,200)
        self.assertIsNone(a['konfiguration']['benutzer']['Gruppe Ä']['projekt'])
        self.assertEqual(self.path.read_bytes(), vorher)
        self.assertEqual(self.req('POST','/api/anmelden',{'schluessel':self.token})[0],403)
        self.save(self.d)
        self.assertEqual(self.store.lesen()['benutzer']['Gruppe Ä']['token'],self.token)
        self.login()

    def test_mehrere_projekte_und_entzug_ohne_neuanmeldung(self):
        self.h.sp.projekt_anlegen('drittes','hof','Nicht freigegeben')
        d=self.store.lesen();d['benutzer']['Gruppe Ä'].update(profil='offen',projekte=['hof','fremd'])
        self.save(d);cookie=self.login()
        self.assertEqual({p['id'] for p in self.req('GET','/api/standorte',cookie=cookie)[2]}, {'hof','fremd'})
        self.assertEqual(self.req('GET','/api/zustand?standort=drittes',cookie=cookie)[0],403)
        self.h.job('zweiter_fall',sid='fremd')
        self.assertEqual(self.req('GET','/api/lauf?fall=zweiter_fall',cookie=cookie)[0],200)
        vorher=self.req('GET','/api/profil',cookie=cookie)[2]
        d['benutzer']['Gruppe Ä']['projekte']=['hof'];self.save(d)
        self.assertEqual(self.req('GET','/api/lauf?fall=zweiter_fall',cookie=cookie)[0],403)
        self.assertEqual(self.req('GET','/api/zustand?standort=hof',cookie=cookie)[0],200)
        self.assertNotEqual(vorher['revision'],self.req('GET','/api/profil',cookie=cookie)[2]['revision'])
        original=self.path.read_bytes();d['benutzer']['Gruppe Ä']['projekte']=['fremd']
        code,_,_=self.req('POST','/api/admin/benutzer',{'konfiguration':d,'revision':profile.revision(self.store.lesen())},admin=True)
        self.assertEqual(code,400);self.assertEqual(self.path.read_bytes(),original)

    def test_zuletzt_gesehen_nur_admin_und_getrennt_persistiert(self):
        cookie = self.login(); vorher = self.path.read_bytes()
        liste = self.req('GET','/api/admin/praesenz',admin=True)[2]['kontakte']
        self.assertIsNone(liste[0]['zuletzt_gesehen'])
        history=self.path.with_name('benutzer_history.json')
        self.assertFalse(history.exists())
        with patch.object(benutzer.time,'time',return_value=1234567890):
            self.h.server.kontakte.gesehen(history,'Gruppe Ä',['hof'],neu=True)
            zeit = self.req('GET','/api/admin/praesenz',admin=True)[2]['kontakte'][0]['zuletzt_gesehen']
        self.assertEqual(zeit,'2009-02-13T23:31:30+00:00')
        self.assertIsNone(self.req('GET','/api/admin/praesenz',admin=True)[2]['kontakte'][0]['zuletzt_gesehen'])
        self.req('GET','/api/profil',cookie=cookie)
        liste = self.req('GET','/api/admin/praesenz',admin=True)[2]['kontakte']
        self.assertNotEqual(liste[0]['zuletzt_gesehen'],zeit)
        self.assertEqual(liste[0]['projekt'],'hof')
        self.assertEqual(self.req('GET','/api/admin/praesenz',cookie=cookie)[0],401)
        self.assertEqual(self.path.read_bytes(),vorher)
        self.assertEqual(besuche.Besuche().uebersicht(history,self.store.lesen())['kontakte'][0]['zuletzt_gesehen'],liste[0]['zuletzt_gesehen'])
        self.save({'benutzer':{}})
        self.assertEqual(self.req('GET','/api/admin/praesenz',admin=True)[2]['kontakte'],[])
        self.assertTrue(self.req('GET','/api/admin/praesenz',admin=True)[2]['besuche'])

    def test_oeffnen_und_heartbeat_trennen_besuche_ohne_profilreload(self):
        cookie=self.login();original=self.path.read_bytes()
        a=self.req('GET','/api/profil?besuch=neu',cookie=cookie)[2]
        b=self.req('GET','/api/profil?besuch='+a['besuch'],cookie=cookie)[2]
        c=self.req('GET','/api/profil?besuch=neu',cookie=cookie)[2]
        self.assertEqual(a['besuch'],b['besuch']);self.assertNotEqual(a['besuch'],c['besuch'])
        self.assertEqual(a['revision'],b['revision']);self.assertEqual(a['revision'],c['revision'])
        verlauf=self.req('GET','/api/admin/praesenz',admin=True)[2]['besuche']
        self.assertEqual(len(verlauf),2)
        self.assertEqual(verlauf[0]['id'],c['besuch'])
        self.assertEqual(self.path.read_bytes(),original)
        self.h.server.kontakte=besuche.Besuche()
        self.assertEqual(len(self.req('GET','/api/admin/praesenz',admin=True)[2]['besuche']),2)


class DirektlinkBrowser(unittest.TestCase):
    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome/Chromium fehlt')
    def test_fragment_link_meldet_mit_bestehendem_cookieverfahren_an(self):
        import socket
        import threading
        import time
        import uvicorn
        from fastapi import Request
        from fastapi.responses import HTMLResponse
        from fastapi.routing import APIRoute
        NutzerAPI.setUpClass()
        h=NutzerAPI('test_post_anmeldung_cookie_und_identisches_profil');h.setUp()
        app=h.h.server.app;routen=list(app.router.routes)
        webserver=thread=sock=None
        try:
            async def ziel(request:Request):
                gut=request.cookies.get(zugang.COOKIE)==zugang.merkmal('testzugang') and not request.url.query
                return HTMLResponse('<body data-test="'+('PASS' if gut else 'KEIN COOKIE')+'">Ziel</body>')
            app.router.routes.insert(0,APIRoute('/',ziel,methods=['GET']))
            with patch.dict(os.environ,{'KC_PUBLIC_MODE':'0','KC_ZUGANG':'testzugang'}):
                sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
                webserver=uvicorn.Server(uvicorn.Config(app,log_level='error',access_log=False,lifespan='off'))
                thread=threading.Thread(target=webserver.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
                for _ in range(100):
                    if webserver.started:break
                    time.sleep(.02)
                self.assertTrue(webserver.started)
                result=subprocess.run([shutil.which('google-chrome') or shutil.which('chromium'),'--headless','--no-sandbox','--disable-gpu','--disable-background-networking','--no-first-run','--no-default-browser-check',
                    '--user-data-dir='+str(h.h.r/'chrome_link'),'--dump-dom','--virtual-time-budget=5000',f'http://127.0.0.1:{port}/anmelden#token=testzugang'],capture_output=True,text=True,timeout=25)
                self.assertEqual(result.returncode,0,result.stderr[-500:])
                self.assertIn('data-test="PASS"',result.stdout,result.stdout[-1000:])
        finally:
            if webserver:webserver.should_exit=True
            if thread:thread.join(timeout=3)
            if sock:sock.close()
            app.router.routes[:] = routen
            h.tearDown()
            h.doCleanups()
            NutzerAPI.tearDownClass()


class ProjektstartBrowser(unittest.TestCase):
    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome/Chromium fehlt')
    def test_tokenstart_ignoriert_fremden_hash_auch_ohne_sichtbares_wurzelprojekt(self):
        import socket
        import threading
        import time
        import uvicorn
        from fastapi.responses import HTMLResponse
        from fastapi.routing import APIRoute
        NutzerAPI.setUpClass()
        h = NutzerAPI('test_post_anmeldung_cookie_und_identisches_profil'); h.setUp()
        server = h.h.server; routen = list(server.app.router.routes)
        webserver = thread = sock = None
        try:
            import numpy as np
            from klimacheck_core.standort import Standort
            def modell(_):
                return Standort('hof',50,7,25832,1000,2000,1,np.zeros((329,162)),
                                np.full((329,162),4),np.full((329,162),3)), {'name':'Hof'}
            h.h.sp.lader=modell
            for f in h.h.sp.k.pakete.glob('*/paket.json'):
                kopf=json.loads(f.read_text());kopf.update(spalten=162,zeilen=329);f.write_text(json.dumps(kopf))
            h.h.sp.projekt_anlegen('gruppe','hof','Eigenes Gruppenprojekt')
            h.h.sp.neues_szenario('gruppe','startplan')
            d = h.store.lesen(); d['benutzer']['Gruppe Ä'].update(projekt='gruppe',startszenario='startplan',projekte=['gruppe','fremd'])
            h.save(d)
            test = r'''<script>(async()=>{try{
              for(let i=0;i<600&&(!Z||Z.szenario!=='startplan');i++)await new Promise(r=>setTimeout(r,10));
              const ok=(b,t)=>{if(!b)throw Error(t)};
              ok(Z&&Z.standort==='gruppe'&&Z.szenario==='startplan','Tokenstart wurde durch URL oder Standardauswahl ersetzt');
              ok($('standort').options.length===2&&$('standort').value==='gruppe'&&!$('standort').disabled,'Mehrprojektwahl oder eigenes Erbprojekt ohne Wurzel fehlt');
              ok((await fetch('/api/zustand?standort=hof')).status===403,'Nicht freigegebenes Wurzelprojekt lesbar');
              const r=await fetch('/api/szenario',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({standort:'gruppe',name:'eigener_plan',typ:'test',tags:['synthetisch']})});
              ok(r.ok,'Neue Szenarien im eigenen Projekt gesperrt');await laden('eigener_plan');
              ok(Z.szenario==='eigener_plan','Wechsel zum eigenen Szenario gesperrt');
              $('standort').value='fremd';$('standort').onchange();
              for(let i=0;i<300&&Z.standort!=='fremd';i++)await new Promise(r=>setTimeout(r,10));
              ok(Z.standort==='fremd'&&Z.szenario==='ist','Weiteres Projekt öffnet nicht mit ist');document.body.dataset.test='PASS';
            }catch(e){document.body.dataset.test='FEHLER: '+e.message}})();</script>'''
            def seite():
                return HTMLResponse((server.STATIC/'index.html').read_text().replace('</body>',test+'</body>'))
            def login():
                script = '<script>fetch("/api/anmelden",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({hinweise_gelesen:true,schluessel:'+json.dumps(h.token)+'})}).then(r=>{if(r.ok)location.href="/#standort=fremd&szenario=ist";else document.body.dataset.test="ANMELDUNG FEHLGESCHLAGEN"})</script>'
                return HTMLResponse(benutzer.SEITE+script)
            server.app.router.routes.insert(0,APIRoute('/',seite,methods=['GET']))
            server.app.router.routes.insert(0,APIRoute('/anmelden',login,methods=['GET']))
            sock=socket.socket();sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            webserver=uvicorn.Server(uvicorn.Config(server.app,log_level='error',access_log=False,lifespan='off'))
            with patch.object(h.h.sp,'gattungen',return_value=[]):
                thread=threading.Thread(target=webserver.run,kwargs={'sockets':[sock]},daemon=True);thread.start()
                for _ in range(200):
                    if webserver.started:break
                    time.sleep(.01)
                self.assertTrue(webserver.started)
                chrom=shutil.which('google-chrome') or shutil.which('chromium')
                r=subprocess.run([chrom,'--headless','--no-sandbox','--disable-gpu','--no-proxy-server',
                    '--disable-background-networking','--no-first-run','--user-data-dir='+str(h.h.r/'browser_start'),
                    '--dump-dom','--virtual-time-budget=12000',f'http://127.0.0.1:{port}/anmelden'],capture_output=True,text=True,timeout=30)
                self.assertIn('data-test="PASS"',r.stdout,r.stdout[-3500:]+r.stderr[-500:])
        finally:
            if webserver:webserver.should_exit=True
            if thread:thread.join(timeout=3)
            if sock:sock.close()
            server.app.router.routes[:]=routen
            h.tearDown()
            h.doCleanups()
            NutzerAPI.tearDownClass()


class Startmodus(unittest.TestCase):
    def test_oeffentlicher_start_laesst_keine_netzbindung_zu(self):
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            (r/'bin').mkdir()
            py = r/'bin/python'
            py.write_text('#!/bin/sh\nexit 0\n')
            py.chmod(0o700)
            for modus, host, text in (('1', '0.0.0.0', 'benötigt KC_HOST=127.0.0.1'),
                    ('versehen', '127.0.0.1', 'KC_PUBLIC_MODE muss 0 oder 1 sein'),
                    ('0', '0.0.0.0', 'ohne Zugangsschlüssel')):
                env = {**os.environ, 'KC_UMGEBUNG': str(r/'keine_umgebung'), 'KC_VENV': str(r),
                       'KC_PUBLIC_MODE': modus, 'KC_HOST': host, 'KC_ZUGANG': ''}
                p = subprocess.run(['bash', str(repo/'web/starten.sh')], env=env, capture_output=True, text=True, timeout=5)
                self.assertEqual(p.returncode, 2, p.stdout+p.stderr)
                self.assertIn(text, p.stderr)

    def test_eingelesener_modus_wird_an_webprozess_exportiert(self):
        repo = Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); (r/'bin').mkdir()
            py = r/'bin/python'
            py.write_text('#!/bin/sh\nif [ "$1" = -m ]; then printf "WEBMODUS=%s\\n" "$KC_PUBLIC_MODE"; fi\nexit 0\n')
            py.chmod(0o700)
            umgebung = r/'umgebung.sh'
            umgebung.write_text('KC_PUBLIC_MODE=1\nKC_HOST=127.0.0.1\n')
            env = {k:v for k,v in os.environ.items() if k != 'KC_PUBLIC_MODE'}
            env.update(KC_UMGEBUNG=str(umgebung), KC_VENV=str(r))
            p = subprocess.run(['bash', str(repo/'web/starten.sh')], env=env, capture_output=True, text=True, timeout=5)
            self.assertEqual(p.returncode, 0, p.stdout+p.stderr)
            self.assertIn('WEBMODUS=1', p.stdout)


class NutzerTabelle(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'), 'Node fehlt')
    def test_bestehende_profilabfrage_ohne_zusaetzlichen_timer(self):
        web = Path(__file__).resolve().parents[1]
        js = r'''
        const assert=require('node:assert/strict'),P=require('./web/klimacheck_web/static/profile.js');
        let timer=[],nachladen=0,antwort={ok:true,status:200,json:async()=>({revision:'gleich',admin:false})};
        global.document={body:{}};global.MutationObserver=class{observe(){}};
        global.setInterval=(fn,ms)=>timer.push({fn,ms});
        global.location={href:'',reload:()=>nachladen++};
        global.fetch=async(url)=>{assert.equal(url,'/api/profil');return antwort};
        P._setzen({revision:'gleich',admin:false});P.beobachten();P.beobachten();
        (async()=>{assert.equal(timer.length,1);assert.equal(timer[0].ms,20000);
         await timer[0].fn();assert.equal(nachladen,0);
         antwort={ok:true,status:200,json:async()=>({revision:'andere_zuordnung',admin:false})};
         await timer[0].fn();assert.equal(nachladen,1);
         antwort={ok:false,status:403};await timer[0].fn();assert.equal(location.href,'/anmelden');
         assert.equal(nachladen,1);
         P._setzen({revision:'gleich',admin:false,besuch:'bekannter_besuch'});
         global.fetch=async url=>{assert.equal(url,'/api/profil?besuch=bekannter_besuch');return{ok:true,status:200,json:async()=>({revision:'gleich',admin:false})}};
         await timer[0].fn();assert.equal(timer.length,1);assert.equal(nachladen,1)
        })().catch(e=>{console.error(e);process.exitCode=1});
        '''
        r = subprocess.run(['node', '-e', js], cwd=web.parent, capture_output=True, text=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)

    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome/Chromium fehlt')
    def test_formular_mit_konflikt_tokenwechsel_und_entfernen(self):
        web = Path(__file__).resolve().parents[1]
        code = (web/'klimacheck_web/static/benutzer.js').read_text()
        admin = (web/'klimacheck_web/static/admin.html').read_text()
        anfang = admin.index(' <section id="nutzerverwaltung"')
        ende = admin.index(' </div>\n <div id="admin-panel-json"', anfang)
        stub = r'''let db={benutzer:{}},rev=0,zaehler=0,konflikt=false,praesenzen=0;
        globalThis.fetch=async(url,opt={})=>{let ok=true,status=200,d;
         if(url==='/api/admin/session')d={admin:true};
         else if(url==='/api/admin/profile')d={konfiguration:{profile:{schule:{titel:'Schule'},kurs:{titel:'Kurs'}}}};
         else if(url==='/api/admin/praesenz'){praesenzen++;d={kontakte:[{kennung:'Gruppe 1',projekte:['gruppe','zweites'],zuletzt_gesehen:'2026-11-17T06:00:00+00:00'}],besuche:[{kennung:'Gruppe 1',projekte:['gruppe'],beginn:'2026-11-17T05:00:00+00:00',zuletzt_gesehen:'2026-11-17T06:00:00+00:00'},{kennung:'Gruppe 1',projekte:['gruppe'],beginn:'2026-11-16T05:00:00+00:00',zuletzt_gesehen:'2026-11-16T06:00:00+00:00'}]}}
         else if(url.endsWith('/token'))d={token:'T'.repeat(21)+(++zaehler)};
         else if(!opt.method)d={konfiguration:JSON.parse(JSON.stringify(db)),revision:String(rev),oeffentlich:true,szenariofreigaben:true,projekte:[{id:'gruppe',name:'Gruppe',szenarien:['ist','start','fremd'],eigentum:{start:{ersteller_id:'owner',ersteller:'Gruppe 1'},fremd:{ersteller_id:'andere',ersteller:'Andere Gruppe'}}},{id:'zweites',name:'Zweites Projekt',szenarien:['ist']}]};
         else{const b=JSON.parse(opt.body);if(konflikt){ok=false;status=409;d={detail:'Nutzer wurden inzwischen geändert'};konflikt=false}
          else{db=b.konfiguration;d={konfiguration:JSON.parse(JSON.stringify(db)),revision:String(++rev),oeffentlich:true}}}
         return{ok,status,json:async()=>d}};
        const warten=async f=>{for(let i=0;i<200;i++){if(f())return;await new Promise(r=>setTimeout(r,10))}throw Error('Zeitüberschreitung')};
        const klick=async id=>{document.getElementById(id).click();await warten(()=>!document.getElementById(id).disabled)};
        const pruefen=(b,t)=>{if(!b)throw Error(t)};
        async function pruefung(){await warten(()=>!document.getElementById('nutzerverwaltung').hidden);
         await klick('nutzer_neu');let tr=document.querySelector('#nutzer_liste > div');
         tr._kennung.value='Gruppe 1';tr._profil.value='kurs';const erstes=tr._token.value;
         await klick('nutzer_neu');const tr2=document.querySelectorAll('#nutzer_liste > div')[1];tr2._kennung.value='Zweite Gruppe';tr2._kennung.oninput();
         const auswahl=document.getElementById('nutzer_auswahl'),suche=document.getElementById('nutzer_suche');
         pruefen(auswahl.options.length===2,'Dropdown enthält nicht beide Zugänge');
         auswahl.value=tr.id;auswahl.onchange();pruefen(!tr.hidden&&tr2.hidden,'Auswahl blendet falsches Formular ein');
         pruefen(tr._profil.value==='kurs'&&tr._token.value===erstes,'Auswahl verliert Eingaben');
         suche.value='zWeItE';suche.oninput();pruefen(auswahl.options.length===1&&!tr2.hidden&&tr.hidden,'Suche filtert Kennungen nicht');
         suche.value='kein Treffer';suche.oninput();pruefen(auswahl.disabled&&tr.hidden&&tr2.hidden,'Leere Suche erklärt sich nicht');
         suche.value='';suche.oninput();auswahl.value=tr2.id;auswahl.onchange();
         [...tr2.querySelectorAll('button')].find(b=>b.textContent==='Entfernen').click();await warten(()=>!document.getElementById('nutzer_neu').disabled);
         pruefen(!tr.hidden&&auswahl.options.length===1,'Entfernen hinterlässt leere Auswahl');
         tr._zugangsId='owner';tr._standard={gruppe:{sichtbar:['ist','start'],bearbeitbar:['start']}};tr._profil.onchange();
         const wahl=tr.querySelector('[data-projekt="gruppe"]');wahl.checked=true;wahl.onchange();tr._start.value='start';
         const standard=tr.querySelector('[data-sz-alle="gruppe"]');standard.checked=false;standard.onchange();
         const eigen=tr.querySelector('[data-sz-bearbeitbar="start"]'),sichtbar=tr.querySelector('[data-sz-sichtbar="start"]'),fremd=tr.querySelector('[data-sz-bearbeitbar="fremd"]');
         pruefen(!eigen.disabled&&eigen.checked&&!fremd.disabled&&tr.querySelector('[data-sz-bearbeitbar="ist"]').disabled,'Admin kann Bearbeitungsrechte nicht getrennt freigeben');
         sichtbar.checked=false;sichtbar.onchange();pruefen(!eigen.checked&&!tr._start.querySelector('option[value="start"]'),'Unsichtbares Szenario bleibt bearbeitbar oder Start');
         eigen.checked=true;eigen.onchange();pruefen(sichtbar.checked,'Bearbeitbar setzt nicht sichtbar');tr._start.value='start';
         const fremdsichtbar=tr.querySelector('[data-sz-sichtbar="fremd"]');fremdsichtbar.checked=true;fremdsichtbar.onchange();
         standard.checked=true;standard.onchange();fremd.checked=true;fremd.onchange();pruefen(!standard.checked&&fremdsichtbar.checked,'Individuelle Bearbeitungsfreigabe verlässt Standard nicht');
         const zweiteWahl=tr.querySelector('[data-projekt="zweites"]');zweiteWahl.checked=true;zweiteWahl.onchange();
         await klick('nutzer_speichern');pruefen(db.benutzer['Gruppe 1'].profil==='kurs','Profil nicht gespeichert');
         pruefen(db.benutzer['Gruppe 1'].projekt==='gruppe'&&db.benutzer['Gruppe 1'].startszenario==='start','Projekt und Startszenario nicht gespeichert');
         pruefen(db.benutzer['Gruppe 1'].projekte.join('|')==='gruppe|zweites','Mehrfachauswahl nicht gespeichert');
         pruefen(db.benutzer['Gruppe 1'].szenarien.gruppe.sichtbar.join('|')==='ist|start|fremd'&&db.benutzer['Gruppe 1'].szenarien.gruppe.bearbeitbar.join('|')==='start|fremd','Sichtbarkeit und Bearbeitbarkeit nicht getrennt gespeichert');
         const kontakte=praesenzen;await klick('nutzer_praesenzladen');pruefen(praesenzen===kontakte+1,'Übersicht nicht manuell aktualisiert');
         pruefen(document.getElementById('nutzer_praesenz').textContent.includes('Gruppe 1'),'Kontaktübersicht fehlt');
         pruefen(document.getElementById('nutzer_history').children.length===2,'Mehrere gespeicherte Besuche fehlen');
         const von=document.getElementById('verlauf_von'),bis=document.getElementById('verlauf_bis'),nutzer=document.getElementById('verlauf_nutzer');
         nutzer.value='Gruppe 1';von.value='2026-11-17T00:00';von.onchange();pruefen(document.getElementById('nutzer_history').children.length===1,'Zeitfilter zeigt falsche Besuche');
         bis.value='2026-11-16T00:00';bis.onchange();pruefen(document.getElementById('verlauf_filterstatus').textContent.includes('Von muss'),'Ungültige Zeitspanne nicht erklärt');
         document.getElementById('verlauf_zuruecksetzen').click();pruefen(document.getElementById('nutzer_history').children.length===2&&nutzer.value==='','Filter nicht zurückgesetzt');
         bis.value='2026-11-16T23:59';bis.onchange();pruefen(document.getElementById('nutzer_history').children.length===1,'Bis-Filter zeigt falsche Besuche');
         document.getElementById('verlauf_zuruecksetzen').click();pruefen(praesenzen===kontakte+1,'Filter hat Server neu abgefragt');
         tr=document.querySelector('#nutzer_liste > div');tr._profil.value='schule';konflikt=true;
         await klick('nutzer_speichern');pruefen(db.benutzer['Gruppe 1'].profil==='kurs','Konflikt überschreibt Daten');
         pruefen(document.getElementById('nutzer_meldung').textContent.includes('inzwischen'),'Konflikt unsichtbar');
         const b=[...tr.querySelectorAll('button')].find(b=>b.textContent==='Token neu generieren');b.click();await warten(()=>!b.disabled);
         pruefen(db.benutzer['Gruppe 1'].token!==erstes,'Tokenwechsel nicht sofort gespeichert');
         pruefen(db.benutzer['Gruppe 1'].profil==='kurs','Tokenwechsel übernimmt ungefragte Profiländerung');
         const entfernen=[...tr.querySelectorAll('button')].find(b=>b.textContent==='Entfernen');entfernen.click();await warten(()=>!entfernen.disabled);
         pruefen(Object.keys(db.benutzer).length===0,'Entfernen nicht sofort gespeichert');
        }'''
        html = '<!doctype html><html><body>'+admin[anfang:ende]+'<pre id="test"></pre><script>'+stub+'</script><script>'+code+'</script>'
        html += '<script>pruefung().then(()=>document.getElementById("test").textContent="BESTANDEN").catch(e=>document.getElementById("test").textContent="FEHLER: "+e.message)</script></body></html>'
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'test.html'; p.write_text(html)
            chrom = shutil.which('google-chrome') or shutil.which('chromium')
            r = subprocess.run([chrom, '--headless', '--no-sandbox', '--disable-gpu', '--no-proxy-server',
                '--disable-background-networking', '--user-data-dir='+str(Path(tmp)/'browser'), '--virtual-time-budget=6000',
                '--dump-dom', p.as_uri()], capture_output=True, text=True, timeout=25)
            self.assertEqual(r.returncode, 0, r.stderr[-1000:])
            self.assertIn('<pre id="test">BESTANDEN</pre>', r.stdout, r.stdout[-4000:])
