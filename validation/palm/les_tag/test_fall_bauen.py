"""Fallbau aus einem Standort im Speicher (braucht netCDF4 und pyproj, z. B. PALM-meteo-venv).

  python3 -m unittest validation/palm/les_tag/test_fall_bauen.py
"""
import sys
import json
import re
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

HAND = ["--boden-quelle", "handwert", "--boden-tief-c", "10", "--boden-begruendung", "Testwert"]

X0, Y0 = 353178.21170726605, 5646128.835808505


def hof():
    ny, nx = 30, 40
    geb = np.zeros((ny, nx)); geb[2:8, 3:10] = 12.0          # Gebäude im Nordwesten
    boden = np.full((ny, nx), 4); boden[geb > 0] = 0
    her = np.full((ny, nx), 3); her[geb > 0] = 2
    boden[ny - 1 - 10, 25] = 3                                 # Stammzelle des Baums offen (Rasen), A3 28.12.2026
    return Standort("hof", 50.95, 6.91, 25832, X0, Y0, 1.0, geb, boden, her,
                    [Baum(X0 + 25.5, Y0 + 10.5, 10.0, 3.0, 3.0, "mittel", "test")])


class PaketStatic(unittest.TestCase):
    def test_abgebrochener_bau_raeumt_eigene_reste(self):
        """Neuer Bauversuch ohne <fall>_fall.json entfernt die Reste des abgebrochenen Baus (creu 27.12.2026); der
        zweite Versuch meldet wieder den eigentlichen Fehler, nicht „Exportziel bereits vorhanden“."""
        from unittest import mock
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            schreibe_paket(hof(), r / "paket")
            argv = ["--paket", str(r / "paket"), "--jobs", str(r / "jobs"), "--fall", "kc_abbruch",
                    "--modus", "oberflaeche", "--von", "8", "--bis", "10"]
            with mock.patch.object(fb, "wasser_tagesmittel", side_effect=RuntimeError("Fehler nach dem Domainexport")), \
                 mock.patch.object(fb, "wasser_aus_antrieb", side_effect=RuntimeError("Fehler nach dem Domainexport")):
                for versuch in range(2):
                    with self.subTest(versuch=versuch), self.assertRaisesRegex(RuntimeError, "nach dem Domainexport"):
                        fb.main(argv)
            job = r / "jobs" / "kc_abbruch"
            self.assertTrue((job / "kc_abbruch_domain.nc").is_file())
            self.assertTrue((job / "kc_abbruch_rezept.json").is_file())
            f = fb.main(argv)                                    # danach baut derselbe Fall durch
            self.assertEqual(f["fall"], "kc_abbruch")
            vorher = (job / "kc_abbruch_domain.nc").stat().st_mtime_ns
            self.assertEqual(fb.bau_reste_entfernen(job, "kc_abbruch"), [])   # fertig gebaut: nichts entfernen
            self.assertEqual((job / "kc_abbruch_domain.nc").stat().st_mtime_ns, vorher)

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
                        self.assertNotIn("dt_averaging_input_pr", text)                   # LES unverändert
                        self.assertRegex(text, r"\bturbulence_closure\s*= '1.5-order-dai',")
                        yaml = (job / "les.yaml").read_text()
                        self.assertIn("    dz: 2", yaml)
                        self.assertIn("[293.1500, 292.1500", yaml)
                        self.assertIn("[0.2000, 0.2000", yaml)
                    else:
                        self.assertRegex(text, r"\baveraging_interval_pr\s*= 900,")
                        self.assertRegex(text, r"\bdt_averaging_input_pr\s*= 60\.0,")    # nicht jeder Schritt (28.12.)
                        self.assertIn("293.15, 292.15, 291.15", text)
                        self.assertRegex(text, r"\bsoil_moisture\s*= 0\.2,")

    def test_startfeuchte_ueber_saettigung(self):
        """B10 (creu 28.12.2026): Eingabe bleibt erlaubt, gerechnet wird mit der Sättigung des Bodentyps."""
        from klimacheck_core.boden import M_SAT
        from klimacheck_core.standort import schreibe_paket
        from klimacheck_web.sprachmodul import fallanpassungstexte
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            schreibe_paket(hof(), r / "paket")
            datei = r / "parameter.json"
            datei.write_text(json.dumps({"soil_moisture": [0.55] * 8}))   # Grenze der Eingabe 0,6
            f = fb.main(["--paket", str(r / "paket"), "--jobs", str(r / "jobs"), "--fall", "nass",
                         "--modus", "oberflaeche", "--von", "8", "--bis", "10", "--palm-parameter", str(datei)])
            b = f["boden"]
            sat = M_SAT[b["bodentyp"]]
            self.assertEqual(b["feuchte_m3m3"], [0.55] * 8)
            self.assertLess(sat, 0.55)
            self.assertEqual(b["feuchte_gerechnet_m3m3"], [sat] * 8)
            self.assertTrue(b["feuchte_begrenzt"])
            self.assertIn("msg.case_build.soil_moisture_capped", [m["code"] for m in f["palm_anpassungen"]])
            self.assertTrue(any("Sättigung" in t for t in fallanpassungstexte(f, "de")))
            self.assertTrue(any("saturation" in t for t in fallanpassungstexte(f, "en")))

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

    def test_legacy_puffer_verschiebt_ursprung_und_lage(self):
        """Korrektur 22.12.2026 (C2, Legacy-Pfad --quelle): puffer_static setzt origin_lat/lon an dieselbe neue
        Ecke wie origin_x/y."""
        with tempfile.TemporaryDirectory() as tmp:
            quelle, ziel = str(Path(tmp) / "q_static"), str(Path(tmp) / "p_static")
            fb.paket_static(ausschneiden(hof(), 0, 30, 0, 40), quelle, 180.0, 0, 0, 0, "2026-07-20 06:00:00 +00")
            with Dataset(quelle) as q:
                alt = (q.origin_lat, q.origin_lon)
            fb.puffer_static(quelle, ziel, 180.0, 24.0, 24.0, 12.0)
            with Dataset(ziel) as nc:
                x, y = Transformer.from_crs("EPSG:4326", f"EPSG:{fb.EPSG}", always_xy=True).transform(
                    nc.origin_lon, nc.origin_lat)
                self.assertAlmostEqual(x, nc.origin_x, delta=0.01)
                self.assertAlmostEqual(y, nc.origin_y, delta=0.01)
                self.assertNotEqual((nc.origin_lat, nc.origin_lon), alt)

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
        # DECISIONS 21.12., Entscheidung 1: Direktaufruf setzt von 8 und sonne_ab leer; Schalter unverändert.
        # DECISIONS 21.12., S0-9 ändert daran nichts: ohne --sonne-ab bleibt das feste Fenster 8–18 Uhr.
        # DECISIONS W3 (creu 23.12.2026): Pufferstufe entfällt, Faktor Vorgabe 2,0 wie auf allen Wegen (vorher None).
        a, _, _ = fb._entwurf(["--quelle", "x", "--jobs", "y", "--fall", "kc_x"])
        self.assertEqual((a.von, a.bis, a.sonne_ab, a.puffer, a.ohne_winddamp, a.unvollstaendige_baeume_weglassen),
                         (8, 18, None, 2.0, False, False))
        self.assertFalse(hasattr(a, "stufe"))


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


class SchmalerRand(unittest.TestCase):
    """Oberflächenrechnung ohne Windpuffer (Teil 4a-B, creu 25.12.2026): Rasen = max(2 m, 10 m − Umgebung) je Seite,
    Zusatzzellen für Zerlegung und gerade Punktzahl in den Rasen; Kern = ausgewertete Fläche."""

    def bauen(self, r, fall, *extra, paket=None):
        return fb.main(["--paket", str(paket or r / "paket"), "--jobs", str(r / "jobs"), "--fall", fall,
                        "--modus", "oberflaeche", "--von", "8", "--bis", "10", *extra])

    def test_ganzes_gebiet_ausgewertet_zehn_meter(self):
        from klimacheck_core.domain import rand_oberflaeche
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            s = hof()
            s.gebaeude_hoehe[0:5, 0:5] = 10.0                 # Haus direkt an der Nordwestecke des Pakets
            s.boden_code[0:5, 0:5] = 0
            schreibe_paket(s, r / "paket")
            f = self.bauen(r, "rand")
            self.assertIsNone(f["puffer_m"])
            erwartet = rand_oberflaeche((30, 40), 1.0, {"nord": 0, "sued": 0, "west": 0, "ost": 0}, fb.VIELFACHES)
            self.assertEqual(f["rand_oberflaeche"]["zellen"], erwartet["zellen"])
            self.assertEqual(f["rand_oberflaeche"]["regel_zellen"], {k: 10 for k in ("west", "sued", "ost", "nord")})
            self.assertEqual(f["puffer"]["zellen"], erwartet["zellen"])
            n = erwartet["zellen"]
            self.assertEqual(f["zellen"][:2], [40 + n["west"] + n["ost"], 30 + n["sued"] + n["nord"]])
            self.assertEqual(f["zellen"][0] % 8, 0)
            kern = np.load(r / "jobs" / "rand" / "rand_kern.npy")
            self.assertEqual(int(kern.sum()), 30 * 40)        # ganzes Paket ausgewertet
            with Dataset(r / "jobs" / "rand" / "INPUT" / "rand_static") as nc:
                h = np.ma.filled(nc["buildings_2d"][:], 0.0)
            self.assertEqual(float(np.nanmax(h[:, :2])), 0.0)  # außen nur Rasen, kein Haus am zyklischen Rand
            self.assertEqual(float(np.nanmax(h[-2:, :])), 0.0)
            self.assertEqual(float(np.nanmax(h)), 12.0)
            rz = json.loads((r / "jobs" / "rand" / "rand_rezept.json").read_text())["rechnung"]
            self.assertEqual(rz["puffer"], 0.0)

    def test_umgebung_zaehlt_mit(self):
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            schreibe_paket(hof(), r / "paket")
            kopf = json.loads((r / "paket" / "paket.json").read_text())
            kopf["dynamik_ausdehnung"] = [6, 24, 6, 34]        # Kern 18 × 28, 6 Zellen echte Umgebung je Seite
            (r / "paket" / "paket.json").write_text(json.dumps(kopf))
            f = self.bauen(r, "ring", "--kontext", "6")
            self.assertEqual(f["rand_oberflaeche"]["umgebung_m"], {k: 6.0 for k in ("west", "sued", "ost", "nord")})
            self.assertEqual(f["rand_oberflaeche"]["regel_zellen"], {k: 4 for k in ("west", "sued", "ost", "nord")})
            kern = np.load(r / "jobs" / "ring" / "ring_kern.npy")
            self.assertEqual(int(kern.sum()), 18 * 28)
            g = self.bauen(r, "ring_gross", "--kontext", "30")  # mehr Umgebung, als das Paket hat: nur 6 Zellen
            self.assertEqual(g["rand_oberflaeche"]["regel_zellen"], {k: 4 for k in ("west", "sued", "ost", "nord")})

    def test_alter_windpuffer_baut_unveraendert(self):
        """Oberfläche mit Faktor ab 0,25 (alte Rezepte, Vergleichsrechnung): Windpuffer wie bisher, kein Rand."""
        from klimacheck_core import fallrezept
        from klimacheck_core.standort import schreibe_paket
        with tempfile.TemporaryDirectory() as tmp:
            r = Path(tmp)
            schreibe_paket(hof(), r / "paket")
            e = dict(paket=str(r / "paket"), quelle=None, szenario=None, antrieb=None, antrieb_reihe=None)
            (r / "jobs" / "alt").mkdir(parents=True)
            d = fallrezept.vorbereiten(fall="alt", jobs=r / "jobs", eingaben=e,
                                       werte={"modus": "oberflaeche", "puffer": 2.0, "von": 8, "bis": 10,
                                              "utc_versatz": 2}, oberflaeche_windpuffer=True)
            self.assertEqual(d["rechnung"]["puffer"], 2.0)
            datei = fallrezept.speichern(d)
            f = fb.main(["--rezept", str(datei), "--rezept-sha256", fallrezept.sha256(datei)])
            self.assertIsNone(f["rand_oberflaeche"])
            self.assertEqual(f["puffer_m"]["luv"], 2.0 * f["h_max_m"])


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

    def test_oberflaeche_profilabtastung_auch_bei_kurzem_intervall(self):
        """dt_averaging_input_pr: 60 s, höchstens die Hälfte von averaging_interval_pr (PAC0108, creu 28.12.2026)."""
        import re
        from klimacheck_core import palm_parameter
        self.assertEqual(palm_parameter.profil_abtastung(3600), 60.0)
        self.assertEqual(palm_parameter.profil_abtastung(120), 60.0)
        self.assertEqual(palm_parameter.profil_abtastung(60), 30.0)
        for intervall, mittel, erwartet in ((3600, 3600, 60), (300, 60, 30), (60, 20, 10)):
            with self.subTest(mittel=mittel):
                vorlage = (" &runtime_parameters\n    dt_data_output      = 3600.0,\n"
                           "    dt_dopr             = 3600.0, averaging_interval_pr = 3600.0,\n"
                           "    dt_averaging_input_pr = 60.0,\n /\n")
                text = palm_parameter.namelist(vorlage, {"output_interval_s": intervall, "averaging_interval_s": mittel},
                                               "oberflaeche", 86400)
                wert = float(re.search(r"\bdt_averaging_input_pr\s*=\s*([0-9.]+)", text)[1])
                self.assertEqual(wert, erwartet)
                self.assertLess(wert, mittel)
                self.assertEqual(text.count("dt_averaging_input_pr"), 1)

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
                       "wind_gemessen": 2.0, "p_hpa": 993.0, "sw_global": sw, "sw_dif": sw / 4, "lw": 400.0})
        self.reihe = d / "r_protokoll.json"
        # eigene Messreihe mit Zuordnung (Festlegung 6, 22.12.2026); ohne Paket hat der Fall keine Zelle, daher
        # nennen die Bauaufrufe die Bodenquelle ausdrücklich (HAND); ohne boden_quelle bricht der Fallbau ab
        # (Pflichtfeld, msg.case_build.soil_source_required, keine Vorauswahl im Fallbau)
        self.reihe.write_text(json.dumps({"richtung": 180.0, "stunden": st, "standort": "hof",
                                          "station_lage": {"breite": 50.95, "laenge": 6.91},
                                          "zelle_3034": {"rechtswert": 3790500, "hochwert": 2691500},
                                          "messhoehen_m": {"wind": 10.0, "t": 2.0}}))
        self.jobs = d / "jobs"

    def tearDown(self):
        self.tmp.cleanup()

    def test_les_mit_strahlung(self):
        import json
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_r", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe), *HAND,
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

    def test_legacy_lage_in_namelist_fallangaben_und_static_gleich(self):
        """Nachauftrag 22.12.2026 (K4): Legacy-Pfad --quelle, puffer_static gibt die neue Ecke zurück; Namelist
        (longitude/latitude), fall.json (origin_lat/lon) und Static (origin_lat/lon) tragen dieselben Werte."""
        import re
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_lage", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "10", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND])
        job = self.jobs / "kc_lage"
        m = re.search(r"longitude\s*=\s*([-0-9.eE]+),\s*latitude\s*=\s*([-0-9.eE]+)",
                      (job / "INPUT" / "kc_lage_p3d").read_text())
        with Dataset(job / "INPUT" / "kc_lage_static") as nc:
            static = (float(nc.origin_lat), float(nc.origin_lon))
        with Dataset(self.static) as q:
            alt = (float(q.origin_lat), float(q.origin_lon))
        self.assertEqual((z["origin_lat"], z["origin_lon"]), static)
        self.assertEqual((float(m.group(2)), float(m.group(1))), static)
        self.assertNotEqual(static, alt)                    # Puffer verschiebt die Ecke

    def test_rans_tkel_baut_konstante_profile_und_keinen_dynamischen_treiber(self):
        bau = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_rans",
                       "--tag", "2026-06-27", "--von", "8", "--bis", "18", "--modus", "rans",
                       "--antrieb-reihe", str(self.reihe), *HAND])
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

    @staticmethod
    def namelist_liste(text, name):
        """Werte einer Namelist-Zuweisung, auch über Folgezeilen."""
        import re
        m = re.search(rf"^\s*{name}\s*=\s*((?:[-0-9.]+,\s*)+)", text, re.M)
        return [float(v) for v in m.group(1).replace("\n", " ").split(",") if v.strip()]

    def test_boden_und_windprofil_oberflaeche_und_rans(self):
        """S0-5/S0-6: Handwert → Exponentialprofil für Schichten und Rand; Windprofil = antrieb._profile;
        Tiefenwert (deep_soil_temperature_c) überschreibt den Rand."""
        from klimacheck_core import boden
        from klimacheck_core.antrieb import SimpleForcing, windprofil_namelist
        for modus in ("oberflaeche", "rans"):
            with self.subTest(modus=modus):
                fall = f"kc_boden_{modus}"
                z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "18", "--modus", modus, "--antrieb-reihe", str(self.reihe), *HAND])
                text = (self.jobs / fall / "INPUT" / f"{fall}_p3d").read_text()
                b = z["boden"]
                # Handwert: T(z) = T_tief + (T_oben − T_tief)·exp(−z/d), T_oben = 24-h-Mittel der Vorlauf-Luft
                d = boden.waermeleitung(b["bodentyp"], 0.25)["daempfungstiefe_m"]
                self.assertEqual((b["verfahren"], b["t_tief_c"], b["begruendung"]), ("handwert", 10.0, "Testwert"))
                np.testing.assert_allclose(b["schichten_k"], [10.0 + (b["t_oben_c"] - 10.0) * math.exp(-zz / d) + 273.15
                                                              for zz in boden.SCHICHTMITTEN_M], atol=0.006)
                self.assertEqual(self.namelist_liste(text, "soil_temperature"), b["schichten_k"])
                self.assertEqual(self.namelist_liste(text, "deep_soil_temperature"), [b["rand_k"]])
                self.assertEqual(b["bodentyp"], boden.bodentyp(self.static)[0])
                f = SimpleForcing(**{k: z["antrieb"][k] for k in ("wind_10m", "richtung", "z0")})
                w = windprofil_namelist(f)
                self.assertEqual(self.namelist_liste(text, "uv_heights"), [round(h, 1) for h in w["z"]])
                np.testing.assert_allclose(self.namelist_liste(text, "u_profile"), w["u"], atol=5e-5)
                np.testing.assert_allclose(self.namelist_liste(text, "v_profile"), w["v"], atol=5e-5)
                self.assertEqual(self.namelist_liste(text, "u_profile")[0], 0.0)
                self.assertIn("ug_surface", text)
                if modus == "oberflaeche":       # flow_statistics nicht in jedem Schritt (creu 28.12.2026)
                    self.assertRegex(text, r"\baveraging_interval_pr\s*= 3600\.0, *\n\s*dt_averaging_input_pr\s*= 60\.0,")
                else:                            # RANS unverändert
                    self.assertNotIn("dt_averaging_input_pr", text)
                    self.assertRegex(text, r"\baveraging_interval_pr\s*= 0\.0,")
        datei = self.jobs / "tief.json"
        datei.write_text(json.dumps({"deep_soil_temperature_c": 9.0}))
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_boden_tief", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND,
                     "--palm-parameter", str(datei)])
        text = (self.jobs / "kc_boden_tief" / "INPUT" / "kc_boden_tief_p3d").read_text()
        self.assertEqual(self.namelist_liste(text, "deep_soil_temperature"), [282.15])
        self.assertEqual(self.namelist_liste(text, "soil_temperature"), z["boden"]["schichten_k"])
        self.assertEqual(z["boden"]["experteneinstellung_hat_vorrang"], ["deep_soil_temperature_c"])

    def test_boden_les_try_lauf_acht_werte(self):
        """S0-5: Bodenquelle try beim TRY-Lauf → Welle aus seiner Gesamtreihe; LES-Treiber mit acht Werten,
        Rand = unterste Schicht."""
        from datetime import datetime, timedelta
        from unittest import mock
        from klimacheck_core import boden
        from klimacheck_core.palm_parameter import BODENTIEFEN_M, _yaml_bodenprofil
        daten = Path(self.tmp.name) / "daten"
        ordner = daten / "gemeinsam" / "klima" / "try" / "508068087732" / "reihen" / "g"
        ordner.mkdir(parents=True)
        quelle = {"art": "TRY", "datei": "TRY2015_508068087732_Somm.dat", "sha256": "x"}
        t0 = datetime(2015, 1, 1, 1)
        welle = [{"modellzeit": (t0 + timedelta(hours=i)).isoformat(),
                  "t_c": 9.5 + 9.0 * math.cos(2 * math.pi * (i // 24 + 0.5 - 198.0) / 365)} for i in range(8760)]
        (ordner / "g_protokoll.json").write_text(json.dumps({"quelle": quelle, "gesamt": True, "stunden": welle}))
        lauf = json.loads(self.reihe.read_text())
        lauf["quelle"] = quelle
        self.reihe.write_text(json.dumps(lauf))
        with mock.patch.dict("os.environ", {"KC_DATEN": str(daten)}):
            z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_boden_les", "--tag",
                         "2026-06-27", "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe),
                         "--boden-quelle", "try"])
        b = z["boden"]
        self.assertEqual((b["verfahren"], b["bodenquelle"], b["reihe"]["art"], b["bodenquelle_herkunft"]),
                         ("jahreswelle", "try", "try_gesamtreihe_des_laufs", "rezept"))
        self.assertAlmostEqual(b["t_max_tag"], 198.0, places=6)
        self.assertEqual(b["vorlauf_beginn_utc"], "2026-06-26T06:00:00")
        d = boden.waermeleitung(b["bodentyp"], 0.25)["daempfungstiefe_m"]
        tag = boden.tag_im_jahr(datetime(2026, 6, 26, 6))
        erwartet = [round(boden.welle_c(zz, tag, 9.5, 9.0, 198.0, d) + 273.15, 2) for zz in BODENTIEFEN_M]
        np.testing.assert_allclose(b["schichten_k"], erwartet, atol=0.011)
        self.assertEqual((b["rand_tiefe_m"], b["rand_k"]), (None, b["schichten_k"][-1]))
        temperatur, tiefen = _yaml_bodenprofil((self.jobs / "kc_boden_les" / "kc_boden_les.yaml").read_text(), "soil_t")
        self.assertEqual(tiefen, list(BODENTIEFEN_M))
        self.assertEqual(temperatur, b["schichten_k"])

    def test_oberflaeche_ohne_strahlung(self):
        import json
        k = {"version": 1, "domain": "hof", "zweck": "Vorbereitete Frage", "tags": ["test"]}
        snapshot = self.jobs.parent / "kennzeichnung.json"
        snapshot.write_text(json.dumps(k))
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_o", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND,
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
                       "wind_gemessen": 2.0, "p_hpa": 990.0 + (i % 3), "sw_global": 0.0, "sw_dif": 0.0, "lw": 400.0})
        # eigene Messreihe mit Zuordnung (Festlegung 6, 22.12.2026); ohne Paket hat der Fall keine Zelle, daher
        # nennen die Bauaufrufe die Bodenquelle ausdrücklich (HAND); ohne boden_quelle bricht der Fallbau ab
        # (Pflichtfeld, msg.case_build.soil_source_required, keine Vorauswahl im Fallbau)
        self.reihe.write_text(json.dumps({"richtung": 180.0, "stunden": st, "standort": "hof",
                                          "station_lage": {"breite": 50.95, "laenge": 6.91},
                                          "zelle_3034": {"rechtswert": 3790500, "hochwert": 2691500},
                                          "messhoehen_m": {"wind": 10.0, "t": 2.0}}))
        nach_zeit = {datetime.fromisoformat(s["utc"]): s for s in st}
        for modus, beginn in (("les", datetime(2026, 6, 27, 6)), ("oberflaeche", datetime(2026, 6, 27, 16))):
            with self.subTest(modus=modus):
                fall = f"kc_s0_{modus}"
                z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "18", "--modus", modus, "--antrieb-reihe", str(self.reihe), *HAND,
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
            z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_s0_rans", "--tag", "2026-06-27",
                         "--von", "8", "--bis", "18", "--modus", "rans", "--antrieb-reihe", str(self.reihe), *HAND])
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
                z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND,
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
        ideal = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_s0_ideal",
                         "--tag", "2026-06-27", "--von", "8", "--bis", "18", "--vorlauf-verfahren", "wettergang"])
        self.assertEqual((ideal["druck"]["quelle"], ideal["druck"]["p_boden_pa"]), ("idealtag_1000hpa", 100000.0))
        self.assertEqual((ideal["vorlauf_luft"]["verfahren"], ideal["vorlauf_luft"]["verfahren_herkunft"]),
                         ("wettergang", "rezept"))
        self.assertEqual(ideal["antrieb"]["p_boden"], 100000.0)
        # Idealtag ohne Angabe: Vorgabe extreme, trifft Tmin/Tmax des periodischen Tagesgangs
        ideal = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_s0_ideal_vorgabe",
                         "--tag", "2026-06-27", "--von", "8", "--bis", "18"])
        v = ideal["vorlauf_luft"]
        self.assertEqual((v["verfahren"], v["verfahren_herkunft"]), ("extreme", "vorgabe_antriebsart"))
        self.assertAlmostEqual(v["formel_t_min_c"], ideal["antrieb"]["t_min"], delta=0.01)
        self.assertAlmostEqual(v["formel_t_max_c"], ideal["antrieb"]["t_max"], delta=0.01)
        # LES und RANS: Beginn 00:00 Ortszeit des Lauftags, Ende Sonnenuntergang (1,5°), Vorlauf 24 h davor (Vortag
        # 00–00 Uhr); Projektleiter 22.12.2026. Oberflächenmodus: reiner Vorlauf 24 h bis Sonnenuntergang, ohne Beginn.
        for modus in ("les", "rans", "oberflaeche"):
            with self.subTest(sonnenfenster=modus):
                z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", f"kc_s0_sonne_{modus}",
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
        args = ["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_vorher", "--tag", "2026-06-27",
                "--von", "8", "--bis", "18", "--antrieb-reihe", str(self.reihe), *HAND]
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
            z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_frueh"])
        self.assertIn("sha256", z["fallrezept"])
        v = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_gesperrt", "--nur-rezept"])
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
        fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_surf_zeit",
                 "--palm-parameter", str(p)])
        p3d = (self.jobs / "kc_surf_zeit" / "INPUT" / "kc_surf_zeit_p3d").read_text()
        self.assertIn("averaging_interval = 600", p3d)
        self.assertIn("averaging_interval_surf = 600.0,", p3d)
        self.assertIn("skip_time_data_output = 1800", p3d)
        self.assertIn("skip_time_dosurf    = 1800.0,", p3d)
        self.assertIn("skip_time_dosurf_av = 1800.0,", p3d)

    def test_zuordnung_pflicht_und_standortfremd(self):
        """Festlegung 6 (22.12.2026): eigene Messreihe ohne Standort/Stationslage bricht ab; andere Zelle als der Fall
        = standortfremd, gekennzeichnet in fall.json; Windmesshöhe 8 m als Bezugshöhe, wind_10m aus dem Log-Profil."""
        import json
        import math
        from klimacheck_core.meldungen import Meldung
        from klimacheck_core.standort import lage_aus_paket, schreibe_paket
        roh = json.loads(self.reihe.read_text())
        ohne = {k: v for k, v in roh.items() if k not in ("standort", "station_lage", "zelle_3034")}
        self.reihe.write_text(json.dumps(ohne))
        argv = ["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--tag", "2026-06-27", "--von", "8", "--bis", "18",
                "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND]
        with self.assertRaises(Meldung) as m:
            fb.main(argv + ["--fall", "kc_ohne_lage"])
        self.assertEqual(m.exception.code, "msg.forcing.series_location_required")
        s = hof()
        s.baeume = []
        paket = Path(self.tmp.name) / "paket"
        schreibe_paket(s, paket)
        zelle = lage_aus_paket(paket)["zelle_3034"]
        for name, z, fremd in (("kc_fremd", {"rechtswert": zelle["rechtswert"] + 1000, "hochwert": zelle["hochwert"]}, True),
                               ("kc_eigen", zelle, False)):
            with self.subTest(name=name):
                lage = {"rechtswert": z["rechtswert"], "hochwert": z["hochwert"], "epsg": 3034}   # passend zur Zelle (K2)
                self.reihe.write_text(json.dumps({**roh, "zelle_3034": z, "station_lage": lage,
                                                  "messhoehen_m": {"wind": 8.0, "t": 2.0}}))
                f = fb.main(["--paket", str(paket), "--jobs", str(self.jobs), "--fall", name, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "10", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe),
                             *HAND])
                gespeichert = json.loads((self.jobs / name / f"{name}_fall.json").read_text())
                self.assertEqual(gespeichert["antrieb_zuordnung"]["standortfremd"], fremd)
                self.assertEqual(gespeichert["antrieb_zuordnung"]["kennzeichnung"], "standortfremd" if fremd else None)
                self.assertEqual(gespeichert["antrieb_reihe"]["standortfremd"], fremd)
                self.assertEqual(gespeichert["zelle_3034"], zelle)
                a = f["antrieb"]
                self.assertEqual(a["wind_hoehe_m"], 8.0)
                self.assertEqual(a["wind_hoehe_herkunft"], "Messreihe, messhoehen_m.wind")
                self.assertAlmostEqual(a["wind_10m"], a["wind_in_bezugshoehe"] * math.log(10.0 / a["z0"]) /
                                       math.log(8.0 / a["z0"]), places=9)
                if name == "kc_eigen":
                    self._profil_wie_gerechnet(name, gespeichert["antrieb"])

    def _profil_wie_gerechnet(self, fall, a):
        """Korrektur 22.12.2026 (B7): fall_profile baut aus fall.json den gerechneten Antrieb; bei 8 m Messhöhe geht
        das Log-Profil durch den Wert in 8 m, in 10 m steht wind_10m (keine zweite Umrechnung, kein Abbruch)."""
        import math
        sys.path.insert(0, str(HIER.parents[2] / "web"))
        from klimacheck_web.speicher import Konfig, Speicher
        r = Path(self.tmp.name)
        sp = Speicher(Konfig(pakete=r, szenarien=r, jobs=self.jobs, palm_arbeit=r, daten=r,
                             protokoll=r / "web.jsonl", batches=r / "batches"), lader=lambda _o=None: None)
        p = sp.fall_profile(fall)
        z, w = p["z_m"], p["wind"][0]
        w8, z0 = a["wind_in_bezugshoehe"], a["z0"]
        for i, h in enumerate(z):
            if z0 < h <= a.get("z_log_max", 200.0):
                self.assertAlmostEqual(w[i], round(w8 * math.log(h / z0) / math.log(8.0 / z0), 2), places=6, msg=h)
        self.assertAlmostEqual(w[z.index(10.0)], round(a["wind_10m"], 2), places=6)

    def test_windhoehe_fehlt_annahme_vermerkt(self):
        """Korrektur 22.12.2026 (A3): Reihe ohne Windmesshöhe → 10 m als vermerkte Annahme in fall.json."""
        roh = json.loads(self.reihe.read_text())
        roh.pop("messhoehen_m")
        self.reihe.write_text(json.dumps(roh))
        fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_ohne_hoehe", "--tag", "2026-06-27",
                 "--von", "8", "--bis", "10", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe), *HAND])
        a = json.loads((self.jobs / "kc_ohne_hoehe" / "kc_ohne_hoehe_fall.json").read_text())["antrieb"]
        self.assertEqual(a["wind_hoehe_m"], 10.0)
        self.assertIn("Annahme 10 m", a["wind_hoehe_herkunft"])
        self.assertEqual(a["wind_10m"], a["wind_in_bezugshoehe"])

    def test_bodenquelle_beim_idealtag_abgelehnt(self):
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as m:
            fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_ideal_boden", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--boden-quelle", "try"])
        self.assertEqual(m.exception.code, "msg.case_build.soil_source_ideal_day")

    def test_bodenquelle_fehlt_abgelehnt(self):
        """Abschluss 22.12.2026: Fallbau mit Messreihe ohne boden_quelle bricht ab, kein Standardwert."""
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as m:
            fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_ohne_boden", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe)])
        self.assertEqual(m.exception.code, "msg.case_build.soil_source_required")
        self.assertFalse((self.jobs / "kc_ohne_boden").exists())

    def test_standortfremd_nur_eigene_messreihen(self):
        """Korrektur 22.12.2026 (A1, A2): TRY- und HOSTRADA-Reihen nur aus der eigenen Zelle, andere Zelle bricht mit
        Meldung ab, gleiche Zelle ohne Kennzeichnung (None); eigene Messreihen aus anderer Zelle sind standortfremd und
        brauchen die Stationslage."""
        import json
        from klimacheck_core.meldungen import Meldung
        fall = {"rechtswert": 3916500, "hochwert": 2672500}
        andere = {"rechtswert": 3915500, "hochwert": 2668500}
        p = Path(self.tmp.name) / "r_protokoll.json"
        for art in ("HOSTRADA", "TRY"):
            with self.subTest(art=art):
                p.write_text(json.dumps({"quelle": {"art": art}, "zelle_3034": andere, "standort": "x"}))
                with self.assertRaises(Meldung) as m:
                    fb.reihe_zuordnung(p, fall)
                self.assertEqual(m.exception.code, "msg.forcing.series_cell_mismatch")
                p.write_text(json.dumps({"quelle": {"art": art}, "zelle_3034": fall, "standort": "x"}))
                z = fb.reihe_zuordnung(p, fall)
                self.assertIsNone(z["standortfremd"])
                self.assertIsNone(z["kennzeichnung"])
        with self.subTest(art="TRY-Kopf"):
            kopf = ["Rechtswert        : 3915500", "Hochwert          : 2668500"]
            p.write_text(json.dumps({"quelle": {"art": "TRY", "kopf": kopf}}))
            with self.assertRaises(Meldung) as m:
                fb.reihe_zuordnung(p, fall)
            self.assertEqual(m.exception.code, "msg.forcing.series_cell_mismatch")
        lage = {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832}      # Steinmühle, Zelle „andere“
        p.write_text(json.dumps({"quelle": {"art": "Messung"}, "zelle_3034": andere, "standort": "x", "station_lage": lage}))
        z = fb.reihe_zuordnung(p, fall)
        self.assertIs(z["standortfremd"], True)
        self.assertEqual(z["kennzeichnung"], "standortfremd")
        p.write_text(json.dumps({"quelle": {"art": "Messung"}, "zelle_3034": andere, "standort": "x"}))
        with self.assertRaises(Meldung) as m:
            fb.reihe_zuordnung(p, fall)
        self.assertEqual(m.exception.code, "msg.forcing.series_location_required")

    def test_unbekannte_zelle_und_lage_gegen_zelle(self):
        """Nachauftrag 22.12.2026: K1 – mit Paket bricht eine TRY-Reihe ohne Kopfzelle, eine HOSTRADA-Reihe ohne
        zelle_3034 und ein Fall ohne Zelle ab; ohne Paket (Legacy --quelle) wie bisher. K2 – station_lage {} und eine
        Lage, die nicht zur gespeicherten Zelle passt, brechen ab."""
        import json
        from klimacheck_core.meldungen import Meldung
        fall = {"rechtswert": 3916500, "hochwert": 2672500}
        p = Path(self.tmp.name) / "r_protokoll.json"
        for art, inhalt in (("TRY", {"quelle": {"art": "TRY", "kopf": ["Datum ohne Lage"]}}),
                            ("HOSTRADA", {"quelle": {"art": "HOSTRADA"}, "standort": "x"})):
            with self.subTest(art=art):
                p.write_text(json.dumps(inhalt))
                with self.assertRaises(Meldung) as m:
                    fb.reihe_zuordnung(p, fall, mit_paket=True)
                self.assertEqual((m.exception.code, m.exception.params["art"]), ("msg.forcing.series_cell_unknown", art))
                self.assertIsNone(fb.reihe_zuordnung(p, None)["zelle_der_reihe"])          # Legacy unverändert
        p.write_text(json.dumps({"quelle": {"art": "HOSTRADA"}, "zelle_3034": fall}))
        with self.assertRaises(Meldung) as m:
            fb.reihe_zuordnung(p, None, mit_paket=True)
        self.assertEqual(m.exception.code, "msg.forcing.case_cell_unknown")
        steinmuehle = {"rechtswert": 3915500, "hochwert": 2668500}
        for lage, code in (({}, "msg.forcing.station_location_required"),
                           ({"breite": 50.585, "laenge": 8.678}, "msg.forcing.series_location_cell_mismatch")):
            with self.subTest(lage=lage):
                p.write_text(json.dumps({"quelle": {"art": "Messung"}, "zelle_3034": steinmuehle, "standort": "x",
                                         "station_lage": lage}))
                with self.assertRaises(Meldung) as m:
                    fb.reihe_zuordnung(p, fall, mit_paket=True)
                self.assertEqual(m.exception.code, code)

    def test_handwert_beschreibt_anpassungsfenster(self):
        from datetime import datetime, timedelta
        from types import SimpleNamespace
        from unittest.mock import patch
        from klimacheck_core import boden
        a = SimpleNamespace(boden_quelle="handwert", boden_tief_c=10., boden_begruendung="Test", palm={})
        ende = datetime(2026, 6, 27, 12)
        zeiten = [ende - timedelta(hours=i) for i in range(24, -1, -1)]
        with patch.object(boden, "bodentyp", return_value=(2, {})), patch.object(boden, "anfangszustand", return_value={}) as start:
            fb.boden_anfang(a, self.reihe, "test", ende - timedelta(hours=6), True, None, zeiten, list(range(25)))
        hand = start.call_args.args[-1]
        self.assertEqual(hand["t_oben_c"], 11.5)
        self.assertIn("Anpassungsfenster", hand["t_oben_herkunft"])
        self.assertIn("2026-06-26 12:00 bis 2026-06-27 11:00 UTC", hand["t_oben_herkunft"])

    def test_handwert_ohne_begruendung_abgelehnt(self):
        # Rezeptprüfung (fallrezept.rechnung, msg.case_recipe.soil_reason_required) → Aufruffehler wie bei den übrigen Feldern
        with self.assertRaises(SystemExit):
            fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_hand", "--tag", "2026-06-27",
                     "--von", "8", "--bis", "18", "--modus", "oberflaeche", "--antrieb-reihe", str(self.reihe),
                     "--boden-quelle", "handwert", "--boden-tief-c", "10"])
        self.assertFalse((self.jobs / "kc_hand").exists())

    def _wind(self, werte, **kopf):
        """Testreihe mit wind_gemessen = wind je Stunde (werte zyklisch) und optionalem Kopf."""
        roh = json.loads(self.reihe.read_text())
        for i, h in enumerate(roh["stunden"]):
            h["wind_gemessen"] = h["wind"] = werte[i % len(werte)]
        roh.update(kopf)
        self.reihe.write_text(json.dumps(roh))
        return self.reihe.read_bytes()

    def _direkt(self, fall, modus, *extra, bis="10"):
        return fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                        "--von", "8", "--bis", bis, "--modus", modus, *extra, "--antrieb-reihe", str(self.reihe), *HAND])

    def test_mindestwind_direktaufruf_je_rechenart(self):
        """Nachtrag 2 zu S1 (W1, F1): einmal beim Anlegen des Rezepts, Kopie trägt Wind und Kopf, Quelle bytegleich."""
        quelle = self._wind([0.3, 3.0])
        for modus, w, angehoben in (("les", 0.0, 0), ("oberflaeche", 0.5, 24), ("rans", 2.0, 24)):
            with self.subTest(modus=modus):
                fall = f"kc_wm_{modus}"
                self._direkt(fall, modus)
                job = self.jobs / fall
                k = json.loads((job / f"{fall}_antrieb_reihe.json").read_text())
                self.assertEqual((k["wind_min"], k["wind_min_herkunft"], k["wind_angehoben"]), (w, "vorgabe_rechenart", angehoben))
                self.assertEqual(len(k["stunden"]), 48)                       # kein Tagesausschnitt
                self.assertTrue(all(h["wind"] == max(h["wind_gemessen"], w) for h in k["stunden"]))
                self.assertEqual(json.loads((job / f"{fall}_rezept.json").read_text())["rechnung"]["wind_min"], w)
                r = json.loads((job / f"{fall}_fall.json").read_text())["antrieb_reihe"]
                self.assertEqual((r["wind_min"], r["wind_min_herkunft"], r["wind_angehoben"]), (w, "vorgabe_rechenart", angehoben))
                self.assertNotIn("wind_min_angewandt", r)
                self.assertEqual(self.reihe.read_bytes(), quelle)                # Quelldatei unverändert

    def test_mindestwind_direktaufruf_mit_option_und_les(self):
        self._wind([0.3])
        self._direkt("kc_wm_opt", "rans", "--wind-min", "1.0")
        job = self.jobs / "kc_wm_opt"
        k = json.loads((job / "kc_wm_opt_antrieb_reihe.json").read_text())
        self.assertEqual((k["wind_min"], k["wind_min_herkunft"], k["wind_angehoben"]), (1.0, "rezept", 48))
        self.assertEqual(json.loads((job / "kc_wm_opt_rezept.json").read_text())["rechnung"]["wind_min"], 1.0)
        for falsch in ("-0.1", "10.5"):                                          # Spanne 0 bis 10 m/s
            with self.subTest(falsch=falsch), self.assertRaises(SystemExit):
                self._direkt("kc_wm_x", "oberflaeche", "--wind-min", falsch)
        from klimacheck_core.meldungen import Meldung
        with self.assertRaises(Meldung) as m:                                    # LES nur wie gemessen (F2)
            self._direkt("kc_wm_les1", "les", "--wind-min", "1.0")
        self.assertEqual(m.exception.code, "msg.case_recipe.wind_min_not_for_les")
        self.assertFalse((self.jobs / "kc_wm_les1").exists())
        self._direkt("kc_wm_les0", "les", "--wind-min", "0")
        k = json.loads((self.jobs / "kc_wm_les0" / "kc_wm_les0_antrieb_reihe.json").read_text())
        self.assertTrue(all(h["wind"] == h["wind_gemessen"] for h in k["stunden"]))
        self.assertEqual((k["wind_min"], k["wind_min_herkunft"], k["wind_angehoben"]), (0.0, "rezept", 0))

    def test_mindestwind_reihe_mit_wind_min_null_im_kopf(self):
        """Reihe mit "wind_min": 0.0 im Kopf (wie try2015_hitze_still): Oberfläche 0,5, RANS 2 m/s, aus wind_gemessen."""
        self._wind([0.3], wind_min=0.0, wind_angehoben=0)
        for modus, w in (("oberflaeche", 0.5), ("rans", 2.0)):
            with self.subTest(modus=modus):
                self._direkt(f"kc_wm0_{modus}", modus)
                k = json.loads((self.jobs / f"kc_wm0_{modus}" / f"kc_wm0_{modus}_antrieb_reihe.json").read_text())
                self.assertEqual((k["wind_min"], k["wind_angehoben"]), (w, 48))
                self.assertEqual({h["wind"] for h in k["stunden"]}, {w})

    def test_mindestwind_direktaufruf_wie_reihe_ausschnitt(self):
        """Direktaufruf und Webweg (antrieb.reihe_ausschnitt) liefern denselben Wind je Stunde."""
        from klimacheck_core import fallrezept
        from klimacheck_core.antrieb import reihe_ausschnitt
        self._wind([0.0, 0.4, 1.2, 3.0])
        prot = json.loads(self.reihe.read_text())
        for modus in ("les", "oberflaeche", "rans"):
            with self.subTest(modus=modus):
                self._direkt(f"kc_gl_{modus}", modus)
                k = json.loads((self.jobs / f"kc_gl_{modus}" / f"kc_gl_{modus}_antrieb_reihe.json").read_text())
                w, herkunft = fallrezept.mindestwind(None, modus)
                web = reihe_ausschnitt(prot, "2026-06-27", w, herkunft)
                self.assertEqual([h["wind"] for h in k["stunden"]], [h["wind"] for h in web["stunden"]])
                self.assertEqual((k["wind_min"], k["wind_angehoben"]), (web["wind_min"], web["wind_angehoben"]))

    def test_mindestwind_ohne_wind_gemessen_abbruch(self):
        from klimacheck_core.meldungen import Meldung
        for wert in ("fehlt", None):
            with self.subTest(wind_gemessen=wert):
                roh = json.loads(self.reihe.read_text())
                for h in roh["stunden"]:
                    h["wind_gemessen"] = h["wind"]
                if wert == "fehlt":
                    roh["stunden"][5].pop("wind_gemessen")
                else:
                    roh["stunden"][5]["wind_gemessen"] = None
                self.reihe.write_text(json.dumps(roh))
                with self.assertRaises(Meldung) as m:
                    self._direkt("kc_wm_ohne", "rans")
                self.assertEqual(m.exception.code, "msg.forcing.wind_min_requires_measured_wind")
                self.assertFalse((self.jobs / "kc_wm_ohne").exists())

    def test_mindestwind_bau_mit_rezept_liest_kopie_unveraendert(self):
        """Mit --rezept nichts anheben (F1); vorhandenes LES-Rezept mit wind_min über 0 bleibt ladbar und baubar (F3)."""
        from klimacheck_core import fallrezept
        self._wind([0.3])
        self._direkt("kc_rz", "oberflaeche", "--nur-rezept")
        job = self.jobs / "kc_rz"
        kopie = job / "kc_rz_antrieb_reihe.json"
        vorher = kopie.read_bytes()
        fb.main(["--rezept", str(job / "kc_rz_rezept.json")])
        self.assertEqual(kopie.read_bytes(), vorher)
        self.assertEqual(json.loads((job / "kc_rz_fall.json").read_text())["antrieb_reihe"]["wind_min"], 0.5)
        # Altbestand: LES-Rezept mit wind_min 1.0 und eingefrorener Kopie (vor der Ergänzung F2 angelegt)
        alt = self.jobs / "kc_alt"
        alt.mkdir()
        roh = json.loads(self.reihe.read_text())
        roh["stunden"] = [dict(h, wind=1.0) for h in roh["stunden"]]
        roh.update(wind_min=1.0, wind_min_herkunft="rezept", wind_angehoben=48)
        (alt / "kc_alt_antrieb_reihe.json").write_text(json.dumps(roh))
        werte = fallrezept.rechnung(dict(fallrezept.VORGABEN, utc_versatz=2, modus="les", tag="2026-06-27", von=8, bis=10,
                                         wind_min=1.0, boden_quelle="handwert", boden_tief_c=10.0,
                                         boden_begruendung="Test", sonne_ab=None))
        d = fallrezept.vorbereiten(fall="kc_alt", jobs=self.jobs, eingaben=dict(quelle=self.static,
                                   antrieb_reihe=str(alt / "kc_alt_antrieb_reihe.json")), werte=werte)
        p = fallrezept.speichern(d)
        self.assertEqual(fallrezept.laden(p)["rechnung"]["wind_min"], 1.0)
        fb.main(["--rezept", str(p)])
        self.assertEqual(json.loads((alt / "kc_alt_fall.json").read_text())["antrieb_reihe"]["wind_min"], 1.0)

    def test_mindestwind_im_berichtsblatt(self):
        from klimacheck_web import report_data, report_sheet
        self._wind([0.3])
        self._direkt("kc_bb", "rans")
        quellen = report_data.JobSources(self.jobs / "kc_bb")
        blatt = report_sheet.collect_sheet(quellen, report_data.read_run(quellen, "kc_bb"))
        self.assertEqual(blatt.weather.fields["minimum_wind_m_s"], 2.0)

    def test_nicht_beides(self):
        with self.assertRaises(SystemExit):
            fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_x", "--antrieb", "x.json",
                     "--antrieb-reihe", str(self.reihe), *HAND])


class QDruckBlockA(unittest.TestCase):
    """Block A 23.12.2026 (DECISIONS 21.12., S0-2 nachgezogen): q aus der Messreihe bei LES mit dem Bodendruck des
    Falls, fall.json druck.q = "p_boden"; Profilansicht nach druck.q (Falltabelle Zeilen 1 bis 6)."""

    setUp = GemessenerAntrieb.setUp
    tearDown = GemessenerAntrieb.tearDown

    def _reihe_mit_wechselndem_druck(self):
        from datetime import datetime, timedelta
        st = []
        for i in range(48):
            z = datetime(2026, 6, 25, 23) + timedelta(hours=i)
            warm = 5 <= z.hour <= 17
            st.append({"utc": z.isoformat(), "t_c": 22.0 + 10 * warm, "rh": 70.0 - 25 * warm, "wind": 2.0,
                       "wind_gemessen": 2.0, "p_hpa": 985.0 + 3.0 * (i % 5),     # 985 bis 997 hPa
                       "sw_global": 0.0, "sw_dif": 0.0, "lw": 400.0})
        self.reihe.write_text(json.dumps({"richtung": 180.0, "stunden": st, "standort": "hof",
                                          "station_lage": {"breite": 50.95, "laenge": 6.91},
                                          "zelle_3034": {"rechtswert": 3790500, "hochwert": 2691500},
                                          "messhoehen_m": {"wind": 10.0, "t": 2.0}}))
        return {datetime.fromisoformat(s["utc"]): s for s in st}

    def _bauen(self, fall, modus="les", rezeptweg=False, reihe=True):
        args = ["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                "--von", "8", "--bis", "12", "--modus", modus]
        if reihe:
            args += ["--antrieb-reihe", str(self.reihe), *HAND]
        if not rezeptweg:
            return fb.main(args)
        v = fb.main(args + ["--nur-rezept"])          # Webweg: Rezept anlegen, dann aus dem Rezept bauen
        return fb.main(["--rezept", v["fallrezept"]["datei"], "--rezept-sha256", v["fallrezept"]["sha256"]])

    def _yaml_qv(self, fall):
        import yaml
        from datetime import datetime
        y = yaml.safe_load((self.jobs / fall / f"{fall}.yaml").read_text(encoding="utf-8"))
        q = y["synthetic"]["prof_vars"]["qv"]
        zeiten = [z if isinstance(z, datetime) else datetime.fromisoformat(str(z)) for z in q["times"]]
        return zeiten, np.array(q["profiles"], dtype=float), y["synthetic"]["p_surf"]

    def _profilansicht(self, fall):
        sys.path.insert(0, str(HIER.parents[2] / "web"))
        from klimacheck_web.speicher import Konfig, Speicher
        r = Path(self.tmp.name)
        sp = Speicher(Konfig(pakete=r, szenarien=r, jobs=self.jobs, palm_arbeit=r, daten=r,
                             protokoll=r / "web.jsonl", batches=r / "batches"), lader=lambda _o=None: None)
        return sp.fall_profile(fall)

    def test_q1_les_messreihe_mit_falldruck_direkt_und_webweg(self):
        """Zeile 1: YAML-qv = mischungsverhaeltnis(t, rh, p_boden), rh_aus_q(qv, t, p_boden) = rh, druck.q."""
        from klimacheck_core.antrieb import mischungsverhaeltnis
        from klimacheck_core.komfort import rh_aus_q
        nach_zeit = self._reihe_mit_wechselndem_druck()
        for weg, rezeptweg in (("direkt", False), ("webweg", True)):
            with self.subTest(weg=weg):
                fall = f"kc_q_{weg}"
                z = self._bauen(fall, rezeptweg=rezeptweg)
                p = z["druck"]["p_boden_pa"]
                self.assertEqual(z["druck"]["q"], "p_boden")
                self.assertEqual(json.loads((self.jobs / fall / f"{fall}_fall.json").read_text())["druck"]["q"],
                                 "p_boden")
                zeiten, qv, p_surf = self._yaml_qv(fall)
                self.assertAlmostEqual(p_surf, p, delta=0.05)
                t = np.array([nach_zeit[x]["t_c"] for x in zeiten])
                rh = np.array([nach_zeit[x]["rh"] for x in zeiten])
                p_stunde = np.array([nach_zeit[x]["p_hpa"] * 100 for x in zeiten])
                self.assertGreater(np.ptp(p_stunde), 500.0)          # der Druck wechselt im Rechenfenster
                for j in range(qv.shape[1]):                          # q konstant über die Höhe
                    np.testing.assert_allclose(qv[:, j], mischungsverhaeltnis(t, rh, p), atol=6e-7)
                np.testing.assert_allclose(rh_aus_q(qv[:, 0], t, p), rh, atol=0.01)
                # mit dem Stundendruck wäre q messbar anders (prüft, dass der Test unterscheidet)
                self.assertGreater(np.abs(mischungsverhaeltnis(t, rh, p_stunde) - qv[:, 0]).max(), 2e-5)

    def test_q2_les_idealtag_unveraendert(self):
        """Zeile 2: Idealtag-LES, q mit 1000 hPa wie vorher (Bytegleichheit zum alten Stand: Bericht Block A)."""
        from klimacheck_core.antrieb import P0, linearer_tagesgang, mischungsverhaeltnis
        z = self._bauen("kc_q_ideal", reihe=False)
        self.assertEqual((z["druck"]["quelle"], z["druck"]["p_boden_pa"], z["druck"]["q"]),
                         ("idealtag_1000hpa", 100000.0, "p_boden"))
        zeiten, qv, _ = self._yaml_qv("kc_q_ideal")
        a = z["antrieb"]
        t = linearer_tagesgang(a["t_min"], a["h_t_min"], a["t_max"], a["h_t_max"])
        rh = linearer_tagesgang(a["rh_min"], a["h_rh_min"], a["rh_max"], a["h_rh_max"])
        von, bis = z["les_ortszeit"]                       # Profile je Ortsstunde (antrieb.synthetic_yaml)
        h = [x % 24 for x in range(von, bis + 1)]
        self.assertEqual(len(h), len(zeiten))
        np.testing.assert_allclose(qv[:, 0], mischungsverhaeltnis(t[h], rh[h], P0), atol=6e-7)

    def test_q3_oberflaeche_und_rans_q_surface_mit_falldruck(self):
        """Zeile 3: q_surface = Tagesmittel mischungsverhaeltnis(t, rh, p_boden) wie vorher; druck.q."""
        from klimacheck_core.antrieb import linearer_tagesgang, mischungsverhaeltnis
        from klimacheck_core.palm_parameter import _namelistwerte
        self._reihe_mit_wechselndem_druck()
        for modus in ("oberflaeche", "rans"):
            with self.subTest(modus=modus):
                fall = f"kc_q_{modus}"
                z = self._bauen(fall, modus=modus)
                self.assertEqual(z["druck"]["q"], "p_boden")
                a = z["antrieb"]
                t = linearer_tagesgang(a["t_min"], a["h_t_min"], a["t_max"], a["h_t_max"])
                rh = linearer_tagesgang(a["rh_min"], a["h_rh_min"], a["rh_max"], a["h_rh_max"])
                nml = _namelistwerte((self.jobs / fall / "INPUT" / f"{fall}_p3d").read_text())
                soll = float(np.mean(mischungsverhaeltnis(t, rh, a["p_boden"])))
                self.assertEqual(nml["q_surface"], f"{soll:.5f}")

    def _q_stundendruck(self, p, nach_zeit, origin):
        from datetime import datetime, timedelta
        from klimacheck_core.antrieb import mischungsverhaeltnis
        o = datetime.fromisoformat(origin)
        st = [nach_zeit[o + timedelta(hours=k)] for k in range(len(p["stunden"]))]
        return [round(float(mischungsverhaeltnis(s["t_c"], s["rh"], s["p_hpa"] * 100)) * 1000, 2) for s in st]

    def test_q4_q5_profilansicht_aeltere_faelle_mit_stundendruck(self):
        """Zeilen 4 und 5: fall.json ohne druck (vor S0) und mit druck ohne q (S0 bis vor Block A) zeigen q mit dem
        Druck je Stunde, wie gerechnet."""
        nach_zeit = self._reihe_mit_wechselndem_druck()
        for zeile, aendern in ((4, lambda f: f.pop("druck")), (5, lambda f: f["druck"].pop("q", None))):
            with self.subTest(zeile=zeile):
                fall = f"kc_q_alt{zeile}"
                self._bauen(fall)
                pfad = self.jobs / fall / f"{fall}_fall.json"
                f = json.loads(pfad.read_text())
                aendern(f)
                pfad.write_text(json.dumps(f))
                p = self._profilansicht(fall)
                soll = self._q_stundendruck(p, nach_zeit, f["origin_utc"])
                for i, q in enumerate(p["q_gkg"]):
                    self.assertEqual(q, [soll[i]] * len(q), msg=i)

    def test_q6_profilansicht_neuer_fall_wie_yaml(self):
        """Zeile 6: neuer LES-Fall aus der Messreihe, q der Profilansicht gleich dem YAML."""
        nach_zeit = self._reihe_mit_wechselndem_druck()
        fall = "kc_q_neu"
        z = self._bauen(fall)
        p = self._profilansicht(fall)
        zeiten, qv, _ = self._yaml_qv(fall)
        self.assertEqual(len(p["q_gkg"]), len(zeiten))
        for i, q in enumerate(p["q_gkg"]):
            np.testing.assert_allclose(q, qv[i, :len(q)] * 1000, atol=0.0051, err_msg=str(i))
        self.assertNotEqual(p["q_gkg"][0][0], self._q_stundendruck(p, nach_zeit, z["origin_utc"])[0])


class WindregelB1(unittest.TestCase):
    """Block B1 23.12.2026 mit Nachtrag (DECISIONS W2/W3): Direktaufruf mit denselben Regeln wie alle Wege
    (fallrezept.wind_regeln), Pufferstufe nur noch in alten Rezepten (Falltabelle Zeilen 14, 15, 16, 22, 23, 28)."""

    setUp = GemessenerAntrieb.setUp
    tearDown = GemessenerAntrieb.tearDown

    def _static_inhalt(self, pfad):
        with Dataset(pfad) as nc:
            return ({k: str(nc.getncattr(k)) for k in nc.ncattrs()},
                    {n: np.ma.filled(v[:], -1).tobytes() for n, v in nc.variables.items()})

    def _form(self):
        with Dataset(self.static) as nc:
            return (len(nc["y"]), len(nc["x"]))

    def _reihe_mit_richtung(self):
        d = json.loads(self.reihe.read_text())
        d["stunden"] = [dict(h, richtung_gemessen=200.0 + 5 * i) for i, h in enumerate(d["stunden"])]
        p = self.reihe.with_name("rr_protokoll.json")
        p.write_text(json.dumps(d))
        return p

    def test_15_direktaufruf_dieselben_regeln_wie_alle_wege(self):
        """Zeile 15: LES Idealtag (wie Zeile 6), LES Reihe ohne Richtung (Zeile 4), LES Reihe mit Richtung (Zeile 1),
        Oberfläche und RANS (Zeile 8); Faktor Vorgabe 2,0, stufe None; --stufe ist ein argparse-Fehler."""
        from klimacheck_core.domain import puffer_stetig, puffer_zellen, puffer_zellen_stetig
        mit = self._reihe_mit_richtung()
        faelle = (("ideal", [], ("fix", "idealtag", "stetig")),
                  ("ohne", ["--antrieb-reihe", str(self.reihe), *HAND], ("fix", "reihe_ohne_richtung", "stetig")),
                  ("mit", ["--antrieb-reihe", str(mit), *HAND], ("var", None, "stetig")),
                  ("ofl", ["--modus", "oberflaeche"], ("fix", "rechenart", "stufig")),
                  ("rans", ["--modus", "rans", "--antrieb-reihe", str(mit), *HAND], ("fix", "rechenart", "stufig")))
        for name, extra, (richtung, grund, puffer) in faelle:
            with self.subTest(fall=name):
                fall = f"kc_direkt_{name}"
                z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall, "--tag", "2026-06-27",
                             "--von", "8", "--bis", "10", *extra])
                rz = json.loads((self.jobs / fall / f"{fall}_rezept.json").read_text())["rechnung"]
                # Oberfläche: schmaler Rand, puffer 0 ist seine Kennung (Teil 4a-B, creu 25.12.2026)
                self.assertEqual((rz["richtung_regel"], rz["puffer_regel"], rz["stufe"], rz["puffer"]),
                                 (richtung, puffer, None, 0.0 if name == "ofl" else 2.0))
                self.assertEqual((z["windregel"]["richtung_regel"], z["windregel"]["richtung_grund"],
                                  z["windregel"]["puffer_regel"]), (richtung, grund, puffer))
                hm = z["h_max_m"]
                if name == "ofl":
                    from klimacheck_core.domain import rand_oberflaeche
                    n = rand_oberflaeche(self._form(), 1.0, None, fb.VIELFACHES)["zellen"]
                    self.assertIsNone(z["puffer_m"])
                    self.assertEqual(z["rand_oberflaeche"]["zellen"], n)
                elif puffer == "stufig":
                    n, _ = puffer_zellen(self._form(), 1.0, z["antrieb"]["richtung"], 2 * hm, 4 * hm, hm,
                                         fb.VIELFACHES, fb.FFT_RUNDUNG)
                    self.assertEqual(z["puffer_m"], {"luv": 2 * hm, "lee": 4 * hm, "seite": hm})
                else:
                    self.assertIsNone(z["puffer_m"])
                    seiten = z["windregel"]["puffer_seiten"]
                    n = puffer_zellen_stetig(self._form(), 1.0, {k: v["breite_m"] for k, v in seiten.items()},
                                             {k: v["A"] for k, v in seiten.items()}, fb.VIELFACHES, fb.FFT_RUNDUNG)
                    if name == "ideal":
                        self.assertEqual(puffer_stetig([(4.0, 180.0)], 2.0, hm)["breite_m"],
                                         {k: v["breite_m"] for k, v in seiten.items()})
                    # neue LES-Rezepte: FFT-Anpassung „kleiner“ ab dem gewünschten Puffer (creu 25.12.2026)
                    self.assertEqual(rz["fft_anpassung"], "kleiner")
                    from klimacheck_core.domain import fft_zellen
                    gew = {k: int(round(v["breite_m"])) for k, v in seiten.items()}
                    n = fft_zellen(self._form(), gew, "kleiner")[0]
                    self.assertEqual(z["fft"]["gewuenscht_zellen"], gew)
                if puffer == "stufig":
                    self.assertIsNone(rz["fft_anpassung"])
                    self.assertNotIn("fft", z)
                self.assertEqual(z["puffer"]["zellen"], n)
                kopf = self.jobs / fall / f"{fall}_antrieb_reihe.json"
                if name == "mit":
                    self.assertEqual(json.loads(kopf.read_text())["richtung_fall_vermerk"]["regel"], "var")
                    self.assertIn("Richtung je Stunde", (self.jobs / fall / f"{fall}.yaml").read_text().splitlines()[0])
                if name == "rans":
                    self.assertNotIn("richtung_fall_vermerk", json.loads(kopf.read_text()))
        for wert in ("1", "2", "3"):
            with self.subTest(stufe=wert), self.assertRaises(SystemExit):
                fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", f"kc_stufe{wert}", "--stufe", wert])
            self.assertFalse((self.jobs / f"kc_stufe{wert}").exists())

    def _alt_bauen(self, fall, rechnung_aendern):
        """Rezept im Stand vor B1 aus einem neuen Rezept des Direktaufrufs (Felder ändern, Prüfsumme neu)."""
        import hashlib
        v = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--tag", "2026-06-27", "--von", "8",
                     "--bis", "10", "--modus", "les", "--fall", fall, "--nur-rezept"])
        pfad = Path(v["fallrezept"]["datei"])
        d = json.loads(pfad.read_text())
        for k in ("fft_anpassung", "fft_unten"):      # vor dem 25.12.2026 gab es die FFT-Anpassung nicht
            d["rechnung"].pop(k, None)
        d["rechnung"].pop("druckloeser", None)        # vor dem 28.12.2026 gab es den Drucklöser nicht
        rechnung_aendern(d["rechnung"])
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        z = fb.main(["--rezept", str(pfad), "--rezept-sha256", hashlib.sha256(pfad.read_bytes()).hexdigest()])
        job = self.jobs / fall
        return z, ((job / f"{fall}.yaml").read_text().replace(fall, "FALL"),
                   (job / "INPUT" / f"{fall}_p3d").read_text().replace(fall, "FALL"),
                   self._static_inhalt(job / "INPUT" / f"{fall}_static"))

    def test_pufferart_gleichmaessig_direktaufruf(self):
        """Pufferart gleichmäßig (creu 25.12.2026): N · h_max auf allen Seiten, Rest einer Achse je zur Hälfte,
        winddamp ein, fall.json mit Pufferart, N und Breiten; Oberfläche lehnt die Wahl ab."""
        from klimacheck_core.domain import puffer_zellen_stetig
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_gleich",
                     "--tag", "2026-06-27", "--von", "8", "--bis", "10", "--pufferart", "gleichmaessig", "--puffer", "1.5"])
        rz = json.loads((self.jobs / "kc_gleich" / "kc_gleich_rezept.json").read_text())["rechnung"]
        self.assertEqual((rz["pufferart"], rz["puffer"], rz["winddamp"]), ("gleichmaessig", 1.5, True))
        hm, w = z["h_max_m"], z["windregel"]
        self.assertEqual((z["pufferart"], w["pufferart"], w["puffer_faktor"], w["puffer_regel"]),
                         ("gleichmaessig", "gleichmaessig", 1.5, "stetig"))
        seiten = w["puffer_seiten"]
        self.assertEqual({k: v["breite_m"] for k, v in seiten.items()}, {k: round(1.5 * hm, 6) for k in fb.SEITEN})
        self.assertTrue(all("E" not in v and "A" not in v for v in seiten.values()))
        from klimacheck_core.domain import fft_zellen       # neue Rezepte: FFT-Anpassung „kleiner“ (25.12.2026)
        n = fft_zellen(self._form(), {k: int(round(1.5 * hm)) for k in fb.SEITEN}, "kleiner")[0]
        self.assertEqual(z["puffer"]["zellen"], n)
        self.assertLessEqual(abs(n["nord"] - n["sued"]), 1)
        self.assertLessEqual(abs(n["ost"] - n["west"]), 1)
        self.assertIn("winddamp", (self.jobs / "kc_gleich" / "kc_gleich.yaml").read_text())
        import contextlib
        import io
        for extra, text in ((["--modus", "oberflaeche"], "nur bei LES"),
                            (["--puffer", "7"], "N von 0.25 bis 6 in Schritten von 0.25"),
                            (["--ohne-winddamp"], "winddamp ist immer eingeschaltet")):
            fehler = io.StringIO()
            with self.subTest(extra=extra), contextlib.redirect_stderr(fehler), self.assertRaises(SystemExit):
                fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_gleich_x",
                         "--tag", "2026-06-27", "--von", "8", "--bis", "10", "--pufferart", "gleichmaessig", *extra])
            self.assertIn(text, fehler.getvalue())
            self.assertFalse((self.jobs / "kc_gleich_x").exists())

    def test_fft_ungerade_punktzahlen_durch_den_fallbau(self):
        """FFT-Anpassung (creu 25.12.2026): ungerade Punktzahl je Achse durch Fallbau, Static-Treiber, p3d, Kernmaske,
        Zuschnittfenster und Anzeige (Bericht, Laufmappe); fall.json fft mit Wahl, gewünschter und gerechneter Zahl."""
        from klimacheck_core.domain import fft_zellen
        from klimacheck_core import zuschnitt
        from klimacheck_web.report_data import fft_adjustment
        from klimacheck_web.run_report import fft_adjustment_text
        from klimacheck_web.laufmappe import _windregel_html
        form = self._form()
        hm = fb.h_max_aus_quelle(self.static) if hasattr(fb, "h_max_aus_quelle") else None
        z0 = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_ung0",
                      "--tag", "2026-06-27", "--von", "8", "--bis", "10", "--pufferart", "gleichmaessig", "--puffer", "1"])
        hm = z0["h_max_m"]
        wahl = None
        for art in ("kleiner", "keine", "groesser"):
            for k in range(1, 25):
                n = k * 0.25
                zellen, achsen = fft_zellen(form, {s: int(round(n * hm)) for s in fb.SEITEN}, art)
                if achsen["x"]["gerechnet"] % 2 and achsen["y"]["gerechnet"] % 2:
                    wahl = art, n, zellen, achsen
                    break
            if wahl:
                break
        self.assertIsNotNone(wahl, "keine ungerade Punktzahl in beiden Achsen gefunden")
        art, n, zellen, achsen = wahl
        px, py = achsen["x"]["gerechnet"], achsen["y"]["gerechnet"]
        fall = "kc_ungerade"
        z = fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall,
                     "--tag", "2026-06-27", "--von", "8", "--bis", "10", "--pufferart", "gleichmaessig",
                     "--puffer", f"{n:g}", "--fft-anpassung", art])
        job = self.jobs / fall
        self.assertEqual(z["puffer"]["zellen"], zellen)
        self.assertEqual((z["fft"]["anpassung"], z["fft"]["achsen"]["x"]["gerechnet"], z["fft"]["achsen"]["y"]["gerechnet"]),
                         (art, px, py))
        with Dataset(job / "INPUT" / f"{fall}_static") as nc:
            self.assertEqual((len(nc["y"]), len(nc["x"])), (py, px))
        p3d = (job / "INPUT" / f"{fall}_p3d").read_text()
        self.assertIn(f"nx = {px - 1}, ny = {py - 1}", p3d)
        kern = np.load(job / f"{fall}_kern.npy")
        self.assertEqual(kern.shape, (py, px))
        ys, xs = np.nonzero(kern)
        self.assertEqual((int(ys.min()), int(xs.min())), (zellen["sued"], zellen["west"]))
        self.assertEqual((py - 1 - int(ys.max()), px - 1 - int(xs.max())), (zellen["nord"], zellen["ost"]))
        fenster = zuschnitt._horizontalfenster(kern, 1.0, False)
        self.assertTrue(fenster)
        bericht = fft_adjustment(z)
        self.assertEqual((bericht.computed_points, bericht.fft_length), ({"x": px, "y": py}, {"x": px - 1, "y": py - 1}))
        self.assertIn(f"{px} × {py}", fft_adjustment_text(bericht, lambda k, **p: k + str(p)))
        self.assertIn(f"{px} × {py}", _windregel_html(z))

    def test_14_22_altes_rezept_ohne_felder_liest_fix_stufig(self):
        """Zeilen 14, 22: LES-Rezept ohne richtung_regel/puffer_regel (vor B1) liest fix/stufig und baut wie dasselbe
        Rezept mit den ausdrücklichen Werten fix/stufig; Grund rezept_ohne_angabe."""
        def ohne(r):
            r.update(stufe=1)
            for k in ("richtung_regel", "puffer_regel"):
                del r[k]

        def mit(r):
            r.update(stufe=1, richtung_regel="fix", puffer_regel="stufig")
        (za, *alt), (zm, *ausdruecklich) = self._alt_bauen("kc_rz_ohne", ohne), self._alt_bauen("kc_rz_mit", mit)
        self.assertEqual(alt, ausdruecklich)                              # YAML, p3d, Static gleich
        for z in (za, zm):
            self.assertEqual(z["windregel"], {"richtung_regel": "fix", "richtung_grund": "rezept_ohne_angabe",
                                              "puffer_regel": "stufig", "puffer_zusatz": None})
            hm = z["h_max_m"]
            self.assertEqual(z["puffer_m"], {"luv": 2 * hm, "lee": 4 * hm, "seite": hm})

    def test_23_altes_rezept_mit_stufe_ohne_faktor(self):
        """Zeile 23: alte Rezepte mit stufe 1/2/3 und puffer None lesen und bauen mit den Stufenpuffern (F3); der
        Bytevergleich zu b2c7389 läuft außerhalb der Suite."""
        from klimacheck_core.domain import puffer_zellen
        for stufe in (1, 2, 3):
            with self.subTest(stufe=stufe):
                def alt(r, stufe=stufe):
                    r.update(stufe=stufe, puffer=None)
                    for k in ("richtung_regel", "puffer_regel"):
                        del r[k]
                z, _ = self._alt_bauen(f"kc_stufe_{stufe}", alt)
                luv, lee, seite = (k * z["h_max_m"] for k in fb.STUFEN[stufe])
                n, _ = puffer_zellen(self._form(), 1.0, z["antrieb"]["richtung"], luv, lee, seite,
                                     fb.VIELFACHES, fb.FFT_RUNDUNG)
                self.assertEqual((z["stufe"], z["puffer_faktor"], z["puffer"]["zellen"]), (stufe, None, n))
                self.assertEqual(z["puffer_m"], {"luv": luv, "lee": lee, "seite": seite})

    def test_28_referenzpuffer_mit_und_ohne_puffer_m(self):
        """Zeile 28: Referenzskripte (palm_liebig_bauen, palm_liebig_neuaufbau) über fall_bauen.referenz_puffer: mit
        puffer_m (stufig) und ohne (stetig, nur Zellen) gleiche Zellen und gleicher Kern in paket_static und
        domain.mit_puffer."""
        from klimacheck_core.domain import mit_puffer
        s = ausschneiden(hof(), 0, 30, 0, 40)
        mit_m = {"luv": 12.0, "lee": 24.0, "seite": 6.0}
        ergebnis = {}
        for name, puffer_m in (("mit", mit_m), ("ohne", None)):
            ziel = str(Path(self.static).parent / f"ref_{name}_static")
            zellen = ergebnis["mit"][1]["zellen"] if name == "ohne" else None
            kw = fb.referenz_puffer(puffer_m, zellen)
            _, _, _, kern, info, _, _ = fb.paket_static(s, ziel, 210.0, **kw, origin_time="2026-06-27 06:00:00 +00")
            gepuffert, kern2, _ = mit_puffer(s, 210.0, **kw, boden_code=1, vielfaches=fb.VIELFACHES, fft=fb.FFT_RUNDUNG)
            ergebnis[name] = (kern, info, kern2, gepuffert.boden_code)
        (k1, i1, m1, b1), (k2, i2, m2, b2) = ergebnis["mit"], ergebnis["ohne"]
        self.assertEqual(i1["zellen"], i2["zellen"])
        np.testing.assert_array_equal(k1, k2)
        np.testing.assert_array_equal(m1, m2)
        np.testing.assert_array_equal(b1, b2)
        for skript in ("palm_liebig_bauen.py", "palm_liebig_neuaufbau.py"):
            text = (HIER.parents[2] / "scripts" / skript).read_text(encoding="utf-8")
            self.assertIn("referenz_puffer(referenz[\"puffer_m\"]", text)
            self.assertNotIn("**referenz[\"puffer_m\"]", text)

    def test_16_keine_option_auf_der_kommandozeile(self):
        for option in ("--richtung-regel", "--puffer-regel", "--windregel"):
            with self.subTest(option=option), self.assertRaises(SystemExit):
                fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", "kc_cli", option, "var"])
        self.assertFalse((self.jobs / "kc_cli").exists())


class OrtszeitFall(unittest.TestCase):
    """Punkt 7 (Entscheidung creu 24.12.2026): utc_versatz aus der Zeitzone des Pakets und dem Lauftag; fall.json nennt
    Zone, Kürzel und am Umstellungstag einen Vermerk; abweichender Wert, Paket ohne Zone und Kommandozeile ohne Paket
    und ohne --utc-versatz brechen mit Meldung ab, ohne Jobordner."""

    def setUp(self):
        from klimacheck_core.standort import schreibe_paket
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        schreibe_paket(ausschneiden(hof(), 0, 30, 0, 40), self.r / "paket")
        self.jobs = self.r / "jobs"

    def tearDown(self):
        self.tmp.cleanup()

    def bauen(self, fall, tag, *extra, modus="les", paket=None):
        return fb.main(["--paket", str(paket or self.r / "paket"), "--jobs", str(self.jobs), "--fall", fall,
                        "--modus", modus, "--tag", tag, "--von", "8", "--bis", "18", *extra])

    def tmax_utc(self, fall):
        """UTC-Stunde des größten Θ am Boden im Modellrahmen (YAML, Idealtag)."""
        import yaml
        from datetime import datetime, timedelta
        y = yaml.safe_load((self.jobs / fall / f"{fall}.yaml").read_text(encoding="utf-8"))
        pt = [p[0] for p in y["synthetic"]["prof_vars"]["pt"]["profiles"]]
        t0 = y["simulation"]["origin_time"]
        t0 = t0 if isinstance(t0, datetime) else datetime.fromisoformat(str(t0))
        return (t0 + timedelta(hours=int(np.argmax(pt)))).hour

    def test_idealtag_windstille_station_ohne_richtung(self):
        """Grundsatz W2 (creu 24.12.2026): Eine durchgehend windstille Station ohne --richtung schreibt einen Idealtag
        mit wind_10m 0 und richtung null; er baut als LES, Oberfläche und RANS ohne Richtung. Derselbe Idealtag mit
        Wind über 0 und richtung null wird mit genau msg.forcing.wind_without_direction abgelehnt (de, en), ohne
        Jobordner."""
        import importlib
        from klimacheck_web import sprachmodul
        from klimacheck_core.meldungen import Meldung
        sys.path.insert(0, str(HIER.parents[2] / "site" / "gemeinsam" / "scripts"))
        sa = importlib.import_module("station_antrieb")
        import datetime as dt
        st = self.r / "station"; st.mkdir()
        kopf = "Name: x\nAggregation: Stunde\n\nTimeStamp;Avg;MinTime;Min;MaxTime;Max\n"
        zeilen = {"temp": [], "hum": [], "wind": []}
        for i in range(72):
            t = dt.datetime(2026, 7, 19) + dt.timedelta(hours=i)
            z = t.strftime("%-d.%-m.%Y %H:%M:%S")
            for k, v in (("temp", f"{20 + t.hour / 2:.1f}".replace(".", ",")), ("hum", f"{80 - t.hour / 2:.1f}".replace(".", ",")),
                         ("wind", "0,0")):
                zeilen[k].append(f"{z};{v};{z};0;{z};0")
        for k, z in zeilen.items():
            (st / f"{k} juli 26.csv").write_text(kopf + "\n".join(z) + "\n", encoding="utf-8")
        sa.main([str(st), "--tage", "2026-07-19", "2026-07-20", "--ziel", str(self.r / "reihe"), "--name", "still",
                 "--station-utc", "2"])
        datei = self.r / "reihe" / "still_antrieb.json"
        werte = json.loads(datei.read_text(encoding="utf-8"))["werte"]
        self.assertIsNone(werte["richtung"])
        self.assertEqual(werte["wind_10m"], 0)
        for modus in ("les", "oberflaeche", "rans"):
            with self.subTest(modus=modus):
                fall = f"kc_still_{modus}"
                self.bauen(fall, "2026-07-20", "--antrieb", str(datei), modus=modus)
                fj = json.loads((self.jobs / fall / f"{fall}_fall.json").read_text(encoding="utf-8"))
                self.assertIsNone(fj["antrieb"]["richtung"])
                # Oberfläche: schmaler Rand ohne Windpuffer, also kein Pufferzusatz (Teil 4a-B, creu 25.12.2026)
                self.assertEqual(fj["windregel"]["puffer_zusatz"],
                                 None if modus == "oberflaeche" else "windstill_ohne_richtung")
        mit_wind = self.r / "reihe" / "still_wind_antrieb.json"
        d = json.loads(datei.read_text(encoding="utf-8"))
        d["werte"]["wind_10m"] = 2.0
        mit_wind.write_text(json.dumps(d), encoding="utf-8")
        with self.assertRaises(Meldung) as m:
            self.bauen("kc_still_wind", "2026-07-20", "--antrieb", str(mit_wind))
        self.assertEqual(m.exception.code, "msg.forcing.wind_without_direction")
        for s in ("de", "en"):
            text = sprachmodul.text(m.exception.code, m.exception.params, s)
            self.assertTrue(text and "{" not in text and not text.startswith("msg."), (s, text))
        self.assertFalse((self.jobs / "kc_still_wind").exists())

    def test_sommer_winter_und_idealtag_im_winter(self):
        from klimacheck_core.meldungen import Meldung  # noqa: F401
        # fall.json sprachunabhängig: Kürzel der Zeitzonendatenbank (creu 24.12.2026, C2)
        for fall, tag, versatz, kuerzel, origin, tmax in (("kc_sommer", "2026-07-20", 2, "CEST", "2026-07-20 06:00:00", 14),
                                                          ("kc_winter", "2026-01-15", 1, "CET", "2026-01-15 07:00:00", 15)):
            with self.subTest(tag=tag):
                z = self.bauen(fall, tag)
                rz = json.loads((self.jobs / fall / f"{fall}_rezept.json").read_text())["rechnung"]
                self.assertEqual(rz["utc_versatz"], versatz)
                o = z["ortszeit"]
                self.assertEqual((o["zeitzone"], o["utc_versatz"], o["kuerzel"], o["umstellungstag"]),
                                 ("Europe/Berlin", versatz, kuerzel, False))
                self.assertEqual(o["anzeige"], f"{kuerzel}, UTC+{versatz}")
                self.assertNotIn("abweichung", o)
                self.assertEqual(z["origin_utc"], origin)
                # Idealtag: Tmax um 16 Uhr Ortszeit = 14 UTC im Sommer, 15 UTC im Winter
                self.assertEqual(self.tmax_utc(fall), tmax)

    def test_beide_umstellungstage_mit_vermerk(self):
        for fall, tag, versatz in (("kc_maerz", "2026-03-29", 2), ("kc_oktober", "2026-10-25", 1)):
            with self.subTest(tag=tag):
                o = self.bauen(fall, tag, modus="oberflaeche")["ortszeit"]
                self.assertEqual((o["utc_versatz"], o["umstellungstag"]), (versatz, True))
                self.assertIn("Umstellungstag", o["vermerk"])
                self.assertIn("12 Uhr", o["vermerk"])

    def test_abweichender_wert_paket_ohne_zone_und_ohne_paket(self):
        from klimacheck_core.meldungen import Meldung
        self.assertEqual(self.bauen("kc_gleich", "2026-07-20", "--utc-versatz", "2", "--nur-rezept")["fall"], "kc_gleich")
        with self.assertRaises(Meldung) as m:
            self.bauen("kc_abw", "2026-07-20", "--utc-versatz", "1")
        self.assertEqual(m.exception.code, "msg.local_time.utc_offset_differs")
        self.assertFalse((self.jobs / "kc_abw").exists())
        import shutil
        ohne = self.r / "paket_ohne_zone"
        shutil.copytree(self.r / "paket", ohne)
        pj = json.loads((ohne / "paket.json").read_text())
        pj.pop("zeitzone")
        (ohne / "paket.json").write_text(json.dumps(pj))
        with self.assertRaises(Meldung) as m:
            self.bauen("kc_ohne", "2026-07-20", paket=ohne)
        self.assertEqual(m.exception.code, "msg.local_time.time_zone_missing")
        pj["zeitzone"] = "America/New_York"                   # zweites Paket mit anderer Zone
        (ohne / "paket.json").write_text(json.dumps(pj))
        self.bauen("kc_ny", "2026-07-20", "--nur-rezept", paket=ohne)
        self.assertEqual(json.loads((self.jobs / "kc_ny" / "kc_ny_rezept.json").read_text())["rechnung"]["utc_versatz"], -4)
        static = str(self.r / "q_static")
        fb.paket_static(ausschneiden(hof(), 0, 30, 0, 40), static, 180.0, 12, 12, 6, "2026-06-27 06:00:00 +00")
        with self.assertRaises(Meldung) as m:
            fb.main(["--quelle", static, "--jobs", str(self.jobs), "--fall", "kc_quelle", "--tag", "2026-07-20"])
        self.assertEqual(m.exception.code, "msg.local_time.utc_offset_required")
        self.assertFalse((self.jobs / "kc_quelle").exists())


class PalmQuelltextFall(unittest.TestCase):
    """PALM-Quelltextkorrekturen je LES-Fall (creu 24.12.2026, 25.12.2026): mit bekannter palmrun-Konfiguration schreibt
    der Bau USER_CODE/synthetic_turbulence_generator_mod.f90 und nesting_offl_mod.f90 und die Nachweise in fall.json,
    nur bei LES. Ohne Konfiguration
    oder ohne Konfigurationsdatei (kein PALM, wie in diesen Tests) baut er weiter und nennt den Grund; die Korrektur
    folgt vor dem Start. Eine Quelle ohne die Fundstelle bricht mit Meldung ab, ohne fall.json."""

    def setUp(self):
        sys.path.insert(0, str(HIER.parents[2] / "core" / "tests"))
        from test_palm_quelltext import QUELLE, QUELLE_ECKEN, arbeitsordner
        from klimacheck_core.standort import schreibe_paket
        self.tmp = tempfile.TemporaryDirectory()
        self.r = Path(self.tmp.name)
        schreibe_paket(ausschneiden(hof(), 0, 30, 0, 40), self.r / "paket")
        self.jobs = self.r / "jobs"
        self.quelle, self.quelle_ecken, self.arbeitsordner = QUELLE, QUELLE_ECKEN, arbeitsordner
        self.arbeit = arbeitsordner(self.r)

    def tearDown(self):
        self.tmp.cleanup()

    def bauen(self, fall, modus, *extra):
        return fb.main(["--paket", str(self.r / "paket"), "--jobs", str(self.jobs), "--fall", fall, "--modus", modus,
                        "--tag", "2026-07-20", "--von", "8", "--bis", "18", *extra])

    def test_les_hat_die_datei_rans_und_oberflaeche_nicht(self):
        from klimacheck_core import palm_quelltext as pq
        konfig = ["--palm-arbeit", str(self.arbeit), "--palmrun-optionen", '-c gfortran_test -a "d3#" -X 8']
        for modus in ("les", "rans", "oberflaeche"):
            with self.subTest(modus=modus):
                f = self.bauen(f"kc_pq_{modus}", modus, *konfig)
                job = self.jobs / f"kc_pq_{modus}"
                fj = json.loads((job / f"kc_pq_{modus}_fall.json").read_text())
                self.assertEqual(fj["palm_quelltext"], f["palm_quelltext"])
                self.assertNotIn("palm_quelltext_offen", fj)
                nx, ny = fj["zellen"][:2]                      # Kernzahl nach Gebietsgröße, höchstens -X 8
                from klimacheck_core.laufzeit import kerne_fuer_gebiet
                self.assertEqual(fj["palm_prozesse"], kerne_fuer_gebiet(nx, ny, 8))
                if modus == "les":
                    ziel = job / "USER_CODE" / pq.DATEI
                    self.assertEqual(ziel.read_text(), pq.datei_korrigieren(self.quelle, pq.DATEI)[0])
                    self.assertEqual([e["grund"] for e in fj["palm_quelltext"]], list(pq.GRUENDE))
                    self.assertEqual(fj["palm_quelltext"][1]["sha256"], pq.sha256(ziel.read_bytes()))
                    n = fj["palm_quelltext"][0]
                    self.assertEqual((n["datei"], n["grund"], n["sha256"], n["quelle_sha256"]),
                                     (f"USER_CODE/{pq.DATEI}", pq.GRUND, pq.sha256(ziel.read_bytes()),
                                      pq.sha256(self.quelle.encode())))
                    ecken = job / "USER_CODE" / pq.DATEI_ECKEN            # Eckenkorrektur (creu 25.12.2026)
                    self.assertEqual(ecken.read_text(), pq.datei_korrigieren(self.quelle_ecken, pq.DATEI_ECKEN)[0])
                    n = fj["palm_quelltext"][pq.GRUENDE.index(pq.GRUND_ECKEN)]
                    self.assertEqual((n["datei"], n["grund"], n["sha256"]),
                                     (f"USER_CODE/{pq.DATEI_ECKEN}", pq.GRUND_ECKEN, pq.sha256(ecken.read_bytes())))
                else:
                    self.assertEqual(fj["palm_quelltext"], [])
                    self.assertFalse((job / "USER_CODE").exists())

    def test_druckloeser_nach_prozessen(self):
        """Drucklöser (creu 28.12.2026): neue LES ab 8 Prozessen poisfft_sm, sonst poisfft, ausdrücklich in der
        Namelist und in fall.json; npex/npey ungesetzt. Oberfläche und RANS ohne Angabe und ohne Zeile."""
        from unittest import mock
        from klimacheck_core import laufzeit
        def p3d(fall):
            return (self.jobs / fall / "INPUT" / f"{fall}_p3d").read_text()
        def fj(fall):
            return json.loads((self.jobs / fall / f"{fall}_fall.json").read_text())
        for x, punkte, erwartet, n in (("8", 1, "poisfft_sm", 8), ("4", 1, "poisfft", 4),
                                       ("8", laufzeit.PUNKTE_JE_PROZESS, None, None)):
            fall = f"kc_dl_{x}_{punkte}"
            with self.subTest(x=x, punkte=punkte), mock.patch.object(laufzeit, "PUNKTE_JE_PROZESS", punkte):
                self.bauen(fall, "les", "--palm-arbeit", str(self.arbeit), "--palmrun-optionen", f"-c gfortran_test -X {x}")
                f = fj(fall)
                n = f["palm_prozesse"] if n is None else n
                erwartet = erwartet or ("poisfft_sm" if n >= 8 else "poisfft")
                self.assertEqual(f["druckloeser"], {"psolver": erwartet, "regel": "nach_prozessen", "prozesse": n,
                                                    "poisfft_sm_ab": 8})
                t = p3d(fall)
                self.assertEqual(t.count(f"    psolver              = '{erwartet}',\n"), 1)
                self.assertNotIn("npex", t)
                self.assertNotIn("npey", t)
        self.bauen("kc_dl_ohne", "les")                          # Prozesszahl unbekannt: poisfft
        self.assertEqual(fj("kc_dl_ohne")["druckloeser"]["psolver"], "poisfft")
        self.assertIsNone(fj("kc_dl_ohne")["druckloeser"]["prozesse"])
        for modus in ("rans", "oberflaeche"):
            with self.subTest(modus=modus), mock.patch.object(laufzeit, "PUNKTE_JE_PROZESS", 1):
                fall = f"kc_dl_{modus}"
                self.bauen(fall, modus, "--palm-arbeit", str(self.arbeit), "--palmrun-optionen", "-c gfortran_test -X 8")
                self.assertNotIn("druckloeser", fj(fall))
                self.assertNotIn("psolver", p3d(fall))
                self.assertIsNone(json.loads((self.jobs / fall / f"{fall}_rezept.json").read_text())["rechnung"]["druckloeser"])

    def test_druckloeser_poisfft_sm_ausdruecklich(self):
        """Expertenmodus (creu 29.12.2026): ausdrücklich poisfft_sm gilt ab 4 Prozessen auch unter 8; darunter oder
        ohne bekannte Prozesszahl verweigert der Bau (PAC0231), ohne Namelist und fall.json."""
        import hashlib
        from unittest import mock
        from klimacheck_core import laufzeit
        from klimacheck_core.meldungen import Meldung
        for x, ok in (("4", True), ("2", False), (None, False)):
            fall = f"kc_dl_sm_{x}"
            with self.subTest(x=x), mock.patch.object(laufzeit, "PUNKTE_JE_PROZESS", 1):
                v = self.bauen(fall, "les", "--nur-rezept")
                pfad = Path(v["fallrezept"]["datei"])
                d = json.loads(pfad.read_text())
                d["rechnung"]["druckloeser"] = "poisfft_sm"
                pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
                sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
                aufruf = ["--rezept", str(pfad), "--rezept-sha256", sha]
                if x:
                    aufruf += ["--palm-arbeit", str(self.arbeit), "--palmrun-optionen", f"-c gfortran_test -X {x}"]
                if ok:
                    f = fb.main(aufruf)
                    self.assertEqual((f["druckloeser"]["psolver"], f["druckloeser"]["prozesse"]), ("poisfft_sm", 4))
                    self.assertIn("    psolver              = 'poisfft_sm',\n",
                                  (self.jobs / fall / "INPUT" / f"{fall}_p3d").read_text())
                else:
                    with self.assertRaises(Meldung) as m:
                        fb.main(aufruf)
                    self.assertEqual(m.exception.code, "msg.case_recipe.pressure_solver_too_few_processes")
                    self.assertFalse((self.jobs / fall / f"{fall}_fall.json").exists())

    def test_druckloeser_altes_rezept_ohne_zeile(self):
        """Altes LES-Rezept ohne Drucklöser (vor dem 28.12.2026): keine psolver-Zeile, kein Eintrag in fall.json,
        die Rezeptdatei und ihre Prüfsumme bleiben unverändert."""
        import hashlib
        from unittest import mock
        from klimacheck_core import laufzeit
        v = self.bauen("kc_dl_alt", "les", "--nur-rezept")
        pfad = Path(v["fallrezept"]["datei"])
        d = json.loads(pfad.read_text())
        self.assertEqual(d["rechnung"].pop("druckloeser"), "nach_prozessen")
        pfad.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
        sha = hashlib.sha256(pfad.read_bytes()).hexdigest()
        with mock.patch.object(laufzeit, "PUNKTE_JE_PROZESS", 1):
            fb.main(["--rezept", str(pfad), "--rezept-sha256", sha, "--palm-arbeit", str(self.arbeit),
                     "--palmrun-optionen", "-c gfortran_test -X 8"])
        job = self.jobs / "kc_dl_alt"
        self.assertNotIn("psolver", (job / "INPUT" / "kc_dl_alt_p3d").read_text())
        self.assertNotIn("druckloeser", json.loads((job / "kc_dl_alt_fall.json").read_text()))
        self.assertEqual(hashlib.sha256(pfad.read_bytes()).hexdigest(), sha)

    def test_ohne_konfiguration_baut_weiter_und_nennt_den_grund(self):
        f = self.bauen("kc_pq_ohne", "les")
        self.assertEqual((f["palm_quelltext"], f["palm_quelltext_offen"]), ([], "konfiguration_unbekannt"))
        self.assertNotIn("palm_prozesse", json.loads((self.jobs / "kc_pq_ohne" / "kc_pq_ohne_fall.json").read_text()))
        f = self.bauen("kc_pq_fehlt", "les", "--palm-arbeit", str(self.r / "kein_palm"), "--palmrun-optionen", "-c x")
        self.assertEqual((f["palm_quelltext"], f["palm_quelltext_offen"]), ([], "konfiguration_fehlt"))
        self.assertFalse((self.jobs / "kc_pq_fehlt" / "USER_CODE").exists())
        with self.assertRaises(SystemExit):                       # nur beide Angaben zusammen
            self.bauen("kc_pq_halb", "les", "--palm-arbeit", str(self.arbeit))

    def test_quelle_ohne_fundstelle_bricht_ab(self):
        from klimacheck_core.meldungen import Meldung
        self.arbeitsordner(self.r, quelle=self.quelle.replace("a33(k) = r33(k)", "a33(k) = 2*r33(k)"))
        with self.assertRaises(Meldung) as m:
            self.bauen("kc_pq_alt", "les", "--palm-arbeit", str(self.arbeit), "--palmrun-optionen", "-c gfortran_test")
        self.assertEqual(m.exception.code, "msg.palm_source.location_not_unique")
        self.assertFalse((self.jobs / "kc_pq_alt" / "kc_pq_alt_fall.json").exists())


class WindstilleUndDruckFall(unittest.TestCase):
    """Punkt 4 und 2 (creu 24.12.2026) im Bau: Windstille ohne Richtung, feste Richtung im Fall, Druck gefüllt oder
    angenommen in fall.json."""

    setUp = GemessenerAntrieb.setUp
    tearDown = GemessenerAntrieb.tearDown

    def reihe_mit(self, name, kopf=None, stunde=lambda i, h: h):
        d = json.loads(self.reihe.read_text())
        d.update(kopf or {})
        d["stunden"] = [stunde(i, dict(h)) for i, h in enumerate(d["stunden"])]
        p = self.reihe.with_name(f"{name}_protokoll.json")
        p.write_text(json.dumps(d))
        return p

    def bauen(self, fall, reihe, *extra, modus="les"):
        return fb.main(["--quelle", self.static, "--utc-versatz", "2", "--jobs", str(self.jobs), "--fall", fall,
                        "--tag", "2026-06-27", "--von", "8", "--bis", "10", "--modus", modus,
                        "--antrieb-reihe", str(reihe), *HAND, *extra])

    def windstill(self):
        return self.reihe_mit("still", {"richtung": None, "richtung_herkunft": "Windstille"},
                              lambda i, h: dict(h, wind=0.0, wind_gemessen=0.0))

    def test_windstille_bei_les_ohne_richtung(self):
        z = self.bauen("kc_still_les", self.windstill())
        self.assertIsNone(z["richtung_geografisch"])
        self.assertEqual(z["richtung_herkunft"], "Windstille")
        self.assertEqual(z["windregel"]["puffer_zusatz"], "windstill_ohne_richtung")
        self.assertIn("Windstille ohne Richtung", (self.jobs / "kc_still_les" / "kc_still_les.yaml").read_text().splitlines()[0])

    def test_windstille_mit_mindestwind_oberflaeche_und_rans(self):
        from klimacheck_core.meldungen import Meldung
        for modus in ("oberflaeche", "rans"):
            with self.subTest(modus=modus):
                fall = f"kc_still_{modus}"
                with self.assertRaises(Meldung) as m:
                    self.bauen(fall, self.windstill(), modus=modus)
                self.assertEqual(m.exception.code, "msg.forcing.case_direction_required")
                self.assertFalse((self.jobs / fall).exists())          # Abbruch beim Anlegen, nicht erst beim Bau
                z = self.bauen(fall, self.windstill(), "--richtung-fall", "200", modus=modus)
                self.assertEqual((z["richtung_geografisch"], z["richtung_herkunft"]), (200.0, "im Fall vorgegeben"))
                self.assertEqual(z["windregel"]["richtung_grund"], "rechenart")   # fest wegen der Rechenart (Zeile 15)
        z = self.bauen("kc_still_ofl0", self.windstill(), "--wind-min", "0", modus="oberflaeche")
        self.assertIsNone(z["richtung_geografisch"])
        with self.assertRaises(Meldung) as m:                           # Reihe mit Richtung: keine feste Angabe
            self.bauen("kc_mit_fest", self.reihe_mit("mitr", stunde=lambda i, h: dict(h, richtung_gemessen=250.0)),
                       "--richtung-fall", "90", modus="oberflaeche")
        self.assertEqual(m.exception.code, "msg.forcing.case_direction_not_allowed")

    def aufgehoben(self):
        """Reihe mit 2 m/s, deren Richtungen sich im Fenster 6–20 Uhr Ortszeit und im ganzen Ausschnitt genau
        aufheben (Dreiergruppen 0/120/240 Grad, Rest paarweise 90/270 Grad)."""
        from klimacheck_core import antrieb, fallrezept
        r = {"tag": "2026-06-27", "modus": "oberflaeche", "wind_min": None, "utc_versatz": 2, "palm": {}}
        d = json.loads(self.reihe.read_text())
        for h in d["stunden"]:
            h.update(wind=2.0, wind_gemessen=2.0, richtung_gemessen=0.0)
        kopie = fallrezept.reihenkopie(d, r)[0]["stunden"]
        fenster = [h["utc"] for h in antrieb._ortstag(kopie, "2026-06-27", 2)]
        rest = [h["utc"] for h in kopie if h["utc"] not in fenster]
        richtung = {u: 120.0 * (k % 3) for k, u in enumerate(fenster)}
        drei = 3 if len(rest) % 2 else 0
        richtung.update({u: 120.0 * k for k, u in enumerate(rest[:drei])})
        richtung.update({u: 90.0 if k % 2 else 270.0 for k, u in enumerate(rest[drei:])})
        self.assertEqual(len(fenster) % 3, 0)
        return self.reihe_mit("aufg", {"richtung": None, "richtung_herkunft": "Winde heben sich auf"},
                              lambda i, h: dict(h, wind=2.0, wind_gemessen=2.0, richtung_gemessen=richtung.get(h["utc"], 0.0)))

    def test_aufgehobene_winde_oberflaeche_ohne_richtung_rans_meldet(self):
        """Ergänzung zu W2 (creu 28.12.2026): Oberflächenfall mit aufgehobenen Winden und 2 m/s lässt sich anlegen
        und bauen; Stärke 2 m/s auf der Rechenachse u, v = 0, keine Richtung. Derselbe Wind als RANS meldet weiter."""
        from klimacheck_core.antrieb import RICHTUNG_OHNE_WIRKUNG_OFL
        from klimacheck_core.meldungen import Meldung
        reihe = self.aufgehoben()
        z = self.bauen("kc_aufg_ofl", reihe, "--wind-min", "0", modus="oberflaeche")
        self.assertIsNone(z["richtung_geografisch"])
        self.assertEqual(z["richtung_herkunft"], RICHTUNG_OHNE_WIRKUNG_OFL)
        self.assertIsNone(z["antrieb"]["richtung"])
        p3d = (self.jobs / "kc_aufg_ofl" / "INPUT" / "kc_aufg_ofl_p3d").read_text()
        werte = lambda name: [float(x) for x in re.search(rf"{name}\s*=\s*([^\n]+),\n", p3d).group(1).split(",")]
        u, v, hoehen = werte("u_profile"), werte("v_profile"), werte("uv_heights")
        self.assertTrue(all(x == 0.0 for x in v))
        self.assertAlmostEqual(np.interp(10.0, hoehen, u), z["antrieb"]["wind_10m"], places=3)
        self.assertAlmostEqual(z["antrieb"]["wind_10m"], 2.0, places=3)
        with self.assertRaises(Meldung) as m:
            self.bauen("kc_aufg_rans", reihe, "--wind-min", "0", modus="rans")
        self.assertEqual(m.exception.code, "msg.forcing.wind_without_direction")     # vorhandene Prüfung W2
        self.assertFalse((self.jobs / "kc_aufg_rans" / "INPUT" / "kc_aufg_rans_p3d").exists())

    def test_druck_gefuellt_und_angenommen(self):
        z = self.bauen("kc_druck_mess", self.reihe)
        self.assertEqual(z["druck"]["quelle"], "messreihe_mittel")
        self.assertNotIn("stunden_gefuellt", z["druck"])
        gef = self.reihe_mit("gef", stunde=lambda i, h: dict(h, p_hpa_herkunft="interpoliert") if i % 2 else h)
        d = self.bauen("kc_druck_gef", gef)["druck"]
        self.assertEqual(d["quelle"], "messreihe_mittel_gefuellt")
        self.assertGreater(d["stunden_gefuellt"], 0)
        self.assertLess(d["stunden_gefuellt"], d["stunden"])
        self.assertEqual(d["stunden_angenommen"], 0)
        ann = self.reihe_mit("ann", {"druck_hpa": 1000.0},
                             lambda i, h: dict(h, p_hpa=1000.0, p_hpa_herkunft="angenommen"))
        d = self.bauen("kc_druck_ann", ann)["druck"]
        self.assertEqual((d["quelle"], d["stunden_angenommen"], d["stunden_gefuellt"]), ("messreihe_annahme", d["stunden"], 0))


if __name__ == "__main__":
    unittest.main()
