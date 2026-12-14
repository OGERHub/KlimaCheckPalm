"""Sammeleinträge zu Anmeldeversuchen im Aktionsprotokoll (KC_PROTOKOLL), ohne Adresse und Login.

Härtung 13.12.2026: Je Minute ein Eintrag `anmeldeversuche` mit Zeitraum (`von`, `bis`, UTC) und Zählungen:
Admin- und Zugangs-Fehlversuche, neu ausgelöste Sperren (Versuchsbremse erreicht) und mit 429 abgewiesene Anfragen.
Ein Fenster ohne Ereignis schreibt nichts. Die Adresse steht nur im Zugriffsprotokoll (zugriffsprotokoll.py).
Geschrieben wird beim ersten Ereignis eines späteren Fensters, über einen Zeitgeber kurz nach Fensterende und beim
Herunterfahren.
"""
from __future__ import annotations

import threading
import time
from datetime import datetime, timezone

ARTEN = ("admin_fehlversuche", "admin_sperren", "admin_abgewiesen",
         "zugang_fehlversuche", "zugang_sperren", "zugang_abgewiesen")


def _iso(s: float) -> str:
    return datetime.fromtimestamp(s, timezone.utc).isoformat(timespec="seconds")


class Sammler:
    def __init__(self, schreiben, *, fenster_s: float = 60, uhr=time.time, zeitgeber: bool = True):
        self._schreiben = schreiben          # schreiben(aktion, **daten), etwa Speicher.protokolliere
        self._fenster = fenster_s
        self._uhr = uhr
        self._zeitgeber = zeitgeber
        self._sperre = threading.Lock()
        self._beginn = None
        self._zahlen = dict.fromkeys(ARTEN, 0)
        self._timer = None

    def _abschliessen(self):
        """Unter der Sperre: Eintrag des laufenden Fensters bilden und das Fenster leeren."""
        if self._beginn is None or not any(self._zahlen.values()):
            self._beginn = None
            return None
        eintrag = {"von": _iso(self._beginn), "bis": _iso(self._beginn + self._fenster), **self._zahlen}
        self._beginn = None
        self._zahlen = dict.fromkeys(ARTEN, 0)
        return eintrag

    def _ausgeben(self, eintrag):
        if eintrag:
            self._schreiben("anmeldeversuche", **eintrag)

    def zaehlen(self, art: str) -> None:
        if art not in ARTEN:
            raise ValueError(f"unbekannte Art: {art}")
        jetzt = self._uhr()
        beginn = jetzt - jetzt % self._fenster
        alt = None
        with self._sperre:
            if self._beginn is not None and self._beginn != beginn:
                alt = self._abschliessen()
            if self._beginn is None:
                self._beginn = beginn
                if self._zeitgeber:
                    self._timer = threading.Timer(beginn + self._fenster - jetzt + 0.5, self._faellig)
                    self._timer.daemon = True
                    self._timer.start()
            self._zahlen[art] += 1
        self._ausgeben(alt)

    def _faellig(self):
        with self._sperre:
            if self._beginn is None or self._uhr() < self._beginn + self._fenster:
                return
            eintrag = self._abschliessen()
        self._ausgeben(eintrag)

    def leeren(self) -> None:
        """Laufendes Fenster sofort schreiben (Herunterfahren, Tests)."""
        with self._sperre:
            if self._timer is not None:
                self._timer.cancel()
                self._timer = None
            eintrag = self._abschliessen()
        self._ausgeben(eintrag)
