#!/usr/bin/env python3
"""Bodenschnitt (xy, Oberfläche) eines PALM-Laufs als Karten zeichnen.

Aufruf: python3 karte_bodenschnitt.py <xy.nc> <ausgabe.png> [--stunden 6 12 15 0]
Zeiten sind Stunden UTC des letzten Modelltags (Spinup-Ausgabe).
"""
from __future__ import annotations

import argparse

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from cdf_lesen import CDF


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("nc"); ap.add_argument("png")
    ap.add_argument("--stunden", type=float, nargs="+", default=[6, 12, 15, 0])
    ap.add_argument("--titel", default="")
    a = ap.parse_args()
    c = CDF(a.nc)
    t = c["time"]; std = np.round((t / 3600) % 24, 2)
    T = c["tsurf*_xy"][:, 0] - 273.15
    SW = c["rad_sw_in*_xy"][:, 0]
    x, y = c["x"], c["y"]
    idx = [int(np.argmin(np.abs(std - s))) for s in a.stunden]
    vmin, vmax = np.nanpercentile(T[idx], 1), np.nanpercentile(T[idx], 99)
    fig, ax = plt.subplots(2, len(idx), figsize=(4.2 * len(idx), 8.4), constrained_layout=True)
    ext = [x[0] - 0.5 * (x[1] - x[0]), x[-1] + 0.5 * (x[1] - x[0]), y[0] - 0.5 * (y[1] - y[0]), y[-1] + 0.5 * (y[1] - y[0])]
    for j, i in enumerate(idx):
        im = ax[0, j].imshow(T[i], origin="lower", extent=ext, cmap="inferno", vmin=vmin, vmax=vmax)
        ax[0, j].set_title(f"Oberflächentemperatur {std[i]:04.1f} UTC")
        im2 = ax[1, j].imshow(SW[i], origin="lower", extent=ext, cmap="cividis", vmin=0, vmax=max(1.0, np.nanmax(SW)))
        ax[1, j].set_title(f"kurzwellige Einstrahlung {std[i]:04.1f} UTC")
        for k in (0, 1):
            ax[k, j].set_xlabel("x [m]"); ax[k, j].set_ylabel("y [m]")
    fig.colorbar(im, ax=ax[0, :], label="°C", shrink=0.8)
    fig.colorbar(im2, ax=ax[1, :], label="W/m²", shrink=0.8)
    if a.titel:
        fig.suptitle(a.titel)
    fig.savefig(a.png, dpi=110)
    print(a.png)


if __name__ == "__main__":
    main()
