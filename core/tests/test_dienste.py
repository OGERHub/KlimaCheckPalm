"""Gemeinsame Dienststeuerung gegen Kommandoattrappen; keine echten Dienstaktionen."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]


class Dienststeuerung(unittest.TestCase):
    def aufruf(self, aktion, eingerichtet=True, unit_inaktiv=False, root=False, sudo_user=None):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp); log = d/'befehle.log'
            stub = '''#!/bin/bash
if [[ "${0##*/}" == id ]]; then
 if [[ "$1" == -un ]]; then echo testperson
 elif [[ $# == 1 ]]; then echo "$TEST_UID"
 elif [[ "$2" == root ]]; then echo 0
 else echo 1000; fi
 exit 0
fi
printf '%s %s\\n' "${0##*/}" "$*" >> "$TEST_DIENST_LOG"
case "${0##*/}" in
 systemctl)
  if [[ " $* " == *" is-active "* && "$TEST_UNIT_INAKTIV" == 1 ]]; then exit 3; fi
  if [[ " $* " == *" show "* ]]; then
   if [[ "$TEST_EINGERICHTET" == 1 ]]; then echo loaded; else echo not-found; fi
  fi ;;
 python3) cat > /dev/null ;;
esac
exit 0
'''
            for name in ('systemctl','sudo','python3','id','runuser'):
                p=d/name;p.write_text(stub);p.chmod(0o755)
            env={**os.environ,'PATH':str(d)+os.pathsep+os.environ['PATH'],
                 'TEST_DIENST_LOG':str(log),'TEST_EINGERICHTET':'1' if eingerichtet else '0',
                 'TEST_UNIT_INAKTIV':'1' if unit_inaktiv else '0','TEST_UID':'0' if root else '1000'}
            env.pop('SUDO_USER',None)
            if sudo_user is not None:env['SUDO_USER']=sudo_user
            args=aktion if isinstance(aktion,list) else [aktion]
            r=subprocess.run(['bash',str(REPO/'scripts/dienste.sh'),*args],env=env,
                             capture_output=True,text=True,timeout=5)
            return r, log.read_text().splitlines() if log.exists() else []

    def test_stop_bendet_erst_beide_watchdogs_dann_zieldienste(self):
        r, l=self.aufruf('stop');self.assertEqual(r.returncode,0,r.stderr)
        webwatch=l.index('systemctl --user stop klimacheck-web-watchdog.timer klimacheck-web-watchdog.service')
        tunnelwatch=l.index('sudo systemctl stop klimacheck-tunnel-watchdog.timer klimacheck-tunnel-watchdog.service')
        web=l.index('systemctl --user stop klimacheck-web.service')
        tunnel=l.index('sudo systemctl stop cloudflared.service')
        self.assertLess(max(webwatch,tunnelwatch),min(web,tunnel))
        self.assertFalse(any('pkill' in x or 'killall' in x or 'palm' in x.lower() for x in l))

    def test_start_und_neustart_mit_watchdogs(self):
        r,l=self.aufruf('start');self.assertEqual(r.returncode,0,r.stderr)
        self.assertLess(l.index('systemctl --user start klimacheck-web.service'),l.index('systemctl --user start klimacheck-web-watchdog.timer'))
        self.assertIn('sudo systemctl start cloudflared.service',l)
        self.assertIn('sudo systemctl start klimacheck-tunnel-watchdog.timer',l)
        r,l=self.aufruf('neustart');self.assertEqual(r.returncode,0,r.stderr)
        self.assertLess(l.index('sudo systemctl stop cloudflared.service'),l.index('systemctl --user start klimacheck-web.service'))

    def test_status_und_fehlende_einrichtung_veraendern_keine_einstellung(self):
        r,l=self.aufruf('status',False);self.assertEqual(r.returncode,0,r.stderr)
        self.assertFalse(any('sudo ' in x for x in l))
        r,l=self.aufruf('start',False);self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('Watchdog noch nicht eingerichtet',r.stdout)
        self.assertFalse(any('start klimacheck-' in x for x in l))

    def test_einrichtung_ist_nur_ausdruecklicher_unterbefehl(self):
        r,l=self.aufruf('einrichten');self.assertEqual(r.returncode,0,r.stderr)
        self.assertTrue(any('watchdog_einrichten.py' in x and '--installieren' in x for x in l))
        self.assertTrue(any('enable-linger' in x for x in l))
        r,l=self.aufruf('unbekannt');self.assertEqual(r.returncode,2)
        self.assertEqual(l,[])

    def test_installierte_unit_startet_keinen_zweiten_webserver(self):
        r,l=self.aufruf('start',True,True)
        self.assertNotEqual(r.returncode,0)
        self.assertIn('Hintergrundprozess läuft noch',r.stderr)
        self.assertNotIn('systemctl --user start klimacheck-web.service',l)

    def test_sudo_verwendet_originalnutzer_und_dessen_sitzungsbus(self):
        r,l=self.aufruf('einrichten',root=True,sudo_user='testperson')
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertEqual(len(l),1)
        self.assertIn('runuser -u testperson -- env XDG_RUNTIME_DIR=/run/user/1000',l[0])
        self.assertIn('DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1000/bus',l[0])
        self.assertTrue(l[0].endswith('scripts/dienste.sh einrichten'))

    def test_root_ohne_originalnutzer_braucht_explizites_ziel(self):
        r,l=self.aufruf('einrichten',root=True)
        self.assertEqual(r.returncode,2)
        self.assertIn('--nutzer kcbetrieb einrichten',r.stderr)
        self.assertEqual(l,[],'Ohne Ziel keine Dienst- oder Installationsaktion')
        r,l=self.aufruf(['--nutzer','testperson','einrichten'],root=True)
        self.assertEqual(r.returncode,0,r.stderr)
        self.assertIn('runuser -u testperson',l[0])

    def test_root_als_ziel_bleibt_verboten_und_normalnutzer_wird_explizit_weitergegeben(self):
        r,l=self.aufruf(['--nutzer','root','einrichten'],root=True)
        self.assertEqual(r.returncode,2)
        self.assertEqual(l,[])
        r,l=self.aufruf('einrichten')
        self.assertEqual(r.returncode,0,r.stderr)
        installer=next(x for x in l if 'watchdog_einrichten.py' in x)
        self.assertIn('--nutzer testperson --installieren',installer)
