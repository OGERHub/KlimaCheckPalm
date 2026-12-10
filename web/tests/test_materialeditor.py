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
        (p/'paket.json').write_text(json.dumps(dict(name='hof', spalten=10, zeilen=10)))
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

    def test_system_und_basispaket_bleiben_unveraendert(self):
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
        self.assertEqual(self.editor.lesen(d['id'], d['revision']), d)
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
        self.assertEqual(len(self.editor.verwendungen(self.sp, d['id'], 'hof', 'plan')), 1)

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
        self.assertEqual(bericht['materialrevisionen'][0]['sha256'], d['revision'])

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
        r['schichten'][0]['material_ref'] = d['id']+'@'+d['revision']
        a = self.editor.speichern(r, None, 'Prüfwand', self.sp)
        stoff = copy.deepcopy(d['stand']['eintraege'][d['id']])
        stoff['eigenschaften']['waermeleitfaehigkeit']['wert'] = 1.6
        self.editor.speichern(stoff, d['revision'], 'Neuer Prüfstoff', self.sp)
        self.assertEqual(self.editor.vorschau(a['stand'])['definition']['schichten'][0]['lambda'], 0.8)
        # Auch eine neue Wandrevision behält die ausdrücklich gepinnte Stoffrevision.
        w = copy.deepcopy(a['stand']['eintraege'][a['id']]);w['name'] = 'Neue Bezeichnung'
        b = self.editor.speichern(w, a['revision'], 'Umbenennen', self.sp)
        self.assertEqual(self.editor.vorschau(b['stand'])['definition']['schichten'][0]['lambda'], 0.8)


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

    def test_bibliothek_lesbar_speichern_nur_admin(self):
        self.d['aktiv'] = 'offen'
        from klimacheck_web import profile
        profile.Profile(self.pfad).speichern(self.d)
        code, _, d = self.api('GET', '/api/materialien?standort=hof&szenario=ist')
        self.assertEqual(code, 200)
        self.assertFalse(d['schreiben'])
        self.assertIn('katalog:4', [r['id'] for r in d['eintraege']])
        code, _, d = self.api('GET', '/api/materialien/eintrag?id=katalog:4&standort=hof', admin=True)
        self.assertEqual(code, 200)
        r = d['stand']['eintraege'][d['stand']['wurzel']]
        q = dict(eintrag=r, standort='hof', begruendung='API-Prüfung')
        self.assertEqual(self.api('POST', '/api/admin/materialien', q)[0], 401)
        code, _, d = self.api('POST', '/api/admin/materialien', q, admin=True)
        self.assertEqual(code, 200)
        self.assertTrue(d['id'].startswith('eigen:'))
        self.assertEqual(len(list((self.r/'gemeinsam/materialien').glob('*/*.json'))), 1)

    def test_unerlaubter_standort_und_ist_werden_nicht_bearbeitet(self):
        from klimacheck_web import profile
        self.d['aktiv'] = 'unterricht'
        self.d['profile']['unterricht']['unterricht']['projekte'] = ['hof']
        profile.Profile(self.pfad).speichern(self.d)
        self.assertEqual(self.api('GET', '/api/materialien?standort=fremd')[0], 403)
        code, _, d = self.api('GET', '/api/materialien/eintrag?id=katalog:4', admin=True)
        self.assertEqual(code, 200)
        q = dict(standort='hof', szenario='ist', massnahme=dict(typ='belag', rechteck=[1010, 2000, 1012, 2002]),
                 materialauswahl={'material': dict(id=d['id'], revision=d['revision'])})
        self.assertEqual(self.api('POST', '/api/massnahme', q, admin=True)[0], 400)
