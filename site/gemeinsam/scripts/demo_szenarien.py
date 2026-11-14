#!/usr/bin/env python3
"""Szenarien des Demonstrationsfalls (Studie C, Softwareartikel) im Projekt opendata_steinmuehle anlegen.

Der Demonstrationsfall nutzt nur offene Daten (Projekt opendata_steinmuehle: HVBG LoD2, OSM,
Nachdigitalisierung), damit Dritte ihn nachbauen können. Die Maßnahmen liegen in der größten
gebäudefreien Fläche des (provisorischen) Hofpolygons `eingaben/hof_steinmuehle.geojson`, ermittelt am
14.11.2026 aus `paket/gebaeude_hoehe_m.tif`: x 482889–482942, y 5624316–5624363 (EPSG:25832). Der Hof ist
dort im Paket durchgehend `pflaster_standard` (nicht kartierter Standardbelag), Ist ist also ein
gepflasterter Hof. Jede Variante prüft eine Maßnahmenart, die Burntest F1 (Eingabetreue) braucht:

  dc_entsiegelung  Belag: 40 × 35 m Pflaster → Rasen
  dc_hell          Belag: dieselbe Fläche Pflaster → Beton (Albedo 0,25 → 0,35)
  dc_baeume        sechs Bäume Stufe 2 (12 m, Kronenansatz 3 m, Kronenradius 4 m, Dichte mittel)
  dc_gruendach     Dachbegrünung extensiv, Anteil 1, auf allen Gebäuden im Hofpolygon
  dc_kombi         Entsiegelung + Bäume

Die Maße sind Festlegungen für die Demonstration, keine Planung. Vorhandene Szenarien bleiben, außer mit
--ersetzen; die Namen werden in `varianten` von projekt.json eingetragen.

  $PY site/gemeinsam/scripts/demo_szenarien.py --trocken
  $PY site/gemeinsam/scripts/demo_szenarien.py [--projekt opendata_steinmuehle] [--ersetzen]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

HIER = Path(__file__).resolve().parent
REPO = HIER.parents[2]
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(REPO / "core"))
import daten  # noqa: E402
from klimacheck_core.szenario import pruefe_massnahme  # noqa: E402

FLAECHE = [482895.0, 5624322.0, 482935.0, 5624357.0]          # in der gebäudefreien Fläche, 3–6 m Rand
HOF = [482862.0, 5624285.0, 482962.0, 5624385.0]              # Hofpolygon (provisorisch, 100 × 100 m)
BAEUME = [(x, y) for y in (5624326.0, 5624352.0) for x in (482899.0, 482915.0, 482931.0)]


def _baeume() -> list[dict]:
    return [{"typ": "baum", "x": x, "y": y, "hoehe": 12.0, "kronenansatz": 3.0, "kronenradius": 4.0,
             "dichte": "mittel"} for x, y in BAEUME]


SZENARIEN = {
    "dc_entsiegelung": [{"typ": "belag", "material": "rasen", "rechteck": FLAECHE}],
    "dc_hell": [{"typ": "belag", "material": "beton", "rechteck": FLAECHE}],
    "dc_baeume": _baeume(),
    "dc_gruendach": [{"typ": "dachgruen", "anteil": 1.0, "art": "extensiv", "rechteck": HOF}],
    "dc_kombi": [{"typ": "belag", "material": "rasen", "rechteck": FLAECHE}] + _baeume(),
}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--projekt", default="opendata_steinmuehle")
    ap.add_argument("--ersetzen", action="store_true", help="vorhandene Szenarien dieses Namens überschreiben")
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args(argv)
    katalog = json.loads((REPO / "core" / "klimacheck_core" / "materialkatalog_v0_1.json").read_text(encoding="utf-8"))
    pd = daten.projekt(a.projekt)
    pj = pd / "projekt.json"
    if not pj.exists():
        print(f"{pj} fehlt", file=sys.stderr)
        return 2
    vd = pd / "varianten"
    jetzt = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for name, mm in SZENARIEN.items():
        for m in mm:
            pruefe_massnahme(m, katalog)
        ziel = vd / f"{name}.json"
        if ziel.exists() and not a.ersetzen:
            print(f"bleibt: {ziel}")
            continue
        print(f"{'würde schreiben' if a.trocken else 'schreibe'}: {ziel} ({len(mm)} Maßnahmen)")
        if not a.trocken:
            vd.mkdir(parents=True, exist_ok=True)
            ziel.write_text(json.dumps({"name": name, "basis": a.projekt, "kopie_von": "ist", "erstellt": jetzt,
                                        "quelle": "site/gemeinsam/scripts/demo_szenarien.py",
                                        "massnahmen": mm}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    r = json.loads(pj.read_text(encoding="utf-8"))
    neu = [n for n in SZENARIEN if n not in r.setdefault("varianten", [])]
    if neu:
        print(f"{'würde eintragen' if a.trocken else 'trage ein'} in {pj}: {', '.join(neu)}")
        if not a.trocken:
            r["varianten"] += neu
            pj.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
