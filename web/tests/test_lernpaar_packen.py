"""Portable Laufmetadaten und verlustfreie Auswahl mit eigenen NetCDF-Dateien."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from netCDF4 import Dataset

SKRIPT = Path(__file__).resolve().parents[2] / "docs/methodenbericht/scripts/lernpaar_packen.py"
spec = importlib.util.spec_from_file_location("lernpaar_packen", SKRIPT)
packen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packen)


class Lernpaar(unittest.TestCase):
    def test_metadatenpfade_und_originalzuordnung(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name, scenario in (("baseline", None), ("intervention", "/alte/maschine/variante.json")):
                original = {"quelle": "/alte/maschine/paket", "szenario": scenario,
                            "dx_m": 1., "gitter": [4, 5, 6], "antrieb": {"wind_10m": 2.}}
                src, dst = root / (name + ".json"), root / (name + "-portabel.json")
                src.write_text(json.dumps(original))
                vorher = src.read_bytes()
                record = packen.copy_metadata(src, dst)
                actual = json.loads(dst.read_text())
                expected = dict(original, quelle="Daten/projekte/opendata_steinmuehle/paket")
                if scenario:
                    expected["szenario"] = "Daten/projekte/opendata_steinmuehle/varianten/dc_entsiegelung.json"
                self.assertEqual(actual, expected)
                self.assertEqual(src.read_bytes(), vorher)
                self.assertEqual(record["original_sha256"], hashlib.sha256(vorher).hexdigest())
                self.assertEqual(record["subset_sha256"], hashlib.sha256(dst.read_bytes()).hexdigest())
                self.assertEqual(record["path_base"], "archive_root")
                self.assertEqual(set(record["portable_paths"]), {"quelle", "szenario"} if scenario else {"quelle"})
                self.assertNotIn("/alte/maschine", dst.read_text() + json.dumps(record))

    def test_auswahl_erhaelt_werte_koordinaten_und_attribute(self):
        with tempfile.TemporaryDirectory() as temp:
            src, dst = Path(temp) / "original.nc", Path(temp) / "auswahl.nc"
            values = np.arange(49 * 6, dtype="i2").reshape(49, 2, 3)
            values[41, 0, 0] = -999
            with Dataset(src, "w") as nc:
                for name, size in (("time", 49), ("y", 2), ("x", 3)):
                    nc.createDimension(name, size)
                nc.title = "Independent fixture"
                nc.createVariable("time", "f8", ("time",))[:] = np.arange(49) * 1800.
                nc.createVariable("x", "f8", ("x",))[:] = [1., 2., 3.]
                variable = nc.createVariable("temperature", "i2", ("time", "y", "x"), fill_value=-999)
                variable[:] = values
                variable.scale_factor = .1
                variable.add_offset = 273.15
                nc.createVariable("nicht_ausgewaehlt", "i4", ("time",))[:] = np.arange(49)
            vorher = src.read_bytes()
            packen.subset(src, dst, ("temperature",))
            with Dataset(dst) as nc:
                nc.set_auto_maskandscale(False)
                self.assertEqual(nc.title, "Independent fixture")
                self.assertEqual(len(nc.dimensions["time"]), 6)
                self.assertNotIn("nicht_ausgewaehlt", nc.variables)
                np.testing.assert_array_equal(nc["temperature"][:], values[[29, 33, 37, 41, 45, 47]])
                np.testing.assert_array_equal(nc["time"][:], np.array([29, 33, 37, 41, 45, 47]) * 1800.)
                np.testing.assert_array_equal(nc["x"][:], [1., 2., 3.])
                self.assertEqual(nc["temperature"].scale_factor, .1)
                self.assertEqual(nc["temperature"].add_offset, 273.15)
                self.assertEqual(nc["temperature"]._FillValue, -999)
            self.assertEqual(src.read_bytes(), vorher)

    def test_unveraenderte_eingabedateien_werden_mitbelegt(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            original = root / "original" / "fall"
            (original / "INPUT").mkdir(parents=True)
            (original / "OUTPUT").mkdir()
            (original / "FERTIG").touch()
            (original / "fall_fall.json").write_text('{"quelle":"/alte/maschine/paket","szenario":null}')
            for name in ("fall_kern.npy", "fall_antrieb.json", "INPUT/fall_static", "INPUT/fall_p3d"):
                (original / name).write_bytes(b"independent source bytes")
            for kind in ("xy", "3d"):
                with Dataset(original / f"OUTPUT/fall_{kind}.000.nc", "w") as nc:
                    nc.createDimension("time", 49)
                    nc.createVariable("time", "f8", ("time",))[:] = np.arange(49)
            records = packen.copy_case(root / "original", root / "ausgabe", "fall")
            for name in ("fall_kern.npy", "fall_antrieb.json", "INPUT/fall_static", "INPUT/fall_p3d"):
                copied = root / "ausgabe/JOBS/fall" / name
                self.assertEqual(copied.read_bytes(), b"independent source bytes")
                self.assertEqual(records[name]["original_sha256"], records[name]["subset_sha256"])
