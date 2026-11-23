#!/usr/bin/env python3
"""docs/web/kurzanleitung.md, anleitung.md und netzbetrieb.md -> web/klimacheck_web/static/hilfe.html.

Kleiner Markdown-Umsetzer nur für die dort verwendeten Elemente (Überschriften, Absätze,
Listen, Tabellen, Code, fett, Links). Links auf Repo-Dateien werden zu Text mit Pfad, weil der
Browser sie nicht öffnen kann. Nach jeder Änderung der Anleitung neu ausführen.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts"))
from literatur import apa, read_bib  # noqa: E402

ZITIERT: list[str] = []
QUELLEN = [REPO / "docs" / "web" / "kurzanleitung.md", REPO / "docs" / "web" / "anleitung.md",
           REPO / "docs" / "web" / "netzbetrieb.md", REPO / "docs" / "web" / "betriebsanleitung.md"]
ZIEL = REPO / "web" / "klimacheck_web" / "static" / "hilfe.html"


def inline(t: str) -> str:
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
        if ziel.startswith("kurzanleitung.md"):
            return f'<a href="#kurzanleitung">{text}</a>'
        if ziel.startswith("netzbetrieb.md"):
            return f'<a href="#netzbetrieb">{text}</a>'
        if ziel.startswith("anleitung.md"):
            return f'<a href="#anleitung">{text}</a>'
        if ziel.startswith("betriebsanleitung.md"):
            return f'<a href="#betrieb">{text}</a>'
        return f'{text} <span class="q">(Projektdokumentation)</span>'
    return re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link, t)


def umsetzen(md: str) -> str:
    aus, liste, tabelle, code, absatz = [], None, [], False, []

    def schliessen():
        nonlocal liste, tabelle, absatz
        if absatz:
            aus.append("<p>" + inline(" ".join(absatz)) + "</p>"); absatz = []
        if liste:
            aus.append(f"</{liste}>"); liste = None
        if tabelle:
            kopf, *rest = [r for r in tabelle if not re.match(r"^\|\s*-", r)]
            zellen = lambda r: [c.strip() for c in r.strip().strip("|").split("|")]
            aus.append("<table><tr>" + "".join(f"<th>{inline(c)}</th>" for c in zellen(kopf)) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in zellen(r)) + "</tr>" for r in rest)
                       + "</table>")
            tabelle = []
    for z in md.splitlines():
        if z.startswith("```"):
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
            hid = ' id="schaltflaechen"' if "Schaltflächen" in m.group(2) else ""
            aus.append(f"<h{n}{hid}>{inline(m.group(2))}</h{n}>"); continue
        m = re.match(r"^(\s*)(- |\d+\. )(.*)", z)
        if m:
            if absatz:
                a = absatz; absatz = []; aus.append("<p>" + inline(" ".join(a)) + "</p>")
            art = "ol" if m.group(2)[0].isdigit() else "ul"
            if liste != art:
                if liste:
                    aus.append(f"</{liste}>")
                aus.append(f"<{art}>"); liste = art
            aus.append(f"<li>{inline(m.group(3))}"); continue
        if not z.strip():
            schliessen(); continue
        if liste and z.startswith("   "):
            aus[-1] += " " + inline(z.strip()); continue
        absatz.append(z.strip())
    schliessen()
    return "\n".join(aus)


def groessen_erklaert() -> str:
    """Abschnitt „Größen erklärt“ aus web/klimacheck_web/groessen.json (themen, Grafiken in static/groessen)."""
    import json
    k = json.loads((REPO / "web" / "klimacheck_web" / "groessen.json").read_text(encoding="utf-8"))
    namen = {}
    for g, e in k["groessen"].items():
        namen.setdefault(e["thema"], []).append(g)
    teile = []
    for t, e in k["themen"].items():
        wer = ("Größen: " + ", ".join(f"<code>{html.escape(g)}</code>" for g in namen[t])) if t in namen \
            else html.escape(e.get("ort", ""))
        teile.append(f'<h3 id="thema_{t}">{html.escape(e["titel"])}</h3>'
                     f'<img src="/groessen/{e["bild"]}" alt="{html.escape(e["titel"])}" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px">'
                     f'<p>{inline(e["text"])}</p><p class="q">{wer}</p>')
    return ('<h2 id="groessen">Größen und Maßnahmen erklärt</h2><p>Dieselben Texte und Grafiken öffnet in der Oberfläche der Knopf '
            '<b>i</b> neben den Auswahllisten und Kartentiteln. Die Grafiken sind Schemazeichnungen, keine Modellergebnisse.</p>'
            + "".join(teile))


def eingaben_erklaert() -> str:
    """Abschnitt „Eingaben erklärt“ aus web/klimacheck_web/parameter.json (dieselben Texte wie Mouseover und i)."""
    import json
    d = json.loads((REPO / "web" / "klimacheck_web" / "parameter.json").read_text(encoding="utf-8"))
    zeilen = "".join(f'<tr id="par_{html.escape(k)}"><td>{html.escape(e["titel"])}</td><td>{inline(e["kurz"])}</td>'
                     f'<td>{inline(e["text"])}</td><td class="q">{html.escape(e["quelle"])}</td></tr>'
                     for k, e in d["felder"].items())
    return ('<h2 id="eingaben">Eingaben erklärt</h2><p>Dieselben Texte zeigt die Oberfläche als Mouseover über dem Feld '
            'und im Fenster des kleinen <b>i</b> daneben. Quelle: Abschnitt der Anleitung oder Methode.</p>'
            '<table><tr><th>Feld</th><th>Kurz</th><th>Erklärung</th><th>Quelle</th></tr>' + zeilen + '</table>')


def belaege_erklaert() -> str:
    """Tabelle „Beläge erklärt“ aus web/klimacheck_web/materialien_palm.json (scripts/palm_materialwerte.py)."""
    import json
    d = json.loads((REPO / "web" / "klimacheck_web" / "materialien_palm.json").read_text(encoding="utf-8"))
    art = {"belag": "versiegelt", "boden": "offener Boden", "vegetation": "Pflanzen", "wasser": "Wasser"}
    zahl = lambda v: "" if v is None else str(v).replace(".", ",")
    zeilen = "".join(f"<tr><td>{html.escape(n)}</td><td>{html.escape(w['palm_name'])}</td><td>{art[w['art']]}</td>"
                     f"<td>{zahl(w['albedo'])}</td><td>{zahl(w.get('waermeleitung_w_mk'))}</td>"
                     f"<td>{zahl(w.get('waermespeicher_mj_m3k'))}</td><td>{zahl(w.get('lai'))}</td></tr>"
                     for n, w in d["materialien"].items())
    return ('<h2 id="belaege">Beläge erklärt</h2><p>Der Knopf <b>i</b> neben „Material“ erklärt den gewählten Belag in '
            'Worten und zeigt ihn im Vergleich zu den anderen. Grundlage sind die Werte, die PALM für den zugeordneten '
            'Typ verwendet. Albedo: Anteil des Sonnenlichts, den die Fläche zurückwirft (dunkel = klein = heißer). '
            'Wärmeleitung und Wärmespeicher der obersten Schicht: schlecht leitende Beläge (Tartan) werden oben sehr heiß '
            'und kühlen abends schnell ab, gut leitende (Pflaster) heizen sich weniger auf, geben aber bis in die Nacht '
            'Wärme ab. LAI: Blattfläche je Bodenfläche; Pflanzen verdunsten und kühlen. Sand bekommt abweichend von '
            'PALMs Vorgabe für offenen Boden (Albedo 0,08) den PALM-Albedotyp „desert, sandy“ (0,43), Festlegung 14.11.2026. '
            'Das i-Fenster zeigt bei versiegelten Belägen außerdem die Wärmeeindringzahl √(λ·ρc) und den Schichtaufbau bis 3 m, bei '
            'Pflanzen den kleinsten Bestandeswiderstand und die wirksame Blattfläche, bei Pflanzen und offenem Boden die '
            'Wärmeeindringzahl des Bodens nach Bodenfeuchte (PALM berechnet Wärmeleitung und Wärmespeicher des Bodens aus Bodenart '
            'und Wassergehalt; trockener Boden wird oben heißer).</p>'
            '<table><tr><th>Belag</th><th>PALM-Typ</th><th>Art</th><th>Albedo</th><th>Wärmeleitung W/(m·K)</th>'
            '<th>Wärmespeicher MJ/(m³·K)</th><th>LAI</th></tr>' + zeilen + '</table>'
            f'<p class="q">Quelle: {html.escape(d["quelle"])}</p>')


# Hilfe je Sprache: docs/web/<sprache>/<name>.md (sprachmodul-plan.md, Schicht 7), sonst der deutsche Abschnitt mit Hinweis
NAV_EN = ('<p><a href="#kurzanleitung">Quick guide</a> · <a href="#anleitung">Manual</a> · <a href="#betrieb">Own work and releases</a> · '
          '<a href="#netzbetrieb">Network operation</a> · <a href="#groessen">Quantities</a> · <a href="#literatur">Literature</a></p>'
          '<p class="q">Sections without an English version are shown in German.</p>')


def quelle(q: Path, sprache: str) -> str:
    en = q.parent / sprache / q.name
    if sprache == "en" and en.exists():
        return umsetzen(en.read_text(encoding="utf-8"))
    hinweis = '<p class="q">(German only)</p>' if sprache == "en" else ""
    return hinweis + umsetzen(q.read_text(encoding="utf-8"))


def main() -> None:
    seite("de")
    seite("en")


def seite(sprache: str) -> None:
    ZITIERT.clear()
    teile = [quelle(q, sprache) for q in QUELLEN]
    teile.append(groessen_erklaert() + belaege_erklaert() + eingaben_erklaert())
    bib = {e["key"]: e for e in read_bib()}
    lit = "".join(f'<li id="lit_{k}">{inline(apa(bib[k]))}' + (f' <a href="https://doi.org/{bib[k]["doi"]}">doi:{html.escape(bib[k]["doi"])}</a>' if bib[k].get("doi") else "")
                  + "</li>" for k in ZITIERT if k in bib)
    ziel_hilfe = ZIEL if sprache == "de" else ZIEL.with_name("hilfe.en.html")
    nav = NAV_EN if sprache == "en" else None
    ziel_hilfe.write_text(f"""<!doctype html><html lang="{sprache}"><head><meta charset="utf-8">
<title>KlimaCheck Web – {"Help" if sprache == "en" else "Hilfe"}</title><style>
body{{font-family:system-ui,sans-serif;max-width:980px;margin:20px auto;padding:0 16px;color:#202d32;line-height:1.5}}
table{{border-collapse:collapse;margin:8px 0}}td,th{{border:1px solid #d5dfe0;padding:4px 7px;vertical-align:top;text-align:left;font-size:.9rem}}
th{{background:#eef3f3}}pre{{background:#f3f6f6;padding:8px;border-radius:6px;overflow:auto}}code{{background:#f0f3f3;padding:0 3px}}
.q{{color:#5c7177;font-size:.85em}}h1{{border-bottom:2px solid #173b46}}hr{{margin:30px 0}}
</style></head><body>
{nav or ""}<p{' hidden' if nav else ''}><a href="#kurzanleitung">Kurzanleitung</a> · <a href="#anleitung">Anleitung</a> · <a href="#betrieb">Eigene Arbeiten und Freigaben</a> · <a href="#netzbetrieb">Netzbetrieb</a> · <a href="#schaltflaechen">Schaltflächen</a> · <a href="#groessen">Größen erklärt</a> · <a href="#belaege">Beläge</a> · <a href="#eingaben">Eingaben erklärt</a> · <a href="#literatur">Literatur</a></p>
<div id="kurzanleitung">{teile[0]}</div><hr><div id="anleitung">{teile[1]}</div><hr><div id="betrieb">{teile[3]}</div><hr><div id="netzbetrieb">{teile[2]}</div><hr><div>{teile[4]}</div>
<hr><h2 id="literatur">{"Literature" if sprache == "en" else "Literatur"}</h2><ul>{lit}</ul>
<p class="q">Erzeugt aus der Projektdokumentation (docs/web) mit web/hilfe_bauen.py.</p></body></html>
""", encoding="utf-8")
    print("geschrieben:", ziel_hilfe)
    if sprache != "de":
        return
    datenschutz = REPO / "docs" / "web" / "datenschutz.md"
    ziel = ZIEL.with_name("datenschutz.html")
    ziel.write_text('<!doctype html><html lang="de"><head><meta charset="utf-8">'
                    '<meta name="viewport" content="width=device-width,initial-scale=1">'
                    '<title>KlimaCheck – Impressum und Datenschutz</title>'
                    '<style>body{font:16px system-ui,sans-serif;max-width:850px;margin:2rem auto;'
                    'padding:0 1rem;line-height:1.6;color:#202d32}h2{margin-top:2rem}</style>'
                    '</head><body><p><a href="/anmelden">Zur Anmeldung</a></p>' +
                    umsetzen(datenschutz.read_text(encoding="utf-8")) + '</body></html>', encoding="utf-8")
    print("geschrieben:", ziel)


if __name__ == "__main__":
    main()
