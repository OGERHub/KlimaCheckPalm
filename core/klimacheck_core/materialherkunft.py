"""Herkunft der Paketmaterialien ohne ENVI-met (creu 26.12.2026).

Grundsatz: Nur die KAM-Pakete (Paketname beginnt mit ``KAM_``: KAM_Liebigstrasse, KAM_Steinmuehle) behalten die
Herkunft ihres Vorläufermodells. Alle anderen Pakete zeigen sie ohne ENVI-met und ohne dessen Kennungen. Die
Herkunft eines Satzes nennt dann nur PALM-Klasse, Literaturquelle oder eine Festlegung, die das Paket selbst nennt
(Freigabe, Projektannahme mit Entscheidung). Fehlt eine Quelle, steht „Quelle nicht angegeben“; KlimaCheck legt
nichts selbst fest (creu 26.12.2026).

Eine Funktion für alle Ansichten (Werte an der Zelle, Materialeditor, Gebäudeauswahl, Baumangaben, Berichte,
Laufmappe, Exporte, API): :func:`anzeige`. Dieselben Regeln schreibt ``scripts/paket_envimet_bereinigen.py`` in die
Pakete. Zahlenwerte ändern sich nie; geändert werden nur Texte, die Kennung einer Schicht und die Zusatzangaben
``emissivity_envimet``, ``fenster_envimet`` und ``quellkennung``, die kein Code liest.

Quellen: Einträge der Materialdatenbank (core/klimacheck_core/materialdatenbank.json, Regeln in
docs/materialdatenbank.md, „Regeln für Materialwerte“): Wärmewerte der Schichten aus den Einträgen ``material:*``;
Albedo und Emissivität von Belägen und Außenmaterialien nach Kotthaus et al. 2014, Tab. C.1, und PALM-Klassen). Eine Quelle gilt nur, wenn die Werte des Satzes gleich den Werten
der Tabelle sind; sonst „Quelle nicht angegeben“ (Quellen nicht raten). Die neue Kennung einer Schicht ist der
Materialname der Wärmetabelle in Kleinschreibung.
"""
from __future__ import annotations

import copy
import re

KAM_PRAEFIX = "KAM_"
OHNE_QUELLE = "Quelle nicht angegeben"
PAKETQUELLE = "eigenes PALM-Modell, überarbeitet 2026"

_ENVIMET = re.compile(r"envi[-_ ]?met|\.inx\b|\.edb\b|\.simx\b", re.I)
_KENNUNG = re.compile(r"\b(?:PROFILE|WALL|PLANT3D|PLANT|MATERIAL|SOIL|GREENING)/[0-9A-Za-z]{6}\b|\b0[0-9A-Z]{5}\b")
_SCHLUESSEL_ALT = ("emissivity_envimet", "fenster_envimet")

# PALM soil_type 1–6 (materialdatenbank.json palm:soil_pars:<n>, Namen coarse … organic)
BODENKLASSE = {1: "grob", 2: "mittel", 3: "mittelfein", 4: "fein", 5: "sehr fein", 6: "organisch"}

_KOTTHAUS = "Kotthaus et al. 2014, Tab. C.1"
_METALL = "PALM-Klasse metal (Oke 1987; Mandanici et al. 2016), nicht gemessen"
_DACH_HELL = "PALM-Klasse roof bright, nicht gemessen; ε PALM-Dach (building_type 5)"
# Wärmewerte (Material, λ, ρ, c, Quelle) wie in den Einträgen material:* der Materialdatenbank;
# Albedo und Emissivität aus der Tabelle der Außenmaterialien.
# alte Kennung -> (neue Kennung, Name, λ W/(m·K), ρc J/(m³·K), Quelle der Wärmewerte, (Albedo, ε, Quelle) oder None)
SCHICHTMATERIAL = {
    "–": ("ziegel", "gebrannter Ziegel", 0.398, 1612 * 840, "Johra 2021, Messung Aalborg; c IEA Annex 14",
               (0.33, 0.94, _KOTTHAUS + ", Proben B004/B011/B013 (Ziegelton rot)")),
    "–": ("vollziegel", "Vollziegel", 1.1, 2100 * 840, "Johra 2021, IEA Annex 14", None),
    "–": ("porenbeton", "Porenbeton", 0.21, 600 * 1000, "Johra 2021, CSTB RT 2012", None),
    "–": ("faserzement", "Faserzement", 0.45, 1800 * 933, "SEAI; c aus AccuRate-ρc 1,68",
               (0.30, 0.93, _DACH_HELL)),
    "–": ("glas", "Glas", 1.0, 2500 * 750, "Johra 2021, ISO 12524", None),
    "–": ("plexiglas", "Plexiglas", 0.18, 1180 * 1500, "Johra 2021, ISO 12524", None),
    "–": ("steinwolle", "Dämmung (Steinwolle)", 0.036, 140 * 840, "Johra 2021, IEA Annex 14", None),
    "–": ("pvc", "PVC", 0.19, 1200 * 1470, "Johra 2021, IEA Annex 14", (0.43, 0.93, _KOTTHAUS + ", Probe V002")),
    "–": ("tondachziegel", "Tondachziegel", 1.0, 2000 * 840, "SEAI; c IEA Annex 14",
               (0.20, 0.94, _KOTTHAUS + ", Proben R001/R004/R010/R012/R013 (Keramik rot)")),
    "–": ("tondachziegel", "Tondachziegel", 1.0, 2000 * 840, "SEAI; c IEA Annex 14",
               (0.16, 0.92, _KOTTHAUS + ", Probe R007")),
    "–": ("schiefer", "Schiefer", 2.2, 2400 * 1000, "Johra 2021, ISO 12524",
               (0.12, 0.92, _KOTTHAUS + ", Proben L001u/L001d")),
    "–": ("stahl", "Stahl", 45.0, 7800 * 480, "Johra 2021, IEA Annex 14", (0.15, 0.70, _METALL)),
    "–": ("stahl", "Stahl", 45.0, 7800 * 480, "Johra 2021, IEA Annex 14", (0.15, 0.70, _METALL)),
    "–": ("stahl", "Stahl", 45.0, 7800 * 480, "Johra 2021, IEA Annex 14", (0.15, 0.70, _METALL)),
    "–": ("stahl", "Stahl", 45.0, 7800 * 480, "Johra 2021, IEA Annex 14",
               (0.12, 0.94, _KOTTHAUS + ", Probe Z005")),
    "–": ("bitumen-dichtbahn", "Bitumen-Dichtbahn", 0.23, 1100 * 1000, "ubakus, ISO 10456",
               (0.07, 0.93, _KOTTHAUS + ", Probe A007")),
    "–": ("bitumen-dichtbahn", "Bitumen-Dichtbahn", 0.23, 1100 * 1000, "ubakus, ISO 10456",
               (0.30, 0.93, _DACH_HELL)),
    "–": ("bitumen-dichtbahn", "Bitumen-Dichtbahn", 0.23, 1100 * 1000, "ubakus, ISO 10456",
               (0.30, 0.93, _DACH_HELL)),
}
# Beläge und Böden (PROFILE): (Albedo, ε, Quelle beider, Quelle der Albedo, Quelle der ε); None: kein Wert.
# Werte und Belege wie in der Materialdatenbank (Rangfolge: docs/materialdatenbank.md). Albedo und ε werden einzeln geprüft (creu 26.12.2026); nennt die
# Tabelle für beide eine gemeinsame Herkunft, gilt sie für jeden der zwei Werte.
_PFL = "PALM Pflastersteine (Oke 1987; Göttsche & Hulley 2012)"
_KIES = "PALM-Klasse Kies, Material nicht gemessen"
_OFFEN = "PALM vegetation_type 1"


def _o(a, e, quelle, qa=None, qe=None):
    return (a, e, quelle, qa or quelle, qe or quelle)


PROFILOPTIK = {
    "–": _o(0.08, 0.95, "PALM Asphalt (Masson et al. 2002; Oke 1987)"),
    "–": _o(0.25, 0.93, _PFL), "–": _o(0.25, 0.93, _PFL), "–": _o(0.25, 0.93, _PFL),
    "–": _o(0.35, 0.90, "PALM Beton (Yaghoobian et al. 2009)"),
    "–": _o(0.42, 0.95, _KOTTHAUS + ", Probe C006 (Beton weiß)"),
    "–": _o(0.20, 0.90, "PALM Holz (Roberts et al. 2006; Oke 1987)"),
    "–": _o(0.40, 0.91, _KOTTHAUS + ", Proben G001–G005"),
    "–": _o(0.37, 0.92, _KOTTHAUS + ", Sandstein S001/S003/S005"),
    "–": _o(0.43, 0.96, _KOTTHAUS + ", Probe B014"),
    "–": _o(0.30, 0.95,
                 "PALM-Klasse sett (Albedo eigene Schätzung in PALM, nicht gemessen; ε Mandanici et al. 2016)",
                 "PALM-Klasse sett (Albedo eigene Schätzung in PALM, nicht gemessen)", "Mandanici et al. 2016"),
    "–": _o(0.12, 0.92, "PALM Kies (Masson et al. 2002; Göttsche & Hulley 2012)"),
    "–": _o(0.12, 0.92, _KIES), "–": _o(0.12, 0.92, _KIES), "–": _o(0.12, 0.92, _KIES),
    "–": _o(None, 0.94, _OFFEN), "–": _o(None, 0.94, _OFFEN), "–": _o(None, 0.94, _OFFEN),
}
# Albedo-Freigaben des Projektleiters vom 09.12.2026 (docs/palm/liebig-parameterabgleich-2026-12-09.md, Tabelle
# „Freigegebener Modellwert“); gilt, wenn das Paket die Freigabe nennt und der Wert gleich ist (creu 26.12.2026).
FREIGABE_ALBEDO = {"A1": 0.13, "A2": 0.12, "A3": 0.28, "A4": 0.30, "A5": 0.25, "A6": 0.42, "A7": 0.42, "A8": 0.25,
                   "A9": 0.40, "A10": 0.50, "PDF": 0.22}
_FREIGABE = re.compile(r"Liebig-Freigabe 09\.12\.2026 (A\d+|PDF)")
# LAI der Oberflächenvegetation nach Pocock et al. 2010, Tab. 3 (docs/materialdatenbank.md, Regel pocock_lai).
# Belegt ist nur die Klasse je alter Pflanzenkennung: Entscheidung Projektleiter 12.11.2026,
# <KC_DATEN>/archiv/envimet/gemeinsam/listen/pflanzen_zuordnung.csv, Parameter KC_Klasse (creu 26.12.2026).
# Eine Pflanzenhöhe ist nicht belegt und wird nicht angezeigt; ohne Klasse „Quelle nicht angegeben“.
LAI_KLASSE = {"–": "gras", "–": "gras", "–": "halbnatürlich", "–": "halbnatürlich",
              "–": "halbnatürlich"}
# Paketquelle statt der alten Modelldatei: nur palm_liebig_ist (creu 26.12.2026); sonst entfällt nur der Verweis.
PAKETQUELLEN = {"Palm_Liebig IST": PAKETQUELLE}
_NAMEN = {v[0]: v[1] for v in SCHICHTMATERIAL.values()}


def ist_kam(paketname) -> bool:
    """KAM-Paket (Vorläufermodell): Herkunft bleibt, wie sie im Paket steht."""
    return str(paketname or "").startswith(KAM_PRAEFIX)


def paketname_lesen(ordner) -> str | None:
    """Name aus paket.json eines Paketordners; None ohne lesbare Datei."""
    import json
    from pathlib import Path
    try:
        k = json.loads((Path(ordner) / "paket.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return k.get("name") if isinstance(k, dict) else None


def enthaelt_alt(text) -> bool:
    """Wächter: nennt der Text das Vorläufermodell, eine seiner Dateien oder eine alte Kennung?"""
    return isinstance(text, str) and bool(_ENVIMET.search(text) or _KENNUNG.search(text))


def neue_kennung(material):
    """Sprechende eigene Kennung einer Schicht; unbekannte Kennungen bleiben."""
    return SCHICHTMATERIAL[material][0] if material in SCHICHTMATERIAL else material


def _gleich(a, b, rel=1e-6) -> bool:
    return a is not None and b is not None and abs(float(a) - float(b)) <= rel * max(1.0, abs(float(b)))


def _eintrag(material):
    return SCHICHTMATERIAL.get(material)


def _zahl(x, stellen=3) -> str:
    return f"{x:.{stellen}f}".rstrip("0").rstrip(".").replace(".", ",")


def _bodenteil(t: str) -> str | None:
    """PALM-Unterbau in lesbarer Form (auch ohne alte Kennung im Text, creu 26.12.2026); Teile mit alter Kennung
    entfallen (None)."""
    m = re.fullmatch(r"PALM-Unterbau palm:soil_pars:(\d+) \(soil_type \d+\)", t)
    if m:
        n = int(m.group(1))
        return f"PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})"
    m = re.fullmatch(r"PALM-Unterbau palm:belagaufbau:(\d+) \(soil_type (\d+)\)", t)
    if m:
        n = int(m.group(2))
        return f"PALM-Belagaufbau Typ {m.group(1)}, PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})"
    return None if enthaelt_alt(t) else t


_TEILUNG = {_DACH_HELL: ("PALM-Klasse roof bright, nicht gemessen", "PALM-Dach (building_type 5)")}


def _optik5(t):
    """(Albedo, ε, Quelle beider, Quelle der Albedo, Quelle der ε) aus einem Tabelleneintrag."""
    if t is None or len(t) == 5:
        return t
    qa, qe = _TEILUNG.get(t[2], (t[2], t[2]))
    return (t[0], t[1], t[2], qa, qe)


def _optiktext(eintrag: dict, soll, offen, freigabe=None) -> list[str]:
    """Albedo und Emissivität einzeln (creu 26.12.2026): je Wert die Tabellenquelle bei gleichem Wert, für die Albedo
    sonst die Freigabe des Projektleiters bei gleichem Wert, sonst „Quelle nicht angegeben“. Haben beide dieselbe
    Herkunft aus derselben Tabellenzeile, ein Satz „Albedo und Emissivität“."""
    soll = _optik5(soll)
    quellen = {}
    for k in offen:
        i = 0 if k == "albedo" else 1
        if soll and soll[i] is not None and _gleich(eintrag.get(k), soll[i]):
            quellen[k] = ("tabelle", soll[3 + i])
        elif k == "albedo" and freigabe and _gleich(eintrag.get(k), FREIGABE_ALBEDO.get(freigabe)):
            quellen[k] = ("freigabe", f"Freigabe Projektleiter 09.12.2026 ({'PDF zusätzlich' if freigabe == 'PDF' else freigabe})")
        else:
            quellen[k] = ("ohne", OHNE_QUELLE)
    if len(quellen) == 2 and quellen["albedo"][0] == quellen["emissivity"][0] != "freigabe" and (
            quellen["albedo"][0] == "ohne" or (soll and quellen["albedo"][1] == soll[3] and quellen["emissivity"][1] == soll[4])):
        return [f"Albedo und Emissivität: {soll[2] if quellen['albedo'][0] == 'tabelle' else OHNE_QUELLE}"]
    return [f"{'Albedo' if k == 'albedo' else 'Emissivität'}: {q}" for k, (_, q) in quellen.items()]


def _laitext(eintrag: dict, text: str) -> str | None:
    """LAI der Oberflächenvegetation nach Pocock et al. 2010, Tab. 3, mit der Klasse je alter Pflanzenkennung
    (:data:`LAI_KLASSE`)."""
    lai = eintrag.get("lai")
    m = re.search(r"PLANT/([0-9A-Za-z]{6})", text)
    if lai is None or not m:
        return None
    klasse = LAI_KLASSE.get(m.group(1))
    if klasse is None:
        return f"LAI: {OHNE_QUELLE}"
    return f"LAI {_zahl(lai)}: Pocock et al. 2010, Tab. 3, Klasse {klasse} (Zuordnung Projektleiter 12.11.2026)"


def boden_herkunft(eintrag: dict) -> str:
    """Herkunft eines Bodensatzes ohne ENVI-met: Teile mit alter Kennung entfallen, der PALM-Unterbau wird als
    PALM-Klasse genannt, was das Paket sonst nennt (Freigaben, Projektannahmen, Katalog) bleibt. Albedo und
    Emissivität einzeln: Quelle der Flächentabelle bei gleichem Wert, für die Albedo sonst die Freigabe vom
    09.12.2026 bei gleichem Wert (der Freigabeteil des Textes wird dann zu „Albedo: Freigabe …“), sonst „Quelle
    nicht angegeben“, wenn der Text keine eigene Angabe hat. LAI nach Pocock et al. 2010."""
    text = eintrag.get("herkunft")
    if not text:
        return OHNE_QUELLE
    if not enthaelt_alt(text):                      # nur der Unterbau lesbar, sonst unverändert
        return " · ".join(_bodenteil(t.strip()) or t.strip() for t in text.split("·"))
    profil = re.search(r"PROFILE/([0-9A-Za-z]{6})", text)
    teile = [x for x in (_bodenteil(t.strip()) for t in text.split("·")) if x]
    if not any(t.startswith("PALM-") for t in teile) and eintrag.get("soil_type") is not None:
        n = int(eintrag["soil_type"])
        teile.append(f"PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})")
    soll = PROFILOPTIK.get(profil.group(1)) if profil else None
    belegt = eintrag.get("parameter_quellen") or {}                 # Quellen je Wert, die das Paket nennt
    offen = [k for k, n in (("albedo", "Albedo"), ("emissivity", "Emissivität"))
             if eintrag.get(k) is not None and k not in belegt and not any(n in t for t in teile)]
    fr = next((m.group(1) for t in teile if (m := _FREIGABE.fullmatch(t))), None)
    if offen:
        optik = _optiktext(eintrag, soll, offen, fr)
        if fr and any(t.startswith("Albedo: Freigabe") for t in optik):
            teile = [t for t in teile if not _FREIGABE.fullmatch(t)]
            teile = [optik.pop(next(i for i, t in enumerate(optik) if t.startswith("Albedo: Freigabe")))] + teile
        teile += optik
    if (lai := _laitext(eintrag, text)) and not any(t.startswith("LAI") for t in teile):
        teile.append(lai)
    return " · ".join(teile) or OHNE_QUELLE


def gebaeude_herkunft(eintrag: dict) -> str:
    """Herkunft eines Wand- oder Dachsatzes ohne ENVI-met: Quelle der Wärmewerte je Schichtmaterial und der Albedo
    und Emissivität der Außenschicht laut Tabelle, je Wert einzeln und nur bei gleichem Wert; Fenster nach PALM.
    Ganz Fenster (Anteil 1 mit PALM-Fenster): kein Satz zu Albedo und Emissivität, weil sie mit Wandanteil 0 nicht
    wirken (radiation_model_mod.f90 und urban_surface_mod.f90 gewichten mit frac; geprüft am statischen Treiber von
    palm_liebig_ist, creu 26.12.2026)."""
    text = eintrag.get("herkunft")
    if not enthaelt_alt(text):
        return text if text else OHNE_QUELLE
    schichten = eintrag.get("schichten") or []
    waerme, gesehen = [], set()
    for s in schichten:
        mat = s.get("material")
        if mat in gesehen:
            continue
        gesehen.add(mat)
        e = _eintrag(mat)
        if e and _gleich(s.get("lambda"), e[2]) and _gleich(s.get("rho_c"), e[3]):
            eintrag_text = f"{e[1]} nach {e[4]}"
        else:
            eintrag_text = f"{e[1] if e else _NAMEN.get(mat, 'Schicht')}: {OHNE_QUELLE}"
        if eintrag_text not in waerme:
            waerme.append(eintrag_text)
    teile = ["Wärmewerte: " + "; ".join(waerme)] if waerme else []
    f = eintrag.get("fenster")
    ganz_fenster = bool(f and float(f) >= 1.0 and eintrag.get("fenster_palm_vorgabe"))
    aussen = _eintrag(schichten[0].get("material")) if schichten else None
    offen = [k for k in ("albedo", "emissivity") if eintrag.get(k) is not None]
    if offen and not ganz_fenster:
        teile += _optiktext(eintrag, aussen[5] if aussen else None, offen)
    if f and eintrag.get("fenster_palm_vorgabe"):
        teile.append(f"Fenster {round(float(f) * 100):d} %: PALM-Fenster des building_type")
    return " · ".join(teile) or OHNE_QUELLE


def material_bereinigt(eintrag: dict, bereich: str) -> dict:
    """Kopie eines Boden- (``bereich`` "boden") oder Gebäudesatzes ohne ENVI-met; Zahlen unverändert."""
    if not isinstance(eintrag, dict):
        return eintrag
    d = copy.deepcopy(eintrag)
    d["herkunft"] = (gebaeude_herkunft if bereich == "gebaeude" else boden_herkunft)(eintrag)
    for k in _SCHLUESSEL_ALT:
        d.pop(k, None)
    for s in d.get("schichten") or []:
        if isinstance(s, dict) and "material" in s:
            s["material"] = neue_kennung(s["material"])
    if enthaelt_alt(d.get("name")):
        d["name"] = _KENNUNG.sub("", _ENVIMET.sub("", d["name"])).strip(" ,·/") or d.get("herkunft")
    return d


def materialien_bereinigt(materialien: dict | None) -> dict | None:
    if not isinstance(materialien, dict):
        return materialien
    return {**materialien, **{b: {c: material_bereinigt(m, b) for c, m in (materialien.get(b) or {}).items()}
                              for b in ("boden", "gebaeude") if isinstance(materialien.get(b), dict)}}


def pflanze_bereinigt(p: dict) -> dict:
    """Baumangabe ohne ENVI-met-Kennung (``quellobjekt.quellkennung``) und ohne alte Kennungen im Text."""
    if not isinstance(p, dict):
        return p
    d = copy.deepcopy(p)
    q = d.get("quellobjekt")
    if isinstance(q, dict):
        q.pop("quellkennung", None)
    if enthaelt_alt(d.get("herkunft")):
        d["herkunft"] = " · ".join(t.strip() for t in d["herkunft"].split("·") if not enthaelt_alt(t)) or OHNE_QUELLE
    return d


def kopf_bereinigt(kopf: dict, paketquelle: str | None = None) -> dict:
    """paket.json ohne ENVI-met. Mit ``paketquelle`` (nur palm_liebig_ist, :data:`PAKETQUELLEN`) heißt eine Quelle,
    die auf das Vorläufermodell oder seine Dateien verweist, so (ohne die Prüfsumme der alten Datei). Sonst kein neuer Quelltext: nur
    die Angaben mit Verweis auf die alte Modelldatei entfallen (creu 26.12.2026). Die Referenzdomäne nennt keine
    Modelldatei mehr."""
    d = copy.deepcopy(kopf)
    quellen = []
    for q in d.get("quellen") or []:
        if isinstance(q, dict) and any(enthaelt_alt(v) for v in q.values() if isinstance(v, str)):
            if paketquelle:
                q = {"inhalt": q.get("inhalt"), "quelle": paketquelle}
            else:
                alt = enthaelt_alt(q.get("quelle"))
                q = {k: v for k, v in q.items() if not (isinstance(v, str) and enthaelt_alt(v))
                     and not (alt and k == "sha256")}
            if q in quellen:
                continue
        quellen.append(q)
    if "quellen" in d:
        d["quellen"] = quellen
    if enthaelt_alt(d.get("quelle")):
        if paketquelle:
            d["quelle"] = paketquelle
        else:
            d.pop("quelle")
    r = d.get("referenzdomaene")
    if isinstance(r, dict) and enthaelt_alt(r.get("datei")):
        r.pop("datei")
        if paketquelle:
            r["quelle"] = paketquelle
    return d


# Englische Anzeige der Texte, die diese Datei bildet (creu 26.12.2026, Punkt 9). Übersetzt werden nur diese Teile
# eines Herkunftstextes; was das Paket selbst nennt (Freigabe- und Annahmetexte, Katalog), bleibt im Wortlaut.
BODENKLASSE_EN = {"grob": "coarse", "mittel": "medium", "mittelfein": "medium fine", "fein": "fine",
                  "sehr fein": "very fine", "organisch": "organic"}
_EN = [
    (OHNE_QUELLE, "source not given"), (PAKETQUELLE, "own PALM model, revised 2026"),
    ("Albedo und Emissivität:", "Albedo and emissivity:"), ("Emissivität:", "Emissivity:"),
    ("Wärmewerte:", "Thermal values:"), ("Freigabe Projektleiter", "approved by the project lead"),
    ("PDF zusätzlich", "PDF, additional"), ("PALM-Fenster des building_type", "PALM window of the building_type"),
    ("PALM-Belagaufbau Typ", "PALM pavement build-up type"), ("PALM-Bodenklasse", "PALM soil class"),
    ("PALM-Klasse sett (Albedo eigene Schätzung in PALM, nicht gemessen",
     "PALM class sett (albedo PALM's own estimate, not measured"),
    ("PALM-Klasse Kies, Material nicht gemessen", "PALM class gravel, material not measured"),
    ("PALM-Klasse", "PALM class"), (", nicht gemessen", ", not measured"), ("PALM-Dach", "PALM roof"),
    ("PALM Pflastersteine", "PALM paving stones"), ("PALM Beton", "PALM concrete"), ("PALM Holz", "PALM wood"),
    ("PALM Kies", "PALM gravel"), ("PALM Asphalt", "PALM asphalt"), ("Tab. C.1", "Table C.1"), ("Tab. 3", "Table 3"),
    ("Proben", "samples"), ("Probe", "sample"), ("Sandstein", "sandstone"), ("(Ziegelton rot)", "(red brick clay)"),
    ("(Keramik rot)", "(red ceramic)"), ("(Beton weiß)", "(white concrete)"), ("Messung Aalborg", "measurement Aalborg"),
    ("c aus AccuRate-ρc 1,68", "c from AccuRate ρc 1.68"), ("gebrannter Ziegel", "fired brick"),
    ("Vollziegel", "solid brick"), ("Porenbeton", "aerated concrete"), ("Faserzement", "fibre cement"),
    ("Plexiglas", "acrylic glass"), ("Glas", "glass"), ("Dämmung (Steinwolle)", "insulation (stone wool)"),
    ("Tondachziegel", "clay roof tile"), ("Schiefer", "slate"), ("Stahl", "steel"),
    ("Bitumen-Dichtbahn", "bitumen membrane"), ("Schicht:", "layer:"), (" nach ", " after "),
    ("Klasse halbnatürlich", "class semi-natural"), ("Klasse gras", "class grass"),
    ("Zuordnung Projektleiter", "assignment by the project lead"), ("Fenster ", "Window "),
]
_GEBILDET = ("Albedo und Emissivität:", "Albedo:", "Emissivität:", "Wärmewerte:", "PALM-Bodenklasse",
             "PALM-Belagaufbau", "Fenster ", "LAI", OHNE_QUELLE, PAKETQUELLE)


def _teil_en(t: str) -> str:
    if not t.startswith(_GEBILDET):
        return t
    for de, en in _EN:
        t = t.replace(de, en)
    t = re.sub(r"PALM soil class (\d+) \(([^)]+)\)", lambda m: f"PALM soil class {m.group(1)} "
               f"({BODENKLASSE_EN.get(m.group(2), m.group(2))})", t)
    if t.startswith("LAI"):
        t = re.sub(r"(\d),(\d)", r"\1.\2", t)
    return t


def uebersetzt(text, sprache: str | None):
    """Herkunftstext in der Sprache der Oberfläche: Deutsch unverändert, Englisch die gebildeten Teile."""
    if sprache != "en" or not isinstance(text, str):
        return text
    return " · ".join(_teil_en(t.strip()) for t in text.split("·"))


def _herkunft_en(o, sprache):
    """``herkunft`` (Sätze, Pflanzen) und ``quelle`` (Paketkopf) in der Sprache der Oberfläche."""
    if sprache != "en":
        return o
    if isinstance(o, list):
        return [_herkunft_en(x, sprache) for x in o]
    if not isinstance(o, dict):
        return o
    return {k: (uebersetzt(v, sprache) if k in ("herkunft", "quelle") and isinstance(v, str) else _herkunft_en(v, sprache))
            for k, v in o.items()}


def anzeige(art: str, wert, paketname, sprache: str | None = "de"):
    """Die eine Anzeigefunktion. ``art``: "materialien" (ganze materialien.json), "boden" oder "gebaeude" (ein
    Satz), "pflanze", "pflanzen" (Liste) oder "kopf" (paket.json). KAM-Pakete unverändert. ``sprache`` "en":
    gebildete Herkunftsteile auf Englisch (Pakete und Skript schreiben Deutsch)."""
    if ist_kam(paketname) or wert is None:
        return wert
    if art == "materialien":
        aus = materialien_bereinigt(wert)
    elif art in ("boden", "gebaeude"):
        aus = material_bereinigt(wert, art)
    elif art == "pflanze":
        aus = pflanze_bereinigt(wert)
    elif art == "pflanzen":
        aus = [pflanze_bereinigt(p) for p in wert]
    elif art == "kopf":
        aus = kopf_bereinigt(wert, PAKETQUELLEN.get(paketname))
    else:
        raise ValueError(f"materialherkunft.anzeige: unbekannte Art {art}")
    return _herkunft_en(aus, sprache)
