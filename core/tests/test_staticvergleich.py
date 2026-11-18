"""Archivvergleich mit ausschließlich selbst erzeugten, temporären NetCDFs."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.referenzvergleich import static_vergleichen  # noqa: E402


class Staticvergleich(unittest.TestCase):
    def test_streaming_felder_und_meta(self):
        with tempfile.TemporaryDirectory(prefix="kc-v2-staticvergleich-") as temp:
            paths = [Path(temp) / "a.nc", Path(temp) / "b.nc"]
            for path in paths:
                with Dataset(path, "w") as nc:
                    nc.createDimension("x", 3)
                    nc.createVariable("zt", "f4", ("x",), fill_value=-9999.)[:] = [0., 1., -9999.]
                    nc.origin_x = 1000.
            first = static_vergleichen(*paths)
            self.assertEqual((first["gleich"], first["abweichend"], first["metadatenabweichungen"]), (1, 0, 0))
            with Dataset(paths[1], "a") as nc:
                nc.variables["zt"][1] = 2.
                nc.origin_x = 1001.
            changed = static_vergleichen(*paths)
            self.assertEqual(changed["abweichend"], 1)
            self.assertEqual(changed["felder"][0]["max_abs_diff"], 1.)
            self.assertEqual(changed["metadatenabweichungen"], 1)
            self.assertNotEqual(changed["a"]["sha256"], changed["b"]["sha256"])


if __name__ == "__main__":
    unittest.main()
