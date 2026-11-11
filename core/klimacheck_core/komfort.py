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

Windkonvention: UTCI ist für den Wind in 10 m Höhe definiert. Übergeben wird ausdrücklich ein
10-m-Wind; es findet hier keine Umrechnung aus einem Fußgängerwind statt (anders als PALM-BIO,
das den lokalen Wind logarithmisch mit z0 = 0,01 m auf 10 m hochrechnet). Diese Konvention ist bei
jedem Vergleich mit PALM-UTCI anzugeben.
"""
from __future__ import annotations

import numpy as np

from .antrieb import RD_D_RV, T0, magnus

QUELLE = ("UTCI-Polynom nach Bröde et al. (2012) über pythermalcomfort.models.utci "
          "(Tartarini und Schiavon 2020), limit_inputs=True")


def rh_aus_q(q, t_c, p=100000.0):
    """Relative Feuchte in % aus Mischungsverhältnis q (kg/kg), Temperatur (°C) und Druck (Pa).

    Umkehrung von ``antrieb.mischungsverhaeltnis`` mit denselben PALM-Konstanten.
    """
    q = np.asarray(q, dtype=float)
    e = q * p / (RD_D_RV + q)
    return 100.0 * e / magnus(np.asarray(t_c, dtype=float) + T0)


def utci(ta_c, tmrt_c, wind_10m, rh):
    """UTCI in °C; NaN, wo ein Eingang fehlt oder außerhalb des Polynombereichs liegt."""
    try:
        from pythermalcomfort.models import utci as _utci
    except ImportError as exc:
        raise RuntimeError("pythermalcomfort fehlt: in der Projekt-venv "
                           "pip install -r web/requirements.txt") from exc
    ta, tr, v, r = np.broadcast_arrays(*(np.asarray(x, dtype=float) for x in (ta_c, tmrt_c, wind_10m, rh)))
    aus = np.full(ta.shape, np.nan)
    gut = np.isfinite(ta) & np.isfinite(tr) & np.isfinite(v) & np.isfinite(r) & (r >= 0) & (r <= 100)
    if gut.any():
        erg = _utci(tdb=ta[gut], tr=tr[gut], v=v[gut], rh=r[gut], limit_inputs=True, round_output=False)
        aus[gut] = np.asarray(getattr(erg, "utci", erg), dtype=float)
    return aus
