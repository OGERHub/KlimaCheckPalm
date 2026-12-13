"""scripts/betrieb_testspuren_entfernen.py gegen künstlichen Bestand (temporäre Ordner, keine Betriebsdaten)."""
import contextlib
import hashlib
import importlib.util
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('testspuren', REPO / 'scripts/betrieb_testspuren_entfernen.py')
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)
from klimacheck_core import materialprofile as mp  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Testspuren(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = Path(self.tmp.name)
        self.benutzer, self.daten, self.jobs = r / 'konfig/benutzer_profile.json', r / 'daten', r / 'jobs'
        self.benutzer.parent.mkdir()
        self.jobs.mkdir()
        d = za.leer()
        d['legacy'].update(projekt='legacy_hof', stamm_szenarien=['ist'], stamm_laeufe=[])
        for login in ('testzugang1', 'testzugang2', 'bleibt'):
            d['zugaenge'][login] = za.zugang_neu(login, 'Kuenstlich-' + login + '-1!', 'unterricht')
        eigen = lambda login: dict(ersteller_id=d['zugaenge'][login]['id'], ersteller=login, kopie_von='ist',
                                   erstellt='2026-12-12T23:34:01+00:00', archiviert=False, typ='test', tags=['test'])
        d['szenarioeigentum'] = {'legacy_hof/neu': eigen('testzugang1'), 'legacy_hof/abnahme_belag': eigen('testzugang1'),
                                 'legacy_hof/fremd': eigen('bleibt')}
        self.benutzer.write_text(json.dumps(za.pruefe(d), ensure_ascii=False, indent=2) + '\n')
        self.benutzer.chmod(0o600)
        for name in ('neu', 'abnahme_belag', 'fremd'):
            p = self.daten / 'szenarien/legacy_hof' / f'{name}.json'
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(dict(name=name, basis='legacy_hof', kopie_von='ist', massnahmen=[])))
        for ident, name in (ts.MATERIAL, ('eigen:bleibt', 'Bleibt')):
            o = self.daten / 'gemeinsam/materialien' / mp.sha256(ident)
            o.mkdir(parents=True)
            (o / 'entwurf.json').write_text(json.dumps(dict(id=ident, version=1, eintrag=dict(id=ident, name=name)),
                                                       ensure_ascii=False))
        self.vorher = self.stand()

    def stand(self):
        return {str(p.relative_to(self.tmp.name)): sha(p) for p in sorted(Path(self.tmp.name).rglob('*')) if p.is_file()}

    def lauf(self, *extra):
        aus, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(err):
            code = ts.main(['--benutzer', str(self.benutzer), '--daten', str(self.daten), '--jobs', str(self.jobs),
                            '--sicherung', str(Path(self.tmp.name) / 'sicherung'), *extra])
        return code, aus.getvalue() + err.getvalue()

    def test_trockenlauf_aendert_nichts(self):
        code, text = self.lauf()
        self.assertEqual(code, 0, text)
        self.assertIn('Trockenlauf', text)
        self.assertEqual(self.stand(), self.vorher)

    def test_entfernt_genau_die_liste_mit_sicherung_und_rueckweg(self):
        code, text = self.lauf('--ausfuehren')
        self.assertEqual(code, 0, text)
        d = json.loads(self.benutzer.read_text())
        self.assertEqual(sorted(z['login'] for z in d['zugaenge'].values()), ['bleibt'])
        self.assertEqual(list(d['szenarioeigentum']), ['legacy_hof/fremd'])
        self.assertEqual(self.benutzer.stat().st_mode & 0o777, 0o600)
        sz = self.daten / 'szenarien/legacy_hof'
        self.assertEqual(sorted(p.name for p in sz.iterdir()), ['fremd.json'])
        mat = self.daten / 'gemeinsam/materialien'
        self.assertEqual([p.name for p in mat.iterdir()], [mp.sha256('eigen:bleibt')])
        # Sicherung: vier Dateien, Prüfsummen = Ausgangsstand; Rückweg stellt ihn bytegleich her
        sicherung = Path(self.tmp.name) / 'sicherung'
        self.assertEqual(sicherung.stat().st_mode & 0o777, 0o700)
        zeilen = (sicherung / 'SICHERUNG.sha256').read_text().splitlines()
        self.assertEqual(len(zeilen), 4)
        for z in zeilen:
            summe, name, _, quelle = z.split(maxsplit=3)
            self.assertEqual(sha(sicherung / name), summe)
            self.assertEqual(self.vorher[str(Path(quelle).relative_to(self.tmp.name))], summe)
            Path(quelle).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sicherung / name, quelle)
        self.assertIn('Nachkontrolle', (sicherung / 'PROTOKOLL.txt').read_text())
        self.assertEqual({k: v for k, v in self.stand().items() if not k.startswith('sicherung')}, self.vorher)

    def test_massnahmen_aus_der_abnahme_gehen_mit_dem_testszenario(self):
        p = self.daten / 'szenarien/legacy_hof/abnahme_belag.json'
        p.write_text(json.dumps(dict(name='abnahme_belag', basis='legacy_hof', massnahmen=[
            {'typ': 'belag', 'materialbindungen': {'material': {'stand': {'wurzel': ts.MATERIAL[0]}}}}])))
        code, text = self.lauf()
        self.assertEqual(code, 0, text)
        self.assertIn('Maßnahmen: 1', text)
        self.assertEqual(self.lauf('--ausfuehren')[0], 0)
        self.assertFalse(p.exists())

    def test_zweiter_lauf_bricht_ab(self):
        self.assertEqual(self.lauf('--ausfuehren')[0], 0)
        code, text = self.lauf('--ausfuehren', '--sicherung', str(Path(self.tmp.name) / 'zweite'))
        self.assertEqual(code, 1)
        self.assertIn('ABBRUCH', text)

    def test_abweichungen_brechen_ohne_aenderung_ab(self):
        def andere_basis():
            (self.daten / 'szenarien/legacy_hof/neu.json').write_text(json.dumps(dict(
                name='neu', basis='anderes_projekt', massnahmen=[])))
        def laeufe():
            (self.jobs / 'kc_legacy_hof_abnahme_belag_1').mkdir()
        def fremder_verweis():
            d = json.loads(self.benutzer.read_text())
            d['szenarioeigentum']['legacy_hof/fremd']['ersteller'] = 'testzugang2'
            self.benutzer.write_text(json.dumps(d))
        def anderer_name():
            o = self.daten / 'gemeinsam/materialien' / mp.sha256(ts.MATERIAL[0]) / 'entwurf.json'
            o.write_text(json.dumps(dict(id=ts.MATERIAL[0], eintrag=dict(id=ts.MATERIAL[0], name='Echtes Material'))))
        def verwendet():
            (self.daten / 'szenarien/legacy_hof/fremd.json').write_text(json.dumps(dict(
                name='fremd', massnahmen=[{'materialbindungen': {'material': {'stand': {'wurzel': ts.MATERIAL[0]}}}}])))
        for erwartet, aendern in (('Name oder Basis', andere_basis), ('Läufe', laeufe), ('Verweise', fremder_verweis),
                                  ('Bibliothekseintrag', anderer_name), ('verweist auf das Material', verwendet)):
            with self.subTest(erwartet):
                self.setUp()                                            # frischer Bestand je Fall
                aendern()
                vorher = self.stand()
                code, text = self.lauf('--ausfuehren')
                self.assertEqual(code, 1, text)
                self.assertIn(erwartet, text)
                self.assertEqual(self.stand(), vorher)

if __name__ == '__main__':
    unittest.main()
