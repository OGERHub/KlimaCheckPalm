"""Prüfbefunde Teil 2 (creu 28.12.2026): Laub über Dächern (B1), Kronenformen (B2), Gründach (B3), überlappende
PALM-Bäume (B4), geänderte Hecken (B6), Heckenhöhe (B7), Startfeuchte (B10), Fensteroptik (B20)."""
import hashlib
import sys
import unittest
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import boden, palm_baum  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_core.palm_treiber import FILL_F, pids_felder  # noqa: E402
from klimacheck_core.standort import Baum, Standort, lade_katalog  # noqa: E402
from klimacheck_core.szenario import anwenden  # noqa: E402

K = lade_katalog()
MIT_CSD = (palm_baum.PALM_CSD / "palm_csd" / "vegetation.py").exists()


def mini(dach=8.0):
    ny, nx = 6, 8
    geb = np.zeros((ny, nx)); geb[0:2, 0:3] = dach                     # Zeilen 0–1 = Norden
    bc = np.full((ny, nx), 4); bc[geb > 0] = 0
    return Standort("mini", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, bc, np.full((ny, nx), 2))


def leer(a):
    return np.where(a == FILL_F, 0.0, a)


class LaubUeberDach(unittest.TestCase):
    """B1: PALM zählt LAD ab Oberkante Topografie einschließlich Gebäude."""

    def test_beispiel_dach_8_m(self):
        s = replace(mini(), baeume=[Baum(1001.5, 2005.5, 12.0, 8.0, 0.6, "mittel")])
        erg = pids_felder(s, K)
        lad = leer(erg["felder"]["lad"])
        # Zelle Zeile 0, Spalte 1 (Karte) = PALM-Zeile 5: Laub 8,5 bis 11,5 m über Grund -> 0,5 bis 3,5 m
        self.assertEqual(np.flatnonzero(lad[:, 5, 1] > 0).tolist(), [1, 2, 3, 4])
        np.testing.assert_allclose(erg["felder"]["zlad"][1:5], [0.5, 1.5, 2.5, 3.5])
        self.assertEqual(lad[0].max(), 0.0)                              # unterste Ebene bleibt leer
        self.assertEqual(erg["bericht"]["laub_ueber_dach_zellen"], 1)

    def test_rundung_wie_palm_mit_gelaende(self):
        from klimacheck_core.palm_treiber import gebaeude_schichten
        t = np.array([[0.0, 1.4, 0.3]]); h = np.array([[8.0, 8.0, 0.0]]); bid = np.array([[1, 1, 0]])
        # oro_max 1,4 -> zw 1,0; Dach bei zu(k) <= 9,0 -> 9 Zellen; Gelände 0 -> 0, Gelände 1,4 -> 1 Zelle
        np.testing.assert_array_equal(gebaeude_schichten(t, h, bid, 1.0), [[9, 8, 0]])
        np.testing.assert_array_equal(gebaeude_schichten(np.zeros((1, 1)), np.array([[7.5]]), np.array([[1]]), 1.0), [[8]])
        np.testing.assert_array_equal(gebaeude_schichten(np.zeros((1, 1)), np.array([[7.4]]), np.array([[1]]), 2.0), [[4]])


@unittest.skipUnless(MIT_CSD, "palm_csd fehlt (KC_PALM_CSD)")
class Kronenformen(unittest.TestCase):
    """B2: Formen 2 bis 6 enden an der gerechneten Höhe, Form 1 unverändert."""

    def baum(self, form, dz, hoehe=10.0):
        p = {"gattung": "Tilia", "x": 10.5, "y": 10.5, "hoehe": hoehe, "kronendurchmesser": 6.0,
             "stammdurchmesser": 0.4, "lai": 3.0, "form": form}
        return palm_baum.lad_bad([p], 21, 21, dz, 1.0, 0.0, 0.0)

    def csd(self, form, dz, hoehe):
        import numpy.ma as ma
        veg = palm_baum._vegetation()
        gen = veg.CanopyGenerator(dz=dz, pixel_size=1.0)
        t = gen.generate_tree(i=10, j=10, type=palm_baum._typ("Tilia"), shape=form, height=hoehe, lai=3.0,
                              crown_diameter=6.0, trunk_diameter=0.4)
        n = int(t.height / dz) + 2
        felder = [ma.masked_all((n, 21, 21)) for _ in range(2)] + [ma.masked_all((n, 21, 21), dtype=int)] * 2
        gen.add_tree_to_3d_fields(t, *felder)
        return ma.filled(felder[0], 0.0), ma.filled(felder[1], 0.0)

    def test_oberkante_unterkante_stamm_und_lai(self):
        for dz in (1.0, 2.0):
            for form in (2, 3, 4, 5, 6):
                with self.subTest(dz=dz, form=form):
                    lad, bad, _, ber = self.baum(form, dz)
                    k = np.flatnonzero(lad.sum(axis=(1, 2)) > 0)
                    self.assertEqual(k.max() * dz, 10.0)                    # Oberkante der obersten Schicht = Höhe
                    self.assertEqual((k.min() - 1) * dz, 4.0)               # Kronenunterkante 10 − 6 m
                    l_alt, _ = self.csd(form, dz, 10.0)
                    self.assertAlmostEqual(float(lad.sum()), float(l_alt.sum()), places=4)  # LAI unverändert
                    stamm = np.flatnonzero(np.isclose(bad[:, 10, 10], bad[1, 10, 10]))
                    z = np.r_[0.0, (np.arange(1, len(bad)) - 0.5) * dz]
                    self.assertEqual(stamm.max(), np.flatnonzero(z <= 7.0 + 1e-9).max())   # Stamm bis Kronenmitte 7 m
                    self.assertEqual(ber[0]["werte"]["hoehe"], 10.0)
                    self.assertEqual(ber[0]["hoehe_gerechnet"], 10.0)

    def test_rundung_und_form_1(self):
        lad, _, _, ber = self.baum(3, 2.0, hoehe=9.4)
        self.assertEqual(ber[0]["hoehe_gerechnet"], 10.0)                    # 4,7 Schichten -> 5
        self.assertEqual(ber[0]["werte"]["hoehe"], 9.4)
        lad, bad, _, ber = self.baum(1, 1.0, hoehe=9.4)
        l_alt, b_alt = self.csd(1, 1.0, 9.4)
        np.testing.assert_array_equal(lad, l_alt[:len(lad)].astype(np.float32))
        np.testing.assert_array_equal(bad, b_alt[:len(bad)].astype(np.float32))
        self.assertEqual(ber[0]["hoehe_gerechnet"], 9.4)


@unittest.skipUnless(MIT_CSD, "palm_csd fehlt (KC_PALM_CSD)")
class UeberlappendeBaeume(unittest.TestCase):
    """B4: LAD und BAD zellweise als Maximum, Reihenfolge ohne Wirkung."""

    def test_maximum_und_reihenfolge(self):
        a = {"gattung": "Tilia", "x": 10.5, "y": 10.5, "hoehe": 10.0, "kronendurchmesser": 6.0, "lai": 3.0, "form": 1}
        b = {"gattung": "Tilia", "x": 12.5, "y": 10.5, "hoehe": 12.0, "kronendurchmesser": 6.0, "lai": 1.0, "form": 1}
        ab = palm_baum.lad_bad([a, b], 21, 21, 1.0, 1.0, 0.0, 0.0)
        ba = palm_baum.lad_bad([b, a], 21, 21, 1.0, 1.0, 0.0, 0.0)
        la = palm_baum.lad_bad([a], 21, 21, 1.0, 1.0, 0.0, 0.0)
        lb = palm_baum.lad_bad([b], 21, 21, 1.0, 1.0, 0.0, 0.0)
        np.testing.assert_array_equal(ab[0], ba[0]); np.testing.assert_array_equal(ab[1], ba[1])
        n = len(ab[0])
        pad = lambda x: np.pad(x, ((0, n - len(x)), (0, 0), (0, 0)))
        np.testing.assert_array_equal(ab[0], np.maximum(pad(la[0]), pad(lb[0])))
        np.testing.assert_array_equal(ab[1], np.maximum(pad(la[1]), pad(lb[1])))


class Gruendach(unittest.TestCase):
    """B3: nur extensive Dächer ohne Fassadengrün -> Index 1 = 2 für alle Gebäudezellen."""

    def test_nur_extensiv(self):
        s, _ = anwenden(mini(), [{"typ": "dachgruen", "anteil": 0.8, "art": "extensiv",
                                  "rechteck": [1002, 2004, 1003, 2006]}], K)
        erg = pids_felder(s, K)
        gen = erg["felder"]["building_general_pars"][1]
        geb = erg["felder"]["buildings_2d"] != FILL_F
        self.assertTrue(np.all(gen[geb] == 2))
        self.assertNotIn("gruendach_bodenwerte", erg["bericht"])

    def test_mit_fassadengruen_wie_bisher_mit_hinweis(self):
        s, _ = anwenden(mini(), [
            {"typ": "fassadengruen", "anteil": 0.4, "geschoss": "beide", "rechteck": [1000, 2004, 1002, 2006]},
            {"typ": "dachgruen", "anteil": 0.8, "art": "extensiv", "rechteck": [1002, 2004, 1003, 2006]}], K)
        erg = pids_felder(s, K)
        gen = erg["felder"]["building_general_pars"][1]
        self.assertEqual(int((gen == 2).sum()), 2)                         # nur die Gründachzellen
        self.assertEqual(erg["bericht"]["gruendach_bodenwerte"], "erste_flaeche")


def hecken_standort(veg_lad=True):
    s = mini()
    vt = np.zeros(s.form, int); vh = np.zeros(s.form)
    vt[4, 0:6] = 2; vh[4, 0:6] = 1.5                                     # Hecke Zeile 4, Spalten 0–5
    return replace(s, veg_typ=vt, veg_hoehe=vh, veg_lad=np.where(vt == 2, 3.3, 0.0) if veg_lad else None)


class GeaenderteHecke(unittest.TestCase):
    """B6: neue und geänderte Heckenzellen nach Pocock et al. (2010), Klasse hecke_neu."""

    def test_neu_geaendert_entfernt_unveraendert(self):
        from klimacheck_core import hecken
        s = hecken_standort()
        # Zeile 4 liegt bei y 2001–2002; Spalten 0–1 höher, Spalte 5 entfernt, Zeile 5 Spalten 0–3 neu
        neu, b = anwenden(s, [
            {"typ": "vegetation_zellen", "art": "hecke", "hoehe": 2.5, "rechteck": [1000, 2001, 1002, 2002]},
            {"typ": "vegetation_zellen", "art": "keine", "rechteck": [1005, 2001, 1006, 2002]},
            {"typ": "vegetation_zellen", "art": "hecke", "hoehe": 1.0, "rechteck": [1000, 2000, 1004, 2001]}], K)
        maske = (neu.veg_typ == 2) & (neu.veg_hoehe > 0)
        erwartet, _ = hecken.hecken_lad(maske, np.where(maske, neu.veg_hoehe, 0.0), 1.0, "hecke_neu")
        geaendert = np.zeros(s.form, bool); geaendert[4, 0:2] = True; geaendert[5, 0:4] = True
        np.testing.assert_allclose(neu.veg_lad[geaendert], erwartet[geaendert])
        np.testing.assert_allclose(neu.veg_lad[4, 2:5], 3.3)               # unverändert
        self.assertEqual(float(neu.veg_lad[4, 5]), 0.0)                     # entfernt
        self.assertEqual(b["hecken_lad"]["zellen"], 6)
        self.assertEqual(b["hecken_lad"]["klasse"], "hecke_neu")
        self.assertIn("ausserhalb_messbereich", b["hecken_lad"])

    def test_paket_ohne_veg_lad_unveraendert(self):
        neu, b = anwenden(hecken_standort(False), [
            {"typ": "vegetation_zellen", "art": "hecke", "hoehe": 2.5, "rechteck": [1000, 2001, 1002, 2002]}], K)
        self.assertIsNone(neu.veg_lad)
        self.assertNotIn("hecken_lad", b)


class Heckenhoehe(unittest.TestCase):
    """B7: Hecken mit eigenem veg_lad behalten den Blattflächenindex."""

    def test_eine_schicht_lad_mal_hoehe(self):
        s = hecken_standort()
        s.veg_hoehe[4, 0:6] = 1.4
        erg = pids_felder(s, K)
        lad = leer(erg["felder"]["lad"])[:, 1, 0]                           # Kartenzeile 4 = PALM-Zeile 1
        self.assertEqual(np.flatnonzero(lad[1:] > 0).tolist(), [0])          # eine Schicht
        self.assertAlmostEqual(float(lad[1]), 3.3 * 1.4, places=5)
        self.assertEqual(erg["bericht"]["hecken_hoehen"], [{"hoehe_m": 1.4, "hoehe_gerechnet_m": 1.0, "zellen": 6}])

    def test_zu_niedrig_eine_schicht(self):
        s = hecken_standort(); s.veg_hoehe[4, 0:6] = 0.4
        lad = leer(pids_felder(s, K)["felder"]["lad"])[:, 1, 0]
        self.assertAlmostEqual(float(lad[1]), 3.3 * 0.4, places=5)

    def test_ohne_veg_lad_unveraendert(self):
        s = hecken_standort(False); s.veg_hoehe[4, 0:6] = 1.4
        lad = leer(pids_felder(s, K)["felder"]["lad"])[:, 1, 0]
        self.assertAlmostEqual(float(lad[1]), 2.0, places=5)


class Startfeuchte(unittest.TestCase):
    """B10: Startfeuchte wie PALM auf die Sättigung begrenzt."""

    def test_begrenzt_auf_saettigung(self):
        t = datetime(2026, 6, 30, 23, 30)
        a = boden.anfangszustand(t, (1, {1: 1}), [0.5] * 8, None, True)
        b = boden.anfangszustand(t, (1, {1: 1}), [0.403] * 8, None, True)
        self.assertEqual(a["feuchte_m3m3"], [0.5] * 8)
        self.assertEqual(a["feuchte_gerechnet_m3m3"], [0.403] * 8)
        self.assertTrue(a["feuchte_begrenzt"])
        self.assertEqual(a["feuchte_saettigung_m3m3"], 0.403)
        for k in a:
            if k not in ("feuchte_m3m3", "feuchte_begrenzt"):
                self.assertEqual(a[k], b[k], k)
        self.assertFalse(b["feuchte_begrenzt"])


class Fensteroptik(unittest.TestCase):
    """B20: Durchlass > 0 und wirksame Albedo + Durchlass <= 1."""

    def standort(self, typ):
        s = mini()
        wand = {"schichten": [{"dicke": 0.1, "lambda": 0.8, "rho_c": 1.5e6}] * 4, "albedo": 0.43,
                "emissivity": 0.9, "fenster": 0.2}
        w = np.where(s.gebaeude_hoehe > 0, 1, 0)
        return replace(s, materialien={"gebaeude": {"1": wand}}, wand_code=w,
                       gebaeude_typ=np.where(s.gebaeude_hoehe > 0, typ, 0))

    def test_gebaeudetyp_ohne_durchlass(self):
        with self.assertRaises(Meldung) as m:
            pids_felder(self.standort(5), K)                                  # 0,43 + 0,65 = 1,08
        self.assertEqual(m.exception.code, "msg.case_build.window_optics_invalid")
        self.assertEqual(m.exception.params["transmissivity"], 0.65)
        self.assertEqual(m.exception.params["albedo"], 0.43)
        pids_felder(self.standort(3), K)                                      # 0,43 + 0,57 = 1,00 zulässig

    def test_angegebener_durchlass_und_palm_fenster(self):
        s = self.standort(3)
        s.materialien["gebaeude"]["1"]["transmissivitaet"] = 0.6
        with self.assertRaises(Meldung):
            pids_felder(s, K)
        s.materialien["gebaeude"]["1"]["fenster_palm_vorgabe"] = True
        pids_felder(s, K)
        s.materialien["gebaeude"]["1"].pop("fenster_palm_vorgabe")
        s.materialien["gebaeude"]["1"]["fenster"] = 0.0
        pids_felder(s, K)

    def test_speichern_nur_mit_durchlass(self):
        from klimacheck_core.palm_treiber import fenster_satz_befund
        sz = {"albedo": 0.43, "fenster": 0.2}
        self.assertIsNone(fenster_satz_befund(sz))
        self.assertIsNotNone(fenster_satz_befund(dict(sz, transmissivitaet=0.6)))
        self.assertIsNone(fenster_satz_befund(dict(sz, transmissivitaet=0.57)))
        self.assertIsNotNone(fenster_satz_befund(dict(sz, transmissivitaet=0.0)))
        self.assertIsNone(fenster_satz_befund(dict(sz, transmissivitaet=0.6, fenster_palm_vorgabe=True)))
        self.assertIsNotNone(fenster_satz_befund(dict(sz, transmissivitaet=0.6, fenster_albedo=0.43)))


# Prüfsumme aller Static-Driver-Felder für einen Standort ohne Laub über Dächern, mit PALM-Baum Form 1, ohne
# Überlappung, Gründach und Hecke, mit Hang; am Stand 67fa42a erzeugt (vor Teil 2)
PRUEFSUMME_7744B03 = "a00e8633e870eb40a50645f013c04d9f1aeec128a1703be7c3a308feeeffeca8"


def unveraendert_standort():
    s = mini()
    g = np.tile(np.linspace(0.0, 2.1, s.form[1]), (s.form[0], 1))
    return replace(s, gelaende=g, baeume=[Baum(1006.5, 2001.5, 9.0, 4.0, 1.5, "dicht")],
                   pflanzen=[{"gattung": "Tilia", "x": 1003.5, "y": 2002.5, "hoehe": 7.0, "kronendurchmesser": 3.0,
                              "lai": 2.0, "form": 1}])


def pruefsumme(erg):
    h = hashlib.sha256()
    for k in sorted(erg["felder"]):
        a = np.ascontiguousarray(np.asarray(erg["felder"][k]))
        h.update(k.encode()); h.update(str(a.dtype).encode()); h.update(str(a.shape).encode()); h.update(a.tobytes())
    return h.hexdigest()


@unittest.skipUnless(MIT_CSD, "palm_csd fehlt (KC_PALM_CSD)")
class TreiberUnveraendert(unittest.TestCase):
    def test_felder_wie_vor_teil_2(self):
        self.assertEqual(pruefsumme(pids_felder(unveraendert_standort(), K)), PRUEFSUMME_7744B03)


if __name__ == "__main__":
    unittest.main()
