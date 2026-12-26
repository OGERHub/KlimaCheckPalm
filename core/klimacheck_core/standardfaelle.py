"""Standardfälle für den Einstieg (ADR 0006, Festlegung 07.12.2026).

Ein Standardfall ist eine benannte Vorgabe auf dem vollen PALM-Katalog: Rechenart, Ausgabestufe und
-intervall sowie Pflichtangaben. Gewählt wird er mit dem PALM-Parameter ``standard_case`` im Fallrezept;
``anwenden`` schreibt die Vorgaben ausdrücklich in die PALM-Parameter, damit das Rezept ohne Nachschlagen
nachvollziehbar bleibt. Eigene Werte im Rezept gehen den Vorgaben vor.

„Volle Physik“ ist die LES-Vorlage von validation/palm/les_tag/fall_bauen.py (P3D): Offline-Nesting mit
Turbulenzgenerator, Strahlung mit Reflexionen und Raytracing, Land- und Stadtoberfläche, Pflanzenmodell mit
Transpiration, Biometeorologie; ohne Wolkenphysik. Aufstellung in ADR 0006.
"""
from __future__ import annotations

from .meldungen import Meldung

FAELLE = {
    # Schülerlabor: Oberflächenmodus wie bisher
    "school_lab": dict(modus="oberflaeche", palm={"output_level": "minimal", "output_interval_s": 3600},
                       pflicht=(), kronen_pflicht=False, hinweise=()),
    # Klimaanpassung Stadt (KAM-Schulhof, Liebig): volle Physik; Pflanzenmodell nur mit Kronen
    "urban_adaptation": dict(modus="les", palm={"output_level": "standard", "output_interval_s": 3600},
                             pflicht=(), kronen_pflicht=False, hinweise=()),
    # Bestandsklima Wald (MOF): volle Physik; Bodenfeuchte als statischer Startwert aus der Messung, von Hand
    # als acht Schichtwerte; ohne Kronen kein Wald. PALM rechnet die Kronentranspiration mit fester
    # Bodenfeuchte (plant_canopy_model_mod.f90 Z. 334–336), deshalb der Hinweis im Bauprotokoll.
    "forest_stand": dict(modus="les", palm={"output_level": "standard", "output_interval_s": 3600},
                         pflicht=("soil_moisture",), kronen_pflicht=True,
                         hinweise=("pcm_transpiration_fixed_soil_moisture",)),
    # Experte: keine Vorgaben
    "expert": dict(modus=None, palm={}, pflicht=(), kronen_pflicht=False, hinweise=()),
}


# In welchen Arbeitsabläufen der Weboberfläche ein Standardfall wählbar ist (web: entdecken, unterricht,
# wissenschaft). Der Wald verlangt Bodenfeuchte-Schichtwerte aus dem PALM-Expertenmodus, deshalb nur Forschung.
ABLAEUFE = {"school_lab": ("unterricht", "wissenschaft"), "urban_adaptation": ("unterricht", "wissenschaft"),
            "forest_stand": ("wissenschaft",), "expert": ("wissenschaft",)}


def formular() -> dict:
    """Standardfälle für das Fallformular: Rechenart, Abläufe, Vorgaben und Pflichtangaben."""
    return {code: {"modus": f["modus"], "ablaeufe": list(ABLAEUFE[code]), "palm": dict(f["palm"]),
                   "pflicht": list(f["pflicht"])} for code, f in FAELLE.items()}


# Abstand der Ausgaben ohne Expertenfreigabe (ADR 0006 Punkt 4: Ausgabeintervall auch außerhalb des Expertenmodus
# einstellbar; creu 25.12.2026): bei LES 60 Minuten (Vorgabe) oder 30 Minuten. Jeder andere Wert nach
# palm_parameter.FELDER braucht das Recht palm_bearbeiten. Das Mittelungsfenster folgt dem Abstand
# (palm_parameter.ausgabe), ein eigener Wert braucht weiter das Recht.
AUSGABE_ABSTAND_FREI_S = (3600, 1800)


def ohne_freien_abstand(werte: dict | None, modus: str) -> dict:
    """PALM-Parameter ohne einen frei wählbaren Ausgabeabstand (nur LES, AUSGABE_ABSTAND_FREI_S). Ein Mittelungsfenster
    gleich diesem Abstand ist kein eigener Wert und entfällt mit ihm (Prüfbericht C11a, creu 25.12.2026); ein
    abweichendes bleibt und braucht weiter die Expertenfreigabe."""
    w = dict(werte or {})
    if modus == "les" and w.get("output_interval_s") in AUSGABE_ABSTAND_FREI_S:
        abstand = w.pop("output_interval_s")
        if w.get("averaging_interval_s") == abstand:
            del w["averaging_interval_s"]
    return w


def eingabe_ohne_freigabe(werte: dict | None, ablauf: str, modus: str) -> bool:
    """Eingabe des Formulars: True, wenn die PALM-Parameter ohne Expertenfreigabe zulässig sind, also leer sind oder
    nur einen im Ablauf wählbaren Standardfall (nicht „expert“) und bei LES einen freien Ausgabeabstand enthalten.
    Der freie Ausgabeabstand gilt nur noch in der Stufe Forschung, Ablauf wissenschaft (Teil 4a-C D4, creu 25.12.2026)."""
    rest = ohne_freien_abstand(werte, modus) if ablauf == "wissenschaft" else dict(werte or {})
    return not rest or (rest.get("standard_case") != "expert" and nur_standardfall(rest, ablauf))


def rezept_freigabe_noetig(rechnung: dict) -> bool:
    """Gespeichertes Rezept: True, wenn Bearbeiten, Bau oder Start die Expertenfreigabe brauchen (RANS oder PALM-
    Parameter über die aufgelösten Vorgaben von school_lab oder urban_adaptation und den freien Ausgabeabstand
    hinaus). Dieselbe Regel für Server und Oberfläche (speicher.fall_rezept liefert sie als palm_freigabe)."""
    modus = rechnung["modus"]
    if modus == "rans":
        return True
    palm = rechnung.get("palm") or {}
    rest = ohne_freien_abstand(palm, modus)
    code = palm.get("standard_case")
    standard = code in ("school_lab", "urban_adaptation") and rest == ohne_freien_abstand(
        {"standard_case": code, **FAELLE[code]["palm"]}, modus)
    return bool(rest) and not standard


def nur_standardfall(werte: dict | None, ablauf: str) -> bool:
    """True, wenn die PALM-Parameter nur einen im Ablauf wählbaren Standardfall enthalten."""
    return bool(werte) and set(werte) == {"standard_case"} and ablauf in ABLAEUFE.get(werte["standard_case"], ())


def anwenden(werte: dict, modus: str) -> dict:
    """PALM-Parameter mit den Vorgaben des gewählten Standardfalls; ohne standard_case unverändert."""
    code = werte.get("standard_case")
    if code is None:
        return dict(werte)
    fall = FAELLE.get(code)
    if fall is None or (fall["modus"] is not None and fall["modus"] != modus):
        raise Meldung("msg.case_recipe.standard_case_invalid",
                      f"Standardfall {code} gibt es nicht oder passt nicht zur Rechenart {modus}",
                      standard_case=str(code), mode=modus)
    fehlt = [p for p in fall["pflicht"] if p not in werte]
    if fehlt:
        raise Meldung("msg.case_recipe.standard_case_requires", f"Standardfall {code} verlangt {fehlt[0]}",
                      standard_case=code, parameter=fehlt[0])
    return {**fall["palm"], **werte}


def bericht(werte: dict) -> dict | None:
    """Standardfall für das Bauprotokoll: Code, Pflicht zu Kronen, Hinweise."""
    code = werte.get("standard_case")
    if code is None:
        return None
    f = FAELLE[code]
    return {"code": code, "kronen_pflicht": f["kronen_pflicht"], "hinweise": list(f["hinweise"])}
