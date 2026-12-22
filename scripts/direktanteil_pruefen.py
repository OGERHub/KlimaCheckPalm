#!/usr/bin/env python3
"""Direktanteil B/(B + D) je Klasse aus einer TRY-Datei prüfen: Klassentabelle und Kreuzvalidierung (Projektleiter
22.12.2026, A5).

  .venv/bin/python -B scripts/direktanteil_pruefen.py --try <KC_DATEN>/gemeinsam/klima/try/<kachel>/TRY2015_<kachel>_Jahr.dat
  … [--json]

Liest nur. Klassen wie hostrada.direktanteil_tabelle: Stunden mit G = B + D > 0 und N ≤ 8, Sonnenhöhe in der Mitte der
Vorstunde an der Mitte der TRY-Zelle (Kopf Rechts-/Hochwert, EPSG:3034), Klassengrenzen aus
hostrada.DIREKTANTEIL_AUFLOESUNGEN. Zwei Varianten des Klassenwerts f:

* energiegewichtet f = ΣB/ΣG (so rechnet hostrada.direktanteil_tabelle): Σ G·(1 − f) = ΣG − ΣB = ΣD je Klasse;
* ungewichtet f = Mittel der Stundenwerte B/G: erfüllt Σ G·(1 − f) = ΣD im Allgemeinen nicht.

Kreuzvalidierung: Tabelle aus den geraden Tagen (Tag im Jahr 1–365) für die ungeraden und umgekehrt; RMSE und Bias
(Modell − TRY) der Diffusstrahlung D = G·(1 − f) über alle Stunden. Auflösungen: konstant (eine Klasse), Monat, n und
n_sonnenhoehe. Fehlt eine Klasse in der Lernhälfte, zählt die Ausgabe die Stunden und lässt sie aus.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER.parent / "core"))
from klimacheck_core import hostrada  # noqa: E402
from klimacheck_core.antrieb import sonnenhoehe  # noqa: E402
from klimacheck_core.standort import nach_wgs84  # noqa: E402

AUFLOESUNGEN = ("konstant", "monat", "n", "n_sonnenhoehe")


def zellmitte(pfad: Path) -> tuple[float, float]:
    """Breite und Länge der Zellmitte aus dem TRY-Kopf (Rechts-/Hochwert in EPSG:3034)."""
    kopf = {}
    for zeile in pfad.read_text(encoding="latin-1").splitlines()[:10]:
        m = re.match(r"\s*(Rechtswert|Hochwert)\s*:\s*([0-9.]+)", zeile)
        if m:
            kopf[m.group(1)] = float(m.group(2))
    return nach_wgs84(kopf["Rechtswert"], kopf["Hochwert"], 3034)


def stunden(pfad: Path) -> list[dict]:
    """TRY-Stunden mit G > 0 und N ≤ 8, mit Tag im Jahr, Monat, N und Sonnenhöhe (wie direktanteil_tabelle)."""
    breite, laenge = zellmitte(pfad)
    aus = []
    for z in hostrada.try_zeilen(pfad):
        g = z["B"] + z["D"]
        if g <= 0 or z["N"] > 8:
            continue
        tag = (datetime(2015, int(z["MM"]), int(z["DD"])) - datetime(2015, 1, 1)).days + 1
        sek = ((z["HH"] - 1.5) * 3600.0) % 86400.0
        aus.append({"tag": tag, "monat": int(z["MM"]), "n": int(z["N"]), "b": float(z["B"]), "d": float(z["D"]),
                    "g": float(g), "h": sonnenhoehe(breite, laenge, tag, sek)})
    return aus


def klasse(s: dict, aufloesung: str) -> str:
    if aufloesung == "konstant":
        return "alle"
    if aufloesung == "monat":
        return str(s["monat"])
    return hostrada._klasse(s["n"], s["h"], tuple(hostrada.DIREKTANTEIL_AUFLOESUNGEN[aufloesung]))


def tabelle(st: list[dict], aufloesung: str) -> dict:
    """Je Klasse: Stunden, ΣB/ΣG, Mittel und Standardabweichung (Grundgesamtheit) von B/G."""
    gruppen: dict = {}
    for s in st:
        gruppen.setdefault(klasse(s, aufloesung), []).append(s)
    aus = {}
    for k, g in gruppen.items():
        r = [s["b"] / s["g"] for s in g]
        m = sum(r) / len(r)
        aus[k] = {"stunden": len(g), "gewichtet": sum(s["b"] for s in g) / sum(s["g"] for s in g), "ungewichtet": m,
                  "streuung": math.sqrt(sum((x - m) ** 2 for x in r) / len(r))}
    return aus


def kreuzvalidierung(st: list[dict], aufloesung: str, variante: str) -> dict:
    fehler, ohne = [], 0
    for lern in (0, 1):
        t = tabelle([s for s in st if s["tag"] % 2 == lern], aufloesung)
        for s in st:
            if s["tag"] % 2 == lern:
                continue
            k = klasse(s, aufloesung)
            if k not in t:
                ohne += 1
                continue
            fehler.append(s["g"] * (1.0 - t[k][variante]) - s["d"])
    n = len(fehler)
    return {"stunden": n, "ohne_klasse": ohne, "rmse": math.sqrt(sum(e * e for e in fehler) / n),
            "bias": sum(fehler) / n}


def summenprobe(st: list[dict], aufloesung: str) -> dict:
    """Σ G·(1 − f) gegen ΣD über alle Stunden, Tabelle aus allen Stunden (beide Varianten)."""
    t = tabelle(st, aufloesung)
    d = sum(s["d"] for s in st)
    return {v: sum(s["g"] * (1.0 - t[klasse(s, aufloesung)][v]) for s in st) - d for v in ("gewichtet", "ungewichtet")}


def auswerten(pfad: Path) -> dict:
    st = stunden(pfad)
    return {"try": pfad.name, "stunden": len(st), "mittleres_d": sum(s["d"] for s in st) / len(st),
            "kreuzvalidierung": {a: {v: kreuzvalidierung(st, a, v) for v in ("gewichtet", "ungewichtet")}
                                 for a in AUFLOESUNGEN},
            "summenprobe": {a: summenprobe(st, a) for a in AUFLOESUNGEN},
            "anzahl_klassen": {a: len(tabelle(st, a)) for a in AUFLOESUNGEN},
            "grenzen_grad": list(hostrada.DIREKTANTEIL_AUFLOESUNGEN["n_sonnenhoehe"]),
            "klassen": tabelle(st, "n_sonnenhoehe")}


def markdown(e: dict) -> str:
    z = [f"# Direktanteil aus {e['try']}", "", f"{e['stunden']} Stunden mit G > 0 und N ≤ 8, mittleres D "
         f"{e['mittleres_d']:.1f} W/m².", "", "## Kreuzvalidierung (gerade gegen ungerade Tage), Diffusstrahlung D", "",
         "| Auflösung | Klassen | RMSE gewichtet | Bias gewichtet | RMSE ungewichtet | Bias ungewichtet | ohne Klasse |",
         "| --- | --- | --- | --- | --- | --- | --- |"]
    for a, kv in e["kreuzvalidierung"].items():
        g, u = kv["gewichtet"], kv["ungewichtet"]
        n = e["anzahl_klassen"][a]
        z.append(f"| {a} | {n} | {g['rmse']:.1f} | {round(g['bias'], 1) + 0.0:+.1f} | {u['rmse']:.1f} | {u['bias']:+.1f} | "
                 f"{g['ohne_klasse']}/{u['ohne_klasse']} |")
    z += ["", "## Summenprobe Σ G·(1 − f) − ΣD (Wh/m², Tabelle aus allen Stunden)", "",
          "| Auflösung | gewichtet | ungewichtet |", "| --- | --- | --- |"]
    z += [f"| {a} | {round(p['gewichtet'], 1) + 0.0:+.1f} | {p['ungewichtet']:+.1f} |" for a, p in e["summenprobe"].items()]
    gr = e["grenzen_grad"]
    namen = [f"< {gr[0]:g}°"] + [f"{a:g}–{b:g}°" for a, b in zip(gr, gr[1:])] + [f"≥ {gr[-1]:g}°"]
    z += ["", "## Klassen N × Sonnenhöhe", "", "| N | Sonnenhöhe | Stunden | ΣB/ΣG | Mittel B/G | Streuung B/G |",
          "| --- | --- | --- | --- | --- | --- |"]
    for k in sorted(e["klassen"], key=lambda k: tuple(int(x) for x in k.split("|"))):
        n, i = k.split("|")
        w = e["klassen"][k]
        z.append(f"| {n} | {namen[int(i)]} | {w['stunden']}{' (< 30)' if w['stunden'] < 30 else ''} | "
                 f"{w['gewichtet']:.3f} | {w['ungewichtet']:.3f} | {w['streuung']:.3f} |")
    return "\n".join(z) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--try", dest="try_datei", type=Path, required=True, help="TRY-Datei (.dat) der Zelle")
    ap.add_argument("--json", action="store_true", help="Ergebnis als JSON statt Markdown")
    a = ap.parse_args(argv)
    e = auswerten(a.try_datei)
    print(json.dumps(e, ensure_ascii=False, indent=1) if a.json else markdown(e), end="" if not a.json else "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
