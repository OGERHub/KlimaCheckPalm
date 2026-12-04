"""Referenzausschnitt: Zellidentität, analytische Drehung und Datei-Rundlauf."""
import hashlib
import json
import sys
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path
from unittest import mock

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts"))
from referenz_ausschneiden import erzeugen, mittig, summen  # noqa: E402
from klimacheck_core.standort import Baum, Standort, lade_paket, schreibe_paket  # noqa: E402


def szene(drehung=0, zelle=1):
    form = (60, 70)
    geb = np.zeros(form)
    geb[20:30, 25:35] = 8
    boden = np.full(form, 4)
    boden[geb > 0] = 0
    return Standort("pruefhof", 50, 7, 25832, 500000, 5600000, zelle,
                    geb, boden, np.full(form, 2), drehung_grad=drehung)


class Ausschnitt(unittest.TestCase):
    def test_alle_raster_identisch_und_unabhaengig(self):
        s = szene()
        for f in fields(s):
            if f.name not in {"gebaeude_hoehe", "boden_code", "herkunft"} and (
                f.name in {"gelaende", "veg_typ", "veg_hoehe", "gebaeude_typ",
                           "gruen_eg", "gruen_og", "gruen_dach", "gruen_dach_art",
                           "wand_code", "dach_code", "veg_lad", "veg_lai"}
            ):
                setattr(s, f.name, np.arange(4200).reshape(60, 70))
        a, fenster = mittig(s)
        self.assertEqual(fenster, [5, 55, 10, 60])
        self.assertEqual(a.form, (50, 50))
        self.assertEqual((a.x0, a.y0), (500010, 5600005))
        for f in fields(s):
            value = getattr(s, f.name)
            if isinstance(value, np.ndarray):
                np.testing.assert_array_equal(getattr(a, f.name), value[5:55, 10:60])
                self.assertFalse(np.shares_memory(getattr(a, f.name), value))

    def test_drehung_90_grad_analytisch(self):
        s = szene(90)
        a, _ = mittig(s)
        # Ostverschiebung 10 m wird Welt-Süd, Nordverschiebung 5 m wird Welt-Ost.
        self.assertAlmostEqual(a.x0, 500005)
        self.assertAlmostEqual(a.y0, 5599990)
        self.assertEqual(a.drehung_grad, 90)
        self.assertNotEqual((a.breite, a.laenge), (s.breite, s.laenge))

    def test_dynamisches_gebiet_und_abrunden(self):
        a, fenster = mittig(szene(zelle=3), ausdehnung=[2, 59, 5, 65])
        self.assertEqual(fenster, [22, 38, 27, 43])
        self.assertEqual(a.form, (16, 16))
        self.assertEqual(a.form[0] * a.zelle, 48)

    def test_ungueltige_groessen_und_gebietsgrenzen(self):
        for kante in (0, -1, 51, float("nan"), float("inf"), 0.5):
            with self.subTest(kante=kante), self.assertRaises(ValueError):
                mittig(szene(), kante)
        for e in ([0, 61, 0, 70], [0, 60, 0, 71], [0, 30, 0, 30], [0.5, 60, 0, 70]):
            with self.subTest(e=e), self.assertRaises(ValueError):
                mittig(szene(), ausdehnung=e)

    def test_baum_mit_ueberlappender_krone_bleibt(self):
        s = szene()
        s.baeume = [Baum(500008, 5600020, 10, 3, 3, "mittel"),
                    Baum(500001, 5600020, 10, 3, 3, "mittel")]
        a, _ = mittig(s)
        self.assertEqual([b.x for b in a.baeume], [500008])

    def test_paket_rundlauf_quelle_unveraendert_kein_ueberschreiben(self):
        with tempfile.TemporaryDirectory(prefix="kc-referenz-test-", dir="/tmp") as tmp:
            root = Path(tmp)
            quelle, ziel = root / "quelle", root / "ziel"
            schreibe_paket(szene(37), quelle, kopf_extra={"hoehenbezug": "Prüfhöhe"})
            vorher = summen(quelle)
            with mock.patch.dict(sys.modules, {"palm_csd": None}):
                a, herkunft = erzeugen(ziel, paket=quelle)
            self.assertEqual(summen(quelle), vorher)
            self.assertEqual(herkunft["quelle"]["sha256"], vorher)
            b = lade_paket(ziel)
            np.testing.assert_array_equal(a.gebaeude_hoehe, b.gebaeude_hoehe)
            np.testing.assert_array_equal(a.boden_code, b.boden_code)
            self.assertAlmostEqual(a.x0, b.x0)
            self.assertAlmostEqual(a.y0, b.y0)
            kopf = json.loads((ziel / "paket.json").read_text())
            self.assertEqual(kopf["dynamik_ausdehnung"], [0, 50, 0, 50])
            self.assertEqual(kopf["hoehenbezug"], "Prüfhöhe")
            for line in (ziel / "MANIFEST.sha256").read_text().splitlines():
                checksum, name = line.split("  ")
                self.assertEqual(hashlib.sha256((ziel / name).read_bytes()).hexdigest(), checksum)
            with self.assertRaises(FileExistsError):
                erzeugen(ziel, paket=quelle)

    def test_quellaenderung_stoppt_vor_ausgabe(self):
        with tempfile.TemporaryDirectory(prefix="kc-referenz-test-", dir="/tmp") as tmp:
            root = Path(tmp)
            quelle, ziel = root / "quelle", root / "ziel"
            schreibe_paket(szene(), quelle)
            with mock.patch("referenz_ausschneiden.summen", side_effect=[{"a": "vorher"}, {"a": "nachher"}]):
                with self.assertRaisesRegex(RuntimeError, "während des Einlesens geändert"):
                    erzeugen(ziel, paket=quelle)
            self.assertFalse(ziel.exists())

    def test_daten_nicht_ins_repository(self):
        with self.assertRaisesRegex(ValueError, "außerhalb"):
            erzeugen(REPO / "referenzpaket", legacy=True)


if __name__ == "__main__":
    unittest.main()
