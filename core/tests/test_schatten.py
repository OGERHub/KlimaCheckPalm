import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.schatten import transmission  # noqa: E402
from klimacheck_core.standort import Baum, Standort, lade_katalog  # noqa: E402


def hof(baeume=()):
    ny = nx = 40
    geb = np.zeros((ny, nx)); geb[18:22, 18:22] = 10.0                  # 10-m-Würfel in der Mitte
    boden = np.full((ny, nx), 3); boden[geb > 0] = 0
    return Standort("t", 50.9, 7.0, 25832, 0.0, 0.0, 1.0, geb, boden, np.full((ny, nx), 1), list(baeume))


class Schatten(unittest.TestCase):
    def test_gebaeude_sued_sonne_45(self):
        """Sonne im Süden, 45°: Schatten 10 m lang nach Norden (Zeile 0 = Norden)."""
        t = transmission(hof(), lade_katalog(), 45.0, 180.0)
        self.assertEqual(t[17, 20], 0.0)                                  # direkt nördlich
        self.assertEqual(t[10, 20], 0.0)                                  # 8 m nördlich der Kante
        self.assertEqual(t[5, 20], 1.0)                                   # 13 m: Sonne
        self.assertEqual(t[25, 20], 1.0)                                  # südlich: Sonne
        self.assertEqual(t[20, 20], 1.0)                                  # Dach: Sonne

    def test_nacht_und_krone(self):
        k = lade_katalog()
        self.assertEqual(transmission(hof(), k, -5.0, 0.0).max(), 0.0)
        b = Baum(10.5, 29.5, 12.0, 3.0, 4.0, "mittel", "test")           # Baum im Nordwesten (y nach Norden)
        t = transmission(hof([b]), k, 60.0, 180.0)
        unter = t[39 - 29 - 5, 10]                                        # 5 m nördlich: Strahl durch die Kronenmitte
        self.assertGreater(unter, 0.0)
        self.assertLess(unter, 0.9)                                       # Krone dämpft, aber nicht ganz


if __name__ == "__main__":
    unittest.main()
