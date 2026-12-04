"""Instanzhinweise und Fassungswechsel mit eigenen Dateien, ohne HTTP-Server."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starlette.requests import Request
from klimacheck_web import benutzer, server


class Datenschutzhinweise(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.ordner = Path(temp.name)
        self.de = self.ordner / "datenschutz.html"
        self.en = self.ordner / "datenschutz.en.html"
        self.de.write_text("<p>Testbetreiber</p>", encoding="utf-8")
        env = patch.dict(os.environ, {"KC_DATENSCHUTZ": str(self.ordner)})
        env.start()
        self.addCleanup(env.stop)

    def test_sprachwahl_und_deutscher_rueckfall(self):
        self.assertEqual(benutzer.datenschutz_datei("de"), self.de)
        self.assertEqual(benutzer.datenschutz_datei("en"), self.de)
        self.en.write_text("<p>Test provider</p>", encoding="utf-8")
        self.assertEqual(benutzer.datenschutz_datei("en"), self.en)
        self.assertEqual(benutzer.datenschutz_datei("de"), self.de)
        self.assertEqual(benutzer.datenschutz_datei("unbekannt"), self.de)

    def test_jede_ausgelieferte_fassung_bestimmt_die_kenntnisnahme(self):
        self.en.write_text("English v1", encoding="utf-8")
        erste = benutzer.hinweise_fassung()
        self.en.write_text("English v2", encoding="utf-8")
        self.assertNotEqual(benutzer.hinweise_fassung(), erste)
        self.en.write_text("English v1", encoding="utf-8")
        self.assertEqual(benutzer.hinweise_fassung(), erste)
        self.de.write_text("Deutsch v2", encoding="utf-8")
        self.assertNotEqual(benutzer.hinweise_fassung(), erste)

    def test_route_verwendet_instanzdatei_und_meldet_fehlende_hinweise(self):
        request = Request({"type": "http", "headers": []})
        self.assertEqual(Path(server.datenschutz_seite(request, "en").path), self.de)
        self.en.write_text("English", encoding="utf-8")
        self.assertEqual(Path(server.datenschutz_seite(request, "en").path), self.en)
        self.de.unlink()
        response = server.datenschutz_seite(request, "de")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertEqual(benutzer.hinweise_fassung(), "fehlt")
