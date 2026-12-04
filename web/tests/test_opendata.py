"""Importphasen, Projektregistrierung und portable Paketmetadaten."""
import json
from pathlib import Path
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from klimacheck_core.ablage import sha256
from klimacheck_web import opendata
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
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({
                'checked_at_utc': '2026-12-04T12:00:00+00:00', 'datasources': {
                    'lod2_hessen': {'status': 'OK'}, 'alkis': {'status': 'FAILED'}, 'osm': {'status': 'OK'},
                },
            }))
        else:
            rezept = Path(args[2])
            self.assertEqual(json.loads(rezept.read_text())['export']['kern'], self.kern)
            self.assertFalse(self.sp._projekt(self.q.name).exists())
            paket = ort.parent / 'paket'
            paket.mkdir()
            (paket / 'paket.json').write_text(json.dumps({'export': {'geopackage': str(ort)}}))
            (paket / 'export_bericht.json').write_text(json.dumps({'paket': str(paket)}))

    def test_import_veroeffentlicht_fertiges_paket_mit_herkunft(self):
        phasen = []
        aufrufe = []
        ziel = self.sp._projekt(self.q.name)

        def registrieren(ablegen):
            self.assertFalse(ziel.exists())
            aufrufe.append('registriert')
            ablegen()

        warnungen = opendata.bauen(self.sp, self.q, self.mitte, self.kern, registrieren, phasen.append,
                                    ausfuehren=self._adapter)
        self.assertEqual(phasen, ['downloading', 'building'])
        self.assertEqual(aufrufe, ['registriert'])
        self.assertEqual(warnungen, ['alkis'])
        kopf = json.loads((ziel / 'paket/paket.json').read_text())
        self.assertEqual(kopf['export']['geopackage'], '../eingaben/data/kartierung.gpkg')
        self.assertIn('OpenStreetMap', (ziel / 'HERKUNFT.md').read_text())
        self.assertIn(sha256(ziel / 'paket/paket.json'), (ziel / 'paket/PRUEFSUMMEN.sha256').read_text())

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

        form = (20, 20)
        s = Standort("Test", 50, 7, 25832, 1000, 2000, 1, np.zeros(form), np.ones(form, int), np.ones(form, int))
        paket = projekt / "paket"
        schreibe_paket(s, paket, kopf_extra={"dynamik_ausdehnung": [5, 15, 5, 15]})
        kern, kopf = lade_standort_datei(paket)
        q = opendata.quellobjekte(opendata.kartierung(projekt), kern)
        obj = q["osm_baeume"]["objekte"]
        self.assertEqual([(o["koordinaten"], o["hoehe_m"]) for o in obj], [([1007.13, 2007.26], 9)])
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

        def bauen(sp, q, mitte, kern, registrieren, phase):
            phase('downloading')
            gestartet.set()
            ende.wait(3)
            return []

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
            'status': 'finished', 'projekt': self.q.name, 'warnungen': [],
        })
