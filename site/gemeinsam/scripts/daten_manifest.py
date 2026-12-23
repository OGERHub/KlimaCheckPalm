#!/usr/bin/env python3
"""Prüfsummenliste der großen Dateien im Datenordner (docs/ablage.md, Versionierung).

    $PY site/gemeinsam/scripts/daten_manifest.py schreiben [bereich …]
    $PY site/gemeinsam/scripts/daten_manifest.py pruefen   [bereich …]
    $PY site/gemeinsam/scripts/daten_manifest.py gitignore

Bereiche sind die Projektordner (projekte/<projekt>), gemeinsam/ und die Altpakete (pakete/<id>) unter
<KC_DATEN>; ohne Angabe alle. gitignore schreibt <KC_DATEN>/.gitignore aus GITIGNORE (eine abweichende
vorhandene Datei bleibt stehen, Exitcode 1).
Große Dateien (Endungen in GROSS, wie im .gitignore des Datenordners) kommen nicht in git, sondern mit
sha256 in <bereich>/MANIFEST.sha256 (Format von sha256sum, also auch mit `sha256sum -c` prüfbar).
pruefen meldet fehlende, geänderte und nicht gelistete große Dateien und jede andere Datei über
5 MB (gehört dann in GROSS und .gitignore); Exitcode 1 bei Abweichung.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import daten  # noqa: E402

# .dat: Reihen wie die DWD-Testreferenzjahre (je Zelle rund 4 MB); frei abrufbar, Herkunft in HERKUNFT.md
GROSS = (".tif", ".tiff", ".nc", ".zip", ".inx", ".fox", ".edb", ".gpkg", ".xlsx", ".pdf", ".dat")
GRENZE = 5 * 1024 * 1024
NAME = "MANIFEST.sha256"
GITIGNORE = "# Große Dateien: nicht in git, Prüfsummen in MANIFEST.sha256 (daten_manifest.py)\n" + "".join(
    f"*{e}\n*{e.upper()}\n" for e in GROSS) + ("batches/*/starten.out\nprotokoll/\n.sicherung/\n**/.sicherung/\n"
    "# Betriebsdateien der Rechenläufe\nbatches/.rechner.lock\nbatches/.ressourcen/\nbatches/kette*.out\nbatches/*/batch.pid\nwarteschlange/\n"
    "# Archiv (ENVI-met-Ausbau 22.12.2026, archiv/envimet/HERKUNFT.md)\narchiv/\n")


def bereiche(angaben: list[str]) -> list[Path]:
    w = daten.wurzel()
    if angaben:
        return [w / a for a in angaben]
    return (sorted(p for p in (w / "projekte").glob("*") if p.is_dir()) + [w / "gemeinsam"]
            + sorted(p for p in (w / "pakete").glob("*") if p.is_dir()))


def gross(p: Path) -> bool:
    return p.suffix.lower() in GROSS


def dateien(b: Path) -> list[Path]:
    return sorted(p for p in b.rglob("*") if p.is_file() and ".sicherung" not in p.parts and p.name != NAME)


sha256 = daten.sha256


def lies(b: Path) -> dict[str, str]:
    m = b / NAME
    if not m.exists():
        return {}
    return {z.split("  ", 1)[1]: z.split("  ", 1)[0] for z in m.read_text(encoding="utf-8").splitlines() if z.strip()}


def schreiben(b: Path) -> int:
    eintraege = {str(p.relative_to(b)): sha256(p) for p in dateien(b) if gross(p)}
    (b / NAME).write_text("".join(f"{h}  {n}\n" for n, h in eintraege.items()), encoding="utf-8")
    print(f"{b.relative_to(daten.wurzel())}: {len(eintraege)} große Dateien in {NAME}")
    return 0


def pruefen(b: Path) -> int:
    alt, befunde = lies(b), []
    da = {str(p.relative_to(b)): p for p in dateien(b)}
    for n, h in alt.items():
        if n not in da:
            befunde.append(f"fehlt      {n}")
        elif sha256(da[n]) != h:
            befunde.append(f"geändert   {n}")
    for n, q in da.items():
        if gross(q) and n not in alt:
            befunde.append(f"nicht gelistet {n}")
        elif not gross(q) and q.stat().st_size > GRENZE:
            befunde.append(f"groß, aber nicht in GROSS ({q.stat().st_size // 2**20} MB): {n}")
    print(f"{b.relative_to(daten.wurzel())}: " + ("ok" if not befunde else f"{len(befunde)} Abweichungen"))
    for x in befunde:
        print(f"  {x}")
    return 1 if befunde else 0


def gitignore() -> int:
    z = daten.wurzel() / ".gitignore"
    if z.exists() and z.read_text(encoding="utf-8") == GITIGNORE:
        print(f"{z}: aktuell")
        return 0
    if z.exists():
        print(f"{z} weicht von GITIGNORE ab; nicht überschrieben. Unterschied ansehen, von Hand angleichen "
              "oder Datei entfernen und neu schreiben lassen.", file=sys.stderr)
        return 1
    z.write_text(GITIGNORE, encoding="utf-8")
    print(f"{z}: geschrieben")
    return 0


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("befehl", choices=("schreiben", "pruefen", "gitignore"))
    a.add_argument("bereiche", nargs="*")
    o = a.parse_args(argv)
    if o.befehl == "gitignore":
        return gitignore()
    rc = 0
    for b in bereiche(o.bereiche):
        if b.is_dir():
            rc = max(rc, (schreiben if o.befehl == "schreiben" else pruefen)(b))
    return rc


if __name__ == "__main__":
    sys.exit(main())
