"""Gemeinsame Prüfung für Umstellskripte, die mit --betriebsdateien die Dateien des Betriebs ändern dürfen.

server_auf(dateien) nennt die laufenden KlimaCheck-Webserver (uvicorn klimacheck_web.server), deren Zugangs- oder
Profildatei eine der Dateien ist. Aufgelöst wie im Server: KC_BENUTZER, sonst ~/.config/klimacheck/benutzer_profile.json
(web/klimacheck_web/benutzer.py); KC_PROFILE, sonst <KC_DATEN>/gemeinsam/unterrichtsprofile.json
(web/klimacheck_web/profile.py). Liest nur /proc des eigenen Benutzers; Werte der Umgebung werden nie ausgegeben.
"""
from __future__ import annotations

from pathlib import Path

PROC = Path("/proc")


def _umgebung(pid_ordner: Path) -> dict[str, str] | None:
    try:
        roh = (pid_ordner / "environ").read_bytes()
    except OSError:
        return None
    aus = {}
    for teil in roh.split(b"\0"):
        k, gleich, v = teil.partition(b"=")
        if gleich:
            aus[k.decode(errors="replace")] = v.decode(errors="replace")
    return aus


def dateien_eines_servers(env: dict[str, str]) -> set[Path]:
    home = Path(env.get("HOME") or Path.home())
    benutzer = Path(env.get("KC_BENUTZER") or home / ".config/klimacheck/benutzer_profile.json")
    aus = {benutzer.expanduser().resolve()}
    if env.get("KC_PROFILE"):
        aus.add(Path(env["KC_PROFILE"]).expanduser().resolve())
    elif env.get("KC_DATEN"):
        aus.add((Path(env["KC_DATEN"]).expanduser() / "gemeinsam/unterrichtsprofile.json").resolve())
    return aus


def server_auf(dateien, proc: Path = PROC) -> list[int]:
    """PIDs laufender Webserver, die eine der Dateien als Zugangs- oder Profildatei nutzen."""
    ziel = {Path(d).expanduser().resolve() for d in dateien}
    pids = []
    for ordner in proc.iterdir():
        if not ordner.name.isdigit():
            continue
        try:
            befehl = (ordner / "cmdline").read_bytes().replace(b"\0", b" ")
        except OSError:
            continue
        if b"klimacheck_web.server" not in befehl:
            continue
        env = _umgebung(ordner)
        if env is not None and dateien_eines_servers(env) & ziel:
            pids.append(int(ordner.name))
    return sorted(pids)
