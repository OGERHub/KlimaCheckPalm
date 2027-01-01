"""Planungswerkzeug: analytische Geometrie, historische Tabelle und leeres Fenster.

Keine Aussage über die astronomische Güte der Sonnenformel oder die
Konvergenz einer PALM-Domain. Es werden keine PALM-Läufe gestartet.
"""
import math
import subprocess
import sys
import unittest
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "validation/palm"))
import schattenreichweite as sk  # noqa: E402


class Schattenreichweite(unittest.TestCase):
    def test_vier_himmelsrichtungen_bei_45_grad(self):
        # Bei 45° ist der Schatten genau so lang wie das Hindernis hoch.
        with patch.object(sk, "sonne", side_effect=[(45, a) for a in [0, 90, 180, 270]]):
            r, f = sk.reichweite(50, 7, date(2026, 6, 21), schritt_min=360)
        self.assertEqual(f, (0, 18))
        for wert in r.values():
            self.assertAlmostEqual(wert, 1, places=12)

    def test_nur_zeiten_ab_mindesthoehe_zaehlen(self):
        with patch.object(sk, "sonne", side_effect=[(20, 90), (45, 90)]):
            r, f = sk.reichweite(50, 7, date(2026, 6, 21), mindest=30, schritt_min=720)
        self.assertEqual(f, (12, 12))
        self.assertAlmostEqual(r["ost"], 1, places=12)
        self.assertEqual(r["west"], 0)
        self.assertLess(r["nord"], 1e-12)
        self.assertEqual(r["sued"], 0)

    def test_grenzhoehe_zaehlt_mit(self):
        with patch.object(sk, "sonne", return_value=(30, 180)):
            r, _ = sk.reichweite(50, 7, date(2026, 6, 21), mindest=30)
        self.assertAlmostEqual(r["sued"], math.sqrt(3), places=12)

    def test_historische_tabelle_koeln_in_utc_und_sommerzeit(self):
        for tag, utc, sommer, faktor in [
            (date(2026, 6, 21), [6.9, 16.3], [8.9, 18.3], [1.68, 0.52, 1.72, 0.02]),
            (date(2026, 7, 20), [7.2, 16.1], [9.2, 18.1], [1.70, 0.58, 1.69, 0]),
            (date(2026, 9, 1), [8.1, 14.9], [10.1, 16.9], [1.55, 0.91, 1.50, 0]),
        ]:
            with self.subTest(tag=tag):
                r, f = sk.reichweite(50.94, 6.96, tag)
                for versatz, fenster in [(0, utc), (2, sommer)]:
                    gerundet = [float(Decimal(str(v + versatz)).quantize(
                        Decimal("0.1"), rounding=ROUND_HALF_UP)) for v in f]
                    self.assertEqual(gerundet, fenster)
                self.assertEqual([round(r[k], 2) for k in ["ost", "sued", "west", "nord"]], faktor)

    def test_wintertag_ohne_fenster_bis_zur_kommandozeile(self):
        r, f = sk.reichweite(50.94, 6.96, date(2026, 12, 21), 30)
        self.assertIsNone(f)
        self.assertEqual(set(r.values()), {0})
        prozess = subprocess.run([sys.executable, "-B", str(REPO / "validation/palm/schattenreichweite.py"),
                                  "--tag", "2026-12-21"], capture_output=True, text=True, timeout=10)
        self.assertEqual(prozess.returncode, 0, prozess.stderr)
        self.assertIn("Kein Zeitfenster", prozess.stdout)
        self.assertEqual(prozess.stderr, "")


if __name__ == "__main__":
    unittest.main()
