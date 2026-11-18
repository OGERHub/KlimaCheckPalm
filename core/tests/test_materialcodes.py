"""Rasterizer-Codes prüfen, ohne schreibende Projektmodule zu importieren."""
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "core"))
from materialdatenbank_extrahieren import raster_materialcodes  # noqa: E402
from klimacheck_core.standort import lade_katalog  # noqa: E402


class Materialcodes(unittest.TestCase):
    def test_bisherige_codes_bleiben_exakt_erhalten(self):
        original = {"pflaster_standard": 1, "kultisol_offen": 2, "rasen": 3,
                    "asphalt": 4, "beton": 5, "pflaster": 6, "sand": 7,
                    "kies": 8, "beet": 9, "gehoelz": 10, "wasser": 11, "boden_offen": 12}
        text = (REPO / "site/gemeinsam/scripts/modellkarte_aktualisieren.py").read_text()
        codes = raster_materialcodes(text, lade_katalog())
        self.assertEqual({k: codes[k] for k in original}, original)
        self.assertEqual({k: codes[k] for k in ["tartan", "kunstrasen", "tennenbelag", "granit_fahrbahn", "granit_parktasche"]},
                         {"tartan": 13, "kunstrasen": 14, "tennenbelag": 15, "granit_fahrbahn": 16, "granit_parktasche": 17})

    def test_alle_katalognamen_und_unbekannte_ableitung(self):
        text = (REPO / "site/gemeinsam/scripts/modellkarte_aktualisieren.py").read_text()
        catalogue = lade_katalog()
        self.assertEqual(set(raster_materialcodes(text, catalogue)),
                         {m["name"] for m in catalogue["materialien"].values()})
        with self.assertRaises(ValueError):
            raster_materialcodes("CODES = unbekannte_funktion()", catalogue)
        self.assertEqual(raster_materialcodes("CODES = {'alt': 1}", catalogue), {"alt": 1})


if __name__ == "__main__":
    unittest.main()
