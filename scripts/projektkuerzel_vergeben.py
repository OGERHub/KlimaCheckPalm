#!/usr/bin/env python3
"""Projektkürzel für bestehende Projekte eintragen (creu 29.12.2026, Laufnamen <kürzel>_<szenario>_<kennung>).

  PYTHONPATH=core:web python scripts/projektkuerzel_vergeben.py                                  # nur anzeigen
  PYTHONPATH=core:web python scripts/projektkuerzel_vergeben.py --setzen humf=humf_v1 --schreiben
  PYTHONPATH=core:web python scripts/projektkuerzel_vergeben.py --setzen legacy_hof=kcschule \
      --titel "legacy_hof=KlimaCheck-Hof (synthetisch, aus v0.8)" --schreiben

Für jedes Projekt (<KC_DATEN>/projekte/<id>/projekt.json; Projekte der Altablage KC_PAKETE/<id>/ über die Datei
projekt.json neben paket.json, nur titel und kuerzel, Speicher._projektdatei): ``--setzen <id>=<kürzel>`` (mehrfach) gilt vor allem anderen,
auch gegen ein schon eingetragenes Kürzel; sonst bleibt ein vorhandenes Kürzel; sonst der Vorschlag
<ersten 5 Buchstaben>_<n> (laufkennung.kuerzel_vorschlag), eindeutig gegen alle übrigen, in der Reihenfolge der
Projektkennungen. Ohne --schreiben wird nichts verändert; die Anzeige ist dieselbe Zuordnung, die --schreiben
einträgt. ``--titel <id>=<Titel>`` setzt den Titel mit; für Projekte der Altablage entsteht die Datei neben
paket.json nur mit --schreiben und nur, wenn Titel oder Kürzel gesetzt werden.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

from klimacheck_core import laufkennung as lk  # noqa: E402
from klimacheck_web import sprachmodul  # noqa: E402


def planen(sp, setzen: dict[str, str] | None = None) -> list[tuple[str, str, str]]:
    """(Projekt, Kürzel, Herkunft: gesetzt, vorhanden, Vorschlag) für alle Projekte mit projekt.json."""
    setzen = setzen or {}
    ids = sorted({pj.parent.name for pj in sp.daten.glob("projekte/*/projekt.json")}
                 | {p.parent.name for p in sp.k.pakete.glob("*/paket.json") if not sp._projekt(p.parent.name).is_dir()})
    inhalt = {sid: (json.loads(sp._projektdatei(sid).read_text(encoding="utf-8")) if sp._projektdatei(sid).is_file()
                    else {}) for sid in ids}
    fremd = sorted(set(setzen) - set(inhalt))
    if fremd:
        raise SystemExit(f"Kein Projekt: {', '.join(fremd)}")
    for sid, k in setzen.items():
        if not lk.KUERZEL.match(k):
            raise SystemExit(f"Kürzel {k!r} für {sid}: 1–8 Zeichen a–z, 0–9 und _, Anfang ein Buchstabe")
    fest = {sid: setzen.get(sid) or d.get("kuerzel") for sid, d in inhalt.items() if setzen.get(sid) or d.get("kuerzel")}
    doppelt = sorted({k for k in fest.values() if list(fest.values()).count(k) > 1})
    if doppelt:
        raise SystemExit(f"Kürzel mehrfach vergeben: {', '.join(doppelt)}")
    belegt = set(fest.values())
    aus = []
    for sid in inhalt:
        if sid in fest:
            aus.append((sid, fest[sid], "gesetzt" if sid in setzen else "vorhanden"))
            continue
        k = lk.kuerzel_vorschlag(sp._projekttitel(sid), belegt)
        belegt.add(k)
        aus.append((sid, k, "Vorschlag"))
    return aus


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)
    ap = argparse.ArgumentParser(description=sprachmodul.text("cli.short_names.description", None, sprache))
    ap.add_argument("--schreiben", action="store_true", help=sprachmodul.text("cli.short_names.write", None, sprache))
    ap.add_argument("--setzen", action="append", default=[], metavar="PROJEKT=KÜRZEL",
                    help=sprachmodul.text("cli.short_names.set", None, sprache))
    ap.add_argument("--titel", action="append", default=[], metavar="PROJEKT=TITEL",
                    help=sprachmodul.text("cli.short_names.title", None, sprache))
    ap.add_argument("--sprache", choices=sprachmodul.sprachen(),
                    help=sprachmodul.text("cli.help.language", None, sprache))
    a = ap.parse_args(argv)
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    setzen = dict(x.split("=", 1) for x in a.setzen if "=" in x)
    titel = dict(x.split("=", 1) for x in a.titel if "=" in x)
    if len(setzen) != len(a.setzen) or len(titel) != len(a.titel):
        ap.error("--setzen und --titel erwarten PROJEKT=WERT")
    plan = planen(sp, setzen)
    fremd = sorted(set(titel) - {sid for sid, _, _ in plan})
    if fremd:
        raise SystemExit(f"Kein Projekt: {', '.join(fremd)}")
    for sid, k, herkunft in plan:
        pj = sp._projektdatei(sid)
        d = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {}
        neu_titel = titel.get(sid, d.get("titel"))
        print(f"{sid}\t{k}\t{herkunft}" + (f"\t{neu_titel}" if sid in titel else ""))
        if not pj.is_file() and sid not in setzen and sid not in titel:
            continue                                   # Altablage ohne Angabe: keine neue Datei
        if a.schreiben and (d.get("kuerzel") != k or d.get("titel") != neu_titel):
            d["kuerzel"] = k
            if neu_titel:
                d["titel"] = neu_titel
            tmp = pj.with_name(pj.name + ".tmp")
            tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
            os.replace(tmp, pj)
    return 0


if __name__ == "__main__":
    sys.exit(main())
