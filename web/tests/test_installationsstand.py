"""installationsstand: fehlende KlimaCheck-Patches an PALM-meteo erkennen (wie install/pruefen.sh).

  .venv/bin/python -m unittest web.tests.test_installationsstand
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[2] / "core")]
from klimacheck_web import installationsstand as ist  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402

PATCH = """Beschreibung
--- a/paket/modul.py
+++ b/paket/modul.py
@@ -1,2 +1,2 @@
 a = 1
-b = 2
+b = 3
"""


@unittest.skipUnless(shutil.which("patch"), "patch fehlt")
class Patches(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        ort = Path(self.tmp.name)
        self.pmeteo, self.patches = ort / "_palm_meteo", ort / "patches"
        (self.pmeteo / "paket").mkdir(parents=True)
        (self.pmeteo / ".venv").mkdir()
        self.patches.mkdir()
        (self.patches / "palm_meteo_x.patch").write_text(PATCH, encoding="utf-8")
        (self.patches / "anderes.patch").write_text(PATCH, encoding="utf-8")      # nur palm_meteo_*

    def tearDown(self):
        self.tmp.cleanup()

    def stand(self, inhalt):
        (self.pmeteo / "paket/modul.py").write_text(inhalt, encoding="utf-8")
        return ist.fehlende_patches(self.pmeteo / ".venv", self.patches)

    def test_fehlt_und_angewendet(self):
        self.assertEqual(self.stand("a = 1\nb = 2\n"), ["palm_meteo_x.patch"])
        self.assertEqual(self.stand("a = 1\nb = 3\n"), [])
        self.assertEqual((self.pmeteo / "paket/modul.py").read_text(), "a = 1\nb = 3\n")   # nur Probe

    def test_ohne_pmeteo_nichts(self):
        self.assertEqual(ist.fehlende_patches(Path(self.tmp.name) / "fehlt/.venv", self.patches), [])

    def test_meldung_zweisprachig(self):
        for s in ("de", "en"):
            text = sprachmodul.meldungstext("msg.install.pmeteo_patch_missing", {"patch": "p.patch"}, s)
            self.assertIn("p.patch", text)
            self.assertIn("install/03_palm_meteo.sh", text)

    def test_echte_patchliste(self):
        self.assertEqual(sorted(p.name for p in ist.PATCHES.glob(ist.MUSTER)),
                         ["palm_meteo_25.10.1_klimacheck.patch", "palm_meteo_lad_modellgitter.patch"])


if __name__ == "__main__":
    unittest.main()
