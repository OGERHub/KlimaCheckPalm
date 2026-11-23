#!/usr/bin/env python3
"""Gesamtliste und Gesamtkontrolle der Meldungscodes aus den Prüfbögen (docs/i18n/sprachmodul-2*.md).

Grundlage sind ausschließlich Tabellenzeilen der Bögen. Jede Zeile ordnet Fundstellen (Datei, Zeile) entweder einem
oder mehreren Codes zu oder nennt eine Behandlung ohne Code (z. B. „entfällt“, „englisch im Code“, „Schicht 3“,
Wertcode, Modulschlüssel). Querverweise im Fließtext zählen nicht. Aus denselben Zuordnungen entstehen
- die CSV (Code, Bereich, Parametervertrag, Fundstellen),
- --check: gleicher Code hat überall denselben Vertrag (öffentliche und Protokollparameter, auch leere Verträge),
  jeder Code ist richtig geschrieben (msg.<bereich>.<name>), kein lokaler Pfad ist öffentlich, keine Zeile ist ohne
  Code und ohne Behandlung, keine Fundstelle hat widersprüchliche Zuordnungen,
- --abdeckung: jede Meldungsstelle aus docs/i18n/meldungsliste.csv hat einen gültigen Code oder eine Behandlung.
- --katalog: jeder registrierte Meldungscode hat in beiden Kernsprachen einen Text mit den öffentlichen Parametern.
Parameter liest das Skript aus dem ersten Satz der Spalte „Parameter“ (Namen in Backticks; Werte nach „=“, Listen in
eckigen und Erläuterungen in runden Klammern zählen nicht, „(neu: …)“ schon; Teile mit „nur Protokoll“ sind
Protokollparameter). Jede Zeile mit einem Code nennt dessen Parameter ausdrücklich oder markiert den leeren
Vertrag mit „–“. Zeilen mit mehreren Codes und Zeilen ohne ausdrücklichen Vertrag beanstandet --check.

    python3 scripts/meldungscodes.py --csv docs/i18n/meldungscodes.csv
    python3 scripts/meldungscodes.py --check
    python3 scripts/meldungscodes.py --abdeckung
    python3 scripts/meldungscodes.py --katalog
"""
from __future__ import annotations

import argparse
import collections
import csv
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOEGEN = sorted((ROOT / "docs/i18n").glob("sprachmodul-2*.md"))
INVENTAR = ROOT / "docs/i18n/meldungsliste.csv"
CODE = re.compile(r"`(msg\.[^`\s]+)`")
NAME = re.compile(r"^msg\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
MODULSCHLUESSEL = re.compile(r"`([a-z][a-z0-9_]*\.[a-z0-9_.<>:]+)`")
RESERVIERT = {"msg.access.admin_only"}
BEHANDLUNG = ("entfällt", "englisch im Code", "Schicht 1", "Schicht 3", "Schicht 6", "Wertcode", "kein Meldungstext",
              "Herkunft", "Sprachobjekt")
KEINE_PARAMETER = {"tree", "palm_tree", "les", "surface", "ground", "upper", "both", "demolition", "local",
                   "true", "false", "null"}
KURZ = {"speicher": "speicher.py", "server": "server.py", "benutzer": "benutzer.py", "zugaenge": "zugaenge.py",
        "treiber": "palm_treiber.py", "baum": "palm_baum.py", "antrieb": "antrieb.py", "fallrezept": "fallrezept.py",
        "ergebnisse": "ergebnisse.py", "schnitte": "schnitte.py", "lieferung": "lieferung.py", "ablegen": "ablegen.py",
        "batch": "batch.py", "pipeline": "pipeline.py", "szenario_paket": "szenario_paket.py", "komfort": "komfort.py",
        "referenzvergleich": "referenzvergleich.py", "web modellexport": "web/modellexport.py",
        "core modellexport": "core/modellexport.py", "vorschau": "vorschau.py", "plan": "plan.py",
        "neuigkeiten": "neuigkeiten.py", "laufnotiz": "laufnotiz.py"}


@dataclass
class Zuordnung:
    bogen: str
    zeile: int
    stellen: set = field(default_factory=set)        # {(Datei, Zeile)}
    codes: list = field(default_factory=list)
    behandlung: str | None = None
    oeffentlich: frozenset | None = None              # None: Vertrag unbekannt
    protokoll: frozenset | None = None


def spalten(zeile: str) -> list[str]:
    return [t.strip() for t in re.split(r"(?<!\\)\|", zeile.strip())[1:-1]]


def zahlen(s: str) -> set[int]:
    s = re.sub(r"\([^)]*\)", " ", s)                                  # „(27 Meldungen)“ ist keine Zeile
    aus = set()
    for a, b in re.findall(r"(\d+)\s*[–-]\s*(\d+)", s):
        aus |= set(range(int(a), int(b) + 1))
    return aus | {int(n) for n in re.findall(r"\d+", s)}


def parameter(zelle: str) -> tuple[frozenset, frozenset] | None:
    z = re.sub(r"\(neu(?:,|:)\s*", "(neu ", zelle)
    while (neu := re.sub(r"\((?!neu )[^()]*\)", " ", z)) != z:
        z = neu
    z = re.split(r"\.\s+(?=[A-ZÄÖÜ])", z)[0]
    z = re.sub(r"\[[^\]]*\]", " ", z)
    z = re.sub(r"=\s*`[^`]*`", "=", z)
    z = re.sub(r"=\s*[\d.,]+", "=", z)
    oe, pr = set(), set()
    for teil in z.split(";"):
        namen = [n for n in re.findall(r"`([a-z][a-z0-9_]*)`", teil) if n not in KEINE_PARAMETER]
        (pr if ("nur Protokoll" in teil or "nur im Protokoll" in teil) else oe).update(namen)
    if not (oe or pr or z.strip() == "–"):
        return None
    return frozenset(oe - pr), frozenset(pr)


def dateiname(d: str) -> str:
    return d.split("/")[-1]


def lesen() -> tuple[list[Zuordnung], list[str]]:
    zuordnungen, befunde = [], []
    for bogen in BOEGEN:
        text = bogen.read_text(encoding="utf-8")
        m = re.search(r"Gelesen:[^`]*`(?:[a-z_]+/)*([a-z_]+\.py)`", text)
        datei = m.group(1) if m else None
        kopf = None
        for nr, zeile in enumerate(text.splitlines(), 1):
            if zeile.startswith("#"):
                m = (re.findall(r"`(?:[a-z_]+/)*([a-z_]+)\.py`", zeile)
                     or re.findall(r"`([a-z_]+)\.[a-z_]+(?:,|`)", zeile))
                datei = (m[0] + ".py") if m else datei
            if not zeile.startswith("|"):
                kopf = None
                continue
            z = spalten(zeile)
            if kopf is None:
                kopf = z
                continue
            if zeile.startswith("|---"):
                continue
            stellen_tabelle = kopf[:2] == ["Datei", "Zeilen"]
            ziel = next((k for k in ("Schlüssel", "Behandlung") if k in kopf), None)
            if ziel is None and not stellen_tabelle:
                continue                                              # keine Zuordnungstabelle
            zo = Zuordnung(bogen.name, nr)
            if stellen_tabelle:
                m = re.search(r"`(?:[a-z_]+/)*([a-z_]+\.py)`", z[0])
                if m and len(z) > 1:
                    zo.stellen = {(m.group(1), n) for n in zahlen(z[1])}
                zielzelle = z[kopf.index(ziel)] if ziel is not None else z[-1]
            else:
                k = datei
                for teil in re.split(r"[,;]", re.sub(r"\([^)]*\)", " ", z[0])):
                    teil = teil.strip()
                    for name in sorted(KURZ, key=len, reverse=True):
                        if teil.startswith(name):
                            k, teil = dateiname(KURZ[name]), teil[len(name):]
                            break
                    if k:
                        zo.stellen |= {(k, n) for n in zahlen(teil)}
                zielzelle = z[kopf.index(ziel)] if len(z) > kopf.index(ziel) else ""
            ohne_abgrenzung = re.sub(r"nicht\s+`msg\.[^`]+`", "", zielzelle)
            zo.codes = CODE.findall(ohne_abgrenzung)
            if not zo.codes:
                treffer = [b for b in BEHANDLUNG if b in zielzelle]
                if treffer:
                    zo.behandlung = treffer[0]
                elif MODULSCHLUESSEL.search(zielzelle):
                    zo.behandlung = "Modulschlüssel"
                elif zo.stellen:
                    befunde.append(f"ohne Code und ohne Behandlung: {bogen.name} Z.{nr}")
            if len(zo.codes) == 1 and "Parameter" in kopf and len(z) > kopf.index("Parameter"):
                vertrag = parameter(z[kopf.index("Parameter")])
                if vertrag is not None:
                    zo.oeffentlich, zo.protokoll = vertrag
            if zo.stellen or zo.codes:
                zuordnungen.append(zo)
    return zuordnungen, befunde


def pruefen(zo: list[Zuordnung], befunde: list[str]) -> dict:
    je = collections.defaultdict(list)
    for x in zo:
        for c in x.codes:
            je[c].append(x)
            if not NAME.match(c):
                befunde.append(f"Schreibweise: {c} ({x.bogen} Z.{x.zeile})")
        if x.codes and x.oeffentlich is None:
            befunde.append(f"Parametervertrag fehlt: {', '.join(x.codes)} ({x.bogen} Z.{x.zeile})")
        if x.oeffentlich and "path" in x.oeffentlich:
            befunde.append(f"öffentlicher Parameter path: {x.codes} ({x.bogen} Z.{x.zeile})")
    for c, xs in sorted(je.items()):
        if c in RESERVIERT:
            continue
        vertraege = {(x.oeffentlich, x.protokoll) for x in xs if x.oeffentlich is not None}
        if len(vertraege) > 1:
            befunde.append(f"Vertrag verschieden: {c}: " + " | ".join(
                f"{x.bogen[12:-3]} Z.{x.zeile} {sorted(x.oeffentlich)} Protokoll {sorted(x.protokoll)}"
                for x in xs if x.oeffentlich is not None))
    stellen = collections.defaultdict(set)
    for x in zo:
        if not x.codes and x.behandlung is None:
            continue
        for s in x.stellen:
            stellen[s].add(tuple(x.codes) if x.codes else (x.behandlung,))
    for s, ziele in sorted(stellen.items()):
        if len(ziele) > 1 and not all(z[0] and z[0].startswith("msg.") for z in ziele):
            befunde.append(f"Fundstelle mit Code und Behandlung zugleich: {s[0]}:{s[1]} {sorted(ziele)}")
    return je


def katalogpruefung(je, befunde):
    sys.path.insert(0, str(ROOT / "web"))
    from klimacheck_web import sprachmodul

    kataloge = {sprache: sprachmodul.laden(sprache) for sprache in ("de", "en")}
    fehlend = []
    for code, stellen in sorted(je.items()):
        vertrag = next((x.oeffentlich for x in stellen if x.oeffentlich is not None), None)
        fehlt = [sprache for sprache, katalog in kataloge.items() if not katalog.get(code, "").strip()]
        if fehlt:
            fehlend.append(code)
            print(f"Text fehlt ({', '.join(fehlt)}): {code}")
        for sprache, katalog in kataloge.items():
            if sprache not in fehlt and vertrag is not None and sprachmodul.platzhalter(katalog[code]) != vertrag:
                befunde.append(f"Parameter weichen ab ({sprache}): {code}")
    for sprache, katalog in kataloge.items():
        for code in sorted(katalog.keys() - je.keys()):
            if code.startswith("msg."):
                befunde.append(f"Nicht registriert ({sprache}): {code}")
    for befund in befunde:
        print(befund)
    print(f"{len(je) - len(fehlend)} von {len(je)} Meldungscodes mit DE- und EN-Text, {len(befunde)} weitere Befunde")
    return 1 if fehlend or befunde else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/i18n/meldungscodes.csv")
    ap.add_argument("--check", action="store_true", help="Verträge, Schreibweise, Pfade, Zeilen ohne Zuordnung")
    ap.add_argument("--abdeckung", action="store_true", help="Meldungsstellen ohne Zuordnung in einem Bogen")
    ap.add_argument("--katalog", action="store_true", help="DE- und EN-Texte und öffentliche Platzhalter pro Meldungscode")
    a = ap.parse_args()
    zo, befunde = lesen()
    je = pruefen(zo, befunde)
    if a.katalog:
        return katalogpruefung(je, befunde)
    if a.abdeckung:
        gedeckt = {s for x in zo if x.behandlung is not None or any(NAME.fullmatch(c) for c in x.codes)
                   for s in x.stellen}
        with INVENTAR.open(encoding="utf-8") as inventar:
            offen = [x for x in csv.DictReader(inventar)
                     if x["gruppe"] == "meldung" and (dateiname(x["datei"]), int(x["zeile"])) not in gedeckt]
        for x in offen:
            print(f"{x['datei']}:{x['zeile']}  {x['vorlage'][:80]}")
        print(f"{len(offen)} Meldungsstellen ohne Zuordnung")
        return 1 if offen else 0
    if a.check:
        for b in befunde:
            print(b)
        print(f"{len(je)} Codes, {len(befunde)} Befunde")
        return 1 if befunde else 0
    with a.csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", "bereich", "parameter", "nur_protokoll", "fundstellen", "boegen"])
        for c, xs in sorted(je.items()):
            bekannt = [x for x in xs if x.oeffentlich is not None]
            w.writerow([c, c.split(".")[1],
                        " ".join(sorted(bekannt[0].oeffentlich)) if bekannt else "?",
                        " ".join(sorted(bekannt[0].protokoll)) if bekannt else "?",
                        " ".join(sorted(f"{d}:{n}" for x in xs for d, n in x.stellen)),
                        " ".join(sorted({x.bogen[12:-3] for x in xs}))])
    print(f"{len(je)} Codes aus {len(BOEGEN)} Bögen, {len(zo)} Zuordnungszeilen -> {a.csv}")
    print("je Bereich:", dict(sorted(collections.Counter(c.split('.')[1] for c in je).items())))
    print(f"{len(befunde)} Befunde (Details: --check)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
