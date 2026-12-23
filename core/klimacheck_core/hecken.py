"""Hecken als aufgelöste LAD-Säule: LAI nach Pocock et al. (2010), Heckenbreite aus dem Standortpaket.

Koeffizienten und Messbereich je Klasse stehen in materialdatenbank.json (regeln/pocock_lai, Beleg pocock2010
Tab. 3); dieses Modul liest sie über materialbestand.regel und hält keine eigenen Zahlen. Projektleiter 22.12.2026:
Maske und Höhe der Hecken kommen aus dem Paket (veg_typ == 2, veg_hoehe_m), nicht aus einem
fremden Modell.

  LAI  = a + b·x, x = log10(h) (Klassen gras, halbnatuerlich) oder x = s = h + Breite/2 (Klassen hecke_*);
         außerhalb des Messbereichs gilt der Wert am Bereichsrand (keine Extrapolation).
  LAD  = max(LAI, 0)/h, über die ganze Heckenhöhe konstant (Annahme).
  Breite je Zelle: kürzere der beiden zusammenhängenden Läufe (Zeile, Spalte) von Heckenzellen gleicher Höhe, mal dx.
"""
from __future__ import annotations

import math

import numpy as np

from . import materialbestand


def pocock_klassen() -> dict:
    """Koeffizienten a, b, Größe und Messbereich je Klasse aus materialdatenbank.json (regeln/pocock_lai)."""
    return materialbestand.regel("pocock_lai")["klassen"]


def pocock_lai(klasse: str, hoehe: float, breite: float | None = None) -> tuple[float, bool]:
    """LAI nach Pocock et al. (2010) Tab. 3 und ob die Größe im Messbereich lag (sonst Wert am Bereichsrand)."""
    p = pocock_klassen()[klasse]
    if p["groesse"] == "log10_h":
        g = float(hoehe)
    else:
        if breite is None:
            raise ValueError(f"Pocock-Klasse {klasse}: Heckenbreite nötig (s = h + Breite/2)")
        g = float(hoehe) + float(breite) / 2
    unten, oben = p["bereich"]
    im_bereich = unten <= g <= oben
    g = min(max(g, unten), oben)
    x = math.log10(g) if p["groesse"] == "log10_h" else g
    return p["a"] + p["b"] * x, im_bereich


def _laeufe(maske: np.ndarray, hoehe: np.ndarray) -> np.ndarray:
    """Länge des zusammenhängenden Laufs je Zelle entlang der Zeilen (gleiche Höhe, nur Heckenzellen)."""
    out = np.zeros(maske.shape, int)
    for r in range(maske.shape[0]):
        j, n = 0, maske.shape[1]
        while j < n:
            if not maske[r, j]:
                j += 1
                continue
            k = j + 1
            while k < n and maske[r, k] and hoehe[r, k] == hoehe[r, j]:
                k += 1
            out[r, j:k] = k - j
            j = k
    return out


def heckenbreite(maske: np.ndarray, hoehe: np.ndarray, dx: float) -> np.ndarray:
    """Heckenbreite [m] je Zelle: kürzere der beiden zusammenhängenden Läufe (Zeile/Spalte) von Heckenzellen gleicher
    Höhe; 0 außerhalb der Hecken. Zwei aneinanderstoßende Hecken verschiedener Höhe zählen getrennt."""
    m = np.asarray(maske, bool)
    h = np.asarray(hoehe, float)
    return np.where(m, np.minimum(_laeufe(m, h), _laeufe(m.T, h.T).T) * float(dx), 0.0)


def hecken_lad(maske: np.ndarray, hoehe: np.ndarray, dx: float, klasse: str = "hecke_neu"
               ) -> tuple[np.ndarray, list[dict]]:
    """LAD [m²/m³] je Zelle und Bericht je Heckenhöhe (Zellen, Breite min/Median/max, LAD min/Median/max, Zellen
    außerhalb des Messbereichs)."""
    m = np.asarray(maske, bool)
    h = np.asarray(hoehe, float)
    if np.any(m & ~(h > 0)):
        raise ValueError("Heckenzelle ohne positive Höhe (veg_hoehe_m)")
    b = heckenbreite(m, h, dx)
    lad = np.zeros(m.shape)
    bericht = []
    for hh in sorted(set(h[m].tolist())):
        sel = m & (h == hh)
        werte = [pocock_lai(klasse, hh, x) for x in b[sel]]
        lad[sel] = np.maximum([w[0] for w in werte], 0.0) / hh
        bericht.append({"hoehe_m": float(hh), "zellen": int(sel.sum()),
                        "breite_m": [float(b[sel].min()), float(np.median(b[sel])), float(b[sel].max())],
                        "lad": [float(lad[sel].min()), float(np.median(lad[sel])), float(lad[sel].max())],
                        "ausserhalb_messbereich": sum(1 for w in werte if not w[1])})
    return lad, bericht
