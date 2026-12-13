#!/usr/bin/env python3
"""Unterrichtsprofildatei für Schritt B der Nutzerverwaltung umstellen: Schlüssel „aktiv“ entfernen oder fehlende Datei anlegen.

Schritt B (DECISIONS 13.12.2026): Das aktive Unterrichtsprofil entfällt. web/starten.sh bricht ab, wenn die
Profildatei fehlt oder noch „aktiv“ enthält; zur Laufzeit gibt es keinen Rückfall auf die mitgelieferte Vorlage mehr.

  python3 scripts/profildatei_umstellen.py                         # Trockenlauf, Datei aus KC_PROFILE/KC_DATEN
  python3 scripts/profildatei_umstellen.py --anwenden              # mit Sicherung und Prüfsummen
  python3 scripts/profildatei_umstellen.py DATEI --anwenden        # ausdrücklich genannte Datei

Ohne DATEI gilt derselbe Pfad wie im Server: KC_PROFILE, sonst <KC_DATEN>/gemeinsam/unterrichtsprofile.json
(KC_DATEN sonst ~/klimacheck_daten). Nur die Standardbibliothek: läuft auch mit dem System-Python.

- „aktiv“ vorhanden: Sicherung <datei>.vor-umstellung-<UTC-Zeit> (gleiche Prüfsumme wie vorher), dann atomares
  Schreiben ohne „aktiv“, mit denselben Dateirechten; alle übrigen Schlüssel und ihre Reihenfolge bleiben.
- Datei fehlt: aus der Vorlage web/klimacheck_web/unterrichtsprofile.json anlegen (Rechte 0600, nie überschreiben).
- Ungültige Datei (kein JSON, kein Objekt, version/profile falsch) oder Symlink: nichts ändern, Rückgabe 2.
Rückgabe: 0 nichts (mehr) zu tun, 1 Trockenlauf mit nötiger Änderung, 2 Fehler. Die volle Schemaprüfung macht
danach der Start (profile.startpruefung).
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
VORLAGE = REPO / "web/klimacheck_web/unterrichtsprofile.json"
DATEN_VORGABE = "~/klimacheck_daten"        # wie core/klimacheck_core/ablage.py (VORGABE)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def vorgabepfad() -> Path:
    wert = os.environ.get("KC_PROFILE")
    if wert:
        return Path(wert).expanduser()
    daten = Path(os.environ.get("KC_DATEN") or DATEN_VORGABE).expanduser().resolve()
    return daten / "gemeinsam/unterrichtsprofile.json"


def schreiben(ziel: Path, inhalt: bytes, modus: int, *, ersetzen: bool) -> None:
    fd, tmp = tempfile.mkstemp(prefix=f".{ziel.name}.", dir=ziel.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), modus)
            f.write(inhalt)
            f.flush()
            os.fsync(f.fileno())
        if ersetzen:
            os.replace(tmp, ziel)
        else:
            os.link(tmp, ziel)               # scheitert, falls die Datei inzwischen besteht
    finally:
        Path(tmp).unlink(missing_ok=True)


def anlegen(datei: Path, anwenden: bool) -> int:
    print(f"{datei}: fehlt; Vorlage: {VORLAGE}")
    if not anwenden:
        print("Trockenlauf: nichts geändert. Anlegen mit --anwenden.")
        return 1
    datei.parent.mkdir(parents=True, exist_ok=True)
    try:
        schreiben(datei, VORLAGE.read_bytes(), 0o600, ersetzen=False)
    except FileExistsError:
        print(f"Datei ist inzwischen vorhanden: {datei}; nichts geändert", file=sys.stderr)
        return 2
    print(f"Angelegt aus der Vorlage: {datei}")
    print(f"SHA-256: {sha(datei)}")
    return 0


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("datei", type=Path, nargs="?", help="Profildatei (sonst KC_PROFILE bzw. KC_DATEN)")
    a.add_argument("--anwenden", action="store_true", help="ändern (sonst nur anzeigen)")
    args = a.parse_args(argv)
    datei: Path = args.datei or vorgabepfad()
    if datei.is_symlink():
        print(f"Symlink, nicht geändert: {datei}", file=sys.stderr)
        return 2
    if not datei.exists():
        return anlegen(datei, args.anwenden)
    if not datei.is_file():
        print(f"Keine reguläre Datei: {datei}", file=sys.stderr)
        return 2
    try:
        d = json.loads(datei.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print(f"{datei}: kein lesbares JSON; nichts geändert", file=sys.stderr)
        return 2
    if not isinstance(d, dict) or d.get("version") != 1 or not isinstance(d.get("profile"), dict) or not d["profile"]:
        print(f"{datei}: keine Unterrichtsprofildatei (version 1 mit profile erwartet); nichts geändert", file=sys.stderr)
        return 2
    if "aktiv" not in d:
        print(f"{datei}: kein Schlüssel „aktiv“; nichts zu tun.")
        return 0
    print(f"{datei}: Schlüssel „aktiv“ vorhanden ({len(d['profile'])} Profile bleiben unverändert)")
    if not args.anwenden:
        print("Trockenlauf: nichts geändert. Entfernen mit --anwenden.")
        return 1
    vorher = sha(datei)
    modus = datei.stat().st_mode & 0o7777
    stempel = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sicherung = datei.with_name(f"{datei.name}.vor-umstellung-{stempel}")
    if sicherung.exists():
        print(f"Sicherung besteht schon: {sicherung}", file=sys.stderr)
        return 2
    shutil.copy2(datei, sicherung)
    os.chmod(sicherung, modus)
    if sha(sicherung) != vorher:
        print(f"Sicherung weicht ab: {sicherung}; nichts geändert", file=sys.stderr)
        return 2
    neu = {k: v for k, v in d.items() if k != "aktiv"}
    schreiben(datei, (json.dumps(neu, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8"), modus,
              ersetzen=True)
    rest = "aktiv" in json.loads(datei.read_text(encoding="utf-8"))
    print(f"Sicherung: {sicherung}")
    print(f"SHA-256 vorher (= Sicherung): {vorher}")
    print(f"SHA-256 nachher:              {sha(datei)}")
    print(f"Entfernt: „aktiv“; verbleibend: {'ja' if rest else 'nein'}")
    return 2 if rest else 0


if __name__ == "__main__":
    sys.exit(main())
