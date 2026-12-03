"""Sprachmodul (ADR 0005, docs/i18n/sprachmodul-plan.md): Grammatik, Rückfall, Abdeckung von Schicht 4, Inventarskript.

Grammatik und Rückfall sind in klimacheck_web/sprachmodul.py festgelegt; die Tests prüfen die Sprachdateien und die
Ausgabe gegen dieselbe Funktion. Die Abdeckung bildet jede 1.0-Kennung über die im Bogen festgelegte Zuordnung auf
ihren 1.1-Schlüssel ab und vergleicht die Texte einzeln.
"""
import csv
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
BOGEN = WEB.parent / "docs/i18n/sprachmodul-1-wertelisten.md"
SCHLUESSEL = re.compile(r"^[a-z_]+(\.[A-Za-z0-9_:\-]+)+$")
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "scripts"))
from klimacheck_web import sprachmodul as sm, wertelisten  # noqa: E402
import sprachmodul_schicht4 as s4  # noqa: E402
import seitentexte  # noqa: E402
import meldungscodes as mc  # noqa: E402

# Festlegungen aus dem Bogen Schicht 4 (Abschnitt A)
GRUPPEN = {"Komfort": "comfort", "Luft": "air", "Oberfläche": "surface", "Strahlung": "radiation",
           "Energiebilanz": "energy_balance"}
VARIANTEN = {"quantity.variant.radiation_model_spinup", "quantity.variant.surface_mode_prescribed_air",
             "quantity.variant.instantaneous", "quantity.variant.recomputed_from_les",
             "quantity.variant.prescribed_10m_wind", "quantity.variant.prescribed_air"}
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

    def test_englische_hilfe_verwendet_alle_vier_abgeglichenen_quellen(self):
        from web import hilfe_bauen

        ueberschriften = {
            "kurzanleitung.md": "KlimaCheck Web – Quick guide",
            "anleitung.md": "KlimaCheck Web – User manual",
            "betriebsanleitung.md": "Operation: your work, references and results",
            "netzbetrieb.md": "KlimaCheck on a local network: server and browser on separate computers",
        }
        for pfad in hilfe_bauen.QUELLEN:
            with self.subTest(datei=pfad.name):
                hilfe_bauen.pruefe_englischen_quellstand(pfad)
                html = hilfe_bauen.quelle(pfad, "en")
                self.assertIn(f"<h1>{ueberschriften[pfad.name]}</h1>", html)
                self.assertNotIn('<div lang="de">', html)
                self.assertNotIn("source-sha256", html)
        handbuch = hilfe_bauen.quelle(hilfe_bauen.QUELLEN[1], "en")
        self.assertIn('<h2 id="schaltflaechen">12. Buttons</h2>', handbuch)
        self.assertIn('<a href="#netzbetrieb">Network operation</a>', handbuch)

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


class Schicht4Abdeckung(unittest.TestCase):
    """Jede 1.0-Kennung über die festgelegte Zuordnung auf ihren 1.1-Schlüssel; Texte einzeln verglichen."""

    @classmethod
    def setUpClass(cls):
        cls.de = sm._lade(I18N / "de.json")
        cls.zu = s4.zuordnungen(BOGEN.read_text(encoding="utf-8"))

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
        self.assertEqual(set(self.zu["B"]), set(p))
        self.assertEqual(len(set(self.zu["B"].values())), len(p))                 # keine zwei Felder auf einen Schlüssel
        for alt, neu in self.zu["B"].items():
            with self.subTest(feld=alt):
                self.assertEqual(p[alt]["text_key"], neu)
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
            self.assertEqual(ausgabe, {code: key for (typ, code), key in self.zu["C"].items() if typ == gruppe})
            self.assertEqual(wertelisten.beschriftungen(ausgabe, "de"), quelle)
            for code, text in quelle.items():
                with self.subTest(gruppe=gruppe, code=code):
                    self.assertEqual(self.de[self.zu["C"][(gruppe, code)]], text)
            self.assertEqual(len([1 for g, _ in self.zu["C"] if g == gruppe]), len(quelle))

    def test_materiallabels(self):
        self.assertEqual(wertelisten.MATERIALIEN, self.zu["E"])
        werte = s4.schluessel_aus_bogen(BOGEN.read_text(encoding="utf-8"))
        for name, key in self.zu["E"].items():
            with self.subTest(material=name):
                self.assertEqual(wertelisten.materialname(name, "de"), werte[key])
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

    def test_synchron_mit_bogen(self):
        import subprocess
        r = subprocess.run([sys.executable, str(WEB.parent / "scripts" / "sprachmodul_schicht4.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Meldungscodes(unittest.TestCase):
    """Gesamtkontrolle der Prüfbögen (scripts/meldungscodes.py): Verträge, Schreibweise, Pfade, Abdeckung."""

    def test_boegen_widerspruchsfrei_und_vollstaendig(self):
        import subprocess
        for option in ("--check", "--abdeckung"):
            r = subprocess.run([sys.executable, str(WEB.parent / "scripts" / "meldungscodes.py"), option],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, option + "\n" + r.stdout + r.stderr)

    def test_katalog_verlangt_beide_texte_und_den_oeffentlichen_vertrag(self):
        code = "msg.common.out_of_range"
        stelle = mc.Zuordnung(bogen="test", zeile=1, oeffentlich=frozenset({"field"}))
        vertrag = {code: [stelle]}
        de = {code: "{field}: außerhalb des Bereichs"}
        for en, status, text in (
            ({}, 1, "Text fehlt (en)"),
            ({code: "Outside the range"}, 1, "Parameter weichen ab (en)"),
            ({code: "{field}: outside the range"}, 0, "1 von 1 Meldungscodes"),
        ):
            with self.subTest(en=en), patch.object(sm, "laden", side_effect={"de": de, "en": en}.__getitem__), \
                    redirect_stdout(StringIO()) as ausgabe:
                self.assertEqual(mc.katalogpruefung(vertrag, []), status)
                self.assertIn(text, ausgabe.getvalue())

    def test_exportierte_parametervertraege(self):
        import subprocess
        with tempfile.TemporaryDirectory() as t:
            export = Path(t) / "meldungscodes.csv"
            r = subprocess.run([sys.executable, str(WEB.parent / "scripts/meldungscodes.py"), "--csv", str(export)],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertEqual(export.read_bytes(), (WEB.parent / "docs/i18n/meldungscodes.csv").read_bytes())
            with export.open(encoding="utf-8", newline="") as f:
                vertraege = {z["code"]: (z["parameter"], z["nur_protokoll"]) for z in csv.DictReader(f)}
        self.assertFalse([c for c, v in vertraege.items() if "?" in v])
        erwartet = {
            "msg.access.history_file_invalid": ("", "diagnostic_detail"),
            "msg.access.history_read_failed": ("", "error"),
            "msg.access.history_write_failed": ("", "error"),
            "msg.case_build.material_db_ids_in_both_parts": ("id_count ids", ""),
            "msg.case_build.roughness_limited_unchanged": ("cell_count dz_m limit_m vegetation_type z0_m z0_palm_m", ""),
            "msg.common.internal_error": ("", "diagnostic_detail"),
            "msg.common.text_required": ("field", ""),
            "msg.teaching_profile.file_invalid": ("", "diagnostic_detail"),
            "msg.teaching_profile.save_request_invalid": ("", "diagnostic_detail"),
        }
        for code, vertrag in erwartet.items():
            with self.subTest(code=code):
                self.assertEqual(vertraege[code], vertrag)

    def test_gegenbeispiele(self):
        """Die Prüfung findet, wofür sie da ist (Befunde der Durchsicht vom 22.11.2026)."""
        import meldungscodes as m
        bogen = """# Probe
Gelesen: `web/klimacheck_web/beispiel.py`.

## A. Beispiel (`beispiel.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 10 | a | `msg.probe.leer_und_voll` | `field` | |
| 11 | b | `msg.probe.leer_und_voll` | – | |
| 12 | c | `msg.probe.protokoll` | `case_id` | |
| 13 | d | `msg.probe.protokoll` | `case_id`; `path` nur Protokoll | |
| 14 | e | `msg.Test.bad` | – | |
| 15 | f | weder Code noch Behandlung | – | |
| 16 | g | `msg.probe.oeffentlicher_pfad` | `path` | |
| 17 | h | `msg.probe.eigen` (nicht `msg.probe.fremd`) | – | |
| 18 | i | entfällt (Werkzeug) | – | |
| 19 | Alter Text: „Die Auswahl entfällt“ | Behandlung offen | – | |
| 20 | j | `msg.probe.verweis` | wie Z. 10 | |

Querverweis im Text: `beispiel.py` Z. 999.
"""
        inventar = "datei,zeile,funktion,schicht,verwendung,dict_schluessel,platzhalter,vorlage,gruppe\n" + "".join(
            f"web/klimacheck_web/beispiel.py,{n},f,2,raise ValueError,,,x,meldung\n"
            for n in (10, 11, 14, 15, 18, 19, 999))
        with tempfile.TemporaryDirectory() as t:
            b_pfad, i_pfad = Path(t) / "sprachmodul-2-probe.md", Path(t) / "meldungsliste.csv"
            b_pfad.write_text(bogen, encoding="utf-8")
            i_pfad.write_text(inventar, encoding="utf-8")
            abdeckung = StringIO()
            with patch.object(m, "BOEGEN", [b_pfad]), patch.object(m, "INVENTAR", i_pfad):
                zo, befunde = m.lesen()
                je = m.pruefen(zo, befunde)
                with patch.object(sys, "argv", ["meldungscodes.py", "--abdeckung"]), redirect_stdout(abdeckung):
                    self.assertEqual(m.main(), 1)
        text = "\n".join(befunde)
        self.assertIn("Vertrag verschieden: msg.probe.leer_und_voll", text)       # leerer gegen nicht leeren Vertrag
        self.assertIn("Vertrag verschieden: msg.probe.protokoll", text)           # Protokollparameter verschieden
        self.assertIn("Schreibweise: msg.Test.bad", text)                         # falsche Schreibweise sichtbar
        self.assertIn("ohne Code und ohne Behandlung", text)
        self.assertIn("öffentlicher Parameter path", text)
        self.assertIn("Parametervertrag fehlt: msg.probe.verweis", text)
        self.assertIn("msg.probe.eigen", je)
        self.assertNotIn("msg.probe.fremd", je)                                   # Abgrenzung zählt nicht
        self.assertEqual(abdeckung.getvalue().splitlines(), [
            *(f"web/klimacheck_web/beispiel.py:{n}  x" for n in (14, 15, 19, 999)),
            "4 Meldungsstellen ohne Zuordnung",
        ])


class Meldungsliste(unittest.TestCase):
    """scripts/meldungsliste.py: Befunde der Durchsicht (22.11.2026) als Regressionstest."""

    @classmethod
    def setUpClass(cls):
        import meldungsliste
        cls.m = meldungsliste

    def scan(self, quelltext):
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "probe.py"
            p.write_text(quelltext, encoding="utf-8")
            alt = self.m.DATEIEN, self.m.ROOT
            self.m.DATEIEN, self.m.ROOT = [p], Path(t)
            try:
                return {z["vorlage"]: z for z in self.m.scan()}
            finally:
                self.m.DATEIEN, self.m.ROOT = alt

    def test_aufruf_ohne_objekt_und_kurzer_fehlertext(self):
        z = self.scan('add("Eine Meldung")\nraise ValueError("Zu kurz")\n')
        self.assertEqual(z["Eine Meldung"]["verwendung"], "aufruf add")
        self.assertEqual(z["Zu kurz"]["verwendung"], "raise ValueError")

    def test_format_und_umwandlung_bleiben_im_inventar(self):
        z = self.scan('x = []\nx.append(f"Wert {v:.2f} und {w!r} für die Fläche")\n')
        self.assertIn("Wert {v:.2f} und {w!r} für die Fläche", z)

    def test_literale_klammern_kein_platzhalter(self):
        rx = self.m.muster("Code {{code}} fehlt: {name}")
        self.assertTrue(rx.match("Code {code} fehlt: abc"))
        self.assertFalse(rx.match("Code X fehlt: abc"))

    def test_migration_nur_im_meldungsfeld(self):
        e = [{"datei": "core/klimacheck_core/ablegen.py", "zeile": 1, "vorlage": "Abgelegt am {tag} in {ordner}"},
             {"datei": "core/klimacheck_core/ablegen.py", "zeile": 2, "vorlage": "Abgelegt am {tag} in Ordner {x}"},
             {"datei": "core/klimacheck_core/ablegen.py", "zeile": 3, "vorlage": "Kein Ordner für {fall} gefunden"},
             {"datei": "core/klimacheck_core/anders.py", "zeile": 4, "vorlage": "Nicht abgelegt wegen {grund}"}]
        dateien = [("ablage.json", {"hinweis": "Kein Ordner für kc_1 gefunden"}),             # eindeutig (Z. 3)
                   ("ablage.json", {"hinweis": "Abgelegt am heute in Ordner a"}),             # Z. 1 und 2: mehrdeutig
                   ("ablage.json", {"hinweis": "Nicht abgelegt wegen Platzmangel"}),          # anderer Erzeuger
                   ("ablage.json", {"notiz": "Kein Ordner für kc_2 gefunden"}),               # falscher Pfad
                   ("paket.json", {"hinweis": "Kein Ordner für kc_3 gefunden"})]              # falsche Datei
        with tempfile.TemporaryDirectory() as t:
            for i, (name, inhalt) in enumerate(dateien):
                d = Path(t) / f"p{i}"
                d.mkdir()
                (d / name).write_text(json.dumps(inhalt), encoding="utf-8")
            _, zuordnung = self.m.daten_zaehlen(e, Path(t))
        self.assertEqual(set(zuordnung), set(self.m.MIGRATION))
        z = zuordnung[("ablage.json", "hinweis")]
        self.assertEqual(z["gesamt"], 3)                                             # nur ablage.json → hinweis
        self.assertEqual(z["eindeutig"], 1)
        self.assertEqual(z["mehrdeutig (legacy_text)"], 1)
        self.assertEqual(z["ohne Vorlage (legacy_text)"], 1)
        self.assertEqual(sum(zuordnung[("*_fall.json", "palm_anpassungen[]")].values()), 0)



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
        from klimacheck_web import benutzer, zugang

        de, en = sm.laden("de"), sm.laden("en")
        for seite in (benutzer.SEITE, benutzer.SEITE_V2, zugang.SEITE):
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


if __name__ == "__main__":
    unittest.main()
