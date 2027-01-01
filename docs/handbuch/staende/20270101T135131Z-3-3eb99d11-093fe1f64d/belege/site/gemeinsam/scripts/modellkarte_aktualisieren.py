#!/usr/bin/env python3
"""Erstellt effektive Bodenmaterialkarte aus QGIS-Editorlayern mit lückenlosem,
als Annahme gekennzeichnetem Standardbelag; Gebäude sind NoData (Code 0).
Ungeprüfte Flächen sind MODELLIERT, aber NICHT als kartiert verbucht.

Priorität: Gebäude > belag_edit > gruen_edit > verkehr_edit (nur wenn Material) > basis_default.
Referenzlayer (OSM etc.) ersetzen niemals eine Prüfung oder explizite Nachdigitalisierung.
"""
from __future__ import annotations
import json, sqlite3, sys
from pathlib import Path
import fiona
from shapely.geometry import shape, MultiPolygon, Polygon, GeometryCollection, mapping
from shapely.ops import unary_union
import rasterio
from rasterio.features import rasterize
from rasterio.transform import from_origin

sys.path.insert(0, str(Path(__file__).resolve().parent))
from standort_konfig import ROOT, GPKG   # noqa: E402
from texte import T  # noqa: E402
OUT=ROOT/'data'
sys.path.insert(0,str(Path(__file__).parent))
from import_referenzen import AOI  # noqa: E402  (Hof + 50 m)
BREITE=int(round(AOI[2]-AOI[0]));HOEHE=int(round(AOI[3]-AOI[1]))

# Verbindlicher Kernkatalog; bestehende Codes bleiben für QGIS stabil.
sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core.standort import lade_katalog  # noqa: E402
CODES = {m["name"]: int(c) for c, m in lade_katalog()["materialien"].items()}


def records(layer):
 with fiona.open(GPKG,layer=layer) as db:
  return [(shape(f['geometry']),dict(f['properties'])) for f in db if f.get('geometry')]


# B15 (creu 28.12.2026): Felder der QGIS-Ebenen, die keine Wirkung auf Modellkarte und Rechnung haben; nicht wirksam
# machen, ausgefüllte Werte nur im Qualitätsbericht als „ohne Wirkung“ nennen, keine Sperre
OHNE_WIRKUNG = {"belag_edit": ("albedo", "emissivitaet"), "basis_default": ("albedo", "emissivitaet"),
                "gruen_edit": ("deckungsgrad",), "baeume_edit": ("stamm_m",)}


def ohne_wirkung(ebenen: dict) -> list[dict]:
 """[{ebene, objekt, feld, wert}] der ausgefüllten Felder ohne Wirkung; ebenen: Ebenenname -> [Eigenschaften]."""
 aus=[]
 for ebene,felder in OHNE_WIRKUNG.items():
  for i,props in enumerate(ebenen.get(ebene) or []):
   for feld in felder:
    v=props.get(feld)
    if v is None or str(v).strip().lower() in ('','nan','none'):continue
    aus.append({'ebene':ebene,'objekt':i+1,'feld':feld,'wert':v,'status':'ohne Wirkung'})
 return aus


def _ebenen_eigenschaften():
 vorhanden=set(fiona.listlayers(GPKG))
 aus={}
 for ebene in OHNE_WIRKUNG:
  if ebene in vorhanden:
   with fiona.open(GPKG,layer=ebene) as db:aus[ebene]=[dict(f['properties']) for f in db]
 return aus


def polygonize(geom):
 if geom.is_empty:return None
 if isinstance(geom,Polygon):return MultiPolygon([geom])
 if isinstance(geom,MultiPolygon):return geom
 if isinstance(geom,GeometryCollection):
  pieces=[]
  for item in geom.geoms:
   p=polygonize(item)
   if p:pieces.extend(p.geoms)
  return MultiPolygon(pieces) if pieces else None
 return None


def effective_and_report():
 aoi=records('gebietsgrenze')[0][0]
 base=records('basis_default')
 if len(base)!=1:raise ValueError('basis_default muss genau EIN Polygon enthalten')
 basegeom,bp=base[0]
 if aoi.difference(basegeom).area>0.01:
  raise ValueError('basis_default bedeckt nicht das gesamte Untersuchungsgebiet')
 default_mat=str(bp.get('material') or 'pflaster_standard').strip().lower()
 if default_mat not in CODES:
  raise ValueError(f'Unbekanntes Standardmaterial {default_mat!r}; Materialschlüssel: {list(CODES)}')
 # precedence: reviewed edits FIRST, then automated suggestions, then fallback; automated != verified
 building=records('gebauede_amtlich')
 cover_buildings=unary_union([g.intersection(aoi) for g,p in building]) if building else None
 available=aoi.difference(cover_buildings) if cover_buildings else aoi
 effective=[]; errors=[]; coverage=[]; overlaps=[]
 original_edit=[]
 for layer in ('belag_edit','gruen_edit','verkehr_edit','belag_auto','gruen_auto','verkehr_auto'):
  for i,(g,props) in enumerate(records(layer)):
   geom=g.intersection(aoi)
   if not geom.is_valid:geom=geom.buffer(0)
   if geom.is_empty:continue
   if layer in ('belag_edit','belag_auto'):mat=str(props.get('material') or props.get('klasse') or '').strip().lower()
   elif layer in ('gruen_edit','gruen_auto'):
    raw=str(props.get('vegetation') or props.get('typ') or props.get('material') or '').strip().lower()
    mat={'wiese':'rasen','gras':'rasen','gruen':'rasen','gruenflaeche':'rasen','bepflanzt':'beet','gehoelzflaeche':'gehoelz','baumgruppe':'gehoelz'}.get(raw,raw)
   else:mat=str(props.get('material') or '').strip().lower()
   if not mat:
    errors.append(f'{layer} Objekt {i+1}: kein konkreter Materialeintrag; verbleibt Standard')
    continue
   if mat not in CODES:
    errors.append(f'{layer} Objekt {i+1}: unbekanntes Material {mat!r}; verbleibt Standard')
    continue
   original_edit.append((geom,layer,mat))
   exposed=geom.intersection(available)
   if geom.area-exposed.area>0.01:overlaps.append({'ebene':layer,'objekt':i+1,'ueberdeckt_m2':round(geom.area-exposed.area,2)})
   if exposed.area<=0.01:continue
   effective.append((exposed,mat,layer,'AUTOMATISCH_UNGEPRUEFT' if layer.endswith('_auto') else 'NACHDIGITALISIERT',None,None))
   coverage.append(exposed)
   available=available.difference(exposed)
 # choose the configured background for every otherwise uncovered square meter
 default_alb=bp.get('albedo');default_eps=bp.get('emissivitaet')
 if available.area>0.01:
  effective.append((available,default_mat,'basis_default','UNGEPRUEFTER FALLBACK',default_alb,default_eps))

 with sqlite3.connect(GPKG) as con:
  con.execute('DELETE FROM modell_materialien');con.execute('DELETE FROM luecken_berechnet')
 with fiona.open(GPKG,mode='a',layer='modell_materialien') as db:
  for g,mat,source,status,alb,eps in effective:
   g=polygonize(g)
   if g is None or g.area<=0.01:continue
   db.write({'geometry':mapping(g),'properties':dict(klasse='vegetation' if mat in ('rasen','beet','gehoelz') else 'wasser' if mat=='wasser' else 'boden',material=mat,quelle=source,status=status,flaeche_m2=float(g.area),albedo=alb,emissivitaet=eps)})
 with fiona.open(GPKG,mode='a',layer='luecken_berechnet') as db:
  gg=polygonize(available)
  if gg and gg.area>0.01:db.write({'geometry':mapping(gg),'properties':dict(status='durch Standard modelliert – ungeprüft',flaeche_m2=float(gg.area),notiz='Hier gilt der Standardbelag. Bitte Luftbild/Ortskenntnis kontrollieren und nachdigitalisieren.')})
 # explicit EPSG:25832 affine transform, AOI at 1m
 shapes=[(g,CODES[mat]) for g,mat,source,status,alb,eps in effective]
 array=rasterize(shapes,out_shape=(HOEHE,BREITE),transform=from_origin(AOI[0],AOI[3],1,1),fill=0,dtype='uint8')
 with rasterio.open(OUT/'bodenmaterial_1m.tif',mode='w',driver='GTiff',width=BREITE,height=HOEHE,count=1,dtype='uint8',crs='EPSG:25832',transform=from_origin(AOI[0],AOI[3],1,1),nodata=0,compress='deflate') as dst:dst.write(array,1)
 total_ground=sum(g.area for g,mat,source,status,alb,eps in effective)
 review=sum(g.area for g,mat,source,status,alb,eps in effective if status=='NACHDIGITALISIERT')
 auto=sum(g.area for g,mat,source,status,alb,eps in effective if status=='AUTOMATISCH_UNGEPRUEFT')
 report={
  'untersuchungsraum_m2':round(aoi.area,2),
  'ueberbaute_flaeche_m2':round(aoi.area-total_ground,2),
  'modellierte_bodenflaeche_m2':round(total_ground,2),
  'nachkartierte_bodenflaeche_m2':round(review,2),
  'automatisch_klassifizierte_ungepruefte_flaeche_m2':round(auto,2),
  'fallback_flaeche_m2':round(available.area,2),
  'fallback_anteil_boden_prozent':round(100*available.area/total_ground,2) if total_ground else None,
  'automatisch_klassifiziert_anteil_boden_prozent':round(100*auto/total_ground,2) if total_ground else None,
  'wirklich_geprueft_anteil_boden_prozent':round(100*review/total_ground,2) if total_ground else None,
  'standardmaterial':default_mat,
  'material_gittercodes':CODES,
  'kollisionshinweise':overlaps,
  'datenpruefung':errors,
  'ohne_wirkung':ohne_wirkung(_ebenen_eigenschaften()),
  'hinweis':'Manuelle Edits haben vor automatischer OSM-Klassifizierung Vorrang; letztere bleibt ungeprüft. Raster vollständig auf dem Boden modelliert, NICHT vollständig geprüft. Gebäude Code 0. Kronen separat; Modellparameter sind Annahmen.',
 }
 (OUT/'qualitaetsbericht.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 (OUT/'bodenmaterial_1m_legende.json').write_text(json.dumps({'code_material':{str(v):k for k,v in CODES.items()},'code_0':'Gebäude / außerhalb Boden'} ,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 return report

if __name__=='__main__':
 try: print(json.dumps(effective_and_report(),ensure_ascii=False,indent=2))
 except Exception as exc:print(T('cli.site.error', error=str(exc)),file=sys.stderr);sys.exit(2)
