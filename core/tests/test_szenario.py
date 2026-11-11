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


if __name__ == "__main__":
    unittest.main()
