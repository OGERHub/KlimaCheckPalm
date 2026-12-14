#!/usr/bin/env python3
"""Zugangsdatei auf Nutzervorlage plus Abweichungen umstellen (Nutzerverwaltung Schritt 1).

  migrieren   --alt DATEI --neu ZIEL --profile PROFILDATEI   schreibt nur ZIEL (darf nicht existieren)
  vergleichen --alt DATEI --profile PROFILDATEI               migriert im Speicher, schreibt nichts

Beide vergleichen für jeden Zugang die übrigen Felder (Kennung, Passwort-Hash, Sitzungsrevision, …), den Bestand
außerhalb der Zugänge (Projekte, Szenarioeigentum, Laufordnung, …) und die wirksamen Rechte vorher (Regel bis 5632935: Profilrechte, Gäste ohne
Rechte, Expertenschalter nur für aktive Bearbeiter) und nachher (zugaenge.zuordnung). Die Ausgabe nennt nur
Anzahlen, keine Loginnamen. Rückgabe 1, wenn ein Zugang abweicht; dann wird nichts geschrieben.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_web import mitgliedschaft as mg, profile as profile_modul, sprachmodul, zugaenge as za  # noqa: E402

SPRACHE = "de"


def T(key: str, **params) -> str:
    return sprachmodul.text(f"cli.account_template.{key}", params, SPRACHE)


def _ohne_rechte(p: dict) -> dict:
    p = copy.deepcopy(p)
    p.pop("rechte")
    p["unterricht"].pop("projekte")            # Projektliste kommt aus der Zuordnung, nicht aus dem Profil
    return p


def rechte_vorher(z: dict, profile: dict) -> set[str] | None:
    """Wirksame Rechte nach der Regel bis 5632935; None, wenn das Profil fehlt (Anmeldung schon damals abgewiesen)."""
    if z["profil"] not in profile:
        return None
    gast = z.get("gast", False)
    rechte = set() if gast else set(profile[z["profil"]]["rechte"])
    if z.get("aktiv", True) and z.get("palm_experte", False) and not (gast or z.get("beobachter", False)):
        rechte.add("palm_bearbeiten")
    return rechte


def rechte_nachher(d: dict, z: dict, profile: dict) -> tuple[set[str], dict] | None:
    if z["nutzervorlage"] not in profile:
        return None
    p = za.zuordnung(d, z, profile[z["nutzervorlage"]], [], lambda sid: [])["profil"]
    rechte = set(p["rechte"])
    if z.get("beobachter"):                     # Modell 2: Beobachter ohne Rechte, die nur am Zugang stehen
        rechte -= profile_modul.NUR_AM_ZUGANG
    return rechte, _ohne_rechte(p)


def _rest(z: dict, ohne: tuple[str, ...]) -> dict:
    return {k: v for k, v in z.items() if k not in ohne}


def vergleichen(alt: dict, neu: dict, profile: dict) -> list[str]:
    """Logins mit anderen wirksamen Rechten, anderem Profil oder anderen übrigen Feldern (Kennung, Passwort-Hash,
    Sitzungsrevision, …); ``"*bestand"``, wenn sich außerhalb der Zugänge etwas unterscheidet. Leer = gleich."""
    abweichend = [] if _rest(alt, ("zugaenge",)) == _rest(neu, ("zugaenge",)) else ["*bestand"]
    for login, a in alt["zugaenge"].items():
        n = neu["zugaenge"].get(login)
        if n is not None and _rest(a, ("profil", "palm_experte")) != _rest(n, ("nutzervorlage", "abweichungen")):
            abweichend.append(login)
            continue
        vorher = rechte_vorher(a, profile)
        nachher = rechte_nachher(neu, n, profile) if n is not None else None
        if vorher is None and nachher is None and n is not None:
            continue
        if (n is None or vorher is None or nachher is None or nachher[0] != vorher
                or nachher[1] != _ohne_rechte(profile[a["profil"]])):
            abweichend.append(login)
    abweichend += [login for login in neu["zugaenge"] if login not in alt["zugaenge"]]
    return abweichend


def _lesen(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def main(argv=None) -> int:
    global SPRACHE
    SPRACHE = sprachmodul.argv_sprache(argv)
    a = argparse.ArgumentParser(description=T("description"))
    a.add_argument("befehl", choices=("migrieren", "vergleichen"), help=T("command"))
    a.add_argument("--alt", type=Path, required=True, help=T("old"))
    a.add_argument("--neu", type=Path, help=T("new"))
    a.add_argument("--profile", type=Path, required=True, help=T("profiles"))
    a.add_argument("--sprache", choices=sprachmodul.sprachen(), help=sprachmodul.text("cli.help.language", sprache=SPRACHE))
    o = a.parse_args(argv)
    SPRACHE = sprachmodul.kommandozeilensprache(o.sprache)
    if o.befehl == "migrieren" and o.neu is None:
        a.error(T("new"))
    if o.neu is not None and o.neu.exists():
        raise SystemExit(T("target_exists"))
    alt = _lesen(o.alt)
    profile = _lesen(o.profile)["profile"]
    try:
        neu, bericht = mg.nutzervorlage_migrieren(alt)
    except ValueError:
        raise SystemExit(T("already_new")) from None
    abweichend = vergleichen(alt, neu, profile)
    print(T("summary", accounts=bericht["zugaenge"], expert=bericht["palm_bearbeiten"]))
    print(T("compared", accounts=len(alt["zugaenge"]), different=len(abweichend)))
    if abweichend:
        return 1
    if o.befehl == "migrieren":
        o.neu.parent.mkdir(parents=True, exist_ok=True)
        with o.neu.open("x", encoding="utf-8") as f:              # nie überschreiben
            f.write(json.dumps(neu, ensure_ascii=False, indent=1) + "\n")
        print(T("written", path=str(o.neu)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
