#!/usr/bin/env python3
"""Kennungen, Literaturziele und lokale Verweise der aktiven Physikdokumente pruefen."""
from __future__ import annotations

import re
from collections import Counter
from urllib.parse import unquote

from literatur import MD, ROOT, read_bib, render


def heading_anchors(text: str) -> set[str]:
    anchors = set(re.findall(r'<a\s+id="([^"]+)"', text))
    for heading in re.findall(r"(?m)^#{1,6}\s+(.+)$", text):
        heading = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        anchors.add(heading)
    return anchors


def main() -> None:
    problems = []
    entries = read_bib()
    keys = {entry["key"] for entry in entries}
    if MD.read_text() != render(entries):
        problems.append("APA-Ansicht ist nicht mit BibTeX synchron")

    matrix = ROOT / "docs/literatur/zuordnung-bausteine.md"
    id_pattern = r"(?m)^\| ((?:LU|[QAGKLVSBMN])\d+)\s*\|"
    assigned = re.findall(id_pattern, matrix.read_text())
    if not assigned:
        problems.append("Keine Kennungen in der Bausteinzuordnung")
    if any(count != 1 for count in Counter(assigned).values()):
        problems.append("Doppelte Kennung in der Bausteinzuordnung")

    files = list((ROOT / "docs").rglob("*.md"))
    files += list((ROOT / "spec").rglob("*.md"))
    zentral = ["AGENTS.md", "ARCHITECTURE.md", "SCIENCE.md", "STATE.md", "DECISIONS.md"]   # AGENTS.md
    problems += [f"zentrale Datei fehlt: {p}" for p in zentral if not (ROOT / p).exists()]
    files += [ROOT / p for p in zentral + ["README.md", "CHANGELOG.md", "core/README.md", "web/README.md",
                                           "validation/README.md", "install/README.md"] if (ROOT / p).exists()]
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

    if problems:
        raise SystemExit("\n".join(problems))
    print(f"Dokumentation: {len(assigned)} eindeutige Kennungen, {len(keys)} Literaturangaben, {checked} lokale Verweise geprüft.")


if __name__ == "__main__":
    main()
