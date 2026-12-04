"""Berichtsbau schützt neuere Redaktion und bestehende PDFs vor überholten Builds."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SKRIPT = Path(__file__).resolve().parents[2] / "docs/methodenbericht/scripts/berichte_bauen.py"
spec = importlib.util.spec_from_file_location("berichte_bauen", SKRIPT)
bau = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bau)


class Berichtsbau(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.ordner = Path(self.tmp.name)
        self.de = self.ordner / "Bericht.de.md"
        self.de.write_text("Aktuelle Redaktion\n")
        h = hashlib.sha256(self.de.read_bytes()).hexdigest()
        (self.ordner / "Bericht.md").write_text(f"<!-- source-sha256: {h} -->\nCurrent text\n")
        self.ziel = self.ordner / "ausgabe"
        self.ziel.mkdir()
        for name in bau.PDFS.values():
            (self.ziel / name).write_bytes(b"bisheriges PDF")

    def pandoc(self, befehl, *, cwd, check):
        # Ersatz für den externen Renderer; geprüft wird die Übernahme seiner Ausgaben.
        Path(befehl[-1]).write_bytes(b"%PDF-neu")

    def test_geaenderte_redaktion_sperrt_bau(self):
        self.de.write_text("Neuere manuelle Redaktion\n")
        with patch.object(bau.subprocess, "run") as pandoc, self.assertRaisesRegex(ValueError, "abgleichen"):
            bau.bauen(self.ordner, self.ziel)
        pandoc.assert_not_called()
        self.assertTrue(all((self.ziel / name).read_bytes() == b"bisheriges PDF" for name in bau.PDFS.values()))

    def test_redaktion_waehrend_des_baus_bleibt_erhalten(self):
        def redaktion(*args, **kwargs):
            self.pandoc(*args, **kwargs)
            self.de.write_text("Während des Baus redigiert\n")
        with patch.object(bau.subprocess, "run", side_effect=redaktion), self.assertRaisesRegex(ValueError, "während des Baus"):
            bau.bauen(self.ordner, self.ziel)
        self.assertEqual(self.de.read_text(), "Während des Baus redigiert\n")
        self.assertTrue(all((self.ziel / name).read_bytes() == b"bisheriges PDF" for name in bau.PDFS.values()))

    def test_fehlgeschlagener_zweiter_bau_ersetzt_keine_pdfs(self):
        def pandoc(*args, **kwargs):
            if args[0][1] == "Bericht.md":
                raise bau.subprocess.CalledProcessError(1, args[0])
            self.pandoc(*args, **kwargs)
        with patch.object(bau.subprocess, "run", side_effect=pandoc), self.assertRaises(bau.subprocess.CalledProcessError):
            bau.bauen(self.ordner, self.ziel)
        self.assertTrue(all((self.ziel / name).read_bytes() == b"bisheriges PDF" for name in bau.PDFS.values()))

    def test_quellstand_und_pdf_manipulation_erkennen(self):
        with patch.object(bau.subprocess, "run", side_effect=self.pandoc):
            bau.bauen(self.ordner, self.ziel)
        bau.pruefen(self.ordner, self.ziel)
        pdf = self.ziel / next(iter(bau.PDFS.values()))
        pdf.write_bytes(b"veraendert")
        with self.assertRaisesRegex(ValueError, "PDFs"):
            bau.pruefen(self.ordner, self.ziel)
