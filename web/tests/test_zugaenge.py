"""Zugangsmodell 2: Sichtbarkeit und Schreibrechte ohne Server (künstliche Daten)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_web import zugaenge as za  # noqa: E402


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


class Verwaltung(unittest.TestCase):
    def test_passwort(self):
        h = za.passwort_hash("korrekt-pferd", n=2 ** 10)
        self.assertTrue(h.startswith("scrypt$"))
        self.assertTrue(za.passwort_pruefen("korrekt-pferd", h))
        self.assertFalse(za.passwort_pruefen("falsch-pferd", h))
        self.assertFalse(za.passwort_pruefen("x", "kaputt"))
        with self.assertRaises(ValueError):
            za.passwort_hash("kurz")

    def test_klonen_ohne_eigentum(self):
        d = bestand()
        z, pw = za.klonen(d, "stonemill", "steinmuehle_gruppe2")
        self.assertEqual((z["profil"], z["bereich"]), ("offen", "steinmuehle"))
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
