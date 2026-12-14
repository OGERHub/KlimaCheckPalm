"""ablage.py: eine Datenwurzel KC_DATEN, Unterordner daraus; Shell-Vorgaben gleich der Python-Vorgabe."""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import ablage  # noqa: E402

SHELL = ("install/lib.sh", "web/starten.sh", "site/standort.sh")


class Ablage(unittest.TestCase):
    def test_wurzel_und_unter(self):
        with mock.patch.dict(os.environ, {"KC_DATEN": "/x/daten"}, clear=False):
            os.environ.pop("KC_PAKETE", None)
            self.assertEqual(ablage.wurzel(), Path("/x/daten"))
            self.assertEqual(ablage.unter("KC_PAKETE", "pakete"), Path("/x/daten/pakete"))
            with mock.patch.dict(os.environ, {"KC_PAKETE": "/y/p"}):
                self.assertEqual(ablage.unter("KC_PAKETE", "pakete"), Path("/y/p"))
        with mock.patch.dict(os.environ, {"KC_DATEN": ""}):
            self.assertEqual(ablage.wurzel(), Path(ablage.VORGABE).expanduser().resolve())

    def test_shell_vorgabe_gleich(self):
        v = ablage.VORGABE.removeprefix("~/")
        for f in SHELL:
            t = (REPO / f).read_text(encoding="utf-8")
            self.assertIn("KC_DATEN", t, f)
            self.assertIn(f"$HOME/{v}", t, f)

    def test_laeufe_und_jobs(self):
        with mock.patch.dict(os.environ, {"KC_PALM_ARBEIT": "/r"}, clear=False):
            os.environ.pop("KC_JOBS", None)
            self.assertEqual((ablage.laeufe(), ablage.jobs()), (Path("/r"), Path("/r/JOBS")))
            with mock.patch.dict(os.environ, {"KC_JOBS": "/j"}):
                self.assertEqual(ablage.jobs(), Path("/j"))

    def test_shell_vorgabe_laeufe_gleich(self):
        v = ablage.LAEUFE.removeprefix("~/")
        for f in ("validation/palm/burntest/stufe_d.sh", "site/projekt_neu.sh"):
            self.assertIn(f"${{KC_PALM_ARBEIT:-$HOME/{v}}}", (REPO / f).read_text(encoding="utf-8"), f)
        self.assertIn('KC_PALM_ARBEIT="${KC_PALM_ARBEIT:-$KC_DEV/_palm_runs}"', (REPO / "install/lib.sh").read_text())
        # web/starten.sh: Jobordner folgt dem Arbeitsordner wie ablage.jobs() (Prüfbericht 14.11.2026, E10)
        st = (REPO / "web/starten.sh").read_text(encoding="utf-8")
        self.assertIn("KC_JOBS=${KC_JOBS:-$KC_PALM_ARBEIT/JOBS}", st)
        self.assertLess(st.index("export KC_PALM_ARBEIT="), st.index("export KC_JOBS="))


if __name__ == "__main__":
    unittest.main()
