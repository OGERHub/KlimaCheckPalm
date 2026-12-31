---
title: "KlimaCheck 0.1.0"
subtitle: "Understanding microclimates and designing places for a changing climate"
date: "Methods report · Release draft"
lang: en-GB
documentclass: article
papersize: a4
fontsize: 11pt
geometry: "margin=22mm,top=20mm,bottom=20mm"
mainfont: "DejaVu Serif"
sansfont: "DejaVu Sans"
monofont: "DejaVu Sans Mono"
colorlinks: true
linkcolor: teal
urlcolor: teal
links-as-notes: false
header-includes:
  - \usepackage{fancyhdr}
  - \setlength{\textfloatsep}{12pt plus 2pt minus 2pt}
  - \setlength{\intextsep}{10pt plus 2pt minus 2pt}
  - \usepackage{ragged2e}
  - \usepackage{needspace}
  - \usepackage{fvextra}
  - \AtBeginDocument{\RaggedRight\fvset{breaklines=true,breakanywhere=true}}
  - \setlength{\emergencystretch}{2em}
  - \widowpenalty=10000
  - \clubpenalty=10000
  - \pagestyle{fancy}
  - \fancyhf{}
  - \fancyhead[L]{\small\sffamily KlimaCheck 0.1.0}
  - \fancyhead[R]{\small\sffamily Methods report · Draft}
  - \fancyfoot[R]{\small\thepage}
  - \setlength{\headheight}{15pt}
output:
  pdf_document:
    latex_engine: xelatex
    keep_tex: true
---

<!-- source-sha256: 25b7209b33e07f997d579e5547d859d7da7fcd3246a0b0454ad3bcb828a2d2b2 -->

**Rieke Ammoneit** · Institut für Geographiedidaktik, Universität zu Köln · [ORCID](https://orcid.org/0000-0003-1016-8336)\
**Christoph Reudenbach** · Fachbereich Geographie, Philipps-Universität Marburg · [ORCID](https://orcid.org/0000-0002-7476-3663)


## Abstract

KlimaCheck connects geographical modelling tasks with the PALM microclimate model. It combines a site package containing the required model inputs, documented interventions and weather settings into a PALM simulation. Maps, daily cycles, original model fields and exportable reports show which inputs and outputs underpin the simulation. The same local installation can support school exercises in a browser and research involving larger domains, turbulence-resolving simulations and series of cases. Reusable, editable learning and activity paths guide exploration, teaching, participation and research.

Two archived surface-mode runs were examined for OpenData-Steinmühle in Marburg. With the weather profile and grid held constant, paving was replaced with grass across 1,400 m². At around 15:00 model local time, mean surface temperature in those cells was 9.41 K lower than in the baseline, and 0.14 K lower across the full evaluation core. Mean radiant temperature and UTCI changed by 2.15 K and 0.55 K, respectively, in the intervention area. The report documents the changes to the PALM inputs, states the time and spatial references used in the analysis and presents independent checks. The values describe this pair of simulations under prescribed weather conditions.

## Author contributions

Rieke Ammoneit and Christoph Reudenbach jointly conceived and implemented the project. They directed its design and made the development decisions. Both take responsibility for the overall concept, scientific and educational design, software architecture and implementation of this version. Ammoneit led the educational design, and Reudenbach led the microclimate modelling workflow. Both selected the core literature, set the research priorities and questions for further searches, and judged which claims the sources and evidence supported. The authors are listed in alphabetical order.

## AI usage disclosure

Generative AI was used extensively, including Anthropic Claude, OpenAI Codex, Google Gemini and models accessed through GWDG's Chat AI in the Academic Cloud. The records provide a partial account of individual model versions and their contributions to particular tasks. The tools generated and revised substantial portions of the code. They also assisted with debugging, testing, supplementary literature searches, documentation, drafting this report and writing scripts for analysis and figures.

Christoph Reudenbach specified the behaviour, constraints and acceptance criteria, had models cross-check one another's proposals and findings, decided what to adopt and directed the use of AI. Cross-checks were conducted in temporary chats across different AI instances and providers. Section 5 presents the technical evidence for this report.

\tableofcontents

# 1. Purpose and educational design

## 1.1 Modelling as a core geographical practice

A question such as “Where would an additional tree reduce afternoon heat exposure?” involves several decisions. What quantity represents heat exposure? Where do people spend time? Which time of day and weather conditions are relevant? Which quantities can be read from the model? KlimaCheck makes these processes and decisions visible in the study area, where users design and edit interventions and can visualise and analyse available results almost immediately. A scenario changes the baseline on the basis of a stated rationale or as an exploration. Results are often complex. Their interpretation depends on the intervention, the weather, the model chosen and how the space is used.

The educational design builds on the framework for geographical modelling competence by [Ammoneit et al. (2019)](https://doi.org/10.1553/gw-unterricht156s19). Modelling spatial relationships involves choosing relevant features with a clear rationale, working with spatial models and assessing what can be learned from them. [Ammoneit et al. (2024)](https://doi.org/10.1080/03098265.2023.2250991) show the value of computer-based modelling in higher geography education and the difficulty of developing an understanding of processes that shape spatial patterns. KlimaCheck lowers technical barriers through a configurable web interface. Learners can develop their own question, define the spatial extent, formulate a process hypothesis and carry out the analysis. The learning effects of KlimaCheck are an open research question.

## 1.2 Guided activity paths in the software

KlimaCheck calls its reusable guided workflows **learning paths**. A path combines an introduction or question with an ordered series of steps. Every step has a title and an explanation or task. It may also include expected evidence, an image and actions on the map. A step can introduce a place, guide an observation or open a comparison of existing results. Authors can use typical examples and create and publish their own questions and tasks. A workflow and authoring tools support this process.

The templates support several uses. **Exploration** organises observations of a place. **Participation** records the context, perspectives and contributions. **Research** structures an investigation around its question, assumptions, data, procedure, findings and limits. Teachers can change, add or delete competence objectives and expected work products. In participatory processes, the same structure can collect reasoned contributions tied to places. In a research project, a path can guide an analysis and document its data and assumptions. These examples illustrate the scope of the learning-path module. The worked example here is a microclimate study at Steinmühle in Marburg.

**Create and reuse.** In the library, authors can open existing paths, start a new one, preview or copy templates with their steps and images, and import complete external paths from structured MD or QMD files. The illustrated **From hotspot to intervention** template is preselected. The guided form edits one language version at a time. The Markdown editor displays the whole path as continuous text, highlights syntax and provides buttons for bold and italic text, lists and links. Steps can be reordered. Authors can assign their own PNG and JPEG images to a step or embed them in its text. The path title is the name displayed in the library. Templates can be downloaded as Markdown files.

**Language.** The interface language and the language of the path content are independent. The language module provides editor labels, help and messages in German and English. Authors can start with one language and add the other to the same path later. Both versions share the order of steps, images and map actions. Readers see the selected language where available. Empty fields fall back to the available version. Switching the interface language preserves the open draft.

**Assign and use.** A path can be saved before a project or learner account is assigned. A profile subsequently assigns a site and, if required, a checked baseline and intervention pair. Permissions for the project, scenarios and tools apply within the path. For a results comparison, the server checks that both completed surface-mode runs are visible and compatible in grid, spatial reference, forcing and time reference. Tasks and notes remain accessible in a floating window while users work on the map. Notes can be downloaded as text and remain available on the open page until it is reloaded. Checkboxes help users track their progress. The simulation assistant configures cases in the separate simulation planning panel.

## 1.3 From a hotspot to a qualified conclusion

The illustrated higher-education path connects a satellite observation of surface temperature with a process hypothesis and a modelled scenario. It has five steps.

1. **Hotspot and question.** State the place, temperature quantity and time. Formulate a question that can be investigated spatially.
2. **Process hypothesis.** State the expected effect and mechanism, such as a change in incoming radiation from adding a tree or a change in the surface energy balance after replacing paving.
3. **An intervention.** Delineate the scenario spatially and explain which baseline features change.
4. **Finding or prediction.** For an existing run pair, record the quantity, evaluation area and time. If results are unavailable, record the expectation as a prediction.
5. **Conclusion and limits.** Relate the finding to the opening question and state which conclusion would require further simulations or measurements.

Appendix A gives the shorter Steinmühle exercise and instructions for preparing it for a class. On 2 December 2026, automated checks at editor revision `7edaf67` covered templates, import, formatting, language switching and saving. The local admin-browser check confirmed the workflow through saving the path under its own title. The project lead confirmed acceptance with an ordinary learner account in German and English on 4 December 2026. Assessing how well learners justify model assumptions and findings requires a separate educational study.

# 2. Modelling approach

## 2.1 Two simulation modes for different questions

PALM solves the physical model. KlimaCheck prepares inputs, manages runs and derives quantities for analysis from stored fields. The public installation uses PALM 25.10.1 from source revision `d0c15822`. For the model physics and spatial inputs, see [Maronga et al. (2020)](https://doi.org/10.5194/gmd-13-1335-2020) and [Heldens et al. (2020)](https://doi.org/10.5194/gmd-13-5833-2020).

**Simulation procedure**

- **Surface mode.** PALM spin-up with outputs saved during the spin-up. The simulation ends before time-dependent atmospheric integration begins.
- **Large-eddy simulation (LES).** After surface spin-up, the time-dependent flow is resolved under the specified initial and boundary conditions.

**Atmosphere**

- **Surface mode.** Air state and wind are prescribed. The spin-up uses clear-sky radiation in this configuration.
- **Large-eddy simulation (LES).** PALM-meteo produces the dynamic driver. Offline nesting provides boundary values at the sides and top. Synthetic turbulence is used for inflow.

**Suitable questions**

- **Surface mode.** Patterns of surface temperature, the radiant environment and heat exposure under shared prescribed atmospheric conditions.
- **Large-eddy simulation (LES).** Questions about local flow and coupled heat and moisture exchange where the grid, forcing and time window can be justified.

An idealised day is a controlled model configuration with prescribed temperature and humidity parameters, a location, a date and a wind profile. Prepared station time series or test reference years can also be converted into forcing for LES. A point measurement series alone provides no spatial boundary profiles. Those profiles are built under documented assumptions. The radiation option in the LES driver and the clear-sky condition during spin-up are treated separately. A practical example, such as a schoolyard comparison, should state the mode used.

## 2.2 Evaluation core, surrounding context and grid

The **evaluation core** contains the cells used to produce maps and statistics. A case can include mapped surroundings. A building outside the core can affect sunlight or flow within it. Where configured, case preparation adds a modelled buffer farther out. The mapped surroundings and buffer serve different purposes and are distinguished from the core in the analysis. A common grid for a scenario pair must accommodate differences in building heights across the variants. Quantitative comparisons require compatible core masks, cell sizes, orientation, projection and raster placement.

LES is sensitive to the selected extent, inflow treatment and domain height. A small domain with synthetic inflow represents the local configuration under study. The development of the larger-scale boundary layer remains a boundary assumption. The buffer, mapped context and averaging periods must be justified for the particular site.

## 2.3 Temperature and thermal comfort quantities

- **Surface temperature** describes the modelled surface. The stored `tsurf*_xy` field is converted from kelvin to degrees Celsius.
- **Mean radiant temperature** $T_{\mathrm{mrt}}$ describes the radiant environment acting on a person. In the archived surface-mode runs it comes from the 3D output `rtm_mrt`. KlimaCheck takes the highest valid value in each column of the stored radiation grid and preserves the mask for empty columns.
- The **Universal Thermal Climate Index (UTCI)** combines air temperature, humidity, wind at 10 m and $T_{\mathrm{mrt}}$. KlimaCheck computes it with pythermalcomfort following [Bröde et al. (2012)](https://doi.org/10.1007/s00484-011-0454-1) and [Tartarini & Schiavon (2020)](https://doi.org/10.1016/j.softx.2020.100578). In surface mode, the air state from the stored prescribed fields and wind from the forcing profile are combined with $T_{\mathrm{mrt}}$. For LES, the result reader takes air and wind first from the terrain-following mask output at 1.5 m above ground, without a mask from the 2 m and 10 m diagnostic outputs, and otherwise from the saved slices. Wind from the mask and the slices is converted to the 10 m reference height. In LES, $T_{\mathrm{mrt}}$ comes from the BIO output.

Calculating UTCI from time-averaged inputs and averaging previously calculated instantaneous UTCI values are distinct analyses. Scientific work should report the inputs, reference heights, output type and averaging window.

# 3. From site to traceable result

![Workflow from site package to result. The prepared scenario and saved case make the relationship between the mapped intervention, PALM inputs and results traceable.](figures/workflow.pdf){width=100%}

## 3.1 Site package, scenario and case

The **site package** combines the spatial reference, cell size, terrain elevations, building features, soil and vegetation classes and any locally defined materials. It distinguishes automatically derived features, manually mapped features and default assignments. Material codes refer to a catalogue or to definitions in the package. The PALM adapter translates these features into parameters for construction materials, surfaces, soils and vegetation. The stored Static Driver holds the fields used for the simulation.

A **scenario** records interventions and their order, such as a polygon with a replacement surface material, a tree or a green roof. A **case** combines the scenario with the weather, spin-up, spatial reference, grid and output profile. The case recipe distinguishes labels and notes from inputs that affect the calculation. Prepared files include the Static Driver, the namelist and the dynamic driver for LES. These allow later inspection after the project changes. Older cases may have less detailed provenance. Run reports distinguish files copied at build time, files with a confirmed hash and files associated later by date.

## 3.2 Maps, comparisons, reports and exports

A map reading combines a raster value, output time and cell position. Under **Results**, derived maps are grouped by topic, including thermal comfort, air and energy balance. Opening a group loads its maps. **Original PALM fields** are available in a separate control for the selected run. Their labels report the variable, unit, level and time reference where available. A labelled preview for a running case may show fewer fields than a completed run.

The **daily cycle** shows saved output times for a sample point or the mean over a selected area. Clicking the curve or dragging the time marker selects the nearest saved output. Releasing the marker loads the maps for that time. The daily cycle and spatial section can be opened separately. When the simulation planning panel is collapsed, the divider between Study area and Results can still be resized.

The **comparison map** checks array shape, the coordinate reference system and the affine raster transformation. It pairs the selected time with the nearest available output in model local time. The order of the two runs determines the sign of the difference. The **comparison report** uses **baseline − intervention**, pairs outputs by index and prints both model local times. Before subtraction, the report also checks array shape, the stored coordinate reference system and the affine raster transformation of the evaluation core. A missing or mismatched spatial reference prevents the comparison report from being written. The Steinmühle analysis in Section 4 checks that the stored time axes are identical before subtraction.

The **individual run report** renders German and English from a validated JSON report. Each statistic records its file and variable, time reference, valid core cells and the documented height and averaging references. A run bundle also records available inputs, material definitions, weather and outputs with their checksums. GeoTIFF supports GIS analysis of raster results. For supported cases, the model-input export provides the prepared site state as NetCDF and GeoPackage, with the original prepared files in a separate NetCDF input archive.


# 4. OpenData-Steinmühle case study

## 4.1 Site and paired experiment

The site represents Steinmühle in Marburg. Building footprints and heights come from Hessian LoD2 data supplied by HVBG. OpenStreetMap contributed suggested surface assignments, among other inputs, which were processed and supplemented in QGIS. Unmapped areas retain a default assignment. This matters when interpreting individual surfaces. In the intervention run, a rectangular paved area is replaced with grass.

**Weather.** Profile `heiss37_r180`, with temperature parameters of 21 and 37 °C, relative humidity parameters of 43 and 75%, and a southerly wind of 2 m/s at 10 m. These values describe the profile inputs.

**PALM namelist.** Byte-identical across the pair. A 24 h spin-up, `end_time = 0`, clear-sky radiation and outputs during spin-up at nominal 30-minute intervals. Soil moisture is prescribed at 0.25 m³/m³ in every soil layer.

**Computational grid.** 336 × 400 × 56 cells, with 1 m horizontal spacing. Vertical spacing starts at 1 m and stretches above 21 m. The model top is approximately 131 m according to the case log.

**Evaluation core.** 299 × 305 m, with an identical core mask and affine raster placement in EPSG:25832. Model north aligns with grid north in this example.

**Intervention.** 40 × 35 m, or 1,400 cells. The southwest corner is at 482895 m easting and 5624322 m northing.

Both runs were completed on 15 November 2026.

- **Baseline** `kc_opendata_steinmuehle_ist_ofl_3`
- **Intervention** `kc_opendata_steinmuehle_dc_entsiegelung_ofl_3`

The repeat check on 2 December 2026 using the result reader from `86f1a1a` compared 17 variables across the two complete Static Drivers. `pavement_type` and `vegetation_type` each change in 1,400 cells. `surface_fraction` changes in 2,800 values, two fractions in each of the same cells. Variable values outside the intervention area are identical. `steinmuehle-check.json` records the SHA-256 checksums of the drivers and result files. The metadata cannot identify the exact working copy used for the original case build. Reflog revisions `6878687` and `4f6321f` immediately preceding the build contain identical case-building code. Revision `86401d5` is documented for the subsequent report and archiving.

## 4.2 Time and sample selection

The time analysed is the saved output nearest to 15:00 model local time on the modelled date of 20 July 2026. Its zero-based index is 41 in both runs. The NetCDF time axis is referenced to 16:00 UTC. The stored coordinate of −10796.404 s corresponds to approximately 13:00:03 UTC, or 15:00:03 model local time. Negative times here denote outputs before the end of spin-up. The simulation date, time-axis reference and execution date are separate records.

All differences in this chapter are **baseline − intervention**. For each quantity and zone, the analysis uses the same cells with valid values in both runs. For the daily cycle, the intersection of valid intervention cells is also fixed over time. All 1,400 cells were valid in the 19 daytime outputs analysed. Both curves therefore represent the same spatial sample and the same output times.

![Surface temperature at the shared output time nearest to 15:00 model local time. The baseline and intervention maps use the same colour scale. The outline marks the intervention area. Positive differences indicate lower values in the intervention run. Geodata from HVBG Hessen and © OpenStreetMap contributors, [ODbL information](https://www.openstreetmap.org/copyright).](figures/surface-comparison.pdf){width=100%}

## 4.3 Results and interpretation

| Quantity | Valid core cells | Baseline / intervention within the intervention area (°C) | Δ Intervention area (K) | Δ Core (K) |
|:-------------------------|--------------:|:--------------------------|------------:|-----------:|
| Surface temperature | 91,195 | 46.65 / 37.24 | +9.41 | +0.14 |
| Mean radiant temperature | 81,895 | 77.84 / 75.70 | +2.15 | +0.05 |
| UTCI | 81,895 | 46.28 / 45.73 | +0.55 | +0.01 |

The intervention covers 1.54% of the core. For the 89,795 surface cells outside the rectangle, the mean surface temperature difference at the selected time is approximately 0.00010 K. This explains why the strong change within the rectangle largely disappears in the core mean. Inside the rectangle, the mean difference in radiant temperature between the baseline and intervention is 2.15 K. The central 90% of cell-wise differences range from 1.42 to 2.50 K. This spread describes spatial variation in the modelled values and does not provide a confidence interval. The smaller UTCI difference should be interpreted in the context of the shared air and wind settings.

![Daily cycle of mean surface temperature over the same 1,400 intervention cells. Each point represents a saved output. The vertical line marks the map at around 15:00.](figures/daytime-cycle.pdf){width=100%}

The mean surface temperature difference increases from 2.42 K at around 09:00 to 9.75 K at around 16:30, the largest value among the 19 outputs examined. At 18:00 it is 9.41 K. The curve describes the modelled daily cycle in the intervention area. Changes in local air temperature or the effects of wind require other evidence. Different weather, surface types or geometries would require new experiments with matched inputs.

# 5. Technical evidence and scientific limits

## 5.1 Analysis and export of the run pair

**Input comparison.** Weather files, namelists and core masks are byte-identical across the pair. The full comparison of variable values in the two Static Drivers located all changes within the intervention area.

**Surface temperature.** Direct NetCDF extraction, conversion from kelvin and reversal of row order match the result reader exactly for both runs and all 19 daytime outputs, including cells with missing values.

**Radiant temperature.** Direct extraction and reduction of `rtm_mrt` produce the same field as the result reader at the selected time for both runs.

**UTCI and GeoTIFF.** Three cells from each run were checked against the separately compiled PALM routine `calculate_utci_static`. The maximum difference was below 0.017 K. GeoTIFF values match the unrounded KlimaCheck values to within 0.000002 K. The map API returns the same values rounded to two decimal places. The check was performed on 2 December 2026 using revision `63e9ef2`.

**Browser.** The local browser test page, using the actual KlimaCheck map reader, passed the single-cell check. It displayed a UTCI of 45.57 °C for the intervention run at around 15:00, at 482914.5 m easting and 5624339.5 m northing.

The UTCI check compares calculation methods at selected, identical inputs. Predictive skill of the PALM radiation field and representativeness of the prescribed air state would require separate evidence. File hashes link the evidence to this analysis. The browser check of the map reader has a narrower scope than acceptance of the installation, server and full workflow for viewing results.

## 5.2 Further technical investigations

**Transport of prepared inputs.** In a synthetic export comparison on 18 November 2026, a 50 × 50 m grid rotated by 90° retained its geometry when read back. All 2,500 cells matched their analytical positions. After extraction, seven stored prepared files had their original SHA-256 checksums. The test used revision `dfaff8a` with additional export functions identified by file hashes in the record. It checked geometry, field values and file transport. A second synthetic test on 2 December at revision `d56b017` checked NetCDF and GeoPackage in the release copy.

**Buffer sensitivity in an early LES.** On 11 November 2026, two buffer configurations (`kc_tag_v1` and `kc_tag_v2`) were compared with the same forcing and a 100 × 100 m schoolyard core. The three buffer dimensions increased from 15/21/10 m to 30/44/15 m. Mean absolute cell-wise differences in the core stayed below the limits set in advance for this scene. The 95th percentile exceeded the limits for some quantities. This illustrates how aggregate findings can be stable while individual cells remain sensitive. The report and data were documented in `852d485`.

| Quantity | Mean absolute difference | 95th percentile | Target for the mean |
|---|---:|---:|---:|
| Potential temperature | 0.076 K | 0.256 K | 0.2 K |
| Wind speed | 0.074 m/s | 0.178 m/s | 0.1 m/s |
| Mean radiant temperature | 0.26 K | 0.64 K | 1.0 K |
| UTCI | 0.78 K | 2.06 K | 1.0 K |

Potential temperature and wind were averaged from 12:30 to 13:00 at 1.5 m. The radiation and comfort quantities are instantaneous values from the PALM BIO output at 13:00. New scenarios require their own thresholds. An early comparison of simulation modes for the same schoolyard (`kc_ofl_v1` and `kc_tag_v1`, documented on 11 November in `63f98d4`) yielded a mean core surface temperature around 13:00 that was 3.49 K higher in the LES. The forcing profile, resolved exchange and simulation phase contributed together. The finding shows sensitivity to the simulation configuration.

## 5.3 Further research

A robust LES scenario study would require a paired baseline and intervention experiment, documented replicates with different random sequences, and evaluation zones and time windows defined in advance. Comparisons with observations require matching heights, locations, time references and weather. Technical parity, numerical sensitivity and empirical model performance require distinct evidence. A separate scientific article is planned, initially as a preprint. This methods report accompanies the software release and documents the current methods and evidence.

# 6. Distribution, operation and scaling

## 6.1 Installation without access to HPC

KlimaCheck is a **self-hosted browser application**. It can be installed on a single Debian or Ubuntu computer. In `gesamt` mode, the web server, queue and PALM run on the same machine. The installer configures the Python environment and retrieves the specified PALM revision with MPI, NetCDF, FFTW and other required system libraries. PALM and its working files are stored in dedicated directories. The installation package includes the source code, a guide, small synthetic examples and a test procedure. This setup can run locally without an HPC account, central computing infrastructure or an external simulation service. It requires a suitable Linux computer and permission to install its dependencies.

A teacher or school IT team can host the application on one machine. Learners work in the browser with projects they can access. Precomputed maps and daily cycles allow an exercise to proceed while no simulation is running. A small surface-mode case can also give learners the opportunity to run the model themselves. Runtime and memory usage depend on the site, grid spacing and requested outputs. The project lead confirmed installation acceptance on a second computer on 4 December 2026.

## 6.2 What scales with research needs

**A classroom case.** A small synthetic site, authorised tools and a precomputed pair or a new surface-mode run. The schoolyard smoke test has completed on the existing single-machine setup.

**A series of cases for a dissertation or research project.** The same case recipe is available through the web interface and command line, together with a local queue, batch runs and exports to QGIS or NetCDF. Available cores and memory limit the number of cases that can start in parallel. The resource plan estimates whether a run can be admitted.

**Higher computing or memory requirements.** Run PALM on a more powerful Linux computer with an appropriate MPI decomposition. A shared data directory can connect the web and compute nodes. Case preparation and individual run submission are implemented for distributed operation. The installation guide describes the acceptance procedure. Batch operation and job cancellation are pending for distributed deployment.

A single machine can run multiple cases concurrently if the configured process limit, available physical cores and measured free memory permit it. The status shows queuing, case preparation, simulation and completion. A larger research case can be moved to another compute machine. The web application and compute node exchange job requests and results through the same structured storage. The compute node builds and runs the cases locally. User management stays on the web node. Classes and results can therefore be accessed independently of the computing workload. More grid cells, additional radiative geometry, a longer LES window and more frequent 3D outputs incur different costs. The available runs do not support a fixed estimate of speed-up or capacity.

## 6.3 Measured examples and acceptance

On 10 November 2026, the early surface-mode case `kc_hof100` used a synthetic 100 × 100 m courtyard, a 1 m grid and two MPI processes. The PALM timing file recorded 401.8 s of CPU time for initialisation and 24 h of model time. The timing report identifies PALM 25.10.1 and revision `d8928cf`. This measurement reports PALM CPU time. End-to-end wall time also includes setup, web access and export. The measurement gives an order of magnitude for this early test.

On 2 December 2026, the isolated schoolyard smoke test ran on hal2 with eight MPI processes, using `d9666a4` with the release patch applied. It stored NetCDF results and a run bundle with checksums and German and English HTML reports. Its run identifier was

`kc_klimacheck_schulhof_rauchtest_20261202115634_2035195`.

Web tests on the same day for `dfadbde` covered 317 cases. Of these, 310 passed and seven were skipped. The skips included browser and HTTP tests. The project lead confirmed installation and learner-account acceptance on 4 December 2026. The installation guide continues to document the remaining limitations of distributed operation.

# 7. Availability and citation

The software title is **KlimaCheck – Mikroklima verstehen, Räume klimaangepasst gestalten**. Zenodo DOI `10.5281/zenodo.24750415` is reserved for software version 0.1.0. The record will register the DOI on publication. `OGERHub/KlimaCheckPalm` is the intended public source repository. The final tag, public link to the example and checksum of the final package will be supplied at release.

The planned deposit includes the source snapshot, both versions of this report, selected test evidence with provenance and the synthetic schoolyard example. The analysis identifies the large original PALM outputs and site inputs by run identifiers and hashes. The project's own code is licensed under AGPL-3.0-or-later and its documentation under CC BY 4.0. Third-party content and its licensing are documented in the relevant parts.

## References

Ammoneit, R., Reudenbach, C., Turek, A., Nauß, T., & Peter, C. (2019). Geographische Modellierkompetenz – Modellierung von Raum konzeptualisieren. *GW-Unterricht*, (156), 19–29. [DOI](https://doi.org/10.1553/gw-unterricht156s19)

Ammoneit, R., Reudenbach, C., & Peter, C. (2024). Developing geographic computer modeling competencies in higher education. *Journal of Geography in Higher Education, 48*(3), 345–367. [DOI](https://doi.org/10.1080/03098265.2023.2250991)

Bröde, P., Fiala, D., Błażejczyk, K., Holmér, I., Jendritzky, G., Kampmann, B., Tinz, B., & Havenith, G. (2012). Deriving the operational procedure for the Universal Thermal Climate Index (UTCI). *International Journal of Biometeorology, 56*, 481–494. [DOI](https://doi.org/10.1007/s00484-011-0454-1)

Heldens, W., Burmeister, C., Kanani-Sühring, F., Maronga, B., Pavlik, D., Sühring, M., Zeidler, J., & Esch, T. (2020). Geospatial input data for the PALM model system 6.0: Model requirements, data sources and processing. *Geoscientific Model Development, 13*, 5833–5873. [DOI](https://doi.org/10.5194/gmd-13-5833-2020)

Maronga, B., Banzhaf, S., Burmeister, C., Esch, T., Forkel, R., Fröhlich, D., Fuka, V., Gehrke, K. F., Geletič, J., Giersch, S., Gronemeier, T., Groß, G., Heldens, W., Hellsten, A., Hoffmann, F., Inagaki, A., Kanani-Sühring, F., Ketelsen, K., … Raasch, S. (2020). Overview of the PALM model system 6.0. *Geoscientific Model Development, 13*, 1335–1372. [DOI](https://doi.org/10.5194/gmd-13-1335-2020)

Tartarini, F., & Schiavon, S. (2020). pythermalcomfort: A Python package for thermal comfort research. *SoftwareX, 12*, 100578. [DOI](https://doi.org/10.1016/j.softx.2020.100578)


# Appendix A – Teaching and setup

## A.1 Teaching with precomputed results

**Guiding question.** How does surface temperature change inside and outside an area where paving is removed? Learners first predict the result and explain their reasoning in terms of energy gains and losses at the surface. They then compare two stored runs at the same local time and record a value and its unit at one location inside the intervention and one outside it. Their work should distinguish observed inputs, model assumptions and calculated results.

**Materials and analysis.** The teacher provides the OpenData-Steinmühle map and the scenario described in Section 4. The six outputs in the teaching package span approximately 09:00 to 18:00. The shared output at around 15:00 can be checked against the map in the report. Recording the location, time, quantity and sign makes the analysis traceable. Learners should explain what they can conclude about the surface and what further observations they would need to make a claim about air temperature.

**Extension.** The higher-education path links a satellite observation to a process hypothesis. Learners using a different site from the one in the satellite image should justify the comparison as an analogy. The simulation has its own geometry, material parameters and prescribed weather. Comparing observations with a simulation requires documented conditions.

## A.2 Template, project, run pair and class

1. Under **Learning paths**, select **Start from scratch**, preview and copy a template under **Browse templates**, or open an MD or QMD file under **Import a file**. Edit the content in the **Guided form** or Markdown editor. One version in German or English is enough to save the path. Expected evidence is optional. PNG or JPEG images can be assigned to a step or embedded with alternative text in the introduction or tasks.
2. Under **Profiles → Assign learning path**, select the saved path and project. If the path compares simulations, select a suitable pair under **Baseline** and **Intervention**. The assigned runs must be completed for the same project and compatible in grid, spatial reference, forcing and time reference. The editor displays the result of the compatibility check before saving. Technical files and simulation settings remain in the case archive.
3. Save the profile. Under **Assign to a person or group**, load the existing account and assign it to the profile. The overview in this screen checks whether the selected account can see the project and runs. An account's project and scenario permissions are managed separately from the profile assignment.
4. Open a preview of the saved path. **View as selected account** helps prepare the exercise. Use an ordinary learner account for acceptance. In both languages, open the site and assigned run pair, read a value and download the learning note. A teaching path can be used without permission to run simulations.
5. The guided **Unseal an area** action requires the profile to allow both the surface tool and grass. The action appears when those requirements are met. The map and stored comparison remain available either way.

## A.3 Markdown example for import

The following is a complete English-language example. Save it as a UTF-8 file with the `.md` extension and open it under **Import a file**. The path can be saved to the library immediately. To use its comparison action, assign the Steinmühle run pair specified in A.2. A second language version uses the same step identifiers in the same order. Authors can translate the content, wording and path title.

```markdown
# EN: Steinmühle – Compare paving and grass

How does surface temperature change when paving is removed?

## beobachten: Locate the area and state an expectation

> Illustration: oberflaeche
> Actions: ansehen

Locate the intervention area. Explain where you expect a change.

### Evidence

A marked location and one sentence on the expected mechanism.

## vergleichen: Read both runs at the same time

> Actions: vergleichen

At around 15:00, choose one point inside and one outside the intervention area.
For both points, record the surface temperature in the baseline and intervention runs.

### Evidence

Point, model local time, temperature and unit for each reading.

## einordnen: State a finding and its limits

Explain where the surface cools. What data or simulations would you need to
support a claim about air temperature?

### Evidence

One sentence on the model finding and one sentence on its scope.
```

Identifiers such as `beobachten` link the language versions of a step. `### Evidence` is optional. `> Illustration:` adds a built-in illustration. `> Actions:` enables the specified map actions where allowed by the project and permissions. Uploaded images are stored in the applicable installation. When moving a path via Markdown, upload those images again on the destination installation and insert them into the path. Built-in illustrations such as `oberflaeche` are included in the source package.

# Appendix B – Installation and checks

## B.1 Single-machine setup

For a fresh Debian or Ubuntu installation, run the following from the root of the source tree.

```bash
bash install/installieren.sh --rolle gesamt --ja
bash install/pruefen.sh --rauchtest
bash web/starten.sh
```

The installer sets up a dedicated Python environment, downloads the specified PALM version, prepares the compilation environment and writes the local operating configuration. The check procedure verifies the installation and can run a small synthetic surface-mode case. It returns a run identifier after a successful run. Select this run under **Results** in the browser and identify the same output in the map and report. For an independent check, record the installer output, complete smoke test and browser workflow alongside the Git revision tested.

The teaching pair is distributed as a separate archive. Copy `Daten/projekte` from the archive into `KC_DATEN/projekte`, and the two run directories from `JOBS` into `KC_JOBS`. Before copying, run `sha256sum -c SHA256SUMS` in the extracted directory. Preserve any existing projects and run directories. The archive contains the rasters and metadata needed to locate the maps, along with a subset of the archived simulation outputs. A PALM restart requires the complete output files.

## B.2 Distributed installation

The web and compute nodes use the same shared data storage, with identical absolute paths for project, job and batch data. Install the `web` role on the web node and the `rechner` role on the other machine. Store the shared node key locally on both computers outside the shared storage. The web application writes case requests. The compute role picks up each request, builds and runs the case in local working directories, publishes its status and archives the results. In the test installation, start the compute process separately and follow a single small case through to the web map. LES acceptance also checks the dynamic driver and the PALM-meteo log. Record software versions, system packages and tested operating roles in the acceptance record.

# Appendix C – Data and reproducibility

**What a case includes.** The site records the raster, spatial reference, materials and provenance. The scenario file records the intervention. A prepared case includes its parameters, weather, core mask, Static Driver and PALM namelist. LES also requires the dynamic driver. Files in `OUTPUT` contain the saved model values. The model simulation and raster subtraction are separate steps to check.

**How to reproduce the figures.** Read both archived cases. Compare core masks and time axes. Convert surface temperature from kelvin and orient the array with model north at the top. Reduce `rtm_mrt` to valid column values. For each quantity, use only the intersection of valid cells. Subtract the intervention from the baseline cell by cell, then summarise the intervention area and core separately. The saved daily cycle uses the same sample masks across its time series. Check selected UTCI values against the PALM reference and the values read back from GeoTIFF.

**Evidence supplied.** The JSON record identifies the runs, SHA-256 checksums, time basis, cell counts and statistics. The CSV file contains the daily-cycle values. The GeoTIFFs and local browser test page document selected output values. In the teaching package, `AUSWAHL.json` records the times and variables taken from the originals and the checksums of the extracted outputs. Repeating the full analysis requires the complete original archives. The code, documentation and site sources retain their respective licence notices.

## C.1 Run the output audit

The R4 spot check uses the archived jobs, the corresponding site data and PALM source version 25.10.1. Run the command from the source directory with the KlimaCheck Python environment active. `gfortran` compiles the reference UTCI routine. Specify a dedicated output directory with `--output`.

```bash
python3 docs/methodenbericht/scripts/pruefe_r4.py \
  --jobs /path/to/archived/JOBS \
  --daten /path/to/KC_DATEN \
  --palm-src /path/to/PALM \
  --output /path/to/new/r4-output
```

The audit directory contains `r4-steinmuehle.json`, the GeoTIFFs and `browser-pruefung.html`. Open the HTML file locally to see the checked time, position and UTCI reading at a fixed cell. The teaching archive in Appendix B supplies a subset of the outputs for the exercise. The full analysis in Section 4 uses the complete source archives.

\newpage

# Appendix D – User support

Select **Help** in the header to open the web help, which includes a quick guide, a user manual and explanations of the controls. The **i** buttons beside maps and settings explain the displayed quantity or the effect of a setting where you are working. The language selector switches the interface and help between German and English.

## D.1 Help while working

- **Find an activity.** Open your assigned **Learning path** in **Study area**, below the site and scenario selectors. If it is missing, ask your teacher or project coordinator to check which account you are using. Appendix A covers setup for teachers.
- **A control is missing or disabled.** First check the selected project and scenario. Changes require an editable scenario. Ask your project coordinator to check your access to an assigned project. **Advanced** displays additional controls. Editing permissions still follow the account settings.
- **A map is empty or shows “no value”.** Check the selected run, time and quantity. A running simulation may provide fewer fields in its preview. “No value” means the current view has no valid value for that cell. Section 3.2 explains the results views and their time reference.
- **Interpret a message when saving or running a simulation.** Read the message at the bottom of the page. When asking for help, include the project, scenario, run identifier if available, and the message text. Users with diagnostic access can inspect the run under **Plan simulation → Logs**. Appendices B and C cover installation and checks.

<a id="for-the-first-release"></a>

# Release checklist

- [x] **R1 — Authorship.** Contributions and alphabetical author order confirmed.
- [ ] **R2 — Public links.** Link the source snapshot, specifications and published example.
- [x] **R3 — Archived run provenance.** Run identifiers, checksums and the limits of reconstructing the original build are documented.
- [x] **R4 — Output audit.** NetCDF extraction, the UTCI reference, GeoTIFF and browser cell readings were checked.
- [x] **R5 — Installation acceptance.** Confirmed complete by the project lead on 4 December 2026.
- [ ] **R6 — Citation.** The version DOI is reserved. Tag the final source, complete the citation metadata and publish the record.
- [ ] **R7 — Archive.** Assemble both final PDFs, source, example, evidence and associated licence notices in the accepted release package.
- [x] **R8 — Learner-account acceptance.** Confirmed complete by the project lead on 4 December 2026.

## Further research questions

- **F1 · LES repeatability.** Design and analyse a paired study with replicates to assess variability from turbulence.
- **F2 · Empirical model performance.** Compare observations and model results with matching heights and time references.
- **F3 · Educational outcomes.** Evaluate learners' work or learning processes against criteria defined in advance. Technical acceptance of a learning path provides a separate form of evidence.
