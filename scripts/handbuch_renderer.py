"""Markdown- und PDF-Ausgabe aus demselben geprüften Pandoc-Dokumentmodell."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import re
from urllib.parse import unquote
from handbuch_modell import anker_pruefen, klartext, lauf, wandern

DRUCK = r'''
\usepackage{ragged2e}
\usepackage{fvextra}
\usepackage{pdflscape}
\usepackage{needspace}
\AtBeginDocument{\RaggedRight\fvset{breaklines=true,breakanywhere=true}}
\setlength{\emergencystretch}{5em}
\setlength{\LTpre}{6pt}
\setlength{\LTpost}{8pt}
\setlength{\tabcolsep}{3pt}
\DefineVerbatimEnvironment{verbatim}{Verbatim}{breaklines=true,breakanywhere=true,fontsize=\small}
\let\oldsection\section
\renewcommand{\section}{\needspace{5\baselineskip}\oldsection}
'''


def markdown(ast, path):
    d=deepcopy(ast)
    blocks=[]
    for block in d['blocks']:
        if block['t']=='Header':
            ident=block['c'][1][0]
            blocks.append({'t':'RawBlock','c':['html',f'<a id="{ident}"></a>']})
            block['c'][1][0]=''
        blocks.append(block)
    d['blocks']=blocks
    text=lauf(['pandoc','-f','json','-t','gfm','--wrap=none'],text=json.dumps(d))
    path.write_text(text)


def pdf(ast, path, work):
    d=deepcopy(ast)
    blocks=[]
    for block in d['blocks']:
        if block['t']=='Table':
            n=len(block['c'][2])
            # Prozentbreiten erzwingen mehrzeilige Zellen statt unbeschränkter l-Spalten.
            for col in block['c'][2]: col[1]={'t':'ColWidth','c':1/n}
            if n>7:
                blocks.extend([{'t':'RawBlock','c':['latex',r'\begin{landscape}\scriptsize']},block,
                               {'t':'RawBlock','c':['latex',r'\end{landscape}']}])
                continue
        blocks.append(block)
    d['blocks']=blocks
    for node in wandern(d['blocks']):
        if node.get('t')=='Image':
            p=Path(node['c'][-1][0])
            if p.suffix=='.svg':node['c'][-1][0]=str(p.with_suffix('.pdf'))
        if node.get('t')=='Link':
            u=node['c'][-1][0]
            node['c'][-1][0]=re.sub(r'^(band[12]\.(?:de|en))\.md',r'\1.pdf',u)
    header=work/'druck.tex';header.write_text(DRUCK)
    src=work/(path.stem+'.json');src.write_text(json.dumps(d))
    tex=lauf(['pandoc',src,'-f','json','-t','latex','--standalone','--toc','--toc-depth=3',
               '-V','documentclass=article','-V','papersize=a4','-V','fontsize=10pt',
               '-V','geometry=margin=20mm','-V','mainfont=DejaVu Serif',
               '-V','sansfont=DejaVu Sans','-V','monofont=DejaVu Sans Mono',
               '-V','colorlinks=true','-V','urlcolor=teal','-V','linkcolor=teal',
               '--include-in-header',header])
    for symbol in ('⚠', '✕'):
        tex=tex.replace(symbol, r'{\sffamily\symbol{"'+format(ord(symbol),'X')+'}}')
    texfile=work/(path.stem+'.tex');texfile.write_text(tex)
    # Zwei XeLaTeX-Läufe lösen Inhaltsverzeichnis und interne Seitenziele auf.
    for _ in range(2):
        lauf(['xelatex','-interaction=nonstopmode','-halt-on-error','-output-directory',work,texfile],cwd=path.parent)
    erzeugt=work/(path.stem+'.pdf')
    path.write_bytes(erzeugt.read_bytes())
    log=(work/(path.stem+'.log')).read_text(errors='replace')
    return {'overfull':re.findall(r'Overfull \\[hv]box[^\n]*',log),
            'fehlende_zeichen':sorted(set(re.findall(r'Missing character:[^\n]*',log))),
            'latex_warnungen':re.findall(r'LaTeX Warning:[^\n]*',log)}


def pruefe_pdf(path, expected_ids):
    import fitz
    with fitz.open(path) as d:
        if not len(d) or not d.get_toc():raise ValueError(f'{path}: Seiten oder Inhaltsverzeichnis fehlen')
        namensziele={unquote(m[1]):int(m[0]) for m in re.findall(r'^\s*(\d+)\s+\[.*?\]\s+"([^"]+)"',lauf(['pdfinfo','-dests',path]),re.M)}
        links=[link for page in d for link in page.get_links()]
        kaputt=[x for x in links if x.get('kind')==fitz.LINK_GOTO and not 0<=x.get('page',-1)<len(d)]
        if kaputt:raise ValueError(f'{path}: nicht aufgelöste PDF-Sprungziele')
        # XeTeX/Pandoc verwenden den Anker als benanntes PDF-Ziel.
        fehlend=[k for k in expected_ids if k not in namensziele]
        if fehlend:raise ValueError(f'{path}: PDF-Ziele fehlen: {fehlend[:8]}')
        ausserhalb=[]
        for nr,page in enumerate(d):
            r=page.rect
            for b in page.get_text('blocks'):
                if b[0]<-1 or b[1]<-1 or b[2]>r.width+1 or b[3]>r.height+1:ausserhalb.append(nr+1)
        if ausserhalb:raise ValueError(f'{path}: Text außerhalb der Seite: {sorted(set(ausserhalb))[:12]}')
        return {'seiten':len(d),'format':'A4 Hoch-/Querformat','sprungziele':len(namensziele),
                'interne_links':sum(x.get('kind')==fitz.LINK_GOTO for x in links),
                'seiten_mit_text_ausserhalb':sorted(set(ausserhalb))}
