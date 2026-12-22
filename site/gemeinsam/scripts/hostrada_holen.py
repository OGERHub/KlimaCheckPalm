#!/usr/bin/env python3
"""HOSTRADA-Monatsdateien vom DWD-OpenData-Server in den lokalen Spiegel laden (Projektleiter 22.12.2026, Festlegung 2).

Ablage: <KC_DATEN>/gemeinsam/klima/hostrada/<Parameterverzeichnis wie auf opendata>/<Monatsdatei unverändert>,
daneben (im Ordner hostrada/) SHA256SUMS (Pfad relativ, „./<verzeichnis>/<datei>“) und je Lauf ein
Download-Protokoll download_<von>[_<bis>].log mit der wget-Ausgabe (Abrufzeit je Datei). Kein Login, keine
Registrierung; Lizenz GeoNutzV, Quellenvermerk Deutscher Wetterdienst.

    $PY site/gemeinsam/scripts/hostrada_holen.py --von 2025-07 --bis 2026-06 [--parameter tas rsds …] [--trocken]

wget -c setzt abgebrochene Dateien fort; --tries/--waitretry wiederholen. Eine schon vorhandene Datei mit Eintrag
in SHA256SUMS wird übersprungen. HOSTRADA liegt nur bis zum letzten veröffentlichten Monat vor: fehlt ein Monat auf
dem Server, bricht das Skript mit Meldung ab (kein Ausweichen).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
from klimacheck_core import ablage, hostrada  # noqa: E402


def monatsliste(von: str, bis: str) -> list[tuple[int, int]]:
    a, b = dt.date.fromisoformat(von + "-01"), dt.date.fromisoformat(bis + "-01")
    if b < a:
        raise SystemExit("--bis vor --von")
    aus, j, m = [], a.year, a.month
    while (j, m) <= (b.year, b.month):
        aus.append((j, m))
        j, m = (j + 1, 1) if m == 12 else (j, m + 1)
    return aus


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def summen_lesen(w: Path) -> dict[str, str]:
    s = w / "SHA256SUMS"
    if not s.is_file():
        return {}
    return {z.split()[1]: z.split()[0] for z in s.read_text(encoding="utf-8").splitlines() if len(z.split()) == 2}


def summen_schreiben(w: Path, summen: dict[str, str]) -> None:
    (w / "SHA256SUMS").write_text("".join(f"{v}  {k}\n" for k, v in sorted(summen.items())), encoding="utf-8")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--von", required=True, help="erster Monat JJJJ-MM")
    ap.add_argument("--bis", required=True, help="letzter Monat JJJJ-MM")
    ap.add_argument("--parameter", nargs="+", choices=sorted(hostrada.VERZEICHNIS), default=sorted(hostrada.VERZEICHNIS),
                    help="Variablen (Vorgabe: alle 11)")
    ap.add_argument("--versuche", type=int, default=5, help="Wiederholungen je Datei (wget --tries)")
    ap.add_argument("--trocken", action="store_true", help="nur zeigen, was geladen würde")
    a = ap.parse_args(argv)
    if not a.trocken and shutil.which("wget") is None:
        raise SystemExit("wget fehlt")
    w = hostrada.wurzel(ablage.wurzel())
    monate = monatsliste(a.von, a.bis)
    summen = summen_lesen(w)
    log = w / f"download_{a.von}{'' if a.bis == a.von else '_' + a.bis}.log"
    offen = []
    for var in a.parameter:
        verz = hostrada.VERZEICHNIS[var]
        for j, m in monate:
            name = hostrada.dateiname(var, j, m)
            schluessel = f"./{verz}/{name}"
            if (w / verz / name).is_file() and schluessel in summen:
                continue
            offen.append((verz, name, schluessel))
    print(f"{len(offen)} Datei(en) zu laden nach {w}")
    if a.trocken:
        for verz, name, _ in offen:
            print(f"  {hostrada.URL}{verz}/{name}")
        return 0
    w.mkdir(parents=True, exist_ok=True)
    for verz, name, schluessel in offen:
        (w / verz).mkdir(exist_ok=True)
        with log.open("a", encoding="utf-8") as f:
            r = subprocess.run(["wget", "-c", f"--tries={a.versuche}", "--waitretry=30", "--retry-connrefused",
                                "-P", str(w / verz), f"{hostrada.URL}{verz}/{name}"],
                               stdout=f, stderr=subprocess.STDOUT, check=False)
        if r.returncode != 0:
            summen_schreiben(w, summen)
            raise SystemExit(f"{verz}/{name}: wget-Rückgabe {r.returncode} (Protokoll {log.name}); "
                             "Monat noch nicht veröffentlicht oder Server nicht erreichbar. Abbruch.")
        summen[schluessel] = sha256(w / verz / name)
        summen_schreiben(w, summen)
        print(f"  {verz}/{name} {summen[schluessel][:12]}…")
    return 0


if __name__ == "__main__":
    sys.exit(main())
