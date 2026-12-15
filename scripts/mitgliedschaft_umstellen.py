#!/usr/bin/env python3
"""Zugangsdatei auf Mitgliedschaft umstellen (Nutzerverwaltung Schritt 3, Zugangsmodell 3, DECISIONS 14.12.2026).

  Trockenlauf:  --zugaenge ZUGANGSDATEI --daten DATENWURZEL [--projektleitung SID=LOGIN …] [--plan NEUER_ORDNER]
  Anwenden:     zusätzlich --anwenden --freigabe SHA256

Abbildung (web/klimacheck_web/mitgliedschaft.py): Eigentum -> Projektleitung; Szenariofreigabe -> Mitglied mit der
heutigen Variantenauswahl (Übergang bis Schritt 4); Freigabe „alle“ -> geteilt_mit "alle", Freigabe „Bereich“ ->
geteilt_mit mit den Zugängen, die heute über den Bereich sehen; Legacy -> normales Projekt ohne Leitung, geteilt mit
allen; Gäste, die dort heute den Stamm sehen, werden Mitglied mit dieser Auswahl. Bereiche, Beobachter und
„nur zugewiesen“ entfallen. ``--projektleitung`` setzt die Leitung eines Projekts ohne Eigentümer.

Die Änderungsliste nennt je Projekt Leitung, Mitglieder und Geteilte und je Zugang, ob er danach dieselben Projekte,
Varianten und Ist-Stände sieht und bearbeiten kann wie heute; jeder Unterschied steht mit Projekt und Varianten
darin. Projekteinträge ohne Projekt im Katalog und ohne Daten (projekte/, szenarien/, pakete/) entfallen; mit Daten bleiben sie und sind gekennzeichnet. Freigabe ist der SHA-256 der
Änderungsliste. ``--anwenden`` sichert die Zugangsdatei in ``sicherungen/`` (Frist 30 Tage) und schreibt Modell 3;
die Betriebs-Zugangsdatei (``~/.config/klimacheck/benutzer_profile.json``) wird abgewiesen, außer mit
``--betriebsdateien`` (Wartungsfenster): dann nur, wenn kein Webserver sie nutzt (scripts/betriebsdateien.py) und jeder
Zugang dieselbe Sicht behält.
Nur lesend auf der Datenwurzel (Katalog der Projekte und ihrer Varianten).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "web"))
sys.path.insert(0, str(REPO / "core"))

from klimacheck_core.meldungen import Meldung  # noqa: E402
from klimacheck_web import mitgliedschaft as mg, sicherungen, zugaenge as za  # noqa: E402
import betriebsdateien  # noqa: E402

GESCHUETZT_ZUGAENGE = Path.home() / ".config/klimacheck/benutzer_profile.json"


class Abbruch(Exception):
    pass


def server_liest_modell3() -> bool:
    """Schutz: Modell 3 erst schreiben, wenn der Server es liest (Schritt 3b), sonst startet die Instanz nicht."""
    return za.VERSION >= mg.VERSION


def fall_zuordnung(job: Path) -> tuple[str | None, str | None]:
    """Projekt und Variante eines Laufs wie im Server (fall, rezept, webprofil), nur lesen."""
    from klimacheck_core.fallrezept import rezept_json_lesen
    for suffix in ("fall", "rezept", "webprofil"):
        datei = job / f"{job.name}_{suffix}.json"
        if datei.exists():
            if suffix == "rezept":
                f = rezept_json_lesen(datei)
                return f["projekt"]["kennung"], f["projekt"]["szenario"]
            f = json.loads(datei.read_text(encoding="utf-8"))
            return f.get("standort_id"), f.get("szenario_name", f.get("szenario"))
    return None, None


def katalog(daten: Path, jobs: Path | None = None):
    """Projekte, Varianten, vorhandene Daten je Projekt und Läufe der Instanz (nur lesen)."""
    os.environ["KC_DATEN"] = str(daten)
    if jobs is not None:
        os.environ["KC_JOBS"] = str(jobs)
    from klimacheck_web.speicher import Speicher
    sp = Speicher()
    alle = [e["id"] for e in sp.standorte()]
    varianten = {sid: sp.szenarien(sid) for sid in alle}
    def vorhanden(sid):
        return [str(p) for p in (sp.daten / "projekte" / sid, sp.k.szenarien / sid, sp.k.pakete / sid) if p.exists()]
    laeufe = []
    for job in sorted(p for p in sp.k.jobs.iterdir() if p.is_dir()) if sp.k.jobs.is_dir() else []:
        try:
            sid, sz = fall_zuordnung(job)
        except (ValueError, OSError, KeyError, TypeError):
            sid = sz = None
        laeufe.append({"fall": job.name, "projekt": sid, "szenario": sz, "fertig": (job / "FERTIG").exists()})
    return alle, varianten.__getitem__, vorhanden, laeufe


def plan_erstellen(alt: dict, alle: list[str], szenarien, leitung_logins: dict[str, str], daten=lambda sid: [],
                   laeufe=()) -> dict:
    """``daten(sid)``: vorhandene Daten eines Projekts (Pfade); Einträge ohne Katalogprojekt und ohne Daten entfallen.
    ``laeufe``: [{fall, projekt, szenario, fertig}]; je Zugang werden die sichtbaren Läufe vorher und nachher verglichen."""
    alt = mg.pruefe2(alt)
    login_id = {l: z["id"] for l, z in alt["zugaenge"].items()}
    id_login = {v: k for k, v in login_id.items()}
    unbekannt = sorted(l for l in leitung_logins.values() if l not in login_id)
    if unbekannt:
        raise Abbruch(f"Projektleitung: Login gibt es nicht: {', '.join(unbekannt)}")
    entfallen = sorted(sid for sid in alt["projekte"] if sid not in alle and not daten(sid))
    neu, herkunft = mg.umstellen(alt, alle, szenarien, {s: login_id[l] for s, l in leitung_logins.items()}, set(entfallen))
    namen = lambda ids: [id_login[i] for i in ids]                      # noqa: E731
    projekte = []
    for sid, p in neu["projekte"].items():
        g = p["geteilt_mit"]
        projekte.append({"projekt": sid, "im_katalog": sid in alle, "daten": daten(sid) if sid not in alle else [], "varianten": len(szenarien(sid)) if sid in alle else 0,
                         "projektleitung": id_login.get(p["projektleitung"]),
                         "mitglieder": sorted(namen(p["mitglieder"])),
                         "variantenauswahl": {id_login[k]: v for k, v in sorted(p["variantenauswahl"].items(),
                                                                               key=lambda kv: id_login[kv[0]])},
                         "geteilt_mit": "alle" if g == "alle" else sorted(namen(g)),
                         "herkunft": {id_login[k]: v for k, v in sorted(herkunft[sid].items(), key=lambda kv: id_login[kv[0]])}})
    zugaenge = []
    for login, z in sorted(alt["zugaenge"].items()):
        n = neu["zugaenge"][login]
        unterschiede = mg.vergleich(mg.sicht_modell2(alt, z, alle, szenarien), mg.sicht(neu, n, alle, szenarien))
        vorher = {l["fall"] for l in laeufe if mg.lauf_sichtbar2(alt, z, l["fall"], l["projekt"], l["szenario"], l["fertig"])}
        nachher = {l["fall"] for l in laeufe if za.lauf_sichtbar(neu, n, l["fall"], l["projekt"], l["szenario"], l["fertig"])}
        lauf = {"vorher": len(vorher), "nachher": len(nachher), "mehr": sorted(nachher - vorher), "weniger": sorted(vorher - nachher)}
        zugaenge.append({"login": login, "gast": bool(z.get("gast")), "laeufe": lauf,
                         "entfaellt": {k: z[k] for k in mg.ENTFALLEN_ZUGANG if k in z},
                         "startprojekt": [z.get("startprojekt"), n.get("startprojekt")],
                         "sicht": "gleich" if not unterschiede and not lauf["mehr"] and not lauf["weniger"] else "anders",
                         "unterschiede": unterschiede})
    liste = {"projekte": projekte, "zugaenge": zugaenge, "entfallen": entfallen, "laeufe": len(laeufe),
             "entfaellt_oben": {"bereiche": sorted(alt["bereiche"]), "legacy": alt["legacy"]}}
    text = markdown(liste)
    return {"neu": neu, "liste": liste, "markdown": text, "freigabe": hashlib.sha256(text.encode()).hexdigest()}


def markdown(l: dict) -> str:
    j = lambda x: ", ".join(x) or "–"                                   # noqa: E731
    z = ["# Änderungsliste Mitgliedschaft (Zugangsmodell 3)", "", "## Projekte", "",
         "| Projekt | im Katalog | Varianten | Projektleitung | Mitglieder | Variantenauswahl (Übergang) | geteilt mit |",
         "|---|---|---|---|---|---|---|"]
    for p in l["projekte"]:
        auswahl = j([f"{k}: {len(v['sichtbar'])} sichtbar/{len(v['bearbeitbar'])} bearbeitbar"
                     for k, v in p["variantenauswahl"].items()])
        z.append(f"| {p['projekt']} | {'ja' if p['im_katalog'] else 'nein, Daten: ' + j(p['daten'])} | {p['varianten']} | "
                 f"{p['projektleitung'] or '– (nur Admin)'} | {j(p['mitglieder'])} | {auswahl} | "
                 f"{p['geteilt_mit'] if p['geteilt_mit'] == 'alle' else j(p['geteilt_mit'])} |")
    z += ["", "## Herkunft", ""]
    for p in l["projekte"]:
        for login, grund in p["herkunft"].items():
            z.append(f"- {p['projekt']} / {login}: {grund}")
    z += ["", "## Zugänge: Sicht vorher und nachher", "",
          f"Verglichen: Varianten je Projekt und {l['laeufe']} Läufe.", "",
          "| Login | Gast | entfällt | Startprojekt | Läufe vorher -> nachher | Sicht | Unterschiede |", "|---|---|---|---|---|---|---|"]
    for a in l["zugaenge"]:
        u = "; ".join(f"{x['projekt']} ({x['vorher'] or '–'} -> {x['nachher'] or '–'}): "
                      + ", ".join(f"{k} {j(v)}" for k, v in x.items() if k not in ("projekt", "vorher", "nachher") and v)
                      for x in a["unterschiede"]) or "–"
        s, lf = a["startprojekt"], a["laeufe"]
        lt = f"{lf['vorher']} -> {lf['nachher']}" + (f"; mehr: {j(lf['mehr'])}" if lf["mehr"] else "") \
            + (f"; weniger: {j(lf['weniger'])}" if lf["weniger"] else "")
        z.append(f"| {a['login']} | {'ja' if a['gast'] else 'nein'} | {j(f'{k}={v}' for k, v in a['entfaellt'].items())} | "
                 f"{s[0] or '–'} -> {s[1] or '–'} | {lt} | {a['sicht']} | {u} |")
    e = l["entfaellt_oben"]
    z += ["", f"Entfallende Projekteinträge (kein Katalogprojekt, keine Daten): {j(l['entfallen'])}"]
    z += ["", f"Entfällt oben: Bereiche {j(e['bereiche'])}; Legacy {json.dumps(e['legacy'], ensure_ascii=False)}", ""]
    return "\n".join(z)


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    a.add_argument("--zugaenge", type=Path, required=True, help="Zugangsdatei (KC_BENUTZER der Instanz)")
    a.add_argument("--daten", type=Path, required=True, help="Datenwurzel mit projekte/ (KC_DATEN der Instanz), nur lesen")
    a.add_argument("--jobs", type=Path, help="Jobordner der Instanz (KC_JOBS), nur lesen; Vorgabe wie der Server")
    a.add_argument("--projektleitung", action="append", default=[], metavar="SID=LOGIN",
                   help="Projektleitung für ein Projekt ohne Eigentümer")
    a.add_argument("--plan", type=Path, help="neuer Ordner für die Änderungsliste (Markdown und JSON)")
    a.add_argument("--anwenden", action="store_true", help="Plan anwenden (nur mit --freigabe)")
    a.add_argument("--freigabe", help="SHA-256 der freigegebenen Änderungsliste")
    a.add_argument("--betriebsdateien", action="store_true",
                   help="Betriebs-Zugangsdatei zulassen: nur bei angehaltenem Server und nur, wenn jeder Zugang "
                        "dieselbe Sicht behält")
    o = a.parse_args(argv)
    try:
        leitung = dict(e.split("=", 1) for e in o.projektleitung)
    except ValueError:
        a.error("--projektleitung SID=LOGIN")
    try:
        if o.anwenden and o.betriebsdateien:
            if pids := betriebsdateien.server_auf([o.zugaenge]):
                raise Abbruch(f"Server läuft noch auf der Zugangsdatei (PID {', '.join(map(str, pids))}); erst anhalten")
        elif o.anwenden and o.zugaenge.resolve() == GESCHUETZT_ZUGAENGE.resolve():
            raise Abbruch("Die Betriebs-Zugangsdatei wird nicht verändert; Kopie angeben "
                          "(Betrieb: --betriebsdateien im Wartungsfenster)")
        alt = json.loads(o.zugaenge.read_text(encoding="utf-8"))
        alle, szenarien, daten, laeufe = katalog(o.daten, o.jobs)
        plan = plan_erstellen(alt, alle, szenarien, leitung, daten, laeufe)
        z = plan["liste"]["zugaenge"]
        print(f"Projekte: {len(plan['liste']['projekte'])} (ohne Katalogprojekt: "
              f"{sum(not p['im_katalog'] for p in plan['liste']['projekte'])}); Zugänge: {len(z)}; "
              f"gleiche Sicht: {sum(x['sicht'] == 'gleich' for x in z)}; andere Sicht: "
              f"{', '.join(x['login'] for x in z if x['sicht'] != 'gleich') or '–'}")
        print(f"Entfallende Projekteinträge (kein Katalogprojekt, keine Daten): {', '.join(plan['liste']['entfallen']) or '–'}")
        if o.plan is not None:
            o.plan.mkdir(parents=True)                               # neuer Ordner, nichts überschreiben
            (o.plan / "aenderungsliste.md").write_text(plan["markdown"], encoding="utf-8")
            (o.plan / "aenderungsliste.json").write_text(
                json.dumps({"freigabe": plan["freigabe"], **plan["liste"]}, ensure_ascii=False, indent=1) + "\n",
                encoding="utf-8")
            print(f"Plan: {o.plan}")
        print(f"Freigabe (SHA-256): {plan['freigabe']}")
        if not o.anwenden:
            print("Trockenlauf: nichts geändert.")
            return 0
        if o.freigabe != plan["freigabe"]:
            raise Abbruch("Freigabe passt nicht zur aktuellen Änderungsliste; nichts geändert")
        anders = [x["login"] for x in z if x["sicht"] != "gleich"]
        if o.betriebsdateien and anders:
            raise Abbruch(f"Im Betrieb muss jeder Zugang dieselbe Sicht behalten: {', '.join(anders)}; nichts geändert")
        if not server_liest_modell3():
            raise Abbruch("Der Server liest Zugangsmodell 3 erst ab Schritt 3b; nichts geändert")
        print(f"Sicherung: {sicherungen.sichern([o.zugaenge], 'mitgliedschaft')}")
        tmp = o.zugaenge.with_name(o.zugaenge.name + ".neu")
        tmp.write_text(json.dumps(plan["neu"], ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.chmod(tmp, o.zugaenge.stat().st_mode & 0o777)
        os.replace(tmp, o.zugaenge)
        print("Angewendet.")
        return 0
    except (Abbruch, Meldung, OSError, ValueError, KeyError) as e:
        print(f"Abbruch: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
