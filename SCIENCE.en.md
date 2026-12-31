# SCIENCE – physical basis and permissible approximations

[Deutsch](SCIENCE.md) · [English documentation](README.md#english)

This normative summary states what is calculated, which approximations apply and
where they are justified. For details and sources, see the [diurnal LES method](docs/palm/methode-les-tagesgang.en.md),
[forcing pathways, requirements and adapters (German)](docs/palm/antrieb-wege.md),
[greening](docs/palm/begruenung.en.md) and [analysis (German)](docs/auswertung-konzept.md).
Decisions are recorded in [DECISIONS.md (German)](DECISIONS.md).

## Principles

- **PALM solves flow, energy balance and radiation.** KlimaCheck adds its own
  calculations for weather forcing, initialisation, vegetation representation
  and analysis. These include temperature and humidity with a consistent
  pressure reference, the annual soil temperature wave, HOSTRADA radiation,
  canopy representation, UTCI and sunshine hours. [Calculations and evidence](docs/palm/eigene-physik.en.md) · [Weather data interface](docs/meteo-schnittstelle.en.md).
- **New LES cases receive six corrections to PALM.** They cover
  three boundary treatments, vectorisation, the synthetic turbulence generator
  filter and the 2 m humidity diagnostic. Descriptions, PALM source locations
  and verification records accompany the [GPL patch](docs/palm/palm-source-corrections.en.md).
- **Weather forcing, initialisation and analysis geometry are separate.**
- **Comparisons require matching grids and compatible output times.** The
  common h_max determines the starting point for the domain height. The
  analysis checks the actual raster reference and pairs local output times.
  The forcing and calculation profile must also match to interpret differences
  as intervention effects. [Comparison report (German)](docs/auswertung-konzept.md#2-lauf--und-vergleichsbericht).
- **The physical complexity follows the research question.** Every approximation
  is named and each model adjustment is visible for the case (`palm_anpassungen`
  in the build record, log, report and interface).

<a id="zwei-rechenarten"></a>

## Simulation modes

| | Diurnal LES (main workflow) | Surface mode (fast) |
| --- | --- | --- |
| Calculation | Building-resolving LES with offline nesting, Dirichlet conditions at the sides and top, synthetic inlet turbulence, and mixed-layer forcing from diurnal temperature and humidity profiles. [ADR 0003 (German)](docs/adr/0003-les-tagesgang-offline-nesting.md) | PALM spin-up with prognostic surface and radiation processes and prescribed air and wind. Flow is not solved. |
| Interpretation | Model values within the method's scope. Agreement with local observations needs separate evidence. | Conditional model estimates of surfaces, T_mrt and derived UTCI under prescribed air and wind. Spatial differences arise almost entirely from T_mrt and surface temperature. |
| Near-surface diagnostics (`ta_2m`, `theta_2m`, `qv_2m`, `wspeed_10m`) | PALM diagnostics, where available. The [restriction for layer spacings other than 1 m](docs/palm/eigene-physik.en.md#6-analysis) applies to the interpolation branch of `qv_2m`. | Initial profile values, hidden in the interface. |
| Observed radiation | Used. | PALM uses clear-sky radiation during spin-up with `external` configured (accepted in DECISIONS, 13 November 2026). |

The experimental **RANS mode** uses `TKE-l`, periodic lateral boundaries and
a logarithmic initial wind profile. A 15-minute airflow simulation follows
the surface spin-up by default. The case builder writes the profiles into
the PALM namelist. [RANS workflow](docs/palm/experten-referenzfaelle.en.md#experimental-rans-workflow) · [Case recipe (German)](spec/fallrezept.md).

An absolute numerical model value requires evidence before it can be used as
a prediction for a particular measurement situation. Interpretation in
surface mode must state the prescribed weather, clear-sky radiation and
fixed soil moisture. Taking the difference between variants provides no
empirical evidence on its own. This clarification leaves the computation
and model assumptions as documented.

## Permissible approximations

| Approximation | Effect | Evidence |
| --- | --- | --- |
| Opaque shade roof as an elevated PALM body (type 7); underside rounded up to the vertical grid, numerical body one grid layer thick | Air and ground below remain; grid thickness is not physical material thickness and does not demonstrate thermal accuracy for thin fabric. | DECISIONS 31 December 2026, [shade roof](docs/palm/schattendach.en.md) |
| Diurnal forcing from minimum and maximum temperature and relative humidity, fixed wind at 10 m and clear sky. | An ideal radiation day without advection. | [Method 4](docs/palm/methode-les-tagesgang.en.md#4-forcing) |
| Measured forcing for Liebig uses the Steinmühle school station, supplemented by DWD radiation and pressure. DWD 01639 is the separate radiation source, not the school station. | Spatial transfer and combined sources are approximations recorded in the forcing recipe. | [Method 4.5](docs/palm/methode-les-tagesgang.en.md#45-measured-forcing-time-series), [own measurements (German)](docs/palm/antrieb-wege.md#43-eigene-messung) |
| Default initial soil moisture is 0.25 m³/m³ in each LSM layer (eight layers totalling 2.93 m). Users can enter layer-specific values, including values derived from measurements. The forest standard case requires an entered profile. | Moisture is fixed during spin-up. In subsequent LES or RANS, PALM evolves soil moisture if the selected land-surface model provides for this. | [Case recipe (German)](spec/fallrezept.md#palm-parameter-für-forschungsläufe), `standardfaelle.FAELLE` |
| Natural surface roughness limited to 0.5 · z_mo (PALM `allow_roughness_limitation`). | Tall vegetation is represented by canopy LAD rather than z0. | [Method 9, LSM0048](docs/palm/methode-les-tagesgang.en.md#9-warnings-in-the-first-run-and-their-treatment) |
| A green roof on a highly conductive roof such as steel uses the most common suitable roof construction in the case domain, giving precedence to insulated profiles. | Avoids unstable greening-to-roof coupling in PALM (SIGFPE). | [Method 9](docs/palm/methode-les-tagesgang.en.md#9-warnings-in-the-first-run-and-their-treatment) |
| Hedges with custom LAD occupy full layers whose centres are within the height, with at least one layer. LAD is multiplied by entered height divided by modelled height. | Preserves leaf area index and rounds the height to the layer grid (creu, 28 December 2026). | DECISIONS 28 December 2026 (B7) |
| For heat conduction during soil initialisation, KlimaCheck averages the eight initial moisture values after capping them at the saturation of the most common soil class in the static driver, including buffer cells. | The namelist and PALM-meteo inputs contain the entered values. PALM limits moisture to the applicable saturation separately for each vegetation or pavement cell and layer during initialisation. | [Heat conduction for soil initialisation](docs/palm/eigene-physik.en.md#heat-conduction-for-soil-initialisation), DECISIONS 28 December 2026 (B10), PALM LSM0045 |
| With extensive roofs combined with intensive roofs or façade greening, PALM takes the greening soil values from the first building face per process. With only extensive roofs and no façade greening, all building cells use the extensive type. | PALM limitation noted during build and in the run report. | DECISIONS 28 December 2026 (B3), `urban_surface_mod.f90` 2104–2173 |
| For façade greening, PALM uses the leaf area index of the greening type assigned to the building column. The intensive type gives LAI 4 and 0.80 m substrate. The extensive type gives LAI 2 and 0.20 m. | The substrate's hydraulic values are shared per process in PALM. In the absence of explicit settings, the first building face determines them. | [Surfaces and materials](docs/palm/eigene-physik.en.md#3-surfaces-and-materials), DECISIONS 28 December 2026 (B3, B8) |
| For a trunk diameter no larger than the horizontal cell size, palm_csd sets BAD = π r² in the trunk cell without normalising by cell size or frontal area. For a 0.6 m trunk in a 1 m cell this gives 0.28 instead of 0.60 m²/m³. Thicker trunks use a separate distribution branch. | Known approximation retained. | creu, 28 December 2026 (B9), `palm_csd/vegetation.py` 1015–1030 |
| A grass buffer surrounds the study area. New surface-mode cases use a narrow buffer. Existing surroundings and grass total at least 10 m on each side. The outer grass strip is at least 2 m and two cells wide. | Separates the analysis area from the model boundary. LES and RANS use other buffer rules, as recorded during build. | `domain.rand_oberflaeche`, [Method 6.3](docs/palm/methode-les-tagesgang.en.md#63-buffer) |
| KlimaCheck (`klimacheck_core.komfort`) calculates UTCI from PALM fields in both modes at the height of the source used at the selected time (B18, creu, 29 December 2026). The order is terrain-following mask at (level − ½) · dz above ground, 2 m and 10 m diagnostics, then the xy plane closest to 1.5 m. The plane is at 1.5 m only for 1 m layers. PALM-BIO values are available for comparison. Perceived Temperature uses PT rather than PET. | One formula for the two simulation modes. | `web/klimacheck_web/ergebnisse.py`, [analysis (German)](docs/auswertung-konzept.md) |
| A soil profile made from a single material with complete hydraulic values and no custom layers uses a uniform column over all eight PALM soil layers. `soil_type` remains mandatory (PALM DRV0023). The layer values override its hydraulic values. | The same uniform-column assumption as for PALM soil types, with no depth structure for the material. Approved by the project lead on 13 December 2026. | DECISIONS 13 December 2026, `core/klimacheck_core/materialprofile.py` (`paketdefinition`) |

## Prohibited interpretations and practices

- Presenting conditional model values as validated real heat exposure without
  evidence of agreement, or claiming the surface mode predicts local 2 m air
  temperature.
- Interpreting differences between cases with different grids, forcing or
  calculation profiles as intervention effects. The interface displays a
  warning under **Compare simulations**.
- Describing a successful parity or energy test as validation.
- Applying model adjustments silently. The build record and report list each
  adjustment.
