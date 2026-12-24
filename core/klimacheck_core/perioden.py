"""Periodenmerker einer Gesamtreihe: benannte Zeiträume (DECISIONS W4, Block C, creu 24.12.2026).

Die Merker stehen in einer eigenen Datei <name>_perioden.json neben <name>_protokoll.json; das Protokoll bleibt
bytegleich, seine SHA-256 und damit Rezepte mit dieser Bodenquelle (fallrezept._bodenquellen) bleiben gültig. Ein
Merker erzeugt keine Fälle und ändert keine Rechenregel: Ein Fall bleibt ein Tag; im Kalender hebt der Merker die
Tage hervor und wählt den ersten. Anlegen und Löschen nur in der Verwaltung oder mit reihe_bauen.py periode.

Datei: {"version": 1, "perioden": [{"name", "von", "bis", "bemerkung", "angelegt_am"}, ...]}
"""
from __future__ import annotations

import datetime as dt
import json
import os
import tempfile
from pathlib import Path

from .meldungen import Meldung

VERSION = 1
NAME_MAX = 40
BEMERKUNG_MAX = 500
FELDER = ("name", "von", "bis", "bemerkung", "angelegt_am")


def pfad(protokoll: Path) -> Path:
    p = Path(protokoll)
    return p.with_name(p.name.removesuffix("_protokoll.json") + "_perioden.json")


def _fehlerhaft(datei: Path) -> Meldung:
    return Meldung("msg.series_period.file_invalid", f"Periodenmerker {datei.name} nicht lesbar", file=datei.name,
                   nur_protokoll={"path": str(datei)})


def lesen(protokoll: Path) -> list[dict]:
    """Merker der Reihe (leer ohne Datei); unlesbare oder falsch aufgebaute Datei: Meldung."""
    datei = pfad(protokoll)
    if not datei.exists():
        return []
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
        liste = d["perioden"]
        ok = (d.get("version") == VERSION and isinstance(liste, list)
              and all(isinstance(m, dict) and all(isinstance(m.get(k), str) for k in FELDER) for m in liste))
        for m in liste if ok else ():
            dt.date.fromisoformat(m["von"]), dt.date.fromisoformat(m["bis"])
    except (OSError, ValueError, KeyError, TypeError):
        raise _fehlerhaft(datei) from None
    if not ok:
        raise _fehlerhaft(datei)
    return [{k: m[k] for k in FELDER} for m in liste]


def _tag(wert, feld: str) -> dt.date:
    try:
        return dt.date.fromisoformat(wert)
    except (TypeError, ValueError):
        raise Meldung("msg.series_period.date_invalid", f"{feld}: Datum JJJJ-MM-TT", field=feld) from None


def pruefen(prot: dict, name, von, bis, bemerkung, vorhandene: list[dict]) -> dict:
    """Merker prüfen: nur Gesamtreihen, Name 1–40 Zeichen und je Reihe eindeutig, von ≤ bis, alle Tage nutzbar."""
    if not prot.get("gesamt"):
        raise Meldung("msg.series_period.full_series_only", "Periodenmerker gibt es nur in Gesamtreihen")
    name = name.strip() if isinstance(name, str) else ""
    if not 1 <= len(name) <= NAME_MAX or any(ord(c) < 32 for c in name):
        raise Meldung("msg.series_period.name_invalid", f"Name des Merkers: 1 bis {NAME_MAX} Zeichen", max=NAME_MAX)
    if any(m["name"] == name for m in vorhandene):
        raise Meldung("msg.series_period.name_exists", f"Merker {name!r} gibt es in dieser Reihe schon", name=name)
    bemerkung = bemerkung.strip() if isinstance(bemerkung, str) else ""
    if len(bemerkung) > BEMERKUNG_MAX or any(ord(c) < 32 and c not in "\n\t" for c in bemerkung):
        raise Meldung("msg.series_period.remark_too_long", f"Bemerkung: höchstens {BEMERKUNG_MAX} Zeichen",
                      max=BEMERKUNG_MAX)
    a, b = _tag(von, "von"), _tag(bis, "bis")
    if b < a:
        raise Meldung("msg.series_period.range_order", "bis liegt vor von")
    nutzbar = set(prot.get("tage") or [])
    tage = [(a + dt.timedelta(days=k)).isoformat() for k in range((b - a).days + 1)]
    if not all(t in nutzbar for t in tage):
        raise Meldung("msg.series_period.outside_usable_days",
                      f"Zeitraum {a} bis {b} liegt nicht ganz in den nutzbaren Tagen der Reihe",
                      start=a.isoformat(), end=b.isoformat())
    return {"name": name, "von": a.isoformat(), "bis": b.isoformat(), "bemerkung": bemerkung,
            "angelegt_am": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


def _aendern(protokoll: Path, aenderung, daten: Path | None) -> list[dict]:
    """Merkerdatei unter exklusiver Sperre auf den Ordner der Reihe lesen, ändern und atomar ersetzen (wie
    messreihe.zuordnen; Zwischendatei mit eindeutigem Namen im Ordner, danach oder bei Fehler entfernt)."""
    import fcntl
    if daten is None:
        from . import ablage
        daten = ablage.wurzel()
    protokoll = Path(protokoll)
    ziel = pfad(protokoll).resolve()
    if not protokoll.resolve().is_relative_to(Path(daten).resolve()) or not ziel.is_relative_to(Path(daten).resolve()):
        raise Meldung("msg.forcing.series_path_outside_data",
                      "Messreihe oder HERKUNFT.md liegt (aufgelöst) außerhalb der Datenwurzel KC_DATEN",
                      nur_protokoll={"path": str(protokoll)})
    sperre = os.open(ziel.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        fcntl.flock(sperre, fcntl.LOCK_EX)
        prot = json.loads(protokoll.read_text(encoding="utf-8"))
        liste = aenderung(prot, lesen(protokoll))
        fd, name = tempfile.mkstemp(dir=ziel.parent, prefix=f".{ziel.name}.", suffix=".neu")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(json.dumps({"version": VERSION, "perioden": liste}, ensure_ascii=False, indent=1) + "\n")
            os.replace(name, ziel)
        finally:
            Path(name).unlink(missing_ok=True)
        return liste
    finally:
        os.close(sperre)


def anlegen(protokoll: Path, name, von, bis, bemerkung="", daten: Path | None = None) -> dict:
    neu = {}

    def dazu(prot, liste):
        neu.update(pruefen(prot, name, von, bis, bemerkung, liste))
        return liste + [dict(neu)]
    _aendern(protokoll, dazu, daten)
    return neu


def entfernen(protokoll: Path, name, daten: Path | None = None) -> list[dict]:
    def weg(_prot, liste):
        if not any(m["name"] == name for m in liste):
            raise Meldung("msg.series_period.not_found", f"Merker {name!r} gibt es in dieser Reihe nicht", name=str(name))
        return [m for m in liste if m["name"] != name]
    return _aendern(protokoll, weg, daten)
