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


def p3d_setzen(p3d: Path, a: dict, intervall: float) -> None:
    t = p3d.read_text(encoding="utf-8")
    zeilen, aus, im_block = t.splitlines(), [], False
    for z in zeilen:
        if re.match(r"^\s*data_output\s*=", z):
            im_block = True
            aus.append(pa.namelist_data_output(a))
            continue
        if im_block:
            if re.match(r"^\s*'", z):                 # Fortsetzungszeile der alten Liste
                continue
            im_block = False
        aus.append(z)
    t = "\n".join(aus) + "\n"
    t = re.sub(r"\n &surface_data_output_parameters\n.*?\n /\n", "\n", t, flags=re.S)
    if "mrt_nlevels" not in t:                       # rtm_mrt* braucht mrt_nlevels > 0 (RAD0006)
        dz = float(re.search(r"\bdz\s*=\s*([0-9.]+)", t).group(1))
        t = t.replace(" &radiation_parameters\n", " &radiation_parameters\n    mrt_nlevels          = 1,\n"
                      f"    mrt_minlevel         = {int(1.099 / dz)},\n    mrt_include_sw       = .T.,\n", 1)
    p3d.write_text(t.rstrip("\n") + "\n" + pa.namelist_flaechen(a, intervall), encoding="utf-8")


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


def lauf(fall, job, arbeit, palmrun, kerne, nr) -> tuple[int, str, float]:
    log = job / f"palmrun_ausgabe_{nr:02d}.log"
    a = time.time()
    with log.open("w") as f:
        rc = subprocess.run([palmrun, "-r", fall, "-c", "gfortran_default", "-a", "d3#", "-X", str(kerne), "-v", "-z"],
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
    a = ap.parse_args()
    p3d = a.job / "INPUT" / f"{a.fall}_p3d"
    pflanzen = "&plant_canopy_parameters" in p3d.read_text(encoding="utf-8")
    katalog = pa.auswahl(a.auswahl, pflanzen=pflanzen)
    if not pflanzen:
        print("Fall ohne Pflanzenmodell (keine Kronenzellen): pcm_*-Größen nicht geprüft")
    weg = []
    for nr in range(VERSUCHE):
        p3d_setzen(p3d, katalog, a.intervall)
        print(f"Versuch {nr}: {len(pa.data_output(katalog))} Einträge data_output, "
              f"{len(katalog['flaechen'])} Oberflächengrößen", flush=True)
        rc, text, dauer = lauf(a.fall, a.job, a.palm_arbeit, a.palmrun, a.kerne, nr)
        if "palmrun finished" in text and "palmrun crashed" not in text and not rc:
            print(f"PALM lief durch ({dauer / 60:.1f} min)")
            break
        fund = abgelehnt(text, katalog)
        if not fund or not fund[0]:
            print(f"PALM abgebrochen ohne zuordenbare Größe ({dauer / 60:.1f} min); Meldung:\n  "
                  + (fund[1] if fund else "keine Fehlermeldung gefunden, siehe palmrun_ausgabe_*.log"))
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
