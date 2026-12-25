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
from klimacheck_web import warteschlange as ws  # noqa: E402


class Pipeline(unittest.TestCase):
    def test_statuszweck_und_keine_schreibzugriffe(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            r=Path(tmp);jobs=r/'JOBS';batches=r/'batches';proc=r/'proc';arbeit=r/'arbeit'
            for p in (jobs,batches,proc):p.mkdir()
            (proc/'meminfo').write_text('MemTotal: 100000 kB\nMemAvailable: 50000 kB\n')
            for name in ('laufend','wartend','geplant','bereit','fertig','artefakt','batch_offen'):
                (jobs/name).mkdir()
            for name in ('laufend','bereit','fertig'):
                (jobs/name/(name+'_fall.json')).write_text(json.dumps({'standort_id':'hof','szenario_name':'ist','modus':'les'}))
            (jobs/'bereit'/'bereit_kennzeichnung.json').write_text(json.dumps({'version':1,'domain':'neue-domain','zweck':'Neue Frage','tags':['neues-tag']}))
            (jobs/'fertig'/'FERTIG').touch()
            konfig=SimpleNamespace(jobs=jobs,batches=batches,palm_arbeit=arbeit,rolle='gesamt',palmrun_optionen='-c j1')
            ws.einreihen(konfig, 'wartend')
            # wartet in der Warteschlange; Grund als Meldungscode (Prüfbogen 9)
            (jobs/'wartend'/'status.json').write_text(json.dumps({'zustand':'queued',
                'reasons':[{'code':'msg.run.wait_ram','params':{}}]}))
            for name,fall,aktiv in (('b_wartet','wartend',True),('b_geplant','geplant',False)):
                b=batches/name;b.mkdir()
                eintraege = [{'fall':fall,'szenario':'ist','einstellungen':{'ensemble':1}}]
                if aktiv:
                    eintraege.append({'fall':'batch_offen','szenario':'ist'})
                (b/'batch.json').write_text(json.dumps({'standort':'hof','eintraege':eintraege}))
            p=proc/'98';p.mkdir();(p/'comm').write_text('palm')
            arbeit.mkdir()
            schnell=r/'palm_tmp'
            (arbeit/'.palm.config.j1').write_text(f'%fast_io_catalog {schnell}\n')
            (p/'cwd').symlink_to(schnell/'laufend.123')
            for suffix, t in (('123', '00:05:00.00'), ('alt', '00:08:00.00')):
                ort = schnell/f'laufend.{suffix}'; ort.mkdir(parents=True)
                (ort/'RUN_CONTROL').write_text(f'  1  42  {t}  0.1\n')
            meta = jobs/'laufend'/'laufend_fall.json'
            meta.write_text(json.dumps({**json.loads(meta.read_text()), 'les_ortszeit':[9,18], 'les_minuten':10,'ensemble':2}))
            def snapshot():
                return {str(p.relative_to(r)):p.read_bytes() for p in r.rglob('*') if p.is_file() and not p.is_symlink()}
            vorher=snapshot()
            with patch('klimacheck_core.ressourcen.physische_kerne',return_value=[[i] for i in range(24)]):
                d=uebersicht(konfig,proc=proc)
            self.assertEqual(snapshot(),vorher)
            self.assertEqual(d['zaehler'],{'laeuft':1,'wartet':1,'geplant':2,'vorbereitet':1,'fertig':1,'eingabeartefakt':1})
            self.assertEqual(d['offene_faelle'],5)
            self.assertEqual(d['ressourcen']['kerne_budget'],22)
            self.assertEqual(d['ressourcen']['ram_mindestreserve_bytes'],10000*1024)
            warte=next(f for f in d['faelle'] if f['fall']=='wartend')
            self.assertIn('Streuung',warte['zweck'])
            self.assertNotIn('Rang',warte['zweck'])
            self.assertEqual(warte['laufkennzeichnung']['quelle'],'abgeleitet')
            self.assertIn('Noch nicht gebaut',warte['gitter_hinweis'])
            self.assertIn('freizuhaltender Reserve',warte['wartegrund'])
            self.assertTrue(d['warteschlange_verwaltbar'])
            self.assertEqual(warte['warteschlange'], {'position': 1, 'pausiert': False, 'ressourcen_override': False})
            offen = next(f for f in d['faelle'] if f['fall']=='batch_offen')
            self.assertEqual(offen['batchfolge'], [{'name':'b_wartet','position':2,'anzahl':2,'aktiv':True,'pausiert':False}])
            self.assertIsNone(offen['wartegrund'])
            self.assertIsNone(offen['ensemble'])
            aktiv = next(f for f in d['faelle'] if f['fall']=='laufend')
            self.assertIn('Zufallsfolge 2',aktiv['titel'])
            self.assertEqual(aktiv['fortschritt']['anteil'],0.5)
            self.assertEqual(aktiv['fortschritt']['simulierte_zeit_s'],300)
            bereit=next(f for f in d['faelle'] if f['fall']=='bereit')
            self.assertEqual(bereit['laufkennzeichnung']['quelle'],'hinterlegt')
            self.assertEqual(bereit['laufkennzeichnung']['tags'],['neues-tag'])
            self.assertEqual(bereit['zweck'],'Neue Frage')
            self.assertIn('fall',bereit['metadaten'])

    def test_fortschritt_aus_warteschlange_ohne_sichtbaren_palm_prozess(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            job = r / 'jobs' / 'laufend'
            job.mkdir(parents=True)
            (job / 'laufend_fall.json').write_text(json.dumps(
                {'modus': 'les', 'les_ortszeit': [9, 18], 'les_minuten': 10}))
            rc = r / 'palm_tmp' / 'laufend.123' / 'RUN_CONTROL'
            rc.parent.mkdir(parents=True)
            rc.write_text('  1  42  00:05:00.00  0.1\n')
            (r / '.palm.config.j1').write_text('%fast_io_catalog palm_tmp\n')
            konfig = SimpleNamespace(jobs=job.parent, batches=r / 'batches', palm_arbeit=r,
                                      rolle='gesamt', palmrun_optionen='-c j1')
            ws.status_setzen(job, zustand='running', pid=123)
            with patch.object(ws, 'lebt', return_value=True):
                aktiv = uebersicht(konfig, proc=r / 'proc')['faelle'][0]
            self.assertEqual(aktiv['status'], 'laeuft')
            self.assertEqual(aktiv['palm_pids'], [])
            self.assertEqual(aktiv['fortschritt']['anteil'], 0.5)

    def test_fehlender_job_und_defekte_metadaten(self):
        with tempfile.TemporaryDirectory(dir='/tmp') as tmp:
            r=Path(tmp);jobs=r/'JOBS';jobs.mkdir();b=r/'batches'/'a';b.mkdir(parents=True)
            proc=r/'proc';proc.mkdir()
            (b/'batch.json').write_text(json.dumps({'eintraege':[{'fall':'fehlt'}]}))
            d=uebersicht(SimpleNamespace(jobs=jobs,batches=b.parent,palm_arbeit=r),proc=proc)
            self.assertFalse(d['batches'][0]['aktiv'])
            self.assertEqual(d['faelle'][0]['status'],'job_fehlt')
            (b/'batch.json').write_text(json.dumps({'eintraege':[False, {'fall':'fehlt'}]}))
            protokoll = []
            d = uebersicht(SimpleNamespace(jobs=jobs, batches=b.parent, palm_arbeit=r), proc=proc, sprache='en',
                           protokolliere=lambda _, **eintrag: protokoll.append(eintrag))
            self.assertEqual(d['batches'][0]['faelle'], ['fehlt'])
            self.assertEqual(d['messages'][0], {'code': 'msg.batch.overview_item_invalid',
                'params': {'item': 'a', 'kind': 'batch_entry'}, 'text': 'a: invalid batch entry. Check the associated file.'})
            self.assertEqual(d['messages'][1]['code'], 'msg.run.ram_status_unreadable')
            self.assertNotIn(str(r), json.dumps(d['messages']))
            self.assertIn(str(b/'batch.json'), protokoll[0]['nur_protokoll']['diagnostic_detail'])



class Zeitfenster(unittest.TestCase):
    """Teil 4a A1 (creu 25.12.2026): Die Laufliste zeigt bei nicht gebauten Fällen mit Sonnenfenster die Stunden, die
    der Fallbau rechnet (fallrezept.rezept_rechenfenster), nie die eingegebenen von und bis."""
    def test_gebaut_sonnenfenster_fest_und_unbestimmbar(self):
        from klimacheck_web.pipeline import _zeitfenster
        sonne = {"von": 9, "bis": 18, "sonne_ab": 1.5}
        rezept = {"rechnung": sonne, "eingaben": {}}
        self.assertEqual(_zeitfenster({"les_ortszeit": [0, 21]}, rezept, sonne), [0, 21])          # gebaut: fall.json
        with patch("klimacheck_core.fallrezept.rezept_rechenfenster",
                   return_value={"von": 0, "bis": 22, "sonnenfenster": True, "dauer_s": 79200.0}) as rf:
            self.assertEqual(_zeitfenster({}, rezept, sonne), [0, 22])
        rf.assert_called_once_with(rezept)
        with patch("klimacheck_core.fallrezept.rezept_rechenfenster", return_value=None):
            self.assertIsNone(_zeitfenster({}, rezept, sonne))                                  # nicht bestimmbar
        self.assertIsNone(_zeitfenster({}, {}, sonne))                                         # ohne Rezept: keine 9–18
        fest = {"von": 10, "bis": 14, "sonne_ab": None}
        self.assertEqual(_zeitfenster({}, {"rechnung": fest}, fest), [10, 14])
        self.assertIsNone(_zeitfenster({}, {}, {}))


if __name__=='__main__':unittest.main()
