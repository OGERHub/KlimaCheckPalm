"""Sicherungen mit personenbezogenen Daten: feste Orte, feste Frist von 30 Tagen (Projektleiter 13.12.2026).

Gilt für Kopien von Zugangsdatei, Unterrichtsprofildatei, Besuchsverlauf (`benutzer_history.json`), Aktions- und
Zugriffsprotokoll und Umgebungsdatei. Sicherungsort ist der Ordner `sicherungen/` neben der gesicherten Datei (Rechte
0700); jede Sicherung ist ein Ordner `<UTC-Zeit>-<anlass>/` mit den Kopien (gleiche Rechte wie das Original) und
`SHA256SUMS`. Der Löschlauf (loeschlauf.py) löscht dort beim Start und danach täglich jede Sicherung, deren Zeit im
Namen älter als 30 Tage ist. Andere Namen und Symlinks im Sicherungsort bleiben unberührt und werden nur gezählt.

Die Betriebsskripte (geheimnisse.py, umgebung_bereinigen.py, profildatei_umstellen.py, install/assistent.py) sichern
hierher; im Wartungsfenster `scripts/sicherung.py sichern`. Alte verstreute Kopien neben den Dateien (`*.vor-*`,
`*.modell1-*`, `sicherung-*/`) verschiebt `scripts/sicherung.py einsammeln` in den Sicherungsort, mit der Zeit aus
ihrem Namen (sonst der Änderungszeit), damit auch für sie die Frist gilt.

Nur Standardbibliothek: Die Skripte laufen mit dem System-Python.
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import stat
import time
from datetime import datetime, timezone
from pathlib import Path

FRIST_TAGE = 30
ORDNER = "sicherungen"
STEMPEL = "%Y%m%dT%H%M%SZ"
NAME = re.compile(r"^(\d{8}T\d{6}Z)-([a-z0-9][a-z0-9_.-]{0,80})$")
ANLASS = re.compile(r"^[a-z0-9][a-z0-9_-]{0,40}$")
# Alte Kopien neben den Dateien (vor dieser Regel): <datei>.vor-…, <datei>.modell1-…, Ordner sicherung-…
ALTBESTAND = re.compile(r"^(?:.+\.(?:vor|modell1)-.+|sicherung-.+)$")
ZEIT_IM_NAMEN = re.compile(r"(\d{8})(?:[T-]?(\d{6}))?")


def ort(datei) -> Path:
    """Sicherungsort einer Datei: `sicherungen/` im selben Ordner."""
    return Path(datei).expanduser().absolute().parent / ORDNER


def orte(dateien) -> list[Path]:
    """Sicherungsorte zu den Dateien (None wird übergangen), ohne Doppelte, in Reihenfolge."""
    aus: list[Path] = []
    for d in dateien:
        if d and (o := ort(d)) not in aus:
            aus.append(o)
    return aus


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _privat(ordner: Path) -> None:
    alt = os.umask(0o077)
    try:
        ordner.mkdir(mode=0o700, parents=True, exist_ok=True)
    finally:
        os.umask(alt)
    os.chmod(ordner, 0o700)


def sichern(dateien, anlass: str, *, ort: Path | None = None, jetzt: datetime | None = None) -> Path:
    """Dateien in `<ort>/<UTC-Zeit>-<anlass>/` kopieren (Rechte wie das Original), SHA256SUMS schreiben und prüfen.

    Überschreibt nie; Rückgabe: der neue Sicherungsordner.
    """
    dateien = [Path(d).expanduser() for d in dateien]
    if not ANLASS.match(anlass or ""):
        raise ValueError(f"Anlass {anlass!r}: Kleinbuchstaben, Ziffern, _ und -")
    if not dateien or len({d.name for d in dateien}) != len(dateien):
        raise ValueError("mindestens eine Datei, Dateinamen eindeutig")
    for d in dateien:
        if d.is_symlink() or not d.is_file():
            raise ValueError(f"keine reguläre Datei: {d}")
    zeit = (jetzt or datetime.now(timezone.utc)).astimezone(timezone.utc)
    basis = Path(ort) if ort is not None else dateien[0].absolute().parent / ORDNER
    _privat(basis)
    ziel = basis / f"{zeit.strftime(STEMPEL)}-{anlass}"
    ziel.mkdir(mode=0o700)                                     # FileExistsError: nie überschreiben
    os.chmod(ziel, 0o700)
    summen = []
    for d in dateien:
        vorher = _sha(d)
        kopie = ziel / d.name
        shutil.copy2(d, kopie)
        os.chmod(kopie, stat.S_IMODE(d.stat().st_mode))
        if _sha(kopie) != vorher:
            raise OSError(f"Sicherung weicht ab: {kopie}")
        summen.append(f"{vorher}  {d.name}\n")
    (ziel / "SHA256SUMS").write_text("".join(summen), encoding="utf-8")
    os.chmod(ziel / "SHA256SUMS", 0o600)
    return ziel


def _zeit(name: str) -> float | None:
    m = NAME.match(name)
    if not m:
        return None
    return datetime.strptime(m.group(1), STEMPEL).replace(tzinfo=timezone.utc).timestamp()


def aufraeumen(ortpfad, jetzt: float | None = None) -> dict:
    """Sicherungen älter als FRIST_TAGE löschen; Rückgabe {"entfernt", "fremd"}. Fehlender Ort: nichts zu tun."""
    ortpfad = Path(ortpfad)
    jetzt = time.time() if jetzt is None else jetzt
    entfernt = fremd = 0
    if not ortpfad.exists():
        return {"entfernt": 0, "fremd": 0}
    for p in sorted(ortpfad.iterdir()):                        # NotADirectoryError, PermissionError: Fehler des Laufs
        zeit = _zeit(p.name)
        if zeit is None or p.is_symlink():
            fremd += 1
            continue
        if jetzt - zeit > FRIST_TAGE * 86400:
            if p.is_dir():
                shutil.rmtree(p)
            else:
                p.unlink()
            entfernt += 1
    return {"entfernt": entfernt, "fremd": fremd}


def _altzeit(p: Path) -> datetime:
    m = ZEIT_IM_NAMEN.search(p.name.split(".vor-")[-1].split(".modell1-")[-1].removeprefix("sicherung-"))
    if m:
        try:
            return datetime.strptime(m.group(1) + (m.group(2) or "000000"), "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc)
        except ValueError:
            pass
    return datetime.fromtimestamp(p.lstat().st_mtime, timezone.utc)


def einsammeln(verzeichnis, *, anwenden: bool = False, jetzt: float | None = None) -> list[tuple[Path, Path]]:
    """Alte Kopien in `verzeichnis` (nicht rekursiv) planen bzw. in den Sicherungsort verschieben.

    Ziel: `<verzeichnis>/sicherungen/<Zeit aus dem Namen, sonst Änderungszeit>-altbestand/<name>`. Rückgabe: Paare
    (Quelle, Ziel). Symlinks bleiben unberührt; ein vorhandenes Ziel wird nie überschrieben.
    """
    verzeichnis = Path(verzeichnis).expanduser()
    basis = verzeichnis / ORDNER
    plan = []
    for p in sorted(verzeichnis.iterdir()):
        if p.name == ORDNER or p.is_symlink() or not ALTBESTAND.match(p.name):
            continue
        if not (p.is_file() or p.is_dir()):
            continue
        plan.append((p, basis / f"{_altzeit(p).strftime(STEMPEL)}-altbestand" / p.name))
    if anwenden:
        for quelle, ziel in plan:
            _privat(basis)
            _privat(ziel.parent)
            if ziel.exists():
                raise FileExistsError(ziel)
            os.rename(quelle, ziel)                            # gleicher Ordnerbaum: keine Kopie, Rechte bleiben
    return plan
