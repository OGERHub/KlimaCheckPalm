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
# Risiko der Pufferkarten (Auftrag „Pufferwahl“ Punkt 3, creu 25.12.2026): die schmalste Seite der gerechneten
# Modelldomain liegt unter 1 h_max; eine Verkleinerung durch die FFT-Anpassung um bis zu 0,1 h_max unter einen
# gewünschten Puffer von mindestens 1 h_max zählt nicht. Wählbar ohne Sperre.
RISIKO_TOLERANZ_HAUSHOEHEN = 0.1
# Dauer des Zeitfensters als Spanne (creu 25.12.2026): Zeitschritt 0,22 bis 0,28 s bei 1 m Gitter (R1 bis R7,
# Liebig); nur für 1 m Zelle und dz 1 m, sonst keine Dauerschätzung. Schätzung, keine Messung.
ZEITSCHRITT_1M_S = (0.22, 0.28)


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


def umgebung_m(kopf: dict) -> dict:
    """Umgebung, die das Paket je Seite um das Untersuchungsgebiet enthält, in m (Prüfbericht C10, creu 25.12.2026):
    aus dynamik_ausdehnung [z0, z1, s0, s1] und der Paketgröße, wie fall_bauen.paket_laden den Ring schneidet (Zeile 0
    ist Nord). Ohne dynamik_ausdehnung ist das ganze Paket Untersuchungsgebiet: 0 auf allen Seiten."""
    zelle = float(kopf["zelle_m"])
    if "dynamik_ausdehnung" not in kopf:
        return {s: 0.0 for s in ("west", "sued", "ost", "nord")}
    z0, z1, s0, s1 = kopf["dynamik_ausdehnung"]
    ny, nx = int(kopf["zeilen"]), int(kopf["spalten"])
    return {"west": round(s0 * zelle, 3), "sued": round((ny - z1) * zelle, 3), "ost": round((nx - s1) * zelle, 3),
            "nord": round(z0 * zelle, 3)}


def szene_hmax(paket: str | Path, kontext_m: float = 0.0, massnahmen: list | None = None,
               dz: float | None = None) -> float:
    """h_max der gebauten Szene wie fall_bauen (paket_laden, dann szenario.anwenden, h_max): Ausschnitt nach
    dynamik_ausdehnung mit dem Umgebungsring kontext_m, Maßnahmen des Szenarios. Die Verfeinerung ändert keine Höhe."""
    from .domain import ausschneiden, h_max
    from .standort import lade_katalog, lade_paket
    s = lade_paket(str(paket))
    kopf = json.loads((Path(paket) / "paket.json").read_text(encoding="utf-8"))
    if "dynamik_ausdehnung" in kopf:
        z0, z1, s0, s1 = kopf["dynamik_ausdehnung"]
        k = int(round(kontext_m / s.zelle))
        ny, nx = s.form
        s = ausschneiden(s, max(0, z0 - k), min(ny, z1 + k), max(0, s0 - k), min(nx, s1 + k))
    if massnahmen:
        from .szenario import anwenden
        s, _ = anwenden(s, massnahmen, lade_katalog())
    return h_max([s], dz=dz)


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


def risiko(seiten: dict, gewuenscht: dict, zelle: float, hm: float) -> bool:
    """Schmalste Seite der gerechneten Modelldomain unter 1 h_max, ohne FFT-Verkleinerungen bis 0,1 h_max unter einen
    gewünschten Puffer von mindestens 1 h_max (RISIKO_TOLERANZ_HAUSHOEHEN)."""
    if not hm:
        return False
    for k, v in seiten.items():
        h, h_wunsch = v["zellen"] * zelle / hm, gewuenscht[k] * zelle / hm
        if h < HAUSHOEHE_WARNUNG - 1e-9 and (h_wunsch < HAUSHOEHE_WARNUNG - 1e-9
                                             or h < HAUSHOEHE_WARNUNG - RISIKO_TOLERANZ_HAUSHOEHEN - 1e-9):
            return True
    return False


def dauer_spanne(schaetzung: dict | None, dauer_s: float | None, zelle: float, dz: float = 1.0) -> dict | None:
    """Geschätzte Rechendauer des Zeitfensters in Sekunden als Spanne: Zeit je Zeitschritt × Modelldauer /
    Zeitschritt (ZEITSCHRITT_1M_S); nur bei 1 m Zelle und dz 1 m, sonst None."""
    if not schaetzung or not dauer_s or abs(zelle - 1.0) > 1e-9 or abs(dz - 1.0) > 1e-9:
        return None
    s = schaetzung["s_je_zeitschritt"]
    return {"von_s": round(s * dauer_s / ZEITSCHRITT_1M_S[1]), "bis_s": round(s * dauer_s / ZEITSCHRITT_1M_S[0]),
            "zeitschritt_s": list(ZEITSCHRITT_1M_S), "modell_s": float(dauer_s), "schaetzung": True}


def _variante(form, zelle, gewuenscht, art, hm, nz, unten=None, dauer_s=None, dz=1.0) -> dict:
    from .rechenzeit import schaetzen
    zellen, achsen = fft_zellen(form, gewuenscht, art, unten)
    px, py = achsen["x"]["gerechnet"], achsen["y"]["gerechnet"]
    seiten = {k: {"zellen": zellen[k], "m": round(zellen[k] * zelle, 3),
                  "haushoehen": round(zellen[k] * zelle / hm, 3) if hm else None} for k in SEITEN}
    schmal = min(SEITEN, key=lambda k: zellen[k])
    schaetzung = schaetzen(px, py, nz)
    return {"anpassung": art, "unten": unten, "punkte": {"x": px, "y": py, "z": nz},
            "fft": {k: {"laenge": v["laenge"], "faktoren": v["faktoren"], "guenstig": v["guenstig"],
                        "abweichung": v["abweichung"]} for k, v in achsen.items()},
            "seiten": seiten, "zellen": px * py * nz, "schaetzung": schaetzung,
            "schmalste_seite": {"seite": schmal, **seiten[schmal]},
            "risiko": risiko(seiten, gewuenscht, zelle, hm),
            "dauer": dauer_spanne(schaetzung, dauer_s, zelle, dz),
            "warnung_unter_haushoehe": [k for k, v in seiten.items()
                                        if v["haushoehen"] is not None and v["haushoehen"] < HAUSHOEHE_WARNUNG],
            "hinweis_abweichung": [k for k, v in achsen.items() if abs(v["abweichung"]) > FFT_HINWEIS_ABWEICHUNG]}


def _ungueltig(art: str, fehler: ValueError) -> dict:
    """Variante, die der Fallbau ablehnen würde (Prüfbericht C2, creu 25.12.2026): einzeln mit Grund statt Abbruch der
    ganzen Vorschau. grund: puffer_unter_null oder keine_fft_laenge (domain.fft_zellen), sonst ungueltig."""
    t = str(fehler)
    grund = ("puffer_unter_null" if "unter 0 Zellen" in t else "keine_fft_laenge" if "FFT-Länge" in t
             else "ungueltig")
    return {"anpassung": art, "ungueltig": True, "grund": grund, "text": t}


def _variante_oder_grund(form, zelle, gewuenscht, art, hm, nz, dauer_s=None, dz=1.0) -> dict:
    try:
        return _variante(form, zelle, gewuenscht, art, hm, nz, dauer_s=dauer_s, dz=dz)
    except ValueError as f:
        return _ungueltig(art, f)


def vorschau(form: tuple[int, int], zelle: float, breite_m: dict, hm: float, nz: int, dauer_s: float | None = None,
             dz: float = 1.0, anpassung: str | None = None, fft_unten: dict | None = None) -> dict:
    """Drei Varianten und je Achse die nächsten FFT_UNTEN_MAX günstigen Größen unter „kleiner“; mit dauer_s (Modelldauer)
    je Variante die geschätzte Rechendauer als Spanne (dauer_spanne). „gewaehlt“: die Variante der Wahl anpassung
    (None = „kleiner“) mit den weiteren Schritten nach unten (Rezeptfeld fft_unten), wie der Fallbau sie rechnet."""
    gewuenscht = {k: int(round(breite_m[k] / zelle)) for k in SEITEN}
    varianten = {art: _variante_oder_grund(form, zelle, gewuenscht, art, hm, nz, dauer_s=dauer_s, dz=dz)
                 for art in FFT_ANPASSUNGEN}
    unten = {}
    for achse in ("x", "y"):
        unten[achse] = []
        for k in range(1, FFT_UNTEN_MAX + 1):
            try:
                v = _variante(form, zelle, gewuenscht, "kleiner", hm, nz, {achse: k}, dauer_s=dauer_s, dz=dz)
            except ValueError:                       # Puffer würde kleiner als null (auch: „kleiner“ selbst ungültig)
                break
            unten[achse].append({"schritt": k, "punkte": v["punkte"][achse], "fft": v["fft"][achse],
                                 "seiten": {s: v["seiten"][s] for s in ({"x": ("west", "ost"), "y": ("sued", "nord")}[achse])},
                                 "zellen": v["zellen"], "schaetzung": v["schaetzung"], "risiko": v["risiko"],
                                 "dauer": v["dauer"]})
    kleiner = None if varianten["kleiner"].get("ungueltig") else varianten["kleiner"]["punkte"]
    art = anpassung or "kleiner"
    unten_wahl = {a: int(k) for a, k in (fft_unten or {}).items() if k} if art == "kleiner" else {}
    gewaehlt = varianten[art]
    if unten_wahl and not gewaehlt.get("ungueltig"):
        try:
            gewaehlt = _variante(form, zelle, gewuenscht, art, hm, nz, unten_wahl, dauer_s=dauer_s, dz=dz)
        except ValueError:                           # Puffer würde kleiner als null: Fallbau lehnt ab, Vorschau ohne
            pass
    return {"gewaehlt": gewaehlt,"kern": {"zeilen": form[0], "spalten": form[1], "zelle_m": zelle}, "h_max_m": hm,
            "gewuenscht_zellen": gewuenscht, "gewuenscht_m": {k: round(breite_m[k], 3) for k in SEITEN},
            "varianten": varianten, "unten": unten,
            "groessen_unten": {a: fft_groessen_unten(kleiner[a]) for a in ("x", "y")} if kleiner else {"x": [], "y": []},
            "hinweis_abweichung_ueber": FFT_HINWEIS_ABWEICHUNG}


def kerne_eintragen(aus: dict, hoechstens: int | None) -> dict:
    """Je Variante „kerne“: Gebiet nx x ny und Kernzahl nach laufzeit.kerne_fuer_gebiet; ohne hoechstens nichts."""
    from .laufzeit import kerne_fuer_gebiet
    if hoechstens:
        for v in (aus["gewaehlt"], *aus["varianten"].values()):
            if not v.get("ungueltig"):
                v["kerne"] = {"nx": v["punkte"]["x"], "ny": v["punkte"]["y"],
                              "n": kerne_fuer_gebiet(v["punkte"]["x"], v["punkte"]["y"], hoechstens)}
    return aus


def fuer_paket(paket: str | Path, *, pufferart: str, faktor: float, hm: float, kontext_m: float = 0.0,
               verfeinerung: int = 1, palm: dict | None = None, prot: dict | None = None,
               rechnung: dict | None = None, ideal: tuple[float, float | None] | None = None,
               dauer_s: float | None = None, anpassung: str | None = None, unten: dict | None = None) -> dict:
    """Vorschau für ein Standortpaket: Kern, gewünschte Breiten (gleichmäßig oder nach Wind), nz wie im Fallbau;
    dauer_s: Modelldauer für die Dauerspanne (fallrezept.rechenfenster)."""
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
    aus = vorschau(k["form"], k["zelle"], breite, hm, nz, dauer_s=dauer_s, dz=float(gitterwerte.get("dz", 1.0)),
                   anpassung=anpassung, fft_unten=unten)
    aus.update(pufferart=pufferart, faktor=faktor, breiten_grund=grund)
    return aus
