#!/usr/bin/env python3
"""Entfallene Variablen (KC_PUBLIC_MODE, KC_ZUGANG) aus einer KlimaCheck-Umgebungsdatei entfernen.

Schritt A der Nutzerverwaltung (DECISIONS 13.12.2026): Der Modus ohne Anmeldung und der LAN-Schlüssel entfallen;
web/starten.sh und der Installer brechen mit solchen Zeilen ab.

  python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung-0.2.sh             # Trockenlauf
  python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung-0.2.sh --anwenden  # mit Sicherung

Gibt nur Zeilennummern und Variablennamen aus, nie Werte (die Datei enthält Schlüssel). Beim Anwenden: Sicherung
<datei>.vor-bereinigung-<UTC-Zeit> mit derselben Prüfsumme wie die Datei vorher, dann atomares Schreiben mit
denselben Dateirechten, Prüfsummen vorher/nachher und Nachkontrolle. Alle übrigen Zeilen bleiben Byte für Byte.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "install"))
import konfiguration  # noqa: E402


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(argv=None) -> int:
    a = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    a.add_argument("datei", type=Path)
    a.add_argument("--anwenden", action="store_true", help="Zeilen entfernen (sonst nur anzeigen)")
    args = a.parse_args(argv)
    datei: Path = args.datei
    if datei.is_symlink() or not datei.is_file():
        print(f"Keine reguläre Datei (Symlink oder fehlt): {datei}", file=sys.stderr)
        return 2
    funde = konfiguration.altzeilen(datei)
    if not funde:
        print(f"{datei}: keine entfallenen Variablen ({', '.join(konfiguration.ENTFALLEN)}); nichts zu tun.")
        return 0
    for n, name in funde:
        print(f"{datei}: Zeile {n}: {name}")
    if not args.anwenden:
        print(f"Trockenlauf: nichts geändert. Entfernen mit --anwenden ({len(funde)} Zeilen).")
        return 0
    vorher = sha(datei)
    modus = datei.stat().st_mode & 0o7777
    stempel = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sicherung = datei.with_name(f"{datei.name}.vor-bereinigung-{stempel}")
    if sicherung.exists():
        print(f"Sicherung besteht schon: {sicherung}", file=sys.stderr)
        return 2
    shutil.copy2(datei, sicherung)
    os.chmod(sicherung, modus)
    if sha(sicherung) != vorher:
        print(f"Sicherung weicht ab: {sicherung}; nichts geändert", file=sys.stderr)
        return 1
    entfernen = {n for n, _ in funde}
    zeilen = datei.read_bytes().splitlines(keepends=True)
    neu = b"".join(z for i, z in enumerate(zeilen, 1) if i not in entfernen)
    fd, tmp = tempfile.mkstemp(prefix=f".{datei.name}.", dir=datei.parent)
    try:
        with os.fdopen(fd, "wb") as f:
            os.fchmod(f.fileno(), modus)
            f.write(neu)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, datei)
    finally:
        Path(tmp).unlink(missing_ok=True)
    rest = konfiguration.altzeilen(datei)
    print(f"Sicherung: {sicherung}")
    print(f"SHA-256 vorher (= Sicherung): {vorher}")
    print(f"SHA-256 nachher:              {sha(datei)}")
    print(f"Entfernt: {len(funde)} Zeilen; verbleibende entfallene Variablen: {len(rest)}")
    return 1 if rest else 0


if __name__ == "__main__":
    sys.exit(main())
