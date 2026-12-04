#!/usr/bin/env python3
"""Meteo-Profile einer Idealstudie in Richtungsschritten anlegen und optional als Klimabedingungen in ein
Projekt eintragen.

Ein Profil je Anströmrichtung, sonst die Werte des heißen Tags (core/klimacheck_core/antrieb.py,
SimpleForcing) mit den angegebenen Abweichungen. Gespeichert über den Speicher der Weboberfläche
(<KC_DATEN>/gemeinsam/klima/meteo/<name>_r<richtung>.json), also mit denselben Prüfungen wie dort.

  $PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45
  $PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 \\
      --projekt steinmuehle --tag 2026-07-20
Mit --projekt werden fehlende Klimabedingungen {"name": "<name>_r<richtung>", "art": "ideal", "profil": …,
"tag": …} an projekt.json angehängt; vorhandene bleiben unverändert. --trocken zeigt nur.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parents[2] / "web"))
import daten  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("name", help="Präfix der Profile, z. B. heiss37 (a–z, 0–9, _)")
    ap.add_argument("--t-max", type=float, help="Tagesmaximum °C (Vorgabe heißer Tag 35)")
    ap.add_argument("--t-min", type=float, help="Tagesminimum °C (Vorgabe 21)")
    ap.add_argument("--wind", type=float, help="Wind in 10 m, m/s (Vorgabe 2)")
    ap.add_argument("--schritt", type=float, default=45.0, help="Richtungsschritt in Grad (Vorgabe 45)")
    ap.add_argument("--projekt", help="Klimabedingungen in dieses Projekt eintragen")
    ap.add_argument("--tag", default="2026-07-20", help="Datum für den Sonnenstand (mit --projekt)")
    ap.add_argument("--trocken", action="store_true")
    a = ap.parse_args(argv)
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    basis = dict(sp.antrieb(sp.ANTRIEB_VORGABE)["werte"])
    for k, v in (("t_max", a.t_max), ("t_min", a.t_min), ("wind_10m", a.wind)):
        if v is not None:
            basis[k] = v
    namen = []
    r = 0.0
    while r < 360.0 - 1e-9:
        n = f"{a.name}_r{int(round(r)):03d}"
        namen.append(n)
        werte = dict(basis, richtung=r)
        print(f"{'(trocken) ' if a.trocken else ''}Profil {n}: " + ", ".join(f"{k} {v:g}" for k, v in werte.items()))
        if not a.trocken:
            sp.antrieb_speichern(n, werte)
        r += a.schritt
    if a.projekt:
        datei = daten.projekt(a.projekt) / "projekt.json"
        p = json.loads(datei.read_text(encoding="utf-8"))
        da = {k["name"] for k in p.get("klima", [])}
        neu = [{"name": n, "art": "ideal", "profil": n, "tag": a.tag} for n in namen if n not in da]
        print(f"{datei}: {len(neu)} Klimabedingungen neu" + (f" ({', '.join(k['name'] for k in neu)})" if neu else ""))
        if neu and not a.trocken:
            p["klima"] = p.get("klima", []) + neu
            datei.write_text(json.dumps(p, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
