"""Amtliche Geländehöhen in m NHN auf das 1-m-Gitter des Standortpakets bringen."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re

import numpy as np
from pyproj import CRS
import rasterio
from rasterio.transform import array_bounds, from_origin
from rasterio.warp import Resampling, reproject
from rasterio.windows import from_bounds

import laender
from quellen import safe_get
from wfs_abruf import Unvollstaendig


RASTER = 'dgm1_nhn_m.tif'
CRS_MODELL = 'EPSG:25832'


def index_werte(daten):
    stapel = [daten]
    while stapel:
        wert = stapel.pop()
        if isinstance(wert, dict):
            stapel.extend(wert.values())
        elif isinstance(wert, list):
            stapel.extend(wert)
        elif isinstance(wert, str):
            yield wert


def nrw_kacheln(index, muster, gebiet):
    x0, y0, x1, y1 = gebiet
    gesucht = {(x, y) for x in range(x0 // 1000, (x1 - 1) // 1000 + 1)
               for y in range(y0 // 1000, (y1 - 1) // 1000 + 1)}
    regex = re.escape(muster).replace(r'\{x\}', r'(\d+)').replace(r'\{y\}', r'(\d+)').replace(r'\{jahr\}', r'(\d{4})')
    katalog = {}
    geprueft = False
    for wert in index_werte(json.loads(index)):
        m = re.fullmatch(regex, wert)
        if not m:
            continue
        geprueft = True
        x, y, jahr = map(int, m.groups())
        if (x, y) in gesucht and jahr > katalog.get((x, y), (0, ''))[0]:
            katalog[x, y] = (jahr, wert)
    if not geprueft:
        raise ValueError('Der amtliche DGM1-Kachelindex enthält keine lesbaren Kacheln.')
    if fehlt := sorted(gesucht - katalog.keys()):
        raise Unvollstaendig(f'DGM1-Kachelindex ohne Kachel(n) für {fehlt}', 0)
    return [katalog[k] for k in sorted(gesucht)]


def _ablegen(antwort, ordner, name, **details):
    datei = ordner / name
    temp = datei.with_suffix('.part')
    temp.write_bytes(antwort.content)
    temp.replace(datei)
    return {'datei': name, 'url': antwort.url, 'sha256': hashlib.sha256(antwort.content).hexdigest(), **details}


def _dateien(lcode, rezept, gebiet, ordner):
    url = rezept['url']
    if lcode == 'HE':
        x0, y0, x1, y1 = gebiet
        antwort = safe_get(url, params={'SERVICE': 'WCS', 'VERSION': '2.0.1', 'REQUEST': 'GetCoverage',
                                        'coverageid': rezept['coverage'], 'FORMAT': 'GTIFF',
                                        'SUBSET': [f'e({x0},{x1})', f'n({y0},{y1})']})
        if antwort.content.lstrip().startswith(b'<'):
            raise ValueError('Der hessische DGM1-Dienst lieferte XML statt eines GeoTIFFs.')
        return [_ablegen(antwort, ordner, 'he_dgm1.tif', coverage=rezept['coverage'])], None
    index = safe_get(url + rezept['index'])
    kacheln = nrw_kacheln(index.content, rezept['muster'], gebiet)
    katalog = _ablegen(index, ordner, 'index.json')
    dateien = [_ablegen(safe_get(url + name), ordner, name, jahr=jahr) for jahr, name in kacheln]
    return dateien, katalog


def _horizontales_crs(raster):
    if raster.crs is None:
        raise ValueError('DGM1 fehlt ein Koordinatenreferenzsystem.')
    crs = CRS.from_wkt(raster.crs.to_wkt())
    if crs.is_compound:
        crs, vertikal = crs.sub_crs_list
        if vertikal.to_epsg() != 7837:  # DHHN2016 height
            raise ValueError(f'Abweichender DGM1-Höhenbezug: {vertikal.name}')
    if crs.to_epsg() not in (25832, 4647):  # ETRS89 / UTM 32N, mit oder ohne Zonenpräfix
        raise ValueError(f'Abweichender horizontaler DGM1-Bezug: {crs.name}')
    return f'EPSG:{crs.to_epsg()}'


def rasterisieren(pfade, gebiet):
    x0, y0, x1, y1 = gebiet
    transform = from_origin(x0, y1, 1, 1)
    hoehen = np.full((y1-y0, x1-x0), np.nan, dtype='float32')
    for pfad in pfade:
        print(f'DGM1: prüfe {pfad.name}', flush=True)
        with rasterio.open(pfad) as src:
            crs = _horizontales_crs(src)
            if src.driver != 'GTiff' or src.count != 1 or not src.transform.is_rectilinear or not np.allclose(src.res, (1, 1)):
                raise ValueError(f'{pfad.name}: erwartet ein einkanaliges 1-m-GeoTIFF.')
            if src.units[0] not in (None, '', 'm', 'metre', 'meter'):
                raise ValueError(f'{pfad.name}: unbekannte Höheneinheit {src.units[0]}.')
            werte = src.read(1, masked=True).astype('float32').filled(np.nan)
            werte[werte == -9999] = np.nan
            kachel = np.full_like(hoehen, np.nan)
            reproject(werte, kachel, src_transform=src.transform, src_crs=crs, src_nodata=np.nan,
                      dst_transform=transform, dst_crs=CRS_MODELL, dst_nodata=np.nan,
                      resampling=Resampling.nearest)
            np.copyto(hoehen, kachel, where=np.isfinite(kachel) & ~np.isfinite(hoehen))
    gueltig = int(np.isfinite(hoehen).sum())
    if gueltig != hoehen.size:
        raise Unvollstaendig(f'DGM1 fehlt in {hoehen.size-gueltig} von {hoehen.size} Rasterzellen.', gueltig)
    return hoehen, transform


def abrufen(lcode, wurzel, grenzen):
    rezept = laender.quelle(lcode.lower(), 'dgm1')
    x0, y0, x1, y1 = grenzen
    gebiet = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
    quellordner = wurzel / 'inputs' / 'dgm1'
    quellordner.mkdir(parents=True, exist_ok=True)
    dateien, index = _dateien(lcode, rezept, gebiet, quellordner)
    hoehen, transform = rasterisieren([quellordner / eintrag['datei'] for eintrag in dateien], gebiet)
    ziel = wurzel / 'data' / RASTER
    temp = ziel.with_suffix('.part')
    with rasterio.open(temp, 'w', driver='GTiff', crs=CRS_MODELL, transform=transform,
                       height=hoehen.shape[0], width=hoehen.shape[1], count=1, dtype='float32', compress='deflate') as raster:
        raster.write(hoehen, 1)
        raster.set_band_unit(1, 'm')
    temp.replace(ziel)
    with ziel.open('rb') as raster:
        sha256 = hashlib.file_digest(raster, 'sha256').hexdigest()
    return {'status': 'OK', 'source': rezept['url'], 'uebernommen': len(dateien), 'dateien': dateien,
            'index': index, 'raster': f'data/{RASTER}', 'sha256': sha256, 'gebiet_epsg25832': gebiet,
            'hoehenbezug': rezept['hoehenbezug'], 'lizenz': rezept['lizenz'], 'zellen': int(hoehen.size),
            'resampling': 'Nächster Nachbar auf 1-m-Raster', 'hoehen_m_nhn': [float(hoehen.min()), float(hoehen.max())]}


def pakethoehen(pfad, status, transform, form):
    if status.get('status') != 'OK':
        raise ValueError('Das Standortpaket benötigt einen vollständig abgeschlossenen DGM1-Abruf.')
    beleg = status['result']
    with pfad.open('rb') as datei:
        if hashlib.file_digest(datei, 'sha256').hexdigest() != beleg['sha256']:
            raise ValueError('DGM1-Prüfsumme stimmt nicht mit dem Abrufbeleg überein.')
    grenzen = array_bounds(*form, transform)
    with rasterio.open(pfad) as raster:
        fenster = from_bounds(*grenzen, raster.transform)
        if raster.crs is None or raster.crs.to_epsg() != 25832 or not raster.window_transform(fenster).almost_equals(transform):
            raise ValueError('DGM1 liegt nicht auf dem Raster des Standortpakets.')
        fenster = fenster.round_offsets().round_lengths()
        if not raster.window_transform(fenster).almost_equals(transform):
            raise ValueError('DGM1-Zellmitten liegen versetzt zum Raster des Standortpakets.')
        hoehen = raster.read(1, window=fenster, masked=True).astype('float32').filled(np.nan)
    if hoehen.shape != form or not np.isfinite(hoehen).all():
        raise ValueError('DGM1 deckt die Paketfläche nicht lückenlos ab.')
    bezug = float(hoehen.min())
    return hoehen - bezug, bezug, beleg
