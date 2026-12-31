"""Tests für Szenario-Maßnahmen (nur numpy). Erwartungen aus Zellgeometrie abgezählt."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.standort import Baum, Standort, lade_katalog, pruefe  # noqa: E402
from klimacheck_core.szenario import anwenden  # noqa: E402

KAT = lade_katalog()


def hof():
    ny, nx = 20, 30
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0                 # Nordwestecke
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her,
                    [Baum(1020.5, 2005.5, 10.0, 3.0, 2.5, "mittel", "ist")])


class Massnahmen(unittest.TestCase):
    def test_rechteck_und_gebaeude(self):
        # Rechteck 0..8 m x 12..20 m: Zellmitten 0,5..7,5 und 12,5..19,5 -> 8 x 8 = 64,
        # davon Gebäude: Spalten 0..4 und Zeilen 0..3 (y 16..20) -> 5 x 4 = 20
        s, b = anwenden(hof(), [{"typ": "belag", "material": "rasen",
                                 "rechteck": [1000, 2012, 1008, 2020]}], KAT)
        self.assertEqual(b["massnahmen"][0]["zellen"], 44)
        self.assertEqual(b["massnahmen"][0]["gebaeudezellen_ausgelassen"], 20)
        self.assertEqual(int((s.boden_code == 3).sum()), 44)
        self.assertTrue(np.all(s.herkunft[s.boden_code == 3] == 1))
        self.assertTrue(np.all(s.boden_code[s.gebaeude_hoehe > 0] == 0))
        self.assertEqual(pruefe(s, KAT), [])

    def test_kreis(self):
        # r = 1,5 um eine Zellmitte: Mittelpunkt + 4 Nachbarn (Abstand 1) + 4 Diagonale (1,41) = 9
        s, b = anwenden(hof(), [{"typ": "belag", "material": "sand", "kreis": [1015.5, 2010.5, 1.5]}], KAT)
        self.assertEqual(int((s.boden_code == 7).sum()), 9)

    def test_baum_setzen_entfernen(self):
        neu = {"typ": "baum", "x": 1012.0, "y": 2003.0, "hoehe": 8.0, "kronenansatz": 2.0,
               "kronenradius": 3.0, "dichte": "licht", "art": "Acer"}
        s, _ = anwenden(hof(), [neu, {"typ": "baum_entfernen", "x": 1020.0, "y": 2005.0}], KAT)
        self.assertEqual(len(s.baeume), 1)
        self.assertEqual(s.baeume[0].herkunft, "Szenario: geplant (Acer)")
        self.assertEqual(len(hof().baeume), 1)                      # Ist unverändert

    def test_fehler(self):
        with self.assertRaises(ValueError):                          # Stamm auf Gebäude
            anwenden(hof(), [{"typ": "baum", "x": 1001.0, "y": 2019.0, "hoehe": 8.0, "kronenansatz": 2.0,
                              "kronenradius": 3.0, "dichte": "licht"}], KAT)
        with self.assertRaises(ValueError):                          # Maß fehlt
            anwenden(hof(), [{"typ": "baum", "x": 1012.0, "y": 2003.0, "hoehe": 8.0}], KAT)
        with self.assertRaises(ValueError):
            anwenden(hof(), [{"typ": "belag", "material": "gold", "kreis": [1010, 2010, 2]}], KAT)
        with self.assertRaises(ValueError):
            anwenden(hof(), [{"typ": "baum_entfernen", "x": 1000.0, "y": 2000.0}], KAT)



class Gebaeude(unittest.TestCase):
    def test_aendern_verbindet_kanten_ueber_hoehen_aber_keine_diagonalen(self):
        s = hof()
        s.baeume = []
        s.gebaeude_hoehe[:] = 0
        s.gebaeude_hoehe[1, 1:3] = [4.0, 7.0]
        s.gebaeude_hoehe[2, 2] = 7.0
        s.gebaeude_hoehe[3, 3] = 11.0  # berührt die L-Gruppe nur an einer Ecke
        s.boden_code[:] = np.where(s.gebaeude_hoehe > 0, 0, 4)
        s.gebaeude_typ = np.where(s.gebaeude_hoehe > 0, 5, 0)
        s.gebaeude_typ[1, 1] = 2
        neu, bericht = anwenden(s, [dict(typ="gebaeude_aendern", x=1001.5, y=2018.5, hoehe=9.0)], KAT)
        erwartet = s.gebaeude_hoehe.copy()
        erwartet[1, 1:3] = 9.0
        erwartet[2, 2] = 9.0
        np.testing.assert_array_equal(neu.gebaeude_hoehe, erwartet)
        np.testing.assert_array_equal(neu.gebaeude_typ, s.gebaeude_typ)
        self.assertEqual(bericht["massnahmen"][0]["zellen"], 3)
        self.assertEqual(float(s.gebaeude_hoehe[1, 1]), 4.0)

    def test_neubau_polygon(self):
        # L-Form: x 1010–1016 / y 2000–2004 (6 × 4) und x 1010–1013 / y 2004–2008 (3 × 4) = 36 Zellen
        L = [[1010, 2000], [1016, 2000], [1016, 2004], [1013, 2004], [1013, 2008], [1010, 2008]]
        s, b = anwenden(hof(), [{"typ": "gebaeude", "polygon": L, "hoehe": 12.0, "gebaeudetyp": 2}], KAT)
        neu = s.gebaeude_hoehe == 12.0
        self.assertEqual(int(neu.sum()), 36)
        self.assertEqual(b["massnahmen"][0]["davon_neu"], 36)
        self.assertTrue(np.all(s.boden_code[neu] == 0) and np.all(s.herkunft[neu] == 1))
        self.assertTrue(np.all(s.gebaeude_typ[neu] == 2))
        self.assertTrue(np.all(s.gebaeude_typ[s.gebaeude_hoehe == 9.0] == KAT["gebaeude"]["palm_building_type"]))
        self.assertEqual(pruefe(s, KAT), [])
        self.assertIsNone(hof().gebaeude_typ)                       # Ist unverändert

    def test_neubau_entfernt_baum(self):
        s, b = anwenden(hof(), [{"typ": "gebaeude", "rechteck": [1019, 2004, 1023, 2008], "hoehe": 6.0}], KAT)
        self.assertEqual(b["massnahmen"][0]["baeume_entfernt"], 1)
        self.assertEqual(s.baeume, [])

    def test_abriss_und_aendern(self):
        s, b = anwenden(hof(), [{"typ": "abriss", "rechteck": [1000, 2016, 1003, 2020], "material": "rasen"},
                                {"typ": "gebaeude_aendern", "x": 1004.5, "y": 2017.5, "hoehe": 15.0}], KAT)
        self.assertEqual(b["massnahmen"][0]["zellen"], 12)
        self.assertEqual(int((s.gebaeude_hoehe == 15.0).sum()), 8)  # Rest 2 × 4 Zellen, zusammenhängend
        self.assertEqual(int((s.gebaeude_hoehe > 0).sum()), 8)
        self.assertEqual(int((s.boden_code == 3).sum()), 12)
        self.assertEqual(pruefe(s, KAT), [])

    def test_paketmaterial(self):
        from dataclasses import replace
        h = replace(hof(), materialien={"gebaeude": {"1": {"name": "Backstein", "albedo": 0.4}}})
        s, _ = anwenden(h, [{"typ": "gebaeude", "rechteck": [1010, 2000, 1012, 2002], "hoehe": 5, "wand": 1, "dach": 0}], KAT)
        self.assertEqual(int((s.wand_code == 1).sum()), 4)
        self.assertEqual(int(s.dach_code.sum()), 0)
        self.assertEqual(pruefe(s, KAT), [])

    def test_fehler(self):
        for m in ({"typ": "gebaeude", "rechteck": [1010, 2000, 1012, 2002], "hoehe": 0},
                  {"typ": "gebaeude", "kreis": [1010, 2000, 3], "hoehe": 5},
                  {"typ": "gebaeude", "rechteck": [1010, 2000, 1012, 2002], "hoehe": 5, "gebaeudetyp": 7},
                  {"typ": "gebaeude", "rechteck": [1010, 2000, 1012, 2002], "hoehe": 5, "wand": 3},   # kein Paketsatz
                  {"typ": "abriss", "rechteck": [1010, 2000, 1012, 2002], "material": "rasen"},      # kein Gebäude
                  {"typ": "gebaeude_aendern", "x": 1015.5, "y": 2005.5, "hoehe": 4},
                  {"typ": "gebaeude_aendern", "x": 1001.5, "y": 2017.5}):
            with self.assertRaises(ValueError, msg=str(m)):
                anwenden(hof(), [m], KAT)



class GedrehteMassnahmen(unittest.TestCase):
    """Analytisch bei +90°: x=x0+v, y=y0-u; Zeile 0 bleibt Modell-Nord.

    Nur die PALM-Gattungsauflösung wird ersetzt, damit kein externes palm_csd
    geladen wird. Maßnahmenprüfung und geometrische Verarbeitung bleiben real.
    """

    def standort(self, winkel=90):
        return replace(hof(), zelle=2.0, drehung_grad=winkel, baeume=[])

    def baum(self, typ, x, y):
        if typ == "palm_baum":
            return {"typ": typ, "x": x, "y": y, "gattung": "Default"}
        return {"typ": typ, "x": x, "y": y, "hoehe": 8.0,
                "kronenansatz": 2.0, "kronenradius": 3.0, "dichte": "licht"}

    @patch("klimacheck_core.palm_baum.aufgeloest", return_value=({}, {}))
    def test_baum_innen_bei_beiden_drehrichtungen(self, _aufgeloest):
        # Modellpunkt (25, 7) m -> Zeile 16, Spalte 12 bei 2-m-Zellen.
        for winkel, x, y in ((0, 1025, 2007), (90, 1007, 1975), (-90, 993, 2025)):
            for typ in ("baum", "palm_baum"):
                with self.subTest(winkel=winkel, typ=typ):
                    s, _ = anwenden(self.standort(winkel), [self.baum(typ, x, y)], KAT)
                    if typ == "baum":
                        self.assertEqual([(b.x, b.y) for b in s.baeume], [(x, y)])
                    else:
                        self.assertEqual([(p["x"], p["y"]) for p in s.pflanzen], [(x, y)])

    @patch("klimacheck_core.palm_baum.aufgeloest", return_value=({}, {}))
    def test_gerundeter_punkt_bei_74_23_grad(self, _aufgeloest):
        # Synthetisches leeres Gitter mit den dokumentierten Liebig-Geometrieparametern.
        # Weltpunkt auf 0,1 m gerundet wie im Browser; Modellpunkt ca. (80,493; 160,474).
        form = (329, 162)
        basis = replace(self.standort(), x0=483443.09, y0=5628169.85, zelle=1.0,
                        drehung_grad=74.23, gebaeude_hoehe=np.zeros(form),
                        boden_code=np.full(form, 4), herkunft=np.full(form, 3))
        for typ in ("baum", "palm_baum"):
            with self.subTest(typ=typ):
                s, _ = anwenden(basis, [self.baum(typ, 483619.4, 5628136.0)], KAT)
                self.assertEqual(len(s.baeume) + len(s.pflanzen), 1)
        self.assertEqual(basis.baeume, [])
        self.assertEqual(basis.pflanzen, [])

    @patch("klimacheck_core.palm_baum.aufgeloest", return_value=({}, {}))
    def test_baum_aussen_und_auf_gebaeude(self, _aufgeloest):
        for typ in ("baum", "palm_baum"):
            with self.subTest(typ=typ, lage="außen"):
                # Modellpunkt (-1, 1): außerhalb, obwohl x>x0 und y>y0.
                with self.assertRaisesRegex(ValueError, "Baum außerhalb des Gebiets"):
                    anwenden(self.standort(), [self.baum(typ, 1001, 2001)], KAT)
            with self.subTest(typ=typ, lage="Gebäude"):
                # Modellpunkt (1, 39): nordwestliche Gebäudezelle [0, 0].
                with self.assertRaisesRegex(ValueError, "Baumstamm steht auf einem Gebäude"):
                    anwenden(self.standort(), [self.baum(typ, 1039, 1999)], KAT)

    def test_gebaeude_anklicken(self):
        basis = self.standort()
        basis.gebaeude_hoehe[10, 10] = 6.0  # zweites, nicht verbundenes Gebäude
        s, b = anwenden(basis, [{"typ": "gebaeude_aendern", "x": 1035, "y": 1995,
                                "hoehe": 15.0}], KAT)  # Modellpunkt (5, 35), Zelle [2, 2]
        self.assertEqual(b["massnahmen"][0]["zellen"], 20)
        self.assertTrue(np.all(s.gebaeude_hoehe[:4, :5] == 15.0))
        self.assertEqual(s.gebaeude_hoehe[10, 10], 6.0)
        self.assertTrue(np.all(basis.gebaeude_hoehe[:4, :5] == 9.0))

    def test_neubau_entfernt_nur_ueberbaute_baeume(self):
        basis = self.standort()
        innen, aussen = (1007, 1975), (1011, 1975)  # Modellpunkte (25, 7) und (25, 11)
        basis.baeume = [Baum(x, y, 8.0, 2.0, 3.0, "licht") for x, y in (innen, aussen)]
        basis.pflanzen = [dict(x=x, y=y, gattung="Default") for x, y in (innen, aussen)]
        # Modell-Rechteck u=24..28, v=4..8 -> vier 2-m-Zellen.
        polygon = [[1004, 1976], [1004, 1972], [1008, 1972], [1008, 1976]]
        s, b = anwenden(basis, [{"typ": "gebaeude", "polygon": polygon, "hoehe": 6.0}], KAT)
        self.assertEqual(b["massnahmen"][0]["zellen"], 4)
        self.assertEqual(b["massnahmen"][0]["baeume_entfernt"], 2)
        self.assertEqual([(baum.x, baum.y) for baum in s.baeume], [aussen])
        self.assertEqual([(p["x"], p["y"]) for p in s.pflanzen], [aussen])
        self.assertEqual(len(basis.baeume), 2)
        self.assertEqual(len(basis.pflanzen), 2)


class KatalogParameter(unittest.TestCase):
    def test_projektbelag_hat_vorrang_im_eigenen_paket(self):
        from klimacheck_core.palm_treiber import pids_felder

        m = {"typ": "belag", "material": "granit_fahrbahn", "rechteck": [1010, 2000, 1013, 2002]}
        s = hof()
        alt, _ = anwenden(s, [m], KAT)
        self.assertEqual(int((alt.boden_code == 16).sum()), 6)
        s = replace(s, materialien={"boden": {"122": {"massnahmen_name": "granit_fahrbahn", "art": "pavement",
                                                        "pavement_type": 5, "albedo": 0.28}}})
        neu, _ = anwenden(s, [m], KAT)
        sel = (neu.boden_code == 122)[::-1]
        self.assertEqual(int(sel.sum()), 6)
        np.testing.assert_allclose(pids_felder(neu, KAT)["felder"]["albedo_pars"][0][sel], 0.28)

    @patch("klimacheck_core.palm_baum.aufgeloest", return_value=({}, {}))
    def test_bestandsposition_auf_gebaeude_ist_punktgebunden(self, _):
        quelle = {"quelle": "Erfassung", "ebene": "baeume", "kennung": "73", "bestandsposition": [1001, 2019]}
        m = {"typ": "palm_baum", "gattung": "Default", "x": 1001, "y": 2019, "quellobjekt": quelle}
        neu, _ = anwenden(hof(), [m], KAT)
        self.assertEqual(neu.pflanzen[0]["quellobjekt"], quelle)
        with self.assertRaises(ValueError):
            anwenden(hof(), [dict(m, x=1002)], KAT)

    def test_sand_albedotyp(self):
        """Sand: PALM-Albedotyp 11 („desert, sandy“) je Zelle über vegetation_pars[10] (materialkatalog palm_pars)."""
        from klimacheck_core.palm_treiber import pids_felder
        s, _ = anwenden(hof(), [{"typ": "belag", "material": "sand", "rechteck": [1010, 2000, 1013, 2002]}], KAT)
        f = pids_felder(s, KAT, 1.0)
        vp = f["felder"]["vegetation_pars"] if "felder" in f else f["vegetation_pars"]
        sand = (s.boden_code == 7)[::-1]                          # PALM-Orientierung: Süden zuerst
        self.assertEqual(int(sand.sum()), 6)
        self.assertTrue(np.all(vp[10][sand] == 11))
        self.assertTrue(np.all(vp[10][~sand] < 0))                # sonst Füllwert: PALM-Vorgabe



if __name__ == "__main__":
    unittest.main()
