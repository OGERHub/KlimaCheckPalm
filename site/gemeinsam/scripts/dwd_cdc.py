#!/usr/bin/env python3
"""DWD-CDC-10-Minuten-Produkt (ZIP von opendata.dwd.de) lesen, prüfen und zu Stundenwerten machen.

    $PY site/gemeinsam/scripts/dwd_cdc.py <zip> --von 2026-06-26 --bis 2026-06-28 [--csv auszug.csv]

Baustein für station_antrieb.py; die Kommandozeile zeigt Herkunft und Kennzahlen eines Zeitraums
und kann ihn als CSV ausschreiben. Gelesen wird die ZIP selbst, nichts wird entpackt abgelegt.

Prüfungen (Konventionen wie in meteoGermany/src/functions/fun_clim_data.R, read_one_product_file):
- genau eine Produktdatei produkt_zehn_min_<kurz>_<JJJJMMTT>_<JJJJMMTT>_<SID>.txt in der ZIP;
- jede Zeile trägt die Stations-ID aus dem Dateinamen;
- -999 ist Fehlwert (None); fehlt ein Wert, den ein Stundenwert braucht, bricht der Lauf ab.

Zeit und Einheiten laut DWD-Datensatzbeschreibungen (DESCRIPTION_*.pdf, von dwd_holen.py in <KC_DATEN>/gemeinsam/dwd/<SID>/ abgelegt):
- MESS_DATUM ist UTC (recent/); Summen (DS_10, GS_10, LS_10 in J/cm²) gelten für die
  vorangegangenen 10 Minuten, der Stempel ist also das Intervallende.
- Stundenwert einer Summe zur vollen Stunde t: Mittel über [t-30 min, t+30 min), das sind die
  sechs Stempel t-20 ... t+30; W/m² = J/cm² · 10⁴ / 600 s.
- Augenblickswerte (PP_10, TT_10, RF_10): der Wert mit Stempel t.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import io
import re
import sys
import zipfile
from pathlib import Path

MUSTER = re.compile(r"^produkt_zehn_min_([a-z]+)_(\d{8})_(\d{8})_(\d{5})\.txt$")
FEHLWERT = -999.0
J_CM2_10MIN_ZU_W_M2 = 1e4 / 600.0
SUMMEN = {"DS_10", "GS_10", "LS_10"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def lies(zip_pfad: Path, von: dt.datetime | None = None, bis: dt.datetime | None = None) -> tuple[dict, dict]:
    """(werte, herkunft): werte[UTC-Zeitstempel] = {Spalte: float|None}; von/bis einschließlich."""
    with zipfile.ZipFile(zip_pfad) as z:
        prod = [n for n in z.namelist() if MUSTER.match(Path(n).name)]
        if len(prod) != 1:
            raise SystemExit(f"{zip_pfad.name}: genau eine Produktdatei erwartet, gefunden {prod}")
        m = MUSTER.match(Path(prod[0]).name)
        sid = int(m.group(4))
        text = io.TextIOWrapper(z.open(prod[0]), encoding="latin-1")
        kopf = [k.strip() for k in next(text).split(";")]
        if kopf[:2] != ["STATIONS_ID", "MESS_DATUM"]:
            raise SystemExit(f"{prod[0]}: unerwarteter Kopf {kopf}")
        spalten = [k for k in kopf[2:] if k and k != "eor"]
        werte, qn = {}, set()
        for z_ in text:
            f = [x.strip() for x in z_.split(";")]
            if len(f) < 2 or not f[0]:
                continue
            if int(f[0]) != sid:
                raise SystemExit(f"{prod[0]}: Stations-ID {f[0]} passt nicht zum Dateinamen ({sid})")
            t = dt.datetime.strptime(f[1], "%Y%m%d%H%M")
            if (von and t < von) or (bis and t > bis):
                continue
            zeile = {}
            for k, v in zip(kopf[2:], f[2:]):
                if k in spalten:
                    x = float(v)
                    zeile[k] = None if x == FEHLWERT else x
            qn.add(zeile.get("QN"))
            werte[t] = zeile
    herkunft = {"zip": zip_pfad.name, "sha256": sha256(zip_pfad), "produktdatei": prod[0],
                "produkt": m.group(1), "station_id": f"{sid:05d}", "spalten": spalten,
                "zeit": "UTC", "zeilen": len(werte), "qn": sorted(q for q in qn if q is not None),
                "von": min(werte).isoformat() if werte else None, "bis": max(werte).isoformat() if werte else None}
    return werte, herkunft


def stundenwert(werte: dict, t: dt.datetime, spalte: str) -> float:
    """Wert zur vollen Stunde t (UTC); Summen als W/m²-Mittel über [t-30, t+30), sonst Wert bei t."""
    if spalte in SUMMEN:
        stempel = [t + dt.timedelta(minutes=m) for m in (-20, -10, 0, 10, 20, 30)]
    else:
        stempel = [t]
    x = []
    for s in stempel:
        v = werte.get(s, {}).get(spalte)
        if v is None:
            raise SystemExit(f"DWD {spalte}: Wert fehlt bei {s:%Y-%m-%d %H:%M} UTC (gebraucht für {t:%H:%M})")
        x.append(v)
    m = sum(x) / len(x)
    return m * J_CM2_10MIN_ZU_W_M2 if spalte in SUMMEN else m


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("zip", type=Path)
    a.add_argument("--von", required=True, help="Datum (UTC), einschließlich")
    a.add_argument("--bis", required=True, help="Datum (UTC), einschließlich bis 23:50")
    a.add_argument("--csv", type=Path)
    o = a.parse_args(argv)
    von = dt.datetime.fromisoformat(o.von)
    bis = dt.datetime.fromisoformat(o.bis) + dt.timedelta(hours=23, minutes=50)
    werte, h = lies(o.zip, von, bis)
    for k, v in h.items():
        print(f"{k}: {v}")
    if o.csv:
        sp = h["spalten"]
        z = ["MESS_DATUM_UTC;" + ";".join(sp)]
        z += [f"{t:%Y%m%d%H%M};" + ";".join("" if w.get(k) is None else f"{w[k]:g}" for k in sp)
              for t, w in sorted(werte.items())]
        o.csv.write_text("\n".join(z) + "\n", encoding="utf-8")
        print("geschrieben:", o.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
