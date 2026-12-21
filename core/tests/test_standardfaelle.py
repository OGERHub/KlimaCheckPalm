"""Standardfälle (ADR 0006): Vorgaben ausdrücklich in den PALM-Parametern, Rechenart und Pflichtangaben."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_parameter, standardfaelle as sf  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402


class Standardfaelle(unittest.TestCase):
    def test_ohne_standardfall_unveraendert(self):
        self.assertEqual(sf.anwenden({"dz_m": 2}, "les"), {"dz_m": 2})
        self.assertIsNone(sf.bericht({}))

    def test_vorgaben_und_eigene_werte(self):
        w = sf.anwenden({"standard_case": "urban_adaptation", "output_interval_s": 1800}, "les")
        self.assertEqual((w["output_level"], w["output_interval_s"]), ("standard", 1800))
        w = sf.anwenden({"standard_case": "school_lab"}, "oberflaeche")
        self.assertEqual((w["output_level"], w["output_interval_s"]), ("minimal", 3600))
        self.assertEqual(sf.anwenden({"standard_case": "expert"}, "rans"), {"standard_case": "expert"})

    def test_rechenart_und_pflicht(self):
        for werte, modus in (({"standard_case": "school_lab"}, "les"), ({"standard_case": "forest_stand"}, "oberflaeche"),
                             ({"standard_case": "gibt_es_nicht"}, "les")):
            with self.subTest(werte=werte), self.assertRaises(Meldung) as e:
                sf.anwenden(werte, modus)
            self.assertEqual(e.exception.code, "msg.case_recipe.standard_case_invalid")
        with self.assertRaises(Meldung) as e:
            sf.anwenden({"standard_case": "forest_stand"}, "les")
        self.assertEqual((e.exception.code, e.exception.params["parameter"]),
                         ("msg.case_recipe.standard_case_requires", "soil_moisture"))
        b = sf.bericht({"standard_case": "forest_stand"})
        self.assertTrue(b["kronen_pflicht"])
        self.assertIn("pcm_transpiration_fixed_soil_moisture", b["hinweise"])

    def test_palm_parameter_pruefen(self):
        w = palm_parameter.pruefen({"standard_case": "forest_stand", "soil_moisture": [0.3] * 8}, "les")
        self.assertEqual(w["output_level"], "standard")
        self.assertEqual(w["soil_moisture"], [0.3] * 8)
        with self.assertRaises(Meldung):
            palm_parameter.pruefen({"standard_case": "urban_adaptation", "output_level": "minimal"}, "les")

    def test_canopy_drag_null_abgelehnt(self):
        for modus in ("les", "rans", "oberflaeche"):
            for wert in (0, 0.0):
                with self.subTest(modus=modus, wert=wert), self.assertRaises(Meldung) as e:
                    palm_parameter.pruefen({"canopy_drag": wert}, modus)
                self.assertEqual((e.exception.code, e.exception.params["parameter"]),
                                 ("msg.case_recipe.palm_parameter_invalid", "canopy_drag"))
            for wert in (0.15, 2):
                with self.subTest(modus=modus, wert=wert):
                    self.assertEqual(palm_parameter.pruefen({"canopy_drag": wert}, modus)["canopy_drag"], wert)


if __name__ == "__main__":
    unittest.main()
