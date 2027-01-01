"""Projektkopie über echte ASGI-Wege und getrennte Datenordner, ohne PALM oder Dienste."""
import asyncio
import io
import json
import shutil
import tempfile
import unittest
import zipfile
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from web.tests import test_profile as hilfe
from web.tests import test_zugaenge_web as zugangshilfe
from klimacheck_core.standort import lade_paket, schreibe_paket
from klimacheck_web import projektkopie, zugaenge as za
from klimacheck_web.speicher import Speicher, lade_standort_datei


class Projektkopie(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        zugangshilfe.Zugangsmodell.setUpClass()

    @classmethod
    def tearDownClass(cls):
        zugangshilfe.Zugangsmodell.tearDownClass()

    def setUp(self):
        self.h = zugangshilfe.Zugangsmodell('test_modellpaket_nur_fuer_projektleitung_und_admin')
        self.h.setUp()
        self.addCleanup(self.h.doCleanups)
        self.sp = self.h.h.sp
        # Gültige echte Raster statt des vereinfachten Standortladers der allgemeinen Rechte-Fixture.
        for sid in ('hof', 'fremd'):
            standort, _ = self.sp.standort(sid)
            schreibe_paket(standort, self.sp.paket_ordner(sid))
        self.sp.lader = lade_standort_datei
        d = json.loads(self.h.path.read_text())
        for z in d['zugaenge'].values():
            z['nutzervorlage'] = 'forschung'
        self.h.path.write_text(json.dumps(d))
        self.cookie = self.h.anmelden('eigner')

    def req(self, method, url, data=None, cookie=None, binary=False):
        return asyncio.run(hilfe.asgi_getaktet(self.h.h.server.app, method, url, data,
                           cookie or self.cookie, content_type='application/zip' if binary else 'application/json'))

    def quelle(self):
        # Ein echtes privates Wurzelprojekt und zwei tatsächlich gespeicherte Varianten anlegen.
        q = dict(name='schule', titel='Mein Schulhof', breite=51., laenge=9., breite_m=20, laenge_m=20)
        code, _, r = self.req('POST', '/api/projekt/leer', q)
        self.assertEqual(code, 200, r)
        for name in ('baum', 'dach'):
            code, _, r = self.req('POST', '/api/szenario', {
                'standort': 'schule', 'name': name, 'kopie_von': 'ist', 'typ': 'test', 'tags': ['synthetisch']})
            self.assertEqual(code, 200, r)
        m = {'typ': 'schattendach', 'unterkante': 3.2, 'dach': 0}
        # Lage anhand des tatsächlich erzeugten Pakets, keine externen Standortdaten.
        s, _ = self.sp.standort('schule')
        m['rechteck'] = [s.x0+2, s.y0+2, s.x0+6, s.y0+6]
        code, _, r = self.req('POST', '/api/massnahme', {'standort': 'schule', 'szenario': 'dach', 'massnahme': m})
        self.assertEqual(code, 200, r)
        p = self.sp._projekt('schule')
        (p/'eingaben').mkdir()
        (p/'eingaben/HERKUNFT.md').write_text('Synthetische Eingabe dieses Tests\n')
        (p/'ergebnisse/alt').mkdir(parents=True)
        (p/'ergebnisse/alt/ausgabe.nc').write_bytes(b'kein Rechenergebnis exportieren')
        code, _, archiv = self.req('GET', '/api/projekt/kopie?standort=schule')
        self.assertEqual(code, 200, archiv)
        return archiv, r

    def test_zwei_installationen_ist_alle_szenarien_bearbeiten_speichern_neu_laden(self):
        archiv, original = self.quelle()
        with zipfile.ZipFile(io.BytesIO(archiv)) as z:
            namen = z.namelist()
            self.assertIn('projekt/paket/paket.json', namen)
            self.assertIn('projekt/varianten/dach.json', namen)
            self.assertIn('projekt/varianten/baum.json', namen)
            self.assertFalse(any('ergebnisse/' in n or 'JOBS/' in n for n in namen))
        quellstand = (self.sp._projekt('schule')/'varianten/dach.json').read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            r = Path(temp)
            ziel = Speicher(replace(self.sp.k, daten=r, pakete=r/'pakete', szenarien=r/'szenarien',
                                   jobs=r/'jobs', protokoll=r/'protokoll.jsonl'), lader=lade_standort_datei)
            # Gleiches Basismodell liegt bereits vor: es wird weder gesucht noch wiederverwendet.
            shutil.copytree(self.sp._projekt('schule'), r/'projekte/vorhanden')
            vorher = (r/'projekte/vorhanden/paket/paket.json').read_bytes()
            d = za.leer()
            d['zugaenge']['eigner'] = za.zugang_neu('eigner', 'eigner_passwort', 'forschung')
            nutzer = r/'benutzer.json'
            nutzer.write_text(json.dumps(d))
            with patch.dict('os.environ', {'KC_BENUTZER': str(nutzer)}), patch.object(self.h.h.server, 'sp', ziel):
                self.cookie = self.h.anmelden('eigner')
                code, _, antwort = self.req('POST', '/api/projekt/import?name=kopie', archiv, binary=True)
                self.assertEqual(code, 200, antwort)
                self.assertEqual(ziel.standort_von('kopie'), 'kopie')
                eigentuemer = json.loads(nutzer.read_text())
                self.assertEqual(eigentuemer['projekte']['kopie']['projektleitung'], d['zugaenge']['eigner']['id'])
                self.assertEqual(set(eigentuemer['szenarioeigentum']), {'kopie/baum', 'kopie/dach'})
                for name in ('ist', 'baum', 'dach'):
                    code, _, zustand = self.req('GET', f'/api/zustand?standort=kopie&szenario={name}')
                    self.assertEqual(code, 200, zustand)
                    self.assertEqual(set(zustand['szenarien']), {'ist', 'baum', 'dach'})
                    if name == 'dach':
                        self.assertEqual(zustand['schattendach_unterkante'], original['schattendach_unterkante'])
                        self.assertTrue(zustand['szenario_bearbeitbar'])
                code, _, antwort = self.req('POST', '/api/szenario/beschreibung', {
                    'standort': 'kopie', 'szenario': 'dach', 'beschreibung': 'Meine eigenständige Kopie', 'fokus': 'Schatten'})
                self.assertEqual(code, 200, antwort)
                # Neue Speicherinstanz: tatsächliche Dateien erneut verwenden.
                self.h.h.server.sp = Speicher(ziel.k, lader=lade_standort_datei)
                code, _, zustand = self.req('GET', '/api/zustand?standort=kopie&szenario=dach')
                self.assertEqual(code, 200, zustand)
                self.assertEqual(zustand['beschreibung'], 'Meine eigenständige Kopie')
                code, _, erneut = self.req('GET', '/api/projekt/kopie?standort=kopie')
                self.assertEqual(code, 200, erneut)
                self.assertIn('projekt/varianten/baum.json', zipfile.ZipFile(io.BytesIO(erneut)).namelist())
                self.assertEqual((r/'projekte/vorhanden/paket/paket.json').read_bytes(), vorher)
        self.assertEqual((self.sp._projekt('schule')/'varianten/dach.json').read_bytes(), quellstand)

    def test_geteilte_basis_wird_eigenes_paket_und_kartierter_ist_bleibt_erhalten(self):
        _, dach = self.quelle()
        p = self.sp._projekt('schule')/'paket/paket.json'
        kopf = json.loads(p.read_text());kopf['basis_szenario'] = 'dach';p.write_text(json.dumps(kopf))
        eingaben = self.sp._projekt('schule')/'eingaben'
        (eingaben/'kartierung.gpkg').write_bytes(b'Synthetische Quelldatei fuer den Pfadtest')
        (eingaben/'standort.json').write_text(json.dumps({'gpkg': 'kartierung.gpkg'}))
        self.sp.projekt_anlegen('gruppe', 'schule', 'Gruppe')
        archiv = projektkopie.exportieren(self.sp, 'gruppe', basisquellen=True)
        self.addCleanup(archiv.unlink)
        projektkopie.importieren(self.sp, archiv, 'gruppe_kopie')
        self.assertEqual(self.sp.standort_von('gruppe_kopie'), 'gruppe_kopie')
        self.assertEqual(self.sp.szenario('gruppe_kopie', 'ist')['massnahmen'], dach['massnahmen'])
        self.assertEqual(self.sp.szenario('gruppe_kopie', 'ist')['name'], 'ist')
        zustand = self.sp.zustand('gruppe_kopie', 'ist')
        self.assertEqual(zustand['szenario'], 'ist')
        self.assertEqual(zustand['schattendach_unterkante'], dach['schattendach_unterkante'])
        self.assertTrue((self.sp._projekt('gruppe_kopie')/'paket/paket.json').is_file())
        from klimacheck_web.opendata import kartierung
        pfad = kartierung(self.sp._projekt('gruppe_kopie'))
        self.assertEqual(pfad, self.sp._projekt('gruppe_kopie')/'basisquellen/eingaben/kartierung.gpkg')
        self.assertEqual(pfad.read_bytes(), (eingaben/'kartierung.gpkg').read_bytes())


    def test_zip_pfade_bleiben_im_neuen_projekt_und_ein_anderes_format_wird_abgewiesen(self):
        import hashlib
        archiv, _ = self.quelle()
        with zipfile.ZipFile(io.BytesIO(archiv)) as z:
            dateien = {n: z.read(n) for n in z.namelist()}
        manifest = json.loads(dateien['projektkopie.json'])
        dateien['projekt/../../entkommen.txt'] = b'darf nicht geschrieben werden'
        manifest['dateien']['projekt/../../entkommen.txt'] = hashlib.sha256(dateien['projekt/../../entkommen.txt']).hexdigest()
        dateien['projektkopie.json'] = json.dumps(manifest).encode()
        stream = io.BytesIO()
        with zipfile.ZipFile(stream, 'w') as z:
            for n, data in dateien.items():
                z.writestr(n, data)
        code, _, antwort = self.req('POST', '/api/projekt/import?name=pfadfehler', stream.getvalue(), binary=True)
        self.assertEqual(code, 400, antwort)
        self.assertFalse((self.sp.daten/'projekte/entkommen.txt').exists())
        self.assertFalse(self.sp._projekt('pfadfehler').exists())

    def test_kopie_ueberschreibt_nicht_und_fehler_laesst_keine_halbe_kopie(self):
        archiv, _ = self.quelle()
        p = self.sp._projekt('schule')/'projekt.json'
        vorher = p.read_bytes()
        code, _, _ = self.req('POST', '/api/projekt/import?name=schule', archiv, binary=True)
        self.assertEqual(code, 400)
        self.assertEqual(p.read_bytes(), vorher)
        code, _, antwort = self.req('POST', '/api/projekt/import?name=kaputt', b'kein ZIP', binary=True)
        self.assertEqual(code, 400, antwort)
        self.assertFalse(self.sp._projekt('kaputt').exists())
        self.assertNotIn('kaputt', json.loads(self.h.path.read_text())['projekte'])

    def test_bestehende_export_und_modellierungsrechte(self):
        self.quelle()
        fremd = self.h.anmelden('gruppe')
        code, _, _ = self.req('GET', '/api/projekt/kopie?standort=schule', cookie=fremd)
        self.assertEqual(code, 403)
        gast = self.h.anmelden('beob')
        code, _, _ = self.req('POST', '/api/projekt/import?name=gastkopie', b'kein ZIP', cookie=gast, binary=True)
        self.assertEqual(code, 403)


if __name__ == '__main__':
    unittest.main()
