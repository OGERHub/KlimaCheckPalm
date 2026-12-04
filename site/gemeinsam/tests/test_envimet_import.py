"""ENVI-met-Import: INX-Leser, Parameterliste, Klassenregeln (synthetische Daten, keine ENVI-met-Datenbank)."""
import csv
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKRIPTE = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SKRIPTE))
import envimet_inx  # noqa: E402
import envimet_parameter as ep  # noqa: E402

# 3 x 2 Zellen; erste Textzeile = Nordrand (j = 1)
INX = """<ENVI-MET_Datafile>
<Header><filetype>INPX ENVI-met Area Input File</filetype><version>440</version></Header>
<modelGeometry><grids-I>3</grids-I><grids-J>2</grids-J><grids-Z>10</grids-Z>
<dx>2.0</dx><dy>2.0</dy><dz-base>2.0</dz-base><useTelescoping_grid>0</useTelescoping_grid>
<has3DModel>0</has3DModel><isFull3DDesign>0</isFull3DDesign></modelGeometry>
<nestingArea><numberNestinggrids>0</numberNestinggrids><soilProfileA>PA</soilProfileA><soilProfileB>PA</soilProfileB></nestingArea>
<locationData><modelRotation>10.0</modelRotation><projectionSystem>EPSG:25832</projectionSystem>
<realworldLowerLeft_X>1000.0</realworldLowerLeft_X><realworldLowerLeft_Y>2000.0</realworldLowerLeft_Y>
<locationName>Test</locationName><location_Longitude>8.7</location_Longitude><location_Latitude>50.8</location_Latitude></locationData>
<defaultSettings><commonWallMaterial>W1</commonWallMaterial><commonRoofMaterial>W1</commonRoofMaterial></defaultSettings>
<buildings2D>
<zTop type="matrix-data" dataI="3" dataJ="2">
0,6,0
0,0,0
</zTop>
<buildingNr type="matrix-data" dataI="3" dataJ="2">
0,1,0
0,0,0
</buildingNr>
</buildings2D>
<simpleplants2D><ID_plants1D type="matrix-data" dataI="3" dataJ="2">
,,G1
,,
</ID_plants1D></simpleplants2D>
<3Dplants><rootcell_i>0</rootcell_i><rootcell_j>0</rootcell_j><rootcell_k>0</rootcell_k><plantID>T1</plantID><name>x</name></3Dplants>
<soils2D><ID_soilprofile type="matrix-data" dataI="3" dataJ="2">
PA,PA,PB
PB,PB,PB
</ID_soilprofile></soils2D>
<Buildinginfo><BuildingInternalNr>1</BuildingInternalNr><BuildingWallMaterial>W1</BuildingWallMaterial>
<BuildingRoofMaterial>W1</BuildingRoofMaterial><BuildingFacadeGreening></BuildingFacadeGreening><BuildingRoofGreening></BuildingRoofGreening></Buildinginfo>
<Buildinginfo><BuildingInternalNr>2</BuildingInternalNr><BuildingWallMaterial>W9</BuildingWallMaterial>
<BuildingRoofMaterial>W9</BuildingRoofMaterial></Buildinginfo>
</ENVI-MET_Datafile>
"""

E = ep.EINHEIT
ZEILEN = [  # Typ, Kennung, Parameter, Wert  (erfundene Werte)
    ("SOIL", "SV", "versiegelung", 1), ("SOIL", "SV", "waerme_lf", 1.5), ("SOIL", "SV", "volumenw", 2.0),
    ("SOIL", "SN", "versiegelung", 0), ("SOIL", "SN", "nfc", 0.2), ("SOIL", "SN", "nwilt", 0.1),
    ("SOIL", "SN", "VG_alpha", 3.0), ("SOIL", "SN", "VG_n", 1.5), ("SOIL", "SN", "VG_Ks", 1e-6),
    ("SOIL", "SN", "VG_theta_s", 0.4), ("SOIL", "SN", "VG_theta_r", 0.05),
    ("PROFILE", "PA", "soilprofil", ",".join(["SV"] * 4 + ["SN"] * 15)), ("PROFILE", "PA", "Albedo", 0.3),
    ("PROFILE", "PA", "Emissivität", 0.9), ("PROFILE", "PA", "z0_Length", 0.01),
    ("PROFILE", "PB", "soilprofil", ",".join(["SN"] * 19)), ("PROFILE", "PB", "Albedo", 0.2),
    ("PROFILE", "PB", "Emissivität", 0.95),          # z0_Length fehlt absichtlich
    ("MATERIAL", "M1", "ThermalConductivity", 1.0), ("MATERIAL", "M1", "Density", 2000),
    ("MATERIAL", "M1", "SpecificHeat", 1000), ("MATERIAL", "M1", "Reflection", 0.3),
    ("MATERIAL", "M1", "Emissivity", 0.9), ("MATERIAL", "M1", "Transmission", 0),
    ("WALL", "W1", "Materials", "M1,M1,M1"), ("WALL", "W1", "ThicknessLayers", "0.1,0.1,0.2"),
    ("WALL", "W1", "RoughnessLength", 0.02),
]


def schreibe_liste(pfad: Path, zeilen=ZEILEN, einheit=None):
    with pfad.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(ep.SPALTEN + ("Status je Item", "Offener Punkt / Warnung"))
        for typ, k, p, v in zeilen:
            u = (einheit or {}).get((typ, p), E.get((typ, p), ""))
            w.writerow((typ, k, f"{typ} {k}", p, v, u, "Test", "erfunden",
                        "PALM-Prüfung offen" if k == "PA" else "", ""))


class Inx(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.inx = Path(cls.tmp.name) / "t.inx"
        cls.inx.write_text(INX, encoding="utf-8")
        cls.m = envimet_inx.lies(cls.inx)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_kopf(self):
        m = self.m
        self.assertEqual((m.nx, m.ny, m.nz, m.dx, m.rotation, m.epsg, m.x0, m.y0),
                         (3, 2, 10, 2.0, 10.0, 25832, 1000.0, 2000.0))

    def test_erste_textzeile_ist_nordrand(self):
        self.assertEqual(self.m.raster["buildingNr"][1, 1], 1)       # j = 1 oben
        self.assertEqual(self.m.raster["ID_soilprofile"][0].tolist(), ["PB", "PB", "PB"])

    def test_wandverwendung(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "m.inx"
            f.write_text(INX, encoding="utf-8")
            v = envimet_inx.lies(f).wandverwendung()
        self.assertEqual(v, {"W1": {"wand": 1, "dach": 1}})      # Gebäude 2 hat keine Zelle

    def test_kennungen_mit_klasse(self):
        k = self.m.kennungen()
        self.assertEqual(k[("PROFILE", "PA")], 2 + 2)                # 2 Zellen + Nesting A/B
        self.assertEqual(k[("WALL", "W1")], 2)                       # Wand + Dach von Gebäude 1
        self.assertNotIn(("WALL", "W9"), k)                          # Gebäude 2 hat keine Zelle
        self.assertEqual(k[("PLANT", "G1")], 1)
        self.assertEqual(k[("PLANT3D", "T1")], 1)

    def test_falsche_zeilenzahl(self):
        p = Path(self.tmp.name) / "kaputt.inx"
        p.write_text(INX.replace("0,1,0\n0,0,0\n</buildingNr>", "0,1,0\n</buildingNr>"), encoding="utf-8")
        with self.assertRaises(ValueError):
            envimet_inx.lies(p)


class Regeln(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.liste = Path(self.tmp.name) / "liste.csv"

    def tearDown(self):
        self.tmp.cleanup()

    def uebersetze(self, kenn, **kw):
        schreibe_liste(self.liste, **kw)
        return ep.uebersetze(kenn, ep.lies_liste(self.liste))

    def test_belag_mit_boden_darunter(self):
        r = self.uebersetze({("PROFILE", "PA"): 4})
        s = r.saetze["PROFILE/PA"]
        self.assertEqual(s["flaechenart"], "pavement")
        self.assertEqual(s["palm"], {"albedo_pars[0]": 0.3, "pavement_pars[3]": 0.9})   # z0: PALM-Vorgabe
        self.assertEqual(s["z0_envimet"], 0.01)
        self.assertEqual(s["bodenschichten"][0]["rho_c"], 2.0e6)     # MJ -> J
        self.assertEqual(s["bodenschichten"][4]["alpha_vangenuchten"], 3.0)
        self.assertTrue(any("PROFILE/PA" in w and "offen" in w for w in r.warnungen))

    def test_palm_bodenschichten(self):
        r = self.uebersetze({("PROFILE", "PA"): 4})
        b = r.saetze["PROFILE/PA"]["palm_boden"]
        self.assertEqual(len(b), len(ep.PALM_DZ_SOIL))
        self.assertEqual([x["art"] for x in b[:3]], ["pavement", "pavement", "soil"])   # 4 cm Belag
        self.assertEqual((b[0]["lambda_h"], b[0]["rho_c"]), (1.5, 2.0e6))
        self.assertEqual(b[2]["anteil_belag"], 0.25)                 # 0,03–0,04 von 0,03–0,07 m
        self.assertEqual(b[-1]["unten"], 2.93)
        self.assertTrue(any("gemischt" in w for w in r.warnungen))

    def test_belag_unter_boden_ist_luecke(self):
        z = [x for x in ZEILEN if x[:3] != ("PROFILE", "PA", "soilprofil")]
        z.append(("PROFILE", "PA", "soilprofil", ",".join(["SN"] * 5 + ["SV"] * 14)))
        r = self.uebersetze({("PROFILE", "PA"): 1}, zeilen=z)
        self.assertNotIn("PROFILE/PA", r.saetze)

    def test_schichtzahl_falsch_ist_luecke(self):
        z = [x for x in ZEILEN if x[:3] != ("PROFILE", "PA", "soilprofil")] + [("PROFILE", "PA", "soilprofil", "SV,SN")]
        r = self.uebersetze({("PROFILE", "PA"): 1}, zeilen=z)
        self.assertTrue(any("2 Bodenschichten" in x for x in r.luecken))

    def test_fehlender_parameter_ist_luecke(self):
        r = self.uebersetze({("PROFILE", "PB"): 3})
        self.assertNotIn("PROFILE/PB", r.saetze)
        self.assertTrue(any("z0_Length" in x for x in r.luecken))

    def test_falsche_einheit_ist_luecke(self):
        r = self.uebersetze({("PROFILE", "PA"): 1}, einheit={("SOIL", "volumenw"): "J/(m³·K)"})
        self.assertNotIn("PROFILE/PA", r.saetze)
        self.assertTrue(any("volumenw" in x and "erwartet" in x for x in r.luecken))

    def test_wand_vier_palm_schichten(self):
        s = self.uebersetze({("WALL", "W1"): 2}).saetze["WALL/W1"]["palm"]
        self.assertEqual([x["dicke"] for x in s["schichten"]], [0.1, 0.1, 0.1, 0.1])
        self.assertEqual(s["schichten"][0]["rho_c"], 2.0e6)
        self.assertEqual((s["albedo"], s["emissivity"]), (0.3, 0.9))
        # PALM-Gebäude-z0 statt ENVI-met-RoughnessLength (0,02 in der Liste); siehe PALM_GEBAEUDE_Z0
        self.assertEqual(s["z0"], 0.001)
        self.assertEqual(self.uebersetze({("WALL", "W1"): 2}).saetze["WALL/W1"]["z0_envimet"], 0.02)

    def test_klasse_ohne_regel_und_unbekannte_kennung(self):
        r = self.uebersetze({("SOURCE", "Q1"): 1, ("PLANT", "G1"): 1, ("WALL", "W9"): 1})
        self.assertEqual(r.saetze, {})
        self.assertTrue(any(x.startswith("SOURCE: keine Übersetzungsregel") for x in r.luecken))
        self.assertTrue(any(x.startswith("PLANT/G1: nicht in der Parameterliste") for x in r.luecken))
        self.assertTrue(any(x.startswith("WALL/W9: nicht in der Parameterliste") for x in r.luecken))

    def test_platzhalter_wird_standardprofil(self):
        k = ep.platzhalter_aufloesen({("PROFILE", "000000"): 5, ("PROFILE", "0200LO"): 2, ("WALL", "000000"): 1})
        self.assertEqual(k, {("PROFILE", "0200LO"): 7, ("WALL", "000000"): 1})

    def test_listen_zusammenfuehren(self):
        schreibe_liste(self.liste)
        zweite = Path(self.tmp.name) / "zweite.csv"
        schreibe_liste(zweite, zeilen=[("SOIL", "SN", "VG_l", 0.5), ("SOIL", "SN", "nfc", 0.2)])
        li = ep.lies_listen([self.liste, zweite])
        self.assertEqual(li[("SOIL", "SN")].werte["VG_l"].wert, "0.5")
        r = ep.uebersetze({("PROFILE", "PA"): 1}, li)
        self.assertEqual(r.saetze["PROFILE/PA"]["palm_boden"][-1]["l_vangenuchten"], 0.5)
        schreibe_liste(zweite, zeilen=[("SOIL", "SN", "nfc", 0.3)])
        with self.assertRaises(ValueError):
            ep.lies_listen([self.liste, zweite])

    def test_baum_gattung_und_geometrie(self):
        z = ZEILEN + [("PLANT3D", "B1", "Height", 12.0), ("PLANT3D", "B1", "Width", 7.0),
                      ("PLANT3D", "B1", "AlternativeName", "Tilia cordata"),
                      ("PLANT3D", "B2", "Height", 5.0), ("PLANT3D", "B2", "Width", 3.0),
                      ("PLANT3D", "B2", "AlternativeName", "(none)")]
        schreibe_liste(self.liste, zeilen=z)
        li = ep.lies_liste(self.liste)
        li[("PLANT3D", "B2")].name = "LEGACY: Conic, small trunk, dense, small (5m)"
        r = ep.uebersetze({("PLANT3D", "B1"): 2, ("PLANT3D", "B2"): 1}, li)
        b1, b2 = r.saetze["PLANT3D/B1"], r.saetze["PLANT3D/B2"]
        self.assertEqual((b1["gattung"], b1["hoehe"], b1["kronendurchmesser"]), ("Tilia", 12.0, 7.0))
        self.assertEqual((b2["gattung"], b2["form"]), ("Default", 3))

    def test_baum_mehrdeutige_variante_ist_luecke(self):
        z = [("PLANT3D", "B1", "Height", 12.0), ("PLANT3D", "B1", "Width", 7.0)]
        schreibe_liste(self.liste, zeilen=z)
        li = ep.lies_liste(self.liste)
        li[("PLANT3D", "B1")].varianten = 2
        r = ep.uebersetze({("PLANT3D", "B1"): 1}, li)
        self.assertTrue(any("Varianten" in x for x in r.luecken))

    def test_pflanzen_nach_pocock(self):
        z = ZEILEN + [("PLANT", "G1", "Height", 0.25), ("PLANT", "G1", "KC_Klasse", "gras"),
                      ("PLANT", "G1", "PALM_vegetation_type", 3),
                      ("PLANT", "H1", "Height", 2.0), ("PLANT", "H1", "KC_Klasse", "hecke_neu"),
                      ("GREENING", "GR", "KC_Klasse", "gruendach_extensiv")]
        r = self.uebersetze({("PLANT", "G1"): 4, ("PLANT", "H1"): 2, ("GREENING", "GR"): 1}, zeilen=z)
        g, h, d = r.saetze["PLANT/G1"], r.saetze["PLANT/H1"], r.saetze["GREENING/GR"]
        self.assertEqual((g["darstellung"], g["vegetation_type"]), ("flaechig", 3))
        self.assertAlmostEqual(g["palm"]["vegetation_pars[1]"], 7.06 + 4.05 * __import__("math").log10(0.25), 3)
        self.assertEqual(h["darstellung"], "lad_saeule")
        self.assertEqual(d["palm"], {"gruen_dach": 1.0, "gruen_dach_art": 2})

    def test_gehoelz_frei_belegt(self):
        z = ZEILEN + [("PLANT", "U1", "Height", 20.0), ("PLANT", "U1", "KC_Klasse", "gehoelz"),
                      ("PLANT", "U1", "LAI", 6.9), ("PLANT", "U1", "PALM_vegetation_type", 17),
                      ("PLANT", "U2", "Height", 20.0), ("PLANT", "U2", "Hoehe_PALM", 14.0),
                      ("PLANT", "U2", "KC_Klasse", "gehoelz"), ("PLANT", "U2", "PALM_vegetation_type", 17)]
        r = self.uebersetze({("PLANT", "U1"): 5, ("PLANT", "U2"): 3}, zeilen=z)
        self.assertEqual(r.saetze["PLANT/U1"]["palm"], {"vegetation_height": 20.0, "lai": 6.9, "vegetation_type": 17})
        self.assertNotIn("PLANT/U2", r.saetze)                       # LAI fehlt -> Lücke, kein Vorgabewert
        self.assertTrue(any("U2: Parameter LAI fehlt" in x for x in r.luecken))

    def test_pocock_vorzeichen_gegen_tabelle1(self):
        alt, neu = ep.POCOCK["hecke_alt"], ep.POCOCK["hecke_neu"]          # Mittelwerte Tab. 1 (alt: s außerhalb)
        self.assertAlmostEqual(alt["a"] + alt["b"] * (4.1 + 3.6 / 2), 6.8, delta=0.06)
        self.assertAlmostEqual(neu["a"] + neu["b"] * (1.9 + 1.3 / 2), 5.9, delta=0.07)

    def test_pocock_nicht_extrapoliert(self):
        lai, im = ep.pocock_lai("hecke_neu", 4.0, 2.0)               # s = 5 > 3
        self.assertFalse(im)
        self.assertAlmostEqual(lai, 2.54 + 1.34 * 3.0)

    def test_hecken_lad_aus_breite(self):
        import numpy as np
        ids = np.array([["", "", "", ""], ["H", "H", "H", "H"], ["", "", "", ""]], dtype=object)
        b = ep.heckenbreite(ids, "H", 1.0)
        self.assertEqual(b[1].tolist(), [1.0, 1.0, 1.0, 1.0])
        m = type("M", (), {"raster": {"ID_plants1D": ids}, "ny": 3, "nx": 4, "dx": 1.0})()
        s = {"PLANT/H": {"kennung": "H", "kc_klasse": "hecke_neu", "hoehe": 2.0, "darstellung": "lad_saeule"}}
        lad, hoehe, bericht = ep.hecken_lad(m, s)
        self.assertAlmostEqual(lad[1, 0], (2.54 + 1.34 * 2.5) / 2.0)
        self.assertEqual(hoehe[1, 0], 2.0)
        self.assertEqual(bericht[0]["zellen"], 4)

    def test_korrektur_ersetzt_und_wird_berichtet(self):
        schreibe_liste(self.liste)
        korr = Path(self.tmp.name) / "korr.csv"
        with korr.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(ep.SPALTEN)
            w.writerow(("SOIL", "SV", "x", "waerme_lf", 0.7, ep.EINHEIT[("SOIL", "waerme_lf")], "Quelle X", "Korrektur"))
        li = ep.lies_listen([self.liste, korr])
        self.assertEqual(li[("SOIL", "SV")].werte["waerme_lf"].wert, "0.7")
        r = ep.uebersetze({("PROFILE", "PA"): 1}, li)
        self.assertEqual(r.saetze["PROFILE/PA"]["bodenschichten"][0]["lambda_h"], 0.7)
        self.assertTrue(any("SOIL/SV: waerme_lf" in x for x in r.korrekturen))

    def test_gleiche_kennung_andere_klasse(self):
        z = ZEILEN + [("PLANT", "PA", "Hoehe", 1.0)]
        r = self.uebersetze({("PROFILE", "PA"): 1}, zeilen=z)
        self.assertIn("PROFILE/PA", r.saetze)


class Aufruf(unittest.TestCase):
    def test_pruefen_meldet_luecken(self):
        with tempfile.TemporaryDirectory() as d:
            inx, liste, ber = Path(d) / "t.inx", Path(d) / "l.csv", Path(d) / "b.json"
            inx.write_text(INX, encoding="utf-8")
            schreibe_liste(liste)
            aus = subprocess.run([sys.executable, str(SKRIPTE / "envimet_import.py"), "pruefen",
                                  str(inx), str(liste), "--bericht", str(ber)], capture_output=True, text=True)
            self.assertEqual(aus.returncode, 1, aus.stderr)          # PB, PLANT, PLANT3D fehlen
            self.assertIn("Lücken", aus.stdout)
            self.assertTrue(ber.exists())


if __name__ == "__main__":
    unittest.main()
