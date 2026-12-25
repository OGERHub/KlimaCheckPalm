"""Geschätzte Rechenzeit je LES-Zeitschritt aus Zellenzahl und gemessener FFT-Zeit je Länge (Nachtrag „LES schneller“,
creu 25.12.2026, Punkt 1d). Eine Schätzung, kein Messwert.

Verfahren:
1. fft_zeiten.json (scripts/fft_messen.py): Zeit T(n) einer Hin- und Rücktransformation FFTW_REDFT00 über n Punkte,
   FFTW_ESTIMATE, ein Kern, wie PALM bei nichtzyklischen Rändern (fft_xy_mod.f90). T(n) hängt von den Primfaktoren
   von n − 1 ab.
2. Modell je Zeitschritt mit Px × Py × nz Punkten:
       t = a · Px · Py · nz  +  b · nz · (Py · T(Px) + Px · T(Py))
   Der erste Teil steht für alles außer der FFT (Prognosegleichungen, Transpositionen, Oberflächen), der zweite für
   fft_x (Py · nz Zeilen der Länge Px) und fft_y (Px · nz Zeilen der Länge Py).
3. a und b aus gemessenen PALM-Läufen derselben Prozesszahl (rechenzeit_eichung.json): b aus den Zeiten von fft_x und
   fft_y der Laufkontrolle (MONITORING/<fall>_cpu), a aus der übrigen Zeit je Schritt geteilt durch die Punktzahl.
   Beide sind Mittel über die Eichläufe.
Gilt für die Prozesszahl und den Rechner der Eichläufe; Zeitschrittgröße und Lastspitzen gehen nicht ein.
Geeicht ohne den Turbulenzgenerator (synthetic_turbulence_gen): Mit der Korrektur stg_seed_separable_filter
(palm_quelltext, jede neue LES) ist er vernachlässigbar; ohne sie gilt die Schätzung tagsüber nicht (R1, 14 Uhr:
0,80 s je Zeitschritt im Generator, creu 25.12.2026).
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ORDNER = Path(__file__).resolve().parent
ZEITEN = ORDNER / "fft_zeiten.json"
EICHUNG = ORDNER / "rechenzeit_eichung.json"


@lru_cache(maxsize=1)
def _zeiten() -> dict[int, float] | None:
    if not ZEITEN.is_file():
        return None
    return {int(k): float(v) for k, v in json.loads(ZEITEN.read_text(encoding="utf-8"))["punkte"].items()}


@lru_cache(maxsize=1)
def _eichung() -> dict | None:
    if not EICHUNG.is_file():
        return None
    return json.loads(EICHUNG.read_text(encoding="utf-8"))


def fft_summe(px: int, py: int, nz: int) -> float | None:
    """nz · (Py · T(Px) + Px · T(Py)) in Sekunden (Rechner der FFT-Messung), None außerhalb der Messung."""
    t = _zeiten()
    if t is None or px not in t or py not in t:
        return None
    return nz * (py * t[px] + px * t[py])


def schaetzen(px: int, py: int, nz: int) -> dict | None:
    """Geschätzte Sekunden je Zeitschritt mit Anteil der FFT; None ohne FFT-Messung oder Eichung."""
    e, f = _eichung(), fft_summe(px, py, nz)
    if e is None or f is None:
        return None
    rest = e["a"] * px * py * nz
    fft = e["b"] * f
    return {"s_je_zeitschritt": round(rest + fft, 3), "fft_s": round(fft, 3), "rest_s": round(rest, 3),
            "prozesse": e.get("prozesse"), "schaetzung": True}


def eichen(laeufe: list[dict]) -> dict:
    """a und b aus Läufen: je Lauf px, py, nz, s_je_zeitschritt (ohne Turbulenzgenerator) und fft_s (fft_x + fft_y
    je Schritt, gemessen)."""
    bs, as_ = [], []
    for l in laeufe:
        f = fft_summe(l["px"], l["py"], l["nz"])
        if f is None:
            raise ValueError(f"FFT-Zeit für {l['px']} oder {l['py']} nicht gemessen")
        bs.append(l["fft_s"] / f)
        as_.append((l["s_je_zeitschritt"] - l["fft_s"]) / (l["px"] * l["py"] * l["nz"]))
    return {"a": sum(as_) / len(as_), "b": sum(bs) / len(bs), "einzeln": {"a": as_, "b": bs}}
