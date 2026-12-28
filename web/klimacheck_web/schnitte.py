"""XY/XZ/YZ aller gespeicherten PALM-Volumenfelder; ausschließlich abgeschlossene LES-Fälle.

Keine Interpolation, keine abgeleiteten Windbeträge. Jede Komponente bleibt auf
ihrem eigenen Gitter. Koordinaten sind Modellmeter, horizontal relativ zum Kern.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "core"))
from klimacheck_core.meldungen import Meldung  # noqa: E402

from . import sprachmodul
from .ergebnisse import VERGLEICHSTOLERANZ_S, Dataset, raumbezug

# Bekannte Umrechnungen; die verfügbare Auswahl ergibt sich aus den Dateien, nicht aus dieser Tabelle.
GROESSEN = {
    "theta": ("°C", ("K",), -273.15, 1.0),
    "q": ("g/kg", ("kg/kg", "kg kg-1", "kg kg^-1"), 0.0, 1000.0),
    "u": ("m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
    "v": ("m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
    "w": ("m/s", ("m/s", "m s-1", "m s^-1"), 0.0, 1.0),
}
TEMPERATUREN = {"thetav", "ta", "t_soil", "rtm_mrt", "bio_mrt"}


def _anzeige(nc, g: str, sprache: str) -> dict:
    unit = str(getattr(nc.variables[g], "units", "")).strip()
    faktor, offset, einheit = 1.0, 0.0, unit
    if g in GROESSEN:
        einheit, erlaubt, offset, faktor = GROESSEN[g]
        if unit not in erlaubt:
            raise _strukturfehler(f"{g}: Einheit {unit!r} wird nicht ohne Annahme umgerechnet", f"{g}: unsupported unit {unit!r}")
    elif g in TEMPERATUREN:
        if unit == "K":
            einheit, offset = "°C", -273.15
        elif unit in ("degree_", "degC", "degree_Celsius", "degrees_Celsius", "°C"):
            einheit = "°C"
    key = f"ui.sections.quantity.{g}"
    katalog = sprachmodul.laden(sprache)
    titel = (sprachmodul.text(key, sprache=sprache) if key in katalog else
             sprachmodul.text("ui.sections.palm_quantity", {"name": g}, sprache))
    gruppe = ("soil" if g in ("t_soil", "m_soil") else "canopy" if g.startswith("pcm_") else
              "radiation" if g.startswith(("rtm_", "bio_")) else "building" if g.startswith("usm_") else "air")
    return {"titel": titel, "einheit": einheit, "faktor": faktor, "offset": offset,
            "gruppe": sprachmodul.text(f"ui.sections.group.{gruppe}", sprache=sprache)}


def _volumen(nc):
    return [g for g, v in nc.variables.items() if len(v.dimensions) == 4 and v.dimensions[0] == "time"
            and np.issubdtype(v.dtype, np.number)]


def _strukturfehler(detail: str, diagnostic_detail: str) -> Meldung:
    return Meldung("msg.results.output_structure_invalid", detail,
                   nur_protokoll={"diagnostic_detail": diagnostic_detail})


def _fall(job: Path, fall: str) -> tuple[dict, tuple[int, int, int, int]]:
    if not (job / "FERTIG").exists():
        raise Meldung("msg.results.sections_finished_only", "Schnitte sind nur für fertig abgeschlossene Simulationen verfügbar")
    f = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    if f.get("modus", "les") != "les":
        raise Meldung("msg.results.sections_les_only", "Räumliche Luftschnitte sind nur für LES-Läufe verfügbar")
    dx = float(f["dx_m"])
    if not np.isfinite(dx) or dx <= 0:
        raise _strukturfehler("Ungültige Zellweite im eingefrorenen Fall", "Invalid cell size in frozen case")
    k = np.load(job / f"{fall}_kern.npy", allow_pickle=False)
    if k.ndim != 2 or not k.any():
        raise _strukturfehler("Kernmaske fehlt oder ist leer", "Core mask is missing or empty")
    ys, xs = np.nonzero(k)
    y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
    if not k[y0:y1, x0:x1].all():
        raise _strukturfehler("Schnittauswertung benötigt eine rechteckige Kernmaske", "Cross-sections require a rectangular core mask")
    return f, (x0, x1, y0, y1)


def _dateien(job: Path, fall: str, mittel: bool) -> list[tuple[Path, bool]]:
    aus = []
    arten = (True, False) if mittel else (False,)
    for av in arten:
        dateien = sorted((job / "OUTPUT").glob(f"{fall}_{'av_' if av else ''}3d*.nc"))
        if dateien:
            aus.append((dateien[-1], av))
    if not aus:
        raise Meldung("msg.results.no_3d_output", "Keine räumliche 3D-Ausgabe vorhanden; vorhandene XY-Ebenen ergeben kein Luftvolumen")
    return aus


def _datei(job: Path, fall: str, mittel: bool, groesse: str) -> tuple[Path, bool]:
    for datei, av in _dateien(job, fall, mittel):
        with Dataset(datei) as nc:
            if groesse in _volumen(nc):
                return datei, av
    raise Meldung("msg.results.quantity_not_in_3d", "Diese Größe fehlt in der 3D-Ausgabe", quantity=groesse)


def _layout(nc, g: str, f: dict, kern: tuple) -> dict:
    v = nc.variables[g]
    if len(v.dimensions) != 4 or v.dimensions[0] != "time":
        raise _strukturfehler(f"{g}: keine vierdimensionale Volumenausgabe", f"{g}: expected four-dimensional volume output")
    achsen, indizes, dimensionen, umkehren = {}, {}, {}, {}
    dx = float(f["dx_m"])
    x0, x1, y0, y1 = kern
    for d in v.dimensions[1:]:
        a = "x" if d.startswith("x") else "y" if d.startswith("y") else "z" if d.startswith("z") else None
        if a is None or a in achsen or d not in nc.variables:
            raise _strukturfehler(f"{g}: nicht zuordenbare Koordinate {d}", f"{g}: unrecognised coordinate {d}")
        cv = nc.variables[d]
        if getattr(cv, "units", "").strip() not in ("m", "meters", "metres", "meter", "metre"):
            raise _strukturfehler(f"{d}: Koordinate nicht in Metern", f"{d}: coordinate not in metres")
        c = np.asarray(cv[:], dtype=float)
        if c.ndim != 1 or cv.dimensions != (d,) or not np.isfinite(c).all():
            raise _strukturfehler(f"{d}: keine endliche eindimensionale Koordinate", f"{d}: expected a finite one-dimensional coordinate")
        absteigend = len(c) > 1 and (np.diff(c) < 0).all()
        if len(c) > 1 and not ((np.diff(c) > 0).all() or absteigend):
            raise _strukturfehler(f"{d}: Koordinaten sind nicht endlich und streng monoton", f"{d}: expected finite, strictly monotonic coordinates")
        if a == "z":
            wahl = np.ones(c.shape, bool) if d.startswith("zs") else c >= 0
            lokal = c
        else:
            lo, hi = (x0, x1) if a == "x" else (y0, y1)
            wahl = (c >= lo * dx - 1e-6) & (c < hi * dx - 1e-6)
            lokal = c - lo * dx
        ii = np.flatnonzero(wahl)
        if not len(ii):
            raise _strukturfehler(f"{g}: keine {a.upper()}-Position im Auswertebereich", f"{g}: no {a.upper()} position in the evaluated area")
        achsen[a] = lokal[ii][::-1].tolist() if absteigend else lokal[ii].tolist()
        indizes[a] = (int(ii[0]), int(ii[-1]) + 1)
        dimensionen[a] = d
        umkehren[a] = bool(absteigend)
    if set(achsen) != {"x", "y", "z"}:
        raise _strukturfehler(f"{g}: X/Y/Z-Koordinaten unvollständig", f"{g}: incomplete X/Y/Z coordinates")
    return {"koordinaten": achsen, "indizes": indizes, "dimensionen": dimensionen, "umkehren": umkehren,
            "boden": dimensionen["z"].startswith("zs")}


def _hoehenbezug(layout: dict, sprache: str) -> str:
    return sprachmodul.text("ui.sections.height_reference_soil" if layout["boden"] else "ui.sections.height_reference",
                           sprache=sprache)


def meta(job: Path, fall: str, mittel: bool = True, *, sprache: str = "de") -> dict:
    f, kern = _fall(job, fall)
    dateien = _dateien(job, fall, mittel)
    av = dateien[0][1]
    aus = {"fall": fall, "mittel": av, "hoehenbezug": sprachmodul.text("ui.sections.height_reference", sprache=sprache),
           "ausgabestufe": (f.get("ausgabe") or {}).get("stufe"),
           "obergrenze_m": None, "drehung_grad": f.get("drehung_grad", 0.0),
           "dx_m": float(f["dx_m"]), "kern_form": [kern[3] - kern[2], kern[1] - kern[0]],
           "groessen": {}, "fehler": [], "hinweise": []}
    for datei, av in dateien:
        with Dataset(datei) as nc:
            zeiten = np.asarray(nc["time"][:], dtype=float)
            if not len(zeiten) or not np.isfinite(zeiten).all() or (len(zeiten) > 1 and not (np.diff(zeiten) > 0).all()):
                raise Meldung("msg.results.no_complete_times", "3D-Ausgabe hat keine eindeutigen vollständigen Zeitpunkte")
            aus.setdefault("zeiten", zeiten.tolist())
            for g in _volumen(nc):
                if g in aus["groessen"]:
                    continue
                try:
                    l = _layout(nc, g, f, kern)
                    anzeige = _anzeige(nc, g, sprache)
                    aus["groessen"][g] = {k: anzeige[k] for k in ("titel", "einheit", "gruppe")}
                    aus["groessen"][g].update(koordinaten=l["koordinaten"], mittel=av,
                                              hoehenbezug=_hoehenbezug(l, sprache), zeiten=zeiten.tolist())
                    aus["obergrenze_m"] = max(aus["obergrenze_m"] or 0.0, l["koordinaten"]["z"][-1])
                except ValueError as e:
                    aus["fehler"].append(str(e))
                    aus["hinweise"].append(sprachmodul.text("msg.results.output_structure_invalid", sprache=sprache))
    if not aus["groessen"]:
        hinweis = sprachmodul.text("msg.results.no_volume_fields", {"file": dateien[0][0].name}, sprache)
        aus["fehler"].append(hinweis)
        aus["hinweise"].append(hinweis)
    return aus


def feld(job: Path, fall: str, groesse: str, normal: str, position: float,
         zeit_s: float, mittel: bool = True, *, sprache: str = "de") -> dict:
    if normal not in ("x", "y", "z"):
        raise Meldung("msg.results.section_axis_unavailable", "Größe oder Schnittachse nicht verfügbar")
    if not np.isfinite(position) or not np.isfinite(zeit_s):
        raise Meldung("msg.results.section_position_not_finite", "Position und Zeit müssen endlich sein")
    f, kern = _fall(job, fall)
    datei, av = _datei(job, fall, mittel, groesse)
    with Dataset(datei) as nc:
        if groesse not in nc.variables:
            raise Meldung("msg.results.quantity_not_in_3d", "Diese Größe fehlt in der 3D-Ausgabe", quantity=groesse)
        l = _layout(nc, groesse, f, kern)
        anzeige = _anzeige(nc, groesse, sprache)
        coords = l["koordinaten"]
        fest = np.flatnonzero(np.isclose(coords[normal], position, rtol=0, atol=1e-6))
        if not len(fest):
            raise Meldung("msg.results.position_not_grid_point", "Diese Position ist kein gespeicherter Gitterpunkt")
        zeiten = np.asarray(nc["time"][:], dtype=float)
        if not len(zeiten) or not np.isfinite(zeiten).all():
            raise Meldung("msg.results.no_complete_times", "Keine vollständigen Ausgabezeitpunkte")
        t = int(np.argmin(np.abs(zeiten - zeit_s)))
        if abs(zeiten[t] - zeit_s) > VERGLEICHSTOLERANZ_S:
            raise Meldung("msg.results.no_3d_at_time", "Keine 3D-Ausgabe zur gewählten Uhrzeit")
        h, v = {"z": ("x", "y"), "y": ("x", "z"), "x": ("y", "z")}[normal]
        variable = nc[groesse]
        schnitt = [t]
        rest = []
        for d in variable.dimensions[1:]:
            a = next(a for a, dd in l["dimensionen"].items() if dd == d)
            lo, hi = l["indizes"][a]
            index = hi - 1 - int(fest[0]) if l["umkehren"][a] else lo + int(fest[0])
            schnitt.append(index if a == normal else slice(lo, hi))
            if a != normal:
                rest.append(a)
        a = np.ma.filled(variable[tuple(schnitt)], np.nan).astype(float)
        # RTM-MRT existiert nur an berechneten Empfangspunkten. Null-Kelvin-Leerstellen sind keine Messwerte.
        if groesse in ("rtm_mrt", "rtm_mrt_sw", "rtm_mrt_lw", "bio_mrt") and "rtm_mrt" in nc.variables:
            if nc["rtm_mrt"].dimensions == variable.dimensions:
                mrt = np.ma.filled(nc["rtm_mrt"][tuple(schnitt)], np.nan)
                a[~np.isfinite(mrt) | (mrt <= 100)] = np.nan
        if groesse in ("t_soil", "m_soil") and "t_soil" in nc.variables:
            boden = nc["t_soil"]
            if boden.dimensions == variable.dimensions and getattr(boden, "units", "").strip() == "K":
                temperatur = np.ma.filled(boden[tuple(schnitt)], np.nan)
                a[~np.isfinite(temperatur) | (temperatur <= 0)] = np.nan
        a = np.transpose(a, (rest.index(v), rest.index(h)))
        if l["umkehren"][v]:
            a = a[::-1, :]
        if l["umkehren"][h]:
            a = a[:, ::-1]
        a[~np.isfinite(a)] = np.nan
        a = (a + anzeige["offset"]) * anzeige["faktor"]
    return {"fall": fall, "groesse": groesse, "titel": anzeige["titel"], "einheit": anzeige["einheit"],
            "hoehenbezug": _hoehenbezug(l, sprache),
            "normal": normal, "position_m": float(coords[normal][int(fest[0])]),
            "zeit_s": float(zeiten[t]), "mittel": av, "horizontal": h, "vertikal": v,
            "h_m": coords[h], "v_m": coords[v], "feld": a,
            "raumbezug": raumbezug(job, fall),
            "kern_form": [kern[3] - kern[2], kern[1] - kern[0]], "dx_m": float(f["dx_m"]),
            "drehung_grad": f.get("drehung_grad", 0.0)}


def _zelle(koordinaten, position: float, dx: float) -> int | None:
    """Halboffene Rasterzellen; ein Schnitt auf einer Zellkante gehört zur folgenden Zelle."""
    c = np.asarray(koordinaten, dtype=float)
    ii = np.flatnonzero((position >= c - dx / 2 - 1e-6) & (position < c + dx / 2 - 1e-6))
    return int(ii[0]) if len(ii) else None


def vegetation(job: Path, fall: str, normal: str, position: float, zeit_s: float,
               *, mittel: bool = True, sprache: str = "de", groessen=("pcm_lad", "pcm_bad")) -> dict:
    """Vegetation der geschnittenen Rasterzellen, ohne Umgitterung oder angenommene Wuchshöhe.

    Pflanzenvolumen stammen aus der gespeicherten Ausgabe. Die natürliche Oberfläche
    (vegetation_type > 1, Typ 1 ist unbewachsener Boden) stammt ausschließlich aus INPUT.
    Ein versetztes Luftgitter schneidet die jeweilige Pflanzenzelle, nicht deren Nachbar.
    Fehlende optionale Vegetationsdaten machen das Ergebnisfeld nicht unlesbar.
    """
    f, kern = _fall(job, fall)
    if normal not in ("x", "y") or not np.isfinite(position) or not np.isfinite(zeit_s):
        return {"volumen": [], "boden": None, "hinweise": ["vertical_only"]}
    dx = float(f["dx_m"])
    aus = {"volumen": [], "boden": None, "hinweise": []}
    for g in groessen:
        try:
            datei, _ = _datei(job, fall, mittel, g)
            with Dataset(datei) as nc:
                c = _layout(nc, g, f, kern)["koordinaten"][normal]
            i = _zelle(c, position, dx)
            if i is None:
                continue
            d = feld(job, fall, g, normal, c[i], zeit_s, mittel, sprache=sprache)
            aus["volumen"].append({k: d[k] for k in
                ("groesse", "titel", "einheit", "h_m", "v_m", "feld", "dx_m", "position_m", "zeit_s", "mittel")})
        except (ValueError, OSError):
            aus["hinweise"].append("missing_" + g)
    static = job / "INPUT" / f"{fall}_static"
    try:
        with Dataset(static) as nc:
            if not all(g in nc.variables for g in ("vegetation_type", "zt", "x", "y")):
                raise ValueError("Statische Oberflächen fehlen")
            x0, x1, y0, y1 = kern
            for name in ("x", "y"):
                if (nc[name].dimensions != (name,) or getattr(nc[name], "units", "").strip()
                        not in ("m", "meters", "metres", "meter", "metre")):
                    raise ValueError("Statische Koordinaten nicht in Metern")
            lo, hi = (x0, x1) if normal == "x" else (y0, y1)
            c = np.asarray(nc[normal][lo:hi], dtype=float) - lo * dx
            i = _zelle(c, position, dx)
            if i is None:
                raise ValueError("Schnitt außerhalb des statischen Gitters")
            h = "y" if normal == "x" else "x"
            hlo, hhi = (y0, y1) if h == "y" else (x0, x1)
            for name in ("vegetation_type", "zt"):
                if nc[name].dimensions != ("y", "x"):
                    raise ValueError("Statisches Oberflächengitter nicht zuordenbar")
            if getattr(nc["zt"], "units", "").strip() not in ("m", "meters", "metres", "meter", "metre"):
                raise ValueError("Geländehöhe nicht in Metern")
            schnitt = (slice(y0, y1), x0 + i) if normal == "x" else (y0 + i, slice(x0, x1))
            typ = np.ma.filled(nc["vegetation_type"][schnitt].astype(float), np.nan)
            z = np.ma.filled(nc["zt"][schnitt], np.nan).astype(float)
            bewachsen = np.isfinite(typ) & (typ > 1) & np.isfinite(z)
            if "surface_fraction" in nc.variables:
                if nc["surface_fraction"].dimensions != ("nsurface_fraction", "y", "x"):
                    raise ValueError("Flächenanteile nicht zuordenbar")
                bewachsen &= np.ma.filled(nc["surface_fraction"][(0,) + schnitt], 0) > 0
            if "buildings_2d" in nc.variables:
                bewachsen &= np.ma.filled(nc["buildings_2d"][schnitt], 0) <= 0
            aus["boden"] = {"h_m": (np.asarray(nc[h][hlo:hhi]) - hlo * dx).tolist(),
                            "z_m": [float(v) if ok else None for v, ok in zip(z, bewachsen)],
                            "dx_m": dx, "position_m": float(c[i])}
    except (ValueError, OSError, IndexError):
        aus["hinweise"].append("missing_surface")
    return aus
