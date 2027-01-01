"""Bootkennung und abgeschlossene PALM-Sicherungen; kein Zugriff auf fremde Läufe.

Der kleine Beleg im Jobordner wird erst nach erfolgreichem palmrun geschrieben.
Nach einem Abbruch dürfen spätere, unvollständige Zyklen nicht als Sicherung oder
als reguläre Ausgabe verwendet werden. Sie bleiben unter .unterbrochen erhalten.
"""
from __future__ import annotations

import json
import hashlib
import math
import os
import re
import time
from pathlib import Path

DATEI = ".sicherung.json"
PALM_FERTIG = ".palm_fertig.json"


def systemstart(proc: Path = Path("/proc")) -> str | None:
    try:
        return (proc / "sys/kernel/random/boot_id").read_text().strip() or None
    except OSError:
        return None


def json_sichern(p: Path, d: dict) -> None:
    tmp = p.with_name(p.name + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(p)
    fd = os.open(p.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def speichern(job: Path, fall: str, stand: dict) -> dict:
    """Nur nach erfolgreichem PALM-Teil aufrufen; Daten vor dem Beleg synchronisieren."""
    datei = job / "RESTART" / stand["datei"]
    with datei.open("rb") as f:
        os.fsync(f.fileno())
    groesse = datei.stat().st_size
    if groesse <= 0:
        raise ValueError(f"{fall}: leere Restart-Datei wird nicht quittiert")
    vorher = lesen(job, fall) or {}
    daten = dict(stand, groesse=groesse, bestand=_bestand_sichern(job, vorher))
    _verzeichnis_sichern(datei.parent)
    json_sichern(job / DATEI, daten)
    return daten


def _bestand_sichern(job: Path, vorher: dict) -> dict:
    bestand = {}
    for name in ("OUTPUT", "MONITORING"):
        dateien = sorted(p for p in (job / name).glob("*") if p.is_file())
        bestand[name] = [p.name for p in dateien]
        alt = vorher.get("bestand", {}).get(name, [])
        for p in dateien:
            if p.name not in alt:
                with p.open("rb") as f:
                    os.fsync(f.fileno())
        if (job / name).is_dir():
            _verzeichnis_sichern(job / name)
    return bestand


def _verzeichnis_sichern(p: Path) -> None:
    fd = os.open(p, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def palm_abschliessen(job: Path, fall: str) -> None:
    """Rechenende vor dem Entfernen der Restart-Daten quittieren."""
    _bestand_sichern(job, lesen(job, fall) or {})
    json_sichern(job / PALM_FERTIG, {"fall": fall, "palm_fertig": True, "p3d_sha256": _namelist_hash(job, fall)})


def _namelist_hash(job: Path, fall: str) -> str | None:
    p = job / "INPUT" / f"{fall}_p3d"
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None


def palm_fertig(job: Path, fall: str) -> dict | None:
    try:
        d = json.loads((job / PALM_FERTIG).read_text(encoding="utf-8"))
        return d if (isinstance(d, dict) and d.get("fall") == fall and d.get("palm_fertig") is True
                     and d.get("p3d_sha256") == _namelist_hash(job, fall)) else None
    except (OSError, ValueError):
        return None


def lesen(job: Path, fall: str) -> dict | None:
    """Vollständig quittierte Sicherung lesen, nie die neueste Datei erraten."""
    try:
        d = json.loads((job / DATEI).read_text(encoding="utf-8"))
        name = d["datei"]
        if not isinstance(name, str) or Path(name).name != name or not name.startswith(fall + "_d3d."):
            return None
        if not math.isfinite(float(d["modellzeit_s"])) or float(d["modellzeit_s"]) < 0:
            return None
        if not isinstance(d["teil"], int) or d["teil"] < 0:
            return None
        if not isinstance(d["groesse"], int) or d["groesse"] <= 0:
            return None
        if (job / "RESTART" / name).stat().st_size != d["groesse"]:
            return None
        for art in ("OUTPUT", "MONITORING"):
            namen = d["bestand"][art]
            if not isinstance(namen, list) or any(not isinstance(n, str) or Path(n).name != n for n in namen):
                return None
        return d
    except (OSError, ValueError, TypeError, KeyError):
        return None


def vorbereiten(job: Path, fall: str) -> dict | None:
    """Unquittierte Folgezyklen erhalten, aber aus den regulären Leserpfaden nehmen.

    Altläufe ohne Beleg verwenden weiterhin den bisherigen manuellen Startweg.
    Ein vorhandener ungültiger Beleg darf nicht auf unvollständige Dateien
    zurückfallen. Der Aufrufer hat den alleinigen Start dieses Jobs übernommen.
    """
    if not (job / DATEI).exists():
        return None
    d = lesen(job, fall)
    if d is None:
        raise ValueError(f"{fall}: quittierte Sicherung fehlt oder ist unvollständig")
    verschieben = []
    for art, namen in d["bestand"].items():
        if art in ("OUTPUT", "MONITORING"):
            verschieben.extend(p for p in (job / art).glob("*")
                               if p.is_file() and p.name not in namen
                               and re.fullmatch(re.escape(fall) + r"_.+\.\d{3}(?:\.nc)?", p.name))
    verschieben.extend(p for p in (job / "RESTART").glob(f"{fall}_d3d.*")
                       if p.is_file() and p.name > d["datei"])
    archiv = job / ".unterbrochen" / str(time.time_ns())
    for p in verschieben:
        ziel = archiv / p.parent.name / p.name
        ziel.parent.mkdir(parents=True, exist_ok=True)
        p.replace(ziel)
    return d
