"""Schritt C: Der Installer legt bei der Ersteinrichtung ausdrücklich eine leere Zugangsdatei im Zugangsmodell 3 an.

Eine vorhandene Datei bleibt Byte für Byte unberührt; der Rechenknoten bekommt keine. Ohne Datei startet der Webdienst
nicht (web/starten.sh, benutzer.startpruefung).
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "install")]
import konfiguration  # noqa: E402
from klimacheck_web import benutzer, zugaenge  # noqa: E402


class Zugangsdatei(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.datei = self.r / "privat/benutzer_profile.json"

    def anlegen(self, rolle="gesamt", **env):
        werte = {"KC_ROLLE": rolle, "KC_BENUTZER": str(self.datei), "KC_SPRACHE": "de", **env}
        with patch.dict(os.environ, werte):
            return konfiguration.zugangsdatei_anlegen()

    def test_ersteinrichtung_legt_leeres_modell3_an(self):
        for rolle in ("gesamt", "web"):
            with self.subTest(rolle=rolle):
                self.datei.unlink(missing_ok=True)
                self.assertEqual(self.anlegen(rolle), self.datei)
                d = json.loads(self.datei.read_text())
                self.assertEqual(d, zugaenge.leer())
                self.assertEqual(self.datei.stat().st_mode & 0o777, 0o600)
                self.assertIsNone(benutzer.befund(self.datei))              # besteht die Startprüfung

    def test_vorhandene_datei_bleibt_unberuehrt(self):
        self.datei.parent.mkdir()
        for inhalt in ('{"version": 2, "zugaenge": {}}', '{"benutzer": {}}', "{kaputt"):
            with self.subTest(inhalt=inhalt):
                self.datei.write_text(inhalt)
                vorher = self.datei.stat().st_mtime_ns
                self.assertIsNone(self.anlegen())
                self.assertEqual(self.datei.read_text(), inhalt)
                self.assertEqual(self.datei.stat().st_mtime_ns, vorher)

    def test_symlink_wird_nicht_ersetzt(self):
        self.datei.parent.mkdir()
        ziel = self.r / "anderswo.json"
        self.datei.symlink_to(ziel)
        self.assertIsNone(self.anlegen())
        self.assertFalse(ziel.exists())

    def test_rechenknoten_ohne_zugangsdatei(self):
        self.assertIsNone(self.anlegen("rechner"))
        self.assertFalse(self.datei.exists())

    def test_vorgabepfad_wie_der_webdienst(self):
        with patch.dict(os.environ, {"HOME": str(self.r)}):
            os.environ.pop("KC_BENUTZER", None)
            with patch.dict(os.environ, {"KC_ROLLE": "gesamt"}):
                datei = konfiguration.zugangsdatei_anlegen()
            self.assertEqual(datei, self.r / ".config/klimacheck/benutzer_profile.json")
            self.assertEqual(benutzer.datei_pfad(), datei)

    def test_umgebungsschritt_ruft_die_anlage(self):
        quelltext = Path(konfiguration.__file__).read_text(encoding="utf-8")
        schritt = quelltext[quelltext.index('elif args.aktion == "umgebung":'):quelltext.index('elif args.aktion == "dienst":')]
        self.assertIn("zugangsdatei_anlegen()", schritt)


if __name__ == "__main__":
    unittest.main()
