<!-- source-sha256: 19e60c6e47fbf1a858068ef90c46abc17b6af3b7955f73c240e39965d8626a5a -->

# OpenData retrieval and supplementary mapping

German source: [OpenData-Abruf und Nachkartierung](opendata-abruf.md).

Initial version of 5 December 2026 on starting code `fa12c05`, with OpenData import from
`693fc03`; subsequently extended section by section for development of 0.3.
The descriptions were checked on 31 December 2026 against the code based on `b5f4d0e`
plus the working tree; the scope and limits of the checks are given at the end. The browser creates a
rasterised evaluation core and a mapped margin. The site package builder
checks the raster after retrieval. The mapped margin and the homogeneous PALM computational
buffer selected later during case building serve different purposes.
[Site building](../site/README.md) · [Package contract](../spec/standortpaket.en.md)

## Data layers and completion criteria

| State | Layer and source | Function and retrieval area | Requirement and completion criterion |
| --- | --- | --- | --- |
| Hessen | HVBG LoD2, INSPIRE WFS `bu-core3d:Building` | Footprints and heights for the core and mapped margin | Required. The code checks WFS members and model geometry. If paging is excluded, it uses the single retrieval specified by the service. An available numeric hit count must agree with the response pages accepted. |
| NRW | Geobasis NRW LoD2, CityGML tiles | Footprints and heights for the core and mapped margin | Required. All intersecting available tiles are downloaded and read. For HTTP 404, the official tile index determines whether a tile is offered. A listed but missing tile blocks the import. |
| Hessen and NRW | OpenStreetMap via Overpass | Ways, areas with the queried tags and tree points. OSM material suggestions apply to the core and mapped margin. Tree points remain references and receive assignments in the editable core. | Required retrieval of the defined selection of ways and tree points. An empty response is allowed. A response with an Overpass error message in the `remark` field is considered incomplete and triggers the next retrieval attempt. The selection contains no OSM relations. |
| Hessen | ALKIS, simplified HVBG WFS, land-use areas | Reference for supplementary mapping. The adapter retrieves the entire geodata window; the browser shows the objects in the core. | Optional. Feature type and paging capability come from the capabilities. With paging, response pages are read up to the evidenced hit count or the end. A service without paging is requested using its specified single-request size. |
| NRW | ALKIS, simplified Geobasis NRW WFS `ave:Nutzung` | Reference for supplementary mapping, with the same area reference as in Hessen | Optional. The same completeness check as in Hessen, using the NRW service's capabilities. |
| Hessen and NRW | Official DOP via WMS | Background for supplementary mapping in the selected map extent | Separate browser overlay. A DOP retrieval is not part of package checking and changes no model input. |
| Hessen and NRW | DGM1, Hessen `he_dgm1` via WCS, NRW 1 m GeoTIFF tiles | Terrain height for the core and mapped margin | Required for new browser imports. The adapter aligns the heights with the model raster and checks for complete coverage without gaps. |
| Hessen and NRW | DOM1, Hessen via WCS and NRW as official GeoTIFF tiles | Surface height for the core and mapped margin | Optional. Object heights are calculated from DOM1 and DGM1 only after complete retrieval. |
| Hessen and NRW | Official soil maps | Soil units and soil properties as a basis for mapping subsurface soil | No import path yet. The state adapters and DGM1 package builder do not import official soil profiles. |
| Hessen | Municipal tree register | Potential positional reference for trees | The current adapter has no municipal import. OSM tree points remain the available reference. |
| NRW, Cologne | Official City of Cologne tree register via WFS | Individually maintained municipal trees as a positional reference for the core and mapped margin | Optional. The service supplies the feature type and CRS. The adapter checks hit count, response pages, object identifiers and point location. In the browser, points within the core are offered under **Imported objects → Tree register**. |
| NRW | Historical Cologne ArcGIS mirror in the Helios configuration | Optional positional reference where available for the retrieval area | Only when the service is configured. Object IDs are determined first, then geometries are checked against this list in limited blocks. The general browser form does not configure the historical service. |

Providers, service identifiers, spatial coverage and licence evidence for the state sources are recorded in the [Hessen](../site/gemeinsam/laender/he.json) and [NRW recipes](../site/gemeinsam/laender/nrw.json). OSM is identified as Open Database License 1.0 in the import log. For a separately provided municipal tree dataset, the date of the data, coverage and licence must be recorded before use.

The Cologne WFS is queried when the retrieval window intersects the search area. The search area is a generous rectangle around Cologne Cathedral and may include neighbouring municipalities. The actual geodata window is queried. Raw responses, source, licence, retrieval time and checksums remain documented in the project. The selected tree position and source identifier enter the scenario when assigned. Available Cologne heights and crown dimensions are offered as preselected values; missing dimensions and crown parameters are added during mapping. [Official register](literatur/literatur.md#koeln_baumkataster_wfs) · [Cologne Statistical Yearbook](literatur/literatur.md#koeln_statjahrbuch2024_stadtgebiet)

A WFS hit count is taken from the FeatureCollection or a `hits` query. The code checks members and repetitions against the response and records request URLs and file checksums in the provenance. Services without a hit count may supply data whose completeness cannot be established from the response. This also applies when retrieval is technically successful. [Retrieval check](../site/gemeinsam/scripts/wfs_abruf.py) · [Shared sources](../site/gemeinsam/scripts/quellen.py)

| Retrieval status | Meaning for project import |
| --- | --- |
| `OK` | Retrieval of the intended query completed. Any different number of objects actually accepted for modelling is recorded in the log. |
| `EMPTY` | The source supplied no objects for the query. This makes no statement about what actually exists on the ground. |
| `OUTSIDE_COVERAGE` | The entire retrieval window is outside the source area reported by the Cologne WFS. The capabilities and their checksum are stored. No object query is made. |
| `INCOMPLETE` | A limit, missing response parts or a contradiction is evidenced. For a required layer, the project is not created. |
| `FAILED` | Retrieval or processing failed. For a required layer, the project is not created. |
| `UNVERIFIED` | Objects were supplied, but the available response does not establish completeness. The import displays this limitation. |
| `NOT_CONFIGURED` | No service is set up for the optional source. |
| `NOT_RUN` | The import ended before this query was started. |

For a new browser project to be accepted, the required layers must
report `OK`, `EMPTY` or `UNVERIFIED`; DGM1 separately requires
`OK` exclusively. An unverified completeness status for another required layer is
therefore accepted as a limitation, not as evidence of completeness.
Package building and the mapping check must also succeed
before the prepared project is registered and transferred to its destination.
A failed optional DOM1 retrieval does not prevent this transfer
when DGM1 is complete; in that case, the DOM-based tree-height preview is unavailable.
The provenance file and stored retrieval overview also record
optional errors. This concerns project import, not control
of a PALM calculation.

During import, the adapters store the current query as `RUNNING` and each completed layer status. The web server ends state-data retrieval after 180 s without a progress message. Each processing step started and HTTP response blocks actually read update progress in the import log. An ongoing retrieval has no overall time limit. For NRW LoD2, each request still has at most 10 s for connection establishment and 30 s for individual read waits. The log names the requested tile and the number of bytes read. During CityGML processing, it reports the number of buildings read. Package building after state-data retrieval has its own deadline. [Web importer](../web/klimacheck_web/opendata.py) · [Tile retrieval](../site/gemeinsam/scripts/nrw_lod2/nrw_tile_download.py)

In the import dialog, an animated row of tiles indicates the running task. The text display names the source and amount received in the latest HTTP response. Counting restarts when a new response begins. During subsequent package building, the dialog displays the build phase.

The import record shows, for each layer, its source and retrieval area in data storage, its status and the number of accepted objects. In the browser, **OpenData import** shows the actual rasterised core dimensions, retrieval status and area with default paving in the baseline. An area snapped outwards may differ from the entered dimensions when side lengths are odd. **Unassigned surfaces** shows only open-space cells with provenance code 3 in the selected scenario and totals their area. These raster cells are not part of the list of imported source objects. After a surface is assigned, the cell disappears from this view and appears under **Provenance** as **set in scenario**. Existing package values retain their meaning. This special display is derived from scenario measures and is not a new code in the site package. [Browser importer](../web/klimacheck_web/opendata.py) · [Scenarios](../core/klimacheck_core/szenario.py)

## Basis for digitised dimensions and properties

An imported OSM/ALKIS geometry retains its source identifier. A source polygon may represent a land use and contain several actual surface materials within that use. The selected surface or crown parameters come from the scenario assignment. For freely drawn areas, the geometry is the stored digitisation. The source and date of the drawing reference used can be recorded in the scenario description. Aerial image, plan or source geometry establishes location. A layer sequence, hydraulic properties, roof construction or insulation requires its own technical basis.

Areas without a specific assignment receive the default paving listed in the site recipe. Beneath paved areas, the catalogue uses PALM's medium soil type as an assumption. For older packages and CLI exports without `gelaende_m.tif`, model terrain is flat. New browser imports require DGM1. LoD2 supplies geometry and height. The default building uses the catalogue's PALM type if no building type is assigned. Roof and wall sets require their own building-related material definitions in the package. [Catalogue](../core/klimacheck_core/materialkatalog_v0_1.json) · [Materials and raster contract](../spec/standortpaket.en.md)

## Building footprints and building parts

The state adapters capture buildings and building parts from their respective
own surfaces. Subordinate `BuildingPart` surfaces are not read again
as surfaces of the parent building. This does not mean that
all two-dimensional projections are mutually free from overlap.

| Import | Footprint | Height above ground |
| --- | --- | --- |
| Hessen, INSPIRE GML | Projection of the object's own polygon surfaces; inner rings remain holes. If suitable higher surfaces are available, their projection is used. The geometric classification is heuristic and remains marked as requiring checking. | Primarily the object's own `heightAboveGround`, otherwise the z range of its own surfaces. |
| NRW, CityGML | The object's own `GroundSurface`, alternatively projected `RoofSurface` with an appropriate check notice. Inner rings remain holes. | Primarily the object's own `measuredHeight`, otherwise the difference between the highest roof point and lowest ground point, if both are available. |

A building part does not inherit its parent building's height. Without suitable
information or geometry of its own, the height remains missing. The package export
lists such objects in `export_bericht.json` under `gebaeude_ohne_hoehe`;
it does not add a substitute height. Source and derived height reference remain
identifiable in the import data. Before modelling, check footprints and heights
against local knowledge or suitable references.
[Hessen reader](../site/gemeinsam/scripts/hessen_wfs.py)
· [NRW reader](../site/gemeinsam/scripts/nrw_lod2/citygml_import.py)
· [Package export](../site/gemeinsam/scripts/standortpaket_exportieren.py).

In QGIS export, the material assignment and catalogue determine the parameters.
The mapping fields `albedo` and `emissivitaet` in `belag_edit` and
`basis_default`, `deckungsgrad` in `gruen_edit` and `stamm_m` in
`baeume_edit` do not change model values. Filled entries,
including the numeric value `0`, appear in `qualitaetsbericht.json`
under `ohne_wirkung`. This numeric value must be distinguished from an
empty field. Custom material or vegetation parameters are set through the
material definitions and mapping tools provided for this purpose.

## Terrain heights in Hessen and North Rhine-Westphalia

The Hessen WCS test retrieval of 13 November 2026 is documented in the source recipe and commit `5e59869`. Terrain transfer into the Static Driver was first checked for Steinmühle using the separate ENVI-met path. Browser patch `693fc03` still used the OpenData site export without terrain. [Hessen source recipe](../site/gemeinsam/laender/he.json) · [OpenData site export](../site/gemeinsam/scripts/standortpaket_exportieren.py)

The state adapter downloads the DGM1 extent including the mapped margin. Hessen uses WCS coverage `he_dgm1`. In NRW, the adapter uses the official tile index to select the most recent available file for each intersected tile. DHHN2016 elevation data are aligned to the EPSG:25832 model grid using nearest neighbour. File identifiers, licence, retrieval area and SHA-256 checksums are recorded in the retrieval record. Package building checks the checksum, raster alignment and complete coverage. It writes `gelaende_m.tif` relative to the lowest terrain point in the package area and records that point's NHN elevation. The Static Driver shifts the origin to the lowest point of the computational domain actually used. `origin_z` contains that point's absolute elevation, `zt` the relative terrain heights. [Package contract](../spec/standortpaket.en.md)

In NRW, the tile year is the most recent entry in the queried index for each
intersected tile, not a uniform acquisition year for the whole
area. Raster preparation expects single-band 1 m GeoTIFFs, a
suitable horizontal coordinate reference and metres as the elevation unit.
NoData, the missing value −9999 and uncovered cells must not leave a gap
in the finished raster. During subsequent package building,
raster bytes are checked again against the stored SHA-256 record, along with grid alignment and
coverage. DOM1 uses the same raster preparation;
package export requires the same vertical datum as DGM1 before subtracting
the two rasters.
[Elevation raster adapter](../site/gemeinsam/scripts/dgm1.py) ·
[Package export](../site/gemeinsam/scripts/standortpaket_exportieren.py).

Existing packages without DGM1 remain readable. For existing command-line recipes, `"dgm1": true` can be set in the site configuration. In the browser, absolute elevations are displayed in the cell query as **Terrain elevation above NHN**.

## Official soil data

Hessen offers the HLNUG's statewide BFD50 as WMS, WFS and file downloads. Soil units and main soil groups provide a regional basis. Settlement, industry and transport are shown separately. The BFD5L soil-texture display is based on agricultural land and grassland assessment. It does not establish a measured profile for a schoolyard. [HLNUG geoservices](literatur/literatur.md#hlnug_geodienste_boden) · [BFD5L, method 46](literatur/literatur.md#hlnug_bfd5l_m46). The BFD50 documentation describes profiles as idealised and their explanatory value in settlement, industry and transport as limited; those areas concern potential natural soil characteristics ([BFD50, p. 6](literatur/literatur.md#hlnug_bfd50_bodenkarte)).

For NRW, the Geological Service offers the statewide BK50 as WMS and GeoPackage. Topsoil texture group, soil type and hydraulic properties must not be equated. Reproducible import requires the dataset version, original attributes and a record of clipping to the project area. The product page links to the Atom feed and download directory; the GeoPackage is listed there in EPSG:25832. The product page and directory were checked, not the attributes in the ZIP file. [GD NRW, BK50](literatur/literatur.md#gd_nrw_bk50) · [Download directory](literatur/literatur.md#nrw_isbk50_download).

For use as a drawing reference, a georeferenced view with source identification is sufficient. For automatic PALM pre-assignment, the attributes used, their depth references and their translation to PALM soil types must be checked and documented for both data models. Soil polygons describe a different scale of information from the 1 m model grid. A raster image can be displayed via the GeoTIFF drawing reference. A downloaded soil GeoPackage can serve as a vector reference; its official soil-texture codes are not automatically translated into PALM classes. Missing information and artificially altered areas need a visible status. The current material catalogue and manual scenario assignments continue to supply the model values.

## Drawing references and profile mapping

### GeoPackage in the map window

Automatic import uses robust public baseline data. Municipal services differ in formats, attributes, coverage and availability. Project-specific uploads allow the existing representation to be refined while keeping automatic import limited to a verifiable set of sources. The web help names services, downloads and points of contact for Hessen and NRW. [Web manual](web/en/anleitung.md#geodata-sources)

After a GeoPackage upload, the browser selects the first usable
vector layer. The reader processes all spatial layers and groups
areas, points and lines separately. It projects geometries into the
model coordinate system and stores mapping objects clipped to the evaluation
core. Layers without a coordinate reference or usable overlap
appear in the findings. The original file remains unchanged in the project;
SHA-256 checksum, upload time and source, and where supplied the data version and
licence, are recorded in the provenance record. If identical file bytes are uploaded again,
the first stored reference version and its provenance remain in place.
GeoTIFFs remain separate drawing references. Their record includes,
among other things, original name, checksum, upload time, note and raster reference;
it creates no material assignment.
[Vector references](../web/klimacheck_web/vektorvorlagen.py) ·
[Raster display](../web/klimacheck_web/plan.py).

- **Supplementary mapping.** Display and select tree locations and areas from a freely named layer. Transfer the selected geometry and source identifier to the scenario. Missing model parameters can be added during selection. An orchard polygon serves as an area reference. Individual trees each need a position.
- **Adopt existing assignments.** Known catalogue surfaces and valid PALM soil codes, along with the tree parameters listed below, are transferred to mapping fields when selected. Package-bound material codes are not automatically assigned to a catalogue surface with the same number. The scenario assignment is created after the user confirms. Municipal field values remain in the original file.

| GeoPackage attribute | Actual pre-assignment |
| --- | --- |
| `boden_code`, optional `boden_ref` | Only a known surface from the system catalogue. An existing reference must match `katalog:boden:<Code>`; an external or package-bound reference is not adopted as catalogue material. |
| `boden_typ` | PALM soil type 1–6, or explicitly 0 for the material default; independent of a usable material assignment. An invalid assignment is reported as a notice, not silently replaced. |
| `hoehe_m`, `kronenansatz_m`, `kronenradius_m` | The correspondingly named tree dimensions in metres. |
| `krone_m`, alternatively `kronendurchmesser_m` | Crown diameter in metres. |
| `art`, alternatively `baumart` or `botanischer_name` | Name for subsequent tree species/genus selection. |
| `dichteklasse` | The existing classes `licht`, `mittel` or `dicht` for the crown model. |

Attribute names are read without regard to letter case.
This reference reader does not import trunk diameter or LAI from
arbitrary GeoPackage columns. This differs from the explicitly evaluated
attributes of the municipal tree register. A material code
that was valid in the source project does not establish a matching definition in the
target project's system catalogue.

The model package contains the applied evaluation core as `modell.nc`, the scenario, the baseline package and the available original files of the user's own project. The NetCDF model also records catalogue definitions. Access rights to original files of separate baseline projects apply. `PRUEFSUMMEN.sha256` contains the SHA-256 checksum of each file's actually archived bytes. The download additionally supplies the ZIP's SHA-256 checksum in the HTTP header. [Site package contract](../spec/standortpaket.en.md) · [Model package export](../web/klimacheck_web/lieferung.py)

Package JSON files may pass through the existing provenance preparation;
the archive does not promise universal byte identity of all package files with
the local baseline. Original GeoPackage references are included unchanged with their
checksum. A mapping confirmation that no longer matches the baseline package, catalogue or measures
is not exported as a valid confirmation.

### Mapped existing state

The model-building tutorial shows the steps from import to ZIP export using a tree point as an example. [Model building](web/en/anleitung.md#build-the-model)

The **Import baseline** is the protected starting scenario stored as `ist`. Automatic classes and default paving remain distinguishable through the provenance map. During initial mapping, geometry, resolved model values and assignment belong to the selected object. The ALKIS land-use attribute describes use. The selected surface describes the modelled material. A surface-only assignment protects buildings, 3D vegetation and existing hydraulic soil layers. With an explicit soil-profile assignment, the hydraulic values of the affected land cells are replaced by the PALM class.

With **Confirm as existing state**, the mapping person accepts the selected model state including the visibly indicated default surfaces. The scenario name and existing association of earlier runs remain. The date and SHA-256 over baseline package, material catalogue and measures are stored. A subsequent mapping change requires a new confirmation. Copying adopts the measures. ZIP export includes a confirmation matching the model state in `szenario.json`.

Cologne tree points supply position, genus and, depending on the object, height, crown diameter and trunk diameter. Where dimensions are documented, the WFS original and source identifier remain available. For the PALM representation, imported or entered dimensions take priority. Missing values follow the KlimaCheck library and then `palm_csd`. For genera without a match, the choices are an explicitly selected substitute genus, **Default** and the parameterised **Crown model**. Trees without a source point can be mapped separately using the crown circle. [Web manual](web/en/anleitung.md#create-a-site-from-open-data)

### Tree height from the crown circle

For a new OpenData project, KlimaCheck downloads the DOM1 surface model in addition to the DGM1 terrain model. Both official rasters use metres above NHN (DHHN2016). Site building aligns them to the same 1 m raster and stores DOM1 minus DGM1 in `dom_objekthoehe_m.tif`. LoD2 building footprints are excluded during package building, including a 1 m fringe chosen as an assumption. The fringe reduces the influence of slightly displaced roof edges. Provenance includes retrieval records, tile years where available in filenames and checksums. [Hessen DOM1 product information](literatur/literatur.md#hvbg_oberflaechenmodelle) · [Hessen WCS](literatur/literatur.md#hvbg_wcs_qgis) · [NRW tiles](literatur/literatur.md#nrw_dom1)

In an editable scenario, select **Model building → Map PALM tree from DOM**. Drag from the trunk to the crown edge, using aerial imagery if needed. The circle must lie entirely within the evaluation core; the trunk position must not lie on a building. The preview checks the raster file against its stored checksum. The drawn location associates raster heights with the tree. Crown diameter follows the drawn circle. Height is the 95th percentile of usable pixel centres within the circle on open areas. The assumed thresholds of 2 m object height and 3 m² contributing pixel area limit the influence of the ground and isolated outliers. Buildings from the current scenario are also excluded in the preview. Neighbouring crowns, other tall objects and different acquisition dates may affect the estimate. The mapping person selects genus and, if needed, LAI.

Only **Add PALM tree** saves the tree as a scenario measure. Circle radius, estimated height, contributing area, method and raster checksum are stored alongside it. If DOM1 is missing or retrieval could not be completed, the project remains usable with DGM1. For existing packages without DOM1, the crown circle becomes available after a new OpenData import. The pipeline was checked with synthetic raster and retrieval responses. Live acceptance of the DOM1 services is pending.

### Soil profiles

**PALM standard types when drawing.** Circles, drawn areas and adopted source polygons can assign surface material and subsurface soil independently in the scenario. `boden_typ` stores PALM identifier 1–6, or `0` for the material default. The types come from `soil_type_name` in `land_surface_model_mod.f90` of the included PALM source revision `d0c15822`. The Static Driver receives `soil_type` with `lod = 1`, meaning the same hydraulic class throughout the soil column of each cell. An explicit type selection replaces hydraulic `soil_pars` of a package set for the affected cells. Paved-surface layers in `pavement_subsurface_pars` are retained. Buildings and water are excluded from soil-only assignments. A later extension can offer checked references with varying soil types or custom layer values. For buildings, building type, facade and roof remain separate decisions. [Soil and building sets](../spec/standortpaket.en.md) · [Assignment in the Static Driver](../core/klimacheck_core/palm_treiber.py)

The **Soil profiles** view overlays type colour on the surface. When raster cells are large enough, the PALM type number appears. A small dark square marks an explicit scenario assignment, even if it has the same type as the material default. For package sets, the number identifies the underlying PALM class. Custom hydraulic layer values can supplement this default.

**Properties and initial state.** The spatially assigned layer structure describes surface and subsurface properties. Initial temperature and moisture are separate quantities. Expert mode can already store values for eight PALM layers per case. Spatially varying initialisation is a separate extension requiring appropriate evidence in the Dynamic Driver or in PALM. It should not be silently tied to soil assignment in the first profile editor. [PALM parameters](../core/klimacheck_core/palm_parameter.py)

## Documented live retrievals on 4 and 5 December 2026

Both retrieval attempts were started on 5 December 2026 with the working version based on `fa12c05`. The environment could not resolve the public services. This attempt produced no verified live package. The status snapshot showed the expected blocking after required-layer errors for both areas. Repeat the same browser import in an open network with a new project identifier for each area, and record each layer's retrieval area, status and object count from the project record.

| Test area, evaluation core | WGS84 centre | LoD2 | OSM | ALKIS | Municipal register |
| --- | --- | --- | --- | --- | --- |
| Steinmühle, Hessen, 100 × 80 m | 50.770526° N, 8.757669° E | DNS, `FAILED` | DNS, `FAILED` | DNS, `FAILED` | No service in the adapter |
| Heliosschule, NRW, 100 × 80 m | 50.948961° N, 6.912488° E | DNS, `FAILED` | DNS, `FAILED` | DNS, `FAILED` | `NOT_CONFIGURED` in the standard web import |

On 5 December 2026, the project leader checked the Hessen import in the browser of the isolated test instance on `hal2` using the same working version. The retrieval record of project `od_steinmuehle` (4 December 2026, 23:18 UTC) documents the window `482762, 5624185, 483062, 5624485` in EPSG:25832. LoD2 (`OK`, 65 buildings), OSM (`OK`, 66 objects) and ALKIS (`OK`, 40 areas) were accepted. The browser showed the 100 × 80 m core and 5,813 m² default paving. The project leader then confirmed return to the core map and the new view for unassigned surfaces. At that test stage, the complete assignment test in the browser and the NRW live import were pending. Later NRW and assignment evidence follows below; this does not establish a new joint browser acceptance.

The subsequent browser import `helios` on `hal2` aborted on 5 December 2026 during the NRW LoD2 step after 600 s. The 100 × 100 m core at the entered centre 50.934207° N, 6.920303° E requires tiles `LoD2_32_353_5644_1_NW.gml` and `LoD2_32_354_5644_1_NW.gml` including the mapped margin. The old log shows that the LoD2 step had not yet finished. Which tile was affected and the distinction between transfer and processing remain unresolved by this attempt.

A later NRW browser import `helios` with inactivity monitoring succeeded without the DGM1 patch. The retrieval record of 5 December 2026, 00:15 UTC, documents retrieval area `353170, 5644434, 353470, 5644734` in EPSG:25832. The core measures 100 × 80 m. The import accepted 169 LoD2 buildings, 39 OSM objects and 41 ALKIS areas. At that time, the DGM1 paths had been checked with simulated official responses. Subsequent NRW imports also establish DGM1 retrieval.

The official Cologne WFS was added after this test. Page retrieval, storage of reference points, provenance and handling of an aborted optional request were checked using test responses. Live retrieval `helios2` on 5 December 2026 at 01:02 UTC, based on `fa12c05` with working changes, reached WFS `ms:baumkataster`. The source returned zero hits. The centre was at 50.770530° N, 6.912484° E. The entire query lay south of the boundary of 50.830435° N stated in the capabilities. The adapter now reports such cases as **Outside source coverage**. DGM1 succeeded in this import, and the 100 × 100 m project package contained the terrain raster with an NHN reference.

Live retrieval `helios3` on 5 December 2026 at 08:47 UTC, based on `fa12c05` with working changes, accepted DGM1, 129 LoD2 buildings, 112 OSM objects, 49 ALKIS areas and 38 Cologne tree points. Two of these tree points lie in the 100 × 100 m evaluation core. For `baumkataster.55193`, the WFS supplied 7 m height, 5 m crown diameter and 40 cm trunk diameter. In a temporary copy of the same package, these dimensions were adopted as a PALM tree, an ALKIS area and a soil profile from a GeoPackage reference clipped to the core were assigned, and the existing state was confirmed. The ALKIS surface assignment affected 2,981 open-space cells and skipped 4,103 building cells. Heights, 3D vegetation and effective soil types remained unchanged by this assignment. The subsequent soil and tree assignment entered the NetCDF Static Driver. SHA-256 checksums were checked for all 37 files in the model ZIP. The joint browser test and live acceptance of the Hessen DGM1 import remain pending.

Component tests with simulated time demonstrate that inactivity monitoring lets activity continue beyond the inactivity deadline and terminates an inactive process. In the downloader test, a tile was accepted after a simulated 601 s with byte progress. The soil-profile view has been checked for defaults, scenario assignments, buildings, water and display of type numbers when zooming.

After a successful import, check the rasterised core dimensions and layer statuses under **OpenData import**. In an editable scenario, **Show unassigned surfaces** and assign a surface to an orange cell. The cell should disappear from this view and appear under **Provenance** as **set in scenario**. After Undo, it should reappear as unassigned. The existing state must retain its original provenance. A local headless Chrome launch failed with `setsockopt: Operation not permitted`. Display and provenance evaluation are covered here by JavaScript and Python component tests. [Browser manual](web/en/anleitung.md#create-a-site-from-open-data)

On 5 December 2026, the working version based on `fa12c05` built the site package and Static Drivers for baseline and scenario from the archived Steinmühle GeoPackage in a temporary location. The requested 101 × 81 m core rasterised to 102 × 82 m. The baseline had 6,490 m² default paving. The trial change assigned exactly one of these cells. Both Static Drivers could be read as NetCDF. The test checks package building and supplementary mapping with existing source data.

In a separate copy of the live-imported Steinmühle package, the same working version on 5 December 2026 wrote PALM soil type 6 for one default-paving cell as `soil_type` with `lod = 1` into the NetCDF Static Driver. Surface material and provenance remained unchanged. Undo removed the scenario assignment.

## Overall reconciliation and remaining evidence (31 December 2026)

The descriptive reconciliation of this report is complete for the existing functionality
based on `b5f4d0e` plus the working tree. Checks covered the web importer,
state adapters, building and raster readers, package export, GeoPackage references,
scenario assignment, DOM preview and model package. The associated operating instructions
are in manual Section 4; the local handbook draft maintains the distinction between
source coverage, model assignment and evidence. Repeatable checks and their
limits are recorded in [Tools, Section 15](werkzeuge.md#15-hilfeabschnitte-8-bis-13-und-opendata-prüfen).

The official soil data were assessed using the original pages linked above
and the BFD50/BFD5L method descriptions. Automatic import
of soil profiles or translation of official classes to PALM remains
unimplemented. Checking information pages is not data retrieval
for a project and does not establish suitable soil values at the site.

The live findings in the previous section remain historical reports with dates
and their code revisions at the time. Their numbers were not recalculated from
production data in this reconciliation. The joint browser checks identified there,
live acceptance of DOM1 and the Hessen DGM1 path, and
current end-to-end acceptance for both states remain pending. Component checks with
synthetic responses do not replace this evidence.
