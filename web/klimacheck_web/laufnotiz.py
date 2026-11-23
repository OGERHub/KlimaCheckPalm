"""Notiz zu einem Modelllauf: <fall>_notiz.md im Jobordner, menschenlesbar und nachträglich änderbar.

Aufbau (Markdown; jeder Texteditor genügt):

    # Notiz zu <fall>

    Zweck: Bezugsfall
    Tags: istzustand, wandfix

    Freier Text …

Die Notiz liegt bewusst außerhalb der Prüfsummenkette des Laufberichts (bericht.pruefsummen lässt sie aus):
sie darf sich ändern, ohne dass der Lauf als manipuliert gilt. Zweck und Tags aus der Notiz ergänzen die
Laufkennzeichnung (<fall>_kennzeichnung.json); diese bleibt so, wie sie beim Bau geschrieben wurde.
Liegt der Lauf schon in der Ablage, wird die Notiz dort als notiz.md mitgeschrieben (ebenfalls nicht in ablage.json).
"""
from __future__ import annotations

import re
from pathlib import Path

from klimacheck_core.meldungen import Meldung

TEXT_MAX = 20000
ZWECK_MAX = 80
TAG_MAX = 40
TAGS_MAX = 20
_KOPF = re.compile(r"^(Zweck|Tags):[ \t]*(.*)$")


def datei(job: Path, fall: str) -> Path:
    return job / f"{fall}_notiz.md"


def _tags(werte) -> list[str]:
    aus = []
    for t in werte:
        t = " ".join(str(t).split())
        if t and t not in aus:
            aus.append(t)
    return aus


def lesen_text(inhalt: str) -> dict:
    """Zweck, Tags und Text aus dem Inhalt einer Notizdatei (tolerant: fehlende Teile sind leer)."""
    zeilen = inhalt.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(zeilen) and not zeilen[i].strip():
        i += 1
    if i < len(zeilen) and zeilen[i].startswith("# "):
        i += 1
    while i < len(zeilen) and not zeilen[i].strip():
        i += 1
    zweck, tags = "", []
    while i < len(zeilen):
        m = _KOPF.match(zeilen[i])
        if not m:
            break
        if m.group(1) == "Zweck":
            zweck = m.group(2).strip()
        else:
            tags = _tags(m.group(2).split(","))
        i += 1
    return {"zweck": zweck, "tags": tags, "text": "\n".join(zeilen[i:]).strip()}


def pruefen(text: str, zweck: str, tags: list[str]) -> tuple[str, str, list[str]]:
    text = (text or "").replace("\r\n", "\n").strip()
    zweck = " ".join((zweck or "").split())
    tags = _tags(tags or [])
    if len(text) > TEXT_MAX:
        raise Meldung("msg.common.too_long", f"Notiz zu lang ({len(text)} Zeichen, höchstens {TEXT_MAX})",
                      field="run_note.text", max_length=TEXT_MAX)
    if len(zweck) > ZWECK_MAX:
        raise Meldung("msg.common.too_long", f"Zweck zu lang (höchstens {ZWECK_MAX} Zeichen)",
                      field="run_note.purpose", max_length=ZWECK_MAX)
    if len(tags) > TAGS_MAX or any(len(t) > TAG_MAX or "," in t for t in tags):
        raise Meldung("msg.run.note_tags_invalid", f"Höchstens {TAGS_MAX} Tags mit je bis zu {TAG_MAX} Zeichen, ohne Komma",
                      max_count=TAGS_MAX, max_length=TAG_MAX)
    return text, zweck, tags


def format_text(fall: str, text: str, zweck: str, tags: list[str]) -> str:
    """Immer Titel, Zweck- und Tags-Zeile, Leerzeile, Text: so wird ein Text, der selbst mit „Zweck:“ beginnt,
    nicht als Kopf gelesen, und die Datei ist auch leer eine Vorlage zum Ausfüllen."""
    return (f"# Notiz zu {fall}\n\nZweck: {zweck}\nTags: {', '.join(tags)}\n\n"
            + (text.strip("\n") + "\n" if text.strip() else ""))


def kurz(text: str, n: int = 120) -> str:
    """Erste nicht leere Textzeile, gekürzt (Anzeige in der Laufliste)."""
    for z in text.split("\n"):
        z = z.strip().lstrip("#-* ").strip()
        if z:
            return z if len(z) <= n else z[: n - 1] + "…"
    return ""
