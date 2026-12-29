#!/usr/bin/env python3
"""Spuren der Testzugänge der Belag-Abnahme (12./13.12.2026) aus dem Betrieb entfernen.

Das Skript ermittelt die Spuren selbst, ausgehend von den Testzugängen testzugang1 und testzugang2:
  - die Zugänge in der Zugangsdatei (Zugangsmodell 2),
  - alle Szenarien, deren Szenarioeigentum einem dieser Zugänge gehört, samt Maßnahmen (Eigentumseintrag und Datei),
  - alle Einträge der gemeinsamen Materialbibliothek, die ein Testzugang zuletzt gespeichert hat (`autor`), und den
    Eintrag „TEST Abnahme – nicht verwenden“, jeweils mit Entwurf und Revisionen.

Abbruch ohne Änderung, wenn den Testzugängen Läufe gehören (Laufordnung oder Jobordner zu ihren Szenarien), wenn ein
anderes Szenario oder ein anderer Bibliothekseintrag ein betroffenes Material verwendet, wenn die Zugangsdatei die
Zugänge noch an anderer Stelle nennt oder wenn ein Zugang fehlt.

Ohne --ausfuehren wird nur geprüft und der Plan gezeigt. Mit --ausfuehren: zuerst Sicherung aller betroffenen Dateien
in einen neuen Ordner (Modus 700, enthält Passwort-Hashes) mit SHA-256 je Datei (SICHERUNG.sha256), Kontrolle der
Kopien, dann Änderung; die Zugangsdatei wird atomar ersetzt und nur, wenn sie sich seit dem Lesen nicht verändert hat.
Das Protokoll (PROTOKOLL.txt im Sicherungsordner) nennt jede Datei mit Prüfsumme vorher und nachher.

    python3 scripts/betrieb_testspuren_entfernen.py \\
        --benutzer ~/.config/klimacheck/benutzer_profile.json --daten /datadisk/klimacheck_daten \\
        --jobs "$KC_JOBS" [--jobs …] [--ausfuehren]

Rückweg: die Dateien aus dem Sicherungsordner an ihre Orte zurückkopieren (Pfade und Prüfsummen in SICHERUNG.sha256).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "web"), str(REPO / "core")]
from klimacheck_web import mitgliedschaft as mg, zugaenge as za  # noqa: E402

ZUGAENGE = ("testzugang1", "testzugang2")
MATERIALNAME = "TEST Abnahme – nicht verwenden"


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


def _kuerzel(daten: Path, sid: str) -> str | None:
    try:
        return json.loads((daten / "projekte" / sid / "projekt.json").read_text(encoding="utf-8")).get("kuerzel")
    except (OSError, ValueError):
        return None


def lauf_muster(sid: str, name: str, kuerzel: str | None = None) -> list[str]:
    """Jobordner eines Szenarios: alt kc_<modell>_<szenario>[_ofl|_rans]_<fassung>_<n>, vom 28.12.2026
    kc_<modell>_<szenario>[_ofl|_rans]_<wetter>_<JJJJMMTT>_<fassung>_<n>, ab 29.12.2026 <kürzel>_<szenario>_<kennung>
    (speicher._kennung_vergeben, Kürzel aus projekt.json). Die Muster können auch Läufe eines Szenarios treffen,
    dessen Name so beginnt. Ein Treffer bricht nur ab, gelöscht wird nichts."""
    muster = [f"kc_{re.sub(r'[^a-z0-9_]', '', sid.lower()) or 'ort'}_{name}_*"]
    if kuerzel:
        muster.append(f"{kuerzel}_{name}_" + "[0-9a-f]" * 8)
    return muster


def planen(benutzer: Path, daten: Path, szenarien: Path, jobs: list[Path], logins=ZUGAENGE) -> dict:
    if not benutzer.is_file():
        raise Abbruch(f"Zugangsdatei fehlt: {benutzer}")
    roh = benutzer.read_bytes()
    d = json.loads(roh)
    if d.get("version") not in (mg.VERSION2, za.VERSION) or not isinstance(d.get("zugaenge"), dict):
        raise Abbruch("Zugangsdatei ist nicht im Zugangsmodell 2")
    zugaenge = {k: z for k, z in d["zugaenge"].items() if z.get("login") in logins}
    if sorted(z["login"] for z in zugaenge.values()) != sorted(logins):
        raise Abbruch(f"Zugänge nicht wie erwartet vorhanden: gefunden {sorted(z['login'] for z in zugaenge.values())}")
    ids = {z["id"] for z in zugaenge.values()}
    namen = ids | set(logins) | {z["alias"] for z in zugaenge.values() if z.get("alias")}
    # Szenarien und Läufe der Testzugänge aus Szenarioeigentum und Laufordnung
    eigentum = sorted(k for k, e in d.get("szenarioeigentum", {}).items() if e.get("ersteller_id") in ids)
    laeufe = sorted(k for k, e in d.get("laufordnung", {}).items() if e.get("ersteller_id") in ids)
    if laeufe:
        raise Abbruch("Den Testzugängen gehören Läufe: " + ", ".join(laeufe))
    rest = {k: v for k, v in d.items() if k not in ("zugaenge", "szenarioeigentum")}
    rest["szenarioeigentum"] = {k: v for k, v in d.get("szenarioeigentum", {}).items() if k not in eigentum}
    rest["zugaenge"] = {k: v for k, v in d["zugaenge"].items() if k not in zugaenge}
    fremd = list(vorkommen(rest, namen))
    if fremd:
        raise Abbruch("Weitere Verweise auf die Testzugänge in der Zugangsdatei: " + ", ".join(fremd))
    dateien, massnahmen = [], {}
    for key in eigentum:
        sid, _, name = key.partition("/")
        p = szenarien / sid / f"{name}.json"
        if not p.is_file():
            raise Abbruch(f"Szenariodatei zum Eigentum {key} fehlt: {p}")
        s = json.loads(p.read_text(encoding="utf-8"))
        if s.get("name") != name or s.get("basis") != sid:
            raise Abbruch(f"Szenario {key} nicht wie erwartet (Name oder Basis)")
        dateien.append(p)
        massnahmen[p] = len(s.get("massnahmen") or [])
        for j in jobs:
            treffer = sorted(x.name for m in lauf_muster(sid, name, _kuerzel(daten, sid)) for x in j.glob(m)) \
                if j.is_dir() else []
            if treffer:
                raise Abbruch(f"Läufe zum Szenario {key} in {j}: {', '.join(treffer)}")
    # Bibliothek: zuletzt von einem Testzugang gespeichert oder der benannte Testeintrag
    bibliothek = daten / "gemeinsam/materialien"
    ordner = {}
    for e in sorted(bibliothek.glob("*/entwurf.json")):
        m = json.loads(e.read_text(encoding="utf-8"))
        if m.get("autor") in logins or m.get("eintrag", {}).get("name") == MATERIALNAME:
            ordner[e.parent] = (m["id"], m.get("eintrag", {}).get("name"), m.get("autor"))
    for o, (ident, _, _) in ordner.items():
        for f in sorted(o.iterdir()):
            if (not f.is_file() or f.suffix != ".json"
                    or json.loads(f.read_text(encoding="utf-8")).get("id") != ident):
                raise Abbruch(f"Bibliotheksordner enthält Fremdes: {f}")
    materialien = {ident for ident, _, _ in ordner.values()}
    # Kein anderes Szenario und kein anderer Bibliothekseintrag verwendet ein betroffenes Material
    for p in sorted(szenarien.glob("*/*.json")):
        if p not in dateien and any(m in p.read_text(encoding="utf-8") for m in materialien):
            raise Abbruch(f"Szenario außerhalb der Testspuren verwendet ein betroffenes Material: {p}")
    for p in sorted(bibliothek.glob("*/*.json")):
        if p.parent not in ordner and any(m in p.read_text(encoding="utf-8") for m in materialien):
            raise Abbruch(f"Anderer Bibliothekseintrag verwendet ein betroffenes Material: {p}")
    neu = json.loads(roh)
    for k in zugaenge:
        del neu["zugaenge"][k]
    for key in eigentum:
        del neu["szenarioeigentum"][key]
    mg.pruefe_bestand(neu)
    return dict(benutzer=benutzer, roh=roh, neu=neu, zugaenge=sorted(zugaenge), eigentum=eigentum,
                szenariodateien=dateien, massnahmen=massnahmen, materialordner=ordner)


def ausfuehren(plan: dict, sicherung: Path) -> list[str]:
    sicherung.mkdir(mode=0o700, parents=True)
    os.chmod(sicherung, 0o700)
    quellen = [plan["benutzer"], *plan["szenariodateien"],
               *[f for o in plan["materialordner"] for f in sorted(o.iterdir())]]
    protokoll, summen = [], []
    for i, q in enumerate(quellen):
        ziel = sicherung / f"{i:03d}_{q.parent.name[:16]}_{q.name}"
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
                     f"Szenarioeigentum {', '.join(plan['eigentum']) or '–'}")
    for p in plan["szenariodateien"]:
        s = sha(p)
        p.unlink()
        protokoll.append(f"Szenariodatei entfernt: {p} ({s}, Maßnahmen: {plan['massnahmen'][p]})")
    for o, (ident, name, autor) in plan["materialordner"].items():
        summen_o = ", ".join(f"{f.name} {sha(f)}" for f in sorted(o.iterdir()))
        shutil.rmtree(o)
        protokoll.append(f"Bibliothekseintrag entfernt: {ident} „{name}“ (autor {autor}): {o} ({summen_o})")
    # Nachkontrolle
    d = json.loads(b.read_text(encoding="utf-8"))
    mg.pruefe_bestand(d)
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
    a = argparse.ArgumentParser(description="Spuren der Testzugänge der Belag-Abnahme (12./13.12.2026) entfernen")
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
    print("Plan (aus den Testzugängen ermittelt):")
    print(f"  Zugangsdatei {benutzer} (SHA-256 {hashlib.sha256(plan['roh']).hexdigest()}):")
    print(f"    Zugänge entfernen: {', '.join(plan['zugaenge'])}")
    print(f"    Szenarioeigentum entfernen: {', '.join(plan['eigentum']) or '–'}")
    for p in plan["szenariodateien"]:
        print(f"  Szenariodatei entfernen: {p} ({sha(p)}, Maßnahmen: {plan['massnahmen'][p]})")
    for od, (ident, name, autor) in plan["materialordner"].items():
        print(f"  Bibliothekseintrag entfernen: {ident} „{name}“ (autor {autor}), {od} "
              f"({len(list(od.iterdir()))} Dateien)")
    if not plan["materialordner"]:
        print("  Bibliothekseinträge: keine")
    print(f"  Läufe geprüft: Laufordnung und {', '.join(map(str, jobs)) or '(kein Jobordner angegeben)'}")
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
