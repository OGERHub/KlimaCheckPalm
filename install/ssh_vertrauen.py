"""Optionale SSH-Vertrauensstellung: geprüfter öffentlicher Hostschlüssel, keine Schlüsselbeschaffung."""
from __future__ import annotations

import base64
from dataclasses import asdict, dataclass
import hashlib
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(REPO/'web'))
from klimacheck_web import sprachmodul


def T(schluessel,**params):
    return sprachmodul.text('cli.ssh_setup.'+schluessel,params,sprachmodul.kommandozeilensprache())


def fingerprint(zeile):
    teile = zeile.strip().split()
    if len(teile)<2 or teile[0]!='ssh-ed25519':
        raise ValueError(T('public_key'))
    try:
        blob = base64.b64decode(teile[1],validate=True)
        n = int.from_bytes(blob[:4],'big')
        if n!=11 or blob[4:15]!=b'ssh-ed25519' or blob[15:19]!=b'\0\0\0 ' or len(blob)!=51:
            raise ValueError('wire')
    except (ValueError,TypeError) as e:
        raise ValueError(T('public_key')) from e
    return 'SHA256:'+base64.b64encode(hashlib.sha256(blob).digest()).decode().rstrip('=')


@dataclass
class SSHPlan:
    alias: str
    host: str
    port: str
    konto: str
    schluessel: str
    hostschluessel: str
    erwartet: str

    def pruefen(self):
        for name in (self.alias,self.host):
            if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.-]*',name):
                raise ValueError(T('host'))
        if self.konto=='root' or not re.fullmatch(r'[a-z_][a-z0-9_-]*[$]?',self.konto):
            raise ValueError(T('account'))
        if not self.port.isdigit() or not 1<=int(self.port)<=65535:
            raise ValueError(T('port'))
        if not re.fullmatch(r'/[A-Za-z0-9_./-]+',self.schluessel) or '..' in Path(self.schluessel).parts:
            raise ValueError(T('identity_path'))
        if any(ord(c)<32 for c in self.hostschluessel) or fingerprint(self.hostschluessel)!=self.erwartet.strip():
            raise ValueError(T('mismatch'))

    def dokument(self):
        return dict(schema_version=1,**asdict(self))

    @classmethod
    def laden(cls,datei):
        from assistent import regulaer
        d=json.loads(regulaer(datei,vorhanden=True).read_text())
        if d.pop('schema_version',None)!=1:
            raise ValueError(T('invalid_plan'))
        p=cls(**d);p.pruefen();return p

    def texte(self,ordner):
        self.pruefen()
        if not re.fullmatch(r'/[A-Za-z0-9_./ -]+',str(ordner)) or '..' in Path(ordner).parts:
            raise ValueError(T('identity_path'))
        bekannt=Path(ordner)/f'{self.alias}.known_hosts'
        cfg='\n'.join([f'Host {self.alias}',f'    HostName {self.host}',f'    Port {self.port}',
            f'    User {self.konto}',f'    IdentityFile {self.schluessel}', '    IdentitiesOnly yes',
            f'    HostKeyAlias {self.alias}',f'    UserKnownHostsFile "{bekannt}"',
            '    StrictHostKeyChecking yes','    GlobalKnownHostsFile /dev/null',
            '    HostKeyAlgorithms ssh-ed25519','    PreferredAuthentications publickey','    BatchMode yes','    ConnectTimeout 10',
            '    ConnectionAttempts 1','    ForwardAgent no',''])
        key=' '.join(self.hostschluessel.split()[:2])
        return cfg,f'{self.alias} {key}\n'

    def anleitung(self,ordner):
        self.pruefen()
        cfg=Path(ordner)/f'{self.alias}.config'
        z=lambda *a:shlex.join(str(x) for x in a)
        return '\n\n'.join([T('guide_boundary'),T('guide_hostkey',value=self.erwartet),
            T('guide_key',command=z('ssh-keygen','-t','ed25519','-f',self.schluessel)),
            T('guide_authorize',key=self.schluessel+'.pub',account=self.konto,host=self.host),
            T('guide_agent',command=z('ssh-add',self.schluessel)),
            T('guide_probe',command=z('ssh','-F',cfg,'-T',self.alias,'true')),
            T('guide_reverse'),T('guide_tunnel',command=z('ssh','-F',cfg,'-N','-L','127.0.0.1:LOKALPORT:127.0.0.1:ZIELPORT',self.alias))])

    def vorbereiten(self,ordner):
        from assistent import privat_schreiben,regulaer
        cfg,key=self.texte(ordner)
        for p,text in [(Path(ordner)/f'{self.alias}.config',cfg),(Path(ordner)/f'{self.alias}.known_hosts',key)]:
            regulaer(p)
            if p.exists() and p.read_text()!=text:
                raise ValueError(T('exists',path=p))
        for p,text in [(Path(ordner)/f'{self.alias}.config',cfg),(Path(ordner)/f'{self.alias}.known_hosts',key)]:
            privat_schreiben(p,text.encode())
        return Path(ordner)/f'{self.alias}.config'

    def testen(self,ordner,*,laeufer=subprocess.run):
        # Erzeugt weder Schlüssel noch Vertrauen; verlangt zuvor gespeicherte geprüfte Dateien.
        from assistent import regulaer
        cfg,key=self.texte(ordner)
        c=Path(ordner)/f'{self.alias}.config'
        k=Path(ordner)/f'{self.alias}.known_hosts'
        if regulaer(c,vorhanden=True).read_text()!=cfg or regulaer(k,vorhanden=True).read_text()!=key:
            raise ValueError(T('mismatch'))
        r=laeufer(['ssh','-F',str(c),'-T',self.alias,'true'],capture_output=True,text=True,timeout=20)
        return dict(ok=r.returncode==0,rueckgabewert=r.returncode)
