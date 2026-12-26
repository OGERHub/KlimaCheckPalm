#!/usr/bin/env python3
"""Rollen und Profile auf die Stufen Einfach, Unterricht und Forschung umstellen (Teil 4a-C, creu 25.12.2026).

  Trockenlauf:  --profile PROFILDATEI --zugaenge ZUGANGSDATEI [--plan NEUER_ORDNER]
  Anwenden:     zusätzlich --anwenden --freigabe SHA256

Die höchste Stufe eines Profils steht in ``darstellung.ablauf`` (entdecken = Einfach, unterricht = Unterricht,
wissenschaft oder wahl = Forschung, profile.stufe). Einfach und Unterricht rechnen nur die Oberflächenrechnung; LES
gibt es nur in Forschung. Das Skript ändert nur die Profildatei:

- Mitgelieferte Rollen (Primarstufe, Beteiligung, SuS, Lehrkraft, Forschung, Entdecken, Unterricht) übernehmen die
  Felder aus Teil 4a-C aus der Vorlage (web/klimacheck_web/unterrichtsprofile.json): höchste Stufe, Wechsel,
  Rechnung, Wetterlagen, Auswertungen und Expertenmodus. Jedes geänderte Feld steht in der Änderungsliste.
- Übrige Profile ohne Kurs mit höchster Stufe Einfach oder Unterricht, die fest LES oder RANS rechnen, bekommen das
  Rechenprofil oberflaeche_standard; ``modus`` fällt aus den festen Werten.
- Kurse (Profile mit Lernpfad) sind Entwürfe und werden nicht umgestellt (creu 25.12.2026); genannt werden nur Kurse,
  die fest LES rechnen.
- Profile ohne Angabe der Stufe oder mit „wahl“, die nicht die Rolle Forschung sind, stehen einzeln in der Liste und
  bleiben unverändert (sie gelten als Forschung).

Die Zugangsdatei wird nur gelesen. Die Liste nennt Zugänge, die Fähigkeiten gewinnen oder verlieren (LES, PALM-
Expertenmodus, freies Wetter, wählbare Stufen), und Zugänge, deren Abweichung „wahl“ oder keine Stufe angibt, während
ihre Rolle nicht Forschung ist. Niemand wird still zu Forschung: dafür gibt es „Forschung freigeben“ am Zugang.

Trockenlauf, Freigabe (SHA-256 der Änderungsliste), Sicherung (``sicherungen/`` neben der Datei) und der Schutz der
Betriebsdateien folgen scripts/rollen_zusammenlegen.py. Konsole: Zugänge nur mit Kennung (8 Zeichen); die
Plandateien enthalten die Logins.
"""
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))
from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import mitgliedschaft as mg, profile, sicherungen, zugaenge as za  # noqa: E402
import rollen_zusammenlegen as rz  # noqa: E402

ROLLEN = ("primarstufe", "beteiligung", "sus", "lehrkraft", "forschung", "entdecken", "unterricht")
# Felder aus Teil 4a-C, die mitgelieferte Rollen aus der Vorlage übernehmen
FELDER = (("darstellung", "ablauf"), ("darstellung", "wechsel"), ("rechnung", "profil"), ("rechnung", "werte"),
          ("rechnung", "veraenderbar"), ("unterricht", "wetter"), ("unterricht", "auswertungen"), ("", "expertenmodus"))
Abbruch = rz.Abbruch


def _feld(p: dict, bereich: str, feld: str):
    return p.get(feld) if not bereich else p[bereich].get(feld)


def _setzen(p: dict, bereich: str, feld: str, wert) -> None:
    ziel = p if not bereich else p[bereich]
    if wert is None and (not bereich or feld == "ablauf"):   # fehlend statt null (expertenmodus, ablauf)
        ziel.pop(feld, None)
    else:
        ziel[feld] = copy.deepcopy(wert)


def _kurs(p: dict) -> bool:
    return bool(p["darstellung"].get("lernpfad"))


def _modus(p: dict) -> str:
    return profile.rechenwerte(p)["modus"]


def _frei(p: dict, feld: str) -> bool:
    v = p["rechnung"]["veraenderbar"]
    return v is None or feld in v


def faehigkeiten(p: dict, z: dict, neu: bool) -> dict:
    """Was der Zugang kann; vor 4a-C (neu False) und danach (neu True). LES: vorher außer in Entdecken, danach nur in
    Forschung, jeweils wenn die Rechenart fest LES ist oder gewählt werden darf. PALM wie server.palm_bearbeiten."""
    w = za.wirksames_profil(p, z["abweichungen"])
    forschung = profile.stufe(w) == "forschung"
    les_moeglich = _modus(w) in ("les", "rans") or _frei(w, "modus")
    palm = (not z.get("gast") and z.get("aktiv", True) and "palm_bearbeiten" in w["rechte"]
            and w["rechnung"]["veraenderbar"] is None)
    return {"les": les_moeglich and (forschung if neu else w["darstellung"].get("ablauf") != "entdecken"),
            "palm": palm and (forschung or not neu),
            "wetter_frei": _frei(w, "antrieb"),
            "stufen": profile.stufen(w) if neu else None}


def plan_erstellen(konfig: dict, zugaenge: dict) -> dict:
    """Änderungsliste und neue Profildatei im Speicher; schreibt nichts."""
    vorlage = profile.pruefe(rz._lesen(profile.VORLAGE))["profile"]
    alt = konfig["profile"]
    neu_konfig = copy.deepcopy(konfig)
    neu = neu_konfig["profile"]
    profile_liste, kurse, ohne_stufe = [], [], []
    for k, p in sorted(alt.items()):
        if _kurs(p):
            if _modus(p) in ("les", "rans"):
                kurse.append({"profil": k, "titel": p["titel"], "stufe": profile.stufe(p),
                              "text": "Kurs rechnet fest LES; nicht umgestellt (Entwurf)"})
            continue
        aenderung = []
        if k in ROLLEN and k in vorlage:
            for bereich, feld in FELDER:
                a, v = _feld(p, bereich, feld), _feld(vorlage[k], bereich, feld)
                if a != v:
                    _setzen(neu[k], bereich, feld, v)
                    aenderung.append({"feld": f"{bereich}.{feld}".lstrip("."), "vorher": a, "nachher": v})
            grund = "mitgelieferte Rolle an die Vorlage angeglichen"
        elif profile.stufe(p) != "forschung" and _modus(p) in ("les", "rans"):
            werte = {f: w for f, w in p["rechnung"]["werte"].items() if f != "modus"}
            for feld, wert in (("profil", "oberflaeche_standard"), ("werte", werte)):
                if p["rechnung"][feld] != wert:
                    neu[k]["rechnung"][feld] = wert
                    aenderung.append({"feld": f"rechnung.{feld}", "vorher": p["rechnung"][feld], "nachher": wert})
            grund = "Stufe ohne LES: Oberflächenrechnung"
        else:
            grund = ""
        if aenderung:
            profile_liste.append({"profil": k, "titel": p["titel"], "grund": grund, "stufe_vorher": profile.stufe(p),
                                  "stufe_nachher": profile.stufe(neu[k]), "felder": aenderung})
        if neu[k]["darstellung"].get("ablauf", "wahl") == "wahl" and k != "forschung":   # nach dem Angleichen
            ohne_stufe.append({"profil": k, "titel": p["titel"],
                               "text": "keine Stufe oder „wahl“: gilt als Forschung, unverändert; bitte prüfen"})
    try:
        profile.pruefe(neu_konfig)
    except (Meldung, profile.Strukturfehler) as e:
        raise Abbruch(f"umgestellte Profile ungültig: {getattr(e, 'code', e)}") from e
    zugangsliste = []
    for zid, z in sorted(zugaenge["zugaenge"].items(), key=lambda e: e[1]["id"]):
        quelle = z["nutzervorlage"]
        if quelle not in alt:
            raise Abbruch(f"Zugang {z['id'][:8]}: Profil {quelle} fehlt")
        vorher, nachher = faehigkeiten(alt[quelle], z, False), faehigkeiten(neu[quelle], z, True)
        mehr = sorted(f for f in ("les", "palm", "wetter_frei") if nachher[f] and not vorher[f])
        weniger = sorted(f for f in ("les", "palm", "wetter_frei") if vorher[f] and not nachher[f])
        abw = z["abweichungen"].get("profil", {}).get("darstellung", {})
        wahl = abw.get("ablauf") == "wahl" and profile.stufe(neu[quelle]) != "forschung"
        if mehr or weniger or wahl:
            zugangsliste.append({"kennung": z["id"][:8], "login": z["login"], "rolle": quelle,
                                 "stufen": nachher["stufen"], "gewinnt": mehr, "verliert": weniger,
                                 "hinweis": "Abweichung „wahl“ bei einer Rolle ohne Forschung; unverändert" if wahl else ""})
    liste = {"profile": profile_liste, "kurse_mit_les": kurse, "profile_ohne_stufe": ohne_stufe,
             "zugaenge": zugangsliste}
    return {"liste": liste, "freigabe": rz.sha(liste), "konfig": neu_konfig}


def _text(v) -> str:
    return json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v


def markdown(plan: dict) -> str:
    l = plan["liste"]
    z = ["# Änderungsliste Stufen", "", f"Freigabe (SHA-256): `{plan['freigabe']}`", "", "## Profile", ""]
    z += [f"- `{p['profil']}` „{p['titel']}“ ({p['grund']}; Stufe {p['stufe_vorher']} → {p['stufe_nachher']}): "
          + "; ".join(f"{f['feld']} {_text(f['vorher'])} → {_text(f['nachher'])}" for f in p["felder"])
          for p in l["profile"]] or ["- keine"]
    z += ["", "## Kurse mit fester LES (nicht umgestellt)", ""]
    z += [f"- `{k['profil']}` „{k['titel']}“, Stufe {k['stufe']}" for k in l["kurse_mit_les"]] or ["- keine"]
    z += ["", "## Profile ohne Stufe oder mit „wahl“", ""]
    z += [f"- `{p['profil']}` „{p['titel']}“: {p['text']}" for p in l["profile_ohne_stufe"]] or ["- keine"]
    z += ["", "## Zugänge mit geänderten Fähigkeiten", "",
          "| Kennung | Login | Rolle | Stufen danach | gewinnt | verliert | Hinweis |", "|---|---|---|---|---|---|---|"]
    z += ["| " + " | ".join([e["kennung"], e["login"], e["rolle"], ", ".join(e["stufen"]),
                             ", ".join(e["gewinnt"]) or "–", ", ".join(e["verliert"]) or "–", e["hinweis"] or "–"]) + " |"
          for e in l["zugaenge"]]
    return "\n".join(z) + "\n"


def konsole(plan: dict) -> None:
    """Zugänge nur mit Kennung."""
    l = plan["liste"]
    for p in l["profile"]:
        print(f"Profil {p['profil']}: {p['grund']}; " + ", ".join(f["feld"] for f in p["felder"]))
    for k in l["kurse_mit_les"]:
        print(f"Kurs {k['profil']}: {k['text']}")
    for p in l["profile_ohne_stufe"]:
        print(f"Profil {p['profil']}: {p['text']}")
    for e in l["zugaenge"]:
        print(f"{e['kennung']} ({e['rolle']}): Stufen [{', '.join(e['stufen'])}] +[{', '.join(e['gewinnt'])}] "
              f"-[{', '.join(e['verliert'])}]" + (f"; {e['hinweis']}" if e["hinweis"] else ""))
    print(f"Profile geändert: {len(l['profile'])}; Zugänge mit geänderten Fähigkeiten: {len(l['zugaenge'])}")
    print(f"Freigabe (SHA-256): {plan['freigabe']}")


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    a.add_argument("--profile", type=Path, required=True, help="Profildatei (KC_PROFILE der Instanz)")
    a.add_argument("--zugaenge", type=Path, required=True, help="Zugangsdatei (KC_BENUTZER der Instanz), nur gelesen")
    a.add_argument("--plan", type=Path, help="neuer Ordner für die Änderungsliste (Markdown und JSON)")
    a.add_argument("--anwenden", action="store_true", help="Plan anwenden (nur mit --freigabe)")
    a.add_argument("--freigabe", help="SHA-256 der freigegebenen Änderungsliste")
    a.add_argument("--betriebsdateien", action="store_true",
                   help="gemeinsame Profildatei zulassen: nur bei angehaltenem Server (Wartungsfenster)")
    o = a.parse_args(argv)
    try:
        if o.anwenden:
            rz.geschuetzt(o.profile, o.zugaenge, o.betriebsdateien)
        konfig, zugaenge = rz._lesen(o.profile), rz._lesen(o.zugaenge)
        if any("nutzervorlage" not in z for z in zugaenge.get("zugaenge", {}).values()):
            raise Abbruch("Zugangsdatei im alten Format: zuerst scripts/zugaenge_nutzervorlage.py")
        plan = plan_erstellen(profile.pruefe(konfig), mg.pruefe_bestand(zugaenge))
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
        print(f"Sicherung: {sicherungen.sichern([o.profile], 'stufen-umstellen')}")
        profile.Profile(o.profile).speichern(plan["konfig"])
        print("Angewendet.")
        return 0
    except (Abbruch, Meldung, profile.Strukturfehler, OSError, ValueError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
