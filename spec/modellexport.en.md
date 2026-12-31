# Domain and model input export, version 1

<!-- source-sha256: 64f240eec1580dcc459f0106f58d7bfcdeb1b2ef5e947901e67d891bd4aeaf62 -->

German source: [spec/modellexport.md](modellexport.md).

New package-based cases save `<fall>_domain.nc` during the build. This state
contains the site **after measures and explicit tree selection**, including
the selected surrounding ring, before the PALM buffer and case adjustments. The build log
binds the file using SHA-256. Export reads this state; subsequent project changes
do not affect it. Old cases and direct legacy static cases without a site state
are not reconstructed from current project files.

## Domain NetCDF

Format identifier `KlimaCheck-Domain-1`, complete scalar site fields,
parameter trees, plants, package materials, catalogue and context as JSON attributes.
All existing site arrays are stored with their original numeric data type
under `/domain`; missing optional fields remain `null`. Boolean is stored as
`uint8` with the original data type marked. Building/vegetation heights are above ground;
terrain elevations retain the package reference. No height reference is invented.

Cell centres `/ost` and `/nord` in metres, EPSG/WKT and affine transformation in
`/crs`; rotation as in the site contract. Row 0 is model north. Identifiers are
explicitly codes, not material properties. This is a named custom
NetCDF structure, with no promise of full CF compliance or a PALM driver.

## GeoPackage for QGIS

| Layer/table | Contents |
| --- | --- |
| `modellzellen` | Polygon per grid cell; all stored raster attributes, row/column and material references for ground, wall and roof |
| `domain` | Complete outline of the stored area including context |
| `baeume`, `pflanzen` | Point positions and complete parameters as JSON, including empty layers |
| `materialien` | Non-spatial table; unique reference, category, code, name, provenance and complete definition set as JSON |
| `metadaten` | Scalar site information, catalogue and frozen context as JSON |

Material references distinguish `katalog:boden:…`, `paket:boden:…` and
`paket:gebaeude:…`; defaults and unknown assignments are explicitly named.
Join in QGIS via `boden_ref`, `wand_ref`, `dach_ref` to `materialien.referenz`.
The polygons retain every raster edge, without smoothing or aggregation.
Building height plus terrain and wall/roof codes provide a 2.5D description;
original CAD façades or lost import geometry are not invented.
Changes in QGIS are not automatically written back into saved cases.

## Complete NetCDF input archive

Format identifier `KlimaCheck-Eingabearchiv-1`. **Complete refers to the
prepared case inputs**, not to all raw data sources or outputs.
It contains all files under `INPUT/` and, where present,
the case-specific sources under `USER_CODE/`. It also includes the recipe,
build log, frozen
weather/scenario, identification, domain state, core mask, meteo YAML and, where applicable,
radiation preprocessing and web profile. The existing files under
`<fall>_paketstand/` and the analysis package belong to the output and storage workflow
of the [run](../docs/ablage.en.md#packages-for-analysis-and-reproduction).
Original input archive files are stored byte for byte under
`/dateien/datei_…/inhalt` with relative path and SHA-256; `manifest_json` lists them.
The recipe and build log are additionally available as readable JSON attributes.

NetCDF static, dynamic and domain data are additionally available as native groups under
`/modell/static`, `/modell/dynamic`, `/modell/domain`. Dimensions including
unlimited time axes, variables, fill values, packing parameters and attributes are
preserved; absolute coordinate references are converted to the group path.
The byte-for-byte originals also retain the original file format. This
duplicate storage takes space but keeps the archive directly readable and exactly
extractable. Unsupported complex types cause a visible error.

An LES without a finished dynamic driver is rejected as incomplete.
During running/queued cases, full export is blocked because
preparation could write inputs; domain export remains possible.
A missing/changed case recipe or a changed domain hash
blocks the corresponding export. Files outside the job folder are not
followed through symbolic links. The archive is not a directly runnable PALM directory;
absolute source paths in the original recipe are not silently rewritten.

All writers publish only fully closed files and never overwrite
an existing target. GeoPackage cells are streamed; NetCDF copy blocks and
original file blocks are limited to 1 MiB. On the web, the same NetCDF lock applies as
for result access. Synthetic round-trip, spatial reference, material, hash and
permission tests check these contracts; they are not physical model validation.

Web access: **Simulation → saved case recipe → Download domain and model
inputs**. See [Case recipe](fallrezept.en.md).
