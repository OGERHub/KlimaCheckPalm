"""Lernpfad „Schulhof planen“ (Teil 4b-2, creu 26.12.2026): Pfad vollständig in de und en, Rechenwerte immer vom
Basislauf des Kurses, ungeeignetes Paar und Lernzugänge ohne Mitgliedschaft nicht gespeichert, zu hohe Idee
abgewiesen, ohne Jobordner. Nur synthetische Bestände; Bau und Start sind nicht beteiligt.
"""
import json
import unittest
from copy import deepcopy
from unittest.mock import patch

from web.tests import test_zugaenge_web as zw
from klimacheck_web import lernpfade, profile
from klimacheck_web import zugaenge as za

PFAD = "schulhof_planen"
HINWEISE = {"ist_tag": ("60 °C", "UTCI"), "plan": ("Graue Flächen",), "vergleich": ("an einem Ort",),
            "antwort": ("Luft und Wind",)}


class Pfad(unittest.TestCase):
    def test_neun_schritte_in_de_und_en_pflichtteil_ohne_ausprobieren(self):
        pfad = lernpfade.vorlagen()[PFAD]
        lernpfade.pruefen({PFAD: pfad})
        ids = [s["id"] for s in pfad["schritte"]]
        self.assertEqual(ids, ["ort", "vermutung", "ist_tag", "plan", "vergleich", "antwort", "idee", "rechnen",
                               "vergleich_idee"])
        for teil in (pfad["titel"], pfad["einleitung"]):
            self.assertTrue(teil["de"].strip() and teil["en"].strip())
        for s in pfad["schritte"]:
            for feld in ("titel", "auftrag", "beleg"):
                for sprache in ("de", "en"):
                    with self.subTest(schritt=s["id"], feld=feld, sprache=sprache):
                        self.assertTrue(s[feld][sprache].strip())
        for sid, texte in HINWEISE.items():           # Hinweise beim passenden Schritt, höchstens zwei Sätze
            auftrag = next(s for s in pfad["schritte"] if s["id"] == sid)["auftrag"]["de"]
            for t in texte:
                self.assertIn(t, auftrag, sid)
        self.assertEqual(lernpfade.freiwillig(PFAD), ("idee", "rechnen", "vergleich_idee"))
        bindung = {"id": PFAD, "projekt": "fremd", "basis": "a", "massnahme": "b", "ausprobieren": False}
        self.assertEqual([s["id"] for s in lernpfade.wirksam(pfad, bindung)["schritte"]], ids[:6])

    def test_kurstexte_ruecksetzbar_fehlende_sprache_nimmt_das_original(self):
        pfad = lernpfade.vorlagen()[PFAD]
        bindung = {"id": PFAD, "projekt": "fremd", "basis": "a", "massnahme": "b",
                   "texte": {"ort": {"auftrag": {"de": "Geht zur Tischtennisplatte."}}}}
        lernpfade.zuordnung_pruefen(bindung, {PFAD: pfad})
        ort = lernpfade.wirksam(pfad, bindung)["schritte"][0]
        self.assertEqual(ort["auftrag"]["de"], "Geht zur Tischtennisplatte.")
        self.assertEqual(ort["auftrag"]["en"], pfad["schritte"][0]["auftrag"]["en"])
        self.assertEqual(ort["beleg"], pfad["schritte"][0]["beleg"])
        for falsch in ({"gibtsnicht": {"auftrag": {"de": "x"}}}, {"ort": {"titel": {"de": "x"}}},
                       {"ort": {"auftrag": {"fr": "x"}}}, {"ort": {"auftrag": {"de": "x" * 2001}}}):
            with self.subTest(texte=falsch), self.assertRaises(ValueError):
                lernpfade.zuordnung_pruefen({**bindung, "texte": falsch}, {PFAD: pfad})


class Kurs(unittest.TestCase):
    setUpClass = zw.Zugangsmodell.setUpClass
    tearDownClass = zw.Zugangsmodell.tearDownClass
    req = zw.Zugangsmodell.req
    anmelden = zw.Zugangsmodell.anmelden

    def setUp(self):
        zw.Zugangsmodell.setUp(self)
        # Testpaket ohne Höhenraster: Höhe der Szene mit der Idee fest (fft_vorschau.szene_hmax wie beim Bau)
        hoehe = patch("klimacheck_core.fft_vorschau.szene_hmax", side_effect=lambda *a, **kw: self.szene_m)
        hoehe.start()
        self.addCleanup(hoehe.stop)
        self.szene_m = 10.0
        d = json.loads(self.path.read_text())
        d["projekte"]["fremd"]["mitglieder"].append(self.ids["gruppe"])
        self.path.write_text(json.dumps(za.pruefe(d)))
        self.eigner, self.gruppe = self.anmelden("eigner"), self.anmelden("gruppe")

    def rezept(self, cookie, szenario="ist", admin=False, **rechnung):
        meta = self.req("GET", "/api/fall/formular", cookie=cookie, admin=admin)[2]
        q = {"standort": "fremd", "szenario": szenario, "antrieb": "heisser_tag",
             "ablauf": "wissenschaft" if admin else "unterricht",
             "rechnung": {**meta["vorgaben"], "modus": "oberflaeche", **rechnung}}
        return self.req("POST", "/api/fall/formular", q, cookie=cookie, admin=admin)

    def kurs(self, basis, massnahme="plan_lauf"):
        """Kursprofil mit Basislauf direkt in der Profildatei; gruppe ist Lernzugang."""
        konfig = json.loads(self.h.pfad.read_text())
        p = deepcopy(konfig["profile"]["unterricht"])
        p["titel"] = "Schulhof"
        p["darstellung"].update(ablauf="unterricht", lernpfad={"id": PFAD, "projekt": "fremd", "basis": basis,
                                                                "massnahme": massnahme})
        p["unterricht"]["projekte"] = ["fremd"]
        konfig["profile"]["kurs_schulhof"] = p
        profile.Profile(self.h.pfad).speichern(konfig)
        d = json.loads(self.path.read_text())
        d["zugaenge"]["gruppe"]["nutzervorlage"] = "kurs_schulhof"
        self.path.write_text(json.dumps(za.pruefe(d)))

    def gebaut(self, fall, h_max_m):
        job = self.h.sp.k.jobs / fall
        (job / f"{fall}_fall.json").write_text(json.dumps({"fall": fall, "standort_id": "fremd", "szenario_name": "ist",
                                                          "modus": "oberflaeche", "h_max_m": h_max_m}))

    def test_rechenwerte_immer_vom_basislauf(self):
        # Basislauf weicht von den Vorgaben ab (Korrektur C1): Tag und Zeitfenster
        code, _, basis = self.rezept(None, admin=True, tag="2026-06-15", von=10, bis=16)
        self.assertEqual(code, 200, basis)
        b = self.h.sp.fall_rezept(basis["fall"])["rezept"]
        self.gebaut(basis["fall"], b["rechnung"]["hmax"] or 10.0)
        self.kurs(basis["fall"])
        # das Formular des Mitglieds zeigt die Werte des Basislaufs (Korrektur C1), Leitung und Admin nicht
        meta = self.req("GET", "/api/fall/formular?standort=fremd", cookie=self.gruppe)[2]
        kb = meta["kursbasis"]
        self.assertEqual(kb["fall"], basis["fall"])
        for k, v in (("tag", "2026-06-15"), ("von", 10), ("bis", 16)):
            self.assertEqual(kb["rechnung"][k], v, k)
            self.assertNotEqual(meta["vorgaben"].get(k), v, k)
        self.assertEqual(kb["wetter_name"], b["notizen"].get("antrieb_name"))
        self.assertIsNone(self.req("GET", "/api/fall/formular?standort=fremd", cookie=self.eigner)[2]["kursbasis"])
        self.assertIsNone(self.req("GET", "/api/fall/formular", cookie=self.gruppe)[2]["kursbasis"])
        code, _, sz = self.req("POST", "/api/szenario", {"standort": "fremd", "name": "idee", "kopie_von": "ist"},
                               cookie=self.gruppe)
        self.assertEqual(code, 200, sz)
        jobs = {p.name for p in self.h.sp.k.jobs.iterdir()}
        # Werte der Anfrage zählen nicht: anderer Tag, Mindestwind, Streuung und Wetter
        code, _, neu = self.rezept(self.gruppe, "idee", tag="2026-05-01", wind_min=4.0, ensemble=7, von=10, bis=14)
        self.assertEqual(code, 200, neu)
        n = self.h.sp.fall_rezept(neu["fall"])["rezept"]
        gleich = {k: v for k, v in b["rechnung"].items() if k != "hmax"}
        self.assertEqual({k: n["rechnung"][k] for k in gleich}, gleich)
        self.assertEqual(n["rechnung"]["hmax"], b["rechnung"]["hmax"] if b["rechnung"]["hmax"] is not None else 10.0)
        self.assertEqual(n["rechnung"]["modus"], "oberflaeche")
        self.assertIsNone(n["rechnung"]["druckloeser"])          # Drucklöser nur bei LES (creu 28.12.2026)
        self.assertEqual(n["notizen"]["kursbasis"], basis["fall"])
        self.assertEqual(n["projekt"]["szenario"], "idee")
        # Laufname <projektkürzel>_<szenario>_<kennung> (DECISIONS 29.12.2026, ersetzt Wetter und Tag im Namen):
        # Kürzel wie beim Basislauf, eigenes Szenario, Kennung aus dem Rezept mit den Werten des Basislaufs
        from klimacheck_core import laufkennung
        kuerzel = basis["fall"].rsplit("_", 2)[0]
        self.assertEqual(neu["fall"], laufkennung.laufname(kuerzel, "idee", laufkennung.kennung(n)))
        from pathlib import Path
        for k in ("antrieb", "antrieb_reihe"):            # Wetter samt eingefrorener Reihe wie im Basislauf
            alt_k, neu_k = b["eingaben"].get(k), n["eingaben"].get(k)
            self.assertEqual(bool(alt_k), bool(neu_k), k)
            if alt_k:
                self.assertEqual(Path(neu_k).read_bytes(), Path(alt_k).read_bytes(), k)
        self.assertEqual(n["eingaben"]["paket"], b["eingaben"]["paket"])
        self.assertEqual(len({p.name for p in self.h.sp.k.jobs.iterdir()} - jobs), 1)
        # Leitung im Kursprojekt: keine Übernahme vom Basislauf, ihre Werte gelten
        code, _, frei = self.rezept(self.eigner)
        self.assertEqual(code, 200, frei)
        f = self.h.sp.fall_rezept(frei["fall"])["rezept"]
        self.assertNotEqual(f["rechnung"]["tag"], "2026-06-15")
        self.assertNotIn("kursbasis", f["notizen"])

    def test_zu_hohe_idee_abgewiesen_ohne_jobordner(self):
        # älterer Basislauf mit festem h_max 10 m (vor den Höchsthöhen); heute ankern Ist und Idee bei 30 m
        code, _, basis = self.rezept(None, admin=True, hmax=10.0)
        self.assertEqual(code, 200, basis)
        self.gebaut(basis["fall"], 10.0)
        self.szene_m = 12.5                               # Idee mit einem Baum höher als alles im Ist
        self.kurs(basis["fall"])
        self.req("POST", "/api/szenario", {"standort": "fremd", "name": "idee", "kopie_von": "ist"}, cookie=self.gruppe)
        jobs = sorted(p.name for p in self.h.sp.k.jobs.iterdir())
        for sprache, anfang in (("de", "Deine Idee ist höher als alles im Ist"), ("en", "Your idea is higher")):
            code, _, a = self.req("POST", "/api/fall/formular", {
                "standort": "fremd", "szenario": "idee", "antrieb": "heisser_tag", "ablauf": "unterricht",
                "rechnung": {"modus": "oberflaeche"}}, cookie=self.gruppe + f"; kc_sprache2={sprache}")
            self.assertEqual((code, a["message"]["code"]), (400, "msg.course.idea_changes_grid"), a)
            self.assertTrue(a["message"]["text"].startswith(anfang), a["message"]["text"])
        self.assertEqual(sorted(p.name for p in self.h.sp.k.jobs.iterdir()), jobs)

    def test_ungeeignetes_paar_und_lernzugang_ohne_mitgliedschaft_nicht_gespeichert(self):
        from klimacheck_web import server
        start = self.req("GET", "/api/unterricht", admin=True)[2]
        q = {"id": "", "titel": "Schulhof", "projekt": "fremd", "ablauf": "entdecken", "lernpfad": PFAD,
             "basis": "ist_lauf", "massnahme": "plan_lauf", "kartieren": True, "planen": True, "zugang": "gruppe",
             "leitung": "eigner", "revision": start["revision"]}
        laeufe = {"ist_lauf": "ist", "plan_lauf": "plan"}
        d = json.loads(self.path.read_text())
        d["zugaenge"]["leser"] = za.zugang_neu("leser", "leser_passwort", "unterricht")
        d["projekte"]["fremd"]["geteilt_mit"] = [d["zugaenge"]["leser"]["id"]]
        self.path.write_text(json.dumps(za.pruefe(d)))
        vorher = self.h.pfad.read_bytes()

        def senden(**aenderung):
            with patch.object(server, "_lernpaar_fehler", return_value=None), \
                    patch.object(server, "_lernfall", side_effect=lambda f, *a, **kw: f and {
                        "fall": f, "szenario_name": laeufe.get(f, f)}):
                return self.req("POST", "/api/unterricht", {**q, **aenderung}, admin=True)
        laeufe["ist_lauf"] = "plan"                        # Ist-Lauf aus einer Variante
        code, _, a = senden()
        self.assertEqual((code, a["gespeichert"], a["fehler"]), (200, False, "baseline_not_ist"), a)
        laeufe["ist_lauf"] = "ist"                          # Plan nicht freigegeben
        code, _, a = senden()
        self.assertEqual((code, a["gespeichert"], a["fehler"]), (200, False, "plan_not_shared"), a)
        code, _, a = senden(zugang="leser")                 # geteilt, nicht Mitglied
        self.assertEqual((code, a["message"]["code"]), (400, "msg.course.learner_not_member"), a)
        self.assertIn("leser", a["message"]["text"])
        self.assertEqual(self.h.pfad.read_bytes(), vorher)
        for pfad, daten in (("/api/szenario", {"standort": "fremd", "name": "plan", "kopie_von": "ist"}),
                            ("/api/szenario/freigabe", {"standort": "fremd", "szenario": "plan", "freigegeben": True})):
            code, _, a = self.req("POST", pfad, daten, cookie=self.eigner)
            self.assertEqual(code, 200, a)
        q["revision"] = self.req("GET", "/api/unterricht", admin=True)[2]["revision"]
        code, _, a = senden()
        self.assertEqual((code, a["fehler"]), (200, None), a)
        self.assertTrue(a["gespeichert"], a)


if __name__ == "__main__":
    unittest.main()
