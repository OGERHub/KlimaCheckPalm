"""Szenario = Ist-Standort + geordnete Liste von Maßnahmen.

Ein Szenario verändert nie das Standortpaket. Es wird beim Fallbau auf den
geladenen (und auf das dynamische Gebiet zugeschnittenen) Standort angewendet.
Alle Lagen in Metern im Paket-CRS.

Maßnahmen (dict, Schlüssel "typ"):

  belag           material (Name aus dem Materialkatalog) und entweder
                  kreis = [x, y, r] oder rechteck = [x0, y0, x1, y1].
                  Betroffen sind Zellen, deren Mittelpunkt innen liegt.
                  Gebäudezellen bleiben unverändert und werden gezählt.
                  Herkunft der geänderten Zellen: 1 (festgelegt), denn der
                  Planwert ist vorgegeben und nicht aus einem Fallback.
  baum            x, y, hoehe, kronenansatz, kronenradius, dichte, optional art.
                  Alle Maße Pflicht; Stamm nicht auf einem Gebäude.
  baum_entfernen  x, y; entfernt den nächsten Baum innerhalb von
                  max(1 m, Zellgröße).
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .standort import Baum, Standort

TYPEN = ("belag", "baum", "baum_entfernen")


def _zellmitten(s: Standort):
    ny, nx = s.form
    xc = s.x0 + (np.arange(nx) + 0.5) * s.zelle
    yc = s.y0 + (np.arange(ny)[::-1] + 0.5) * s.zelle            # Zeile 0 = Norden
    return np.meshgrid(xc, yc)


def _code(katalog: dict, name: str) -> int:
    for c, m in katalog["materialien"].items():
        if m["name"] == name:
            return int(c)
    raise ValueError(f"Material {name!r} nicht im Katalog {katalog['katalog_version']}")


def pruefe_massnahme(m: dict, katalog: dict) -> None:
    typ = m.get("typ")
    if typ not in TYPEN:
        raise ValueError(f"Unbekannte Maßnahme {typ!r}; erlaubt: {TYPEN}")
    if typ == "belag":
        _code(katalog, m.get("material"))
        if ("kreis" in m) == ("rechteck" in m):
            raise ValueError("belag braucht genau eines von kreis oder rechteck")
        if "kreis" in m and (len(m["kreis"]) != 3 or m["kreis"][2] <= 0):
            raise ValueError("kreis = [x, y, r] mit r > 0")
        if "rechteck" in m and (len(m["rechteck"]) != 4 or m["rechteck"][0] >= m["rechteck"][2]
                                or m["rechteck"][1] >= m["rechteck"][3]):
            raise ValueError("rechteck = [x0, y0, x1, y1] mit x0 < x1, y0 < y1")
    elif typ == "baum":
        for k in ("x", "y", "hoehe", "kronenansatz", "kronenradius", "dichte"):
            if m.get(k) is None:
                raise ValueError(f"baum: {k} fehlt")
        if not 0 <= m["kronenansatz"] < m["hoehe"] or m["kronenradius"] <= 0:
            raise ValueError("baum: 0 <= kronenansatz < hoehe und kronenradius > 0")
        dichten = set(katalog["kronendichte_lad_m2_m3"]) - {"hinweis"}
        if m["dichte"] not in dichten:
            raise ValueError(f"baum: Dichteklasse {m['dichte']!r} unbekannt ({sorted(dichten)})")
    else:
        if m.get("x") is None or m.get("y") is None:
            raise ValueError("baum_entfernen: x und y nötig")


def anwenden(s: Standort, massnahmen: list[dict], katalog: dict) -> tuple[Standort, dict]:
    """Neuer Standort mit allen Maßnahmen in Reihenfolge, plus Bericht je Maßnahme."""
    boden, herkunft = s.boden_code.copy(), s.herkunft.copy()
    baeume = [Baum(**vars(b)) for b in s.baeume]
    geb = s.gebaeude_hoehe > 0
    X, Y = _zellmitten(s)
    bericht = []
    for i, m in enumerate(massnahmen):
        pruefe_massnahme(m, katalog)
        if m["typ"] == "belag":
            if "kreis" in m:
                x, y, r = m["kreis"]
                innen = (X - x) ** 2 + (Y - y) ** 2 <= r ** 2
            else:
                x0, y0, x1, y1 = m["rechteck"]
                innen = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
            sel = innen & ~geb
            boden[sel] = _code(katalog, m["material"])
            herkunft[sel] = 1
            bericht.append({"nr": i, "typ": "belag", "zellen": int(sel.sum()),
                            "gebaeudezellen_ausgelassen": int((innen & geb).sum())})
        elif m["typ"] == "baum":
            sp = int(np.floor((m["x"] - s.x0) / s.zelle))
            ze = s.form[0] - 1 - int(np.floor((m["y"] - s.y0) / s.zelle))
            if not (0 <= ze < s.form[0] and 0 <= sp < s.form[1]):
                raise ValueError(f"Maßnahme {i}: Baum außerhalb des Gebiets")
            if geb[ze, sp]:
                raise ValueError(f"Maßnahme {i}: Baumstamm steht auf einem Gebäude")
            baeume.append(Baum(float(m["x"]), float(m["y"]), float(m["hoehe"]), float(m["kronenansatz"]),
                               float(m["kronenradius"]), m["dichte"],
                               "Szenario: geplant" + (f" ({m['art']})" if m.get("art") else "")))
            bericht.append({"nr": i, "typ": "baum"})
        else:
            if not baeume:
                raise ValueError(f"Maßnahme {i}: kein Baum vorhanden")
            d = [np.hypot(b.x - m["x"], b.y - m["y"]) for b in baeume]
            j = int(np.argmin(d))
            if d[j] > max(1.0, s.zelle):
                raise ValueError(f"Maßnahme {i}: kein Baum innerhalb von {max(1.0, s.zelle)} m")
            weg = baeume.pop(j)
            bericht.append({"nr": i, "typ": "baum_entfernen", "baum": [weg.x, weg.y, weg.herkunft]})
    return replace(s, boden_code=boden, herkunft=herkunft, baeume=baeume), {"massnahmen": bericht}
