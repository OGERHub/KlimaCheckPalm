#!/usr/bin/env python3
"""Sitzungsschlüssel erzeugen und das Adminpasswort als Hash hinterlegen (Umgebungsdatei, docs/web/de/netzbetrieb.md).

    python3 scripts/geheimnisse.py sitzungsschluessel [--schreiben]   # KC_SITZUNG_SCHLUESSEL, Zufall
    python3 scripts/geheimnisse.py adminpasswort [--schreiben]        # fragt zweimal, KC_ADMIN_PASSWORT_HASH

Ohne --schreiben wird nur die Zeile ausgegeben. Mit --schreiben wird sie in die Umgebungsdatei
(KC_UMGEBUNG, Vorgabe ~/.config/klimacheck/umgebung.sh) eingetragen; die alte Datei wird vorher als
<datei>.vor-<Zeitstempel> gesichert. ``adminpasswort --schreiben`` entfernt die Klartextzeile KC_ADMIN_PASSWORT
und legt, falls noch keiner da ist, einen Sitzungsschlüssel an (ohne ihn wäre keine Adminanmeldung möglich).
Ein neuer Sitzungsschlüssel beendet alle Sitzungen; danach den Webserver neu starten.
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import secrets
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from klimacheck_web import zugaenge  # noqa: E402


def zeile(name: str, wert: str) -> str:
    if "'" in wert:
        raise ValueError("Wert darf kein Hochkomma enthalten")
    return f"export {name}='{wert}'"


def eintragen(datei: Path, neu: dict[str, str | None]) -> Path:
    """Zeilen setzen (Wert) oder entfernen (None); übrige Zeilen bleiben."""
    alt = datei.read_text(encoding="utf-8") if datei.exists() else ""
    zeilen = alt.splitlines()
    for name, wert in neu.items():
        muster = re.compile(rf"^\s*export\s+{name}=")
        zeilen = [z for z in zeilen if not muster.match(z)]
        if wert is not None:
            zeilen.append(zeile(name, wert))
    sicherung = datei.with_name(datei.name + ".vor-" + datetime.now().strftime("%Y%m%d-%H%M%S"))
    if datei.exists():
        shutil.copy2(datei, sicherung)
    datei.parent.mkdir(parents=True, exist_ok=True)
    tmp = datei.with_name(datei.name + ".neu")
    tmp.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, datei)
    return sicherung


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("was", choices=("sitzungsschluessel", "adminpasswort"))
    a.add_argument("--schreiben", action="store_true")
    a.add_argument("--umgebung", type=Path,
                   default=Path(os.environ.get("KC_UMGEBUNG", "~/.config/klimacheck/umgebung.sh")).expanduser())
    o = a.parse_args(argv)
    neu: dict[str, str | None] = {}
    if o.was == "sitzungsschluessel":
        neu["KC_SITZUNG_SCHLUESSEL"] = secrets.token_urlsafe(36)
    else:
        pw = getpass.getpass("Neues Adminpasswort (mindestens 12 Zeichen): ")
        if len(pw) < 12 or pw != getpass.getpass("Noch einmal: "):
            print("Abgebrochen: zu kurz oder nicht gleich.", file=sys.stderr)
            return 2
        neu["KC_ADMIN_PASSWORT_HASH"] = zugaenge.passwort_hash(pw)
        neu["KC_ADMIN_PASSWORT"] = None
        vorhanden = o.umgebung.exists() and re.search(r"(?m)^\s*export\s+KC_SITZUNG_SCHLUESSEL=",
                                                      o.umgebung.read_text(encoding="utf-8"))
        if not vorhanden and not os.environ.get("KC_SITZUNG_SCHLUESSEL"):
            neu["KC_SITZUNG_SCHLUESSEL"] = secrets.token_urlsafe(36)
    if not o.schreiben:
        for k, v in neu.items():
            print(zeile(k, v) if v is not None else f"# Zeile {k} entfernen")
        return 0
    s = eintragen(o.umgebung, neu)
    print(f"eingetragen in {o.umgebung} ({', '.join(neu)}); Sicherung {s.name}. Webserver neu starten.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
