"""Nutzerverwaltung Schritt 1: Zugang = Nutzervorlage plus Abweichungen (nur synthetische Bestände).

„Nutzervorlage“ ist ein Profil der Profildatei, auf das ein Zugang verweist; nicht die Projektrolle „vorlage“
(``zugaenge.rolle``) und nicht die Lernwegvorlagen. Reihenfolge wie im Auftrag: Format, Orakel vorher/nachher,
Migration, HTTP entziehen/erteilen, Materialrecht, Expertenschalter.
"""
import copy
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "web"), str(REPO / "core")]   # Einzellauf ohne PYTHONPATH wie die übrigen Tests
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import profile  # noqa: E402
from klimacheck_web import mitgliedschaft as mg, zugaenge as za  # noqa: E402

PROFILE = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]


def skript():
    spec = importlib.util.spec_from_file_location("zugaenge_nutzervorlage", REPO / "scripts/zugaenge_nutzervorlage.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def alter_bestand() -> dict:
    """Zugangsdatei im bisherigen Format (Modell 2 mit ``profil``, ``palm_experte``), alle Sonderfälle einmal."""
    d = mg.leer2()
    faelle = {  # login: (profil, beobachter, aktiv, gast, palm_experte)
        "schule": ("unterricht", False, True, False, False),
        "forschung": ("wissenschaft", False, True, False, False),
        "experte": ("wissenschaft", False, True, False, True),
        "experte_beob": ("wissenschaft", True, True, False, True),
        "experte_gast": ("wissenschaft", False, True, True, True),
        "experte_inaktiv": ("wissenschaft", False, False, False, True),
        "beob": ("offen", True, True, False, False),
        "gast": ("offen", False, True, True, False),
        "kurs": ("bachelor_modellieren_2026", False, True, False, False),
    }
    for i, (login, (p, beob, aktiv, gast, experte)) in enumerate(faelle.items()):
        d["zugaenge"][login] = {"id": f"{i:032x}", "login": login, "passwort": "pbkdf2$synthetisch", "profil": p,
                                "bereich": mg.HAUPT2, "beobachter": beob, "aktiv": aktiv, "alias": login,
                                "palm_experte": experte, "sitzungsrevision": 3, "gast": gast}
    return d


class Format(unittest.TestCase):
    def test_neuer_zugang(self):
        z = za.zugang_neu("neu", "Startpasswort!9", "unterricht")
        self.assertEqual((z["nutzervorlage"], z["abweichungen"]), ("unterricht", {}))
        self.assertNotIn("profil", z)
        self.assertNotIn("palm_experte", z)

    def bestand(self, **zusatz):
        d = za.leer()
        d["zugaenge"]["aa"] = {**za.zugang_neu("aa", "Startpasswort!9", "unterricht"), **zusatz}
        return d

    def test_altes_format_wird_nicht_gelesen(self):
        za.pruefe(self.bestand())
        for zusatz in ({"profil": "unterricht"}, {"palm_experte": False}):
            with self.subTest(zusatz=zusatz), self.assertRaises(Meldung) as e:
                za.pruefe(self.bestand(**zusatz))
            self.assertEqual(e.exception.code, "msg.access.user_file_invalid")
        d = self.bestand()
        d["zugaenge"]["aa"]["profil"] = d["zugaenge"]["aa"].pop("nutzervorlage")
        with self.assertRaises(Meldung):
            za.pruefe(d)

    def test_abweichungen_nur_rechte_mit_bekannten_rechten_und_wahrheitswerten(self):
        za.pruefe(self.bestand(abweichungen={"rechte": {"batch": True, "rechnen": False}}))
        for abw in (None, [], {"darstellung": {}}, {"rechte": []}, {"rechte": {"fliegen": True}},
                    {"rechte": {"batch": 1}}):
            with self.subTest(abw=abw), self.assertRaises(Meldung):
                za.pruefe(self.bestand(abweichungen=abw))

    def test_wirksames_profil(self):
        nv = PROFILE["unterricht"]
        vorher = copy.deepcopy(nv)
        p = za.wirksames_profil(nv, {"rechte": {"rechnen": False, "batch": True, "palm_bearbeiten": True}})
        self.assertEqual(p["rechte"], [r for r in profile.RECHTE if r in {"szenarien_bearbeiten", "batch", "palm_bearbeiten"}])
        self.assertEqual({k: v for k, v in p.items() if k != "rechte"}, {k: v for k, v in nv.items() if k != "rechte"})
        self.assertEqual(nv, vorher)
        self.assertEqual(za.wirksames_profil(nv, {}), nv)

    def test_abweichung_gleich_nutzervorlage_wird_entfernt(self):
        nv = PROFILE["unterricht"]
        z = za.zugang_neu("aa", "Startpasswort!9", "unterricht")
        za.rechte_abweichen(z, nv, {"rechnen": True})
        self.assertEqual(z["abweichungen"], {})
        za.rechte_abweichen(z, nv, {"rechnen": False, "batch": True})
        self.assertEqual(z["abweichungen"], {"rechte": {"rechnen": False, "batch": True}})
        za.rechte_abweichen(z, nv, {"rechnen": True, "batch": False})
        self.assertEqual(z["abweichungen"], {})

    def test_palm_bearbeiten_in_keiner_nutzervorlage(self):
        self.assertIn("palm_bearbeiten", profile.RECHTE)
        d = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))
        self.assertTrue(all("palm_bearbeiten" not in p["rechte"] for p in d["profile"].values()))
        d["profile"]["wissenschaft"]["rechte"].append("palm_bearbeiten")
        with self.assertRaises(Meldung):
            profile.pruefe(d)


class Orakel(unittest.TestCase):
    """Wirksame Rechte vorher = nachher; dasselbe Skript läuft lesend gegen die Entwicklungskopie."""

    def test_migration_aendert_keine_wirksamen_rechte(self):
        alt = alter_bestand()
        neu, _ = mg.nutzervorlage_migrieren(alt)
        self.assertEqual(skript().vergleichen(alt, neu, PROFILE), [])

    def test_orakel_erkennt_abweichung(self):
        alt = alter_bestand()
        neu, _ = mg.nutzervorlage_migrieren(alt)
        neu["zugaenge"]["experte"]["abweichungen"] = {}
        neu["zugaenge"]["schule"]["abweichungen"] = {"rechte": {"rechnen": False}}
        self.assertEqual(sorted(skript().vergleichen(alt, neu, PROFILE)), ["experte", "schule"])

    def test_orakel_erkennt_veraenderte_uebrige_felder(self):
        alt = alter_bestand()
        neu, _ = mg.nutzervorlage_migrieren(alt)
        neu["zugaenge"]["kurs"]["sitzungsrevision"] += 1
        neu["laufordnung"]["lauf"] = {"ersteller_id": "0" * 32}
        self.assertEqual(sorted(skript().vergleichen(alt, neu, PROFILE)), ["*bestand", "kurs"])

    def test_sonderfaelle_vorher(self):
        o = skript()
        alt = alter_bestand()
        rechte = {login: o.rechte_vorher(z, PROFILE) for login, z in alt["zugaenge"].items()}
        self.assertIn("palm_bearbeiten", rechte["experte"])
        for login in ("experte_beob", "experte_gast", "experte_inaktiv", "forschung"):
            self.assertNotIn("palm_bearbeiten", rechte[login], login)
        self.assertEqual(rechte["gast"], set())


class Migration(unittest.TestCase):
    def test_felder(self):
        alt = alter_bestand()
        neu, bericht = mg.nutzervorlage_migrieren(alt)
        mg.pruefe2(neu)
        for login, a in alt["zugaenge"].items():
            n = neu["zugaenge"][login]
            self.assertEqual(n["nutzervorlage"], a["profil"])
            self.assertEqual(n["abweichungen"], {"rechte": {"palm_bearbeiten": True}} if a["palm_experte"] else {})
            rest = {k: v for k, v in a.items() if k not in ("profil", "palm_experte")}
            self.assertEqual({k: v for k, v in n.items() if k not in ("nutzervorlage", "abweichungen")}, rest)
        self.assertEqual(bericht, {"zugaenge": 9, "palm_bearbeiten": 4})
        self.assertIn("profil", alt["zugaenge"]["schule"])           # Eingabe unverändert

    def test_neues_format_nicht_erneut_migrieren(self):
        neu, _ = mg.nutzervorlage_migrieren(alter_bestand())
        with self.assertRaises(ValueError):
            mg.nutzervorlage_migrieren(neu)

    def test_skript_schreibt_nur_neue_datei_und_nennt_keine_namen(self):
        o = skript()
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            (t / "alt.json").write_text(json.dumps(alter_bestand()))
            (t / "profile.json").write_text(json.dumps({"version": 1, "profile": PROFILE}))
            aus = io.StringIO()
            with redirect_stdout(aus):
                self.assertEqual(o.main(["migrieren", "--alt", str(t / "alt.json"), "--neu", str(t / "neu.json"),
                                         "--profile", str(t / "profile.json")]), 0)
            mg.pruefe2(json.loads((t / "neu.json").read_text()))
            self.assertEqual(json.loads((t / "alt.json").read_text()), alter_bestand())
            for login in alter_bestand()["zugaenge"]:
                self.assertNotIn(login, aus.getvalue())
            with redirect_stdout(io.StringIO()), self.assertRaises(SystemExit):
                o.main(["migrieren", "--alt", str(t / "alt.json"), "--neu", str(t / "neu.json"),
                        "--profile", str(t / "profile.json")])
            aus = io.StringIO()
            with redirect_stdout(aus):
                self.assertEqual(o.main(["vergleichen", "--alt", str(t / "alt.json"),
                                         "--profile", str(t / "profile.json")]), 0)
            self.assertNotIn("schule", aus.getvalue())


class Vergabe(unittest.TestCase):
    """palm_bearbeiten vergibt nur, wer es selbst hat; in Schritt 1 nur der Admin (eigene_rechte=None); seit Schritt 2 nur in Rollen mit Expertenmodus (Forschung)."""

    def setUp(self):
        self.d = za.leer()
        self.d["zugaenge"]["aa"] = za.zugang_neu("aa", "Startpasswort!9", "forschung")
        self.profile = {k: PROFILE[k] for k in ("forschung", "unterricht")}

    def test_admin_schaltet_experten_als_abweichung(self):
        aus = za.verwalten(self.d, "zugang_aendern", {"login": "aa", "rechte": {"palm_bearbeiten": True}}, self.profile)
        self.assertEqual(aus["daten"]["zugaenge"]["aa"]["abweichungen"], {"rechte": {"palm_bearbeiten": True}})
        # Aktionsprotokoll: nur die nichtsprechende Zugangskennung, kein Login (Löschfristen 13.12.2026)
        self.assertEqual(aus["palm_freigabe"], {"zugang_id": self.d["zugaenge"]["aa"]["id"], "palm_bearbeiten": True})
        aus = za.verwalten(aus["daten"], "zugang_aendern", {"login": "aa", "rechte": {"palm_bearbeiten": False}},
                           self.profile)
        self.assertEqual(aus["daten"]["zugaenge"]["aa"]["abweichungen"], {})

    def test_nur_wer_das_recht_hat(self):
        ohne = set(PROFILE["forschung"]["rechte"])
        with self.assertRaises(profile.Verboten):
            za.verwalten(self.d, "zugang_aendern", {"login": "aa", "rechte": {"palm_bearbeiten": True}}, self.profile,
                         eigene_rechte=ohne)
        aus = za.verwalten(self.d, "zugang_aendern", {"login": "aa", "rechte": {"palm_bearbeiten": True}}, self.profile,
                           eigene_rechte=ohne | {"palm_bearbeiten"})
        self.assertEqual(aus["daten"]["zugaenge"]["aa"]["abweichungen"], {"rechte": {"palm_bearbeiten": True}})

    def test_wechsel_der_nutzervorlage_normalisiert(self):
        aus = za.verwalten(self.d, "zugang_aendern", {"login": "aa", "rechte": {"batch": False}}, self.profile)
        self.assertEqual(aus["daten"]["zugaenge"]["aa"]["abweichungen"], {"rechte": {"batch": False}})
        aus = za.verwalten(aus["daten"], "zugang_aendern", {"login": "aa", "nutzervorlage": "unterricht"}, self.profile)
        self.assertEqual(aus["daten"]["zugaenge"]["aa"]["abweichungen"], {})   # batch fehlt dort ohnehin


class ZugangHTTP(unittest.TestCase):
    """Entziehen/erteilen wirkt bei der nächsten Anfrage mit demselben Cookie; Material und Expertenmodus."""

    @classmethod
    def setUpClass(cls):
        from web.tests import test_zugaenge_web
        cls.basis = test_zugaenge_web.Zugangsmodell
        cls.basis.setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.basis.tearDownClass()

    def setUp(self):
        self.t = self.basis("test_admin_kann_eigenes_passwort_setzen")
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.addCleanup(self.t.tearDown)

    def rechte(self, login, **rechte):
        url = "/api/admin/zugaenge"
        revision = self.t.req("GET", url, admin=True)[2]["revision"]
        code, _, antwort = self.t.req("POST", url, {"aktion": "zugang_aendern", "revision": revision,
                                                    "daten": {"login": login, "rechte": rechte}}, admin=True)
        self.assertEqual(code, 200, antwort)

    def batchstart(self, cookie):
        return self.t.req("POST", "/api/batch/start", {}, cookie=cookie + "; kc_sprache2=en")

    def test_entziehen_und_erteilen_mit_demselben_cookie(self):
        d = json.loads(self.t.path.read_text())
        d["zugaenge"]["eigner"]["nutzervorlage"] = "wissenschaft"     # batch und rechnen (profile.WEGRECHTE)
        self.t.path.write_text(json.dumps(d))
        cookie = self.t.anmelden("eigner")
        self.assertEqual(self.batchstart(cookie)[0], 422)              # Rechte aus der Nutzervorlage
        self.rechte("eigner", rechnen=False)
        code, _, antwort = self.batchstart(cookie)
        self.assertEqual(code, 403, antwort)
        self.assertEqual(antwort["message"]["code"], "msg.access.permission_denied")
        self.assertEqual(json.loads(self.t.path.read_text())["zugaenge"]["eigner"]["abweichungen"],
                         {"rechte": {"rechnen": False}})
        self.rechte("eigner", rechnen=True)
        self.assertEqual(self.batchstart(cookie)[0], 422)
        self.assertEqual(json.loads(self.t.path.read_text())["zugaenge"]["eigner"]["abweichungen"], {})

    def test_materialrecht_als_abweichung(self):
        cookie = self.t.anmelden("eigner")                             # Nutzervorlage unterricht: ohne Materialrecht
        code, _, antwort = self.t.req("POST", "/api/szenario", {"standort": "fremd", "name": "plan", "kopie_von": "ist"},
                                      cookie=cookie)
        self.assertEqual(code, 200, antwort)
        q = {"eintrag": {}, "standort": "fremd", "szenario": "plan", "begruendung": "x"}

        def code():
            c, _, a = self.t.req("POST", "/api/materialien", q, cookie=cookie + "; kc_sprache2=en")
            return c, (a.get("message") or {}).get("params", {}).get("permission")

        self.assertEqual(code(), (403, "edit_materials"))
        self.rechte("eigner", materialien_bearbeiten=True)
        self.assertNotEqual(code()[1], "edit_materials")
        self.assertIn("materialien_bearbeiten", self.t.req("GET", "/api/profil", cookie=cookie)[2]["profil"]["rechte"])
        self.rechte("eigner", materialien_bearbeiten=False)
        self.assertEqual(code(), (403, "edit_materials"))

    def test_ist_im_materialeditor_fuer_die_projektleitung(self):
        """Projektleitung ist Chef (creu 26.12.2026): mit materialien_bearbeiten schreibt die Leitung den
        Materialeditor auch im Ist; mit höchster Stufe Einfach weiterhin nicht (Sperrgrund ist), ein Mitglied nicht."""
        self.rechte("eigner", materialien_bearbeiten=True)
        cookie = self.t.anmelden("eigner")
        url = "/api/materialien?standort=fremd&szenario=ist"
        c, _, m = self.t.req("GET", url, cookie=cookie)
        self.assertEqual((c, m["schreiben"], m["schreibgrund"]), (200, True, None), m)
        _, _, vorlage = self.t.req("GET", "/api/materialien/eintrag?id=katalog:4&standort=fremd&szenario=ist", admin=True)
        r = copy.deepcopy(vorlage["stand"]["eintraege"]["katalog:4"])
        r.update(id="eigen:ist_leitung", name="Prüffläche der Leitung")
        c, _, antwort = self.t.req("POST", "/api/materialien", {"eintrag": r, "standort": "fremd", "szenario": "ist",
                                                               "begruendung": "Synthetischer Test"}, cookie=cookie)
        self.assertEqual(c, 200, antwort)
        d = json.loads(self.t.path.read_text())
        d["zugaenge"]["eigner"]["nutzervorlage"] = "sus"                       # höchste Stufe Einfach
        self.t.path.write_text(json.dumps(d))
        self.rechte("eigner", materialien_bearbeiten=True)
        self.assertEqual(self.t.req("GET", url, cookie=cookie)[2]["schreibgrund"], "ist")
        d = json.loads(self.t.path.read_text())
        d["projekte"]["fremd"]["mitglieder"].append(d["zugaenge"]["gruppe"]["id"])
        self.t.path.write_text(json.dumps(d))
        self.rechte("gruppe", materialien_bearbeiten=True)
        self.assertEqual(self.t.req("GET", url, cookie=self.t.anmelden("gruppe"))[2]["schreibgrund"], "ist")

    def test_eigene_belaege_und_sperrgrund_folgen_der_abweichung(self):
        """Materialkorrektur aus main mit dem Rechtemodell aus Schritt 1: Recht materialien_bearbeiten als Abweichung
        am Zugang steuert die Gruppe „Eigene Materialien“ (GET /api/materialien/belaege, bibliothek_erlaubt), den
        Sperrgrund im Editor (schreibgrund) und die Zuweisung im Belag-Werkzeug."""
        self.assertIsNotNone(PROFILE["unterricht"]["unterricht"]["materialien"])   # Nutzervorlage mit Materialauswahl
        cookie = self.t.anmelden("eigner")
        code, _, antwort = self.t.req("POST", "/api/szenario", {"standort": "fremd", "name": "plan", "kopie_von": "ist"},
                                      cookie=cookie)
        self.assertEqual(code, 200, antwort)
        _, _, vorlage = self.t.req("GET", "/api/materialien/eintrag?id=katalog:4&standort=fremd&szenario=plan", admin=True)
        r = copy.deepcopy(vorlage["stand"]["eintraege"]["katalog:4"])
        r.update(id="eigen:abweichung", name="Eigene Prüffläche")
        code, _, antwort = self.t.req("POST", "/api/admin/materialien", {"eintrag": r, "standort": "fremd", "szenario": "plan",
                                                                         "begruendung": "Synthetischer Test"}, admin=True)
        self.assertEqual(code, 200, antwort)

        def stand():
            c, _, b = self.t.req("GET", "/api/materialien/belaege?standort=fremd&szenario=plan", cookie=cookie)
            self.assertEqual(c, 200, b)
            c, _, m = self.t.req("GET", "/api/materialien?standort=fremd&szenario=plan", cookie=cookie)
            self.assertEqual(c, 200, m)
            return b["voraussetzung"], {e["id"]: e for e in b["eintraege"]}, m["schreiben"], m["schreibgrund"]

        self.assertEqual(stand(), ("recht_materialien", {}, False, "recht"))     # Nutzervorlage ohne Materialrecht
        self.rechte("eigner", materialien_bearbeiten=True)
        voraussetzung, eintraege, schreiben, grund = stand()
        self.assertEqual((voraussetzung, schreiben, grund), (None, True, None))
        self.assertTrue(eintraege["eigen:abweichung"]["zuweisbar"], eintraege)
        zuweisung = {"standort": "fremd", "szenario": "plan",
                     "massnahme": {"typ": "belag", "rechteck": [1010, 2000, 1012, 2002], "material": "rasen"},
                     "materialauswahl": {"material": {"id": "eigen:abweichung",
                                                      "revision": eintraege["eigen:abweichung"]["revision"]}}}
        code, _, antwort = self.t.req("POST", "/api/massnahme", zuweisung, cookie=cookie)
        self.assertEqual(code, 200, antwort)
        self.rechte("eigner", materialien_bearbeiten=False)
        self.assertEqual(stand(), ("recht_materialien", {}, False, "recht"))
        self.assertEqual(self.t.req("POST", "/api/massnahme", zuweisung, cookie=cookie)[0], 403)
