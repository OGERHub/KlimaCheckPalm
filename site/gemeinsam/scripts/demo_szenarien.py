#!/usr/bin/env python3
"""Szenarien des Demonstrationsfalls (Studie C, Softwareartikel) im Projekt opendata_steinmuehle anlegen.

Der Demonstrationsfall nutzt nur offene Daten (Projekt opendata_steinmuehle: HVBG LoD2, OSM,
Nachdigitalisierung), damit Dritte ihn nachbauen können. Alle Maßnahmen sind synthetisch gesetzt (nichts
digitalisiert): je Maßnahmenart eine Variante für Burntest F1 (Eingabetreue) und eine Gesamtvariante mit
allen Arten. Lagen (EPSG:25832) aus `paket/gebaeude_hoehe_m.tif`, ermittelt am 14.11.2026: größte
gebäudefreie Fläche im (provisorischen) Hofpolygon x 482889–482942, y 5624316–5624363; dort ist der Hof
durchgehend `pflaster_standard`. Gebäude im Hof: kleiner Schuppen x 482864–482872, y 5624287–5624297
(2,9 m, 40 Zellen, Hüllrechteck ohne andere Gebäude), Flachbau um (482876,8 / 5624311,4) mit 5,6 m,
Gebäude x 482890–482917, y 5624271–5624304.

  dc_entsiegelung  Belag: 40 × 35 m Pflaster → Rasen
  dc_hell          Belag: dieselbe Fläche Pflaster → Beton (Albedo 0,25 → 0,35)
  dc_baeume        sechs Bäume Stufe 2 (12 m, Kronenansatz 3 m, Kronenradius 4 m, Dichte mittel)
  dc_kombi         Entsiegelung + Bäume
  dc_hecke         Zellvegetation Stufe 1: Hecke 1,5 m, Streifen 46 × 2 m am Südrand der Fläche
  dc_palmbaum      PALM-Baum Stufe 3: Linde (Tilia) mit Werten aus Baumbibliothek bzw. palm_csd
  dc_entfernen     zwei Bäume Stufe 2 und ein PALM-Baum setzen, einen Baum und den PALM-Baum wieder entfernen
  dc_gruendach     Dachbegrünung extensiv, Anteil 1, alle Gebäude im Hofpolygon
  dc_fassade       Fassadenbegrünung Anteil 0,3, beide Geschosse, ein Gebäude
  dc_neubau        Pavillon 6 × 20 m, 6 m hoch (Gebäudetyp nach Katalogvorgabe)
  dc_abriss        Schuppen abreißen, Fläche wird Rasen
  dc_aufstockung   Flachbau um ein Geschoss auf 8,6 m (ganzes zusammenhängendes Gebäude)
  dc_alle          alle Arten zusammen (ohne die Entfernen-Probe), Reihenfolge Gebäude → Boden → Pflanzen → Grün

Gerechnet (in `varianten` von projekt.json) werden nur die Varianten des Artikels: dc_entsiegelung, dc_baeume,
dc_kombi, dc_alle. Die übrigen Einzelvarianten dienen nur dem Eingabetest (Burntest F1, ohne PALM, Sekunden je
Variante) und zeigen dort, welche Maßnahmenart einen Fehler hat; dc_alle allein könnte das nicht.

Die Maße sind Festlegungen für die Demonstration, keine Planung. Vorhandene Szenarien bleiben, außer mit
--ersetzen. PALM-Bäume werden nur geprüft,
wenn palm_csd importierbar ist (KC_PALM_CSD, auf hal2).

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
HECKE = [482889.0, 5624316.0, 482935.0, 5624318.0]            # Südrand der freien Fläche, außerhalb FLAECHE
PALMBAUM = (482892.0, 5624340.0)                              # Weststreifen der freien Fläche
PAVILLON = [482936.0, 5624330.0, 482942.0, 5624350.0]         # Oststreifen der freien Fläche
SCHUPPEN = [482864.0, 5624287.0, 482872.0, 5624297.0]         # Hüllrechteck, keine anderen Gebäude darin
FLACHBAU = (482876.8, 5624311.4)                              # Gebäudezelle, 5,6 m
FASSADE = [482890.0, 5624271.0, 482917.0, 5624304.0]


def _baum(x: float, y: float) -> dict:
    return {"typ": "baum", "x": x, "y": y, "hoehe": 12.0, "kronenansatz": 3.0, "kronenradius": 4.0,
            "dichte": "mittel"}


def _baeume() -> list[dict]:
    return [_baum(x, y) for x, y in BAEUME]


ENTSIEGELUNG = {"typ": "belag", "material": "rasen", "rechteck": FLAECHE}
HECKE_M = {"typ": "vegetation_zellen", "art": "hecke", "hoehe": 1.5, "rechteck": HECKE}
PALM_M = {"typ": "palm_baum", "gattung": "Tilia", "x": PALMBAUM[0], "y": PALMBAUM[1]}
DACH_M = {"typ": "dachgruen", "anteil": 1.0, "art": "extensiv", "rechteck": HOF}
FASSADE_M = {"typ": "fassadengruen", "anteil": 0.3, "geschoss": "beide", "rechteck": FASSADE}
NEUBAU_M = {"typ": "gebaeude", "hoehe": 6.0, "rechteck": PAVILLON}
ABRISS_M = {"typ": "abriss", "material": "rasen", "rechteck": SCHUPPEN}
AUFSTOCKUNG_M = {"typ": "gebaeude_aendern", "x": FLACHBAU[0], "y": FLACHBAU[1], "hoehe": 8.6}

SZENARIEN = {
    "dc_entsiegelung": [ENTSIEGELUNG],
    "dc_hell": [{"typ": "belag", "material": "beton", "rechteck": FLAECHE}],
    "dc_baeume": _baeume(),
    "dc_gruendach": [DACH_M],
    "dc_kombi": [ENTSIEGELUNG] + _baeume(),
    "dc_hecke": [HECKE_M],
    "dc_palmbaum": [PALM_M],
    "dc_entfernen": [_baum(482915.0, 5624340.0), _baum(482925.0, 5624340.0), dict(PALM_M),
                     {"typ": "baum_entfernen", "x": 482925.0, "y": 5624340.0},
                     {"typ": "palm_baum_entfernen", "x": PALMBAUM[0], "y": PALMBAUM[1]}],
    "dc_fassade": [FASSADE_M],
    "dc_neubau": [NEUBAU_M],
    "dc_abriss": [ABRISS_M],
    "dc_aufstockung": [AUFSTOCKUNG_M],
    "dc_alle": [ABRISS_M, NEUBAU_M, AUFSTOCKUNG_M, ENTSIEGELUNG, HECKE_M] + _baeume() + [PALM_M, DACH_M, FASSADE_M],
}
RECHNEN = ("dc_entsiegelung", "dc_baeume", "dc_kombi", "dc_alle")     # in projekt.json; die übrigen nur für F1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--projekt", default="opendata_steinmuehle")
    ap.add_argument("--ersetzen", action="store_true", help="vorhandene Szenarien dieses Namens überschreiben")
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args(argv)
    from klimacheck_core.standort import lade_katalog
    katalog = lade_katalog()
    pd = daten.projekt(a.projekt)
    pj = pd / "projekt.json"
    if not pj.exists():
        print(f"{pj} fehlt", file=sys.stderr)
        return 2
    vd = pd / "varianten"
    jetzt = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for name, mm in SZENARIEN.items():
        for m in mm:
            try:
                pruefe_massnahme(m, katalog)
            except ModuleNotFoundError as e:                  # palm_csd fehlt (nicht auf hal2)
                print(f"  {name}: {m['typ']} nicht geprüft ({e.name} fehlt)")
        # Erfassungsregeln gegen den Ist-Stand vor dem Schreiben (creu 28.12.2026)
        try:
            from klimacheck_core.standort import erfassung_pruefen, lade_paket
            from klimacheck_core.szenario import anwenden
            ist = lade_paket(pd / "paket")
            erfassung_pruefen(anwenden(ist, mm, katalog)[0], katalog, ist)
        except ModuleNotFoundError as e:                      # palm_csd fehlt (nicht auf hal2)
            print(f"  {name}: Erfassungsregeln nicht geprüft ({e.name} fehlt)")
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
    alt = r.setdefault("varianten", [])
    soll = [n for n in alt if n not in SZENARIEN or n in RECHNEN] + [n for n in RECHNEN if n not in alt]
    if soll != alt:
        print(f"{'würde setzen' if a.trocken else 'setze'} varianten in {pj}: {', '.join(soll)} "
              f"(nur Eingabetest: {', '.join(n for n in SZENARIEN if n not in RECHNEN)})")
        if not a.trocken:
            r["varianten"] = soll
            pj.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
