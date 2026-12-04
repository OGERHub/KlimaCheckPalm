#!/usr/bin/env python3
"""Build the report figures from the recorded comparison evidence."""

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.colors import TwoSlopeNorm
from matplotlib.patches import FancyBboxPatch, Rectangle
import numpy as np


INK = "#143241"
MUTED = "#45616b"
TEAL = "#006c73"
ORANGE = "#ad501e"
LIGHT = "#e9f4f3"
GREY = "#e9edee"


def setup():
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9,
        "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#a8b7bc", "pdf.fonttype": 42,
    })


def workflow(out, language):
    fig, ax = plt.subplots(figsize=(9.0, 3.25))
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")
    positions = [(.015, .57), (.345, .57), (.675, .57), (.675, .11), (.345, .11), (.015, .11)]
    labels = {
        "en": [
            ("Site data", "Geodata and documented\nassumptions"),
            ("Site package", "Gridded baseline\nand coordinate reference"),
            ("Scenario", "Recorded changes\nto the baseline"),
            ("Frozen case", "Weather, PALM inputs,\ngrid and run settings"),
            ("PALM run", "Surface mode or LES,\nstored model outputs"),
            ("Results", "Maps, time series,\nreport and export"),
        ],
        "de": [
            ("Standortdaten", "Geodaten und dokumentierte\nAnnahmen"),
            ("Standortpaket", "Gerasterter Ist-Zustand\nund Raumbezug"),
            ("Szenario", "Dokumentierte Maßnahmen\nam selben Standort"),
            ("Rechenfall", "Wetter, PALM-Eingaben,\nGitter und Konfiguration"),
            ("PALM-Lauf", "Oberflächenmodus oder LES,\ngespeicherte Ausgaben"),
            ("Ergebnisse", "Karten, Zeitreihen,\nBericht und Export"),
        ],
    }
    boxes = [(*position, *label) for position, label in zip(positions, labels[language])]
    width, height = .30, .30
    for x, y, title, caption in boxes:
        ax.add_patch(FancyBboxPatch(
            (x, y), width, height, boxstyle="round,pad=0.005,rounding_size=0.015",
            linewidth=.8, edgecolor="#a4bdc2", facecolor=LIGHT,
        ))
        ax.text(x + .018, y + .20, title, weight="bold", fontsize=12)
        ax.text(x + .018, y + .047, caption, color=MUTED, fontsize=9.5, linespacing=1.35)
    for start, end in zip(boxes, boxes[1:]):
        x, y = start[:2]
        u, v = end[:2]
        if x == u:
            a, b = (x + width/2, y - .013), (u + width/2, v + height + .014)
        elif u > x:
            a, b = (x + width + .005, y + height/2), (u - .005, v + height/2)
        else:
            a, b = (x - .005, y + height/2), (u + width + .005, v + height/2)
        ax.annotate("", xy=b, xytext=a, arrowprops={"arrowstyle": "->", "lw": 1.25, "color": TEAL, "shrinkA": 0, "shrinkB": 0})
    fig.savefig(out / "workflow.pdf")
    plt.close(fig)


def maps(arrays, out, language):
    with np.load(arrays, allow_pickle=False) as data:
        a, b, footprint, dx = data["baseline"], data["intervention"], data["footprint"], float(data["dx"])
    ny, nx = a.shape
    extent = (0, nx * dx, 0, ny * dx)
    y, x = np.where(footprint)
    treatment = ((x.min() * dx, (ny - y.max() - 1) * dx), (x.max() - x.min() + 1) * dx, (y.max() - y.min() + 1) * dx)
    limit = max(1., float(np.ceil(np.nanmax(abs(a - b)))))
    absolute = plt.get_cmap("inferno").with_extremes(bad=GREY)
    difference = plt.get_cmap("RdBu").with_extremes(bad=GREY)
    lo = float(5 * np.floor(min(np.nanmin(a), np.nanmin(b)) / 5))
    hi = float(5 * np.ceil(max(np.nanmax(a), np.nanmax(b)) / 5))
    fig, axes = plt.subplots(1, 3, figsize=(9.3, 4.65))
    fig.subplots_adjust(left=.077, right=.985, bottom=.254, top=.91, wspace=.17)
    plot = [
        axes[0].imshow(a, cmap=absolute, vmin=lo, vmax=hi, extent=extent, origin="upper", interpolation="nearest"),
        axes[1].imshow(b, cmap=absolute, vmin=lo, vmax=hi, extent=extent, origin="upper", interpolation="nearest"),
        axes[2].imshow(a - b, cmap=difference, norm=TwoSlopeNorm(0, vmin=-limit, vmax=limit), extent=extent, origin="upper", interpolation="nearest"),
    ]
    titles = {
        "en": ("Baseline", "Paving replaced by grass", "Baseline − intervention"),
        "de": ("Ist-Zustand", "Rasen statt Pflaster", "Ist − Soll"),
    }
    for ax, title in zip(axes, titles[language]):
        ax.set_title(title, fontsize=9.5, fontweight="bold")
        ax.set(xticks=[0, 100, 200], yticks=[0, 100, 200, 300])
        ax.add_patch(Rectangle(*treatment, fill=False, edgecolor="#eeeeee", linewidth=1.8))
        ax.add_patch(Rectangle(*treatment, fill=False, edgecolor=INK, linewidth=.85, linestyle="--"))
        for spine in ax.spines.values():
            spine.set_visible(True)
    german = language == "de"
    axes[0].set_ylabel("Nordabstand im Kern (m)" if german else "North of core origin (m)")
    for ax in axes[1:]:
        ax.tick_params(labelleft=False)
    fig.text(.51, .179, "Ostabstand im Kern (m)" if german else "East of core origin (m)", ha="center")
    c1 = fig.add_axes((.11, .095, .49, .024))
    c2 = fig.add_axes((.705, .095, .24, .024))
    fig.colorbar(plot[0], cax=c1, orientation="horizontal",
                 label="Oberflächentemperatur (°C)" if german else "Surface temperature (°C)")
    fig.colorbar(plot[-1], cax=c2, orientation="horizontal",
                 label="Temperaturdifferenz (K)" if german else "Temperature difference (K)")
    # Store the raster colours directly in the PDF so the sparse difference grid
    # retains its geometry when a PDF viewer decodes the image.
    with matplotlib.rc_context({"pdf.compression": 0}):
        fig.savefig(out / "surface-comparison.pdf")
    plt.close(fig)


def daily_cycle(evidence, out, language):
    data = np.genfromtxt(evidence / "steinmuehle-daytime.csv", delimiter=",", names=True)
    time = data["model_local_h"]
    a, b = data["baseline_surface_degC"], data["intervention_surface_degC"]
    fig, ax = plt.subplots(figsize=(8.9, 3.45), layout="constrained")
    ax.axvline(15, linewidth=.9, color="#849a9f", linestyle=":", zorder=1)
    german = language == "de"
    ax.plot(time, a, "-o", ms=3.0, color=ORANGE, label="Ist-Zustand" if german else "Baseline")
    ax.plot(time, b, "--s", ms=2.7, color=TEAL, label="Rasen statt Pflaster" if german else "Paving replaced by grass")
    ax.set(xlabel="Modellortszeit" if german else "Model local time",
           ylabel="Mittlere Oberflächentemperatur (°C)" if german else "Mean surface temperature (°C)",
           xlim=(8.9, 18.1))
    ax.set_xticks(np.arange(9, 19, 1), [f"{h:02d}:00" for h in range(9, 19)])
    ax.grid(axis="y", color=GREY, linewidth=.8)
    ax.set_axisbelow(True)
    ax.legend(loc="upper left", frameon=False, ncol=2)
    fig.savefig(out / "daytime-cycle.pdf")
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--arrays", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--language", choices=("de", "en"), default="en")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    setup()
    workflow(args.out, args.language)
    maps(args.arrays, args.out, args.language)
    daily_cycle(args.evidence, args.out, args.language)


if __name__ == "__main__":
    main()
