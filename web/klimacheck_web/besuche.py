"""Besuchsverlauf, getrennt von Zugangsgeheimnissen und Profilrevisionen.

Ein Besuch beginnt beim Öffnen/Neuladen. Bestehende Profilabrufe aktualisieren
nur seinen letzten Kontakt. Ein Webprozess schreibt die Datei atomar; keine
IPs, Browsermerkmale oder einzelnen Bearbeitungsschritte werden erfasst.
"""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import secrets
import tempfile
import threading
import time

from klimacheck_core.meldungen import Meldung

AUFBEWAHRUNG_S = 90 * 24 * 3600


def pruefe(d):
    try:
        return _struktur(d)
    except ValueError as e:
        raise Meldung("msg.access.history_file_invalid", "Die Besuchsdatei ist ungültig",
                      nur_protokoll={"diagnostic_detail": str(e)}) from e


def _struktur(d):
    if not isinstance(d, dict) or set(d) != {"version", "besuche"} or type(d["version"]) is not int or d["version"] != 1 or not isinstance(d["besuche"], list):
        raise ValueError("History: expected version 1 and a list of visits")
    ids = set()
    for b in d["besuche"]:
        if not isinstance(b, dict) or set(b) != {"id", "kennung", "projekte", "beginn", "zuletzt_gesehen"}:
            raise ValueError("History: invalid visit record")
        if not isinstance(b["id"], str) or not re.fullmatch(r"[a-f0-9]{32}", b["id"]) or b["id"] in ids:
            raise ValueError("History: expected a unique visit ID")
        ids.add(b["id"])
        if not isinstance(b["kennung"], str) or not b["kennung"] or not isinstance(b["projekte"], list) or any(not isinstance(p, str) for p in b["projekte"]):
            raise ValueError("History: expected an account ID and a list of projects")
        for k in ("beginn", "zuletzt_gesehen"):
            if not isinstance(b[k], str) or datetime.fromisoformat(b[k]).tzinfo is None:
                raise ValueError("History: expected a timestamp with a time zone")
    return d


class Besuche:
    """Lazy laden; abgelaufene Besuche bei Zugriff auch aus der Datei entfernen."""
    def __init__(self, protokolliere=None):
        self._daten, self._fehler, self._lesefehler = {}, {}, set()
        self._entfernt = {}
        self._sperre = threading.Lock()
        self._protokolliere = protokolliere

    def _melden(self, datei, meldung):
        vorher = self._fehler.get(datei)
        self._fehler[datei] = meldung
        if self._protokolliere and (vorher is None or vorher.code != meldung.code
                                   or vorher.nur_protokoll != meldung.nur_protokoll):
            self._protokolliere("fehler", **meldung.objekt(), nur_protokoll=meldung.nur_protokoll)

    def _laden(self, datei):
        if datei not in self._daten:
            try:
                self._daten[datei] = pruefe(json.loads(datei.read_text(encoding="utf-8"))) if datei.exists() else {"version": 1, "besuche": []}
            except (OSError, ValueError, TypeError) as e:
                # Historienfehler dürfen Nutzende nicht aus ihrer Arbeit aussperren.
                # Eine defekte vorhandene Datei wird niemals durch eine leere ersetzt.
                self._daten[datei] = {"version": 1, "besuche": []}
                self._lesefehler.add(datei)
                if isinstance(e, Meldung):
                    meldung = e
                elif isinstance(e, (json.JSONDecodeError, UnicodeDecodeError)):
                    meldung = Meldung("msg.access.history_file_invalid", "Die Besuchsdatei ist ungültig",
                                      nur_protokoll={"diagnostic_detail": str(e)})
                else:
                    meldung = Meldung("msg.access.history_read_failed", "Die Besuchsdatei konnte nicht gelesen werden",
                                      nur_protokoll={"error": str(e)})
                self._melden(datei, meldung)
        d = self._daten[datei]
        grenze = time.time() - AUFBEWAHRUNG_S
        behalten = [b for b in d["besuche"]
                    if datetime.fromisoformat(b["zuletzt_gesehen"]).timestamp() > grenze]
        if len(behalten) != len(d["besuche"]):
            self._entfernt[datei] = self._entfernt.get(datei, 0) + len(d["besuche"]) - len(behalten)
            d["besuche"] = behalten
            self._speichern(datei, d)
        return d

    def bereinigen(self, datei: Path) -> int:
        """Für den Löschlauf: Abgelaufene Besuche entfernen, auch ohne Aufruf der Anwendung; Anzahl zurück.
        Eine unlesbare oder nicht speicherbare Datei ist ein Fehler (sie bleibt unverändert)."""
        with self._sperre:
            self._entfernt[datei] = 0
            if datei in self._lesefehler:                   # erneut lesen: vielleicht inzwischen repariert
                self._lesefehler.discard(datei)
                self._daten.pop(datei, None)
            self._laden(datei)
            n = self._entfernt.pop(datei, 0)
            if datei in self._lesefehler or (n and datei in self._fehler):
                raise self._fehler[datei]
            return n

    def _speichern(self, datei, d):
        if datei in self._lesefehler:
            return
        name = None
        try:
            datei.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=datei.parent, prefix=datei.name + ".", delete=False) as f:
                name = f.name
                json.dump(d, f, ensure_ascii=False, indent=2)
                f.write("\n"); f.flush(); os.fsync(f.fileno())
            os.replace(name, datei)
            self._fehler.pop(datei, None)
        except OSError as e:
            self._melden(datei, Meldung("msg.access.history_write_failed",
                                       "Die Besuchsdatei konnte nicht gespeichert werden", nur_protokoll={"error": str(e)}))
        finally:
            if name and os.path.exists(name):
                try:
                    os.unlink(name)
                except OSError:
                    pass

    def gesehen(self, datei: Path, kennung, projekte, besuch="", neu=False):
        with self._sperre:
            d = self._laden(datei)
            b = None
            if not neu:
                b = next((b for b in reversed(d["besuche"]) if b["kennung"] == kennung and (not besuch or b["id"] == besuch)), None)
            jetzt = datetime.fromtimestamp(time.time(), timezone.utc).isoformat()
            if b is None:
                b = {"id": secrets.token_hex(16), "kennung": kennung, "projekte": list(projekte),
                     "beginn": jetzt, "zuletzt_gesehen": jetzt}
                d["besuche"].append(b)
            b["zuletzt_gesehen"] = jetzt
            self._speichern(datei, d)
            return b["id"]

    def uebersicht(self, datei: Path, nutzer):
        with self._sperre:
            d = self._laden(datei)
            letzte = {}
            for b in d["besuche"]:
                letzte[b["kennung"]] = max(letzte.get(b["kennung"], ""), b["zuletzt_gesehen"])
            meldung = self._fehler.get(datei)
            return {"kontakte": [{"kennung": k, "projekt": n.get("projekt"), "projekte": list(n.get("projekte", [])),
                                  "zuletzt_gesehen": letzte.get(k)} for k, n in sorted(nutzer["benutzer"].items())],
                    "besuche": copy.deepcopy(list(reversed(d["besuche"]))), "datei": datei.name,
                    "fehler": str(meldung) if meldung else None,
                    "message": meldung.objekt() if meldung else None}
