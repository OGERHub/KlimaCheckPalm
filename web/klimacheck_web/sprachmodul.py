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
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path

ORDNER = Path(__file__).with_name("i18n")
RUECKFALL = "de"
VOLLSTAENDIG = ("de", "en")                # Sprachen, deren Schlüsselmenge exakt der deutschen entsprechen muss
NAME = re.compile(r"[a-z][a-z0-9_]*\Z")
SPRACHCODE = re.compile(r"[A-Za-z]{2,8}(?:-[A-Za-z0-9]{1,8})*\Z")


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
    daten = json.loads(pfad.read_text(encoding="utf-8"), object_pairs_hook=paare)
    if not isinstance(daten, dict) or not all(isinstance(text, str) for text in daten.values()):
        raise ValueError(f"{pfad.name}: Sprachdatei muss ein Objekt mit Textwerten sein")
    return daten


@lru_cache(maxsize=64)
def _lade_version(pfad: Path, _version: tuple) -> dict:
    return _lade(pfad)


def laden(sprache: str, ordner: Path | None = None) -> dict:
    if not SPRACHCODE.fullmatch(sprache):
        return {}
    pfad = (ORDNER if ordner is None else ordner) / f"{sprache}.json"
    try:
        stand = pfad.stat()
        return _lade_version(pfad, (stand.st_ino, stand.st_size, stand.st_mtime_ns, stand.st_ctime_ns))
    except FileNotFoundError:
        return {}


def sprachen(ordner: Path | None = None) -> dict[str, str]:
    """Lesbare Sprachdateien und ihre Namen für die Sprachauswahl."""
    ordner = ORDNER if ordner is None else ordner
    auswahl = {}
    for pfad in sorted(ordner.glob("*.json")):
        code = pfad.stem
        if not SPRACHCODE.fullmatch(code) or not pfad.is_file():
            continue
        try:
            katalog = laden(code, ordner)
        except (OSError, ValueError):
            continue
        auswahl[code] = katalog.get("language.name", "").strip() or code
    return auswahl


def text(schluessel: str, params: dict | None = None, sprache: str = RUECKFALL, ordner: Path | None = None) -> str:
    """Text in der gewählten Sprache, sonst Deutsch; KeyError, wenn auch Deutsch den Schlüssel nicht hat."""
    vorlage = laden(sprache, ordner).get(schluessel)
    if vorlage is None:
        vorlage = laden(RUECKFALL, ordner)[schluessel]
    return vorlage.format_map(params or {})


def meldungstext(code: str, params: dict, sprache: str = RUECKFALL) -> str:
    """Öffentliche Parameter zur Anzeige formatieren, ohne die Fachwerte zu verändern."""
    katalog = {**laden(RUECKFALL), **laden(sprache)}

    def beschriftung(wert):
        return katalog.get(f"ui.message_value.{wert}", katalog.get(f"tool.{wert}", wert))

    def feldtitel(feld):
        return katalog.get(f"field.{feld}.title", katalog.get(f"ui.field_title.{feld}", feld))

    anzeige = {key: ", ".join(str(beschriftung(e) if key == "allowed" else e) for e in value)
               if isinstance(value, list) else value
               for key, value in params.items()}
    for key in ("intervention_kind", "tree_kind", "tool"):
        if key in anzeige:
            anzeige[key] = beschriftung(anzeige[key])
    for key, prefix, suffix in (("permission", "permission.", ""), ("resource", "resource.", ""),
                                ("material", "material.", ".label"),
                                ("reserved_name", "ui.message_value.", ""), ("section", "ui.recipe_section.", "")):
        if key in anzeige:
            wert = anzeige[key]
            anzeige[key] = katalog.get(f"{prefix}{wert}{suffix}", wert)
    if "selection" in anzeige:
        auswahl = params["selection"]
        kind, wert = auswahl["kind"], auswahl["code"]
        schluessel = f"quantity.{wert}.title" if kind == "quantity" else f"evaluation.{wert}"
        anzeige["selection"] = katalog.get(schluessel, wert)
    if "allowed" in params and "value" in params and params["value"] in params["allowed"]:
        anzeige["value"] = beschriftung(params["value"])
    if "max" in anzeige and anzeige["max"] is None:
        anzeige["max"] = "∞"
    if code == "msg.results.no_output_at_time":
        minuten = round(params["local_time_h"] * 60) % (24 * 60)
        anzeige["local_time_h"] = f"{minuten // 60:02d}:{minuten % 60:02d}"
    if "field" in anzeige:
        anzeige["field"] = feldtitel(params["field"])
    if code in ("msg.case_build.tree_incomplete", "msg.case_build.palm_tree_fields_missing"):
        anzeige["fields"] = ", ".join(feldtitel(feld) for feld in params["fields"])
    if code == "msg.batch.overview_item_invalid":
        anzeige["kind"] = beschriftung(params["kind"])
    if "floor" in anzeige:
        anzeige["floor"] = beschriftung(params["floor"])
    if "vegetation_type" in anzeige:
        typ = params["vegetation_type"]
        anzeige["vegetation_type"] = katalog.get(f"value.vegetation_type.{typ}", typ)
    if "findings" in params:
        anzeige["findings"] = "\n".join(
            "  " + meldungstext(befund["code"], befund["params"], sprache)
            for befund in params["findings"]
        )
    return text(code, anzeige, sprache)


def wartetext(status: dict, sprache: str = RUECKFALL) -> str:
    meldungen = status.get("reasons") or ([status["message"]] if status.get("message") else [])
    texte = [meldungstext(m["code"], m["params"], sprache) for m in meldungen]
    # Sätze mit Schlusszeichen nicht noch mit „;“ verbinden (creu 24.12.2026: kein „.;“)
    return "".join(t + ("" if i == len(texte) - 1 else " " if t.rstrip().endswith((".", "!", "?")) else "; ")
                   for i, t in enumerate(texte)) or status.get("hinweis", "")


def zahl_anzeige(wert, sprache=RUECKFALL):
    """Zahl für Hinweistexte in der Sprache der Oberfläche (creu 24.12.2026): ganze Werte ohne Nachkomma (4500 statt
    4500.0), sonst die gespeicherten Stellen, im Deutschen mit Dezimalkomma. Andere Werte bleiben unverändert."""
    if isinstance(wert, bool) or not isinstance(wert, float):
        return wert
    t = str(int(wert)) if wert.is_integer() else repr(wert)
    return t.replace(".", ",") if sprache == "de" else t


def fallanpassungstexte(fall, sprache=RUECKFALL) -> list[str]:
    from klimacheck_core.palm_treiber import fallanpassungen

    return [meldung["text"]["de"] if meldung["code"] == "legacy_text"
            else meldungstext(meldung["code"], {k: zahl_anzeige(v, sprache) for k, v in meldung["params"].items()},
                              sprache)
            for meldung in fallanpassungen(fall)]


def kommandozeilensprache(angabe: str | None = None) -> str:
    """Sprache für Kommandozeile und Shellprotokolle: --sprache, sonst KC_SPRACHE, sonst Deutsch."""
    import os
    wahl = angabe or os.environ.get("KC_SPRACHE") or RUECKFALL
    return wahl if wahl in sprachen() else RUECKFALL


# Oberflächensprache der laufenden Webanfrage (Middleware in server.py). Prozesse, die eine Webanfrage startet
# (Fallbau, Lauf, Ablage, OpenData-Import), schreiben ihre Logs in dieser Sprache (Festlegung 05.12.2026, Weg 1).
ANFRAGE: ContextVar[str | None] = ContextVar("kc_anfragesprache", default=None)


def startsprache() -> str:
    """Sprache für einen gestarteten Prozess: Sprache der Webanfrage, sonst KC_SPRACHE, sonst Deutsch."""
    return kommandozeilensprache(ANFRAGE.get())


def mit_sprache(umgebung: dict | None = None, sprache: str | None = None) -> dict:
    """Prozessumgebung mit KC_SPRACHE (angegebene Sprache, sonst startsprache())."""
    import os
    env = dict(os.environ if umgebung is None else umgebung)
    env["KC_SPRACHE"] = kommandozeilensprache(sprache) if sprache else startsprache()
    return env


def argv_sprache(argv=None) -> str:
    """Sprache für Hilfetexte, bevor argparse läuft: --sprache X in argv, sonst KC_SPRACHE, sonst Deutsch."""
    import sys
    a = list(sys.argv[1:] if argv is None else argv)
    for i, x in enumerate(a):
        if x == "--sprache" and i + 1 < len(a):
            return kommandozeilensprache(a[i + 1])
        if x.startswith("--sprache="):
            return kommandozeilensprache(x.split("=", 1)[1])
    return kommandozeilensprache()


def main(argv=None) -> int:
    """Text für Shellskripte: python -m klimacheck_web.sprachmodul [--sprache en] <schlüssel> [name=wert …]"""
    import argparse
    s = argv_sprache(argv)
    ap = argparse.ArgumentParser(description=text("cli.help.sprachmodul", sprache=s))
    ap.add_argument("--sprache", help=text("cli.help.language", sprache=s))
    ap.add_argument("schluessel", help=text("cli.help.key", sprache=s))
    ap.add_argument("params", nargs="*", help=text("cli.help.params", sprache=s))
    a = ap.parse_args(argv)
    params = dict(p.split("=", 1) for p in a.params)
    print(text(a.schluessel, params, kommandozeilensprache(a.sprache)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
