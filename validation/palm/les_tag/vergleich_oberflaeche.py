#!/usr/bin/env python3
"""Vergleich Oberflächenmodus (Vorlauf, kc_ofl_v1) gegen LES-Tagesfall (kc_tag_v1) im Kern.

Die Vorgabefälle vom 11.11.2026 sind gelöscht (14.11.2026); für neue Fälle die Namen angeben.

Beide Fälle haben denselben statischen Treiber, Ort und Tag. kc_ofl_v1 endet mit
dem Vorlauf um 13 Uhr Ortszeit (end_time = 0, Ausgabe während des Vorlaufs);
kc_tag_v1 rechnet LES von 12 bis 13 Uhr. Verglichen wird um 13 Uhr Ortszeit:
ofl = Ausgabezeit nächst t = 0, tag = Ausgabezeit nächst t = (13 − von) h.

Was der Vorlauf vorgibt (PALM 25.10.1, time_integration_spinup.f90, Zeile 270 ff.):
  Lufttemperatur nur in den Zellen über Oberflächen, pt = spinup_pt_mean
  + spinup_pt_amplitude · cos(Zenitwinkel), um 1 h verzögert. Keine Strömung.
BIO wird im Vorlauf nicht berechnet: bio_calculate_thermal_index_maps wird nur in
time_integration.f90 (Zeile 1334 und 1537) aufgerufen, nicht im Vorlauf. Die
BIO-Ausgabe von kc_ofl_v1 wird deshalb nur auf Inhalt geprüft, nicht verglichen.

Verglichen werden die Oberflächengrößen tsurf*, rad_net*, shf*, qsws* und Θ in der
untersten Ausgabehöhe (Momentanwerte der xy-Datei).

Aufruf:  python3 vergleich_oberflaeche.py --jobs ~/dev/_palm_runs/JOBS --ofl kc_ofl_v1 --tag kc_tag_v1
Rauschen zwischen zwei LES-Läufen derselben Szene (Größenordnung zufälliger Unterschiede):
         python3 vergleich_oberflaeche.py --jobs ... --ofl kc_tag_v1_ow --zeit-ofl 3600 --tag kc_tag_v1
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from netCDF4 import Dataset

OBERFLAECHE = ("tsurf*_xy", "shf*_xy", "qsws*_xy", "rad_net*_xy")
BIO = ("bio_mrt*_xy", "bio_utci*_xy")


def kernfeld(nc, name, it, kern, k=0):
    a = np.ma.filled(nc[name][it], np.nan).astype(float)
    if a.ndim == 3:
        a = a[k]
    a = a[: kern.shape[0], : kern.shape[1]]
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    f = a[kern].reshape(ny, nx)
    f[np.abs(f) > 1e5] = np.nan
    return f


def zeitindex(nc, ziel):
    t = np.asarray(nc["time"][:], float)
    i = int(np.argmin(np.abs(t - ziel)))
    return i, float(t[i])


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--jobs", required=True)
    ap.add_argument("--ofl", default="kc_ofl_v1")
    ap.add_argument("--tag", default="kc_tag_v1")
    ap.add_argument("--stunde", type=float, default=13.0, help="Vergleichszeit Ortszeit")
    ap.add_argument("--zeit-ofl", type=float, default=0.0,
                    help="Ausgabezeit des ersten Falls in s; 3600 für einen zweiten LES-Fall (Rauschabschätzung)")
    ap.add_argument("--tag-von", type=float, default=12.0, help="LES-Beginn des Tagesfalls, Ortszeit")
    a = ap.parse_args()
    jobs = Path(a.jobs).expanduser()
    kern_o = np.load(jobs / a.ofl / f"{a.ofl}_kern.npy")
    kern_t = np.load(jobs / a.tag / f"{a.tag}_kern.npy")
    if kern_o.shape != kern_t.shape or not np.array_equal(kern_o, kern_t):
        raise SystemExit("Kernmasken verschieden: Fälle nicht auf demselben Gitter")
    o = Dataset(sorted((jobs / a.ofl / "OUTPUT").glob(f"{a.ofl}_xy*.nc"))[-1])
    t = Dataset(sorted((jobs / a.tag / "OUTPUT").glob(f"{a.tag}_xy*.nc"))[-1])
    io, to = zeitindex(o, a.zeit_ofl)
    it, tt = zeitindex(t, (a.stunde - a.tag_von) * 3600.0)
    print(f"Kern {kern_o.sum()} Zellen; ofl t = {to:.0f} s (Ziel {a.zeit_ofl:.0f}), tag t = {tt:.0f} s "
          f"(Ziel {(a.stunde - a.tag_von) * 3600:.0f})")
    if abs(to - a.zeit_ofl) > 900 or abs(tt - (a.stunde - a.tag_von) * 3600) > 900:
        print("WARNUNG: Ausgabezeit liegt mehr als 15 min neben der Vergleichszeit")
    erg = {"zeit_ofl_s": to, "zeit_tag_s": tt, "groessen": {}, "bio_ofl": {}}
    namen = [n for n in OBERFLAECHE if n in o.variables and n in t.variables] + ["theta_xy"]
    for n in namen:
        A, B = kernfeld(o, n, io, kern_o), kernfeld(t, n, it, kern_t)
        d = B - A
        e = dict(ofl=float(np.nanmean(A)), tag=float(np.nanmean(B)), tag_minus_ofl=float(np.nanmean(d)),
                 mittlere_abs_abweichung=float(np.nanmean(np.abs(d))),
                 p95_abs=float(np.nanpercentile(np.abs(d), 95)))
        if n == "theta_xy":
            e["hoehe_m"] = float(o["zu_xy"][0])
        erg["groessen"][n] = e
        print(f"{n:12s} ofl {e['ofl']:9.3f}  tag {e['tag']:9.3f}  tag−ofl {e['tag_minus_ofl']:+8.3f}  "
              f"|Δ| {e['mittlere_abs_abweichung']:7.3f}  P95 {e['p95_abs']:7.3f}")
    for n in BIO:
        if n not in o.variables:
            continue
        A = kernfeld(o, n, io, kern_o)
        w = A[np.isfinite(A)]
        info = dict(gueltige_zellen=int(w.size), min=float(w.min()) if w.size else None,
                    max=float(w.max()) if w.size else None)
        erg["bio_ofl"][n] = info
        if a.zeit_ofl <= 0:                               # Vorlauf: BIO nicht berechnet
            print(f"{n:12s} im Vorlauf: {info}  (nicht berechnet, siehe Kopf)")
        elif n in t.variables and w.size:                 # zwei LES-Fälle: BIO vergleichen
            B = kernfeld(t, n, it, kern_t)
            d = B - A
            e = dict(ofl=float(np.nanmean(A)), tag=float(np.nanmean(B)), tag_minus_ofl=float(np.nanmean(d)),
                     mittlere_abs_abweichung=float(np.nanmean(np.abs(d))),
                     p95_abs=float(np.nanpercentile(np.abs(d), 95)))
            erg["groessen"][n] = e
            print(f"{n:12s} ofl {e['ofl']:9.3f}  tag {e['tag']:9.3f}  tag−ofl {e['tag_minus_ofl']:+8.3f}  "
                  f"|Δ| {e['mittlere_abs_abweichung']:7.3f}  P95 {e['p95_abs']:7.3f}")
    o.close(); t.close()
    ziel = jobs / f"vergleich_{a.ofl}_{a.tag}.json"
    ziel.write_text(json.dumps(erg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("gespeichert:", ziel)


if __name__ == "__main__":
    main()
