"""Zusammenführung mit analytischen künstlichen Paketen; keine produktiven Daten."""
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

REPO=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(REPO/'scripts'),str(REPO/'core')]
import palm_liebig_zusammenfuehren as z
from klimacheck_core.standort import Standort,schreibe_paket


class Zusammenfuehrung(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.daten=self.root/'daten';self.projekte=self.daten/'projekte';self.lieferung=self.root/'lieferung'
        self.patches=[patch('klimacheck_core.palm_baum.aufgeloest',return_value=({},{})),
                      patch.object(z,'generator_stand',return_value={'synthetischer_generator':'keine_externe_installation'})]
        for p in self.patches:p.start();self.addCleanup(p.stop)
        basis=Standort('synthetisch',50.,7.,25832,1000.,2000.,1.,np.zeros((6,6)),
            np.full((6,6),4,dtype=int),np.full((6,6),3,dtype=int),pflanzen=[dict(gattung='Default',x=1004.,y=2004.,
            hoehe=4.,kronendurchmesser=2.,stammdurchmesser=.1,lai=2.,form=1,herkunft='synthetisch')])
        for name in (z.IST,'palm_liebig_r_1','palm_liebig_r_2'):
            p=self.projekte/name
            s=deepcopy(basis)
            if name!=z.IST:
                s.boden_code[:,:2]=3;s.herkunft[:,:2]=1
                s.pflanzen.append(dict(gattung='Default',x=1003.,y=2002.,hoehe=5.,kronendurchmesser=2.,
                    stammdurchmesser=.2,lai=2.,form=1,herkunft='Position: synthetisch, Baummaße: Szenario',
                    quellobjekt=dict(ebene='synthetisch',kennung=name,quelle='synthetisch')))
            with patch('klimacheck_core.standort.erfassung_pruefen',return_value=[]):  # Altbestand vor 28.12.2026
                schreibe_paket(s,p/'paket')
            self.write(p/'projekt.json',dict(titel='Synthetisches Projekt',varianten=[],eigene_angabe='erhalten'))
            (p/'varianten').mkdir()
            if name!=z.IST:
                alt='r1' if name.endswith('_1') else 'r2'
                self.write(p/f'eingaben/ursprung/varianten/{alt}.json',dict(massnahmen=[
                    dict(typ='belag',material='katalog:3',rechteck=[1000,2000,1002,2006])]))
            else:
                self.write(p/'varianten/gehweg.json',dict(name='gehweg',massnahmen=[]))
                self.write(p/'varianten/.verlauf/gehweg/alte_version.json',dict(massnahmen=[],hinweis='erhalten'))
            (p/'MANIFEST.sha256').write_text(''.join(f'{z.sha(f)}  {f.relative_to(p)}\n' for f in sorted(p.rglob('*')) if f.is_file()))
        self.ist=self.projekte/z.IST
        self.original={str(p.relative_to(self.projekte)):p.read_bytes() for p in self.projekte.rglob('*') if p.is_file()}

    def write(self,p,d):
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.json_bytes(d))

    def test_vorbereitung_ist_lesend_und_vergleicht_alle_modellfelder(self):
        report=z.vorbereiten(self.daten,self.lieferung)
        self.assertEqual(report['erhaltene_szenarien'],['gehweg'])
        self.assertEqual(report['historien'],1)
        self.assertEqual(report['szenarien']['r_1']['massnahmen'],{'belag':1,'palm_baum':1})
        aktuell={str(p.relative_to(self.projekte)):p.read_bytes() for p in self.projekte.rglob('*') if p.is_file()}
        self.assertEqual(aktuell,self.original)

    def test_uebernahme_erhaelt_paket_bearbeitungen_historie_und_metadaten(self):
        z.vorbereiten(self.daten,self.lieferung)
        result=z.uebernehmen(self.daten,self.lieferung)
        self.assertEqual(result['status'],'uebernommen')
        pj=json.loads((self.ist/'projekt.json').read_text())
        self.assertEqual(pj['varianten'],['gehweg','r_1','r_2'])
        self.assertEqual(pj['eigene_angabe'],'erhalten')
        for rel,b in self.original.items():
            if rel not in (f'{z.IST}/projekt.json',f'{z.IST}/MANIFEST.sha256'):
                self.assertEqual((self.projekte/rel).read_bytes(),b,rel)
        backup=Path(result['sicherung'])
        self.assertEqual((backup/'projekt.json').read_bytes(),self.original[f'{z.IST}/projekt.json'])
        z.manifest_pruefen(self.ist)
        self.assertEqual(z.uebernehmen(self.daten,self.lieferung)['status'],'bereits_uebernommen')

    def test_zwischenzeitliche_bearbeitung_stoppt_vor_dem_schreiben(self):
        z.vorbereiten(self.daten,self.lieferung)
        self.write(self.ist/'varianten/neu.json',dict(name='neu',massnahmen=[]))
        with self.assertRaises(ValueError):z.uebernehmen(self.daten,self.lieferung)
        self.assertFalse((self.ist/'varianten/r_1.json').exists())
        self.assertEqual((self.ist/'projekt.json').read_bytes(),self.original[f'{z.IST}/projekt.json'])

    def test_vorhandenes_szenario_wird_nicht_ueberschrieben(self):
        self.write(self.ist/'varianten/r_1.json',dict(massnahmen=[]))
        with self.assertRaises(ValueError):z.vorbereiten(self.daten,self.lieferung)
        self.assertFalse(self.lieferung.exists())

    def test_veraenderte_lieferung_wird_abgewiesen(self):
        z.vorbereiten(self.daten,self.lieferung)
        (self.lieferung/'varianten/r_1.json').write_text('{}')
        with self.assertRaises(ValueError):z.uebernehmen(self.daten,self.lieferung)
        self.assertFalse((self.ist/'varianten/r_1.json').exists())

    def test_unpassende_baeume_oder_falsches_raster_stoppen_vorbereitung(self):
        p=self.projekte/'palm_liebig_r_1/paket/pflanzen.json'
        d=json.loads(p.read_text());d['pflanzen'][0]['hoehe']=99
        self.write(p,d)
        # Auch eine bewusst neu signierte veränderte Quelle muss den Modellvergleich bestehen.
        root=self.projekte/'palm_liebig_r_1'
        (root/'MANIFEST.sha256').write_text(''.join(f'{z.sha(f)}  {f.relative_to(root)}\n' for f in sorted(root.rglob('*')) if f.is_file() and f.name!='MANIFEST.sha256'))
        with self.assertRaises(ValueError):z.vorbereiten(self.daten,self.lieferung)
        self.assertFalse(self.lieferung.exists())

    def test_abbruch_nach_einem_szenario_ist_fortsetzbar(self):
        z.vorbereiten(self.daten,self.lieferung)
        original=z.os.link
        calls=[]
        def stop(quelle,ziel):
            calls.append(str(ziel))
            if str(ziel).endswith('r_2.json'):raise OSError('synthetischer Abbruch')
            return original(quelle,ziel)
        with patch.object(z.os,'link',side_effect=stop):
            with self.assertRaises(OSError):z.uebernehmen(self.daten,self.lieferung)
        self.assertTrue((self.ist/'varianten/r_1.json').exists())
        self.assertFalse((self.ist/'varianten/r_2.json').exists())
        self.assertEqual(z.uebernehmen(self.daten,self.lieferung)['status'],'uebernommen')

    def test_manifest_verhindert_falsche_eingangsdaten(self):
        (self.ist/'projekt.json').write_text('{}')
        with self.assertRaises(ValueError):z.vorbereiten(self.daten,self.lieferung)

    def test_vorbereitung_schreibt_nicht_in_die_datenwurzel(self):
        ziel=self.daten/'versehentliche_lieferung'
        with self.assertRaises(ValueError):z.vorbereiten(self.daten,ziel)
        self.assertFalse(ziel.exists())


if __name__=='__main__':unittest.main()
