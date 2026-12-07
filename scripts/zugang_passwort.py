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
from klimacheck_web import benutzer, sprachmodul  # noqa: E402
from klimacheck_core.meldungen import Meldung  # noqa: E402


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)
    text = lambda k, **p: sprachmodul.text(f"cli.password.{k}", p, sprache)
    a = argparse.ArgumentParser(description=text("description"))
    a.add_argument("login", help=text("login"))
    a.add_argument("--eingeben", action="store_true", help=text("enter"))
    a.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    o = a.parse_args(argv)
    sprache = sprachmodul.kommandozeilensprache(o.sprache)
    datei = Path(os.environ.get("KC_BENUTZER", "~/.config/klimacheck/benutzer_profile.json")).expanduser()
    q = {"login": o.login}
    if o.eingeben:
        pw = getpass.getpass(text("prompt", login=o.login))
        if pw != getpass.getpass(sprachmodul.text("cli.secrets.prompt_repeat", sprache=sprache)):
            print(text("aborted_mismatch"), file=sys.stderr)
            return 2
        q["passwort"] = pw
    try:
        aus = benutzer.Benutzer(datei).verwalten("passwort_neu", q, set())
    except Meldung as e:
        print(text("aborted_error", error=sprachmodul.meldungstext(e.code, e.params, sprache)), file=sys.stderr)
        return 2
    except ValueError as e:
        print(text("aborted_error", error=str(e)), file=sys.stderr)
        return 2
    print(text("set_entered", login=o.login) if o.eingeben else text("set_generated", login=o.login, password=aus["startpasswort"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
