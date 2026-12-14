#!/usr/bin/env python3
"""Deutsches Sprachmodul, Schicht 4 (Wertelisten): Schlüssel aus dem geprüften Bogen übernehmen (ADR 0005).

Quelle ist der fachlich geprüfte Bogen docs/i18n/sprachmodul-1-wertelisten.md (Abschnitte A–E). Das Skript liest
dort die Schlüssel und die deutschen Texte und schreibt sie sortiert nach web/klimacheck_web/i18n/de.json.
Schlüssel anderer Schichten in de.json bleiben erhalten. --check meldet Abweichungen, ohne zu schreiben.

    python3 scripts/sprachmodul_schicht4.py --write
    python3 scripts/sprachmodul_schicht4.py --check
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOGEN = ROOT / "docs/i18n/sprachmodul-1-wertelisten.md"
ZIEL = ROOT / "web/klimacheck_web/i18n/de.json"
BEREICHE = ("quantity.", "quantity_group.", "field.", "permission.", "tool.", "evaluation.", "species.", "material.")


def spalten(zeile: str) -> list[str]:
    """Markdown-Tabellenzeile in Zellen; \\| bleibt Teil der Zelle."""
    teile = re.split(r"(?<!\\)\|", zeile.strip())[1:-1]
    return [t.strip().replace("\\|", "|") for t in teile]


def schluessel_aus_bogen(text: str) -> dict[str, str]:
    aus: dict[str, str] = {}

    def setze(k: str, v: str):
        if k in aus and aus[k] != v:
            raise SystemExit(f"Schlüssel doppelt mit verschiedenem Text: {k}")
        aus[k] = v

    abschnitt = ""
    for zeile in text.splitlines():
        if zeile.startswith("## "):
            abschnitt = zeile[3:4]
            continue
        # A: `quantity….` = „Text“ (Titel, Sondertitel, Zusätze, Gruppen)
        for k, v in re.findall(r"`((?:quantity|quantity_group)\.[\w.]+)` = „(.*?)“(?= \||\s*\(| |$)", zeile):
            setze(k, v)
        m = re.match(r"- `(quantity\.\w+\.explanation)`: (.+)$", zeile)
        if m:
            setze(m.group(1), m.group(2).strip())
        if not zeile.startswith("| ") or zeile.startswith("|---"):
            continue
        z = spalten(zeile)
        if abschnitt == "B" and len(z) >= 5 and z[1].startswith("`field."):
            k = z[1].strip("`")
            setze(f"{k}.title", z[2]); setze(f"{k}.short", z[3]); setze(f"{k}.text", z[4])
        elif abschnitt in "CE" and len(z) >= 4 and z[3].startswith("`") and z[3].strip("`").startswith(BEREICHE):
            setze(z[3].strip("`"), z[2])
        elif abschnitt == "D" and len(z) >= 3 and z[2].startswith("`species."):
            setze(z[2].strip("`"), z[1])
    return aus


def zuordnungen(text: str) -> dict:
    """1.0-Kennung → 1.1-Schlüssel aus dem Bogen: B (Feld), C ((Gruppe, Code) → Schlüssel), E (Katalogname)."""
    aus = {"B": {}, "C": {}, "E": {}}
    abschnitt = ""
    for zeile in text.splitlines():
        if zeile.startswith("## "):
            abschnitt = zeile[3:4]
            continue
        if not zeile.startswith("| ") or zeile.startswith("|---"):
            continue
        z = spalten(zeile)
        if abschnitt == "B" and len(z) >= 2 and z[1].startswith("`field."):
            aus["B"][z[0].strip("`")] = z[1].strip("`")
        elif abschnitt == "C" and len(z) >= 4 and "→" in z[1] and z[3].startswith("`"):
            aus["C"][(z[0], z[1].split("→")[0].strip().strip("`"))] = z[3].strip("`")
        elif abschnitt == "E" and len(z) >= 4 and z[3].startswith("`material."):
            aus["E"][z[0].strip("`")] = z[3].strip("`")
    return aus


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--check", action="store_true")
    a = ap.parse_args()
    neu = schluessel_aus_bogen(BOGEN.read_text(encoding="utf-8"))
    alt = json.loads(ZIEL.read_text(encoding="utf-8")) if ZIEL.exists() else {}
    andere = {k: v for k, v in alt.items() if not k.startswith(BEREICHE)}
    soll = dict(sorted({**andere, **neu}.items()))
    if a.check:
        fehlt = sorted(set(soll) - set(alt)); weg = sorted(set(alt) - set(soll))
        anders = sorted(k for k in soll if k in alt and alt[k] != soll[k])
        for name, liste in (("fehlt in de.json", fehlt), ("nicht im Bogen", weg), ("Text weicht ab", anders)):
            for k in liste:
                print(f"{name}: {k}")
        print(f"Schicht 4: {len(neu)} Schlüssel im Bogen; {'synchron' if not (fehlt or weg or anders) else 'NICHT synchron'}")
        return 1 if (fehlt or weg or anders) else 0
    ZIEL.parent.mkdir(parents=True, exist_ok=True)
    ZIEL.write_text(json.dumps(soll, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"geschrieben: {ZIEL.relative_to(ROOT)} ({len(soll)} Schlüssel, davon Schicht 4: {len(neu)})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
