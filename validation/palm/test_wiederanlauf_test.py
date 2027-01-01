"""Vorbereitung des echten Kurztests prüfen, ohne PALM oder Netzwerk zu starten."""
import json
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest import mock

from validation.palm import wiederanlauf_test as wt


class KurztestVorbereitung(unittest.TestCase):
    def wiederholungsbestand(self, r):
        from klimacheck_web import warteschlange as ws
        k = SimpleNamespace(jobs=r / "jobs", palm_arbeit=r / "palm", batches=r / "batches")
        j = k.jobs / wt.FALL
        for name in ("INPUT", "USER_CODE", "OUTPUT"):
            (j / name).mkdir(parents=True)
        (j / "INPUT" / f"{wt.FALL}_p3d").write_text("unveraenderte Eingaben")
        (j / "USER_CODE/modul.f90").write_text("unveraenderter Quellstand")
        (j / "OUTPUT/alter_versuch.nc").write_bytes(b"alter Teststand")
        (j / f"{wt.FALL}_fall.json").write_text(json.dumps({"modus": "les"}))
        ws.status_setzen(j, zustand="failed")
        original = r / "original"
        original.mkdir()
        (original / ".palm.iofiles").write_text('BINOUT* out:lnpe restart:pcr $base_data/$run_identifier/RESTART _d3d\n')
        k.palm_arbeit.mkdir()
        (k.palm_arbeit / ".palm.config.test").write_text(f"%restart_data_path {k.palm_arbeit / 'tmp'}\n")
        (r / "test.json").write_text(json.dumps({"fall": wt.FALL, "status": "fehlgeschlagen",
                                                "konfiguration": str(original / ".palm.config.test")}))
        return k, j

    def test_wiederholung_erhaelt_fehlerbelege_und_bestehende_uebersetzung(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            k, job = self.wiederholungsbestand(r)
            cache = k.palm_arbeit / "tmp/SOURCES_FOR_RUN_test/palm"
            cache.parent.mkdir(parents=True)
            cache.write_bytes(b"unveraenderte Uebersetzung")
            zeit = cache.stat().st_mtime_ns
            for n in (".erste_sicherung_angefordert", "sicherung_bereit", "weiter"):
                (r / n).touch()
            with redirect_stdout(io.StringIO()):
                wt._test_zuruecksetzen(r, k)
            info = json.loads((r / "test.json").read_text())
            alt = Path(info["vorheriger_versuch"]) / wt.FALL
            self.assertEqual((alt / "OUTPUT/alter_versuch.nc").read_bytes(), b"alter Teststand")
            self.assertEqual((job / "INPUT" / f"{wt.FALL}_p3d").read_text(), "unveraenderte Eingaben")
            self.assertEqual((job / "USER_CODE/modul.f90").read_text(), "unveraenderter Quellstand")
            self.assertFalse((job / "OUTPUT").exists())
            self.assertEqual(cache.read_bytes(), b"unveraenderte Uebersetzung")
            self.assertEqual(cache.stat().st_mtime_ns, zeit)
            self.assertIn(str(k.jobs), (k.palm_arbeit / ".palm.config.test").read_text())
            self.assertTrue((k.palm_arbeit / ".palm.iofiles").is_file())
            self.assertFalse((r / ".erste_sicherung_angefordert").exists())

    def test_wiederholung_ersetzt_keinen_lebenden_testjob(self):
        from klimacheck_core import ressourcen as rs
        from klimacheck_web import warteschlange as ws
        import os
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            k, job = self.wiederholungsbestand(r)
            ws.status_setzen(job, zustand="running", pid=os.getpid(), pid_start=rs.prozesskennung(os.getpid()))
            with self.assertRaisesRegex(RuntimeError, "lebt noch"):
                wt._test_zuruecksetzen(r, k)
            self.assertEqual((job / "OUTPUT/alter_versuch.nc").read_bytes(), b"alter Teststand")
            self.assertFalse((r / "fehlversuche").exists())

    def test_fertiger_anfangslauf_ohne_unterbrechung_wird_sofort_gemeldet(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            j = r / "job"
            j.mkdir()
            (j / "status.json").write_text(json.dumps({"zustand": "done"}))
            with self.assertRaisesRegex(RuntimeError, "bevor die Sicherungs-/Unterbrechungsphase"):
                wt._sicherung_bereit(r, j)

    def test_testfehler_steht_im_manifest_statt_nur_vorbereitet(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            (r / "test.json").write_text(json.dumps({"status": "nur vorbereitet"}))
            with mock.patch.object(sys, "argv", ["wiederanlauf_test.py"]), \
                 mock.patch.object(wt, "vorbereiten", return_value=r), \
                 mock.patch.object(wt, "pruefen", side_effect=RuntimeError("Anfangslauf ohne Unterbrechung")), \
                 redirect_stdout(io.StringIO()), mock.patch.object(sys, "stderr", io.StringIO()):
                self.assertEqual(wt.main(), 1)
            self.assertEqual(json.loads((r / "test.json").read_text())["status"], "fehlgeschlagen")

    def test_mpi_alternative_nur_nach_erfolgreicher_probenrueckgabe_auswaehlen(self):
        with tempfile.TemporaryDirectory() as t:
            antworten = [SimpleNamespace(returncode=0, stdout="", stderr=""),
                         SimpleNamespace(returncode=1, stdout="", stderr="MPI_ERR_WIN"),
                         SimpleNamespace(returncode=0, stdout="", stderr="")]
            with mock.patch.object(wt.shutil, "which", side_effect=lambda n: "/bin/" + n), \
                 mock.patch.object(wt.subprocess, "run", side_effect=antworten) as aufruf, \
                 redirect_stdout(io.StringIO()):
                original = {"HOME": t}
                env = wt._mpi_pruefen(Path(t), original)
            self.assertEqual(env["OMPI_MCA_osc"], "pt2pt")
            self.assertNotIn("OMPI_MCA_osc", original)
            self.assertNotIn("OMPI_MCA_osc", aufruf.call_args_list[1].kwargs["env"])
            self.assertEqual(aufruf.call_args_list[2].kwargs["env"]["OMPI_MCA_osc"], "pt2pt")
            daten = json.loads((Path(t) / "mpi_probe.json").read_text())
            self.assertEqual([d["rueckgabe"] for d in daten], [1, 0])

    def test_mpi_fehler_beider_varianten_wird_nicht_als_erfolg_gemeldet(self):
        with tempfile.TemporaryDirectory() as t:
            antworten = [SimpleNamespace(returncode=0, stdout="", stderr=""),
                         SimpleNamespace(returncode=1, stdout="", stderr="MPI_ERR_WIN"),
                         SimpleNamespace(returncode=1, stdout="", stderr="MPI_ERR_WIN")]
            with mock.patch.object(wt.shutil, "which", side_effect=lambda n: "/bin/" + n), \
                 mock.patch.object(wt.subprocess, "run", side_effect=antworten):
                with self.assertRaisesRegex(RuntimeError, "MPI-Fensterprobe fehlgeschlagen"):
                    wt._mpi_pruefen(Path(t), {"HOME": t})

    def test_isolierte_pfade_und_eine_minute_bis_zur_sicherung(self):
        with tempfile.TemporaryDirectory() as t:
            r = Path(t)
            source = r / "palmquelle/src"
            source.mkdir(parents=True)
            rrtmg = source.parent / "lib/rrtmg/src"
            rrtmg.mkdir(parents=True)
            (rrtmg / "Makefile").write_text("# Relative RRTMG-Abhängigkeit von palmbuild\n")
            (rrtmg / "modul.f90").write_text("! Bibliotheksquelle im Vorbereitungstest\n")
            vorlage = source.parent / "tests/cases/example_cbl/INPUT/example_cbl_p3d"
            vorlage.parent.mkdir(parents=True)
            original = "nx = 39,\nny = 39,\nnz = 40,\n" + "\n".join(
                f"{name} = 1800.0," for name in ("end_time", "dt_data_output", "dt_data_output_av", "dt_dopr",
                                                "averaging_interval", "averaging_interval_pr"))
            vorlage.write_text(original)
            arbeit = r / "betrieb"
            arbeit.mkdir()
            depot = arbeit / "MAKE_DEPOSITORY_test"
            depot.mkdir()
            (depot / "palm_current_version.tar").write_bytes(b"nur Testvorbereitung, kein PALM")
            from klimacheck_core import palm_quelltext
            for name in palm_quelltext.DATEIEN:
                (depot / name).write_text("kopierte Quelldatei fuer die Vorbereitungspruefung")
            config = f"%source_path {source}\n%base_directory {arbeit}\n%make_options -j 32\n"
            (arbeit / ".palm.config.test").write_text(config)
            io = 'BINOUT* out:lnpe restart:pcr $base_data/$run_identifier/RESTART _d3d\n'
            (arbeit / ".palm.iofiles").write_text(io)
            palmrun = r / "palmrun"
            palmrun.write_text("nicht ausgefuehrt")
            ziel = wt.vorbereiten(arbeit, "test", palmrun, 8011)
            self.addCleanup(shutil.rmtree, ziel)
            self.assertEqual(ziel.parent, Path("/tmp"))
            t = (ziel / "jobs" / wt.FALL / "INPUT" / f"{wt.FALL}_p3d").read_text()
            for zeile in ("nx = 39,", "ny = 39,", "nz = 40,", "end_time = 120.0,", "dt_data_output_av = 60.0,"):
                self.assertIn(zeile, t)
            neu = (ziel / "palm/.palm.config.test").read_text()
            self.assertNotIn(f"%base_directory {arbeit}", neu)
            self.assertIn(f"%source_path    {ziel / 'palm/quellen'}", neu)
            self.assertIn(f"%restart_data_path    {ziel / 'jobs'}", neu)
            self.assertEqual((ziel / "palm/.palm.iofiles").read_text(), io)
            for name in ("Makefile", "modul.f90"):
                self.assertEqual((ziel / "palm/lib/rrtmg/src" / name).read_bytes(), (rrtmg / name).read_bytes())
            self.assertIn("%make_options    -j 1", neu)
            hook = next(s[3:] for s in neu.splitlines() if s.startswith("IC:if test ! -f"))
            lauf = ziel / "ic_probe"
            lauf.mkdir()
            subprocess.run(["bash", "-eu", "-c", hook], cwd=lauf, check=True)
            self.assertTrue((lauf / "DO_STOP_NOW").is_file())
            (lauf / "DO_STOP_NOW").unlink()
            subprocess.run(["bash", "-eu", "-c", hook], cwd=lauf, check=True)
            self.assertFalse((lauf / "DO_STOP_NOW").exists())
            self.assertEqual(vorlage.read_text(), original)
            self.assertEqual((arbeit / ".palm.config.test").read_text(), config)
            env = (ziel / "umgebung.sh").read_text()
            self.assertIn("KC_PORT=8011", env)
            self.assertIn("KC_ABARBEITER=1", env)
            self.assertIn("-X 1 -v -z -V", env)
            self.assertNotIn(str(arbeit), env)
            self.assertEqual(json.loads((ziel / "test.json").read_text())["status"], "nur vorbereitet")
            compile((ziel / "bin/palmrun").read_text(), "palmrun-Teststeuerung", "exec")


if __name__ == "__main__":
    unittest.main()
