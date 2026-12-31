"""Schattendach gegen analytische Belegung und den PIDS-Vertrag von PALM 25.10.1.

Original geprüft: topography_mod.f90 767–803 und 2034–2073 (d0c15822),
init_grid.f90 312–315: zu(0)=0, zu(k)=(k-0,5)*dz; Typ 7 erhält Luft darunter.
Keine PALM-Rechnung oder empirische Validierung.
"""
from pathlib import Path
import sys
import tempfile
import unittest

import numpy as np
from netCDF4 import Dataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).parent))
from referenz_prueffaelle import paket
from klimacheck_core.domain import ausschneiden, h_max, horizontal_verfeinern, mit_puffer
from klimacheck_core.modellexport import domain_gpkg, domain_laden, domain_schreiben
from klimacheck_core.palm_treiber import pids_felder, schreibe_static
from klimacheck_core.standort import lade_katalog, lade_paket, schreibe_paket
from klimacheck_core.szenario import anwenden

K = lade_katalog()
M = {"typ": "schattendach", "rechteck": [1000, 2000, 1002, 2002], "unterkante": 2.2, "dach": 1}


class Schattendach(unittest.TestCase):
    def test_setzen_entfernen_und_neubau_bewahren_boden(self):
        s = paket()
        neu, b = anwenden(s, [M], K)
        np.testing.assert_array_equal(neu.boden_code, s.boden_code)
        self.assertIsNone(s.schattendach_unterkante)
        self.assertEqual(b['massnahmen'][0]['zellen'], 4)
        self.assertTrue(np.all(neu.schattendach_unterkante[2:, :2] == 2.2))
        entfernt, _ = anwenden(neu, [{**M, 'unterkante': 0}], K)
        self.assertFalse(entfernt.schattendach_unterkante.any())
        self.assertFalse(entfernt.schattendach_code.any())
        gebaut, _ = anwenden(neu, [{'typ': 'gebaeude', 'rechteck': M['rechteck'], 'hoehe': 5}], K)
        self.assertFalse(gebaut.schattendach_unterkante.any())
        self.assertFalse(gebaut.schattendach_code.any())
        ueberall, b = anwenden(s, [{**M, 'rechteck': [1000, 2000, 1005, 2004]}], K)
        self.assertEqual(b['massnahmen'][0]['gebaeudezellen_ausgelassen'], 2)
        self.assertTrue(np.all(ueberall.schattendach_unterkante[s.gebaeude_hoehe > 0] == 0))

    def test_hoehe_und_aufbau(self):
        for wert in (None, -1, float('nan'), float('inf'), True):
            with self.subTest(wert=wert), self.assertRaises(ValueError):
                anwenden(paket(), [{**M, 'unterkante': wert}], K)
        with self.assertRaises(ValueError):
            anwenden(paket(), [{**M, 'dach': 99}], K)

    def test_luftraum_eine_schicht_und_bisherige_gebaeude(self):
        for dz, unten, k in ((1., 3., 4), (2., 4., 3), (.5, 2.5, 6)):
            with self.subTest(dz=dz):
                s = paket()
                s.gelaende = np.arange(20).reshape(s.form) / 10
                neu, _ = anwenden(s, [M], K)
                f = pids_felder(neu, K, dz=dz)['felder']
                basis = pids_felder(s, K, dz=dz)['felder']
                for name in ('zt', 'pavement_type', 'vegetation_type', 'soil_type', 'soil_pars', 'surface_fraction', 'buildings_2d'):
                    np.testing.assert_array_equal(f[name], basis[name], err_msg=name)
                # Karte: südwestliche 2x2 Zellen. PALM: y-Indizes 0 und 1.
                np.testing.assert_array_equal(np.flatnonzero(f['buildings_3d'][:, 0, 0]), [k])
                self.assertEqual(f['z'][0], 0)
                self.assertAlmostEqual(f['z'][k] - dz / 2, unten)
                self.assertTrue(np.all(f['building_type'][:2, :2] == 7))
                self.assertNotEqual(f['building_id'][0, 0], f['building_id'][-1, 0])
                np.testing.assert_array_equal(f['buildings_3d'][1:int(6/dz)+1, -1, 0], 1)
                np.testing.assert_array_equal(f['building_fraction'][:3, :2, :2], 1)
                np.testing.assert_array_equal(f['building_fraction'][3:, :2, :2], 0)
                self.assertAlmostEqual(float(f['building_thickness'][2, 0, 0, 0]), .15)
                b = pids_felder(neu, K, dz=dz)['bericht']['schattendaecher']
                self.assertEqual(b['hoehen'][0]['unterkante_modell_m'], unten)
                self.assertEqual(b['hoehen'][0]['oberkante_modell_m'], unten+dz)
                self.assertEqual(h_max([neu], dz), max(6., unten+dz))

    def test_ohne_dach_bisheriger_2d_export(self):
        f = pids_felder(paket(), K)['felder']
        self.assertNotIn('buildings_3d', f)
        neu, _ = anwenden(paket(), [{**M, 'dach': 0}], K)
        b = pids_felder(neu, K)['bericht']['schattendaecher']
        self.assertEqual(b['palm_vorgabe_zellen'], 4)

    def test_kleine_gebaeude_und_exakte_rastergrenze(self):
        s = paket()
        s.gebaeude_hoehe[0, :2] = .2
        neu, _ = anwenden(s, [{**M, 'unterkante': 2.}], K)
        f = pids_felder(neu, K)['felder']
        self.assertEqual(f['buildings_3d'][0, -1, 0], 1)
        np.testing.assert_array_equal(np.flatnonzero(f['buildings_3d'][:, 0, 0]), [3])
        self.assertEqual(h_max([neu]), 3.)

    def test_paket_domain_gpkg_und_rasterwege(self):
        s, _ = anwenden(paket(), [M], K)
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            schreibe_paket(s, r/'paket')
            geladen = lade_paket(r/'paket')
            domain_schreiben(r/'domain.nc', geladen, K)
            geladen, _, _ = domain_laden(r/'domain.nc')
            np.testing.assert_array_equal(geladen.schattendach_unterkante, s.schattendach_unterkante.astype('float32'))
            np.testing.assert_array_equal(geladen.schattendach_code, s.schattendach_code)
            domain_gpkg(r/'domain.gpkg', r/'domain.nc')
            import fiona
            with fiona.open(r/'domain.gpkg', layer='modellzellen') as src:
                dach = [x['properties'] for x in src if x['properties']['schattendach_unterkante'] > 0]
            self.assertEqual(len(dach), 4)
            self.assertTrue(all(x['schattendach_ref'] == 'paket:gebaeude:1' for x in dach))
            self.assertTrue(all(x['boden_ref'] for x in dach))
            neu = horizontal_verfeinern(ausschneiden(geladen, 2, 4, 0, 2), 2)
            neu, kern, _ = mit_puffer(neu, 270, 2, 2, 2, 3)
            self.assertEqual(int((neu.schattendach_unterkante > 0).sum()), 16)
            self.assertTrue(np.all(neu.schattendach_unterkante[~kern] == 0))
            ergebnis = pids_felder(neu, K, dz=2)
            schreibe_static(str(r/'static.nc'), ergebnis, '2026-07-01 00:00:00 +00')
            with Dataset(r/'static.nc') as nc:
                self.assertEqual(nc['buildings_3d'].dimensions, ('z', 'y', 'x'))
                self.assertEqual(nc['buildings_3d'].lod, 2)
                self.assertEqual(nc['buildings_2d'].lod, 1)
                self.assertEqual(int(np.ma.filled(nc['buildings_3d'][:], 0).sum()), 16)
            from validation.palm.les_tag.fall_bauen import hmax_static
            self.assertEqual(hmax_static(str(r/'static.nc')), 6.)


if __name__ == '__main__':
    unittest.main()
