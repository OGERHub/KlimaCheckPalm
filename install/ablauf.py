"""Gemeinsamer Schrittplan für klassischen Installer und Terminalassistenten."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
import sys

ROLLEN = ('gesamt', 'web', 'rechner')
DIENSTE = ('nein', 'vorbereiten', 'starten')


@dataclass(frozen=True)
class Schritt:
    kennung: str
    befehl: tuple[str, ...]
    wirkung: str
    vertraulich: bool = False
    lesen: bool = False


def dienstname(rolle):
    if rolle not in ROLLEN:
        raise ValueError('role')
    return 'klimacheck-rechenknoten.service' if rolle == 'rechner' else 'klimacheck-web.service'


def installation(repo, rolle, archiv='', dienst='nein', *, systempakete_installieren=False):
    if rolle not in ROLLEN or dienst not in DIENSTE:
        raise ValueError('role_service')
    repo = Path(repo)
    h = repo / 'install'
    bash = lambda datei, *args: ('bash', str(h / datei), *args)
    python = lambda aktion: ('python3', str(h / 'konfiguration.py'), aktion)
    schritte = []
    if rolle != 'gesamt':
        schritte.append(Schritt('vorpruefung', python('vorpruefen'), 'read', lesen=True))
    schritte.append(Schritt('systempakete', bash('01_systempakete.sh', *(['--ja'] if systempakete_installieren else [])),
                            'system_packages' if systempakete_installieren else 'read', lesen=not systempakete_installieren))
    optionen = ('--archiv', archiv) if archiv else ()
    schritte.append(Schritt('palm_csd' if rolle == 'web' else 'palm',
                            bash('02_palm.sh', *(('--nur-csd',) if rolle == 'web' else ()), *optionen), 'palm'))
    if rolle != 'web':
        schritte.extend((Schritt('parallel', bash('02b_palm_parallel.sh'), 'parallel'),
                        Schritt('meteo', bash('03_palm_meteo.sh'), 'meteo')))
    schritte.append(Schritt('klimacheck', bash('04_klimacheck.sh'), 'configuration'))
    if rolle != 'rechner':
        # Ersteinrichtung des Webdienstes: ohne Hash bricht web/starten.sh ab. Ein vorhandener Hash bleibt.
        schritte.append(Schritt('adminpasswort', ('python3', str(repo / 'scripts/geheimnisse.py'), 'adminpasswort',
                                                   '--schreiben', '--wenn-fehlt'), 'credentials', vertraulich=True))
    schritte.append(Schritt('pruefung', bash('pruefen.sh', '--installation'), 'read', lesen=True))
    if dienst != 'nein':
        schritte.append(Schritt('dienst', python('dienst'), 'service_file'))
        if dienst == 'starten':
            schritte.extend((Schritt('dienst_laden', ('systemctl', '--user', 'daemon-reload'), 'user_service'),
                Schritt('dienst_starten', ('systemctl', '--user', 'enable', '--now', dienstname(rolle)), 'user_service'),
                Schritt('dienst_pruefen', ('systemctl', '--user', 'is-active', dienstname(rolle)), 'read', lesen=True)))
    return schritte


def werkzeug(repo, werte, aktion, ziel=''):
    repo = Path(repo)
    rolle = werte['KC_ROLLE']
    if aktion in ('vorpruefung', 'systempakete', 'palm_csd', 'palm', 'parallel', 'meteo', 'klimacheck', 'pruefung', 'dienst'):
        verfuegbar = installation(repo, rolle, werte.get('PALM_ARCHIV', ''), 'vorbereiten')
        for s in verfuegbar:
            if s.kennung == aktion:
                return [s]
        raise ValueError('role_action')
    befehle = {
        'venv': (('bash', str(repo / 'scripts/venv_anlegen.sh')), 'venv', False),
        'vollpruefung': (('bash', str(repo / 'install/pruefen.sh')), 'tests', False),
        'rauchtest': (('bash', str(repo / 'install/rauchtest.sh')), 'simulation', False),
        'beispiel': ((str(Path(werte['KC_VENV']) / 'bin/python'), str(repo / 'install/beispiel.py'), '--daten', werte['KC_DATEN']), 'example', False),
        'adminpasswort': (('python3', str(repo / 'scripts/geheimnisse.py'), 'adminpasswort', '--schreiben', '--umgebung', werte['KC_UMGEBUNG']), 'credentials', True),
        'sitzung': (('python3', str(repo / 'scripts/geheimnisse.py'), 'sitzungsschluessel', '--schreiben', '--umgebung', werte['KC_UMGEBUNG']), 'sessions', True),
        'archiv': (('bash', str(repo / 'install/daten_packen.sh'), ziel), 'archive', False),
        'parallel_instanz': (('bash', str(repo / 'install/umgebung_ableiten.sh')), 'instance', False),
        'watchdog_paket': (('python3', str(repo / 'install/watchdog_einrichten.py'), '--repo', str(repo), '--nutzer', werte.get('NUTZER', ''), '--vorbereiten', ziel), 'watchdog_package', False),
    }
    if aktion.startswith('dienst_'):
        vorgang = {'dienst_start': 'start', 'dienst_stop': 'stop', 'dienst_neustart': 'restart', 'dienst_status': 'status'}.get(aktion)
        if not vorgang:
            raise ValueError('action')
        return [Schritt('dienst_zuordnung', ('python3', str(repo/'install/konfiguration.py'), 'dienst-pruefen'), 'read', lesen=True),
                Schritt(aktion, ('systemctl', '--user', '--no-pager', vorgang, dienstname(rolle)), 'user_service', lesen=vorgang == 'status')]
    if aktion not in befehle:
        raise ValueError('action')
    if aktion in ('rauchtest', 'beispiel') and rolle != 'gesamt':
        raise ValueError('role_action')
    befehl, wirkung, vertraulich = befehle[aktion]
    if aktion == 'rauchtest':
        cfg = Path(werte['KC_PALM_ARBEIT'])/f".palm.config.{werte['PALM_KONFIG']}"
        return [Schritt('vorpruefung', ('python3', str(repo/'install/konfiguration.py'), 'palm-pruefen', str(cfg)), 'read', lesen=True),
                Schritt(aktion, tuple(befehl), wirkung)]
    return [Schritt(aktion, tuple(befehl), wirkung, vertraulich)]


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--rolle', choices=ROLLEN, required=True)
    p.add_argument('--archiv', default='')
    p.add_argument('--dienst', choices=DIENSTE, default='nein')
    p.add_argument('--systempakete-installieren', action='store_true')
    a = p.parse_args(argv)
    for s in installation(Path(__file__).resolve().parents[1], a.rolle, a.archiv, a.dienst,
                          systempakete_installieren=a.systempakete_installieren):
        # Strukturierter Übergang nach Bash; keine Shellprogramme aus Text evaluieren.
        sys.stdout.write(s.kennung+'\0'+str(len(s.befehl))+'\0'+'\0'.join(s.befehl)+'\0')
    sys.stdout.write('ende\0'+'0\0')      # Endmarke: installieren.sh meldet nur nach vollständigem Plan Erfolg


if __name__ == '__main__':
    main()
