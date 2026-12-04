#!/usr/bin/env python3
"""Vergleich Puffer Stufe 1 gegen Stufe 2 im Kern (Originalhof).

Die Vorgabefälle vom 11.11.2026 sind gelöscht (14.11.2026); für neue Fälle die Namen angeben.

Liest aus beiden Läufen die xy-Ausgabe, schneidet mit der Kernmaske den
Originalhof aus und vergleicht:

* Θ, u, v: Mittel über das letzte Mittelungsintervall (Datei *_av_xy, Variablen theta_xy, u_xy, v_xy), in zu(2) = 1,5 m
* T_mrt, UTCI: Momentanwert der BIO-Ausgabe am Ende (bio_*_xy, interne BIO-Höhe)

Schwellen (Projektentscheidung 11.11.2026): mittlere absolute Abweichung im Kern
Θ < 0,2 K, Windbetrag < 0,1 m/s, T_mrt < 1 K, UTCI < 1 K.

Aufruf (in einer Umgebung mit netCDF4):
  python3 vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS --a kc_tag_v1 --b kc_tag_v2
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

SCHWELLEN = {"theta": 0.2, "wind": 0.1, "bio_mrt": 1.0, "bio_utci": 1.0}


def lade(job: Path, fall: str) -> dict:
    kern = np.load(job / f"{fall}_kern.npy")
    out = job / "OUTPUT"
    av = Dataset(sorted(out.glob(f"{fall}_av_xy*.nc"))[-1])
    xy = Dataset(sorted(out.glob(f"{fall}_xy*.nc"))[-1])

    def schnitt(nc, name, k=None):
        v = nc[name]
        a = np.ma.filled(v[-1], np.nan).astype(float)          # letzter Zeitpunkt
        if a.ndim == 3:
            a = a[k if k is not None else 0]
        if a.shape != kern.shape:                               # u/v ggf. versetzt
            a = a[: kern.shape[0], : kern.shape[1]]
        ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
        return a[kern].reshape(ny, nx)

    zu = av["zu_xy"][:]
    k15 = int(np.argmin(abs(zu - 1.5)))
    d = {"zu": float(zu[k15]),
         "theta": schnitt(av, "theta_xy", k15),
         "u": schnitt(av, "u_xy", k15),
         "v": schnitt(av, "v_xy", k15)}
    d["wind"] = np.hypot(d["u"], d["v"])
    for name in ("bio_mrt*_xy", "bio_utci*_xy"):
        if name in xy.variables:
            d[name.split("*")[0]] = schnitt(xy, name)
    d["zeit_av"] = float(av["time"][-1]); d["zeit_xy"] = float(xy["time"][-1])
    av.close(); xy.close()
    return d


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--a", default="kc_tag_v1")
    ap.add_argument("--b", default="kc_tag_v2")
    a = ap.parse_args()
    jobs = Path(a.jobs).expanduser()
    A, B = lade(jobs / a.a, a.a), lade(jobs / a.b, a.b)
    print(f"Kern {A['theta'].shape}, Höhe {A['zu']:.2f} m, Zeit av {A['zeit_av']:.0f} s / xy {A['zeit_xy']:.0f} s")
    ergebnis = {}
    for g, schwelle in SCHWELLEN.items():
        if g not in A or g not in B:
            print(f"{g:9s}: fehlt in der Ausgabe"); continue
        diff = B[g] - A[g]
        mae = float(np.nanmean(np.abs(diff)))
        ergebnis[g] = dict(mittel_a=float(np.nanmean(A[g])), mittel_b=float(np.nanmean(B[g])),
                           mittlere_abs_abweichung=mae, p95_abs=float(np.nanpercentile(np.abs(diff), 95)),
                           schwelle=schwelle, bestanden=mae < schwelle)
        e = ergebnis[g]
        print(f"{g:9s}: A {e['mittel_a']:8.3f}  B {e['mittel_b']:8.3f}  |B-A| mittel {mae:6.3f}  "
              f"P95 {e['p95_abs']:6.3f}  Schwelle {schwelle}  -> {'ok' if e['bestanden'] else 'NICHT ok'}")
    ziel = jobs / f"vergleich_{a.a}_{a.b}.json"
    ziel.write_text(json.dumps(ergebnis, indent=2))
    print(f"gespeichert: {ziel}")


if __name__ == "__main__":
    main()
