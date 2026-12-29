"""Prüfungen für Hilfe und Dokumentation (scripts/pruefe_aktualitaet.py, Stufe 1, creu 24.12.2026).

Je Prüfung A1 bis A7: ein erfundener Fund, eine erlaubte Ausnahme, ein neuer Befund (rot) und ein erledigter Befund
(rot) an einem kleinen Testbaum; dazu der Lauf am echten Repository gegen scripts/altlasten.json, ohne Netz und ohne
KC_DATEN, unter 20 s.
"""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
import pruefe_aktualitaet as pa  # noqa: E402

S = "web/klimacheck_web/static"
I = "web/klimacheck_web/i18n"


class Baum:
    """Kleiner Repository-Baum im temporären Ordner; alle Dateien gelten als versioniert."""

    def __init__(self, ordner: Path, dateien: dict[str, str], unversioniert=()):
        self.root = ordner
        for rel, text in dateien.items():
            p = ordner / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text, encoding="utf-8")
        self.git = set(dateien) - set(unversioniert)

    def quellen(self):
        return pa.Quellen(self.root, git_dateien=self.git)


def grundbaum(**mehr):
    de = {"field.x.radius.title": "Radius", "field.x.radius.text": "Kreisradius.",
          "ui.k.rechnen": "Rechnen", "ui.k.zu": "Schließen"}
    en = {"field.x.radius.title": "Radius", "field.x.radius.text": "Circle radius.",
          "ui.k.rechnen": "Compute", "ui.k.zu": "Close"}
    d = {
        "web/klimacheck_web/parameter.json": json.dumps({"felder": {"radius": {
            "text_key": "field.x.radius", "titel": "Radius", "kurz": "k", "text": "Kreisradius."}}}),
        f"{I}/de.json": json.dumps(de, ensure_ascii=False),
        f"{I}/en.json": json.dumps(en, ensure_ascii=False),
        f"{S}/index.html": "<html><body></body></html>",
        f"{S}/fallformular.js": "",
        "docs/web/de/anleitung.md": "# Anleitung\n",
        "docs/web/en/anleitung.md": "# Guide\n",
        "README.md": "# Test\n",
    }
    d.update(mehr)
    return d


class Testbaum(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.ordner = Path(self._tmp.name)

    def baum(self, unversioniert=(), **mehr):
        """Jeder Aufruf baut einen eigenen Baum (eigener Unterordner)."""
        dateien = grundbaum()
        dateien.update({k.replace("__", "/").replace("_DOT_", ".").replace("_DASH_", "-"): v for k, v in mehr.items()})
        self.zahl = getattr(self, "zahl", 0) + 1
        return Baum(self.ordner / str(self.zahl), dateien, unversioniert).quellen()

    def stellen(self, befunde):
        return {b.fundstelle for b in befunde}

    def rot_bei_neu_und_erledigt(self, pruefung, befund_q, ohne_q, **kw):
        """Altlastenliste mit dem Befund: ohne Befund → erledigt (rot); leere Liste mit Befund → neu (rot)."""
        befunde = getattr(pa, "pruefe_" + pruefung.lower())(befund_q, **kw)
        self.assertTrue(befunde)
        liste = [b.als_dict() for b in befunde]
        neu, erledigt = pa.vergleichen(befunde, [])
        self.assertEqual(neu, sorted(befunde))
        self.assertEqual(erledigt, [])
        neu, erledigt = pa.vergleichen(getattr(pa, "pruefe_" + pruefung.lower())(ohne_q, **kw), liste)
        self.assertEqual(neu, [])
        self.assertEqual({b.fundstelle for b in erledigt}, {b.fundstelle for b in befunde})


class A1IKnoepfe(Testbaum):
    SEITE = f"{S}__index_DOT_html"

    def test_fund_ausnahme_und_mechanismen(self):
        html = ('<label>Höhe <input id="h" type="number"></label>'
                '<label>Radius <input id="radius"></label>'          # parameterHilfe() mit parameter.json
                '<label>Breite <input id="b"></label><button class="ibtn" data-erkl="?b">i</button>'
                '<input id="laufsuche" type="search">'
                '<input type="hidden" id="v"><button id="los">Los</button>'
                '<script>parameterHilfe();function f(){const i=el("input");feldRahmen(i,"a")}'
                'function g(){const w=el("select")}</script>')
        q = self.baum(**{self.SEITE: html})
        with patch.dict(pa.AUSNAHMEN_A1, {f"{S}/index.html: input#laufsuche": "Suche"}, clear=True):
            stellen = self.stellen(pa.pruefe_a1(q))
        self.assertEqual(stellen, {f"{S}/index.html: input#h", f"{S}/index.html: g: select var w"})

    def test_ausnahme_ohne_eingabe_wird_gemeldet(self):
        q = self.baum(**{self.SEITE: "<p></p>"})
        with patch.dict(pa.AUSNAHMEN_A1, {f"{S}/index.html: input#weg": "Suche"}, clear=True):
            self.assertEqual([b.text for b in pa.pruefe_a1(q)], ["Ausnahme ohne Eingabe (aus AUSNAHMEN_A1 streichen)"])

    def test_neu_und_erledigt_rot(self):
        mit = self.baum(**{self.SEITE: '<label>Höhe <input id="h"></label>'})
        ohne = self.baum(**{self.SEITE: '<label>Höhe <input id="h"></label><button class="ibtn" data-erkl="?h">i</button>'})
        with patch.dict(pa.AUSNAHMEN_A1, {}, clear=True):
            befunde = pa.pruefe_a1(mit)
            self.assertTrue(befunde)
            neu, erledigt = pa.vergleichen(pa.pruefe_a1(ohne), [b.als_dict() for b in befunde])
        self.assertEqual((neu, len(erledigt)), ([], 1))
        self.assertEqual(pa.vergleichen(befunde, [])[0], befunde)


class A2Feldtexte(Testbaum):
    def test_fund_ausnahme_neu_und_erledigt(self):
        de = json.loads(grundbaum()[f"{I}/de.json"])
        en = json.loads(grundbaum()[f"{I}/en.json"])
        en["field.x.radius.text"] = " "                       # leer in en
        de["field.y.weg.title"] = "Weg"                      # Erklärung ohne Feld
        ff = ("const FELDER={tag:['Datum','date']};\nconst KATALOG={tag:['field.x.radius','']};\n"
              "const ZUSATZHILFEN={};")
        mit = self.baum(**{f"{I}__de_DOT_json": json.dumps(de), f"{I}__en_DOT_json": json.dumps(en),
                           f"{S}__fallformular_DOT_js": ff})
        texte = {(b.fundstelle, b.text) for b in pa.pruefe_a2(mit)}
        self.assertIn(("web/klimacheck_web/parameter.json: radius", "field.x.radius.text fehlt oder leer (en)"), texte)
        self.assertIn((f"{I}/de.json: field.y.weg.title", "Erklärung ohne Feld"), texte)
        # erlaubt: vollständige Texte in beiden Sprachen, Katalogeintrag mit Feld
        self.assertNotIn(f"{S}/fallformular.js: KATALOG.tag", {s for s, _ in texte if "ohne Feld" in _})
        ohne = self.baum(**{f"{S}__fallformular_DOT_js": ff})
        self.assertEqual(pa.pruefe_a2(ohne), [])
        self.rot_bei_neu_und_erledigt("A2", mit, ohne)


class A3Anleitung(Testbaum):
    def test_fund_ausnahme_neu_und_erledigt(self):
        html = ('<button id="rechnen" data-i18n="ui.k.rechnen">Rechnen</button>'
                '<button id="zu" data-i18n="ui.k.zu">Schließen</button><button id="x">×</button>'
                '<button class="ibtn" data-erkl="?a">i</button>')
        mit = self.baum(**{f"{S}__index_DOT_html": html})
        self.assertEqual({(b.fundstelle, b.text) for b in pa.pruefe_a3(mit)},
                         {(f"{S}/index.html: button#rechnen", "„Rechnen“ fehlt in docs/web/de/anleitung.md"),
                          (f"{S}/index.html: button#rechnen", "„Compute“ fehlt in docs/web/en/anleitung.md")})
        ohne = self.baum(**{f"{S}__index_DOT_html": html, "docs__web__de__anleitung_DOT_md": "Mit **Rechnen** startet.",
                            "docs__web__en__anleitung_DOT_md": "**Compute** starts."})
        self.assertEqual(pa.pruefe_a3(ohne), [])
        self.rot_bei_neu_und_erledigt("A3", mit, ohne)


class A4Hilfeseiten(Testbaum):
    def test_fund_gleich_neu_und_erledigt(self):
        q = self.baum(**{f"{S}__hilfe_DOT_html": "alt"})
        ziel = q.root / S / "hilfe.html"
        veraltet = lambda: {ziel: b"neu"}                      # noqa: E731
        gleich = lambda: {ziel: b"alt"}                         # noqa: E731
        self.assertEqual(self.stellen(pa.pruefe_a4(q, erzeugen=veraltet)), {f"{S}/hilfe.html"})
        self.assertEqual(pa.pruefe_a4(q, erzeugen=gleich), [])
        befunde = pa.pruefe_a4(q, erzeugen=veraltet)
        self.assertEqual(pa.vergleichen(befunde, [])[0], befunde)
        self.assertEqual(len(pa.vergleichen(pa.pruefe_a4(q, erzeugen=gleich), [b.als_dict() for b in befunde])[1]), 1)


class A5Dokumente(Testbaum):
    def test_fund_und_ausnahmen(self):
        readme = ("Siehe `core/a.py:12` und `web/b.js`, Z. 3.\n"
                  "PALM: `radiation_model_mod.f90:120` und `docs/content/Reference/x.md`.\n"
                  "`core/fehlt.py` gibt es nicht.\n"
                  "Aufruf `a.da`, `a.fehlt`, Feld `a.wind_10m`.\n"
                  "Lokal: `docs/lokal.md`.\n"
                  "Die Datei `core/alt.py` ist entfallen.\n")
        q = self.baum(unversioniert=("docs/lokal.md",), README_DOT_md=readme,
                      core__a_DOT_py="def da():\n    return {'wind_10m': 1}\n", web__b_DOT_js="",
                      docs__lokal_DOT_md="x")
        self.assertEqual({(b.fundstelle, b.text) for b in pa.pruefe_a5(q)}, {
            ("README.md: core/a.py:12", "Zeilenverweis auf eigenen Code statt Funktionsname"),
            ("README.md: web/b.js Z. 3", "Zeilenverweis auf eigenen Code statt Funktionsname"),
            ("README.md: core/fehlt.py", "genannter Pfad fehlt im Repository"),
            ("README.md: docs/lokal.md", "Verweis auf Datei außerhalb von git"),
            ("README.md: a.fehlt", "genannte Funktion gibt es nicht")})

    def test_neu_und_erledigt_rot(self):
        mit = self.baum(README_DOT_md="`core/a.py:12`\n", core__a_DOT_py="def da(): pass\n")
        ohne = self.baum(README_DOT_md="`a.da`\n", core__a_DOT_py="def da(): pass\n")
        self.assertEqual(pa.pruefe_a5(ohne), [])
        self.rot_bei_neu_und_erledigt("A5", mit, ohne)


class A6Ueberholt(Testbaum):
    def test_fund_ausnahme_neu_und_erledigt(self):
        mit = self.baum(README_DOT_md="Wähle die Pufferstufe.\nDie Pufferstufe entfällt seit 23.12.\n"
                                      "Die Läufe rechnen nacheinander in der Warteschlange.\n",
                        core__klimacheck_core__m_DOT_py='"""Modell in MESZ."""\nX = "MESZ"   # Text, kein Kommentar\n')
        texte = {(b.fundstelle.split(": ", 1)[0], b.text) for b in pa.pruefe_a6(mit)}
        self.assertEqual(texte, {("README.md", "Pufferstufe"), ("README.md", "„nacheinander“ zur Warteschlange"),
                                 ("core/klimacheck_core/m.py", "fest MESZ oder UTC+2")})
        ohne = self.baum(README_DOT_md="Die Pufferstufe entfällt seit 23.12.\nIm Sommer gilt MESZ.\n")
        self.assertEqual(pa.pruefe_a6(ohne), [])
        self.rot_bei_neu_und_erledigt("A6", mit, ohne)

    def test_envimet_nur_an_vorgesehener_stelle(self):
        q = self.baum(README_DOT_md="Import aus ENVI-met.\n", docs__envimet_DASH_adapter_DOT_md="ENVI-met-Import.\n")
        self.assertEqual({b.fundstelle.split(": ")[0] for b in pa.pruefe_a6(q)}, {"README.md"})


class A7Katalog(Testbaum):
    def test_fund_dynamisch_neu_und_erledigt(self):
        de = json.loads(grundbaum()[f"{I}/de.json"])
        de.update({"msg.a.direkt": "d", "msg.b.eins": "x", "quantity.t.title": "T", "ui.js.hallo": "Hallo Welt",
                   "msg.c.weg": "w"})
        code = ('def f(k, g):\n    T("msg.a.direkt")\n    T("msg.b." + k)\n    T(f"quantity.{g}.title")\n')
        js = "kcD('Hallo Welt');"
        mit = self.baum(**{f"{I}__de_DOT_json": json.dumps(de), "web__klimacheck_web__m_DOT_py": code,
                           f"{S}__index_DOT_html": f"<script>{js}</script>"})
        stellen = {s.split("de.json: ")[1] for s in self.stellen(pa.pruefe_a7(mit))}
        self.assertIn("msg.c.weg", stellen)
        for genutzt in ("msg.a.direkt", "msg.b.eins", "quantity.t.title", "ui.js.hallo"):
            self.assertNotIn(genutzt, stellen)
        self.assertIn("msg.b.", pa.dynamische_praefixe(mit))
        self.assertIn("quantity.*.title", pa.dynamische_vorlagen(mit))
        alle = ";".join(sorted(json.loads(grundbaum()[f"{I}/de.json"])))   # übrige Testschlüssel verwenden
        ohne = self.baum(**{f"{I}__de_DOT_json": json.dumps(de),
                            "web__klimacheck_web__m_DOT_py": code + f'X = "{alle} msg.c.weg"\n',
                            f"{S}__index_DOT_html": f"<script>{js}</script>"})
        self.assertNotIn("msg.c.weg", {s.split("de.json: ")[1] for s in self.stellen(pa.pruefe_a7(ohne))})
        self.rot_bei_neu_und_erledigt("A7", mit, ohne)


class Altlastenliste(Testbaum):
    def test_pruefen_meldet_neue_und_erledigte_befunde(self):
        b = pa.Befund("A6", "README.md: x", "Pufferstufe")
        alt = pa.Befund("A6", "README.md: y", "Pufferstufe")
        (self.ordner / "scripts").mkdir(exist_ok=True)
        (self.ordner / pa.ALTLASTEN).write_text(pa.altlasten_text([alt]), encoding="utf-8")
        with patch.object(pa, "befunde", return_value=[b]):
            meldungen = pa.pruefen(self.ordner, q=object())
        self.assertEqual(meldungen, ["neuer Befund A6: README.md: x: Pufferstufe",
                                     f"erledigter Befund A6 aus {pa.ALTLASTEN} streichen: README.md: y: Pufferstufe"])
        with patch.object(pa, "befunde", return_value=[alt]):
            self.assertEqual(pa.pruefen(self.ordner, q=object()), [])

    def test_liste_sortiert_ohne_doppelte_und_mit_freigabevermerk(self):
        liste = pa.altlasten_lesen(REPO)
        self.assertEqual(liste, sorted(liste, key=lambda e: (e["pruefung"], e["fundstelle"], e["text"])))
        self.assertEqual(len({json.dumps(e, sort_keys=True) for e in liste}), len(liste))
        self.assertIn("Freigabe von creu", (REPO / "scripts/pruefe_aktualitaet.py").read_text(encoding="utf-8"))


class A5PrivateDateien(Testbaum):
    """Private Dateien liegen nur auf einem Rechner; das Ergebnis darf davon nicht abhängen (creu 29.12.2026)."""
    def test_gleich_mit_und_ohne_private_datei(self):
        fest = {"docs__veroeffentlichung-ausschluss_DOT_txt": "# privat\ndocs/intern/\n",
                "AGENTS_DOT_md": "- **Unversionierte Dateien** nicht anfassen:\n  `docs/notiz.md`, `docs/recherche.md`.\n",
                "docs__werkzeuge_DOT_md": "Schreibt nach `docs/intern/katalog.md`; siehe `docs/fehlt.md`.\n"}
        privat = {"docs__notiz_DOT_md": "x", "docs__intern__katalog_DOT_md": "x"}
        mit = self.baum(unversioniert=("docs/notiz.md", "docs/intern/katalog.md"), **fest, **privat)
        ohne = self.baum(**fest)
        # ausgeschlossene Pfade (docs/intern/) sind bewusst nicht veröffentlicht: kein Befund, ob die Datei hier liegt
        # oder nicht (öffentliche Kopie, creu 29.12.2026)
        soll = {("docs/werkzeuge.md: docs/fehlt.md", "genannter Pfad fehlt im Repository")}
        for name, q in (("mit", mit), ("ohne", ohne)):
            with self.subTest(name):
                self.assertEqual({(b.fundstelle, b.text) for b in pa.pruefe_a5(q)}, soll)


class EchtesRepository(unittest.TestCase):
    def test_kein_neuer_und_kein_erledigter_befund_unter_20_s(self):
        start = time.monotonic()
        meldungen = pa.pruefen()
        dauer = time.monotonic() - start
        self.assertEqual(meldungen, [], "\n".join(meldungen))
        self.assertLess(dauer, 20)

    def test_ausnahmen_haben_einen_grund(self):
        for stelle, grund in {**pa.AUSNAHMEN_A1, **pa.AUSNAHMEN_A3}.items():
            self.assertTrue(grund.strip(), stelle)


if __name__ == "__main__":
    unittest.main()
