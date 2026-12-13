#!/usr/bin/env python3
"""Startsperre des Betriebs: Webdienst und Watchdog-Neustart nur bei sauberem git-Stand.

Aufruf (als ExecStartPre in klimacheck-web.service): betriebsstand_pruefen.py <Betriebs-Worktree>
Exit 0, wenn keine verfolgte Datei vom Commit abweicht (ungetrackte Dateien wie klimacheck_audit.txt und
ignorierte Dateien zählen nicht); sonst Exit 1 mit Meldung im Journal. Ist der Stand nicht prüfbar (kein
Repository, git fehlt, Zeitüberschreitung), sperrt die Prüfung ebenfalls. Schreibt nichts in .git
(GIT_OPTIONAL_LOCKS=0).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

HOECHSTENS = 20   # so viele Pfade nennt die Meldung


def pruefen(repo: Path, git: str = "git") -> tuple[int, str]:
    env = dict(os.environ, GIT_OPTIONAL_LOCKS="0", LC_ALL="C")

    def aufruf(*a):
        return subprocess.run([git, "-C", str(repo), *a], capture_output=True, text=True, env=env, timeout=30)

    try:
        r = aufruf("status", "--porcelain=v1", "--untracked-files=no")
        if r.returncode == 0:
            kopf = aufruf("rev-parse", "--abbrev-ref", "HEAD").stdout.strip(), aufruf("rev-parse", "--short", "HEAD").stdout.strip()
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, f"Start gesperrt: Betriebsstand in {repo} nicht prüfbar ({type(e).__name__}: {e})"
    if r.returncode != 0:
        return 1, f"Start gesperrt: Betriebsstand in {repo} nicht prüfbar (git status: {r.stderr.strip()})"
    pfade = [z[3:] for z in r.stdout.splitlines() if z.strip()]
    if pfade:
        liste = ", ".join(pfade[:HOECHSTENS]) + (f" und {len(pfade) - HOECHSTENS} weitere" if len(pfade) > HOECHSTENS else "")
        return 1, (f"Start gesperrt: Betriebs-Worktree {repo} weicht in {len(pfade)} verfolgten Dateien vom Commit ab "
                   f"({liste}). Änderungen sichern (git diff), zurücksetzen, dann den Dienst starten.")
    zweig, commit = kopf
    return 0, f"Betriebsstand sauber: {repo} auf {zweig} {commit}"


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("Aufruf: betriebsstand_pruefen.py <Betriebs-Worktree>", file=sys.stderr)
        return 2
    code, meldung = pruefen(Path(argv[0]))
    print(meldung, file=sys.stderr if code else sys.stdout, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
