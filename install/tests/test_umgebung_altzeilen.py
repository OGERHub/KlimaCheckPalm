"""Schritt A: Altzeilen KC_PUBLIC_MODE und KC_ZUGANG werden nirgends mehr erzeugt, übernommen oder geduldet.

scripts/umgebung_bereinigen.py entfernt sie aus einer Umgebungsdatei (Trockenlauf, Sicherung, Prüfsumme);
install/umgebung_ableiten.sh übernimmt sie nicht; der Installer bricht mit Datei und Zeile ab.
"""
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "install")]
import konfiguration  # noqa: E402

SKRIPT = REPO / "scripts/umgebung_bereinigen.py"
GEHEIM = "lan_schluessel_nicht_ausgeben"
INHALT = ("# KlimaCheck-Umgebung\n"
          "export KC_DATEN=/srv/daten\n"
          "export KC_PUBLIC_MODE=1\n"
          f"  KC_ZUGANG='{GEHEIM}'\n"
          "export KC_SITZUNG_SCHLUESSEL=sitzung_bleibt\n"
          "# export KC_ZUGANG=kommentar_bleibt\n"
          "export KC_ZUGANG_ANDERS=bleibt\n")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


class Liste(unittest.TestCase):
    def test_altvariablen_und_fundstellen(self):
        self.assertEqual(konfiguration.ENTFALLEN, ("KC_PUBLIC_MODE", "KC_ZUGANG"))
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "u.sh"
            d.write_text(INHALT)
            self.assertEqual(konfiguration.altzeilen(d), [(3, "KC_PUBLIC_MODE"), (4, "KC_ZUGANG")])


class Bereinigen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.datei = Path(self.tmp.name) / "umgebung-0.2.sh"
        self.datei.write_text(INHALT)
        self.datei.chmod(0o600)

    def aufruf(self, *args):
        env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
        r = subprocess.run([sys.executable, "-B", str(SKRIPT), str(self.datei), *args], capture_output=True,
                           text=True, env=env, timeout=30)
        self.assertNotIn(GEHEIM, r.stdout + r.stderr)
        return r

    def sicherungen(self):
        # Sicherungsort mit 30-Tage-Frist (klimacheck_web/sicherungen.py), nicht mehr .vor-bereinigung-* daneben
        self.assertEqual([p for p in self.datei.parent.iterdir() if p.name.startswith(self.datei.name + ".")], [])
        return sorted((self.datei.parent / "sicherungen").glob("*-bereinigung/" + self.datei.name))

    def test_trockenlauf_aendert_nichts(self):
        vorher = sha(self.datei)
        r = self.aufruf()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("Zeile 3: KC_PUBLIC_MODE", r.stdout)
        self.assertIn("Zeile 4: KC_ZUGANG", r.stdout)
        self.assertIn("--anwenden", r.stdout)
        self.assertEqual(sha(self.datei), vorher)
        self.assertEqual(self.sicherungen(), [])

    def test_anwenden_mit_sicherung_und_pruefsumme(self):
        vorher = sha(self.datei)
        r = self.aufruf("--anwenden")
        self.assertEqual(r.returncode, 0, r.stderr)
        [sicherung] = self.sicherungen()
        self.assertEqual(sha(sicherung), vorher)
        self.assertEqual(sicherung.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.datei.stat().st_mode & 0o777, 0o600)
        self.assertIn(vorher, r.stdout)
        self.assertIn(sha(self.datei), r.stdout)
        erwartet = [z for i, z in enumerate(INHALT.splitlines(keepends=True), 1) if i not in (3, 4)]
        self.assertEqual(self.datei.read_text(), "".join(erwartet))
        self.assertEqual(konfiguration.altzeilen(self.datei), [])
        r = self.aufruf("--anwenden")                                    # zweiter Lauf: nichts zu tun
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("keine", r.stdout)
        self.assertEqual(len(self.sicherungen()), 1)

    def test_symlink_und_fehlende_datei_abgewiesen(self):
        link = Path(self.tmp.name) / "link.sh"
        link.symlink_to(self.datei)
        for ziel in (link, Path(self.tmp.name) / "fehlt.sh"):
            with self.subTest(ziel.name):
                env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
                r = subprocess.run([sys.executable, "-B", str(SKRIPT), str(ziel), "--anwenden"], capture_output=True,
                                   text=True, env=env, timeout=30)
                self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(self.datei.read_text(), INHALT)


GEHEIMZEILEN = ("export KC_ADMIN_PASSWORT_HASH='scrypt$16384$8$1$c2FsenNhbHpzYWx6c2Fseg==$"
                "aGFzaGhhc2hoYXNoaGFzaGhhc2hoYXNoaGFzaGhhc2g='\nexport KC_SITZUNG_SCHLUESSEL='" + "k" * 40 + "'\n")


class Bereitschaft(unittest.TestCase):
    """scripts/umgebung_bereitschaft.py: nur lesend, je Punkt „ok“/„nicht ok“, nie Werte (Betriebsumstellung)."""
    SKRIPT = REPO / "scripts/umgebung_bereitschaft.py"

    JOURNALD_MIT_FRIST = "# /etc/systemd/journald.conf\n[Journal]\n#MaxRetentionSec=\n" \
                         "# /etc/systemd/journald.conf.d/klimacheck-frist.conf\n[Journal]\nMaxRetentionSec=14day\n"

    def pruefen(self, inhalt, *, datei=None, journald=JOURNALD_MIT_FRIST):
        with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory() as werkzeuge:
            # Unabhängig vom Prüfrechner: ein künstliches systemd-analyze liefert die journald-Konfiguration
            # (None: Befehl schlägt fehl).
            attrappe = Path(werkzeuge) / "systemd-analyze"
            attrappe.write_text("#!/bin/sh\n" + ("exit 1\n" if journald is None else
                                "[ \"$1 $2\" = 'cat-config systemd/journald.conf' ] || exit 2\ncat <<'ENDE'\n"
                                + journald + "ENDE\n"))
            attrappe.chmod(0o755)
            ziel = datei or Path(tmp) / "umgebung.sh"
            if inhalt is not None:
                ziel.write_text(inhalt, encoding="utf-8")
                ziel.chmod(0o600)
                vorher = (hashlib.sha256(ziel.read_bytes()).hexdigest(), ziel.stat().st_mtime_ns, ziel.stat().st_mode)
            env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
            env["PATH"] = werkzeuge + os.pathsep + env.get("PATH", "")
            r = subprocess.run([sys.executable, "-B", str(self.SKRIPT), str(ziel)], capture_output=True, text=True,
                               env=env | {"KC_SPRACHE": "de"})
            if inhalt is not None:
                self.assertEqual((hashlib.sha256(ziel.read_bytes()).hexdigest(), ziel.stat().st_mtime_ns,
                                  ziel.stat().st_mode), vorher)                     # nur lesend
                self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["umgebung.sh"])
            return r

    def test_journald_frist_nur_als_hinweis(self):
        """Nacharbeit 13.12.2026: fehlt MaxRetentionSec, nur ein Hinweis auf stderr; die Rückgabe bleibt."""
        r = self.pruefen("export KC_DATEN=/d\n" + GEHEIMZEILEN)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertNotIn("journald", r.stdout + r.stderr)
        for journald in ("# /etc/systemd/journald.conf\n[Journal]\n#MaxRetentionSec=\nSystemMaxUse=25M\n",
                         "[Journal]\nMaxRetentionSec=0\n", None):
            with self.subTest(journald=journald):
                r = self.pruefen("export KC_DATEN=/d\n" + GEHEIMZEILEN, journald=journald)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)          # kein Abbruch
                self.assertNotIn("journald", r.stdout)                          # Befund bleibt unverändert
                self.assertIn("Hinweis", r.stderr)
                self.assertIn("MaxRetentionSec", r.stderr)
                if journald is None:
                    self.assertIn("nicht prüfbar", r.stderr)
                else:
                    self.assertIn("ohne Zeitgrenze", r.stderr)
        r = self.pruefen("export KC_PUBLIC_MODE=1\n" + GEHEIMZEILEN, journald=None)
        self.assertEqual(r.returncode, 1)                                       # Befund entscheidet weiter allein

    def zeilen(self, r):
        return dict(z.split(": ", 1) for z in r.stdout.splitlines() if ": " in z)

    def test_saubere_datei_ok(self):
        for inhalt in ("export KC_DATEN=/d\nexport KC_HOST=127.0.0.1\n", "export KC_DATEN=/d\n",
                       "KC_HOST='127.0.0.1'   # nur dieser Rechner\n# export KC_HOST=0.0.0.0\n",
                       "export KC_HOST=0.0.0.0\nexport KC_HOST=\"127.0.0.1\"\n",
                       "export KC_HOST=\n"):                                  # leer: starten.sh nimmt 127.0.0.1
            with self.subTest(inhalt=inhalt):
                r = self.pruefen(inhalt + GEHEIMZEILEN)
                self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
                self.assertEqual(self.zeilen(r), {"KC_PUBLIC_MODE": "ok", "KC_ZUGANG": "ok", "KC_HOST": "ok",
                                                  "KC_ADMIN_PASSWORT_HASH": "ok", "KC_SITZUNG_SCHLUESSEL": "ok",
                                                  "KC_PALMRUN_OPTIONEN": "ok"})

    def test_hash_und_sitzungsschluessel_ohne_werte(self):
        """Härtung 13.12.2026: ohne beide startet der Dienst nicht; nur „ok“/„nicht ok“, nie Werte."""
        h = "scrypt$16384$8$1$c2FsenNhbHpzYWx6c2Fseg==$aGFzaGhhc2hoYXNoaGFzaGhhc2hoYXNoaGFzaGhhc2g="
        k = "geheim" + "k" * 40
        faelle = (
            ("", "nicht ok", "nicht ok"),
            (f"export KC_ADMIN_PASSWORT_HASH='{h}'\nexport KC_SITZUNG_SCHLUESSEL='{k}'\n", "ok", "ok"),
            (f"KC_ADMIN_PASSWORT_HASH='{h}'   # Kommentar\nKC_SITZUNG_SCHLUESSEL={k}\n", "ok", "ok"),
            (f"export KC_ADMIN_PASSWORT_HASH={h}\nexport KC_SITZUNG_SCHLUESSEL='geheimkurz'\n", "nicht ok", "nicht ok"),
            (f"export KC_ADMIN_PASSWORT_HASH=\"{h}\"\nexport KC_SITZUNG_SCHLUESSEL=\"$GEHEIM\"\n", "nicht ok", "nicht ok"),
            ("export KC_ADMIN_PASSWORT='geheim_klartext'\nexport KC_ADMIN_PASSWORT_HASH='geheimkeinhash'\n"
             f"export KC_SITZUNG_SCHLUESSEL='{k}'\nexport KC_SITZUNG_SCHLUESSEL=\n", "nicht ok", "nicht ok"),
        )
        for inhalt, hash_ok, schluessel_ok in faelle:
            with self.subTest(inhalt=inhalt[:40]):
                r = self.pruefen("export KC_HOST=127.0.0.1\n" + inhalt)
                z = self.zeilen(r)
                self.assertEqual((z["KC_ADMIN_PASSWORT_HASH"], z["KC_SITZUNG_SCHLUESSEL"]), (hash_ok, schluessel_ok))
                self.assertEqual(r.returncode, 0 if hash_ok == schluessel_ok == "ok" else 1)
                self.assertNotIn("geheim", r.stdout + r.stderr)
                self.assertNotIn("scrypt", r.stdout + r.stderr)

    def test_palmrun_optionen_gegen_laufzeit_palm_konfig(self):
        """Wartungsfenster 2: der Betrieb stand auf -c gfortran_default; Sollwert ist laufzeit.PALM_KONFIG."""
        sys.path.insert(0, str(REPO / "core"))
        from klimacheck_core import laufzeit
        soll = laufzeit.PALM_KONFIG
        with tempfile.TemporaryDirectory() as arbeit:
            (Path(arbeit) / f".palm.config.{soll}_0_2").write_text("%base_data /x\n")
            faelle = (
                ("", "ok"),                                                              # Server nimmt die Vorgabe
                (f"export KC_PALMRUN_OPTIONEN='-c {soll} -a \"d3#\" -X 8 -v -z'\n", "ok"),
                (f"export KC_PALMRUN_OPTIONEN='-c gfortran_default -a \"d3#\" -X 8 -v -z'\n", "nicht ok"),
                (f"export KC_PALMRUN_OPTIONEN='-c {soll}x -X 8'\n", "nicht ok"),
                ("export KC_PALMRUN_OPTIONEN='-X 8 -v'\n", "nicht ok"),                   # ohne -c
                ("export KC_PALMRUN_OPTIONEN=\"-c $KONF\"\n", "nicht ok"),               # Shell ersetzt erst
                (f"export KC_PALM_ARBEIT={arbeit}\nexport KC_PALMRUN_OPTIONEN='-c {soll}_0_2 -X 8'\n", "ok"),
                (f"export KC_PALM_ARBEIT={arbeit}\nexport KC_PALMRUN_OPTIONEN='-c {soll}_0_3 -X 8'\n", "nicht ok"),
            )
            for inhalt, erwartet in faelle:
                with self.subTest(inhalt=inhalt):
                    r = self.pruefen(inhalt + GEHEIMZEILEN)
                    self.assertEqual(self.zeilen(r)["KC_PALMRUN_OPTIONEN"], erwartet)
                    self.assertEqual(r.returncode, 0 if erwartet == "ok" else 1)
                    self.assertNotIn("gfortran", r.stdout + r.stderr)                     # nie Werte

    def test_befunde_ohne_werte(self):
        r = self.pruefen("export KC_PUBLIC_MODE=geheim_eins\n  KC_ZUGANG=geheim_zwei\nexport KC_HOST=geheim_drei\n")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.zeilen(r), {"KC_PUBLIC_MODE": "nicht ok", "KC_ZUGANG": "nicht ok", "KC_HOST": "nicht ok",
                                          "KC_ADMIN_PASSWORT_HASH": "nicht ok", "KC_SITZUNG_SCHLUESSEL": "nicht ok",
                                          "KC_PALMRUN_OPTIONEN": "ok"})
        self.assertNotIn("geheim", r.stdout + r.stderr)
        self.assertNotRegex(r.stdout, r"\d+:|Zeile")                              # auch keine Zeilennummern

    def test_kc_host_nicht_pruefbar_oder_anders(self):
        for wert in ("0.0.0.0", "localhost", "::1", "$ADRESSE", "\"$(hostname -I)\"", "`hostname`", "127.0.0.1 x", "127.0.0.1; x=1"):
            with self.subTest(wert=wert):
                r = self.pruefen(f"export KC_HOST={wert}\n")
                self.assertEqual(r.returncode, 1)
                self.assertEqual(self.zeilen(r)["KC_HOST"], "nicht ok")
                self.assertEqual(self.zeilen(r)["KC_ZUGANG"], "ok")

    def test_fehlende_datei_symlink_und_englisch(self):
        with tempfile.TemporaryDirectory() as tmp:
            r = self.pruefen(None, datei=Path(tmp) / "fehlt.sh")
            self.assertEqual(r.returncode, 2)
            echt = Path(tmp) / "echt.sh"
            echt.write_text("export KC_HOST=127.0.0.1\n" + GEHEIMZEILEN)
            link = Path(tmp) / "link.sh"
            link.symlink_to(echt)
            self.assertEqual(self.pruefen(None, datei=link).returncode, 2)
            env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
            r = subprocess.run([sys.executable, "-B", str(self.SKRIPT), str(echt)], capture_output=True, text=True,
                               env=env | {"KC_SPRACHE": "en"})
            self.assertEqual(r.returncode, 0)
            self.assertIn("KC_HOST: ok", r.stdout)
            r = subprocess.run([sys.executable, "-B", str(self.SKRIPT), str(Path(tmp) / "fehlt.sh")], capture_output=True,
                               text=True, env=env | {"KC_SPRACHE": "en"})
            self.assertIn("not checked", r.stdout + r.stderr)


class Ableiten(unittest.TestCase):
    def test_umgebung_ableiten_uebernimmt_keine_altzeilen(self):
        with tempfile.TemporaryDirectory() as tmp:
            ort = Path(tmp)
            quelle, ziel = ort / "umgebung.sh", ort / "umgebung-0.2.sh"
            quelle.write_text(f"export KC_DATEN={ort}/daten\nexport KC_PUBLIC_MODE=1\nexport KC_ZUGANG={GEHEIM}\n"
                              "export KC_SITZUNG_SCHLUESSEL=sitzung_bleibt\n")
            r = subprocess.run(["bash", str(REPO / "install/umgebung_ableiten.sh")], capture_output=True, text=True,
                               env={k: v for k, v in os.environ.items() if not k.startswith("KC_")}
                               | {"QUELLE": str(quelle), "ZIEL": str(ziel)}, timeout=60)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual(konfiguration.altzeilen(ziel), [])
            self.assertIn("KC_SITZUNG_SCHLUESSEL=sitzung_bleibt", ziel.read_text())
            self.assertIn("KC_PUBLIC_MODE", r.stdout + r.stderr)        # nennt, was ausgelassen wurde
            self.assertNotIn(GEHEIM, r.stdout + r.stderr + ziel.read_text())


class Installer(unittest.TestCase):
    def test_altzeile_in_umgebungsdatei_bricht_ab(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "umgebung.sh"
            d.write_text("export KC_DATEN=/srv\nexport KC_ZUGANG=x\n")
            with patch.dict(os.environ, {"KC_UMGEBUNG": str(d)}, clear=False):
                os.environ.pop("KC_ZUGANG", None)
                os.environ.pop("KC_PUBLIC_MODE", None)
                with self.assertRaises(ValueError) as e:
                    konfiguration.altzeilen_pruefen()
            self.assertIn(f"{d}:2", str(e.exception))
            self.assertIn("umgebung_bereinigen.py", str(e.exception))

    def test_altvariable_in_umgebung_bricht_ab(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp) / "umgebung.sh"
            d.write_text("export KC_DATEN=/srv\n")
            with patch.dict(os.environ, {"KC_UMGEBUNG": str(d), "KC_PUBLIC_MODE": "1"}):
                with self.assertRaises(ValueError) as e:
                    konfiguration.altzeilen_pruefen()
            self.assertIn("KC_PUBLIC_MODE", str(e.exception))

    def test_kc_host_nur_127_0_0_1(self):
        for host in ("0.0.0.0", "localhost", "192.168.1.20"):
            with self.subTest(host), patch.dict(os.environ, {"KC_HOST": host}):
                with self.assertRaises(ValueError) as e:
                    konfiguration.host_pruefen()
                self.assertIn("127.0.0.1", str(e.exception))
        with patch.dict(os.environ, {"KC_HOST": "127.0.0.1"}):
            konfiguration.host_pruefen()

    def test_umgebung_schreiben_ohne_altvariablen(self):
        quelltext = Path(konfiguration.__file__).read_text()
        self.assertNotIn('werte["KC_ZUGANG"]', quelltext)
        self.assertNotIn('"KC_PUBLIC_MODE", "KC_ABARBEITER"', quelltext)
        erlaubt = {"web/starten.sh": "for v in",            # nur in der Abbruchprüfung
                   "install/assistent.py": "GEHEIM = ",         # Werte einer Altdatei nie anzeigen
                   "install/knoten_starten.sh": None, "install/lib.sh": None, "install/installieren.sh": None}
        for datei, ausnahme in erlaubt.items():
            text = (REPO / datei).read_text()
            for name in konfiguration.ENTFALLEN:
                with self.subTest(datei=datei, name=name):
                    zeilen = [z for z in text.splitlines() if name in z and not (ausnahme and ausnahme in z)]
                    self.assertEqual(zeilen, [])


if __name__ == "__main__":
    unittest.main()
