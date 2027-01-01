"""Gespeicherte Literaturherkunft erhalten; keine Zuordnung über gefilterte Modellkennungen."""
import ast
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import materialbestand as mb, materialherkunft as mh


class GespeicherteHerkunft(unittest.TestCase):
    def material(self):
        material = mb.eintraege()['material:vollziegel']
        eigenschaften = material['eigenschaften']
        quelle = eigenschaften['waermeleitfaehigkeit']['belege'][0]['literatur']
        return {'name': material['name'], 'herkunft': quelle,
                'schichten': [{'material': 'vollziegel',
                               'lambda': eigenschaften['waermeleitfaehigkeit']['wert'],
                               'rho_c': eigenschaften['volumetrische_waermekapazitaet']['wert']}],
                'parameter_quellen': copy.deepcopy(eigenschaften['waermeleitfaehigkeit']['belege'])}

    def test_literatur_parameter_und_eigene_kennung_bleiben_erhalten(self):
        material = self.material()
        vorher = copy.deepcopy(material)
        for art in ('boden', 'gebaeude'):
            self.assertEqual(mh.anzeige(art, material, 'aktuelles Paket'), vorher)
            self.assertEqual(material, vorher)

    def test_gefilterter_platzhalter_erzeugt_keinen_bitumenbeleg(self):
        material = {'name': 'Unbekannte Schicht', 'herkunft': 'ENVI-met',
                    'schichten': [{'material': '–', 'lambda': 0.23, 'rho_c': 1100000.}],
                    'albedo': 0.30, 'emissivity': 0.93}
        vorher = copy.deepcopy(material)
        aus = mh.anzeige('gebaeude', material, 'aktuelles Paket')
        self.assertEqual(aus['herkunft'], 'Quelle nicht angegeben')
        for k in ('schichten', 'albedo', 'emissivity'):
            self.assertEqual(aus[k], material[k])
        self.assertEqual(material, vorher)

    def test_keine_quelle_aus_namen_oder_wertgleichheit_erfinden(self):
        material = self.material()
        material.pop('herkunft')
        aus = mh.anzeige('gebaeude', material, 'aktuelles Paket')
        self.assertEqual(aus['herkunft'], 'Quelle nicht angegeben')
        self.assertEqual(aus['schichten'], material['schichten'])

    def test_vorhandene_literatur_neben_altverweis_bleibt(self):
        material = self.material()
        quelle = material['herkunft']
        material['herkunft'] = 'ENVI-met · '+quelle
        for art in ('boden', 'gebaeude'):
            aus = mh.anzeige(art, material, 'aktuelles Paket')
            self.assertEqual(aus['herkunft'], quelle)
            self.assertEqual(aus['schichten'], material['schichten'])

    def test_kam_ausnahme_bleibt_unveraendert(self):
        material = self.material()
        material['herkunft'] = 'ENVI-met'
        self.assertIs(mh.anzeige('gebaeude', material, 'KAM_Beispiel'), material)

    def test_herkunft_ohne_quelle_in_beiden_sprachen(self):
        for sprache, erwartet in (('de', 'Quelle nicht angegeben'), ('en', 'source not given')):
            aus = mh.anzeige('boden', {'name': 'Ohne Beleg'}, 'aktuelles Paket', sprache)
            self.assertEqual(aus['herkunft'], erwartet)

    def test_palm_bodentyp_bleibt_lesbar(self):
        aus = mh.anzeige('boden', {'herkunft': 'PALM-Unterbau palm:soil_pars:2 (soil_type 2)'}, 'Paket')
        self.assertEqual(aus['herkunft'], 'PALM-Bodenklasse 2 (mittel)')

    def test_keine_doppelten_konstanten_schluessel_im_anzeigemodul(self):
        for knoten in ast.walk(ast.parse(Path(mh.__file__).read_text())):
            if isinstance(knoten, ast.Dict):
                keys = [k.value for k in knoten.keys if isinstance(k, ast.Constant)]
                self.assertEqual(len(keys), len(set(keys)), f'doppelter Schlüssel in Zeile {knoten.lineno}')


if __name__ == '__main__':
    unittest.main()
