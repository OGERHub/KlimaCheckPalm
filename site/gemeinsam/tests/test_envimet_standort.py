"""INX -> Standortpaket (envimet_standort.baue), synthetische Daten.

Fremde Bezüge: ENVI-met-INX-Konvention „erste Textzeile = Nordrand“ (geodata2ENVI-met schreibt
GDAL-Raster mit Zeile 0 oben), PALM-Drehsinn rotation_angle im Uhrzeigersinn (PALM-Doku),
PALM-Bodenschichtzahl 8 (dz_soil_default) und Wandschichtzahl 4 (urban_surface_mod)."""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts")); sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parents[2] / "core"))
import envimet_standort as es  # noqa: E402
import test_envimet_import as ti  # noqa: E402
from klimacheck_core.standort import lade_katalog, pruefe  # noqa: E402

# Gebäude oben Mitte (Nordrand), Belag PA nordwestlich, sonst Boden PB; ohne Pflanzen
INX = ti.INX.replace("""<simpleplants2D><ID_plants1D type="matrix-data" dataI="3" dataJ="2">
,,G1
,,
</ID_plants1D></simpleplants2D>
<3Dplants><rootcell_i>0</rootcell_i><rootcell_j>0</rootcell_j><rootcell_k>0</rootcell_k><plantID>T1</plantID><name>x</name></3Dplants>
""", "")


class Baue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        d = Path(cls.tmp.name)
        (d / "m.inx").write_text(INX, encoding="utf-8")
        ti.schreibe_liste(d / "l.csv", zeilen=ti.ZEILEN + [("PROFILE", "PB", "z0_Length", 0.015)])
        cls.s, cls.b = es.baue(d / "m.inx", [d / "l.csv"],
                               lage={"x0": 1010.0, "y0": 1990.0, "drehung_grad": 10.0, "epsg_referenz": 25832})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_kartenorientierung(self):
        s = self.s
        self.assertEqual(s.form, (2, 3))
        self.assertEqual(s.gebaeude_hoehe[0].tolist(), [0, 6, 0])        # Zeile 0 = Nordrand
        self.assertEqual(s.gebaeude_hoehe[1].tolist(), [0, 0, 0])

    def test_utm_wgs84_wird_etrs89(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "m.inx").write_text(INX, encoding="utf-8")
            ti.schreibe_liste(d / "l.csv", zeilen=ti.ZEILEN + [("PROFILE", "PB", "z0_Length", 0.015)])
            s, b = es.baue(d / "m.inx", [d / "l.csv"],
                           lage={"x0": 1010.0, "y0": 1990.0, "drehung_grad": 10.0, "epsg_referenz": 32632})
        self.assertEqual((s.epsg, s.x0, s.y0), (25832, 1010.0, 1990.0))   # Zahlen unverändert
        self.assertEqual(b["epsg_inx"], 32632)
        self.assertTrue(any("EPSG 1149" in w for w in b["warnungen"]))

    def test_lage_aus_einpassung(self):
        self.assertEqual((self.s.x0, self.s.y0, self.s.drehung_grad, self.s.epsg), (1010.0, 1990.0, 10.0, 25832))

    def test_bodensaetze(self):
        s = self.s
        boden = s.materialien["boden"]
        pa = boden[str(s.boden_code[0, 0])]; pb = boden[str(s.boden_code[1, 0])]
        self.assertGreaterEqual(min(int(k) for k in boden), es.CODE_START)
        self.assertEqual((pa["art"], pa["albedo"], pa["z0"]), ("pavement", 0.3, None))   # z0: PALM-Vorgabe des Typs
        self.assertEqual(len(pa["schichten"]), 8)
        self.assertEqual(pa["schichten"][0]["art"], "pavement")
        self.assertEqual((pb["art"], pb["vegetation_type"], pb["albedo"]), ("vegetation", es.BODEN_NACKT, 0.2))
        self.assertEqual(s.boden_code[0, 1], 0)                          # Gebäudezelle

    def test_emissivitaet_nur_fuer_boden_und_belag(self):
        warn = []
        prof = {"kennung": "P", "flaechenart": "vegetation", "palm": {"vegetation_pars[11]": 0.9},
                "palm_boden": []}
        nackt = es.bodensatz(prof, None, None, warn)
        gras = es.bodensatz(prof, {"kennung": "G", "vegetation_type": 3, "palm": {"vegetation_pars[1]": 4.6}},
                            None, warn)
        wasser = es.bodensatz(dict(prof, flaechenart="water", palm={"water_pars[6]": 0.9}), None, None, warn)
        self.assertEqual(nackt["emissivity"], 0.9)                       # Boden: Wert des Profils
        self.assertEqual((gras["emissivity"], gras["emissivity_envimet"]), (None, 0.9))   # PALM-Vegetation
        self.assertEqual((wasser["emissivity"], wasser["emissivity_envimet"]), (None, 0.9))

    def test_gebaeude(self):
        s = self.s
        g = s.materialien["gebaeude"][str(s.wand_code[0, 1])]
        self.assertEqual(len(g["schichten"]), 4)
        self.assertEqual((g["fenster"], g.get("transmissivitaet"), g.get("fenster_palm_vorgabe")), (0.0, None, None))
        self.assertEqual(s.dach_code[0, 1], s.wand_code[0, 1])

    def test_anzeigenamen(self):
        s = self.s
        pa = s.materialien["boden"][str(s.boden_code[0, 0])]
        self.assertEqual(pa["name"], "PROFILE PA")                    # ohne Klartext: Beschreibung der Liste
        self.assertEqual(s.materialien["gebaeude"][str(s.wand_code[0, 1])]["name"], "WALL W1")
        n = es.klartext({}, es.KLARTEXT)
        self.assertEqual(n("PROFILE", "0200PP"), "Betonbelag, verschmutzt")
        self.assertEqual(n("PROFILE", "XXXXXX"), "PROFILE/XXXXXX")

    def test_paket_gueltig(self):
        self.assertEqual(pruefe(self.s, lade_katalog()), [])


class Glas(unittest.TestCase):
    def test_transmittierendes_aussenmaterial(self):
        w = {"kennung": "G", "palm": {"albedo": 0.1, "emissivity": 0.9, "z0": 0.01, "transmission": 0.9,
                                      "schichten": [{"material": "M", "dicke": 0.01, "lambda": 1.0, "rho_c": 2e6}] * 4}}
        g = es.gebaeudesatz(w)
        # Glas: ganz Fenster mit PALM-Fenster des building_type; ENVI-met-Werte nur als Angabe
        self.assertEqual((g["fenster"], g.get("transmissivitaet"), g["fenster_palm_vorgabe"]), (1.0, None, True))
        self.assertEqual(g["fenster_envimet"]["transmission"], 0.9)


class Fensteranteil(unittest.TestCase):
    def test_liste_setzt_fenster_mit_glaswand(self):
        z = ti.ZEILEN + [("WALL", "W1", "Fensteranteil", 0.2), ("WALL", "W1", "Fenster_WALL", "WG"),
                         ("MATERIAL", "MG", "ThermalConductivity", 1.0), ("MATERIAL", "MG", "Density", 2500),
                         ("MATERIAL", "MG", "SpecificHeat", 750), ("MATERIAL", "MG", "Reflection", 0.05),
                         ("MATERIAL", "MG", "Emissivity", 0.9), ("MATERIAL", "MG", "Transmission", 0.9),
                         ("WALL", "WG", "Materials", "MG,MG,MG"), ("WALL", "WG", "ThicknessLayers", "0.01,0.01,0.01"),
                         ("WALL", "WG", "RoughnessLength", 0.02)]
        with tempfile.TemporaryDirectory() as d:
            ti.schreibe_liste(Path(d) / "l.csv", zeilen=z)
            r = es.ep.uebersetze({("WALL", "W1"): 1, ("WALL", "WG"): 1}, es.ep.lies_liste(Path(d) / "l.csv"))
        g = es.gebaeudesatz(r.saetze["WALL/W1"], r.saetze)
        self.assertEqual((g["fenster"], g["fenster_palm_vorgabe"]), (0.2, True))
        self.assertNotIn("fenster_schichten", g)
        self.assertNotIn("transmissivitaet", g)
        self.assertEqual((g["fenster_envimet"]["transmission"], g["fenster_envimet"]["albedo"]), (0.9, 0.05))
        self.assertEqual(g["schichten"][0]["material"], "M1")


if __name__ == "__main__":
    unittest.main()
