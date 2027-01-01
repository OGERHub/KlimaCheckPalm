"""Tests für Szenarioablage und Ergebnisausschnitt der Weboberfläche.

Speicher: nur numpy (Standort wird injiziert). Ergebnisse: braucht netCDF4, sonst übersprungen.
  python3 -m unittest discover web/tests
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

import numpy as np

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "core"))
from klimacheck_core.standort import Baum, Standort  # noqa: E402
from klimacheck_web.speicher import Konfig, Speicher  # noqa: E402

try:
    import netCDF4  # noqa: F401
    HAT_NC = True
except ImportError:
    HAT_NC = False

BAUM = {"typ": "baum", "x": 1012.0, "y": 2003.0, "hoehe": 15.0, "kronenansatz": 3.0,
        "kronenradius": 3.0, "dichte": "licht"}


# Stellen, an denen Tests auf dem Hof Bäume setzen; ihre Stammzellen sind offen (Erfassungsregel A3, creu 28.12.2026)
HOF_STAMMSTELLEN = [(1012.0, 2003.0), (1015.0, 2003.0), (1017.0, 2003.0), (1018.0, 2003.0), (1015.0, 2010.0),
                    (1012.5, 2003.5), (1015.5, 2012.5), (1002.5, 2002.5), (1003.5, 2002.5)]


def stammzellen_oeffnen(s, stellen=(), code=3):
    """Testdaten: Stammzellen der Bäume von s und der Stellen auf offenen Boden (Rasen) setzen, Zelle wie
    szenario._zelle (auch bei gedrehtem Gitter); Gebäudezellen bleiben."""
    from klimacheck_core.szenario import _zelle
    punkte = [(b.x, b.y) for b in s.baeume] + [(p["x"], p["y"]) for p in s.pflanzen] + list(stellen)
    for x, y in punkte:
        ze, sp = _zelle(s, x, y)
        if 0 <= ze < s.form[0] and 0 <= sp < s.form[1] and s.gebaeude_hoehe[ze, sp] <= 0:
            s.boden_code[ze, sp] = code
    return s


def hof(_ordner=None):
    ny, nx = 20, 30
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    s = Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her,
                 [Baum(1020.5, 2005.5, 10.0, 3.0, 2.5, "mittel", "ist")])
    return stammzellen_oeffnen(s, HOF_STAMMSTELLEN), {"name": "hof", "quellen": []}


class Ablage(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof", "spalten": 30, "zeilen": 20}))
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", daten=r), lader=hof)

    def tearDown(self):
        self.tmp.cleanup()

    def test_bodentyp_speichern_belagwechsel_und_vorgabe_nach_neuladen(self):
        """Gespeicherte Wahl wirkt im PALM-Feld; Rücksetzen stellt den Katalogboden wieder her."""
        from klimacheck_core.palm_treiber import pids_felder
        from klimacheck_core.standort import schreibe_paket

        basis, _ = hof()
        basis.materialien = {'boden': {'101': {
            'art': 'vegetation', 'vegetation_type': 1, 'soil_type': 4}}}
        basis.boden_profil_code = np.zeros(basis.form, dtype=np.int32)
        basis.boden_profil_code[-1, 4] = 101
        paket = self.sp.k.pakete / 'hof'
        schreibe_paket(basis, paket)
        original = {p.name: p.read_bytes() for p in paket.iterdir() if p.is_file()}
        konfig = replace(self.sp.k, protokoll=self.sp.k.daten / 'web.jsonl',
                         palm_arbeit=self.sp.k.daten / 'palm', batches=self.sp.k.daten / 'batches')
        sp = Speicher(konfig)
        sp.neues_szenario('hof', 'boden')
        flaeche = {'typ': 'belag', 'rechteck': [1004, 2000, 1005, 2001]}
        sp.massnahme('hof', 'boden', {**flaeche, 'boden_typ': 6})

        def erneut():
            neu = Speicher(sp.k)
            ort = neu.angewendet('hof', 'boden')[0]
            return neu, ort, pids_felder(ort, neu.katalog)['felder']

        sp, ort, felder = erneut()
        self.assertEqual((ort.boden_code[-1, 4], ort.boden_typ[-1, 4]), (4, 6))
        self.assertEqual(felder['soil_type'][0, 4], 6)
        self.assertEqual(ort.boden_profil_code[-1, 4], 0)
        self.assertEqual(sp.standort('hof')[0].boden_profil_code[-1, 4], 101)

        sp.massnahme('hof', 'boden', {**flaeche, 'material': 'kies'})
        sp, ort, felder = erneut()
        self.assertEqual((ort.boden_code[-1, 4], ort.boden_typ[-1, 4]), (8, 6))
        self.assertEqual(felder['soil_type'][0, 4], 6)

        sp.massnahme('hof', 'boden', {**flaeche, 'boden_typ': 0})
        sp, ort, felder = erneut()
        self.assertEqual((ort.boden_code[-1, 4], ort.boden_typ[-1, 4]), (8, 0))
        self.assertEqual(felder['soil_type'][0, 4], 2)
        self.assertEqual(len(sp.szenario('hof', 'boden')['massnahmen']), 3)
        self.assertEqual({p.name: p.read_bytes() for p in paket.iterdir() if p.is_file()}, original)

    def test_ablauf(self):
        self.assertEqual(self.sp.szenarien("hof"), ["ist"])
        self.sp.neues_szenario("hof", "plan_a")
        self.assertEqual(self.sp.szenarien("hof"), ["ist", "plan_a"])
        self.assertEqual(self.sp.hmax("hof"), 10.0)
        self.sp.massnahme("hof", "plan_a", BAUM)
        self.assertEqual(self.sp.hmax("hof"), 15.0)                       # über alle Szenarien
        z = self.sp.zustand("hof", "plan_a")
        self.assertEqual(len(z["baeume"]), 2)
        self.assertEqual(len(self.sp.zustand("hof", "ist")["baeume"]), 1)  # Ist unverändert
        self.sp.neues_szenario("hof", "plan_b", kopie_von="plan_a")
        self.assertEqual(len(self.sp.szenario("hof", "plan_b")["massnahmen"]), 1)
        self.sp.rueckgaengig("hof", "plan_a")
        self.assertEqual(self.sp.szenario("hof", "plan_a")["massnahmen"], [])
        self.sp.loesche_szenario("hof", "plan_b")
        self.assertEqual(self.sp.szenarien("hof"), ["ist", "plan_a"])

    def test_kopie_bleibt_nach_aenderung_der_vorlage_gespeichert_unabhaengig(self):
        """Eine Szenariokopie bindet die damaligen Maßnahmen, keine lebende Vorlagenverknüpfung."""
        self.sp.neues_szenario("hof", "vorlage")
        self.sp.massnahme("hof", "vorlage", BAUM)
        self.sp.neues_szenario("hof", "kopie", kopie_von="vorlage")
        datei = self.sp._sz_datei("hof", "kopie")
        vorher = datei.read_bytes()

        self.sp.rueckgaengig("hof", "vorlage")
        erneut = Speicher(self.sp.k, lader=hof)
        self.assertEqual(erneut.szenario("hof", "vorlage")["massnahmen"], [])
        self.assertEqual(erneut.szenario("hof", "kopie")["massnahmen"], [BAUM])
        self.assertEqual(datei.read_bytes(), vorher)
        self.assertEqual(len(erneut.angewendet("hof", "vorlage")[0].baeume), 1)
        self.assertEqual(len(erneut.angewendet("hof", "kopie")[0].baeume), 2)

    def test_ungueltiges_wird_nicht_gespeichert(self):
        self.sp.neues_szenario("hof", "plan")
        auf_gebaeude = dict(BAUM, x=1001.0, y=2019.0)
        with self.assertRaises(ValueError):
            self.sp.massnahme("hof", "plan", auf_gebaeude)
        self.assertEqual(self.sp.szenario("hof", "plan")["massnahmen"], [])
        with self.assertRaises(ValueError):
            self.sp.massnahme("hof", "ist", BAUM)
        with self.assertRaises(ValueError):
            self.sp.neues_szenario("hof", "Plan A")
        with self.assertRaises(ValueError):
            self.sp.neues_szenario("hof", "plan")                         # doppelt
        with self.assertRaises(ValueError):
            self.sp.szenarien("../pakete")

    def test_paket_austausch_am_selben_pfad_wird_neu_geladen(self):
        paket = self.sp.paket_ordner("hof")
        kopf = {"name": "hof", "spalten": 30, "zeilen": 20, "materialcode": 12, "zeitzone": "Europe/Berlin"}
        (paket / "paket.json").write_text(json.dumps(kopf))

        def lader(_ordner):
            s, _ = hof()
            code = json.loads((_ordner / "paket.json").read_text())["materialcode"]
            boden = np.full(s.boden_code.shape, code, dtype=int)
            boden[s.gebaeude_hoehe > 0] = 0
            return replace(s, boden_code=boden), {"name": "hof", "quellen": []}

        self.sp.lader = lader
        self.assertEqual(self.sp.zustand("hof", "ist")["boden_code"][10][10], 12)

        neu = dict(kopf, materialcode=3)
        ersatz = paket / "paket-neu.json"
        ersatz.write_text(json.dumps(neu))
        ersatz.replace(paket / "paket.json")

        self.assertEqual(self.sp.zustand("hof", "ist")["boden_code"][10][10], 3)

    def test_zustand_liefert_boden_und_vegetation_aus_einem_paketstand(self):
        def lader(_ordner):
            s, kopf = hof()
            boden = np.where(s.gebaeude_hoehe > 0, 0, 102)
            typ = np.where(boden == 102, 3, 0)
            lad = np.stack([np.where(boden == 102, 1.5, 0), np.where(boden == 102, 2.5, 0)])
            return replace(s, baeume=[], boden_code=boden, gelaende=np.full(s.form, 261.0),
                           veg_typ=typ, veg_hoehe=2 * typ, veg_lai=typ / 2,
                           kronen_lad=lad, kronen_dz_m=2.0, materialien={"boden": {"102": {
                               "name": "Laubstreu auf Lehm", "art": "vegetation",
                               "vegetation_type": 1, "soil_type": 2, "albedo": 0.08,
                           }}}), kopf

        self.sp.lader = lader
        with patch.object(self.sp, "standort", wraps=self.sp.standort) as standort:
            z = self.sp.zustand("hof", "ist")
        standort.assert_called_once_with("hof")
        self.assertEqual(z["epsg"], 25832)
        self.assertEqual(z["boden_code"][10][10], 102)
        self.assertEqual(z["paket_materialien"][102]["name"], "Laubstreu auf Lehm")
        # ohne Herkunft im Paket: „Quelle nicht angegeben“ (materialherkunft, creu 26.12.2026)
        self.assertEqual(z["bodenparameter"]["102"], {"vegetation_type": 1, "soil_type": 2, "albedo": 0.08,
                                                     "herkunft": "Quelle nicht angegeben"})
        self.assertEqual(z["gelaende"][10][10], 261.0)
        self.assertEqual(z["veg_lai"][10][10], 1.5)
        self.assertEqual(z["kronen_lai"][10][10], 8.0)

    def test_fallnamen_und_status(self):
        from klimacheck_web.version import VERSION, fallkennung
        v = fallkennung()                                                  # Versionskennung mit Unterversion
        self.assertEqual(v, "v0_3_0_rc")
        self.assertRegex(v, r"^[a-z0-9_]+$")
        self.assertEqual(fallkennung("0.3.0-rc"), "v0_3_0_rc")
        self.assertEqual(fallkennung("0.2.1"), "v0_2_1")
        # Laufname <kürzel>_<szenario>_<kennung> (creu 29.12.2026); Kürzel aus dem Titel vorgeschlagen
        from klimacheck_core import laufkennung as lk
        # Vorschlag <ersten 5 Buchstaben>_<n>, n ab 1 je Örtlichkeit; Versions- und Jahresangaben zählen nicht als Wort
        self.assertEqual(lk.kuerzel_vorschlag("Palm_Liebig v2"), "liebi_1")
        self.assertEqual(lk.kuerzel_vorschlag("Steinmühle Marburg 2026"), "stein_1")
        self.assertEqual(lk.kuerzel_vorschlag("Steinmühle Marburg", {"stein_1"}), "stein_2")
        self.assertEqual(lk.kuerzel_vorschlag("HumF"), "humf_1")
        self.assertEqual(lk.kuerzel_vorschlag("Liebig", {f"liebi_{n}" for n in range(1, 100)}), "lieb_100")
        self.assertEqual([k for k in ("lieb_d", "stein_od", "liebi_99", "a", "Gross", "x_", "_x", "1abc", "neunzeich")
                          if lk.KUERZEL.match(k)], ["lieb_d", "stein_od", "liebi_99", "a"])
        self.assertEqual(lk.laufname("liebi_1", "ist", "0123abcd"), "liebi_1_ist_0123abcd")
        self.assertEqual(lk.kennung_im_namen("liebi_1_ist_0123abcd"), "0123abcd")
        self.assertIsNone(lk.kennung_im_namen(f"kc_hof_ist_{v}_1"))
        # alter Name ohne Wetter und Tag bleibt lesbar
        (self.sp.k.jobs / f"kc_hof_ist_{v}_1").mkdir(parents=True)
        self.assertEqual(self.sp.lauf_status(f"kc_hof_ist_{v}_1")["zustand"], "unbekannt")
        (self.sp.k.jobs / f"kc_hof_ist_{v}_1" / "FERTIG").touch()
        self.assertEqual(self.sp.lauf_status(f"kc_hof_ist_{v}_1")["zustand"], "fertig")
        with self.assertRaises(ValueError):
            self.sp.lauf_status("../x")


class Wetterkurzform(unittest.TestCase):
    def test_kurzform(self):
        from klimacheck_web.speicher import wetter_kurzform as w
        for name, kurz in (("reihe_try2015_somm_508068087732", "try2015_sommer"),
                           ("reihe_try2045_somm_508068087732", "try2045_sommer"),
                           ("reihe_try2015_jahr_507694087595", "try2015_mittel"),
                           ("reihe_try2045_wint_507694087595", "try2045_winter"),
                           ("reihe_try2015_hitze_still", "try2015_hitze_still"),
                           ("reihe_steinmuehle_hitze_20260626-27", "steinmuehle_hitze"),
                           ("reihe_mofwiese_20180623", "mofwiese"),
                           ("heisser_tag", "heisser_tag"), ("fallwetter", "fallwetter"),
                           ("Reihe_Hof-Messung  2026_", "hof_messung_2026"),
                           ("reihe_20180623", "reihe_20180623")):        # bleibt nichts: bereinigter Originalname
            with self.subTest(name=name):
                self.assertEqual(w(name), kurz)


class Laufnamen(unittest.TestCase):
    """Laufname aus Projektkürzel, Szenario und Laufkennung (creu 29.12.2026) über fall_vorbereiten und rezept_kopieren."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof", "spalten": 30, "zeilen": 20}))
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r), lader=hof)
        import datetime as dt
        t0 = dt.datetime(2015, 7, 1, 1)
        st = [{"modellzeit": (t0 + dt.timedelta(hours=h)).isoformat(), "utc": (t0 + dt.timedelta(hours=h - 1)).isoformat(),
               "t_c": 20.0 + (h % 24) / 2, "rh": 60.0, "wind_gemessen": 0.5, "wind": 0.5, "richtung_gemessen": 90.0,
               "p_hpa": 1000.0} for h in range(10 * 24)]
        self.reihen = {}
        for jahr in ("2015", "2045"):
            name = f"try{jahr}_somm_508068087732"
            k = r / "gemeinsam" / "klima" / "try" / "508068087732" / "reihen" / name
            k.mkdir(parents=True)
            (k / f"{name}_protokoll.json").write_text(json.dumps({
                "quelle": {"art": "TRY"}, "station": "TRY x", "gesamt": True, "richtung": 180.0,
                "richtung_herkunft": "Vektormittel", "tage": [f"2015-07-{d:02d}" for d in range(3, 10)], "stunden": st}))
            self.reihen[jahr] = str(k / f"{name}_protokoll.json")

    def tearDown(self):
        self.tmp.cleanup()

    def test_try2015_und_try2045_verschieden_gleicher_lauf_nur_einmal(self):
        import re
        from klimacheck_core import fallrezept, laufkennung as lk
        from klimacheck_core.meldungen import Meldung
        from klimacheck_web.version import fallkennung
        v = fallkennung()
        k = self.sp.projekt_kuerzel("hof")
        a = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                     wind_min=0.0, boden_quelle="try")["fall"]
        b = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2045"],
                                     wind_min=0.0, boden_quelle="try")["fall"]
        for f in (a, b):
            self.assertRegex(f, rf"^{k}_ist_[0-9a-f]{{8}}$")
            rz = fallrezept.laden(self.sp.k.jobs / f / f"{f}_rezept.json")
            self.assertEqual(rz["fall"], f)
            self.assertEqual(lk.kennung(rz), lk.kennung_im_namen(f))               # Kennung aus den Parametern
            self.assertNotIn("neu_", (self.sp.k.jobs / f / f"{f}_rezept.json").read_text())
            self.assertTrue((self.sp.k.jobs / f / f"{f}_kennung.txt").is_file())
            self.assertEqual(lk.register_lesen(self.sp.daten, lk.kennung_im_namen(f))["fall"], f)
        self.assertNotEqual(a, b)
        # gleiche Parameter: kein zweiter Lauf, kein Ordner bleibt zurück
        vorher = sorted(p.name for p in self.sp.k.jobs.iterdir())
        with self.assertRaises(Meldung) as m:
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                     wind_min=0.0, boden_quelle="try")
        self.assertEqual((m.exception.code, m.exception.params), ("msg.run.same_run_exists", {"case_id": a}))
        self.assertEqual(sorted(p.name for p in self.sp.k.jobs.iterdir()), vorher)
        # ein anderes Ensemble-Mitglied ist ein anderer Lauf
        c = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                     wind_min=0.0, boden_quelle="try", ensemble=3)["fall"]
        self.assertNotIn(c, (a, b))
        self.assertEqual([(u["feld"], u["b"], u["a"]) for u in self.sp.lauf_kennung(c, a)["unterschiede"]],
                         [("rechnung.ensemble", "0", "3")])
        # gelöschter Laufordner mit abgelegten Ergebnissen gibt den Namen nicht frei
        (self.sp.daten / "ergebnisse" / a).mkdir(parents=True)
        (self.sp.k.jobs / a).rename(self.sp.k.jobs.parent / "weg")
        with self.assertRaises(Meldung) as m:
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                     wind_min=0.0, boden_quelle="try")
        self.assertEqual(m.exception.code, "msg.run.same_run_exists")
        # die Parameter bleiben ohne Laufordner abrufbar (Register)
        d = self.sp.lauf_kennung(a)
        self.assertEqual((d["kennung"], d["im_namen"]), (lk.kennung_im_namen(a), True))
        self.assertIn({"schluessel": "ensemble", "titel": "Ensemble", "wert": "0"}, d["zeilen"])
        (self.sp.k.jobs.parent / "weg").rename(self.sp.k.jobs / a)
        # neue und alte Namen nebeneinander in der Fallliste
        alt = self.sp.k.jobs / f"kc_hof_ist_{v}_1"
        alt.mkdir()
        (alt / f"{alt.name}_fall.json").write_text(json.dumps({"fall": alt.name, "standort_id": "hof", "szenario_name": "ist"}))
        self.assertIn(alt.name, [f["fall"] for f in self.sp.faelle("hof")])
        self.assertNotIn("lauftag", {f["fall"]: f for f in self.sp.faelle("hof")}[alt.name])   # nichts geraten
        (self.sp.k.jobs / a / f"{a}_fall.json").write_text(json.dumps({"fall": a, "standort_id": "hof", "szenario_name": "ist"}))
        self.assertEqual({f["fall"]: f for f in self.sp.faelle("hof")}[a]["lauftag"], "2015-07-05")   # aus dem Rezept
        self.assertTrue(lk.KUERZEL.match(k), k)

    def test_kennung_ohne_name_pfade_prozesse_und_druckloeser(self):
        import copy
        from klimacheck_core import fallrezept, laufkennung as lk
        f = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                     wind_min=0.0, boden_quelle="try")["fall"]
        pfad = self.sp.k.jobs / f / f"{f}_rezept.json"
        rz = fallrezept.laden(pfad)
        self.assertEqual(rz["notizen"]["code_stand"], lk.code_stand())             # Code-Stand in der Kennung
        anders = json.loads(pfad.read_text().replace(f, "ganz_anderer_name").replace(str(self.sp.k.jobs), "/woanders"))
        self.assertEqual(lk.kennung(anders), lk.kennung(rz))
        x = copy.deepcopy(rz)
        x["rechnung"]["druckloeser"] = "poisfft"
        x["ausfuehrung"] = {**(x["ausfuehrung"] or {}), "palmrun_optionen": "-X 32"}
        x["laufkennzeichnung"] = {**x["laufkennzeichnung"], "zweck": "anders"}
        self.assertEqual(lk.kennung(x), lk.kennung(rz))
        for feld, wert in (("tag", "2015-07-06"), ("ensemble", 1), ("puffer", 3.0)):
            y = copy.deepcopy(rz)
            y["rechnung"][feld] = wert
            self.assertNotEqual(lk.kennung(y), lk.kennung(rz), feld)
        y = copy.deepcopy(rz)
        y["notizen"]["code_stand"] = "anderer"
        self.assertNotEqual(lk.kennung(y), lk.kennung(rz))
        # Text der Datei: dieselben Zeilen wie der Knopf „Parameter“, Kopf mit Kennung und Name
        text = (self.sp.k.jobs / f / f"{f}_kennung.txt").read_text()
        self.assertTrue(text.startswith(f"Laufkennung {lk.kennung_im_namen(f)} · {f}\n"), text)
        self.assertIn("try2015_sommer (reihe_try2015_somm_508068087732)", text)
        self.assertEqual(lk.kopf(self.sp.k.jobs / f, f), text + "\n")
        self.assertEqual(lk.kopf(self.sp.k.jobs / f, "fehlt"), "")
        en = self.sp.lauf_kennung(f, sprache="en")["zeilen"]
        self.assertEqual(en[0]["titel"], "Project")

    def test_kopie_mit_anderem_tag_und_eigenem_wetter(self):
        ideal = self.sp.fall_vorbereiten("hof", "ist", tag="2026-07-20")
        rz = self.sp.fall_rezept(ideal["fall"])["rezept"]
        neu = self.sp.rezept_kopieren(ideal["fall"], ideal["fallrezept"]["sha256"], {**rz["rechnung"], "tag": "2026-08-03"})
        self.assertNotEqual(neu["fall"], ideal["fall"])
        self.assertEqual(neu["rezept"]["notizen"]["vorlage_fall"], ideal["fall"])
        felder = {u["feld"] for u in self.sp.lauf_kennung(neu["fall"], ideal["fall"])["unterschiede"]}
        self.assertIn("rechnung.tag", felder)
        werte = self.sp.antrieb("heisser_tag")["werte"]
        eigen = self.sp.rezept_kopieren(ideal["fall"], ideal["fallrezept"]["sha256"], dict(rz["rechnung"]),
                                        wetter_werte=dict(werte, t_max=werte["t_max"] + 1))
        self.assertNotIn(eigen["fall"], (ideal["fall"], neu["fall"]))
        self.assertEqual(eigen["rezept"]["notizen"]["antrieb_name"], "fallwetter")
        self.assertEqual({u["feld"] for u in self.sp.lauf_kennung(eigen["fall"], ideal["fall"])["unterschiede"]},
                         {"eingaben.antrieb"})

    def test_projektkuerzel(self):
        from klimacheck_core.meldungen import Meldung
        o = self.sp.projekt_anlegen("gruppe1", "hof", "Palm_Liebig v2")
        self.assertEqual(json.loads((o / "projekt.json").read_text())["kuerzel"], "liebi_1")
        o = self.sp.projekt_anlegen("gruppe2", "hof", "Palm_Liebig v2")
        self.assertEqual(json.loads((o / "projekt.json").read_text())["kuerzel"], "liebi_2")
        self.assertEqual(json.loads((self.sp.projekt_anlegen("gruppe3", "hof", "x", "eigen") / "projekt.json")
                                    .read_text())["kuerzel"], "eigen")
        for falsch, code in (("Gross", "msg.project.short_name_invalid"), ("neunzeich", "msg.project.short_name_invalid"),
                             ("eigen_", "msg.project.short_name_invalid"), ("eigen", "msg.project.short_name_taken")):
            with self.subTest(falsch=falsch), self.assertRaises(Meldung) as m:
                self.sp.projekt_anlegen("gruppe4", "hof", "x", falsch)
            self.assertEqual(m.exception.code, code)
        self.assertFalse((self.sp.daten / "projekte" / "gruppe4").exists())
        self.assertEqual({s["id"]: s["kuerzel"] for s in self.sp.standorte()}["gruppe1"], "liebi_1")
        # Projekt ohne Kürzel (vor dem 29.12.2026): Vorschlag beim ersten Lauf in projekt.json festgehalten
        pj = self.sp.daten / "projekte" / "gruppe3" / "projekt.json"
        d = json.loads(pj.read_text()); d.pop("kuerzel"); d["titel"] = "Hof der Gruppe 3"
        pj.write_text(json.dumps(d))
        self.assertEqual(self.sp.projekt_kuerzel("gruppe3", festhalten=False), "grupp_1")
        self.assertNotIn("kuerzel", json.loads(pj.read_text()))
        self.assertEqual(self.sp.projekt_kuerzel("gruppe3"), "grupp_1")
        self.assertEqual(json.loads(pj.read_text())["kuerzel"], "grupp_1")
        # Umstellskript: --setzen vor vorhandenem Kürzel und Vorschlag; doppelte und ungültige Kürzel brechen ab
        import importlib.util
        spec = importlib.util.spec_from_file_location("projektkuerzel_vergeben", Path(__file__).resolve().parents[2] / "scripts" / "projektkuerzel_vergeben.py")
        pv = importlib.util.module_from_spec(spec); spec.loader.exec_module(pv)
        self.assertEqual({sid: (k, h) for sid, k, h in pv.planen(self.sp, {"gruppe1": "lieb_d"})},
                         {"gruppe1": ("lieb_d", "gesetzt"), "gruppe2": ("liebi_2", "vorhanden"),
                          "gruppe3": ("grupp_1", "vorhanden"), "hof": ("hof_1", "Vorschlag")})
        for falsch in ({"gruppe1": "liebi_2"}, {"gruppe1": "Lieb"}, {"fehlt": "x"}):
            with self.subTest(falsch=falsch), self.assertRaises(SystemExit):
                pv.planen(self.sp, falsch)
        # Projekt der Altablage (hof, ohne projekte/hof/): Titel und Kürzel neben paket.json, nicht im Paketbestand
        self.assertEqual({sid: h for sid, _, h in pv.planen(self.sp)}["hof"], "Vorschlag")
        (self.sp.k.pakete / "hof" / "projekt.json").write_text(json.dumps({"titel": "KlimaCheck-Hof", "kuerzel": "kcschule"}))
        self.assertEqual(self.sp.projekt_kuerzel("hof"), "kcschule")
        self.assertEqual({s["id"]: (s["name"], s["kuerzel"]) for s in self.sp.standorte()}["hof"], ("KlimaCheck-Hof", "kcschule"))
        self.assertIn("kcschule", self.sp._kuerzel_belegt())
        self.assertFalse((self.sp.daten / "projekte" / "hof").exists())
        fall = self.sp.fall_vorbereiten("hof", "ist", tag="2026-07-20")["fall"]
        self.assertTrue(fall.startswith("kcschule_ist_"), fall)


class Druckloeser(unittest.TestCase):
    """Drucklöser (creu 28.12.2026): neue LES-Rezepte „nach_prozessen“, Oberfläche ohne Angabe; Kopien übernehmen den
    Löser der Vorlage, die Kopie eines alten LES-Rezepts ohne Angabe erhält ausdrücklich poisfft."""
    setUp, tearDown = Laufnamen.setUp, Laufnamen.tearDown

    def les(self):
        return self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=self.reihen["2015"],
                                        wind_min=0.0, boden_quelle="try", modus="les")

    def test_neu_kopie_neu_kopie_alt_und_andere_rechenart(self):
        import hashlib
        from klimacheck_core import fallrezept
        v = self.les()
        rz = self.sp.fall_rezept(v["fall"])["rezept"]
        self.assertEqual(rz["rechnung"]["druckloeser"], "nach_prozessen")
        ofl = self.sp.fall_vorbereiten("hof", "ist", tag="2026-07-20", modus="oberflaeche")
        self.assertIsNone(self.sp.fall_rezept(ofl["fall"])["rezept"]["rechnung"]["druckloeser"])
        ohne = {k: w for k, w in rz["rechnung"].items() if k != "druckloeser"}   # das Formular sendet ihn nicht
        # Kopien mit eigenem Ensemble-Mitglied: gleiche Parameter ergäben denselben Lauf (Laufkennung, creu 29.12.2026)
        neu = self.sp.rezept_kopieren(v["fall"], v["fallrezept"]["sha256"], dict(ohne, ensemble=1))
        self.assertEqual(neu["rezept"]["rechnung"]["druckloeser"], "nach_prozessen")
        mit = self.sp.rezept_kopieren(v["fall"], v["fallrezept"]["sha256"], dict(rz["rechnung"], ensemble=2))
        self.assertEqual(mit["rezept"]["rechnung"]["druckloeser"], "nach_prozessen")
        # altes LES-Rezept (vor dem 28.12.2026): Feld fehlt in der Datei, Prüfsumme bleibt beim Lesen gleich
        pfad = self.sp.k.jobs / v["fall"] / f'{v["fall"]}_rezept.json'
        d = json.loads(pfad.read_text())
        d["rechnung"].pop("druckloeser")
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
        self.assertIsNone(fallrezept.laden(pfad, erwartet=sha)["rechnung"]["druckloeser"])
        self.assertEqual(hashlib.sha256(pfad.read_bytes()).hexdigest(), sha)
        alt = self.sp.rezept_kopieren(v["fall"], sha, dict(ohne, ensemble=3))
        self.assertEqual(alt["rezept"]["rechnung"]["druckloeser"], "poisfft")
        self.assertEqual(hashlib.sha256(pfad.read_bytes()).hexdigest(), sha)
        # Kopie als Oberfläche: keine Angabe, auch nicht die geerbte
        o = self.sp.rezept_kopieren(v["fall"], sha,
                                    {**ohne, "modus": "oberflaeche"})
        self.assertIsNone(o["rezept"]["rechnung"]["druckloeser"])

    def test_pruefung_nur_les_und_bekannte_werte(self):
        from klimacheck_core import fallrezept
        from klimacheck_core.meldungen import Meldung
        for werte in ({"modus": "oberflaeche", "druckloeser": "poisfft"}, {"modus": "rans", "druckloeser": "nach_prozessen"},
                      {"modus": "oberflaeche", "druckloeser": "poisfft_sm"}, {"modus": "les", "druckloeser": "multigrid"}):
            with self.subTest(werte=werte), self.assertRaises(Meldung) as m:
                fallrezept.rechnung(werte)
            self.assertEqual(m.exception.code, "msg.common.value_not_allowed")
        self.assertEqual([fallrezept.druckloeser_waehlen(r, n) for r, n in
                          ((None, 32), ("poisfft", 32), ("nach_prozessen", 8), ("nach_prozessen", 7),
                           ("nach_prozessen", None), ("nach_prozessen", 32))],
                         [None, "poisfft", "poisfft_sm", "poisfft", "poisfft", "poisfft_sm"])
        # Expertenmodus (creu 29.12.2026): poisfft_sm ausdrücklich wählbar, ab 4 Prozessen, sonst Meldung
        self.assertEqual(fallrezept.rechnung({"modus": "les", "druckloeser": "poisfft_sm"})["druckloeser"], "poisfft_sm")
        self.assertEqual([fallrezept.druckloeser_waehlen("poisfft_sm", n) for n in (4, 7, 32)], ["poisfft_sm"] * 3)
        for regel, n in (("poisfft_sm", 4), ("poisfft_sm", 16), ("nach_prozessen", 2), ("poisfft", None), (None, None)):
            fallrezept.druckloeser_prozesse_pruefen(regel, n)
        for n in (1, 2, 3, None):
            with self.subTest(prozesse=n), self.assertRaises(Meldung) as m:
                fallrezept.druckloeser_prozesse_pruefen("poisfft_sm", n)
            self.assertEqual(m.exception.code, "msg.case_recipe.pressure_solver_too_few_processes")
        # nur der PALM-Expertenmodus wählt einen anderen Löser als die Vorgabe oder den der Vorlage
        from klimacheck_web import profile
        for wert, vorgabe in ((None, "nach_prozessen"), ("nach_prozessen", "nach_prozessen"), ("poisfft", "poisfft")):
            profile.druckloeser_recht(wert, vorgabe, False)
        profile.druckloeser_recht("poisfft_sm", "nach_prozessen", True)
        with self.assertRaises(Meldung) as m:
            profile.druckloeser_recht("poisfft_sm", "nach_prozessen", False)
        self.assertEqual((m.exception.code, m.exception.params["permission"]), ("msg.access.permission_denied",
                                                                                 "palm_edit"))


class Befehle(unittest.TestCase):
    """Jede Aktion mit Kommandozeile steht mit kopierbarer Zeile im Protokoll (Feld befehle)."""
    def test_befehle_lesen_und_lauf_befehle(self):
        from klimacheck_web.batch import lauf_befehle
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", daten=r,
                                 protokoll=r / "web.jsonl"), lader=hof)
            sp.protokolliere("a", befehle=["eins"])
            sp.protokolliere("ohne")
            sp.protokolliere("b", befehle=[sp.befehl_text(["python", "x y.py", "--fall", "f"])])
            b = sp.befehle_lesen()
            self.assertEqual([z["aktion"] for z in b], ["a", "b"])                   # neueste zuletzt
            self.assertEqual(b[-1]["befehle"], ["python 'x y.py' --fall f"])
            self.assertEqual([z["aktion"] for z in sp.befehle_lesen(1)], ["b"])
            job = r / "jobs" / "f"; job.mkdir(parents=True)
            l = lauf_befehle("f", job, r, "-X 8", r / "venv", True, palmrun="/p/palmrun")
            self.assertTrue(l[0].endswith(f"pmeteo -c {job}/f.yaml"))
            from klimacheck_web.batch import startordner_cd                  # eigener Startordner (28.12.2026)
            self.assertEqual(l[-1], f"{startordner_cd('f', r, '-X 8')} && /p/palmrun -r f -X 8")
            self.assertEqual(len(l), 2)                                          # ohne Strahlungsdatei
            (job / "f_strahlung.json").write_text("{}")
            self.assertIn("strahlung_einfuegen.py", lauf_befehle("f", job, r, "-X 8", r / "venv", True)[1])
            self.assertEqual(len(lauf_befehle("f", job, r, "-X 8", r / "venv", False)), 1)   # Oberfläche


class Rechenprofile(unittest.TestCase):
    """site/gemeinsam/rechenprofile.json und die Vorgaben der Weboberfläche müssen gleich sein
    (am 13.11.2026 hatten die Profile Puffer-Stufe 1 und winddamp an, die Oberfläche Faktor 5 und aus)."""
    def test_les_standard_wie_oberflaeche(self):
        # Startwerte neuer Fälle kommen seit Auftrag „Ein Formular“ Teil 2 (creu 25.12.2026) nur noch vom Server
        # (fallrezept.VORGABEN über GET /api/fall/formular); die Hauptseite hat keine eigenen Rechenfelder mehr
        from klimacheck_core.fallrezept import VORGABEN
        html = (WEB / "klimacheck_web" / "static" / "index.html").read_text(encoding="utf-8")
        prof = json.loads((WEB.parent / "site" / "gemeinsam" / "rechenprofile.json").read_text(encoding="utf-8"))
        for alt in ("puffer", "sonneab", "sonnefenster", "winddamp", "transpiration", "kontext", "weglassen"):
            self.assertNotIn(f'<input id="{alt}"', html)
        oberflaeche = {k: VORGABEN[k] for k in ("puffer", "sonne_ab", "winddamp", "transpiration", "kontext", "baeume_weglassen")}
        self.assertEqual(oberflaeche, {"puffer": 2.0, "sonne_ab": 1.5, "winddamp": False, "transpiration": True,
                                       "kontext": 0.0, "baeume_weglassen": True})
        for name in ("les_standard", "oberflaeche_standard"):
            p = prof[name]
            for k, v in oberflaeche.items():
                self.assertEqual(p.get(k), v, f"{name}.{k}: Profil {p.get(k)!r}, Vorgabe {v!r}")


class Gelaende(unittest.TestCase):
    def test_vorgegebene_luft_homogen(self):
        # Steinmühle 13.11.2026: xy-Ebene über höherem Gelände im Boden (Füllwert) -> Median der gültigen
        from klimacheck_web.ergebnisse import homogen
        a = np.array([[300.0, np.nan], [302.0, 301.0]])
        self.assertEqual(homogen(a).tolist(), [[300.0, 301.0], [302.0, 301.0]])
        with self.assertRaises(ValueError):
            homogen(np.full((2, 2), np.nan))

    def test_wind_im_oberflaechenmodus_vorgegeben(self):
        # 15.11.2026: im Vorlauf ist u_xy/v_xy nur Startfeld und über Gelände Füllwert -> Profilwind
        from klimacheck_web.ergebnisse import _ofl_wind
        with tempfile.TemporaryDirectory() as d:
            job = Path(d)
            (job / "f_fall.json").write_text(json.dumps({"modus": "oberflaeche", "antrieb": {"wind_10m": 2.5}}))
            (job / "g_fall.json").write_text(json.dumps({"modus": "les", "antrieb": {"wind_10m": 2.5}}))
            self.assertEqual((_ofl_wind(job, "f"), _ofl_wind(job, "g"), _ofl_wind(job, "x")), (2.5, None, None))

    def test_netcdf_zugriffe_nacheinander(self):
        # 15.11.2026: gleichzeitige NetCDF-Zugriffe aus dem Thread-Pool brachten den Server zum Absturz
        import threading
        import time
        import types
        from klimacheck_web import ergebnisse
        offen, hoechstens = [0], [0]

        class Falsch:
            def __init__(self, pfad):
                pass

            def __enter__(self):
                offen[0] += 1
                hoechstens[0] = max(hoechstens[0], offen[0])
                time.sleep(0.02)
                return self

            def __exit__(self, *a):
                offen[0] -= 1

        alt = sys.modules.get("netCDF4")
        sys.modules["netCDF4"] = types.SimpleNamespace(Dataset=Falsch)
        try:
            def lesen():
                with ergebnisse.Dataset("x"):
                    with ergebnisse.Dataset("y"):                # verschachtelt im selben Thread
                        pass
            t = [threading.Thread(target=lesen) for _ in range(6)]
            [x.start() for x in t]
            [x.join() for x in t]
        finally:
            if alt is None:
                sys.modules.pop("netCDF4", None)
            else:
                sys.modules["netCDF4"] = alt
        self.assertEqual(hoechstens[0], 2)                        # nur die eigene Verschachtelung


class MeteoProfilWasser(unittest.TestCase):
    def test_wasser_t_gespeichert_und_geprueft(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d)
            sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", daten=r,
                                 protokoll=r / "web.jsonl"), lader=hof)
            w = dict(sp.antrieb("heisser_tag")["werte"])
            a = sp.antrieb_speichern("mit_wasser", dict(w, wasser_t=25.9))
            self.assertEqual(a["werte"]["wasser_t"], 25.9)
            self.assertNotIn("wasser_t", sp.antrieb_speichern("ohne_wasser", dict(w, wasser_t=""))["werte"])
            with self.assertRaises(ValueError):
                sp.antrieb_speichern("zu_warm", dict(w, wasser_t=60))


class Projektablage(unittest.TestCase):
    """docs/ablage.md: projekte/<id>/paket und varianten zuerst, sonst die alte Ablage."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        kopf = json.dumps({"name": "hof", "spalten": 30, "zeilen": 20, "zeitzone": "Europe/Berlin"})
        for o in (r / "projekte" / "neu" / "paket", r / "pakete" / "alt", r / "pakete" / "neu"):
            o.mkdir(parents=True)
            (o / "paket.json").write_text(kopf)
        (r / "projekte" / "neu" / "varianten").mkdir()
        self.r = r
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", daten=r), lader=hof)

    def tearDown(self):
        self.tmp.cleanup()

    def test_projekt_vor_alter_ablage(self):
        st = {d["id"]: d["ablage"] for d in self.sp.standorte()}
        self.assertEqual(st, {"alt": "alt", "neu": "projekt"})
        self.assertEqual(self.sp.paket_ordner("neu"), self.r / "projekte" / "neu" / "paket")
        self.assertEqual(self.sp.paket_ordner("alt"), self.r / "pakete" / "alt")

    def test_projektarchiv_erhaelt_standort_varianten_und_abhaengige_projekte(self):
        self.sp.projekt_anlegen("gruppe", "neu", "Gruppe")
        self.sp.neues_szenario("neu", "plan_a")
        self.sp.neues_szenario("gruppe", "plan_b")
        self.assertEqual(self.sp.projektarchiv(), set())
        paket = self.sp.paket_ordner("neu") / "paket.json"
        vorab = paket.read_bytes()
        archive_datei = self.r / "gemeinsam" / "projektarchiv.json"

        self.sp.projekt_archivieren("neu", True)
        self.sp.projekt_archivieren("alt", True)
        with self.assertRaises(ValueError):
            self.sp.projekt_archivieren("gibtsnicht", True)
        neuer_server = Speicher(self.sp.k, lader=hof)
        self.assertEqual(neuer_server.projektarchiv(), {"neu", "alt"})
        self.assertEqual(paket.read_bytes(), vorab)
        self.assertEqual(neuer_server.paket_ordner("gruppe"), paket.parent)
        self.assertEqual(neuer_server.szenarien("gruppe"), ["ist", "plan_b"])
        self.assertEqual(neuer_server.zustand("neu", "plan_a")["szenario"], "plan_a")

        neuer_server.projekt_archivieren("neu", False)
        self.assertEqual(json.loads(archive_datei.read_text()), ["alt"])
        self.assertEqual(neuer_server.szenarien("neu"), ["ist", "plan_a"])

    def test_projektarchiv_in_admin_und_berechtigter_standortauswahl(self):
        from klimacheck_web import server

        self.sp.projekt_anlegen("gruppe", "neu", "Gruppe")
        with patch.object(server, "sp", self.sp):
            antwort = server.admin_projekt_archivieren(
                server.ProjektArchiv(projekt="neu", archiviert=True)
            )
            self.assertEqual({p["id"]: p["archiviert"] for p in antwort},
                             {"alt": False, "gruppe": False, "neu": True})
            sichtbar = server.profile.PROJEKTE.set(("neu", "gruppe"))
            try:
                projekte = {p["id"]: p["archiviert"] for p in server.standorte()}
                self.assertEqual(projekte, {"gruppe": False, "neu": True})
            finally:
                server.profile.PROJEKTE.reset(sichtbar)

    def test_varianten_im_projekt(self):
        self.sp.neues_szenario("neu", "plan_a")
        self.assertTrue((self.r / "projekte" / "neu" / "varianten" / "plan_a.json").exists())
        self.sp.neues_szenario("alt", "plan_b")
        self.assertTrue((self.r / "sz" / "alt" / "plan_b.json").exists())
        self.assertEqual(self.sp.szenarien("neu"), ["ist", "plan_a"])

    @patch("klimacheck_web.speicher.aufgeloest", return_value=({"hoehe": 10.0}, {}))
    @patch("klimacheck_core.palm_baum.aufgeloest", return_value=({"hoehe": 10.0}, {}))
    def test_bearbeitbare_referenz_und_baumaenderung_mit_konflikt(self, *_):
        def laden(ordner):
            s, kopf = hof(ordner)
            return s, dict(kopf, basis_szenario="ist_korrektur")

        self.sp.lader = laden
        quelle = {"quelle": "Erfassung", "ebene": "baeume", "kennung": "2", "massfelder": ["kronendurchmesser"]}
        baum = {"typ": "palm_baum", "gattung": "Magnolia", "x": 1015, "y": 2010,
                "hoehe": 9, "kronendurchmesser": 10, "quellobjekt": quelle}
        self.sp.szenario_import("neu", "ist_korrektur", {"massnahmen": [baum]})
        z = self.sp.zustand("neu", "ist")
        self.assertEqual((z["szenario"], z["szenarien"]), ("ist_korrektur", ["ist_korrektur"]))
        self.assertTrue(z["szenario_bearbeitbar"])
        self.sp.neues_szenario("neu", "andere_variante", kopie_von="ist")

        neu = dict(baum, kronendurchmesser=11)
        self.sp.massnahme("neu", "ist_korrektur", neu, baum_index=0, baum_vorher=baum)
        with self.assertRaisesRegex(ValueError, "Szenario neu laden"):
            self.sp.massnahme("neu", "ist_korrektur", dict(neu, kronendurchmesser=12), baum_index=0, baum_vorher=baum)
        ist = self.sp.zustand("neu", "ist")
        self.assertEqual(len(ist["pflanzen"]), 1)
        self.assertEqual(ist["pflanzen"][0]["kronendurchmesser"], 11)
        self.assertEqual(ist["pflanzen"][0]["quellobjekt"]["massfelder"], [])
        self.assertEqual(self.sp.szenario("neu", "andere_variante")["massnahmen"], [baum])

    def test_dateibasierte_ist_referenz_ist_geschuetzt_und_wird_eingefroren(self):
        def laden(ordner):
            s, kopf = hof(ordner)
            return s, dict(kopf, basis_szenario="ist")

        self.sp.lader = laden
        self.sp._speichern("neu", {"name": "ist", "basis": "neu", "massnahmen": [BAUM]})
        z = self.sp.zustand("neu", "ist")
        self.assertEqual((z["szenario"], z["szenarien"]), ("ist", ["ist"]))
        self.assertEqual(len(z["baeume"]), 2)
        self.assertFalse(z["szenario_bearbeitbar"])
        with self.assertRaises(ValueError):
            self.sp.massnahme("neu", "ist", BAUM)
        vorbereitet = self.sp.fall_vorbereiten("neu", "ist")
        snapshot = vorbereitet["job"] / f"{vorbereitet['fall']}_szenario.json"
        self.assertEqual(json.loads(snapshot.read_text())["massnahmen"], [BAUM])

    def test_projekt_an_fremdem_standort(self):
        """Standort und Projekt (docs/ablage.md): Paket vom Standort, Varianten eigen, Klima als Verweis."""
        (self.r / "projekte" / "neu" / "projekt.json").write_text(json.dumps({"rechnung": ["les_standard"], "klima": [
            {"name": "m", "art": "messung", "reihe": "klima/m/m_protokoll.json", "tag": "2026-06-27"},
            {"name": "s", "art": "messung", "rezept": "../steinmuehle/klima/a.json", "tag": "2026-06-27"},
            {"name": "h", "art": "ideal", "profil": "heisser_tag", "tag": "2026-07-20"}]}))
        self.sp.projekt_anlegen("sus1", "neu", "Gruppe 1")
        self.sp.projekt_anlegen("sus2", "alt")
        pj = json.loads((self.r / "projekte" / "sus1" / "projekt.json").read_text())
        self.assertEqual((pj["standort"], pj["rechnung"], pj["varianten"]), ("neu", ["les_standard"], []))
        self.assertEqual([k.get("reihe") or k.get("rezept") or k["profil"] for k in pj["klima"]],
                         ["../neu/klima/m/m_protokoll.json", "../steinmuehle/klima/a.json", "heisser_tag"])
        st = {d["id"]: d for d in self.sp.standorte()}
        self.assertEqual((st["sus1"]["standort"], st["sus1"]["name"], st["sus2"]["standort"]), ("neu", "Gruppe 1", "alt"))
        self.assertEqual(self.sp.paket_ordner("sus1"), self.r / "projekte" / "neu" / "paket")
        self.assertEqual(self.sp.paket_ordner("sus2"), self.r / "pakete" / "alt")
        self.assertEqual(self.sp.standort_ordner("sus1"), self.r / "projekte" / "neu")
        self.sp.neues_szenario("sus1", "plan_a")
        self.assertTrue((self.r / "projekte" / "sus1" / "varianten" / "plan_a.json").exists())
        self.assertEqual(self.sp.szenarien("neu"), ["ist"])                 # Varianten der Gruppe bleiben im Projekt
        self.assertIs(self.sp.standort("sus1"), self.sp.standort("neu"))    # Paket einmal geladen
        with self.assertRaisesRegex(ValueError, "schon"):
            self.sp.projekt_anlegen("sus1", "neu")
        with self.assertRaisesRegex(ValueError, "unbekannt"):
            self.sp.projekt_anlegen("sus3", "gibtsnicht")

    def test_meteo_im_gemeinsamen_ordner(self):
        self.assertEqual(self.sp._antrieb_ordner(), self.r / "gemeinsam" / "klima" / "meteo")

    def test_messreihen(self):
        """Gebaute Messreihen (antrieb_bauen.py) mit Kennung relativ zum Datenordner; .sicherung und fremde Pfade nicht."""
        k = self.r / "projekte" / "neu" / "klima" / "antrieb_x"
        (self.r / "projekte" / "neu" / "klima" / ".sicherung" / "alt").mkdir(parents=True)
        k.mkdir(parents=True)
        st = [{"modellzeit": f"2026-06-27T{h:02d}:00:00", "t_c": 20 + h / 2, "rh": 60, "wind": 2.0,
               "sw_global": max(0, 100 * (h - 6))} for h in range(24)]
        inhalt = json.dumps({"station": "/x/station_2026-06", "tage": ["2026-06-27"], "stunden": st,
                             "dwd": {"strahlung": {"station_id": "01639"}}})
        (k / "reihe_protokoll.json").write_text(inhalt)
        (self.r / "projekte" / "neu" / "klima" / ".sicherung" / "alt" / "reihe_protokoll.json").write_text(inhalt)
        (k / "HERKUNFT.md").write_text("x")
        m = self.sp.messreihen()
        self.assertEqual([x["id"] for x in m], ["projekte/neu/klima/antrieb_x/reihe_protokoll.json"])
        self.assertEqual((m[0]["name"], m[0]["projekt"], m[0]["t_max"], m[0]["dwd_station"]), ("reihe", "neu", 31.5, "01639"))
        self.assertEqual(self.sp.messreihe_pfad(m[0]["id"]), k / "reihe_protokoll.json")
        self.assertEqual(self.sp.messreihe_tag(m[0]["id"], "2026-06-27")["stunde"], list(range(24)))
        with self.assertRaises(ValueError):
            self.sp.messreihe_pfad("../../etc/passwd")
        with self.assertRaises(ValueError):
            self.sp.messreihe_tag(m[0]["id"], "2026-06-28")
        # Zuordnung (Projektleiter 22.12.2026, Festlegung 6): fehlt zunächst, dann nachgetragen
        self.assertTrue(m[0]["zuordnung_fehlt"])
        z = self.sp.messreihe_zuordnen(m[0]["id"], "steinmuehle",
                                       {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832},
                                       {"wind": 8, "t": 2, "rh": 2}, "HERKUNFT.md der Station")
        self.assertEqual(z["zelle_3034"], {"rechtswert": 3915500, "hochwert": 2668500})
        m = self.sp.messreihen()
        self.assertEqual((m[0]["zuordnung_fehlt"], m[0]["standort"], m[0]["messhoehen_m"]["wind"]),
                         (False, "steinmuehle", 8.0))
        self.assertIn("Standort und Stationslage", (k / "HERKUNFT.md").read_text())
        with self.assertRaises(ValueError):
            self.sp.messreihe_zuordnen(m[0]["id"], "steinmuehle", {"breite": 50.8, "laenge": 8.7}, None, " ")


class Gesamtreihe(unittest.TestCase):
    """Gesamtreihe (reihe_bauen.py --ganz): Kalender je Tag und Ausschnitt beim Einfrieren des Falls."""
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof", "spalten": 30, "zeilen": 20}))
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r), lader=hof)
        k = r / "gemeinsam" / "klima" / "try" / "z" / "reihen" / "ganz"
        k.mkdir(parents=True)
        import datetime as dt
        t0 = dt.datetime(2015, 7, 1, 1)
        st = [{"modellzeit": (t0 + dt.timedelta(hours=h)).isoformat(), "utc": (t0 + dt.timedelta(hours=h - 1)).isoformat(),
               "t_c": 20.0 + (h % 24) / 2, "rh": 60.0, "wind_gemessen": 0.5, "wind": 0.5, "richtung_gemessen": 90.0,
               "p_hpa": 1000.0} for h in range(10 * 24)]
        (k / "ganz_protokoll.json").write_text(json.dumps({         # Reihe nur mit gemessenem Wind (DECISIONS W1)
            "quelle": {"art": "TRY"}, "station": "TRY x", "gesamt": True, "richtung": 180.0,
            "richtung_herkunft": "Vektormittel", "tage": [f"2015-07-{d:02d}" for d in range(3, 10)], "stunden": st}))
        self.id = "gemeinsam/klima/try/z/reihen/ganz/ganz_protokoll.json"

    def tearDown(self):
        self.tmp.cleanup()

    def test_kalender(self):
        m = {x["id"]: x for x in self.sp.messreihen()}[self.id]
        self.assertTrue(m["gesamt"])
        k = self.sp.messreihe_kalender(self.id)
        tage = {d["tag"]: d for d in k["tage"]}
        self.assertEqual((k["art"], tage["2015-07-05"]["nutzbar"], tage["2015-07-01"]["nutzbar"]), ("TRY", True, False))
        self.assertEqual((tage["2015-07-05"]["t_max"], tage["2015-07-05"]["quelle"]), (31.5, "TRY"))

    def test_fall_schneidet_tag_aus(self):
        v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=str(self.sp.messreihe_pfad(self.id)),
                                     wind_min=0.0, boden_quelle="hostrada")     # Bodenquelle Pflicht (22.12.2026)
        p = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
        self.assertEqual((p["gesamt"], p["tage"], len(p["stunden"]), p["richtung"], p["wind_angehoben"]),
                         (False, ["2015-07-05"], 51, 90.0, 0))
        # ab 0 Uhr Ortszeit (MESZ) minus 24 h Vorlauf = 23 Uhr Modellzeit (MEZ) am Vor-Vortag (creu 24.12.2026)
        self.assertEqual(p["stunden"][0]["modellzeit"], "2015-07-03T23:00:00")
        with self.assertRaises(ValueError):                                    # Vortag fehlt
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-01", antrieb_reihe=str(self.sp.messreihe_pfad(self.id)),
                                     boden_quelle="hostrada")
        with self.assertRaises(ValueError):                                    # Mindestwind nur mit Messreihe
            self.sp.fall_vorbereiten("hof", "ist", wind_min=0.0)
        with self.assertRaises(ValueError) as e:                               # Messreihe ohne Bodenquelle
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=str(self.sp.messreihe_pfad(self.id)))
        self.assertEqual(e.exception.code, "msg.case_build.soil_source_required")

    def test_mindestwind_je_rechenart(self):
        # DECISIONS W1: Vorgabe LES 0, Oberfläche 0,5, RANS 2 m/s; im Rezept als Zahl, angewandt als max(gemessen, min)
        from klimacheck_core import fallrezept
        reihe = str(self.sp.messreihe_pfad(self.id))
        for modus, erwartet, angehoben in (("les", 0.0, 0), ("oberflaeche", 0.5, 0), ("rans", 2.0, 51)):
            with self.subTest(modus=modus):
                v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus=modus,
                                             boden_quelle="hostrada")
                p = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
                r = fallrezept.laden(Path(v["fallrezept"]["datei"]))["rechnung"]
                self.assertEqual((r["wind_min"], p["wind_min"], p["wind_min_herkunft"], p["wind_angehoben"]),
                                 (erwartet, erwartet, "vorgabe_rechenart", angehoben))
                self.assertEqual({h["wind"] for h in p["stunden"]}, {max(0.5, erwartet)})
                self.assertTrue(all(h["wind_gemessen"] == 0.5 for h in p["stunden"]))
        v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus="oberflaeche", wind_min=1.0,
                                     boden_quelle="hostrada")
        p = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
        self.assertEqual((p["wind_min"], p["wind_min_herkunft"], {h["wind"] for h in p["stunden"]}), (1.0, "rezept", {1.0}))
        ideal = self.sp.fall_vorbereiten("hof", "ist")                         # Idealtag unverändert: kein Mindestwind
        self.assertIsNone(fallrezept.laden(Path(ideal["fallrezept"]["datei"]))["rechnung"]["wind_min"])

    def _jobordner(self):
        return sorted(p.name for p in self.sp.k.jobs.iterdir()) if self.sp.k.jobs.is_dir() else []

    def test_gesamtreihe_mit_altem_kopf(self):
        # Korrekturauftrag S1 (Lücke aus der Gegenprüfung): alter Kopf wind_min 2.0, wind 2.0, wind_gemessen 0.5;
        # gerechnet wird aus wind_gemessen: LES 0,5 wie gemessen, Oberfläche mit 1,0 ergibt 1,0, RANS 2,0
        pfad = self.sp.messreihe_pfad(self.id)
        prot = json.loads(pfad.read_text())
        prot.update(wind_min=2.0, wind_angehoben=len(prot["stunden"]))
        prot["stunden"] = [dict(h, wind=2.0, wind_gemessen=0.5) for h in prot["stunden"]]
        pfad.write_text(json.dumps(prot))
        for modus, wert, erwartet in (("les", None, 0.5), ("oberflaeche", 1.0, 1.0), ("rans", None, 2.0)):
            with self.subTest(modus=modus):
                v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=str(pfad), modus=modus,
                                             wind_min=wert, boden_quelle="hostrada")
                k = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
                self.assertEqual({h["wind"] for h in k["stunden"]}, {erwartet})
                self.assertTrue(all(h["wind_gemessen"] == 0.5 for h in k["stunden"]))
                self.assertEqual(k["wind_angehoben"], 0 if modus == "les" else 51)

    def test_mindestwind_les_nur_wie_gemessen(self):
        # Ergänzung F2 zu W1 (23.12.2026): LES mit Mindestwind über 0 abgelehnt, ohne Jobordner; leer und 0 = gemessen
        reihe = str(self.sp.messreihe_pfad(self.id))
        vorher = self._jobordner()
        with self.assertRaises(ValueError) as e:
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus="les", wind_min=1.0,
                                     boden_quelle="hostrada")
        self.assertEqual(e.exception.code, "msg.case_recipe.wind_min_not_for_les")
        self.assertEqual(self._jobordner(), vorher)
        from klimacheck_web import sprachmodul
        for sprache in ("de", "en"):
            self.assertNotEqual(sprachmodul.text(e.exception.code, {}, sprache), e.exception.code)
        for wert in (None, 0.0):
            with self.subTest(wind_min=wert):
                v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus="les",
                                             wind_min=wert, boden_quelle="hostrada")
                p = json.loads((v["job"] / f"{v['fall']}_antrieb_reihe.json").read_text())
                self.assertTrue(all(h["wind"] == h["wind_gemessen"] for h in p["stunden"]))
                self.assertEqual(p["wind_angehoben"], 0)

    def test_rezeptkopie_auf_les_mit_angehobenem_wind_abgelehnt(self):
        from klimacheck_core import fallrezept
        reihe = str(self.sp.messreihe_pfad(self.id))
        for modus in ("oberflaeche", "rans"):
            with self.subTest(modus=modus):
                # Oberfläche mit 1,0 m/s, RANS mit der Vorgabe 2 m/s: gemessene 0,5 m/s in allen Stunden angehoben
                v = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus=modus,
                                             wind_min=1.0 if modus == "oberflaeche" else None, boden_quelle="hostrada")
                rz = fallrezept.laden(Path(v["fallrezept"]["datei"]))
                kopie = v["job"] / f"{v['fall']}_antrieb_reihe.json"
                vorlage = (kopie.read_bytes(), Path(v["fallrezept"]["datei"]).read_bytes())
                vorher = self._jobordner()
                with self.assertRaises(ValueError) as e:
                    self.sp.rezept_kopieren(v["fall"], v["fallrezept"]["sha256"], {**rz["rechnung"], "modus": "les"})
                self.assertEqual(e.exception.code, "msg.case_recipe.copy_les_with_raised_wind")
                self.assertEqual(self._jobordner(), vorher)                     # kein neuer Jobordner
                self.assertEqual((kopie.read_bytes(), Path(v["fallrezept"]["datei"]).read_bytes()), vorlage)
        les = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus="les",
                                       boden_quelle="hostrada")
        rz = fallrezept.laden(Path(les["fallrezept"]["datei"]))
        neu = self.sp.rezept_kopieren(les["fall"], les["fallrezept"]["sha256"], dict(rz["rechnung"], ensemble=1))
        self.assertEqual(neu["rezept"]["rechnung"]["modus"], "les")
        # ältere Vorlage ohne wind_gemessen: wind_min über 0 im Kopf entscheidet
        alt = self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-05", antrieb_reihe=reihe, modus="rans",
                                       boden_quelle="hostrada", bis=17)      # anders als die RANS-Vorlage oben
        self.assertTrue(fallrezept.wind_angehoben(alt["job"] / f"{alt['fall']}_antrieb_reihe.json"))
        tmp = Path(self.tmp.name) / "ohne_gemessen.json"
        tmp.write_text(json.dumps({"wind_min": 1.0, "stunden": [{"wind": 1.0}]}))
        self.assertTrue(fallrezept.wind_angehoben(tmp))
        tmp.write_text(json.dumps({"wind_min": 0.0, "stunden": [{"wind": 1.0}]}))
        self.assertFalse(fallrezept.wind_angehoben(tmp))

    def test_entfallene_reihe_meldet_schnitt_0_2(self):
        # DECISIONS W6: Verweis auf einen entfallenen TRY-Auszug wird nicht umgestellt, sondern gemeldet
        alt = Path(self.tmp.name) / "projekte" / "liebig" / "klima" / "try2015_hitze" / "try2015_hitze_protokoll.json"
        with self.assertRaises(ValueError) as e:
            self.sp.fall_vorbereiten("hof", "ist", tag="2015-07-10", antrieb_reihe=str(alt), boden_quelle="hostrada")
        self.assertEqual((e.exception.code, e.exception.params["series"]),
                         ("msg.forcing.series_removed_0_2", "projekte/liebig/klima/try2015_hitze/try2015_hitze_protokoll.json"))
        from klimacheck_web import sprachmodul
        self.assertEqual(sprachmodul.text("msg.forcing.series_removed_0_2", e.exception.params, "de").split(". Kennung")[0],
                         "Reihe mit dem Schnitt 0.2 entfallen, Gesamtreihe mit Periode verwenden")
        self.assertTrue(sprachmodul.text("msg.forcing.series_removed_0_2", e.exception.params, "en").startswith(
            "Series discontinued with the 0.2 cut"))


class AntriebUndLauf(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = Path(self.tmp.name)
        (r / "pakete" / "hof").mkdir(parents=True)
        (r / "pakete" / "hof" / "paket.json").write_text(json.dumps({"zeitzone": "Europe/Berlin", "name": "hof", "spalten": 30, "zeilen": 20}))
        self.sp = Speicher(Konfig(pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs", palm_arbeit=r, daten=r), lader=hof)
        self.r = r

    def tearDown(self):
        self.tmp.cleanup()

    def test_meteo_profile(self):
        self.assertEqual([a["name"] for a in self.sp.antriebe()], ["heisser_tag"])
        w = dict(self.sp.antrieb("heisser_tag")["werte"], t_max=31.0)
        self.sp.antrieb_speichern("warm", w)
        self.assertEqual(self.sp.antrieb("warm")["werte"]["t_max"], 31.0)
        with self.assertRaises(ValueError):
            self.sp.antrieb_speichern("heisser_tag", w)                      # fest
        with self.assertRaises(ValueError):
            self.sp.antrieb_speichern("kalt", dict(w, t_min=40.0))            # Tmin > Tmax

    def test_beschreibung(self):
        self.sp.neues_szenario("hof", "plan_b")
        self.sp.szenario_beschreiben("hof", "plan_b", " Drei Birken ", "Schatten und T_mrt")
        z = self.sp.zustand("hof", "plan_b")
        self.assertEqual((z["beschreibung"], z["fokus"]), ("Drei Birken", "Schatten und T_mrt"))
        with self.assertRaises(ValueError):
            self.sp.szenario_beschreiben("hof", "ist", "x", "y")
        self.sp.szenario_import("hof", "kopie_b", dict(self.sp.szenario("hof", "plan_b"), massnahmen=[]))
        self.assertEqual(self.sp.szenario("hof", "kopie_b")["fokus"], "Schatten und T_mrt")

    def test_szenario_import(self):
        self.sp.szenario_import("hof", "von_datei", {"name": "x", "massnahmen": [BAUM]})
        self.assertEqual(len(self.sp.szenario("hof", "von_datei")["massnahmen"]), 1)
        with self.assertRaises(ValueError):                                  # Baum auf Gebäude
            self.sp.szenario_import("hof", "falsch", {"massnahmen": [dict(BAUM, x=1001.0, y=2019.0)]})
        self.assertNotIn("falsch", self.sp.szenarien("hof"))

    def test_fortschritt_und_belegt(self):
        fall = "kc_hof_ist_1"
        job = self.r / "jobs" / fall; job.mkdir(parents=True)
        (job / f"{fall}_fall.json").write_text(json.dumps({"les_ortszeit": [9, 18], "zeit_null_ortszeit": 9}))
        rc = self.r / "tmp" / f"{fall}.123" / "RUN_CONTROL"; rc.parent.mkdir(parents=True)
        rc.write_text(" Run time and time step information:\n 4486  -007:59:48  12.84   299.27\n")
        f = self.sp._fortschritt(fall)
        self.assertTrue(f["vorlauf"])
        self.assertAlmostEqual(f["anteil"], (86400 - 28788) / 86400, places=4)   # Anteil am Vorlauf
        rc.write_text("  0   1396  001:30:00.02   0.2560A  -3.5\n")
        f = self.sp._fortschritt(fall)
        self.assertFalse(f["vorlauf"])
        self.assertAlmostEqual(f["ortszeit_h"], 10.5, places=3)
        self.assertAlmostEqual(f["anteil"], 1.5 / 9, places=4)                    # Anteil an der LES
        self.assertIsNone(f["rest_h"])                                         # noch keine 5 min beobachtet
        import os
        st = rc.stat().st_mtime
        rc.write_text("  0   1396  002:30:00.02   0.2560A  -3.5\n")
        os.utime(rc, (st + 3600, st + 3600))                                   # 1 h LES in 1 h Wandzeit
        f = self.sp._fortschritt(fall)
        self.assertAlmostEqual(f["rest_h"], 6.5, places=1)                     # 9 h − 2,5 h bei Tempo 1
        self.assertEqual(self.sp.aktive_laeufe(), [fall])
        with self.assertRaises(ValueError):                                  # Rechner belegt
            self.sp.lauf_starten(fall)
        from klimacheck_web import warteschlange as ws
        ws.status_setzen(job, zustand="running", pausen_s=6709.1)               # geweckt (z. B. durch sichern)
        self.assertIsNone(self.sp._fortschritt(fall)["rest_h"])                # Pause nicht im Tempo: neu beobachten

    def test_faelle_sortiert_und_loeschen(self):
        import os, time
        for i, fall in enumerate(("kc_hof_ist_1", "kc_hof_ist_2")):
            job = self.r / "jobs" / fall; (job / "OUTPUT").mkdir(parents=True)
            fj = job / f"{fall}_fall.json"
            fj.write_text(json.dumps({"fall": fall, "standort_id": "hof", "les_ortszeit": [9, 18]}))
            os.utime(fj, (time.time() - 100 + i * 50,) * 2)
            (job / "palmrun.log").write_text("x")
        self.assertEqual([f["fall"] for f in self.sp.faelle("hof")], ["kc_hof_ist_2", "kc_hof_ist_1"])
        self.sp.fall_loeschen("kc_hof_ist_1")
        self.assertFalse((self.r / "jobs" / "kc_hof_ist_1").exists())
        fremd = self.r / "jobs" / "fremder_lauf"; fremd.mkdir()
        with self.assertRaises(ValueError):                                  # nicht von KlimaCheck gebaut
            self.sp.fall_loeschen("fremder_lauf")
        self.assertTrue(fremd.exists())

    def test_fortschritt_nutzt_eingefrorenen_palm_arbeitskatalog(self):
        import os

        from klimacheck_core.ressourcen import prozesskennung
        from klimacheck_web import warteschlange as ws

        self.sp.k.palmrun_optionen = "-c getrennt"
        schnell = self.r / "palm_tmp"
        (self.r / ".palm.config.getrennt").write_text(f"%fast_io_catalog {schnell}\n")
        fall = self.sp.fall_vorbereiten("hof", "ist")["fall"]
        rc = schnell / f"{fall}.123" / "RUN_CONTROL"
        rc.parent.mkdir(parents=True)
        rc.write_text("  0  450  001:00:00  0.1\n")
        self.assertIn(fall, self.sp.aktive_laeufe())
        self.sp.k.palmrun_optionen = "-c andere_instanz"
        job = self.r / "jobs" / fall
        (job / f"{fall}_fall.json").write_text(json.dumps({"modus": "les", "les_ortszeit": [9, 13]}))
        ws.status_setzen(job, zustand="running", pid=os.getpid(), pid_start=prozesskennung(os.getpid()))
        self.assertEqual(self.sp.lauf_status(fall)["fortschritt"]["anteil"], 0.25)
        rc.write_text("Run time and time step information:\n")
        self.assertIsNone(self.sp.lauf_status(fall)["fortschritt"])

    def test_fortschritt_findet_tmp_bei_unlesbarer_konfiguration(self):
        self.sp.k.palmrun_optionen = "-c getrennt"
        fall = self.sp.fall_vorbereiten("hof", "ist")["fall"]
        meta = self.r / "jobs" / fall / f"{fall}_fall.json"
        meta.write_text(json.dumps({"modus": "les", "les_ortszeit": [9, 13]}))
        rc = self.r / "tmp" / f"{fall}.123" / "RUN_CONTROL"
        rc.parent.mkdir(parents=True)
        rc.write_text("  0  450  001:00:00  0.1\n")
        with patch("klimacheck_web.palmteile.arbeitskatalog", side_effect=PermissionError):
            self.assertIn(fall, self.sp.aktive_laeufe())
            self.assertEqual(self.sp._fortschritt(fall)["simulierte_zeit_s"], 3600)

    def test_belegt_schon_in_pmeteo_phase(self):
        import os
        job = self.r / "jobs" / "kc_hof_ist_2"; job.mkdir(parents=True)
        from klimacheck_web import warteschlange as ws
        from klimacheck_core.ressourcen import prozesskennung
        # Laufprozess der Warteschlange lebt, noch kein RUN_CONTROL (Fallbau oder pmeteo)
        ws.status_setzen(job, zustand="building", pid=os.getpid(), pid_start=prozesskennung(os.getpid()))
        self.assertEqual(self.sp.aktive_laeufe(), ["kc_hof_ist_2"])
        ws.status_setzen(job, zustand="done")
        self.assertEqual(self.sp.aktive_laeufe(), [])


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class Ergebnis(unittest.TestCase):
    def test_kern_und_orientierung(self):
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny, nx = 8, 10
            kern = np.zeros((ny, nx), bool); kern[2:6, 3:8] = True       # PALM: Zeile 0 = Süden
            np.save(job / "f_kern.npy", kern)
            with Dataset(job / "OUTPUT" / "f_av_xy.000.nc", "w") as nc:
                nc.createDimension("time", 2); nc.createDimension("zu_xy", 2)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0, 3600.0]
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                th = np.zeros((2, 2, ny, nx)); th[:, 1] = 300.0 + np.arange(ny)[:, None]   # nach Norden wärmer
                nc.createVariable("theta_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = th
            f, t = ergebnisse.feld(job, "f", "theta", -1)
            self.assertEqual(f.shape, (4, 5))
            self.assertEqual(t, 3600.0)
            self.assertAlmostEqual(f[0, 0], 305.0 - 273.15, places=4)   # Kartenzeile 0 = nördlichste Kernzeile
            self.assertAlmostEqual(f[-1, 0], 302.0 - 273.15, places=4)

    def test_lufttemperatur_und_expertengroessen(self):
        """ta_2m* ist die vertraute Lufttemperatur; erweitert alle Felder roh, Θ nur noch erweitert."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny, nx = 6, 6
            kern = np.zeros((ny, nx), bool); kern[1:5, 1:5] = True
            np.save(job / "f_kern.npy", kern)
            with Dataset(job / "OUTPUT" / "f_av_xy.000.nc", "w") as nc:
                nc.createDimension("time", 1); nc.createDimension("zu_xy", 2); nc.createDimension("zu1_xy", 1)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                nc.createVariable("zu1_xy", "f8", ("zu1_xy",))[:] = [0.0]
                theta = nc.createVariable("theta_xy", "f4", ("time", "zu_xy", "y", "x"))
                theta.units = "K"
                theta[:] = 303.0
                v = nc.createVariable("ta_2m*_xy", "f4", ("time", "zu1_xy", "y", "x")); v.units = "degree_C"
                v[:] = 29.5
            me = ergebnisse.meta(job, "f")
            self.assertIn("ta2m", me["groessen"])
            self.assertIn("theta", me["experte"])
            roh = [g for g in me["experte"] if g.startswith("roh|")]
            self.assertIn("roh|av|ta_2m*_xy|0", roh)
            self.assertIn("roh|av|theta_xy|1", roh)
            englisch = ergebnisse.meta(job, "f", sprache="en")
            self.assertEqual(englisch["groessen"]["ta2m"], "Air temperature at 2 m (°C)")
            self.assertEqual(englisch["groessen"]["roh|av|theta_xy|1"],
                             "theta_xy (K), level 1.5 m above the lowest point – mean over the output interval")
            self.assertEqual({k: v for k, v in englisch.items() if k != "groessen"},
                             {k: v for k, v in me.items() if k != "groessen"})
            f, _ = ergebnisse.feld(job, "f", "ta2m", -1)
            self.assertAlmostEqual(float(f[0, 0]), 29.5, places=4)       # schon °C, keine Umrechnung
            g, _ = ergebnisse.feld(job, "f", "roh|av|theta_xy|1", -1)
            self.assertEqual(g.shape, (4, 4)); self.assertAlmostEqual(float(g[0, 0]), 303.0, places=3)

    def test_tmrt_aus_rtm_mrt(self):
        """Oberflächenmodus: bio_mrt fehlt, T_mrt kommt aus der 3D-Ausgabe rtm_mrt."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny, nx = 6, 6
            kern = np.zeros((ny, nx), bool); kern[1:5, 1:5] = True
            np.save(job / "f_kern.npy", kern)
            with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
                nc.createDimension("time", 1); nc.createDimension("zu1_xy", 1)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [-1800.0]
                nc.createVariable("tsurf*_xy", "f4", ("time", "zu1_xy", "y", "x"))[:] = 310.0
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "w") as nc:
                nc.createDimension("time", 1); nc.createDimension("zu_3d", 4)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [-1800.0]
                m = np.zeros((1, 4, ny, nx)); m[0, 1] = 330.0       # MRT-Ebene über flachem Grund
                m[0, 1, 2, 2] = 0.0; m[0, 3, 2, 2] = 340.0           # eine Säule mit Box höher (Gelände)
                m[0, 1, 3, 3] = 0.0                                   # Dach: keine Box
                nc.createVariable("rtm_mrt", "f4", ("time", "zu_3d", "y", "x"))[:] = m
            me = ergebnisse.meta(job, "f")
            self.assertEqual(me["art"]["bio_mrt"], "3d")
            self.assertNotIn("bio_utci", me["groessen"])
            self.assertNotIn("utci", me["groessen"])               # ohne theta/q keine Nachberechnung
            f, t = ergebnisse.feld(job, "f", "bio_mrt", -1)
            self.assertEqual(f.shape, (4, 4)); self.assertEqual(t, -1800.0)
            self.assertAlmostEqual(np.nanmin(f), 330.0 - 273.15, places=3)
            self.assertAlmostEqual(np.nanmax(f), 340.0 - 273.15, places=3)
            self.assertEqual(int(np.isnan(f).sum()), 1)

    def test_palm_sonne_schatten_und_sonnenstunden(self):
        """rtm_rad_inswdir_up: W/m² auf Boden und Dach, Anteil in % am unverschatteten Gebietsmaximum,
        Sonnenstunden nach WMO (DNI > 120 W/m² erst ab 3° Sonnenhöhe) und 0 % in der Nacht."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            (job / "f_fall.json").write_text(json.dumps({
                "modus": "oberflaeche", "origin_utc": "2026-07-20 12:00:00",
                "origin_lat": 50.0, "origin_lon": 0.0, "dx_m": 1.0,
            }), encoding="utf-8")
            ny, nx = 6, 6
            kern = np.zeros((ny, nx), bool); kern[1:5, 1:5] = True
            np.save(job / "f_kern.npy", kern)
            # Zeiten relativ zu 12:00 UTC am 20.07. (50°N, 0°O):
            # k=0: 12:00 UTC (Sonne ~60,6°), k=1: 19:54 UTC (Sonne ~1,5° < 3°), k=2: 23:00 UTC (Nacht)
            zeiten = [0.0, 7.9 * 3600.0, 11.0 * 3600.0]
            # Schrittweite: diff = [28440, 11160] -> mit festem Halbstundentakt sauberer: 3 Schritte je 1800 s
            # Wir legen einen zweiten Fall für die 3°-Grenze an oder nutzen 3 Schritte à 1800 s um Sonnenuntergang.
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "w") as nc:
                nc.origin_time = "2026-07-20 12:00:00 +00"
                nc.createDimension("time", 2); nc.createDimension("zu_3d", 4)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [-1800.0, 0.0]   # 11:30 und 12:00 UTC, dt = 0,5 h
                v = nc.createVariable("rtm_rad_inswdir_up", "f4", ("time", "zu_3d", "y", "x"), fill_value=-999999.0)
                a = np.full((2, 4, ny, nx), -999999.0, dtype="f4")
                a[:, 1, :, :] = 800.0          # Boden und Randpuffer unverschattet (800 W/m²)
                a[:, 1, 4, 1] = 0.0            # Nordwestecke im Kern (Zeile 0, Spalte 0 der Karte): Gebäudeschatten
                a[:, 1, 4, 2] = 200.0          # lichte Baumkrone: 25 %, DNI ~ 230 W/m² > 120 -> zählt
                a[:, 1, 4, 3] = 80.0           # dichte Krone: 10 %, DNI ~ 92 W/m² < 120 -> zählt nicht
                a[:, 1, 4, 4] = -999999.0      # Gebäudesäule: Boden hat Füllwert, Dach auf Ebene k=3 hat 800 W/m²
                a[:, 3, 4, 4] = 800.0
                a[0, 1, :, :] = 0.0; a[0, 3, 4, 4] = 0.0   # Schritt 0 künstlich dunkel (0 W/m² -> 0 % Sonne)
                v[:] = a
            me = ergebnisse.meta(job, "f")
            self.assertTrue(me["palm_schatten"])
            for g, einheit in (("sw_dir", "(W/m²)"), ("direct_sun", "(%)"), ("sun_hours", "(h)")):
                self.assertIn(g, me["groessen"])
                self.assertIn(einheit, me["groessen"][g])
            w, _ = ergebnisse.feld(job, "f", "sw_dir", 1)
            self.assertEqual([float(w[0, j]) for j in range(4)], [0.0, 200.0, 80.0, 800.0])
            p1, _ = ergebnisse.feld(job, "f", "direct_sun", 1)
            self.assertEqual([float(p1[0, j]) for j in range(4)], [0.0, 25.0, 10.0, 100.0])
            p0, _ = ergebnisse.feld(job, "f", "direct_sun", 0)
            self.assertTrue(np.allclose(p0, 0.0))          # 0 W/m² überall -> 0 %, keine Division durch 0
            sh, _ = ergebnisse.feld(job, "f", "sun_hours", 1)
            self.assertEqual([float(sh[0, j]) for j in range(4)], [0.0, 0.5, 0.0, 0.5])
            # Die Sonnenstundenkarte zeigt die Fenstersumme, auch bei Auswahl der ersten Ausgabe.
            sh_frueh, t_frueh = ergebnisse.feld(job, "f", "sun_hours", 0)
            np.testing.assert_array_equal(sh_frueh, sh)
            self.assertEqual(t_frueh, -1800.0)
            kurve = ergebnisse.sonnenstunden_daten(job, "f")["kurve"]
            self.assertEqual([float(kurve[0, 0, 1]), float(kurve[1, 0, 1])], [0.0, 0.5])

            # Gegenprobe 3°-Grenze: um 20:00 UTC steht die Sonne auf (50°N, 0°O) unter 3° (~1,3°);
            # selbst 15 W/m² (ergäbe / sin(1,3°) ≈ 660 W/m² > 120) dürfen nicht als Sonnenstunde zählen.
            job2 = Path(tmp) / "tief"; (job2 / "OUTPUT").mkdir(parents=True)
            (job2 / "g_fall.json").write_text(json.dumps({
                "modus": "les", "origin_utc": "2026-07-20 19:30:00", "origin_lat": 50.0, "origin_lon": 0.0, "dx_m": 1.0,
            }), encoding="utf-8")
            np.save(job2 / "g_kern.npy", kern)
            with Dataset(job2 / "OUTPUT" / "g_3d.000.nc", "w") as nc:
                nc.origin_time = "2026-07-20 19:30:00 +00"
                nc.createDimension("time", 2); nc.createDimension("zu_3d", 2)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0, 3600.0]   # 20:00 und 20:30 UTC (< 3°)
                v = nc.createVariable("rtm_rad_inswdir_up", "f4", ("time", "zu_3d", "y", "x"), fill_value=-999999.0)
                b = np.full((2, 2, ny, nx), -999999.0, dtype="f4"); b[:, 1] = 15.0
                v[:] = b
            sh2, _ = ergebnisse.feld(job2, "g", "sun_hours", -1)
            self.assertTrue(np.allclose(sh2, 0.0))

            # Zwei sonnige Mittagsausgaben an verschiedenen Tagen, mit einer Lücke.
            (job / "INPUT").mkdir(exist_ok=True)
            (job / "INPUT" / "f_p3d").write_text(" dt_data_output = 1800.0,\n")
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "r+") as nc:
                nc["time"][:] = [0, 30 * 3600]
                nc["rtm_rad_inswdir_up"][:] = 800.
            ergebnisse._SONNEN_CACHE.clear()
            sonne = ergebnisse.sonnenstunden_daten(job, "f")
            np.testing.assert_allclose(sonne["summe"], 0.5)
            np.testing.assert_allclose(sonne["kurve"][:, 0, 0], [0.5, 1.0])

            # Vom ersten Intervall liegen nur 15 Minuten im letzten Tag.
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "r+") as nc:
                nc["time"][:] = [0, 24 * 3600 - 900]
            ergebnisse._SONNEN_CACHE.clear()
            np.testing.assert_allclose(ergebnisse.sonnenstunden_daten(job, "f")["summe"], 0.75)

            # Ohne geografische Lage keine stille Ersatzlage, sondern eine Meldung
            from klimacheck_core.meldungen import Meldung
            fj = json.loads((job2 / "g_fall.json").read_text(encoding="utf-8"))
            fj.pop("origin_lat"); fj.pop("origin_lon")
            (job2 / "g_fall.json").write_text(json.dumps(fj), encoding="utf-8")
            ergebnisse._SONNEN_CACHE.clear()
            with self.assertRaises(Meldung) as m:
                ergebnisse.sonnenstunden_daten(job2, "g")
            self.assertEqual(m.exception.code, "msg.results.missing_origin_location")

    def test_bodentemperatur_nach_tiefe(self):
        """3D-Ausgabe t_soil: Tiefe aus zs_3d (= -zs), Kern und Kartenorientierung, Füllwerte, Flächenmittel."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny, nx = 6, 6
            kern = np.zeros((ny, nx), bool); kern[1:5, 1:5] = True
            np.save(job / "f_kern.npy", kern)
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "w") as nc:
                nc.createDimension("time", 2); nc.createDimension("zs_3d", 3)
                nc.createDimension("y", ny); nc.createDimension("x", nx)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0, 3600.0]
                nc.createVariable("zs_3d", "f8", ("zs_3d",))[:] = [-0.005, -0.02, -0.05]
                a = np.full((2, 3, ny, nx), 290.0)
                a[:, :, 4, 1] = 300.0 + np.arange(3)              # nördlichste Kernzeile, erste Kernspalte
                a[:, :, 4, 2] = -9999999.0                         # Gebäude: Füllwert
                nc.createVariable("t_soil", "f4", ("time", "zs_3d", "y", "x"))[:] = a
            self.assertTrue(ergebnisse.meta(job, "f")["tiefe"])
            d = ergebnisse.tiefe(job, "f", {"i": 0, "j": 0})        # Kartenzeile 0 = Norden
            self.assertEqual(d["tiefe_m"], [0.005, 0.02, 0.05])
            self.assertEqual(d["zeiten"], [1800.0, 3600.0])
            self.assertEqual(d["werte"][1], [round(300.0 - 273.15, 2), round(301.0 - 273.15, 2), round(302.0 - 273.15, 2)])
            self.assertEqual(ergebnisse.tiefe(job, "f", {"i": 0, "j": 1})["werte"][0], [None, None, None])
            f = ergebnisse.tiefe(job, "f", {"i0": 0, "j0": 0, "i1": 0, "j1": 2})["werte"][0][0]
            self.assertAlmostEqual(f, (300.0 + 290.0) / 2 - 273.15, places=2)   # Füllwert zählt nicht

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_utci_oberflaeche(self):
        """Oberflächenmodus: UTCI nachberechnet aus unterster Luft, q, rtm_mrt und 10-m-Profilwind."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny = nx = 4
            np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
            (job / "f_fall.json").write_text(json.dumps({"modus": "oberflaeche", "antrieb": {"wind_10m": 2.0}}))
            with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
                for d, n in (("time", 1), ("zu_xy", 2), ("y", ny), ("x", nx)):
                    nc.createDimension(d, n)
                nc.createVariable("time", "f8", ("time",))[:] = [-3600.0]
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                nc.createVariable("theta_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 303.15
                nc.createVariable("q_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 0.012
                nc.createVariable("u_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 2.0
            with Dataset(job / "OUTPUT" / "f_3d.000.nc", "w") as nc:
                for d, n in (("time", 1), ("zu_3d", 3), ("y", ny), ("x", nx)):
                    nc.createDimension(d, n)
                nc.createVariable("time", "f8", ("time",))[:] = [-3600.0]
                m = np.zeros((1, 3, ny, nx)); m[0, 1] = 323.15; m[0, 1, 0, :] = 343.15   # Südreihe mehr Strahlung
                nc.createVariable("rtm_mrt", "f4", ("time", "zu_3d", "y", "x"))[:] = m
            me = ergebnisse.meta(job, "f")
            self.assertEqual(me["art"]["utci"], "ofl")
            self.assertIn("UTCI (°C)", me["groessen"]["utci"])
            self.assertIn("Modellwert", me["groessen"]["utci"])
            self.assertIn("Luft und Wind vorgegeben", me["groessen"]["utci"])
            self.assertNotIn("nur relativ", me["groessen"]["utci"])
            en = ergebnisse.meta(job, "f", sprache="en")["groessen"]
            self.assertEqual(en["wind"], "Wind (m/s) – prescribed 10 m wind from the meteorological profile, held fixed during spin-up")
            self.assertEqual(en["theta"], "Potential temperature at the lowest level (°C) – air prescribed during spin-up")
            self.assertEqual(en["utci"], "UTCI (°C) – model value, air and wind prescribed")
            self.assertEqual(en["bio_mrt"], "Mean radiant temperature (°C) – radiation model, spin-up")
            self.assertEqual(me["groessen"]["wind"], "Wind (m/s) – vorgegeben: 10-m-Wind des Meteo-Profils, im Vorlauf nicht berechnet")
            u, t = ergebnisse.feld(job, "f", "utci", 0)
            self.assertEqual(t, -3600.0)
            self.assertTrue(np.isfinite(u).all())
            self.assertGreater(u[-1].mean(), u[0].mean())      # Kartenzeile −1 = Süden, wärmer

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_utci_les_drehinvariant(self):
        """LES: UTCI mit euklidischem Wind; Wind (2, 0) und (√2, √2) geben dasselbe (externe Prüfung E1)."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse

        def lauf(job, u0, v0):
            (job / "OUTPUT").mkdir()
            ny = nx = 4
            np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
            with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
                for d, n in (("time", 1), ("zu_xy", 2), ("zw_xy", 2), ("zu1_xy", 1), ("y", ny), ("x", nx)):
                    nc.createDimension(d, n)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                nc.createVariable("zw_xy", "f8", ("zw_xy",))[:] = [1.0, 2.0]
                for n, w in (("theta_xy", 305.15), ("q_xy", 0.011), ("u_xy", u0), ("v_xy", v0)):
                    nc.createVariable(n, "f4", ("time", "zu_xy", "y", "x"))[:] = w
                nc.createVariable("w_xy", "f4", ("time", "zw_xy", "y", "x"))[:] = 0.0
                nc.createVariable("bio_mrt*_xy", "f4", ("time", "zu1_xy", "y", "x"))[:] = 55.0
            me = ergebnisse.meta(job, "f")
            self.assertEqual(me["art"]["utci"], "xy")
            return ergebnisse.feld(job, "f", "utci", 0)[0]

        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            ua = lauf(Path(a), 2.0, 0.0)
            ub = lauf(Path(b), 2.0 ** 0.5, 2.0 ** 0.5)
        self.assertTrue(np.isfinite(ua).all())
        np.testing.assert_allclose(ua, ub, atol=1e-4)

    def test_utci_les_gelaende_aus_diagnosen(self):
        """Ohne Maske: UTCI aus den geländefolgenden Diagnosen (ta_2m*, qv_2m*, wspeed_10m*), auch wo die
        feste 1,5-m-Ebene im Gelände liegt (Steinmühle 14.11.2026: Karte fast nur grau)."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        from klimacheck_core import komfort as k
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp); (job / "OUTPUT").mkdir()
            ny = nx = 4
            np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
            with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
                for d, n in (("time", 1), ("zu_xy", 2), ("zu1_xy", 1), ("y", ny), ("x", nx)):
                    nc.createDimension(d, n)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                for n in ("theta_xy", "q_xy", "u_xy", "v_xy"):        # feste Ebene: überall im Gelände
                    nc.createVariable(n, "f4", ("time", "zu_xy", "y", "x"))[:] = -999999.0
                for n, w in (("bio_mrt*_xy", 55.0), ("ta_2m*_xy", 31.0), ("qv_2m*_xy", 0.011), ("wspeed_10m*_xy", 2.0)):
                    nc.createVariable(n, "f4", ("time", "zu1_xy", "y", "x"))[:] = w
            f = ergebnisse.feld(job, "f", "utci", 0)[0]
            with Dataset(job / "OUTPUT" / "f_xy.000.nc", "r+") as nc:
                for name in ("zu_xy", "theta_xy", "q_xy", "u_xy", "v_xy"):
                    nc.renameVariable(name, "alt_" + name)
            np.testing.assert_allclose(ergebnisse.feld(job, "f", "utci", 0)[0], f)
        soll = k.utci(np.array(31.0), np.array(55.0), np.array(2.0), k.rh_aus_q(np.array(0.011), np.array(31.0)))
        self.assertTrue(np.isfinite(f).all())
        np.testing.assert_allclose(f, float(soll), atol=1e-3)

    # Block A 23.12.2026 (DECISIONS 21.12., S0-3 nachgezogen): relative Feuchte der 2-m-Diagnosen mit dem Druck in
    # 2 m aus dem Bodendruck des Falls (komfort.druck_aus_t); Falltabelle Zeilen 7 bis 10
    F4 = staticmethod(lambda x: float(np.float32(x)))          # Werte wie aus der NetCDF-Datei (f4)

    def _les_ausgabe(self, job, diagnosen=True, maske=False, druck=None):
        from netCDF4 import Dataset
        (job / "OUTPUT").mkdir()
        ny = nx = 4
        np.save(job / "f_kern.npy", np.ones((ny, nx), bool))
        fj = {"modus": "les"} | ({"druck": {"p_boden_pa": druck}} if druck else {})
        (job / "f_fall.json").write_text(json.dumps(fj))
        with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
            for d, n in (("time", 1), ("zu_xy", 2), ("zu1_xy", 1), ("y", ny), ("x", nx)):
                nc.createDimension(d, n)
            nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
            nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
            for n, w in (("theta_xy", 305.15), ("q_xy", 0.011), ("u_xy", 2.0), ("v_xy", 0.0)):
                nc.createVariable(n, "f4", ("time", "zu_xy", "y", "x"))[:] = w
            nc.createVariable("bio_mrt*_xy", "f4", ("time", "zu1_xy", "y", "x"))[:] = 55.0
            if diagnosen:
                for n, w in (("ta_2m*_xy", 31.0), ("qv_2m*_xy", 0.011), ("wspeed_10m*_xy", 2.0)):
                    nc.createVariable(n, "f4", ("time", "zu1_xy", "y", "x"))[:] = w
        if maske:
            with Dataset(job / "OUTPUT" / "f_masked_M01.000.nc", "w") as nc:
                for d, n in (("time", 1), ("ku_above_surf", 2), ("y", ny), ("x", nx)):
                    nc.createDimension(d, n)
                nc.createVariable("time", "f8", ("time",))[:] = [1800.0]
                for n, w in (("theta", 304.15), ("q", 0.010), ("u", 1.5), ("v", 0.0), ("w", 0.0)):
                    nc.createVariable(n, "f4", ("time", "ku_above_surf", "y", "x"))[:] = w

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_utci_diagnosen_rh_mit_druck_in_2m(self):
        """Zeile 7: Fall mit druck.p_boden_pa 99400, rh mit druck_aus_t(ta_2m, 2 m, p_boden), weicht vom alten
        Wert (1000 hPa) ab."""
        from klimacheck_web import ergebnisse
        from klimacheck_core import komfort as k
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            self._les_ausgabe(job, druck=99400.0)
            u = ergebnisse.feld(job, "f", "utci", 0)[0]
        ta, q = np.array(self.F4(31.0)), np.array(self.F4(0.011))
        cp_r = 1005.0 / 287.0                               # unabhängig: PALM barometric_formula mit T_boden aus ta
        t_boden = ta + 273.15 + 9.81 / 1005.0 * 2.0
        p2 = 99400.0 * ((t_boden - 9.81 / 1005.0 * 2.0) / t_boden) ** cp_r
        self.assertAlmostEqual(float(k.druck_aus_t(ta, 2.0, 99400.0)), float(p2), places=6)
        neu = k.utci(ta, np.array(self.F4(55.0)), np.array(self.F4(2.0)), k.rh_aus_q(q, ta, p2))
        alt = k.utci(ta, np.array(self.F4(55.0)), np.array(self.F4(2.0)), k.rh_aus_q(q, ta))
        np.testing.assert_allclose(u, float(neu), atol=1e-9)
        self.assertGreater(abs(float(neu) - float(alt)), 1e-3)

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_utci_diagnosen_ohne_druck_wie_bisher(self):
        """Zeile 8: Fall ohne druck (vor S0), Ergebnis gleich dem alten Stand rh_aus_q(q, ta) mit 1000 hPa."""
        from klimacheck_web import ergebnisse
        from klimacheck_core import komfort as k
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            self._les_ausgabe(job)
            u = ergebnisse.feld(job, "f", "utci", 0)[0]
        ta, q = np.full((4, 4), self.F4(31.0)), np.full((4, 4), self.F4(0.011))
        alt = k.utci(ta, np.full((4, 4), self.F4(55.0)), np.full((4, 4), self.F4(2.0)), k.rh_aus_q(q, ta))
        np.testing.assert_array_equal(u, alt)

    def _vorschau(self, job, druck):
        (job).mkdir(exist_ok=True)
        np.save(job / "f_kern.npy", np.ones((4, 4), bool))
        (job / "f_fall.json").write_text(json.dumps({"modus": "les"} | ({"druck": {"p_boden_pa": druck}} if druck else {})))
        werte = {"ta_2m*_xy": 31.0, "qv_2m*_xy": 0.011, "wspeed_10m*_xy": 2.0, "bio_mrt*_xy": 55.0}
        felder = {(n, None): np.full((4, 4), self.F4(w)) for n, w in werte.items()}
        return {"zeiten": {0: [1800.0], 1: [1800.0]}, "schnitte": [], "felder": lambda a, z: felder}

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_vorschau_diagnosen_mit_und_ohne_druck(self):
        """Zeile 9: Vorschau aus den Diagnosen wie Zeilen 7 und 8."""
        from klimacheck_web import ergebnisse
        from klimacheck_core import komfort as k
        ta, q = np.full((4, 4), self.F4(31.0)), np.full((4, 4), self.F4(0.011))
        mrt, ws = np.full((4, 4), self.F4(55.0)), np.full((4, 4), self.F4(2.0))
        with tempfile.TemporaryDirectory() as tmp:
            for druck in (None, 99400.0):
                with self.subTest(druck=druck):
                    job = Path(tmp) / f"j{druck}"
                    u, t = ergebnisse._vorschau_feld(job, "f", self._vorschau(job, druck), "utci", 0)
                    self.assertEqual(t, 1800.0)
                    if druck is None:
                        np.testing.assert_array_equal(u, k.utci(ta, mrt, ws, k.rh_aus_q(q, ta)))
                    else:
                        p2 = k.druck_aus_t(ta, 2.0, druck)
                        np.testing.assert_allclose(u, k.utci(ta, mrt, ws, k.rh_aus_q(q, ta, p2)), atol=1e-9)
                        self.assertGreater(np.abs(u - k.utci(ta, mrt, ws, k.rh_aus_q(q, ta))).min(), 1e-3)

    @unittest.skipUnless(importlib.util.find_spec("pythermalcomfort"), "pythermalcomfort fehlt")
    def test_utci_uebrige_zweige_unveraendert(self):
        """Zeile 10: Maske, feste Ebene und Oberfläche rechnen weiter mit lufttemperatur() und dem Druck p(z)."""
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse
        from klimacheck_core import komfort as k
        for druck in (None, 99400.0):
            with self.subTest(zweig="feste Ebene", druck=druck), tempfile.TemporaryDirectory() as tmp:
                job = Path(tmp)
                self._les_ausgabe(job, diagnosen=False, druck=druck)
                u = ergebnisse.feld(job, "f", "utci", 0)[0]
                ta, pz = k.lufttemperatur(np.full((4, 4), self.F4(305.15)), 1.5, druck)
                soll = k.utci(ta, np.full((4, 4), self.F4(55.0)), k.wind_auf_10m(np.full((4, 4), 2.0), 1.5),
                              k.rh_aus_q(np.full((4, 4), self.F4(0.011)), ta, pz))
                np.testing.assert_allclose(u, soll, atol=1e-9)
            with self.subTest(zweig="Maske", druck=druck), tempfile.TemporaryDirectory() as tmp:
                job = Path(tmp)
                self._les_ausgabe(job, diagnosen=True, maske=True, druck=druck)   # Maske hat Vorrang
                u = ergebnisse.feld(job, "f", "utci", 0)[0]
                ta, pz = k.lufttemperatur(np.full((4, 4), self.F4(304.15)), 1.5, druck)
                soll = k.utci(ta, np.full((4, 4), self.F4(55.0)), k.wind_auf_10m(np.full((4, 4), 1.5), 1.5),
                              k.rh_aus_q(np.full((4, 4), self.F4(0.010)), ta, pz))
                np.testing.assert_allclose(u, soll, atol=1e-9)
            with self.subTest(zweig="Oberfläche", druck=druck), tempfile.TemporaryDirectory() as tmp:
                job = Path(tmp); (job / "OUTPUT").mkdir()
                np.save(job / "f_kern.npy", np.ones((4, 4), bool))
                fj = {"modus": "oberflaeche", "antrieb": {"wind_10m": 2.0}} | (
                    {"druck": {"p_boden_pa": druck}} if druck else {})
                (job / "f_fall.json").write_text(json.dumps(fj))
                with Dataset(job / "OUTPUT" / "f_xy.000.nc", "w") as nc:
                    for d, n in (("time", 1), ("zu_xy", 2), ("y", 4), ("x", 4)):
                        nc.createDimension(d, n)
                    nc.createVariable("time", "f8", ("time",))[:] = [-3600.0]
                    nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [0.5, 1.5]
                    nc.createVariable("theta_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 303.15
                    nc.createVariable("q_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 0.012
                    nc.createVariable("u_xy", "f4", ("time", "zu_xy", "y", "x"))[:] = 2.0
                with Dataset(job / "OUTPUT" / "f_3d.000.nc", "w") as nc:
                    for d, n in (("time", 1), ("zu_3d", 3), ("y", 4), ("x", 4)):
                        nc.createDimension(d, n)
                    nc.createVariable("time", "f8", ("time",))[:] = [-3600.0]
                    m = np.zeros((1, 3, 4, 4)); m[0, 1] = 323.15
                    nc.createVariable("rtm_mrt", "f4", ("time", "zu_3d", "y", "x"))[:] = m
                u = ergebnisse.feld(job, "f", "utci", 0)[0]
                mrt = ergebnisse.feld(job, "f", "bio_mrt", 0)[0]
                ta, pz = k.lufttemperatur(np.full((4, 4), self.F4(303.15)), 0.5, druck)
                soll = k.utci(ta, mrt, 2.0, k.rh_aus_q(np.full((4, 4), self.F4(0.012)), ta, pz))
                np.testing.assert_allclose(u, soll, atol=1e-9)


if __name__ == "__main__":
    unittest.main()


class Version(unittest.TestCase):
    def test_uvicorn_import_aus_web_ordner_ohne_pythonpath(self):
        import os
        import subprocess

        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "KC_DATEN": tmp, "KC_JOBS": str(Path(tmp) / "jobs")}
            env.pop("PYTHONPATH", None)
            env.pop("PYTHONSAFEPATH", None)
            argv = [sys.executable, "-c", "from uvicorn import Config; Config('klimacheck_web.server:app').load()"]
            result = subprocess.run(argv, cwd=WEB, env=env, capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_eine_versionsnummer(self):
        import re
        repo = WEB.parent
        v = re.search(r'^VERSION = "([^"]+)"', (WEB / "klimacheck_web" / "version.py").read_text(), re.M).group(1)
        self.assertIn(f"<title>KlimaCheck Web {v}</title>", (WEB / "klimacheck_web" / "static" / "index.html").read_text())
        for f in ("docs/web/de/anleitung.md", "docs/web/de/kurzanleitung.md",
                  "docs/web/en/anleitung.md", "docs/web/en/kurzanleitung.md"):
            self.assertIn(f"Version {v}.", (repo / f).read_text(), f)
        self.assertIn(f"KlimaCheck Web {v})", (WEB / "README.md").read_text())
        self.assertIn(f'version: "{v}"', (repo / "CITATION.cff").read_text())
        self.assertIn(f"## {v} –", (repo / "CHANGELOG.md").read_text())
        self.assertIn(f"`{v}`", (repo / "README.md").read_text())


class Groessenkatalog(unittest.TestCase):
    """groessen.json: feste Skalen für alle Kartengrößen, gültige Muster, Energiebilanz vollständig."""
    def test_katalog(self):
        import re
        from klimacheck_web import ergebnisse, sprachmodul
        k = json.loads((WEB / "klimacheck_web" / "groessen.json").read_text(encoding="utf-8"))
        g = k["groessen"]
        fehlen = [n for n in ergebnisse.GROESSEN if n not in g]
        self.assertEqual(fehlen, [], "Größen ohne feste Skala")
        for n, e in g.items():
            self.assertLess(e["skala"][0], e["skala"][1], n)
            self.assertGreater(e["differenz"], 0, n)
            self.assertIn(e["gruppe"], k["gruppen"], n)
            self.assertEqual(ergebnisse.GROESSEN[n][2], e["einheit"], n)
            self.assertGreater(len(e.get("erklaerung", "")), 40, f"{n}: Erklärung für Nicht-Meteorologen fehlt")
            self.assertIn(e["thema"], k["themen"], n)
        for t, e in k["themen"].items():
            self.assertTrue((WEB / "klimacheck_web" / "static" / "groessen" / e["bild"]).is_file(), t)
            self.assertGreater(len(sprachmodul.text(f"ui.topic.{t}.text")), 150, t)
        for svg in (WEB / "klimacheck_web" / "static" / "groessen").glob("*.svg"):
            import xml.dom.minidom
            xml.dom.minidom.parse(str(svg))                       # wohlgeformt
        for muster, ziel in k["muster"]:
            re.compile(muster)
            self.assertIn(ziel, g)
        self.assertTrue(set(ergebnisse.BILANZ) <= set(ergebnisse.GROESSEN))
        self.assertTrue(set(ergebnisse.BILANZ) <= set(ergebnisse.VORSCHAU))

    def test_auswahl_lokalisiert_nur_anzeigetexte(self):
        from klimacheck_web import server
        de = server.groessen_katalog()
        en = server.groessen_katalog("en")
        self.assertEqual(en["gruppen"], de["gruppen"])
        self.assertEqual(en["muster"], de["muster"])
        self.assertEqual(en["gruppen_titel"]["Energiebilanz"], "Energy balance")
        for code, thema in de["themen"].items():
            english = en["themen"][code]
            self.assertEqual(english["bild"], thema["bild"])
            self.assertNotEqual(english["text"], thema["text"])
        for code, eintrag in de["groessen"].items():
            with self.subTest(groesse=code):
                englisch = en["groessen"][code]
                self.assertNotEqual(englisch["erklaerung"], eintrag["erklaerung"])
                self.assertEqual({k: v for k, v in englisch.items() if k != "erklaerung"},
                                 {k: v for k, v in eintrag.items() if k != "erklaerung"})


@unittest.skipUnless(HAT_NC and importlib.util.find_spec("rasterio") and importlib.util.find_spec("geopandas"),
                     "netCDF4, rasterio oder geopandas fehlt")
class Export(unittest.TestCase):
    def test_sonnenstunden_sind_eine_summe(self):
        from klimacheck_web import export
        with tempfile.TemporaryDirectory() as tmp:
            job = Path(tmp)
            band = export._bandzeiten(job, "fall", "3d", [3600.], {}, None)[0]
            self.assertEqual(band["time_aggregation"], "instantaneous")
            self.assertEqual(export._bandzeiten(job, "fall", "3d", [3600.], {}, None,
                                                sonnenstunden=True)[0]["time_aggregation"], "sum")

    """GeoTIFF mit Lage aus dem gespeicherten Fall (auch gedreht), Band je Zeit, Unterschied, QML, Messpunkte.
    A5 (creu 28.12.2026): die Lage kommt nur noch aus INPUT-Static und Kernmaske, deshalb je Fall ein Static mit
    derselben Lage wie der Standort."""
    def test_export(self):
        import csv
        from dataclasses import replace
        from types import SimpleNamespace
        from netCDF4 import Dataset
        import rasterio
        import geopandas as gpd
        from klimacheck_core.standort import modell_zu_welt
        from klimacheck_web import export
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); jobs = r / "jobs"
            ny, nx = 4, 6
            s = Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 2.0, np.zeros((ny, nx)), np.full((ny, nx), 3),
                         np.ones((ny, nx), int), drehung_grad=-10.0)
            def static(fall, x0):
                with Dataset(jobs / fall / "INPUT" / f"{fall}_static", "w") as nc:
                    nc.origin_x, nc.origin_y, nc.rotation_angle = x0, s.y0, s.drehung_grad
                    nc.createVariable("crs", "i4").epsg_code = "EPSG:25832"
            for fall, wert in (("a", 310.0), ("b", 305.0)):
                job = jobs / fall; (job / "OUTPUT").mkdir(parents=True); (job / "INPUT").mkdir()
                np.save(job / f"{fall}_kern.npy", np.ones((ny, nx), bool))
                (job / f"{fall}_fall.json").write_text(json.dumps({"standort_id": fall, "zeit_null_ortszeit": 11.0,
                                                                   "dx_m": s.zelle}))
                static(fall, s.x0)
                with Dataset(job / "OUTPUT" / f"{fall}_xy.000.nc", "w") as nc:
                    for d, n in (("time", 2), ("zu1_xy", 1), ("y", ny), ("x", nx)):
                        nc.createDimension(d, n)
                    time = nc.createVariable("time", "f8", ("time",))
                    time.units = "seconds since 2026-07-20 10:00:00 +00:00"
                    time[:] = [1800.0, 3600.0]
                    t = np.full((2, 1, ny, nx), wert); t[:, :, 3, 0] = wert + 4.0       # PALM-Zeile 3 = Norden
                    t[:, :, 0, -1] = np.nan
                    nc.createVariable("tsurf*_xy", "f4", ("time", "zu1_xy", "y", "x"))[:] = t
            with Dataset(jobs / "a" / "OUTPUT" / "a_av_xy.000.nc", "w") as nc:
                for name, size in (("time", 2), ("zu1_xy", 1), ("y", ny), ("x", nx), ("nv", 2)):
                    nc.createDimension(name, size)
                time = nc.createVariable("time", "f8", ("time",))
                time.units = "seconds since 2026-07-20 10:00:00 +00:00"
                time.bounds = "time_bounds"
                time[:] = [1800.0, 3600.0]
                nc.createVariable("time_bounds", "f8", ("time", "nv"))[:] = [[0, 1800], [1800, 3600]]
                nc.createVariable("ta_2m*_xy", "f4", ("time", "zu1_xy", "y", "x"))[:] = 300
            (r / "paket.json").write_text('{"zeitzone":"Europe/Berlin"}')
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=r), standort=lambda sid: (s, {}),
                                 paket_ordner=lambda sid: r)
            orte = [{"name": "P1", "i": 0, "j": 0}, {"name": "F1", "i0": 1, "j0": 1, "i1": 2, "j1": 3}]   # alte Form
            z = export.exportieren(sp, "a", r / "ex", "b", ["tsurf", "ta2m"], None, orte, sprache="en")
            with rasterio.open(z / "tsurf.tif") as t:
                self.assertEqual(t.count, 2)
                self.assertEqual(t.descriptions, ("12:30", "13:00"))
                self.assertEqual(t.crs.to_epsg(), 25832)
                self.assertEqual(t.tags()["time_zone"], "Europe/Berlin")
                self.assertEqual(t.tags()["unit"], "degC")
                self.assertIn("Oberfläche", t.tags()["title_de"])
                self.assertIn("Surface", t.tags()["title_en"])
                self.assertEqual(t.tags(1)["time_aggregation"], "instantaneous")
                self.assertEqual(t.tags(1)["timestamp_utc"], "2026-07-20T10:30:00+00:00")
                self.assertTrue(np.isnan(t.nodata))
                self.assertTrue(t.read(1, masked=True).mask[-1, -1])
                a = t.read(1)
                self.assertAlmostEqual(float(a[0, 0]), 310.0 + 4.0 - 273.15, places=3)    # Kartenzeile 0 = Norden
                x, y = t.transform * (0.5, 0.5)                                            # Mitte der Zelle oben links
                ux, uy = modell_zu_welt(s, 1.0, (ny - 0.5) * 2.0)
                self.assertAlmostEqual(x, float(ux), places=6); self.assertAlmostEqual(y, float(uy), places=6)
                ex, ey = modell_zu_welt(s, 0, ny * s.zelle)
                cx, cy = modell_zu_welt(s, s.zelle, ny * s.zelle)
                rx, ry = modell_zu_welt(s, 0, (ny - 1) * s.zelle)
                np.testing.assert_allclose(tuple(t.transform)[:6], (cx-ex, rx-ex, ex, cy-ey, ry-ey, ey))
            with rasterio.open(z / "ta2m.tif") as t:
                self.assertEqual(t.tags(1)["time_aggregation"], "mean")
                self.assertEqual(t.tags(1)["interval_source"], "netcdf_bounds")
                self.assertEqual(float(t.tags(1)["interval_start_model_s"]), 0)
                self.assertEqual(t.tags(1)["interval_end_utc"], "2026-07-20T10:30:00+00:00")
            with rasterio.open(z / "tsurf_minus_comparison.tif") as t:
                self.assertEqual(t.tags()["operation"], "a_minus_b")
                self.assertEqual(t.tags(1)["comparison_status"], "matched")
                np.testing.assert_allclose(t.read(2, masked=True).compressed(), 5.0, atol=1e-4)
            self.assertIn("singlebandpseudocolor", (z / "tsurf.qml").read_text())
            self.assertIn('color="#b2182b"', (z / "tsurf_minus_comparison.qml").read_text())
            g = gpd.read_file(z / "measurement_points.gpkg", layer="measurement_points")
            self.assertEqual(list(g["name"]), ["P1", "F1"])
            self.assertEqual(list(g["kind"]), ["point", "area"])
            self.assertEqual(g.crs.to_epsg(), 25832)
            self.assertAlmostEqual(g.geometry.iloc[0].x, float(ux))
            self.assertAlmostEqual(g.geometry.iloc[0].y, float(uy))
            self.assertEqual(g.geometry.iloc[1].geom_type, "Polygon")
            with (z / "diurnal_cycle.csv").open() as fh:
                records = list(csv.DictReader(fh))
            self.assertEqual(records[0], {"name": "P1", "quantity": "tsurf", "local_time_h": "12.5", "value": "40.85"})
            self.assertIn("Time zone: Europe/Berlin", (z / "README.txt").read_text())

            # Gleiche Rasterform, aber räumlich versetzt (gespeicherter Static von b).
            static("b", s.x0 + 10)
            z = export.exportieren(sp, "a", r / "de", "b", ["tsurf"])
            with rasterio.open(z / "tsurf_minus_comparison.tif") as t:
                self.assertEqual(t.tags(1)["comparison_status"], "grid_mismatch")
                self.assertTrue(t.read(1, masked=True).mask.all())
            self.assertIn("Zeitzone: Europe/Berlin", (z / "README.txt").read_text())


@unittest.skipUnless(HAT_NC and importlib.util.find_spec("rasterio") and importlib.util.find_spec("geopandas"),
                     "netCDF4, rasterio oder geopandas fehlt")
class ExportFlaecheAusserhalb(unittest.TestCase):
    def test_flaeche_ausserhalb_mit_drehung_des_gitters(self):
        """N5 (creu 28.12.2026): Fläche außerhalb des Laufs entlang der Gitterachsen, nicht der Weltachsen."""
        from klimacheck_core.standort import modell_zu_welt, welt_zu_modell
        from klimacheck_web import export
        s = export.Kerngitter(x0=1000.0, y0=2000.0, zelle=1.0, epsg=25832, drehung_grad=74.0, form=(4, 6))
        (xa, ya), (xb, yb) = (tuple(float(c) for c in modell_zu_welt(s, u, v)) for u, v in ((-5.0, 1.0), (-2.0, 3.0)))
        g = export._orte_geometrie(s, [{"name": "F1", "kante": True, "x0": xa, "y0": ya, "x1": xb, "y1": yb,
                                        "ausserhalb": True}])[0]
        u, v = welt_zu_modell(s, *np.asarray(g.exterior.coords).T)
        self.assertEqual(sorted({round(float(x), 6) for x in u}), [-5.0, -2.0])
        self.assertEqual(sorted({round(float(x), 6) for x in v}), [1.0, 3.0])
        self.assertAlmostEqual(g.area, 6.0)


class ExportGespeicherterRaumbezug(unittest.TestCase):
    """Lage, Zellgröße und Form aus dem gespeicherten Fall, auch bei horizontal_refinement=2 (creu 28.12.2026)."""
    def bauen(self, jobs, fall, form, dx, *, tage=None, versatz=2, zeiten=(1800.0,), werte=(300.0,)):
        from netCDF4 import Dataset
        ny, nx = form
        job = jobs / fall; (job / "OUTPUT").mkdir(parents=True); (job / "INPUT").mkdir()
        np.save(job / f"{fall}_kern.npy", np.ones((ny, nx), bool))
        fj = {"standort_id": "hof", "zeit_null_ortszeit": 11.0, "dx_m": dx}
        if tage:
            fj.update(origin_utc=tage, ortszeit={"utc_versatz": versatz})
        (job / f"{fall}_fall.json").write_text(json.dumps(fj))
        with Dataset(job / "INPUT" / f"{fall}_static", "w") as nc:
            nc.origin_x, nc.origin_y, nc.rotation_angle = 1000.0, 2000.0, -10.0
            nc.createVariable("crs", "i4").epsg_code = "EPSG:25832"
        with Dataset(job / "OUTPUT" / f"{fall}_xy.000.nc", "w") as nc:
            for d, n in (("time", len(zeiten)), ("zu1_xy", 1), ("y", ny), ("x", nx)):
                nc.createDimension(d, n)
            time = nc.createVariable("time", "f8", ("time",))
            time.units = "seconds since 2026-07-20 10:00:00 +00:00"
            time[:] = list(zeiten)
            v = nc.createVariable("tsurf*_xy", "f4", ("time", "zu1_xy", "y", "x"))
            for k, w in enumerate(werte):
                v[k] = w

    def test_verfeinert_und_unverfeinert(self):
        from types import SimpleNamespace
        import rasterio
        from klimacheck_core.meldungen import Meldung
        from klimacheck_core.standort import modell_zu_welt
        from klimacheck_web import export
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp); jobs = r / "jobs"
            ny, nx = 4, 6                                                    # Standort: 4 x 6 Zellen zu 2 m
            s = Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 2.0, np.zeros((ny, nx)), np.full((ny, nx), 3),
                         np.ones((ny, nx), int), drehung_grad=-10.0)
            (r / "paket.json").write_text('{"zeitzone":"Europe/Berlin"}')
            sp = SimpleNamespace(k=SimpleNamespace(jobs=jobs, daten=r), standort=lambda sid: (s, {}),
                                 paket_ordner=lambda sid: r)
            self.bauen(jobs, "grob", (ny, nx), 2.0)
            self.bauen(jobs, "fein", (2 * ny, 2 * nx), 1.0, tage="2026-07-20 10:00:00")
            self.bauen(jobs, "fein_b", (2 * ny, 2 * nx), 1.0, tage="2045-08-09 22:00:00")
            ecke = tuple(float(c) for c in modell_zu_welt(s, 0, ny * s.zelle))   # Nordwestecke des Kerns
            # unverfeinert: gespeicherter Raumbezug ergibt dieselbe Lage wie der Standort
            from rasterio.transform import Affine
            from klimacheck_web import ergebnisse as erg
            trans, epsg, _ = export.georeferenz(sp, "grob", (ny, nx))
            alt = Affine(*erg.kartentransformation({"x0": s.x0, "y0": s.y0, "dx_m": s.zelle,
                                                   "drehung_grad": s.drehung_grad}, ny))
            self.assertEqual(epsg, 25832)
            self.assertTrue(trans.almost_equals(alt, precision=1e-7))
            # A5: ohne gespeicherten Raumbezug Meldung mit Grund, kein Ersatz durch den Standort
            (jobs / "grob" / "INPUT" / "grob_static").unlink()
            with self.assertRaises(Meldung) as m:
                export.georeferenz(sp, "grob", (ny, nx))
            self.assertEqual(m.exception.code, "msg.qgis.georeference_missing")
            self.assertIn("reason", m.exception.params)
            with self.assertRaises(Meldung):
                export.georeferenz(sp, "grob", (2 * ny, 2 * nx))             # Feld passt nicht zum gespeicherten Kern
            # verfeinert: früher Abbruch (Kern passt nicht zum Standort), jetzt GeoTIFF mit 1 m Zellen
            ecke_welt = tuple(float(c) for c in modell_zu_welt(s, 0.5, ny * s.zelle - 0.5))   # Mitte Zelle oben links
            z = export.exportieren(sp, "fein", r / "ex", "fein_b", ["tsurf"], None,
                                   [{"name": "P1", "x": ecke_welt[0], "y": ecke_welt[1]}, {"name": "P9", "x": 0.0, "y": 0.0}])
            with rasterio.open(z / "tsurf.tif") as t:
                self.assertEqual((t.height, t.width), (2 * ny, 2 * nx))
                a, b_, c, d, e, f = tuple(t.transform)[:6]
                self.assertAlmostEqual(np.hypot(a, d), 1.0); self.assertAlmostEqual(np.hypot(b_, e), 1.0)
                np.testing.assert_allclose((c, f), ecke, atol=1e-6)
                x, y = t.transform * (2 * nx, 2 * ny)                           # Südostecke
                np.testing.assert_allclose((x, y), tuple(float(v) for v in modell_zu_welt(s, nx * 2.0, 0)), atol=1e-6)
            with rasterio.open(z / "tsurf_minus_comparison.tif") as t:
                self.assertEqual((t.tags()["run_day"], t.tags()["comparison_run_day"]), ("2026-07-20", "2045-08-10"))
                self.assertEqual(t.tags(1)["comparison_status"], "matched")
            import geopandas as gpd
            g = gpd.read_file(z / "measurement_points.gpkg", layer="measurement_points")
            self.assertEqual(list(g["outside_run"]), [False, True])           # A6: außerhalb, nicht verschoben
            self.assertAlmostEqual(g.geometry.iloc[0].x, ecke_welt[0]); self.assertEqual(g.geometry.iloc[1].x, 0.0)
            readme = (z / "README.txt").read_text()
            self.assertIn("Die Läufe rechnen verschiedene Tage: 2026-07-20 gegenüber 2045-08-10.", readme)
            self.assertIn("Zeitzone: UTC+2", readme)                       # N7: fester Versatz statt Europe/Berlin
            # N2: zwei Läufe über 48 Stunden, Band Tag 2, 12 Uhr trifft Tag 2 (Ortszeit ohne Modulo 24), auch einzeln
            for fall, werte in (("lang_a", (320.0, 330.0)), ("lang_b", (300.0, 310.0))):
                self.bauen(jobs, fall, (2 * ny, 2 * nx), 1.0, tage="2026-07-20 10:00:00", zeiten=(3600.0, 90000.0),
                           werte=werte)
            for zeit, erwartet in ((None, [20.0, 20.0]), (1, [20.0])):
                z = export.exportieren(sp, "lang_a", r / f"lang_{zeit}", "lang_b", ["tsurf"], zeit)
                with rasterio.open(z / "tsurf_minus_comparison.tif") as t:
                    self.assertEqual([float(t.read(k + 1)[0, 0]) for k in range(t.count)], erwartet)
                    self.assertEqual(t.tags(t.count)["comparison_model_time_s"], "90000.0")
            z = export.exportieren(sp, "fein", r / "en", "fein", ["tsurf"], sprache="en")
            self.assertNotIn("different days", (z / "README.txt").read_text())
            # A4: fester Versatz des Laufs statt der Zeitzonenregel (Paket Europe/Berlin, Juli +2; Lauf +1)
            self.bauen(jobs, "versatz1", (2 * ny, 2 * nx), 1.0, tage="2026-07-20 10:00:00", versatz=1)
            z = export.exportieren(sp, "versatz1", r / "v1", None, ["tsurf"])
            with rasterio.open(z / "tsurf.tif") as t:
                self.assertEqual(t.descriptions, ("11:30",))
                self.assertEqual(float(t.tags(1)["utc_offset_h"]), 1.0)
                self.assertEqual(float(t.tags()["utc_offset_h"]), 1.0)


class Belagswerte(unittest.TestCase):
    """Die Belagswerte aus der Materialdatenbank decken jeden Katalogbelag mit plausiblen Werten ab."""
    def test_vollstaendig(self):
        from klimacheck_core import materialbestand
        from klimacheck_core.standort import lade_katalog
        k = lade_katalog()
        d = materialbestand.oberflaechen(k)
        self.assertIn("PALM", d["quelle"])
        for m in k["materialien"].values():
            w = d["materialien"][m["name"]]
            self.assertEqual(w["palm_name"], m["palm_name"])
            self.assertTrue(0 < w["albedo"] < 1 and 0.5 < w["emissivitaet"] <= 1, m["name"])
            if w["art"] == "belag":
                self.assertGreater(w["waermeleitung_w_mk"], 0)


class Erklaerhilfe(unittest.TestCase):
    """i-Knöpfe und Hilfe aus einer Quelle (29.12.2026): jedes Feld aus parameter.json hat seinen Abschnitt par_<id> in der
    Hilfe seiner Seite (hauptseite → hilfe, verwaltung → hilfe_admin, de und en); data-hilfe in den Seiten verweist nur
    auf Felder der eigenen Seite; die Hauptseite lädt static/hilfeknopf.js, die Verwaltung nach der Anmeldung über zugaenge.js; Text-i-Knöpfe führen zu festen Ankern."""
    def test_anker_vorhanden(self):
        import re
        statisch = WEB / "klimacheck_web" / "static"
        param = json.loads((WEB / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))["felder"]
        groessen = json.loads((WEB / "klimacheck_web" / "groessen.json").read_text(encoding="utf-8"))
        hauptseite = (statisch / "index.html").read_text(encoding="utf-8")
        ziele = {"hilfe": {"varianten"} | set(re.findall(r"erklaerhilfe'\)\.href='/hilfe#([a-z]+)'", hauptseite))
                 | {f"thema_{t}" for t in groessen["themen"]}, "hilfe_admin": set()}
        for k, e in param.items():
            ziele["hilfe_admin" if e.get("seite") == "verwaltung" else "hilfe"].add(f"par_{k}")
        for name, z in ziele.items():
            for datei in (f"{name}.html", f"{name}.en.html"):
                ids = set(re.findall(r'id="([^"]+)"', (statisch / datei).read_text(encoding="utf-8")))
                with self.subTest(datei=datei):
                    self.assertEqual(sorted(x for x in z if x not in ids), [])
        for datei, seite in (("index.html", "hauptseite"), ("admin.html", "verwaltung"), ("zugaenge.js", "verwaltung")):
            text = (statisch / datei).read_text(encoding="utf-8")
            with self.subTest(datei=datei):
                for p in re.findall(r'data-hilfe="([a-z0-9_]+)"', text):
                    self.assertIn(p, param)
                    self.assertEqual(param[p].get("seite", "hauptseite"), seite, p)
                self.assertEqual(re.findall(r'data-erkl="!(ui\.help\.[a-z_]+)"', text), [])
        self.assertIn('<script src="/hilfeknopf.js"></script>', hauptseite)
        self.assertIn("s.src='/hilfeknopf.js'", (statisch / "zugaenge.js").read_text(encoding="utf-8"))   # nach der Admin-Anmeldung


class Werkzeugliste(unittest.TestCase):
    """docs/werkzeuge.md nennt jedes Skript, und jeder dort genannte Pfad existiert."""
    AUSNAHMEN = ("/tests/", "/legacy/", "/.venv/", "__init__.py", "/klimacheck_core/", "/static/",
                 "klimacheck_web/server.py", "klimacheck_web/speicher.py", "klimacheck_web/ergebnisse.py",
                 "klimacheck_web/werkzeuge.py", "klimacheck_web/version.py",   # Module ohne Aufruf
                 "/util/", "/qgis-stand-", "/_extern/",
                 "/docs/data/",                 # nicht versionierte Projektdaten; Nachvollzug in deren README
                 "/out/")                       # Arbeitsausgaben, von git ausgeschlossen (.gitignore)

    def test_vollstaendig_und_vorhanden(self):
        import re
        repo = WEB.parent
        text = (repo / "docs" / "werkzeuge.md").read_text(encoding="utf-8")
        genannt = set()
        for zeile in text.splitlines():
            if not zeile.startswith("| `"):
                continue
            erste = zeile.split("|")[1]
            pfade = re.findall(r"`([^`]+)`", erste)
            basis = None
            for p in pfade:
                if "/" in p:
                    basis = str(Path(p).parent)
                    genannt.add(p)
                elif basis:
                    genannt.add(f"{basis}/{p}")
        for p in genannt:
            self.assertTrue((repo / p).exists(), f"in werkzeuge.md genannt, fehlt: {p}")
        # nicht veröffentlichte Pfade (docs/veroeffentlichung-ausschluss.txt, etwa docs/intern/ nur auf hal2) brauchen
        # keinen Eintrag; ob dort Skripte liegen, darf das Ergebnis nicht ändern (wie pruefe_aktualitaet A5, 29.12.2026)
        privat = [z.strip() for z in (repo / "docs" / "veroeffentlichung-ausschluss.txt").read_text(encoding="utf-8")
                  .splitlines() if z.strip() and not z.startswith("#")]
        def ausgeschlossen(rel):
            return any(rel == a.rstrip("/") or (a.endswith("/") and rel.startswith(a)) for a in privat)
        skripte = {str(f.relative_to(repo)) for muster in ("*.py", "*.sh") for f in repo.rglob(muster)
                   if not any(a in "/" + str(f.relative_to(repo)) for a in self.AUSNAHMEN)
                   and not f.name.startswith("test_") and not ausgeschlossen(f.relative_to(repo).as_posix())}
        fehlt = sorted(skripte - genannt)
        self.assertEqual(fehlt, [], "Skripte ohne Eintrag in docs/werkzeuge.md")


@unittest.skipUnless(importlib.util.find_spec("fastapi"), "fastapi fehlt")
class Vergleichsgroesse(unittest.TestCase):
    """Vergleich mit einem Fall ohne Zeitmittel (Oberflächenmodus): Momentanwert statt Abbruch."""
    def test_entsprechung(self):
        from unittest import mock
        from klimacheck_web import server
        metas = {"les": {"groessen": {"utci_av": "", "utci": ""}}, "ofl": {"groessen": {"utci": "", "tsurf": ""}}}
        with mock.patch.object(server.ergebnisse, "meta", lambda job, fall: metas[fall]), \
             mock.patch.object(server.sp, "_fall", lambda f: f):
            self.assertEqual(server._entsprechung("ofl", "utci_av"), "utci")
            self.assertEqual(server._entsprechung("les", "utci_av"), "utci_av")
            self.assertIsNone(server._entsprechung("ofl", "bio_perct"))


class Parameterhilfe(unittest.TestCase):
    def test_felder_existieren_und_vollstaendig(self):
        import json, re
        d = json.loads((WEB / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))
        html = (WEB / "klimacheck_web" / "static" / "index.html").read_text(encoding="utf-8")
        ids = set(re.findall(r'id="([A-Za-z0-9_]+)"', html))
        ids |= {"af_" + k for k in re.findall(r"\['([a-z_0-9]+)','", html.split("const AFELD=", 1)[1].split(";", 1)[0])}
        ids |= set(re.findall(r'data-hilfe="([a-z0-9_]+)"', html))      # Felder aus Vorlagen (hilfeknopf.js, 29.12.2026)
        admin = (WEB / "klimacheck_web" / "static" / "admin.html").read_text(encoding="utf-8")
        admin_ids = set(re.findall(r'id="([A-Za-z0-9_]+)"', admin)) | set(re.findall(r'data-hilfe="([a-z0-9_]+)"', admin))
        # Rechenfelder stehen seit Auftrag „Ein Formular“ Teil 2 (creu 25.12.2026) nur im Fallformular
        # (fallformular.js, Schlüssel des Fallrezepts); die Erklärungen bleiben unter dem bisherigen Namen
        im_formular = {"windmin": "wind_min", "modus": "modus", "puffer": "puffer", "pufferart": "pufferart",
                       "fft_anpassung": "fft_anpassung", "kontext": "kontext", "sonnefenster": "sonne_ab",
                       "sonneab": "sonne_ab", "von": "von", "bis": "bis", "tag": "tag", "winddamp": "winddamp",
                       "transpiration": "transpiration", "weglassen": "baeume_weglassen", "ortszeittext": "ff-ortszeit",
                       "richtungfest": "richtung_fest", "bodenquelle": "boden_quelle"}
        js = (WEB / "klimacheck_web" / "static" / "fallformular.js").read_text(encoding="utf-8")
        for k, e in d["felder"].items():
            if e.get("seite") == "verwaltung":
                self.assertIn(k, admin_ids, f"parameter.json: Feld {k} fehlt in admin.html")
            elif k in im_formular and k not in ids:
                self.assertIn(im_formular[k], js, f"parameter.json: Feld {k} fehlt im Fallformular")
            else:
                self.assertIn(k, ids, f"parameter.json: Feld {k} fehlt in index.html")
            for f in ("titel", "kurz", "text", "quelle"):
                self.assertTrue(e.get(f), f"{k}: {f} leer")

    def test_feldbilder_vorhanden_und_mit_alternativtext(self):
        """Stufe 2a (creu 24.12.2026): optionale Zeichnung je Feld (parameter.json „bild“) mit Alternativtext in der
        Sprache der Oberfläche; Zuordnung wie vorgegeben."""
        import json
        from klimacheck_web import server
        d = json.loads((WEB / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))["felder"]
        soll = {"modus": "rechenarten.svg", "sonnefenster": "ablauf.svg", "sonneab": "ablauf.svg", "von": "ablauf.svg",
                "bis": "ablauf.svg", "puffer": "puffer.svg", "tag": "reihe.svg", "reihezeitbezug": "zeitbezug.svg",
                "bodenquelle": "bodenstart.svg"}
        self.assertEqual({k: e["bild"] for k, e in d.items() if e.get("bild")}, soll)
        for bild in set(soll.values()):
            self.assertTrue((WEB / "klimacheck_web" / "static" / "groessen" / bild).is_file(), bild)
        de, en = server.parameter_erklaert()["felder"], server.parameter_erklaert("en")["felder"]
        self.assertEqual(de["modus"]["bild_alt"], "Drei Rechenarten")
        self.assertEqual(en["modus"]["bild_alt"], "Three calculation modes")
        self.assertNotIn("bild_alt", de["radius"])

    def test_api_lokalisiert_titel_und_hilfe_bei_gleicher_fundstelle(self):
        from klimacheck_web import server
        de = server.parameter_erklaert()["felder"]
        en = server.parameter_erklaert("en")["felder"]
        self.assertEqual(en.keys(), de.keys())
        self.assertEqual(en["szfokus"]["titel"], "Learning objective")
        self.assertIn("projekte/<p>/eingaben/planung/", en["plan"]["text"])
        for key, feld in de.items():
            with self.subTest(feld=key):
                self.assertEqual(en[key]["quelle"], feld["quelle"])
                self.assertNotEqual(en[key]["kurz"], feld["kurz"])
                self.assertNotEqual(en[key]["text"], feld["text"])
                self.assertNotIn("text_key", en[key])

