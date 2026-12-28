"""Open-Data-Import mit Baum auf angenommenem Belag (creu 29.12.2026, A3): Der echte Paketexport öffnet die Stammzelle,
die Erfassungsprüfung vor dem Anlegen läuft ohne Attrappe, das Projekt entsteht und nennt die Zahl."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "site" / "gemeinsam" / "tests"))
import test_standortpaket as tsp  # noqa: E402
from klimacheck_web import opendata  # noqa: E402
from web.tests.test_profile import speicher  # noqa: E402


class OpenDataStammzelle(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.r = Path(temp.name)
        self.sp = speicher(self.r)
        self.q = SimpleNamespace(name='hof_mit_baum', titel='Hof mit Baum', land='HE', breite=50.81, laenge=8.77,
                                 breite_m=100, laenge_m=80)
        self.mitte, self.kern = opendata.validieren(self.q)
        self.h = tsp.TestStandortpaket("test_vollstaendig_verwendbar")
        self.h.setUp()
        self.addCleanup(self.h.tearDown)
        self.bericht = self.h.export()                     # echtes Paket, Baum auf basis_default (herkunft 3)

    def _adapter(self, args, *, env, **kw):
        ort = Path(env['KC_SITE_ROOT'])
        if Path(args[1]).name == 'land_he.py':
            (ort / 'data').mkdir()
            (ort / 'data/autoimport_status.json').write_text(json.dumps({
                'checked_at_utc': '2026-12-29T12:00:00+00:00',
                'datasources': {'lod2_hessen': {'status': 'OK'}, 'dgm1': {'status': 'OK', 'pflicht': True}}}))
            return
        import numpy as np
        import rasterio
        paket = ort.parent / 'paket'
        shutil.copytree(self.h.root / 'paket', paket)
        kopf = json.loads((paket / 'paket.json').read_text(encoding='utf-8'))
        kopf['gelaende_ursprung_m_nhn'] = 100.0                  # ebenes Gelände mit NHN-Bezug wie der DGM1-Bau
        (paket / 'paket.json').write_text(json.dumps(kopf, ensure_ascii=False), encoding='utf-8')
        with rasterio.open(paket / 'herkunft.tif') as r:
            prof = dict(r.profile, dtype='float32')
        with rasterio.open(paket / 'gelaende_m.tif', 'w', **prof) as r:
            r.write(np.zeros((prof['height'], prof['width']), dtype='float32'), 1)

    def test_projekt_entsteht_und_nennt_geoeffnete_stammzelle(self):
        self.assertEqual(len(self.bericht["stammzellen_geoeffnet"]), 1)
        ergebnis = opendata.bauen(self.sp, self.q, self.mitte, self.kern, None, lambda *a, **k: None,
                                  ausfuehren=self._adapter)
        self.assertTrue((self.sp._projekt(self.q.name) / 'paket' / 'paket.json').is_file())
        self.assertEqual(ergebnis['stammzellen_geoeffnet'], 1)
        de = json.loads((REPO / 'web/klimacheck_web/i18n/de.json').read_text(encoding='utf-8'))
        en = json.loads((REPO / 'web/klimacheck_web/i18n/en.json').read_text(encoding='utf-8'))
        self.assertIn('{count}', de['ui.opendata.stem_cells_opened'])
        self.assertIn('{count}', en['ui.opendata.stem_cells_opened'])


if __name__ == "__main__":
    unittest.main()
