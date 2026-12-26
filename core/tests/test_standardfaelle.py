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


class Ausgabeabstand(unittest.TestCase):
    """Abstand der Ausgaben ohne Expertenfreigabe (ADR 0006 Punkt 4, creu 25.12.2026): nur LES, 60 oder 30 Minuten."""

    def test_eingabe(self):
        frei = sf.eingabe_ohne_freigabe
        for palm in (None, {}, {"output_interval_s": 1800}, {"output_interval_s": 3600},
                     {"standard_case": "urban_adaptation", "output_interval_s": 1800}):
            self.assertTrue(frei(palm, "wissenschaft", "les"), palm)
        # Teil 4a-C D4: der freie Ausgabeabstand gilt nur in der Stufe Forschung (Ablauf wissenschaft)
        for ablauf in ("unterricht", "entdecken"):
            self.assertFalse(frei({"output_interval_s": 1800}, ablauf, "les"), ablauf)
        self.assertTrue(frei(None, "unterricht", "oberflaeche"))
        self.assertTrue(frei({"standard_case": "school_lab"}, "unterricht", "oberflaeche"))
        for palm, ablauf, modus in (({"output_interval_s": 600}, "wissenschaft", "les"),
                                    ({"output_interval_s": 1800, "averaging_interval_s": 900}, "wissenschaft", "les"),
                                    ({"output_interval_s": 1800}, "wissenschaft", "oberflaeche"),
                                    ({"standard_case": "expert", "output_interval_s": 1800}, "wissenschaft", "les"),
                                    ({"standard_case": "forest_stand", "output_interval_s": 1800}, "unterricht", "les")):
            self.assertFalse(frei(palm, ablauf, modus), palm)

    def test_gespeichertes_rezept(self):
        noetig = sf.rezept_freigabe_noetig
        stadt = {"standard_case": "urban_adaptation", **sf.FAELLE["urban_adaptation"]["palm"]}
        self.assertFalse(noetig({"modus": "les", "palm": {}}))
        self.assertFalse(noetig({"modus": "les", "palm": {"output_interval_s": 1800}}))
        self.assertFalse(noetig({"modus": "les", "palm": stadt}))
        self.assertFalse(noetig({"modus": "les", "palm": {**stadt, "output_interval_s": 1800}}))
        self.assertFalse(noetig({"modus": "oberflaeche", "palm": {"standard_case": "school_lab", **sf.FAELLE["school_lab"]["palm"]}}))
        self.assertTrue(noetig({"modus": "rans", "palm": {}}))
        self.assertTrue(noetig({"modus": "les", "palm": {**stadt, "output_interval_s": 600}}))
        self.assertTrue(noetig({"modus": "les", "palm": {"output_interval_s": 1800, "averaging_interval_s": 600}}))
        self.assertTrue(noetig({"modus": "oberflaeche", "palm": {"output_interval_s": 1800}}))


if __name__ == "__main__":
    unittest.main()
