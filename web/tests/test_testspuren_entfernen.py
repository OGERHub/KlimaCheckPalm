"""scripts/betrieb_testspuren_entfernen.py gegen künstlichen Bestand (temporäre Ordner, keine Betriebsdaten).

Das Skript ermittelt die Spuren selbst aus den Testzugängen; der Bestand hier enthält deshalb auch Spuren, die eine
feste Liste nicht kennt (Szenario von testzugang2, Material mit autor testzugang2, Revision neben dem Entwurf)."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('testspuren', REPO / 'scripts/betrieb_testspuren_entfernen.py')
ts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ts)
from klimacheck_core import materialprofile as mp  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

TEST = 'eigen:b6a02e2909314b729d518084e437b542'
ZWEIT = 'eigen:zweit'
BLEIBT = 'eigen:bleibt'


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Testspuren(unittest.TestCase):
    def setUp(self):
        # Abschottung: KC_* der aufrufenden Umgebung (z. B. KC_DATEN, KC_SZENARIEN des Betriebs) gelten hier nie.
        umgebung = mock.patch.dict(os.environ, {k: v for k, v in os.environ.items() if not k.startswith('KC_')}, clear=True)
        umgebung.start()
        self.addCleanup(umgebung.stop)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        r = Path(self.tmp.name)
        self.benutzer, self.daten, self.jobs = r / 'konfig/benutzer_profile.json', r / 'daten', r / 'jobs'
        self.benutzer.parent.mkdir()
        self.jobs.mkdir()
        d = za.leer()
        d['projekte']['legacy_hof'] = {**za.projekt_neu(), 'geteilt_mit': 'alle', 'geteilte_laeufe': []}
        for login in ('testzugang1', 'testzugang2', 'bleibt'):
            d['zugaenge'][login] = za.zugang_neu(login, 'Kuenstlich-' + login + '-1!', 'unterricht')
        eigen = lambda login: dict(ersteller_id=d['zugaenge'][login]['id'], ersteller=login, kopie_von='ist',
                                   erstellt='2026-12-12T23:34:01+00:00', archiviert=False, typ='test', tags=['test'])
        d['szenarioeigentum'] = {'legacy_hof/neu': eigen('testzugang1'), 'legacy_hof/abnahme_belag': eigen('testzugang1'),
                                 'legacy_hof/zweit': eigen('testzugang2'), 'legacy_hof/fremd': eigen('bleibt')}
        self.benutzer.write_text(json.dumps(za.pruefe(d), ensure_ascii=False, indent=2) + '\n')
        self.benutzer.chmod(0o600)
        for name in ('neu', 'abnahme_belag', 'zweit', 'fremd'):
            self.szenario(name)
        self.material(TEST, ts.MATERIALNAME, 'testzugang1', revision=True)
        self.material(ZWEIT, 'Basalt Probe', 'testzugang2')
        self.material(BLEIBT, 'Bleibt', 'bleibt')
        self.vorher = self.stand()

    def szenario(self, name, massnahmen=()):
        p = self.daten / 'szenarien/legacy_hof' / f'{name}.json'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(dict(name=name, basis='legacy_hof', kopie_von='ist', massnahmen=list(massnahmen))))
        return p

    def material(self, ident, name, autor, revision=False):
        o = self.daten / 'gemeinsam/materialien' / mp.sha256(ident)
        o.mkdir(parents=True, exist_ok=True)
        (o / 'entwurf.json').write_text(json.dumps(dict(id=ident, version=1, autor=autor, begruendung='Test',
                                                        eintrag=dict(id=ident, name=name)), ensure_ascii=False))
        if revision:
            (o / ('a' * 64 + '.json')).write_text(json.dumps(dict(id=ident, revision='a' * 64)))
        return o

    def bindung(self, ident):
        return [{'typ': 'belag', 'materialbindungen': {'material': {'stand': {'wurzel': ident}}}}]

    def stand(self):
        return {str(p.relative_to(self.tmp.name)): sha(p) for p in sorted(Path(self.tmp.name).rglob('*')) if p.is_file()}

    def lauf(self, *extra):
        aus, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(err):
            code = ts.main(['--benutzer', str(self.benutzer), '--daten', str(self.daten), '--jobs', str(self.jobs),
                            '--sicherung', str(Path(self.tmp.name) / 'sicherung'), *extra])
        return code, aus.getvalue() + err.getvalue()

    def test_trockenlauf_ermittelt_spuren_und_aendert_nichts(self):
        code, text = self.lauf()
        self.assertEqual(code, 0, text)
        self.assertIn('Trockenlauf', text)
        for erwartet in ('legacy_hof/neu', 'legacy_hof/abnahme_belag', 'legacy_hof/zweit', TEST, ZWEIT):
            self.assertIn(erwartet, text)
        self.assertNotIn('legacy_hof/fremd', text)
        self.assertNotIn(BLEIBT, text)
        self.assertEqual(self.stand(), self.vorher)

    def test_entfernt_genau_die_spuren_mit_sicherung_und_rueckweg(self):
        code, text = self.lauf('--ausfuehren')
        self.assertEqual(code, 0, text)
        d = json.loads(self.benutzer.read_text())
        self.assertEqual(sorted(z['login'] for z in d['zugaenge'].values()), ['bleibt'])
        self.assertEqual(list(d['szenarioeigentum']), ['legacy_hof/fremd'])
        self.assertEqual(self.benutzer.stat().st_mode & 0o777, 0o600)
        sz = self.daten / 'szenarien/legacy_hof'
        self.assertEqual(sorted(p.name for p in sz.iterdir()), ['fremd.json'])
        mat = self.daten / 'gemeinsam/materialien'
        self.assertEqual([p.name for p in mat.iterdir()], [mp.sha256(BLEIBT)])
        # Sicherung: Zugangsdatei, 3 Szenarien, 3 Bibliotheksdateien; Prüfsummen = Ausgangsstand; Rückweg bytegleich
        sicherung = Path(self.tmp.name) / 'sicherung'
        self.assertEqual(sicherung.stat().st_mode & 0o777, 0o700)
        zeilen = (sicherung / 'SICHERUNG.sha256').read_text().splitlines()
        self.assertEqual(len(zeilen), 7)
        for z in zeilen:
            summe, name, _, quelle = z.split(maxsplit=3)
            self.assertEqual(sha(sicherung / name), summe)
            self.assertEqual(self.vorher[str(Path(quelle).relative_to(self.tmp.name))], summe)
            Path(quelle).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(sicherung / name, quelle)
        self.assertIn('Nachkontrolle', (sicherung / 'PROTOKOLL.txt').read_text())
        self.assertEqual({k: v for k, v in self.stand().items() if not k.startswith('sicherung')}, self.vorher)

    def test_massnahmen_gehen_mit_dem_testszenario(self):
        p = self.szenario('abnahme_belag', self.bindung(TEST))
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
        def laufordnung():
            d = json.loads(self.benutzer.read_text())
            d['laufordnung'] = {'kc_legacy_hof_zweit_v0_2_0_1': {**d['szenarioeigentum']['legacy_hof/zweit'],
                                                                'freigegeben': False}}
            self.benutzer.write_text(json.dumps(d))
        def jobordner():
            (self.jobs / 'kc_legacy_hof_zweit_ofl_v0_2_0_1').mkdir()
        def jobordner_neuer_name():                                    # mit Wetter und Tag (creu 28.12.2026)
            (self.jobs / 'kc_legacy_hof_zweit_ofl_try2045_sommer_20450710_v0_2_0_1').mkdir()
        def andere_basis():
            (self.daten / 'szenarien/legacy_hof/neu.json').write_text(json.dumps(dict(
                name='neu', basis='anderes_projekt', massnahmen=[])))
        def fremder_verweis():
            d = json.loads(self.benutzer.read_text())
            d['szenarioeigentum']['legacy_hof/fremd']['ersteller'] = 'testzugang2'
            self.benutzer.write_text(json.dumps(d))
        def szenario_aussen():
            self.szenario('fremd', self.bindung(ZWEIT))
        def bibliothek_aussen():
            o = self.material(BLEIBT, 'Bleibt', 'bleibt')
            (o / 'entwurf.json').write_text(json.dumps(dict(id=BLEIBT, autor='bleibt', eintrag=dict(
                id=BLEIBT, name='Bleibt', referenzen={'bodenprofil': TEST}))))
        def fremdes_im_ordner():
            (self.daten / 'gemeinsam/materialien' / mp.sha256(ZWEIT) / 'notiz.txt').write_text('x')
        for erwartet, aendern in (('gehören Läufe', laufordnung), ('Läufe zum Szenario', jobordner),
                                  ('Läufe zum Szenario', jobordner_neuer_name),
                                  ('Name oder Basis', andere_basis), ('Weitere Verweise', fremder_verweis),
                                  ('außerhalb der Testspuren verwendet', szenario_aussen),
                                  ('Anderer Bibliothekseintrag verwendet', bibliothek_aussen),
                                  ('enthält Fremdes', fremdes_im_ordner)):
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
