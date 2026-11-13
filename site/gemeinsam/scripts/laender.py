"""Quellenrezepte der Länder (site/gemeinsam/laender/<land>.json) lesen.

Die Adapter (land_he.py, land_nrw.py) und ihre Module holen Dienstadressen, Featuretypen und
Kachelmuster von hier statt aus dem Code; Lizenz und Beleg stehen je Quelle im Rezept.
Prüfen gegen die Dienste: laender_pruefen.py.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

ORDNER = Path(__file__).resolve().parents[1] / "laender"
PFLICHT = ("land", "name", "stelle", "adapter", "geprueft", "quellen")
QUELLE_PFLICHT = ("art", "titel", "lizenz", "beleg")


@lru_cache(maxsize=None)
def lade(land: str) -> dict:
    p = ORDNER / f"{land.lower()}.json"
    if not p.exists():
        raise SystemExit(f"kein Quellenrezept für Land {land!r} ({p}); vorhanden: {verfuegbar()}")
    r = json.loads(p.read_text(encoding="utf-8"))
    fehlen = [k for k in PFLICHT if k not in r]
    fehlen += [f"{q}.{k}" for q, d in r["quellen"].items() for k in QUELLE_PFLICHT if k not in d]
    if fehlen:
        raise SystemExit(f"{p.name}: Felder fehlen: {fehlen}")
    return r


def quelle(land: str, name: str) -> dict:
    q = lade(land)["quellen"].get(name)
    if q is None or not q.get("url"):
        raise SystemExit(f"{land}: Quelle {name!r} ohne Adresse im Rezept (Status: {q and q.get('status')})")
    return q


def url(land: str, name: str) -> str:
    return quelle(land, name)["url"]


def verfuegbar() -> list[str]:
    return sorted(p.stem for p in ORDNER.glob("*.json"))
