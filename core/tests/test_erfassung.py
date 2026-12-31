"""Saubere Erfassung für alle Modelle (creu 28.12.2026): Regeln je Stamm, Dachbaum, spätere Änderungen, Fensteroptik,
Laub über und neben dem Dach, Anzeige gleich Rechnung."""
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_baum  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_core.standort import (Baum, Standort, belag_klasse, erfassung_pruefen, erfassungsbefunde,  # noqa: E402
                                      lade_katalog, lade_paket, schreibe_paket)
from klimacheck_core.szenario import anwenden  # noqa: E402

K = lade_katalog()
MIT_CSD = (palm_baum.PALM_CSD / "palm_csd" / "vegetation.py").exists()
CODE = {m["name"]: int(c) for c, m in K["materialien"].items()}


def hof(boden="rasen", dach=7.0, zelle=1.0, drehung=0.0, ny=10, nx=12):
    """Gebäude Kartenzeilen 0–3, Spalten 0–4 (Nordwesten), sonst ein Belag."""
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = dach
    bc = np.full((ny, nx), CODE[boden]); bc[geb > 0] = 0
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, zelle, geb, bc, np.full((ny, nx), 2),
                    drehung_grad=drehung)


def codes(fehler):
    return [f["code"] for f in fehler.exception.params["findings"]]


def intensiv(art="intensiv"):
    return {"typ": "dachgruen", "anteil": 0.6, "art": art, "rechteck": [1000, 2006, 1005, 2010]}


def dachbaum(**k):
    return {"typ": "baum", "x": 1003.5, "y": 2007.5, "hoehe": 4.0, "kronenansatz": 1.0, "kronenradius": 2.5,
            "dichte": "mittel", "auf_dach": True, **k}


class Belagklassen(unittest.TestCase):
    """A3: Einstufung nach pavement_type, Vegetation und Wasser offen, Merkmal am Material gewinnt."""

    def test_katalog(self):
        erwartet = {"asphalt": "dicht", "beton": "dicht", "pflaster": "dicht", "tartan": "dicht", "kunstrasen": "dicht",
                    "kies": "offen", "tennenbelag": "offen", "rasen": "offen", "wasser": "offen", "beet": "offen"}
        s = hof()
        self.assertEqual({n: belag_klasse(s, K, CODE[n]) for n in erwartet}, erwartet)

    def test_paketmaterial_merkmal_und_ohne_angabe(self):
        s = replace(hof(), materialien={"boden": {
            "101": {"name": "Parkplatzpflaster", "art": "pavement", "pavement_type": 5},
            "102": {"name": "Parkplatzpflaster", "art": "pavement", "pavement_type": 5, "stammzelle": "offen"},
            "103": {"name": "Holzdielen", "art": "pavement"},
            "104": {"name": "Hackschnitzel", "art": "pavement", "pavement_type": 12}}})
        self.assertEqual([belag_klasse(s, K, c) for c in (101, 102, 103, 104)], ["dicht", "offen", None, "offen"])


class Stamm(unittest.TestCase):
    def test_dichter_belag_abgelehnt_offen_erlaubt(self):
        neu = anwenden(hof("asphalt"), [dachbaum(auf_dach=False, x=1008.5, y=2002.5)], K)[0]
        with self.assertRaises(Meldung) as f:
            erfassung_pruefen(neu, K, hof("asphalt"))
        self.assertEqual(codes(f), ["msg.site.tree_stem_on_sealed_surface"])
        self.assertIn("zuerst die Stammzelle öffnen", str(f.exception))
        erfassung_pruefen(anwenden(hof("kies"), [dachbaum(auf_dach=False, x=1008.5, y=2002.5)], K)[0], K)

    def test_alter_verstoss_hindert_nicht(self):
        alt = replace(hof("asphalt"), baeume=[Baum(1008.5, 2002.5, 8.0, 2.0, 2.0, "mittel")])
        neu = anwenden(alt, [{"typ": "belag", "material": "rasen", "kreis": [1010.5, 2001.5, 0.4]}], K)[0]
        erfassung_pruefen(neu, K, alt)                                   # nur Rasen anderswo: kein neuer Verstoß
        with self.assertRaises(Meldung):
            erfassung_pruefen(alt, K)                                    # ohne Vorstand ist es neu

    def test_bestandsvergleich_ignoriert_nur_herkunft_aber_nicht_geaenderte_baummasse(self):
        baum = Baum(1008.5, 2002.5, 8.0, 2.0, 2.0, "mittel")
        alt = replace(hof("asphalt"), baeume=[baum])
        nur_quelle = replace(alt, baeume=[replace(baum, herkunft="Andere Quellenbeschreibung")])
        erfassung_pruefen(nur_quelle, K, alt)
        andere_hoehe = replace(alt, baeume=[replace(baum, hoehe=9.)])
        with self.assertRaises(Meldung) as f:
            erfassung_pruefen(andere_hoehe, K, alt)
        self.assertEqual(codes(f), ["msg.site.tree_stem_on_sealed_surface"])

    def test_im_gebaeude_auch_mit_bestandsposition(self):
        m = {"typ": "palm_baum", "gattung": "Default", "x": 1001.5, "y": 2008.5, "hoehe": 6.0,
             "kronendurchmesser": 3.0, "quellobjekt": {"ebene": "kataster", "kennung": "k1",
                                                       "bestandsposition": [1001.5, 2008.5]}}
        neu = anwenden(hof(), [m], K)[0]                                  # lädt weiter (Altbestand)
        with self.assertRaises(Meldung) as f:
            erfassung_pruefen(neu, K, hof())
        self.assertEqual(codes(f), ["msg.site.tree_stem_in_building"])

    def test_belag_ohne_angabe_nur_hinweis(self):
        s = replace(hof(), materialien={"boden": {"103": {"name": "Holzdielen", "art": "pavement"}}})
        s.boden_code[8, 8] = 103
        neu = anwenden(s, [dachbaum(auf_dach=False, x=1008.5, y=2001.5)], K)[0]
        self.assertEqual([h.code for h in erfassung_pruefen(neu, K, s)], ["msg.site.tree_stem_surface_unclassified"])

    def test_schreibe_paket(self):
        with tempfile.TemporaryDirectory() as t:
            alt = replace(hof("asphalt"), baeume=[Baum(1008.5, 2002.5, 8.0, 2.0, 2.0, "mittel")])
            with self.assertRaises(Meldung):
                schreibe_paket(alt, Path(t) / "neu")
            self.assertFalse((Path(t) / "neu" / "paket.json").exists())
            ok = replace(hof("rasen"), baeume=alt.baeume)
            schreibe_paket(ok, Path(t) / "p")
            s = lade_paket(Path(t) / "p")
            s.boden_code[s.boden_code > 0] = CODE["asphalt"]             # Altbestand nachträglich dicht
            with self.assertRaises(Meldung):
                schreibe_paket(s, Path(t) / "p")                          # neu gegenüber dem gespeicherten Paket


class Dachbaum(unittest.TestCase):
    """A4: nur auf intensivem Gründach, höchstens 10 m."""

    def test_ohne_gruendach_extensiv_zu_hoch(self):
        for vorher, m, code in (([], dachbaum(), "msg.site.roof_tree_needs_intensive_green_roof"),
                                ([intensiv("extensiv")], dachbaum(), "msg.site.roof_tree_needs_intensive_green_roof"),
                                ([intensiv()], dachbaum(hoehe=10.5), "msg.site.roof_tree_too_tall")):
            with self.subTest(code=code), self.assertRaises(Meldung) as f:
                erfassung_pruefen(anwenden(hof(), vorher + [m], K)[0], K, anwenden(hof(), vorher, K)[0])
            self.assertEqual(codes(f), [code])
        neu = anwenden(hof(), [intensiv(), dachbaum(hoehe=10.0)], K)[0]
        erfassung_pruefen(neu, K, hof())
        self.assertTrue(neu.baeume[-1].auf_dach)

    def test_palm_dachbaum_gespeichert(self):
        m = {"typ": "palm_baum", "gattung": "Default", "x": 1003.5, "y": 2007.5, "hoehe": 4.0,
             "kronendurchmesser": 3.0, "auf_dach": True}
        neu = anwenden(hof(), [intensiv(), m], K)[0]
        self.assertTrue(neu.pflanzen[-1]["auf_dach"])
        erfassung_pruefen(neu, K, hof())
        with self.assertRaises(Meldung):                                 # ohne Merkmal: Stamm auf dem Gebäude
            anwenden(hof(), [intensiv(), dict(m, auf_dach=False)], K)


class SpaetereAenderungen(unittest.TestCase):
    """A6."""

    def test_dichter_belag_unter_baum(self):
        s = replace(hof(), baeume=[Baum(1008.5, 2002.5, 8.0, 2.0, 2.0, "mittel")])
        alt, _ = anwenden(s, [{"typ": "belag", "material": "asphalt", "rechteck": [1006, 2000, 1012, 2005]}], K)
        self.assertEqual(int(alt.boden_code[7, 8]), CODE["asphalt"])     # gespeicherte Maßnahme ohne Merkmal: wie bisher
        neu, ber = anwenden(s, [{"typ": "belag", "material": "asphalt", "rechteck": [1006, 2000, 1012, 2005],
                                 "stammzellen": "behalten"}], K)
        self.assertEqual(int(neu.boden_code[7, 8]), CODE["rasen"])       # Stammzelle behält ihren Boden
        self.assertEqual(int(neu.boden_code[7, 9]), CODE["asphalt"])
        self.assertEqual(ber["massnahmen"][0]["stammzellen_behalten"], 1)
        erfassung_pruefen(neu, K, s)
        neu, ber = anwenden(s, [{"typ": "belag", "material": "kies", "rechteck": [1006, 2000, 1012, 2005],
                                 "stammzellen": "behalten"}], K)
        self.assertEqual(int(neu.boden_code[7, 8]), CODE["kies"])        # offener Belag: wie bisher
        self.assertNotIn("stammzellen_behalten", ber["massnahmen"][0])

    def test_neubau_abriss_und_dach_extensiv(self):
        basis = [intensiv(), dachbaum()]
        aufstock = {"typ": "gebaeude", "hoehe": 9.0, "rechteck": [1000, 2006, 1005, 2010]}
        neu = anwenden(hof(), basis + [aufstock], K)[0]
        self.assertEqual(len(neu.baeume), 1)                             # Dachbaum folgt der Dachhöhe
        self.assertTrue(np.all(neu.gruen_dach[:4, :5] == 0.6))
        self.assertTrue(np.all(neu.gruen_dach_art[:4, :5] == 1))
        self.assertTrue(neu.baeume[0].auf_dach)
        self.assertEqual(neu.baeume[0].hoehe, 4.0)                        # weiterhin relativ zum neuen Dach
        boden = dachbaum(auf_dach=False, x=1007.5, y=2007.5)
        neu = anwenden(hof(), basis + [boden, {"typ": "gebaeude", "hoehe": 5.0, "rechteck": [1007, 2007, 1008, 2008]}], K)[0]
        self.assertEqual([b.auf_dach for b in neu.baeume], [True])       # Baum am Boden entfällt wie bisher
        neu, ber = anwenden(hof(), basis + [{"typ": "abriss", "material": "rasen", "rechteck": [1003, 2007, 1004, 2008]}], K)
        self.assertEqual((neu.baeume, ber["massnahmen"][-1]["dachbaeume_entfernt"]), ([], 1))
        with self.assertRaises(Meldung) as f:
            erfassung_pruefen(anwenden(hof(), basis + [intensiv("extensiv")], K)[0], K, anwenden(hof(), basis, K)[0])
        self.assertEqual(codes(f), ["msg.site.roof_tree_needs_intensive_green_roof"])
        with self.assertRaises(Meldung):
            erfassung_pruefen(anwenden(hof(), basis + [dict(intensiv(), anteil=0.0)], K)[0], K,
                              anwenden(hof(), basis, K)[0])


class Fensteroptik(unittest.TestCase):
    """A7: dieselbe Prüfung wie B20 bei Zuweisung eines Wandaufbaus oder geändertem Gebäudetyp."""

    def standort(self, typ, **wand):
        s = hof()
        w = {"schichten": [{"dicke": 0.1, "lambda": 0.8, "rho_c": 1.5e6}] * 4, "albedo": 0.43, "emissivity": 0.9,
             "fenster": 0.2, **wand}
        return replace(s, materialien={"gebaeude": {"1": w}}, wand_code=np.where(s.gebaeude_hoehe > 0, 1, 0),
                       gebaeude_typ=np.where(s.gebaeude_hoehe > 0, typ, 0))

    def test_typ_ohne_durchlass(self):
        with self.assertRaises(Meldung) as f:
            erfassung_pruefen(self.standort(5), K, hof())
        self.assertEqual(set(codes(f)), {"msg.case_build.window_optics_invalid"})
        erfassung_pruefen(self.standort(3), K, hof())                    # 0,43 + 0,57 = 1,00
        with self.assertRaises(Meldung):
            erfassung_pruefen(self.standort(3, transmissivitaet=0.6), K, hof())
        erfassung_pruefen(self.standort(3, transmissivitaet=0.6, fenster_palm_vorgabe=True), K, hof())


class SchmaleKrone(unittest.TestCase):
    def test_blattflaeche_bei_grober_schichtung(self):
        from klimacheck_core.vegetation import lad_bad_feld
        from klimacheck_core.palm_treiber import pids_felder
        for dach in (False, True):
            x = 1004.5 if dach else 1005.5
            s = anwenden(hof(), [intensiv(), dachbaum(x=x, hoehe=3.5, kronenansatz=3.,
                                                       kronenradius=0.5, auf_dach=dach)], K)[0]
            for dz in (1., 0.5):
                with self.subTest(dach=dach, dz=dz):
                    _, lad, _, bericht = lad_bad_feld(s, K, dz)
                    treiber = pids_felder(s, K, dz=dz)["felder"]["lad"][:, ::-1]
                    # Auf der Stammachse ist die Sehne 0,5 m lang. Nachbarzentren liegen außerhalb.
                    self.assertAlmostEqual(float(np.maximum(treiber, 0).sum() * dz),
                                           K["kronendichte_lad_m2_m3"]["mittel"] * 0.5)
                    self.assertEqual(np.flatnonzero(treiber[:, 2, int(x - 1000)] > 0).tolist(),
                                     [4 if dz == 1. else 7])
                    self.assertEqual((lad > 0).any(axis=0).sum(), 1)
                    self.assertTrue(bericht["baeume"][0])

    def test_dachkante_keine_kronenzellen_im_gebaeude(self):
        from klimacheck_core.palm_treiber import pids_felder
        for dach in (False, True):
            s = anwenden(hof(), [intensiv(), dachbaum(x=1004.5 if dach else 1005.5, hoehe=3.5,
                         kronenansatz=3., kronenradius=2., auf_dach=dach)], K)[0]
            feld = pids_felder(s, K, dz=1.)["felder"]["lad"][:, ::-1]
            self.assertTrue(feld[4, 2, 4 if dach else 5] > 0)
            if dach:
                self.assertTrue(feld[11, 2, 5] > 0)
            else:
                self.assertFalse((feld[:, 2, 4] > 0).any())


@unittest.skipUnless(MIT_CSD, "palm_csd fehlt (KC_PALM_CSD)")
class LaubUndAnzeige(unittest.TestCase):
    """A8, A10: Dachbaum 4 m auf 7 m Dach; Anzeige (lad_bad_feld) gleich Treiber (pids_felder)."""

    def schichten(self, s):
        from klimacheck_core.palm_treiber import FILL_F, pids_felder
        lad = pids_felder(s, K)["felder"]["lad"]
        lad = np.where(lad == FILL_F, 0.0, lad)[:, ::-1, :]                 # PALM-Zeilen -> Kartenzeilen
        geb = s.gebaeude_hoehe > 0
        ueber = {int(k) for k in np.flatnonzero((lad[:, geb] > 0).any(axis=1))}
        neben = {int(k) for k in np.flatnonzero((lad[:, ~geb] > 0).any(axis=1))}
        return ueber, neben

    def test_dachbaum_4_m_auf_7_m(self):
        for m in (dachbaum(kronenansatz=0.0, kronenradius=2.6, x=1004.5),
                  {"typ": "palm_baum", "gattung": "Default", "x": 1004.5, "y": 2007.5, "hoehe": 4.0,
                   "kronendurchmesser": 5.0, "auf_dach": True}):
            with self.subTest(typ=m["typ"]):
                s = anwenden(hof(), [intensiv(), m], K)[0]
                ueber, neben = self.schichten(s)
                self.assertTrue(ueber and neben)
                self.assertLessEqual(ueber, {1, 2, 3, 4})
                self.assertLessEqual(neben, {8, 9, 10, 11})

    def test_anzeige_gleich_rechnung(self):
        from klimacheck_core.palm_treiber import FILL_F, pids_felder
        from klimacheck_core.vegetation import lad_bad_feld
        for zelle, drehung in ((1.0, 0.0), (2.0, 0.0), (1.0, 30.0)):
            with self.subTest(zelle=zelle, drehung=drehung):
                s = hof(zelle=zelle, drehung=drehung, ny=14, nx=16)
                x0, y0 = 1000.0, 2000.0
                mm = [{"typ": "belag", "material": "rasen", "kreis": [x0 + 1, y0 + 1, 0.1]}]
                s = replace(s, baeume=[Baum(x0 + 6.3 * zelle, y0 + 9.7 * zelle, 9.0, 2.0, 3.1 * zelle, "dicht")],
                            pflanzen=[{"gattung": "Default", "x": x0 + 10.2 * zelle, "y": y0 + 4.4 * zelle,
                                       "hoehe": 8.0, "kronendurchmesser": 5.0 * zelle, "herkunft": "test"}])
                s = anwenden(s, mm, K)[0]
                _, lad, bad, _ = lad_bad_feld(s, K, s.zelle)
                anzeige = ((lad > 0) | (bad > 0)).any(axis=0)
                f = pids_felder(s, K, dz=s.zelle)["felder"]
                rechnung = (np.where(f["lad"] == FILL_F, 0, f["lad"]) > 0).any(axis=0)[::-1, :]
                if "bad" in f:
                    rechnung |= (np.where(f["bad"] == FILL_F, 0, f["bad"]) > 0).any(axis=0)[::-1, :]
                self.assertTrue(anzeige.any())
                np.testing.assert_array_equal(anzeige, rechnung)
                self.assertTrue(anzeige[s.gebaeude_hoehe > 0].sum() < (s.gebaeude_hoehe > 0).sum())


if __name__ == "__main__":
    unittest.main()
