#!/usr/bin/env python3
"""Neuaufbau PALM Liebig (Entscheidungen des Projektleiters vom 13.12.2026).

Neues IST = heutiges Paket von palm_liebig_ist + Maßnahmen aus ist_sym_v1 (ohne ist_sym_v2), Bestandsbäume aus der
Korrekturtabelle (CSV), Hecken als hecke_neu nach Pocock et al. (2010) mit hecken_lad neu gerechnet, Beet (Material
beet) in den Stammzellen von fid 71 und 75. Varianten liebig_2027 (Maße r_1) und liebig_2047 (Maße r_2): 150 Beläge
aus r_1, die Beete, 18 neue Bäume mit Standorten und Kennungen aus r_1. Alte Varianten und die Projekte
palm_liebig_r_1/_r_2 werden nach Sicherung entfernt, ihre Einträge in den Zugangsdateien gestrichen.

  Trockenlauf (Standard, schreibt nur nach --plan):
    python scripts/palm_liebig_neuaufbau.py --daten D --csv C --zugangsdatei Z1 --zugangsdatei Z2 --plan P
  Ausführung (nur mit dem SHA-256 der freigegebenen Löschliste aus dem Trockenlauf):
    python scripts/palm_liebig_neuaufbau.py ... --plan P --ausfuehren --freigabe SHA256

Die Ausführung rechnet alles neu, verlangt dieselbe Löschliste, dieselbe Veränderungsskizze (bytegleich) und
dieselben Ergebnisprüfsummen wie der Trockenlauf, sichert die drei Projekte als tar mit SHA-256 je Datei unter
<daten>/.sicherung/liebig-neuaufbau-<UTC>/ (keine automatische Löschung: kein Sicherungsort des Löschlaufs) und die
Zugangsdateien nach klimacheck_web.sicherungen (30 Tage), tauscht dann das Projekt atomar aus.
"""
from __future__ import annotations

import argparse
import copy
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
from datetime import datetime, timezone

import numpy as np

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web", "site/gemeinsam/scripts", "validation/palm/les_tag"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

from klimacheck_core import szenario as sz  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_core.standort import lade_katalog, lade_paket, pruefe, schreibe_paket, welt_zu_modell  # noqa: E402

VERSION = "1"
IST = "palm_liebig_ist"
TITEL = "Liebig_ist"
QUELLPROJEKTE = ("palm_liebig_r_1", "palm_liebig_r_2")
ALTE_VARIANTEN = ("gehweg", "ist_1_1", "ist_sym", "ist_sym_v1", "ist_sym_v2", "ist_v1", "ist_v2", "ist_v3",
                  "ist_v4", "r_1", "r_2")
VARIANTEN = {"liebig_2027": "r_1", "liebig_2047": "r_2"}
CSV_NAME = "liebig_baeume_bestand_sollwerte_13122026.csv"
# Gattung für Bäume ohne Vorschlag in der CSV (Projektleiter 13.12.2026); übrige ohne Vorschlag: Default.
ANNAHMEN = {35: "Picea", 59: "Picea", 37: "Picea", 79: "Picea", 63: "Abies"}
BEET_FIDS = (71, 75)
BEET = "beet"
LEHM = "paket:101"                 # Lehmboden der Paketmaterialien (ist_sym_v1)
# r_1-Kennung <- r_2-Kennung über den Standort (Bericht 13.12.2026); übrige Kennungen gleich.
R2_ZU_R1 = {"195": "198", "196": "199", "197": "195", "198": "196", "199": "197"}
POCOCK_BEGRUENDUNG = ("Vorgarten- und Bürgerhaushecken, regelmäßig geschnitten, keine alten Feldhecken "
                      "(Entscheidung Projektleiter 13.12.2026)")
ERWARTET = {"sym_belag": 198, "sym_abriss": 4, "r_belag": 150, "r_baeume": 18, "bestand": 87, "hecken": 1142,
            "kleinst": [50, 51, 56, 57, 63, 129],
            "ohne_vorschlag": [14, 24, 31, 32, 34, 35, 37, 59, 63, 70, 75, 79, 84, 87]}
CODE_DATEIEN = ("scripts/palm_liebig_neuaufbau.py", "core/klimacheck_core/szenario.py",
                "core/klimacheck_core/standort.py", "core/klimacheck_core/palm_baum.py",
                "core/klimacheck_core/palm_treiber.py", "core/klimacheck_core/materialkatalog_v0_1.json",
                "site/gemeinsam/scripts/envimet_parameter.py", "site/gemeinsam/scripts/envimet_standort.py",
                "validation/palm/les_tag/fall_bauen.py")
SKIZZE = "nachweis/veraenderungsskizze"


class Abbruch(ValueError):
    pass


def voraussetzung(ok, meldung):
    if not ok:
        raise Abbruch(meldung)


def sha(p) -> str:
    with Path(p).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def sha_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def json_bytes(d) -> bytes:
    return (json.dumps(d, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode()


def lies(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


def dateien(root: Path) -> list[Path]:
    return sorted(p for p in root.rglob("*") if p.is_file() or p.is_symlink())


# --------------------------------------------------------------------------- Quellen (in Tests ersetzbar)

def baumvorgaben(gattung: str, tree_id: int | None):
    """(Stamm, LAI, Form, Herkunft) aus tree_defaults.csv (Zeile = Tree-ID) und Baumbibliothek (Vorrang belegt)."""
    from klimacheck_core import palm_baum as pb
    td = pb._vegetation().tree_defaults
    typ = pb._typ(gattung)
    if tree_id is not None:
        voraussetzung(typ == tree_id, f"Tree-ID {tree_id} passt nicht zur Gattung {gattung} (palm_csd {typ})")
    werte, herkunft = pb.aufgeloest({"gattung": gattung})
    return (float(td[typ].trunk_diameter), float(werte["lai"]), int(werte["form"]),
            {"stammdurchmesser": f"palm_csd tree_defaults.csv trunk_diameter (Zeile {typ})",
             "lai": herkunft["lai"], "form": herkunft["form"], "tree_id": typ})


def generator_quellen() -> dict:
    from klimacheck_core.palm_baum import PALM_CSD
    return {"pfad": str(PALM_CSD), **{rel: sha(PALM_CSD / rel) for rel in
            ("palm_csd/vegetation.py", "palm_csd/data/tree_defaults.csv")}}


def hecken(daten: Path, paket) -> dict:
    """LAD der Hecken mit hecken_lad aus INX und gemeinsamer Liste; hecke_neu nur in einer lokalen Kopie der Sätze."""
    import envimet_inx
    import envimet_parameter as ep
    import envimet_standort as es
    liebig = daten / "projekte/liebig/paket"
    rezept = lies(liebig / "rezept.json")
    inx = (liebig / rezept["inx"]).resolve()
    listen = [(liebig / x).resolve() for x in rezept["listen"]]
    m = envimet_inx.lies(inx)
    erg = ep.uebersetze(ep.platzhalter_aufloesen(m.kennungen(), rezept["standardprofil"]), ep.lies_listen(listen),
                        m.wandverwendung())
    voraussetzung(not erg.luecken, f"Übersetzung unvollständig: {erg.luecken[:3]}")
    alt_saetze = erg.saetze
    neu_saetze = copy.deepcopy(alt_saetze)            # nur lokal; die gemeinsame Liste bleibt unverändert
    klassen = {}
    for k, s in neu_saetze.items():
        if k.startswith("PLANT/") and s.get("darstellung") == "lad_saeule":
            klassen[s["kennung"]] = (alt_saetze[k]["kc_klasse"], s["hoehe"])
            s["kc_klasse"] = "hecke_neu"
    lad_a, h_a, ber_a = ep.hecken_lad(m, alt_saetze)
    lad_n, h_n, ber_n = ep.hecken_lad(m, neu_saetze)
    ids = es._karte(m.raster["ID_plants1D"].astype(object))
    lai = lambda lad, h: lad * h
    return {"lad_alt": es._karte(lad_a), "lad_neu": es._karte(lad_n), "hoehe": es._karte(h_n), "ids": ids,
            "klassen": klassen, "bericht_alt": ber_a, "bericht_neu": ber_n,
            "lai_alt": lai(es._karte(lad_a), es._karte(h_a)), "lai_neu": lai(es._karte(lad_n), es._karte(h_n)),
            "quellen": {str(inx): sha(inx), **{str(p): sha(p) for p in listen}},
            "inx": inx, "listen": listen}


def static_bauen(szene, ordner: Path, referenz: dict, katalog) -> dict:
    """Domain und Static Driver auf dem Referenzgitter des Projekts (wie palm_liebig_bauen.py)."""
    from fall_bauen import paket_static
    from klimacheck_core.modellexport import domain_schreiben
    from netCDF4 import Dataset
    ordner.mkdir(parents=True, exist_ok=True)
    domain = ordner / "ist_domain.nc"
    domain_schreiben(domain, szene, katalog, metadaten={"projekt": IST, "szenario": "ist", "titel": TITEL})
    static = ordner / "ist_static"
    _, _, _, kern, info, _, _ = paket_static(szene, str(static), referenz["richtung_modell_grad"],
                                             **referenz["puffer_m"], origin_time=referenz["origin_utc"],
                                             dz=referenz["gitter"]["dz"])
    voraussetzung(info["zellen"] == referenz["puffer_zellen"], "Referenzpuffer abweichend")
    np.save(ordner / "ist_kern.npy", kern)
    voraussetzung(list(kern.shape[::-1]) == referenz["zellen"][:2] and int(kern.sum()) == int(np.prod(szene.form)),
                  "Abweichende Geometrie oder Kernmaske")
    with Dataset(static) as nc:
        zlad = nc["zlad"][:].filled(0)
        geb = nc["buildings_2d"][:].filled(0)
        for feld in ("lad", "bad"):
            a = nc[feld][:].filled(0)
            verbaut = (geb > 0)[None] & (zlad[:, None, None] <= geb[None])
            voraussetzung(np.isfinite(a).all() and (a >= 0).all() and not a[verbaut].any() and a.any(),
                          f"Static Driver {feld}: ungültig, leer oder im Gebäude")
    baeume = info["treiber"]["palm_baeume"]
    voraussetzung(len(baeume) == len(szene.pflanzen) and all("werte" in b for b in baeume),
                  "palm_csd hat Bäume ausgelassen")
    return {"domain_sha256": sha(domain), "static_sha256": sha(static), "baeume": len(baeume),
            "zellen": info["zellen"]}


# --------------------------------------------------------------------------- Bausteine

def zellpolygon(s, ze, sp):
    """Kleines Quadrat um die Zellmitte (trifft genau diese Zellmitte)."""
    X, Y = sz._zellmitten(s)
    x, y = float(X[ze, sp]), float(Y[ze, sp])
    d = 0.3 * s.zelle
    return [[x - d, y - d], [x + d, y - d], [x + d, y + d], [x - d, y + d], [x - d, y - d]]


def beet_massnahmen(s) -> tuple[list[dict], dict]:
    aus, orte = [], {}
    for fid in BEET_FIDS:
        p = [p for p in s.pflanzen if (p.get("quellobjekt") or {}).get("fid") == fid]
        voraussetzung(len(p) == 1, f"Bestandsbaum fid {fid} fehlt oder doppelt")
        ze, sp = sz._zelle(s, p[0]["x"], p[0]["y"])
        orte[fid] = (int(ze), int(sp))
        aus.append({"typ": "belag", "material": BEET, "polygon": zellpolygon(s, ze, sp),
                    "herkunft": f"Beet in der Stammzelle von fid {fid} (Projektleiter 13.12.2026)"})
    return aus, orte


def letzter_schreiber(s, massnahmen) -> np.ndarray:
    """Index der Maßnahme, die eine Zelle zuletzt setzt (Beläge auf Nicht-Gebäude, Abrisse auf Gebäude), sonst -1."""
    X, Y = sz._zellmitten(s)
    geb = s.gebaeude_hoehe > 0
    aus = np.full(s.form, -1)
    for i, m in enumerate(massnahmen):
        if m["typ"] == "belag":
            aus[sz._maske(m, X, Y) & ~geb] = i
        elif m["typ"] == "abriss":
            sel = sz._maske(m, X, Y) & geb
            aus[sel] = i
            geb = geb & ~sel
    return aus


def csv_lesen(pfad: Path) -> dict:
    zeilen = list(csv.DictReader(pfad.open(encoding="utf-8-sig"), delimiter=";"))
    aus = {int(z["FID"]): z for z in zeilen}
    voraussetzung(len(aus) == len(zeilen), "CSV: FID doppelt")
    return aus


def bestandsbaeume(s0, tabelle: dict, erwartet: dict) -> tuple[list[dict], list[dict]]:
    alt = s0.pflanzen
    voraussetzung(len(alt) == erwartet["bestand"], f"{len(alt)} Bestandsbäume statt {erwartet['bestand']}")
    fids = [(p.get("quellobjekt") or {}).get("fid") for p in alt]
    voraussetzung(sorted(fids) == sorted(tabelle), "Bestandsbäume und CSV-FIDs stimmen nicht überein")
    ohne = sorted(f for f, z in tabelle.items() if not z["PALM_Gattung_Vorschlag"].strip())
    voraussetzung(ohne == sorted(erwartet["ohne_vorschlag"]), f"Bäume ohne Vorschlag abweichend: {ohne}")
    neu, nachweis = [], []
    for p in alt:
        fid = p["quellobjekt"]["fid"]
        z = tabelle[fid]
        g = z["PALM_Gattung_Vorschlag"].strip()
        if g:
            gattung, tid, gquelle = g, int(z["PALM_Tree_ID_Vorschlag"]), "CSV (PALM_Gattung_Vorschlag)"
        else:
            gattung, tid = ANNAHMEN.get(fid, "Default"), None
            gquelle = ("angenommen (Projektleiter 13.12.2026)" + (f", Kartierung {z['Gattung_Kartierung']}"
                       if z["Gattung_Kartierung"].strip() else ", Kartierung indet"))
        stamm, lai, form, hq = baumvorgaben(gattung, tid)
        werte = {"gattung": gattung, "hoehe": float(z["Hoehe_Soll_m"].replace(",", ".")),
                 "kronendurchmesser": float(z["Kronendurchmesser_Soll_m"].replace(",", ".")),
                 "stammdurchmesser": stamm, "lai": lai, "form": form}
        # Herkunft je Feld (palm_baum.aufgeloest): massfelder -> CSV; Stamm ausdrücklich (tree_defaults, Zeile =
        # Tree-ID); LAI und Form nicht eingetragen, damit aufgeloest sie mit ihrer Herkunft (Bibliothek/tree_defaults) setzt
        q = dict(p["quellobjekt"], quelle=CSV_NAME, massfelder=["hoehe", "kronendurchmesser"])
        eintrag = {k: werte[k] for k in ("gattung", "hoehe", "kronendurchmesser", "stammdurchmesser")}
        neu.append({**eintrag, "x": p["x"], "y": p["y"],
                    "herkunft": f"Position: Paket; Höhe, Krone: {CSV_NAME}; Stamm: tree_defaults.csv; LAI, Form: "
                                "Baumbibliothek bzw. tree_defaults.csv", "quellobjekt": q})
        nachweis.append({"fid": fid, "baumbezeichnung": z["Baumbezeichnung"], "gattung_quelle": gquelle,
                         "tree_id": hq["tree_id"], "alt": {k: p.get(k) for k in werte}, "neu": werte,
                         "quellen": {"hoehe": CSV_NAME, "kronendurchmesser": CSV_NAME,
                                     "stammdurchmesser": hq["stammdurchmesser"], "lai": hq["lai"],
                                     "form": hq["form"], "gattung": gquelle}})
    return neu, nachweis


def variantenbaeume(r1: list[dict], r2: list[dict]) -> tuple[dict, list[dict]]:
    """liebig_2027: r_1 unverändert; liebig_2047: Standort und Kennung aus r_1, Maße aus dem zugeordneten r_2-Baum."""
    k2 = {m["quellobjekt"]["kennung"]: m for m in r2}
    voraussetzung(len(k2) == len(r2) == len(r1), "Kennungen der neuen Bäume nicht eindeutig")
    b2047, zuordnung = [], []
    for m in r1:
        k = m["quellobjekt"]["kennung"]
        q = k2[R2_ZU_R1.get(k, k)]
        d = float(np.hypot(m["x"] - q["x"], m["y"] - q["y"]))
        voraussetzung(d <= 0.5 and m["gattung"] == q["gattung"], f"Zuordnung r_2 {q['quellobjekt']['kennung']} -> "
                      f"r_1 {k} unplausibel ({d:.2f} m, {q['gattung']}/{m['gattung']})")
        neu = dict(m, **{f: q[f] for f in ("hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form")})
        neu["quellobjekt"] = dict(m["quellobjekt"], masse_aus=f"r_2 Kennung {q['quellobjekt']['kennung']}")
        b2047.append(neu)
        zuordnung.append({"r1": k, "r2": q["quellobjekt"]["kennung"], "gattung": m["gattung"],
                          "abstand_m": round(d, 3)})
    return {"liebig_2027": [dict(m, quellobjekt=dict(m["quellobjekt"], masse_aus=f"r_1 Kennung "
                                                    f"{m['quellobjekt']['kennung']}")) for m in r1],
            "liebig_2047": b2047}, zuordnung


def modellvergleich(a, b) -> list[str]:
    from dataclasses import fields
    from klimacheck_core.standort import Standort
    fehler = []
    for f in fields(Standort):
        if f.name == "name":
            continue
        av, bv = getattr(a, f.name), getattr(b, f.name)
        if isinstance(av, np.ndarray) or isinstance(bv, np.ndarray):
            gleich = av is not None and bv is not None and av.shape == bv.shape and np.allclose(av, bv, atol=1e-6)
        else:
            gleich = av == bv
        if not gleich:
            fehler.append(f.name)
    return fehler


# --------------------------------------------------------------------------- Veränderungsskizze (SVG, deterministisch)

PALETTE = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728", "#9467bd", "#8c564b", "#e377c2", "#17becf", "#bcbd22",
           "#7f7f7f", "#aec7e8", "#ffbb78", "#98df8a", "#ff9896", "#c5b0d5"]
PX = 3


def _e(t) -> str:
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


class Karte:
    def __init__(self, ny, nx, titel, untertitel):
        self.ny, self.nx, self.teile, self.legende = ny, nx, [], []
        self.titel, self.untertitel = titel, untertitel

    def zellen(self, maske, farbe, deck=1.0):
        out = []
        for r in range(self.ny):
            row, c = maske[r], 0
            while c < self.nx:
                if row[c]:
                    k = c
                    while k < self.nx and row[k]:
                        k += 1
                    out.append(f'<rect x="{c * PX}" y="{r * PX}" width="{(k - c) * PX}" height="{PX}"/>')
                    c = k
                else:
                    c += 1
        if out:
            self.teile.append(f'<g fill="{farbe}" fill-opacity="{deck}" shape-rendering="crispEdges">' + "".join(out)
                              + "</g>")

    def umriss(self, maske, farbe, breite=0.8):
        segs = []
        m = np.pad(maske, 1)
        for r in range(self.ny):
            for c in range(self.nx):
                if not m[r + 1, c + 1]:
                    continue
                x, y = c * PX, r * PX
                if not m[r, c + 1]:
                    segs.append(f"M{x} {y}h{PX}")
                if not m[r + 2, c + 1]:
                    segs.append(f"M{x} {y + PX}h{PX}")
                if not m[r + 1, c]:
                    segs.append(f"M{x} {y}v{PX}")
                if not m[r + 1, c + 2]:
                    segs.append(f"M{x + PX} {y}v{PX}")
        if segs:
            self.teile.append(f'<path d="{"".join(segs)}" stroke="{farbe}" stroke-width="{breite}" fill="none"/>')

    def linie(self, punkte, farbe, breite=0.6, strich=None):
        d = " ".join(f"{u * PX:.1f},{v * PX:.1f}" for u, v in punkte)
        self.teile.append(f'<polygon points="{d}" fill="none" stroke="{farbe}" stroke-width="{breite}"'
                          + (f' stroke-dasharray="{strich}"' if strich else "") + "/>")

    def kreis(self, u, v, r, farbe, fuell="none", breite=0.7, strich=None, deck=1.0):
        self.teile.append(f'<circle cx="{u * PX:.1f}" cy="{v * PX:.1f}" r="{max(r, 0.15) * PX:.1f}" fill="{fuell}" '
                          f'fill-opacity="{deck}" stroke="{farbe}" stroke-width="{breite}"'
                          + (f' stroke-dasharray="{strich}"' if strich else "") + "/>")

    def text(self, u, v, t, groesse=7, farbe="#000"):
        self.teile.append(f'<text x="{u * PX:.1f}" y="{v * PX:.1f}" font-size="{groesse}" fill="{farbe}" '
                          f'font-family="sans-serif">{_e(t)}</text>')

    def eintrag(self, farbe, text, art="fl"):
        self.legende.append((farbe, text, art))

    def svg(self) -> bytes:
        b, h = self.nx * PX, self.ny * PX
        rand, leg = 40, 360
        W, H = b + leg + 2 * rand, h + 2 * rand + 40
        o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
             f'<rect width="{W}" height="{H}" fill="#fff"/>',
             f'<text x="{rand}" y="18" font-size="13" font-family="sans-serif" font-weight="bold">{_e(self.titel)}</text>',
             f'<text x="{rand}" y="34" font-size="9" font-family="sans-serif">{_e(self.untertitel)}</text>',
             f'<g transform="translate({rand},{rand + 10})">',
             f'<rect width="{b}" height="{h}" fill="#fafafa" stroke="#000" stroke-width="0.5"/>', *self.teile]
        for i in range(0, self.ny + 1, 50):
            o.append(f'<text x="-4" y="{i * PX + 3}" font-size="7" text-anchor="end" font-family="sans-serif">{i}</text>')
        for j in range(0, self.nx + 1, 50):
            o.append(f'<text x="{j * PX}" y="{h + 10}" font-size="7" text-anchor="middle" '
                     f'font-family="sans-serif">{j}</text>')
        o.append(f'<path d="M0 {h + 22}h{50 * PX}" stroke="#000" stroke-width="1.5"/>'
                 f'<text x="{25 * PX}" y="{h + 32}" font-size="8" text-anchor="middle" '
                 f'font-family="sans-serif">50 m (1 Zelle = 1 m)</text></g>')
        o.append(f'<g transform="translate({rand + b + 20},{rand + 10})">')
        for i, (farbe, text, art) in enumerate(self.legende):
            y = i * 14
            if art == "fl":
                o.append(f'<rect x="0" y="{y}" width="10" height="10" fill="{farbe}" stroke="#333" stroke-width="0.3"/>')
            elif art == "kr":
                o.append(f'<circle cx="5" cy="{y + 5}" r="4.5" fill="none" stroke="{farbe}" stroke-width="1"/>')
            elif art == "ks":
                o.append(f'<circle cx="5" cy="{y + 5}" r="4.5" fill="none" stroke="{farbe}" stroke-width="1" '
                         f'stroke-dasharray="2,1.5"/>')
            elif art == "li":
                o.append(f'<rect x="0" y="{y}" width="10" height="10" fill="none" stroke="{farbe}" stroke-width="1"/>')
            o.append(f'<text x="15" y="{y + 9}" font-size="9" font-family="sans-serif">{_e(text)}</text>')
        o.append("</g></svg>\n")
        return "\n".join(o).encode()


def _modell(s, x, y):
    u, v = welt_zu_modell(s, np.asarray(x, float), np.asarray(y, float))
    return u / s.zelle, s.form[0] - v / s.zelle


def _poly(s, m):
    a = np.asarray(m["polygon"], float)
    u, v = _modell(s, a[:, 0], a[:, 1])
    return list(zip(u.tolist(), v.tolist()))


def _m2(n, s):
    return f"{n} Zellen, {n * s.zelle ** 2:.0f} m²"


# --------------------------------------------------------------------------- Plan

def code_stand() -> dict:
    return {rel: sha(REPO / rel) for rel in CODE_DATEIEN}


def zugangsaenderungen(dateien_z: list[Path], alte_varianten: list[str]) -> list[dict]:
    aus = []
    for p in dateien_z:
        d = lies(p)
        weg = []
        for pid in QUELLPROJEKTE:
            if pid in d.get("projekte", {}):
                weg.append(["projekte", pid])
        for k in sorted(d.get("szenarioeigentum", {})):
            sid, _, name = k.partition("/")
            if sid in QUELLPROJEKTE or (sid == IST and name in alte_varianten):
                weg.append(["szenarioeigentum", k])
        for k in sorted(d.get("laufordnung", {})):
            sid, _, name = k.partition("/")
            if sid in QUELLPROJEKTE or (sid == IST and name in alte_varianten):
                weg.append(["laufordnung", k])
        # Freigegeben werden die zu streichenden Einträge, nicht die ganze Datei: der Betrieb ändert sie bis zum
        # Wartungsfenster (Anmeldungen, Laufordnung); die Ausführung verlangt genau diese Einträge mit diesen Werten.
        aus.append({"datei": str(p), "entfernen": weg, "eintraege_sha256": eintraege_sha(d, weg)})
    return aus


def eintraege_sha(d: dict, weg: list) -> str:
    return sha_bytes(json.dumps([[feld, k, d[feld][k]] for feld, k in weg], ensure_ascii=False,
                                sort_keys=True).encode())


def planen(daten: Path, csv_pfad: Path, zugangsdateien: list[Path], arbeit: Path, erstellt: str,
           erwartet: dict = ERWARTET) -> dict:
    """Baut das neue Projekt vollständig in arbeit/palm_liebig_ist; liest Projektdaten nur."""
    projekte = daten / "projekte"
    ist = projekte / IST
    katalog = lade_katalog()
    s0 = lade_paket(ist / "paket")
    kopf0 = lies(ist / "paket/paket.json")
    var = {n: lies(ist / f"varianten/{n}.json") for n in ("ist_sym_v1", "r_1", "r_2")}
    sym = var["ist_sym_v1"]["massnahmen"]
    voraussetzung(sum(m["typ"] == "belag" for m in sym) == erwartet["sym_belag"]
                  and sum(m["typ"] == "abriss" for m in sym) == erwartet["sym_abriss"] and len(sym) == erwartet[
                      "sym_belag"] + erwartet["sym_abriss"], "ist_sym_v1: unerwartete Maßnahmen")
    voraussetzung(not any(m.get("materialbindungen") for m in sym), "ist_sym_v1 enthält Materialbindungen")
    r = {n: var[n]["massnahmen"] for n in ("r_1", "r_2")}
    for n in r:
        voraussetzung(sum(m["typ"] == "belag" for m in r[n]) == erwartet["r_belag"]
                      and sum(m["typ"] == "palm_baum" for m in r[n]) == erwartet["r_baeume"], f"{n}: unerwartet")
    rb = {n: [m for m in r[n] if m["typ"] == "belag"] for n in r}
    voraussetzung([{k: m[k] for k in ("material", "polygon")} for m in rb["r_1"]]
                  == [{k: m[k] for k in ("material", "polygon")} for m in rb["r_2"]], "Beläge r_1 und r_2 verschieden")
    tabelle = csv_lesen(csv_pfad)
    hk = hecken(daten, s0)
    h = s0.veg_typ == 2 if s0.veg_typ is not None else np.zeros(s0.form, bool)
    voraussetzung(int(h.sum()) == erwartet["hecken"], f"{int(h.sum())} Heckenzellen statt {erwartet['hecken']}")
    voraussetzung(np.array_equal(hk["hoehe"] > 0, h) and np.allclose(hk["hoehe"][h], s0.veg_hoehe[h]),
                  "Heckenmaske/-höhe der INX passt nicht zum Paket")
    voraussetzung(np.allclose(hk["lad_alt"][h], s0.veg_lad[h], atol=1e-5),
                  "hecken_lad mit der gemeinsamen Liste ergibt nicht das heutige veg_lad")

    # --- neues IST
    beet, beet_orte = beet_massnahmen(s0)
    s1, ber_ist = sz.anwenden(s0, [*sym, *beet], katalog)
    ber_ist = ber_ist["massnahmen"]
    voraussetzung(all(b["zellen"] == 1 for b in ber_ist[-2:]), "Beet trifft nicht genau eine Zelle")
    neue_baeume, baum_nachweis = bestandsbaeume(s0, tabelle, erwartet)
    s1.pflanzen = neue_baeume
    s1.veg_lad = np.where(h, hk["lad_neu"], 0.0).astype(s0.veg_lad.dtype)
    s1.name = s0.name
    befunde = pruefe(s1, katalog)
    voraussetzung(not befunde, f"Neues IST: {befunde}")
    lw_ist = letzter_schreiber(s0, [*sym, *beet])

    aus = arbeit / IST
    voraussetzung(not aus.exists(), f"Arbeitsziel belegt: {aus}")
    aus.mkdir(parents=True)
    extra = {k: v for k, v in kopf0.items() if k not in ("schema_version", "name", "breite", "laenge", "zeitzone",
             "epsg", "zelle_m", "spalten", "zeilen", "nordrichtung_grad", "drehung_grad", "hoehenbezug",
             "katalog_version", "erstellt", "quellen")}
    quellen = [*kopf0.get("quellen", []),
               {"inhalt": "Neues IST: Beläge und Abrisse", "quelle": "Szenario ist_sym_v1",
                "sha256": sha(ist / "varianten/ist_sym_v1.json")},
               {"inhalt": "Bestandsbäume", "quelle": CSV_NAME, "sha256": sha(csv_pfad)},
               {"inhalt": "Hecken hecke_neu", "quelle": "Pocock et al. (2010) Tab. 3, hecken_lad"}]
    schreibe_paket(s1, aus / "paket", {**extra, "erstellt": erstellt, "werkzeug": "scripts/palm_liebig_neuaufbau.py"},
                   quellen)
    basis = lade_paket(aus / "paket")
    vergleich = modellvergleich(s1, basis)
    voraussetzung(not vergleich, f"Paket nach Rücklesen verschieden: {vergleich}")

    # --- Varianten
    baeume_var, zuordnung = variantenbaeume([m for m in r["r_1"] if m["typ"] == "palm_baum"],
                                            [m for m in r["r_2"] if m["typ"] == "palm_baum"])
    beet_b, _ = beet_massnahmen(basis)
    szenen, vberichte = {"ist": basis}, {}
    for name in VARIANTEN:
        ms = [*copy.deepcopy(rb["r_1"]), *beet_b, *baeume_var[name]]
        szene, ber = sz.anwenden(basis, ms, katalog)
        ber = ber["massnahmen"]
        voraussetzung(not (b := pruefe(szene, katalog)), f"{name}: {b}")
        kleinst = [i for i, b in enumerate(ber[:len(rb["r_1"])]) if b["zellen"] == 0]
        voraussetzung(kleinst == erwartet["kleinst"], f"{name}: wirkungslose Flächen {kleinst}")
        voraussetzung(all(b["zellen"] == 1 for b in ber[len(rb["r_1"]):len(rb["r_1"]) + 2]), "Beet in Variante")
        szenen[name] = szene
        payload = {"name": name, "basis": IST, "kopie_von": "ist", "erstellt": erstellt, "massnahmen": ms,
                   "neuaufbau": {"werkzeug": "scripts/palm_liebig_neuaufbau.py", "belaege": "r_1 (in r_2 identisch)",
                                 "baummasse": VARIANTEN[name], "wirkungslos": kleinst}}
        (aus / "varianten").mkdir(exist_ok=True)
        (aus / f"varianten/{name}.json").write_bytes(json_bytes(payload))
        vberichte[name] = {"massnahmen": len(ms), "wirkungslos": kleinst,
                           "zellen_geaendert": int((szene.boden_code != basis.boden_code).sum())}
    from klimacheck_core.domain import h_max
    referenz = lies(ist / "eingaben/referenzgitter.json")
    hm = h_max(list(szenen.values()))
    voraussetzung(hm == referenz["h_max_m"], f"h_max {hm} statt {referenz['h_max_m']}: Referenzgitter verändert")

    # --- Eingaben, Nachweis, Texte
    for p in dateien(ist / "eingaben"):
        z = aus / p.relative_to(ist)
        z.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, z)
    shutil.copy2(csv_pfad, aus / "eingaben" / CSV_NAME)
    for p in (hk["inx"], *hk["listen"]):
        z = aus / "eingaben/hecken" / Path(p).name
        z.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, z)
    static = static_bauen(basis, aus / "nachweis", referenz, katalog)
    eingaben = {"paket": {p.name: sha(p) for p in dateien(ist / "paket")},
                "ist_sym_v1": sha(ist / "varianten/ist_sym_v1.json"), "r_1": sha(ist / "varianten/r_1.json"),
                "r_2": sha(ist / "varianten/r_2.json"), "csv": sha(csv_pfad), "hecken": hk["quellen"],
                "palm_csd": generator_quellen()}
    ergebnis = {str(p.relative_to(aus)): sha(p) for p in [*dateien(aus / "paket"), *dateien(aus / "varianten")]}
    kopf = {"erstellt": erstellt, "skript": "scripts/palm_liebig_neuaufbau.py", "skriptversion": VERSION,
            "code_sha256": code_stand(), "eingaben_sha256": eingaben, "ergebnis_sha256": ergebnis,
            "ergebnis_gesamt_sha256": sha_bytes(json_bytes(ergebnis))}
    hecken_tab = heckentabelle(hk, s0, h, lw_ist, sym)
    baumdaten = {"ist_alt": s0.pflanzen, "ist_neu": basis.pflanzen, "beet": beet_orte, "nachweis": baum_nachweis}
    skizze = skizze_schreiben(aus / SKIZZE, s0, basis, szenen, sym, beet, lw_ist, rb["r_1"], baeume_var, hk, h,
                              baumdaten, vberichte, zuordnung, kopf, hecken_tab)
    herkunft_schreiben(aus, baum_nachweis, hk, hecken_tab, vberichte, zuordnung, kopf, beet_orte, static)
    (aus / "projekt.json").write_bytes(json_bytes({"titel": TITEL, "varianten": list(VARIANTEN)}))
    (aus / "nachweis/bauprotokoll.json").write_bytes(json_bytes({**kopf, "static": static, "gitter": referenz["gitter"],
                                                                 "hecken": {"alt": hk["bericht_alt"], "neu": hk["bericht_neu"]},
                                                                 "varianten": vberichte, "zuordnung_r2_r1": zuordnung}))
    (aus / "nachweis/aenderungen.json").write_bytes(json_bytes({"bestandsbaeume": baum_nachweis, "beet": {
        str(k): v for k, v in beet_orte.items()}, "hecken": hecken_tab, "varianten": vberichte}))
    (aus / "paketpruefung.json").write_bytes(json_bytes({"projekt": IST, "pflanzen": len(basis.pflanzen),
        "domain_sha256": static["domain_sha256"], "static_sha256": static["static_sha256"],
        "vergleich": "Alle Standortfelder nach Schreiben und Rücklesen identisch", "befunde": []}))
    (aus / "MANIFEST.sha256").write_text("".join(f"{sha(p)}  {p.relative_to(aus).as_posix()}\n"
                                                 for p in dateien(aus) if p.name != "MANIFEST.sha256"),
                                         encoding="utf-8")

    # --- Löschliste
    alt_vorhanden = sorted(p.stem for p in (ist / "varianten").glob("*.json"))
    voraussetzung(alt_vorhanden == sorted(ALTE_VARIANTEN), f"Varianten im Projekt abweichend: {alt_vorhanden}")
    behalten = {str(p.relative_to(ist)) for p in dateien(ist / "eingaben")}
    loesch = {"projekt": IST, "titel_neu": TITEL,
              "ist_dateien_ersetzt_oder_entfernt": {str(p.relative_to(ist)): sha(p) for p in dateien(ist)
                                                    if str(p.relative_to(ist)) not in behalten},
              "ist_dateien_behalten": sorted(behalten),
              "projekte_entfernen": {pid: {str(p.relative_to(projekte / pid)): sha(p) for p in dateien(projekte / pid)}
                                     for pid in QUELLPROJEKTE},
              "zugangsdateien": zugangsaenderungen(zugangsdateien, list(ALTE_VARIANTEN)),
              "eingaben_sha256": eingaben, "ergebnis_gesamt_sha256": kopf["ergebnis_gesamt_sha256"],
              "skizze_sha256": skizze}
    return {"loeschliste": loesch, "freigabe_sha256": sha_bytes(json_bytes(loesch)), "kopf": kopf,
            "static": static, "hecken": hecken_tab, "varianten": vberichte, "zuordnung": zuordnung,
            "beet": beet_orte, "baeume": baum_nachweis, "ist_berichte": ber_ist}


def heckentabelle(hk, s0, h, lw_ist, sym) -> dict:
    lehm = np.zeros(s0.form, bool)
    for i, m in enumerate(sym):
        if m["typ"] == "belag" and m["material"] == LEHM:
            lehm |= lw_ist == i
    zeilen = []
    for hoehe in sorted({float(x) for x in s0.veg_hoehe[h]}):
        sel = h & (s0.veg_hoehe == hoehe)
        ids = sorted({str(x) for x in hk["ids"][sel]})
        aus_a = sum(b["ausserhalb_messbereich"] for b in hk["bericht_alt"] if b["kennung"] in ids)
        aus_n = sum(b["ausserhalb_messbereich"] for b in hk["bericht_neu"] if b["kennung"] in ids)
        geaendert = int((sel & ~np.isclose(hk["lad_alt"], hk["lad_neu"])).sum())
        f = lambda a: [round(float(np.min(a[sel])), 3), round(float(np.median(a[sel])), 3), round(float(np.max(a[sel])), 3)]
        zeilen.append({"hoehe_m": hoehe, "zellen": int(sel.sum()), "kennungen": {i: hk["klassen"][i][0] for i in ids},
                       "zellen_geaendert": geaendert, "lad_alt": f(hk["lad_alt"]), "lad_neu": f(hk["lad_neu"]),
                       "lai_alt": f(hk["lai_alt"]), "lai_neu": f(hk["lai_neu"]),
                       "ausserhalb_messbereich_alt": aus_a, "ausserhalb_messbereich_neu": aus_n,
                       "auf_lehm": int((sel & lehm).sum())})
    return {"je_hoehe": zeilen, "lehm_zellen": int(lehm.sum()), "lehm_mit_hecke": int((lehm & h).sum())}


def _materialname(s, katalog, c):
    c = int(c)
    if c == 0:
        return "Gebäude"
    e = (s.materialien or {}).get("boden", {}).get(str(c))
    if e:
        return e.get("name", str(c))
    e = katalog["materialien"].get(str(c))
    return (e or {}).get("name", str(c))


def skizze_schreiben(ordner: Path, s0, s1, szenen, sym, beet, lw_ist, rb1, baeume_var, hk, h, baumdaten,
                     vberichte, zuordnung, kopf, hecken_tab) -> dict:
    katalog = lade_katalog()
    ordner.mkdir(parents=True, exist_ok=True)
    ny, nx = s0.form
    geb0, geb1 = s0.gebaeude_hoehe > 0, s1.gebaeude_hoehe > 0
    name = lambda s, c: _materialname(s, katalog, c)
    zeilen = []                                      # Änderungstabelle: art, ort, alt, neu, quelle

    def bereich(mask):
        zz, cc = np.nonzero(mask)
        return f"Zeilen {zz.min()}–{zz.max()}, Spalten {cc.min()}–{cc.max()}, {int(mask.sum())} Zellen" if len(zz) else "keine Zelle"

    def zusammensetzung(s, mask, geb=None):
        alt = np.where(geb[mask], 0, s.boden_code[mask]) if geb is not None else s.boden_code[mask]
        werte, n = np.unique(alt, return_counts=True)
        return "; ".join(f"{name(s, w)} {k}" for w, k in sorted(zip(werte.tolist(), n.tolist()), key=lambda t: -t[1]))

    # (a) Boden
    ka = Karte(ny, nx, "(a) Boden: altes PALM-IST → neues IST",
               f"jede geänderte Zelle nach neuem Material; Gebäude grau; Abrisse rot umrandet; Modellgitter, "
               f"Drehung {s0.drehung_grad:.1f}° gegen Nord")
    ka.zellen(geb1, "#9e9e9e")
    geaendert = (s1.boden_code != s0.boden_code) | (geb0 != geb1)
    codes = [int(c) for c, _ in sorted(zip(*np.unique(s1.boden_code[geaendert], return_counts=True)),
                                       key=lambda t: -t[1])]
    for i, c in enumerate(codes):
        m = geaendert & (s1.boden_code == c)
        ka.zellen(m, PALETTE[i % len(PALETTE)])
        ka.eintrag(PALETTE[i % len(PALETTE)], f"{name(s1, c)}: {_m2(int(m.sum()), s0)}")
    abr = geb0 & ~geb1
    ka.umriss(abr, "#d00000", 1.2)
    ka.eintrag("#d00000", f"Abriss: {_m2(int(abr.sum()), s0)}", "li")
    ka.eintrag("#9e9e9e", "Gebäude (neues IST)")
    ka.eintrag("#ffffff", f"geändert gesamt: {_m2(int(geaendert.sum()), s0)}", "li")
    for i, m in enumerate([*sym, *beet]):
        sel = lw_ist == i
        quelle = f"ist_sym_v1 Maßnahme {i}" if i < len(sym) else f"Beet fid {BEET_FIDS[i - len(sym)]}"
        neu = name(s1, s1.boden_code[sel][0]) if sel.any() else "–"
        zeilen.append(("Abriss" if m["typ"] == "abriss" else ("Beet" if i >= len(sym) else "Belag"), bereich(sel),
                       zusammensetzung(s0, sel, geb0) if sel.any() else "wirkungslos (überdeckt)", neu, quelle))
    (ordner / "a_boden.svg").write_bytes(ka.svg())

    # (b) Hecken
    kb = Karte(ny, nx, "(b) Hecken: hecke_alt/hecke_neu → hecke_neu (Pocock et al. 2010, Tab. 3)",
               "Farbe: Höhe und ob sich LAD/LAI ändert; Punkt: Lehmboden aus ist_sym_v1 darunter")
    kb.zellen(geb1, "#9e9e9e")
    gruen = {1.0: ("#c7e9c0", "#31a354"), 2.0: ("#a1d99b", "#006d2c"), 4.0: ("#74c476", "#00441b")}
    for z in hecken_tab["je_hoehe"]:
        sel = h & (s0.veg_hoehe == z["hoehe_m"])
        ch = sel & ~np.isclose(hk["lad_alt"], hk["lad_neu"])
        hell, dunkel = gruen.get(z["hoehe_m"], ("#ccc", "#333"))
        kb.zellen(sel & ~ch, hell)
        kb.zellen(ch, dunkel)
        kb.eintrag(dunkel, f"{z['hoehe_m']:g} m geändert: {z['zellen_geaendert']} Zellen, LAI Median "
                           f"{z['lai_alt'][1]:.2f} → {z['lai_neu'][1]:.2f}")
        kb.eintrag(hell, f"{z['hoehe_m']:g} m schon hecke_neu: {z['zellen'] - z['zellen_geaendert']} Zellen")
        for k, klasse in z["kennungen"].items():
            m = sel & (hk["ids"] == k)
            zeilen.append(("Hecke", f"{k} ({z['hoehe_m']:g} m), {bereich(m)}",
                           f"{klasse}, LAD {np.median(hk['lad_alt'][m]):.3f}", f"hecke_neu, LAD {np.median(hk['lad_neu'][m]):.3f}",
                           "Pocock et al. (2010) Tab. 3; envimet_parameter.hecken_lad"))
    lehm = np.zeros(s0.form, bool)
    for i, m in enumerate(sym):
        if m["typ"] == "belag" and m["material"] == LEHM:
            lehm |= lw_ist == i
    zz, cc = np.nonzero(lehm & h)
    for r, c in zip(zz.tolist(), cc.tolist()):
        kb.teile.append(f'<circle cx="{c * PX + 1.5}" cy="{r * PX + 1.5}" r="0.5" fill="#000"/>')
    kb.eintrag("#000", f"Hecke auf Lehmboden (ist_sym_v1): {int((lehm & h).sum())} Zellen", "li")
    (ordner / "b_hecken.svg").write_bytes(kb.svg())

    # (c) Bestandsbäume
    kc = Karte(ny, nx, "(c) Bestandsbäume: alt → neu (Kronen maßstäblich)",
               "grau gestrichelt: alte Krone; grün: neue Krone; rot: Gattung gewechselt; braun: Beet in der Stammzelle")
    kc.zellen(geb1, "#d0d0d0")
    beet_m = np.zeros(s0.form, bool)
    for fid, (r, c) in baumdaten["beet"].items():
        beet_m[r, c] = True
    kc.zellen(beet_m, "#8c510a")
    wechsel = 0
    for a, n, nach in zip(baumdaten["ist_alt"], baumdaten["ist_neu"], baumdaten["nachweis"]):
        u, v = _modell(s0, a["x"], a["y"])
        from klimacheck_core.palm_baum import aufgeloest
        try:
            ka_d = aufgeloest(a)[0]["kronendurchmesser"]
        except Exception:
            ka_d = a.get("kronendurchmesser") or 0
        kc.kreis(float(u), float(v), ka_d / 2, "#777", strich="2,1.5")
        gw = nach["alt"]["gattung"] != nach["neu"]["gattung"]
        wechsel += gw
        kc.kreis(float(u), float(v), n["kronendurchmesser"] / 2, "#d62728" if gw else "#2ca02c", breite=0.9)
        if gw or nach["fid"] in BEET_FIDS:
            kc.text(float(u) + 1, float(v) - 1, f"{nach['fid']}", 6)
        zeilen.append(("Bestandsbaum", f"fid {nach['fid']}",
                       "{gattung} h {hoehe} k {kronendurchmesser} s {stammdurchmesser} lai {lai} f {form}".format(**{
                           k: nach["alt"].get(k) for k in nach["neu"]}),
                       "{gattung} h {hoehe} k {kronendurchmesser} s {stammdurchmesser} lai {lai} f {form}".format(**nach["neu"]),
                       f"Gattung: {nach['gattung_quelle']}; Höhe/Krone: {CSV_NAME}; Stamm: {nach['quellen']['stammdurchmesser']}; "
                       f"LAI: {nach['quellen']['lai']}; Form: {nach['quellen']['form']}"))
    kc.eintrag("#777", f"alte Krone ({len(baumdaten['ist_alt'])} Bäume)", "ks")
    kc.eintrag("#2ca02c", "neue Krone, Gattung gleich", "kr")
    kc.eintrag("#d62728", f"neue Krone, Gattung gewechselt ({wechsel})", "kr")
    kc.eintrag("#8c510a", "Beet (beet, Code 9) in der Stammzelle fid 71, 75")
    (ordner / "c_baeume.svg").write_bytes(kc.svg())

    # (d) liebig_2027 gegenüber neuem IST
    s27 = szenen["liebig_2027"]
    kd = Karte(ny, nx, "(d) liebig_2027 gegenüber dem neuen IST",
               "Zellen der r_1-Beläge nach neuem Material; blau: r_1-Ränder; magenta: wirkungslose Kleinstflächen; "
               "Kreise: 18 neue Bäume (Maße r_1)")
    kd.zellen(geb1, "#9e9e9e")
    ge = s27.boden_code != s1.boden_code
    codes = [int(c) for c, _ in sorted(zip(*np.unique(s27.boden_code[ge], return_counts=True)), key=lambda t: -t[1])]
    for i, c in enumerate(codes):
        m = ge & (s27.boden_code == c)
        kd.zellen(m, PALETTE[i % len(PALETTE)])
        kd.eintrag(PALETTE[i % len(PALETTE)], f"{name(s27, c)}: {_m2(int(m.sum()), s0)}")
    lw27 = letzter_schreiber(s1, rb1)
    for i, m in enumerate(rb1):
        wl = i in vberichte["liebig_2027"]["wirkungslos"]
        kd.linie(_poly(s0, m), "#e7298a" if wl else "#2b6cb0", 1.0 if wl else 0.4)
        if wl:
            pts = _poly(s0, m)
            kd.text(pts[0][0] + 1, pts[0][1], str(i), 6, "#e7298a")
        sel = lw27 == i
        zeilen.append(("Belag liebig_2027/2047", bereich(sel) if sel.any() else "wirkungslos: keine Zellmitte",
                       zusammensetzung(s1, sel) if sel.any() else "–", m["material"], f"r_1 Maßnahme {i}"))
    kd.umriss(beet_m, "#000", 1.0)
    for b in baeume_var["liebig_2027"]:
        u, v = _modell(s0, b["x"], b["y"])
        kd.kreis(float(u), float(v), b["kronendurchmesser"] / 2, "#00441b", breite=0.9)
        zeilen.append(("Neuer Baum liebig_2027", f"Kennung {b['quellobjekt']['kennung']}", "–",
                       f"{b['gattung']} h {b['hoehe']} k {b['kronendurchmesser']} s {b['stammdurchmesser']} lai {b['lai']}",
                       b["quellobjekt"]["masse_aus"]))
    kd.eintrag("#2b6cb0", "Rand der r_1-Flächen (150)", "li")
    kd.eintrag("#e7298a", f"wirkungslos (keine Zellmitte): {vberichte['liebig_2027']['wirkungslos']}", "li")
    kd.eintrag("#000", "Beet fid 71, 75 (gewinnt über r_1)", "li")
    kd.eintrag("#00441b", "neue Bäume (18), Krone maßstäblich", "kr")
    kd.eintrag("#fff", f"geändert gesamt: {_m2(int(ge.sum()), s0)}", "li")
    (ordner / "d_liebig_2027.svg").write_bytes(kd.svg())

    # (e) liebig_2047 gegenüber liebig_2027
    ke = Karte(ny, nx, "(e) liebig_2047 gegenüber liebig_2027: nur die Baummaße",
               "gestrichelt: Krone 2027 (r_1); durchgezogen: Krone 2047 (r_2); Beschriftung r_1-Kennung ← r_2-Kennung")
    ke.zellen(geb1, "#d0d0d0")
    voraussetzung(np.array_equal(szenen["liebig_2047"].boden_code, s27.boden_code), "2047 und 2027 Boden verschieden")
    z2 = {z["r1"]: z["r2"] for z in zuordnung}
    for a, b in zip(baeume_var["liebig_2027"], baeume_var["liebig_2047"]):
        u, v = _modell(s0, a["x"], a["y"])
        ke.kreis(float(u), float(v), a["kronendurchmesser"] / 2, "#777", strich="2,1.5")
        ke.kreis(float(u), float(v), b["kronendurchmesser"] / 2, "#2ca02c", breite=0.9)
        k = a["quellobjekt"]["kennung"]
        ke.text(float(u) + 1, float(v) - 1, f"{k}←{z2[k]}", 6)
        zeilen.append(("Baummaße liebig_2047", f"Kennung {k}",
                       f"h {a['hoehe']} k {a['kronendurchmesser']} s {a['stammdurchmesser']} lai {a['lai']}",
                       f"h {b['hoehe']} k {b['kronendurchmesser']} s {b['stammdurchmesser']} lai {b['lai']}",
                       f"r_2 Kennung {z2[k]}"))
    ke.eintrag("#777", "Krone liebig_2027 (Maße r_1)", "ks")
    ke.eintrag("#2ca02c", "Krone liebig_2047 (Maße r_2)", "kr")
    (ordner / "e_liebig_2047.svg").write_bytes(ke.svg())

    # Tabelle CSV und Markdown
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(["nr", "art", "ort", "alt", "neu", "quelle"])
    for i, z in enumerate(zeilen, 1):
        w.writerow([i, *z])
    (ordner / "aenderungen.csv").write_bytes(buf.getvalue().encode())
    md = ["# Veränderungsskizze Neuaufbau PALM Liebig", "",
          f"- Datum: {kopf['erstellt']}", f"- Skript: `{kopf['skript']}`, Version {kopf['skriptversion']}, "
          f"SHA-256 {kopf['code_sha256']['scripts/palm_liebig_neuaufbau.py']}",
          f"- Ergebnis (Paket und Varianten) SHA-256: `{kopf['ergebnis_gesamt_sha256']}`", "",
          "## Eingaben (SHA-256)", ""]
    for k, v in kopf["eingaben_sha256"].items():
        if isinstance(v, dict):
            md += [f"- {k}:"] + [f"  - `{kk}`: `{vv}`" for kk, vv in v.items()]
        else:
            md.append(f"- {k}: `{v}`")
    md += ["", "## Code (SHA-256)", ""] + [f"- `{k}`: `{v}`" for k, v in kopf["code_sha256"].items()]
    md += ["", "## Karten", "", "![a](a_boden.svg)", "![b](b_hecken.svg)", "![c](c_baeume.svg)",
           "![d](d_liebig_2027.svg)", "![e](e_liebig_2047.svg)", "",
           "## Hecken je Höhe", "", "| Höhe | Zellen | davon geändert | LAD alt (min/med/max) | LAD neu | LAI alt | LAI neu | "
           "außerhalb Messbereich alt → neu | auf Lehm |", "|---|---|---|---|---|---|---|---|---|"]
    for z in hecken_tab["je_hoehe"]:
        md.append(f"| {z['hoehe_m']:g} m | {z['zellen']} | {z['zellen_geaendert']} | {z['lad_alt']} | {z['lad_neu']} | "
                  f"{z['lai_alt']} | {z['lai_neu']} | {z['ausserhalb_messbereich_alt']} → {z['ausserhalb_messbereich_neu']} "
                  f"| {z['auf_lehm']} |")
    md += ["", f"Lehmboden-Zellen aus ist_sym_v1: {hecken_tab['lehm_zellen']}, davon mit Hecke: "
               f"{hecken_tab['lehm_mit_hecke']}.", "", "## Alle Änderungen", "",
           "| Nr | Art | Ort | alt | neu | Quelle |", "|---|---|---|---|---|---|"]
    for i, z in enumerate(zeilen, 1):
        md.append("| " + " | ".join([str(i), *(str(x).replace("|", "/") for x in z)]) + " |")
    (ordner / "aenderungen.md").write_bytes(("\n".join(md) + "\n").encode())
    (ordner / "kopf.json").write_bytes(json_bytes(kopf))
    return {p.name: sha(p) for p in dateien(ordner)}


def herkunft_schreiben(aus: Path, baum_nachweis, hk, hecken_tab, vberichte, zuordnung, kopf, beet_orte, static):
    t = ["# Liebig_ist (palm_liebig_ist)", "",
         f"Neuaufbau vom {kopf['erstellt'][:10]} mit `scripts/palm_liebig_neuaufbau.py` (Version {kopf['skriptversion']}) "
         "nach den Entscheidungen des Projektleiters vom 13.12.2026. Belege und Karten: "
         f"[Veränderungsskizze]({SKIZZE}/aenderungen.md).", "",
         "## Quellen", "",
         "- PALM-IST: Paket von palm_liebig_ist vor dem Neuaufbau (Raster, Materialien, Bestandsbaumstandorte); "
         "Herkunft des Pakets siehe `paket/paket.json` (`quellen`) und `eingaben/`.",
         "- Szenario `ist_sym_v1` (198 Beläge, 4 Abrisse) als Teil des neuen IST; die 17 Maßnahmen "
         "Basaltpflaster_Schlackeersatz aus `ist_sym_v2` entfallen.",
         f"- Korrekturtabelle `eingaben/{CSV_NAME}`: Höhe, Kronendurchmesser, Gattung und PALM-Tree-ID der "
         "Bestandsbäume.",
         "- `r_1` und `r_2` (palm_liebig_r_1/_r_2, zusammengeführt am 13.12.2026): 150 Beläge (in beiden identisch), "
         "18 neue Bäume; Standorte und Kennungen aus r_1, Maße liebig_2027 aus r_1, liebig_2047 aus r_2.",
         f"- palm_csd `tree_defaults.csv` (`trunk_diameter`, Kronenform und LAI ohne Bibliotheksbeleg), PALM-Quellstand "
         f"`{kopf['eingaben_sha256']['palm_csd']['pfad']}`, SHA-256 "
         f"`{kopf['eingaben_sha256']['palm_csd']['palm_csd/data/tree_defaults.csv']}`.",
         "- Baumbibliothek von KlimaCheck (belegte Kronenform und LAI haben Vorrang).",
         "- Pocock, Evans und Memmott (2010), Tab. 3 (`pocock2010`): LAI der Hecken, Klasse hecke_neu.", "",
         "## Hecken", "",
         f"Alle Hecken dieses Projekts haben die Klasse hecke_neu: {POCOCK_BEGRUENDUNG}. Das LAD ist mit "
         "`envimet_parameter.hecken_lad` aus dem ENVI-met-Modell (`eingaben/hecken/`) und einer nur für diesen Lauf "
         "geänderten Kopie der Pflanzensätze gerechnet; die gemeinsame Zuordnungsliste und andere Projekte bleiben "
         "unverändert (dort hecke_alt für die dichten Hecken 0200H*/0100H*).", "",
         "| Höhe | Zellen | geändert | LAI alt (Median) | LAI neu (Median) | außerhalb Messbereich (neu) |",
         "|---|---|---|---|---|---|"]
    for z in hecken_tab["je_hoehe"]:
        t.append(f"| {z['hoehe_m']:g} m | {z['zellen']} | {z['zellen_geaendert']} | {z['lai_alt'][1]} | {z['lai_neu'][1]} | "
                 f"{z['ausserhalb_messbereich_neu']} |")
    t += ["", "Außerhalb des Messbereichs gilt der LAI am Bereichsrand (keine Extrapolation).", "",
          "## Beet", "",
          "Die Stammzellen von fid 71 (Buxus) und fid 75 (Ficus, PALM Default) sind Beet (Katalogmaterial `beet`, "
          "Code 9) im IST und in beiden Varianten; in den Varianten nach den r_1-Maßnahmen, damit das Beet gewinnt. "
          + ", ".join(f"fid {k}: Zeile {r}, Spalte {c}" for k, (r, c) in beet_orte.items()) + ".", "",
          "## Varianten", ""]
    for n, v in vberichte.items():
        t.append(f"- `{n}`: {v['massnahmen']} Maßnahmen, {v['zellen_geaendert']} Zellen geändert; wirkungslos "
                 f"(keine Zellmitte): r_1-Maßnahmen {v['wirkungslos']}.")
    t += ["", "Zuordnung r_2 → r_1 über den Standort: " + ", ".join(
          f"{z['r1']}←{z['r2']}" for z in zuordnung if z["r1"] != z["r2"]) + "; übrige Kennungen gleich.", "",
          "## Bestandsbäume", "",
          "Höhe und Kronendurchmesser aus der CSV; Stammdurchmesser aus `tree_defaults.csv` (Zeile = Tree-ID), "
          "Kronenform und LAI aus der Baumbibliothek, wo sie Belegtes hat, sonst aus `tree_defaults.csv`; "
          "Höhe, Kronendurchmesser und Stammdurchmesser stehen ausdrücklich in `paket/pflanzen.json`; LAI und Kronenform "
          "setzt `palm_baum.aufgeloest` beim Bau mit ihrer Herkunft (Werte in der Tabelle).", "",
          "| fid | Gattung | Gattung aus | Tree-ID | Höhe | Krone | Stamm | LAI | Form | LAI/Form aus |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for b in sorted(baum_nachweis, key=lambda b: b["fid"]):
        n = b["neu"]
        t.append(f"| {b['fid']} | {n['gattung']} | {b['gattung_quelle']} | {b['tree_id']} | {n['hoehe']:g} | "
                 f"{n['kronendurchmesser']:g} | {n['stammdurchmesser']:g} | {n['lai']:g} | {n['form']} | "
                 f"{b['quellen']['lai']} / {b['quellen']['form']} |")
    t += ["", "## Static Driver", "",
          f"`nachweis/ist_static` (SHA-256 `{static['static_sha256']}`) und `nachweis/ist_domain.nc` auf dem "
          "Referenzgitter `eingaben/referenzgitter.json`; Prüfung nach Schreiben und Rücklesen in `paketpruefung.json`.",
          ""]
    (aus / "HERKUNFT.md").write_text("\n".join(t), encoding="utf-8")


# --------------------------------------------------------------------------- Ausführung

def sicherungsordner(daten: Path, jetzt: datetime) -> Path:
    return daten / ".sicherung" / f"liebig-neuaufbau-{jetzt.strftime('%Y%m%dT%H%M%SZ')}"


def sichern_tar(daten: Path, ziel: Path, skizze: Path, loeschliste: dict) -> dict:
    projekte = daten / "projekte"
    ziel.mkdir(parents=True, mode=0o700)
    os.chmod(ziel, 0o700)
    summen, tarpfad = [], ziel / "projekte.tar"
    with tarfile.open(tarpfad, "w") as tar:
        for pid in (IST, *QUELLPROJEKTE):
            for p in dateien(projekte / pid):
                voraussetzung(not p.is_symlink(), f"Symlink im Projekt: {p}")
                rel = f"projekte/{p.relative_to(projekte).as_posix()}"
                summen.append(f"{sha(p)}  {rel}\n")
                tar.add(p, arcname=rel, recursive=False)
    os.chmod(tarpfad, 0o600)
    (ziel / "SHA256SUMS").write_text("".join(summen), encoding="utf-8")
    (ziel / "loeschliste.json").write_bytes(json_bytes(loeschliste))
    shutil.copytree(skizze, ziel / "veraenderungsskizze")
    erwartet = {z.split("  ", 1)[1].rstrip("\n"): z.split("  ", 1)[0] for z in summen}
    gesehen = {}
    with tarfile.open(tarpfad) as tar:
        for m in tar.getmembers():
            if m.isfile():
                gesehen[m.name] = sha_bytes(tar.extractfile(m).read())
    voraussetzung(gesehen == erwartet, "Sicherung: Prüfsummen im tar weichen ab")
    for p in dateien(ziel):
        os.chmod(p, 0o600)
    return {"ordner": str(ziel), "dateien": len(erwartet), "tar_sha256": sha(tarpfad)}


def zugang_vorbereiten(eintrag: dict) -> tuple[Path, dict]:
    """Einträge streichen (nur im Speicher) und das Ergebnis prüfen; altes Format (profil/palm_experte) über die
    Migration im Speicher, damit die anschließende Umstellung auf nutzervorlage mit der geänderten Datei gelingt."""
    from klimacheck_web import mitgliedschaft as mg
    p = Path(eintrag["datei"])
    d = lies(p)
    for feld, k in eintrag["entfernen"]:
        voraussetzung(k in d.get(feld, {}), f"{feld}/{k} fehlt in {p}")
    voraussetzung(eintraege_sha(d, eintrag["entfernen"]) == eintrag["eintraege_sha256"],
                  f"Zu streichende Einträge seit dem Trockenlauf verändert: {p}")
    for feld, k in eintrag["entfernen"]:
        del d[feld][k]
    try:
        mg.pruefe_bestand(mg.nutzervorlage_migrieren(d)[0])          # altes Format
    except ValueError:
        mg.pruefe_bestand(copy.deepcopy(d))                           # schon nutzervorlage
    return p, d


def zugaenge_sichern(dateien_z: list[Path]) -> list[str]:
    """Eine Sicherung je Sicherungsort mit allen Zugangsdateien dort (sicherungen/, Frist 30 Tage)."""
    from klimacheck_web import sicherungen
    orte: dict[Path, list[Path]] = {}
    for p in dateien_z:
        orte.setdefault(sicherungen.ort(p), []).append(p)
    return [str(sicherungen.sichern(gruppe, "liebig-neuaufbau")) for gruppe in orte.values()]


def zugang_schreiben(p: Path, d: dict) -> None:
    modus = stat.S_IMODE(p.stat().st_mode)
    with tempfile.NamedTemporaryFile(dir=p.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            os.fchmod(f.fileno(), modus)
            f.write(json.dumps(d, ensure_ascii=False, indent=2).encode() + b"\n")
            f.flush()
            os.fsync(f.fileno())
            f.close()
            tmp.replace(p)
        finally:
            tmp.unlink(missing_ok=True)


def ausfuehren(daten: Path, csv_pfad: Path, zugangsdateien: list[Path], plan: Path, freigabe: str) -> dict:
    vorlage = lies(plan / "plan.json")
    voraussetzung(freigabe == vorlage["freigabe_sha256"], "Freigabe passt nicht zum Trockenlauf")
    projekte = daten / "projekte"
    with tempfile.TemporaryDirectory(prefix=".palm-liebig-neuaufbau-", dir=projekte) as tmp:
        neu = planen(daten, csv_pfad, zugangsdateien, Path(tmp), vorlage["kopf"]["erstellt"])
        voraussetzung(neu["freigabe_sha256"] == freigabe, "Löschliste weicht vom freigegebenen Trockenlauf ab")
        skizze = Path(tmp) / IST / SKIZZE
        for name, h in vorlage["loeschliste"]["skizze_sha256"].items():
            voraussetzung(sha(skizze / name) == sha(plan / "veraenderungsskizze" / name) == h,
                          f"Veränderungsskizze nicht bytegleich: {name}")
        ist = projekte / IST
        for rel, h in neu["loeschliste"]["ist_dateien_ersetzt_oder_entfernt"].items():
            voraussetzung(sha(ist / rel) == h, f"Projekt verändert: {rel}")
        geaendert = [zugang_vorbereiten(e) for e in neu["loeschliste"]["zugangsdateien"]]   # alles prüfen, nichts schreiben
        jetzt = datetime.now(timezone.utc)
        sicherung = sichern_tar(daten, sicherungsordner(daten, jetzt), skizze, neu["loeschliste"])
        zugang = zugaenge_sichern([p for p, _ in geaendert])
        for p, d in geaendert:
            zugang_schreiben(p, d)
        alt = projekte / f".{IST}.alt-{jetzt.strftime('%Y%m%dT%H%M%SZ')}"
        ist.rename(alt)
        (Path(tmp) / IST).rename(ist)
        shutil.rmtree(alt)
        for pid in QUELLPROJEKTE:
            shutil.rmtree(projekte / pid)
    return {"sicherung": sicherung, "zugangssicherungen": zugang, "projekt": str(ist)}


def bericht_kurz(plan: dict) -> str:
    l = plan["loeschliste"]
    z = [f"Freigabe-SHA-256 der Löschliste: {plan['freigabe_sha256']}",
         f"Ergebnis SHA-256: {plan['kopf']['ergebnis_gesamt_sha256']}",
         f"IST-Dateien ersetzt/entfernt: {len(l['ist_dateien_ersetzt_oder_entfernt'])}, behalten: "
         f"{len(l['ist_dateien_behalten'])}",
         *(f"Projekt entfernen {k}: {len(v)} Dateien" for k, v in l["projekte_entfernen"].items()),
         *(f"Zugangsdatei {e['datei']}: {len(e['entfernen'])} Einträge entfernen" for e in l["zugangsdateien"])]
    return "\n".join(z)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--daten", type=Path, required=True)
    ap.add_argument("--csv", type=Path, required=True)
    ap.add_argument("--zugangsdatei", type=Path, action="append", default=[])
    ap.add_argument("--plan", type=Path, required=True, help="Ausgabeordner des Trockenlaufs (neu) bzw. dessen Ordner")
    ap.add_argument("--ausfuehren", action="store_true")
    ap.add_argument("--freigabe")
    a = ap.parse_args(argv)
    try:
        if a.ausfuehren:
            voraussetzung(bool(a.freigabe), "--ausfuehren verlangt --freigabe SHA256")
            print(json.dumps(ausfuehren(a.daten, a.csv, a.zugangsdatei, a.plan, a.freigabe), ensure_ascii=False,
                             indent=2))
            return 0
        voraussetzung(not a.plan.exists(), f"--plan muss ein neuer Ordner sein: {a.plan}")
        a.plan.mkdir(parents=True)
        erstellt = datetime.now(timezone.utc).isoformat(timespec="seconds")
        plan = planen(a.daten, a.csv, a.zugangsdatei, a.plan / "arbeit", erstellt)
        shutil.copytree(a.plan / "arbeit" / IST / SKIZZE, a.plan / "veraenderungsskizze")
        (a.plan / "plan.json").write_bytes(json_bytes({k: plan[k] for k in ("loeschliste", "freigabe_sha256", "kopf",
                                                                            "static", "hecken", "varianten",
                                                                            "zuordnung", "beet")}))
        (a.plan / "loeschliste.json").write_bytes(json_bytes(plan["loeschliste"]))
        print(bericht_kurz(plan))
        return 0
    except (Abbruch, Meldung, OSError, KeyError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
