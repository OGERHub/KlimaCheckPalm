#!/usr/bin/env python3
"""Textgrafische Verwaltung der KlimaCheck-Installation, ausschließlich Standardbibliothek."""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import selectors
import shlex
import subprocess
import sys
import tempfile

from ablauf import DIENSTE, ROLLEN, Schritt, installation, werkzeug

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'web'))
from klimacheck_web import sicherungen, sprachmodul

FELDER = {
    'KC_ROLLE': 'role', 'KC_UMGEBUNG': 'environment',
    'KC_DATEN': 'data', 'KC_JOBS': 'jobs', 'KC_BATCHES': 'batches',
    'KC_PAKETE': 'packages', 'KC_SZENARIEN': 'scenarios', 'KC_PROTOKOLL': 'application_log',
    'KC_VENV': 'venv', 'KC_DEV': 'development', 'KC_PALM_SRC': 'palm_source',
    'KC_PALM_BUILD': 'palm_build', 'KC_PALM_ARBEIT': 'palm_work', 'KC_PALM_CSD': 'csd',
    'KC_PMETEO': 'meteo', 'KC_PMETEO_VENV': 'meteo_venv', 'KC_KERNE': 'cores',
    'KC_HOST': 'host', 'KC_PORT': 'port',
    'KC_ABARBEITER': 'worker', 'KC_BENUTZER': 'users', 'KC_KNOTENSCHLUESSEL': 'node_key_file',
    'KC_PALMRUN_OPTIONEN': 'palm_options', 'KC_SPRACHE': 'language',
    'KC_NC_MPI_INC': 'mpi_include', 'KC_NC_MPI_LIB': 'mpi_library',
    'KC_NETCDFF_MPI': 'fortran_mpi', 'KC_MAKE_J': 'build_jobs',
    # PALM-Übersetzung nach CPU-Stufe (creu 25.12.2026): Wahl über den Dialog „PALM-Stufe“ mit Bestätigung
    'KC_PALM_STUFE': 'palm_level', 'KC_PALM_STUFE_BESTAETIGT': 'palm_level_confirmed',
    'KC_PALM_STUFE_VORGABE': 'palm_level_default',
}
PFADE = set(FELDER) - {'KC_ROLLE', 'KC_KERNE', 'KC_HOST', 'KC_PORT',
    'KC_ABARBEITER', 'KC_PALMRUN_OPTIONEN', 'KC_SPRACHE', 'KC_MAKE_J',
    'KC_PALM_STUFE', 'KC_PALM_STUFE_BESTAETIGT', 'KC_PALM_STUFE_VORGABE'}
PALM_STUFEN = ('konservativ', 'v2', 'v3', 'v4', 'nativ')   # klimacheck_core.palm_stufe.STUFEN
# Werte nie anzeigen; der entfallene LAN-Schlüssel bleibt hier, falls eine alte Datei ihn noch enthält (GEHEIM).
GEHEIM = {'KC_ZUGANG', 'KC_ADMIN_PASSWORT', 'KC_ADMIN_PASSWORT_HASH', 'KC_SITZUNG_SCHLUESSEL'}
AKTIONEN = ('installation', 'vorpruefung', 'systempakete', 'palm', 'palm_csd', 'parallel',
    'meteo', 'klimacheck', 'pruefung', 'venv', 'vollpruefung', 'rauchtest', 'beispiel',
    'dienst', 'dienst_start', 'dienst_stop', 'dienst_neustart', 'dienst_status',
    'adminpasswort', 'sitzung', 'archiv', 'parallel_instanz', 'watchdog_paket')
ANSI = re.compile(r'\x1b\[[0-?]*[ -/]*[@-~]')


def T(schluessel, **werte):
    return sprachmodul.text('cli.install_manager.'+schluessel, werte,
                           sprache=sprachmodul.kommandozeilensprache())


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec='seconds')


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def regulaer(pfad, *, vorhanden=False):
    p = Path(pfad)
    if p.is_symlink() or (p.exists() and not p.is_file()) or (vorhanden and not p.is_file()):
        raise ValueError(T('regular_file', path=p))
    return p


def lesen_umgebung(pfad):
    """Nur bekannte, nicht geheime Zuweisungen lesen; niemals Shellcode ausführen."""
    p = regulaer(pfad)
    werte, probleme, vorhanden = {}, [], set()
    if not p.exists():
        return werte, probleme, vorhanden
    for nummer, zeile in enumerate(p.read_text(encoding='utf-8').splitlines(), 1):
        m = re.match(r'^\s*(?:export\s+)?(KC_\w+)=(.*)$', zeile)
        if not m:
            continue
        name, rechts = m.groups()
        if name in GEHEIM:
            vorhanden.add(name)
            continue
        if name not in FELDER and name != 'KC_REPO':
            continue
        if '$(' in rechts or '`' in rechts:
            probleme.append((name, nummer))
            continue
        try:
            teile = shlex.split(rechts, comments=True, posix=True)
        except ValueError:
            teile = []
        if not rechts.strip():
            teile = ['']
        if len(teile) != 1 or '$' in teile[0]:
            probleme.append((name, nummer))
            continue
        werte[name] = teile[0]
    return werte, probleme, vorhanden


def vorgaben(repo, einstellungen):
    """Vorgaben und Paketliste aus derselben Bash-Bibliothek wie der klassische Installer."""
    env = {k: v for k, v in os.environ.items() if not k.startswith('KC_')}
    env.update({k: str(v) for k, v in einstellungen.items() if k in FELDER})
    env['KC_REPO'] = str(repo)
    skript = '''source "$1/install/lib.sh"
install_vorgaben || exit
for name in "${@:2}"; do printf '%s\\0%s\\0' "$name" "${!name-}"; done
systempakete
for paket in "${PAKETE[@]}"; do printf 'PAKET\\0%s\\0' "$paket"; done
'''
    r = subprocess.run(['bash', '-c', skript, '_', str(repo), *FELDER, 'PALM_VERSION', 'PALM_KONFIG'],
                       env=env, capture_output=True, check=False)
    if r.returncode:
        raise ValueError(T('defaults_failed', error=r.stderr.decode(errors='replace').strip()))
    teile = r.stdout.decode().split('\0')
    werte, pakete = {}, []
    for k, v in zip(teile[::2], teile[1::2]):
        if k == 'PAKET':
            pakete.append(v)
        elif v:
            werte[k] = v
    return werte, pakete


class Kontext:
    def __init__(self, repo=REPO, umgebung=None, overrides=None, *, archiv='', dienst='nein'):
        self.repo = Path(repo).absolute()
        self.umgebung = Path(umgebung or os.environ.get('KC_UMGEBUNG',
                                      str(Path.home()/'.config/klimacheck/umgebung.sh'))).expanduser().absolute()
        self.dateiwerte, self.probleme, self.geheim_vorhanden = lesen_umgebung(self.umgebung)
        from netzablage import Ablageplan, plandatei
        ablage=plandatei(self.umgebung)
        self.overrides = Ablageplan.laden(ablage).pfade.copy() if ablage.exists() or ablage.is_symlink() else {}
        self.overrides.update(overrides or {})
        if set(self.overrides) - set(FELDER):
            raise ValueError(T('unknown_setting', name=', '.join(sorted(set(self.overrides)-set(FELDER)))))
        self.archiv, self.dienst = archiv, dienst
        self.neuberechnen()

    def neuberechnen(self):
        seed = {k: v for k, v in self.dateiwerte.items() if k in FELDER}
        if 'KC_DATEN' in self.overrides and self.overrides['KC_DATEN'] != seed.get('KC_DATEN'):
            for name in ('KC_PAKETE', 'KC_SZENARIEN', 'KC_BATCHES', 'KC_PROTOKOLL'):
                seed.pop(name, None)
            if self.overrides.get('KC_ROLLE', seed.get('KC_ROLLE', 'gesamt')) != 'gesamt':
                seed.pop('KC_JOBS', None)
        seed.update(self.overrides)
        seed['KC_UMGEBUNG'] = str(self.umgebung)
        seed.setdefault('KC_SPRACHE', 'de')
        self.werte, self.pakete = vorgaben(self.repo, seed)
        if self.werte['KC_ROLLE'] != 'web' and 'KC_PALMRUN_OPTIONEN' not in self.werte:
            sys.path.insert(0, str(self.repo/'core'))
            from klimacheck_core.laufzeit import palmrun_optionen
            self.werte['KC_PALMRUN_OPTIONEN'] = palmrun_optionen(int(self.werte['KC_KERNE']))
        self.werte['KC_REPO'] = str(self.repo)

    def setzen(self, name, wert):
        if name not in FELDER:
            raise ValueError(T('unknown_setting', name=name))
        if name == 'KC_UMGEBUNG':
            neuer = Kontext(self.repo, wert, archiv=self.archiv, dienst=self.dienst)
            self.__dict__.update(neuer.__dict__)
            return
        vorher = dict(self.overrides)
        self.overrides[name] = str(wert)
        try:
            self.neuberechnen()
        except (ValueError, OSError):
            self.overrides = vorher
            self.neuberechnen()
            raise

    @property
    def zustandsdatei(self):
        return self.umgebung.parent/'installation'/f'{self.umgebung.stem}-{sha(str(self.umgebung))[:12]}.json'

    def umgebung_ausfuehren(self, logdatei):
        env = os.environ.copy()
        # Nicht angezeigte geerbte KC-Pfadwerte dürfen die überprüfte Auswahl nicht überstimmen.
        for k in FELDER:
            env.pop(k, None)
        env.update({k: v for k, v in self.werte.items() if k in FELDER or k == 'KC_REPO'})
        env.update(KC_INSTALL_LOG=str(logdatei), PYTHONUNBUFFERED='1')
        return env

    def pruefen(self):
        w = self.werte
        if w.get('KC_ROLLE') not in ROLLEN or self.dienst not in DIENSTE:
            raise ValueError(T('invalid_selection'))
        if self.umgebung.exists() and self.dateiwerte.get('KC_ROLLE', 'gesamt') != w['KC_ROLLE']:
            raise ValueError(T('role_file_conflict', path=self.umgebung))
        for k, nummer in self.probleme:
            if k not in self.overrides:
                raise ValueError(T('unsupported_assignment', name=k, line=nummer))
        for k, v in w.items():
            if any(ord(c) < 32 for c in v):
                raise ValueError(T('control_character', name=k))
            if k in PFADE and v and not Path(v).is_absolute():
                raise ValueError(T('absolute_path', name=k))
        if not str(w['KC_PORT']).isdigit() or not 1 <= int(w['KC_PORT']) <= 65535:
            raise ValueError(T('port'))
        if w.get('KC_HOST', '127.0.0.1') != '127.0.0.1':
            raise ValueError(T('public_host'))
        if w.get('KC_ABARBEITER') not in ('0', '1'):
            raise ValueError(T('switch'))
        if not str(w.get('KC_KERNE', '')).isdigit() or int(w['KC_KERNE']) < 1:
            raise ValueError(T('cores'))
        if w.get('KC_SPRACHE') not in ('de', 'en'):
            raise ValueError(T('language'))
        stufe = w.get('KC_PALM_STUFE') or 'konservativ'
        if stufe not in PALM_STUFEN:
            raise ValueError(T('palm_level_invalid', value=stufe))
        if stufe != 'konservativ' and w.get('KC_PALM_STUFE_BESTAETIGT') != '1':
            raise ValueError(T('palm_level_unconfirmed', level=stufe))
        if w.get('KC_PALM_STUFE_VORGABE', '') not in ('', '0', '1'):
            raise ValueError(T('switch'))
        for k in ('KC_DATEN', 'KC_JOBS', 'KC_BATCHES', 'KC_PAKETE', 'KC_SZENARIEN'):
            p = Path(w[k]).resolve()
            if p.is_relative_to(self.repo.resolve()) or self.repo.resolve().is_relative_to(p):
                raise ValueError(T('separate_data', name=k))
        if self.archiv and not Path(self.archiv).is_absolute():
            raise ValueError(T('absolute_path', name='PALM_ARCHIV'))

    def dokument(self):
        return dict(einstellungen={k: v for k, v in self.werte.items() if k in FELDER},
                    archiv=self.archiv, dienst=self.dienst)

    @classmethod
    def aus_dokument(cls, dokument, repo=REPO):
        w = dokument['einstellungen']
        if not isinstance(w, dict) or set(w)-set(FELDER) or not all(isinstance(v, str) for v in w.values()):
            raise ValueError(T('invalid_plan'))
        return cls(repo, w['KC_UMGEBUNG'], w, archiv=dokument.get('archiv', ''), dienst=dokument.get('dienst', 'nein'))


def bestandspruefung(kontext):
    w, befund = kontext.werte, []
    for name in ('KC_UMGEBUNG', 'KC_VENV', 'KC_PALM_CSD', 'KC_DATEN', 'KC_JOBS', 'KC_BATCHES'):
        p = Path(w[name])
        vorhanden = p.is_file() if name == 'KC_UMGEBUNG' else p.is_dir()
        befund.append(dict(name=name, vorhanden=vorhanden, pfad=str(p), geprueft=False))
    if w['KC_ROLLE'] != 'web':
        for name, datei in [('PALM', Path(w['KC_PALM_ARBEIT'])/f"MAKE_DEPOSITORY_{w['PALM_KONFIG']}/palm"),
                            ('PALM_METEO', Path(w['KC_PMETEO_VENV'])/'bin/pmeteo')]:
            befund.append(dict(name=name, vorhanden=datei.is_file(), pfad=str(datei), geprueft=False))
    fehlende = []
    for paket in kontext.pakete:
        try:
            r = subprocess.run(['dpkg-query', '-W', '-f=${db:Status-Status}', paket],
                               capture_output=True, text=True, timeout=5)
            if r.returncode or r.stdout.strip() != 'installed':
                fehlende.append(paket)
        except (OSError, subprocess.TimeoutExpired):
            fehlende = None
            break
    return dict(dateien=befund, fehlende_pakete=fehlende,
                repo_abweichend=kontext.dateiwerte.get('KC_REPO') not in (None, str(kontext.repo)),
                geheimnisse_vorhanden=sorted(kontext.geheim_vorhanden))


@dataclass
class Plan:
    kontext: Kontext
    schritte: list[Schritt]
    aktion: str = 'installation'
    ziel: str = ''
    instanz: str = '0.2'

    def quellstand(self):
        dateien = [*self.kontext.repo.glob('install/*.py'), *self.kontext.repo.glob('install/*.sh'),
                   *self.kontext.repo.glob('install/patches/*.patch'), *self.kontext.repo.glob('install/systemd/*.in'),
                   self.kontext.repo/'core/klimacheck_core/laufzeit.py', self.kontext.repo/'web/requirements.txt',
                   self.kontext.repo/'site/gemeinsam/requirements.txt', self.kontext.repo/'scripts/venv_anlegen.sh',
                   self.kontext.repo/'web/starten.sh']
        dateien += [Path(arg) for s in self.schritte for arg in s.befehl
                    if Path(arg).is_absolute() and Path(arg).is_relative_to(self.kontext.repo)
                    and Path(arg).suffix in ('.py', '.sh')]
        return {str(p.relative_to(self.kontext.repo)): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in sorted(set(dateien)) if p.is_file()}

    def dokument(self):
        from netzablage import Ablageplan, plandatei
        datei=plandatei(self.kontext.umgebung)
        ablage=Ablageplan.laden(datei).dokument() if datei.exists() else None
        return dict(schema_version=1, **self.kontext.dokument(), aktion=self.aktion, ziel=self.ziel,
                    instanz=self.instanz, schritte=[asdict(s) for s in self.schritte], quellstand=self.quellstand(),
                    gemeinsame_ablage=ablage)

    @property
    def fingerabdruck(self):
        return sha(self.dokument())

    def pruefen(self):
        self.kontext.pruefen()
        w = self.kontext.werte
        if self.aktion in ('archiv', 'watchdog_paket', 'parallel_instanz'):
            p = Path(self.ziel)
            if not self.ziel or not p.is_absolute() or p.exists() or p.is_symlink():
                raise ValueError(T('new_target', path=self.ziel))
            if self.aktion == 'archiv' and p.resolve().is_relative_to(Path(w['KC_DATEN']).resolve()):
                raise ValueError(T('archive_outside'))
        if self.aktion == 'parallel_instanz' and not re.fullmatch(r'[A-Za-z0-9._-]+', self.instanz):
            raise ValueError(T('instance_name'))
        if self.aktion == 'parallel_instanz':
            if self.instanz in ('.', '..') or (Path(w['KC_DATEN'])/self.instanz).exists():
                raise ValueError(T('instance_exists', name=self.instanz))
            suffix = re.sub(r'[^A-Za-z0-9_]', '_', self.instanz)
            cfg = Path(w['KC_PALM_ARBEIT'])/f".palm.config.{w['PALM_KONFIG']}_{suffix}"
            if cfg.exists() or cfg.is_symlink():
                raise ValueError(T('new_target', path=cfg))


def daten_zuerst(plan):
    """Rolle gesamt: KC_DATEN vor Paketen und PALM-Bau anlegen, wie installieren.sh (creu 27.12.2026). Geht das nicht,
    Abbruch mit den fertigen Befehlen für genau diesen Pfad. web und rechner nutzen die bereitgestellte Ablage."""
    w = plan.kontext.werte
    if plan.aktion != 'installation' or w.get('KC_ROLLE', 'gesamt') != 'gesamt':
        return
    ziel = Path(w['KC_DATEN'])
    try:
        ziel.mkdir(parents=True, exist_ok=True)
        beschreibbar = os.access(ziel, os.W_OK)
    except OSError:
        beschreibbar = False
    if not beschreibbar:
        import grp
        import pwd
        pfad = shlex.quote(str(ziel))
        besitzer = f'{pwd.getpwuid(os.getuid()).pw_name}:{grp.getgrgid(os.getgid()).gr_name}'   # wie id -un:id -gn
        raise ValueError(T('data_folder', path=ziel, mkdir=f'sudo mkdir -p {pfad}',
                           chown=f'sudo chown {shlex.quote(besitzer)} {pfad}'))


def plan_erzeugen(kontext, aktion='installation', ziel='', instanz='0.2'):
    if aktion not in AKTIONEN:
        raise ValueError(T('invalid_plan'))
    w = dict(kontext.werte)
    w['PALM_ARCHIV'] = kontext.archiv
    import pwd
    w['NUTZER'] = pwd.getpwuid(os.getuid()).pw_name
    schritte = installation(kontext.repo, w['KC_ROLLE'], kontext.archiv, kontext.dienst) if aktion == 'installation' else werkzeug(kontext.repo, w, aktion, ziel)
    return Plan(kontext, schritte, aktion, ziel, instanz)


def privat_schreiben(pfad, inhalt):
    p = regulaer(pfad)
    if any(t.is_symlink() for t in p.parents):
        raise ValueError(T('regular_file', path=p))
    p.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        name = Path(f.name)
        try:
            os.fchmod(f.fileno(), 0o600)
            f.write(inhalt)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            name.replace(p)
        finally:
            name.unlink(missing_ok=True)


class Manager:
    def __init__(self, plan, *, laeufer=None):
        self.plan = plan
        self.datei = plan.kontext.zustandsdatei
        self.laeufer = laeufer or prozess

    def lesen(self):
        p = regulaer(self.datei)
        if not p.exists():
            return {}
        d = json.loads(p.read_text(encoding='utf-8'))
        if not isinstance(d, dict) or d.get('schema_version') != 1:
            raise ValueError(T('invalid_state'))
        return d

    def speichern(self, daten):
        privat_schreiben(self.datei, (json.dumps(daten, ensure_ascii=False, indent=2)+'\n').encode())

    @contextmanager
    def sperre(self):
        if any(p.is_symlink() for p in self.datei.parents):
            raise ValueError(T('regular_file', path=self.datei))
        self.datei.parent.mkdir(parents=True, exist_ok=True)
        p = regulaer(self.datei.with_suffix('.lock'))
        fd = os.open(p, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, 'w') as f:
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as e:
                raise ValueError(T('already_running')) from e
            yield f.fileno()

    def belege(self, schritt):
        """Dateimetadaten fertiger Bausteine; keine Geheimnisinhalte oder Modellwerte lesen."""
        w = self.plan.kontext.werte
        pfade = {
            'palm_csd': [Path(w['KC_PALM_CSD'])/'palm_csd/vegetation.py'],
            'palm': [Path(w['KC_PALM_ARBEIT'])/'MAKE_DEPOSITORY_gfortran_default/palm'],
            'parallel': [Path(w['KC_PALM_ARBEIT'])/f"MAKE_DEPOSITORY_{w['PALM_KONFIG']}/palm"],
            'meteo': [Path(w['KC_PMETEO_VENV'])/'bin/pmeteo'],
            'klimacheck': [self.plan.kontext.umgebung, Path(w['KC_VENV'])/'bin/python'],
            'venv': [Path(w['KC_VENV'])/'bin/python'],
        }.get(schritt.kennung, [])
        belege = {}
        for p in pfade:
            if not p.is_file():
                return {}
            st = p.stat()
            belege[str(p)] = [st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns]
        return belege

    def ausfuehren(self, *, fortsetzen=False, ausgabe=None, beenden=None):
        self.plan.pruefen()
        daten_zuerst(self.plan)
        ausgabe = ausgabe or (lambda zeile: print(zeile, flush=True) if zeile is not None else None)
        with self.sperre() as sperr_fd:
            alter = self.lesen()
            fingerprint = self.plan.fingerabdruck
            if fortsetzen and alter and alter.get('fingerabdruck') != fingerprint:
                raise ValueError(T('plan_changed'))
            daten = alter if fortsetzen and alter else dict(schema_version=1, fingerabdruck=fingerprint,
                plan=self.plan.dokument(), schritte={}, erstellt=jetzt())
            log = self.datei.with_name(self.datei.stem+'-lauf-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%f')+'.log')
            privat_schreiben(log, b'')
            env = self.plan.kontext.umgebung_ausfuehren(log)
            if self.plan.aktion == 'parallel_instanz':
                env.update(QUELLE=str(self.plan.kontext.umgebung), ZIEL=self.plan.ziel,
                           INSTANZ=self.plan.instanz, ERSETZEN='0')
            if 'sicherung' not in daten and self.plan.kontext.umgebung.is_file() and any(not s.lesen for s in self.plan.schritte):
                # Sicherungsort mit 30-Tage-Frist (klimacheck_web/sicherungen.py, Löschlauf)
                backup = sicherungen.sichern([self.plan.kontext.umgebung], 'assistent')/self.plan.kontext.umgebung.name
                os.chmod(backup, 0o600)
                daten['sicherung'] = str(backup)
            wiederverwenden = fortsetzen
            for s in self.plan.schritte:
                alt = daten['schritte'].get(s.kennung, {})
                belege = self.belege(s)
                if wiederverwenden and not s.lesen and alt.get('status') == 'abgeschlossen' and belege and alt.get('belege') == belege:
                    ausgabe(T('resumed_step', step=T('step.'+s.kennung)))
                    continue
                if not s.lesen:
                    wiederverwenden = False
                if beenden and beenden():
                    daten.update(status='angehalten', aktualisiert=jetzt())
                    self.speichern(daten)
                    return 130
                daten.update(status='laeuft', aktualisiert=jetzt(), prozess=os.getpid(), protokoll=str(log))
                daten['schritte'][s.kennung] = dict(status='laeuft', beginn=jetzt())
                self.speichern(daten)
                ausgabe(T('running_step', step=T('step.'+s.kennung)))
                def ausgabe_protokollieren(zeile):
                    if zeile is not None and not s.vertraulich:
                        p = regulaer(log.with_suffix('.ausgabe.log'))
                        fd = os.open(p, os.O_CREAT | os.O_APPEND | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
                        with os.fdopen(fd, 'a', encoding='utf-8') as f:
                            f.write(zeile+'\n')
                    ausgabe(zeile)
                try:
                    if self.laeufer is prozess:
                        rc = prozess(s, env, self.plan.kontext.repo, ausgabe_protokollieren, sperr_fd=sperr_fd)
                    else:
                        rc = self.laeufer(s, env, self.plan.kontext.repo, ausgabe_protokollieren)
                except KeyboardInterrupt:
                    rc = 130
                except OSError as e:
                    ausgabe(str(e));rc = 1
                daten['schritte'][s.kennung].update(status='abgeschlossen' if rc == 0 else 'fehlgeschlagen',
                                                   ende=jetzt(), rueckgabewert=rc, belege=self.belege(s) if rc == 0 else {})
                daten.update(status='offen' if rc == 0 else 'fehlgeschlagen', aktualisiert=jetzt())
                self.speichern(daten)
                if rc:
                    ausgabe(T('step_failed', step=T('step.'+s.kennung), code=rc, path=log))
                    return rc
            daten.update(status='abgeschlossen', aktualisiert=jetzt())
            self.speichern(daten)
            ausgabe(T('finished', path=self.datei))
            return 0


def prozess(s, env, repo, ausgabe, *, sperr_fd=None):
    # Der Kindprozess hält dieselbe Sperre, auch wenn der Assistent unerwartet endet.
    optionen = {'pass_fds': (sperr_fd,)} if sperr_fd is not None else {}
    if s.vertraulich:
        # Passwortdialog direkt am Terminal; weder Eingaben noch Ausgabe mitschneiden.
        return subprocess.run(s.befehl, env=env, cwd=repo, **optionen).returncode
    with subprocess.Popen(s.befehl, env=env, cwd=repo, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, bufsize=0, **optionen) as p:
        with selectors.DefaultSelector() as selector:
            selector.register(p.stdout, selectors.EVENT_READ)
            rest = b''
            while selector.get_map():
                for key, _ in selector.select(timeout=0.2):
                    block = os.read(key.fd, 8192)
                    if not block:
                        selector.unregister(key.fileobj)
                        continue
                    rest += block
                    while b'\n' in rest:
                        zeile, rest = rest.split(b'\n', 1)
                        ausgabe(ANSI.sub('', zeile.decode(errors='replace')))
                # Auch ein stiller Compilerbau lässt die Bedienoberfläche reagieren.
                ausgabe(None)
            if rest:
                ausgabe(ANSI.sub('', rest.decode(errors='replace')))
        return p.wait()


def plan_text(plan):
    w = plan.kontext.werte
    zeilen = [T('title'), '='*72, T('plan_hash', value=plan.fingerabdruck),
              T('repository', path=plan.kontext.repo), T('profile', role=w['KC_ROLLE'], path=w['KC_UMGEBUNG'])]
    zeilen.extend(f'{name:24} {w[name]}' for name in FELDER if name in w)
    if plan.kontext.archiv:
        zeilen.append(plan.kontext.archiv)
    for i, s in enumerate(plan.schritte, 1):
        zeilen.extend(('', f'{i:2}. {T("step."+s.kennung)}', '    '+T('effect.'+s.wirkung),
                       '    '+shlex.join(s.befehl)))
    zeilen.extend(('', T('no_escalation'), T('no_automatic_restart')))
    return '\n'.join(zeilen)


def main(argv=None):
    sprache = sprachmodul.argv_sprache(argv)
    os.environ['KC_SPRACHE'] = sprache
    p = argparse.ArgumentParser(description=T('description'))
    p.add_argument('--sprache', choices=('de', 'en'), default=sprache)
    p.add_argument('--umgebung', type=Path)
    p.add_argument('--rolle', choices=ROLLEN)
    p.add_argument('--archiv', default='')
    p.add_argument('--dienst', choices=DIENSTE, default='nein')
    p.add_argument('--setzen', action='append', default=[], metavar='NAME=WERT')
    p.add_argument('--aktion', choices=AKTIONEN, default='installation')
    p.add_argument('--ziel', default='')
    p.add_argument('--instanz', default='0.2')
    p.add_argument('--aus-plan', type=Path)
    p.add_argument('--plan', action='store_true')
    p.add_argument('--status', action='store_true')
    p.add_argument('--json', action='store_true')
    p.add_argument('--text', action='store_true')
    p.add_argument('--ausfuehren', action='store_true')
    p.add_argument('--fortsetzen', action='store_true')
    p.add_argument('--bestaetigen', default='')
    a = p.parse_args(argv)
    try:
        overrides = {}
        for z in a.setzen:
            name, sep, wert = z.partition('=')
            if not sep or name not in FELDER:
                raise ValueError(T('unknown_setting', name=name))
            overrides[name] = wert
        if a.rolle:
            overrides['KC_ROLLE'] = a.rolle
        if a.aus_plan:
            d = json.loads(regulaer(a.aus_plan, vorhanden=True).read_text(encoding='utf-8'))
            k = Kontext.aus_dokument(d)
            for name, wert in overrides.items():
                k.setzen(name, wert)
            aktion, ziel, instanz = d.get('aktion', 'installation'), d.get('ziel', ''), d.get('instanz', '0.2')
        else:
            k = Kontext(umgebung=a.umgebung, overrides=overrides, archiv=a.archiv, dienst=a.dienst)
            aktion, ziel, instanz = a.aktion, a.ziel, a.instanz
        plan = plan_erzeugen(k, aktion, ziel, instanz)
        if a.status:
            d = bestandspruefung(k)
            d['ablauf'] = Manager(plan).lesen()
            print(json.dumps(d, ensure_ascii=False, indent=2) if a.json else '\n'.join(
                T('present' if x['vorhanden'] else 'absent')+': '+x['name']+' '+x['pfad'] for x in d['dateien'])+
                '\n'+T('package_status', value=', '.join(d['fehlende_pakete']) if d['fehlende_pakete'] is not None else '?')+
                '\n'+T('journal_status', value=d['ablauf'].get('status', '-')))
            return 0
        if a.plan:
            print(json.dumps(dict(plan.dokument(), fingerabdruck=plan.fingerabdruck), ensure_ascii=False, indent=2)
                  if a.json else plan_text(plan))
            return 0
        if a.ausfuehren:
            if os.geteuid() == 0:
                raise ValueError(T('normal_user'))
            if a.bestaetigen != plan.fingerabdruck:
                raise ValueError(T('confirm_hash', value=plan.fingerabdruck))
            return Manager(plan).ausfuehren(fortsetzen=a.fortsetzen,
                ausgabe=lambda z: print(z, flush=True) if z is not None else None)
        from assistent_ui import starten
        return starten(k, textmodus=a.text)
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as e:
        print(T('error', error=str(e)), file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
