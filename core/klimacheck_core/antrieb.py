"""Atmosphärischer Antrieb wie ENVI-met "Simple Forcing" für PALM-meteo `synthetic`.

Projektentscheidung 2026-11-11 (docs/palm/sparsamer-aufbau-100m.md, Abschnitt 8):
Tagesgang von T und rH linear zwischen einstellbarem Minimum und Maximum,
Wind konstant in 10 m, wolkenlos. Daraus entstehen stündliche Randprofile:

* Θ: höhenkonstant bis z_i (Mischungsschicht), darüber das feste Morgenprofil
  Θ0 + γ z. Θ0 ist der Wert zur Uhrzeit von Tmin; z_i folgt aus der
  Parcel-Methode (Holzworth 1964): z_i = (Θ_m − Θ0) / γ.
* q (Mischungsverhältnis): höhenkonstant aus rH(t), T(t) und dem Bodendruck,
  Sättigungsdampfdruck nach der Magnus-Formel mit den Konstanten aus PALM
  (basic_constants_and_equations_mod.f90, magnus_0d).
* u, v: logarithmisches Profil durch den Wert in 10 m, darüber ab z_log_max
  konstant; meteorologische Windrichtung (90° = Wind aus Osten).

Benannte Vereinfachungen: T in 2 m gilt als Θ der Mischungsschicht; Θ = T bei
p = p0 = 1000 hPa am Boden; Boden-Startwerte sind Platzhalter (der
Oberflächen-Vorlauf von PALM stellt sie ein).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

T0 = 273.15                    # degc_to_k in PALM
RD_D_RV = 287.0 / 461.51       # r_d / r_v in PALM


@dataclass
class SimpleForcing:
    """Einstellbare Eingaben; Vorgabe = heißer Tag (Projektleiter, 2026-11-11)."""
    t_min: float = 21.0        # °C
    h_t_min: int = 5           # Uhrzeit (h)
    t_max: float = 35.0        # °C
    h_t_max: int = 16
    rh_min: float = 43.0       # %
    h_rh_min: int = 16
    rh_max: float = 75.0       # %
    h_rh_max: int = 4
    wind_10m: float = 2.0      # m/s
    richtung: float = 180.0    # Grad, meteorologisch (Herkunft); Süd, Mitte von Südost–Südwest (Festlegung 11.11.2026)
    z0: float = 0.1            # m
    gamma: float = 0.0033      # K/m, Θ-Gradient der Normatmosphäre (g/c_p − 6,5 K/km)
    p_boden: float = 100000.0  # Pa
    z_log_max: float = 200.0   # m, darüber Wind konstant
    hoehen: list = field(default_factory=lambda: (
        list(np.arange(0.0, 300.0, 5.0)) + list(np.arange(300.0, 3001.0, 100.0))))


def linearer_tagesgang(v_min: float, h_min: int, v_max: float, h_max: int) -> np.ndarray:
    """24 Stundenwerte (0–23 h), linear zwischen Min und Max, periodisch über Mitternacht.

    Gleiches Ergebnis wie der Simple-Forcing-Dialog im QGIS-Plugin
    geodata2ENVI-met (update_temp_and_hum_simpleforcing); eigene Umsetzung.
    """
    if not (0 <= h_min < 24 and 0 <= h_max < 24) or h_min == h_max:
        raise ValueError("Uhrzeiten von Min und Max müssen verschieden sein und in 0–23 liegen")
    werte = np.empty(24)
    auf = (h_max - h_min) % 24          # Stunden steigend von Min nach Max
    ab = 24 - auf                        # Stunden fallend von Max nach Min
    for h in range(24):
        s = (h - h_min) % 24
        if s <= auf:
            werte[h] = v_min + (v_max - v_min) * s / auf
        else:
            werte[h] = v_max - (v_max - v_min) * (s - auf) / ab
    return werte


def magnus(t_k):
    """Sättigungsdampfdruck in Pa, Formel und Konstanten wie PALM magnus_0d."""
    return 611.2 * np.exp(17.62 * (t_k - T0) / (t_k - 29.65))


def mischungsverhaeltnis(t_c, rh, p):
    e = np.asarray(rh) / 100.0 * magnus(np.asarray(t_c) + T0)
    return RD_D_RV * e / (p - e)


def stundenprofile(f: SimpleForcing):
    """Stündliche Profile pt, qv, u, v auf den Höhen f.hoehen; außerdem z_i und T, rH."""
    z = np.asarray(f.hoehen, dtype=float)
    t = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
    rh = linearer_tagesgang(f.rh_min, f.h_rh_min, f.rh_max, f.h_rh_max)
    theta_m = t + T0
    theta_0 = f.t_min + T0
    zi = np.maximum(theta_m - theta_0, 0.0) / f.gamma
    pt = np.where(z[None, :] <= zi[:, None], theta_m[:, None], theta_0 + f.gamma * z[None, :])
    qv = np.repeat(mischungsverhaeltnis(t, rh, f.p_boden)[:, None], z.size, axis=1)
    zz = np.clip(z, f.z0, f.z_log_max)
    betrag = f.wind_10m * np.log(zz / f.z0) / math.log(10.0 / f.z0)
    betrag[z < f.z0] = 0.0
    rad = math.radians(f.richtung)
    u = -betrag * math.sin(rad)
    v = -betrag * math.cos(rad)
    return dict(z=z, t=t, rh=rh, zi=zi, pt=pt, qv=qv,
                u=np.repeat(u[None, :], 24, axis=0), v=np.repeat(v[None, :], 24, axis=0))


def synthetic_yaml(f: SimpleForcing, case: str, base: str, tag: datetime,
                   stunde_von: int = 0, stunde_bis: int = 24, nz: int | None = None,
                   gitter: dict | None = None, utc_versatz: int = 0,
                   winddamp: bool = True) -> str:
    """Konfiguration für PALM-meteo (Task synthetic, optional winddamp) als YAML-Text.

    tag: Datum 00:00. Die Uhrzeiten von Tmin/Tmax usw. gelten als Ortszeit;
    utc_versatz (z. B. 2 für MESZ) verschiebt die Zeitstempel nach UTC, wie
    origin_date_time in PALM. Profile stündlich von stunde_von bis stunde_bis
    (einschließlich, Ortszeit). gitter: Ergebnis von domain.vertikales_gitter;
    setzt dz, nz und die Streckungsparameter gleich wie in der PALM-Namelist.
    """
    p = stundenprofile(f)
    stunden = list(range(stunde_von, stunde_bis + 1))
    idx = [h % 24 for h in stunden]
    zeiten = [(tag + timedelta(hours=h - utc_versatz)).strftime("%Y-%m-%d %H:%M:%S") for h in stunden]

    def liste(a, n=4):
        return "[" + ", ".join(f"{x:.{n}f}" for x in a) + "]"

    def var(name, arr, n):
        zeilen = [f"        {name}:", "            profiles:"]
        zeilen += [f"                - {liste(arr[i], n)}" for i in idx]
        zeilen.append(f"            heights: {liste(p['z'], 1)}")
        zeilen.append("            times:")
        zeilen += [f"                - {zt}" for zt in zeiten]
        return zeilen

    t_mittel = float(np.mean(p["t"])) + T0
    out = [
        f"# Erzeugt von klimacheck_core.antrieb ({f})",
        f"case: {case}",
        "tasks:", "    - synthetic"] + (["    - winddamp"] if winddamp else []) + [
        "paths:", f"    base: '{base}/{{case}}{{scenario}}'",
        "output:", "    overwrite: true",
        "intermediate_files:", "    delete_after_success: true",
    ]
    if gitter:
        out += ["domain:", f"    dz: {gitter['dz']}", f"    nz: {gitter['nz']}",
                f"    dz_stretch_level: {gitter['dz_stretch_level']}",
                f"    dz_stretch_factor: {gitter['dz_stretch_factor']}",
                f"    dz_max: {gitter['dz_max']}"]
    elif nz:
        out += ["domain:", f"    nz: {nz}"]
    out += [
        "simulation:",
        f"    origin_time: {zeiten[0]}",
        f"    length: {stunde_bis - stunde_von} h",
        "    timestep: 1 h",
        "verbosity: 2",
        "synthetic:",
        f"    p_surf: {f.p_boden:.1f}",
        "    prof_vars:",
    ]
    out += var("pt", p["pt"], 3) + var("qv", p["qv"], 6) + var("u", p["u"], 3) + var("v", p["v"], 3)
    out += ["        w:", "            profiles:", "                - [0.0]", "            heights: [0.0]"]
    out += ["        soil_t:", "            profiles:",
            f"                - {liste([t_mittel] * 4, 2)}",
            "            heights: [0.05, 0.25, 0.7, 1.5]",
            "        soil_m:", "            profiles:",
            "                - [0.25, 0.25, 0.25, 0.25]",
            "            heights: [0.05, 0.25, 0.7, 1.5]"]
    if winddamp:
        out += ["winddamp:", "    damping_dist: 2", "    num_zeroed: 1", "    stagger_method: minimum"]
    out.append("")
    return "\n".join(out)


def sonnenhoehe(breite: float, laenge: float, tag_im_jahr: int, sekunde_utc: float) -> float:
    """Sonnenhöhe in Grad wie PALM (radiation_model_mod.f90 in PALM 25.10.1, Zeile 2490 ff. und 7983 ff.).

    Deklination asin(sin 23,45° · sin(2π/365 · (Tag − 81))), Stundenwinkel 2π · s/86400 + λ − π;
    ohne Zeitgleichung, wie in PALM.
    """
    phi, lam = math.radians(breite), math.radians(laenge)
    d2 = 2.0 * math.pi / 365.0
    dekl = math.asin(math.sin(math.radians(23.45)) * math.sin(d2 * tag_im_jahr - d2 * 81.0))
    h = 2.0 * math.pi * (sekunde_utc / 86400.0) + lam - math.pi
    cz = math.sin(phi) * math.sin(dekl) + math.cos(phi) * math.cos(dekl) * math.cos(h)
    return math.degrees(math.asin(max(-1.0, min(1.0, cz))))


def sonnenstand(breite: float, laenge: float, tag_im_jahr: int, sekunde_utc: float) -> tuple[float, float]:
    """(Höhe, Azimut) in Grad; Höhe wie ``sonnenhoehe`` (PALM-Formel, ohne Zeitgleichung),
    Azimut von Norden im Uhrzeigersinn aus derselben Deklination und demselben Stundenwinkel."""
    phi, lam = math.radians(breite), math.radians(laenge)
    d2 = 2.0 * math.pi / 365.0
    dekl = math.asin(math.sin(math.radians(23.45)) * math.sin(d2 * tag_im_jahr - d2 * 81.0))
    h = 2.0 * math.pi * (sekunde_utc / 86400.0) + lam - math.pi
    cz = max(-1.0, min(1.0, math.sin(phi) * math.sin(dekl) + math.cos(phi) * math.cos(dekl) * math.cos(h)))
    az = math.atan2(math.sin(h), math.cos(h) * math.sin(phi) - math.tan(dekl) * math.cos(phi)) + math.pi
    return math.degrees(math.asin(cz)), math.degrees(az) % 360.0


def les_fenster(breite: float, laenge: float, tag, mindest_hoehe: float = 30.0,
                utc_versatz: int = 2) -> tuple[int, int, float, float]:
    """LES-Fenster in vollen Stunden Ortszeit, in dem die Sonne höher als mindest_hoehe steht.

    Rückgabe (von, bis, beginn, ende): beginn/ende exakt in Ortszeit-Stunden, von/bis auf die
    nächste volle Stunde gerundet (PALM-meteo-Antrieb ist stündlich).
    """
    doy = tag.timetuple().tm_yday
    stunden = [i / 60.0 for i in range(24 * 60 + 1)]                  # Ortszeit, Minutentakt
    ueber = [s for s in stunden
             if sonnenhoehe(breite, laenge, doy, ((s - utc_versatz) % 24) * 3600.0) > mindest_hoehe]
    if not ueber:
        raise ValueError(f"Sonne erreicht {mindest_hoehe}° an diesem Tag nicht")
    beginn, ende = min(ueber), max(ueber)
    return int(round(beginn)), int(round(ende)), beginn, ende
