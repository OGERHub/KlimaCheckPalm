"""Baumbibliothek (Literaturwerte je Gattung in der Materialdatenbank): nur Werte mit Literaturquelle aus
literatur.bib, Wertebereiche wie palm_csd."""
import re
import sys
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(WURZEL / "core"))
from klimacheck_core.palm_baum import bibliothek  # noqa: E402

BIB = (WURZEL / "docs/literatur/literatur.bib").read_text(encoding="utf-8")
SCHLUESSEL = set(re.findall(r"(?m)^@\w+\{([^,]+),", BIB))
GATTUNGEN = bibliothek()["gattungen"]


class Baumbibliothek(unittest.TestCase):
    def test_quellen_in_literatur(self):
        for g, e in GATTUNGEN.items():
            keys = re.findall(r"\b([a-z][a-z0-9_]*\d{4}[a-z]*)\b", e.get("quelle", ""))
            self.assertTrue(keys, f"{g}: keine Quelle")
            for k in keys:
                self.assertIn(k, SCHLUESSEL, f"{g}: {k} fehlt in literatur.bib")

    def test_gattungen_wie_bisher(self):
        # Stand der früheren baumbibliothek.json (12.11.2026): neun Gattungen, Linde LAI 3,64, Kronenform 1
        self.assertEqual(sorted(GATTUNGEN), sorted(["Tilia", "Robinia", "Acer", "Prunus", "Corylus", "Carpinus", "Fagus",
                                                    "Gleditsia", "Quercus"]))
        self.assertEqual((GATTUNGEN["Tilia"]["lai"], GATTUNGEN["Tilia"]["form"], GATTUNGEN["Tilia"]["art"]),
                         (3.64, 1, "Tilia cordata"))
        self.assertEqual(GATTUNGEN["Robinia"]["form"], 1)

    def test_wertebereiche(self):
        for g, e in GATTUNGEN.items():
            if "lai" in e:
                self.assertTrue(0 < e["lai"] < 15, g)
            if "form" in e:
                self.assertIn(e["form"], range(1, 7), g)


if __name__ == "__main__":
    unittest.main()
