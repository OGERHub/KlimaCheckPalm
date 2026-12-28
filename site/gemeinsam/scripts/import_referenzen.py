#!/usr/bin/env python3
"""Importiert räumliche REFERENZEN in vorhandene, feste GPKG-Layer.

Der Stand der NACHDIGITALISIERTEN Ebenen wird nie gelöscht/überschrieben.
Externe Requests erfolgen nur bei --osm-download bzw. --baum-url.
"""
from __future__ import annotations
import argparse, json, os, sqlite3, sys
from pathlib import Path
import fiona
import requests
import geopandas as gpd
from shapely.geometry import shape, Point, Polygon, MultiPolygon, LineString, MultiLineString, GeometryCollection, box, mapping
from pyproj import Transformer
import numpy as np
import shapely


def transform(f, geom):
    """Ersatz für das veraltete shapely.ops.transform (Shapely 2): f = pyproj Transformer.transform, 2D."""
    return shapely.transform(geom, lambda c: np.column_stack(f(c[:, 0], c[:, 1])))

sys.path.insert(0, str(Path(__file__).resolve().parent))
from standort_konfig import KONFIG, ROOT, GPKG, HOF   # noqa: E402  Standortordner (KC_SITE_ROOT)
from texte import T  # noqa: E402
from abruf_fortschritt import antwortbloecke  # noqa: E402
PUFFER_M=float(KONFIG['puffer_m'])   # Projektentscheidung 2026-11-11: Untersuchungsgebiet = Hof + 50 m


def untersuchungsgebiet(hof=HOF, puffer=PUFFER_M, mitte=KONFIG.get('mitte_epsg25832'), fenster=KONFIG.get('fenster_m')):
 """Importgebiet: Hof + Puffer, mit fenster_m zusätzlich Quadrat um die Mitte (standort_konfig.gebiet).
 Ohne fenster_m wie bisher nur Hof + Puffer (Helios)."""
 from standort_konfig import gebiet
 ring=None
 if hof is not None and Path(hof).exists():
  ring=json.loads(Path(hof).read_text(encoding='utf-8'))['features'][0]['geometry']['coordinates'][0]
 return gebiet(ring,puffer,mitte,fenster)


# Bis 2026-11-11: 600 x 600 m um den Heliosturm (353178.21…, 5646128.84… bis 353778.21…, 5646728.84…)
AOI=untersuchungsgebiet()
BBOX=box(*AOI)
XY=Transformer.from_crs('EPSG:4326','EPSG:25832',always_xy=True)
LL=Transformer.from_crs('EPSG:25832','EPSG:4326',always_xy=True)
OVERPASS=[
 'https://overpass-api.de/api/interpreter',
 'https://overpass.kumi.systems/api/interpreter',
 'https://overpass.nchc.org.tw/api/interpreter',
]

def ensure_valid_source():
 if not GPKG.is_file():raise FileNotFoundError(f'GeoPackage nicht gefunden: {GPKG}')

def output(layer, records):
 """Ersetzt ausschließlich Inhalte eines Referenzlayers, nicht dessen Schema."""
 ensure_valid_source()
 with fiona.open(GPKG,layer=layer) as src: template=set(src.schema['properties'])
 with sqlite3.connect(GPKG) as con:
  con.execute(f'DELETE FROM "{layer}"')
 with fiona.open(GPKG,mode='a',layer=layer) as out:
  for geom, props in records:
   if geom is None or geom.is_empty:continue
   out.write({'geometry':mapping(geom),'properties':{k:props.get(k) for k in template}})
 return len(records)

def polygonal(g):
 polys=[]
 if isinstance(g,Polygon):polys=[g]
 elif isinstance(g,MultiPolygon):polys=list(g.geoms)
 elif isinstance(g,GeometryCollection):
  for a in g.geoms:
   if a.geom_type=='Polygon':polys.append(a)
   elif a.geom_type=='MultiPolygon':polys.extend(a.geoms)
 polys=[a for a in polys if not a.is_empty and a.area>0.5]
 return MultiPolygon(polys) if polys else None

def linear(g):
 parts=[]
 if isinstance(g,LineString):parts=[g]
 elif isinstance(g,MultiLineString):parts=list(g.geoms)
 elif isinstance(g,GeometryCollection):
  parts=[a for a in g.geoms if isinstance(a,LineString)]
 parts=[a for a in parts if a.length>0.2]
 return MultiLineString(parts) if parts else None

def point(g):
 if isinstance(g,Point):return g
 if isinstance(g,(Polygon,MultiPolygon)):return g.representative_point()
 return None

def get_osm():
 from wfs_abruf import Unvollstaendig
 x0,y0,x1,y1=AOI
 lo0,la0=LL.transform(x0,y0);lo1,la1=LL.transform(x1,y1)
 bounds=f'({la0:.7f},{lo0:.7f},{la1:.7f},{lo1:.7f})'
 query=f'''[out:json][timeout:120];(
 way["highway"]{bounds};
 way["surface"]{bounds};
 way["landuse"]{bounds};
 way["natural"]{bounds};
 way["leisure"]{bounds};
 way["amenity"="parking"]{bounds};
 node["natural"="tree"]{bounds};
 );out geom;'''
 errors=[]; teilweise=None
 import time
 for runde in range(3):
  if runde:
   print(T('cli.site.overpass_round', round=runde+1, pause_s=30*runde),flush=True);time.sleep(30*runde)
  for url in OVERPASS:
   try:
    print(T('cli.site.overpass_request', url=url), flush=True)
    with requests.post(url,data={'data':query},timeout=(15,160),stream=True,headers={'User-Agent':'KlimaCheck-Helios-QGIS/0.1 (school research)'}) as resp:
     resp.raise_for_status()
     payload=json.loads(b''.join(antwortbloecke(resp)))
    if not isinstance(payload.get('elements'),list):raise ValueError('Kein Overpass elements-Array')
    if payload.get('remark') or any(
        (o['type']=='way' and len(o.get('geometry') or [])<2)
        or (o['type']=='node' and ('lat' not in o or 'lon' not in o)) for o in payload['elements']):
     teilweise=len(payload['elements'])
     raise Unvollstaendig(str(payload.get('remark') or 'fehlende Objektgeometrie'), teilweise)
    payload['klimacheck_source'] = url
    d=ROOT/'inputs'/'osm_overpass.json';d.parent.mkdir(exist_ok=True,parents=True);d.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8')
    print(T('cli.site.osm_saved', path=str(d), count=len(payload['elements'])))
    return payload
   except Exception as exc:errors.append(f'Runde {runde+1} {url}: {exc}')
 if teilweise is not None:
  raise Unvollstaendig('Overpass meldete einen unvollständigen Abruf: '+' | '.join(errors), teilweise)
 raise RuntimeError('Overpass-Dienste fehlgeschlagen: '+' | '.join(errors))

def osm_geom(obj):
 if obj.get('type')=='node' and 'lat' in obj:
  return Point(*XY.transform(obj['lon'],obj['lat']))
 if obj.get('type')!='way':return None
 pts=obj.get('geometry') or []
 if len(pts)<2:return None
 coords=[XY.transform(p['lon'],p['lat']) for p in pts]
 if len(coords)>=4 and coords[0]==coords[-1]:
  poly=Polygon(coords)
  if not poly.is_valid:poly=poly.buffer(0)
  return poly
 return LineString(coords)

def osm_records(payload):
 areas=[];paths=[];trees=[]
 for obj in payload.get('elements',[]):
  g=osm_geom(obj)
  if g is None or g.is_empty or not g.intersects(BBOX):continue
  g=g.intersection(BBOX);tags=obj.get('tags',{}) or {}
  oid=f'{obj.get("type")}/{obj.get("id")}'
  if obj.get('type')=='node' and tags.get('natural')=='tree':
   try:h=float(str(tags.get('height','')).replace('m','').strip())
   except (ValueError,TypeError):h=None
   trees.append((g,dict(osm_id=oid,art=tags.get('species') or tags.get('genus') or '',hoehe_m=h,quelle='OpenStreetMap',pruefstatus='ungeprueft')))
  if obj.get('type')=='way' and tags.get('highway'):
   line=linear(g.boundary if isinstance(g,(Polygon,MultiPolygon)) else g)
   if line:paths.append((line,dict(osm_id=oid,highway=tags.get('highway',''),surface=tags.get('surface',''),width=tags.get('width',''),name=tags.get('name',''),quelle='OpenStreetMap',pruefstatus='Achse; Breite unbestimmt')))
  # B14 (creu 28.12.2026): geschlossene Wege mit highway sind nur mit area=yes eine Fläche, sonst nur Weg
  if obj.get('type')=='way' and isinstance(g,(Polygon,MultiPolygon)) and (
   any(k in tags for k in ('landuse','natural','leisure','surface','highway')) or tags.get('amenity')=='parking') and (
   not tags.get('highway') or tags.get('area')=='yes'):
   pg=polygonal(g)
   if pg:areas.append((pg,dict(osm_id=oid,landuse=tags.get('landuse',''),natural=tags.get('natural',''),leisure=tags.get('leisure',''),surface=tags.get('surface',''),highway=tags.get('highway',''),quelle='OpenStreetMap',pruefstatus='nur Referenz; Material prüfen')))
 return areas,paths,trees

def load_osm(payload):
 a,p,t=osm_records(payload)
 return {'osm_flaechen':output('osm_flaechen',a),'osm_wege':output('osm_wege',p),'osm_baeume':output('osm_baeume',t)}

def load_buildings(file):
 # user already owns building polygon GPKG from KlimaCheck v0.1.5; preserve existing editable layers
 p=Path(file)
 df=gpd.read_file(p).to_crs('EPSG:25832')
 rows=[]
 for i,obj in df.iterrows():
  g=polygonal(obj.geometry.intersection(BBOX))
  if g is None:continue
  h=obj.get('height_m',None)
  try:h=float(h)
  except (TypeError,ValueError):h=None
  rows.append((g,dict(objekt_id=str(obj.get('id',i)),quelle=str(obj.get('source','LoD2-Import')),hoehe_m=h,pruefstatus='nach Luftbild prüfen',bemerkung='LoD2 3D-Geometrie liegt separat; diese Ebene zeigt 2D-Projektion')))
 return output('gebauede_amtlich',rows)

def load_trees(file):
 p=Path(file)
 df=gpd.read_file(p)
 if df.crs is None:raise ValueError('Baumquelle ohne KBS – Abbruch; bitte zuerst KBS in QGIS definieren')
 df=df.to_crs('EPSG:25832')
 rec=[]
 for i,item in df.iterrows():
  if item.geometry is None or not item.geometry.intersects(BBOX):continue
  g=point(item.geometry)
  if g is None:continue
  def first(*keys):
   for k in keys:
    if k in item and item[k] is not None:
     v=item[k]
     if str(v).lower() not in ('nan','none',''):return v
   return None
  def num(*keys):
   x=first(*keys)
   if x is None:return None
   try:return float(str(x).replace(',','.'))
   except ValueError:return None
  rec.append((g,dict(objekt_id=str(first('id','OBJECTID','fid','baum_id') or i),art=str(first('art','Art','species','Gattung','DeutscherN') or ''),hoehe_m=num('hoehe_m','hoehe','H_HE','height'),krone_m=num('krone_m','KRONE','krone','crown_diameter_m'),quelle=str(p.name),stand='extern importiert',pruefstatus='ungeprueft / Kronen separat')))
 return output('stadtbaeume',rec)

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--osm-download',action='store_true',help='OSM via Overpass herunterladen und in Referenzebenen speichern')
 ap.add_argument('--osm-json',help='Bereits vorhandene Overpass-Rohdaten (ohne Netzabruf)')
 ap.add_argument('--buildings',help='Vorhandenes KlimaCheck buildings.gpkg mit amtlichen LoD2-2D-Projektionen')
 ap.add_argument('--trees',help='Separat bezogene Baumkatasterdatei GeoJSON/GPKG (nicht automatisch vollständig)')
 args=ap.parse_args()
 status={}
 if args.osm_download or args.osm_json:
  payload=get_osm() if args.osm_download else json.loads(Path(args.osm_json).read_text(encoding='utf-8'))
  status.update(load_osm(payload))
 if args.buildings:status['gebauede_amtlich']=load_buildings(args.buildings)
 if args.trees:status['stadtbaeume']=load_trees(args.trees)
 if not status:ap.error('Mindestens eine Bezugsquelle angeben')
 report={'status':'OK','inhalte':status,'hinweis':'Keine Edit-Layer geändert. Alle Referenzen müssen vor Nutzung verifiziert werden.'}
 from modellkarte_aktualisieren import effective_and_report
 report['modellkarte_aktualisiert']=effective_and_report()
 (ROOT/'data'/'import_status.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
