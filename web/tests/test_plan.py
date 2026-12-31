"""Plan als Zeichenvorlage (klimacheck_web/plan.py): Ablage mit Herkunft, Umrechnung aufs gedrehte Modellgitter.

Braucht rasterio, sonst übersprungen.
  python3 -m unittest web/tests/test_plan.py
"""
import importlib.util
import json
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

import numpy as np

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "core"))
from klimacheck_core.standort import Standort, modell_zu_welt  # noqa: E402

HAT_RIO = importlib.util.find_spec("rasterio") is not None


def standort(drehung=0.0):
    ny, nx = 20, 30
    z = np.zeros((ny, nx))
    return Standort("hof", 50.0, 7.0, 25832, 1000.0, 2000.0, 1.0, z, np.full((ny, nx), 4), np.ones((ny, nx)),
                    drehung_grad=drehung)


def geotiff(x0, y0, breite_m, hoehe_m, crs="EPSG:25832", aufloesung=0.5):
    """RGB-GeoTIFF: Westhälfte rot, Osthälfte blau (Welt-Ost)."""
    import rasterio
    from rasterio.io import MemoryFile
    from rasterio.transform import from_origin
    w, h = int(breite_m / aufloesung), int(hoehe_m / aufloesung)
    a = np.zeros((3, h, w), dtype=np.uint8)
    a[0, :, : w // 2] = 255
    a[2, :, w // 2:] = 255
    kw = dict(driver="GTiff", width=w, height=h, count=3, dtype="uint8",
              transform=from_origin(x0, y0 + hoehe_m, aufloesung, aufloesung))
    if crs:
        kw["crs"] = crs
    with MemoryFile() as m:
        with m.open(**kw) as d:
            d.write(a)
        return m.read()


@unittest.skipUnless(HAT_RIO, "rasterio fehlt")
class Plan(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.p = Path(self.tmp.name) / "projekte" / "hof"
        self.p.mkdir(parents=True)

    def tearDown(self):
        self.tmp.cleanup()

    def test_gitter_wie_modell_zu_welt(self):
        from klimacheck_web.plan import gitter_transform
        for dreh in (0.0, 74.2, -30.0):
            s, p = standort(dreh), 3
            tr = gitter_transform(s, p)
            for c, r in ((0, 0), (17, 41), (89, 59)):
                u, v = (c + 0.5) * s.zelle / p, s.form[0] * s.zelle - (r + 0.5) * s.zelle / p
                erwartet = modell_zu_welt(s, u, v)
                x, y = c + 0.5, r + 0.5
                np.testing.assert_allclose((tr.a * x + tr.b * y + tr.c, tr.d * x + tr.e * y + tr.f), erwartet, atol=1e-6)

    def test_ohne_koordinatensystem_abgelehnt(self):
        from klimacheck_web import plan
        with self.assertRaisesRegex(ValueError, "Koordinatensystem"):
            plan.ablegen(self.p, standort(), "foto.tif", geotiff(990, 1990, 50, 40, crs=None))
        with self.assertRaisesRegex(ValueError, "GeoTIFF"):
            plan.ablegen(self.p, standort(), "foto.png", b"x")
        self.assertFalse((self.p / "eingaben" / "planung").exists())

    def test_ausserhalb_abgelehnt(self):
        from klimacheck_web import plan
        with self.assertRaisesRegex(ValueError, "überdeckt"):
            plan.ablegen(self.p, standort(), "weit.tif", geotiff(5000, 5000, 50, 40))

    def test_ablegen_herkunft_und_bild(self):
        import rasterio  # noqa: F401
        from rasterio.io import MemoryFile
        from klimacheck_web import plan
        s = standort()
        r = plan.ablegen(self.p, s, "Pflanzplan Liebig.tif", geotiff(990, 1990, 50, 40), "Test")
        self.assertEqual((r["name"], r["neu"]), ("pflanzplan_liebig", True))
        self.assertEqual(r["ueberdeckung"], 1.0)
        o = self.p / "eingaben" / "planung"
        h = json.loads((o / "pflanzplan_liebig.herkunft.json").read_text())
        self.assertEqual((h["original"], h["bemerkung"], h["epsg_plan"]), ("Pflanzplan Liebig.tif", "Test", 25832))
        self.assertIn(f"{h['sha256']}  ./pflanzplan_liebig.tif", (o / "PRUEFSUMMEN.sha256").read_text())
        self.assertFalse(plan.ablegen(self.p, s, "Pflanzplan Liebig.tif", geotiff(990, 1990, 50, 40))["neu"])
        r2 = plan.ablegen(self.p, s, "Pflanzplan Liebig.tif", geotiff(991, 1990, 50, 40))   # neue Fassung
        self.assertEqual((r2["name"], r2["neu"], r2["fassung_von"]), ("pflanzplan_liebig_2", True, "pflanzplan_liebig"))
        self.assertFalse(plan.ablegen(self.p, s, "anders benannt.tif", geotiff(991, 1990, 50, 40))["neu"])
        self.assertEqual([x["name"] for x in plan.liste(self.p)], ["pflanzplan_liebig", "pflanzplan_liebig_2"])
        # Bild: Seitenverhältnis der Karte, Gebiet 1000–1030 liegt ganz im Plan 990–1040, Grenze rot/blau bei x=1015
        with MemoryFile(plan.bild(s, plan.pfad(self.p, "pflanzplan_liebig"))) as m, m.open() as d:
            b = d.read()
        k = plan.pixel_je_zelle(s)
        self.assertEqual(b.shape, (4, 20 * k, 30 * k))
        self.assertTrue((b[3] == 255).all())
        self.assertEqual(tuple(b[:3, 10 * k, 2 * k]), (255, 0, 0))
        self.assertEqual(tuple(b[:3, 10 * k, 28 * k]), (0, 0, 255))

    def test_gedreht_und_teilweise(self):
        """Drehung 90°: Karte oben = Welt-Ost, Karte rechts = Welt-Süd (core.standort.modell_zu_welt)."""
        from rasterio.io import MemoryFile
        from klimacheck_web import plan
        s = standort(90.0)
        r = plan.ablegen(self.p, s, "halb.tif", geotiff(990, 1985, 40, 25))   # rot x<1010, blau x>1010; y ≥ 1985
        self.assertAlmostEqual(r["ueberdeckung"], 0.5, delta=0.1)
        with MemoryFile(plan.bild(s, plan.pfad(self.p, "halb"))) as m, m.open() as d:
            b = d.read()
        k = plan.pixel_je_zelle(s)
        self.assertEqual(tuple(b[:, 2 * k, 5 * k]), (0, 0, 255, 255))      # u=5, v=18: x=1018, y=1995
        self.assertEqual(tuple(b[:, 18 * k, 5 * k]), (255, 0, 0, 255))     # v=2: x=1002
        self.assertEqual(b[3, 10 * k, 25 * k], 0)                           # u=25: y=1975, außerhalb des Plans

    def test_aufloesung_nach_zoom(self):
        from klimacheck_web import plan
        klein, gross = standort(), Standort("x", 50, 7, 25832, 0, 0, 1.0, np.zeros((329, 162)), np.zeros((329, 162)),
                                             np.zeros((329, 162)))
        self.assertEqual(plan.pixel_je_zelle(gross), 4)                  # 1400 // 329
        self.assertEqual(plan.pixel_je_zelle(gross, 8), 8)
        self.assertEqual(plan.pixel_je_zelle(gross, 99), plan.MAX_P)
        self.assertEqual(plan.pixel_je_zelle(gross, 2), 4)               # nie gröber als die Vorgabe
        self.assertEqual(plan.pixel_je_zelle(klein, 8), plan.pixel_je_zelle(klein))

    def test_wgs84_plan_nach_erneutem_laden_auf_gedrehtem_modellgitter(self):
        """Ein einfarbiger WGS84-Plan bleibt nach der Umprojektion auf UTM vollständig erhalten."""
        import hashlib
        from pyproj import Transformer
        from rasterio.io import MemoryFile
        from rasterio.transform import from_bounds
        from klimacheck_web import plan

        s = replace(standort(23), x0=500000, y0=5600000)
        w, sued, o, n = Transformer.from_crs(25832, 4326, always_xy=True).transform_bounds(
            499900, 5599900, 500100, 5600100)
        farbe = (71, 139, 203)
        with MemoryFile() as m:
            with m.open(driver="GTiff", width=64, height=64, count=3, dtype="uint8",
                        crs="EPSG:4326", transform=from_bounds(w, sued, o, n, 64, 64)) as r:
                for band, wert in enumerate(farbe, 1):
                    r.write(np.full((64, 64), wert, dtype=np.uint8), band)
            inhalt = m.read()
        gespeichert = plan.ablegen(self.p, s, "WGS84-Plan.tif", inhalt)
        self.assertEqual(gespeichert["ueberdeckung"], 1.0)
        eintrag, = plan.liste(self.p)
        self.assertEqual((eintrag["name"], eintrag["epsg_plan"]), ("wgs84-plan", 4326))
        datei = plan.pfad(self.p, eintrag["name"])
        self.assertEqual(hashlib.sha256(datei.read_bytes()).hexdigest(), hashlib.sha256(inhalt).hexdigest())
        with MemoryFile(plan.bild(s, datei)) as m, m.open() as r:
            rgba = r.read()
        p = plan.pixel_je_zelle(s)
        self.assertEqual(rgba.shape, (4, s.form[0] * p, s.form[1] * p))
        self.assertTrue((rgba[3] == 255).all())
        for band, wert in enumerate(farbe):
            np.testing.assert_array_equal(rgba[band], wert)

    def test_name_und_pfad(self):
        from klimacheck_web import plan
        self.assertEqual(plan.name_aus("../x/Plan  1.TIF"), "plan_1")
        with self.assertRaises(ValueError):
            plan.pfad(self.p, "../geheim")

    def test_luftbild_aus_laenderrezept(self):
        from klimacheck_web import plan

        with patch.object(plan, "urlopen") as oeffnen:
            antwort = oeffnen.return_value.__enter__.return_value
            antwort.headers.get_content_type.return_value = "image/png"
            antwort.read.return_value = b"\x89PNG\r\n\x1a\n"
            plan._luftbild_abrufen("he", (477738, 5632086, 477854, 5632206), 580, 600)
            url = urlsplit(oeffnen.call_args.args[0].full_url)
            self.assertEqual(url.hostname, "www.gds-srv.hessen.de")
            self.assertEqual(parse_qs(url.query), {
                "SERVICE": ["WMS"], "VERSION": ["1.3.0"], "REQUEST": ["GetMap"], "LAYERS": ["he_dop_rgb"],
                "CRS": ["EPSG:25832"], "BBOX": ["477738.000000,5632086.000000,477854.000000,5632206.000000"],
                "WIDTH": ["580"], "HEIGHT": ["600"], "FORMAT": ["image/png"], "TRANSPARENT": ["TRUE"],
            })

    def test_luftbild_auf_gedrehtem_gitter_mit_transparenz(self):
        from rasterio.io import MemoryFile
        from klimacheck_web import plan

        self.addCleanup(plan._luftbilder.clear)
        s = replace(standort(90), x0=477738, y0=5632086)

        def wms(land, bbox, breite, hoehe):
            self.assertEqual(land, "he")
            np.testing.assert_allclose(bbox, (477738, 5632056, 477758, 5632086), atol=1e-7, rtol=0)
            a = np.zeros((4, hoehe, breite), np.uint8)
            a[0, :, :breite//2] = 255        # Westen rot
            a[2, :, breite//2:] = 255        # Osten blau
            a[3, :hoehe//2, :] = 255        # nur die nördliche Hälfte deckt ab
            return plan.png(a)

        with patch.object(plan, "_luftbild_abrufen", side_effect=wms) as abrufen:
            bild, land = plan.luftbild(s)
            self.assertEqual(land, "he")
            self.assertEqual(plan.luftbild(s), (bild, land))
            abrufen.assert_called_once()
        with MemoryFile(bild) as m, m.open() as raster:
            a = raster.read()
        self.assertEqual(a.shape, (4, 100, 150))
        self.assertEqual(tuple(a[:, 10, 25]), (0, 0, 255, 255))  # Modellnord entspricht Weltost
        self.assertEqual(tuple(a[:, 90, 25]), (255, 0, 0, 255))
        self.assertEqual(a[3, 50, 125], 0)
        self.assertFalse((self.p / "eingaben").exists())

    def test_luftbild_ohne_abdeckung_und_mit_dienstfehler(self):
        from klimacheck_web import plan

        self.addCleanup(plan._luftbilder.clear)
        with patch.object(plan, "_luftbild_abrufen", side_effect=TimeoutError) as abrufen:
            with self.assertRaises(plan.KeinLuftbild):
                plan.luftbild(replace(standort(), x0=700000, y0=5900000))
            abrufen.assert_not_called()
            with self.assertRaises(plan.LuftbildNichtErreichbar):
                plan.luftbild(replace(standort(), x0=477738, y0=5632086))
            self.assertTrue(abrufen.called)

    def test_luftbild_cache_nach_gitter_und_alter(self):
        from klimacheck_web import plan

        self.addCleanup(plan._luftbilder.clear)
        s = replace(standort(), x0=477738, y0=5632086)
        with patch.object(plan.time, "monotonic", return_value=100) as jetzt, \
                patch.object(plan, "_luftbild", side_effect=[(b"eins", "he"), (b"zwei", "he"), (b"neu", "he")]) as laden:
            self.assertEqual(plan.luftbild(s), (b"eins", "he"))
            jetzt.return_value += 60 * 60
            self.assertEqual(plan.luftbild(s), (b"eins", "he"))
            laden.assert_called_once()
            self.assertEqual(plan.luftbild(replace(s, x0=s.x0 + 1)), (b"zwei", "he"))
            jetzt.return_value += 24 * 60 * 60
            self.assertEqual(plan.luftbild(s), (b"neu", "he"))
            self.assertEqual(laden.call_count, 3)


if __name__ == "__main__":
    unittest.main()
