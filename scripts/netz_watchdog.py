#!/usr/bin/env python3
"""Erreichbarkeit messen, Fehler trennen und begrenzt nur Web-/Tunneldienst neu starten.

Standard ist ausschließlich Beobachtung. Keine Tokens, Modellfelder oder PALM-Signale.
Jeder Netzwerkabruf läuft in einem zeitlich begrenzten Kindprozess, auch bei DNS-Hängern.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import fcntl
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import zlib
import urllib.error
import urllib.parse
import urllib.request

SKRIPT = Path(__file__).resolve()
LOKAL = 'http://127.0.0.1:8008/api/admin/session'
METRIKEN = 'http://127.0.0.1:20241/metrics'
BEREIT = 'http://127.0.0.1:20241/ready'
INTERNET = 'https://www.cloudflare.com/cdn-cgi/trace'
# Öffentlich der Sprachkatalog statt /api/admin/session (Härtung 13.12.2026): ohne Anmeldung erreichbar und nicht
# unter /admin bzw. /api/admin/*, die eine Cloudflare-Access-Regel sperren kann. Nur der Anfang wird gelesen
# (komprimiert angefordert); der Katalog ist sonst rund 370 KB groß.
OEFFENTLICH = 'https://palm.spatialmodeling.org/api/sprache/de'
KATALOGANFANG = b'{"sprache":"de",'


def pruefabruf(url):
    """Nur HTTP-Status, technische Kennzahlen und Dauer; keine Anmelde-/Nutzerdaten."""
    beginn = time.monotonic()
    try:
        # Keine Proxy-/Netrc-Zugangsdaten und keine Redirects auf fremde Anmeldeseiten.
        class KeinRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **kw):
                return None
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), KeinRedirect())
        anfrage = urllib.request.Request(url, headers={
            'User-Agent': 'KlimaCheck-Watchdog/1.0', 'Cache-Control': 'no-cache', 'Accept-Encoding': 'gzip'})
        try:
            antwort = opener.open(anfrage, timeout=3)
        except urllib.error.HTTPError as e:
            antwort = e
        with antwort as r:
            pfad = urllib.parse.urlsplit(url).path
            roh = r.read(4096 if pfad == '/api/sprache/de' else 256 * 1024)
            if (getattr(r, 'headers', None) or {}).get('Content-Encoding') == 'gzip':
                try:
                    roh = zlib.decompressobj(16 + zlib.MAX_WBITS).decompress(roh, 256 * 1024)
                except zlib.error:
                    roh = b''
            daten = roh.decode('utf-8', errors='replace')
            aus = {'http': r.code}
            if pfad == '/api/sprache/de':
                aus['anwendung'] = roh.startswith(KATALOGANFANG)
            elif pfad == '/api/admin/session':
                try:
                    d = json.loads(daten)
                    aus['anwendung'] = isinstance(d, dict) and type(d.get('admin')) is bool
                except ValueError:
                    aus['anwendung'] = False
            elif url == BEREIT:
                try:
                    n = json.loads(daten).get('readyConnections')
                    if type(n) is int and n >= 0:
                        aus['verbindungen'] = n
                except (ValueError, AttributeError):
                    pass
            elif url == METRIKEN:
                for name, ziel in (('cloudflared_tunnel_ha_connections', 'verbindungen'),
                                   ('cloudflared_tunnel_total_requests', 'anfragen'),
                                   ('cloudflared_tunnel_request_errors', 'anfragefehler')):
                    for zeile in daten.splitlines():
                        if zeile.startswith(name + ' '):
                            try:
                                n = float(zeile.rsplit(' ', 1)[1])
                                if math.isfinite(n) and n >= 0:
                                    aus[ziel] = n
                            except ValueError:
                                pass
            return {**aus, 'dauer_s': round(time.monotonic() - beginn, 3)}
    except (OSError, ValueError) as e:
        return {'http': 0, 'fehler': type(e).__name__, 'dauer_s': round(time.monotonic() - beginn, 3)}


def abruf(url, timeout=5):
    """Die Elternseite begrenzt auch eine im Resolver festhängende Kindanfrage."""
    try:
        r = subprocess.run([sys.executable, str(SKRIPT), '--probe', url],
                           capture_output=True, text=True, timeout=timeout, check=False)
        d = json.loads(r.stdout)
        if r.returncode or not isinstance(d, dict) or type(d.get('http')) is not int:
            raise ValueError('Probe fehlgeschlagen')
        return d
    except subprocess.TimeoutExpired:
        return {'http': 0, 'fehler': 'Zeitlimit', 'dauer_s': timeout}
    except (ValueError, OSError):
        return {'http': 0, 'fehler': 'PruefungFehlgeschlagen'}


def lastbild(proc=Path('/proc')):
    """Momentaufnahme, keine rückwirkende Aussage über einen früheren Netzausfall."""
    aus = {}
    try:
        aus['load1'], aus['load5'] = map(float, (proc / 'loadavg').read_text().split()[:2])
        aus['logische_cpus'] = os.cpu_count()
        mem = {l.split(':')[0]: int(l.split()[1]) * 1024 for l in (proc / 'meminfo').read_text().splitlines()
               if l.startswith(('MemTotal:', 'MemAvailable:'))}
        aus['ram_gesamt'] = mem['MemTotal']
        aus['ram_verfuegbar'] = mem['MemAvailable']
    except (OSError, ValueError, KeyError):
        aus['lastmessung_unvollstaendig'] = True
    for art in ('cpu', 'memory', 'io'):
        try:
            for l in (proc / 'pressure' / art).read_text().splitlines():
                t = l.split()
                aus[art + '_' + t[0] + '_avg10'] = float(dict(x.split('=') for x in t[1:])['avg10'])
        except (OSError, ValueError, KeyError):
            pass
    return aus


def hohe_last(b):
    # Betriebliche Annahmen, keine empirisch bestimmten Grenzwerte.
    return (b.get('cpu_some_avg10', 0) >= 50 or b.get('memory_full_avg10', 0) >= 5
            or b.get('io_full_avg10', 0) >= 20
            or b.get('ram_verfuegbar', math.inf) < b.get('ram_gesamt', 0) / 5)


def gesund(p):
    return p.get('http') == 200 and p.get('anwendung') is True


def einordnen(rolle, proben, last):
    if not gesund(proben['lokal']):
        return ('rechner_stark_belastet', None) if hohe_last(last) else ('webserver_unerreichbar', 'web')
    if rolle == 'web':
        return 'lokal_erreichbar', None
    o = proben['oeffentlich']
    if gesund(o):
        return 'oeffentlich_erreichbar', None
    if o.get('http') in (301, 302, 303, 307, 308, 401, 403, 404, 429):
        return 'zugriff_oder_sicherheitsregel', None
    if hohe_last(last):
        return 'rechner_stark_belastet', None
    if proben['internet'].get('http') != 200:
        return 'netz_oder_dns_gestoert', None
    if proben['bereit'].get('verbindungen', 0) == 0:
        return 'tunnel_ohne_verbindung', 'tunnel'
    return 'oeffentlicher_pfad_gestoert', 'tunnel'


def fortschreiben(alt, zustand, ziel, jetzt, *, schwelle=3, pause=900, maximum=3):
    """Nur gleiche aufeinanderfolgende Fehler; Stundenbudget bleibt bei Erholung bestehen."""
    if not math.isfinite(jetzt):
        raise ValueError('Ungültige Uhrzeit')
    d = dict(alt)
    historie = [x for x in d.get('neustartversuche', []) if jetzt - 3600 < x <= jetzt]
    # Uhrkorrektur oder große Messlücke: keine vermeintlich aufeinanderfolgenden Fehler.
    vorher = d.get('zeit_s', jetzt)
    folge = d.get('folge', 0) if 0 <= jetzt - vorher <= 180 and d.get('zustand') == zustand else 0
    folge = folge + 1 if ziel else 0
    letzte = d.get('letzter_versuch')
    faellig = (bool(ziel) and folge >= schwelle and len(historie) < maximum
               and (letzte is None or jetzt - letzte >= pause))
    d.update(zeit_s=jetzt, zustand=zustand, folge=folge, neustartversuche=historie)
    return d, faellig


def neustart(rolle):
    # Feste Ziele; niemals beliebige Kommandos, Netzwerkreset oder Modellprozesse.
    cmd = ['/usr/bin/systemctl']
    if rolle == 'web':
        cmd += ['--user', 'restart', 'klimacheck-web.service']
    else:
        cmd += ['restart', 'cloudflared.service']
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=30, check=False)
        return {'erfolgreich': r.returncode == 0, 'rueckgabe': r.returncode}
    except (OSError, subprocess.TimeoutExpired) as e:
        return {'erfolgreich': False, 'fehler': type(e).__name__}


def speichern(datei, d):
    fd, name = tempfile.mkstemp(prefix='.watchdog-', dir=datei.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, allow_nan=False)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        os.replace(name, datei)
    finally:
        Path(name).unlink(missing_ok=True)


def pruefen(rolle, datei, oeffentlich=OEFFENTLICH, anwenden=False):
    u = urllib.parse.urlsplit(oeffentlich)
    if u.scheme != 'https' or not u.hostname or u.username or u.password or u.query or u.fragment:
        raise ValueError('Öffentliche Prüfadresse muss HTTPS ohne Token/Query verwenden')
    datei.parent.mkdir(parents=True, exist_ok=True)
    with datei.with_suffix('.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Defekter Zustand sperrt Aktionen, statt Wiederanlaufgrenzen zu vergessen.
        alt = json.loads(datei.read_text()) if datei.exists() else {}
        urls = {'lokal': LOKAL}
        if rolle == 'tunnel':
            urls.update(bereit=BEREIT, metriken=METRIKEN, internet=INTERNET, oeffentlich=oeffentlich)
        with ThreadPoolExecutor(max_workers=len(urls)) as pool:
            proben = dict(zip(urls, pool.map(abruf, urls.values())))
        last = lastbild()
        zustand, ziel = einordnen(rolle, proben, last)
        jetzt = time.time()
        d, faellig = fortschreiben(alt, zustand, ziel, jetzt)
        d['messabstand_s'] = round(jetzt - alt['zeit_s'], 3) if 'zeit_s' in alt else None
        d['anfragen_seit_letzter_messung'] = None
        if rolle == 'tunnel':
            neu = proben['metriken'].get('anfragen')
            vorher = alt.get('proben', {}).get('metriken', {}).get('anfragen')
            if neu is not None and vorher is not None and neu >= vorher:
                d['anfragen_seit_letzter_messung'] = neu - vorher
        d.update(zeit=datetime.now(timezone.utc).isoformat(), rolle=rolle, proben=proben, last=last,
                 neustart_noetig=faellig, modus='anwenden' if anwenden else 'beobachten')
        d.pop('aktion', None)
        if faellig and anwenden and ziel == rolle:
            # Versuch vor dem Systemaufruf sichern: auch ein abgebrochener Check zählt.
            d['neustartversuche'].append(jetzt)
            d['letzter_versuch'] = jetzt
            speichern(datei, d)
            d['aktion'] = neustart(rolle)
            d['folge'] = 0
        speichern(datei, d)
        print(json.dumps(d, ensure_ascii=False, allow_nan=False), flush=True)
        return d


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--probe', help=argparse.SUPPRESS)
    p.add_argument('--rolle', choices=('web', 'tunnel'))
    p.add_argument('--zustand', type=Path)
    p.add_argument('--oeffentlich', default=os.environ.get('KC_WATCHDOG_OEFFENTLICH', OEFFENTLICH))
    p.add_argument('--anwenden', action='store_true', help='Begrenzte Neustarts erlauben; sonst nur messen')
    a = p.parse_args()
    if a.probe:
        print(json.dumps(pruefabruf(a.probe), allow_nan=False))
    elif not a.rolle or not a.zustand:
        p.error('--rolle und --zustand sind erforderlich')
    else:
        pruefen(a.rolle, a.zustand, a.oeffentlich, a.anwenden)


if __name__ == '__main__':
    main()
