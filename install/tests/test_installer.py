"""Installationsabläufe mit echten Shellskripten und isolierten Ersatzprogrammen."""
import json
import os
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO), str(REPO / "core"), str(REPO / "web")]
from web.tests.test_profile import STARTGEHEIMNISSE  # noqa: E402


class Beispielprojekt(unittest.TestCase):
    def test_anlegen_und_kopie_mit_gleichen_rastern(self):
        with tempfile.TemporaryDirectory() as tmp:
            daten = Path(tmp)
            befehl = [sys.executable, str(REPO / "install/beispiel.py"), "--daten", tmp]
            subprocess.run(befehl, check=True, capture_output=True)
            testhof = daten / "projekte/klimacheck_testhof"
            subprocess.run([*befehl, "--quelle", str(testhof / "paket")], check=True, capture_output=True)
            schulhof = daten / "projekte/klimacheck_schulhof"
            self.assertTrue((schulhof / "projekt.json").is_file())
            self.assertTrue((schulhof / "HERKUNFT.md").is_file())
            for projekt in (testhof, schulhof):
                kopf = json.loads((projekt / "paket" / "paket.json").read_text())
                self.assertIs(kopf["lage_synthetisch"], True)
            self.assertEqual((schulhof / "MANIFEST.sha256").read_text(),
                             (testhof / "MANIFEST.sha256").read_text())
            self.assertEqual(subprocess.run(befehl, capture_output=True).returncode, 1)


class Installer(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.ort = Path(self.temp.name)
        self.daten = self.ort / "freigabe"
        self.daten.mkdir()
        self.bin = self.ort / "bin"
        self.bin.mkdir()
        self.repo = self.ort / "repo"
        self.venv = self.repo / ".venv"
        # Die Skripte laufen aus dem Schein-Repository selbst (Kopie von install/, übrige Ordner verlinkt), denn
        # install/lib.sh repo_pruefen bricht ab, wenn KC_REPO nicht das Repository des Skripts ist (Nachtrag B1, creu
        # 23.12.2026). Ersatzprogramme (.venv, scripts/venv_anlegen.sh, Patches) liegen als eigene Dateien darin.
        shutil.copytree(REPO / "install", self.repo / "install", ignore=shutil.ignore_patterns("tests", "__pycache__"))
        for n in ("core", "web", "site", "validation", "spec", "docs"):
            (self.repo / n).symlink_to(REPO / n, target_is_directory=True)
        (self.repo / "scripts").mkdir()
        for q in (REPO / "scripts").iterdir():
            if q.name not in ("venv_anlegen.sh", "__pycache__"):
                (self.repo / "scripts" / q.name).symlink_to(q)
        self.spur = self.ort / "spur"
        self.umgebung = self.ort / "Web mit Leerzeichen" / "umgebung.sh"
        self.csd = self.ort / "csd"
        self.write(self.csd / "palm_csd/vegetation.py", "")
        self.env = {
            "PATH": f"{self.bin}:{os.defpath}",
            "HOME": str(self.ort / "home"),
            "KC_REPO": str(self.repo),
            "KC_DATEN": str(self.daten),
            "KC_UMGEBUNG": str(self.umgebung),
            "KC_BATCHES": str(self.daten / "andere_batches"),
            "KC_PALM_CSD": str(self.csd),
            "KC_KERNE": "2",
            "XDG_CONFIG_HOME": str(self.ort / "xdg"),
            "SPUR": str(self.spur),
            # Ersteinrichtung ohne Terminal: fertiger Hash statt Passwortfrage (scripts/geheimnisse.py --wenn-fehlt)
            "KC_ADMIN_PASSWORT_HASH": STARTGEHEIMNISSE["KC_ADMIN_PASSWORT_HASH"],
        }
        self.programm(self.bin / "dpkg-query", 'echo "apt:${!#}" >> "$SPUR"\nprintf installed')
        self.programm(self.bin / "systemctl", 'printf "systemctl:%s\\n" "$*" >> "$SPUR"')
        self.programm(self.venv / "bin/python", 'printf "python:%s\\n" "$*" >> "$SPUR"')
        self.programm(self.repo / "scripts/venv_anlegen.sh", 'echo venv >> "$SPUR"')

    @staticmethod
    def write(pfad, inhalt):
        pfad.parent.mkdir(parents=True, exist_ok=True)
        pfad.write_text(inhalt, encoding="utf-8")

    def programm(self, pfad, inhalt):
        self.write(pfad, "#!/bin/bash\nset -eu\n" + inhalt + "\n")
        pfad.chmod(0o755)

    def aufruf(self, skript, *args, eingabe=None, env=None, erwartet=0):
        ergebnis = subprocess.run(
            ["bash", str(self.repo / "install" / skript), *args],
            cwd=self.ort, env=self.env if env is None else env, input=eingabe,
            text=True, capture_output=True, timeout=20,
        )
        self.assertEqual(ergebnis.returncode, erwartet, ergebnis.stdout + ergebnis.stderr)
        return ergebnis.stdout + ergebnis.stderr

    def test_webdialog_und_wiederholung(self):
        ausgabe = self.aufruf("installieren.sh", "--interaktiv", eingabe="web\n\n\n\n\n8012\n\n\nj\n")   # ohne Frage nach KC_HOST (Schritt A)
        self.assertIn("Benutzerdienst vorbereitet", ausgabe)
        self.assertIn("ok     Webanfrage GET /api/sprache/de", ausgabe)
        self.assertIn("konfiguration.py web-pruefen", self.spur.read_text())
        self.assertNotIn("apt:gfortran", self.spur.read_text())
        self.assertNotIn("systemctl:", self.spur.read_text())

        pruefung = ["bash", "-c", 'source "$1"; lade_umgebung; install_vorgaben; python3 "$2" dienst-pruefen',
                    "_", str(self.repo/"install/lib.sh"), str(self.repo/"install/konfiguration.py")]
        self.assertEqual(subprocess.run(pruefung, env=self.env, capture_output=True).returncode, 0)
        andere_umgebung = self.ort/"andere.sh"
        shutil.copyfile(self.umgebung, andere_umgebung)
        self.assertNotEqual(subprocess.run(pruefung, env=self.env|{"KC_UMGEBUNG":str(andere_umgebung)},
                                          capture_output=True).returncode, 0)
        self.assertFalse((self.ort / "home/dev/_palm_build").exists())

        schluessel = self.umgebung.with_name("knoten.schluessel")
        vorher = schluessel.read_text()
        self.assertEqual(schluessel.stat().st_mode & 0o777, 0o600)
        self.assertEqual(len(vorher.strip()), 64)
        self.assertNotIn(vorher.strip(), ausgabe)
        self.assertEqual(self.umgebung.stat().st_mode & 0o777, 0o600)
        with self.umgebung.open("a") as datei:
            datei.write("export KC_SPRACHE=en\n")
        env = {name: wert for name, wert in self.env.items() if name != "KC_BATCHES"}
        self.aufruf("installieren.sh", "--rolle", "web", env=env)
        konfig = self.umgebung.read_text()
        self.assertEqual([z for z in konfig.splitlines() if z.startswith("export KC_SPRACHE=")],
                         ["export KC_SPRACHE=en"])
        self.assertIn("export KC_PORT=8012\n", konfig)
        self.aufruf("installieren.sh", "--rolle", "web", env=env)
        self.assertEqual(self.umgebung.read_text(), konfig)
        self.assertEqual(schluessel.read_text(), vorher)
        self.assertTrue((self.daten / "andere_batches/.auftraege/neu").is_dir())
        unit = self.ort / "xdg/systemd/user/klimacheck-web.service"
        self.assertIn(f'Environment="KC_UMGEBUNG={self.umgebung}"', unit.read_text())

        if shutil.which("systemd-analyze"):
            ergebnis = subprocess.run(
                ["systemd-analyze", "verify", str(unit)], capture_output=True, text=True, timeout=20
            )
            self.assertEqual(ergebnis.returncode, 0, ergebnis.stderr)

    def test_rechenknoten_nutzt_kopie_und_lokales_palm(self):
        self.aufruf("installieren.sh", "--rolle", "web")
        webschluessel = self.umgebung.with_name("knoten.schluessel")
        rechen_umgebung = self.ort / "rechner/umgebung.sh"
        env = self.env | {"KC_UMGEBUNG": str(rechen_umgebung)}
        ausgabe = self.aufruf("installieren.sh", "--rolle", "rechner", env=env, erwartet=1)
        self.assertIn("Knotenschlüssel fehlt", ausgabe)
        schluessel = rechen_umgebung.with_name("knoten.schluessel")
        schluessel.parent.mkdir()
        shutil.copy2(webschluessel, schluessel)

        for befehl in ("gfortran", "mpif90", "mpicc", "nf-config", "nc-config", "cmake", "make", "curl"):
            self.programm(self.bin / befehl, ":")
        # install/02b_palm_parallel.sh: paralleles NetCDF-C, schon gebautes netcdf-fortran, Probe und Bindung
        nf = self.ort / "netcdf_fortran_mpi"
        self.write(nf / "lib/libnetcdff.so", "")
        nc_inc, nc_lib = self.ort / "nc_mpi/include", self.ort / "nc_mpi/lib"
        self.write(nc_inc / "netcdf_par.h", "")
        self.write(nc_lib / "libnetcdf.so", "")
        self.programm(self.bin / "mpirun", 'echo "paralleles NetCDF4: ok"')
        self.programm(self.bin / "ldd", f'echo "libnetcdff.so.7 => {nf}/lib/libnetcdff.so.7"')
        env |= {"KC_NETCDFF_MPI": str(nf), "KC_NC_MPI_INC": str(nc_inc), "KC_NC_MPI_LIB": str(nc_lib)}
        self.programm(self.bin / "patch", """
if [[ "$*" == *--dry-run* ]]; then
  if [ "$1" = -d ]; then cd "$2"; fi
  read -r kennung
  test -f "$kennung"
else
  read -r kennung < "${!#}"
  echo "patch:$kennung" >> "$SPUR"
  touch "$kennung"
fi""")
        quelltext = self.ort / "palm_quelle"
        (quelltext / "packages/palm/model/src").mkdir(parents=True)
        self.write(quelltext / "VERSION", "25.10.1\n")
        pmeteo = quelltext / "packages/dynamic_driver/palm_meteo"
        (pmeteo / "palmmeteo").mkdir(parents=True)
        self.programm(pmeteo / "setup", 'echo "verboten:pmeteo-setup" >> "$SPUR"')   # setzt --system-site-packages
        basis = self.basis_python_fuer_pmeteo()
        patches = {
            "palm_meteo_25.10.1_klimacheck.patch": "grundpatch",
            "palm_meteo_lad_modellgitter.patch": "ladpatch",
        }
        for name, kennung in patches.items():
            self.write(self.repo / "install/patches" / name, kennung + "\n")
        build = self.ort / "palm_build"
        self.programm(build / "bin/palmrun", 'echo "PALM sollte nicht laufen" >&2; exit 1')
        self.programm(build / "bin/palmbuild", """
k="${@: -1}"
mkdir -p "MAKE_DEPOSITORY_$k"
cp "$0" "MAKE_DEPOSITORY_$k/palm"
""")
        arbeit = self.ort / "palm_arbeit"
        cfg = arbeit / ".palm.config.gfortran_default"
        alt = ("%base_data /alte/jobs\n%output_data_path /alte/jobs\n%fast_io_catalog /alt/tmp\n"
               "%compiler_options -O3 -I /usr/include\n%compiler_options_rrtmg -O3 -I /usr/include\n"
               "%linker_options /usr/lib/x86_64-linux-gnu/libnetcdff.so\n"
               "%linker_options_rrtmg /usr/lib/x86_64-linux-gnu/libnetcdff.so\n")
        self.write(cfg, alt)
        env |= {"KC_PALM_SRC": str(quelltext), "KC_PALM_BUILD": str(build), "KC_PALM_ARBEIT": str(arbeit),
                "KC_PMETEO_BASIS_PYTHON": str(basis)}
        self.aufruf("installieren.sh", "--rolle", "rechner", "--dienst", "starten", env=env)
        spur = self.spur.read_text()
        self.assertNotIn("verboten:", spur)
        self.assertIn("venv:-m venv --prompt pmeteo", spur)
        self.assertNotIn("system-site-packages", spur)
        self.assertIn("pip:-m pip install --timeout 120 --retries 10 -r requirements.txt numpy cftime netCDF4", spur)
        self.assertIn("pip:-m pip install --timeout 120 --retries 10 --editable .", spur)
        self.assertIn("SCM:0+palm25.10.1", spur)

        config = cfg.read_text()
        for wunsch in (self.daten / "JOBS", arbeit / "tmp"):
            self.assertIn(str(wunsch), config)
        # Rolle rechner: Sicherungen bleiben unter fast_io (in:lnpe ohne Kopierersatz, creu 28.12.2026)
        self.assertRegex(config, rf"(?m)^%restart_data_path\s+{arbeit / 'tmp'}\s*$")
        self.assertIn("%compiler_options -O3", config)
        parallel = (arbeit / ".palm.config.gfortran_parallel").read_text()       # 02b: aus der seriellen abgeleitet
        self.assertIn(f"-I {nf}/include -I {nc_inc} -I /usr/include", parallel)
        self.assertIn(f"-L{nf}/lib", parallel)
        self.assertIn(str(self.daten / "JOBS"), parallel)
        self.assertTrue(os.access(arbeit / "MAKE_DEPOSITORY_gfortran_parallel/palm", os.X_OK))
        self.assertEqual(cfg.with_name(cfg.name + ".vor-knoten").read_text(), alt)
        self.assertNotIn("KC_ZUGANG", rechen_umgebung.read_text())
        self.assertEqual(schluessel.read_text(), webschluessel.read_text())
        for befehl in ("daemon-reload", "enable --now klimacheck-rechenknoten.service",
                       "is-active klimacheck-rechenknoten.service"):
            self.assertIn(f"systemctl:--user {befehl}", self.spur.read_text())
        self.aufruf("knoten_starten.sh", "rechner", "--einmal", env=env)
        self.assertIn("python:-m klimacheck_web.rechenknoten --einmal", self.spur.read_text())

        self.aufruf("installieren.sh", "--rolle", "rechner", env=env)
        self.assertEqual(cfg.read_text(), config)
        self.aufruf("knoten_starten.sh", "web", env=env, erwartet=1)
        cfg.write_text(alt, encoding="utf-8")
        ausgabe = self.aufruf("pruefen.sh", env=env, erwartet=1)
        self.assertIn("PALM-Pfade", ausgabe)
        protokoll = self.spur.read_text().splitlines()
        for name, kennung in patches.items():
            self.assertEqual(protokoll.count(f"patch:{kennung}"), 1)
            self.assertIn(f"ok     PALM-meteo-Patch {name}", ausgabe)

    def basis_python_fuer_pmeteo(self):
        """Ersatz für "python3 -m venv": legt eine venv ohne Systempakete an, deren python pip-Aufrufe protokolliert,
        bei --editable pmeteo anlegt und den Importtest besteht (lädt und übersetzt nichts)."""
        basis = self.bin / "basis_python"
        self.programm(basis, r'''
echo "venv:$*" >> "$SPUR"
v="${!#}"; mkdir -p "$v/bin"
printf 'include-system-site-packages = false\n' > "$v/pyvenv.cfg"
cat > "$v/bin/python" <<'PY'
#!/bin/bash
if [ "$1 $2" = "-m pip" ]; then
  echo "pip:$*" >> "$SPUR"; echo "SCM:$SETUPTOOLS_SCM_PRETEND_VERSION_FOR_PALMMETEO" >> "$SPUR"
  if [[ "$*" == *--editable* ]]; then printf '#!/bin/bash\nexit 0\n' > "$(dirname "$0")/pmeteo"; chmod +x "$(dirname "$0")/pmeteo"; fi
fi
exit 0
PY
chmod +x "$v/bin/python"''')
        return basis

    def test_pmeteo_venv_mit_systempaketen_wird_ersetzt(self):
        """Installationstest 0.2.0-rc2: eine venv mit --system-site-packages (cftime aus /usr/lib gegen NumPy 1.x)
        besteht den Importtest nicht und wird ohne Systempakete neu angelegt."""
        quelle = self.ort / "palm_quelle"
        (quelle / "packages/dynamic_driver/palm_meteo/palmmeteo").mkdir(parents=True)
        meteo = self.ort / "meteo"
        self.write(meteo / ".venv/pyvenv.cfg", "include-system-site-packages = true\n")
        self.programm(meteo / ".venv/bin/python", 'echo "ImportError: numpy.core.multiarray failed to import" >&2; exit 1')
        self.programm(meteo / ".venv/bin/pmeteo", ":")
        (meteo / "palmmeteo").mkdir(parents=True)
        for name in ("palm_meteo_25.10.1_klimacheck.patch", "palm_meteo_lad_modellgitter.patch"):
            self.write(self.repo / "install/patches" / name, "Künstlicher Patch\n")
        self.programm(self.bin / "patch", 'exit 0')
        env = self.env | {"KC_ROLLE": "gesamt", "KC_PALM_SRC": str(quelle), "KC_PMETEO": str(meteo),
                          "KC_PMETEO_VENV": str(meteo / ".venv"), "KC_PMETEO_BASIS_PYTHON": str(self.basis_python_fuer_pmeteo())}
        ausgabe = self.aufruf("03_palm_meteo.sh", env=env)
        self.assertIn("nutzt Systempakete, wird neu angelegt", ausgabe)
        self.assertIn("PALM-meteo bereit", ausgabe)
        self.assertEqual((meteo / ".venv/pyvenv.cfg").read_text(), "include-system-site-packages = false\n")
        self.assertIn("--timeout 120 --retries 10", self.spur.read_text())
        # Ein zweiter Lauf lädt nichts: Importtest besteht, kein pip-Aufruf
        vorher = self.spur.read_text()
        self.assertIn("PALM-meteo bereit", self.aufruf("03_palm_meteo.sh", env=env))
        self.assertEqual(self.spur.read_text(), vorher)

        # Scheitert der Importtest nach der Einrichtung, bricht der Schritt mit Hinweis ab.
        self.programm(meteo / ".venv/bin/python", 'echo "pip:$*" >> "$SPUR"; [ "$1" = -m ]')
        ausgabe = self.aufruf("03_palm_meteo.sh", env=env, erwartet=1)
        self.assertIn("PALM-meteo-Importtest fehlgeschlagen", ausgabe)

    def stand(self):
        return sorted((str(q.relative_to(self.ort)), q.is_dir() or q.stat().st_mtime_ns, q.is_dir() or q.stat().st_size)
                      for q in self.ort.rglob("*") if not q.is_symlink())

    def test_32_fremdes_repository_bricht_ab_ohne_schreiben(self):
        """Falltabelle Zeile 32 (Nachtrag B1, creu 23.12.2026): install/lib.sh repo_pruefen. Dasselbe Repository läuft
        (KC_REPO gesetzt, über einen Link oder leer); ein fremdes KC_REPO bricht in rauchtest.sh, pruefen.sh,
        03_palm_meteo.sh, 04_klimacheck.sh und daten_umziehen.sh mit der Meldung ab, ohne Jobordner und ohne Schreiben."""
        lib = str(self.repo / "install/lib.sh")
        link = self.ort / "repo_link"
        link.symlink_to(self.repo, target_is_directory=True)
        for repo in (str(self.repo), str(link), None):
            env = {k: v for k, v in self.env.items() if k != "KC_REPO"} | ({"KC_REPO": repo} if repo else {})
            r = subprocess.run(["bash", "-c", 'source "$1"; repo_pruefen', "_", lib], env=env, capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stderr), (0, ""), repo)
        fremd = self.ort / "fremd"
        self.programm(fremd / "scripts/venv_anlegen.sh", 'echo fremd >> "$SPUR"')
        self.programm(fremd / ".venv/bin/python", 'echo fremd >> "$SPUR"')
        alt = self.ort / "alte_daten"
        alt.mkdir()
        jobs = self.ort / "jobs"
        env = self.env | {"KC_REPO": str(fremd), "KC_JOBS": str(jobs), "KC_ROLLE": "gesamt"}
        for skript, args in (("rauchtest.sh", ()), ("pruefen.sh", ()), ("03_palm_meteo.sh", ()), ("04_klimacheck.sh", ()),
                             ("daten_umziehen.sh", (str(self.ort / "neue_daten"), str(alt)))):
            with self.subTest(skript=skript):
                vorher = self.stand()
                ausgabe = self.aufruf(skript, *args, env=env, erwartet=2)
                self.assertIn(f"KC_REPO zeigt auf ein anderes Repository: {fremd.resolve()}", ausgabe)
                self.assertIn(f"dieses Skript liegt in {self.repo.resolve()}", ausgabe)
                self.assertIn(f"Umgebungsdatei (KC_UMGEBUNG): {self.umgebung}", ausgabe)
                self.assertIn("Für die Instanz auf 8011 KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh setzen.", ausgabe)
                self.assertEqual(self.stand(), vorher)
                self.assertFalse(jobs.exists())
                self.assertFalse(self.spur.exists())
                self.assertTrue(alt.is_dir())

    def fremdes_repo(self):
        fremd = self.ort / "fremd"
        self.programm(fremd / "scripts/venv_anlegen.sh", 'echo fremd >> "$SPUR"')
        self.programm(fremd / ".venv/bin/python", 'echo fremd >> "$SPUR"')
        self.write(fremd / "core/klimacheck_core/laufzeit.py",          # gültiges Python, damit ein Aufruf sichtbar wird
                   'import os\nopen(os.environ["SPUR"], "a").write("fremd\\n")\nprint(64)\n')
        return fremd

    def test_35_installieren_und_knoten_starten_mit_fremdem_repository(self):
        """Falltabelle Zeile 35 (Dritter Nachtrag B1, creu 23.12.2026): installieren.sh und knoten_starten.sh brechen mit
        fremdem KC_REPO nach lade_umgebung mit der Meldung ab, vor jedem Schreiben und jedem Teilschritt."""
        fremd = self.fremdes_repo()
        jobs = self.ort / "jobs"
        env = self.env | {"KC_REPO": str(fremd), "KC_JOBS": str(jobs)}
        for skript, args in (("installieren.sh", ("--rolle", "rechner")), ("knoten_starten.sh", ("rechner",)),
                             ("knoten_starten.sh", ("web",))):
            with self.subTest(skript=skript, args=args):
                self.write(self.umgebung, f"export KC_ROLLE={args[-1]}\n")
                vorher = self.stand()
                ausgabe = self.aufruf(skript, *args, env=env, erwartet=2)
                self.assertIn(f"KC_REPO zeigt auf ein anderes Repository: {fremd.resolve()}", ausgabe)
                self.assertIn(f"dieses Skript liegt in {self.repo.resolve()}", ausgabe)
                self.assertIn(f"Umgebungsdatei (KC_UMGEBUNG): {self.umgebung}", ausgabe)
                self.assertNotIn("KlimaCheck-Installation:", ausgabe)
                self.assertEqual(self.stand(), vorher)
                self.assertFalse(jobs.exists())
                self.assertFalse(self.spur.exists())

    def test_36_kerne_aus_eigenem_repository(self):
        """Falltabelle Zeile 36: install_vorgaben bestimmt KC_KERNE mit laufzeit.py aus dem Repository von lib.sh,
        auch bei fremdem KC_REPO (dessen laufzeit.py läuft nicht)."""
        fremd = self.fremdes_repo()
        erwartet = subprocess.run([sys.executable, str(REPO / "core/klimacheck_core/laufzeit.py"), "kerne"],
                                  capture_output=True, text=True, check=True).stdout.strip()
        for repo in (str(fremd), str(self.repo)):
            env = {k: v for k, v in self.env.items() if k != "KC_KERNE"} | {"KC_REPO": repo}
            r = subprocess.run(["bash", "-c", 'source "$1"; install_vorgaben; printf %s "$KC_KERNE"', "_",
                                str(self.repo / "install/lib.sh")], env=env, capture_output=True, text=True)
            self.assertEqual((r.returncode, r.stdout), (0, erwartet), r.stderr)
            self.assertFalse(self.spur.exists())

    def test_abbruch_und_unsichere_pfade_ohne_installation(self):
        self.aufruf("installieren.sh", "--interaktiv", "--rolle", "web", eingabe="\n" * 9)
        self.assertFalse(self.umgebung.exists())
        self.assertFalse(self.spur.exists())

        nicht_bereit = self.daten / "nicht_eingebunden"
        env = self.env | {"KC_DATEN": str(nicht_bereit)}
        self.aufruf("installieren.sh", "--rolle", "web", env=env, erwartet=1)
        self.assertFalse(nicht_bereit.exists())
        env = self.env | {"KC_KNOTENSCHLUESSEL": str(self.daten / "knoten.schluessel")}
        ausgabe = self.aufruf("installieren.sh", "--rolle", "web", env=env, erwartet=1)
        self.assertIn("KC_KNOTENSCHLUESSEL", ausgabe)
        self.assertFalse(self.spur.exists())

    def test_gesamt_datenordner_zuerst_sonst_abbruch_mit_befehlen(self):
        """Rolle gesamt legt KC_DATEN vor Paketen und PALM-Bau an; geht das nicht, Abbruch mit sudo-Befehlen."""
        gesperrt = self.ort / "gesperrt"
        gesperrt.mkdir()
        gesperrt.chmod(0o500)
        self.addCleanup(gesperrt.chmod, 0o700)
        ziel = gesperrt / "klimacheck daten"
        ausgabe = self.aufruf("installieren.sh", "--rolle", "gesamt",
                              env=self.env | {"KC_DATEN": str(ziel)}, erwartet=1)
        self.assertIn(f"sudo mkdir -p {gesperrt}/klimacheck\\ daten", ausgabe)
        self.assertIn(f"sudo chown ", ausgabe)
        self.assertFalse(ziel.exists())
        self.assertFalse(self.umgebung.exists())
        self.assertFalse(self.spur.exists())                 # kein Paket-, Bau- oder Dienstschritt

    def test_falsche_archivpruefsumme(self):
        archiv = self.ort / "kein_palm.tar.gz"
        archiv.write_bytes(b"kein PALM")
        env = self.env | {"KC_PALM_CSD": str(self.ort / "noch_keine_csd")}
        ausgabe = self.aufruf("installieren.sh", "--rolle", "web", "--archiv", str(archiv),
                              env=env, erwartet=1)
        self.assertIn("Prüfsumme des PALM-Archivs falsch", ausgabe)
        self.assertFalse(self.umgebung.exists())

    def test_fehlende_pakete_stoppen_einrichtung(self):
        self.programm(self.bin / "dpkg-query", 'printf config-files')
        ausgabe = self.aufruf("installieren.sh", "--rolle", "web", erwartet=1)
        self.assertIn("Systempakete fehlen", ausgabe)
        self.assertNotIn("gfortran", ausgabe)
        self.assertFalse(self.umgebung.exists())

    def test_datenarchiv_enthaelt_nur_die_benannten_teilbaeume(self):
        import tarfile
        enthalten = ['projekte/p/paket/paket.json', 'gemeinsam/werte.txt', 'gemeinsam/sicherungen/kopie.txt',
                     'pakete/alt.txt', 'szenarien/alt.json', 'antriebe/reihe.csv', '.git/config', '.gitignore']
        ausgeschlossen = ['JOBS/fall/OUTPUT/werte.nc', 'batches/auftrag.json', 'warteschlange/auftrag.json',
                           'protokoll/alt.log', '.sicherung/alt.txt', '0.2/instanz.txt']
        for relativ in enthalten + ausgeschlossen:
            self.write(self.daten / relativ, 'synthetisch: '+relativ)
        archiv = self.ort / 'Archiv mit Leerzeichen.tar.gz'
        self.aufruf('daten_packen.sh', str(archiv))
        with tarfile.open(archiv, 'r:gz') as paket:
            for relativ in enthalten:
                name = self.daten.name+'/'+relativ
                self.assertEqual(paket.extractfile(name).read(), ('synthetisch: '+relativ).encode())
            for relativ in ausgeschlossen:
                self.assertNotIn(self.daten.name+'/'+relativ, paket.getnames())
        for relativ in enthalten + ausgeschlossen:
            self.assertEqual((self.daten / relativ).read_text(), 'synthetisch: '+relativ)

    def test_datenumzug_verschiebt_dateien_und_leitet_nur_seine_ablagepfade_neu_ab(self):
        ziel = self.ort / 'neue Daten mit Leerzeichen'
        self.write(self.daten / 'projekte/test/datei.txt', 'unveränderter Inhalt')
        # Ausschließlich die künstliche lokale Konfiguration lesen; echte Einrichtung am Schluss ersetzen.
        self.write(self.umgebung, f'export KC_DATEN={self.daten}\nexport KC_JOBS={self.daten}/JOBS\n')
        beleg = self.ort / 'umzugsbeleg.txt'
        self.programm(self.repo / 'install/04_klimacheck.sh',
            'printf "%s\\n" "$KC_DATEN" "$KC_JOBS" "$KC_PAKETE" "$KC_SZENARIEN" "$KC_BATCHES" "$KC_PROTOKOLL" > "$KC_TEST_UMZUG_BELEG"')
        self.aufruf('daten_umziehen.sh', str(ziel), env=self.env | {'KC_TEST_UMZUG_BELEG': str(beleg), 'TMPDIR': str(self.ort)})
        self.assertFalse(self.daten.exists())
        self.assertEqual((ziel / 'projekte/test/datei.txt').read_text(), 'unveränderter Inhalt')
        self.assertEqual(beleg.read_text().splitlines(), [str(ziel), str(self.daten / 'JOBS'), str(ziel / 'pakete'),
                         str(ziel / 'szenarien'), str(ziel / 'batches'), str(ziel / 'protokoll/web.jsonl')])
        self.assertTrue(list((ziel / 'protokoll').glob('klimacheck_umzug_*.log')))
        self.assertFalse(self.spur.exists())

    def test_datenumzug_alte_warteschlange_verhindert_das_verschieben(self):
        self.write(self.daten / 'warteschlange/auftrag.json', '{}')
        self.write(self.daten / 'projekte/test.txt', 'unverändert')
        ziel = self.ort / 'neuer_ort'
        ausgabe = self.aufruf('daten_umziehen.sh', str(ziel), erwartet=2)
        self.assertIn('Warteschlange nicht leer', ausgabe)
        self.assertFalse(ziel.exists())
        self.assertEqual((self.daten / 'projekte/test.txt').read_text(), 'unverändert')
        self.assertFalse(self.spur.exists())

    def test_gesamt_erhaelt_ableitung_und_abarbeiter_und_bereitet_webdienst_vor(self):
        optionen = '-c gfortran_parallel_test -a "d3#" -X 2 -v -z'
        env = self.env | {"KC_ROLLE": "gesamt", "KC_PALMRUN_OPTIONEN": optionen, "KC_ABARBEITER": "0"}
        self.aufruf("04_klimacheck.sh", env=env)
        self.assertIn("export KC_ABARBEITER=0", self.umgebung.read_text())
        self.assertIn("gfortran_parallel_test", self.umgebung.read_text())
        # Ohne neue Optionen erneut installieren: die gespeicherte Ableitung bleibt erhalten.
        env.pop("KC_PALMRUN_OPTIONEN")
        env.pop("KC_ABARBEITER")
        self.aufruf("04_klimacheck.sh", env=env)
        self.assertIn("gfortran_parallel_test", self.umgebung.read_text())
        self.assertIn("export KC_ABARBEITER=0", self.umgebung.read_text())
        r = subprocess.run(["bash", "-c", 'source "$1"; lade_umgebung; install_vorgaben; python3 "$2" dienst',
                            "_", str(REPO/"install/lib.sh"), str(REPO/"install/konfiguration.py")],
                           env=env, text=True, capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        unit = self.ort/"xdg/systemd/user/klimacheck-web.service"
        self.assertTrue(unit.is_file())
        self.assertIn("/web/starten.sh", unit.read_text())
        self.assertIn("KillMode=process", unit.read_text())
        self.assertNotIn("systemctl:", self.spur.read_text())

    def test_gesamtdialog_freie_pfade_werden_gespeichert_und_erneut_geladen(self):
        ziel = self.ort / 'eigene Daten mit Leerzeichen'
        arbeit = self.ort / 'lokale Rechnungen'
        jobs = self.ort / 'eigene Jobs'
        # Den echten Dialog bis zu seinem gemeinsam verwendeten KlimaCheck-Schritt ausführen.
        # Paketbezug, PALM-Bau und echte Dienste gehören nicht zu diesem Dialogtest.
        self.write(self.repo / 'install/ablauf.py', '''import json, os, sys
from pathlib import Path
pfad = Path(__file__).with_name('dialog_plan.json')
pfad.write_text(json.dumps({k: os.environ[k] for k in
    ('KC_DATEN', 'KC_PALM_ARBEIT', 'KC_JOBS', 'KC_PORT', 'KC_KERNE', 'KC_ABARBEITER')}))
cmd = ['bash', str(Path(__file__).with_name('04_klimacheck.sh'))]
teile = ['klimacheck', str(len(cmd)), *cmd, 'pruefung', '1', 'true', 'ende', '0']
sys.stdout.buffer.write(('\\0'.join(teile)+'\\0').encode())
''')
        eingabe = '\n'.join([str(ziel), str(arbeit), str(jobs), '4', '8123', '0', '', 'nein', 'j'])+'\n'
        ausgabe = self.aufruf('installieren.sh', '--interaktiv', '--rolle', 'gesamt', eingabe=eingabe)
        plan = json.loads((self.repo / 'install/dialog_plan.json').read_text())
        self.assertEqual(plan, dict(KC_DATEN=str(ziel), KC_PALM_ARBEIT=str(arbeit), KC_JOBS=str(jobs),
                                    KC_KERNE='4', KC_PORT='8123', KC_ABARBEITER='0'))
        self.assertIn('Installation geprüft', ausgabe)
        self.assertTrue((ziel / 'projekte').is_dir())
        self.assertTrue((ziel / 'gemeinsam').is_dir())
        vorher = self.umgebung.read_bytes()
        # Ohne erneute Angaben die gespeicherte Umgebung im echten Shell-Lader wiederverwenden.
        env = self.env.copy()
        for name in ('KC_DATEN', 'KC_BATCHES', 'KC_KERNE'):
            env.pop(name, None)
        r = subprocess.run(['bash', '-c', 'source "$1"; lade_umgebung; install_vorgaben; '
                            'printf "%s\\0" "$KC_DATEN" "$KC_JOBS" "$KC_PORT" "$KC_KERNE" "$KC_ABARBEITER"',
                            '_', str(self.repo / 'install/lib.sh')], env=env, capture_output=True, check=True)
        self.assertEqual(r.stdout.decode().split('\0')[:-1], [str(ziel), str(jobs), '8123', '4', '0'])
        self.assertEqual(self.umgebung.read_bytes(), vorher)
        self.assertNotIn('systemctl:', self.spur.read_text())

    def test_gesamtdialog_enter_bestaetigt_vorgaben_ohne_installation(self):
        ausgabe = self.aufruf('installieren.sh', '--interaktiv', eingabe='\n' * 10)
        self.assertIn('Rolle (gesamt, web oder rechner) [gesamt]', ausgabe)
        self.assertIn(f'Datenordner (frei wählbar) [{self.daten}]', ausgabe)
        self.assertIn('Anzahl PALM-Prozesse [2]', ausgabe)
        self.assertIn('Port des Webdienstes [8008]', ausgabe)
        self.assertIn('Einrichtung abgebrochen.', ausgabe)
        self.assertFalse(self.umgebung.exists())
        self.assertFalse(self.spur.exists())

    def test_installationspruefung_ohne_datenmanifest_gesamttest_prueft_es(self):
        arbeit = self.ort/"palm_arbeit"
        quelle = self.ort/"palm_quelle"
        meteo = self.ort/"meteo"
        env = self.env | {"KC_ROLLE":"gesamt", "KC_PALM_SRC":str(quelle),
                          "KC_PALM_ARBEIT":str(arbeit), "KC_PMETEO":str(meteo),
                          "KC_PMETEO_VENV":str(meteo/".venv")}
        self.aufruf("04_klimacheck.sh", env=env)
        self.write(quelle/"VERSION", "25.10.1\n")
        for cfg in ("gfortran_default", "gfortran_parallel"):
            self.write(arbeit/f".palm.config.{cfg}", "Testkonfiguration\n")
            self.programm(arbeit/f"MAKE_DEPOSITORY_{cfg}/palm", ":")
        for name in ("gfortran", "mpif90", "mpirun", "nf-config", "cmake", "patch", "palmrun"):
            self.programm(self.bin/name, ":")
        self.programm(meteo/".venv/bin/pmeteo", ":")
        self.programm(meteo/".venv/bin/python", ":")
        for name in ("palm_meteo_25.10.1_klimacheck.patch", "palm_meteo_lad_modellgitter.patch"):
            self.write(self.repo/"install/patches"/name, "Künstlicher Patch für Ersatzprogramm\n")
        ausgabe = self.aufruf("pruefen.sh", "--installation", env=env)
        self.assertNotIn("MANIFEST.sha256", ausgabe)
        self.assertNotIn("Tests in", ausgabe)
        self.aufruf("pruefen.sh", env=env)
        self.assertIn("daten_manifest.py pruefen", self.spur.read_text())
        self.assertIn("benutzer.startpruefung()", self.spur.read_text())          # Zugangsmodell 3 (Schritt 3b)
        self.assertIn("unittest discover -s install/tests", self.spur.read_text())

    def test_gesamt_mit_vorhandenem_palm_vollstaendig_ohne_laden_und_uebersetzen(self):
        """Installationstest 0.2.0-rc1: Ein Schritt, der die Standardeingabe liest (dort mpirun), verbrauchte den
        Rest des Plans; der Installer meldete trotzdem „Installation geprüft“. Hier liest die Paketprüfung die
        Standardeingabe. Vorhandenes PALM (Quelltext, beide Builds, netcdf-fortran) wird erkannt und übersprungen;
        ein zweiter Lauf lädt und übersetzt ebenfalls nichts."""
        self.programm(self.bin / "dpkg-query", 'cat > /dev/null; printf installed')
        for name in ("curl", "make", "mpif90", "mpicc", "gfortran", "cmake", "nf-config", "nc-config"):
            self.programm(self.bin / name, f'echo "verboten:{name} $*" >> "$SPUR"')
        self.programm(self.bin / "mpirun", 'echo "verboten:mpirun $*" >> "$SPUR"')
        self.programm(self.bin / "patch", 'exit 0')
        nf = self.ort / "netcdf_fortran_mpi"
        self.write(nf / "lib/libnetcdff.so", "")
        nc_inc, nc_lib = self.ort / "nc_mpi/include", self.ort / "nc_mpi/lib"
        self.write(nc_inc / "netcdf_par.h", "")
        self.write(nc_lib / "libnetcdf.so", "")
        # wie ein echter PALM-Build: rrtmg/rrtmg.so ist relativ und erst im Lauf auffindbar
        self.programm(self.bin / "ldd", f'printf "\\trrtmg/rrtmg.so => not found\\n\\tlibnetcdff.so.7 => {nf}/lib/libnetcdff.so.7\\n"')
        quelle = self.ort / "palm_quelle"
        (quelle / "packages/palm/model/src").mkdir(parents=True)
        (quelle / "packages/dynamic_driver/palm_meteo").mkdir(parents=True)
        self.write(quelle / "VERSION", "25.10.1\n")
        build = self.ort / "palm_build"
        for name in ("palmrun", "palmbuild"):
            self.programm(build / f"bin/{name}", f'echo "verboten:{name} $*" >> "$SPUR"; exit 1')
        arbeit = self.ort / "palm_arbeit"
        self.write(arbeit / ".palm.config.gfortran_default",
                   "%base_data /jobs\n%compiler_options -O3 -I /usr/include\n%compiler_options_rrtmg -O3 -I /usr/include\n"
                   "%linker_options /usr/lib/x86_64-linux-gnu/libnetcdff.so\n"
                   "%linker_options_rrtmg /usr/lib/x86_64-linux-gnu/libnetcdff.so\n")
        for k in ("gfortran_default", "gfortran_parallel"):
            self.programm(arbeit / f"MAKE_DEPOSITORY_{k}/palm", ":")
        meteo = self.ort / "meteo"
        (meteo / "palmmeteo").mkdir(parents=True)
        for name in ("pmeteo", "python"):
            self.programm(meteo / f".venv/bin/{name}", ":")
        for name in ("palm_meteo_25.10.1_klimacheck.patch", "palm_meteo_lad_modellgitter.patch"):
            self.write(self.repo / "install/patches" / name, "Künstlicher Patch\n")
        env = self.env | {"KC_PALM_SRC": str(quelle), "KC_PALM_BUILD": str(build), "KC_PALM_ARBEIT": str(arbeit),
                          "KC_PMETEO": str(meteo), "KC_PMETEO_VENV": str(meteo / ".venv"), "KC_NETCDFF_MPI": str(nf),
                          "KC_NC_MPI_INC": str(nc_inc), "KC_NC_MPI_LIB": str(nc_lib)}
        env.pop("KC_BATCHES")
        for lauf in (1, 2):
            ausgabe = self.aufruf("installieren.sh", "--rolle", "gesamt", "--dienst", "nein",
                                  eingabe="Eingabe, die ein Schritt liest\n" * 20, env=env)
            self.assertIn("PALM vorhanden, übersprungen", ausgabe)
            self.assertIn("PALM parallel vorhanden, übersprungen", ausgabe)
            self.assertIn("ok     Adminpasswort-Hash und Sitzungsschlüssel", ausgabe)
            self.assertIn("ok     Projektordner", ausgabe)
            self.assertIn("Installation geprüft", ausgabe)
            self.assertNotIn("FEHLT", ausgabe)
            self.assertNotIn("verboten:", self.spur.read_text(), lauf)
            self.assertEqual(self.spur.read_text().count("venv\n"), lauf)
        self.assertIn("Adminpasswort vorhanden", ausgabe)
        umgebung = self.umgebung.read_text()
        self.assertEqual(umgebung.count("export KC_ADMIN_PASSWORT_HASH="), 1)
        self.assertTrue((self.ort / "home/.config/klimacheck/benutzer_profile.json").is_file())

        # Fehlt ein Bestandteil, meldet der Installer nichts als geprüft.
        (meteo / ".venv/bin/pmeteo").unlink()
        self.programm(meteo / ".venv/bin/python", 'exit 1')
        ausgabe = self.aufruf("installieren.sh", "--rolle", "gesamt", eingabe="", env=env, erwartet=1)
        self.assertNotIn("Installation geprüft", ausgabe)


class Betriebsangaben(unittest.TestCase):
    def test_33_keine_benennung_0_1_ausserhalb_datierter_historie(self):
        """Zweiter Nachtrag B1, Punkt 5 (creu 23.12.2026): Werkzeuglisten, Installation und STATE nennen den Betrieb
        nicht 0.1; die datierten Übergaben tragen oben den Vermerk zur Historie."""
        import re
        alt = re.compile(r"neben (dem Betrieb )?0\.1|next to the production 0\.1|damit 0\.1 |0\.1-Läufen|Betrieb 0\.1")
        dateien = [*sorted((REPO / "install").glob("*.sh")), *sorted((REPO / "install").glob("*.py")),
                   *sorted((REPO / "scripts").glob("*")), REPO / "install/README.md", REPO / "docs/werkzeuge.md",
                   REPO / "web/klimacheck_web/i18n/werkzeuge/en.json", REPO / "STATE.md", REPO / "README.md"]
        treffer = [f"{q.relative_to(REPO)}:{n}" for q in dateien if q.is_file()
                   for n, z in enumerate(q.read_text(encoding="utf-8", errors="replace").splitlines(), 1) if alt.search(z)]
        self.assertEqual(treffer, [])
        for name, stand in (("docs/uebergabe-laufverwaltung.md", "01.12.2026"), ("docs/uebergabe-palm-konfiguration.md", "07.12.2026")):
            if not (REPO / name).is_file():  # interne Übergaben fehlen in der öffentlichen Kopie (Ausschlussliste)
                continue
            zeilen = (REPO / name).read_text(encoding="utf-8").splitlines()
            self.assertEqual(zeilen[2], f"> Historisch, Stand {stand}; den aktuellen Betriebsstand führt AGENTS.local.md "
                                        "(rechnerlokal).", name)


if __name__ == "__main__":
    unittest.main()
