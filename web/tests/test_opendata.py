"""Importphasen, Projektregistrierung und portable Paketmetadaten."""
import json
import hashlib
from pathlib import Path
import subprocess
import tempfile
import threading
import zipfile
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock, patch

from klimacheck_core.ablage import sha256
from klimacheck_web import lieferung, opendata, vektorvorlagen
from web.tests.test_profile import speicher


class OpenDataImport(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.r = Path(temp.name)
        self.sp = speicher(self.r)
        self.q = SimpleNamespace(name='neuer_hof', titel='Neuer Hof', land='HE', breite=50.81, laenge=8.77,
                                 breite_m=100, laenge_m=80)
        self.mitte, self.kern = opendata.validieren(self.q)

    def _adapter(self, args, *, env, **kw):
        ort = Path(env['KC_SITE_ROOT'])
        if Path(args[1]).name == 'land_he.py':
            konfig = json.loads((ort / 'standort.json').read_text())
            self.assertEqual(konfig['fenster_m'], 300)
            self.assertEqual(konfig['mitte_epsg25832'], self.mitte)
            self.assertEqual(self.kern[2] - self.kern[0], 100)
            self.assertTrue(konfig['dgm1'])
            self.assertEqual(konfig['dgm1_gebiet_epsg25832'], [int(v)+delta for v,delta in zip(self.kern,(-100,-100,100,100))])
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({
                'checked_at_utc': '2026-12-04T12:00:00+00:00', 'datasources': {
                    'lod2_hessen': {'status': 'OK'}, 'alkis': {'status': 'FAILED'}, 'osm': {'status': 'OK'},
                    'dgm1': {'status': 'OK', 'pflicht': True},
                },
            }))
        else:
            import numpy as np
            import rasterio
            from rasterio.transform import from_origin

            rezept = Path(args[2])
            self.assertEqual(json.loads(rezept.read_text())['export']['kern'], self.kern)
            self.assertFalse(self.sp._projekt(self.q.name).exists())
            paket = ort.parent / 'paket'
            paket.mkdir()
            (paket / 'paket.json').write_text(json.dumps({'export': {'geopackage': str(ort)},
                                                          'dynamik_ausdehnung': [1, 81, 1, 101], 'zelle_m': 1,
                                                          'gelaende_ursprung_m_nhn': 99}))
            (paket / 'gelaende_m.tif').touch()
            with rasterio.open(paket / 'herkunft.tif', 'w', driver='GTiff', width=102, height=82,
                               count=1, dtype='uint8', transform=from_origin(350000, 5600000, 1, 1)) as raster:
                raster.write(np.full((82, 102), 3, dtype=np.uint8), 1)
            (paket / 'export_bericht.json').write_text(json.dumps({'paket': str(paket)}))

    def test_import_veroeffentlicht_fertiges_paket_mit_herkunft(self):
        phasen = []
        aufrufe = []
        ziel = self.sp._projekt(self.q.name)

        def registrieren(ablegen):
            self.assertFalse(ziel.exists())
            aufrufe.append('registriert')
            ablegen()

        # Das künstliche Paket hat keine Raster; die Erfassungsprüfung vor dem Anlegen (28.12.2026) läuft mit Attrappe
        with patch('klimacheck_core.standort.lade_paket') as laden, \
             patch('klimacheck_core.standort.erfassung_pruefen', return_value=[]) as pruefen:
            ergebnis = opendata.bauen(self.sp, self.q, self.mitte, self.kern, registrieren, phasen.append,
                                        ausfuehren=self._adapter)
        pruefen.assert_called_once()
        self.assertIs(pruefen.call_args.args[0], laden.return_value)
        self.assertEqual(phasen, ['downloading', 'building'])
        self.assertEqual(aufrufe, ['registriert'])
        self.assertEqual({a['ebene']: a['status'] for a in ergebnis['abrufe']},
                         {'lod2_hessen': 'OK', 'alkis': 'FAILED', 'osm': 'OK', 'dgm1': 'OK'})
        self.assertEqual(ergebnis['kern_m'], [100, 80])
        self.assertEqual(ergebnis['fallback_m2'], 8000)
        kopf = json.loads((ziel / 'paket/paket.json').read_text())
        self.assertEqual(kopf['export']['geopackage'], '../eingaben/data/kartierung.gpkg')
        self.assertIn('OpenStreetMap', (ziel / 'HERKUNFT.md').read_text())
        self.assertIn(sha256(ziel / 'paket/paket.json'), (ziel / 'paket/PRUEFSUMMEN.sha256').read_text())

    def test_herkunft_nennt_kommunalen_anbieter_und_wfs_featuretyp(self):
        opendata._herkunft(self.r, {'checked_at_utc': '2026-12-05T00:00:00Z', 'datasources': {
            'baumkataster_koeln': {'status': 'OK', 'uebernommen': 2, 'result': {'featuretyp': 'test:Baum'}},
        }}, 'NRW')
        herkunft = (self.r / 'HERKUNFT.md').read_text(encoding='utf-8')
        self.assertIn('Stadt Köln, Amt für Landschaftspflege und Grünflächen, Baumkataster - Stadt Köln (test:Baum)', herkunft)
        self.assertIn('dl-de/zero-2-0', herkunft)

    def test_herkunft_in_sprache_des_imports(self):
        opendata._herkunft(self.r, {'checked_at_utc': '2026-12-05T00:00:00Z', 'datasources': {}}, 'NRW', 'en')
        herkunft = (self.r / 'HERKUNFT.md').read_text(encoding='utf-8')
        self.assertTrue(herkunft.startswith('# Provenance of the site data'))
        self.assertIn('| Layer | Source | Required |', herkunft)
        opendata._herkunft(self.r, {'checked_at_utc': '2026-12-05T00:00:00Z', 'datasources': {}}, 'NRW')
        self.assertTrue((self.r / 'HERKUNFT.md').read_text(encoding='utf-8').startswith('# Herkunft der Standortdaten'))

    def test_fehler_veroeffentlicht_keine_dateien(self):
        def fehler(*args, **kw):
            kw["stdout"].write(b"LoD2 fehlt\n")
            raise subprocess.CalledProcessError(2, args[0])

        with self.assertLogs(opendata.__name__, level="ERROR") as protokoll:
            with self.assertRaises(subprocess.CalledProcessError):
                opendata.bauen(self.sp, self.q, self.mitte, self.kern, None, lambda _: None, ausfuehren=fehler)
        self.assertIn("LoD2 fehlt", "\n".join(protokoll.output))
        self.assertFalse(self.sp._projekt(self.q.name).exists())
        self.assertFalse(list((self.r / 'projekte').glob('.opendata-*')))

    def test_unvollstaendiger_pflichtabruf_veroeffentlicht_nichts(self):
        def adapter(args, *, env, **kw):
            ort = Path(env['KC_SITE_ROOT'])
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({'datasources': {
                'osm': {'status': 'INCOMPLETE', 'pflicht': True, 'abgerufen': 35}}}))
            self.assertEqual(Path(args[1]).name, 'land_he.py')

        with self.assertRaises(opendata.ImportFehlgeschlagen) as error:
            opendata.bauen(self.sp,self.q,self.mitte,self.kern,None,lambda _:None,ausfuehren=adapter)
        self.assertEqual(error.exception.daten[0]['status'], 'INCOMPLETE')
        self.assertFalse(self.sp._projekt(self.q.name).exists())

    def test_timeout_unterscheidet_laufende_und_unversuchte_abrufe(self):
        self.q.land = 'NRW'

        def adapter(args, *, env, **kw):
            ort = Path(env['KC_SITE_ROOT'])
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({'datasources': {
                'loD2_nrw': {'status': 'RUNNING', 'pflicht': True},
                'osm': {'status': 'NOT_RUN', 'pflicht': True},
            }}))
            raise subprocess.TimeoutExpired(args, kw['timeout'])

        with self.assertRaises(opendata.ImportFehlgeschlagen) as error:
            opendata.bauen(self.sp, self.q, self.mitte, self.kern, None, lambda _: None, ausfuehren=adapter)
        self.assertEqual(error.exception.grund, 'DOWNLOAD_TIMEOUT')
        loD2, osm = error.exception.daten
        self.assertEqual((loD2['status'], loD2['grund']), ('FAILED', 'TIMEOUT'))
        self.assertEqual(osm['status'], 'NOT_RUN')
        self.assertFalse(self.sp._projekt(self.q.name).exists())

    def test_dgm1_mit_luecke_sperrt_webimport_vor_paketbau(self):
        def adapter(args, *, env, **kw):
            self.assertEqual(Path(args[1]).name, 'land_he.py')
            ort = Path(env['KC_SITE_ROOT'])
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({'datasources': {
                'lod2_hessen': {'status': 'OK', 'pflicht': True},
                'osm': {'status': 'OK', 'pflicht': True},
                'dgm1': {'status': 'INCOMPLETE', 'pflicht': True},
            }}))

        with self.assertRaises(opendata.ImportFehlgeschlagen) as error:
            opendata.bauen(self.sp, self.q, self.mitte, self.kern, None, lambda _: None, ausfuehren=adapter)
        self.assertEqual(error.exception.daten[-1]['status'], 'INCOMPLETE')
        self.assertFalse(self.sp._projekt(self.q.name).exists())

    def test_optional_fehlendes_dom_mit_echtem_paket_registrieren_neu_laden_und_treiber(self):
        import numpy as np
        from klimacheck_core import dom_baum, palm_treiber, standort
        def adapter(args, *, env, **kw):
            ort = Path(env['KC_SITE_ROOT'])
            if Path(args[1]).name == 'land_he.py':
                self._adapter(args, env=env, **kw)
                datei = ort / 'data/autoimport_status.json'
                status = json.loads(datei.read_text())
                status['datasources']['dom1'] = {'status': 'FAILED', 'pflicht': False}
                datei.write_text(json.dumps(status))
            else:
                h = np.zeros((82, 102))
                s = standort.Standort('synthetisch', 50.81, 8.77, 25832,
                        self.kern[0]-1, self.kern[1]-1, 1, h, np.full(h.shape, 3), np.full(h.shape, 3),
                        gelaende=np.arange(h.size).reshape(h.shape)*.125, gelaende_ursprung_m_nhn=99.)
                standort.schreibe_paket(s, ort.parent / 'paket', kopf_extra={
                    'dynamik_ausdehnung': [1, 81, 1, 101], 'export': {'geopackage': str(ort)}})
        ziel = self.sp._projekt(self.q.name)
        registrierungen = []
        def registrieren(ablegen):
            self.assertFalse(ziel.exists())
            ablegen()
            registrierungen.append(self.q.name)
        # Nur die externen Abrufe und der vorgelagerte Bau werden ersetzt; Leser und Erfassungsprüfung sind echt.
        ergebnis = opendata.bauen(self.sp, self.q, self.mitte, self.kern, registrieren,
                                 lambda _: None, ausfuehren=adapter)
        self.assertEqual(registrierungen, [self.q.name])
        self.assertEqual(next(z['status'] for z in ergebnis['abrufe'] if z['ebene']=='dom1'), 'FAILED')
        paket = ziel / 'paket'
        neu = standort.lade_paket(paket)
        kopf = json.loads((paket / 'paket.json').read_text())
        self.assertFalse(dom_baum.verfuegbar(paket, kopf))
        felder = palm_treiber.pids_felder(neu, standort.lade_katalog())
        self.assertEqual(felder['meta']['origin_z'], 99.)
        np.testing.assert_array_equal(felder['felder']['zt'], neu.gelaende[::-1])
        self.assertIn(sha256(paket / 'paket.json'), (paket / 'PRUEFSUMMEN.sha256').read_text())

    def test_watchdog_laesst_aktiven_abruf_weiterlaufen_und_beendet_stillstand(self):
        for fortschritt in (True, False):
            with self.subTest(fortschritt=fortschritt), tempfile.TemporaryFile() as log:
                prozess = MagicMock()
                prozess.__enter__.return_value = prozess
                sekunden = 0
                datei = self.r / 'empfangen.json'
                meldungen = []

                def warten(timeout):
                    nonlocal sekunden
                    sekunden += timeout
                    if fortschritt and sekunden in (2, 4, 6):
                        opendata._json(datei, {'quelle': 'download.example', 'bytes': 1024 * sekunden})
                        log.write(b'empfangene Daten\n')
                        log.flush()
                    if sekunden == 7:
                        prozess.poll.return_value = 0
                        return 0
                    raise subprocess.TimeoutExpired(['adapter'], timeout)

                prozess.wait.side_effect = warten
                prozess.poll.return_value = None
                with patch.object(opendata.subprocess, 'Popen', return_value=prozess), \
                     patch.object(opendata, 'monotonic', side_effect=lambda: sekunden):
                    args = dict(env={'KC_OPENDATA_FORTSCHRITT': str(datei)}, stdout=log, stderr=subprocess.STDOUT,
                                timeout=3, check=True, melden=meldungen.append)
                    if fortschritt:
                        opendata.abruf_ueberwachen(['adapter'], **args)
                        self.assertEqual(sekunden, 7)
                        prozess.kill.assert_not_called()
                        self.assertEqual([m['bytes'] for m in meldungen], [2048, 4096, 6144])
                    else:
                        with self.assertRaises(subprocess.TimeoutExpired):
                            opendata.abruf_ueberwachen(['adapter'], **args)
                        self.assertEqual(sekunden, 3)
                        prozess.kill.assert_called_once()

    def test_nachkartierung_markiert_nur_betroffene_zellen_und_erhaelt_ist(self):
        import numpy as np
        from klimacheck_core.palm_treiber import pids_felder

        sid = 'hof'
        self.sp.neues_szenario(sid, 'rasen', 'ist')
        self.sp.massnahme(sid, 'rasen', {'typ':'belag', 'material':'rasen',
            'multipolygon':[[[[1000,2000],[1002,2000],[1002,2001],[1000,2001],[1000,2000]]]],
            'quellobjekt': {'quelle':'OpenStreetMap', 'ebene':'osm_flaechen','kennung':'way/1'}})
        zustand = self.sp.zustand(sid, 'rasen')
        self.assertEqual(zustand['herkunft'][-1][:3], [1,1,3])
        self.assertEqual(zustand['kartenherkunft'][-1][:3], [4,4,3])
        self.assertEqual(zustand['massnahmen'][0]['quellobjekt']['kennung'], 'way/1')
        self.assertIsNone(self.sp.zustand(sid,'ist')['kartenherkunft'])
        basis, _ = self.sp.standort(sid)
        self.assertTrue(np.all(basis.herkunft == 3))
        self.assertTrue(pids_felder(basis, self.sp.katalog))
        self.sp.rueckgaengig(sid, 'rasen')
        self.assertIsNone(self.sp.zustand(sid,'rasen')['kartenherkunft'])

    def test_bodenprofil_ohne_belag_kann_zugewiesen_und_zurueckgenommen_werden(self):
        sid = 'hof'
        self.sp.neues_szenario(sid, 'unterboden', 'ist')
        self.sp.massnahme(sid, 'unterboden', {'typ':'belag', 'boden_typ':6, 'rechteck':[1000,2000,1001,2001]})
        zustand = self.sp.zustand(sid, 'unterboden')
        basis = self.sp.zustand(sid, 'ist')
        self.assertEqual(zustand['boden_typ'][-1][:2], [6, 0])
        self.assertEqual(zustand['boden_code'], basis['boden_code'])
        self.assertEqual(zustand['herkunft'], basis['herkunft'])
        self.assertIsNone(zustand['kartenherkunft'])
        self.assertIsNone(basis['boden_typ'])
        self.sp.rueckgaengig(sid, 'unterboden')
        self.assertIsNone(self.sp.zustand(sid, 'unterboden')['boden_typ'])

    def test_quellbelag_aufheben_erhaelt_unterboden_und_spaetere_ueberlappende_zuweisung(self):
        sid, name = 'hof', 'nachkartiert'
        self.sp.neues_szenario(sid, name, 'ist')
        flaeche = {'quelle': 'ALKIS', 'ebene': 'alkis_nutzung', 'kennung': 'a'}
        self.sp.massnahme(sid, name, {'typ': 'belag', 'material': 'sand', 'boden_typ': 6,
                                      'rechteck': [1000, 2000, 1002, 2001], 'quellobjekt': flaeche})
        self.sp.massnahme(sid, name, {'typ': 'belag', 'material': 'sand',
                                      'rechteck': [1000, 2000, 1001, 2001], 'quellobjekt': flaeche})
        spaeter = {'typ': 'belag', 'material': 'rasen', 'rechteck': [1001, 2000, 1003, 2001],
                   'quellobjekt': {**flaeche, 'kennung': 'b'}}
        self.sp.massnahme(sid, name, spaeter)
        basis = self.sp.zustand(sid, 'ist')
        vorher = self.sp.zustand(sid, name)
        von = flaeche['ebene'], flaeche['kennung']
        self.sp.quellzuweisung_aufheben(sid, name, *von, 'belag')
        danach = self.sp.zustand(sid, name)
        self.assertEqual(danach['boden_code'][-1][:3], [basis['boden_code'][-1][0], *vorher['boden_code'][-1][1:3]])
        self.assertEqual(danach['kartenherkunft'][-1][:3], [3, 4, 4])
        self.assertEqual(danach['boden_typ'][-1][:3], [6, 6, 0])
        self.sp.quellzuweisung_aufheben(sid, name, *von, 'bodenprofil')
        self.assertEqual(self.sp.zustand(sid, name)['massnahmen'], [spaeter])

    def test_quellbaum_aufheben_erhaelt_anderen_baum_auch_bei_spaeterer_entfernung(self):
        from klimacheck_core.meldungen import Meldung

        sid, name = 'hof', 'baeume'
        self.sp.neues_szenario(sid, name, 'ist')
        vorlage = {'typ': 'baum', 'x': 1002.5, 'y': 2002.5, 'hoehe': 8.0,
                   'kronenansatz': 3.0, 'kronenradius': 2.0, 'dichte': 'mittel'}
        quelle = {'quelle': 'Kataster', 'ebene': 'stadtbaeume', 'kennung': 'a'}
        self.sp.massnahme(sid, name, {**vorlage, 'quellobjekt': quelle})
        self.sp.massnahme(sid, name, {**vorlage, 'hoehe': 9.0, 'quellobjekt': quelle})
        self.sp.massnahme(sid, name, {**vorlage, 'x': 1003.5, 'quellobjekt': {**quelle, 'kennung': 'b'}})
        self.sp.massnahme(sid, name, {'typ': 'baum_entfernen', 'x': 1002.5, 'y': 2002.5})
        with self.assertRaises(Meldung) as fehler:
            self.sp.quellzuweisung_aufheben(sid, name, 'stadtbaeume', 'a', 'baum')
        self.assertEqual(fehler.exception.code, 'msg.scenario.assignment_removal_depends_on_tree')
        self.assertEqual(len(self.sp.szenario(sid, name)['massnahmen']), 4)
        self.sp.rueckgaengig(sid, name)
        self.sp.quellzuweisung_aufheben(sid, name, 'stadtbaeume', 'a', 'baum')
        self.assertEqual([b['x'] for b in self.sp.zustand(sid, name)['baeume']], [1003.5])

    def test_geopackage_projiziert_und_schneidet_ab_und_behaelt_das_original(self):
        import fiona
        import numpy as np
        from pyproj import Transformer
        from shapely.geometry import Point, box, mapping, shape
        from shapely import transform

        kern, _ = self.sp.standort('hof')
        xmin, ymin, xmax, ymax = opendata.kartenrahmen(kern).bounds
        rahmen = box(xmin, ymin, xmax, ymax)
        nach_wgs84 = Transformer.from_crs(kern.epsg, 4326, always_xy=True).transform
        datei = self.r / 'vorlage.gpkg'
        innen = box(xmin, ymin + 1, xmin + 2, ymin + 3)
        roh = box(xmin - 5, ymin + 1, xmin + 2, ymin + 3)
        with fiona.open(datei, 'w', driver='GPKG', layer='Flächen', crs='EPSG:4326', schema={
                'geometry': 'Polygon', 'properties': {'boden_code': 'int', 'boden_typ': 'int'}}) as dst:
            dst.write({'geometry': mapping(transform(roh, lambda xy: np.column_stack(nach_wgs84(xy[:, 0], xy[:, 1])))),
                       'properties': {'boden_code': 1, 'boden_typ': 2}})
        with fiona.open(datei, 'w', driver='GPKG', layer='Bäume', crs=f'EPSG:{kern.epsg}', schema={
                'geometry': 'Point', 'properties': {'name': 'str', 'hoehe_m': 'float'}}) as dst:
            for punkt in (Point(xmin + 1, ymin + 1), Point(xmax + 10, ymax + 10)):
                dst.write({'geometry': mapping(punkt), 'properties': {'name': 'Linde', 'hoehe_m': 10.1}})
        original = datei.read_bytes()
        projekt = self.sp._projekt('hof')
        result = vektorvorlagen.ablegen(projekt, datei, 'katalog.gpkg', kern, self.sp.katalog, 'Gemeinde', '2026', 'CC0')
        ebenen = vektorvorlagen.vorlagen(projekt)
        self.assertEqual(len(result['ebenen']), 2)
        self.assertEqual(result['befunde'], [])
        flaeche = next(e['objekte'][0] for e in ebenen.values() if e['typ'] == 'flaeche')
        geom = shape({'type': 'MultiPolygon', 'coordinates': flaeche['koordinaten']})
        self.assertAlmostEqual(geom.symmetric_difference(innen).area, 0, places=5)
        self.assertTrue(rahmen.covers(geom))
        self.assertEqual((flaeche['material'], flaeche['boden_typ']), ('pflaster_standard', 2))
        baeume = next(e['objekte'] for e in ebenen.values() if e['typ'] == 'punkt')
        self.assertEqual([(b['bezeichnung'], b['hoehe_m']) for b in baeume], [('Linde', 10.1)])
        kopie = next(vektorvorlagen.ordner(projekt).glob('*/original.gpkg'))
        self.assertEqual(kopie.read_bytes(), original)
        self.assertEqual(json.loads((kopie.parent / 'herkunft.json').read_text())['sha256'], hashlib.sha256(original).hexdigest())

    def test_geopackage_meldet_fehlendes_kbs_und_ausserhalb_liegende_ebene(self):
        import fiona
        from shapely.geometry import Point, mapping

        kern, _ = self.sp.standort('hof')
        datei = self.r / 'quelle.gpkg'
        for name, crs in (('unbekannt', None), ('ausserhalb', f'EPSG:{kern.epsg}')):
            with fiona.open(datei, 'w', driver='GPKG', layer=name, crs=crs,
                            schema={'geometry': 'Point', 'properties': {}}) as dst:
                dst.write({'geometry': mapping(Point(kern.x0 + 100, kern.y0 + 100)), 'properties': {}})
        projekt = self.sp._projekt('hof')
        r = vektorvorlagen.ablegen(projekt, datei, 'quelle.gpkg', kern, self.sp.katalog)
        self.assertEqual(r, {'ebenen': [], 'befunde': [
            {'ebene': 'unbekannt', 'grund': 'no_crs'}, {'ebene': 'ausserhalb', 'grund': 'no_features'}]})
        self.assertEqual(vektorvorlagen.vorlagen(projekt), {})

    def test_geopackage_materialreferenz_und_bodentyp_werden_getrennt_aufgeloest(self):
        import fiona
        from shapely.geometry import box, mapping
        kern, _ = self.sp.standort('hof')
        datei = self.r / 'codes.gpkg'
        faelle = [
            ('katalog', '1', '', '2'),
            ('katalog_ref', '1', 'katalog:boden:1', '0'),
            ('paket_ref', '1', 'paket:boden:1', '6'),
            ('fremd', '999', '', '2'),
            ('boden_ungueltig', '1', '', '7'),
        ]
        with fiona.open(datei, 'w', driver='GPKG', layer='Codes', crs='EPSG:25832', schema={
                'geometry': 'Polygon', 'properties': {
                    'name': 'str', 'BODEN_CODE': 'str', 'BODEN_REF': 'str', 'BODEN_TYP': 'str'}}) as dst:
            for i, (name, code, ref, boden) in enumerate(faelle):
                dst.write({'geometry': mapping(box(1000+i, 2000, 1001+i, 2001)),
                           'properties': dict(name=name, BODEN_CODE=code, BODEN_REF=ref, BODEN_TYP=boden)})
        projekt = self.sp._projekt('hof')
        result = vektorvorlagen.ablegen(projekt, datei, 'codes.gpkg', kern, self.sp.katalog)
        self.assertEqual(len(result['ebenen']), 1)
        objekte = {o['bezeichnung']: o for e in vektorvorlagen.vorlagen(projekt).values() for o in e['objekte']}
        for name in ('katalog', 'katalog_ref', 'boden_ungueltig'):
            self.assertEqual(objekte[name]['material'], 'pflaster_standard')
        for name in ('paket_ref', 'fremd'):
            self.assertNotIn('material', objekte[name])
            self.assertTrue(objekte[name]['code_unbekannt'])
        self.assertEqual([objekte[n]['boden_typ'] for n in ('katalog', 'katalog_ref', 'paket_ref', 'fremd')],
                         [2, 0, 6, 2])
        self.assertNotIn('boden_typ', objekte['boden_ungueltig'])
        self.assertTrue(objekte['boden_ungueltig']['code_unbekannt'])
        self.assertNotIn('code_unbekannt', objekte['katalog'])
        self.assertNotIn('code_unbekannt', objekte['katalog_ref'])

    def test_geopackage_gleiche_dateibytes_erhalten_ersten_herkunftseintrag(self):
        import fiona
        from shapely.geometry import Point, mapping
        kern, _ = self.sp.standort('hof')
        datei = self.r / 'ursprung.gpkg'
        with fiona.open(datei, 'w', driver='GPKG', layer='Bäume', crs='EPSG:25832', schema={
                'geometry': 'Point', 'properties': {'botanischer_name': 'str', 'kronendurchmesser_m': 'float'}}) as dst:
            dst.write({'geometry': mapping(Point(1002, 2002)),
                       'properties': {'botanischer_name': 'Tilia', 'kronendurchmesser_m': 6.0}})
        original = datei.read_bytes()
        projekt = self.sp._projekt('hof')
        vorher = vektorvorlagen.ablegen(projekt, datei, datei.name, kern, self.sp.katalog,
                                       'Erste Aufnahme', '2026', 'Testlizenz')
        gespeichert, = vektorvorlagen.ordner(projekt).glob('*/herkunft.json')
        beleg = gespeichert.read_bytes()
        datei.write_bytes(original)
        nachher = vektorvorlagen.ablegen(projekt, datei, 'anderer-name.gpkg', kern, self.sp.katalog,
                                        'Andere Beschreibung', '2027', 'Andere Testlizenz')
        self.assertEqual(nachher, vorher)
        self.assertEqual(gespeichert.read_bytes(), beleg)
        self.assertEqual(gespeichert.with_name('original.gpkg').read_bytes(), original)
        obj, = next(iter(vektorvorlagen.vorlagen(projekt).values()))['objekte']
        self.assertEqual((obj['art'], obj['krone_m']), ('Tilia', 6.0))

    def test_modellpaket_verwirft_bestaetigung_nach_katalogaenderung(self):
        import copy
        sid, name = 'hof', 'nachkartiert'
        _, kopf = self.sp.standort(sid)
        kopf['opendata_import'] = {'abrufe': []}
        self.sp.neues_szenario(sid, name, 'ist')
        self.sp.kartierung_bestaetigen(sid, name)
        self.assertIsNotNone(self.sp.zustand(sid, name)['kartierung_bestaetigt'])
        self.sp.katalog = copy.deepcopy(self.sp.katalog)
        self.sp.katalog['materialien']['1']['name'] += ' (Teständerung)'
        self.assertIsNone(self.sp.zustand(sid, name)['kartierung_bestaetigt'])
        pfad = lieferung.modellpaket_zip(self.sp, sid, name)
        self.addCleanup(pfad.unlink)
        with zipfile.ZipFile(pfad) as archiv:
            self.assertNotIn('kartierung_bestaetigt', json.loads(archiv.read('szenario.json')))
        self.assertEqual(self.sp.szenario(sid, 'ist')['massnahmen'], [])

    def test_modellpaket_bindet_mit_sha_alle_modell_und_quelldateien(self):
        projekt = self.sp._projekt('hof')
        projekt.mkdir(parents=True, exist_ok=True)
        self.sp.neues_szenario('hof', 'nachkartiert', 'ist')
        quelle = projekt / 'eingaben' / 'quelle.txt'
        quelle.parent.mkdir(exist_ok=True)
        quelle.write_text('Ursprungsdaten für die Prüfung', encoding='utf-8')
        self.sp.massnahme('hof', 'nachkartiert', {'typ': 'belag', 'material': 'rasen', 'rechteck': [1000, 2000, 1002, 2002]})
        pfad = lieferung.modellpaket_zip(self.sp, 'hof', 'nachkartiert')
        self.addCleanup(pfad.unlink)
        with zipfile.ZipFile(pfad) as z:
            manifest = dict((rel, h) for h, rel in (s.split('  ', 1) for s in z.read('PRUEFSUMMEN.sha256').decode().splitlines()))
            self.assertEqual(set(manifest), set(z.namelist()) - {'PRUEFSUMMEN.sha256'})
            for rel, h in manifest.items():
                self.assertEqual(hashlib.sha256(z.read(rel)).hexdigest(), h)
            self.assertEqual(z.read('eingaben/quelle.txt'), quelle.read_bytes())
            self.assertIn('paket/paket.json', manifest)
            self.assertIn('modell.nc', manifest)
            self.assertEqual(json.loads(z.read('szenario.json'))['massnahmen'][0]['material'], 'rasen')
        opendata_original = quelle.parent / 'vektorvorlagen' / ('gpkg_' + hashlib.sha256(b'original').hexdigest()) / 'original.gpkg'
        opendata_original.parent.mkdir(parents=True)
        opendata_original.write_bytes(b'changed')
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as fehler:
            lieferung.modellpaket_zip(self.sp, 'hof', 'nachkartiert')
        self.assertEqual(fehler.exception.code, 'msg.vector.checksum_changed')

    def test_geopackage_zuweisung_bestaetigung_und_zip_verwenden_denselben_ist_stand(self):
        import fiona
        from klimacheck_core.meldungen import Meldung

        sid, name = 'hof', 'nachkartiert'
        basis, kopf = self.sp.standort(sid)
        kopf['opendata_import'] = {'abrufe': []}
        with self.assertRaises(Meldung):
            self.sp.kartierung_bestaetigen(sid, 'ist')
        projekt = self.sp._projekt(sid)
        projekt.mkdir(parents=True, exist_ok=True)
        self.sp.neues_szenario(sid, name, 'ist')
        datei = self.r / 'flaechen.gpkg'
        ring = [(999, 1999), (1002, 1999), (1002, 2002), (999, 2002), (999, 1999)]
        with fiona.open(datei, 'w', driver='GPKG', layer='flaechen', crs='EPSG:25832',
                        schema={'geometry': 'Polygon', 'properties': {'boden_code': 'int'}}) as layer:
            layer.write({'geometry': {'type': 'Polygon', 'coordinates': [ring]}, 'properties': {'boden_code': 7}})
        ursprung = datei.read_bytes()
        pruefsumme = sha256(datei)
        upload = vektorvorlagen.ablegen(projekt, datei, datei.name, basis, self.sp.katalog)
        ebene = upload['ebenen'][0]
        obj, = vektorvorlagen.vorlagen(projekt)[ebene]['objekte']
        self.sp.massnahme(sid, name, {'typ': 'belag', 'material': 'sand', 'unterboden_beibehalten': True,
            'multipolygon': obj['koordinaten'], 'quellobjekt': {'quelle': 'Testaufnahme', 'ebene': ebene,
                                                             'kennung': obj['kennung']}})
        self.assertIsNone(self.sp.zustand(sid, name)['kartierung_bestaetigt'])
        self.sp.kartierung_bestaetigen(sid, name)
        bestaetigt = self.sp.zustand(sid, name)['kartierung_bestaetigt']
        self.assertEqual(len(bestaetigt['sha256']), 64)
        self.assertIn(name, self.sp.zustand(sid, 'ist')['bestaetigte_kartierungen'])
        self.assertEqual(self.sp.szenario(sid, 'ist')['massnahmen'], [])
        kopie = self.sp.neues_szenario(sid, 'aus_ist', name)
        self.assertNotIn('kartierung_bestaetigt', kopie)
        self.assertEqual(kopie['massnahmen'], self.sp.szenario(sid, name)['massnahmen'])
        pfad = lieferung.modellpaket_zip(self.sp, sid, name)
        self.addCleanup(pfad.unlink)
        with zipfile.ZipFile(pfad) as archiv:
            quelle, = (n for n in archiv.namelist() if n.endswith('/original.gpkg'))
            self.assertEqual(archiv.read(quelle), ursprung)
            self.assertEqual(json.loads(archiv.read('szenario.json'))['kartierung_bestaetigt'], bestaetigt)
            self.assertIn(f'{pruefsumme}  {quelle}', archiv.read('PRUEFSUMMEN.sha256').decode())
        from klimacheck_web import server
        ziel = server.Quellzuweisung(standort=sid, szenario=name, ebene=ebene, kennung=obj['kennung'], art='belag')
        with patch.object(server, 'sp', self.sp):
            zustand = server.quellzuweisung_aufheben(ziel)
        self.assertIsNone(zustand['kartierung_bestaetigt'])
        self.assertEqual(zustand['massnahmen'], [])
        self.assertIn(ebene, vektorvorlagen.vorlagen(projekt))

    def test_quellgeometrien_und_kontext_zu_vorhandenem_paket(self):
        import fiona
        import numpy as np
        from shapely.geometry import Point, MultiPolygon, box, mapping
        from klimacheck_core.standort import Standort, schreibe_paket
        from klimacheck_web.speicher import lade_standort_datei

        projekt = self.r / "datenprojekt"
        eingaben = projekt / "eingaben"
        eingaben.mkdir(parents=True)
        gpkg = eingaben / "kartierung.gpkg"
        (eingaben / "standort.json").write_text(json.dumps({"gpkg": gpkg.name}))
        with fiona.open(gpkg, "w", driver="GPKG", layer="osm_baeume", crs="EPSG:25832",
                        schema={"geometry": "Point", "properties": {"osm_id": "str", "hoehe_m": "float"}}) as layer:
            for i, punkt in enumerate((Point(1007.13, 2007.26), Point(1002, 2002))):
                layer.write({"geometry": mapping(punkt), "properties": {"osm_id": str(i), "hoehe_m": 9.0}})
        with fiona.open(gpkg, "w", driver="GPKG", layer="alkis_nutzung", crs="EPSG:25832",
                        schema={"geometry": "MultiPolygon", "properties": {"objekt_id": "str"}}) as layer:
            geom = MultiPolygon([box(1001, 2008, 1008, 2012)])
            layer.write({"geometry": mapping(geom), "properties": {"objekt_id": "AL1"}})
        with fiona.open(gpkg, "w", driver="GPKG", layer="stadtbaeume", crs="EPSG:25832",
                        schema={"geometry": "Point", "properties": {"objekt_id": "str", "quelle": "str"}}) as layer:
            layer.write({"geometry": mapping(Point(1008, 2008)), "properties": {
                "objekt_id": "baum.1", "quelle": "Baumkataster - Stadt Köln"}})

        form = (20, 20)
        s = Standort("Test", 50, 7, 25832, 1000, 2000, 1, np.zeros(form), np.ones(form, int), np.ones(form, int))
        paket = projekt / "paket"
        schreibe_paket(s, paket, kopf_extra={"dynamik_ausdehnung": [5, 15, 5, 15]})
        kern, kopf = lade_standort_datei(paket)
        q = opendata.quellobjekte(opendata.kartierung(projekt), kern)
        obj = q["osm_baeume"]["objekte"]
        self.assertEqual([(o["koordinaten"], o["hoehe_m"]) for o in obj], [([1007.13, 2007.26], 9)])
        baum = q['stadtbaeume']['objekte'][0]
        self.assertEqual((baum['kennung'], baum['koordinaten'], baum['quelle']),
                         ('baum.1', [1008, 2008], 'Baumkataster - Stadt Köln'))
        ring = q["alkis_nutzung"]["objekte"][0]["koordinaten"][0][0]
        self.assertEqual(min(x for x, _ in ring), 1005)
        kontext = opendata.kartenkontext(paket, kopf)
        self.assertEqual(kontext["kern"], [5, 15, 5, 15])
        self.assertEqual((len(kontext["zellen"]), len(kontext["zellen"][0])), form)

    def test_status_und_ein_import_zur_zeit(self):
        importe = opendata.Importe()
        gestartet, ende, beendet = threading.Event(), threading.Event(), threading.Event()
        eigentuemer = {'id': 'eigner', 'admin': False}
        fremd = {'id': 'fremd', 'admin': False}

        def bauen(sp, q, mitte, kern, registrieren, phase, **_):
            phase('downloading')
            gestartet.set()
            ende.wait(3)
            return {'abrufe': []}

        class TestThread(threading.Thread):
            def run(self):
                try:
                    super().run()
                finally:
                    beendet.set()

        with patch.object(opendata, 'bauen', bauen), patch.object(opendata.threading, 'Thread', TestThread):
            kennung = importe.starten(self.sp, self.q, eigentuemer, None)
            try:
                self.assertTrue(gestartet.wait(3))
                self.assertIsNone(importe.status(kennung, fremd))
                self.assertEqual(importe.status(kennung, eigentuemer)['status'], 'downloading')
                with self.assertRaisesRegex(ValueError, 'läuft bereits'):
                    importe.starten(self.sp, self.q, fremd, None)
            finally:
                ende.set()
                self.assertTrue(beendet.wait(3))
        self.assertEqual(importe.status(kennung, eigentuemer), {
            'status': 'finished', 'projekt': self.q.name, 'abrufe': [],
        })
