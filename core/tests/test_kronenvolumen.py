from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import numpy as np

from klimacheck_core.domain import ausschneiden, h_max, mit_puffer
from klimacheck_core.fallrezept import _quellen
from klimacheck_core.meldungen import Meldung
from klimacheck_core.modellexport import domain_laden, domain_schreiben
from klimacheck_core.palm_treiber import FILL_F, pids_felder, schreibe_static
from klimacheck_core.standort import Standort, lade_katalog, lade_paket, schreibe_paket
from klimacheck_core.vegetation import lad_bad_feld


class KronenvolumenTest(unittest.TestCase):
    def setUp(self):
        lad = np.zeros((2, 2, 3), dtype=np.float32)
        lad[0, 0, 0] = 1.25
        lad[1, 1, 2] = 2.5
        bad = np.zeros_like(lad)
        bad[0, 1, 2] = .2
        self.site = Standort(
            "Schräger Testwald", 51., 9., 25832, 477738., 5632086., 1.,
            np.zeros((2, 3)), np.full((2, 3), 12), np.ones((2, 3)), gelaende=np.array([[101., 100., 100.], [100., 100., 102.]]),
            veg_typ=np.ones((2, 3), dtype=int), veg_hoehe=np.full((2, 3), 20.),
            kronen_lad=lad, kronen_bad=bad, kronen_dz_m=1.,
        )
        self.catalog = lade_katalog()

    def test_hang_erhaelt_blattsaeulen_und_bodenklassen(self):
        result = pids_felder(self.site, self.catalog)
        f = result["felder"]
        # B5 (creu 28.12.2026): Schichten über lokalem Boden unverschoben; PALM addiert das Gelände genau einmal
        np.testing.assert_array_equal(f["zlad"], [0, .5, 1.5])
        self.assertEqual(f["lad"][1, 1, 0], 1.25)
        self.assertEqual(f["lad"][2, 0, 2], 2.5)
        self.assertAlmostEqual(float(f["bad"][1, 0, 2]), .2)
        for var in ("lad", "bad"):
            data = np.where(f[var] == FILL_F, 0, f[var])
            np.testing.assert_array_equal(data.sum(axis=0)[::-1], getattr(self.site, "kronen_" + var).sum(axis=0))
        np.testing.assert_array_equal(f["soil_type"], np.full(self.site.form, 2))
        self.assertEqual(h_max([self.site]), 2.)
        self.assertNotIn("lad_vertikalbezug", result["bericht"])

    def test_nicht_endliche_negative_und_unpassende_volumen_abgelehnt(self):
        for art, wert in (("kronen_lad", float('nan')), ("kronen_lad", float('inf')),
                          ("kronen_lad", -.1), ("kronen_bad", -.1),
                          ("kronen_lad", float(np.finfo(np.float32).max) * 2)):
            with self.subTest(art=art, wert=wert):
                a = getattr(self.site, art).astype(np.float64).copy();a[0, 0, 0] = wert
                with self.assertRaises(Meldung) as f:
                    pids_felder(replace(self.site, **{art: a}), self.catalog)
                self.assertEqual(f.exception.params['findings'][0]['code'], 'msg.case_build.canopy_volume_invalid')
        with self.assertRaises(Meldung):
            pids_felder(replace(self.site, kronen_bad=np.zeros((1, 2, 3))), self.catalog)

    def test_geotiff_nodata_crs_und_verschobener_ursprung_abgelehnt(self):
        import rasterio
        from affine import Affine

        for feld, wert in (('nodata', -9999.), ('crs', 'EPSG:32632'), ('transform', None)):
            with self.subTest(feld=feld), TemporaryDirectory() as name:
                p = schreibe_paket(self.site, Path(name) / 'paket')
                with rasterio.open(p / 'kronen_lad.tif', 'r+') as raster:
                    if feld == 'transform':
                        t = raster.transform
                        raster.transform = Affine(t.a, t.b, t.c + 1, t.d, t.e, t.f)
                    else:
                        setattr(raster, feld, wert)
                with self.assertRaisesRegex(ValueError, 'Gitter, CRS oder NoData'):
                    lade_paket(p)

    def test_geliefertes_volumen_darf_keine_gebaeudeschicht_schneiden(self):
        geb = self.site.gebaeude_hoehe.copy();geb[0, 0] = .5
        boden = self.site.boden_code.copy();boden[0, 0] = 0
        with self.assertRaises(Meldung) as f:
            pids_felder(replace(self.site, gebaeude_hoehe=geb, boden_code=boden), self.catalog)
        self.assertIn('Kronenvolumen schneidet ein Gebäude', str(f.exception))

    def test_volumen_oberhalb_eines_gebaeudes_wird_nur_um_gebaeudeschichten_verschoben(self):
        geb = self.site.gebaeude_hoehe.copy();geb[0, 0] = 1.
        boden = self.site.boden_code.copy();boden[0, 0] = 0
        lad = np.zeros((3, *self.site.form));lad[2, 0, 0] = 1.25
        s = replace(self.site, gebaeude_hoehe=geb, boden_code=boden, veg_typ=None, veg_hoehe=None,
                    kronen_lad=lad, kronen_bad=None)
        f = pids_felder(s, self.catalog)['felder']
        np.testing.assert_array_equal(f['zlad'], [0, .5, 1.5, 2.5])
        # Eingabeband 3 liegt bei 2,5 m über Gelände, also 1,5 m über dem 1-m-Gebäude.
        self.assertEqual(float(f['lad'][2, 1, 0]), 1.25)
        self.assertAlmostEqual(float(np.where(f['lad'] == FILL_F, 0, f['lad']).sum()), 1.25)

    def test_neuschreiben_entfernt_optionale_altdateien(self):
        """Ein Standort ohne Kronen, Vegetation und Pflanzen, in denselben Ordner geschrieben, hinterlässt
        keine Dateien des früheren Stands (Prüfbericht 14.11.2026, E9)."""
        try:
            import rasterio  # noqa: F401
        except ImportError:
            self.skipTest("rasterio fehlt")
        with TemporaryDirectory() as name:
            ordner = Path(name) / "paket"
            alt = replace(self.site, pflanzen=[{"gattung": "Tilia", "x": 477738.5, "y": 5632087.5}])
            schreibe_paket(alt, ordner)
            for datei in ("pflanzen.json", "kronen_lad.tif", "veg_typ.tif"):
                self.assertTrue((ordner / datei).exists(), datei)
            neu = replace(self.site, veg_typ=None, veg_hoehe=None, kronen_lad=None, kronen_bad=None, kronen_dz_m=None,
                          pflanzen=[])
            schreibe_paket(neu, ordner)
            for datei in ("pflanzen.json", "kronen_lad.tif", "kronen_bad.tif", "veg_typ.tif", "veg_hoehe_m.tif"):
                self.assertFalse((ordner / datei).exists(), datei)
            geladen = lade_paket(ordner)
            self.assertIsNone(geladen.kronen_lad)
            self.assertFalse(geladen.pflanzen)

    def test_paket_fallrezept_und_domain_roundtrip(self):
        from netCDF4 import Dataset

        with TemporaryDirectory() as name:
            root = Path(name)
            paket = schreibe_paket(self.site, root / "paket")
            geladen = lade_paket(paket)
            np.testing.assert_array_equal(geladen.kronen_lad, self.site.kronen_lad)
            np.testing.assert_array_equal(geladen.kronen_bad, self.site.kronen_bad)
            self.assertEqual(geladen.kronen_dz_m, 1.)
            dateien = _quellen({"paket": str(paket)})
            self.assertIsNotNone(dateien[str(paket / "kronen_lad.tif")])
            self.assertIsNotNone(dateien[str(paket / "kronen_bad.tif")])
            domain = domain_schreiben(root / "domain.nc", geladen, self.catalog)
            np.testing.assert_array_equal(domain_laden(domain)[0].kronen_lad, self.site.kronen_lad)
            static = root / "static"
            schreibe_static(static, pids_felder(geladen, self.catalog), "2026-11-25 06:00:00 +00")
            with Dataset(static) as nc:
                self.assertNotIn("lad_vertical_reference", nc.ncattrs())
                self.assertEqual(nc["lad"][2, 0, 2], 2.5)

    def test_ausschnitt_und_puffer(self):
        selected = ausschneiden(self.site, 1, 2, 1, 3)
        np.testing.assert_array_equal(selected.kronen_lad, self.site.kronen_lad[:, 1:, 1:])
        padded, mask, _ = mit_puffer(selected, 90., 2., 2., 2., 3)
        np.testing.assert_array_equal(padded.kronen_lad[:, mask], selected.kronen_lad.reshape(2, -1))
        self.assertFalse(padded.kronen_lad[:, ~mask].any())

    def test_falsches_dz_und_unpassende_baumszene(self):
        with self.assertRaisesRegex(ValueError, "Schichtdicke"):
            lad_bad_feld(self.site, self.catalog, 2.)
        conflict = replace(self.site, pflanzen=[{"gattung": "Default", "x": 477738., "y": 5632086.}])
        with self.assertRaisesRegex(Meldung, "getrennte Szenarien") as err:
            pids_felder(conflict, self.catalog)
        self.assertEqual(err.exception.params["findings"], [
            {"code": "msg.case_build.canopy_volume_invalid", "params": {}},
        ])

    def test_bisherige_zellvegetation(self):
        old = replace(self.site, kronen_lad=None, kronen_bad=None, kronen_dz_m=None)
        result = pids_felder(old, self.catalog)
        self.assertNotIn("lad_vertikalbezug", result["bericht"])
        self.assertEqual(h_max([old]), 20.)
        self.assertEqual(result["felder"]["lad"][9, 0, 0], 1.)


if __name__ == "__main__":
    unittest.main()
