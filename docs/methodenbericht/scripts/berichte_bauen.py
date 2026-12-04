#!/usr/bin/env python3
"""Beide Methoden-PDFs aus abgeglichenen Quellen bauen oder ihren Quellstand prüfen."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ORDNER = Path(__file__).resolve().parents[1]
PDFS = {
    "Bericht.de.md": "KlimaCheck-0.1.0-Methodenbericht-Entwurf.pdf",
    "Bericht.md": "KlimaCheck-0.1.0-Methods-Report-Draft.pdf",
}
MANIFEST = "PDF-Quellen.json"


def sha256(pfad: Path) -> str:
    return hashlib.sha256(pfad.read_bytes()).hexdigest()


def quellen(ordner: Path) -> dict[str, str]:
    dateien = [ordner / name for name in PDFS]
    dateien += sorted((ordner / "figures").rglob("*.pdf"))
    return {p.relative_to(ordner).as_posix(): sha256(p) for p in dateien}


def uebersetzung_pruefen(ordner: Path) -> None:
    marker = re.findall(r"^<!-- source-sha256: ([0-9a-f]{64}) -->$",
                        (ordner / "Bericht.md").read_text(encoding="utf-8"), re.MULTILINE)
    if marker != [sha256(ordner / "Bericht.de.md")]:
        raise ValueError("Deutsche Redaktion geändert: englische Fassung abgleichen und deren source-sha256 aktualisieren.")


def pruefen(ordner: Path, ziel: Path) -> None:
    uebersetzung_pruefen(ordner)
    stand = json.loads((ziel / MANIFEST).read_text(encoding="utf-8"))
    if stand["quellen"] != quellen(ordner):
        raise ValueError("Die PDF-Quellen haben sich seit dem Bau geändert.")
    if stand["pdfs"] != {name: sha256(ziel / name) for name in PDFS.values()}:
        raise ValueError("Die PDFs stimmen nicht mit dem dokumentierten Bau überein.")


def bauen(ordner: Path, ziel: Path) -> None:
    uebersetzung_pruefen(ordner)
    vorher = quellen(ordner)
    # Ein unveränderlicher Schnappschuss verhindert, dass Pandoc mitten im Bau
    # eine neu gespeicherte Redaktion oder Abbildung einliest.
    with tempfile.TemporaryDirectory(prefix="klimacheck-berichtsbau-") as temp:
        kopie = Path(temp)
        for name in vorher:
            p = kopie / name
            p.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ordner / name, p)
        if quellen(kopie) != vorher:
            raise ValueError("Die Berichtsquellen wurden während der Vorbereitung geändert.")
        for quelle, pdf in PDFS.items():
            subprocess.run(["pandoc", quelle, f"--resource-path={kopie}", "--pdf-engine=xelatex",
                            "-o", str(kopie / pdf)], cwd=kopie, check=True)
        stand = {"quellen": vorher, "pdfs": {name: sha256(kopie / name) for name in PDFS.values()}}
        if quellen(ordner) != vorher:
            raise ValueError("Die Berichtsquellen wurden während des Baus geändert. Vorhandene PDFs bleiben erhalten.")
        ziel.mkdir(parents=True, exist_ok=True)
        # Erst nach zwei erfolgreichen Builds die fertigen PDFs übernehmen.
        for name in PDFS.values():
            with tempfile.NamedTemporaryFile(dir=ziel, prefix=".bericht-", delete=False) as temp_pdf:
                pfad = Path(temp_pdf.name)
            try:
                shutil.copyfile(kopie / name, pfad)
                pfad.replace(ziel / name)
            finally:
                pfad.unlink(missing_ok=True)
        (ziel / MANIFEST).write_text(json.dumps(stand, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ziel", type=Path, default=ORDNER, help="Zielordner für beide PDFs und PDF-Quellen.json")
    parser.add_argument("--check", action="store_true", help="Quellbezug und PDF-Prüfsummen kontrollieren")
    args = parser.parse_args()
    try:
        if args.check:
            pruefen(ORDNER, args.ziel)
        else:
            bauen(ORDNER, args.ziel)
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as e:
        parser.exit(1, f"Berichtsbau: {e}\n")
    print("Berichtsfassungen und PDF-Prüfsummen stimmen überein.")


if __name__ == "__main__":
    main()
