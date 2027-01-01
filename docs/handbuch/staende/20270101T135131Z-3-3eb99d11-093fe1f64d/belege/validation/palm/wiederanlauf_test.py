#!/usr/bin/env python3
"""Kleiner echter PALM-Wiederanlauftest, getrennte Daten und Webserver auf 8011.

Grundlage: example_cbl des installierten PALM-Quellstands. Gitter und Physik
bleiben erhalten; Zeitsteuerung: Sicherung nach 60 s, Ende nach 120 s.
Der Test beendet nur seine eigenen Prozesse, keinen Rechner und keinen Dienst.
--vorbereiten erstellt nur den getrennten Testbestand, ohne PALM oder Webstart.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shlex
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(REPO / "core"), str(REPO / "web")]
FALL = "kc_wiederanlauf_kurztest"


def _setzen(text: str, name: str, wert: str) -> str:
    text, n = re.subn(rf"(?m)^(\s*{re.escape(name)}\s*=\s*)[^,\n]+",
                      lambda m: m[1] + wert, text)
    if n != 1:
        raise ValueError(f"PALM-Beispiel: {name} nicht eindeutig vorhanden")
    return text


def vorbereiten(arbeit: Path, konfiguration: str, palmrun: Path, port: int) -> Path:
    """Produktive Konfiguration und Beispiel nur lesen; sämtliche Ziele in neuem /tmp-Ordner."""
    quelle = arbeit / f".palm.config.{konfiguration}"
    text = quelle.read_text()
    source = re.search(r"(?m)^%source_path\s+(\S+)", text)
    if source is None:
        raise ValueError(f"{quelle}: source_path fehlt")
    vorlage = Path(source[1]).parent / "tests/cases/example_cbl/INPUT/example_cbl_p3d"
    original = vorlage.read_text()
    archiv = arbeit / f"MAKE_DEPOSITORY_{konfiguration}/palm_current_version.tar"
    if not archiv.is_file() or not palmrun.is_file():
        raise ValueError("PALM-Übersetzung oder palmrun fehlt")
    r = Path(tempfile.mkdtemp(prefix="kc-wiederanlauf-", dir="/tmp"))
    palm, jobs = r / "palm", r / "jobs"
    job = jobs / FALL
    (job / "INPUT").mkdir(parents=True)
    (palm / "tmp").mkdir(parents=True)
    # palmbuild schreibt auch .compile_settings und Archive in source_path.
    # Deshalb erhält der Test eine eigene Quellkopie statt eines Verweises.
    quellen = palm / "quellen"
    subprocess.run(["cp", "--reflink=auto", "-a", str(Path(source[1])), str(quellen)], check=True)
    # palmbuild verwendet für __rrtmg den relativen Pfad source_path/../lib/rrtmg.
    # Dieser Teil gehört deshalb ebenfalls zur schreibbaren, getrennten PALM-Kopie.
    rrtmg = Path(source[1]).parent / "lib/rrtmg"
    if rrtmg.is_dir():
        (palm / "lib").mkdir()
        subprocess.run(["cp", "--reflink=auto", "-a", str(rrtmg), str(palm / "lib/rrtmg")], check=True)
    a = palm / f"MAKE_DEPOSITORY_{konfiguration}"
    a.mkdir()
    # Eigenständige Kopie, keine schreibbaren Hardlinks auf den Betriebsbestand.
    subprocess.run(["cp", "--reflink=auto", str(archiv), str(a / archiv.name)], check=True)
    from klimacheck_core import palm_quelltext
    for name in palm_quelltext.DATEIEN:
        shutil.copy2(archiv.parent / name, a / name)
    stufe = archiv.parent.with_name(archiv.parent.name + ".stufe.json")
    if stufe.is_file():
        shutil.copy2(stufe, a.with_name(a.name + ".stufe.json"))
    pfade = {"source_path": str(quellen), "base_directory": str(palm), "base_data": str(jobs), "output_data_path": str(jobs),
             "fast_io_catalog": str(palm / "tmp"), "restart_data_path": str(jobs),
             "user_source_path": str(jobs / "$run_identifier/USER_CODE"),
             "local_jobcatalog": str(jobs / "$run_identifier/LOG_FILES"), "make_options": "-j 1"}
    for name, wert in pfade.items():
        zeile = f"%{name}    {wert}"
        text, n = re.subn(rf"(?m)^%{name}\s+.*$", lambda _: zeile, text)
        if not n:
            text += "\n" + zeile + "\n"
    # Der kleine Referenzfall ist schneller als das normale PALM-Polling.
    # IC wird von palmrun im Laufverzeichnis vor mpirun ausgeführt. Nur der
    # erste Teil erhält den Merker; die späteren Teile enden an ihren Slots.
    erster_teil = shlex.quote(str(r / ".erste_sicherung_angefordert"))
    text += f"\nIC:if test ! -f {erster_teil}; then touch DO_STOP_NOW {erster_teil}; fi\n"
    (palm / quelle.name).write_text(text)
    if (arbeit / ".palm.iofiles").is_file():
        shutil.copy2(arbeit / ".palm.iofiles", palm / ".palm.iofiles")
    for name, wert in {"end_time": "120.0", "dt_data_output": "60.0", "dt_data_output_av": "60.0",
                       "dt_dopr": "60.0", "averaging_interval": "60.0",
                       "averaging_interval_pr": "60.0"}.items():
        original = _setzen(original, name, wert)
    (job / "INPUT" / f"{FALL}_p3d").write_text(original)
    (job / f"{FALL}_fall.json").write_text(json.dumps({"modus": "les", "pmeteo_noetig": False}))
    bindir = r / "bin"
    bindir.mkdir()
    wrapper = bindir / "palmrun"
    wrapper.write_text(f"#!{sys.executable}\n" +
        "import json, os, sys, time\nfrom pathlib import Path\n" +
        f"r = Path({str(r)!r})\n" +
        f"p = r/'jobs'/{FALL!r}/'.sicherung.json'\n" +
        "stand = json.loads(p.read_text()) if p.is_file() else {}\n"
        "if '-a' in sys.argv and 'd3r' in sys.argv[sys.argv.index('-a') + 1] and stand.get('modellzeit_s', 0) >= 60 and not (r/'weiter').exists():\n"
        "    (r/'sicherung_bereit').touch()\n"
        "    while not (r/'weiter').exists(): time.sleep(0.1)\n" +
        f"os.execv({str(palmrun)!r}, [{str(palmrun)!r}, *sys.argv[1:]])\n")
    wrapper.chmod(0o700)
    from klimacheck_web import profile, zugaenge
    privat = r / "privat"
    privat.mkdir()
    (privat / "zugaenge.json").write_text(json.dumps(zugaenge.leer()))
    (privat / "profile.json").write_bytes(profile.VORLAGE.read_bytes())
    env = {"HOME": str(r), "KC_DATEN": str(r / "daten"), "KC_PAKETE": str(r / "pakete"),
           "KC_SZENARIEN": str(r / "szenarien"), "KC_JOBS": str(jobs), "KC_BATCHES": str(r / "batches"),
           "KC_PROTOKOLL": str(r / "daten/protokoll/web.jsonl"), "KC_PALM_ARBEIT": str(palm),
           "KC_PALMRUN": str(wrapper), "KC_PALMRUN_OPTIONEN": f'-c {konfiguration} -a "d3#" -X 1 -v -z -V',
           "KC_VENV": sys.prefix, "KC_HOST": "127.0.0.1", "KC_PORT": str(port), "KC_ROLLE": "gesamt",
           "KC_ABARBEITER": "1", "KC_BENUTZER": str(privat / "zugaenge.json"),
           "KC_PROFILE": str(privat / "profile.json"), "KC_IMPRESSUM": str(privat / "impressum.json"),
           "KC_ADMIN_PASSWORT_HASH": zugaenge.passwort_hash(secrets.token_urlsafe(24)),
           "KC_SITZUNG_SCHLUESSEL": secrets.token_urlsafe(36)}
    env["KC_UMGEBUNG"] = str(r / "umgebung.sh")
    (r / "umgebung.sh").write_text("".join(f"export {k}={shlex.quote(v)}\n" for k, v in env.items()))
    (r / "umgebung.sh").chmod(0o600)
    # Frische Testgeheimnisse bleiben ausschließlich in der privaten Testdatei.
    (r / "test.json").write_text(json.dumps({"fall": FALL, "port": port, "quelle": str(vorlage),
        "quelle_sha256": hashlib.sha256(vorlage.read_bytes()).hexdigest(), "lizenz": "PALM GPL-3.0",
        "konfiguration": str(quelle), "status": "nur vorbereitet"}, indent=2) + "\n")
    return r


def _warten(pruefen, sekunden=300):
    ende = time.monotonic() + sekunden
    while time.monotonic() < ende:
        wert = pruefen()
        if wert:
            return wert
        time.sleep(0.1)
    raise TimeoutError("Testziel nicht erreicht; siehe Web- und Laufprotokoll im Testordner")


def _sicherung_bereit(r: Path, job: Path) -> bool:
    from klimacheck_web import warteschlange as ws
    if (r / "sicherung_bereit").exists():
        return True
    zustand = (ws.status(job) or {}).get("zustand")
    if zustand == "failed":
        raise RuntimeError("PALM-Anfangslauf fehlgeschlagen: " + str(job / "palmrun.log"))
    if zustand == "done" or (job / "FERTIG").exists():
        raise RuntimeError("PALM wurde fertig, bevor die Sicherungs-/Unterbrechungsphase erreicht wurde")
    return False


def _testbericht(r: Path, status: str, **felder) -> None:
    p = r / "test.json"
    d = json.loads(p.read_text())
    d.update(status=status, **felder)
    p.write_text(json.dumps(d, indent=2) + "\n")


def _test_zuruecksetzen(r: Path, k) -> None:
    """Nur den eigenen Testjob archivieren; Übersetzung und Fehlerbelege behalten."""
    from klimacheck_web import warteschlange as ws
    job = Path(k.jobs) / FALL
    info = json.loads((r / "test.json").read_text())
    if info.get("fall") != FALL or job.resolve() != (r / "jobs" / FALL).resolve():
        raise RuntimeError("Kein passender getrennter Wiederanlauftest")
    with ws._warteschlangensperre(k):
        if ws.lebt(ws.status(job)):
            raise RuntimeError("Der Testlauf lebt noch; zuerst den alten Test beenden")
        archiv = r / "fehlversuche" / str(time.time_ns())
        archiv.mkdir(parents=True)
        shutil.copy2(r / "test.json", archiv / "test.json")
        job.rename(archiv / FALL)
        job.mkdir()
        for name in ("INPUT", "USER_CODE"):
            if (archiv / FALL / name).is_dir():
                shutil.copytree(archiv / FALL / name, job / name)
        shutil.copy2(archiv / FALL / f"{FALL}_fall.json", job / f"{FALL}_fall.json")
        e = ws.eintrag(k, FALL)
        if e:
            e["_datei"].unlink()
    for name in (".erste_sicherung_angefordert", "sicherung_bereit", "weiter"):
        (r / name).unlink(missing_ok=True)
    original = Path(info["konfiguration"])
    cfg = Path(k.palm_arbeit) / original.name
    text = cfg.read_text()
    text = re.sub(r"(?m)^%restart_data_path\s+.*$",
                  lambda _: "%restart_data_path    " + str(k.jobs), text)
    cfg.write_text(text)
    if (original.parent / ".palm.iofiles").is_file():
        shutil.copy2(original.parent / ".palm.iofiles", Path(k.palm_arbeit) / ".palm.iofiles")
    for name in ("fehler", "sicherung", "nachweis"):
        info.pop(name, None)
    info.update(status="nur vorbereitet", vorheriger_versuch=str(archiv))
    (r / "test.json").write_text(json.dumps(info, indent=2) + "\n")
    print("Voriger Teststand erhalten unter:", archiv, flush=True)


def _mpi_pruefen(r: Path, env: dict) -> dict:
    """Die benötigte MPI-Operation vor PALM prüfen; Ergebnis gilt nur für den Test."""
    from klimacheck_core import laufzeit
    cc, start = shutil.which("mpicc"), shutil.which("mpirun")
    if not cc or not start:
        raise RuntimeError("MPI-Kurzprobe benötigt mpicc und mpirun")
    q, programm = r / "mpi_probe.c", r / "mpi_probe"
    q.write_text('''#include <mpi.h>
#include <stdio.h>
int main(int argc, char **argv) {
    MPI_Init(&argc, &argv);
    MPI_Comm comm;
    MPI_Comm_dup(MPI_COMM_WORLD, &comm);
    MPI_Comm_set_errhandler(comm, MPI_ERRORS_RETURN);
    double wert = 0;
    MPI_Win win;
    int rc = MPI_SUCCESS;
    MPI_Aint groessen[2] = {sizeof(wert), 0};
    for (int i = 0; i < 2; ++i) {
        rc = MPI_Win_create(&wert, groessen[i], sizeof(wert), MPI_INFO_NULL, comm, &win);
        if (rc != MPI_SUCCESS) {
            char meldung[MPI_MAX_ERROR_STRING];
            int laenge;
            MPI_Error_string(rc, meldung, &laenge);
            fputs(meldung, stderr);
            break;
        }
        MPI_Win_fence(0, win);
        MPI_Win_fence(0, win);
        MPI_Win_free(&win);
    }
    MPI_Comm_free(&comm);
    MPI_Finalize();
    return rc == MPI_SUCCESS ? 0 : 1;
}
''')
    gebaut = subprocess.run([cc, str(q), "-o", str(programm)], env=env,
                            capture_output=True, text=True, timeout=60)
    if gebaut.returncode:
        (r / "mpi_probe.log").write_text(gebaut.stdout + gebaut.stderr)
        raise RuntimeError("MPI-Kurzprobe nicht übersetzt; siehe mpi_probe.log")
    basis = dict(env)
    for name, wert in (laufzeit.MPI_OHNE_NETZ, laufzeit.MPI_PMIX_OHNE_NETZ,
                       laufzeit.MPI_OHNE_BINDUNG, laufzeit.MPI_HWLOC_XML):
        basis.setdefault(name, wert)
    versuche = []
    for osc in (None, "pt2pt"):
        neu = dict(basis)
        if osc:
            neu["OMPI_MCA_osc"] = osc
        try:
            p = subprocess.run([start, "-n", "1", str(programm)], env=neu,
                               capture_output=True, text=True, timeout=20)
            ergebnis = {"osc": neu.get("OMPI_MCA_osc", "Standard"), "rueckgabe": p.returncode,
                        "protokoll": (p.stdout + p.stderr)[-3000:]}
        except subprocess.TimeoutExpired:
            ergebnis = {"osc": neu.get("OMPI_MCA_osc", "Standard"), "rueckgabe": None,
                        "protokoll": "MPI-Kurzprobe überschreitet die Zeitgrenze"}
        versuche.append(ergebnis)
        (r / "mpi_probe.json").write_text(json.dumps(versuche, indent=2) + "\n")
        if ergebnis["rueckgabe"] == 0:
            print("MPI-Fensterprobe bestanden:", ergebnis["osc"], flush=True)
            return neu
    raise RuntimeError("MPI-Fensterprobe fehlgeschlagen; siehe " + str(r / "mpi_probe.json"))


def pruefen(r: Path, port: int, *, wiederholen: bool = False) -> None:
    # Ein belegter oder verbotener Port führt vor jedem Prozessstart zum Abbruch.
    with socket.socket() as s:
        s.bind(("127.0.0.1", port))
    from klimacheck_web import warteschlange as ws, wiederanlauf as wa
    from klimacheck_core import ressourcen as rs
    # Nur die selbst erzeugte Umgebungsdatei lesen, keine vorhandenen Zugangsdaten.
    env = {k: v for k, v in os.environ.items() if not k.startswith("KC_")}
    for zeile in (r / "umgebung.sh").read_text().splitlines():
        wort = shlex.split(zeile)
        name, wert = wort[1].split("=", 1)
        env[name] = wert
    env = _mpi_pruefen(r, env)
    for name in list(os.environ):
        if name.startswith("KC_"):
            del os.environ[name]
    os.environ.update(env)
    from klimacheck_web.speicher import Konfig
    k = Konfig()
    job = k.jobs / FALL
    if wiederholen:
        _test_zuruecksetzen(r, k)
    protokoll = ws.ordner(k) / "protokoll.jsonl"
    logbeginn = protokoll.stat().st_size if protokoll.is_file() else 0
    prozesse = []
    http = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def webstart():
        with (r / "web.log").open("ab") as log:
            p = subprocess.Popen(["bash", str(REPO / "web/starten.sh")], env=env, stdout=log,
                                 stderr=subprocess.STDOUT, start_new_session=True)
        prozesse.append(p)

        def erreichbar():
            if p.poll() is not None:
                raise RuntimeError("Test-Webserver beendet; siehe " + str(r / "web.log"))
            try:
                with http.open(f"http://127.0.0.1:{port}/api/sprache/de", timeout=1) as antwort:
                    return antwort.status == 200
            except OSError:
                return False
        _warten(erreichbar, 60)
        return p

    def lauf_beenden():
        st = ws.status(job) or {}
        if st.get("pid") and rs.prozesskennung(st["pid"]) == st.get("pid_start"):
            ws._sitzung_signal(st["pid"], signal.SIGKILL)

    try:
        web = webstart()
        ws.einreihen(k, FALL)
        _warten(lambda: _sicherung_bereit(r, job))
        stand = wa.lesen(job, FALL)
        if not stand or not 60 <= stand["modellzeit_s"] < 120:
            raise RuntimeError("Keine vollständige Sicherung nach einer Modellminute")
        print("Echter PALM-Anfangslauf und Sicherung:", stand["modellzeit_s"], "Modellsekunden", flush=True)
        # Zwischen zwei echten PALM-Teilen stoppen: keine Rechnerabschaltung und keine Produktivprozesse.
        web.kill()
        web.wait(timeout=20)
        lauf_beenden()
        _warten(lambda: not ws.lebt(ws.status(job)), 20)
        ws.status_setzen(job, systemstart="simulierter-vorheriger-systemstart")
        (r / "weiter").touch()
        webstart()

        def fertig():
            st = ws.status(job) or {}
            if st.get("zustand") == "failed":
                raise RuntimeError("PALM-Fortsetzung fehlgeschlagen: " + str(job / "lauf.log"))
            return (st.get("zustand") == "done" and (job / "FERTIG").exists()
                    and ws.eintrag(k, FALL) is None)
        _warten(fertig)
        with protokoll.open("rb") as f:
            f.seek(logbeginn)
            log = [json.loads(z) for z in f if z.strip()]
        if sum(e["code"] == "log.queue.boot_resume" for e in log) != 1:
            raise RuntimeError("Wiederaufnahme nicht genau einmal protokolliert")
        if ws.eintrag(k, FALL) is not None:
            raise RuntimeError("Fertiger Testlauf steht noch in der Warteschlange")
        _testbericht(r, "bestanden", sicherung=stand,
                     nachweis="Echter PALM-Lauf, harter Prozessabbruch zwischen Teilen, simulierte Bootkennung, echte Fortsetzung")
        print("Wiederaufnahme über die echte Warteschlange bestanden:", r / "test.json", flush=True)
    finally:
        for p in prozesse:
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=20)
                except subprocess.TimeoutExpired:
                    p.kill()
                    p.wait(timeout=20)
        lauf_beenden()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--palm-arbeit", type=Path, default=Path.home() / "dev/_palm_runs")
    p.add_argument("--konfiguration", default="gfortran_parallel")
    p.add_argument("--palmrun", type=Path, default=Path.home() / "dev/_palm_build/bin/palmrun")
    p.add_argument("--port", type=int, default=8011)
    art = p.add_mutually_exclusive_group()
    art.add_argument("--vorbereiten", action="store_true")
    art.add_argument("--wiederholen", type=Path, metavar="TESTORDNER")
    a = p.parse_args()
    if a.wiederholen:
        r = a.wiederholen.resolve()
        if r.parent != Path("/tmp") or not r.name.startswith("kc-wiederanlauf-") or not (r / "test.json").is_file():
            p.error("--wiederholen benötigt einen vorhandenen /tmp/kc-wiederanlauf-…-Testbestand")
    else:
        r = vorbereiten(a.palm_arbeit, a.konfiguration, a.palmrun, a.port)
    print("Getrennter Testordner:", r, flush=True)
    if not a.vorbereiten:
        try:
            pruefen(r, a.port, wiederholen=bool(a.wiederholen))
        except (OSError, RuntimeError, TimeoutError) as e:
            _testbericht(r, "fehlgeschlagen", fehler=str(e))
            print(f"Test nicht bestanden: {e}; Bestand bleibt unter {r}", file=sys.stderr)
            return 1
        except KeyboardInterrupt:
            _testbericht(r, "abgebrochen")
            print("Test abgebrochen; Bestand bleibt unter", r, file=sys.stderr)
            return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
