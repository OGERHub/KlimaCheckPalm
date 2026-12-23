"""scripts/codeliste.py überschreibt eine vorhandene CSV nur mit --ersetzen (Projektleiter 23.12.2026)."""
from contextlib import redirect_stdout
import io
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import codeliste  # noqa: E402


class Codeliste(unittest.TestCase):
    def test_vorhandene_csv_nur_mit_ersetzen(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch.object(codeliste, "aus_code", return_value={}):
            os.environ.pop("KC_DATEN", None)
            csv = Path(t) / "codeliste.csv"
            csv.write_text("alt\n")
            with redirect_stdout(io.StringIO()) as aus:
                self.assertEqual(codeliste.main(["--csv", str(csv)]), 2)
            self.assertEqual(csv.read_text(), "alt\n")                       # unverändert
            self.assertIn("--ersetzen", aus.getvalue())
            with redirect_stdout(io.StringIO()):
                self.assertEqual(codeliste.main(["--csv", str(csv), "--ersetzen"]), 0)
            self.assertTrue(csv.read_text().startswith("code_1_0,"))
            neu = Path(t) / "neu.csv"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(codeliste.main(["--csv", str(neu)]), 0)      # neue Datei ohne Schalter
            self.assertTrue(neu.exists())


if __name__ == "__main__":
    unittest.main()
