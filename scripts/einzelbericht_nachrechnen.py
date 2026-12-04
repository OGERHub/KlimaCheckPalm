"""Kennzahlen eines Einzelberichts unabhängig aus den NetCDF-Rohdaten nachrechnen (Abnahme Schicht 3).

Liest nur das JSON des Berichts und die darin belegten Dateien, nicht ergebnisse.py. Geprüft werden Zellzahl
und Mittel je Ausgabeindex für tsurf, bio_mrt, ta2m, theta und wind; UTCI hängt an klimacheck_core.komfort
und wird hier nicht nachgerechnet.

  python3 scripts/einzelbericht_nachrechnen.py <bericht.json> <jobordner>
"""
import json
import sys
from pathlib import Path

import numpy as np
from netCDF4 import Dataset


def werte(job: Path, menge: dict, kern: np.ndarray, i: int) -> np.ndarray:
    def lesen(eingang, index):
        with Dataset(job / eingang["source"]["path"]) as nc:
            zeiten = np.asarray(nc["time"][:], dtype=float)
            ziel = menge["times"][i]["time"]["time_s"]
            j = int(np.argmin(np.abs(zeiten - ziel))) if ziel is not None else i
            a = np.ma.filled(nc[eingang["variable"]][j], np.nan).astype(float)
        if a.ndim == 3 and index is not None:
            a = a[index]
        elif a.ndim == 3 and eingang["variable"] != "rtm_mrt":
            a = a[0]
        a[np.abs(a) > 1e5] = np.nan
        return a

    if "inputs" not in menge:
        a = lesen({"source": menge["output"], "variable": menge["variable"]}, None)
        if menge["variable"] == "rtm_mrt":
            a = np.where(a > 100.0, a, -np.inf).max(axis=0)
            a[~np.isfinite(a)] = np.nan
        a = a[: kern.shape[0], : kern.shape[1]][kern]
        return a - 273.15 if menge["variable"] in ("tsurf*_xy", "rtm_mrt") else a
    e = {x["variable"] + ("" if x["level_index"] is None else f"[{x['level_index']}]"): x for x in menge["inputs"]}
    if menge["method"] == "surface_prescribed" and "antrieb.wind_10m" in e:
        fall = json.loads((job / e["antrieb.wind_10m"]["source"]["path"]).read_text(encoding="utf-8"))
        return np.full(int(kern.sum()), float(fall["antrieb"]["wind_10m"]))
    if "theta_xy[0]" in e and menge["method"] == "surface_prescribed":
        a = lesen(e["theta_xy[0]"], 0)[: kern.shape[0], : kern.shape[1]][kern] - 273.15
        return np.where(np.isfinite(a), a, np.nanmedian(a))
    roh = {n: lesen(x, x["level_index"])[: kern.shape[0] + 1, : kern.shape[1] + 1] for n, x in e.items()}
    if menge["method"] == "masked_above_ground" and "theta[1]" in roh and len(roh) == 1:
        return roh["theta[1]"][: kern.shape[0], : kern.shape[1]][kern] - 273.15
    if menge["method"] == "masked_above_ground" and "u[1]" in roh:
        u, v = roh["u[1]"], roh["v[1]"]
        uc = 0.5 * (u + np.roll(u, -1, axis=1))
        vc = 0.5 * (v + np.roll(v, -1, axis=0))
        wc = 0.5 * (roh["w[0]"] + roh["w[1]"]) if "w[1]" in roh else 0.0
        return np.sqrt(uc ** 2 + vc ** 2 + wc ** 2)[: kern.shape[0], : kern.shape[1]][kern]
    raise SystemExit(f"Weg nicht abgedeckt: {menge['method']} {sorted(e)}")


def main(bericht: Path, job: Path) -> int:
    daten = json.loads(bericht.read_text(encoding="utf-8"))
    fehler = 0
    for name, menge in daten["metrics"]["quantities"].items():
        if menge is None or name == "utci":
            continue
        kern = np.load(job / menge["core_mask"]["path"])
        for i, probe in enumerate(menge["times"]):
            v = werte(job, menge, kern, i)
            v = v[np.isfinite(v)]
            stat = probe["statistics"] or {"cell_count": 0, "mean": float("nan")}
            gut = v.size == stat["cell_count"] and (v.size == 0 or abs(float(v.mean()) - stat["mean"]) < 1e-6)
            fehler += not gut
            if not gut or i == len(menge["times"]) - 1:
                print(f"{name:8s} {i:3d} n={v.size}/{stat['cell_count']} mittel={v.mean() if v.size else float('nan'):.6f}/{stat['mean']:.6f} {'ok' if gut else 'ABWEICHUNG'}")
    print("Abweichungen:", fehler)
    return 1 if fehler else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
