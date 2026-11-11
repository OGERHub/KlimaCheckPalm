"""Domainaufbau für den LES-Lauf: vertikales Gitter und homogene Puffer.

Projektentscheidungen 2026-11-11 (docs/palm/sparsamer-aufbau-100m.md, 8.4–8.6):

* Anker h_max = höchste Oberkante (Gebäude, Kronen) über alle Szenarien eines
  Standorts; alle Szenarien eines Standorts bekommen dasselbe Gitter.
* 1 m (bzw. dz) gleichmäßig bis h_max + fein_puffer, darüber Streckung nach den
  alten PALM-Parametern dz_stretch_level / dz_stretch_factor / dz_max, die auch
  PALM-meteo kennt. Gesamthöhe mindestens hoehe_faktor · h_max (LES-Richtlinie
  7,5H nach Zheng et al. 2021).
* Puffer luv, lee und seitlich mit homogener Oberfläche, schrittweise zu
  erweitern und auf Stabilität über den Tag zu testen; in der GUI ausblendbar
  (Maske `kern`).

Höhenstufen: PALM (init_grid.f90) und PALM-meteo (palmmeteo_stdplugins/setup.py)
beginnen die Streckung nach unterschiedlichen Bedingungen. Sie stimmen nur dann
überein, wenn dz_stretch_level ein ganzzahliges Vielfaches von dz ist. Beide
Verfahren sind hier nachgebildet und werden verglichen.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .standort import Baum, Standort


def h_max(standorte: list[Standort]) -> float:
    """Höchste Oberkante aus Gebäuden und Bäumen über alle Szenarien."""
    werte = [0.0]
    for s in standorte:
        werte.append(float(np.nanmax(s.gebaeude_hoehe)) if s.gebaeude_hoehe.size else 0.0)
        werte += [b.hoehe for b in s.baeume if b.hoehe is not None]
    return max(werte)


def _zu_palm(dz, nz, level, faktor, dz_max):
    """zu(1..nz) nach PALM init_grid.f90 (alte Streckungsparameter)."""
    start = int((level - dz / 2.0) / dz) * dz + dz / 2.0          # auf zu-Ebene abgebildet
    zu = [0.0, dz / 2.0]
    dzs = dz
    for k in range(2, nz + 1):
        if start <= zu[k - 1]:
            dzs = min(dzs * faktor, dz_max)
        zu.append(zu[k - 1] + dzs)
    return np.array(zu[1:])


def _zu_palmmeteo(dz, nz, level, faktor, dz_max):
    """z_levels nach PALM-meteo setup.py."""
    z = [dz * 0.5]
    dzs, gestartet = dz, False
    for _ in range(1, nz):
        if gestartet or z[-1] + dzs >= level:
            dzs = min(dzs * faktor, dz_max)
            gestartet = True
        z.append(z[-1] + dzs)
    return np.array(z)


def vertikales_gitter(hmax: float, dz: float = 1.0, fein_puffer: float = 5.0,
                      faktor: float = 1.08, dz_max: float = 4.0, hoehe_faktor: float = 7.5,
                      mindest_hoehe: float = 30.0, nz_vielfaches: int = 1) -> dict:
    """Parameter für PALM (&initialization_parameters) und PALM-meteo (domain:).

    nz_vielfaches: nz auf ein Vielfaches aufrunden (Zerlegung für den FFT-Löser).
    """
    if faktor > 1.12:
        raise ValueError("Streckfaktor über 1,12 (PALM-Doku: Diskretisierungsfehler)")
    level = math.ceil((hmax + fein_puffer) / dz) * dz              # ganzzahliges Vielfaches von dz
    if level <= 1.5 * dz:
        level = 2 * dz                                             # PAC0216: nicht in der Bodenschicht
    ziel = max(hoehe_faktor * hmax, mindest_hoehe, level + 4 * dz)
    nz = int(level / dz) + 1
    while True:
        zu = _zu_palm(dz, nz, level, faktor, dz_max)
        dz_oben = zu[-1] - zu[-2] if nz > 1 else dz
        if zu[-1] + dz_oben / 2.0 >= ziel and nz % nz_vielfaches == 0:
            break
        nz += 1
    zm = _zu_palmmeteo(dz, nz, level, faktor, dz_max)
    if np.max(np.abs(zu - zm)) > 0.1 * dz:
        raise RuntimeError("Höhenstufen PALM und PALM-meteo weichen ab (DRV0005)")
    oben = zu[-1] + dz_oben / 2.0
    return {
        "dz": dz, "nz": nz, "dz_stretch_level": level, "dz_stretch_factor": faktor,
        "dz_max": dz_max, "zu": zu, "oberrand": oben, "h_max": hmax,
        "fein_bis": level, "rayleigh_damping_height": round(2.0 / 3.0 * zu[-1], 1),
    }


def _seiten(richtung: float, grenzwinkel: float = 67.5) -> dict:
    """Ordnet N/O/S/W 'luv', 'lee' oder 'seite' zu (Windrichtung meteorologisch = Herkunft)."""
    rolle = {}
    for seite, normal in (("nord", 0.0), ("ost", 90.0), ("sued", 180.0), ("west", 270.0)):
        d = abs((richtung - normal + 180.0) % 360.0 - 180.0)
        rolle[seite] = "luv" if d < grenzwinkel else ("lee" if d > 180.0 - grenzwinkel else "seite")
    return rolle


def mit_puffer(s: Standort, richtung: float, luv: float, lee: float, seite: float,
               boden_code: int) -> tuple[Standort, np.ndarray, dict]:
    """Standort mit homogenen Puffern (in m) und Kernmaske für Auswertung und GUI.

    Reihe 0 des Rasters ist Norden (wie im Standortpaket). Baumkoordinaten sind
    absolut im Paket-CRS und bleiben gültig; x0/y0 werden verschoben.
    """
    rolle = _seiten(richtung)
    breite = {"luv": luv, "lee": lee, "seite": seite}
    n = {k: int(round(breite[r] / s.zelle)) for k, r in rolle.items()}
    pad = ((n["nord"], n["sued"]), (n["west"], n["ost"]))
    geb = np.pad(s.gebaeude_hoehe, pad, constant_values=0.0)
    bod = np.pad(s.boden_code, pad, constant_values=boden_code)
    her = np.pad(s.herkunft, pad, constant_values=2)
    gel = None if s.gelaende is None else np.pad(s.gelaende, pad, mode="edge")
    kern = np.pad(np.ones(s.form, bool), pad, constant_values=False)
    neu = replace(s, x0=s.x0 - n["west"] * s.zelle, y0=s.y0 - n["sued"] * s.zelle,
                  gebaeude_hoehe=geb, boden_code=bod, herkunft=her, gelaende=gel,
                  baeume=[Baum(**vars(b)) for b in s.baeume])
    return neu, kern, {"rollen": rolle, "zellen": n}
