"""Redaktionelle In-App-Hinweise; Entwurf und Veröffentlichung bleiben getrennt."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import uuid

from . import profile


def entwurf(d):
    if not isinstance(d, dict) or set(d) != {"titel", "text", "link"}:
        raise ValueError("Neuigkeit benötigt Titel, Text und Hilfelink")
    for k, grenze in (("titel", 160), ("text", 12000), ("link", 160)):
        if not isinstance(d[k], str) or len(d[k]) > grenze:
            raise ValueError("Ungültige Neuigkeit: " + k)
    if not d["titel"].strip() or not d["text"].strip():
        raise ValueError("Titel und Text dürfen nicht leer sein")
    # Ausschließlich lokale Hilfe, keine fremden Seiten oder ausführbaren URLs.
    import re
    if d["link"] and not re.fullmatch(r"/hilfe(?:#[a-z0-9_-]+)?", d["link"]):
        raise ValueError("Hilfelink muss auf /hilfe oder einen Hilfeabschnitt verweisen")
    return {k: v.strip() for k, v in d.items()}


class Neuigkeiten:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        if not self.datei.exists():
            return {"entwurf": {"titel": "Eigene Szenarien und geschützte Referenzen",
                    "text": "Neue Szenarien gehören Ihrem Zugang. Bearbeiten Sie geschützte Referenzen als eigene Kopie. Typ und Tags erleichtern die Übersicht. Vor Änderungen werden Szenarioversionen gesichert; fertige Ergebnisse kann die Administration lesend freigeben.",
                    "link": "/hilfe#betrieb"}, "veroeffentlicht": None}
        d = json.loads(self.datei.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or set(d) != {"entwurf", "veroeffentlicht"}:
            raise ValueError("Neuigkeitendatei ist ungültig")
        entwurf(d["entwurf"])
        v = d["veroeffentlicht"]
        if v is not None:
            if not isinstance(v, dict) or set(v) != {"titel", "text", "link", "id", "zeit"}:
                raise ValueError("Veröffentlichung ist ungültig")
            entwurf({k: v[k] for k in ("titel", "text", "link")})
            if not isinstance(v["id"], str) or not isinstance(v["zeit"], str):
                raise ValueError("Veröffentlichungskennung ist ungültig")
        return d

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    def speichern(self, inhalt, erwartet, aktion):
        inhalt = entwurf(inhalt)
        if aktion not in ("entwurf", "veroeffentlichen", "zurueckziehen"):
            raise ValueError("Unbekannte Neuigkeitenaktion")
        with profile._sperre:
            d = self._lesen()
            if profile.revision(d) != erwartet:
                raise profile.Konflikt("Neuigkeiten wurden inzwischen geändert; bitte neu laden")
            d = copy.deepcopy(d)
            d["entwurf"] = inhalt
            if aktion == "veroeffentlichen":
                d["veroeffentlicht"] = {**inhalt, "id": uuid.uuid4().hex,
                    "zeit": datetime.now(timezone.utc).isoformat()}
            elif aktion == "zurueckziehen":
                d["veroeffentlicht"] = None
            self.datei.parent.mkdir(parents=True, exist_ok=True)
            fd, name = tempfile.mkstemp(prefix=".neuigkeiten-", dir=self.datei.parent)
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(d, f, ensure_ascii=False, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(name, self.datei)
            finally:
                Path(name).unlink(missing_ok=True)
            return d
