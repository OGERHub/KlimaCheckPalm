#!/usr/bin/env python3
"""Testspuren der Browserabnahme vom 12./13.12.2026 aus dem Betrieb entfernen (feste Liste, nichts sonst).

Entfernt genau:
  - die Zugänge testzugang1 und testzugang2 aus der Zugangsdatei (Zugangsmodell 2),
  - deren Szenarioeigentum legacy_hof/neu und legacy_hof/abnahme_belag und die beiden Szenariodateien,
  - den Bibliothekseintrag „TEST Abnahme – nicht verwenden“ (eigen:b6a02e2909314b729d518084e437b542).

Ohne --ausfuehren wird nur geprüft und der Plan gezeigt. Mit --ausfuehren: zuerst Sicherung aller betroffenen
Dateien in einen neuen Ordner (Modus 700, enthält Passwort-Hashes) mit SHA-256 je Datei (SICHERUNG.sha256),
Kontrolle der Kopien, dann Änderung; die Zugangsdatei wird atomar ersetzt und nur, wenn sie sich seit dem Lesen
nicht verändert hat. Maßnahmen in den beiden Testszenarien (etwa aus der Browserabnahme) gehen mit ihnen; der
Plan nennt ihre Zahl. Bricht bei jeder Abweichung vom erwarteten Bestand ab, ohne etwas zu ändern (etwa wenn ein
Lauf auf ein Testszenario verweist oder ein anderer Eintrag die Zugänge oder das Material nennt).
Das Protokoll (PROTOKOLL.txt im Sicherungsordner) nennt jede Datei mit Prüfsumme vorher und nachher.

    python3 scripts/betrieb_testspuren_entfernen.py \\
        --benutzer ~/.config/klimacheck/benutzer_profile.json --daten /datadisk/klimacheck_daten [--ausfuehren]

Rückweg: die Dateien aus dem Sicherungsordner an ihre Orte zurückkopieren (Pfade und Prüfsummen im Protokoll).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "web"), str(REPO / "core")]
from klimacheck_core import materialprofile as mp  # noqa: E402
from klimacheck_web import zugaenge as za  # noqa: E402

ZUGAENGE = ("testzugang1", "testzugang2")
SZENARIEN = (("legacy_hof", "neu"), ("legacy_hof", "abnahme_belag"))
MATERIAL = ("eigen:b6a02e2909314b729d518084e437b542", "TEST Abnahme – nicht verwenden")


class Abbruch(Exception):
    pass


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vorkommen(o, werte, pfad=""):
    """Pfade, an denen einer der Werte als Schlüssel oder Text vorkommt."""
    if isinstance(o, dict):
        for k, v in o.items():
            if k in werte:
                yield f"{pfad}/{k}"
            yield from vorkommen(v, werte, f"{pfad}/{k}")
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from vorkommen(v, werte, f"{pfad}[{i}]")
    elif isinstance(o, str) and o in werte:
        yield pfad


def planen(benutzer: Path, daten: Path, szenarien: Path, jobs: list[Path]) -> dict:
    if not benutzer.is_file():
        raise Abbruch(f"Zugangsdatei fehlt: {benutzer}")
    roh = benutzer.read_bytes()
    d = json.loads(roh)
    if d.get("version") != za.VERSION or not isinstance(d.get("zugaenge"), dict):
        raise Abbruch("Zugangsdatei ist nicht im Zugangsmodell 2")
    zugaenge = {k: z for k, z in d["zugaenge"].items() if z.get("login") in ZUGAENGE}
    if sorted(z["login"] for z in zugaenge.values()) != sorted(ZUGAENGE):
        raise Abbruch(f"Zugänge nicht wie erwartet vorhanden: gefunden {sorted(z['login'] for z in zugaenge.values())}")
    ids = {z["id"] for z in zugaenge.values()}
    eigentum = [f"{sid}/{name}" for sid, name in SZENARIEN]
    for key in eigentum:
        e = d.get("szenarioeigentum", {}).get(key)
        if e is None or e.get("ersteller_id") not in ids:
            raise Abbruch(f"Szenarioeigentum {key} fehlt oder gehört nicht einem Testzugang")
    # Keine weiteren Verweise auf die Zugänge (Projekte, Freigaben, Läufe, fremde Szenarien)
    rest = {k: v for k, v in d.items() if k not in ("zugaenge", "szenarioeigentum")}
    rest["szenarioeigentum"] = {k: v for k, v in d.get("szenarioeigentum", {}).items() if k not in eigentum}
    rest["zugaenge"] = {k: v for k, v in d["zugaenge"].items() if k not in zugaenge}
    fremd = list(vorkommen(rest, ids | set(ZUGAENGE)))
    if fremd:
        raise Abbruch("Weitere Verweise auf die Testzugänge: " + ", ".join(fremd))
    dateien, massnahmen = [], {}
    for sid, name in SZENARIEN:
        p = szenarien / sid / f"{name}.json"
        if not p.is_file():
            raise Abbruch(f"Szenariodatei fehlt: {p}")
        s = json.loads(p.read_text(encoding="utf-8"))
        if s.get("name") != name or s.get("basis") != sid:
            raise Abbruch(f"Szenario {sid}/{name} nicht wie erwartet (Name oder Basis)")
        dateien.append(p)
        massnahmen[p] = len(s.get("massnahmen") or [])
        for j in jobs:
            treffer = sorted(x.name for x in j.glob(f"*{sid}_{name}*")) if j.is_dir() else []
            if treffer:
                raise Abbruch(f"Läufe zum Szenario {sid}/{name} in {j}: {', '.join(treffer)}")
    ident, titel = MATERIAL
    ordner = daten / "gemeinsam/materialien" / mp.sha256(ident)
    inhalt = sorted(ordner.iterdir()) if ordner.is_dir() else []
    if [p.name for p in inhalt] != ["entwurf.json"]:
        raise Abbruch(f"Bibliotheksordner nicht wie erwartet: {ordner} ({[p.name for p in inhalt]})")
    m = json.loads(inhalt[0].read_text(encoding="utf-8"))
    if m.get("id") != ident or m.get("eintrag", {}).get("name") != titel:
        raise Abbruch(f"Bibliothekseintrag nicht wie erwartet: {m.get('id')} „{m.get('eintrag', {}).get('name')}“")
    # Kein anderes Szenario und kein anderer Bibliothekseintrag verweist auf das Material
    for p in sorted(szenarien.glob("*/*.json")):
        if p not in dateien and ident in p.read_text(encoding="utf-8"):
            raise Abbruch(f"Szenario verweist auf das Material: {p}")
    for p in sorted((daten / "gemeinsam/materialien").glob("*/*.json")):
        if p.parent != ordner and ident in p.read_text(encoding="utf-8"):
            raise Abbruch(f"Anderer Bibliothekseintrag verweist auf das Material: {p}")
    neu = json.loads(roh)
    for k in zugaenge:
        del neu["zugaenge"][k]
    for key in eigentum:
        del neu["szenarioeigentum"][key]
    za.pruefe(neu)
    return dict(benutzer=benutzer, roh=roh, neu=neu, zugaenge=sorted(zugaenge), eigentum=eigentum,
                szenariodateien=dateien, massnahmen=massnahmen, materialordner=ordner, materialdatei=inhalt[0])


def ausfuehren(plan: dict, sicherung: Path) -> list[str]:
    sicherung.mkdir(mode=0o700, parents=True)
    os.chmod(sicherung, 0o700)
    quellen = [plan["benutzer"], *plan["szenariodateien"], plan["materialdatei"]]
    protokoll, summen = [], []
    for i, q in enumerate(quellen):
        ziel = sicherung / f"{i:02d}_{q.parent.name}_{q.name}"
        shutil.copy2(q, ziel)
        if sha(ziel) != sha(q):
            raise Abbruch(f"Sicherung weicht ab: {q}")
        summen.append(f"{sha(ziel)}  {ziel.name}  <- {q}")
    (sicherung / "SICHERUNG.sha256").write_text("\n".join(summen) + "\n", encoding="utf-8")
    protokoll += ["Sicherung:", *summen]
    # Zugangsdatei: nur ersetzen, wenn seit dem Lesen unverändert
    b = plan["benutzer"]
    vorher = hashlib.sha256(plan["roh"]).hexdigest()
    text = json.dumps(plan["neu"], ensure_ascii=False, indent=2) + "\n"
    modus = b.stat().st_mode & 0o777
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=b.parent, prefix=b.name + ".", delete=False) as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
        temp = Path(f.name)
    try:
        os.chmod(temp, modus)
        if sha(b) != vorher:
            raise Abbruch("Zugangsdatei wurde während des Laufs verändert; nichts geändert (Dienst anhalten, erneut)")
        os.replace(temp, b)
    finally:
        temp.unlink(missing_ok=True)
    protokoll.append(f"Zugangsdatei {b}: {vorher} -> {sha(b)}; entfernt Zugänge {', '.join(plan['zugaenge'])}, "
                     f"Szenarioeigentum {', '.join(plan['eigentum'])}")
    for p in plan["szenariodateien"]:
        s = sha(p)
        p.unlink()
        protokoll.append(f"Szenariodatei entfernt: {p} ({s})")
    s = sha(plan["materialdatei"])
    shutil.rmtree(plan["materialordner"])
    protokoll.append(f"Bibliothekseintrag entfernt: {plan['materialordner']} (entwurf.json {s})")
    # Nachkontrolle
    d = json.loads(b.read_text(encoding="utf-8"))
    za.pruefe(d)
    if any(z.get("login") in ZUGAENGE for z in d["zugaenge"].values()) or any(
            k in d.get("szenarioeigentum", {}) for k in plan["eigentum"]):
        raise Abbruch("Nachkontrolle: Testzugänge oder Szenarioeigentum noch vorhanden")
    alt = json.loads(plan["roh"])
    for k in plan["zugaenge"]:
        del alt["zugaenge"][k]
    for key in plan["eigentum"]:
        del alt["szenarioeigentum"][key]
    if alt != d:
        raise Abbruch("Nachkontrolle: Zugangsdatei weicht außerhalb der entfernten Einträge ab")
    protokoll.append("Nachkontrolle: übrige Zugangsdatei unverändert, Format gültig")
    (sicherung / "PROTOKOLL.txt").write_text("\n".join(protokoll) + "\n", encoding="utf-8")
    return protokoll


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description="Testspuren der Belag-Abnahme vom 12./13.12.2026 aus dem Betrieb entfernen")
    a.add_argument("--benutzer", type=Path, default=Path(os.environ.get("KC_BENUTZER")
                   or "~/.config/klimacheck/benutzer_profile.json"))
    a.add_argument("--daten", type=Path, default=Path(os.environ["KC_DATEN"]) if os.environ.get("KC_DATEN") else None)
    a.add_argument("--szenarien", type=Path, help="Vorgabe: KC_SZENARIEN oder <daten>/szenarien")
    a.add_argument("--jobs", type=Path, action="append", help="Jobordner, die auf Läufe geprüft werden (mehrfach)")
    a.add_argument("--sicherung", type=Path, help="Vorgabe: <Zugangsdatei-Ordner>/sicherung-testspuren-<UTC>")
    a.add_argument("--ausfuehren", action="store_true", help="ändern; ohne nur prüfen und Plan zeigen")
    o = a.parse_args(argv)
    if o.daten is None:
        a.error("--daten oder KC_DATEN angeben")
    benutzer, daten = o.benutzer.expanduser(), o.daten.expanduser()
    szenarien = (o.szenarien or Path(os.environ.get("KC_SZENARIEN") or daten / "szenarien")).expanduser()
    jobs = [p.expanduser() for p in (o.jobs or [Path(p) for p in (os.environ.get("KC_JOBS"),) if p])]
    try:
        plan = planen(benutzer, daten, szenarien, jobs)
    except Abbruch as e:
        print(f"ABBRUCH, nichts geändert: {e}", file=sys.stderr)
        return 1
    print("Plan:")
    print(f"  Zugangsdatei {benutzer} (SHA-256 {hashlib.sha256(plan['roh']).hexdigest()}):")
    print(f"    Zugänge entfernen: {', '.join(plan['zugaenge'])}")
    print(f"    Szenarioeigentum entfernen: {', '.join(plan['eigentum'])}")
    for p in plan["szenariodateien"]:
        print(f"  Szenariodatei entfernen: {p} ({sha(p)}, Maßnahmen: {plan['massnahmen'][p]})")
    print(f"  Bibliothekseintrag entfernen: {plan['materialordner']} (entwurf.json {sha(plan['materialdatei'])})")
    print(f"  Läufe geprüft in: {', '.join(map(str, jobs)) or '(keinem Jobordner)'}")
    if not o.ausfuehren:
        print("Trockenlauf: nichts geändert. Mit --ausfuehren umsetzen.")
        return 0
    sicherung = (o.sicherung or benutzer.parent /
                 ("sicherung-testspuren-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))).expanduser()
    try:
        protokoll = ausfuehren(plan, sicherung)
    except Abbruch as e:
        print(f"ABBRUCH: {e}\nSicherung: {sicherung}", file=sys.stderr)
        return 1
    print("\n".join(protokoll))
    print(f"Sicherung und Protokoll: {sicherung}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
