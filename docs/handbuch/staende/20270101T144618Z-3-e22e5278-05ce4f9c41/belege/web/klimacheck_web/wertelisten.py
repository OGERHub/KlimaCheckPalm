"""Geprüfte Anzeigeschlüssel für bestehende Wertelisten und ihre 1.0-Kennungen."""

from . import sprachmodul


RECHTE = {
    "materialien_bearbeiten": "permission.edit_materials",
    "szenarien_bearbeiten": "permission.edit_scenarios",
    "szenarien_loeschen": "permission.delete_scenarios",
    "importieren": "permission.import",
    "exportieren": "permission.export",
    "rechnen": "permission.run_simulations",
    "batch": "permission.manage_batches",
    "projekte_verwalten": "permission.manage_projects",
    "wetter_bearbeiten": "permission.edit_weather",
    "plaene_hochladen": "permission.upload_plans",
    "laeufe_loeschen": "permission.delete_runs",
    "diagnose": "permission.diagnostics",
    "palm_bearbeiten": "permission.palm_edit",
}

WERKZEUGE = {
    "belag": "tool.pavement",
    "vegetation_zellen": "tool.paint_vegetation",
    "baum": "tool.tree",
    "baum_entfernen": "tool.remove_tree",
    "palm_baum": "tool.palm_tree",
    "palm_baum_entfernen": "tool.remove_palm_tree",
    "fassadengruen": "tool.green_facade",
    "dachgruen": "tool.green_roof",
    "gebaeude": "tool.new_building",
    "abriss": "tool.demolition",
    "gebaeude_aendern": "tool.modify_building",
    "schattendach": "tool.shade_roof",
}

AUSWERTUNGEN = {
    "utci": "evaluation.utci",
    "pt": "evaluation.pt",
    "mrt": "evaluation.mrt",
    "ofl": "evaluation.surface_temperature",
    "luft": "evaluation.air_temperature",
    "wind": "evaluation.wind",
    "bilanz": "evaluation.energy_balance",
    "tiefe": "evaluation.soil_temperature_profile",
    "schatten": "evaluation.shade_sun_hours",
    "weitere": "evaluation.other_palm_output",
}

MATERIALIEN = {
    "granit_parktasche": "material.own:surface:granite_parking_bay.label",
    "granit_fahrbahn": "material.own:surface:granite_roadway.label",
    "pflaster_standard": "material.own:surface:default_paving.label",
    "kultisol_offen": "material.own:surface:bare_cultivated_soil.label",
    "rasen": "material.own:surface:lawn.label",
    "asphalt": "material.own:surface:asphalt.label",
    "beton": "material.own:surface:concrete.label",
    "pflaster": "material.own:surface:paving.label",
    "sand": "material.own:surface:sand.label",
    "kies": "material.own:surface:gravel.label",
    "beet": "material.own:surface:planting_bed.label",
    "gehoelz": "material.own:surface:shrubs.label",
    "wasser": "material.own:surface:water.label",
    "boden_offen": "material.own:surface:bare_soil.label",
    "tartan": "material.own:surface:tartan.label",
    "kunstrasen": "material.own:surface:artificial_turf.label",
    "tennenbelag": "material.own:surface:clay_court.label",
}


def beschriftungen(schluessel: dict[str, str], sprache: str) -> dict[str, str]:
    return {code: sprachmodul.text(key, sprache=sprache) for code, key in schluessel.items()}


def materialname(code: str, sprache: str) -> str:
    key = MATERIALIEN.get(code)
    return sprachmodul.text(key, sprache=sprache) if key else code


def baumname(gattung: str, sprache: str) -> str | None:
    key = f"species.{gattung}.name"
    return sprachmodul.laden(sprache).get(key, sprachmodul.laden("de").get(key))
