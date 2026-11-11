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
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

GROESSEN = {
    "theta": ("av", "theta_xy", "Θ 1,5 m (°C)"),
    "wind": ("av", None, "Wind 1,5 m (m/s)"),
    "bio_mrt": ("xy", "bio_mrt*_xy", "T_mrt (°C)"),
    "bio_utci": ("xy", "bio_utci*_xy", "UTCI (°C)"),
    "bio_perct": ("xy", "bio_perct*_xy", "PET-Wahrnehmung (°C)"),
    "bio_mrt_av": ("av", "bio_mrt*_xy", "T_mrt, Mittel (°C)"),
    "bio_utci_av": ("av", "bio_utci*_xy", "UTCI, Mittel (°C)"),
}


def _datei(job: Path, fall: str, art: str) -> Path | None:
    muster = f"{fall}_av_xy*.nc" if art == "av" else f"{fall}_xy*.nc"
    d = sorted((job / "OUTPUT").glob(muster))
    return d[-1] if d else None


def meta(job: Path, fall: str) -> dict:
    from netCDF4 import Dataset
    aus = {"fall": fall, "groessen": {}, "zeiten": {}}
    for art in ("xy", "av"):
        d = _datei(job, fall, art)
        if d is None:
            continue
        with Dataset(d) as nc:
            aus["zeiten"][art] = [float(t) for t in nc["time"][:]]
            for g, (a, v, text) in GROESSEN.items():
                if a == art and (v in nc.variables or (g == "wind" and "u_xy" in nc.variables)):
                    aus["groessen"][g] = text
    return aus


def feld(job: Path, fall: str, groesse: str, zeit: int = -1) -> tuple[np.ndarray, float]:
    """Kernfeld (Kartenorientierung) und Zeit in s seit Simulationsbeginn."""
    from netCDF4 import Dataset
    if groesse not in GROESSEN:
        raise ValueError(f"Größe {groesse!r} unbekannt")
    art, var, _ = GROESSEN[groesse]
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
                a = a[k15] if name in ("theta_xy", "u_xy", "v_xy") else a[0]
            a = a[: kern.shape[0], : kern.shape[1]]          # u/v ggf. eine Zeile/Spalte mehr
            return a[kern].reshape(ny, nx)

        if groesse == "wind":
            f = np.hypot(schnitt("u_xy"), schnitt("v_xy"))
        else:
            f = schnitt(var)
            if groesse == "theta":
                f = f - 273.15
    f[np.abs(f) > 1e5] = np.nan                               # Füllwerte (z. B. in Gebäuden)
    return f[::-1].copy(), t
