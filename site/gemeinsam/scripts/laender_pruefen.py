#!/usr/bin/env python3
"""Quellenrezepte der Länder live gegen die Dienste prüfen.

    $PY site/gemeinsam/scripts/laender_pruefen.py [he nrw …] [--json bericht.json]

Je Quelle: WFS/WMS/WCS-GetCapabilities erreichbar, Titel wie im Rezept, Featuretyp, Ebenen bzw. Coverage
vorhanden, Lizenzmerkmal (lizenz_merkmal) im Capabilities-Text; Download-Verzeichnis mit
index.json erreichbar und Kacheln nach dem Muster vorhanden. Quellen ohne Abrufweg (art null)
werden als offen gemeldet. Exitcode 1, wenn eine Prüfung scheitert. Läuft auf dem eigenen Rechner
(die Arbeitsumgebung des Assistenten erreicht die Dienste nicht).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import laender  # noqa: E402


def abrufen(url: str) -> tuple[int, bytes, dict]:
    req = urllib.request.Request(url, headers={"User-Agent": "klimacheck laender_pruefen.py"})
    with urllib.request.urlopen(req, timeout=90) as r:
        return r.status, r.read(), {"last_modified": r.headers.get("Last-Modified")}


def muster_regex(muster: str) -> re.Pattern:
    teile = re.split(r"(\{x\}|\{y\}|\{jahr\})", muster)
    return re.compile("^" + "".join(r"\d+" if t in ("{x}", "{y}", "{jahr}") else re.escape(t) for t in teile) + "$")


def pruefe_quelle(name: str, q: dict, holer=abrufen) -> dict:
    erg = {"quelle": name, "titel": q["titel"], "art": q["art"], "befunde": [], "ok": True}
    def fehler(text):
        erg["befunde"].append(text); erg["ok"] = False
    if q["art"] is None:
        erg.update(ok=None, befunde=[f"offen: {q.get('bemerkung', 'kein Abrufweg')}"])
        return erg
    try:
        if q["art"] in ("wfs", "wms", "wcs"):
            dienst = q["art"].upper()
            st, b, kopf = holer(f"{q['url']}?SERVICE={dienst}&REQUEST=GetCapabilities")
            t = b.decode("utf-8", "replace")
            erg["status"] = st
            titel = re.search(r"<(?:\w+:)?Title>([^<]+)</(?:\w+:)?Title>", t)
            if not titel or titel.group(1).strip() != q["titel"]:
                fehler(f"Titel {titel.group(1).strip() if titel else None!r} statt {q['titel']!r}")
            if q.get("featuretyp") and q["featuretyp"].split(":")[-1] not in t:
                fehler(f"Featuretyp {q['featuretyp']} fehlt")
            if q.get("coverage") and not re.search(rf"<(?:\w+:)?CoverageId>{re.escape(q['coverage'])}<", t):
                fehler(f"Coverage {q['coverage']} fehlt")
            for e in q.get("ebenen", []):
                if f"<Name>{e}</Name>" not in t:
                    fehler(f"Ebene {e} fehlt")
            if q.get("lizenz_merkmal") and q["lizenz_merkmal"].lower() not in t.lower():
                fehler(f"Lizenzmerkmal {q['lizenz_merkmal']!r} nicht in den Capabilities")
        elif q["art"] == "verzeichnis":
            st, b, kopf = holer(q["url"] + q["index"])
            erg["status"] = st
            erg["last_modified"] = kopf.get("last_modified")
            namen = re.findall(r'"name"\s*:\s*"([^"]+)"', b.decode("utf-8", "replace"))
            rx = muster_regex(q["muster"])
            n = sum(1 for x in namen if rx.match(x))
            erg["kacheln"] = n
            if n == 0:
                fehler(f"keine Datei nach Muster {q['muster']} in {q['index']}")
        else:
            fehler(f"unbekannte Art {q['art']!r}")
    except Exception as e:  # noqa: BLE001
        fehler(f"nicht erreichbar: {type(e).__name__}: {e}")
    return erg


def main(argv=None, holer=abrufen) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("laender", nargs="*", help=f"Vorgabe: alle ({', '.join(laender.verfuegbar())})")
    a.add_argument("--json", type=Path)
    o = a.parse_args(argv)
    bericht = {"geprueft_utc": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), "laender": {}}
    schlecht = 0
    for kz in o.laender or laender.verfuegbar():
        r = laender.lade(kz)
        print(f"{r['name']} ({r['land']}), Rezept geprüft {r['geprueft']}")
        zeilen = []
        for name, q in r["quellen"].items():
            e = pruefe_quelle(name, q, holer)
            zeilen.append(e)
            marke = {True: "ok   ", False: "FEHLT", None: "offen"}[e["ok"]]
            zusatz = f", {e['kacheln']} Kacheln" if "kacheln" in e else ""
            print(f"  {marke} {name:6s} {q['titel']}{zusatz}" + "".join(f"\n          {b}" for b in e["befunde"]))
            schlecht += e["ok"] is False
        bericht["laender"][kz] = zeilen
    if o.json:
        o.json.write_text(json.dumps(bericht, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 1 if schlecht else 0


if __name__ == "__main__":
    sys.exit(main())
