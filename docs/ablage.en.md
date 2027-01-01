# Project data storage

[Deutsch](ablage.md) · [English documentation](../README.md#english)

To reproduce a run, start with the case recipe, the inputs it binds and the
run report. The report records weather, material definitions, source revisions,
PALM adjustments and checksums. A rerun requires a compatible PALM and
KlimaCheck environment and the complete case inputs. The NetCDF input archive
contains the prepared inputs and their context. The analysis package supports
further work with results. The teaching pair contains selected outputs for
classroom use. [Input archive (German)](../spec/modellexport.md) · [Teaching pair (German)](methodenbericht/README.md#lernpaar).

Status as of 14 November 2026. Project lead decision: studies are kept in data
folders, separate from the code. Their revisions can be tracked for research.

## Overview of inputs, cases and outputs

```
INPUT (KC_DATEN/projekte/<p>/)          COMPUTATION (server)               OUTPUT
eingaben/  Raw data with HERKUNFT.md
   │ standort_bauen.py
   ▼
paket/     Site package ───────────┐
varianten/ Scenario (interventions)┼─► fall_bauen.py ─► KC_JOBS/<fall>/ ─► PALM ─► OUTPUT/*.nc
Forcing    Profile or series ──────┘   freezes inputs                               │
                                                                                     ▼
                           Scenario package · Run report · Analysis package · Raw package (on demand)
```

| Package | Contents | Location | Produced by |
| --- | --- | --- | --- |
| Site package | Base model rasters (building height, terrain, pavement, vegetation, wall and roof codes, greening), `materialien.json`, `paket.json` (location, EPSG, rotation), `bericht.json` (import warnings). | `projekte/<p>/paket/` | `standort_bauen.py` (`projekt.py basis`) |
| Scenario | Interventions relative to the base model. | `projekte/<p>/varianten/<name>.json` | Web interface or manual editing. |
| Forcing | Weather profile or observation/TRY series with provenance. | `gemeinsam/klima/…`, `projekte/<p>/klima/…` | `antrieb_bauen.py`, `reihe_bauen.py` |
| Case | Bound recipe, `INPUT/` (static driver, namelist, and dynamic driver when LES forcing has been prepared), case-specific sources in `USER_CODE/`, frozen scenario, forcing and build record. After the run, `OUTPUT/` and `MONITORING/`. | `KC_JOBS/<fall>/` | `fall_bauen.py`, PALM-meteo, PALM |
| Scenario package | Interventions as GeoPackage, model state and differences from baseline as GeoTIFF, manifest with scenario checksum. | `KC_JOBS/<fall>/<fall>_szenario_paket/` | `fall_bauen.py` |
| Run report | HTML, JSON and `.sha256` with case summary, inputs and provenance, material definitions, output, PALM adjustments, namelist, metrics and checksums for all run files. Older runs can have a second edition `<fall>_bericht_v2.*`. Package revision under `<fall>_paketstand/`. | `KC_JOBS/<fall>/<fall>_bericht.*` | `klimacheck_web.bericht` |
| Single-run report 1.1 | Versioned JSON, HTML in German and English, SHA-256 manifest. Available from the run list or individually via the web API. | `ergebnisse/<fall>/berichte/` in the project or the general results store. Later publication via `KC_REPORTS` or `KC_DATEN/berichte/`. | `klimacheck_web.ablegen` and `klimacheck_web.run_report`. [Report contract (German)](../spec/run-report.md#bericht-beim-ablegen) |
| Analysis package | GeoTIFF per quantity and output time, QML, GPKG and CSV for the study area only. | `ergebnisse/<fall>/analyse/` | `klimacheck_web.export` |
| Results store (layer 2) | Report, `lauf/` (with the clipping manifest `<fall>_ausgabe.json`), `szenario_paket/`, `analyse/`, `ablage.json`, editable `notiz.md` excluded from `ablage.json`. | `projekte/<p>/ergebnisse/<fall>/` | `klimacheck_web.ablegen`, called automatically after each run. |
| Raw package (layer 3) | TAR of the job directory, verifiable against the report. | `KC_PALM_ARBEIT/LIEFERUNG/` | `lauf_paket.py packen`, on demand. |

See [Three layers](#three-layers-inputs-results-and-raw-output) for mirroring and version control.

## Packages for analysis and reproduction

| Item | Contents | Use and provenance |
| --- | --- | --- |
| Site package | Model rasters, material definitions, georeferencing and import report. | Starting point for building a case with scenario and weather. Input provenance is recorded in the project and package report. |
| Case folder | Bound recipe, weather and scenario, generated `INPUT` files and case-specific configuration. | Rerun with documented software revisions, required PALM sources and process configuration. The report lists inputs and checksums. |
| Domain and input archive | The domain stores the frozen model state after interventions and before the PALM buffer. The archive contains prepared drivers, any USER_CODE and recipe files with checksums, and the domain where available. | Inspect or extract model inputs. Set up a compatible PALM working environment before starting the case. |
| Scenario and analysis packages | Interventions, model state or derived maps and tables, depending on export. | Spatial analysis and QGIS. The individual export records output scope and clipping. |
| Results ZIP | Archived results with `ablage.json`. A separately published newer single-run report may also be included. | `ablage.json` lists the archived files. Each edition of the single-run report has a separate checksum file. |
| Raw package | TAR of the job directory with the run report. Top-level comparison directories and PID files are omitted. The server stores its checksum beside the TAR. | Archive transfer. The TAR and the reported run files can be verified separately. |
| Teaching pair | Selected output times and variables from two prepared runs. | Classroom use without running a new simulation. AUSWAHL.json and SHA256SUMS record selection and provenance. |

[Case recipe (German)](../spec/fallrezept.md) · [Input archive (German)](../spec/modellexport.md) · [Raw package tool](../site/gemeinsam/scripts/lauf_paket.py) · [Teaching pair (German)](methodenbericht/README.md#lernpaar).

## Root and layout

`KC_DATEN` is configurable. The default `~/klimacheck_daten` is defined in
`core/klimacheck_core/ablage.py` and for the shell in `install/lib.sh`,
`web/starten.sh` and `site/standort.sh`. On hal2 it is `/datadisk/klimacheck_daten`.
Subdirectories including `pakete`, `szenarien`, `batches` and `protokoll` follow
the root unless their own variables are set. `install/04_klimacheck.sh` writes
`KC_DATEN` into the environment file. The root is a separate Git repository.

```
<KC_DATEN>/
  projekte/<projekt>/           one project = one base model (model_base, scenario "ist")
    projekt.json                project recipe: base, variants, weather, runs (projekt.py)
    basis/standort.json         site recipe (standort_bauen.py), source download (open data)
    basis/bericht.json          report from the last package build
    eingaben/                   raw data with HERKUNFT.md, also the site folder for download
                                (standort.json, courtyard, QGIS project, data/, inputs/) and station data
    paket/                      built base model (site package)
    varianten/<name>.json       adapted models (model_adapted), scenarios with interventions
    klima/<rezept>.json         forcing recipes (antrieb_bauen.py), built into klima/<rezept>/
    klima/<name>/               observed series (reihe_bauen.py, antrieb_bauen.py): <name>_protokoll.json, HERKUNFT.md
    export/                     results for QGIS
    MANIFEST.sha256             checksums of large files
  gemeinsam/                    shared by several projects
    klima/meteo/<name>.json     weather profiles (idealised forcing, web interface)
    klima/try/<zelle>/          DWD TRY files for one cell with HERKUNFT.md
    dwd/<station>/              raw DWD data (dwd_holen.py)
    MANIFEST.sha256
  batches/                      batches (currently shared across projects)
  protokoll/                    web interface log
```

## Project copies between installations

The interface exchanges an independent copy of the base model and all scenarios
as a ZIP. `projektkopie.json` records format `klimacheck-projektkopie`, version 1,
the source project, creation time, existing scenario types/tags and a SHA-256 for
each file. Under `projekt/` it contains:

- `paket/`: the actual base package, including a previously shared base;
- `ist.json`: a frozen baseline scenario, including an existing mapping variant
  that represented the baseline;
- `varianten/*.json`: all current variants;
- `projekt.json`: the original title and short name;
- available project `eingaben/`, `basis/` and `HERKUNFT.md`; when exported by the
  base project's lead or an admin, its sources also appear under `basisquellen/`.

Import creates a new root project with its own `paket/` and local `ist.json`.
It retains the title, interventions and scientific descriptions, and assigns a
new project short name. Base model and scenario files are copied without matching
existing domains. Source and destination remain independent. Package and input
provenance are preserved.

The importing account owns the new private project. Source accounts and access
permissions are not transferred. Machine data, weather/calculation recipes,
queues and results are excluded. Binary endpoints:
`GET /api/projekt/kopie?standort=<project>` and
`POST /api/projekt/import?name=<new_id>&titel=<optional>` with a ZIP body.
Existing permission-table and modelling rules apply.
[Instructions](web/en/anleitung.md#project-copy-with-base-model-and-all-scenarios).

## Sites and projects

Decision of 15 November 2026 (project lead), using the existing folder layout:

- **Site** means a location and base model with its position, inputs and
  provenance, site recipe, package, templates (`eingaben/planung/`) and
  **curated weather data** (`klima/`). A project with its own `paket/` is also
  a site. This includes the existing projects (`liebig`, `steinmuehle`,
  `opendata_steinmuehle`) and packages in the older storage layout (`legacy_hof`).
- **Project** means work at a site with a separate question, for example by a
  school group. A project without `paket/` refers to its site via
  `"standort": "<standort>"` in `projekt.json`:

  ```
  projekte/sus1/
    projekt.json      {"titel", "standort": "legacy_hof", "varianten", "klima", "rechnung", "batch"}
    varianten/        project variants
    klima/<name>/     project versions of modified weather series, with lineage and changes
    ergebnisse/       project cases (case names include the project prefix, e.g. sus1_…)
  ```

  `projekt.json` also contains `titel` and `kuerzel` (run name prefix, creu,
  29 December 2026), and `<KC_DATEN>/laufkennungen/<kennung>.json` is the run
  ID registry. A project in the older layout (`KC_PAKETE/<id>/`, for example
  `legacy_hof`) stores the title and prefix in `projekt.json` next to
  `paket.json`. This file is separate from the package files and leaves
  existing run IDs intact.

Case name and job folder (creu, 29 December 2026, `speicher._kennung_vergeben`):
`<kürzel>_<szenario>_<kennung>`, for example `liebi_1_liebig_2027_plan_8e15ec3e`.
`<kürzel>` comes from `projekt.json` (at most eight characters from a–z, 0–9
and `_`, entered on creation or suggested as `<first 5 letters of title word>_<n>`).
`<kennung>` is the checksum of the calculation parameters
(`core/klimacheck_core/laufkennung.py`, excluding process count and pressure
solver). Identical parameters produce the same name and refer to one run.
The **Parameters** button next to the run selector, `scripts/kennung.py`
and `<fall>_kennung.txt` show the parameters for a name. The registry
`laufkennungen/<kennung>.json` records them without requiring the run folder.
Runs predating 29 December 2026 keep their names
(`kc_<projekt>_<szenario>[_ofl|_rans][_<wetter>_<JJJJMMTT>]_<fallkennung>_<n>`).

- **Plan for fictional sites in the older storage layout.** The GeoTIFF plan
  is in `gemeinsam/standortplaene/<standort>/eingaben/planung/`. Projects at
  the same site display that plan as well.
- **Weather data.** The site curates its weather data. A project refers to the
  data (`"reihe": "../<standort>/klima/…"`) and stores its own version if it
  makes changes. Returning a series to the site requires deliberate curation
  and a provenance check.
- **Creation.** Use **+ Project** in the header to create a project at the site
  of the selected project. It references the site project's weather and runs.
  For a project linked to another site, `projekt.py` directs the user to the
  site for base build, download and courtyard commands.
- **Possible later layout.** Sites may move to `standorte/` under the same
  concept.

The code repository keeps tools, country recipes (`site/gemeinsam/laender/`),
standard calculation profiles, tests and documentation. Runs
(`~/dev/_palm_runs/JOBS`) remain outside the repository. A project knows its
cases from the batch. Analysis takes place under `export/` and `ergebnisse/`.

## Three layers: inputs, results and raw output

Project lead decision, 15 November 2026. The data folder may be distributed
as Git clones. The server is authoritative and is responsible for running
cases and storing results. Distributed copies are read-only mirrors.

| Layer | Contents | Location | Distributed access |
| --- | --- | --- | --- |
| 1 Inputs | Package, variants, series, batches. | `KC_DATEN`, Git. | Clone. |
| 2 Results per case | Bilingual single-run report package, run report for raw package verification, build record and PALM namelist, scenario package, analysis package for the study area (GeoTIFF per quantity and one band per output time, GPKG, CSV). | `projekte/<p>/ergebnisse/<fall>/`, or `ergebnisse/<fall>/` without a project. Text in Git, rasters and GeoPackages with checksums in `ablage.json`. | Mirrored. |
| 3 Raw output | `OUTPUT/*.nc`, drivers and logs (GB per case). | Server only, `KC_JOBS/<fall>/`. | On demand. |

- **Layer 2** is written once by `python -m klimacheck_web.ablegen <fall> --git`.
  Each run calls it after `FERTIG`, including batch runs. [Run management](laufverwaltung.en.md).
  For batches created before 0.9.25, archive manually using
  `… ablegen --batch <name> --git` (more than once if needed), `--projekt <id>`
  or `--alle`. Only the files in the result folder are included. The report
  checksum is recorded in Git.
- **Layer 3** is supplied as a TAR in `KC_PALM_ARBEIT/LIEFERUNG/` by
  `site/gemeinsam/scripts/lauf_paket.py packen <jobordner>`. Under
  **Results → Download**, the interface offers the results ZIP and the raw
  package. The compute server packs the raw package. The dialog displays
  the full TAR checksum. The delivery status and server-side
  `<fall>_roh.sha256` contain the full SHA-256. In the extracted job
  directory, `lauf_paket.py pruefen <ordner>` compares the files with
  `lauf.pruefsummen` in `<fall>_bericht.json`. A full match requires the
  output to report zero missing and zero differing files; only then is the
  exit code 0. Missing or differing files result in exit code 1.
- **Rasters stay outside Git**, including Git LFS (decision of 15 November
  2026). A single surface-mode case already stores about 84 MB of GeoTIFFs,
  and a series has dozens of cases. A data clone contains only the text
  files of layer 2 (report, metrics, build record and `ablage.json`).
  Rasters are obtained like layer 3 and checked against `ablage.json`.

## Commands

`site/projekt.sh` loads the environment file and calls the project runner.

```bash
site/projekt.sh                     # list projects
site/projekt.sh liebig              # status
site/projekt.sh opendata_steinmuehle laden   # fetch open data and open QGIS (download source)
site/projekt.sh opendata_steinmuehle hof     # transfer the courtyard boundary to campus_edit
site/projekt.sh liebig basis        # build the base model from basis/standort.json
site/projekt.sh liebig klima        # build forcing from measured series
site/projekt.sh liebig faelle       # create a batch with all cases
site/projekt.sh liebig faelle --rechnung oberflaeche_standard   # short surface-mode runs only
site/projekt.sh steinmuehle faelle --klima messung_20260627      # measured day only
```

## Base model from open data

The site recipe `basis/standort.json` uses `download` for the state's open data
(decision of 22 December 2026).

| | `download` |
| --- | --- |
| Inputs | Site folder `eingaben/`: `standort.json` (state, centre, extent, courtyard, GeoPackage), courtyard GeoJSON, QGIS project, `data/`, `inputs/`. |
| Fetch data | `site/projekt.sh <p> laden` (state adapter), map any missing features in QGIS, then `site/projekt.sh <p> hof`. |
| Build | `site/projekt.sh <p> basis` → `standortpaket_exportieren.py` (options under `export`). |
| Result | `paket/` with `rezept.json`, `eingaben.sha256` and `bericht.json`. The old package is moved to `.sicherung/`. |
| Projects | `opendata_steinmuehle` |

When DGM1 is enabled, the package builder includes `gelaende_m.tif` and the
NHN datum. The export records DGM1 provenance and input checksum. The static
driver retains the absolute vertical reference through `origin_z`.
[Site package (German)](../spec/standortpaket.md)

## Rules

- **Name.** The project folder, `name` in the site recipe, and the interface
  site ID are identical. `titel` is the display name in the package.
- **Paths in recipes** are relative to the recipe file's directory. Shared data
  is reached via `../../gemeinsam/…` (from `basis/` or `klima/` within a
  project, `../../../gemeinsam/…`). Other projects are reached via
  `../../<projekt>/…`. “~” refers to the home directory.
- **One location for each item.** Variants and weather profiles reside in
  the data folder and are named in the project recipe. A forcing recipe
  belongs to one station and period. Other projects refer to it.
- **Prepared series.** In the project recipe, an observation can directly
  specify a series built with `reihe_bauen.py`:
  `{"name": "try2015_hitze", "art": "messung", "reihe": "klima/try2015_hitze/try2015_hitze_protokoll.json", "tag": "2015-07-09"}`.
  Supply exactly one of `rezept` or `reihe`. A full series built with
  `reihe_bauen.py --ganz` can also be used, for example
  `"reihe": "../../gemeinsam/klima/try/508068087732/reihen/try2015_somm_508068087732/try2015_somm_508068087732_protokoll.json"`.
  The case extracts the day. `"wind_min": 0` sets the case minimum wind.
  [Forcing, 4.10 (German)](palm/antrieb-wege.md#410-gesamtreihe-und-kalender).
- **Provenance.** Each input has `HERKUNFT.md` or `herkunft.json`
  with provider, identifier, period, retrieval date, licence and processing.

## Version control

- Git tracks all text files (JSON, Markdown, CSV, checksums).
- The data folder's `.gitignore` excludes large and binary files (rasters,
  archives, GeoPackages, spreadsheets, PDF) and `archiv/`.
  `MANIFEST.sha256` records their paths and checksums per project and in
  `gemeinsam/`:

  ```bash
  $PY site/gemeinsam/scripts/daten_manifest.py gitignore   # generate .gitignore once
  $PY site/gemeinsam/scripts/daten_manifest.py schreiben   # after changes to large files
  $PY site/gemeinsam/scripts/daten_manifest.py pruefen     # compare files against the repository
  ```

- For publication, include the large files and manifest in an archive such as
  Zenodo. The manifest documents that the files match.

## Transition

- The web interface looks first for packages and variants in `projekte/<id>/`,
  then in the older layout (`pakete/<id>`, `szenarien/<id>`).
  `legacy_hof` (burn test) and Helios remain there for now.
  `OpenData_Steinmuehle` has been the project `opendata_steinmuehle` since
  14 November 2026.
  The observations of 27 June 2026 belong to `opendata_steinmuehle`.
