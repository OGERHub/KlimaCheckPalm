"""install/umgebung_ableiten.sh: zweite Instanz (J1) mit eigenen Jobs, Warteschlange, Repo und PALM-Konfiguration.

  .venv/bin/python -m unittest install.tests.test_umgebung_ableiten
"""
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKRIPT = REPO / "install" / "umgebung_ableiten.sh"


class UmgebungAbleiten(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ort = Path(self.tmp.name)
        self.quelle = self.ort / "umgebung.sh"
        self.ziel = self.ort / "umgebung-0.2.sh"
        self.daten = self.ort / "daten"
        self.arbeit = self.ort / "palm_arbeit"
        self.arbeit.mkdir()
        (self.arbeit / ".palm.config.gfortran_parallel").write_text(
            f"%base_directory      {self.arbeit}\n"
            f"%base_data           {self.arbeit}/JOBS\n"
            f"%output_data_path    {self.arbeit}/JOBS\n",
            encoding="utf-8",
        )
        (self.arbeit / "MAKE_DEPOSITORY_gfortran_parallel").mkdir()
        (self.arbeit / "MAKE_DEPOSITORY_gfortran_parallel" / "palm").write_text("#!/bin/sh\n", encoding="utf-8")
        self.quelle.write_text(
            "export KC_REPO=/veraltet/klimacheck-alt\n"
            f"export KC_DATEN={self.daten}\n"
            f"export KC_JOBS={self.arbeit}/JOBS\n"
            f"export KC_BATCHES={self.daten}/batches\n"
            f"export KC_PALM_ARBEIT={self.arbeit}\n"
            "export KC_PALMRUN_OPTIONEN='-c gfortran_default -a \"d3#\" -X 8 -v -z'\n"
            "export KC_ADMIN_PASSWORT_HASH=geheimwert\n", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def aufruf(self, **env):
        return subprocess.run(["bash", str(SKRIPT)], capture_output=True, text=True,
                              env={k: v for k, v in os.environ.items() if not k.startswith("KC_")}
                              | {"QUELLE": str(self.quelle), "ZIEL": str(self.ziel)} | env)

    def wert(self, name):
        r = subprocess.run(["bash", "-c", f'. "$1"; printf %s "${name}"', "_", str(self.ziel)],
                           capture_output=True, text=True, check=True)
        return r.stdout

    def test_j1_eigene_jobs_warteschlange_repo_und_palm_konfig(self):
        vorlage_vorher = (self.arbeit / ".palm.config.gfortran_parallel").read_text(encoding="utf-8")
        r = self.aufruf()
        self.assertEqual(r.returncode, 0, r.stderr)
        erw_jobs = self.daten / "0.2" / "jobs"
        self.assertEqual(self.wert("KC_REPO"), str(REPO.resolve()))
        self.assertEqual(self.wert("KC_JOBS"), str(erw_jobs))
        self.assertEqual(self.wert("KC_BATCHES"), str(self.daten / "0.2" / "batches"))
        self.assertEqual(self.wert("KC_ABARBEITER"), "0")
        self.assertIn("-c gfortran_parallel_0_2", self.wert("KC_PALMRUN_OPTIONEN"))
        self.assertIn("-X 8", self.wert("KC_PALMRUN_OPTIONEN"))
        self.assertEqual(self.wert("KC_ADMIN_PASSWORT_HASH"), "geheimwert")  # alles andere bleibt
        self.assertEqual(self.ziel.stat().st_mode & 0o777, 0o600)
        self.assertNotIn("geheimwert", r.stdout + r.stderr)                # keine Werte ausgeben
        self.assertTrue(erw_jobs.is_dir())
        self.assertTrue((self.daten / "0.2" / "batches").is_dir())
        erw_tmp = self.daten / "0.2" / "palm_tmp"
        self.assertTrue(erw_tmp.is_dir())
        # Abgeleitete PALM-Konfiguration zeigt auf KC_JOBS und palm_tmp (gleiches Dateisystem für Hardlinks BININ/SVFIN),
        # Vorlage bleibt unverändert:
        cfg_neu = (self.arbeit / ".palm.config.gfortran_parallel_0_2").read_text(encoding="utf-8")
        self.assertIn(f"%base_data            {erw_jobs}", cfg_neu)
        self.assertIn(f"%output_data_path     {erw_jobs}", cfg_neu)
        self.assertIn(f"%fast_io_catalog      {erw_tmp}", cfg_neu)
        self.assertIn(f"%restart_data_path    {erw_jobs}", cfg_neu)   # Sicherungen im Fallordner (28.12.2026)
        self.assertEqual((self.arbeit / ".palm.config.gfortran_parallel").read_text(encoding="utf-8"), vorlage_vorher)
        link = self.arbeit / "MAKE_DEPOSITORY_gfortran_parallel_0_2"
        self.assertTrue(link.is_symlink())
        self.assertTrue((link / "palm").is_file())
        self.assertIn("gfortran_default", self.quelle.read_text())         # Quelle unverändert

    def test_getrennte_dateisysteme_legen_fast_io_neben_jobs(self):
        import sys
        from unittest.mock import patch
        sys.path.insert(0, str(REPO / "install"))
        import konfiguration as install_konfig
        ziel_cfg = self.arbeit / ".palm.config.gesamt_split"
        vorlage = self.arbeit / ".palm.config.gfortran_parallel"
        jobs = self.daten / "jobs"
        with patch.dict(os.environ, {"KC_ROLLE": "gesamt", "KC_JOBS": str(jobs), "KC_PALM_ARBEIT": str(self.arbeit)}), \
             patch.object(install_konfig, "_geraet", side_effect=lambda p: 1 if Path(p).is_relative_to(self.daten) else 2):
            install_konfig.palm_konfiguration("palm-schreiben", ziel_cfg, vorlage=vorlage)
        inhalt = ziel_cfg.read_text(encoding="utf-8")
        self.assertIn(f"%fast_io_catalog      {self.daten / 'palm_tmp'}", inhalt)
        self.assertIn(f"%restart_data_path    {jobs}", inhalt)
        self.assertTrue((self.daten / "palm_tmp").is_dir())

    def test_restart_data_path_ist_der_ordner_von_palmteile_sicherungen(self):
        """BINOUT liegt unter $restart_data_path/<fall>/RESTART; palmteile.sicherungen muss genau dort suchen."""
        import re
        import sys
        from unittest.mock import patch
        sys.path.insert(0, str(REPO / "install"))
        sys.path.insert(0, str(REPO / "web"))
        sys.path.insert(0, str(REPO / "core"))
        import konfiguration as install_konfig
        from klimacheck_web import palmteile
        ziel_cfg = self.arbeit / ".palm.config.sicherung"
        jobs = self.daten / "jobs"
        with patch.dict(os.environ, {"KC_ROLLE": "gesamt", "KC_JOBS": str(jobs), "KC_PALM_ARBEIT": str(self.arbeit)}):
            install_konfig.palm_konfiguration("palm-schreiben", ziel_cfg, vorlage=self.arbeit / ".palm.config.gfortran_parallel")
        pfad = re.search(r"^%restart_data_path\s+(\S+)", ziel_cfg.read_text(encoding="utf-8"), re.M)[1]
        fall = "kc_test_sicherung"
        datei = Path(pfad) / fall / "RESTART" / f"{fall}_d3d.000"
        datei.parent.mkdir(parents=True)
        datei.write_bytes(b"x")
        self.assertEqual(palmteile.sicherungen(jobs / fall, fall), [datei])

    def test_ohne_palm_arbeitsordner_fallback_auf_standardkonfig(self):
        self.quelle.write_text(
            f"export KC_DATEN={self.daten}\n"
            f"export KC_BATCHES={self.daten}/batches\n"
            "export KC_ADMIN_PASSWORT_HASH=geheimwert\n", encoding="utf-8")
        r = self.aufruf()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("-c gfortran_parallel", self.wert("KC_PALMRUN_OPTIONEN"))
        self.assertEqual(self.wert("KC_REPO"), str(REPO.resolve()))
        self.assertEqual(self.wert("KC_ABARBEITER"), "0")

    def test_kc_der_shell_wird_nicht_geerbt(self):
        # Quelle ohne KC_PALM_ARBEIT; die aufrufende Shell nennt einen fremden PALM-Ordner (wie im Betrieb):
        # dort darf nichts entstehen (Befund 15.12.2026: echte .palm.config.gfortran_parallel_0_2 überschrieben)
        fremd = self.ort / "fremd_palm"
        fremd.mkdir()
        (fremd / ".palm.config.gfortran_parallel").write_text("%base_data /fremd\n", encoding="utf-8")
        self.quelle.write_text(f"export KC_DATEN={self.daten}\n", encoding="utf-8")
        r = self.aufruf(KC_PALM_ARBEIT=str(fremd), KC_DATEN="/fremd")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(sorted(p.name for p in fremd.iterdir()), [".palm.config.gfortran_parallel"])
        self.assertIn("-c gfortran_parallel ", self.wert("KC_PALMRUN_OPTIONEN") + " ")

    def test_ziel_nur_mit_ersetzen(self):
        self.assertEqual(self.aufruf().returncode, 0)
        self.assertEqual(self.aufruf().returncode, 2)
        self.assertEqual(self.aufruf(ERSETZEN="1").returncode, 0)


if __name__ == "__main__":
    unittest.main()
