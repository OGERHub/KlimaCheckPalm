"""Baumbibliothek: nur Werte mit Literaturquelle aus literatur.bib, Wertebereiche wie palm_csd."""
import json
import re
import unittest
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
BIB = (WURZEL / "docs/literatur/literatur.bib").read_text(encoding="utf-8")
SCHLUESSEL = set(re.findall(r"(?m)^@\w+\{([^,]+),", BIB))
GATTUNGEN = json.loads((WURZEL / "core/klimacheck_core/baumbibliothek.json").read_text(encoding="utf-8"))["gattungen"]


class Baumbibliothek(unittest.TestCase):
    def test_quellen_in_literatur(self):
        for g, e in GATTUNGEN.items():
            keys = re.findall(r"\b([a-z][a-z0-9_]*\d{4}[a-z]*)\b", e.get("quelle", ""))
            self.assertTrue(keys, f"{g}: keine Quelle")
            for k in keys:
                self.assertIn(k, SCHLUESSEL, f"{g}: {k} fehlt in literatur.bib")

    def test_wertebereiche(self):
        for g, e in GATTUNGEN.items():
            if "lai" in e:
                self.assertTrue(0 < e["lai"] < 15, g)
            if "form" in e:
                self.assertIn(e["form"], range(1, 7), g)


if __name__ == "__main__":
    unittest.main()
