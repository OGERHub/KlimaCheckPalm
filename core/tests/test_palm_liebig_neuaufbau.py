"""Neuaufbau PALM Liebig mit einem künstlichen Projekt; keine produktiven Daten, keine externen Quellen."""
from contextlib import redirect_stdout
import csv
from datetime import datetime, timedelta, timezone
import io
import json
from pathlib import Path
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "scripts"), str(REPO / "core"), str(REPO / "web")]
import palm_liebig_neuaufbau as n  # noqa: E402
from klimacheck_core.standort import Standort, lade_paket, schreibe_paket  # noqa: E402
from klimacheck_web import besuche, loeschlauf, mitgliedschaft, profile, sicherungen, zugaenge  # noqa: E402
import zugaenge_nutzervorlage  # noqa: E402

NY, NX = 20, 12


def rechteck(x0, y0, x1, y1):
    return [[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]


def baum(kennung, x, y, h):
    return {"typ": "palm_baum", "gattung": "Tilia", "x": x, "y": y, "hoehe": h, "kronendurchmesser": h / 2,
            "stammdurchmesser": 0.3, "lai": 3.0, "form": 1, "herkunft": "synthetisch",
            "quellobjekt": {"ebene": "synthetisch", "kennung": kennung, "quelle": "synthetisch"}}


def kuenstliche_hecken(daten, s0):
    """Ersatz für hecken() im Planlauf: Maske und Höhe aus dem Paket wie dort, neue Dichte = halbe alte."""
    h = s0.veg_typ == 2
    hoehe = np.where(h, s0.veg_hoehe, 0.0)
    neu = np.where(h, s0.veg_lad / 2, 0.0)
    ber = [{"hoehe_m": float(x), "zellen": int((h & (hoehe == x)).sum()), "ausserhalb_messbereich": 1}
           for x in sorted(set(hoehe[h].tolist()))]
    raster = Path(daten) / "projekte" / n.IST / "paket" / "veg_typ.tif"
    return {"maske": h, "lad_alt": np.where(h, s0.veg_lad, 0.0), "lad_neu": neu, "hoehe": hoehe,
            "bericht_neu": ber, "lai_alt": np.where(h, s0.veg_lad, 0.0) * hoehe, "lai_neu": neu * hoehe,
            "quellen": {str(raster): n.sha(raster)}}


def kuenstlicher_static(szene, ordner, referenz, katalog):
    ordner.mkdir(parents=True, exist_ok=True)
    for name in ("ist_domain.nc", "ist_static"):
        (ordner / name).write_bytes(json.dumps(len(szene.pflanzen)).encode())
    np.save(ordner / "ist_kern.npy", np.ones(szene.form, bool))
    return {"domain_sha256": n.sha(ordner / "ist_domain.nc"), "static_sha256": n.sha(ordner / "ist_static"),
            "baeume": len(szene.pflanzen), "zellen": referenz["puffer_zellen"]}


class Hecken(unittest.TestCase):
    """klimacheck_core.hecken (Projektleiter 22.12.2026): Pocock-LAI aus der Materialdatenbank, Breite aus dem Paket."""

    def test_pocock_lai_bereichsrand(self):
        from klimacheck_core import hecken, materialbestand
        k = materialbestand.regel("pocock_lai")["klassen"]["hecke_neu"]
        self.assertEqual(hecken.pocock_klassen()["hecke_neu"], k)                  # Zahlen nur aus der Datenbank
        a, b, (unten, oben) = k["a"], k["b"], k["bereich"]
        lai, drin = hecken.pocock_lai("hecke_neu", 1.0, 2.0)                       # s = 2 m: im Bereich
        self.assertEqual(drin, True)
        self.assertAlmostEqual(lai, a + b * 2.0)
        lai, drin = hecken.pocock_lai("hecke_neu", 4.0, 2.0)                       # s = 5 m > oben: Rand
        self.assertEqual((drin, lai), (False, a + b * oben))
        lai, drin = hecken.pocock_lai("hecke_neu", 0.5, 0.5)                       # s = 0,75 m < unten: Rand
        self.assertEqual((drin, lai), (False, a + b * unten))
        lai, drin = hecken.pocock_lai("hecke_neu", oben - 1.0, 2.0)                # genau am Rand: noch im Bereich
        self.assertEqual((drin, lai), (True, a + b * oben))
        with self.assertRaises(ValueError):
            hecken.pocock_lai("hecke_neu", 1.0)

    def test_heckenbreite_zwei_anstossende_hecken_verschiedener_hoehe(self):
        from klimacheck_core import hecken
        # Zeile 1: Hecke 1 m in Spalten 0–3, direkt daneben Hecke 2 m in Spalten 4–5; jeweils eine Zelle breit
        m = np.zeros((3, 6), bool)
        m[1, :] = True
        h = np.where(m, 1.0, 0.0)
        h[1, 4:] = 2.0
        b = hecken.heckenbreite(m, h, 1.0)
        self.assertEqual(b[1].tolist(), [1.0] * 6)                                  # kürzerer Lauf: quer, 1 Zelle
        m2 = np.zeros((4, 6), bool)
        m2[0:2, 0:6] = True                                                         # zwei Zeilen hoch
        h2 = np.where(m2, 1.0, 0.0)
        h2[0:2, 4:6] = 2.0                                                          # rechts 2 × 2 Zellen 2 m hoch
        b2 = hecken.heckenbreite(m2, h2, 0.5)
        self.assertEqual(b2[0, :4].tolist(), [1.0] * 4)                             # min(4, 2) Zellen · 0,5 m
        self.assertEqual(b2[0, 4:].tolist(), [1.0, 1.0])                            # eigener Lauf: min(2, 2) · 0,5
        self.assertEqual(float(b2[2:].sum()), 0.0)
        gleich = hecken.heckenbreite(m2, np.where(m2, 1.0, 0.0), 0.5)               # gleiche Höhe: ein Lauf
        self.assertEqual(gleich[0, 4], 1.0)                                         # min(6, 2) · 0,5
        lad, ber = hecken.hecken_lad(m2, h2, 0.5)
        self.assertEqual([(x["hoehe_m"], x["zellen"]) for x in ber], [(1.0, 8), (2.0, 4)])
        lai1 = hecken.pocock_lai("hecke_neu", 1.0, 1.0)[0]
        self.assertTrue(np.allclose(lad[0:2, 0:4], max(lai1, 0) / 1.0))
        self.assertTrue(np.allclose(lad[0:2, 4:6], max(hecken.pocock_lai("hecke_neu", 2.0, 1.0)[0], 0) / 2.0))

    def test_hecken_des_skripts_aus_dem_paket(self):
        """hecken() liest Maske, Höhe und LAD des Pakets und die Materialdatenbank; keine weiteren Quellen."""
        from klimacheck_core import hecken, materialbestand
        with tempfile.TemporaryDirectory() as t:
            daten = Path(t)
            vt = np.zeros((NY, NX), np.uint8); vt[2, 1:6] = 2; vt[8:10, 3] = 2
            vh = np.where(vt == 2, 1.0, 0.0); vh[8:10, 3] = 2.0
            s = Standort("x", 50., 7., 25832, 1000., 2000., 1., np.zeros((NY, NX)), np.ones((NY, NX), int),
                         np.ones((NY, NX), int), veg_typ=vt, veg_hoehe=vh, veg_lad=np.where(vt == 2, 3.0, 0.0))
            schreibe_paket(s, daten / "projekte" / n.IST / "paket")
            s0 = lade_paket(daten / "projekte" / n.IST / "paket")
            hk = n.hecken(daten, s0)
            lad, ber = hecken.hecken_lad(vt == 2, vh, 1.0)
            self.assertTrue(np.allclose(hk["lad_neu"], lad))
            self.assertTrue(np.allclose(hk["lai_alt"][vt == 2], 3.0 * vh[vt == 2]))
            self.assertEqual(hk["bericht_neu"], ber)
            self.assertEqual(sorted(Path(q).name for q in hk["quellen"]),
                             sorted(["materialdatenbank.json", "veg_hoehe_m.tif", "veg_lad.tif", "veg_typ.tif"]))
            self.assertEqual(hk["quellen"][str(materialbestand.OFFEN)], n.sha(materialbestand.OFFEN))


class Neuaufbau(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.r = Path(t.name)
        self.daten = self.r / "daten"
        self.projekte = self.daten / "projekte"
        erwartet = {"sym_belag": 2, "sym_abriss": 1, "r_belag": 2, "r_baeume": 2, "bestand": 3, "hecken": 10,
                    "kleinst": [1], "ohne_vorschlag": [3]}
        for p in (patch.dict(n.ERWARTET, erwartet), patch.dict(n.R2_ZU_R1, {"a": "b", "b": "a"}, clear=True),
                  patch.dict(n.ANNAHMEN, {3: "Picea"}, clear=True), patch.object(n, "BEET_FIDS", (2, 3)),
                  patch.object(n, "LEHM", "katalog:12"), patch.object(n, "hecken", kuenstliche_hecken),
                  patch.object(n, "static_bauen", kuenstlicher_static),
                  patch.object(n, "baumvorgaben", lambda g, tid: (0.35 if g == "Default" else 0.8, 2.5, 3 if g == "Picea"
                               else 1, {"stammdurchmesser": "tree_defaults", "lai": "tree_defaults", "form": "tree_defaults",
                                        "tree_id": tid or 0})),
                  patch.object(n, "generator_quellen", lambda: {"pfad": "synthetisch",
                                                                "palm_csd/data/tree_defaults.csv": "0" * 64})):
            p.start()
            self.addCleanup(p.stop)
        self.projekt_anlegen()
        self.csv = self.r / n.CSV_NAME
        with self.csv.open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["FID", "Baumbezeichnung", "Gattung_Kartierung", "Hoehe_Soll_m", "Kronendurchmesser_Soll_m",
                        "PALM_Gattung_Vorschlag", "PALM_Tree_ID_Vorschlag"])
            w.writerows([[1, "Ahorn", "Acer", "8,0", "6,0", "Acer", 2], [2, "Buchs", "Buxus", "3", "2", "Buxus", 12],
                         [3, "Nadelbaum", "", "9", "4", "", ""]])
        # Betrieb: altes Format (profil/palm_experte); 0.2: schon nutzervorlage
        self.zugang = self.r / "konfig/benutzer_profile.json"
        self.zugang02 = self.r / "konfig/benutzer_profile.entwicklung-0.2.json"
        self.zugang.parent.mkdir()
        uid = "a" * 32
        d = mitgliedschaft.leer2()                                     # Modell 2: wie Betrieb und 0.2 damals
        d["zugaenge"]["lehrer"] = {"id": uid, "login": "lehrer", "passwort": "pbkdf2$synthetisch", "profil": "wissenschaft",
                                   "bereich": mitgliedschaft.HAUPT2, "beobachter": False, "aktiv": True, "alias": "lehrer",
                                   "palm_experte": True, "sitzungsrevision": 1}
        d["projekte"] = {"palm_liebig_r_1": {"eigentuemer": uid, "bereich": mitgliedschaft.HAUPT2, "freigabe": "keine"},
                         "palm_liebig_r_2": {"eigentuemer": uid, "bereich": mitgliedschaft.HAUPT2, "freigabe": "keine"},
                         "anderes": {"eigentuemer": uid, "bereich": mitgliedschaft.HAUPT2, "freigabe": "keine"}}
        d["szenarioeigentum"] = {"palm_liebig_r_1/r_1_ist": uid, "palm_liebig_r_2/r_2_ist": uid,
                                 "palm_liebig_ist/ist_v1": uid, "anderes/x": uid}
        self.zugang.write_text(json.dumps(d, indent=1))
        d02, _ = mitgliedschaft.nutzervorlage_migrieren(d)
        self.zugang02.write_text(json.dumps(d02, indent=1))
        self.profile = self.r / "konfig/unterrichtsprofile.json"
        self.profile.write_bytes(profile.VORLAGE.read_bytes())
        self.original = self.bestand()

    def bestand(self):
        return {str(p.relative_to(self.r)): p.read_bytes() for p in self.r.rglob("*") if p.is_file()}

    def schreibe(self, p, d):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(n.json_bytes(d))

    def projekt_anlegen(self):
        geb = np.zeros((NY, NX))
        geb[0:4, 0:4] = 10
        boden = np.where(geb > 0, 0, 4)
        boden[NY - 1 - 10, 5] = 3                 # Stammzelle von fid 1 offen (Rasen), Erfassungsregel A3 (28.12.2026)
        veg_typ = np.zeros((NY, NX), int)
        veg_typ[5:15, 11] = 2
        veg_hoehe = np.where(veg_typ == 2, np.where(np.arange(NY)[:, None] < 10, 2.0, 1.0), 0.0)
        s = Standort("synthetisch", 50., 7., 25832, 1000., 2000., 1., geb, boden, np.ones((NY, NX), int),
                     gelaende=np.zeros((NY, NX)), veg_typ=veg_typ, veg_hoehe=veg_hoehe,
                     veg_lad=np.where(veg_typ == 2, 4.0, 0.0),
                     pflanzen=[dict(gattung="Default", x=x, y=y, hoehe=5., kronendurchmesser=3.,
                                    stammdurchmesser=.2, lai=2., form=1, herkunft="alt",
                                    quellobjekt={"ebene": "alt", "kennung": str(f), "fid": f})
                               for f, (x, y) in {1: (1005.5, 2010.5), 2: (1006.5, 2003.5), 3: (1009.5, 2016.5)}.items()])
        ist = self.projekte / n.IST
        with patch("klimacheck_core.standort.erfassung_pruefen", return_value=[]):   # Altbestand vor 28.12.2026
            schreibe_paket(s, ist / "paket")
        self.schreibe(ist / "projekt.json", {"titel": "Palm_Liebig IST", "varianten": list(n.ALTE_VARIANTEN)})
        self.schreibe(ist / "eingaben/referenzgitter.json", {"h_max_m": 10.0, "gitter": {"dz": 1},
                      "puffer_zellen": {"nord": 1}, "puffer_m": {}, "richtung_modell_grad": 0, "origin_utc": "x",
                      "zellen": [NX, NY, 20]})
        (ist / "eingaben/quelle.pdf").write_bytes(b"pdf")
        (ist / "HERKUNFT.md").write_text("R_1/R_2 falscher Satz\n")
        for v in n.ALTE_VARIANTEN:
            self.schreibe(ist / f"varianten/{v}.json", {"name": v, "massnahmen": []})
        self.schreibe(ist / "varianten/.verlauf/ist_v1/alt.json", {"massnahmen": []})
        self.schreibe(ist / "varianten/ist_sym_v1.json", {"name": "ist_sym_v1", "massnahmen": [
            {"typ": "abriss", "material": "katalog:4", "polygon": rechteck(1000, 2018, 1002, 2020)},
            {"typ": "belag", "material": "katalog:12", "polygon": rechteck(1010, 2005, 1012, 2015)},
            {"typ": "belag", "material": "katalog:3", "polygon": rechteck(1004, 2008, 1006, 2010)}]})
        for v, baeume in (("r_1", [baum("a", 1006.5, 2012.5, 6.), baum("b", 1006.5, 2006.5, 7.)]),
                          ("r_2", [baum("b", 1006.6, 2012.5, 8.), baum("a", 1006.5, 2006.4, 9.)])):
            self.schreibe(ist / f"varianten/{v}.json", {"name": v, "massnahmen": [
                {"typ": "belag", "material": "granit_fahrbahn", "polygon": rechteck(1005, 2000, 1008, 2020)},
                {"typ": "belag", "material": "rasen", "polygon": rechteck(1008.6, 2001.6, 1008.8, 2001.8)}, *baeume]})
        for pid in n.QUELLPROJEKTE:
            with patch("klimacheck_core.standort.erfassung_pruefen", return_value=[]):   # Altbestand vor 28.12.2026
                schreibe_paket(s, self.projekte / pid / "paket")

    def trockenlauf(self, plan):
        out = io.StringIO()
        with redirect_stdout(out):
            code = n.main(["--daten", str(self.daten), "--csv", str(self.csv), "--zugangsdatei", str(self.zugang),
                           "--zugangsdatei", str(self.zugang02), "--plan", str(plan)])
        self.assertEqual(code, 0)
        return json.loads((plan / "plan.json").read_text())

    def test_trockenlauf_liest_nur_und_baut_das_neue_projekt(self):
        plan = self.trockenlauf(self.r / "plan")
        jetzt = self.bestand()
        self.assertEqual({k: v for k, v in jetzt.items() if not k.startswith("plan/")}, self.original)
        neu = self.r / "plan/arbeit" / n.IST
        s = lade_paket(neu / "paket")
        katalog = n.lade_katalog()
        beet = int(next(c for c, m in katalog["materialien"].items() if m["name"] == "beet"))
        self.assertEqual(int(s.boden_code[16, 6]), beet)          # Stammzelle fid 2
        self.assertEqual(int(s.boden_code[3, 9]), beet)           # Stammzelle fid 3
        self.assertEqual(int(s.gebaeude_hoehe[0, 0]), 0)         # Abriss
        self.assertEqual(int(s.boden_code[10, 11]), 12)           # Lehm aus ist_sym_v1
        b = {p["quellobjekt"]["fid"]: p for p in s.pflanzen}
        self.assertEqual((b[1]["gattung"], b[1]["hoehe"], b[1]["kronendurchmesser"], b[1]["stammdurchmesser"]),
                         ("Acer", 8.0, 6.0, 0.8))
        self.assertEqual((b[3]["gattung"], b[3]["stammdurchmesser"]), ("Picea", 0.8))
        self.assertTrue(all("lai" not in x and "form" not in x and x["quellobjekt"]["massfelder"] ==
                            ["hoehe", "kronendurchmesser"] for x in s.pflanzen))       # Herkunft je Feld richtig
        self.assertTrue(np.allclose(s.veg_lad[s.veg_typ == 2], 2.0) and not s.veg_lad[s.veg_typ != 2].any())
        self.assertEqual(plan["hecken"]["lehm_mit_hecke"], 10)
        self.assertEqual([z["zellen"] for z in plan["hecken"]["je_hoehe"]], [5, 5])
        v27 = json.loads((neu / "varianten/liebig_2027.json").read_text())
        v47 = json.loads((neu / "varianten/liebig_2047.json").read_text())
        self.assertEqual(v27["neuaufbau"]["wirkungslos"], [1])
        from klimacheck_core import szenario as sz
        szene, _ = sz.anwenden(s, v27["massnahmen"], katalog)
        self.assertEqual((int(szene.boden_code[16, 6]), int(szene.boden_code[10, 6])), (beet, 16))   # Beet gewinnt
        tr = lambda v: [(m["x"], m["y"], m["hoehe"]) for m in v["massnahmen"] if m["typ"] == "palm_baum"]
        self.assertEqual(tr(v27), [(1006.5, 2012.5, 6.0), (1006.5, 2006.5, 7.0)])
        self.assertEqual(tr(v47), [(1006.5, 2012.5, 8.0), (1006.5, 2006.5, 9.0)])
        self.assertEqual([m for m in v27["massnahmen"] if m["typ"] != "palm_baum"],
                         [m for m in v47["massnahmen"] if m["typ"] != "palm_baum"])
        herkunft = (neu / "HERKUNFT.md").read_text()
        self.assertNotIn("R_1/R_2 falscher Satz", herkunft)
        for wort in (n.CSV_NAME, "ist_sym_v1", "r_1", "r_2", "tree_defaults.csv", "Pocock", n.SKIZZE):
            self.assertIn(wort, herkunft)
        self.assertEqual(json.loads((neu / "projekt.json").read_text()),
                         {"titel": "Liebig_ist", "varianten": ["liebig_2027", "liebig_2047"]})
        skizze = sorted(p.name for p in (self.r / "plan/veraenderungsskizze").iterdir())
        self.assertEqual(skizze, ["a_boden.svg", "aenderungen.csv", "aenderungen.md", "b_hecken.svg", "c_baeume.svg",
                                  "d_liebig_2027.svg", "e_liebig_2047.svg", "kopf.json"])
        l = plan["loeschliste"]
        self.assertIn("varianten/.verlauf/ist_v1/alt.json", l["ist_dateien_ersetzt_oder_entfernt"])
        self.assertEqual(sorted(l["projekte_entfernen"]), list(n.QUELLPROJEKTE))
        self.assertEqual(l["zugangsdateien"][0]["entfernen"], [["projekte", "palm_liebig_r_1"], ["projekte", "palm_liebig_r_2"],
                         ["szenarioeigentum", "palm_liebig_ist/ist_v1"], ["szenarioeigentum", "palm_liebig_r_1/r_1_ist"],
                         ["szenarioeigentum", "palm_liebig_r_2/r_2_ist"]])

    def test_trockenlauf_ist_reproduzierbar(self):
        a = n.planen(self.daten, self.csv, [self.zugang, self.zugang02], self.r / "a", "2026-12-14T00:00:00+00:00")
        b = n.planen(self.daten, self.csv, [self.zugang, self.zugang02], self.r / "b", "2026-12-14T00:00:00+00:00")
        self.assertEqual(a["freigabe_sha256"], b["freigabe_sha256"])
        for p in n.dateien(self.r / "a"):
            self.assertEqual(p.read_bytes(), (self.r / "b" / p.relative_to(self.r / "a")).read_bytes(), p)

    def test_ausfuehren_ohne_passende_freigabe_aendert_nichts(self):
        self.trockenlauf(self.r / "plan")
        with redirect_stdout(io.StringIO()), patch("sys.stderr", io.StringIO()):
            self.assertEqual(n.main(["--daten", str(self.daten), "--csv", str(self.csv), "--zugangsdatei",
                                     str(self.zugang), "--plan", str(self.r / "plan"), "--ausfuehren",
                                     "--freigabe", "0" * 64]), 1)
        self.assertEqual({k: v for k, v in self.bestand().items() if not k.startswith("plan/")}, self.original)

    def test_veraenderung_nach_dem_trockenlauf_stoppt(self):
        plan = self.trockenlauf(self.r / "plan")
        self.schreibe(self.projekte / n.IST / "varianten/gehweg.json", {"name": "gehweg", "massnahmen": [], "neu": 1})
        with self.assertRaises(n.Abbruch):
            n.ausfuehren(self.daten, self.csv, [self.zugang, self.zugang02], self.r / "plan", plan["freigabe_sha256"])
        self.assertFalse((self.daten / ".sicherung").exists())
        self.assertTrue((self.projekte / "palm_liebig_r_1").exists())

    def test_veraenderter_streicheintrag_stoppt_vor_jedem_schreiben(self):
        plan = self.trockenlauf(self.r / "plan")
        d = json.loads(self.zugang.read_text())
        d["projekte"]["palm_liebig_r_1"]["freigabe"] = "bereich"
        self.zugang.write_text(json.dumps(d, indent=1))
        vorher = {k: v for k, v in self.bestand().items() if not k.startswith("plan/")}
        with self.assertRaises(n.Abbruch):
            n.ausfuehren(self.daten, self.csv, [self.zugang, self.zugang02], self.r / "plan", plan["freigabe_sha256"])
        self.assertEqual({k: v for k, v in self.bestand().items() if not k.startswith("plan/")}, vorher)

    def test_ausfuehrung_sichert_tauscht_und_streicht_zugangseintraege(self):
        plan = self.trockenlauf(self.r / "plan")
        d = json.loads(self.zugang.read_text())                        # Betrieb läuft weiter: andere Felder ändern sich
        d["zugaenge"]["lehrer"]["sitzungsrevision"] = 2
        d["laufordnung"]["anderes/lauf"] = 1
        self.zugang.write_text(json.dumps(d, indent=1))
        alt_betrieb = d
        erg = n.ausfuehren(self.daten, self.csv, [self.zugang, self.zugang02], self.r / "plan", plan["freigabe_sha256"])
        # Zugangsdateien: eine Sicherung im normalen Sicherungsort (30 Tage), nicht in .sicherung
        [zs] = erg["zugangssicherungen"]                       # beide Dateien in einer Sicherung
        self.assertEqual(Path(zs).parent, self.zugang.parent / "sicherungen")
        self.assertEqual(sorted(x.name for x in Path(zs).iterdir()), ["SHA256SUMS", self.zugang02.name, self.zugang.name])
        self.assertEqual((Path(zs) / self.zugang.name).read_bytes(), json.dumps(alt_betrieb, indent=1).encode())
        ist = self.projekte / n.IST
        self.assertEqual(json.loads((ist / "projekt.json").read_text())["titel"], "Liebig_ist")
        self.assertEqual(sorted(p.name for p in (ist / "varianten").iterdir()), ["liebig_2027.json", "liebig_2047.json"])
        self.assertEqual(sorted(p.name for p in self.projekte.iterdir()), [n.IST])
        for p in n.dateien(self.r / "plan/arbeit" / n.IST / n.SKIZZE):
            self.assertEqual(p.read_bytes(), (ist / n.SKIZZE / p.name).read_bytes())
        for z in (self.zugang, self.zugang02):
            d = json.loads(z.read_text())
            self.assertEqual(sorted(d["projekte"]), ["anderes"])
            self.assertEqual(sorted(d["szenarioeigentum"]), ["anderes/x"])
        d = json.loads(self.zugang.read_text())
        self.assertEqual((d["zugaenge"]["lehrer"]["sitzungsrevision"], d["laufordnung"]), (2, {"anderes/lauf": 1}))
        self.assertEqual(d["zugaenge"]["lehrer"]["profil"], "wissenschaft")          # Format nicht angetastet
        # Die anschließende Umstellung auf nutzervorlage gelingt mit der geänderten Betriebsdatei
        with redirect_stdout(io.StringIO()):
            self.assertEqual(zugaenge_nutzervorlage.main(["vergleichen", "--alt", str(self.zugang), "--profile",
                                                          str(self.profile)]), 0)
            self.assertEqual(zugaenge_nutzervorlage.main(["migrieren", "--alt", str(self.zugang), "--neu",
                                                          str(self.r / "migriert.json"), "--profile", str(self.profile)]), 0)
        m = json.loads((self.r / "migriert.json").read_text())
        self.assertEqual((m["zugaenge"]["lehrer"]["nutzervorlage"], sorted(m["projekte"])), ("wissenschaft", ["anderes"]))
        self.assertEqual(m["zugaenge"]["lehrer"]["abweichungen"], {"rechte": {"palm_bearbeiten": True}})
        # Sicherung: alle Originaldateien im tar, SHA-256 je Datei, Skizze und Löschliste daneben
        ordner = Path(erg["sicherung"]["ordner"])
        self.assertEqual(ordner.parent, self.daten / ".sicherung")
        self.assertTrue(ordner.name.startswith("liebig-neuaufbau-"))
        summen = dict(reversed(z.split("  ", 1)) for z in (ordner / "SHA256SUMS").read_text().splitlines())
        with tarfile.open(ordner / "projekte.tar") as tar:
            inhalt = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
        original = {k.removeprefix("daten/"): v for k, v in self.original.items() if k.startswith("daten/projekte/")}
        self.assertEqual(inhalt, original)
        self.assertEqual(summen, {k: n.sha_bytes(v) for k, v in inhalt.items()})
        for p in n.dateien(ist / n.SKIZZE):
            self.assertEqual(p.read_bytes(), (ordner / "veraenderungsskizze" / p.name).read_bytes())
        self.assertEqual(n.sha(ordner / "loeschliste.json"), plan["freigabe_sha256"])
        self.assertEqual(ordner.stat().st_mode & 0o777, 0o700)
        # Weder Löschlauf noch Aufräumen der Sicherungsorte greifen dort, auch nach einem Jahr
        vorher = {p: p.read_bytes() for p in n.dateien(ordner)}
        spaeter = datetime.now(timezone.utc) + timedelta(days=365)
        orte = sicherungen.orte([self.zugang, self.daten / "web.jsonl", self.daten / "zugriff.jsonl"])
        self.assertNotIn(self.daten / ".sicherung", orte)
        historie = self.r / "konfig/benutzer_history.json"
        historie.write_text(json.dumps({"version": 1, "besuche": []}))
        with patch("sys.stderr", io.StringIO()):
            loeschlauf.ausfuehren(protokoll=self.daten / "web.jsonl", besuche_speicher=besuche.Besuche(),
                                  besuche_datei=historie, zugriffsprotokoll=None, sicherungsorte=orte,
                                  schreiben=lambda *a, **k: None, jetzt=spaeter.timestamp())
        loeschlauf.STATUS.clear()
        for o in orte:
            sicherungen.aufraeumen(o, jetzt=spaeter.timestamp())
        self.assertEqual({p: p.read_bytes() for p in n.dateien(ordner)}, vorher)
        self.assertFalse(Path(zs).exists())                    # Zugangssicherung: normale Frist von 30 Tagen


if __name__ == "__main__":
    unittest.main()
