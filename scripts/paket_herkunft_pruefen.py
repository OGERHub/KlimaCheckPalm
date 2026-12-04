#!/usr/bin/env python3
"""Herkunft der Parameterwerte, die beim Paketbau aus einem ENVI-met-Modell gelesen werden.

Baut das Paket eines Projekts wie ``standort_bauen.py`` (Quelle ``envimet``), schreibt aber nichts. Dabei
wird jeder Wert erfasst, den der Adapter tatsächlich aus den Parameterlisten liest (``_Leser.zahl`` und
``_Leser.kennliste``), mit der Quellenangabe der Liste, und eingeordnet:

- ``palm``: Quelle nennt den PALM-Quelltext (``[palm_source25101]``);
- ``literatur``: Quelle nennt nur Schlüssel, die in ``docs/literatur/literatur.bib`` stehen;
- ``projektleiter``: Annahme oder Korrektur des Projektleiters (ausdrücklich so bezeichnet);
- ``palm_klasse``: Zuordnung zu einer PALM-Klasse (Quelle beginnt mit „PALM “, z. B. „PALM short grass“);
- ``aufbau``: Modellaufbau aus dem ENVI-met-Modell, keine Stoffeigenschaft (Höhen und Breiten der
  Pflanzen, Schichtfolge der Profile, Versiegelungsart, Bauteilschichten und -dicken, Fensterwand);
- ``ersetzt``: gelesen, PALM bekommt aber einen festen eigenen Wert (Gebäude-z0, Boden-z0);
- ``palm_typ``: gelesen, im Paket aber nicht gesetzt; PALM nimmt den Wert des Typs (Albedo 0 = keine
  Vorgabe; Emissivität eines Wasserprofils; ``envimet_standort.bodensatz``);
- ``undurchlaessig``: Transmission 0 eines äußeren Materials (keine Fensterwirkung);
- ``glas``: Stoffwerte eines Glases als einziges Wandmaterial; die Fläche wird ganz Fenster (Wandanteil 0,
  ``building_fraction``) mit dem PALM-Fenster des building_type (``envimet_standort.gebaeudesatz``,
  ``palm_treiber``);
- ``sonst``: alles andere; diese Zeilen sind einzeln zu begründen.

Exitcode 1, wenn ``sonst`` oder unbekannte Literaturschlüssel vorkommen.

    $PY scripts/paket_herkunft_pruefen.py <KC_DATEN>/projekte/liebig/basis/standort.json [weitere] [--json bericht.json]
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "site/gemeinsam/scripts"), str(REPO / "core")]
import envimet_parameter as ep  # noqa: E402
import envimet_standort as es  # noqa: E402
import standort_bauen as sb  # noqa: E402

BIB = REPO / "docs/literatur/literatur.bib"
SCHLUESSEL = re.compile(r"\[([^\]\s;,]+)\]")
AUFBAU = {("PLANT", "Height"), ("PLANT3D", "Height"), ("PLANT3D", "Width"), ("PROFILE", "soilprofil"),
          ("SOIL", "versiegelung"), ("WALL", "Materials"), ("WALL", "ThicknessLayers"), ("WALL", "Fenster_WALL"),
          ("PLANT", "KC_Klasse"), ("PLANT3D", "KC_Klasse"), ("GREENING", "KC_Klasse")}
ERSETZT = {("WALL", "RoughnessLength"): "PALM_GEBAEUDE_Z0 (urban_surface_mod building_pars)",
           ("PROFILE", "z0_Length"): "z0 des PALM-pavement-/vegetation-/water_type"}
PROFIL = re.compile(r"PROFILE/(\w+)")
WAND = re.compile(r"WALL/(\w+)")


def einordnen(typ, kennung, par, wert, quelle, bib, wasser, glas):
    keys = [k for k in SCHLUESSEL.findall(quelle or "") if not k.isdigit()]
    unbekannt = [k for k in keys if k not in bib]
    if (typ, par) in ERSETZT:
        return "ersetzt", unbekannt
    if typ == "PROFILE" and par == "Albedo" and float(wert or 0) == 0:
        return "palm_typ", unbekannt
    if typ == "PROFILE" and par == "Emissivität" and kennung in wasser:
        return "palm_typ", unbekannt
    if "palm_source25101" in keys:
        return "palm", unbekannt
    if keys and not unbekannt:
        return "literatur", unbekannt
    if re.search(r"Projektleiter", quelle or ""):
        return "projektleiter", unbekannt
    if (typ, par) in AUFBAU:
        return "aufbau", unbekannt
    if str(quelle or "").startswith("PALM "):
        return "palm_klasse", unbekannt
    if typ == "MATERIAL" and par == "Transmission" and float(wert or 0) == 0:
        return "undurchlaessig", unbekannt
    if typ == "MATERIAL" and kennung in glas:
        return "glas", unbekannt
    return "sonst", unbekannt


def pruefen(rezept: Path) -> dict:
    bib = set(re.findall(r"@\w+\{([^,]+),", BIB.read_text(encoding="utf-8")))
    r = sb.lies_rezept(rezept)
    o = sb.ordner(r)
    gelesen = {}
    alt_zahl, alt_liste = ep._Leser.zahl, ep._Leser.kennliste

    def merken(self, typ, kennung, par):
        e = self.liste.get((typ, kennung))
        w = e.werte.get(par) if e else None
        if w is not None:
            gelesen[(typ, kennung, par)] = (w.wert, w.quelle, w.status)

    def zahl(self, typ, kennung, par, wer):
        merken(self, typ, kennung, par)
        return alt_zahl(self, typ, kennung, par, wer)

    def kennliste(self, typ, kennung, par, wer):
        merken(self, typ, kennung, par)
        return alt_liste(self, typ, kennung, par, wer)

    ep._Leser.zahl, ep._Leser.kennliste = zahl, kennliste
    try:
        lage = json.loads(sb.pfad(r["lage"], o).read_text(encoding="utf-8")) if r.get("lage") else None
        s, _ = es.baue(sb.pfad(r["inx"], o), [sb.pfad(x, o) for x in r["listen"]], lage,
                       r.get("standardprofil", ep.STANDARDPROFIL))
    finally:
        ep._Leser.zahl, ep._Leser.kennliste = alt_zahl, alt_liste
    # Aus dem gebauten Paket: Wasserprofile und Glaswände (ganz Fenster, PALM-Fenster)
    wasser = {m.group(1) for b in s.materialien["boden"].values() if b.get("art") == "water"
              for m in [PROFIL.search(b.get("herkunft", ""))] if m}
    glaswaende = {m.group(1) for g in s.materialien["gebaeude"].values()
                  if float(g.get("fenster", 0)) == 1.0 and g.get("fenster_palm_vorgabe")
                  for m in [WAND.search(g.get("herkunft", ""))] if m}
    glas = {x.strip() for w in glaswaende for x in str(gelesen.get(("WALL", w, "Materials"), ("",))[0]).split(",") if x.strip()}
    zeilen, unbekannt = [], set()
    for (typ, kennung, par), (wert, quelle, status) in sorted(gelesen.items()):
        art, fehlt = einordnen(typ, kennung, par, wert, quelle, bib, wasser, glas)
        unbekannt.update(fehlt)
        zeilen.append({"typ": typ, "kennung": kennung, "parameter": par, "wert": wert, "quelle": quelle,
                       "status": status, "art": art,
                       **({"ersetzt_durch": ERSETZT[(typ, par)]} if art == "ersetzt" else {})})
    return {"rezept": str(rezept), "werte": len(zeilen), "wasserprofile": sorted(wasser), "glaswaende": sorted(glaswaende),
            "arten": dict(collections.Counter(z["art"] for z in zeilen)),
            "unbekannte_schluessel": sorted(unbekannt), "zeilen": zeilen}


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("rezept", type=Path, nargs="+")
    a.add_argument("--json", type=Path)
    a.add_argument("--alle", action="store_true", help="auch palm/literatur/aufbau-Zeilen ausgeben")
    o = a.parse_args(argv)
    alle, fehler = [], False
    for rz in o.rezept:
        b = pruefen(rz)
        alle.append(b)
        print(f"{rz}: {b['werte']} gelesene Werte, {b['arten']}; Wasser {b['wasserprofile']}, Glaswände {b['glaswaende']}")
        for z in b["zeilen"]:
            if o.alle or z["art"] not in ("palm", "literatur", "aufbau", "palm_klasse"):
                extra = f" -> {z['ersetzt_durch']}" if z.get("ersetzt_durch") else ""
                print(f"  {z['art']:14} {z['typ']}/{z['kennung']}:{z['parameter']} = {str(z['wert'])[:40]} "
                      f"[{str(z['quelle'])[:70]}]{extra}")
        if b["unbekannte_schluessel"]:
            print("  unbekannte Literaturschlüssel:", ", ".join(b["unbekannte_schluessel"]))
        fehler |= bool(b["arten"].get("sonst") or b["unbekannte_schluessel"])
    if o.json:
        o.json.write_text(json.dumps(alle, ensure_ascii=False, indent=1, default=str) + "\n", encoding="utf-8")
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
