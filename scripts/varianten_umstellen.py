#!/usr/bin/env python3
"""Sicht der Mitglieder auf Varianten umstellen (Nutzerverwaltung Schritt 4, Teil 4b-1, creu 26.12.2026).

  Trockenlauf:  --zugaenge ZUGANGSDATEI --daten DATENWURZEL [--plan NEUER_ORDNER]
  Anwenden:     zusätzlich --anwenden --freigabe SHA256

Bis Schritt 4 sah ein Mitglied ohne ``variantenauswahl`` alle Varianten seines Projekts. Danach sieht es das Ist,
eigene Varianten (Ersteller in ``szenarioeigentum``) und für das Projekt freigegebene (``freigegeben``); eine vorhandene
Auswahl gilt weiter (web/klimacheck_web/zugaenge.szenario_sichtbar). Gäste als Mitglied ebenso (4b-1b); sie stehen
mit Kennzeichen in der Liste und im Vorschlag.

Die Änderungsliste nennt je Zugang (nur Kennung) und Projekt, was er heute sieht und danach, und welche Varianten er
verlöre. Der Vorschlag gibt genau diese Varianten für ihr Projekt frei, damit niemand still etwas verliert
(„Nichts still wegnehmen“). Dazu stehen Varianten darin, die die Projektleitung heute bearbeitet und danach nur
kopieren kann (Varianten anderer Zugänge); daran ändert das Skript nichts.

``--anwenden`` setzt nur die vorgeschlagenen Freigaben (ohne Ersteller als Altbestand eingetragen, wie beim
Archivieren), sichert die Zugangsdatei in ``sicherungen/`` und schreibt sie atomar. Schutz der Betriebsdateien wie
scripts/rollen_zusammenlegen.py. Die Datenwurzel wird nur gelesen (Katalog der Projekte und Varianten).
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import benutzer, sicherungen, zugaenge as za  # noqa: E402
import rollen_zusammenlegen as rz  # noqa: E402

Abbruch = rz.Abbruch


def katalog(daten: Path) -> dict[str, list[str]]:
    """Varianten je Projekt der Datenwurzel (nur lesen)."""
    os.environ["KC_DATEN"] = str(daten)
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    return {e["id"]: sp.szenarien(e["id"]) for e in sp.standorte()}


def sicht_vorher(d: dict, z: dict, sid: str, name: str) -> bool:
    """Regel bis Schritt 4 (Mitglied: Auswahl, ohne Auswahl alle)."""
    w = d["projekte"][sid].get("variantenauswahl", {}).get(z["id"])
    return w is None or name in w["sichtbar"]


def plan_erstellen(d: dict, varianten: dict[str, list[str]]) -> dict:
    """Änderungsliste und neue Zugangsdatei im Speicher; schreibt nichts."""
    zugaenge, freigeben, leitung = [], {}, []
    for sid, p in sorted(d["projekte"].items()):
        namen = varianten.get(sid, [])
        for zid in p.get("mitglieder", []):
            z = za.nach_id(d, zid)
            if z is None or za.rolle(d, z, sid) != "mitglied":        # Gäste als Mitglied eingeschlossen (4b-1b)
                continue
            vorher = [n for n in namen if sicht_vorher(d, z, sid, n)]
            nachher = [n for n in namen if za.szenario_sichtbar(d, z, sid, n)]
            weg = [n for n in vorher if n not in nachher]
            neu = [n for n in nachher if n not in vorher]
            if weg or neu:
                zugaenge.append({"kennung": z["id"][:8], "login": z["login"], "projekt": sid, "gast": bool(z.get("gast")),
                                 "vorher": vorher, "nachher": nachher, "verliert": weg, "gewinnt": neu})
            for n in weg:
                freigeben.setdefault(sid, set()).add(n)
        l = za.nach_id(d, p["projektleitung"]) if p.get("projektleitung") else None
        if l is not None:
            fremd = [n for n in namen if n != "ist" and not za.szenario_bearbeitbar(d, l, sid, n)]
            if fremd:
                leitung.append({"kennung": l["id"][:8], "login": l["login"], "projekt": sid, "nur_kopie": fremd})
    vorschlag = [{"projekt": sid, "varianten": sorted(ns)} for sid, ns in sorted(freigeben.items())]
    neu_d = copy.deepcopy(d)
    for e in vorschlag:
        for n in e["varianten"]:
            key = e["projekt"] + "/" + n
            eintrag = neu_d.setdefault("szenarioeigentum", {}).get(key)
            if eintrag is None:
                eintrag = neu_d["szenarioeigentum"][key] = benutzer.eigentum(
                    {"id": "altbestand", "kennung": "legacy_unknown"})
            eintrag["freigegeben"] = True
    za.pruefe(neu_d)
    nach_freigabe = [e for e in zugaenge if any(not za.szenario_sichtbar(neu_d, za.nach_id(neu_d, _id(neu_d, e)),
                                                                         e["projekt"], n) for n in e["verliert"])]
    if nach_freigabe:
        raise Abbruch("Vorschlag deckt nicht alle Verluste ab: " + ", ".join(e["kennung"] for e in nach_freigabe))
    liste = {"zugaenge": zugaenge, "freigeben": vorschlag, "leitung_nur_kopie": leitung}
    return {"liste": liste, "freigabe": rz.sha(liste), "daten": neu_d}


def _id(d: dict, e: dict) -> str:
    return d["zugaenge"][e["login"]]["id"]


def markdown(plan: dict) -> str:
    l = plan["liste"]
    z = ["# Änderungsliste Varianten (Schritt 4)", "", f"Freigabe (SHA-256): `{plan['freigabe']}`", "",
         "## Mitglieder: Sicht heute und danach", "",
         "| Kennung | Login | Projekt | Gast | heute | danach | verliert ohne Freigabe | gewinnt |",
         "|---|---|---|---|---|---|---|---|"]
    z += ["| " + " | ".join([e["kennung"], e["login"], e["projekt"], "ja" if e["gast"] else "nein",
                             ", ".join(e["vorher"]), ", ".join(e["nachher"]),
                             ", ".join(e["verliert"]) or "–", ", ".join(e["gewinnt"]) or "–"]) + " |"
          for e in l["zugaenge"]] or ["| – | – | – | – | – | – | – | – |"]
    z += ["", "## Vorschlag: für das Projekt freigeben", ""]
    z += [f"- `{e['projekt']}`: " + ", ".join(e["varianten"]) for e in l["freigeben"]] or ["- nichts"]
    z += ["", "## Projektleitung: nur noch über eine Kopie (keine Änderung durch das Skript)", ""]
    z += [f"- {e['kennung']} ({e['login']}), `{e['projekt']}`: " + ", ".join(e["nur_kopie"])
          for e in l["leitung_nur_kopie"]] or ["- keine"]
    return "\n".join(z) + "\n"


def konsole(plan: dict) -> None:
    """Zugänge nur mit Kennung."""
    l = plan["liste"]
    for e in l["zugaenge"]:
        print(f"{e['kennung']}{' (Gast)' if e['gast'] else ''} {e['projekt']}: heute [{', '.join(e['vorher'])}] danach [{', '.join(e['nachher'])}]"
              f" verliert [{', '.join(e['verliert'])}]")
    for e in l["freigeben"]:
        print(f"Freigeben {e['projekt']}: {', '.join(e['varianten'])}")
    for e in l["leitung_nur_kopie"]:
        print(f"Leitung {e['kennung']} {e['projekt']}: nur Kopie für {', '.join(e['nur_kopie'])}")
    print(f"Zugänge mit anderer Sicht: {len(l['zugaenge'])}; "
          f"Freigaben: {sum(len(e['varianten']) for e in l['freigeben'])}")
    print(f"Freigabe (SHA-256): {plan['freigabe']}")


def geschuetzt(zugangspfad: Path, betrieb: bool) -> None:
    """Wie rollen_zusammenlegen.geschuetzt, nur für die Zugangsdatei."""
    if betrieb:
        if pids := rz.betriebsdateien.server_auf([zugangspfad]):
            raise Abbruch(f"Server läuft noch auf dieser Datei (PID {', '.join(map(str, pids))}); erst anhalten")
        return
    if zugangspfad.resolve() == rz.GESCHUETZT_ZUGAENGE.resolve():
        raise Abbruch("Die Betriebs-Zugangsdatei wird nicht verändert; Kopie angeben "
                      "(Betrieb: --betriebsdateien im Wartungsfenster)")


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    a.add_argument("--zugaenge", type=Path, required=True, help="Zugangsdatei (KC_BENUTZER der Instanz)")
    a.add_argument("--daten", type=Path, required=True, help="Datenwurzel (KC_DATEN), nur gelesen")
    a.add_argument("--plan", type=Path, help="neuer Ordner für die Änderungsliste (Markdown und JSON)")
    a.add_argument("--anwenden", action="store_true", help="Vorschlag anwenden (nur mit --freigabe)")
    a.add_argument("--freigabe", help="SHA-256 der freigegebenen Änderungsliste")
    a.add_argument("--betriebsdateien", action="store_true",
                   help="Betriebs-Zugangsdatei zulassen: nur bei angehaltenem Server (Wartungsfenster)")
    o = a.parse_args(argv)
    try:
        if o.anwenden:
            geschuetzt(o.zugaenge, o.betriebsdateien)
        d = za.pruefe(rz._lesen(o.zugaenge))
        plan = plan_erstellen(d, katalog(o.daten))
        konsole(plan)
        if o.plan is not None:
            o.plan.mkdir(parents=True)                           # neuer Ordner, nichts überschreiben
            (o.plan / "aenderungsliste.md").write_text(markdown(plan), encoding="utf-8")
            (o.plan / "aenderungsliste.json").write_text(
                json.dumps({"freigabe": plan["freigabe"], **plan["liste"]}, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
            print(f"Plan: {o.plan}")
        if not o.anwenden:
            print("Trockenlauf: nichts geändert.")
            return 0
        if o.freigabe != plan["freigabe"]:
            raise Abbruch("Freigabe passt nicht zur aktuellen Änderungsliste; nichts geändert")
        print(f"Sicherung: {sicherungen.sichern([o.zugaenge], 'varianten-umstellen')}")
        b = benutzer.Benutzer(o.zugaenge)
        with benutzer.profile._sperre:
            b._schreiben(plan["daten"])
        print("Angewendet.")
        return 0
    except (Abbruch, Meldung, OSError, ValueError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
