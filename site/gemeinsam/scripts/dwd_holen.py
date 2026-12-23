#!/usr/bin/env python3
"""DWD-CDC-10-Minuten-Daten abrufen: nächste Station suchen, ZIPs, Stationsliste und
Datensatzbeschreibung laden, Herkunft mit Prüfsummen schreiben.

    $PY site/gemeinsam/scripts/dwd_holen.py --rezept <KC_DATEN>/projekte/<projekt>/klima/<rezept>.json
    $PY site/gemeinsam/scripts/dwd_holen.py --lage 50.77 8.76 --von 2026-06-26 --bis 2026-06-27 \\
        --ziel $KC_DATEN/gemeinsam/dwd [--produkte solar air_temperature] [--station 01639]

Mit --rezept kommen Lage (station_lage des Rezepts: breite/laenge in WGS84 oder rechtswert/hochwert mit epsg,
umgerechnet über klimacheck_core.standort; fehlt sie, Abbruch msg.forcing.dwd_recipe_location_required), Zeitraum
(tage) und Zielordner (dwd.ordner relativ zum Rezept, sonst <KC_DATEN>/gemeinsam/dwd) aus dem Antriebsrezept. Ergebnis in <ziel>/<Stations-ID>/: die ZIPs unverändert,
die Stationslisten, die Beschreibungs-PDFs, herkunft.json (liest antrieb_bauen.py) und HERKUNFT.md.

Ablauf wie meteoGermany/src/helper/direktdownload.R: Verzeichnis listen, recent/ und historical/,
nur fehlende Dateien laden; zusätzlich Last-Modified und sha256 je Datei. Eine Station gilt, wenn sie
in den Stationslisten aller Produkte steht und den Zeitraum abdeckt; gewählt wird die nächste.
Die Daten stehen unter CC BY 4.0 („Datenbasis: Deutscher Wetterdienst“, https://www.dwd.de/copyright).
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

BASIS = "https://opendata.dwd.de/climate_environment/CDC/observations_germany/climate/10_minutes/"
PRODUKTE = ("solar", "air_temperature")
LIZENZ = "CC BY 4.0, Datenbasis: Deutscher Wetterdienst (https://www.dwd.de/copyright)"
WURZEL = Path(__file__).resolve().parents[3]


def abrufen(url: str) -> tuple[bytes, dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "klimacheck dwd_holen.py"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), {"last_modified": r.headers.get("Last-Modified"), "status": r.status}


def links(html: str) -> list[str]:
    return [h for h in re.findall(r'href="([^"?]+)"', html) if not h.startswith("../") and "/" not in h.rstrip("/")]


def stationsliste(text: str) -> dict[str, dict]:
    out = {}
    for z in text.splitlines()[2:]:
        t = z.split()
        if len(t) < 9 or not t[0].isdigit():
            continue
        out[f"{int(t[0]):05d}"] = {"von": t[1], "bis": t[2], "hoehe_m": float(t[3]), "breite": float(t[4]),
                                   "laenge": float(t[5]), "name": " ".join(t[6:-2]), "bundesland": t[-2],
                                   "abgabe": t[-1]}
    return out


def abstand_km(b1, l1, b2, l2) -> float:
    p1, p2, dl = math.radians(b1), math.radians(b2), math.radians(l2 - l1)
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def holen(lage, von: dt.date, bis: dt.date, ziel: Path, produkte=PRODUKTE, station=None, holer=abrufen) -> dict:
    jetzt = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
    dateien, listen = {}, {}

    def lade(url: str, name: str, ordner: Path, schon=None) -> Path:
        b, kopf = schon or holer(url)
        ordner.mkdir(parents=True, exist_ok=True)
        p = ordner / name
        alt = sha256(p.read_bytes()) if p.exists() else None
        p.write_bytes(b)
        h = sha256(b)
        dateien[name] = {"url": url, "sha256": h, "bytes": len(b), "last_modified": kopf.get("last_modified"),
                         "abruf_utc": jetzt, "vorher": "neu" if alt is None else ("unverändert" if alt == h else "ersetzt")}
        print(f"  {dateien[name]['vorher']:11s} {name}  sha256 {h[:12]}…")
        return p

    # 1) Stationslisten aller Produkte (recent/ und historical/), Station wählen
    for pr in produkte:
        for teil in ("recent", "historical"):
            html = holer(f"{BASIS}{pr}/{teil}/")[0].decode("latin-1")
            name = next((n for n in links(html) if n.endswith("Beschreibung_Stationen.txt")), None)
            if name:
                listen[(pr, teil)] = (name, holer(f"{BASIS}{pr}/{teil}/{name}"))
    kandidaten, meta = None, {}
    for pr in produkte:
        ids = set()
        for teil in ("historical", "recent"):                 # recent zuletzt: aktuelle Lage gewinnt
            if (pr, teil) in listen:
                st = stationsliste(listen[(pr, teil)][1][0].decode("latin-1"))
                ids |= {k for k, v in st.items() if v["von"] <= f"{von:%Y%m%d}" and v["bis"] >= f"{bis:%Y%m%d}"}
                meta.update(st)
        kandidaten = ids if kandidaten is None else kandidaten & ids
    if station:
        sid = f"{int(station):05d}"
        if sid not in kandidaten:
            raise SystemExit(f"Station {sid} deckt {von}–{bis} nicht in allen Produkten {list(produkte)} ab")
    else:
        if not kandidaten:
            raise SystemExit(f"keine Station deckt {von}–{bis} in allen Produkten {list(produkte)} ab")
        sid = min(kandidaten, key=lambda k: abstand_km(lage[0], lage[1], meta[k]["breite"], meta[k]["laenge"]))
    st = meta[sid]
    km = abstand_km(lage[0], lage[1], st["breite"], st["laenge"])
    ordner = ziel / sid
    print(f"Station {sid} {st['name']} ({st['bundesland']}), {st['hoehe_m']:g} m, {km:.1f} km")

    # 2) Stationslisten und Beschreibungen ablegen
    for (pr, teil), (name, (b, kopf)) in listen.items():
        lade(f"{BASIS}{pr}/{teil}/{name}", f"{pr}_{teil}_{name}", ordner, (b, kopf))
    for pr in produkte:
        for n in links(holer(f"{BASIS}{pr}/")[0].decode("latin-1")):
            if n.endswith(".pdf"):
                lade(f"{BASIS}{pr}/{n}", n, ordner)

    # 3) Daten-ZIPs: recent (…_<SID>_akt.zip); reicht dessen Produktdatei nicht, historical nach Namensspanne
    zips = {}
    for pr in produkte:
        rec = [n for n in links(holer(f"{BASIS}{pr}/recent/")[0].decode("latin-1")) if n.endswith(f"_{sid}_akt.zip")]
        gewaehlt = []
        if len(rec) == 1:
            p = lade(f"{BASIS}{pr}/recent/{rec[0]}", rec[0], ordner)
            with zipfile.ZipFile(p) as z:
                m = [re.search(r"_(\d{8})_(\d{8})_\d{5}\.txt$", n) for n in z.namelist()]
                span = next((x.groups() for x in m if x), None)
            gewaehlt.append(rec[0])
            if span and span[0] <= f"{von:%Y%m%d}" and span[1] >= f"{bis:%Y%m%d}":
                zips[pr] = gewaehlt
                continue
        for n in links(holer(f"{BASIS}{pr}/historical/")[0].decode("latin-1")):
            m = re.search(rf"_{sid}_(\d{{8}})_(\d{{8}})_hist\.zip$", n)
            if m and m.group(1) <= f"{bis:%Y%m%d}" and m.group(2) >= f"{von:%Y%m%d}":
                lade(f"{BASIS}{pr}/historical/{n}", n, ordner)
                gewaehlt.append(n)
        zips[pr] = gewaehlt
        if len(gewaehlt) > 1:
            print(f"  Hinweis {pr}: {len(gewaehlt)} ZIPs; antrieb_bauen nutzt die erste, die den Zeitraum abdeckt")

    h = {"anbieter": "Deutscher Wetterdienst, Climate Data Center (opendata.dwd.de)", "lizenz": LIZENZ,
         "station_id": sid, "stationsname": st["name"], "bundesland": st["bundesland"], "hoehe_m": st["hoehe_m"],
         "breite": st["breite"], "laenge": st["laenge"], "abgabe": st["abgabe"], "lage_anfrage": list(lage),
         "abstand_km": round(km, 2), "zeitraum": [von.isoformat(), bis.isoformat()], "abruf_utc": jetzt,
         "zips": zips, "dateien": dateien, "werkzeug": "dwd_holen.py"}
    (ordner / "herkunft.json").write_text(json.dumps(h, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md = [f"# DWD-Station {sid} {st['name']}: 10-Minuten-Werte", "",
          f"Anbieter: {h['anbieter']}. Lizenz: {LIZENZ}.",
          f"Station laut Stationsliste: {st['bundesland']}, {st['hoehe_m']:g} m, {st['breite']}° N, {st['laenge']}° O, "
          f"Daten {st['von']}–{st['bis']}, Abgabe „{st['abgabe']}“; {km:.1f} km von der angefragten Lage "
          f"({lage[0]}, {lage[1]}).", f"Abruf {jetzt} mit `dwd_holen.py`, Zeitraum {von}–{bis}.", "",
          "| Datei | URL | Last-Modified | sha256 |", "| --- | --- | --- | --- |"]
    md += [f"| `{n}` | {d['url']} | {d['last_modified'] or '–'} | `{d['sha256']}` |" for n, d in dateien.items()]
    md += ["", "Spaltenbedeutung und Zeitbezug stehen in den abgelegten DESCRIPTION-/BESCHREIBUNG-PDFs;",
           "wie sie verarbeitet werden, in `dwd_cdc.py` und `station_antrieb.py`."]
    (ordner / "HERKUNFT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("geschrieben:", ordner / "herkunft.json")
    return h


def aus_rezept(rezept: Path) -> tuple:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from antrieb_bauen import lies_rezept, station_wgs84
    from daten import gemeinsam
    from standort_bauen import ordner, pfad
    from klimacheck_core.meldungen import Meldung
    r = lies_rezept(rezept)
    # Lage der Station aus der Zuordnung des Rezepts (Projektleiter 22.12.2026, statt aus der INX)
    lage = station_wgs84(r)
    if lage is None:
        raise Meldung("msg.forcing.dwd_recipe_location_required",
                      f"{rezept.name}: station_lage fehlt (breite/laenge oder rechtswert/hochwert/epsg); "
                      "die nächste DWD-Station wird zur Stationslage gesucht", recipe=rezept.name)
    tage = [dt.date.fromisoformat(t) for t in r["tage"]]
    d = r.get("dwd", {})
    # Zeitraum in UTC um einen Tag nach vorn erweitert: Modelltag 00:00 (UTC+1) braucht Werte vom Vortag
    zielordner = pfad(d["ordner"], ordner(r)) if d.get("ordner") else gemeinsam() / "dwd"
    return (lage, tage[0] - dt.timedelta(days=1), tage[-1],
            zielordner, tuple(d.get("produkte", PRODUKTE)), d.get("station_id"))


def main(argv=None, holer=abrufen) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--rezept", type=Path)
    a.add_argument("--lage", nargs=2, type=float, metavar=("BREITE", "LAENGE"))
    a.add_argument("--von"); a.add_argument("--bis")
    a.add_argument("--ziel", type=Path)
    a.add_argument("--produkte", nargs="+")
    a.add_argument("--station")
    o = a.parse_args(argv)
    if o.rezept:
        lage, von, bis, ziel, produkte, station = aus_rezept(o.rezept)
    else:
        if not (o.lage and o.von and o.bis and o.ziel):
            a.error("ohne --rezept sind --lage, --von, --bis und --ziel nötig")
        lage, von, bis, ziel, produkte, station = (tuple(o.lage), dt.date.fromisoformat(o.von),
                                                   dt.date.fromisoformat(o.bis), o.ziel, tuple(PRODUKTE), None)
    holen(lage, von, bis, ziel, tuple(o.produkte or produkte), o.station or station, holer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
