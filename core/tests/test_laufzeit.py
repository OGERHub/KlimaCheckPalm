import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from klimacheck_core import laufzeit as lz  # noqa: E402


class Laufzeit(unittest.TestCase):
    def test_je_puffer(self):
        self.assertAlmostEqual(lz.rate(2), 1.6)
        self.assertAlmostEqual(lz.rate(5.0), 2.1)

    def test_kerne_fuer_gebiet(self):
        # creu 28.12.2026: größte Zweierpotenz <= hoechstens mit mindestens PUNKTE_JE_PROZESS Punkten je Prozess
        for nx, ny, hoechstens, n in ((129, 129, 16, 4), (211, 379, 32, 16), (296, 488, 32, 32), (296, 488, 16, 16),
                                      (211, 379, 8, 8), (20, 20, 16, 1), (129, 129, 1, 1)):
            with self.subTest(nx=nx, ny=ny, hoechstens=hoechstens):
                self.assertEqual(lz.kerne_fuer_gebiet(nx, ny, hoechstens), n)
        self.assertAlmostEqual(lz.rate(3.0), lz.WAND_JE_LES_MIN)        # ungemessen: Vorgabe
        self.assertAlmostEqual(lz.rate(None), lz.WAND_JE_LES_MIN)

    def test_messung_geht_vor(self):
        self.assertAlmostEqual(lz.rate(5, {5.0: 3.0}), 3.0)

    def test_palm_konfiguration(self):
        # 0.2: paralleles NetCDF für die Flächenausgabe (install/02b_palm_parallel.sh, ADR 0006)
        self.assertEqual(lz.PALM_KONFIG, "gfortran_parallel")
        self.assertEqual(lz.palmrun_optionen(8), '-c gfortran_parallel -a "d3#" -X 8 -v -z')

    def test_schaetzung(self):
        self.assertAlmostEqual(lz.schaetzung_min(60, 2.0), lz.FEST_MIN + 96.0)
        self.assertAlmostEqual(lz.schaetzung_min(0), lz.FEST_MIN)


class Kerne(unittest.TestCase):
    def sysfs(self, d, kerne_je_cpu, hybrid=None):
        import pathlib
        d = pathlib.Path(d)
        for c, kern in kerne_je_cpu.items():
            t = d / "system" / "cpu" / f"cpu{c}" / "topology"; t.mkdir(parents=True)
            (t / "physical_package_id").write_text("0"); (t / "core_id").write_text(str(kern))
        (d / "system" / "cpu" / "online").write_text(f"0-{len(kerne_je_cpu) - 1}")
        if hybrid:
            (d / "cpu_core").mkdir(); (d / "cpu_core" / "cpus").write_text(hybrid)
        return d

    def test_hybrid_nur_p_kerne_ohne_hyperthreads(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            # wie i9-14900HX: CPU 0–15 = 8 P-Kerne mit je 2 Threads, 16–31 = 16 E-Kerne
            d = self.sysfs(tmp, {**{c: c // 2 for c in range(16)}, **{c: 100 + c for c in range(16, 32)}}, "0-15")
            self.assertEqual(lz.leistungskerne(d), 8)
            self.assertEqual(lz.kerne(obergrenze=64, sysfs=d), 8)
            self.assertEqual(lz.kerne(obergrenze=6, sysfs=d), 4)          # Zweierpotenz unter der Grenze

    def test_ohne_hybrid_alle_physischen(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = self.sysfs(tmp, {c: c // 2 for c in range(24)})        # 12 Kerne, 24 Threads
            self.assertEqual(lz.leistungskerne(d), 12)
            self.assertEqual(lz.kerne(obergrenze=64, sysfs=d), 8)

    def test_ohne_erkennung_vorgabe(self):
        import pathlib
        self.assertIsNone(lz.leistungskerne(pathlib.Path("/gibt/es/nicht")))
        self.assertEqual(lz.kerne(obergrenze=64, sysfs=pathlib.Path("/gibt/es/nicht")), 8)


if __name__ == "__main__":
    unittest.main()
