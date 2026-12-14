#!/usr/bin/env python3
"""Bestandsaufnahme der Meldungen in Server und Kern (Sprachmodul Schichten 2 und 5a, ADR 0005).

Liest web/klimacheck_web/*.py und core/klimacheck_core/*.py per AST und listet jede deutsche Zeichenkette mit
Verwendung (raise, HTTP-Fehler, Liste von Hinweisen, Rückgabe, Konsole …), Vorlage mit Platzhaltern und Funktion.
Erkennung: erweiterte Heuristik (Spracherkennung aus textliste.py); Fehlertext-Argumente von raise X("…") und
HTTPException(detail="…") werden unabhängig davon vollständig erfasst, sobald sie Buchstaben enthalten.
Mit --daten zusätzlich: (1) Übersicht, an welchen JSON-Pfaden des Datenordners deutsche Texte gespeichert sind;
(2) Zuordnung nur für die Migrationsfelder (MIGRATION, Bogen Meldungen Abschnitt E) gegen die Vorlagen ihres Erzeugers:
eindeutig, mehrdeutig oder ohne Vorlage (die letzten beiden bleiben legacy_text). Ausgegeben werden nur Zählungen
und JSON-Pfade, keine Werte aus den Daten.
Ändert nichts.

    python3 scripts/meldungsliste.py --csv docs/i18n/meldungsliste.csv --daten "$KC_DATEN"
"""
from __future__ import annotations

import argparse
import ast
import collections
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from textliste import deutsch  # noqa: E402

DATEIEN = sorted((ROOT / "web/klimacheck_web").glob("*.py")) + sorted((ROOT / "core/klimacheck_core").glob("*.py"))
SCHICHT3 = {"bericht.py", "laufmappe.py", "export.py"}   # Berichte und Exporte: eigene Schicht
OHNE_DATEN = ("protokoll", ".config")                     # Datenschutz: hier wird nicht gesucht
SCHICHT6 = ("materialdatenbank",)                         # Belege der Materialdatenbank: Schicht 6, eigene Regel
# Migrationsfelder (Dateiart, JSON-Pfad) -> Erzeugerdateien, deren Vorlagen in Frage kommen
MIGRATION = {("*_fall.json", "palm_anpassungen[]"): ("palm_treiber.py",),
             ("ablage.json", "hinweis"): ("ablegen.py",)}


DE = ROOT / "web/klimacheck_web/i18n/de.json"


def gruppe(z: dict, schon: set) -> str:
    """meldung (raise, HTTP, Hinweisliste), text (Beschriftung, Notiz), konsole_cli, schicht3, schicht4 (schon im Modul)."""
    if z["schicht"] == "3":
        return "schicht3"
    if z["vorlage"] in schon:
        return "schicht4"
    v = z["verwendung"].split()[0]
    return {"raise": "meldung", "http": "meldung", "liste": "meldung", "konsole": "konsole_cli", "cli": "konsole_cli"}.get(v, "text")


def platzhalter(expr: ast.AST, n: int) -> str:
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        return expr.attr
    if isinstance(expr, ast.Subscript) and isinstance(expr.slice, ast.Constant) and isinstance(expr.slice.value, str):
        return expr.slice.value
    if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.args:
        return platzhalter(expr.args[0], n)
    return f"p{n}"


def vorlage(node: ast.AST) -> tuple[str, list[str]]:
    """Vorlage im format()-Stil: literale Klammern verdoppelt, Platzhalter mit Umwandlung (!r) und Format (:.2f)."""
    if isinstance(node, ast.Constant):
        return node.value.replace("{", "{{").replace("}", "}}"), []
    teile, namen = [], []
    for w in node.values:
        if isinstance(w, ast.Constant):
            teile.append(str(w.value).replace("{", "{{").replace("}", "}}"))
        else:
            name = platzhalter(w.value, len(namen) + 1)
            while name in namen:
                name += "_"
            namen.append(name)
            umw = {115: "!s", 114: "!r", 97: "!a"}.get(w.conversion, "")
            spec = ""
            if w.format_spec is not None:
                spec = ":" + "".join(str(c.value) if isinstance(c, ast.Constant) else "?" for c in w.format_spec.values)
            teile.append("{" + name + umw + spec + "}")
    return "".join(teile), namen


def verwendung(kette: list[ast.AST]) -> str:
    for i in range(len(kette) - 1, -1, -1):
        p = kette[i]
        if isinstance(p, ast.Call) and i > 0 and isinstance(kette[i - 1], ast.Raise) and kette[i - 1].exc is p:
            continue                                     # raise X(...): die Verwendung ist raise
        if isinstance(p, ast.Raise):
            t = p.exc.func if isinstance(p.exc, ast.Call) else p.exc
            return "raise " + (getattr(t, "id", None) or getattr(t, "attr", "?"))
        if isinstance(p, ast.Call):
            f = p.func
            name = getattr(f, "attr", None) or getattr(f, "id", None) or "?"
            if isinstance(f, ast.Attribute) and name in ("append", "extend", "add", "insert"):
                ziel = f.value
                return "liste " + (getattr(ziel, "id", None) or getattr(ziel, "attr", None) or "?")
            if name in ("print", "info", "warning", "error", "debug", "exception", "protokolliere", "log"):
                return "konsole " + name
            if name in ("add_argument", "ArgumentParser"):
                return "cli"
            if name in ("HTTPException", "JSONResponse", "_fehler", "fehler"):
                return "http " + name
            return "aufruf " + name
        if isinstance(p, ast.Dict):
            return "dict"
        if isinstance(p, ast.Return):
            return "return"
        if isinstance(p, (ast.Assign, ast.AnnAssign)):
            t = p.targets[0] if isinstance(p, ast.Assign) else p.target
            return "zuweisung " + (getattr(t, "id", None) or getattr(t, "attr", None) or "?")
    return "sonst"


def dict_schluessel(kette: list[ast.AST], node: ast.AST) -> str:
    for p in reversed(kette):
        if isinstance(p, ast.Dict):
            for k, v in zip(p.keys, p.values):
                if v is node or any(n is node for n in ast.walk(v)):
                    return k.value if isinstance(k, ast.Constant) else ""
    return ""


def scan() -> list[dict]:
    aus = []
    for pfad in DATEIEN:
        baum = ast.parse(pfad.read_text(encoding="utf-8"))
        doc = set()
        for n in ast.walk(baum):
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body and \
                    isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant):
                doc.add(id(n.body[0].value))

        fehlerarg = set()                                # Textargumente von raise X(...) und HTTPException(detail=...)
        for n in ast.walk(baum):
            ziele = []
            if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and n.exc.args:
                ziele.append(n.exc.args[0])
            if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "HTTPException":
                ziele += [k.value for k in n.keywords if k.arg == "detail"]
            for z in ziele:
                fehlerarg.update(id(m) for m in ast.walk(z))

        def gehen(n, kette, funktion):
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
                funktion = n.name
            if isinstance(n, ast.JoinedStr) or (isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in doc):
                text, namen = vorlage(n)
                ohne = re.sub(r"\{[^}]*\}", " ", text)
                v = verwendung(kette)
                fehlertext = id(n) in fehlerarg and re.search(r"[A-Za-zÄÖÜäöüß]", ohne)
                if deutsch(ohne) or fehlertext:
                    aus.append({"datei": str(pfad.relative_to(ROOT)), "zeile": n.lineno, "funktion": funktion,
                                "schicht": "3" if pfad.name in SCHICHT3 else ("5a" if "core" in pfad.parts else "2"),
                                "verwendung": v, "dict_schluessel": dict_schluessel(kette, n),
                                "platzhalter": " ".join(namen), "vorlage": text})
                return                                   # Teile einer f-Zeichenkette nicht einzeln
            for k in ast.iter_child_nodes(n):
                gehen(k, kette + [n], funktion)
        gehen(baum, [], "")
    return aus


def muster(text: str) -> re.Pattern:
    """Regulärer Ausdruck für alte Ausgaben einer Vorlage; {{ und }} sind literale Klammern, {x…} ein Platzhalter."""
    rx = []
    for t in re.findall(r"\{\{|\}\}|\{[^{}]*\}|[^{}]+|[{}]", text):
        if t == "{{":
            rx.append(re.escape("{"))
        elif t == "}}":
            rx.append(re.escape("}"))
        elif t.startswith("{") and len(t) > 1:
            rx.append("(.+?)")
        else:
            rx.append(re.escape(t))
    return re.compile("".join(rx) + r"\Z", re.S)


def dateiart(name: str) -> str:
    """Laufbezogene Dateinamen zusammenfassen: kb_a_r090_bericht_v2.json -> *_bericht_v2.json."""
    m = re.search(r"_(bericht(_v2)?|fall|status|notiz)\.json$", name)
    return "*" + m.group(0) if m else name


def daten_zaehlen(eintraege: list[dict], daten: Path) -> tuple[collections.Counter, dict]:
    """Übersicht deutscher Texte je (Dateiart, Pfad) und Zuordnung der Migrationsfelder."""
    kandidaten = {feld: [(i, muster(e["vorlage"])) for i, e in enumerate(eintraege) if Path(e["datei"]).name in dateien]
                  for feld, dateien in MIGRATION.items()}
    uebersicht = collections.Counter()
    zuordnung = {feld: collections.Counter() for feld in MIGRATION}
    for p in daten.rglob("*.json"):
        rel = str(p.relative_to(daten))
        if any(t in rel for t in OHNE_DATEN + SCHICHT6) or p.stat().st_size > 20_000_000:
            continue
        try:
            obj = json.loads(p.read_text(encoding="utf-8"))
        except (ValueError, UnicodeDecodeError):
            continue
        art = dateiart(p.name)

        def gehen(o, pfad):
            if isinstance(o, dict):
                for k, v in o.items():
                    gehen(v, f"{pfad}.{k}" if pfad else k)
            elif isinstance(o, list):
                for v in o:
                    gehen(v, pfad + "[]")
            elif isinstance(o, str):
                if deutsch(o):
                    uebersicht[(art, re.sub(r"eintraege\.[^.]+", "eintraege.*", pfad))] += 1
                if (art, pfad) in kandidaten:                # Migrationsfelder: jeder Text zählt, ohne Spracherkennung
                    passend = [i for i, rx in kandidaten[(art, pfad)] if rx.match(o)]
                    z = zuordnung[(art, pfad)]
                    z["gesamt"] += 1
                    if len(passend) == 1:
                        z["eindeutig"] += 1
                        z[f"vorlage {eintraege[passend[0]]['datei'].split('/')[-1]}:{eintraege[passend[0]]['zeile']}"] += 1
                    else:
                        z["mehrdeutig (legacy_text)" if passend else "ohne Vorlage (legacy_text)"] += 1
        gehen(obj, "")
    return uebersicht, zuordnung


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/i18n/meldungsliste.csv")
    ap.add_argument("--daten", type=Path, help="Datenordner (KC_DATEN) für die Zählung des Altbestands")
    a = ap.parse_args()
    e = scan()
    schon = set(json.loads(DE.read_text(encoding="utf-8")).values()) if DE.exists() else set()
    for z in e:
        z["gruppe"] = gruppe(z, schon)
    if a.daten:
        uebersicht, zuordnung = daten_zaehlen(e, a.daten)
        print("Übersicht: gespeicherte deutsche Texte (Dateiart, Pfad), häufigste:")
        for k, n in uebersicht.most_common(40):
            print(f"  {n:6d}  {k[0]}  {k[1]}")
        print("Migrationsfelder (Abschnitt E):")
        for feld, z in zuordnung.items():
            print(f"  {feld[0]} {feld[1]}: " + ", ".join(f"{k} {n}" for k, n in sorted(z.items())))
    with a.csv.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(e[0]))
        w.writeheader()
        w.writerows(e)
    print(f"{len(e)} Meldungstexte -> {a.csv}")
    print("nach Schicht:", dict(collections.Counter(z["schicht"] for z in e)))
    print("nach Gruppe:", dict(collections.Counter(z["gruppe"] for z in e)))
    print("nach Verwendung:", collections.Counter(z["verwendung"].split()[0] for z in e).most_common())


if __name__ == "__main__":
    main()
