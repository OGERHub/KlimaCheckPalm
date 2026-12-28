"""Aktuelle Sprachkataloge, Wertelisten, Quellcode-Meldungen und Darstellung prüfen."""
import json
import re
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

WEB = Path(__file__).resolve().parents[1]
PAKET = WEB / "klimacheck_web"
I18N = PAKET / "i18n"
SCHLUESSEL = re.compile(r"^[a-z_]+(\.[A-Za-z0-9_:\-]+)+$")
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "scripts"))
from klimacheck_web import sprachmodul as sm, wertelisten  # noqa: E402
import seitentexte  # noqa: E402
import meldungscodes as mc  # noqa: E402

# Gruppen der aktuell ausgelieferten Ergebnisgrößen
GRUPPEN = {"Komfort": "comfort", "Luft": "air", "Oberfläche": "surface", "Strahlung": "radiation",
           "Energiebilanz": "energy_balance"}
VARIANTEN = {"quantity.variant.radiation_model_spinup", "quantity.variant.surface_mode_prescribed_air",
             "quantity.variant.instantaneous", "quantity.variant.recomputed_from_les",
             "quantity.variant.prescribed_10m_wind", "quantity.variant.prescribed_air",
             "quantity.variant.run_sum_wmo",
             # B17 und B21 (creu 28.12.2026): Zeitmittel des Winds, PALM-BIO mit fehlerhaften Eingangswerten
             "quantity.variant.wind_mean_vector", "quantity.variant.palm_bio_flawed"}
SONDERTITEL = {"quantity.wind.title_prescribed", "quantity.theta.title_lowest_level"}


def formfehler(d: dict) -> list[str]:
    fehler = []
    for k, v in d.items():
        if not SCHLUESSEL.match(k):
            fehler.append(f"Schlüsselform: {k}")
        if not isinstance(v, str) or not v.strip():
            fehler.append(f"leer oder kein Text: {k}")
            continue
        try:
            sm.platzhalter(v)
        except ValueError:
            fehler.append(f"Grammatik: {k}")
    return fehler


def vergleich(de: dict, andere: dict, vollstaendig: bool) -> tuple[list[str], list[str]]:
    """(Fehler, fehlende Schlüssel). Fehlende sind nur bei vollständig geführten Sprachen ein Fehler."""
    fehler = [f"nicht im Deutschen: {k}" for k in andere if k not in de]
    for k, v in andere.items():
        if k in de and sm.platzhalter(v) != sm.platzhalter(de[k]):
            fehler.append(f"Platzhalter weichen ab: {k}")
    fehlend = sorted(set(de) - set(andere))
    if vollstaendig:
        fehler += [f"fehlt: {k}" for k in fehlend]
    return fehler, fehlend


class Grammatik(unittest.TestCase):
    """Die Prüfregeln erkennen, wofür sie da sind; Ausgabe und Prüfung folgen derselben Grammatik."""

    def test_erlaubt_und_ausgabe(self):
        self.assertEqual(sm.platzhalter("Datei {name} fehlt"), {"name"})
        self.assertEqual(sm.platzhalter("Code {{code}} bleibt literal"), set())
        self.assertEqual(formfehler({"msg.a": "Code {{code}} für {name}"}), [])
        with tempfile.TemporaryDirectory() as t:
            (Path(t) / "de.json").write_text(json.dumps({"msg.a": "Code {{code}} für {name}"}), encoding="utf-8")
            self.assertEqual(sm.text("msg.a", {"name": "X"}, ordner=Path(t)), "Code {code} für X")

    def test_verboten(self):
        for v in ("{x!r}", "{x:.2f}", "{Name}", "{0}", "{}", "Datei {name fehlt", "Klammer } allein"):
            with self.subTest(v=v):
                self.assertTrue(formfehler({"msg.a": v}))
        self.assertTrue(formfehler({"Msg a": "x"}))
        self.assertTrue(formfehler({"msg.a": ""}))

    def test_doppelt(self):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "de.json"
            p.write_text('{"a.b": "x", "a.b": "y"}', encoding="utf-8")
            with self.assertRaises(ValueError):
                sm.laden("de", Path(t))

    def test_teiluebersetzung_und_rueckfall(self):
        de = {"msg.a": "Datei {name} fehlt", "msg.b": "Fertig"}
        en = {"msg.a": "File {name} missing"}
        fehler, fehlend = vergleich(de, en, vollstaendig=False)
        self.assertEqual((fehler, fehlend), ([], ["msg.b"]))
        self.assertTrue(vergleich(de, en, vollstaendig=True)[0])                 # vollständig geführt: Fehler
        self.assertTrue(vergleich(de, {"msg.a": "File {material} missing"}, False)[0])
        self.assertTrue(vergleich(de, {"msg.c": "x"}, False)[0])
        with tempfile.TemporaryDirectory() as t:
            for s, d in (("de", de), ("en", en)):
                (Path(t) / f"{s}.json").write_text(json.dumps(d), encoding="utf-8")
            self.assertEqual(sm.text("msg.a", {"name": "x"}, "en", Path(t)), "File x missing")
            self.assertEqual(sm.text("msg.b", sprache="en", ordner=Path(t)), "Fertig")     # Rückfall Deutsch

    def test_zusaetzliche_sprachdatei_und_aktualisierungen(self):
        with tempfile.TemporaryDirectory() as t:
            ordner = Path(t)
            (ordner / "de.json").write_text('{"language.name":"Deutsch","ui.page.save":"Speichern"}', encoding="utf-8")
            self.assertEqual(sm.laden("pt-BR", ordner), {})
            portugiesisch = ordner / "pt-BR.json"
            portugiesisch.write_text('{"language.name":"Português"}', encoding="utf-8")
            (ordner / "xx.json").write_text('[]', encoding="utf-8")
            self.assertEqual(sm.sprachen(ordner), {"de": "Deutsch", "pt-BR": "Português"})
            self.assertEqual(sm.laden("../de", ordner), {})
            self.assertEqual(sm.text("ui.page.save", sprache="pt-BR", ordner=ordner), "Speichern")
            portugiesisch.write_text('{"language.name":"Português","ui.page.save":"Salvar"}', encoding="utf-8")
            self.assertEqual(sm.text("ui.page.save", sprache="pt-BR", ordner=ordner), "Salvar")


class Sprachdateien(unittest.TestCase):
    def setUp(self):
        self.de = sm._lade(I18N / "de.json")

    def test_mitgelieferter_lernpfad_vollstaendig_im_katalog(self):
        vorlagen = json.loads((PAKET / "unterrichtsprofile.json").read_text(encoding="utf-8"))["profile"]
        config = next(p["darstellung"]["assistent"] for p in vorlagen.values()
                      if p["darstellung"].get("assistent", {}).get("lernmodus"))
        erwartet = {"title": config["titel"], "introduction": config["einleitung"]}
        erwartet.update({f"{s['baustein']}.{feld}": s[feld] for s in config["schritte"]
                         for feld in ("titel", "text", "abschluss")})
        en = sm.laden("en")
        for key, deutsch in erwartet.items():
            key = "ui.js.learning_hotspot." + key
            with self.subTest(key=key):
                self.assertEqual(self.de[key], deutsch)
                self.assertNotEqual(en[key], deutsch)

    def test_hilfe_verwendet_sprachdateien_und_kennzeichnet_abschnittsrueckfall(self):
        from web import hilfe_bauen

        self.assertIn('id="par_puffer"><td>Buffer</td>', hilfe_bauen.eingaben_erklaert("en"))
        self.assertIn('id="par_puffer"><td>Puffer</td>', hilfe_bauen.eingaben_erklaert("de"))
        with tempfile.TemporaryDirectory() as t:
            doku = Path(t)
            (doku / "de").mkdir()
            deutsch = doku / "de" / "kurzanleitung.md"
            deutsch.write_text("# Anleitung\n", encoding="utf-8")
            self.assertEqual(hilfe_bauen.quelle(deutsch, "fr"), '<div lang="de"><h1>Anleitung</h1></div>')
            (doku / "fr").mkdir()
            (doku / "fr" / deutsch.name).write_text("# Guide\n", encoding="utf-8")
            self.assertEqual(hilfe_bauen.quelle(deutsch, "fr"), "<h1>Guide</h1>")

    def test_englische_hilfen_verwenden_abgeglichene_quellen(self):
        from web import hilfe_bauen

        ueberschriften = {
            "kurzanleitung.md": "KlimaCheck Web – Quick guide",
            "anleitung.md": "KlimaCheck Web – User manual",
            "betriebsanleitung.md": "Operation: your work, references and results",
            "netzbetrieb.md": "KlimaCheck on a network: server and browser on separate computers",
            "adminhilfe.md": "Admin help",
        }
        for pfad in (*hilfe_bauen.QUELLEN, hilfe_bauen.ADMIN):
            with self.subTest(datei=pfad.name):
                hilfe_bauen.pruefe_englischen_quellstand(pfad)
                html = hilfe_bauen.quelle(pfad, "en")
                self.assertIn(f"<h1>{ueberschriften[pfad.name]}</h1>", html)
                self.assertNotIn('<div lang="de">', html)
                self.assertNotIn("source-sha256", html)
                deutsch = hilfe_bauen.quelle(pfad, "de")
                self.assertEqual(re.findall(r'<h[1-4] id="([^"]+)"', deutsch),
                                 re.findall(r'<h[1-4] id="([^"]+)"', html))
        handbuch = hilfe_bauen.quelle(hilfe_bauen.QUELLEN[1], "en")
        self.assertIn('<h2 id="schaltflaechen">12. Buttons</h2>', handbuch)
        netz = hilfe_bauen.quelle(hilfe_bauen.DOKU / "de" / "netzbetrieb.md", "en")
        self.assertIn('<a href="/hilfe?sprache=en#anleitung">user manual</a>', netz)

    def test_modellbau_tutorial_in_beiden_sprachen_erreichbar(self):
        from web import hilfe_bauen

        anleitung = hilfe_bauen.QUELLEN[1]
        startseite = (hilfe_bauen.ZIEL.parent / "index.html").read_text(encoding="utf-8")
        self.assertIn('href="/hilfe#modellbau"', startseite)
        for sprache, titel, schritt in (("de", "Modellbau", "Als Ist-Zustand bestätigen"),
                                      ("en", "Build the model", "Confirm as existing conditions")):
            with self.subTest(sprache=sprache):
                handbuch = hilfe_bauen.quelle(anleitung, sprache)
                ueberschrift = f'<h3 id="modellbau">{titel}</h3>'
                self.assertEqual(handbuch.count(ueberschrift), 1)
                diagramm = handbuch.split(ueberschrift, 1)[1].split("</ol>", 1)[0]
                self.assertIn('<ol class="hilfe-ablauf">', diagramm)
                self.assertEqual(diagramm.count("<li>"), 4)
                self.assertIn(schritt, handbuch.split(ueberschrift, 1)[1])

    def test_nutzerhilfe_ablauf_und_ordnungsanker_in_beiden_sprachen(self):
        from web import hilfe_bauen

        with tempfile.TemporaryDirectory() as t, patch.object(hilfe_bauen, "ZIEL", Path(t) / "hilfe.html"):
            for sprache, datei, ordnung, beispiel in (
                ("de", "hilfe.html", "Ordnung halten", "Zwei passende Läufe"),
                ("en", "hilfe.en.html", "Keep your work organised", "Two comparable runs"),
            ):
                with self.subTest(sprache=sprache), redirect_stdout(StringIO()):
                    hilfe_bauen.seite(sprache)
                    html = (Path(t) / datei).read_text(encoding="utf-8")
                    self.assertIn(f'<h3 id="ordnung-halten">{ordnung}</h3>', html)
                    self.assertGreaterEqual(html.count(f'<a href="#ordnung-halten">{ordnung}</a>'), 2)
                    self.assertEqual(html.count('<ol class="hilfe-ablauf">'), 3)
                    self.assertIn(f"<strong>{beispiel}</strong>", html)
                    self.assertIn("@media print", html)

    def test_abschnittslinks_zeigen_auf_die_tatsaechliche_ueberschrift(self):
        from web import hilfe_bauen

        for sprache, titel, verweis in (
            ("de", "Laden und Vergleichen", "laden-und-vergleichen"),
            ("en", "Loading and comparing", "loading-and-comparing"),
        ):
            with self.subTest(sprache=sprache):
                anker = "laden-und-vergleichen"
                html = hilfe_bauen.umsetzen(f"### {titel}\n\n[Weiter](#{verweis})", sprache)
                self.assertIn(f'<h3 id="{anker}">', html)
                self.assertIn(f'<a href="#{anker}">Weiter</a>', html)
        link = hilfe_bauen.inline("[Zum Einstieg](anleitung.md#2-start)", "de")
        self.assertIn('href="#einsteigen"', link)

    def test_hilfenavigation_aendert_die_datenschutzfassung_nicht(self):
        from web import hilfe_bauen

        for sprache in ("de", "en"):
            with self.subTest(sprache=sprache):
                html = hilfe_bauen.quelle(hilfe_bauen.DATENSCHUTZ, sprache)
                self.assertIn("<h2>", html)
                self.assertNotIn("<h2 id=", html)

    def test_admin_referenz_deckt_verwaltungspfade_in_beiden_sprachen_ab(self):
        from web import hilfe_bauen

        server = (PAKET / "server.py").read_text(encoding="utf-8")
        routen = {(m.upper(), p) for m, p in re.findall(
            r'^@app\.(get|post|put|patch|delete)\("(/api/admin/[^"]+)"\)', server, re.M)}
        self.assertIn(("GET", "/api/admin/pipeline"), routen)
        adminseite = (PAKET / "static" / "admin.html").read_text(encoding="utf-8")
        self.assertIn('href="/hilfe/admin"', adminseite)
        for sprache, titel in (("de", "API-Referenz"), ("en", "API reference")):
            with self.subTest(sprache=sprache):
                html = hilfe_bauen.quelle(hilfe_bauen.ADMIN, sprache)
                self.assertIn(f'<h2 id="admin-referenz">{titel}</h2>', html)
                dokumentiert = re.findall(r"<td><code>(GET|POST|PUT|PATCH|DELETE) (/api/admin/[^<]+)</code></td>", html)
                self.assertCountEqual(dokumentiert, routen)

    def test_admin_rezepte_stehen_in_beiden_sprachen_vor_der_referenz(self):
        from web import hilfe_bauen

        for sprache, titel, beispiel in (
            ("de", "Admin-Rezepte für den Alltag", "API-Beispiel"),
            ("en", "Everyday admin recipes", "API example"),
        ):
            with self.subTest(sprache=sprache):
                html = hilfe_bauen.quelle(hilfe_bauen.ADMIN, sprache)
                self.assertIn(f'<h2 id="admin-rezepte">{titel}</h2>', html)
                rezepte, _ = html.split('<h2 id="admin-referenz">', 1)
                abschnitte = re.split(r'<h3 id="rezept-[^"]+">[^<]+</h3>', rezepte)
                self.assertEqual(len(abschnitte), 10)              # neun Rezepte, das neunte TRY und Merker (Block C)
                for abschnitt in abschnitte[1:]:
                    self.assertIn(f"<details>\n<summary>{beispiel}</summary>", abschnitt)
                    self.assertRegex(abschnitt, r"<code>(GET|POST|DELETE) /api/")

    def test_hilfeseiten_sind_getrennt_und_alte_admin_links_bleiben_erreichbar(self):
        from web import hilfe_bauen

        with tempfile.TemporaryDirectory() as t, patch.object(hilfe_bauen, "ZIEL", Path(t) / "hilfe.html"):
            for sprache, suffix in (("de", ""), ("en", ".en")):
                with self.subTest(sprache=sprache), redirect_stdout(StringIO()):
                    hilfe_bauen.seite(sprache)
                    hilfe_bauen.adminseite(sprache)
                    nutzer = (Path(t) / f"hilfe{suffix}.html").read_text(encoding="utf-8")
                    admin = (Path(t) / f"hilfe_admin{suffix}.html").read_text(encoding="utf-8")
                    self.assertIn(f'href="/hilfe/admin?sprache={sprache}#admin-rezepte"', nutzer)
                    self.assertNotIn("<td><code>POST /api/admin/", nutzer)
                    self.assertIn('<a href="#rezept-fortschritt">', admin)
                    self.assertIn('<a href="#admin-referenz">', admin)
                    self.assertIn("<code>systemctl --user start klimacheck-web.service</code>", admin)
                    self.assertNotIn('id="modellbau"', admin)
                    for seite in (nutzer, admin):
                        ziele = set(re.findall(r'href="#([^"]+)"', seite))
                        kennungen = re.findall(r' id="([^"]+)"', seite)
                        self.assertEqual(len(kennungen), len(set(kennungen)))
                        anker = set(kennungen)
                        self.assertFalse(ziele - anker)

    def test_hilfe_literatur_ohne_interne_pruefvermerke(self):
        from web import hilfe_bauen

        with tempfile.TemporaryDirectory() as t, patch.object(hilfe_bauen, "ZIEL", Path(t) / "hilfe.html"):
            for sprache, datei in (("de", "hilfe.html"), ("en", "hilfe.en.html")):
                with self.subTest(sprache=sprache), redirect_stdout(StringIO()):
                    hilfe_bauen.seite(sprache)
                    html = (Path(t) / datei).read_text(encoding="utf-8")
                    literatur = html.split('<h2 id="literatur">', 1)[1]
                    self.assertIn('id="lit_heldens2020"', literatur)
                    self.assertIn("10.5194/gmd-13-5833-2020", literatur)
                    self.assertNotRegex(literatur, r"(?i)gepr(?:ü|ue)ft|zu pr(?:ü|ue)fen|~/dev/")

    def test_hilfebau_meldet_fehlenden_oder_veralteten_englischen_text(self):
        from web import hilfe_bauen

        with tempfile.TemporaryDirectory() as t:
            doku = Path(t)
            (doku / "de").mkdir()
            deutsch = doku / "de" / "anleitung.md"
            deutsch.write_text("# Neue Anleitung\n", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "Englische Hilfequelle fehlt"):
                hilfe_bauen.pruefe_englischen_quellstand(deutsch)
            (doku / "en").mkdir()
            (doku / "en" / deutsch.name).write_text(
                "# Manual\n\n<!-- source-sha256: " + "0" * 64 + " -->\n", encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "Deutsche Quelle geändert"):
                hilfe_bauen.pruefe_englischen_quellstand(deutsch)

    def test_form(self):
        for p in sorted(I18N.glob("*.json")):
            with self.subTest(datei=p.name):
                self.assertEqual(formfehler(sm._lade(p)), [])

    def test_andere_sprachen(self):
        for sprache in sm.VOLLSTAENDIG:
            self.assertTrue((I18N / f"{sprache}.json").is_file(), sprache)
        for p in sorted(I18N.glob("*.json")):
            if p.stem == "de":
                continue
            with self.subTest(datei=p.name):
                fehler, fehlend = vergleich(self.de, sm._lade(p), p.stem in sm.VOLLSTAENDIG)
                self.assertEqual(fehler, [])
                if fehlend:
                    print(f"\n{p.name}: {len(fehlend)} Schlüssel fehlen, Rückfall Deutsch", file=sys.stderr)
                    self.assertEqual(sm.text(fehlend[0], {n: "x" for n in sm.platzhalter(self.de[fehlend[0]])},
                                             p.stem, I18N),
                                     self.de[fehlend[0]].format_map({n: "x" for n in sm.platzhalter(self.de[fehlend[0]])}))


class WertelistenAbdeckung(unittest.TestCase):
    """Kataloge direkt gegen die aktuellen Fachdateien und Wertelisten prüfen."""

    @classmethod
    def setUpClass(cls):
        cls.de = sm._lade(I18N / "de.json")

    def test_groessen(self):
        g = json.loads((PAKET / "groessen.json").read_text(encoding="utf-8"))["groessen"]
        self.assertEqual({k for k in self.de if k.startswith("quantity_group.")},
                         {f"quantity_group.{c}" for c in GRUPPEN.values()})
        einheiten = {f"({v['einheit']})" for v in g.values() if v.get("einheit")}
        for k, v in g.items():
            with self.subTest(groesse=k):
                titel = self.de[f"quantity.{k}.title"]
                self.assertFalse(any(titel.endswith(e) for e in einheiten), f"{k}: Titel mit Anzeigeeinheit")
                self.assertEqual(self.de[f"quantity_group.{GRUPPEN[v['gruppe']]}"], v["gruppe"])
                if v.get("erklaerung"):
                    self.assertEqual(self.de[f"quantity.{k}.explanation"], v["erklaerung"])
        self.assertEqual({k for k in self.de if k.startswith("quantity.variant.")}, VARIANTEN)
        for k in SONDERTITEL:
            self.assertIn(k, self.de)
            self.assertFalse(any(self.de[k].endswith(e) for e in einheiten), k)

    def test_ergebnisgroessen_in_beiden_sprachen(self):
        en = sm.laden("en")
        praefixe = ("quantity.", "quantity_group.", "quantity_preview.", "quantity_raw.", "ui.results.")
        erwartet = {key for key in self.de if key.startswith(praefixe)}
        self.assertFalse(erwartet - en.keys(), sorted(erwartet - en.keys()))

    def test_felder(self):
        p = json.loads((PAKET / "parameter.json").read_text(encoding="utf-8"))["felder"]
        zuordnung = {name: feld["text_key"] for name, feld in p.items()}
        self.assertEqual(len(set(zuordnung.values())), len(p))
        for alt, neu in zuordnung.items():
            with self.subTest(feld=alt):
                self.assertEqual(self.de[f"{neu}.title"], p[alt]["titel"])
                self.assertEqual(self.de[f"{neu}.short"], p[alt]["kurz"])
                self.assertEqual(self.de[f"{neu}.text"], p[alt]["text"])
        self.assertEqual(len([k for k in self.de if k.startswith("field.")]), 3 * len(p))
        en = sm.laden("en")
        fehlend = {key for key in self.de.keys() - en.keys() if key.startswith(("field.", "ui.field_help."))}
        self.assertFalse(fehlend, sorted(fehlend))

    def test_rechte_werkzeuge_auswertungen(self):
        from klimacheck_web import profile
        for gruppe, quelle, ausgabe in (("Recht", profile.RECHTE, wertelisten.RECHTE),
                                       ("Werkzeug", profile.WERKZEUGE, wertelisten.WERKZEUGE),
                                       ("Auswertung", profile.AUSWERTUNGEN, wertelisten.AUSWERTUNGEN)):
            self.assertEqual(set(ausgabe), set(quelle))
            self.assertEqual(wertelisten.beschriftungen(ausgabe, "de"), quelle)
            en = sm.laden("en")
            for code, text in quelle.items():
                with self.subTest(gruppe=gruppe, code=code):
                    self.assertEqual(self.de[ausgabe[code]], text)
                    self.assertIsInstance(en.get(ausgabe[code]), str)
                    self.assertTrue(en[ausgabe[code]].strip())

    def test_materiallabels(self):
        for name, key in wertelisten.MATERIALIEN.items():
            with self.subTest(material=name):
                self.assertIn(key, self.de)
                self.assertIn(key, sm.laden("en"))
                self.assertEqual(wertelisten.materialname(name, "de"), self.de[key])
        self.assertEqual(wertelisten.materialname("granit_parktasche", "en"), "Granite parking bay")
        self.assertEqual(wertelisten.materialname("fremde_kennung", "en"), "fremde_kennung")

    def test_baumnamen(self):
        n = json.loads((PAKET / "baumnamen.json").read_text(encoding="utf-8"))
        for gattung, name in n.items():
            self.assertEqual(self.de.get(f"species.{gattung}.name"), name, gattung)
            self.assertEqual(wertelisten.baumname(gattung, "de"), name, gattung)
        self.assertEqual(len([k for k in self.de if k.startswith("species.")]), len(n))
        self.assertEqual(wertelisten.baumname("Cercidiphyllum", "en"), "Katsura")
        self.assertIsNone(wertelisten.baumname("FremdeGattung", "en"))

class Meldungscodes(unittest.TestCase):
    def test_aktueller_quellcode_und_kataloge(self):
        codes, befunde = mc.pruefen()
        self.assertGreater(len(codes), 300)
        self.assertEqual(befunde, [])

    def probe(self, quelle, kataloge):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "probe.py"
            p.write_text(quelle, encoding="utf-8")
            return mc.pruefen([p], kataloge)[1]

    def test_fehlende_uebersetzung_und_parameter_erkennen(self):
        code = "msg.probe.test"
        quelle = 'raise Meldung("msg.probe.test", "Text", wert=1)'
        self.assertTrue(self.probe(quelle, {"de": {code: "{wert}"}, "en": {}}))
        self.assertTrue(self.probe(quelle, {"de": {code: "{feld}"}, "en": {code: "{feld}"}}))
        self.assertTrue(self.probe(quelle, {"de": {code: "{wert}"}, "en": {code: "{anderes}"}}))
        self.assertEqual(self.probe(quelle, {"de": {code: "{wert}"}, "en": {code: "{wert}"}}), [])

    def test_sammelmeldungen_dynamische_werte_und_falsche_codes(self):
        code = "msg.probe.test"
        kataloge = {s: {code: "{findings}"} for s in ("de", "en")}
        self.assertEqual(self.probe('sammelmeldung("msg.probe.test", "Befunde", befunde)', kataloge), [])
        self.assertTrue(self.probe('Meldung("msg.Test.bad", "Text")', kataloge))
        self.assertTrue(self.probe('Meldung("msg.probe.fehlt", "Text")', kataloge))


class Oberflaeche(unittest.TestCase):
    """Schicht 1: jeder in den Oberflächenskripten verwendete Schlüssel liegt in DE und EN mit gleichen Platzhaltern vor."""

    SKRIPTE = ("fallformular.js",)

    def schluessel(self, text):
        basen = re.findall(r"\['(field\.[a-z_.]+)'", text)
        # Ein Präfix wie 'ui.learning.' + grund ist selbst kein Sprachschlüssel.
        direkt = set(re.findall(r"'((?:validation|ui)\.[a-z0-9_.]*[a-z0-9_])'", text))
        return {f"{b}.{teil}" for b in basen for teil in ("title", "short", "text")} | set(direkt)

    def test_dynamische_praefixe_und_vollstaendige_schluessel(self):
        keys = self.schluessel("U('ui.learning.' + grund); U('ui.learning.missing_pair', 'Fehlt'); "
                              "U('ui.nicht_im_katalog', 'Fehler')")
        self.assertEqual(keys, {"ui.learning.missing_pair", "ui.nicht_im_katalog"})
        for grund in ("missing_pair", "incompatible_runs", "project_unavailable"):
            for sprache in ("de", "en"):
                self.assertIn(f"ui.learning.{grund}", sm.laden(sprache))

    def test_schluessel_in_beiden_sprachen(self):
        de, en = sm.laden("de"), sm.laden("en")
        for name in self.SKRIPTE:
            keys = self.schluessel((PAKET / "static" / name).read_text(encoding="utf-8"))
            self.assertTrue(keys, name)
            for key in sorted(keys):
                with self.subTest(skript=name, key=key):
                    self.assertIn(key, de)
                    self.assertIn(key, en)
                    self.assertEqual(sm.platzhalter(de[key]), sm.platzhalter(en[key]))

    def test_palm_parameter_haben_hilfe_in_beiden_sprachen(self):
        from klimacheck_core.palm_parameter import FELDER

        for sprache in ("de", "en"):
            with self.subTest(sprache=sprache):
                katalog = sm.laden(sprache)
                prefix = "ui.palm.parameter_help."
                self.assertEqual({k.removeprefix(prefix) for k in katalog if k.startswith(prefix)}, set(FELDER))
                self.assertTrue(all(katalog[prefix + key].strip() for key in FELDER))

    def test_deutscher_rueckfall_gleich_katalog(self):
        """Ohne geladenen Katalog zeigt das Skript seinen deutschen Text; er muss dem deutschen Katalog entsprechen."""
        de = sm.laden("de")
        for name in self.SKRIPTE:
            text = (PAKET / "static" / name).read_text(encoding="utf-8")
            paare = re.findall(r"U\('(ui\.[a-z0-9_.]+)','([^']*)'[,)]", text) + re.findall(r"\['(ui\.[a-z0-9_.]+)','([^']*)'\]", text)
            for key, deutsch in paare:
                if deutsch.startswith("ui."):                      # Schlüsselpaare (Titel, Text), kein Rückfalltext
                    continue
                with self.subTest(skript=name, key=key):
                    self.assertEqual(de[key], deutsch)


class Seitentexte(unittest.TestCase):
    """data-i18n in index.html: Schlüssel in DE und EN; der deutsche Text im HTML gleicht dem Katalog."""

    def test_einfuehrung_in_allen_anmeldevarianten(self):
        from klimacheck_web import benutzer

        de, en = sm.laden("de"), sm.laden("en")
        for seite in (benutzer.SEITE_V2,):          # LAN-Schlüssel (Schritt A) und Tokenseite (Schritt C) entfallen
            with self.subTest(anmeldung=seite.split('<form', 1)[0][-120:]):
                self.assertIn(f'<p data-i18n="ui.login.intro">{de["ui.login.intro"]}</p>', seite)
                self.assertIn("data-sprachwahl-browser", seite)
        self.assertIn("forests and other ecosystems", en["ui.login.intro"])

    def test_seitenkopf(self):
        de, en = sm.laden("de"), sm.laden("en")
        html = (PAKET / "static" / "index.html").read_text(encoding="utf-8")
        texte = re.findall(r'data-i18n="([a-z0-9_.]+)"[^>]*>([^<]*)<', html)
        titel = re.findall(r'title="([^"]*)"[^>]*data-i18n-title="([a-z0-9_.]+)"', html)
        self.assertTrue(texte)
        for key, deutsch in texte + [(k, t) for t, k in titel]:
            with self.subTest(key=key):
                self.assertIn(key, en)
                self.assertEqual(de[key], deutsch)

    def test_verwaltung_und_werkzeuge(self):
        from html import unescape

        de, en = sm.laden("de"), sm.laden("en")
        for name in ("admin.html", "werkzeuge.html"):
            html = (PAKET / "static" / name).read_text(encoding="utf-8").split("<script", 1)[0]
            texte = re.findall(r'data-i18n="([a-z0-9_.]+)"[^>]*>([^<]*)<', html)
            attribute = re.findall(r'\b(title|placeholder|aria-label|alt)="([^"]*)"\s+data-i18n-\1="([a-z0-9_.]+)"', html)
            self.assertTrue(texte)
            self.assertTrue(attribute)
            for key, deutsch in texte + [(key, wert) for _, wert, key in attribute]:
                with self.subTest(seite=name, key=key):
                    self.assertIn(key, en)
                    self.assertEqual(de[key], unescape(deutsch))

    def test_festgelegte_englische_fachbegriffe(self):
        """Terminologie aus den Prüfrunden zu Materiallisten und Szenarien sowie aus STATE.md."""
        en = sm.laden("en")
        begriffe = {
            "ui.page.gdach_title": ("material record", "construction profile"),
            "ui.page.gtyp_title": ("construction profile",),
            "ui.page.gwand_title": ("material record", "construction profile"),
            "ui.page.t_worauf_beim_vergleich_geachtet_werden": ("learning objective",),
        }
        for key, erwartet in begriffe.items():
            for begriff in erwartet:
                with self.subTest(key=key, begriff=begriff):
                    self.assertIn(begriff, en[key])

    def test_fehlende_uebersetzungen_pro_bereich(self):
        de = {"field.one.title": "Ein Feld", "ui.page.menu": "Menü", "permission.open": "Öffnen"}
        en = {"ui.page.menu": "Menu"}
        with patch.object(seitentexte, "katalog", side_effect={"de": de, "en": en}.__getitem__):
            for praefixe, erwartet in (
                ((), {}),
                (("permission.",), {"permission.open": "Öffnen"}),
                (("",), {"field.one.title": "Ein Feld", "permission.open": "Öffnen"}),
            ):
                with self.subTest(praefixe=praefixe), redirect_stdout(StringIO()) as ausgabe:
                    seitentexte.fehlend(praefixe) if praefixe else seitentexte.fehlend()
                    self.assertEqual(json.loads(ausgabe.getvalue()), erwartet)



class Laufzeittexte(unittest.TestCase):
    """Mit (globalThis.kcD??String)('…') umschlossene Texte: deutscher Text als ui.js.* in DE, Übersetzung in EN."""

    def test_umschlossene_literale(self):
        de, en = sm.laden("de"), sm.laden("en")
        quelle = {v: k for k, v in de.items() if k.startswith("ui.js.")}
        dateien = [PAKET / "static" / "index.html", *sorted((PAKET / "static").glob("*.js"))]
        gefunden = 0
        for datei in dateien:
            for text in re.findall(r"\(globalThis\.kcD\?\?String\)\('([^']*)'\)", datei.read_text(encoding="utf-8")):
                gefunden += 1
                with self.subTest(datei=datei.name, text=text):
                    self.assertIn(text, quelle)
                    self.assertIn(quelle[text], en)
        self.assertGreater(gefunden, 0)


class Startsprache(unittest.TestCase):
    """Prozesse übernehmen die Sprache der Webanfrage (Festlegung 05.12.2026, Weg 1)."""

    def test_anfrage_vor_umgebung(self):
        with patch.dict("os.environ", {"KC_SPRACHE": "de"}):
            marke = sm.ANFRAGE.set("en")
            try:
                self.assertEqual(sm.startsprache(), "en")
                self.assertEqual(sm.mit_sprache({})["KC_SPRACHE"], "en")
            finally:
                sm.ANFRAGE.reset(marke)
            self.assertEqual(sm.startsprache(), "de")
            self.assertEqual(sm.mit_sprache({}, "en")["KC_SPRACHE"], "en")
            self.assertEqual(sm.mit_sprache({}, "xx")["KC_SPRACHE"], sm.RUECKFALL)

    def test_logtexte_in_beiden_sprachen(self):
        for schluessel, params in (("cli.case_build.case_in", {"case_id": "f", "path": "/j"}),
                                   ("cli.site.bytes_read", {"source": "x", "bytes": 1}), ("doc.provenance.title", {})):
            self.assertNotEqual(sm.text(schluessel, params, "de"), sm.text(schluessel, params, "en"), schluessel)

    def test_verwaltungs_cli_hilfe_in_beiden_sprachen(self):
        import subprocess
        repo = PAKET.parents[1]
        aufrufe = (
            ([sys.executable, "-m", "klimacheck_web.export", "--help"], repo / "web", "cli.export.description"),
            ([sys.executable, str(repo / "scripts/geheimnisse.py"), "--help"], repo, "cli.secrets.description"),
            ([sys.executable, str(repo / "scripts/zugang_passwort.py"), "--help"], repo, "cli.password.description"),
            ([sys.executable, str(repo / "scripts/fall_ableiten.py"), "--help"], repo, "cli.derive.description"),
            ([sys.executable, str(repo / "install/beispiel.py"), "--help"], repo, "cli.example.description"),
            ([sys.executable, str(repo / "install/konfiguration.py"), "--help"], repo, "cli.config.description"),
        )
        for cmd, cwd, key in aufrufe:
            for sprache in ("de", "en"):
                with self.subTest(cmd=cmd[-2], sprache=sprache):
                    r = subprocess.run([*cmd[:-1], "--sprache", sprache, "--help"], cwd=cwd,
                                       capture_output=True, text=True, check=True)
                    norm = " ".join(r.stdout.split())
                    self.assertIn(sm.text(key, sprache=sprache), norm)
            self.assertNotEqual(sm.text(key, sprache="de"), sm.text(key, sprache="en"), key)


if __name__ == "__main__":
    unittest.main()
