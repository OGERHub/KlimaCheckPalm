"""Ausführbares Referenzrezept mit begrenzter synthetischer Szene."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("referenz_export",REPO/"scripts/referenz_export_pruefen.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


class Referenzexport(unittest.TestCase):
    def test_kleiner_vollstaendiger_durchlauf(self):
        with tempfile.TemporaryDirectory() as tmp:
            ziel = Path(tmp)/"neu"
            r = mod.durchlauf(ziel,kante_m=8)
            self.assertTrue(r["bestanden"],r)
            self.assertFalse(r["modellstart"])
            self.assertTrue(r["archiv"]["quellen_unveraendert"])
            self.assertTrue((ziel/"bericht.json").exists())
            with self.assertRaises(FileExistsError):
                mod.durchlauf(ziel,kante_m=8)

    def test_grenzen_ohne_dateizugriff(self):
        for kante in (0,51,8.5,True):
            with self.assertRaises(ValueError):
                mod.szene(kante)
        self.assertEqual(mod.szene(50).form,(50,50))


if __name__ == "__main__":
    unittest.main()
