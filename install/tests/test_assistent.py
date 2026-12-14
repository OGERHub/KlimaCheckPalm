"""Installationsverwaltung mit künstlichen Pfaden und ersetzter Installation."""
import contextlib
import io
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO/'install'))
import ablauf
import assistent as a
import assistent_ui as ui


class Assistent(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ort = Path(self.tmp.name)
        self.umgebung = self.ort/'privat/umgebung.sh'
        self.werte = dict(KC_UMGEBUNG=str(self.umgebung), KC_ROLLE='gesamt',
            KC_DATEN=str(self.ort/'daten'), KC_DEV=str(self.ort/'dev'),
            KC_VENV=str(self.ort/'venv'), KC_BENUTZER=str(self.ort/'privat/nutzer.json'),
            KC_KERNE='2', KC_HOST='127.0.0.1', KC_PORT='8012', KC_ABARBEITER='0')
        self.env = patch.dict(os.environ, {'KC_SPRACHE': 'de'})
        self.env.start()
        self.addCleanup(self.env.stop)

    def kontext(self, **kw):
        return a.Kontext(umgebung=self.umgebung, overrides=self.werte|kw)

    def schreiben(self, p, text='x'):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def test_rollen_reihenfolge_und_keine_rechteerhoehung(self):
        for rolle, erwartete in [('gesamt', ['systempakete','palm','parallel','meteo','klimacheck','adminpasswort','pruefung']),
                                  ('web',['vorpruefung','systempakete','palm_csd','klimacheck','adminpasswort','pruefung']),
                                  ('rechner',['vorpruefung','systempakete','palm','parallel','meteo','klimacheck','pruefung'])]:
            s = ablauf.installation(REPO, rolle)
            self.assertEqual([x.kennung for x in s], erwartete)
            self.assertIn('--installation', s[-1].befehl)
            for x in s:
                self.assertFalse(set(x.befehl) & {'sudo','su','pkexec','--ja'})
        for aktion in a.AKTIONEN:
            if aktion == 'installation':
                continue
            for s in a.plan_erzeugen(self.kontext(), aktion).schritte if aktion != 'palm_csd' and aktion != 'vorpruefung' else []:
                self.assertFalse(set(s.befehl) & {'sudo','su','pkexec','--ja','--installieren'})

    def test_nul_schnittstelle_ohne_shellauswertung(self):
        archiv = '/tmp/Archiv mit Leerzeichen $(nicht_ausfuehren).tar.gz'
        r = subprocess.run([sys.executable,str(REPO/'install/ablauf.py'), '--rolle','web','--archiv',archiv], capture_output=True, check=True)
        teile = iter(r.stdout.decode().strip('\0').split('\0'))
        schritte = []
        for name in teile:
            argc = int(next(teile))
            schritte.append((name, tuple(next(teile) for _ in range(argc))))
        self.assertIn(archiv, schritte[2][1])
        self.assertEqual([n for n,_ in schritte], ['vorpruefung','systempakete','palm_csd','klimacheck','adminpasswort',
                                                   'pruefung','ende'])     # Endmarke für installieren.sh

    def test_vorschau_fuehrt_keinen_shellcode_aus_und_zeigt_keine_geheimnisse(self):
        marker = self.ort/'unerlaubt'
        self.schreiben(self.umgebung, f'export KC_DATEN=$(touch {marker})\nexport KC_SITZUNG_SCHLUESSEL=GEHEIMNIS\nexport KC_ADMIN_PASSWORT_HASH=GEHEIMER_HASH\n')
        k = self.kontext()
        ausgabe = a.plan_text(a.plan_erzeugen(k))
        self.assertNotIn('GEHEIMNIS', ausgabe)
        self.assertNotIn('GEHEIMER_HASH', json.dumps(k.dokument()))
        self.assertFalse(marker.exists())
        self.assertEqual(k.probleme, [('KC_DATEN',1)])
        self.assertFalse(k.zustandsdatei.exists())
        k.pruefen()  # Expliziter öffentlicher Wert ersetzt den nicht ausgewerteten Ausdruck.

    def test_pfadvorgaben_paketliste_und_rollentrennung(self):
        k = self.kontext()
        self.assertEqual(k.werte['KC_JOBS'], str(self.ort/'dev/_palm_runs/JOBS'))
        self.assertIn('libnetcdf-mpi-dev', k.pakete)
        web = self.kontext(KC_ROLLE='web')
        self.assertEqual(web.werte['KC_JOBS'], str(self.ort/'daten/JOBS'))
        self.assertNotIn('gfortran', web.pakete)
        self.assertEqual(web.werte['KC_ABARBEITER'], '0')

    def test_geaenderte_datenwurzel_leitet_nur_nicht_explizite_pfade_neu_ab(self):
        self.schreiben(self.umgebung, f'export KC_ROLLE=web\nexport KC_DATEN={self.ort}/alt\nexport KC_JOBS={self.ort}/alt/JOBS\nexport KC_BATCHES={self.ort}/alt/batches\n')
        k = self.kontext(KC_ROLLE='web')
        self.assertEqual(k.werte['KC_JOBS'], str(self.ort/'daten/JOBS'))
        k.setzen('KC_JOBS', str(self.ort/'eigene_jobs'))
        k.setzen('KC_DATEN', str(self.ort/'neu'))
        self.assertEqual(k.werte['KC_JOBS'], str(self.ort/'eigene_jobs'))
        self.assertEqual(k.werte['KC_BATCHES'], str(self.ort/'neu/batches'))

    def test_ungueltige_konfiguration_und_bestehende_ziele(self):
        for name, wert in [('KC_PORT','0'),('KC_KERNE','0'),('KC_HOST','127.0.0.1\n'),('KC_DATEN', str(REPO/'daten')),('KC_DATEN',str(REPO.parent))]:
            with self.subTest(name=name,wert=wert), self.assertRaises(ValueError):
                self.kontext(**{name:wert}).pruefen()
        with self.assertRaises(ValueError):
            self.kontext(KC_HOST='0.0.0.0').pruefen()   # Schritt A: nur 127.0.0.1
        self.schreiben(self.umgebung,'export KC_ROLLE=web\n')
        with self.assertRaises(ValueError):
            self.kontext().pruefen()
        self.umgebung.unlink()
        ziel = self.ort/'sicherung.tar.gz'
        self.schreiben(ziel)
        with self.assertRaises(ValueError):
            a.plan_erzeugen(self.kontext(),'archiv',str(ziel)).pruefen()
        with self.assertRaises(ValueError):
            a.plan_erzeugen(self.kontext(),'archiv',str(self.ort/'daten/intern.tar.gz')).pruefen()
        (self.ort/'daten/0.2').mkdir(parents=True)
        with self.assertRaises(ValueError):
            a.plan_erzeugen(self.kontext(),'parallel_instanz',str(self.ort/'neu.sh')).pruefen()

    def test_plan_reproduzierbar_und_kein_fremder_befehl_aus_json(self):
        p = a.plan_erzeugen(self.kontext())
        d = p.dokument()
        d['schritte'] = [{'befehl':['beliebiger_fremdbefehl']}]
        neu = a.plan_erzeugen(a.Kontext.aus_dokument(d))
        self.assertEqual(neu.fingerabdruck, p.fingerabdruck)
        self.assertNotIn('beliebiger_fremdbefehl', a.plan_text(neu))
        neu.kontext.setzen('KC_PORT','9012')
        self.assertNotEqual(neu.fingerabdruck, p.fingerabdruck)

    def test_journal_sicherung_wiederaufnahme_und_erneute_lesepruefung(self):
        self.schreiben(self.umgebung, 'export KC_ADMIN_PASSWORT_HASH=GEHEIM\n')
        k = self.kontext()
        pruefen = ablauf.Schritt('pruefung',('probe',),'read',lesen=True)
        bauen = ablauf.Schritt('venv',('bauen',),'venv')
        fertig = ablauf.Schritt('dienst',('fertig',),'service_file')
        plan = a.Plan(k,[pruefen,bauen,fertig])
        spur = []
        def laeufer(s, env, repo, ausgabe):
            spur.append(s.kennung)
            if s.kennung == 'venv':
                self.schreiben(Path(k.werte['KC_VENV'])/'bin/python')
            ausgabe('Nur öffentliche Meldung')
            return 7 if s.kennung == 'dienst' and spur.count('dienst') == 1 else 0
        m = a.Manager(plan,laeufer=laeufer)
        self.assertEqual(m.ausfuehren(ausgabe=lambda z:None),7)
        self.assertEqual(m.datei.stat().st_mode & 0o777, 0o600)
        d = m.lesen()
        self.assertEqual(Path(d['sicherung']).read_text(),'export KC_ADMIN_PASSWORT_HASH=GEHEIM\n')
        self.assertEqual(Path(d['sicherung']).stat().st_mode & 0o777,0o600)
        # Sicherungsort mit 30-Tage-Frist (klimacheck_web/sicherungen.py), nicht mehr .vor-assistent-* daneben
        self.assertEqual(Path(d['sicherung']).parent.parent, self.umgebung.parent/'sicherungen')
        self.assertRegex(Path(d['sicherung']).parent.name, r'^\d{8}T\d{6}Z-assistent$')
        self.assertEqual([p.name for p in self.umgebung.parent.glob(self.umgebung.name+'.vor-*')], [])
        self.assertNotIn('GEHEIM',m.datei.read_text())
        self.assertEqual(m.ausfuehren(fortsetzen=True,ausgabe=lambda z:None),0)
        self.assertEqual(spur,['pruefung','venv','dienst','pruefung','dienst'])
        self.assertEqual(m.lesen()['status'],'abgeschlossen')
        self.assertTrue(list(m.datei.parent.glob('*.ausgabe.log')))
        with self.assertRaises(ValueError):
            geaendert = a.Plan(self.kontext(KC_PORT='9013'),plan.schritte)
            a.Manager(geaendert,laeufer=laeufer).ausfuehren(fortsetzen=True)

    def test_fehlender_baustein_wird_erneut_ausgefuehrt(self):
        k = self.kontext()
        spur = []
        plan = a.Plan(k,[ablauf.Schritt('venv',('probe',),'venv')])
        def run(s,env,repo,out):
            spur.append(s.kennung)
            self.schreiben(Path(k.werte['KC_VENV'])/'bin/python')
            return 0
        m = a.Manager(plan,laeufer=run)
        m.ausfuehren(ausgabe=lambda z:None)
        (Path(k.werte['KC_VENV'])/'bin/python').unlink()
        m.ausfuehren(fortsetzen=True,ausgabe=lambda z:None)
        self.assertEqual(spur,['venv','venv'])

    def test_exklusive_sperre_und_anhalten_ohne_ausfuehrung(self):
        p = a.plan_erzeugen(self.kontext())
        m = a.Manager(p,laeufer=lambda *args: self.fail('Darf nicht laufen'))
        with m.sperre():
            with self.assertRaises(ValueError):
                m.ausfuehren()
        self.assertEqual(m.ausfuehren(beenden=lambda:True),130)
        self.assertEqual(m.lesen()['status'],'angehalten')

    def test_realer_runner_nur_mit_harmloser_testausgabe(self):
        zeilen = []
        s = ablauf.Schritt('probe',(sys.executable,'-c','print("erste");print("zweite")'),'read')
        self.assertEqual(a.prozess(s,{},self.ort,zeilen.append),0)
        self.assertEqual([z for z in zeilen if z is not None],['erste','zweite'])

    def test_textoberflaeche_vorschau_und_beenden_ohne_schreiben(self):
        k = self.kontext()
        with patch('builtins.input',side_effect=['5','','13']), contextlib.redirect_stdout(io.StringIO()) as aus:
            self.assertEqual(ui.starten(k,textmodus=True),0)
        self.assertIn('Plan-SHA-256:',aus.getvalue())
        self.assertFalse(k.zustandsdatei.exists())

    def test_textoberflaeche_bestaetigung_erforderlich(self):
        k = self.kontext()
        with patch('builtins.input',side_effect=['6','','NEIN','13']), patch.object(a.Manager,'ausfuehren',side_effect=AssertionError('Keine Freigabe')), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.starten(k,textmodus=True),0)
        self.assertFalse(k.zustandsdatei.exists())

    def test_textoberflaeche_geaenderter_plan_sperrt_ausfuehrung(self):
        k = self.kontext()
        def eingabe(*args):
            k.setzen('KC_PORT','9011')
            return 'AUSFUEHREN'
        with patch.object(ui.Zeilenansicht,'waehlen',side_effect=['ausfuehren','ende']), \
             patch.object(ui.Zeilenansicht,'zeigen'), patch.object(ui.Zeilenansicht,'eingabe',side_effect=eingabe), \
             patch.object(a.Manager,'ausfuehren',side_effect=AssertionError('Plan wurde verändert')):
            self.assertEqual(ui.starten(k,textmodus=True),0)
        self.assertFalse(k.zustandsdatei.exists())

    def test_rauchtest_prueft_zuerst_palm_jobpfade(self):
        plan = a.plan_erzeugen(self.kontext(),'rauchtest')
        self.assertEqual(plan.schritte[0].befehl[-2], 'palm-pruefen')
        self.assertEqual(plan.schritte[0].befehl[-1], str(self.ort/'dev/_palm_runs/.palm.config.gfortran_parallel'))
        self.assertEqual(plan.schritte[-1].kennung,'rauchtest')

    def test_cli_de_en_vorschau_ohne_realbestand(self):
        for lang,titel in [('de','Installation verwalten'),('en','installation manager')]:
            args = ['--umgebung',str(self.umgebung),'--sprache',lang,'--plan']
            for name,wert in self.werte.items():
                args += ['--setzen',name+'='+wert]
            with contextlib.redirect_stdout(io.StringIO()) as aus:
                self.assertEqual(a.main(args),0)
            self.assertIn(titel,aus.getvalue())
        self.assertFalse(self.umgebung.exists())

    def test_terminal_oeffnen_und_beenden_ohne_aenderung(self):
        import fcntl
        import pty
        import select
        import struct
        import termios
        import time
        master, slave = pty.openpty()
        self.addCleanup(os.close, master)
        self.addCleanup(os.close, slave)
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack('HHHH', 30, 110, 0, 0))
        cmd = [sys.executable, str(REPO/'install/assistent.py'), '--umgebung',str(self.umgebung)]
        for name, wert in self.werte.items():
            cmd += ['--setzen', name+'='+wert]
        p = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave,
                             env=os.environ|{'TERM':'xterm','KC_SPRACHE':'de'})
        try:
            gesehen = b''
            ende = time.monotonic()+10
            while time.monotonic() < ende and b'Installation verwalten' not in gesehen:
                if select.select([master],[],[],0.1)[0]:
                    gesehen += os.read(master,65536)
                if p.poll() is not None:
                    break
            self.assertIn(b'Installation verwalten', gesehen)
            os.write(master,b'q')
            self.assertEqual(p.wait(timeout=5),0)
            self.assertFalse(self.umgebung.exists())
        finally:
            if p.poll() is None:
                p.terminate()
                p.wait(timeout=5)


if __name__ == '__main__':
    unittest.main()
