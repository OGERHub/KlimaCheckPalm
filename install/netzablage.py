"""Angeleitete gemeinsame Ablage und explizite Gegenprobe ohne Systeminstallation."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import secrets
import shlex
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'web'))
from klimacheck_web import sprachmodul

PFADFELDER = ('KC_DATEN','KC_JOBS','KC_BATCHES','KC_PAKETE','KC_SZENARIEN')
ROLLEN = ('web','rechner')


def T(schluessel, **params):
    return sprachmodul.text('cli.network_setup.'+schluessel, params, sprachmodul.kommandozeilensprache())


def schreiben(pfad, daten):
    from assistent import privat_schreiben
    privat_schreiben(pfad, (json.dumps(daten, ensure_ascii=False, indent=2)+'\n').encode())


def plandatei(umgebung):
    return Path(str(umgebung)+'.ablage.json')


@dataclass
class Ablageplan:
    pfade: dict[str, str]
    speicher: str
    server: str
    export: str
    clients: str
    konto_web: str
    konto_rechner: str
    uid: str
    gid: str
    technik: str = 'nfs'

    def pruefen(self):
        if set(self.pfade) != set(PFADFELDER) or self.speicher not in (*ROLLEN,'nas') or self.technik not in ('nfs','vorhanden'):
            raise ValueError(T('invalid_plan'))
        for p in self.pfade.values():
            if not isinstance(p,str) or not re.fullmatch(r'/[A-Za-z0-9_./-]+',p) or '..' in Path(p).parts or p == '/':
                raise ValueError(T('path', path=p))
            root = Path(p).resolve()
            if root != Path(p):
                raise ValueError(T('path',path=p))
            if root.is_relative_to(REPO) or REPO.is_relative_to(root):
                raise ValueError(T('path', path=p))
        for wert in (self.server,self.export,self.clients,self.konto_web,self.konto_rechner,self.uid,self.gid):
            if not isinstance(wert,str) or any(ord(c)<32 for c in wert):
                raise ValueError(T('invalid_plan'))
        if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*', self.server):
            raise ValueError(T('host'))
        if not re.fullmatch(r'/[A-Za-z0-9_./-]*', self.export) or '..' in Path(self.export).parts:
            raise ValueError(T('path',path=self.export))
        for name in (self.konto_web,self.konto_rechner):
            if name=='root' or not re.fullmatch(r'[a-z_][a-z0-9_-]*[$]?',name):
                raise ValueError(T('account'))
        if not self.uid.isdigit() or not self.gid.isdigit() or int(self.uid)==0 or int(self.gid)==0:
            raise ValueError(T('identity'))
        if self.technik=='nfs' and self.speicher!='nas' and self.export!=self.pfade['KC_DATEN']:
            raise ValueError(T('linux_export'))
        if not self.clients.split():
            raise ValueError(T('clients'))
        for adresse in self.clients.split():
            try:
                ipaddress.ip_address(adresse)
            except ValueError as e:
                raise ValueError(T('clients')) from e

    def dokument(self):
        return dict(schema_version=1, **asdict(self))

    @classmethod
    def laden(cls, datei):
        from assistent import regulaer
        d = json.loads(regulaer(datei,vorhanden=True).read_text())
        if d.pop('schema_version',None) != 1:
            raise ValueError(T('invalid_plan'))
        p = cls(**d)
        p.pruefen()
        return p

    @property
    def hash(self):
        return hashlib.sha256(json.dumps(self.dokument(),sort_keys=True).encode()).hexdigest()

    def wurzeln(self):
        # Jede konfigurierte Ablage wird geprüft, auch wenn sie separat eingebunden ist.
        return sorted(set(self.pfade.values()))

    def anleitung(self):
        self.pruefen()
        daten = self.pfade['KC_DATEN']
        exports = self.export+' '+ ' '.join(a+'(rw,sync,root_squash,no_subtree_check)' for a in self.clients.split())
        mount = f'{self.server}:{self.export} {daten} nfs nfsvers=4,hard,_netdev,nosuid,nodev 0 0'
        ordner = 'mkdir -p -- '+' '.join(shlex.quote(p) for p in self.wurzeln())
        return '\n\n'.join([
            T('guide_header',server=self.server,storage=self.speicher,data=daten),
            T('guide_network'),
            T('guide_identity',web=self.konto_web,compute=self.konto_rechner,uid=self.uid,gid=self.gid),
            T('guide_server',export=self.export,clients=self.clients,entry=exports) if self.technik=='nfs' else T('guide_existing'),
            T('guide_nas') if self.speicher=='nas' else T('guide_linux_server'),
            T('guide_client',entry=mount,source=f'{self.server}:{self.export}',target=daten) if self.technik=='nfs' else T('guide_existing_client'),
            T('guide_paths',paths='\n'.join(k+'='+v for k,v in self.pfade.items()),command=ordner),
            T('guide_check'), T('guide_services',paths=' '.join(self.wurzeln())),
        ])


def mount_befund(pfad, *, laeufer=subprocess.run):
    r = laeufer(['findmnt','--json','--target',str(pfad),'--output','SOURCE,FSTYPE,TARGET'],
                capture_output=True,text=True,timeout=10)
    if r.returncode:
        raise ValueError(T('mount_unknown',path=pfad))
    d = json.loads(r.stdout)
    eintraege = d.get('filesystems',[])
    if len(eintraege)!=1:
        raise ValueError(T('mount_unknown',path=pfad))
    return eintraege[0]


def zugriff_pruefen(plan, rolle, *, laeufer=subprocess.run):
    plan.pruefen()
    if rolle not in ROLLEN:
        raise ValueError(T('role'))
    befunde = []
    for pfad in plan.wurzeln():
        p = Path(pfad)
        if not p.is_dir() or p.is_symlink() or not os.access(p,os.R_OK|os.W_OK|os.X_OK):
            raise ValueError(T('access',path=p))
        m = mount_befund(p,laeufer=laeufer)
        if plan.technik=='nfs' and rolle != plan.speicher:
            if m.get('fstype') not in ('nfs','nfs4') or m.get('source') != f'{plan.server}:{plan.export}':
                raise ValueError(T('wrong_mount',path=p,source=m.get('source','?')))
        befunde.append(dict(pfad=pfad,**m))
    return befunde


def _datei_exklusiv(pfad, daten):
    # Nur eigene neue Prüfdateien; niemals vorhandene Projektdateien ersetzen.
    fd = os.open(pfad, os.O_CREAT|os.O_EXCL|os.O_WRONLY|os.O_NOFOLLOW,0o660)
    with os.fdopen(fd,'w') as f:
        os.fchmod(f.fileno(),0o660)
        json.dump(daten,f)
        f.flush()
        os.fsync(f.fileno())


def _probeordner(root, kennung, *, anlegen=False):
    if not re.fullmatch(r'[a-f0-9]{32}',kennung):
        raise ValueError(T('probe_id'))
    basis = Path(root)/'.klimacheck-einrichtung'
    ziel = basis/kennung
    if basis.is_symlink() or ziel.is_symlink():
        raise ValueError(T('access',path=ziel))
    if anlegen:
        basis.mkdir(mode=0o2770,exist_ok=True)
        ziel.mkdir(mode=0o2770)
        ziel.chmod(0o2770)
    if not ziel.is_dir():
        raise ValueError(T('probe_missing',path=ziel))
    return ziel


def _lesen(pfad):
    if pfad.is_symlink() or not pfad.is_file():
        raise ValueError(T('probe_missing',path=pfad))
    daten=json.loads(pfad.read_text())
    if not isinstance(daten,dict):
        raise ValueError(T('probe_mismatch'))
    return daten


def probe(plan, aktion, kennung='', *, laeufer=subprocess.run):
    rolle = 'web' if aktion in ('vorbereiten','web_abschluss') else 'rechner'
    zugriff_pruefen(plan,rolle,laeufer=laeufer)
    if aktion=='vorbereiten':
        kennung = secrets.token_hex(16)
        nonce = secrets.token_hex(32)
        for root in plan.wurzeln():
            d = _probeordner(root,kennung,anlegen=True)
            _datei_exklusiv(d/'web.json',dict(plan=plan.hash,nonce=nonce))
            # Die Warteschlange verwendet Umbenennen im selben Dateisystem.
            _datei_exklusiv(d/'rename.tmp',{})
            os.rename(d/'rename.tmp',d/'rename.json')
        return kennung
    if aktion not in ('antworten','web_abschluss','rechner_abschluss'):
        raise ValueError(T('invalid_plan'))
    for root in plan.wurzeln():
        d = _probeordner(root,kennung)
        start = _lesen(d/'web.json')
        if start.get('plan') != plan.hash:
            raise ValueError(T('probe_mismatch'))
        if aktion=='antworten':
            _datei_exklusiv(d/'rechner.json',dict(plan=plan.hash,nonce=start['nonce'],antwort=secrets.token_hex(32)))
        else:
            antwort = _lesen(d/'rechner.json')
            if antwort.get('plan') != plan.hash or antwort.get('nonce') != start['nonce']:
                raise ValueError(T('probe_mismatch'))
            if aktion=='web_abschluss':
                _datei_exklusiv(d/'bestaetigt.json',antwort)
            elif _lesen(d/'bestaetigt.json') != antwort:
                raise ValueError(T('probe_mismatch'))
    return kennung


def installationsgrenze(umgebung, werte, rolle):
    """Nur für ausdrücklich konfigurierte Ablagepläne: richtige Einbindung und abgeschlossene Gegenprobe."""
    datei=plandatei(umgebung)
    if not datei.exists() and not datei.is_symlink():
        return  # Bestehende klassische Installationen behalten ihre bisherige Schnittstelle.
    plan=Ablageplan.laden(datei)
    if any(werte.get(k)!=v for k,v in plan.pfade.items()):
        raise ValueError(T('paths_changed'))
    zugriff_pruefen(plan,rolle)
    stand=_lesen(Path(str(umgebung)+'.ablage-pruefung.json'))
    erwartet='web_abschluss' if rolle=='web' else 'rechner_abschluss'
    if stand.get('plan')!=plan.hash or stand.get('aktion')!=erwartet:
        raise ValueError(T('proof_open'))
    # Abschlussdateien der tatsächlich eingehängten Ablage erneut prüfen.
    for root in plan.wurzeln():
        d=_probeordner(root,stand['kennung'])
        start=_lesen(d/'web.json');antwort=_lesen(d/'rechner.json');bestaetigt=_lesen(d/'bestaetigt.json')
        if start.get('plan')!=plan.hash or antwort.get('nonce')!=start.get('nonce') or antwort.get('plan')!=plan.hash or bestaetigt!=antwort:
            raise ValueError(T('probe_mismatch'))
