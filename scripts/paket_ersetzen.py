"""Dateien eines Standortpakets gemeinsam ersetzen (creu 28.12.2026, C1 und C4).

Ablauf: alle neuen Inhalte vollständig als Nachbardateien im Paketordner vorbereiten, die alten Dateien sichern,
dann alle mit os.replace ersetzen. Schlägt ein Schritt fehl, werden schon ersetzte Dateien aus der Sicherung
zurückgeholt und die vorbereiteten Dateien entfernt; das Paket hat dann wieder den alten Stand.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path


def json_format(text: str) -> tuple[int, bool]:
    """(indent, Zeilenende am Schluss) einer vorhandenen JSON-Datei, damit nur der Inhalt sich ändert."""
    d = json.loads(text)
    for indent in (1, 2, 4):
        roh = json.dumps(d, ensure_ascii=False, indent=indent)
        if text in (roh, roh + "\n"):
            return indent, text.endswith("\n")
    raise SystemExit("Format der JSON-Datei nicht erkannt, nichts geändert")


def json_text(d, indent: int, zeilenende: bool) -> str:
    return json.dumps(d, ensure_ascii=False, indent=indent) + ("\n" if zeilenende else "")


def vorbereiten(paket: Path, name: str) -> Path:
    """Pfad der vorbereiteten Datei neben dem Original (gleiches Dateisystem für os.replace)."""
    return paket / f".{name}.neu"


def ersetzen(paket: Path, namen: list[str], sicherung: Path) -> None:
    """Sichert paket/<name> nach sicherung/<name> und ersetzt es durch die vorbereitete Datei; alles oder nichts."""
    vorbereitet = {n: vorbereiten(paket, n) for n in namen}
    try:
        for n, p in vorbereitet.items():
            if not p.is_file():
                raise FileNotFoundError(f"vorbereitete Datei fehlt: {p}")
        sicherung.mkdir(parents=True, exist_ok=False)
        for n in namen:
            shutil.copy2(paket / n, sicherung / n)
        ersetzt = []
        try:
            for n in namen:
                os.replace(vorbereitet[n], paket / n)
                ersetzt.append(n)
        except BaseException:
            for n in ersetzt:                         # alten Stand zurück, ebenfalls über eine Nachbardatei
                zurueck = paket / f".{n}.zurueck"
                shutil.copy2(sicherung / n, zurueck)
                os.replace(zurueck, paket / n)
            raise
    finally:
        for p in vorbereitet.values():
            p.unlink(missing_ok=True)
