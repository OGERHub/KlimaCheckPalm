#!/usr/bin/env python3
"""Beispielrechnung: thermische Wirksamkeit der Bauteile, ENVI-met-Parameter gegen korrigierte
Parameter und PALM-Abbildung.

    python3 envimet_wirksamkeit.py <modell.inx> --alt <Listen…> --neu <Listen…> [--inx-neu <modell.inx>] [--csv aus.csv]

Wände und Dächer: U-Wert, flächenbezogene Wärmekapazität, Admittanz der Außenoberfläche und
Tagesgang-Kennwerte nach dem Matrixverfahren von DIN EN ISO 13786 (Periode 24 h; innen
Rsi = 0,13 bzw. 0,10 m²K/W gegen konstante Raumluft). Die Schwankung der Oberflächentemperatur
gilt für eine sinusförmig absorbierte Strahlung von 300 W/m² Amplitude mit äußerem Wärmeübergang
he = 25 W/(m²K). PALM erhält dieselben Schichten (innerste halbiert); analytisch ist das gleich.

Beläge: Schichten bis 2 m (Unterseite adiabat), ENVI-met-Schichtung (19 Schichten) gegen die
PALM-Schichtung (8 Schichten, Belag nach Überlappung gemittelt). Natürlicher Boden unter dem
Belag ist in beiden Fällen gleich angenommen (λ und ρc unten), da beide Modelle ihn aus dem
Wassergehalt berechnen.
"""
from __future__ import annotations

import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import envimet_import  # noqa: E402

T = 86400.0
OMEGA = 2 * math.pi / T
Q_AMP, HE = 300.0, 25.0
BODEN_LAMBDA, BODEN_RHOC = 1.0, 2.0e6       # Annahme für natürlichen Boden unter Belag
RSE, RSI_WAND, RSI_DACH = 0.04, 0.13, 0.10


def _z(d, lam, rhoc):
    """Wärmeleitmatrix einer homogenen Schicht für die Periode T (DIN EN ISO 13786)."""
    delta = math.sqrt(lam * T / (math.pi * rhoc))
    k = (1 + 1j) / delta
    return np.array([[np.cosh(k * d), -np.sinh(k * d) / (lam * k)],
                     [-lam * k * np.sinh(k * d), np.cosh(k * d)]])


def _kette(schichten):
    z = np.eye(2, dtype=complex)
    for s in schichten:                        # von außen (Seite 1) nach innen
        z = _z(s["dicke"], s["lambda"], s["rho_c"]) @ z
    return z


def bauteil(schichten, rsi):
    zi = np.array([[1, -rsi], [0, 1]], dtype=complex) @ _kette(schichten)
    y11 = -zi[0, 0] / zi[0, 1]                 # Admittanz der Außenoberfläche (ohne äußeren Übergang)
    z = zi @ np.array([[1, -RSE], [0, 1]], dtype=complex)
    y12 = -1 / z[0, 1]                         # periodischer Wärmedurchgang Luft–Luft
    r = sum(s["dicke"] / s["lambda"] for s in schichten)
    u = 1 / (RSE + r + rsi)
    c = sum(s["dicke"] * s["rho_c"] for s in schichten) / 1e3
    return {"U": u, "C_kJ": c, "Y_aussen": abs(y11), "dT_oberflaeche": Q_AMP / abs(y11 + HE),
            "Daempfung_f": abs(y12) / u, "Phase_h": (math.degrees(-np.angle(y12)) % 360) / 15}


def boden(schichten):
    z = _kette(schichten)
    y = -z[1, 0] / z[1, 1]
    c10 = 0.0
    oben = 0.0
    for s in schichten:
        c10 += max(0.0, min(oben + s["dicke"], 0.10) - oben) * s["rho_c"]
        oben += s["dicke"]
    bel = sum(s["dicke"] for s in schichten if s.get("belag"))
    return {"Y_oberflaeche": abs(y), "dT_oberflaeche": Q_AMP / abs(y + HE), "C10_kJ": c10 / 1e3, "Belag_cm": bel * 100}


def _envimet_boden(satz):
    from envimet_parameter import ENVIMET_BODEN_UNTEN
    oben, aus = 0.0, []
    for u, b in zip(ENVIMET_BODEN_UNTEN, satz["bodenschichten"]):
        bel = b["art"] == "pavement"
        aus.append({"dicke": u - oben, "lambda": b["lambda_h"] if bel else BODEN_LAMBDA,
                    "rho_c": b["rho_c"] if bel else BODEN_RHOC, "belag": bel})
        oben = u
    return _bis2m(aus, oben)


def _palm_boden(satz):
    aus, oben = [], 0.0
    for s in satz["palm_boden"]:
        bel = s["art"] == "pavement"
        aus.append({"dicke": s["unten"] - s["oben"], "lambda": s["lambda_h"] if bel else BODEN_LAMBDA,
                    "rho_c": s["rho_c"] if bel else BODEN_RHOC, "belag": bel})
        oben = s["unten"]
    return _bis2m(aus, oben)


def _bis2m(aus, oben):
    """Auf 2 m Tiefe kürzen bzw. mit Boden auffüllen, damit beide Schichtungen gleich tief sind."""
    gek, z = [], 0.0
    for s in aus:
        if z >= 2.0:
            break
        d = min(s["dicke"], 2.0 - z)
        gek.append(dict(s, dicke=d))
        z += d
    if z < 2.0:
        gek.append({"dicke": 2.0 - z, "lambda": BODEN_LAMBDA, "rho_c": BODEN_RHOC, "belag": False})
    return gek


def rechne(inx, alt, neu, inx_neu=None):
    a = envimet_import.bericht(inx, alt)["saetze"]
    n = envimet_import.bericht(inx_neu or inx, neu)["saetze"]
    zeilen = []
    for k in sorted(set(a) | set(n)):
        if not k.startswith(("WALL/", "PROFILE/")):
            continue
        sa, sn = a.get(k), n.get(k)
        if k.startswith("WALL/"):
            v = (sn or sa).get("verwendung")
            dach = v["dach"] > v["wand"] if v else k[5:] in DAECHER
            rsi = RSI_DACH if dach else RSI_WAND
            for wer, s, sch in (("ENVI-met alt", sa, "schichten_envimet"), ("ENVI-met korrigiert", sn, "schichten_envimet"),
                                ("PALM", sn, None)):
                if s is None:
                    continue
                lagen = s["palm"]["schichten"] if sch is None else s[sch]
                zeilen.append({"Kennung": k, "Anzahl": s.get("objekte"), "Variante": wer, **bauteil(lagen, rsi)})
        else:
            for wer, s, f in (("ENVI-met alt", sa, _envimet_boden), ("ENVI-met korrigiert", sn, _envimet_boden),
                              ("PALM", sn, _palm_boden)):
                if s is None or s.get("flaechenart") != "pavement" or not s.get("palm_boden"):
                    continue
                zeilen.append({"Kennung": k, "Anzahl": s.get("zellen"), "Variante": wer, **boden(f(s))})
    return zeilen


DAECHER = {"020ABD", "020PVC", "020RBS", "020RCE", "020RDS", "020RFG", "020RFW", "020RRS", "020RTD",
           "020RTS", "020RTT", "02KSDA"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inx", type=Path)
    ap.add_argument("--alt", nargs="+", type=Path, required=True)
    ap.add_argument("--neu", nargs="+", type=Path, required=True)
    ap.add_argument("--inx-neu", type=Path, help="korrigiertes Modell, falls Kennungen umgestellt wurden")
    ap.add_argument("--csv", type=Path)
    a = ap.parse_args()
    z = rechne(a.inx, a.alt, a.neu, a.inx_neu)
    felder = ["Kennung", "Anzahl", "Variante", "U", "C_kJ", "Y_aussen", "Daempfung_f", "Phase_h",
              "Belag_cm", "C10_kJ", "Y_oberflaeche", "dT_oberflaeche"]
    w = csv.DictWriter(open(a.csv, "w", newline="", encoding="utf-8") if a.csv else sys.stdout, felder)
    w.writeheader()
    for r in z:
        w.writerow({f: (round(v, 3) if isinstance(v, float) else v) for f, v in r.items()})


if __name__ == "__main__":
    main()
