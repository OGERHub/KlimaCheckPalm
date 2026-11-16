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
from klimacheck_web import benutzer, profile, zugang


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
        self.store = benutzer.Benutzer(self.path)
        self.token = benutzer.token_neu()
        self.d = {'benutzer': {'Gruppe Ä': {'token': self.token, 'profil': 'unterricht', 'sitzungsrevision': 1}}}
        self.save(self.d)

    def tearDown(self):
        self.env.stop()
        self.h.tearDown()

    def req(self, method, path, data=None, cookie=None, admin=False, headers=None):
        if admin:
            cookie = profile.COOKIE + '=' + profile.admin_cookie()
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
        self.assertEqual(self.req('GET', '/api/admin/benutzer', cookie=cookie)[0], 401)
        self.assertEqual(self.req('GET', '/api/befehle', cookie=cookie)[0], 403)

    def test_alle_lan_umgehungen_und_query_token_abgelehnt(self):
        for cookie, headers in ((None, None), (zugang.COOKIE+'='+zugang.merkmal('lan_alt'), None),
                                (None, {'X-KC-Zugang': 'lan_alt'})):
            self.assertEqual(self.req('GET', '/api/profil', cookie=cookie, headers=headers)[0], 403)
        self.assertEqual(self.req('GET', '/?token='+self.token)[0], 403)
        self.assertEqual(self.req('GET', '/api/anmelden?token='+self.token)[0], 405)
        self.assertEqual(self.req('POST', '/api/anmelden', {'schluessel': 'lan_alt'})[0], 403)
        for path in ('/anmelden', '/admin', '/benutzer.js', '/api/admin/session'):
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

    def test_lan_modus_unveraendert_auch_bei_defekter_nutzerdatei(self):
        self.path.write_text('keine Nutzerdatei')
        with patch.dict(os.environ, {'KC_PUBLIC_MODE': '0'}):
            self.assertEqual(self.req('GET', '/api/profil')[0], 200)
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
         assert.equal(nachladen,1)})().catch(e=>{console.error(e);process.exitCode=1});
        '''
        r = subprocess.run(['node', '-e', js], cwd=web.parent, capture_output=True, text=True, timeout=5)
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr)

    @unittest.skipUnless(shutil.which('google-chrome') or shutil.which('chromium'), 'Chrome/Chromium fehlt')
    def test_formular_mit_konflikt_tokenwechsel_und_entfernen(self):
        web = Path(__file__).resolve().parents[1]
        code = (web/'klimacheck_web/static/benutzer.js').read_text()
        admin = (web/'klimacheck_web/static/admin.html').read_text()
        anfang = admin.index(' <section id="nutzerverwaltung"')
        ende = admin.index(' <section><details><summary>JSON direkt', anfang)
        stub = r'''let db={benutzer:{}},rev=0,zaehler=0,konflikt=false;
        globalThis.fetch=async(url,opt={})=>{let ok=true,status=200,d;
         if(url==='/api/admin/session')d={admin:true};
         else if(url==='/api/admin/profile')d={konfiguration:{profile:{schule:{titel:'Schule'},kurs:{titel:'Kurs'}}}};
         else if(url.endsWith('/token'))d={token:'T'.repeat(21)+(++zaehler)};
         else if(!opt.method)d={konfiguration:JSON.parse(JSON.stringify(db)),revision:String(rev),oeffentlich:true};
         else{const b=JSON.parse(opt.body);if(konflikt){ok=false;status=409;d={detail:'Nutzer wurden inzwischen geändert'};konflikt=false}
          else{db=b.konfiguration;d={konfiguration:JSON.parse(JSON.stringify(db)),revision:String(++rev),oeffentlich:true}}}
         return{ok,status,json:async()=>d}};
        const warten=async f=>{for(let i=0;i<200;i++){if(f())return;await new Promise(r=>setTimeout(r,10))}throw Error('Zeitüberschreitung')};
        const klick=async id=>{document.getElementById(id).click();await warten(()=>!document.getElementById(id).disabled)};
        const pruefen=(b,t)=>{if(!b)throw Error(t)};
        async function pruefung(){await warten(()=>!document.getElementById('nutzerverwaltung').hidden);
         await klick('nutzer_neu');let tr=document.querySelector('#nutzer_liste tr');
         tr._kennung.value='Gruppe 1';tr._profil.value='kurs';const erstes=tr._token.value;
         await klick('nutzer_speichern');pruefen(db.benutzer['Gruppe 1'].profil==='kurs','Profil nicht gespeichert');
         tr=document.querySelector('#nutzer_liste tr');tr._profil.value='schule';konflikt=true;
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
        self.assertIn('<pre id="test">BESTANDEN</pre>', r.stdout, r.stdout[-4000:])
