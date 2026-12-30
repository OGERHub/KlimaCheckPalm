# Reproducibility and packages

[Deutsch: Datenablage](ablage.md) · [English documentation](../README.en.md)

Start with the case recipe and the run report. Identify the site package,
scenario, weather series, material definitions, spatial grid, time window
and output configuration they bind. The report records inputs, provenance,
software revisions, PALM adjustments and checksums. For reruns, use the
matching KlimaCheck, PALM and PALM-meteo versions, compatible build settings
and process configuration, and the complete case inputs.

## Choose the package for the task

| Package | Contents | Purpose |
| --- | --- | --- |
| Site package | Base model rasters, georeferencing, material definitions and import report. | Build a scenario and a case when the weather and calculation settings are also available. Check the project's provenance records for source data. |
| Saved case | Frozen recipe, scenario and weather, prepared files in `INPUT` and case-specific records. | Prepare a rerun in a matching PALM environment. Record any path and build adaptations. |
| Domain and model input archive | The domain stores the frozen model state after interventions, before the PALM buffer. The input archive bundles the prepared files, case-specific USER_CODE files when present, recipe and domain if available, with checksums. | Inspect or extract model input. The original recipe can contain paths from the source machine. Set up the execution environment separately. |
| Scenario and analysis packages | Interventions and changes to the model, or derived GeoTIFF maps, GeoPackage, styles and tables. | Compare and analyse outputs, for example in QGIS. Use the manifest to establish which area, times and outputs are included. |
| Results ZIP | Archived results with `ablage.json`. A newer, separately published single-run report can be included as well. | Check the archived files against `ablage.json`. Each edition of the single-run report has its own checksum manifest. |
| Raw run package | TAR of the job directory with the run report. The top-level comparison directory and PID files are omitted. The server stores the archive checksum alongside the TAR. | Transfer or archive a run. Verify the TAR and the individual files recorded in the report. |
| Teaching run pair | Selected variables and time slices from two completed runs. The selection manifest and checksums identify the originals. | Reuse prepared results in class. Follow the course setup and access rules when assigning runs. |

[Case recipe (German)](../spec/fallrezept.md) ·
[Model input archive specification (German)](../spec/modellexport.md) ·
[Run report specification (German)](../spec/run-report.md) ·
[Raw package tool](../site/gemeinsam/scripts/lauf_paket.py) ·
[Teaching setup](web/en/unterrichtsprofile.md).

## Reuse results or rerun a case

1. Confirm the package's purpose and match its case ID to the report. Where an
   archive has a SHA-256 manifest, check it from the documented package
   directory against the extracted file layout. For the raw package, the
   download dialog shows the start of the TAR checksum. The delivery status
   and the server-side `<case>_roh.sha256` contain the full hash.
   Check the extracted run with `lauf_paket.py pruefen <directory>` and
   confirm the output reports zero missing and zero differing files.
2. For analysis, read the reported grid, spatial reference, output times,
   averaging and variables. Keep the report with the outputs. A result crop
   limits the available area and fields.
3. For reruns, use the full inputs, software revision and PALM setup recorded
   for the case. For LES, include the documented case-specific PALM source
   adjustments. Match the grid, time reference, process configuration and
   output settings before comparing the rerun.
4. For lessons, set up the prepared result pair in the course project and
   verify that learner accounts can see both compatible runs.

[Installation](../install/README.md#supported-systems-english) ·
[PALM corrections](palm/palm-source-corrections.md) ·
[Run management](laufverwaltung.en.md) ·
[Worked reproduction in the 0.1.0 methods report](methodenbericht/Bericht.md).
