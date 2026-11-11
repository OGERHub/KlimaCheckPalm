"""Mitte und Kantenlänge des Importgebiets beim Aufruf setzen (ohne GIS-Abhängigkeiten außer pyproj)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path


def standort_setzen(argv, datei=None) -> dict:
    """--mitte X Y (EPSG:25832) oder --mitte-ll BREITE LAENGE und --fenster M in standort.json schreiben.

    Muss vor dem Import der Helios-Skripte laufen, weil diese das Untersuchungsgebiet beim Import
    aus standort.json bestimmen. Gibt die geänderten Felder zurück (leer, wenn nichts angegeben)."""
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument('--mitte', type=float, nargs=2, metavar=('X', 'Y'))
    ap.add_argument('--mitte-ll', type=float, nargs=2, metavar=('BREITE', 'LAENGE'))
    ap.add_argument('--fenster', type=float, metavar='M')
    a, _ = ap.parse_known_args(argv)
    neu = {}
    if a.mitte and a.mitte_ll:
        raise SystemExit('--mitte und --mitte-ll schließen sich aus')
    if a.mitte_ll:
        from pyproj import Transformer
        x, y = Transformer.from_crs('EPSG:4326', 'EPSG:25832', always_xy=True).transform(a.mitte_ll[1], a.mitte_ll[0])
        neu['mitte_epsg25832'] = [round(x, 1), round(y, 1)]
    elif a.mitte:
        neu['mitte_epsg25832'] = [round(a.mitte[0], 1), round(a.mitte[1], 1)]
    if a.fenster is not None:
        if not 50 <= a.fenster <= 3000:
            raise SystemExit('--fenster: 50 bis 3000 m')
        neu['fenster_m'] = a.fenster
    if 'mitte_epsg25832' in neu:
        x, y = neu['mitte_epsg25832']
        if not (280000 <= x <= 920000 and 5200000 <= y <= 6100000):
            raise SystemExit(f'Mitte {x}, {y} liegt nicht in Deutschland (EPSG:25832); Reihenfolge X Y bzw. Breite Länge?')
    if neu:
        datei = Path(datei)
        d = json.loads(datei.read_text(encoding='utf-8'))
        d.update(neu)
        datei.write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return neu


