"""Sprachmodul (ADR 0005, docs/i18n/sprachmodul-plan.md): Form der Sprachdateien und Abdeckung von Schicht 4.

Geprüft werden je Sprachdatei doppelte Schlüssel, Form von Schlüssel und Wert und gleiche Platzhalter wie im Deutschen;
für Deutsch außerdem, dass Schicht 4 die Fachdateien vollständig abdeckt und mit dem geprüften Bogen synchron ist.
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
PAKET = WEB / "klimacheck_web"
I18N = PAKET / "i18n"
SCHLUESSEL = re.compile(r"^[a-z_]+(\.[A-Za-z0-9_:\-]+)+$")
PLATZHALTER = re.compile(r"\{([a-z_][a-z0-9_]*)\}")


def lade(pfad: Path) -> dict:
    """JSON laden; doppelte Schlüssel sind ein Fehler (json.load behielte stillschweigend den letzten)."""
    def paare(liste):
        d = {}
        for k, v in liste:
            if k in d:
                raise ValueError(f"{pfad.name}: Schlüssel doppelt: {k}")
            d[k] = v
        return d
    return json.loads(pfad.read_text(encoding="utf-8"), object_pairs_hook=paare)


def formfehler(d: dict) -> list[str]:
    fehler = []
    for k, v in d.items():
        if not SCHLUESSEL.match(k):
            fehler.append(f"Schlüsselform: {k}")
        if not isinstance(v, str) or not v.strip():
            fehler.append(f"leer oder kein Text: {k}")
        elif re.sub(PLATZHALTER, "", v).count("{") or re.sub(PLATZHALTER, "", v).count("}"):
            fehler.append(f"ungültiger Platzhalter: {k}")
    return fehler


def platzhalterfehler(de: dict, andere: dict) -> list[str]:
    fehler = [f"nicht im Deutschen: {k}" for k in andere if k not in de]
    for k, v in andere.items():
        if k in de and set(PLATZHALTER.findall(v)) != set(PLATZHALTER.findall(de[k])):
            fehler.append(f"Platzhalter weichen ab: {k}")
    return fehler


class Pruefregeln(unittest.TestCase):
    """Die Prüfregeln selbst erkennen die Fehler, für die sie da sind."""

    def test_doppelt(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "xx.json"
            p.write_text('{"a.b": "x", "a.b": "y"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                lade(p)

    def test_form_und_platzhalter(self):
        self.assertEqual(formfehler({"msg.ok": "Datei {name} fehlt"}), [])
        self.assertTrue(formfehler({"Msg ok": "x"}))
        self.assertTrue(formfehler({"msg.ok": ""}))
        self.assertTrue(formfehler({"msg.ok": "Datei {Name fehlt"}))
        de = {"msg.file_missing": "Datei {name} fehlt"}
        self.assertEqual(platzhalterfehler(de, {"msg.file_missing": "File {name} missing"}), [])
        self.assertTrue(platzhalterfehler(de, {"msg.file_missing": "File {material} missing"}))
        self.assertTrue(platzhalterfehler(de, {"msg.other": "x"}))


class Sprachdateien(unittest.TestCase):
    def setUp(self):
        self.de = lade(I18N / "de.json")

    def test_form(self):
        for p in sorted(I18N.glob("*.json")):
            with self.subTest(datei=p.name):
                self.assertEqual(formfehler(lade(p)), [])

    def test_andere_sprachen_wie_deutsch(self):
        for p in sorted(I18N.glob("*.json")):
            if p.name != "de.json":
                with self.subTest(datei=p.name):
                    self.assertEqual(platzhalterfehler(self.de, lade(p)), [])


class Schicht4Abdeckung(unittest.TestCase):
    """Jeder Eintrag der Fachdateien hat seinen Schlüssel (Bogen sprachmodul-1-wertelisten.md)."""

    def setUp(self):
        self.de = lade(I18N / "de.json")

    def test_groessen(self):
        g = json.loads((PAKET / "groessen.json").read_text(encoding="utf-8"))["groessen"]
        for k, v in g.items():
            self.assertIn(f"quantity.{k}.title", self.de)
            if v.get("erklaerung"):
                self.assertEqual(self.de.get(f"quantity.{k}.explanation"), v["erklaerung"], k)
        gruppen = {v for k, v in self.de.items() if k.startswith("quantity_group.")}
        self.assertEqual(gruppen, {v["gruppe"] for v in g.values()})
        varianten = [k for k in self.de if k.startswith("quantity.variant.")]
        sonder = [k for k in ("quantity.wind.title_prescribed", "quantity.theta.title_lowest_level") if k in self.de]
        self.assertEqual(len(varianten) + len(sonder), 8)
        for k in self.de:
            if k.startswith("quantity.") and k.endswith(".title"):
                self.assertNotRegex(self.de[k], r"\(.*\)$", f"{k}: Titel ohne Einheit")

    def test_felder(self):
        p = json.loads((PAKET / "parameter.json").read_text(encoding="utf-8"))["felder"]
        felder = {k.rsplit(".", 1)[0] for k in self.de if k.startswith("field.")}
        self.assertEqual(len(felder), len(p))
        for f in felder:
            for teil in ("title", "short", "text"):
                self.assertIn(f"{f}.{teil}", self.de)
        self.assertEqual({(self.de[f + ".title"], self.de[f + ".short"], self.de[f + ".text"]) for f in felder},
                         {(v["titel"], v["kurz"], v["text"]) for v in p.values()})

    def test_baumnamen(self):
        n = json.loads((PAKET / "baumnamen.json").read_text(encoding="utf-8"))
        for gattung, name in n.items():
            self.assertEqual(self.de.get(f"species.{gattung}.name"), name, gattung)
        self.assertEqual(len([k for k in self.de if k.startswith("species.")]), len(n))

    def test_synchron_mit_bogen(self):
        r = subprocess.run([sys.executable, str(WEB.parent / "scripts" / "sprachmodul_schicht4.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
