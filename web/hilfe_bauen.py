#!/usr/bin/env python3
"""Erzeugt die Webhilfe aus docs/web und den jeweiligen Sprachfassungen.

Kleiner Markdown-Umsetzer nur für die dort verwendeten Elemente (Überschriften, Absätze,
Listen, Tabellen, Code, fett, Links). Verweise auf weitere Repo-Dateien werden
als Projektdokumentation gekennzeichnet. Nach Änderungen der Anleitungen neu ausführen.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "core"))
from literatur import apa, read_bib  # noqa: E402
from klimacheck_web import sprachmodul, wertelisten  # noqa: E402

ZITIERT: list[str] = []
DOKU = REPO / "docs" / "web"
QUELLEN = [DOKU / sprachmodul.RUECKFALL / name for name in
           ("kurzanleitung.md", "anleitung.md", "netzbetrieb.md", "betriebsanleitung.md")]
ADMIN = DOKU / sprachmodul.RUECKFALL / "adminhilfe.md"
DATENSCHUTZ = DOKU / sprachmodul.RUECKFALL / "datenschutz.md"
ZIEL = REPO / "web" / "klimacheck_web" / "static" / "hilfe.html"
_AUSGABEN: dict[Path, bytes] | None = None
HILFE_ANKER = {"kurzanleitung.md": "kurzanleitung", "anleitung.md": "anleitung",
               "netzbetrieb.md": "netzbetrieb", "betriebsanleitung.md": "betrieb"}
ABSCHNITTSANKER = {
    "Projektkopie mit Basismodell und allen Szenarien": "projektkopie",
    "Project copy with base model and all scenarios": "projektkopie",
    "Projektkopie ohne Simulationen einladen": "admin-projektkopie",
    "Import a project copy without simulations": "admin-projektkopie",
    "Vollständigen fertigen Fall per scp kopieren": "fall-kopieren",
    "Copy a complete finished case with scp": "fall-kopieren",
    "2. Start": "einsteigen", "2. Getting started": "einsteigen",
    "4. Standorte": "modell-szenario", "4. Sites": "modell-szenario",
    "8. Simulation vorbereiten": "simulation-planen", "8. Prepare a simulation": "simulation-planen",
    "10. Ergebnisse": "ergebnisse", "10. Results": "ergebnisse",
    "Probleme lösen": "probleme", "Troubleshooting": "probleme",
    "API-Referenz": "admin-referenz", "API reference": "admin-referenz",
    "Terminalbefehle": "admin-befehle", "Terminal commands": "admin-befehle",
    "Admin-Rezepte für den Alltag": "admin-rezepte", "Everyday admin recipes": "admin-rezepte",
    "Betrieb und Verwaltung": "admin-betrieb", "Operations and administration": "admin-betrieb",
    "Installation und Pfade": "installation", "Installation and paths": "installation",
    "Pipelineübersicht im Adminbereich": "pipeline", "Simulation pipeline in the admin area": "pipeline",
    "Projekt anlegen, Leitung und Mitglieder festlegen": "rezept-zugaenge", "Create a project and set its lead and members": "rezept-zugaenge",
    "Rolle bearbeiten und einzelne Nutzer abweichen lassen": "rezept-rollen", "Edit a role and let individual users deviate": "rezept-rollen",
    "Lernpfad anlegen und einem Kurs zuweisen": "rezept-lernpfade", "Create a learning path and assign it to a course": "rezept-lernpfade",
    "Fall finden und Fortschritt lesen": "rezept-fortschritt", "Find a case and read its progress": "rezept-fortschritt",
    "Fall einstellen, bauen und steuern": "rezept-fallsteuerung", "Prepare, build and control a case": "rezept-fallsteuerung",
    "Fall archivieren oder gezielt löschen": "rezept-fallarchiv", "Archive or delete a case": "rezept-fallarchiv",
    "Läufe vergleichen und Kennzahlen auswerten": "rezept-auswertung", "Compare runs and analyse statistics": "rezept-auswertung",
    "Besuche und Warteschlangenverlauf nachsehen": "rezept-verlauf", "Review visits and queue history": "rezept-verlauf",
    "Testreferenzjahr hochladen und Periodenmerker setzen": "rezept-try-perioden",
    "Upload a test reference year and set period markers": "rezept-try-perioden",
    "12. Schaltflächen": "schaltflaechen", "12. Buttons": "schaltflaechen",
    "Rand, Ausgaben und Modellzeit im Fallformular": "fallformular-rand",
    "Margin, outputs and model time in the case form": "fallformular-rand",
    "Ein Formular für alle Fälle": "fallformular-fest", "One form for all cases": "fallformular-fest",
    "Schulhof am Luftbild kartieren": "schulhofprojekt", "Map a schoolyard from aerial imagery": "schulhofprojekt",
    "Bezugsquellen für Geodaten": "geodatenquellen", "Geodata sources": "geodatenquellen",
    "Modellbau": "modellbau", "Build the model": "modellbau",
    "Ordnung halten": "ordnung-halten", "Keep your work organised": "ordnung-halten",
    "Literatur": "quellenhinweise", "References": "quellenhinweise",
    '1. Zweck und Grenzen': '1-zweck-und-grenzen',
    '1. Purpose and limitations': '1-zweck-und-grenzen',
    '3. Aufbau der Oberfläche': '3-aufbau-der-oberfläche',
    '3. Interface layout': '3-aufbau-der-oberfläche',
    'Standort aus offenen Daten anlegen': 'standort-aus-offenen-daten-anlegen',
    'Create a site from open data': 'standort-aus-offenen-daten-anlegen',
    'Eigene Geodaten laden': 'eigene-geodaten-laden',
    'Load your own geodata': 'eigene-geodaten-laden',
    '5. Szenarien': '5-szenarien',
    '5. Scenarios': '5-szenarien',
    '6. Maßnahmen und Vegetation': '6-maßnahmen-und-vegetation',
    '6. Interventions and vegetation': '6-maßnahmen-und-vegetation',
    'Gebäude: Neubau, Abriss, Gebäude ändern': 'gebäude-neubau-abriss-gebäude-ändern',
    'Buildings: add, demolish and edit': 'gebäude-neubau-abriss-gebäude-ändern',
    'Schattendach': 'schattendach',
    'Shade roof': 'schattendach',
    'Fassaden- und Dachbegrünung': 'fassaden--und-dachbegrünung',
    'Green facades and roofs': 'fassaden--und-dachbegrünung',
    'Plan als Vorlage': 'plan-als-vorlage',
    'Use a plan as a drawing guide': 'plan-als-vorlage',
    'Schatten und Sonnenstunden': 'schatten-und-sonnenstunden',
    'Shade and sun hours': 'schatten-und-sonnenstunden',
    '7. Wetter (Meteo-Profil)': '7-wetter-meteo-profil',
    '7. Weather profiles': '7-wetter-meteo-profil',
    'Standardfall und Ausgabeumfang': 'standardfall-und-ausgabeumfang',
    'Standard case and output scope': 'standardfall-und-ausgabeumfang',
    'PALM-Parameter für Forschungsläufe': 'palm-parameter-für-forschungsläufe',
    'PALM parameters for research runs': 'palm-parameter-für-forschungsläufe',
    '9. Simulation starten und verfolgen': '9-simulation-starten-und-verfolgen',
    '9. Start and monitor a simulation': '9-simulation-starten-und-verfolgen',
    'Ressourcenscheduler': 'ressourcenscheduler',
    'Resource scheduler': 'ressourcenscheduler',
    'Fallrezept: Modellgestaltung und Rechnung verbinden': 'fallrezept-modellgestaltung-und-rechnung-verbinden',
    'Case recipe: connect model design and simulation': 'fallrezept-modellgestaltung-und-rechnung-verbinden',
    'Domain, Materialien und vollständige Modelleingaben exportieren': 'domain-materialien-und-vollständige-modelleingaben-exportieren',
    'Export the domain, materials and complete model inputs': 'domain-materialien-und-vollständige-modelleingaben-exportieren',
    'Lauf kennzeichnen': 'lauf-kennzeichnen',
    'Classify a run': 'lauf-kennzeichnen',
    'Batch: mehrere Simulationen planen': 'batch-mehrere-simulationen-planen',
    'Batch: plan several simulations': 'batch-mehrere-simulationen-planen',
    'Werte in Karten und Schnitten ablesen': 'werte-in-karten-und-schnitten-ablesen',
    'Reading values on maps and sections': 'werte-in-karten-und-schnitten-ablesen',
    'Räumliche Schnitte (Forschung)': 'räumliche-schnitte-forschung',
    'Spatial sections (Research)': 'räumliche-schnitte-forschung',
    'Laden und Vergleichen': 'laden-und-vergleichen',
    'Loading and comparing': 'laden-und-vergleichen',
    'Größen in der Ergebnisansicht': 'größen-in-der-ergebnisansicht',
    'Quantities in the results view': 'größen-in-der-ergebnisansicht',
    '11. Logs und Protokoll': '11-logs-und-protokoll',
    '11. Logs and activity history': '11-logs-und-protokoll',
    '13. Bekannte Grenzen': '13-bekannte-grenzen',
    '13. Known limitations': '13-bekannte-grenzen',
    'Beispiel: Was bringt ein zusätzlicher Baum am Schulhof?': 'beispiel-was-bringt-ein-zusätzlicher-baum-am-schulhof',
    'Example: What would an extra tree do for the schoolyard?': 'beispiel-was-bringt-ein-zusätzlicher-baum-am-schulhof',
    'Zugang, Profil und Projekt erkennen': 'zugang-profil-und-projekt-erkennen',
    'Identify your account, profile and project': 'zugang-profil-und-projekt-erkennen',
    'Mit einer eigenen Kopie beginnen': 'mit-einer-eigenen-kopie-beginnen',
    'Start with your own copy': 'mit-einer-eigenen-kopie-beginnen',
    'Gemeinsam an einem zugewiesenen Szenario arbeiten': 'gemeinsam-an-einem-zugewiesenen-szenario-arbeiten',
    'Work together on an assigned scenario': 'gemeinsam-an-einem-zugewiesenen-szenario-arbeiten',
    'Mehrere Wetterlagen nachvollziehbar vergleichen': 'mehrere-wetterlagen-nachvollziehbar-vergleichen',
    'Compare several weather conditions reproducibly': 'mehrere-wetterlagen-nachvollziehbar-vergleichen',
    'Frühere Szenariostände sichern und wiederverwenden': 'frühere-szenariostände-sichern-und-wiederverwenden',
    'Save and reuse earlier scenario versions': 'frühere-szenariostände-sichern-und-wiederverwenden',
    'Eine Rechnung vorbereiten und ihre Eingaben exportieren': 'eine-rechnung-vorbereiten-und-ihre-eingaben-exportieren',
    'Prepare a simulation and export its inputs': 'eine-rechnung-vorbereiten-und-ihre-eingaben-exportieren',
    'Neuigkeiten nach der Anmeldung': 'neuigkeiten-nach-der-anmeldung',
    'Announcements after sign-in': 'neuigkeiten-nach-der-anmeldung',
    'Verwaltungspfade': 'verwaltungspfade',
    'Administration endpoints': 'verwaltungspfade',
    'Aktionen für Zugangsmodell 3': 'aktionen-für-zugangsmodell-3',
    'Actions for access model 3': 'aktionen-für-zugangsmodell-3',
    'Ersteller und Altbestand': 'ersteller-und-altbestand',
    'Creators and legacy work': 'ersteller-und-altbestand',
    'Neuigkeiten veröffentlichen': 'neuigkeiten-veröffentlichen',
    'Publish announcements': 'neuigkeiten-veröffentlichen',
    'Entfallen seit 13.12.2026': 'entfallen-seit-13122026',
    'Removed on 13 December 2026': 'entfallen-seit-13122026',
    'Auf dem Server, bei jedem Start': 'auf-dem-server-bei-jedem-start',
    'On the server, at every start': 'auf-dem-server-bei-jedem-start',
    'Von einem anderen Rechner': 'von-einem-anderen-rechner',
    'From another computer': 'von-einem-anderen-rechner',
    'Was man wissen sollte': 'was-man-wissen-sollte',
    'What to know': 'was-man-wissen-sollte',
    'Betreiberangaben für die eigene Installation': 'betreiberangaben-für-die-eigene-installation',
    'Provider details for your installation': 'betreiberangaben-für-die-eigene-installation',
    'Schutz hinter dem Tunnel (21.11.2026)': 'schutz-hinter-dem-tunnel-21112026',
    'Protection behind the tunnel (21 November 2026)': 'schutz-hinter-dem-tunnel-21112026',
    'Adminbereich hinter Cloudflare Access': 'adminbereich-hinter-cloudflare-access',
    'Administration behind Cloudflare Access': 'adminbereich-hinter-cloudflare-access',
    'Zugang von außen: Optionen (offen, nachrangig; Stand 15.11.2026)': 'zugang-von-außen-optionen-offen-nachrangig-stand-15112026',
    'External access: options (open, lower priority, as of 15 November 2026)': 'zugang-von-außen-optionen-offen-nachrangig-stand-15112026',
    'Wenn es nicht geht': 'probleme',
    'Dienste und Erreichbarkeits-Watchdog': 'dienste-und-erreichbarkeits-watchdog',
    'Services and availability watchdog': 'dienste-und-erreichbarkeits-watchdog',
    'Gemeinsame Dienstbefehle': 'gemeinsame-dienstbefehle',
    'Common service commands': 'gemeinsame-dienstbefehle',
    'Dienste im Einzelnen': 'dienste-im-einzelnen',
    'Individual services': 'dienste-im-einzelnen',
    'Was geprüft und wiederhergestellt wird': 'was-geprüft-und-wiederhergestellt-wird',
    'Checks and recovery': 'was-geprüft-und-wiederhergestellt-wird',
    'Einrichtung nach Freigabe': 'einrichtung-nach-freigabe',
    'Setup after approval': 'einrichtung-nach-freigabe',
    'Vorlagen und bestehende Installationshinweise': 'vorlagen-und-bestehende-installationshinweise',
    'Templates and existing installation notices': 'vorlagen-und-bestehende-installationshinweise',
}
QUELLSTAND = re.compile(r"^<!-- source-sha256: ([0-9a-f]{64}) -->$", re.MULTILINE)


def abschnittsanker(titel: str) -> str:
    return re.sub(r"[^\w-]", "", titel.lower().replace(" ", "-"))


def inline(t: str, sprache: str = "de", admin: bool = False) -> str:
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)

    def link(m):
        text, ziel = m.group(1), m.group(2)
        if ziel.startswith("http"):
            return f'<a href="{ziel}">{text}</a>'
        if "literatur.md#" in ziel:
            k = ziel.split("#")[1]
            if k not in ZITIERT:
                ZITIERT.append(k)
            return f'<a href="#lit_{k}">{text}</a>'
        datei, _, abschnitt = ziel.partition("#")
        if abschnitt:
            bekannte = {abschnittsanker(titel): anker for titel, anker in ABSCHNITTSANKER.items()}
            abschnitt = bekannte.get(html.unescape(abschnitt), abschnitt)
        if not datei and abschnitt:
            return f'<a href="#{abschnitt}">{text}</a>'
        if datei == "adminhilfe.md":
            anker = {"pipelineübersicht-im-adminbereich": "pipeline", "simulation-pipeline-in-the-admin-area": "pipeline",
                     "installation-und-pfade": "installation", "installation-and-paths": "installation"}.get(
                         html.unescape(abschnitt), abschnitt if abschnitt in ABSCHNITTSANKER.values() else "admin-rezepte")
            return f'<a href="/hilfe/admin?sprache={sprache}#{anker}">{text}</a>'
        anker = HILFE_ANKER.get(datei)
        if anker:
            if abschnitt:
                anker = abschnitt
            if datei == "betriebsanleitung.md" and abschnitt in ("ordnung-halten", "keep-your-work-organised"):
                anker = "ordnung-halten"
            ist_admin = datei == "netzbetrieb.md"
            pfad = "" if admin == ist_admin else ("/hilfe/admin" if ist_admin else "/hilfe") + f"?sprache={sprache}"
            return f'<a href="{pfad}#{anker}">{text}</a>'
        return f'{text} <span class="q">({hilfetext("project_documentation", sprache)})</span>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)


# Zeichnungen aus static/groessen/ (creu 24.12.2026): in der Anleitung als eigene Zeile ![Alternativtext](Pfad), der Pfad
# zeigt auf web/klimacheck_web/static/groessen/<name>.svg; die Hilfe lädt sie über /groessen/ in der Sprache der Seite.
BILDZEILE = re.compile(r"!\[([^\]]+)\]\((?:[./]*/)?(?:web/klimacheck_web/static/)?groessen/([a-z_]+\.svg)\)")
BILDSTIL = "max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px"


def zeichnung(datei: str, alt: str, sprache: str) -> str:
    """<figure> mit Zeichnung aus static/groessen/ in der Sprache der Seite; fehlt die Datei: Fehler beim Bau."""
    if not (REPO / "web" / "klimacheck_web" / "static" / "groessen" / datei).is_file():
        raise ValueError(f"Zeichnung fehlt: groessen/{datei}")
    bild_sprache = "" if sprache == sprachmodul.RUECKFALL else f"?sprache={sprache}"
    return (f'<figure class="hilfe-bild"><img src="/groessen/{datei}{bild_sprache}" alt="{html.escape(alt)}" '
            f'loading="lazy" style="{BILDSTIL}"></figure>')


def umsetzen(md: str, sprache: str = "de", *, admin: bool = False, ebene: int = 0,
             abschnittslinks: bool = True) -> str:
    aus, liste, tabelle, code, absatz = [], None, [], False, []
    ablauf = None

    def formatieren(t):
        return inline(t, sprache, admin)

    def schliessen():
        nonlocal liste, tabelle, absatz
        if absatz:
            aus.append("<p>" + formatieren(" ".join(absatz)) + "</p>"); absatz = []
        if liste:
            aus.append(f"</{liste}>"); liste = None
        if tabelle:
            kopf, *rest = [r for r in tabelle if not re.match(r"^\|\s*-", r)]
            zellen = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            aus.append("<table><tr>" + "".join(f"<th>{formatieren(c)}</th>" for c in zellen(kopf)) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{formatieren(c)}</td>" for c in zellen(r)) + "</tr>" for r in rest)
                       + "</table>")
            tabelle = []
    for z in md.splitlines():
        if ablauf is not None:
            if z == "```":
                aus.append('<ol class="hilfe-ablauf">' + "".join(ablauf) + "</ol>")
                ablauf = None
            else:
                titel, trennzeichen, text = z.partition(" | ")
                if not trennzeichen or not titel.strip() or not text.strip():
                    raise ValueError(f"Ungültiger Ablaufschritt: {z!r}")
                ablauf.append(f"<li><strong>{formatieren(titel)}</strong><span>{formatieren(text)}</span></li>")
            continue
        if not code and z == "```ablauf":
            schliessen()
            ablauf = []
            continue
        if z.lstrip().startswith("```"):
            if code:
                aus.append("</pre>"); code = False
            else:
                schliessen(); aus.append("<pre>"); code = True
            continue
        if code:
            aus.append(html.escape(z)); continue
        if z in ("<details>", "</details>"):
            schliessen()
            aus.append(z)
            continue
        if (m := re.fullmatch(r"<summary>([^<>]+)</summary>", z)):
            schliessen()
            aus.append(f"<summary>{formatieren(m[1])}</summary>")
            continue
        if (m := BILDZEILE.fullmatch(z.strip())):
            schliessen()                                  # Zeichnung (creu 24.12.2026): eigene Zeile ![Alt](…/groessen/x.svg)
            aus.append(zeichnung(m[2], m[1], sprache))
            continue
        if z.startswith("|"):
            if absatz or liste:
                t, tabelle = tabelle, []; schliessen(); tabelle = t
            tabelle.append(z); continue
        if tabelle:
            schliessen()
        m = re.match(r"^(#{1,4})\s+(.*)", z)
        if m:
            schliessen(); n = len(m.group(1)) + ebene
            anker = ABSCHNITTSANKER.get(m.group(2))
            if anker is None and abschnittslinks and len(m.group(1)) > 1:
                anker = abschnittsanker(m.group(2))
            hid = f' id="{anker}"' if anker else ""
            aus.append(f"<h{n}{hid}>{formatieren(m.group(2))}</h{n}>"); continue
        m = re.match(r"^(\s*)(- |\d+\. )(.*)", z)
        if m:
            if absatz:
                a = absatz; absatz = []; aus.append("<p>" + formatieren(" ".join(a)) + "</p>")
            art = "ol" if m.group(2)[0].isdigit() else "ul"
            if liste != art:
                if liste:
                    aus.append(f"</{liste}>")
                start = f' start="{m.group(2)[:-2]}"' if art == "ol" and m.group(2) != "1. " else ""
                aus.append(f"<{art}{start}>"); liste = art
            aus.append(f"<li>{formatieren(m.group(3))}"); continue
        if not z.strip():
            schliessen(); continue
        if liste and z.startswith("  "):          # Folgezeile eines Listenpunkts, ab zwei Leerzeichen (creu 24.12.2026)
            aus[-1] += " " + formatieren(z.strip()); continue
        absatz.append(z.strip())
    if ablauf is not None:
        raise ValueError("Ablaufgrafik ohne schließenden Markdown-Zaun")
    schliessen()
    return "\n".join(aus)


def groessen_erklaert(sprache: str) -> str:
    """Abschnitt „Größen erklärt“ aus web/klimacheck_web/groessen.json (themen, Grafiken in static/groessen)."""
    k = json.loads((REPO / "web" / "klimacheck_web" / "groessen.json").read_text(encoding="utf-8"))
    namen = {}
    for g, e in k["groessen"].items():
        namen.setdefault(e["thema"], []).append(g)
    teile = []
    bild_sprache = "" if sprache == sprachmodul.RUECKFALL else f"?sprache={sprache}"
    for t, e in k["themen"].items():
        titel = html.escape(sprachmodul.text(f"ui.topic.{t}.title", sprache=sprache))
        text = inline(sprachmodul.text(f"ui.topic.{t}.text", sprache=sprache))
        if t in namen:
            wer = hilfetext("quantity_list", sprache) + " " + ", ".join(f"<code>{html.escape(g)}</code>" for g in namen[t])
        else:
            wer = html.escape(sprachmodul.text(e["ort_key"], sprache=sprache)) if "ort_key" in e else ""
        teile.append(f'<h3 id="thema_{t}">{titel}</h3>'
                     f'<img src="/groessen/{e["bild"]}{bild_sprache}" alt="{titel}" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px">'
                     f'<p>{text}</p><p class="q">{wer}</p>')
    zusammenfassung = inline(sprachmodul.text("ui.help.topics_hint", sprache=sprache))
    return f'<h2 id="groessen">{hilfetext("topics", sprache)}</h2><p>{zusammenfassung}</p>' + "".join(teile)


def eingaben_erklaert(sprache: str, seite: str = "hauptseite") -> str:
    """Feldhilfe aus demselben Katalog wie die i-Knöpfe an den Eingabefeldern (static/hilfeknopf.js); je Seite die
    Felder mit passendem „seite“ (Vorgabe hauptseite; verwaltung kommt in die Admin-Hilfe, 29.12.2026)."""
    d = json.loads((REPO / "web" / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))
    zeilen = []
    for k, e in d["felder"].items():
        if e.get("seite", "hauptseite") != seite:
            continue
        titel, kurz, text = (sprachmodul.text(f"{e['text_key']}.{teil}", sprache=sprache)
                             for teil in ("title", "short", "text"))
        bild = ""
        if e.get("bild"):                                 # Zeichnung zum Feld (parameter.json bild, creu 24.12.2026)
            alt = sprachmodul.text(f"figure.{Path(e['bild']).stem}.label_1", sprache=sprache)
            bild = zeichnung(e["bild"], alt, sprache)
        zeilen.append(f'<tr id="par_{html.escape(k)}"><td>{html.escape(titel)}</td><td>{inline(kurz)}</td>'
                      f'<td>{inline(text)}{bild}</td><td class="q" lang="de">{html.escape(e["quelle"])}</td></tr>')
    titel = hilfetext("inputs", sprache)
    hinweis = inline(sprachmodul.text("ui.help.inputs_hint", sprache=sprache))
    kopf = "".join(f"<th>{hilfetext(k, sprache)}</th>" for k in ("field", "summary", "explanation", "source"))
    return f'<h2 id="eingaben">{titel}</h2><p>{hinweis}</p><table><tr>{kopf}</tr>' + "".join(zeilen) + "</table>"


def belaege_erklaert(sprache: str) -> str:
    """PALM-Werte und Beschriftungen aus denselben Quellen wie die Oberfläche."""
    from klimacheck_core import materialbestand
    from klimacheck_core.standort import lade_katalog
    d = materialbestand.oberflaechen(lade_katalog())

    def zahl(wert):
        if wert is None:
            return ""
        text = str(wert)
        return text.replace(".", ",") if sprache == sprachmodul.RUECKFALL else text

    zeilen = []
    for name, w in d["materialien"].items():
        art = hilfetext("material_kind." + w["art"], sprache)
        titel = html.escape(wertelisten.materialname(name, sprache))
        zeilen.append(f"<tr><td>{titel}</td><td>{html.escape(w['palm_name'])}</td><td>{art}</td>"
                      f"<td>{zahl(w['albedo'])}</td><td>{zahl(w.get('waermeleitung_w_mk'))}</td>"
                      f"<td>{zahl(w.get('waermespeicher_mj_m3k'))}</td><td>{zahl(w.get('lai'))}</td></tr>")
    titel = hilfetext("material_details", sprache)
    hinweis = inline(sprachmodul.text("ui.help.material_details_hint", sprache=sprache))
    kopf = [hilfetext("material_" + k, sprache) for k in ("name", "palm", "type")]
    kopf += ["Albedo", hilfetext("material_conductivity", sprache), hilfetext("material_capacity", sprache), "LAI"]
    tabelle = "<table><tr>" + "".join(f"<th>{spalte}</th>" for spalte in kopf) + "</tr>" + "".join(zeilen) + "</table>"
    quelle = f'<p class="q">{hilfetext("source", sprache)}: <span lang="de">{html.escape(d["quelle"])}</span></p>'
    return f'<h2 id="belaege">{titel}</h2><p>{hinweis}</p>' + tabelle + quelle


def hilfetext(key: str, sprache: str) -> str:
    return html.escape(sprachmodul.text(f"ui.help.{key}", sprache=sprache))


NAVIGATION = (("guide_menu_start", (("kurzanleitung", "quick_guide"), ("einsteigen", "getting_started"),
                                    ("betrieb", "work_and_sharing"), ("ordnung-halten", "organise_work"))),
              ("guide_menu_workflow", (("modell-szenario", "model_and_scenario"),
                                       ("simulation-planen", "plan_simulation"), ("ergebnisse", "results"),
                                       ("probleme", "troubleshooting"))),
              ("guide_menu_reference", (("schaltflaechen", "buttons"), ("groessen", "quantities"),
                                        ("belaege", "materials"), ("eingaben", "inputs"),
                                        ("literatur", "literature"))))
ADMIN_NAVIGATION = (("admin-rezepte", "admin_recipes"), ("admin-referenz", "api_reference"),
                    ("admin-befehle", "terminal_commands"), ("admin-betrieb", "administration"),
                    ("netzbetrieb", "network_operation"))


def quelle(q: Path, sprache: str, *, ebene: int = 0, ohne_titel: bool = False) -> str:
    lokal = q.parent.with_name(sprache) / q.name
    rueckfall = sprache != sprachmodul.RUECKFALL and not lokal.is_file()
    md = QUELLSTAND.sub("", (q if rueckfall else lokal).read_text(encoding="utf-8"))
    if ohne_titel and md.startswith("# "):
        md = md.partition("\n")[2]
    text = umsetzen(md, sprache, admin=q.name in (ADMIN.name, "netzbetrieb.md"), ebene=ebene,
                    abschnittslinks=q.name != DATENSCHUTZ.name)
    return f'<div lang="de">{text}</div>' if rueckfall else text


def quellstand() -> str:
    """Inhalte der verwendeten Text-/Datenquellen und ihrer Umsetzer binden."""
    dateien = {
        REPO / "web" / "hilfe_bauen.py", REPO / "scripts" / "literatur.py",
        REPO / "docs" / "literatur" / "literatur.bib",
        REPO / "core" / "klimacheck_core" / "materialbestand.py",
        REPO / "core" / "klimacheck_core" / "standort.py",
        REPO / "core" / "klimacheck_core" / "materialdatenbank.json",
        REPO / "core" / "klimacheck_core" / "materialkatalog_v0_1.json",
        REPO / "web" / "klimacheck_web" / "sprachmodul.py",
        REPO / "web" / "klimacheck_web" / "wertelisten.py",
        REPO / "web" / "klimacheck_web" / "parameter.json",
        REPO / "web" / "klimacheck_web" / "groessen.json",
    }
    for sprache in {"de", "en", *sprachmodul.sprachen()}:
        dateien.update((DOKU / sprache / q.name) for q in (*QUELLEN, ADMIN, DATENSCHUTZ)
                       if (DOKU / sprache / q.name).is_file())
    dateien.update(sprachmodul.ORDNER.rglob("*.json"))
    stand = hashlib.sha256()
    for datei in sorted(dateien):
        stand.update(str(datei.relative_to(REPO)).encode("utf-8") + b"\0")
        stand.update(hashlib.sha256(datei.read_bytes()).digest())
    return stand.hexdigest()


def erzeuge_ausgaben() -> dict[Path, bytes]:
    """Vollständig rendern, ohne eine Ausgabedatei zu schreiben."""
    global _AUSGABEN
    if _AUSGABEN is not None:
        raise RuntimeError("Hilfebau wird bereits ausgeführt")
    _AUSGABEN = {}
    try:
        for q in (*QUELLEN, ADMIN, DATENSCHUTZ):
            pruefe_englischen_quellstand(q)
        for sprache in sorted(sprachmodul.sprachen()):
            seite(sprache)
            adminseite(sprache)
            datenschutz_seite(sprache)
        return _AUSGABEN
    finally:
        _AUSGABEN = None


def schreibe_ausgaben(ausgaben: dict[Path, bytes]) -> None:
    for ziel, inhalt in sorted(ausgaben.items()):
        if ziel.is_file() and ziel.read_bytes() == inhalt:
            print("unverändert:", ziel)
            continue
        ziel.write_bytes(inhalt)
        print("geschrieben:", ziel)


def ausgabe(ziel: Path, text: str) -> None:
    inhalt = text.encode("utf-8")
    if _AUSGABEN is None:
        schreibe_ausgaben({ziel: inhalt})
    else:
        if ziel in _AUSGABEN:
            raise ValueError(f"Doppeltes Ausgabeziel: {ziel}")
        _AUSGABEN[ziel] = inhalt


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pruefen", action="store_true", help="Ausgaben mit den Quellen vergleichen, nichts schreiben")
    args = parser.parse_args(argv)
    vorher = quellstand()
    ausgaben = erzeuge_ausgaben()
    if quellstand() != vorher:
        raise SystemExit("Hilfequellen während der Erzeugung geändert; keine Ausgabe geschrieben.")
    if args.pruefen:
        veraltet = [ziel for ziel, inhalt in sorted(ausgaben.items())
                    if not ziel.is_file() or ziel.read_bytes() != inhalt]
        if veraltet:
            raise SystemExit("\n".join(f"Hilfeausgabe fehlt oder ist veraltet: {ziel}" for ziel in veraltet))
        print(f"Hilfe: {len(ausgaben)} Ausgaben entsprechen den Quellen; Quellstand {vorher}.")
        return
    schreibe_ausgaben(ausgaben)
    print(f"Hilfe: Quellstand {vorher}.")


def pruefe_englischen_quellstand(q: Path) -> None:
    englisch = q.parent.with_name("en") / q.name
    if not englisch.is_file():
        raise SystemExit(f"Englische Hilfequelle fehlt: {englisch}")
    stand = QUELLSTAND.search(englisch.read_text(encoding="utf-8"))
    if not stand or stand[1] != hashlib.sha256(q.read_bytes()).hexdigest():
        raise SystemExit(f"{englisch}: Deutsche Quelle geändert. Englischen Text und Quellprüfsumme abgleichen.")


def literatur_abschnitt(sprache: str) -> str:
    if not ZITIERT:
        return ""
    bib = {e["key"]: e for e in read_bib()}
    lit = "".join(f'<li id="lit_{k}">{inline(apa(bib[k], mit_pruefvermerken=False))}' + (f' <a href="https://doi.org/{bib[k]["doi"]}">doi:{html.escape(bib[k]["doi"])}</a>' if bib[k].get("doi") else "")
                  + "</li>" for k in ZITIERT if k in bib)
    return f'<h2 id="literatur">{hilfetext("literature", sprache)}</h2><ul>{lit}</ul>'


def seite(sprache: str) -> None:
    ZITIERT.clear()
    anleitung = quelle(DOKU / "de" / "anleitung.md", sprache, ebene=1)
    kurz = quelle(DOKU / "de" / "kurzanleitung.md", sprache, ebene=1)
    betrieb = quelle(DOKU / "de" / "betriebsanleitung.md", sprache, ebene=1)
    fachhilfe = groessen_erklaert(sprache) + belaege_erklaert(sprache) + eingaben_erklaert(sprache)
    inhalt = (f'<div id="kurzanleitung">{kurz}</div><div id="anleitung">{anleitung}</div>'
              f'<div id="betrieb">{betrieb}</div>{fachhilfe}{literatur_abschnitt(sprache)}')
    # Alte URLs enthalten einen Fragmentbezeichner, den nur der Browser sieht.
    for anker in ("admin-referenz", "admin-rezepte", "netzbetrieb"):
        inhalt += (f'<p class="hilfe-weiterleitung" id="{anker}">'
                   f'<a href="/hilfe/admin?sprache={sprache}#{anker}">{hilfetext("admin_title", sprache)}</a></p>')
    hilfeseite_schreiben(sprache, inhalt, [])


def adminseite(sprache: str) -> None:
    ZITIERT.clear()
    anleitung = quelle(ADMIN, sprache, ohne_titel=True)
    netz = quelle(DOKU / "de" / "netzbetrieb.md", sprache, ebene=1)
    rezepte = re.findall(r'<h3 id="(rezept-[^"]+)">([^<]+)</h3>', anleitung)
    punkte = [(anker, hilfetext(key, sprache)) for anker, key in ADMIN_NAVIGATION]
    eingaben = eingaben_erklaert(sprache, "verwaltung")     # i-Knöpfe der Verwaltung (29.12.2026)
    hilfeseite_schreiben(sprache, f'{anleitung}<div id="netzbetrieb">{netz}</div>{eingaben}{literatur_abschnitt(sprache)}',
                         [punkte[0], *rezepte, *punkte[1:], ("eingaben", hilfetext("inputs", sprache))], admin=True)


def hilfeseite_schreiben(sprache: str, inhalt: str, navigation: list[tuple[str, str]], *,
                         admin: bool = False) -> None:
    name = "hilfe_admin" if admin else "hilfe"
    suffix = "" if sprache == sprachmodul.RUECKFALL else "." + sprache
    ziel_hilfe = ZIEL.with_name(f"{name}{suffix}.html")
    titel = hilfetext("admin_title" if admin else "user_title", sprache)
    def menue(punkte):
        return "".join(f'<li><a href="#{anker}">{text}</a></li>' for anker, text in punkte)

    nav = ("<ul>" + menue(navigation) + "</ul>") if admin else "".join(
        f'<section><h2>{hilfetext(gruppe, sprache)}</h2><ul>'
        + menue((anker, hilfetext(key, sprache)) for anker, key in punkte)
        + "</ul></section>" for gruppe, punkte in NAVIGATION
    )
    sprachen = " · ".join(
        f'<a href="?sprache={code}" data-hilfe-sprache hreflang="{code}" lang="{code}">{html.escape(label)}</a>'
        for code, label in sorted(sprachmodul.sprachen().items()))
    zurueck = "/admin" if admin else "/"
    zurueck_text = hilfetext("back_to_admin" if admin else "back_to_app", sprache)
    andere_hilfe = (f' · <a href="/hilfe?sprache={sprache}">{hilfetext("user_title", sprache)}</a>' if admin else "")
    inhalt_label = hilfetext("contents", sprache)
    hinweis = ""
    if '<div lang="de">' in inhalt:
        hinweis = f'<p class="q">{hilfetext("german_fallback", sprache)}</p>'
    ausgabe(ziel_hilfe, f"""<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KlimaCheck – {titel}</title><style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:20px auto;padding:0 16px;color:#202d32;line-height:1.55}}
header p{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.5rem 1rem}}
nav ul{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.5rem}}
nav a{{display:block;background:#eef3f3;border-radius:.35rem;padding:.45rem .65rem}}
nav h2{{font-size:.92rem;margin:0;color:#315b63}}
.hilfe-navigation section{{margin:1rem 0}}
.hilfe-navigation section ul{{margin:.4rem 0}}
main :target{{scroll-margin-top:1rem}}
details{{padding:.5rem .75rem;border:1px solid #d5dfe0;border-radius:.45rem;margin:1rem 0}}
summary{{cursor:pointer;font-weight:650}}
table{{display:block;overflow-x:auto;border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #d5dfe0;padding:4px 7px;vertical-align:top;text-align:left;font-size:.9rem}}
th{{background:#eef3f3}}pre{{background:#f3f6f6;padding:8px;border-radius:6px;overflow:auto}}code{{background:#f0f3f3;padding:0 3px}}
.q{{color:#5c7177;font-size:.85em}}h1{{border-bottom:2px solid #173b46}}h2{{margin-top:2rem}}
.hilfe-weiterleitung:not(:target){{display:none}}
.hilfe-ablauf{{display:flex;gap:1.75rem;list-style:none;padding:0;margin:1.25rem 0 1.5rem}}
.hilfe-ablauf li{{position:relative;display:grid;align-content:start;gap:.35rem;flex:1;min-width:0;
background:#eef6f5;border:1px solid #9ab9b6;border-top:4px solid #286762;border-radius:.45rem;padding:.8rem}}
.hilfe-bild{{margin:.6rem 0 .9rem}}
.hilfe-ablauf strong{{color:#173b46}}
.hilfe-ablauf span{{font-size:.9rem;overflow-wrap:anywhere}}
.hilfe-ablauf li+li::before{{content:"";position:absolute;top:50%;left:-1.6rem;width:1.25rem;border-top:2px solid #286762}}
.hilfe-ablauf li+li::after{{content:"";position:absolute;top:calc(50% - .24rem);left:-.83rem;width:.45rem;height:.45rem;
border:solid #286762;border-width:2px 2px 0 0;transform:rotate(45deg)}}
@media screen and (max-width:650px){{
 .hilfe-ablauf{{flex-direction:column}}
 .hilfe-ablauf li+li::before{{top:-1.75rem;left:1.1rem;width:auto;height:1.35rem;border:0;border-left:2px solid #286762}}
 .hilfe-ablauf li+li::after{{top:-.9rem;left:.88rem;transform:rotate(135deg)}}
}}
@media print{{
 body{{font-size:10pt;max-width:none;margin:0;padding:0;color:#111}}
 header p,.hilfe-navigation,.hilfe-weiterleitung,footer{{display:none!important}}
 h1,h2,h3,h4{{break-after:avoid}}
 thead{{display:table-header-group}}
 table{{display:table;width:100%}}tr,.hilfe-ablauf,.hilfe-bild{{break-inside:avoid}}
 .hilfe-bild img{{max-width:12cm!important}}
 .hilfe-ablauf li{{background:white}}
}}
</style></head><body>
<header><p><span><a href="{zurueck}">{zurueck_text}</a>{andere_hilfe}</span><span>{sprachen}</span></p><h1>{titel}</h1></header>
<details open class="hilfe-navigation"><summary>{inhalt_label}</summary><nav aria-label="{inhalt_label}">{nav}</nav></details>
<main>{hinweis}
{inhalt}
</main><footer><p class="q">{hilfetext("generated_from", sprache)}</p></footer>
<script>
function hilfeAbschnittAktualisieren(){{
 const anker=location.hash;
 for(const link of document.querySelectorAll('[data-hilfe-sprache]'))link.hash=anker;
 const umzug=document.getElementById(anker.slice(1));
 if(umzug?.classList.contains('hilfe-weiterleitung'))location.replace(umzug.firstElementChild.href);
}}
addEventListener('hashchange',hilfeAbschnittAktualisieren);
hilfeAbschnittAktualisieren();
</script></body></html>
""")


def datenschutz_seite(sprache: str) -> None:
    deutsch = sprache == sprachmodul.RUECKFALL
    if not deutsch and not (DATENSCHUTZ.parent.with_name(sprache) / DATENSCHUTZ.name).is_file():
        return
    titel = "Impressum und Datenschutz" if deutsch else sprachmodul.text("ui.login.privacy", sprache=sprache)
    zur_anmeldung = "Zur Anmeldung" if deutsch else sprachmodul.text("ui.login.submit", sprache=sprache)
    nav = f'<a href="/anmelden">{html.escape(zur_anmeldung)}</a>'
    if not deutsch:
        nav += ' · <a href="/datenschutz?sprache=de" hreflang="de" lang="de">Deutsche Fassung</a>'
    ziel = ZIEL.with_name("datenschutz.html" if deutsch else f"datenschutz.{sprache}.html")
    ausgabe(ziel, f'<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    f'<title>KlimaCheck – {html.escape(titel)}</title>'
                    '<style>body{font:16px system-ui,sans-serif;max-width:850px;margin:2rem auto;'
                    'padding:0 1rem;line-height:1.6;color:#202d32}h2{margin-top:2rem}</style>'
                    f'</head><body><p>{nav}</p>' +
                    quelle(DATENSCHUTZ, sprache) + '</body></html>')


if __name__ == "__main__":
    main()
