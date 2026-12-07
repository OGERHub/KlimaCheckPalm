"""Ausgabekatalog (palm_ausgabe): Stufen, Belege im PALM-Katalog, Zeitmittel-Ausnahmen, Grenze von 500 Einträgen;
Katalogerzeugung (scripts/palm_katalog_erzeugen.py) an einem kleinen Quellbaum."""
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import palm_ausgabe as pa  # noqa: E402


class Katalog(unittest.TestCase):
    def test_auswahlen(self):
        s, a = pa.auswahl("standard"), pa.auswahl("all")
        for art in ("3d", "xy", "flaechen"):
            self.assertTrue(set(s[art]) <= set(a[art]))                  # alles enthält standard
            self.assertEqual(len(a[art]), len(set(a[art])))              # keine Doppelungen
        for g in ("pcm_transpirationrate", "rtm_mrt", "bio_mrt", "t_soil", "m_soil", "rtm_rad_inswdir_up", "e"):
            self.assertIn(g, s["3d"])
        self.assertIn("usm_t_surf_wall_south", a["3d"])
        self.assertNotIn("usm_t_surf_wall_south", s["3d"])
        with self.assertRaises(ValueError):
            pa.auswahl("etwas")

    def test_zeitmittel_und_grenze(self):
        for name in ("standard", "all"):
            d = pa.data_output(pa.auswahl(name))
            self.assertLessEqual(len(d), pa.DATA_OUTPUT_MAX)
            self.assertNotIn("pcm_lad_av", d)                            # PCM0002: statisch, kein Zeitmittel
            self.assertIn("pcm_transpirationrate_av", d)
            self.assertIn("rtm_rad_inswdir_up_av", d)
        self.assertNotIn("rtm_rad_net_south_av", pa.data_output(pa.auswahl("all")))

    def test_windrichtung_nicht_von_palm(self):
        # atan2(0,0) in der libmvec-Vektorfassung -> SIGFPE (Ausgabetest 07.12.2026); Leser rechnet aus u_av/v_av
        for name in pa.AUSWAHLEN:
            d = pa.data_output(pa.auswahl(name))
            self.assertFalse([g for g in d if g.startswith("wdir")], name)

    def test_usm_t_green_nur_mit_schicht(self):
        # ohne Schicht SIGSEGV in usm_data_output_3d (Ausgabetest 07.12.2026)
        a = pa.auswahl("all")["3d"]
        self.assertNotIn("usm_t_green_up", a)
        self.assertIn("usm_t_green_0_up", a)

    def test_minimal_und_stufen(self):
        m = pa.auswahl("minimal")
        self.assertEqual(m["flaechen"], [])
        for g in ("tsurf*_xy", "ta_2m*_xy", "wspeed_10m*_xy"):
            self.assertIn(g, m["xy"])
        self.assertEqual(set(m["3d"]), {"rtm_mrt", "rtm_rad_inswdir_up", "t_soil"})
        self.assertEqual(pa.STUFEN["oberflaeche"], ("minimal",))
        self.assertEqual(pa.STUFEN["les"], ("standard", "all"))
        self.assertEqual(pa.INTERVALL_VORGABE_S, 3600.0)                 # Festlegung 06.12.2026: 1 h

    def test_jede_groesse_belegt(self):
        for name in pa.AUSWAHLEN:
            self.assertEqual(pa.unbelegt(pa.auswahl(name)), [], name)
        self.assertEqual(pa.doku_name("usm_t_wall_2_south_av"), "usm_t_wall_<k>_<d>")
        self.assertEqual(pa.doku_name("rtm_rad_net_up"), "rtm_rad_net_<d>")
        self.assertEqual(pa.herkunft("theta"), "palm_doku")
        self.assertTrue(pa.herkunft("bio_utci*_xy").startswith("quelltext: biometeorology_mod.f90"))
        self.assertIsNone(pa.herkunft("gibt_es_nicht"))
        q = pa.katalog()["quelle"]
        self.assertEqual(q["palm_version"], "25.10.1")
        self.assertIn("plant_canopy_parameters", pa.katalog()["parameter"])

    def test_aufloesen(self):
        a, b = pa.aufloesen(None, "les", pflanzen=True)
        self.assertEqual((b["stufe"], b["ausgelassen"], b["zeitmittel"]), ("standard", [], True))
        self.assertEqual(b["data_output"], len(pa.data_output(a)))
        a, b = pa.aufloesen(None, "oberflaeche", pflanzen=True)
        self.assertEqual((b["stufe"], b["flaechen"], b["zeitmittel"]), ("minimal", 0, False))
        a, b = pa.aufloesen("all", "les", pflanzen=False)
        self.assertNotIn("pcm_lad", a["3d"])
        self.assertNotIn("rtm_rad_pc_insw", a["3d"])
        self.assertNotIn("rtm_rad_vol_sw", a["3d"])
        self.assertEqual({x["groesse"] for x in b["ausgelassen"]}, set(pa.VEGETATION) | set(pa.STRAHLUNG_KRONEN))
        with self.assertRaises(ValueError):
            pa.aufloesen("all", "oberflaeche", pflanzen=True)

    def test_p3d_setzen(self):
        vorher = (" &initialization_parameters\n    dz = 2.0,\n /\n &runtime_parameters\n"
                  "    data_output         = 'u_xy', 'v_xy',\n                          'theta_xy',\n"
                  "    ! Kommentar\n    data_output_masks(1,:) = 'u', 'u_av',\n /\n"
                  " &radiation_parameters\n    radiation_scheme = 'clear-sky',\n /\n")
        a = pa.auswahl("standard")
        nach = pa.p3d_setzen(vorher, a, 3600.0)
        self.assertIn("data_output_masks(1,:) = 'u', 'u_av',", nach)
        self.assertNotIn("'v_xy',\n                          'theta_xy',", nach)
        self.assertIn("'pcm_lad'", nach)
        self.assertEqual(nach.count("&surface_data_output_parameters"), 1)
        self.assertIn("mrt_minlevel         = 0,", nach)                  # int(1,099 / 2)
        self.assertEqual(pa.p3d_setzen(nach, a, 3600.0), nach)            # zweimal gesetzt, gleiches Ergebnis
        # Mittelungsfenster und Vorlauf der Flächenausgabe folgen &runtime_parameters (gleicher Zeitbezug):
        mit_zeit = vorher.replace(" &runtime_parameters\n",
                                  " &runtime_parameters\n    averaging_interval = 600.0,\n"
                                  "    skip_time_data_output = 1800.0,\n")
        nach_zeit = pa.p3d_setzen(mit_zeit, a, 3600.0)
        self.assertIn("averaging_interval_surf = 600.0,", nach_zeit)
        self.assertIn("skip_time_dosurf    = 1800.0,", nach_zeit)
        self.assertIn("skip_time_dosurf_av = 1800.0,", nach_zeit)
        with self.assertRaises(ValueError):
            pa.p3d_setzen(" &runtime_parameters\n /\n", a, 3600.0)

    def test_namelist(self):
        n = pa.namelist_flaechen(pa.auswahl(), 1800)
        self.assertIn("&surface_data_output_parameters", n)
        self.assertIn("to_netcdf           = .T.", n)
        self.assertNotIn("'albedo_av'", n)
        self.assertTrue(pa.namelist_data_output(pa.auswahl()).lstrip().startswith("data_output"))


class Erzeugen(unittest.TestCase):
    def test_kleiner_quellbaum(self):
        spec = importlib.util.spec_from_file_location(
            "palm_katalog_erzeugen", Path(__file__).resolve().parents[2] / "scripts/palm_katalog_erzeugen.py")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as tmp:
            palm = Path(tmp) / "palm_x"
            doku = palm / mod.DOKU
            (doku / "namelists").mkdir(parents=True)
            (doku / "output_quantities").mkdir()
            (palm / "VERSION").write_text("25.10.1\n")
            (doku / "namelists/plant_canopy_parameters.yml").write_text(
                "canopy_drag_coeff:\n  category: Physics\n  type: R\n  default:\n    value: 0.15\n"
                "  description:\n    short: Drag coefficient.\n    long: lang\n")
            (doku / "namelists/surface_data_output_parameters.yml").write_text(
                "data_output_surf:\n  category: Data Output\n  type: C*100\n  default:\n    value:\n"
                "  description:\n    short: List.\n    long: |\n"
                "      | Quantity name | Meaning | SI-Unit |\n      | :--- | :--- | :--- |\n"
                "      | shf | sensible heat flux | W m-2 |\n")
            (doku / "output_quantities/output_quantities.yml").write_text(
                "theta:\n  scope: [palm_core]\n  type: [3d-array]\n  si-unit: K\n"
                "  description: potential temperature\n  remarks: ''\n")
            k = mod.erzeugen(palm)
            self.assertEqual(k["parameter"]["plant_canopy_parameters"]["canopy_drag_coeff"]["vorgabe"], 0.15)
            self.assertEqual(k["ausgabe"]["theta"]["einheit"], "K")
            self.assertEqual(k["flaechenausgabe"], {"shf": {"kurz": "sensible heat flux", "einheit": "W m-2"}})
            self.assertEqual(len(k["quelle"]["dateien"]), 3)
            self.assertEqual(mod.text(k), mod.text(mod.erzeugen(palm)))   # gleiche Quellen, gleiche Datei
            json.loads(mod.text(k))


if __name__ == "__main__":
    unittest.main()
