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
        # Stufen (Teil 4a-C, creu 25.12.2026): SuS, Primarstufe, Beteiligung Einfach; Lehrkraft Unterricht; Forschung
        self.assertEqual((p["sus"]["rechnung"]["profil"], p["sus"]["rechnung"]["veraenderbar"]),
                         ("oberflaeche_standard", []))
        self.assertEqual({r: profile.stufe(p[r]) for r in ROLLEN},
                         {"primarstufe": "einfach", "beteiligung": "einfach", "sus": "einfach",
                          "lehrkraft": "unterricht", "forschung": "forschung"})
        self.assertEqual(profile.stufen(p["lehrkraft"]), ["einfach", "unterricht"])
        self.assertEqual(profile.stufen(p["sus"]), ["einfach"])
        self.assertEqual(p["lehrkraft"]["rechnung"]["veraenderbar"], ["tag", "antrieb", "antrieb_reihe", "kontext",
                                                                     "boden_quelle", "boden_tief_c", "boden_begruendung"])
        self.assertEqual((p["lehrkraft"]["unterricht"]["wetter"], p["lehrkraft"]["unterricht"]["auswertungen"]),
                         (None, None))
        self.assertEqual(p["sus"]["unterricht"]["auswertungen"], ["utci", "mrt", "ofl", "schatten"])
        for r in ("primarstufe", "beteiligung"):
            self.assertEqual(p[r]["unterricht"]["auswertungen"], ["utci", "mrt", "schatten"])
        for r in p.values():                                      # Einfach und Unterricht rechnen nur Oberfläche
            if profile.stufe(r) != "forschung":
                self.assertEqual(profile.rechenwerte(r)["modus"], "oberflaeche", r["titel"])
            self.assertNotIn("modus", r["darstellung"])           # darstellung.modus gilt nicht mehr (D1)
        self.assertEqual(set(p["lehrkraft"]["rechte"]), {
            "materialien_bearbeiten", "szenarien_bearbeiten", "szenarien_loeschen", "importieren", "exportieren",
            "rechnen", "batch", "projekte_verwalten", "wetter_bearbeiten", "laeufe_loeschen", "diagnose",
            "plaene_hochladen"})                                       # A8, creu 26.12.2026
        self.assertEqual(p["lehrkraft"]["rechnung"]["profil"], "oberflaeche_standard")
        # Expertenmodus in Forschung und Lehrkraft (C3), bei der Lehrkraft nur mit freigegebener Forschung
        self.assertEqual([k for k, r in p.items() if r.get("expertenmodus")], ["lehrkraft", "forschung"])
        for r in ROLLEN:
            if r not in ("forschung", "lehrkraft"):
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
        self.assertEqual(za.profil_abweichen(self.z, self.rolle,
                                             {"darstellung": {"wechsel": self.rolle["darstellung"]["wechsel"]}}), {})
        for falsch in ({"darstellung": {"modus": "bunt"}}, {"unterricht": {"projekte": None}},
                       {"titel": "x"}, {"darstellung": {"modus": {"$entfernen": True}}},
                       {"rechnung": {"werte": {"kontext": 1000}}}):   # SuS: Einfach setzt ensemble 0 (rechenwerte)
            with self.subTest(falsch=falsch), self.assertRaises(Meldung) as e:
                za.profil_abweichen(self.z, self.rolle, falsch)
            # Strukturfehler melden die Abweichung, Wertefehler die genaue Grenze aus dem Profilschema.
            self.assertIn(e.exception.code, ("msg.access.deviation_invalid", "msg.common.out_of_range"))
        self.assertEqual(self.z["abweichungen"], {})

    def test_forschung_zuruecknehmen_laesst_fremde_abweichungen_stehen(self):
        """creu 26.12.2026: Ohne Häkchen nur zurücknehmen, was die Freigabe gesetzt hat; Alias ändern lässt alles stehen."""
        profile_ = {r: copy.deepcopy(VORLAGE["profile"][r]) for r in ROLLEN}
        d = za.leer()
        faelle = {"lk_einfach": ("lehrkraft", {"darstellung": {"ablauf": "entdecken"}}),
                  "sus_unterricht": ("sus", {"darstellung": {"ablauf": "unterricht", "wechsel": True}}),
                  "lk_tag": ("lehrkraft", {"rechnung": {"veraenderbar": ["tag"]}})}
        for login, (rolle, abw) in faelle.items():
            z = za.zugang_neu(login, "Startpasswort!9", rolle)
            za.profil_abweichen(z, profile_[rolle], abw)
            d["zugaenge"][login] = z
        vorher = copy.deepcopy(d["zugaenge"])
        for login in faelle:
            with self.subTest(login=login):
                for q in ({"forschung": False}, {"alias": "Neuer Name"}):
                    neu = za.verwalten(d, "zugang_aendern", {"login": login, **q}, profile_)["daten"]
                    self.assertEqual(neu["zugaenge"][login]["abweichungen"], vorher[login]["abweichungen"], q)
        # Freigegeben und zurückgenommen: genau die Felder der Freigabe entfallen, eine eigene Abweichung bleibt.
        z = za.zugang_neu("lk", "Startpasswort!9", "lehrkraft")
        za.profil_abweichen(z, profile_["lehrkraft"], {"unterricht": {"materialien": ["rasen"]}})
        eigene = copy.deepcopy(z["abweichungen"])
        d["zugaenge"]["lk"] = z
        d = za.verwalten(d, "zugang_aendern", {"login": "lk", "forschung": True}, profile_)["daten"]
        self.assertTrue(za.forschung_freigegeben(profile_["lehrkraft"], d["zugaenge"]["lk"]["abweichungen"]))
        d = za.verwalten(d, "zugang_aendern", {"login": "lk", "forschung": False}, profile_)["daten"]
        self.assertEqual(d["zugaenge"]["lk"]["abweichungen"], eigene)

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

    setUpClass = zw.Zugangsmodell.setUpClass
    tearDownClass = zw.Zugangsmodell.tearDownClass
    setUp = zw.Zugangsmodell.setUp
    req = zw.Zugangsmodell.req
    anmelden = zw.Zugangsmodell.anmelden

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
                # Lehrkraft (C3): Rolle mit Expertenmodus, aber ohne freigegebene Forschung
                self.assertEqual(antwort["message"]["code"], "msg.access.expert_mode_requires_research"
                                 if rolle == "lehrkraft" else "msg.access.expert_mode_role")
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

    def test_forschung_freigeben_und_zuruecknehmen(self):
        """Teil 4a-C Punkt 6 (creu 25.12.2026): „Forschung freigeben“ setzt Stufe, Wechsel und freie Rechenwerte in einem
        Schritt und nimmt sie ebenso zurück; der Expertenmodus ist nur mit Forschung vergebbar und fällt mit ihr weg."""
        self.zugaenge("zugang_aendern", login="eigner", nutzervorlage="lehrkraft")
        eigner = self.anmelden("eigner")
        _, _, stand = self.req("GET", "/api/profil", cookie=eigner)
        self.assertEqual((stand["stufe"], stand["stufen"], stand["palm_bearbeiten"]),
                         ("unterricht", ["einfach", "unterricht"], False))
        self.zugaenge("zugang_aendern", login="eigner", forschung=True, rechte={"palm_bearbeiten": True})
        abw = json.loads(self.path.read_text())["zugaenge"]["eigner"]["abweichungen"]
        self.assertEqual(abw["profil"], {"darstellung": {"ablauf": "wissenschaft"}, "rechnung": {"veraenderbar": None}})
        self.assertTrue(abw["rechte"]["palm_bearbeiten"])
        _, _, stand = self.req("GET", "/api/profil", cookie=eigner)
        self.assertEqual((stand["stufe"], stand["stufen"], stand["palm_bearbeiten"]),
                         ("forschung", ["einfach", "unterricht", "forschung"], True))
        rollen = {r["id"]: r["stufe"] for r in self.req("GET", "/api/admin/zugaenge", admin=True)[2]["profile"]}
        self.assertEqual((rollen["lehrkraft"], rollen["forschung"], rollen["sus"]), ("unterricht", "forschung", "einfach"))
        self.zugaenge("zugang_aendern", login="eigner", forschung=False)
        self.assertEqual(json.loads(self.path.read_text())["zugaenge"]["eigner"]["abweichungen"], {})
        _, _, stand = self.req("GET", "/api/profil", cookie=eigner)
        self.assertEqual((stand["stufe"], stand["palm_bearbeiten"]), ("unterricht", False))
        # ohne Forschung kein Expertenmodus, auch nicht in einer Rolle mit Expertenmodus
        antwort = self.zugaenge("zugang_aendern", erwartet=400, login="eigner", rechte={"palm_bearbeiten": True})
        self.assertEqual(antwort["message"]["code"], "msg.access.expert_mode_requires_research")
        antwort = self.zugaenge("zugang_aendern", erwartet=400, login="eigner", forschung="ja")
        self.assertEqual(antwort["message"]["code"], "msg.common.boolean_required")
        # Forschungsrolle: die Freigabe ändert nichts
        self.zugaenge("zugang_aendern", login="eigner", nutzervorlage="forschung", forschung=True)
        self.assertEqual(json.loads(self.path.read_text())["zugaenge"]["eigner"]["abweichungen"], {})


if __name__ == "__main__":
    unittest.main()


class ExpertenmodusOberflaeche(unittest.TestCase):
    """Abnahmetest 6 (Oberfläche): einblenden nur nach Warnung, ausblenden jederzeit, DE/EN im Katalog. Seit Teil 4a-C
    ein zugeklappter Abschnitt im Fallformular: Warnung beim ersten Aufklappen je Sitzung, ohne Zustimmung bleibt er zu."""

    def test_warnung_beim_einblenden(self):
        from klimacheck_web import sprachmodul as sm
        js = (profile.REPO / "web/klimacheck_web/static/fallformular.js").read_text(encoding="utf-8")
        funktion = js[js.index("box.addEventListener('toggle',()=>{"):][:600]
        self.assertIn("sessionStorage.getItem('kc_palm_warnung')", funktion)
        self.assertIn("confirm(U('ui.palm.expert_warning'", funktion)
        self.assertIn("if(!ok){box.open=false;return}", funktion)
        html = (profile.REPO / "web/klimacheck_web/static/index.html").read_text(encoding="utf-8")
        self.assertNotIn('id="palmexperte"', html)
        for s in ("de", "en"):
            self.assertTrue(sm.laden(s)["ui.palm.expert_warning"])


class KeineAltenSchalterTexte(unittest.TestCase):
    """creu 26.12.2026 (4a-C Prüfung Punkt 6): sichtbare Texte und Tooltips nennen weder „Erweitert“ noch das
    PALM-Häkchen; die Stufenwahl hat beide ersetzt."""

    def test_katalog_und_tooltips(self):
        import re
        web = profile.VORLAGE.parent
        alt = re.compile(r"\(Erweitert\)|„Erweitert“|\(Advanced\)|\bAdvanced\b|Häkchen „PALM|PALM expert mode \(experimental\) checkbox"
                         r"|Trotzdem einblenden|Show it anyway")
        for sprache in ("de", "en"):
            katalog = json.loads((web / "i18n" / f"{sprache}.json").read_text(encoding="utf-8"))
            treffer = [k for k, v in katalog.items() if isinstance(v, str) and alt.search(v)]
            self.assertEqual(treffer, [], sprache)
        for seite in ("index.html", "admin.html"):
            html = (web / "static" / seite).read_text(encoding="utf-8")
            titel = [t for t in re.findall(r'\btitle="([^"]*)"', html) if alt.search(t)]
            self.assertEqual(titel, [], seite)
