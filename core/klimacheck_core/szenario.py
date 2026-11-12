"""Szenario = Ist-Standort + geordnete Liste von Maßnahmen.

Ein Szenario verändert nie das Standortpaket. Es wird beim Fallbau auf den
geladenen (und auf das dynamische Gebiet zugeschnittenen) Standort angewendet.
Alle Lagen in Metern im Paket-CRS.

Maßnahmen (dict, Schlüssel "typ"):

  belag           material (Name aus dem Materialkatalog) und entweder
                  kreis = [x, y, r], rechteck = [x0, y0, x1, y1] (achsparallel im CRS) oder
                  viereck = [[x, y] × 4] (konvex, z. B. ein Rechteck im gedrehten Gitter).
                  Betroffen sind Zellen, deren Mittelpunkt innen liegt.
                  Gebäudezellen bleiben unverändert und werden gezählt.
                  Herkunft der geänderten Zellen: 1 (festgelegt), denn der
                  Planwert ist vorgegeben und nicht aus einem Fallback.
  baum            x, y, hoehe, kronenansatz, kronenradius, dichte, optional art.
                  Alle Maße Pflicht; Stamm nicht auf einem Gebäude.
  baum_entfernen  x, y; entfernt den nächsten Baum innerhalb von
                  max(1 m, Zellgröße).
  vegetation_zellen
                  Zellvegetation mit Pinsel (Stufe 1, Legacy-Logik): art = "baum" |
                  "hecke" | "keine", hoehe (bei baum/hecke), kreis oder rechteck.
                  Gebäudezellen bleiben unverändert; der Belag darunter bleibt.
  palm_baum       Stufe 3: gattung (wie palm_csd tree_defaults), x, y, optional hoehe,
                  kronendurchmesser, stammdurchmesser [m], lai, form (1–6). Fehlendes
                  ergänzt palm_baum.aufgeloest (Baumbibliothek, sonst palm_csd-Vorgabe).
                  Stamm nicht auf einem Gebäude.
  palm_baum_entfernen
                  x, y; entfernt den nächsten PALM-Baum innerhalb von 2 m.
  fassadengruen   Fassadenbegrünung der Gebäude in kreis oder rechteck: anteil (0–1, Anteil
                  der Wandfläche; höchstens 1 − Fensteranteil des Gebäudetyps, geprüft im
                  PALM-Treiber), geschoss = "eg" | "og" | "beide". Nur Gebäudezellen.
  dachgruen       Dachbegrünung in kreis oder rechteck: anteil (0–1), art = "extensiv" |
                  "intensiv". Nur Gebäudezellen. anteil 0 entfernt die Begrünung.

Welche Stufe eine Maßnahme nutzt, ist Sache der Bearbeitung; die Übersetzung nach
PALM für alle Stufen macht vegetation.lad_feld.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .standort import Baum, Standort, modell_zu_welt

TYPEN = ("belag", "baum", "baum_entfernen", "vegetation_zellen", "palm_baum", "palm_baum_entfernen",
         "fassadengruen", "dachgruen")
GESCHOSSE = ("eg", "og", "beide")
DACHARTEN = {"intensiv": 1, "extensiv": 2}      # PALM green_type_roof (urban_surface_mod.f90, Z. 2104–2124)
VEG_ARTEN = {"keine": 0, "baum": 1, "hecke": 2}
def _flaeche(m: dict) -> None:
    if sum(k in m for k in ("kreis", "rechteck", "viereck")) != 1:
        raise ValueError(f"{m['typ']} braucht genau eines von kreis, rechteck oder viereck")
    if "viereck" in m and (len(m["viereck"]) != 4 or any(len(p) != 2 for p in m["viereck"])):
        raise ValueError("viereck = [[x, y], [x, y], [x, y], [x, y]]")
    if "kreis" in m and (len(m["kreis"]) != 3 or m["kreis"][2] <= 0):
        raise ValueError("kreis = [x, y, r] mit r > 0")
    if "rechteck" in m and (len(m["rechteck"]) != 4 or m["rechteck"][0] >= m["rechteck"][2]
                            or m["rechteck"][1] >= m["rechteck"][3]):
        raise ValueError("rechteck = [x0, y0, x1, y1] mit x0 < x1, y0 < y1")


def _maske(m: dict, X, Y):
    if "kreis" in m:
        x, y, r = m["kreis"]
        return (X - x) ** 2 + (Y - y) ** 2 <= r ** 2
    if "viereck" in m:                                  # konvex: alle Kreuzprodukte gleiches Vorzeichen
        p = np.asarray(m["viereck"], float)
        k = [(p[(i + 1) % 4, 0] - p[i, 0]) * (Y - p[i, 1]) - (p[(i + 1) % 4, 1] - p[i, 1]) * (X - p[i, 0])
             for i in range(4)]
        return np.all([a >= 0 for a in k], axis=0) | np.all([a <= 0 for a in k], axis=0)
    x0, y0, x1, y1 = m["rechteck"]
    return (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)


def _zellmitten(s: Standort):
    """Weltkoordinaten der Zellmitten [Zeile, Spalte], Zeile 0 = Modell-Nordrand (auch bei gedrehtem Gitter)."""
    ny, nx = s.form
    u = (np.arange(nx) + 0.5) * s.zelle
    v = (np.arange(ny)[::-1] + 0.5) * s.zelle
    U, V = np.meshgrid(u, v)
    return modell_zu_welt(s, U, V)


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
        _flaeche(m)
    elif typ == "vegetation_zellen":
        _flaeche(m)
        if m.get("art") not in VEG_ARTEN:
            raise ValueError(f"vegetation_zellen: art {m.get('art')!r}; erlaubt {list(VEG_ARTEN)}")
        if m["art"] != "keine" and not (m.get("hoehe") or 0) > 0:
            raise ValueError("vegetation_zellen: hoehe > 0 nötig")
    elif typ in ("fassadengruen", "dachgruen"):
        _flaeche(m)
        a = m.get("anteil")
        if a is None or not 0 <= float(a) <= 1:
            raise ValueError(f"{typ}: anteil 0 bis 1")
        if typ == "fassadengruen" and m.get("geschoss", "beide") not in GESCHOSSE:
            raise ValueError(f"fassadengruen: geschoss {m.get('geschoss')!r}; erlaubt {GESCHOSSE}")
        if typ == "dachgruen" and m.get("art", "extensiv") not in DACHARTEN:
            raise ValueError(f"dachgruen: art {m.get('art')!r}; erlaubt {list(DACHARTEN)}")
    elif typ == "palm_baum":
        for k in ("gattung", "x", "y"):
            if m.get(k) is None:
                raise ValueError(f"palm_baum: {k} fehlt")
        for k in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai"):
            if m.get(k) is not None and not float(m[k]) > 0:
                raise ValueError(f"palm_baum: {k} muss > 0 sein")
        if m.get("form") is not None and int(m["form"]) not in range(1, 7):
            raise ValueError("palm_baum: form 1–6")
        from .palm_baum import aufgeloest
        aufgeloest(m)                                   # prüft die Gattung gegen palm_csd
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
            raise ValueError(f"{typ}: x und y nötig")


def anwenden(s: Standort, massnahmen: list[dict], katalog: dict) -> tuple[Standort, dict]:
    """Neuer Standort mit allen Maßnahmen in Reihenfolge, plus Bericht je Maßnahme."""
    boden, herkunft = s.boden_code.copy(), s.herkunft.copy()
    vt = None if s.veg_typ is None else s.veg_typ.copy()
    vh = None if s.veg_hoehe is None else s.veg_hoehe.copy()
    pflanzen = [dict(p) for p in s.pflanzen]
    baeume = [Baum(**vars(b)) for b in s.baeume]
    gruen = {n: (None if getattr(s, n) is None else getattr(s, n).copy())
             for n in ("gruen_eg", "gruen_og", "gruen_dach", "gruen_dach_art")}
    geb = s.gebaeude_hoehe > 0
    X, Y = _zellmitten(s)
    bericht = []
    for i, m in enumerate(massnahmen):
        pruefe_massnahme(m, katalog)
        if m["typ"] == "belag":
            innen = _maske(m, X, Y)
            sel = innen & ~geb
            boden[sel] = _code(katalog, m["material"])
            herkunft[sel] = 1
            bericht.append({"nr": i, "typ": "belag", "zellen": int(sel.sum()),
                            "gebaeudezellen_ausgelassen": int((innen & geb).sum())})
        elif m["typ"] == "vegetation_zellen":
            innen = _maske(m, X, Y)
            sel = innen & ~geb
            if vt is None:
                vt, vh = np.zeros(s.form, int), np.zeros(s.form)
            vt[sel] = VEG_ARTEN[m["art"]]
            vh[sel] = float(m.get("hoehe") or 0.0) if m["art"] != "keine" else 0.0
            bericht.append({"nr": i, "typ": "vegetation_zellen", "zellen": int(sel.sum()),
                            "gebaeudezellen_ausgelassen": int((innen & geb).sum())})
        elif m["typ"] in ("fassadengruen", "dachgruen"):
            sel = _maske(m, X, Y) & geb
            if not sel.any():
                raise ValueError(f"Maßnahme {i}: {m['typ']} trifft kein Gebäude")
            ziele = ({"eg": ["gruen_eg"], "og": ["gruen_og"], "beide": ["gruen_eg", "gruen_og"]}[m.get("geschoss", "beide")]
                     if m["typ"] == "fassadengruen" else ["gruen_dach"])
            for n in ziele:
                if gruen[n] is None:
                    gruen[n] = np.zeros(s.form)
                gruen[n][sel] = float(m["anteil"])
            if m["typ"] == "dachgruen":
                if gruen["gruen_dach_art"] is None:
                    gruen["gruen_dach_art"] = np.zeros(s.form, int)
                gruen["gruen_dach_art"][sel] = DACHARTEN[m.get("art", "extensiv")] if float(m["anteil"]) > 0 else 0
            bericht.append({"nr": i, "typ": m["typ"], "gebaeudezellen": int(sel.sum()), "anteil": float(m["anteil"])})
        elif m["typ"] in ("baum", "palm_baum"):
            sp = int(np.floor((m["x"] - s.x0) / s.zelle))
            ze = s.form[0] - 1 - int(np.floor((m["y"] - s.y0) / s.zelle))
            if not (0 <= ze < s.form[0] and 0 <= sp < s.form[1]):
                raise ValueError(f"Maßnahme {i}: Baum außerhalb des Gebiets")
            if geb[ze, sp]:
                raise ValueError(f"Maßnahme {i}: Baumstamm steht auf einem Gebäude")
            if m["typ"] == "palm_baum":
                neu = {k: m[k] for k in ("gattung", "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form")
                       if m.get(k) is not None}
                pflanzen.append(dict(neu, x=float(m["x"]), y=float(m["y"]), herkunft="Szenario: geplant"))
                bericht.append({"nr": i, "typ": "palm_baum", "gattung": m["gattung"]})
                continue
            baeume.append(Baum(float(m["x"]), float(m["y"]), float(m["hoehe"]), float(m["kronenansatz"]),
                               float(m["kronenradius"]), m["dichte"],
                               "Szenario: geplant" + (f" ({m['art']})" if m.get("art") else "")))
            bericht.append({"nr": i, "typ": "baum"})
        elif m["typ"] == "palm_baum_entfernen":
            d = [np.hypot(p["x"] - m["x"], p["y"] - m["y"]) for p in pflanzen]
            if not d or min(d) > 2.0:
                raise ValueError(f"Maßnahme {i}: kein PALM-Baum innerhalb von 2 m")
            weg = pflanzen.pop(int(np.argmin(d)))
            bericht.append({"nr": i, "typ": "palm_baum_entfernen", "baum": [weg["x"], weg["y"], weg["gattung"]]})
        else:
            if not baeume:
                raise ValueError(f"Maßnahme {i}: kein Baum vorhanden")
            d = [np.hypot(b.x - m["x"], b.y - m["y"]) for b in baeume]
            j = int(np.argmin(d))
            if d[j] > max(1.0, s.zelle):
                raise ValueError(f"Maßnahme {i}: kein Baum innerhalb von {max(1.0, s.zelle)} m")
            weg = baeume.pop(j)
            bericht.append({"nr": i, "typ": "baum_entfernen", "baum": [weg.x, weg.y, weg.herkunft]})
    return (replace(s, boden_code=boden, herkunft=herkunft, baeume=baeume, veg_typ=vt, veg_hoehe=vh,
                    pflanzen=pflanzen, **gruen), {"massnahmen": bericht})
