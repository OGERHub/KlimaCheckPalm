# Site package – interface contract

<!-- source-sha256: 8987e418eca3c4b82810b0466c8eb3083b3456ffe80ac679152367e0aeae30ff -->

German source: [spec/standortpaket.md](standortpaket.md).

Original draft of 12 November 2026. The site package connects
site construction and the calculation core. The current state of this format is anchored in the
[header schema](standortpaket.schema.json),
[site reader](../core/klimacheck_core/standort.py) and
[PALM adapter](../core/klimacheck_core/palm_treiber.py).
Weather data and case initialisation have separate contracts.
[Meteorological data](../docs/meteo-schnittstelle.en.md) · [Case recipe](fallrezept.en.md).

## Structure

One folder per site. Export builds the header and rasters
from site sources. A case binds the adopted package state
through the case recipe.

| File | Contents | Required |
| --- | --- | --- |
| `paket.json` | Header: name, latitude, longitude, time zone, CRS (EPSG code), cell size in m, columns, rows, north direction, optional rectangular area subset and context extent, creation date, sources. Raster origin and rotation are in the raster georeference. | yes |
| `gebaeude_hoehe_m.tif` | Building height above ground, 0 = no building | yes |
| `boden_code.tif` | 0 in building cells; otherwise a material catalogue code or a non-overlapping package code from `materialien.json`. The shared writer uses uint8 up to 255, uint16 above that. | yes |
| `boden_typ.tif` | Explicitly assigned PALM standard soil type 1–6. 0 follows the effective soil default. | no |
| `boden_profil_code.tif` | Material or package code of the retained subsoil after a surface-only assignment. 0 follows the current material. | no |
| `herkunft.tif` | Per cell: 1 checked, 2 automatic, 3 fallback | yes |
| `gebaeude.gpkg` | Additional footprints for mapping. The current site reader uses the rasters for buildings and does not read this file. | no |
| `baeume.gpkg` | Parameter trees: points with height, crown base, crown radius in m, density class and provenance | only for parameter trees; no file means no parameter trees |
| `gelaende_m.tif` | Terrain elevation. For DGM1, in metres above the package origin `gelaende_ursprung_m_nhn` | no |
| `dom_objekthoehe_m.tif` | Object heights in metres above terrain (DOM1 minus DGM1) for drawn PALM tree crowns. LoD2 buildings are masked. Under `dom_baumhoehen`, `paket.json` contains the method and SHA-256 of the raster and both input rasters. | no |
| `veg_typ.tif`, `veg_hoehe_m.tif` | Cell vegetation (stage 1): 0 none, 1 tree, 2 hedge, 3 stand (woody vegetation area); height in m | no (only together) |
| `veg_lad.tif` | Hedges (veg_typ 2): entered LAD in m²/m³ relative to veg_hoehe; 0 = default. The PALM adapter preserves leaf area index when distributing it over whole height layers. | no |
| `veg_lai.tif` | Stands (veg_typ 3): LAI in m²/m², profile according to palm_csd (Markkanen et al. 2003); required for veg_typ 3 | conditional |
| `pflanzen.json` | PALM trees (stage 3): `{"pflanzen": [{"gattung", "x", "y", optional "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form", "herkunft"}]}`, genus as in palm_csd `tree_defaults.csv` | no |
| `gebaeude_typ.tif` | PALM `building_type` per cell; otherwise material catalogue default | no |
| `materialien.json` | Package-specific material sets: `{"boden": {code: satz}, "gebaeude": {code: satz}}` (structure below) | no |
| `wand_code.tif`, `dach_code.tif` | Building cells: code from `materialien.json` “gebaeude” for wall or roof; 0 = catalogue default | no |
| `schattendach_unterkante.tif` | Shade roof lower edge in metres above local ground; 0 = no roof. Ground and building height remain separate fields. | no |
| `schattendach_code.tif` | Shade roof cells: roof structure from `materialien.json` “gebaeude”; 0 = PALM bridge default (type 7). | no |
| `gruen_eg.tif`, `gruen_og.tif`, `gruen_dach.tif`, `gruen_dach_art.tif` | Building greening per building cell: wall fraction 0–1 (ground floor, upper floors) or roof fraction; roof type 2 extensive, 1 intensive (PALM `green_type_roof`) | no |

### Header and its readers

Shade roofs are represented in [PALM export](../docs/palm/schattendach.en.md) as
three-dimensional bodies with open air beneath. Without
shade roofs, the previous two-dimensional building export is retained.

The JSON schema describes the header, not the entire contents of the
folder. The site reader does not automatically validate against the JSON schema.
Its raster check and subsequent domain-specific checks
serve the purposes described below. Successful loading alone
therefore does not yet confirm a usable package.

| Field in the header schema | Meaning and actual use |
| --- | --- |
| `schema_version` | Required, format state `0.1`; independent of application version. |
| `name` | Required, non-empty site name; adopted into the site object. |
| `breite`, `laenge` | Required, geographical latitude and longitude. The QGIS exporter writes the lower left raster corner; the shared package writer adopts the site object's information. The actual area centre and PALM origin coordinates are calculated from the georeference. |
| `zeitzone` | Required, IANA name. The local time reader uses it for the UTC offset on the run day; the site object itself has no time zone field. Without additional header data, the shared package writer uses `Europe/Berlin`. |
| `epsg`, `zelle_m` | Required, EPSG code and positive cell size in metres; used in the site object and raster comparison. |
| `spalten`, `zeilen` | Required, positive integer raster dimensions as header information. The site object takes its shape from the building height raster; the reader does not separately compare the two header values against it. |
| `nordrichtung_grad` | Required, fixed to `0` in the schema as reference to grid north. Raster rotation is separately stored in `drehung_grad`. |
| `drehung_grad` | Optional, model north clockwise relative to grid north, −180 to 180 degrees in the schema; if absent, the site reader reads `0`. |
| `zelle_3034` | Optional, easting and northing of the 1-km cell centre of the TRY/HOSTRADA grid. For forcing assignment, the cell is determined again from the actual area centre. |
| `hoehenbezug` | Required, descriptive height reference. The terrain shift in the driver follows the separate numeric field `gelaende_ursprung_m_nhn`, not an interpretation of this text. |
| `katalog_version` | Required in the schema. If absent, the site reader uses the previous catalogue state `0.1`; the domain-specific check compares it against the loaded catalogue. |
| `kronen_dz_m` | Optional positive layer dimension; required for resolved crown volumes according to their contract below. |
| `dynamik_ausdehnung` | Optional rectangular core as four integers. Core cropping occurs in web and case readers; `lade_paket` initially loads the full raster. |
| `kontext` | Optional descriptive object with `umfang_m` and `strahlungsreichweite_m`. The surroundings actually adopted in the case are selected through the case contract. |
| `erstellt` | Required, time specification with schema format `date-time`. The site reader does not check this date; even a separate schema invocation checks date formats only with a configured format checker. |
| `quellen` | Required, list of evidence with `inhalt` and `quelle`; `stand` and `lizenz` are optional schema fields. The shared writer adopts the explicitly supplied list. |

The schema permits additional keys. These include the extensions actually used:
`gelaende_ursprung_m_nhn`, `lage_synthetisch` and `dom_baumhoehen`.
The site reader adopts the terrain origin. The web reader recognises the
synthetic location, and the DOM mapping tool reads the raster evidence;
`dom_objekthoehe_m.tif` is not a direct input field of the PALM driver.
Export, provenance and quality reports may add further metadata.
The schema does not check this additional content in detail.

### Raster checking and storage

All rasters share the same georeferenced context grid. The grid may be rotated:
`drehung_grad` in `paket.json` is the clockwise rotation of model north relative to grid north of the CRS
(as in PALM `rotation_angle`); the rasters then carry a rotated
affine transformation, and row 0 is the model north boundary. Coordinates in `pflanzen.json` and
`baeume.gpkg` are world coordinates in the package CRS.

For two-dimensional map rasters, `lade_paket` reads band 1 and
compares cell size, rotation and upper left origin against the header
or building height raster. A raster reference recognisable as an EPSG code
is compared against `epsg`; a missing reference or one not recognised as an EPSG code
is not confirmed as complete CRS evidence by this route.
Identical array shapes and permissible model values are subsequently checked by
`standortbefunde`, which the PALM driver also invokes. The stricter
crown volume check is described separately below.

The shared package writer stores heights, LAD/LAI and greening fractions
as float32; vegetation, building and roof greening types and provenance
as uint8; `wand_code`, `dach_code`, `boden_typ` and `boden_profil_code` as
int32. Two-dimensional rasters have one band. When rewriting,
it removes previously present optional files of its own for rasters, materials and
trees that the new site object no longer contains. Additional
source supplements such as building footprints or the DOM working raster are not
part of this deletion list. Additional header data and sources must be supplied
explicitly by the caller; the writer does not copy the source folder
unchanged.

If `paket.json` contains the optional numeric value `gelaende_ursprung_m_nhn`, the terrain raster must
cover the entire package area with valid elevations. The value gives the absolute elevation of the
package origin in m NHN (DHHN2016). For the static driver, the lowest point of the
subset actually used becomes `origin_z`. `zt` contains heights relative to it.
Building heights remain specified above the respective local terrain.

For purely synthetic scenes, the optional key `"lage_synthetisch": true`
in `paket.json` marks a fictitious location. Raster transformation and location parameters remain available for
the model calculation. The web interface does not retrieve official aerial imagery for these packages.

**Package material sets** (`materialien.json`): codes must not overlap the catalogue.
The web selection shows all ground sets of the loaded package alongside
system surfaces, including simple surface vegetation. New
surface and demolition measures save the selection as `paket:<Code>` or
`katalog:<Code>`. The identifier references the existing definition and
does not change its values. Earlier material names remain supported.
The teaching selection continues to check system entries by their previous
name; package identifiers require their own approval if the material list
is restricted. The information window shows saved package values and layers;
missing values follow the PALM base type according to the package contract.

Ground set: `art` (`pavement`, `vegetation`, `water`), `herkunft`, optional `albedo` (absent or
null = base type default), `emissivity`, `z0` (null = PALM base type default), base type (`pavement_type`, `vegetation_type`,
`water_type`, `soil_type`), optionally `lai` for vegetation. A custom layer list is optional;
without one, PALM defaults for the effective base type apply. A supplied non-empty
`schichten` list has exactly 8 entries in PALM soil layers (`dz_soil_default`), except for water; each layer has `art` `pavement` with
`lambda_h` [W/(m·K)] and `rho_c` [J/(m³·K)] or `soil` with PALM's van Genuchten quantities
`soil_pars`. Building set: `schichten` (4, outside → inside, each with `dicke` [m], `lambda`, `rho_c`),
`albedo`, `emissivity`, `z0`, `fenster` (fraction 0–1), optional `fenster_palm_vorgabe` (true: window surfaces receive layers, optics and transmissivity of the PALM `building_type`; then no window values in the set), optional `transmissivitaet`, `herkunft`.

The current study area is the rectangular subset
`dynamik_ausdehnung` in `paket.json`: `[z0, z1, s0, s1]`, half-open,
row 0 = north. If absent, the entire package raster applies. The previously
planned file `dynamik_maske.tif` is not evaluated by the current reader.
The web map shows the subset. Case construction can extend it by
a selected surrounding ring, as far as the package reaches.
The adopted ring belongs to the calculated domain; the core mask excludes it
from core evaluation. It is not a separate model area calculated exclusively for
radiation. A future coarser or purely radiative
context representation requires its own raster and calculation contract.
[Area cropping](../validation/palm/les_tag/fall_bauen.py) ·
[Web reader](../web/klimacheck_web/speicher.py).

## Vegetation in editing stages

Vegetation can be described using three representations that can be mixed within one site:
cell vegetation (brush, legacy logic), parameter tree (`baeume.gpkg`) and
PALM tree (`pflanzen.json`; genus and dimensions, generated by the tree generator of
palm_csd). These representations are independent of the Simple,
Teaching and Research operating levels; the profile determines tool permissions. The format is independent of
PALM. The shared adapter `core/klimacheck_core/vegetation.py`
(`lad_bad_feld`) generates LAD and BAD fields for the static driver and calls
`palm_baum.py` and palm_csd for PALM trees and area stands. Cell vegetation,
area stands and parameter trees generate only LAD; BAD remains zero for them.
The following section describes the separate input route for resolved crown volumes.

<a id="aufgeloeste-kronenvolumen"></a>

### Resolved crown volumes

A package can supply `kronen_lad.tif` and optionally `kronen_bad.tif`. Both
GeoTIFFs use the site package's CRS, origin, grid spacing and rotation.
The bands contain cell averages of leaf area density or basal area density
in m²/m³, upwards from the ground. Zero is an empty cell. All values must be
finite and non-negative. NoData is not permitted for these files.
The reader rejects even a set NoData identifier, even if no
raster cell contains that value. The domain-specific volume check
additionally checks range, shape, matching LAD/BAD bands and
building collisions. A density band with a lower edge below building height
must not carry positive density in that column.
`paket.json` specifies layer thickness in metres in `kronen_dz_m`. Band 1 starts
at the local terrain surface; its cell average belongs at half the
layer thickness. The adapter adds an empty level at height zero for PALM.
For PALM, layer thickness must match model dz.
The driver writes layers without a shift above local ground:
PALM counts LAD and BAD from the top of topography, so terrain is included
exactly once (creu, 28 December 2026, B5). In building columns, foliage moves down by the
layers that PALM fills with building there (B1).

The supplied volume determines the scenario's vegetation. `veg_typ` and
`veg_hoehe_m` can describe the same stand for the map.
Individual tree generators use separate scenarios. A measure that changes
vegetation geometry requires a new volume. The GeoTIFFs are included
in case recipe checksums. NetCDF domain export includes the volumes,
and GeoPackage export includes the two-dimensional map layers.

Since 28 December 2026, the static driver no longer writes `lad_vertical_reference`.
PALM-meteo then adds terrain exactly once at the crown top. The
KlimaCheck installation patch for PALM-meteo remains installed but acts only
when this attribute is present, and therefore not for new cases.

## Rules

- No invented values: unknown information is marked as fallback or absent.
- Parameter trees from `baeume.gpkg` without required dimensions are reported.
  PALM trees from `pflanzen.json`, in contrast, resolve missing parameters according to the
  documented order: tree entry, documented tree library,
  palm_csd default. Provenance is carried for each parameter.
- The material catalogue (codes, albedo, emissivity, layer structure, z0, z0h,
  evaporation class) is in `core/` and versioned; `paket.json` names the
  catalogue version.

<a id="erfassungsregeln"></a>

## Data entry rules

Since 28 December 2026 (creu), the shared storage routes for packages and scenario assignments check
the same rules (`standort.erfassungsbefunde`,
`erfassung_pruefen`). Against a readable previous state, only
new violations are rejected. Without a previous state, all rules are checked.
When comparing trees, changed tree data counts as new input; a
changed provenance description alone does not. Case construction
carries old entry findings forward as a limitation. Its independent structural and
parameter checks, for example for invalid window optics, continue to apply.

- **Trunk cell**: a ground-level tree (`baeume.gpkg`, `pflanzen.json`) does not stand in a building or on
  sealed pavement. Sealed types are `pavement_type` 1–8, 13, 14; open types are 9, 10, 11, 12, 15; vegetation and water are
  open. A package material in `materialien.json` can carry `"stammzelle": "offen"` or `"dicht"`; this attribute
  takes precedence. Without `pavement_type` and without the attribute: notice. During export (`standortpaket_exportieren.py`, creu,
  29 December 2026), a trunk cell on sealed pavement with `herkunft` 3 (assumed, basis_default) becomes `boden_offen`
  (catalogue 12), only that cell, and `herkunft` remains 3; `export_bericht.json` (`stammzellen_geoeffnet`: tree, location,
  row, column, old and new surface) and `paket.json` (`quellen`) name it; the Open Data import passes the count
  in `opendata_import.stammzellen_geoeffnet` to the interface. With `herkunft`
  1 and 2, and for trunks in buildings, no automatic correction occurs.
  The QGIS exporter writes findings into the package and sets `verwendbar`
  to false in the export report. The web import pipeline checks before project creation
  and does not adopt a state with entry violations.
- **Roof tree**: `auf_dach: true` (column in `baeume.gpkg`, field in `pflanzen.json`, measures `baum` and
  `palm_baum`). Only on cells with `gruen_dach` > 0 and `gruen_dach_art` 1 (intensive), height at most 10 m. Height
  and crown base count from the roof top of the trunk cell, rounded to PALM building layers.
- **Surface measure** with `"stammzellen": "behalten"` (set when saving): trunk cells of existing ground-level trees
  retain their ground when sealed pavement is assigned.
- **Window optics**: as in case construction (B20), including when no transmission is specified, using the building type's value.
- The **`stammzelle` attribute** on the package material (`"offen"` or `"dicht"`) overrides classification by
  `pavement_type`; it is preserved during loading, writing, in the material editor (`paket_zusatz`) and in new scenarios
  (C4, 28 December 2026).

### Imports (creu, 28 December 2026, new imports only)

- Hesse (INSPIRE GML): interior rings (`gml:interior`) are holes in their polygon (B12).
- Hesse and NRW: `BuildingPart` is adopted from its own surfaces and
  information; the parent building's height is not
  inherited. In Hesse, the z range of its own surfaces is the fallback;
  in NRW, the height difference between its own roof and ground. Without a derivation,
  height remains missing. The building's own surfaces are recorded separately;
  part surfaces are not additionally attributed to the parent object (B13).
- OSM: closed ways with `highway` are areas only with `area=yes`,
  otherwise only ways. Even with `area=yes`, they are also retained as ways;
  an open way does not become a polygon through this attribute (B14).
- QGIS mapping: `albedo`, `emissivitaet` (belag_edit, basis_default), `deckungsgrad` (gruen_edit) and `stamm_m`
  (baeume_edit) have no effect; populated values are listed under `ohne_wirkung` in `qualitaetsbericht.json` (B15).

These rules do not change previously saved packages. Footprints are
two-dimensional projections; separate handling of building parts
does not guarantee non-overlapping projections. Provenance and limitations:
[Imported building geometry](../docs/opendata-abruf.en.md#building-footprints-and-building-parts).

<a id="getrennte-zuständigkeiten"></a>

## Historical draft of separate responsibilities

The following part records the earlier model-neutral design. The
additional files and module roles mentioned do not state that
all these interfaces are implemented in today's PALM route.
For current case construction, the [case recipe](fallrezept.en.md),
[weather contract](../docs/meteo-schnittstelle.en.md) and site files
listed above apply. The linked physical state contract is likewise
classified as a historical draft.

The supplements envisaged there, `wetter.epw`, `wetter_try.dat`,
`initialisierung.json`, `auswertung.json` and `windpaket.json`, are not
read by the current site reader. The original roles were:

| Planned file | Role in the design |
| --- | --- |
| `wetter.epw` or `wetter_try.dat` | Hourly forcing |
| `initialisierung.json` | Initial temperatures, water states and spin-up rules |
| `auswertung.json` | Positions, evaluation heights, orientation and body parameters |
| `windpaket.json` | Diagnostic wind rasters with time/height reference and source state |

Site data, meteorological forcing, physical initialisation and
evaluation geometry have separate contracts. They are combined in the run;
no single weather reader manages all these tasks. See
model objective (`legacy/planung-eigener-kern/palm-prioritaet/modell-und-implementierungsziel.md`, in the private repository only).
Temperature/water states, wind transfer, outer boundary values and cache rules
follow the [physical state contract](physikalischer-zustandsvertrag.md).

**Site and materials:** `paket.json` carries `schema_version` and the
reference for absolute elevations. Building heights above ground remain separate
from terrain elevations. Materials contain layers, optical/thermal values,
roughness/evaporation class and provenance. Low vegetation belongs to the
ground/material model; it is not required as an additional crown volume.
Property-specific sources, uncertainties and overrides remain
possible. A checked footprint does not turn its material assumption into a measurement.

**Meteorology:** carry the source file, time zone/UTC offset, interval length,
hour beginning/end, radiation quantities and units, wind and
temperature measurement heights.
Pressure, direction and precipitation are available according to the activated
methods. The adapter reads/converts weather values; it does not create
soil temperature profiles, water stores or observer positions. A
synthetic test scenario explicitly defines the quantities it requires;
the label “Clear-Sky” alone is insufficient.

**Initialisation:** `initialisierung.json` or the explicit
initialisation configuration of the dynamic run describes temperature profiles,
water states, deep/interior boundary values and spin-up. This is a task of
`initialization` and `model` in stage 4. The early technical pass may
use prescribed surface/leaf temperatures and identifies them as
boundary conditions, not as a calculated temperature prediction.
For dynamic base mode, this includes layer temperatures, film and
soil stores, the deep soil boundary, building interior temperature and interior
heat transfer coefficient. Leaf temperatures then follow `T_leaf = T_air`.
Context surfaces without a thermal solution need a temperature rule,
for example the explicitly designated approximation `T_context = T_air`.

**Evaluation geometry:** `auswertung.json` or the run configuration specifies
position, height above ground, orientation and receiver type. Ground, façades and
people use the same radiation basis but require their respective
surface normals, absorption/emission values or body projections. This
information is processed in `receivers` and not derived from the weather file.

**Optional wind fields:** `windpaket.json` names source/version, raster,
wind speed or components, reference height, reference wind and time or
steady wind case. Raster paths and NoData are included. A speed-only
raster does not yet provide an advection direction. For shared
evaluation, wind and Tmrt rasters must be congruent or explicitly
aligned. PET wind height and UTCI 10-m reference remain separate.
Prescribed reference wind suffices for the first comfort/current/planned-state application;
URock is optional and not a mandatory part of the minimal site.

The header schema is in the repository. Inputs for calculation modes and
optional outputs follow the respective case contract.

## Open

- TRY source format and time reference are documented in the [weather contract](../docs/meteo-schnittstelle.en.md).
  Case local time follows from the site and run day.
- Representation of roof forms: mean height per cell or eaves and ridge
- Check site-dependent context requirements using obstacles, solar positions
  and convergence; no blanket minimum width as a substitute
- Machine-readable schemas and export adapters for site, weather and wind packages.
  Completed: header schema [standortpaket.schema.json](standortpaket.schema.json)
  and adapter to the PALM static driver (`core/klimacheck_core/palm_treiber.py`).
  First export from `site/`: `site/gemeinsam/scripts/standortpaket_exportieren.py` (command `site/standort.sh <ordner> export`)
  (Helios, `dynamik_ausdehnung` half-open [z0, z1, s0, s1], row 0 = north;
  `breite`/`laenge` = southwest raster corner).
  Open: weather and wind package. Site scripts are shared in `site/gemeinsam/scripts` (B1 completed).
