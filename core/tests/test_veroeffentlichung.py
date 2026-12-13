"""Interne Unterlagen bleiben aus der Veröffentlichung (Projektleiter 13.12.2026).

`docs/veroeffentlichung-ausschluss.txt` nennt, was nicht in die Veröffentlichungskopie geht (Release-Ablauf in
STATE, Schritt 3). Die Doku-Prüfung lässt keine Verweise aus veröffentlichten Dateien auf Ausgeschlossenes zu.
"""
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import pruefe_dokumentation as pd  # noqa: E402


class Ausschluss(unittest.TestCase):
    def test_pruefvermerk_intern(self):
        self.assertIn("docs/intern/", pd.ausschluss(REPO))
        self.assertTrue((REPO / "docs/intern/datenschutz-pruefvermerk.md").is_file())
        self.assertFalse((REPO / "docs/web/de/datenschutz-pruefvermerk.md").exists())

    def test_repository_ohne_verstoss(self):
        self.assertEqual(pd.ausschlussverstoesse(REPO), [])

    def test_verweis_aus_veroeffentlichter_datei_wird_gemeldet(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            (r / "docs/intern").mkdir(parents=True)
            (r / "docs/web/de").mkdir(parents=True)
            (r / "docs/veroeffentlichung-ausschluss.txt").write_text("# intern\ndocs/intern/\nnotizen.md\n")
            (r / "docs/intern/vermerk.md").write_text("[zurück](../web/de/seite.md)\n")       # intern -> öffentlich: erlaubt
            (r / "notizen.md").write_text("x\n")
            (r / "docs/web/de/seite.md").write_text("[Vermerk](../../intern/vermerk.md#abschnitt) und "
                                                    "<a href=\"../../../notizen.md\">n</a>\n")
            (r / "README.md").write_text("[ok](docs/web/de/seite.md) [nicht](docs/intern/vermerk.md)\n")
            befunde = pd.ausschlussverstoesse(r)
            self.assertEqual(sorted(befunde), [
                "README.md: Verweis auf nicht veröffentlichte Datei docs/intern/vermerk.md",
                "docs/web/de/seite.md: Verweis auf nicht veröffentlichte Datei docs/intern/vermerk.md",
                "docs/web/de/seite.md: Verweis auf nicht veröffentlichte Datei notizen.md",
            ])


if __name__ == "__main__":
    unittest.main()
