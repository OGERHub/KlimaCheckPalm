"""PALM-Quelltextkorrektur je LES-Fall (klimacheck_core.palm_quelltext, creu 24.12.2026).

Eine Attrappe des PALM-Arbeitsordners (.palm.config.<konf>, MAKE_DEPOSITORY_<konf>) ersetzt das installierte PALM;
das echte PALM wird nie verändert. Der gfortran-Test übersetzt die korrigierte Schleife mit den Optionen aus der
palmrun-Konfiguration dieses Rechners und läuft nur, wenn gfortran und diese Konfiguration vorhanden sind."""
import io
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "web"))
from klimacheck_core import laufzeit, palm_quelltext as pq  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402

# Auszug wie in PALM 25.10.1 calc_coeff_matrix: davor eine andere Schleife mit demselben Kopf
QUELLE = """MODULE synthetic_turbulence_generator_mod
 CONTAINS
 SUBROUTINE calc_coeff_matrix
    DO  k = nzb+1, nzt+1
       a22(k) = r22(k) - a21(k)**2
    ENDDO

    DO  k = nzb+1, nzt+1
       a33(k) = r33(k) - a31(k)**2 - a32(k)**2
       IF ( a33(k) > 10E-6_wp )  THEN
          a33(k) =  SQRT( a33(k) )
       ELSE
          a33(k) = 10E-8_wp
       ENDIF
    ENDDO
 END SUBROUTINE calc_coeff_matrix
END MODULE synthetic_turbulence_generator_mod
"""
OPTIONEN = '-c gfortran_test -a "d3#" -X 8 -v -z'


def arbeitsordner(r: Path, quelle: str = QUELLE, user_source: str | None = None, konf: str = "gfortran_test") -> Path:
    """Attrappe von KC_PALM_ARBEIT mit Konfiguration und MAKE_DEPOSITORY."""
    arbeit = r / "palm"
    (arbeit / f"MAKE_DEPOSITORY_{konf}").mkdir(parents=True, exist_ok=True)
    (arbeit / f"MAKE_DEPOSITORY_{konf}" / pq.DATEI).write_text(quelle, encoding="utf-8")
    wert = user_source if user_source is not None else f"{r}/jobs/$run_identifier/USER_CODE"
    (arbeit / f".palm.config.{konf}").write_text(
        f"%base_data           {r}/jobs\n%user_source_path    {wert}\n%compiler_name_ser  gfortran\n", encoding="utf-8")
    return arbeit


def fall(r: Path, name="kc_t", modus="les", **mehr) -> Path:
    job = r / "jobs" / name
    job.mkdir(parents=True, exist_ok=True)
    (job / f"{name}_fall.json").write_text(json.dumps({"fall": name, "modus": modus, **mehr}), encoding="utf-8")
    return job


class Korrektur(unittest.TestCase):
    def test_genau_eine_zeile_unterschied(self):
        neu, schon = pq.korrigieren(QUELLE)
        self.assertFalse(schon)
        alt_z, neu_z = QUELLE.splitlines(), neu.splitlines()
        self.assertEqual(len(neu_z), len(alt_z) + 1)
        i = neu_z.index("    !GCC$ NOVECTOR")
        self.assertEqual(neu_z[:i] + neu_z[i + 1:], alt_z)          # sonst bytegleich
        self.assertEqual(neu_z[i + 1].strip(), "DO  k = nzb+1, nzt+1")
        self.assertTrue(neu_z[i + 2].strip().startswith("a33(k) = r33(k)"))

    def test_zweimal_anwenden_aendert_nichts(self):
        neu, _ = pq.korrigieren(QUELLE)
        self.assertEqual(pq.korrigieren(neu), (neu, True))
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            n1 = pq.anwenden(job, arbeit, OPTIONEN)
            ziel = job / "USER_CODE" / pq.DATEI
            inhalt, zeit = ziel.read_bytes(), ziel.stat().st_mtime_ns
            n2 = pq.anwenden(job, arbeit, OPTIONEN)
            self.assertEqual((ziel.read_bytes(), ziel.stat().st_mtime_ns), (inhalt, zeit))
            self.assertEqual((n1["zustand"], n2["zustand"]), ("geschrieben", "vorhanden"))
            self.assertEqual(n1["sha256"], n2["sha256"])
            self.assertEqual(n1["quelle_sha256"], pq.sha256(QUELLE.encode()))
            self.assertEqual(n1["sha256"], pq.sha256(inhalt))
            self.assertEqual((n1["datei"], n1["grund"], n1["palm_konfiguration"]),
                             ("USER_CODE/synthetic_turbulence_generator_mod.f90", "stg_a33_sqrt_vectorized", "gfortran_test"))
            # Quelle im MAKE_DEPOSITORY bleibt unverändert
            self.assertEqual((arbeit / "MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).read_text(), QUELLE)

    def test_schon_korrigierte_quelle_gilt_als_erledigt(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            neu, _ = pq.korrigieren(QUELLE)
            arbeit, job = arbeitsordner(r, quelle=neu), fall(r)
            n = pq.anwenden(job, arbeit, OPTIONEN)
            self.assertEqual(n["zustand"], "quelle_korrigiert")
            self.assertEqual((job / "USER_CODE" / pq.DATEI).read_text(), neu)

    def test_geaenderte_quelle_ergibt_meldung(self):
        doppelt = QUELLE.replace(" END SUBROUTINE", "    DO  k = nzb+1, nzt+1\n"
                                 "       a33(k) = r33(k) - a31(k)**2 - a32(k)**2\n    ENDDO\n END SUBROUTINE")
        for text, anzahl in ((QUELLE.replace("a32(k)**2\n", "a32(k)**2 + eps\n"), 0), (doppelt, 2)):
            with self.subTest(anzahl=anzahl), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r, quelle=text), fall(r)
                with self.assertRaises(Meldung) as m:
                    pq.anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, "msg.palm_source.location_not_unique")
                self.assertEqual(m.exception.params["count"], anzahl)
                self.assertFalse((job / "USER_CODE").exists())

    def test_fehlende_quelle_konfiguration_und_user_source_path(self):
        from klimacheck_web import sprachmodul
        faelle = (
            (lambda r, a: (a / "MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).unlink(), "msg.palm_source.source_missing"),
            (lambda r, a: (a / ".palm.config.gfortran_test").unlink(), "msg.palm_source.config_missing"),
            (lambda r, a: arbeitsordner(r, user_source=f"{r}/anderswo/$run_identifier/USER_CODE"),
             "msg.palm_source.user_source_path_unsuitable"),
            (lambda r, a: (a / ".palm.config.gfortran_test").write_text("%base_data x\n"),
             "msg.palm_source.user_source_path_unsuitable"),
        )
        for aendern, code in faelle:
            with self.subTest(code=code), tempfile.TemporaryDirectory() as t:
                r = Path(t)
                arbeit, job = arbeitsordner(r), fall(r)
                aendern(r, arbeit)
                with self.assertRaises(Meldung) as m:
                    pq.anwenden(job, arbeit, OPTIONEN)
                self.assertEqual(m.exception.code, code)
                for sprache in ("de", "en"):
                    text = sprachmodul.meldungstext(code, m.exception.params, sprache)
                    self.assertNotIn("{", text)
                    self.assertIn("PALM", text)

    def test_ohne_c_gilt_default_wie_palmteile(self):
        self.assertEqual(pq.konfigname("-X 8 -v"), "default")
        self.assertEqual(pq.konfigname(OPTIONEN), "gfortran_test")


class Nachtragen(unittest.TestCase):
    def test_les_bekommt_datei_und_nachweis_rans_und_oberflaeche_nicht(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit = arbeitsordner(r)
            for modus in ("les", "rans", "oberflaeche"):
                job = fall(r, f"kc_{modus}", modus, palm_quelltext_offen="konfiguration_fehlt")
                n = pq.nachtragen(job, job.name, arbeit, OPTIONEN)
                fj = json.loads((job / f"{job.name}_fall.json").read_text())
                if modus == "les":
                    self.assertTrue((job / "USER_CODE" / pq.DATEI).is_file())
                    self.assertEqual(fj["palm_quelltext"], [{**n, "nachgetragen": True}])
                    self.assertNotIn("palm_quelltext_offen", fj)
                else:
                    self.assertIsNone(n)
                    self.assertFalse((job / "USER_CODE").exists())
                    self.assertNotIn("palm_quelltext", fj)

    def test_vorhandene_datei_laesst_fall_json_unveraendert(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            (job / "USER_CODE").mkdir()
            (job / "USER_CODE" / pq.DATEI).write_text("von Hand\n")
            vorher = (job / "kc_t_fall.json").read_bytes()
            self.assertIsNone(pq.nachtragen(job, "kc_t", arbeit, OPTIONEN))
            self.assertEqual((job / "kc_t_fall.json").read_bytes(), vorher)
            self.assertEqual((job / "USER_CODE" / pq.DATEI).read_text(), "von Hand\n")

    def test_kommandozeile(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            arbeit, job = arbeitsordner(r), fall(r)
            with redirect_stdout(io.StringIO()) as aus:
                self.assertEqual(pq.main([str(job), "--palm-arbeit", str(arbeit), "--optionen", OPTIONEN, "--sprache", "en"]), 0)
            self.assertEqual(json.loads(aus.getvalue())["zustand"], "geschrieben")
            self.assertTrue((job / "USER_CODE" / pq.DATEI).is_file())
            (arbeit / f"MAKE_DEPOSITORY_gfortran_test" / pq.DATEI).unlink()
            shutil.rmtree(job / "USER_CODE")
            with redirect_stderr(io.StringIO()) as fehler:
                self.assertEqual(pq.main([str(job), "--palm-arbeit", str(arbeit), "--optionen", OPTIONEN]), 1)
            self.assertIn("PALM-Quelltextkorrektur", fehler.getvalue())


PROGRAMM = """PROGRAM stg_a33
   IMPLICIT NONE
   INTEGER, PARAMETER :: wp = KIND( 1.0D0 )
   INTEGER, PARAMETER :: nzb = 0, nzt = 15
   INTEGER :: k
   REAL(wp), DIMENSION(nzb:nzt+1) :: a31, a32, a33, r33
   DO  k = nzb, nzt+1
      r33(k) = 1.0_wp
      a31(k) = 0.5_wp
      a32(k) = 0.5_wp
   ENDDO
   a31(5) = 2.0_wp
   a31(11) = 3.0_wp
   CALL rechnen( a31, a32, a33, r33 )
   DO  k = nzb+1, nzt+1
      WRITE( *, '(I3,1X,ES25.17)' )  k, a33(k)
   ENDDO
CONTAINS
   SUBROUTINE rechnen( a31, a32, a33, r33 )
      REAL(wp), DIMENSION(nzb:nzt+1), INTENT(IN)    :: a31, a32, r33
      REAL(wp), DIMENSION(nzb:nzt+1), INTENT(INOUT) :: a33
      INTEGER :: k
    DO  k = nzb+1, nzt+1
       a33(k) = r33(k) - a31(k)**2 - a32(k)**2
       IF ( a33(k) > 10E-6_wp )  THEN
          a33(k) =  SQRT( a33(k) )
       ELSE
          a33(k) = 10E-8_wp
       ENDIF
    ENDDO
   END SUBROUTINE rechnen
END PROGRAM stg_a33
"""


def palm_optionen() -> list[str] | None:
    """%compiler_options der palmrun-Konfiguration dieses Rechners (nur lesen), sonst None."""
    arbeit = Path(os.environ.get("KC_PALM_ARBEIT", "~/dev/_palm_runs")).expanduser()
    cfg = arbeit / f".palm.config.{laufzeit.PALM_KONFIG}"
    if not cfg.is_file():
        return None
    for zeile in cfg.read_text(errors="replace").splitlines():
        if zeile.split(None, 1)[:1] == ["%compiler_options"]:
            return shlex.split(zeile.split(None, 1)[1])
    return None


@unittest.skipUnless(shutil.which("gfortran") and palm_optionen(), "gfortran oder palmrun-Konfiguration fehlt")
class Gfortran(unittest.TestCase):
    def test_korrigierte_schleife_laeuft_mit_negativem_a33(self):
        neu, _ = pq.korrigieren(PROGRAMM, "stg_a33.f90")
        with tempfile.TemporaryDirectory() as t:
            quelle, programm = Path(t) / "stg_a33.f90", Path(t) / "stg_a33"
            quelle.write_text(neu)
            subprocess.run(["gfortran", *palm_optionen(), str(quelle), "-o", str(programm)], check=True,
                           capture_output=True, text=True, cwd=t)
            r = subprocess.run([str(programm)], capture_output=True, text=True, cwd=t, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            werte = {int(k): float(v) for k, v in (z.split() for z in r.stdout.splitlines())}
            for k in (5, 11):                                    # a33 = 1 - a31² - 0,25 < 0
                self.assertEqual(werte[k], 10E-8)
            self.assertAlmostEqual(werte[4], 0.5 ** 0.5, places=12)


if __name__ == "__main__":
    unittest.main()
