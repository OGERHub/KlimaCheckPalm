"""Aufgabenordnung, Zugänglichkeit und erhaltene Aktionen der echten Kopfzeile."""
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path


PAKET = Path(__file__).resolve().parents[1] / "klimacheck_web"


class Kopf(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.knoten = []
        self.stapel = []

    def handle_starttag(self, tag, attrs):
        k = dict(tag=tag, attrs=dict(attrs), eltern=self.stapel.copy())
        self.knoten.append(k)
        if tag not in {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}:
            self.stapel.append(k)

    def handle_endtag(self, tag):
        for i in range(len(self.stapel) - 1, -1, -1):
            if self.stapel[i]["tag"] == tag:
                del self.stapel[i:]
                break


class Kopfzeile(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        text = (PAKET / "static/index.html").read_text(encoding="utf-8")
        cls.kopf = Kopf()
        cls.kopf.feed(text[text.index("<header"):text.index("</header>") + len("</header>")])

    def gruppe(self, k):
        return next((e["attrs"].get("data-i18n-aria-label") for e in reversed(k["eltern"])
                     if e["attrs"].get("role") == "group"), None)

    def test_arbeitsaktionen_und_anzeige_sind_getrennt_geordnet(self):
        erwartet = {
            "work": ["meinearbeit", "falleinstellen", "kursleitunglink", "lernpfadstart"],
            "display": ["stufebox", "stufe", "hilfeknoepfe"],
            "account": ["sprachwahl", "abmelden"],
            "management": ["adminlink"],
            "resources": ["neuigkeiten_oeffnen"],
        }
        for gruppe, ids in erwartet.items():
            with self.subTest(gruppe=gruppe):
                self.assertEqual([k["attrs"]["id"] for k in self.kopf.knoten
                                  if "id" in k["attrs"] and self.gruppe(k) == "ui.header." + gruppe], ids)
        arbeit = next(k for k in self.kopf.knoten if k["attrs"].get("id") == "meinearbeit")
        self.assertTrue(any("kopfwerkzeuge" in e["attrs"].get("class", "").split() for e in arbeit["eltern"]))

    def test_ziele_freigabemerkmale_und_eindeutige_kennungen_bleiben_erhalten(self):
        ids = [k["attrs"]["id"] for k in self.kopf.knoten if "id" in k["attrs"]]
        self.assertEqual(len(ids), len(set(ids)))
        nach_id = {k["attrs"].get("id"): k for k in self.kopf.knoten}
        for ident in ("meinearbeit", "falleinstellen", "kursleitunglink", "lernpfadstart", "neuigkeiten_oeffnen"):
            self.assertIn("hidden", nach_id[ident]["attrs"], ident)
        self.assertEqual(nach_id["stufe"]["tag"], "select")
        self.assertIn("data-sprachwahl-ohne-neuladen", nach_id["sprachwahl"]["attrs"])
        self.assertEqual(nach_id["hilfeknoepfe"]["attrs"]["type"], "checkbox")
        self.assertIn("checked", nach_id["hilfeknoepfe"]["attrs"])
        links = {k["attrs"]["href"]: k for k in self.kopf.knoten if k["tag"] == "a"}
        self.assertEqual(set(links), {"/hilfe", "/werkzeuge", "/admin", "/unterricht"})
        self.assertIn("nur-forschung", links["/werkzeuge"]["attrs"]["class"].split())
        self.assertEqual(links["/hilfe"]["attrs"]["target"], "_blank")
        self.assertEqual(links["/werkzeuge"]["attrs"]["target"], "_blank")
        self.assertEqual(self.gruppe(links["/hilfe"]), "ui.header.resources")
        self.assertEqual(self.gruppe(links["/werkzeuge"]), "ui.header.resources")

    def test_gruppen_sind_in_beiden_sprachen_beschriftet(self):
        gruppen = [k for k in self.kopf.knoten if k["attrs"].get("role") == "group"]
        self.assertEqual(len(gruppen), 5)
        for sprache in ("de", "en"):
            texte = json.loads((PAKET / f"i18n/{sprache}.json").read_text(encoding="utf-8"))
            for gruppe in gruppen:
                key = gruppe["attrs"]["data-i18n-aria-label"]
                with self.subTest(sprache=sprache, key=key):
                    self.assertTrue(texte[key].strip())
                    if sprache == "de":
                        self.assertEqual(gruppe["attrs"]["aria-label"], texte[key])
