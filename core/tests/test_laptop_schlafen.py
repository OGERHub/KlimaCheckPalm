"""Aufruf und Sperren des Schlafskripts mit Ersatzbefehlen prüfen."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

SKRIPT = Path(__file__).resolve().parents[2] / "scripts/laptop_schlafen.sh"
BASH = shutil.which("bash")


@unittest.skipUnless(BASH and hasattr(os, "geteuid") and os.geteuid() != 0, "Normale Linux-Benutzersitzung für den Skripttest")
class LaptopSchlafenTest(unittest.TestCase):
    def aufruf(self, *argumente, sitzung="Remote=no\nActive=yes", rc=0, ssh="", login_rc=0):
        with tempfile.TemporaryDirectory() as tmp:
            ordner = Path(tmp)
            abfrage = ordner / "abfrage"
            aktion = ordner / "aktion"
            for name, inhalt in {
                "loginctl": 'printf "%s\\n" "$@" > "$ABFRAGE"\nprintf "%s\\n" "$SITZUNG"\nexit "$LOGIN_RC"\n',
                "systemctl": 'printf "%s\\n" "$@" > "$AKTION"\nexit "$RC"\n',
            }.items():
                pfad = ordner / name
                pfad.write_text(f"#!{BASH}\n{inhalt}", encoding="utf-8")
                pfad.chmod(0o700)
            ergebnis = subprocess.run([BASH, str(SKRIPT), *argumente], capture_output=True, text=True, timeout=5,
                                      env={"PATH": tmp, "ABFRAGE": str(abfrage), "AKTION": str(aktion),
                                           "SITZUNG": sitzung, "RC": str(rc), "LOGIN_RC": str(login_rc),
                                           "SSH_CONNECTION": ssh})
            return (ergebnis, abfrage.read_text().splitlines() if abfrage.exists() else [],
                    aktion.read_text().splitlines() if aktion.exists() else [])

    def test_aktive_lokale_sitzung_fordert_schlaf_an(self):
        ergebnis, abfrage, aktion = self.aufruf()
        self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)
        self.assertEqual(abfrage, ["show-session", "auto", "--property=Active", "--property=Remote"])
        self.assertEqual(aktion, ["--no-ask-password", "--check-inhibitors=yes", "suspend"])

    def test_fernsitzung_oder_unbekannte_sitzung_fordert_keinen_schlaf_an(self):
        for werte in ({"ssh": "Testverbindung"}, {"sitzung": "Remote=yes\nActive=yes"},
                      {"sitzung": "Remote=no\nActive=no"}, {"sitzung": "Active=yes"}, {"login_rc": 1}):
            with self.subTest(werte=werte):
                ergebnis, _, aktion = self.aufruf(**werte)
                self.assertEqual(ergebnis.returncode, 1)
                self.assertEqual(aktion, [])

    def test_ablehnung_von_systemd_bleibt_sichtbar(self):
        ergebnis, _, aktion = self.aufruf(rc=7)
        self.assertEqual(ergebnis.returncode, 7)
        self.assertEqual(aktion[-1], "suspend")

    def test_hilfe_und_falscher_aufruf_sind_lesend(self):
        for argument, code in (("--hilfe", 0), ("stop", 2)):
            with self.subTest(argument=argument):
                ergebnis, abfrage, aktion = self.aufruf(argument)
                self.assertEqual(ergebnis.returncode, code)
                self.assertEqual((abfrage, aktion), ([], []))
