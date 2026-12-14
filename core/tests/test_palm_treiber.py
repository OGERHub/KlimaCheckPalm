"""Tests für Standortpaket-Prüfung und PALM-Treiberfelder (nur numpy)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.palm_treiber import (FILL_F, FILL_I1, W_TEMP, gebaeude_ids, kronen_lad, pids_felder,  # noqa: E402
                                          wasserzellen, wassertemperatur_setzen, zlad_achse)
from klimacheck_core.standort import Baum, Standort, lade_katalog, pruefe  # noqa: E402

K = lade_katalog()


def mini(baeume=None):
    """6 x 8 Zellen à 1 m; Gebäude im Nordwesten, Asphalt, Rasen."""
    ny, nx = 6, 8
    geb = np.zeros((ny, nx)); geb[0:2, 0:3] = 10.0          # Zeilen 0-1 = Norden
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0; boden[:, 5:] = 3; boden[geb > 0] = 0
    return Standort("mini", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden,
                    np.full((ny, nx), 2), baeume or [])


class Wasser(unittest.TestCase):
    def test_wassertemperatur_nur_auf_wasser(self):
        # PALM nähme sonst 283,0 K für jeden water_type (land_surface_model_mod.f90, water_pars)
        w = np.full((2, 3), FILL_I1, np.int8); w[0, 1] = 1; w[1, 2] = 2
        f = {"water_type": w}
        self.assertEqual(wasserzellen(f), 2)
        self.assertEqual(wassertemperatur_setzen(f, 25.89), 2)
        wp = f["water_pars"][W_TEMP]
        self.assertAlmostEqual(float(wp[0, 1]), 299.04, places=2)
        self.assertEqual(float(wp[0, 0]), FILL_F)
        self.assertEqual(wassertemperatur_setzen({"water_type": np.full((2, 2), FILL_I1, np.int8)}, 20.0), 0)


class Pruefung(unittest.TestCase):
    def test_gueltig(self):
        self.assertEqual(pruefe(mini(), K), [])

    def test_unbekannter_code_und_luecke(self):
        s = mini(); s.boden_code[5, 7] = 99; s.boden_code[5, 6] = 0
        b = pruefe(s, K)
        self.assertTrue(any("nicht im Katalog" in x for x in b))
        self.assertTrue(any("ohne Gebäude und ohne Material" in x for x in b))

    def test_baum_ohne_masse_wird_gemeldet_nicht_ergaenzt(self):
        s = mini([Baum(1006.5, 2002.5, None, 3.0, 2.0, "mittel")])
        self.assertTrue(any("fehlende Angaben" in x for x in pruefe(s, K)))
        r = pids_felder(s, K, streng=False)
        self.assertEqual(r["bericht"]["baeume_ausgelassen"], 1)
        self.assertEqual(r["bericht"]["kronen_zellen"], 0)

    def test_streng_bricht_ab(self):
        s = mini(); s.boden_code[5, 7] = 99
        with self.assertRaises(ValueError):
            pids_felder(s, K)


class Felder(unittest.TestCase):
    def test_quellbelag_erhaelt_hydraulik_gebaeude_gelaende_und_3d_vegetation(self):
        from klimacheck_core.szenario import anwenden

        s = mini([Baum(1006.5, 2002.5, 5., 2., 2., "mittel")])
        s.gelaende = np.arange(48).reshape(s.form) / 10
        s.boden_code[-1, 0] = 100
        s.materialien = {'boden': {'100': {'art':'vegetation', 'vegetation_type':1, 'soil_type':4,
                                         'schichten':[{'art':'soil','alpha_vangenuchten':2.5}]*8}}}
        m = {'typ':'belag', 'material':'sand', 'unterboden_beibehalten':True,
             'multipolygon':[[[[1000,2000],[1008,2000],[1008,2006],[1000,2006],[1000,2000]]]]}
        variante, bericht = anwenden(s, [m], K)
        basis, neu = (pids_felder(ort, K)['felder'] for ort in (s, variante))
        for feld in ('soil_type', 'soil_pars', 'buildings_2d', 'zt', 'lad'):
            np.testing.assert_array_equal(neu[feld], basis[feld], err_msg=feld)
        self.assertEqual(bericht['massnahmen'][0]['gebaeudezellen_ausgelassen'], 6)
        self.assertFalse(np.array_equal(neu['vegetation_type'], basis['vegetation_type']))
        boden = {'typ':'belag', 'boden_typ':6, 'rechteck':[1000,2000,1001,2001]}
        explizit, _ = anwenden(s, [m, boden, {**m, 'material':'rasen'}], K)
        treiber = pids_felder(explizit, K)['felder']
        self.assertEqual(treiber['soil_type'][0, 0], 6)
        hydraulik = treiber.get('soil_pars')
        self.assertTrue(hydraulik is None or np.all(hydraulik[..., 0, 0] == FILL_F))

    def test_standardbodenprofile_unter_belag_und_vegetation(self):
        from klimacheck_core.domain import ausschneiden, horizontal_verfeinern, mit_puffer
        from klimacheck_core.szenario import anwenden

        s = mini()
        massnahmen = [{'typ':'belag', 'boden_typ':6, 'rechteck':[1000, 2000, 1001, 2001]},
                      {'typ':'belag', 'material':'rasen', 'boden_typ':4, 'rechteck':[1001, 2000, 1002, 2001]}]
        variant, _ = anwenden(s, massnahmen, K)
        f = pids_felder(variant, K)['felder']
        np.testing.assert_array_equal(f['soil_type'][0, :3], [6, 4, 2])
        np.testing.assert_array_equal(f['pavement_type'][0, :3], [2, FILL_I1, 2])
        self.assertEqual(f['vegetation_type'][0, 1], 3)
        self.assertEqual(f['soil_type'][-1, 0], FILL_I1)
        self.assertIsNone(s.boden_typ)
        reset, _ = anwenden(s, [*massnahmen, {**massnahmen[0], 'boden_typ':0}], K)
        self.assertEqual(pids_felder(reset, K)['felder']['soil_type'][0, 0], 2)
        wasser = {'typ':'belag', 'material':'wasser', 'rechteck':[1000, 2000, 1001, 2001]}
        gewasser, _ = anwenden(s, [wasser, massnahmen[0]], K)
        self.assertEqual(pids_felder(gewasser, K)['felder']['soil_type'][0, 0], FILL_I1)
        with self.assertRaises(ValueError):
            anwenden(s, [{**wasser, 'boden_typ':6}], K)
        with self.assertRaises(ValueError):
            anwenden(s, [{**massnahmen[0], 'boden_typ':7}], K)
        ausschnitt = horizontal_verfeinern(ausschneiden(variant, 5, 6, 0, 2), 2)
        gepuffert, kern, _ = mit_puffer(ausschnitt, 270, 2, 2, 2, 3)
        f = pids_felder(gepuffert, K)['felder']
        np.testing.assert_array_equal(f['soil_type'][kern[::-1]], [6, 6, 4, 4, 6, 6, 4, 4])
        self.assertTrue(np.all(f['soil_type'][~kern[::-1]] == 2))

    def test_bodenprofil_ersetzt_nur_hydraulische_paketschichten(self):
        from klimacheck_core.szenario import anwenden

        s = mini()
        s.boden_code[-1, :2] = 100
        s.materialien = {'boden': {'100': {'art':'pavement', 'pavement_type':2, 'soil_type':2,
                                           'schichten':[{'art':'pavement','lambda_h':.8,'rho_c':1.2e6}]
                                           + [{'art':'soil','alpha_vangenuchten':2.5}]*7}}}
        m = {'typ':'belag', 'boden_typ':1, 'rechteck':[1000, 2000, 1001, 2001]}
        variant, _ = anwenden(s, [m], K)
        f = pids_felder(variant, K)['felder']
        self.assertAlmostEqual(float(f['pavement_subsurface_pars'][0, 0, 0, 0]), .8)
        self.assertTrue(np.all(f['soil_pars'][..., 0, 0] == FILL_F))
        self.assertTrue(np.any(f['soil_pars'][..., 0, 1] != FILL_F))
        self.assertEqual(f['soil_type'][0, 0], 1)

    def test_orientierung_sued_nach_nord(self):
        f = pids_felder(mini(), K)["felder"]
        # Gebäude liegt im Paket in Zeilen 0-1 (Norden) -> in PALM in den obersten y-Indizes
        self.assertTrue(np.all(f["buildings_2d"][-2:, 0:3] == 10.0))
        self.assertTrue(np.all(f["buildings_2d"][:-2, :] == -9999.0))

    def test_materialzuordnung_und_anteile(self):
        f = pids_felder(mini(), K)["felder"]
        self.assertEqual(int(f["pavement_type"][0, 0]), 2)      # Asphalt
        self.assertEqual(int(f["vegetation_type"][0, 6]), 3)    # Rasen
        frei = f["building_id"] < 0
        summe = f["surface_fraction"].sum(axis=0)
        self.assertTrue(np.allclose(summe[frei], 1.0))
        self.assertTrue(np.all((f["pavement_type"] > 0) != (f["vegetation_type"] > 0) | ~frei))

    def test_gebaeude_ids(self):
        m = np.zeros((4, 4), bool); m[0, 0:2] = True; m[3, 3] = True
        ids = gebaeude_ids(m)
        self.assertEqual(ids.max(), 2); self.assertEqual(ids[0, 0], ids[0, 1])

    def test_zlad_auf_zellmitten(self):
        self.assertTrue(np.allclose(zlad_achse(3.0, 1.0), [0, 0.5, 1.5, 2.5]))

    def test_krone_ellipsoid_und_gebaeude_ausgespart(self):
        s = mini([Baum(1006.5, 2002.5, 6.0, 2.0, 1.5, "dicht")])   # Mitte Zelle (x=6, Zeile 3)
        zlad, lad = kronen_lad(s, K, 1.0)
        k_mitte = int(np.argmin(abs(zlad - 4.0)))
        self.assertAlmostEqual(float(lad[k_mitte, 3, 6]), 1.5)
        self.assertEqual(float(lad[int(np.argmin(abs(zlad - 0.5))), 3, 6]), 0.0)   # unter Kronenansatz
        self.assertGreater(int((lad[k_mitte] > 0).sum()), int((lad[-1] > 0).sum()))  # oben schmaler


if __name__ == "__main__":
    unittest.main()


class Rauigkeit(unittest.TestCase):
    """15.11.2026: Gehölz (vegetation_type 16, z0 0,25 m) ließ PALM bei dz 1 m mit LSM0048 abbrechen."""
    def test_gehoelz_bei_1m(self):
        import numpy as np
        from klimacheck_core.palm_treiber import FILL_F, NV, V_Z0, rauigkeit_begrenzt, rauigkeit_text
        veg = np.array([[3, 16], [16, 7]], np.int8)
        b = rauigkeit_begrenzt({"vegetation_type": veg}, 1.0, {16: "gehoelz", 7: "wald"})
        self.assertEqual([(x["vegetation_type"], x["zellen"], x["z0_m"], x["z0_palm_m"]) for x in b],
                         [(7, 1, 2.0, 0.25), (16, 2, 0.25, 0.25)])
        self.assertIn("Wert bleibt gleich", rauigkeit_text(b[1], 1.0))
        self.assertEqual(rauigkeit_begrenzt({"vegetation_type": veg[:1, :1]}, 1.0), [])     # Rasen nie
        vp = np.full((NV, 2, 2), FILL_F, np.float32)
        vp[V_Z0, 0, 1] = 0.2                                                   # eigener Wert unter der Grenze
        b = rauigkeit_begrenzt({"vegetation_type": veg, "vegetation_pars": vp}, 1.0)
        self.assertEqual([(x["vegetation_type"], x["zellen"]) for x in b], [(7, 1), (16, 1)])
        self.assertEqual(rauigkeit_begrenzt({"vegetation_type": veg}, 2.0)[0]["vegetation_type"], 7)   # dz 2: Gehölz ok

    def test_hinweiscodes_mit_eindeutigem_und_mehrdeutigem_altbeleg(self):
        from klimacheck_core.palm_treiber import fallanpassungen, rauigkeit_meldung, rauigkeit_text

        datensatz = {"vegetation_type": 16, "name": "Gehölz", "zellen": 2, "z0_m": 0.25,
                     "z0_palm_m": 0.25, "grenze_m": 0.25}
        meldung = rauigkeit_meldung(datensatz, 1.0)
        self.assertEqual(meldung.code, "msg.case_build.roughness_limited_unchanged")
        self.assertEqual(meldung.params, {"vegetation_type": 16, "cell_count": 2, "z0_m": 0.25,
                                          "z0_palm_m": 0.25, "limit_m": 0.25, "dz_m": 1.0})
        alttext = rauigkeit_text(datensatz, 1.0)
        eintraege = [datensatz]
        fall = {"gitter": {"dz": 1.0}, "puffer": {"treiber": {"rauigkeit_begrenzt": eintraege}},
                "palm_anpassungen": [alttext]}
        self.assertEqual(fallanpassungen(fall), [meldung.objekt()])
        self.assertEqual(fall["palm_anpassungen"], [alttext])
        eintraege.append({**datensatz, "zellen": 1})
        self.assertEqual(fallanpassungen(fall), [{"code": "legacy_text", "text": {"de": alttext}}])
