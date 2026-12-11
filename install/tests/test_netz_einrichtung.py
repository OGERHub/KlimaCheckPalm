"""Geführte Ablage/SSH ausschließlich mit künstlichen Verzeichnissen und Ersatzverbindungen."""
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(REPO/'install'))
import netzablage as n
import ssh_vertrauen as s
import assistent as a
import assistent_ui as ui


class Netzeinrichtung(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.daten=self.root/'daten'
        self.umgebung=self.root/'privat/umgebung.sh'
        self.plan=n.Ablageplan(dict(KC_DATEN=str(self.daten),KC_JOBS=str(self.daten/'JOBS'),
            KC_BATCHES=str(self.daten/'batches'),KC_PAKETE=str(self.daten/'pakete'),KC_SZENARIEN=str(self.daten/'szenarien')),
            'nas','speicher.example','/freigabe','192.0.2.10 192.0.2.20','webkonto','rechenkonto','1000','1000')
        for p in self.plan.wurzeln():
            Path(p).mkdir(parents=True,exist_ok=True)
        self.env=patch.dict(os.environ,{'KC_SPRACHE':'de'});self.env.start();self.addCleanup(self.env.stop)

    def findmnt(self,cmd,**kwargs):
        self.assertEqual(cmd[0],'findmnt')
        return subprocess.CompletedProcess(cmd,0,json.dumps({'filesystems':[{'source':'speicher.example:/freigabe','fstype':'nfs4','target':str(self.daten)}]}),'')

    def paar(self):
        kennung=n.probe(self.plan,'vorbereiten',laeufer=self.findmnt)
        n.probe(self.plan,'antworten',kennung,laeufer=self.findmnt)
        n.probe(self.plan,'web_abschluss',kennung,laeufer=self.findmnt)
        n.probe(self.plan,'rechner_abschluss',kennung,laeufer=self.findmnt)
        return kennung

    def test_anleitung_ist_rein_und_begrenzt_clients(self):
        text=self.plan.anleitung()
        self.assertIn('192.0.2.10(rw,sync,root_squash',text)
        self.assertIn('nfsvers=4,hard,_netdev,nosuid,nodev',text)
        self.assertIn('id prüfen',text)
        self.assertNotIn('no_root_squash',text)
        self.assertNotIn('nofail',text)
        self.assertFalse((self.daten/'.klimacheck-einrichtung').exists())
        from dataclasses import replace
        ipv6=replace(self.plan,clients='2001:db8::10').anleitung()
        self.assertIn('2001:db8::10(rw,sync,root_squash',ipv6)
        self.assertNotIn('[2001:db8::10]',ipv6)

    def test_ungueltige_planwerte(self):
        from dataclasses import replace
        for werte in [dict(server='host;uname'),dict(clients='*'),dict(clients='192.0.2.0/24'),dict(uid='0'),dict(konto_web='root'),dict(export='/a/../b')]:
            with self.subTest(werte=werte),self.assertRaises(ValueError):
                replace(self.plan,**werte).pruefen()
        with self.assertRaises(ValueError):
            replace(self.plan,pfade=self.plan.pfade|{'KC_JOBS':str(REPO/'JOBS')}).pruefen()

    def test_falsche_lokale_einbindung_wird_abgewiesen(self):
        def lokal(cmd,**kwargs):
            return subprocess.CompletedProcess(cmd,0,json.dumps({'filesystems':[{'source':'/dev/test','fstype':'ext4','target':'/'}]}),'')
        with self.assertRaises(ValueError):
            n.probe(self.plan,'vorbereiten',laeufer=lokal)
        self.assertFalse((self.daten/'.klimacheck-einrichtung').exists())

    def test_gegenprobe_schliesst_beide_richtungen_ohne_modelle_anzufassen(self):
        modell=self.daten/'unveraendertes_modell.json';modell.write_text('Bestand')
        kennung=self.paar()
        for root in self.plan.wurzeln():
            p=Path(root)/'.klimacheck-einrichtung'/kennung
            self.assertTrue((p/'bestaetigt.json').is_file())
            self.assertTrue((p/'rename.json').is_file())
            self.assertFalse((p/'rename.tmp').exists())
        self.assertEqual(modell.read_text(),'Bestand')

    def test_fremde_kennung_oder_anderer_plan_wird_abgewiesen(self):
        from dataclasses import replace
        kennung=n.probe(self.plan,'vorbereiten',laeufer=self.findmnt)
        with self.assertRaises(ValueError):
            n.probe(self.plan,'antworten','0'*32,laeufer=self.findmnt)
        with self.assertRaises(ValueError):
            n.probe(replace(self.plan,uid='1001'),'antworten',kennung,laeufer=self.findmnt)
        with self.assertRaises(FileExistsError):
            n.probe(self.plan,'antworten',kennung,laeufer=self.findmnt)
            n.probe(self.plan,'antworten',kennung,laeufer=self.findmnt)

    def test_lokaler_abschluss_ohne_partnerantwort_ist_gesperrt(self):
        kennung=n.probe(self.plan,'vorbereiten',laeufer=self.findmnt)
        with self.assertRaises(ValueError):
            n.probe(self.plan,'web_abschluss',kennung,laeufer=self.findmnt)

    def test_gespeicherte_grenze_verlangt_einbindung_plan_und_abschluss(self):
        n.schreiben(n.plandatei(self.umgebung),self.plan.dokument())
        with patch.object(n,'mount_befund',return_value={'source':'speicher.example:/freigabe','fstype':'nfs4','target':str(self.daten)}):
            with self.assertRaises(ValueError):
                n.installationsgrenze(self.umgebung,self.plan.pfade,'web')
            kennung=self.paar()
            n.schreiben(Path(str(self.umgebung)+'.ablage-pruefung.json'),dict(plan=self.plan.hash,aktion='web_abschluss',kennung=kennung))
            n.installationsgrenze(self.umgebung,self.plan.pfade,'web')
            with self.assertRaises(ValueError):
                n.installationsgrenze(self.umgebung,self.plan.pfade|{'KC_JOBS':'/anderer/pfad'},'web')
        with patch.object(n,'mount_befund',return_value={'source':'/dev/test','fstype':'ext4','target':'/'}):
            with self.assertRaises(ValueError):
                n.installationsgrenze(self.umgebung,self.plan.pfade,'web')

    def test_vorhandene_freigabe_erhaelt_keine_nfs_anleitung(self):
        from dataclasses import replace
        text=replace(self.plan,technik='vorhanden').anleitung()
        self.assertNotIn('/etc/fstab',text)
        self.assertNotIn('/etc/exports.d',text)

    def test_netzdialog_abbrechen_ohne_dateien(self):
        k=a.Kontext(umgebung=self.umgebung,overrides={'KC_ROLLE':'web','KC_DATEN':str(self.daten),'KC_DEV':str(self.root/'dev'),'KC_KERNE':'2'})
        class Fenster:
            def waehlen(self,*args):return None
            def zeigen(self,*args):pass
        ui.netzablage_dialog(k,Fenster())
        self.assertFalse(n.plandatei(self.umgebung).exists())

    def test_installationsfingerabdruck_bindet_ablageplan(self):
        k=a.Kontext(umgebung=self.umgebung,overrides={'KC_ROLLE':'web','KC_DATEN':str(self.daten),'KC_KERNE':'2'})
        vorher=a.plan_erzeugen(k).fingerabdruck
        n.schreiben(n.plandatei(self.umgebung),self.plan.dokument())
        self.assertNotEqual(a.plan_erzeugen(k).fingerabdruck,vorher)

    def test_gespeicherte_pfade_werden_beim_neustart_wieder_ausgewaehlt(self):
        n.schreiben(n.plandatei(self.umgebung),self.plan.dokument())
        k=a.Kontext(umgebung=self.umgebung,overrides={'KC_ROLLE':'web','KC_KERNE':'2'})
        for name,value in self.plan.pfade.items():
            self.assertEqual(k.werte[name],value)
        anders=a.Kontext(umgebung=self.umgebung,overrides={'KC_ROLLE':'web','KC_KERNE':'2','KC_JOBS':str(self.root/'andere_jobs')})
        self.assertEqual(anders.werte['KC_JOBS'],str(self.root/'andere_jobs'))

    def test_dialog_uebernimmt_geprueften_plan_und_startet_gegenprobe(self):
        n.schreiben(n.plandatei(self.umgebung),self.plan.dokument())
        k=a.Kontext(umgebung=self.umgebung,overrides={'KC_ROLLE':'web','KC_DATEN':str(self.daten),'KC_KERNE':'2'})
        class Fenster:
            def __init__(self):self.actions=iter(['anleitung','speichern','probe','vorbereiten','zurueck'])
            def waehlen(self,*args):return next(self.actions)
            def zeigen(self,*args):pass
            def eingabe(self,*args):return 'AUSFUEHREN'
        with patch.object(n,'mount_befund',return_value={'source':'speicher.example:/freigabe','fstype':'nfs4','target':str(self.daten)}):
            ui.netzablage_dialog(k,Fenster())
        self.assertEqual(k.werte['KC_JOBS'],self.plan.pfade['KC_JOBS'])
        self.assertFalse(self.umgebung.exists())
        stand=json.loads(Path(str(self.umgebung)+'.ablage-pruefung.json').read_text())
        self.assertEqual(stand['aktion'],'vorbereiten')


class SSHVertrauen(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        blob=b'\0\0\0\x0bssh-ed25519\0\0\0 '+bytes(range(32))
        self.pub='ssh-ed25519 '+base64.b64encode(blob).decode()
        self.plan=s.SSHPlan('kc-rechner','rechner.example','22','dienstkonto',str(self.root/'id_eigener_schluessel'),self.pub,s.fingerprint(self.pub))

    def test_sha256_gegen_openssh_mit_nur_oeffentlichem_schluessel(self):
        if not shutil.which('ssh-keygen'):
            self.skipTest('ssh-keygen nicht installiert')
        datei=self.root/'host.pub';datei.write_text(self.pub+'\n')
        r=subprocess.run(['ssh-keygen','-lf',str(datei),'-E','sha256'],capture_output=True,text=True,check=True)
        self.assertEqual(s.fingerprint(self.pub),r.stdout.split()[1])

    def test_falscher_hash_und_private_schluesseltexte_werden_abgewiesen(self):
        from dataclasses import replace
        for w in [dict(erwartet='SHA256:FALSCH'),dict(hostschluessel='-----BEGIN OPENSSH PRIVATE KEY-----'),dict(konto='root'),dict(host='host\nProxyCommand uname')]:
            with self.subTest(w=w),self.assertRaises(ValueError):
                replace(self.plan,**w).vorbereiten(self.root/'ssh')
        self.assertFalse((self.root/'ssh').exists())

    def test_vorbereitung_liest_und_erzeugt_keinen_privaten_schluessel(self):
        c=self.plan.vorbereiten(self.root/'ssh')
        self.assertFalse(Path(self.plan.schluessel).exists())
        self.assertIn('StrictHostKeyChecking yes',c.read_text())
        self.assertIn('BatchMode yes',c.read_text())
        self.assertIn('PreferredAuthentications publickey',c.read_text())
        self.assertEqual(c.stat().st_mode & 0o777,0o600)
        known=self.root/'ssh/kc-rechner.known_hosts'
        self.assertEqual(known.read_text(),'kc-rechner '+self.pub+'\n')
        self.plan.vorbereiten(self.root/'ssh')
        c.write_text('bestehende abweichende Datei')
        with self.assertRaises(ValueError):
            self.plan.vorbereiten(self.root/'ssh')
        self.assertEqual(c.read_text(),'bestehende abweichende Datei')

    def test_anmeldetest_nur_mit_ersatzprogramm_und_geprueftem_profil(self):
        calls=[]
        def ersatz(cmd,**kwargs):
            calls.append(cmd);return subprocess.CompletedProcess(cmd,0,'','')
        self.plan.vorbereiten(self.root/'ssh')
        self.assertTrue(self.plan.testen(self.root/'ssh',laeufer=ersatz)['ok'])
        self.assertEqual(calls[0][-2:],['kc-rechner','true'])
        (self.root/'ssh/kc-rechner.known_hosts').write_text('veraendert')
        with self.assertRaises(ValueError):
            self.plan.testen(self.root/'ssh',laeufer=ersatz)
        self.assertEqual(len(calls),1)

    def test_sprachfassungen_und_eindeutige_tunnelgrenze(self):
        with patch.dict(os.environ,{'KC_SPRACHE':'de'}):
            de=self.plan.anleitung(self.root/'ssh')
        with patch.dict(os.environ,{'KC_SPRACHE':'en'}):
            en=self.plan.anleitung(self.root/'ssh')
        self.assertNotEqual(de,en)
        self.assertIn('keine NFS-Tunnelung',de)
        self.assertIn('LOKALPORT',de)
        self.assertFalse((self.root/'ssh').exists())

    def test_ssh_dialog_bereitet_nur_geprueftes_profil_vor(self):
        umgebung=self.root/'privat/umgebung.sh'
        n.schreiben(Path(str(umgebung)+'.ssh-plan.json'),self.plan.dokument())
        k=a.Kontext(umgebung=umgebung,overrides={'KC_ROLLE':'web','KC_DATEN':str(self.root/'daten'),'KC_KERNE':'2'})
        class Fenster:
            def __init__(self):self.actions=iter(['vorbereiten','zurueck'])
            def waehlen(self,*args):return next(self.actions)
            def zeigen(self,*args):pass
            def eingabe(self,*args):return 'AUSFUEHREN'
        ui.ssh_dialog(k,Fenster())
        self.assertTrue((umgebung.parent/'ssh-klimacheck/kc-rechner.config').is_file())
        self.assertFalse(Path(self.plan.schluessel).exists())


if __name__=='__main__':unittest.main()
