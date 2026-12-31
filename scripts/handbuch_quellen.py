#!/usr/bin/env python3
"""Quellenregister M01–M38 nach dem beschlossenen Handbuchkonzept abgleichen.

Schreibt mit --schreiben explizite Grenzen und Hashes, die der Bau nur noch liest.
Eine Sprach-/Bandzuordnung wird hier aus dem redaktionellen Register abgeleitet,
nicht beim Rendern aus Überschriftensprache geraten.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
from handbuch_modell import adresse, quellkopf, sha

ROOT = Path(__file__).resolve().parents[1]
PFAD = ROOT / 'docs/handbuch/handbuch_quellen.json'
PFADE = '''README.md
ARCHITECTURE.md
SCIENCE.md
docs/web/de/kurzanleitung.md
docs/web/de/anleitung.md
docs/web/de/betriebsanleitung.md
docs/web/de/handreichung-schulhof.md
docs/web/de/zugaenge.md
docs/web/de/unterrichtsprofile.md
docs/web/de/adminhilfe.md
docs/web/de/netzbetrieb.md
docs/web/de/datenschutz.md
install/README.md
docs/installationsanalyse.md
docs/installations-netz.md
docs/verteilter-betrieb.md
docs/laufverwaltung.md
docs/ablage.md
site/README.md
docs/opendata-abruf.md
docs/auswertung-konzept.md
docs/meteo-schnittstelle.md
docs/palm/antrieb-wege.md
docs/palm/eigene-physik.md
docs/palm/methode-les-tagesgang.md
docs/palm/begruenung.md
docs/palm/schattenkontext.md
docs/palm/palm-source-corrections.md
docs/palm/experten-referenzfaelle.md
docs/materialdatenbank.md
spec/standortpaket.md
spec/fallrezept.md
spec/materialeditor.md
spec/modellexport.md
spec/run-report.md
spec/vergleichsbericht.md
docs/literatur/gui-materialien.md
docs/werkzeuge.md'''.splitlines()
GRUPPEN = {1:'I',2:'I',3:'III',10:'V',11:'II',12:'II',13:'II',14:'II',15:'II',16:'II',17:'V',18:'I',19:'IV',20:'IV',21:'IV',22:'III',23:'III',24:'III',25:'III',26:'III',27:'III',28:'III',29:'III',30:'I',31:'IV',32:'IV',33:'I',34:'IV',35:'IV',36:'IV',37:'VI',38:'VI'}
ANWENDUNG = [4,8,6,9,7,5]


def en_pfad(p):
    return p.replace('/de/', '/en/') if '/de/' in p else p[:-3]+'.en.md'


def teile(text):
    heads = quellkopf(text)
    grenzen = {0, len(text), *(h[0] for h in heads)}
    if heads and heads[0][0] > 0:
        grenzen.discard(heads[0][0])
    # Der Bildprompt ist eine ausdrückliche Auslassung, kein EN-Kapitel.
    for marker in ('<details><summary>Bildprompt', '<details><summary>Image prompt', '<details><summary>Site diagram prompt'):
        i = text.find(marker)
        if i >= 0:
            j = text.find('</details>', i)
            if j < 0: raise ValueError('Bildprompt ohne Ende')
            grenzen.update((i, j+len('</details>')))
    # Die aktuell gültige Spezifikation aus dem historischen Versuchsteil.
    for marker in ('  - Seit dem 21.12.2026', '  - Since 21 December 2026', '3. **Reihenfolge der Adapter', '4. **Grenze für alle Punktquellen', '3. **Adapter order', '4. **Limitation for all point sources', '3. **Adapter sequence', '4. **Limit for all point sources', '7. **`winddamp`'):
        if marker in text: grenzen.add(text.index(marker))
    starts = sorted(grenzen)
    out = []
    for a,b in zip(starts, starts[1:]):
        kontext = []
        for pos,level,title,_ in heads:
            if pos > a: break
            kontext = [x for x in kontext if x[0] < level] + [(level,title)]
        if not text[a:b].strip() and out:
            prev=out[-1];out[-1]=(prev[0],b,prev[2]);continue
        if not kontext and heads:kontext=[(heads[0][1],heads[0][2])]
        out.append((a,b,[x[1] for x in kontext]))
    return out


def zuordnung(n, titles, chunk):
    h = titles[-1] if titles else ''
    h2 = next((t for t in titles if re.match(r'^\d+\.', t)), h)
    sec = re.match(r'^(\d+)', h2)
    num = int(sec[1]) if sec else None
    raus = None
    if n == 2 and 'Frühere Veröffentlichungspraxis' in ' / '.join(titles): raus='Abgelöste Veröffentlichungspraxis'
    if n == 5 and h == 'Literatur': raus='Zitate vor Ersatz durch das Bandliteraturverzeichnis sammeln'
    if n == 9 and ('<details><summary>Bildprompt' in chunk or '<details><summary>Image prompt' in chunk or '<details><summary>Site diagram prompt' in chunk): raus='Redaktioneller Bildprompt'
    if n == 11 and 'Zugang von außen: Optionen' in ' / '.join(titles): raus='Abgelöster Vor-Konten-Plan'
    if n == 14 and 'Festgestellte und behobene Inkonsistenzen' in ' / '.join(titles): raus='Erledigte Fehlerchronik'
    if n == 15 and 'Prüfung der Implementierung' in ' / '.join(titles): raus='Entwicklertest; Repository-Beleg'
    if n == 16 and num in (1,4,8,9,10): raus='Abgelöster Umbauplan vom 21.11.2026'
    if n == 18 and h == 'Übergang': raus='Abgeschlossener Einmalumzug'
    if n == 21 and num is not None and num >= 3: raus='Offene Studien- und Zonenskizzen'
    if n == 23 and num == 6: raus='Historische UI-Korrektur'
    if n == 23 and '3. **Reihenfolge der Adapter' in chunk: raus='Erledigte Adapter-Wunschliste'
    if n == 25 and num == 10: raus='Historische Laufzeit-Hochrechnung'
    if n == 25 and num == 8 and '7. **`winddamp`' not in chunk: raus='Korrekturbelege stehen in M28'
    if n == 25 and num == 11 and 'vorlauf_verfahren' not in chunk: raus='Abgelöste November-Versuchsnotizen'
    if n == 27 and 'Vorschlag' in h: raus='Zurückgestellte automatische Ringwahl'
    if n == 29 and 'Experimenteller RANS' not in ' / '.join(titles): raus='Historische Hof-Versuchsreihen'
    if n == 30 and h in ('Verzeichnis aller Definitionen','Aufbereitung und freigegebene Fixliste','Tatsächlich korrigierte Einheitenwerte','Literaturstatus bei der Bestandsaufbereitung','Fehlende Werte und Normalisierungslücken','Historische Nachweise der Extraktion'):
        raus='Rohverzeichnis durch M37 vertreten bzw. erledigte Extraktionsliste'
    if n == 31 and ('Historischer Entwurf' in ' / '.join(titles) or h == 'Offen'): raus='Historischer Entwurf/offene Planung'
    if n == 38 and num == 6: raus='Abgeschlossene Einmal-Versuchsskripte'
    if raus: return ['bewusst_ausgelassen'],None,raus
    baende = ['band2']
    abschnitt = GRUPPEN.get(n,'IV.1')
    if n in ANWENDUNG:
        app = True
        if n == 8:
            app = h in ('Begriffe','Wer sieht was','Anmeldung') or not titles or len(titles)==1 or bool(re.match(r'^(2\.|3\.|7\.|Wenn ein Projekt)',h))
        if n == 9:
            app = any(t.startswith(('Unterricht vorbereiten','Eigenen Lernpfad','Drei Stufen','Aktivieren und pflegen')) for t in titles)
            if h == 'Zugang einrichten': app=False
        abschnitt = 'IV.1' if app else 'V'
        if app: baende=['band1','band2']
    if n == 3 and h not in ('Zulässige Näherungen',):
        baende=['band1','band2']
    if n == 27 and h != 'Werkzeugaufruf und Prüfgrenze': baende=['band1','band2']
    if n == 36: baende=['band1','band2']
    return baende,abschnitt,None


def gegen_index(de_parts,en_parts):
    """Redaktionelle Paarvorlage; gespeichert werden anschließend exakte Textgrenzen.

    Bei strukturgleichen Vollübersetzungen gilt die Überschriftenreihenfolge.
    Abweichende Bestandsfassungen verlangen eine explizite numerische Zuordnung.
    """
    if len(de_parts)==len(en_parts): return {i:i for i in range(len(de_parts))}
    result={}
    used=set()
    for i,(_,_,titles) in enumerate(de_parts):
        h=titles[-1] if titles else ''
        code=re.match(r'^(\d+(?:\.\d+)?[a-z]?)\.?\s',h)
        cand=[j for j,(_,_,ts) in enumerate(en_parts) if j not in used and
              ((code and re.match(r'^'+re.escape(code[1])+r'\.?\s',ts[-1] if ts else '')) or
               (i==0 and j==0))]
        if len(cand)==1: result[i]=cand[0];used.add(cand[0])
    return result


def installation(q,root):
    p=q['pfad'];en=en_pfad(p);text=(root/p).read_text();et=(root/en).read_text()
    markers=[('### Essential settings (English)', '\n```bash\nbash install/installieren.sh --assistent'),
             ('### Supported systems (English)', '\n## Getrennter Betrieb'),
             ('#### Moving to a new machine with rsync (English)', '\n## Compileroptionen von PALM'),
             ('### PALM compiler options (English)', '\n### PALM compilation by CPU level (English)'),
             ('### PALM compilation by CPU level (English)', '\n## Schritte')]
    excluded=[(text.index(a),text.index(b,text.index(a))) for a,b in markers]
    heads=[x for x in quellkopf(text) if not any(a<=x[0]<b for a,b in excluded)]
    enparts=teile(et)
    if len(heads)!=len(enparts):raise ValueError('Installationsgliederung DE/EN muss redaktionell abgeglichen werden')
    boundaries=sorted({0,len(text),*(h[0] for h in heads),*(a for a,b in excluded),*(b for a,b in excluded)})
    blocks=[]
    for i,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
        exc=any(x<=a<y for x,y in excluded)
        idx=max((j for j,h in enumerate(heads) if h[0]<=a),default=0)
        ea,eb,_=enparts[idx]
        block={'id':f'install-{i:03}','adresse':adresse(text,a,b),'sprache':'en' if exc else 'de',
               'gegenfassung':None if exc else {'quelle':'M13','block':f'install-en-{idx:03}'},
               'abgleich':None if exc else {'quelle_sha256':sha(text[a:b]),'gegenfassung_sha256':sha(et[ea:eb]),'vermerk':'Explizite Inhaltsgruppe einschließlich deutscher Folgeabsätze nach Inline-EN.'},
               'zielbaende':['bewusst_ausgelassen'] if exc else ['band2'],
               'zielabschnitt':None if exc else 'II','auslassungsgrund':'Inline-EN-Gegenblock; vollständige englische Ausgabe aus README.en.md' if exc else None,
               'vorverarbeitung':['literatur_sammeln'] if not exc else []}
        blocks.append(block)
    for j,(a,b,_) in enumerate(enparts):
        blocks.append({'id':f'install-en-{j:03}','pfad':en,'adresse':adresse(et,a,b),'sprache':'en',
            'gegenfassung':None,'abgleich':None,'zielbaende':['band2'],'zielabschnitt':'II','auslassungsgrund':None,'vorverarbeitung':['literatur_sammeln']})
    q['bloecke']=blocks


def erzeugen(root=ROOT):
    config={'schema_version':'1','umfang':'vollstaendig','quellen':[], 'ersatzverweise':[], 'abhaengigkeiten':[]}
    for n,p in enumerate(PFADE,1):
        text=(root/p).read_text()
        q={'id':f'M{n:02}','pfad':p,'datei_sha256':sha(text),'bloecke':[], 'gegenfassungen_sha256':{}}
        de_parts=teile(text)
        en=en_pfad(p)
        et=(root/en).read_text() if (root/en).is_file() else None
        en_parts=teile(et) if et else []
        pair=gegen_index(de_parts,en_parts) if et else {}
        if et: q['gegenfassungen_sha256'][en]=sha(et)
        for i,(a,b,titles) in enumerate(de_parts):
            bands,section,reason=zuordnung(n,titles,text[a:b])
            block={'id':f'abschnitt-{i+1:03}','adresse':adresse(text,a,b),'sprache':'de',
                   'gegenfassung':None,'abgleich':None,'zielbaende':bands,'zielabschnitt':section,
                   'auslassungsgrund':reason,'vorverarbeitung':['literatur_sammeln']}
            if i in pair:
                j=pair[i];ea,eb,_=en_parts[j]
                block['gegenfassung']={'quelle':q['id'],'block':f'en-{j+1:03}'}
                block['abgleich']={'quelle_sha256':sha(text[a:b]),'gegenfassung_sha256':sha(et[ea:eb]),
                                  'vermerk':'Explizite Gegenblock-Zuordnung; Inhaltsprüfsummen, keine fachliche Neubewertung.'}
            q['bloecke'].append(block)
        for j,(a,b,titles) in enumerate(en_parts):
            base=next((x for x,k in pair.items() if k==j),None)
            d=q['bloecke'][base] if base is not None else None
            q['bloecke'].append({'id':f'en-{j+1:03}','pfad':en,'adresse':adresse(et,a,b),'sprache':'en',
                'gegenfassung':{'quelle':q['id'],'block':d['id']} if d else None,
                'abgleich':{'quelle_sha256':sha(et[a:b]),'gegenfassung_sha256':d['adresse']['sha256'],
                            'vermerk':'Gegenblock in deutscher Quelle gebunden.'} if d else None,
                'zielbaende':d['zielbaende'] if d else ['band2'],
                'zielabschnitt':d['zielabschnitt'] if d else GRUPPEN.get(n,'IV.1'),
                'auslassungsgrund':d['auslassungsgrund'] if d else None,'vorverarbeitung':['literatur_sammeln']})
        config['quellen'].append(q)
    installation(config['quellen'][12],root)
    # README besitzt ausdrücklich DE-/EN-Gegenblöcke und gemeinsame Tabellen.
    q=config['quellen'][0];s=(root/q['pfad']).read_text();markers=[0]
    for marker in ('## Deutsch','## English','## Dokumentation','## Versionen','0.2.0 erschien','Version 0.2.0 was released','Die [Software]','The [software]'):
        markers.append(s.index(marker))
    markers=sorted(set(markers+[len(s)]));q['bloecke']=[]
    for i,(a,b) in enumerate(zip(markers,markers[1:])):
        lang={1:'de',2:'en',5:'de',6:'en',7:'de',8:'en'}.get(i,'gemeinsam')
        q['bloecke'].append({'id':f'readme-{i}','adresse':adresse(s,a,b),'sprache':lang,'gegenfassung':None,'abgleich':None,
                            'zielbaende':['band2'],'zielabschnitt':'I','auslassungsgrund':None,'vorverarbeitung':['literatur_sammeln']})
    for a,b in ((1,2),(5,6),(7,8)):
        if b>=len(q['bloecke']):continue
        for x,y in ((a,b),(b,a)):
            q['bloecke'][x]['gegenfassung']={'quelle':'M01','block':f'readme-{y}'}
            q['bloecke'][x]['abgleich']={'quelle_sha256':q['bloecke'][x]['adresse']['sha256'],
              'gegenfassung_sha256':q['bloecke'][y]['adresse']['sha256'],'vermerk':'Explizite Inline-Gegenblöcke'}
    for p in ['LICENSE','LICENSE-DOKU','web/klimacheck_web/version.py','core/klimacheck_core/materialdatenbank.json','core/klimacheck_core/materialkatalog_v0_1.json','web/klimacheck_web/parameter.json','web/klimacheck_web/groessen.json','docs/literatur/literatur.bib']:
        config['abhaengigkeiten'].append({'pfad':p,'rolle':'lizenz' if p.startswith('LICENSE') else 'daten'})
    for name in ('pfade','ablauf','zustaende','sicherungspunkte'):
        for ext,rolle in (('drawio','grafikquelle'),('svg','grafikausgabe')):
            config['abhaengigkeiten'].append({'pfad':f'docs/laufverwaltung_{name}.{ext}','rolle':rolle})
    return config


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--schreiben',action='store_true');args=parser.parse_args()
    config=erzeugen();text=json.dumps(config,ensure_ascii=False,indent=2)+'\n'
    if args.schreiben:
        PFAD.parent.mkdir(parents=True,exist_ok=True);PFAD.write_text(text)
        print(f'Quellenregister geschrieben: {len(config["quellen"])} Quellen')
    elif not PFAD.is_file() or PFAD.read_text()!=text:
        raise SystemExit('Quellenregister abweichend: redaktionell prüfen und mit --schreiben nachführen')
    else: print('Quellenregister aktuell')

if __name__=='__main__':main()
