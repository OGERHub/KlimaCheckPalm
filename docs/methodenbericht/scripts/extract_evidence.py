#!/usr/bin/env python3
"""Read the two archived PALM runs and generate the release report's numerical evidence."""

import argparse
import csv
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from netCDF4 import Dataset
import numpy as np


CASES = (
    "kc_opendata_steinmuehle_ist_ofl_3",
    "kc_opendata_steinmuehle_dc_entsiegelung_ofl_3",
)
MATCHED_SETTINGS = (
    "standort_id", "antrieb_name", "antrieb", "modus", "dx_m", "zellen",
    "gitter", "origin_utc", "les_ortszeit", "zeit_null_ortszeit", "drehung_grad",
)


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def core_window(mask):
    rows, cols = np.nonzero(mask)
    window = (slice(rows.min(), rows.max() + 1), slice(cols.min(), cols.max() + 1))
    if not mask[window].all():
        raise ValueError("This report expects a rectangular archived core")
    return window


def direct_surface(nc, window):
    """Extract the saved surface field independently of the KlimaCheck result reader."""
    variable = nc["tsurf*_xy"]
    if variable.units != "K" or variable.shape[1] != 1:
        raise ValueError("Unexpected surface temperature layout")
    rows, cols = window
    raw = np.ma.asarray(variable[:, 0, rows, cols], dtype=np.float64).filled(np.nan)
    surface = raw[:, ::-1, :] - 273.15
    surface[abs(surface) > 1e5] = np.nan
    return surface


def direct_mrt(nc, index, window):
    """Independently reduce the archived Kelvin radiation grid by column."""
    variable = nc["rtm_mrt"]
    if variable.units != "K":
        raise ValueError("Unexpected MRT units")
    rows, cols = window
    raw = np.ma.asarray(variable[index, :, rows, cols], dtype=np.float64).filled(np.nan)
    valid = np.isfinite(raw) & (raw > 100)
    columns = np.max(np.where(valid, raw, -np.inf), axis=0)
    columns[~np.any(valid, axis=0)] = np.nan
    return (columns - 273.15)[::-1, :]


def stats(a, b, region):
    chosen = region & np.isfinite(a) & np.isfinite(b)
    if not chosen.any():
        raise ValueError("No jointly valid cells in evaluation region")
    delta = (a - b)[chosen]
    return {
        "cells": int(chosen.sum()),
        "baseline_mean": float(a[chosen].mean()),
        "intervention_mean": float(b[chosen].mean()),
        "mean_difference": float(delta.mean()),
        "p05_difference": float(np.percentile(delta, 5)),
        "p95_difference": float(np.percentile(delta, 95)),
    }


def static_difference(paths, intervention):
    """Count differing static-driver values across the full model domain."""
    result = {}
    with Dataset(paths[0]) as baseline, Dataset(paths[1]) as scenario:
        if set(baseline.variables) != set(scenario.variables):
            raise ValueError("The archived static drivers contain different variables")
        for name, variable in baseline.variables.items():
            other = scenario[name]
            if variable.dimensions != other.dimensions or variable.dtype != other.dtype:
                raise ValueError(f"Different representation of static variable {name}")
            a, b = variable[:], other[:]
            a_mask, b_mask = np.ma.getmaskarray(a), np.ma.getmaskarray(b)
            a_values, b_values = np.ma.getdata(a), np.ma.getdata(b)
            unequal = np.not_equal(a_values, b_values)
            if a_values.dtype.kind == "f":
                unequal &= ~(np.isnan(a_values) & np.isnan(b_values))
            changed = (a_mask != b_mask) | (~a_mask & ~b_mask & unequal)
            if not changed.any():
                continue
            if variable.dimensions[-2:] != ("y", "x"):
                raise ValueError(f"Changed static variable {name} has no horizontal grid")
            outside = int(np.count_nonzero(changed & ~intervention))
            if outside:
                raise ValueError(f"Static variable {name} changes outside the footprint")
            result[name] = int(np.count_nonzero(changed))
        return {"variables_compared": len(baseline.variables), "changed_values": result}


def describe_files(job, case):
    files = [
        f"{case}_fall.json", f"{case}_kern.npy", f"{case}_antrieb.json",
        f"INPUT/{case}_static", f"INPUT/{case}_p3d",
        f"OUTPUT/{case}_xy.000.nc", f"OUTPUT/{case}_3d.000.nc",
    ]
    scenario = f"{case}_szenario.json"
    if (job / scenario).is_file():
        files.append(scenario)
    return {f: {"sha256": sha256(job / f), "bytes": (job / f).stat().st_size} for f in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--jobs", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--arrays", type=Path, required=True)
    args = parser.parse_args()
    args.repo = args.repo.resolve()
    for path in (args.evidence, args.arrays):
        if any(path.resolve().is_relative_to(root) for root in (args.jobs.resolve(), args.repo)):
            raise ValueError("Evidence output belongs outside the source jobs and code repository")
    sys.path[:0] = [str(args.repo / "core"), str(args.repo / "web")]
    from klimacheck_web import ergebnisse

    git = ["git", "-C", str(args.repo)]
    commit = subprocess.check_output(git + ["rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(git + ["status", "--porcelain", "--untracked-files=no"], text=True).strip():
        raise ValueError("Use an unchanged source checkout to identify the analysis by commit")

    jobs = [args.jobs / case for case in CASES]
    builds = [read_json(job / f"{case}_fall.json") for job, case in zip(jobs, CASES)]
    for key in MATCHED_SETTINGS:
        if builds[0].get(key) != builds[1].get(key):
            raise ValueError(f"Different case settings: {key}")
    if builds[0]["modus"] != "oberflaeche" or not all((j / "FERTIG").is_file() for j in jobs):
        raise ValueError("Both runs must be finished surface-mode cases")
    masks = [np.load(j / f"{f}_kern.npy", allow_pickle=False) for j, f in zip(jobs, CASES)]
    np.testing.assert_array_equal(*masks)
    window = core_window(masks[0])
    georefs = [ergebnisse.raumbezug(j, f) for j, f in zip(jobs, CASES)]
    geo = georefs[0]
    if "epsg" not in geo or geo != georefs[1] or geo["drehung_grad"] != 0:
        raise ValueError("Expected equal, north-up archived core coordinates")

    sources, tsurf, axes, static_fields = [], [], [], []
    for job, case in zip(jobs, CASES):
        sources.append(describe_files(job, case))
        with Dataset(job / "INPUT" / f"{case}_static") as nc:
            layer = {}
            for name in ("pavement_type", "vegetation_type", "buildings_2d", "zt"):
                field = np.ma.asarray(nc[name][window], dtype=float).filled(np.nan)
                layer[name] = field[::-1, :]
            static_fields.append(layer)
        with Dataset(job / "OUTPUT" / f"{case}_xy.000.nc") as nc:
            axes.append((np.asarray(nc["time"][:]), nc["time"].units))
            tsurf.append(direct_surface(nc, window))
    for name in ("buildings_2d", "zt"):
        np.testing.assert_array_equal(static_fields[0][name], static_fields[1][name])
    np.testing.assert_array_equal(axes[0][0], axes[1][0])
    if axes[0][1] != axes[1][1]:
        raise ValueError("Different NetCDF time origins")
    elapsed, axis_units = axes[0]
    if not np.all(np.diff(elapsed) > 0):
        raise ValueError("Output times must be strictly increasing")
    if not axis_units.startswith("seconds since ") or not axis_units.endswith(" +00"):
        raise ValueError("Unexpected time axis units in the archived runs")
    time_origin = datetime.fromisoformat(axis_units.removeprefix("seconds since ").removesuffix(" +00")).replace(tzinfo=timezone.utc)
    local_hours = float(builds[0]["zeit_null_ortszeit"]) + elapsed / 3600
    release_index = int(np.argmin(abs(local_hours - 15.0)))
    if abs(local_hours[release_index] - 15.0) > 0.02:
        raise ValueError("No output sufficiently close to 15:00 local model time")
    day_indices = np.flatnonzero((local_hours >= 9) & (local_hours <= 18))

    p0, p1 = (g["pavement_type"] for g in static_fields)
    v0, v1 = (g["vegetation_type"] for g in static_fields)
    footprint = np.isfinite(p0) & (~np.isfinite(p1)) & np.isfinite(v1)
    if not footprint.any() or np.any(np.isfinite(v0[footprint])):
        raise ValueError("Expected a clearly identified paved-to-vegetated footprint")
    scenario = read_json(jobs[1] / f"{CASES[1]}_szenario.json")["massnahmen"]
    if len(scenario) != 1 or scenario[0]["material"] != "rasen" or "rechteck" not in scenario[0]:
        raise ValueError("Expected one rectangular grass replacement")
    xmin, ymin, xmax, ymax = scenario[0]["rechteck"]
    ny, nx = footprint.shape
    dx = geo["dx_m"]
    easting = geo["x0"] + (np.arange(nx) + 0.5) * dx
    northing = geo["y0"] + (np.arange(ny)[::-1] + 0.5) * dx
    rectangle = ((easting >= xmin) & (easting < xmax))[None, :] & ((northing >= ymin) & (northing < ymax))[:, None]
    if np.any(footprint & ~rectangle):
        raise ValueError("A paved-to-vegetated cell lies outside the archived scenario rectangle")
    full_footprint = np.zeros_like(masks[0], dtype=bool)
    full_footprint[window] = footprint[::-1, :]
    static_paths = [job / "INPUT" / f"{case}_static" for job, case in zip(jobs, CASES)]
    static_audit = static_difference(static_paths, full_footprint)

    common = np.isfinite(tsurf[0][day_indices]).all(axis=0) & np.isfinite(tsurf[1][day_indices]).all(axis=0)
    series_mask = footprint & common
    if not series_mask.any():
        raise ValueError("No consistently valid daytime cells in treatment footprint")
    for run_index, (job, case) in enumerate(zip(jobs, CASES)):
        for t in day_indices:
            values, seconds = ergebnisse.feld(job, case, "tsurf", int(t))
            if seconds != elapsed[t]:
                raise ValueError("Reader returned a different surface output time")
            np.testing.assert_array_equal(values, tsurf[run_index][t])

    maps = {"surface_temperature": [a[release_index] for a in tsurf], "mean_radiant_temperature": [], "utci": []}
    for job, case in zip(jobs, CASES):
        with Dataset(job / "OUTPUT" / f"{case}_3d.000.nc") as nc:
            np.testing.assert_array_equal(nc["time"][:], elapsed)
            if nc["time"].units != axis_units:
                raise ValueError("3D radiation and surface time units differ")
            mrt = direct_mrt(nc, release_index, window)
        interpreted, seconds = ergebnisse.feld(job, case, "bio_mrt", release_index)
        if seconds != elapsed[release_index]:
            raise ValueError("Reader returned a different radiation output time")
        np.testing.assert_array_equal(mrt, interpreted)
        utci, seconds = ergebnisse.feld(job, case, "utci", release_index)
        if seconds != elapsed[release_index]:
            raise ValueError("Reader returned a different UTCI output time")
        maps["mean_radiant_temperature"].append(mrt)
        maps["utci"].append(utci)

    args.evidence.mkdir(parents=True, exist_ok=True)
    args.arrays.parent.mkdir(parents=True, exist_ok=True)
    with (args.evidence / "steinmuehle-daytime.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["model_local_h", "output_index", "baseline_surface_degC", "intervention_surface_degC", "baseline_minus_intervention_K"])
        for t in day_indices:
            a = tsurf[0][t][series_mask].mean()
            b = tsurf[1][t][series_mask].mean()
            writer.writerow([f"{local_hours[t]:.10f}", t, f"{a:.8f}", f"{b:.8f}", f"{a-b:.8f}"])

    result = {
        "analysis_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "klimacheck_analysis_commit": commit,
        "analysis_script_sha256": sha256(Path(__file__)),
        "cases": [
            {
                "role": role, "id": case,
                "completion_marker_mtime_utc": datetime.fromtimestamp((job / "FERTIG").stat().st_mtime, timezone.utc).isoformat(),
                "files": files,
            }
            for role, case, job, files in zip(("baseline", "intervention"), CASES, jobs, sources)
        ],
        "matched_settings": {key: builds[0][key] for key in MATCHED_SETTINGS},
        "grid": {"epsg": geo["epsg"], "dx_m": dx, "core_extent_m": [nx * dx, ny * dx]},
        "scenario_rectangle_epsg25832_m": scenario[0]["rechteck"],
        "changed_surface_area_m2": float(footprint.sum() * dx ** 2),
        "static_driver_audit": static_audit,
        "time_series_area_m2": float(series_mask.sum() * dx ** 2),
        "time_series_points": len(day_indices),
        "selected_output": {
            "index": release_index, "model_local_hour": float(local_hours[release_index]),
            "netcdf_time_units": axis_units, "netcdf_seconds": float(elapsed[release_index]),
            "utc": (time_origin + timedelta(seconds=float(elapsed[release_index]))).isoformat(timespec="seconds"),
        },
        "statistics": {
            name: {"core": stats(*values, np.ones_like(footprint, dtype=bool)), "changed_surface": stats(*values, footprint)}
            for name, values in maps.items()
        },
        "surface_temperature_outside_footprint": stats(*maps["surface_temperature"], ~footprint),
        "checks": {
            "equal_core_masks_and_georeferencing": True,
            "equal_archived_xy_and_3d_time_axes": True,
            "surface_temperature": "Exact equality, including missing cells, against KlimaCheck field reader for every daytime frame in both runs.",
            "mean_radiant_temperature": "Exact equality, including missing cells, against KlimaCheck field reader at the selected time in both runs.",
            "utci": "Calculated by the KlimaCheck field reader from archived outputs. The independent R4 spot checks are run separately.",
        },
    }
    (args.evidence / "steinmuehle-check.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    np.savez_compressed(
        args.arrays, baseline=maps["surface_temperature"][0], intervention=maps["surface_temperature"][1],
        footprint=footprint, buildings=np.isfinite(static_fields[0]["buildings_2d"]), dx=dx,
    )
    print(json.dumps({k:result[k] for k in ("grid", "changed_surface_area_m2", "time_series_area_m2", "time_series_points", "selected_output", "statistics")}, indent=2))


if __name__ == "__main__":
    main()
