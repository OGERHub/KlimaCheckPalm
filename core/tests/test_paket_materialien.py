"""Paket-eigene Materialsätze, Gebäudeschichten, Drehung und Bestands-LAD (Treiberfelder)."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_baum  # noqa: E402
from klimacheck_core.palm_treiber import ALBEDO_TYP, FILL_F, FILL_I4, albedo_typ, belag_unterbau, pids_felder  # noqa: E402
from klimacheck_core.standort import Standort, lade_katalog, modell_zu_welt, pruefe, welt_zu_modell  # noqa: E402

K = lade_katalog()
BODEN = {"alpha_vangenuchten": 3.83, "l_vangenuchten": 1.25, "n_vangenuchten": 1.38, "hydraulic_conductivity": 6.94e-6,
         "saturation_moisture": 0.403, "field_capacity": 0.244, "wilting_point": 0.059, "residual_moisture": 0.025}
MAT = {"boden": {"101": {"art": "pavement", "albedo": 0.31, "emissivity": 0.91, "z0": 0.01,
                         "schichten": [{"art": "pavement", "lambda_h": 0.12, "rho_c": 2.12e6}] * 3
                         + [dict(art="soil", **BODEN)] * 5},
                 "102": {"art": "vegetation", "vegetation_type": 3, "lai": 2.0,
                         "schichten": [dict(art="soil", **BODEN)] * 8}},
       "gebaeude": {"1": {"schichten": [{"dicke": 0.15, "lambda": 0.4, "rho_c": 1.35e6}] * 2
                          + [{"dicke": 0.075, "lambda": 0.4, "rho_c": 1.35e6}] * 2,
                          "albedo": 0.4, "emissivity": 0.9, "z0": 0.02},
                    "2": {"schichten": [{"dicke": 0.01, "lambda": 1.0, "rho_c": 1.875e6}] * 2
                          + [{"dicke": 0.005, "lambda": 1.0, "rho_c": 1.875e6}] * 2,
                          "albedo": 0.05, "emissivity": 0.9, "z0": 0.02, "fenster": 1.0, "transmissivitaet": 0.9}}}


def paket(drehung=0.0):
    ny, nx = 4, 5
    geb = np.zeros((ny, nx)); geb[0, 0:2] = 6.0                  # Zeile 0 = Norden
    boden = np.full((ny, nx), 101); boden[:, 3:] = 102; boden[geb > 0] = 0
    w = np.zeros((ny, nx), int); w[geb > 0] = 1
    d = np.zeros((ny, nx), int); d[0, 0] = 1; d[0, 1] = 2            # zweite Zelle: Glasdach
    return Standort("p", 50.0, 8.0, 32632, 1000.0, 2000.0, 1.0, geb, boden, np.full((ny, nx), 2),
                    materialien=MAT, wand_code=w, dach_code=d, drehung_grad=drehung)


STAHL = {"schichten": [{"dicke": 0.01, "lambda": 45.0, "rho_c": 3.744e6}] * 4, "albedo": 0.7, "emissivity": 0.1,
         "z0": 0.02, "name": "Stahl"}


DAEMM = {"schichten": [{"dicke": 0.01, "lambda": 0.23, "rho_c": 1.1e6}, {"dicke": 0.1, "lambda": 0.036, "rho_c": 1.176e5}]
         + [{"dicke": 0.06, "lambda": 0.21, "rho_c": 6e5}] * 2, "albedo": 0.4, "emissivity": 0.94, "z0": 0.02,
         "name": "Flachdach gedämmt"}


class Gruendach(unittest.TestCase):
    def test_gedaemmt_vor_haeufig(self):
        mat = {"boden": MAT["boden"], "gebaeude": dict(MAT["gebaeude"], **{"3": STAHL, "4": DAEMM})}
        s = paket(); s.materialien = mat
        s.gebaeude_hoehe[1, 0:3] = 6.0; s.boden_code[1, 0:3] = 0; s.wand_code[1, 0:3] = 1
        s.dach_code[0, 1] = 3; s.dach_code[1, 0] = 4                # Satz 1 häufiger, Satz 4 gedämmt
        s.dach_code[1, 1:3] = 1
        s.gruen_dach = np.zeros(s.form); s.gruen_dach[0, 1] = 1.0
        b = pids_felder(s, K)["bericht"]["paket_materialien"]["gruendach_unterbau"]
        self.assertEqual(b[0]["ersatz"], "4")

    def test_metalldach_unter_gruen_ersetzt(self):
        mat = {"boden": MAT["boden"], "gebaeude": dict(MAT["gebaeude"], **{"3": STAHL})}
        s = paket(); s.materialien = mat
        s.dach_code[0, 1] = 3                                        # zweite Zelle: Stahldach
        s.gruen_dach = np.zeros(s.form); s.gruen_dach[0, 1] = 1.0
        erg = pids_felder(s, K)
        b = erg["bericht"]["paket_materialien"]["gruendach_unterbau"]
        self.assertEqual([(x["satz"], x["zellen"], x["ersatz"]) for x in b], [("3", 1, "1")])
        th = erg["felder"]["building_thickness"][2, :, -1, :]
        self.assertTrue(np.allclose(th[:, 1], [0.15, 0.15, 0.075, 0.075]))  # Gründach: Satz 1 statt Stahl
        lam = erg["felder"]["building_heat_conductivity"][2, :, -1, :]
        self.assertTrue(np.allclose(lam[:, 1], 0.4))

    def test_ohne_gruen_unveraendert(self):
        mat = {"boden": MAT["boden"], "gebaeude": dict(MAT["gebaeude"], **{"3": STAHL})}
        s = paket(); s.materialien = mat; s.dach_code[0, 1] = 3
        erg = pids_felder(s, K)
        self.assertEqual(erg["bericht"]["paket_materialien"]["gruendach_unterbau"], [])
        self.assertTrue(np.allclose(erg["felder"]["building_heat_conductivity"][2, :, -1, 1], 45.0))


class Materialien(unittest.TestCase):
    def test_pruefung_kennt_paketcodes(self):
        self.assertEqual(pruefe(paket(), K), [])
        s = paket(); s.dach_code[0, 1] = 7
        self.assertTrue(any("ohne Gebäudesatz" in x for x in pruefe(s, K)))

    def test_belag_schichten_und_boden_darunter(self):
        f = pids_felder(paket(), K)["felder"]
        ps, sp = f["pavement_subsurface_pars"], f["soil_pars"]     # PALM-Orientierung: y = 0 Süden
        self.assertEqual(int(f["pavement_type"][0, 0]), 1)
        self.assertTrue(np.allclose(ps[0, :3, 0, 0], 0.12) and np.all(ps[0, 3:, 0, 0] == FILL_F))
        self.assertTrue(np.all(sp[5, :3, 0, 0] == FILL_F) and np.allclose(sp[5, 3:, 0, 0], 0.244))
        self.assertAlmostEqual(float(f["albedo_pars"][0, 0, 0]), 0.31, 6)
        self.assertEqual(int(f["vegetation_type"][0, 4]), 3)
        self.assertAlmostEqual(float(f["vegetation_pars"][1, 0, 4]), 2.0, 6)
        self.assertTrue(np.allclose(f["surface_fraction"].sum(axis=0)[f["building_id"] < 0], 1.0))

    def test_katalogbelag_neben_paketsaetzen_bekommt_palm_unterbau(self):
        # Maßnahme „Belag“ auf einem Paket: Katalogcode 1 (pflaster_standard, pavement_type 5) ohne eigene
        # Schichten. Ohne Ergänzung blieben dort alle Schichten Füllwert -> PALM lambda_h = 0 -> SIGFPE.
        s = paket(); s.boden_code[3, 2] = 1                            # Zeile 3 = Süden -> PALM y = 0
        r = pids_felder(s, K)
        ps, f = r["felder"]["pavement_subsurface_pars"], r["felder"]
        self.assertEqual(int(f["pavement_type"][0, 2]), 5)
        soll = np.array(belag_unterbau(5))                             # PALM-Vorgabe, 7 Schichten
        self.assertEqual(len(soll), 7)
        self.assertTrue(np.allclose(ps[0, :7, 0, 2], soll[:, 0]) and np.allclose(ps[1, :7, 0, 2], soll[:, 1]))
        self.assertEqual(float(ps[0, 7, 0, 2]), FILL_F)
        self.assertAlmostEqual(float(ps[0, 0, 0, 2]), 2.19, 6)
        self.assertTrue(np.allclose(ps[0, :3, 0, 0], 0.12) and np.all(ps[0, 3:, 0, 0] == FILL_F))  # Paketsatz unverändert
        self.assertEqual(r["bericht"]["belag_unterbau_ergaenzt"], 1)
        belag = f["pavement_type"] > 0                                  # keine Belagzelle ganz ohne Schichten
        self.assertFalse(np.any(np.all(ps[0] == FILL_F, axis=0) & belag))

    def test_gebaeude_schichten_und_glasdach(self):
        f = pids_felder(paket(), K)["felder"]
        y = -1                                                     # Norden = oberste Zeile in PALM
        self.assertTrue(np.allclose(f["building_thickness"][0, :, y, 0], [0.15, 0.15, 0.075, 0.075]))
        bf = f["building_fraction"][:, y, :]
        self.assertAlmostEqual(float(bf[2, 0] + bf[5, 0]), 1.0, 6)  # Dach Ziegel: Wand 1, Fenster 0
        self.assertEqual((float(bf[2, 1]), float(bf[5, 1])), (0.0, 1.0))  # Glasdach
        self.assertAlmostEqual(float(f["building_transmissivity"][2, y, 1]), 0.9, 6)
        self.assertEqual(int(f["building_albedo_type"][2, y, 0]), albedo_typ(0.4)[0])

    def test_fensteranteil_mit_eigenen_schichten(self):
        s = paket()
        glas = [{"dicke": 0.01, "lambda": 1.0, "rho_c": 1.875e6}] * 2 + [{"dicke": 0.005, "lambda": 1.0, "rho_c": 1.875e6}] * 2
        s.materialien = dict(MAT, gebaeude=dict(MAT["gebaeude"], **{"3": dict(MAT["gebaeude"]["1"], fenster=0.2,
                             fenster_schichten=glas, fenster_albedo=0.05, fenster_emissivity=0.84, transmissivitaet=0.9)}))
        s.wand_code[s.wand_code == 1] = 3
        f = pids_felder(s, K)["felder"]
        y = -1
        bf = f["building_fraction"][:, y, 0]
        self.assertTrue(np.allclose([bf[0], bf[3], bf[1], bf[4]], [0.8, 0.2, 0.8, 0.2]))   # Wand/Fenster EG und OG
        self.assertTrue(np.allclose(f["building_thickness"][3, :, y, 0], [0.01, 0.01, 0.005, 0.005]))
        self.assertTrue(np.allclose(f["building_thickness"][0, :, y, 0], [0.15, 0.15, 0.075, 0.075]))
        self.assertAlmostEqual(float(f["building_emissivity"][3, y, 0]), 0.84, 6)
        self.assertEqual(int(f["building_albedo_type"][3, y, 0]), albedo_typ(0.05)[0])
        self.assertAlmostEqual(float(f["building_transmissivity"][0, y, 0]), 0.9, 6)

    def test_fenster_palm_vorgabe_laesst_fensterfelder_leer(self):
        s = paket()
        s.materialien = dict(MAT, gebaeude=dict(MAT["gebaeude"], **{"3": dict(MAT["gebaeude"]["1"], fenster=0.2,
                             fenster_palm_vorgabe=True)}))
        s.wand_code[s.wand_code == 1] = 3
        f = pids_felder(s, K)["felder"]
        y = -1
        bf = f["building_fraction"][:, y, 0]
        self.assertTrue(np.allclose([bf[0], bf[3], bf[1], bf[4]], [0.8, 0.2, 0.8, 0.2]))
        for ti in (3, 4):                     # Fenster EG und OG: Füllwert, PALM nimmt den building_type
            self.assertTrue(np.all(f["building_thickness"][ti, :, y, 0] == FILL_F))
            self.assertTrue(np.all(f["building_heat_conductivity"][ti, :, y, 0] == FILL_F))
            self.assertEqual(float(f["building_emissivity"][ti, y, 0]), FILL_F)
            self.assertEqual(int(f["building_albedo_type"][ti, y, 0]), FILL_I4)
        self.assertEqual(float(f["building_transmissivity"][0, y, 0]), FILL_F)
        self.assertTrue(np.allclose(f["building_thickness"][0, :, y, 0], [0.15, 0.15, 0.075, 0.075]))

    def test_begruenung_behaelt_typfenster_ohne_eigenen_satz(self):
        """Ein eigener Gebäudesatz an einer Zelle ändert den Fensteranteil anderer Gebäude nicht
        (Prüfbericht 14.11.2026, E1): Typ 2 behält 0,25 Fenster, Wand = 1 − Fenster − Grün."""
        import types
        from klimacheck_core.palm_treiber import I_FENSTER, I_WAND, begruenung
        s = types.SimpleNamespace(form=(1, 2), gruen_eg=np.array([[0.0, 0.2]]), gruen_og=None, gruen_dach=None)
        typ = np.array([[2, 2]])
        ohne = begruenung(s, typ, None)[0]["building_fraction"]
        fen = {i: np.full((1, 2), np.nan) for i in range(3)}
        fen[0][0, 0] = 0.3                                   # eigener Satz nur an Zelle 0
        mit = begruenung(s, typ, fen)[0]["building_fraction"]
        for bf in (ohne, mit):
            self.assertAlmostEqual(float(bf[I_FENSTER[0]][0, 1]), 0.25, 6)
            self.assertAlmostEqual(float(bf[I_WAND[0]][0, 1]), 0.55, 6)

    def test_puffer_und_ausschnitt_bei_drehung(self):
        from klimacheck_core.domain import ausschneiden, mit_puffer
        s = paket(drehung=74.23)
        s.veg_lai = np.zeros(s.form); s.veg_lad = np.zeros(s.form)
        ny, nx = s.form
        def mitte(st, r, c):                                        # Weltlage der Zellmitte (Zeile r, Spalte c)
            return np.array(modell_zu_welt(st, (c + 0.5) * st.zelle, (st.form[0] - r - 0.5) * st.zelle))
        p, kern, info = mit_puffer(s, 30.0, 3.0, 6.0, 2.0, 102)
        n = info["zellen"]
        self.assertEqual(pruefe(p, K), [])
        for name in ("wand_code", "dach_code", "veg_lad", "veg_lai"):
            self.assertEqual(getattr(p, name).shape, p.form)
        for r, c in ((0, 0), (ny - 1, nx - 1), (0, 1)):              # gleiche Zelle, gleiche Weltlage
            np.testing.assert_allclose(mitte(p, r + n["nord"], c + n["west"]), mitte(s, r, c), atol=1e-6)
        self.assertEqual(p.wand_code[n["nord"], n["west"]], s.wand_code[0, 0])
        a = ausschneiden(p, n["nord"], n["nord"] + ny, n["west"], n["west"] + nx)   # zurück auf den Kern
        np.testing.assert_allclose((a.x0, a.y0), (s.x0, s.y0), atol=1e-6)
        np.testing.assert_array_equal(a.dach_code, s.dach_code)
        a2 = ausschneiden(s, 1, ny, 2, nx)
        np.testing.assert_allclose(mitte(a2, 0, 0), mitte(s, 1, 2), atol=1e-6)

    def test_massnahme_trifft_gedrehte_zelle(self):
        from klimacheck_core.szenario import anwenden
        s = paket(drehung=74.23)
        x, y = modell_zu_welt(s, 3.5, 1.5)                         # Mitte Zeile 2, Spalte 3 (ny = 4)
        a, _ = anwenden(s, [{"typ": "belag", "material": "sand", "kreis": [float(x), float(y), 0.4]}], K)
        self.assertEqual(int((a.boden_code != s.boden_code).sum()), 1)
        self.assertNotEqual(a.boden_code[2, 3], s.boden_code[2, 3])
        ecken = [list(map(float, modell_zu_welt(s, u, v))) for u, v in ((3, 0), (5, 0), (5, 2), (3, 2))]
        b, _ = anwenden(s, [{"typ": "belag", "material": "sand", "viereck": ecken}], K)
        self.assertEqual(int((b.boden_code != s.boden_code).sum()), 4)   # Zeilen 2–3, Spalten 3–4

    def test_albedo_typ_naechster(self):
        t, a = albedo_typ(0.4)
        self.assertEqual(a, min(ALBEDO_TYP.values(), key=lambda v: abs(v - 0.4)))

    def test_drehung_hin_und_zurueck(self):
        s = paket(30.0)
        x, y = modell_zu_welt(s, 3.0, 4.0)
        u, v = welt_zu_modell(s, x, y)
        self.assertAlmostEqual(float(u), 3.0, 9); self.assertAlmostEqual(float(v), 4.0, 9)
        s = paket(90.0)                                            # Modellnord 90° im Uhrzeigersinn = Ost
        x, y = modell_zu_welt(s, 0.0, 1.0)
        self.assertAlmostEqual(float(x) - s.x0, 1.0, 9); self.assertAlmostEqual(float(y) - s.y0, 0.0, 9)


@unittest.skipUnless(palm_baum.verfuegbar(), "palm_csd nicht verfügbar")
class Bestand(unittest.TestCase):
    def test_lai_bleibt_erhalten(self):
        h = np.array([[20.0, 10.0, 0.0]]); lai = np.array([[6.9, 5.7, 0.0]])
        lad = palm_baum.lad_flaeche(h, lai, 2.0, 2.0)
        self.assertTrue(np.allclose(lad.sum(axis=0)[0, :2] * 2.0, [6.9, 5.7], rtol=1e-4))
        self.assertEqual(float(lad[:, 0, 2].sum()), 0.0)


class Paketvertrag(unittest.TestCase):
    """Aktueller Dateivertrag: optionale Geometrie, Basistypen und Gebietszuschnitt."""

    def klein(self):
        h = np.zeros((4, 5)); h[0, 0] = 6
        b = np.full(h.shape, 3); b[h > 0] = 0
        return Standort("Paketvertrag", 50, 8, 25832, 1000, 2000, 1, h, b, np.ones(h.shape, int))

    def test_minimalpaket_ohne_geopackages_speichern_laden_und_treiber(self):
        import tempfile
        from klimacheck_core.standort import lade_paket, schreibe_paket
        s = self.klein()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "paket"
            schreibe_paket(s, p)
            self.assertEqual({f.name for f in p.iterdir()},
                             {"paket.json", "gebaeude_hoehe_m.tif", "boden_code.tif", "herkunft.tif"})
            neu = lade_paket(p)
            self.assertEqual(neu.baeume, [])
            np.testing.assert_array_equal(neu.gebaeude_hoehe, s.gebaeude_hoehe)
            vorher, nachher = (pids_felder(ort, K)["felder"] for ort in (s, neu))
            self.assertEqual(set(vorher), set(nachher))
            for name, a in vorher.items():
                np.testing.assert_array_equal(nachher[name], a, err_msg=name)

    def test_bodensatz_ohne_eigene_schichten_verwendet_palm_vorgabe(self):
        import tempfile
        from klimacheck_core.standort import lade_paket, schreibe_paket
        for schichtfeld in ({}, {"schichten": []}):
            with self.subTest(schichten=schichtfeld):
                s = self.klein()
                s.boden_code[-1, :2] = [101, 102]
                s.materialien = {"boden": {
                    "101": {"art": "pavement", "name": "Pflaster", "pavement_type": 5,
                            "soil_type": 2, **schichtfeld},
                    "102": {"art": "vegetation", "name": "Offener Boden", "vegetation_type": 1,
                            "soil_type": 2, **schichtfeld}}}
                with tempfile.TemporaryDirectory() as tmp:
                    p = Path(tmp) / "paket"
                    schreibe_paket(s, p)
                    neu = lade_paket(p)
                    self.assertEqual(neu.materialien, s.materialien)
                    f = pids_felder(neu, K)["felder"]
                self.assertEqual(int(f["pavement_type"][0, 0]), 5)
                self.assertEqual(int(f["vegetation_type"][0, 1]), 1)
                np.testing.assert_array_equal(f["soil_type"][0, :2], [2, 2])
                # Native Schichten des Typs 5 aus PALM 25.10.1, LSM-Zeilen 537/558.
                np.testing.assert_allclose(f["pavement_subsurface_pars"][0, :7, 0, 0],
                                           [2.19, 2.19, 2.19, 2.19, 2.10, 0.40, 0.40])
                self.assertEqual(float(f["pavement_subsurface_pars"][0, 7, 0, 0]), FILL_F)
                self.assertNotIn("soil_pars", f)

    def test_optionale_kartenraster_speichern_laden_treiber_und_entfernen(self):
        import tempfile
        from klimacheck_core.standort import lade_paket, schreibe_paket
        s = paket(drehung=31.0)
        s.gelaende = np.arange(20).reshape(s.form) * 0.125
        s.gelaende_ursprung_m_nhn = 100.0
        geb = s.gebaeude_hoehe > 0
        s.veg_typ = np.zeros(s.form, int)
        s.veg_hoehe = np.zeros(s.form)
        s.veg_lad = np.zeros(s.form)
        s.veg_lai = np.zeros(s.form)
        s.gebaeude_typ = np.where(geb, 2, 0)
        s.gruen_eg = np.where(geb, .2, 0)
        s.gruen_og = np.where(geb, .1, 0)
        s.gruen_dach = np.where(geb & (s.dach_code != 2), .4, 0)  # das zweite Dach ist vollständig verglast
        s.gruen_dach_art = np.where(geb, 2, 0)
        s.boden_typ = np.where(geb, 0, 2)
        s.boden_profil_code = np.where(geb, 0, 102)
        attribute = ('gelaende', 'veg_typ', 'veg_hoehe', 'veg_lad', 'veg_lai', 'gebaeude_typ',
                     'gruen_eg', 'gruen_og', 'gruen_dach', 'gruen_dach_art',
                     'boden_typ', 'boden_profil_code', 'wand_code', 'dach_code')
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'paket'
            schreibe_paket(s, p)
            neu = lade_paket(p)
            for name in attribute:
                np.testing.assert_array_equal(getattr(neu, name), getattr(s, name).astype('float32'), err_msg=name)
            self.assertEqual(neu.materialien, s.materialien)
            self.assertEqual(neu.gelaende_ursprung_m_nhn, 100.0)
            vorher, nachher = (pids_felder(ort, K)['felder'] for ort in (s, neu))
            self.assertEqual(set(vorher), set(nachher))
            for name, a in vorher.items():
                np.testing.assert_array_equal(nachher[name], a, err_msg=name)
            # Ein nachfolgender Minimalstand darf die entfernten optionalen Felder nicht wieder einlesen.
            schreibe_paket(self.klein(), p)
            leer = lade_paket(p)
            self.assertEqual({q.name for q in p.iterdir()},
                             {'paket.json', 'gebaeude_hoehe_m.tif', 'boden_code.tif', 'herkunft.tif'})
            for name in attribute:
                self.assertIsNone(getattr(leer, name), name)

    def test_rastermasse_und_palm_ursprung_folgen_geotiff_statt_beschreibenden_kopfdaten(self):
        import json
        import tempfile
        from pyproj import Transformer
        from klimacheck_core.standort import lade_paket, schreibe_paket
        s = self.klein()
        s.x0, s.y0, s.drehung_grad = 480000.0, 5620000.0, 90.0
        with tempfile.TemporaryDirectory() as tmp:
            p = schreibe_paket(s, Path(tmp) / 'paket')
            kopf = json.loads((p / 'paket.json').read_text())
            kopf.update(spalten=999, zeilen=888, breite=0, laenge=0)
            (p / 'paket.json').write_text(json.dumps(kopf))
            neu = lade_paket(p)
            self.assertEqual(neu.form, (4, 5))
            self.assertAlmostEqual(neu.x0, 480000.0)
            self.assertAlmostEqual(neu.y0, 5620000.0)
            meta = pids_felder(neu, K)['meta']
            lon, lat = Transformer.from_crs(25832, 4326, always_xy=True).transform(480000, 5620000)
            self.assertAlmostEqual(meta['origin_lat'], lat)
            self.assertAlmostEqual(meta['origin_lon'], lon)

    def test_kartenraster_pruefen_lage_beim_laden_und_form_im_treiber(self):
        import tempfile
        import rasterio
        from affine import Affine
        from klimacheck_core.meldungen import Meldung
        from klimacheck_core.standort import lade_paket, schreibe_paket, standortbefunde
        for art, code in [('zelle', 'raster_grid_mismatch'), ('crs', 'raster_crs_mismatch'),
                          ('ursprung', 'raster_origin_mismatch'), ('form', 'raster_shape_mismatch')]:
            with self.subTest(art=art), tempfile.TemporaryDirectory() as tmp:
                p = schreibe_paket(self.klein(), Path(tmp) / 'paket')
                pfad = p / 'boden_code.tif'
                with rasterio.open(pfad) as raster:
                    werte, profil = raster.read(1), raster.profile.copy()
                t = profil['transform']
                if art == 'zelle':
                    profil['transform'] = Affine(2, 0, t.c, 0, -2, t.f)
                elif art == 'crs':
                    profil['crs'] = 'EPSG:25833'
                elif art == 'ursprung':
                    profil['transform'] = Affine(t.a, t.b, t.c+1, t.d, t.e, t.f)
                else:
                    werte = werte[:-1]
                    profil['height'] -= 1
                with rasterio.open(pfad, 'w', **profil) as raster:
                    raster.write(werte, 1)
                if art == 'form':
                    neu = lade_paket(p)
                    self.assertIn('msg.case_build.'+code, [b.code for b in standortbefunde(neu, K)])
                    with self.assertRaises(Meldung) as fehler:
                        pids_felder(neu, K)
                    self.assertEqual(fehler.exception.code, 'msg.case_build.site_package_unusable')
                else:
                    with self.assertRaises(Meldung) as fehler:
                        lade_paket(p)
                    self.assertEqual(fehler.exception.code, 'msg.case_build.'+code)

    def test_angegebenes_bodenprofil_braucht_acht_schichten(self):
        from klimacheck_core.meldungen import Meldung
        s = self.klein()
        s.boden_code[-1, 0] = 101
        s.materialien = {"boden": {"101": {"art": "vegetation", "vegetation_type": 1,
                            "schichten": [dict(art="soil", **BODEN)] * 7}}}
        with self.assertRaises(Meldung) as fehler:
            pids_felder(s, K)
        self.assertEqual(fehler.exception.code, "msg.case_build.soil_set_layer_count")

    def test_rechteckiger_kern_und_umgebungsring_werden_unterschiedlich_geladen(self):
        import tempfile
        from klimacheck_core.standort import schreibe_paket
        repo = Path(__file__).resolve().parents[2]
        sys.path[:0] = [str(repo / "web"), str(repo / "validation/palm/les_tag")]
        from klimacheck_web.speicher import lade_standort_datei
        from fall_bauen import paket_laden
        s = self.klein()
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "paket"
            schreibe_paket(s, p, kopf_extra={"dynamik_ausdehnung": [1, 3, 1, 4]})
            karte, _ = lade_standort_datei(p)
            self.assertEqual(karte.form, (2, 3))
            self.assertEqual((karte.x0, karte.y0), (1001, 2001))
            kontext, _, ring = paket_laden(str(p), kontext_m=1)
            self.assertEqual(kontext.form, (4, 5))
            np.testing.assert_array_equal(kontext.gebaeude_hoehe, s.gebaeude_hoehe)
            self.assertEqual(ring, {"nord": 1, "sued": 1, "west": 1, "ost": 1})
            schreibe_paket(s, p)
            voll, _ = lade_standort_datei(p)
            self.assertEqual(voll.form, s.form)


if __name__ == "__main__":
    unittest.main()
