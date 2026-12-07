"""Ausgabetest: Erkennung von Laufzeitabbrüchen im palmrun-Protokoll (ausgabe_test.laufzeitfehler).

  .venv/bin/python -m unittest validation.palm.test_ausgabe_test
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ausgabe_test  # noqa: E402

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


if __name__ == "__main__":
    unittest.main()
