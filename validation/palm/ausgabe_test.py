"""Ausgabetest (ausgabe_test.sh): Katalog in die p3d schreiben, PALM starten, abgewiesene Größen entfernen und neu
starten, am Ende angenommene/abgelehnte Größen und Speicher je Größe berichten."""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import palm_ausgabe as pa  # noqa: E402

VERSUCHE = 60


def p3d_setzen(p3d: Path, a: dict, intervall: float, netcdf_format: int | None) -> None:
    t = pa.p3d_setzen(p3d.read_text(encoding="utf-8"), a, intervall)
    # Die Flächenausgabe legt ihre Datei immer parallel an (surface_data_output_mod.f90 Z. 1297–1300); dafür braucht
    # PALM paralleles NetCDF (install/02b_palm_parallel.sh). netcdf_data_format gilt für alle übrigen Ausgaben.
    t = re.sub(r"\n\s*netcdf_data_format\s*=[^\n]*", "", t)
    if netcdf_format:
        if t.count(" &runtime_parameters\n") != 1:
            raise ValueError("&runtime_parameters fehlt oder ist doppelt")
        t = t.replace(" &runtime_parameters\n", f" &runtime_parameters\n    netcdf_data_format  = {netcdf_format},\n", 1)
    p3d.write_text(t, encoding="utf-8")


def abgelehnt(log: str, a: dict) -> tuple[set[str], str] | None:
    """Größen, die PALM in der ersten Fehlermeldung nennt (Name in Anführungszeichen), und die Meldung."""
    m = re.search(r"\+\+\+ error message.*?(?=Further information|-{20,}|\Z)", log, re.S)
    if not m:
        return None
    text = m.group(0)[:2000]
    namen = set(re.findall(r'"([A-Za-z0-9_*]+)"', text))
    treffer = set()
    for n in namen:
        for art in ("3d", "xy", "flaechen"):
            for g in a[art]:
                if g == n or g.removesuffix("_xy") == n or g.removesuffix("_xy") == n.removesuffix("_av") \
                        or g == n.removesuffix("_av"):
                    treffer.add((art, g))
    return treffer, " ".join(text.split())[:400]


def laufzeitfehler(log: str) -> str | None:
    """Abbruch durch ein Signal (gfortran -fbacktrace): Signal und erste Fortran-Zeile des Backtrace.

    Solche Abbrüche (z. B. SIGFPE mit -ffpe-trap, Ausgabetest 07.12.2026) nennen keine Größe; sie werden gemeldet,
    nicht automatisch einer Größe zugeordnet."""
    m = re.search(r"Program received signal (\w+)", log)
    if not m:
        return None
    ort = re.search(r"#\d+\s+0x[0-9a-f]+ in (\S+)\s+at (\S+\.f90):(\d+)", log)
    if not ort:
        return f"{m.group(1)} ohne Fortran-Zeile im Backtrace"
    routine = re.sub(r"^__\w+?_MOD_", "", ort.group(1))
    return f"{m.group(1)} in {Path(ort.group(2)).name}:{ort.group(3)} ({routine})"


def lauf(fall, job, arbeit, palmrun, kerne, nr, konfig) -> tuple[int, str, float]:
    log = job / f"palmrun_ausgabe_{nr:02d}.log"
    a = time.time()
    with log.open("w") as f:
        rc = subprocess.run([palmrun, "-r", fall, "-c", konfig, "-a", "d3#", "-X", str(kerne), "-v", "-z"],
                            cwd=arbeit, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT).returncode
    text = log.read_text(errors="replace")
    stdout = sorted((job / "MONITORING").glob(f"{fall}_stdout*"), key=lambda p: p.stat().st_mtime)
    if stdout and stdout[-1].stat().st_mtime >= a:
        text += "\n" + stdout[-1].read_text(errors="replace")
    return rc, text, time.time() - a


def bericht(job: Path, fall: str) -> None:
    from netCDF4 import Dataset
    gesamt, je = 0, {}
    print("\nAusgabedateien:")
    for d in sorted((job / "OUTPUT").glob(f"{fall}_*")):
        groesse = d.stat().st_size
        gesamt += groesse
        print(f"  {d.name}: {groesse / 2**20:.1f} MiB")
        if d.suffix != ".nc":
            continue
        try:
            with Dataset(d) as nc:
                for n, v in nc.variables.items():
                    if "time" in v.dimensions and v.ndim >= 2:
                        je[(d.name.split(fall + "_", 1)[1].split(".")[0], n)] = v.size * v.dtype.itemsize
        except OSError as e:
            print(f"    nicht lesbar: {e}")
    print(f"  zusammen {gesamt / 2**30:.2f} GiB")
    print("\nSpeicher je Größe (unkomprimiert, alle Ausgabezeiten), größte zuerst:")
    for (art, n), b in sorted(je.items(), key=lambda x: -x[1]):
        print(f"  {art:14s} {n:34s} {b / 2**20:9.1f} MiB")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("fall"); ap.add_argument("--job", type=Path, required=True)
    ap.add_argument("--palm-arbeit", type=Path, required=True); ap.add_argument("--palmrun", required=True)
    ap.add_argument("--kerne", type=int, default=4); ap.add_argument("--auswahl", default="standard")
    ap.add_argument("--intervall", type=float, default=60.0)
    ap.add_argument("--netcdf-format", type=int, default=0, choices=(0, 2, 5, 6),
                    help="netcdf_data_format; 0 = PALM-Vorgabe (2). Die Flächenausgabe schreibt unabhängig davon parallel")
    ap.add_argument("--konfig", default="gfortran_parallel",
                    help="PALM-Konfiguration (palmrun -c); die Flächenausgabe braucht paralleles NetCDF (install/02b_palm_parallel.sh)")
    a = ap.parse_args()
    p3d = a.job / "INPUT" / f"{a.fall}_p3d"
    pflanzen = "&plant_canopy_parameters" in p3d.read_text(encoding="utf-8")
    katalog = pa.auswahl(a.auswahl, pflanzen=pflanzen)
    if not pflanzen:
        print("Fall ohne Pflanzenmodell (keine Kronenzellen): pcm_*-Größen nicht geprüft")
    weg = []
    for nr in range(VERSUCHE):
        p3d_setzen(p3d, katalog, a.intervall, a.netcdf_format or None)
        print(f"Versuch {nr}: {len(pa.data_output(katalog))} Einträge data_output, "
              f"{len(katalog['flaechen'])} Oberflächengrößen", flush=True)
        rc, text, dauer = lauf(a.fall, a.job, a.palm_arbeit, a.palmrun, a.kerne, nr, a.konfig)
        if "palmrun finished" in text and "palmrun crashed" not in text and not rc:
            print(f"PALM lief durch ({dauer / 60:.1f} min)")
            break
        fund = abgelehnt(text, katalog)
        if not fund or not fund[0]:
            signal = laufzeitfehler(text)
            meldung = fund[1] if fund else (f"Laufzeitfehler {signal}" if signal
                                            else "keine Fehlermeldung gefunden")
            print(f"PALM abgebrochen ohne zuordenbare Größe ({dauer / 60:.1f} min); Meldung:\n  {meldung}\n"
                  f"  Protokoll: {a.job / f'palmrun_ausgabe_{nr:02d}.log'}")
            break
        for art, g in sorted(fund[0]):
            katalog[art].remove(g)
            weg.append((art, g, fund[1]))
            print(f"  abgelehnt: {art} {g}")
    else:
        print(f"nach {VERSUCHE} Versuchen abgebrochen")
    print("\nAngenommen:")
    for art in ("3d", "xy", "flaechen"):
        print(f"  {art} ({len(katalog[art])}): {', '.join(katalog[art])}")
    print("\nAbgelehnt mit PALM-Meldung:")
    for art, g, text in weg:
        print(f"  {art} {g}: {text}")
    bericht(a.job, a.fall)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
