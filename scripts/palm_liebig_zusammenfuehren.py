#!/usr/bin/env python3
"""Bestehende Liebig-Planungen verlustfrei als Szenarien zur vorhandenen IST-Basis hinzufügen."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import contextmanager
from dataclasses import fields
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile

import numpy as np

REPO=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(REPO/'core'),str(REPO/'web')]
from klimacheck_core.standort import Standort,lade_paket,lade_katalog
from klimacheck_core.szenario import anwenden
from klimacheck_core.palm_baum import PALM_CSD
from klimacheck_web import sprachmodul

IST='palm_liebig_ist'
VARIANTEN={'r_1':('palm_liebig_r_1','r1'),'r_2':('palm_liebig_r_2','r2')}
PARAMETER=('gattung','x','y','hoehe','kronendurchmesser','stammdurchmesser','lai','form')


def T(schluessel,**params):
    return sprachmodul.text('cli.liebig_merge.'+schluessel,params,sprachmodul.kommandozeilensprache())


def sha(datei):
    with Path(datei).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()


def bytes_sha(inhalt):
    return hashlib.sha256(inhalt).hexdigest()


def json_bytes(d):
    return (json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def sicher(root,rel):
    p=Path(root)/rel
    if not p.resolve().is_relative_to(Path(root).resolve()) or any(x.is_symlink() for x in (p,*p.parents) if x!=x.parent):
        raise ValueError(T('unsafe_path',path=p))
    return p


def lesen(root,rel):
    return json.loads(sicher(root,rel).read_text(encoding='utf-8'))


def modellvergleich(a,b):
    """Exakte Werte nach dem Paketleser; nur der Anzeigename darf abweichen."""
    fehler=[]
    for f in fields(Standort):
        if f.name=='name':continue
        av,bv=getattr(a,f.name),getattr(b,f.name)
        gleich=np.array_equal(av,bv) if isinstance(av,np.ndarray) or isinstance(bv,np.ndarray) else av==bv
        if not gleich:fehler.append(f.name)
    if fehler:raise ValueError(T('model_mismatch',fields=', '.join(fehler)))


def manifest_lesen(projekt):
    eintraege={}
    for zeile in sicher(projekt,'MANIFEST.sha256').read_text().splitlines():
        h,trenn,rel=zeile.partition('  ')
        if not trenn or not re.fullmatch(r'[a-f0-9]{64}',h) or rel in eintraege or rel=='MANIFEST.sha256':
            raise ValueError(T('manifest_invalid'))
        sicher(projekt,rel)
        eintraege[rel]=h
    return eintraege


def manifest_pruefen(projekt):
    for rel,h in manifest_lesen(projekt).items():
        if sha(sicher(projekt,rel))!=h:raise ValueError(T('manifest_mismatch',path=projekt/rel))


def projekt_ergaenzen(original,bestehend):
    p=json.loads(original)
    p['varianten']=list(dict.fromkeys([*p.get('varianten',[]),*bestehend,*VARIANTEN]))
    return json_bytes(p)


def quellstand(projekte):
    aus={}
    for name in (IST,*(v[0] for v in VARIANTEN.values())):
        root=sicher(projekte,name)
        if not root.is_dir():raise ValueError(T('missing_project',name=name))
        dateien=[root/'projekt.json',root/'MANIFEST.sha256',*sorted((root/'paket').rglob('*'))]
        if name==IST:
            dateien += sorted((root/'varianten').rglob('*.json'))
        else:
            alt=next(alt for n,alt in VARIANTEN.values() if n==name)
            dateien.append(root/f'eingaben/ursprung/varianten/{alt}.json')
        for p in dateien:
            if p.is_file():
                rel=str(p.relative_to(projekte))
                if name==IST and rel in (f'{IST}/varianten/r_1.json',f'{IST}/varianten/r_2.json'):
                    continue
                aus[rel]=sha(sicher(projekte,rel))
    return aus


def code_stand():
    pfade=['scripts/palm_liebig_zusammenfuehren.py','core/klimacheck_core/standort.py',
           'core/klimacheck_core/szenario.py','core/klimacheck_core/palm_baum.py',
           'core/klimacheck_core/materialkatalog_v0_1.json','core/klimacheck_core/materialdatenbank.json']
    return {p:sha(REPO/p) for p in pfade}


def generator_stand():
    return {str(PALM_CSD/p):sha(PALM_CSD/p) for p in ('palm_csd/vegetation.py','palm_csd/data/tree_defaults.csv')}


def entwerfen(daten):
    projekte=sicher(Path(daten).absolute(),'projekte')
    vorher=quellstand(projekte)
    for name in (IST,*(v[0] for v in VARIANTEN.values())):
        manifest_pruefen(sicher(projekte,name))
    basis=lade_paket(sicher(projekte,f'{IST}/paket'))
    katalog=lade_katalog()
    payloads={};berichte={}
    jetzt=datetime.now(timezone.utc).isoformat(timespec='seconds')
    for name,(quelle,alt) in VARIANTEN.items():
        ziel=sicher(projekte,f'{IST}/varianten/{name}.json')
        if ziel.exists():raise ValueError(T('scenario_exists',path=ziel))
        target=lade_paket(sicher(projekte,f'{quelle}/paket'))
        n=len(basis.pflanzen)
        if target.pflanzen[:n]!=basis.pflanzen or len(target.pflanzen)<n:
            raise ValueError(T('existing_trees',name=name))
        original=lesen(projekte,f'{quelle}/eingaben/ursprung/varianten/{alt}.json')
        belag=[m for m in original['massnahmen'] if m.get('typ')=='belag']
        neue=target.pflanzen[n:]
        if any(any(k not in p for k in PARAMETER) for p in neue):
            raise ValueError(T('tree_parameters',name=name))
        massnahmen=[*belag,*(dict(p,typ='palm_baum') for p in neue)]
        szene,_=anwenden(basis,massnahmen,katalog)
        modellvergleich(szene,target)
        payloads[f'varianten/{name}.json']=json_bytes(dict(name=name,basis=IST,kopie_von='ist',
            erstellt=jetzt,massnahmen=massnahmen,
            zusammenfuehrung=dict(quellprojekt=quelle,quellpaket_sha256=vorher[f'{quelle}/paket/paket.json'])))
        berichte[name]=dict(massnahmen=dict(Counter(m['typ'] for m in massnahmen)),pflanzen=len(szene.pflanzen),
                            vergleich='alle_modellfelder_identisch_ausser_anzeigename')
    bestehend=sorted(p.stem for p in sicher(projekte,f'{IST}/varianten').glob('*.json') if p.stem!='ist')
    payloads['projekt.json']=projekt_ergaenzen(sicher(projekte,f'{IST}/projekt.json').read_bytes(),bestehend)
    if vorher!=quellstand(projekte):raise ValueError(T('source_changed'))
    return payloads,dict(schema_version=1,erstellt=jetzt,projekt=IST,quellen_sha256=vorher,
        code_commit=subprocess.run(['git','-C',str(REPO),'rev-parse','HEAD'],capture_output=True,text=True,check=True).stdout.strip(),
        code_sha256=code_stand(),generator_sha256=generator_stand(),szenarien=berichte,
        erhaltene_szenarien=bestehend,historien=len(list(sicher(projekte,f'{IST}/varianten').glob('.verlauf/*/*.json'))))


def manifest_ergaenzen(projekt,payloads):
    eintraege=manifest_lesen(projekt)
    for p in sicher(projekt,'varianten').rglob('*.json'):
        eintraege[str(p.relative_to(projekt))]=sha(p)
    eintraege.update({rel:bytes_sha(b) for rel,b in payloads.items()})
    return ''.join(f'{h}  {rel}\n' for rel,h in sorted(eintraege.items())).encode()


def neu_schreiben(p,inhalt):
    p.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as f:f.write(inhalt);f.flush();os.fsync(f.fileno())


def vorbereiten(daten,ziel):
    ziel=Path(ziel).absolute()
    if (ziel.exists() or ziel.is_symlink() or ziel.resolve().is_relative_to(REPO)
            or ziel.resolve().is_relative_to(Path(daten).resolve())
            or any(p.is_symlink() for p in ziel.parents)):
        raise ValueError(T('new_target',path=ziel))
    payloads,report=entwerfen(daten)
    projekt=Path(daten)/'projekte'/IST
    payloads['MANIFEST.sha256']=manifest_ergaenzen(projekt,payloads)
    if report['quellen_sha256']!=quellstand(Path(daten)/'projekte'):
        raise ValueError(T('source_changed'))
    report['lieferung_sha256']={rel:bytes_sha(b) for rel,b in payloads.items()}
    ziel.mkdir(parents=True,exist_ok=False)
    for rel,b in payloads.items():neu_schreiben(ziel/rel,b)
    neu_schreiben(ziel/'zusammenfuehrung.json',json_bytes(report))
    return report


@contextmanager
def sperre(projekt):
    p=sicher(projekt,'.palm-liebig-zusammenfuehrung.lock')
    fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'w') as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield


def atomar_ersetzen(p,b):
    if p.is_symlink():raise ValueError(T('unsafe_path',path=p))
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            os.fchmod(f.fileno(),stat.S_IMODE(p.stat().st_mode))
            f.write(b);f.flush();os.fsync(f.fileno());f.close()
            tmp.replace(p)
        finally:tmp.unlink(missing_ok=True)


def uebernehmen(daten,lieferung):
    projekte=Path(daten).absolute()/'projekte';projekt=sicher(projekte,IST)
    report=lesen(lieferung,'zusammenfuehrung.json')
    erwartet={'varianten/r_1.json','varianten/r_2.json','projekt.json','MANIFEST.sha256'}
    if report.get('schema_version')!=1 or report.get('projekt')!=IST or set(report.get('lieferung_sha256',{}))!=erwartet:
        raise ValueError(T('delivery_invalid'))
    payloads={rel:sicher(lieferung,rel).read_bytes() for rel in erwartet}
    if any(bytes_sha(b)!=report['lieferung_sha256'][rel] for rel,b in payloads.items()):
        raise ValueError(T('delivery_invalid'))
    if report['code_sha256']!=code_stand() or report['generator_sha256']!=generator_stand():
        raise ValueError(T('code_changed'))
    with sperre(projekt):
        ident=bytes_sha(json_bytes(report))[:20]
        backup=sicher(projekt,f'.sicherung-zusammenfuehrung/{ident}')
        aktuell=quellstand(projekte)
        for rel,h in report['quellen_sha256'].items():
            if rel in (f'{IST}/projekt.json',f'{IST}/MANIFEST.sha256'):
                p=sicher(projekte,rel)
                if sha(p) not in (h,report['lieferung_sha256'][str(p.relative_to(projekt))]):
                    raise ValueError(T('source_changed'))
            elif aktuell.get(rel)!=h:raise ValueError(T('source_changed'))
        if set(aktuell)!=set(report['quellen_sha256']):raise ValueError(T('source_changed'))
        for rel in ('varianten/r_1.json','varianten/r_2.json'):
            p=sicher(projekt,rel)
            if p.exists() and sha(p)!=report['lieferung_sha256'][rel]:
                raise ValueError(T('scenario_exists',path=p))
        alt=sicher(projekt,'projekt.json')
        if sha(alt)!=report['quellen_sha256'][f'{IST}/projekt.json']:
            alt=sicher(backup,'projekt.json')
            if not alt.exists() or sha(alt)!=report['quellen_sha256'][f'{IST}/projekt.json']:
                raise ValueError(T('backup_missing'))
        bestehend=sorted(p.stem for p in (projekt/'varianten').glob('*.json') if p.stem not in ('ist',*VARIANTEN))
        if projekt_ergaenzen(alt.read_bytes(),bestehend)!=payloads['projekt.json']:
            raise ValueError(T('delivery_invalid'))
        if all(sicher(projekt,rel).is_file() and sha(sicher(projekt,rel))==report['lieferung_sha256'][rel] for rel in erwartet):
            return dict(status='bereits_uebernommen',bericht=report)
        basis=lade_paket(sicher(projekt,'paket'));katalog=lade_katalog()
        for name,(quelle,_) in VARIANTEN.items():
            sz=json.loads(payloads[f'varianten/{name}.json'])
            if sz.get('name')!=name or sz.get('basis')!=IST:raise ValueError(T('delivery_invalid'))
            neu,_=anwenden(basis,sz['massnahmen'],katalog)
            modellvergleich(neu,lade_paket(sicher(projekte,f'{quelle}/paket')))
        # Unveränderte Originaldateien vor dem ersten Schreiben sichern.
        for rel in ('projekt.json','MANIFEST.sha256'):
            p=projekt/rel;alt=backup/rel
            if not alt.exists():
                if sha(p)!=report['quellen_sha256'][f'{IST}/{rel}']:
                    raise ValueError(T('backup_missing'))
                neu_schreiben(alt,p.read_bytes())
            elif sha(alt)!=report['quellen_sha256'][f'{IST}/{rel}']:
                raise ValueError(T('backup_invalid'))
        if aktuell!=quellstand(projekte):raise ValueError(T('source_changed'))
        for rel in ('varianten/r_1.json','varianten/r_2.json'):
            p=sicher(projekt,rel)
            if not p.exists():
                # Veröffentlichung ohne Überschreiben, auch bei konkurrierender Anlage.
                with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
                    tmp=Path(f.name)
                    try:
                        os.fchmod(f.fileno(),stat.S_IMODE((projekt/'projekt.json').stat().st_mode))
                        f.write(payloads[rel]);f.flush();os.fsync(f.fileno());f.close()
                        os.link(tmp,p)
                    finally:tmp.unlink(missing_ok=True)
        for rel in ('projekt.json','MANIFEST.sha256'):
            atomar_ersetzen(sicher(projekt,rel),payloads[rel])
        manifest_pruefen(projekt)
        for rel,h in report['quellen_sha256'].items():
            if rel not in (f'{IST}/projekt.json',f'{IST}/MANIFEST.sha256') and sha(sicher(projekte,rel))!=h:
                raise ValueError(T('source_changed'))
        neu_schreiben(backup/'zusammenfuehrung.json',json_bytes(report)) if not (backup/'zusammenfuehrung.json').exists() else None
        return dict(status='uebernommen',sicherung=str(backup),bericht=report)


def main(argv=None):
    lang=sprachmodul.argv_sprache(argv);os.environ['KC_SPRACHE']=lang
    p=argparse.ArgumentParser(description=T('description'))
    p.add_argument('--daten',type=Path,required=True,help=T('data_help'))
    p.add_argument('--sprache',choices=('de','en'),default=lang)
    gruppe=p.add_mutually_exclusive_group(required=True)
    gruppe.add_argument('--vorbereiten',type=Path,help=T('prepare_help'))
    gruppe.add_argument('--uebernehmen',type=Path,help=T('apply_help'))
    args=p.parse_args(argv)
    try:
        if args.vorbereiten:
            report=vorbereiten(args.daten,args.vorbereiten)
            print(T('prepared',path=args.vorbereiten))
            print(json.dumps(report['szenarien'],ensure_ascii=False,indent=2))
        else:
            result=uebernehmen(args.daten,args.uebernehmen)
            print(T('applied',status=result['status'],project=IST))
        return 0
    except (ValueError,OSError,KeyError,TypeError) as e:
        print(T('error',error=str(e)),file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
