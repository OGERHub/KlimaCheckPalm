"""Installationsstand der Rechenumgebung: sind die KlimaCheck-Patches an PALM-meteo angewendet?

Ein Update des Repositorys wendet neue Patches aus install/patches nicht an; das macht nur
install/03_palm_meteo.sh. So fehlte palm_meteo_lad_modellgitter.patch vom 25.11. bis 07.12.2026 unbemerkt.
Der Webserver meldet fehlende Patches beim Start, die Admin-Pipeline bei jeder Übersicht.

Prüfung wie install/pruefen.sh: patch -R --dry-run (mit -f, also ohne Rückfrage); ein angewendeter Patch lässt sich
rückwärts anwenden. Das Ergebnis wird je Stand der beteiligten Dateien zwischengespeichert.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from functools import lru_cache
from pathlib import Path

PATCHES = Path(__file__).resolve().parents[2] / "install" / "patches"
MUSTER = "palm_meteo_*.patch"           # wie PALM_METEO_PATCHES in install/lib.sh


def pmeteo_ordner(pmeteo_venv) -> Path:
    """Quellordner von PALM-meteo: KC_PMETEO, sonst der Ordner über der venv (install/lib.sh: KC_PMETEO/.venv)."""
    return Path(os.environ.get("KC_PMETEO") or Path(pmeteo_venv).expanduser().parent).expanduser()


def _ziele(patch: Path) -> list[str]:
    return [m[1] for m in re.finditer(r"^\+\+\+ b/(\S+)", patch.read_text(encoding="utf-8", errors="replace"), re.M)]


def _stempel(ordner: Path, patch: Path) -> tuple:
    werte = [patch.stat().st_mtime_ns, patch.stat().st_size]
    for ziel in _ziele(patch):
        try:
            werte.append((ordner / ziel).stat().st_mtime_ns)
        except OSError:
            werte.append(None)
    return tuple(werte)


@lru_cache(maxsize=32)
def _angewendet(ordner: str, patch: str, stempel: tuple) -> bool | None:
    programm = shutil.which("patch")
    if programm is None:
        return None
    try:
        r = subprocess.run([programm, "-d", ordner, "-p1", "-R", "--dry-run", "-s", "-f", "-i", patch],
                           stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return r.returncode == 0


def fehlende_patches(pmeteo_venv, patches: Path = PATCHES) -> list[str]:
    """Namen der nicht angewendeten Patches. Leer, wenn es hier kein PALM-meteo gibt oder patch fehlt."""
    ordner = pmeteo_ordner(pmeteo_venv)
    if not ordner.is_dir() or not patches.is_dir():
        return []
    return [p.name for p in sorted(patches.glob(MUSTER))
            if _angewendet(str(ordner), str(p), _stempel(ordner, p)) is False]
