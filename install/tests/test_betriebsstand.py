"""Startsperre des Betriebs: Dienst und Watchdog starten nur bei sauberem git-Stand (nur künstliche Repositorys)."""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SKRIPT = REPO / "scripts/betriebsstand_pruefen.py"


def modul(name, pfad):
    spec = importlib.util.spec_from_file_location(name, pfad)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@unittest.skipUnless(shutil.which("git"), "git fehlt")
class Betriebsstand(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name) / "betrieb"
        self.repo.mkdir()
        umgebung = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env = umgebung | {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "LC_ALL": "C"}
        self.git("init", "-q", "-b", "main")
        (self.repo / "server.py").write_text("print('betrieb')\n")
        (self.repo / ".gitignore").write_text("__pycache__/\n")
        self.git("add", "server.py", ".gitignore")
        self.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid", "commit", "-q", "-m", "Stand")

    def git(self, *a):
        subprocess.run(["git", "-C", str(self.repo), *a], check=True, env=self.env, capture_output=True)

    def pruefen(self, repo=None):
        r = subprocess.run([sys.executable, "-B", str(SKRIPT), str(repo or self.repo)], capture_output=True, text=True,
                           env=self.env, timeout=60)
        return r.returncode, r.stdout + r.stderr

    def test_sauber_nennt_zweig_und_commit(self):
        kurz = subprocess.run(["git", "-C", str(self.repo), "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, env=self.env).stdout.strip()
        code, aus = self.pruefen()
        self.assertEqual(code, 0, aus)
        self.assertIn("main", aus)
        self.assertIn(kurz, aus)

    def test_ungetrackte_und_ignorierte_dateien_sperren_nicht(self):
        (self.repo / "klimacheck_audit.txt").write_text("Notiz\n")
        (self.repo / "__pycache__").mkdir()
        (self.repo / "__pycache__/server.cpython-312.pyc").write_bytes(b"\0")
        self.assertEqual(self.pruefen()[0], 0)

    def test_veraenderter_stand_sperrt_mit_dateinamen(self):
        for name, aendern in (
            ("geändert", lambda: (self.repo / "server.py").write_text("print('fremd')\n")),
            ("gelöscht", lambda: (self.repo / "server.py").unlink()),
            ("vorgemerkt", lambda: ((self.repo / "neu.py").write_text("x = 1\n"), self.git("add", "neu.py"))),
        ):
            with self.subTest(name):
                self.git("reset", "-q", "--hard")
                self.git("clean", "-qfd")
                aendern()
                code, aus = self.pruefen()
                self.assertEqual(code, 1, aus)
                self.assertIn("Start gesperrt", aus)
                self.assertIn("neu.py" if name == "vorgemerkt" else "server.py", aus)
                self.assertIn(str(self.repo), aus)

    def test_ohne_repository_gesperrt(self):
        leer = Path(self.tmp.name) / "kein_repo"
        leer.mkdir()
        code, aus = self.pruefen(leer)
        self.assertEqual(code, 1, aus)
        self.assertIn("nicht prüfbar", aus)

    def test_ohne_git_gesperrt(self):
        m = modul("betriebsstand_pruefen", SKRIPT)
        code, meldung = m.pruefen(self.repo, git="/nicht/vorhanden/git")
        self.assertEqual(code, 1)
        self.assertIn("nicht prüfbar", meldung)

    def test_pruefung_schreibt_nicht_in_git(self):
        (self.repo / "server.py").write_text("print('fremd')\n")
        vorher = {p: p.stat().st_mtime_ns for p in (self.repo / ".git").rglob("*") if p.is_file()}
        self.pruefen()
        nachher = {p: p.stat().st_mtime_ns for p in (self.repo / ".git").rglob("*") if p.is_file()}
        self.assertEqual(nachher, vorher)


class Dienstvorlage(unittest.TestCase):
    """Die Sperre steht vor jedem Start des Webdienstes; der Watchdog startet über denselben Dienst neu."""

    def test_installer_rolle_gesamt_setzt_startsperre(self):
        sys.path.insert(0, str(REPO / "install"))
        self.addCleanup(sys.path.remove, str(REPO / "install"))
        import konfiguration
        with unittest.mock.patch.dict(os.environ, {"KC_ROLLE": "gesamt", "KC_UMGEBUNG": "/tmp/umgebung.sh"}):
            unit = konfiguration.dienst_inhalt()
        self.assertIn(f'ExecStartPre=/usr/bin/python3 -B "{REPO}/scripts/betriebsstand_pruefen.py" "{REPO}"\n', unit)
        self.assertNotIn("@", unit)
        with unittest.mock.patch.dict(os.environ, {"KC_ROLLE": "web", "KC_UMGEBUNG": "/tmp/umgebung.sh"}):
            self.assertNotIn("ExecStartPre", konfiguration.dienst_inhalt())   # Webknoten: eigene Vorlage, ohne Sperre

    def test_watchdogpaket_setzt_startsperre(self):
        m = modul("watchdog_einrichten", REPO / "install/watchdog_einrichten.py")
        with tempfile.TemporaryDirectory() as heim:
            paket = m.paket(Path("/srv/kc 100%/betrieb"), Path(heim))
            unit = paket[str(Path(heim) / ".config/systemd/user/klimacheck-web.service")].decode()
        zeilen = [z for z in unit.splitlines() if z.startswith("ExecStart")]
        self.assertEqual(zeilen[0], 'ExecStartPre=/usr/bin/python3 -B "/srv/kc 100%%/betrieb/scripts/betriebsstand_pruefen.py" '
                                    '"/srv/kc 100%%/betrieb"')
        self.assertTrue(zeilen[1].startswith("ExecStart=/usr/bin/bash "))
        self.assertNotIn("@", unit)
        watchdog = paket[str(Path(heim) / ".config/systemd/user/klimacheck-web-watchdog.service")].decode()
        self.assertIn("--rolle web", watchdog)
        self.assertIn("restart', 'klimacheck-web.service'", (REPO / "scripts/netz_watchdog.py").read_text())


if __name__ == "__main__":
    unittest.main()
