"""Datenwurzel (docs/ablage.md): einzige Vorgabe in Python.

KC_DATEN ist die Wurzel des Datenordners; Pakete, Szenarien, Batches und Protokoll liegen darunter,
solange keine eigene Variable (KC_PAKETE, KC_SZENARIEN, KC_BATCHES, KC_PROTOKOLL) gesetzt ist.
Die Shell-Vorgabe steht in install/lib.sh, web/starten.sh und site/standort.sh und muss gleich sein
(geprüft in core/tests/test_ablage.py).
"""
from __future__ import annotations

import os
from pathlib import Path

VORGABE = "~/klimacheck_daten"           # außerhalb von dev/; auf hal2 setzt umgebung.sh /datadisk/klimacheck_daten


def wurzel() -> Path:
    return Path(os.environ.get("KC_DATEN") or VORGABE).expanduser().resolve()


def unter(variable: str, teil: str) -> Path:
    """Eigene Variable, sonst <KC_DATEN>/<teil>."""
    v = os.environ.get(variable)
    return Path(v).expanduser() if v else wurzel() / teil
