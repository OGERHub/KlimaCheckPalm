"""Belegte Materialregeln: Tabellenbeispiele, Einheiten und tatsächliche Anwendung.

Referenzen: vorhandene Materialbelege, Pocock-Tabellenbeispiele und PALM
25.10.1. Keine neue Literaturprüfung oder empirische Modellvalidierung.
"""
import copy
from pathlib import Path
import sys
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import hecken, materialbestand as mb, palm_baum  # noqa: E402
from klimacheck_core.palm_treiber import FILL_F, belag_unterbau, pids_felder  # noqa: E402
from klimacheck_core.standort import Standort  # noqa: E402
from core.tests.test_paket_materialien import K, paket  # noqa: E402


class Materialregeln(unittest.TestCase):
    def test_sportbelaege_gegen_palm_25101_und_tatsaechliche_treiberfelder(self):
        # LSM-Original: pavement_type 13/14; oberste vier Schichten aus Z. 544/545 und 565/566.
        s = Standort("Sportbeläge", 50, 8, 25832, 1000, 2000, 1,
                     np.zeros((1, 2)), np.array([[101, 102]]), np.ones((1, 2), int),
                     materialien={"boden": {"101": {"art": "pavement", "pavement_type": 13, "soil_type": 2},
                                            "102": {"art": "pavement", "pavement_type": 14, "soil_type": 2}}})
        f = pids_felder(s, K)["felder"]
        np.testing.assert_array_equal(f["pavement_type"], [[13, 14]])
        hilfe = mb.oberflaechen(K)["materialien"]
        for j, (typ, name, lam, kapazitaet, albedo, emis) in enumerate((
            (13, "tartan", .12, 2.12e6, .31, .91),
            (14, "kunstrasen", .42, .63e6, .08, .95),
        )):
            self.assertEqual(belag_unterbau(typ), ((lam, kapazitaet),) * 4)
            self.assertEqual((hilfe[name]["albedo"], hilfe[name]["emissivitaet"]), (albedo, emis))
            np.testing.assert_allclose(f["pavement_subsurface_pars"][0, :4, 0, j], lam)
            np.testing.assert_allclose(f["pavement_subsurface_pars"][1, :4, 0, j], kapazitaet)
            self.assertTrue(np.all(f["pavement_subsurface_pars"][:, 4:, 0, j] == FILL_F))

    def test_laubstreu_proxy_ist_bare_soil_mit_eigenen_optischen_angaben(self):
        # Quellcode 12 der Bodenkarte ist kein globaler Materialcode: Paketdefinition explizit binden.
        s = Standort("Streuprobe", 50, 8, 25832, 1000, 2000, 1,
                     np.zeros((1, 1)), np.array([[102]]), np.ones((1, 1), int), materialien={"boden": {
                         "102": {"name": "Laubstreu auf Lehm", "art": "vegetation", "vegetation_type": 1,
                                 "soil_type": 2, "albedo": .08, "emissivity": .94, "z0": .005}}})
        f = pids_felder(s, K)["felder"]
        self.assertEqual((int(f["vegetation_type"][0, 0]), int(f["soil_type"][0, 0])), (1, 2))
        from klimacheck_core.palm_treiber import V_EMIS, V_Z0
        self.assertAlmostEqual(float(f["albedo_pars"][0, 0, 0]), .08)
        self.assertAlmostEqual(float(f["vegetation_pars"][V_EMIS, 0, 0]), .94)
        self.assertAlmostEqual(float(f["vegetation_pars"][V_Z0, 0, 0]), .005)

    def test_bitumen_thermische_identitaet_bei_getrennten_optischen_belegen(self):
        for name in ("asphalt_bitumen_dark", "naeherung_graue_flachdachbahn", "naeherung_helle_flachdachbahn"):
            with self.subTest(material=name):
                ident = "material:" + name
                self.assertEqual(mb.wert(ident, "waermeleitfaehigkeit"), .23)
                rho, c = mb.wert(ident, "dichte"), mb.wert(ident, "spezifische_waermekapazitaet")
                self.assertEqual((rho, c), (1100., 1000.))
                self.assertEqual(mb.wert(ident, "volumetrische_waermekapazitaet"), rho * c)
                e = mb.eintraege()[ident]["eigenschaften"]
                for prop in ("waermeleitfaehigkeit", "dichte", "spezifische_waermekapazitaet"):
                    self.assertEqual({b["schluessel"] for b in e[prop]["belege"]}, {"ubakus_bitumen"})
                optik = "kotthaus2014" if name == "asphalt_bitumen_dark" else "palm_source25101"
                self.assertEqual({b["schluessel"] for b in e["albedo"]["belege"]}, {optik})
        self.assertEqual(mb.wert("material:asphalt_bitumen_dark", "albedo"), .07)
        self.assertEqual(mb.wert("material:naeherung_helle_flachdachbahn", "albedo"), .30)

    def test_pocock_vier_klassen_gegen_tabellenrechnung(self):
        # Bei h = 0,1 m ist log10(h) = -1; die übrigen Beispiele verwenden s = h + b/2.
        for klasse, hoehe, breite, soll in (
            ("gras", .1, None, 3.01), ("halbnatuerlich", .1, None, .98),
            ("hecke_alt", 2., 2., 8.53), ("hecke_neu", 1., 2., 5.22),
        ):
            with self.subTest(klasse=klasse):
                lai, drin = hecken.pocock_lai(klasse, hoehe, breite)
                self.assertTrue(drin)
                self.assertAlmostEqual(lai, soll)

    def test_hecken_vorzeichenbeispiel_ist_keine_extrapolation_im_modell(self):
        # Dokumentierter ungekappter Vorzeichencheck: 10,27 - 0,58 * 5,9 = 6,848.
        lai, drin = hecken.pocock_lai("hecke_alt", 4.1, 3.6)
        self.assertFalse(drin)
        self.assertAlmostEqual(lai, 7.08)  # Bereichsgrenze s = 5,5 m
        self.assertNotAlmostEqual(lai, 6.848)
        lai, drin = hecken.pocock_lai("hecke_neu", 1.9, 1.3)
        self.assertTrue(drin)
        self.assertAlmostEqual(lai, 5.957)

    def test_wdvs_putzanteil_am_stationaeren_widerstand(self):
        lagen = mb.eintraege()["aufbau:schule_buero_aussenwand_wdvs"]["schichten"]
        r = [l["dicke_m"] / mb.wert(l["material_ref"], "waermeleitfaehigkeit") for l in lagen]
        gesamt = .13 + sum(r) + .04
        self.assertAlmostEqual(gesamt, 3.6302813853)
        self.assertAlmostEqual(1 / gesamt, .2754607409)
        self.assertLess(r[0] / gesamt, .005)

    def test_gebaeuderauigkeit_nur_bei_expliziter_angabe_im_treiber(self):
        s = paket()
        s.materialien = copy.deepcopy(s.materialien)
        for material in s.materialien["gebaeude"].values():
            material.pop("z0")
        ohne = pids_felder(s, K)["felder"]
        self.assertNotIn("building_roughness_length", ohne)
        # PALM-Vorgabe im Original: 0,001 m in Parameter 18/36 aller sieben Typen.
        for typ in range(1, 8):
            for parameter in (18, 36):
                self.assertEqual(mb.quellwert(f"palm:gebaeudetyp:{typ}", f"building_pars[{parameter}]"), .001)
        s.materialien["gebaeude"]["1"]["z0"] = .001
        s.materialien["gebaeude"]["2"]["z0"] = .02
        mit = pids_felder(s, K)["felder"]["building_roughness_length"]
        np.testing.assert_allclose(mit[:2, -1, :2], .001)
        self.assertAlmostEqual(float(mit[2, -1, 0]), .001)
        self.assertAlmostEqual(float(mit[2, -1, 1]), .02)
        self.assertTrue(np.all(mit[:, :-1] == FILL_F))

    def test_neun_belegte_gattungs_lai(self):
        bibliothek = palm_baum.bibliothek()["gattungen"]
        soll = {"Tilia": 3.64, "Robinia": 3.84, "Acer": 3.03, "Prunus": 2.72,
                "Corylus": 3.05, "Carpinus": 2.70, "Fagus": 3.10, "Gleditsia": 1.42, "Quercus": 2.45}
        for gattung, lai in soll.items():
            self.assertEqual(bibliothek[gattung]["lai"], lai)
            self.assertIn("mosereischl2025", bibliothek[gattung]["quelle"])
        for gattung in ("Picea", "Juglans", "Salix", "Malus", "Populus"):
            self.assertNotIn("lai", bibliothek.get(gattung, {}))

    @unittest.skipUnless(palm_baum.verfuegbar(), "palm_csd fehlt")
    def test_bibliotheks_lai_ist_fest_und_massnahme_hat_vorrang(self):
        for bhd in (.2, .5):
            w, h = palm_baum.aufgeloest({"gattung": "Tilia", "stammdurchmesser": bhd})
            self.assertEqual((w["stammdurchmesser"], w["lai"]), (bhd, 3.64))
            self.assertIn("mosereischl2025", h["lai"])
        w, h = palm_baum.aufgeloest({"gattung": "Tilia", "lai": 2.1})
        self.assertEqual(w["lai"], 2.1)
        self.assertEqual(h["lai"], "Maßnahme")


if __name__ == "__main__":
    unittest.main()
