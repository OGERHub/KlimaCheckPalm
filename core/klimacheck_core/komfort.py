"""UTCI in der Nachbearbeitung, vor allem für den Oberflächenmodus.

PALM rechnet BIO im Vorlauf nicht (nur ``time_integration.f90`` ruft
``bio_calculate_thermal_index_maps`` auf). Für den Oberflächenmodus wird UTCI daher hier aus
Lufttemperatur, Feuchte, T_mrt und einem 10-m-Wind berechnet.

Verfahren: das operationelle UTCI-Polynom nach Bröde et al. (2012), über ``pythermalcomfort``
(Tartarini und Schiavon 2020, MIT-Lizenz), Funktion ``models.utci`` mit ``limit_inputs=True``:
Eingaben außerhalb des Gültigkeitsbereichs des Polynoms ergeben NaN statt eines extrapolierten
Werts. Das ist derselbe Rechenweg wie ``legacy/klimacheck-v0.8/app/comfort.py``; die externe
Prüfung (``docs/external-review.md``) hat ihn gegen die Original-Testdaten von Bröde
(Zenodo 5503968) nachgerechnet.

Windkonvention: UTCI ist für den Wind in 10 m Höhe definiert. ``utci`` erwartet einen 10-m-Wind.
Oberflächenmodus: der 10-m-Wind des Meteo-Profils (fest). LES: der lokale Wind in 1,5 m als
euklidischer Betrag aus u, v, w (nicht die Summe der Komponentenbeträge wie PALM-BIO, externe
Prüfung E1), mit ``wind_auf_10m`` wie PALM auf 10 m umgerechnet.
"""
from __future__ import annotations

import numpy as np

from .meldungen import Laufzeitfehler

from .antrieb import G, P0, RD_D_RV, T0, druck_hoehe, exner, magnus  # noqa: F401

QUELLE = ("UTCI-Polynom nach Bröde et al. (2012) über pythermalcomfort.models.utci "
          "(Tartarini und Schiavon 2020), limit_inputs=True")


def lufttemperatur(theta_k, z, p_boden=None):
    """Lufttemperatur (°C) und Druck (Pa) in der Höhe z (m) über dem Boden aus Θ (K) (DECISIONS 21.12., S0-3).

    ta = Θ·Exner(p(z)) − 273,15 mit hydrostatischem p(z) aus dem Bodendruck des Falls wie PALM barometric_formula;
    Bezugstemperatur am Boden Θ·Exner(p_boden) je Zelle. Bei 1000 hPa weicht das um (0,0098 − g/c_p)·z ≈ 4e-5 K/m
    von der früheren Rechnung ab. Ohne Bodendruck (Fälle vor S0, S0-7) bleibt die frühere Rechnung wie PALM-BIO
    unverändert: Θ − 273,15 − 0,0098·z (biometeorology_mod.f90, Z. 1499/1517, ohne Druck), p = 1000 hPa.
    """
    theta_k = np.asarray(theta_k, dtype=float)
    if p_boden is None:
        return theta_k - T0 - 0.0098 * np.asarray(z, dtype=float), P0
    pz = druck_hoehe(p_boden, theta_k * exner(p_boden), z)
    return theta_k * exner(pz) - T0, pz


def druck_aus_t(ta_c, z, p_boden=None):
    """Hydrostatischer Druck (Pa) in der Höhe z (m) aus der Lufttemperatur ta (°C) in z (DECISIONS 21.12., S0-3,
    nachgezogen in Block A, 23.12.2026), für die 2-m-Diagnosen von PALM.

    Dieselbe Formel wie lufttemperatur(): Bezugstemperatur am Boden T_boden = ta + 273,15 + g/c_p·z (wegen
    Θ·Exner(p(z)) = T_boden − g/c_p·z), p = antrieb.druck_hoehe(p_boden, T_boden, z). Ohne Bodendruck (Fälle vor S0)
    100000 Pa wie bisher.
    """
    if p_boden is None:
        return P0
    t_boden = np.asarray(ta_c, dtype=float) + T0 + G / 1005.0 * np.asarray(z, dtype=float)
    return druck_hoehe(p_boden, t_boden, z)


def rh_aus_q(q, t_c, p=100000.0):
    """Relative Feuchte in % aus Mischungsverhältnis q (kg/kg), Temperatur (°C) und Druck (Pa).

    Umkehrung von ``antrieb.mischungsverhaeltnis`` mit denselben PALM-Konstanten.
    """
    q = np.asarray(q, dtype=float)
    e = q * p / (RD_D_RV + q)
    return 100.0 * e / magnus(np.asarray(t_c, dtype=float) + T0)


WIND_GRENZEN = (0.5, 17.0)   # m/s in 10 m; wie PALM calculate_utci_static (biometeorology_mod.f90 Z. 1809–1812)

Z0_UTCI = 0.01               # m; Referenzprofil der UTCI, wie PALM (Z. 1789–1791)


def wind_auf_10m(ws, hoehe):
    """Wind in Höhe ``hoehe`` logarithmisch auf 10 m, z0 = 0,01 m (Umrechnung wie PALM-BIO,
    dort mit Verweis auf Bröde et al. 2012, Gl. 3; die Gleichung selbst ist hier nicht im Volltext geprüft)."""
    return np.asarray(ws, dtype=float) * np.log(10.0 / Z0_UTCI) / np.log(hoehe / Z0_UTCI)


def utci(ta_c, tmrt_c, wind_10m, rh, wind_begrenzen=True):
    """UTCI in °C; NaN, wo ein Eingang fehlt oder außerhalb des Polynombereichs liegt.

    ``wind_begrenzen``: 10-m-Wind auf 0,5–17 m/s begrenzen wie PALM („For routine application …
    use the lower bounds“); sonst lieferte das Polynom bei Schwachwind im Hof NaN.
    """
    try:
        from pythermalcomfort.models import utci as _utci
    except ImportError as exc:
        raise Laufzeitfehler("msg.results.dependency_missing", "pythermalcomfort fehlt",
                             package="pythermalcomfort",
                             nur_protokoll={"diagnostic_detail": "Install with pip install -r web/requirements.txt in the project venv"}) from exc
    ta, tr, v, r = np.broadcast_arrays(*(np.asarray(x, dtype=float) for x in (ta_c, tmrt_c, wind_10m, rh)))
    if wind_begrenzen:
        v = np.clip(v, *WIND_GRENZEN)
    aus = np.full(ta.shape, np.nan)
    # B16 (creu 28.12.2026): über 100 % auf 100 begrenzt wie PALM-BIO (biometeorology_mod.f90 1538, Dampfdruck
    # höchstens Sättigung); fehlende und negative Werte bleiben leer
    r = np.where(np.isfinite(r) & (r > 100), 100.0, r)
    gut = np.isfinite(ta) & np.isfinite(tr) & np.isfinite(v) & np.isfinite(r) & (r >= 0)
    if gut.any():
        erg = _utci(tdb=ta[gut], tr=tr[gut], v=v[gut], rh=r[gut], limit_inputs=True, round_output=False)
        aus[gut] = np.asarray(getattr(erg, "utci", erg), dtype=float)
    return aus
