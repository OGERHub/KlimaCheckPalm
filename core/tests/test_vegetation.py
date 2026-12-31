"""Vegetationsstufen und Adapter auf PALM-LAD. Stufe 1/2 nur numpy; Stufe 3 braucht palm_csd
(PALM-Installation, KC_PALM_CSD) mit scipy und pydantic, sonst übersprungen."""
import sys
import unittest
from dataclasses import replace
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_baum, szenario  # noqa: E402
from klimacheck_core.domain import h_max, mit_puffer  # noqa: E402
from klimacheck_core.palm_treiber import pids_felder  # noqa: E402
from klimacheck_core.standort import Baum, Standort, lade_katalog, pruefe  # noqa: E402
from klimacheck_core.vegetation import lad_bad_feld, lad_feld  # noqa: E402

KAT = lade_katalog()
PALM = palm_baum.verfuegbar()


def hof():
    ny, nx = 40, 50
    geb = np.zeros((ny, nx)); geb[0:4, 0:5] = 9.0
    boden = np.full((ny, nx), 6); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, geb, boden, her, [])


class Stufen(unittest.TestCase):
    def test_zellvegetation_und_parameterbaum_haben_nur_blattflaechen(self):
        s = hof()
        s.veg_typ = np.zeros(s.form, int)
        s.veg_hoehe = np.zeros(s.form)
        s.veg_lad = np.zeros(s.form)
        s.veg_typ[10, 10], s.veg_hoehe[10, 10] = 1, 10.0
        s.veg_typ[12, 12], s.veg_hoehe[12, 12] = 2, 4.0
        s.veg_typ[14, 14], s.veg_hoehe[14, 14], s.veg_lad[14, 14] = 2, 1.4, 3.3
        s.baeume = [Baum(1025.5, 2020.5, 12.0, 3.0, 3.0, "dicht")]
        _, lad, bad, _ = lad_bad_feld(s, KAT, 1.0)
        # Getrennte Standorte im Raster: jede Darstellung trägt Laub, keine erzeugt Stamm-/Astflächen.
        for zeile, spalte in ((10, 10), (12, 12), (14, 14), (19, 25)):
            self.assertGreater(float(lad[:, zeile, spalte].sum()), 0.0)
        np.testing.assert_array_equal(bad, np.zeros_like(lad))

    def test_zellen_legacy_regel(self):
        s = hof()
        s.veg_typ = np.zeros(s.form, int); s.veg_hoehe = np.zeros(s.form)
        s.veg_typ[10, 10], s.veg_hoehe[10, 10] = 1, 10.0      # Baum
        s.veg_typ[12, 12], s.veg_hoehe[12, 12] = 2, 4.0       # Hecke
        zlad, lad = lad_feld(s, KAT, 1.0)
        # zlad 0; 0,5 … 9,5. Baum 0,4·10 = 4 <= z <= 10: 4,5 … 9,5 = 6 Ebenen; Hecke z <= 4: 0; 0,5 … 3,5 = 5
        self.assertEqual(int((lad[:, 10, 10] == 1.0).sum()), 6)
        self.assertEqual(int((lad[:, 12, 12] == 2.0).sum()), 5)
        self.assertEqual(int((lad > 0).any(axis=0).sum()), 2)
        self.assertEqual(h_max([s]), 10.0)

    def test_kein_laub_im_gebaeude_und_puffer(self):
        s = hof()
        s.baeume = [Baum(1003.0, 2037.0, 15.0, 2.0, 4.0, "dicht")]           # Krone ragt über Gebäude
        zlad, lad = lad_feld(s, KAT, 1.0)
        geb = s.gebaeude_hoehe > 0
        self.assertTrue(np.all(lad[zlad <= 9.0][:, geb] == 0))
        self.assertTrue(np.any(lad[zlad > 9.0][:, geb] > 0))
        s.veg_typ = np.zeros(s.form, int); s.veg_hoehe = np.zeros(s.form)
        p, kern, _ = mit_puffer(s, 90.0, 5, 5, 2, 3)
        self.assertEqual(p.veg_typ.shape, p.form)
        self.assertTrue(np.all(p.veg_typ[~kern] == 0))

    def test_pinsel(self):
        m = [{"typ": "vegetation_zellen", "art": "hecke", "hoehe": 1.5, "rechteck": [1000, 2032, 1008, 2040]},
             {"typ": "vegetation_zellen", "art": "keine", "kreis": [1007.5, 2032.5, 0.5]}]
        s, b = szenario.anwenden(hof(), m, KAT)
        self.assertEqual(b["massnahmen"][0]["zellen"], 44)                   # 64 − 20 Gebäudezellen
        self.assertEqual(int((s.veg_typ == 2).sum()), 43)                    # eine Zelle wieder entfernt
        self.assertEqual(pruefe(s, KAT), [])
        self.assertIsNone(hof().veg_typ)                                     # Ist unverändert
        with self.assertRaises(ValueError):
            szenario.anwenden(hof(), [{"typ": "vegetation_zellen", "art": "baum", "kreis": [1010, 2010, 2]}], KAT)


@unittest.skipUnless(PALM, "palm_csd nicht verfügbar")
class PalmBaum(unittest.TestCase):
    def test_gemischte_darstellungen_ueberlagern_mit_maximum(self):
        s = hof()
        s.pflanzen = [dict(gattung="Acer", x=1025.5, y=2020.5, hoehe=12.0,
                          kronendurchmesser=6.0, stammdurchmesser=0.4, lai=3.0, form=1)]
        vt, vh = np.zeros(s.form, int), np.zeros(s.form)
        vt[19, 25], vh[19, 25] = 1, 12.0
        baum = Baum(1025.5, 2020.5, 12.0, 2.0, 3.0, "dicht")
        # Drei eigenständige Felder; Mischfeld muss ihre punktweisen Maxima ergeben.
        einzeln = [lad_bad_feld(ort, KAT, 1.0) for ort in (
            s, replace(s, pflanzen=[], veg_typ=vt, veg_hoehe=vh),
            replace(s, pflanzen=[], baeume=[baum]))]
        z, lad, bad, _ = lad_bad_feld(replace(s, baeume=[baum], veg_typ=vt, veg_hoehe=vh), KAT, 1.0)
        for z_einzeln, *_ in einzeln:
            np.testing.assert_array_equal(z[:len(z_einzeln)], z_einzeln)
        # palm_csd liefert eine zusätzliche obere Ebene. Fehlende Ebenen der anderen Felder sind leer.
        einzel_lad = [np.pad(e[1], ((0, len(z) - len(e[0])), (0, 0), (0, 0))) for e in einzeln]
        self.assertTrue(np.any((einzel_lad[0] > 0) & (einzel_lad[1] > 0) & (einzel_lad[2] > 0)))
        np.testing.assert_allclose(lad, np.maximum.reduce(einzel_lad))
        np.testing.assert_allclose(bad, einzeln[0][2])
        self.assertGreater(float(bad.sum()), 0.0)
        self.assertTrue(np.any(lad < sum(einzel_lad)))

    def test_bad_stammformel_gilt_nur_bis_zur_rasterweite(self):
        # PALM 25.10.1 palm_csd/vegetation.py:1023–1030: zwei tatsächlich verschiedene Zweige.
        import math
        for zelle, durchmesser, soll in [(1.0, .6, math.pi*.3**2),
                                         (1.0, 1.4, 1.0),
                                         (2.0, 1.4, math.pi*.7**2)]:
            with self.subTest(zelle=zelle, durchmesser=durchmesser):
                baum = dict(gattung='Acer', x=5.5*zelle, y=5.5*zelle,
                            hoehe=12., kronendurchmesser=6., stammdurchmesser=durchmesser, lai=3., form=1)
                _, bad, _, _ = palm_baum.lad_bad([baum], 11, 11, 1., zelle, 0., 0.)
                self.assertAlmostEqual(float(bad[1, 5, 5]), soll, places=6)

    def test_quellmasse_und_bibliothekswerte_bleiben_unterscheidbar(self):
        baum = {"gattung": "Gleditsia", "hoehe": 7.0, "kronendurchmesser": 5.0,
                "quellobjekt": {"quelle": "Baumkataster Stadt Köln", "massfelder": ["hoehe"]}}
        werte, herkunft = palm_baum.aufgeloest(baum)
        self.assertEqual((werte["hoehe"], werte["kronendurchmesser"]), (7.0, 5.0))
        self.assertEqual(herkunft["hoehe"], "Baumkataster Stadt Köln")
        self.assertEqual(herkunft["kronendurchmesser"], "Maßnahme")
        self.assertTrue(herkunft["lai"].startswith("Baumbibliothek"))

    def test_gleich_palm_csd_direkt(self):
        """Adapter = direkter Aufruf von palm_csd mit denselben Werten; nur Orientierung gedreht."""
        import numpy.ma as ma
        s = hof(); s.pflanzen = [{"gattung": "Tilia", "x": 1025.5, "y": 2030.5, "hoehe": 12.0,
                                  "kronendurchmesser": 8.0, "lai": 4.0}]
        zlad, lad, bad, ber = lad_bad_feld(s, KAT, 1.0)
        w, _ = palm_baum.aufgeloest(s.pflanzen[0])
        veg = palm_baum._vegetation()
        gen = veg.CanopyGenerator(dz=1.0, pixel_size=1.0)
        t = gen.generate_tree(i=25, j=30, type=w["typ"], shape=w["form"], height=12.0, lai=4.0,
                              crown_diameter=8.0, trunk_diameter=w["stammdurchmesser"])
        nz = int(12.0 / 1.0) + 2
        L = ma.masked_all((nz, 40, 50)); B = ma.masked_all((nz, 40, 50))
        gen.add_tree_to_3d_fields(t, L, B, ma.masked_all((nz, 40, 50), dtype=int), ma.masked_all((nz, 40, 50), dtype=int))
        ref = ma.filled(L, 0.0)[:, ::-1, :]                                  # PALM -> Kartenorientierung
        self.assertTrue(np.allclose(lad[:nz], ref))
        self.assertGreater(float(lad.sum()), 0.0)
        self.assertEqual(ber["palm_baeume"][0]["herkunft"]["hoehe"], "Maßnahme")
        # Krone liegt im Norden: Zeile 40 − 1 − 30 = 9
        zeilen = np.where((lad > 0).any(axis=(0, 2)))[0]
        self.assertTrue(zeilen.min() <= 9 <= zeilen.max())

    def test_massnahme_und_treiber(self):
        s, _ = szenario.anwenden(hof(), [{"typ": "palm_baum", "gattung": "Acer", "x": 1025.5, "y": 2020.5}], KAT)
        self.assertEqual(len(s.pflanzen), 1)
        erg = pids_felder(s, KAT)
        self.assertIn("bad", erg["felder"])
        her = erg["bericht"]["palm_baeume"][0]["herkunft"]
        # Acer steht seit 12.11.2026 in der Baumbibliothek (LAI, Kronenform mit Literatur), der Rest aus palm_csd
        for k in ("lai", "form"):
            if k in her:
                self.assertTrue(her[k].startswith("Baumbibliothek"), (k, her[k]))
        self.assertTrue(all(h == "palm_csd tree_defaults.csv" for k, h in her.items() if k not in ("lai", "form")))
        s2, _ = szenario.anwenden(s, [{"typ": "palm_baum_entfernen", "x": 1025.0, "y": 2020.0}], KAT)
        self.assertEqual(s2.pflanzen, [])
        with self.assertRaises(ValueError):
            szenario.anwenden(hof(), [{"typ": "palm_baum", "gattung": "Gibtsnicht", "x": 1025.0, "y": 2020.0}], KAT)
        with self.assertRaises(ValueError):                                  # Stamm im Gebäude
            szenario.anwenden(hof(), [{"typ": "palm_baum", "gattung": "Acer", "x": 1001.0, "y": 2039.0}], KAT)


if __name__ == "__main__":
    unittest.main()
