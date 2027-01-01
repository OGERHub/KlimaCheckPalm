"""Markdown- und PDF-Ausgabe aus demselben geprüften Pandoc-Dokumentmodell."""
from __future__ import annotations
from copy import deepcopy
import json
from pathlib import Path
import re
from urllib.parse import unquote
from handbuch_modell import anker_pruefen, klartext, lauf, pandoc, wandern

DRUCK = r'''
\usepackage{ragged2e}
\usepackage{graphicx}
\usepackage{fvextra}
\usepackage{pdflscape}
\usepackage{needspace}
\AtBeginDocument{\RaggedRight\fvset{breaklines=true,breakanywhere=true}}
\setlength{\emergencystretch}{5em}
\setlength{\LTpre}{6pt}
\setlength{\LTpost}{8pt}
\setlength{\tabcolsep}{3pt}
\makeatletter
\renewcommand{\@pnumwidth}{3em}
\renewcommand{\@tocrmarg}{4em}
\makeatother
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


def _tex_text(text):
    ersatz = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
              '&': r'\&', '%': r'\%', '#': r'\#', '_': r'\_',
              '^': r'\textasciicircum{}', '~': r'\textasciitilde{}'}
    return ''.join(ersatz.get(c, c) for c in text)


def _umbruch(text, *, code=False):
    # TeX-Strafpunkte ermöglichen Umbrüche ohne zusätzliche Zeichen im Inhalt.
    teile = [r'\ ' if c.isspace() else _tex_text(c) for c in text]
    druck = r'\allowbreak{}'.join(teile)
    if code:
        druck = r'\texttt{' + druck + '}'
    return r'\texorpdfstring{' + druck + '}{' + _tex_text(text) + '}'


def _zeilen(tabelle):
    c = tabelle['c']
    for row in c[3][1]:
        yield 'kopf', row
    for body in c[4]:
        for row in body[2] + body[3]:
            yield 'daten', row
    for row in c[5][1]:
        yield 'fuss', row


def _inline_bloecke(bloecke):
    out = []
    for block in bloecke:
        if out:
            out.append({'t': 'Space'})
        if block['t'] in ('Plain', 'Para'):
            out.extend(deepcopy(block['c']))
        else:
            out.append({'t': 'Str', 'c': klartext(block)})
    return out


def _tabellen_eintraege(tabelle):
    c = tabelle['c']
    kopf = [[] for _ in c[2]]
    for _, row in (r for r in _zeilen(tabelle) if r[0] == 'kopf'):
        spalte = 0
        for cell in row[1]:
            label = _inline_bloecke(cell[4])
            for i in range(spalte, min(spalte + cell[3], len(kopf))):
                if kopf[i] and label:
                    kopf[i].append({'t': 'Space'})
                kopf[i].extend(deepcopy(label))
            spalte += cell[3]
    out = deepcopy(c[1][1])
    if not out and c[1][0]:
        out = [{'t': 'Para', 'c': deepcopy(c[1][0])}]
    daten = [r for art, r in _zeilen(tabelle) if art != 'kopf']
    if not daten:
        out.extend({'t': 'Para', 'c': deepcopy(label)} for label in kopf if label)
    kopfanker = set()
    for nr, row in enumerate(daten):
        if nr:
            out.append({'t': 'HorizontalRule'})
        spalte = 0
        for cell in row[1]:
            labels = []
            for label in kopf[spalte:spalte + cell[3]]:
                if label and label != labels:
                    if labels:
                        labels.extend([{'t': 'Space'}, {'t': 'Str', 'c': '/'}, {'t': 'Space'}])
                    teil = deepcopy(label)
                    for node in wandern(teil):
                        if node.get('t') == 'Span' and node['c'][0][0]:
                            ident = node['c'][0][0]
                            if ident in kopfanker:
                                node['c'][0][0] = ''
                            else:
                                kopfanker.add(ident)
                    labels.extend(teil)
            inhalt = deepcopy(cell[4])
            if labels:
                prefix = [{'t': 'Strong', 'c': labels}, {'t': 'Str', 'c': ':'}, {'t': 'Space'}]
                if inhalt and inhalt[0]['t'] in ('Para', 'Plain'):
                    inhalt[0] = {'t': 'Para', 'c': prefix + inhalt[0]['c']}
                else:
                    inhalt.insert(0, {'t': 'Para', 'c': prefix})
            out.extend(inhalt)
            spalte += cell[3]
    return {'t': 'Div', 'c': [deepcopy(c[0]), out]}


def druckmodell(ast):
    """Nur die Satzdarstellung ändern; Werte, Texte und Linkziele bleiben erhalten."""
    d = deepcopy(ast)
    statistik = {'tabellen': 0, 'tabellen_als_eintraege': 0, 'tabellen_querformat': 0}
    for block in reversed(list(wandern(d['blocks']))):
        if block.get('t') != 'Table':
            continue
        statistik['tabellen'] += 1
        n = len(block['c'][2])
        cells = [cell for _, row in _zeilen(block) for cell in row[1]]
        textreich = any(len(klartext(cell[4])) > 200 or len(cell[4]) > 1 or
                       any(x.get('t') in ('CodeBlock', 'Table', 'Div', 'BulletList', 'OrderedList', 'DefinitionList', 'LineBreak') for x in wandern(cell[4]))
                       for cell in cells)
        if n > 8 or textreich:
            ersatz = _tabellen_eintraege(block)
            block.clear(); block.update(ersatz)
            statistik['tabellen_als_eintraege'] += 1
        else:
            # Pandocs gerundete Spaltenbruchteile müssen zusammen genau eins ergeben.
            basis, rest = divmod(10000, n)
            for i, col in enumerate(block['c'][2]):
                col[1] = {'t': 'ColWidth', 'c': (basis + (i < rest))/10000}
            if n > 4:
                tabelle = deepcopy(block)
                block.clear(); block.update({'t': 'Div', 'c': [['', [], []], [
                    {'t': 'RawBlock', 'c': ['latex', r'\begin{landscape}\small']}, tabelle,
                    {'t': 'RawBlock', 'c': ['latex', r'\end{landscape}']},
                ]]})
                statistik['tabellen_querformat'] += 1
        inhalt = deepcopy(block)
        block.clear(); block.update({'t':'Div','c':[['',[],[]],[
            {'t':'RawBlock','c':['latex',r'\begingroup\small']}, inhalt,
            {'t':'RawBlock','c':['latex',r'\endgroup']},
        ]]})
    for node in list(wandern(d['blocks'])):
        if node.get('t') == 'Code':
            attr, text = node['c']
            node.clear(); node.update({'t': 'Span', 'c': [attr, [
                {'t': 'RawInline', 'c': ['latex', _umbruch(text, code=True)]}]]})
        elif node.get('t') == 'Str':
            text = node['c']
            if (len(text) > 12 and re.search(r'[/_:=#]', text)) or re.search(r'[0-9a-fA-F]{24,}', text):
                node.clear(); node.update({'t': 'RawInline', 'c': ['latex', _umbruch(text)]})
        elif node.get('t') == 'RawInline' and node['c'][0] == 'html':
            text = node['c'][1]
            match = re.fullmatch(r'<([\w-]+)>', text)
            if match and match[1].lower() not in {'a','span','div','b','i','u','s','em','strong','sup','sub','br','hr','code','kbd','samp','small','mark','wbr'}:
                # Platzhalter wie <projekt> sind Inhalt, keine stumm zu entfernenden HTML-Tags.
                node['c'] = ['latex', _umbruch(text)]
        elif node.get('t') == 'Image':
            p = Path(node['c'][-1][0])
            if p.suffix == '.svg':
                node['c'][-1][0] = str(p.with_suffix('.pdf'))
        elif node.get('t') == 'Link':
            node['c'][-1][0] = re.sub(r'^(band[12]\.(?:de|en))\.md', r'\1.pdf', node['c'][-1][0])
    return d, statistik


def _titelblatt(logo):
    if not logo.is_file():
        raise ValueError(f'KlimaCheck-Logo fehlt: {logo}')
    return r'''
\makeatletter
\renewcommand{\maketitle}{%
  \begin{titlepage}
  \centering
  \vspace*{18mm}
  \includegraphics[width=85mm,height=85mm,keepaspectratio]{\detokenize{''' + str(logo.resolve()) + r'''}}
  \par\vspace{14mm}
  {\sffamily\bfseries\LARGE\color{teal}\@title\par}
  \vfill
  {\large\@date\par}
  \vspace*{15mm}
  \end{titlepage}
}
\makeatother
'''


def pdf(ast, path, work, *, logo=None):
    d, statistik = druckmodell(ast)
    header = work/'druck.tex'
    header.write_text(DRUCK + (_titelblatt(Path(logo)) if logo is not None else ''))
    src = work/(path.stem+'.json'); src.write_text(json.dumps(d))
    tex = lauf(['pandoc', src, '-f', 'json', '-t', 'latex', '--standalone', '--toc', '--toc-depth=3', '--no-highlight',
                '-V', 'documentclass=article', '-V', 'papersize=a4', '-V', 'fontsize=10pt',
                '-V', 'geometry=margin=20mm', '-V', 'mainfont=DejaVu Serif',
                '-V', 'sansfont=DejaVu Sans', '-V', 'monofont=DejaVu Sans Mono',
                '-V', 'colorlinks=true', '-V', 'urlcolor=teal', '-V', 'linkcolor=teal',
                '--include-in-header', header])
    tex = tex.replace(r'\raggedright\arraybackslash', r'\RaggedRight\arraybackslash')
    for symbol in ('⚠', '✕'):
        tex = tex.replace(symbol, r'{\sffamily\symbol{"'+format(ord(symbol),'X')+'}}')
    texfile = work/(path.stem+'.tex'); texfile.write_text(tex)
    stand = None
    for durchlauf in range(1, 4):
        lauf(['xelatex', '-interaction=nonstopmode', '-halt-on-error', '-output-directory', work, texfile], cwd=path.parent)
        neu = tuple(p.read_bytes() if p.exists() else b'' for p in
                    (work/(path.stem+'.aux'), work/(path.stem+'.toc')))
        if neu == stand:
            break
        stand = neu
    erzeugt = work/(path.stem+'.pdf'); path.write_bytes(erzeugt.read_bytes())
    log = (work/(path.stem+'.log')).read_text(errors='replace')
    return {'overfull': re.findall(r'Overfull \\[hv]box[^\n]*', log),
            'fehlende_zeichen': sorted(set(re.findall(r'Missing character:[^\n]*', log))),
            'latex_warnungen': re.findall(r'LaTeX Warning:[^\n]*', log), 'tabellensatz': statistik,
            'titelblatt_logo': Path(logo).name if logo is not None else None, 'latex_durchlaeufe': durchlauf}

def pdf_zielnamen(ids):
    """Die tatsächliche Bezeichnerkodierung desselben Pandoc-Writers verwenden."""
    if not ids:
        return {}
    probe = {'pandoc-api-version': pandoc('')['pandoc-api-version'], 'meta': {},
             'blocks': [{'t':'Header', 'c':[1,[ident,[],[]],[{'t':'Str','c':'Ziel'}]]} for ident in ids]}
    tex = lauf(['pandoc','-f','json','-t','latex'], text=json.dumps(probe))
    namen = re.findall(r'\\hypertarget\{([^}]+)\}', tex)
    if len(namen) != len(ids):
        raise ValueError('Pandoc-PDF-Zielnamen konnten nicht vollständig ermittelt werden')
    return dict(zip(ids, namen, strict=True))


def pruefe_pdf(path, expected_ids):
    import fitz
    with fitz.open(path) as d:
        if not len(d) or not d.get_toc():raise ValueError(f'{path}: Seiten oder Inhaltsverzeichnis fehlen')
        namensziele={unquote(m[1]):int(m[0]) for m in re.findall(r'^\s*(\d+)\s+\[.*?\]\s+"([^"]+)"',lauf(['pdfinfo','-dests',path]),re.M)}
        links=[link for page in d for link in page.get_links()]
        kaputt=[x for x in links if x.get('kind')==fitz.LINK_GOTO and not 0<=x.get('page',-1)<len(d)]
        if kaputt:raise ValueError(f'{path}: nicht aufgelöste PDF-Sprungziele')
        # XeTeX/Pandoc verwenden den Anker als benanntes PDF-Ziel.
        fehlend=[k for k, ziel in pdf_zielnamen(expected_ids).items() if ziel not in namensziele]
        if fehlend:raise ValueError(f'{path}: PDF-Ziele fehlen: {fehlend[:8]}')
        ausserhalb=[]
        for nr,page in enumerate(d):
            # Textkoordinaten sind ungedreht; page.rect berücksichtigt dagegen /Rotate.
            r=page.rect * page.derotation_matrix
            for b in page.get_text('blocks'):
                if b[0]<-1 or b[1]<-1 or b[2]>r.width+1 or b[3]>r.height+1:ausserhalb.append(nr+1)
        if ausserhalb:raise ValueError(f'{path}: Text außerhalb der Seite: {sorted(set(ausserhalb))[:12]}')
        return {'seiten':len(d),'format':'A4 Hoch-/Querformat','sprungziele':len(namensziele),
                'interne_links':sum(x.get('kind')==fitz.LINK_GOTO for x in links),
                'seiten_mit_text_ausserhalb':sorted(set(ausserhalb))}
