"""Laubstreu-Zuordnung bleibt zellgleich in Paket, INX und beiden EDB-Formaten."""
import json
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from netCDF4 import Dataset
import rasterio
from rasterio.transform import from_origin

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import envimet_inx  # noqa: E402
import mof_laubstreu as laub  # noqa: E402


class Laubstreu(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.paket = self.root / "paket"
        self.paket.mkdir()
        self.codes = np.array([[12, 3, 101], [12, 12, 12]], dtype=np.uint8)
        transform = from_origin(477738, 5632208, 1, 1)
        with rasterio.open(self.paket / "boden_code.tif", "w", driver="GTiff", height=2, width=3,
                           count=1, dtype="uint8", crs="EPSG:25832", transform=transform) as out:
            out.write(self.codes, 1)
        (self.paket / "gebaeude_hoehe_m.tif").write_bytes((self.paket / "boden_code.tif").read_bytes())
        (self.paket / "herkunft.tif").write_bytes((self.paket / "boden_code.tif").read_bytes())
        for name, data, dtype in (("gebaeude_hoehe_m.tif", np.zeros_like(self.codes, dtype=np.float32), "float32"),
                                  ("herkunft.tif", np.ones_like(self.codes, dtype=np.uint8), "uint8")):
            with rasterio.open(self.paket / name, "w", driver="GTiff", height=2, width=3,
                               count=1, dtype=dtype, crs="EPSG:25832", transform=transform) as out:
                out.write(data, 1)
        header = {"name": "MOF-sapflow", "breite": 50.0, "laenge": 8.0, "epsg": 25832,
                  "zelle_m": 1.0, "spalten": 3, "zeilen": 2}
        (self.paket / "paket.json").write_text(json.dumps(header))
        (self.paket / "materialien.json").write_text(json.dumps({"boden": {
            "101": {"name": "Kraut", "art": "vegetation", "vegetation_type": 8, "soil_type": 2}}}))
        self.inx59, self.db59, self.inx60, self.db60 = [], [], [], []
        self.statics = []
        for i in range(3):
            d = self.root / f"scenario_{i}"
            d.mkdir()
            inx = d / "mof.INX"
            inx.write_text(self._inx())
            self.inx59.append(inx)
            self.inx60.append(inx)
            xml = d / "userdatabase59.edb"
            xml.write_text(self._xml_db())
            self.db59.append(xml)
            js = d / "userdatabase60.edb"
            js.write_text(self._json_db())
            self.db60.append(js)
            static = d / "prepared_static.nc"
            with Dataset(static, "w") as nc:
                nc.createDimension("x", 5); nc.createDimension("y", 4); nc.createDimension("nsurface_fraction", 3)
                nc.origin_x = 477737.0; nc.origin_y = 5632205.0; nc.rotation_angle = 0.0
                nc.createVariable("x", "f4", ("x",))[:] = np.arange(5) + 0.5
                nc.createVariable("y", "f4", ("y",))[:] = np.arange(4) + 0.5
                nc.createVariable("vegetation_type", "i1", ("y", "x"))[:] = 1
                nc.createVariable("soil_type", "i1", ("y", "x"))[:] = 2
                nc.createVariable("surface_fraction", "f4", ("nsurface_fraction", "y", "x"))[:] = 0
            self.statics.append(static)

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def _inx():
        rows = "\n".join(",".join(["0100LO"] * 3) for _ in range(2))
        return f'''<ENVI-MET_Datafile><Header><version>440</version></Header>
<modelGeometry><grids-I>3</grids-I><grids-J>2</grids-J><grids-Z>10</grids-Z><dx>1</dx><dy>1</dy><dz-base>1</dz-base></modelGeometry>
<locationData><modelRotation>0</modelRotation><projectionSystem>EPSG:25832</projectionSystem><realworldLowerLeft_X>477738</realworldLowerLeft_X><realworldLowerLeft_Y>5632206</realworldLowerLeft_Y><location_Latitude>50</location_Latitude><location_Longitude>8</location_Longitude></locationData>
<soils2D><ID_soilprofile type="matrix-data" dataI="3" dataJ="2">{rows}</ID_soilprofile></soils2D></ENVI-MET_Datafile>'''

    @staticmethod
    def _xml_db():
        ids = ",".join(["HLOAM1"] * 19)
        return f'''<ENVI-MET_Datafile><Header><filetype>DATA</filetype></Header><PROFILE>
<ID>0100LO</ID><Description>Loam</Description><z0_Length>0.005</z0_Length><Albedo>0.08</Albedo>
<Emissivität>0.94</Emissivität><soilprofil>{ids}</soilprofil></PROFILE></ENVI-MET_Datafile>'''

    @staticmethod
    def _json_db():
        return json.dumps({"envimetDatafile": {"soilProfiles": [{"id": "0100LO", "desc": "Loam",
            "z0": 0.005, "alb": 0.08, "eps": 0.94, "soilIds": ["HLOAM1"] * 19}]}})

    def test_paket_inx_edb_59_und_edb_60(self):
        laub.vorbereiten(self.paket, self.inx59, self.db59, self.inx60, self.db60, self.statics, anwenden=True)
        with rasterio.open(self.paket / "boden_code.tif") as src:
            result = src.read(1)
        np.testing.assert_array_equal(result, np.array([[102, 3, 101], [102, 102, 102]], dtype=np.uint8))
        material = json.loads((self.paket / "materialien.json").read_text())["boden"]["102"]
        self.assertEqual((material["vegetation_type"], material["soil_type"]), (1, 2))
        self.assertEqual(material["parameter_quellen"]["albedo"]["einheit"], "1")
        for path in self.inx59:
            raster = envimet_inx.lies(path).raster["ID_soilprofile"]
            self.assertEqual(int(np.count_nonzero(raster == laub.PROFILE_ID)), 4)
            self.assertTrue(np.all(raster[0] == laub.PROFILE_ID))
            self.assertEqual(raster[1].tolist(), [laub.PROFILE_ID, "0100LO", "0100LO"])
        xml_profile = ET.parse(self.db59[0]).find(f".//PROFILE[ID='{laub.PROFILE_ID}']")
        self.assertIsNotNone(xml_profile)
        self.assertAlmostEqual(float(xml_profile.findtext("Albedo")), laub.ALBEDO)
        json_profile = json.loads(self.db60[0].read_text())["envimetDatafile"]["soilProfiles"][1]
        self.assertEqual(json_profile["id"], laub.PROFILE_ID)
        self.assertEqual(set(json_profile["soilIds"]), {laub.SOIL_ID})
        for path in self.statics:
            with Dataset(path) as nc:
                self.assertEqual(int(nc["soil_type"][1, 1]), 2)
                self.assertEqual(int(nc["vegetation_type"][1, 1]), 1)
                self.assertAlmostEqual(float(nc["albedo_pars"][0, 1, 1]), laub.ALBEDO)
                self.assertAlmostEqual(float(nc["vegetation_pars"][11, 1, 1]), laub.EMISSIVITY)
                self.assertAlmostEqual(float(nc["vegetation_pars"][4, 1, 1]), laub.Z0_M)
                self.assertEqual(int(nc["vegetation_type"][2, 3]), 8)  # Kraut bleibt eigene Klasse
                self.assertEqual(int(nc["vegetation_type"][2, 2]), 3)  # Wiese bleibt eigene Klasse

    def test_expliziter_raumbezug_fuer_inx_ohne_epsg(self):
        codes, meta = laub._materialien(self.paket)
        inx = self.inx59[0]
        text = inx.read_text()
        pflanzen = ("<3Dplants><rootcell_i>1</rootcell_i><rootcell_j>2</rootcell_j>"
                    "<rootcell_k>0</rootcell_k><plantID>A00001</plantID></3Dplants>")
        inx.write_text(text.replace("EPSG:25832", "Metric").replace("</soils2D>", "</soils2D>" + pflanzen))
        with self.assertRaisesRegex(ValueError, "--inx-epsg"):
            laub._inx_text(inx, codes, meta["transform"])
        neu = laub._inx_text(inx, codes, meta["transform"], inx_epsg=32632)
        self.assertIn(laub.PROFILE_ID, neu)
        self.assertIn("<projectionSystem>Metric</projectionSystem>", neu)
        self.assertIn(pflanzen, neu)
        inx.write_text(text.replace("EPSG:25832", "EPSG:22232"))
        with self.assertRaisesRegex(ValueError, "EPSG:22232"):
            laub._inx_text(inx, codes, meta["transform"], inx_epsg=32632)

    def test_fehler_im_dritten_static_veraendert_keine_eingaben(self):
        with Dataset(self.statics[-1], "r+") as nc:
            nc.rotation_angle = 5.0
        vorher = {pfad: pfad.read_bytes() for pfad in self.statics + self.inx59 + [self.paket / "boden_code.tif"]}
        for anwenden in (False, True):
            with self.assertRaisesRegex(ValueError, "gedrehter PALM-Treiber"):
                laub.vorbereiten(self.paket, self.inx59, self.db59, self.inx60, self.db60, self.statics, anwenden)
            self.assertEqual({pfad: pfad.read_bytes() for pfad in vorher}, vorher)


if __name__ == "__main__":
    unittest.main()
