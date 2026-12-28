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


class Startordner(unittest.TestCase):
    """Eigener Startordner je Lauf (creu 28.12.2026): Verweise, wiederholter Aufruf, Aufräumen nur des Eigenen."""
    def setUp(self):
        import tempfile
        self.tmp = tempfile.TemporaryDirectory()
        self.arbeit = Path(self.tmp.name) / "palm"
        self.arbeit.mkdir()
        (self.arbeit / ".palm.config.gfortran_parallel").write_text("%base_directory /x\n")
        (self.arbeit / ".palm.config.gfortran_default").write_text("%base_directory /y\n")

    def tearDown(self):
        self.tmp.cleanup()

    def test_zwei_faelle_eigene_ordner_und_richtige_konfiguration(self):
        a = lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel -a 'd3#' -X 16")
        b = lz.startordner(self.arbeit, "kc_b", "-c gfortran_default -X 4")
        self.assertNotEqual(a, b)
        self.assertEqual((a, b), (self.arbeit / "start" / "kc_a", self.arbeit / "start" / "kc_b"))
        self.assertEqual((a / ".palm.config.gfortran_parallel").resolve(), (self.arbeit / ".palm.config.gfortran_parallel").resolve())
        self.assertEqual((b / ".palm.config.gfortran_default").read_text(), "%base_directory /y\n")
        self.assertEqual(sorted(x.name for x in a.iterdir()), [".palm.config.gfortran_parallel"])   # ohne .palm.iofiles
        self.assertEqual(sorted(x.name for x in lz.startordner(self.arbeit, "kc_c", "-X 4").iterdir()), [])  # default fehlt

    def test_wiederholter_aufruf_erneuert_verweise_und_iofiles(self):
        a = lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel")
        (self.arbeit / ".palm.iofiles").write_text("io\n")
        self.assertEqual(lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel"), a)    # Fortsetzen: gleicher Ordner
        self.assertEqual((a / ".palm.iofiles").read_text(), "io\n")
        (self.arbeit / ".palm.iofiles").unlink()
        lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel")
        self.assertFalse((a / ".palm.iofiles").is_symlink())                            # alter Verweis entfernt
        (a / ".palm.config.gfortran_parallel").unlink()
        (a / ".palm.config.gfortran_parallel").write_text("eigene Datei\n")
        lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel")
        self.assertEqual((a / ".palm.config.gfortran_parallel").read_text(), "eigene Datei\n")  # echte Datei bleibt

    def test_aufraeumen_nur_eigenes_und_nur_wenn_leer(self):
        a = lz.startordner(self.arbeit, "kc_a", "-c gfortran_parallel")
        b = lz.startordner(self.arbeit, "kc_b", "-c gfortran_parallel")
        (b / "fremd.txt").write_text("x")
        self.assertTrue(lz.startordner_entfernen(self.arbeit, "kc_a"))
        self.assertFalse(a.exists())
        self.assertFalse(lz.startordner_entfernen(self.arbeit, "kc_b"))                 # nicht leer: bleibt
        self.assertTrue((b / "fremd.txt").exists() and (b / ".palm.config.gfortran_parallel").is_symlink())
        self.assertTrue((self.arbeit / ".palm.config.gfortran_parallel").is_file())     # Ziel unberührt
        self.assertFalse(lz.startordner_entfernen(self.arbeit, "kc_gibtsnicht"))
        (self.arbeit / "start" / "kc_c").mkdir()
        (self.arbeit / "start" / "kc_c" / "anderer_verweis").symlink_to(self.arbeit / ".palm.config.gfortran_parallel")
        self.assertFalse(lz.startordner_entfernen(self.arbeit, "kc_c"))                 # fremder Verweis: bleibt

    def test_kommandozeile(self):
        import subprocess
        datei = Path(lz.__file__)
        aus = subprocess.run([sys.executable, str(datei), "startordner", str(self.arbeit), "kc_a", "-c gfortran_parallel"],
                             capture_output=True, text=True, check=True).stdout.strip()
        self.assertEqual(aus, str(self.arbeit / "start" / "kc_a"))
        subprocess.run([sys.executable, str(datei), "startordner-entfernen", str(self.arbeit), "kc_a"], check=True)
        self.assertFalse((self.arbeit / "start" / "kc_a").exists())


class FilelistNachstellung(unittest.TestCase):
    """Nachstellung ohne PALM (creu 28.12.2026): die filelist-Schleife von palmrun 25.10.1 (Z. 1128-1187), zwei Läufe
    zugleich, 200 Durchgänge je Fall. Gemeinsamer Startordner: Fehler; eigene Startordner: keiner."""
    SCHLEIFE = r"""
cd "$1"; f="$2"; go="$3"
while [ ! -e "$go" ]; do sleep 0.001; done
ls -1 -d ${f}    >   filelist  2>/dev/null
ls -1 -d ${f}.*  >>  filelist  2>/dev/null
ls -1 -d ${f}_*  >>  filelist  2>/dev/null
n=0
while read line; do
  case "$line" in "$f"*) ;; *) echo "fremde Datei: $line"; exit 2;; esac
  n=$((n + 1)); sleep 0.002
done < filelist || exit 3
[ "$n" -eq 2 ] || { echo "Zeilen: $n"; exit 5; }
rm filelist || exit 4
"""
    DURCHGAENGE = 200

    def _durchgaenge(self, gemeinsam: bool) -> int:
        import shutil, subprocess, tempfile
        if not shutil.which("bash"):
            self.skipTest("bash fehlt")
        fehler = 0
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            skript = t / "schleife.sh"; skript.write_text(self.SCHLEIFE)
            for lauf in ("a", "b"):
                (t / "jobs" / lauf).mkdir(parents=True)
                for e in ("", ".000"):
                    (t / "jobs" / lauf / f"kc_{lauf}_dynamic{e}").write_text("x")
                (t / "start" / lauf).mkdir(parents=True)
            for i in range(self.DURCHGAENGE):
                go = t / f"go{i}"
                procs = [subprocess.Popen(["bash", str(skript), str(t / "start" / ("a" if gemeinsam else lauf)),
                                           str(t / "jobs" / lauf / f"kc_{lauf}_dynamic"), str(go)],
                                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for lauf in ("a", "b")]
                go.touch()
                fehler += any(p.wait() != 0 for p in procs)
                for p in procs:
                    p.stdout.close()
        return fehler

    def test_gemeinsamer_ordner_fehler_eigene_ordner_keiner(self):
        gemeinsam, eigen = self._durchgaenge(True), self._durchgaenge(False)
        print(f"\nfilelist-Nachstellung: {self.DURCHGAENGE} Durchgänge je Fall, gemeinsamer Ordner {gemeinsam} "
              f"mit Fehler, eigene Ordner {eigen} mit Fehler")
        self.assertGreater(gemeinsam, 0)
        self.assertEqual(eigen, 0)


if __name__ == "__main__":
    unittest.main()
