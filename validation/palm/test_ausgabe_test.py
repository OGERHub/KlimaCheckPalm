"""Ausgabetest: Erkennung von Laufzeitabbrüchen (ausgabe_test.laufzeitfehler) sowie Szenario- und J1-Konfigurationsauflösung
in validation/palm/ausgabe_test.sh.

  .venv/bin/python -m unittest validation.palm.test_ausgabe_test
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ausgabe_test  # noqa: E402

SKRIPT = Path(__file__).resolve().parent / "ausgabe_test.sh"

# Ausschnitt aus palmrun_ausgabe_00.log, at_steinmuehle_standard_12070928 (07.12.2026)
SIGFPE = """
Program received signal SIGFPE: Floating-point exception - erroneous arithmetic operation.

Backtrace for this error:
#0  0x89699223e59 in ???
#2  0x89698e4532f in ???
\tat ./signal/../sysdeps/unix/sysv/linux/x86_64/libc_sigaction.c:0
#3  0x89699029429 in _ZGVbN2vv_atan2_sse4
\tat ../sysdeps/x86_64/fpu/multiarch/svml_d_atan22_core_sse4.S:110
#4  0x60e5f8cf984e in __diagnostic_output_quantities_mod_MOD_doq_3d_data_averaging
\tat /home/x/_palm_runs/MAKE_DEPOSITORY_gfortran_parallel/diagnostic_output_quantities_mod.f90:1352
#5  0x5c2c8ccecb94 in __module_interface_MOD_module_interface_3d_data_averaging
\tat /home/x/_palm_runs/MAKE_DEPOSITORY_gfortran_parallel/module_interface.f90:1661
"""


class Laufzeitfehler(unittest.TestCase):
    def test_sigfpe(self):
        self.assertEqual(ausgabe_test.laufzeitfehler(SIGFPE),
                         "SIGFPE in diagnostic_output_quantities_mod.f90:1352 (doq_3d_data_averaging)")

    def test_ohne_signal(self):
        self.assertIsNone(ausgabe_test.laufzeitfehler("palmrun finished"))

    def test_ohne_fortran_zeile(self):
        self.assertEqual(ausgabe_test.laufzeitfehler("Program received signal SIGSEGV: x\n#0 0x1 in ???"),
                         "SIGSEGV ohne Fortran-Zeile im Backtrace")


class AusgabeTestSkript(unittest.TestCase):
    def test_szenario_erbprojekt_und_j1_palm_konfig(self):
        with tempfile.TemporaryDirectory() as tmp:
            ort = Path(tmp)
            daten = ort / "daten"
            (daten / "projekte" / "liebig" / "paket").mkdir(parents=True)
            (daten / "projekte" / "liebig" / "paket" / "paket.json").write_text("{}", encoding="utf-8")
            (daten / "projekte" / "liebig_kurs" / "varianten").mkdir(parents=True)
            (daten / "projekte" / "liebig_kurs" / "projekt.json").write_text(
                json.dumps({"standort": "liebig"}), encoding="utf-8")
            sz_pfad = daten / "projekte" / "liebig_kurs" / "varianten" / "kliebig_sz1.json"
            sz_pfad.write_text(json.dumps({"name": "kliebig_sz1", "massnahmen": []}), encoding="utf-8")

            arbeit = ort / "arbeit"
            jobs = ort / "jobs"
            jobs.mkdir(parents=True)
            pm_bin = ort / "pmeteo_venv" / "bin"
            pm_bin.mkdir(parents=True)
            (pm_bin / "activate").write_text("", encoding="utf-8")
            (pm_bin / "pmeteo").write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
            (pm_bin / "pmeteo").chmod(0o755)

            aufrufe = ort / "aufrufe.json"
            fb_mock = ort / "fb_mock.py"
            fb_mock.write_text(
                "import json, sys\nfrom pathlib import Path\n"
                "args = sys.argv[1:]\n"
                "fall = args[args.index('--fall') + 1]\n"
                "jobs = Path(args[args.index('--jobs') + 1])\n"
                "(jobs / fall).mkdir(parents=True, exist_ok=True)\n"
                "(jobs / fall / f'{fall}.yaml').write_text('')\n"
                f"Path({str(aufrufe)!r}).write_text(json.dumps({{'fb': args}}))\n",
                encoding="utf-8",
            )
            at_mock = ort / "at_mock.py"
            at_mock.write_text(
                "import json, sys\nfrom pathlib import Path\n"
                f"p = Path({str(aufrufe)!r})\n"
                "d = json.loads(p.read_text())\n"
                "d['at'] = sys.argv[1:]\n"
                "p.write_text(json.dumps(d))\n",
                encoding="utf-8",
            )
            umgebung = ort / "umgebung-0.2.sh"
            umgebung.write_text(
                f"export KC_DATEN={daten}\n"
                f"export KC_PALM_ARBEIT={arbeit}\n"
                f"export KC_JOBS={jobs}\n"
                f"export KC_PMETEO_VENV={ort / 'pmeteo_venv'}\n"
                "export KC_PALMRUN_OPTIONEN='-c gfortran_parallel_0_2 -a \"d3#\" -X 8 -v -z'\n",
                encoding="utf-8",
            )
            env = os.environ | {
                "KC_UMGEBUNG": str(umgebung),
                "SZENARIO": "kliebig_sz1",
                "FALL_BAUEN": str(fb_mock),
                "AUSGABE_TEST_PY": str(at_mock),
                "PATH": f"{pm_bin}:{os.environ.get('PATH', '')}",
            }
            r = subprocess.run(["bash", str(SKRIPT), "liebig_kurs", "standard"],
                               capture_output=True, text=True, env=env)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            daten_aufruf = json.loads(aufrufe.read_text(encoding="utf-8"))
            self.assertIn("--szenario", daten_aufruf["fb"])
            self.assertEqual(daten_aufruf["fb"][daten_aufruf["fb"].index("--szenario") + 1], str(sz_pfad))
            self.assertEqual(daten_aufruf["fb"][daten_aufruf["fb"].index("--paket") + 1],
                             str(daten / "projekte" / "liebig" / "paket"))
            self.assertEqual(daten_aufruf["at"][daten_aufruf["at"].index("--konfig") + 1], "gfortran_parallel_0_2")

            # Fehlendes Szenario bricht sauber mit Exitcode 2 ab:
            r_fehlt = subprocess.run(["bash", str(SKRIPT), "liebig_kurs", "standard"],
                                     capture_output=True, text=True, env=env | {"SZENARIO": "gibt_es_nicht"})
            self.assertEqual(r_fehlt.returncode, 2)


if __name__ == "__main__":
    unittest.main()
