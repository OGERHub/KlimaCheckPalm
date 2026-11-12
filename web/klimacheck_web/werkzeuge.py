"""Werkzeugübersicht für die Weboberfläche: liest die Tabellen aus docs/werkzeuge.md (einzige Quelle)
und die Rezepte aus site/gemeinsam/rezepte. Impressum aus einer JSON-Datei (KC_IMPRESSUM)."""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DOKU = REPO / "docs" / "werkzeuge.md"
REZEPTE = REPO / "site" / "gemeinsam" / "rezepte"
IMPRESSUM_FELDER = ("name", "web", "kontakt")


def _zellen(zeile: str) -> list[str]:
    # Tabellenzeile an | trennen, aber nicht innerhalb von `Code`
    teile, akt, code = [], "", False
    for ch in zeile.strip().strip("|"):
        if ch == "`":
            code = not code
        if ch == "|" and not code:
            teile.append(akt.strip()); akt = ""
        else:
            akt += ch
    teile.append(akt.strip())
    return teile


def _links(text: str) -> list[dict]:
    return [{"text": t, "ziel": z} for t, z in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text)]


def werkzeuge(doku: Path = DOKU) -> list[dict]:
    gruppen, gruppe, kopf = [], None, None
    for z in doku.read_text(encoding="utf-8").splitlines():
        if z.startswith("## "):
            gruppe = {"titel": re.sub(r"^##\s*\d+\.\s*", "", z).strip(), "eintraege": []}
            gruppen.append(gruppe); kopf = None
        elif z.startswith("|") and gruppe is not None:
            c = _zellen(z)
            if kopf is None:
                kopf = c
            elif not set("".join(c)) <= set("-: "):
                d = dict(zip(kopf, c))
                gruppe["eintraege"].append({
                    "werkzeug": d.get("Werkzeug", c[0]), "zweck": d.get("Zweck", ""),
                    "aufrufe": re.findall(r"`([^`]+)`", d.get("Standardaufruf", "")),
                    "aufruf_text": d.get("Standardaufruf", ""), "doku": _links(d.get("Doku", ""))})
    return [g for g in gruppen if g["eintraege"]]


def rezepte(ordner: Path = REZEPTE) -> list[dict]:
    out = []
    for f in sorted(ordner.glob("*.json")):
        try:
            r = json.loads(f.read_text(encoding="utf-8"))
        except ValueError:
            continue
        rel = f.relative_to(REPO)
        art = "antrieb" if "station" in r else "standort"      # antrieb_bauen.PFLICHT enthält "station"
        laeufer = f"site/gemeinsam/scripts/{art}_bauen.py"
        out.append({"datei": str(rel), "name": r.get("name", f.stem), "art": art, "inx": r.get("inx"),
                    "ziel": r.get("ziel"),
                    "aufrufe": [f".venv/bin/python {laeufer} {rel} --trocken", f".venv/bin/python {laeufer} {rel}"]})
    return out


def impressum_pfad() -> Path:
    return Path(os.environ.get("KC_IMPRESSUM", "~/.config/klimacheck/impressum.json")).expanduser()


def impressum(pfad: Path | None = None) -> dict:
    p = pfad or impressum_pfad()
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    return {k: str(d[k]) for k in IMPRESSUM_FELDER if d.get(k)}
