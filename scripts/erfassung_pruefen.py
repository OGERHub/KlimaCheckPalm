#!/usr/bin/env python3
"""Erfassungsregeln für alle Projekte und Szenarien einer Datenwurzel prüfen, nur lesend (creu 28.12.2026, Teil B1).

Dieselbe Prüfung wie beim Speichern (klimacheck_core.standort.erfassungsbefunde): Stamm am Boden im Gebäude oder auf
dichtem Belag, Dachbaum ohne intensives Gründach oder über 10 m, Fensteroptik; dazu Hinweise auf Beläge ohne Angabe
offen/dicht. Liste je Modell: Szenario, Baum, Ort, Belag, Verstoß. Schreibt nichts in die Datenwurzel.

    python3 scripts/erfassung_pruefen.py --daten <KC_DATEN> [--csv <Datei außerhalb der Datenwurzel>]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(WURZEL / "core")]

from klimacheck_core.standort import belag_klasse, erfassungsbefunde, lade_katalog, lade_paket, welt_zu_modell  # noqa: E402
from klimacheck_core.szenario import anwenden  # noqa: E402

SPALTEN = ["modell", "titel", "szenario", "baum", "x_m", "y_m", "belag", "pavement_type", "klasse", "befund", "art"]


def _belag(s, katalog, x, y):
    u, v = welt_zu_modell(s, x, y)
    ze, sp = s.form[0] - 1 - int(v // s.zelle), int(u // s.zelle)
    if not (0 <= ze < s.form[0] and 0 <= sp < s.form[1]):
        return "", "", ""
    if s.gebaeude_hoehe[ze, sp] > 0:
        return "Gebäude", "", ""
    code = int(s.boden_code[ze, sp])
    m = ((s.materialien or {}).get("boden") or {}).get(str(code))
    if m is None:
        km = katalog["materialien"].get(str(code)) or {}
        name, pt = km.get("name", str(code)), (km.get("palm") or {}).get("pavement_type")
    else:
        name, pt = m.get("name", str(code)), m.get("pavement_type")
    return name, "" if pt is None else int(pt), belag_klasse(s, katalog, code) or "ohne Angabe"


def zeilen(daten: Path, katalog: dict):
    for pd in sorted(p for p in (daten / "projekte").iterdir() if (p / "paket" / "paket.json").is_file()):
        titel = json.loads((pd / "paket" / "paket.json").read_text(encoding="utf-8")).get("name", "")
        ist = lade_paket(pd / "paket")
        szenarien = [("ist", [])] + [(v.stem, json.loads(v.read_text(encoding="utf-8")).get("massnahmen", []))
                                     for v in sorted((pd / "varianten").glob("*.json"))]
        for name, mm in szenarien:
            try:
                s = anwenden(ist, mm, katalog)[0]
            except Exception as e:                          # noqa: BLE001 – Szenario lädt nicht: als Befund nennen
                yield dict(modell=pd.name, titel=titel, szenario=name, befund=f"lädt nicht: {e}", art="fehler")
                continue
            verstoesse, hinweise = erfassungsbefunde(s, katalog)
            alt = {k for k, _ in erfassungsbefunde(ist, katalog)[0]} if name != "ist" else set()
            for art, liste in (("verstoss", verstoesse), ("hinweis", [((), h) for h in hinweise])):
                for k, m in liste:
                    if name != "ist" and k in alt:
                        continue                            # schon im Ist: dort aufgeführt
                    p = m.params
                    belag = _belag(s, katalog, p["x_m"], p["y_m"]) if "x_m" in p else ("", "", "")
                    yield dict(modell=pd.name, titel=titel, szenario=name, baum=p.get("tree_id", ""),
                               x_m=p.get("x_m", ""), y_m=p.get("y_m", ""), belag=belag[0], pavement_type=belag[1],
                               klasse=belag[2], befund=m.code, art=art)


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("--daten", type=Path, required=True, help="Datenwurzel (KC_DATEN), nur gelesen")
    a.add_argument("--csv", type=Path, help="Liste zusätzlich als CSV (nicht in der Datenwurzel)")
    o = a.parse_args(argv)
    daten = o.daten.expanduser().resolve()
    if o.csv and o.csv.expanduser().resolve().is_relative_to(daten):
        a.error("--csv darf nicht in der Datenwurzel liegen")
    alle = list(zeilen(daten, lade_katalog()))
    zahl = {}
    for z in alle:
        zahl.setdefault((z["modell"], z["szenario"], z["art"]), 0)
        zahl[(z["modell"], z["szenario"], z["art"])] += 1
        print("\t".join(str(z.get(k, "")) for k in SPALTEN))
    print("\nSumme je Modell und Szenario:")
    for (m, s, art), n in sorted(zahl.items()):
        print(f"  {m:24s} {s:20s} {art:9s} {n}")
    if o.csv:
        with o.csv.expanduser().open("w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, SPALTEN); w.writeheader(); w.writerows(alle)
    return 0


if __name__ == "__main__":
    sys.exit(main())
