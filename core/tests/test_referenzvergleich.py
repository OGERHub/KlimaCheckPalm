"""Exakte Feldparität und absichtlich eingebaute Gegenbeispiele."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.referenzvergleich import palm_parallel, vergleiche_felder  # noqa: E402
from klimacheck_core.referenzzustand import aufloesen  # noqa: E402
from klimacheck_core.standort import Baum, lade_katalog  # noqa: E402
from referenz_prueffaelle import mini, paket  # noqa: E402


class Vergleich(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = json.loads((REPO / "core/klimacheck_core/materialdatenbank.json").read_text())
        cls.k = lade_katalog()

    def test_paritaet_mit_gedrehten_paketschichten_und_kronen(self):
        scenes = [mini([Baum(1006.5, 2002.5, 6., 2., 1.5, "dicht")]), paket(drehung=30.)]
        for scene in scenes:
            with self.subTest(scene=scene.name):
                ref = aufloesen(scene, self.k, self.db)
                r = palm_parallel(scene, ref, dz=1.)
                self.assertEqual((r["abweichend"], r["fehlt"]), (0, 0))
                required = {"x", "y", "zlad", "zt", "building_id", "buildings_2d",
                            "building_type", "pavement_type", "vegetation_type", "water_type",
                            "soil_type", "surface_fraction", "lad"}
                self.assertTrue(required <= {x["feld"] for x in r["felder"]})
                self.assertGreaterEqual(r["gleich"], len(required))

    def test_wert_maske_datentyp_form_und_fehlende_felder_werden_erkannt(self):
        a = {"wert": np.array([[1., 2.]], np.float32), "maske": np.array([1., -9999.], np.float32),
             "dtype": np.ones(2, np.int8), "form": np.ones(2), "nur_a": np.zeros(1)}
        b = {"wert": np.array([[1., 3.]], np.float32), "maske": np.array([1., 2.], np.float32),
             "dtype": np.ones(2, np.int32), "form": np.ones((1, 2)), "nur_b": np.zeros(1)}
        r = vergleiche_felder(a, b)
        self.assertEqual((r["gleich"], r["abweichend"], r["fehlt"]), (0, 4, 2))
        rows = {x["feld"]: x for x in r["felder"]}
        self.assertEqual(rows["wert"]["werteabweichungen"], 1)
        self.assertEqual(rows["wert"]["max_abs_diff"], 1.)
        self.assertEqual(rows["maske"]["maskenabweichungen"], 1)
        self.assertEqual((rows["maske"]["gueltige_werte_a"], rows["maske"]["gueltige_werte_b"]), (1, 2))

    def test_maskierte_fuellspeicher_und_negative_gelaendehoehen(self):
        a = np.ma.array([-127., 1., 2.], mask=[False, True, False], dtype=np.float32)
        b = np.array([-127., -9999., 2.], np.float32)
        r = vergleiche_felder({"zt": a}, {"zt": b})
        self.assertEqual(r["gleich"], 1)
        self.assertEqual(r["felder"][0]["verglichene_werte"], 2)

    def test_toleranz_nur_explizit(self):
        a = {"x": np.array([1.])}; b = {"x": np.array([1.00001])}
        self.assertEqual(vergleiche_felder(a, b)["abweichend"], 1)
        self.assertEqual(vergleiche_felder(a, b, atol=.00002)["gleich"], 1)
        for bad in [-1., np.nan]:
            with self.assertRaises(ValueError):vergleiche_felder(a, b, atol=bad)


if __name__ == "__main__":
    unittest.main()
