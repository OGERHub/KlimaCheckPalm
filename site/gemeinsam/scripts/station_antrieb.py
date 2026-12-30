#!/usr/bin/env python3
"""Stationsreihe (Stundenexport Avg/Min/Max) als Antrieb für KlimaCheck und PALM.

    $PY site/gemeinsam/scripts/station_antrieb.py <stationsordner> --name <name> --tage 2026-06-26 2026-06-27
        --ziel <ordner> --station-utc <h> [--richtung <grad>]
        [--strahlung <DWD-10min-SOLAR.zip>] [--druck <DWD-10min-TU.zip>]

Für den Alltag: antrieb_bauen.py mit einem Rezept (<KC_DATEN>/projekte/<projekt>/klima/*.json) ruft dies auf.

Schreibt in <ziel>:
- <name>_antrieb.json SimpleForcing-Felder für fall_bauen.py --antrieb (KlimaCheck/PALM), letzter Tag
- <name>_protokoll.json alle Annahmen und die abgeleiteten Stundenwerte

Zeitbezug (Projektleiter 22.12.2026, ersetzt die Zeitzone aus der INX): Die Modellzeit ist fest MEZ (UTC+1), wie in
reihe_bauen.py (MODELLZEIT_UTC_H). Das Protokoll nennt sie in zeit_modell_utc (1.0) und im Klartextfeld zeitbezug.

Annahmen (stehen auch im Protokoll):
- Ein Stundenwert „h:00“ des Exports ist das Mittel über [h, h+1); der Wert zur vollen Stunde ist das
  Mittel der beiden angrenzenden Stundenmittel.
- Stationszeit ist UTC+--station-utc, Pflicht ohne Vorgabe (creu 24.12.2026; z. B. 2 für eine Station in Sommerzeit,
  1 in Winterzeit); Modellzeit MEZ (UTC+1, fest); die Ortszeit eines Falls bestimmt KlimaCheck aus der Zeitzone des
  Standortpakets und dem Lauftag (klimacheck_core.ortszeit, creu 24.12.2026).
- Wind: Stundenmittel wie gemessen (wind = wind_gemessen, DECISIONS W1); den Mindestwind setzt jeder Fall nach
  Rechenart (klimacheck_core.fallrezept.MINDESTWIND_VORGABE). Messhöhe des Winds für PALM aus --messhoehe wind=…
  (Protokoll messhoehen_m; Bezugshöhe des Log-Windprofils, Projektleiter 22.12.2026), sonst 10 m.
- Richtung (Grundsatz W2, creu 24.12.2026): Die Station misst keine Richtung. --richtung ist deshalb Pflicht, ohne
  Vorgabe, außer bei durchgehender Windstille (kein gemessener Wind über 0); die Herkunft im Protokoll ist wie bei CSV
  „--richtung“ (richtung_herkunft), bei Windstille ohne Angabe „Windstille“ mit Richtung null. Fehlt eine Pflichtangabe,
  bricht der Lauf mit Meldung ab (de, en; cli.site.station_utc_required, cli.site.station_direction_required).
- Standort und Stationslage (--standort, --lage-wgs84 oder --lage mit --epsg): Pflicht, bevor die Reihe in einem
  Fall verwendet wird (klimacheck_core.messreihe). Die Stationslage belegt die Zelle der Messreihe.
  Die Zelle eines paketbasierten Falls stammt aus der Gebietsmitte seines Standortpakets.
- Wassertemperatur: liegt im Stationsordner eine Datei wassertemp*.csv, kommt sie wie T als Wert zur
  vollen Stunde ins Protokoll (wasser_c); fall_bauen.py setzt das Tagesmittel als Wassertemperatur.
- Druck: mit --druck PP_10 (Stationshöhe) der DWD-Station zur vollen Stunde, sonst 1000 hPa;
  spezifische Feuchte aus T, rH mit Magnus wie klimacheck_core.antrieb.
- Strahlung: mit --strahlung aus der DWD-Station (dwd_cdc.py): sw_global = GS_10, sw_dif = DS_10,
  sw_dir aus den begrenzten Werten (Direktstrahlung auf die Horizontale, wie Global- und Diffusstrahlung laut DWD):
  global und diffus erst auf ≥ 0, diffus dann auf höchstens global, sw_dir = global − diffus (reihen_import.
  sw_dir_begrenzt, wie bei CSV; GS −2 und DS −3 ergeben 0), lw = LS_10, je W/m²-Mittel über die Stunde um h:00 (UTC aus
  Modellzeit). Ohne --strahlung: keine Strahlungsfelder. Protokoll behält GS und DS als Messwert; gerechnet wird mit
  denselben begrenzten Werten (klimacheck_core.antrieb.reihe_laden); Abweichungen nennt antrieb_bauen.py in HERKUNFT.md
  (antrieb.strahlung_pruefen).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(WURZEL / "core"))
from klimacheck_core.antrieb import mischungsverhaeltnis  # noqa: E402
from klimacheck_core.antrieb import RICHTUNG_WINDSTILLE  # noqa: E402
from klimacheck_core.reihen_import import sw_dir_begrenzt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dwd_cdc  # noqa: E402
from texte import T  # noqa: E402

DATEIEN = {"t": "temp", "rh": "hum", "wind": "wind"}
# Modellzeit fest MEZ = UTC+1 wie reihe_bauen.py (Projektleiter 22.12.2026, ersetzt die Zeitzone aus der INX)
MODELLZEIT_UTC_H = 1.0
# Wind des Idealtags in <name>_antrieb.json (SimpleForcing, fall_bauen --antrieb): bisher der Wert von --wind-min
# (Vorgabe 2,0 m/s); der Idealtag bleibt unverändert (Auftrag S1 23.12.2026, DECISIONS W1).
IDEAL_WIND_10M = 2.0
ZEITBEZUG = ("Modellzeit fest MEZ (UTC+1) wie reihe_bauen.py, Projektleiter 22.12.2026 (ersetzt die Zeitzone aus "
             "der INX); Stationszeit UTC+{station:g}; utc = Modellzeit − 1 h")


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


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("station", type=Path)
    a.add_argument("--tage", nargs="+", required=True, help="ISO-Daten, z. B. 2026-06-26 2026-06-27")
    a.add_argument("--ziel", type=Path, required=True)
    a.add_argument("--name", required=True, help="Name der Reihe (Dateien <name>_protokoll.json, <name>_antrieb.json)")
    # keine Vorgaben (creu 24.12.2026): --station-utc Pflicht, --richtung Pflicht außer bei Windstille (W2)
    a.add_argument("--richtung", type=float,
                   help="feste Windrichtung in Grad (Station misst keine; Pflicht außer bei Windstille)")
    a.add_argument("--station-utc", type=float, help="Stationszeit als Stunden gegen UTC (Pflicht, keine Vorgabe)")
    a.add_argument("--strahlung", type=Path, help="DWD-CDC-ZIP 10_minutes/solar (DS_10, GS_10, LS_10)")
    a.add_argument("--druck", type=Path, help="DWD-CDC-ZIP 10_minutes/air_temperature (PP_10)")
    sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "core"))
    from klimacheck_core import messreihe
    messreihe.argumente(a)
    o = a.parse_args(argv)
    if o.station_utc is None:
        raise SystemExit(T("cli.site.station_utc_required"))
    zuordnung = messreihe.aus_argumenten(o)
    tage = [dt.date.fromisoformat(t) for t in o.tage]
    name = o.name
    r = {k: lies_reihe(finde(o.station, v)) for k, v in DATEIEN.items()}
    wasser_datei = next(iter(sorted(p for p in o.station.glob("*.csv") if p.name.lower().startswith("wassertemp"))), None)
    if wasser_datei:                                   # optional: Wassertemperatur (Fluss/Gewässer am Standort)
        r["wasser"] = lies_reihe(wasser_datei)
    tz_modell = MODELLZEIT_UTC_H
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
                 "wind": round(w_mess, 3), "q_gkg": round(1000 * q / (1 + q), 4),
                 "p_hpa": round(p_h / 100, 2)}
            if "druck" not in dwd:                # ohne DWD-Druck angenommen (Punkt 2, creu 24.12.2026)
                s["p_hpa_herkunft"] = "angenommen"
            if "wasser" in r:
                s["wasser_c"] = round(zur_vollen_stunde(r["wasser"], t_st), 3)
            if "strahlung" in dwd:
                w = dwd["strahlung"][0]
                gs, ds, ls = (dwd_cdc.stundenwert(w, t_utc, k) for k in ("GS_10", "DS_10", "LS_10"))
                s.update(sw_global=round(gs, 1), sw_dif=round(ds, 1), sw_dir=sw_dir_begrenzt(round(gs, 1), round(ds, 1)),
                         lw=round(ls, 1))
            stunden.append(s)
    # W2: Wind über 0 ohne Richtung kommt in keiner Rechnung vor; die Station misst keine Richtung
    windstill = all(s["wind_gemessen"] <= 0 for s in stunden)
    if o.richtung is None and not windstill:
        raise SystemExit(T("cli.site.station_direction_required"))
    richtung_herkunft = "--richtung" if o.richtung is not None else RICHTUNG_WINDSTILLE
    o.ziel.mkdir(parents=True, exist_ok=True)

    letzter = [s for s in stunden if s["modellzeit"].startswith(tage[-1].isoformat())]

    # KlimaCheck / PALM: SimpleForcing-Felder, Stunden in Stationszeit (UTC+--station-utc)
    lok = [s for s in stunden if s["stationszeit"].startswith(tage[-1].isoformat())]
    if len(lok) < 24:
        lok = letzter
    hh = lambda s: int(s["stationszeit"][11:13])
    t_lo, t_hi = min(lok, key=lambda s: s["t_c"]), max(lok, key=lambda s: s["t_c"])
    r_lo, r_hi = min(lok, key=lambda s: s["rh"]), max(lok, key=lambda s: s["rh"])
    antrieb = {"t_min": t_lo["t_c"], "h_t_min": hh(t_lo), "t_max": t_hi["t_c"], "h_t_max": hh(t_hi),
               "rh_min": r_lo["rh"], "h_rh_min": hh(r_lo), "rh_max": r_hi["rh"], "h_rh_max": hh(r_hi),
               # W2 (creu 24.12.2026): durchgehend windstill ohne --richtung → Idealtag windstill, ohne Richtung
               "wind_10m": 0.0 if o.richtung is None and windstill else IDEAL_WIND_10M, "richtung": o.richtung}
    (o.ziel / f"{name}_antrieb.json").write_text(json.dumps({"werte": antrieb, "tag": tage[-1].isoformat(),
                                                             "zeit": f"UTC+{o.station_utc:g}"}, indent=1),
                                                encoding="utf-8")
    (o.ziel / f"{name}_protokoll.json").write_text(json.dumps({
        "station": str(o.station), "tage": o.tage,
        "zeit_station_utc": o.station_utc, "zeit_modell_utc": tz_modell,
        "zeitbezug": ZEITBEZUG.format(station=o.station_utc),
        "richtung": o.richtung, "richtung_herkunft": richtung_herkunft, "druck_hpa": None if "druck" in dwd else p_pa / 100,
        "wasser": wasser_datei.name if wasser_datei else None,
        "dwd": {k: v[1] for k, v in dwd.items()}, "stunden": stunden,
        **(zuordnung or {})},
        indent=1), encoding="utf-8")
    print(f"{name}: {len(stunden)} Stunden, Modellzeit MEZ UTC+{tz_modell:g} (fest), Station UTC+{o.station_utc:g}; "
          "Wind wie gemessen (Mindestwind je Fall)")
    print("KlimaCheck:", antrieb)
    return 0


if __name__ == "__main__":
    sys.exit(main())
