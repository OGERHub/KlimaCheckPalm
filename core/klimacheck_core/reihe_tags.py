"""Tags einer Zeitreihe (Auftrag „Ein Formular“ Teil 3 A, creu 25.12.2026).

Frei wählbare Stichwörter je Reihe, Regeln wie bei den Lauf-Tags (laufkennzeichnung.pruefen: je Tag 1–80 Zeichen,
keine Steuerzeichen oder HTML, Kleinschreibung, doppelte entfallen, höchstens 20). Sie stehen in einer eigenen Datei
<name>_tags.json neben <name>_protokoll.json, nach dem Muster der Periodenmerker (perioden.py): Sperre auf den
Ordner, atomares Ersetzen, das Protokoll bleibt bytegleich. Tags ändern keine Rechenregel. Ändern nur die
Verwaltung; ein neuer Fall friert die Tags der Reihe in seinen Notizen ein (speicher.fall_vorbereiten).

Datei: {"version": 1, "tags": ["…", …], "geaendert_am": "<UTC>"}; ohne Tags gibt es keine Datei.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

from .meldungen import Meldung

VERSION = 1


def pfad(protokoll: Path) -> Path:
    p = Path(protokoll)
    return p.with_name(p.name.removesuffix("_protokoll.json") + "_tags.json")


def _fehlerhaft(datei: Path) -> Meldung:
    return Meldung("msg.series_tags.file_invalid", f"Tags {datei.name} nicht lesbar", file=datei.name,
                   nur_protokoll={"path": str(datei)})


def lesen(protokoll: Path) -> list[str]:
    """Tags der Reihe (leer ohne Datei); unlesbare oder falsch aufgebaute Datei: Meldung."""
    datei = pfad(protokoll)
    if not datei.exists():
        return []
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
        liste = d["tags"]
        ok = d.get("version") == VERSION and isinstance(liste, list) and all(isinstance(t, str) for t in liste)
    except (OSError, ValueError, KeyError, TypeError):
        raise _fehlerhaft(datei) from None
    if not ok:
        raise _fehlerhaft(datei)
    return list(liste)


def pruefen(tags) -> list[str]:
    """Text mit Komma oder Liste: Regeln der Lauf-Tags (laufkennzeichnung.pruefen); leer = keine Tags."""
    from .laufkennzeichnung import pruefen as lauf_pruefen
    if isinstance(tags, str):
        tags = tags.split(",")
    if not isinstance(tags, list):
        raise Meldung("msg.case_recipe.run_label_too_many_tags", "Tags: Liste mit höchstens 20 Einträgen", max_count=20)
    tags = [t.strip() if isinstance(t, str) else t for t in tags]
    tags = [t for t in tags if t != ""]
    return lauf_pruefen(tags=tags)[1] if tags else []


def setzen(protokoll: Path, tags, daten: Path | None = None) -> list[str]:
    """Tags unter exklusiver Sperre auf den Ordner der Reihe ersetzen (wie perioden._aendern); leer entfernt die
    Datei. Das Protokoll wird nur gelesen."""
    import fcntl
    neu = pruefen(tags)
    if daten is None:
        from . import ablage
        daten = ablage.wurzel()
    protokoll = Path(protokoll)
    ziel = pfad(protokoll).resolve()
    if not protokoll.resolve().is_relative_to(Path(daten).resolve()) or not ziel.is_relative_to(Path(daten).resolve()):
        raise Meldung("msg.forcing.series_path_outside_data",
                      "Messreihe oder HERKUNFT.md liegt (aufgelöst) außerhalb der Datenwurzel KC_DATEN",
                      nur_protokoll={"path": str(protokoll)})
    if not protokoll.is_file():
        raise Meldung("msg.forcing.series_not_found", "Messreihe nicht vorhanden (Protokoll aus antrieb_bauen.py)",
                      series=protokoll.name, nur_protokoll={"path": str(protokoll)})
    sperre = os.open(ziel.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        if not neu:
            ziel.unlink(missing_ok=True)
            return []
        fd, name = tempfile.mkstemp(dir=ziel.parent, prefix=f".{ziel.name}.", suffix=".neu")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps({"version": VERSION, "tags": neu,
                                    "geaendert_am": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")},
                                   ensure_ascii=False, indent=1) + "\n")
            os.replace(name, ziel)
        finally:
            Path(name).unlink(missing_ok=True)
        return neu
    finally:
        os.close(sperre)


def notiz(tags: list[str]) -> str:
    """Tags als Text für die Fallnotizen (fallrezept: Notizen sind Texte); Tags enthalten kein Komma."""
    return ", ".join(tags)


def aus_notiz(text) -> list[str]:
    return [t.strip() for t in text.split(",") if t.strip()] if isinstance(text, str) else []
