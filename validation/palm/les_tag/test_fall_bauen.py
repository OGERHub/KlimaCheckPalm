"""Fallbau aus einem Standort im Speicher (braucht netCDF4 und pyproj, z. B. PALM-meteo-venv).

  python3 -m unittest validation/palm/les_tag/test_fall_bauen.py
"""
import sys
import json
import tempfile
import math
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
    def test_forschungsparameter_erreichen_namelist_und_treiber(self):
        from klimacheck_core.ablage import sha256
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            schreibe_paket(hof(), r / "paket")
            for modus in ("les", "oberflaeche"):
                with self.subTest(modus=modus):
                    parameter = {"horizontal_refinement": 2, "dz_m": 2, "surface_spinup_h": 12, "output_interval_s": 900,
                                 "canopy_drag": 0.4, "soil_moisture": [0.2] * 8,
                                 "soil_temperature_c": [20, 19, 18, 17, 16, 15, 14, 13]}
                    if modus == "les":
                        parameter.update(atmosphere_spinup_min=15, averaging_interval_s=10,
                                         turbulence_closure="1.5-order-dai")
                    datei = r / "parameter.json"
                    datei.write_text(json.dumps(parameter))
                    f = fb.main(["--paket", str(r / "paket"), "--jobs", str(r / "jobs"), "--fall", modus,
                                 "--modus", modus, "--von", "8", "--bis", "10",
                                 "--palm-parameter", str(datei)])
                    job = r / "jobs" / modus
                    p3d = job / "INPUT" / f"{modus}_p3d"
                    text = p3d.read_text()
                    self.assertRegex(text, r"\bdz\s*= 2,")
                    self.assertRegex(text, r"\bdx\s*= 0\.5,")
                    self.assertRegex(text, r"\bspinup_time\s*= 43200,")
                    self.assertRegex(text, r"\bdt_data_output\s*= 900,")
                    self.assertRegex(text, r"\bcanopy_drag_coeff\s*= 0\.4,")
                    self.assertEqual(f["palm_parameter"]["eingestellt"], parameter)
                    self.assertEqual(f["palm_parameter"]["namelist_sha256"], sha256(p3d))
                    werk = f["palm_parameter"]["eingabewerte"]
                    self.assertEqual(werk["grid"]["dx_m"], {"wert": 0.5, "einheit": "m", "quelle": "namelist"})
                    self.assertEqual(werk["time"]["surface_spinup_h"]["wert"], 12)
                    self.assertEqual(werk["time"]["output_interval_s"]["wert"], 900)
                    self.assertEqual(werk["surface"]["soil_temperature_c"]["wert"], parameter["soil_temperature_c"])
                    self.assertEqual(werk["surface"]["soil_moisture"]["wert"], parameter["soil_moisture"])
                    self.assertEqual(werk["surface"]["soil_moisture"]["quelle"],
                                     "palm_meteo" if modus == "les" else "namelist")
                    kern = np.load(job / f"{modus}_kern.npy")
                    self.assertEqual(kern.sum() * f["dx_m"] ** 2, 30 * 40)
                    # Ausgabe nach Stufe (ADR 0006): LES standard mit Oberflächenmodul und Kronengrößen
                    stufe = "standard" if modus == "les" else "minimal"
                    self.assertEqual(f["ausgabe"]["stufe"], stufe)
                    self.assertEqual(werk["time"]["output_level"]["wert"], stufe)
                    self.assertEqual(text.count("&surface_data_output_parameters"), 1 if modus == "les" else 0)
                    self.assertEqual(text.count("mrt_nlevels"), 1)
                    if modus == "les":
                        self.assertRegex(text, r"\bskip_time_data_output\s*= 900,")
                        self.assertIn("'pcm_transpirationrate', 'pcm_transpirationrate_av'", text)
                        self.assertIn("data_output_masks(1,:)", text)
                        self.assertRegex(text, r"\bdt_dosurf\s*= 900\.0,")
                        self.assertRegex(text, r"\baveraging_interval\s*= 10,")
                        self.assertRegex(text, r"\baveraging_interval_pr\s*= 10,")
                        self.assertRegex(text, r"\bdt_averaging_input\s*= 5\.0,")
                        self.assertRegex(text, r"\bturbulence_closure\s*= '1.5-order-dai',")
                        yaml = (job / "les.yaml").read_text()
                        self.assertIn("    dz: 2", yaml)
                        self.assertIn("[293.1500, 292.1500", yaml)
                        self.assertIn("[0.2000, 0.2000", yaml)
                    else:
                        self.assertRegex(text, r"\baveraging_interval_pr\s*= 900,")
                        self.assertIn("293.15, 292.15, 291.15", text)
                        self.assertRegex(text, r"\bsoil_moisture\s*= 0\.2,")

    def test_standardfall_wald(self):
        """forest_stand: Vorgaben im Rezept, Bodenfeuchte Pflicht, ohne Kronen Abbruch (ADR 0006)."""
        from klimacheck_core.meldungen import Meldung
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            datei = r / "parameter.json"
            datei.write_text(json.dumps({"standard_case": "forest_stand", "soil_moisture": [0.3] * 8}))
            for name, s in (("wald", hof()), ("ohne_kronen", hof())):
                if name == "ohne_kronen":
                    s.baeume = []
                schreibe_paket(s, r / name)
                argv = ["--paket", str(r / name), "--jobs", str(r / "jobs"), "--fall", name, "--modus", "les",
                        "--von", "8", "--bis", "10", "--palm-parameter", str(datei)]
                if name == "wald":
                    f = fb.main(argv)
                    self.assertEqual(f["standardfall"]["code"], "forest_stand")
                    self.assertEqual(f["ausgabe"]["stufe"], "standard")
                    self.assertEqual(f["palm_parameter"]["eingestellt"]["output_interval_s"], 3600)
                    self.assertIn("soil_m:", (r / "jobs" / name / f"{name}.yaml").read_text())
                else:
                    with self.assertRaises(Meldung) as e:
                        fb.main(argv)
                    self.assertEqual(e.exception.code, "msg.case_build.standard_case_requires_canopy")

    def test_fallbau_friert_domain_vor_palm_anpassungen_ein(self):
        from klimacheck_core.standort import schreibe_paket
        from klimacheck_core.modellexport import domain_laden
        from klimacheck_core.ablage import sha256
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            s = hof()
            s.baeume = []  # Keine externen Pflanzenvorlagen.
            schreibe_paket(s, r / "paket")
            f = fb.main(["--paket", str(r / "paket"), "--jobs", str(r / "jobs"),
                         "--fall", "eingefroren", "--modus", "oberflaeche", "--von", "8", "--bis", "10"])
            job = r / "jobs" / "eingefroren"
            p = job / f["domain_export"]["datei"]
            self.assertEqual(sha256(p), f["domain_export"]["sha256"])
            neu, _, meta = domain_laden(p)
            self.assertEqual(neu.form, s.form)
            np.testing.assert_array_equal(neu.gebaeude_hoehe, s.gebaeude_hoehe)
            self.assertEqual(meta["fallrezept"]["fall"], "eingefroren")
            self.assertTrue((job / "INPUT" / "eingefroren_static").exists())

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


    def test_direktaufruf_ohne_rezept_behaelt_festes_fenster(self):
        # DECISIONS 21.12., Entscheidung 1: Direktaufruf setzt von 8, sonne_ab und puffer leer; Schalter unverändert.
        # DECISIONS 21.12., S0-9 ändert daran nichts: ohne --sonne-ab bleibt das feste Fenster 8–18 Uhr.
        a, _, _ = fb._entwurf(["--quelle", "x", "--jobs", "y", "--fall", "kc_x"])
        self.assertEqual((a.von, a.bis, a.sonne_ab, a.puffer, a.ohne_winddamp, a.unvollstaendige_baeume_weglassen),
                         (8, 18, None, None, False, False))


class Schnittausgabe(unittest.TestCase):
    def test_les_volle_domain_ohne_xy_oder_physik_zu_aendern(self):
        for hm in (2, 19, 40):
            g = fb.vertikales_gitter(hm)
            vorher = fb.P3D
            nachher, info = fb.les_schnittausgabe(vorher, g)
            self.assertEqual(info["nz_do3d"], g["nz"] + 1)  # PALM 25.10: dokumentierter Standard.
            self.assertIsNone(info["obergrenze_m"])
            self.assertEqual(info["umfang"], "vollstaendige_rechendomain")
            self.assertNotIn("nz_do3d", nachher)
            for name in ("u", "v", "w", "theta", "q"):
                self.assertIn(f"'{name}'", nachher)
                self.assertIn(f"'{name}_av'", nachher)
            # Außer zusätzlichen Ausgaben bleibt die ganze Namelist gleich.
            zus = "'t_soil', " + ", ".join(f"'{s}'" for s in ("u", "v", "w", "theta", "q", "u_av", "v_av", "w_av", "theta_av", "q_av")) + ","
            self.assertEqual(nachher.replace(zus, "'t_soil',"), vorher)
        self.assertNotIn("'theta_av'", fb.P3D_PROFILE)


class Oberflaechenmodus(unittest.TestCase):
    def test_mrt_ebene_wie_bio_init(self):
        self.assertEqual(fb.mrt_ebene(1.0), 1)          # INT(1,099 / dz)
        self.assertEqual(fb.mrt_ebene(0.5), 2)
        self.assertEqual(fb.mrt_ebene(2.0), 0)

    def test_p3d_mit_rtm_mrt(self):
        g = {"nz": 56, "dz": 1.0, "zu": np.arange(56) + 0.5}
        self.assertEqual(fb.nz_do3d(18.0, g), 22)        # erste Ebene darüber zu=18,5 (k=19), +3
        self.assertEqual(fb.nz_do3d(80.0, g), 56)
        for teil in ("'rtm_mrt'", "mrt_nlevels          = 1", "{mrtlev}", "{nzdo3d}"):
            self.assertIn(teil, fb.P3D_PROFILE)

    def test_nz_do3d_mit_gelaende_und_streckung(self):
        """Obergrenze liegt über der höchsten Oberfläche einschließlich Gelände, auch im gestreckten Gitter.

        Gegenprobe Absturz kc_humf_import_check_hof_ofl_4 (05.12.2026): h_max 20,28 m, Relief 4,11 m,
        dz 1 m; altes nz_do3d = ceil(20,28) + 3 = 24, Dach (23,85 m) mit Luftzelle k = 25 darüber.
        """
        from klimacheck_core.domain import vertikales_gitter
        for hm, relief, dz in ((20.28, 4.11, 1.0), (40.0, 0.0, 1.0), (28.0, 6.0, 2.0)):
            g = vertikales_gitter(hm, dz=dz, relief=relief, nz_vielfaches=fb.VIELFACHES)
            n = fb.nz_do3d(hm + relief, g)
            zu = np.asarray(g["zu"])                     # zu[k-1] = Höhe der Ebene k
            self.assertGreater(zu[n - 1], hm + relief)   # oberste Ausgabeebene über der Oberkante
            self.assertGreaterEqual(int((zu > hm + relief)[:n].sum()), min(4, g["nz"]))
        self.assertGreaterEqual(fb.nz_do3d(20.28 + 4.11, vertikales_gitter(20.28, relief=4.11)), 28)

    def test_baulog_in_sprache_des_laufs(self):
        """fall_bauen.log folgt KC_SPRACHE (vom Webserver gesetzt), sonst Deutsch."""
        from unittest import mock
        with mock.patch.dict("os.environ", {"KC_SPRACHE": "en"}):
            self.assertEqual(fb.T("cli.case_build.case_in", case_id="f", path="/j"), "Case f in /j")
            self.assertEqual(fb._rollen({"nord": "lee", "sued": "luv"}), "north: leeward, south: windward")
        with mock.patch.dict("os.environ", {"KC_SPRACHE": "de"}):
            self.assertEqual(fb.T("cli.case_build.case_in", case_id="f", path="/j"), "Fall f in /j")

    def test_hilfe_in_sprache_des_laufs(self):
        """--help von fall_bauen.py folgt KC_SPRACHE."""
        import contextlib
        import io
        from unittest import mock
        for sprache, erwartet in (("en", "site package folder"), ("de", "Standortpaket-Ordner")):
            aus = io.StringIO()
            with mock.patch.dict("os.environ", {"KC_SPRACHE": sprache}), contextlib.redirect_stdout(aus), \
                    self.assertRaises(SystemExit):
                fb._entwurf(["--help"])
            self.assertIn(erwartet, aus.getvalue())

    def test_palm_schatten_ausgabe(self):
        """Beide Vorlagen geben die direkte Sonne auf Boden und Dächer aus (PALM-Schatten)."""
        for vorlage in (fb.P3D, fb.P3D_PROFILE):
            self.assertEqual(vorlage.count("'rtm_rad_inswdir_up'"), 1)
            self.assertEqual(vorlage.count("'t_soil',"), 1)

    def test_ausgabeintervall_vorgabe_eine_stunde(self):
        """ADR 0006: Vorgabe 1 h für LES-Vorlage und Oberflächenmodus, RANS weiter 300 s."""
        from klimacheck_core import palm_parameter
        for name in ("dt_data_output", "dt_data_output_av", "averaging_interval", "dt_dopr", "dt_domask"):
            self.assertRegex(fb.P3D, rf"\b{name}\s*= 3600\.0,")
        self.assertEqual(palm_parameter.ausgabe({}, "oberflaeche", 0)[0], 3600)
        self.assertEqual(palm_parameter.ausgabe({}, "les", 36000)[0], 3600)
        self.assertEqual(palm_parameter.ausgabe({}, "rans", 36000)[0], 300)
        self.assertEqual(palm_parameter.FELDER["output_interval_s"]["standard"], 3600)

    def test_stufe_minimal_ist_die_oberflaechenvorlage(self):
        """palm_ausgabe minimal entspricht genau der Ausgabeliste von P3D_PROFILE."""
        import re
        from klimacheck_core import palm_ausgabe as pa
        block = re.search(r"data_output\s*=(.*?)\n\s*!", fb.P3D_PROFILE, re.S).group(1)
        self.assertEqual(sorted(re.findall(r"'([^']+)'", block)),
                         sorted(pa.data_output(pa.auswahl("minimal"), mittel=False)))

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
            p3d.write_text(fb.P3D_PROFILE)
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
                     "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe),
                     "--zweck", "Referenzvergleich", "--lauf-tag", "neue-kategorie", "--lauf-tag", "bäume"])
        job = self.jobs / "kc_r"
        self.assertIn("origin_time: 2026-06-27 06:00:00", (job / "kc_r.yaml").read_text())
        self.assertIn("radiation_scheme     = 'external'", (job / "INPUT" / "kc_r_p3d").read_text())
        s = json.loads((job / "kc_r_strahlung.json").read_text())
        self.assertEqual((s["time_rad"][-1], len(s["rad_sw_in"])), (36000.0, 11))
        self.assertEqual(z["laufkennzeichnung"]["zweck"], "Referenzvergleich")
        self.assertEqual(z["laufkennzeichnung"]["tags"], ["neue-kategorie", "bäume"])
        self.assertTrue(z["strahlung_noetig"])
        self.assertEqual(z["antrieb"]["t_max"], 32.0)

    def test_rans_tkel_baut_konstante_profile_und_keinen_dynamischen_treiber(self):
        bau = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_rans",
                       "--tag", "2026-06-27", "--von", "8", "--bis", "18", "--modus", "rans",
                       "--antrieb-reihe", str(self.reihe)])
        job = self.jobs / "kc_rans"
        from klimacheck_core.palm_parameter import _namelistwerte
        nml = _namelistwerte((job / "INPUT" / "kc_rans_p3d").read_text())
        self.assertEqual(nml["turbulence_closure"], "'tke-l'")
        self.assertEqual(nml["initializing_actions"], "'set_constant_profiles'")
        self.assertEqual(nml["create_disturbances"], ".F.")
        self.assertEqual(float(nml["end_time"]), 900)
        self.assertEqual(float(nml["spinup_time"]), 86400)          # Vorgabe 24 h auch für RANS (DECISIONS 21.12., S0-8)
        self.assertEqual(float(nml["dt_run_control"]), 0)
        self.assertEqual(float(nml["dt_dopr"]), 300)
        self.assertIn("'#u'", nml["data_output_pr"])
        self.assertFalse((job / "kc_rans.yaml").exists())
        self.assertFalse(bau["pmeteo_noetig"])
        self.assertFalse(bau["strahlung_noetig"])
        self.assertEqual((bau["modus"], bau["les_minuten"], bau["origin_utc"]), ("rans", 15, "2026-06-27 06:00:00"))
        self.assertEqual(bau["rans"]["end_time_s"], 900)

    def test_oberflaeche_ohne_strahlung(self):
        import json
        k = {"version": 1, "domain": "hof", "zweck": "Vorbereitete Frage", "tags": ["test"]}
        snapshot = self.jobs.parent / "kennzeichnung.json"
        snapshot.write_text(json.dumps(k))
        z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_o", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe),
                     "--kennzeichnung", str(snapshot)])
        self.assertEqual(z["laufkennzeichnung"]["zweck"], k["zweck"])
        self.assertEqual(z["laufkennzeichnung"]["domain"], "hof")
        self.assertFalse((self.jobs / "kc_o" / "kc_o_strahlung.json").exists())
        self.assertFalse(z["strahlung_noetig"])
        self.assertIn("nicht verwendet", z["antrieb_reihe"]["strahlung"])

    def test_druck_theta_und_vorlauf_aus_den_stunden_vor_beginn(self):
        """DECISIONS 21.12., S0-1/S0-2/S0-4: Falldruck aus der Reihe, surface_pressure und pt_surface in Θ,
        Vorlauf-Luft aus den Stunden beginn − max(24 h, Vorlaufdauer) … beginn, beide Enden eingeschlossen
        (nicht aus dem Lauftag); Druckmittel über Vorlauf und Rechenfenster."""
        import json
        from datetime import datetime, timedelta
        from klimacheck_core.antrieb import exner, theta_aus_t
        from klimacheck_core.palm_parameter import _namelistwerte
        st = []
        for i in range(48):                        # Vortag kühl (20/26 °C), Lauftag heiß (30/40 °C), UTC
            z = datetime(2026, 6, 25, 23) + timedelta(hours=i)
            warm = 5 <= z.hour <= 17
            basis = (30.0, 10.0) if z.date().isoformat() == "2026-06-27" else (20.0, 6.0)
            st.append({"utc": z.isoformat(), "t_c": basis[0] + basis[1] * warm, "rh": 60.0, "wind": 2.0,
                       "p_hpa": 990.0 + (i % 3), "sw_global": 0.0, "sw_dif": 0.0, "lw": 400.0})
        self.reihe.write_text(json.dumps({"richtung": 180.0, "stunden": st}))
        nach_zeit = {datetime.fromisoformat(s["utc"]): s for s in st}
        for modus, beginn in (("les", datetime(2026, 6, 27, 6)), ("oberflaeche", datetime(2026, 6, 27, 16))):
            with self.subTest(modus=modus):
                fall = f"kc_s0_{modus}"
                z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "18", "--modus", modus, "--antrieb-reihe", str(self.reihe),
                             "--vorlauf-verfahren", "extreme"])        # eigene Wahl statt Vorgabe der Messreihe
                vorlauf = [nach_zeit[beginn - timedelta(hours=24 - k)] for k in range(25)]
                fenster = vorlauf + [nach_zeit[beginn + timedelta(hours=h)]
                                     for h in range(1, 11 if modus == "les" else 1)]
                p = sum(s["p_hpa"] for s in fenster) / len(fenster) * 100
                self.assertAlmostEqual(z["druck"]["p_boden_pa"], round(p, 2), places=6)
                self.assertEqual(z["druck"]["quelle"], "messreihe_mittel")
                v = z["vorlauf_luft"]
                self.assertEqual((v["verfahren"], v["verfahren_herkunft"]), ("extreme", "rezept"))
                self.assertEqual(v["stunden_utc"], [(beginn - timedelta(hours=24)).isoformat(), beginn.isoformat()])
                self.assertEqual((v["fenster_h"], v["stundenwerte"], z["oberflaechenvorlauf_s"]), (24, 25, 86400))
                tv = [s["t_c"] for s in vorlauf]
                self.assertEqual((v["t_min_c"], v["t_max_c"]), (min(tv), max(tv)))
                self.assertAlmostEqual(v["formel_t_min_c"], min(tv), delta=0.01)
                self.assertAlmostEqual(v["formel_t_max_c"], max(tv), delta=0.01)
                nml = _namelistwerte((self.jobs / fall / "INPUT" / f"{fall}_p3d").read_text())
                self.assertAlmostEqual(float(nml["spinup_pt_mean"]), v["spinup_pt_mean_k"], places=4)
                self.assertAlmostEqual(float(nml["spinup_pt_amplitude"]), v["spinup_pt_amplitude_k"], places=4)
                if modus == "oberflaeche":         # PALM-T = Θ·Exner(surface_pressure) gibt das Tagesmittel T
                    ps = float(nml["surface_pressure"]) * 100
                    self.assertAlmostEqual(ps, z["druck"]["p_boden_pa"], places=1)
                    t_mittel = (z["antrieb"]["t_max"] + z["antrieb"]["t_min"]) / 2
                    self.assertAlmostEqual(float(nml["pt_surface"]) * float(exner(ps)) - 273.15, t_mittel, delta=0.006)
                    self.assertAlmostEqual(float(nml["pt_surface"]), float(theta_aus_t(t_mittel, ps)), delta=0.006)
                else:
                    self.assertNotIn("surface_pressure", nml)
                    self.assertIn(f"p_surf: {z['druck']['p_boden_pa']:.1f}", (self.jobs / fall / f"{fall}.yaml").read_text())
        # RANS: Druckmittel über Vorlauf und Rechenfenster wie LES (S0-2, Projektleiter 22.12.2026)
        with self.subTest(modus="rans"):
            z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_s0_rans", "--tag", "2026-06-27",
                         "--von", "8", "--bis", "18", "--modus", "rans", "--antrieb-reihe", str(self.reihe)])
            beginn = datetime(2026, 6, 27, 6)
            fenster = [nach_zeit[beginn - timedelta(hours=24 - k)] for k in range(25)] + \
                      [nach_zeit[beginn + timedelta(hours=h)] for h in range(1, 11)]
            p = sum(s["p_hpa"] for s in fenster) / len(fenster) * 100
            self.assertAlmostEqual(z["druck"]["p_boden_pa"], round(p, 2), places=6)
            self.assertEqual(z["druck"]["stunden_utc"], [fenster[0]["utc"], fenster[-1]["utc"]])
        # Vorlaufdauer 36 h (Experteneinstellung): Anpassungsfenster 36 h, 37 Stundenwerte; 6 h: Fenster 24 h
        beginn = datetime(2026, 6, 27, 16)
        for dauer, n in ((36, 36), (6, 24)):
            with self.subTest(vorlaufdauer=dauer):
                datei = self.jobs / f"parameter_{dauer}.json"
                datei.write_text(json.dumps({"surface_spinup_h": dauer}))
                fall = f"kc_s0_vorlauf_{dauer}"
                z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe),
                             "--palm-parameter", str(datei)])
                v = z["vorlauf_luft"]
                # ohne Angabe: Vorgabe der Messreihe (Projektleiter 21.12.2026, S0-4)
                self.assertEqual((v["verfahren"], v["verfahren_herkunft"]), ("wettergang", "vorgabe_antriebsart"))
                self.assertEqual((v["fenster_h"], v["stundenwerte"]), (n, n + 1))
                self.assertEqual(v["stunden_utc"], [(beginn - timedelta(hours=n)).isoformat(), beginn.isoformat()])
                self.assertEqual(z["oberflaechenvorlauf_s"], dauer * 3600)
                vorlauf = [nach_zeit[beginn - timedelta(hours=n - k)] for k in range(n + 1)]
                p = sum(s["p_hpa"] for s in vorlauf) / len(vorlauf) * 100
                self.assertAlmostEqual(z["druck"]["p_boden_pa"], round(p, 2), places=6)
        ideal = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_s0_ideal",
                         "--tag", "2026-06-27", "--von", "8", "--bis", "18", "--vorlauf-verfahren", "wettergang"])
        self.assertEqual((ideal["druck"]["quelle"], ideal["druck"]["p_boden_pa"]), ("idealtag_1000hpa", 100000.0))
        self.assertEqual((ideal["vorlauf_luft"]["verfahren"], ideal["vorlauf_luft"]["verfahren_herkunft"]),
                         ("wettergang", "rezept"))
        self.assertEqual(ideal["antrieb"]["p_boden"], 100000.0)
        # Idealtag ohne Angabe: Vorgabe extreme, trifft Tmin/Tmax des periodischen Tagesgangs
        ideal = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_s0_ideal_vorgabe",
                         "--tag", "2026-06-27", "--von", "8", "--bis", "18"])
        v = ideal["vorlauf_luft"]
        self.assertEqual((v["verfahren"], v["verfahren_herkunft"]), ("extreme", "vorgabe_antriebsart"))
        self.assertAlmostEqual(v["formel_t_min_c"], ideal["antrieb"]["t_min"], delta=0.01)
        self.assertAlmostEqual(v["formel_t_max_c"], ideal["antrieb"]["t_max"], delta=0.01)
        # LES und RANS: Beginn 00:00 Ortszeit des Lauftags, Ende Sonnenuntergang (1,5°), Vorlauf 24 h davor (Vortag
        # 00–00 Uhr); Projektleiter 22.12.2026. Oberflächenmodus: reiner Vorlauf 24 h bis Sonnenuntergang, ohne Beginn.
        for modus in ("les", "rans", "oberflaeche"):
            with self.subTest(sonnenfenster=modus):
                z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", f"kc_s0_sonne_{modus}",
                             "--tag", "2026-06-27", "--sonne-ab", "1.5", "--modus", modus])
                sonne = z["les_fenster_sonne"]
                if modus == "oberflaeche":
                    self.assertNotIn("beginn", sonne)
                    self.assertNotIn("gerundet", sonne)
                    self.assertEqual(sonne["ende"], math.ceil(sonne["ende_exakt_ortszeit_h"]))
                    ende_utc = f"2026-06-27T{sonne['ende'] - 2:02d}:00:00"
                    self.assertEqual(z["vorlauf_luft"]["stunden_utc"][1], ende_utc)
                else:
                    self.assertEqual(sonne["beginn"], "mitternacht")
                    self.assertEqual(z["les_ortszeit"], sonne["gerundet"])
                    self.assertEqual(sonne["gerundet"][0], 0)
                    self.assertEqual(sonne["gerundet"][1], math.ceil(sonne["exakt_ortszeit_h"][1]))
                    self.assertEqual(z["vorlauf_luft"]["stunden_utc"], ["2026-06-25T22:00:00", "2026-06-26T22:00:00"])

    def test_nur_rezept_und_spaeterer_bau(self):
        import json
        from unittest.mock import patch
        args = ["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_vorher", "--tag", "2026-06-27",
                "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe)]
        # Die reine Vorbereitung darf nicht einmal die Geometrie des Static-Drivers laden.
        with patch.object(fb, "hmax_static", side_effect=AssertionError("Geometrie zu früh geladen")):
            v = fb.main(args + ["--nur-rezept"])
        rezept = Path(v["fallrezept"]["datei"])
        vorher = rezept.read_bytes()
        self.assertFalse((rezept.parent / "INPUT").exists())
        self.reihe.write_text("{}")   # Ursprüngliches Wetter darf die spätere Rechnung nicht verändern.
        z = fb.main(["--rezept", str(rezept), "--rezept-sha256", v["fallrezept"]["sha256"]])
        self.assertEqual(rezept.read_bytes(), vorher)
        self.assertEqual(z["antrieb"]["t_max"], 32.0)
        self.assertEqual(z["fallrezept"], v["fallrezept"])
        gebaut = (rezept.parent / "INPUT" / "kc_vorher_p3d").read_bytes()
        with self.assertRaisesRegex(ValueError, "bereits gebaut"):
            fb.main(["--rezept", str(rezept)])
        self.assertEqual((rezept.parent / "INPUT" / "kc_vorher_p3d").read_bytes(), gebaut)
        self.assertEqual(json.loads((rezept.parent / "kc_vorher_fall.json").read_text())["fallrezept"], v["fallrezept"])
        with self.assertRaises(SystemExit):
            fb.main(["--rezept", str(rezept), "--bis", "20"])

    def test_rezept_vor_geometrie_und_falsche_quelle_sperrt_bau(self):
        from unittest.mock import patch
        original = fb.hmax_static
        def pruefen(p):
            self.assertTrue((self.jobs / "kc_frueh" / "kc_frueh_rezept.json").exists())
            self.assertFalse((self.jobs / "kc_frueh" / "INPUT").exists())
            return original(p)
        with patch.object(fb, "hmax_static", side_effect=pruefen):
            z = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_frueh"])
        self.assertIn("sha256", z["fallrezept"])
        v = fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_gesperrt", "--nur-rezept"])
        with open(self.static, "ab") as f:
            f.write(b"andere Quelle")
        with self.assertRaisesRegex(ValueError, "Eingaben.*verändert"):
            fb.main(["--rezept", v["fallrezept"]["datei"]])
        self.assertFalse((self.jobs / "kc_gesperrt" / "INPUT").exists())

    def test_flaechenausgabe_uebernimmt_mittelung_und_vorlauf(self):
        """LES-Bau: &surface_data_output_parameters hat dasselbe Mittelungsfenster und denselben Vorlauf wie 3D/XY."""
        import json
        p = self.jobs.parent / "palm.json"
        p.write_text(json.dumps({"output_interval_s": 3600, "averaging_interval_s": 600, "atmosphere_spinup_min": 30}))
        fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_surf_zeit",
                 "--palm-parameter", str(p)])
        p3d = (self.jobs / "kc_surf_zeit" / "INPUT" / "kc_surf_zeit_p3d").read_text()
        self.assertIn("averaging_interval = 600", p3d)
        self.assertIn("averaging_interval_surf = 600.0,", p3d)
        self.assertIn("skip_time_data_output = 1800", p3d)
        self.assertIn("skip_time_dosurf    = 1800.0,", p3d)
        self.assertIn("skip_time_dosurf_av = 1800.0,", p3d)

    def test_nicht_beides(self):
        with self.assertRaises(SystemExit):
            fb.main(["--quelle", self.static, "--jobs", str(self.jobs), "--fall", "kc_x", "--antrieb", "x.json",
                     "--antrieb-reihe", str(self.reihe)])


if __name__ == "__main__":
    unittest.main()
