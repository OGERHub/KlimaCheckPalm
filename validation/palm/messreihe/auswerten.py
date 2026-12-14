#!/usr/bin/env python3
"""Messreihe auswerten: Rechenzeiten aus den PALM-CPU-Dateien, Abweichungen
der Oberflächenfelder gegen den Bezugsfall m_x8, Kennwerte der
Atmosphärenfenster. Schreibt ergebnisse/zusammenfassung.md und .json.
Braucht nur numpy (NetCDF über klimacheck/validation/palm/cdf_lesen.py).
"""
from __future__ import annotations

import csv
import json
import re
from pathlib import Path

M = Path(__file__).resolve().parent
JOBS = M.parent / "JOBS"
BEZUG = "m_x8"
ZEILEN = ["total", "initialisation", "surface model spinup", "radiation_init",
          "rtm_raytrace_surfaces", "timesteps spinup", "timesteps", "radiation_interaction"]


def cpu(fall: str) -> dict:
    p = JOBS / fall / "MONITORING" / f"{fall}_cpu.000"
    if not p.exists():
        return {}
    out = {}
    for zeile in p.read_text().splitlines():
        m = re.match(r"^(\S.*?)\s{2,}([\d.]+)\s+([\d.]+)\s+(\d+)\s", zeile)
        if m and m[1].strip() in ZEILEN and m[1].strip() not in out:
            out[m[1].strip()] = {"s": float(m[2]), "anzahl": int(m[4])}
        m = re.match(r"^gridpoints \(x/y/z\):\s+(\d+)\s+\*\s+(\d+)\s+\*\s+(\d+)", zeile)
        if m:
            out["gitter"] = [int(m[1]), int(m[2]), int(m[3])]
        m = re.match(r"^CPU measures for\s+(\d+) PEs", zeile)
        if m:
            out["prozesse"] = int(m[1])
    return out


def felder(fall: str, namen: list[str]):
    """xy-Felder lesen; klassisches NetCDF mit cdf_lesen.py (nur numpy)."""
    import sys
    import numpy as np
    sys.path.insert(0, str(M.parents[1] / "klimacheck" / "validation" / "palm"))
    from cdf_lesen import CDF
    p = JOBS / fall / "OUTPUT" / f"{fall}_xy.000.nc"
    if not p.exists():
        return None
    nc = CDF(p)
    zeit = np.asarray(nc["time"], dtype=float)
    daten = {}
    for n in namen:
        if n not in nc.vars:
            continue
        v = np.array(nc[n], dtype=float)
        v = v[:, -1] if v.ndim == 4 else v
        v[(v < -900) | (np.abs(v) > 1e6)] = np.nan
        daten[n] = v
    return zeit, daten


def vergleich(fall: str, bezug, namen=("tsurf*_xy", "rad_net*_xy", "shf*_xy")) -> dict:
    import numpy as np
    f = felder(fall, list(namen))
    if f is None or bezug is None:
        return {}
    zeit, daten = f
    tb, db = bezug
    gemeinsam = [i for i, t in enumerate(zeit) if np.any(np.isclose(tb, t))]
    out = {}
    for n in namen:
        if n not in daten or n not in db:
            continue
        a = daten[n][gemeinsam]
        b = db[n][[int(np.argmin(np.abs(tb - zeit[i]))) for i in gemeinsam]]
        if a.shape[-1] * 2 == b.shape[-1]:  # 2-m-Fall: Bezug auf 2 m mitteln
            b = np.nanmean(b.reshape(b.shape[0], b.shape[1] // 2, 2, b.shape[2] // 2, 2), axis=(2, 4))
        if a.shape != b.shape:
            out[n] = {"fehler": f"Form {a.shape} gegen {b.shape}"}
            continue
        d = a - b
        ok = np.isfinite(d)
        mittag = [k for k, i in enumerate(gemeinsam) if abs(((zeit[i] % 86400) - 43200)) < 600]
        dm = d[mittag] if mittag else d[:0]
        out[n] = {"bias": float(np.nanmean(d)), "rmse": float(np.sqrt(np.nanmean(d ** 2))),
                  "max_abs": float(np.nanmax(np.abs(d))), "zellen_zeiten": int(ok.sum()),
                  "rmse_12utc": float(np.sqrt(np.nanmean(dm ** 2))) if dm.size else None}
    return out


def fenster(fall: str) -> dict:
    import numpy as np
    f = felder(fall, ["u_xy", "v_xy", "theta_xy"])
    if f is None:
        return {}
    zeit, d = f
    out = {"ausgabezeiten_s": zeit.tolist()}
    if "u_xy" in d and "v_xy" in d:
        u, v = d["u_xy"], d["v_xy"]
        n = min(u.shape[-1], v.shape[-1]); m = min(u.shape[-2], v.shape[-2])
        ws = np.sqrt(u[..., :m, :n] ** 2 + v[..., :m, :n] ** 2)
        mitt = np.nanmean(ws, axis=(1, 2))
        out["wind_mittel_m_s"] = mitt.tolist()
        out["wind_std_letzte_m_s"] = float(np.nanstd(ws[-1]))
        out["wind_aenderung_letzte_ausgabe"] = float(mitt[-1] - mitt[-2]) if len(mitt) > 1 else None
    if "theta_xy" in d:
        out["theta_mittel_K"] = np.nanmean(d["theta_xy"], axis=(1, 2)).tolist()
        out["theta_std_letzte_K"] = float(np.nanstd(d["theta_xy"][-1]))
    return out


def main() -> None:
    laeufe = list(csv.DictReader(open(M / "ergebnisse" / "laeufe.tsv"), delimiter="\t"))
    try:
        bezug = felder(BEZUG, ["tsurf*_xy", "rad_net*_xy", "shf*_xy"])
    except ImportError:
        bezug = None
    erg = {}
    for l in laeufe:
        fall = l["fall"]
        e = {"status": l["status"], "wand_s": int(l["wand_s"]), "cpu": cpu(fall)}
        c = e["cpu"]
        if "timesteps spinup" in c:
            e["ms_je_oberflaechenschritt"] = 1000 * c["timesteps spinup"]["s"] / max(1, c["timesteps spinup"]["anzahl"])
        if "timesteps" in c and c["timesteps"]["anzahl"] > 0:
            e["ms_je_atmosphaerenschritt"] = 1000 * c["timesteps"]["s"] / c["timesteps"]["anzahl"]
            e["mittlerer_atmosphaeren_dt_s"] = 900.0 / c["timesteps"]["anzahl"]
        try:
            if fall.startswith(("m_rans", "m_les")):
                e["fenster"] = fenster(fall)
            elif fall != BEZUG and not fall.startswith("m_g"):
                e["abweichung_gegen_" + BEZUG] = vergleich(fall, bezug)
        except ImportError:
            e["hinweis"] = "netCDF4 fehlt; Feldvergleich ausgelassen"
        erg[fall] = e
    (M / "ergebnisse" / "zusammenfassung.json").write_text(json.dumps(erg, indent=2, ensure_ascii=False))
    z = ["| Fall | Status | Prozesse | Wandzeit s | CPU gesamt s | Init s | Sichtfaktoren s | Oberfl. ms/Schritt | Atm. ms/Schritt | Atm. dt s | RMSE Tsurf K | RMSE Tsurf 12 UTC K | max. |ΔTsurf| K |",
         "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for fall, e in erg.items():
        c = e["cpu"]; a = e.get("abweichung_gegen_" + BEZUG, {}).get("tsurf*_xy", {})
        g = lambda k: f"{c[k]['s']:.1f}" if k in c else "–"
        f = lambda v, fmt="{:.2f}": fmt.format(v) if isinstance(v, (int, float)) else "–"
        z.append(f"| {fall} | {e['status']} | {c.get('prozesse', '–')} | {e['wand_s']} | {g('total')} | {g('initialisation')} | "
                 f"{g('radiation_init')} | {f(e.get('ms_je_oberflaechenschritt'), '{:.1f}')} | {f(e.get('ms_je_atmosphaerenschritt'), '{:.1f}')} | "
                 f"{f(e.get('mittlerer_atmosphaeren_dt_s'))} | {f(a.get('rmse'))} | {f(a.get('rmse_12utc'))} | {f(a.get('max_abs'))} |")
    (M / "ergebnisse" / "zusammenfassung.md").write_text("\n".join(z) + "\n")
    print("\n".join(z))


if __name__ == "__main__":
    main()
