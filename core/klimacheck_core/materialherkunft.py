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

Quellen: docs/envimet-adapter.md, Abschnitt „Freie Quellen der Parameterliste“ (Wärmewerte der Schichten: Tabelle
und Zeile „Unverändert und bestätigt“; Albedo und Emissivität von Belägen und Außenmaterialien: Tabelle nach
Kotthaus et al. 2014, Tab. C.1, und PALM-Klassen). Eine Quelle gilt nur, wenn die Werte des Satzes gleich den Werten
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
# docs/envimet-adapter.md, Wärmetabelle (Material, λ, ρ, c, Quelle) und Zeile „Unverändert und bestätigt“;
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
# Beläge und Böden (PROFILE): Albedo, ε (None: kein Wert), Quelle; Tabelle der Flächen in docs/envimet-adapter.md
_PFL = "PALM Pflastersteine (Oke 1987; Göttsche & Hulley 2012)"
_KIES = "PALM-Klasse Kies, Material nicht gemessen"
_OFFEN = "PALM vegetation_type 1"
PROFILOPTIK = {
    "–": (0.08, 0.95, "PALM Asphalt (Masson et al. 2002; Oke 1987)"),
    "–": (0.25, 0.93, _PFL), "–": (0.25, 0.93, _PFL), "–": (0.25, 0.93, _PFL),
    "–": (0.35, 0.90, "PALM Beton (Yaghoobian et al. 2009)"),
    "–": (0.42, 0.95, _KOTTHAUS + ", Probe C006 (Beton weiß)"),
    "–": (0.20, 0.90, "PALM Holz (Roberts et al. 2006; Oke 1987)"),
    "–": (0.40, 0.91, _KOTTHAUS + ", Proben G001–G005"),
    "–": (0.37, 0.92, _KOTTHAUS + ", Sandstein S001/S003/S005"),
    "–": (0.43, 0.96, _KOTTHAUS + ", Probe B014"),
    "–": (0.30, 0.95,
               "PALM-Klasse sett (Albedo eigene Schätzung in PALM, nicht gemessen; ε Mandanici et al. 2016)"),
    "–": (0.12, 0.92, "PALM Kies (Masson et al. 2002; Göttsche & Hulley 2012)"),
    "–": (0.12, 0.92, _KIES), "–": (0.12, 0.92, _KIES), "–": (0.12, 0.92, _KIES),
    "–": (None, 0.94, _OFFEN), "–": (None, 0.94, _OFFEN), "–": (None, 0.94, _OFFEN),
}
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


def _bodenteil(t: str) -> str | None:
    m = re.fullmatch(r"PALM-Unterbau palm:soil_pars:(\d+) \(soil_type \d+\)", t)
    if m:
        n = int(m.group(1))
        return f"PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})"
    m = re.fullmatch(r"PALM-Unterbau palm:belagaufbau:(\d+) \(soil_type (\d+)\)", t)
    if m:
        n = int(m.group(2))
        return f"PALM-Belagaufbau Typ {m.group(1)}, PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})"
    return None if enthaelt_alt(t) else t


def _optik_gleich(eintrag: dict, soll) -> bool:
    return all((eintrag.get(k) is None) if w is None else _gleich(eintrag.get(k), w)
               for k, w in (("albedo", soll[0]), ("emissivity", soll[1])))


def boden_herkunft(eintrag: dict) -> str:
    """Herkunft eines Bodensatzes ohne ENVI-met: Teile mit alter Kennung entfallen, der PALM-Unterbau wird als
    PALM-Klasse genannt, was das Paket sonst nennt (Freigaben, Projektannahmen, Katalog) bleibt. Albedo und
    Emissivität: Quelle der Flächentabelle bei gleichen Werten, sonst „Quelle nicht angegeben“, wenn der Text keine
    eigene Angabe zur Albedo hat."""
    text = eintrag.get("herkunft")
    if not enthaelt_alt(text):
        return text if text else OHNE_QUELLE
    profil = re.search(r"PROFILE/([0-9A-Za-z]{6})", text)
    teile = [x for x in (_bodenteil(t.strip()) for t in text.split("·")) if x]
    if not any(t.startswith("PALM-") for t in teile) and eintrag.get("soil_type") is not None:
        n = int(eintrag["soil_type"])
        teile.append(f"PALM-Bodenklasse {n} ({BODENKLASSE.get(n, '?')})")
    soll = PROFILOPTIK.get(profil.group(1)) if profil else None
    belegt = eintrag.get("parameter_quellen") or {}                 # Quellen je Wert, die das Paket nennt
    offen = [n for k, n in (("albedo", "Albedo"), ("emissivity", "Emissivität"))
             if eintrag.get(k) is not None and k not in belegt and not any(n in t for t in teile)]
    if offen:
        quelle = soll[2] if soll and _optik_gleich(eintrag, soll) else OHNE_QUELLE
        teile.append(f"{' und '.join(offen)}: {quelle}")
    return " · ".join(teile) or OHNE_QUELLE


def gebaeude_herkunft(eintrag: dict) -> str:
    """Herkunft eines Wand- oder Dachsatzes ohne ENVI-met: Quelle der Wärmewerte je Schichtmaterial und der Albedo
    und Emissivität der Außenschicht laut Tabelle, nur bei gleichen Werten; Fenster nach PALM."""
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
    aussen = _eintrag(schichten[0].get("material")) if schichten else None
    optik = aussen[5] if aussen else None
    if optik and _optik_gleich(eintrag, optik):
        teile.append(f"Albedo und Emissivität: {optik[2]}")
    elif eintrag.get("albedo") is not None or eintrag.get("emissivity") is not None:
        teile.append(f"Albedo und Emissivität: {OHNE_QUELLE}")
    f = eintrag.get("fenster")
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


def kopf_bereinigt(kopf: dict) -> dict:
    """paket.json ohne ENVI-met: eine Quelle, die ENVI-met oder seine Dateien nennt, heißt „eigenes PALM-Modell,
    überarbeitet 2026“ (ohne die Prüfsumme der alten Datei); die Referenzdomäne nennt keine Modelldatei mehr."""
    d = copy.deepcopy(kopf)
    quellen = []
    for q in d.get("quellen") or []:
        if isinstance(q, dict) and any(enthaelt_alt(v) for v in q.values() if isinstance(v, str)):
            q = {"inhalt": q.get("inhalt"), "quelle": PAKETQUELLE}
            if q in quellen:
                continue
        quellen.append(q)
    if "quellen" in d:
        d["quellen"] = quellen
    if enthaelt_alt(d.get("quelle")):
        d["quelle"] = PAKETQUELLE
    r = d.get("referenzdomaene")
    if isinstance(r, dict) and enthaelt_alt(r.get("datei")):
        r.pop("datei")
        r["quelle"] = PAKETQUELLE
    return d


def anzeige(art: str, wert, paketname):
    """Die eine Anzeigefunktion. ``art``: "materialien" (ganze materialien.json), "boden" oder "gebaeude" (ein
    Satz), "pflanze", "pflanzen" (Liste) oder "kopf" (paket.json). KAM-Pakete unverändert."""
    if ist_kam(paketname) or wert is None:
        return wert
    if art == "materialien":
        return materialien_bereinigt(wert)
    if art in ("boden", "gebaeude"):
        return material_bereinigt(wert, art)
    if art == "pflanze":
        return pflanze_bereinigt(wert)
    if art == "pflanzen":
        return [pflanze_bereinigt(p) for p in wert]
    if art == "kopf":
        return kopf_bereinigt(wert)
    raise ValueError(f"materialherkunft.anzeige: unbekannte Art {art}")
