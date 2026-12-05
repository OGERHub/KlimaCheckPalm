"""Prüfung der Lernschritte durch dieselben Profilregeln wie die Oberfläche."""
from __future__ import annotations

from . import profile


def hinweise(p: dict, pfad: dict, *, paar_fehler, beobachtungen: bool,
             darf_kartieren=True, darf_planen=True) -> list[dict]:
    u = p["unterricht"]
    erlaubt = {
        "ansehen": True,
        "planen": darf_planen and profile.hat(p, "rechnen"),
        "baum": (darf_kartieren and profile.hat(p, "szenarien_bearbeiten")
                 and profile.auswahl(p, "werkzeuge", "baum")
                 and (u["baumvorlagen"] is None or any(
                     b["massnahme"]["typ"] == "baum" for b in u["baumvorlagen"]))),
        "rechteck": (darf_kartieren and profile.hat(p, "szenarien_bearbeiten")
                      and profile.auswahl(p, "werkzeuge", "belag")
                      and profile.auswahl(p, "materialien", "rasen")),
        "vergleichen": paar_fehler is None and (u["auswertungen"] is None or bool(u["auswertungen"])),
        "messen": beobachtungen and any(profile.groesse_erlaubt(p, g) for g in ("tsurf", "ta2m")),
    }
    return [{"schritt": s["titel"], "aktion": a, "grund": (paar_fehler or a) if a == "vergleichen" else a}
            for s in pfad["schritte"] for a in s["aktionen"] if not erlaubt[a]]
