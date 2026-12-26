"""Zugangsmodell 3: Projektleitung, Mitglieder, Teilen; Sichtbarkeit und Schreibrechte ohne Server (künstliche Daten)."""
import sys
import re
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import profile, zugaenge as za  # noqa: E402

NV = {"offen": __import__("json").loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["offen"]}


def projekt(leitung=None, mitglieder=(), geteilt=(), kopie_von=None, **weitere):
    p = za.projekt_neu("", leitung, kopie_von)
    p["mitglieder"] += [m for m in mitglieder if m not in p["mitglieder"]]
    p["geteilt_mit"] = geteilt if geteilt == "alle" else list(geteilt)
    return {**p, **weitere}


def bestand():
    d = za.leer()
    for login in ("schicke", "stonemill", "steinmuehle_gruppe", "kurs", "mitglied", "gast"):
        z = za.zugang_neu(login, "geheim123", "offen", gast=login == "gast")
        z["passwort"] = "x"                                     # Tests ohne scrypt-Kosten
        d["zugaenge"][login] = z
    i = {k: z["id"] for k, z in d["zugaenge"].items()}
    d["projekte"] = {
        "liebig": projekt(i["schicke"], [i["mitglied"], i["gast"]],
                          variantenauswahl={i["mitglied"]: {"sichtbar": ["ist", "a"], "bearbeitbar": ["a"]}}),
        "steinmuehle": projekt(i["stonemill"], geteilt=[i["steinmuehle_gruppe"]]),
        "opendata_steinmuehle": projekt(i["stonemill"], geteilt="alle"),
        "nelsonmandeladchule": projekt(),
        "kopie": projekt(i["kurs"], kopie_von="opendata_steinmuehle"),
        "legacy_hof": projekt(None, [i["gast"]], geteilt="alle", geteilte_laeufe=["legacy_hof_ist_les"],
                              variantenauswahl={i["gast"]: {"sichtbar": ["ist"], "bearbeitbar": []}}),
    }
    d["laufordnung"] = {"kc_liebig_a_1": {"ersteller_id": i["mitglied"]}}
    return za.pruefe(d)


ALLE = ["legacy_hof", "liebig", "steinmuehle", "opendata_steinmuehle", "nelsonmandeladchule", "kopie"]


class Sichtbarkeit(unittest.TestCase):
    def setUp(self):
        self.d = bestand()
        self.z = self.d["zugaenge"]

    def test_projekte_je_zugang(self):
        s = lambda login: za.sichtbare_projekte(self.d, self.z[login], ALLE)      # noqa: E731
        self.assertEqual(s("schicke"), ["liebig", "legacy_hof", "opendata_steinmuehle"])
        self.assertEqual(s("stonemill"), ["opendata_steinmuehle", "steinmuehle", "legacy_hof"])
        self.assertEqual(s("steinmuehle_gruppe"), ["legacy_hof", "opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s("kurs"), ["kopie", "legacy_hof", "opendata_steinmuehle"])
        self.assertEqual(s("gast"), ["legacy_hof", "liebig"])                      # „alle“ gilt nicht für Gäste
        self.assertNotIn("nelsonmandeladchule", s("schicke"))                      # ohne Leitung: nur Admin

    def test_rollen(self):
        r = lambda login, sid: za.rolle(self.d, self.z[login], sid)                 # noqa: E731
        self.assertEqual(r("stonemill", "steinmuehle"), "leitung")
        self.assertEqual(r("steinmuehle_gruppe", "steinmuehle"), "geteilt")
        self.assertIsNone(r("kurs", "steinmuehle"))
        self.assertEqual(r("mitglied", "liebig"), "mitglied")
        self.assertEqual(r("kurs", "legacy_hof"), "geteilt")

    def test_varianten(self):
        sz = lambda login, sid, name: za.szenario_sichtbar(self.d, self.z[login], sid, name)   # noqa: E731
        self.assertTrue(sz("schicke", "liebig", "b"))                              # Leitung sieht alles
        self.assertTrue(sz("mitglied", "liebig", "a"))
        self.assertFalse(sz("mitglied", "liebig", "b"))                            # Übergangsauswahl
        self.assertTrue(sz("steinmuehle_gruppe", "steinmuehle", "ist"))
        self.assertFalse(sz("steinmuehle_gruppe", "steinmuehle", "s1"))            # geteilt: nur Ist
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["mitglied"], "liebig", "a"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["mitglied"], "liebig", "ist"))
        self.assertTrue(za.szenario_anlegen_erlaubt(self.d, self.z["schicke"], "liebig"))
        self.assertTrue(za.szenario_anlegen_erlaubt(self.d, self.z["mitglied"], "liebig"))   # Schritt 4
        self.assertFalse(za.szenario_anlegen_erlaubt(self.d, self.z["kurs"], "legacy_hof"))
        # Schritt 4: ohne Auswahl Ist, eigene und freigegebene; fremde nur sehen, nie bearbeiten
        self.d["projekte"]["liebig"]["variantenauswahl"].clear()
        self.assertFalse(sz("mitglied", "liebig", "b"))
        self.assertTrue(sz("mitglied", "liebig", "ist"))
        eigentum = self.d.setdefault("szenarioeigentum", {})
        eigentum["liebig/b"] = {"ersteller_id": self.z["schicke"]["id"], "freigegeben": True}
        self.assertTrue(sz("mitglied", "liebig", "b"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["mitglied"], "liebig", "b"))
        eigentum["liebig/a"] = {"ersteller_id": self.z["mitglied"]["id"]}
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["mitglied"], "liebig", "a"))
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["schicke"], "liebig", "a"))    # Leitung ist Chef
        self.assertTrue(sz("schicke", "liebig", "a"))
        self.assertTrue(za.szenario_rechenbar(self.d, self.z["mitglied"], "liebig", "a", "einfach"))
        self.assertTrue(za.szenario_rechenbar(self.d, self.z["mitglied"], "liebig", "ist", "einfach"))   # auch in Einfach
        self.assertTrue(za.szenario_rechenbar(self.d, self.z["mitglied"], "liebig", "ist", "unterricht"))
        self.assertFalse(za.szenario_rechenbar(self.d, self.z["mitglied"], "liebig", "b", "forschung"))
        self.assertTrue(za.szenario_freigabe_aenderbar(self.d, self.z["mitglied"], "liebig", "a"))
        self.assertFalse(za.szenario_freigabe_aenderbar(self.d, self.z["mitglied"], "liebig", "b"))
        self.assertTrue(za.szenario_freigabe_aenderbar(self.d, self.z["schicke"], "liebig", "a"))
        self.assertFalse(za.szenario_freigabe_aenderbar(self.d, self.z["schicke"], "liebig", "ist"))

    def test_laeufe(self):
        l = lambda login, fall, sid, sz, fertig=True: za.lauf_sichtbar(self.d, self.z[login], fall, sid, sz, fertig)  # noqa: E731
        self.assertTrue(l("schicke", "legacy_hof_ist_les", "legacy_hof", "ist"))          # geteilte Läufe
        self.assertFalse(l("schicke", "kc_legacy_hof_ist_3", "legacy_hof", "ist"))        # nicht geteilt
        self.assertTrue(l("steinmuehle_gruppe", "kc_steinmuehle_ist_1", "steinmuehle", "ist"))
        self.assertFalse(l("steinmuehle_gruppe", "kc_steinmuehle_ist_9", "steinmuehle", "ist", False))
        self.assertFalse(l("steinmuehle_gruppe", "kc_steinmuehle_var_1", "steinmuehle", "variante"))
        self.assertTrue(l("stonemill", "kc_steinmuehle_var_1", "steinmuehle", "variante", False))   # Leitung: alle
        self.assertTrue(l("mitglied", "kc_liebig_a_2", "liebig", "a"))                   # fertig, sichtbare Variante
        self.assertFalse(l("mitglied", "kc_liebig_a_3", "liebig", "a", False))
        self.assertFalse(l("mitglied", "kc_liebig_b_1", "liebig", "b"))
        self.assertTrue(l("mitglied", "kc_liebig_a_1", "liebig", "a", False))            # eigener Lauf
        self.assertFalse(l("schicke", "kb_a_r180", None, None))

    def test_schreibrechte(self):
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["schicke"], "liebig", "variante"))
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["schicke"], "liebig", "ist"))      # nicht geteilt
        # Leitung ändert das Ist auch geteilt oder als Kopie (creu 26.12.2026); höchste Stufe Einfach nie
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["stonemill"], "steinmuehle", "ist"))
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["kurs"], "kopie", "ist"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["kurs"], "kopie", "ist", "einfach"))
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["kurs"], "kopie", "variante", "einfach"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["mitglied"], "liebig", "ist", "forschung"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["gast"], "liebig", "ist"))
        self.assertFalse(za.lauf_schreibbar(self.d, self.z["kurs"], "legacy_hof_ist_les", "legacy_hof"))
        self.assertTrue(za.lauf_schreibbar(self.d, self.z["mitglied"], "kc_liebig_a_1", "liebig"))      # eigener
        self.assertTrue(za.lauf_schreibbar(self.d, self.z["schicke"], "kc_liebig_a_1", "liebig"))       # Leitung
        self.assertFalse(za.lauf_schreibbar(self.d, self.z["mitglied"], "kc_liebig_ist_1", "liebig"))   # fremder
        self.assertTrue(za.lauf_schreibbar(self.d, self.z["schicke"], "kc_liebig_ist_1", "liebig"))     # Leitung: alle
        self.z["gast"]["laufordnung_test"] = True
        self.assertFalse(za.lauf_schreibbar(self.d, self.z["gast"], "kc_liebig_a_1", "liebig"))


class Verwaltung(unittest.TestCase):
    def test_passwort(self):
        h = za.passwort_hash("korrekt-pferd", n=2 ** 10)
        self.assertTrue(h.startswith("scrypt$"))
        self.assertTrue(za.passwort_pruefen("korrekt-pferd", h))
        self.assertFalse(za.passwort_pruefen("falsch-pferd", h))
        self.assertFalse(za.passwort_pruefen("x", "kaputt"))
        with self.assertRaises(ValueError):
            za.passwort_hash("kurz")

    def test_manuelles_passwort_zeichenregeln(self):
        for zeichen in '_-!"§$%&/()=?+#':
            passwort = "Abcdef7" + zeichen
            self.assertEqual(za.passwort_manuell_pruefen(passwort), passwort)
        for passwort in ("Abcde7!", "", None, "A1!" + "b" * 198):
            with self.subTest(passwort=passwort), self.assertRaises(ValueError) as fehler:
                za.passwort_manuell_pruefen(passwort)
            self.assertEqual(fehler.exception.code, "msg.access.password_length")
        for passwort in ("abcdef7!", "ABCDEF7!", "Abcdefg!", "Abcdefg7", "Abcde7!é", "Abcde7!:"):
            with self.subTest(passwort=passwort), self.assertRaises(ValueError) as fehler:
                za.passwort_manuell_pruefen(passwort)
            self.assertEqual(fehler.exception.code, "msg.access.password_characters")

    def test_pruefung(self):
        for aendern in (lambda d: d["projekte"]["liebig"].update(geteilt_mit="manchmal"),
                        lambda d: d["projekte"]["liebig"].update(projektleitung="unbekannt"),
                        lambda d: d["projekte"]["liebig"]["mitglieder"].clear(),
                        lambda d: d["projekte"]["steinmuehle"].update(geteilt_mit=[d["zugaenge"]["stonemill"]["id"]]),
                        lambda d: d["zugaenge"]["kurs"].update(beobachter=False),
                        lambda d: d.update(bereiche={}),
                        lambda d: d.update(version=2)):
            d = bestand()
            aendern(d)
            with self.assertRaises(ValueError):
                za.pruefe(d)

    def test_palm_freigabe_ist_bool_und_optional(self):
        d = bestand()
        za.pruefe(d)
        d["zugaenge"]["stonemill"]["abweichungen"] = {"rechte": {"palm_bearbeiten": "true"}}
        with self.assertRaises(ValueError) as fehler:
            za.pruefe(d)
        self.assertIn("true/false", str(fehler.exception.__cause__))



class EntfalleneFelder(unittest.TestCase):
    """Plan 3b: Bereiche, Freigabe, Szenariofreigaben, Beobachter, „nur zugewiesen“, Legacy-Stamm und Klonen liest
    der Server nirgends mehr; nur die Formatprüfung nennt sie, um sie abzuweisen. Das Umstellmodul
    ``mitgliedschaft.py`` liest Modell 2 absichtlich und bleibt außen vor."""

    MUSTER = re.compile(r"szenariofreigaben|nur_zugewiesen|legacy_setzen|stamm_laeufe|stamm_szenarien|eigentuemer"
                        r"|projekt_szenarien_setzen|bereich_setzen|bereich_entfernen|zugang_klonen|legacy_szenarien"
                        r"|legacy_laeufe|[\"'.]bereiche\b|[\"'.]beobachter\b|[\"'.]freigabe[\"']\s*[\]:]")

    def test_server_und_oberflaeche_lesen_die_entfallenen_felder_nicht(self):
        wurzel = Path(__file__).resolve().parents[1] / "klimacheck_web"
        dateien = [*wurzel.glob("*.py"), *(wurzel / "static").glob("*.js"), wurzel / "static/admin.html",
                   wurzel / "static/index.html"]
        funde = []
        for datei in dateien:
            if datei.name == "mitgliedschaft.py":
                continue
            for nr, zeile in enumerate(datei.read_text(encoding="utf-8").splitlines(), 1):
                if self.MUSTER.search(zeile) and not zeile.startswith(("ENTFALLEN_ZUGANG", '    if "bereiche" in d')):
                    funde.append(f"{datei.name}:{nr}: {zeile.strip()[:120]}")
        self.assertEqual(funde, [])
        self.assertEqual(set(za.AKTIONEN), {"zugang_anlegen", "zugang_aendern", "passwort_neu", "zugang_entfernen",
                                            "projekt_setzen", "mitglied_hinzufuegen", "mitglied_entfernen"})

    def test_formatpruefung_weist_die_entfallenen_felder_ab(self):
        for zusatz in ({"bereiche": {}}, {"legacy": {"stamm_szenarien": [], "stamm_laeufe": []}}):
            with self.assertRaises(ValueError):
                za._struktur({**za.leer(), **zusatz})
        d = za.leer()
        d["zugaenge"]["kk"] = za.zugang_neu("kk", "Abcdefg1!", "offen")
        for feld in za.ENTFALLEN_ZUGANG:
            kaputt = {**d, "zugaenge": {"kk": {**d["zugaenge"]["kk"], feld: False}}}
            with self.assertRaises(ValueError, msg=feld):
                za._struktur(kaputt)

if __name__ == "__main__":
    unittest.main()


class Sitzung(unittest.TestCase):
    def setUp(self):
        self.d = bestand()
        self.d["zugaenge"]["kurs"]["passwort"] = za.passwort_hash("kurspasswort")

    def test_anmelden_und_aufloesen(self):
        z, c = za.anmelden(self.d, "Kurs", "kurspasswort", "g", 1000)
        self.assertEqual(za.aufloesen(self.d, c, "g", 1001)["login"], "kurs")
        for falsch in (("kurs", "nein"), ("unbekannt", "kurspasswort")):
            with self.assertRaises(za.KeinZugang):
                za.anmelden(self.d, *falsch, "g", 1000)
        with self.assertRaises(za.KeinZugang):                         # anderes Geheimnis
            za.aufloesen(self.d, c, "h", 1001)
        with self.assertRaises(za.KeinZugang):                         # abgelaufen
            za.aufloesen(self.d, c, "g", 1000 + za.GUELTIG_S + 1)

    def test_passwortwechsel_und_sperre_beenden_sitzung(self):
        _, c = za.anmelden(self.d, "kurs", "kurspasswort", "g", 1000)
        aus = za.verwalten(self.d, "passwort_neu", {"login": "kurs", "passwort": "Neues§Passwort7"}, NV)
        self.assertNotIn("startpasswort", aus)
        d2 = aus["daten"]
        with self.assertRaises(za.KeinZugang):
            za.aufloesen(d2, c, "g", 1001)
        d3 = za.verwalten(self.d, "zugang_aendern", {"login": "kurs", "aktiv": False}, NV)["daten"]
        with self.assertRaises(za.KeinZugang):
            za.aufloesen(d3, c, "g", 1001)
        with self.assertRaises(za.KeinZugang):
            za.anmelden(d3, "kurs", "kurspasswort", "g", 1000)


class Zuordnung(unittest.TestCase):
    def setUp(self):
        self.d = bestand()
        self.sz = {"legacy_hof": ["ist", "fremd"], "liebig": ["ist", "a", "b"],
                   "steinmuehle": ["ist", "s1"], "opendata_steinmuehle": ["ist", "dc"],
                   "nelsonmandeladchule": ["ist"], "kopie": ["ist", "k"]}.get
        self.profil = {"unterricht": {"projekte": ["liebig"]}, "rechte": []}

    def sicht(self, login):
        return za.zuordnung(self.d, self.d["zugaenge"][login], self.profil, ALLE, self.sz)

    def test_geteilte_sieht_nur_das_ist(self):
        s = self.sicht("steinmuehle_gruppe")
        self.assertEqual(s["projekte"], ["legacy_hof", "opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s["szenarien"]["steinmuehle"], {"sichtbar": ["ist"], "bearbeitbar": []})
        self.assertEqual(s["referenzen"], s["projekte"])
        self.assertEqual(s["rollen"]["steinmuehle"], "geteilt")
        self.assertEqual(s["profil"]["unterricht"]["projekte"], s["projekte"])     # Profilliste ersetzt
        self.assertEqual(self.profil["unterricht"]["projekte"], ["liebig"])        # Original unverändert

    def test_leitung_und_mitglied(self):
        s = self.sicht("schicke")
        self.assertEqual(s["szenarien"]["liebig"], {"sichtbar": ["ist", "a", "b"], "bearbeitbar": ["ist", "a", "b"]})
        self.assertEqual(s["eigene_raeume"], ["liebig"])
        self.assertEqual(s["projekt"], "liebig")
        m = self.sicht("mitglied")
        self.assertEqual(m["szenarien"]["liebig"], {"sichtbar": ["ist", "a"], "bearbeitbar": ["a"]})
        self.assertEqual(m["rollen"]["liebig"], "mitglied")
        self.assertNotIn("beobachter", m)

    def test_startprojekt(self):
        self.d["zugaenge"]["kurs"]["startprojekt"] = "opendata_steinmuehle"
        self.assertEqual(self.sicht("kurs")["projekt"], "opendata_steinmuehle")
        self.d["zugaenge"]["kurs"]["startprojekt"] = "liebig"                     # nicht sichtbar: Rückfall
        self.assertEqual(self.sicht("kurs")["projekt"], "kopie")

    def test_palm_freigabe_gilt_nur_fuer_aktive_schreibende_zugaenge(self):
        z = self.d["zugaenge"]["kurs"]
        experte = lambda: "palm_bearbeiten" in self.sicht("kurs")["profil"]["rechte"]   # noqa: E731
        self.assertFalse(experte())
        z["abweichungen"] = {"rechte": {"palm_bearbeiten": True}}
        self.assertTrue(experte())
        for feld, wert in (("gast", True), ("aktiv", False)):
            with self.subTest(feld=feld):
                alt = z[feld]
                z[feld] = wert
                self.assertFalse(experte())
                z[feld] = alt

    def test_gast_liest_nur(self):
        self.profil["rechte"] = ["rechnen", "exportieren"]
        s = self.sicht("gast")
        self.assertEqual(s["projekte"], ["legacy_hof", "liebig"])
        self.assertEqual(s["szenarien"], {"legacy_hof": {"sichtbar": ["ist"], "bearbeitbar": []},
                                          "liebig": {"sichtbar": ["ist"], "bearbeitbar": []}})   # 4b-1b: keine privaten
        self.assertEqual(s["profil"]["rechte"], [])
        self.assertEqual(self.profil["rechte"], ["rechnen", "exportieren"])
        self.d["szenarioeigentum"] = {"liebig/b": {"ersteller_id": self.d["zugaenge"]["schicke"]["id"], "freigegeben": True}}
        self.assertEqual(self.sicht("gast")["szenarien"]["liebig"]["sichtbar"], ["ist", "b"])      # freigegebene ja
        z = self.d["zugaenge"]["gast"]
        self.assertTrue(za.lauf_sichtbar(self.d, z, "legacy_hof_ist_les", "legacy_hof", "ist", True))
        self.assertFalse(za.lauf_sichtbar(self.d, z, "kc_legacy_hof_ist_3", "legacy_hof", "ist", True))   # Mitglied, aber
        self.assertFalse(za.lauf_sichtbar(self.d, z, "legacy_hof_ist_les", "legacy_hof", "ist", False))  # nur geteilte, fertige
        self.assertFalse(za.projekt_anlegen_erlaubt(self.d, z, "legacy_hof"))

    def test_projekt_anlegen(self):
        z = self.d["zugaenge"]
        self.assertTrue(za.projekt_anlegen_erlaubt(self.d, z["steinmuehle_gruppe"], "steinmuehle"))
        self.assertFalse(za.projekt_anlegen_erlaubt(self.d, z["steinmuehle_gruppe"], "liebig"))
        self.assertFalse(za.projekt_anlegen_erlaubt(self.d, z["mitglied"], "liebig"))     # Mitglied: keine Kopie
        za.projekt_eintragen(self.d, z["steinmuehle_gruppe"], "gruppe1", "steinmuehle", "Gruppe 1")
        p = self.d["projekte"]["gruppe1"]
        self.assertEqual(za.rolle(self.d, z["steinmuehle_gruppe"], "gruppe1"), "leitung")
        self.assertEqual((p["mitglieder"], p["kopie_von"], p["titel"]), ([z["steinmuehle_gruppe"]["id"]], "steinmuehle", "Gruppe 1"))
        za.pruefe(self.d)


class Admin(unittest.TestCase):
    def test_aktionen(self):
        d = bestand()
        aus = za.verwalten(d, "zugang_anlegen", {"login": "rammonei", "nutzervorlage": "offen"}, NV)
        self.assertTrue(aus["startpasswort"]); d2 = aus["daten"]
        self.assertTrue(za.passwort_pruefen(aus["startpasswort"], d2["zugaenge"]["rammonei"]["passwort"]))
        self.assertNotIn("rammonei", d["zugaenge"])                               # Eingabe unverändert
        with self.assertRaises(ValueError):
            za.verwalten(d2, "zugang_anlegen", {"login": "x1", "nutzervorlage": "gibtsnicht"}, NV)
        with self.assertRaises(ValueError):                                       # leitet Projekte
            za.verwalten(d2, "zugang_entfernen", {"login": "schicke"}, NV)
        d3 = za.verwalten(d2, "projekt_setzen", {"projekt": "liebig", "projektleitung": "rammonei", "geteilt_mit": "alle",
                                                 "titel": "KAM Liebigstraße"}, NV)["daten"]
        p, r = d3["projekte"]["liebig"], d3["zugaenge"]["rammonei"]["id"]
        self.assertEqual((p["projektleitung"], p["geteilt_mit"], p["titel"]), (r, "alle", "KAM Liebigstraße"))
        self.assertIn(r, p["mitglieder"])                                         # Leitung ist Mitglied
        self.assertIn(d3["zugaenge"]["schicke"]["id"], p["mitglieder"])           # bisherige Leitung bleibt Mitglied
        with self.assertRaises(ValueError):                                       # Gast leitet nicht
            za.verwalten(d3, "projekt_setzen", {"projekt": "liebig", "projektleitung": "gast"}, NV)
        with self.assertRaises(ValueError):                                       # Leitung bleibt Mitglied
            za.verwalten(d3, "mitglied_entfernen", {"projekt": "liebig", "login": "rammonei"}, NV)
        d4 = za.verwalten(d3, "mitglied_entfernen", {"projekt": "liebig", "login": "schicke"}, NV)["daten"]
        d4 = za.verwalten(d4, "zugang_entfernen", {"login": "schicke"}, NV)["daten"]
        self.assertNotIn("schicke", d4["zugaenge"])
        # Mitglied hinzufügen: aus „geteilt“ wird „Mitglied“; Teilen mit einem Mitglied wird abgewiesen
        d5 = za.verwalten(d4, "mitglied_hinzufuegen", {"projekt": "steinmuehle", "login": "steinmuehle_gruppe"}, NV)["daten"]
        g = d5["zugaenge"]["steinmuehle_gruppe"]
        self.assertEqual(za.rolle(d5, g, "steinmuehle"), "mitglied")
        self.assertEqual(d5["projekte"]["steinmuehle"]["geteilt_mit"], [])
        with self.assertRaises(ValueError):
            za.verwalten(d5, "projekt_setzen", {"projekt": "steinmuehle", "geteilt_mit": ["steinmuehle_gruppe"]}, NV)
        with self.assertRaises(ValueError):
            za.verwalten(d5, "projekt_setzen", {"projekt": "steinmuehle", "geteilt_mit": "bereich"}, NV)
        # Startprojekt nur unter Mitglieds- und geteilten Projekten; Entfernen setzt es zurück
        d6 = za.verwalten(d5, "zugang_aendern", {"login": "steinmuehle_gruppe", "startprojekt": "steinmuehle"}, NV)["daten"]
        with self.assertRaises(ValueError):
            za.verwalten(d6, "zugang_aendern", {"login": "steinmuehle_gruppe", "startprojekt": "kopie"}, NV)
        d7 = za.verwalten(d6, "mitglied_entfernen", {"projekt": "steinmuehle", "login": "steinmuehle_gruppe"}, NV)["daten"]
        self.assertIsNone(d7["zugaenge"]["steinmuehle_gruppe"]["startprojekt"])
        for alt in ("projekt_szenarien_setzen", "bereich_setzen", "legacy_setzen", "zugang_klonen"):
            with self.subTest(aktion=alt), self.assertRaises(ValueError):
                za.verwalten(d7, alt, {}, NV)
        u = za.uebersicht(d7)
        self.assertTrue(all("passwort" not in z for z in u["zugaenge"]))
        self.assertEqual(u["projekte"]["liebig"]["projektleitung"], "rammonei")
        self.assertEqual(u["projekte"]["liebig"]["mitglieder"], ["mitglied", "gast", "rammonei"])
        self.assertNotIn("bereiche", u)
