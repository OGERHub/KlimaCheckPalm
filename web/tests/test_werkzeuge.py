"""Werkzeugseite: Einträge kommen vollständig aus docs/werkzeuge.md; Impressum aus JSON.

Fremder Bezug: die Zahl der Tabellenzeilen wird unabhängig vom Parser direkt aus der Markdown-Datei
gezählt (Zeilen mit | ohne Kopf- und Trennzeile je Tabelle)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent))
from klimacheck_web import werkzeuge as w  # noqa: E402


class TestWerkzeuge(unittest.TestCase):
    def test_alle_zeilen_der_doku(self):
        zeilen, in_tabelle, n = w.DOKU.read_text(encoding="utf-8").splitlines(), False, 0
        for z in zeilen:
            if z.startswith("|"):
                if not in_tabelle:
                    in_tabelle, kopf = True, 2      # Kopf und Trennzeile
                if kopf:
                    kopf -= 1
                else:
                    n += 1
            else:
                in_tabelle = False
        self.assertEqual(sum(len(g["eintraege"]) for g in w.werkzeuge()), n)

    def test_aufrufe_ohne_backticks_und_neue_skripte(self):
        alle = [e for g in w.werkzeuge() for e in g["eintraege"]]
        self.assertTrue(all("`" not in a for e in alle for a in e["aufrufe"]))
        namen = " ".join(e["werkzeug"] for e in alle)
        for s in ("standort_bauen.py", "station_antrieb.py", "envimet_standort.py", "antrieb_bauen.py", "dwd_cdc.py"):
            self.assertIn(s, namen)

    def test_rezepte(self):
        r = {x["name"]: x for x in w.rezepte()}
        self.assertIn("KAM_Liebigstrasse", r)
        self.assertTrue(r["KAM_Liebigstrasse"]["aufrufe"][0].endswith("--trocken"))
        self.assertIn("standort_bauen.py", r["KAM_Liebigstrasse"]["aufrufe"][0])
        self.assertIn("antrieb_bauen.py", r["steinmuehle_hitze_20260626-27"]["aufrufe"][1])

    def test_impressum(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "i.json"
            self.assertEqual(w.impressum(p), {})
            p.write_text(json.dumps({"name": "A", "web": "https://example.org", "kontakt": "", "x": 1}), encoding="utf-8")
            self.assertEqual(w.impressum(p), {"name": "A", "web": "https://example.org"})


if __name__ == "__main__":
    unittest.main()
