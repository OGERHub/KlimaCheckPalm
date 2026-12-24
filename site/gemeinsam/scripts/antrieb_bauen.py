#!/usr/bin/env python3
"""Antrieb aus einem Rezept bauen: Stationsdaten + DWD-Strahlung/Druck -> Messreihe und KlimaCheck-JSON.

    $PY site/gemeinsam/scripts/antrieb_bauen.py <KC_DATEN>/projekte/<projekt>/klima/<rezept>.json [--trocken]

Das Rezept (JSON, im Repository) hält alles fest, was station_antrieb.py braucht, dazu die Angaben
zur DWD-Station. Relative Pfade gelten ab Repository-Wurzel, "~" ist das Home.

Ein Rezept je Station und Zeitraum; daraus entsteht die Messreihe (<name>_protokoll.json, Antrieb für PALM).
Pflichtfelder: name, station, tage, ziel, station_utc und richtung (creu 24.12.2026, ohne Vorgabe; richtung entfällt nur
bei durchgehender Windstille, Grundsatz W2; fehlt eine Angabe, bricht station_antrieb.py mit Meldung ab). Die Modellzeit ist fest MEZ (UTC+1, station_antrieb.MODELLZEIT_UTC_H;
Projektleiter 22.12.2026). Zuordnung über standort, station_lage und messhoehen_m (Festlegung 6, 22.12.2026).

Ablauf wie standort_bauen.py:
1. Fehlt eine Eingabe, bricht der Lauf ab; das Ziel bleibt unberührt.
2. Gebaut wird in einen Nachbarordner <ziel>.neu-<Zeitstempel>; --trocken baut in einen
   temporären Ordner, zeigt die Kennzahlen und lässt das Ziel unberührt.
3. Erst wenn alles geschrieben ist, wandert das alte Ergebnis nach <eltern>/.sicherung/ und
   der neue Ordner an seine Stelle.
4. Ins Ergebnis kommen rezept.json (mit Commit), eingaben.sha256 und HERKUNFT.md
   (Anbieter, Station, Abstand, Dateien mit Prüfsummen, Lizenz, Verarbeitung).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
sys.path.insert(0, str(HIER.parents[2] / "core"))
import station_antrieb  # noqa: E402
from standort_bauen import WURZEL, commit, oeffentlich, ordner, pfad, pruefsummen, tausche  # noqa: E402

PFLICHT = ("name", "station", "tage", "ziel")


def lies_rezept(datei: Path) -> dict:
    r = json.loads(datei.read_text(encoding="utf-8"))
    fehlen = [k for k in PFLICHT if k not in r]
    if fehlen:
        raise SystemExit(f"{datei.name}: Felder fehlen: {fehlen}")
    r["_ordner"] = str(Path(datei).resolve().parent)
    return r


def dwd_aus_ordner(r: dict) -> None:
    """dwd.ordner (von dwd_holen.py): herkunft.json der Station lesen und in r["dwd"] übernehmen."""
    d = r.get("dwd", {})
    if not d.get("ordner"):
        return
    o = pfad(d["ordner"], ordner(r))
    kand = [o / d["station_id"] / "herkunft.json"] if d.get("station_id") else sorted(o.glob("*/herkunft.json"))
    kand = [k for k in kand if k.exists()]
    if len(kand) != 1:
        raise SystemExit(f"dwd.ordner {o}: genau eine herkunft.json erwartet, gefunden {len(kand)} "
                         f"(erst holen: dwd_holen.py --rezept …, oder dwd.station_id setzen)")
    h = json.loads(kand[0].read_text(encoding="utf-8"))
    for k in ("station_id", "stationsname", "hoehe_m", "breite", "laenge", "lizenz"):
        d[k] = h[k]
    d["abruf"] = h["abruf_utc"]
    stelle = kand[0].parent
    basis = ordner(r) or WURZEL
    rel = lambda q: os.path.relpath(q, basis)  # noqa: E731   relativ zum Rezeptordner, wie im Rezept
    d["herkunft"] = rel(stelle / "HERKUNFT.md")
    for pr, ziel in (("solar", "strahlung"), ("air_temperature", "druck")):
        if h["zips"].get(pr):
            d[ziel] = rel(stelle / h["zips"][pr][0])


def eingaben(r: dict) -> list[Path]:
    st = pfad(r["station"], ordner(r))
    e = sorted(st.glob("*.csv")) if st.is_dir() else [st]
    for k in ("strahlung", "druck", "herkunft"):
        if r.get("dwd", {}).get(k):
            e.append(pfad(r["dwd"][k], ordner(r)))
    return e


def argumente(r: dict, ziel: Path) -> list[str]:
    a = [str(pfad(r["station"], ordner(r))), "--tage", *r["tage"], "--ziel", str(ziel), "--name", r["name"]]
    if "wind_min" in r:
        raise SystemExit(f"{r.get('_rezept') or r['name']}: Rezeptfeld wind_min entfällt (DECISIONS W1): die Reihe "
                         "speichert nur den gemessenen Wind, den Mindestwind setzt jeder Fall nach Rechenart")
    for k, opt in (("richtung", "--richtung"), ("station_utc", "--station-utc")):   # ohne Vorgabe (creu 24.12.2026)
        if r.get(k) is not None:
            a += [opt, str(r[k])]
    for k in ("strahlung", "druck"):
        if r.get("dwd", {}).get(k):
            a += [f"--{k}", str(pfad(r["dwd"][k], ordner(r)))]
    # Standort, Stationslage und Messhöhen (Projektleiter 22.12.2026, Festlegung 6): Rezeptfelder standort,
    # station_lage ({breite, laenge} oder {rechtswert, hochwert, epsg}), messhoehen_m ({wind: 8, t: 2, ...})
    if r.get("standort") or r.get("station_lage"):
        lage = r.get("station_lage") or {}
        a += ["--standort", str(r.get("standort", ""))]
        if {"breite", "laenge"} <= set(lage):
            a += ["--lage-wgs84", str(lage["breite"]), str(lage["laenge"])]
        elif {"rechtswert", "hochwert", "epsg"} <= set(lage):
            a += ["--lage", str(lage["rechtswert"]), str(lage["hochwert"]), "--epsg", str(lage["epsg"])]
        for k, v in (r.get("messhoehen_m") or {}).items():
            a += ["--messhoehe", f"{k}={v}"]
    return a


def abstand_km(b1: float, l1: float, b2: float, l2: float) -> float:
    p1, p2, dl = math.radians(b1), math.radians(b2), math.radians(l2 - l1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


def station_wgs84(r: dict) -> tuple[float, float] | None:
    """Breite und Länge der Station aus station_lage des Rezepts (WGS84 oder Rechts-/Hochwert mit EPSG, über
    klimacheck_core.standort); None, wenn station_lage fehlt."""
    lage = r.get("station_lage")
    if not lage:
        return None
    if {"breite", "laenge"} <= set(lage):
        return float(lage["breite"]), float(lage["laenge"])
    from klimacheck_core.standort import nach_wgs84
    return nach_wgs84(float(lage["rechtswert"]), float(lage["hochwert"]), int(lage["epsg"]))


def herkunft_md(r: dict, prot: dict, summen: dict[str, str]) -> str:
    d = r.get("dwd", {})
    z = [f"# Herkunft: {r['name']}", "",
         f"Gebaut mit `antrieb_bauen.py` aus dem Rezept `{r.get('_rezept', '')}`, Commit {commit()}.", "",
         "## Station", "",
         f"- Stationsexport `{r['station']}` (Stundenmittel Avg/Min/Max), Stationszeit UTC+{prot['zeit_station_utc']:g}.",
         f"- Tage {', '.join(r['tage'])}; {prot['zeitbezug']}.",
         "- Wind wie gemessen (Mindestwind je Fall und Rechenart, DECISIONS W1); "
         + (f"Richtung fest {prot['richtung']:g}° (Station misst keine)." if prot.get("richtung") is not None else
            "durchgehend windstill, keine Richtung (Station misst keine; W2).")]
    if r.get("station_hinweis"):
        z.append(f"- {r['station_hinweis']}")
    if d:
        lage = station_wgs84(r)                       # Stationslage der Zuordnung, falls vorhanden
        km = abstand_km(lage[0], lage[1], d["breite"], d["laenge"]) if lage and "breite" in d else None
        z += ["", "## DWD-Station", "",
              f"- Anbieter: Deutscher Wetterdienst, CDC (opendata.dwd.de). Lizenz: {d.get('lizenz', 'CC BY 4.0')}.",
              f"- Station {d.get('station_id')} {d.get('stationsname', '')}, {d.get('hoehe_m', '?')} m, "
              f"{d.get('breite')}° N, {d.get('laenge')}° O"
              + (f"; Abstand zur Stationslage ({lage[0]:.5f}, {lage[1]:.5f}) {km:.1f} km." if km is not None
                 else "."),             # ohne station_lage: Zeile „Nicht zugeordnet“ unter Standort und Stationslage
              f"- Abruf: {d.get('abruf', '?')}; Rohdaten und Spaltenbedeutung: `{d.get('herkunft', '')}`."]
        for k, h in prot.get("dwd", {}).items():
            z.append(f"- {k}: `{h['zip']}` (sha256 `{h['sha256']}`), Produktdatei `{h['produktdatei']}`, "
                     f"genutzt {h['von']} bis {h['bis']} UTC, {h['zeilen']} Zeilen, QN {h['qn']}.")
        z += ["", "Verarbeitung (Einzelheiten in `dwd_cdc.py` und `station_antrieb.py`):",
              "- Summen DS_10, GS_10, LS_10 (J/cm², vorangegangene 10 min) → W/m²-Mittel über [h-30 min, h+30 min).",
              "- sw_global = GS, sw_dif = DS (Messwerte), lw = LS; sw_dir (horizontal) aus den begrenzten Werten: global und "
              "diffus erst auf ≥ 0, diffus dann auf höchstens global, sw_dir = global − diffus; mit diesen Werten wird "
              "auch gerechnet (klimacheck_core.antrieb.reihe_laden).",
              "- PP_10 (hPa, Stationshöhe) zur vollen Stunde als Druck (p_hpa, Feuchteumrechnung)."]
    if prot.get("zelle_3034"):
        from klimacheck_core.messreihe import herkunft_text
        z += herkunft_text({k: prot[k] for k in ("standort", "station_lage", "zelle_3034", "messhoehen_m")},
                           f"Antriebsrezept `{r.get('_rezept', '')}`").rstrip("\n").split("\n")
    else:
        z += ["", "## Standort und Stationslage", "",
              "- Nicht zugeordnet: vor der Verwendung in einem Fall Standort und Stationslage angeben "
              "(Rezeptfelder standort, station_lage, messhoehen_m oder reihe_bauen.py zuordnen)."]
    # Strahlung: Abweichungen wie bei CSV und Upload, dieselbe Kernfunktion; ohne Abweichung kein Eintrag
    # (Nachtrag creu 24.12.2026)
    from klimacheck_core.antrieb import strahlung_text
    from klimacheck_core.reihen_import import strahlung_bericht
    s = strahlung_bericht(prot)
    if s is not None and s["begrenzt"]:
        z += ["", "## Strahlung", ""] + strahlung_text(s).rstrip("\n").split("\n")
    z += ["", "## Eingaben (sha256)", ""] + [f"- `{n}` `{h}`" for n, h in summen.items()]
    return "\n".join(z) + "\n"


def main(argv=None, holer=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("rezept", type=Path)
    a.add_argument("--trocken", action="store_true", help="in einen Temporärordner bauen, Ziel unberührt")
    a.add_argument("--holen", action="store_true", help="vorher DWD-Daten mit dwd_holen.py nach dwd.ordner laden")
    o = a.parse_args(argv)
    r = lies_rezept(o.rezept)
    if o.holen:
        import dwd_holen
        dwd_holen.main(["--rezept", str(o.rezept)], **({"holer": holer} if holer else {}))
        for k in ("strahlung", "druck", "herkunft"):
            r.get("dwd", {}).pop(k, None)
    if not r.get("dwd", {}).get("strahlung"):
        dwd_aus_ordner(r)
    r["_rezept"] = __import__("daten").schluessel(o.rezept)
    ziel = pfad(r["ziel"], ordner(r))
    dateien = eingaben(r)
    fehlt = [str(p) for p in dateien if not p.exists()]
    if fehlt:
        print("Abbruch, Eingaben fehlen (Ziel unberührt):", *fehlt, sep="\n  ")
        return 2
    summen = pruefsummen(dateien)
    stempel = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    if o.trocken:
        neu = Path(tempfile.mkdtemp(prefix="antrieb_trocken_"))
    else:
        neu = ziel.parent / f"{ziel.name}.neu-{stempel}"
    station_antrieb.main(argumente(r, neu))
    prot = json.loads((neu / f"{r['name']}_protokoll.json").read_text(encoding="utf-8"))
    rez = oeffentlich(r)
    (neu / "rezept.json").write_text(json.dumps(dict(rez, rezept=__import__("daten").schluessel(o.rezept), commit=commit(), gebaut=stempel),
                                                ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (neu / "eingaben.sha256").write_text("".join(f"{h}  {n}\n" for n, h in summen.items()), encoding="utf-8")
    (neu / "HERKUNFT.md").write_text(herkunft_md(r, prot, summen), encoding="utf-8")
    if o.trocken:
        print("trocken: gebaut in", neu, "(Ziel unberührt)")
        return 0
    sich = tausche(neu, ziel, stempel)
    print("geschrieben:", ziel)
    if sich:
        print("altes Ergebnis gesichert:", sich)
    return 0


if __name__ == "__main__":
    sys.exit(main())
