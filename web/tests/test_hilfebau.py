"""Hilfebau: echte Quellen, festgelegte Materialwerte und ausbleibende Teilausgaben."""
import os
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))
sys.path.insert(0, str(REPO / "web"))
from web import hilfe_bauen as hb


class Hilfebau(unittest.TestCase):
    def test_echte_ausgaben_sind_unabhaengig_von_der_sprachreihenfolge(self):
        sprachen = hb.sprachmodul.sprachen()
        with patch.object(Path, "write_bytes") as schreiben:
            a = hb.erzeuge_ausgaben()
            with patch.object(hb.sprachmodul, "sprachen", return_value=dict(reversed(list(sprachen.items())))):
                b = hb.erzeuge_ausgaben()
        schreiben.assert_not_called()
        self.assertEqual(a, b)
        self.assertEqual({p.name for p in a}, {
            "hilfe.html", "hilfe.en.html", "hilfe_admin.html", "hilfe_admin.en.html",
            "datenschutz.html", "datenschutz.en.html",
        })

    def test_folgezeile_gehoert_zum_listenpunkt(self):
        """Folgezeilen mit zwei oder drei Leerzeichen gehören zum Listenpunkt, ohne <p> dazwischen (creu 24.12.2026);
        Zwischenüberschrift, Tabelle und Absatz nach einer Leerzeile bleiben eigene Blöcke."""
        for einzug in ("  ", "   "):
            with self.subTest(einzug=len(einzug)):
                h = hb.umsetzen(f"- Erster Teil des Satzes\n{einzug}und sein Ende.\n- Zweiter Punkt\n\nAbsatz danach.\n"
                                f"\n1. Schritt mit\n{einzug}Fortsetzung\n\n### Titel\n\n| a | b |\n|---|---|\n| 1 | 2 |\n")
                self.assertIn("<li>Erster Teil des Satzes und sein Ende.", h)
                self.assertIn("<li>Schritt mit Fortsetzung", h)
                self.assertNotRegex(h, r"<li>[^\n]*\n<p>")
                self.assertIn("<p>Absatz danach.</p>", h)
                self.assertIn("<h3", h)
                self.assertIn("<table>", h)

    def test_granitwerte_entsprechen_der_festlegung_block_a(self):
        # DECISIONS.md, Primärbelege Materialkatalog Block A vom 15.12.2026.
        ausgaben = hb.erzeuge_ausgaben()
        for datei, fahrbahn, parktasche, werte in (
            ("hilfe.html", "Granit-Fahrbahn", "Granit-Parktasche", ("0,28", "0,22")),
            ("hilfe.en.html", "Granite roadway", "Granite parking bay", ("0.28", "0.22")),
        ):
            text = ausgaben[hb.ZIEL.with_name(datei)].decode("utf-8")
            for name, wert in zip((fahrbahn, parktasche), werte):
                with self.subTest(datei=datei, material=name):
                    zeile = re.search(r"<tr><td>" + re.escape(name) + r"</td>(.*?)</tr>", text).group(1)
                    self.assertEqual(re.findall(r"<td>(.*?)</td>", zeile)[2], wert)

    def test_spaeter_renderfehler_schreibt_keine_teilausgabe(self):
        with patch.object(hb, "adminseite", side_effect=ValueError("Abbruch")), \
                patch.object(Path, "write_bytes") as schreiben:
            with self.assertRaisesRegex(ValueError, "Abbruch"):
                hb.main([])
        schreiben.assert_not_called()
        self.assertIsNone(hb._AUSGABEN)

    def test_quellaenderung_waehrend_des_baus_verhindert_schreiben(self):
        with patch.object(hb, "quellstand", side_effect=["vorher", "nachher"]), \
                patch.object(Path, "write_bytes") as schreiben:
            with self.assertRaisesRegex(SystemExit, "Quellen|Hilfequellen"):
                hb.main([])
        schreiben.assert_not_called()

    def test_pruefen_meldet_veraltete_ausgabe_ohne_schreiben(self):
        original = Path.read_bytes

        def lesen(p):
            if p == hb.ZIEL:
                return b"veraltete Ausgabe"
            return original(p)

        with patch.object(Path, "read_bytes", lesen), patch.object(Path, "write_bytes") as schreiben:
            with self.assertRaisesRegex(SystemExit, "Hilfeausgabe fehlt oder ist veraltet"):
                hb.main(["--pruefen"])
        schreiben.assert_not_called()

    def test_unveraenderte_ausgaben_werden_nicht_neu_geschrieben(self):
        ausgaben = hb.erzeuge_ausgaben()
        original = Path.read_bytes

        def lesen(p):
            return ausgaben[p] if p in ausgaben else original(p)

        with patch.object(Path, "read_bytes", lesen), patch.object(Path, "write_bytes") as schreiben, \
                redirect_stdout(StringIO()):
            hb.schreibe_ausgaben(ausgaben)
        schreiben.assert_not_called()


class HilfebauMitDateien(unittest.TestCase):
    """Echte Ausgabedateien in einem Arbeitsordner unter out/ (von git ignoriert, nicht /tmp)."""

    def setUp(self):
        basis = REPO / "out"
        basis.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(prefix="hilfebau-", dir=basis)
        self.addCleanup(tmp.cleanup)
        self.ordner = Path(tmp.name)
        ziel = patch.object(hb, "ZIEL", self.ordner / "hilfe.html")
        ziel.start()
        self.addCleanup(ziel.stop)

    def main(self, *argv):
        with redirect_stdout(StringIO()) as aus:
            hb.main(list(argv))
        return aus.getvalue()

    def stand(self):
        return {p.name: (p.stat().st_mtime_ns, p.read_bytes()) for p in sorted(self.ordner.iterdir())}

    def test_zweiter_lauf_ohne_quellaenderung_schreibt_keine_datei_neu(self):
        self.main()
        vorher = self.stand()
        self.assertEqual(len(vorher), 6)
        for p in self.ordner.iterdir():                       # mtime-Auflösung des Dateisystems ausschließen
            os.utime(p, ns=(1_000_000_000, 1_000_000_000))
        vorher = self.stand()
        aus = self.main()
        self.assertEqual(self.stand(), vorher)
        self.assertNotIn("geschrieben:", aus)
        self.assertEqual(aus.count("unverändert:"), 6)

    def test_pruefen_schreibt_nichts_und_meldet_veraltete_ausgaben(self):
        self.main()
        veraltet = self.ordner / "hilfe.en.html"
        veraltet.write_bytes(b"veraltet")
        (self.ordner / "datenschutz.html").unlink()
        vorher = self.stand()
        with self.assertRaises(SystemExit) as abbruch:
            self.main("--pruefen")
        self.assertNotIn(abbruch.exception.code, (0, None))     # Zeichenkette als Code: Interpreter endet mit 1
        self.assertIn(str(veraltet), str(abbruch.exception.code))
        self.assertIn("datenschutz.html", str(abbruch.exception.code))
        self.assertEqual(self.stand(), vorher)
        self.main()
        self.assertIn("6 Ausgaben entsprechen den Quellen", self.main("--pruefen"))

    def test_quellaenderung_waehrend_erzeuge_ausgaben_bricht_ohne_schreiben_ab(self):
        quelle = hb.DOKU / "de" / "anleitung.md"
        echt_lesen, echt_erzeugen = Path.read_bytes, hb.erzeuge_ausgaben
        geaendert = False

        def lesen(p):
            inhalt = echt_lesen(p)
            return inhalt + b"\nnachtraegliche Zeile\n" if geaendert and p == quelle else inhalt

        def erzeugen():
            nonlocal geaendert
            ausgaben = echt_erzeugen()
            geaendert = True                                  # Quelle ändert sich, während der Bau läuft
            return ausgaben

        self.assertIn(quelle, set(hb.DOKU.glob("*/anleitung.md")))
        with patch.object(Path, "read_bytes", lesen), patch.object(hb, "erzeuge_ausgaben", erzeugen):
            with self.assertRaisesRegex(SystemExit, "keine Ausgabe geschrieben"):
                self.main()
        self.assertTrue(geaendert)
        self.assertEqual(list(self.ordner.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
