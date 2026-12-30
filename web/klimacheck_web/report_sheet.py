"""Collect the run sheet once and render it from the saved report data."""
from __future__ import annotations

import json
import math
from datetime import timezone
from html import escape
from pathlib import Path
from typing import get_args

from klimacheck_core import ablage, materialbestand, materialherkunft as mh, standort

from . import laufmappe, wertelisten
from .report_data import (
    ArchiveItem, JobSources, MaterialLayer, ModelAdjustment, PackageBasis, PackageField, PackageSheet, Run,
    RunSheet, SheetContext, SheetMaterial, WeatherField, WeatherSheet,
)


REPO = Path(__file__).resolve().parents[2]
PACKAGE_FIELDS = {
    "name": "id", "titel": "title", "quelle": "method", "herkunft_hinweis": "origin",
    "gebaut": "built", "commit": "commit", "nachtrag": "addendum",
    "wasser_t": "water_temperature_c", "wasser_t_quelle": "water_temperature_source",
}
PACKAGE_DETAILS = {"lage": "location", "zellen": "cell_counts", "baeume": "tree_count",
                   "bodensaetze": "surface_assignments", "gebaeudesaetze": "building_assignments"}
PACKAGE_NOTES = {"warnungen": "warnings", "korrekturen": "corrections", "befunde": "findings"}
WEATHER_FIELDS = {"t_min": "min_temperature_c", "t_max": "max_temperature_c",
                  "rh_min": "min_humidity_pct", "rh_max": "max_humidity_pct", "wind_10m": "wind_10m_m_s",
                  "richtung": "wind_direction_deg", "z0": "roughness_m"}
SERIES_FIELDS = {"von_utc": "series_start_utc", "bis_utc": "series_end_utc", "strahlung": "radiation_forcing"}
# Druck und Vorlauf-Luft aus den Fallangaben (DECISIONS 21.12., S0-2 und S0-4)
PRESSURE = {"messreihe_mittel": "series_mean", "idealtag_1000hpa": "ideal_1000_hpa",
            # gefüllter oder angenommener Druck in den gemittelten Stunden (Punkt 2, creu 24.12.2026; Schema 6)
            "messreihe_mittel_gefuellt": "series_mean_filled", "messreihe_annahme": "series_assumed"}
SPINUP_AIR = {"extreme": "extremes", "wettergang": "weather_course"}
RADIATION = {
    "extern ab Startzeitpunkt, Vorlauf clear-sky": "external_after_start",
    "nicht verwendet (Oberflächenmodus = PALM-Vorlauf, clear-sky)": "surface_clear_sky",
    "keine in der Reihe, clear-sky": "series_without_radiation",
}
ARCHIVE_PATHS = {
    "report": "berichte/", "inputs": "lauf/", "package_snapshot": "lauf/<case_id>_paketstand/",
    "scenario_package": "szenario_paket/", "analysis": "analyse/", "manifest": "ablage.json",
    "note": "notiz.md", "raw_package": ".tar",
}
MODEL_ADJUSTMENT_REASONS = ("stg_a33_sqrt_vectorized", "stg_seed_separable_filter", "nesting_offl_corner_ghost_points",
                            "stg_west_boundary_v", "nesting_offl_south_q_p",
                            "diagnostic_2m_mixing_ratio_spacing")   # palm_quelltext.KORREKTUREN
TEXT_KEYS = (
    {f"report.sheet.basis.{key}" for key in get_args(PackageBasis)}
    | {f"report.sheet.package.{key}" for key in get_args(PackageField)}
    | {f"report.sheet.weather.{key}" for key in get_args(WeatherField)}
    | {f"report.sheet.archive.{key}" for key in get_args(ArchiveItem)}
    | {f"report.sheet.radiation.{key}" for key in RADIATION.values()}
    | {f"report.sheet.pressure.{key}" for key in PRESSURE.values()}
    | {f"report.sheet.spinup_air.{key}" for key in SPINUP_AIR.values()}
    | {"report.sheet.wind_direction.calm"}
    | {f"report.sheet.model_adjustment.{key}" for key in (
        "file", "reason", "config", "source_sha256", "sha256", *(f"reason.{r}" for r in MODEL_ADJUSTMENT_REASONS))}
    | {"report.sheet.model_adjustments"}
    | {f"report.sheet.{key}" for key in (
        "inputs", "package", "weather", "materials", "outputs", "output_files", "archive_guide",
        "field", "value", "name", "code", "origin", "palm_type", "palm_ids", "albedo", "emissivity",
        "roughness_m", "window_fraction", "leaf_area_index", "layers", "palm_default", "assumption",
        "thickness_m", "conductivity", "heat_capacity", "saturation", "field_capacity", "station",
        "origin_document", "origin_document_missing", "origin_basis.web_profile", "origin_basis.series_name",
        "origin_basis.archived_0_2",
        "weather_kind.measured_series", "weather_kind.ideal_profile", "weather_kind.unknown",
        "notes.warnings", "notes.corrections", "notes.findings", "material.package_surface",
        "material.package_building", "material.catalogue", "catalogue_reference", "material_missing",
        "layer.pavement", "layer.soil", "layer.construction", "context.job",
        "context.project_data", "context.repository", "yes", "no",
    )}
    | set(wertelisten.MATERIALIEN.values())
)


def _object(value) -> dict:
    return value if isinstance(value, dict) else {}


def _text(value) -> str | None:
    return value if isinstance(value, str) and value.strip() else None


def _number(value) -> float | None:
    return float(value) if type(value) in (int, float) and math.isfinite(value) else None


def _fields(data, names):
    return {key: data[original] for original, key in names.items() if data.get(original) not in (None, "", [], {})}


def _layers(data, building=False) -> list[MaterialLayer]:
    layers = []
    depth = 0.0
    for layer in data if isinstance(data, list) else ():
        if not isinstance(layer, dict):
            continue
        kind = "construction" if building else layer.get("art", "pavement")
        if kind not in ("construction", "soil", "pavement"):
            continue
        thickness = _number(layer.get("dicke", layer.get("dicke_m")))
        bottom = _number(layer.get("bis_m"))
        if thickness is None and bottom is not None and bottom >= depth:
            thickness = bottom - depth
        if bottom is not None:
            depth = bottom
        capacity = _number(layer.get("rho_c"))
        if capacity is None and (capacity_mj := _number(layer.get("waermespeicher_mj_m3k"))) is not None:
            capacity = capacity_mj * 1e6
        layers.append(MaterialLayer(
            kind=kind, name=_text(layer.get("material")),
            thickness_m=thickness,
            conductivity_w_m_k=_number(layer.get("lambda", layer.get("lambda_h", layer.get("waermeleitung_w_mk")))),
            heat_capacity_j_m3_k=capacity,
            saturated_water_fraction=_number(layer.get("saturation_moisture", layer.get("porenraum"))),
            field_capacity=_number(layer.get("field_capacity", layer.get("feldkapazitaet"))),
        ))
    return layers


def _package_materials(data) -> list[SheetMaterial]:
    materials = []
    for kind, field in (("package_surface", "boden"), ("package_building", "gebaeude")):
        rows = _object(data.get(field))
        for code, row in sorted(rows.items(), key=lambda pair: int(pair[0]) if pair[0].isdigit() else 0):
            if not isinstance(row, dict):
                continue
            herkunft = _text(row.get("herkunft"))
            for parameter, beleg in _object(row.get("parameter_quellen")).items():
                if not isinstance(beleg, dict):
                    continue
                teile = [str(beleg[k]) for k in ("quelle", "einheit", "geltungsbereich") if beleg.get(k)]
                if teile:
                    herkunft = (herkunft + " · " if herkunft else "") + f"{parameter}: " + "; ".join(teile)
            materials.append(SheetMaterial(
                kind=kind, code=code, name=_text(row.get("name")) or code, origin=herkunft,
                palm_ids={key: row[key] for key in ("soil_type", "vegetation_type", "pavement_type", "water_type")
                          if type(row.get(key)) is int},
                albedo=_number(row.get("albedo")), emissivity=_number(row.get("emissivity")),
                roughness_m=_number(row.get("z0")), window_fraction=_number(row.get("fenster")),
                layers=_layers(row.get("schichten"), building=field == "gebaeude"),
            ))
    return materials


def _catalogue_materials(catalogue, values, names):
    materials = []
    for code, row in _object(catalogue.get("materialien")).items():
        name = row["name"]
        if names is not None and name not in names:
            continue
        data = _object(_object(values.get("materialien")).get(name))
        layers = data.get("schichten") or ([{**data["boden"], "art": "soil"}] if isinstance(data.get("boden"), dict) else [])
        materials.append(SheetMaterial(
            kind="catalogue", code=code, name=name, origin=_text(values.get("quelle")),
            palm_type=_text(data.get("palm_name")) or _text(row.get("palm_name")),
            palm_ids={key: value for key, value in _object(row.get("palm")).items() if type(value) is int},
            assumption=row.get("annahme") is True, albedo=_number(data.get("albedo")),
            emissivity=_number(data.get("emissivitaet")), roughness_m=_number(data.get("z0_m")),
            leaf_area_index=_number(data.get("lai")), layers=_layers(layers),
        ))
    return materials


def collect_sheet(sources: JobSources, run: Run) -> RunSheet:
    job, case_id = sources.job, run.case_id
    build = json.loads((job / run.case.source.path).read_text(encoding="utf-8"))
    package_path = laufmappe.paketordner(job, case_id, build)
    data_root = (laufmappe._daten(package_path) or ablage.wurzel()).resolve()
    package_ref = laufmappe.paketbezug(job, case_id, build, daten=data_root)

    def read(path: Path, context: SheetContext, root: Path, *, plain=False, expected=None):
        if not path.is_file() or not path.resolve().is_relative_to(root):
            return None if plain else {}
        source = sources.reference(path, context, root)
        if expected and source.sha256 != expected:
            raise ValueError(f"SHA-256 does not match the recorded run input: {source.path}")
        try:
            text = path.read_text(encoding="utf-8", errors="replace" if plain else "strict")
            return text if plain else _object(json.loads(text))
        except (UnicodeError, ValueError):
            return {}

    package_fields, notes, materials = {}, {}, []
    if package_ref.ordner is not None:
        folder = package_ref.ordner.resolve()
        context, root = ("job", job) if folder.is_relative_to(job) else ("project_data", data_root)
        recipe = read(folder / "rezept.json", context, root)
        package_report = read(folder / "bericht.json", context, root)
        package_fields = {**_fields(recipe, PACKAGE_FIELDS), **_fields(package_report, PACKAGE_DETAILS)}
        package_name = mh.paketname_lesen(folder)
        # Das Feld „ENVI-met-Modell“ nur bei KAM-Paketen; sonst Herkunft ohne ENVI-met (materialherkunft, 26.12.2026)
        if (model := _text(recipe.get("inx"))) and mh.ist_kam(package_name):
            package_fields["envimet_model"] = Path(model).name
        if isinstance(recipe.get("listen"), list):
            package_fields["parameter_files"] = [Path(path).name for path in recipe["listen"] if isinstance(path, str)]
        notes = {key: package_report[original] for original, key in PACKAGE_NOTES.items()
                 if type(package_report.get(original)) in (int, list)}
        package_materials = read(folder / "materialien.json", context, root, expected=package_ref.material_sha256)
        materials = _package_materials(mh.anzeige("materialien", package_materials, package_name))
    build_time = package_ref.bauzeit.astimezone(timezone.utc) if package_ref.bauzeit else None
    package = PackageSheet(basis=package_ref.art, build_time_utc=build_time, fields=package_fields, notes=notes)

    weather_data = read(job / f"{case_id}_antrieb.json", "job", job)
    weather = WeatherSheet(kind="unknown", name=run.case.forcing_name, fields=_fields(
        _object(weather_data.get("werte")) | _object(build.get("antrieb")), WEATHER_FIELDS))
    wetter_werte = _object(weather_data.get("werte")) | _object(build.get("antrieb"))
    if "richtung" in wetter_werte and wetter_werte["richtung"] is None and wetter_werte.get("wind_10m") == 0:
        weather.fields["wind_direction_deg"] = "calm"      # Windstille ohne Richtung (W2): Wort statt Zahl
    else:
        # Windrichtung geografisch (fall.json richtung_geografisch); die Richtung des Antriebs gilt im Modellrahmen
        # und steht nur zusätzlich, so beschriftet; alte Fälle ohne geografische Angabe nur als Modellrichtung
        # (creu 28.12.2026)
        modell = weather.fields.pop("wind_direction_deg", None)
        if (geo := _number(build.get("richtung_geografisch"))) is not None:
            weather.fields["wind_direction_deg"] = geo
        if modell is not None:
            weather.fields["wind_direction_model_deg"] = modell
    series = _object(build.get("antrieb_reihe"))
    series_path = job / f"{case_id}_antrieb_reihe.json"
    if series or series_path.is_file() or (run.case_recipe and run.case_recipe.forcing_kind == "series"):
        weather.kind = "measured_series"
        data = read(series_path, "job", job, expected=series.get("sha256"))
        weather.station = _text(data.get("station"))
        weather.fields.update(_fields(series, SERIES_FIELDS))
        if radiation := _text(weather.fields.get("radiation_forcing")):
            weather.fields["radiation_forcing"] = RADIATION.get(radiation, radiation)
        if (wind := _number(data.get("wind_min"))) is not None:
            weather.fields["minimum_wind_m_s"] = wind
        profile = read(job / f"{case_id}_webprofil.json", "job", job)
        series_id = _text(_object(profile.get("einstellungen")).get("antrieb_reihe"))
        source_path, weather.origin_basis = laufmappe.reihenquelle(data_root, series_id, _text(build.get("antrieb_name")) or "")
        if source_path is not None:
            sources.reference(source_path, "project_data", data_root)
            weather.origin_text = read(source_path.parent / "HERKUNFT.md", "project_data", data_root, plain=True)
    elif weather.fields or run.case.forcing_name or run.case_recipe is not None:
        weather.kind = "ideal_profile"
    druck, vorlauf = _object(build.get("druck")), _object(build.get("vorlauf_luft"))
    if (p := _number(druck.get("p_boden_pa"))) is not None:
        weather.fields["surface_pressure_hpa"] = round(p / 100.0, 2)
    if (quelle := _text(druck.get("quelle"))) in PRESSURE:
        weather.fields["pressure_source"] = PRESSURE[quelle]
    for key, field in (("stunden", "pressure_hours"), ("stunden_gefuellt", "pressure_filled_hours"),
                       ("stunden_angenommen", "pressure_assumed_hours")):
        if (wert := _number(druck.get(key))) is not None:
            weather.fields[field] = wert
    if (verfahren := _text(vorlauf.get("verfahren"))) in SPINUP_AIR:
        weather.fields["spinup_air_method"] = SPINUP_AIR[verfahren]
        for key, field in (("formel_t_min_c", "spinup_air_min_c"), ("formel_t_max_c", "spinup_air_max_c"),
                           ("abweichung_mittel_k", "spinup_air_mean_deviation_k"),
                           ("abweichung_max_k", "spinup_air_max_deviation_k")):
            if (wert := _number(vorlauf.get(key))) is not None:
                weather.fields[field] = wert
        if zeit := _text(vorlauf.get("abweichung_max_ortszeit")):
            weather.fields["spinup_air_max_deviation_local_time"] = zeit

    scenario = read(job / f"{case_id}_szenario.json", "job", job)
    interventions = scenario.get("massnahmen")
    names = set()
    if isinstance(interventions, list):
        names = {name for item in interventions if isinstance(item, dict)
                 and (name := _text(item.get("material"))) is not None}
    if names:
        # Kennungen katalog:<code> und paket:<code> wie szenario._code auflösen (creu 28.12.2026): Katalogcode ->
        # Katalogname; Paketcodes stehen schon unter den Paketmaterialien; Namen ohne Kennung wie bisher
        from klimacheck_core import szenario as _szenario
        from klimacheck_core.meldungen import Meldung as _Meldung
        katalog_codes = standort.lade_katalog()
        paket_boden = _object(_object(package_materials).get("boden")) if package_ref.ordner is not None else {}
        aufgeloest = set()
        for name in names:
            if not name.startswith(("katalog:", "paket:")):
                aufgeloest.add(name)
                continue
            try:
                code = str(_szenario._code(katalog_codes, name, paket_boden))
            except _Meldung:
                aufgeloest.add(name)                      # nicht auflösbar: bleibt ungefunden wie bisher
                continue
            if name.startswith("katalog:"):
                aufgeloest.add(katalog_codes["materialien"][code]["name"])
        names = aufgeloest
    if names or (package_ref.ordner is not None and not materials):
        if standort.KATALOG.is_file() and standort.KATALOG.resolve().is_relative_to(REPO):
            sources.reference(standort.KATALOG, "repository", REPO)
        if materialbestand.OFFEN.is_file() and materialbestand.OFFEN.resolve().is_relative_to(REPO):
            sources.reference(materialbestand.OFFEN, "repository", REPO)
        catalogue = standort.lade_katalog()
        values = materialbestand.oberflaechen(catalogue)
        materials += _catalogue_materials(catalogue, values, names or None)
    adjustments = []
    for entry in build.get("palm_quelltext") or []:   # PALM-Quelltextkorrektur (creu 24.12.2026)
        if not isinstance(entry, dict) or entry.get("grund") not in MODEL_ADJUSTMENT_REASONS:
            continue
        path = job / str(entry.get("datei"))
        if path.is_file() and path.resolve().is_relative_to(job):
            if sources.reference(path, "job", job).sha256 != entry.get("sha256"):
                raise ValueError(f"SHA-256 does not match the recorded model adjustment: {entry.get('datei')}")
        adjustments.append(ModelAdjustment(file=str(entry["datei"]), reason=entry["grund"],
                                           config=_text(entry.get("palm_konfiguration")),
                                           source_sha256=entry["quelle_sha256"], sha256=entry["sha256"]))
    files = [p.relative_to(job).as_posix() for p in sorted((job / "OUTPUT").glob(f"{case_id}_*.nc"))
             if p.is_file() and p.resolve().is_relative_to(job)]
    return RunSheet(package=package, weather=weather, materials=materials, output_files=files,
                    archive_contents=list(ARCHIVE_PATHS), sources=[source for _, _, source in sources.references.values()],
                    model_adjustments=adjustments)


def render_sheet(sheet: RunSheet, language: str, text, number) -> str:
    def label(key):
        return text(f"report.sheet.{key}")

    def display(value):
        if isinstance(value, bool):
            return label("yes" if value else "no")
        if isinstance(value, float):
            return number(value)
        if isinstance(value, (dict, list)):
            return escape(json.dumps(value, ensure_ascii=False))
        return escape(str(value))

    def table(headers, rows):
        return ("<table><thead><tr>" + "".join(f"<th>{label(h)}</th>" for h in headers) + "</tr></thead><tbody>"
                + "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
                + "</tbody></table>")

    def fields(section, data):
        rows = []
        for key, value in data.items():
            codes = {"radiation_forcing": ("radiation", RADIATION.values()), "pressure_source": ("pressure", PRESSURE.values()),
                     "spinup_air_method": ("spinup_air", SPINUP_AIR.values()),
                     "wind_direction_deg": ("wind_direction", ("calm",))}.get(key)
            formatted = label(f"{codes[0]}.{value}") if codes and value in codes[1] else display(value)
            rows.append((label(f"{section}.{key}"), formatted))
        return table(("field", "value"), rows) if rows else ""

    def layers(material):
        lines = []
        for layer in material.layers:
            values = [label(f"layer.{layer.kind}")]
            if layer.name is not None:
                values.append(escape(layer.name))
            for key, value in (("thickness_m", layer.thickness_m), ("conductivity", layer.conductivity_w_m_k),
                               ("heat_capacity", layer.heat_capacity_j_m3_k), ("saturation", layer.saturated_water_fraction),
                               ("field_capacity", layer.field_capacity)):
                if value is not None:
                    values.append(f"{label(key)} {number(value)}")
            lines.append(" · ".join(values))
        if lines:
            return "<br>".join(lines)
        return "–" if material.kind == "catalogue" else label("palm_default")

    package, weather = sheet.package, sheet.weather
    parts = [f'<section id="run-sheet-inputs"><h2>{label("inputs")}</h2><h3>{label("package")}</h3>',
             f'<p>{label(f"basis.{package.basis}")}'
             + (f" <time>{package.build_time_utc.isoformat()}</time>" if package.build_time_utc else "") + "</p>",
             fields("package", package.fields)]
    for key, value in package.notes.items():
        if isinstance(value, list) and value:
            parts.append(f'<details><summary>{label(f"notes.{key}")} ({len(value)})</summary><ul>'
                         + "".join(f"<li>{display(item)}</li>" for item in value) + "</ul></details>")
        elif isinstance(value, int):
            parts.append(f'<p>{label(f"notes.{key}")} · {value}</p>')
    weather_heading = label(f"weather_kind.{weather.kind}")
    parts.extend((f'<h3>{label("weather")}</h3><p>{weather_heading}'
                  + (f" · <code>{escape(weather.name)}</code>" if weather.name else "") + "</p>",
                  fields("weather", weather.fields)))
    if weather.station is not None:
        parts.append(f'<p>{label("station")} · {escape(weather.station)}</p>')
    if weather.origin_basis:
        parts.append(f'<p>{label(f"origin_basis.{weather.origin_basis}")}</p>')
    if weather.origin_text is not None:
        parts.append(f'<details><summary>{label("origin_document")}</summary><pre style="white-space:pre-wrap">'
                     + escape(weather.origin_text) + "</pre></details>")
    elif weather.kind == "measured_series":
        parts.append(f'<p>{label("origin_document_missing")}</p>')
    if sheet.model_adjustments:                      # Modellanpassung, kein Warnhinweis (creu 24.12.2026)
        parts.extend((f'<h3>{label("model_adjustments")}</h3>',
                      table(("model_adjustment.file", "model_adjustment.reason", "model_adjustment.config",
                             "model_adjustment.source_sha256", "model_adjustment.sha256"),
                            ((f"<code>{escape(a.file)}</code>", label(f"model_adjustment.reason.{a.reason}"),
                              escape(a.config or "–"), f"<code>{a.source_sha256}</code>", f"<code>{a.sha256}</code>")
                             for a in sheet.model_adjustments))))
    parts.append(f'</section><section id="run-sheet-materials"><h2>{label("materials")}</h2>')
    if not sheet.materials:
        parts.append(f'<p>{label("material_missing")}</p>')
    for kind in ("package_surface", "package_building", "catalogue"):
        group = [m for m in sheet.materials if m.kind == kind]
        if not group:
            continue
        parts.append(f'<h3>{label(f"material.{kind}")}</h3>')
        if kind == "catalogue":
            parts.append(f'<p>{label("catalogue_reference")}</p>')
        rows = []
        for m in group:
            name = wertelisten.materialname(m.name, language) if kind == "catalogue" else m.name
            default = "–" if kind == "catalogue" else label("palm_default")
            rows.append((escape(m.code), escape(name) + (f' ({label("assumption")})' if m.assumption else ""),
                         # gebildete Herkunftsteile in der Sprache des Berichts (materialherkunft, 26.12.2026)
                         escape((mh.uebersetzt(m.origin, language) if kind != "catalogue" else m.origin) or ""),
                         escape(m.palm_type or ""),
                         "<br>".join(f"{escape(k)} · {v}" for k, v in m.palm_ids.items()),
                         *(number(value) if value is not None else default
                           for value in (m.albedo, m.emissivity, m.roughness_m)),
                         number(m.window_fraction) if m.window_fraction is not None else "–",
                         number(m.leaf_area_index) if m.leaf_area_index is not None else "–", layers(m)))
        parts.append(table(("code", "name", "origin", "palm_type", "palm_ids", "albedo", "emissivity",
                            "roughness_m", "window_fraction", "leaf_area_index", "layers"), rows))
    parts.append(f'</section><section id="run-sheet-outputs"><h2>{label("outputs")}</h2>')
    if sheet.output_files:
        parts.append(f'<h3>{label("output_files")}</h3><ul>'
                     + "".join(f"<li><code>{escape(path)}</code></li>" for path in sheet.output_files) + "</ul>")
    parts.extend((f'<p>{label("archive_guide")}</p>',
                  table(("field", "value"), ((f"<code>{escape(ARCHIVE_PATHS[key])}</code>",
                                               label(f"archive.{key}")) for key in sheet.archive_contents)),
                  "</section>"))
    return "\n".join(parts)
