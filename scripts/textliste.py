#!/usr/bin/env python3
"""Bestandsaufnahme der Texte für Menschen im Code (für das deutsche Sprachmodul in 1.1, ADR 0005).

Findet Zeichenketten mit deutschem Text in Python, JavaScript, HTML und JSON der Weboberfläche und der Werkzeuge
und schreibt sie mit Fundstelle und Art in eine CSV. Ändert nichts. Die Erkennung ist eine Schätzung
(Umlaute, ß oder häufige deutsche Wörter); Kennungen und Pfade werden übergangen.
Erzeugte Hilfe (static/hilfe.html, datenschutz.html aus docs/web) wird nur gezählt, nicht zerlegt.

    python3 scripts/textliste.py --csv docs/i18n/textliste.csv
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORDNER = ["web/klimacheck_web", "core/klimacheck_core", "site/gemeinsam/scripts", "validation", "scripts", "install"]
ERZEUGT = {"web/klimacheck_web/static/hilfe.html", "web/klimacheck_web/static/datenschutz.html"}
WOERTER = re.compile(r"(?i)\b(der|die|das|und|oder|nicht|kein|keine|mit|ohne|für|bei|aus|nach|vor|ist|sind|wird|werden|"
                     r"bitte|fehlt|ungültig|gespeichert|gelöscht|angelegt|zugang|projekt|szenario|lauf|fall|rechnung|"
                     r"simulation|antrieb|wetter|karte|baum|gebäude|fläche|zeit|ortszeit|hinweis|fehler|wählen|öffnen|"
                     r"schließen|speichern|abbrechen|zurück|weiter|neu|alle|ein|eine|einen|dem|den|des|im|zum|zur)\b")
UMLAUT = re.compile(r"[äöüÄÖÜß]")
PY = re.compile(r"""(?<![\w])[rbfuRBFU]{0,2}("([^"\\\n]|\\.){3,}"|'([^'\\\n]|\\.){3,}')""")
JS = re.compile(r"""("([^"\\\n]|\\.){3,}"|'([^'\\\n]|\\.){3,}'|`([^`\\]|\\.){3,}`)""")
HTMLTEXT = re.compile(r">([^<>{}]{3,})<")
ATTR = re.compile(r"""\b(title|placeholder|aria-label|alt|value)="([^"]{3,})\"""")


def deutsch(s: str) -> bool:
    s2 = re.sub(r"[/\\][\w./\\-]+", " ", s)                 # Pfade raus
    if not re.search(r"[A-Za-zÄÖÜäöüß]{3,}", s2):
        return False
    if re.fullmatch(r"[a-z0-9_.:\-/]+", s2.strip()):        # Kennung
        return False
    return bool(UMLAUT.search(s2) or len(WOERTER.findall(s2)) >= 1 and " " in s2.strip())


def art_py(zeile: str) -> str:
    z = zeile.lower()
    for muster, art in (("raise", "fehler"), ("httpexception", "fehler"), ("print(", "konsole"), ("log", "konsole"),
                        ("argparse", "cli"), ("help=", "cli"), ("add_argument", "cli"), ("<", "html"), ("protokolliere", "protokoll")):
        if muster in z:
            return art
    return "text"


def scan() -> list[list]:
    zeilen = []
    for teil in ORDNER:
        basis = ROOT / teil
        if not basis.exists():
            continue
        for p in sorted(basis.rglob("*")):
            rel = str(p.relative_to(ROOT))
            if not p.is_file() or "tests" in p.parts or "__pycache__" in p.parts or p.suffix not in (".py", ".js", ".html", ".json"):
                continue
            if rel in ERZEUGT:
                zeilen.append([rel, 0, "erzeugt (docs/web)", "", ""])
                continue
            text = p.read_text(errors="replace")
            if p.suffix == ".json":
                def gehen(o, pfad):
                    if isinstance(o, dict):
                        for k, v in o.items():
                            gehen(v, f"{pfad}.{k}" if pfad else k)
                    elif isinstance(o, list):
                        for i, v in enumerate(o):
                            gehen(v, f"{pfad}[{i}]")
                    elif isinstance(o, str) and deutsch(o):
                        zeilen.append([rel, 0, "json", pfad, o])
                try:
                    gehen(json.loads(text), "")
                except ValueError:
                    pass
                continue
            for nr, z in enumerate(text.splitlines(), 1):
                if z.lstrip().startswith(("#", "//")):
                    continue
                if p.suffix == ".py":
                    funde = [m.group(1)[1:-1] for m in PY.finditer(z)]
                    art = art_py(z)
                else:
                    funde = [m.group(1)[1:-1] for m in JS.finditer(z)] if p.suffix == ".js" or "<script" in text else []
                    funde += [m.group(1).strip() for m in HTMLTEXT.finditer(z)]
                    funde += [m.group(2) for m in ATTR.finditer(z)]
                    art = "oberflaeche"
                for f in funde:
                    if deutsch(f):
                        zeilen.append([rel, nr, art, "", f])
    return zeilen


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/i18n/textliste.csv")
    a = ap.parse_args()
    z = scan()
    a.csv.parent.mkdir(parents=True, exist_ok=True)
    with a.csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["datei", "zeile", "art", "pfad", "text"])
        w.writerows(z)
    je_datei = collections.Counter(r[0] for r in z)
    je_art = collections.Counter(r[2] for r in z)
    print(f"{len(z)} Texte in {len(je_datei)} Dateien -> {a.csv}")
    print("nach Art:", dict(je_art.most_common()))
    print("größte Dateien:", je_datei.most_common(15))


if __name__ == "__main__":
    main()
