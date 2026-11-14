"""Tests für Szenario-Maßnahmen (nur numpy). Erwartungen aus Zellgeometrie abgezählt."""
import sys
import unittest
from pathlib import Path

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



class KatalogParameter(unittest.TestCase):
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
