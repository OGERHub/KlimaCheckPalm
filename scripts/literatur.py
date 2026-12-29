#!/usr/bin/env python3
"""Die APA-Ansicht aus der braced-field-BibTeX-Bibliothek erzeugen/pruefen."""
from __future__ import annotations

import argparse
import re
import unicodedata
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
BIB = ROOT / "docs/literatur/literatur.bib"
MD = ROOT / "docs/literatur/literatur.md"


def read_bib(path: Path = BIB) -> list[dict[str, str]]:
    text = path.read_text()
    starts = list(re.finditer(r"(?m)^@(\w+)\{([^,]+),", text))
    entries = []
    for index, start in enumerate(starts):
        body = text[start.end():starts[index + 1].start() if index + 1 < len(starts) else len(text)]
        entry = {"type": start[1].lower(), "key": start[2]}
        pos = 0
        while match := re.search(r"\b(\w+)\s*=\s*\{", body[pos:]):
            name = match[1].lower()
            begin = pos + match.end()
            depth, end = 1, begin
            while end < len(body) and depth:
                char = body[end]
                if char == "\\":
                    end += 2
                    continue
                depth += (char == "{") - (char == "}")
                end += 1
            if depth:
                raise ValueError(f"Offene Klammer: {entry['key']}.{name}")
            entry[name] = body[begin:end - 1]
            pos = end
        entries.append(entry)
    keys = [entry["key"] for entry in entries]
    if len(keys) != len(set(keys)):
        raise ValueError("Doppelte BibTeX-Kennung")
    return entries


def plain(value: str) -> str:
    value = re.sub(r"\\url\{([^}]+)\}", r"\1", value)
    accents = {'"': '\u0308', "'": '\u0301', '`': '\u0300', '^': '\u0302', '~': '\u0303', 'v': '\u030c', '.': '\u0307'}
    pattern = r"\\([\"'`^~v.])\s*\{?([A-Za-z])\}?"
    value = re.sub(pattern, lambda m: unicodedata.normalize("NFC", m[2] + accents[m[1]]), value)
    value = value.replace(r"\ss", "ß").replace(r"\l", "ł").replace(r"\&", "&").replace(r"\_", "_")
    return value.replace("{", "").replace("}", "").replace("---", "—").replace("--", "–")


def authors(value: str) -> str:
    names = []
    for item in re.split(r"\s+and\s+", value):
        item = item.strip()
        if item == "others":
            names.append("et al.")
        elif item.startswith("{"):
            names.append(plain(item))
        elif "," in item:
            family, given = item.split(",", 1)
            given = plain(given)
            initials = " ".join(
                ("-" if "-" in word else " ").join(part[0] + "." for part in re.findall(r"[^\W\d_]+", word))
                for word in given.split()
            )
            names.append(f"{plain(family)}, {initials}")
        else:
            names.append(plain(item))
    if len(names) > 20:
        return ", ".join(names[:19]) + ", … " + names[-1]
    if names and names[-1] == "et al.":
        return ", ".join(names[:-1]) + ", et al."
    if len(names) > 1:
        return ", ".join(names[:-1]) + ", & " + names[-1]
    return names[0] if names else "Urheber ZU PRÜFEN"


def apa(entry: dict[str, str], *, mit_pruefvermerken: bool = True) -> str:
    e = {key: plain(value) for key, value in entry.items()}
    lead = f"{authors(entry.get('author', entry.get('editor', '')))} ({e.get('year', 'o. J.')}). "
    kind, title = e["type"], e.get("title", "Titel ZU PRÜFEN")
    pages = e.get("pages", "")
    if kind == "article":
        periodical = e.get("journal", "Zeitschrift ZU PRÜFEN")
        volume = ", " + e["volume"] if e.get("volume") else ""
        issue = f"({e['number']})" if e.get("number") else ""
        result = lead + f"{title}. *{periodical}{volume}*{issue}"
        if pages.isdigit() and len(pages) >= 6:
            pages = "Artikel " + pages
        result += f", {pages}." if pages else "."
    elif kind in {"inproceedings", "incollection"}:
        editors = []
        for editor in re.split(r"\s+and\s+", entry.get("editor", "")):
            if not editor:
                continue
            name = authors(editor)
            if "," in name:
                family, initials = name.split(",", 1)
                name = initials.strip() + " " + family
            editors.append(name)
        editor_text = " & ".join(editors) + " (Hrsg.), " if editors else ""
        result = lead + f"{title}. In {editor_text}*{e.get('booktitle', 'Sammelwerk ZU PRÜFEN')}*"
        if pages:
            result += f" (S. {pages})"
        result += "."
        if e.get("publisher"):
            result += f" {e['publisher']}."
    else:
        result = lead + f"*{title}*"
        if e.get("edition"):
            result += f" ({e['edition'].rstrip('.')}. Aufl.)"
        if e.get("series"):
            result += f" ({e['series']})"
        if kind == "techreport" and e.get("number") and e["number"] not in title:
            result += f" ({e['number']})"
        if kind == "phdthesis":
            result += f" [Dissertation, {e.get('school', 'Hochschule ZU PRÜFEN')}]"
        elif e.get("howpublished") and not e["howpublished"].startswith("http"):
            result += f" [{e['howpublished']}]"
        result += "."
        publisher = e.get("publisher", e.get("institution", ""))
        if publisher:
            result += f" {publisher}."
    if e.get("doi"):
        result += " https://doi.org/" + quote(e["doi"], safe="/().;:-_")
    elif e.get("url"):
        result += " " + e["url"]
    elif e.get("howpublished", "").startswith("http"):
        result += " " + e["howpublished"]
    if e.get("isbn"):
        result += f" ISBN {e['isbn']}."
    if mit_pruefvermerken and e.get("note"):
        note = e["note"].replace("ZU PRUEFEN", "**ZU PRÜFEN**")
        result += f" — {note}"
    return result


def render(entries: list[dict[str, str]]) -> str:
    lines = ["# Literatur (APA 7)", "", "Stand: 10.11.2026. Quelle ist `literatur.bib`; diese Ansicht wird mit",
             "`python3 scripts/literatur.py --write` erzeugt. Jede Kennung hat einen", "direkt verlinkbaren Eintrag. Bibliografische Prüfung, Codeprüfung und",
             "Modellvalidierung sind unterschiedliche Nachweise. **ZU PRÜFEN** bezeichnet", "den ausdrücklich genannten offenen Punkt, keine generell fehlende Methode.", "",
             "Siehe [Bausteinzuordnung](zuordnung-bausteine.md),", "[Modellübersicht](mikroklimamodelle.md) und", "Modell- und Implementierungsziel (`legacy/planung-eigener-kern/palm-prioritaet/modell-und-implementierungsziel.md`, nur im privaten Repository).", ""]
    for e in sorted(entries, key=lambda x: (plain(x.get("author", "")).casefold(), x.get("year", ""), x["key"])):
        lines += [f'<a id="{e["key"]}"></a>', "", f'**`{e["key"]}`**', "", apa(e), ""]
    lines += ["## Verbleibende Prüfvermerke", "", "Diese Liste wird aus den Einträgen erzeugt; sie behauptet keine Nichtverfügbarkeit", "von Code, Daten oder Verfahren.", ""]
    for e in entries:
        if re.search(r"ZU PRUEFEN|sekundaer|nicht eingesehen", e.get("note", ""), re.I):
            lines.append(f'- [`{e["key"]}`](#{e["key"]}): {plain(e.get("note", ""))}')
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="APA-Datei neu schreiben")
    args = parser.parse_args()
    entries = read_bib()
    expected = render(entries)
    if args.write:
        MD.write_text(expected)
    elif MD.read_text() != expected:
        raise SystemExit("APA-Datei weicht von BibTeX ab; --write ausführen.")
    print(f"Literatur: {len(entries)} eindeutige Einträge; APA/BibTeX synchron.")


if __name__ == "__main__":
    main()
