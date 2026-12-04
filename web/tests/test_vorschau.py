"""vorschau.py gegen eine nachgebaute PLOT2D_XY-Ausgabe (Format nach PALM 25.10.1, check_open.f90 und
data_output_2d.f90): zwei Prozesse, je eine Hälfte in x, Momentan- und Mittelwerte, Füllwert."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import vorschau  # noqa: E402

P3D = """ &runtime_parameters
    section_xy          = 1, 2,
    data_output         = 'theta_xy', 'tsurf*_xy',
                          'theta_xy_av',
 /
"""


def satz(daten: bytes) -> bytes:
    return struct.pack("<i", len(daten)) + daten + struct.pack("<i", len(daten))


def feld(name, s, av, t, nx=4, ny=3):
    j, i = np.mgrid[0:ny, 0:nx]
    return 1000 * av + 100 * (name == "tsurf") + 10 * (s or 0) + i + 0.01 * j + t / 1e5


class Vorschau(unittest.TestCase):
    def schreiben(self, d: Path, zeiten, halb=False):
        nx, ny = 4, 3
        teile = [(0, 1), (2, 3)]
        reihen = []                                   # (av, name, schnitt) wie PALM
        for t in zeiten:
            reihen.append([(0, "theta", 1, t), (0, "theta", 2, t), (0, "tsurf", None, t),
                           (1, "theta", 1, t), (1, "theta", 2, t)])
        for pe, (nxl, nxr) in enumerate(teile):
            b = satz(struct.pack("<4i", 0, nx - 1, 0, ny - 1)) if pe == 0 else b""
            for gruppe in reihen:
                for av, name, s, t in gruppe:
                    if pe == 0:
                        b += satz(struct.pack("<dii", t, 1, av))
                    b += satz(struct.pack("<6i", nxl, nxr, 0, ny - 1, 0, ny - 1))
                    a = feld(name, s, av, t)[:, nxl:nxr + 1].copy()
                    if name == "theta" and s == 1:
                        a[0, 0] = -999999.0                       # Füllwert (Gelände)
                    b += satz(np.asarray(a.T, dtype="<f8").tobytes(order="F"))
            if halb and pe == 1:
                b = b[:-40]                                       # letzter Datensatz noch unvollständig
            (d / f"PLOT2D_XY_{pe:06d}").write_bytes(b)

    def test_reihenfolge_und_zusammensetzen(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            self.schreiben(d, [1800.0, 3600.0])
            r = vorschau.lesen(d, P3D)
            self.assertEqual((r["nx"], r["ny"], r["schnitte"]), (4, 3, [1, 2]))
            self.assertEqual(r["zeiten"], {0: [1800.0, 3600.0], 1: [1800.0, 3600.0]})
            f = r["felder"](0, -1)
            self.assertEqual(set(f), {("theta_xy", 1), ("theta_xy", 2), ("tsurf*_xy", None)})
            np.testing.assert_allclose(f[("theta_xy", 2)], feld("theta", 2, 0, 3600.0))
            np.testing.assert_allclose(f[("tsurf*_xy", None)], feld("tsurf", None, 0, 3600.0))
            self.assertTrue(np.isnan(f[("theta_xy", 1)][0, 0]))
            np.testing.assert_allclose(r["felder"](1, 0)[("theta_xy", 2)], feld("theta", 2, 1, 1800.0))

    def test_nur_vollstaendige_zeiten(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            self.schreiben(d, [1800.0, 3600.0], halb=True)
            r = vorschau.lesen(d, P3D)
            self.assertEqual(r["zeiten"][1], [1800.0])            # Mittelwerte 3600 noch nicht in allen Prozessen
            self.assertEqual(r["zeiten"][0], [1800.0, 3600.0])

    def test_namelist(self):
        self.assertEqual(vorschau.xy_liste(P3D), (["theta_xy", "tsurf*_xy"], ["theta_xy"], [1, 2]))


if __name__ == "__main__":
    unittest.main()
