"""Zugriffsprotokoll des Webservers als Sicherheitsspur, mit begrenzter Aufbewahrung, getrennt vom Journal.

Härtung 13.12.2026 (Projektleiter): Das Zugriffsprotokoll von uvicorn (Zeit, Absenderadresse, Methode, Pfad, Status)
bleibt als Sicherheitsspur, aber nur 14 Tage. Nacharbeit: nur der Pfad ohne Query, damit keine Kennung aus einer URL
neben der Adresse steht. Das Systemjournal begrenzt seine Aufbewahrung nur
global; deshalb schreibt der Logger `uvicorn.access` nicht mehr ins Journal, sondern in eine eigene Datei mit
täglicher Rotation um Mitternacht UTC: die laufende Datei plus 13 rotierte (`zugriffe.log.JJJJ-MM-TT`). Beim Start
und täglich im Löschlauf (loeschlauf.py) werden zusätzlich rotierte Dateien gelöscht, die älter als 14 Tage sind
(die Rotation selbst räumt nur auf, wenn geschrieben wird). Rechte 0600. Eingerichtet nur, wenn KC_ZUGRIFFSPROTOKOLL gesetzt ist (web/starten.sh setzt es);
Tests und Werkzeuge, die den Server importieren, schreiben so nichts.
"""
from __future__ import annotations

import copy
import logging
import logging.handlers
import os
import re
import time
from pathlib import Path

AUFBEWAHRUNG_TAGE = 14
FORMAT = '%(asctime)s %(client_addr)s "%(request_line)s" %(status_code)s'


class _Handler(logging.handlers.TimedRotatingFileHandler):
    def _open(self):
        alt = os.umask(0o077)
        try:
            return super()._open()
        finally:
            os.umask(alt)


def aufraeumen(datei: Path) -> int:
    """Eigene rotierte Dateien löschen, die älter als 14 Tage sind (auch für den täglichen Löschlauf); Anzahl."""
    datei = Path(datei)
    if not datei.parent.is_dir():
        return 0
    muster = re.compile(re.escape(datei.name) + r"\.\d{4}-\d{2}-\d{2}")
    grenze = time.time() - AUFBEWAHRUNG_TAGE * 86400
    n = 0
    for p in datei.parent.iterdir():
        if muster.fullmatch(p.name) and p.is_file() and p.stat().st_mtime < grenze:
            p.unlink()
            n += 1
    return n


def _formatierer():
    from uvicorn.logging import AccessFormatter

    class OhneQuery(AccessFormatter):
        """Schreibt nur den Pfad; alles ab dem ersten „?“ entfällt, auch bei fremden oder kaputten Anfragen."""

        def formatMessage(self, record):
            args = record.args
            if isinstance(args, tuple) and len(args) == 5:
                record = copy.copy(record)
                record.args = (args[0], args[1], str(args[2]).split("?", 1)[0], args[3], args[4])
            return super().formatMessage(record)

    return OhneQuery(fmt=FORMAT, use_colors=False)


def einrichten(datei: Path) -> logging.Handler:
    """Logger uvicorn.access auf die Datei umleiten (ersetzt die Ausgabe ins Journal) und Altes löschen."""
    datei = Path(datei)
    datei.parent.mkdir(parents=True, exist_ok=True)
    aufraeumen(datei)
    handler = _Handler(datei, when="midnight", backupCount=AUFBEWAHRUNG_TAGE - 1, utc=True, encoding="utf-8")
    formatter = _formatierer()
    formatter.converter = time.gmtime
    handler.setFormatter(formatter)
    logger = logging.getLogger("uvicorn.access")
    for alt in list(logger.handlers):
        logger.removeHandler(alt)
    logger.addHandler(handler)
    logger.propagate = False
    logger.setLevel(logging.INFO)
    return handler


def aus_umgebung() -> logging.Handler | None:
    wert = os.environ.get("KC_ZUGRIFFSPROTOKOLL")
    return einrichten(Path(wert).expanduser()) if wert else None
