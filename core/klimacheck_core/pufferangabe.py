"""Puffer und Generatorkorrektur eines gebauten Laufs für Ergebnisse, Laufliste und Bericht (Auftrag „Ein Formular“
Teil 3 B, creu 25.12.2026). Nur lesen: aus fall.json, keine Rechenregel.

- Karte: „verkleinert“ (pufferart gleichmaessig, Karte „Maximal verkleinert“), „literatur“ (pufferart wind, Karte
  „Nach Literatur“) oder „vorher“ (Fall vor der Pufferart: Puffer nach Wind, Faktor aus fall.json).
- Stufe: der Faktor des Falls (puffer_faktor): N Haushöhen bei „verkleinert“, F bei „literatur“.
- Schmalste Seite: gerechnete Zellen je Seite (fall.json puffer.zellen, nach der FFT-Anpassung) mal Zellweite dx_m,
  in Metern und Haushöhen (h_max_m); Risiko wie in der Vorschau (fft_vorschau.risiko).
- Generatorkorrektur: eine LES ohne die Korrektur stg_seed_separable_filter (palm_quelltext) rechnet tagsüber
  deutlich länger; nur dann ein Hinweis.
"""
from __future__ import annotations

from .domain import SEITEN

GRUND_GENERATOR = "stg_seed_separable_filter"     # palm_quelltext.GRUND_SEED (ohne Import der Quelltextprüfung)
GRUNDE_RAND = ("stg_west_boundary_v", "nesting_offl_south_q_p")   # palm_quelltext.GRUND_WEST_V, GRUND_SUED_Q


def angabe(fj: dict) -> dict | None:
    """Karte, Stufe und schmalste Seite einer gebauten LES; None ohne LES oder ohne Pufferangabe."""
    from .fft_vorschau import risiko
    if not isinstance(fj, dict) or fj.get("modus") != "les":
        return None
    zellen = (fj.get("puffer") or {}).get("zellen") if isinstance(fj.get("puffer"), dict) else None
    dx, hm = fj.get("dx_m"), fj.get("h_max_m")
    if not isinstance(zellen, dict) or not all(isinstance(zellen.get(s), int) for s in SEITEN) \
            or not isinstance(dx, (int, float)) or dx <= 0:
        return None
    art = fj.get("pufferart")
    karte = {"gleichmaessig": "verkleinert", "wind": "literatur"}.get(art, "vorher")
    seite = min(SEITEN, key=lambda s: zellen[s])
    m = zellen[seite] * dx
    h = m / hm if isinstance(hm, (int, float)) and hm > 0 else None
    # Wunschbreite je Seite (vor der FFT-Anpassung): windregel.puffer_seiten; ältere Fälle: gerechnete Zellen
    wunsch = (fj.get("windregel") or {}).get("puffer_seiten") if isinstance(fj.get("windregel"), dict) else None
    gewuenscht = {s: (wunsch[s]["breite_m"] / dx if isinstance(wunsch, dict) and isinstance(wunsch.get(s), dict)
                      and isinstance(wunsch[s].get("breite_m"), (int, float)) else zellen[s]) for s in SEITEN}
    return {"karte": karte, "stufe": fj.get("puffer_faktor"),
            "schmalste_seite": {"seite": seite, "m": round(m, 3), "haushoehen": None if h is None else round(h, 3)},
            "risiko": bool(h is not None and risiko({s: {"zellen": zellen[s]} for s in SEITEN}, gewuenscht, dx, hm))}


def verschieden(a: dict | None, b: dict | None) -> bool:
    """Zwei Läufe mit verschiedenem Puffer: andere Karte, andere Stufe oder eine andere schmalste Seite (Meter)."""
    if a is None or b is None:
        return False
    return (a["karte"] != b["karte"] or a["stufe"] != b["stufe"]
            or abs(a["schmalste_seite"]["m"] - b["schmalste_seite"]["m"]) > 1e-6)


def _korrektur_fehlt(fj: dict, grund: str) -> bool:
    if not isinstance(fj, dict) or fj.get("modus") != "les":
        return False
    eintraege = fj.get("palm_quelltext") if isinstance(fj.get("palm_quelltext"), list) else []
    return not any(isinstance(e, dict) and e.get("grund") == grund for e in eintraege)


def generator_korrektur_fehlt(fj: dict) -> bool:
    """LES ohne die Korrektur des Turbulenzgenerators (palm_quelltext in fall.json ohne GRUND_GENERATOR)."""
    return _korrektur_fehlt(fj, GRUND_GENERATOR)


def randkorrektur_fehlt(fj: dict) -> bool:
    """LES ohne eine der Korrekturen der PALM-Randfehler (creu 25.12.2026, von den PALM-Entwicklern nicht bestätigt):
    v am Westrand (stg_main) und Feuchte am Südrand (nesting_offl_bc). Jede LES von KlimaCheck rechnet mit
    Offline-Nesting und Turbulenzgenerator (fall_bauen.P3D: nesting_offl_parameters, stg_par)."""
    return any(_korrektur_fehlt(fj, g) for g in GRUNDE_RAND)


def rand(fj: dict) -> dict | None:
    """Schmaler Rand einer gebauten Oberflächenrechnung (fall.json rand_oberflaeche, creu 25.12.2026, Teil 4a-B):
    Rasen und vorhandene Umgebung je Seite in m; None ohne diese Angabe (LES, RANS, ältere Oberflächenrechnungen)."""
    r = fj.get("rand_oberflaeche") if isinstance(fj, dict) and fj.get("modus") == "oberflaeche" else None
    if not isinstance(r, dict) or not all(isinstance((r.get(k) or {}).get(s), (int, float))
                                          for k in ("rasen_m", "umgebung_m") for s in SEITEN):
        return None
    return {"rasen_m": {s: float(r["rasen_m"][s]) for s in SEITEN},
            "umgebung_m": {s: float(r["umgebung_m"][s]) for s in SEITEN}}


def oberflaeche_mit_windpuffer(fj: dict) -> bool:
    """Oberflächenrechnung mit Windpuffer (vor dem schmalen Rand gebaut, oder Vergleichsrechnung)."""
    return isinstance(fj, dict) and fj.get("modus") == "oberflaeche" and rand(fj) is None
