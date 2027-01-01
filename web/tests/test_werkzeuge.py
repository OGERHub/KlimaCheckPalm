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
        for s in ("standort_bauen.py", "station_antrieb.py", "antrieb_bauen.py", "dwd_cdc.py"):
            self.assertIn(s, namen)

    def test_englische_texte_fuer_alle_werkzeuge_mit_identischen_aufrufen(self):
        deutsch = w.werkzeuge()
        englisch = w.werkzeuge(sprache="en")
        self.assertEqual([g["titel"] for g in englisch],
                         ["Setup", "Site data", "Simulation", "Diagnostics and analysis", "Documentation",
                          "Completed experiment scripts (for reference)", "Methods report"])
        self.assertEqual(deutsch[0]["titel"], "Einrichtung")
        for gruppe_de, gruppe_en in zip(deutsch, englisch, strict=True):
            for de, en in zip(gruppe_de["eintraege"], gruppe_en["eintraege"], strict=True):
                with self.subTest(werkzeug=de["werkzeug"]):
                    self.assertTrue(en["zweck"])
                    self.assertNotEqual(de["zweck"], en["zweck"])
                    self.assertEqual(de["aufrufe"], en["aufrufe"])
                    self.assertEqual([d["ziel"] for d in de["doku"]], [d["ziel"] for d in en["doku"]])
        links = [d for g in englisch for e in g["eintraege"] for d in e["doku"]]
        self.assertTrue(any(d["href"] == "/hilfe#anleitung" and d["sprache"] == "en" for d in links))
        self.assertTrue(any(d["text"] == "Data storage" and d["sprache"] == "de" for d in links))

    def test_falltransfer_verlinkt_die_sprachlich_passende_adminhilfe(self):
        for sprache in ("de", "en"):
            with self.subTest(sprache=sprache):
                eintrag = next(e for g in w.werkzeuge(sprache=sprache)
                               for e in g["eintraege"] if e["werkzeug"].strip("`") == "scp")
                self.assertEqual(eintrag["doku"][0]["href"], "/hilfe/admin#admin-befehle")
                self.assertEqual(eintrag["doku"][0]["sprache"], sprache)

    def test_rezepte(self):
        with tempfile.TemporaryDirectory() as d:
            w0 = Path(d)
            p = w0 / "projekte" / "p1"
            (p / "basis").mkdir(parents=True); (p / "klima").mkdir()
            (p / "projekt.json").write_text(json.dumps({"titel": "T", "batch": "p1_a"}), encoding="utf-8")
            (p / "basis" / "standort.json").write_text(json.dumps({"name": "p1", "inx": "../eingaben/m.inx"}), encoding="utf-8")
            (p / "klima" / "antrieb_x.json").write_text(json.dumps({"name": "hitze", "station": "s", "ziel": "antrieb_x"}), encoding="utf-8")
            (p / "klima" / "kaputt.json").write_text("{", encoding="utf-8")
            r = {x["art"]: x for x in w.rezepte(w0)}
        self.assertEqual(set(r), {"projekt", "standort", "antrieb"})
        self.assertEqual(r["projekt"]["ziel"], "p1_a")
        self.assertIn("projekt.py p1 status", r["projekt"]["aufrufe"][0])
        self.assertTrue(r["standort"]["aufrufe"][0].endswith("--trocken"))
        self.assertIn("standort_bauen.py", r["standort"]["aufrufe"][0])
        self.assertEqual(r["standort"]["ziel"], "paket")
        self.assertIn("antrieb_bauen.py", r["antrieb"]["aufrufe"][1])
        self.assertEqual(r["antrieb"]["datei"], "daten:projekte/p1/klima/antrieb_x.json")
        self.assertEqual(w.rezepte(w0 / "fehlt"), [])

    def test_impressum(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "i.json"
            self.assertEqual(w.impressum(p), {})
            p.write_text(json.dumps({"name": "A", "web": "https://example.org", "kontakt": "", "x": 1}), encoding="utf-8")
            self.assertEqual(w.impressum(p), {"name": "A", "web": "https://example.org"})


if __name__ == "__main__":
    unittest.main()
