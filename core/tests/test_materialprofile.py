"""Profilübersetzung gegen den gespeicherten PALM-Bestand und Paketidentitäten."""
import copy
import sys
import unittest
from unittest.mock import patch
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import materialbestand as mb, materialprofile as mp


class Profile(unittest.TestCase):
    def test_hashfreie_arbeitsfassung_wird_erst_beim_aufloesen_festgelegt(self):
        stand=mp.einfrieren('palm:gebaeudeaufbau:wall_agfl:1',mb.eintraege())
        roh={k:copy.deepcopy(stand[k]) for k in ('wurzel','eintraege')}
        b=dict(arbeitsfassung=True,stand=roh)
        self.assertEqual(mp.bindungsstand(b),stand)
        self.assertNotIn('sha256',roh)
        with self.assertRaisesRegex(ValueError,'hash'):
            mp.paketdefinition(mp.bindungsstand({'stand':roh}))
        with self.assertRaisesRegex(ValueError,'hash'):
            mp.bindungsstand(dict(arbeitsfassung=True,stand=stand))

    def test_paketprofil_bleibt_zahlenidentisch(self):
        definition = dict(name='Prüfwand', albedo=0.37, emissivity=0.91, fenster=0.2,
                          fenster_schichten=[dict(dicke=0.01, **{'lambda': 0.8, 'rho_c': 1700000})]*4,
                          schichten=[dict(dicke=d, **{'lambda': l, 'rho_c': c})
                                     for d, l, c in ((0.02, 0.5, 1200000), (0.03, 0.7, 1800000),
                                                     (0.1, 0.1, 400000), (0.05, 0.8, 2000000))])
        r = mp.paket_eintrag('prüfung', 'gebaeude', definition)
        mp.pruefe_eintrag(r)
        bereich, neu = mp.paketdefinition(mp.einfrieren(r['id'], {r['id']: r}))
        self.assertEqual(bereich, 'gebaeude')
        for k, v in definition.items():
            self.assertEqual(neu[k], v)

    def test_wandmaterialien_und_dicken_aus_der_datenbank(self):
        d = copy.deepcopy(mb.eintraege())
        ident = 'palm:gebaeudeaufbau:wall_agfl:1'
        bereich, p = mp.paketdefinition(mp.einfrieren(ident, d))
        self.assertEqual(bereich, 'gebaeude')
        self.assertEqual(len(p['schichten']), 4)
        for a, b in zip(p['schichten'], d[ident]['schichten']):
            self.assertEqual(a['dicke'], b['dicke_m'])
            self.assertEqual(a['lambda'], mb.wert(b['material_ref'], 'waermeleitfaehigkeit'))
            self.assertEqual(a['rho_c'], mb.wert(b['material_ref'], 'volumetrische_waermekapazitaet'))

    def test_aenderung_an_einem_feld_bricht_den_hash(self):
        stand = mp.einfrieren('palm:gebaeudeaufbau:wall_roof:1', mb.eintraege())
        stand['eintraege'][stand['wurzel']]['name'] = 'geändert'
        with self.assertRaisesRegex(ValueError, 'hash'):
            mp.paketdefinition(stand)

    def test_unpassende_schichtzahl_und_einheit_werden_nicht_reduziert(self):
        d = copy.deepcopy(mb.eintraege())
        ident = 'palm:gebaeudeaufbau:wall_agfl:1'
        d[ident]['schichten'].pop()
        with self.assertRaisesRegex(ValueError, 'layers:4'):
            mp.paketdefinition(mp.einfrieren(ident, d))
        e = mp.eigenschaft(1.0, 'kJ/(m3 K)', 'Künstlicher Test')
        with self.assertRaisesRegex(ValueError, 'unit'):
            mp.wert({'eigenschaften': {'volumetrische_waermekapazitaet': e}}, 'rho_c')

    def test_zyklus_und_nichtendliche_werte(self):
        a = dict(id='a', schichten=[{'material_ref': 'b'}])
        b = dict(id='b', schichten=[{'material_ref': 'a'}])
        with self.assertRaisesRegex(ValueError, 'cycle'):
            mp.einfrieren('a', dict(a=a, b=b))
        for v in (float('nan'), float('inf'), -float('inf')):
            r = dict(name='Test', editor_typ='material', eigenschaften={'albedo': mp.eigenschaft(v, '1', 'Test')})
            with self.assertRaises(ValueError):
                mp.pruefe_eintrag(r)

    def test_bodenart_des_falls_bleibt_im_snapshot(self):
        d = copy.deepcopy(mb.eintraege())
        ident = 'palm:pavement_pars:2'
        d[ident]['zuordnungen']['soil_type'] = 2
        stand = mp.einfrieren(ident, d)
        self.assertIn('palm:soil_pars:2', stand['eintraege'])
        _, vorher = mp.paketdefinition(stand)
        veraendert = copy.deepcopy(d)
        veraendert['palm:soil_pars:2']['eigenschaften']['vg_alpha']['wert'] = 100
        with patch.object(mb, 'eintraege', return_value=veraendert):
            _, nachher = mp.paketdefinition(stand)
        self.assertEqual(vorher['schichten'][-1], nachher['schichten'][-1])

    def test_bodenstoff_als_bodenprofil_eines_belags(self):
        """Gründachsubstrat ohne Oberflächentyp als Referenz: gleichförmige Säule mit den Werten des PALM-Bestands,
        Bodentyp vom Belag; Stoff ohne Hydraulik wird mit Grund abgewiesen (DECISIONS 13.12.)."""
        d = copy.deepcopy(mb.eintraege())
        substrat = d['palm:gruensubstrat:2']
        self.assertNotIn('vegetation_type', substrat.get('zuordnungen') or {})
        belag = dict(id='eigen:pflaster', name='Pflaster', editor_typ='oberflaeche', kategorie='aufbau', eigenschaften={},
                     zuordnungen=dict(art='pavement', pavement_type=2, soil_type=2),
                     referenzen=dict(bodenprofil='palm:gruensubstrat:2'))
        d[belag['id']] = belag
        bereich, definition = mp.paketdefinition(mp.einfrieren(belag['id'], d))
        self.assertEqual((bereich, definition['soil_type'], len(definition['schichten'])), ('boden', 2, 8))
        erwartet = {k: substrat['eigenschaften'][mp.FELDER[k][0]]['wert'] for k in mp.HYDRAULIK}
        for lage in definition['schichten']:
            self.assertEqual({k: lage[k] for k in mp.HYDRAULIK}, erwartet)
            self.assertEqual(lage['art'], 'soil')
        thermisch = next(k for k, r in d.items() if r.get('kategorie') == 'boden' and not mp.hydraulisch_vollstaendig(r)
                         and r['eigenschaften'].get('waermeleitfaehigkeit', {}).get('wert') is not None)
        belag['referenzen']['bodenprofil'] = thermisch
        with self.assertRaisesRegex(ValueError, '^missing:hydraulics$'):
            mp.paketdefinition(mp.einfrieren(belag['id'], d))
        del belag['zuordnungen']['soil_type']                           # Bodenprofil ersetzt soil_type nicht
        belag['referenzen']['bodenprofil'] = 'palm:gruensubstrat:2'
        with self.assertRaisesRegex(ValueError, '^missing:soil_type$'):
            mp.paketdefinition(mp.einfrieren(belag['id'], d))

    def test_falsche_eingabestruktur_wird_abgewiesen(self):
        basis = dict(id='test', name='Test', editor_typ='material', eigenschaften={})
        for feld, wert in [('id', 42), ('eigenschaften', []), ('schichten', {}),
                           ('zuordnungen', None), ('schichten', ['keine Schicht'])]:
            with self.subTest(feld=feld, wert=wert), self.assertRaises(ValueError):
                mp.pruefe_eintrag(dict(basis, **{feld: wert}))
