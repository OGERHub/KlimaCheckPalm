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

    def test_datenordner_zuerst_sonst_abbruch_mit_befehlen(self):
        """Rolle gesamt: KC_DATEN vor dem ersten Schritt anlegen; geht das nicht, Abbruch mit sudo-Befehlen."""
        p = a.plan_erzeugen(self.kontext())
        a.Manager(p,laeufer=lambda *args: 0).ausfuehren(beenden=lambda:True)
        self.assertTrue((self.ort/'daten').is_dir())
        gesperrt = self.ort/'gesperrt'
        gesperrt.mkdir()
        gesperrt.chmod(0o500)
        self.addCleanup(gesperrt.chmod, 0o700)
        ziel = gesperrt/'klimacheck daten'
        p = a.plan_erzeugen(self.kontext(KC_DATEN=str(ziel)))
        with self.assertRaises(ValueError) as fehler:
            a.Manager(p,laeufer=lambda *args: self.fail('Darf nicht laufen')).ausfuehren()
        self.assertIn(f"sudo mkdir -p '{ziel}'", str(fehler.exception))
        self.assertIn("sudo chown ", str(fehler.exception))
        self.assertFalse(ziel.exists())
        p = a.plan_erzeugen(self.kontext(KC_ROLLE='web', KC_DATEN=str(ziel)))
        a.daten_zuerst(p)                                    # web: unverändert, kein Anlegen, kein Abbruch
        self.assertFalse(ziel.exists())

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
        # Zehn Grundeinstellungen, danach Plananzeige und vorhandene Ausführungsbestätigung.
        with patch('builtins.input',side_effect=['6', *([''] * 11), 'NEIN', '13']), patch.object(a.Manager,'ausfuehren',side_effect=AssertionError('Keine Freigabe')), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(ui.starten(k,textmodus=True),0)
        self.assertFalse(k.zustandsdatei.exists())

    def test_textoberflaeche_geaenderter_plan_sperrt_ausfuehrung(self):
        k = self.kontext()
        def eingabe(titel, vorgabe=''):
            if titel == a.T('confirm', token='AUSFUEHREN'):
                k.setzen('KC_PORT','9011')
                return 'AUSFUEHREN'
            return vorgabe
        with patch.object(ui.Zeilenansicht,'waehlen',side_effect=['ausfuehren','ende']), \
             patch.object(ui.Zeilenansicht,'zeigen'), patch.object(ui.Zeilenansicht,'eingabe',side_effect=eingabe), \
             patch.object(a.Manager,'ausfuehren',side_effect=AssertionError('Plan wurde verändert')):
            self.assertEqual(ui.starten(k,textmodus=True),0)
        self.assertFalse(k.zustandsdatei.exists())

    def test_grundeinstellungen_freier_datenpfad_und_rollenabhaengige_vorgaben(self):
        for rolle in ('gesamt', 'web', 'rechner'):
            with self.subTest(rolle=rolle):
                k = self.kontext(KC_ROLLE=rolle)
                ziel = str(self.ort / 'frei gewählte Ablage')
                fragen = []
                def antwort(titel):
                    fragen.append(titel)
                    return ziel if titel.startswith(a.T('field.data')+' [') else ''
                with patch('builtins.input', side_effect=antwort), contextlib.redirect_stdout(io.StringIO()):
                    self.assertTrue(ui.grundeinstellungen(k, ui.Zeilenansicht()))
                self.assertEqual(k.werte['KC_DATEN'], ziel)
                self.assertEqual(k.werte['KC_BATCHES'], ziel+'/batches')
                self.assertEqual(k.werte['KC_PAKETE'], ziel+'/pakete')
                self.assertEqual(k.werte['KC_SZENARIEN'], ziel+'/szenarien')
                self.assertEqual(k.werte['KC_KERNE'], '2')
                self.assertEqual(k.dienst, 'nein')
                texte = '\n'.join(fragen)
                self.assertEqual(a.T('field.cores')+' [' in texte, rolle != 'web')
                self.assertEqual(a.T('field.port')+' [' in texte, rolle != 'rechner')
                if rolle != 'gesamt':
                    self.assertEqual(k.werte['KC_JOBS'], ziel+'/JOBS')
                self.assertFalse(self.umgebung.exists())

    def test_grundeinstellungen_eof_startet_keine_installation(self):
        k = self.kontext()
        with patch.object(ui.Zeilenansicht, 'waehlen', side_effect=['ausfuehren', 'ende']), \
             patch('builtins.input', side_effect=EOFError), \
             patch.object(a.Manager, 'ausfuehren', side_effect=AssertionError('Abfrage abgebrochen')):
            self.assertEqual(ui.starten(k, textmodus=True), 0)
        self.assertFalse(self.umgebung.exists())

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


class PalmStufe(unittest.TestCase):
    """PALM-Übersetzung nach CPU-Stufe (creu 25.12.2026): Wahl nur bestätigt, Vorgabe extra, Rückweg ohne
    Neuübersetzung; der Dialog bietet nur Angebotenes und verlangt den Namen der Stufe."""
    setUp, kontext, schreiben = Assistent.setUp, Assistent.kontext, Assistent.schreiben

    def abfrage(self):
        sys.path.insert(0, str(REPO/'core'))
        from klimacheck_core import palm_stufe
        cpu = palm_stufe.cpu_lesen('processor : 0\nmodel name : Testprozessor\nflags : cx16 lahf_lm popcnt pni '
                                   'sse4_1 sse4_2 ssse3 avx avx2 bmi1 bmi2 f16c fma abm movbe xsave\n', ['cpu_core'], 'x86_64')
        return palm_stufe.abfrage(cpu, probe_fn=lambda c, o: (True, 'ok'))

    def test_pruefung_verlangt_bestaetigung(self):
        self.kontext(KC_PALM_STUFE='konservativ').pruefen()
        self.kontext(KC_PALM_STUFE='v3', KC_PALM_STUFE_BESTAETIGT='1').pruefen()
        for werte, text in (({'KC_PALM_STUFE': 'v3'}, 'nicht bestätigt'), ({'KC_PALM_STUFE': 'avx'}, 'unbekannt'),
                            ({'KC_PALM_STUFE_VORGABE': 'ja'}, '0 oder 1')):
            with self.subTest(werte=werte), self.assertRaises(ValueError) as e:
                self.kontext(**werte).pruefen()
            self.assertIn(text, str(e.exception))
        k = self.kontext(KC_PALM_STUFE='nativ', KC_PALM_STUFE_BESTAETIGT='1')
        env = k.umgebung_ausfuehren(self.ort/'log')
        self.assertEqual((env['KC_PALM_STUFE'], env['KC_PALM_STUFE_BESTAETIGT']), ('nativ', '1'))

    def test_dialog_bestaetigung_und_vorgabe(self):
        class Ui:
            def __init__(self, antworten):
                self.antworten, self.gezeigt, self.auswahl = list(antworten), [], []
            def zeigen(self, titel, text):
                self.gezeigt.append(text)
            def waehlen(self, titel, eintraege):
                self.auswahl.append([e[0] for e in eintraege])
                return self.antworten.pop(0)
            def eingabe(self, titel, vorgabe=''):
                return self.antworten.pop(0)
        k = self.kontext()
        u = Ui(['v3', 'falsch'])                                   # ohne richtige Bestätigung: konservativ bleibt
        ui.palm_stufe_dialog(k, u, self.abfrage)
        self.assertEqual(u.auswahl[0], ['konservativ', 'v2', 'v3', 'nativ'])   # v4 nicht angeboten
        self.assertIn('nicht angeboten: v4', u.gezeigt[0])
        self.assertTrue(any('älteren CPUs' in t and '-march=x86-64-v3' in t for t in u.gezeigt))
        self.assertNotIn('KC_PALM_STUFE', k.overrides)
        u = Ui(['nativ', 'nativ', '0'])
        ui.palm_stufe_dialog(k, u, self.abfrage)
        self.assertEqual((k.werte['KC_PALM_STUFE'], k.werte['KC_PALM_STUFE_BESTAETIGT'], k.werte['KC_PALM_STUFE_VORGABE']),
                         ('nativ', '1', '0'))
        k.pruefen()
        ui.palm_stufe_dialog(k, Ui(['konservativ']), self.abfrage)
        self.assertEqual((k.werte['KC_PALM_STUFE'], k.werte['KC_PALM_STUFE_VORGABE']), ('konservativ', '0'))

    def test_vorgabe_und_rueckweg_der_palmrun_optionen(self):
        import konfiguration
        arbeit = self.ort/'arbeit'
        basis = '-c gfortran_parallel -a "d3#" -X 8 -v -z'
        env = {'KC_PALM_ARBEIT': str(arbeit), 'KC_PALM_STUFE': 'nativ'}
        self.assertEqual(konfiguration.palm_stufe_optionen(basis, env), basis)                    # ohne Vorgabe
        with self.assertRaises(SystemExit):                                                       # nicht gebaut
            konfiguration.palm_stufe_optionen(basis, {**env, 'KC_PALM_STUFE_VORGABE': '1'})
        dep = arbeit/'MAKE_DEPOSITORY_gfortran_parallel_nativ'
        self.schreiben(dep/'palm')
        self.schreiben(arbeit/'MAKE_DEPOSITORY_gfortran_parallel_nativ.stufe.json', '{}')
        neu = konfiguration.palm_stufe_optionen(basis, {**env, 'KC_PALM_STUFE_VORGABE': '1'})
        self.assertEqual(shlex.split(neu)[:2], ['-c', 'gfortran_parallel_nativ'])
        self.assertEqual(shlex.split(konfiguration.palm_stufe_optionen(neu, {**env, 'KC_PALM_STUFE_VORGABE': '0'})),
                         shlex.split(basis))
        instanz = '-c gfortran_parallel_0_2 -X 8'                                                  # andere Konfiguration
        self.assertEqual(konfiguration.palm_stufe_optionen(instanz, {**env, 'KC_PALM_STUFE_VORGABE': '0'}), instanz)
