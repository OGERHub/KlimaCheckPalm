"""Amtliche Höhenraster in m NHN auf das 1-m-Gitter des Standortpakets bringen."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
import re
from xml.etree import ElementTree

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
DOM_RASTER = 'dom1_nhn_m.tif'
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
        raise ValueError('Der amtliche Höhenraster-Kachelindex enthält keine lesbaren Kacheln.')
    if fehlt := sorted(gesucht - katalog.keys()):
        raise Unvollstaendig(f'Höhenraster-Kachelindex ohne Kachel(n) für {fehlt}', 0)
    return [katalog[k] for k in sorted(gesucht)]


def _ablegen(antwort, ordner, name, **details):
    datei = ordner / name
    temp = datei.with_suffix('.part')
    temp.write_bytes(antwort.content)
    temp.replace(datei)
    return {'datei': name, 'url': antwort.url, 'sha256': hashlib.sha256(antwort.content).hexdigest(), **details}


def _dateien(lcode, rezept, gebiet, ordner, produkt):
    url = rezept['url']
    if lcode == 'HE':
        x0, y0, x1, y1 = gebiet
        params = {'SERVICE': 'WCS', 'VERSION': '2.0.1', 'coverageid': rezept['coverage']}
        achsen = ('e', 'n')  # DGM1 gemäß HVBG-Anleitung (Direktabruf).
        beschreibung = None
        if produkt == 'dom1':
            metadaten = safe_get(url, params={**params, 'REQUEST': 'DescribeCoverage'})
            xml = ElementTree.fromstring(metadaten.content)
            umgriff = xml.find('.//{http://www.opengis.net/gml/3.2}Envelope')
            achsen = umgriff.get('axisLabels', '').split() if umgriff is not None else []
            if len(achsen) != 2 or not all(re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*', achse) for achse in achsen):
                raise ValueError('Der DOM1-Dienst meldet keine zwei lesbaren Rasterachsen.')
            crs_uri = umgriff.get('srsName', '')
            crs = CRS.from_user_input(crs_uri)
            richtung = tuple(achse.direction for achse in crs.axis_info)
            if crs.to_epsg() != 25832 or richtung != ('east', 'north'):
                raise ValueError(f'Unerwartetes DOM1-Koordinatenreferenzsystem: {crs.name}')
            beschreibung = _ablegen(metadaten, ordner, 'describe_coverage.xml')
        antwort = safe_get(url, params={**params, 'REQUEST': 'GetCoverage',
                                        'FORMAT': rezept.get('wcs_format', 'GTIFF'),
                                        'SUBSET': [f'{achsen[0]}({x0},{x1})', f'{achsen[1]}({y0},{y1})']})
        if antwort.content.lstrip().startswith(b'<'):
            raise ValueError(f'Der hessische {produkt.upper()}-Dienst lieferte XML statt eines GeoTIFFs.')
        datei = _ablegen(antwort, ordner, f'he_{produkt}.tif', coverage=rezept['coverage'])
        return [datei], beschreibung
    index = safe_get(url + rezept['index'])
    kacheln = nrw_kacheln(index.content, rezept['muster'], gebiet)
    katalog = _ablegen(index, ordner, 'index.json')
    dateien = [_ablegen(safe_get(url + name), ordner, name, jahr=jahr) for jahr, name in kacheln]
    return dateien, katalog


def _horizontales_crs(raster):
    if raster.crs is None:
        raise ValueError('Dem Höhenraster fehlt ein Koordinatenreferenzsystem.')
    crs = CRS.from_wkt(raster.crs.to_wkt())
    if crs.is_compound:
        crs, vertikal = crs.sub_crs_list
        if vertikal.to_epsg() != 7837:  # DHHN2016 height
            raise ValueError(f'Abweichender vertikaler Höhenraster-Bezug: {vertikal.name}')
    if crs.to_epsg() not in (25832, 4647):  # ETRS89 / UTM 32N, mit oder ohne Zonenpräfix
        raise ValueError(f'Abweichender horizontaler Höhenraster-Bezug: {crs.name}')
    return f'EPSG:{crs.to_epsg()}'


def rasterisieren(pfade, gebiet, produkt="dgm1"):
    x0, y0, x1, y1 = gebiet
    transform = from_origin(x0, y1, 1, 1)
    hoehen = np.full((y1-y0, x1-x0), np.nan, dtype='float32')
    for pfad in pfade:
        print(f'{produkt.upper()}: prüfe {pfad.name}', flush=True)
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
        raise Unvollstaendig(f'{produkt.upper()} fehlt in {hoehen.size-gueltig} von {hoehen.size} Rasterzellen.', gueltig)
    return hoehen, transform


def abrufen(lcode, wurzel, grenzen, produkt='dgm1'):
    dateiname = {'dgm1': RASTER, 'dom1': DOM_RASTER}[produkt]
    rezept = laender.quelle(lcode.lower(), produkt)
    x0, y0, x1, y1 = grenzen
    gebiet = (math.floor(x0), math.floor(y0), math.ceil(x1), math.ceil(y1))
    quellordner = wurzel / 'inputs' / produkt
    quellordner.mkdir(parents=True, exist_ok=True)
    dateien, katalog = _dateien(lcode, rezept, gebiet, quellordner, produkt)
    hoehen, transform = rasterisieren([quellordner / eintrag['datei'] for eintrag in dateien], gebiet, produkt)
    ziel = wurzel / 'data' / dateiname
    temp = ziel.with_suffix('.part')
    with rasterio.open(temp, 'w', driver='GTiff', crs=CRS_MODELL, transform=transform,
                       height=hoehen.shape[0], width=hoehen.shape[1], count=1, dtype='float32', compress='deflate') as raster:
        raster.write(hoehen, 1)
        raster.set_band_unit(1, 'm')
    temp.replace(ziel)
    with ziel.open('rb') as raster:
        sha256 = hashlib.file_digest(raster, 'sha256').hexdigest()
    return {'status': 'OK', 'source': rezept['url'], 'uebernommen': len(dateien), 'dateien': dateien,
            'index': katalog if lcode == 'NRW' else None,
            **({'describe_coverage': katalog} if produkt == 'dom1' and lcode == 'HE' else {}),
            'raster': f'data/{dateiname}', 'sha256': sha256, 'gebiet_epsg25832': gebiet,
            'hoehenbezug': rezept['hoehenbezug'], 'lizenz': rezept['lizenz'], 'zellen': int(hoehen.size),
            'resampling': 'Nächster Nachbar auf 1-m-Raster', 'hoehen_m_nhn': [float(hoehen.min()), float(hoehen.max())]}


def paketraster(pfad, status, transform, form, produkt='DGM1'):
    if status.get('status') != 'OK':
        raise ValueError(f'Das Standortpaket benötigt einen vollständig abgeschlossenen {produkt}-Abruf.')
    beleg = status['result']
    with pfad.open('rb') as datei:
        if hashlib.file_digest(datei, 'sha256').hexdigest() != beleg['sha256']:
            raise ValueError(f'{produkt}-Prüfsumme stimmt nicht mit dem Abrufbeleg überein.')
    grenzen = array_bounds(*form, transform)
    with rasterio.open(pfad) as raster:
        fenster = from_bounds(*grenzen, raster.transform)
        if raster.crs is None or raster.crs.to_epsg() != 25832 or not raster.window_transform(fenster).almost_equals(transform):
            raise ValueError(f'{produkt} liegt nicht auf dem Raster des Standortpakets.')
        fenster = fenster.round_offsets().round_lengths()
        if not raster.window_transform(fenster).almost_equals(transform):
            raise ValueError(f'{produkt}-Zellmitten liegen versetzt zum Raster des Standortpakets.')
        hoehen = raster.read(1, window=fenster, masked=True).astype('float32').filled(np.nan)
    if hoehen.shape != form or not np.isfinite(hoehen).all():
        raise ValueError(f'{produkt} deckt die Paketfläche nicht lückenlos ab.')
    return hoehen, beleg


def pakethoehen(pfad, status, transform, form):
    hoehen, beleg = paketraster(pfad, status, transform, form)
    bezug = float(hoehen.min())
    return hoehen - bezug, bezug, beleg
