"""XY/XZ/YZ aus PALMs 3D-NetCDF-Ausgabe; ausschließlich abgeschlossene LES-Fälle.

Keine Interpolation, keine abgeleiteten Windbeträge. Jede Komponente bleibt auf
ihrem eigenen Gitter. Koordinaten sind Modellmeter, horizontal relativ zum Kern.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from .ergebnisse import Dataset, raumbezug

GROESSEN = {
    "theta": ("Potenzielle Temperatur Θ", "°C", ("K",), -273.15, 1.0),
    "q": ("Feuchte q", "g/kg", ("kg/kg", "kg kg-1", "kg kg^-1"), 0.0, 1000.0),
    "u": ("Windkomponente U (Modell-X)", "m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
    "v": ("Windkomponente V (Modell-Y)", "m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
    "w": ("Vertikalwind W", "m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
}


def _fall(job: Path, fall: str) -> tuple[dict, tuple[int, int, int, int]]:
    if not (job / "FERTIG").exists():
        raise ValueError("Schnitte sind nur für fertig abgeschlossene Simulationen verfügbar")
    f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    if f.get("modus", "les") != "les":
        raise ValueError("Räumliche Luftschnitte sind nur für LES-Läufe verfügbar")
    dx = float(f["dx_m"])
    if not np.isfinite(dx) or dx <= 0:
        raise ValueError("Ungültige Zellweite im eingefrorenen Fall")
    k = np.load(job / f"{fall}_kern.npy", allow_pickle=False)
    if k.ndim != 2 or not k.any():
        raise ValueError("Kernmaske fehlt oder ist leer")
    ys, xs = np.nonzero(k)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    if not k[y0:y1, x0:x1].all():
        raise ValueError("Schnittauswertung benötigt eine rechteckige Kernmaske")
    return f, (x0, x1, y0, y1)


def _datei(job: Path, fall: str, mittel: bool) -> tuple[Path, bool]:
    arten = (True, False) if mittel else (False,)
    for av in arten:
        dateien = sorted((job / "OUTPUT").glob(f"{fall}_{'av_' if av else ''}3d*.nc"))
        if dateien:
            return dateien[-1], av
    raise ValueError("Keine räumliche 3D-Ausgabe vorhanden; vorhandene XY-Ebenen ergeben kein Luftvolumen")


def _layout(nc, g: str, f: dict, kern: tuple) -> dict:
    v = nc.variables[g]
    if len(v.dimensions) != 4 or v.dimensions[0] != "time":
        raise ValueError(f"{g}: keine vierdimensionale Volumenausgabe")
    if getattr(v, "units", "").strip() not in GROESSEN[g][2]:
        raise ValueError(f"{g}: Einheit {getattr(v, 'units', '')!r} wird nicht ohne Annahme umgerechnet")
    achsen, indizes, dimensionen = {}, {}, {}
    dx = float(f["dx_m"])
    x0, x1, y0, y1 = kern
    for d in v.dimensions[1:]:
        a = "x" if d.startswith("x") else "y" if d.startswith("y") else "z" if d.startswith("z") else None
        if a is None or a in achsen or d not in nc.variables:
            raise ValueError(f"{g}: nicht zuordenbare Koordinate {d}")
        cv = nc.variables[d]
        if getattr(cv, "units", "").strip() not in ("m", "meters", "metres", "meter", "metre"):
            raise ValueError(f"{d}: Koordinate nicht in Metern")
        c = np.asarray(cv[:], dtype=float)
        if c.ndim != 1 or not np.isfinite(c).all() or (len(c) > 1 and not (np.diff(c) > 0).all()):
            raise ValueError(f"{d}: Koordinaten sind nicht endlich und streng aufsteigend")
        if a == "z":
            wahl = c >= 0
            lokal = c
        else:
            lo, hi = (x0, x1) if a == "x" else (y0, y1)
            wahl = (c >= lo * dx - 1e-6) & (c < hi * dx - 1e-6)
            lokal = c - lo * dx
        ii = np.flatnonzero(wahl)
        if not len(ii):
            raise ValueError(f"{g}: keine {a.upper()}-Position im Auswertebereich")
        achsen[a] = lokal[ii].tolist()
        indizes[a] = (int(ii[0]), int(ii[-1]) + 1)
        dimensionen[a] = d
    if set(achsen) != {"x", "y", "z"}:
        raise ValueError(f"{g}: X/Y/Z-Koordinaten unvollständig")
    return {"koordinaten": achsen, "indizes": indizes, "dimensionen": dimensionen}


def meta(job: Path, fall: str, mittel: bool = True) -> dict:
    f, kern = _fall(job, fall)
    datei, av = _datei(job, fall, mittel)
    aus = {"fall": fall, "mittel": av, "hoehenbezug": "Z über dem PALM-Modellnullpunkt",
           "obergrenze_m": None, "drehung_grad": f.get("drehung_grad", 0.0),
           "dx_m": float(f["dx_m"]), "kern_form": [kern[3] - kern[2], kern[1] - kern[0]],
           "groessen": {}, "fehler": []}
    with Dataset(datei) as nc:
        zeiten = np.asarray(nc["time"][:], dtype=float)
        if not len(zeiten) or not np.isfinite(zeiten).all() or (len(zeiten) > 1 and not (np.diff(zeiten) > 0).all()):
            raise ValueError("3D-Ausgabe hat keine eindeutigen vollständigen Zeitpunkte")
        aus["zeiten"] = zeiten.tolist()
        if not any(g in nc.variables for g in GROESSEN):
            aus["fehler"].append(f"Die gewählte 3D-Datei {datei.name} enthält keines der Luftvolumenfelder theta, q, u, v, w. Eine Datei mit Bodentemperatur oder Strahlungswerten allein reicht für diese Schnitte nicht aus.")
        for g, (titel, einheit, *_) in GROESSEN.items():
            if g not in nc.variables:
                continue
            try:
                l = _layout(nc, g, f, kern)
                aus["groessen"][g] = {"titel": titel, "einheit": einheit, "koordinaten": l["koordinaten"]}
                aus["obergrenze_m"] = max(aus["obergrenze_m"] or 0.0, l["koordinaten"]["z"][-1])
            except ValueError as e:
                aus["fehler"].append(str(e))
    return aus


def feld(job: Path, fall: str, groesse: str, normal: str, position: float,
         zeit_s: float, mittel: bool = True) -> dict:
    if groesse not in GROESSEN or normal not in ("x", "y", "z"):
        raise ValueError("Größe oder Schnittachse nicht verfügbar")
    if not np.isfinite(position) or not np.isfinite(zeit_s):
        raise ValueError("Position und Zeit müssen endlich sein")
    f, kern = _fall(job, fall)
    datei, av = _datei(job, fall, mittel)
    with Dataset(datei) as nc:
        if groesse not in nc.variables:
            raise ValueError("Diese Größe fehlt in der 3D-Ausgabe")
        l = _layout(nc, groesse, f, kern)
        coords = l["koordinaten"]
        fest = np.flatnonzero(np.isclose(coords[normal], position, rtol=0, atol=1e-6))
        if not len(fest):
            raise ValueError("Diese Position ist kein gespeicherter Gitterpunkt")
        zeiten = np.asarray(nc["time"][:], dtype=float)
        if not len(zeiten) or not np.isfinite(zeiten).all():
            raise ValueError("Keine vollständigen Ausgabezeitpunkte")
        t = int(np.argmin(np.abs(zeiten - zeit_s)))
        if abs(zeiten[t] - zeit_s) > 0.26 * 3600:
            raise ValueError("Keine 3D-Ausgabe zur gewählten Uhrzeit")
        h, v = {"z": ("x", "y"), "y": ("x", "z"), "x": ("y", "z")}[normal]
        variable = nc[groesse]
        schnitt = [t]
        rest = []
        for d in variable.dimensions[1:]:
            a = next(a for a, dd in l["dimensionen"].items() if dd == d)
            lo, hi = l["indizes"][a]
            schnitt.append(lo + int(fest[0]) if a == normal else slice(lo, hi))
            if a != normal:
                rest.append(a)
        a = np.ma.filled(variable[tuple(schnitt)], np.nan).astype(float)
        a = np.transpose(a, (rest.index(v), rest.index(h)))
        a[np.abs(a) > 1e5] = np.nan
        a = (a + GROESSEN[groesse][3]) * GROESSEN[groesse][4]
    return {"fall": fall, "groesse": groesse, "titel": GROESSEN[groesse][0], "einheit": GROESSEN[groesse][1],
            "normal": normal, "position_m": float(coords[normal][int(fest[0])]),
            "zeit_s": float(zeiten[t]), "mittel": av, "horizontal": h, "vertikal": v,
            "h_m": coords[h], "v_m": coords[v], "feld": a,
            "raumbezug": raumbezug(job, fall),
            "kern_form": [kern[3] - kern[2], kern[1] - kern[0]], "dx_m": float(f["dx_m"]),
            "drehung_grad": f.get("drehung_grad", 0.0)}
