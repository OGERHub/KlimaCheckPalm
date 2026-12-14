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
import json
import os
from pathlib import Path
import sys
from pyproj import Transformer
from shapely.geometry import shape, box
sys.path.insert(0,str(Path(__file__).parent))
sys.path.insert(0,str(Path(__file__).parent/'nrw_lod2'))
from texte import T  # noqa: E402
from standort_mitte import standort_setzen
if __name__=='__main__' and os.environ.get('KC_SITE_ROOT'):   # vor dem Import: Gebiet aus standort.json
    standort_setzen(sys.argv[1:],Path(os.environ['KC_SITE_ROOT'])/'standort.json')
import import_referenzen as imp
from nrw_tile_download import download_nrw_tiles
from citygml_batch import load_citygml
from modellkarte_aktualisieren import effective_and_report
from quellen import safe_get, save_json, download_osm, osm_material, derive_osm_proposals  # noqa: F401
import quellen
import koeln_baumkataster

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
    if paths:
        print(T('cli.site.nrw_tiles', count=len(paths)), flush=True)
        fc, info = load_citygml(paths, AOI)
    else:
        fc, info = {'features': []}, {'surfaces': [], '3d_surface_count': 0, 'warnings': []}
    rows=[]
    for feat in fc['features']:
        geom=imp.polygonal(imp.transform(imp.XY.transform,shape(feat['geometry'])).intersection(AL))
        if geom is None:continue
        p=feat['properties'];h=p.get('measuredHeight')
        rows.append((geom,dict(objekt_id=str(feat.get('id')),quelle='Geobasis NRW LoD2 CityGML',hoehe_m=h,pruefstatus='amtliche Geometrie, Luftbildvergleich offen',bemerkung=p.get('footprint_source',''))))
    if any(p['hoehe_m'] is None or p['hoehe_m'] <= 0 for _, p in rows):
        from wfs_abruf import Unvollstaendig
        raise Unvollstaendig('LoD2 enthält Gebäude ohne modellierbare Höhe', len(rows))
    count=imp.output('gebauede_amtlich',rows)
    # Preserve actual 3D polygons, not only flattened 2D building polygons.
    save_json(ROOT/'data'/'lod2_3d_oberflaechen.json',{'source_crs':'EPSG:25832','surfaces':info['surfaces']})
    save_json(ROOT/'inputs'/'nrw_lod2_download.json',download_log)
    status = 'UNVERIFIED' if info['warnings'] else ('OK' if count else 'EMPTY')
    return {'buildings':count, 'uebernommen':count, 'status':status,
            'raw_surfaces_3d':info['3d_surface_count'],'files':download_log['tiles'],
            'absent_tiles':download_log.get('absent_tiles', []), 'parse_warnings':info['warnings']}


def fetch_alkis():
    return quellen.fetch_alkis(ALKIS, 'ave:Nutzung', 'Geobasis NRW ALKIS WFS ave:Nutzung')


def fetch_trees():
    # Explicitly configured historical source for existing site recipes.
    aoi_ll=Transformer.from_crs('EPSG:25832','EPSG:4326',always_xy=True)
    lon0,lat0=aoi_ll.transform(AOI[0],AOI[1]);lon1,lat1=aoi_ll.transform(AOI[2],AOI[3])
    params={'f':'geojson','where':'1=1','outFields':'*','geometry':f'{lon0},{lat0},{lon1},{lat1}',
     'geometryType':'esriGeometryEnvelope','inSR':'4326','outSR':'4326','spatialRel':'esriSpatialRelIntersects',
     'returnGeometry':'true'}
    if not TREES_ARCGIS:raise ValueError('kein Baumkataster in standort.json (baumkataster_arcgis)')
    from wfs_abruf import Unvollstaendig
    index = json.loads(safe_get(TREES_ARCGIS, params={**params, 'f':'json', 'returnGeometry':'false',
                                                     'returnIdsOnly':'true'}, timeout=(20,90)).content)
    ids, id_feld = index.get('objectIds'), index.get('objectIdFieldName')
    if not isinstance(ids, list) or not id_feld or len(set(ids)) != len(ids):
        raise ValueError('Baumkataster: keine eindeutige Objektliste')
    features = []
    for anfang in range(0, len(ids), 200):
        soll = ids[anfang:anfang + 200]
        payload = json.loads(safe_get(TREES_ARCGIS, params={'f':'geojson', 'outFields':'*', 'outSR':'4326',
            'objectIds':','.join(map(str,soll)), 'returnGeometry':'true'}, timeout=(20,90)).content)
        teil = payload.get('features')
        if (payload.get('type') != 'FeatureCollection' or not isinstance(teil,list) or
            len(teil) != len(soll) or {str(f.get('id', f.get('properties',{}).get(id_feld))) for f in teil} != set(map(str,soll))):
            raise Unvollstaendig('Baumkataster: unvollständige Objektliste im Abrufblock', len(features))
        features.extend(teil)
    temp=ROOT/'inputs'/'stadtbaeume_historisch.geojson'
    save_json(temp, {'type':'FeatureCollection', 'features':features})
    n=imp.load_trees(temp) if features else imp.output('stadtbaeume', [])
    # Imp.load_trees uses a provenance file name, but mark the age explicitly.
    return {'count':n, 'uebernommen':n, 'status':'OK' if features else 'EMPTY', 'source':TREES_ARCGIS,
            'source_timestamp':'2017 (historischer Spiegel)',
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
        print(T('cli.site.gpkg_created', path=str(anlegen(imp.GPKG))),flush=True)
    else:
        from gpkg_anlegen import gebiet_aktualisieren
        if gebiet_aktualisieren(imp.GPKG):
            print(T('cli.site.study_area_set', area=str([round(v,1) for v in AOI])),flush=True)
    steps=[('loD2_nrw',lambda:download_buildings(force=args.force_lod2),laender.url('nrw','lod2'),True),
           ('osm',download_osm,'OpenStreetMap / Overpass',True),('alkis_nutzung',fetch_alkis,ALKIS,False)]
    baumquelle = None
    if not args.nur_osm and not args.ohne_baeume:
        if TREES_ARCGIS:
            baumquelle = ('baumkataster_historische_ergänzung', fetch_trees, TREES_ARCGIS, False)
        elif koeln_baumkataster.im_suchraum(AOI):
            baumquelle = ('baumkataster_koeln', koeln_baumkataster.abrufen, koeln_baumkataster.QUELLE['url'], False)
        if baumquelle:
            steps.append(baumquelle)
    if args.nur_osm:
        steps = [steps[1]]
    elif args.ohne_alkis:
        steps = [s for s in steps if s[0] != 'alkis_nutzung']
    report={'checked_at_utc':datetime.now(timezone.utc).isoformat(), 'site':imp.KONFIG['name'],
            'aoi_epsg25832':AOI,'datasources':checks,
            'warning':'Datenstand/Materialzuordnung ungeprüft. Default-Pflaster bleibt für Lücken.'}
    dgm_gebiet = imp.KONFIG.get('dgm1_gebiet_epsg25832', imp.AOI)
    if not args.nur_osm and imp.KONFIG.get('dgm1'):
        from dgm1 import abrufen
        steps.insert(0, ('dgm1', lambda: abrufen('NRW', ROOT, dgm_gebiet), laender.url('nrw', 'dgm1'), True))
    if not args.nur_osm and imp.KONFIG.get('dgm1') and imp.KONFIG.get('dom1'):
        from dgm1 import abrufen
        steps.append(('dom1', lambda: abrufen('NRW', ROOT, dgm_gebiet, 'dom1'), laender.url('nrw', 'dom1'), False))
    quellen.abrufschritte(steps, report, gebiete={'dgm1': dgm_gebiet, 'dom1': dgm_gebiet})
    if baumquelle is None and not args.nur_osm and not args.ohne_baeume:
        checks['baumkataster_historische_ergänzung'] = {'quelle':'Kommunales Baumkataster', 'pflicht':False,
            'gebiet_epsg25832':AOI, 'uebernommen':0, 'status':'NOT_CONFIGURED'}
    try:
        material=effective_and_report()
        checks['bodenmaterial_1m']={'status':'OK','result':{k:material[k] for k in ('fallback_anteil_boden_prozent','nachkartierte_bodenflaeche_m2','fallback_flaeche_m2') if k in material}}
    except Exception as exc:
        checks['bodenmaterial_1m']={'status':'FAILED','error':str(exc)}
    save_json(ROOT/'data'/'autoimport_status.json',report,atomar=True)
    print('\n'+T('cli.site.status_file', path=str(ROOT/'data'/'autoimport_status.json')))
    # OSM required as minimum, do not mark complete when official source is missing
    if checks['osm']['status'] in quellen.ABRUFFEHLER:return 2
    if not args.nur_osm and checks['loD2_nrw']['status'] in quellen.ABRUFFEHLER:return 3
    if 'dgm1' in checks and checks['dgm1']['status'] != 'OK':
        return 5
    return 0 if checks['bodenmaterial_1m']['status'] == 'OK' else 4

if __name__=='__main__':sys.exit(run())
