---
title: "KlimaCheck 0.2.0"
subtitle: "Methods and workflows for the 14 December 2026 release"
lang: en-GB
documentclass: article
papersize: a4
fontsize: 11pt
geometry: "margin=23mm,top=21mm,bottom=22mm"
mainfont: "DejaVu Serif"
sansfont: "DejaVu Sans"
monofont: "DejaVu Sans Mono"
colorlinks: true
linkcolor: teal
urlcolor: teal
header-includes:
  - \usepackage{fancyhdr}
  - \pagestyle{fancy}
  - \fancyhf{}
  - \fancyhead[L]{\small\sffamily KlimaCheck 0.2.0}
  - \fancyhead[R]{\small\sffamily Methods and workflows}
  - \fancyfoot[R]{\small\thepage}
  - \setlength{\headheight}{15pt}
  - \setlength{\emergencystretch}{2em}
---

<!-- source-sha256: 6c05e51cebbdb3d4cd8f06115ce9661f79b9cabc524753464330a31337edf50e -->

This report summarises the published 0.2.0 release. It draws on the release
documentation in public commit `cf19aa0`, its specifications and the dated
records of the checks performed.

## From site mapping to a scenario

1. **Map the site.** The import for Hesse and North Rhine-Westphalia
   combines buildings, terrain and other geospatial data. Official aerial
   imagery supports mapping. Terrain and surface heights can come from
   DGM1 and DOM1. Where DOM1 is available, the difference between surface
   and terrain heights within a drawn crown circle can help estimate a
   tree's height. The import record identifies the sources and retrieval
   status.
2. **Define the baseline and intervention.** Site mapping establishes the
   baseline. A scenario can replace a surface or add a tree. The material
   editor keeps a working version of custom definitions. An assignment
   binds the selected definition to the scenario. The case build freezes
   the material state used in the run.
3. **Prepare two cases.** To assess an intervention, use the same weather
   forcing, evaluation window and evaluation grid for both cases. The
   recipe records the inputs, simulation mode and requested output for
   each case. The results belong to the scenario version used for that case.

## Teaching and responsibilities

Administrators issue accounts, maintain roles and assign access to projects.
Access model 3 defines project leads, members and project sharing. Role,
project membership and any account-level overrides determine which tools
are available. Course leads maintain their assigned courses and prepare
learning activities and pairs of completed simulations.

The **Tracing the microclimate** learning activity documented for 0.2.0
connects a question, sensor records, a case recipe, a comparison and an
explanation. A synthetic series at two open model cells demonstrates how
to work with timestamps, measurement height and model values. The same
workflow can be used to examine field observations. Imported observations
are used for comparison. Weather forcing is selected separately.

\newpage

## What the simulation calculates

**KlimaCheck prepares the PALM inputs.** The case build translates the
site and scenario into the static driver, including terrain, buildings,
surfaces, soil and vegetation. It derives time-varying vertical profiles
from an idealised daily cycle or the selected weather series. In 0.2.0
the case build sets mixed-layer potential temperature equal to air
temperature in kelvin. Temperature, relative humidity and pressure
determine the water vapour mixing ratio. Wind follows a logarithmic
profile. Measurements near the ground supply reference values for the
constructed profiles.

**PALM 25.10.1 runs the selected simulation mode.** The surface mode
examines surfaces and radiation with prescribed background air. Large-eddy
simulation (LES) resolves airflow. For the LES daily cycle, PALM-meteo
provides the dynamic driver for offline nesting. The release sources
document PALM-meteo changes for time interpolation, vertical grid
stretching and placement of leaf area density on the model grid.
An LES can run in segments and resume from a restart point.

**Evaluation records the area, time and direction of comparison.**
Sunshine duration is derived from direct radiation in PALM output.
Cross-sections use the saved volume fields and their coordinate axes.
The 0.2.0 comparison report checks the stored core grid and computes
**base run minus scenario run**. Positive temperature differences mean
lower values in the scenario. The report pairs records by output index
and shows both local model times. Check that the local times and other
simulation conditions match before attributing a difference to the
intervention.

## Example teaching question for a synthetic site

A group investigates how added shade might affect a fictional schoolyard.
It first writes a hypothesis for a sunny place and for an already shaded
place. It compares the baseline and a scenario with an added tree using
the same weather, locations and local model time. It records a variable
such as mean radiant temperature, its unit and the case IDs. A surface
simulation allows the group to examine the modelled radiation effect.
Assessing a change in ventilation requires a suitable airflow simulation.
The example describes a teaching workflow with no newly collected
observations or newly computed results.

\newpage

## Reproducibility and scope of the evidence

To rerun a case, retain the site package, scenario version, weather data and
saved recipe. The build record and run report document the derived inputs,
software versions and case conditions. A rerun requires a matching PALM and
PALM-meteo environment, including the adjustments documented for the case.

| Artefact | Purpose |
|---|---|
| Site package | Georeferenced baseline with raster data, material definitions and provenance. |
| Case recipe and build record | Selected inputs, time reference, simulation mode and outputs, plus quantities derived during the build. |
| Exported domain state | Model after interventions and before the outer PALM buffer. Stored as NetCDF and exportable as a GeoPackage for QGIS. |
| NetCDF input archive | Prepared inputs, frozen case records and a manifest of file checksums. LES requires its completed dynamic driver. |
| Reports and results | Analysis of the stored run. The geometry, model time and variable units are independent of language and user role. |

The synthetic export comparison on **18 November 2026** used a 50-by-50
metre grid rotated by 90 degrees, with one-metre spacing. The test report
records that all 2,500 cell geometries matched their analytical positions.
The checksums of seven prepared input files matched after export.
This establishes input transport for that test case. Assessment of
microclimate simulation accuracy requires suitable observations and
comparable boundary conditions.

The 14 December 2026 handover records browser acceptance of access
model 3 on the test instance. This acceptance covers access management.
The present report summarises the existing evidence. The technical tests
retain their original dates and source revisions.

### Sources for the release

- [Release notes](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/release-0.2.0.md) · [Changelog](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/CHANGELOG.md) · [Project status](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/STATE.md)
- [LES method and PALM-meteo changes](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge)
- [Temperature, humidity and wind profiles in the source](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/core/klimacheck_core/antrieb.py#L89)
- [Course preparation](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/web/de/unterrichtsprofile.md#unterricht-vorbereiten)
- [Model input export](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/spec/modellexport.md) · [Comparison report](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/spec/vergleichsbericht.md) · [Technical export comparison](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/referenz-exportpruefung.md)
- [Zenodo releases, shared concept DOI](https://doi.org/10.5281/zenodo.24750414)
