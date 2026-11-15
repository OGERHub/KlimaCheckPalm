"""Datenablage (docs/ablage.md): Datenwurzel, Projektordner, relative Pfade für Prüfsummen.

KC_DATEN (Vorgabe in core/klimacheck_core/ablage.py) enthält projekte/<projekt>/ und gemeinsam/. Rezepte im
Datenordner geben Pfade relativ zu ihrem eigenen Ordner an (standort_bauen.pfad mit basis).
"""
from __future__ import annotations

import sys
from pathlib import Path

CODE = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(CODE / "core"))
from klimacheck_core import ablage  # noqa: E402

sha256 = ablage.sha256                        # eine Stelle für Prüfsummen


def wurzel() -> Path:
    return ablage.wurzel()


def projekt(name: str) -> Path:
    return wurzel() / "projekte" / name


def gemeinsam() -> Path:
    return wurzel() / "gemeinsam"


def projekt_von(datei: Path) -> Path | None:
    """Projektordner, in dem datei liegt (…/projekte/<projekt>/…), sonst None."""
    d = Path(datei).resolve()
    for p in [d] + list(d.parents):
        if p.parent.name == "projekte":
            return p
    return None


def schluessel(p: Path) -> str:
    """Pfad für Prüfsummenlisten: relativ zur Datenwurzel ("daten:…") oder zum Code-Repo, sonst absolut."""
    p = Path(p).resolve()
    for basis, vor in ((wurzel(), "daten:"), (CODE, "")):
        if p.is_relative_to(basis):
            return vor + str(p.relative_to(basis))
    return str(p)
