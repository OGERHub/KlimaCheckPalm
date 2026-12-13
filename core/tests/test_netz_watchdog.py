"""Watchdog gegen künstliche HTTP-Antworten und Betriebsereignisse, keine echten Neustarts."""
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

REPO = Path(__file__).resolve().parents[2]


def laden(name, datei):
    s = importlib.util.spec_from_file_location(name, datei)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


w = laden('netz_watchdog_test', REPO / 'scripts/netz_watchdog.py')
i = laden('watchdog_einrichten_test', REPO / 'install/watchdog_einrichten.py')


def proben():
    return {'lokal': {'http': 200, 'anwendung': True},
            'oeffentlich': {'http': 200, 'anwendung': True},
            'internet': {'http': 200}, 'bereit': {'http': 200, 'verbindungen': 4},
            'metriken': {'http': 200, 'anfragen': 100}}


class Watchdog(unittest.TestCase):
    def test_fehlerstellen_trennen_und_keine_neustarts_bei_netz_oder_sperre(self):
        p = proben()
        p['bereit'] = {'http': 503, 'verbindungen': 0}
        self.assertEqual(w.einordnen('tunnel', p, {}), ('oeffentlich_erreichbar', None),
                         'Erfolgreicher öffentlicher Abruf widerlegt einen vollständigen Ausfall')
        for code in (301, 302, 303, 307, 308, 401, 403, 404, 429):
            p['oeffentlich'] = {'http': code}
            self.assertEqual(w.einordnen('tunnel', p, {})[1], None, code)
        p['oeffentlich'] = {'http': 0}
        self.assertEqual(w.einordnen('tunnel', p, {}), ('tunnel_ohne_verbindung', 'tunnel'))
        p['internet'] = {'http': 0}
        self.assertEqual(w.einordnen('tunnel', p, {}), ('netz_oder_dns_gestoert', None))
        p['lokal'] = {'http': 0}
        self.assertEqual(w.einordnen('web', p, {}), ('webserver_unerreichbar', 'web'))
        self.assertEqual(w.einordnen('web', p, {'io_full_avg10': 30}), ('rechner_stark_belastet', None))

    def test_last_bei_genuegend_ram_und_hohem_load_nicht_automatisch_ueberlast(self):
        self.assertFalse(w.hohe_last({'load1': 19, 'logische_cpus': 32,
                                    'ram_gesamt': 96, 'ram_verfuegbar': 52}))
        for daten in ({'cpu_some_avg10': 60}, {'memory_full_avg10': 8},
                      {'ram_gesamt': 100, 'ram_verfuegbar': 10}):
            self.assertTrue(w.hohe_last(daten))

    def test_fehlerfolge_abkuehlung_budget_uhrsprung_und_messluecke(self):
        d = {}
        for t in (1000, 1060):
            d, faellig = w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', t)
            self.assertFalse(faellig)
        d, faellig = w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', 1120)
        self.assertTrue(faellig)
        d.update(letzter_versuch=1120, neustartversuche=[1120])
        self.assertFalse(w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', 1180)[1])
        d, _ = w.fortschreiben(d, 'oeffentlich_erreichbar', None, 1240)
        self.assertEqual(d['neustartversuche'], [1120], 'Erholung darf das Stundenbudget nicht löschen')
        d.update(zustand='tunnel_ohne_verbindung', folge=3, zeit_s=2500,
                 letzter_versuch=1500, neustartversuche=[1000, 1200, 1500])
        self.assertFalse(w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', 2560)[1])
        self.assertEqual(w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', 2800)[0]['folge'], 1)
        self.assertEqual(w.fortschreiben(d, 'tunnel_ohne_verbindung', 'tunnel', 2000)[0]['folge'], 1)

    def test_nur_feste_dienstziele_und_begrenzte_befehlsdauer(self):
        with mock.patch.object(w.subprocess, 'run', return_value=mock.Mock(returncode=0)) as r:
            self.assertTrue(w.neustart('web')['erfolgreich'])
            self.assertEqual(r.call_args.args[0], ['/usr/bin/systemctl', '--user', 'restart', 'klimacheck-web.service'])
            self.assertEqual(r.call_args.kwargs['timeout'], 30)
            w.neustart('tunnel')
            self.assertEqual(r.call_args.args[0], ['/usr/bin/systemctl', 'restart', 'cloudflared.service'])

    def test_dns_haenger_durch_elternzeitlimit_begrenzt(self):
        with mock.patch.object(w.subprocess, 'run', side_effect=subprocess.TimeoutExpired('probe', 5)):
            self.assertEqual(w.abruf(w.INTERNET)['fehler'], 'Zeitlimit')

    def test_metriken_und_antworten_enthalten_keine_antwortkoerper(self):
        class Antwort(io.BytesIO):
            code = 200
        with mock.patch.object(w.urllib.request, 'build_opener') as o:
            o.return_value.open.return_value = Antwort(b'cloudflared_tunnel_ha_connections 4\ncloudflared_tunnel_total_requests 82\n')
            d = w.pruefabruf(w.METRIKEN)
            self.assertEqual(d['anfragen'], 82)
            self.assertEqual(d['verbindungen'], 4)
            self.assertNotIn('body', d)
        with mock.patch.object(w.urllib.request, 'build_opener') as o:
            o.return_value.open.return_value = Antwort(b'{"admin":false,"secret":"NICHT PROTOKOLLIEREN"}')
            d = w.pruefabruf(w.LOKAL)
            self.assertTrue(d['anwendung'])
            self.assertNotIn('NICHT PROTOKOLLIEREN', json.dumps(d))

    def test_oeffentlich_ueber_sprachkatalog(self):
        """Härtung 13.12.2026: öffentlich /api/sprache/de statt /api/admin/session (Vorbereitung einer
        Cloudflare-Access-Regel vor /admin und /api/admin/*); lokal bleibt /api/admin/session."""
        import gzip
        self.assertTrue(w.OEFFENTLICH.endswith('/api/sprache/de'))
        self.assertTrue(w.LOKAL.endswith('/api/admin/session'))

        class Antwort(io.BytesIO):
            code = 200
            headers = {}
        katalog = b'{"sprache":"de","sprachen":{"de":"Deutsch"},"texte":{"x":"' + b'y' * 400000 + b'"}}'
        for koerper, kodierung, erwartet in (
                (katalog, None, True),
                (gzip.compress(katalog), 'gzip', True),
                (b'<!doctype html><title>Cloudflare Access</title>', None, False),   # Anmeldeseite einer Sperre
                (b'{"sprache":"en"}', None, False),
                (b'{"admin":false}', None, False)):
            with self.subTest(kodierung=kodierung, anfang=koerper[:20]), \
                    mock.patch.object(w.urllib.request, 'build_opener') as o:
                a = Antwort(koerper)
                a.headers = {'Content-Encoding': kodierung} if kodierung else {}
                o.return_value.open.return_value = a
                d = w.pruefabruf(w.OEFFENTLICH)
                self.assertIs(d['anwendung'], erwartet)
                self.assertNotIn('y' * 20, json.dumps(d))
                anfrage = o.return_value.open.call_args[0][0]
                self.assertEqual(anfrage.get_header('Accept-encoding'), 'gzip')

    def test_beobachten_ohne_aktion_und_versuch_vor_neustart_persistiert(self):
        with tempfile.TemporaryDirectory() as tmp:
            datei = Path(tmp) / 'status.json'
            p = proben(); p['oeffentlich'] = {'http': 0}; p['bereit'] = {'http': 503, 'verbindungen': 0}
            urls = {w.LOKAL: 'lokal', w.BEREIT: 'bereit', w.METRIKEN: 'metriken',
                    w.INTERNET: 'internet', w.OEFFENTLICH: 'oeffentlich'}
            with mock.patch.object(w, 'abruf', side_effect=lambda u: p[urls[u]]), \
                 mock.patch.object(w, 'lastbild', return_value={}), \
                 mock.patch.object(w, 'neustart') as start, \
                 mock.patch.object(w.time, 'time', side_effect=[1000, 1060, 1120, 1180]), \
                 mock.patch('sys.stdout', new_callable=io.StringIO):
                for _ in range(3):
                    w.pruefen('tunnel', datei)
                start.assert_not_called()
                def neustart(_):
                    self.assertEqual(json.loads(datei.read_text())['neustartversuche'], [1180])
                    return {'erfolgreich': True}
                start.side_effect = neustart
                w.pruefen('tunnel', datei, anwenden=True)
                start.assert_called_once_with('tunnel')
                self.assertEqual(datei.stat().st_mode & 0o777, 0o600)

    def test_defekter_zustand_und_schreibfehler_verhindern_neustart(self):
        with tempfile.TemporaryDirectory() as tmp:
            datei = Path(tmp) / 'status.json'; datei.write_text('kaputt')
            with mock.patch.object(w, 'neustart') as start:
                with self.assertRaises(ValueError):
                    w.pruefen('tunnel', datei, anwenden=True)
                start.assert_not_called()
            datei.write_text('{"vorher":"erhalten"}')
            with mock.patch.object(w.os, 'replace', side_effect=OSError('Platte voll')):
                with self.assertRaises(OSError):
                    w.speichern(datei, {'neu': True})
            self.assertEqual(json.loads(datei.read_text()), {'vorher': 'erhalten'})
            self.assertEqual(sorted(p.name for p in datei.parent.iterdir()), ['status.json', 'status.lock'])

    def test_einrichtung_ohne_geheimnisse_und_ohne_palmmitsignale(self):
        d = i.paket(Path('/home/test/Projekt mit Leerzeichen'), Path('/home/test'))
        u = d['/home/test/.config/systemd/user/klimacheck-web.service'].decode()
        self.assertIn('KillMode=process', u)
        self.assertIn('WorkingDirectory=/home/test/Projekt mit Leerzeichen/web\n', u)
        self.assertIn('"/home/test/Projekt mit Leerzeichen/web/starten.sh"', u)
        self.assertIn('Restart=on-failure', u)
        self.assertNotIn('KC_ADMIN_PASSWORT', u)
        self.assertNotIn(str(REPO), d['/etc/systemd/system/klimacheck-tunnel-watchdog.service'].decode())
        self.assertEqual(len(d), 6)
        with self.assertRaises(ValueError):
            i.literal('pfad\nExecStart=/bin/false')
