"""Revisionen und Szenariozuweisung ausschließlich mit künstlichen Standorten."""
import copy
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO/'web'), str(REPO/'core')]
from klimacheck_core import materialprofile as mp
from klimacheck_core.palm_treiber import pids_felder
from klimacheck_core.standort import Standort
from klimacheck_web.materialeditor import Materialeditor
from klimacheck_web.speicher import Konfig, Speicher


class Editor(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = Path(self.tmp.name)
        p = r/'pakete/hof'
        p.mkdir(parents=True)
        (p/'paket.json').write_text(json.dumps(dict(name='hof', spalten=10, zeilen=10, zeitzone='Europe/Berlin')))
        def laden(_):
            g = np.zeros((10, 10)); g[:2, :2] = 8
            b = np.where(g > 0, 0, 4).astype('uint8')
            return Standort('hof', 50, 7, 25832, 0, 0, 1, g, b, np.ones_like(b)), {'name': 'hof'}
        self.sp = Speicher(Konfig(pakete=r/'pakete', szenarien=r/'szenarien', jobs=r/'jobs',
                                  daten=r, protokoll=r/'protokoll.jsonl'), lader=laden)
        self.editor = Materialeditor(r)
        self.sp.neues_szenario('hof', 'plan')

    def speichern(self, ident='katalog:4'):
        d = self.editor.lesen(ident, sp=self.sp)
        r = copy.deepcopy(d['stand']['eintraege'][d['stand']['wurzel']])
        r['eigenschaften']['albedo'] = mp.eigenschaft(0.13, '1', 'Künstlicher Prüfwert')
        return self.editor.speichern(r, None, 'Künstliche Änderung', self.sp)

    def test_wasser_ohne_bodenprofil_speichern_zuweisen_und_neuladen(self):
        r = dict(name='Prüfwasser', editor_typ='oberflaeche', kategorie='aufbau',
                 eigenschaften={}, zuordnungen=dict(art='water', water_type=1))
        d = self.editor.speichern(r, None, 'Künstliche Wasserfläche', self.sp)
        self.assertTrue(self.editor.vorschau(d['stand'])['zuweisbar'])
        self.sp.massnahme('hof', 'plan', dict(typ='belag', rechteck=[3, 3, 6, 6]),
                          materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        neu = Speicher(self.sp.k, lader=self.sp.lader)
        s, _ = neu.angewendet('hof', 'plan')
        f = pids_felder(s, neu.katalog)['felder']
        sel = (s.boden_code > 100)[::-1]
        self.assertEqual(int(sel.sum()), 9)
        np.testing.assert_array_equal(f['water_type'][sel], 1)
        self.assertTrue(np.all(f['soil_type'][sel] < 0))
        eintrag = Materialeditor(self.tmp.name).lesen(d['id'], sp=neu)
        self.assertEqual(eintrag['stand']['eintraege'][d['id']]['zuordnungen'], dict(art='water', water_type=1))

    def test_system_und_basispaket_bleiben_unveraendert(self):
        from klimacheck_core import materialbestand as mb
        original=mb.OFFEN.read_bytes()
        alt = self.sp.angewendet('hof', 'ist')[0]
        d = self.speichern()
        m = dict(typ='belag', rechteck=[3, 3, 6, 6], material='rasen')
        self.sp.massnahme('hof', 'plan', m, materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        neu = self.sp.angewendet('hof', 'plan')[0]
        sel = (neu.boden_code > 100)[::-1]
        self.assertEqual(sel.sum(), 9)
        np.testing.assert_allclose(pids_felder(neu, self.sp.katalog)['felder']['albedo_pars'][0][sel], 0.13)
        np.testing.assert_array_equal(self.sp.angewendet('hof', 'ist')[0].boden_code, alt.boden_code)
        self.assertEqual(alt.materialien, None)
        self.assertEqual(self.sp.katalog['materialien']['4']['palm']['pavement_type'], 2)
        self.assertEqual(mb.OFFEN.read_bytes(),original)

    def test_bodenprofil_behaelt_belag_und_setzt_hydraulik(self):
        d = self.editor.lesen('palm:soil_pars:3', sp=self.sp)
        vor = self.sp.angewendet('hof', 'plan')[0]
        self.sp.massnahme('hof', 'plan', dict(typ='belag', rechteck=[3, 3, 6, 6], boden_profil=0),
                          materialauswahl={'bodenprofil': dict(id=d['id'], revision=d['revision'])})
        nach = self.sp.angewendet('hof', 'plan')[0]
        np.testing.assert_array_equal(vor.boden_code, nach.boden_code)
        self.assertEqual((nach.boden_profil_code > 0).sum(), 9)
        f = pids_felder(nach, self.sp.katalog)['felder']
        sel = (nach.boden_profil_code > 0)[::-1]
        np.testing.assert_array_equal(f['soil_type'][sel], 3)

    def test_revisionen_und_optimistischer_schutz(self):
        d = self.speichern()
        r = copy.deepcopy(d['stand']['eintraege'][d['id']])
        r['name'] = 'Neue Bezeichnung'
        neu = self.editor.speichern(r, d['revision'], 'Bezeichnung ändern', self.sp)
        self.assertNotEqual(d['revision'], neu['revision'])
        with self.assertRaisesRegex(ValueError, 'revision'):
            self.editor.lesen(d['id'], d['revision'])
        with self.assertRaisesRegex(ValueError, 'inzwischen'):
            self.editor.speichern(r, d['revision'], 'Veralteter Browser', self.sp)
        self.assertEqual(self.editor.lesen(d['id'])['revision'], neu['revision'])

    def test_fallstand_ist_von_spaeteren_revisionen_unabhaengig(self):
        d = self.speichern()
        self.sp.massnahme('hof', 'plan', dict(typ='belag', rechteck=[3, 3, 6, 6], material='rasen'),
                          materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        vorher = pids_felder(self.sp.angewendet('hof', 'plan')[0], self.sp.katalog)['felder']['albedo_pars'].copy()
        r = copy.deepcopy(d['stand']['eintraege'][d['id']])
        r['eigenschaften']['albedo']['wert'] = 0.29
        self.editor.speichern(r, d['revision'], 'Zweite künstliche Änderung', self.sp)
        np.testing.assert_array_equal(vorher, pids_felder(self.sp.angewendet('hof', 'plan')[0], self.sp.katalog)['felder']['albedo_pars'])
        self.assertIn(9, [v['zellen'] for v in self.editor.verwendungen(self.sp, d['id'], 'hof', 'plan')])

    def test_wandprofil_kommt_mit_vier_schichten_im_static_an(self):
        d = self.editor.lesen('palm:gebaeudeaufbau:wall_agfl:1', sp=self.sp)
        self.sp.massnahme('hof', 'plan', dict(typ='gebaeude_aendern', x=0.5, y=9.5, hoehe=9),
                          materialauswahl={'wand': dict(id=d['id'], revision=d['revision'])})
        s = self.sp.angewendet('hof', 'plan')[0]
        f = pids_felder(s, self.sp.katalog)['felder']
        self.assertEqual((s.wand_code > 0).sum(), 4)
        self.assertEqual(f['building_thickness'].shape[1], 4)
        np.testing.assert_allclose(f['building_thickness'][0, :, -1, 0], [l['dicke_m'] for l in d['stand']['eintraege'][d['id']]['schichten']])
        # Ohne ausdrückliche Zuweisung bleiben Rauigkeit und Fensteranteil PALM-Vorgaben.
        from klimacheck_core.palm_treiber import FILL_F, parameterfelder
        roh, _ = parameterfelder(s, s.gebaeude_hoehe > 0)
        self.assertEqual(float(roh['building_roughness_length'][0, 0, 0]), FILL_F)
        self.assertEqual(float(roh['building_fraction'][3, 0, 0]), FILL_F)

    def test_fensteroptik_beim_speichern(self):
        # B20 (creu 28.12.2026): angegebener Durchlass wird geprüft, wirksame Albedo 0,43 + 0,6 > 1
        from klimacheck_core.meldungen import Meldung
        d = self.editor.lesen('palm:gebaeudeaufbau:wall_agfl:1', sp=self.sp)
        r = copy.deepcopy(d['stand']['eintraege'][d['stand']['wurzel']])
        r.pop('paket_zusatz', None)
        for k, w in (('albedo', 0.43), ('fensteranteil', 0.2), ('transmission', 0.6)):
            r['eigenschaften'][k] = mp.eigenschaft(w, '1', 'Künstlicher Prüfwert')
        with self.assertRaises(Meldung) as m:
            self.editor.speichern(r, None, 'Fenster zu hell', self.sp)
        self.assertEqual(m.exception.code, 'msg.material_editor.window_optics_invalid')
        self.assertEqual(m.exception.params, {'albedo': 0.43, 'transmissivity': 0.6})
        r['eigenschaften']['transmission'] = mp.eigenschaft(0.57, '1', 'Künstlicher Prüfwert')
        e = self.editor.speichern(r, None, 'Summe genau 1', self.sp)
        r['eigenschaften'].pop('transmission')                       # ohne Durchlass: prüft der Fallbau
        self.editor.speichern(r, e['revision'], 'ohne Durchlass', self.sp)

    def test_unvollstaendiger_entwurf_wird_gespeichert_aber_nicht_zugewiesen(self):
        r = dict(name='Unvollständig', editor_typ='oberflaeche', kategorie='aufbau', eigenschaften={})
        d = self.editor.speichern(r, None, 'Entwurf', self.sp)
        self.assertFalse(self.editor.vorschau(d['stand'])['zuweisbar'])
        with self.assertRaises(ValueError):
            self.sp.massnahme('hof', 'plan', dict(typ='belag', rechteck=[3, 3, 6, 6]),
                              materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        self.assertEqual(self.sp.szenario('hof', 'plan')['massnahmen'], [])

    def test_geaenderte_gebaeudegruppe_wird_nicht_ueberschrieben(self):
        from klimacheck_web.materialeditor import gebaeude
        alt = gebaeude(self.sp, 'hof', 'plan', 0.5, 9.5)
        self.sp.massnahme('hof', 'plan', dict(typ='gebaeude_aendern', x=0.5, y=9.5, hoehe=9))
        with self.assertRaisesRegex(ValueError, 'inzwischen'):
            self.sp.massnahme('hof', 'plan', dict(typ='gebaeude_aendern', x=0.5, y=9.5, hoehe=10),
                              gebaeude_vorher=alt['sha256'])
        self.assertEqual(self.sp.angewendet('hof', 'plan')[0].gebaeude_hoehe[0, 0], 9)
        self.assertEqual(len(self.sp.szenario('hof', 'plan')['massnahmen']), 1)

    def test_hohe_materialcodes_gehen_nicht_im_uint8_raster_verloren(self):
        from dataclasses import replace
        lader = self.sp.lader
        def laden(p):
            s, k = lader(p)
            return replace(s, materialien={'boden': {'300': {'name': 'Reserviert', 'art': 'water', 'water_type': 1}}}), k
        self.sp.lader = laden
        self.sp._cache.clear()  # Die geänderte künstliche Ladebasis besitzt keine Dateisignatur.
        d = self.speichern()
        self.sp.massnahme('hof', 'plan', dict(typ='belag', rechteck=[3, 3, 6, 6], material='rasen'),
                          materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        s = self.sp.angewendet('hof', 'plan')[0]
        self.assertEqual(int(s.boden_code.max()), 301)
        bericht = pids_felder(s, self.sp.katalog)['bericht']['paket_materialien']
        self.assertEqual(bericht['materialrevisionen'][0]['sha256'], d['stand']['sha256'])

    def test_eigenes_fensterprofil_kommt_im_static_an(self):
        from klimacheck_core import materialbestand as mb
        d = self.editor.lesen('palm:gebaeudeaufbau:wall_agfl:1', sp=self.sp)
        r = copy.deepcopy(d['stand']['eintraege'][d['id']])
        r['paket_zusatz']['fenster_palm_vorgabe'] = False
        r['referenzen']['fensterprofil'] = 'palm:gebaeudeaufbau:wall_agfl:2'
        r['eigenschaften']['fensteranteil'] = mp.eigenschaft(0.35, '1', 'Künstlicher Fensteranteil')
        neu = self.editor.speichern(r, None, 'Fensterprofil prüfen', self.sp)
        self.sp.massnahme('hof', 'plan', dict(typ='gebaeude_aendern', x=0.5, y=9.5, hoehe=8),
                          materialauswahl={'wand': dict(id=neu['id'], revision=neu['revision'])})
        s = self.sp.angewendet('hof', 'plan')[0]
        f = pids_felder(s, self.sp.katalog)['felder']
        lagen = mb.eintraege()['palm:gebaeudeaufbau:wall_agfl:2']['schichten']
        np.testing.assert_allclose(f['building_heat_capacity'][3, :, -1, 0],
            [mb.wert(l['material_ref'], 'volumetrische_waermekapazitaet') for l in lagen])
        self.assertAlmostEqual(float(f['building_fraction'][3, -1, 0]), 0.35, places=6)

    def test_materialreferenz_bleibt_an_ausgewaehlter_revision(self):
        stoff = dict(id='entwurf', name='Prüfstoff', editor_typ='material', kategorie='material',
                     eigenschaften={k: mp.eigenschaft(v, u, 'Künstlicher Prüfstoff')
                        for k, v, u in [('waermeleitfaehigkeit', 0.8, 'W/(m K)'),
                                        ('volumetrische_waermekapazitaet', 1200000, 'J/(m3 K)')]})
        d = self.editor.speichern(stoff, None, 'Prüfstoff speichern', self.sp)
        wand = self.editor.lesen('palm:gebaeudeaufbau:wall_agfl:1', sp=self.sp)
        r = copy.deepcopy(wand['stand']['eintraege'][wand['id']])
        # Neue Arbeitsfassungen referenzieren stabile IDs, keine Bearbeitungshashes.
        r['schichten'][0]['material_ref'] = d['id']
        a = self.editor.speichern(r, None, 'Prüfwand', self.sp)
        stoff = copy.deepcopy(d['stand']['eintraege'][d['id']])
        stoff['eigenschaften']['waermeleitfaehigkeit']['wert'] = 1.6
        self.editor.speichern(stoff, d['revision'], 'Neuer Prüfstoff', self.sp)
        self.assertEqual(self.editor.vorschau(a['stand'])['definition']['schichten'][0]['lambda'], 0.8)
        # Die bereits gelesene Fassung bleibt unverändert; eine neu gelesene Bibliotheksfassung
        # löst vor dem Simulationsstart die aktuelle Nutzerdefinition auf.
        aktuell=self.editor.lesen(a['id'],sp=self.sp)
        self.assertEqual(self.editor.vorschau(aktuell['stand'])['definition']['schichten'][0]['lambda'],1.6)
        w = copy.deepcopy(a['stand']['eintraege'][a['id']]);w['name'] = 'Neue Bezeichnung'
        b = self.editor.speichern(w, a['revision'], 'Umbenennen', self.sp)
        self.assertEqual(self.editor.vorschau(b['stand'])['definition']['schichten'][0]['lambda'], 1.6)

    def test_nutzer_hat_vorrang_bei_gleicher_id_system_bleibt_lesbar(self):
        basis=self.editor.lesen('katalog:4',sp=self.sp,komponente='system')
        d=self.speichern()
        self.assertEqual(d['id'],'katalog:4')
        self.assertEqual(self.editor.lesen(d['id'],sp=self.sp)['stand'],d['stand'])
        self.assertEqual(self.editor.lesen(d['id'],sp=self.sp,komponente='system')['stand'],basis['stand'])
        for sicht in ('wirksam','system','nutzer'):
            liste=self.editor.liste(self.sp,komponente=sicht)
            self.assertEqual(sum(r['id']=='katalog:4' for r in liste),1)
        self.assertEqual(self.editor.lesen(d['id'],sp=self.sp,komponente='nutzer')['komponente'],'nutzer')

    def test_55_bearbeitungen_sind_eine_arbeitsfassung_ohne_hashhistorie(self):
        d=self.speichern()
        for i in range(54):
            r=copy.deepcopy(d['stand']['eintraege'][d['id']]);r['name']='Arbeitsfassung '+str(i)
            d=self.editor.speichern(r,d['revision'],'Bearbeiten',self.sp)
        dateien=list(self.editor.ordner.glob('*/*.json'))
        self.assertEqual(len(dateien),1);self.assertEqual(dateien[0].name,'entwurf.json')
        roh=json.loads(dateien[0].read_text())
        self.assertEqual(roh['version'],55);self.assertNotIn('stand',roh);self.assertNotIn('sha256',roh)
        self.assertEqual(list(self.editor._revisionen()),[])

    def test_ruecknahme_erhaelt_zuweisung_und_verhindert_veraltetes_speichern(self):
        basis=self.editor.lesen('katalog:4',sp=self.sp)['stand']
        d=self.speichern()
        self.sp.massnahme('hof','plan',dict(typ='belag',rechteck=[3,3,6,6],material='rasen'),
                          materialauswahl={'material':dict(id=d['id'],revision=d['revision'])})
        sz=self.sp.szenario('hof','plan')
        bindung=sz['massnahmen'][0]['materialbindungen']['material']
        self.assertTrue(bindung['arbeitsfassung']);self.assertNotIn('sha256',bindung['stand'])
        vorher=pids_felder(self.sp.angewendet('hof','plan')[0],self.sp.katalog)['felder']['albedo_pars'].copy()
        neu=self.editor.zuruecksetzen(d['id'],d['revision'],'Systembasis wiederherstellen',self.sp)
        self.assertEqual(neu['stand'],basis)
        self.assertNotIn(d['id'],[r['id'] for r in self.editor.liste(self.sp,komponente='nutzer')])
        np.testing.assert_array_equal(vorher,pids_felder(self.sp.angewendet('hof','plan')[0],self.sp.katalog)['felder']['albedo_pars'])
        with self.assertRaisesRegex(ValueError,'inzwischen'):
            self.editor.speichern(d['stand']['eintraege'][d['id']],d['revision'],'Veralteter Browser',self.sp)
        erneuert=self.editor.speichern(d['stand']['eintraege'][d['id']],neu['schreibrevision'],'Erneut anpassen',self.sp)
        self.assertEqual(erneuert['komponente'],'nutzer')

    def test_eigene_belaege_ein_eintrag_je_material_mit_aktuellem_stand(self):
        d = self.speichern()
        r = copy.deepcopy(d['stand']['eintraege']['katalog:4'])
        r['eigenschaften']['albedo'] = mp.eigenschaft(0.2, '1', 'Zweite künstliche Fassung')
        d2 = self.editor.speichern(r, d['revision'], 'Zweite Fassung', self.sp)
        kopie = dict(copy.deepcopy(r), id='entwurf', name='Künstlicher eigener Belag')
        d3 = self.editor.speichern(kopie, None, 'Eigene Kopie', self.sp)
        d4 = self.editor.speichern(dict(name='Unvollständig', editor_typ='oberflaeche', kategorie='aufbau',
                                        eigenschaften={}), None, 'Nicht zuweisbar', self.sp)
        liste = self.editor.nutzerbelaege(self.sp, 'hof', 'plan')
        self.assertEqual(sorted((e['id'], e['revision']) for e in liste if e['zuweisbar']),
                         sorted([('katalog:4', d2['revision']), (d3['id'], d3['revision'])]))
        # Nicht zuweisbar: steht mit Befund in der Liste, nicht still ausgeblendet (DECISIONS 13.12.)
        unvollstaendig = next(e for e in liste if e['id'] == d4['id'])
        self.assertEqual((unvollstaendig['zuweisbar'], unvollstaendig['befunde'], unvollstaendig['definition']),
                         (False, ['missing:art'], None))
        self.assertEqual(liste[-1]['id'], d4['id'])                     # zuweisbare zuerst
        eintrag = next(e for e in liste if e['id'] == 'katalog:4')
        self.assertEqual(eintrag['definition']['albedo'], 0.2)
        self.assertEqual(eintrag['art'], 'pavement')
        self.editor.zuruecksetzen('katalog:4', d2['revision'], 'Rücknahme', self.sp)
        self.assertEqual([e['id'] for e in self.editor.nutzerbelaege(self.sp, 'hof', 'plan')], [d3['id'], d4['id']])

    def test_gleiche_namen_unterschiedliche_ids_und_kopie(self):
        d=self.speichern();r=copy.deepcopy(d['stand']['eintraege'][d['id']]);r['id']='entwurf'
        kopie=self.editor.speichern(r,None,'Unabhängige Kopie',self.sp)
        self.assertNotEqual(d['id'],kopie['id']);self.assertTrue(kopie['id'].startswith('eigen:'))
        self.assertEqual(d['stand']['eintraege'][d['id']]['name'],kopie['stand']['eintraege'][kopie['id']]['name'])

    def test_alte_hashrevision_bleibt_lesbar_und_als_referenz_verwendbar(self):
        d=self.editor.lesen('palm:gebaeudeaufbau:wall_agfl:1',sp=self.sp)
        stand=d['stand'];ident=d['id'];revision=stand['sha256']
        alt=dict(id=ident,revision=revision,stand=stand,nummer=1,zeit='2026-12-10',begruendung='Altbestand')
        ordner=self.editor.ordner/mp.sha256(ident);ordner.mkdir(parents=True)
        datei=ordner/(revision+'.json');datei.write_text(json.dumps(alt));vorher=datei.read_bytes()
        r=copy.deepcopy(stand['eintraege'][ident]);r['name']='Aktuelle Nutzerfassung'
        self.editor.speichern(r,revision,'Weiterbearbeiten',self.sp)
        self.assertEqual(self.editor.lesen(ident,revision),alt);self.assertEqual(datei.read_bytes(),vorher)
        self.assertIn(ident+'@'+revision,self.editor.bestand(self.sp))


# Vorhandenes ASGI-Testgerüst wiederverwenden, ausschließlich neue Endpunkte prüfen.
import test_profile as profiltests


class EditorAPI(unittest.TestCase):
    setUpClass = profiltests.ProfilAPI.__dict__['setUpClass']
    tearDownClass = profiltests.ProfilAPI.__dict__['tearDownClass']
    def setUp(self):
        profiltests.ProfilAPI.setUp(self)
        # Nur Testbetrieb: dokumentierte Zusatzprüfung bei gesperrtem Threadstart.
        if os.environ.get('KC_TEST_OHNE_THREADS') == '1':
            import anyio.to_thread
            from unittest.mock import patch
            async def direkt(fn, *args, **kwargs):
                return fn(*args)
            ersatz = patch.object(anyio.to_thread, 'run_sync', direkt)
            ersatz.start()
            self.addCleanup(ersatz.stop)
    tearDown = profiltests.ProfilAPI.tearDown
    api = profiltests.ProfilAPI.api
    zugang_cookie = profiltests.ProfilAPI.zugang_cookie
    zugang_akteur = profiltests.ProfilAPI.zugang_akteur
    TESTZUGANG = profiltests.ProfilAPI.TESTZUGANG
    testvorlage = profiltests.ProfilAPI.testvorlage

    def test_nutzerrecht_zuweisbar_bearbeiten_ohne_admin_und_entziehbar(self):
        from klimacheck_web import profile
        code,_,antwort=self.api('POST','/api/szenario',dict(standort='hof',name='plan',kopie_von='ist'))
        self.assertEqual(code,200,antwort)
        p=self.d['profile']['unterricht']
        self.testvorlage = 'unterricht'
        p['rechte']=[r for r in p['rechte'] if r!='materialien_bearbeiten']
        profile.Profile(self.pfad).speichern(self.d)
        url='/api/materialien?standort=hof&szenario=plan'
        self.assertFalse(self.api('GET',url)[2]['schreiben'])
        # Gesperrte Schreibknöpfe nennen ihren Grund (DECISIONS 13.12.): die Antwort trägt ihn
        self.assertEqual(self.api('GET',url)[2]['schreibgrund'],'recht')
        _,_,vorlage=self.api('GET','/api/materialien/eintrag?id=katalog:4&standort=hof&szenario=plan')
        r=copy.deepcopy(vorlage['stand']['eintraege']['katalog:4'])
        r['eigenschaften']['albedo']=mp.eigenschaft(.13,'1','Nutzer-Prüfwert')
        q=dict(eintrag=r,standort='hof',szenario='plan',begruendung='Eigene Nutzerfassung')
        self.assertEqual(self.api('POST','/api/materialien',q)[0],403)
        p['rechte'].append('materialien_bearbeiten');profile.Profile(self.pfad).speichern(self.d)
        self.assertTrue(self.api('GET',url)[2]['schreiben'])
        self.assertIsNone(self.api('GET',url)[2]['schreibgrund'])
        # Der Testzugang leitet hof: Projektleitung ist Chef, auch im Ist (Nachtrag creu 26.12.2026)
        self.assertIsNone(self.api('GET','/api/materialien?standort=hof&szenario=ist')[2]['schreibgrund'])
        self.assertEqual(self.api('POST','/api/materialien/vorschau',q)[0],200)
        code,_,d=self.api('POST','/api/materialien',q)
        self.assertEqual(code,200,d);self.assertEqual(d['id'],'katalog:4')
        zuweisung=dict(standort='hof',szenario='plan',
            massnahme=dict(typ='belag',rechteck=[1010,2000,1012,2002],material='rasen'),
            materialauswahl={'material':dict(id=d['id'],revision=d['revision'])})
        code,_,antwort=self.api('POST','/api/massnahme',zuweisung)
        self.assertEqual(code,200,antwort)
        self.assertEqual(self.api('POST','/api/admin/materialien',q)[0],401)
        _,_,basis=self.api('GET','/api/materialien/eintrag?id=katalog:4&komponente=system&standort=hof&szenario=plan')
        self.assertNotEqual(basis['vorschau']['definition']['albedo'],.13)
        p['rechte'].remove('materialien_bearbeiten');profile.Profile(self.pfad).speichern(self.d)
        self.assertFalse(self.api('GET',url)[2]['schreiben'])
        q['elternrevision']=d['revision']
        self.assertEqual(self.api('POST','/api/materialien',q)[0],403)
        self.assertEqual(self.api('POST','/api/massnahme',zuweisung)[0],403)
        self.assertFalse(self.api('GET','/api/materialien?standort=hof&szenario=ist')[2]['schreiben'])

    def test_eigene_oberflaeche_im_belagwerkzeug_trotz_materialauswahl(self):
        from klimacheck_web import profile
        self.assertEqual(self.api('POST', '/api/szenario', dict(standort='hof', name='plan', kopie_von='ist'))[0], 200)
        p = self.d['profile']['unterricht']
        self.testvorlage = 'unterricht'
        p['rechte'] = sorted(set(p['rechte']) | {'materialien_bearbeiten'})
        self.assertIsNotNone(p['unterricht']['materialien'])            # Katalog eingeschränkt
        profile.Profile(self.pfad).speichern(self.d)
        _, _, vorlage = self.api('GET', '/api/materialien/eintrag?id=katalog:4&standort=hof&szenario=plan')
        r = copy.deepcopy(vorlage['stand']['eintraege']['katalog:4'])
        r['eigenschaften']['albedo'] = mp.eigenschaft(.13, '1', 'Künstlicher Prüfwert')
        code, _, d = self.api('POST', '/api/materialien',
                              dict(eintrag=r, standort='hof', szenario='plan', begruendung='Eigene Fassung'))
        self.assertEqual(code, 200, d)
        url = '/api/materialien/belaege?standort=hof&szenario=plan'
        code, _, antwort = self.api('GET', url)
        self.assertEqual(code, 200, antwort)
        liste = antwort['eintraege']
        self.assertEqual([(e['id'], e['revision'], e['zuweisbar']) for e in liste], [(d['id'], d['revision'], True)])
        self.assertEqual(liste[0]['definition']['albedo'], .13)
        self.assertEqual(self.api('GET', '/api/materialien/belaege?standort=hof&szenario=ist')[2],
                         dict(eintraege=[], voraussetzung='ist'))
        flaeche = [1010, 2000, 1012, 2002]
        zuweisung = dict(standort='hof', szenario='plan', massnahme=dict(typ='belag', rechteck=flaeche),
                         materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        code, _, antwort = self.api('POST', '/api/massnahme', zuweisung)
        self.assertEqual(code, 200, antwort)
        katalog = dict(standort='hof', szenario='plan', massnahme=dict(typ='belag', rechteck=flaeche, material='tartan'))
        self.assertEqual(self.api('POST', '/api/massnahme', katalog)[0], 403)   # Auswahl schränkt Katalog weiter ein
        p['rechte'].remove('materialien_bearbeiten')
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api('GET', url)[2], dict(eintraege=[], voraussetzung='recht_materialien'))
        self.assertEqual(self.api('POST', '/api/massnahme', zuweisung)[0], 403)

    # ---- Abnahme Nutzerweg (13.12.): Neuanlage im Editor wie die Oberfläche, erst dann Belagliste und Zuweisung ----
    def nutzerweg_vorbereiten(self, rechte_weg=(), werkzeuge=None):
        from klimacheck_web import profile
        self.assertEqual(self.api('POST', '/api/szenario', dict(standort='hof', name='plan', kopie_von='ist'))[0], 200)
        p = self.d['profile']['unterricht']
        self.testvorlage = 'unterricht'
        p['rechte'] = sorted((set(p['rechte']) | {'materialien_bearbeiten'}) - set(rechte_weg))
        if werkzeuge is not None:
            p['unterricht']['werkzeuge'] = werkzeuge
        self.assertIsNotNone(p['unterricht']['materialien'])            # eingeschränkte Materialauswahl wie im Betrieb
        profile.Profile(self.pfad).speichern(self.d)
        code, _, info = self.api('GET', '/api/materialien?standort=hof&szenario=plan')
        self.assertEqual(code, 200, info)
        return info

    @staticmethod
    def wie_oberflaeche(name, info, art='pavement', **zuordnungen):
        """Entwurf wie der Knopf „Neu“ und sammeln() in materialeditor.js; soil_type wie dort vorbelegt."""
        z = dict(art=art, **zuordnungen)
        if art in ('pavement', 'vegetation') and 'soil_type' not in z:
            z['soil_type'] = info['unterbau_belag']['soil_type']
        bodenprofil = z.pop('bodenprofil', None)
        r = dict(id='entwurf', name=name, editor_typ='oberflaeche', kategorie='aufbau', quellparameter={}, belege=[],
                 schichten=[], zuordnungen={k: v for k, v in z.items() if v is not None},
                 eigenschaften={'albedo': dict(wert=.5, einheit='1', status='eigene_Angabe',
                                               literaturpruefung='in_diesem_Arbeitsschritt_nicht_unabhaengig_geprueft',
                                               belege=[dict(quelle='Künstlicher Prüfwert', zeile=1)])})
        if bodenprofil:
            r['referenzen'] = {'bodenprofil': bodenprofil}
        return r

    def anlegen(self, eintrag):
        q = dict(eintrag=eintrag, standort='hof', szenario='plan', begruendung='Nutzerweg im Test')
        code, _, vorschau = self.api('POST', '/api/materialien/vorschau', q)
        self.assertEqual(code, 200, vorschau)
        code, _, d = self.api('POST', '/api/materialien', q)
        self.assertEqual(code, 200, d)
        self.assertEqual(d['vorschau']['zuweisbar'], vorschau['vorschau']['zuweisbar'])
        return d

    def belagliste(self, szenario='plan'):
        code, _, antwort = self.api('GET', f'/api/materialien/belaege?standort=hof&szenario={szenario}')
        self.assertEqual(code, 200, antwort)
        return antwort

    def test_nutzerweg_neuer_belag_mit_jedem_angebotenen_bodenprofil(self):
        info = self.nutzerweg_vorbereiten()
        self.assertEqual(info['unterbau_belag']['soil_type'], 2)        # Katalogannahme, im Editor vorbelegt
        profile_ = [e for e in info['eintraege'] if e['typ'] == 'bodenprofil']
        verwendbar = [e for e in profile_ if e['als_bodenprofil'] is None]
        # Einzelne Bodenstoffe mit vollständiger Hydraulik sind als gleichförmiges Profil verwendbar, auch Gründachsubstrate.
        self.assertIn('palm:gruensubstrat:2', [e['id'] for e in verwendbar])
        self.assertIn('palm:soil_pars:1', [e['id'] for e in verwendbar])
        for e in verwendbar:
            r = self.wie_oberflaeche('Pflaster auf '+e['name'], info, pavement_type=2, bodenprofil=e['id'])
            code, _, v = self.api('POST', '/api/materialien/vorschau', dict(eintrag=r, standort='hof', szenario='plan'))
            self.assertEqual(code, 200, v)
            self.assertEqual((e['id'], v['vorschau']['befunde']), (e['id'], []))
            self.assertEqual(len(v['vorschau']['definition']['schichten']), 8)
        # Nicht verwendbare werden angeboten, aber mit Grund (nichts still ausgeblendet).
        rest = [e for e in profile_ if e['als_bodenprofil'] is not None]
        self.assertTrue(rest)
        # Stoffe ohne Hydraulik; PALM-Gründachsubstrat 7 hat vg_alpha = 0 (urban_surface_mod.f90) und bleibt unbrauchbar.
        self.assertEqual({e['als_bodenprofil'] for e in rest}, {'missing:hydraulics', 'positive:alpha_vangenuchten'})
        self.assertEqual([e['id'] for e in rest if e['als_bodenprofil'] == 'positive:alpha_vangenuchten'],
                         ['palm:gruensubstrat:7'])
        rest = [e for e in rest if e['als_bodenprofil'] == 'missing:hydraulics']
        r = self.wie_oberflaeche('Pflaster auf Stoff', info, pavement_type=2, bodenprofil=rest[0]['id'])
        v = self.api('POST', '/api/materialien/vorschau', dict(eintrag=r, standort='hof', szenario='plan'))[2]['vorschau']
        self.assertEqual((v['zuweisbar'], v['befunde']), (False, ['missing:hydraulics']))
        # Der Fall der Browserabnahme: Pflaster, Typ 2, Gründachsubstrat 2, soil_type vorbelegt.
        d = self.anlegen(self.wie_oberflaeche('TEST Pflaster', info, pavement_type=2, bodenprofil='palm:gruensubstrat:2'))
        self.assertTrue(d['vorschau']['zuweisbar'], d['vorschau'])
        liste = self.belagliste()
        self.assertIsNone(liste['voraussetzung'])
        eintrag = next(e for e in liste['eintraege'] if e['id'] == d['id'])
        self.assertEqual((eintrag['zuweisbar'], eintrag['befunde'], eintrag['revision']), (True, [], d['revision']))
        zuweisung = dict(standort='hof', szenario='plan', massnahme=dict(typ='belag', rechteck=[1010, 2000, 1012, 2002]),
                         materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        code, _, z = self.api('POST', '/api/massnahme', zuweisung)
        self.assertEqual(code, 200, z)
        self.assertEqual(z['massnahmen'][-1]['materialbindungen']['material']['stand']['wurzel'], d['id'])

    def test_nutzerweg_unvollstaendiger_belag_mit_grund(self):
        info = self.nutzerweg_vorbereiten()
        d = self.anlegen(self.wie_oberflaeche('TEST ohne Typ', info, bodenprofil='palm:soil_pars:1'))
        self.assertEqual((d['vorschau']['zuweisbar'], d['vorschau']['befunde']), (False, ['missing:pavement_type']))
        ohne_boden = self.anlegen(self.wie_oberflaeche('TEST ohne Boden', info, pavement_type=2, soil_type=None))
        self.assertEqual(ohne_boden['vorschau']['befunde'], ['missing:soil_type'])
        liste = {e['id']: e for e in self.belagliste()['eintraege']}
        self.assertEqual((liste[d['id']]['zuweisbar'], liste[d['id']]['befunde']), (False, ['missing:pavement_type']))
        self.assertEqual(liste[d['id']]['name'], 'TEST ohne Typ')
        self.assertEqual(liste[ohne_boden['id']]['befunde'], ['missing:soil_type'])
        zuweisung = dict(standort='hof', szenario='plan', massnahme=dict(typ='belag', rechteck=[1010, 2000, 1012, 2002]),
                         materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        code, _, antwort = self.api('POST', '/api/massnahme', zuweisung)
        self.assertEqual(code, 400, antwort)
        self.assertIn('missing:pavement_type', json.dumps(antwort))

    def test_belagliste_nennt_fehlende_voraussetzung(self):
        from klimacheck_web import profile
        self.nutzerweg_vorbereiten()
        self.assertEqual(self.belagliste('ist'), dict(eintraege=[], voraussetzung='ist'))
        p = self.d['profile']['unterricht']
        for weg, grund in (('materialien_bearbeiten', 'recht_materialien'), ('szenarien_bearbeiten', 'recht_szenarien')):
            alt = list(p['rechte'])
            p['rechte'].remove(weg)
            profile.Profile(self.pfad).speichern(self.d)
            self.assertEqual(self.belagliste(), dict(eintraege=[], voraussetzung=grund), weg)
            p['rechte'] = alt
        werkzeuge = p['unterricht']['werkzeuge']
        p['unterricht']['werkzeuge'] = [w for w in werkzeuge if w not in ('belag', 'abriss')]
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.belagliste(), dict(eintraege=[], voraussetzung='werkzeug'))

    def test_bibliothek_lesbar_speichern_nur_admin(self):
        self.testvorlage = 'offen'
        from klimacheck_web import profile
        profile.Profile(self.pfad).speichern(self.d)
        code, _, d = self.api('GET', '/api/materialien?standort=hof&szenario=ist')
        self.assertEqual(code, 200)
        self.assertTrue(d['schreiben'])                   # Projektleitung im Ist (Nachtrag creu 26.12.2026)
        self.assertIn('katalog:4', [r['id'] for r in d['eintraege']])
        code, _, d = self.api('GET', '/api/materialien/eintrag?id=katalog:4&standort=hof', admin=True)
        self.assertEqual(code, 200)
        r = d['stand']['eintraege'][d['stand']['wurzel']]
        q = dict(eintrag=r, standort='hof', begruendung='API-Prüfung')
        self.assertEqual(self.api('POST', '/api/admin/materialien', q)[0], 401)
        code, _, d = self.api('POST', '/api/admin/materialien', q, admin=True)
        self.assertEqual(code, 200)
        self.assertEqual(d['id'],'katalog:4');self.assertTrue(d['arbeitsfassung'])
        self.assertEqual(len(list((self.r/'gemeinsam/materialien').glob('*/*.json'))), 1)

    def test_komponenten_und_ruecknahme_mit_schreibschutz(self):
        base='/api/materialien/eintrag?id=katalog:4'
        _,_,basis=self.api('GET',base+'&komponente=system',admin=True)
        r=copy.deepcopy(basis['stand']['eintraege']['katalog:4'])
        r['eigenschaften']['albedo']=mp.eigenschaft(.13,'1','API-Prüfwert')
        _,_,d=self.api('POST','/api/admin/materialien',dict(eintrag=r,begruendung='API-Anpassung'),admin=True)
        _,_,sys=self.api('GET',base+'&komponente=system',admin=True)
        _,_,nutzer=self.api('GET',base+'&komponente=nutzer',admin=True)
        self.assertEqual(sys['stand'],basis['stand']);self.assertEqual(nutzer['id'],sys['id'])
        self.assertEqual(nutzer['system_name'],sys['stand']['eintraege']['katalog:4']['name'])
        self.assertEqual(nutzer['vorschau']['definition']['albedo'],.13)
        self.assertNotEqual(nutzer['system_vorschau']['definition']['albedo'],.13)
        q=dict(eintrag={'id':d['id']},zuruecksetzen=True,elternrevision=d['revision'],begruendung='Rücknahme')
        self.assertEqual(self.api('POST','/api/admin/materialien',q)[0],401)
        self.assertEqual(self.api('POST','/api/admin/materialien',q,admin=True)[0],200)
        _,_,aktuell=self.api('GET',base,admin=True)
        self.assertEqual(aktuell['komponente'],'system')
        self.assertEqual(self.api('POST','/api/admin/materialien',q,admin=True)[0],400)

    def test_unerlaubter_standort_und_ist_werden_nicht_bearbeitet(self):
        from klimacheck_web import profile
        self.testvorlage = 'unterricht'
        self.d['profile']['unterricht']['unterricht']['projekte'] = ['hof']
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api('GET', '/api/materialien?standort=fremd')[0], 403)
        code, _, d = self.api('GET', '/api/materialien/eintrag?id=katalog:4', admin=True)
        self.assertEqual(code, 200)
        q = dict(standort='hof', szenario='ist', massnahme=dict(typ='belag', rechteck=[1010, 2000, 1012, 2002]),
                 materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        self.assertEqual(self.api('POST', '/api/massnahme', q, admin=True)[0], 400)
