"""Werkzeugübersicht: liest Werkzeuge und Aufrufe aus docs/werkzeuge.md, ergänzt Sprachtexte
und die Rezepte aus den Projektordnern unter KC_DATEN (docs/ablage.md). Impressum aus einer JSON-Datei
(KC_IMPRESSUM)."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

from . import sprachmodul

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core import ablage  # noqa: E402

DOKU = REPO / "docs" / "werkzeuge.md"
SPRACHTEXTE = sprachmodul.ORDNER / "werkzeuge"
HILFE_ANKER = {
    "kurzanleitung.md": "kurzanleitung",
    "anleitung.md": "anleitung",
    "betriebsanleitung.md": "betrieb",
    "netzbetrieb.md": "netzbetrieb",
}
SKRIPTE = "site/gemeinsam/scripts"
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


def _links(text: str, doku: Path, sprache: str, katalog: dict) -> list[dict]:
    links = []
    for titel, ziel in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text):
        pfad = (doku.parent / ziel.partition("#")[0]).resolve()
        anker = HILFE_ANKER.get(pfad.name) if pfad.parent == REPO / "docs/web/de" else None
        admin = pfad.parent == REPO / "docs/web/de" and pfad.name == "adminhilfe.md"
        links.append({
            "text": katalog.get(f"references.{titel}", titel), "ziel": ziel,
            "href": "/hilfe/admin#admin-befehle" if admin else (f"/hilfe#{anker}" if anker else None),
            "sprache": sprache if (anker or admin) and (pfad.parent.with_name(sprache) / pfad.name).is_file() else "de",
        })
    return links


def werkzeuge(doku: Path = DOKU, *, sprache: str = sprachmodul.RUECKFALL) -> list[dict]:
    katalog = sprachmodul.laden(sprache, SPRACHTEXTE)
    gruppen, gruppe, kopf = [], None, None
    for z in doku.read_text(encoding="utf-8").splitlines():
        if z.startswith("## "):
            titel = re.sub(r"^##\s*\d+\.\s*", "", z).strip()
            gruppe = {"titel": katalog.get(f"groups.{titel}", titel), "eintraege": []}
            gruppen.append(gruppe); kopf = None
        elif z.startswith("|") and gruppe is not None:
            c = _zellen(z)
            if kopf is None:
                kopf = c
            elif not set("".join(c)) <= set("-: "):
                d = dict(zip(kopf, c))
                werkzeug = d.get("Werkzeug", c[0])
                name = werkzeug.replace("`", "")
                zweck = d.get("Zweck", d.get("Befund", ""))
                gruppe["eintraege"].append({
                    "werkzeug": katalog.get(f"titles.{name}", werkzeug),
                    "zweck": katalog.get(f"purposes.{name}", zweck),
                    "aufrufe": re.findall(r"`([^`]+)`", d.get("Standardaufruf", "")),
                    "aufruf_text": d.get("Standardaufruf", ""),
                    "doku": _links(d.get("Doku", ""), doku, sprache, katalog)})
    return [g for g in gruppen if g["eintraege"]]


def daten_wurzel() -> Path:
    return ablage.wurzel()


def _rezept(f: Path, art: str, wurzel: Path) -> dict | None:
    try:
        r = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return None
    if not isinstance(r, dict):
        return None
    projekt = f.relative_to(wurzel / "projekte").parts[0]
    py = ".venv/bin/python"
    if art == "projekt":
        aufrufe = [f"{py} {SKRIPTE}/projekt.py {projekt} status",
                   f"{py} {SKRIPTE}/projekt.py {projekt} faelle --trocken",
                   f"{py} {SKRIPTE}/projekt.py {projekt} faelle"]
        name, inx, ziel = projekt, None, r.get("batch") or f"{projekt}_projekt"
    else:
        laeufer = f"{SKRIPTE}/{art}_bauen.py"
        aufrufe = [f"{py} {laeufer} {f} --trocken", f"{py} {laeufer} {f}"]
        name, inx = r.get("name", f.stem), r.get("inx")
        ziel = r.get("ziel") or ("paket" if art == "standort" else None)
    return {"datei": f"daten:{f.relative_to(wurzel)}", "projekt": projekt, "name": name, "art": art,
            "titel": r.get("titel"), "inx": inx, "ziel": ziel, "aufrufe": aufrufe}


def rezepte(wurzel: Path | None = None) -> list[dict]:
    """Projekt-, Standort- und Antriebsrezepte je Projekt (projekt.json, basis/standort.json, klima/*.json)."""
    w = wurzel or daten_wurzel()
    out = []
    for p in sorted(x for x in (w / "projekte").glob("*") if x.is_dir()):
        kand = [(p / "projekt.json", "projekt"), (p / "basis" / "standort.json", "standort")]
        kand += [(f, "antrieb") for f in sorted((p / "klima").glob("*.json"))]
        for f, art in kand:
            if f.is_file() and (e := _rezept(f, art, w)):
                out.append(e)
    return out


def impressum_pfad() -> Path:
    return Path(os.environ.get("KC_IMPRESSUM", "~/.config/klimacheck/impressum.json")).expanduser()


def impressum(pfad: Path | None = None) -> dict:
    p = pfad or impressum_pfad()
    if not p.exists():
        return {}
    d = json.loads(p.read_text(encoding="utf-8"))
    return {k: str(d[k]) for k in IMPRESSUM_FELDER if d.get(k)}
