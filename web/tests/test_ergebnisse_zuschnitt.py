"""Leser in ergebnisse.py vor und nach dem Zuschnitt (ADR 0006, Schritt 4; Phase 3b Punkte 2 und 3).

Ein künstlicher Job wird erst ungeschnitten gelesen, dann mit klimacheck_core.zuschnitt im Job selbst
zugeschnitten und erneut gelesen. Abnahme: Kernfelder, Bodenprofile, Sonnenstunden und direct_sun sind gleich.
Dazu Luftschnitte (schnitte.feld). Die zusätzlichen Regressionstests zu nativen und gemischten
Ausgabezyklen prüfen auch report_data.read_temperature durch einen gespeicherten Laufbericht.
Nicht durch diese Datei abgedeckt: die UTCI-Wege (_utci_les, _utci_oberflaeche).

  .venv/bin/python -m unittest web.tests.test_ergebnisse_zuschnitt
"""
import importlib.util
import hashlib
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


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class NativeAusgabezyklen(unittest.TestCase):
    """T-FORT-01: tatsächliche NetCDF-Dateien, bekannte lineare Felder, kein PALM-Ersatzlauf."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.job = Path(temp.name) / "probe"
        (self.job / "OUTPUT").mkdir(parents=True)
        self.pfade = [self.job / "OUTPUT" / f"probe_xy.{i:03d}.nc" for i in range(3)]
        kern = np.zeros((24, 24), dtype=bool)
        kern[11:13, 11:13] = True
        np.save(self.job / "probe_kern.npy", kern)
        (self.job / "probe_fall.json").write_text(json.dumps({
            "fall": "probe", "modus": "les", "dx_m": 1.,
            "gitter": {"h_max": 1., "relief": 0.},
        }), encoding="utf-8")

    def schreiben(self, formate=("NETCDF4",) * 3):
        from netCDF4 import Dataset

        for i, (pfad, format_) in enumerate(zip(self.pfade, formate)):
            with Dataset(pfad, "w", format=format_) as nc:
                # Parallele PALM-Ausgabe: feste Zeitslots, nur einer davon beschrieben.
                for name, laenge in (("time", 4), ("zu_xy", 1), ("y", 24), ("x", 24), ("bound", 2)):
                    nc.createDimension(name, laenge)
                nc.origin_time = "2026-07-20 00:00:00 +00"
                nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [1.5]
                for achse in ("x", "y"):
                    nc.createVariable(achse, "f8", (achse,))[:] = np.arange(24) + 0.5
                t = nc.createVariable("time", "f8", ("time",))
                t.units = "seconds since 2026-07-20 00:00:00 +00"
                t.calendar = "standard"
                t.bounds = "time_bounds"
                b = nc.createVariable("time_bounds", "f8", ("time", "bound"))
                v = nc.createVariable("tsurf*_xy", "f8", ("time", "zu_xy", "y", "x"), fill_value=-9999.)
                v.units = "K"
                if i:
                    t[1] = i * 1800.
                    b[1] = [(i - 1) * 1800., i * 1800.]
                    y, x = np.indices((24, 24))
                    v[1, 0] = 273.15 + 20 + i + 0.1 * (x + 0.5) + 0.2 * (y + 0.5)

    def pruefsummen(self):
        return {p.relative_to(self.job).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in self.job.rglob("*") if p.is_file()}

    def karten_pruefen(self):
        from klimacheck_web import ergebnisse

        y, x = np.indices((2, 2))
        for index in (0, 1):
            feld, zeit = ergebnisse.feld(self.job, "probe", "tsurf", index)
            self.assertEqual(zeit, (index + 1) * 1800.)
            erwartet = (21 + index + 0.1 * (x + 11.5) + 0.2 * (y + 11.5))[::-1]
            np.testing.assert_allclose(feld, erwartet, atol=1e-12, rtol=0)
        self.assertEqual(ergebnisse.meta(self.job, "probe")["zeiten"]["xy"], [1800., 3600.])

    def teilweiser_zuschnitt(self, fehler=None):
        from unittest.mock import patch
        from klimacheck_core import zuschnitt

        schreiben = zuschnitt._schreibe_und_pruefe

        def mit_fehler(quelle, *a, **k):
            if quelle == (fehler or self.pfade[2]):
                raise OSError("Gezielter Testfehler bei der letzten Formatwandlung")
            return schreiben(quelle, *a, **k)

        with patch.object(zuschnitt, "_schreibe_und_pruefe", side_effect=mit_fehler):
            with self.assertRaisesRegex(OSError, "Gezielter Testfehler"):
                zuschnitt.zuschneiden(self.job)

    def test_native_zyklen_leerer_anfang_und_unbeschriebene_slots(self):
        self.schreiben()
        vorher = self.pruefsummen()
        self.karten_pruefen()
        self.karten_pruefen()          # erneutes Öffnen, kein nur einmal nutzbarer Zwischenstand
        self.assertEqual(self.pruefsummen(), vorher)

    def test_gemischte_formate_nach_abgebrochenem_zuschnitt(self):
        from netCDF4 import Dataset

        self.schreiben()
        self.teilweiser_zuschnitt()
        with Dataset(self.pfade[1]) as nc:
            self.assertEqual(nc.data_model, "NETCDF4_CLASSIC")
            self.assertEqual(nc["tsurf*_xy"].shape[-2:], (22, 22))
        with Dataset(self.pfade[2]) as nc:
            self.assertEqual(nc.data_model, "NETCDF4")
            self.assertEqual(nc["tsurf*_xy"].shape[-2:], (24, 24))
        vorher = self.pruefsummen()
        self.karten_pruefen()
        self.assertEqual(self.pruefsummen(), vorher)

    def test_angeforderter_zugeschnittener_zyklus_bestimmt_das_gitter(self):
        from klimacheck_web import ergebnisse

        self.schreiben()
        self.teilweiser_zuschnitt()
        with ergebnisse.Dataset(self.pfade[1]) as nc:
            np.testing.assert_array_equal(nc["x"][:], np.arange(22) + 1.5)
            self.assertEqual(nc["tsurf*_xy"].shape, (2, 1, 22, 22))
            self.assertAlmostEqual(float(nc["tsurf*_xy"][1, 0, 0, 0]), 295.6)

    def test_indexierung_masken_und_zeitgrenzen(self):
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse, report_data

        self.schreiben(("NETCDF3_64BIT_OFFSET", "NETCDF4_CLASSIC", "NETCDF4"))
        with Dataset(self.pfade[1], "r+") as nc:
            nc["tsurf*_xy"][1, 0, 11, 12] = -9999.
            nc["time"][2:] = [np.nan, np.inf]
        with ergebnisse.Dataset(self.pfade[2], "r") as nc:
            v = nc.variables["tsurf*_xy"]
            self.assertEqual(v.units, "K")
            self.assertEqual(v.dimensions, ("time", "zu_xy", "y", "x"))
            self.assertEqual(len(v), 2)
            self.assertEqual(v[:0].shape, (0, 1, 24, 24))
            self.assertEqual(v[..., 0].shape, (2, 1, 24))
            self.assertTrue(np.ma.is_masked(v[0, 0, 11, 12]))
            np.testing.assert_array_equal(nc["time"][::-1], [3600., 1800.])
            np.testing.assert_array_equal(nc["time"][[1, 0, 1]], [3600., 1800., 3600.])
            self.assertEqual(report_data.netcdf_time_bounds(nc, nc["time"], 1, 3600.), (1800., 3600.))
            np.testing.assert_allclose(v[-1, 0, [12, 11], [11, 12]],
                                       [[298.8, 298.9], [298.6, 298.7]], atol=1e-12)

    def test_fehlende_randzellen_bleiben_maskiert(self):
        from klimacheck_web import ergebnisse

        self.schreiben()
        self.teilweiser_zuschnitt()
        with ergebnisse.Dataset(self.pfade[2]) as nc:
            v = nc["tsurf*_xy"]
            self.assertTrue(np.ma.is_masked(v[0, 0, 0, 0]))
            self.assertFalse(np.ma.is_masked(v[1, 0, 0, 0]))

    def test_3d_hoehen_und_versetztes_windgitter_nach_teilweisem_zuschnitt(self):
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse, schnitte

        pfade = [self.job / "OUTPUT" / f"probe_3d.{i:03d}.nc" for i in range(2)]
        for i, pfad in enumerate(pfade):
            with Dataset(pfad, "w", format="NETCDF4") as nc:
                for achse, werte in (("zu_3d", [1., 3., 5.]), ("y", np.arange(24) + 0.5),
                                      ("x", np.arange(24) + 0.5), ("xu", np.arange(25, dtype=float))):
                    nc.createDimension(achse, len(werte))
                    v = nc.createVariable(achse, "f8", (achse,))
                    v.units = "m"
                    v[:] = werte
                nc.createDimension("time", 2)
                nc.createVariable("time", "f8", ("time",))[1] = (i + 1) * 1800.
                u = nc.createVariable("u", "f8", ("time", "zu_3d", "y", "xu"))
                u.units = "m/s"
                u[1] = (i + 1 + np.array([1., 3., 5.])[:, None, None] * 0.5
                        + (np.arange(24)[None, :, None] + 0.5) * 0.2
                        + np.arange(25)[None, None, :] * 0.1)
                sonne = nc.createVariable("rtm_rad_inswdir_up", "f8", ("time", "zu_3d", "y", "x"),
                                         fill_value=-9999.)
                sonne.units = "W/m2"
                sonne[1, 0] = 150.
                sonne[1, 0, 0, 0] = 800. + i         # Freiflächenbezug liegt im später entfernten Puffer
        self.teilweiser_zuschnitt(fehler=pfade[1])
        with ergebnisse.Dataset(pfade[1]) as nc:
            self.assertEqual(nc["u"].shape, (2, 3, 24, 25))
            self.assertTrue(np.ma.is_masked(nc["u"][0, 2, 11, 11]))   # abgeschnittene Höhe
            self.assertAlmostEqual(float(nc["u"][1, 2, 11, 11]), 7.9)
        (self.job / "FERTIG").touch()
        for zeit, grundwert in ((1800., 4.9), (3600., 5.9)):
            schnitt = schnitte.feld(self.job, "probe", "u", "z", 1., zeit, mittel=False)
            np.testing.assert_allclose(schnitt["feld"],
                                       [[grundwert, grundwert + 0.1], [grundwert + 0.2, grundwert + 0.3]],
                                       atol=1e-12)
        for index, bezug in enumerate((800., 801.)):
            sonnenanteil, _ = ergebnisse.feld(self.job, "probe", "direct_sun", index)
            np.testing.assert_allclose(sonnenanteil, 150. / bezug * 100., atol=1e-12)

    def test_laufbericht_mit_mittelwerten_speichern_und_erneut_lesen(self):
        import shutil
        from netCDF4 import Dataset
        from klimacheck_web import report_data, run_report

        self.schreiben()
        mittel = []
        for pfad in self.pfade:
            ziel = pfad.with_name(pfad.name.replace("_xy.", "_av_xy."))
            shutil.copyfile(pfad, ziel)
            with Dataset(ziel, "r+") as nc:
                nc.renameVariable("tsurf*_xy", "ta_2m*_xy")
                v = nc["ta_2m*_xy"]
                v[:] = v[:] - 273.15
                v.units = "degree_Celsius"
            mittel.append(ziel)
        self.teilweiser_zuschnitt(fehler=mittel[2])
        vorher = self.pruefsummen()
        ziel = run_report.create_report(self.job, "probe", self.job.parent / "berichte")
        bericht = report_data.RunReport.model_validate_json((ziel / f"{ziel.name}.json").read_bytes())
        for groesse in (bericht.metrics.quantities.tsurf, bericht.metrics.quantities.ta2m):
            self.assertEqual([s.time.time_s for s in groesse.times], [1800., 3600.])
            np.testing.assert_allclose([s.statistics.mean for s in groesse.times], [24.6, 25.6], atol=1e-12)
            self.assertEqual([s.statistics.cell_count for s in groesse.times], [4, 4])
        fenster = bericht.metrics.quantities.ta2m.times[1].averaging
        self.assertEqual((fenster.start_time_s, fenster.end_time_s, fenster.basis),
                         (1800., 3600., "netcdf_bounds"))
        self.assertEqual(self.pruefsummen(), vorher)

    def test_dateien_werden_auch_bei_ausnahme_geschlossen(self):
        from unittest.mock import patch
        from netCDF4 import Dataset
        from klimacheck_web import ergebnisse

        self.schreiben()
        dateien = []

        def oeffnen(*a, **k):
            nc = Dataset(*a, **k)
            dateien.append(nc)
            return nc

        with patch("netCDF4.Dataset", side_effect=oeffnen):
            with self.assertRaisesRegex(RuntimeError, "Testausnahme"):
                with ergebnisse.Dataset(self.pfade[2]) as nc:
                    self.assertEqual(len(nc["time"]), 2)
                    raise RuntimeError("Testausnahme")
        self.assertEqual(len(dateien), 3)
        self.assertTrue(all(not nc.isopen() for nc in dateien))


if __name__ == "__main__":
    unittest.main()
