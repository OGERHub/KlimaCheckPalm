#!/usr/bin/env python3
"""Geprüftes Dienstpaket vorbereiten oder nach Freigabe installieren; startet nichts.

Einrichtung außerhalb des Repositorys verlangt die konkrete Freigabe nach AGENTS.local.md.
Root führt den Watchdog aus einer root-eigenen Kopie aus, nie aus dem beschreibbaren Repo.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import pwd

REPO = Path(__file__).resolve().parents[1]
VORLAGEN = REPO / 'install' / 'systemd'


def literal(s):
    s = str(s)
    if any(c in s for c in ('\n', '\r', '\0')):
        raise ValueError('Zeilenumbrüche in Dienstpfaden sind unzulässig')
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('%', '%%') + '"'


def paket(repo, heim):
    repo, heim = Path(repo), Path(heim)
    d = {'/usr/local/libexec/klimacheck-netz-watchdog.py': (REPO / 'scripts/netz_watchdog.py').read_bytes()}
    for rolle in ('tunnel', 'web'):
        for art in ('service', 'timer'):
            name = f'klimacheck-{rolle}-watchdog.{art}'
            basis = Path('/etc/systemd/system') if rolle == 'tunnel' else heim / '.config/systemd/user'
            d[str(basis / name)] = (VORLAGEN / name).read_bytes()
    unit = (VORLAGEN / 'klimacheck-web.service.in').read_text()
    # WorkingDirectory verwendet die gesamte rechte Seite, keine ExecStart-Wortliste.
    literal(repo / 'web')  # dieselbe Prüfung auf Steuerzeichen
    for k, v in {'WEB': str(repo / 'web').replace('%', '%%'),
                 'UMGEBUNG': literal('KC_UMGEBUNG=' + str(heim / '.config/klimacheck/umgebung.sh')),
                 'START': literal(repo / 'web/starten.sh'),
                 'PRUEFUNG': literal(repo / 'scripts/betriebsstand_pruefen.py'), 'REPO': literal(repo)}.items():
        unit = unit.replace('@' + k + '@', v)
    d[str(heim / '.config/systemd/user/klimacheck-web.service')] = unit.encode()
    return d


def schreiben(datei, inhalt, mode):
    if datei.is_symlink() or any(p.is_symlink() for p in datei.parents):
        raise ValueError('Dienstziel darf kein symbolischer Link sein: ' + str(datei))
    datei.parent.mkdir(parents=True, exist_ok=True)
    datei.write_bytes(inhalt)
    datei.chmod(mode)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=REPO)
    p.add_argument('--nutzer', required=True)
    a = p.add_mutually_exclusive_group(required=True)
    a.add_argument('--vorbereiten', type=Path, metavar='NEUER_ORDNER')
    a.add_argument('--installieren', action='store_true')
    args = p.parse_args()
    n = pwd.getpwnam(args.nutzer)
    if n.pw_uid == 0:
        p.error('Der Webserver benötigt einen normalen Login als --nutzer, z. B. --nutzer kcbetrieb; root ist kein Webnutzer')
    repo = args.repo.resolve()
    if not (repo / 'web/starten.sh').is_file():
        p.error('Repository enthält web/starten.sh nicht')
    d = paket(repo, Path(n.pw_dir))
    if args.vorbereiten:
        ziel = args.vorbereiten.resolve()
        ziel.mkdir(parents=True, exist_ok=False)
        for name, b in d.items():
            schreiben(ziel / name.lstrip('/'), b, 0o755 if name.endswith('.py') else 0o644)
        (ziel / 'MANIFEST.json').write_text(json.dumps({k: hashlib.sha256(v).hexdigest() for k, v in d.items()}, indent=2) + '\n')
        print('Nur vorbereitet:', ziel)
    else:
        if os.geteuid() != 0:
            p.error('Installation benötigt sudo; vorher konkrete Zielpfade freigeben')
        # Kein Überschreiben unbekannter Konfigurationen; Sicherung/Abgleich zuvor separat.
        for name, b in d.items():
            datei = Path(name)
            if datei.exists() and datei.read_bytes() != b:
                p.error('Abweichende vorhandene Datei, zuerst prüfen: ' + name)
        for name, b in d.items():
            datei = Path(name)
            schreiben(datei, b, 0o755 if name.endswith('.py') else 0o644)
            if datei.is_relative_to(n.pw_dir):
                os.chown(datei, n.pw_uid, n.pw_gid)
                # Nur gegebenenfalls neu angelegte Unterordner für den User freigeben.
                for ordner in (datei.parent, datei.parent.parent):
                    os.chown(ordner, n.pw_uid, n.pw_gid)
            else:
                os.chown(datei, 0, 0)
        print('Dateien installiert. Noch kein Dienst gestartet, gestoppt oder aktiviert.')


if __name__ == '__main__':
    main()
