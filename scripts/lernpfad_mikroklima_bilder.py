"""Reproduce the two-language, schematic figures for the microclimate learning path."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle


ZIEL = Path(__file__).resolve().parents[1] / "web/klimacheck_web/static/lernpfad-illustrationen"
TINT = "#193b42"
TEAL = "#18766d"
ORANGE = "#ad4929"
GRAU = "#63797c"
PAPIER = "#f4f8f6"

BESCHRIFTUNG = {
    "de": {
        "sensor": ["Sensor und Modellzelle", "Luftsensor", "2 m über Grund", "IR-Messung", "Sichtfeld", "Modellzelle", "Gelände"],
        "zeit": ["Derselbe Zeitpunkt und dasselbe Mittelungsfenster", "Praktikum (UTC+02)", "Gemeinsame UTC-Achse",
                 "PALM-Ortszeit (hier UTC+01)", "30-min-Mittel bis zum Zeitstempel", "Schema, keine Messdaten"],
        "vergleich": ["Vorzeichen der Abweichung prüfen", "Beobachtung", "Modell", "Modell wärmer",
                      "Modell kühler", "Uhrzeit (UTC)", "Temperatur (°C)", "Synthetische Beispielwerte"],
    },
    "en": {
        "sensor": ["Sensor and model cell", "Air sensor", "2 m above ground", "Infrared measurement", "Field of view", "Model cell", "Ground"],
        "zeit": ["The same instant and averaging window", "Fieldwork (UTC+02)", "Shared UTC axis",
                 "PALM local time (here UTC+01)", "30 min mean ending at the timestamp", "Schematic, no field observations"],
        "vergleich": ["Read the sign of the difference", "Observation", "Model", "Model warmer",
                      "Model cooler", "Time (UTC)", "Temperature (°C)", "Synthetic example values"],
    },
}


def speichern(figur, grafik, sprache):
    figur.savefig(ZIEL / f"{grafik}.{sprache}.png", dpi=150, bbox_inches="tight", pad_inches=.18)
    plt.close(figur)


def sensor(sprache):
    titel, luft, hoehe, ir, sicht, zelle, boden = BESCHRIFTUNG[sprache]["sensor"]
    fig, ax = plt.subplots(figsize=(8, 3.8), facecolor=PAPIER)
    ax.set_facecolor(PAPIER)
    ax.set_title(titel, loc="left", fontweight="bold", color=TINT)
    ax.set(xlim=(0, 10), ylim=(-.9, 3.35))
    ax.axis("off")
    ax.add_patch(Rectangle((.5, -.43), 9, .43, facecolor="#c5ba9d", edgecolor="none"))
    ax.add_patch(Rectangle((5.75, -.43), 2.5, .47, facecolor="#de8f69", alpha=.6, edgecolor=ORANGE))
    ax.plot([.5, 9.5], [0, 0], color=TINT)
    ax.text(.65, -.26, boden, va="center", color=TINT)
    ax.text(7, -.24, zelle, ha="center", va="center", color=TINT)
    ax.plot([2.3, 2.3], [0, 1.94], color=GRAU, linewidth=4)
    for y in [1.93, 2.04, 2.15]:
        ax.plot([2.1, 2.5], [y, y], color=TEAL, linewidth=4, solid_capstyle="round")
    ax.text(2.3, 2.45, luft, color=TEAL, ha="center", fontweight="bold")
    ax.annotate("", (3.15, 2.04), (3.15, 0), arrowprops={"arrowstyle": "<->", "color": GRAU})
    ax.text(3.35, 1.02, hoehe, va="center", color=TINT)
    ax.plot([5.4, 5.4], [0, 2.0], color=GRAU, linewidth=3)
    ax.add_patch(Polygon([[5.46, 1.95], [6.8, 0], [7.6, 0]], closed=True,
                         facecolor="#fbcbac", edgecolor=ORANGE, alpha=.7, linestyle="--"))
    ax.plot([5.2, 5.6], [2.12, 1.83], color=ORANGE, linewidth=7, solid_capstyle="round")
    ax.text(5.5, 2.45, ir, color=ORANGE, ha="center", fontweight="bold")
    ax.text(7.5, .52, sicht, color=ORANGE, va="center")
    speichern(fig, "kursesensor", sprache)


def zeit(sprache):
    titel, praktikum, utc, palm, mittel, schema = BESCHRIFTUNG[sprache]["zeit"]
    fig, ax = plt.subplots(figsize=(8, 3.55), facecolor=PAPIER)
    ax.set_facecolor(PAPIER)
    ax.set_title(titel, color=TINT, loc="left", fontweight="bold", pad=15)
    ax.set(xlim=(0, 10), ylim=(-.15, 3.45))
    ax.axis("off")
    for x in (4.8, 6.8, 8.8):
        ax.plot([x, x], [.48, 3.10], linestyle=":", color=GRAU, linewidth=1)
    for y, name, stunden in ((2.85, praktikum, ("14:00", "14:30", "15:00")),
                              (1.85, utc, ("12:00", "12:30", "13:00")),
                              (.85, palm, ("13:00", "13:30", "14:00"))):
        ax.text(.18, y, name, color=TINT, va="center")
        ax.plot([4.3, 9.25], [y-.22, y-.22], color=GRAU, linewidth=1.3)
        ax.plot([4.8, 6.8], [y-.22, y-.22], color=TEAL, linewidth=5)
        ax.scatter([6.8], [y-.22], color=ORANGE, zorder=4, s=35)
        for x, uhr in zip((4.8, 6.8, 8.8), stunden):
            ax.text(x, y, uhr, color=TINT, ha="center", fontweight="bold" if x == 6.8 else "normal")
    ax.text(.18, .10, schema, color=GRAU, fontsize=9)
    ax.text(4.35, .10, mittel, color=TEAL, fontsize=9)
    speichern(fig, "kurszeit", sprache)


def vergleich(sprache):
    titel, beob, modell, mehr, weniger, xlab, ylab, quelle = BESCHRIFTUNG[sprache]["vergleich"]
    fig, ax = plt.subplots(figsize=(8, 4), facecolor=PAPIER, layout="constrained")
    ax.set_facecolor(PAPIER)
    ax.set_title(titel, loc="left", fontweight="bold", color=TINT)
    zeitpunkte = [9, 10, 11, 12, 13, 14, 15, 16]
    ax.plot(zeitpunkte, [19, 21, 24, 26, 28, 29, 28, 25], color=TEAL, label=beob,
            marker="o", markerfacecolor=PAPIER, markersize=5)
    ax.plot(zeitpunkte, [18.5, 20, 24.5, 28, 30, 30, 27, 24], color=ORANGE, label=modell,
            marker="s", markersize=4, linestyle="--")
    ax.annotate(mehr, (12, 28), (10.4, 30.1), color=ORANGE, arrowprops={"arrowstyle": "-", "color": ORANGE})
    ax.annotate(weniger, (15, 27), (14.1, 22.8), color=TINT, arrowprops={"arrowstyle": "-", "color": TINT})
    ax.set_xticks(zeitpunkte, [f"{h:02d}:00" for h in zeitpunkte])
    ax.set(xlabel=xlab, ylabel=ylab, ylim=(17, 32))
    ax.grid(axis="y", alpha=.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(loc="lower right", frameon=False, ncol=2)
    ax.text(.02, .055, quelle, transform=ax.transAxes, fontsize=9, color=GRAU)
    speichern(fig, "kursvergleich", sprache)


if __name__ == "__main__":
    ZIEL.mkdir(parents=True, exist_ok=True)
    for code in BESCHRIFTUNG:
        sensor(code)
        zeit(code)
        vergleich(code)
