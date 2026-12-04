#!/usr/bin/env python3
"""Dokumentationsabbildungen für GitHub Pages aus separat gespeicherten Feldern bauen."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
from matplotlib import colormaps
from matplotlib.colors import ListedColormap, to_hex
import matplotlib.pyplot as plt


def build(daten, ziel):
    ziel.mkdir(parents=True, exist_ok=True)
    fields = np.load(daten / 'felder.npz')
    info = json.loads((daten / 'metadaten.json').read_text())
    cmap = colormaps['inferno'].copy()
    cmap.set_bad('#eef2f2')
    diff = colormaps['RdBu_r'].copy()
    diff.set_bad('#eef2f2')
    limits = [(15., 65.), (20., 80.), (26., 50.)]
    info['scales'] = []
    for qi, (lo, hi) in enumerate(limits):
        bound = max(1., float(np.nanmax(np.abs(fields['fields'][0, qi] - fields['fields'][1, qi]))))
        bound = float(np.ceil(bound))
        info['scales'].append({'min': lo, 'max': hi, 'difference_max': bound,
                              'colors': [to_hex(cmap(x)) for x in np.linspace(0, 1, 32)],
                              'difference_colors': [to_hex(diff(x)) for x in np.linspace(0, 1, 32)]})
        for ti in range(fields['fields'].shape[2]):
            for ci, label in enumerate(('ist', 'soll')):
                plt.imsave(ziel / f'{label}-{qi}-{ti}.png', fields['fields'][ci, qi, ti],
                           cmap=cmap, vmin=lo, vmax=hi)
            plt.imsave(ziel / f'differenz-{qi}-{ti}.png', fields['fields'][0, qi, ti] - fields['fields'][1, qi, ti],
                       cmap=diff, vmin=-bound, vmax=bound)
    plt.imsave(ziel / 'kontext.png', fields['context'], cmap=ListedColormap(['#dce4da', '#647079']), vmin=0, vmax=1)
    (ziel.parent / 'daten.js').write_text('const demoDaten = ' + json.dumps(info, ensure_ascii=False, indent=2, allow_nan=False) + ';\n', encoding='utf-8')
    (ziel.parent / 'HERKUNFT.md').write_bytes((daten / 'HERKUNFT.md').read_bytes())
    print('55 Abbildungen und Kartenlegenden erzeugt; keine numerischen Raster im Webverzeichnis.')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--daten', type=Path, required=True)
    p.add_argument('--ziel', type=Path, required=True)
    a = p.parse_args()
    build(a.daten, a.ziel)
