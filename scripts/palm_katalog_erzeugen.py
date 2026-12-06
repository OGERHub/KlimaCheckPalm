#!/usr/bin/env python3
"""PALM-Parameter- und Ausgabekatalog aus der Dokumentationsdatenbank eines PALM-Quellbaums erzeugen.

    .venv/bin/python scripts/palm_katalog_erzeugen.py --palm <PALM-Quellbaum> [--ziel DATEI] [--pruefen]

Liest packages/palm/model/docs/content/data/namelists/*.yml (Parameter je Namelist) und
output_quantities/output_quantities.yml (Ausgabegrößen) sowie die Tabelle der Oberflächenausgabe in der
Beschreibung von data_output_surf (namelists/surface_data_output_parameters.yml). Schreibt
core/klimacheck_core/palm_katalog.json: Herkunft (PALM-Version aus VERSION, Name des Quellbaums, Prüfsumme je
gelesener Datei), Parameter mit Kategorie, Typ, Form, Vorgabe und Kurzbeschreibung, Ausgabegrößen mit Modul,
Form, Einheit, Beschreibung und Hinweis. Ohne Zeitstempel: dieselben Quellen ergeben dieselbe Datei.
--pruefen schreibt nichts und meldet, ob die vorhandene Datei zum Quellbaum passt (Rückgabe 1 sonst).

Die Texte stammen aus PALM (GPLv3, Leibniz Universität Hannover); KlimaCheck steht unter AGPLv3.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
ZIEL = REPO / "core/klimacheck_core/palm_katalog.json"
DOKU = Path("packages/palm/model/docs/content/data")


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _text(x) -> str:
    return " ".join(str(x or "").split())


def _vorgabe(eintrag: dict):
    d = eintrag.get("default")
    wert = d.get("value") if isinstance(d, dict) else d
    return json.loads(json.dumps(wert, default=str))


def parameter(namelists: Path) -> dict:
    aus = {}
    for f in sorted(namelists.glob("*.yml")):
        daten = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
        aus[f.stem] = {name: {"kategorie": e.get("category"), "typ": e.get("type"), "form": e.get("shape"),
                              "vorgabe": _vorgabe(e),
                              "kurz": _text((e.get("description") or {}).get("short"))}
                       for name, e in sorted(daten.items()) if isinstance(e, dict)}
    return aus


def ausgabe(datei: Path) -> dict:
    daten = yaml.safe_load(datei.read_text(encoding="utf-8"))
    return {name: {"module": list(e.get("scope") or []), "formen": list(e.get("type") or []),
                   "einheit": _text(e.get("si-unit")), "kurz": _text(e.get("description")),
                   "hinweis": _text(e.get("remarks"))}
            for name, e in sorted(daten.items())}


def flaechenausgabe(datei: Path) -> dict:
    """Tabelle „Quantity name | Meaning | SI-Unit“ in der Beschreibung von data_output_surf."""
    lang = yaml.safe_load(datei.read_text(encoding="utf-8"))["data_output_surf"]["description"]["long"]
    aus = {}
    for zeile in lang.splitlines():
        teile = [t.strip() for t in zeile.strip().strip("|").split("|")]
        if len(teile) == 3 and teile[0] and not teile[0].startswith((":", "Quantity")):
            aus[teile[0]] = {"kurz": _text(teile[1]), "einheit": _text(teile[2])}
    return dict(sorted(aus.items()))


def erzeugen(palm: Path) -> dict:
    doku = palm / DOKU
    nl, oq = doku / "namelists", doku / "output_quantities/output_quantities.yml"
    sdo = nl / "surface_data_output_parameters.yml"
    dateien = [*sorted(nl.glob("*.yml")), oq]
    return {
        "quelle": {"palm_version": (palm / "VERSION").read_text(encoding="utf-8").strip(),
                   "quellbaum": palm.name, "lizenz": "PALM: GNU GPLv3 (Leibniz Universität Hannover)",
                   "erzeugt_mit": "scripts/palm_katalog_erzeugen.py",
                   "dateien": {str(f.relative_to(palm)): _sha(f) for f in dateien}},
        "parameter": parameter(nl), "ausgabe": ausgabe(oq), "flaechenausgabe": flaechenausgabe(sdo),
    }


def text(katalog: dict) -> str:
    return json.dumps(katalog, ensure_ascii=False, indent=1, sort_keys=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--palm", type=Path, required=True, help="PALM-Quellbaum (mit VERSION und packages/)")
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    ap.add_argument("--pruefen", action="store_true", help="nur vergleichen, nichts schreiben")
    a = ap.parse_args()
    neu = text(erzeugen(a.palm.expanduser().resolve()))
    if a.pruefen:
        gleich = a.ziel.exists() and a.ziel.read_text(encoding="utf-8") == neu
        print(f"{a.ziel}: {'passt zum Quellbaum' if gleich else 'weicht vom Quellbaum ab'}")
        return 0 if gleich else 1
    a.ziel.write_text(neu, encoding="utf-8")
    k = json.loads(neu)
    print(f"{a.ziel}: PALM {k['quelle']['palm_version']}, {sum(map(len, k['parameter'].values()))} Parameter in "
          f"{len(k['parameter'])} Namelists, {len(k['ausgabe'])} Ausgabegrößen, "
          f"{len(k['flaechenausgabe'])} Oberflächengrößen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
