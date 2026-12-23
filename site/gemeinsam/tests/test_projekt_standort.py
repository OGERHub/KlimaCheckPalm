"""projekt.py: Schritte laden/hof/modellkarte gehen mit eingaben/ als Standortordner an site/standort.sh."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "scripts"))
import projekt  # noqa: E402


class StandortSchritte(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.p = self.d / "projekte" / "od"
        (self.p / "basis").mkdir(parents=True); (self.p / "eingaben").mkdir()
        (self.p / "projekt.json").write_text(json.dumps({"batch": "od_a"}))  # neues Projekt: noch ohne Klima und Rechnung
        self.rezept = {"name": "od", "standortordner": "../eingaben"}
        (self.p / "basis" / "standort.json").write_text(json.dumps(self.rezept))

    def tearDown(self):
        shutil.rmtree(self.d)

    def test_laden_mit_durchgereichten_angaben(self):
        with mock.patch("subprocess.call", return_value=0) as call:
            rc = projekt.main([str(self.p / "projekt.json"), "laden", "--mitte", "1", "2", "--kein-qgis"])
        self.assertEqual(rc, 0)
        cmd = call.call_args[0][0]
        self.assertTrue(cmd[1].endswith("site/standort.sh"))
        self.assertEqual(Path(cmd[2]), (self.p / "eingaben").resolve())
        self.assertEqual(cmd[3:], ["laden", "--mitte", "1", "2", "--kein-qgis"])

    def test_andere_quelle_bricht_ab(self):
        """Projektleiter 22.12.2026: nur Quelle download; ein Rezept mit anderer Quelle bricht vor dem Aufruf ab."""
        (self.p / "basis" / "standort.json").write_text(json.dumps({"name": "od", "quelle": "anders",
                                                                     "standortordner": "../eingaben"}))
        with mock.patch("subprocess.call") as call:
            with self.assertRaises(SystemExit):
                projekt.main([str(self.p / "projekt.json"), "hof"])
        call.assert_not_called()

    def test_status_mit_envimet_rezept_bricht_nicht_ab(self):
        """H1 (Projektleiter 23.12.2026): Rezept mit inx/listen ohne standortordner: Status meldet das gebaute
        Paket und dass der Neubau aus ENVI-met entfällt, statt abzubrechen."""
        import io
        import os
        from contextlib import redirect_stdout
        (self.p / "basis" / "standort.json").write_text(json.dumps({"name": "od", "inx": "../eingaben/m.inx",
                                                                     "listen": ["l.csv"]}))
        (self.p / "paket").mkdir(); (self.p / "paket" / "paket.json").write_text("{}")
        aus = io.StringIO()
        sp = mock.Mock(paket_ordner=lambda name: self.p / "paket")
        r = {"name": "od", "_standort": "od", "basis": str(self.p / "basis" / "standort.json"), "varianten": [],
             "_ordner": str(self.p)}
        with mock.patch.dict(os.environ, {"KC_DATEN": str(self.d)}), redirect_stdout(aus), \
                mock.patch("subprocess.call") as call:
            projekt.basis_status(r, sp)                                  # kein SystemExit
        call.assert_not_called()
        self.assertIn("Neubau aus ENVI-met entfällt", aus.getvalue())
        self.assertIn(str(self.p / "paket"), aus.getvalue())

    def test_fremde_angaben_sonst_fehler(self):
        with self.assertRaises(SystemExit):
            projekt.main([str(self.p / "projekt.json"), "basis", "--mitte", "1", "2"])


if __name__ == "__main__":
    unittest.main()


class FremderStandort(StandortSchritte):
    """Projekt mit "standort": Basis vom Standort; laden, hof, basis nur dort (docs/ablage.md)."""
    def setUp(self):
        super().setUp()
        self.g = self.d / "projekte" / "sus1"
        self.g.mkdir()
        (self.g / "projekt.json").write_text(json.dumps({"standort": "od"}))

    def test_basis_vom_standort_und_schritte_nur_dort(self):
        import os
        with mock.patch.dict(os.environ, {"KC_DATEN": str(self.d)}):
            r = projekt.lies("sus1", voll=False)
            self.assertEqual((r["_standort"], Path(r["basis"])), ("od", self.p / "basis" / "standort.json"))
            with mock.patch("subprocess.call") as call:
                self.assertEqual(projekt.main([str(self.g / "projekt.json"), "laden"]), 2)
                self.assertEqual(projekt.main([str(self.g / "projekt.json"), "basis"]), 2)
            call.assert_not_called()
            (self.g / "projekt.json").write_text(json.dumps({"standort": "od", "basis": "x.json"}))
            with self.assertRaises(SystemExit):
                projekt.lies("sus1", voll=False)
