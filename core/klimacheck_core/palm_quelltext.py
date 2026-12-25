"""PALM-Quelltextkorrektur je LES-Fall (DECISIONS, creu 24.12.2026).

Befund: PALM 25.10.1 bricht mit SIGFPE in synthetic_turbulence_generator_mod.f90, calc_coeff_matrix, dritte Schleife
(a33) ab. Die Wurzel steht dort im Zweig IF ( a33(k) > 10E-6_wp ). GCC 13.3 vektorisiert die Schleife mit -O3 und
rechnet die Wurzel vor der Abfrage (sqrtpd); bei negativem a33 löst -ffpe-trap=invalid aus, obwohl das Ergebnis
verworfen würde. Korrektur: genau eine Zeile "!GCC$ NOVECTOR" direkt vor diese Schleife. Formeln bleiben gleich.

Die Quelle kommt aus dem MAKE_DEPOSITORY der palmrun-Konfiguration (-c) im PALM-Arbeitsordner (KC_PALM_ARBEIT) und
wird nur gelesen. Das Ergebnis liegt in <job>/USER_CODE/; palmrun übersetzt es über %user_source_path mit.
Der Nachweis steht in fall.json unter palm_quelltext (Datei, Grund, SHA-256 der Quelle und der korrigierten Datei).

Aufruf von Hand (Kommandozeile, nach einem Fallbau ohne bekannte Konfiguration):
  (in web/) PYTHONPATH=../core python -m klimacheck_core.palm_quelltext <job> --palm-arbeit <KC_PALM_ARBEIT> \
      --optionen "<KC_PALMRUN_OPTIONEN>"
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shlex
import tempfile
from pathlib import Path

from .meldungen import Meldung

DATEI = "synthetic_turbulence_generator_mod.f90"
ZEILE = "!GCC$ NOVECTOR"
GRUND = "stg_a33_sqrt_vectorized"     # Grund, Text im Sprachkatalog report.sheet.model_adjustment.reason.*
ORDNER = "USER_CODE"
SCHLEIFE = re.compile(r"^(\s*)DO\s+k\s*=\s*nzb\s*\+\s*1\s*,\s*nzt\s*\+\s*1\s*$", re.IGNORECASE)
ZUWEISUNG = re.compile(r"^\s*a33\(k\)\s*=\s*r33\(k\)\s*-\s*a31\(k\)\*\*2\s*-\s*a32\(k\)\*\*2\s*$", re.IGNORECASE)
MARKE = re.compile(r"^\s*!GCC\$\s*NOVECTOR\s*$", re.IGNORECASE)


def sha256(daten: bytes) -> str:
    return hashlib.sha256(daten).hexdigest()


def korrigieren(text: str, datei: str = DATEI) -> tuple[str, bool]:
    """(korrigierter Text, schon korrigiert). Genau eine Fundstelle, sonst Meldung."""
    zeilen = text.splitlines(keepends=True)
    stellen = [i for i in range(len(zeilen) - 1)
               if SCHLEIFE.match(zeilen[i].rstrip("\r\n")) and ZUWEISUNG.match(zeilen[i + 1].rstrip("\r\n"))]
    if len(stellen) != 1:
        raise Meldung("msg.palm_source.location_not_unique",
                      f"PALM-Quelltextkorrektur: die a33-Schleife steht {len(stellen)}-mal in {datei}, erwartet genau einmal",
                      file=datei, count=len(stellen))
    i = stellen[0]
    if i > 0 and MARKE.match(zeilen[i - 1].rstrip("\r\n")):
        return text, True
    einzug = SCHLEIFE.match(zeilen[i].rstrip("\r\n")).group(1)
    ende = "\r\n" if zeilen[i].endswith("\r\n") else "\n"
    return "".join(zeilen[:i] + [f"{einzug}{ZEILE}{ende}"] + zeilen[i:]), False


def konfigname(palmrun_optionen: str) -> str:
    """-c der palmrun-Optionen; ohne -c nimmt palmrun die Konfiguration default (wie palmteile)."""
    teile = shlex.split(palmrun_optionen or "")
    return teile[teile.index("-c") + 1] if "-c" in teile[:-1] else "default"


def konfigdatei(palm_arbeit, palmrun_optionen: str) -> Path:
    return Path(palm_arbeit) / f".palm.config.{konfigname(palmrun_optionen)}"


def _user_source_path(cfg: Path) -> str | None:
    for zeile in cfg.read_text(encoding="utf-8", errors="replace").splitlines():
        teile = zeile.split(None, 1)
        if teile and teile[0] == "%user_source_path":
            return teile[1].strip() if len(teile) > 1 else ""
    return None


def quelle(job: Path, palm_arbeit, palmrun_optionen: str) -> Path:
    """Quelldatei im MAKE_DEPOSITORY der Konfiguration, nachdem %user_source_path geprüft ist."""
    job = Path(job)
    konf = konfigname(palmrun_optionen)
    cfg = konfigdatei(palm_arbeit, palmrun_optionen)
    if not cfg.is_file():
        raise Meldung("msg.palm_source.config_missing",
                      f"PALM-Quelltextkorrektur: palmrun-Konfiguration {cfg} fehlt", config=konf, path=str(cfg))
    wert = _user_source_path(cfg)
    ziel = job / ORDNER
    passend = False
    if wert and "$" not in wert.replace("$run_identifier", ""):
        pfad = Path(os.path.expanduser(wert.replace("$run_identifier", job.name)))
        passend = pfad.resolve() == ziel.resolve()
    if not passend:
        raise Meldung("msg.palm_source.user_source_path_unsuitable",
                      f"PALM-Quelltextkorrektur: %user_source_path in {cfg.name} zeigt nicht auf {ziel}",
                      config=konf, path=str(ziel), value=wert or "")
    q = Path(palm_arbeit) / f"MAKE_DEPOSITORY_{konf}" / DATEI
    if not q.is_file():
        raise Meldung("msg.palm_source.source_missing", f"PALM-Quelltextkorrektur: {q} fehlt",
                      config=konf, path=str(q))
    return q


def _schreiben(ziel: Path, daten: bytes) -> None:
    ziel.parent.mkdir(exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".palm_quelltext-", dir=ziel.parent)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(daten)
        os.chmod(name, 0o644)
        os.replace(name, ziel)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise


def anwenden(job, palm_arbeit, palmrun_optionen: str) -> dict:
    """Korrektur für einen LES-Fall nach <job>/USER_CODE/ schreiben; gibt den Nachweis für fall.json zurück.

    Eine schon korrigierte Zieldatei bleibt unverändert, eine schon korrigierte Quelle wird unverändert übernommen.
    Die Quelle im MAKE_DEPOSITORY wird nur gelesen."""
    job = Path(job)
    q = quelle(job, palm_arbeit, palmrun_optionen)
    roh = q.read_bytes()
    ziel = job / ORDNER / DATEI
    if ziel.is_symlink():
        raise Meldung("msg.palm_source.target_is_link", f"PALM-Quelltextkorrektur: {ziel} ist ein symbolischer Link",
                      path=str(ziel))
    if ziel.is_file():
        vorhanden = ziel.read_bytes()
        neu, schon = korrigieren(vorhanden.decode("utf-8", errors="surrogateescape"), DATEI)
        if not schon:
            _schreiben(ziel, neu.encode("utf-8", errors="surrogateescape"))
        zustand = "vorhanden" if schon else "geschrieben"
    else:
        neu, schon = korrigieren(roh.decode("utf-8", errors="surrogateescape"), DATEI)
        _schreiben(ziel, neu.encode("utf-8", errors="surrogateescape"))
        zustand = "quelle_korrigiert" if schon else "geschrieben"
    return {"datei": f"{ORDNER}/{DATEI}", "grund": GRUND, "palm_konfiguration": konfigname(palmrun_optionen),
            "quelle": str(q), "quelle_sha256": sha256(roh), "sha256": sha256(ziel.read_bytes()), "zustand": zustand}


def nachtragen(job, fall: str, palm_arbeit, palmrun_optionen: str) -> dict | None:
    """Vor Start und Weiterrechnen: bei einer gebauten LES ohne <job>/USER_CODE/<DATEI> die Korrektur anwenden und den
    Nachweis in fall.json ergänzen. Liegt die Datei schon vor, bleibt alles unverändert (auch fall.json). None, wenn
    nichts zu tun ist (keine LES, nicht gebaut, Datei vorhanden)."""
    job = Path(job)
    bau = job / f"{fall}_fall.json"
    if not bau.is_file() or (job / ORDNER / DATEI).exists():
        return None
    daten = json.loads(bau.read_text(encoding="utf-8"))
    if daten.get("modus") != "les":
        return None
    nachweis = anwenden(job, palm_arbeit, palmrun_optionen)
    daten["palm_quelltext"] = [e for e in daten.get("palm_quelltext") or [] if e.get("datei") != nachweis["datei"]]
    daten["palm_quelltext"].append({**nachweis, "nachgetragen": True})
    daten.pop("palm_quelltext_offen", None)
    fd, name = tempfile.mkstemp(prefix=".fallbau-", dir=job)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(json.dumps(daten, ensure_ascii=False, indent=2, default=str) + "\n")
        os.chmod(name, bau.stat().st_mode & 0o777)
        os.replace(name, bau)
    except BaseException:
        Path(name).unlink(missing_ok=True)
        raise
    return nachweis


def main(argv=None) -> int:
    """Kommandozeile in der Sprache aus --sprache oder KC_SPRACHE (Sprachmodul der Weboberfläche)."""
    import argparse
    import sys
    web = str(Path(__file__).resolve().parents[2] / "web")
    if web not in sys.path:
        sys.path.insert(0, web)
    from klimacheck_web import sprachmodul
    s = sprachmodul.argv_sprache(argv)
    ap = argparse.ArgumentParser(description=sprachmodul.text("cli.palm_source.help.description", sprache=s))
    ap.add_argument("job", type=Path, help=sprachmodul.text("cli.palm_source.help.job", sprache=s))
    ap.add_argument("--palm-arbeit", required=True, type=Path,
                    help=sprachmodul.text("cli.palm_source.help.palm_work", sprache=s))
    ap.add_argument("--optionen", required=True, help=sprachmodul.text("cli.palm_source.help.options", sprache=s))
    ap.add_argument("--sprache", choices=("de", "en"), help=sprachmodul.text("cli.help.language", sprache=s))
    a = ap.parse_args(argv)
    s = sprachmodul.kommandozeilensprache(a.sprache)
    try:
        n = nachtragen(a.job, a.job.name, a.palm_arbeit, a.optionen)
    except Meldung as m:
        print(sprachmodul.meldungstext(m.code, m.params, s), file=sys.stderr)
        return 1
    print(json.dumps(n, ensure_ascii=False, indent=1) if n else sprachmodul.text("cli.palm_source.nothing_to_do", sprache=s))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
