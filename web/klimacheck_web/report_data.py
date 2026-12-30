"""Read checked 1.0 run inputs and assemble the versioned single-report data."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Literal

import numpy as np
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, FiniteFloat, JsonValue, ValidationError, field_validator, model_validator

from . import ergebnisse
from .bericht import sha256, statistik

from klimacheck_core import fallrezept


CASE_ID = r"^[A-Za-z0-9_]{1,80}$"
SCHEMA_VERSION = 6
DERIVED = ("theta", "wind", "utci")
EXTRA = {2: {"bio_mrt", "ta2m"}, 3: {"bio_mrt", "ta2m", *DERIVED}}
EXTRA[4] = EXTRA[3]
EXTRA[5] = EXTRA[4]
EXTRA[6] = EXTRA[5]   # Schema 6: begrenzte Strahlung im Fall (radiation_limit), Nachtrag creu 24.12.2026
# Wind- und Pufferregel (DECISIONS W2/W3, creu 23.12.2026; Schema 5): Codes aus fall.json windregel
DIRECTION_RULES = {"var": "hourly", "fix": "fixed"}
DIRECTION_REASONS = {"idealtag": "ideal_day", "reihe_ohne_richtung": "series_without_direction",
                     "richtung_vorgegeben": "direction_given", "rechenart": "simulation_mode",
                     "rezept_ohne_angabe": "recipe_without_rule",
                     # Grundsatz W2 (creu 24.12.2026): feste Richtung im Fall, Windstille ohne Richtung (Schema 6)
                     "richtung_im_fall": "direction_in_case", "windstille": "calm_without_direction"}
BUFFER_NOTES = {"windstill": "calm", "windstill_ohne_richtung": "calm_without_direction"}
BUFFER_RULES = {"stetig": "continuous", "stufig": "stepped"}
TIME_FIELDS = ("time_s", "axis_origin_utc", "timestamp_utc", "local_time_h")
TIME_UNITS = re.compile(r"^seconds?(?:\s+since\b|$)", re.IGNORECASE)
EXPLICIT_OFFSET = re.compile(
    r"(?:T|\s)\d{2}:\d{2}:\d{2}(?:\.\d+)?\s*(?:Z|UTC|[+-]\d{2}(?::?\d{2})?)$", re.IGNORECASE
)
PALM_AVERAGE = re.compile(r"\s*([\d.]+)\s+s avg\s*")
NAMELIST_AVERAGE = re.compile(r"\baveraging_interval\s*=\s*([+\-\d.eEdD]+)\s*(?=[,/$]|$)", re.IGNORECASE)
CELSIUS_UNITS = {"degree_", "degree_Celsius", "degC", "°C"}
FORCING_NAMES = {
    "heisser_tag": "hot_day",
    "heiss37_still": "hot37_calm",
    "try2015_hitze": "try2015_heat",
    "try2015_hitze_still": "try2015_heat_raw_wind",
    "try2015_spitze": "try2015_peak",
    "try2045_hitze": "try2045_heat",
    "messung_20260627": "measured_20260627",
    "steinmuehle_hitze_20260626-27": "steinmuehle_heat_20260626_27",
    "reihe_steinmuehle_hitze_20260626-27": "steinmuehle_heat_20260626_27",
}


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Source(Record):
    path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @field_validator("path")
    @classmethod
    def relative_path(cls, value: str) -> str:
        path = PurePosixPath(value)
        if not path.parts or path.is_absolute() or ".." in path.parts or "\\" in value:
            raise ValueError("Expected a path relative to the job directory")
        return value


class RadiationLimit(Record):
    """Begrenzte Strahlung der Reihenkopie (fall.json antrieb_reihe.strahlung_begrenzt, creu 24.12.2026): Anzahl
    negativer Messwerte, Stunden mit begrenztem Rechenwert, diffus über global mit Einstufung (antrieb.strahlung_pruefen).
    Fehlt in fall.json ohne Begrenzung und in älteren Fällen."""
    hours: int = Field(ge=0)
    negative: int = Field(ge=0)
    limited: int = Field(ge=1)
    diffuse_over_global: int = Field(ge=0)
    max_difference_w_m2: FiniteFloat | None
    classification: Literal["bsrn_hourly", "no_location"]
    location: Literal["station", "case"]
    minimal: int | None = Field(default=None, ge=0)
    large: int | None = Field(default=None, ge=0)
    large_max_difference_w_m2: FiniteFloat | None = None
    large_times_utc: list[str] = Field(default_factory=list, max_length=10)
    large_more: int = Field(default=0, ge=0)


class WindRule(Record):
    direction: Literal["hourly", "fixed"]
    direction_reason: Literal["ideal_day", "series_without_direction", "direction_given", "simulation_mode",
                              "recipe_without_rule", "direction_in_case", "calm_without_direction"] | None
    buffer: Literal["continuous", "stepped"]
    buffer_note: Literal["calm", "calm_without_direction"] | None
    # Pufferart (creu 25.12.2026): „uniform“ = N · h_max auf allen Seiten, nur LES; ältere Berichte ohne Angabe
    buffer_type: Literal["from_wind", "uniform"] = "from_wind"
    buffer_factor: FiniteFloat | None = None
    buffer_widths_m: dict[Literal["nord", "ost", "sued", "west"], FiniteFloat] | None = None

    @model_validator(mode="after")
    def check_reason(self):
        if (self.direction == "fixed") != (self.direction_reason is not None):
            raise ValueError("A fixed direction needs a reason, an hourly direction none")
        if self.buffer_note is not None and self.buffer != "stepped":
            raise ValueError("Only the stepped fallback buffer carries a note")
        if self.buffer_type == "uniform" and (self.buffer != "continuous" or self.buffer_factor is None
                                              or self.buffer_widths_m is None):
            raise ValueError("A uniform buffer needs the continuous rule, its factor and the widths per side")
        return self


class FftAdjustment(Record):
    """FFT-Anpassung des LES-Gitters (fall.json fft, creu 25.12.2026): Wahl, gewünschte und gerechnete Punktzahl je
    Achse und FFT-Länge (Punkte − 1); ältere Fälle ohne Angabe."""
    choice: Literal["smaller", "larger", "none"]
    steps_down: dict[Literal["x", "y"], int] | None = None
    requested_points: dict[Literal["x", "y"], int]
    computed_points: dict[Literal["x", "y"], int]
    fft_length: dict[Literal["x", "y"], int]


class PressureSolver(Record):
    """Drucklöser der LES (fall.json druckloeser, creu 28.12.2026): psolver der Namelist, Regel des Rezepts und die
    Prozesszahl des Baus; ältere Fälle, Oberfläche und RANS ohne Angabe (PALM-Vorgabe poisfft)."""
    psolver: Literal["poisfft", "poisfft_sm"]
    rule: Literal["by_processes", "fixed"]
    processes: int | None
    threshold: int


class PalmBuild(Record):
    """PALM-Fassung des Laufs (fall.json palm_fassung, creu 25.12.2026): Konfiguration, CPU-Stufe, Compileroptionen."""
    configuration: str
    level: Literal["konservativ", "v2", "v3", "v4", "nativ"]
    options: str
    compiler_version: str | None = None
    build_cpu: str | None = None


class BufferChoice(Record):
    """Puffer des gebauten Laufs (Teil 3 B, creu 25.12.2026; pufferangabe.angabe): Karte, Stufe (Faktor), schmalste
    gerechnete Seite in m und Haushöhen, Risiko unter 1 Haushöhe wie in der Vorschau."""
    card: Literal["literature", "reduced", "before"]
    level: FiniteFloat | None = None
    narrowest_side: Literal["west", "south", "east", "north"]
    narrowest_m: FiniteFloat
    narrowest_building_heights: FiniteFloat | None = None
    risk: bool


class SideWidths(Record):
    west: FiniteFloat
    south: FiniteFloat
    east: FiniteFloat
    north: FiniteFloat


class EdgeStrip(Record):
    """Schmaler Rand einer Oberflächenrechnung (Teil 4a-B, creu 25.12.2026; pufferangabe.rand): Rasen und vorhandene,
    nicht ausgewertete Umgebung je Seite in m."""
    grass_m: SideWidths
    context_m: SideWidths


class Case(Record):
    source: Source
    mode: Literal["les", "surface", "rans"]
    site_id: str | None
    scenario_name: str | None
    forcing_name: str | None
    origin_utc: AwareDatetime | None
    time_zero_local_h: FiniteFloat | None
    wind_rule: WindRule | None = None
    radiation_limit: RadiationLimit | None = None
    palm_build: PalmBuild | None = None
    fft_adjustment: FftAdjustment | None = None
    pressure_solver: PressureSolver | None = None
    buffer_choice: BufferChoice | None = None
    edge_strip: EdgeStrip | None = None
    series_tags: list[str] | None = None
    generator_correction_missing: Literal[True] | None = None
    boundary_correction_missing: Literal[True] | None = None


class Recipe(Record):
    source: Source
    version: Literal[1, 2]
    palm_parameters: dict[str, JsonValue] | None = None
    case_id: str = Field(pattern=CASE_ID)
    forcing_kind: Literal["series", "ideal"]
    date: str
    start_local_h: FiniteFloat
    end_local_h: FiniteFloat
    utc_offset_h: FiniteFloat
    output_profile: str


class Run(Record):
    case_id: str = Field(pattern=CASE_ID)
    case: Case
    case_recipe: Recipe | None
    case_recipe_reason: Literal["recipe_missing"] | None

    @model_validator(mode="after")
    def check_recipe(self):
        if (self.case_recipe is None) != (self.case_recipe_reason is not None):
            raise ValueError("Missing recipe and reason must agree")
        if self.case_recipe is not None and self.case_recipe.case_id != self.case_id:
            raise ValueError("Recipe case ID does not match the run")
        return self


TimeField = Literal["time_s", "axis_origin_utc", "timestamp_utc", "local_time_h"]
TimeIssue = Literal["time_axis_missing", "time_axis_unreadable", "time_reference_missing",
                    "time_reference_unreadable", "local_time_reference_missing"]


class OutputTime(Record):
    time_s: FiniteFloat | None
    axis_origin_utc: AwareDatetime | None
    timestamp_utc: AwareDatetime | None
    local_time_h: FiniteFloat | None = Field(ge=0, lt=24)
    missing: dict[TimeField, TimeIssue]

    @model_validator(mode="after")
    def check_reasons(self):
        if set(self.missing) != {key for key in TIME_FIELDS if getattr(self, key) is None}:
            raise ValueError("Each missing time value must have exactly one reason")
        return self


class Statistics(Record):
    cell_count: int = Field(gt=0)
    min: FiniteFloat
    p5: FiniteFloat
    median: FiniteFloat
    p95: FiniteFloat
    max: FiniteFloat
    mean: FiniteFloat


class AveragingWindow(Record):
    start_time_s: FiniteFloat
    end_time_s: FiniteFloat
    basis: Literal["netcdf_bounds", "palm_time_avg", "palm_namelist"]
    source: Source

    @model_validator(mode="after")
    def check_bounds(self):
        if self.start_time_s >= self.end_time_s:
            raise ValueError("Averaging bounds must be in increasing order")
        return self


AveragingIssue = Literal["averaging_window_missing", "averaging_window_unreadable", "averaging_time_missing"]
QuantityIssue = Literal["output_missing", "output_unreadable", "surface_mode_initial_profile"]


class Sample(Record):
    index: int = Field(ge=0)
    time: OutputTime
    statistics: Statistics | None
    statistics_reason: Literal["no_valid_cells"] | None
    averaging: AveragingWindow | None = None
    averaging_reason: AveragingIssue | None = None

    @model_validator(mode="after")
    def check_statistics(self):
        if (self.statistics is None) != (self.statistics_reason is not None):
            raise ValueError("Missing statistics and reason must agree")
        return self


class TemperatureSeries(Record):
    unit: Literal["degC"]
    output_kind: Literal["xy", "3d", "av"]
    time_aggregation: Literal["instantaneous", "mean"]
    height_reference: Literal["surface", "palm_bio", "radiation_column", "above_ground"]
    output: Source
    grid_selection: Literal["core"]
    core_mask: Source
    times: list[Sample] = Field(min_length=1)

    @model_validator(mode="after")
    def check_averaging(self):
        expected = int(self.time_aggregation == "mean")
        for sample in self.times:
            if sum(value is not None for value in (sample.averaging, sample.averaging_reason)) != expected:
                raise ValueError("Only averaged output has a window or a reason for a missing window")
        return self


class SurfaceTemperature(TemperatureSeries):
    output_kind: Literal["xy"]
    time_aggregation: Literal["instantaneous"]
    height_reference: Literal["surface"]
    variable: Literal["tsurf*_xy"]


class RadiantTemperature(TemperatureSeries):
    output_kind: Literal["xy", "3d"]
    time_aggregation: Literal["instantaneous"]
    height_reference: Literal["palm_bio", "radiation_column"]
    variable: Literal["bio_mrt*_xy", "rtm_mrt"]

    @model_validator(mode="after")
    def check_radiation_source(self):
        expected = (("rtm_mrt", "radiation_column") if self.output_kind == "3d"
                    else ("bio_mrt*_xy", "palm_bio"))
        if (self.variable, self.height_reference) != expected:
            raise ValueError("Unexpected MRT source for the output kind")
        return self


class AirTemperature(TemperatureSeries):
    output_kind: Literal["xy", "av"]
    height_reference: Literal["above_ground"]
    height_m: Literal[2.0]
    variable: Literal["ta_2m*_xy"]

    @model_validator(mode="after")
    def check_output_kind(self):
        if (self.output_kind == "av") != (self.time_aggregation == "mean"):
            raise ValueError("Only av output contains time means")
        return self


class FieldInput(Record):
    """One output field or build-record value that entered a derived quantity."""
    source: Source
    variable: str
    level_index: int | None = Field(default=None, ge=0)


class MaskTimes(Record):
    """Die Karte nimmt die bodenfolgende Maske nur bei einem Teil der Ausgabezeiten (ergebnisse.maske_zeitindex);
    der Bericht nennt dann die Methode ohne Maske und diese Zahl (creu 28.12.2026)."""
    used: int = Field(ge=1)
    total: int = Field(ge=2)


class DerivedSeries(Record):
    """theta, wind and UTCI, read through the same path as the result map (ergebnisse.feld)."""
    unit: Literal["degC", "m_s"]
    method: Literal["masked_above_ground", "xy_level", "les_diagnostics", "surface_prescribed"]
    algorithm: Literal["klimacheck_komfort_utci"] | None
    output_kind: Literal["xy", "av", "3d"]
    time_aggregation: Literal["instantaneous", "mean"]
    height_reference: Literal["above_ground", "output_level", "profile_10m", "diagnostics_2m_10m"]
    height_m: FiniteFloat | None
    output: Source
    inputs: list[FieldInput] = Field(min_length=1)
    grid_selection: Literal["core"]
    core_mask: Source
    times: list[Sample] = Field(min_length=1)
    mask_times: MaskTimes | None = None

    @model_validator(mode="after")
    def check_series(self):
        if (self.output_kind == "av") != (self.time_aggregation == "mean"):
            raise ValueError("Only av output contains time means")
        expected = int(self.time_aggregation == "mean")
        for sample in self.times:
            if sum(value is not None for value in (sample.averaging, sample.averaging_reason)) != expected:
                raise ValueError("Only averaged output has a window or a reason for a missing window")
        return self


class Quantities(Record):
    tsurf: SurfaceTemperature
    bio_mrt: RadiantTemperature | None = None
    ta2m: AirTemperature | None = None
    theta: DerivedSeries | None = None
    wind: DerivedSeries | None = None
    utci: DerivedSeries | None = None


class Metrics(Record):
    quantities: Quantities
    unavailable: dict[Literal["bio_mrt", "ta2m", "theta", "wind", "utci"], QuantityIssue] = Field(default_factory=dict)


PackageBasis = Literal["build_snapshot", "material_checksum", "build_time", "not_package_run", "package_missing",
                       "checksum_mismatch", "build_time_missing", "changed_without_backup"]
PackageField = Literal["id", "title", "method", "origin", "built", "commit", "envimet_model", "addendum",
                       "water_temperature_c", "water_temperature_source", "parameter_files", "location",
                       "cell_counts", "tree_count", "surface_assignments", "building_assignments"]
WeatherField = Literal["min_temperature_c", "max_temperature_c", "min_humidity_pct", "max_humidity_pct",
                       "wind_10m_m_s", "wind_direction_deg", "wind_direction_model_deg", "roughness_m",
                       "series_start_utc",
                       "series_end_utc", "radiation_forcing", "minimum_wind_m_s", "surface_pressure_hpa",
                       "pressure_source", "pressure_hours", "pressure_filled_hours", "pressure_assumed_hours",
                       "spinup_air_method", "spinup_air_min_c", "spinup_air_max_c",
                       "spinup_air_mean_deviation_k", "spinup_air_max_deviation_k",
                       "spinup_air_max_deviation_local_time"]
ArchiveItem = Literal["report", "inputs", "package_snapshot", "scenario_package", "analysis", "manifest",
                      "note", "raw_package"]
SheetContext = Literal["job", "project_data", "repository"]


class SheetSource(Source):
    context: SheetContext


class PackageSheet(Record):
    basis: PackageBasis
    build_time_utc: AwareDatetime | None = None
    fields: dict[PackageField, JsonValue]
    notes: dict[Literal["warnings", "corrections", "findings"], int | list[JsonValue]]


class WeatherSheet(Record):
    kind: Literal["measured_series", "ideal_profile", "unknown"]
    name: str | None
    fields: dict[WeatherField, JsonValue]
    station: str | None = None
    origin_text: str | None = None
    origin_basis: Literal["web_profile", "series_name", "archived_0_2"] | None = None


class MaterialLayer(Record):
    kind: Literal["pavement", "soil", "construction"]
    name: str | None = None
    thickness_m: FiniteFloat | None = None
    conductivity_w_m_k: FiniteFloat | None = None
    heat_capacity_j_m3_k: FiniteFloat | None = None
    saturated_water_fraction: FiniteFloat | None = None
    field_capacity: FiniteFloat | None = None


class SheetMaterial(Record):
    kind: Literal["package_surface", "package_building", "catalogue"]
    code: str
    name: str
    origin: str | None = None
    palm_type: str | None = None
    palm_ids: dict[str, int] = Field(default_factory=dict)
    assumption: bool = False
    albedo: FiniteFloat | None = None
    emissivity: FiniteFloat | None = None
    roughness_m: FiniteFloat | None = None
    window_fraction: FiniteFloat | None = None
    leaf_area_index: FiniteFloat | None = None
    layers: list[MaterialLayer] = Field(default_factory=list)


class ModelAdjustment(Record):
    """PALM-Quelltextkorrektur des Falls (fall.json palm_quelltext, creu 24.12.2026): Datei im Jobordner, Grund,
    Prüfsummen der PALM-Quelle und der korrigierten Datei. Modellanpassung, keine Warnung."""
    file: str
    reason: Literal["stg_a33_sqrt_vectorized", "stg_seed_separable_filter", "nesting_offl_corner_ghost_points",
                    "stg_west_boundary_v", "nesting_offl_south_q_p", "diagnostic_2m_mixing_ratio_spacing"]
    config: str | None = None
    source_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class RunSheet(Record):
    package: PackageSheet
    weather: WeatherSheet
    materials: list[SheetMaterial]
    output_files: list[str]
    archive_contents: list[ArchiveItem]
    sources: list[SheetSource]
    # fehlt in älteren Berichten und Fällen ohne Korrektur (RANS, Oberfläche, Bau vor dem 24.12.2026)
    model_adjustments: list[ModelAdjustment] = Field(default_factory=list)


class RunReport(Record):
    schema_version: Literal[1, 2, 3, 4, 5, 6]
    report_version: int = Field(ge=1)
    created_at_utc: AwareDatetime
    run: Run
    metrics: Metrics
    limitations: list[Literal["surface_mode_relative_only", "metrics_core_area_output_height",
                              "pcm_transpiration_fixed_soil_moisture", "plant_canopy_outputs_omitted",
                              "palm_bio_air_temperature_without_pressure", "built_before_pressure_theta_correction",
                              "green_roof_soil_first_surface", "capture_rule_violations"]]
    run_sheet: RunSheet | None = None

    @model_validator(mode="after")
    def check_quantities(self):
        if (self.schema_version >= 4) != (self.run_sheet is not None):
            raise ValueError("The run sheet belongs to schema version 4")
        if (self.schema_version >= 5) != (self.run.case.wind_rule is not None):
            raise ValueError("The wind and buffer rule belongs to schema version 5")
        if self.schema_version < 6 and self.run.case.radiation_limit is not None:
            raise ValueError("The radiation limit belongs to schema version 6")
        present = {key for key in EXTRA[SCHEMA_VERSION] if getattr(self.metrics.quantities, key) is not None}
        missing = set(self.metrics.unavailable)
        expected = EXTRA.get(self.schema_version, set())
        if present & missing or present | missing != expected:
            raise ValueError("Each additional quantity of the schema must be present or have an unavailability reason")
        if self.run.case.mode == "surface" and "ta2m" in present:
            raise ValueError("The surface-mode initial profile is not a 2 m air temperature result")
        return self


class UnreadableOutput(ValueError):
    """PALM output exists with an unsupported dimension or unit."""


class JobSources:
    def __init__(self, job: Path):
        self.job = job.resolve(strict=True)
        self.files: dict[str, Source] = {}
        self.references: dict[tuple[SheetContext, str], tuple[Path, Path, SheetSource]] = {}

    def identify(self, path: Path) -> Source:
        path.resolve(strict=True).relative_to(self.job)
        relative = path.relative_to(self.job).as_posix()
        if relative not in self.files:
            self.files[relative] = Source(path=relative, sha256=sha256(path))
        return self.files[relative]

    def verify(self) -> None:
        for name, source in self.files.items():
            path = self.job / name
            path.resolve(strict=True).relative_to(self.job)
            if sha256(path) != source.sha256:
                raise ValueError(f"Source changed during report creation: {name}")
        for root, path, source in self.references.values():
            path.resolve(strict=True).relative_to(root)
            if sha256(path) != source.sha256:
                raise ValueError(f"Source changed during report creation: {source.context}/{source.path}")

    def reference(self, path: Path, context: SheetContext, root: Path) -> SheetSource:
        root = root.resolve(strict=True)
        name = path.resolve(strict=True).relative_to(root).as_posix()
        key = context, name
        if key not in self.references:
            self.references[key] = root, path, SheetSource(context=context, path=name, sha256=sha256(path))
        return self.references[key][2]


def wind_rule(build: dict) -> WindRule:
    """Angewandte Wind- und Pufferregel aus fall.json (fallrezept.windregel_aus_fall; ohne Angabe fix/stufig)."""
    w = fallrezept.windregel_aus_fall(build)
    return WindRule(direction=DIRECTION_RULES[w["richtung_regel"]],
                    direction_reason=DIRECTION_REASONS.get(w["richtung_grund"]) if w["richtung_regel"] == "fix" else None,
                    buffer=BUFFER_RULES[w["puffer_regel"]],
                    buffer_note=BUFFER_NOTES.get(w.get("puffer_zusatz")),
                    **({"buffer_type": "uniform", "buffer_factor": w["puffer_faktor"],
                        "buffer_widths_m": {s: v["breite_m"] for s, v in w["puffer_seiten"].items()}}
                       if w.get("pufferart") == "gleichmaessig" else {}))


FFT_CHOICES = {"kleiner": "smaller", "groesser": "larger", "keine": "none"}


def pressure_solver(build: dict) -> PressureSolver | None:
    """Drucklöser aus fall.json (druckloeser, fall_bauen.py); None bei älteren Fällen, Oberfläche und RANS."""
    d = build.get("druckloeser")
    if not isinstance(d, dict):
        return None
    return PressureSolver(psolver=d["psolver"], rule="by_processes" if d["regel"] == "nach_prozessen" else "fixed",
                          processes=d.get("prozesse"), threshold=d["poisfft_sm_ab"])


def fft_adjustment(build: dict) -> FftAdjustment | None:
    """FFT-Anpassung aus fall.json (fft, fall_bauen.py); None ohne Anpassung (ältere Fälle, Oberfläche, RANS)."""
    f = build.get("fft")
    if not isinstance(f, dict):
        return None
    a = f["achsen"]
    return FftAdjustment(choice=FFT_CHOICES[f["anpassung"]], steps_down={k: int(v) for k, v in f["unten"].items()}
                         if f.get("unten") else None,
                         requested_points={k: a[k]["gewuenscht"] for k in ("x", "y")},
                         computed_points={k: a[k]["gerechnet"] for k in ("x", "y")},
                         fft_length={k: a[k]["laenge"] for k in ("x", "y")})


def buffer_choice(build: dict) -> BufferChoice | None:
    """Puffer aus fall.json (pufferangabe.angabe); None ohne LES oder ohne Pufferangabe."""
    from klimacheck_core.pufferangabe import angabe
    p = angabe(build)
    if p is None:
        return None
    s = p["schmalste_seite"]
    return BufferChoice(card={"literatur": "literature", "verkleinert": "reduced", "vorher": "before"}[p["karte"]],
                        level=p["stufe"], narrowest_side={"west": "west", "sued": "south", "ost": "east", "nord": "north"}[s["seite"]],
                        narrowest_m=s["m"], narrowest_building_heights=s["haushoehen"], risk=p["risiko"])


def edge_strip(build: dict) -> EdgeStrip | None:
    """Schmaler Rand aus fall.json (pufferangabe.rand); None ohne Angabe (LES, RANS, ältere Oberflächenrechnungen)."""
    from klimacheck_core.pufferangabe import rand
    r = rand(build)
    if r is None:
        return None
    seiten = lambda d: SideWidths(west=d["west"], south=d["sued"], east=d["ost"], north=d["nord"])
    return EdgeStrip(grass_m=seiten(r["rasen_m"]), context_m=seiten(r["umgebung_m"]))


def series_tags(build: dict) -> list[str] | None:
    """Beim Anlegen eingefrorene Tags der Messreihe (fall.json reihe_tags, Teil 3 A); None bei Fällen ohne."""
    from klimacheck_core.reihe_tags import aus_notiz
    return aus_notiz(build.get("reihe_tags")) or None


def boundary_correction_missing(build: dict) -> Literal[True] | None:
    """LES ohne die Korrekturen der PALM-Randfehler (pufferangabe.randkorrektur_fehlt); sonst None."""
    from klimacheck_core.pufferangabe import randkorrektur_fehlt
    return True if randkorrektur_fehlt(build) else None


def generator_correction_missing(build: dict) -> Literal[True] | None:
    """LES ohne die Korrektur des Turbulenzgenerators (pufferangabe.generator_korrektur_fehlt); sonst None."""
    from klimacheck_core.pufferangabe import generator_korrektur_fehlt
    return True if generator_korrektur_fehlt(build) else None


def palm_build(build: dict) -> PalmBuild | None:
    """PALM-Fassung aus fall.json (palm_fassung, beim Start geschrieben); None bei Fällen vor dem 25.12.2026."""
    f = build.get("palm_fassung")
    if not isinstance(f, dict):
        return None
    return PalmBuild(configuration=f["konfiguration"], level=f["stufe"], options=f["optionen"],
                     compiler_version=f.get("compiler_version"), build_cpu=f.get("cpu_bau"))


def radiation_limit(build: dict) -> RadiationLimit | None:
    """Begrenzte Strahlung aus fall.json (antrieb_reihe.strahlung_begrenzt); None, wenn nicht begrenzt oder ältere Fälle."""
    s = (build.get("antrieb_reihe") or {}).get("strahlung_begrenzt")
    if not isinstance(s, dict):
        return None
    return RadiationLimit(hours=s["stunden"], negative=s["negativ"], limited=s["begrenzt"],
                          diffuse_over_global=s["diffus_ueber_global"], max_difference_w_m2=s["max_differenz_w_m2"],
                          classification={"bsrn_stundenwerte": "bsrn_hourly", "ohne_lage": "no_location"}[s["einstufung"]],
                          location={"station": "station", "fall": "case"}[s["lage"]], minimal=s["minimal"],
                          large=s["gross"], large_max_difference_w_m2=s["gross_max_differenz_w_m2"],
                          large_times_utc=list(s["gross_zeiten_utc"]), large_more=s["gross_weitere"])


def read_run(sources: JobSources, case_id: str) -> Run:
    path = sources.job / f"{case_id}_fall.json"
    source = sources.identify(path)
    old = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(old, dict) or old.get("fall") != case_id:
        raise ValueError("Build record case ID does not match the requested run")
    origin = old.get("origin_utc")
    try:
        origin = datetime.fromisoformat(origin) if isinstance(origin, str) else None
    except ValueError:
        origin = None
    if origin is not None:
        origin = origin.replace(tzinfo=timezone.utc) if origin.tzinfo is None else origin.astimezone(timezone.utc)
    local_zero = old.get("zeit_null_ortszeit")
    if type(local_zero) not in (int, float) or not 0 <= local_zero < 24:
        local_zero = None
    forcing = old.get("antrieb_name")
    if isinstance(forcing, str):
        forcing = "hot37_" + forcing[8:] if re.fullmatch(r"heiss37_r[0-9]{3}", forcing) else FORCING_NAMES.get(forcing, forcing)
    source_mode = old.get("modus")
    case = Case(
        source=source,
        mode={"oberflaeche": "surface", "les": "les", "rans": "rans"}.get(source_mode),
        site_id=old.get("standort_id"),
        scenario_name="baseline" if old.get("szenario_name") == "ist" else old.get("szenario_name"),
        forcing_name=forcing,
        origin_utc=origin,
        time_zero_local_h=local_zero,
        wind_rule=wind_rule(old),
        radiation_limit=radiation_limit(old),
        palm_build=palm_build(old),
        fft_adjustment=fft_adjustment(old),
        pressure_solver=pressure_solver(old),
        buffer_choice=buffer_choice(old),
        edge_strip=edge_strip(old),
        series_tags=series_tags(old),
        generator_correction_missing=generator_correction_missing(old),
        boundary_correction_missing=boundary_correction_missing(old),
    )
    recipe_path = sources.job / f"{case_id}_rezept.json"
    if not recipe_path.exists():
        return Run(case_id=case_id, case=case, case_recipe=None, case_recipe_reason="recipe_missing")
    recipe_source = sources.identify(recipe_path)
    recipe_ref = old.get("fallrezept")
    if recipe_ref is not None and not isinstance(recipe_ref, dict):
        raise ValueError("Invalid recipe reference in the build record")
    expected = recipe_ref.get("sha256") if recipe_ref is not None else None
    if expected is not None and expected != recipe_source.sha256:
        raise ValueError("Recipe SHA-256 does not match the build record")
    recipe = fallrezept.pruefen(json.loads(recipe_path.read_text(encoding="utf-8")), basis=recipe_path.parent)
    if recipe["rechnung"]["modus"] != source_mode:
        raise ValueError("Recipe simulation mode does not match the build record")
    return Run(
        case_id=case_id, case=case, case_recipe_reason=None,
        case_recipe=Recipe(
            source=recipe_source, version=recipe["version"], case_id=recipe["fall"],
            palm_parameters=recipe["rechnung"].get("palm"),
            forcing_kind="series" if recipe["eingaben"]["antrieb_reihe"] else "ideal",
            date=recipe["rechnung"]["tag"], start_local_h=recipe["rechnung"]["von"],
            end_local_h=recipe["rechnung"]["bis"], utc_offset_h=recipe["rechnung"]["utc_versatz"],
            output_profile=recipe["ausgabe"]["profil"],
        ),
    )


def axis_origin(variable) -> tuple[datetime | None, TimeIssue | None]:
    units = getattr(variable, "units", None)
    if units is None:
        return None, "time_reference_missing"
    if not isinstance(units, str):
        return None, "time_reference_unreadable"
    parts = re.split(r"\s+since\s+", units, maxsplit=1, flags=re.IGNORECASE)
    if len(parts) == 1:
        return None, "time_reference_missing"
    if not EXPLICIT_OFFSET.search(parts[1].strip()):
        return None, "time_reference_unreadable"
    from netCDF4 import num2date

    try:
        origin = num2date(0, units, calendar=getattr(variable, "calendar", "standard"),
                          only_use_cftime_datetimes=False, only_use_python_datetimes=True)
    except (ValueError, OverflowError, TypeError):
        return None, "time_reference_unreadable"
    return origin.replace(tzinfo=timezone.utc), None


def model_seconds(variable, index: int) -> float | None:
    units = getattr(variable, "units", None)
    if not isinstance(units, str) or not TIME_UNITS.match(units):
        return None
    try:
        raw = variable[index]
        value = float(raw) if not np.ma.is_masked(raw) else None
    except (ValueError, TypeError, OverflowError, RuntimeError, OSError):
        return None
    return value if value is not None and np.isfinite(value) else None


def output_time(variable, index: int, run: Run, origin: datetime | None, origin_issue: TimeIssue | None,
                *, primary_axis: bool, local_anchor: datetime | None) -> OutputTime:
    timestamp = local_h = None
    missing: dict[TimeField, TimeIssue] = {}
    time_s = model_seconds(variable, index) if variable is not None else None
    if time_s is None:
        missing["time_s"] = "time_axis_unreadable" if variable is not None else "time_axis_missing"
    if origin is None:
        missing["axis_origin_utc"] = origin_issue or "time_reference_missing"
    if time_s is not None and origin is not None:
        try:
            timestamp = origin + timedelta(seconds=time_s)
        except OverflowError:
            missing["timestamp_utc"] = "time_axis_unreadable"
    else:
        missing["timestamp_utc"] = missing.get("time_s") or missing["axis_origin_utc"]
    if timestamp is not None and run.case_recipe is not None:
        local = timestamp + timedelta(hours=run.case_recipe.utc_offset_h)
        local_h = (local - local.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds() / 3600
    elif run.case.time_zero_local_h is not None:
        if primary_axis and time_s is not None:
            local_h = (run.case.time_zero_local_h + time_s / 3600) % 24
        elif local_anchor is not None and origin is not None and time_s is not None:
            hours = ((origin - local_anchor).total_seconds() + time_s) / 3600
            local_h = (run.case.time_zero_local_h + hours) % 24
    if local_h is None:
        missing["local_time_h"] = missing.get("time_s", "local_time_reference_missing")
    return OutputTime(time_s=time_s, axis_origin_utc=origin, timestamp_utc=timestamp,
                      local_time_h=local_h, missing=missing)


def positive_duration(value: str) -> float | None:
    try:
        duration = float(value.lower().replace("d", "e"))
    except ValueError:
        return None
    return duration if np.isfinite(duration) and duration > 0 else None


def averaging_duration(nc, output: Source, sources: JobSources, case_id: str):
    path = sources.job / "INPUT" / f"{case_id}_p3d"
    duration, basis = palm_averaging_interval(nc, path)
    source = output if basis == "palm_time_avg" else sources.identify(path) if path.is_file() else None
    return duration, basis, source


def palm_averaging_interval(nc, namelist_path: Path):
    """Dauer aus der Ausgabedatei oder der zugehörigen Namelist."""
    metadata = getattr(nc, "time_avg", None)
    if metadata is not None:
        match = PALM_AVERAGE.fullmatch(metadata) if isinstance(metadata, str) else None
        return positive_duration(match[1]) if match else None, "palm_time_avg"
    if not namelist_path.is_file():
        return None, "palm_namelist"
    namelist = re.sub(r"!.*", "", namelist_path.read_text(encoding="utf-8"))
    matches = NAMELIST_AVERAGE.findall(namelist)
    return positive_duration(matches[0]) if len(matches) == 1 else None, "palm_namelist"


def averaging_window(nc, time, sample_time: OutputTime, index: int, output: Source, bounds_name, duration):
    if bounds_name is not None:
        bounds = netcdf_time_bounds(nc, time, index, sample_time.time_s)
        if bounds is None:
            return None, "averaging_window_unreadable"
        start, end = bounds
        return AveragingWindow(start_time_s=start, end_time_s=end, basis="netcdf_bounds", source=output), None

    seconds, basis, source = duration
    if seconds is None:
        return None, "averaging_window_missing" if source is None else "averaging_window_unreadable"
    if sample_time.time_s is None:
        return None, "averaging_time_missing"
    start = sample_time.time_s - seconds
    if not np.isfinite(start) or start >= sample_time.time_s:
        return None, "averaging_window_unreadable"
    return AveragingWindow(start_time_s=start, end_time_s=sample_time.time_s, basis=basis, source=source), None


def netcdf_time_bounds(nc, time, index, time_s):
    bounds_name = getattr(time, "bounds", None)
    bounds = nc.variables.get(bounds_name) if isinstance(bounds_name, str) else None
    if (bounds is None or bounds.shape != (len(time), 2)
            or bounds.dimensions[0] != time.dimensions[0]
            or not isinstance(getattr(time, "units", None), str)
            or not TIME_UNITS.match(time.units)
            or getattr(bounds, "units", time.units) != time.units
            or getattr(bounds, "calendar", getattr(time, "calendar", "standard"))
            != getattr(time, "calendar", "standard")):
        return None
    try:
        values = np.ma.asarray(bounds[index], dtype=float).filled(np.nan)
    except (ValueError, TypeError, OSError, RuntimeError):
        return None
    start, end = (float(value) for value in values)
    if (not np.isfinite(values).all() or start >= end
            or time_s is not None and not start <= time_s <= end):
        return None
    return start, end


def read_temperature(sources: JobSources, run: Run, mask: np.ndarray, kind: str,
                     variable_name: str, *, local_anchor: datetime | None = None) -> tuple[Source, list[Sample]] | None:
    path = ergebnisse._datei(sources.job, run.case_id, kind)
    if path is None:
        return None
    # Zugeschnittene Läufe (ADR 0006, Schritt 4): Ausschnitt der vollen Kernmaske passend zur Datei laut
    # Manifest <fall>_ausgabe.json; ungeschnittene Läufe: unverändert die übergebene volle Maske.
    mask = ergebnisse._kern(sources.job, run.case_id, path)
    output = sources.identify(path)
    primary_axis = variable_name == "tsurf*_xy"
    kelvin = primary_axis or variable_name == "rtm_mrt"
    allowed_units = {"K"} if kelvin else CELSIUS_UNITS

    samples = []
    with ergebnisse.Dataset(path, "r") as nc:
        variable = nc.variables.get(variable_name)
        if variable is None:
            return None
        unit = getattr(variable, "units", None)
        if (variable.ndim != 4 or variable.dimensions[0] != "time" or not variable.shape[0]
                or not variable.shape[1] or (kind != "3d" and variable.shape[1] != 1)
                or variable.shape[-2:] != mask.shape or not isinstance(unit, str) or unit not in allowed_units):
            raise UnreadableOutput(f"Unexpected grid or temperature unit for {variable_name} in {path.name}")
        time = nc.variables.get("time")
        if time is not None and (time.ndim != 1 or len(time) != variable.shape[0]):
            time = None
        origin, origin_issue = axis_origin(time) if time is not None else (None, "time_axis_missing")
        bounds_name = getattr(time, "bounds", None)
        duration = averaging_duration(nc, output, sources, run.case_id) if kind == "av" and bounds_name is None else None
        for index in range(variable.shape[0]):
            field = np.ma.asarray(variable[index], dtype=np.float64).filled(np.nan)
            plane = ergebnisse.mrt_spalten(field) if kind == "3d" else field[0]
            values = plane[mask] - 273.15 if kelvin else plane[mask]
            values[np.abs(values) > 1e5] = np.nan
            stats = statistik(values)
            result = None
            if stats["zellen"]:
                result = Statistics(
                    cell_count=stats["zellen"], mean=stats["mittel"],
                    **{key: stats[key] for key in ("min", "p5", "median", "p95", "max")},
                )
            sample_time = output_time(time, index, run, origin, origin_issue,
                                      primary_axis=primary_axis, local_anchor=local_anchor)
            window, reason = (averaging_window(nc, time, sample_time, index, output, bounds_name, duration)
                              if kind == "av" else (None, None))
            samples.append(Sample(index=index, time=sample_time, statistics=result,
                                  statistics_reason="no_valid_cells" if result is None else None,
                                  averaging=window, averaging_reason=reason))
    return output, samples


def _variables(path: Path | None) -> set[str]:
    if path is None:
        return set()
    with ergebnisse.Dataset(path, "r") as nc:
        return set(nc.variables)


def _level(path: Path, target: float | None) -> tuple[int, float | None]:
    """Index and height of the xy level that ergebnisse.feld uses (nearest 1.5 m, or the lowest one)."""
    with ergebnisse.Dataset(path, "r") as nc:
        if "zu_xy" not in nc.variables:
            return 0, None
        heights = np.asarray(nc["zu_xy"][:], dtype=float)
    index = 0 if target is None else int(np.argmin(np.abs(heights - target)))
    return index, float(heights[index])


def derived_plan(sources: JobSources, run: Run, quantity: str):
    """Inputs, method and time axis of theta, wind or UTCI as ergebnisse.feld selects them; None if missing."""
    job, case_id, surface = sources.job, run.case_id, run.case.mode == "surface"
    art = ergebnisse._art(job, case_id, quantity)
    axis_kind = "3d" if art == "ofl" else art
    axis = ergebnisse._datei(job, case_id, axis_kind)
    xy = ergebnisse._datei(job, case_id, "xy")
    names = _variables(axis)
    build = run.case.source
    record = json.loads((job / build.path).read_text(encoding="utf-8"))
    profile_wind = "antrieb.wind_10m" if "wind_10m" in (record.get("antrieb") or {}) else "default_wind_10m"
    extra: dict = {}
    mask = ergebnisse._datei(job, case_id, "mask_av" if art == "av" else "mask")
    uses_mask = (quantity == "utci" and art == "xy") or quantity == "theta" or (quantity == "wind" and not surface)
    mask_names = _variables(mask) if uses_mask else set()
    # Bei Mischreihen nennt die Methode den Ersatzweg, die Quellen enthalten beide Dateien.
    if mask_names and axis is not None:
        with ergebnisse.Dataset(axis) as nc:
            axis_times = np.asarray(nc["time"][:], dtype=float) if "time" in nc.variables else np.array([])
        passend = sum(ergebnisse.maske_zeitindex(job, case_id, art == "av", float(t)) is not None for t in axis_times)
        if not axis_times.size or passend < axis_times.size:
            mask_names = set()
            if passend:                                       # Karte nimmt die Maske nur bei einem Teil (creu 28.12.2026)
                extra["mask_times"] = MaskTimes(used=int(passend), total=int(axis_times.size))
    mask_height = (ergebnisse.MASKE_EBENE - 0.5) * float((record.get("gitter") or {}).get("dz", 1.0))
    k = ergebnisse.MASKE_EBENE - 1

    def field(path, variable, level=None):
        return FieldInput(source=sources.identify(path), variable=variable, level_index=level)

    def mask_inputs(names):
        variables = {"utci": ("theta", "q", "u", "v"), "theta": ("theta",), "wind": ("u", "v")}[quantity]
        inputs = [field(mask, name, k) for name in variables]
        if quantity in ("utci", "wind") and "w" in names:
            inputs += [field(mask, "w", k - 1), field(mask, "w", k)]
        return inputs

    mask_fields = mask_inputs(_variables(mask)) if "mask_times" in extra else []

    # Lufttemperatur der UTCI aus Θ mit dem Bodendruck des Falls (DECISIONS 21.12., S0-3); ältere Fälle ohne Angabe
    # rechnen mit 1000 hPa (ergebnisse.bodendruck).
    pressure = [field(job / build.path, "druck.p_boden_pa")] if "druck" in record else []

    if quantity == "utci" and art == "ofl":
        if axis is None or xy is None or "rtm_mrt" not in names or not {"theta_xy", "q_xy"} <= _variables(xy):
            return None
        return dict(**extra, axis=axis, kind="3d", method="surface_prescribed", height_reference="profile_10m", height_m=10.0,
                    inputs=[field(axis, "rtm_mrt"), field(xy, "theta_xy", 0), field(xy, "q_xy", 0),
                            field(job / build.path, profile_wind), *pressure])
    if axis is None:
        return None
    if quantity == "utci":
        if not (ergebnisse.UTCI_EINGAENGE <= names or ergebnisse.UTCI_DIAGNOSEN <= names):
            return None
        mrt = field(axis, "bio_mrt*_xy")
        if {"theta", "q", "u", "v"} <= mask_names:
            inputs = mask_inputs(mask_names)
            return dict(**extra, axis=axis, kind=art, method="masked_above_ground", height_reference="above_ground",
                        height_m=mask_height, inputs=[*inputs, mrt, *pressure])
        if ergebnisse.UTCI_DIAGNOSEN <= names:
            return dict(**extra, axis=axis, kind=art, method="les_diagnostics", height_reference="diagnostics_2m_10m",
                        height_m=None, inputs=[field(axis, name) for name in ("ta_2m*_xy", "qv_2m*_xy", "wspeed_10m*_xy")] + [mrt, *pressure, *mask_fields])
        level, height = _level(axis, 1.5)
        inputs = [field(axis, name, level) for name in ("theta_xy", "q_xy", "u_xy", "v_xy")]
        if {"w_xy", "zw_xy"} <= names:
            inputs.append(field(axis, "w_xy"))
        return dict(**extra, axis=axis, kind=art, method="xy_level", height_reference="output_level", height_m=height,
                    inputs=[*inputs, mrt, *pressure, *mask_fields])
    needed = {"theta"} if quantity == "theta" else {"u", "v"}
    if needed <= mask_names:                                  # same order as ergebnisse.feld: mask first
        inputs = mask_inputs(mask_names)
        return dict(**extra, axis=axis, kind=art, method="masked_above_ground", height_reference="above_ground",
                    height_m=mask_height, inputs=inputs)
    if quantity == "wind" and surface:
        return dict(**extra, axis=axis, kind=art, method="surface_prescribed", height_reference="profile_10m", height_m=10.0,
                    inputs=[field(job / build.path, profile_wind)])
    xy_names = {name + "_xy" for name in needed}
    if not xy_names <= names:
        return None
    level, height = _level(axis, None if surface else 1.5)
    return dict(**extra, axis=axis, kind=art, method="surface_prescribed" if surface else "xy_level",
                height_reference="output_level", height_m=height,
                inputs=[field(axis, name, level) for name in sorted(xy_names)] + mask_fields)


def read_derived(sources: JobSources, run: Run, quantity: str, common: dict,
                 local_anchor: datetime | None) -> DerivedSeries | None:
    plan = derived_plan(sources, run, quantity)
    if plan is None:
        return None
    axis, kind = plan.pop("axis"), plan.pop("kind")
    output = sources.identify(axis)
    samples = []
    with ergebnisse.Dataset(axis, "r") as nc:
        time = nc.variables.get("time")
        if time is None or time.ndim != 1 or not len(time):
            raise UnreadableOutput(f"No time axis in {axis.name}")
        count = len(time)
        origin, origin_issue = axis_origin(time)
        bounds_name = getattr(time, "bounds", None)
        duration = averaging_duration(nc, output, sources, run.case_id) if kind == "av" and bounds_name is None else None
        times = []
        for index in range(count):
            sample_time = output_time(time, index, run, origin, origin_issue, primary_axis=False, local_anchor=local_anchor)
            window, reason = (averaging_window(nc, time, sample_time, index, output, bounds_name, duration)
                              if kind == "av" else (None, None))
            times.append((sample_time, window, reason))
    for index, (sample_time, window, reason) in enumerate(times):
        values, _ = ergebnisse.feld(sources.job, run.case_id, quantity, index)   # same values as the result map
        stats = statistik(np.asarray(values, dtype=np.float64).ravel())
        result = None
        if stats["zellen"]:
            result = Statistics(cell_count=stats["zellen"], mean=stats["mittel"],
                                **{key: stats[key] for key in ("min", "p5", "median", "p95", "max")})
        samples.append(Sample(index=index, time=sample_time, statistics=result,
                              statistics_reason="no_valid_cells" if result is None else None,
                              averaging=window, averaging_reason=reason))
    return DerivedSeries(
        unit="m_s" if quantity == "wind" else "degC", algorithm="klimacheck_komfort_utci" if quantity == "utci" else None,
        output_kind=kind, time_aggregation="mean" if kind == "av" else "instantaneous", output=output,
        grid_selection=common["grid_selection"], core_mask=common["core_mask"], times=samples, **plan,
    )


def read_metrics(sources: JobSources, run: Run) -> Metrics:
    mask_path = sources.job / f"{run.case_id}_kern.npy"
    mask_source = sources.identify(mask_path)
    mask = np.load(mask_path, allow_pickle=False)
    if mask.ndim != 2 or mask.dtype != np.bool_ or not mask.any():
        raise ValueError("Expected a nonempty, two-dimensional boolean core mask")
    common = {"unit": "degC", "grid_selection": "core", "core_mask": mask_source}
    surface = read_temperature(sources, run, mask, "xy", "tsurf*_xy")
    if surface is None:
        raise ValueError("The run has no PALM surface temperature output")
    quantities = Quantities(tsurf=SurfaceTemperature(
        **common, output_kind="xy", variable="tsurf*_xy", height_reference="surface",
        time_aggregation="instantaneous", output=surface[0], times=surface[1],
    ))
    local_anchor = quantities.tsurf.times[0].time.axis_origin_utc
    unavailable = {}
    try:
        radiant = read_temperature(sources, run, mask, "xy", "bio_mrt*_xy", local_anchor=local_anchor)
        kind = "xy"
        if radiant is None:
            radiant = read_temperature(sources, run, mask, "3d", "rtm_mrt", local_anchor=local_anchor)
            kind = "3d"
        if radiant is None:
            unavailable["bio_mrt"] = "output_missing"
        else:
            quantities.bio_mrt = RadiantTemperature(
                **common, output_kind=kind, variable="rtm_mrt" if kind == "3d" else "bio_mrt*_xy",
                height_reference="radiation_column" if kind == "3d" else "palm_bio",
                time_aggregation="instantaneous", output=radiant[0], times=radiant[1],
            )
    except (UnreadableOutput, OSError, RuntimeError):
        unavailable["bio_mrt"] = "output_unreadable"
    if run.case.mode == "surface":
        unavailable["ta2m"] = "surface_mode_initial_profile"
    else:
        try:
            kind = "av" if ergebnisse._datei(sources.job, run.case_id, "av") is not None else "xy"
            air = read_temperature(sources, run, mask, kind, "ta_2m*_xy", local_anchor=local_anchor)
            if air is None:
                unavailable["ta2m"] = "output_missing"
            else:
                quantities.ta2m = AirTemperature(
                    **common, output_kind=kind, variable="ta_2m*_xy", height_reference="above_ground", height_m=2.0,
                    time_aggregation="mean" if kind == "av" else "instantaneous", output=air[0], times=air[1],
                )
        except (UnreadableOutput, OSError, RuntimeError):
            unavailable["ta2m"] = "output_unreadable"
    for key in DERIVED:
        try:
            series = read_derived(sources, run, key, common, local_anchor)
        except ValidationError:
            raise
        except (UnreadableOutput, ValueError, KeyError, IndexError, OSError, RuntimeError):
            series = None
            unavailable[key] = "output_unreadable"
        else:
            if series is None:
                unavailable[key] = "output_missing"
            setattr(quantities, key, series)
    return Metrics(quantities=quantities, unavailable=unavailable)


def collect(sources: JobSources, case_id: str, report_version: int) -> RunReport:
    from .report_sheet import collect_sheet

    if not re.fullmatch(CASE_ID, case_id):
        raise ValueError("Invalid case ID")
    run = read_run(sources, case_id)
    limitations = ["metrics_core_area_output_height"]
    if run.case.mode == "surface":
        limitations.append("surface_mode_relative_only")
    # ADR 0006: PALM rechnet die Kronentranspiration mit fester Bodenfeuchte; ohne Kronen fehlen die pcm_*-Ausgaben
    build = json.loads((sources.job / f"{case_id}_fall.json").read_text(encoding="utf-8"))
    if build.get("pcm_aktiv") and build.get("transpiration", True):
        limitations.append("pcm_transpiration_fixed_soil_moisture")
    if (build.get("ausgabe") or {}).get("ausgelassen"):
        limitations.append("plant_canopy_outputs_omitted")
    # DECISIONS 21.12., S0-3: PALM-BIO rechnet ta aus Θ ohne Druck (biometeorology_mod.f90, Z. 1499/1517);
    # S0-7: Fälle ohne Druckangabe sind vor der Θ-/Druck-Korrektur gebaut und bleiben unverändert.
    if run.case.mode == "les":
        limitations.append("palm_bio_air_temperature_without_pressure")
    if "druck" not in build:
        limitations.append("built_before_pressure_theta_correction")
    # B3 (creu 28.12.2026): verschiedene Gründacharten oder Fassadengrün: Bodenwerte der ersten Gebäudefläche je Prozess
    if ((build.get("puffer") or {}).get("treiber") or {}).get("gruendach_bodenwerte") == "erste_flaeche":
        limitations.append("green_roof_soil_first_surface")
    # A9 (creu 28.12.2026): alte Verstöße gegen die Erfassungsregeln (Baum auf dichtem Belag, im Gebäude, Dachbaum)
    if build.get("erfassung_befunde"):
        limitations.append("capture_rule_violations")
    return RunReport(
        schema_version=SCHEMA_VERSION, report_version=report_version, created_at_utc=datetime.now(timezone.utc), run=run,
        metrics=read_metrics(sources, run), limitations=limitations, run_sheet=collect_sheet(sources, run),
    )


if __name__ == "__main__":                                   # python3 -m klimacheck_web.report_data --write-schema
    import sys
    target = Path(__file__).resolve().parents[2] / "spec" / "run-report.schema.json"
    text = json.dumps(RunReport.model_json_schema(), indent=2, ensure_ascii=False) + "\n"
    if sys.argv[1:] != ["--write-schema"]:
        raise SystemExit("usage: python3 -m klimacheck_web.report_data --write-schema")
    target.write_text(text, encoding="utf-8")
    print(target)
