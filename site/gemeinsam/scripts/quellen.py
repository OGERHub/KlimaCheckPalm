"""Gemeinsame Abrufe für alle Landesadapter: HTTP, OSM (Overpass), ALKIS-WFS, Statusdateien.

Gebiet, Standortordner und GeoPackage kommen aus import_referenzen (standort.json über KC_SITE_ROOT).
Fehlgeschlagene Abrufe werfen eine Ausnahme; die Adapter vermerken sie im Status, nie als leere Landschaft.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import fiona
import geopandas as gpd
import requests
from shapely.geometry import shape

import import_referenzen as imp


def safe_get(url,*,params=None,timeout=(20,90),**kwargs):
    r=requests.get(url,params=params,timeout=timeout,headers={'User-Agent':'KlimaCheck/0.6 research geodata importer','Accept':'application/json, application/xml, */*'},**kwargs)
    r.raise_for_status()
    return r


def save_json(path, data):
    path=Path(path);path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')


def download_osm():
    raw=imp.get_osm()
    counts=imp.load_osm(raw)
    preview=derive_osm_proposals()
    return {'references':counts,'derived_proposals':preview,'elements':len(raw['elements'])}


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


def fetch_alkis(url, typ, quelle):
    """Query official ALKIS Nutzung WFS in UTM, retain unclassified footprints.

    The capabilities may change output formats. GML is read via GDAL/Fiona.
    Unusable responses are logged and NEVER interpreted as an empty landscape.
    """
    params={'SERVICE':'WFS','REQUEST':'GetFeature','VERSION':'2.0.0',
        'TYPENAMES':typ,'SRSNAME':'urn:ogc:def:crs:EPSG::25832',
        'BBOX':','.join(f'{v:.3f}' for v in imp.AOI)+',urn:ogc:def:crs:EPSG::25832',
        'COUNT':2000,'STARTINDEX':0}
    r=safe_get(url,params=params,timeout=(20,180))
    head=r.content[:500].lower()
    if b'exceptionreport' in head or b'exceptiontext' in head:
        raise ValueError(f'ALKIS WFS Exception: {r.text[:500]}')
    if b'<html' in head:raise ValueError('ALKIS WFS returned HTML instead of GML')
    p=imp.ROOT/'inputs'/'alkis_nutzung.gml';p.write_bytes(r.content)
    import warnings
    try:
        with warnings.catch_warnings(record=True) as gdal_hinweise:
            warnings.simplefilter('always')
            df=gpd.read_file(p)
    except Exception as exc:
        raise ValueError('ALKIS GML could not be read by GDAL; inspect inputs/alkis_nutzung.gml') from exc
    if df.crs is None:
        raise ValueError('ALKIS GML has no unambiguous CRS; will not guess')
    df=df.to_crs('EPSG:25832')
    rows=[]
    for i,rec in df.iterrows():
        g=rec.geometry
        if g is None or g.is_empty or not g.intersects(imp.BBOX):continue
        g=imp.polygonal(g.intersection(imp.BBOX))
        if g is None:continue
        props={str(k):str(v)[:200] for k,v in rec.items() if k!='geometry' and v is not None}
        rows.append((g,dict(objekt_id=str(props.get('gml_id') or props.get('id') or i),quelle=quelle,attribute_json=json.dumps(props,ensure_ascii=False)[:3000],pruefstatus='Nutzung != Material; prüfen')))
    # z. B. 'Field with same name (identifier) already exists': GDAL behält das erste Feld;
    # die Attribute gehen nur als Referenz (attribute_json) ein, nicht in die Modellkarte
    hinweise=sorted({str(w.message) for w in gdal_hinweise})
    return {'count':imp.output('alkis_nutzung',rows),'features_returned':len(df),'warning':'ALKIS Nutzung nicht als Bodenmaterial klassifiziert','gdal_hinweise':hinweise}


