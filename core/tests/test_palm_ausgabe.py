"""Ausgabekatalog (palm_ausgabe): Auswahlen, Zeitmittel-Ausnahmen und PALM-Grenze von 500 data_output-Einträgen."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_ausgabe as pa  # noqa: E402


class Katalog(unittest.TestCase):
    def test_auswahlen(self):
        s, a = pa.auswahl("standard"), pa.auswahl("alles")
        for art in ("3d", "xy", "flaechen"):
            self.assertTrue(set(s[art]) <= set(a[art]))                  # alles enthält standard
            self.assertEqual(len(a[art]), len(set(a[art])))              # keine Doppelungen
        for g in ("pcm_transpirationrate", "rtm_mrt", "bio_mrt", "t_soil", "m_soil", "rtm_rad_inswdir_up", "e"):
            self.assertIn(g, s["3d"])
        self.assertIn("usm_t_surf_wall_south", a["3d"])
        self.assertNotIn("usm_t_surf_wall_south", s["3d"])
        with self.assertRaises(ValueError):
            pa.auswahl("etwas")

    def test_zeitmittel_und_grenze(self):
        for name in pa.AUSWAHLEN:
            d = pa.data_output(pa.auswahl(name))
            self.assertLessEqual(len(d), pa.DATA_OUTPUT_MAX)
            self.assertNotIn("pcm_lad_av", d)                            # PCM0002: statisch, kein Zeitmittel
            self.assertIn("pcm_transpirationrate_av", d)
            self.assertIn("rtm_rad_inswdir_up_av", d)
        self.assertNotIn("rtm_rad_net_south_av", pa.data_output(pa.auswahl("alles")))

    def test_namelist(self):
        n = pa.namelist_flaechen(pa.auswahl(), 1800)
        self.assertIn("&surface_data_output_parameters", n)
        self.assertIn("to_netcdf           = .T.", n)
        self.assertNotIn("'albedo_av'", n)
        self.assertTrue(pa.namelist_data_output(pa.auswahl()).lstrip().startswith("data_output"))


if __name__ == "__main__":
    unittest.main()
