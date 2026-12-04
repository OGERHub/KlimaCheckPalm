"""Lageeinpassung ENVI-met-Modell: WKB-Leser, Punkt-in-Polygon, starre Einpassung.

Fremde Bezüge: WKB-Byteform nach OGC Simple Features (POINT(1 2), little endian),
Punkt-in-Polygon gegen matplotlib.path (falls installiert), Drehung gegen die
Drehmatrix aus cos/sin (keine eigene Herleitung)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import envimet_lage as el  # noqa: E402


class WKB(unittest.TestCase):
    def test_punkt_ogc(self):
        wkb = bytes.fromhex("0101000000000000000000F03F0000000000000040")
        blob = b"GP\x00\x01" + (25832).to_bytes(4, "little") + wkb   # Flags: little endian, keine Hülle
        self.assertEqual(el.gpkg_geometrie(blob), ("P", (1.0, 2.0)))

    def test_polygon_und_huelle(self):
        ring = np.array([[0, 0], [2, 0], [2, 1], [0, 1], [0, 0]], float)
        wkb = b"\x01" + (3).to_bytes(4, "little") + (1).to_bytes(4, "little") + (5).to_bytes(4, "little") + ring.astype("<f8").tobytes()
        huelle = np.array([0, 2, 0, 1], "<f8").tobytes()
        blob = b"GP\x00\x03" + (25832).to_bytes(4, "little") + huelle + wkb  # Flags: Hülle xy (1), little endian
        typ, ringe = el.gpkg_geometrie(blob)
        self.assertEqual(typ, "A"); np.testing.assert_array_equal(ringe[0], ring)


class PunktInPolygon(unittest.TestCase):
    def test_gegen_matplotlib(self):
        try:
            from matplotlib.path import Path as MP
        except ImportError:
            self.skipTest("matplotlib fehlt")
        rng = np.random.default_rng(1)
        aussen = np.array([[0, 0], [10, 0], [10, 8], [5, 4], [0, 8], [0, 0]], float)
        loch = np.array([[2, 1], [2, 2], [4, 2], [4, 1], [2, 1]], float)  # Innenring gegenläufig (OGC)
        p = rng.uniform(-1, 11, (2000, 2))
        soll = MP(aussen).contains_points(p) & ~MP(loch).contains_points(p)
        np.testing.assert_array_equal(el.in_polygon(p, [aussen, loch]), soll)


class Einpassung(unittest.TestCase):
    def test_drehung_im_uhrzeigersinn(self):
        # Modell-Nord (v) nach θ = 30° im Uhrzeigersinn zeigt nach (sin 30°, cos 30°)
        w = el.modell_zu_welt(np.array([[0.0, 1.0]]), 30.0, 0.0, 0.0)[0]
        np.testing.assert_allclose(w, [0.5, np.sqrt(3) / 2])

    def test_findet_drehung_und_ursprung(self):
        rng = np.random.default_rng(2)
        uv = rng.uniform(0, 300, (60, 2)); kenn = rng.choice(list("ABCDE"), 60)
        welt = el.modell_zu_welt(uv, 74.23, 483443.0, 5628170.0) + rng.normal(0, 0.3, (60, 2))
        # Start mit falschem Ursprung (15 m daneben) wie beim Liebig-Modell
        e = el.einpassen(uv, kenn, welt, kenn, 74.23, 483456.9, 5628162.5)
        self.assertAlmostEqual(e["drehung_grad"], 74.23, delta=0.05)
        self.assertAlmostEqual(e["x0"], 483443.0, delta=0.3)
        self.assertAlmostEqual(e["y0"], 5628170.0, delta=0.3)
        self.assertEqual(e["paare"], 60)


if __name__ == "__main__":
    unittest.main()
