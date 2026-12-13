"""Automatischer Löschlauf: alle Speicherfristen ohne Zutun des Admins (Projektleiter 13.12.2026).

Der Server prüft beim Start und danach täglich (nur im Betrieb, `KC_LOESCHLAUF=1` aus web/starten.sh):
- Aktionsprotokoll (`KC_PROTOKOLL`): Einträge mit Login (Anmeldungen, Kenntnisnahmen der Datenschutzhinweise,
  abgelehnte Admin-Anfragen mit Login in den Meldungsangaben, ältere Admin-Änderungen mit Login) werden 90 Tage nach der letzten Anmeldung des betreffenden Zugangs gelöscht,
  nicht 90 Tage nach dem Eintrag. Fachliche Aktionen tragen keinen Login, höchstens die nichtsprechende
  Zugangskennung, und bleiben, solange das Projekt besteht. Unlesbare Zeilen bleiben stehen und werden gezählt.
- Besuchsverlauf: 90 Tage ab letztem Kontakt, auch ohne Aufruf der Anwendung (besuche.Besuche.bereinigen).
- Zugriffsprotokoll: rotierte Dateien nach 14 Tagen (zugriffsprotokoll.aufraeumen).
- Sicherungen mit personenbezogenen Daten in den Sicherungsorten (`sicherungen/` neben Zugangs-, Profil-,
  Protokoll- und Umgebungsdatei): 30 Tage ab Anlegen (sicherungen.aufraeumen).
Je Lauf ein Eintrag `loeschlauf` im Aktionsprotokoll, nur mit Anzahlen. Ein Fehler in einem Teil hält die anderen
nicht auf; er steht im Journal (stderr) und in der Admin-Übersicht (`STATUS`, /api/admin/praesenz), nie still.
"""
from __future__ import annotations

import fcntl
import json
import os
import sys
import tempfile
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

FRIST_LOGIN_S = 90 * 24 * 3600
ABSTAND_S = 24 * 3600
# Einträge, die einen Login tragen (auch im Format vor dem 13.12.2026: Login unter „zugang“ bzw. „login“).
LOGIN_AKTIONEN = ("angemeldet", "hinweise_bestaetigt")
STATUS: dict = {}


def im_betrieb() -> bool:
    return os.environ.get("KC_LOESCHLAUF") == "1"


def _zeit(eintrag) -> float | None:
    try:
        return datetime.fromisoformat(eintrag["zeit"]).timestamp()
    except (KeyError, TypeError, ValueError):
        return None


def _schluessel(eintrag) -> list[str]:
    """Kennungen des Zugangs, zu dem ein Eintrag gehört (neue Einträge: Kennung und Login; alte: eines davon)."""
    angaben = eintrag.get("params") if isinstance(eintrag.get("params"), dict) else {}
    werte = [eintrag.get("zugang_id"), eintrag.get("login"), angaben.get("login")]
    if eintrag.get("aktion") == "angemeldet":
        werte.append(eintrag.get("zugang"))
    return [str(w) for w in werte if isinstance(w, str) and w]


def _mit_login(eintrag) -> bool:
    if not isinstance(eintrag, dict):
        return False
    if eintrag.get("aktion") in LOGIN_AKTIONEN:
        return True
    angaben = eintrag.get("params") if isinstance(eintrag.get("params"), dict) else {}
    return isinstance(eintrag.get("login"), str) or isinstance(angaben.get("login"), str)


def aktionsprotokoll_bereinigen(datei: Path, jetzt: float | None = None, *, zaehlen: bool = False) -> dict:
    """Einträge mit Login 90 Tage nach der letzten Anmeldung ihres Zugangs löschen; Rest unverändert, gleiche Rechte.

    Mit `zaehlen=True` nur die Anzahlen, ohne zu schreiben (Runbook: vor dem ersten Lauf im Betrieb zählen).

    Sperrt die Datei wie Speicher.protokolliere (flock); ein Schreiber, der die alte Datei noch offen hatte, erkennt
    nach der Sperre den Austausch und schreibt in die neue."""
    datei = Path(datei)
    jetzt = time.time() if jetzt is None else jetzt
    if not datei.exists():
        return {"entfernt": 0, "unlesbar": 0}
    with open(datei, "rb") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        if os.fstat(fh.fileno()).st_ino != os.stat(datei).st_ino:   # inzwischen ausgetauscht: nächster Lauf
            return {"entfernt": 0, "unlesbar": 0}
        zeilen = fh.read().decode("utf-8", errors="surrogateescape").splitlines(keepends=True)
        eintraege, unlesbar = [], 0
        for z in zeilen:
            try:
                e = json.loads(z) if z.strip() else None
            except ValueError:
                e = None
            if z.strip() and not isinstance(e, dict):
                unlesbar += 1
                e = None
            eintraege.append(e)
        letzte: dict[str, float] = {}
        for e in eintraege:
            if e and e.get("aktion") == "angemeldet" and (t := _zeit(e)) is not None:
                for k in _schluessel(e):
                    letzte[k] = max(letzte.get(k, t), t)
        behalten, entfernt = [], 0
        for z, e in zip(zeilen, eintraege):
            if e is not None and _mit_login(e):
                t = _zeit(e)
                bezug = max([letzte.get(k, 0) for k in _schluessel(e)] + [t or 0])
                if bezug and bezug < jetzt - FRIST_LOGIN_S:
                    entfernt += 1
                    continue
            behalten.append(z)
        if zaehlen:
            return {"entfernt": entfernt, "unlesbar": unlesbar}
        if entfernt:
            modus = os.stat(datei).st_mode & 0o7777
            with tempfile.NamedTemporaryFile("wb", dir=datei.parent, prefix=datei.name + ".", delete=False) as tmp:
                try:
                    tmp.write("".join(behalten).encode("utf-8", errors="surrogateescape"))
                    tmp.flush()
                    os.fsync(tmp.fileno())
                    os.chmod(tmp.name, modus)
                    os.replace(tmp.name, datei)
                except BaseException:
                    os.unlink(tmp.name)
                    raise
    return {"entfernt": entfernt, "unlesbar": unlesbar}


def _fehler(teil: str, e: BaseException, fehler: list) -> None:
    from . import sprachmodul
    meldung = f"{type(e).__name__}: {e}"[:300]
    fehler.append({"teil": teil, "meldung": meldung})
    print(sprachmodul.text("cli.cleanup.failed", {"part": teil, "error": meldung},
                           sprachmodul.kommandozeilensprache()), file=sys.stderr, flush=True)


def ausfuehren(*, protokoll: Path, besuche_speicher, besuche_datei: Path, zugriffsprotokoll: Path | None,
               schreiben, sicherungsorte=(), jetzt: float | None = None) -> dict:
    """Ein Lauf über alle Fristen; schreibt einen Eintrag `loeschlauf` mit Anzahlen und setzt STATUS."""
    from . import sicherungen
    from . import zugriffsprotokoll as zp
    fehler: list = []
    anzahl = {"aktionsprotokoll": 0, "aktionsprotokoll_unlesbar": 0, "besuche": 0, "zugriffsprotokolle": 0,
              "sicherungen": 0}
    try:
        r = aktionsprotokoll_bereinigen(protokoll, jetzt)
        anzahl["aktionsprotokoll"], anzahl["aktionsprotokoll_unlesbar"] = r["entfernt"], r["unlesbar"]
    except Exception as e:  # noqa: BLE001 - jeder Fehler wird gemeldet, die übrigen Teile laufen weiter
        _fehler(Path(protokoll).name, e, fehler)
    try:
        anzahl["besuche"] = besuche_speicher.bereinigen(Path(besuche_datei))
    except Exception as e:  # noqa: BLE001
        _fehler(Path(besuche_datei).name, e, fehler)
    if zugriffsprotokoll:
        try:
            anzahl["zugriffsprotokolle"] = zp.aufraeumen(Path(zugriffsprotokoll))
        except Exception as e:  # noqa: BLE001
            _fehler(Path(zugriffsprotokoll).name, e, fehler)
    for ort in sicherungsorte:                             # Sicherungen mit personenbezogenen Daten: 30 Tage
        try:
            anzahl["sicherungen"] += sicherungen.aufraeumen(Path(ort), jetzt)["entfernt"]
        except Exception as e:  # noqa: BLE001
            _fehler(str(ort), e, fehler)
    schreiben("loeschlauf", **anzahl, fehler=len(fehler))
    STATUS.clear()
    STATUS.update({"zuletzt": datetime.now(timezone.utc).isoformat(timespec="seconds"), "anzahl": anzahl,
                   "fehler": fehler})
    return STATUS


class Zeitplan:
    """Lauf sofort beim Start, danach alle `abstand_s` Sekunden, in einem Hintergrund-Thread."""

    def __init__(self, lauf, abstand_s: float = ABSTAND_S):
        self._lauf, self._abstand = lauf, abstand_s
        self._stopp = threading.Event()
        self._thread = None

    def _schleife(self):
        while not self._stopp.is_set():
            try:
                self._lauf()
            except Exception as e:  # noqa: BLE001 - Zeitplan bleibt bestehen; Fehler sichtbar machen
                _fehler("loeschlauf", e, STATUS.setdefault("fehler", []))
            self._stopp.wait(self._abstand)

    def starten(self):
        self._thread = threading.Thread(target=self._schleife, name="loeschlauf", daemon=True)
        self._thread.start()

    def anhalten(self):
        self._stopp.set()
        if self._thread:
            self._thread.join(timeout=5)


def main(argv=None) -> int:
    """`python -m klimacheck_web.loeschlauf zaehlen DATEI`: Anzahl der Einträge mit Login, die der nächste Lauf
    löscht; ändert nichts und gibt nur Zahlen aus (nur Standardbibliothek, auch mit dem System-Python)."""
    import argparse
    a = argparse.ArgumentParser(description="Löschlauf: vorab zählen, ohne zu ändern")
    a.add_argument("befehl", choices=("zaehlen",))
    a.add_argument("datei", type=Path, help="Aktionsprotokoll (KC_PROTOKOLL)")
    o = a.parse_args(argv)
    r = aktionsprotokoll_bereinigen(o.datei, zaehlen=True)
    print(f"Einträge mit Login, die der erste Löschlauf löscht: {r['entfernt']}")
    print(f"Unlesbare Zeilen (bleiben stehen): {r['unlesbar']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
