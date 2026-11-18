"""Referenzzustand gegen analytische Geometrie und bestehende Paket-Prüffälle."""
import copy
import json
import sys
import unittest
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.referenzzustand import aufloesen  # noqa: E402
from klimacheck_core.standort import lade_katalog, modell_zu_welt  # noqa: E402
from test_paket_materialien import paket  # noqa: E402
from test_palm_treiber import mini  # noqa: E402


class Referenz(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = json.loads((REPO / "core/klimacheck_core/materialdatenbank.json").read_text())
        cls.katalog = lade_katalog()

    def freeze(self, standort, **kwargs):
        return aufloesen(standort, self.katalog, self.db, **kwargs)

    def test_vollstaendiger_transport_und_getrennter_raumbezug(self):
        s = paket(drehung=30.)
        s.gelaende = np.arange(20, dtype=float).reshape(s.form)
        r = self.freeze(s)
        reconstructed = r.standort()
        for key, value in vars(s).items():
            if isinstance(value, np.ndarray):
                np.testing.assert_array_equal(value, getattr(reconstructed, key))
            else:
                self.assertEqual(value, getattr(reconstructed, key))
        self.assertEqual(reconstructed.drehung_grad, 30.)
        self.assertEqual(reconstructed.gebaeude_hoehe[0, 0], 6.)
        self.assertEqual(reconstructed.gelaende[0, 0], 0.)
        x, y = modell_zu_welt(reconstructed, 1., 0.)
        self.assertAlmostEqual(x, 1000. + np.sqrt(3.) / 2)
        self.assertAlmostEqual(y, 1999.5)

    def test_unveraenderlich_auch_nach_aenderung_der_quelle(self):
        s = mini()
        r = self.freeze(s)
        expected = r.standort().boden_code.copy()
        s.boden_code[:] = 5
        r.metadaten["standort"]["name"] = "anders"
        r.standort().boden_code[:] = 7
        np.testing.assert_array_equal(r.standort().boden_code, expected)
        self.assertEqual(r.metadaten["standort"]["name"], "mini")
        with self.assertRaises(ValueError):
            r.raster[0].array().setflags(write=True)

    def test_kennung_ist_deterministisch_und_inhaltssensitiv(self):
        s = mini()
        first = self.freeze(s)
        self.assertEqual(first.kennung, self.freeze(s).kennung)
        s.gebaeude_hoehe[0, 0] += 1
        self.assertNotEqual(first.kennung, self.freeze(s).kennung)
        self.assertNotEqual(first.kennung, self.freeze(mini(), antrieb={"datei": "Wetter"}).kennung)

    def test_massnahmen_mit_bestehender_geometrie(self):
        s = mini()
        r = self.freeze(s, massnahmen=[{"typ": "belag", "material": "beton",
                                       "kreis": [1006.5, 2002.5, .4]}])
        self.assertEqual(r.standort().boden_code[3, 6], 5)
        self.assertEqual(s.boden_code[3, 6], 3)
        self.assertEqual(r.metadaten["massnahmenbericht"]["massnahmen"][0]["zellen"], 1)

    def test_katalog_materialien_sind_gemeinsam_referenziert(self):
        r = self.freeze(mini())
        items = {x["code"]: x for x in r.metadaten["oberflaechen"]}
        self.assertEqual(items[4]["referenz"], "klimacheck:oberflaeche:asphalt")
        self.assertEqual(r.metadaten["materialdefinitionen"][items[4]["referenz"]]["eigenschaften"]["albedo"]["wert"], .08)
        self.assertIn("palm:belagaufbau:2", r.metadaten["materialdefinitionen"])

    def test_paketsatz_und_fehlendes_gelaende_bleiben_erhalten(self):
        s = paket()
        r = self.freeze(s)
        self.assertIsNone(r.standort().gelaende)
        item = next(x for x in r.metadaten["oberflaechen"] if x["code"] == 101)
        self.assertEqual(item["originalsatz"], s.materialien["boden"]["101"])
        self.assertEqual(set(r.metadaten["offene_laufbloecke"]), {"antrieb", "initialisierung", "auswertung"})

    def test_unbekannte_geometrie_und_widerspruechliche_zuordnung_abweisen(self):
        s = mini()
        s.gebaeude_hoehe[0, 0] = np.inf
        with self.assertRaisesRegex(ValueError, "endliche"):
            self.freeze(s)
        k = copy.deepcopy(self.katalog)
        k["materialien"]["4"]["palm"]["pavement_type"] = 3
        with self.assertRaisesRegex(ValueError, "andere Modellzuordnungen"):
            aufloesen(mini(), k, self.db)

    def test_neue_albedo_nicht_mit_veraltetem_materialbestand_aufloesen(self):
        s = mini()
        s.boden_code[s.boden_code == 4] = 16
        k = copy.deepcopy(self.katalog)
        k["materialien"]["16"]["palm_pars"]["albedo_pars"]["0"] = .3
        with self.assertRaisesRegex(ValueError, "andere Parameterüberschreibungen"):
            aufloesen(s, k, self.db)


if __name__ == "__main__":
    unittest.main()
