#!/usr/bin/env python3
"""Stationsreihe (Stundenexport Avg/Min/Max) als Antrieb für ENVI-met, PALM und KlimaCheck.

    $PY site/gemeinsam/scripts/station_antrieb.py <stationsordner> --inx <modell.inx> --vorlage <vorlage.simx>
        --tage 2026-06-26 2026-06-27 --ziel <ordner> [--wind-min 2.0] [--richtung 180] [--station-utc 2]
        [--strahlung <DWD-10min-SOLAR.zip>] [--druck <DWD-10min-TU.zip>]

Für den Alltag: antrieb_bauen.py mit einem Rezept (<KC_DATEN>/projekte/<projekt>/klima/*.json) ruft dies auf.

Schreibt in <ziel>:
- <name>.FOX         ENVI-met Full Forcing (JSON, Aufbau wie try2015.FOX), alle --tage stündlich
- <name>_full.simx   SIMX mit <FullForcing> auf diese FOX (Abschnitt wie geodata2ENVI-met)
- <name>_simple.simx SIMX mit <SimpleForcing> (24 Stundenwerte TAir/Qrel, Index = Uhrzeit) für den letzten Tag
- <name>_antrieb.json SimpleForcing-Felder für fall_bauen.py --antrieb (KlimaCheck/PALM), letzter Tag
- <name>_protokoll.json alle Annahmen und die abgeleiteten Stundenwerte

Annahmen (stehen auch im Protokoll):
- Ein Stundenwert „h:00“ des Exports ist das Mittel über [h, h+1); der Wert zur vollen Stunde ist das
  Mittel der beiden angrenzenden Stundenmittel.
- Stationszeit ist UTC+--station-utc (MESZ = 2). ENVI-met rechnet in der Zeitzone der INX
  (locationTimeZone_Longitude / 15), KlimaCheck in MESZ (fall_bauen --utc-versatz 2).
- Wind: Stundenmittel, angehoben auf mindestens --wind-min (Vorgabe 2,0 m/s; Zahl der angehobenen Stunden im
  Protokoll, wind_angehoben); Richtung fest,
  die Station misst keine. Messhöhe des Winds für PALM aus --messhoehe wind=… (Protokoll messhoehen_m; Bezugshöhe
  des Log-Windprofils, Projektleiter 22.12.2026), sonst 10 m.
- Standort und Stationslage (--standort, --lage-wgs84 oder --lage mit --epsg): Pflicht, bevor die Reihe in einem
  Fall verwendet wird (klimacheck_core.messreihe); die Zelle für PALM kommt daraus, nicht aus der INX-Lage.
- Wassertemperatur: liegt im Stationsordner eine Datei wassertemp*.csv, kommt sie wie T als Wert zur
  vollen Stunde ins Protokoll (wasser_c); fall_bauen.py setzt das Tagesmittel als Wassertemperatur.
- Druck: mit --druck PP_10 (Stationshöhe) der DWD-Station zur vollen Stunde, sonst 1000 hPa;
  spezifische Feuchte aus T, rH mit Magnus wie klimacheck_core.antrieb.
- Strahlung: mit --strahlung aus der DWD-Station (dwd_cdc.py): swDif = DS_10, swDir = GS_10 - DS_10
  (Direktstrahlung auf die Horizontale, wie Global- und Diffusstrahlung laut DWD), lwRad = LS_10,
  je W/m²-Mittel über die Stunde um h:00 (UTC aus Modellzeit); forceRadClouds 1. Wolken bleiben -999.
  Ohne --strahlung: -999, forceRadClouds 0, ENVI-met rechnet die Strahlung mit den Wolken der SIMX.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WURZEL / "core"))
from klimacheck_core.antrieb import mischungsverhaeltnis  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dwd_cdc  # noqa: E402

DATEIEN = {"t": "temp", "rh": "hum", "wind": "wind"}


def lies_reihe(datei: Path) -> dict[dt.datetime, float]:
    zeilen = datei.read_text(encoding="utf-8", errors="replace").splitlines()
    k = next(n for n, z in enumerate(zeilen) if z.startswith("TimeStamp"))
    out = {}
    for z in zeilen[k + 1:]:
        t = z.split(";")
        if len(t) >= 2 and t[1].strip():
            out[dt.datetime.strptime(t[0].strip(), "%d.%m.%Y %H:%M:%S")] = float(t[1].replace(",", "."))
    return out


def finde(ordner: Path, stamm: str) -> Path:
    f = sorted(p for p in ordner.glob("*.csv") if p.name.lower().startswith(stamm))
    if len(f) != 1:
        raise SystemExit(f"{ordner}: genau eine Datei '{stamm}*.csv' erwartet, gefunden {[p.name for p in f]}")
    return f[0]


def zur_vollen_stunde(r: dict, t: dt.datetime) -> float:
    a, b = r.get(t - dt.timedelta(hours=1)), r.get(t)
    if a is None or b is None:
        raise SystemExit(f"Stationswert fehlt um {t} (gebraucht: Stundenmittel davor und danach)")
    return (a + b) / 2


def inx_zeitzone(inx: Path) -> float:
    m = re.search(r"<locationTimeZone_Longitude>\s*([-\d.]+)\s*<", inx.read_text(encoding="utf-8-sig"))
    return float(m.group(1)) / 15.0 if m else 1.0


def setze(text: str, tag: str, wert: str) -> str:
    neu, n = re.subn(r"(<%s>)\s*.*?\s*(</%s>)" % (tag, tag), r"\g<1> %s \g<2>" % wert, text, count=1, flags=re.S)
    if n != 1:
        raise SystemExit(f"Vorlage: <{tag}> nicht gefunden")
    return neu


def ersetze_forcing(text: str, block: str) -> str:
    text = re.sub(r"\s*<SimpleForcing>.*?</SimpleForcing>", "", text, flags=re.S)
    text = re.sub(r"\s*<FullForcing>.*?</FullForcing>", "", text, flags=re.S)
    text = re.sub(r"\s*<LBC>.*?</LBC>", "", text, flags=re.S)
    i = text.index("  <TimeSteps>") if "  <TimeSteps>" in text else text.index("</ENVI-MET_Datafile>")
    return text[:i] + block + text[i:]


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("station", type=Path)
    a.add_argument("--inx", type=Path, required=True)
    a.add_argument("--vorlage", type=Path, required=True, help="SIMX aus ENVI-Guide als Vorlage")
    a.add_argument("--tage", nargs="+", required=True, help="ISO-Daten, z. B. 2026-06-26 2026-06-27")
    a.add_argument("--ziel", type=Path, required=True)
    a.add_argument("--name")
    a.add_argument("--wind-min", type=float, default=2.0)
    a.add_argument("--richtung", type=float, default=180.0)
    a.add_argument("--station-utc", type=float, default=2.0)
    a.add_argument("--start", default="05:00:00", help="Startzeit der SIMX (Modellzeit)")
    a.add_argument("--strahlung", type=Path, help="DWD-CDC-ZIP 10_minutes/solar (DS_10, GS_10, LS_10)")
    a.add_argument("--druck", type=Path, help="DWD-CDC-ZIP 10_minutes/air_temperature (PP_10)")
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
    from klimacheck_core import messreihe
    messreihe.argumente(a)
    o = a.parse_args(argv)
    zuordnung = messreihe.aus_argumenten(o)
    tage = [dt.date.fromisoformat(t) for t in o.tage]
    name = o.name or f"{o.inx.stem}_{tage[0]:%Y%m%d}-{tage[-1]:%Y%m%d}"
    r = {k: lies_reihe(finde(o.station, v)) for k, v in DATEIEN.items()}
    wasser_datei = next(iter(sorted(p for p in o.station.glob("*.csv") if p.name.lower().startswith("wassertemp"))), None)
    if wasser_datei:                                   # optional: Wassertemperatur (Fluss/Gewässer am Standort)
        r["wasser"] = lies_reihe(wasser_datei)
    tz_modell = inx_zeitzone(o.inx)
    versatz = dt.timedelta(hours=o.station_utc - tz_modell)       # Station -> Modellzeit
    p_pa = 100000.0
    dwd = {}
    t_von = dt.datetime.combine(tage[0], dt.time()) - dt.timedelta(hours=tz_modell + 1)
    t_bis = dt.datetime.combine(tage[-1], dt.time(23)) - dt.timedelta(hours=tz_modell - 1)
    for art, z in (("strahlung", o.strahlung), ("druck", o.druck)):
        if z:
            w, h = dwd_cdc.lies(z, t_von, t_bis)
            dwd[art] = (w, h)

    stunden = []
    for tag in tage:
        for h in range(24):
            t_mod = dt.datetime.combine(tag, dt.time(h))
            t_st = t_mod + versatz
            t_c = zur_vollen_stunde(r["t"], t_st)
            rh = min(max(zur_vollen_stunde(r["rh"], t_st), 0.0), 100.0)
            w_mess = zur_vollen_stunde(r["wind"], t_st)
            t_utc = t_mod - dt.timedelta(hours=tz_modell)
            p_h = dwd_cdc.stundenwert(dwd["druck"][0], t_utc, "PP_10") * 100 if "druck" in dwd else p_pa
            q = float(mischungsverhaeltnis(t_c, rh, p_h))
            s = {"modellzeit": t_mod.isoformat(), "stationszeit": t_st.isoformat(), "utc": t_utc.isoformat(),
                 "t_c": round(t_c, 3), "rh": round(rh, 2), "wind_gemessen": round(w_mess, 3),
                 "wind": round(max(w_mess, o.wind_min), 3), "q_gkg": round(1000 * q / (1 + q), 4),
                 "p_hpa": round(p_h / 100, 2)}
            if "wasser" in r:
                s["wasser_c"] = round(zur_vollen_stunde(r["wasser"], t_st), 3)
            if "strahlung" in dwd:
                w = dwd["strahlung"][0]
                gs, ds, ls = (dwd_cdc.stundenwert(w, t_utc, k) for k in ("GS_10", "DS_10", "LS_10"))
                s.update(sw_global=round(gs, 1), sw_dif=round(ds, 1), sw_dir=round(max(gs - ds, 0.0), 1),
                         lw=round(ls, 1))
            stunden.append(s)
    o.ziel.mkdir(parents=True, exist_ok=True)

    leer = {k: -999 for k in ("User", "NO", "NO2", "O3", "PM10", "PM25", "C5H8", "RO2", "HO2")}
    inx_txt = o.inx.read_text(encoding="utf-8-sig")
    lat = float(re.search(r"<location_Latitude>\s*([-\d.]+)", inx_txt).group(1))
    lon = float(re.search(r"<location_Longitude>\s*([-\d.]+)", inx_txt).group(1))
    fox = {"fileType": "ENVI-met JSON Forcing File",
           "metaData": {"fileDescription": "FULL FORCING FOR ENVI-met", "version": 4,
                        "remark": f"Station {o.station.name}, station_antrieb.py; " + (
                            f"Strahlung DWD {dwd['strahlung'][1]['station_id']} (Datenbasis: Deutscher Wetterdienst)"
                            if "strahlung" in dwd else "Strahlung/Wolken nicht gemessen (-999)")},
           "locationData": {"name": o.station.name, "lat": lat, "lon": lon,
                            "timezoneLon": tz_modell * 15, "altitude": 0},
           "timestepList": [{
               "date": s["modellzeit"][:10], "time": s["modellzeit"][11:19], "radSurface": 0, "dataSrc": 2,
               "swDir": s.get("sw_dir", -999), "swDif": s.get("sw_dif", -999), "lwRad": s.get("lw", -999), "lClouds": -999, "mClouds": -999, "hClouds": -999,
               "precipitation": 0, "backgrPollutants": dict(leer),
               "tProfile": [{"height": 2, "value": round(s["t_c"] + 273.15, 3)}],
               "qProfile": [{"height": 2, "value": s["q_gkg"]}],
               "windProfile": [{"height": 10, "wSpdValue": s["wind"], "wDirValue": o.richtung}],
               "pProfile": [{"height": 2, "value": s["p_hpa"]}]} for s in stunden]}
    (o.ziel / f"{name}.FOX").write_text(json.dumps(fox, indent=4), encoding="utf-8")

    vorlage = o.vorlage.read_text(encoding="utf-8-sig")
    letzter = [s for s in stunden if s["modellzeit"].startswith(tage[-1].isoformat())]

    def simx(endung, block, start_tag, dauer):
        t = vorlage
        for tag, wert in (("simName", f"{name}_{endung}"), ("INXFile", o.inx.name),
                          ("filebaseName", f"{name}_{endung}"), ("startDate", f"{start_tag:%d.%m.%Y}"),
                          ("startTime", o.start), ("simDuration", str(dauer)),
                          ("windSpeed", f"{max(letzter[int(o.start[:2])]['wind'], o.wind_min):.5f}"),
                          ("windDir", f"{o.richtung:.5f}")):
            t = setze(t, tag, wert)
        t = re.sub(r"<checksum>\s*\d+\s*</checksum>", "<checksum>0</checksum>", t, count=1)
        (o.ziel / f"{name}_{endung}.simx").write_text("﻿" + ersetze_forcing(t, block), encoding="utf-8")

    tair = ",".join(f"{s['t_c'] + 273.15:.5f}" for s in letzter)
    qrel = ",".join(f"{s['rh']:.5f}" for s in letzter)
    simx("simple", f"\n  <SimpleForcing>\n     <TAir> {tair} </TAir>\n     <Qrel> {qrel} </Qrel>\n  </SimpleForcing>\n",
         tage[-1], 24)
    ff = {"fileName": f"{name}.FOX", "forceT": 1, "forceQ": 1, "forceWind": 1, "forcePrecip": 0,
          "forceRadClouds": 1 if "strahlung" in dwd else 0, "interpolationMethod": 0, "nudging": 0, "nudgingFactor": 1.0, "minFlowsteps": 50,
          "limitWind2500": 0, "maxWind2500": 999.0, "z_0": 0.1}
    block = "\n  <FullForcing>\n" + "".join(f"     <{k}> {v} </{k}>\n" for k, v in ff.items()) + "  </FullForcing>\n"
    h0 = int(o.start[:2])
    simx("full", block, tage[0], 24 * len(tage) - h0)

    # KlimaCheck / PALM: SimpleForcing-Felder, Stunden in Stationszeit (MESZ wie fall_bauen)
    lok = [s for s in stunden if s["stationszeit"].startswith(tage[-1].isoformat())]
    if len(lok) < 24:
        lok = letzter
    hh = lambda s: int(s["stationszeit"][11:13])
    t_lo, t_hi = min(lok, key=lambda s: s["t_c"]), max(lok, key=lambda s: s["t_c"])
    r_lo, r_hi = min(lok, key=lambda s: s["rh"]), max(lok, key=lambda s: s["rh"])
    antrieb = {"t_min": t_lo["t_c"], "h_t_min": hh(t_lo), "t_max": t_hi["t_c"], "h_t_max": hh(t_hi),
               "rh_min": r_lo["rh"], "h_rh_min": hh(r_lo), "rh_max": r_hi["rh"], "h_rh_max": hh(r_hi),
               "wind_10m": o.wind_min, "richtung": o.richtung}
    (o.ziel / f"{name}_antrieb.json").write_text(json.dumps({"werte": antrieb, "tag": tage[-1].isoformat(),
                                                             "zeit": f"UTC+{o.station_utc:g}"}, indent=1),
                                                encoding="utf-8")
    (o.ziel / f"{name}_protokoll.json").write_text(json.dumps({
        "station": str(o.station), "inx": o.inx.name, "vorlage": o.vorlage.name, "tage": o.tage,
        "zeit_station_utc": o.station_utc, "zeit_modell_utc": tz_modell, "wind_min": o.wind_min,
        "richtung": o.richtung, "druck_hpa": None if "druck" in dwd else p_pa / 100,
        "wasser": wasser_datei.name if wasser_datei else None,
        "dwd": {k: v[1] for k, v in dwd.items()}, "stunden": stunden,
        "wind_angehoben": sum(1 for s in stunden if s["wind_gemessen"] < o.wind_min), **(zuordnung or {})},
        indent=1), encoding="utf-8")
    print(f"{name}: {len(stunden)} Stunden, Modellzeit UTC+{tz_modell:g}, Station UTC+{o.station_utc:g}; "
          f"Wind in {sum(1 for s in stunden if s['wind_gemessen'] < o.wind_min)} Stunden auf {o.wind_min} m/s angehoben")
    print("KlimaCheck:", antrieb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
