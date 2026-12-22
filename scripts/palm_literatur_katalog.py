#!/usr/bin/env python3
"""PALM-Metadaten recherchieren; ausschließlich die zwei Katalogdateien schreiben.

Keine Volltexte, Anmeldung, Umgebungszugangsdaten oder Umgehung gesperrter Quellen.
--abfragen sammelt Kandidaten, keine ungeprüften Literaturübernahmen. Der geprüfte
Datenstand und das Abrufprotokoll stehen als JSON im Markdown-Bericht.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import hashlib
from html import unescape
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import sys
import time
import unittest
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urljoin, urlsplit
from urllib.request import Request, urlopen

sys.dont_write_bytecode = True
from literatur import read_bib  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MD = ROOT / "docs/intern/palm-literatur-2016-2026.md"
BIB = ROOT / "docs/intern/palm-literatur-2016-2026.bib"
START, END = "2016-01-01", "2026-12-22"
TERMS = ("PALM", "PALM-4U", "PALM model system",
         "Parallelized Large-Eddy Simulation Model")
CROSSREF = "https://api.crossref.org/works"
OPENALEX = "https://api.openalex.org/works"
OFFICIAL = ("https://www.meteo.uni-hannover.de/en/research/"
            "boundary-layer-meteorology/translate-to-english-publikationen")
VOLUMES = "https://gmd.copernicus.org/articles/volumes.html"
SPECIAL = "https://gmd.copernicus.org/articles/special_issue999.html"
BEGIN = "<!-- PALM-KATALOG-DATEN:BEGIN -->"
FINISH = "<!-- PALM-KATALOG-DATEN:END -->"
LABELS = dict(zip("ABCDEFGHIJKL", (
    "Vorlauf/Initialisierung/Einschwingen", "Boden/LSM", "Gebäude/USM",
    "Strahlung/RTM/MRT", "BIO/UTCI", "Vegetation/PCM", "Einströmrand/Nesting",
    "Validierung Stadt", "Sensitivität/Ensemble/Gitter", "Bildung/Partizipation",
    "Modellbeschreibung/Systempapier", "sonstiges")))
RULES = {
    "A": r"spin.?up|initiali[sz]|equilibrat|precursor|einschwing|vorlauf",
    "B": r"soil|land[– –-]surface|\blsm\b|boden",
    "C": r"building|urban surface|urban canopy model|\busm\b|slurb",
    "D": r"radiati|\brtm\b|\bmrt\b|mean radiant",
    "E": r"thermal comfort|thermal stress|heat stress|biometeor|\butci\b",
    "F": r"vegetation|\btree|\bforest|plant canopy|\bpcm\b",
    "G": r"nest|inflow|boundary conditions|dynamical driver|mesoscale|wrf.driven|forcing data",
    "H": r"(?=.*(?:urban|city|cities|prague|berlin|vienna|stuttgart))"
         r"(?=.*(?:validat|evaluat|wind.tunnel))",
    "I": r"sensitiv|ensemble|\bgrid|resolution|gitter",
    "J": r"educat|participat|co.creat|citizen|societal engagement|bildung",
    "K": r"overview|model description|system paper|model development|implementation",
}


def doi_normalize(value: str) -> str:
    return re.sub(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", "", value.strip(),
                  flags=re.I).lower()


def abgleich(record: dict) -> str:
    """Abgleichschlüssel eines Katalogwerks: normalisierte DOI, ohne DOI die Original-URL (wie deduplicate). Werke
    ohne DOI teilen so keinen gemeinsamen Schlüssel "" (Projektleiter 22.12.2026, D4)."""
    return doi_normalize(record.get("doi", "")) or "url:" + record["url"]


def classify(title: str, subjects: list[str] | None = None) -> str:
    """Nur Titel und ausdrücklich übergebene DOI-Schlagworte, keine Abstracts."""
    text = " ".join([title, *(subjects or [])]).lower()
    return ", ".join(k for k, pattern in RULES.items() if re.search(pattern, text)) or "L"


def deduplicate(records: list[dict]) -> list[dict]:
    result = {}
    for record in records:
        key = doi_normalize(record.get("doi", "")) or record["url"]
        if key in result:
            if result[key]["title"] != record["title"]:
                raise ValueError(f"Widersprüchliche Titel zur Kennung {key}")
            result[key]["sources"] = sorted(set(result[key].get("sources", [])) |
                                            set(record.get("sources", [])))
        else:
            result[key] = dict(record)
    return sorted(result.values(), key=lambda r: (r["year"], r["author"], r["title"]))


def check_records(records: list[dict]) -> None:
    for r in records:
        for field in ("author", "title", "journal", "year", "url", "checked", "source"):
            if not r.get(field):
                raise ValueError(f"Pflichtfeld {field} fehlt: {r.get('title')}")
        if not 2016 <= int(r["year"]) <= 2026:
            raise ValueError(f"Jahr außerhalb des Auftrags: {r['title']}")
        if "et al." in r["author"] or " and others" in r["author"]:
            raise ValueError(f"Unvollständige Autorenliste: {r['title']}")
        if r.get("type", "article") == "inproceedings" and not r.get("doi"):
            raise ValueError("Konferenzbeitrag ohne DOI")
        if not r.get("model_evidence"):
            raise ValueError(f"PALM-Bezug unbelegt: {r['title']}")


def escape_bib(value: object) -> str:
    # Kontrollierte Escapes: Nutzlast kann keine zusätzlichen BibTeX-Felder öffnen.
    replacements = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}",
                    "&": r"\&", "%": r"\%", "_": r"\_", "#": r"\#", "$": r"\$"}
    return "".join(replacements.get(char, char) for char in str(value))


def match_existing(records: list[dict], entries: list[dict]) -> dict[str, str]:
    result = {doi_normalize(e["doi"]): e["key"] for e in entries if e.get("doi")}
    for r in records:
        doi = abgleich(r)
        if doi in result:
            continue
        by_url = [e["key"] for e in entries if e.get("url") == r["url"]]
        if len(by_url) > 1:
            raise ValueError(f"Mehrdeutige vorhandene Original-URL: {r['url']}")
        if by_url:
            result[doi] = by_url[0]
    return result


def bibtex(records: list[dict], existing: dict[str, str]) -> str:
    lines = ["% PALM-Arbeitskatalog; keine Übernahme nach literatur.bib.",
             "% Nur bibliografische Metadaten geprüft; keine Volltexte gelesen.", ""]
    for index, r in enumerate(records, 1):
        key = existing.get(abgleich(r), f"palmkatalog{r['year']}_{index:03}")
        lines.append(f"@{r.get('type', 'article')}{{{key},")
        fields = {k: r[k] for k in ("author", "title", "year", "volume", "pages", "doi", "url") if r.get(k)}
        fields["booktitle" if r.get("type") == "inproceedings" else "journal"] = r["journal"]
        if r.get("issue"):
            fields["number"] = r["issue"]
        if r.get("article_number"):
            fields["eid"] = r["article_number"]
        fields["note"] = (f"Bibliografische Metadaten am Original geprüft: {r['source']}; "
                          f"Abruf {r['checked']}. Keine Volltextlektüre. Grobe Einordnung nur aus "
                          f"Titel (und gegebenenfalls DOI-Schlagworten): {classify(r['title'], r.get('subjects'))}. "
                          f"In literatur.bib: {existing.get(abgleich(r), 'nein')}.")
        # DOI/URL-Felder bleiben maschinenlesbar; Klammern/Zeilenwechsel sind dort unzulässig.
        for k, v in fields.items():
            if k in ("doi", "url"):
                if any(c in str(v) for c in "{}\n\r"):
                    raise ValueError(f"Ungültiges {k}-Feld")
                lines.append(f"  {k} = {{{v}}},")
            else:
                lines.append(f"  {k} = {{{escape_bib(v)}}},")
        lines += ["}", ""]
    return "\n".join(lines)


def cell(value: object) -> str:
    return str(value).replace("|", "&#124;").replace("\n", " ")


def render(snapshot: dict) -> tuple[str, str]:
    records = deduplicate(snapshot["records"])
    check_records(records)
    existing = match_existing(records, read_bib())
    counts = Counter(k.strip() for r in records for k in classify(r["title"], r.get("subjects")).split(","))
    years = Counter(r["year"] for r in records)
    excluded = Counter(r["reason"] for r in snapshot.get("excluded", []))
    lines = ["# PALM-Literatur 2016–2026 – bibliografischer Arbeitskatalog", "",
             f"Recherche/Abruf: {snapshot['date']}. Zeitraum: {START} bis {END} einschließlich. "
             f"Geprüfter Repository-Stand: `{snapshot['commit']}` plus die fünf Dateien dieses Auftrags.", "",
             "**Teilstand; der Auftrag eines Katalogs aller Veröffentlichungen ist nicht erfüllt.** "
             "Die Zitationssuche über Crossref/OpenAlex konnte nicht durchgeführt werden. "
             "Die erreichbaren Quellen und Originalprüfungen liefern einen nutzbaren, aber "
             "nicht vollständigen Suchanker. Nullzählungen sind keine Aussage, dass es in einem "
             "Jahr oder Themenfeld keine Veröffentlichungen gibt.", "", "## Methode und Grenzen", "",
             "Gesucht ist ausschließlich das Hannoveraner LES-Modellsystem PALM einschließlich "
             "PALM-4U, PALM-meteo, palm_csd, INIFOR und seiner Module. Zulässige Arten sind "
             "Zeitschriftenartikel, Konferenzbeiträge mit DOI, Dissertationen, Berichte und "
             "Preprints ohne bekannte Endfassung. Software-/Datensätze, Poster und Vortragsfolien "
             "zählen nicht als eigenständige Veröffentlichungen dieses Katalogs.", "",
             "Suchbegriffe: " + "; ".join(f"„{term}“" for term in TERMS) + ". "
             "Ergänzend wurden die Begriffe PALM-meteo, palm_csd, INIFOR sowie Jahreszahlen "
             "und Dissertation/doctoral thesis verwendet. Web-Suchauszüge dienten nur zum Finden "
             "von Originalseiten; aus ihnen wurde kein Katalogeintrag übernommen.", "",
             "Geprüft wurden bibliografische Kopf-/Zitierangaben der Verlagsseiten und "
             "Verlagslisten. Keine PDFs, Volltext-XMLs oder Artikelabschnitte wurden zur "
             "inhaltlichen Auswertung gelesen. Metadaten können auf einer HTML-Artikelseite "
             "stehen, die auch einen Volltext enthält; verwendet wurden nur Kopf und Zitierblock. "
             "Keine Paywall, kein Captcha und kein Bot-Schutz wurden umgangen.", "",
             "Alle Autoren stehen in Tabelle und BibTeX. Band, Heft und Seiten/Artikelnummer "
             "stehen gemeinsam in der Zeitschriftsspalte. Fehlende Angaben werden nicht "
             "ergänzt oder geschätzt. Jahr ist das bibliografische Jahr der geprüften Endfassung; "
             "ein früheres Onlinejahr bleibt bei der Prüfung der zeitlichen Zulässigkeit relevant. "
             "Unterschiedliche Online-/Heftjahre werden, soweit geprüft, vermerkt. "
             "DOI-Dubletten werden ohne Beachtung von Großschreibung/Resolverpräfix vereinigt; "
             "ohne DOI dient die Original-URL als Kennung. Gleiche Titel mit verschiedener DOI "
             "werden nicht automatisch als identisches Werk behandelt. Preprint-/Endfassungsbeziehungen "
             "müssen am Original oder im DOI-Relationsfeld belegt sein; ungeprüfte "
             "Versionsbeziehungen werden nicht als bereinigte Dubletten gezählt.", "",
             "Die angeforderte bibliografische Prüfung des Systempapiers von 2015 **am "
             "DOI-Datensatz** ist offen; geprüft wurde stattdessen nur die Verlagsseite. "
             "Es dient als Suchanker und gehört nicht in den Zeitraum:", "",
             snapshot["seed_2015"], "", "## Quellen und Abrufprotokoll", "",
             "Trefferzahlen bezeichnen die tatsächlich eingesehenen Listen-/Datensätze, "
             "keine geschätzten Suchmaschinen-Gesamttreffer. Quellen überschneiden sich; "
             "ihre Zahlen dürfen nicht zum Katalogumfang addiert werden.", "",
             "| Quelle | Abrufdatum | Eingesehene Treffer | Befund |", "| --- | --- | ---: | --- |"]
    for s in snapshot["sources"]:
        hits = s.get("hits")
        lines.append(f"| [{cell(s['name'])}]({s['url']}) | {s['date']} | "
                     f"{hits if hits is not None else 'nicht ermittelbar'} | {cell(s['status'])} |")
    if snapshot.get("harvests"):
        harvest = snapshot["harvests"][-1]
        lines += ["", f"Letzter Skript-Abrufversuch: **{harvest['date']}**, API-Seitenlimit "
                  f"{harvest['page_limit']}. Gespeicherte neue Kandidaten: "
                  f"{len(harvest['candidates'])}. Fehlgeschlagene oder unterlassene Abfragen "
                  "sind keine Nulltreffer. Genaue Anfrage-URLs und Befunde stehen im "
                  "eingebetteten Abrufprotokoll.", "",
                  "| Skript-Abfrage | Abrufbefund |", "| --- | --- |"]
        lines += [f"| {cell(q['source'])} | {cell(q['status'])} |" for q in harvest["queries"]]
    lines += ["", "### Einordnung", "",
              "**Grobe Einordnung ausschließlich aus dem geprüften Titel; keine inhaltliche "
              "Bewertung.** DOI-Schlagworte waren in diesem Abruf nicht verfügbar. "
              "Mehrfachkennzeichen sind möglich. Begriffe wie ‚evaluation‘ oder ‚validation‘ "
              "im Titel sind keine eigene Validierungsfeststellung. Ein Modul erhält K nur, "
              "wenn der Titel etwa Modellbeschreibung, Entwicklung oder Implementierung nennt. "
              "Eine nicht erkennbare Zuordnung fällt unter L.", ""]
    lines += [f"- {k}: {v}." for k, v in LABELS.items()]
    lines += ["", "## Geprüfte Veröffentlichungen", "",
              "| Jahr | Autoren (vollständig) | Titel | Zeitschrift/Reihe; Band(Heft), Seiten/Artikel | DOI-Link | Kennzeichen | in literatur.bib |",
              "| ---: | --- | --- | --- | --- | --- | --- |"]
    for r in records:
        journal = r["journal"]
        if r.get("volume"):
            journal += "; " + r["volume"]
        if r.get("issue"):
            journal += "(" + r["issue"] + ")"
        if r.get("pages") or r.get("article_number"):
            journal += ", " + r.get("pages", r.get("article_number", ""))
        doi = r.get("doi", "")
        link = f"[{doi}](https://doi.org/{doi})" if doi else "ohne DOI"
        lines.append("| " + " | ".join(map(cell, [r["year"], r["author"].replace(" and ", "; "),
                     f"[{r['title']}]({r['url']})", journal, link,
                     classify(r["title"], r.get("subjects")), existing.get(abgleich(r), "nein")])) + " |")
    lines += ["", "## Zählung und Kurzbericht", "",
              f"Bibliografisch geprüfte, eindeutige Einträge: **{len(records)}**. "
              f"In literatur.bib per DOI oder identischer Original-URL bereits vorhanden: **{sum(abgleich(r) in existing for r in records)}**. "
              "Diese Markierung ist ein Bestandsabgleich, keine Übernahmefreigabe.", "",
              "| Jahr | Einträge |", "| ---: | ---: |"]
    lines += [f"| {y} | {years[y]} |" for y in range(2016, 2027)]
    lines += ["", "| Kennzeichen | Einträge (Mehrfachzählung) |", "| --- | ---: |"]
    lines += [f"| {k} – {v} | {counts[k]} |" for k, v in LABELS.items()]
    lines += ["", f"Dokumentierte Einzelausschlüsse: **{sum(excluded.values())}**. "
              "Sie beziehen sich nur auf die nachstehend benannten, tatsächlich geprüften "
              "Ausschlüsse. Weitere nicht geprüfte Suchtreffer sind keine gezählten Ausschlüsse.", ""]
    for r in snapshot.get("excluded", []):
        lines.append(f"- {r['reason']}: [{r['title']}]({r['url']}); Abruf {r['date']}.")
    lines += ["", snapshot["limitations"], "", "## Reproduktion", "",
              "`python3 -B scripts/palm_literatur_katalog.py --pruefen` prüft den eingebetteten "
              "Datenstand, Dubletten, Pflichtfelder und beide Ausgaben. `--selbsttest` führt "
              "die eingebauten Tests ohne Netz und ohne Schreiben aus. `--rendern` erzeugt "
              "ausschließlich diesen Bericht und die gleichnamige Arbeits-BibTeX erneut. "
              "`--abfragen` fragt die öffentlichen Metadatenquellen ab und speichert Kandidaten "
              "und das genaue Abfrageprotokoll hier; es übernimmt keine Kandidaten ungeprüft "
              "in die Tabelle. `--seitenlimit 0` durchläuft die Cursorlisten vollständig; "
              "der Standard 1 ist ausdrücklich eine begrenzte Suchprobe und wird protokolliert. "
              "Nach einer verweigerten oder fehlgeschlagenen Anfrage wird derselbe Host "
              "im betreffenden Lauf nicht erneut angesprochen. Es werden weder Anmeldedaten "
              "gesucht noch alternative Zugangswege versucht.", "",
              "**STOPP nach diesem Arbeitsbericht. Keine Übernahme nach literatur.bib ohne "
              "Freigabe des Projektleiters.**", "", "## Reproduzierbarer Datenstand", "",
              "Metadaten und Abrufbefunde, keine Volltexte. Die Eintragsquellen und Abrufdaten "
              "stehen zusätzlich in jeder BibTeX-Notiz.", "", BEGIN, "```json",
              json.dumps(snapshot, ensure_ascii=False, indent=2), "```", FINISH, ""]
    return "\n".join(lines), bibtex(records, existing)


def load_snapshot() -> dict:
    text = MD.read_text(encoding="utf-8")
    block = text.split(BEGIN, 1)[1].split(FINISH, 1)[0].strip()
    return json.loads(block.removeprefix("```json").removesuffix("```").strip())


class Links(HTMLParser):
    """Nur Linkziele/-titel von Publikationslisten; kein Artikeltext."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self.href = ""
        self.label: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.href = dict(attrs).get("href", "")
            self.label = []

    def handle_data(self, data):
        if self.href:
            self.label.append(data)

    def handle_endtag(self, tag):
        if tag == "a" and self.href:
            self.links.append((self.href, " ".join(self.label).strip()))
            self.href = ""


class Reader:
    def __init__(self):
        self.blocked: set[str] = set()
        self.log: list[dict] = []

    def get(self, url: str, source: str) -> str | None:
        host = urlsplit(url).hostname or ""
        row = {"source": source, "url": url, "date": date.today().isoformat()}
        self.log.append(row)
        if host in self.blocked:
            row["status"] = "nicht versucht; Host nach Fehler dieses Laufs gesperrt"
            return None
        try:
            request = Request(url, headers={"User-Agent": "KlimaCheck-PALM-Bibliografie/1.0"})
            with urlopen(request, timeout=30) as response:
                if response.headers.get_content_type() not in ("application/json", "text/html", "text/plain"):
                    raise ValueError("Kein Metadatenformat; kein Download")
                data = response.read(30_000_001)
                if len(data) > 30_000_000:
                    raise ValueError("Metadatenantwort überschreitet 30 MB")
            text = data.decode("utf-8")
            if re.search(r"<title>[^<]*(?:captcha|access denied|just a moment)", text, re.I):
                raise ValueError("Zugriffsschutz; Abbruch")
            row.update(status="abgerufen", sha256=hashlib.sha256(data).hexdigest())
            time.sleep(0.2)
            return text
        except (HTTPError, URLError, TimeoutError, ValueError, OSError) as exc:
            self.blocked.add(host)
            row["status"] = f"fehlgeschlagen: {type(exc).__name__}: {exc}"
            return None

    def pages(self, endpoint: str, params: dict, source: str, limit: int) -> list[dict]:
        rows, cursor, seen = [], "*", set()
        while cursor and cursor not in seen:
            seen.add(cursor)
            body = self.get(endpoint + "?" + urlencode({**params, "cursor": cursor}), source)
            if body is None:
                break
            try:
                data = json.loads(body)
            except json.JSONDecodeError:
                self.blocked.add(urlsplit(endpoint).hostname or "")
                self.log[-1]["status"] = "keine JSON-Metadaten; Host für diesen Lauf gesperrt"
                break
            if endpoint == CROSSREF:
                payload = data["message"]
                batch = payload["items"]
                cursor = payload.get("next-cursor") if batch else None
                total = payload["total-results"]
            else:
                batch = data["results"]
                cursor = data["meta"].get("next_cursor") if batch else None
                total = data["meta"]["count"]
            rows.extend(batch)
            self.log[-1].update(returned=len(batch), total=total)
            if len(rows) >= total:
                self.log[-1]["complete"] = True
                break
            if limit and len(seen) >= limit:
                self.log[-1]["status"] += "; Seitenlimit erreicht, unvollständig"
                break
        return rows


def harvest(snapshot: dict, limit: int) -> None:
    reader = Reader()
    candidates = []
    crfilter = f"from-pub-date:{START},until-pub-date:{END}"
    oafilter = f"from_publication_date:{START},to_publication_date:{END}"
    crfields = "DOI,title,author,published,published-online,published-print,container-title,volume,issue,page,article-number,type,subject,relation"
    oafields = "id,doi,title,publication_date,type,authorships,biblio,primary_location"
    for term in TERMS:
        for item in reader.pages(CROSSREF, {"query": term, "filter": crfilter,
                                "rows": 1000, "select": crfields}, f"Crossref Suche: {term}", limit):
            candidates.append({"source": "Crossref Suche: " + term, "metadata": item})
        for item in reader.pages(OPENALEX, {"search": term, "filter": oafilter,
                                "per_page": 200, "select": oafields}, f"OpenAlex Suche: {term}", limit):
            candidates.append({"source": "OpenAlex Suche: " + term, "metadata": item})
    seed2020 = next(e for e in read_bib() if e["key"] == "maronga2020")["doi"]
    for doi in (snapshot["seed_2015_doi"], seed2020):
        # IDs werden vom DOI-Filter aufgelöst, niemals geschätzt.
        ids = reader.pages(OPENALEX, {"filter": "doi:https://doi.org/" + doi,
                           "per_page": 200, "select": "id,doi,title"}, "OpenAlex Systempapier " + doi, limit)
        for seed in ids:
            for item in reader.pages(OPENALEX, {"filter": oafilter + ",cites:" + seed["id"],
                                    "per_page": 200, "select": oafields}, "OpenAlex zitiert " + doi, limit):
                candidates.append({"source": "OpenAlex zitiert " + doi, "metadata": item})
    for first, source in ((OFFICIAL, "LUH-Gruppenliste"), (SPECIAL, "GMD-Sonderheft"),
                          (VOLUMES, "GMD-Jahrgänge")):
        queue, seen = [first], set()
        while queue:
            url = queue.pop(0)
            if url in seen:
                continue
            seen.add(url)
            body = reader.get(url, source)
            if body is None:
                continue
            parser = Links()
            parser.feed(body)
            for href, title in parser.links:
                target = urljoin(url, unescape(href))
                if source == "LUH-Gruppenliste" and "/fis-list/page-" in target:
                    queue.append(target)
                if source == "GMD-Jahrgänge" and re.search(r"/articles/\d+/(?:index|issue\d+)\.html", target):
                    match = re.search(r"/articles/(\d+)/", target)
                    if match and 9 <= int(match[1]) <= 19:
                        queue.append(target)
                is_work = bool(re.search(r"/articles/\d+/\d+/\d{4}/", target))
                if source == "LUH-Gruppenliste" and "/publications/" in target and "research.uni-hannover.de" in target:
                    candidates.append({"source": source, "url": target, "title": title})
                elif is_work and (source == "GMD-Sonderheft" or any(t.lower() in title.lower() for t in TERMS)):
                    candidates.append({"source": source, "url": target, "title": title})
    snapshot.setdefault("harvests", []).append({"date": date.today().isoformat(),
        "page_limit": limit, "queries": reader.log, "candidates": candidates,
        "note": "Kandidaten, keine bibliografisch und thematisch geprüften Übernahmen."})


class CatalogTests(unittest.TestCase):
    def test_doi_identity(self):
        self.assertEqual(doi_normalize("HTTPS://DOI.ORG/10.5194/GMD-13-1335-2020"),
                         "10.5194/gmd-13-1335-2020")

    def test_original_titles(self):
        # Unabhängige Titel aus den geprüften Verlagsmetadaten.
        self.assertEqual(classify("Overview of the PALM model system 6.0"), "K")
        self.assertEqual(classify("Radiative Transfer Model 3.0 integrated into the PALM model system 6.0"), "D")
        self.assertEqual(classify("Mesoscale nesting interface of the PALM model system 6.0"), "G")
        self.assertEqual(classify("Sensitivity analysis of the PALM model system 6.0 in the urban environment"), "I")
        self.assertEqual(classify("PALM unrelated term"), "L")

    def test_duplicate_merge(self):
        a = dict(doi="10.5194/gmd-13-1335-2020", title="Original", year=2020, author="A", sources=["GMD"])
        b = {**a, "doi": "https://doi.org/10.5194/GMD-13-1335-2020", "sources": ["LUH"]}
        merged = deduplicate([a, b])
        self.assertEqual(len(merged), 1)
        self.assertEqual(merged[0]["sources"], ["GMD", "LUH"])
        with self.assertRaises(ValueError):
            deduplicate([a, {**b, "title": "Widerspruch"}])

    def test_list_links(self):
        parser = Links()
        parser.feed('<a href="/articles/13/1335/2020/">Overview <b>PALM</b></a>')
        self.assertEqual(parser.links, [("/articles/13/1335/2020/", "Overview  PALM")])

    def test_no_truncated_authors(self):
        with self.assertRaises(ValueError):
            check_records([dict(author="Maronga et al.", title="t", journal="j", year=2020,
                                url="u", checked="2026-12-22", source="s", model_evidence="Titel")])

    def test_existing_without_doi(self):
        record = dict(doi="10.5194/egusphere-egu26-11487",
                      url="https://meetingorganizer.copernicus.org/EGU26/EGU26-11487.html")
        existing = dict(key="loprieno2026egu", url=record["url"])
        self.assertEqual(match_existing([record], [existing])[record["doi"]], "loprieno2026egu")

    def test_werke_ohne_doi_teilen_keinen_schluessel(self):
        """Korrektur 22.12.2026 (D4): zwei Werke ohne DOI, eines per Original-URL in literatur.bib; das andere bleibt
        ohne Treffer und bekommt einen eigenen BibTeX-Schlüssel."""
        a = dict(doi="", url="https://example.org/a", title="A", year=2020, author="A", journal="J", source="s",
                 checked="2026-12-22")
        b = dict(a, url="https://example.org/b", title="B", year=2021, author="B")
        existing = match_existing([a, b], [dict(key="vorhanden2020", url=a["url"]),
                                           dict(key="mitdoi", doi="10.1/x", url="https://example.org/x")])
        self.assertEqual(existing.get(abgleich(a)), "vorhanden2020")
        self.assertNotIn(abgleich(b), existing)
        self.assertNotIn("", existing)
        self.assertNotEqual(abgleich(a), abgleich(b))
        text = bibtex([a, b], existing)
        self.assertIn("@article{vorhanden2020,", text)
        self.assertIn("@article{palmkatalog2021_002,", text)
        self.assertEqual(text.count("@article{vorhanden2020,"), 1)
        self.assertEqual(text.count("In literatur.bib: vorhanden2020."), 1)     # nur beim Werk a
        self.assertEqual(text.count("In literatur.bib: nein."), 1)              # Werk b

    def test_pagination_counts_and_limit(self):
        from unittest.mock import patch
        payloads = [json.dumps({"meta": {"count": 2, "next_cursor": "page2"},
                                "results": [{"id": "first"}]}),
                    json.dumps({"meta": {"count": 2, "next_cursor": None},
                                "results": [{"id": "second"}]})]
        for limit, count in ((0, 2), (1, 1)):
            reader = Reader()
            def fake_get(url, source):
                reader.log.append({"url": url, "status": "abgerufen"})
                return payloads[len(reader.log) - 1]
            with patch.object(reader, "get", side_effect=fake_get):
                rows = reader.pages(OPENALEX, {}, "Test", limit)
            self.assertEqual(len(rows), count)
            self.assertEqual(bool(reader.log[-1].get("complete")), limit == 0)
            if limit:
                self.assertIn("unvollständig", reader.log[-1]["status"])

    def test_denial_blocks_host_without_retry(self):
        from unittest.mock import patch
        reader = Reader()
        with patch(__name__ + ".urlopen", side_effect=HTTPError(CROSSREF, 403, "Forbidden", {}, None)) as get:
            self.assertIsNone(reader.get(CROSSREF, "Test"))
            self.assertIsNone(reader.get(CROSSREF + "?query=PALM", "Test"))
            self.assertEqual(get.call_count, 1)
        self.assertIn("nicht versucht", reader.log[-1]["status"])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    for flag in ("selbsttest", "pruefen", "rendern", "abfragen"):
        group.add_argument("--" + flag, action="store_true")
    parser.add_argument("--seitenlimit", type=int, default=1,
                        help="Cursorseiten je API-Abfrage; 0 vollständig (PALM liefert sehr viele Fremdtreffer)")
    args = parser.parse_args()
    if args.seitenlimit < 0:
        parser.error("--seitenlimit darf nicht negativ sein")
    if args.selbsttest:
        result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CatalogTests))
        raise SystemExit(not result.wasSuccessful())
    snapshot = load_snapshot()
    if args.abfragen:
        harvest(snapshot, args.seitenlimit)
    markdown, bib = render(snapshot)
    if args.pruefen:
        if MD.read_text(encoding="utf-8") != markdown or BIB.read_text(encoding="utf-8") != bib:
            raise SystemExit("Katalogdateien entsprechen nicht dem eingebetteten Datenstand")
        parsed = read_bib(BIB)
        if len(parsed) != len(deduplicate(snapshot["records"])):
            raise SystemExit("BibTeX-Eintragszahl stimmt nicht")
        print(f"Katalog konsistent: {len(parsed)} geprüfte eindeutige Einträge; Teilstand.")
    else:
        # Feste, vor dem Schreiben aufgelöste Ziele: kein beliebiger Ausgabeordner.
        for target in (MD, BIB):
            if target.is_symlink() or target.resolve().parent != ROOT / "docs/intern":
                raise SystemExit("Ausgabeziel außerhalb docs/intern oder symbolischer Link")
        MD.write_text(markdown, encoding="utf-8")
        BIB.write_text(bib, encoding="utf-8")
        print(f"Geschrieben: {MD.relative_to(ROOT)}, {BIB.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
