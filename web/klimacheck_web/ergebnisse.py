"""PALM-Ausgabe eines Falls im Kern (Hof) lesen, für die Kartenanzeige (braucht netCDF4).

Größen und Herkunft, wie in validation/palm/les_tag/vergleich_auswerten.py:

  theta, wind   Datei <fall>_av_xy*.nc (Mittel über averaging_interval), Höhe zu ≈ 1,5 m;
                im av-Datensatz heißen die Variablen theta_xy, u_xy, v_xy.
                theta ist die potentielle Temperatur, Anzeige in °C (Θ − 273,15).
  bio_mrt, bio_utci, bio_perct
                Datei <fall>_xy*.nc, Momentanwerte der BIO-Ausgabe.
  bio_mrt_av, bio_utci_av
                Datei <fall>_av_xy*.nc, aus gemittelten Eingängen berechnet.

Ausgabe in Kartenorientierung (Zeile 0 = Norden), nur Kernzellen; Puffer sind ausgeblendet.
Oberflächenmodus: keine gemittelte Datei und keine BIO-Größen (im PALM-Vorlauf nicht berechnet);
theta und wind kommen dann als Momentanwerte aus der xy-Datei. T_mrt (bio_mrt) kommt dann aus
der 3D-Ausgabe rtm_mrt des Strahlungsmodells (Datei <fall>_3d*.nc): eine MRT-Ebene je Säule,
außerhalb der MRT-Boxen schreibt PALM 0; je Säule wird das Maximum über die Höhe genommen.
UTCI (bio_utci) wird im Oberflächenmodus nachträglich berechnet (klimacheck_core.komfort):
Luft Θ und q in der untersten xy-Höhe (die im Vorlauf vorgegebene Luft, im Hof praktisch
homogen), T_mrt aus rtm_mrt, Wind = 10-m-Wind des Meteo-Profils (fest, ohne Turbulenz).
Räumliche Unterschiede kommen damit fast nur aus T_mrt; die Werte taugen für den relativen
Vergleich von Szenarien, nicht als absolute Hitzebelastung.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

GROESSEN = {
    "theta": ("av", "theta_xy", "Θ 1,5 m (°C)"),
    "wind": ("av", None, "Wind 1,5 m (m/s)"),
    "bio_mrt": ("xy", "bio_mrt*_xy", "T_mrt (°C)"),
    "bio_utci": ("xy", "bio_utci*_xy", "UTCI (°C)"),
    "bio_perct": ("xy", "bio_perct*_xy", "Gefühlte Temperatur PT (°C)"),   # PT, nicht PET (Fröhlich und Matzarakis 2020)
    "bio_mrt_av": ("av", "bio_mrt*_xy", "T_mrt, Mittel (°C)"),
    "bio_utci_av": ("av", "bio_utci*_xy", "UTCI, Mittel (°C)"),
    "tsurf": ("xy", "tsurf*_xy", "Oberflächentemperatur (°C)"),
}


MUSTER = {"xy": "{f}_xy*.nc", "av": "{f}_av_xy*.nc", "3d": "{f}_3d*.nc"}


def _datei(job: Path, fall: str, art: str) -> Path | None:
    muster = MUSTER[art].format(f=fall)
    d = sorted((job / "OUTPUT").glob(muster))
    return d[-1] if d else None


def _art(job: Path, fall: str, groesse: str) -> str:
    art = GROESSEN[groesse][0]
    if art == "av" and groesse in ("theta", "wind") and _datei(job, fall, "av") is None:
        return "xy"                                      # Oberflächenmodus: nur Momentanwerte
    if groesse == "bio_utci" and _datei(job, fall, "3d") is not None:
        d = _datei(job, fall, "xy")
        if d is not None and not _hat(d, "bio_utci*_xy") and _hat(d, "theta_xy"):
            return "ofl"                                 # Oberflächenmodus: UTCI nachträglich
    if groesse == "bio_mrt" and _datei(job, fall, "3d") is not None:
        d = _datei(job, fall, "xy")
        if d is None or not _hat(d, "bio_mrt*_xy"):
            return "3d"                                  # Oberflächenmodus: T_mrt aus rtm_mrt
    return art


def _hat(d: Path, name: str) -> bool:
    from netCDF4 import Dataset
    with Dataset(d) as nc:
        return name in nc.variables


def _name(groesse: str, art: str) -> str | None:
    if groesse == "wind":
        return "u_xy"
    return "rtm_mrt" if art in ("3d", "ofl") else GROESSEN[groesse][1]


def meta(job: Path, fall: str) -> dict:
    from netCDF4 import Dataset
    aus = {"fall": fall, "groessen": {}, "zeiten": {}, "art": {}}
    vorhanden = {}
    for art in ("xy", "av", "3d"):
        d = _datei(job, fall, art)
        if d is None:
            continue
        with Dataset(d) as nc:
            aus["zeiten"][art] = [float(t) for t in nc["time"][:]]
            vorhanden[art] = set(nc.variables)
    for g, (_, _v, text) in GROESSEN.items():
        art = _art(job, fall, g)
        name = _name(g, art)
        if name in vorhanden.get("3d" if art == "ofl" else art, set()):
            zusatz = {"3d": " – Strahlungsmodell, Vorlauf",
                      "ofl": " – nachberechnet, Luft und Wind vorgegeben: nur relativ"}.get(
                art, " – Momentanwert" if art != GROESSEN[g][0] else "")
            if g == "theta" and art == "xy":               # Oberflächenmodus: nur unterste Höhe ist Luftvorgabe
                text, zusatz = "Θ unterste Höhe (°C)", " – im Vorlauf vorgegebene Luft"
            aus["groessen"][g] = text + zusatz
            aus["art"][g] = art
    if "ofl" in aus["art"].values():
        aus["zeiten"]["ofl"] = aus["zeiten"].get("3d", [])
    return aus


def _utci_oberflaeche(job: Path, fall: str, zeit: int) -> tuple[np.ndarray, float]:
    """UTCI im Oberflächenmodus aus vorgegebener Luft, rtm_mrt und dem 10-m-Wind des Profils."""
    import json
    import sys
    from netCDF4 import Dataset
    kern_pfad = Path(__file__).resolve().parents[2] / "core"
    if str(kern_pfad) not in sys.path:
        sys.path.insert(0, str(kern_pfad))
    from klimacheck_core.komfort import rh_aus_q, utci
    tmrt, t = feld(job, fall, "bio_mrt", zeit)
    kern = np.load(job / f"{fall}_kern.npy")
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(_datei(job, fall, "xy")) as nc:
        zt = np.asarray(nc["time"][:], dtype=float)
        i = int(np.argmin(np.abs(zt - t)))
        if abs(zt[i] - t) > 60.0:
            raise ValueError(f"{fall}: keine xy-Ausgabe zur T_mrt-Zeit {t:.0f} s")
        zu = float(nc["zu_xy"][0]) if "zu_xy" in nc.variables else 0.5

        def schicht(name):
            a = np.ma.filled(nc[name][i], np.nan).astype(float)[0]   # unterste Höhe: vorgegebene Luft
            a = a[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)[::-1]
            a[(np.abs(a) > 1e5) | (a < 0)] = np.nan
            return a
        th, q = schicht("theta_xy"), schicht("q_xy")
    ta = th - 273.15 - 0.0098 * zu                          # wie PALM-BIO: Θ, trockenadiabatisch
    fj = json.loads((job / f"{fall}_fall.json").read_text(encoding="utf-8"))
    wind = float((fj.get("antrieb") or {}).get("wind_10m", 2.0))
    return utci(ta, tmrt, wind, rh_aus_q(q, ta)), t


def feld(job: Path, fall: str, groesse: str, zeit: int = -1) -> tuple[np.ndarray, float]:
    """Kernfeld (Kartenorientierung) und Zeit in s seit Simulationsbeginn."""
    from netCDF4 import Dataset
    if groesse not in GROESSEN:
        raise ValueError(f"Größe {groesse!r} unbekannt")
    _, var, _ = GROESSEN[groesse]
    art = _art(job, fall, groesse)
    if art == "ofl":
        return _utci_oberflaeche(job, fall, zeit)
    kern = np.load(job / f"{fall}_kern.npy")                # PALM-Orientierung, Zeile 0 = Süden
    d = _datei(job, fall, art)
    if d is None:
        raise ValueError(f"Keine {art}-Ausgabe für {fall}")
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    with Dataset(d) as nc:
        t = float(nc["time"][zeit])
        k15 = int(np.argmin(abs(nc["zu_xy"][:] - 1.5))) if "zu_xy" in nc.variables else 0

        def schnitt(name):
            a = np.ma.filled(nc[name][zeit], np.nan).astype(float)
            if a.ndim == 3:
                if name == "theta_xy" and art == "xy":       # Oberflächenmodus: vorgegebene Luft unten
                    a = a[0]
                else:
                    a = a[k15] if name in ("theta_xy", "u_xy", "v_xy") else a[0]
            a = a[: kern.shape[0], : kern.shape[1]]          # u/v ggf. eine Zeile/Spalte mehr
            return a[kern].reshape(ny, nx)

        if groesse == "wind":
            f = np.hypot(schnitt("u_xy"), schnitt("v_xy"))
        elif art == "3d":                                 # rtm_mrt (K), 0 außerhalb der MRT-Boxen
            a = np.ma.filled(nc["rtm_mrt"][zeit], np.nan).astype(float)
            a = np.where(a > 100.0, a, -1.0).max(axis=0)      # eine MRT-Ebene je Säule
            a[a < 0] = np.nan                                 # Gebäude, Dächer (mrt_skip_roof)
            a = a[: kern.shape[0], : kern.shape[1]]
            f = a[kern].reshape(ny, nx) - 273.15
        else:
            f = schnitt(var)
            if groesse in ("theta", "tsurf"):
                f = f - 273.15
    f[np.abs(f) > 1e5] = np.nan                               # Füllwerte (z. B. in Gebäuden)
    return f[::-1].copy(), t
