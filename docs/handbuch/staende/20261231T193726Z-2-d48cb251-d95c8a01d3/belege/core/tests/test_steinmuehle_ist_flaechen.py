"""Ist-Korrektur: Auftragstreue, wirksames Speichern, Unterboden und Rücknahme.

Künstliche Flächen statt Kopien der Standort-Geodaten. Erwartete Werte werden
aus dem Auftrag und den synthetischen Anschlusszellen geprüft. Die zusätzliche
Prüfung der PALM-Felder kontrolliert die tatsächlich wirksame Parametrisierung.
"""
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "scripts"), str(REPO / "core")]
import steinmuehle_ist_flaechen as korrektur  # noqa: E402
from klimacheck_core.standort import Standort, lade_katalog, lade_paket, schreibe_paket  # noqa: E402


def dateien(p):
    return {str(f.relative_to(p)): f.read_bytes() for f in p.rglob("*") if f.is_file()}


class SteinmuehleIstFlaechen(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.daten = Path(t.name)
        self.projekt = self.daten / "projekte" / korrektur.PROJEKT
        self.paket = self.projekt / "paket"
        form = (132, 144)
        self.masken = [np.zeros(form, bool) for _ in range(5)]
        self.masken[0][40:47, 29:37] = True
        self.masken[1][106, 10:27] = True
        self.masken[2][77:83, 3:5] = True
        self.masken[2][83, 3] = True
        self.masken[3][95:107, 1:5] = True
        self.masken[4][129:132, 55:64] = True
        boden = np.full(form, 101)
        for m in self.masken:
            boden[m] = 105
        hoehe = np.zeros(form)
        # Unabhängig vorgegebene Anschlusszellen und -werte.
        self.anschluss = [(80, 5), (100, 5), (128, 60)]
        for (z, x), h in zip(self.anschluss, [7, 6, 4]):
            hoehe[z, x] = h
            boden[z, x] = 0
        geb = hoehe > 0
        s = Standort("PALM_Steinmuehle", 50, 8, 25832, 1000, 2000, 2,
                     hoehe, boden, np.full(form, 2),
                     materialien={"boden": {
                         "101": {"name": "Gras", "art": "vegetation", "vegetation_type": 3, "soil_type": 2},
                         "105": {"name": "offener Lehm", "art": "vegetation", "vegetation_type": 1,
                                 "soil_type": 2}},
                         "gebaeude": {}},
                     gebaeude_typ=np.where(geb, 5, 0),
                     wand_code=np.zeros(form, int), dach_code=np.zeros(form, int),
                     veg_typ=np.zeros(form, int), veg_hoehe=np.zeros(form),
                     veg_lad=np.zeros(form), veg_lai=np.zeros(form),
                     gruen_dach=np.where(geb, 0.3, 0))
        schreibe_paket(s, self.paket)
        (self.paket / "pflanzen.json").write_text('{"pflanzen": []}\n')
        (self.projekt / "HERKUNFT.md").write_text("# Vorhandene Herkunft\n")
        (self.projekt / "projekt.json").write_text('{"kuerzel": "stein_v1"}')
        (self.projekt / "varianten").mkdir()
        (self.projekt / "varianten/test.json").write_text('{"massnahmen": []}')

    def aufruf(self, *args):
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
            rc = korrektur.main(["--daten", str(self.daten), *args])
        return rc, out.getvalue()

    def test_plan_schreibt_nichts_und_uebernimmt_anschlusswerte(self):
        vorher = dateien(self.daten)
        self.assertEqual(self.aufruf()[0], 0)
        self.assertEqual(dateien(self.daten), vorher)
        neu, p = korrektur.vorbereiten(self.paket)
        self.assertEqual([f["anzahl"] for f in p["flaechen"]], [56, 17, 13, 48, 27])
        self.assertEqual([f["flaeche_m2"] for f in p["flaechen"]], [224, 68, 52, 192, 108])
        for m, h in zip(self.masken[2:], [7, 6, 4]):
            self.assertTrue(np.all(neu.gebaeude_hoehe[m] == h))
            self.assertTrue(np.all(neu.gebaeude_typ[m] == 5))
            np.testing.assert_allclose(neu.gruen_dach[m], 0.3, rtol=1e-7)

    def test_einspielen_neuladen_und_erneut_aufrufen(self):
        vorher = lade_paket(self.paket)
        original = dateien(self.projekt)
        rc, ausgabe = self.aufruf("--ausfuehren")
        self.assertEqual(rc, 0, ausgabe)
        neu = lade_paket(self.paket)
        sand = next(int(c) for c, m in lade_katalog()["materialien"].items() if m["name"] == "sand")
        for m in self.masken[:2]:
            self.assertTrue(np.all(neu.boden_code[m] == sand))
            self.assertTrue(np.all(neu.boden_profil_code[m] == 105))
        for m, h in zip(self.masken[2:], [7, 6, 4]):
            self.assertTrue(np.all(neu.gebaeude_hoehe[m] == h))
            self.assertTrue(np.all(neu.boden_code[m] == 0))
        aenderung = np.logical_or.reduce(self.masken)
        np.testing.assert_array_equal(neu.boden_code[~aenderung], vorher.boden_code[~aenderung])
        np.testing.assert_array_equal(neu.gebaeude_hoehe[~aenderung], vorher.gebaeude_hoehe[~aenderung])
        self.assertEqual(neu.materialien, vorher.materialien)
        for name in ["projekt.json", "varianten/test.json", "paket/pflanzen.json"]:
            self.assertEqual((self.projekt / name).read_bytes(), original[name])
        sicherung = next((self.daten / ".sicherung").iterdir())
        for p in sicherung.rglob("*"):
            if p.is_file() and p.name != "plan.json":
                self.assertEqual(p.read_bytes(), original[str(p.relative_to(sicherung))])
        for zeile in (self.projekt / "MANIFEST.sha256").read_text().splitlines():
            h, name = zeile.split("  ", 1)
            self.assertEqual(korrektur.sha256(self.projekt / name), h)
        nachher = dateien(self.daten)
        self.assertEqual(self.aufruf("--ausfuehren")[0], 0)
        self.assertEqual(dateien(self.daten), nachher)

    def test_palm_felder_sand_unterboden_und_gebaeude(self):
        from klimacheck_core.palm_treiber import pids_felder
        neu, _ = korrektur.vorbereiten(self.paket)
        felder = pids_felder(neu, lade_katalog())["felder"]
        for m in self.masken[:2]:
            sel = np.flipud(m)
            self.assertTrue(np.all(felder["vegetation_type"][sel] == 1))
            self.assertTrue(np.all(felder["soil_type"][sel] == 2))
            # PALM-Albedotyp sandy desert, Festlegung 14.11.2026 im Katalog.
            self.assertTrue(np.all(felder["vegetation_pars"][10][sel] == 11))
        for m, (z, x) in zip(self.masken[2:], self.anschluss):
            sel = np.flipud(m)
            self.assertTrue(np.all(felder["building_id"][sel] == felder["building_id"][131-z, x]))
            self.assertTrue(np.all(felder["building_type"][sel] == 5))

    def test_fehler_beim_ersetzen_stellt_alten_stand_wieder_her(self):
        original = dateien(self.projekt)
        echt = korrektur.os.replace
        gescheitert = False

        def einmal_scheitern(a, b):
            nonlocal gescheitert
            if Path(b).name == "MANIFEST.sha256" and not gescheitert:
                gescheitert = True
                raise OSError("Erzwungener Schreibfehler")
            return echt(a, b)

        with patch.object(korrektur.os, "replace", side_effect=einmal_scheitern):
            self.assertEqual(self.aufruf("--ausfuehren")[0], 1)
        self.assertEqual(dateien(self.projekt), original)

    def test_webspeicher_laesst_sich_ohne_neustart_erneut_nutzen(self):
        sys.path.insert(0, str(REPO / "web"))
        from klimacheck_web.speicher import Konfig, Speicher
        r = self.daten
        sp = Speicher(Konfig(daten=r, pakete=r / "pakete", szenarien=r / "sz", jobs=r / "jobs",
                             palm_arbeit=r / "palm", batches=r / "batches", protokoll=r / "web.jsonl", palmrun=""))
        vorher, _ = sp.standort(korrektur.PROJEKT)
        self.assertEqual(int(vorher.boden_code[43, 32]), 105)
        self.assertEqual(self.aufruf("--ausfuehren")[0], 0)
        nachher, _ = sp.standort(korrektur.PROJEKT)
        sand = next(int(c) for c, m in lade_katalog()["materialien"].items() if m["name"] == "sand")
        self.assertEqual(int(nachher.boden_code[43, 32]), sand)
        self.assertEqual(float(nachher.gebaeude_hoehe[80, 3]), 7)

    def test_unterschiedliche_gebaeudeanschluesse_nicht_erraten(self):
        import rasterio
        with rasterio.open(self.paket / "gebaeude_hoehe_m.tif", "r+") as r:
            a = r.read(1)
            a[79, 5] = 8
            r.write(a, 1)
        original = dateien(self.daten)
        self.assertEqual(self.aufruf("--ausfuehren")[0], 1)
        self.assertEqual(dateien(self.daten), original)

    def test_abweichende_flaeche_nicht_teilweise_aendern(self):
        import rasterio
        with rasterio.open(self.paket / "boden_code.tif", "r+") as r:
            a = r.read(1)
            a[40, 29] = 101
            r.write(a, 1)
        original = dateien(self.daten)
        self.assertEqual(self.aufruf("--ausfuehren")[0], 1)
        self.assertEqual(dateien(self.daten), original)


if __name__ == "__main__":
    unittest.main()
