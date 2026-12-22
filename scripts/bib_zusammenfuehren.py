#!/usr/bin/env python3
"""Weitere BibTeX-Dateien für die Gesamtreferenz docs/literatur/literatur.bib vorbereiten.

Ungeprüfte Einträge kommen nicht in literatur.bib (AGENTS.md, Quellenregel): --schreiben schreibt die neuen
Einträge in eine Arbeitsdatei außerhalb von literatur.bib. Erst nach Prüfung am Original werden sie einzeln
von Hand übernommen.

Doppelte erkennt das Skript an der DOI (ohne Groß-/Kleinschreibung), sonst am normalisierten Titel;
die vorhandene, geprüfte Fassung in literatur.bib gewinnt immer. Neue Einträge werden mit
geschweiften Feldern angehängt, ohne Zusammenfassung (abstract) und Dateipfade, mit einem Vermerk
im Feld note: Herkunftsdatei, Übernahmedatum, Metadaten nicht einzeln geprüft. Biblatex-Felder
werden auf BibTeX abgebildet (journaltitle → journal, date → year). Kennungen, die es schon gibt,
bekommen eine Endung (_b, _c …).

  python3 scripts/bib_zusammenfuehren.py datei.bib [weitere.bib …]            # nur zeigen
  python3 scripts/bib_zusammenfuehren.py datei.bib [weitere.bib …] --schreiben ARBEITSDATEI [--ohne kennung …]
Danach: python3 scripts/literatur.py --write; python3 scripts/pruefe_dokumentation.py
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from literatur import BIB, read_bib  # noqa: E402

WEG = {"abstract", "file", "incitefulid", "shortjournal", "issn", "keyword", "annote", "type", "key"}
UMBENENNEN = {"journaltitle": "journal"}
REIHENFOLGE = ["author", "title", "journal", "booktitle", "year", "volume", "number", "pages", "publisher",
               "howpublished", "institution", "school", "address", "edition", "doi", "url", "urldate", "keywords",
               "modelversion", "simulationmode", "note"]


def doi(e: dict) -> str:
    return re.sub(r"^https?://(dx\.)?doi\.org/", "", e.get("doi", "").strip().lower())


def titel(e: dict) -> str:
    return re.sub(r"[^a-z0-9]+", "", re.sub(r"[{}\\]", "", e.get("title", "")).lower())


def eintrag(e: dict, quelle: str, heute: str) -> str:
    f = {UMBENENNEN.get(k, k): v.strip() for k, v in e.items() if k not in ("type", "key") and k not in WEG and v.strip()}
    if "year" not in f and re.match(r"\d{4}", f.get("date", "")):
        f["year"] = f["date"][:4]
    f.pop("date", None)
    if "author" in f and "," not in f["author"] and "{" not in f["author"]:   # „Vorname Name“ → „Name, Vorname“
        f["author"] = " and ".join((lambda t: f"{t[-1]}, {' '.join(t[:-1])}" if len(t) > 1 else t[0])(n.split())
                                   for n in re.split(r"\s+and\s+", f["author"]))
    vermerk = f"Übernommen aus {quelle} am {heute}; ungeprüft, erst nach Prüfung am Original in literatur.bib aufnehmen."
    f["note"] = (f["note"].rstrip(". ") + ". " + vermerk) if f.get("note") else vermerk
    namen = [k for k in REIHENFOLGE if k in f] + sorted(k for k in f if k not in REIHENFOLGE)
    breite = max(len(k) for k in namen)
    rumpf = ",\n".join(f"  {k.ljust(breite)} = {{{f[k]}}}" for k in namen)
    return f"@{e['type']}{{{e['key']},\n{rumpf}\n}}\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("dateien", nargs="+")
    ap.add_argument("--schreiben", type=Path, metavar="ARBEITSDATEI",
                    help="neue Einträge in diese Arbeitsdatei schreiben (nicht literatur.bib)")
    ap.add_argument("--ohne", nargs="*", default=[], help="Kennungen, die nicht übernommen werden (z. B. keine Quelle)")
    a = ap.parse_args()
    heute = dt.date.today().isoformat()
    alt = read_bib()
    dois = {doi(e) for e in alt if doi(e)}
    titel_da = {titel(e) for e in alt if titel(e)}
    keys = {e["key"] for e in alt}
    neu, doppelt = [], 0
    for d in a.dateien:
        for e in read_bib(Path(d)):
            if e["key"] in a.ohne:
                print(f"ohne {e['key']}")
                continue
            if (doi(e) and doi(e) in dois) or (titel(e) and titel(e) in titel_da):
                doppelt += 1
                continue
            k, n = e["key"], 1
            while k in keys:
                n += 1
                k = f"{e['key']}_{chr(96 + n)}"
            e = dict(e, key=k)
            keys.add(k)
            if doi(e):
                dois.add(doi(e))
            titel_da.add(titel(e))
            neu.append(eintrag(e, Path(d).name, heute))
            print(f"neu  {k:<40} {e.get('title', '')[:70]}")
    print(f"{len(neu)} neu, {doppelt} schon vorhanden (DOI oder Titel)")
    if a.schreiben and neu:
        if a.schreiben.resolve() == BIB.resolve():
            ap.error("ungeprüfte Einträge nicht in literatur.bib schreiben; eine Arbeitsdatei angeben")
        a.schreiben.write_text("\n".join(neu))
        read_bib(a.schreiben)                               # Klammern geschlossen
        print("geschrieben:", a.schreiben)


if __name__ == "__main__":
    main()
