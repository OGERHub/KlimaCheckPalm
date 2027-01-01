#!/usr/bin/env python3
"""Beide KlimaCheck-Handbücher als Markdown und PDF aus einem Quellsnapshot bauen.

Aufruf: python3 scripts/handbuch_bauen.py [--sprache de|en|alle] [--streng-sprache]
Prüfung: python3 scripts/handbuch_bauen.py --pruefen
Quellenabgleich: python3 scripts/handbuch_quellen.py --schreiben
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import html
import json
import os
from pathlib import Path
import re
import runpy
import shutil
import subprocess
import sys
import tempfile
import uuid
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET

from handbuch_modell import (anker_pruefen, grafikpaar, klartext, konfiguration_pruefen, lauf,
                            lesen_json, pandoc, pfad_slug, sha, slug, svg_sprache, wandern, bereich)
from handbuch_renderer import markdown, pdf, pruefe_pdf

ROOT=Path(__file__).resolve().parents[1]
CONFIG='docs/handbuch/handbuch_quellen.json'
TITEL={'band1':{'de':'Nutzerhandbuch','en':'User manual'},
       'band2':{'de':'Administrations- und Methodenhandbuch','en':'Administration and methods manual'}}
PARTS={'I':('System, Aufbau und Materialien','System, architecture and materials'),
       'II':('Installation und Betrieb','Installation and operation'),
       'III':('Physik und Methoden','Physics and methods'),
       'IV.1':('Anwendung und Unterricht','Application and teaching'),
       'IV':('Standort, Eingaben und Auswertung','Sites, inputs and analysis'),
       'V':('Administration und Laufverwaltung','Administration and run management'),
       'VI':('Material- und Werkzeugreferenz','Material and tool reference')}
ORDER1=['M04','M08','M06','M09','M07','M05','M03','M27','M36']
ORDER2=['M01','M02','M18','M30','M33','M13','M14','M15','M16','M11','M12','M03','M22','M23','M24','M25','M26','M27','M28','M29',*ORDER1[:6],'M19','M20','M21','M31','M32','M34','M35','M36','M08','M09','M10','M17','M37','M38']
SUFFIX={'.md','.py','.sh','.json','.bib','.svg','.png','.drawio','.css','.tex','.lua','.in','.txt','.toml','.yml','.yaml','.html','.js','.patch','.csv'}
EXCLUDED={'__pycache__','.git','.venv','node_modules','out','legacy','staende','aktuell'}


def repo_files(root):
    out=[]
    for top in ('core','web','scripts','docs','spec','install','site','validation'):
        for p in (root/top).rglob('*'):
            rel=p.relative_to(root)
            if rel.parts[:2] == ('validation','daten'):continue
            if any(part in EXCLUDED or part.startswith('.gen-') for part in rel.parts):continue
            if p.is_file() and not p.is_symlink() and p.suffix.lower() in SUFFIX:
                out.append(rel.as_posix())
    out += [p.name for p in root.iterdir() if p.is_file() and (p.suffix=='.md' or p.name in ('LICENSE','LICENSE-DOKU','VERSION'))]
    return sorted(set(out))


def hashes(root, paths):
    return {p:sha((root/p).read_bytes()) for p in paths}


def snapshot(root, ziel):
    paths=repo_files(root);before=hashes(root,paths)
    for rel in paths:
        dest=ziel/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/rel,dest)
    if paths!=repo_files(root) or hashes(root,paths)!=before or hashes(ziel,paths)!=before:
        raise ValueError('Quellen während des Snapshots geändert; keine Ausgabe übernommen')
    return before


@contextmanager
def sperre(ziel, lesen=False):
    ziel.mkdir(parents=True,exist_ok=True)
    with (ziel/'.handbuch.lock').open('a') as f:
        operation=fcntl.LOCK_SH if lesen else fcntl.LOCK_EX
        try:fcntl.flock(f,operation|fcntl.LOCK_NB)
        except BlockingIOError:
            print('Handbuchziel belegt; warte auf Freigabe.',flush=True);fcntl.flock(f,operation)
        try:yield
        finally:fcntl.flock(f,fcntl.LOCK_UN)


def gitmeta(root):
    commit=lauf(['git','-C',root,'rev-parse','HEAD']).strip()
    tracked=set(lauf(['git','-C',root,'ls-files']).splitlines())
    dirty=bool(lauf(['git','-C',root,'status','--porcelain','--untracked-files=no']).strip())
    remote=lauf(['git','-C',root,'config','--get','remote.origin.url']).strip()
    if remote.startswith('git@'):remote='https://'+remote[4:].replace(':','/',1)
    u=urlsplit(remote)
    base=f'https://{u.hostname}{u.path.removesuffix(".git")}/blob/{commit}/' if u.hostname else ''
    return commit,tracked,dirty,base


def preprocessing(text, qid, diagram_start=0):
    text=re.sub(r'<!--.*?-->','',text,flags=re.S)
    text=re.sub(r'<details[^>]*>\s*<summary>(.*?)</summary>',lambda m:'\n\n**'+re.sub('<[^>]+>','',m[1])+'**\n\n',text,flags=re.S)
    text=re.sub(r'</?details[^>]*>','',text)
    if qid=='M17':
        names=iter(('pfade','ablauf','zustaende','sicherungspunkte')[diagram_start:])
        def diagram(m):
            name=next(names)
            return f'\n![{name}](laufverwaltung_{name}.svg)\n'
        text=re.sub(r'```mermaid\s*\n.*?```',diagram,text,flags=re.S)
    return text


def quellteile(root,q,lang,band,streng,manifest):
    byid={b['id']:b for b in q['bloecke']}
    emitted=set()
    for b in q['bloecke']:
        if b.get('pfad',q['pfad'])!=q['pfad']:continue
        if b['sprache']=='en':continue
        if band not in b['zielbaende']:continue
        chosen=b;fallback=False
        if lang=='en' and b['sprache']=='de':
            g=b['gegenfassung']
            chosen=byid.get(g['block']) if g else None
            if chosen:
                path=chosen.get('pfad',q['pfad'])
                content=(root/path).read_text()
                bound=re.search(r'<!-- source-sha256: ([0-9a-f]{64}) -->',content)
                if bound and bound[1]!=q['datei_sha256']:chosen=None
            if chosen is None:
                fallback=True;chosen=b
                info={'quelle':q['pfad'],'block':b['id'],'band':band,'sprache':lang}
                manifest['sprachrueckfaelle'].append(info)
                if streng:raise ValueError(f'{q["id"]}/{b["id"]}: englische Gegenfassung fehlt oder ist veraltet')
        path=chosen.get('pfad',q['pfad']);text=(root/path).read_text()
        chunk=bereich(text,chosen['adresse'],q['id']+'/'+chosen['id'])[2]
        original=bereich((root/q['pfad']).read_text(),b['adresse'],q['id']+'/'+b['id'])[2]
        manifest['blockzuordnungen'].append({'quelle':q['id'],'block':b['id'],'gegenblock':chosen['id'],
              'band':band,'sprache':lang,'pfad':path,'zielabschnitt':b['zielabschnitt'],'sha256':sha(chunk)})
        if chosen['id'] not in emitted:
            emitted.add(chosen['id'])
            yield b,chosen,path,chunk,original,fallback


def attr_nodes(ast):
    for node in wandern(ast['blocks']):
        if node.get('t')=='Header':yield node,node['c'][1]
        elif node.get('t') in ('Span','Div'):yield node,node['c'][0]


def raw_anker(ast):
    for node in list(wandern(ast['blocks'])):
        if node.get('t') in ('RawBlock','RawInline') and node['c'][0]=='html':
            s=node['c'][1]
            m=re.fullmatch(r'\s*<a\s+(?:name|id)=["\']([^"\']+)["\']\s*>\s*</a>\s*',s)
            if m:
                ident=m[1]
                node.clear();node.update({'t':'Span','c':[[ident,[],[]],[]]})
                # Ein RawBlock muss weiterhin ein Block sein.
                if node in ast['blocks']:
                    j=ast['blocks'].index(node);ast['blocks'][j]={'t':'Para','c':[node]}
            elif s.strip() in ('<br>','<br/>','<br />'):
                node.clear();node.update({'t':'LineBreak'})


def collect_bib(root,config,books,manifest):
    sys.path.insert(0,str(root/'scripts'))
    from literatur import read_bib,apa
    bib={b['key']:b for b in read_bib(root/'docs/literatur/literatur.bib')}
    expr=re.compile(r'(?<![\w:])(?:'+ '|'.join(sorted((re.escape(k) for k in bib),key=len,reverse=True))+r')(?![\w:])')
    structured=[]
    def walk(v,p,pointer=''):
        if isinstance(v,dict):
            for k,x in v.items():walk(x,p,pointer+'/'+str(k).replace('~','~0').replace('/','~1'))
        elif isinstance(v,list):
            for i,x in enumerate(v):walk(x,p,pointer+'/'+str(i))
        elif isinstance(v,str):
            for key in set(expr.findall(v)):
                structured.append({'bibtex_key':key,'quellpfad':p,'json_pointer':pointer,'belegtext':v,'block_id':'katalog','zielbaende':['band1','band2']})
    for p in ('core/klimacheck_core/materialdatenbank.json','web/klimacheck_web/parameter.json'):
        walk(lesen_json(root/p),p)
    manifest['zitate'].extend(structured)
    for name,item in books.items():
        band,lang=name.split('.')
        keys={x['bibtex_key'] for x in structured if band in x['zielbaende']}
        # Literatur wird aus den ausgewählten Blöcken und vor Ersatz von M05 gesammelt.
        for rec in item['rohtexte']:
            for key in re.findall(r'literatur(?:\.en)?\.md#([\w-]+)',rec['text']):
                if key not in bib:raise ValueError(f'Unbekannte Literaturkennung {key} in {rec["pfad"]}')
                keys.add(key);manifest['zitate'].append({'bibtex_key':key,'quellpfad':rec['pfad'],
                    'json_pointer':None,'belegtext':'literatur.md#'+key,'block_id':rec['block'], 'zielbaende':[band]})
        item['blocks'].append({'t':'Header','c':[1,['literatur',[],[]],[{'t':'Str','c':'Literatur' if lang=='de' else 'References'}]]})
        for key in sorted(keys):
            blocks=pandoc(apa(bib[key]))['blocks']
            item['blocks'].append({'t':'Div','c':[['lit_'+key,[],[]],blocks]})
        item['bibkeys']=keys


def kataloge(root,lang):
    code="import runpy,sys,json;d=runpy.run_path(sys.argv[1]);lang=sys.argv[2];print(json.dumps([d['groessen_erklaert'](lang),d['eingaben_erklaert'](lang),d['eingaben_erklaert'](lang,'verwaltung'),d['belaege_erklaert'](lang)]))"
    env=dict(os.environ,PYTHONPATH=f'{root}/core:{root}/web:{root}/scripts',PYTHONDONTWRITEBYTECODE='1')
    r=subprocess.run([sys.executable,'-B','-c',code,str(root/'web/hilfe_bauen.py'),lang],env=env,capture_output=True,text=True)
    if r.returncode:raise ValueError('Katalogvorstufe fehlgeschlagen: '+r.stderr[-4000:])
    return json.loads(r.stdout)


def modelle(root,config,sprachen,streng,manifest):
    books={};allmaps={}
    for lang in sprachen:
        cat=kataloge(root,lang)
        for band in ('band1','band2'):
            name=band+'.'+lang;blocks=[];mapping={};sources=[];roh=[];header_counts=Counter()
            books[name]={'blocks':blocks,'map':mapping,'sources':sources,'rohtexte':roh,'lang':lang}
            qs={q['id']:q for q in config['quellen']}
            order=ORDER1 if band=='band1' else ORDER2
            done=set();groups=set()
            for qid in order:
                q=qs[qid]
                for b,g,path,text,original,fallback in quellteile(root,q,lang,band,streng,manifest):
                    if (qid,b['id']) in done:continue
                    done.add((qid,b['id']))
                    if band=='band2' and order.count(qid)>1:
                        # M08/M09 kommen disjunkt im Anwendungs- und Verwaltungsteil vor.
                        first=order.index(qid)==order.index(qid) and (qid,'app') not in groups
                        if qid in ('M08','M09'):
                            phase='IV.1' if (qid,'admin') not in groups and (qid,'appdone') not in groups else 'V'
                            if b['zielabschnitt']!=phase:
                                done.remove((qid,b['id']));continue
                    section=b['zielabschnitt']
                    if band=='band2' and section not in groups:
                        title=PARTS[section][lang=='en'];blocks.append({'t':'Header','c':[1,['teil-'+section.lower().replace('.','-'),[],[]],[{'t':'Str','c':title}]]});groups.add(section)
                    diagram_start=0
                    if qid=='M17':
                        full=(root/path).read_text();start=bereich(full,g['adresse'],g['id'])[0]
                        diagram_start=len(re.findall(r'```mermaid',full[:start]))
                    ast=pandoc(preprocessing(text,qid,diagram_start));raw_anker(ast)
                    de=pandoc(preprocessing(original,qid,diagram_start));raw_anker(de)
                    de_heads=[n for n in wandern(de['blocks']) if n.get('t')=='Header']
                    en_heads=[n for n in wandern(ast['blocks']) if n.get('t')=='Header']
                    for i,node in enumerate(en_heads):
                        old=node['c'][1][0]
                        deold=de_heads[i]['c'][1][0] if i<len(de_heads) else old
                        ident=pfad_slug(q['pfad'])+'--'+deold
                        header_counts[ident]+=1
                        if header_counts[ident]>1:ident+='--'+str(header_counts[ident])
                        node['c'][1][0]=ident
                        node['c'][0]=min(6,node['c'][0]+(1 if band=='band2' else 0))
                        for sourcepath in (q['pfad'],path):
                            mapping[(sourcepath,old)]=ident;mapping[(sourcepath,deold)]=ident
                        mapping[(path,slug(klartext(node['c'][2])))]=ident
                        for dn in (de_heads[i:i+1] if i<len(de_heads) else []):
                            mapping[(q['pfad'],slug(klartext(dn['c'][2])))]=ident
                    for node,attr in attr_nodes(ast):
                        if node['t']=='Header' or not attr[0]:continue
                        old=attr[0];ident=pfad_slug(q['pfad'])+'--'+old
                        header_counts[ident]+=1
                        if header_counts[ident]>1:ident+='--'+str(header_counts[ident])
                        attr[0]=ident;mapping[(q['pfad'],old)]=ident;mapping[(path,old)]=ident
                    start=pfad_slug(q['pfad'])+'--anfang'
                    if (q['pfad'],'') not in mapping:
                        blocks.append({'t':'Div','c':[[start,[],[]],[]]})
                        mapping[(q['pfad'],'')]=start;mapping[(path,'')]=start
                    if fallback:
                        notice='Deutsche Gegenfassung: englischer Block fehlt oder ist geändert.' if lang=='de' else 'German fallback: the English block is missing or out of date.'
                        ast['blocks'].insert(0,{'t':'Para','c':[{'t':'Strong','c':[{'t':'Str','c':notice}]}]})
                    for block in ast['blocks']:
                        for node in wandern(block):
                            if node.get('t') in ('Link','Image'):
                                node['_quelle']=path
                        blocks.append(block)
                    roh.append({'pfad':path,'block':b['id'],'text':text})
                    sources.append((qid,b['id']))
                if qid in ('M08','M09'):groups.add((qid,'appdone'))
                # Schlussliteratur auch dann sammeln, wenn ihre eigene Darstellung entfällt.
                if qid=='M05':
                    for b in q['bloecke']:
                        if b['auslassungsgrund'] and 'Zitate vor Ersatz' in b['auslassungsgrund']:
                            p=b.get('pfad',q['pfad']);roh.append({'pfad':p,'block':b['id'],'text':bereich((root/p).read_text(),b['adresse'],b['id'])[2]})
            katalog=cat[0]+cat[1]+(cat[2].replace('id="eingaben"','id="eingaben-verwaltung"') if band=='band2' else '')+cat[3]
            # HTML-Leser erhält Zeilenanker als Span innerhalb der ersten Tabellenzelle.
            katalog=re.sub(r'<tr id="([^"]+)"><td>',lambda m:'<tr><td><span id="'+m[1]+'"></span>',katalog)
            casts=pandoc(katalog,'html');raw_anker(casts)
            for block in casts['blocks']:
                for node in wandern(block):
                    if node.get('t') in ('Image','Link'):node['_quelle']='web/klimacheck_web/static/index.html'
                blocks.append(block)
            allmaps[name]=mapping
    collect_bib(root,config,books,manifest)
    return books


def normalpfad(source,target):
    if target.startswith('/groessen/'):
        return 'web/klimacheck_web/static/groessen/'+Path(urlsplit(target).path).name
    if target.startswith('/static/'):
        return 'web/klimacheck_web/static/'+urlsplit(target).path[8:]
    return os.path.normpath(str(Path(source).parent/unquote(urlsplit(target).path))).replace(os.sep,'/')


def asset(root,generation,source,url,lang,assets,katalog):
    p=normalpfad(source,url)
    original=root/p
    if not original.is_file():raise ValueError(f'Grafik fehlt: {source}: {url} -> {p}')
    data=original.read_bytes();ext=original.suffix.lower()
    if ext=='.svg':
        pair=original.with_suffix('.drawio')
        data=svg_sprache(original,lang,katalog,pair if pair.is_file() else None).encode()
    name=sha(data)[:20]+ext;dest=generation/'grafiken'/name;dest.parent.mkdir(exist_ok=True)
    if not dest.exists():
        dest.write_bytes(data)
        if ext=='.svg':lauf(['rsvg-convert','--format=pdf','--output',dest.with_suffix('.pdf'),dest])
    assets[p]={'pfad':p,'sha256':sha(original.read_bytes()),'ausgabe':dest.relative_to(generation).as_posix(),'sprache':lang}
    return dest.relative_to(generation).as_posix()


def verweise(root,generation,config,books,manifest,repo_url,tracked):
    assets={};belege={};links=[]
    allsource={q['pfad']:q for q in config['quellen']}
    for q in config['quellen']:
        for p in q.get('gegenfassungen_sha256',{}):allsource[p]=q
    rawanchors={}
    def sourceanchors(p):
        if p not in rawanchors:
            text=(root/p).read_text();a=pandoc(text)
            rawanchors[p]={n['c'][1][0] for n in wandern(a['blocks']) if n.get('t')=='Header'}
            rawanchors[p].update(re.findall(r'<(?:a|span)\s+(?:id|name)=["\']([^"\']+)',text))
            rawanchors[p].update(slug(klartext(n['c'][2])) for n in wandern(a['blocks']) if n.get('t')=='Header')
            # Die Onlinehilfe hat zusätzlich feste redaktionelle Aliasanker.
            if p.startswith('docs/web/'):
                sys.path.insert(0,str(root/'web'))
                import hilfe_bauen
                for title,alias in hilfe_bauen.ABSCHNITTSANKER.items():
                    if title in text:rawanchors[p].add(alias)
        return rawanchors[p]
    for name,item in books.items():
        band,lang=name.split('.');katalog=lesen_json(root/f'web/klimacheck_web/i18n/{lang}.json')
        available={a[0] for _,a in attr_nodes({'blocks':item['blocks']}) if a[0]}
        for node in wandern(item['blocks']):
            t=node.get('t')
            if t not in ('Link','Image'):continue
            c=node['c'];url=c[-1][0];source=node.pop('_quelle','docs/literatur/literatur.md')
            if t=='Image':
                if not klartext(c[1]):raise ValueError(f'{source}: Grafik ohne Alternativtext')
                c[-1][0]=asset(root,generation,source,url,lang,assets,katalog);continue
            parsed=urlsplit(url)
            if parsed.scheme in ('http','https','mailto'):
                if parsed.scheme in ('http','https') and not parsed.hostname:raise ValueError(f'Ungültige externe URI: {url}')
                links.append({'klasse':'L8','quelle':source,'ziel':url});continue
            if parsed.scheme:raise ValueError(f'Unzulässiger lokaler URI-Typ: {url}')
            fragment=unquote(parsed.fragment)
            if url.startswith('/') and not url.startswith('/groessen/'):
                if fragment and fragment in available:c[-1][0]='#'+fragment
                else:c[-1][0]='https://palm.spatialmodeling.org'+url
                links.append({'klasse':'L6','quelle':source,'ziel':url});continue
            if not parsed.path:
                if fragment in ('literatur',) or fragment.startswith(('par_','thema_','lit_')):
                    c[-1][0]='#'+fragment;continue
                p=source
            else:p=normalpfad(source,url)
            # Veröffentlichte Buchgenerationen sind bewusst kein Teil des Quellsnapshots.
            # Ihre versionierten Downloads bleiben mit dem tatsächlichen Quellcommit verknüpft.
            if p.startswith('docs/handbuch/staende/') and p in tracked:
                c[-1][0]=repo_url+p+('#'+parsed.fragment if parsed.fragment else '')
                links.append({'klasse':'L7','quelle':source,'ziel':url,
                              'grund':'Versionierte Handbuchausgabe außerhalb des Quellsnapshots'})
                continue
            if p.startswith('../') or not (root/p).exists():raise ValueError(f'Lokaler Verweis fehlt: {source}: {url} -> {p}')
            if Path(p).name in ('literatur.md','literatur.en.md') and fragment:
                if fragment not in item['bibkeys']:raise ValueError(f'Zitat nicht im Band: {fragment}')
                c[-1][0]='#lit_'+fragment;links.append({'klasse':'L4','quelle':source,'ziel':url});continue
            canonical=allsource.get(p,{}).get('pfad',p)
            candidates=[(p,fragment),(canonical,fragment)]
            dest=next((item['map'][k] for k in candidates if k in item['map']),None)
            if dest:
                c[-1][0]='#'+dest;links.append({'klasse':'L1','quelle':source,'ziel':url,'anker':dest});continue
            other=books.get('band2.'+lang)
            dest=next((other['map'][k] for k in candidates if other and k in other['map']),None)
            if band=='band1' and dest:
                c[-1][0]='band2.'+lang+'.md#'+dest
                c[1]+=[{'t':'Space'},{'t':'Str','c':'(Band 2)' if lang=='de' else '(Volume 2)'}]
                links.append({'klasse':'L3','quelle':source,'ziel':url,'anker':dest});continue
            if fragment and Path(p).suffix=='.md' and fragment not in sourceanchors(p):
                # Bestehende deutsche Links in Übersetzungen können auf den deutschen
                # Kapitelanker zielen; er wird am kanonischen Original geprüft.
                if canonical==p or fragment not in sourceanchors(canonical):
                    raise ValueError(f'Fragment fehlt im Original: {source}: {url}')
            klasse='L2/L7' if canonical in allsource else 'L7'
            if (root/p).is_file():
                target=generation/'belege'/p;target.parent.mkdir(parents=True,exist_ok=True)
                if not target.exists():shutil.copyfile(root/p,target)
                c[-1][0]=target.relative_to(generation).as_posix()
                belege[p]={'pfad':p,'sha256':sha((root/p).read_bytes()),'ausgabe':c[-1][0],
                           'commit_verweis':repo_url+p if p in tracked else None}
            else:
                c[-1][0]=repo_url+p
            links.append({'klasse':klasse,'quelle':source,'ziel':url,'grund':'Explizit ausgelassener Bereich bzw. Repository-Beleg'})
        item['ast']={'pandoc-api-version':pandoc('')['pandoc-api-version'],'meta':{},'blocks':item['blocks']}
        item['anker']=anker_pruefen(item['ast'])
    manifest['verweise']=links;manifest['belege']=list(belege.values());manifest['grafiken']=list(assets.values())


def manifest_pruefen(root,ziel):
    current=ziel/'aktuell';m=lesen_json(current/'handbuch_manifest.json')
    now=hashes(root,list(m['quellen_sha256']))
    if now!=m['quellen_sha256']:raise ValueError('Quellstand seit dem Buchbau geändert')
    for p,h in m['ausgaben_sha256'].items():
        if not (current/p).is_file() or sha((current/p).read_bytes())!=h:raise ValueError(f'Ausgabe fehlt/geändert: {p}')
    print(f'Handbuch geprüft: {m["lauf_id"]}, {len(m["ausgaben_sha256"])} gebundene Dateien')
    return m


def bauen(root,ziel,sprachen,streng,pruefung_spaeter=False):
    laufid=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+str(os.getpid())+'-'+uuid.uuid4().hex[:8]
    staging=ziel/('.gen-'+laufid);link=ziel/('.aktuell-'+laufid+'.neu')
    staging.mkdir()
    try:
        with tempfile.TemporaryDirectory(prefix='kc-handbuch-snapshot-') as tmp:
            snap=Path(tmp)/'SNAP';snap.mkdir();before=snapshot(root,snap)
            config=lesen_json(snap/CONFIG);konfiguration_pruefen(snap,config)
            import jsonschema
            jsonschema.validate(config,lesen_json(snap/'docs/handbuch/handbuch_quellen.schema.json'))
            commit,tracked,dirty,url=gitmeta(root)
            m={'schema_version':'1','lauf_id':laufid,'titel':TITEL,'produktversion':runpy.run_path(str(snap/'web/klimacheck_web/version.py'))['VERSION'],
               'quellcommit':commit,'arbeitsbaum_abweichend':dirty,'bauzeit_utc':datetime.now(timezone.utc).isoformat(),
               'sprachen':sprachen,'quellen_sha256':before,'blockzuordnungen':[],'sprachrueckfaelle':[],
               'zitate':[],'grafikpaare':[],'lizenzen':[],'renderer':{},'schriften':[], 'pruefungen':{},'ausgaben_sha256':{}}
            # Isolierte Vorstufe; sie darf niemals die versionierte Referenz überschreiben.
            for lang in sprachen:
                target=Path(tmp)/('materialien.'+lang+'.md')
                env=dict(os.environ,PYTHONPATH=f'{snap}/core:{snap}/web:{snap}/scripts')
                r=subprocess.run([sys.executable,'-B',str(snap/'scripts/gui_materialliste.py'),'--sprache',lang,'--ziel',str(target)],env=env,capture_output=True,text=True)
                if r.returncode:raise ValueError('Materialvorstufe: '+r.stderr)
                original=snap/('docs/literatur/gui-materialien.md' if lang=='de' else 'docs/literatur/gui-materialien.en.md')
                if original.read_bytes()!=target.read_bytes():raise ValueError(f'Materialreferenz {lang} nicht aktuell')
            for name in ('pfade','ablauf','zustaende','sicherungspunkte'):
                d=f'docs/laufverwaltung_{name}.drawio';s=f'docs/laufverwaltung_{name}.svg'
                grafikpaar(snap/d,snap/s);m['grafikpaare'].append({'drawio':d,'svg':s,'sha256_drawio':before[d],'sha256_svg':before[s],'quellblock':'M17/'+name})
            books=modelle(snap,config,sprachen,streng,m)
            verweise(snap,staging,config,books,m,url,tracked)
            logo_assets={}
            logo_rel=asset(snap,staging,'README.md','docs/logo/kc_logo.png','de',logo_assets,{})
            m['grafiken'].extend(logo_assets.values())
            for name,item in books.items():
                lang=item['lang'];band=name.split('.')[0];ast=item['ast']
                title='KlimaCheck · '+TITEL[band][lang]
                ast['meta']={'title':{'t':'MetaString','c':title},'lang':{'t':'MetaString','c':lang},
                    'date':{'t':'MetaString','c':m['bauzeit_utc'][:10]},
                    'subtitle':{'t':'MetaString','c':f"Version {m['produktversion']} · {commit}"+(' · Arbeitsbaum' if dirty and lang=='de' else ' · working tree' if dirty else '')}}
                print(f'Baue {name}: {len(item["anker"])} Ziele, {len(item["sources"])} Quellblöcke',flush=True)
                markdown(ast,staging/(name+'.md'))
            print('Alle vier Markdown-Bücher geschrieben.' if len(books)==4 else 'Markdown-Bücher geschrieben.',flush=True)
            for name,item in books.items():
                ast=item['ast']
                print('Setze PDF: '+name,flush=True)
                work=Path(tmp)/name;work.mkdir()
                druck=pdf(ast,staging/(name+'.pdf'),work,logo=staging/logo_rel)
                if pruefung_spaeter:
                    checks={'status':'PDF-Abnahme auf Auftrag der Projektleitung zurückgestellt'}
                else:
                    if druck['fehlende_zeichen']:raise ValueError(f'{name}: Fehlende Druckzeichen: {druck["fehlende_zeichen"][:8]}')
                    checks=pruefe_pdf(staging/(name+'.pdf'),item['anker'])
                checks['satzwarnungen']=druck
                m['pruefungen'][name]=checks
                shutil.copyfile(work/(name+'.log'),staging/(name+'.druck.log'))
            for lic in ('LICENSE','LICENSE-DOKU'):
                shutil.copyfile(snap/lic,staging/lic);m['lizenzen'].append({'pfad':lic,'sha256':before[lic]})
            (staging/'HERKUNFT.md').write_text('# Herkunft / Provenance\n\nKlimaCheck-Dokumentation: CC BY 4.0 (LICENSE-DOKU). Softwarebelege: AGPL-3.0-or-later (LICENSE).\nQuellen, fremde Urheberhinweise und Original-Lizenzen bleiben in den beigefügten Belegen erhalten.\n\nCommit: '+commit+'\n\nDie genaue Quell- und Grafikbindung steht in handbuch_manifest.json. Ein technischer Bau ersetzt keine fachliche oder wissenschaftliche Abnahme.\n')
            m['renderer']={x:lauf([x,'--version']).splitlines()[0] for x in ('pandoc','xelatex','rsvg-convert')}
            for family in ('DejaVu Serif','DejaVu Sans','DejaVu Sans Mono'):
                fp=Path(lauf(['fc-match','-f','%{file}',family]).strip());m['schriften'].append({'familie':family,'dateiname':fp.name,'sha256':sha(fp.read_bytes())})
            if repo_files(root)!=sorted(before) or hashes(root,list(before))!=before:raise ValueError('Quellen während des Baus geändert; Vorgängergeneration bleibt erhalten')
            for p in staging.rglob('*'):
                if p.is_file():m['ausgaben_sha256'][p.relative_to(staging).as_posix()]=sha(p.read_bytes())
            (staging/'handbuch_manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n')
            for p in staging.rglob('*'):
                if p.is_file():
                    with p.open('rb') as f:os.fsync(f.fileno())
            dest=ziel/'staende'/(laufid+'-'+sha(json.dumps(before,sort_keys=True))[:10]);dest.parent.mkdir(exist_ok=True)
            os.replace(staging,dest)
            link.symlink_to(dest.relative_to(ziel),target_is_directory=True);os.replace(link,ziel/'aktuell')
            fd=os.open(ziel,os.O_RDONLY);os.fsync(fd);os.close(fd)
            print('Handbuch übernommen: '+str(ziel/'aktuell'),flush=True)
            return m
    finally:
        if staging.exists() and not list(staging.glob('band*.md')):shutil.rmtree(staging)
        link.unlink(missing_ok=True)


def main(argv=None):
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ziel',type=Path,default=ROOT/'docs/handbuch')
    p.add_argument('--sprache',choices=('de','en','alle'),default='alle')
    p.add_argument('--streng-sprache',action='store_true')
    p.add_argument('--pruefen',action='store_true')
    p.add_argument('--pruefung-spaeter',action='store_true',help='PDFs ausgeben, PDF-Abnahme im Manifest als ausstehend vermerken')
    a=p.parse_args(argv);ziel=a.ziel.resolve()
    try:
        with sperre(ziel,a.pruefen):
            if a.pruefen:manifest_pruefen(ROOT,ziel)
            else:bauen(ROOT,ziel,['de','en'] if a.sprache=='alle' else [a.sprache],a.streng_sprache,a.pruefung_spaeter)
    except (ValueError,OSError) as e:
        print('Handbuchbau fehlgeschlagen: '+str(e),file=sys.stderr);return 1
    return 0

if __name__=='__main__':sys.exit(main())
