# Upstream case recipe, versions 1 and 2

<!-- source-sha256: cfbcecbc9a1a0b43ade0899d4bbfe0a9ea2d2b8b09ad07cc4dad3d99a3d13be7 -->

German source: [spec/fallrezept.md](fallrezept.md).

`<fall>_rezept.json` is the binding input to case construction. It exists before
reading model geometry and before writing PALM inputs. The later
`<fall>_fall.json` documents derived quantities and references the recipe.
`projekt.json` still plans variants × climate × calculation profiles; each batch case
prepared from it receives the same case recipe as an individual web case.

The contract is checked in `core/klimacheck_core/fallrezept.py`. All fields in the
following sections are explicitly present, including `null` for
an unselected alternative or a named automatic derivation.
Unknown fields, incorrect types, invalid combinations and versions are
rejected before construction.

## Messages when working with recipes

When preparing, opening, downloading, copying or executing a
case recipe, the web API returns the error code,
typed parameters and text in the selected language under `message` for domain-specific rejections.
`detail` remains as German compatibility text. For a
file error, the file name may be shown. Server paths and the
technical details of JSON decoding are recorded in the log.
Field names in a list of expected JSON keys match the
stored recipe contract. [Message registry](../docs/i18n/meldungscodes.csv)

## Fields

| Section | Contents |
| --- | --- |
| `version`, `fall`, `jobs` | Contract version, case identifier, job root |
| `projekt` | Project identifier, domain/base model, scenario name |
| `eingaben` | Package or legacy static, frozen scenario, ideal weather or measurement series |
| `rechnung` | All previous case construction parameters with resolved defaults, plus `palm` in version 2 |
| `ausgabe` | Explicitly selected output profile `standard-v1` of the previous templates |
| `ausfuehrung` | PALM working folder, palmrun and its options, pmeteo environment; `null` for CLI-only case construction without a start configuration |
| `laufkennzeichnung` | Domain, purpose, tags and their provenance |
| `notizen` | Additional text metadata, no overriding of calculation parameters |
| `pruefsummen` | SHA-256 of input files used, including absence of optional package files, and of annual soil initialisation data (HOSTRADA months, TRY or measurement series read for the soil; project lead, 22 December 2026) |

The existing calculation defaults are in `fallrezept.VORGABEN`. Times
are local time with an explicit UTC offset. Spatial values are metres,
buffer factors explicitly multiples of h_max. With `hmax=null`, the highest
top edge of the selected scene applies. A specified height anchor acts as a lower limit.
Web case preparation inserts a project anchor if a fixed value is absent.
Vertical grid stretching starts at at least 20 m. Case
construction takes account of the top edge actually selected, the relief
of the cropped package and the fine buffer.
[Vertical grid](../docs/palm/methode-les-tagesgang.en.md#62-vertical-grid)

`sonne_ab=null` uses `von` and `bis`. Otherwise,
the last minute with solar elevation above the threshold determines the window end, rounded up to
a full local hour (default 1.5°, DECISIONS, 21 December, S0-9).
For LES and RANS, the forcing window starts at 00:00 local time
(project lead, 22 December 2026). A
shorter configured calculation duration can end the run earlier. In
surface mode, spin-up ends at the calculated end hour.
`wasser_temperatur=null` adopts
the existing weather/measurement series rule; required missing values remain
an error. `wind_min` is the case's minimum wind in m/s (0 to 10, DECISIONS W1), only with a
measurement series and only in surface mode and RANS; `null` means the default for the calculation mode: surface mode
0.5 m/s, RANS 2 m/s (`fallrezept.MINDESTWIND_VORGABE`). New LES cases always calculate with measured wind:
`null` and 0 are allowed (0 is stored); values above 0 are rejected by case creation and direct invocation
(`fallrezept.mindestwind_les_pruefen`, F2 addendum of 23 December 2026). For each hour,
`max(wind_gemessen, wind_min)` is applied exactly once when creating the recipe, both in the interface and in direct invocation of
`fall_bauen.py` (`antrieb.mindestwind_anwenden`, F1): the series copy in the job folder then carries `wind`,
`wind_min`, `wind_min_herkunft` and `wind_angehoben`, and the recipe the number; the case builder reads only this copy.
Existing recipes, including LES with `wind_min` above 0, remain readable and buildable (F3). The ideal day remains
unchanged (`wind_min` is an error there).

`vorlauf_verfahren` selects how PALM's spin-up air (`spinup_pt_mean`,
`spinup_pt_amplitude`) is fitted to the spin-up values. The
fitting window ends at model time zero. Its length is the spin-up duration rounded up to full
hours, at least 24 hours. Both
endpoints are included. `extreme`
reproduces Tmin and Tmax exactly; `wettergang` fits the hourly values
by least squares (DECISIONS, 21 December, S0-4). Default `null`: by forcing type,
measurement series (`eingaben.antrieb_reihe`) `wettergang`, ideal day `extreme`
(`fallrezept.VORLAUF_VORGABE`); case construction resolves it and records
`vorlauf_luft.verfahren_herkunft` (`rezept` or `vorgabe_antriebsart`). The spin-up duration is
24 h in all calculation modes, adjustable via `palm.surface_spinup_h` (S0-8). The field was added after the
first recipe contract. For older recipes, the reader adds defaults
for missing calculation fields from `fallrezept.NACHGETRAGEN`. If
`vorlauf_verfahren` is absent, `null` applies and therefore the default for the forcing type.
The file and checksum are preserved. Structure checking rejects unknown
fields and missing required fields.

`druckloeser` (LES only, creu, 28 December 2026): `nach_prozessen` is the default for new LES recipes
(`fallrezept.vorbereiten`); case construction sets `psolver = 'poisfft_sm'` from 8 processes (`palm_prozesse`), otherwise
`'poisfft'`, and records the result in `<fall>_fall.json` under `druckloeser`. Copies of old
LES recipes receive `poisfft` (`fallrezept.druckloeser_kopie`); otherwise copying and the course workflow adopt the template value. Surface mode
and RANS carry `null`. The field was added after the first recipe contract (`fallrezept.NACHGETRAGEN`): stored
recipes without the field receive `null` when read and build without a `psolver` line, hence with the PALM default `poisfft`;
the file and checksum remain unchanged.

### PALM parameters for research runs

`rechnung.palm` contains checked deviations from the defaults in
`core/klimacheck_core/palm_parameter.py`. The case builder uses the same object
for the namelist, vertical model levels and PALM-meteo inputs.
A recipe without this object is version 1. When copying and building existing
version-1 recipes, their files and checksums are preserved.

| Group | Adjustable values |
| --- | --- |
| Grid | Horizontal cell subdivision on site packages, `dz`, stretching, fine region and domain height |
| Atmosphere and numerics (LES) | Temperature gradient above the mixing layer, upper limit of the logarithmic wind profile, LES turbulence closure, perturbations, Rayleigh damping and maximum time step |
| Time and output | Surface spin-up, atmospheric spin-up, output interval, averaging window, output scope `output_level` and standard case `standard_case` (`school_lab`, `urban_adaptation`, `forest_stand` requiring `soil_moisture` and crowns, `expert`; the standard case defaults are then explicitly in the parameters; output levels `minimal` for surface mode and RANS, `standard` or `all` for LES; default per calculation mode; levels according to [ADR 0006](../docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)) |
| Radiation, soil and vegetation | Radiation interval and reflections, initial temperature and moisture in eight soil layers, deep soil temperature and canopy resistance |

Optional horizontal cell subdivision transfers the original
cell's data to its subcells while preserving area. It increases computational resolution. The spatial
information of the site package continues to determine the resolved input geometry.
Different computational grids remain identifiable through checking before map and
report comparisons. `rechnung.modus=rans` experimentally uses
`TKE-l` with prescribed initial profiles and periodic lateral boundaries. The
horizontal wind components receive a logarithmic height profile. The
15-minute default is stored in the recipe. This calculation mode is
available in the research workflow. [Assumptions and reference cases](../docs/palm/experten-referenzfaelle.en.md)

Surface spin-up counts up to model time zero. Atmospheric spin-up
starts afterwards and shifts the start of LES outputs. The case builder checks
output and averaging intervals against the actual time window. KlimaCheck
determines initial temperature at the midpoints of the eight PALM soil layers.
In surface mode and RANS, layer values go into the namelist; for LES,
into the PALM-meteo inputs. Both transfer routes also contain the eight
initial moisture values. Details of PALM time control and
soil layers are in the [namelist reference](../docs/literatur/literatur.md#PALMDevelopers25_10Documentation).

The build log names the stored deviations and the checksums of the
generated namelist and, for LES, the PALM-meteo configuration. The run report
shows the research parameters set in the recipe.

JSON inputs are frozen alongside the recipe before construction. Base rasters
are not copied or included in the code repository: their files
are hashed in blocks, not loaded as model fields. Changes or newly
added optional inputs block the affected new build. A
checksum replaces neither provenance/licence documentation nor model validation.

An existing frozen recipe or input copy is not
overwritten with different content. New web/batch commands additionally bind the
recipe hash. A changed recipe requires new preparation. Old cases and
old start scripts are not rewritten; old CLI arguments remain
an entry point translated into the shared contract before construction.

Commands and examples: [Tools](../docs/werkzeuge.en.md#upstream-case-recipe).

In the web interface, new recipes are created only in the permanently embedded case form under
**Plan simulation** (**Save case recipe**, `POST /api/fall/formular`); `POST /api/fall/vorbereiten`
has been removed since 25 December 2026. The recipe is displayed and offered as a JSON download; PALM input files
are created only with **Build inputs only** or **Start with this recipe**.
Both actions use only the selected recipe and its hash.
Form changes require a new recipe. The dropdown also contains
earlier plans from the same project; built cases additionally have a
recipe button in the simulation table. Old cases without recipes are not
reconstructed retrospectively. Project and teaching permissions apply through all routes.
Batch recipes can be read here; their construction/start remains in the batch workflow. Simultaneous
web build requests for the same case are rejected by a file lock.

## Case form and guided workflows

The case form is under **Plan simulation**. The Overview, Model,
Weather, Calculation and Check tabs preserve inputs when switching. Fields with
units, dropdowns and automatically determined values represent the recipe.
The application manages paths and checksums. The output profile follows
the calculation mode and any approved expert selection.

**Repeat unchanged** uses the stored
calculation parameters and frozen inputs as a template. **Save as a new recipe**
creates the case if its run identifier is still free. Batch recipes
can also supply an independent copy this way.
A current project view is not presented as historical geometry.
Custom ideal weather values require the corresponding profile permission. The date and
minimum wind of an already frozen measurement series are fixed; a different subset
requires a new case from the available series. Valid source checksums are
also required for a copy.

**Edit as a copy** adopts settings from the recipe and resolves
inputs from today's project state. In both
cases, a new build uses the rules of the case builder employed. The documented input state
of an already built case is in its build log and saved
drivers.

The Research, Teaching and Explore workflows use the same contract.
The selected workflow is recorded as `notizen.arbeitsablauf` in the new recipe. The workflows
use the same model components and permission checks. Explore is limited to
surface calculation without LES/ensemble; existing recipes remain unchanged.
In the teaching profile,
fixed calculation values and the offered project/weather/tool selections remain
binding. Browser display and API check these limits separately.

An optional custom learning path is stored in the teaching profile under `darstellung.assistent`.
It combines the existing form modules, custom text/graphics and
field labels. The recipe contract and technical parameter names remain
unchanged. [Building-block guide](../docs/web/en/unterrichtsprofile.md#assemble-a-learning-path).
