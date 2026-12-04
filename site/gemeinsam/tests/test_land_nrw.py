import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import importlib.util as _iu
_FEHLT = [m for m in ("fiona", "rasterio", "geopandas") if _iu.find_spec(m) is None]
if _FEHLT:
    raise unittest.SkipTest(f"braucht {_FEHLT} (auf dem Rechenrechner mit der Repo-venv ausführen)")
import fiona
import rasterio
from shapely.geometry import box, mapping

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'scripts'))
with patch.dict(os.environ, KC_SITE_ROOT=str(HERE / "tests" / "standort_nrw")):
    import land_nrw as a
    import import_referenzen as im
    import modellkarte_aktualisieren as mat
    import gpkg_anlegen


class TestAutoimport(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory()
  self.root=Path(self.tmp.name)
  (self.root/'data').mkdir();(self.root/'inputs').mkdir()
  gpkg_anlegen.anlegen(self.root/'data'/'test_kartierung.gpkg')  # leere Vorlage, unabhaengig von lokalen Daten
  self.orig=(im.GPKG,im.ROOT,mat.GPKG,mat.ROOT,mat.OUT,a.ROOT)
  im.GPKG=self.root/'data'/'test_kartierung.gpkg';im.ROOT=self.root
  mat.GPKG=im.GPKG;mat.ROOT=self.root;mat.OUT=self.root/'data';a.ROOT=self.root
 def tearDown(self):
  im.GPKG,im.ROOT,mat.GPKG,mat.ROOT,mat.OUT,a.ROOT=self.orig
  self.tmp.cleanup()
 def test_explicit_osm_surface_and_grass(self):
  tr=im.LL
  def coord(x,y):
   lon,lat=tr.transform(x,y);return {'lon':lon,'lat':lat}
  # Two polygons in actual AOI. One 20x20 asphalt; one 30x10 grass.
  def way(i,rect,tags):
   x0,y0,x1,y1=rect
   return {'type':'way','id':i,'tags':tags,'geometry':[coord(*xy) for xy in [(x0,y0),(x1,y0),(x1,y1),(x0,y1),(x0,y0)]]}
  x,y=im.AOI[:2]
  elements=[way(1,(x+20,y+20,x+40,y+40),{'surface':'asphalt'}),
            way(2,(x+70,y+70,x+100,y+80),{'landuse':'grass'}),
            {'type':'node','id':3,'tags':{'natural':'tree'},**dict(lat=coord(x+88,y+95)['lat'],lon=coord(x+88,y+95)['lon'])}]
  data={'elements':elements}
  r=im.load_osm(data);self.assertEqual(r['osm_flaechen'],2)
  self.assertEqual(r['osm_baeume'],1)
  v=a.derive_osm_proposals();self.assertEqual(v['belag_auto'],1);self.assertEqual(v['gruen_auto'],1)
  report=mat.effective_and_report()
  self.assertGreater(report['automatisch_klassifizierte_ungepruefte_flaeche_m2'],650)
  self.assertEqual(report['nachkartierte_bodenflaeche_m2'],0)
  flaeche=(im.AOI[2]-im.AOI[0])*(im.AOI[3]-im.AOI[1])
  self.assertGreater(report['fallback_flaeche_m2'],flaeche-800)   # alles außer 400 m² Asphalt + 300 m² Rasen
  with rasterio.open(self.root/'data'/'bodenmaterial_1m.tif') as src:
   self.assertIn(4,src.read(1));self.assertIn(3,src.read(1))
  # Manual intervention wins over auto classification.
  with fiona.open(im.GPKG,'a',layer='belag_edit') as layer:
   from shapely.geometry import MultiPolygon
   geom=MultiPolygon([box(x+20,y+20,x+40,y+40)])
   layer.write({'geometry':mapping(geom),'properties':{
    'klasse':'boden','material':'kies','albedo':None,'emissivitaet':None,
    'quelle':'MANUELL','pruefstatus':'geprüft','bearbeiter':'test','erfasst_am':'2026-10-28','notiz':''}})
  report=mat.effective_and_report()
  self.assertAlmostEqual(report['nachkartierte_bodenflaeche_m2'],400,delta=1)
  self.assertLess(report['automatisch_klassifizierte_ungepruefte_flaeche_m2'],350)
  # Re-download should NOT overwrite the human edit.
  im.load_osm(data);a.derive_osm_proposals()
  with fiona.open(im.GPKG,layer='belag_edit') as layer:self.assertEqual(len(layer),1)
 def test_material_translation_no_guess(self):
  self.assertEqual(a.osm_material({'surface':'asphalt'})[0],'asphalt')
  self.assertEqual(a.osm_material({'natural':'grassland'})[0],'rasen')
  self.assertEqual(a.osm_material({'landuse':'school'}),(None,None))
  self.assertEqual(a.osm_material({'highway':'footway'}),(None,None))
 def test_no_synthetic_width(self):
  self.assertIsNone(a.osm_material({'highway':'residential'})[0])
 def test_missing_downloads_are_reported(self):
  with patch.object(a,'download_buildings',side_effect=RuntimeError('offline')),\
       patch.object(a,'download_osm',side_effect=RuntimeError('offline')),\
       patch.object(a,'fetch_trees',side_effect=RuntimeError('offline')),\
       patch.object(a,'fetch_alkis',side_effect=RuntimeError('offline')):
   status=a.run([])
  self.assertEqual(status,2)
  import json
  m=json.loads((self.root/'data'/'autoimport_status.json').read_text())
  self.assertEqual(m['datasources']['loD2_nrw']['status'],'FAILED')
  self.assertEqual(m['datasources']['osm']['status'],'FAILED')
  self.assertEqual(m['datasources']['bodenmaterial_1m']['status'],'OK')
 def test_citygml_data_from_download_not_user_archive(self):
  x,y=im.AOI[:2]
  # Simulate a REAL download returning CityGML, not a user archive.
  def download(bounds,folder,force=False):
   folder=Path(folder);folder.mkdir(parents=True,exist_ok=True)
   path=folder/'LoD2_32_353_5646_1_NW.gml'
   ground=[(x+40,y+40,50),(x+60,y+40,50),(x+60,y+60,50),(x+40,y+60,50),(x+40,y+40,50)]
   roof=[(p[0],p[1],60) for p in ground]
   def coords(arr):return ' '.join(' '.join(map(str,p)) for p in arr)
   xml=f'''<?xml version="1.0"?><core:CityModel xmlns:core="http://www.opengis.net/citygml/2.0" xmlns:bldg="http://www.opengis.net/citygml/building/2.0" xmlns:gml="http://www.opengis.net/gml"><core:cityObjectMember><bldg:Building gml:id="abc"><bldg:boundedBy><bldg:GroundSurface><gml:Polygon><gml:exterior><gml:LinearRing><gml:posList>{coords(ground)}</gml:posList></gml:LinearRing></gml:exterior></gml:Polygon></bldg:GroundSurface></bldg:boundedBy><bldg:boundedBy><bldg:RoofSurface><gml:Polygon><gml:exterior><gml:LinearRing><gml:posList>{coords(roof)}</gml:posList></gml:LinearRing></gml:exterior></gml:Polygon></bldg:RoofSurface></bldg:boundedBy></bldg:Building></core:cityObjectMember></core:CityModel>'''
   path.write_text(xml)
   return [path],{'tiles':[{'filename':path.name,'url':'official.example','bytes':path.stat().st_size}]}
  with patch.object(a,'download_nrw_tiles',side_effect=download):
   result=a.download_buildings()
  self.assertEqual(result['buildings'],1)
  self.assertEqual(result['raw_surfaces_3d'],2)
  with fiona.open(im.GPKG,layer='gebauede_amtlich') as data:self.assertEqual(len(data),1)
if __name__=='__main__':unittest.main()
