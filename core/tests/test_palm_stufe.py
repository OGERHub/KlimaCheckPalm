"""PALM-Übersetzung nach CPU-Stufe (creu 25.12.2026): vorgetäuschte CPUs (alt, AVX2, AVX-512, unbekannt, gemischte
Kerne), Bestätigung, abgeleitete Konfiguration, Metadaten und Prüfung vor dem Start."""
import json
import tempfile
import unittest
from pathlib import Path

from klimacheck_core import palm_stufe as ps
from klimacheck_core.meldungen import Meldung

ALT = "fpu sse sse2 cx8 cmov mmx"                     # vor x86-64-v2
V2 = ALT + " cx16 lahf_lm popcnt pni sse4_1 sse4_2 ssse3"
AVX2 = V2 + " avx avx2 bmi1 bmi2 f16c fma abm movbe xsave"
AVX512 = AVX2 + " avx512f avx512bw avx512cd avx512dq avx512vl"


def cpuinfo(*flags, modell="Testprozessor"):
    return "\n".join(f"processor\t: {i}\nvendor_id\t: GenuineIntel\nmodel name\t: {modell}\nflags\t\t: {f}\n"
                     for i, f in enumerate(flags))


def ok_probe(compiler, optionen):
    return True, "kc_stufe_probe ok"


class Cpu(unittest.TestCase):
    def angeboten(self, text, kernarten=None, architektur="x86_64", probe=ok_probe):
        a = ps.abfrage(ps.cpu_lesen(text, kernarten, architektur), probe_fn=probe)
        return ps.angeboten(a), a

    def test_vorgetaeuschte_cpus(self):
        for name, text, erwartet in (
                ("alt", cpuinfo(ALT, ALT), ["konservativ", "nativ"]),
                ("avx2", cpuinfo(AVX2, AVX2), ["konservativ", "v2", "v3", "nativ"]),
                ("avx512", cpuinfo(AVX512), ["konservativ", "v2", "v3", "v4", "nativ"])):
            with self.subTest(cpu=name):
                self.assertEqual(self.angeboten(text)[0], erwartet)
        _, a = self.angeboten(cpuinfo(AVX2))
        v4 = next(e for e in a["stufen"] if e["stufe"] == "v4")
        self.assertEqual((v4["grund"], v4["fehlt"]), ("cpu_fehlt", ["avx512bw", "avx512cd", "avx512dq", "avx512f", "avx512vl"]))

    def test_unbekannte_cpu_nur_konservativ(self):
        for text, arch in (("", "x86_64"), (cpuinfo(AVX512), "aarch64"), ("processor : 0\n", "x86_64")):
            with self.subTest(arch=arch, text=text[:12]):
                stufen, a = self.angeboten(text, architektur=arch)
                self.assertEqual(stufen, ["konservativ"])
                self.assertTrue(all(e["grund"] == "cpu_unbekannt" for e in a["stufen"][1:]))

    def test_gemischte_kerne_schnittmenge(self):
        # P-Kerne mit AVX-512, E-Kerne ohne: v4 und nativ nicht angeboten, v3 schon
        stufen, a = self.angeboten(cpuinfo(AVX512, AVX2, modell="Hybrid"), ["cpu_atom", "cpu_core"])
        self.assertEqual(stufen, ["konservativ", "v2", "v3"])
        self.assertTrue(a["cpu"]["gemischt"])
        self.assertEqual(next(e for e in a["stufen"] if e["stufe"] == "nativ")["grund"], "gemischte_merkmale")
        # gleiche Merkmale auf beiden Kernarten (wie i9-14900HX): alles bis v3 und nativ
        stufen, a = self.angeboten(cpuinfo(AVX2, AVX2), ["cpu_atom", "cpu_core"])
        self.assertEqual(stufen, ["konservativ", "v2", "v3", "nativ"])
        self.assertTrue(a["cpu"]["gemischt"] and a["cpu"]["merkmale_gleich"])

    def test_probeprogramm_entscheidet(self):
        stufen, a = self.angeboten(cpuinfo(AVX512), probe=lambda c, o: (o != "-march=x86-64-v4", "unbekannte Option"))
        self.assertNotIn("v4", stufen)
        self.assertEqual(next(e for e in a["stufen"] if e["stufe"] == "v4")["grund"], "probe_fehlgeschlagen")

    def test_wahl_nur_bestaetigt_und_angeboten(self):
        _, a = self.angeboten(cpuinfo(AVX2))
        self.assertEqual(ps.waehlen(a, None, False), "konservativ")
        self.assertEqual(ps.waehlen(a, "konservativ", False), "konservativ")
        self.assertEqual(ps.waehlen(a, "v3", True), "v3")
        for stufe, bestaetigt, code in (("v3", False, "msg.palm_level.confirmation_required"),
                                        ("v4", True, "msg.palm_level.not_offered"),
                                        ("avx", True, "msg.palm_level.unknown")):
            with self.subTest(stufe=stufe), self.assertRaises(Meldung) as e:
                ps.waehlen(a, stufe, bestaetigt)
            self.assertEqual(e.exception.code, code)

    def test_cpu_kann_fuer_den_start(self):
        avx2 = ps.cpu_lesen(cpuinfo(AVX2), architektur="x86_64")
        alt = ps.cpu_lesen(cpuinfo(ALT), architektur="x86_64")
        self.assertEqual(ps.cpu_kann(avx2, "v3"), [])
        self.assertIn("avx2", ps.cpu_kann(alt, "v3"))
        self.assertEqual(ps.cpu_kann(alt, "konservativ"), [])
        self.assertEqual(ps.cpu_kann(alt, "nativ", sorted(set(AVX2.split()))), sorted(set(AVX2.split()) - set(ALT.split())))

    def test_probe_mit_gfortran(self):
        import shutil
        if not shutil.which("gfortran"):
            self.skipTest("gfortran fehlt")
        with tempfile.TemporaryDirectory() as d:
            self.assertTrue(ps.probe("gfortran", "", Path(d))[0])
            self.assertFalse(ps.probe("gfortran", "-march=gibt-es-nicht", Path(d))[0])


class Fassung(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.arbeit = Path(self.tmp.name)
        (self.arbeit / ".palm.config.basis").write_text(
            "%base_directory /x\n%user_source_path /jobs/$run_identifier/USER_CODE\n"
            "%compiler_options_rrtmg  -cpp -O3 -ffpe-trap=invalid\n%compiler_options        -cpp -O3 -Wall -I /usr/include\n")
        self.avx2 = ps.cpu_lesen(cpuinfo(AVX2, AVX2), ["cpu_atom", "cpu_core"], "x86_64")
        self.alt = ps.cpu_lesen(cpuinfo(ALT), None, "x86_64")

    def depository(self, konf, stufe=None, cpu=None):
        d = self.arbeit / f"MAKE_DEPOSITORY_{konf}"
        d.mkdir()
        (d / "palm").write_text("")
        if stufe:
            ps.metadaten_schreiben(self.arbeit, konf, stufe, cpu or self.avx2, compiler="gfortran-gibt-es-nicht")

    def test_ableiten_haengt_optionen_an_und_laesst_basis(self):
        basis = (self.arbeit / ".palm.config.basis").read_text()
        ziel = ps.ableiten(self.arbeit / ".palm.config.basis", self.arbeit / ".palm.config.basis_nativ", "nativ")
        text = ziel.read_text()
        self.assertEqual((self.arbeit / ".palm.config.basis").read_text(), basis)
        self.assertIn("%compiler_options        -cpp -O3 -Wall -I /usr/include -march=native", text)
        self.assertIn("%compiler_options_rrtmg  -cpp -O3 -ffpe-trap=invalid -march=native", text)
        self.assertIn("%user_source_path /jobs/$run_identifier/USER_CODE", text)
        with self.assertRaises(ValueError):
            ps.ableiten(ziel, self.arbeit / ".palm.config.doppelt", "v3")     # schon -march
        with self.assertRaises(ValueError):
            ps.ableiten(self.arbeit / ".palm.config.basis", self.arbeit / ".palm.config.basis", "v3")

    def test_metadaten_ohne_link_und_ueber_link_gelesen(self):
        self.depository("basis_nativ", "nativ")
        d = json.loads((self.arbeit / "MAKE_DEPOSITORY_basis_nativ.stufe.json").read_text())
        self.assertEqual((d["stufe"], d["optionen"], d["cpu"]["kernarten"]), ("nativ", "-march=native", ["cpu_atom", "cpu_core"]))
        (self.arbeit / "MAKE_DEPOSITORY_basis_nativ_0_2").symlink_to("MAKE_DEPOSITORY_basis_nativ")
        self.assertEqual(ps.fassung(self.arbeit, "basis_nativ_0_2")["stufe"], "nativ")
        with self.assertRaises(ValueError):                                  # Stufe auf einem Link: abgelehnt
            ps.metadaten_schreiben(self.arbeit, "basis_nativ_0_2", "nativ", self.avx2)
        self.depository("basis")                                             # ohne Metadaten: konservativ
        self.assertEqual(ps.fassung(self.arbeit, "basis")["stufe"], "konservativ")
        self.assertEqual(ps.fassung(self.arbeit, "fehlt")["optionen"], ps.KONSERVATIV_OPTIONEN)

    def test_vor_start_cpu_sicherung_und_fall_json(self):
        self.depository("basis")
        self.depository("basis_v3", "v3")
        self.depository("basis_nativ", "nativ")
        job = self.arbeit / "jobs" / "kc_t"
        job.mkdir(parents=True)
        bau = job / "kc_t_fall.json"
        bau.write_text(json.dumps({"modus": "les"}))
        # alte CPU: Meldung statt SIGILL, fall.json unverändert
        for konf in ("basis_v3", "basis_nativ"):
            with self.subTest(konf=konf), self.assertRaises(Meldung) as e:
                ps.vor_start(job, "kc_t", self.arbeit, f"-c {konf} -X 8", fortsetzen=False, cpu=self.alt)
            self.assertEqual(e.exception.code, "msg.palm_level.cpu_unsupported")
        self.assertNotIn("palm_fassung", json.loads(bau.read_text()))
        # Start von vorn mit v3: Fassung in fall.json
        ps.vor_start(job, "kc_t", self.arbeit, "-c basis_v3 -X 8", fortsetzen=False, cpu=self.avx2)
        f = json.loads(bau.read_text())["palm_fassung"]
        self.assertEqual((f["konfiguration"], f["stufe"], f["optionen"]), ("basis_v3", "v3", "-march=x86-64-v3"))
        # Sicherung nur mit derselben Fassung
        ps.vor_start(job, "kc_t", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)
        for konf in ("basis", "basis_nativ"):
            with self.subTest(fortsetzen=konf), self.assertRaises(Meldung) as e:
                ps.vor_start(job, "kc_t", self.arbeit, f"-c {konf} -X 8", fortsetzen=True, cpu=self.avx2)
            self.assertEqual(e.exception.code, "msg.palm_level.backup_other_build")
        # älterer Fall ohne Angabe: gilt als konservativ, fortsetzbar mit der konservativen Fassung, ohne Schreiben
        alt = job.parent / "kc_alt"
        alt.mkdir()
        (alt / "kc_alt_fall.json").write_text(json.dumps({"modus": "les"}))
        vorher = (alt / "kc_alt_fall.json").read_bytes()
        ps.vor_start(alt, "kc_alt", self.arbeit, "-c basis -X 8", fortsetzen=True, cpu=self.alt)
        self.assertEqual((alt / "kc_alt_fall.json").read_bytes(), vorher)
        with self.assertRaises(Meldung):
            ps.vor_start(alt, "kc_alt", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)
        # schreiben=False (Vorprüfung im Speicher): nichts geschrieben
        ps.vor_start(alt, "kc_alt", self.arbeit, "-c basis_v3 -X 8", fortsetzen=False, schreiben=False, cpu=self.avx2)
        self.assertEqual((alt / "kc_alt_fall.json").read_bytes(), vorher)

    def test_vor_start_fortsetzen_vergleicht_compiler(self):
        """Prüfbericht C4 (creu 25.12.2026): Sicherung nur mit derselben Compilerversion fortsetzen; fehlt die Angabe
        auf einer Seite (ältere Fälle, ältere Builds), wie bisher nur Stufe und Optionen."""
        self.depository("basis_v3", "v3")
        meta = ps.metadatei(self.arbeit, "basis_v3")
        meta.write_text(json.dumps(dict(json.loads(meta.read_text()), compiler_version="GNU Fortran 13.3.0")))
        job = self.arbeit / "jobs" / "kc_c"
        job.mkdir(parents=True)
        bau = job / "kc_c_fall.json"
        bau.write_text(json.dumps({"modus": "les"}))
        ps.vor_start(job, "kc_c", self.arbeit, "-c basis_v3 -X 8", fortsetzen=False, cpu=self.avx2)
        version = json.loads(bau.read_text())["palm_fassung"]["compiler_version"]
        self.assertEqual(version, "GNU Fortran 13.3.0")
        ps.vor_start(job, "kc_c", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)   # gleich: geht
        d = json.loads(meta.read_text())
        meta.write_text(json.dumps(dict(d, compiler_version="GNU Fortran 99.0")))          # neu gebaut, anderer Compiler
        with self.assertRaises(Meldung) as e:
            ps.vor_start(job, "kc_c", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)
        self.assertEqual(e.exception.code, "msg.palm_level.backup_other_compiler")
        self.assertEqual(e.exception.params["compiler"], version)
        # Fall ohne Angabe: wie bisher fortsetzbar
        f = json.loads(bau.read_text())
        f["palm_fassung"]["compiler_version"] = None
        bau.write_text(json.dumps(f))
        ps.vor_start(job, "kc_c", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)
        # Build ohne Angabe: ebenso
        meta.write_text(json.dumps(dict(d, compiler_version=None)))
        f["palm_fassung"]["compiler_version"] = version
        bau.write_text(json.dumps(f))
        ps.vor_start(job, "kc_c", self.arbeit, "-c basis_v3 -X 8", fortsetzen=True, cpu=self.avx2)

    def test_kommandozeile_waehlen_ohne_terminal_konservativ(self):
        import contextlib
        import io
        aus, fehler = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(fehler):
            rc = ps.main(["--sprache", "de", "waehlen", "--compiler", "gfortran-gibt-es-nicht"])
        self.assertEqual((rc, aus.getvalue().strip()), (0, "konservativ"))
        self.assertIn("angeboten: konservativ", fehler.getvalue())
        aus, fehler = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(aus), contextlib.redirect_stderr(fehler):
            rc = ps.main(["--sprache", "en", "waehlen", "--compiler", "gfortran-gibt-es-nicht", "--stufe", "v3"])
        self.assertEqual(rc, 3)                   # ohne Bestätigung, oder hier: ohne Compiler nicht angeboten
        self.assertIn("PALM level v3", fehler.getvalue())

    def test_frage_nach_der_stufe(self):
        """Groß-/Kleinschreibung und Leerzeichen egal, unbekannt = erneute Frage, Enter oder Eingabeende = konservativ."""
        import contextlib
        import io
        stufen = ["konservativ", "v2", "v3"]
        T = lambda code, **p: code
        for eingaben, erwartet, hinweise in (([" V3 \n"], "v3", 0), (["Konser vativ\n"], "konservativ", 0),
                                             (["\n"], "konservativ", 0), ([""], "konservativ", 0),
                                             (["v9\n", "abc\n", "v2\n"], "v2", 2), (["x\n", ""], "konservativ", 1)):
            with self.subTest(eingaben=eingaben):
                zeilen, fehler = iter(eingaben), io.StringIO()
                with contextlib.redirect_stderr(fehler):
                    self.assertEqual(ps.stufe_erfragen(stufen, T, lambda: next(zeilen)), erwartet)
                self.assertEqual(fehler.getvalue().count("cli.palm_level.unknown_answer"), hinweise)

    def test_bestaetigung_ohne_schreibweise(self):
        """Bestätigung: Groß- und Kleinschreibung und Leerzeichen egal, leer bestätigt nicht (creu 27.12.2026)."""
        for eingabe, bestaetigt in ((" V3 \n", True), ("v 3", True), ("v3", True), ("\n", False), ("", False), ("v2", False)):
            with self.subTest(eingabe=eingabe):
                self.assertEqual(ps.antwort_lesen(eingabe) == "v3", bestaetigt)

    def test_bestaetigungstext_nennt_cpu_optionen_und_folgen(self):
        a = ps.abfrage(self.avx2, probe_fn=ok_probe)
        import sys
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web"))
        from klimacheck_web import sprachmodul
        for sprache, woerter in (("de", ("Testprozessor", "-march=native", "älteren CPUs", "letzten Stellen", "Abbrüche")),
                                 ("en", ("Testprozessor", "-march=native", "older CPUs", "last digits", "aborts"))):
            text = ps.bestaetigungstext(a, "nativ", lambda k, **p: sprachmodul.text(k, p, sprache=sprache))
            for w in woerter:
                self.assertIn(w, text)


if __name__ == "__main__":
    unittest.main()
