#!/usr/bin/env python3
"""Burntest auswerten: Robustheit, Rauschen, Szenariosignal, Sensitivität -> BURNTEST/bericht.md.

Ausgewertet wird der Kern (Originalhof ohne Puffer und Umgebungsring), je Lauf das letzte
Mittel: 12:30–13:00 Uhr bei Stufe B und C, bei Stufe A die ganzen 10 min (fall_bauen.py setzt
Ausgabe- und Mittelungsintervall bei --minuten unter 30 auf die Laufdauer):

  theta    Θ in 1,5 m (zu nächst 1,5 m)                  K
  wind     Betrag des Windvektors aus u, v in 1,5 m      m/s
  bio_mrt  T_mrt, PALM-BIO                               °C
  bio_utci UTCI, PALM-BIO                                °C
  tsurf    Oberflächentemperatur, Momentanwert am Ende   K

Es gibt bewusst keine Bestanden-Schwellen für die Physik (Projektentscheidung: keine
Rauschschwellen ohne Sensitivitätsläufe). Der Bericht liefert die Rauschgröße σ, gegen die
spätere Schwellen und die Differenzkarten der Web-Oberfläche gemessen werden.

  python3 auswerten.py [--runs ~/dev/_palm_runs]
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import matrix as mx  # noqa: E402  (setzt den Pfad zu core/)
from klimacheck_core import ablage  # noqa: E402

GROESSEN = ("theta", "wind", "bio_mrt", "bio_utci", "tsurf")
EINHEIT = {"theta": "K", "wind": "m/s", "bio_mrt": "K", "bio_utci": "K", "tsurf": "K"}
BEREICH = {"theta": (273.0, 330.0), "wind": (0.0, 20.0), "bio_mrt": (-30.0, 90.0),
           "bio_utci": (-50.0, 60.0), "tsurf": (250.0, 360.0)}
K95 = 2.0 * math.sqrt(2.0)      # |a − b| > 2·√2·σ: Unterschied zweier unabhängiger Läufe, etwa 95 %


# --- reine Kennzahlen (ohne netCDF, getestet) ----------------------------------------------

def bereich(feld: np.ndarray, groesse: str) -> dict:
    ok = np.isfinite(feld)
    if not ok.any():
        return {"anteil_gueltig": 0.0, "im_bereich": False}
    lo, hi = BEREICH[groesse]
    w = feld[ok]
    return {"anteil_gueltig": float(ok.mean()), "min": float(w.min()), "max": float(w.max()),
            "mittel": float(w.mean()), "im_bereich": bool(lo <= w.min() and w.max() <= hi)}


def rauschen(felder: list[np.ndarray]) -> dict:
    """Streuung zwischen Läufen, die sich nur in der Zufallsfolge unterscheiden."""
    a = np.stack(felder)
    ok = np.isfinite(a).all(axis=0)
    sigma = np.where(ok, a.std(axis=0, ddof=1), np.nan)
    mittel = [float(f[ok].mean()) for f in a]
    return {"n": len(felder), "sigma": sigma, "mittel_sigma": float(np.nanmean(sigma)),
            "p95_sigma": float(np.nanpercentile(sigma, 95)),
            "sigma_flaechenmittel": float(np.std(mittel, ddof=1)), "flaechenmittel": mittel}


def signal(a: np.ndarray, b: np.ndarray, sigma: np.ndarray | None, sigma_mittel: float | None) -> dict:
    """Unterschied a − b im Kern, gemessen am Rauschen."""
    d = a - b
    ok = np.isfinite(d)
    w = d[ok]
    erg = {"mittel": float(w.mean()), "mittel_betrag": float(np.abs(w).mean()),
           "p95_betrag": float(np.percentile(np.abs(w), 95)), "zellen": int(ok.sum())}
    if sigma is not None:
        s = sigma[ok]
        g = np.isfinite(s) & (s > 0)
        erg["anteil_deutlich"] = float((np.abs(w[g]) > K95 * s[g]).mean()) if g.any() else float("nan")
        erg["signal_rauschen"] = float(np.abs(w).mean() / (math.sqrt(2.0) * np.nanmean(s)))
    if sigma_mittel is not None and sigma_mittel > 0:
        erg["mittel_deutlich"] = bool(abs(erg["mittel"]) > K95 * sigma_mittel)
    return erg


def gleichlauf(d_var: np.ndarray, d_basis: np.ndarray, sigma: np.ndarray | None) -> dict:
    """Bleibt der Szenariounterschied unter einer anderen Einstellung erhalten?"""
    ok = np.isfinite(d_var) & np.isfinite(d_basis)
    v, b = d_var[ok], d_basis[ok]
    erg = {"verhaeltnis_mittel": float(v.mean() / b.mean()) if b.mean() != 0 else float("nan"),
           "korrelation": float(np.corrcoef(v, b)[0, 1]) if v.std() > 0 and b.std() > 0 else float("nan")}
    if sigma is not None:
        s = sigma[ok]
        stark = np.isfinite(s) & (np.abs(b) > K95 * s)
        erg["zellen_deutlich"] = int(stark.sum())
        erg["vorzeichen_gleich"] = (float((np.sign(v[stark]) == np.sign(b[stark])).mean())
                                    if stark.any() else float("nan"))
    return erg


# --- Lesen der PALM-Ausgabe ----------------------------------------------------------------

def _schnitt(nc, name: str, kern: np.ndarray, k: int | None) -> np.ndarray:
    v = nc[name]
    a = np.ma.filled(v[-1].astype(float), np.nan)
    if a.ndim == 3:
        a = a[k if k is not None else 0]
    a = a[: kern.shape[0], : kern.shape[1]]
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    return a[kern].reshape(ny, nx)


def _variable(nc, muster: str) -> str | None:
    for n in nc.variables:
        if n == muster or (n.startswith(muster.split("*")[0]) and n.endswith("_xy") and "*" in n):
            return n
    return None


def felder(job: Path, fall: str, mittel: bool = True) -> dict:
    from netCDF4 import Dataset
    kern = np.load(job / f"{fall}_kern.npy")
    out = job / "OUTPUT"
    av_liste = sorted(out.glob(f"{fall}_av_xy*.nc"))
    xy = Dataset(sorted(out.glob(f"{fall}_xy*.nc"))[-1])
    quelle = Dataset(av_liste[-1]) if (mittel and av_liste) else xy
    zu = quelle["zu_xy"][:]
    k15 = int(np.argmin(abs(zu - 1.5)))
    d = {"zu": float(zu[k15]), "mittel": quelle is not xy, "zeit_s": float(quelle["time"][-1])}
    d["theta"] = _schnitt(quelle, "theta_xy", kern, k15)
    u, v = _schnitt(quelle, "u_xy", kern, k15), _schnitt(quelle, "v_xy", kern, k15)
    d["wind"] = np.hypot(u, v)
    for g, muster in (("bio_mrt", "bio_mrt*_xy"), ("bio_utci", "bio_utci*_xy")):
        n = _variable(quelle, muster)
        if n:
            d[g] = _schnitt(quelle, n, kern, None)
    n = _variable(xy, "tsurf*_xy")
    if n:
        d["tsurf"] = _schnitt(xy, n, kern, None)
    xy.close()
    if quelle is not xy:
        quelle.close()
    return d


# --- Bericht ------------------------------------------------------------------------------

def _f(x, n=2):
    return "–" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{n}f}"


class Auswertung:
    def __init__(self, runs: Path):
        self.runs, self.bt, self.jobs = runs, runs / "BURNTEST", runs / "JOBS"
        self.lauf = {l.id: l for l in mx.matrix()}
        self._cache: dict[str, dict | None] = {}

    def info(self, i: str) -> dict | None:
        f = self.bt / f"{i}.json"
        return json.loads(f.read_text()) if f.exists() else None

    def f(self, i: str) -> dict | None:
        if i not in self._cache:
            e = self.info(i)
            l = self.lauf[i]
            fall = e["lauf"].get("fall", l.fall) if e else l.fall   # Name zur Laufzeit (alt: kb_<id>)
            self._cache[i] = (felder(self.jobs / fall, fall)
                              if e and e.get("status") == "fertig" and l.modus == "les" else None)
        return self._cache[i]

    def stufe_a(self) -> tuple[list[str], dict]:
        z = ["## A Robustheit", "",
             "| Lauf | Zweck | Status | Ort | Wandzeit min | min je LES-min | Zellen | Meldungen | Bereich |",
             "|---|---|---|---|---|---|---|---|---|"]
        erg = {}
        for l in mx.auswahl("A"):
            e = self.info(l.id)
            if not e:
                z.append(f"| {l.id} | {l.zweck} | offen | | | | | | |"); continue
            ber = {}
            fe = self.f(l.id)
            if fe:
                ber = {g: bereich(fe[g], g) for g in GROESSEN if g in fe}
            ausser = [g for g, b in ber.items() if not b["im_bereich"]]
            erg[l.id] = {"status": e.get("status"), "bereich": ber}
            z.append(f"| {l.id} | {l.zweck} | {e.get('status')} | {e.get('signal') or ''} {e.get('ort') or ''} | "
                     f"{_f(e.get('wand_gesamt_s', 0) / 60, 0)} | {_f(e.get('wand_je_les_min'))} | "
                     f"{e.get('zellen', '')} | {' '.join(e.get('meldungen', []))} | "
                     f"{'außerhalb: ' + ', '.join(ausser) if ausser else ('ok' if ber else '')} |")
        return z + [""], erg

    def stufe_b(self) -> tuple[list[str], dict]:
        z = ["## B Rauschen und Szenariosignal", ""]
        ens = [i for i in ("b_ist_e0", "b_ist_e1", "b_ist_e2") if self.f(i)]
        erg: dict = {"rauschen": {}, "signal": {}}
        if len(ens) < 2:
            return z + [f"Zu wenige fertige Ensembleläufe ({ens}).", ""], erg
        z += [f"Ensemble {ens}: σ je Zelle (Stichprobe, n = {len(ens)}), Kernmittel und 95-%-Wert; "
              "σ des Flächenmittels.", "",
              "| Größe | Einheit | σ Kernmittel | σ p95 | σ Flächenmittel |", "|---|---|---|---|---|"]
        sig = {}
        for g in GROESSEN:
            fs = [self.f(i)[g] for i in ens if g in self.f(i)]
            if len(fs) < 2:
                continue
            r = rauschen(fs); sig[g] = r
            erg["rauschen"][g] = {k: v for k, v in r.items() if k != "sigma"}
            z.append(f"| {g} | {EINHEIT[g]} | {_f(r['mittel_sigma'], 3)} | {_f(r['p95_sigma'], 3)} | "
                     f"{_f(r['sigma_flaechenmittel'], 3)} |")
        np.savez_compressed(self.bt / "rauschen.npz", **{g: r["sigma"] for g, r in sig.items()})
        z += ["", "Szenario − Ist (Lauf e0). Deutlich: |Δ| > 2·√2·σ je Zelle; Signal/Rauschen = "
              "mittleres |Δ| / (√2 · mittleres σ).", "",
              "| Szenario | Größe | Δ Mittel | Mittel deutlich | mittl. abs. Δ | p95 abs. Δ | Anteil deutlich | Signal/Rauschen |",
              "|---|---|---|---|---|---|---|---|"]
        for sz in ("b_baum", "b_gruen"):
            if not self.f(sz):
                z.append(f"| {sz} | offen | | | | | | |"); continue
            erg["signal"][sz] = {}
            for g, r in sig.items():
                if g not in self.f(sz):
                    continue
                s = signal(self.f(sz)[g], self.f("b_ist_e0")[g], r["sigma"], r["sigma_flaechenmittel"])
                erg["signal"][sz][g] = s
                z.append(f"| {sz} | {g} | {_f(s['mittel'], 3)} | {'ja' if s.get('mittel_deutlich') else 'nein'} | "
                         f"{_f(s['mittel_betrag'], 3)} | {_f(s['p95_betrag'], 3)} | "
                         f"{_f(s.get('anteil_deutlich'))} | {_f(s.get('signal_rauschen'))} |")
        self._sigma = sig
        return z + [""], erg

    def stufe_c(self) -> tuple[list[str], dict]:
        z = ["## C Sensitivität", ""]
        sig = getattr(self, "_sigma", {})
        erg: dict = {}
        if not (self.f("b_ist_e0") and self.f("b_gruen")):
            return z + ["Basis aus Stufe B fehlt (b_ist_e0, b_gruen).", ""], erg
        z += ["Ist: Änderung des Kernmittels gegen b_ist_e0 (in Einheiten des σ des Flächenmittels). "
              "Begrünung − Ist: Verhältnis der mittleren Unterschiede zur Basis, räumliche Korrelation, "
              "Anteil gleicher Vorzeichen in den Zellen mit deutlichem Basis-Unterschied.", "",
              "| Variante | Größe | Ist: Δ Kernmittel | in σ | Szenario Δ / Basis Δ | Korrelation | Vorzeichen gleich |",
              "|---|---|---|---|---|---|---|"]
        for l in mx.auswahl("C"):
            if not l.id.endswith("_gruen"):
                continue
            ist_id = l.vergleich["signal"]
            fi, fg = self.f(ist_id), self.f(l.id)
            if not (fi and fg):
                z.append(f"| {l.id[2:-6]} | offen | | | | | |"); continue
            erg[l.id] = {}
            for g in GROESSEN:
                if g not in fi or g not in fg or g not in self.f("b_ist_e0"):
                    continue
                r = sig.get(g)
                d_ist = signal(fi[g], self.f("b_ist_e0")[g], None, r["sigma_flaechenmittel"] if r else None)
                gl = gleichlauf(fg[g] - fi[g], self.f("b_gruen")[g] - self.f("b_ist_e0")[g],
                                r["sigma"] if r else None)
                erg[l.id][g] = {"ist": d_ist, "szenario": gl}
                in_s = d_ist["mittel"] / r["sigma_flaechenmittel"] if r and r["sigma_flaechenmittel"] > 0 else None
                z.append(f"| {l.id[2:-6]} | {g} | {_f(d_ist['mittel'], 3)} | {_f(in_s, 1)} | "
                         f"{_f(gl['verhaeltnis_mittel'])} | {_f(gl['korrelation'])} | {_f(gl.get('vorzeichen_gleich'))} |")
        return z + [""], erg

    def bericht(self) -> dict:
        za, ea = self.stufe_a()
        zb, eb = self.stufe_b()
        zc, ec = self.stufe_c()
        kopf = ["# Burntest", "", f"Ordner `{self.bt}`. Methode: `docs/palm/burntest.md`.", ""]
        (self.bt / "bericht.md").write_text("\n".join(kopf + za + zb + zc) + "\n", encoding="utf-8")
        erg = {"A": ea, "B": eb, "C": ec}
        (self.bt / "bericht.json").write_text(json.dumps(erg, ensure_ascii=False, indent=1, default=float))
        return erg


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=Path,
                    default=ablage.laeufe())
    a = ap.parse_args(argv)
    Auswertung(a.runs).bericht()
    print((a.runs / "BURNTEST" / "bericht.md").read_text())


if __name__ == "__main__":
    main()
