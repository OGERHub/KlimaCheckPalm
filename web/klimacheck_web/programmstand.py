"""Programmstand von Webserver und Warteschlange (Phase A Punkt 3, creu 29.12.2026).

Am 25.12.2026 hielt eine getrennt gestartete Warteschlange mit altem Code die Sperre des Abarbeiters; der neu
gestartete Webserver bekam keinen eigenen Abarbeiter, und Läufe starteten unbemerkt mit dem alten Code. Hier wird nur
erkannt und gemeldet, nichts angehalten oder neu gestartet: Läufe sind eigene Prozesse (warteschlange._starten,
start_new_session) und rechnen bei einem Neustart des Webservers weiter.

Programmstand = SHA-256 über die Python- und JSON-Quellen in core/klimacheck_core, web/klimacheck_web (ohne
static/, die Seiten liest der Server bei jeder Anfrage neu) und validation/palm/les_tag (Fallbau), ohne test_*.
Anders als ``git describe --dirty`` bemerkt die Prüfsumme auch Änderungen, die noch nicht committet sind. Zur
Anzeige kommt ``git describe`` dazu (laufkennung.code_stand).

Der Abarbeiter schreibt beim Übernehmen der Sperre ``<warteschlange>/abarbeiter.json`` (PID, Startkennung, Checkout,
Programmstand, Startzeit) und vergleicht seinen Stand etwa alle 5 Minuten mit den Dateien (warteschlange.abarbeiten).
Der Webserver hält seinen Stand beim Import fest; ``lage`` vergleicht beide mit den Dateien auf der Platte
(GET /api/admin/programmstand, Hinweis in der Laufverwaltung für Admins).
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[2]
QUELLEN = (("core/klimacheck_core", ("*.py", "*.json")), ("web/klimacheck_web", ("*.py", "*.json")),
           ("validation/palm/les_tag", ("*.py",)))
DATEI = "abarbeiter.json"


def pruefsumme(wurzel: Path = WURZEL) -> tuple[str, int]:
    dateien = set()
    for ordner, muster in QUELLEN:
        for m in muster:
            for p in (Path(wurzel) / ordner).rglob(m):
                rel = p.relative_to(wurzel)
                if "__pycache__" in rel.parts or "static" in rel.parts or p.name.startswith("test_"):
                    continue
                dateien.add(rel.as_posix())
    h = hashlib.sha256()
    for rel in sorted(dateien):
        try:
            inhalt = (Path(wurzel) / rel).read_bytes()
        except OSError:
            inhalt = b""
        h.update(rel.encode("utf-8") + b"\0" + inhalt + b"\0")
    return h.hexdigest()[:16], len(dateien)


def stand(wurzel: Path = WURZEL) -> dict:
    from klimacheck_core.laufkennung import code_stand
    summe, n = pruefsumme(wurzel)
    return {"checkout": str(wurzel), "pruefsumme": summe, "dateien": n, "code_stand": code_stand(wurzel),
            "gestartet": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def abarbeiter_lesen(warteschlange: Path, proc: Path = Path("/proc")) -> dict | None:
    """Eintrag des Abarbeiters, wenn sein Prozess noch derselbe ist (PID und Startkennung), sonst None."""
    from klimacheck_core.ressourcen import prozesskennung
    try:
        a = json.loads((Path(warteschlange) / DATEI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not a.get("pid_start") or prozesskennung(a.get("pid"), proc) != a["pid_start"]:
        return None
    return a


def lage(server: dict, warteschlange: Path, proc: Path = Path("/proc"), eigene_pid: int | None = None) -> dict:
    """Stand von Webserver (beim Start festgehalten) und Abarbeiter gegen die Dateien auf der Platte.

    Hinweise: ``server_old`` (Dateien im Checkout des Servers seit seinem Start geändert: Webserver neu starten);
    ``queue_old`` (ein getrennt laufender Abarbeiter hat einen anderen Stand als die Dateien im Checkout des
    Servers: diesen Prozess beenden, dann den Webserver neu starten). Ein Abarbeiter im Serverprozess teilt dessen
    Stand und erscheint nur über ``server_old``."""
    eigene_pid = os.getpid() if eigene_pid is None else eigene_pid
    platte, _ = pruefsumme(Path(server["checkout"]))
    hinweise = []
    if platte != server["pruefsumme"]:
        hinweise.append({"art": "server_old", "checkout": server["checkout"], "code": server["code_stand"],
                         "gestartet": server["gestartet"]})
    a = abarbeiter_lesen(warteschlange, proc)
    getrennt = a is not None and a.get("pid") != eigene_pid
    if getrennt and (a.get("pruefsumme") != platte or a.get("checkout") != server["checkout"]):
        hinweise.append({"art": "queue_old", "pid": a.get("pid"), "checkout": a.get("checkout"),
                         "code": a.get("code_stand"), "gestartet": a.get("gestartet")})
    return {"server": {**server, "pruefsumme_platte": platte}, "warteschlange": a, "getrennt": getrennt,
            "hinweise": hinweise}
