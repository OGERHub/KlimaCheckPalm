"""Höchsthöhen für Bäume und Gebäude je Projekt (Korrektur B zu 4b-2, creu 26.12.2026).

Je Werkzeug knapp unter und über der Grenze, geänderter Projektwert, Projektleitung ohne Grenze, eigenes Projekt
eines Zugangs mit höchster Stufe Einfach, ein schon höheres Gebäude, Ist und Idee mit einem 30-m-Baum im selben
Gitter. Künstliche Zugänge und Testpaket ohne Höhenraster; kein PALM.
"""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from web.tests import test_zugaenge_web as zw
from klimacheck_core.domain import h_max
from klimacheck_core.meldungen import Meldung
from klimacheck_web import profile
from klimacheck_web import zugaenge as za

GRENZE = {"baum": 30.0, "gebaeude": 30.0}


def baum(h, r=2.0):
    return {"typ": "baum", "x": 1015.5, "y": 2012.5, "hoehe": h, "kronenansatz": 1.0, "kronenradius": r, "dichte": "mittel"}


def gebaeude(h):
    return {"typ": "gebaeude", "rechteck": [1002, 2002, 1006, 2006], "hoehe": h}


class Werkzeuge(unittest.TestCase):
    """speicher.hoehen_pruefen direkt: auch für Werkzeuge, die die Testrollen nicht freigeben."""
    setUpClass = zw.Zugangsmodell.setUpClass
    tearDownClass = zw.Zugangsmodell.tearDownClass

    def setUp(self):
        zw.Zugangsmodell.setUp(self)

    def pruefen(self, m, grenze=GRENZE, bisher=(), vorher=None):
        self.h.sp.hoehen_pruefen("fremd", list(bisher), m, grenze, vorher=vorher)

    def abgewiesen(self, m, code, max_m="30", **kw):
        with self.assertRaises(Meldung) as e:
            self.pruefen(m, **kw)
        self.assertEqual((e.exception.code, e.exception.params.get("max_m")), (code, max_m), m)

    def test_je_werkzeug_knapp_unter_und_ueber_der_grenze(self):
        tree, crown, building = ("msg.scenario.tree_height_limit", "msg.scenario.crown_width_limit",
                                 "msg.scenario.building_height_limit")
        for unter, ueber, code in (
                (baum(30.0), baum(30.5), tree),
                (baum(10.0, r=15.0), baum(10.0, r=15.25), crown),                 # Kronenbreite = 2 × Radius
                ({"typ": "palm_baum", "gattung": "Tilia", "x": 1005.5, "y": 2005.5, "hoehe": 30.0},
                 {"typ": "palm_baum", "gattung": "Tilia", "x": 1005.5, "y": 2005.5, "hoehe": 30.5}, tree),
                ({"typ": "palm_baum", "gattung": "Tilia", "x": 1005.5, "y": 2005.5, "kronendurchmesser": 30.0},
                 {"typ": "palm_baum", "gattung": "Tilia", "x": 1005.5, "y": 2005.5, "kronendurchmesser": 30.5}, crown),
                ({"typ": "vegetation_zellen", "rechteck": [1002, 2002, 1004, 2004], "art": "baum", "hoehe": 30.0},
                 {"typ": "vegetation_zellen", "rechteck": [1002, 2002, 1004, 2004], "art": "baum", "hoehe": 30.5}, tree),
                (gebaeude(30.0), gebaeude(30.5), building)):
            with self.subTest(werkzeug=unter["typ"], code=code):
                self.pruefen(unter)
                self.abgewiesen(ueber, code)
        # gebaeude_aendern auf einem 20-m-Gebäude der Variante
        bisher = [gebaeude(20.0)]
        self.pruefen({"typ": "gebaeude_aendern", "x": 1004.5, "y": 2004.5, "hoehe": 30.0}, bisher=bisher)
        self.abgewiesen({"typ": "gebaeude_aendern", "x": 1004.5, "y": 2004.5, "hoehe": 30.5}, building, bisher=bisher)
        # Hecke ohne Höhe und „keine“ Vegetation sind nicht betroffen
        self.pruefen({"typ": "vegetation_zellen", "rechteck": [1002, 2002, 1004, 2004], "art": "keine"})

    @patch("klimacheck_core.palm_baum.aufgeloest", side_effect=lambda p: ({
        "hoehe": 12.5, "kronendurchmesser": 7.0, **{k: p[k] for k in ("hoehe", "kronendurchmesser") if p.get(k) is not None}}, {}))
    def test_palm_baum_ohne_eigene_hoehe_mit_dem_gattungswert(self, _):
        # Tilia: Höhe 12,5 m, Krone 7 m (palm_csd tree_defaults; im Test ohne externen Katalog als Attrappe)
        tilia = {"typ": "palm_baum", "gattung": "Tilia", "x": 1005.5, "y": 2005.5}
        self.pruefen(tilia, grenze={"baum": 12.5, "gebaeude": 30.0})
        self.abgewiesen(tilia, "msg.scenario.tree_height_limit", "12", grenze={"baum": 12.0, "gebaeude": 30.0})
        self.pruefen({**tilia, "hoehe": 11.5}, grenze={"baum": 12.0, "gebaeude": 30.0})

    def test_vorhandener_hoeherer_baum_behaelt_seine_masse(self):
        alt = baum(35.0)
        self.pruefen(baum(35.0), vorher=alt)                    # geänderter Baum behält seine Höhe
        self.pruefen(baum(33.0), vorher=alt)
        self.abgewiesen(baum(35.5), "msg.scenario.tree_height_limit", vorher=alt)


class HoehenHTTP(unittest.TestCase):
    setUpClass = zw.Zugangsmodell.setUpClass
    tearDownClass = zw.Zugangsmodell.tearDownClass
    req = zw.Zugangsmodell.req
    anmelden = zw.Zugangsmodell.anmelden

    def setUp(self):
        zw.Zugangsmodell.setUp(self)
        konfig = json.loads(self.h.pfad.read_text())              # Bäume frei, ohne Baumvorlagen der Rolle
        konfig["profile"]["unterricht"]["unterricht"]["baumvorlagen"] = None
        profile.Profile(self.h.pfad).speichern(konfig)
        d = json.loads(self.path.read_text())
        d["projekte"]["fremd"]["mitglieder"].append(self.ids["gruppe"])
        self.path.write_text(json.dumps(za.pruefe(d)))
        self.eigner, self.gruppe = self.anmelden("eigner"), self.anmelden("gruppe")

    def variante(self, cookie, name, kopie_von="ist", admin=False):
        code, _, a = self.req("POST", "/api/szenario", {"standort": "fremd", "name": name, "kopie_von": kopie_von},
                              cookie=cookie, admin=admin)
        self.assertEqual(code, 200, a)
        return a

    def setzen(self, cookie, name, m, admin=False):
        return self.req("POST", "/api/massnahme", {"standort": "fremd", "szenario": name, "massnahme": m},
                        cookie=cookie, admin=admin)

    def abgewiesen(self, antwort, code, max_m):
        self.assertEqual((antwort[0], antwort[2]["message"]["code"]), (400, code), antwort[2])
        self.assertIn(max_m + " m", antwort[2]["message"]["text"])

    def test_mitglied_mit_grenze_leitung_und_admin_ohne(self):
        a = self.variante(self.gruppe, "idee")
        self.assertEqual(a["hoehen_max"], GRENZE)                        # max der Eingabefelder
        self.assertEqual(self.setzen(self.gruppe, "idee", baum(30.0))[0], 200)
        self.abgewiesen(self.setzen(self.gruppe, "idee", baum(30.5)), "msg.scenario.tree_height_limit", "30")
        self.abgewiesen(self.setzen(self.gruppe, "idee", gebaeude(30.5)), "msg.scenario.building_height_limit", "30")
        # Projektleitung (Lehrkraft) und Admin: keine Grenze
        b = self.variante(self.eigner, "leitung")
        self.assertIsNone(b["hoehen_max"])
        self.assertEqual(self.setzen(self.eigner, "leitung", baum(40.0))[0], 200)
        self.assertEqual(self.setzen(self.eigner, "leitung", gebaeude(45.0))[0], 200)
        self.variante(None, "admin_v", admin=True)
        self.assertEqual(self.setzen(None, "admin_v", baum(40.0), admin=True)[0], 200)

    def test_geaenderter_projektwert(self):
        self.variante(self.gruppe, "idee")
        code, _, a = self.req("POST", "/api/unterricht/hoehen", {"projekt": "fremd", "baum": 12, "gebaeude": 20},
                              cookie=self.eigner)
        self.assertEqual(code, 200, a)
        self.assertEqual(a["hoehen"], {"baum": 12.0, "gebaeude": 20.0})
        self.abgewiesen(self.setzen(self.gruppe, "idee", baum(12.5)), "msg.scenario.tree_height_limit", "12")
        self.abgewiesen(self.setzen(self.gruppe, "idee", baum(10.0, r=6.5)), "msg.scenario.crown_width_limit", "12")
        self.assertEqual(self.setzen(self.gruppe, "idee", gebaeude(20.0))[0], 200)
        self.abgewiesen(self.setzen(self.gruppe, "idee", gebaeude(20.5)), "msg.scenario.building_height_limit", "20")
        # nur Leitung und Admin; ungültige Werte abgewiesen
        code, _, a = self.req("POST", "/api/unterricht/hoehen", {"projekt": "fremd", "baum": 40, "gebaeude": 40},
                              cookie=self.gruppe)
        self.assertEqual((code, a["message"]["code"]), (403, "msg.access.project_lead_only"), a)
        code, _, a = self.req("POST", "/api/unterricht/hoehen", {"projekt": "fremd", "baum": 0.5, "gebaeude": 40},
                              cookie=self.eigner)
        self.assertEqual((code, a["message"]["code"]), (400, "msg.access.height_limit_invalid"), a)
        # Admin in der Projektverwaltung (projekt_setzen)
        rev = self.req("GET", "/api/admin/zugaenge", admin=True)[2]["revision"]
        code, _, a = self.req("POST", "/api/admin/zugaenge", {"aktion": "projekt_setzen", "revision": rev, "daten": {
            "projekt": "fremd", "hoehen_max": {"baum": 25, "gebaeude": 18}}}, admin=True)
        self.assertEqual(code, 200, (a.get("message"), a.get("detail")))
        self.assertEqual(a["projekte"]["fremd"]["hoehen_max"], {"baum": 25.0, "gebaeude": 18.0})
        self.assertEqual(self.setzen(self.gruppe, "idee", baum(25.0))[0], 200)
        self.abgewiesen(self.setzen(self.gruppe, "idee", gebaeude(18.5)), "msg.scenario.building_height_limit", "18")
        # die Kursseite nennt die Werte nur der Leitung
        konfig = json.loads(self.h.pfad.read_text())
        konfig.setdefault("kursleitungen", {})["unterricht"] = self.ids["eigner"]
        profile.Profile(self.h.pfad).speichern(konfig)
        code, _, u = self.req("GET", "/api/unterricht", cookie=self.eigner)
        self.assertEqual(code, 200, u)
        self.assertEqual(u["hoehen"].get("fremd"), {"baum": 25.0, "gebaeude": 18.0})

    def test_eigenes_projekt_eines_zugangs_mit_hoechster_stufe_einfach(self):
        # Rolle wie sus (höchste Stufe Einfach) mit dem Projekt; die Leitung ist hier selbst SuS-Zugang
        konfig = json.loads(self.h.pfad.read_text())
        p = deepcopy(konfig["profile"]["unterricht"])
        p["titel"] = "SuS eigen"
        p["darstellung"]["ablauf"] = "entdecken"
        konfig["profile"]["sus_eigen"] = p
        profile.Profile(self.h.pfad).speichern(konfig)
        d = json.loads(self.path.read_text())
        d["zugaenge"]["eigner"]["nutzervorlage"] = "sus_eigen"
        self.path.write_text(json.dumps(za.pruefe(d)))
        self.assertEqual(profile.stufe(p), "einfach")
        a = self.variante(self.eigner, "eigen")
        self.assertEqual(a["hoehen_max"], GRENZE)
        self.assertEqual(self.setzen(self.eigner, "eigen", baum(30.0))[0], 200)
        self.abgewiesen(self.setzen(self.eigner, "eigen", baum(30.5)), "msg.scenario.tree_height_limit", "30")
        # das Ist ändert ein Einfach-Zugang auch als Leitung nicht (zugaenge.szenario_bearbeitbar)
        d = json.loads(self.path.read_text())
        z = d["zugaenge"]["eigner"]
        self.assertFalse(za.szenario_bearbeitbar(d, z, "fremd", "ist", "einfach"))
        self.assertTrue(za.szenario_bearbeitbar(d, z, "fremd", "eigen", "einfach"))

    def test_vorhandenes_hoeheres_gebaeude_bleibt_kopierbar_und_rechenbar(self):
        self.variante(None, "hoch", admin=True)
        self.assertEqual(self.setzen(None, "hoch", gebaeude(40.0), admin=True)[0], 200)
        code, _, a = self.req("POST", "/api/szenario/freigabe", {"standort": "fremd", "szenario": "hoch",
                                                                 "freigegeben": True}, admin=True)
        self.assertEqual(code, 200, a)
        self.variante(self.gruppe, "meins", kopie_von="hoch")              # kopieren bleibt möglich
        aendern = {"typ": "gebaeude_aendern", "x": 1004.5, "y": 2004.5}
        self.assertEqual(self.setzen(self.gruppe, "meins", {**aendern, "hoehe": 40.0})[0], 200)   # behält die Höhe
        self.assertEqual(self.setzen(self.gruppe, "meins", {**aendern, "hoehe": 35.0})[0], 200)
        self.abgewiesen(self.setzen(self.gruppe, "meins", {**aendern, "hoehe": 40.5}),
                        "msg.scenario.building_height_limit", "30")
        meta = self.req("GET", "/api/fall/formular", cookie=self.gruppe)[2]
        q = {"standort": "fremd", "szenario": "meins", "antrieb": "heisser_tag", "ablauf": "unterricht",
             "rechnung": {**meta["vorgaben"], "modus": "oberflaeche"}}
        code, _, r = self.req("POST", "/api/fall/formular", q, cookie=self.gruppe)   # rechnen bleibt möglich
        self.assertEqual(code, 200, r)

    def test_ist_und_idee_mit_30_m_baum_im_selben_gitter(self):
        meta = self.req("GET", "/api/fall/formular", cookie=self.gruppe)[2]
        self.variante(self.gruppe, "idee")
        self.assertEqual(self.setzen(self.gruppe, "idee", baum(30.0))[0], 200)
        anker = {}
        for name in ("ist", "idee"):
            q = {"standort": "fremd", "szenario": name, "antrieb": "heisser_tag", "ablauf": "unterricht",
                 "rechnung": {**meta["vorgaben"], "modus": "oberflaeche"}}
            code, _, r = self.req("POST", "/api/fall/formular", q, cookie=self.gruppe)
            self.assertEqual(code, 200, r)
            anker[name] = self.h.sp.fall_rezept(r["fall"])["rezept"]["rechnung"]["hmax"]
        self.assertEqual(anker, {"ist": 30.0, "idee": 30.0})
        # beim Bau gilt max(Anker, Szene): beide Szenen bleiben unter 30 m, also dasselbe Gitter
        szene = {n: h_max([self.h.sp.angewendet("fremd", n)[0]]) for n in ("ist", "idee")}
        self.assertLessEqual(max(szene.values()), 30.0, szene)
        self.assertEqual(max(30.0, szene["ist"]), max(30.0, szene["idee"]))
        # Admin (Forschung) unverändert: Anker aus den Szenarien des Projekts
        meta_a = self.req("GET", "/api/fall/formular", admin=True)[2]
        code, _, r = self.req("POST", "/api/fall/formular", {
            "standort": "fremd", "szenario": "ist", "antrieb": "heisser_tag", "ablauf": "wissenschaft",
            "rechnung": {**meta_a["vorgaben"], "modus": "oberflaeche",
                         # sonst dieselben Parameter wie der Ist-Lauf der Gruppe: kein zweiter Lauf (Laufkennung, 29.12.2026)
                         "transpiration": not meta_a["vorgaben"]["transpiration"]}}, admin=True)
        self.assertEqual(code, 200, r)
        self.assertEqual(self.h.sp.fall_rezept(r["fall"])["rezept"]["rechnung"]["hmax"],
                         round(self.h.sp.hmax("fremd"), 2))


if __name__ == "__main__":
    unittest.main()
