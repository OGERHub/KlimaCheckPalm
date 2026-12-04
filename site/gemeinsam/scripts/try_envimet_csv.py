#!/usr/bin/env python3
"""DWD-Testreferenzjahr (TRY, Format laut Handbuch 2017) als CSV für den ENVI-met-Import („Detailed Weather“,
„Select CSV“, Datenquelle „Measured Data“, Komma als Trenner, Punkt als Dezimalzeichen, mit Kopfzeile).

    $PY site/gemeinsam/scripts/try_envimet_csv.py <TRY….TRY|.dat> --ziel <ordner> [--von MM-TT --bis MM-TT] [--jahr 2045]

Spalten wie in der ENVI-met-Importmaske (ENVI-met 5.x, Bildschirmfoto des Projektleiters 22.11.2026):
Date [DD.MM.YYYY], Time [HH:MM:SS], SW dir [W/m²], SW dif [W/m²], LW [W/m²], Abs. Air Temperature [K],
Rel. Humidity [%], Windspeed [m/s], Winddirection [°], Precipitation [mm]. In ENVI-met „Force radiation“ wählen
(Strahlung direkt, diffus, langwellig), Messhöhe 2 m (Temperatur, Feuchte) und 10 m (Wind), Strahlung horizontal.

Zeitbezug wie reihe_bauen.py (TRY-Handbuch, Abschnitt 3.1): Werte zur vollen Stunde MEZ (UTC+1, ohne Sommerzeit);
t, RF, B, D als Mittel der TRY-Zeilen h und h+1, Wind, Richtung und A aus Zeile h. Wind ungeändert (kein
Mindestwind). Windrichtung 999 (umlaufend/Stille) wird durch die letzte gültige Richtung ersetzt und gezählt.
Niederschlag enthält das TRY nicht: 0. Daneben entsteht HERKUNFT.md mit Quelle, Prüfsumme und Annahmen.
Das Jahr fehlt im TRY; --jahr, sonst aus dem Dateinamen (TRY2015 → 2015, TRY2045 → 2045).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from reihe_bauen import tag_lesen, try_lesen, try_stunden  # noqa: E402

KOPF = ["Date [DD.MM.YYYY]", "Time [HH:MM:SS]", "SW dir [W/m2]", "SW dif [W/m2]", "LW [W/m2]",
        "Abs. Air Temperature [K]", "Rel. Humidity [%]", "Windspeed [m/s]", "Winddirection [deg]", "Precipitation [mm]"]


def zeilen(stunden: list[dict]) -> tuple[list[list], int]:
    aus, letzte, ersetzt = [], None, 0
    for s in stunden:
        r = s["richtung_gemessen"]
        if r is None:
            ersetzt += 1
            r = letzte if letzte is not None else 0.0
        letzte = r
        z = s["mez"]
        aus.append([z.strftime("%d.%m.%Y"), z.strftime("%H:%M:%S"), f"{s['sw_dir']:.1f}", f"{s['sw_dif']:.1f}",
                    f"{s['lw']:.1f}", f"{s['t_c'] + 273.15:.2f}", f"{s['rh']:.1f}", f"{s['wind_gemessen']:.1f}",
                    f"{r:.0f}", "0.0"])
    return aus, ersetzt


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("datei", type=Path)
    ap.add_argument("--ziel", type=Path, required=True)
    ap.add_argument("--von", help="erster Tag MM-TT (Vorgabe: ganzes Jahr)")
    ap.add_argument("--bis", help="letzter Tag MM-TT")
    ap.add_argument("--jahr", type=int)
    a = ap.parse_args(argv)
    m = re.search(r"TRY(\d{4})", a.datei.name)
    jahr = a.jahr or (int(m.group(1)) if m else None)
    if jahr is None:
        raise SystemExit("Jahr nicht aus dem Dateinamen lesbar; --jahr angeben")
    kopf, daten = try_lesen(a.datei)
    stunden = try_stunden(daten, jahr)
    if a.von or a.bis:
        von = tag_lesen(a.von or "01-01", jahr)
        bis = tag_lesen(a.bis or "12-31", jahr)
        stunden = [s for s in stunden if von <= s["mez"].date() <= bis]
    rows, ersetzt = zeilen(stunden)
    a.ziel.mkdir(parents=True, exist_ok=True)
    name = a.datei.stem + (f"_{a.von}_{a.bis}" if a.von or a.bis else "") + "_envimet.csv"
    ziel = a.ziel / name
    with open(ziel, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(KOPF)
        w.writerows(rows)
    sha = hashlib.sha256(a.datei.read_bytes()).hexdigest()
    (a.ziel / "HERKUNFT.md").write_text(
        f"# Herkunft: {name}\n\nGebaut am {dt.datetime.now(dt.timezone.utc).isoformat(timespec='seconds')} mit "
        f"`site/gemeinsam/scripts/try_envimet_csv.py` aus `{a.datei.name}` (sha256 `{sha}`).\n\n"
        "## Quelle\n\nDWD-Testreferenzjahr (ortsgenaue TRY, Projekt von BBR und DWD; Aufbau und Zeitbezug laut "
        "TRY-Handbuch, Juli 2017). Kopf der Datei:\n\n" + "\n".join("    " + z for z in kopf) + "\n\n"
        "## Bearbeitung\n\n"
        f"- {len(rows)} Stunden, {rows[0][0]} {rows[0][1]} bis {rows[-1][0]} {rows[-1][1]} MEZ (UTC+1, ohne Sommerzeit); "
        f"Kalenderjahr {jahr} gesetzt.\n"
        "- Werte zur vollen Stunde: t, RF, B, D als Mittel der TRY-Zeilen h und h+1; Wind, Richtung und A aus Zeile h.\n"
        "- Temperatur in Kelvin (+273,15); Strahlung horizontal (B direkt, D diffus, A atmosphärische Gegenstrahlung).\n"
        "- Wind ungeändert (kein Mindestwind).\n"
        f"- Windrichtung 999 (umlaufend/Stille) in {ersetzt} Stunden durch die letzte gültige Richtung ersetzt.\n"
        "- Niederschlag: im TRY nicht enthalten, 0.\n", encoding="utf-8")
    print(ziel, len(rows), "Stunden,", ersetzt, "Richtungen ersetzt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
