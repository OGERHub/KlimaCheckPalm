"""Metadatenvertrag: freie Kategorien, Herkunft und begrenzte Eingaben."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core.laufkennzeichnung import erstellen, lesen, pruefen


class Kennzeichnung(unittest.TestCase):
    def test_freie_kategorien_und_unabhaengige_kopie(self):
        tags = ["  neue Frage ", "NEUE FRAGE", "bäume"]
        k = erstellen("hof", zweck="Freie Fragestellung", tags=tags)
        tags.clear()
        self.assertEqual(k["tags"], ["neue frage", "bäume"])
        self.assertEqual(lesen(k), k)
        self.assertEqual(k["automatisch"], {"zweck": False, "tags": False})
        self.assertEqual(erstellen("hof", tags=[])["tags"], [])

    def test_massnahmentypen_ohne_erfundene_entsiegelung(self):
        k = erstellen("hof", szenario="plan", typen=["belag", "baum", "palm_baum", "neuer_typ"], ensemble=1)
        self.assertEqual(k["zweck"], "Streuungsanalyse")
        self.assertEqual(k["tags"], ["beläge", "bäume", "neuer_typ", "les-streuung"])
        self.assertNotIn("entsiegelung", k["tags"])

    def test_ungueltig(self):
        for kw in ({"zweck": ""}, {"zweck": "x"*81}, {"tags": "baum"}, {"tags": ["x"]*21},
                   {"tags": ["<script>"]}, {"tags": [None]}, {"tags": ["mit\nUmbruch"]}):
            with self.subTest(kw=kw), self.assertRaises(ValueError):
                pruefen(**kw)
        for d in ({}, {"version": 2}, {"version": 1, "domain": "hof", "tags": []}):
            with self.assertRaises(ValueError):
                lesen(d)
