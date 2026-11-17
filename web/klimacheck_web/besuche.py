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

AUFBEWAHRUNG_S = 90 * 24 * 3600


def pruefe(d):
    if not isinstance(d, dict) or set(d) != {"version", "besuche"} or type(d["version"]) is not int or d["version"] != 1 or not isinstance(d["besuche"], list):
        raise ValueError("History: version=1 und Liste besuche erwartet")
    ids = set()
    for b in d["besuche"]:
        if not isinstance(b, dict) or set(b) != {"id", "kennung", "projekte", "beginn", "zuletzt_gesehen"}:
            raise ValueError("History: ungültiger Besuchseintrag")
        if not isinstance(b["id"], str) or not re.fullmatch(r"[a-f0-9]{32}", b["id"]) or b["id"] in ids:
            raise ValueError("History: Besuchskennung muss eindeutig sein")
        ids.add(b["id"])
        if not isinstance(b["kennung"], str) or not b["kennung"] or not isinstance(b["projekte"], list) or any(not isinstance(p, str) for p in b["projekte"]):
            raise ValueError("History: Kennung und Projektliste erwartet")
        for k in ("beginn", "zuletzt_gesehen"):
            if not isinstance(b[k], str) or datetime.fromisoformat(b[k]).tzinfo is None:
                raise ValueError("History: Zeitstempel mit Zeitzone erwartet")
    return d


class Besuche:
    """Lazy laden; abgelaufene Besuche bei Zugriff auch aus der Datei entfernen."""
    def __init__(self):
        self._daten, self._fehler, self._lesefehler = {}, {}, set()
        self._sperre = threading.Lock()

    def _laden(self, datei):
        if datei not in self._daten:
            try:
                self._daten[datei] = pruefe(json.loads(datei.read_text(encoding="utf-8"))) if datei.exists() else {"version": 1, "besuche": []}
            except (OSError, ValueError, TypeError) as e:
                # Historienfehler dürfen Nutzende nicht aus ihrer Arbeit aussperren.
                # Eine defekte vorhandene Datei wird niemals durch eine leere ersetzt.
                self._daten[datei] = {"version": 1, "besuche": []}
                self._lesefehler.add(datei)
                self._fehler[datei] = f"History konnte nicht gelesen werden: {e}. Aktuelle Kontakte bleiben nur im Arbeitsspeicher."
        d = self._daten[datei]
        grenze = time.time() - AUFBEWAHRUNG_S
        behalten = [b for b in d["besuche"]
                    if datetime.fromisoformat(b["zuletzt_gesehen"]).timestamp() > grenze]
        if len(behalten) != len(d["besuche"]):
            d["besuche"] = behalten
            self._speichern(datei, d)
        return d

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
            self._fehler[datei] = f"History konnte nicht gespeichert werden: {e}. Aktuelle Kontakte bleiben nur im Arbeitsspeicher."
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
            return {"kontakte": [{"kennung": k, "projekt": n.get("projekt"), "projekte": list(n.get("projekte", [])),
                                  "zuletzt_gesehen": letzte.get(k)} for k, n in sorted(nutzer["benutzer"].items())],
                    "besuche": copy.deepcopy(list(reversed(d["besuche"]))), "datei": str(datei),
                    "fehler": self._fehler.get(datei)}
