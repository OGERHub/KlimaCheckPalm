"""install/umgebung_ableiten.sh: zweite Instanz mit eigener Warteschlange und PALM-Konfiguration.

  .venv/bin/python -m unittest install.tests.test_umgebung_ableiten
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKRIPT = REPO / "install" / "umgebung_ableiten.sh"


class UmgebungAbleiten(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ort = Path(self.tmp.name)
        self.quelle = self.ort / "umgebung.sh"
        self.ziel = self.ort / "umgebung-0.2.sh"
        self.daten = self.ort / "daten"
        self.quelle.write_text(
            f"export KC_DATEN={self.daten}\n"
            f"export KC_BATCHES={self.daten}/batches\n"
            "export KC_PALMRUN_OPTIONEN='-c gfortran_default -a \"d3#\" -X 8 -v -z'\n"
            "export KC_ZUGANG=geheimwert\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def aufruf(self, **env):
        return subprocess.run(["bash", str(SKRIPT)], capture_output=True, text=True,
                              env=os.environ | {"QUELLE": str(self.quelle), "ZIEL": str(self.ziel)} | env)

    def wert(self, name):
        r = subprocess.run(["bash", "-c", f'. "$1"; printf %s "${name}"', "_", str(self.ziel)],
                           capture_output=True, text=True, check=True)
        return r.stdout

    def test_eigene_warteschlange_und_parallel(self):
        r = self.aufruf()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.wert("KC_BATCHES"), str(self.daten / "0.2" / "batches"))
        self.assertIn("-c gfortran_parallel", self.wert("KC_PALMRUN_OPTIONEN"))
        self.assertIn("-X 8", self.wert("KC_PALMRUN_OPTIONEN"))
        self.assertEqual(self.wert("KC_ZUGANG"), "geheimwert")             # alles andere bleibt
        self.assertEqual(self.ziel.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("geheimwert", r.stdout + r.stderr)                # keine Werte ausgeben
        self.assertTrue((self.daten / "0.2" / "batches").is_dir())
        self.assertIn("gfortran_default", self.quelle.read_text())         # Quelle unverändert

    def test_ziel_nur_mit_ersetzen(self):
        self.assertEqual(self.aufruf().returncode, 0)
        self.assertEqual(self.aufruf().returncode, 2)
        self.assertEqual(self.aufruf(ERSETZEN="1").returncode, 0)


if __name__ == "__main__":
    unittest.main()
