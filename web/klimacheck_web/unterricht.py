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
    # Lernpfad „Schulhof planen“ (4b-2): Ist und Plan zeigen braucht das Laufpaar, die eigene Idee Kartieren,
    # Berechnen das Rechenrecht, der Vergleich der eigenen Idee beides
    erlaubt.update(ist_zeigen=paar_fehler is None, plan_zeigen=paar_fehler is None,
                   idee=darf_kartieren and profile.hat(p, "szenarien_bearbeiten"),
                   berechnen=darf_planen and profile.hat(p, "rechnen"))
    erlaubt.update(idee_ist=erlaubt["vergleichen"] and erlaubt["berechnen"],
                   idee_plan=erlaubt["vergleichen"] and erlaubt["berechnen"])
    paarig = ("vergleichen", "ist_zeigen", "plan_zeigen", "idee_ist", "idee_plan")
    return [{"schritt": s["titel"], "aktion": a, "grund": (paar_fehler or a) if a in paarig else a}
            for s in pfad["schritte"] for a in s["aktionen"] if not erlaubt[a]]
