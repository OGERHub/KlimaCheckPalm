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
DATENSCHUTZ = DOKU / sprachmodul.RUECKFALL / "datenschutz.md"
ZIEL = REPO / "web" / "klimacheck_web" / "static" / "hilfe.html"
HILFE_ANKER = {"kurzanleitung.md": "kurzanleitung", "anleitung.md": "anleitung",
               "netzbetrieb.md": "netzbetrieb", "betriebsanleitung.md": "betrieb"}
ABSCHNITTSANKER = {
    "Admin-Befehle und API": "admin-referenz", "Admin commands and API": "admin-referenz",
    "Admin-Rezepte für den Alltag": "admin-rezepte", "Everyday admin recipes": "admin-rezepte",
    "12. Schaltflächen": "schaltflaechen", "12. Buttons": "schaltflaechen",
    "Schulhof am Luftbild kartieren": "schulhofprojekt", "Map a schoolyard from aerial imagery": "schulhofprojekt",
    "Bezugsquellen für Geodaten": "geodatenquellen", "Geodata sources": "geodatenquellen",
    "Modellbau": "modellbau", "Build the model": "modellbau",
}
QUELLSTAND = re.compile(r"^<!-- source-sha256: ([0-9a-f]{64}) -->$", re.MULTILINE)


def inline(t: str, sprache: str = "de") -> str:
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
        anker = HILFE_ANKER.get(ziel.partition("#")[0])
        if anker:
            return f'<a href="#{anker}">{text}</a>'
        return f'{text} <span class="q">({hilfetext("project_documentation", sprache)})</span>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)


def umsetzen(md: str, sprache: str = "de") -> str:
    aus, liste, tabelle, code, absatz = [], None, [], False, []

    def formatieren(t):
        return inline(t, sprache)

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
        if z.startswith("|"):
            if absatz or liste:
                t, tabelle = tabelle, []; schliessen(); tabelle = t
            tabelle.append(z); continue
        if tabelle:
            schliessen()
        m = re.match(r"^(#{1,4})\s+(.*)", z)
        if m:
            schliessen(); n = len(m.group(1))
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


NAVIGATION = (("kurzanleitung", "quick_guide"), ("anleitung", "manual"), ("betrieb", "work_and_sharing"),
              ("netzbetrieb", "network_operation"), ("groessen", "quantities"), ("belaege", "materials"),
              ("eingaben", "inputs"), ("literatur", "literature"))


def quelle(q: Path, sprache: str) -> str:
    lokal = q.parent.with_name(sprache) / q.name
    if sprache != sprachmodul.RUECKFALL and lokal.is_file():
        return umsetzen(QUELLSTAND.sub("", lokal.read_text(encoding="utf-8")), sprache)
    text = umsetzen(q.read_text(encoding="utf-8"))
    return text if sprache == sprachmodul.RUECKFALL else f'<div lang="de">{text}</div>'


def main() -> None:
    for q in (*QUELLEN, DATENSCHUTZ):
        pruefe_englischen_quellstand(q)
    for sprache in sprachmodul.sprachen():
        seite(sprache)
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
    teile = [quelle(q, sprache) for q in QUELLEN]
    deutsch = sprache == sprachmodul.RUECKFALL
    teile.append(groessen_erklaert(sprache) + belaege_erklaert(sprache) + eingaben_erklaert(sprache))
    bib = {e["key"]: e for e in read_bib()}
    lit = "".join(f'<li id="lit_{k}">{inline(apa(bib[k], mit_pruefvermerken=False))}' + (f' <a href="https://doi.org/{bib[k]["doi"]}">doi:{html.escape(bib[k]["doi"])}</a>' if bib[k].get("doi") else "")
                  + "</li>" for k in ZITIERT if k in bib)
    ziel_hilfe = ZIEL if deutsch else ZIEL.with_name(f"hilfe.{sprache}.html")
    punkte = list(NAVIGATION)
    if 'id="schaltflaechen"' in teile[1]:
        punkte.insert(4, ("schaltflaechen", "buttons"))
    nav = " · ".join(f'<a href="#{anker}">{hilfetext(key, sprache)}</a>' for anker, key in punkte)
    hinweis = ""
    if any(teil.startswith('<div lang="de">') for teil in teile):
        hinweis = f'<p class="q">{hilfetext("german_fallback", sprache)}</p>'
    ziel_hilfe.write_text(f"""<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">
<title>KlimaCheck Web – {hilfetext("title", sprache)}</title><style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:20px auto;padding:0 16px;color:#202d32;line-height:1.5}}
table{{border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #d5dfe0;padding:4px 7px;vertical-align:top;text-align:left;font-size:.9rem}}
th{{background:#eef3f3}}pre{{background:#f3f6f6;padding:8px;border-radius:6px;overflow:auto}}code{{background:#f0f3f3;padding:0 3px}}
.q{{color:#5c7177;font-size:.85em}}h1{{border-bottom:2px solid #173b46}}hr{{margin:30px 0}}
</style></head><body>
<p>{nav}</p>{hinweis}
<div id="kurzanleitung">{teile[0]}</div><hr><div id="anleitung">{teile[1]}</div><hr><div id="betrieb">{teile[3]}</div><hr><div id="netzbetrieb">{teile[2]}</div><hr><div>{teile[4]}</div>
<hr><h2 id="literatur">{hilfetext("literature", sprache)}</h2><ul>{lit}</ul>
<p class="q">{hilfetext("generated_from", sprache)}</p></body></html>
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
