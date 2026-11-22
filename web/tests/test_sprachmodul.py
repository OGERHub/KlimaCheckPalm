"""Sprachmodul (ADR 0005, docs/i18n/sprachmodul-plan.md): Grammatik, Rückfall, Abdeckung von Schicht 4, Inventarskript.

Grammatik und Rückfall sind in klimacheck_web/sprachmodul.py festgelegt; die Tests prüfen die Sprachdateien und die
Ausgabe gegen dieselbe Funktion. Die Abdeckung bildet jede 1.0-Kennung über die im Bogen festgelegte Zuordnung auf
ihren 1.1-Schlüssel ab und vergleicht die Texte einzeln.
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

WEB = Path(__file__).resolve().parents[1]
PAKET = WEB / "klimacheck_web"
I18N = PAKET / "i18n"
BOGEN = WEB.parent / "docs/i18n/sprachmodul-1-wertelisten.md"
SCHLUESSEL = re.compile(r"^[a-z_]+(\.[A-Za-z0-9_:\-]+)+$")
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "scripts"))
from klimacheck_web import sprachmodul as sm  # noqa: E402
import sprachmodul_schicht4 as s4  # noqa: E402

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


class Sprachdateien(unittest.TestCase):
    def setUp(self):
        self.de = sm._lade(I18N / "de.json")

    def test_form(self):
        for p in sorted(I18N.glob("*.json")):
            with self.subTest(datei=p.name):
                self.assertEqual(formfehler(sm._lade(p)), [])

    def test_andere_sprachen(self):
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

    def test_felder(self):
        p = json.loads((PAKET / "parameter.json").read_text(encoding="utf-8"))["felder"]
        self.assertEqual(set(self.zu["B"]), set(p))
        self.assertEqual(len(set(self.zu["B"].values())), len(p))                 # keine zwei Felder auf einen Schlüssel
        for alt, neu in self.zu["B"].items():
            with self.subTest(feld=alt):
                self.assertEqual(self.de[f"{neu}.title"], p[alt]["titel"])
                self.assertEqual(self.de[f"{neu}.short"], p[alt]["kurz"])
                self.assertEqual(self.de[f"{neu}.text"], p[alt]["text"])
        self.assertEqual(len([k for k in self.de if k.startswith("field.")]), 3 * len(p))

    def test_rechte_werkzeuge_auswertungen(self):
        from klimacheck_web import profile
        for gruppe, quelle in (("Recht", profile.RECHTE), ("Werkzeug", profile.WERKZEUGE),
                               ("Auswertung", profile.AUSWERTUNGEN)):
            for code, text in quelle.items():
                with self.subTest(gruppe=gruppe, code=code):
                    self.assertEqual(self.de[self.zu["C"][(gruppe, code)]], text)
            self.assertEqual(len([1 for g, _ in self.zu["C"] if g == gruppe]), len(quelle))

    def test_materiallabels(self):
        html = (PAKET / "static/index.html").read_text(encoding="utf-8")
        mname = dict(re.findall(r"(\w+):'([^']*)'", re.search(r"const MNAME=\{(.*?)\};", html).group(1)))
        self.assertEqual(set(self.zu["E"]), set(mname))
        for name, text in mname.items():
            with self.subTest(material=name):
                self.assertEqual(self.de[self.zu["E"][name]], text)

    def test_baumnamen(self):
        n = json.loads((PAKET / "baumnamen.json").read_text(encoding="utf-8"))
        for gattung, name in n.items():
            self.assertEqual(self.de.get(f"species.{gattung}.name"), name, gattung)
        self.assertEqual(len([k for k in self.de if k.startswith("species.")]), len(n))

    def test_synchron_mit_bogen(self):
        import subprocess
        r = subprocess.run([sys.executable, str(WEB.parent / "scripts" / "sprachmodul_schicht4.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


class Meldungscodes(unittest.TestCase):
    """Gesamtkontrolle der Prüfbögen: gleicher Code, gleicher Parametervertrag; keine Serverpfade öffentlich."""

    def test_boegen_widerspruchsfrei(self):
        import subprocess
        r = subprocess.run([sys.executable, str(WEB.parent / "scripts" / "meldungscodes.py"), "--check"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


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


if __name__ == "__main__":
    unittest.main()
