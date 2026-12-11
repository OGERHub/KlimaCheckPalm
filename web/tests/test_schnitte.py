"""Schnittauswertung gegen analytische Felder in künstlichen PALM-NetCDF-Dateien."""
import json
import os
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
import shutil
import subprocess
from unittest.mock import patch

import numpy as np
HAT_NC = importlib.util.find_spec("netCDF4") is not None
if HAT_NC:
    from netCDF4 import Dataset

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "web"))
from klimacheck_web import schnitte


@unittest.skipUnless(shutil.which('node'), 'node fehlt')
class SchnittJavascript(unittest.TestCase):
    def test_dynamische_auswahl_und_bodentiefen(self):
        r=subprocess.run(['node',str(Path(__file__).with_name('test_schnitte_ui.js'))],capture_output=True,text=True,timeout=20)
        self.assertEqual(r.returncode,0,r.stdout+r.stderr)


def beispiel(job, fall="f", mittel=False):
    job.mkdir(parents=True, exist_ok=True)
    (job / "OUTPUT").mkdir(exist_ok=True)
    (job / "FERTIG").write_text("")
    (job / f"{fall}_fall.json").write_text(json.dumps({"modus": "les", "dx_m": 1,
        "les_ortszeit": [9, 18], "drehung_grad": 23, "standort_id": "hof"}))
    kern = np.zeros((6, 7), bool); kern[1:5, 1:6] = True
    np.save(job / f"{fall}_kern.npy", kern)
    pfad = job / "OUTPUT" / f"{fall}_{'av_' if mittel else ''}3d.000.nc"
    with Dataset(pfad, "w") as nc:
        coords = {"time": [0, 1800], "x": np.arange(7) + .5, "y": np.arange(6) + .5,
                  "xu": np.arange(8), "yv": np.arange(7), "zu_3d": [.5, 1.5, 3, 6, 12, 24, 26, 60, 120],
                  "zw_3d": [0, 1, 2, 4, 8, 16, 25, 26, 60, 120]}
        for name, c in coords.items():
            nc.createDimension(name, len(c))
            v = nc.createVariable(name, "f8", (name,)); v[:] = c; v.units = "s" if name == "time" else "m"
        for name, zd, yd, xd, unit in (("theta", "zu_3d", "y", "x", "K"), ("q", "zu_3d", "y", "x", "kg kg-1"),
                ("u", "zu_3d", "y", "xu", "m s-1"), ("v", "zu_3d", "yv", "x", "m s-1"), ("w", "zw_3d", "y", "x", "m s-1")):
            z = np.asarray(coords[zd])[:, None, None]; y = np.asarray(coords[yd])[None, :, None]; x = np.asarray(coords[xd])[None, None, :]
            a = 100 * z + 10 * y + x
            if mittel: a = a + 50
            if name == "theta": a = a + 273.15
            if name == "q": a = a * .000001
            dims = ("time", zd, yd, xd)
            # Auch abweichende Reihenfolge der räumlichen Dimensionen auswerten.
            if name == "u": dims = ("time", yd, xd, zd); a = np.transpose(a, (1, 2, 0))
            v = nc.createVariable(name, "f8", dims, fill_value=-999999)
            v.units = unit; v[:] = np.stack([a, a + (0.000001 if name == "q" else 1)])
    return pfad


def weitere_felder(pfad):
    """Analytische Felder auf Luft-, Pflanzen- und absteigendem Bodengitter; kein PALM-Code als Vorlage."""
    with Dataset(pfad, "a") as nc:
        for dim, werte in (("zs_3d", [-.005, -.05, -.4, -2.0]), ("zpc_3d", [0, .5, 2.5])):
            nc.createDimension(dim, len(werte)); c = nc.createVariable(dim, "f8", (dim,)); c[:] = werte; c.units = "m"
        for name, zd, unit, faktor, offset in (("e", "zu_3d", "m2/s2", 1, 0),
                ("p", "zu_3d", "Pa", 1, 100001), ("custom_flux", "zu_3d", "W/m2", 1, 0),
                ("t_soil", "zs_3d", "K", 1, 273.15), ("m_soil", "zs_3d", "m3/m3", .001, 0),
                ("pcm_lad", "zpc_3d", "m2/m3", 1, 0)):
            z = np.asarray(nc[zd][:])[:, None, None]; y = np.asarray(nc["y"][:])[None, :, None]; x = np.asarray(nc["x"][:])[None, None, :]
            a = (100*z + 10*y + x) * faktor + offset
            v = nc.createVariable(name, "f8", ("time", zd, "y", "x"), fill_value=-999999)
            v.units = unit; v[:] = np.stack([a, a])


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class Extraktion(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.job = Path(self.tmp.name)
        self.datei = beispiel(self.job)

    def tearDown(self):
        self.tmp.cleanup()

    def test_achsen_kern_und_volle_gespeicherte_hoehe(self):
        m = schnitte.meta(self.job, "f")
        self.assertFalse(m["mittel"])
        self.assertEqual(m["kern_form"], [4, 5])
        self.assertEqual(m["drehung_grad"], 23)
        self.assertEqual(m["groessen"]["theta"]["koordinaten"]["x"], [.5, 1.5, 2.5, 3.5, 4.5])
        self.assertEqual(m["groessen"]["theta"]["koordinaten"]["z"], [.5, 1.5, 3, 6, 12, 24, 26, 60, 120])
        self.assertEqual(m["groessen"]["u"]["koordinaten"]["x"], [0, 1, 2, 3, 4])
        self.assertEqual(m["groessen"]["w"]["koordinaten"]["z"][-1], 120)
        self.assertEqual(m["obergrenze_m"], 120)

    def test_drei_ebenen_gegen_analytisches_feld(self):
        # F = 100 Z + 10 Y + X auf globalen PALM-Koordinaten; Kernursprung X/Y = 1 m.
        for normal, position, h, v in (("z", 1.5, "x", "y"), ("z", 120, "x", "y"), ("y", 1.5, "x", "z"), ("x", 2.5, "y", "z")):
            d = schnitte.feld(self.job, "f", "theta", normal, position, 0)
            self.assertEqual((d["horizontal"], d["vertikal"]), (h, v))
            for i, vc in enumerate(d["v_m"]):
                for j, hc in enumerate(d["h_m"]):
                    c = {normal: position, h: hc, v: vc}
                    self.assertAlmostEqual(d["feld"][i, j], 100*c["z"] + 10*(c["y"]+1) + c["x"]+1)

    def test_versetzte_komponenten_ohne_umgitterung(self):
        for g, normal, position in (("u", "x", 0), ("v", "y", 0), ("w", "z", 25)):
            d = schnitte.feld(self.job, "f", g, normal, position, 1800)
            c = {normal: position, d["horizontal"]: d["h_m"][0], d["vertikal"]: d["v_m"][0]}
            self.assertAlmostEqual(d["feld"][0, 0], 100*c["z"] + 10*(c["y"]+1) + c["x"]+1 + 1)

    def test_feuchte_und_fuellwert(self):
        q = schnitte.feld(self.job, "f", "q", "z", 1.5, 0)
        self.assertAlmostEqual(q["feld"][0, 0], .1665)
        with Dataset(self.datei, "a") as nc: nc["theta"][0, 1, 1, 1] = -999999
        d = schnitte.feld(self.job, "f", "theta", "z", 1.5, 0)
        self.assertTrue(np.isnan(d["feld"][0, 0]))

    def test_mittel_und_momentan_getrennt(self):
        beispiel(self.job, mittel=True)
        a = schnitte.feld(self.job, "f", "theta", "z", 1.5, 0, True)
        b = schnitte.feld(self.job, "f", "theta", "z", 1.5, 0, False)
        self.assertTrue(a["mittel"]); self.assertFalse(b["mittel"])
        np.testing.assert_allclose(a["feld"]-b["feld"], 50)

    def test_laufend_oberflaeche_und_unpassende_auswahl(self):
        for normal, position, zeit in (("z", 121, 0), ("x", .7, 0), ("x", 2, 20000), ("falsch", 0, 0)):
            with self.assertRaises(ValueError): schnitte.feld(self.job, "f", "theta", normal, position, zeit)
        (self.job / "FERTIG").unlink()
        with self.assertRaisesRegex(ValueError, "fertig"): schnitte.meta(self.job, "f")
        (self.job / "FERTIG").write_text("")
        f = self.job / "f_fall.json"; d = json.loads(f.read_text()); d["modus"] = "oberflaeche"; f.write_text(json.dumps(d))
        with self.assertRaisesRegex(ValueError, "LES"): schnitte.meta(self.job, "f")

    def test_projizierter_bezug_aus_fall_static_und_kern(self):
        from klimacheck_web import ergebnisse
        eingabe=self.job/'INPUT';eingabe.mkdir()
        with Dataset(eingabe/'f_static','w') as nc:
            nc.origin_x=1000.;nc.origin_y=2000.;nc.rotation_angle=90.
            nc.createVariable('crs','i4').epsg_code='EPSG:25832'
        vorher={str(p.relative_to(self.job)):p.read_bytes() for p in self.job.rglob('*') if p.is_file()}
        r=ergebnisse.raumbezug(self.job,'f')
        self.assertEqual(r['epsg'],25832)
        self.assertAlmostEqual(r['x0'],1001)
        self.assertAlmostEqual(r['y0'],1999)
        self.assertEqual(r['drehung_grad'],90)
        d=schnitte.feld(self.job,'f','theta','z',1.5,0)
        self.assertEqual(d['raumbezug'],r)
        self.assertEqual(vorher,{str(p.relative_to(self.job)):p.read_bytes() for p in self.job.rglob('*') if p.is_file()})

    def test_bestehende_dateien_bleiben_unveraendert(self):
        vorher = {str(p.relative_to(self.job)): p.read_bytes() for p in self.job.rglob('*') if p.is_file()}
        schnitte.meta(self.job, "f"); schnitte.feld(self.job, "f", "theta", "y", .5, 0)
        self.assertEqual(vorher, {str(p.relative_to(self.job)): p.read_bytes() for p in self.job.rglob('*') if p.is_file()})

    def test_3d_datei_ohne_luftvolumen_nennt_konkreten_grund(self):
        with Dataset(self.datei, 'w') as nc:
            nc.createDimension('time', 1); nc.createVariable('time', 'f8', ('time',))[:] = [0]
            nc.createVariable('t_soil', 'f8', ('time',))[:] = [290]
        m = schnitte.meta(self.job, 'f')
        self.assertEqual(m['groessen'], {})
        self.assertIn(self.datei.name, m['fehler'][0])
        self.assertIn('Volumenfelder', m['fehler'][0])

    def test_alle_gespeicherten_volumenfelder_auch_ohne_festen_katalogeintrag(self):
        weitere_felder(self.datei)
        m = schnitte.meta(self.job, 'f')
        self.assertEqual(set(m['groessen']), {'theta', 'q', 'u', 'v', 'w', 'e', 'p', 'custom_flux', 't_soil', 'm_soil', 'pcm_lad'})
        self.assertEqual(m['fehler'], [])
        for g in ('e', 'p', 'custom_flux', 'pcm_lad'):
            with self.subTest(g=g):
                d = schnitte.feld(self.job, 'f', g, 'z', .5, 0)
                self.assertAlmostEqual(d['feld'][0, 0], 66.5 + (100001 if g == 'p' else 0))
                self.assertTrue(np.isfinite(d['feld']).all())
        self.assertEqual(m['groessen']['custom_flux']['einheit'], 'W/m2')
        self.assertIn('custom_flux', m['groessen']['custom_flux']['titel'])

    def test_bodentiefe_und_feld_bleiben_auf_absteigendem_gitter_zugeordnet(self):
        weitere_felder(self.datei)
        m = schnitte.meta(self.job, 'f')
        self.assertEqual(m['groessen']['t_soil']['koordinaten']['z'], [-2, -.4, -.05, -.005])
        for normal, pos in (('z', -.4), ('y', 1.5), ('x', 2.5)):
            d = schnitte.feld(self.job, 'f', 't_soil', normal, pos, 0)
            self.assertIn('Bodenoberfläche', d['hoehenbezug'])
            self.assertEqual(d['einheit'], '°C')
            for i, vc in enumerate(d['v_m']):
                for j, hc in enumerate(d['h_m']):
                    c = {normal: pos, d['vertikal']: vc, d['horizontal']: hc}
                    self.assertAlmostEqual(d['feld'][i,j], 100*c['z']+10*(c['y']+1)+c['x']+1)

    def test_statische_pflanzengroesse_bleibt_bei_mittelwahl_verfuegbar(self):
        weitere_felder(self.datei)
        beispiel(self.job, mittel=True)
        m = schnitte.meta(self.job, 'f', mittel=True)
        self.assertTrue(m['groessen']['theta']['mittel'])
        self.assertFalse(m['groessen']['pcm_lad']['mittel'])
        self.assertEqual(m['groessen']['pcm_lad']['koordinaten']['z'], [0, .5, 2.5])
        d = schnitte.feld(self.job, 'f', 'pcm_lad', 'z', 2.5, 0, mittel=True)
        self.assertFalse(d['mittel'])
        self.assertAlmostEqual(d['feld'][0,0], 266.5)

    def test_bodenlose_orte_sind_keine_minus_273_grad_oder_trockenen_boeden(self):
        weitere_felder(self.datei)
        with Dataset(self.datei, 'a') as nc:
            nc['t_soil'][0,1,1,1]=0
            nc['m_soil'][0,1,1,1]=0
        for g in ('t_soil','m_soil'):
            d=schnitte.feld(self.job,'f',g,'z',-.05,0)
            self.assertTrue(np.isnan(d['feld'][0,0]))
            self.assertTrue(np.isfinite(d['feld'][0,1]))

    def test_rtm_leerstellen_werden_nicht_als_null_kelvin_angezeigt(self):
        with Dataset(self.datei, 'a') as nc:
            for name, unit, wert in (('rtm_mrt', 'K', 300), ('rtm_mrt_sw', 'W/m2', 100)):
                v=nc.createVariable(name, 'f8', ('time','zu_3d','y','x'));v.units=unit;v[:]=wert
            nc['rtm_mrt'][0,1,1,1]=0
        for g in ('rtm_mrt', 'rtm_mrt_sw'):
            d=schnitte.feld(self.job,'f',g,'z',1.5,0)
            self.assertTrue(np.isnan(d['feld'][0,0]))
            self.assertAlmostEqual(d['feld'][0,1],26.85 if g=='rtm_mrt' else 100)


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class SchnittAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from web.tests.test_profile import ProfilAPI
        cls.Helfer = ProfilAPI; cls.Helfer.setUpClass()

    @classmethod
    def tearDownClass(cls):
        cls.Helfer.tearDownClass()

    def setUp(self):
        self.h = self.Helfer('test_localhost_ist_kein_admin'); self.h.setUp()
        if os.environ.get('KC_TEST_OHNE_THREADS') == '1':
            import anyio.to_thread
            async def direkt(fn, *args, **kwargs):
                return fn(*args)
            ersatz=patch.object(anyio.to_thread,'run_sync',direkt)
            ersatz.start();self.addCleanup(ersatz.stop)
        self.job = self.h.sp.k.jobs / 'f'; beispiel(self.job)

    def tearDown(self):
        self.h.tearDown()

    def test_api_und_profilfreigaben(self):
        code, _, m = self.h.api('GET', '/api/ergebnis/schnitte/meta?fall=f', admin=True)
        self.assertEqual(code, 200); self.assertIn('theta', m['groessen'])
        url = '/api/ergebnis/schnitt?fall=f&groesse=theta&normal=y&position=1.5&zeit_s=0'
        code, _, d = self.h.api('GET', url, admin=True)
        self.assertEqual(code, 200); self.assertEqual(d['normal'], 'y'); self.assertAlmostEqual(d['feld'][0][0], 76.5)
        self.h.schule()
        self.assertEqual(self.h.api('GET', url)[0], 403)
        self.assertEqual(self.h.api('GET', '/api/ergebnis/schnitte/meta?fall=f')[2]['groessen'], {})
        self.assertEqual(self.h.api('GET', url, admin=True)[0], 200)
        (self.job / 'FERTIG').unlink()
        self.assertEqual(self.h.api('GET', url, admin=True)[0], 400)

    def test_ausgabe_und_meldung_in_katalogsprache(self):
        url = '/api/ergebnis/schnitt?fall=f&groesse=theta&normal=y&position=1.5&zeit_s=0'
        status, _, de = self.h.api('GET', url, admin=True)
        self.assertEqual(status, 200)
        status, _, en = self.h.api('GET', url + '&sprache=en', admin=True)
        self.assertEqual(status, 200)
        self.assertEqual(en['titel'], 'Potential temperature Θ')
        self.assertEqual(en['feld'], de['feld'])
        (self.job / 'FERTIG').unlink()
        status, _, antwort = self.h.api('GET', url, admin=True, headers={'cookie': 'kc_sprache=en'})
        self.assertEqual(status, 400)
        self.assertEqual(antwort['message'], {'code': 'msg.results.sections_finished_only', 'params': {},
                                              'text': 'Cross-sections are available only for completed simulations.'})

    def test_api_liefert_zusaetzliche_felder_boden_und_unbekannte_groessen(self):
        weitere_felder(self.job/'OUTPUT/f_3d.000.nc')
        code,_,m=self.h.api('GET','/api/ergebnis/schnitte/meta?fall=f&sprache=en',admin=True)
        self.assertEqual(code,200)
        self.assertIn('p',m['groessen']);self.assertIn('custom_flux',m['groessen'])
        self.assertEqual(m['groessen']['t_soil']['titel'],'Soil temperature t_soil')
        code,_,d=self.h.api('GET','/api/ergebnis/schnitt?fall=f&groesse=t_soil&normal=z&position=-0.05&zeit_s=0&sprache=en',admin=True)
        self.assertEqual(code,200);self.assertEqual(d['einheit'],'°C')
        self.assertAlmostEqual(d['feld'][0][0],11.5)
        self.assertIn('soil surface',d['hoehenbezug'])


@unittest.skipUnless(HAT_NC, "netCDF4 fehlt")
class AusgabeInTeilen(unittest.TestCase):
    """Ein LES-Lauf in Teilen (palmteile) schreibt je Teil einen Zyklus (.000.nc, .001.nc); die Leser sehen die
    ganze Zeitachse (ergebnisse.Dataset über netCDF4.MFDataset; PALM schreibt CDF-2 mit unbegrenzter Zeitachse)."""

    def test_zyklen_aneinandergehaengt(self):
        from klimacheck_web import ergebnisse
        with tempfile.TemporaryDirectory() as d:
            job = Path(d) / "f"
            beispiel(job)                                            # Fall, Kern, FERTIG; 3d.000 wird ersetzt
            for zyklus, zeiten in ((0, [60, 120]), (1, [180, 240])):
                pfad = job / "OUTPUT" / f"f_3d.{zyklus:03d}.nc"
                pfad.unlink(missing_ok=True)
                with Dataset(pfad, "w", format="NETCDF3_64BIT_OFFSET") as nc:
                    nc.createDimension("time", None)
                    for name, c in (("x", np.arange(7) + .5), ("y", np.arange(6) + .5), ("zu_3d", [.5, 1.5])):
                        nc.createDimension(name, len(c))
                        v = nc.createVariable(name, "f8", (name,)); v[:] = c; v.units = "m"
                    t = nc.createVariable("time", "f8", ("time",)); t.units = "seconds since 2026-07-20 10:00:00 +00"
                    t[:] = zeiten
                    th = nc.createVariable("theta", "f4", ("time", "zu_3d", "y", "x"), fill_value=-999999.0)
                    th.units = "K"
                    th[:] = np.array(zeiten, float)[:, None, None, None] + np.zeros((2, 2, 6, 7))
            self.assertEqual([p.name for p in ergebnisse.ausgabezyklen(job / "OUTPUT" / "f_3d.001.nc")],
                             ["f_3d.000.nc", "f_3d.001.nc"])
            self.assertEqual(schnitte.meta(job, "f", mittel=False)["zeiten"], [60, 120, 180, 240])
            d = schnitte.feld(job, "f", "theta", "z", .5, 180, mittel=False)
            self.assertEqual(d["zeit_s"], 180)
            self.assertTrue(np.allclose(d["feld"], 180 - 273.15))
