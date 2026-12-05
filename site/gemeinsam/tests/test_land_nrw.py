import os
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, Mock, patch
import importlib.util as _iu
_FEHLT = [m for m in ("fiona", "rasterio", "geopandas") if _iu.find_spec(m) is None]
if _FEHLT:
    raise unittest.SkipTest(f"braucht {_FEHLT} (auf dem Rechenrechner mit der Repo-venv ausführen)")
import fiona
import geopandas as gpd
import rasterio
from shapely.geometry import box, mapping

HERE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(HERE/'scripts'))
with patch.dict(os.environ, KC_SITE_ROOT=str(HERE / "tests" / "standort_nrw")):
    import land_nrw as a
    import import_referenzen as im
    import modellkarte_aktualisieren as mat
    import gpkg_anlegen
    import quellen
    import abruf_fortschritt
    import nrw_tile_download as kacheln
    from wfs_abruf import Unvollstaendig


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
       patch.object(a.koeln_baumkataster,'abrufen',side_effect=RuntimeError('offline')),\
       patch.object(a,'fetch_alkis',side_effect=RuntimeError('offline')):
   status=a.run([])
  self.assertEqual(status,2)
  import json
  m=json.loads((self.root/'data'/'autoimport_status.json').read_text())
  self.assertEqual(m['datasources']['loD2_nrw']['status'],'FAILED')
  self.assertEqual(m['datasources']['osm']['status'],'FAILED')
  self.assertEqual(m['datasources']['bodenmaterial_1m']['status'],'OK')
 def test_koelner_baumkataster_verwendet_paging_und_referenzpunkte(self):
  quelle = a.koeln_baumkataster
  cap = b'''<wfs:WFS_Capabilities xmlns:wfs="http://www.opengis.net/wfs/2.0"
     xmlns:ows="http://www.opengis.net/ows/1.1" version="2.0.0">
     <ows:OperationsMetadata>
       <ows:Constraint name="ImplementsResultPaging"><ows:DefaultValue>true</ows:DefaultValue></ows:Constraint>
       <ows:Constraint name="CountDefault"><ows:DefaultValue>1</ows:DefaultValue></ows:Constraint>
     </ows:OperationsMetadata>
     <wfs:FeatureTypeList><wfs:FeatureType><wfs:Name>test:Baum</wfs:Name>
       <wfs:DefaultCRS>urn:ogc:def:crs:EPSG::4326</wfs:DefaultCRS>
       <wfs:OtherCRS>urn:ogc:def:crs:EPSG::25832</wfs:OtherCRS>
       <wfs:OtherCRS>urn:ogc:def:crs:EPSG::3857</wfs:OtherCRS>
     </wfs:FeatureType></wfs:FeatureTypeList></wfs:WFS_Capabilities>'''
  x, y = im.AOI[0] + 20, im.AOI[1] + 20
  seiten = []

  def holen(url, *, params):
   self.assertEqual(url, quelle.QUELLE['url'])
   if params['REQUEST'] == 'GetCapabilities':
    return SimpleNamespace(content=cap, url=url)
   self.assertEqual(params['TYPENAMES'], 'test:Baum')
   self.assertEqual(params['COUNT'], 1)
   self.assertEqual(params['BBOX'], ','.join(map(str, (*im.AOI, 'urn:ogc:def:crs:EPSG::25832'))))
   i = params.get('STARTINDEX', 0)
   seiten.append(i)
   gml = f'''<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"
      xmlns:gml="http://www.opengis.net/gml/3.2" xmlns:test="urn:test"
      numberMatched="2" numberReturned="1">
      <wfs:member><test:Baum gml:id="baum.{i}"><test:baumart>Winterlinde</test:baumart>
       <test:Höhe_-_m>{16 if i == 0 else 0}</test:Höhe_-_m>
       <test:Kronendurchmesser_-_m>{'7,5' if i == 0 else 'nan'}</test:Kronendurchmesser_-_m>
       <test:lage><gml:Point srsName="urn:ogc:def:crs:EPSG::25832"><gml:pos>{x + i} {y}</gml:pos>
       </gml:Point></test:lage></test:Baum></wfs:member></wfs:FeatureCollection>'''
   return SimpleNamespace(content=gml.encode(), url=f'{url}?STARTINDEX={i}')

  with patch.object(quellen, 'safe_get', side_effect=holen):
   result = quelle.abrufen()
  self.assertEqual(seiten, [0, 1])
  self.assertEqual((result['status'], result['uebernommen'], result['features_matched']), ('OK', 2, 2))
  self.assertEqual(len(result['dateien']), 3)
  self.assertTrue(all(len(d['sha256']) == 64 for d in result['dateien']))
  with fiona.open(im.GPKG, layer='stadtbaeume') as layer:
   baeume = list(layer)
  self.assertEqual([b.properties['objekt_id'] for b in baeume], ['baum.0', 'baum.1'])
  self.assertEqual(tuple(baeume[0].geometry.coordinates), (x, y))
  self.assertEqual(baeume[0].properties['art'], 'Winterlinde')
  self.assertEqual(baeume[0].properties['hoehe_m'], 16)
  self.assertEqual(baeume[0].properties['krone_m'], 7.5)
  self.assertIsNone(baeume[1].properties['hoehe_m'])
  self.assertIsNone(baeume[1].properties['krone_m'])

 def test_koelner_baumkataster_ist_regional_und_optional(self):
  quelle = a.koeln_baumkataster
  self.assertTrue(quelle.im_suchraum((353170, 5644434, 353470, 5644734)))
  self.assertFalse(quelle.im_suchraum((459900, 5765700, 460100, 5765900)))
  leer = {'status': 'EMPTY', 'uebernommen': 0}
  with patch.object(a, 'TREES_ARCGIS', None), patch.object(a, 'AOI', (353170, 5644434, 353470, 5644734)), \
       patch.object(a, 'download_buildings', return_value=leer), patch.object(a, 'download_osm', return_value=leer), \
       patch.object(a, 'fetch_alkis', return_value=leer), \
       patch.object(quelle, 'abrufen', side_effect=Unvollstaendig('Test: Folgeseite fehlt', 1)) as abruf:
   self.assertEqual(a.run([]), 0)
   status = json.loads((self.root/'data'/'autoimport_status.json').read_text())['datasources']['baumkataster_koeln']
   self.assertEqual((status['status'], status['pflicht'], status['abgerufen']), ('INCOMPLETE', False, 1))
   self.assertEqual(a.run(['--ohne-baeume']), 0)
   self.assertEqual(abruf.call_count, 1)

 def test_koelner_baumkataster_erkennt_ausschnitt_ausserhalb_des_quellgebiets(self):
  quelle = a.koeln_baumkataster
  cap = b'''<wfs:WFS_Capabilities xmlns:wfs="http://www.opengis.net/wfs/2.0"
     xmlns:ows="http://www.opengis.net/ows/1.1" version="2.0.0">
     <wfs:FeatureTypeList><wfs:FeatureType><wfs:Name>ms:baumkataster</wfs:Name>
       <wfs:DefaultCRS>urn:ogc:def:crs:EPSG::25832</wfs:DefaultCRS>
       <ows:WGS84BoundingBox><ows:LowerCorner>6.810563 50.830435</ows:LowerCorner>
        <ows:UpperCorner>7.125922 51.074806</ows:UpperCorner></ows:WGS84BoundingBox>
     </wfs:FeatureType></wfs:FeatureTypeList></wfs:WFS_Capabilities>'''
  with patch.object(im, 'AOI', [352655.0, 5626235.0, 352955.0, 5626535.0]), \
       patch.object(quellen, 'safe_get', return_value=SimpleNamespace(content=cap, url=quelle.QUELLE['url'])) as abruf:
   result = quelle.abrufen()
  self.assertEqual((result['status'], result['uebernommen']), ('OUTSIDE_COVERAGE', 0))
  self.assertEqual(result['quellgebiet_wgs84'], [6.810563, 50.830435, 7.125922, 51.074806])
  abruf.assert_called_once_with(quelle.QUELLE['url'], params={
   'SERVICE': 'WFS', 'REQUEST': 'GetCapabilities', 'ACCEPTVERSIONS': '2.0.0'})
 def test_alkis_mehr_als_zweitausend_objekte(self):
  from types import SimpleNamespace
  ausgang = []
  def holen(url, *, params, **kwargs):
   start = params.get('STARTINDEX', 0)
   count = min(params['COUNT'], 2001 - start)
   ausgang.append(start)
   members = ''.join(f'<member><land id="f{i}" /></member>' for i in range(start, start+count))
   return SimpleNamespace(content=f'<FeatureCollection numberMatched="2001" numberReturned="{count}">{members}</FeatureCollection>'.encode())
  def read(path):
   from xml.etree import ElementTree as ET
   ids = [node.get('id') for node in ET.parse(path).findall('./member/land')]
   x, y = im.AOI[:2]
   return gpd.GeoDataFrame({'gml_id':ids}, geometry=[box(x+1,y+1,x+2,y+2)]*len(ids),crs=25832)
  cap = b'<WFS_Capabilities><Constraint name="ImplementsResultPaging"><DefaultValue>true</DefaultValue></Constraint></WFS_Capabilities>'
  with patch.object(quellen,'safe_get', side_effect=holen), patch.object(quellen.gpd,'read_file',side_effect=read):
   result = quellen.fetch_alkis('example','ave:Nutzung','Test',capabilities=cap)
  self.assertEqual(ausgang,[0,2000])
  self.assertEqual((result['status'],result['uebernommen']),('OK',2001))
 def test_alkis_erfolgreich_ohne_treffer(self):
  from types import SimpleNamespace
  payload = b'<FeatureCollection numberMatched="0" numberReturned="0" />'
  with patch.object(quellen,'safe_get', return_value=SimpleNamespace(content=payload)), \
       patch.object(quellen.gpd,'read_file',side_effect=AssertionError('leeres GML braucht kein GDAL')):
   result = quellen.fetch_alkis('example','ave:Nutzung','Test',capabilities=b'<WFS_Capabilities/>')
  self.assertEqual((result['status'],result['uebernommen']),('EMPTY',0))
 def test_overpass_verwirft_teilantworten(self):
  import json
  payloads = [
   {'elements': [], 'remark': 'query timed out'},
   {'elements': [{'type': 'way', 'id': 42}]},
   {'elements': []},
  ]
  antworten = []
  for payload in payloads:
   antwort = MagicMock(url='https://overpass.example/')
   antwort.__enter__.return_value = antwort
   antwort.iter_content.return_value = [json.dumps(payload).encode()]
   antworten.append(antwort)
  with patch.object(im, 'OVERPASS', ['erster', 'zweiter', 'dritter']), \
       patch.object(im.requests, 'post', side_effect=antworten) as post:
   ergebnis = im.get_osm()
  self.assertEqual(post.call_count, 3)
  self.assertEqual(ergebnis, {'elements': [], 'klimacheck_source': 'dritter'})
 def test_unvollstaendiger_pflichtabruf_wird_abgelehnt(self):
  import json
  with patch.object(a,'download_buildings',side_effect=Unvollstaendig('Kachelausfall',1)), \
       patch.object(a,'download_osm',return_value={'status':'EMPTY','uebernommen':0}), \
       patch.object(a.koeln_baumkataster,'abrufen',side_effect=RuntimeError('offline')), \
       patch.object(a,'fetch_alkis',side_effect=RuntimeError('offline')):
   self.assertEqual(a.run([]),3)
  m=json.loads((self.root/'data'/'autoimport_status.json').read_text())['datasources']
  self.assertEqual((m['loD2_nrw']['status'],m['loD2_nrw']['abgerufen']),('INCOMPLETE',1))
  self.assertEqual((m['osm']['status'],m['alkis_nutzung']['status']),('EMPTY','FAILED'))
 def test_status_enthaelt_aktiven_abruf_vor_dem_blockierenden_aufruf(self):
  import json
  pfad=self.root/'data'/'autoimport_status.json'
  def blockiert():
   quellstatus=json.loads(pfad.read_text())['datasources']
   self.assertEqual(quellstatus['loD2_nrw']['status'], 'RUNNING')
   self.assertEqual(quellstatus['osm']['status'], 'NOT_RUN')
   raise TimeoutError('LoD2: Lesefrist erreicht')
  bericht={'datasources':{}}
  quellen.abrufschritte([('loD2_nrw',blockiert,'LoD2',True),('osm',lambda:{'status':'EMPTY'},'OSM',True)],bericht)
  status=json.loads(pfad.read_text())['datasources']
  self.assertEqual((status['loD2_nrw']['status'], status['loD2_nrw']['grund']), ('FAILED', 'TIMEOUT'))
  self.assertEqual(status['osm']['status'], 'EMPTY')
 def test_aktive_kachel_darf_weiter_laden(self):
  zeit=0
  def langsam(**kwargs):
   nonlocal zeit
   yield b'<CityModel>'
   zeit+=601
   yield b'</CityModel>'
  session=Mock()
  antwort=MagicMock(status_code=200,url='https://nrw.example/kachel.gml')
  antwort.iter_content.side_effect=langsam
  antwort.__enter__.return_value=antwort
  session.get.return_value=antwort
  ziel=self.root/'inputs'/'nrw_lod2'
  fortschritt=self.root/'fortschritt.json'
  mitteilung = []
  with patch.dict(os.environ, KC_OPENDATA_FORTSCHRITT=str(fortschritt)), \
       patch.object(abruf_fortschritt, 'monotonic', side_effect=lambda: zeit), \
       patch.object(abruf_fortschritt, 'print', side_effect=lambda zeile, **_: mitteilung.append(zeile), create=True):
   dateien, _ = kacheln.download_nrw_tiles([353719,5644418,353999,5644718],ziel,session=session)
  self.assertEqual(session.get.call_count, 1)
  self.assertEqual(dateien[0].read_bytes(), b'<CityModel></CityModel>')
  self.assertEqual(mitteilung, ['Abruf nrw.example: 11 Bytes gelesen','Abruf nrw.example: 23 Bytes gelesen'])
  import json
  self.assertEqual(json.loads(fortschritt.read_text()), {'quelle':'nrw.example', 'bytes':23})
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
