"""Herkunft der Paketmaterialien ohne ENVI-met (creu 26.12.2026).

Grundsatz: Nur die KAM-Pakete (Paketname beginnt mit ``KAM_``: KAM_Liebigstrasse, KAM_Steinmuehle) behalten die
Herkunft ihres Vorläufermodells. Alle anderen Pakete zeigen sie ohne ENVI-met und ohne dessen Kennungen. Die
Herkunft eines Satzes nennt dann nur PALM-Klasse, Literaturquelle oder eine Festlegung, die das Paket selbst nennt
(Freigabe, Projektannahme mit Entscheidung). Fehlt eine Quelle, steht „Quelle nicht angegeben“; KlimaCheck legt
nichts selbst fest (creu 26.12.2026).

Eine Funktion für alle Ansichten (Werte an der Zelle, Materialeditor, Gebäudeauswahl, Baumangaben,
Berichte, Laufmappe, Exporte und API): :func:`anzeige`. Die gespeicherte Literaturherkunft und Quellen
je Parameter bleiben erhalten. Die Anzeige leitet keine Quellen aus einer alten Modellkennung oder
bloßer Wertgleichheit ab. Numerische Parameter und eigene Materialkennungen werden nicht verändert.
Die frühere doppelte Zuordnungsliste ist entfernt; Materialwerte und Belege stehen in der
Materialdatenbank und in den gespeicherten Paketständen, nicht in diesem Anzeigemodul.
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

# Bereits festgelegte Paketquelle für den historischen PALM-Liebig-Stand.
PAKETQUELLEN = {"Palm_Liebig IST": PAKETQUELLE}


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


def _herkunft_text(text, bereich: str) -> str:
    """Vorhandene Quellen anzeigen, verbliebene Altverweise ausblenden; keine Quellen zuordnen."""
    if not text:
        return OHNE_QUELLE
    if bereich != "boden" and not enthaelt_alt(text):
        return text
    teile = []
    for t in text.split("·"):
        t = t.strip()
        if bereich == "boden":
            t = _bodenteil(t)
        elif enthaelt_alt(t):
            t = None
        if t:
            teile.append(t)
    return " · ".join(teile) or OHNE_QUELLE


def material_bereinigt(eintrag: dict, bereich: str) -> dict:
    """Kopie eines Boden- (``bereich`` "boden") oder Gebäudesatzes ohne ENVI-met; Zahlen unverändert."""
    if not isinstance(eintrag, dict):
        return eintrag
    d = copy.deepcopy(eintrag)
    d["herkunft"] = _herkunft_text(eintrag.get("herkunft"), bereich)
    for k in _SCHLUESSEL_ALT:
        d.pop(k, None)
    for s in d.get("schichten") or []:
        if isinstance(s, dict) and enthaelt_alt(s.get("material")):
            s.pop("material")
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
