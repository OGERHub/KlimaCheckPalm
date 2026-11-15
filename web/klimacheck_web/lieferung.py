"""Herunterladen je Fall (docs/ablage.md): Ergebnisse (Schicht 2) als ZIP, Rohpaket (Schicht 3) als tar.

Ergebnisse: der Ordner, den klimacheck_web.ablegen nach jedem Lauf in projekte/<p>/ergebnisse/<fall>/ schreibt
(Bericht, Fallangaben, Szenario-Paket, Analysepaket, ablage.json mit Prüfsummen).
Rohpaket: site/gemeinsam/scripts/lauf_paket.py packen <job> schreibt <jobs>/../LIEFERUNG/<fall>_roh.tar und
erst am Ende <fall>_roh.sha256; fertig ist es also, wenn die .sha256 da ist. Gepackt wird im Hintergrund.
"""
from __future__ import annotations

import json
import shlex
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from .ablegen import ziel_ordner

REPO = Path(__file__).resolve().parents[2]
LAUF_PAKET = REPO / "site" / "gemeinsam" / "scripts" / "lauf_paket.py"


def lieferordner(sp) -> Path:
    return sp.k.jobs.parent / "LIEFERUNG"


def roh_befehl(sp, fall: str) -> list[str]:
    return [sys.executable, str(LAUF_PAKET), "packen", str(sp.k.jobs / fall), "--ziel", str(lieferordner(sp))]


def stand(sp, fall: str) -> dict:
    """Was es zu einem Fall herunterzuladen gibt."""
    job = sp.k.jobs / fall
    erg = ziel_ordner(sp.daten, job, fall)
    a = erg / "ablage.json"
    ab = json.loads(a.read_text(encoding="utf-8")) if a.exists() else None
    dateien = []
    if ab:
        for rel, h in sorted(ab.get("dateien", {}).items()):
            p = erg / rel
            dateien.append({"pfad": rel, "sha256": h, "bytes": p.stat().st_size if p.exists() else None})
    tar, summe = lieferordner(sp) / f"{fall}_roh.tar", lieferordner(sp) / f"{fall}_roh.sha256"
    roh = {"datei": tar.name, "fertig": summe.exists(), "laeuft": tar.exists() and not summe.exists(),
           "bytes": tar.stat().st_size if tar.exists() else None,
           "sha256": summe.read_text(encoding="utf-8").split()[0] if summe.exists() else None,
           "bericht": (job / f"{fall}_bericht.json").exists(),
           "befehl": shlex.join(roh_befehl(sp, fall))}
    try:
        ordner = str(erg.relative_to(sp.daten))
    except ValueError:
        ordner = str(erg)
    return {"fall": fall, "ergebnisse": {"ordner": ordner, "vorhanden": ab is not None,
                                         "abgelegt": (ab or {}).get("abgelegt"), "dateien": dateien,
                                         "bytes": sum(d["bytes"] or 0 for d in dateien)},
            "rohpaket": roh}


def ergebnisse_zip(sp, fall: str) -> Path:
    """ZIP des Ergebnisordners in einer Zwischendatei (der Aufrufer löscht sie nach dem Senden)."""
    erg = ziel_ordner(sp.daten, sp.k.jobs / fall, fall)
    if not (erg / "ablage.json").exists():
        raise ValueError(f"{fall}: noch nicht abgelegt (python -m klimacheck_web.ablegen {fall})")
    fd, name = tempfile.mkstemp(prefix=f"{fall}_", suffix=".zip")
    with open(fd, "wb") as fh, zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(erg.rglob("*")):
            if p.is_file():
                z.write(p, f"{fall}/{p.relative_to(erg)}")
    return Path(name)


def roh_packen(sp, fall: str) -> dict:
    """lauf_paket.py packen im Hintergrund starten; Protokoll in LIEFERUNG/<fall>_roh.log."""
    s = stand(sp, fall)["rohpaket"]
    if s["fertig"] or s["laeuft"]:
        return s
    if not s["bericht"]:
        raise ValueError(f"{fall}: kein Laufbericht; zuerst python -m klimacheck_web.bericht {fall}")
    if sp.lauf_status(fall) in ("laeuft", "läuft"):
        raise ValueError(f"{fall} läuft noch")
    lieferordner(sp).mkdir(parents=True, exist_ok=True)
    with open(lieferordner(sp) / f"{fall}_roh.log", "w") as log:     # der Kindprozess behält seine Kopie
        subprocess.Popen(roh_befehl(sp, fall), stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    return dict(s, laeuft=True)
