"""Read checked 1.0 run inputs and assemble the versioned single-report data."""

from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
from typing import Literal

import numpy as np
from netCDF4 import num2date
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, FiniteFloat, field_validator, model_validator

from . import ergebnisse
from .bericht import sha256, statistik

from klimacheck_core import fallrezept


CASE_ID = r"^[A-Za-z0-9_]{1,80}$"
TIME_FIELDS = ("time_s", "axis_origin_utc", "timestamp_utc", "local_time_h")
TIME_UNITS = re.compile(r"^seconds?(?:\s+since\b|$)", re.IGNORECASE)
EXPLICIT_OFFSET = re.compile(
    r"(?:T|\s)\d{2}:\d{2}:\d{2}(?:\.\d+)?\s*(?:Z|UTC|[+-]\d{2}(?::?\d{2})?)$", re.IGNORECASE
)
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


class Case(Record):
    source: Source
    mode: Literal["les", "surface"]
    site_id: str | None
    scenario_name: str | None
    forcing_name: str | None
    origin_utc: AwareDatetime | None
    time_zero_local_h: FiniteFloat | None


class Recipe(Record):
    source: Source
    version: Literal[1]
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


class Sample(Record):
    index: int = Field(ge=0)
    time: OutputTime
    statistics: Statistics | None
    statistics_reason: Literal["no_valid_cells"] | None

    @model_validator(mode="after")
    def check_statistics(self):
        if (self.statistics is None) != (self.statistics_reason is not None):
            raise ValueError("Missing statistics and reason must agree")
        return self


class SurfaceTemperature(Record):
    unit: Literal["degC"]
    output_kind: Literal["xy"]
    time_aggregation: Literal["instantaneous"]
    height_reference: Literal["surface"]
    output: Source
    variable: Literal["tsurf*_xy"]
    grid_selection: Literal["core"]
    core_mask: Source
    times: list[Sample] = Field(min_length=1)


class Quantities(Record):
    tsurf: SurfaceTemperature


class Metrics(Record):
    quantities: Quantities


class RunReport(Record):
    schema_version: Literal[1]
    report_version: int = Field(ge=1)
    created_at_utc: AwareDatetime
    run: Run
    metrics: Metrics
    limitations: list[Literal["surface_mode_relative_only", "metrics_core_area_output_height"]]


class JobSources:
    def __init__(self, job: Path):
        self.job = job.resolve(strict=True)
        self.files: dict[str, Source] = {}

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
        mode={"oberflaeche": "surface", "les": "les"}.get(source_mode),
        site_id=old.get("standort_id"),
        scenario_name="baseline" if old.get("szenario_name") == "ist" else old.get("szenario_name"),
        forcing_name=forcing,
        origin_utc=origin,
        time_zero_local_h=local_zero,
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


def output_time(variable, index: int, run: Run, origin: datetime | None, origin_issue: TimeIssue | None) -> OutputTime:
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
    elif time_s is not None and run.case.time_zero_local_h is not None:
        local_h = (run.case.time_zero_local_h + time_s / 3600) % 24
    else:
        missing["local_time_h"] = missing.get("time_s", "local_time_reference_missing")
    return OutputTime(time_s=time_s, axis_origin_utc=origin, timestamp_utc=timestamp,
                      local_time_h=local_h, missing=missing)


def read_surface_temperature(sources: JobSources, run: Run) -> SurfaceTemperature:
    path = ergebnisse._datei(sources.job, run.case_id, "xy")
    if path is None:
        raise ValueError("The run has no PALM xy output")
    output = sources.identify(path)
    mask_path = sources.job / f"{run.case_id}_kern.npy"
    mask_source = sources.identify(mask_path)
    mask = np.load(mask_path, allow_pickle=False)
    if mask.ndim != 2 or mask.dtype != np.bool_ or not mask.any():
        raise ValueError("Expected a nonempty, two-dimensional boolean core mask")

    samples = []
    with ergebnisse.Dataset(path, "r") as nc:
        variable = nc.variables.get("tsurf*_xy")
        if (variable is None or variable.ndim != 4 or variable.dimensions[0] != "time"
                or variable.shape[1] != 1 or variable.shape[-2:] != mask.shape
                or getattr(variable, "units", None) != "K"):
            raise ValueError("Expected PALM surface temperature on the core-mask grid in kelvin")
        time = nc.variables.get("time")
        if time is not None and (time.ndim != 1 or len(time) != variable.shape[0]):
            time = None
        origin, origin_issue = axis_origin(time) if time is not None else (None, "time_axis_missing")
        for index in range(variable.shape[0]):
            kelvin = np.ma.asarray(variable[index, 0], dtype=np.float64).filled(np.nan)
            values = kelvin[mask] - 273.15
            values[np.abs(values) > 1e5] = np.nan
            stats = statistik(values)
            result = None
            if stats["zellen"]:
                result = Statistics(
                    cell_count=stats["zellen"], mean=stats["mittel"],
                    **{key: stats[key] for key in ("min", "p5", "median", "p95", "max")},
                )
            samples.append(Sample(
                index=index, time=output_time(time, index, run, origin, origin_issue),
                statistics=result, statistics_reason="no_valid_cells" if result is None else None,
            ))
    return SurfaceTemperature(
        unit="degC", output_kind="xy", time_aggregation="instantaneous", height_reference="surface",
        output=output, variable="tsurf*_xy", grid_selection="core", core_mask=mask_source, times=samples,
    )


def collect(sources: JobSources, case_id: str, report_version: int) -> RunReport:
    if not re.fullmatch(CASE_ID, case_id):
        raise ValueError("Invalid case ID")
    run = read_run(sources, case_id)
    limitations = ["metrics_core_area_output_height"]
    if run.case.mode == "surface":
        limitations.append("surface_mode_relative_only")
    return RunReport(
        schema_version=1, report_version=report_version, created_at_utc=datetime.now(timezone.utc), run=run,
        metrics=Metrics(quantities=Quantities(tsurf=read_surface_temperature(sources, run))),
        limitations=limitations,
    )
