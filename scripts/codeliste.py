#!/usr/bin/env python3
"""Bestandsaufnahme der Codes (Schlüssel) aus 1.0 für die Umstellung auf englische Codes in 1.1 (ADR 0005).

Sammelt Schlüssel aus JSON-Dateien eines Datenordners und Schlüssel-Literale aus dem Python-Code
(`x["…"]`, `.get("…")`, `"…":` in Dict-Literalen) und schreibt eine CSV zur Durchsicht.
Ändert nichts. Die Spalte `sprache` ist eine grobe Schätzung, keine Entscheidung.

Bestandsaufnahme Stand 22.11.2026 (ADR 0005); kein Teil der laufenden Doku-Skripte. Eine vorhandene CSV wird nur mit
ausdrücklichem --ersetzen überschrieben, sonst bricht der Lauf ab (Projektleiter 23.12.2026).

    python3 scripts/codeliste.py --daten "$KC_DATEN" --csv <neue Datei>.csv
    python3 scripts/codeliste.py --daten "$KC_DATEN" --csv docs/i18n/codeliste.csv --ersetzen
"""
from __future__ import annotations

import argparse
import collections
import csv
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODE_ORDNER = ["core", "web/klimacheck_web", "site/gemeinsam/scripts", "validation", "scripts"]
SCHLUESSEL = re.compile(r"^[a-zäöüß][a-zäöüß0-9_]*$")
LITERAL = re.compile(r"""(?:\[\s*|\.get\(\s*|\.setdefault\(\s*|[{,]\s*)["']([a-zäöüß][a-zäöüß0-9_]{1,60})["']\s*[\]:,)]""")
DEUTSCH = re.compile(r"[äöüß]|ae|oe|ue|sch|(?:ung|heit|keit|lich|isch)(?:_|$)|(?:^|_)(?:ist|und|oder|mit|ohne|von|bis|nach|vor|fuer|zeit|wert|art|anzahl|datei|quelle|herkunft|fall|lauf|tag|stunde|richtung|hoehe|baum|boden|dach|wand|gebaeude|gruen|belag|bericht|notiz|zugang|projekt|antrieb|ausgabe|eingabe|stand|fassung|pruef|erstellt|angelegt|fertig|fehler|hinweis)")
ENGLISCH = re.compile(r"^(?:[a-z]+_)*(?:id|name|type|count|file|files|url|crs|epsg|version|commit|bytes|status|date|time|utc|min|max|mean|source|sources|bounds|features?|geometry|domain|albedo|emissivity|code|width|height|depth|length|value|values|unit|units|label|labels|data|config|key|keys|path|paths|start|end|model|mode|run|runs|job|jobs|output|input|grid|level|levels|factor|layer|layers|surface|building|buildings|tree|trees|soil|roof|wall|air_temperature|[a-z]+_m|[a-z]+_k|[a-z]+_pa)$")


def kartenartig(k: str) -> bool:
    return bool(re.search(r"\d{3}|/|\.", k)) or not SCHLUESSEL.match(k)


def aus_daten(ordner: Path) -> dict[str, collections.Counter]:
    gefunden: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for wurzel, _, dateien in os.walk(ordner):
        if "/.sicherung" in wurzel or "/legacy" in wurzel:
            continue
        for name in dateien:
            if not name.endswith(".json"):
                continue
            pfad = Path(wurzel) / name
            if pfad.stat().st_size > 3_000_000:
                continue
            try:
                inhalt = json.loads(pfad.read_text())
            except Exception:
                continue
            art = re.sub(r"^kc_.*?_(bericht(?:_v\d)?|fall|antrieb\w*|notiz)\.json$", r"<lauf>_\1.json", name)
            art = re.sub(r"^.*_protokoll\.json$", "<reihe>_protokoll.json", art)

            def gehen(o):
                if isinstance(o, dict):
                    for k, v in o.items():
                        if not kartenartig(k):
                            gefunden[k][art] += 1
                        gehen(v)
                elif isinstance(o, list):
                    for v in o[:50]:
                        gehen(v)
            gehen(inhalt)
    return gefunden


def aus_code() -> dict[str, collections.Counter]:
    gefunden: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for teil in CODE_ORDNER:
        for pfad in (ROOT / teil).rglob("*.py"):
            if "tests" in pfad.parts or "__pycache__" in pfad.parts:
                continue
            for k in LITERAL.findall(pfad.read_text(errors="replace")):
                gefunden[k][str(pfad.relative_to(ROOT))] += 1
    return gefunden


def sprache(k: str) -> str:
    if DEUTSCH.search(k):
        return "de"
    if ENGLISCH.match(k):
        return "en"
    return "unklar"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--daten", type=Path, default=Path(os.environ.get("KC_DATEN", "")) if os.environ.get("KC_DATEN") else None)
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/i18n/codeliste.csv")
    ap.add_argument("--ersetzen", action="store_true", help="vorhandene CSV überschreiben")
    a = ap.parse_args(argv)
    if a.csv.exists() and not a.ersetzen:
        print(f"{a.csv} gibt es schon (Bestandsaufnahme Stand 22.11.2026); überschreiben nur mit --ersetzen")
        return 2
    daten = aus_daten(a.daten) if a.daten else {}
    code = aus_code()
    alle = sorted(set(daten) | set(code))
    a.csv.parent.mkdir(parents=True, exist_ok=True)
    zaehler = collections.Counter()
    with a.csv.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["code_1_0", "sprache_geschaetzt", "dateiarten", "code_dateien", "code_1_1", "entscheid", "bemerkung"])
        for k in alle:
            s = sprache(k)
            zaehler[s] += 1
            arten = "; ".join(n for n, _ in daten.get(k, collections.Counter()).most_common(4))
            orte = "; ".join(n for n, _ in code.get(k, collections.Counter()).most_common(3))
            w.writerow([k, s, arten, orte, k if s == "en" else "", "", ""])
    print(f"{len(alle)} Codes ({len(daten)} aus Daten, {len(code)} aus Code) -> {a.csv}")
    print("geschätzte Sprache:", dict(zaehler))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
