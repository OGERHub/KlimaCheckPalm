#!/usr/bin/env python3
"""Gesamtliste der Meldungscodes aus den Prüfbögen der Schichten 2 und 5a (docs/i18n/sprachmodul-2*.md).

Liest alle Tabellen mit der Spalte „Schlüssel“ (oder „Behandlung“) und, falls vorhanden, „Parameter“, sammelt je Code die Fundstellen und die
Parameternamen und prüft die Bögen gegeneinander:
- gleicher Code mit verschiedenen Parametern (Parametervertrag, Prüfbogen 1, B2),
- Schreibweise der Codes (msg.<bereich>.<name>, snake_case),
- lokale Pfade (`path`) als öffentlicher Parameter; reservierte Codes werden nicht geprüft.
Die Parameter werden aus dem ersten Satz der Spalte gelesen (Namen in Backticks vor „=“ oder allein); Werte nach „=“,
Listen in eckigen Klammern und Erläuterungen in runden Klammern zählen nicht, „(neu: …)“ schon. Parameter in einem Satzteil mit „nur Protokoll“ gelten als
Protokollparameter. Das Ergebnis ist eine Arbeitsliste zur Durchsicht, keine Spezifikation.

    python3 scripts/meldungscodes.py --csv docs/i18n/meldungscodes.csv
    python3 scripts/meldungscodes.py --check
"""
from __future__ import annotations

import argparse
import collections
import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOEGEN = sorted((ROOT / "docs/i18n").glob("sprachmodul-2*.md"))
CODE = re.compile(r"`(msg\.[a-z_]+\.[a-z0-9_]+)`")
NAME = re.compile(r"^msg\.[a-z][a-z0-9_]*\.[a-z][a-z0-9_]*$")
RESERVIERT = {"msg.access.admin_only"}
# Werte, die in Parameterspalten in Backticks stehen, aber keine Parameternamen sind
KEINE_PARAMETER = {"tree", "palm_tree", "les", "surface", "ground", "upper", "both", "demolition", "local",
                   "true", "false", "null"}


def spalten(zeile: str) -> list[str]:
    return [t.strip() for t in re.split(r"(?<!\\)\|", zeile.strip())[1:-1]]


def parameter(zelle: str) -> tuple[set[str], set[str]]:
    oeffentlich, protokoll = set(), set()
    z = re.sub(r"\(neu(?:,|:)\s*", "(neu ", zelle)
    while True:                                                  # Erläuterungen in Klammern, auch verschachtelt
        neu = re.sub(r"\((?!neu )[^()]*\)", " ", z)               # (außer „(neu …)“)
        if neu == z:
            break
        z = neu
    z = re.split(r"\.\s+(?=[A-ZÄÖÜ])|;\s+(?=[a-zäöü])", z)[0]   # nur der erste Satz trägt den Vertrag
    z = re.sub(r"\[[^\]]*\]", " ", z)                          # Wertelisten
    z = re.sub(r"=\s*`[^`]*`", "=", z)                        # Werte nach =
    z = re.sub(r"=\s*[\d.,]+", "=", z)
    for teil in re.split(r"[;]", z):
        namen = [n for n in re.findall(r"`([a-z][a-z0-9_]*)`", teil) if n not in KEINE_PARAMETER]
        (protokoll if "nur Protokoll" in teil or "nur im Protokoll" in teil else oeffentlich).update(namen)
    return oeffentlich - protokoll, protokoll


def lesen():
    eintraege = []
    for bogen in BOEGEN:
        kopf = None
        for nr, zeile in enumerate(bogen.read_text(encoding="utf-8").splitlines(), 1):
            if not zeile.startswith("|"):
                kopf = None
                continue
            z = spalten(zeile)
            if kopf is None:
                kopf = z
                continue
            schluessel = "Schlüssel" if "Schlüssel" in kopf else "Behandlung" if "Behandlung" in kopf else None
            if zeile.startswith("|---") or schluessel is None:
                continue
            ks = kopf.index(schluessel)
            ps = kopf.index("Parameter") if "Parameter" in kopf else None
            if len(z) <= ks:
                continue
            # Codes, die nur zur Abgrenzung genannt werden („nicht `msg…`“), zählen nicht als Verwendung
            codes = CODE.findall(re.sub(r"nicht\s+`msg\.[^`]+`", "", z[ks]))
            if not codes or "entfällt" in z[ks]:
                continue
            p_oe, p_pr = parameter(z[ps]) if ps is not None and len(z) > ps else (set(), set())
            # Bei mehreren Codes in einer Zelle (aufgeteilt) sind die Parameter nicht eindeutig zuzuordnen
            for c in codes:
                eintraege.append({"code": c, "bogen": bogen.name, "zeile": nr, "stelle": z[0],
                                  "parameter": set() if len(codes) > 1 else p_oe,
                                  "protokoll": set() if len(codes) > 1 else p_pr,
                                  "mehrfach": len(codes) > 1})
    return eintraege


KURZ = {"speicher": "speicher.py", "server": "server.py", "benutzer": "benutzer.py", "zugaenge": "zugaenge.py",
        "treiber": "palm_treiber.py", "baum": "palm_baum.py", "antrieb": "antrieb.py", "fallrezept": "fallrezept.py",
        "ergebnisse": "ergebnisse.py", "schnitte": "schnitte.py", "lieferung": "lieferung.py", "ablegen": "ablegen.py",
        "batch": "batch.py", "pipeline": "pipeline.py", "szenario_paket": "szenario_paket.py", "komfort": "komfort.py",
        "referenzvergleich": "referenzvergleich.py", "web modellexport": "modellexport.py",
        "core modellexport": "modellexport.py", "vorschau": "vorschau.py", "plan": "plan.py",
        "neuigkeiten": "neuigkeiten.py", "laufnotiz": "laufnotiz.py", "domain": "domain.py", "standort": "standort.py",
        "materialbestand": "materialbestand.py", "referenzzustand": "referenzzustand.py", "zugang": "zugang.py",
        "besuche": "besuche.py", "profile": "profile.py", "ressourcen": "ressourcen.py", "szenario": "szenario.py",
        "laufkennzeichnung": "laufkennzeichnung.py"}


def _zahlen(s: str) -> set[int]:
    aus = set()
    for a, b in re.findall(r"(\d+)\s*[–-]\s*(\d+)", s):
        aus |= set(range(int(a), int(b) + 1))
    return aus | {int(n) for n in re.findall(r"\d+", s)}


def abdeckung() -> set[tuple[str, int]]:
    """(Dateiname, Zeile) aller Stellen, die ein Bogen behandelt.

    Quellen: erste Tabellenspalte (auch mehrere Dateien: „zugaenge 450, server 816“), Verweise im Text der Zeile
    („`speicher.py` Z. 639, 843“) und Aufzählungen „Betroffen: Z. …“. Ohne Dateiangabe gilt die Datei aus der
    letzten Überschrift, sonst die erste unter „Gelesen:“ genannte Datei des Bogens."""
    gedeckt = set()
    verweis = re.compile(r"`(?:[a-z_]+/)*([a-z_]+\.py)`\s+Z\.\s*([\d,–\- und]+)")
    for bogen in BOEGEN:
        text = bogen.read_text(encoding="utf-8")
        m = re.search(r"Gelesen:[^`]*`(?:[a-z_]+/)*([a-z_]+\.py)`", text)
        standard = m.group(1) if m else None
        datei = standard
        for zeile in text.splitlines():
            for d, z in verweis.findall(zeile):
                gedeckt |= {(d, n) for n in _zahlen(z)}
            if zeile.startswith("#"):
                m = (re.findall(r"`(?:[a-z_]+/)*([a-z_]+)\.py`", zeile)
                     or re.findall(r"`([a-z_]+)\.[a-z_]+(?:,|`)", zeile))
                datei = (m[0] + ".py") if m else datei
                continue
            if zeile.startswith("| ") and not zeile.startswith("|---"):
                z = spalten(zeile)
                m = re.search(r"`(?:[a-z_]+/)*([a-z_]+\.py)`", z[0])
                if m:                                            # Tabelle „Datei | Zeilen | Inhalt“
                    gedeckt |= {(m.group(1), n) for n in _zahlen(z[1] if len(z) > 1 else "")}
                    continue
                k = datei
                for teil in re.split(r"[,;()]", z[0]):
                    teil = teil.strip()
                    for name in sorted(KURZ, key=len, reverse=True):
                        if teil.startswith(name):
                            k, teil = KURZ[name], teil[len(name):]
                            break
                    if k:
                        gedeckt |= {(k, n) for n in _zahlen(teil)}
            elif "Betroffen: Z." in zeile and datei:
                gedeckt |= {(datei, n) for n in _zahlen(zeile.split("Betroffen:")[1])}
    return gedeckt


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", type=Path, default=ROOT / "docs/i18n/meldungscodes.csv")
    ap.add_argument("--check", action="store_true", help="nur prüfen, Rückgabe 1 bei Befunden")
    ap.add_argument("--abdeckung", action="store_true", help="Meldungen aus meldungsliste.csv ohne Bogenzeile auflisten")
    a = ap.parse_args()
    if a.abdeckung:
        g = abdeckung()
        offen = [x for x in csv.DictReader((ROOT / "docs/i18n/meldungsliste.csv").open(encoding="utf-8"))
                 if x["gruppe"] == "meldung" and (Path(x["datei"]).name, int(x["zeile"])) not in g]
        for x in offen:
            print(f"{x['datei']}:{x['zeile']}  {x['vorlage'][:80]}")
        print(f"{len(offen)} Meldungsstellen ohne Bogenzeile")
        return 1 if offen else 0
    e = lesen()
    je = collections.defaultdict(list)
    for x in e:
        je[x["code"]].append(x)
    befunde = []
    for c, xs in sorted(je.items()):
        if not NAME.match(c):
            befunde.append(f"Schreibweise: {c}")
        if c in RESERVIERT:
            continue
        vertraege = {frozenset(x["parameter"]) for x in xs if not x["mehrfach"] and x["parameter"]}
        if len(vertraege) > 1:
            befunde.append(f"Parameter verschieden: {c}: " + " | ".join(
                f"{x['bogen'].removeprefix('sprachmodul-').removesuffix('.md')} Z.{x['zeile']} {sorted(x['parameter'])}"
                for x in xs if x["parameter"]))
    # Lokale Pfade sind nie öffentlicher Parameter (Prüfbogen 2, Entscheidung 7)
    for x in e:
        if "path" in x["parameter"]:
            befunde.append(f"öffentlicher Parameter path: {x['code']} ({x['bogen']} Z.{x['zeile']})")
    if a.check:
        for b in befunde:
            print(b)
        print(f"{len(je)} Codes, {len(befunde)} Befunde")
        return 1 if befunde else 0
    with a.csv.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["code", "bereich", "parameter", "nur_protokoll", "stellen", "boegen"])
        for c, xs in sorted(je.items()):
            w.writerow([c, c.split(".")[1], " ".join(sorted(set().union(*(x["parameter"] for x in xs)))),
                        " ".join(sorted(set().union(*(x["protokoll"] for x in xs)))),
                        "; ".join(f"{x['stelle']}" for x in xs),
                        " ".join(sorted({x["bogen"].removeprefix("sprachmodul-").removesuffix(".md") for x in xs}))])
    bereiche = collections.Counter(c.split(".")[1] for c in je)
    print(f"{len(je)} Codes aus {len(BOEGEN)} Bögen, {len(e)} Fundstellen -> {a.csv}")
    print("je Bereich:", dict(sorted(bereiche.items())))
    print(f"{len(befunde)} Befunde")
    for b in befunde:
        print(" ", b)
    return 0


if __name__ == "__main__":
    sys.exit(main())
