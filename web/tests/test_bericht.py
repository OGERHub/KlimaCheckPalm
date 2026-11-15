"""Lauf- und Vergleichsbericht: Aufbau, Einmaligkeit, Kennzahlen und B − A mit vorgetäuschten Feldern (nur numpy)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_web import bericht as b  # noqa: E402
from klimacheck_web import ergebnisse  # noqa: E402

CPU = "\n total                       1340.540 100.00       1   1340.54   1340.54     0.00\n"
HEADER = " ******************************\n * PALM 25.10.1               *\n"


def job(wurzel: Path, fall: str, versatz: float) -> Path:
    j = wurzel / fall
    (j / "MONITORING").mkdir(parents=True)
    (j / "MONITORING" / f"{fall}_cpu.000").write_text(CPU)
    (j / "MONITORING" / f"{fall}_header.000").write_text(HEADER)
    (j / "MONITORING" / f"{fall}_parin.000").write_text("&initialization_parameters\n dx = 1.0,\n/\n")
    (j / f"{fall}_fall.json").write_text(json.dumps({"fall": fall, "standort_id": "s", "antrieb_name": "h",
                                                     "modus": "les", "zeit_null_ortszeit": 9, "palm_anpassungen": ["Rauigkeit begrenzt"],
                                                     "versatz": versatz}))
    (j / f"{fall}_szenario.json").write_text(json.dumps({"massnahmen": [{"typ": "baum", "x": 1, "y": 2}]}))
    return j


def falsches_meta(job, fall):
    return {"groessen": {"utci": "UTCI (°C)"}, "art": {"utci": "xy"}, "zeiten": {"xy": [3600.0, 7200.0]}}


def falsches_feld(job, fall, g, i):
    v = json.loads((job / f"{fall}_fall.json").read_text())["versatz"]
    f = np.full((4, 5), 30.0 + i + v); f[0, 0] = np.nan
    return f, 3600.0 * (i + 1)


class Bericht(unittest.TestCase):
    def test_hilfen(self):
        self.assertEqual(b.rechenzeit_s(CPU), 1340.54)
        self.assertEqual(b.palm_version(HEADER), "PALM 25.10.1")
        s = b.statistik(np.array([1.0, 2.0, np.nan, 3.0]))
        self.assertEqual((s["zellen"], s["mittel"], s["max"]), (3, 2.0, 3.0))
        a = b.utci_anteile(np.array([20.0, 30.0, 30.0, 40.0]))
        self.assertEqual(a["mäßige Wärmebelastung"], 0.5)
        self.assertAlmostEqual(sum(a.values()), 1.0)

    @mock.patch.object(ergebnisse, "feld", falsches_feld)
    @mock.patch.object(ergebnisse, "meta", falsches_meta)
    def test_lauf_und_vergleich(self):
        with tempfile.TemporaryDirectory() as t:
            ja, jb = job(Path(t), "a", 0.0), job(Path(t), "b", -1.5)
            h, j, s = b.bericht(ja, "a")
            d = json.loads(j.read_text())
            z = d["kennzahlen"]["groessen"]["utci"]["zeiten"]
            self.assertEqual([round(x["mittel"], 3) for x in z], [30.0, 31.0])
            self.assertEqual(z[0]["zellen"], 19)
            self.assertEqual([x["ortszeit_h"] for x in z], [10.0, 11.0])
            self.assertIn("MONITORING/a_parin.000", d["lauf"]["pruefsummen"])
            self.assertNotIn("a_bericht.html", d["lauf"]["pruefsummen"])
            self.assertIn(b.sha256(h), s.read_text())
            self.assertIn("Rauigkeit begrenzt", h.read_text())
            with self.assertRaises(FileExistsError):
                b.bericht(ja, "a")
            h2, j2, _ = b.vergleich(ja, "a", jb, "b")
            u = json.loads(j2.read_text())["unterschiede"]["utci"]
            self.assertEqual([r["d_mittel"] for r in u], [-1.5, -1.5])
            self.assertEqual(u[0]["anteil_kuehler_1K"], 1.0)
            self.assertEqual(h2.parent.name, "vergleich")


class Oberflaeche(unittest.TestCase):
    def test_modus_erkannt(self):
        with tempfile.TemporaryDirectory() as t:
            j = Path(t)
            (j / "f_fall.json").write_text(json.dumps({"modus": "oberflaeche"}))
            self.assertTrue(ergebnisse._oberflaeche(j, "f"))
            self.assertFalse(ergebnisse._oberflaeche(j, "fehlt"))
            self.assertIn("ta_2m*", ergebnisse.OFL_ANFANGSWERT)


if __name__ == "__main__":
    unittest.main()
