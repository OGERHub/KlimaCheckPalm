"""Besuchsverlauf mit künstlichen Kontakten, Dateifehlern und Neustart."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import besuche


class History(unittest.TestCase):
    def setUp(self):
        self.uhr = patch.object(besuche.time, 'time', return_value=1000)
        self.zeit = self.uhr.start()
        self.tmp=tempfile.TemporaryDirectory();self.pfad=Path(self.tmp.name)/'benutzer_history.json'
        self.h=besuche.Besuche()
        self.n={'benutzer':{'a':{'projekt':'p','projekte':['p'],'token':'NICHT_SPEICHERN'}}}

    def tearDown(self):
        self.uhr.stop()
        self.tmp.cleanup()

    def test_90_tage_grenze_aus_datei_und_cache_entfernen(self):
        tag = 24 * 3600
        self.zeit.return_value = 1_000_000
        alt = self.h.gesehen(self.pfad, 'a', ['p'], neu=True)
        self.zeit.return_value += tag
        neu = self.h.gesehen(self.pfad, 'a', ['p'], neu=True)
        self.zeit.return_value = 1_000_000 + 90 * tag
        for h in (self.h, besuche.Besuche()):
            d = h.uebersicht(self.pfad, self.n)
            self.assertEqual([b['id'] for b in d['besuche']], [neu])
            self.assertEqual([b['id'] for b in json.loads(self.pfad.read_text())['besuche']], [neu])
        self.assertNotIn(alt, self.pfad.read_text())

    def test_letzter_kontakt_zaehlt_und_heartbeat_bereinigt(self):
        tag = 24 * 3600
        self.zeit.return_value = 1_000_000
        alt = self.h.gesehen(self.pfad, 'a', ['p'], neu=True)
        aktiv = self.h.gesehen(self.pfad, 'a', ['p'], neu=True)
        self.zeit.return_value += 89 * tag
        self.assertEqual(aktiv, self.h.gesehen(self.pfad, 'a', ['p'], aktiv))
        self.zeit.return_value += 2 * tag
        self.assertEqual(aktiv, self.h.gesehen(self.pfad, 'a', ['p'], aktiv))
        self.assertEqual([b['id'] for b in json.loads(self.pfad.read_text())['besuche']], [aktiv])
        self.assertNotIn(alt, self.pfad.read_text())

    def test_lesen_legt_keine_datei_an(self):
        d=self.h.uebersicht(self.pfad,self.n)
        self.assertEqual(d['besuche'],[]);self.assertIsNone(d['kontakte'][0]['zuletzt_gesehen'])
        self.assertFalse(self.pfad.exists())

    def test_neuladen_heartbeat_und_neustart(self):
        with patch.object(besuche.time,'time',return_value=100):
            a=self.h.gesehen(self.pfad,'a',['p'],neu=True)
        with patch.object(besuche.time,'time',return_value=110):
            self.assertEqual(a,self.h.gesehen(self.pfad,'a',['p'],a))
        with patch.object(besuche.time,'time',return_value=120):
            b=self.h.gesehen(self.pfad,'a',['p'],neu=True)
        d=besuche.Besuche().uebersicht(self.pfad,self.n)
        self.assertEqual(len(d['besuche']),2);self.assertNotEqual(a,b)
        self.assertEqual(d['besuche'][0]['id'],b)
        self.assertEqual(d['besuche'][1]['beginn'],'1970-01-01T00:01:40+00:00')
        self.assertEqual(d['besuche'][1]['zuletzt_gesehen'],'1970-01-01T00:01:50+00:00')
        self.assertNotIn('NICHT_SPEICHERN',self.pfad.read_text())
        self.assertEqual(self.pfad.stat().st_mode&0o777,0o600)

    def test_fremde_besuchskennung_aendert_keinen_fremden_eintrag(self):
        a=self.h.gesehen(self.pfad,'a',['p'],neu=True)
        alt=self.h.uebersicht(self.pfad,self.n)['besuche'][0]
        b=self.h.gesehen(self.pfad,'b',['q'],a)
        self.assertNotEqual(a,b)
        d=self.h.uebersicht(self.pfad,self.n)['besuche']
        self.assertEqual(d[1],alt);self.assertEqual(d[0]['kennung'],'b')

    def test_entfernte_nutzer_bleiben_in_history(self):
        self.h.gesehen(self.pfad,'a',['p'],neu=True)
        d=self.h.uebersicht(self.pfad,{'benutzer':{}})
        self.assertEqual(d['kontakte'],[]);self.assertEqual(len(d['besuche']),1)

    def test_defekte_datei_wird_nicht_ueberschrieben(self):
        self.pfad.write_text('{defekt')
        self.h.gesehen(self.pfad,'a',['p'],neu=True)
        d=self.h.uebersicht(self.pfad,self.n)
        self.assertTrue(d['fehler']);self.assertEqual(len(d['besuche']),1)
        self.assertEqual(self.pfad.read_text(),'{defekt')

    def test_schreibfehler_zerstoert_keinen_bestehenden_verlauf(self):
        self.h.gesehen(self.pfad,'a',['p'],neu=True);vorher=self.pfad.read_bytes()
        with patch.object(besuche.os,'replace',side_effect=OSError('Nur Test: schreibgeschützt')):
            b=self.h.gesehen(self.pfad,'a',['p'],neu=True)
        self.assertEqual(self.pfad.read_bytes(),vorher)
        self.assertTrue(self.h.uebersicht(self.pfad,self.n)['fehler'])
        self.h.gesehen(self.pfad,'a',['p'],b)
        self.assertFalse(self.h.uebersicht(self.pfad,self.n)['fehler'])
        self.assertEqual(len(json.loads(self.pfad.read_text())['besuche']),2)

    def test_gleichzeitige_besuche_gehen_nicht_verloren(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=4) as pool:
            ids=list(pool.map(lambda _:self.h.gesehen(self.pfad,'a',['p'],neu=True),range(8)))
        self.assertEqual(len(set(ids)),8)
        self.assertEqual(len(besuche.Besuche().uebersicht(self.pfad,self.n)['besuche']),8)
