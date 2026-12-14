"""Ausgaben der Standortskripte über das Sprachmodul (Modul): Sprache aus KC_SPRACHE, die der Webserver beim
Start setzt (Sprache der startenden Person), sonst Deutsch. Schlüssel cli.site.*."""
from __future__ import annotations

import sys
from pathlib import Path

_WEB = str(Path(__file__).resolve().parents[3] / "web")


def T(schluessel: str, **params) -> str:
    if _WEB not in sys.path:
        sys.path.insert(0, _WEB)
    from klimacheck_web import sprachmodul
    return sprachmodul.text(schluessel, params, sprachmodul.kommandozeilensprache())


def M(meldung) -> str:
    """Text einer Meldung (klimacheck_core.meldungen.Meldung) in der Sprache des Laufs."""
    if _WEB not in sys.path:
        sys.path.insert(0, _WEB)
    from klimacheck_web import sprachmodul
    return sprachmodul.meldungstext(meldung.code, meldung.params, sprachmodul.kommandozeilensprache())
