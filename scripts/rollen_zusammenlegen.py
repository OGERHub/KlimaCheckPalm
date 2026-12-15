#!/usr/bin/env python3
"""Profile zu Rollen zusammenlegen (Nutzerverwaltung Schritt 2, DECISIONS 14.12.2026).

  Trockenlauf:  --profile PROFILDATEI --zugaenge ZUGANGSDATEI [--plan NEUER_ORDNER] [--entscheidung LOGIN=sus|lehrkraft …]
  Anwenden:     zusätzlich --anwenden --freigabe SHA256

Neue Rollen sind die mitgelieferten Vorlagen Primarstufe, Beteiligung, SuS, Lehrkraft und Forschung
(web/klimacheck_web/unterrichtsprofile.json). Die bisherigen Profile werden nach ZUORDNUNG auf sie abgebildet;
``unterricht``-Zugänge erhalten einen Vorschlag (SuS oder Lehrkraft), den ``--entscheidung`` je Login ersetzt.

Je Zugang bleiben Darstellung und Lernpfad, wo sie von der neuen Rolle abweichen, als Abweichung am Zugang erhalten;
der PALM-Expertenmodus bleibt nur in Rollen mit Expertenmodus. Niemand bekommt still mehr Rechte: Würde die neue
Rolle einem Zugang ein Recht hinzufügen, behält er seine bisherigen Rechte als Abweichung („Rechte unverändert
(Abweichung)“). Übrige Felder folgen der neuen Rolle; die Änderungsliste nennt je Zugang die Rechtedifferenz, einen
Wechsel der Rechnungsvorgabe und die übrigen geänderten Felder.

Der Trockenlauf schreibt nichts außer dem Plan (Änderungsliste als Markdown und JSON) in einen neuen Ordner. Die
Freigabe ist der SHA-256 der Änderungsliste; ``--anwenden`` prüft sie gegen den aktuellen Bestand, sichert beide
Dateien nach der Regel aus der Härtung (``sicherungen/`` neben der Datei, ``web/klimacheck_web/sicherungen.py``, Frist
30 Tage) und schreibt dann Profile und Zugänge. Die gemeinsame
Profildatei (``…/gemeinsam/unterrichtsprofile.json``) und die Betriebs-Zugangsdatei
(``~/.config/klimacheck/benutzer_profile.json``) werden abgewiesen, außer mit ``--betriebsdateien`` (Wartungsfenster):
dann nur, wenn kein Webserver diese Dateien nutzt (scripts/betriebsdateien.py) und kein Zugang Rechte gewinnt oder
verliert; der Trockenlauf nennt die Zugänge mit Rechteänderung.

Ausgabe auf der Konsole: Zugänge nur mit Kennung (8 Zeichen), ``unterricht``-Zugänge zusätzlich mit Login und
heutigem Profil (für die Entscheidung). Die Plandateien enthalten die Logins.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import benutzer, mitgliedschaft as mg, profile, sicherungen, zugaenge as za  # noqa: E402
import betriebsdateien  # noqa: E402

ROLLEN = ("primarstufe", "beteiligung", "sus", "lehrkraft", "forschung")
# Entscheidung 14.12.2026; ``unterricht`` wird je Zugang entschieden.
ZUORDNUNG = {"offen": "forschung", "geogarten": "forschung", "offen_kopie": "forschung",
             "geogarten_kopie": "forschung", "mof": "forschung", "bachelor_modellieren_2026": "forschung",
             "kurs_f80400d3d9414c84": "sus", "kurs_5a518bda87b44a14": "sus", "orientierungstufe": "primarstufe"}
JE_ZUGANG = "unterricht"
GESCHUETZT_ZUGAENGE = Path.home() / ".config/klimacheck/benutzer_profile.json"


class Abbruch(Exception):
    pass


def _lesen(pfad: Path) -> dict:
    return json.loads(pfad.read_text(encoding="utf-8"))


def _wert(p: dict, bereich: str, feld: str):
    """Wie zugangseditor.js: fehlende optionale Felder wirken wie ihr Standardwert."""
    if feld in p[bereich]:
        return p[bereich][feld]
    if (bereich, feld) == ("darstellung", "ablauf"):
        return "wahl"
    if (bereich, feld) == ("darstellung", "kartentitel"):
        return "study_area"
    if (bereich, feld) == ("unterricht", "baumparameter_frei"):
        return p["unterricht"]["baumvorlagen"] is None
    return None


def vorschlag(eff: dict, z: dict) -> str:
    """SuS, wenn die heutigen Rechte im Umfang von SuS liegen (oder der Zugang nur liest); sonst Lehrkraft."""
    sus = set(rollenvorlagen()["sus"]["rechte"])
    if z.get("gast") or z.get("beobachter") or set(eff["rechte"]) - {"palm_bearbeiten"} <= sus:
        return "sus"
    return "lehrkraft"


def rollenvorlagen() -> dict:
    vorlage = profile.pruefe(_lesen(profile.VORLAGE))["profile"]
    return {k: copy.deepcopy(vorlage[k]) for k in ROLLEN}


def plan_erstellen(konfig: dict, zugaenge: dict, entscheidungen: dict[str, str]) -> dict:
    """Änderungsliste und neue Bestände im Speicher; schreibt nichts."""
    alt = konfig["profile"]
    rollen = rollenvorlagen()
    if fremd := sorted(set(alt) - set(ZUORDNUNG) - {JE_ZUGANG} - set(ROLLEN)):
        raise Abbruch(f"Profile ohne Zuordnung: {', '.join(fremd)}")
    if fehlt := sorted(set(entscheidungen) - {z["login"] for z in zugaenge["zugaenge"].values()}):
        raise Abbruch(f"Entscheidung für unbekannte Logins: {', '.join(fehlt)}")
    if falsch := sorted(k for k, v in entscheidungen.items() if v not in ("sus", "lehrkraft")):
        raise Abbruch(f"Entscheidung nur sus oder lehrkraft: {', '.join(falsch)}")
    neu_profile = {k: copy.deepcopy(rollen[k]) for k in ROLLEN}
    for k in ROLLEN:                                    # vorhandene Rolle gleicher Kennung bleibt maßgeblich
        if k in alt:
            neu_profile[k] = copy.deepcopy(alt[k])
    neu_konfig = {**copy.deepcopy(konfig), "profile": neu_profile}
    lernpfade = konfig.get("lernpfade", {})
    neu_zugaenge = copy.deepcopy(zugaenge)
    eintraege, hinweise = [], []
    for zid, z in sorted(neu_zugaenge["zugaenge"].items(), key=lambda e: e[1]["id"]):
        quelle = z["nutzervorlage"]
        if quelle not in alt:
            raise Abbruch(f"Zugang {z['id'][:8]}: Profil {quelle} fehlt")
        eff = za.wirksames_profil(alt[quelle], z["abweichungen"])
        if quelle in ROLLEN:
            ziel, grund = quelle, "schon Rolle"
        elif quelle == JE_ZUGANG:
            ziel = entscheidungen.get(z["login"]) or vorschlag(eff, z)
            grund = "Entscheidung" if z["login"] in entscheidungen else "Vorschlag"
        else:
            ziel, grund = ZUORDNUNG[quelle], "Zuordnung"
        rolle = neu_profile[ziel]
        profil_abw = {}
        for feld in za.PROFILFELDER["darstellung"]:          # Darstellung und Lernpfad bleiben erhalten
            a, r = _wert(eff, "darstellung", feld), _wert(rolle, "darstellung", feld)
            if a != r:
                profil_abw.setdefault("darstellung", {})[feld] = za.ENTFERNEN if a is None else copy.deepcopy(a)
        experte = z["abweichungen"].get("rechte", {}).get("palm_bearbeiten") is True
        rechte_abw = {"palm_bearbeiten": True} if experte and rolle.get("expertenmodus") else {}
        z["nutzervorlage"] = ziel
        z["abweichungen"] = {"rechte": rechte_abw} if rechte_abw else {}
        if profil_abw:
            try:
                za.profil_abweichen(z, rolle, profil_abw, lernpfade)
            except Meldung as e:
                raise Abbruch(f"Zugang {z['id'][:8]}: Darstellung nicht übertragbar ({e.code})") from e
        vorher = set(eff["rechte"])
        rechte_gehalten = bool(set(za.wirksames_profil(rolle, z["abweichungen"])["rechte"]) - vorher)
        if rechte_gehalten:                                  # kein stiller Rechtezuwachs (Projektleiter 14.12.)
            za.rechte_abweichen(z, rolle, {r: r in vorher for r in profile.RECHTE
                                           if r not in profile.NUR_AM_ZUGANG})
        neu_eff = za.wirksames_profil(rolle, z["abweichungen"])
        nachher = set(neu_eff["rechte"])
        rechnung = (f"{eff['rechnung']['profil']} -> {neu_eff['rechnung']['profil']}"
                    if eff["rechnung"]["profil"] != neu_eff["rechnung"]["profil"] else "unverändert")
        weitere = sorted(f"{b}.{f}" for b in ("unterricht", "rechnung") for f in za.PROFILFELDER[b]
                         if (b, f) != ("rechnung", "profil") and _wert(eff, b, f) != _wert(neu_eff, b, f))
        eintraege.append({
            "kennung": z["id"][:8], "login": z["login"], "profil_heute": quelle, "rolle": ziel, "grund": grund,
            "rechte_mehr": sorted(nachher - vorher), "rechte_weniger": sorted(vorher - nachher),
            "rechte": "unverändert (Abweichung)" if rechte_gehalten else
                      ("unverändert" if nachher == vorher else "geändert"),
            "rechte_abweichung": sorted(r for r in z["abweichungen"].get("rechte", {}) if r not in profile.NUR_AM_ZUGANG),
            "rechnungsvorgabe": rechnung,
            "abweichungen": sorted(f"darstellung.{f}" for f in z["abweichungen"].get("profil", {}).get("darstellung", {})),
            "expertenmodus": "bleibt" if rechte_abw else ("entfällt" if experte else "–"),
            "weitere_unterschiede": weitere, "je_zugang": quelle == JE_ZUGANG})
    genutzt = {z["nutzervorlage"] for z in zugaenge["zugaenge"].values()}
    for k, p in sorted(alt.items()):
        if k not in genutzt and k not in ROLLEN:
            hinweise.append({"profil": k, "titel": p["titel"], "rolle": ZUORDNUNG.get(k, "je Zugang"),
                             "lernpfad": p["darstellung"].get("lernpfad"),
                             "text": "ohne Zugang: Darstellung und Lernpfad bleiben nur in der Sicherung"
                                     if p["darstellung"].get("lernpfad") else "ohne Zugang"})
    if leitungen := neu_konfig.get("kursleitungen"):
        weg = sorted(k for k in leitungen if k not in neu_profile)
        for k in weg:
            hinweise.append({"profil": k, "titel": alt[k]["titel"], "rolle": ZUORDNUNG.get(k, "je Zugang"),
                             "lernpfad": None, "text": "Kursleitung entfällt mit dem Profil"})
            del leitungen[k]
        if not leitungen:
            del neu_konfig["kursleitungen"]
    profile.pruefe(neu_konfig)
    profile.titel_pruefen(neu_konfig)
    mg.pruefe_bestand(neu_zugaenge)
    liste = {"rollen": {k: neu_profile[k]["titel"] for k in ROLLEN}, "zugaenge": eintraege, "profile_ohne_zugang": hinweise}
    return {"liste": liste, "freigabe": sha(liste), "konfig": neu_konfig, "zugaenge": neu_zugaenge}


def sha(liste: dict) -> str:
    return hashlib.sha256(json.dumps(liste, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def markdown(plan: dict) -> str:
    z = plan["liste"]["zugaenge"]
    zeilen = ["# Änderungsliste Rollen-Zusammenlegung", "", f"Freigabe (SHA-256): `{plan['freigabe']}`", "",
              "| Kennung | Login | Profil heute | Rolle | Grund | Rechte | Rechte mehr | Rechte weniger | Abweichungen am Zugang | Expertenmodus | Rechnungsvorgabe | Weitere Unterschiede |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for e in z:
        zeilen.append("| " + " | ".join([e["kennung"], e["login"], e["profil_heute"], e["rolle"], e["grund"], e["rechte"],
                                          ", ".join(e["rechte_mehr"]) or "–", ", ".join(e["rechte_weniger"]) or "–",
                                          ", ".join(e["abweichungen"] + [f"rechte.{r}" for r in e["rechte_abweichung"]]) or "–",
                                          e["expertenmodus"], e["rechnungsvorgabe"],
                                          ", ".join(e["weitere_unterschiede"]) or "–"]) + " |")
    zeilen += ["", "## Profile ohne Zugang", ""]
    zeilen += [f"- `{h['profil']}` „{h['titel']}“ → {h['rolle']}: {h['text']}"
               + (f" (Lernpfad: {json.dumps(h['lernpfad'], ensure_ascii=False)})" if h["lernpfad"] else "")
               for h in plan["liste"]["profile_ohne_zugang"]] or ["- keine"]
    return "\n".join(zeilen) + "\n"


def konsole(plan: dict) -> None:
    """Ohne Logins, außer bei ``unterricht``-Zugängen (Login und heutiges Profil für die Entscheidung)."""
    for e in plan["liste"]["zugaenge"]:
        wer = e["kennung"] + (f" {e['login']} ({e['profil_heute']})" if e["je_zugang"] else f" ({e['profil_heute']})")
        print(f"{wer} -> {e['rolle']} [{e['grund']}]; Rechte {e['rechte']} +[{', '.join(e['rechte_mehr'])}] "
              f"-[{', '.join(e['rechte_weniger'])}]; Abweichungen [{', '.join(e['abweichungen'] + ['rechte.' + r for r in e['rechte_abweichung']])}]; "
              f"Experte {e['expertenmodus']}; Rechnung {e['rechnungsvorgabe']}; weitere [{', '.join(e['weitere_unterschiede'])}]")
    for h in plan["liste"]["profile_ohne_zugang"]:
        print(f"Profil {h['profil']} -> {h['rolle']}: {h['text']}")
    z = plan["liste"]["zugaenge"]
    print(f"Zugänge: {len(z)}; mit Rechteänderung: {sum(bool(e['rechte_mehr'] or e['rechte_weniger']) for e in z)}; "
          f"Rechte als Abweichung gehalten: {sum(e['rechte'] == 'unverändert (Abweichung)' for e in z)}; "
          f"Wechsel der Rechnungsvorgabe: {sum(e['rechnungsvorgabe'] != 'unverändert' for e in z)}")
    print(f"Freigabe (SHA-256): {plan['freigabe']}")


def geschuetzt(profilpfad: Path, zugangspfad: Path, betrieb: bool = False) -> None:
    """Betriebsdateien nur mit --betriebsdateien und nur, wenn kein Server sie gerade nutzt."""
    if betrieb:
        if pids := betriebsdateien.server_auf([profilpfad, zugangspfad]):
            raise Abbruch(f"Server läuft noch auf diesen Dateien (PID {', '.join(map(str, pids))}); erst anhalten")
        return
    if profilpfad.resolve().parent.name == "gemeinsam":
        raise Abbruch("Die gemeinsame Profildatei wird nicht verändert; KC_PROFILE-Kopie angeben "
                      "(Betrieb: --betriebsdateien im Wartungsfenster)")
    if zugangspfad.resolve() == GESCHUETZT_ZUGAENGE.resolve():
        raise Abbruch("Die Betriebs-Zugangsdatei wird nicht verändert; Kopie angeben "
                      "(Betrieb: --betriebsdateien im Wartungsfenster)")


def rechteaenderungen(plan: dict) -> list[str]:
    """Kennungen der Zugänge, die Rechte gewinnen oder verlieren (im Betrieb nicht zulässig)."""
    return [e["kennung"] for e in plan["liste"]["zugaenge"] if e["rechte_mehr"] or e["rechte_weniger"]]


def sichern(profilpfad: Path, zugangspfad: Path) -> list[Path]:
    """Regel aus der Härtung: `sicherungen/` neben der Datei, Frist 30 Tage (Löschlauf); je Ort eine Sicherung."""
    orte: dict[Path, list[Path]] = {}
    for p in (profilpfad, zugangspfad):
        orte.setdefault(sicherungen.ort(p), []).append(p)
    return [sicherungen.sichern(gruppe, "rollen-zusammenlegen") for gruppe in orte.values()]


def anwenden(plan: dict, profilpfad: Path, zugangspfad: Path, konfig_alt: dict) -> list[Path]:
    gesichert = sichern(profilpfad, zugangspfad)
    speicher = profile.Profile(profilpfad)
    # Zwischenstand mit alten Profilen und neuen Rollen: Zugänge verweisen nie auf eine fehlende Rolle.
    zwischen = copy.deepcopy(plan["konfig"])
    zwischen["profile"] = {**copy.deepcopy(konfig_alt["profile"]), **plan["konfig"]["profile"]}
    if "kursleitungen" in konfig_alt:
        zwischen["kursleitungen"] = copy.deepcopy(konfig_alt["kursleitungen"])
    speicher.speichern(zwischen)
    b = benutzer.Benutzer(zugangspfad)
    with profile._sperre:
        b._schreiben(mg.pruefe_bestand(plan["zugaenge"]))
    speicher.speichern(plan["konfig"])
    return gesichert


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    a.add_argument("--profile", type=Path, required=True, help="Profildatei (KC_PROFILE der Instanz)")
    a.add_argument("--zugaenge", type=Path, required=True, help="Zugangsdatei (KC_BENUTZER der Instanz)")
    a.add_argument("--plan", type=Path, help="neuer Ordner für die Änderungsliste (Markdown und JSON)")
    a.add_argument("--entscheidung", action="append", default=[], metavar="LOGIN=ROLLE",
                   help="Rolle für einen unterricht-Zugang: sus oder lehrkraft")
    a.add_argument("--anwenden", action="store_true", help="Plan anwenden (nur mit --freigabe)")
    a.add_argument("--freigabe", help="SHA-256 der freigegebenen Änderungsliste")
    a.add_argument("--betriebsdateien", action="store_true",
                   help="Betriebsdateien (gemeinsame Profildatei, Betriebs-Zugangsdatei) zulassen: nur bei angehaltenem "
                        "Server und nur, wenn kein Zugang Rechte gewinnt oder verliert")
    o = a.parse_args(argv)
    try:
        entscheidungen = dict(e.split("=", 1) for e in o.entscheidung)
    except ValueError:
        a.error("--entscheidung LOGIN=ROLLE")
    try:
        if o.anwenden:
            geschuetzt(o.profile, o.zugaenge, o.betriebsdateien)
        konfig, zugaenge = _lesen(o.profile), _lesen(o.zugaenge)
        if any("nutzervorlage" not in z for z in zugaenge.get("zugaenge", {}).values()):
            raise Abbruch("Zugangsdatei im alten Format: zuerst scripts/zugaenge_nutzervorlage.py")
        plan = plan_erstellen(profile.pruefe(konfig), mg.pruefe_bestand(zugaenge), entscheidungen)
        konsole(plan)
        if o.plan is not None:
            o.plan.mkdir(parents=True)                           # neuer Ordner, nichts überschreiben
            (o.plan / "aenderungsliste.md").write_text(markdown(plan), encoding="utf-8")
            (o.plan / "aenderungsliste.json").write_text(
                json.dumps({"freigabe": plan["freigabe"], **plan["liste"]}, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
            print(f"Plan: {o.plan}")
        aenderung = rechteaenderungen(plan)
        if o.betriebsdateien:
            print(f"Betrieb: Zugänge mit Rechteänderung: {', '.join(aenderung) or 'keine'}")
        if not o.anwenden:
            print("Trockenlauf: nichts geändert.")
            return 0
        if o.freigabe != plan["freigabe"]:
            raise Abbruch("Freigabe passt nicht zur aktuellen Änderungsliste; nichts geändert")
        if o.betriebsdateien and aenderung:
            raise Abbruch(f"Im Betrieb darf niemand Rechte gewinnen oder verlieren: {', '.join(aenderung)}; nichts geändert")
        for s in anwenden(plan, o.profile, o.zugaenge, konfig):
            print(f"Sicherung: {s}")
        print("Angewendet.")
        return 0
    except (Abbruch, Meldung, profile.Strukturfehler, OSError, ValueError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
