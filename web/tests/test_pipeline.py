"""Pipelineinventar gegen künstliche Dateien/Prozesse; Snapshot darf nichts schreiben."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'web'))
sys.path.insert(0,str(REPO/'core'))
from klimacheck_web.pipeline import uebersicht  # noqa: E402


class Pipeline(unittest.TestCase):
    def test_statuszweck_und_keine_schreibzugriffe(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            r=Path(tmp);jobs=r/'JOBS';batches=r/'batches';proc=r/'proc';arbeit=r/'arbeit'
            for p in (jobs,batches,proc):p.mkdir()
            (proc/'meminfo').write_text('MemTotal: 100000 kB\nMemAvailable: 50000 kB\n')
            for name in ('laufend','wartend','geplant','bereit','fertig','artefakt'):
                (jobs/name).mkdir()
            for name in ('laufend','bereit','fertig'):
                (jobs/name/(name+'_fall.json')).write_text(json.dumps({'standort_id':'hof','szenario_name':'ist','modus':'les'}))
            (jobs/'bereit'/'bereit_kennzeichnung.json').write_text(json.dumps({'version':1,'domain':'neue-domain','zweck':'Neue Frage','tags':['neues-tag']}))
            (jobs/'fertig'/'FERTIG').touch()
            for name,fall,aktiv in (('b_wartet','wartend',True),('b_geplant','geplant',False)):
                b=batches/name;b.mkdir()
                (b/'batch.json').write_text(json.dumps({'standort':'hof','eintraege':[{'fall':fall,'szenario':'ist','einstellungen':{'ensemble':1}}]}))
                if aktiv:
                    (b/'batch.pid').write_text('99');p=proc/'99';p.mkdir()
                    (p/'stat').write_text('99 (bash) S 0 0')
                    (p/'cmdline').write_bytes(('bash\0'+str(b/'starten.sh')+'\0').encode())
            p=proc/'98';p.mkdir();(p/'comm').write_text('palm')
            (p/'cwd').symlink_to(arbeit/'tmp'/'laufend.123')
            def snapshot():
                return {str(p.relative_to(r)):p.read_bytes() for p in r.rglob('*') if p.is_file() and not p.is_symlink()}
            vorher=snapshot()
            with patch('klimacheck_core.ressourcen.physische_kerne',return_value=[[i] for i in range(24)]):
                d=uebersicht(SimpleNamespace(jobs=jobs,batches=batches,palm_arbeit=arbeit),proc=proc)
            self.assertEqual(snapshot(),vorher)
            self.assertEqual(d['zaehler'],{'laeuft':1,'wartet':1,'geplant':1,'vorbereitet':1,'fertig':1,'eingabeartefakt':1})
            self.assertEqual(d['offene_faelle'],4)
            self.assertEqual(d['ressourcen']['kerne_budget'],22)
            self.assertEqual(d['ressourcen']['ram_mindestreserve_bytes'],10000*1024)
            warte=next(f for f in d['faelle'] if f['fall']=='wartend')
            self.assertIn('Streuung',warte['zweck'])
            self.assertNotIn('Rang',warte['zweck'])
            self.assertEqual(warte['laufkennzeichnung']['quelle'],'abgeleitet')
            self.assertIn('Noch nicht gebaut',warte['gitter_hinweis'])
            bereit=next(f for f in d['faelle'] if f['fall']=='bereit')
            self.assertEqual(bereit['laufkennzeichnung']['quelle'],'hinterlegt')
            self.assertEqual(bereit['laufkennzeichnung']['tags'],['neues-tag'])
            self.assertEqual(bereit['zweck'],'Neue Frage')
            self.assertIn('fall',bereit['metadaten'])

    def test_pid_wiederverwendet_und_defekte_metadaten(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            r=Path(tmp);jobs=r/'JOBS';jobs.mkdir();b=r/'batches'/'a';b.mkdir(parents=True)
            proc=r/'proc';(proc/'99').mkdir(parents=True)
            (proc/'99'/'stat').write_text('99 (fremd) S 0 0')
            (proc/'99'/'cmdline').write_bytes(b'fremd\0')
            (b/'batch.pid').write_text('99')
            (b/'batch.json').write_text(json.dumps({'eintraege':[{'fall':'fehlt'}]}))
            d=uebersicht(SimpleNamespace(jobs=jobs,batches=b.parent,palm_arbeit=r),proc=proc)
            self.assertFalse(d['batches'][0]['aktiv'])
            self.assertEqual(d['faelle'][0]['status'],'job_fehlt')


if __name__=='__main__':unittest.main()
