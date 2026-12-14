#!/usr/bin/env python3
"""Sicherungen mit personenbezogenen Daten anlegen, einsehen und alte verstreute Kopien einsammeln.

Feste Frist 30 Tage (Projektleiter 13.12.2026): Sicherungen liegen nur in `sicherungen/` neben der gesicherten Datei,
je Sicherung ein Ordner `<UTC-Zeit>-<anlass>/` mit Kopien und SHA256SUMS. Der Löschlauf des Servers löscht sie nach
30 Tagen (klimacheck_web/sicherungen.py, loeschlauf.py). Nur Standardbibliothek; gibt nie Inhalte aus.

  python3 scripts/sicherung.py sichern --anlass wartungsfenster DATEI [DATEI ...]   # Kopien + SHA-256
  python3 scripts/sicherung.py bestand ORT [ORT ...]                                # Sicherungen, Alter, Größe
  python3 scripts/sicherung.py einsammeln VERZEICHNIS [--anwenden]                  # .vor-*, .modell1-*, sicherung-*

`sichern` legt alle Dateien in den Sicherungsort der ersten Datei (Dateien aus verschiedenen Ordnern: je Ordner
einzeln sichern). `einsammeln` ändert ohne --anwenden nichts.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from klimacheck_web import sicherungen  # noqa: E402


def _groesse(p: Path) -> int:
    if p.is_file():
        return p.stat().st_size
    return sum(q.stat().st_size for q in p.rglob("*") if q.is_file() and not q.is_symlink())


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    u = a.add_subparsers(dest="befehl", required=True)
    s = u.add_parser("sichern", help="Dateien in den Sicherungsort kopieren (mit SHA-256)")
    s.add_argument("--anlass", required=True, help="z. B. wartungsfenster (a–z, 0–9, _ und -)")
    s.add_argument("dateien", nargs="+", type=Path)
    b = u.add_parser("bestand", help="Sicherungen eines Orts mit Alter und Größe, ohne Inhalte")
    b.add_argument("orte", nargs="+", type=Path)
    e = u.add_parser("einsammeln", help="alte Kopien neben den Dateien in den Sicherungsort verschieben")
    e.add_argument("verzeichnis", type=Path)
    e.add_argument("--anwenden", action="store_true")
    o = a.parse_args(argv)
    if o.befehl == "sichern":
        try:
            ziel = sicherungen.sichern(o.dateien, o.anlass)
        except (OSError, ValueError) as f:
            print(f"Sicherung fehlgeschlagen, nichts angelegt: {f}", file=sys.stderr)
            return 2
        print(f"Sicherung: {ziel} (Frist {sicherungen.FRIST_TAGE} Tage, danach löscht der Löschlauf)")
        print((ziel / "SHA256SUMS").read_text(encoding="utf-8"), end="")
        return 0
    if o.befehl == "bestand":
        jetzt = time.time()
        for ort in o.orte:
            ort = ort.expanduser()
            if not ort.is_dir():
                print(f"{ort}: kein Sicherungsort")
                continue
            for p in sorted(ort.iterdir()):
                zeit = sicherungen._zeit(p.name)
                alter = f"{(jetzt - zeit) / 86400:.1f} Tage" if zeit is not None else "fremder Name, bleibt"
                print(f"{p}\t{_groesse(p)} Bytes\t{alter}")
        return 0
    try:
        plan = sicherungen.einsammeln(o.verzeichnis, anwenden=o.anwenden)
    except OSError as f:
        print(f"Einsammeln abgebrochen: {f}", file=sys.stderr)
        return 2
    for quelle, ziel in plan:
        print(f"{quelle} -> {ziel}")
    if not plan:
        print(f"{o.verzeichnis}: keine alten Kopien")
    elif not o.anwenden:
        print(f"Trockenlauf: nichts verschoben ({len(plan)}). Verschieben mit --anwenden.")
    else:
        print(f"Verschoben: {len(plan)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
