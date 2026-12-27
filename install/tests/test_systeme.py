"""Unterstützte Systeme (creu 26.12.2026): Anzeige aus /etc/os-release und gemeinsame Liste install/systeme.txt.

Künstliche os-release-Dateien für Debian 13, Ubuntu 24.04 und unbekannte Systeme; die Tabellen in README.md und
install/README.md folgen der Liste.

  .venv/bin/python -m unittest discover -s install/tests -p test_systeme.py
"""
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
LIB = REPO / "install" / "lib.sh"


def liste():
    return [z.split("|") for z in (REPO / "install" / "systeme.txt").read_text(encoding="utf-8").splitlines()
            if z.strip() and not z.startswith("#")]


class Systeme(unittest.TestCase):
    def anzeige(self, inhalt, skript=None, *args):
        with tempfile.TemporaryDirectory() as t:
            datei = Path(t) / "os-release"
            datei.write_text(inhalt, encoding="utf-8")
            env = {"PATH": "/usr/bin:/bin", "HOME": t, "KC_OS_RELEASE": str(datei)}
            if skript:
                r = subprocess.run(["bash", str(REPO / "install" / skript), *args], env=env, capture_output=True,
                                   text=True)
                return r.returncode, r.stderr
            r = subprocess.run(["bash", "-c", 'source "$1"; system_text', "_", str(LIB)], env=env,
                               capture_output=True, text=True)
            return r.returncode, r.stdout.strip()

    def test_debian_13(self):
        code, text = self.anzeige('PRETTY_NAME="Debian GNU/Linux 13 (trixie)"\nNAME="Debian GNU/Linux"\n'
                                  'VERSION_ID="13"\nVERSION_CODENAME=trixie\nID=debian\n')
        self.assertEqual(code, 0)
        self.assertEqual(text, "System: Debian 13 (GCC 14, Python 3.13), Stand: in Prüfung")

    def test_ubuntu_24_04(self):
        code, text = self.anzeige('PRETTY_NAME="Ubuntu 24.04.3 LTS"\nNAME="Ubuntu"\nVERSION_ID="24.04"\n'
                                  'ID=ubuntu\nID_LIKE=debian\n')
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith("System: Ubuntu 24.04 LTS (GCC 13, Python 3.12), Stand: "), text)

    def test_unbekannt_nur_hinweis(self):
        for inhalt, name in (('PRETTY_NAME="Fedora Linux 41"\nID=fedora\nVERSION_ID=41\n', "Fedora Linux 41"),
                             ('PRETTY_NAME="Ubuntu 26.04 LTS"\nID=ubuntu\nVERSION_ID="26.04"\n', "Ubuntu 26.04 LTS"),
                             ('ID=debian\nVERSION_ID="12"\n', "debian")):
            code, text = self.anzeige(inhalt)
            self.assertEqual(code, 0)
            self.assertTrue(text.startswith(f"Hinweis: {name} steht nicht in der Liste"), text)
            self.assertIn("Debian 13, Ubuntu 24.04 LTS", text)
        code, text = self.anzeige("")
        self.assertTrue(text.startswith("Hinweis: unbekanntes System"), text)

    def test_installieren_zeigt_und_sperrt_nicht(self):
        code, fehler = self.anzeige('PRETTY_NAME="Fedora Linux 41"\nID=fedora\nVERSION_ID=41\n',
                                    "installieren.sh", "--hilfe")
        self.assertEqual(code, 0)
        self.assertIn("Hinweis: Fedora Linux 41 steht nicht in der Liste", fehler)
        code, fehler = self.anzeige('ID=debian\nVERSION_ID="13"\n', "installieren.sh", "--hilfe")
        self.assertIn("System: Debian 13", fehler)

    def test_pruefen_ruft_die_anzeige(self):
        text = (REPO / "install" / "pruefen.sh").read_text(encoding="utf-8")
        self.assertIn('log "$(system_text)"', text)

    def test_tabellen_folgen_der_liste(self):
        for datei in ("README.md", "install/README.md"):
            text = (REPO / datei).read_text(encoding="utf-8")
            for _id, _ver, name, cc, py, stand, datum in liste():
                self.assertIn(f"| {name} | {cc} | {py} | {stand} | {datum} |", text, datei)
            if datei == "install/README.md":       # englischer Abschnitt mit derselben Tabelle
                englisch = text.split("### Supported systems (English)", 1)[1].split("\n## ", 1)[0]
                for _id, _ver, name, cc, py, stand, datum in liste():
                    self.assertIn(f"| {name} | {cc} | {py} | {stand} | {datum} |", englisch)
            self.assertNotIn("Linux-Empfehlung", text)
            self.assertNotIn("empfehlen wir", text)
        for _id, _ver, _name, _cc, _py, stand, datum in liste():
            self.assertIn(stand, ("geprüft", "in Prüfung"))
            self.assertTrue(datum == "–" if stand == "in Prüfung" else datum != "–")


if __name__ == "__main__":
    unittest.main()
