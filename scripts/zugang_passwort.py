#!/usr/bin/env python3
"""Passwort eines Zugangs (Zugangsmodell 2) am Rechner setzen, ohne Weboberfläche.

    $PY scripts/zugang_passwort.py <login>            # neues Zufallspasswort, wird einmal ausgegeben
    $PY scripts/zugang_passwort.py <login> --eingeben # Passwort selbst eingeben (zweimal, mindestens 8 Zeichen)

Bestehende Sitzungen des Zugangs enden. Nutzerdatei: KC_BENUTZER, Vorgabe ~/.config/klimacheck/benutzer_profile.json.
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from klimacheck_web import benutzer  # noqa: E402


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("login")
    a.add_argument("--eingeben", action="store_true")
    o = a.parse_args(argv)
    datei = Path(os.environ.get("KC_BENUTZER", "~/.config/klimacheck/benutzer_profile.json")).expanduser()
    q = {"login": o.login}
    if o.eingeben:
        pw = getpass.getpass(f"Neues Passwort für {o.login}: ")
        if pw != getpass.getpass("Noch einmal: "):
            print("Abgebrochen: nicht gleich.", file=sys.stderr)
            return 2
        q["passwort"] = pw
    try:
        aus = benutzer.Benutzer(datei).verwalten("passwort_neu", q, set())
    except ValueError as e:
        print(f"Abgebrochen: {e}", file=sys.stderr)
        return 2
    print(f"{o.login}: neues Passwort gesetzt" + ("" if o.eingeben else f": {aus['startpasswort']}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
