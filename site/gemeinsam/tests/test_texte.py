"""Ausgaben der Standortskripte folgen KC_SPRACHE (texte.T), sonst Deutsch."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import abruf_fortschritt  # noqa: E402
from texte import T  # noqa: E402


class Texte(unittest.TestCase):
    def test_sprache_aus_umgebung(self):
        with mock.patch.dict(os.environ, {"KC_SPRACHE": "en"}):
            self.assertEqual(T("cli.site.bytes_read", source="x", bytes=3), "Request x: 3 bytes read")
        with mock.patch.dict(os.environ, {"KC_SPRACHE": "de"}):
            self.assertEqual(T("cli.site.bytes_read", source="x", bytes=3), "Abruf x: 3 Bytes gelesen")

    def test_fortschritt_im_import_log(self):
        from contextlib import redirect_stdout
        from io import StringIO
        aus = StringIO()
        with mock.patch.dict(os.environ, {"KC_SPRACHE": "en"}), redirect_stdout(aus):
            os.environ.pop("KC_OPENDATA_FORTSCHRITT", None)
            abruf_fortschritt.fortschritt_melden("nrw.example", 11)
        self.assertEqual(aus.getvalue().strip(), "Request nrw.example: 11 bytes read")


if __name__ == "__main__":
    unittest.main()
