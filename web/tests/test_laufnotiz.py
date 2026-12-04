"""Notiz zum Lauf (laufnotiz.py): menschenlesbar, änderbar, außerhalb der Prüfsummen von Bericht und Ablage."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from klimacheck_web import ablegen, bericht, ergebnisse, export, laufnotiz as ln  # noqa: E402
from klimacheck_web.speicher import Speicher  # noqa: E402
from test_ablegen import falscher_export, fertig  # noqa: E402
from test_bericht import falsches_feld, falsches_meta  # noqa: E402


def speicher(jobs: Path, daten: Path):
    o = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=daten), log=[])
    o.protokolliere = lambda a, **d: o.log.append((a, d))
    for n in ("_fall", "_lauf_bericht_quelle", "lauf_notiz", "lauf_notiz_schreiben", "lauf_bericht_datei"):
        setattr(o, n, getattr(Speicher, n).__get__(o))
    return o


class Format(unittest.TestCase):
    def test_rundlauf_und_kopfzeilen_im_text(self):
        for text, zweck, tags in (("Vergleich alt/neu\nzweite Zeile", "Bezugsfall", ["wandfix", " ist "]),
                                  ("Zweck: steht im Text", "", []), ("# Überschrift\nmehr", "x", ["a", "a"])):
            t, z, g = ln.pruefen(text, zweck, tags)
            self.assertEqual(ln.lesen_text(ln.format_text("f", t, z, g)), {"zweck": z, "tags": g, "text": t})
        self.assertEqual(ln.pruefen("", "", [" a ", "a", "b  c"])[2], ["a", "b c"])

    def test_handgeschriebene_datei_und_grenzen(self):
        self.assertEqual(ln.lesen_text("Zweck: Test\nTags: x, y\n\nText"), {"zweck": "Test", "tags": ["x", "y"], "text": "Text"})
        self.assertEqual(ln.lesen_text("nur Text")["text"], "nur Text")
        self.assertEqual(ln.kurz("\n\n# Titel\nRest"), "Titel")
        with self.assertRaises(ValueError):
            ln.pruefen("x" * (ln.TEXT_MAX + 1), "", [])
        with self.assertRaises(ValueError):
            ln.pruefen("", "z" * 81, [])
        with self.assertRaises(ValueError):
            ln.pruefen("", "", [f"t{i}" for i in range(21)])


@mock.patch.object(ergebnisse, "feld", falsches_feld)
@mock.patch.object(ergebnisse, "meta", falsches_meta)
@mock.patch.object(export, "exportieren", falscher_export)
class Ablauf(unittest.TestCase):
    def test_notiz_aendern_bricht_keine_pruefsumme(self):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t); jobs, daten = t / "JOBS", t / "daten"
            (daten / "projekte" / "s").mkdir(parents=True)
            j = fertig(jobs, "a")
            (j / "a_kennzeichnung.json").write_text(json.dumps({"zweck": "Bezugsfall", "tags": ["istzustand"]}))
            sp = speicher(jobs, daten)
            leer = sp.lauf_notiz("a")
            self.assertEqual((leer["vorhanden"], leer["kennzeichnung"]["zweck"], leer["bericht"]), (False, "Bezugsfall", False))
            sp.lauf_notiz_schreiben("a", "erste Fassung", "Vergleich", ["wandfix"])
            self.assertIn("Zweck: Vergleich", (j / "a_notiz.md").read_text())
            bericht.bericht(j, "a")
            self.assertNotIn("a_notiz.md", json.loads((j / "a_bericht.json").read_text())["lauf"]["pruefsummen"])
            r = ablegen.ablegen(sp, "a")
            ziel = Path(r["ziel"])
            self.assertEqual((ziel / "notiz.md").read_text(), (j / "a_notiz.md").read_text())
            self.assertNotIn("notiz.md", json.loads((ziel / "ablage.json").read_text())["dateien"])
            berichte = {sprache: sp.lauf_bericht_datei("a", sprache=sprache) for sprache in ("de", "en")}
            vorher = {sprache: datei.read_bytes() for sprache, datei in berichte.items()}
            n = sp.lauf_notiz_schreiben("a", "zweite Fassung", "Vergleich", ["wandfix", "duplikat"])
            self.assertEqual((n["text"], n["tags"], n["bericht"]), ("zweite Fassung", ["wandfix", "duplikat"], True))
            self.assertIn("zweite Fassung", (ziel / "notiz.md").read_text())        # Ablage folgt der Änderung
            for sprache, datei in berichte.items():
                self.assertEqual(sp.lauf_bericht_datei("a", sprache=sprache), datei)
                self.assertEqual(datei.read_bytes(), vorher[sprache])
            self.assertEqual(sp.log[-1][0], "lauf_notiz")
            with self.assertRaises(ValueError):
                sp.lauf_notiz("../a")
