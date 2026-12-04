"""site/standort.sh: ein Einstieg, Landesadapter nach standort.json (ohne GIS-Pakete)."""
import os
import subprocess
import unittest
from pathlib import Path

SITE = Path(__file__).resolve().parents[2]
SH = SITE / "standort.sh"
TESTS = Path(__file__).resolve().parent


def lauf(*args):
    return subprocess.run(["bash", str(SH), *args], capture_output=True, text=True,
                          env=dict(os.environ, KC_UMGEBUNG="/dev/null"))


class StandortSh(unittest.TestCase):
    def test_info_waehlt_adapter_nach_land(self):
        for ordner, adapter in ((TESTS / "standort_nrw", "land_nrw.py"),
                                (TESTS / "standort_he", "land_he.py")):
            r = lauf(str(ordner), "info")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn(adapter, r.stdout)
            self.assertTrue((SITE / "gemeinsam" / "scripts" / adapter).exists())

    def test_fehler(self):
        self.assertEqual(lauf(str(SITE / "gibtsnicht"), "info").returncode, 2)
        r = lauf(str(TESTS / "standort_nrw"), "quatsch")
        self.assertEqual(r.returncode, 2)
        self.assertIn("unbekannte Aktion", r.stderr)
        self.assertEqual(lauf().returncode, 2)

    def test_jeder_standortordner_hat_land_und_adapter(self):
        import json
        for sj in SITE.glob("*/standort.json"):
            land = json.loads(sj.read_text(encoding="utf-8"))["land"].lower()
            self.assertTrue((SITE / "gemeinsam" / "scripts" / f"land_{land}.py").exists(), sj)


if __name__ == "__main__":
    unittest.main()
