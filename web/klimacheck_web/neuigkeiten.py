"""Redaktionelle In-App-Hinweise; Entwurf und Veröffentlichung bleiben getrennt."""
from __future__ import annotations

import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import tempfile
import uuid

from klimacheck_core.meldungen import Meldung

from . import profile, sprachmodul


def entwurf(d):
    if not isinstance(d, dict) or set(d) != {"titel", "text", "link"}:
        raise Meldung("msg.news.fields_required", "Neuigkeit benötigt Titel, Text und Hilfelink")
    for k, grenze in (("titel", 160), ("text", 12000), ("link", 160)):
        feld = {"titel": "news.title", "text": "news.text", "link": "news.link"}[k]
        if not isinstance(d[k], str):
            raise Meldung("msg.common.text_required", "Ungültige Neuigkeit: " + k, field=feld)
        if len(d[k]) > grenze:
            raise Meldung("msg.common.too_long", "Ungültige Neuigkeit: " + k, field=feld, max_length=grenze)
    for k, feld in (("titel", "news.title"), ("text", "news.text")):
        if not d[k].strip():
            raise Meldung("msg.common.field_required", "Titel und Text dürfen nicht leer sein", field=feld)
    # Ausschließlich lokale Hilfe, keine fremden Seiten oder ausführbaren URLs.
    import re
    if d["link"] and not re.fullmatch(r"/hilfe(?:#[a-z0-9_-]+)?", d["link"]):
        raise Meldung("msg.news.help_link_invalid", "Hilfelink muss auf /hilfe oder einen Hilfeabschnitt verweisen")
    return {k: v.strip() for k, v in d.items()}


class Neuigkeiten:
    def __init__(self, datei: Path):
        self.datei = datei

    def _lesen(self):
        if not self.datei.exists():
            return {"entwurf": self._vorlage(), "veroeffentlicht": None}
        try:
            return self._gespeichert()
        except (OSError, ValueError) as e:
            diagnose = e.code + ": " + str(e.params) if isinstance(e, Meldung) else str(e)
            raise Meldung("msg.news.file_invalid", "Neuigkeitendatei ist ungültig",
                          nur_protokoll={"diagnostic_detail": diagnose}) from e

    def _gespeichert(self):
        d = json.loads(self.datei.read_text(encoding="utf-8"))
        if not isinstance(d, dict) or set(d) != {"entwurf", "veroeffentlicht"}:
            raise ValueError("Expected draft and publication in the news file")
        entwurf(d["entwurf"])
        v = d["veroeffentlicht"]
        if v is not None:
            if not isinstance(v, dict) or set(v) != {"titel", "text", "link", "id", "zeit"}:
                raise ValueError("Invalid news publication fields")
            entwurf({k: v[k] for k in ("titel", "text", "link")})
            if not isinstance(v["id"], str) or not isinstance(v["zeit"], str):
                raise ValueError("Expected text for the publication ID and timestamp")
        return d

    def lesen(self):
        with profile._sperre:
            return self._lesen()

    @staticmethod
    def _vorlage(sprache="de"):
        return {"titel": sprachmodul.text("ui.news.initial_title", sprache=sprache),
                "text": sprachmodul.text("ui.news.initial_text", sprache=sprache), "link": "/hilfe#betrieb"}

    def editor(self, sprache):
        with profile._sperre:
            d = self._lesen()
            revision = profile.revision(d)
            if not self.datei.exists():
                d["entwurf"] = self._vorlage(sprache)
            return {"konfiguration": d, "revision": revision}

    def speichern(self, inhalt, erwartet, aktion):
        inhalt = entwurf(inhalt)
        if aktion not in ("entwurf", "veroeffentlichen", "zurueckziehen"):
            raise Meldung("msg.news.action_unknown", "Unbekannte Neuigkeitenaktion", action=aktion)
        with profile._sperre:
            d = self._lesen()
            if profile.revision(d) != erwartet:
                raise profile.Konfliktmeldung("msg.news.changed_reload", "Neuigkeiten wurden inzwischen geändert; bitte neu laden")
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
