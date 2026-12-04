#!/usr/bin/env python3
"""Meldungscodes im aktuellen Quellcode gegen DE/EN-Kataloge prüfen.

    python3 scripts/meldungscodes.py --check

Keine historischen Prüfbögen oder gespeicherten Inventare erforderlich.
"""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'web'))
from klimacheck_web import sprachmodul

CODE = re.compile(r'^msg\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$')
KLASSEN = {'Meldung', 'Laufzeitfehler', 'DateiExistiert', 'sammelmeldung'}


def pruefen(dateien=None, kataloge=None):
    if dateien is None:
        dateien = [p for name in ('core', 'web/klimacheck_web', 'scripts', 'site', 'install', 'validation')
                   for p in (ROOT / name).rglob('*.py') if 'tests' not in p.parts]
    if kataloge is None:
        kataloge = {s: sprachmodul.laden(s) for s in ('de', 'en')}
    befunde = []
    codes = set()
    aufrufe = []
    for pfad in dateien:
        baum = ast.parse(Path(pfad).read_text(encoding='utf-8'), filename=str(pfad))
        for node in ast.walk(baum):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and node.value.startswith('msg.'):
                code = node.value
                if CODE.fullmatch(code):
                    codes.add(code)
            if (isinstance(node, ast.Call) and getattr(node.func, 'id', '') in KLASSEN
                    and node.args and isinstance(node.args[0], ast.Constant)
                    and isinstance(node.args[0].value, str)):
                code = node.args[0].value
                if not CODE.fullmatch(code):
                    befunde.append(f'{pfad}:{node.lineno}: ungültiger Meldungscode {code}')
                elif not any(k.arg is None for k in node.keywords):
                    geliefert = {k.arg for k in node.keywords} - {'nur_protokoll'}
                    if getattr(node.func, 'id', '') == 'sammelmeldung' and len(node.args) >= 3:
                        geliefert.add('findings')
                    aufrufe.append((pfad, node.lineno, code, geliefert))
    for code in sorted(codes):
        parameter = {}
        for sprache, katalog in kataloge.items():
            text = katalog.get(code)
            if not isinstance(text, str) or not text.strip():
                befunde.append(f'{code}: Text fehlt ({sprache})')
                continue
            try:
                parameter[sprache] = sprachmodul.platzhalter(text)
            except ValueError as e:
                befunde.append(f'{code}: ungültige Platzhalter ({sprache}): {e}')
        if len({frozenset(p) for p in parameter.values()}) > 1:
            befunde.append(f'{code}: Platzhalter unterscheiden sich zwischen den Sprachen')
    for pfad, zeile, code, geliefert in aufrufe:
        text = kataloge.get('de', {}).get(code)
        if text:
            try:
                fehlt = sprachmodul.platzhalter(text) - geliefert
            except ValueError:
                continue
            if fehlt:
                befunde.append(f'{pfad}:{zeile}: {code}: Parameter fehlen: {" ".join(sorted(fehlt))}')
    return codes, befunde


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', required=True)
    parser.parse_args()
    codes, befunde = pruefen()
    for befund in befunde:
        print(befund)
    print(f'{len(codes)} Meldungscodes im aktuellen Quellcode; {len(befunde)} Befunde')
    return bool(befunde)


if __name__ == '__main__':
    sys.exit(main())
