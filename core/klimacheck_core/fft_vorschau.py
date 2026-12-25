"""Vorschau der FFT-Anpassung ohne Fallbau (Nachtrag „LES schneller“, creu 25.12.2026, Punkt 1c).

Für „kleiner“, „groesser“ und „keine“ nebeneinander: Punkte je Achse, FFT-Länge (Punkte − 1) mit Primfaktoren, Puffer
je Seite in m und in Haushöhen (h_max), Zellen und die geschätzte Zeit je Zeitschritt (rechenzeit.schaetzen); dazu je
Achse die nächsten drei günstigen Größen unterhalb von „kleiner“ zum Auswählen (Rezeptfeld fft_unten).

Die Rechnung folgt dem Fallbau (validation/palm/les_tag/fall_bauen.py):
- Kern: Rastermaß aus paket.json (zeilen, spalten, zelle_m), mit dynamik_ausdehnung und dem Umgebungsring kontext_m
  wie fall_bauen.paket_laden, mal horizontal_refinement wie domain.horizontal_verfeinern.
- gewünschter Puffer: gleichmäßig N · h_max je Seite; nach Wind domain.puffer_stetig über die Stunden, die PALM als
  Randwert erhält (Reihenkopie wie fallrezept.reihenkopie, Richtung je Stunde im Modellrahmen). Zellen je Seite
  round(Breite / Zelle) wie fall_bauen.
- nz: domain.vertikales_gitter mit h_max, Gelände-Unterschied des Pakets und nz_vielfaches 8 wie fall_bauen.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from pathlib import Path

from .domain import (FFT_ANPASSUNGEN, FFT_HINWEIS_ABWEICHUNG, FFT_UNTEN_MAX, SEITEN, fft_groessen_unten, fft_zellen,
                     primfaktoren, puffer_stetig, vertikales_gitter)

NZ_VIELFACHES = 8                  # wie fall_bauen.VIELFACHES für nz (bleibt, creu 25.12.2026)
HAUSHOEHE_WARNUNG = 1.0            # unter 1 h_max Puffer je Seite: Warnung, keine Sperre


def kern_form(paket: str | Path, kontext_m: float = 0.0, verfeinerung: int = 1) -> dict:
    """Form (Zeilen, Spalten), Zellgröße und Drehung des Kerns wie fall_bauen.paket_laden ohne die Raster."""
    kopf = json.loads((Path(paket) / "paket.json").read_text(encoding="utf-8"))
    zelle = float(kopf["zelle_m"])
    ny, nx = int(kopf["zeilen"]), int(kopf["spalten"])
    if "dynamik_ausdehnung" in kopf:
        z0, z1, s0, s1 = kopf["dynamik_ausdehnung"]
        k = int(round(kontext_m / zelle))
        ny, nx = min(ny, z1 + k) - max(0, z0 - k), min(nx, s1 + k) - max(0, s0 - k)
    f = int(verfeinerung or 1)
    return {"form": (ny * f, nx * f), "zelle": zelle / f, "drehung_grad": float(kopf.get("drehung_grad") or 0.0)}


def relief(paket: str | Path) -> float:
    """Geländeunterschied im ganzen Paket (gelaende_m.tif), 0 ohne Gelände (nanmax − nanmin). Der Fallbau nimmt den
    Ausschnitt nach dynamik_ausdehnung; im Ausschnitt ist der Unterschied höchstens so groß, nz also höchstens so hoch.
    Nur für nz und die Zeitschätzung."""
    p = Path(paket) / "gelaende_m.tif"
    if not p.is_file():
        return 0.0
    import numpy as np
    import rasterio
    with rasterio.open(p) as r:
        a = r.read(1, masked=True).astype("f8").filled(np.nan)
    return float(np.nanmax(a) - np.nanmin(a)) if np.isfinite(a).any() else 0.0


def breiten_gleichmaessig(faktor: float, hm: float) -> dict:
    return {k: hm * faktor for k in SEITEN}


def breiten_wind(prot: dict, rechnung: dict, paket: str | Path, faktor: float, hm: float, drehung: float) -> dict | None:
    """Breiten je Seite nach dem Wind (domain.puffer_stetig) aus der Reihenkopie des Entwurfs; None bei Windstille
    (der Fallbau fällt dann auf den stufigen Puffer zurück)."""
    import math
    from .antrieb import rechenbeginn, richtung_modellrahmen
    from .fallrezept import reihenkopie
    from .standort import lage_aus_paket
    kopie, _wind_min, _herkunft = reihenkopie(prot, rechnung, paket=paket)
    lage = lage_aus_paket(paket)
    tag = datetime.fromisoformat(rechnung["tag"])
    von, bis, *_ = rechenbeginn(tag, "les", rechnung["von"], rechnung["bis"], rechnung.get("sonne_ab"),
                                rechnung["utc_versatz"], lage["breite"], lage["laenge"])
    beginn = tag + timedelta(hours=von - rechnung["utc_versatz"])
    stunden = {datetime.fromisoformat(h["utc"]).replace(tzinfo=None): h for h in kopie["stunden"]}
    werte = []
    for i in range(bis - von + 1):
        h = stunden.get((beginn + timedelta(hours=i)).replace(tzinfo=None))
        if h is None:
            continue
        r = h.get("richtung_fall", kopie.get("richtung"))
        r = None if r is None else float(richtung_modellrahmen([r], drehung)[0])
        werte.append((float(h.get("wind") or 0.0), None if r is None or not math.isfinite(r) else r))
    st = puffer_stetig(werte, faktor, hm)
    return None if st is None else st["breite_m"]


def _variante(form, zelle, gewuenscht, art, hm, nz, unten=None) -> dict:
    from .rechenzeit import schaetzen
    zellen, achsen = fft_zellen(form, gewuenscht, art, unten)
    px, py = achsen["x"]["gerechnet"], achsen["y"]["gerechnet"]
    seiten = {k: {"zellen": zellen[k], "m": round(zellen[k] * zelle, 3),
                  "haushoehen": round(zellen[k] * zelle / hm, 3) if hm else None} for k in SEITEN}
    return {"anpassung": art, "unten": unten, "punkte": {"x": px, "y": py, "z": nz},
            "fft": {k: {"laenge": v["laenge"], "faktoren": v["faktoren"], "guenstig": v["guenstig"],
                        "abweichung": v["abweichung"]} for k, v in achsen.items()},
            "seiten": seiten, "zellen": px * py * nz, "schaetzung": schaetzen(px, py, nz),
            "warnung_unter_haushoehe": [k for k, v in seiten.items()
                                        if v["haushoehen"] is not None and v["haushoehen"] < HAUSHOEHE_WARNUNG],
            "hinweis_abweichung": [k for k, v in achsen.items() if abs(v["abweichung"]) > FFT_HINWEIS_ABWEICHUNG]}


def vorschau(form: tuple[int, int], zelle: float, breite_m: dict, hm: float, nz: int) -> dict:
    """Drei Varianten und je Achse die nächsten FFT_UNTEN_MAX günstigen Größen unter „kleiner“."""
    gewuenscht = {k: int(round(breite_m[k] / zelle)) for k in SEITEN}
    varianten = {art: _variante(form, zelle, gewuenscht, art, hm, nz) for art in FFT_ANPASSUNGEN}
    unten = {}
    for achse in ("x", "y"):
        unten[achse] = []
        for k in range(1, FFT_UNTEN_MAX + 1):
            try:
                v = _variante(form, zelle, gewuenscht, "kleiner", hm, nz, {achse: k})
            except ValueError:                       # Puffer würde kleiner als null
                break
            unten[achse].append({"schritt": k, "punkte": v["punkte"][achse], "fft": v["fft"][achse],
                                 "seiten": {s: v["seiten"][s] for s in ({"x": ("west", "ost"), "y": ("sued", "nord")}[achse])},
                                 "zellen": v["zellen"], "schaetzung": v["schaetzung"]})
    kleiner = varianten["kleiner"]["punkte"]
    return {"kern": {"zeilen": form[0], "spalten": form[1], "zelle_m": zelle}, "h_max_m": hm,
            "gewuenscht_zellen": gewuenscht, "gewuenscht_m": {k: round(breite_m[k], 3) for k in SEITEN},
            "varianten": varianten, "unten": unten,
            "groessen_unten": {a: fft_groessen_unten(kleiner[a]) for a in ("x", "y")},
            "hinweis_abweichung_ueber": FFT_HINWEIS_ABWEICHUNG}


def fuer_paket(paket: str | Path, *, pufferart: str, faktor: float, hm: float, kontext_m: float = 0.0,
               verfeinerung: int = 1, palm: dict | None = None, prot: dict | None = None,
               rechnung: dict | None = None, ideal: tuple[float, float | None] | None = None) -> dict:
    """Vorschau für ein Standortpaket: Kern, gewünschte Breiten (gleichmäßig oder nach Wind), nz wie im Fallbau."""
    k = kern_form(paket, kontext_m, verfeinerung)
    palm = palm or {}
    from .palm_parameter import GITTER
    gitterwerte = {intern: palm[key] for key, intern in GITTER.items() if key in palm}
    if gitterwerte:
        gitterwerte["fein_puffer"] = max(gitterwerte.get("fein_puffer", 5), 3 * gitterwerte.get("dz", 1))
    nz = int(vertikales_gitter(hm, nz_vielfaches=NZ_VIELFACHES, relief=relief(paket), **gitterwerte)["nz"])
    grund = None
    if pufferart == "gleichmaessig":
        breite = breiten_gleichmaessig(faktor, hm)
    else:
        breite = None
        if prot is not None and rechnung is not None:
            breite = breiten_wind(prot, rechnung, paket, faktor, hm, k["drehung_grad"])
        elif ideal is not None:                   # Idealtag: ein Wind und eine Richtung wie fall_bauen
            wind, richtung = ideal
            r = None if richtung is None else (float(richtung) - k["drehung_grad"]) % 360.0
            st = puffer_stetig([(float(wind), r)], faktor, hm)
            breite = None if st is None else st["breite_m"]
        if breite is None:                        # ohne Reihe oder windstill: Stufenpuffer Lee 2 F auf allen Seiten
            breite, grund = {s: 2 * faktor * hm for s in SEITEN}, "windstill_oder_ohne_reihe"
    aus = vorschau(k["form"], k["zelle"], breite, hm, nz)
    aus.update(pufferart=pufferart, faktor=faktor, breiten_grund=grund)
    return aus
