#!/usr/bin/env python3
"""Landesadapter NRW: LoD2 (CityGML-Kacheln), ALKIS Nutzung, OSM, optional städtisches Baumkataster -> QGIS.

Aufruf über site/standort.sh <standortordner> laden (Land "NRW" in standort.json).

No data is taken from old user uploads. Every source is fetched fresh or cached
from a previous RUN of this script. Every failure is recorded and never replaced
by synthetic features. Re-running preserves all user-edited layers.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import tempfile
from urllib.parse import urlencode
import requests
import fiona
import geopandas as gpd
from pyproj import Transformer
from shapely.geometry import Point, shape, box, mapping
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).parent/'nrw_lod2'))
from standort_mitte import standort_setzen
if __name__=='__main__' and os.environ.get('KC_SITE_ROOT'):   # vor dem Import: Gebiet aus standort.json
    standort_setzen(sys.argv[1:],Path(os.environ['KC_SITE_ROOT'])/'standort.json')
import import_referenzen as imp
from nrw_tile_download import download_nrw_tiles
from citygml_batch import load_citygml
from modellkarte_aktualisieren import effective_and_report
from quellen import safe_get, save_json, download_osm, osm_material, derive_osm_proposals  # noqa: F401
import quellen

ROOT=imp.ROOT   # Standortordner (standort_konfig, KC_SITE_ROOT)
AOI=imp.AOI
AL=box(*AOI)
import laender
ALKIS=laender.url('nrw','alkis')   # Quellenrezept site/gemeinsam/laender/nrw.json
# This secondary public ArcGIS mirror has older source data (~2017). It is
# deliberately labelled HISTORICAL and must not be treated as current.
TREES_ARCGIS=imp.KONFIG.get('baumkataster_arcgis')   # nur wo standort.json eines nennt (Köln: Helios)


def download_buildings(*,force=False):
    raw=ROOT/'inputs'/'nrw_lod2';raw.mkdir(parents=True,exist_ok=True)
    paths,download_log=download_nrw_tiles(AOI,raw,force=force)
    if not paths:raise ValueError('LoD2: keine Kacheln gefunden')
    fc,info=load_citygml(raw,AOI)
    if not fc['features']:raise ValueError('LoD2-Kachel enthält keine Gebäude im AOI')
    rows=[]
    for feat in fc['features']:
        geom=imp.polygonal(imp.transform(imp.XY.transform,shape(feat['geometry'])).intersection(AL))
        if geom is None:continue
        p=feat['properties'];h=p.get('measuredHeight')
        rows.append((geom,dict(objekt_id=str(feat.get('id')),quelle='Geobasis NRW LoD2 CityGML',hoehe_m=h,pruefstatus='amtliche Geometrie, Luftbildvergleich offen',bemerkung=p.get('footprint_source',''))))
    count=imp.output('gebauede_amtlich',rows)
    # Preserve actual 3D polygons, not only flattened 2D building polygons.
    save_json(ROOT/'data'/'lod2_3d_oberflaechen.json',{'source_crs':'EPSG:25832','surfaces':info['surfaces']})
    save_json(ROOT/'inputs'/'nrw_lod2_download.json',download_log)
    return {'buildings':count,'raw_surfaces_3d':info['3d_surface_count'],'files':download_log['tiles']}


def fetch_alkis():
    return quellen.fetch_alkis(ALKIS, 'ave:Nutzung', 'Geobasis NRW ALKIS WFS ave:Nutzung')


def fetch_trees():
    # Explicitly historical fallback until an independently verified newer
    # city WFS URL is integrated. OSM trees are also fetched separately.
    aoi_ll=Transformer.from_crs('EPSG:25832','EPSG:4326',always_xy=True)
    lon0,lat0=aoi_ll.transform(AOI[0],AOI[1]);lon1,lat1=aoi_ll.transform(AOI[2],AOI[3])
    params={'f':'geojson','where':'1=1','outFields':'*','geometry':f'{lon0},{lat0},{lon1},{lat1}',
     'geometryType':'esriGeometryEnvelope','inSR':'4326','outSR':'4326','spatialRel':'esriSpatialRelIntersects',
     'returnGeometry':'true'}
    if not TREES_ARCGIS:raise ValueError('kein Baumkataster in standort.json (baumkataster_arcgis)')
    res=safe_get(TREES_ARCGIS,params=params,timeout=(20,90))
    payload=res.json()
    if 'error' in payload:raise RuntimeError('ArcGIS trees service: '+str(payload['error']))
    if payload.get('type')!='FeatureCollection' or not isinstance(payload.get('features'),list):
        raise ValueError('Baumkataster: keine GeoJSON FeatureCollection')
    save_json(ROOT/'inputs'/'stadtbaeume_historisch.geojson',payload)
    df=gpd.GeoDataFrame.from_features(payload['features'],crs='EPSG:4326')
    # No tree returns valid empty collection; do not silently claim a full inventory.
    if df.empty:
        imp.output('stadtbaeume',[])
        return {'count':0,'notice':'Historische ArcGIS-Baumquelle ohne Treffer; OSM Bäume bleiben separat'}
    temp=ROOT/'inputs'/'stadtbaeume_historisch.geojson'
    n=imp.load_trees(temp)
    # Imp.load_trees uses a provenance file name, but mark the age explicitly.
    return {'count':n,'source':'Sekundärer ArcGIS-Spiegel, Datenstand laut Quelle 2017 / historische Referenz',
            'notice':'Nicht das aktuelle vollständige Stadt-Köln-Baumkataster, nur vorläufige Ergänzung'}


def run(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--nur-osm',action='store_true',help='Für Wiederholungs-/Schnelltests nur OSM, keine LoD2/ALKIS/Bäume')
    ap.add_argument('--ohne-alkis',action='store_true')
    ap.add_argument('--ohne-baeume',action='store_true')
    ap.add_argument('--force-lod2',action='store_true')
    ap.add_argument('--kein-qgis-start',action='store_true',help='wird von site/standort.sh ausgewertet')
    ap.add_argument('--mitte',type=float,nargs=2,metavar=('X','Y'),help='Mitte des Importgebiets, EPSG:25832 (in standort.json gespeichert)')
    ap.add_argument('--mitte-ll',type=float,nargs=2,metavar=('BREITE','LAENGE'),help='Mitte als WGS84-Breite und -Länge')
    ap.add_argument('--fenster',type=float,metavar='M',help='Kantenlänge des Importgebiets in m')
    args=ap.parse_args(argv)
    checks={}
    if not imp.GPKG.exists():
        from gpkg_anlegen import anlegen
        print('GeoPackage fehlt, leere Vorlage angelegt:',anlegen(imp.GPKG),flush=True)
    else:
        from gpkg_anlegen import gebiet_aktualisieren
        if gebiet_aktualisieren(imp.GPKG):
            print('Untersuchungsgebiet auf',[round(v,1) for v in AOI],'gesetzt',flush=True)
    steps=[('loD2_nrw',lambda:download_buildings(force=args.force_lod2)),
           ('osm',download_osm),('baumkataster_historische_ergänzung',fetch_trees),('alkis_nutzung',fetch_alkis)]
    if not TREES_ARCGIS:steps=[s for s in steps if 'baumkataster' not in s[0]]
    if args.nur_osm: steps=[steps[1]]
    else:
      if args.ohne_baeume:steps=[s for s in steps if 'baumkataster' not in s[0]]
      if args.ohne_alkis:steps=[s for s in steps if 'alkis' not in s[0]]
    for name,fn in steps:
        print(f'\n--- {name} ---',flush=True)
        try:
            result=fn()
            checks[name]={'status':'OK','result':result}
            print(json.dumps(result,ensure_ascii=False,default=str)[:1000],flush=True)
        except Exception as exc:
            checks[name]={'status':'FAILED','error':str(exc),'error_type':type(exc).__name__}
            print(f'FEHLER {name}: {type(exc).__name__}: {exc}',file=sys.stderr,flush=True)
    try:
        material=effective_and_report()
        checks['bodenmaterial_1m']={'status':'OK','result':{k:material[k] for k in ('fallback_anteil_boden_prozent','nachkartierte_bodenflaeche_m2','fallback_flaeche_m2') if k in material}}
    except Exception as exc:
        checks['bodenmaterial_1m']={'status':'FAILED','error':str(exc)}
    report={'checked_at_utc':datetime.now(timezone.utc).isoformat(), 'site':imp.KONFIG['name'],
            'aoi_epsg25832':AOI,'datasources':checks,
            'warning':'Datenstand/Materialzuordnung ungeprüft. Default-Pflaster bleibt für Lücken.'}
    save_json(ROOT/'data'/'autoimport_status.json',report)
    print('\nSTATUS:',ROOT/'data'/'autoimport_status.json')
    # OSM required as minimum, do not mark complete when official source is missing
    if checks.get('osm',{}).get('status')!='OK':return 2
    if not args.nur_osm and checks.get('loD2_nrw',{}).get('status')!='OK':return 3
    return 0

if __name__=='__main__':sys.exit(run())
