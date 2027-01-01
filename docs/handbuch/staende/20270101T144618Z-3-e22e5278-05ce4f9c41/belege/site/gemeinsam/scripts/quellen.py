"""Gemeinsame Abrufe für alle Landesadapter: HTTP, OSM (Overpass), ALKIS-WFS, Statusdateien.

Gebiet, Standortordner und GeoPackage kommen aus import_referenzen (standort.json über KC_SITE_ROOT).
Fehlgeschlagene Abrufe werfen eine Ausnahme; die Adapter vermerken sie im Status, nie als leere Landschaft.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from types import SimpleNamespace
from urllib.parse import urlsplit

import fiona
import geopandas as gpd
import requests
from shapely.geometry import shape

import import_referenzen as imp
from texte import T
from abruf_fortschritt import antwortbloecke
import wfs_abruf

ABGESCHLOSSEN = {'OK', 'EMPTY'}
ABRUFFEHLER = {'FAILED', 'INCOMPLETE'}


def safe_get(url,*,params=None,timeout=(20,90),**kwargs):
    print(T('cli.site.request', host=urlsplit(url).hostname), flush=True)
    with requests.get(url,params=params,timeout=timeout,stream=True,headers={'User-Agent':'KlimaCheck/0.6 research geodata importer','Accept':'application/json, application/xml, */*'},**kwargs) as r:
        r.raise_for_status()
        return SimpleNamespace(content=b''.join(antwortbloecke(r)), url=r.url)


def save_json(path, data, *, atomar=False):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    text = json.dumps(data,ensure_ascii=False,indent=2,default=str)+'\n'
    if not atomar:
        path.write_text(text, encoding='utf8')
        return
    temp = NamedTemporaryFile(dir=path.parent, mode='w', encoding='utf8', delete=False)
    try:
        with temp:
            temp.write(text)
        Path(temp.name).replace(path)
    finally:
        Path(temp.name).unlink(missing_ok=True)


def download_osm():
    raw=imp.get_osm()
    counts=imp.load_osm(raw)
    preview=derive_osm_proposals()
    return {'references':counts,'derived_proposals':preview,'elements':len(raw['elements']),
            'uebernommen':sum(counts.values()), 'source':raw.get('klimacheck_source'),
            'source_timestamp':(raw.get('osm3s') or {}).get('timestamp_osm_base'),
            'status':'OK' if raw['elements'] else 'EMPTY'}


def abruf(funktion, quelle, pflicht=False):
    eintrag = {'quelle': quelle, 'pflicht': pflicht, 'gebiet_epsg25832': imp.AOI, 'uebernommen': 0}
    try:
        ergebnis = funktion()
    except wfs_abruf.Unvollstaendig as exc:
        return {**eintrag, 'status': 'INCOMPLETE', 'abgerufen': exc.anzahl, 'error': str(exc)}
    except (TimeoutError, requests.exceptions.Timeout) as exc:
        return {**eintrag, 'status': 'FAILED', 'grund': 'TIMEOUT', 'error': str(exc)}
    except Exception as exc:
        return {**eintrag, 'status': 'FAILED', 'error': str(exc), 'error_type': type(exc).__name__}
    return {**eintrag, 'status': ergebnis.get('status', 'OK'), 'result': ergebnis,
            'quelle': ergebnis.get('source') or quelle, 'uebernommen': ergebnis.get('uebernommen', 0)}


def abrufschritte(schritte, bericht, *, gebiete=None):
    datei = imp.ROOT/'data'/'autoimport_status.json'
    status = bericht['datasources']
    for name, _, quelle, pflicht in schritte:
        status[name] = {'status': 'NOT_RUN', 'quelle': quelle, 'pflicht': pflicht,
                        'gebiet_epsg25832': (gebiete or {}).get(name, imp.AOI), 'uebernommen': 0}
    for name, funktion, quelle, pflicht in schritte:
        print(f'\n--- {name} ---', flush=True)
        status[name]['status'] = 'RUNNING'
        save_json(datei, bericht, atomar=True)
        gebiet = status[name]['gebiet_epsg25832']
        status[name] = {**abruf(funktion, quelle, pflicht), 'gebiet_epsg25832': gebiet}
        save_json(datei, bericht, atomar=True)
        print(json.dumps(status[name], ensure_ascii=False, default=str)[:1000], flush=True)


def osm_material(tags):
    """Only explicit surface/ground-cover tags; other area uses remain unknown."""
    s=(tags.get('surface') or '').strip().lower()
    surface={'asphalt':'asphalt','concrete':'beton','concrete:plates':'beton',
      'paving_stones':'pflaster','sett':'pflaster','cobblestone':'pflaster',
      'gravel':'kies','fine_gravel':'kies','sand':'sand','ground':'boden_offen',
      'earth':'boden_offen','dirt':'boden_offen','grass':'rasen',
      'unpaved':'boden_offen'}
    if s in surface:return surface[s],f'OSM surface={s}'
    if tags.get('landuse') in ('grass','meadow') or tags.get('natural')=='grassland':return 'rasen','OSM Vegetationsklasse'
    if tags.get('natural') in ('wood','scrub') or tags.get('landuse')=='forest':return 'gehoelz','OSM Gehölzklasse'
    if tags.get('natural')=='water' or tags.get('landuse')=='reservoir':return 'wasser','OSM Gewässerklasse'
    return None,None


def derive_osm_proposals():
    """Generate automated, unverified material proposals; no invented road widths."""
    belag=[];gruen=[];roads=[]
    with fiona.open(imp.GPKG,layer='osm_flaechen') as ds:
      for rec in ds:
        g=shape(rec['geometry']);p=dict(rec['properties'])
        mat,reason=osm_material(p)
        if not mat:continue
        vals=dict(material=mat,quelle='OpenStreetMap',pruefstatus='AUTOMATISCH – NICHT KONTROLLIERT',regel=reason,objekt_id=p.get('osm_id'))
        if mat in ('rasen','gehoelz','beet'):
            gruen.append((g,vals))
        else:belag.append((g,vals))
    # A street is a centerline until its actual width is available.
    # Only create a buffer if OSM supplies an explicit width in metres.
    with fiona.open(imp.GPKG,layer='osm_wege') as ds:
      for rec in ds:
        p=dict(rec['properties']);s=str(p.get('width') or '').strip()
        m=re.fullmatch(r'\s*(\d+(?:[.,]\d+)?)\s*(?:m)?\s*',s)
        if not m:continue
        width=float(m.group(1).replace(',','.'))
        if not 0.5<=width<=40:continue
        mat,_=osm_material(p)
        if not mat:continue
        g=shape(rec['geometry']).buffer(width/2,cap_style=2,join_style=2).intersection(imp.BBOX)
        pg=imp.polygonal(g)
        if pg is not None:roads.append((pg,dict(material=mat,quelle='OpenStreetMap',pruefstatus='AUTOMATISCH – Breite aus OSM, NICHT geprüft',regel=f'width={width}m;surface={p.get("surface")}',objekt_id=p.get('osm_id'))))
    return {'belag_auto':imp.output('belag_auto',belag),'gruen_auto':imp.output('gruen_auto',gruen),'verkehr_auto':imp.output('verkehr_auto',roads)}


def fetch_alkis(url, typ, quelle, *, capabilities=None):
    """Query official ALKIS Nutzung WFS in UTM, retain unclassified footprints.

    The capabilities may change output formats. GML is read via GDAL/Fiona.
    Unusable responses are logged and NEVER interpreted as an empty landscape.
    """
    if capabilities is None:
        capabilities = safe_get(url, params={'SERVICE':'WFS','REQUEST':'GetCapabilities','VERSION':'2.0.0'}).content
    ziel = imp.ROOT / 'inputs'
    ziel.mkdir(parents=True, exist_ok=True)
    (ziel / 'alkis_capabilities.xml').write_bytes(capabilities)
    optionen = wfs_abruf.optionen(capabilities)
    # Dienste ohne Paging nach dem beworbenen Einmalabruf abfragen. Die Fläche bleibt begrenzt.
    limit = (optionen['count_default'] or 2000) if optionen['paging'] is False else 2000
    params={'SERVICE':'WFS','REQUEST':'GetFeature','VERSION':'2.0.0',
        'TYPENAMES':typ,'SRSNAME':'urn:ogc:def:crs:EPSG::25832',
        'BBOX':','.join(f'{v:.3f}' for v in imp.AOI)+',urn:ogc:def:crs:EPSG::25832'}

    def holen(query):
        r = safe_get(url, params=query, timeout=(20, 90))
        return r.content, getattr(r, 'url', url)

    erste = holen({**params, 'COUNT': limit})
    seiten, geliefert, erwartet, status = wfs_abruf.seiten(holen, params, erste, paging=optionen['paging'], limit=limit)
    import warnings
    import hashlib
    rows, hinweise, dateien = [], set(), []
    for nr, (data, request_url, count) in enumerate(seiten):
        p = ziel / ('alkis_nutzung.gml' if nr == 0 else f'alkis_nutzung_{nr:04d}.gml')
        p.write_bytes(data)
        p.with_suffix('.gfs').unlink(missing_ok=True)  # GDAL-Schema eines älteren Abrufs
        dateien.append({'datei': p.name, 'url': request_url, 'objekte': count, 'sha256': hashlib.sha256(data).hexdigest()})
        if not count:
            continue
        with warnings.catch_warnings(record=True) as gdal_hinweise:
            warnings.simplefilter('always')
            df = gpd.read_file(p)
        hinweise.update(str(w.message) for w in gdal_hinweise)
        if df.crs is None or len(df) != count:
            raise wfs_abruf.Unvollstaendig(f'ALKIS-Seite {nr}: CRS oder Objektzahl beim GML-Lesen abweichend', geliefert)
        for i, rec in df.to_crs('EPSG:25832').iterrows():
            g = rec.geometry
            if g is None or g.is_empty:
                raise wfs_abruf.Unvollstaendig(f'ALKIS-Seite {nr} enthält eine fehlende Geometrie', geliefert)
            if not g.intersects(imp.BBOX):
                continue
            g = imp.polygonal(g.intersection(imp.BBOX))
            if g is None:
                continue
            props = {str(k):str(v)[:200] for k,v in rec.items() if k!='geometry' and v is not None}
            rows.append((g, dict(objekt_id=str(props.get('gml_id') or props.get('id') or f'{nr}:{i}'), quelle=quelle,
                                 attribute_json=json.dumps(props, ensure_ascii=False), pruefstatus='Nutzung != Material; prüfen')))
    # z. B. 'Field with same name (identifier) already exists': GDAL behält das erste Feld;
    # die Attribute gehen nur als Referenz (attribute_json) ein, nicht in die Modellkarte
    count = imp.output('alkis_nutzung', rows)
    return {'count': count, 'uebernommen': count, 'features_returned': geliefert, 'features_matched': erwartet,
            'source': url, 'featuretyp': typ, 'status': status, 'dateien': dateien, 'wfs': optionen,
            'warning': 'ALKIS Nutzung nicht als Bodenmaterial klassifiziert', 'gdal_hinweise': sorted(hinweise)}


