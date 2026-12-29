#!/usr/bin/env python3
"""Kennungen, Literaturziele und lokale Verweise der aktiven Physikdokumente pruefen."""
from __future__ import annotations

import re
import sys
from collections import Counter
from urllib.parse import unquote
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from literatur import MD, ROOT, read_bib, render


def heading_anchors(text: str) -> set[str]:
    anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+)$", text):
        heading = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        anchors.add(heading)
    return anchors


AUSSCHLUSSLISTE = "docs/veroeffentlichung-ausschluss.txt"
VERWEIS = re.compile(r"\]\(([^)\s]+)\)|\bhref=\"([^\"]+)\"")
GEPRUEFTE_ENDUNGEN = {".md", ".html", ".txt", ".json", ".py", ".js", ".cff", ".yml", ".yaml"}


def ausschluss(root) -> list[str]:
    """Pfade (relativ zur Wurzel), die nicht veröffentlicht werden; Ordner enden auf „/“."""
    datei = root / AUSSCHLUSSLISTE
    if not datei.exists():
        return []
    return [z.strip() for z in datei.read_text(encoding="utf-8").splitlines() if z.strip() and not z.startswith("#")]


def _ausgeschlossen(rel: str, liste) -> bool:
    return any(rel.startswith(e) if e.endswith("/") else rel == e for e in liste)


def ausschlussverstoesse(root) -> list[str]:
    """Verweise aus veröffentlichten Dateien auf nicht veröffentlichte (Ausschlussliste); git-ignorierte Pfade und
    legacy/ zählen nicht als veröffentlicht."""
    import subprocess
    liste = ausschluss(root)
    if not liste:
        return []
    try:
        dateien = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "--others", "--exclude-standard"],
                                 capture_output=True, text=True, check=True).stdout.splitlines()
    except (OSError, subprocess.CalledProcessError):
        dateien = [str(p.relative_to(root)) for p in root.rglob("*") if p.is_file() and ".git" not in p.parts]
    befunde = []
    for rel in sorted(dateien):
        pfad = root / rel
        if (_ausgeschlossen(rel, liste) or rel.startswith("legacy/") or pfad.suffix not in GEPRUEFTE_ENDUNGEN
                or not pfad.is_file()):
            continue
        try:
            text = pfad.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for treffer in VERWEIS.finditer(text):
            ziel = unquote(treffer[1] or treffer[2]).partition("#")[0]
            if not ziel or re.match(r"[a-z]+:", ziel) or ziel.startswith("/"):
                continue
            try:
                ziel_rel = (pfad.parent / ziel).resolve().relative_to(root.resolve()).as_posix()
            except ValueError:
                continue
            if _ausgeschlossen(ziel_rel, liste) or _ausgeschlossen(ziel_rel + "/", liste):
                befunde.append(f"{rel}: Verweis auf nicht veröffentlichte Datei {ziel_rel}")
    return sorted(set(befunde))


def main() -> None:
    problems = []
    entries = read_bib()
    keys = {entry["key"] for entry in entries}
    if MD.read_text() != render(entries):
        problems.append("APA-Ansicht ist nicht mit BibTeX synchron")

    # Die 54 Einzelkennungen stehen seit der PALM-Neuplanung in der archivierten Liste.
    master = ROOT / "legacy/planung-eigener-kern/vor-palm-prioritaet/ausbauliste-physik.md"
    matrix = ROOT / "docs/literatur/zuordnung-bausteine.md"
    id_pattern = r"(?m)^\| ((?:LU|[QAGKLVSBMN])\d+)\s*\|"
    assigned = re.findall(id_pattern, matrix.read_text())
    if any(count != 1 for count in Counter(assigned).values()):
        problems.append("Doppelte Kennung in der Bausteinzuordnung")
    if not master.is_file():                # legacy/ fehlt in der öffentlichen Kopie (Ausschlussliste)
        print(f"Hinweis: {master.relative_to(ROOT)} fehlt; Abgleich der Einzelkennungen übersprungen.")
        expected = set(assigned)
    else:
        expected = set(re.findall(r"(?m)^\| ((?:LU|[AGKLVSBMN])\d+)\s", master.read_text()))
        expected |= set(re.findall(r"\bQ[1-5]\b", master.read_text()))
    if set(assigned) != expected:
        problems.append(f"Kennungsdifferenz: fehlt={sorted(expected-set(assigned))}, extra={sorted(set(assigned)-expected)}")

    # Der DOCX-Inhalt liefert einen unabhaengigen Vollstaendigkeitsvergleich.
    docx_files = list((ROOT / "docs").glob("*.docx"))
    for docx in docx_files:
        ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
        with ZipFile(docx) as archive:
            tree = ET.fromstring(archive.read("word/document.xml"))
        original_ids = set()
        for row in tree.findall(".//w:tr", ns):
            cell = row.find("w:tc", ns)
            if cell is not None:
                text = "".join(t.text or "" for t in cell.findall(".//w:t", ns))
                match = re.match(r"((?:LU|[AGKLVSBMN])\d+)\s", text)
                if match:
                    original_ids.add(match[1])
        if original_ids and original_ids != expected - {f"Q{i}" for i in range(1, 6)}:
            problems.append(f"DOCX-Kennungen weichen ab: {docx.name}")

    # legacy/ (auch legacy/planung-eigener-kern) ist eingefroren; seine relativen Links gelten am alten Ort.
    files = list((ROOT / "docs").rglob("*.md"))
    files += list((ROOT / "spec").rglob("*.md"))
    zentral = ["AGENTS.md", "ARCHITECTURE.md", "SCIENCE.md", "STATE.md", "DECISIONS.md", "CLAUDE.md"]   # AGENTS.md
    liste = ausschluss(ROOT)                  # in der öffentlichen Kopie fehlen ausgeschlossene Dateien (CLAUDE.md)
    problems += [f"zentrale Datei fehlt: {p}" for p in zentral
                 if not (ROOT / p).exists() and not _ausgeschlossen(p, liste)]
    files += [ROOT / p for p in zentral + ["README.md", "CHANGELOG.md", "core/README.md", "web/README.md",
                                           "validation/README.md", "install/README.md"] if (ROOT / p).exists()]
    # nicht veröffentlichte Dateien (Ausschlussliste) prüft niemand außer ihren Lesern
    files = [f for f in files if not _ausgeschlossen(f.relative_to(ROOT).as_posix(), liste)]
    checked = 0
    for path in files:
        text = path.read_text()
        for target in re.findall(r"\]\(([^)]+)\)", text):
            if re.match(r"[a-z]+:", target):
                continue
            location, _, anchor = unquote(target).partition("#")
            destination = (path.parent / location).resolve() if location else path
            if not destination.exists():
                problems.append(f"{path.relative_to(ROOT)}: fehlendes Ziel {target}")
            elif anchor and destination.suffix == ".md":
                if anchor not in heading_anchors(destination.read_text()):
                    problems.append(f"{path.relative_to(ROOT)}: fehlender Anker {target}")
            checked += 1
        # Literaturverweise muessen auf die generierten, eindeutigen Kennungen zeigen.
        for key in re.findall(r"literatur\.md#([^\s)]+)", text):
            if key not in keys and key not in heading_anchors(MD.read_text()):
                problems.append(f"{path.relative_to(ROOT)}: unbekannte Literaturkennung {key}")
        if any(line.rstrip() != line for line in text.splitlines()):
            problems.append(f"{path.relative_to(ROOT)}: Leerzeichen am Zeilenende")

    problems += ausschlussverstoesse(ROOT)
    # Aktualität von Hilfe und Dokumentation gegen die Altlastenliste (scripts/pruefe_aktualitaet.py, Stufe 1)
    sys.path.insert(0, str(ROOT / "scripts"))
    import pruefe_aktualitaet
    problems += pruefe_aktualitaet.pruefen(ROOT)

    if problems:
        raise SystemExit("\n".join(problems))
    print(f"Dokumentation: {len(expected)} eindeutige Kennungen, {len(keys)} Literaturangaben, {checked} lokale Verweise geprüft.")


if __name__ == "__main__":
    main()
