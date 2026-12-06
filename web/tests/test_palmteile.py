"""PALM-LES in Teilen (palmteile): Aktivierung, Fortsetzungs-Namelist, Sicherungspunkte, Sichern, Fortsetzen.

Ohne PALM: eine palmrun-Attrappe rechnet in Schritten von 60 Modellsekunden, bis end_time erreicht ist oder
DO_STOP_NOW in ihrem Arbeitsordner liegt, und schreibt wie palmrun RUN_CONTROL und Restart-Daten je Zyklus.

  python3 -m unittest web/tests/test_palmteile.py
"""
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

WEB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(WEB))
sys.path.insert(0, str(WEB.parent / "core"))
from klimacheck_web import palmteile as pt  # noqa: E402

PALMRUN = r"""#!/bin/bash
fall=$2; akt=""
while [ $# -gt 0 ]; do [ "$1" = "-a" ] && akt=$2; shift; done
job=$KC_TEST_JOB; tmp=$KC_TEST_TMP/$fall.$$; mkdir -p "$tmp" "$job/MONITORING" "$job/RESTART" "$job/SVF"
echo "aktivierung: $akt"
t=0; [[ "$akt" == d3r* ]] && t=$(cat "$job/.t")
z=$(ls "$job/MONITORING" | wc -l); z=$(printf %03d "$z")
while [ "$t" -lt "$KC_TEST_ENDE" ]; do
  sleep "${KC_TEST_SCHRITT:-0.02}"; t=$((t + 60))
  printf '  0  10  000:%02d:%02d.00  0.1A\n' $((t / 60)) $((t % 60)) >> "$job/MONITORING/${fall}_rc.$z"
  [ -f "$tmp/DO_STOP_NOW" ] && break
done
echo "$t" > "$job/.t"
[[ "$akt" == *restart* ]] && echo restart > "$job/RESTART/${fall}_d3d.$z"
[[ "$akt" == *svfout* ]] && echo svf > "$job/SVF/${fall}_svf"
rm -rf "$tmp"
echo " --> palmrun finished"
"""


class Aktivierung(unittest.TestCase):
    def test_anfang_und_fortsetzung(self):
        o = '-c gfortran_default -a "d3#" -X 8 -v -z'
        self.assertEqual(pt.aktivierung(o, False), ["-c", "gfortran_default", "-X", "8", "-v", "-z", "-a", "d3# restart svfout"])
        self.assertEqual(pt.aktivierung(o, True)[-1], "d3r restart svfin")
        self.assertEqual(pt.aktivierung(o, True, svf_vorhanden=False)[-1], "d3r restart")
        self.assertEqual(pt.aktivierung("-X 4", False)[-2:], ["-a", "d3# restart svfout"])
        self.assertEqual(pt.aktivierung('-a "d3# restart svfout"', True)[-1], "d3r restart svfin")   # nichts doppelt

    def test_p3dr_und_endzeit(self):
        with tempfile.TemporaryDirectory() as d:
            job = Path(d); (job / "INPUT").mkdir()
            (job / "INPUT" / "f_p3d").write_text(" &initialization_parameters\n    initializing_actions = 'read_from_file',\n"
                                                 " /\n &runtime_parameters\n    end_time = 32400.0,\n /\n")
            t = pt.p3dr_schreiben(job, "f").read_text()
            self.assertIn("initializing_actions = 'read_restart_data'", t)
            self.assertIn("end_time = 32400.0", t)                 # Ende bleibt; parin.f90: kein zweiter Vorlauf
            self.assertEqual(pt.endzeit_s(job, "f"), 32400.0)


class Teile(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        r = self.r = Path(self.tmp.name)
        self.job = r / "jobs" / "f"; (self.job / "INPUT").mkdir(parents=True)
        (self.job / "INPUT" / "f_p3d").write_text("initializing_actions = 'read_from_file',\nend_time = 300.0,\n")
        self.arbeit = r / "palm"; (self.arbeit / "tmp").mkdir(parents=True)
        (self.arbeit / ".palm.config.test").write_text(f"%fast_io_catalog     {self.arbeit / 'tmp'}\n")
        self.palmrun = r / "palmrun"; self.palmrun.write_text(PALMRUN)
        self.palmrun.chmod(self.palmrun.stat().st_mode | stat.S_IXUSR)
        self.env = mock.patch.dict(os.environ, KC_TEST_JOB=str(self.job), KC_TEST_TMP=str(self.arbeit / "tmp"),
                                   KC_TEST_ENDE="300")
        self.env.start()
        self.pruef = mock.patch.object(pt, "PRUEF_S", 0.01)
        self.pruef.start()

    def tearDown(self):
        self.pruef.stop()
        self.env.stop()
        self.tmp.cleanup()

    def rechnen(self, **k):
        return pt.rechnen("f", self.job, self.arbeit, str(self.palmrun), "-c test -X 4", **k)

    def test_ohne_sicherungspunkt_ein_teil_und_aufraeumen(self):
        self.assertEqual(self.rechnen(minuten=60), 0)
        log = (self.job / "palmrun.log").read_text()
        self.assertEqual(log.count("palmrun finished"), 1)
        self.assertIn("aktivierung: d3# restart svfout", log)
        self.assertEqual(pt.sicherungen(self.job, "f"), [])          # nach dem Ende gelöscht
        self.assertEqual(list((self.job / "SVF").iterdir()), [])

    def test_sicherungspunkte_bis_zum_ende(self):
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.1"):
            self.assertEqual(self.rechnen(minuten=0.15 / 60), 0)
        log = (self.job / "palmrun.log").read_text()
        teile = log.count("palmrun finished")
        self.assertGreater(teile, 1)
        self.assertEqual(log.count("aktivierung: d3r restart svfin"), teile - 1)
        self.assertEqual((self.job / ".t").read_text().strip(), "300")   # Modellzeit lückenlos bis end_time
        self.assertTrue((self.job / "INPUT" / "f_p3dr").exists())
        self.assertEqual(pt.sicherungen(self.job, "f"), [])

    def test_sichern_und_fortsetzen(self):
        import threading
        threading.Timer(0.15, lambda: (self.job / pt.SICHERN).touch()).start()   # wie warteschlange.sichern
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.05"):
            self.assertEqual(self.rechnen(minuten=60), pt.GESICHERT)
        s = pt.sicherungen(self.job, "f")
        self.assertEqual(len(s), 1)                                  # nur die jüngste Sicherung bleibt
        self.assertFalse((self.job / pt.SICHERN).exists())
        stand = int((self.job / ".t").read_text())
        self.assertLess(stand, 300)
        self.assertEqual(pt.modellzeit_s(self.job, "f"), float(stand))
        self.assertEqual(self.rechnen(fortsetzen=True, minuten=60), 0)
        log = (self.job / "palmrun.log").read_text()
        self.assertIn("aktivierung: d3r restart svfin", log)
        self.assertEqual((self.job / ".t").read_text().strip(), "300")
        self.assertEqual(pt.sicherungen(self.job, "f"), [])

    def test_fortsetzen_ohne_sicherung(self):
        self.assertEqual(self.rechnen(fortsetzen=True), 1)

    def test_absturz_behaelt_letzte_sicherung(self):
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.1"):
            # zweiter Teil stürzt ab: palmrun ohne „finished“
            alt = self.palmrun.read_text()
            self.palmrun.write_text(alt.replace('t=0; [[ "$akt" == d3r* ]] && t=$(cat "$job/.t")',
                                                't=0; [[ "$akt" == d3r* ]] && { echo "+++ palmrun crashed"; exit 1; }'))
            self.assertEqual(self.rechnen(minuten=0.15 / 60), 1)
        self.assertEqual(len(pt.sicherungen(self.job, "f")), 1)


if __name__ == "__main__":
    unittest.main()
