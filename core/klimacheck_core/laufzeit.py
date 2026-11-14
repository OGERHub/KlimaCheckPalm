"""Grobe Laufzeitschätzung für PALM-Läufe (Wandzeit, 8 Kerne). Einzige Quelle für Burntest und Batch.

Gemessen je Puffer-Faktor, Wandzeit-Minuten je LES-Minute:
- Puffer 2: kb_d_r180_ist_les (136 x 192 x 56 Punkte, Legacy-Hof), 459 LES-Minuten in rund 741 min
  Wandzeit (12.–13.11.2026) = 1,6.
- Puffer 5: kc_legacyho_ist_les_5 (328 x 176 Zellen) = 2,1 (docs/palm/burntest.md).
Andere Puffer: 2,1. FEST_MIN deckt Treiberbau, PALM-meteo, Vorlauf und Ausgabe ab.
Kurze LES-Fenster (10 min) liegen wegen des LES-Anlaufs deutlich höher (Stufe A: 3,5).
"""
from __future__ import annotations

FEST_MIN = 8.0
WAND_JE_LES_MIN = 2.1
WAND_JE_LES_MIN_PUFFER = {2.0: 1.6, 5.0: 2.1}


def rate(puffer, tabelle: dict | None = None) -> float:
    """Wandzeit je LES-Minute; tabelle (z. B. gemessene Mediane) geht der Vorgabe vor."""
    tab = {**WAND_JE_LES_MIN_PUFFER, **(tabelle or {})}
    try:
        return tab.get(float(puffer), WAND_JE_LES_MIN)
    except (TypeError, ValueError):
        return WAND_JE_LES_MIN


def schaetzung_min(les_minuten: float, puffer=5.0, tabelle: dict | None = None) -> float:
    return FEST_MIN + rate(puffer, tabelle) * max(0.0, les_minuten)
