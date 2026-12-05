#!/usr/bin/env python3
"""Burntest F: prüft KlimaCheck selbst (nicht die Physik): Eingabetreue, Reproduzierbarkeit, Auswertungstreue,
Rauschschwelle. Grundlage für den Softwareartikel (docs/studien.md, Studie C).

  eingaben  <projekt> --szenario <variante> --klima <klima> [--rechnung les_standard]
            F1 + F3: baut ist einmal und die Variante zweimal in einen Temporärordner (fall_bauen.py, kein PALM).
            F3: beide Bauten der Variante haben identische Static-Driver-Felder und Namelists (bis auf den
            Fallnamen). F1: Variante gegen ist ändert Oberflächen- und Gebäudefelder nur in Zellen, in denen
            der Standort mit Maßnahmen vom Ist abweicht, und nichts außerhalb des Kerns; Blattdichte (lad)
            wird gezählt (Kronen reichen über die Stammzelle hinaus).
  auswertung <fall>
            F2: Größen direkt aus den PALM-NetCDF-Dateien gegen klimacheck_web.ergebnisse.feld und gegen den
            GeoTIFF-Export (klimacheck_web.export); UTCI KlimaCheck gegen PALM-BIO als Kenngröße.
  rauschen <fall_a> <fall_b> [<fall_c>]
            F4: Differenzen zwischen LES desselben Falls mit anderer Zufallsfolge, je Größe und Uhrzeit:
            Mittel im Kern und 95-%-Perzentil des Betrags; daraus die Rauschschwelle.

Ergebnisse: validation/ergebnisse/<datum>_burntest_f/<teil>_<name>.json und .md
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "site" / "gemeinsam" / "scripts"))
ZIEL = REPO / "validation" / "ergebnisse" / f"{dt.date.today().isoformat()}_burntest_f"

FLAECHENFELDER = ("buildings_2d", "building_type", "pavement_type", "vegetation_type", "soil_type", "water_type",
                  "surface_fraction", "building_fraction", "building_general_pars", "vegetation_pars", "pavement_pars",
                  "albedo_pars")


def fehlwerte_gleich(a: np.ndarray, b: np.ndarray) -> bool:
    """Gleiche Form und Fehlwerte (NaN) an denselben Zellen; die Anzahl allein reicht nicht
    (Prüfbericht 14.11.2026, E7: [1, NaN] gegen [NaN, 2] darf nicht als gleich gelten)."""
    return a.shape == b.shape and bool(np.array_equal(np.isnan(a), np.isnan(b)))

def bericht(teil: str, name: str, daten: dict, zeilen: list[str]) -> None:
    ZIEL.mkdir(parents=True, exist_ok=True)
    (ZIEL / f"{teil}_{name}.json").write_text(json.dumps(daten, ensure_ascii=False, indent=1, default=float) + "\n",
                                             encoding="utf-8")
    (ZIEL / f"{teil}_{name}.md").write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print("\n".join(zeilen))
    print(f"\nBericht: {ZIEL / f'{teil}_{name}.md'}")


def static(job: Path, fall: str) -> dict[str, np.ndarray]:
    from netCDF4 import Dataset
    with Dataset(job / "INPUT" / f"{fall}_static") as nc:
        return {n: np.ma.filled(np.ma.asarray(v[:]).astype(float), np.nan) for n, v in nc.variables.items() if v.ndim >= 2}


# ---------------------------------------------------------------- F1 + F3
def eingaben(a) -> int:
    import projekt as pj
    tmp = Path(tempfile.mkdtemp(prefix="burntest_f_"))
    os.environ["KC_JOBS"] = str(tmp)                           # Fälle nur im Temporärordner
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    r = pj.lies(a.projekt)
    kl = next((k for k in r["klima"] if k["name"] == a.klima), None)
    if kl is None:
        raise SystemExit(f"Klimabedingung {a.klima} nicht im Projekt")
    e = pj.einstellungen(r, kl, a.rechnung)
    gebaut = {}
    for rolle, sz in (("ist", "ist"), ("v1", a.szenario), ("v2", a.szenario)):
        f = sp.fall_vorbereiten(r["name"], sz, **e)
        lauf = subprocess.run(f["befehl"], capture_output=True, text=True)
        if lauf.returncode:
            raise SystemExit(f"Fallbau {rolle} gescheitert:\n{lauf.stderr[-2000:]}")
        gebaut[rolle] = f["fall"]
    s = {k: static(tmp / f, f) for k, f in gebaut.items()}
    # F3: zweimal gebaut, identisch
    f3 = {}
    for n in sorted(set(s["v1"]) | set(s["v2"])):
        x, y = s["v1"].get(n), s["v2"].get(n)
        f3[n] = "fehlt" if x is None or y is None else ("gleich" if np.array_equal(x, y, equal_nan=True) else
                                                         f"verschieden ({int(np.sum(~np.isclose(x, y, equal_nan=True)))} Werte)")
    p3d = [re.sub(gebaut[k], "FALL", (tmp / gebaut[k] / "INPUT" / f"{gebaut[k]}_p3d").read_text()) for k in ("v1", "v2")]
    f3_p3d = "gleich" if p3d[0] == p3d[1] else "verschieden"
    # F1: Variante gegen ist
    kern = np.load(tmp / gebaut["ist"] / f"{gebaut['ist']}_kern.npy")            # PALM-Orientierung, Süden zuerst
    ist_s, _ = sp.angewendet(r["name"], "ist")
    var_s, _ = sp.angewendet(r["name"], a.szenario)
    erwartet_karte = (ist_s.boden_code != var_s.boden_code) | (ist_s.gebaeude_hoehe != var_s.gebaeude_hoehe)
    for n in ("gebaeude_typ", "wand_code", "dach_code", "gruen_eg", "gruen_og", "gruen_dach", "veg_typ"):
        x, y = getattr(ist_s, n), getattr(var_s, n)
        if x is not None or y is not None:
            x = np.zeros(ist_s.form) if x is None else x
            y = np.zeros(ist_s.form) if y is None else y
            erwartet_karte |= x != y
    erwartet = np.zeros(kern.shape, bool)
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    if (ny, nx) != erwartet_karte.shape:
        raise SystemExit(f"Kern {ny}x{nx} passt nicht zum Standort {erwartet_karte.shape}")
    erwartet[kern] = erwartet_karte[::-1].ravel()
    f1 = {}
    for n in FLAECHENFELDER:
        x, y = s["ist"].get(n), s["v1"].get(n)
        if x is None and y is None:
            continue
        # Ein Feld nur in einem Fall (z. B. building_fraction erst mit Dachgrün): fehlend = überall Füllwert
        x = np.full_like(y, np.nan) if x is None else x
        y = np.full_like(x, np.nan) if y is None else y
        if x.shape != y.shape:
            f1[n] = {"befund": f"andere Form {x.shape} gegen {y.shape}", "ausserhalb_kern": -1}; continue
        d = ~np.isclose(x, y, equal_nan=True)
        d2 = d.any(axis=tuple(range(d.ndim - 2))) if d.ndim > 2 else d
        f1[n] = {"geaendert": int(d2.sum()), "ausserhalb_kern": int((d2 & ~kern).sum()),
                 "ausserhalb_massnahmen": int((d2 & ~erwartet).sum())}
    lad = {}
    if "lad" in s["ist"] or "lad" in s["v1"]:
        # Die Höhe des lad-Felds richtet sich nach dem höchsten Baum: andere Schichtzahl ist erlaubt, fehlende
        # Schichten zählen als 0. Andere Grundfläche wäre ein Befund.
        x, y = s["ist"].get("lad"), s["v1"].get("lad")
        x = np.zeros((0,) + y.shape[1:]) if x is None else np.nan_to_num(x)
        y = np.zeros((0,) + x.shape[1:]) if y is None else np.nan_to_num(y)
        if x.shape[1:] != y.shape[1:]:
            lad = {"befund": f"Grundfläche verschieden: {x.shape} gegen {y.shape}", "ausserhalb_kern": -1}
        else:
            nz = max(x.shape[0], y.shape[0])
            x = np.pad(x, ((0, nz - x.shape[0]), (0, 0), (0, 0)))
            y = np.pad(y, ((0, nz - y.shape[0]), (0, 0), (0, 0)))
            d = (~np.isclose(x, y)).any(axis=0)
            lad = {"spalten_geaendert": int(d.sum()), "ausserhalb_kern": int((d & ~kern).sum()),
                   "schichten": [int(s["ist"]["lad"].shape[0]) if "lad" in s["ist"] else 0,
                                 int(s["v1"]["lad"].shape[0]) if "lad" in s["v1"] else 0]}
    # Bäume in der Variante müssen die Blattdichte ändern, ohne Bäume darf sie gleich bleiben
    baum_neu = [(b.x, b.y, b.hoehe) for b in var_s.baeume] != [(b.x, b.y, b.hoehe) for b in ist_s.baeume]
    if lad and "befund" not in lad:
        lad["baeume_geaendert"] = baum_neu
        if baum_neu and lad["spalten_geaendert"] == 0:
            lad["befund"] = "Bäume geändert, Blattdichte nicht"; lad["ausserhalb_kern"] = -1
    # Maßnahmen ohne jede Wirkung auf die Eingaben wären ein Fehler (z. B. Dachgrün, das nicht ankommt)
    wirkung = any(v.get("geaendert", 0) > 0 for v in f1.values()) or lad.get("spalten_geaendert", 0) > 0
    leer = int(erwartet_karte.sum()) > 0 and not wirkung
    ok = not leer and all(v == "gleich" for v in f3.values()) and f3_p3d == "gleich" and \
        all(v.get("ausserhalb_kern", 0) == 0 and v.get("ausserhalb_massnahmen", 0) == 0 for v in f1.values()) and \
        lad.get("ausserhalb_kern", 0) == 0
    zeilen = [f"# Burntest F1/F3: {r['name']}, {a.szenario}, {a.klima}, {a.rechnung}", "",
              f"Fälle (Temporärordner {tmp}): " + ", ".join(f"{k} {v}" for k, v in gebaut.items()),
              f"Zellen mit Maßnahmen (Standort): {int(erwartet_karte.sum())}", "",
              "## F3 zweimal gebaut", f"Namelist: {f3_p3d}"] + [f"- {n}: {v}" for n, v in f3.items()] + \
             ["", "## F1 Variante gegen ist", "| Feld | geändert | außerhalb Kern | außerhalb Maßnahmen |", "| --- | --- | --- | --- |"] + \
             [f"| {n} | {v.get('geaendert', '–')} | {v.get('ausserhalb_kern', '–')} | {v.get('ausserhalb_massnahmen', v.get('befund', '–'))} |"
              for n, v in f1.items()] + \
             ([f"", f"lad: {lad['befund']}"] if "befund" in lad else
              [f"", f"lad: {lad['spalten_geaendert']} Säulen geändert, {lad['ausserhalb_kern']} außerhalb des Kerns "
                    f"(Schichten ist {lad['schichten'][0]}, Variante {lad['schichten'][1]})"] if lad else []) + \
             (["", "Befund: Maßnahmen im Standort, aber keine Änderung in den PALM-Eingaben"] if leer else []) + \
             ["", f"**Ergebnis: {'bestanden' if ok else 'NICHT bestanden'}**"]
    bericht("F1F3", f"{r['name']}_{a.szenario}", {"faelle": gebaut, "f3": f3, "f3_p3d": f3_p3d, "f1": f1, "lad": lad,
                                                   "massnahmenzellen": int(erwartet_karte.sum()), "bestanden": ok}, zeilen)
    return 0 if ok else 1


# ---------------------------------------------------------------- F2
def auswertung(a) -> int:
    from netCDF4 import Dataset
    from klimacheck_web import ergebnisse, export
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    fall = sp._fall(a.fall)
    job = sp.k.jobs / fall
    m = ergebnisse.meta(job, fall)
    if m.get("vorschau"):
        raise SystemExit(f"{fall}: nur Vorschau, F2 braucht die NetCDF-Ausgabe (Lauf fertig oder ausgabe_retten.sh)")
    kern = np.load(job / f"{fall}_kern.npy")
    ny, nx = int(kern.any(axis=1).sum()), int(kern.any(axis=0).sum())
    direkt = {"tsurf": ("tsurf*_xy", True), "ta2m": ("ta_2m*_xy", False), "bio_mrt": ("bio_mrt*_xy", False),
              "bio_utci": ("bio_utci*_xy", False), "rad_net": ("rad_net*_xy", False), "shf": ("shf*_xy", False)}
    zeilen = [f"# Burntest F2: {fall}", "", "| Größe | Zeiten | max. Abweichung feld | max. Abweichung GeoTIFF |",
              "| --- | --- | --- | --- |"]
    daten, ok = {}, True
    with tempfile.TemporaryDirectory() as t:
        gs = [g for g in direkt if g in m["groessen"] and m["art"][g] in ("xy", "av")]
        ex = export.exportieren(sp, fall, Path(t) / "ex", None, gs)
        import rasterio
        for g in gs:
            name, kelvin = direkt[g]
            d = ergebnisse._datei(job, fall, m["art"][g])
            dmax, tmax = 0.0, 0.0
            with Dataset(d) as nc, rasterio.open(ex / f"{g}.tif") as tif:
                nt = len(nc["time"])
                for k in range(nt):
                    roh = np.ma.filled(np.ma.asarray(nc[name][k]).astype(float), np.nan)
                    roh = roh[0] if roh.ndim == 3 else roh
                    roh = roh[: kern.shape[0], : kern.shape[1]][kern].reshape(ny, nx)[::-1]
                    roh[np.abs(roh) > 1e5] = np.nan
                    if kelvin:
                        roh = roh - 273.15
                    f, _ = ergebnisse.feld(job, fall, g, k)
                    b = np.ma.filled(tif.read(k + 1, masked=True).astype(float), np.nan)
                    dmax = max(dmax, float(np.nanmax(np.abs(f - roh))) if np.isfinite(f - roh).any() else 0.0)
                    tmax = max(tmax, float(np.nanmax(np.abs(b - f))) if np.isfinite(b - f).any() else 0.0)
                    if not (fehlwerte_gleich(f, roh) and fehlwerte_gleich(b, f)):
                        ok = False
            ok &= dmax < 1e-3 and tmax < 1e-3
            daten[g] = {"max_feld": dmax, "max_geotiff": tmax}
            zeilen.append(f"| {g} | {nt} | {dmax:.2e} | {tmax:.2e} |")
    for kc, palm in (("utci_av", "bio_utci_av"), ("utci", "bio_utci")):
        if kc in m["groessen"] and palm in m["groessen"]:
            z = m["zeiten"][m["art"][kc]]
            d = [ergebnisse.feld(job, fall, kc, k)[0] - ergebnisse.feld(job, fall, palm, k)[0] for k in range(len(z))]
            w = np.concatenate([x[np.isfinite(x)] for x in d]) if d else np.array([])
            if w.size:
                daten[f"{kc}_gegen_{palm}"] = {"mittel": float(w.mean()), "p05": float(np.percentile(w, 5)),
                                              "p95": float(np.percentile(w, 95))}
                zeilen += ["", f"UTCI KlimaCheck − PALM-BIO ({kc}): Mittel {w.mean():.2f} K, 5.–95. Perzentil "
                               f"{np.percentile(w, 5):.2f} … {np.percentile(w, 95):.2f} K (Kenngröße, kein Fehler: "
                               "PALM-BIO bildet den Wind anders)"]
            break
    daten["bestanden"] = ok
    zeilen += ["", f"**Ergebnis: {'bestanden' if ok else 'NICHT bestanden'}** (Schwelle 1e-3)"]
    bericht("F2", fall, daten, zeilen)
    return 0 if ok else 1


# ---------------------------------------------------------------- F4
def rauschen(a) -> int:
    from klimacheck_web import ergebnisse
    from klimacheck_web.export import nullzeit
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    faelle = [sp._fall(f) for f in a.faelle]
    metas = {f: ergebnisse.meta(sp.k.jobs / f, f) for f in faelle}
    groessen = [g for g in ("utci_av", "bio_mrt_av", "ta2m", "wind", "tsurf") if all(g in metas[f]["groessen"] for f in faelle)]
    paare = [(faelle[i], faelle[j]) for i in range(len(faelle)) for j in range(i + 1, len(faelle))]
    daten, zeilen = {}, [f"# Burntest F4 Rauschen: {', '.join(faelle)}", "",
                         "| Größe | Uhrzeiten | |Mittel| max | 95-%-Perzentil |Δ| Median | 95-%-Perzentil |Δ| max |",
                         "| --- | --- | --- | --- | --- |"]
    for g in groessen:
        mittel, p95 = [], []
        for x, y in paare:
            hx, hy = nullzeit(sp.k.jobs / x, x), nullzeit(sp.k.jobs / y, y)
            zx, zy = metas[x]["zeiten"][metas[x]["art"][g]], metas[y]["zeiten"][metas[y]["art"][g]]
            for k, t in enumerate(zx):
                j = int(np.argmin([abs(hy + s / 3600 - hx - t / 3600) for s in zy]))
                if abs(hy + zy[j] / 3600 - hx - t / 3600) > 0.26:
                    continue
                d = ergebnisse.feld(sp.k.jobs / x, x, g, k)[0] - ergebnisse.feld(sp.k.jobs / y, y, g, j)[0]
                w = d[np.isfinite(d)]
                if w.size:
                    mittel.append(abs(float(w.mean()))); p95.append(float(np.percentile(np.abs(w), 95)))
        if p95:
            daten[g] = {"zeiten": len(p95), "mittel_max": max(mittel), "p95_median": float(np.median(p95)),
                        "p95_max": max(p95)}
            zeilen.append(f"| {g} | {len(p95)} | {max(mittel):.3f} | {np.median(p95):.3f} | {max(p95):.3f} |")
    zeilen += ["", "Rauschschwelle (Vorschlag): Flächenmittel-Unterschiede über |Mittel| max, Zellunterschiede über dem",
               "95-%-Perzentil max gelten als Wirkung; darunter nur als Tendenz berichten."]
    bericht("F4", "_".join(faelle), daten, zeilen)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    u = ap.add_subparsers(dest="teil", required=True)
    e = u.add_parser("eingaben"); e.add_argument("projekt"); e.add_argument("--szenario", required=True)
    e.add_argument("--klima", required=True); e.add_argument("--rechnung", default="les_standard")
    w = u.add_parser("auswertung"); w.add_argument("fall")
    r = u.add_parser("rauschen"); r.add_argument("faelle", nargs="+")
    a = ap.parse_args(argv)
    if a.teil == "rauschen" and len(a.faelle) < 2:
        ap.error("rauschen: mindestens zwei Fälle")
    return {"eingaben": eingaben, "auswertung": auswertung, "rauschen": rauschen}[a.teil](a)


if __name__ == "__main__":
    sys.exit(main())
