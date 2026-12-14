#!/usr/bin/env python3
"""Sitzungsschlüssel erzeugen und das Adminpasswort als Hash hinterlegen (Umgebungsdatei, docs/web/de/netzbetrieb.md).

    python3 scripts/geheimnisse.py sitzungsschluessel [--schreiben]   # KC_SITZUNG_SCHLUESSEL, Zufall
    python3 scripts/geheimnisse.py adminpasswort [--schreiben]        # fragt zweimal, KC_ADMIN_PASSWORT_HASH
    python3 scripts/geheimnisse.py adminpasswort --schreiben --wenn-fehlt   # Installer: vorhandener Hash bleibt

--wenn-fehlt (Ersteinrichtung durch install/installieren.sh): Steht in der Umgebungsdatei schon ein gültiger Hash,
ändert sich nichts. Sonst wird ein gültiger Hash aus der Umgebungsvariablen KC_ADMIN_PASSWORT_HASH übernommen
(unbeaufsichtigte Installation) oder das Passwort am Terminal erfragt.

Ohne --schreiben wird nur die Zeile ausgegeben. Mit --schreiben wird sie in die Umgebungsdatei
(KC_UMGEBUNG, Vorgabe ~/.config/klimacheck/umgebung.sh) eingetragen; die alte Datei wird vorher im Sicherungsort
gesichert (`sicherungen/<UTC-Zeit>-geheimnisse/` daneben, 30 Tage, klimacheck_web/sicherungen.py). ``adminpasswort --schreiben`` entfernt die Klartextzeile KC_ADMIN_PASSWORT
und legt, falls noch keiner da ist, einen Sitzungsschlüssel an. Seit 13.12.2026 startet web/starten.sh nur mit
beiden (KC_ADMIN_PASSWORT_HASH und KC_SITZUNG_SCHLUESSEL); ein Klartextpasswort gilt nicht mehr.
Ein neuer Sitzungsschlüssel beendet alle Sitzungen; danach den Webserver neu starten.
"""
from __future__ import annotations

import argparse
import getpass
import os
import re
import secrets
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from klimacheck_web import sicherungen, sprachmodul, zugaenge  # noqa: E402


def T(key: str, **params) -> str:
    return sprachmodul.text(f"cli.secrets.{key}", params, sprachmodul.kommandozeilensprache())


def zeile(name: str, wert: str) -> str:
    if "'" in wert:
        raise ValueError(T("no_quote"))
    return f"export {name}='{wert}'"


def datei_wert(datei: Path, name: str) -> str:
    """Wert einer Zeile export NAME='…' der Umgebungsdatei (ohne Shellauswertung); leer, wenn sie fehlt."""
    if not datei.is_file():
        return ""
    m = re.search(rf"(?m)^\s*export\s+{name}='([^']*)'\s*$", datei.read_text(encoding="utf-8"))
    return m[1] if m else ""


def eintragen(datei: Path, neu: dict[str, str | None]) -> Path | None:
    """Zeilen setzen (Wert) oder entfernen (None); übrige Zeilen bleiben."""
    alt = datei.read_text(encoding="utf-8") if datei.exists() else ""
    zeilen = alt.splitlines()
    for name, wert in neu.items():
        muster = re.compile(rf"^\s*export\s+{name}=")
        zeilen = [z for z in zeilen if not muster.match(z)]
        if wert is not None:
            zeilen.append(zeile(name, wert))
    sicherung = sicherungen.sichern([datei], "geheimnisse") / datei.name if datei.exists() else None
    datei.parent.mkdir(parents=True, exist_ok=True)
    tmp = datei.with_name(datei.name + ".neu")
    tmp.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    os.chmod(tmp, 0o600)
    os.replace(tmp, datei)
    return sicherung


def main(argv=None) -> int:
    sprache = sprachmodul.argv_sprache(argv)
    text = lambda k, **p: sprachmodul.text(f"cli.secrets.{k}", p, sprache)
    a = argparse.ArgumentParser(description=text("description"))
    a.add_argument("was", choices=("sitzungsschluessel", "adminpasswort"), help=text("what"))
    a.add_argument("--schreiben", action="store_true", help=text("write"))
    a.add_argument("--umgebung", type=Path, help=text("env_file"),
                   default=Path(os.environ.get("KC_UMGEBUNG", "~/.config/klimacheck/umgebung.sh")).expanduser())
    a.add_argument("--wenn-fehlt", action="store_true", help=text("if_missing"))
    a.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=sprache))
    o = a.parse_args(argv)
    sprache = sprachmodul.kommandozeilensprache(o.sprache)
    neu: dict[str, str | None] = {}
    if o.was == "sitzungsschluessel":
        neu["KC_SITZUNG_SCHLUESSEL"] = secrets.token_urlsafe(36)
    else:
        vorgabe = os.environ.get("KC_ADMIN_PASSWORT_HASH", "")
        if o.wenn_fehlt and zugaenge.hash_gueltig(datei_wert(o.umgebung, "KC_ADMIN_PASSWORT_HASH")):
            print(text("present", path=str(o.umgebung)))
            return 0
        if o.wenn_fehlt and zugaenge.hash_gueltig(vorgabe):
            neu["KC_ADMIN_PASSWORT_HASH"] = vorgabe
        else:
            try:
                pw = getpass.getpass(text("prompt_admin"))
                wiederholt = getpass.getpass(text("prompt_repeat"))
            except EOFError:
                print(text("no_input"), file=sys.stderr)
                return 2
            if len(pw) < 12 or pw != wiederholt:
                print(text("aborted_short_mismatch"), file=sys.stderr)
                return 2
            neu["KC_ADMIN_PASSWORT_HASH"] = zugaenge.passwort_hash(pw)
        neu["KC_ADMIN_PASSWORT"] = None
        vorhanden = o.umgebung.exists() and re.search(r"(?m)^\s*export\s+KC_SITZUNG_SCHLUESSEL=",
                                                      o.umgebung.read_text(encoding="utf-8"))
        if not vorhanden and not os.environ.get("KC_SITZUNG_SCHLUESSEL"):
            neu["KC_SITZUNG_SCHLUESSEL"] = secrets.token_urlsafe(36)
    if not o.schreiben:
        for k, v in neu.items():
            print(zeile(k, v) if v is not None else text("remove_line", name=k))
        return 0
    s = eintragen(o.umgebung, neu)
    print(text("written", path=str(o.umgebung), keys=", ".join(neu), backup=str(s) if s else "–"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
