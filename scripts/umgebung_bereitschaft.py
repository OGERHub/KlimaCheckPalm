#!/usr/bin/env python3
"""Nur lesende Bereitschaftsprüfung einer Umgebungsdatei vor der Übernahme von Schritt A und der Härtung in den Betrieb.

  python3 scripts/umgebung_bereitschaft.py ~/.config/klimacheck/umgebung.sh

Meldet je Punkt nur „ok“ oder „nicht ok“, nie Werte oder Zeilennummern (die Datei enthält Schlüssel):
  KC_PUBLIC_MODE, KC_ZUGANG  ok, wenn keine Zeile sie setzt (dieselbe Erkennung wie web/starten.sh und Installer)
  KC_HOST                    ok, wenn die letzte Zuweisung 127.0.0.1 ist, leer ist oder keine da ist (starten.sh
                             nimmt dann 127.0.0.1); Ausdrücke mit $, ` oder mehreren Wörtern gelten als nicht ok
  KC_ADMIN_PASSWORT_HASH     ok, wenn die letzte Zuweisung ein gültiger scrypt-Hash ist (Härtung 13.12.2026: ohne
                             ihn startet der Dienst nicht; ein Klartext-KC_ADMIN_PASSWORT gilt nicht mehr)
  KC_SITZUNG_SCHLUESSEL      ok, wenn die letzte Zuweisung mindestens 32 Zeichen hat
  Bei beiden zählen nur wörtliche Werte (einfache Anführungszeichen wie von scripts/geheimnisse.py oder ohne $ und `);
  was die Shell erst ersetzen würde, gilt als nicht ok.
Rückgabe 0: alles ok, 1: mindestens ein Punkt nicht ok, 2: Datei fehlt, ist ein Symlink oder nicht lesbar.
Die Datei wird nicht ausgeführt und nicht verändert. Die Prozessumgebung prüft web/starten.sh beim Start selbst.
"""
from __future__ import annotations

import os
import re
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "install"))
import konfiguration  # noqa: E402
from klimacheck_web import zugaenge  # noqa: E402

HOST = re.compile(r"^\s*(?:export\s+)?KC_HOST=(.*)$")


def wert(zeilen, name: str) -> str | None:
    """Wörtlicher Wert der letzten Zuweisung; None, wenn keine da ist oder die Shell etwas ersetzen würde."""
    muster = re.compile(rf"^\s*(?:export\s+)?{name}=(.*)$")
    werte = [m[1] for z in zeilen if (m := muster.match(z))]
    if not werte:
        return None
    roh = werte[-1].strip()
    try:
        teile = shlex.split(roh, comments=True)
    except ValueError:
        return None
    if len(teile) != 1:
        return "" if not teile else None
    if not roh.startswith("'") and ("$" in roh or "`" in roh):
        return None
    return teile[0]


def host_ok(zeilen) -> bool:
    werte = [m[1] for z in zeilen if (m := HOST.match(z))]
    if not werte:
        return True
    roh = werte[-1]
    if "$" in roh or "`" in roh or ";" in roh:
        return False
    try:
        teile = shlex.split(roh, comments=True)
    except ValueError:
        return False
    return teile in ([], [""], ["127.0.0.1"])


def main(argv=None) -> int:
    de = konfiguration.sprachmodul.kommandozeilensprache(os.environ.get("KC_SPRACHE")) != "en"
    if not argv or len(argv) != 1:
        print("Aufruf: umgebung_bereitschaft.py DATEI" if de else "Usage: umgebung_bereitschaft.py FILE", file=sys.stderr)
        return 2
    datei = Path(argv[0]).expanduser()
    try:
        if datei.is_symlink() or not datei.is_file():
            raise OSError
        text = datei.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        print(f"{datei}: nicht geprüft (fehlt, Symlink oder nicht lesbar)" if de
              else f"{datei}: not checked (missing, symlink or unreadable)", file=sys.stderr)
        return 2
    zeilen = text.splitlines()
    alt = {name for _, name in konfiguration.altzeilen(datei)}
    befund = {name: name not in alt for name in konfiguration.ENTFALLEN}
    befund["KC_HOST"] = host_ok(zeilen)
    befund["KC_ADMIN_PASSWORT_HASH"] = zugaenge.hash_gueltig(wert(zeilen, "KC_ADMIN_PASSWORT_HASH") or "")
    befund["KC_SITZUNG_SCHLUESSEL"] = len(wert(zeilen, "KC_SITZUNG_SCHLUESSEL") or "") >= 32
    for name, ok in befund.items():
        print(f"{name}: {'ok' if ok else ('nicht ok' if de else 'not ok')}")
    return 0 if all(befund.values()) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
