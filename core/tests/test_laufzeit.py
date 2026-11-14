import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import laufzeit as lz  # noqa: E402


class Laufzeit(unittest.TestCase):
    def test_je_puffer(self):
        self.assertAlmostEqual(lz.rate(2), 1.6)
        self.assertAlmostEqual(lz.rate(5.0), 2.1)
        self.assertAlmostEqual(lz.rate(3.0), lz.WAND_JE_LES_MIN)        # ungemessen: Vorgabe
        self.assertAlmostEqual(lz.rate(None), lz.WAND_JE_LES_MIN)

    def test_messung_geht_vor(self):
        self.assertAlmostEqual(lz.rate(5, {5.0: 3.0}), 3.0)

    def test_schaetzung(self):
        self.assertAlmostEqual(lz.schaetzung_min(60, 2.0), lz.FEST_MIN + 96.0)
        self.assertAlmostEqual(lz.schaetzung_min(0), lz.FEST_MIN)


if __name__ == "__main__":
    unittest.main()
