import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import envimet_wirksamkeit as W  # noqa: E402


class Wirksamkeit(unittest.TestCase):
    def test_dicke_schicht_wie_halbraum(self):
        # sehr dicke Schicht: Admittanz = Wärmeeindringkoeffizient * sqrt(omega)
        lam, rhoc = 1.65, 2.2e6
        y = W.boden([{"dicke": 2.0, "lambda": lam, "rho_c": rhoc}])["Y_oberflaeche"]
        self.assertAlmostEqual(y, math.sqrt(lam * rhoc * W.OMEGA), delta=0.01 * y)

    def test_u_wert(self):
        s = [{"dicke": 0.01, "lambda": 0.56, "rho_c": 1.35e6}, {"dicke": 0.12, "lambda": 0.036, "rho_c": 0.1176e6},
             {"dicke": 0.18, "lambda": 1.65, "rho_c": 2.2e6}]
        r = W.bauteil(s, W.RSI_WAND)
        self.assertAlmostEqual(r["U"], 1 / (0.04 + 0.01 / 0.56 + 0.12 / 0.036 + 0.18 / 1.65 + 0.13), places=6)
        self.assertLess(r["U"], 0.28)          # GModG-Referenz Außenwand
        self.assertLess(r["Daempfung_f"], 1)


if __name__ == "__main__":
    unittest.main()
