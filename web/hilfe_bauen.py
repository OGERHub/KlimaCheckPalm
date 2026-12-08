#!/usr/bin/env python3
"""Erzeugt die Webhilfe aus docs/web und den jeweiligen Sprachfassungen.

Kleiner Markdown-Umsetzer nur für die dort verwendeten Elemente (Überschriften, Absätze,
Listen, Tabellen, Code, fett, Links). Verweise auf weitere Repo-Dateien werden
als Projektdokumentation gekennzeichnet. Nach Änderungen der Anleitungen neu ausführen.
"""
from __future__ import annotations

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
HILFE_ANKER = {"kurzanleitung.md": "kurzanleitung", "anleitung.md": "anleitung",
               "netzbetrieb.md": "netzbetrieb", "betriebsanleitung.md": "betrieb"}
ABSCHNITTSANKER = {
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
    "Zugang anlegen und Projekte zuweisen": "rezept-zugaenge", "Create an account and grant project access": "rezept-zugaenge",
    "Lernpfad anlegen und einem Kurs zuweisen": "rezept-lernpfade", "Create a learning path and assign it to a course": "rezept-lernpfade",
    "Fall finden und Fortschritt lesen": "rezept-fortschritt", "Find a case and read its progress": "rezept-fortschritt",
    "Fall einstellen, bauen und steuern": "rezept-fallsteuerung", "Prepare, build and control a case": "rezept-fallsteuerung",
    "Fall archivieren oder gezielt löschen": "rezept-fallarchiv", "Archive or delete a case": "rezept-fallarchiv",
    "Läufe vergleichen und Kennzahlen auswerten": "rezept-auswertung", "Compare runs and analyse statistics": "rezept-auswertung",
    "Besuche und Warteschlangenverlauf nachsehen": "rezept-verlauf", "Review visits and queue history": "rezept-verlauf",
    "12. Schaltflächen": "schaltflaechen", "12. Buttons": "schaltflaechen",
    "Schulhof am Luftbild kartieren": "schulhofprojekt", "Map a schoolyard from aerial imagery": "schulhofprojekt",
    "Bezugsquellen für Geodaten": "geodatenquellen", "Geodata sources": "geodatenquellen",
    "Modellbau": "modellbau", "Build the model": "modellbau",
}
QUELLSTAND = re.compile(r"^<!-- source-sha256: ([0-9a-f]{64}) -->$", re.MULTILINE)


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
        if datei == "adminhilfe.md":
            anker = {"pipelineübersicht-im-adminbereich": "pipeline", "simulation-pipeline-in-the-admin-area": "pipeline",
                     "installation-und-pfade": "installation", "installation-and-paths": "installation"}.get(
                         html.unescape(abschnitt), "admin-rezepte")
            return f'<a href="/hilfe/admin?sprache={sprache}#{anker}">{text}</a>'
        anker = HILFE_ANKER.get(datei)
        if anker:
            ist_admin = datei == "netzbetrieb.md"
            pfad = "" if admin == ist_admin else ("/hilfe/admin" if ist_admin else "/hilfe") + f"?sprache={sprache}"
            return f'<a href="{pfad}#{anker}">{text}</a>'
        return f'{text} <span class="q">({hilfetext("project_documentation", sprache)})</span>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)


def umsetzen(md: str, sprache: str = "de", *, admin: bool = False, ebene: int = 0) -> str:
    aus, liste, tabelle, code, absatz = [], None, [], False, []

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
        if liste and z.startswith("   "):
            aus[-1] += " " + formatieren(z.strip()); continue
        absatz.append(z.strip())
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


def eingaben_erklaert(sprache: str) -> str:
    """Feldhilfe aus demselben Katalog wie die Hilfe an den Eingabefeldern."""
    d = json.loads((REPO / "web" / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))
    zeilen = []
    for k, e in d["felder"].items():
        titel, kurz, text = (sprachmodul.text(f"{e['text_key']}.{teil}", sprache=sprache)
                             for teil in ("title", "short", "text"))
        zeilen.append(f'<tr id="par_{html.escape(k)}"><td>{html.escape(titel)}</td><td>{inline(kurz)}</td>'
                      f'<td>{inline(text)}</td><td class="q" lang="de">{html.escape(e["quelle"])}</td></tr>')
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


NAVIGATION = (("einsteigen", "getting_started"), ("modell-szenario", "model_and_scenario"),
              ("simulation-planen", "plan_simulation"), ("ergebnisse", "results"),
              ("probleme", "troubleshooting"), ("kurzanleitung", "quick_guide"),
              ("betrieb", "work_and_sharing"), ("schaltflaechen", "buttons"),
              ("groessen", "quantities"), ("belaege", "materials"), ("eingaben", "inputs"),
              ("literatur", "literature"))
ADMIN_NAVIGATION = (("admin-rezepte", "admin_recipes"), ("admin-referenz", "api_reference"),
                    ("admin-befehle", "terminal_commands"), ("admin-betrieb", "administration"),
                    ("netzbetrieb", "network_operation"))


def quelle(q: Path, sprache: str, *, ebene: int = 0, ohne_titel: bool = False) -> str:
    lokal = q.parent.with_name(sprache) / q.name
    rueckfall = sprache != sprachmodul.RUECKFALL and not lokal.is_file()
    md = QUELLSTAND.sub("", (q if rueckfall else lokal).read_text(encoding="utf-8"))
    if ohne_titel and md.startswith("# "):
        md = md.partition("\n")[2]
    text = umsetzen(md, sprache, admin=q.name in (ADMIN.name, "netzbetrieb.md"), ebene=ebene)
    return f'<div lang="de">{text}</div>' if rueckfall else text


def main() -> None:
    for q in (*QUELLEN, ADMIN, DATENSCHUTZ):
        pruefe_englischen_quellstand(q)
    for sprache in sprachmodul.sprachen():
        seite(sprache)
        adminseite(sprache)
        datenschutz_seite(sprache)


def pruefe_englischen_quellstand(q: Path) -> None:
    englisch = q.parent.with_name("en") / q.name
    if not englisch.is_file():
        raise SystemExit(f"Englische Hilfequelle fehlt: {englisch}")
    stand = QUELLSTAND.search(englisch.read_text(encoding="utf-8"))
    if not stand or stand[1] != hashlib.sha256(q.read_bytes()).hexdigest():
        raise SystemExit(f"{englisch}: Deutsche Quelle geändert. Englischen Text und Quellprüfsumme abgleichen.")


def seite(sprache: str) -> None:
    ZITIERT.clear()
    anleitung = quelle(DOKU / "de" / "anleitung.md", sprache, ebene=1)
    kurz = quelle(DOKU / "de" / "kurzanleitung.md", sprache, ebene=1)
    betrieb = quelle(DOKU / "de" / "betriebsanleitung.md", sprache, ebene=1)
    fachhilfe = groessen_erklaert(sprache) + belaege_erklaert(sprache) + eingaben_erklaert(sprache)
    bib = {e["key"]: e for e in read_bib()}
    lit = "".join(f'<li id="lit_{k}">{inline(apa(bib[k], mit_pruefvermerken=False))}' + (f' <a href="https://doi.org/{bib[k]["doi"]}">doi:{html.escape(bib[k]["doi"])}</a>' if bib[k].get("doi") else "")
                  + "</li>" for k in ZITIERT if k in bib)
    literatur = f'<h2 id="literatur">{hilfetext("literature", sprache)}</h2><ul>{lit}</ul>'
    inhalt = (f'<div id="kurzanleitung">{kurz}</div><div id="anleitung">{anleitung}</div>'
              f'<div id="betrieb">{betrieb}</div>{fachhilfe}{literatur}')
    # Alte URLs enthalten einen Fragmentbezeichner, den nur der Browser sieht.
    for anker in ("admin-referenz", "admin-rezepte", "netzbetrieb"):
        inhalt += (f'<p class="hilfe-weiterleitung" id="{anker}">'
                   f'<a href="/hilfe/admin?sprache={sprache}#{anker}">{hilfetext("admin_title", sprache)}</a></p>')
    nav = [(anker, hilfetext(key, sprache)) for anker, key in NAVIGATION]
    hilfeseite_schreiben(sprache, inhalt, nav)


def adminseite(sprache: str) -> None:
    ZITIERT.clear()
    anleitung = quelle(ADMIN, sprache, ohne_titel=True)
    netz = quelle(DOKU / "de" / "netzbetrieb.md", sprache, ebene=1)
    rezepte = re.findall(r'<h3 id="(rezept-[^"]+)">([^<]+)</h3>', anleitung)
    punkte = [(anker, hilfetext(key, sprache)) for anker, key in ADMIN_NAVIGATION]
    hilfeseite_schreiben(sprache, f'{anleitung}<div id="netzbetrieb">{netz}</div>',
                         [punkte[0], *rezepte, *punkte[1:]], admin=True)


def hilfeseite_schreiben(sprache: str, inhalt: str, navigation: list[tuple[str, str]], *,
                         admin: bool = False) -> None:
    name = "hilfe_admin" if admin else "hilfe"
    suffix = "" if sprache == sprachmodul.RUECKFALL else "." + sprache
    ziel_hilfe = ZIEL.with_name(f"{name}{suffix}.html")
    titel = hilfetext("admin_title" if admin else "user_title", sprache)
    nav = "".join(f'<li><a href="#{anker}">{text}</a></li>' for anker, text in navigation)
    sprachen = " · ".join(
        f'<a href="?sprache={code}" data-hilfe-sprache hreflang="{code}" lang="{code}">{html.escape(label)}</a>'
        for code, label in sprachmodul.sprachen().items())
    zurueck = "/admin" if admin else "/"
    zurueck_text = hilfetext("back_to_admin" if admin else "back_to_app", sprache)
    andere_hilfe = (f' · <a href="/hilfe?sprache={sprache}">{hilfetext("user_title", sprache)}</a>' if admin else "")
    inhalt_label = hilfetext("contents", sprache)
    hinweis = ""
    if '<div lang="de">' in inhalt:
        hinweis = f'<p class="q">{hilfetext("german_fallback", sprache)}</p>'
    ziel_hilfe.write_text(f"""<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>KlimaCheck – {titel}</title><style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:20px auto;padding:0 16px;color:#202d32;line-height:1.5}}
header p{{display:flex;flex-wrap:wrap;justify-content:space-between;gap:.5rem 1rem}}
nav ul{{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,13rem),1fr));gap:.5rem}}
nav a{{display:block;background:#eef3f3;border-radius:.35rem;padding:.45rem .65rem}}
details{{padding:.5rem .75rem;border:1px solid #d5dfe0;border-radius:.45rem;margin:1rem 0}}
summary{{cursor:pointer;font-weight:650}}
table{{display:block;overflow-x:auto;border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #d5dfe0;padding:4px 7px;vertical-align:top;text-align:left;font-size:.9rem}}
th{{background:#eef3f3}}pre{{background:#f3f6f6;padding:8px;border-radius:6px;overflow:auto}}code{{background:#f0f3f3;padding:0 3px}}
.q{{color:#5c7177;font-size:.85em}}h1{{border-bottom:2px solid #173b46}}h2{{margin-top:2rem}}
.hilfe-weiterleitung:not(:target){{display:none}}
</style></head><body>
<header><p><span><a href="{zurueck}">{zurueck_text}</a>{andere_hilfe}</span><span>{sprachen}</span></p><h1>{titel}</h1></header>
<details open><summary>{inhalt_label}</summary><nav aria-label="{inhalt_label}"><ul>{nav}</ul></nav></details>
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
""", encoding="utf-8")
    print("geschrieben:", ziel_hilfe)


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
    ziel.write_text(f'<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    f'<title>KlimaCheck – {html.escape(titel)}</title>'
                    '<style>body{font:16px system-ui,sans-serif;max-width:850px;margin:2rem auto;'
                    'padding:0 1rem;line-height:1.6;color:#202d32}h2{margin-top:2rem}</style>'
                    f'</head><body><p>{nav}</p>' +
                    quelle(DATENSCHUTZ, sprache) + '</body></html>', encoding="utf-8")
    print("geschrieben:", ziel)


if __name__ == "__main__":
    main()
