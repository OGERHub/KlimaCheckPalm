"""Zuschnitt, Komprimierung und Manifest fertiger PALM-Ausgaben (klimacheck_core.zuschnitt).

  .venv/bin/python -m unittest core.tests.test_zuschnitt
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from netCDF4 import Dataset, MFDataset

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import ablage, zuschnitt  # noqa: E402


def _job_anlegen(wurzel: Path, fall: str = "kc_test", *, dx: float = 2.0, h_max: float = 10.0,
                 relief: float = 4.0, rezept_palm: dict | None = None) -> Path:
    """Künstlicher Job mit 24x20-Gitter (dx=2 m -> Rahmen 5 Zellen), Kern [6:14, 8:16], Höhen bis 80 m und 2 Zyklen."""
    job = wurzel / fall
    (job / "OUTPUT").mkdir(parents=True)
    ny, nx, nz = 20, 24, 20
    kern = np.zeros((ny, nx), dtype=bool)
    kern[6:14, 8:16] = True
    np.save(job / f"{fall}_kern.npy", kern)

    zu = np.arange(nz, dtype=float) * 4.0 + 2.0   # 2, 6, ..., 78 m; z_top_save = 4 + 3*10 = 34 m -> 9 Ebenen (2..34 m)
    zw = np.arange(nz, dtype=float) * 4.0 + 4.0
    zs = np.array([0.005, 0.02, 0.05, 0.1, 0.2, 0.4, 0.8, 2.0], dtype=float)
    x = (np.arange(nx, dtype=float) + 0.5) * dx
    xu = np.arange(nx, dtype=float) * dx
    y = (np.arange(ny, dtype=float) + 0.5) * dx
    yv = np.arange(ny, dtype=float) * dx

    (job / f"{fall}_fall.json").write_text(json.dumps({
        "fall": fall, "modus": "les", "dx_m": dx, "h_max_m": h_max,
        "zellen": [nx, ny, nz], "gitter": {"dz": 4.0, "nz": nz, "h_max": h_max, "relief": relief},
    }), encoding="utf-8")
    if rezept_palm is not None:
        (job / f"{fall}_rezept.json").write_text(
            json.dumps({"fall": fall, "rechnung": {"modus": "les", "palm": rezept_palm}}), encoding="utf-8")

    # Zwei Zyklen .000 und .001 für _3d sowie _xy und _masked_M01:
    for zyklus, t_wert in ((0, 3600.0), (1, 7200.0)):
        with Dataset(job / "OUTPUT" / f"{fall}_3d.{zyklus:03d}.nc", "w", format="NETCDF3_64BIT_OFFSET") as nc:
            nc.origin_time = "2026-07-20 06:00:00 +00"
            nc.createDimension("time", None)
            for dn, arr in (("zu_3d", zu), ("zw_3d", zw), ("zs_3d", zs), ("x", x), ("xu", xu), ("y", y), ("yv", yv)):
                nc.createDimension(dn, len(arr))
                v = nc.createVariable(dn, "f8", (dn,))
                v.units = "m"
                v[:] = arr
            tv = nc.createVariable("time", "f8", ("time",))
            tv.units = "seconds since 2026-07-20 06:00:00 +00"
            tv[0] = t_wert

            th = nc.createVariable("theta", "f4", ("time", "zu_3d", "y", "x"), fill_value=-9999.0)
            th.units = "K"
            th[0] = 295.0 + (zyklus + 1) + np.arange(nz)[:, None, None] * 0.1 + y[None, :, None] * 0.01 + x[None, None, :] * 0.001

            u = nc.createVariable("u", "f4", ("time", "zu_3d", "y", "xu"), fill_value=-9999.0)
            u.units = "m/s"
            u[0] = 2.0 + xu[None, None, :] * 0.05 + y[None, :, None] * 0.01

            v = nc.createVariable("v", "f4", ("time", "zu_3d", "yv", "x"), fill_value=-9999.0)
            v.units = "m/s"
            v[0] = -1.0 + yv[None, :, None] * 0.04

            w = nc.createVariable("w", "f4", ("time", "zw_3d", "y", "x"), fill_value=-9999.0)
            w.units = "m/s"
            w[0] = 0.1 * np.arange(nz)[:, None, None]

            tsoil = nc.createVariable("t_soil", "f4", ("time", "zs_3d", "y", "x"), fill_value=-9999.0)
            tsoil.units = "K"
            tsoil[0] = 290.0 + np.arange(len(zs))[:, None, None]

            sw = nc.createVariable("rtm_rad_inswdir_up", "f4", ("time", "zu_3d", "y", "x"), fill_value=-9999.0)
            sw.units = "W/m2"
            feld_sw = np.full((nz, ny, nx), -9999.0, dtype=np.float32)
            feld_sw[0, :, :] = 150.0            # verschatteter Kern/Rahmen
            feld_sw[0, 0, 0] = 800.0 + zyklus   # unverschattete Referenzfläche liegt außen im Puffer!
            sw[0] = feld_sw

        with Dataset(job / "OUTPUT" / f"{fall}_xy.{zyklus:03d}.nc", "w", format="NETCDF3_64BIT_OFFSET") as nc:
            nc.createDimension("time", None)
            nc.createDimension("zu_xy", 1)
            nc.createDimension("y", ny)
            nc.createDimension("x", nx)
            nc.createVariable("time", "f8", ("time",))[0] = t_wert
            nc.createVariable("zu_xy", "f8", ("zu_xy",))[:] = [1.5]
            nc.createVariable("x", "f8", ("x",))[:] = x
            nc.createVariable("y", "f8", ("y",))[:] = y
            ts = nc.createVariable("tsurf*_xy", "f4", ("time", "zu_xy", "y", "x"), fill_value=-9999.0)
            ts.units = "K"
            ts[0, 0] = 300.0 + y[:, None] * 0.1 + x[None, :] * 0.01

        with Dataset(job / "OUTPUT" / f"{fall}_masked_M01.{zyklus:03d}.nc", "w", format="NETCDF3_64BIT_OFFSET") as nc:
            nc.createDimension("time", None)
            nc.createDimension("ku_above_surf", 2)
            nc.createDimension("y", ny)
            nc.createDimension("x", nx)
            nc.createVariable("time", "f8", ("time",))[0] = t_wert
            nc.createVariable("x", "f8", ("x",))[:] = x
            nc.createVariable("y", "f8", ("y",))[:] = y
            tm = nc.createVariable("theta", "f4", ("time", "ku_above_surf", "y", "x"), fill_value=-9999.0)
            tm.units = "K"
            tm[0] = 298.0 + x[None, None, :] * 0.02

    return job


class ZuschnittTests(unittest.TestCase):
    def test_zuschnitt_zyklen_versetzte_gitter_bodenachse_und_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = _job_anlegen(Path(tmp))
            kern_vorher = (job / "kc_test_kern.npy").read_bytes()
            with Dataset(job / "OUTPUT" / "kc_test_3d.000.nc") as nc:
                theta_kern_vorher = np.asarray(nc["theta"][0, :9, 6:14, 8:16])
                u_kern_vorher = np.asarray(nc["u"][0, :9, 6:14, 8:16])
                tsoil_kern_vorher = np.asarray(nc["t_soil"][0, :, 6:14, 8:16])

            m = zuschnitt.zuschneiden(job)
            # 1. Kernmaske bleibt bytegleich in voller Rechendomain-Größe (20 x 24):
            self.assertEqual((job / "kc_test_kern.npy").read_bytes(), kern_vorher)
            self.assertTrue(m["kernmaske"]["unveraendert"])
            # 2. Horizontalfenster: Kern [6:14, 8:16] + 5 Zellen (10 m / 2 m) -> y=[1, 19], x=[3, 21] (18 x 18):
            self.assertEqual(m["fenster"]["y"], [1, 19])
            self.assertEqual(m["fenster"]["x"], [3, 21])
            self.assertEqual(m["z_top_save_m"], 34.0)
            self.assertLess(m["bytes_nachher_gesamt"], m["bytes_vorher_gesamt"])

            # 3. NetCDF4-classic, MFDataset über beide Zyklen funktioniert, Originalkoordinaten & zs_3d erhalten:
            d0 = job / "OUTPUT" / "kc_test_3d.000.nc"
            d1 = job / "OUTPUT" / "kc_test_3d.001.nc"
            with Dataset(d0) as nc:
                self.assertEqual(nc.data_model, "NETCDF4_CLASSIC")
                self.assertEqual(nc["theta"].shape, (1, 9, 18, 18))
                self.assertEqual(nc["w"].shape, (1, 9, 18, 18))
                self.assertEqual(nc["t_soil"].shape, (1, 8, 18, 18))       # alle 8 Bodenschichten erhalten!
                self.assertAlmostEqual(float(nc["x"][0]), 7.0)             # Originalkoordinate (3 + 0.5) * 2 m
                self.assertAlmostEqual(float(nc["xu"][0]), 6.0)            # versetztes xu (3 * 2 m)
                km = zuschnitt.kernmaske_fuer_datei(job, "kc_test", d0, m)
                self.assertEqual(km.shape, (18, 18))
                np.testing.assert_array_equal(np.asarray(nc["theta"][0])[:, km].reshape(9, 8, 8), theta_kern_vorher)
                np.testing.assert_array_equal(np.asarray(nc["u"][0])[:, km].reshape(9, 8, 8), u_kern_vorher)
                np.testing.assert_array_equal(np.asarray(nc["t_soil"][0])[:, km].reshape(8, 8, 8), tsoil_kern_vorher)

            with MFDataset([str(d0), str(d1)], aggdim="time") as mf:
                self.assertEqual(list(mf.variables["time"][:]), [3600.0, 7200.0])
                self.assertEqual(mf.variables["theta"][:].shape, (2, 9, 18, 18))

            # 4. Freiflächen-Maximum für direct_sun (%) aus dem Puffer und R1-Profile im Manifest gesichert:
            e0 = m["dateien"]["OUTPUT/kc_test_3d.000.nc"]
            self.assertEqual(e0["rtm_rad_inswdir_up_max_w_m2"], [800.0])
            self.assertEqual(e0["sha256"], ablage.sha256(d0))
            rand = e0["rand_diagnose"]
            self.assertEqual(rand["rolle"], "boundary_and_buffer_diagnostics_not_core_result")
            for seite in ("south", "north", "west", "east"):
                self.assertIn("u", rand["seiten"][seite]["aussenrand"])
                self.assertIn("theta", rand["seiten"][seite]["kernrahmen"])
                self.assertEqual(len(rand["seiten"][seite]["aussenrand"]["theta"]["mittel"]), 9)

            # 5. Auch _xy und _masked_M01 sind zugeschnitten:
            with Dataset(job / "OUTPUT" / "kc_test_masked_M01.000.nc") as nc:
                self.assertEqual(nc["theta"].shape, (1, 2, 18, 18))

    def test_expertenmodus_behaelt_volle_hoehe_und_keep_full_domain_alles(self):
        with tempfile.TemporaryDirectory() as tmp:
            j_exp = _job_anlegen(Path(tmp), "kc_exp", rezept_palm={"standard_case": "expert"})
            m_exp = zuschnitt.zuschneiden(j_exp)
            self.assertIsNone(m_exp["z_top_save_m"])
            with Dataset(j_exp / "OUTPUT" / "kc_exp_3d.000.nc") as nc:
                self.assertEqual(nc["theta"].shape, (1, 20, 18, 18))       # volle 20 Ebenen, waagerecht geschnitten

            j_voll = _job_anlegen(Path(tmp), "kc_voll", rezept_palm={"keep_full_domain": True})
            m_voll = zuschnitt.zuschneiden(j_voll)
            self.assertTrue(m_voll["volle_domain"])
            with Dataset(j_voll / "OUTPUT" / "kc_voll_3d.000.nc") as nc:
                self.assertEqual(nc["theta"].shape, (1, 20, 20, 24))       # volle Domain komprimiert erhalten

    def test_fehler_beim_pruefen_laesst_rohdatei_unveraendert(self):
        with tempfile.TemporaryDirectory() as tmp:
            job = _job_anlegen(Path(tmp), "kc_err")
            roh = job / "OUTPUT" / "kc_err_3d.000.nc"
            vorher = roh.read_bytes()
            with mock.patch.object(zuschnitt, "_schreibe_und_pruefe", side_effect=RuntimeError("Prüffehler")):
                with self.assertRaises(RuntimeError):
                    zuschnitt.zuschneiden(job)
            self.assertEqual(roh.read_bytes(), vorher)
            self.assertFalse(zuschnitt.manifest_pfad(job).exists())
            self.assertEqual(list((job / "OUTPUT").glob("*.tmp")), [])

    def test_flaechen_profile_zeitreihen_nur_gewandelt(self):
        """surf/av_surf/topo_surf/pr/ts: ungeschnitten, aber NETCDF4_CLASSIC + zlib (Phase 3b Punkt 5)."""
        with tempfile.TemporaryDirectory() as tmp:
            job = _job_anlegen(Path(tmp), "kc_w")
            out = job / "OUTPUT"
            werte = {}
            for name, dims, form in (("kc_w_surf.000.nc", ("time", "nfaces"), (2, 37)),
                                     ("kc_w_av_surf.000.nc", ("time", "nfaces"), (2, 37)),
                                     ("kc_w_topo_surf.000.nc", ("nfaces",), (37,)),
                                     ("kc_w_pr.000.nc", ("time", "zu"), (2, 12)),
                                     ("kc_w_ts.000.nc", ("time",), (2,))):
                with Dataset(out / name, "w", format="NETCDF4") as nc:        # wie PALM parallel: reines NetCDF-4
                    for d, n in zip(dims, form):
                        nc.createDimension(d, None if d == "time" else n)
                    if "time" in dims:
                        nc.createVariable("time", "f8", ("time",))[:] = [3600.0, 7200.0]
                    a = np.arange(int(np.prod(form)), dtype=np.float32).reshape(form) * 0.25
                    nc.createVariable("wert", "f4", dims, fill_value=-9999.0)[:] = a
                werte[name] = a

            m = zuschnitt.zuschneiden(job)
            for name, a in werte.items():
                with self.subTest(datei=name):
                    e = m["dateien"][f"OUTPUT/{name}"]
                    self.assertFalse(e["zugeschnitten"])
                    self.assertIsNone(e["ausschnitt"])
                    self.assertIsNone(e["hoehengrenze_m"])
                    with Dataset(out / name) as nc:
                        self.assertEqual(nc.data_model, "NETCDF4_CLASSIC")
                        self.assertTrue(nc["wert"].filters()["zlib"])
                        np.testing.assert_array_equal(np.asarray(nc["wert"][:]), a)
                    # Kernmaske für ungeschnittene Dateien: volle Maske.
                    self.assertEqual(zuschnitt.kernmaske_fuer_datei(job, "kc_w", out / name, m).shape, (20, 24))
            self.assertTrue(m["dateien"]["OUTPUT/kc_w_3d.000.nc"]["zugeschnitten"])
            with MFDataset([str(out / "kc_w_pr.000.nc")], aggdim="time") as mf:   # vorher reines NetCDF-4: nicht möglich
                self.assertEqual(mf.variables["wert"].shape, (2, 12))

    def test_paralleles_netcdf4_mit_ungeschriebenen_fillvalue_zeitslots(self):
        """Paralleles PALM legt feste time-Länge ntdim an; ungeschriebene _FillValue-Slots (z. B. Teil 0) entfallen."""
        with tempfile.TemporaryDirectory() as tmp:
            job = _job_anlegen(Path(tmp), "kc_p")
            out = job / "OUTPUT"
            # Zyklus .000 aus Vorlauf-Stopp (0 geschriebene von 4 Slots) und .001 (1 geschriebener von 4 Slots):
            for zyk, zeiten in ((0, []), (1, [1800.0])):
                with Dataset(out / f"kc_p_surf.{zyk:03d}.nc", "w", format="NETCDF4") as nc:
                    nc.createDimension("time", 4)
                    nc.createDimension("s", 5)
                    tv = nc.createVariable("time", "f8", ("time",))
                    vv = nc.createVariable("shf", "f4", ("time", "s"), fill_value=-9999.0)
                    for i, t_w in enumerate(zeiten):
                        tv[i] = t_w
                        vv[i, :] = 42.0 + i
            m = zuschnitt.zuschneiden(job)
            self.assertEqual(m["dateien"]["OUTPUT/kc_p_surf.000.nc"]["zeiten_s"], [])
            self.assertEqual(m["dateien"]["OUTPUT/kc_p_surf.001.nc"]["zeiten_s"], [1800.0])
            with MFDataset([str(out / "kc_p_surf.000.nc"), str(out / "kc_p_surf.001.nc")], aggdim="time") as mf:
                self.assertEqual(list(mf.variables["time"][:]), [1800.0])
                self.assertEqual(mf.variables["shf"][:].shape, (1, 5))
                np.testing.assert_allclose(mf.variables["shf"][0, :], 42.0)


if __name__ == "__main__":
    unittest.main()
