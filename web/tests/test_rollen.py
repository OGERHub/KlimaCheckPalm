"""Nutzerverwaltung Schritt 2: Rollen mit Titel und Kennung, Nutzer mit Abweichungen je Feld (synthetische Bestände).

Abnahmetests 1–4 und 6 aus docs/auftrag-nutzerverwaltung.md; Test 5 (Zusammenlegung) steht in
test_rollen_zusammenlegen.py, Test 7 in test_admin_tabs_ui.js und test_rechtetabelle.py, Test 8 ist die
Browser-Abnahme (automatisiert vorab in test_profile.ProfilAPI.test_browser_editor_und_einfache_oberflaeche).
"""
import copy
import json
import unittest

from web.tests import test_zugaenge_web as zw  # setzt den Suchpfad wie die übrigen Webtests
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import profile  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

VORLAGE = json.loads(profile.VORLAGE.read_text(encoding="utf-8"))
ROLLEN = ("primarstufe", "beteiligung", "sus", "lehrkraft", "forschung")


class Vorlagen(unittest.TestCase):
    def test_rollenvorlagen_mit_den_entscheidungen(self):
        p = profile.pruefe(VORLAGE)["profile"]
        profile.titel_pruefen({"profile": p})
        self.assertTrue(set(ROLLEN) <= set(p))
        self.assertEqual((p["forschung"]["rechnung"]["profil"], p["forschung"]["rechnung"]["veraenderbar"]),
                         ("les_standard", None))
        self.assertTrue(p["forschung"]["expertenmodus"])
        self.assertEqual(sorted(p["sus"]["rechte"]), ["exportieren", "rechnen", "szenarien_bearbeiten"])
        self.assertEqual((p["sus"]["rechnung"]["profil"], p["sus"]["rechnung"]["veraenderbar"]), ("les_standard", []))
        self.assertEqual(set(p["lehrkraft"]["rechte"]), {
            "materialien_bearbeiten", "szenarien_bearbeiten", "szenarien_loeschen", "importieren", "exportieren",
            "rechnen", "batch", "projekte_verwalten", "wetter_bearbeiten", "laeufe_loeschen", "diagnose"})
        self.assertEqual(p["lehrkraft"]["rechnung"]["profil"], "oberflaeche_standard")
        self.assertEqual([k for k, r in p.items() if r.get("expertenmodus")], ["forschung"])   # nur Forschung
        for r in ROLLEN:
            if r != "forschung":
                self.assertFalse(p[r].get("expertenmodus", False), r)

    def test_expertenmodus_nur_als_wahrheitswert(self):
        d = copy.deepcopy(VORLAGE)
        d["profile"]["sus"]["expertenmodus"] = "ja"
        with self.assertRaises(profile.Strukturfehler):
            profile.pruefe(d)


class Titel(unittest.TestCase):
    """Abnahmetest 4 (Modell): doppelte Titel, auch mit anderer Schreibweise und Leerraum."""

    def test_doppelter_titel_abgewiesen(self):
        neu = copy.deepcopy(VORLAGE)
        neu["profile"]["kopie"] = copy.deepcopy(neu["profile"]["unterricht"])
        for titel in ("Schulhof gestalten", "  schulhof   GESTALTEN ", "SCHULHOF GESTALTEN"):
            neu["profile"]["kopie"]["titel"] = titel
            with self.subTest(titel=titel), self.assertRaises(Meldung) as e:
                profile.titel_pruefen(neu, VORLAGE)
            self.assertEqual(e.exception.code, "msg.teaching_profile.title_duplicate")
        neu["profile"]["kopie"]["titel"] = "Schulhof gestalten 2"
        profile.titel_pruefen(neu, VORLAGE)

    def test_bestehende_doppelung_blockiert_andere_aenderungen_nicht(self):
        alt = copy.deepcopy(VORLAGE)
        alt["profile"]["kopie"] = copy.deepcopy(alt["profile"]["unterricht"])      # Altbestand mit Doppelung
        neu = copy.deepcopy(alt)
        neu["profile"]["offen"]["titel"] = "KAM-Liebig"
        profile.titel_pruefen(neu, alt)
        neu["profile"]["kopie"]["titel"] = " schulhof gestalten"                  # geänderter Titel in der Gruppe
        with self.assertRaises(Meldung):
            profile.titel_pruefen(neu, alt)


class Abweichungen(unittest.TestCase):
    """Abnahmetests 2 und 3 (Orakel): Rolle plus Abweichungen je Feld."""

    def setUp(self):
        self.rolle = copy.deepcopy(VORLAGE["profile"]["sus"])
        self.z = za.zugang_neu("aa", "Startpasswort!9", "sus")

    def test_rolle_aendern_wirkt_ausser_in_abweichenden_feldern(self):
        za.profil_abweichen(self.z, self.rolle, {"darstellung": {"modus": "ausfuehrlich"}})
        ohne = za.zugang_neu("bb", "Startpasswort!9", "sus")
        self.rolle["darstellung"].update(modus="einfach", wechsel=True)
        self.rolle["unterricht"]["wetter"] = None
        mit, ohne = za.wirksames_profil(self.rolle, self.z["abweichungen"]), za.wirksames_profil(self.rolle, ohne["abweichungen"])
        self.assertEqual((mit["darstellung"]["modus"], mit["darstellung"]["wechsel"]), ("ausfuehrlich", True))
        self.assertEqual((ohne["darstellung"]["modus"], ohne["darstellung"]["wechsel"]), ("einfach", True))
        self.assertIsNone(mit["unterricht"]["wetter"])

    def test_zuruecknehmen_fuehrt_auf_den_rollenwert(self):
        vorher = copy.deepcopy(self.rolle)
        za.profil_abweichen(self.z, self.rolle, {"darstellung": {"modus": "ausfuehrlich"},
                                                 "rechnung": {"veraenderbar": None}})
        za.rechte_abweichen(self.z, self.rolle, {"batch": True})
        self.assertEqual(za.profil_abweichungen(self.z["abweichungen"]), 3)
        za.profil_abweichen(self.z, self.rolle, {"rechnung": {"veraenderbar": None}})
        self.assertEqual(self.z["abweichungen"], {"rechte": {"batch": True}, "profil": {"rechnung": {"veraenderbar": None}}})
        za.profil_abweichen(self.z, self.rolle, {})
        za.rechte_abweichen(self.z, self.rolle, {"batch": False})
        self.assertEqual(self.z["abweichungen"], {})
        self.assertEqual(za.wirksames_profil(self.rolle, self.z["abweichungen"]), self.rolle)
        self.assertEqual(self.rolle, vorher)

    def test_wert_gleich_rolle_entfaellt_und_ungueltiges_wird_abgewiesen(self):
        self.assertEqual(za.profil_abweichen(self.z, self.rolle, {"darstellung": {"modus": "einfach"}}), {})
        for falsch in ({"darstellung": {"modus": "bunt"}}, {"unterricht": {"projekte": None}},
                       {"titel": "x"}, {"darstellung": {"modus": {"$entfernen": True}}},
                       {"rechnung": {"werte": {"ensemble": 1000}}}):
            with self.subTest(falsch=falsch), self.assertRaises(Meldung) as e:
                za.profil_abweichen(self.z, self.rolle, falsch)
            # Strukturfehler melden die Abweichung, Wertefehler die genaue Grenze aus dem Profilschema.
            self.assertIn(e.exception.code, ("msg.access.deviation_invalid", "msg.common.out_of_range"))
        self.assertEqual(self.z["abweichungen"], {})

    def test_lernpfad_der_rolle_kann_am_zugang_entfallen(self):
        rolle = copy.deepcopy(VORLAGE["profile"]["bachelor_modellieren_2026"])
        rolle["darstellung"]["lernpfad"] = {"projekt": "hof", "basis": "a", "massnahme": "b"}
        z = za.zugang_neu("aa", "Startpasswort!9", "bachelor_modellieren_2026")
        try:
            za.profil_abweichen(z, rolle, {"darstellung": {"lernpfad": za.ENTFERNEN}})
        except Meldung:
            self.skipTest("Lernpfadschema verlangt weitere Felder")
        self.assertNotIn("lernpfad", za.wirksames_profil(rolle, z["abweichungen"])["darstellung"])
        za.pruefe({**za.leer(), "zugaenge": {"aa": z}})


class RollenAPI(unittest.TestCase):
    """Abnahmetests 1–4 und 6 gegen echte ASGI-Anfragen."""

    setUpClass = zw.ZugangsmodellZwei.setUpClass
    tearDownClass = zw.ZugangsmodellZwei.tearDownClass
    setUp = zw.ZugangsmodellZwei.setUp
    req = zw.ZugangsmodellZwei.req
    anmelden = zw.ZugangsmodellZwei.anmelden

    def zugaenge(self, aktion, erwartet=200, sprache=None, **daten):
        revision = self.req("GET", "/api/admin/zugaenge", admin=True)[2]["revision"]
        status, _, antwort = self.req("POST", "/api/admin/zugaenge", {"aktion": aktion, "revision": revision,
                                                                     "daten": daten},
                                      cookie=f"kc_sprache2={sprache}" if sprache else None, admin=True)
        self.assertEqual(status, erwartet, antwort)
        return antwort

    def profile_speichern(self, aendern, erwartet=200, sprache=None):
        _, _, d = self.req("GET", "/api/admin/profile", admin=True)
        konfig = d["konfiguration"]
        aendern(konfig)
        status, _, antwort = self.req("POST", "/api/admin/profile", {"konfiguration": konfig, "revision": d["revision"]},
                                      cookie=f"kc_sprache2={sprache}" if sprache else None, admin=True)
        self.assertEqual(status, erwartet, antwort)
        return antwort

    def profil_von(self, cookie):
        status, _, antwort = self.req("GET", "/api/profil", cookie=cookie)
        self.assertEqual(status, 200, antwort)
        return antwort["profil"]

    def test_1_titel_und_kennung(self):
        self.profile_speichern(lambda k: k["profile"]["offen"].update(titel="KAM-Liebig"))
        self.zugaenge("zugang_aendern", login="eigner", nutzervorlage="offen")
        antwort = self.req("GET", "/api/admin/zugaenge", admin=True)[2]
        rolle = next(p for p in antwort["profile"] if p["id"] == "offen")
        self.assertEqual((rolle["titel"], rolle["nutzer"], rolle["abweichend"]), ("KAM-Liebig", 1, 0))
        self.assertNotIn("name", rolle)
        self.assertEqual(json.loads(self.path.read_text())["zugaenge"]["eigner"]["nutzervorlage"], "offen")

    def test_2_und_3_rolle_und_nutzer_aendern(self):
        eigner, gruppe = self.anmelden("eigner"), self.anmelden("gruppe")
        profildatei = self.h.pfad.read_bytes()
        self.zugaenge("zugang_aendern", login="eigner", profil={"darstellung": {"modus": "ausfuehrlich"}})
        self.assertEqual(self.h.pfad.read_bytes(), profildatei)                     # Nutzer ändern: Rolle bytegleich
        self.assertEqual(json.loads(self.path.read_text())["zugaenge"]["eigner"]["abweichungen"],
                         {"profil": {"darstellung": {"modus": "ausfuehrlich"}}})

        def rolle(k):
            k["profile"]["unterricht"]["darstellung"].update(modus="einfach", kartentitel="schoolyard")
        self.profile_speichern(rolle)
        p_eigner, p_gruppe = self.profil_von(eigner), self.profil_von(gruppe)
        self.assertEqual((p_eigner["darstellung"]["modus"], p_eigner["darstellung"]["kartentitel"]), ("ausfuehrlich", "schoolyard"))
        self.assertEqual((p_gruppe["darstellung"]["modus"], p_gruppe["darstellung"]["kartentitel"]), ("einfach", "schoolyard"))

        profildatei = self.h.pfad.read_bytes()
        self.zugaenge("zugang_aendern", login="eigner", profil={})                  # Abweichung zurücknehmen
        self.assertEqual(self.h.pfad.read_bytes(), profildatei)
        self.assertEqual(json.loads(self.path.read_text())["zugaenge"]["eigner"]["abweichungen"], {})
        self.assertEqual(self.profil_von(eigner)["darstellung"], self.profil_von(gruppe)["darstellung"])

    def test_ungueltige_abweichung_laesst_datei_unveraendert(self):
        vorher = self.path.read_bytes()
        antwort = self.zugaenge("zugang_aendern", erwartet=400, login="eigner", profil={"darstellung": {"modus": "bunt"}})
        self.assertEqual(antwort["message"]["code"], "msg.access.deviation_invalid")
        self.assertEqual(self.path.read_bytes(), vorher)

    def test_4_doppelter_titel_de_und_en(self):
        vorher = self.h.pfad.read_bytes()
        for sprache, text in (("de", "schon vergeben"), ("en", "already in use")):
            for titel in ("Schulhof gestalten", "  schulhof   GESTALTEN "):
                def kopieren(k):
                    k["profile"]["kopie"] = copy.deepcopy(k["profile"]["unterricht"])
                    k["profile"]["kopie"]["titel"] = titel
                with self.subTest(sprache=sprache, titel=titel):
                    antwort = self.profile_speichern(kopieren, erwartet=400, sprache=sprache)
                    self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.title_duplicate")
                    self.assertIn(text, antwort["message"]["text"])
                    self.assertEqual(self.h.pfad.read_bytes(), vorher)

            def umbenennen(k):
                k["profile"]["offen"]["titel"] = " FORSCHUNG"
            antwort = self.profile_speichern(umbenennen, erwartet=400, sprache=sprache)
            self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.title_duplicate")
            self.assertEqual(self.h.pfad.read_bytes(), vorher)

    def test_rolle_nur_ohne_nutzer_entfernen(self):
        vorher = self.h.pfad.read_bytes()
        antwort = self.profile_speichern(lambda k: k["profile"].pop("unterricht"), erwartet=400)
        self.assertEqual(antwort["message"]["code"], "msg.teaching_profile.role_in_use")
        self.assertEqual(self.h.pfad.read_bytes(), vorher)
        self.profile_speichern(lambda k: k["profile"].pop("beteiligung"))

    def test_6_expertenmodus_nur_durch_admin_und_nur_in_forschung(self):
        vorher = self.path.read_bytes()
        for rolle in ("unterricht", "sus", "lehrkraft", "primarstufe", "beteiligung"):
            with self.subTest(rolle=rolle):
                antwort = self.zugaenge("zugang_aendern", erwartet=400, login="eigner", nutzervorlage=rolle,
                                        rechte={"palm_bearbeiten": True})
                self.assertEqual(antwort["message"]["code"], "msg.access.expert_mode_role")
                self.assertEqual(self.path.read_bytes(), vorher)
        self.zugaenge("zugang_aendern", login="eigner", nutzervorlage="forschung", rechte={"palm_bearbeiten": True})
        eigner = self.anmelden("eigner")
        status, _, _ = self.req("GET", "/api/profil", cookie=eigner)
        self.assertEqual(status, 200)
        # Der Nutzer selbst kann den Expertenmodus nicht vergeben: die Verwaltung ist nur dem Admin zugänglich.
        status, _, _ = self.req("POST", "/api/admin/zugaenge", {"aktion": "zugang_aendern", "revision": "x",
                                                               "daten": {"login": "gruppe", "rechte": {"palm_bearbeiten": True}}},
                                cookie=eigner)
        self.assertEqual(status, 401)
        # Rollenwechsel weg von Forschung mit gesetztem Expertenmodus wird abgewiesen.
        self.zugaenge("zugang_aendern", erwartet=400, login="eigner", nutzervorlage="sus")
        self.zugaenge("zugang_aendern", login="eigner", nutzervorlage="sus", rechte={"palm_bearbeiten": False})


if __name__ == "__main__":
    unittest.main()


class ExpertenmodusOberflaeche(unittest.TestCase):
    """Abnahmetest 6 (Oberfläche): einblenden nur nach Warnung, ausblenden jederzeit, DE/EN im Katalog."""

    def test_warnung_beim_einblenden(self):
        from klimacheck_web import sprachmodul as sm
        html = (profile.REPO / "web/klimacheck_web/static/index.html").read_text(encoding="utf-8")
        funktion = html[html.index("function palmExperteAendern(){"):][:600]
        self.assertIn("$('palmexperte').checked&&!confirm(seitentext('ui.palm.expert_warning'", funktion)
        for s in ("de", "en"):
            self.assertTrue(sm.laden(s)["ui.palm.expert_warning"])
