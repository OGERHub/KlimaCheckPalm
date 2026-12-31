# Single-run report 1.1 – schema versions 1 to 6

<!-- source-sha256: 49101e49824b0abcbbe2f8786375b3a02cafd77df1dad4d4cae8db31910f6179 -->

German source: [spec/run-report.md](run-report.md).

The report generates metrics for existing KlimaCheck jobs. It saves a
validated JSON report and renders German and English from the same file.
Schema version 1 contains surface temperature. Schema version 2 adds
mean radiant temperature and air temperature at 2 m height. Schema version 3
adds Θ, wind and UTCI. Schema version 4 adds the bilingual run sheet.
Schema version 5 adds the applied wind and buffer rule (`run.case.wind_rule`).
Schema version 6 adds limited radiation (`run.case.radiation_limit`), information on
filled or assumed pressure in the run sheet, and two wind rule reasons.
All versions can be read. [Roadmap for layer 3](../docs/i18n/roadmap-schicht-3.md)

## Data contract

- The [JSON schema](run-report.schema.json) describes the structure. The runtime validator
  additionally checks the assignment of missing values to their reason codes. Required fields
  remain present even when information is missing.
- `schema_version` identifies the output format. `report_version` identifies the
  report version for the case. An existing source recipe has its own version.
  `run.case` is a read-only extract from the build log. `run.case_recipe`
  carries the version and evidence of the existing recipe, the forcing method,
  time window, output profile and, where applicable, the configured
  PALM research parameters. If the recipe is missing, it contains `null`, and
  `case_recipe_reason` names the reason. An existing recipe is structurally
  checked. A recipe hash given in the build log must match it.
  [Case recipe](fallrezept.en.md) · [Case and recipe mappings](../docs/i18n/README.md)
- Each quantity under `metrics.quantities` identifies the NetCDF file used,
  the variable, output type, height reference and core mask. Each sample
  contains its zero-based output index, time and statistics of the
  valid core cells. Kelvin is converted to degrees Celsius. Masked,
  non-finite cells and cells excluded as fill values leave the sample.
  For an empty sample, `statistics` is `null`, and `statistics_reason`
  explains why. `metrics.unavailable` explains missing additional quantities.
- `tsurf` comes from `tsurf*_xy`. `bio_mrt` uses `bio_mrt*_xy` when
  PALM biometeorology output is present. For surface spin-up,
  `rtm_mrt` from 3D output supplies radiant temperature. As in
  the result reader, the maximum of valid radiation grid cells is used per raster column.
  `ta2m` denotes air temperature at 2 m height from `ta_2m*_xy` for LES
  and RANS, where saved. If an `av` file exists,
  the report uses it; otherwise it uses the `xy` file.
  In surface mode, `ta2m` receives reason code `surface_mode_initial_profile`.
  [Result reader](../web/klimacheck_web/ergebnisse.py) · [LES and surface mode](../docs/palm/methode-les-tagesgang.en.md)
- `theta`, `wind` and `utci` are calculated using the same reader as the results map
  (`ergebnisse.feld`). `method` names the chosen route:
  terrain-following mask output, fixed xy plane, 2-m and 10-m diagnostics or
  surface mode defaults. `inputs` documents every variable used with
  file, SHA-256 and, where applicable, level index. In surface mode,
  wind comes from `antrieb.wind_10m` in the build log. If that entry is missing,
  `default_wind_10m` denotes the result reader's fallback value. `utci` carries
  `algorithm: klimacheck_komfort_utci`. Time and averaging window come from the
  file's time axis under `output`. The mask applies according to `ergebnisse.maske_zeitindex`
  (at most 60 s apart). If the mask matches all output times,
  `method` and `inputs` record the mask route. If a mask matches only partly,
  `mask_times` (`used`, `total`) records the number of affected
  times. Samples use the field reader and therefore the mask at those times.
  In this case, the shared `inputs` list describes the
  fallback route and does not list the partly read mask file as
  an input to the metric.
- `time_s` gives stored model time in seconds. The absolute
  time axis is documented by `axis_origin_utc` and `timestamp_utc`. The time reference
  of the build log is stored separately under `run.case.origin_utc`. Local time,
  where documented, follows from the UTC offset of the source recipe or the local time
  of model time zero in the build log. For additional output axes, this
  local time anchor is transferred via the UTC timestamps of the respective axes.
  The report preserves a documented
  numeric value of `0.0`. A missing time value appears as `null` in the
  field and receives a field-specific reason under `missing`.
- For averaged outputs, `averaging` contains the start and end in model seconds
  and the file evidence. Explicit time bounds from NetCDF take precedence.
  Otherwise, `time_avg` of the NetCDF output or `averaging_interval` of the
  saved PALM namelist documents the nominal window duration before the output time.
  If information is missing or invalid, `averaging_reason` explains the missing
  window. PALM 25.10.1 (`d0c15822`), `netcdf_interface_mod.f90`, section `xy`,
  writes `time_avg` directly from the configured `averaging_interval`.
  [Time information in the guide](../docs/web/en/anleitung.md)
- Original metric files are documented with their path relative to the job folder and
  SHA-256. The run sheet additionally states the reference for relative paths
  outside the job folder. Generation determines these hashes before reading
  and checks them again immediately before report output. Surface mode
  receives the interpretation limit code `surface_mode_relative_only`.

## Wind and buffer rule

`run.case.wind_rule` is required from schema version 5 and absent from older versions
(DECISIONS W2/W3, creu, 23 December 2026). Values come from `windregel` in the build log
(`fall.json`); cases without this information, including those without a recipe, are treated as fixed direction with
a stepped buffer.

- `direction`: `hourly` (direction each hour, recipe field `richtung_regel` “var”) or
  `fixed` (“fix”).
- `direction_reason`: only for `fixed`, otherwise `null`: `ideal_day`,
  `series_without_direction`, `direction_given` (`--richtung`), `simulation_mode`
  (surface mode, RANS), `recipe_without_rule` (LES recipe without these fields, before 23 December 2026);
  from schema version 6 also `direction_in_case` (fixed direction in the case, `richtung_fest` or
  `--richtung-fall`) and `calm_without_direction` (LES in calm conditions without direction; principle W2,
  creu, 24 December 2026).
- `buffer`: `continuous` (continuous buffer per side from wind, `puffer_regel` “stetig”)
  or `stepped` (stepped buffer based on one direction, “stufig”).
- `buffer_note`: `calm` if a continuous buffer fell back to the stepped one
  for lack of wind; `calm_without_direction` (from schema version 6) if every side receives the
  largest step width without a direction; otherwise `null`.

## Limited radiation

`run.case.radiation_limit` exists from schema version 6 (block C, creu, 24 December 2026). It is populated only
for LES cases whose series copy has a limited computational value in the hours passed to PALM
(`fall.json` `antrieb_reihe.strahlung_begrenzt`; global ≥ 0, diffuse between 0 and global,
measured values remain in the series); otherwise and in older versions it is `null`.

- `hours`, `negative`, `limited`, `diffuse_over_global`: hours of transferred radiation,
  negative measured values, hours with a limited computational value, hours with diffuse above global.
- `max_difference_w_m2`: greatest difference diffuse − global.
- `classification`: `bsrn_hourly` (classification using the zenith angle according to BSRN, applied to hourly
  values) or `no_location`; `location`: `station` or `case` (case location).
- `minimal`, `large`, `large_max_difference_w_m2`, `large_times_utc` (at most 10),
  `large_more`: classification of hours with diffuse above global.

## Pressure in the run sheet

From schema version 6, alongside `surface_pressure_hpa` and
`pressure_source`, `run_sheet.weather.fields` lists the hours from which case surface pressure is averaged whenever
these include filled or assumed values (`fall.json` `druck`, item 2, creu, 24 December 2026):
`pressure_hours`, `pressure_filled_hours` (linearly filled between measured values or the nearest
measured value at the edge) and `pressure_assumed_hours` (1000 hPa because the series has no pressure).
`pressure_source` is then `series_mean_filled` or, if all hours are assumed,
`series_assumed`; otherwise, as before, `series_mean` or `ideal_1000_hpa`.

## Run sheet

`run_sheet` is required from schema version 4. The field adds
inputs, material foundations and an overview of outputs to the report.

- `package` identifies the site package state and evidence type. The package copy stored during
  case construction takes precedence. For historical cases, the checksum in
  the case recipe can confirm the state of `materialien.json`. It applies to that
  file. An assignment based on build time is a reconstruction. If no state
  can be assigned, the report states the reason.
- `weather` contains the forcing type and available weather parameters. For
  measurement series, it also contains station, period and assigned provenance,
  where available. Assignment uses the saved web profile or
  a unique measurement series name. The series copy in the job documents
  the values used. Adopted provenance texts and package notes appear
  in the original language. Since 28 December 2026, `wind_direction_deg` is the geographical
  wind direction (`richtung_geografisch`); `wind_direction_model_deg` additionally gives the
  direction in the model frame. In reports before 28 December 2026,
  `wind_direction_deg` means model direction; this can be recognised by the absence of
  `wind_direction_model_deg`.
- `materials` contains the material information of the assigned package state and,
  where applicable, identified reference values from the material catalogue. The
  saved PALM driver is the evidence for the model values used.
  Case-specific replacements, such as a green roof's thermal substructure, appear
  in `fall.json` under `palm_anpassungen`.
- `output_files` lists the NetCDF files found. `archive_contents`
  explains the storage structure. The storage manifest states
  which components were actually stored.
- `sources` documents additionally read files with SHA-256 and relative
  path. `context` sets the reference point (`job`, `project_data` or `repository`).
- `model_adjustments` adopts the case-specific PALM source code corrections
  from `fall.json` (`palm_quelltext`). Each correction contains the file in the job folder,
  reason code and SHA-256 of the PALM source and corrected file.
  The palmrun configuration is listed if saved.
  The HTML versions display the information under
  “Model adjustments” in the inputs. The field is optional, including for
  older reports in schema 6. [Corrections and their locations](../docs/palm/palm-source-corrections.en.md#overview-of-the-six-changes)

Both HTML versions read the run sheet from the saved JSON. Headings,
field names, unit displays and classifications come from the
language catalogues. A missing key in DE or EN aborts generation.

## Invocation and artefacts

From the repository root:

```bash
PYTHONPATH=web python3 -m klimacheck_web.run_report <fall>
```

`--jobs` selects the job root; `--report-version` a report version.
`--output-dir <ziel>` sets the target for the invocation. The default is `KC_REPORTS`,
otherwise `KC_DATEN/berichte/`.
The target is outside the source job. The command creates a folder there
with stem `<case_id>_report_v4_r1` and files of the same name with
`.json`, `.de.html`, `.en.html` and `.sha256`. The three contents are documented in the
manifest file with SHA-256. Both HTML versions are generated from
the saved JSON after validating it again. For all keys used in
this output, DE and EN must be complete with matching
placeholders. The command
`PYTHONPATH=web python3 -m klimacheck_web.report_data --write-schema` rewrites the JSON schema.

## Report during storage

The shared storage command for individual and batch runs marked as finished
generates and checks the single-run report in a temporary result folder. The
four package files are stored under `berichte/<berichtsstamm>/` in the result folder
and listed with their SHA-256 values in `ablage.json`. If a
published package with the same schema version already exists, the newly generated
version receives the next revision number.

The result folder appears at its target path only with the checked package and
the storage manifest. If report generation fails, the
storage command logs the error and returns an error status. The run retains
its completion marker `FERTIG`. A repeated invocation can
complete storage later. Previously stored runs retain their archive state.

## Web retrieval

The run list and run note show the report link if a complete
report package or an older run report is present. The web server searches the
result archive and publication folder `KC_REPORTS`, otherwise
`KC_DATEN/berichte/`. For each case, the complete package with the
highest supported schema version and, within it, highest report version takes precedence.
For equal versions, the archived package applies. On retrieval, the server checks
the package manifest and the JSON with case identifier and version.

- `GET /api/lauf/bericht?fall=<fall>` opens the saved HTML version according to
  language selection. `sprache=de` or `sprache=en` can be explicitly
  selected. The HTTP header `Content-Language` names the delivered language.
- `datei=json` returns the report JSON and `datei=sha256` its
  manifest. The model run's same read permissions apply to all files.
- If only a 1.0 report is available, the HTML route serves the existing
  German file from the job or archive. In this case, the run overview points to
  the German version.

## Result ZIP

When downloading stored results, the ZIP contains the single-run report package
under `<fall>/berichte/<berichtsstamm>/`. It includes the
JSON, both HTML versions and their SHA-256 manifest. Before packing, the
server checks the case identifier, report version and checksums of the files
it writes into the ZIP.

The result archive supplies the stored files and their manifest
`ablage.json`. A subsequently published single-run report can additionally
be included in the ZIP. It can be checked using its own manifest.

The check `python3 -m unittest web.tests.test_run_report` covers schema,
report generation, time reference, original checksums and missing
language keys. [Report tests](../web/tests/test_run_report.py)
