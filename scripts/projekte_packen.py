#!/usr/bin/env python3
"""Veraltete Projekte (_d, creu 29.12.2026) gepackt aus dem System nehmen, im Ernstfall wieder verfügbar.

  PYTHONPATH=core:web python scripts/projekte_packen.py liebig steinmuehle            # nur anzeigen
  PYTHONPATH=core:web python scripts/projekte_packen.py liebig steinmuehle --packen   # packen und prüfen

Je Projekt <KC_DATEN>/projekte/<id>/ ein unkomprimiertes tar <ziel>/<id>.tar (Pfade ab projekte/, Verweise als
Verweise), daneben <id>.tar.sha256 für ``sha256sum --check``. Geprüft wird am Ziel: jede Datei im tar hat dieselbe
SHA-256 wie im Projektordner, und das tar enthält genau dessen Einträge. Danach ein Eintrag in
<ziel>/verzeichnis.json (Projekt, Titel, Kürzel, Dateien, Bytes, SHA-256 des tar, Code-Stand, Zeit). Ein
vorhandenes tar wird nie überschrieben. Ohne --packen nur die Übersicht: Größe, freier Platz am Ziel und Läufe in
KC_JOBS, deren fall.json auf das Projekt verweist (die gehören ins Archiv der alten Läufe).

Gelöscht wird nichts. Den Projektordner entfernt der Projektleiter selbst, erst nach erfolgreicher Prüfung; das
Skript nennt den Befehl. Zurückholen: ``tar -xf <id>.tar -C <KC_DATEN>``.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tarfile
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
for _p in ("core", "web"):
    if str(REPO / _p) not in sys.path:
        sys.path.insert(0, str(REPO / _p))

from klimacheck_core import laufkennung as lk  # noqa: E402

ZIEL = Path("/datadisk/klimacheck_archiv/kc_archiv_v1v2/projekte")


def _sha(datei) -> str:
    h = hashlib.sha256()
    for block in iter(lambda: datei.read(1 << 20), b""):
        h.update(block)
    return h.hexdigest()


def bestand(ordner: Path) -> dict[str, tuple[str, str | None]]:
    """Einträge des Projektordners relativ zu projekte/: (Art, SHA-256 bzw. Ziel des Verweises)."""
    aus = {ordner.name: ("dir", None)}
    for p in sorted(ordner.rglob("*")):
        rel = p.relative_to(ordner.parent).as_posix()
        if p.is_symlink():
            aus[rel] = ("link", os.readlink(p))
        elif p.is_dir():
            aus[rel] = ("dir", None)
        elif p.is_file():
            with p.open("rb") as f:
                aus[rel] = ("file", _sha(f))
    return aus


def im_tar(tar_pfad: Path) -> dict[str, tuple[str, str | None]]:
    aus = {}
    with tarfile.open(tar_pfad) as t:
        for m in t:
            if m.issym():
                aus[m.name] = ("link", m.linkname)
            elif m.isdir():
                aus[m.name] = ("dir", None)
            elif m.isfile():
                aus[m.name] = ("file", _sha(t.extractfile(m)))
            else:
                aus[m.name] = ("anders", None)
    return aus


def laeufe(jobs: Path, sid: str) -> list[str]:
    treffer = []
    for fj in sorted(jobs.glob("*/*_fall.json")):
        try:
            if json.loads(fj.read_text(encoding="utf-8")).get("standort_id") == sid:
                treffer.append(fj.parent.name)
        except (OSError, ValueError):
            continue
    return treffer


def groesse(ordner: Path) -> tuple[int, int]:
    dateien = [p for p in ordner.rglob("*") if p.is_file() and not p.is_symlink()]
    return len(dateien), sum(p.stat().st_size for p in dateien)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Veraltete Projekte gepackt aus dem System nehmen (nichts wird gelöscht)")
    ap.add_argument("projekte", nargs="+", metavar="PROJEKT")
    ap.add_argument("--ziel", type=Path, default=ZIEL)
    ap.add_argument("--daten", type=Path, default=Path(os.environ.get("KC_DATEN", "/datadisk/klimacheck_daten")))
    ap.add_argument("--jobs", type=Path, default=Path(os.environ.get("KC_JOBS", "~/dev/_palm_runs/JOBS")).expanduser())
    ap.add_argument("--packen", action="store_true")
    a = ap.parse_args(argv)
    projekte = a.daten / "projekte"
    ordner = [projekte / sid for sid in a.projekte]
    fehlt = [o.name for o in ordner if not o.is_dir() or o.is_symlink()]
    if fehlt:
        raise SystemExit(f"Kein Projektordner: {', '.join(fehlt)}")
    vorhanden = [o.name for o in ordner if (a.ziel / f"{o.name}.tar").exists()]
    if vorhanden:
        raise SystemExit(f"Schon gepackt (wird nicht überschrieben): {', '.join(vorhanden)}")
    gesamt = 0
    for o in ordner:
        n, b = groesse(o)
        gesamt += b
        pj = o / "projekt.json"
        kopf = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {}
        l = laeufe(a.jobs, o.name) if a.jobs.is_dir() else []
        print(f"{o.name}: {n} Dateien, {b / 1e6:.1f} MB, Kürzel {kopf.get('kuerzel', '–')}, "
              f"{len(l)} Läufe in {a.jobs}" + (f" ({', '.join(l[:5])}{' …' if len(l) > 5 else ''})" if l else ""))
    basis = a.ziel
    while not basis.exists():
        basis = basis.parent
    frei = shutil.disk_usage(basis).free
    print(f"Ziel {a.ziel}: {frei / 1e9:.1f} GB frei, gebraucht {gesamt / 1e9:.2f} GB")
    if frei < 2 * gesamt:
        raise SystemExit("Zu wenig Platz am Ziel (gebraucht wird das Doppelte des Bestands)")
    if not a.packen:
        print("Nur angezeigt; packen mit --packen.")
        return 0
    a.ziel.mkdir(parents=True, exist_ok=True)
    verzeichnis = a.ziel / "verzeichnis.json"
    eintraege = json.loads(verzeichnis.read_text(encoding="utf-8")) if verzeichnis.is_file() else []
    for o in ordner:
        soll = bestand(o)
        tar_pfad = a.ziel / f"{o.name}.tar"
        tmp = tar_pfad.with_name(tar_pfad.name + ".tmp")
        with tarfile.open(tmp, "x", format=tarfile.PAX_FORMAT) as t:
            t.add(o, arcname=o.name, recursive=True)
        os.replace(tmp, tar_pfad)
        ist = im_tar(tar_pfad)
        if ist != soll:
            abw = sorted(k for k in set(ist) | set(soll) if ist.get(k) != soll.get(k))
            raise SystemExit(f"{o.name}: tar weicht vom Projektordner ab ({len(abw)} Einträge, z. B. {abw[:3]}); "
                             f"{tar_pfad} bleibt zur Prüfung liegen, Projektordner unverändert")
        with tar_pfad.open("rb") as f:
            sha = _sha(f)
        (a.ziel / f"{o.name}.tar.sha256").write_text(f"{sha}  {tar_pfad.name}\n", encoding="utf-8")
        pj = o / "projekt.json"
        kopf = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {}
        n, b = groesse(o)
        eintraege.append({"projekt": o.name, "titel": kopf.get("titel"), "kuerzel": kopf.get("kuerzel"),
                          "quelle": str(o), "tar": tar_pfad.name, "sha256": sha, "dateien": n, "bytes": b,
                          "code_stand": lk.code_stand(),
                          "gepackt_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")})
        vtmp = verzeichnis.with_name(verzeichnis.name + ".tmp")
        vtmp.write_text(json.dumps(eintraege, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        os.replace(vtmp, verzeichnis)
        print(f"{o.name}: gepackt und geprüft, {tar_pfad} ({sha[:12]}…)")
    print("Projektordner entfernen (Projektleiter, nach Durchsicht):")
    print("  rm -rf " + " ".join(str(o) for o in ordner))
    return 0


if __name__ == "__main__":
    sys.exit(main())
