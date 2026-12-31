"""Formatneutrales Handbuchmodell: explizite Quellblöcke, Hashes und Namensräume.

Die Auswahl steht in docs/handbuch/handbuch_quellen.json, nicht im Renderer.
"""
from __future__ import annotations

from collections import Counter
from copy import deepcopy
import hashlib
import html
import json
from functools import lru_cache
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import tempfile
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET


def sha(data):
    return hashlib.sha256(data if isinstance(data, bytes) else data.encode()).hexdigest()


def lesen_json(path):
    return json.loads(Path(path).read_text())


def lauf(cmd, *, text=None, cwd=None):
    r = subprocess.run([str(x) for x in cmd], input=text, text=True, capture_output=True, cwd=cwd)
    if r.returncode:
        raise ValueError(f"Werkzeug fehlgeschlagen: {cmd[0]}\n{(r.stderr or r.stdout)[-14000:]}")
    return r.stdout


@lru_cache(maxsize=4096)
def _pandoc_json(text, fmt):
    # Wiederholte Bauten nach einer Verweiskorrektur müssen die unveränderten
    # Quellblöcke nicht erneut durch Pandoc schicken. Der Cache enthält nur ASTs.
    import shutil
    binary = Path(shutil.which('pandoc') or 'pandoc')
    stamp = str(binary.resolve()) + str(binary.stat().st_mtime_ns)
    cache = Path(tempfile.gettempdir()) / f'kc-handbuch-pandoc-{os.getuid()}'
    cache.mkdir(exist_ok=True, mode=0o700)
    path = cache / (sha(stamp+'\0'+fmt+'\0'+text)+'.json')
    if path.is_file():
        return path.read_text()
    result = lauf(['pandoc', '-f', fmt, '-t', 'json'], text=text)
    with tempfile.NamedTemporaryFile(mode='w', dir=cache, delete=False) as f:
        f.write(result)
    os.replace(f.name, path)
    return result


def pandoc(text, fmt='markdown'):
    # Jeder Aufrufer bearbeitet seinen eigenen AST; nur die unveränderte JSON-
    # Darstellung wird innerhalb eines Bauprozesses wiederverwendet.
    return json.loads(_pandoc_json(text, fmt))


def wandern(value):
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from wandern(v)
    elif isinstance(value, list):
        for v in value:
            yield from wandern(v)


def klartext(value):
    if isinstance(value,list):return ''.join(klartext(x) for x in value)
    if not isinstance(value,dict):return ''
    t=value.get('t');c=value.get('c')
    if t=='Str':return c
    if t in ('Space','SoftBreak','LineBreak'):return ' '
    if t in ('Code','Math'):return c[1]
    return klartext(c)


def slug(text):
    return re.sub(r'[^\w\- ]', '', text.lower()).replace(' ', '-')


def pfad_slug(path):
    return re.sub(r'[^a-z0-9]+', '-', str(PurePosixPath(path).with_suffix('')).lower()).strip('-')


def quellkopf(text):
    """Überschriftengrenzen außerhalb von Codezäunen; keine Sprachheuristik."""
    out, pos, zaun = [], 0, None
    for line in text.splitlines(keepends=True):
        marker = re.match(r'^\s*(`{3,}|~{3,})', line)
        if marker:
            c = marker[1][0]
            zaun = None if zaun == c else c if zaun is None else zaun
        if zaun is None:
            m = re.match(r'^(#{1,6}) (.+?)\s*\n?$', line)
            if m:
                out.append((pos, len(m[1]), m[2], line))
        pos += len(line)
    return out


def adresse(text, start, end):
    def grenze(pos):
        if pos == len(text):
            return None
        n = min(90, len(text)-pos)
        while text.count(text[pos:pos+n]) != 1 and n < len(text)-pos:
            n += 40
        return text[pos:pos+n]
    return {'kontext_ueberschriften': [], 'von': grenze(start),
            'bis_vor': grenze(end), 'sha256': sha(text[start:end])}


def bereich(text, a, ident):
    if text.count(a['von']) != 1:
        raise ValueError(f'{ident}: Anfangsgrenze nicht eindeutig')
    start = text.index(a['von'])
    if a['bis_vor'] is None:
        end = len(text)
    else:
        if text.count(a['bis_vor']) != 1:
            raise ValueError(f'{ident}: Endgrenze nicht eindeutig')
        end = text.index(a['bis_vor'])
    block = text[start:end]
    if end <= start or sha(block) != a['sha256']:
        raise ValueError(f'{ident}: Block geändert; Quellenkonfiguration abgleichen')
    return start, end, block


def konfiguration_pruefen(root, config):
    if config.get('umfang') != 'vollstaendig' or len(config['quellen']) != 38:
        raise ValueError('Die Vollkonfiguration muss M01–M38 enthalten')
    ids = [q['id'] for q in config['quellen']]
    if sorted(ids) != [f'M{i:02}' for i in range(1, 39)]:
        raise ValueError('Quellenregister M01–M38 unvollständig oder doppelt')
    for q in config['quellen']:
        files = {q['pfad']: q['datei_sha256'], **q.get('gegenfassungen_sha256', {})}
        texte = {}
        for p, h in files.items():
            path = root / p
            if path.resolve().is_relative_to(root.resolve()) is False or not path.is_file():
                raise ValueError(f'Quellpfad fehlt oder liegt außerhalb des Snapshots: {p}')
            texte[p] = path.read_text()
            if sha(path.read_bytes()) != h:
                raise ValueError(f'{p}: Datei geändert; Quellenkonfiguration nachführen')
        for p, text in texte.items():
            spans = sorted(bereich(text, b['adresse'], q['id']+'/'+b['id'])[:2]
                           for b in q['bloecke'] if b.get('pfad', q['pfad']) == p)
            if not spans or spans[0][0] != 0 or spans[-1][1] != len(text) or any(a[1] != b[0] for a, b in zip(spans, spans[1:])):
                raise ValueError(f'{p}: Lücke oder Überlappung in der vollständigen Blockzuordnung')
        bid = [b['id'] for b in q['bloecke']]
        if len(set(bid)) != len(bid):
            raise ValueError(f'{q["id"]}: doppelte Block-ID')
        for b in q['bloecke']:
            z = b['zielbaende']
            if 'bewusst_ausgelassen' in z and (len(z) != 1 or not b['auslassungsgrund']):
                raise ValueError(f'{q["id"]}/{b["id"]}: Auslassungsgrund fehlt')
            if b['gegenfassung']:
                g = next((x for x in q['bloecke'] if x['id'] == b['gegenfassung']['block']), None)
                if not g or g['adresse']['sha256'] != b['abgleich']['gegenfassung_sha256']:
                    raise ValueError(f'{q["id"]}/{b["id"]}: Gegenblock nicht gebunden')


def grafikpaar(drawio, svg):
    d = ET.parse(drawio).getroot().find('.//mxGraphModel')
    s = ET.parse(svg).getroot()
    model = ET.fromstring(s.attrib['content']).find('.//mxGraphModel')
    normal = lambda x: ET.canonicalize(ET.tostring(x, encoding='unicode'), strip_text=True)
    if normal(d) != normal(model):
        raise ValueError(f'{svg}: SVG und Draw.io-Modell weichen ab')
    return d


def svg_sprache(path, lang, katalog, drawio=None):
    root = ET.parse(path).getroot()
    if drawio:
        model = grafikpaar(drawio, path)
        cells = {c.attrib['id']: c.attrib.get('kc_en') for c in model.iter('mxCell')}
        if lang == 'en':
            for n in root.iter():
                if 'data-kc-cell' in n.attrib:
                    value = cells[n.attrib['data-kc-cell']]
                    if value is None:
                        raise ValueError(f'{path}: englische Grafikbeschriftung fehlt')
                    lines = value.split('\n')
                    nr = int(n.attrib.get('data-kc-line', 0))
                    n.text = lines[nr] if nr < len(lines) else ''
            # Redaktionelle Titel stehen separat in den Metadaten.
            meta = next((n.text for n in root.iter() if n.tag.endswith('metadata')), None)
            try:
                m = json.loads(meta or '{}')
            except json.JSONDecodeError:
                m = {}
            for n in root.iter():
                if n.tag.endswith('title') and m.get('en'):
                    n.text = m['en']
                elif n.tag.endswith('text') and n.text == m.get('de'):
                    n.text = m.get('en',n.text)
    for n in root.iter():
        key = n.attrib.get('data-i18n')
        if key:
            if key not in katalog:
                raise ValueError(f'{path}: Grafiktext fehlt in {lang}: {key}')
            n.text = katalog[key]
    return ET.tostring(root, encoding='unicode')


def anker_pruefen(ast):
    counts = Counter()
    refs = []
    for n in wandern(ast['blocks']):
        t, c = n.get('t'), n.get('c')
        if t == 'Header':
            counts[c[1][0]] += 1
        elif t in ('Div', 'Span') and c[0][0]:
            counts[c[0][0]] += 1
        elif t == 'Link' and c[-1][0].startswith('#'):
            refs.append(c[-1][0][1:])
    doppelt = [k for k, v in counts.items() if v != 1]
    fehlt = sorted(set(refs)-set(counts))
    if doppelt or fehlt:
        raise ValueError(f'Buchanker: doppelt={doppelt[:8]}, fehlend={fehlt[:8]}')
    return sorted(counts)
