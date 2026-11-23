"""Sprachmodul (ADR 0005, docs/i18n/sprachmodul-plan.md): Texte nach Schlüssel, mit Rückfall auf Deutsch.

Grammatik der Sprachdateien i18n/<sprache>.json: ein flaches JSON-Objekt Schlüssel → Text. Ein Text ist eine
format()-Vorlage mit benannten Platzhaltern {name} (name: snake_case, [a-z][a-z0-9_]*), ohne Umwandlung (!r) und ohne
Formatangabe (:.2f); Zahlen und Einheiten formatiert die ausgebende Stelle, bevor sie den Wert übergibt. Literale
geschweifte Klammern stehen verdoppelt ({{ und }}) und erscheinen in der Ausgabe einfach.
Deutsch ist vollständig und maßgeblich; andere Sprachen dürfen unvollständig sein, solange sie nicht in VOLLSTAENDIG
stehen. Fehlende Schlüssel fallen auf Deutsch zurück.
"""
from __future__ import annotations

import json
import re
import string
from functools import lru_cache
from pathlib import Path

ORDNER = Path(__file__).with_name("i18n")
RUECKFALL = "de"
VOLLSTAENDIG = ("de", "en")                # Sprachen, deren Schlüsselmenge exakt der deutschen entsprechen muss
NAME = re.compile(r"[a-z][a-z0-9_]*\Z")


def platzhalter(text: str) -> set[str]:
    """Namen der Platzhalter; ValueError bei Verstoß gegen die Grammatik."""
    namen = set()
    for _, name, spec, umwandlung in string.Formatter().parse(text):   # wirft ValueError bei einzelner Klammer
        if name is None:
            continue
        if not NAME.match(name) or spec or umwandlung:
            raise ValueError(f"Platzhalter nicht erlaubt: {{{name}{'!' + umwandlung if umwandlung else ''}"
                             f"{':' + spec if spec else ''}}}")
        namen.add(name)
    return namen


def _lade(pfad: Path) -> dict:
    def paare(liste):
        d = {}
        for k, v in liste:
            if k in d:
                raise ValueError(f"{pfad.name}: Schlüssel doppelt: {k}")
            d[k] = v
        return d
    return json.loads(pfad.read_text(encoding="utf-8"), object_pairs_hook=paare)


@lru_cache(maxsize=None)
def laden(sprache: str, ordner: Path = ORDNER) -> dict:
    pfad = ordner / f"{sprache}.json"
    return _lade(pfad) if pfad.exists() else {}


def text(schluessel: str, params: dict | None = None, sprache: str = RUECKFALL, ordner: Path = ORDNER) -> str:
    """Text in der gewählten Sprache, sonst Deutsch; KeyError, wenn auch Deutsch den Schlüssel nicht hat."""
    vorlage = laden(sprache, ordner).get(schluessel)
    if vorlage is None:
        vorlage = laden(RUECKFALL, ordner)[schluessel]
    return vorlage.format_map(params or {})
