#!/usr/bin/env python3
"""Standortpaket aus einem Rezept bauen: Eingaben prüfen, bauen, sicher ersetzen.

    $PY site/gemeinsam/scripts/standort_bauen.py <KC_DATEN>/projekte/<projekt>/basis/standort.json [--trocken]

Das Rezept (JSON, im Repository) hält alles fest, was envimet_standort.py braucht: INX, Listen,
Lage, Standardprofil. Relative Pfade gelten ab Repository-Wurzel, "~" ist das Home.

Namensregel (gleich wie site/<ordner>/standort.json): "name" ist die technische Kennung; Paketordner
ist im Projekt <projekt>/paket, sonst $KC_PAKETE/<name> (Vorgabe <KC_DATEN>/pakete); "titel" der Anzeigename im
Paket. "land" verweist auf das Quellenrezept site/gemeinsam/laender/<land>.json; "herkunft_hinweis"
benennt, woher das Modell stammt und was dabei fehlt, und landet mit INX und Listen in den Paketquellen.

Ablauf, damit nichts verloren geht:
1. Fehlt eine Eingabe, bricht der Lauf ab; das Ziel bleibt unberührt.
2. Gebaut und geprüft wird vollständig, bevor geschrieben wird; Befunde brechen ab.
3. --trocken endet hier und zeigt, welche Eingaben sich seit dem letzten Paket geändert haben.
4. Geschrieben wird in einen Nachbarordner <ziel>.neu; erst wenn er vollständig ist, wandert das
   alte Paket nach <eltern>/.sicherung/<ordner>_<Zeitstempel> und der neue Ordner an seine Stelle.
   Scheitert der Tausch, wird das alte Paket zurückgelegt.
5. Ins Paket kommen rezept.json (mit Commit), eingaben.sha256 und bericht.json.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(WURZEL / "core"))
from klimacheck_core import ablage  # noqa: E402


def pfad(p: str, basis: Path | None = None) -> Path:
    """Relativ zum Ordner der Rezeptdatei (basis, docs/ablage.md), ohne basis zum Code-Repo; "~" = Home."""
    q = Path(p).expanduser()
    return q if q.is_absolute() else ((basis or WURZEL) / q).resolve()


def ordner(r: dict) -> Path | None:
    return Path(r["_ordner"]) if r.get("_ordner") else None


def oeffentlich(r: dict) -> dict:
    """Rezept ohne interne Felder (_ordner, _rezept) zum Ablegen im Ergebnis."""
    return {k: v for k, v in r.items() if not k.startswith("_")}


def pakete() -> Path:
    return ablage.unter("KC_PAKETE", "pakete")


def ziel_von(r: dict) -> Path:
    """Paketordner: im Projekt <projekt>/paket (Projektordner = name), sonst <pakete>/<name> bzw. "ziel"."""
    from daten import projekt_von
    pr = projekt_von(ordner(r)) if ordner(r) else None
    if pr is not None and not r.get("ziel"):
        if pr.name != r["name"]:
            raise SystemExit(f"Rezept {r['name']!r} liegt im Projekt {pr.name!r} (Namensregel: gleich)")
        return pr / "paket"
    z = pfad(r["ziel"], ordner(r)) if r.get("ziel") else pakete() / r["name"]
    if z.name != r["name"]:
        raise SystemExit(f"Rezept {r['name']!r}: Paketordner {z} heißt nicht wie das Rezept (Namensregel)")
    return z


def lies_rezept(datei: Path) -> dict:
    r = json.loads(datei.read_text(encoding="utf-8"))
    fehlen = [k for k in ("name", "inx", "listen") if k not in r]
    if fehlen:
        raise SystemExit(f"{datei.name}: Felder fehlen: {fehlen}")
    r["_ordner"] = str(Path(datei).resolve().parent)
    return r


def paketquellen(r: dict, summen: dict[str, str]) -> list[dict]:
    """Quellen für paket.json: Modell (INX mit Prüfsumme und Herkunftshinweis), Parameterlisten, Lage."""
    from daten import schluessel
    inx = pfad(r["inx"], ordner(r))
    q = [{"inhalt": "Gebäude, Boden, Pflanzen (Modell)",
          "quelle": f"ENVI-met-Modell {inx.name}", "sha256": summen.get(schluessel(inx)),
          **({"hinweis": r["herkunft_hinweis"]} if r.get("herkunft_hinweis") else {})},
         {"inhalt": "Materialien und Pflanzenparameter",
          "quelle": ", ".join(pfad(x, ordner(r)).name for x in r["listen"])}]
    if r.get("lage"):
        q.append({"inhalt": "Lage und Drehung", "quelle": f"{pfad(r['lage'], ordner(r)).name} (envimet_lage.py)"})
    return q


def eingaben(r: dict) -> list[Path]:
    e = [pfad(r["inx"], ordner(r))] + [pfad(x, ordner(r)) for x in r["listen"]]
    if r.get("lage"):
        e.append(pfad(r["lage"], ordner(r)))
    return e


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def pruefsummen(dateien: list[Path]) -> dict[str, str]:
    from daten import schluessel
    return {schluessel(p): sha256(p) for p in dateien}


def alte_summen(ziel: Path) -> dict[str, str]:
    f = ziel / "eingaben.sha256"
    if not f.exists():
        return {}
    out = {}
    for z in f.read_text(encoding="utf-8").splitlines():
        if z.strip():
            h, n = z.split(maxsplit=1)
            out[n.strip()] = h
    return out


def commit() -> str:
    try:
        c = subprocess.run(["git", "-C", str(WURZEL), "rev-parse", "--short", "HEAD"],
                           capture_output=True, text=True, check=True).stdout.strip()
        d = subprocess.run(["git", "-C", str(WURZEL), "status", "--porcelain", "--", "site", "core"],
                           capture_output=True, text=True).stdout.strip()
        return c + ("+lokal" if d else "")
    except (OSError, subprocess.CalledProcessError):
        return "unbekannt"


def tausche(neu: Path, ziel: Path, stempel: str) -> Path | None:
    """neu an die Stelle von ziel; altes Paket nach .sicherung. Gibt den Sicherungsordner zurück."""
    sicherung = None
    if ziel.exists():
        sicherung = ziel.parent / ".sicherung" / f"{ziel.name}_{stempel}"
        sicherung.parent.mkdir(parents=True, exist_ok=True)
        ziel.rename(sicherung)
    try:
        neu.rename(ziel)
    except OSError:
        if sicherung is not None and not ziel.exists():
            sicherung.rename(ziel)
        raise
    return sicherung


def main(argv=None, schreiben=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("rezept", type=Path)
    a.add_argument("--trocken", action="store_true", help="nur bauen, prüfen und Änderungen zeigen")
    o = a.parse_args(argv)
    r = lies_rezept(o.rezept)
    ziel = ziel_von(r)
    dateien = eingaben(r)
    fehlt = [str(p) for p in dateien if not p.is_file()]
    if fehlt:
        print("Abbruch, Eingaben fehlen (Ziel unberührt):", *fehlt, sep="\n  ")
        return 2
    summen = pruefsummen(dateien)
    alt = alte_summen(ziel)
    for n, h in summen.items():
        if alt and alt.get(n) != h:
            print("  geändert seit letztem Paket:" if n in alt else "  neu gegenüber letztem Paket:", n)
    import envimet_parameter as ep
    import envimet_standort as es
    from klimacheck_core.standort import lade_katalog, pruefe
    lage = json.loads(pfad(r["lage"], ordner(r)).read_text(encoding="utf-8")) if r.get("lage") else None
    s, b = es.baue(pfad(r["inx"], ordner(r)), [pfad(x, ordner(r)) for x in r["listen"]], lage,
                   r.get("standardprofil", ep.STANDARDPROFIL))
    s.name = r.get("titel", r["name"])
    b["befunde"] = pruefe(s, lade_katalog())
    print(f"{r['name']}: {b['gitter'][0]}×{b['gitter'][1]} Zellen, Bodensätze {len(b['bodensaetze'])}, "
          f"Gebäudesätze {len(b['gebaeudesaetze'])}, Zellen {b['zellen']}, Bäume {b['baeume']}, "
          f"Warnungen {len(b['warnungen'])}")
    altb = ziel / "bericht.json"
    if altb.exists():
        z = json.loads(altb.read_text(encoding="utf-8")).get("zellen")
        if z and z != b["zellen"]:
            print("  Zellen vorher:", z)
    for f in b["befunde"]:
        print("  BEFUND:", f)
    if b["befunde"]:
        print("Abbruch wegen Befunden (Ziel unberührt).")
        return 1
    if o.trocken:
        print("trocken: nichts geschrieben.")
        return 0
    stempel = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    neu = ziel.parent / f"{ziel.name}.neu-{stempel}"
    if schreiben is None:
        from klimacheck_core.standort import schreibe_paket as schreiben
    schreiben(s, neu, {"quelle": f"ENVI-met {pfad(r['inx'], ordner(r)).name}", "werkzeug": "standort_bauen.py",
                       "land": r.get("land"),
                       **({"wasser_t": r["wasser_t"], "wasser_t_quelle": r.get("wasser_t_quelle")}
                          if r.get("wasser_t") is not None else {})}, quellen=paketquellen(r, summen))
    (neu / "rezept.json").write_text(json.dumps(dict(oeffentlich(r), rezept=__import__("daten").schluessel(o.rezept), commit=commit(),
                                                     gebaut=stempel), ensure_ascii=False, indent=1) + "\n",
                                     encoding="utf-8")
    (neu / "eingaben.sha256").write_text("".join(f"{h}  {n}\n" for n, h in summen.items()), encoding="utf-8")
    (neu / "bericht.json").write_text(json.dumps(b, ensure_ascii=False, indent=1, default=float) + "\n",
                                      encoding="utf-8")
    if r.get("bericht"):
        pfad(r["bericht"], ordner(r)).write_text(json.dumps(b, ensure_ascii=False, indent=1, default=float) + "\n",
                                      encoding="utf-8")
    sich = tausche(neu, ziel, stempel)
    print("geschrieben:", ziel)
    if sich:
        print("altes Paket gesichert:", sich)
    return 0


if __name__ == "__main__":
    sys.exit(main())
