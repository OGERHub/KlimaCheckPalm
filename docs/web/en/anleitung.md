# KlimaCheck Web – User manual

<!-- source-sha256: de53fe593da73bbd05f9f595ce615f83aaea41911a0dc09c562aecde6297991f -->

English edition of the [German manual](../de/anleitung.md) updated 7 December 2026. See the [Quick guide](kurzanleitung.md) for an overview.
The [software status](../../../STATE.md#software) gives the technical status and tests. The [tools list](../../werkzeuge.md) gives the commands for all scripts.
The [LES daily cycle method](../../palm/methode-les-tagesgang.md) explains the scientific basis of the LES setup.

## 1. Purpose and limitations

KlimaCheck Web lets you compare school courtyard scenarios using the PALM urban climate model
([Maronga et al. 2020](../../literatur/literatur.md#maronga2020)). A scenario consists of the site baseline and a list
of interventions such as changes to surface materials and vegetation. KlimaCheck builds and runs a PALM case
for each scenario. The interface shows results and differences within the courtyard.

The project prioritises run time and **relative** comparisons between scenarios (decision of 11 November 2026).
The weather forcing is a synthetic day designed to represent radiative conditions. Absolute values have yet to
be checked against measurements.

## 2. Getting started

For initial setup on a new computer, use `bash install/installieren.sh` to set up PALM, PALM-meteo and the Python
virtual environment and check the installation. On a computer that already has PALM, use
`bash install/04_klimacheck.sh`. See [Installation](../../../install/README.md). The setup installs the packages in
`<repo>/.venv` and writes the paths to `~/.config/klimacheck/umgebung.sh`. The `web/starten.sh` script reads this
file, so it can find `palmrun` even when the PALM environment has yet to be loaded.

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

**On a local network (client–server).** PALM and the web server run on the compute host.
The browser can run on any computer on the LAN. In `~/.config/klimacheck/umgebung.sh`, uncomment
`# export KC_HOST=0.0.0.0` or use `KC_HOST=0.0.0.0 web/starten.sh`. The firewall must allow TCP port 8008
on the local network. The original setup uses `sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp`,
with the subnet adjusted for the local network. Open `http://klimacheck-server:8008` in the browser. On the first visit,
the page asks for the access key `KC_ZUGANG` from the same configuration file. The setup script
`install/04_klimacheck.sh` creates the key and preserves an existing one. The browser remembers the sign-in
for 30 days. Local access on the server itself (`http://127.0.0.1:8008`) requires no key. Listening on an address
other than 127.0.0.1 requires a key. Everyone shares the same key and sees the same projects. The connection
uses unencrypted HTTP and is intended for trusted LANs. On another computer, the log action appears as
**Download**. To rotate the key, edit the `KC_ZUGANG` line in `umgebung.sh` and restart the server.
Existing sign-ins then expire. See [Network operation](netzbetrieb.md) for the full procedure.

The `starten.sh` script always uses the repository’s Python virtual environment, even if another one is active.
The following environment variables set the directories and other defaults.

| Variable | Default | Contents |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Root of the [data directory](../../ablage.md). The standard subdirectories apply wherever their own environment variable is unset. |
| `KC_PAKETE` | `$KC_DATEN/pakete` | Site packages in the legacy layout. Projects use `$KC_DATEN/projekte/<id>/paket`. |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Scenarios by site in the legacy layout. Projects use `varianten/`. Weather profiles are in `$KC_DATEN/gemeinsam/klima/meteo`. |
| `KC_JOBS` | `$KC_PALM_ARBEIT/JOBS` | PALM job directory |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Working directory for `palmrun`, including `tmp/` |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | Python virtual environment with `pmeteo` |
| `KC_PALM_CSD` | `~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd` | PALM tree generator |
| `KC_PROTOKOLL` | `$KC_DATEN/protokoll/web.jsonl` | Action log |
| `KC_HOST` | `127.0.0.1` | Web server address. `0.0.0.0` makes the server accessible on the local network. |
| `KC_PORT` | `8008` | Web server port |
| `KC_ZUGANG` | Set by `install/04_klimacheck.sh` | Access key for browsers on other computers |
| `KC_IMPRESSUM` | `~/.config/klimacheck/impressum.json` | Name, website and contact information for the footer |

The command `web/starten.sh --name "…" --web "…" --kontakt "…"` writes the operator’s details to
`KC_IMPRESSUM` and shows them in the footer. The file retains existing values for any omitted options.
**Advanced** shows the **Tools** link at the top. The tools page lists commands from
[docs/werkzeuge.md](../../werkzeuge.md) and from site recipes. Use the filter to find and copy a command.
Commands run separately from this page.

## 3. Interface layout

- In the header, **Plan a case** opens the simulation assistant and **Open learning path** opens an assigned path. Under **Admin → Learning paths**, use **Learning path preview** to open a saved path. **Advanced** is in the header when the profile allows switching views.
- On the left, the **Study area** or **Schoolyard** is where you choose a site, project and scenario.
  Use **+ Project** to create a project at the same site ([Sites and projects](../../ablage.md#standort-und-projekt)).
  Expand **Scenario** or **Interventions** to work with the map in view. **View** can also display
  output quantities from the selected run on this map.
- In the centre, open **Plan simulation** for weather, model settings and runs. **Assistant** opens the case form. **Logs** are available with diagnostics permission. Collapsing the column preserves your inputs. Messages
  appear at the bottom of the page.
- In **Results** on the right, choose a run, time averages, colour scale and time. The three tabs below are
  **Selected simulation**, **Compare simulations** and **Compare interventions**, in that order.
  The selected simulation tab initially shows perceived heat (UTCI, with PT as an option),
  mean radiant temperature T_mrt and surface temperature. Compare simulations shows A against B.
  Compare interventions shows the difference between each variant and the baseline. All three tabs
  have measurement points and a daily cycle chart. In the simulation comparison, the chart is below
  the means table and above the maps. Use Ctrl + mouse wheel or the buttons at the top right
  (−, +, ⟲) to zoom any result map. Move around with the scrollbars. **⤢** opens a floating window
  over the page. Drag the title bar to move it or the lower right corner to resize it. Use ✕ or Esc
  to return the map to the page. When several windows are open (for example A, B and A − B),
  hovering over one places a circle at the corresponding position in all maps of the same shape.
  Setting a measurement point or changing the time preserves zoom, map position and open windows.

**Display and permissions.** The **Advanced** switch controls how much detail you see. Permissions are set
in the active teaching profile. The simple view hides long explanations and tooltips and still offers
the diagrams through the **i** buttons. Adding, demolishing and editing buildings can be permitted in
the simple view. **Advanced** shows additional simulation settings and diagnostics where the teaching
profile permits them. The profile also determines whether users can switch views. The browser remembers
their permitted choices. **Admin** in the navigation opens the separate password-protected profile editor.
See [Teaching profiles and admin access](../de/unterrichtsprofile.md) for settings, permissions and configuration.
The open profile initially provides the existing functionality and preserves simulation settings.

**Collapse and expand columns.** The **Plan simulation** column starts collapsed on your first visit.
Use **Collapse** to reduce a column to its narrow handle. Click
the handle with the column name to expand it again. The remaining columns use the available width. For example,
you can keep just the editing map open to trace a plan. At least one column is always visible. Drag a
column divider to adjust the widths. This also works when **Plan simulation** is collapsed and the map
and results are side by side. Double-click to reset the widths for the current layout. The browser
remembers the widths for each layout separately.

**Zoom in the Study area.** Use **+** and **−** above the map or Ctrl + mouse wheel to zoom up to 800 %,
centred on the pointer. **Full view** shows the whole area again. Use the scrollbars or mouse wheel to move
the map. As you zoom in, the server supplies higher-resolution plan images up to 16 pixels per cell.

## 4. Sites

Each site is represented by a site package as defined in [spec/standortpaket.md](../../../spec/standortpaket.md).

- **Legacy courtyard** (`legacy_hof_v08`). The synthetic courtyard from `legacy/klimacheck-v0.8`,
  generated with `validation/palm/legacy_standort.py`. It supplies the PALM fields used by the driver of the
  previous trial runs (`kc_tag_v1` and later). The test `validation/palm/test_legacy_standort.py` checks this.
- **Helios School** (`helios`). The Helios import combines LoD2, OSM, ALKIS and the tree inventory.
  The command `site/standort.sh <standortordner> export` creates the package. See [site/README.md](../../../site/README.md).
  The study area is the courtyard (`hof_heliosschule.geojson`) plus 50 m. The dynamic area is the courtyard’s bounding rectangle.

The map shows the dynamic area. The case builder adds a uniform grass buffer around it, outside the map view.
Use **View** to switch among material, provenance and building height. Provenance values are 1 for checked
or specified, 2 for automatic and 3 for fallback. The pointer shows coordinates (EPSG:25832), material,
vegetation and provenance.

### Create a site from open data

Under **Model building → Import open data**, choose Hesse or North Rhine-Westphalia.
Enter the centre in WGS84 coordinates. The width and
length in metres define the area to evaluate. KlimaCheck fetches the source
data, checks the package and opens the import basis for the new project. Review its
buildings, surface materials and data sources before preparing a simulation.
The regional adapter imports DGM1 elevations for the study area and mapped surroundings.
Pointer values show them as **Terrain height above NHN**.

**Model building → Open data import** shows the rasterised study area dimensions, the baseline
area assigned to default paving and the download status for each layer.
An empty response, a failed download and a dataset whose completeness could
not be verified have separate statuses. **Show unassigned surfaces** highlights
ground cells with the default surface in orange for the selected scenario. The
legend reports their area. You can also choose **View → Unassigned surfaces**.
Once you assign a surface, those cells drop out of this view and appear as
**Specified in the scenario** under **Provenance**. This is a model assignment.
[Sources and modelling assumptions](../../opendata-abruf.md)

Open **Imported features** to display OSM or ALKIS areas and tree points in the
study area. In an editable scenario, choose a layer and select a feature on the
map or in the list. The fields appear below the selected feature. For areas,
choose **Surface material** or **Soil profile**. Assigning a surface material
affects open ground and preserves buildings, 3D vegetation and the existing
soil assignment. PALM uses no soil type for water surfaces. Use **Soil profile**
to change the subsoil of land cells. KlimaCheck saves the geometry and source
identifier.

For study areas around Cologne, the importer queries the municipal tree inventory
as an optional source. Select **Imported features → Tree inventory** to view the
city-managed tree points within the study area. Height, crown diameter and stem
diameter are available when supplied by the inventory. For a matching genus,
the KlimaCheck library and the PALM genus table supply defaults for missing
dimensions and LAI. Use the **Crown model** with height, crown base height,
radius and density for an unrecognised genus. You can also explicitly select a
suitable PALM genus or **Default** to fill missing values. Add trees without
a source point under **Interventions** or upload a georeferenced template.
Assigning the same source point again updates the model tree in the scenario.

For a tree without an inventory point, choose **Model building → Map PALM tree
from surface model** in an editable scenario. Drag from the trunk to the crown
edge. The preview shows the estimated height from surface elevation minus
terrain elevation and the diameter of the circle. Choose the genus and select
**Add PALM tree**. You can turn on the aerial image as a drawing guide. The tool
is available when the open data import included a complete DOM1 raster.

The automatic version appears as **Import basis**. In **Scenario**, make an
editable copy and review automatic assignments, open surfaces, soil profiles
and trees. The interface shows the remaining area that uses the default surface
material. Under **Model building**, choose **Confirm as existing conditions** when you accept the mapped
version. You can then copy it as the starting point for interventions. Changes to
the mapping require a fresh confirmation. The ZIP includes the date and checksum
of the valid confirmation.

### Build the model

This example takes an open data site through to a confirmed model of existing conditions.
In **Model building**, the flowchart links directly to the site data, mapping,
the review of existing conditions and the simulation assistant.
When the section opens, **Site data** is highlighted. Selecting a stage moves the highlight.

```text
Open data import                 Additional GeoPackage
       ↓                                   ↓
Import basis                     Project mapping template
       ↓                                   │
Editable copy → Select a feature ←─────────┘
                         ↓
             Assign a surface or soil profile
             or add a tree
                         ↓
                  Review the model map
                         ↓
              Confirm as existing conditions
                         ↓
                    Plan a simulation
```

1. **Start from the import basis.** Review the terrain, buildings and automatic
   surface assignments. In **Scenario**, make an editable copy such as
   `existing_conditions`.
2. **Display a mapping template.** Open **Imported features**. Select
   **Tree inventory** if the open data import supplied this layer. Use **Load
   GeoPackage** to add your own source. After upload, the layer displays its
   geometry and pre-fills available model values when you select a feature.
   An inventory point marks a stem position for mapping. The crown appears
   when you add the point to the scenario as a model tree.
3. **Add a tree.** Select the point and review its suggested dimensions.
   Choose **Add PALM tree** for a matching genus or **Add tree** for the crown
   model with height, crown base height, radius and density. Switch to the
   **Material** view to check the crown outline. The saved tree appears under
   **Interventions in this scenario**. For an area, use **Assign surface
   material** or **Assign soil profile**. The **Provenance** and **Soil
   profiles** views show these assignments on the map.
   To remove an incorrect assignment, select the assignment type at the
   feature and choose **Clear assignment**. Its geometry remains available as a template.
4. **Save existing conditions.** Check the remaining default surfaces in
   **Unassigned surfaces**. In **Model building**, choose **Confirm as existing
   conditions**. In **Scenario**, select **Download model package with source data**. Make a
   copy of the confirmed version when you start a proposed intervention.
5. **Plan a simulation.** Select the existing conditions or your preferred
   scenario on the map. Under **Model building → Plan a simulation**, open the
   **Model** step in the simulation assistant. It shows the selected scenario and
   its confirmation status for open data sites. Choose the weather and
   simulation settings for the case recipe.

### Load your own geodata

Automatic downloads use a selected set of reliable public sources. Add further
municipal and project-specific datasets as templates to refine the base map with
local data.

1. Open a project you own with a real-world location. Select **Model building → Imported features → Load GeoPackage**
   and choose the georeferenced `.gpkg` file. Extract it first if it was downloaded in a ZIP file.
   Record the provider, data date and licence under **Source details**.
2. KlimaCheck reprojects the layers to the site map and clips them to the study area.
   Choose a layer and then a tree or area. Lines serve as drawing references.
   The importer identifies layers with a missing coordinate reference system or no usable coverage.
3. Complete the values at the selected feature and confirm the assignment there.
   KlimaCheck pre-fills valid `boden_code` and `boden_typ` fields for areas. Tree layers
   can include `hoehe_m`, `kronenansatz_m`, `kronenradius_m` or `kronendurchmesser_m`,
   and `dichteklasse`. The saved intervention retains the source feature identifier.

Subtracting a digital terrain model from a digital surface model gives above-ground
object heights. Check tree crowns against aerial imagery and building footprints.
Differences in acquisition dates can reflect changes in the trees. Record the source
of derived heights in the template.

Under **Scenario → Download model package with source data**, the ZIP contains the edited
model as NetCDF, scenario JSON, baseline site package and available source files,
including uploaded GeoPackages. `PRUEFSUMMEN.sha256` records every file's SHA‑256
digest. Run `sha256sum --check PRUEFSUMMEN.sha256` in the extracted folder to verify them.

### Geodata sources

| Area | Data and access |
| --- | --- |
| **Hesse, Frankfurt am Main** | Tree positions, species, height, crown diameter and planting year. The portal offers a CSV download. Ask the provider for a georeferenced file for the map. [Tree inventory](https://offenedaten.frankfurt.de/dcat/dataset/de-he-frankfurtam-baumkataster_op.html) |
| **Hesse, Marburg** | The municipal green spaces office handles inquiries about extracts for project areas. [Municipal green spaces office](https://verwaltungsportal.hessen.de/behoerde?org_id=L100001_360250916) |
| **Hesse, Bad Nauheim** | The municipal web map shows individual fruit trees in public orchards. Ask the city for a data extract. [Bad Nauheim orchards](https://www.bad-nauheim.de/streuobstwiesen) |
| **Hesse, Rhine-Main and Nidda** | The public map shows orchard areas and fruit types. Authorised users can export CSV files. Nidda documents municipal orchards in its orchard strategy. [Rhine-Main inventory](https://mapview.region-frankfurt.de/maps/resources/apps/streuobstkataster/info.html) · [Nidda strategy](https://www.nidda.de/leben/infrastruktur/klima-umwelt-wasser/umwelt/streuobstwiesen/streuobst-konzept/) |
| **Hesse, other municipalities** | HLNUG offers mapped habitats, including recorded orchard areas, as shapefiles. The state survey provides surface elevations. [Habitat mapping and downloads](https://www.hlnug.de/themen/naturschutz/lebensraeume-und-biotopkartierungen/biotopkartierungen/hessische-lebensraum-und-biotopkartierung-hlbk-ab-2014) · [Surface models](https://hvbg.hessen.de/landesvermessung/geotopographie/3d-daten/digitale-oberflaechenmodelle) |
| **NRW, Cologne** | The municipal WFS covers city-managed trees. KlimaCheck queries it as an optional source within the coverage area. [Cologne tree inventory](https://www.govdata.de/suche/daten/baumkataster-stadt-koln?ids=71a1e8f4-59f9-446e-9c79-d894631e494f) |
| **NRW, Lower Rhine and Schwalmtal** | Shared WFS including Viersen, Bedburg-Hau, Emmerich, Issum, Moers and Xanten. Schwalmtal publishes public fruit trees with stem and crown diameters. [Lower Rhine tree WFS](https://data.gov.de/suche/daten/baume-stadt-viersen) · [Schwalmtal fruit trees](https://data.gov.de/suche/daten/obstbaume-schwalmtalbb28f) |
| **NRW, Dortmund and Münster** | Dortmund offers several download formats for municipal trees. Münster documents data access in the open-data catalogue. [Dortmund](https://open-data.dortmund.de/explore/dataset/baumkataster/export/) · [Münster](https://www.govdata.de/suche/daten/digitales-baumkataster-munster?ids=a563b9ee-8564-471e-8c6e-449706fbc69f&ids=f312c8de-1c08-436a-8ee0-b27d740b9fa6) |
| **NRW, Wuppertal, Remscheid and Solingen** | Tree crowns and stem positions derived from remote sensing. The metadata link to GeoPackage downloads. [Wuppertal crowns](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-wuppertal) · [Remscheid and Solingen crowns](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-remscheid-und-solingen) |
| **NRW, statewide** | The public orchard map shows areas. The normalised surface model gives above-ground object heights as GeoTIFF tiles. [Orchard map](https://streuobst.naturschutzinformationen.nrw.de/streuobst/de/karte) · [nDOM50 tiles](https://www.opengeodata.nrw.de/produkte/geobasis/hm/ndom50_tiff/ndom50_tiff/) |

If the provider offers a map or map service, ask for a GeoPackage export with a defined
coordinate reference system for your project area. For tree data, specify whether you
need tree height, crown diameter and crown base height.

Use the **Soil profile** tool to draw a soil assignment beneath the existing surface. When drawing a
new surface, you can also select the **PALM soil profile beneath the surface**. PALM 25.10.1 provides
six standard types: coarse, medium, medium fine, fine, very fine and organic. The selected type sets the
hydraulic soil properties throughout the soil column. **Use the surface material’s default soil** clears
a previous choice. Map values show the effective soil type. Initial temperature and moisture are set in
the case configuration.

The tool opens **View → Soil profiles**. Colours show the PALM classes over the surface map, and a
dark square marks each explicit scenario assignment. Zoom in to see the type numbers in the cells.
Pointer values show the type at any zoom level.

Choose **Surroundings** or **−** at 100% to view the full available site package.
The outline marks the editable study area. **Back to study area**, **+** and **Fit**
return to the editable map. Changing the map view, selecting a mapping tool or choosing
a layer under **Imported features** also returns to that map.

## 5. Scenarios

- **Create.** Enter a name (1–24 characters, a–z, 0–9, _) and select **Copy from**. The baseline
  `ist` represents the unmodified site and is read-only.
- **Save.** Each intervention is saved automatically to `KC_SZENARIEN/<standort>/<name>.json`.
  KlimaCheck first applies it to the site and rejects invalid changes, such as a tree on a building,
  missing dimensions or an unknown material.
- **Undo.** **Undo last intervention** on the **Interventions** tab removes the last change.
- **Export and import.** Export downloads the intervention list as JSON. Import checks all
  interventions against the site, then creates a scenario from the file. It uses the name field,
  or the filename if the name field is empty.
- **Delete.** The file is renamed with the `.geloescht` suffix, which preserves it on disk.
- **Description and learning objective.** The two fields below the scenario record what the variant
  changes and what to look for. For example, shade might lower perceived temperature with little
  change in air temperature. **Save** records both in the scenario file, and both are included in
  import and export. The learning objective then appears with the simulation in the results view.

## 6. Interventions and vegetation

Positions and dimensions use metres. With **Info** selected, clicking the map shows the coordinates,
surface material and PALM type, building height, provenance, vegetation assigned to the cell and nearby
trees, including where their values came from. Each tool shows its own input fields.

The material catalogue includes paving, asphalt, concrete, grass, sand, gravel and water, as well as
**Tartan**, **artificial turf** and **clay court surfacing**. These are PALM surface types 13, 14 and 15,
“tartan (sports)”, “artifical turf (sports)” and “clay (sports)” in `land_surface_model_mod.f90`.
They use PALM’s surface parameters. The **i** button beside **Material** explains the selected material
with its PALM parameters (albedo, thermal conductivity, volumetric heat capacity and LAI). The bar
charts compare albedo and thermal effusivity √(λ·ρc). For sealed surfaces, the diagram shows the layer
structure down to 3 m. Sand uses the light PALM albedo type “desert, sandy” (0.43, catalogue field
`palm_pars`, decision of 14 November 2026). See **Surface materials explained** in Help for the table.
Changing the material affects non-building cells whose centres are within the selected area. The new cells
are marked with provenance 1 (specified).

Below the tools, **Explanations** offers **i** buttons for surface materials, vegetation, trees, PALM
trees, greenery and buildings. Each tool also has its own button beside the input fields.
They open an explanation and a schematic diagram. See **Quantities and interventions explained** in Help.

The three levels of vegetation can be combined. The editing format is independent of PALM.
The file `core/klimacheck_core/vegetation.py` converts it to leaf area density (LAD) and branch area
density (BAD) for PALM.

| Level | Tool | Inputs | Representation in PALM |
| --- | --- | --- | --- |
| 1, simple | Paint vegetation | Tree cells, hedge or remove, height and brush radius | Legacy rule. Trees use LAD 1.0 m²/m³ from 40 % of the height upwards. Hedges use 2.0 m²/m³ from the ground to the top. These values are assumptions without measurements. |
| 2, intermediate | Parametric tree | Height, crown base height, crown radius and density class | Ellipsoid of revolution. The density class in the material catalogue supplies the assumed LAD. |
| 3, detailed | PALM tree | Genus, optional height, crown diameter and LAI | Tree generator in [palm_csd](../../literatur/literatur.md#palm_csd_25_10) |

**PALM tree.** PALM reads LAD and BAD from the static driver. The palm_csd generator constructs these
fields from individual tree data: height, crown diameter, trunk diameter, crown shape (ellipsoid,
cylinder, cone, inverted cone, paraboloid or inverted paraboloid) and LAI
([Heldens et al. 2020](../../literatur/literatur.md#heldens2020)). The vertical LAD profile follows
[Lalic and Mihailovic 2004](../../literatur/literatur.md#lalic2004) and is normalised to the LAI.
For vegetation covering an area, palm_csd also supports the profile from
[Markkanen et al. 2003](../../literatur/literatur.md#markkanen2003). Missing values come, in order,
from the intervention, the project tree library (literature values per genus in the materials database
`core/klimacheck_core/materialdatenbank.json`), and the palm_csd defaults (`tree_defaults.csv`). The Berlin tree inventory supplies the
default crown diameter, height and trunk diameter. LAI, crown ratio and profile parameters are marked
“missing” in that source. The case report records provenance in `palm_baeume`, field `herkunft`.
KlimaCheck loads the GPLv3 palm_csd generator from the PALM installation at run time. This workflow
uses the sources listed above and excludes plant data from the legacy ENVI-met import.

Trees with incomplete dimensions, such as a tree inventory entry without a crown base height, have
dashed orange outlines. Building a case requires complete trees or the **Skip trees with incomplete data**
option. The case report lists the omitted trees.

### Buildings: add, demolish and edit

- **Add building.** Select a shape, then drag a rectangle or click the corners of a **polygon**.
  Double-click to close the polygon or press Esc to discard it. Set the height in metres and select
  the building type. You can also select wall and roof materials where the site package has its
  own material records, for example Steinmühle or Liebig from ENVI-met. Cells whose centres lie
  inside the shape become building cells. The intervention removes cell vegetation and greenery
  there, and trees whose trunks are within the shape. The intervention list identifies the removals.
- **Demolish.** Draw an area. Building cells inside it are replaced with ground of the selected material.
- **Change building.** Specify height, type or material, then click a building. This edits the entire
  connected building as numbered by PALM. A blank field keeps its existing value.
- **Building type** is PALM’s `building_type` 1–6 for residential or office buildings by construction
  period, defined in `urban_surface_mod.f90`. It determines wall construction, window fraction, albedo
  and indoor conditions. The catalogue default is 5 (office, 1951–2000). Offices are the closest match for schools.
- A new building or extension above the highest existing elevation increases h_max and thus changes
  the grid for all simulations at the site. The table marks older cases with “≠h_max”.
- The surface area tool also accepts rectangles and polygons. **Info** shows building height, type
  and material. The **i** button beside building type explains the effect of these properties.

### Green facades and roofs

Use **Green facade** or **Green roof**, draw a rectangle over the buildings and specify the percentage
covered. For a facade, choose all floors, the ground floor or the upper floors. For a roof, choose
extensive greenery (shallow, LAI 2) or intensive greenery (roof garden, LAI 4). Both LAI values come
from PALM. Set the percentage to 0 to remove the greenery. The map fills green roofs in green and
outlines green facades in green. **Info** lists the fractions. In PALM, the `building_fraction`
values per building column satisfy wall + window + greenery = 1. The building type determines the
window fraction. Facade greenery can cover at most 1 minus the window fraction.
See [Greenery](../../palm/begruenung.md). PALM applies facade greenery to all walls of a column.

### Map a schoolyard from aerial imagery

1. Under **Study area**, click **Blank project**. Enter a project ID, a title and the centre
   of the schoolyard in WGS84 decimal degrees. Enter latitude first and longitude second.
   You can use either a decimal point or a comma.
2. Enter the full west–east width and south–north length in metres. The default is
   100 × 100 m. Each side can range from 10 to 500 m. KlimaCheck centres a 1 m grid on the point.
3. Click **Create project**. KlimaCheck opens the **kartierung** mapping scenario and loads
   the official aerial image in the background. The available services cover Hesse and
   North Rhine-Westphalia. Toggle **Aerial image** and use **Opacity** to view the image
   and the grid together.
4. Open **Interventions**. Use the available building, surface and tree tools to trace
   the schoolyard. The teaching profile determines which tools are available. Record the
   source or estimate for building heights and tree dimensions.
5. Open the **Schoolyard mapping guide** beside the overlay controls. Check the area,
   imagery source and mapped objects. Use **Download learning note** to save your
   observations and **Scenario → Export** to save the mapping variant as JSON.

The starting grid uses level terrain and short grass over medium soil as model defaults.
Cells with these defaults carry a fallback marker. The imagery source appears below the map.
KlimaCheck saves the mapping in the scenario. Projects created from personal logins belong
to those logins and start with sharing set to **None**.

### Use a plan as a drawing guide

Place a georeferenced design, such as a planting, paving or construction plan, beneath the editing map
and trace it. The plan is a **drawing guide**. The simulation uses the interventions saved in the scenario JSON.

To check the map or trace features, click **Aerial image** above the map and set the **Opacity**.
KlimaCheck fetches the current study area in the background after you click, using the official imagery services for
[Hesse](../../../site/gemeinsam/laender/he.json) and [North Rhine-Westphalia](../../../site/gemeinsam/laender/nrw.json).
Imagery dates vary by service and location. The source appears below the map. Click the button again
to hide the image. The service receives the coordinates of the requested area. KlimaCheck keeps the image
in memory for up to a day and reuses it when you show it again.

The synthetic legacy courtyard and the fictional example schoolyard show a **Fictional map location**
notice, and **Aerial image** is disabled. The coordinates serve as a reference for the model.
Use **Choose overlay** to upload and display a GeoTIFF plan aligned with the model grid.

1. **Georeference in QGIS** (Layer › Georeferencer). Load the plan or photo, place control points at
   distinct positions (building corners, ALKIS parcel boundaries or kerb corners) and choose the
   site’s target CRS (usually EPSG:25832). For an oblique photo or a folded plan, use Thin Plate Spline.
   Export a GeoTIFF. QGIS opens a georeferenced PDF (GeoPDF) without control points.
   Use Export › Save As › GeoTIFF to convert it.
2. **Upload.** Open **Choose overlay** in **Study area**, click **Upload plan**, and choose the GeoTIFF. The server
   checks the CRS and requires at least partial overlap with the area. It stores the file as
   `projekte/<p>/eingaben/planung/<name>.tif`, with `<name>.herkunft.json` (original name, time,
   checksum, CRS and overlap) and a line in `PRUEFSUMMEN.sha256`. Record the plan author and revision in
   `HERKUNFT.md` in the same directory and add the plan to the data repository. A changed file with an
   existing name gets the suffix `<name>_2`, `_3` and so on. A file with the same checksum is stored once.
3. **Display.** Open **Choose overlay**, select a **Saved plan**, and set **Opacity**. Choose **None** to hide the plan.
   The server resamples the plan onto the rotated model grid and reprojects plans in other CRSs. The
   trees, PALM trees and current polygon draw above it. The overlay is available in the editing map
   outside the results and shadow views.
4. **Trace.** Use the existing tools: click to place a PALM tree of the chosen genus, draw a polygon
   to set a surface material, or paint vegetation. Intervention checks still report a tree placed on a building.

Plan overlays are available for sites in the data directory (`projekte/<p>/`). Place control points in QGIS.

### Shade and sun hours

Shade and sun hours come from the PALM run, not from a separate calculation in the interface
(decision of 5 December 2026, [DECISIONS](../../../DECISIONS.md)). After the run they appear under **Results** as
**Direct solar radiation (W/m²)**, **Direct sun (%)** and **Sunshine duration (h)**. Origin and limits are listed in the
[table of result quantities](#loading-and-comparing). The case needs the output
`rtm_rad_inswdir_up`; case recipes from `8de62fd` onwards write it.

## 7. Weather profiles

The weather forcing follows the Simple Forcing concept in ENVI-met. Air temperature and relative
humidity vary linearly between minima and maxima at fixed times. Wind is prescribed.
See the [method, section 4](../../palm/methode-les-tagesgang.md#4-antrieb) for implementation and profile
construction. A mixed layer grows above a standard morning profile. Its height is set by the parcel method
([Holzworth 1964](../../literatur/literatur.md#holzworth1964)). Wind follows a logarithmic profile anchored at
10 m, with roughness length z0.

| Field | `heisser_tag` | Meaning |
| --- | --- | --- |
| Tmin, time | 21 °C, 05:00 | Daily minimum air temperature and local time |
| Tmax, time | 35 °C, 16:00 | Daily maximum |
| rH min, time | 43 %, 16:00 | Minimum relative humidity |
| rH max, time | 75 %, 04:00 | Maximum |
| Wind at 10 m | 2 m/s | Wind speed at 10 m. Zero means calm conditions. LES at zero wind has yet to be checked. |
| From ° | 180 | Direction from which the wind blows (180 = south, 90 = east, decision of 11 November 2026) |
| z0 | 0.1 m | Roughness length for the wind profile |
| Water °C | blank | Temperature of water surfaces. A blank field uses the site value `wasser_t` from the base model. Measured forcing uses the daily mean of the series. Otherwise a seasonal assumption applies (winter 4, spring 9.85, summer 19, autumn 14.43 °C). The simulation assistant pre-fills its “Water temperature” field with this assumption; your own values take precedence. |

The `heisser_tag` profile is fixed. To save your own profile, edit the fields, enter a name and choose
**Save as profile**. The file is `$KC_DATEN/gemeinsam/klima/meteo/<name>.json`. PALM uses clear-sky radiation.

**Measurement series.** Under **Weather**, the measurement-series group lists project series built with
`site/gemeinsam/scripts/antrieb_bauen.py` (`<projekt>/klima/**/<name>_protokoll.json`, excluding `.sicherung/`).
These are hourly station measurements with DWD radiation and pressure data. The line below gives the period,
station, DWD station, whether radiation was measured, and the provenance file (`HERKUNFT.md`). Selecting a
series hides the ideal-day fields and restricts the date to the series. **Daily cycle** shows the day’s measured
temperature, humidity and global radiation. The selected series is copied to the job directory when creating
a case, for individual runs as well as batches. Build a new series on the command line with `antrieb_bauen.py`,
which brings together the station export, DWD retrieval and provenance. See [Tools](../../werkzeuge.md).
The browser sends the series ID, a path relative to the data directory. The server accepts prepared series
only. Series built with `reihe_bauen.py` from a test reference year or your own CSV appear here too.

**Calendar.** A complete series, such as a full test reference year built with `reihe_bauen.py … --ganz`,
can be browsed by month in **Calendar**. Olive yellow indicates TRY data and green indicates measurements.
Grey days are unavailable for case building. Bold red marks Tmax of at least 30 °C. Click a day to select it.
The case takes the selected day and its previous and following days. For PALM, a fixed wind direction is
averaged over the selected day. See [Forcing, section 4.10](../../palm/antrieb-wege.md#410-gesamtreihe-und-kalender).
**Minimum wind m/s** applies to the case only and preserves the series.

**Light wind.** Below a measurement series, the interface shows how many hours had their wind speed raised
to the minimum and which fixed direction goes to PALM. The default minimum of 2 m/s raises speeds above the
measurements, often for most hours of a hot calm day. Use `reihe_bauen.py … --wind-min 0` for a series
without this adjustment, or set **Wind at 10 m** to 0 for an ideal day. Surface mode can run with these values.
The stability of LES with offline nesting in calm conditions still needs checking.
See [Forcing, section 4.9](../../palm/antrieb-wege.md#49-schwachwind-und-windstille).

## 8. Prepare a simulation

**Create and check case recipe** reserves a new job directory `KC_JOBS/<fall>` and freezes the
current selection. Expand the full recipe to inspect it or download it as JSON. **Build inputs only**
generates the model files. **Start with this recipe** builds them and adds the case to the queue
([run management](../../laufverwaltung.md), German). The scheduler waits for free cores and memory when the host is busy. Case names follow
`kc_<standort>_<szenario>[_ofl]_v<version>_<n>`, e.g. `kc_liebig_ist_ofl_v0_2_0_1`. Existing job directories are preserved.

- **LES mode.** Start with 24 h of surface spin-up, then run large-eddy simulation of the airflow
  within the LES time window. The boundaries use offline nesting with a dynamic driver from
  PALM-meteo ([Kadasch et al. 2021](../../literatur/literatur.md#kadasch2021)). A synthetic turbulence
  generator supplies the inflow boundary. Outputs include Θ, wind, surfaces and BIO (T_mrt, UTCI,
  [Fröhlich and Matzarakis 2020](../../literatur/literatur.md#froehlich2020palm)).
- **Surface mode.** The run consists of spin-up alone, ending at the end of the chosen window.
  It writes output once per output interval (default 1 h). It uses no resolved airflow and requires no dynamic driver or
  pmeteo. Air is prescribed in cells above surfaces using mean + amplitude · cos(zenith angle), with a
  1 h delay (PALM `time_integration_spinup.f90`). The wind is uniform. PALM skips BIO during spin-up.
  T_mrt comes from the radiation model running during spin-up (`radiation_interaction` in
  `time_integration_spinup.f90`). Its 3D output `rtm_mrt` uses one MRT plane at the height of the BIO cell
  (1.1 m above ground, as in `bio_init`). KlimaCheck computes UTCI afterwards using the polynomial of
  [Bröde et al. 2012](../../literatur/literatur.md#broede2012) through pythermalcomfort
  ([Tartarini and Schiavon 2020](../../literatur/literatur.md#tartarini2020)). The inputs are prescribed
  air at the lowest level, mixing ratio, T_mrt and the fixed **10 m wind of the weather profile**.
  Air and wind are practically uniform across the courtyard, so most spatial differences come from
  T_mrt. The values describe modelled heat stress under these prescribed conditions. Agreement with
  a real measurement situation requires separate evidence, including for differences between scenarios.
  PALM-BIO in LES extrapolates local wind to 10 m, which limits direct comparisons of UTCI across
  the modes. Surface mode runs in minutes and is suitable for studying surface temperatures.
  It represents exchange differently from LES. See the [method](../../palm/methode-les-tagesgang.md),
  comparison of surface mode and LES.
- **Sun elevation above 30°** is the default window. The PALM solar formula gives the window rounded
  to whole hours. For Cologne on 20 July, this is 09:00–18:00. Otherwise the **from** and **to** fields apply.
- **Buffer.** Uniform grass around the dynamic area. Use the slider to set a continuous factor from 1 to 6.
  The buffer extends factor · h_max upwind, twice that downwind and half as far along the sides.
  **Default 2** (decision of 14 November 2026). LES ran stably at factor 2, for example in
  `kb_d_r180_ist_les` over 459 LES minutes on 12–13 November 2026
  ([Burn test](../../palm/burntest.md)). On the legacy courtyard it also ran faster than factor 5,
  about 1.6 versus 2.1 minutes of wall time per LES minute. With the legacy courtyard site package,
  buffer level 1 (upwind 1, downwind 1, sides 0.5) stopped in the first time step. Level 3
  (= factor 5, `kc_legacyho_ist_les_5`, 11 November 2026) ran and supplied the former default of 5.
  The smallest workable factor depends on the model configuration and wind direction.
  The weather profile sets the buffer orientation. On the hot day the wind comes from the south
  (180°, since 11 November 2026, previously east at 90°), so south is upwind and north downwind.
  Southwest winds (225°) are equally plausible. They make both south and west upwind edges,
  enlarging the area in both directions and roughly doubling run time. Time grows approximately
  with grid area (factor 5: 328 × 176 cells, compared with 136 × 120 at level 1).
- **h_max and grid.** h_max is the highest top elevation (buildings and all vegetation levels)
  **across all scenarios at the site**, which gives all cases the same grid. The vertical spacing is
  1 m up to h_max + 5 m, then stretches to 4 m. The total height is at least 7.5 · h_max
  ([Zheng et al. 2021](../../literatur/literatur.md#zheng2021les)). Adding a taller intervention later
  can make older cases differ. The simulation table marks them with “≠h_max”.
- **winddamp.** Boundary wind damping below 7 m in PALM-meteo. No effect was detected in the
  courtyard, so the option is off by default.
- **Surroundings m.** PALM includes a ring of the actual surroundings (neighbouring buildings and
  surfaces) to account for shade and redirected wind. Results cover the courtyard only. The ring
  extends at most as far as the site package. Rule of thumb for sun above 30°: east and west up to
  1.7 × the height of neighbouring buildings, south 0.6 ×, north almost nothing.
  See [Shadow context](../../palm/schattenkontext.md). A larger ring takes longer to compute.
- **Transpiration.** PALM’s evaporative cooling from tree crowns (`plant_canopy_transpiration`),
  on by default (external check E7). Turn it off only for diagnostics. In that case the crowns
  release absorbed energy as sensible heat only.

The resulting job directory contains `INPUT/<fall>_static`, `INPUT/<fall>_p3d`, `<fall>.yaml` (LES only),
`<fall>_kern.npy`, `<fall>_fall.json` (summary with weather profile, mode, grid, buffers and vegetation report),
`<fall>_antrieb.json`, `<fall>_szenario.json` for scenarios, and `fall_bauen.log`.

### Standard case and output scope

Under **Calculation mode**, choose a **standard case**. It sets the calculation mode, output scope
and output interval to suit the question ([ADR 0006](../../adr/0006-palm-konfiguration-und-ausgabekatalog.md)):

| Standard case | Mode | Output | Available in | Notes |
| --- | --- | --- | --- | --- |
| School lab | Surface | minimal, hourly | Teaching, Research | none |
| Urban climate adaptation | LES, full physics | standard, hourly | Teaching, Research | Plant canopy model only if the site has crowns |
| Forest stand climate | LES, full physics | standard, hourly | Research | Soil moisture as eight layer values in PALM expert mode (required); the case build stops without crowns |
| Expert | free | free | Research | All settings in PALM expert mode |

“Full physics” means offline nesting with the turbulence generator, radiation with reflections,
land and urban surfaces, the plant canopy model with transpiration, and biometeorology, without
cloud physics or rain. Your own values in PALM expert mode take precedence over the defaults. After
the build, all values are recorded in the case recipe.

The **output scope** (`output_level`) sets what PALM stores. **minimal** (surface mode and RANS)
stores surfaces, 2 m and 10 m values, radiant temperature and shade. **standard** (LES) also stores
3D flow and thermodynamics, full vegetation, heat quantities, the soil, and every ground, roof and
wall surface through the surface output module. **all** (LES) stores everything PALM can output
for the model configuration and needs considerably more storage. Without crowns, the plant canopy
outputs are omitted; the build record and the run report say so. The run report also states that
PALM computes crown transpiration with a fixed soil moisture ([Own physics](../../palm/eigene-physik.md), section 7).

### PALM parameters for research runs

Once an administrator enables expert mode for your account, select **Advanced** and tick
**PALM expert mode (experimental)** in the top toolbar. The assistant opens the calculation
settings. Administrators can use the checkbox when signed in as themselves.
Choose the calculation mode first.
Use the small **i** button beside a field label to open its explanation. The buttons appear on
weather and calculation fields and under **PALM parameters in detail**.

**RANS (TKE-l, experimental)** is intended for short flow experiments.
It uses constant initial profiles and periodic lateral boundaries. If you leave
the duration at its default, PALM calculates 15 minutes of flow after the
surface spin-up. The input summary lists the values used.

You can set grid parameters, LES numerics, spin-up, output
intervals and selected soil, radiation and vegetation parameters. Blank fields
use the case builder's defaults. Saving records your settings in the case
recipe. Surface spin-up adjusts soil and surfaces. Atmospheric spin-up delays
the LES output. **Build inputs only** adds the **Generated PALM inputs** table
to the recipe.

## 9. Start and monitor a simulation

The **Simulations of this site** table lists each scenario, build time, mode, status and actions, newest
first. Use **Start** or **Restart**, **Profiles** for a chart or table of the hourly boundary profiles
of Θ, q and wind passed to PALM-meteo up to the model top, and **Log** in the advanced view.
For an aborted run, **Why?** shows the relevant PALM log lines in the status area. For archived runs,
**Report** opens a fixed run report in a new tab with a summary, provenance, scenario, weather,
PALM adjustments, metrics and checksums. **Note** lets you record a purpose, tags and text, for example
“comparison of old and new package” or “duplicate, ignore”. The purpose, tags and first line appear in
the table and are searchable. The note is saved as the editable `<fall>_notiz.md` in the job directory
and, after archival, as `notiz.md` with the results. The checksums in the report and `ablage.json`
exclude the note. The designation fixed at build time (`<fall>_kennzeichnung.json`) remains as recorded.

The case enters the queue ([run management](../../laufverwaltung.en.md)). As soon as cores and memory suffice,
the web server’s worker runs `ausfuehren.sh` in the job directory. LES first runs `pmeteo` to
build the dynamic driver. It then runs `palmrun` with a process count based on the host’s physical
performance cores. On hybrid processors, it uses P-cores only, in powers of two, up to `KC_KERNE`.
On an 8-P-core host this is 8. See `core/klimacheck_core/laufzeit.py`. In a measurement for Steinmühle on
14 November 2026, 8 processes took 2.59 minutes of wall time per LES minute and 16 took 2.66
(`validation/palm/kerne_test.sh`). The script writes `FERTIG` at completion. Closing the browser
has no effect on the running simulation.

- **palmrun.** The run scripts (`ausfuehren.sh`) use the full path to `palmrun`. At startup, the server searches
  `KC_PALMRUN`, `PATH` and `~/dev/_palm_build/bin`. See `/api/health` for the detected path.
  The interface displays an error and blocks the start if the executable is missing.
- **Parallel starts.** You can submit additional simulations. They enter the same queue and run in
  order as soon as cores and memory are available. **Cancel** in the run list removes a queued run from the
  queue or stops a running one; output written so far is kept. **Pause** puts a running case to sleep and
  **Resume** lets it continue. During the pause, memory and the reservation stay allocated, so no further run
  starts on these cores. The remaining time is estimated anew after resuming; the run time measured by PALM
  includes the pause.
- **Save points.** LES runs save their state every hour (PALM restart). If a run aborts or the computer crashes,
  at most the last hour is lost: **Continue from save point** queues it again from the last save point. **Stop and
  save** ends a running LES run after a save point; unlike pausing, cores and memory are released. The status column
  shows how many LES minutes the last save point contains. The save data are deleted when the run ends.
  [Run management](../../laufverwaltung.en.md#save-points-les-in-parts)
- **Status.** The table shows prepared, waiting in the queue (with the reason), running, complete, saved,
  aborted or output available. A running case shows the progress of the current spin-up or LES phase, local
  model time from `RUN_CONTROL` and an estimate of time remaining after 5 minutes of observing its
  pace. Spin-up takes minutes, whereas LES takes hours. The table refreshes every 15 s.
- **During a run.** PALM writes output once per output interval (default 1 h of model time). The times appear in the results
  view as they become available. Polling updates status while leaving the maps, comparisons, daily
  cycles and selected time in place. Changing simulation, scenario, comparison, tab or time loads
  the matching view. Use **Refresh** to reload the current selection with the latest output.
- **Measured run time.** On an otherwise idle 8-core test host, LES for the legacy courtyard (136 × 120 × 56
  points) took about 35 min per LES hour plus 2 min of spin-up, or roughly 5.5 h for 09:00–18:00.
  In surface mode, 24 h of spin-up took 297 s.

### Resource scheduler

In single-machine operation, individual starts and batch cases enter the same queue (`KC_DATEN/warteschlange`). The worker in
the web server takes them strictly in order: if the first entry cannot be admitted, all later entries
wait as well. A running case holds its reservation in its `status.json`. Flow, states and commands:
[run management](../../laufverwaltung.en.md).

The core limit is the number of available physical cores minus two. Each hyperthread counts as part
of its physical core. `KC_RECHNER_KERNE` can set a lower limit. Per-case requirements come from the
`-X` process count in `KC_PALMRUN_OPTIONEN`. Additional OpenMP and BLAS threads are disabled.

The scheduler uses the kernel’s current `MemAvailable`. It keeps at least 20 % of this memory free
at admission. Existing reserves stay fixed over an active reservation period. `KC_RAM_RESERVE_GIB`
can set a higher absolute reserve. The scheduler also accounts for the part of an admitted
reservation that the run has yet to use. Proportional set size (PSS) measures actual use without
double counting shared pages.

When case metadata exist, a documented block estimate uses the grid including halos, atmospheric
and horizontal fields, surfaces and a per-process base allowance. **Defaults pending a complete
PALM allocation audit** are 192 64-bit volume fields, 256 horizontal fields, 512 values per
estimated surface, 128 MiB per process and an extra factor of 1.5. These are assumptions. The
true upper bound on memory use is unknown. Without grid metadata, the scheduler explicitly
uses `KC_LAUF_RAM_GIB=16` GiB as a fallback requirement.

During new runs, the scheduler continues reading available memory. It reports any fall below
the reserve and blocks further starts. Running simulations continue. The scheduler applies no
systemd memory limits and performs no deliberate memory failures or load tests. If a case
exceeds its estimate or another program uses extra memory, the reserve may be exhausted.
The block estimate requires further technical review.

Existing batch scripts and processes continue in place. New scripts use the updated web server.
On 18 November 2026, restarting the web server preserved the PALM process identities.
The system briefly serialises the Git updates for completed result archives.
### Case recipe: connect model design and simulation

The starting cards offer **Research**, **Teaching** and **Explore** where the teaching profile allows
a choice. They appear in the simulation assistant with the existing illustrations and link to the
map, interventions and comparisons. **Explore** also opens its own window, which gives access to the
example courtyard and its actions. **Plant a tree** or **Change the surface material** creates a
separate variant if needed. Comparing temperatures requires computed results.

**Plan a case** in the top toolbar opens the case form with the tabs Overview → Model → Weather → Computation → Review.
The fields and lists cover project and scenario, ideal-day weather or measurement series, date and
simulation parameters. Additional parameters are under **Details**. Fixed values are shown as locked.
In **Explore**, the teacher presets weather and computation settings and the workflow keeps them in
the background. **Next**, **Back** and the tabs preserve input. A summary appears before saving.

Use **Edit this recipe in the assistant** to open a saved recipe and **Save as a new recipe** to create
a copy. Frozen geometry, source files and the original recipe are preserved. You need permission to
edit ideal-day weather values. For a different day or minimum wind from a frozen measurement series,
create a new case from that series.

See [Teaching profiles](../de/unterrichtsprofile.md#drei-arbeitsabläufe) for setting up the three workflows.
Under **Admin → Profiles → Assistant**, arrange existing modules into a learning path with your own
headings, texts, diagrams and field labels. See the [learning path instructions](../de/unterrichtsprofile.md#eigenen-lernpfad-zusammenstellen).
Surface simulation comes before LES in the selection. **Explore** offers surface mode only, and
existing simulations remain as they are.

**Site / Scenario** describes the spatial model. **Simulation** sets the weather, date, time window,
mode and computation parameters. The selection becomes the definitive input `<fall>_rezept.json` before
building the case. Teaching and simulation profiles supply defaults for the selection. The builder
reads the complete recipe, so later profile changes do not affect it.

**Simulation → Create and check case recipe** shows the recipe before model inputs are built.
Before a recipe is saved, the **Current selection** summary shows project, scenario, weather, date,
time window and spatial settings. It previews the controls. The button freezes these values into
the definitive recipe. Recipe details and build actions appear once a plan is saved. Exports require
a built case.

The list opens previous recipes for the same project, and the download link retrieves the JSON
file. **Build inputs only** and **Start with this recipe** use the displayed recipe and its checksum.
To change the settings above, create a new recipe. In the simulation table, **Recipe** opens the
saved inputs of a built case. Legacy cases keep their existing records. Batches get their recipes
when the batch is created, even if a case is built later. The project plan `projekt.json` creates
recipes through the same batch workflow. Use `--nur-rezept` on the command line to prepare a recipe
without building inputs. See [Tools](../../werkzeuge.md#vorgelagertes-fallrezept) for commands.

The recipe includes all simulation parameters, site and scenario assignments, copies of weather and
scenario data, output profile, purpose and tags. For web and batch preparation, it also includes the
PALM launch configuration. Base rasters stay in the data directory and are bound by checksums.
Changed source files or a changed recipe checksum block the next build. For different settings, prepare
a new case. Existing built cases are preserved. The later `_fall.json` records derived quantities
and a recipe reference. The recipe is the control file used before building.

The admin overview shows the recipe and build log together under **Metadata**. New result archives
include the recipe and copies of the input files. Existing archives retain their original contents.
A command-line recipe can explicitly omit PALM launch configuration when it is intended only for
building the case. See the [case recipe specification](../../../spec/fallrezept.md).

### Export the domain, materials and complete model inputs

Under **Simulation**, select a saved recipe for a built case and open **Download domain and model inputs**.

- **Domain for QGIS (.gpkg).** Open the file in QGIS. The layer `modellzellen` contains all raster
  attributes, including building heights and ground, wall and roof codes. The layers `domain`,
  `baeume` and `pflanzen` add the outline and point features. The table `materialien` contains
  complete material definitions. Join its `referenz` to the cells’ `boden_ref`, `wand_ref`
  or `dach_ref`.
- **Domain (.nc).** Saved site after applying the interventions, with all rasters, material
  definitions, plant parameters and georeferencing.
- **All model inputs (.nc).** Case recipe, build log, all PALM inputs and meteorological data,
  including byte-for-byte originals and readable NetCDF groups. For LES, the dynamic driver must
  already exist. This full export is unavailable while the case is running or waiting. Domain
  export remains available.

The domain represents the model grid with the chosen surroundings, before extra PALM buffering
and case adjustments. It contains cell polygons and building heights. Original CAD geometries
are outside this export. Historical cases without a saved domain state have no domain
reconstruction. QGIS edits must be applied to cases separately. See the
[model export specification](../../../spec/modellexport.md) for structure and limitations.

### Simulation pipeline in the admin area

The admin page has tabs for **Simulations**, **Profiles**, **User accounts**, **JSON** and **News**.
Switching tabs shows another section and preserves unsaved input. The URL fragment (`#tab=…`)
records the selection. Use the arrow keys, Home and End to navigate the tabs.

After admin sign-in, **Simulations · full pipeline** shows all projects together, including
running and waiting cases, batches awaiting a start, prepared individual cases and, optionally,
completed cases or input artefacts. **Running now** shows the phase, progress, model time
where PALM provides it, and the timestamp of the latest progress reading. The percentage refers
to the displayed phase. **Waiting or scheduled next** includes cases waiting for resources,
active batches with cases still to run, and cases that need to be started. Batch position is the
position in the saved list. Parallel admission has no guaranteed global start order.
Use **Refresh overview** to take a new snapshot.

On a single-machine installation, use **Pause**, **Resume**, **Move to front**,
**Move to end**, or **Remove from queue** in this list. For a built or queued
case, choose **Start without CPU/RAM check** to release that
case for the next worker cycle. The action is recorded in the queue log. [Run management](../../laufverwaltung.md#ablauf-eines-laufs)

Runs are grouped by domain. Coloured labels distinguish sites and case content. **Domain**,
**Purpose**, **Content / tags** and the archive filter combine on the loaded snapshot. New domains,
purposes and tags appear automatically. Each colour is derived from the category ID and stays fixed
when filtering. Several categories can share a colour. Colours always accompany text and carry
no quality rating.

Under **Simulation → Run classification**, enter a purpose and comma-separated tags. Blank fields
are generated from the scenario, intervention types and ensemble. Changing a surface material
counts as unsealing only where the classification supports that interpretation. An entry inherits the
current classification when added to a batch. Preparation freezes the domain (the project’s base model),
purpose, tags and provenance in `<fall>_kennzeichnung.json`. The batch and later case build carry
this classification in `laufkennzeichnung`. It has no effect on model settings. The API accepts
`zweck` and `tags` for the case or batch entry. Use `null` for automatic values and an empty
list to specify no tags. The direct case builder accepts `--zweck`, repeated `--lauf-tag`, or
`--kennzeichnung` with the frozen JSON file.

Older cases without a saved classification show **Assigned automatically for display**.
Values generated when the case was created have a separate provenance label. Readable run titles
appear above technical IDs. The trailing sequence numbers identify runs and have no meaning as
random-sequence or experimental-variant numbers. **Run details** groups classification, model and
weather, grid and outputs, and execution and provenance. Expand the separate JSON view for technical
data. **Compare two runs** highlights differences and missing values. Matching displayed values
alone are insufficient evidence of identical model inputs. Grid details are shown as cell counts
and cell width in metres. For pending builds, the page indicates that the final grid is created
during the build. It also identifies missing historical grid details. This view reads metadata
without opening model fields or reconstructing grids.

**Profiles** groups display, selection, trees, simulation settings and permissions. **User accounts**
contains **Edit accounts**, **Last seen** and **Visit history**. A search and selection list pick an
individual account. Its form also fits narrow displays. Switching accounts and searching preserve
unsaved input. The save action still applies to all accounts together. The visit history can be
filtered by account or group and by local start and end times. It includes visits that overlap the
selected period. Empty boundaries are open. **Reset filters** clears all three filters. The filter
operates on the current snapshot without editing saved visits.

**Refresh overview** reads metadata and process states only. An orphaned process ID is excluded
from the running-batch count.
Data errors remain visible. The overview also shows physical cores, the budget after reserving
two cores, the number of PALM processes, available RAM and the minimum reserve. The endpoint
`GET /api/admin/pipeline` requires a valid admin sign-in. See the
[pipeline assessment](../../pipeline-pruefung.md) for an inventory and its limitations.

### Batch: plan several simulations

Use **Batch** on the **Simulation** tab to queue a list for comparison, such as one baseline against
several plans or one plan under several weather conditions. It is intended for users who choose
scenario, weather, window, buffer and transpiration settings and want the system to handle namelists,
driver files and `palmrun`.

1. Select the scenarios, choose settings above and click **Add with current settings**. This makes
   one entry per scenario. For additional variants, change the settings and add again.
2. Enter a name and use **Create batch**. This reserves the case names and freezes the scenario and
   weather profile for each case. Model inputs are built later. Future changes in the interface do
   not affect the saved batch.
Creating a batch queues its cases; there is no separate start step. The worker in the web server
runs them in order, several at once when cores and RAM allow. If a build, pmeteo or PALM fails, the
next case follows. The rough sum of individual times does not predict the wall time. **Start batch**
queues older batches that were never started.

The **queue log** (`KC_DATEN/warteschlange/protokoll.jsonl`) records every step with its full command,
the end of each case as completed or aborted, and the failure location from the PALM log. The batch
status shows the lines for its cases; older batches show their `batch.log` first. To inspect, remove,
cancel or move up cases without the interface, see [run management](../../laufverwaltung.en.md).
The machine-readable `batch.json` uses the same fields as the interface. You can write it yourself and create a batch with
`python3 -m klimacheck_web.batch anlegen datei.json`.

Cases appear under **Simulations of this site** with the same status, profiles, logs and results
as individual runs. Deleting a batch removes its batch directory. Built cases remain. The estimate
is approximate (legacy courtyard, 8 cores, about 2.1 wall-clock minutes per LES minute).
Larger areas take longer.

## 10. Results

Select a simulation and move the time slider. **Running and aborted simulations** show a preview.
During a run PALM writes the XY sections to binary files for each process (`PLOT2D_XY_*`) and
merges them into NetCDF at the end. The interface assembles the tiles itself
(`web/klimacheck_web/vorschau.py`), with a snapshot per output interval from the first
LES output. The preview uses the fixed XY planes. This leaves gaps over higher terrain and excludes
the terrain-following mask. To recover the full NetCDF output of an aborted run, use
`validation/palm/les_tag/ausgabe_retten.sh <fall>`. The three maps sit side by side in the results
column. Plain-language explanations and information about the selected simulation are in the
**To the results** box on the left.

**Colour scale:** The default **Fixed** scale uses the same range for each quantity across times,
simulations and sites. This makes the maps comparable and prevents an outlier such as cold water
from compressing the other values into one colour. The provisional scales set on 14 November 2026
are in `web/klimacheck_web/groessen.json`, with separate scales for difference maps. The
data-driven scale uses the 2nd–98th percentiles of the map. The legend gives the share of cells
outside the scale.

**Three tabs** organise the results: **Selected simulation**, **Compare simulations** and
**Compare interventions**. The link includes the current tab.

**Selected simulation:** The main maps show UTCI or PT, Tₘᵣₜ and surface temperature,
subject to the profile's permissions. Expand a group below them, such as **Air** or
**Energy balance**, to load its maps. Groups stay open when the time or run changes.
**Mean** selects means over the output interval or instantaneous values where available.
Open **Original PALM fields** to select one field at a time when the run has NetCDF output
and your profile permits access. The map uses the stored unit and loads the selected field
for the current output time. The **result map** at the top right shows one quantity large and complete; its list contains every quantity
allowed for the run and profile. The **Large** button on a small map opens that quantity there. With **Link maps**,
a circle marks the same location in the map on the left and in the result map, converted by location. **Values at
the cell** lists the model at that location and all loaded result quantities while you move the pointer; **Load all
quantities** loads the rest, **Copy** puts the table on the clipboard. The panels in the right column can be
reordered with the ⠿ handle or ↑/↓; **Default order** restores the arrangement. The study area map on the left now
shows only the model (material, shade, soil profiles …).

### Reading values on maps and sections

The **Values at pointer** switch in the courtyard map tools and the **Values** switch by the
result and section zoom buttons control the tooltip and pointer marker for all maps. The switches
stay in sync and the browser remembers the choice. While drawing interventions, the floating
display on the courtyard map pauses automatically. The information tool restores it. A
**right-click** copies the reading even when the display is off, without placing an intervention or
measurement point.

When enabled, position and values appear beside the pointer and below the map. The copied text
includes the quantity and unit, case and available output time. The same applies to courtyard and
shadow maps, single and additional maps, variant and simulation comparisons, and all section axes.

On the material map, the readout shows the cell inputs from the current scenario. This includes
the surface material and its recorded properties, terrain height, data source, and any vegetation
or building details. Click with the information tool to keep the readout below the map.

Readings distinguish **projected easting and northing with an EPSG code** from **model X/Y** in
metres. The courtyard map uses the current site's spatial reference. Result and section maps use
the saved INPUT static driver and the core mask for their case, accounting for the buffer and grid
rotation. If the case lacks a spatial reference, the display says so explicitly.

Raster maps report cell centres. Model X increases eastward and model Y northward in model
coordinates, with the origin at the south-west of the analysed core. Section readouts include all
three stored coordinates, including the fixed coordinate of the section. Z refers to the PALM model
zero point, with no specified geodetic height reference here. Readings use stored grid positions
without interpolation.

Missing values are labelled **no value** and a genuine zero is displayed as 0. Temperature
differences use K. Absolute temperatures use °C or the unit of the selected quantity. In a comparison,
the copied text gives the direction of subtraction. Hover and right-click operate on values already
loaded. If browser clipboard access is blocked, the readout below the map can still be selected and copied.

### Spatial sections (Advanced)

In expert mode, the **Spatial section** panel is above the daily cycle and maps under
**Selected simulation**. Select the collapsed heading to open its controls and graphic. Fields only
load while the panel is open. It reads completed LES cases with a `FERTIG` marker and suitable 3D
files. Running, aborted and surface-mode simulations are excluded. For older cases without stored
atmospheric volume fields, the panel names the missing output and the existing maps stay available.
An explanation accompanies disabled controls when completion status, surface mode, a missing section
module or unsuitable or absent data prevent selection. A file ending in `_3d.nc` may contain only
soil temperatures. A section requires the atmospheric volume fields in the selected instantaneous
or averaged file.

- **Quantity:** Potential temperature Θ in °C, humidity q in g/kg and wind components U, V and W in
  m/s, as available. U and V follow the model axes, which can differ from geographic east and north
  on rotated grids. The section adds no wind speed or comfort index.
- **Section:** XY holds height Z fixed, XZ holds Y fixed, and YZ holds X fixed.
- **Position:** Choose from stored coordinates. X and Y use the core origin, and Z uses the PALM
  model zero point. Z is an elevation in that system, not a terrain-following height above ground.
  All stored non-negative Z positions can be selected, with no fixed upper limit.
- **Time and mean:** Use the existing time slider and mean switch. If the averaged 3D file is
  missing, the panel explicitly labels available instantaneous values. The time matching window
  used for result comparisons is 0.26 hours. The panel gives the actual selected time and reports
  missing times.

Axes use the actual coordinates and height spacing. Colours use the 2nd–98th percentile of the
section. Grey denotes missing values, for example at buildings or terrain. The display uses
the native spatial samples, and U, V and W stay on their respective staggered grids, so selectable
positions can differ. Display cell boundaries lie between stored coordinates. Nothing is
extrapolated beyond them. For XZ and YZ, a dashed line marks the section on the courtyard map
when cell size, raster shape and rotation match the current site. The line does not establish
whether the base model changed after the simulation.

Changing a selection loads the corresponding section. The periodic status check does not read
3D fields. **Reload** also reloads the section. The panel requires the advanced display, and the
profile permission for **Additional PALM outputs** applies at the API as well.

**Output for new LES cases:** Case building adds `u`, `v`, `w`, `theta`, `q` and their means to
the existing PALM volume output for the whole model domain. No limiting `nz_do3d` is set, so PALM
writes all heights through index `nz + 1` by default. The computational grid and physics are
unchanged. Outputs keep the output interval of the case (default 3600 s, 1800 s before 6 December 2026), with no extra output times. They
include the PALM horizontal buffer. The section display still extracts the core, now across
its full stored height. The case summary records the setting in `schnittausgabe` as
`umfang: vollstaendige_rechendomain`, with no artificial height limit. Existing jobs, namelists and
results are left as written. For PALM's `data_output` and `nz_do3d`, see
[PALM 25.10, Namelists](../../literatur/literatur.md#PALMDevelopers25_10Documentation), sections
`data_output` and `nz_do3d`. The default of `nz + 1` was checked again on 17 November 2026.

**Project rationale:** Simulation time is expensive, so retain the complete spatial fields.
Later questions may go beyond UTCI and the current section display. Limits in the current interface
should not force a rerun to investigate them. The project lead's detailed rationale is in
[ADR 0004](../../adr/0004-vollstaendige-3d-ausgabe.md).

**Checks:** Synthetic NetCDF files with analytical spatial distributions cover orientation,
core cropping, staggered grids, irregular heights, units, fill values, averages, time matching, full
stored height and preservation of source files. API and browser tests cover the controls and profile
restrictions. A completed PALM run with the added outputs and a check against a real PALM 3D file
remain to be done.

### Loading and comparing

Changing the simulation, comparison run, time, tab or display options loads the view automatically.
Use **Reload** to refresh the same selection. On **Selected simulation**, the button is by the
simulation selector. The periodic status update leaves the results view in place. The selection
survives a failed status request. Long entries in closed dropdowns are limited to the panel width.
If a comparison lacks output at the selected time, the heading remains, with a note and the last
available time. For a running case, this can read “not yet available”. The slider stays at the
selected time, and missing time steps are distinguished from missing quantities.

**Compare simulations:** A is the simulation selected at the top. Choose B in the tab, for example
to compare LES and surface mode, two weather conditions or two buffers. For each quantity in the
catalogue, the row shows A, B and A − B at the same local time. A and B use the same colour scale.
Select the groups and use **Mean** for time means where available. The table gives mean A,
mean B, A − B with its 5th–95th percentiles and, for UTCI, the share of the area under strong heat
stress (32 °C and above). A note identifies differences between the runs in mode, weather or grid.
A different scenario name on its own is expected in a baseline-versus-intervention comparison
and triggers no warning. The daily cycle shows B with a dashed line. Warnings have a dark-red
label and warning icon. Ordinary context for A, B and time uses regular formatting.
When B has no means, the existing backend mapping can supply its instantaneous counterpart, for
example `utci_av` → `utci` and `bio_mrt_av` → `bio_mrt`. The B map then says “instantaneous
value” and the daily cycle also identifies the difference in time basis. Quantities missing from B,
such as PT in surface mode, are left missing. Maps and table rows follow the groups Comfort,
Radiation, Surface, Air and Energy balance. The same order applies to the map groups
under **Selected simulation**, with the existing order within each group.

**Export for QGIS** (button at the top): exports each quantity from the selected simulation as
a GeoTIFF in the site's EPSG system, one band per output time, with local time as the band name.
A QML file beside each raster supplies its fixed colour scale. QGIS loads it when adding the layer.
With the comparison from the current tab, the export also includes `<größe>_minus_vergleich.tif`.
The comparison is the baseline in **Compare interventions**, B in **Compare simulations**, or the
selected comparison run in **Selected simulation**. Measurement points and areas are in
`messpunkte.gpkg`, their daily cycles in `tagesgang.csv`, and the contents are listed in
`LIESMICH.txt`. The export is stored under `KC_DATEN/exporte/` and downloads as a ZIP.
On the command line use `python3 -m klimacheck_web.export <fall> [--vergleich <fall>]`.
For a whole project, use `site/projekt.sh <projekt> export`. Cases go to
`<projekt>/export/<fall>/` and variants compared with the baseline go to
`<projekt>/export/<variante>_gegen_ist_<klima>_<rechnung>/`.

**Run report** (command line): `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>` writes
`<fall>_bericht.html` once with a table of contents, a summary, PALM adaptations, **Inputs and
provenance** (site package with provenance, build warnings and corrections, and weather with the
measured series' `HERKUNFT.md`), **Material sources** (soil and building records from the version
of the package used in the run, with values and provenance, and intervention catalogue materials
with their PALM values), scenario, forcing, indicators within the study area, **Outputs** (what
goes into the archive, analysis and raw packages), and checksums. It also writes JSON and
`.sha256` (`web/klimacheck_web/laufmappe.py`). From 22 November 2026 the package version uses
`<fall>_paketstand/`, copied during case building. For other cases use the package matching the
case recipe checksum, or the package valid at build time (the current package or the first
`.sicherung` after the build). If the version cannot be substantiated, the report says so.
For earlier runs, `… -m klimacheck_web.bericht <fall>|alle --fassung2` writes a second edition,
`<fall>_bericht_v2.*`, alongside the first and copies it to the archive if the run is already there.
The **Report** button then shows the second edition.
`… -m klimacheck_web.bericht <base_run> --vergleich <scenario_run>` writes the **Base run − Scenario run**
comparison as `.de.html`, `.en.html`, `.json` and `.sha256` to `vergleich/` in the base run's job directory; under
**Compare simulations**, the **Comparison report** button generates and opens the same report for A and B in the browser.
Positive temperature differences indicate
cooling in the scenario run. The table shows both local times for each output index. The comparison checks array shape, the stored coordinate reference system and the affine transformation of the evaluation core. A missing or mismatched spatial reference prevents the comparison report from being written. Cases with a scenario have a `<fall>_szenario_paket/` directory from
0.9.25, with GeoPackage and GeoTIFF files for the scenario.
See [Analysis](../../auswertung-konzept.md#1-szenario-paket-je-fall).

**Compare interventions** (variants against baseline) is the main teaching view. It shows the
effect of each intervention and opens below the selectors. A selected quantity is displayed for all
variants, two maps per row, as variant − baseline at the time selected by the slider. All maps
share a scale, either fixed from the catalogue or based on the 98th percentile of the displayed maps.
Blue is cooler and red is warmer. The baseline is the existing state with the mode and weather of
the simulation selected at the top. By default, only variants with the same mode and weather are
selected so the difference isolates the intervention. Other variants can be selected manually.
The learning objective appears under each variant name. Maps follow the slider, quantity and
selection. A note lists variants that lack output for that time or quantity.

**Compare with simulation** (Advanced) compares two arbitrary simulations, for example LES and
surface mode, two weather conditions or two buffers. Turning off **Advanced** hides and resets
this comparison.

**Share the view:** After `#`, the browser address stores site, scenario, simulation, comparison,
display, UTCI/PT, scale, mean and time. **Copy link** copies the address. On a computer with the
same site and simulations the link opens the same maps. If an item is missing, the corresponding
default applies. Measurement points are stored independently of the link.

**Surface energy balance:** Select this quantity in the daily cycle to see net radiation, sensible
and latent heat flux and ground heat flux at the first measurement point through the day
(PALM `rad_net*`, `shf*`, `qsws*`, `ghf*` in W/m², using PALM's sign convention). The chart shows
where the incoming energy goes and helps explain surface heating. Ground heat flux is available
for natural surfaces in the land surface model, excluding roofs and walls, in outputs from 0.9.3.

**Soil temperature by depth:** In the daily cycle under **Combined**, this shows the temperature in
the soil or paving below the first point, from the surface to just under 3 m (PALM soil layers,
layer centres from 0.5 cm to 2 m). Each output time has a line, from blue early to red late.
Black marks the selected time, and a dashed line marks the selected comparison. The depth axis
uses a square-root scale to make the thin upper layers legible. Compare how far daytime heat
penetrates under, for example, a synthetic sports surface and grass. Values apply to land surface
model surfaces (soil, grass, paving and sports surfaces), excluding roofs, walls and water. The
source is the 3D `t_soil` output (`land_surface_model_mod.f90`, `lsm_data_output_3d`), available
in both modes from 0.9.7. PALM's wall temperatures by depth are four separate 3D fields, one per
direction (`usm_t_wall_0` through `_3`, `urban_surface_mod.f90`). Their size is why they are disabled.

- **Perceived heat (UTCI)** uses the colours of the UTCI heat stress classes, with the share of
  the area in each class. The thresholds are none below 26 °C, moderate from 26 °C, strong from
  32 °C, very strong from 38 °C and extreme from 46 °C.
  See [Bröde et al. 2012](../../literatur/literatur.md#broede2012). PALM's perceived temperature PT is
  an alternative in LES. PET is not calculated.
- **Mean radiant temperature (T_mrt)** and **Surface temperature** use a colour scale and show
  the mean.

Use **View** → **Result of the selected simulation** to plot quantities such as wind on
the left-hand map, with tree crowns outlined. The **Original PALM fields** panel in **Results**
provides individual original fields.

**Difference** (Advanced): Select a comparison simulation and show the **Difference to comparison**.
All maps and daily cycles show simulation − comparison at the same local time. Blue is lower, red
higher and white no difference. The legend describes the mean difference across the courtyard.

**Measurement points:** Click a result map to set a point (P1, P2 …), or drag to select an area
(F1 …, mean across the included cells). Up to eight are saved in this browser for the site and
available for each simulation. **Daily cycle** shows how values change over time for the selected
quantity. It starts collapsed when there are no points and opens when you add the first point or area.
The points appear on every result map. With a comparison (B, the baseline, or the
selected comparison simulation) choose **A and B** (comparison dashed) or **Difference A − B**.
Select chart or table. The chart's vertical line marks the selected time. Click the chart or drag
the marker to choose the nearest available output time. The maps update when you release it.
**CSV** downloads the values.
For a simulation in progress, the daily cycles grow as new outputs become available, checked every 15 s.

When changing simulation, the slider selects the output nearest 15:00 local time.
**Means** selects means over the output interval in place of instantaneous values. Values are limited to the core
(courtyard).

| Quantity | Source | Note |
| --- | --- | --- |
| Θ at 1.5 m, wind at 1.5 m | Mean output (output interval) | Instantaneous in surface mode |
| UTCI (perceived heat map) | Recomputed by KlimaCheck ([Bröde et al. 2012](../../literatur/literatur.md#broede2012), via pythermalcomfort). In LES from Θ, q, T_mrt and the Euclidean wind speed at 1.5 m, converted to 10 m | Same UTCI calculation in both modes. Means only for runs from version 0.4 |
| T_mrt, PALM-BIO UTCI, perceived temperature PT (not PET) | BIO output, instantaneous | LES only. PALM-BIO adds the absolute component values to obtain wind speed (see [Assessment of the external review](../../external-review-bewertung.md), E1). Displayed for comparison |
| T_mrt (surface mode) | Radiation model, `rtm_mrt` (3D output) | Instantaneous during spin-up. No value on roofs |
| UTCI (surface mode) | Recomputed from prescribed air, q, `rtm_mrt` and 10 m profile wind | Conditional model value given prescribed air and wind. Accuracy against measurements requires independent evidence. No value on roofs |
| Θ (surface mode) | Lowest XY plane, prescribed air during spin-up | Higher planes do not evolve during spin-up |
| T_mrt, PALM-BIO UTCI mean | BIO from averaged inputs | LES only, smoother than instantaneous data |
| Direct solar radiation (W/m²) | Radiation model, `rtm_rad_inswdir_up` (3D output) | Direct sun on ground and roofs in both modes; 0 W/m² in building shade, partial shade beneath tree crowns (LAD); cases built after `8de62fd` |
| Direct sun (%) | From `rtm_rad_inswdir_up`, divided by the unshaded domain maximum at the same time step | 0% in full shade, 100% on an unshaded horizontal surface, 0% at night |
| Sunshine duration (h) | From `rtm_rad_inswdir_up` and PALM solar elevation over the simulated window (at most 24 h) | Sum of intervals with solar elevation ≥ 3° and DNI = value / sin(solar elevation) > 120 W/m² ([WMO](../../literatur/literatur.md#wmo_wmdr_sunshine); the 3° limit is an assumption); cumulative in the daily cycle at measurement points. Each output time counts its instantaneous value times the output interval, so each change between sun and shade is uncertain by up to half an interval. In LES only the simulated window (e.g. 9–18 h) is covered, not the whole day |

**Comparison:** The difference is case − comparison at the **same local time**, blue negative and
red positive. If the comparison lacks a time mean (surface mode), the maps and daily cycle use
its instantaneous value. If the quantity is absent, the daily cycle shows the selected run alone,
with a note. The interface warns when the cases differ in mode, weather profile or h_max. Then the
difference reflects these factors as well as the intervention.

**Signs and time pairs differ between map and report.** Under **Compare interventions**, maps show
variant − baseline: if the baseline is the initial state, cooling from the intervention appears blue
(negative). The comparison report (`klimacheck_web.bericht … --vergleich`, or the **Comparison report** button
under **Compare simulations**, A − B) computes **Base run − Scenario run**
instead, so the same cooling is positive there. Maps pair outputs by the same
local time, the report pairs them by output index and lists both local times. Runs with the same output
schedule give the same pairs either way.

Turbulence makes instantaneous values fluctuate in individual cells. Even two LES simulations of
the same scene differ (the methods document contains a provisional estimate from one pair of runs).
An evidence-based threshold for interpreting differences at cell level is still needed.
Use area means and averaged quantities for interpretation.

### Quantities in the results view

**Illustrated explanations:** Select **i** by **View**, next to the daily cycle quantity, in
**Compare interventions** or in the three map titles. The window explains what the selected
quantity measures and what it depends on, with an explanatory diagram. The illustrations are
schematic. The same explanations appear under **Quantities explained** at the end of this help
page. The topics are registered under `themen` in `web/klimacheck_web/groessen.json`, the current
interface and help page use the language catalogues for the explanations, and the diagrams are in
`web/klimacheck_web/static/groessen/`.

The dropdown lists for **View** on the left and the daily cycle group the quantities into
Comfort, Radiation, Surface, Air and Energy balance. Hover over a
quantity for a plain-language explanation. After selection it remains in the list's tooltip.
Groups, units and scales are defined in `web/klimacheck_web/groessen.json`.

**Air temperature at 2 m** is absent in surface mode from 0.9.25. PALM's 2 m and 10 m diagnostics
stay at their initial profiles during spin-up (see [Methods, outputs](../../palm/methode-les-tagesgang.md))
and are labelled accordingly in the raw output.

The normal view includes T_mrt, UTCI, wind, **air temperature at 2 m** (PALM `ta_2m*`, temperature
2 m above the local surface with pressure at that height), and surface temperature. **Advanced**
adds potential temperature Θ. **Original PALM fields** shows individual fields from the NetCDF
output in their stored units. The label identifies how the value is located in space and time.

| Label | Meaning |
| --- | --- |
| Plane x m above the lowest point | Horizontal section at a fixed elevation above the lowest point in the area. Where terrain is higher than the plane, there is no value |
| nth grid level above ground (terrain-following) | LES mask output follows terrain. On a 1 m grid, the first level is 0.5 m and the second 1.5 m |
| At the surface or 2 m/10 m above ground | PALM quantities with `*`, one value per column at the surface (e.g. `tsurf*`) or diagnosed at 2 m or 10 m above it |
| Instantaneous value | Value at the exact output time, subject to turbulent fluctuations |
| Mean over the output interval | Mean over the output interval preceding the output time, smoother and more suitable for comparisons |

Water cells use the water temperature for the case from the measured series, weather profile
`wasser_t` or site value `wasser_t`. Case building stops if no value is available, so PALM's default
of 9.85 °C is never selected silently.

## 11. Logs and activity history

- **Activity history:** Each change (scenario creation, intervention, undo, import, deletion,
  weather profile, case build with command, start, completion or abort), rejected entry and error
  is written as a JSON line with UTC time to `KC_PROTOKOLL`. The interface shows the recent
  entries for the site.
- **Commands:** Entries with a command-line equivalent include a copyable command in `befehle`.
  This covers case building (`fall_bauen.py` with all options), queued runs (the
  run’s commands, including `pmeteo`, inserting radiation and `palmrun`), batch creation
  (planned case builds) and queuing, and opening a log in the editor
  (`xdg-open`). With **Advanced**, the last command appears below the status line and the
  **Logs** tab lists all commands with a copy button (`/api/befehle`). Use the copied line to
  repeat a step from the command line.
- **Run logs:** **Log** in the table shows the last 200 lines of `palmrun.log`, `pmeteo.log`,
  `fall_bauen.log` or `starten.log` in the **Logs** tab. **Open in editor** or a double-click on
  a log opens the full file with the default editor on a locally running server (`xdg-open`).
  For a run started manually, the log is `KC_PALM_ARBEIT/<fall>.log`.
  Text written by KlimaCheck itself (build log, archiving, import log, `HERKUNFT.md` of the open data import)
  appears in the language in which the run or import was started. `palmrun.log` and `pmeteo.log` come from PALM
  and PALM-meteo and stay in their original form.

## 12. Buttons

| Area | Control | Action |
| --- | --- | --- |
| Study area | Site, Scenario | Load a site package or scenario (`ist` = baseline) |
| Study area | + Project | Create a project at the selected site. It has its own variants and results, with base model, plans and weather from the site |
| Header | Learning path | Open the assigned learning path |
| Header | Plan a case | Open the case form |
| Header | Advanced | Show or hide additional settings |
| Each column | Collapse / edge handle | Collapse the column to the edge or expand it again |
| Header | Help | Open this page |
| Study area | View | Material, provenance or building height |
| Study area | +, −, Full (Ctrl + mouse wheel) | Zoom in, zoom out, show full area |
| Results maps | −, +, ⟲, ⤢ | Zoom out, zoom in, show full map or open a movable and resizable window (Esc closes it) |
| Study area | Aerial image, Opacity, Choose overlay | Show aerial imagery or choose and upload a georeferenced GeoTIFF as a drawing guide |
| Scenario | Create | Copy the selected scenario to create a new one |
| Scenario | Export / Import | Download a scenario as JSON or create one from checked JSON |
| Scenario | Archive / Restore | Move the variant to the archive or return it to the active list. Files and results remain available. |
| Scenario | Description, Learning objective, Save | Store the variant text in the scenario file |
| Interventions | Info | Click a location for details |
| Interventions | Undo last intervention | Undo (formerly in the Scenario tab) |
| Interventions | Surface material / Soil profile | Choose a rectangle, polygon or circle under **Shape** and map the area |
| Interventions | New building, Demolish, Change building | Draw a building with height, type and material, demolish it, or change the entire building |
| Interventions | Paint vegetation | Apply tree cells or hedges, or remove vegetation, in a circle (level 1) |
| Interventions | Tree / Remove tree | Place an ellipsoid tree or remove the nearest one (level 2) |
| Interventions | PALM tree / Remove PALM tree | Use palm_csd for a tree of a given genus (level 3) |
| Simulation | Weather, Daily cycle | Choose a weather profile and plot its daily cycle |
| Simulation (advanced) | Save as profile | Save custom weather values |
| Simulation (advanced) | Mode, Buffer, Window, Day, winddamp, Incomplete trees | Configure a simulation |
| Simulation | Create and check case recipe | Freeze the selection, display and download the recipe |
| Simulation | Build inputs only / Start with this recipe | Build the displayed recipe and optionally add it to the queue |
| Table | Start / Restart | Start a prepared or aborted simulation |
| Results | Download | Download archived results as ZIP. Pack all run files on the server and download the raw tar archive with its checksum |
| Table | Profiles | Show hourly boundary profiles for Θ, q and wind as chart or table |
| Table | Report | Open the run report in a new tab for archived runs |
| Table | Note | Record purpose, tags and a run note afterwards (`<fall>_notiz.md`) |
| Table | Log (advanced) / Why? | View logs or error lines explaining an abort |
| Table | Delete | Permanently delete a simulation, its inputs, outputs and logs after confirmation. Applies to inactive cases built by KlimaCheck |
| Logs (advanced) | Reload, Open in editor, Double-click | Reload logs or open them in the default editor |
| Results | Simulation, Means, Time | Select simulation and time |
| Results | Compare interventions: Quantity, Baseline, Variants, Reload | Show the difference between each variant and the baseline, side by side |
| Results (advanced) | Compare with simulation, Show | Choose two simulations and optionally show the difference at the same local time |
| Results | i by selectors and map titles | Open an illustrated explanation of the selected quantity |
| Results | Compare interventions, Compare simulations, Selected simulation tabs | Choose the results view |
| Results | Compare simulations: B, Groups, Reload | Show all selected quantities for A, B and A − B with a table |
| Results | Export for QGIS | Export GeoTIFF, QML, GeoPackage and CSV as ZIP and under KC_DATEN/exporte |
| Results | Scale, Copy link | Choose a fixed or data-driven colour scale and copy a link to the current view |
| Interventions | Green facade, Green roof | Drag over buildings to assign a share of green wall or roof cover |
| Edit | View → Shadows / Sun hours, Clock, Play | Preview shadows of the current edits without a simulation |
| Simulation (advanced) | Buffer (slider), Surroundings m, Transpiration | Set the buffer as factor · h_max and enable or disable crown transpiration |
| Columns | Drag divider, double-click | Adjust or reset column widths |
| Results maps | Selector above first map | Display UTCI (KlimaCheck) or PT (PALM, LES only) |
| Results maps | Click / drag on a map | Add a measurement point or area |
| Edit | View → Result … | Show an output quantity from the selected simulation on the left map |
| Measurement points | Quantity, View, CSV, Remove all, × | Select a daily cycle, view as chart or table, download values and remove points |

## 13. Known limitations

- Shade sails are not yet available as an intervention. Buildings, facade greening and green roofs
  are available.
- The tree library includes only values supported by literature. Any missing value uses the
  palm_csd default.
- The original local setup uses a shared state with no login or group sessions. For operation with
  accounts, see [Network operation](netzbetrieb.md).
- Memory requirements are estimated before startup. Unexpected growth in other programs can
  reduce the available reserve. The scheduler then holds back further cases, while existing
  simulations continue.
- The model results have not been checked against measurements. The forcing described here is
  an idealised day or a measured series. TRY is not yet integrated as a forcing source in this
  setup.
- The interface shows a north-oriented grid. A rotated courtyard requires its enclosing rectangle.

## References

Full references and their verification status are in [literatur.md](../../literatur/literatur.md).
[Maronga et al. 2020](../../literatur/literatur.md#maronga2020),
[Kadasch et al. 2021](../../literatur/literatur.md#kadasch2021),
[Fröhlich and Matzarakis 2020](../../literatur/literatur.md#froehlich2020palm),
[Zheng et al. 2021](../../literatur/literatur.md#zheng2021les),
[Holzworth 1964](../../literatur/literatur.md#holzworth1964),
[Bröde et al. 2012](../../literatur/literatur.md#broede2012),
[Heldens et al. 2020](../../literatur/literatur.md#heldens2020),
[Lalic and Mihailovic 2004](../../literatur/literatur.md#lalic2004),
[Markkanen et al. 2003](../../literatur/literatur.md#markkanen2003),
[palm_csd](../../literatur/literatur.md#palm_csd_25_10),
[PALM source and documentation](../../literatur/literatur.md#palm_src_docs_25_10).
