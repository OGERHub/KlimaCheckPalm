"""Reine Laufmetadaten: keine Rechenparameter und keine Änderungen an Bestandsfällen."""
from __future__ import annotations

import re


def _text(wert, feld):
    if not isinstance(wert, str) or not 1 <= len(wert.strip()) <= 80:
        raise ValueError(f"{feld}: 1–80 Zeichen erforderlich")
    if re.search(r"[\x00-\x1f\x7f<>]", wert):
        raise ValueError(f"{feld}: keine Steuerzeichen oder HTML")
    return " ".join(wert.strip().split())


def pruefen(zweck=None, tags=None):
    """Freie Kategorien zulassen, Umfang begrenzen; None bedeutet automatisch."""
    zweck = None if zweck is None else _text(zweck, "Zweck")
    if tags is not None:
        if not isinstance(tags, list) or len(tags) > 20:
            raise ValueError("Tags: Liste mit höchstens 20 Einträgen")
        tags = list(dict.fromkeys(_text(t, "Tag").casefold() for t in tags))
    return zweck, tags


def erstellen(domain, *, zweck=None, tags=None, szenario=None, ensemble=0, typen=()):
    zweck, tags = pruefen(zweck, tags)
    automatisch = {"zweck": zweck is None, "tags": tags is None}
    if zweck is None:
        zweck = "Streuungsanalyse" if ensemble else "Maßnahmenvergleich" if szenario and szenario != "ist" else "Bezugsfall"
    if tags is None:
        namen = {"baum": "bäume", "palm_baum": "bäume", "belag": "beläge",
                 "dachgruen": "dachbegrünung", "fassadengruen": "fassadenbegrünung"}
        tags = list(dict.fromkeys(namen.get(t, t) for t in typen))
        if ensemble:
            tags.append("les-streuung")
        if not tags:
            tags = ["istzustand" if szenario == "ist" else "prüffall"]
        _, tags = pruefen(tags=tags)
    return {"version": 1, "domain": domain, "zweck": zweck, "tags": tags,
            "quelle": "hinterlegt", "automatisch": automatisch}


def lesen(d):
    """Eingefrorene Kennzeichnung prüfen, ohne sie neu zu klassifizieren."""
    if not isinstance(d, dict) or d.get("version") != 1 or not isinstance(d.get("domain"), str):
        raise ValueError("Ungültige Laufkennzeichnung")
    if d.get("zweck") is None or d.get("tags") is None:
        raise ValueError("Laufkennzeichnung ohne Zweck oder Tags")
    zweck, tags = pruefen(d["zweck"], d["tags"])
    return {**d, "zweck": zweck, "tags": tags, "quelle": "hinterlegt"}
