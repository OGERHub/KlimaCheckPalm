"""Zugangsmodell 2: Sichtbarkeit und Schreibrechte ohne Server (künstliche Daten)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import profile, zugaenge as za  # noqa: E402

NV = {"offen": __import__("json").loads(profile.VORLAGE.read_text(encoding="utf-8"))["profile"]["offen"]}


def bestand():
    d = za.leer()
    d["bereiche"]["steinmuehle"] = {"name": "Steinmühle", "obergruppe": None}
    for login, bereich, beob in (("schicke", "haupt", False), ("stonemill", "steinmuehle", False),
                                 ("steinmuehle_gruppe", "steinmuehle", False), ("kurs", "haupt", False),
                                 ("beobachtung", "haupt", True)):
        z = za.zugang_neu(login, "geheim123", "offen", bereich=bereich, beobachter=beob)
        z["passwort"] = "x"                                     # Tests ohne scrypt-Kosten
        d["zugaenge"][login] = z
    i = {k: z["id"] for k, z in d["zugaenge"].items()}
    d["projekte"] = {
        "liebig": {"eigentuemer": i["schicke"], "bereich": "haupt", "freigabe": "keine"},
        "steinmuehle": {"eigentuemer": i["stonemill"], "bereich": "steinmuehle", "freigabe": "bereich"},
        "opendata_steinmuehle": {"eigentuemer": i["stonemill"], "bereich": "steinmuehle", "freigabe": "alle"},
        "nelsonmandeladchule": {"eigentuemer": None, "bereich": "haupt", "freigabe": "keine"},
        "kopie": {"eigentuemer": i["kurs"], "bereich": "haupt", "freigabe": "keine", "kopie_von": "opendata_steinmuehle"},
    }
    d["legacy"].update(stamm_szenarien=["ist"], stamm_laeufe=["legacy_hof_ist_les"])
    d["szenarioeigentum"] = {"legacy_hof/meine_idee": {"ersteller_id": i["kurs"]}}
    d["laufordnung"] = {"kc_legacy_hof_meine_idee_1": {"ersteller_id": i["kurs"]}}
    return za.pruefe(d)


ALLE = ["legacy_hof", "liebig", "steinmuehle", "opendata_steinmuehle", "nelsonmandeladchule", "kopie"]


class Sichtbarkeit(unittest.TestCase):
    def setUp(self):
        self.d = bestand()
        self.z = self.d["zugaenge"]

    def test_projekte_je_zugang(self):
        s = lambda login: za.sichtbare_projekte(self.d, self.z[login], ALLE)
        self.assertEqual(s("schicke"), ["legacy_hof", "liebig", "opendata_steinmuehle"])
        self.assertEqual(s("stonemill"), ["legacy_hof", "opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s("steinmuehle_gruppe"), ["legacy_hof", "opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s("kurs"), ["legacy_hof", "kopie", "opendata_steinmuehle"])
        self.assertEqual(set(s("beobachtung")), set(ALLE))
        self.assertNotIn("nelsonmandeladchule", s("schicke"))        # ohne Eigentümer: nur Admin

    def test_rollen(self):
        r = lambda login, sid: za.rolle(self.d, self.z[login], sid)
        self.assertEqual(r("stonemill", "steinmuehle"), "eigentum")
        self.assertEqual(r("steinmuehle_gruppe", "steinmuehle"), "vorlage")   # Bereichsfreigabe
        self.assertIsNone(r("kurs", "steinmuehle"))                          # anderer Bereich
        self.assertEqual(r("kurs", "legacy_hof"), "legacy")

    def test_legacy_privat(self):
        sz = lambda login, name: za.szenario_sichtbar(self.d, self.z[login], "legacy_hof", name)
        self.assertTrue(sz("schicke", "ist"))
        self.assertTrue(sz("kurs", "meine_idee"))
        self.assertFalse(sz("schicke", "meine_idee"))                         # Ableitung anderer
        self.assertFalse(sz("schicke", "baeume"))                             # unregistrierter Altbestand
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["kurs"], "legacy_hof", "meine_idee"))
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["kurs"], "legacy_hof", "ist"))
        self.assertTrue(za.szenario_anlegen_erlaubt(self.d, self.z["schicke"], "legacy_hof"))

    def test_laeufe(self):
        l = lambda login, fall, sid, sz, fertig=True: za.lauf_sichtbar(self.d, self.z[login], fall, sid, sz, fertig)
        self.assertTrue(l("schicke", "legacy_hof_ist_les", "legacy_hof", "ist"))
        self.assertFalse(l("schicke", "kc_legacy_hof_ist_3", "legacy_hof", "ist"))   # nicht im Stamm
        self.assertTrue(l("kurs", "kc_legacy_hof_meine_idee_1", "legacy_hof", "meine_idee"))
        self.assertFalse(l("schicke", "kc_legacy_hof_meine_idee_1", "legacy_hof", "meine_idee"))
        self.assertTrue(l("steinmuehle_gruppe", "kc_steinmuehle_ist_1", "steinmuehle", "ist"))
        self.assertFalse(l("steinmuehle_gruppe", "kc_steinmuehle_ist_9", "steinmuehle", "ist", False))
        self.assertFalse(l("steinmuehle_gruppe", "kc_steinmuehle_var_1", "steinmuehle", "variante"))
        self.assertTrue(l("stonemill", "kc_steinmuehle_var_1", "steinmuehle", "variante", False))
        self.assertTrue(l("beobachtung", "kb_a_r180", None, None))
        self.assertFalse(l("schicke", "kb_a_r180", None, None))

    def test_schreibrechte(self):
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["schicke"], "liebig", "variante"))
        self.assertTrue(za.szenario_bearbeitbar(self.d, self.z["schicke"], "liebig", "ist"))      # eigenes, nicht freigegeben
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["stonemill"], "steinmuehle", "ist"))  # freigegeben: stabil
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["kurs"], "kopie", "ist"))          # Kopie: Ist bleibt Vorlage
        self.assertFalse(za.szenario_bearbeitbar(self.d, self.z["beobachtung"], "liebig", "variante"))
        self.assertFalse(za.lauf_schreibbar(self.d, self.z["kurs"], "legacy_hof_ist_les", "legacy_hof"))
        self.assertTrue(za.lauf_schreibbar(self.d, self.z["kurs"], "kc_legacy_hof_meine_idee_1", "legacy_hof"))

    def test_fertige_laeufe_folgen_der_gezielten_szenariofreigabe(self):
        kurs = self.z["kurs"]
        self.d["projekte"]["liebig"]["szenariofreigaben"] = {
            kurs["id"]: {"sichtbar": ["x", "z"], "bearbeitbar": ["z"]},
        }
        self.assertTrue(za.lauf_sichtbar(self.d, kurs, "fertig", "liebig", "x", True))
        self.assertFalse(za.lauf_sichtbar(self.d, kurs, "vorbereitet", "liebig", "x", False))
        self.assertFalse(za.lauf_sichtbar(self.d, kurs, "anderes", "liebig", "y", True))
        self.assertFalse(za.lauf_schreibbar(self.d, kurs, "fertig", "liebig"))
        self.assertTrue(za.lauf_sichtbar(self.d, self.z["schicke"], "anderes", "liebig", "y", True))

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

    def test_klonen_ohne_eigentum(self):
        d = bestand()
        d["zugaenge"]["stonemill"]["abweichungen"] = {"rechte": {"palm_bearbeiten": True}}
        z, pw = za.klonen(d, "stonemill", "steinmuehle_gruppe2")
        self.assertEqual((z["nutzervorlage"], z["bereich"]), ("offen", "steinmuehle"))
        self.assertEqual(z["abweichungen"], {})                                 # Expertenmodus nicht mitgeklont
        self.assertTrue(za.passwort_pruefen(pw, z["passwort"]))
        self.assertEqual(za.rolle(d, z, "steinmuehle"), "vorlage")
        with self.assertRaises(ValueError):
            za.klonen(d, "stonemill", "schicke")

    def test_pruefung(self):
        d = bestand()
        d["projekte"]["liebig"]["freigabe"] = "manchmal"
        with self.assertRaises(ValueError):
            za.pruefe(d)
        d = bestand()
        d["projekte"]["liebig"]["eigentuemer"] = "unbekannt"
        with self.assertRaises(ValueError):
            za.pruefe(d)

    def test_palm_freigabe_ist_bool_und_optional(self):
        d = bestand()
        za.pruefe(d)
        d["zugaenge"]["stonemill"]["abweichungen"] = {"rechte": {"palm_bearbeiten": "true"}}
        with self.assertRaises(ValueError) as fehler:
            za.pruefe(d)
        self.assertIn("true/false", str(fehler.exception.__cause__))

    def test_migration_nach_plan(self):
        alt = {"benutzer": {
            "a@x": {"token": "tokentoken1", "profil": "offen", "projekte": ["liebig"], "zugangs_id": "aaa"},
            "gruppe": {"token": "tokentoken2", "profil": "offen_kopie", "projekte": ["steinmuehle"]},
            "alt": {"token": "tokentoken3", "profil": "offen", "projekte": []}},
            "szenarioeigentum": {"liebig/x": {"ersteller_id": "aaa"}}}
        plan = {"zugaenge": {"a@x": {"login": "schicke"}, "gruppe": {"login": "stonemill", "bereich": "steinmuehle"},
                             "alt": {"entfernen": True}},
                "neue_zugaenge": {"steinmuehle_gruppe": {"klon_von": "stonemill"}},
                "projekte": {"liebig": {"eigentuemer": "schicke"},
                             "steinmuehle": {"eigentuemer": "stonemill", "bereich": "steinmuehle", "freigabe": "bereich"}},
                "legacy": {"stamm_szenarien": ["ist"], "stamm_laeufe": ["legacy_hof_ist_les"]},
                "bereiche": {"steinmuehle": {"name": "Steinmühle", "obergruppe": None}}}
        neu, bericht = za.migrieren(alt, plan)
        self.assertEqual(set(neu["zugaenge"]), {"schicke", "stonemill", "steinmuehle_gruppe"})
        self.assertEqual(neu["zugaenge"]["schicke"]["id"], "aaa")              # Erstellerverweise bleiben
        self.assertTrue(za.passwort_pruefen("tokentoken1", neu["zugaenge"]["schicke"]["passwort"]))
        self.assertNotIn("tokentoken1", str(neu))                              # kein Klartext
        self.assertEqual(za.rolle(neu, neu["zugaenge"]["steinmuehle_gruppe"], "steinmuehle"), "vorlage")
        self.assertIn({"login": "?", "aktion": "entfernt"}, bericht["zugaenge"])
        with self.assertRaises(ValueError):
            za.migrieren(alt, {**plan, "zugaenge": {"a@x": {"login": "schicke"}}})   # Plan unvollständig
        plan2 = {**plan, "bereiche": {**plan["bereiche"], "lehre_uni": {"name": "Lehre Universität", "obergruppe": None}},
                 "projekte": {**plan["projekte"], "liebig_kurs": {"eigentuemer": "stonemill", "bereich": "lehre_uni",
                                                                  "kopie_von": "liebig"}},
                 "verschieben": [{"von": "liebig", "szenario": "x", "nach": "liebig_kurs"}],
                 "archivieren": ["kb_a_r180"]}
        neu, bericht = za.migrieren(alt, plan2)
        self.assertIn("liebig_kurs/x", neu["szenarioeigentum"]); self.assertNotIn("liebig/x", neu["szenarioeigentum"])
        self.assertTrue(neu["laufordnung"]["kb_a_r180"]["archiviert"])
        with self.assertRaises(ValueError):                                     # Bereich muss angelegt sein
            za.migrieren(alt, {**plan2, "bereiche": {}})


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
        self.sz = {"legacy_hof": ["ist", "meine_idee", "fremd"], "liebig": ["ist", "a"],
                   "steinmuehle": ["ist", "s1"], "opendata_steinmuehle": ["ist", "dc"],
                   "nelsonmandeladchule": ["ist"], "kopie": ["ist", "k"]}.get
        self.profil = {"unterricht": {"projekte": ["liebig"]}, "rechte": []}

    def sicht(self, login):
        return za.zuordnung(self.d, self.d["zugaenge"][login], self.profil, ALLE, self.sz)

    def test_gruppe_sieht_vorlagen_nur_lesend(self):
        s = self.sicht("steinmuehle_gruppe")
        self.assertEqual(s["projekte"], ["legacy_hof", "opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s["szenarien"]["steinmuehle"], {"sichtbar": ["ist"], "bearbeitbar": []})
        self.assertEqual(s["referenzen"], ["opendata_steinmuehle", "steinmuehle"])
        self.assertEqual(s["profil"]["unterricht"]["projekte"], s["projekte"])     # Profilliste ersetzt
        self.assertEqual(self.profil["unterricht"]["projekte"], ["liebig"])        # Original unverändert

    def test_legacy_ableitungen_privat(self):
        s = self.sicht("kurs")
        self.assertEqual(s["szenarien"]["legacy_hof"], {"sichtbar": ["ist", "meine_idee"], "bearbeitbar": ["meine_idee"]})
        self.assertEqual(self.sicht("schicke")["szenarien"]["legacy_hof"]["sichtbar"], ["ist"])
        self.assertIn("legacy_hof", s["eigene_raeume"])
        self.assertEqual(s["projekt"], "kopie")

    def test_beobachter_liest_alles(self):
        s = self.sicht("beobachtung")
        self.assertEqual(set(s["projekte"]), set(ALLE))
        self.assertTrue(all(not g["bearbeitbar"] for sid, g in s["szenarien"].items() if sid != "legacy_hof"))
        self.assertIn("nelsonmandeladchule", s["referenzen"])

    def test_palm_freigabe_gilt_nur_fuer_aktive_schreibende_zugaenge(self):
        z = self.d["zugaenge"]["kurs"]
        experte = lambda: "palm_bearbeiten" in self.sicht("kurs")["profil"]["rechte"]   # noqa: E731
        self.assertFalse(experte())
        z["abweichungen"] = {"rechte": {"palm_bearbeiten": True}}
        self.assertTrue(experte())
        for feld, wert in (("beobachter", True), ("gast", True), ("aktiv", False)):
            with self.subTest(feld=feld):
                alt = z[feld] if feld in z else False
                z[feld] = wert
                self.assertFalse(experte())
                z[feld] = alt

    def test_gast_beschraenkt_beobachter_und_eigentuemer(self):
        z = self.d["zugaenge"]["kurs"]
        z.update(gast=True, beobachter=True)
        self.d["projekte"]["liebig"]["szenariofreigaben"] = {
            z["id"]: {"sichtbar": ["a"], "bearbeitbar": ["a"]},
        }
        self.profil["rechte"] = ["rechnen", "exportieren"]
        s = self.sicht("kurs")
        self.assertEqual(s["projekte"], ["legacy_hof", "liebig"])
        self.assertEqual(s["szenarien"], {
            "legacy_hof": {"sichtbar": ["ist"], "bearbeitbar": []},
            "liebig": {"sichtbar": ["a"], "bearbeitbar": []},
        })
        self.assertEqual(s["profil"]["rechte"], [])
        self.assertEqual(self.profil["rechte"], ["rechnen", "exportieren"])
        self.assertTrue(za.lauf_sichtbar(self.d, z, "legacy_hof_ist_les", "legacy_hof", "ist", True))
        self.assertFalse(za.lauf_sichtbar(self.d, z, "legacy_hof_ist_les", "legacy_hof", "ist", False))
        self.assertFalse(za.lauf_sichtbar(self.d, z, "kc_legacy_hof_meine_idee_1", "legacy_hof", "meine_idee", True))
        klon, _ = za.klonen(self.d, "kurs", "gastklon")
        self.assertEqual(za.sichtbare_projekte(self.d, klon, ALLE), ["legacy_hof"])

    def test_projekt_anlegen(self):
        z = self.d["zugaenge"]
        self.assertTrue(za.projekt_anlegen_erlaubt(self.d, z["steinmuehle_gruppe"], "steinmuehle"))
        self.assertFalse(za.projekt_anlegen_erlaubt(self.d, z["steinmuehle_gruppe"], "liebig"))
        self.assertFalse(za.projekt_anlegen_erlaubt(self.d, z["beobachtung"], "liebig"))
        za.projekt_eintragen(self.d, z["steinmuehle_gruppe"], "gruppe1", "steinmuehle")
        self.assertEqual(za.rolle(self.d, z["steinmuehle_gruppe"], "gruppe1"), "eigentum")
        self.assertEqual(self.d["projekte"]["gruppe1"]["bereich"], "steinmuehle")


class Admin(unittest.TestCase):
    def test_aktionen(self):
        d = bestand()
        aus = za.verwalten(d, "zugang_anlegen", {"login": "rammonei", "nutzervorlage": "offen"}, NV)
        self.assertTrue(aus["startpasswort"]); d2 = aus["daten"]
        self.assertTrue(za.passwort_pruefen(aus["startpasswort"], d2["zugaenge"]["rammonei"]["passwort"]))
        self.assertNotIn("rammonei", d["zugaenge"])                               # Eingabe unverändert
        with self.assertRaises(ValueError):
            za.verwalten(d2, "zugang_anlegen", {"login": "x1", "nutzervorlage": "gibtsnicht"}, NV)
        with self.assertRaises(ValueError):                                       # besitzt Projekte
            za.verwalten(d2, "zugang_entfernen", {"login": "schicke"}, NV)
        d3 = za.verwalten(d2, "projekt_setzen", {"projekt": "liebig", "eigentuemer": "rammonei", "freigabe": "alle"},
                          NV)["daten"]
        self.assertEqual(d3["projekte"]["liebig"]["eigentuemer"], d3["zugaenge"]["rammonei"]["id"])
        d4 = za.verwalten(d3, "zugang_entfernen", {"login": "schicke"}, NV)["daten"]
        self.assertNotIn("schicke", d4["zugaenge"])
        d5 = za.verwalten(d4, "bereich_setzen", {"kennung": "lehre_schule", "name": "Lehre Schule"}, NV)["daten"]
        d5 = za.verwalten(d5, "bereich_setzen", {"kennung": "steinmuehle", "name": "Steinmühle",
                                                 "obergruppe": "lehre_schule"}, NV)["daten"]
        with self.assertRaises(ValueError):                                       # Kreis
            za.verwalten(d5, "bereich_setzen", {"kennung": "lehre_schule", "name": "L", "obergruppe": "steinmuehle"},
                         NV)
        with self.assertRaises(ValueError):                                       # noch zugeordnet
            za.verwalten(d5, "bereich_entfernen", {"kennung": "steinmuehle"}, NV)
        with self.assertRaises(ValueError):
            za.verwalten(d5, "legacy_setzen", {"stamm_szenarien": []}, NV)
        u = za.uebersicht(d5)
        self.assertTrue(all("passwort" not in z for z in u["zugaenge"]))
        self.assertEqual(u["projekte"]["liebig"]["eigentuemer"], "rammonei")
