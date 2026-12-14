"""Leser in ergebnisse.py vor und nach dem Zuschnitt (ADR 0006, Schritt 4; Phase 3b Punkte 2 und 3).

Ein künstlicher Job wird erst ungeschnitten gelesen, dann mit klimacheck_core.zuschnitt im Job selbst
zugeschnitten und erneut gelesen. Abnahme: Kernfelder, Bodenprofile, Sonnenstunden und direct_sun sind gleich.
Dazu Luftschnitte (schnitte.feld). Nicht abgedeckt: die UTCI-Wege (_utci_les, _utci_oberflaeche) und
report_data.read_temperature; sie nutzen dieselbe Funktion ergebnisse._kern.

  .venv/bin/python -m unittest web.tests.test_ergebnisse_zuschnitt
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

HAT_NC = importlib.util.find_spec("netCDF4") is not None

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "core" / "tests"))


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class LeserNachZuschnitt(unittest.TestCase):
    FALL = "kc_test"

    def _job(self, wurzel: Path) -> Path:
        from netCDF4 import Dataset
        from test_zuschnitt import _job_anlegen

        job = _job_anlegen(wurzel, self.FALL)
        fj_pfad = job / f"{self.FALL}_fall.json"
        fj = json.loads(fj_pfad.read_text(encoding="utf-8"))
        fj.update(origin_lat=50.8, origin_lon=8.77)                  # Sonnenstand für sonnenstunden_daten
        fj_pfad.write_text(json.dumps(fj), encoding="utf-8")
        # _maske liest q, u und v der geländefolgenden Maske; der Zuschnitt-Testjob hat nur theta.
        for zyklus in (0, 1):
            with Dataset(job / "OUTPUT" / f"{self.FALL}_masked_M01.{zyklus:03d}.nc", "r+") as nc:
                x = np.asarray(nc["x"][:])
                y = np.asarray(nc["y"][:])
                for name, wert in (("q", 0.008 + x[None, :] * 1e-5 + y[:, None] * 2e-5),
                                   ("u", 1.0 + x[None, :] * 0.03 + y[:, None] * 0.01),
                                   ("v", -0.5 + y[:, None] * 0.02 + x[None, :] * 0.0)):
                    var = nc.createVariable(name, "f4", ("time", "ku_above_surf", "y", "x"), fill_value=-9999.0)
                    var[0] = np.broadcast_to(wert, (2, len(y), len(x)))
        return job

    def _lesen(self, job: Path) -> dict:
        from klimacheck_web import ergebnisse

        f = self.FALL
        aus = {}
        for zeit in (0, 1):
            for groesse in ("tsurf", "theta", "sw_dir", "direct_sun", "roh|xy|tsurf*_xy|0", "roh|mask|theta|1"):
                aus[(groesse, zeit)] = ergebnisse.feld(job, f, groesse, zeit)[0]
        aus["tiefe_punkt"] = ergebnisse.tiefe(job, f, {"i": 2, "j": 3})["werte"]
        aus["tiefe_flaeche"] = ergebnisse.tiefe(job, f, {"i0": 0, "i1": 3, "j0": 0, "j1": 7})["werte"]
        sonne = ergebnisse.sonnenstunden_daten(job, f)
        aus["sonne_summe"], aus["sonne_kurve"] = sonne["summe"], sonne["kurve"]
        return aus

    def test_ergebnisse_gleich_vor_und_nach_zuschnitt(self):
        from netCDF4 import Dataset
        from klimacheck_core import zuschnitt
        from klimacheck_web import ergebnisse

        with tempfile.TemporaryDirectory() as tmp:
            job = self._job(Path(tmp))
            # Ohne Manifest: volle Kernmaske, kein Bezug aus dem Manifest.
            d3 = job / "OUTPUT" / f"{self.FALL}_3d.001.nc"
            self.assertEqual(ergebnisse._kern(job, self.FALL, d3).shape, (20, 24))
            self.assertIsNone(ergebnisse._inswdir_bezug(job, self.FALL, d3))
            vorher = self._lesen(job)

            zuschnitt.zuschneiden(job)
            with Dataset(job / "OUTPUT" / f"{self.FALL}_masked_M01.000.nc") as nc:
                self.assertEqual(nc.data_model, "NETCDF4_CLASSIC")
                self.assertEqual(nc["u"].shape[-2:], (18, 18))       # wirklich zugeschnitten
            self.assertEqual(ergebnisse._kern(job, self.FALL, d3).shape, (18, 18))
            self.assertEqual(ergebnisse._inswdir_bezug(job, self.FALL, d3), [800.0, 801.0])
            nachher = self._lesen(job)

        self.assertEqual(vorher.keys(), nachher.keys())
        for schluessel, wert in vorher.items():
            with self.subTest(schluessel=schluessel):
                if isinstance(wert, list):
                    self.assertEqual(wert, nachher[schluessel])
                else:
                    np.testing.assert_allclose(nachher[schluessel], wert, rtol=1e-6, equal_nan=True)
        # direct_sun bezieht sich weiter auf die unverschattete Fläche im (weggeschnittenen) Puffer: 150/800.
        np.testing.assert_allclose(nachher[("direct_sun", 0)], 18.75, rtol=1e-6)

    def test_schnitte_gleich_vor_und_nach_zuschnitt(self):
        """schnitte.py wählt den Kern über die Meterkoordinaten; das trägt auch für zugeschnittene Dateien."""
        from unittest import mock
        from klimacheck_core import zuschnitt
        from klimacheck_web import schnitte

        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch("klimacheck_web.schnitte.raumbezug", return_value={}):   # Testjob ohne Static Driver
            job = self._job(Path(tmp))
            (job / "FERTIG").write_text("", encoding="utf-8")

            def lesen():
                return {(g, t): schnitte.feld(job, self.FALL, g, "z", 2.0, t, mittel=False)
                        for g in ("theta", "u", "v") for t in (3600.0, 7200.0)}
            vorher = lesen()
            zuschnitt.zuschneiden(job)
            nachher = lesen()
        for schluessel, d in vorher.items():
            with self.subTest(schluessel=schluessel):
                for k, w in d.items():
                    if k == "feld":
                        np.testing.assert_array_equal(nachher[schluessel][k], w)
                    else:
                        self.assertEqual(nachher[schluessel][k], w, k)


if __name__ == "__main__":
    unittest.main()
