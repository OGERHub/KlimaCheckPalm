"""Feldweiser Parallelvergleich; keine Modellvalidierung oder Ergebnisrechnung."""
from __future__ import annotations

import numpy as np

from .palm_treiber import FILL_F, FILL_I1, FILL_I4, pids_felder


def _daten_maske(value):
    a = np.ma.getdata(value)
    mask = np.ma.getmaskarray(value).copy()
    fill = FILL_F if a.dtype.kind == "f" else (FILL_I1 if a.dtype.itemsize == 1 else FILL_I4)
    mask |= a == fill
    if a.dtype.kind == "f":
        mask |= ~np.isfinite(a)
    return a, mask


def vergleiche_felder(a, b, *, atol=0., rtol=0.):
    """Alle Felder vergleichen; Toleranzen sind explizit und im Bericht enthalten."""
    if not np.isfinite([atol, rtol]).all() or min(atol, rtol) < 0:
        raise ValueError("Toleranzen müssen endlich und nicht negativ sein")
    records = []
    for name in sorted(set(a) | set(b)):
        if name not in a or name not in b:
            records.append({"feld": name, "status": "fehlt", "fehlt_in": "A" if name not in a else "B"})
            continue
        x, mx = _daten_maske(a[name])
        y, my = _daten_maske(b[name])
        rec = {"feld": name, "form_a": list(x.shape), "form_b": list(y.shape),
               "dtype_a": x.dtype.str, "dtype_b": y.dtype.str}
        if x.shape != y.shape:
            rec["status"] = "abweichend"
            rec["grund"] = "andere Form"
        else:
            valid = ~(mx | my)
            xv, yv = x[valid], y[valid]
            same = xv == yv if atol == rtol == 0 else np.isclose(xv, yv, atol=atol, rtol=rtol)
            rec.update(maskenabweichungen=int(np.count_nonzero(mx != my)),
                       werteabweichungen=int(np.count_nonzero(~same)),
                       verglichene_werte=int(valid.sum()),
                       max_abs_diff=float(np.max(np.abs(xv.astype(float) - yv.astype(float)))) if valid.any() else None)
            rec["status"] = "gleich" if (x.dtype == y.dtype and not rec["maskenabweichungen"] and not rec["werteabweichungen"]) else "abweichend"
        records.append(rec)
    counts = {status: sum(r["status"] == status for r in records) for status in ["gleich", "abweichend", "fehlt"]}
    return {"toleranz": {"atol": atol, "rtol": rtol}, **counts, "felder": records}


def palm_parallel(standort, referenz, *, dz=None):
    """Bisheriger Adapter auf Original und eingefrorener Kopie, gleiche Stufe.

    Keine unabhängige Neuimplementierung. Externe palm_csd-Nutzung durch den
    bestehenden Adapter nur bei entsprechenden Pflanzen und expliziter Freigabe.
    """
    katalog = referenz.metadaten["katalog"]
    a = pids_felder(standort, katalog, dz=dz)
    b = pids_felder(referenz.standort(), katalog, dz=dz)
    return {"referenzkennung": referenz.kennung, "stufe": "Standort_vor_Fallanpassungen",
            "pruefung": "Transportparität mit demselben bestehenden PALM-Adapter",
            "dz_m": dz if dz is not None else standort.zelle,
            **vergleiche_felder(a["felder"], b["felder"]),
            "grenze": "Keine unabhängige Modellvalidierung; kein Vergleich mit archiviertem Static Driver"}
