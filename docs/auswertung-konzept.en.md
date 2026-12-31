<!-- source-sha256: e9a5c380ed5e1f39ebfeb15a1cc8a97c1583c7abbb6f43260b0083f20dadbee8 -->

# Analysis: shared tools

German source: [Auswertung: gemeinsame Werkzeuge](auswertung-konzept.md).

The starting point was the draft of 15 November 2026. Scenario packages and run and comparison reports are present in the code. Discussed with the project leader on 15 November 2026. Two projects
use these tools with **different aims** and are managed separately:

- Paper: analyses for the software metapaper (internal archive): shows that KlimaCheck performs its own
  steps correctly and makes them traceable. No research claim about models or measures.
- [Study A: Which model is sufficient when?](studien.md#2-studie-a-steinmühle-jugend-forscht--wann-reicht-welches-modell)
  (Jugend forscht): a research question about model levels, data levels, weather situations and scales.

This document covers only what both need.

## 1. Scenario package for each case

The reference is the bound scenario and the Static Driver built from it.
The case builder creates a GIS package from the scenario and stores its
checksum in the package manifest. The NetCDF input archive is also
available for the complete prepared model inputs.
[Scenario package in the code](../core/klimacheck_core/szenario_paket.py) ·
[Model input export](../spec/modellexport.en.md).

**Implemented (0.9.25):** `core/klimacheck_core/szenario_paket.py`, called by `fall_bauen.py` for every case
with a site package and scenario; directory `<job>/<fall>_szenario_paket/` with `massnahmen.gpkg` (layers
`massnahmen`, `massnahmen_punkte`, `baeume`, `pflanzen`, `untersuchungsgebiet`), `zustand.tif`,
`unterschied.tif` (scenario − baseline, band `geaendert`) and `paket.json` (SHA-256 of the scenario and all files,
code revision). The Static Driver is located alongside it in `INPUT/` and is listed with its checksum in the run report. A writing error
does not abort the case; it is recorded as `szenario_paket.fehler` in `<fall>_fall.json`. Not yet implemented: zones
(Section 3); for now, the study area is the core without the surrounding ring.

No return path to QGIS (decision of 15 November 2026): QGIS supplies raw inputs or the site package; what
happened there is recorded in its provenance (`rezept.json`, `export_bericht.json`, `eingaben.sha256`).

## 2. Run and comparison report

The individual report combines the case profile, inputs, provenance and
checksums with model adaptations and metrics. HTML and JSON describe
the same case. The stored details about the PALM version, namelist,
input files and output basis follow the report contract.
[Individual report](../spec/run-report.en.md) · [Run report in the code](../web/klimacheck_web/bericht.py).

The comparison report calculates **baseline run − scenario run**. It checks the
stored core grid and pairs mutually nearest local
output times within the comparison tolerance. Results without a time partner
are displayed and do not enter difference metrics. Each comparison
has a report in German and English HTML, JSON and a checksum.
Maps, diurnal cycles and QGIS export have separate output paths.
[Comparison contract](../spec/vergleichsbericht.en.md) · [Reproduction packages](ablage.en.md#packages-for-analysis-and-reproduction).

### Wind and heat stress

The results map and individual report use the same field reader for
wind, potential temperature and the UTCI calculated by KlimaCheck.
The wind map from terrain-following mask output uses the magnitude
of the wind vector interpolated from its components. From the fixed
xy plane, the wind map shows the horizontal magnitude from u and v. For
averaged components, these are magnitudes of the mean vector. The
UTCI calculation in the fixed plane interpolates the components to
the cell centre and includes w when its output is available.

For UTCI, wind from components is converted from its output height to the
10 m reference level. If the required
2 m and 10 m diagnostics are available for UTCI and the mask does not apply at the output time,
the reader uses their air temperature, mixing ratio and
10 m wind. Surface mode uses the 10 m wind from the case profile.
KlimaCheck limits wind for the UTCI polynomial to 0.5–17 m/s.

The PALM-BIO fields for UTCI and perceived temperature (PT) are separate
outputs. PALM 25.10.1 uses a sum of
component magnitudes for these and converts potential temperature back to air temperature
without the case pressure. The results view marks
the affected PALM-BIO fields. Mean radiant temperature from
PALM is an input to KlimaCheck's UTCI.
[Equations and sources](palm/eigene-physik.en.md#6-analysis)
· [Individual report](../spec/run-report.en.md#data-contract).

The zones and additional metrics in the following
sections come from the study draft. They are to be read as a technical
plan.

## 3. Zones

Areas (occupied area, bench, measure area, inner courtyard, schoolyard) as a GeoPackage in the project, editable in
QGIS and in the interface. Measure areas are not digitised: they are in the frozen scenario
of each case and come through the scenario package; the schoolyard comes from the site package. Only
use areas such as a bench or inner courtyard are digitised.

These always involve decisions, including the study area itself (project leader, 15 November 2026); they
are therefore documented with author and date. First marking for Steinmühle (open data):
scenario `core` of 15 November 2026 in `projekte/opendata_steinmuehle/varianten/core.json`, only as a marking,
not for calculation: measure area roughly in Tartan, approximately x 482852–482963, y 5624292–5624407 (EPSG:25832, about
110 × 115 m); inner area in sand, x 482889.6–482942.1, y 5624315.8–5624358.7 (about 52 × 43 m). To be
transferred to the GeoPackage when the zones are created. Descriptive statistics per zone and output time: mean, percentiles,
area fraction per UTCI class ([Bröde et al., 2012](literatur/literatur.md#broede2012)).

**Open:** a principal metric across area and time (for example area × hours above UTCI 32 °C) only if it is
supported by the literature; otherwise it is explicitly called a “descriptive sum”. It, too, must be derivable from the
outputs for the scientific branch.

**Open, relation to individuals (project leader's note, 15 November 2026):** UTCI describes a fixed reference person. It does not
represent other metabolic rates or person types, including vulnerable groups (children, older people). The
scientific branch needs an index with person parameters (PET, mPET) or a justified
transfer; literature research first. So far, KlimaCheck calculates UTCI and displays PALM's PT; PET is not
output (external review E8).

## 4. Levels of analysis

| Level | Question | Tool |
| --- | --- | --- |
| Comparability | Can A − B be interpreted? | Same grid, forcing, window, mode; model adaptations disclosed; noise threshold from a pair of identical LES with different random sequences |
| Macro | How much, where at the larger scale? | Zone statistics, distributions, UTCI classes |
| Process | Why? | UTCI decomposition: in A, replace one input variable at a time (air, T_mrt, wind, humidity) by that from B; energy balance per zone; interaction from a 2×2 design (combined − a − b + existing state) |
| Micro | How strong, how far? | Difference against distance from the measure area (rings) and by direction; reach = distance beyond which the difference falls below the noise threshold |

The map comparison calculates A − B for the selection in the interface.
The separate comparison report uses the roles baseline run − scenario run.
In both cases, the core grid and output times determine the pairing.
The noise threshold belongs to the study concept.
[Map API and comparison report](../spec/vergleichsbericht.en.md).

## 5. Project step: meteorological situation (`wind`)

Before a project's standard cases. Guiding principle (project leader, 15 November 2026): **Never analyse wind without temperature and
humidity.** Every model configuration needs this combination, and together with
cloud cover it represents the available radiation.

**Subject:** the joint distribution of temperature, humidity (dew point; more precise than relative humidity,
but interpretable only together with temperature) and wind speed, plus radiation. Momentum is decisive,
meaning the range from 0 to a few m/s, rather than the direction in degrees; direction only for the windier
hot hours.

**Source:** in principle ERA5-Land at the site's grid point (consistent for every location, long series;
retrieval with one's own Copernicus account). Nearby DWD stations as a local cross-check; for Marburg, Cölbe and Gießen
on the same valley axis. Hourly, fixed period, with provenance.

**Thresholds:**

- *Weak wind:* everything below what RANS models calculate stably in practice (project leader: default usually
  around 2 m/s; the lower it is, the less stable). Evidence available so far: in its technical FAQ, ENVI-met explicitly advises checking
  whether the wind is too weak (below 0.8 m/s) or too strong (above 5 m/s) when
  runs crash ([ENVI-met Learning Support](literatur/literatur.md#envimet_support)). ENVI-met 5.x always starts with 2 m/s as
  its default; according to the project leader's experience, for stability reasons. Evidence: screenshot of a newly created
  simulation in ENVI-Guide (“Basic Meteorology”: “Constant wind speed in 10 m height at inflow border (m/s)” 2.00,
  direction 90°, roughness 0.1 m), taken by the project leader on 15 November 2026
  (Basic Meteorology screenshot; version ENVI-guide 5.9.0,
  About window; all defaults in the transcription `envimet_guide_5.9.0_vorgaben.md`; images and transcription locally under `<KC_DATEN>/gemeinsam/envimet/belege/`, not versioned). Details from versions 3 and 4 are not comparable,
  because the model changed substantially in 5.x. The public help page on simulation settings
  (dated 23 September 2025) does not give default values. Still open: the manuals for MUKLIMO_3, MITRAS, FITNAH. In principle LES calculates
  down to 0 m/s ([Forcing, 4.9](palm/antrieb-wege.md#49-schwachwind-und-windstille)).
- *Lower limit of the index:* UTCI is undefined below 0.5 m/s wind at 10 m (ENVI-met BIO-met, ibid.); KlimaCheck
  limits the 10 m wind for UTCI to 0.5–17 m/s, as PALM does ([Assessment of the external review](external-review-bewertung.md)).
  Actual calm therefore always becomes 0.5 m/s in UTCI; for heat stress in calm conditions, this is a limit of the
  index, not of the model.
- *Humid and stressful:* not as a single humidity value, but through human heat stress curves. The
  families of UTCI, PET and mPET functions show how humidity contributes to stress in combination with wind and temperature.
  Which ranges actually occur under which conditions must be established from real and modelled datasets.
  Literature research first; the concept can be built beforehand.
- This analysis is a prerequisite for the simple mode: it calculates only situations justified by the analysis.

**Statistics:** hot hours are not independent (few episodes per weather situation): estimate uncertainty over episodes,
not hours.

**Result:** the project's standard situations, a weak-wind hot situation as the main case and a situation with the
most frequent inflow during heat as a cross-check, each with temperature and humidity.

**Later:** the DWD's objective weather classification. Preliminary analysis by the project leader (wind roses for all
hours, without a heat condition): repository `gisma/LV-19-d19-006-25-R`,
`src/S2_features/02-3_processing_burgwald-dwd-windfield.R`.

## 6. Who needs what, when

| Tool | Paper | Study A | Requires runs |
| --- | --- | --- | --- |
| Scenario package | Yes (reuse, archive) | Yes | No |
| Report | Yes (quality control, reuse) | Yes | One completed case |
| Zones | Schoolyard and measure areas | Bench, inner courtyard, schoolyard | No |
| Macro | Yes | Yes | Yes |
| Process | Demonstration using one case | Central | LES and noise threshold |
| Micro | Demonstration using one case | Central | LES and noise threshold |
| Meteorological situation (`wind`) | No (demo case idealised, state as a limitation) | Yes, determines the situations | No |

Implementation sequence (proposal): scenario package, report, zones, meteorological situation; process and micro as soon as the
first LES and the noise threshold are available.
