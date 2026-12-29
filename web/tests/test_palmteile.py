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
echo "startordner: $(pwd)"
[ -f .palm.config.test ] && echo "konfiguration im startordner"
namelist="$job/INPUT/${fall}_p3d"
[[ "$akt" == d3r* ]] && namelist="$job/INPUT/${fall}_p3dr"
ende_genau=$(awk -F= '/end_time/ {gsub(/[^0-9.]/, "", $2); print $2; exit}' "$namelist")
if [ -n "${KC_TEST_ANTRIEB_ENDE:-}" ] && awk -v ende="$ende_genau" -v grenze="$KC_TEST_ANTRIEB_ENDE" 'BEGIN {exit !(ende > grenze)}'; then
  echo "MSN0005: end_time exceeds the dynamic input time dimension"
  exit 1
fi
printf '%s\n' "$ende_genau" >> "$job/.endzeiten"
ende=$(awk -F= '/end_time/ {gsub(/[^0-9.]/, "", $2); printf "%d", $2 + 0; exit}' "$namelist")
[ -z "$ende" ] && ende=${KC_TEST_ENDE:-300}
vorlauf=$(awk -F= '/spinup_time/ {gsub(/[^0-9.]/, "", $2); printf "%d", $2 + 0; exit}' "$namelist")
[ -z "$vorlauf" ] && vorlauf=0
t=0; [[ "$akt" == d3r* ]] && t=$(cat "$job/.t")
z=$(ls "$job/MONITORING" | wc -l); z=$(printf %03d "$z")
if [[ "$akt" == d3#* ]] && [ "$vorlauf" -gt 0 ]; then
  sleep "${KC_TEST_VORLAUF:-0.05}"
  printf '  0   0  000:00:00.00  0.5A\n' >> "$job/MONITORING/${fall}_rc.$z"
  if [ -f "$tmp/DO_STOP_NOW" ]; then
    echo "0" > "$job/.t"
    [[ "$akt" == *restart* ]] && echo restart > "$job/RESTART/${fall}_d3d.$z"
    [[ "$akt" == *svfout* ]] && echo svf > "$job/SVF/${fall}_svf"
    rm -rf "$tmp"
    echo " --> palmrun finished"
    exit 0
  fi
fi
while [ "$t" -lt "$ende" ]; do
  sleep "${KC_TEST_SCHRITT:-0.02}"; t=$((t + 60))
  printf '  0  10  %03d:%02d:%02d.00  0.1A\n' $((t / 3600)) $(((t % 3600) / 60)) $((t % 60)) >> "$job/MONITORING/${fall}_rc.$z"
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
        # Ohne Sichtfaktordatei (creu 28.12.2026, RAD0058): jeder Teil berechnet die Sichtfaktoren selbst
        self.assertEqual(pt.aktivierung(o, False), ["-c", "gfortran_default", "-X", "8", "-v", "-z", "-a", "d3# restart"])
        self.assertEqual(pt.aktivierung(o, True)[-1], "d3r restart")
        self.assertEqual(pt.aktivierung("-X 4", False)[-2:], ["-a", "d3# restart"])
        self.assertEqual(pt.aktivierung('-a "d3# restart svfout"', True)[-1], "d3r restart")   # alte Angabe entfällt
        self.assertEqual(pt.aktivierung('-a "d3r restart svfin"', False)[-1], "d3# restart")

    def test_p3dr_und_endzeit(self):
        with tempfile.TemporaryDirectory() as d:
            job = Path(d); (job / "INPUT").mkdir()
            (job / "INPUT" / "f_p3d").write_text(" &initialization_parameters\n    initializing_actions = 'read_from_file',\n"
                                                 " /\n &runtime_parameters\n    end_time = 32400.0,\n /\n")
            t = pt.p3dr_schreiben(job, "f").read_text()
            self.assertIn("initializing_actions = 'read_restart_data'", t)
            self.assertIn("end_time = 32400.0", t)                 # ohne Vorgabe bleibt end_time unverändert
            self.assertEqual(pt.endzeit_s(job, "f"), 32400.0)
            t_slot = pt.p3dr_schreiben(job, "f", endzeit=1800.001).read_text()
            self.assertIn("end_time = 1800.001", t_slot)
            self.assertIn("end_time = 32400.0", (job / "INPUT" / "f_p3d").read_text())   # _p3d bleibt unangetastet

    def test_p3dr_erhaelt_regulaeres_ende_auch_bei_aufschlag_oder_rundung(self):
        # Ursprüngliche Endzeit ist eine feste Grenze, auch bei Fortran-Exponent und feinerer Präzision.
        for original, angefordert in (("32400.0", 32400.001), ("3.24D4", 36000.0),
                                     ("360.0000006", 360.00000055)):
            with self.subTest(original=original), tempfile.TemporaryDirectory() as d:
                job = Path(d); (job / "INPUT").mkdir()
                quelle = ("initializing_actions = 'read_from_file',\n"
                          f"end_time = {original},\n")
                p3d = job / "INPUT" / "f_p3d"; p3d.write_text(quelle)
                fortsetzung = pt.p3dr_schreiben(job, "f", endzeit=angefordert).read_text()
                self.assertIn(f"end_time = {original},", fortsetzung)
                self.assertEqual(p3d.read_text(), quelle)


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
        self.assertIn("aktivierung: d3# restart\n", log)
        self.assertEqual(pt.sicherungen(self.job, "f"), [])          # nach dem Ende gelöscht
        self.assertEqual(list((self.job / "SVF").iterdir()), [])

    def test_sicherungspunkte_bis_zum_ende(self):
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.1"):
            self.assertEqual(self.rechnen(minuten=0.15 / 60), 0)
        log = (self.job / "palmrun.log").read_text()
        teile = log.count("palmrun finished")
        self.assertGreater(teile, 1)
        self.assertEqual(log.count("aktivierung: d3r restart\n"), teile - 1)
        self.assertNotIn("svf", log)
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
        self.assertIn("aktivierung: d3r restart\n", log)
        self.assertNotIn("svf", log)
        self.assertEqual((self.job / ".t").read_text().strip(), "300")
        self.assertEqual(pt.sicherungen(self.job, "f"), [])

    def test_startordner_je_teil_und_beim_fortsetzen(self):
        # eigener Startordner je Lauf (creu 28.12.2026): jeder Teil startet palmrun aus <palm_arbeit>/start/<fall> und
        # findet dort die Konfiguration; palm_arbeit bleibt für Arbeitskatalog und Sicherungen
        import threading
        threading.Timer(0.15, lambda: (self.job / pt.SICHERN).touch()).start()
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.05"):
            self.assertEqual(self.rechnen(minuten=60), pt.GESICHERT)
            self.assertEqual(self.rechnen(fortsetzen=True, minuten=60), 0)
        log = (self.job / "palmrun.log").read_text()
        teile = log.count("palmrun finished")
        self.assertGreaterEqual(teile, 2)
        start = (self.arbeit / "start" / "f").resolve()
        self.assertEqual(log.count(f"startordner: {start}\n"), teile)
        self.assertEqual(log.count("konfiguration im startordner\n"), teile)
        self.assertEqual(sorted(x.name for x in (self.arbeit / "start" / "f").iterdir()), [".palm.config.test"])

    def test_fortsetzen_ohne_sicherung(self):
        self.assertEqual(self.rechnen(fortsetzen=True), 1)

    def test_start_von_vorn_loescht_sicherung_nur_mit_bestaetigung(self):
        # Prüfbericht C1, creu 24.12.2026: auch der Direktaufruf verwirft eine Sicherung nicht stillschweigend
        for ordner, name in (("RESTART", "f_d3d.004"), ("OUTPUT", "f_3d.004.nc"), ("MONITORING", "f_rc.004")):
            (self.job / ordner).mkdir(exist_ok=True)
            (self.job / ordner / name).write_text("alt")
        self.assertEqual(self.rechnen(minuten=60), 1)
        for ordner, name in (("RESTART", "f_d3d.004"), ("OUTPUT", "f_3d.004.nc"), ("MONITORING", "f_rc.004")):
            self.assertEqual((self.job / ordner / name).read_text(), "alt")
        self.assertIn("--sicherung-verwerfen", (self.job / "palmrun.log").read_text())
        self.assertFalse((self.job / ".t").exists(), "palmrun nicht gestartet")
        self.assertEqual(self.rechnen(minuten=60, verwerfen=True), 0)
        self.assertFalse((self.job / "OUTPUT" / "f_3d.004.nc").exists())
        self.assertEqual(pt.sicherungen(self.job, "f"), [])
        self.assertEqual((self.job / ".t").read_text().strip(), "300")

    def test_befehle_tragen_den_schalter_nur_nach_bestaetigung(self):
        from klimacheck_web import batch
        a = batch.teile_befehl("f", self.job, self.arbeit, "palmrun", "-X 4")
        self.assertNotIn("--sicherung-verwerfen", a)
        self.assertIn("--sicherung-verwerfen", batch.teile_befehl("f", self.job, self.arbeit, "palmrun", "-X 4",
                                                                  verwerfen=True))
        self.assertNotIn("--sicherung-verwerfen", batch.teile_befehl("f", self.job, self.arbeit, "palmrun", "-X 4",
                                                                     fortsetzen=True, verwerfen=True))

    def test_absturz_behaelt_letzte_sicherung(self):
        with mock.patch.dict(os.environ, KC_TEST_SCHRITT="0.1"):
            # zweiter Teil stürzt ab: palmrun ohne „finished“
            alt = self.palmrun.read_text()
            self.palmrun.write_text(alt.replace('t=0; [[ "$akt" == d3r* ]] && t=$(cat "$job/.t")',
                                                't=0; [[ "$akt" == d3r* ]] && { echo "+++ palmrun crashed"; exit 1; }'))
            self.assertEqual(self.rechnen(minuten=0.15 / 60), 1)
        self.assertEqual(len(pt.sicherungen(self.job, "f")), 1)

    def test_slot_sicherung_nach_vorlauf_ohne_sichtfaktordatei(self):
        """Mit spinup_time und dt_data_output_av sichert Teil 0 nach Vorlauf (t=0) und Folgeteile an Ausgabeslots."""
        p3d = self.job / "INPUT" / "f_p3d"
        p3d.write_text(
            " &initialization_parameters\n"
            "    initializing_actions = 'read_from_file',\n"
            "    spinup_time = 3600.0,\n"
            " /\n"
            " &runtime_parameters\n"
            "    end_time = 360.0,\n"
            "    dt_data_output = 180, dt_data_output_av = 180, dt_averaging_input = 10,\n"
            " /\n"
        )
        p3d_vorher = p3d.read_bytes()
        (self.job / "SVF").mkdir(exist_ok=True)
        (self.job / "SVF" / "f_svf.000").write_text("vorhanden")
        with mock.patch.dict(os.environ, KC_TEST_VORLAUF="0.05", KC_TEST_SCHRITT="0.02"):
            self.assertEqual(self.rechnen(minuten=0.04 / 60), 0)
        self.assertEqual(p3d.read_bytes(), p3d_vorher)               # Original-Namelist (SHA-256) unverändert
        log = (self.job / "palmrun.log").read_text()
        # Kein Teil liest oder schreibt Sichtfaktoren, auch mit alter SVF-Datei im Fallordner (RAD0058, 28.12.2026)
        akt = [z.split("aktivierung: ", 1)[1] for z in log.splitlines() if "aktivierung: " in z]
        self.assertEqual(akt, ["d3# restart", "d3r restart", "d3r restart"])
        self.assertFalse(any("svfout" in a or "svfin" in a for a in akt))
        self.assertEqual(list((self.job / "SVF").iterdir()), [])     # alte Datei am Laufende aufgeräumt
        self.assertEqual(log.count("palmrun finished"), 3)           # Teil 0 (Vorlauf) + Slot 180 s + Slot 360 s
        self.assertEqual((self.job / ".t").read_text().strip(), "360")
        self.assertEqual(pt.sicherungen(self.job, "f"), [])
        self.assertEqual([float(t) for t in (self.job / ".endzeiten").read_text().splitlines()],
                         [360.0, 180.001, 360.0])   # Aufschlag nur am Zwischenstand, reguläres Ende unverändert

    def test_fortsetzen_bis_zum_antriebsende_ohne_zeitueberlauf(self):
        """PALMs MSN0005-Grenze: Antrieb endet genau zur regulären Laufendzeit, auch bei kurzem letzten Slot."""
        for ende in (32400.0, 32370.0):
            with self.subTest(ende=ende):
                job = self.r / f"fortsetzung_{ende:g}"; (job / "INPUT").mkdir(parents=True)
                p3d = job / "INPUT" / "f_p3d"
                p3d.write_text("initializing_actions = 'read_from_file',\n"
                               f"end_time = {ende},\n"
                               "dt_data_output_av = 1800, dt_averaging_input = 10,\n")
                original = p3d.read_bytes()
                (job / "RESTART").mkdir()
                (job / "RESTART" / "f_d3d.017").write_text("synthetische Sicherung")
                (job / ".t").write_text("30600")
                (job / "status.json").write_text(json.dumps({
                    "zustand": "failed",
                    "sicherung": {"modellzeit_s": 30600.18, "endzeit_s": ende, "teil": 17}}))
                with mock.patch.dict(os.environ, KC_TEST_JOB=str(job), KC_TEST_ANTRIEB_ENDE=str(ende),
                                     KC_TEST_SCHRITT="0.001"):
                    self.assertEqual(pt.rechnen("f", job, self.arbeit, str(self.palmrun), "-c test -X 4",
                                                fortsetzen=True, minuten=60), 0)
                self.assertEqual([float(t) for t in (job / ".endzeiten").read_text().splitlines()], [ende])
                self.assertEqual(p3d.read_bytes(), original)
                self.assertEqual(pt.sicherungen(job, "f"), [])

    def test_slot_sichern_wartet_bis_slotende(self):
        """Anhalten und sichern (.sichern) stoppt erst am Ende des laufenden Ausgabeslots (average_count_3d == 0)."""
        import threading
        (self.job / "INPUT" / "f_p3d").write_text(
            "initializing_actions = 'read_from_file',\n"
            "spinup_time = 3600.0,\n"
            "end_time = 360.0,\n"
            "dt_data_output_av = 180, dt_averaging_input = 10,\n"
        )
        # .sichern trifft während Slot 1 (0..180 s) ein -> Teil 1 rechnet trotzdem bis 180 s fertig:
        threading.Timer(0.10, lambda: (self.job / pt.SICHERN).touch()).start()
        with mock.patch.dict(os.environ, KC_TEST_VORLAUF="0.02", KC_TEST_SCHRITT="0.06"):
            self.assertEqual(self.rechnen(minuten=60), pt.GESICHERT)
        self.assertEqual((self.job / ".t").read_text().strip(), "180")
        self.assertEqual(len(pt.sicherungen(self.job, "f")), 1)
        self.assertEqual(self.rechnen(fortsetzen=True, minuten=60), 0)
        self.assertEqual((self.job / ".t").read_text().strip(), "360")
        self.assertEqual(pt.sicherungen(self.job, "f"), [])


if __name__ == "__main__":
    unittest.main()
