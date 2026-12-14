"""strahlung_einfuegen.py: Prüfungen vor dem Schreiben (ohne netCDF4) und Schreiben (mit netCDF4).

Fremde Bezüge: Variablen, lod, Einheit und Füllwert wie PALM-meteo palmmeteo_stdplugins/write.py
(radiation) und config_init.yaml (fill_value -9999.0); Abdeckung wie PALM radiation_init (RAD0039)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import strahlung_einfuegen as se  # noqa: E402

S = {"origin_utc": "2026-06-27 06:00:00", "quelle": "x", "bezug": "horizontal",
     "time_rad": [0.0, 3600.0, 7200.0], "rad_sw_in": [300.0, 400.0, 500.0],
     "rad_sw_in_dif": [100.0, 90.0, 80.0], "rad_lw_in": [380.0, 385.0, 390.0]}


class TestPruefen(unittest.TestCase):
    def test_gueltig(self):
        self.assertEqual(se.pruefen(S, [0.0, 3600.0, 7200.0]), [])

    def test_abdeckung(self):
        self.assertTrue(any("RAD0039" in b for b in se.pruefen(S, [0.0, 10800.0])))

    def test_diffus_groesser_global(self):
        s = dict(S, rad_sw_in_dif=[100.0, 500.0, 80.0])
        self.assertTrue(any("größer" in b for b in se.pruefen(s, [])))

    def test_zeiten_und_laengen(self):
        self.assertTrue(se.pruefen(dict(S, time_rad=[60.0, 3600.0, 7200.0]), []))
        self.assertTrue(se.pruefen(dict(S, rad_lw_in=[380.0]), []))


class TestSchreiben(unittest.TestCase):
    def setUp(self):
        try:
            from netCDF4 import Dataset
        except ImportError:
            self.skipTest("braucht netCDF4 (PALM-meteo-venv)")
        self.Dataset = Dataset
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.d = Path(temp.name)
        self.nc = self.d / "f_dynamic"
        with Dataset(self.nc, "w") as nc:
            nc.createDimension("time", 3)
            time = nc.createVariable("time", "f4", ("time",))
            time.units = 'seconds since 2026-06-27 08:00:00 +02:00'
            time[:] = [0.0, 3600.0, 7200.0]
        self.js = self.d / "f_strahlung.json"
        self.js.write_text(json.dumps(S))

    def test_schreiben_wie_palm_meteo(self):
        se.einfuegen(self.nc, self.js)
        with self.Dataset(self.nc) as nc:
            self.assertEqual(len(nc.dimensions["time_rad"]), 3)
            for v in se.VARIABLEN:
                self.assertEqual((nc[v].lod, nc[v].units, nc[v].dtype.str[-2:]), (1, "W/m2", "f4"))
                self.assertEqual(nc[v]._FillValue, -9999.0)
            self.assertEqual(nc["rad_sw_in"][:].tolist(), [300.0, 400.0, 500.0])
        with self.assertRaises(SystemExit):
            se.einfuegen(self.nc, self.js)                       # zweimal: Abbruch

    def test_abweichender_zeitursprung_laesst_treiber_unveraendert(self):
        self.js.write_text(json.dumps(dict(S, origin_utc='2026-06-27 05:00:00')))
        vorher = self.nc.read_bytes()
        with self.assertRaisesRegex(SystemExit, 'UTC-Ursprung.*weicht'):
            se.einfuegen(self.nc, self.js)
        self.assertEqual(self.nc.read_bytes(), vorher)


if __name__ == "__main__":
    unittest.main()
