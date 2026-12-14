#!/usr/bin/env python3
"""Gemessene Strahlung in den dynamischen Treiber schreiben (PALM radiation_scheme 'external').

    python3 strahlung_einfuegen.py <job>/INPUT/<fall>_dynamic <job>/<fall>_strahlung.json

Läuft nach pmeteo (PALM-meteo, Task synthetic liefert keine Strahlung) in einer Umgebung mit netCDF4,
z. B. der PALM-meteo-venv; der Batch-Läufer (web/klimacheck_web/batch.py) ruft es auf, wenn
fall_bauen.py --antrieb-reihe eine <fall>_strahlung.json geschrieben hat.

Geschrieben wird wie in PALM-meteo (palmmeteo_stdplugins/write.py, radiation): Dimension und
Variable time_rad (s ab origin_date_time), rad_sw_in, rad_sw_in_dif, rad_lw_in (lod 1, W/m2), f4,
Füllwert -9999. PALM liest sie in radiation_init und interpoliert linear (radiation_model_mod.f90,
PALM 25.10.1). Abbruch, wenn der Treiber schon Strahlung hat oder die Reihe die Randzeiten
(Variable time) nicht abdeckt.
"""
from __future__ import annotations

import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path

VARIABLEN = ("rad_sw_in", "rad_sw_in_dif", "rad_lw_in")
FUELL = -9999.0


def pruefen(s: dict, treiber_zeiten) -> list[str]:
    """Befunde zum Inhalt der Strahlungs-JSON gegen die Randzeiten des Treibers (ohne netCDF4)."""
    b = []
    tr = s["time_rad"]
    if not tr or tr[0] != 0.0 or not all(math.isfinite(x) for x in tr) or any(y <= x for x, y in zip(tr, tr[1:])):
        b.append("time_rad muss bei 0 beginnen und streng steigen")
    for v in VARIABLEN:
        if len(s[v]) != len(tr):
            b.append(f"{v}: {len(s[v])} Werte für {len(tr)} Zeiten")
        if any(x < 0 or not math.isfinite(x) for x in s[v]):
            b.append(f"{v}: negative oder ungültige Werte")
    if any(d > g + 1e-6 for d, g in zip(s["rad_sw_in_dif"], s["rad_sw_in"])):
        b.append("rad_sw_in_dif größer als rad_sw_in")
    if len(treiber_zeiten) and tr and max(treiber_zeiten) > tr[-1]:
        b.append(f"Strahlung endet bei {tr[-1]:.0f} s, Treiber reicht bis {max(treiber_zeiten):.0f} s (PALM RAD0039)")
    return b


def einfuegen(treiber: Path, strahlung: Path) -> dict:
    from netCDF4 import Dataset, num2date
    s = json.loads(strahlung.read_text(encoding="utf-8"))
    with Dataset(treiber, "a") as nc:
        if "time_rad" in nc.dimensions or any(v in nc.variables for v in VARIABLEN):
            raise SystemExit(f"{treiber.name} hat schon Strahlung; pmeteo neu laufen lassen")
        try:
            zeitachse = nc.variables['time']
            if not zeitachse.units.lower().startswith('seconds since '):
                raise ValueError('Dynamic Driver muss Modellsekunden verwenden')
            # PALM-meteo erzeugt die Zeitachse aus den UTC-Stempeln der Fallkonfiguration.
            utc_treiber = num2date(0, zeitachse.units, calendar=getattr(zeitachse,'calendar','standard'),
                                  only_use_cftime_datetimes=False, only_use_python_datetimes=True).replace(tzinfo=timezone.utc)
            utc_strahlung = datetime.fromisoformat(s['origin_utc'])
            if utc_strahlung.tzinfo is None:
                utc_strahlung = utc_strahlung.replace(tzinfo=timezone.utc)
            zeiten = zeitachse[:].tolist()
            if not zeiten or any(t is None or not math.isfinite(t) for t in zeiten):
                raise ValueError('Ungültige Zeitachse im Dynamic Driver')
        except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as exc:
            raise SystemExit(f'Abbruch, Treiber unverändert: Zeitursprung fehlt oder ist ungültig ({exc})') from exc
        if utc_treiber != utc_strahlung:
            raise SystemExit(f'Abbruch, Treiber unverändert: UTC-Ursprung Strahlung {utc_strahlung.isoformat()} '
                             f'weicht vom Dynamic Driver {utc_treiber.isoformat()} ab')
        befunde = pruefen(s, zeiten)
        if befunde:
            raise SystemExit("Abbruch, Treiber unverändert:\n  " + "\n  ".join(befunde))
        nc.createDimension("time_rad", len(s["time_rad"]))
        v = nc.createVariable("time_rad", "f4", ("time_rad",), fill_value=FUELL)
        v[:] = s["time_rad"]
        for name in VARIABLEN:
            v = nc.createVariable(name, "f4", ("time_rad",), fill_value=FUELL)
            v.setncatts({"lod": 1, "units": "W/m2"})
            v[:] = s[name]
        nc.setncattr("klimacheck_strahlung", f"{s['quelle']}; ab {s['origin_utc']} UTC; {s['bezug']}")
    return {"treiber": str(treiber), "zeiten": len(s["time_rad"]), "bis_s": s["time_rad"][-1],
            "max_sw_in": max(s["rad_sw_in"])}


def main(argv=None) -> int:
    a = sys.argv[1:] if argv is None else argv
    if len(a) != 2:
        print(__doc__.splitlines()[2].strip()); return 2
    print("Strahlung eingetragen:", einfuegen(Path(a[0]), Path(a[1])))
    return 0


if __name__ == "__main__":
    sys.exit(main())
