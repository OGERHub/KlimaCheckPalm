#!/usr/bin/env python3
"""Check archived Steinmühle UTCI against PALM Fortran, the map handler and GeoTIFF."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from unittest.mock import patch

from netCDF4 import Dataset, num2date
import numpy as np
import rasterio

from extract_evidence import CASES, core_window, direct_mrt, read_json, sha256

REPO = Path(__file__).resolve().parents[3]
PALM_SOURCE = Path("packages/palm/model/src/biometeorology_mod.f90")
REFERENCE_TOLERANCE_K = 0.1
EXPORT_TOLERANCE_K = 1e-5


def reference_executable(source: Path, work: Path) -> Path:
    version = (source / "VERSION").read_text().strip()
    if version != "25.10.1":
        raise ValueError(f"Expected PALM 25.10.1, got {version}")
    text = (source / PALM_SOURCE).read_text()
    routine = re.search(
        r"^\s*SUBROUTINE calculate_utci_static\(.*?^\s*END SUBROUTINE calculate_utci_static\b",
        text, re.MULTILINE | re.DOTALL,
    )
    if routine is None:
        raise ValueError("PALM's calculate_utci_static routine was not found")
    driver = work / "reference.f90"
    driver.write_text(
        """program reference
  use iso_fortran_env, only: real64
  implicit none
  integer, parameter :: wp = real64
  real(wp), parameter :: bio_initial_value = -999999.0_wp
  real(wp) :: ta, vp, wind, mrt, utci
  integer :: status
  do
    read (*, *, iostat=status) ta, vp, wind, mrt
    if (status /= 0) exit
    call calculate_utci_static(ta, vp, wind, mrt, 10.0_wp, utci)
    write (*, '(ES24.16)') utci
  end do
contains
"""
        + routine.group() + "\nend program reference\n",
        encoding="utf-8",
    )
    binary = work / "reference"
    subprocess.run(["gfortran", str(driver), "-o", str(binary)], check=True)
    return binary


def raw_case(jobs: Path, case: str):
    job = jobs / case
    build = read_json(job / f"{case}_fall.json")
    if build["modus"] != "oberflaeche" or not (job / "FERTIG").is_file():
        raise ValueError(f"Expected a completed surface-mode case: {case}")
    files = {suffix: job / "OUTPUT" / f"{case}_{suffix}.000.nc" for suffix in ("xy", "3d")}
    window = core_window(np.load(job / f"{case}_kern.npy", allow_pickle=False))
    with Dataset(files["xy"]) as xy:
        times = np.asarray(xy["time"][:])
        units = xy["time"].units
        hours = build["zeit_null_ortszeit"] + times / 3600
        index = int(np.argmin(abs(hours - 15.0)))
        if abs(hours[index] - 15.0) > 0.02:
            raise ValueError("No matching output near 15:00 model local time")
        row, col = window
        height = float(xy["zu_xy"][0])

        def air(name):
            field = np.ma.asarray(xy[name][index, 0, row, col], dtype=float).filled(np.nan)[::-1]
            valid = np.isfinite(field) & (field >= 0) & (field <= 1e5)
            if not valid.any():
                raise ValueError(f"No valid samples in {name}")
            return np.where(valid, field, np.median(field[valid]))

        ta = air("theta_xy") - 273.15 - 0.0098 * height
        q = air("q_xy")
    with Dataset(files["3d"]) as radiation:
        np.testing.assert_array_equal(radiation["time"][:], times)
        if radiation["time"].units != units:
            raise ValueError("Different time origins in the two NetCDF files")
        mrt = direct_mrt(radiation, index, window)
    wind = float(build["antrieb"]["wind_10m"])
    vp = q * 1000.0 / (287.0 / 461.51 + q)  # Pa to hPa at the specified 1000 hPa
    when = num2date(times[index], units, only_use_cftime_datetimes=False)
    return {
        "case": case, "job": job, "files": files, "index": index,
        "seconds": float(times[index]), "utc": when.replace(tzinfo=timezone.utc).isoformat(),
        "local_hour": float(hours[index]), "shape": mrt.shape, "window": window,
        "parameters": np.stack((ta, vp, np.full(mrt.shape, wind), mrt), axis=-1),
    }


def cells_in_treatment(cases, geo):
    scenario = read_json(cases[1]["job"] / f"{CASES[1]}_szenario.json")["massnahmen"]
    (intervention,) = scenario
    xmin, ymin, xmax, ymax = intervention["rechteck"]
    ny, nx = cases[0]["shape"]
    dx = geo["dx_m"]
    easting = geo["x0"] + (np.arange(nx) + 0.5) * dx
    northing = geo["y0"] + (ny - np.arange(ny) - 0.5) * dx
    inside = ((ymin <= northing) & (northing < ymax))[:, None] & (
        (xmin <= easting) & (easting < xmax)
    )[None, :]
    valid = inside & np.logical_and.reduce(
        [np.isfinite(c["parameters"]).all(axis=2) for c in cases],
    )
    choices = np.argwhere(valid)
    if len(choices) < 3:
        raise ValueError("Fewer than three valid cells in the intervention footprint")
    for row, col in choices[np.linspace(0, len(choices) - 1, 5, dtype=int)[1:-1]]:
        yield int(row), int(col), float(easting[col]), float(northing[row])


def write_browser_probe(path, payload, sample, local_hour):
    """Build a local page with the shipped map reader and one actual API value."""
    static = REPO / "web/klimacheck_web/static"
    ui = (static / "index.html").read_text()
    probe = ui[ui.index("function kartenProbe("):ui.index("function zelle(ev,k)")]
    height, width = len(payload["feld"]), len(payload["feld"][0])
    metadata = {k: v for k, v in payload.items() if k != "feld"}
    path.write_text(
        '<!doctype html><html lang="de"><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<title>KlimaCheck – R4-Browserprüfung</title>'
        '<style>body{margin:2rem;font:1rem/1.5 system-ui,sans-serif}'
        'main{max-width:48rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;'
        'padding:1rem;background:#eef3f4}#karte{position:fixed;left:-1000px;top:0}</style>'
        '<main><h1>R4-Browserprüfung</h1><p>Die Seite liest automatisch eine '
        'festgelegte Steinmühle-Rasterzelle ab und zeigt die geprüfte Ablesung.</p>'
        '<output id="status">R4: pending</output><pre id="result"></pre></main>'
        '<canvas id="karte" width="600" height="500" aria-hidden="true"></canvas><script>'
        + (static / "kartenwerte.js").read_text() + "\n"
        + """const faelle=[], Z=null, meldung=()=>{}, diffAn=()=>false;
const uhr=h=>String(Math.floor(h)).padStart(2,'0')+':'+String(Math.round((h%1)*60)).padStart(2,'0');
"""
        + probe
        + f"\nconst payload={json.dumps(metadata)};\n"
        + f"const sample={json.dumps(sample)}, [ny,nx]=[{height},{width}];\n"
        + f"const nullzeit=()=>{local_hour}-payload.zeit_s/3600;\n"
        + """const c=document.getElementById('karte');
const result=document.getElementById('result');
const status=document.getElementById('status');
const readout=document.createElement('span');
const {row,col,map_api_c,easting,northing}=sample;
payload.feld=Array.from({length:ny},()=>Array(nx).fill(null));
payload.feld[row][col]=map_api_c;
payload.titel='UTCI'; payload.einheit='°C';
KCKartenwerte.setzen(true);
kartenWerte(c,payload,readout);
const bounds=c.getBoundingClientRect();
c.dispatchEvent(new PointerEvent('pointermove',{
 clientX: bounds.left+(col+0.5)*bounds.width/nx,
 clientY: bounds.top+(row+0.5)*bounds.height/ny
}));
const text=readout.textContent;
result.textContent=text;
KCKartenwerte.ausblenden();
c.remove();
const passed=['15:00 Uhr',`UTCI: ${map_api_c} °C`,`Ost = ${easting} m`,
              `Nord = ${northing} m`].every(expected=>text.includes(expected));
status.textContent=passed?'R4: PASS':'R4: FAIL';
</script></html>""",
        encoding="utf-8",
    )


def browser_value(chromium, page, work):
    out = subprocess.run(
        [chromium, "--headless", "--disable-background-networking", "--disable-gpu",
         f"--user-data-dir={work / 'browser-profile'}", "--dump-dom", page.as_uri()],
        text=True, capture_output=True, check=True, timeout=30,
    )
    if '<output id="status">R4: PASS</output>' not in out.stdout:
        raise ValueError("Browser did not confirm the expected UTCI tooltip")
    match = re.search(r'<pre id="result"[^>]*>(.*?)</pre>', out.stdout, re.DOTALL)
    return html.unescape(match.group(1))


def verify_case(server, export, storage, item, geo, cells, binary, output):
    case, index = item["case"], item["index"]
    with patch.object(server, "sp", storage):
        payload = server.ergebnis(case, "utci", index)
    if payload["zeit_s"] != item["seconds"] or payload["raumbezug"] != geo:
        raise ValueError(f"Wrong time or grid from /api/ergebnis: {case}")
    raw, raw_time = server.ergebnisse.feld(item["job"], case, "utci", index)
    if raw_time != item["seconds"] or raw.shape != item["shape"]:
        raise ValueError(f"Unexpected UTCI time or shape: {case}")
    inputs = [item["parameters"][row, col] for row, col, _, _ in cells]
    stdin = "".join(" ".join(f"{n:.17g}" for n in values) + "\n" for values in inputs)
    ref = subprocess.run([str(binary)], input=stdin, text=True, capture_output=True, check=True)
    ref_values = [float(value) for value in ref.stdout.split()]
    tif = export.exportieren(storage, case, ziel=output / case, groessen=["utci"], zeit=index) / "utci.tif"
    samples = []
    with rasterio.open(tif) as ds:
        if ds.count != 1 or ds.shape != item["shape"] or ds.crs.to_epsg() != geo["epsg"]:
            raise ValueError(f"Wrong raster shape, bands or CRS in {tif}")
        tags = ds.tags(1)
        if abs(float(tags["model_time_s"]) - item["seconds"]) > 1e-6 or tags.get("timestamp_utc") != item["utc"]:
            raise ValueError(f"Wrong time tag in {tif}")
        values = ds.read(1, masked=True)
        for (row, col, east, north), params, reference in zip(cells, inputs, ref_values, strict=True):
            api = float(payload["feld"][row][col])
            geotiff = float(values[row, col])
            np.testing.assert_allclose(ds.xy(row, col), (east, north), rtol=0, atol=1e-6)
            original = float(raw[row, col])
            np.testing.assert_equal(api, float(np.round(original, 2)))
            np.testing.assert_allclose(geotiff, original, rtol=0, atol=EXPORT_TOLERANCE_K)
            np.testing.assert_allclose(reference, original, rtol=0, atol=REFERENCE_TOLERANCE_K,
                                       err_msg=f"UTCI difference at {case}, row {row}, column {col}")
            samples.append({
                "row": row, "col": col, "easting": east, "northing": north,
                "inputs": dict(zip(("air_c", "vapour_pressure_hpa", "wind_10m_m_s", "mrt_c"), map(float, params))),
                "palm_fortran_c": reference, "klimacheck_c": original, "map_api_c": api, "geotiff_c": geotiff,
            })
    return {
        "id": case, "index": index, "timestamp_utc": item["utc"], "model_time_s": item["seconds"],
        "inputs_sha256": {path.name: sha256(path) for path in item["files"].values()},
        "geotiff_sha256": sha256(tif), "samples": samples,
    }, payload


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", required=True, type=Path)
    parser.add_argument("--daten", required=True, type=Path)
    parser.add_argument("--palm-src", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--browser", help="Path to Chrome/Chromium for the optional tooltip check")
    args = parser.parse_args()
    output = args.output.resolve()
    inputs = [args.jobs.resolve(), args.daten.resolve(), args.palm_src.resolve(), REPO]
    if any(output.is_relative_to(path) for path in inputs):
        parser.error("Use a new output directory outside the data, source and job trees")
    output.mkdir(parents=True, exist_ok=False)
    sys.path[:0] = [str(REPO / "core"), str(REPO / "web")]
    from klimacheck_web import ergebnisse, export, server
    from klimacheck_web.speicher import Konfig, Speicher

    storage = Speicher(Konfig(jobs=args.jobs, daten=args.daten, protokoll=output / "web.log",
                              batches=output / "batches", pakete=args.daten / "pakete"))
    cases = [raw_case(args.jobs, case) for case in CASES]
    geo, other = (ergebnisse.raumbezug(c["job"], c["case"]) for c in cases)
    if geo != other or geo.get("drehung_grad") != 0 or cases[0]["utc"] != cases[1]["utc"]:
        raise ValueError("The archived grids or selected output times do not match")
    cells = list(cells_in_treatment(cases, geo))
    evidence = {
        "checked_utc": datetime.now(timezone.utc).isoformat(),
        "code_commit": subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip(),
        "palm_reference": {"path": str(PALM_SOURCE), "sha256": sha256(args.palm_src / PALM_SOURCE)},
        "tolerances_k": {"reference": REFERENCE_TOLERANCE_K, "geotiff": EXPORT_TOLERANCE_K},
        "crs": geo["epsg"], "cases": [], "browser": {"status": "not run"},
    }
    with tempfile.TemporaryDirectory(prefix="kc-r4-") as tmp:
        work = Path(tmp)
        os.environ.setdefault("NUMBA_CACHE_DIR", str(work / "numba"))
        binary = reference_executable(args.palm_src, work)
        for item in cases:
            result, payload = verify_case(server, export, storage, item, geo, cells, binary, output)
            evidence["cases"].append(result)
        sample = evidence["cases"][-1]["samples"][1]
        browser_page = output / "browser-pruefung.html"
        write_browser_probe(browser_page, payload, sample, cases[-1]["local_hour"])
        evidence["browser"] = {"status": "not run", "probe": browser_page.name,
                               "case": cases[-1]["case"], "row": sample["row"], "col": sample["col"]}
        if args.browser:
            displayed = browser_value(args.browser, browser_page, work)
            evidence["browser"].update(status="passed", text=displayed)
    checked = [row for case in evidence["cases"] for row in case["samples"]]
    evidence["maximum_difference_k"] = {
        "reference": max(abs(row["palm_fortran_c"] - row["klimacheck_c"]) for row in checked),
        "geotiff": max(abs(row["geotiff_c"] - row["klimacheck_c"]) for row in checked),
    }
    path = output / "r4-steinmuehle.json"
    path.write_text(json.dumps(evidence, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
