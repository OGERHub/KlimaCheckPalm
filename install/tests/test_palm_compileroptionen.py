"""Compileroptionen einer neuen PALM-Konfiguration wie auf dem Arbeitsrechner, ohne -Werror (creu 26.12.2026).

Künstliche .palm.config.default nach dem Muster von PALMs CMake (PALM 25.10.1, GNU: -Ofast); die neue
.palm.config.gfortran_default, die parallele Ableitung aus install/02b_palm_parallel.sh und eine CPU-Stufe
übernehmen die Optionen; eine vorhandene Konfiguration bleibt Byte für Byte.

  .venv/bin/python -m unittest discover -s install/tests -p test_palm_compileroptionen.py
"""
import contextlib
import io
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "install"))
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "web"))
import konfiguration  # noqa: E402
from klimacheck_core import palm_stufe  # noqa: E402

NC = FFTW = "/usr/include"                        # NetCDF und FFTW unter Debian und Ubuntu
NETCDFF, FFTW3 = "/usr/lib/x86_64-linux-gnu/libnetcdff.so", "/usr/lib/x86_64-linux-gnu/libfftw3.so"
# Zeilen, die PALMs .palm.config.default.in mit share/cmake/CMakeLists.txt (GNU-Zweig) unter Debian und Ubuntu
# ergibt: cpp ohne __netcdf4, -Ofast in Compiler- und Linkerzeilen, rrtmg mit NetCDF, aber ohne FFTW
VORGABE = f"""%base_directory      /alt
%c_compiler_name         /usr/bin/cc
%compiler_name           /usr/bin/mpif90
%cpp_options             -cpp -D__gfortran -D__parallel -DMPI_REAL=MPI_DOUBLE_PRECISION -DMPI_2REAL=MPI_2DOUBLE_PRECISION -D__netcdf -D__fftw -D__rrtmg
%c_compiler_options      -Ofast -Wno-format -Wno-unused-result
%compiler_options_rrtmg  -Ofast -ffree-line-length-none -I {NC}
%compiler_options        -Ofast -ffree-line-length-none -I {NC} -I {FFTW}
%linker_options_rrtmg    -Ofast -ffree-line-length-none {NETCDFF}
%linker_options          -Ofast -ffree-line-length-none {NETCDFF} {FFTW3}
"""
OHNE_OFAST = ("compiler_options", "compiler_options_rrtmg", "linker_options", "linker_options_rrtmg")


def wert(text, name):
    return re.search(rf"^%{name}\s+(.*)$", text, re.M)[1].split()


class Compileroptionen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ort = Path(self.tmp.name)
        self.arbeit = self.ort / "palm_arbeit"
        self.arbeit.mkdir()
        self.vorgabe = self.ort / "build/.palm.config.default"
        self.vorgabe.parent.mkdir()
        self.vorgabe.write_text(VORGABE, encoding="utf-8")
        self.env = {"KC_JOBS": str(self.ort / "JOBS"), "KC_PALM_ARBEIT": str(self.arbeit), "KC_ROLLE": "gesamt"}
        self.alt = {k: os.environ.get(k) for k in self.env}
        os.environ.update(self.env)

    def tearDown(self):
        for k, v in self.alt.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def neu(self):
        cfg = self.arbeit / ".palm.config.gfortran_default"
        aus = io.StringIO()
        with contextlib.redirect_stdout(aus):
            konfiguration.palm_konfiguration("palm-schreiben", cfg, self.vorgabe, compiler_vorgabe=True)
        return cfg, aus.getvalue()

    def test_neue_konfiguration(self):
        cfg, protokoll = self.neu()
        text = cfg.read_text(encoding="utf-8")
        for name in ("compiler_options", "compiler_options_rrtmg"):
            w = wert(text, name)
            self.assertEqual(w[:3], ["-cpp", "-O3", "-ffpe-trap=invalid,zero,overflow"])
            self.assertNotIn("-Ofast", w)
            self.assertNotIn("-Werror", w)
        self.assertEqual(wert(text, "compiler_options")[-4:], ["-I", NC, "-I", FFTW])          # Include-Pfade erhalten
        self.assertEqual(wert(text, "compiler_options_rrtmg")[-2:], ["-I", NC])
        for warnung in ("-Wall", "-Wextra", "-pedantic", "-Wno-maybe-uninitialized", "-Wno-surprising"):
            self.assertIn(warnung, wert(text, "compiler_options"))
        # Präprozessor: beide NetCDF4-Schalter genau einmal, alle Angaben der Vorgabe bleiben in ihrer Reihenfolge
        cpp = wert(text, "cpp_options")
        self.assertEqual(cpp, wert(VORGABE, "cpp_options") + ["-D__netcdf4", "-D__netcdf4_parallel"])
        # Linker: -Ofast entfällt, Bibliotheken und übrige Angaben bleiben
        self.assertEqual(wert(text, "linker_options"), ["-ffree-line-length-none", NETCDFF, FFTW3])
        self.assertEqual(wert(text, "linker_options_rrtmg"), ["-ffree-line-length-none", NETCDFF])
        for name in OHNE_OFAST:
            self.assertNotIn("-Ofast", wert(text, name))
        # C-Compiler und Compilernamen wie in PALMs Vorgabe
        for name in ("c_compiler_options", "c_compiler_name", "compiler_name"):
            self.assertEqual(wert(text, name), wert(VORGABE, name))
        self.assertIn("-D__netcdf4_parallel", protokoll)
        self.assertIn("crtfastmath.o", protokoll)
        self.assertEqual(self.vorgabe.read_text(encoding="utf-8"), VORGABE)
        self.assertIn(konfiguration.PALM_VORLAGE, protokoll)
        self.assertIn("-Werror", protokoll)
        self.assertIn(konfiguration.PALM_COMPILEROPTIONEN["compiler_options"], protokoll)

    def test_netcdf4_schalter_schon_in_der_vorgabe(self):
        self.vorgabe.write_text(VORGABE.replace("-D__netcdf ", "-D__netcdf -D__netcdf4_parallel -D__netcdf4 "),
                                encoding="utf-8")
        cfg, protokoll = self.neu()
        cpp = wert(cfg.read_text(encoding="utf-8"), "cpp_options")
        for schalter in ("-D__netcdf4", "-D__netcdf4_parallel"):
            self.assertEqual(cpp.count(schalter), 1)
        self.assertEqual(cpp, wert(self.vorgabe.read_text(encoding="utf-8"), "cpp_options"))
        self.assertIn("-D__netcdf4_parallel", protokoll)

    def test_parallel_und_cpu_stufe(self):
        cfg, _ = self.neu()
        par = self.arbeit / ".palm.config.gfortran_parallel"
        skript = (REPO / "install/02b_palm_parallel.sh").read_text(encoding="utf-8")
        ableitung = re.search(r"<<'EOF'\n(import sys\nfrom pathlib import Path\nser, par.*?)\nEOF\n", skript, re.S)[1]
        subprocess.run([sys.executable, "-", str(cfg), str(par), "/opt/nf_mpi", "/opt/nc_mpi/include",
                        "/opt/nc_mpi/lib"], input=ableitung, text=True, check=True, capture_output=True)
        text = par.read_text(encoding="utf-8")
        for name in ("compiler_options", "compiler_options_rrtmg"):
            w = wert(text, name)
            self.assertEqual(w[:3], ["-cpp", "-O3", "-ffpe-trap=invalid,zero,overflow"])
            self.assertNotIn("-Werror", w)
            # 02b ersetzt das erste „-I /usr/include“ weiter: paralleles NetCDF zuerst
            self.assertIn("-I /opt/nf_mpi/include -I /opt/nc_mpi/include -I /usr/include", " ".join(w))
        for name in ("linker_options", "linker_options_rrtmg"):
            w = wert(text, name)
            self.assertNotIn("-Ofast", w)
            self.assertIn("-L/opt/nf_mpi/lib", w)
        self.assertIn(FFTW3, wert(text, "linker_options"))
        par_cpp = wert(text, "cpp_options")
        self.assertEqual([par_cpp.count(s) for s in ("-D__netcdf4", "-D__netcdf4_parallel")], [1, 1])
        stufe = palm_stufe.ableiten(par, self.arbeit / ".palm.config.gfortran_parallel_v3", "v3")
        text = stufe.read_text(encoding="utf-8")
        for name in ("compiler_options", "compiler_options_rrtmg"):
            zeile = " ".join(wert(text, name))
            self.assertTrue(zeile.startswith("-cpp -O3 -ffpe-trap=invalid,zero,overflow"), zeile)
            self.assertTrue(zeile.endswith(palm_stufe.OPTIONEN["v3"]), zeile)
            self.assertNotIn("-Werror", zeile)
        for name in OHNE_OFAST:
            self.assertNotIn("-Ofast", wert(text, name))
        self.assertEqual(wert(text, "cpp_options"), par_cpp)
        self.assertEqual(wert(text, "linker_options"), wert(par.read_text(encoding="utf-8"), "linker_options"))

    def test_vorhandene_konfiguration_bleibt(self):
        cfg, _ = self.neu()
        alt = (cfg.read_text(encoding="utf-8").replace("-Wall", "-Wall -Werror").replace(" -D__netcdf4_parallel", "")
               .replace(NETCDFF, "-Ofast " + NETCDFF)).encode()
        cfg.write_bytes(alt)
        with contextlib.redirect_stdout(io.StringIO()):
            konfiguration.palm_konfiguration("palm-schreiben", cfg, self.vorgabe, compiler_vorgabe=True)
        self.assertEqual(cfg.read_bytes(), alt)

    def test_ohne_vorgabe_unveraendert(self):
        """umgebung_ableiten.sh leitet aus einer vorhandenen Konfiguration ab: Compileroptionen bleiben."""
        ziel = self.arbeit / ".palm.config.gfortran_default_0_2"
        konfiguration.palm_konfiguration("palm-schreiben", ziel, self.vorgabe)
        for name in ("compiler_options", "cpp_options", "linker_options", "linker_options_rrtmg"):
            self.assertEqual(wert(ziel.read_text(encoding="utf-8"), name), wert(VORGABE, name))

    def test_02_palm_setzt_die_vorgabe(self):
        self.assertIn('palm-schreiben "$cfg" "$KC_PALM_BUILD/.palm.config.default" --compileroptionen',
                      (REPO / "install/02_palm.sh").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
