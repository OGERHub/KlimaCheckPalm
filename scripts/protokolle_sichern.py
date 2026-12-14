#!/usr/bin/env python3
"""KI-Sitzungsprotokolle sichern und nach Projekt ordnen (Codex, Claude Code, Antigravity, Exporte).

Ziel (Vorgabe ~/dev/ai-logs):
  klimacheck/<werkzeug>/…          Sitzungen aus einem Ordner ~/dev/klimacheck*; ohne erkennbaren Ordner, wenn
                                   sie KlimaCheck nennen
  others/<projektordner>/<werkzeug>/…   alle übrigen, nach dem Ordner, in dem die Sitzung lief
  others/unbekannt/<werkzeug>/…    ohne erkennbares Arbeitsverzeichnis und ohne Nennung
  MANIFEST.tsv                     je gesicherte Datei: Zeitpunkt, Gruppe, Werkzeug, Quelle, Ziel, Bytes, SHA-256

Kopiert nur, löscht nie und überschreibt nie: Eine geänderte Quelle kommt als neue Fassung mit Zeitstempel
daneben. Die Rohprotokolle liegen im Home-Verzeichnis, nicht in den Projektordnern.

  python3 scripts/protokolle_sichern.py --trocken     # nur zeigen
  python3 scripts/protokolle_sichern.py
  python3 scripts/protokolle_sichern.py --ziel DIR --quelle ~/weiterer/ordner
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "web"))
from klimacheck_web import sprachmodul  # noqa: E402

HOME = Path.home()
DEV = HOME / "dev"
# (Werkzeug, Ordner, Dateimuster). Bekannte Ablageorte; fehlende Ordner werden übersprungen.
# Nur Sitzungsinhalte: keine Einstellungen, Schlüssel, Sperr- oder Updaterdateien (settings.json, config,
# mcp_config.json, installation_id, *.lock …), die Zugangsdaten enthalten können.
GEMINI = HOME / ".gemini" / "antigravity-cli"
QUELLEN = [
    ("codex", HOME / ".codex" / "sessions", "*.jsonl"),
    ("claude", HOME / ".claude" / "projects", "*.jsonl"),
    ("antigravity", GEMINI, "conversations/*.db"),
    ("antigravity", GEMINI, "history.jsonl"),
    ("antigravity", GEMINI, "implicit/*.pb"),
    ("antigravity", GEMINI, "log/*.log"),
]
EXPORTE = ["codex-session-*.md", "agy_export*.md"]          # exportierte Sitzungen in den Projektordnern
PROJEKT = "klimacheck"
MAX_BYTES = 2 * 1024 ** 3
CWD = re.compile(rb'"(?:cwd|workdir|working_directory|workspace)"\s*:\s*"([^"]+)"')
SPRACHE = "de"


def T(schluessel: str, **params) -> str:
    return sprachmodul.text(schluessel, params, SPRACHE)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def nennt(p: Path, begriff: bytes) -> bool:
    rest = b""
    with p.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            if begriff in (rest + block).lower():
                return True
            rest = block[-len(begriff):].lower()
    return False


def arbeitsordner(p: Path) -> str | None:
    """Projektordner der Sitzung aus dem ersten Arbeitsverzeichnis im Protokoll (Codex, Claude Code)."""
    with p.open("rb") as f:
        kopf = f.read(4 << 20)
    m = CWD.search(kopf)
    if not m:
        return None
    try:
        cwd = Path(json.loads(b'"' + m.group(1) + b'"'))
    except ValueError:
        return None
    teile = cwd.parts
    if any(t.lower().startswith(PROJEKT) for t in teile):   # auch Worktrees, z. B. ~/.codex/worktrees/<id>/klimacheck
        return PROJEKT
    for basis in (DEV, HOME):
        if cwd.is_relative_to(basis) and cwd != basis:
            erster = cwd.relative_to(basis).parts[0]
            return teile[-1] if erster.startswith(".") else erster   # versteckte Ordner: letzter Teil
    return teile[-1] if len(teile) > 1 else None


def kandidaten(extra: list[Path]):
    for werkzeug, ordner, muster in QUELLEN + [("weitere", q, "*") for q in extra]:
        if ordner.is_dir():
            for p in sorted(ordner.glob(muster) if "/" in muster or werkzeug == "antigravity" else ordner.rglob(muster)):
                if p.is_file() and not p.is_symlink():
                    yield werkzeug, ordner, p, None
    for muster in EXPORTE:                               # Export: der Ordner, in dem er liegt
        for p in sorted(DEV.glob(f"*/{muster}")):
            if p.is_file():
                yield "export", p.parent, p, p.parent.name


def gruppe(ordner: str | None, p: Path) -> tuple[str, str]:
    """Bekannter Projektordner entscheidet; nur ohne Ordner entscheidet die Nennung von KlimaCheck."""
    if ordner:
        return (PROJEKT, PROJEKT) if ordner.lower().startswith(PROJEKT) else ("others", ordner)
    return (PROJEKT, PROJEKT) if nennt(p, PROJEKT.encode()) else ("others", "unbekannt")


def main(argv=None) -> int:
    global SPRACHE
    SPRACHE = sprachmodul.argv_sprache(argv)
    ap = argparse.ArgumentParser(description=T("cli.sessions.help"))
    ap.add_argument("--ziel", type=Path, default=DEV / "ai-logs", help=T("cli.sessions.help_target"))
    ap.add_argument("--quelle", type=Path, action="append", default=[], help=T("cli.sessions.help_source"))
    ap.add_argument("--trocken", action="store_true", help=T("cli.help.dry_run"))
    ap.add_argument("--sprache", choices=("de", "en"), help=T("cli.help.language"))
    a = ap.parse_args(argv)
    SPRACHE = sprachmodul.kommandozeilensprache(a.sprache)
    ziel = a.ziel.expanduser().resolve()
    jetzt = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    zahl = {"neu": 0, "fassung": 0, "gleich": 0}
    zeilen = []
    for werkzeug, basis, p, ordner in kandidaten([q.expanduser() for q in a.quelle]):
        if ziel in p.resolve().parents or p.stat().st_size > MAX_BYTES:
            continue
        art, name = gruppe(ordner or arbeitsordner(p), p)
        z = (ziel / art / werkzeug if art == PROJEKT else ziel / art / name / werkzeug) / p.relative_to(basis)
        summe = sha256(p)
        if z.exists() and sha256(z) == summe:
            zahl["gleich"] += 1
            continue
        if z.exists():                                   # geänderte Quelle: neue Fassung daneben
            z = z.with_name(f"{z.stem}.{jetzt}{z.suffix}")
            zahl["fassung"] += 1
        else:
            zahl["neu"] += 1
        print(T("cli.sessions.would_copy" if a.trocken else "cli.sessions.copy", source=p, target=z))
        if not a.trocken:
            z.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, z)
            zeilen.append("\t".join([jetzt, f"{art}/{name}", werkzeug, str(p), str(z.relative_to(ziel)),
                                     str(p.stat().st_size), summe]))
    if zeilen:
        m = ziel / "MANIFEST.tsv"
        kopf = not m.exists()
        with m.open("a", encoding="utf-8") as f:
            if kopf:
                f.write("gesichert_utc\tgruppe\twerkzeug\tquelle\tziel\tbytes\tsha256\n")
            f.write("\n".join(zeilen) + "\n")
    print(T("cli.sessions.summary", new=zahl["neu"], versions=zahl["fassung"], unchanged=zahl["gleich"], target=ziel))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
