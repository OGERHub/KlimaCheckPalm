"""Atmosphärischer Antrieb wie ENVI-met "Simple Forcing" für PALM-meteo `synthetic`.

Projektentscheidung 2026-11-11 (docs/palm/sparsamer-aufbau-100m.md, Abschnitt 8):
Tagesgang von T und rH linear zwischen einstellbarem Minimum und Maximum,
Wind konstant in 10 m, wolkenlos. Daraus entstehen stündliche Randprofile:

* Θ: höhenkonstant bis z_i (Mischungsschicht), darüber das feste Morgenprofil
  Θ0 + γ z. Θ0 ist der Wert zur Uhrzeit von Tmin; z_i nach dem Verfahren nach
  Holzworth 1964, als Anwendung auf das lineare Profil z_i = (Θ_m − Θ0) / γ
  (diese Form steht nicht im Artikel).
* q (Mischungsverhältnis): höhenkonstant aus rH(t), T(t) und dem Bodendruck,
  Sättigungsdampfdruck nach der Magnus-Formel mit den Konstanten aus PALM
  (basic_constants_and_equations_mod.f90, magnus_0d).
* u, v: logarithmisches Profil durch den Wert in der Bezugshöhe (wind_hoehe_m: 10 m, bei Messreihen die
  Windmesshöhe), darüber ab z_log_max konstant; meteorologische Windrichtung (90° = Wind aus Osten).

Benannte Vereinfachung: T in 2 m gilt als Temperatur der Mischungsschicht am Boden. Θ wird daraus mit dem
Bodendruck des Falls berechnet, Θ = T·(1000 hPa/p)^(R/c_p) mit R/c_p wie PALM (287/1005,
basic_constants_and_equations_mod.f90, exner_function); Idealtag p = 1000 hPa, Messreihe gemessenes Mittel
(DECISIONS 21.12., S0-1 und S0-2). Der Bodenstart kommt nicht von hier, sondern aus boden.anfangszustand
(DECISIONS S0-5, Bodenquelle des Falls).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

from .meldungen import Meldung

T0 = 273.15                    # degc_to_k in PALM
RD_D_RV = 287.0 / 461.51       # r_d / r_v in PALM
RD_D_CP = 287.0 / 1005.0       # r_d / c_p in PALM (rd_d_cp)
P0 = 100000.0                  # Pa, Bezugsdruck p_0 der Exner-Funktion in PALM
G = 9.81                       # m/s², g in PALM


ANTRIEB_FELDER = ("t_min", "h_t_min", "t_max", "h_t_max", "rh_min", "h_rh_min", "rh_max", "h_rh_max",
                  "wind_10m", "richtung", "z0")


WIND_HOEHE_ANNAHME_M = 10.0    # Windhöhe, wenn eine Messreihe keine angibt (Projektleiter 22.12.2026, A3)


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
    # Bezugshöhe des Winds wind_10m (m): 10 m, bei Messreihen die Messhöhe aus dem Protokoll (messhoehen_m.wind,
    # z. B. Steinmühle 8 m); das Log-Profil geht durch den Wert in dieser Höhe (Projektleiter 22.12.2026)
    wind_hoehe_m: float = 10.0
    hoehen: list = field(default_factory=lambda: (
        list(np.arange(0.0, 300.0, 5.0)) + list(np.arange(300.0, 3001.0, 100.0))))


def linearer_tagesgang(v_min: float, h_min: int, v_max: float, h_max: int) -> np.ndarray:
    """24 Stundenwerte (0–23 h), linear zwischen Min und Max, periodisch über Mitternacht.

    Gleiches Ergebnis wie der Simple-Forcing-Dialog im QGIS-Plugin
    geodata2ENVI-met (update_temp_and_hum_simpleforcing); eigene Umsetzung.
    """
    if not (0 <= h_min < 24 and 0 <= h_max < 24) or h_min == h_max:
        raise Meldung("msg.forcing.min_max_hours_invalid", "Uhrzeiten von Min und Max müssen verschieden sein und in 0–23 liegen")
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


def exner(p):
    """Exner-Funktion (p/p0)^(R/c_p) wie PALM exner_function (basic_constants_and_equations_mod.f90)."""
    return (np.asarray(p, dtype=float) / P0) ** RD_D_CP


def theta_aus_t(t_c, p):
    """Potentielle Temperatur Θ (K) aus T (°C) und Druck p (Pa)."""
    return (np.asarray(t_c, dtype=float) + T0) / exner(p)


def t_aus_theta(theta_k, p):
    """Lufttemperatur T (°C) aus Θ (K) und Druck p (Pa), wie PALM T = Θ·Exner(p)."""
    return np.asarray(theta_k, dtype=float) * exner(p) - T0


def druck_hoehe(p_boden, t_boden_k, z):
    """Hydrostatischer Druck (Pa) in der Höhe z (m) über dem Boden wie PALM barometric_formula
    (basic_constants_and_equations_mod.f90): p_s·((T_s − g/c_p·z)/T_s)^(c_p/R)."""
    t_boden_k = np.asarray(t_boden_k, dtype=float)
    return p_boden * ((t_boden_k - G / 1005.0 * np.asarray(z, dtype=float)) / t_boden_k) ** (1.0 / RD_D_CP)


def mischungsverhaeltnis(t_c, rh, p):
    e = np.asarray(rh) / 100.0 * magnus(np.asarray(t_c) + T0)
    return RD_D_RV * e / (p - e)


def windform(z, f: SimpleForcing) -> np.ndarray:
    """Form des Windprofils, auf den Wind in der Bezugshöhe f.wind_hoehe_m (Vorgabe 10 m) normiert: 0 unter z0,
    logarithmisch bis z_log_max, darüber konstant. Normiert wird auf min(wind_hoehe_m, z_log_max), damit das Profil
    in der Messhöhe den Messwert trifft, auch wenn sie über z_log_max liegt (Nachauftrag 22.12.2026, K3)."""
    z = np.asarray(z, dtype=float)
    zz = np.clip(z, f.z0, f.z_log_max)
    if not (math.isfinite(f.wind_hoehe_m) and math.isfinite(f.z0) and 0 < f.z0 < f.wind_hoehe_m):
        # sonst negativer oder unendlicher Wind aus dem Log-Profil (Projektleiter 22.12.2026, B8)
        raise Meldung("msg.forcing.wind_height_below_z0", f"Bezugshöhe des Winds {f.wind_hoehe_m:g} m muss größer als "
                      f"die Rauigkeitslänge z0 = {f.z0:g} m sein", height=f.wind_hoehe_m, z0=f.z0)
    bezug = min(f.wind_hoehe_m, f.z_log_max)
    if not (math.isfinite(bezug) and bezug > f.z0):
        raise Meldung("msg.forcing.wind_height_below_z0", f"Obergrenze des Log-Profils z_log_max = {f.z_log_max:g} m muss "
                      f"größer als die Rauigkeitslänge z0 = {f.z0:g} m sein", height=bezug, z0=f.z0)
    form = np.log(zz / f.z0) / math.log(bezug / f.z0)
    form[z < f.z0] = 0.0
    return form


def wind_in_10m(f: SimpleForcing) -> float:
    """Wind in 10 m aus dem Log-Profil durch den Wert f.wind_10m in der Bezugshöhe f.wind_hoehe_m (bei 10 m gleich)."""
    return float(f.wind_10m * windform([10.0], f)[0])


def antrieb_angabe(f: SimpleForcing) -> dict:
    """Windfelder für fall.json: wind_10m = Wind in 10 m (aus dem Log-Profil), wind_hoehe_m = Bezugshöhe,
    wind_in_bezugshoehe = Wert in der Bezugshöhe, mit dem gerechnet wurde (= SimpleForcing.wind_10m)."""
    return {"wind_10m": wind_in_10m(f), "wind_hoehe_m": f.wind_hoehe_m, "wind_in_bezugshoehe": f.wind_10m}


def antrieb_aus_fall(a: dict) -> SimpleForcing:
    """SimpleForcing aus fall.json["antrieb"] (oder <fall>_antrieb.json werte), genau wie gerechnet: Bei abgelegter
    Bezugshöhe ist wind_in_bezugshoehe der Rechenwert; ältere Fälle ohne diese Angabe haben wind_10m in 10 m."""
    from dataclasses import fields
    namen = {x.name for x in fields(SimpleForcing)}
    w = {k: v for k, v in a.items() if k in namen}
    if "wind_in_bezugshoehe" in a:
        w["wind_10m"] = a["wind_in_bezugshoehe"]
    return SimpleForcing(**w)


def windprofil_namelist(f: SimpleForcing, rechenachse: bool = False) -> dict:
    """u_profile, v_profile, uv_heights für PALM (Oberflächenmodus und RANS, DECISIONS S0-6): Form und Höhen wie
    _profile bis z_log_max (z_log_max selbst als letzte Höhe, darüber hält PALM den letzten Wert,
    check_parameters.f90:687–696), Betrag f.wind_10m, Richtung wie ug/vg; uv_heights(1) = 0 mit u = v = 0 (:659–662).
    """
    z = [float(h) for h in f.hoehen if h <= f.z_log_max]
    if not z or z[0] != 0.0:
        z.insert(0, 0.0)
    if z[-1] < f.z_log_max:
        z.append(float(f.z_log_max))
    betrag = f.wind_10m * windform(z, f)
    u, v = wind_komponenten(betrag, f.richtung, rechenachse)
    return dict(z=z, u=list(u), v=list(v))


def wind_komponenten(betrag, richtung, rechenachse: bool = False):
    """u, v aus Betrag und fester Richtung (Grad, meteorologisch). Ohne Richtung (Windstille ohne Richtung,
    Grundsatz W2, creu 24.12.2026) nur bei Betrag 0: u = v = 0; sonst Meldung, nie ein Ersatzwert.
    rechenachse (nur Oberflächenmodus mit RICHTUNG_OHNE_WIRKUNG_OFL, Ergänzung zu W2, creu 28.12.2026): ohne
    Richtung die ganze Stärke auf u, v = 0; das ist eine Rechenachse, keine Windrichtung."""
    b = np.asarray(betrag, dtype=float)
    if richtung is None and rechenachse:
        return b + 0.0, np.zeros_like(b)
    if richtung is None:
        if np.any(b != 0):
            raise Meldung("msg.forcing.wind_without_direction", "Wind über 0 ohne Richtung", hours=int(np.count_nonzero(b)))
        return np.zeros_like(b), np.zeros_like(b)
    rad = math.radians(richtung)
    return -b * math.sin(rad), -b * math.cos(rad)


def _profile(f: SimpleForcing, t, rh, p, wind, theta_0, richtung=None, rechenachse: bool = False):
    """Profile pt, qv, u, v je Zeitpunkt aus T (°C), rH (%), p (Pa), Wind (m/s) und Θ0 (K).

    Θ der Mischungsschicht aus T mit dem Bodendruck des Falls f.p_boden (derselbe Wert wie p_surf an PALM-meteo
    bzw. surface_pressure, damit PALM mit T = Θ·Exner(p) wieder T erhält); q mit dem übergebenen Druck p je
    Zeitpunkt. Idealtag und Fallbau übergeben überall f.p_boden (DECISIONS 21.12., S0-2, ein Bodendruck je Fall);
    nur die Profilansicht älterer Fälle übergibt den Druck je Stunde (reihenprofile, q_druck="stunde").
    richtung: Richtung je Zeitpunkt im Modellrahmen (Grad, meteorologisch; DECISIONS W2, richtung_regel „var“),
    NaN bei Wind 0; ohne Angabe die feste Richtung f.richtung für alle Zeitpunkte.
    """
    z = np.asarray(f.hoehen, dtype=float)
    t, rh, p, wind, theta_0 = (np.asarray(x, dtype=float) for x in (t, rh, p, wind, theta_0))
    theta_m = theta_aus_t(t, f.p_boden)
    zi = np.maximum(theta_m - theta_0, 0.0) / f.gamma
    pt = np.where(z[None, :] <= zi[:, None], theta_m[:, None], theta_0[:, None] + f.gamma * z[None, :])
    qv = np.repeat(np.asarray(mischungsverhaeltnis(t, rh, p))[:, None], z.size, axis=1)
    betrag = wind[:, None] * windform(z, f)[None, :]
    if richtung is None:
        u, v = wind_komponenten(betrag, f.richtung, rechenachse)
        return dict(z=z, t=t, rh=rh, zi=zi, pt=pt, qv=qv, u=u + 0.0, v=v + 0.0)
    rad = np.radians(np.nan_to_num(np.asarray(richtung, dtype=float), nan=0.0))[:, None]   # Wind 0: u = v = 0
    # + 0.0: bei Wind 0 keine negative Null in der YAML („-0.000“)
    return dict(z=z, t=t, rh=rh, zi=zi, pt=pt, qv=qv, u=-betrag * np.sin(rad) + 0.0, v=-betrag * np.cos(rad) + 0.0)


def stundenprofile(f: SimpleForcing, rechenachse: bool = False):
    """Stündliche Profile pt, qv, u, v auf den Höhen f.hoehen; außerdem z_i und T, rH. rechenachse wie
    wind_komponenten (Oberflächenmodus, Richtung ohne Wirkung)."""
    t = linearer_tagesgang(f.t_min, f.h_t_min, f.t_max, f.h_t_max)
    rh = linearer_tagesgang(f.rh_min, f.h_rh_min, f.rh_max, f.h_rh_max)
    return _profile(f, t, rh, np.full(24, f.p_boden), np.full(24, f.wind_10m), np.full(24, theta_aus_t(f.t_min, f.p_boden)),
                    rechenachse=rechenachse)


@dataclass
class Reihe:
    """Stündliche Messreihe in UTC für Läufe mit gemessenem Antrieb (aus antrieb_bauen.py).

    Strahlung (W/m², horizontal) ist optional; fehlt sie, rechnet PALM clear-sky.
    """
    zeiten: list                 # datetime, UTC, stündlich lückenlos
    t: np.ndarray                # °C, 2 m
    rh: np.ndarray               # %
    wind: np.ndarray             # m/s in wind_hoehe_m (Mindestwind schon angewandt)
    p: np.ndarray                # Pa
    richtung: float              # Grad, meteorologisch
    sw: np.ndarray | None = None       # Globalstrahlung, Rechenwert ≥ 0 (strahlung_rechenwerte)
    sw_dif: np.ndarray | None = None   # diffuse Strahlung, Rechenwert 0 bis sw (strahlung_rechenwerte)
    lw: np.ndarray | None = None       # langwellige Gegenstrahlung
    wasser: np.ndarray | None = None   # Wassertemperatur °C (Stationssensor), optional
    quelle: str = ""
    wind_hoehe_m: float = 10.0         # Messhöhe des Winds (Protokoll messhoehen_m.wind), sonst 10 m
    wind_hoehe_annahme: bool = False   # True: Messhöhe fehlt im Protokoll, 10 m angenommen (Projektleiter 22.12.2026, A3)
    richtung_fall: np.ndarray | None = None   # Richtung je Stunde der Reihenkopie (W2, richtung_fall), NaN bei Wind 0

    def index(self, t: datetime) -> int:
        i = round((t - self.zeiten[0]).total_seconds() / 3600.0)
        if not 0 <= i < len(self.zeiten) or self.zeiten[i] != t:
            raise Meldung("msg.forcing.series_time_not_covered", f"Antriebsreihe deckt {t:%Y-%m-%d %H:%M} UTC nicht ab "
                             f"({self.zeiten[0]:%Y-%m-%d %H:%M} bis {self.zeiten[-1]:%Y-%m-%d %H:%M})", time_utc=t.isoformat(),
                          series_start_utc=self.zeiten[0].isoformat(), series_end_utc=self.zeiten[-1].isoformat())
        return i


def richtungsmittel(rs, ws) -> float | None:
    """Mit der Geschwindigkeit gewichtetes Mittel der Richtungen (Vektormittel), Grad; None ohne Richtung und wenn
    sich die Vektoren bis auf Rundung aufheben (Betrag unter 1e-9 der Summe der Geschwindigkeiten, creu 28.12.2026)."""
    paare = [(r, w) for r, w in zip(rs, ws) if r is not None]
    x = sum(w * math.sin(math.radians(r)) for r, w in paare)
    y = sum(w * math.cos(math.radians(r)) for r, w in paare)
    summe = sum(abs(w) for _, w in paare)
    if summe == 0 or math.hypot(x, y) < 1e-9 * summe:
        return None
    return round(math.degrees(math.atan2(x, y)) % 360.0, 1) % 360.0        # 359,96 ergibt 0,0, nicht 360,0 (N6)


def reihe_ausschnitt(prot: dict, tag, wind_min: float | None = None, wind_min_herkunft: str | None = None,
                     vorlaufdauer_h: float = 24, utc_versatz: int | None = None) -> dict:
    """Protokoll einer Reihe für einen Fall einfrieren (docs/palm/antrieb-wege.md, Abschnitt 4.10).

    Gesamtreihe (prot["gesamt"], z. B. ein ganzes TRY-Jahr): Ausschnitt vom Vorlaufbeginn bis Folgetag
    1 Uhr Modellzeit (MEZ). Vorlaufbeginn = 0 Uhr Ortszeit des Lauftags (LES-Beginn, utc_versatz) minus Vorlauf
    (vorlaufdauer_h = Experteneinstellung surface_spinup_h, mindestens 24 h). Reicht der Vorlauf vor den
    1. Januar eines TRY, wird der Dezember desselben Jahres davorgehängt (synthetisches Jahr, creu 24.12.2026).
    Die Richtung des Falls bestimmt danach richtung_des_falls (für alle Reihen, Ortszeit des Lauftags).
    wind_min (Mindestwind des Falls nach Rechenart, fallrezept.mindestwind; DECISIONS W1): Wind je Stunde
    neu = max(wind_gemessen, wind_min); wind_min_herkunft („rezept“ oder „vorgabe_rechenart“) steht im Ausschnitt.
    Ohne Gesamtreihe und ohne wind_min bleibt das Protokoll unverändert.
    """
    from datetime import date, datetime as _dt
    if isinstance(tag, str):
        tag = date.fromisoformat(tag)
    p = dict(prot)
    st = list(prot["stunden"])
    if prot.get("gesamt"):
        if utc_versatz is None:                      # keine Vorgabe (Ortszeit, creu 24.12.2026)
            raise Meldung("msg.local_time.utc_offset_required", "UTC-Versatz des Falls fehlt")
        # Modellzeit ist UTC+1, der Lauf beginnt um 0 Uhr Ortszeit (UTC+utc_versatz, im Sommer eine Stunde früher)
        a0 = _dt.combine(tag, _dt.min.time()) - timedelta(hours=vorlauf_fenster_h(vorlaufdauer_h) + max(0, utc_versatz - 1))
        a1 = _dt.combine(tag + timedelta(days=1), _dt.min.time()) + timedelta(hours=1)
        if (prot.get("quelle") or {}).get("art") == "TRY" and len(st) == 8760 and a0 < _dt.fromisoformat(st[0]["modellzeit"]):
            jahr = timedelta(days=365)
            st = [dict(h, **{k: (_dt.fromisoformat(h[k]) - jahr).isoformat() for k in ("utc", "modellzeit")})
                  for h in st if _dt.fromisoformat(h["modellzeit"]) - jahr >= a0] + st
        st = [h for h in st if a0 <= _dt.fromisoformat(h["modellzeit"]) <= a1]
        if len(st) != int((a1 - a0).total_seconds() // 3600) + 1:
            raise Meldung("msg.forcing.series_day_not_covered", f"Reihe deckt {tag} mit Vortag und Folgetag nicht lückenlos ab", date=str(tag))
        p.update(gesamt=False, tage=[tag.isoformat()],
                 ausschnitt={"aus": "Gesamtreihe", "von": st[0]["modellzeit"], "bis": st[-1]["modellzeit"]})
    p["stunden"] = st
    if wind_min is not None:
        return mindestwind_anwenden(p, wind_min, wind_min_herkunft)
    if "wind_gemessen" in (st[0] if st else {}):
        p["wind_angehoben"] = sum(h["wind"] > h["wind_gemessen"] for h in st)
    return p


# Windrichtung im Fall (Grundsatz W2, Entscheidung creu 24.12.2026): Wind über 0 ohne Richtung kommt in keiner
# Rechnung vor. Die Richtung steht in den Daten, ergibt sich bestimmt aus ihnen oder ist ausdrücklich vorgegeben;
# maßgeblich ist der Rechenwind (nach dem Mindestwind). Vorgegeben: in der Reihe (--richtung, Upload mit fester
# Richtung) oder im Fall (RICHTUNG_IM_FALL).
RICHTUNG_IM_FALL = "im Fall vorgegeben"
RICHTUNG_VORGEGEBEN = ("--richtung", RICHTUNG_IM_FALL)
RICHTUNG_WINDSTILLE = "Windstille"
RICHTUNG_AUFGEHOBEN = "Winde heben sich auf"          # Rechenwind über 0, Vektormittel null (N6, creu 28.12.2026)
# Ergänzung zu W2 (creu 28.12.2026): im Oberflächenmodus rechnet PALM keine Strömung; der Wind wirkt nur als Stärke
# (Wärmeübergang, UTCI). Heben sich die Richtungen auf, läuft der Fall mit der Stärke auf der Rechenachse u (v = 0),
# ohne Richtung (richtung None). Nur für Reihenkopien mit dieser Herkunft, nicht für RANS und LES.
RICHTUNG_OHNE_WIRKUNG_OFL = "Winde heben sich auf, Richtung im Oberflächenmodus ohne Wirkung"
RICHTUNG_TAG = "Vektormittel der Richtung, gewichtet mit der Geschwindigkeit, Falltag 6–20 Uhr Ortszeit"
RICHTUNG_TAG_INTERPOLIERT = ("Vektormittel der nach W2 zeitlich interpolierten Richtungen der Reihenkopie, Falltag "
                             "6–20 Uhr Ortszeit (der Tag hat keine gemessene Richtung)")
RICHTUNG_KOPIE_INTERPOLIERT = ("Vektormittel der nach W2 zeitlich interpolierten Richtungen der Reihenkopie, alle "
                               "Stunden (Falltag 6–20 Uhr Ortszeit ohne Rechenwind)")


def _gemessen_mit_richtung(h: dict) -> bool:
    """Stunde mit gemessenem Wind über 0 und Richtung; Richtungswerte bei Wind 0 zählen nicht (W2, 24.12.2026)."""
    w = h.get("wind_gemessen", h.get("wind"))
    return h.get("richtung_gemessen") is not None and w is not None and float(w) > 0


def richtung_art(prot: dict) -> str:
    """„vorgegeben“ (Reihe oder Fall), „gemessen“ (mindestens eine Stunde mit Wind über 0 und Richtung) oder „keine“.
    Alte Stationsprotokolle ohne richtung_herkunft mit fester Zahl gelten als vorgegeben (die Station misst keine
    Richtung; station_antrieb.py setzte sie mit --richtung)."""
    if prot.get("richtung_herkunft") in RICHTUNG_VORGEGEBEN:
        return "vorgegeben"
    if any(_gemessen_mit_richtung(h) for h in prot.get("stunden") or []):
        return "gemessen"
    if "richtung_herkunft" not in prot and prot.get("richtung") is not None:
        return "vorgegeben"
    return "keine"


def _ortstag(st: list, tag, utc_versatz: int) -> list:
    """Stunden des Falltags 6–20 Uhr Ortszeit (UTC = Ortszeit − utc_versatz), je einschließlich."""
    from datetime import date as _date
    if isinstance(tag, str):
        tag = _date.fromisoformat(tag)
    a = datetime.combine(tag, datetime.min.time()) + timedelta(hours=6 - utc_versatz)
    b = a + timedelta(hours=14)
    return [h for h in st if a <= datetime.fromisoformat(h["utc"]) <= b]


def richtung_des_falls(prot: dict, tag, utc_versatz: int, feste_richtung: float | None = None) -> dict:
    """Feste Richtung einer Reihenkopie für den Fall (Grundsatz W2, creu 24.12.2026; Punkte 4c/4d und 7).

    prot: Ausschnitt nach dem Mindestwind (reihe_ausschnitt). Reihenfolge:
    1. Richtung vorgegeben (Reihe): bleibt; eine Angabe im Fall wird abgelehnt (case_direction_not_allowed).
    2. Reihe mit Richtung: Vektormittel über 6–20 Uhr Ortszeit des Falltags (gemessene Richtung, gewichtet mit dem
       gemessenen Wind); hat der Tag keine, das Mittel der nach W2 interpolierten Richtungen der Reihenkopie
       (richtung_fall_anwenden, Rechenwind) über dieselben Stunden, sonst über alle Stunden, je mit Vermerk.
       Eine Angabe im Fall wird abgelehnt.
    3. Reihe ohne Richtung: mit feste_richtung diese (Herkunft RICHTUNG_IM_FALL); ohne Angabe bei Rechenwind über 0
       Meldung case_direction_required, bei Windstille keine Richtung (None, Herkunft „Windstille“).
    Das Übersichtsmittel des Protokolls geht nicht ein. Zurück: Kopie."""
    p = dict(prot)
    art = richtung_art(prot)
    if feste_richtung is not None:
        if art != "keine":
            raise Meldung("msg.forcing.case_direction_not_allowed",
                          "Die Reihe hat eine Richtung; eine feste Richtung im Fall ist nicht zulässig",
                          field="forcing.case_direction_deg")
        if not 0 <= float(feste_richtung) <= 360:
            raise Meldung("msg.common.out_of_range", "Richtung: 0 bis 360°", field="forcing.case_direction_deg", min=0, max=360)
        p.update(richtung=float(feste_richtung) % 360.0, richtung_herkunft=RICHTUNG_IM_FALL)
        return p
    if art == "vorgegeben":
        return p
    st = prot["stunden"]
    if art == "keine":
        if any(float(h.get("wind") or 0.0) > 0 for h in st):
            raise Meldung("msg.forcing.case_direction_required",
                          "Die Reihe hat keine Richtung, der Rechenwind ist über 0: der Fall braucht eine feste Richtung",
                          field="forcing.case_direction_deg")
        p.update(richtung=None, richtung_herkunft=RICHTUNG_WINDSTILLE)
        return p
    tag_st = _ortstag(st, tag, utc_versatz)
    r = richtungsmittel([h.get("richtung_gemessen") if _gemessen_mit_richtung(h) else None for h in tag_st],
                        [float(h.get("wind_gemessen", h.get("wind")) or 0.0) for h in tag_st])
    herkunft = f"{RICHTUNG_TAG} (UTC{utc_versatz:+d})"
    if r is None:
        kopie = richtung_fall_anwenden(prot)[0]["stunden"]
        rf = lambda hs: richtungsmittel([h.get("richtung_fall") for h in hs], [float(h.get("wind") or 0.0) for h in hs])   # noqa: E731
        r, herkunft = rf(_ortstag(kopie, tag, utc_versatz)), RICHTUNG_TAG_INTERPOLIERT
        if r is None:
            r, herkunft = rf(kopie), RICHTUNG_KOPIE_INTERPOLIERT
        if r is None:                               # Rechenwind überall 0, oder die Winde heben sich auf (N6)
            windig = any(float(h.get("wind") or 0.0) > 0 for h in kopie)
            p.update(richtung=None, richtung_herkunft=RICHTUNG_AUFGEHOBEN if windig else RICHTUNG_WINDSTILLE)
            return p
        p["richtung_tag_vermerk"] = herkunft
    p.update(richtung=r, richtung_herkunft=herkunft)
    return p


def richtung_grundsatz_pruefen(wind, richtung_fest, richtung_je_stunde=None) -> None:
    """Grundsatz W2 (creu 24.12.2026), eine Prüfung vor dem Bau für alle Wege: jede Stunde mit Rechenwind über 0
    hat eine Richtung, je Stunde (richtung_je_stunde, NaN = keine) oder fest (richtung_fest)."""
    w = np.atleast_1d(np.asarray(wind, dtype=float))
    if richtung_je_stunde is not None:
        ohne = (w > 0) & ~np.isfinite(np.asarray(richtung_je_stunde, dtype=float))
    else:
        ohne = (w > 0) if richtung_fest is None else np.zeros_like(w, dtype=bool)
    if ohne.any():
        raise Meldung("msg.forcing.wind_without_direction", "Wind über 0 ohne Richtung", hours=int(ohne.sum()))


def mindestwind_anwenden(prot: dict, wind_min: float, wind_min_herkunft: str | None = None) -> dict:
    """Mindestwind des Falls auf ein Reihenprotokoll anwenden (DECISIONS W1, Ergänzung F1 vom 23.12.2026).

    Gemeinsam für den Webweg (reihe_ausschnitt beim Einfrieren) und den Direktaufruf von fall_bauen.py: Wind je
    Stunde = max(wind_gemessen, wind_min), immer aus wind_gemessen gerechnet, auch wenn der Kopf schon wind_min
    trägt. Kopf danach: wind_min, wind_min_herkunft (falls angegeben) und wind_angehoben (Stunden). Ohne
    wind_gemessen in einer Stunde: Meldung msg.forcing.wind_min_requires_measured_wind. Das Eingabeprotokoll
    bleibt unverändert; zurück kommt eine Kopie."""
    if not 0 <= wind_min <= 10:
        raise Meldung("msg.common.out_of_range", "Mindestwind: 0 bis 10 m/s", field="simulation.wind_min_ms", min=0, max=10)
    st = prot["stunden"]
    if any(h.get("wind_gemessen") is None for h in st):
        raise Meldung("msg.forcing.wind_min_requires_measured_wind", "Mindestwind neu setzen geht nur mit wind_gemessen in jeder Stunde")
    p = dict(prot)
    p["stunden"] = [dict(h, wind=max(h["wind_gemessen"], wind_min)) for h in st]
    p["wind_min"] = wind_min
    if wind_min_herkunft is not None:
        p["wind_min_herkunft"] = wind_min_herkunft
    p["wind_angehoben"] = sum(h["wind"] > h["wind_gemessen"] for h in p["stunden"])
    return p


def _bogen(a: float, b: float) -> float:
    """Kürzerer Bogen von a nach b in Grad (−180 bis 180]; bei genau 180° im Uhrzeigersinn (+180)."""
    d = (b - a) % 360.0
    return d if d <= 180.0 else d - 360.0


def richtung_fall_anwenden(prot: dict) -> tuple[dict, bool]:
    """Richtung je Stunde für die Reihenkopie eines LES-Falls (DECISIONS W2, Festlegung F-c, creu 23.12.2026).

    Jede Stunde bekommt richtung_fall (Grad, meteorologisch, geografisch): Wind 0 → None (keine Richtung nötig); Wind
    über 0 mit richtung_gemessen → diese; Wind über 0 ohne Richtung → zeitlich linear zwischen der vorigen und der
    nächsten Stunde mit Richtung und Wind über 0 über den kürzeren Bogen (bei genau 180° im Uhrzeigersinn), am Rand die
    nächste vorhandene. Vermerk im Kopf (richtung_fall_vermerk): Zahl, Uhrzeiten (UTC) und längste Lücke der
    interpolierten Stunden. Feste Richtung (kein richtung_fall, Vermerk mit Grund) bei vorgegebener Richtung
    (richtung_herkunft „--richtung“) und bei Reihen ganz ohne Richtung (keine Stunde mit Richtung und Wind über 0).
    Windstille ohne Richtung (richtung None): fest, Grund „windstille“; im Fall „im Fall vorgegeben“: fest, Grund
    „richtung_im_fall“ (creu 24.12.2026). Eine Stunde zählt nur mit gemessenem Wind über 0 als Stunde mit Richtung.
    Alle übrigen Felder bleiben; das Eingabeprotokoll bleibt unverändert. Zurück: (Kopie, Richtung je Stunde)."""
    p = dict(prot)
    st = [dict(h) for h in prot["stunden"]]
    wind = [float(h.get("wind") or 0.0) for h in st]
    gem = [h.get("richtung_gemessen") for h in st]
    if prot.get("richtung_herkunft") in RICHTUNG_VORGEGEBEN:
        grund = "richtung_vorgegeben" if prot["richtung_herkunft"] == "--richtung" else "richtung_im_fall"
        p["richtung_fall_vermerk"] = {"regel": "fix", "grund": grund, "richtung": prot.get("richtung")}
        return p, False
    # Richtungswerte bei gemessenem Wind 0 zählen nicht (W2, creu 24.12.2026); maßgeblich für den Bedarf ist der Rechenwind
    gute = [i for i in range(len(st)) if wind[i] > 0 and _gemessen_mit_richtung(st[i])]
    if not gute:
        grund = "windstille" if prot.get("richtung") is None else "reihe_ohne_richtung"
        p["richtung_fall_vermerk"] = {"regel": "fix", "grund": grund, "richtung": prot.get("richtung")}
        return p, False
    interpoliert = []
    for i, h in enumerate(st):
        if wind[i] <= 0:
            h["richtung_fall"] = None
        elif _gemessen_mit_richtung(st[i]):
            h["richtung_fall"] = round(float(gem[i]) % 360.0, 6)
        else:
            vor = max((j for j in gute if j < i), default=None)
            nach = min((j for j in gute if j > i), default=None)
            if vor is None or nach is None:
                w = float(gem[nach if vor is None else vor])
            else:
                a = float(gem[vor])
                w = a + _bogen(a, float(gem[nach])) * (i - vor) / (nach - vor)
            h["richtung_fall"] = round(w % 360.0, 6)
            interpoliert.append(i)
    luecke = laengste = 0
    for i in range(len(st)):
        luecke = luecke + 1 if i in interpoliert else 0
        laengste = max(laengste, luecke)
    p["stunden"] = st
    p["richtung_fall_vermerk"] = {"regel": "var", "interpoliert": len(interpoliert),
                                  "uhrzeiten_utc": [st[i].get("utc") for i in interpoliert], "laengste_luecke_h": laengste}
    return p, True


def richtung_modellrahmen(richtung_fall: np.ndarray, drehung_grad: float) -> np.ndarray:
    """Richtung je Stunde im Modellrahmen: (richtung_fall − drehung_grad) mod 360, NaN bleibt (DECISIONS W2)."""
    return (np.asarray(richtung_fall, dtype=float) - float(drehung_grad)) % 360.0


def reihe_laden(pfad) -> Reihe:
    """Protokoll von station_antrieb.py/antrieb_bauen.py (<name>_protokoll.json) als Reihe."""
    import json
    from pathlib import Path
    d = json.loads(Path(pfad).read_text(encoding="utf-8"))
    st = d["stunden"]
    zeiten = [datetime.fromisoformat(s["utc"]) for s in st]
    if any((b - a) != timedelta(hours=1) for a, b in zip(zeiten, zeiten[1:])):
        raise Meldung("msg.forcing.series_hours_not_contiguous", "Stunden nicht lückenlos",
                      series=Path(pfad).stem.removesuffix("_protokoll"), nur_protokoll={"path": str(pfad)})
    arr = lambda k: np.array([s[k] for s in st], dtype=float)   # noqa: E731
    mit_strahlung = all(k in st[0] for k in ("sw_global", "sw_dif", "lw"))
    # Strahlung: Protokoll und Reihenkopie behalten den Messwert, gerechnet wird mit dem begrenzten Wert (eine Stelle
    # für alle Reihen und Rechenarten, auch LES; nicht einstellbar; creu 24.12.2026)
    sw, sw_dif = strahlung_rechenwerte(arr("sw_global"), arr("sw_dif")) if mit_strahlung else (None, None)
    # Messhöhen sind optional; fehlt die Windhöhe, gilt 10 m als vermerkte Annahme (fall.json antrieb.wind_hoehe_herkunft)
    h_wind = (d.get("messhoehen_m") or {}).get("wind")
    return Reihe(zeiten=zeiten, t=arr("t_c"), rh=arr("rh"), wind=arr("wind"), p=arr("p_hpa") * 100.0,
                 richtung=None if d.get("richtung") is None else float(d["richtung"]),   # None: Windstille (W2)
                 sw=sw, sw_dif=sw_dif,
                 lw=arr("lw") if mit_strahlung else None,
                 wasser=arr("wasser_c") if all("wasser_c" in s for s in st) else None, quelle=str(pfad),
                 wind_hoehe_m=float(h_wind) if h_wind else WIND_HOEHE_ANNAHME_M, wind_hoehe_annahme=not h_wind,
                 richtung_fall=(np.array([np.nan if s.get("richtung_fall") is None else s["richtung_fall"] for s in st],
                                         dtype=float) if any("richtung_fall" in s for s in st) else None))


# Wassertemperatur ohne Messung, Meteo-Profil oder Standortwert (Festlegung Projektleiter 05.12.2026): Annahme
# nach meteorologischer Jahreszeit statt PALMs stiller Vorgabe 283 K für jeden Wasserkörper. Herbst liegt in der
# Mitte zwischen Frühjahr (PALM-Vorgabe) und Sommer. Die Annahme ist Einstiegswert im Assistenten und Rückfall im
# Fallbau; Fallbericht und Rezept halten Wert und Quelle fest.
PALM_WASSER_C = 283.0 - 273.15
WASSER_JAHRESZEIT_C = {"winter": 4.0, "fruehjahr": round(PALM_WASSER_C, 2), "sommer": 19.0,
                       "herbst": round((19.0 - PALM_WASSER_C) / 2 + PALM_WASSER_C, 2)}
JAHRESZEIT = {12: "winter", 1: "winter", 2: "winter", 3: "fruehjahr", 4: "fruehjahr", 5: "fruehjahr",
              6: "sommer", 7: "sommer", 8: "sommer", 9: "herbst", 10: "herbst", 11: "herbst"}


def wasser_annahme(monat: int) -> tuple[float, str]:
    """Angenommene Wassertemperatur (°C) und Jahreszeit für einen Monat (1–12)."""
    j = JAHRESZEIT[int(monat)]
    return WASSER_JAHRESZEIT_C[j], j


def wasser_tagesmittel(r: Reihe, tag, utc_versatz: int) -> float | None:
    """Mittel der gemessenen Wassertemperatur über den Ortstag (°C), sonst None."""
    if r.wasser is None:
        return None
    t0 = datetime.combine(tag, datetime.min.time()) - timedelta(hours=utc_versatz)
    return float(np.mean([r.wasser[r.index(t0 + timedelta(hours=h))] for h in range(24)]))


def reihe_als_simple(r: Reihe, tag, utc_versatz: int, basis: SimpleForcing | None = None) -> SimpleForcing:
    """Kennwerte des Ortstags (Min/Max mit Uhrzeit, Windmittel) als SimpleForcing.

    Für Vorlauf (spinup_pt_mean/-amplitude), Puffer und Oberflächenmodus; die LES-Profile
    kommen aus der Reihe selbst (synthetic_yaml_reihe).
    """
    from dataclasses import replace
    t0 = datetime.combine(tag, datetime.min.time()) - timedelta(hours=utc_versatz)
    idx = [r.index(t0 + timedelta(hours=h)) for h in range(24)]
    t, rh, w = r.t[idx], r.rh[idx], r.wind[idx]

    def stunden(x):        # über den Tag konstant: Max 12 h nach Min (Verlauf bleibt flach)
        lo, hi = int(x.argmin()), int(x.argmax())
        return lo, (hi if hi != lo else (lo + 12) % 24)
    (h_tn, h_tx), (h_rn, h_rx) = stunden(t), stunden(rh)
    return replace(basis or SimpleForcing(), t_min=float(t.min()), h_t_min=h_tn,
                   t_max=float(t.max()), h_t_max=h_tx, rh_min=float(rh.min()),
                   h_rh_min=h_rn, rh_max=float(rh.max()), h_rh_max=h_rx,
                   wind_10m=float(w.mean()), richtung=r.richtung, p_boden=float(r.p[idx].mean()),
                   wind_hoehe_m=r.wind_hoehe_m)


def reihenprofile(r: Reihe, f: SimpleForcing, q_druck: str = "fall", richtung=None):
    """Stündliche Profile aus der Messreihe (nicht periodisch).

    Wie stundenprofile, aber mit gemessenem T, rH und Wind je Stunde; Richtung aus f (bei
    gedrehtem Gitter dort schon in den Modellrahmen umgerechnet). Θ0 (Morgenprofil) ist Θ des
    Minimums von T über die 24 h bis zur jeweiligen Stunde (am Reihenanfang über die vorhandenen), mit dem
    Bodendruck des Falls f.p_boden.
    q_druck: "fall" (Vorgabe, Fallbau seit Block A, 23.12.2026) rechnet q mit dem Bodendruck des Falls f.p_boden für
    jede Stunde (DECISIONS 21.12., S0-2, fall.json druck.q = "p_boden"); "stunde" mit dem gemessenen Druck je Stunde
    r.p, wie vorher gerechnet (Profilansicht älterer Fälle, speicher.fall_profile).
    richtung: Richtung je Stunde im Modellrahmen (DECISIONS W2, Fälle mit richtung_regel „var“; richtung_modellrahmen);
    ohne Angabe die feste Richtung aus f.
    """
    if q_druck not in ("fall", "stunde"):
        raise ValueError(f"q_druck {q_druck!r}: 'fall' oder 'stunde'")
    theta_0 = theta_aus_t(np.array([r.t[max(0, i - 23):i + 1].min() for i in range(len(r.t))]), f.p_boden)
    p = np.full(len(r.t), f.p_boden) if q_druck == "fall" else r.p
    return _profile(f, r.t, r.rh, p, r.wind, theta_0, richtung)


def _synthetic_text(p, idx, zeiten, kopf, case, base, gitter, nz, winddamp, p_surf, boden_t_k, boden=None) -> str:
    def liste(a, n=4):
        return "[" + ", ".join(f"{x:.{n}f}" for x in a) + "]"

    def var(name, arr, n):
        zeilen = [f"        {name}:", "            profiles:"]
        zeilen += [f"                - {liste(arr[i], n)}" for i in idx]
        zeilen.append(f"            heights: {liste(p['z'], 1)}")
        zeilen.append("            times:")
        zeilen += [f"                - {zt}" for zt in zeiten]
        return zeilen

    out = [
        kopf,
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
        f"    length: {len(zeiten) - 1} h",
        "    timestep: 1 h",
        "verbosity: 2",
        "synthetic:",
        f"    p_surf: {p_surf:.1f}",
        "    prof_vars:",
    ]
    out += var("pt", p["pt"], 3) + var("qv", p["qv"], 6) + var("u", p["u"], 3) + var("v", p["v"], 3)
    out += ["        w:", "            profiles:", "                - [0.0]", "            heights: [0.0]"]
    # Boden immer mit acht Werten auf den PALM-Schichtmitten (Projektleiter 22.12.2026, S0-5): Temperatur aus dem
    # Fallbau (boden.anfangszustand, K), Experteneinstellungen haben Vorrang. Den tiefen Rand setzt PALM gleich der
    # untersten Schicht (land_surface_model_mod.f90:3589).
    from .palm_parameter import BODENTIEFEN_M
    n = len(BODENTIEFEN_M)
    boden = boden or {}
    if len(boden_t_k) != n:
        raise ValueError(f"Bodentemperatur braucht {n} Werte auf BODENTIEFEN_M")
    t_boden = [t + T0 for t in boden["soil_temperature_c"]] if "soil_temperature_c" in boden else list(boden_t_k)
    feuchte = boden.get("soil_moisture", [0.25] * n)
    out += ["        soil_t:", "            profiles:",
            f"                - {liste(t_boden)}",
            f"            heights: {liste(BODENTIEFEN_M)}",
            "        soil_m:", "            profiles:",
            f"                - {liste(feuchte)}",
            f"            heights: {liste(BODENTIEFEN_M)}"]
    if winddamp:
        out += ["winddamp:", "    damping_dist: 2", "    num_zeroed: 1", "    stagger_method: minimum"]
    out.append("")
    return "\n".join(out)


def synthetic_yaml(f: SimpleForcing, case: str, base: str, tag: datetime,
                   stunde_von: int = 0, stunde_bis: int = 24, nz: int | None = None,
                   gitter: dict | None = None, utc_versatz: int = 0,
                   winddamp: bool = True, boden: dict | None = None, *, boden_t_k) -> str:
    """Konfiguration für PALM-meteo (Task synthetic, optional winddamp) als YAML-Text.

    tag: Datum 00:00. Die Uhrzeiten von Tmin/Tmax usw. gelten als Ortszeit;
    utc_versatz (z. B. 2 für MESZ) verschiebt die Zeitstempel nach UTC, wie
    origin_date_time in PALM. Profile stündlich von stunde_von bis stunde_bis
    (einschließlich, Ortszeit). gitter: Ergebnis von domain.vertikales_gitter;
    setzt dz, nz und die Streckungsparameter gleich wie in der PALM-Namelist. boden_t_k: Bodentemperatur in K auf
    palm_parameter.BODENTIEFEN_M (boden.anfangszustand).
    """
    p = stundenprofile(f)
    stunden = list(range(stunde_von, stunde_bis + 1))
    idx = [h % 24 for h in stunden]
    zeiten = [(tag + timedelta(hours=h - utc_versatz)).strftime("%Y-%m-%d %H:%M:%S") for h in stunden]
    return _synthetic_text(p, idx, zeiten, f"# Erzeugt von klimacheck_core.antrieb ({f})", case, base, gitter, nz,
                           winddamp, f.p_boden, boden_t_k, boden)


def synthetic_yaml_reihe(r: Reihe, f: SimpleForcing, case: str, base: str, von_utc: datetime, stunden: int,
                         gitter: dict | None = None, winddamp: bool = True, boden: dict | None = None, *,
                         boden_t_k, richtung=None) -> str:
    """Wie synthetic_yaml, aber mit den gemessenen Stundenprofilen der Reihe ab von_utc.

    p_surf ist der Bodendruck des Falls f.p_boden (gemessenes Mittel, vom Fallbau gesetzt); boden_t_k wie bei
    synthetic_yaml. richtung: Richtung je Stunde im Modellrahmen (DECISIONS W2), sonst die feste Richtung f.richtung.
    """
    p = reihenprofile(r, f, richtung=richtung)
    i0 = r.index(von_utc)
    r.index(von_utc + timedelta(hours=stunden))
    idx = list(range(i0, i0 + stunden + 1))
    zeiten = [r.zeiten[i].strftime("%Y-%m-%d %H:%M:%S") for i in idx]
    kopf = (f"# Erzeugt von klimacheck_core.antrieb aus der Messreihe {r.quelle}; "
            + ("Richtung je Stunde" if richtung is not None else "Windstille ohne Richtung" if f.richtung is None
               else f"Richtung {f.richtung:g} Grad"))
    return _synthetic_text(p, idx, zeiten, kopf, case, base, gitter, None, winddamp, f.p_boden, boden_t_k, boden)


def strahlung_reihe(r: Reihe, von_utc: datetime, stunden: int) -> dict:
    """Externe Strahlung für PALM (radiation_scheme 'external') ab von_utc, stündlich.

    time_rad in s ab origin_date_time. PALM nutzt den ersten Wert bei Modellzeit null.
    Danach interpoliert es zur Strahlungszeit plus Modellzeitschritt, höchstens bis zur
    nächsten Stützstelle. Der Vorlauf rechnet clear-sky (radiation_model_mod.f90, PALM 25.10.1).
    """
    if r.sw is None:
        raise Meldung("msg.forcing.series_without_radiation", "Antriebsreihe ohne Strahlung")
    i0 = r.index(von_utc)
    r.index(von_utc + timedelta(hours=stunden))
    idx = range(i0, i0 + stunden + 1)
    return {"origin_utc": von_utc.strftime("%Y-%m-%d %H:%M:%S"), "quelle": r.quelle,
            "time_rad": [3600.0 * k for k in range(stunden + 1)],
            "rad_sw_in": [float(r.sw[i]) for i in idx], "rad_sw_in_dif": [float(r.sw_dif[i]) for i in idx],
            "rad_lw_in": [float(r.lw[i]) for i in idx], "einheit": "W/m2",
            "bezug": "horizontal; Globalstrahlung, diffuser Anteil, langwellige Gegenstrahlung"}


def cos_zenit(breite: float, laenge: float, tag_im_jahr: int, sekunde_utc: float) -> float:
    """Kosinus des Sonnenzenitwinkels wie PALM solar_angle (time_integration_spinup.f90, Z. 600–630) und
    calc_zenith (radiation_model_mod.f90): Deklinationskonstanten decl_1..3 (Z. 2490–2492), Stundenwinkel
    2π · s/86400 + λ − π, ohne Zeitgleichung."""
    phi, lam = math.radians(breite), math.radians(laenge)
    d2 = 2.0 * math.pi / 365.0
    dekl = math.asin(math.sin(math.radians(23.45)) * math.sin(d2 * tag_im_jahr - d2 * 81.0))
    h = 2.0 * math.pi * (sekunde_utc / 86400.0) + lam - math.pi
    return math.sin(phi) * math.sin(dekl) + math.cos(phi) * math.cos(dekl) * math.cos(h)


def sonnenhoehe(breite: float, laenge: float, tag_im_jahr: int, sekunde_utc: float) -> float:
    """Sonnenhöhe in Grad wie PALM (radiation_model_mod.f90 in PALM 25.10.1, Zeile 2490 ff. und 7983 ff.).

    Deklination asin(sin 23,45° · sin(2π/365 · (Tag − 81))), Stundenwinkel 2π · s/86400 + λ − π;
    ohne Zeitgleichung, wie in PALM.
    """
    cz = cos_zenit(breite, laenge, tag_im_jahr, sekunde_utc)
    return math.degrees(math.asin(max(-1.0, min(1.0, cz))))


VORLAUF_VERFAHREN = ("extreme", "wettergang")
VORLAUF_STUNDEN = 24


def _cos_zenit_palm(breite, laenge, t_utc: datetime) -> float:
    """cos(Zenit) zum UTC-Zeitpunkt, Tag des Jahres und Sekunde des Tags wie PALM get_date_time."""
    s = t_utc.hour * 3600 + t_utc.minute * 60 + t_utc.second
    return cos_zenit(breite, laenge, t_utc.timetuple().tm_yday, float(s))


# ---------------------------------------------------------------- Strahlung: Messwert behalten, Rechenwert begrenzen
# Entscheidung creu 24.12.2026. PALM rechnet die Direktstrahlung als global − diffus ohne Untergrenze
# (radiation_model_mod.f90, radiation_external, Z. 6239). Bei der Projektion auf Flächen verwendet PALM
# den Zenitkosinus mit Untergrenze (sun_direct_factor). Gerechnet wird hier mit sw = max(global, 0)
# und diffus = min(max(diffus, 0), sw). Die Differenz im Treiber ist damit nichtnegativ.
# Die Einstufung unten steuert nur die Meldung, nicht die Begrenzung.
#
# Grenzen nach den BSRN-Prüfungen (Long und Dutton 2002, BSRN Global Network recommended QC tests, V2.0, literatur.bib
# long_dutton2002_bsrn_qc; Zahlen am PDF geprüft 24.12.2026: S. 1 Physically Possible Limits, Min −4 W/m² für Global SWdn und Diffuse SW; S. 3 Diffuse Ratio).
# Das Dokument nennt keine Mittelungszeit; hier auf Stundenwerte angewendet. BSRN lässt genau 75° offen (SZA < 75° und
# 93° > SZA > 75°); hier zählt 75° zum Bereich bis 93°.
STRAHLUNG_MIN_W_M2 = -4.0               # physikalisch möglich, untere Grenze global und diffus; darunter Ablehnung
DIFFUS_GLOBAL_MIN_W_M2 = 50.0           # Verhältnistest nur bei global darüber
DIFFUS_ZENIT_HOCH_GRAD = 75.0           # Zenitwinkel darunter: diffus/global < DIFFUS_VERHAELTNIS_HOCH
DIFFUS_ZENIT_NACHT_GRAD = 93.0          # Zenitwinkel 75° bis darunter: diffus/global < DIFFUS_VERHAELTNIS_TIEF
DIFFUS_VERHAELTNIS_HOCH = 1.05
DIFFUS_VERHAELTNIS_TIEF = 1.10
# Eigene Annahme (creu 24.12.2026), BSRN hat dort keinen Test: bei global ≤ 50 W/m² oder Zenitwinkel ≥ 93° gilt
# diffus über global bis zu dieser Differenz als minimal.
DIFFUS_DIFFERENZ_EIGEN_W_M2 = 5.0
STRAHLUNG_ZEITEN_MAX = 10               # Zeitpunkte großer Abweichungen im Bericht, danach „und n weitere“


def strahlung_rechenwerte(sw_global, sw_dif) -> tuple[np.ndarray, np.ndarray]:
    """Rechenwerte für PALM aus den Messwerten: global ≥ 0, diffus zwischen 0 und global."""
    sw = np.maximum(np.asarray(sw_global, dtype=float), 0.0)
    return sw, np.minimum(np.maximum(np.asarray(sw_dif, dtype=float), 0.0), sw)


def lage_wgs84(lage: dict | None) -> tuple[float, float] | None:
    """(breite, laenge) aus einer Stationslage ({"breite", "laenge"} oder {"rechtswert", "hochwert", "epsg"}), sonst None."""
    if not isinstance(lage, dict):
        return None
    if {"breite", "laenge"} <= set(lage):
        return float(lage["breite"]), float(lage["laenge"])
    if {"rechtswert", "hochwert", "epsg"} <= set(lage):
        from .standort import nach_wgs84
        return nach_wgs84(float(lage["rechtswert"]), float(lage["hochwert"]), int(lage["epsg"]))
    return None


def diffus_einstufen(sw_global: float, sw_dif: float, zenit_grad: float) -> str:
    """„minimal“ oder „gross“ für eine Stunde mit diffus über global (Grenzen oben)."""
    if sw_global > DIFFUS_GLOBAL_MIN_W_M2 and zenit_grad < DIFFUS_ZENIT_HOCH_GRAD:
        return "minimal" if sw_dif / sw_global < DIFFUS_VERHAELTNIS_HOCH else "gross"
    if sw_global > DIFFUS_GLOBAL_MIN_W_M2 and zenit_grad < DIFFUS_ZENIT_NACHT_GRAD:
        return "minimal" if sw_dif / sw_global < DIFFUS_VERHAELTNIS_TIEF else "gross"
    return "minimal" if sw_dif - sw_global <= DIFFUS_DIFFERENZ_EIGEN_W_M2 else "gross"   # eigene Annahme


def strahlung_pruefen(zeiten_utc, sw_global, sw_dif, lage: tuple[float, float] | None, versatz_min: int = 0) -> dict:
    """Abweichungen der gemessenen Strahlung, für Upload, Kommandozeile und Fallbau.

    negativ: Anzahl negativer Werte (global und diffus); begrenzt: Stunden, deren Rechenwert vom Messwert abweicht;
    diffus_ueber_global mit größter Differenz (W/m²); mit Lage (breite, laenge in WGS84, projizierte Lagen vorher mit
    lage_wgs84 umrechnen) die Einstufung je Stunde mit dem Zenitwinkel zur Stunde in UTC (cos_zenit), sonst einstufung
    „ohne_lage“. Negative Werte gehen mit 0 in die Einstufung ein (Nachtrag creu 24.12.2026). versatz_min: Bezugszeitpunkt
    des Sonnenstands relativ zum Zeitstempel (Zeitbezug der CSV, reihen_import.ZEITBEZUG_VERSATZ_MIN; creu 24.12.2026);
    die gemeldeten Zeitpunkte bleiben die Zeitstempel.
    """
    roh_g, roh_d = np.asarray(sw_global, dtype=float), np.asarray(sw_dif, dtype=float)
    rg, rd = strahlung_rechenwerte(roh_g, roh_d)
    g, d = np.maximum(roh_g, 0.0), np.maximum(roh_d, 0.0)
    ueber = [i for i in range(len(g)) if d[i] > g[i]]
    aus = {"stunden": len(g), "negativ": int((roh_g < 0).sum() + (roh_d < 0).sum()),
           "begrenzt": int(((rg != roh_g) | (rd != roh_d)).sum()), "diffus_ueber_global": len(ueber),
           "max_differenz_w_m2": round(float(max(d[i] - g[i] for i in ueber)), 1) if ueber else None,
           "einstufung": "bsrn_stundenwerte" if lage else "ohne_lage", "minimal": None, "gross": None,
           "gross_max_differenz_w_m2": None, "gross_zeiten_utc": [], "gross_weitere": 0}
    if lage:
        gross = []
        for i in ueber:
            t = zeiten_utc[i]
            t = datetime.fromisoformat(t) if isinstance(t, str) else t
            z = math.degrees(math.acos(max(-1.0, min(1.0, _cos_zenit_palm(lage[0], lage[1],
                                                                           t + timedelta(minutes=versatz_min))))))
            if diffus_einstufen(float(g[i]), float(d[i]), z) == "gross":
                gross.append((i, t))
        aus.update(minimal=len(ueber) - len(gross), gross=len(gross),
                   gross_max_differenz_w_m2=round(float(max(d[i] - g[i] for i, _ in gross)), 1) if gross else None,
                   gross_zeiten_utc=[t.isoformat() for _, t in gross[:STRAHLUNG_ZEITEN_MAX]],
                   gross_weitere=max(0, len(gross) - STRAHLUNG_ZEITEN_MAX))
    return aus


def _de(x: float, stellen: int = 2) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def strahlung_text(p: dict) -> str:
    """Abschnitt für HERKUNFT.md (deutsch)."""
    z = [f"- Stunden mit Strahlung: {p['stunden']}; negative Werte (global und diffus): {p['negativ']}; "
         f"Stunden mit begrenztem Rechenwert: {p['begrenzt']}."]
    if p["einstufung"] == "ohne_lage":
        z.append(f"- Diffus über global: {p['diffus_ueber_global']} Stunden"
                 + (f", größte Differenz {_de(p['max_differenz_w_m2'], 1)} W/m²" if p["diffus_ueber_global"] else "")
                 + "; Einstufung ohne Lage nicht möglich.")
    else:
        zeiten = ", ".join(p["gross_zeiten_utc"]) + (f" und {p['gross_weitere']} weitere" if p["gross_weitere"] else "")
        z.append(f"- Diffus über global: {p['minimal']} minimal, {p['gross']} groß"
                 + (f" (größte Differenz {_de(p['gross_max_differenz_w_m2'], 1)} W/m²; UTC {zeiten})" if p["gross"] else "")
                 + ".")
    z.append(f"- Gerechnet wird mit global ≥ 0 und diffus zwischen 0 und global (klimacheck_core.antrieb."
             f"strahlung_rechenwerte); die Messwerte bleiben in Protokoll und Rohdatei. Einstufung nach den BSRN-Prüfungen "
             f"(Long und Dutton, V2.0; nennt keine Mittelungszeit; hier auf Stundenwerte angewendet): minimal bei global > "
             f"{DIFFUS_GLOBAL_MIN_W_M2:g} W/m² und Zenitwinkel < {DIFFUS_ZENIT_HOCH_GRAD:g}° diffus/global < "
             f"{_de(DIFFUS_VERHAELTNIS_HOCH)}, bei Zenitwinkel {DIFFUS_ZENIT_HOCH_GRAD:g}° bis < {DIFFUS_ZENIT_NACHT_GRAD:g}° "
             f"< {_de(DIFFUS_VERHAELTNIS_TIEF)}; bei global ≤ {DIFFUS_GLOBAL_MIN_W_M2:g} W/m² oder Zenitwinkel ≥ "
             f"{DIFFUS_ZENIT_NACHT_GRAD:g}° eigene Annahme: Differenz bis {DIFFUS_DIFFERENZ_EIGEN_W_M2:g} W/m². Darüber groß.")
    return "\n".join(z) + "\n"


def vorlauf_fenster_h(vorlaufdauer_h: float) -> int:
    """Anpassungsfenster der Vorlauf-Luft in vollen Stunden: die Vorlaufdauer, mindestens 24 h (DECISIONS 21.12., S0-4)."""
    return max(VORLAUF_STUNDEN, int(math.ceil(vorlaufdauer_h)))


def vorlauf_stunden(beginn_utc: datetime, vorlaufdauer_h: float = VORLAUF_STUNDEN) -> list[datetime]:
    """Die vollen Stunden des Anpassungsfensters, beide Enden eingeschlossen: beginn − N h … beginn (UTC),
    N = max(24, Vorlaufdauer); bei 24 h also 25 Werte."""
    n = vorlauf_fenster_h(vorlaufdauer_h)
    return [beginn_utc - timedelta(hours=n - k) for k in range(n + 1)]


def vorlauf_luft(stunden_utc: list, t_c, p_boden: float, beginn_utc: datetime, breite: float, laenge: float,
                 verfahren: str = "extreme", utc_versatz: int = 0) -> dict:
    """spinup_pt_mean und spinup_pt_amplitude (Θ, K) für PALMs Vorlauf-Luft (DECISIONS 21.12., S0-4).

    PALM setzt im Vorlauf pt = spinup_pt_mean + spinup_pt_amplitude · cos(Zenit), mit der Zeit
    simulated_time − spinup_time − 3600 s ab origin_date_time (time_integration_spinup.f90, Z. 272–276), also
    cos(Zenit) eine Stunde vor dem jeweiligen Zeitpunkt τ ∈ [beginn − N h, beginn]. N ergibt sich aus den
    Stundenwerten (vorlauf_stunden: beginn − N h … beginn, beide Enden eingeschlossen, N = max(24 h, Vorlaufdauer));
    Θ mit dem Bodendruck des Falls.

    extreme: Mittel und Amplitude so, dass Minimum und Maximum der PALM-Formel über das Fenster genau Tmin und Tmax
    der Stunden treffen. wettergang: kleinste Quadrate gegen die Stundenwerte.
    """
    if verfahren not in VORLAUF_VERFAHREN:
        raise Meldung("msg.case_recipe.spinup_air_method_invalid", f"Vorlaufverfahren {verfahren!r} unbekannt",
                      method=str(verfahren), allowed=", ".join(VORLAUF_VERFAHREN))
    t = np.asarray(t_c, dtype=float)
    if len(stunden_utc) != len(t) or len(t) < 2:
        raise ValueError("Stunden und Temperaturen passen nicht zusammen")
    if stunden_utc[-1] != beginn_utc:
        raise ValueError("Die Stundenwerte enden nicht mit dem Rechenbeginn")
    n_min = round((beginn_utc - stunden_utc[0]).total_seconds() / 60.0)
    ex = float(exner(p_boden))
    th = (t + T0) / ex
    verzug = timedelta(hours=1)
    gitter = [stunden_utc[0] + timedelta(minutes=m) for m in range(n_min + 1)]   # Minutentakt über [beginn − N h, beginn]
    c_gitter = np.array([_cos_zenit_palm(breite, laenge, z - verzug) for z in gitter])
    c = np.array([_cos_zenit_palm(breite, laenge, z - verzug) for z in stunden_utc])
    if verfahren == "extreme":
        amp = (th.max() - th.min()) / (c_gitter.max() - c_gitter.min())
        mittel = th.max() - amp * c_gitter.max()
    else:
        mittel, amp = (float(x) for x in np.linalg.lstsq(np.vstack([np.ones_like(c), c]).T, th, rcond=None)[0])
    formel = (mittel + amp * c_gitter) * ex - T0                           # PALM-T im Vorlauf, °C
    modell = (mittel + amp * c) * ex - T0
    abw = modell - t
    i = int(np.argmax(np.abs(abw)))
    ort = stunden_utc[i] + timedelta(hours=utc_versatz)
    return {"verfahren": verfahren, "spinup_pt_mean_k": round(float(mittel), 4),
            "spinup_pt_amplitude_k": round(float(amp), 4), "p_boden_pa": float(p_boden),
            "stunden_utc": [stunden_utc[0].isoformat(), stunden_utc[-1].isoformat()],
            "fenster_h": n_min / 60.0, "stundenwerte": len(stunden_utc),
            "t_min_c": round(float(t.min()), 3), "t_max_c": round(float(t.max()), 3),
            "formel_t_min_c": round(float(formel.min()), 3), "formel_t_max_c": round(float(formel.max()), 3),
            "abweichung_mittel_k": round(float(abw.mean()), 3), "abweichung_max_k": round(float(abw[i]), 3),
            "abweichung_max_utc": stunden_utc[i].isoformat(), "abweichung_max_ortszeit": ort.strftime("%H:%M"),
            "hinweis": "PALMs Form legt das Maximum etwa 1 h nach dem Sonnenhöchststand "
                       "(time_integration_spinup.f90, Z. 269–276)"}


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


SONNE_AB_GRAD = 1.5     # PALM min_stable_coszen = 0.0262, „default equals 1.5 deg above horizon“
                        # (radiation_model_mod.f90, Z. 451); DECISIONS 21.12., S0-9


def rechenbeginn(tag: datetime, modus: str, von: int, bis: int, sonne_ab, utc_versatz: int, breite=None, laenge=None):
    """Rechenfenster und Rechenbeginn wie im Fallbau: mit sonne_ab das Sonnenfenster (les_fenster; LES und RANS ab
    00:00 Ortszeit), Rechenbeginn im Oberflächenmodus am Fensterende, sonst am Fensteranfang, in UTC.
    Rückgabe (von, bis, beginn, ende, beginn_utc); beginn/ende exakt (Ortszeit-Stunden) oder None ohne sonne_ab.
    Vorlaufbeginn = beginn_utc − Vorlaufdauer (fall_bauen.py, Bodenstart; Fallrezept-Prüfsummen)."""
    b0 = b1 = None
    if sonne_ab is not None:
        von, bis, b0, b1 = les_fenster(breite, laenge, tag.date(), sonne_ab, utc_versatz, modus in ("les", "rans"))
    beginn_utc = tag + timedelta(hours=(bis if modus == "oberflaeche" else von) - utc_versatz)
    return von, bis, b0, b1, beginn_utc


def les_fenster(breite: float, laenge: float, tag, mindest_hoehe: float = SONNE_AB_GRAD,
                utc_versatz: int | None = None, beginn_mitternacht: bool = False) -> tuple[int, int, float, float]:
    """LES-Fenster in vollen Stunden Ortszeit, in dem die Sonne höher als mindest_hoehe steht.
    utc_versatz ist Pflicht (keine Vorgabe 2; Ortszeit des Falls, creu 24.12.2026).

    Rückgabe (von, bis, beginn, ende): beginn/ende exakt in Ortszeit-Stunden (Sonne über mindest_hoehe);
    von auf die volle Stunde abgerundet, bis aufgerundet (DECISIONS 21.12., S0-9), damit das Fenster die
    Sonnenzeit ganz umfasst (PALM-meteo-Antrieb ist stündlich). beginn_mitternacht: von = 0, also 00:00 Ortszeit
    des Lauftags; das Ende bleibt der Sonnenuntergang (LES-Beginn, Projektleiter 22.12.2026, ersetzt den Beginn
    aus S0-9).
    """
    if utc_versatz is None:
        raise Meldung("msg.local_time.utc_offset_required", "UTC-Versatz des Falls fehlt")
    doy = tag.timetuple().tm_yday
    stunden = [i / 60.0 for i in range(24 * 60 + 1)]                  # Ortszeit, Minutentakt
    ueber = [s for s in stunden
             if sonnenhoehe(breite, laenge, doy, ((s - utc_versatz) % 24) * 3600.0) > mindest_hoehe]
    if not ueber:
        raise Meldung("msg.forcing.sun_below_min_elevation", f"Sonne erreicht {mindest_hoehe}° an diesem Tag nicht", sun_elevation_min_deg=mindest_hoehe, date=tag.isoformat())
    beginn, ende = min(ueber), max(ueber)
    return 0 if beginn_mitternacht else int(math.floor(beginn)), int(math.ceil(ende)), beginn, ende
