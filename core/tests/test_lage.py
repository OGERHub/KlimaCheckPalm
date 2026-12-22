"""Lage und 1-km-Zelle (Projektleiter 22.12.2026, Festlegung 3): Gebietsmitte aus der Georeferenz, Zelle EPSG:3034,
origin = untere linke Ecke; Zuordnung eigener Messreihen (Festlegung 6)."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import messreihe, standort  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

# Georeferenz des Liebig-Pakets (gebaeude_hoehe_m.tif, EPSG:25832, 162 × 329, Drehung 74,2269°), gelesen 22.12.2026
LIEBIG_TRANSFORM = (0.2718276743553515, -0.96234594375129, 483759.70094872883,
                    -0.96234594375129, -0.2718276743553515, 5628259.277656068)
LIEBIG_DREHUNG = 74.22694688786993


def paket(ordner: Path, transform, spalten: int, zeilen: int, epsg: int, drehung: float) -> Path:
    import rasterio
    from affine import Affine
    ordner.mkdir(parents=True)
    (ordner / "paket.json").write_text(json.dumps({"epsg": epsg, "drehung_grad": drehung, "breite": 0.0, "laenge": 0.0}))
    with rasterio.open(ordner / "gebaeude_hoehe_m.tif", "w", driver="GTiff", width=spalten, height=zeilen, count=1,
                       dtype="float32", crs=f"EPSG:{epsg}", transform=Affine(*transform)) as r:
        r.write(np.zeros((1, zeilen, spalten), dtype="float32"))
    return ordner


class Zelle(unittest.TestCase):
    def test_zellgrenze_gehoert_zur_oestlichen_und_noerdlichen_zelle(self):
        self.assertEqual(standort.zelle_3034(3916000.0, 2672000.0, 3034), {"rechtswert": 3916500, "hochwert": 2672500})
        self.assertEqual(standort.zelle_3034(3915999.9, 2671999.9, 3034), {"rechtswert": 3915500, "hochwert": 2671500})

    def test_steinmuehle_station(self):
        # Lage aus HERKUNFT.md der Station (EPSG:25832) → EPSG:3034 3915415/2668549 m → Zelle 3915500/2668500
        z = standort.zelle_aus_lage({"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832})
        self.assertEqual(z, {"rechtswert": 3915500, "hochwert": 2668500})
        b, l = standort.nach_wgs84(482950.78, 5624263.05, 25832)
        self.assertEqual(standort.zelle_aus_lage({"breite": b, "laenge": l}), z)

    def test_lage_fehlt_oder_ungueltig(self):
        for lage in (None, {}, {"rechtswert": 1.0, "hochwert": 2.0}):
            with self.assertRaises(Meldung) as m:
                standort.zelle_aus_lage(lage)
            self.assertEqual(m.exception.code, "msg.forcing.station_location_required")
        with self.assertRaises(Meldung) as m:
            standort.zelle_aus_lage({"breite": 95.0, "laenge": 8.0})
        self.assertEqual(m.exception.code, "msg.forcing.station_location_invalid")
        with self.assertRaises(Meldung) as m:      # Südpol: nicht nach EPSG:3034 abbildbar (Nachauftrag 22.12.2026, K5)
            standort.zelle_aus_lage({"breite": -90, "laenge": 0})
        self.assertEqual(m.exception.code, "msg.forcing.station_location_invalid")


class Paket(unittest.TestCase):
    def test_gedrehte_georeferenz_liebig(self):
        o = paket(Path(tempfile.mkdtemp()) / "p", LIEBIG_TRANSFORM, 162, 329, 25832, LIEBIG_DREHUNG)
        lage = standort.lage_aus_paket(o)
        self.assertEqual(lage["zelle_3034"], {"rechtswert": 3916500, "hochwert": 2672500})
        # Mitte = Transform·(W/2, H/2); Ecke unten links = Transform·(0, H)
        a, b, c, d, e, f = LIEBIG_TRANSFORM
        self.assertAlmostEqual(lage["mitte_x"], c + a * 81 + b * 164.5, places=6)
        self.assertAlmostEqual(lage["mitte_y"], f + d * 81 + e * 164.5, places=6)
        self.assertAlmostEqual(lage["ecke_x"], c + b * 329, places=6)
        self.assertAlmostEqual(lage["ecke_y"], f + e * 329, places=6)
        self.assertAlmostEqual(lage["breite"], 50.80473, places=5)
        self.assertAlmostEqual(lage["laenge"], 8.76759, places=5)
        # dieselbe Mitte aus Ecke, Zellgröße und Drehung (Standort-Objekt, speichern und palm_treiber)
        mx, my = standort.gebietsmitte_xy(lage["ecke_x"], lage["ecke_y"], 1.0, 162, 329, LIEBIG_DREHUNG)
        self.assertAlmostEqual(mx, lage["mitte_x"], places=6)
        self.assertAlmostEqual(my, lage["mitte_y"], places=6)

    def test_ungedrehtes_paket_mof_suedostquadrant(self):
        # MOF-Paket (EPSG:25832, 116 × 120, 1 m, ungedreht): Mitte des Südostquadranten = Transform·(87, 90)
        t = (1.0, 0.0, 477738.0, 0.0, -1.0, 5632206.0)
        o = paket(Path(tempfile.mkdtemp()) / "mof", t, 116, 120, 25832, 0.0)
        self.assertEqual(standort.lage_aus_paket(o)["zelle_3034"], {"rechtswert": 3910500, "hochwert": 2676500})
        self.assertEqual(standort.zelle_aus_lage({"rechtswert": 477825.0, "hochwert": 5632116.0, "epsg": 25832}),
                         {"rechtswert": 3910500, "hochwert": 2676500})


class Zuordnung(unittest.TestCase):
    def test_zuordnung_und_herkunft(self):
        d = Path(tempfile.mkdtemp())
        p = d / "r_protokoll.json"
        p.write_text(json.dumps({"quelle": {"art": "CSV"}, "stunden": []}))
        z = messreihe.zuordnung("steinmuehle", {"rechtswert": 482950.78, "hochwert": 5624263.05, "epsg": 25832},
                                {"wind": 8, "t": 2, "rh": 2})
        messreihe.zuordnen(p, z, "HERKUNFT.md der Station", daten=d)      # Pfade nur unter der Datenwurzel (C5)
        prot = json.loads(p.read_text())
        self.assertEqual((prot["standort"], prot["zelle_3034"], prot["messhoehen_m"]),
                         ("steinmuehle", {"rechtswert": 3915500, "hochwert": 2668500}, {"wind": 8.0, "t": 2.0, "rh": 2.0}))
        self.assertIn("Zelle (EPSG:3034, 1 km): Rechtswert 3915500", (d / "HERKUNFT.md").read_text())

    def test_pflichtangaben(self):
        with self.assertRaises(Meldung) as m:
            messreihe.zuordnung("", {"breite": 50.8, "laenge": 8.7})
        self.assertEqual(m.exception.code, "msg.forcing.series_site_required")
        with self.assertRaises(Meldung) as m:
            messreihe.zuordnung("liebig", {"breite": 50.8, "laenge": 8.7}, {"wind": 0})
        self.assertEqual(m.exception.code, "msg.forcing.measurement_height_invalid")
        with self.assertRaises(Meldung) as m:
            messreihe.zuordnung("liebig", {"breite": 50.8, "laenge": 8.7}, {"druck": 2})
        self.assertEqual(m.exception.code, "msg.forcing.measurement_height_invalid")


if __name__ == "__main__":
    unittest.main()
