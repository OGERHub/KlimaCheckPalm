"""Ortszeit eines Falls (Entscheidung creu 24.12.2026, Korrekturen nach externer Prüfung, Punkt 7).

utc_versatz neuer Rezepte ist nicht fest vorbelegt: Er folgt aus der Zeitzone des Standortpakets (paket.json
„zeitzone“, IANA-Name wie Europe/Berlin) und dem Lauftag, als Versatz um 12 Uhr Ortszeit (zoneinfo). Eine Funktion
für alle Wege (Formular, Hauptseite, Batch samt Laufzeitschätzung, Projektrezepte, Kopieren, Ableiten,
Kommandozeile): fallrezept.vorbereiten und speicher.fall_vorbereiten rufen versatz_fuer_fall.

- Von außen übergebener gleicher Wert: angenommen; abweichender Wert: Meldung msg.local_time.utc_offset_differs.
- Paket ohne oder mit ungültiger Zeitzone: Meldung msg.local_time.time_zone_missing / time_zone_invalid.
- Ohne Paket (Kommandozeile mit --quelle): der Wert muss angegeben sein (msg.local_time.utc_offset_required).
- Umstellungstag (Versatz um 0 Uhr und um 24 Uhr Ortszeit verschieden): Versatz von 12 Uhr, Vermerk im Fall.
- Künftige Jahre (TRY 2045): heutige Umstellungsregeln der Zeitzonendatenbank, als Annahme dokumentiert.
KlimaCheck rechnet mit ganzen Stunden (Rezeptfeld utc_versatz ganzzahlig); eine Zone mit halbem Versatz wird
mit Meldung abgelehnt.
"""
from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .meldungen import Meldung

MITTAG = time(12, 0)


def zeitzone_aus_paket(paket) -> str:
    """IANA-Zeitzone aus <paket>/paket.json; Meldung ohne oder mit ungültiger Angabe."""
    pfad = Path(paket) / "paket.json"
    if not Path(paket).exists():                     # fehlende Basis wie fallrezept.vorbereiten melden
        raise Meldung("msg.case_recipe.base_missing", "Basis des Fallrezepts fehlt")
    try:
        d = json.loads(pfad.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    zone = d.get("zeitzone") if isinstance(d, dict) else None
    if not isinstance(zone, str) or not zone.strip():
        raise Meldung("msg.local_time.time_zone_missing", "Standortpaket ohne Zeitzone (paket.json „zeitzone“)",
                      package=Path(paket).name)
    zone_pruefen(zone, Path(paket).name)
    return zone


def zone_pruefen(zone: str, paket: str | None = None) -> ZoneInfo:
    try:
        return ZoneInfo(zone)
    except (ZoneInfoNotFoundError, ValueError, TypeError):
        raise Meldung("msg.local_time.time_zone_invalid", f"Zeitzone {zone!r} unbekannt", time_zone=str(zone),
                      package=paket or "") from None


def _stunden(td: timedelta) -> float:
    return td.total_seconds() / 3600.0


def angabe(zone: str, tag) -> dict:
    """Versatz um 12 Uhr Ortszeit des Lauftags und Vermerk für Fall und Anzeige.

    Zurück: {zeitzone, utc_versatz (ganze Stunden), kuerzel (etwa MEZ, MESZ, CET), umstellungstag (bool),
    versatz_tagesbeginn, versatz_tagesende, regel}."""
    if isinstance(tag, str):
        tag = date.fromisoformat(tag)
    if isinstance(tag, datetime):
        tag = tag.date()
    z = zone_pruefen(zone)
    mittag = datetime.combine(tag, MITTAG, tzinfo=z)
    v = _stunden(mittag.utcoffset())
    if v != int(v):
        raise Meldung("msg.local_time.utc_offset_not_whole_hours", f"Zeitzone {zone}: Versatz {v:g} h keine ganze Stunde",
                      time_zone=zone, offset=v)
    beginn = _stunden(datetime.combine(tag, time(0, 0), tzinfo=z).utcoffset())
    ende = _stunden(datetime.combine(tag + timedelta(days=1), time(0, 0), tzinfo=z).utcoffset())
    kuerzel = mittag.tzname() or ""
    if zone == "Europe/Berlin":                      # deutsche Kurzform für Anzeige und Fall
        kuerzel = {"CET": "MEZ", "CEST": "MESZ"}.get(kuerzel, kuerzel)
    return {"zeitzone": zone, "utc_versatz": int(v), "kuerzel": kuerzel, "umstellungstag": beginn != ende,
            "versatz_tagesbeginn": beginn, "versatz_tagesende": ende,
            "regel": "Versatz um 12 Uhr Ortszeit des Lauftags (zoneinfo); künftige Jahre mit heutigen Umstellungsregeln"}


def text(a: dict) -> str:
    """Anzeige wie „MEZ, UTC+1“."""
    v = a["utc_versatz"]
    return f"{a['kuerzel']}, UTC{'+' if v >= 0 else '−'}{abs(v)}"


def versatz_fuer_fall(paket, tag, angegeben=None) -> dict:
    """Versatz eines neuen Rezepts: aus der Paketzeitzone (paket gesetzt) oder, ohne Paket, der angegebene Wert.

    angegeben: von außen übergebener Wert (None = keiner). Gleich: angenommen; abweichend: Meldung."""
    if paket:
        a = angabe(zeitzone_aus_paket(paket), tag)
        if angegeben is not None and angegeben != a["utc_versatz"]:
            raise Meldung("msg.local_time.utc_offset_differs",
                          f"UTC-Versatz {angegeben} widerspricht der Zeitzone {a['zeitzone']} am {tag} ({text(a)})",
                          given=angegeben, expected=a["utc_versatz"], time_zone=a["zeitzone"], date=str(tag),
                          field="simulation.utc_offset_h")
        return a
    if angegeben is None:
        raise Meldung("msg.local_time.utc_offset_required", "Ohne Standortpaket ist der UTC-Versatz Pflicht (--utc-versatz)",
                      field="simulation.utc_offset_h")
    return {"zeitzone": None, "utc_versatz": int(angegeben), "kuerzel": None, "umstellungstag": None,
            "versatz_tagesbeginn": None, "versatz_tagesende": None, "regel": "angegeben (ohne Standortpaket)"}
