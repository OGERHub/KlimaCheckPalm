"""Fallbau aus einem Standort im Speicher (braucht netCDF4 und pyproj, z. B. PALM-meteo-venv).

  python3 -m unittest validation/palm/les_tag/test_fall_bauen.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from netCDF4 import Dataset
from pyproj import Transformer

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parents[2] / "core"))
import fall_bauen as fb  # noqa: E402
from klimacheck_core.domain import ausschneiden  # noqa: E402
from klimacheck_core.standort import Baum, Standort  # noqa: E402

X0, Y0 = 353178.21170726605, 5646128.835808505


def hof():
    ny, nx = 30, 40
    geb = np.zeros((ny, nx)); geb[2:8, 3:10] = 12.0          # Gebäude im Nordwesten
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    return Standort("hof", 50.95, 6.91, 25832, X0, Y0, 1.0, geb, boden, her,
                    [Baum(X0 + 25.5, Y0 + 10.5, 10.0, 3.0, 3.0, "mittel", "test")])


class PaketStatic(unittest.TestCase):
    def test_static_aus_standort(self):
        with tempfile.TemporaryDirectory() as tmp:
            ziel = str(Path(tmp) / "f_static")
            s = ausschneiden(hof(), 0, 30, 0, 40)
            nx, ny, dx, kern, info, lat, lon = fb.paket_static(s, ziel, 90.0, 12, 12, 6,
                                                               "2026-07-20 06:00:00 +00")
            self.assertEqual((nx % 8, ny % 8), (0, 0))
            self.assertEqual(kern.shape, (ny, nx))
            self.assertEqual(int(kern.sum()), 30 * 40)
            n = info["zellen"]
            with Dataset(ziel) as nc:
                self.assertIn("crs", nc.variables)
                self.assertEqual(nc["crs"].false_easting, 500000.0)
                self.assertAlmostEqual(nc.origin_x, X0 - n["west"])
                self.assertAlmostEqual(nc.origin_y, Y0 - n["sued"])
                x, y = Transformer.from_crs("EPSG:4326", "EPSG:25832", always_xy=True).transform(
                    nc.origin_lon, nc.origin_lat)
                self.assertAlmostEqual(x, nc.origin_x, delta=0.01)
                self.assertAlmostEqual(y, nc.origin_y, delta=0.01)
                b = np.ma.filled(nc["buildings_2d"][:], 0.0)       # PALM: Zeile 0 = Süden
                self.assertEqual(int((b > 0).sum()), 42)
                self.assertTrue(np.all(b[kern == 0] == 0))
                # Gebäude liegt in den nördlichen Kernzeilen
                zeilen = np.where((b > 0).any(axis=1))[0]
                kz = np.where(kern.any(axis=1))[0]
                self.assertEqual(kz.max() - zeilen.max(), 2)
                veg = np.ma.filled(nc["vegetation_type"][:], -127)
                self.assertTrue(np.all(veg[kern == 0] == 3))         # Rasenpuffer
                self.assertGreater(int((np.ma.filled(nc["lad"][:], 0) > 0).sum()), 0)
            self.assertEqual(info["treiber"]["baeume_verwendet"], 1)


class Koordinatensystem(unittest.TestCase):
    def test_crs_utm32_beide_ellipsoide(self):
        # ENVI-met-INX georeferenzieren in EPSG:32632 (WGS 84), Länderdaten in EPSG:25832 (GRS80)
        with tempfile.TemporaryDirectory() as d:
            for epsg, f in ((25832, 298.257222101), (32632, 298.257223563)):
                with Dataset(Path(d) / f"{epsg}.nc", "w") as nc:
                    fb.crs_variable(nc, epsg)
                    self.assertEqual(nc["crs"].epsg_code, f"EPSG:{epsg}")
                    self.assertEqual(nc["crs"].inverse_flattening, f)
                    self.assertEqual(nc["crs"].longitude_of_central_meridian, 9.0)
            with Dataset(Path(d) / "x.nc", "w") as nc, self.assertRaises(ValueError):
                fb.crs_variable(nc, 4326)


class Umgebung(unittest.TestCase):
    def test_ring_nicht_im_kern(self):
        """--kontext: Umgebungsring wird mitgerechnet, aber nicht ausgewertet."""
        with tempfile.TemporaryDirectory() as tmp:
            ring = {"nord": 2, "sued": 3, "west": 4, "ost": 1}
            nx, ny, dx, kern, info, lat, lon = fb.paket_static(hof(), str(Path(tmp) / "s"), 90.0, 12, 12, 6,
                                                               "2026-07-20 06:00:00 +00", ring=ring)
            self.assertEqual(int(kern.sum()), (30 - 2 - 3) * (40 - 4 - 1))
            self.assertEqual(info["kontext_zellen"], ring)


class Burntestargumente(unittest.TestCase):
    def test_grenzen(self):
        for zus in (["--ensemble", "100"], ["--minuten", "0"], ["--minuten", "61", "--von", "12", "--bis", "13"],
                    ["--modus", "oberflaeche", "--ensemble", "1"]):
            with self.assertRaises(SystemExit, msg=zus):
                fb.main(["--quelle", "x", "--jobs", "y", "--fall", "kc_x", *zus])


class Schnittausgabe(unittest.TestCase):
    def test_les_volumen_begrenzt_ohne_xy_oder_physik_zu_aendern(self):
        for hm in (2, 19, 40):
            g = fb.vertikales_gitter(hm)
            vorher = fb.P3D
            nachher, info = fb.les_schnittausgabe(vorher, g)
            n = info["nz_do3d"]
            if hm == 40:
                self.assertEqual(n, 25)  # Uniformes dz=1 m bis 45 m: zw(25)=25 m.
            zw = (g["zu"][:-1] + g["zu"][1:]) / 2
            self.assertLessEqual(zw[n - 1], 25)
            self.assertGreater(zw[n], 25)
            self.assertEqual(info["obergrenze_m"], 25)
            for name in ("u", "v", "w", "theta", "q"):
                self.assertIn(f"'{name}'", nachher)
                self.assertIn(f"'{name}_av'", nachher)
            # Außer zusätzlichen Ausgaben und nz_do3d bleibt die ganze Namelist gleich.
            ohne = nachher.replace(f"    nz_do3d             = {n},\n", "")
            zus = "'t_soil', " + ", ".join(f"'{s}'" for s in ("u", "v", "w", "theta", "q", "u_av", "v_av", "w_av", "theta_av", "q_av")) + ","
            self.assertEqual(ohne.replace(zus, "'t_soil',"), vorher)
        self.assertNotIn("'theta_av'", fb.P3D_OFL)


class Oberflaechenmodus(unittest.TestCase):
    def test_mrt_ebene_wie_bio_init(self):
        self.assertEqual(fb.mrt_ebene(1.0), 1)          # INT(1,099 / dz)
        self.assertEqual(fb.mrt_ebene(0.5), 2)
        self.assertEqual(fb.mrt_ebene(2.0), 0)

    def test_p3d_mit_rtm_mrt(self):
        g = {"nz": 56, "dz": 1.0}
        self.assertEqual(fb.nz_do3d(18.0, g), 21)
        self.assertEqual(fb.nz_do3d(80.0, g), 56)
        for teil in ("'rtm_mrt'", "mrt_nlevels          = 1", "{mrtlev}", "{nzdo3d}"):
            self.assertIn(teil, fb.P3D_OFL)

    def test_ohne_krone_kein_pcm(self):
        """Externe Prüfung E9: ohne LAD > 0 bricht PALM mit PCM0013 ab, also Block entfernen."""
        with tempfile.TemporaryDirectory() as tmp:
            st = Path(tmp) / "s.nc"
            with Dataset(st, "w") as d:
                d.createDimension("zlad", 2); d.createDimension("y", 2); d.createDimension("x", 2)
                d.createVariable("lad", "f4", ("zlad", "y", "x"))[:] = 0.0
            p3d = Path(tmp) / "p3d"
            p3d.write_text(fb.P3D.format(nxm=1, nym=1, nz=8, dx=1, dz=1, lev=4, fak=1.08, dzmax=4, origin="x",
                                         pt_mean=300, pt_amp=5, lon=7, lat=51, end_time=60))
            self.assertFalse(fb.pcm_anpassen(p3d, str(st)))
            self.assertNotIn("plant_canopy_parameters", p3d.read_text())
            self.assertIn("biometeorology_parameters", p3d.read_text())
            with Dataset(st, "a") as d:
                d["lad"][0, 0, 0] = 1.0
            p3d.write_text(fb.P3D_OFL)
            self.assertTrue(fb.pcm_anpassen(p3d, str(st)))
            self.assertIn("plant_canopy_parameters", p3d.read_text())


class GemessenerAntrieb(unittest.TestCase):
    """--antrieb-reihe: Profile aus der Messreihe, Strahlung extern ab Startzeitpunkt."""

    def setUp(self):
        import json
        from datetime import datetime, timedelta
        self.tmp = tempfile.TemporaryDirectory()
        d = Path(self.tmp.name)
        self.static = str(d / "q_static")
        fb.paket_static(ausschneiden(hof(), 0, 30, 0, 40), self.static, 180.0, 12, 12, 6, "2026-06-27 06:00:00 +00")
        st = []
        for i in range(48):
            t = datetime(2026, 6, 25, 23) + timedelta(hours=i)
            sw = 600.0 if 5 <= t.hour <= 17 else 0.0
            st.append({"utc": t.isoformat(), "t_c": 22.0 + 10 * (5 <= t.hour <= 17), "rh": 60.0, "wind": 2.0,
                       "p_hpa": 993.0, "sw_global": sw, "sw_dif": sw / 4, "lw": 400.0})
        self.reihe = d / "r_protokoll.json"
        self.reihe.write_text(json.dumps({"richtung": 180.0, "stunden": st}))
        self.jobs = d / "jobs"

    def tearDown(self):
        self.tmp.cleanup()

    def test_les_mit_strahlung(self):
        import json
        z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_r", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe)])
        job = self.jobs / "kc_r"
        self.assertIn("origin_time: 2026-06-27 06:00:00", (job / "kc_r.yaml").read_text())
        self.assertIn("radiation_scheme     = 'external'", (job / "INPUT" / "kc_r_p3d").read_text())
        s = json.loads((job / "kc_r_strahlung.json").read_text())
        self.assertEqual((s["time_rad"][-1], len(s["rad_sw_in"])), (36000.0, 11))
        self.assertTrue(z["strahlung_noetig"])
        self.assertEqual(z["antrieb"]["t_max"], 32.0)

    def test_oberflaeche_ohne_strahlung(self):
        z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_o", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe)])
        self.assertFalse((self.jobs / "kc_o" / "kc_o_strahlung.json").exists())
        self.assertFalse(z["strahlung_noetig"])
        self.assertIn("nicht verwendet", z["antrieb_reihe"]["strahlung"])

    def test_nicht_beides(self):
        with self.assertRaises(SystemExit):
            fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_x", "--antrieb", "x.json",
                     "--antrieb-reihe", str(self.reihe)])


if __name__ == "__main__":
    unittest.main()
