"""try_holen.py: Zellwahl im EPSG:3034-Gitter und Ablage einer TRY-ZIP mit HERKUNFT.md (ohne Netz)."""
import io
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import try_holen  # noqa: E402

KOPF = "Koordinatensystem : Lambert konform konisch\nRechtswert        : 3915500 Meter\nFormat: (i7)\n***\n"


class Zelle(unittest.TestCase):
    def test_zelle_nach_rasterregel(self):
        """Korrektur 22.12.2026 (C1): die Zelle, die den Ort enthält (wie standort.zelle_3034), auch auf der
        Zellgrenze; nicht der nächste Mittelpunkt."""
        z = [{"id": "39155002668500", "x": 3915500, "y": 2668500}, {"id": "39165002668500", "x": 3916500, "y": 2668500},
             {"id": "39155002667500", "x": 3915500, "y": 2667500}]
        self.assertEqual(try_holen.zelle_waehlen(z, 3915501.2, 2668496.2)["id"], "39155002668500")
        self.assertEqual(try_holen.zelle_waehlen(z, 3915999.999, 2668500.0)["id"], "39155002668500")
        self.assertEqual(try_holen.zelle_waehlen(z, 3916000.0, 2668500.0)["id"], "39165002668500")   # Grenze: Ost
        self.assertEqual(try_holen.zelle_waehlen(z, 3915700.0, 2668000.0)["id"], "39155002668500")   # Grenze: Nord
        self.assertEqual(try_holen.zelle_waehlen(z, 3915700.0, 2667999.9)["id"], "39155002667500")
        with self.assertRaises(SystemExit):
            try_holen.zelle_waehlen(z, 3914000.0, 2668500.0)
        with self.assertRaises(SystemExit):              # Zelle des Orts fehlt in der Portalantwort
            try_holen.zelle_waehlen(z[:1], 3916000.0, 2668500.0)


class Ablage(unittest.TestCase):
    def test_zip_ablegen(self):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            z.writestr("product_wgs84_x/TRY2015_507694087595_Somm.dat", KOPF + "1 2 3\n")
            z.writestr("product_wgs84_x/TRY2045_507694087595_Somm.dat", KOPF + "1 2 3\n")
            z.writestr("product_wgs84_x/../boese.txt", "x")
        with tempfile.TemporaryDirectory() as t:
            ziel = try_holen.ablegen(b.getvalue(), "t.zip", "Test", (50.77, 8.76),
                                     {"id": "39155002668500", "x": 3915500, "y": 2668500}, Path(t))
            self.assertEqual(ziel.name, "507694087595")
            self.assertTrue((ziel / "HERKUNFT.md").read_text().count("GeoNutzV"))
            self.assertFalse((Path(t) / "boese.txt").exists())          # keine Pfade aus der ZIP
            with self.assertRaises(SystemExit):                          # Kachel liegt schon vor
                try_holen.ablegen(b.getvalue(), "t.zip", "Test", wurzel=Path(t))


if __name__ == "__main__":
    unittest.main()
