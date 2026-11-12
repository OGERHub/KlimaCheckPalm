#!/usr/bin/env python3
"""Antrieb aus einem Rezept bauen: Stationsdaten + DWD-Strahlung/Druck -> FOX, SIMX, KlimaCheck-JSON.

    $PY site/gemeinsam/scripts/antrieb_bauen.py site/gemeinsam/rezepte/antrieb_<fall>.json [--trocken]

Das Rezept (JSON, im Repository) hält alles fest, was station_antrieb.py braucht, dazu die Angaben
zur DWD-Station. Relative Pfade gelten ab Repository-Wurzel, "~" ist das Home.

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
import re
import sys
import tempfile
from pathlib import Path

HIER = Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))
import station_antrieb  # noqa: E402
from standort_bauen import WURZEL, commit, pfad, pruefsummen, tausche  # noqa: E402

PFLICHT = ("name", "station", "inx", "vorlage", "tage", "ziel")


def lies_rezept(datei: Path) -> dict:
    r = json.loads(datei.read_text(encoding="utf-8"))
    fehlen = [k for k in PFLICHT if k not in r]
    if fehlen:
        raise SystemExit(f"{datei.name}: Felder fehlen: {fehlen}")
    return r


def dwd_aus_ordner(r: dict) -> None:
    """dwd.ordner (von dwd_holen.py): herkunft.json der Station lesen und in r["dwd"] übernehmen."""
    d = r.get("dwd", {})
    if not d.get("ordner"):
        return
    o = pfad(d["ordner"])
    kand = [o / d["station_id"] / "herkunft.json"] if d.get("station_id") else sorted(o.glob("*/herkunft.json"))
    kand = [k for k in kand if k.exists()]
    if len(kand) != 1:
        raise SystemExit(f"dwd.ordner {o}: genau eine herkunft.json erwartet, gefunden {len(kand)} "
                         f"(erst holen: dwd_holen.py --rezept …, oder dwd.station_id setzen)")
    h = json.loads(kand[0].read_text(encoding="utf-8"))
    for k in ("station_id", "stationsname", "hoehe_m", "breite", "laenge", "lizenz"):
        d[k] = h[k]
    d["abruf"] = h["abruf_utc"]
    ordner = kand[0].parent
    rel = lambda q: str(q.relative_to(WURZEL)) if q.is_relative_to(WURZEL) else str(q)  # noqa: E731
    d["herkunft"] = rel(ordner / "HERKUNFT.md")
    for pr, ziel in (("solar", "strahlung"), ("air_temperature", "druck")):
        if h["zips"].get(pr):
            d[ziel] = rel(ordner / h["zips"][pr][0])


def eingaben(r: dict) -> list[Path]:
    st = pfad(r["station"])
    e = sorted(st.glob("*.csv")) if st.is_dir() else [st]
    e += [pfad(r["inx"]), pfad(r["vorlage"])]
    for k in ("strahlung", "druck", "herkunft"):
        if r.get("dwd", {}).get(k):
            e.append(pfad(r["dwd"][k]))
    return e


def argumente(r: dict, ziel: Path) -> list[str]:
    a = [str(pfad(r["station"])), "--inx", str(pfad(r["inx"])), "--vorlage", str(pfad(r["vorlage"])),
         "--tage", *r["tage"], "--ziel", str(ziel), "--name", r["name"]]
    for k, opt in (("wind_min", "--wind-min"), ("richtung", "--richtung"), ("station_utc", "--station-utc"),
                   ("start", "--start")):
        if k in r:
            a += [opt, str(r[k])]
    for k in ("strahlung", "druck"):
        if r.get("dwd", {}).get(k):
            a += [f"--{k}", str(pfad(r["dwd"][k]))]
    return a


def abstand_km(b1: float, l1: float, b2: float, l2: float) -> float:
    p1, p2, dl = math.radians(b1), math.radians(b2), math.radians(l2 - l1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


def inx_lage(inx: Path) -> tuple[float, float]:
    t = inx.read_text(encoding="utf-8-sig")
    return (float(re.search(r"<location_Latitude>\s*([-\d.]+)", t).group(1)),
            float(re.search(r"<location_Longitude>\s*([-\d.]+)", t).group(1)))


def herkunft_md(r: dict, prot: dict, summen: dict[str, str]) -> str:
    d = r.get("dwd", {})
    z = [f"# Herkunft: {r['name']}", "",
         f"Gebaut mit `antrieb_bauen.py` aus dem Rezept `{r.get('_rezept', '')}`, Commit {commit()}.", "",
         "## Station am Standort", "",
         f"- Stationsexport `{r['station']}` (Stundenmittel Avg/Min/Max), Stationszeit UTC+{prot['zeit_station_utc']:g}.",
         f"- Tage {', '.join(r['tage'])}; Modellzeit UTC+{prot['zeit_modell_utc']:g} aus der INX `{prot['inx']}`.",
         f"- Wind in {prot['wind_angehoben']} von {len(prot['stunden'])} Stunden auf {prot['wind_min']} m/s angehoben; "
         f"Richtung fest {prot['richtung']:g}° (Station misst keine)."]
    if d:
        b, l = inx_lage(pfad(r["inx"]))
        km = abstand_km(b, l, d["breite"], d["laenge"]) if "breite" in d else None
        z += ["", "## DWD-Station", "",
              f"- Anbieter: Deutscher Wetterdienst, CDC (opendata.dwd.de). Lizenz: {d.get('lizenz', 'CC BY 4.0')}.",
              f"- Station {d.get('station_id')} {d.get('stationsname', '')}, {d.get('hoehe_m', '?')} m, "
              f"{d.get('breite')}° N, {d.get('laenge')}° O" + (f"; Abstand zur INX-Lage ({b}, {l}) {km:.1f} km." if km else "."),
              f"- Abruf: {d.get('abruf', '?')}; Rohdaten und Spaltenbedeutung: `{d.get('herkunft', '')}`."]
        for k, h in prot.get("dwd", {}).items():
            z.append(f"- {k}: `{h['zip']}` (sha256 `{h['sha256']}`), Produktdatei `{h['produktdatei']}`, "
                     f"genutzt {h['von']} bis {h['bis']} UTC, {h['zeilen']} Zeilen, QN {h['qn']}.")
        z += ["", "Verarbeitung (Einzelheiten in `dwd_cdc.py` und `station_antrieb.py`):",
              "- Summen DS_10, GS_10, LS_10 (J/cm², vorangegangene 10 min) → W/m²-Mittel über [h-30 min, h+30 min).",
              "- swDif = DS, swDir = GS − DS (horizontal), lwRad = LS; forceRadClouds 1; Wolken -999.",
              "- PP_10 (hPa, Stationshöhe) zur vollen Stunde als Druck; nur für die Feuchteumrechnung und pProfile."]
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
    r["_rezept"] = str(o.rezept)
    ziel = pfad(r["ziel"])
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
    rez = {k: v for k, v in r.items() if k != "_rezept"}
    (neu / "rezept.json").write_text(json.dumps(dict(rez, rezept=str(o.rezept), commit=commit(), gebaut=stempel),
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
