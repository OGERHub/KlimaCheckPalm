# Method: diurnal large-eddy simulation of a schoolyard with PALM

[Deutsch](methode-les-tagesgang.md)

See the section on the current defaults below for newly prepared recipe
cases. By default LES and RANS begin at local midnight and run until sunset
rounded up to the hour. Temperature and humidity use the recorded case
pressure, and measured wind uses its reference height. Output averaging
and process count follow the case configuration. The original experimental
cases and results are individually dated.
[KlimaCheck calculations](eigene-physik.en.md) · [Weather data interface](../meteo-schnittstelle.en.md) · [PALM corrections](palm-source-corrections.en.md).

Status as of 11 November 2026, supplemented through 14 November 2026
(measured forcing 4.5, terrain 6.2, output and georeferencing 7, patch 8).
This description summarises the method derived from PALM documentation, the
PALM source and the literature on 11 November 2026 and agreed with the
project lead. The [working log (German)](sparsamer-aufbau-100m.md) records
the intermediate steps, unsuccessful approaches and checks.
[ADR 0003 (German)](../adr/0003-les-tagesgang-offline-nesting.md) records the decision.

PALM references use PALM 25.10.1 commit `d0c15822`, with paths relative to
`packages/palm/model/`. Project decisions are identified as such. Sources
or code locations accompany the other statements.
[PALM source and documentation](../literatur/literatur.md#palm_src_docs_25_10)

## 1. Research question and scope

- **Aim.** A schoolyard under weak inflow on a hot, cloudless radiation day.
  The quantities of interest are the effects of interventions such as trees
  and shade sails, and plausible absolute values of air temperature, wind,
  T_mrt and UTCI at occupancy height.
- **Window.** The early experiments targeted occupancy between 08:00 and
  18:00. Current recipe cases follow the documented S0 configuration. LES
  defaults to starting at local midnight, with 24 hours of surface spin-up
  beforehand. The solar window determines the end.
- **Model.** PALM with USM/BSM, LSM, RTM, PCM and BIO. This document covers
  LES. RANS was rejected in the original method selection and is now
  offered as a separate mode.
- **Experimental setup.** The frozen courtyard geometry and process count
  in early run reports belong to those experiments. New cases use the
  bound site package, mode and process count in their own recipe.
  [PALM precedence (German)](../adr/0002-palm-vorrang.md) · [Case recipe (German)](../../spec/fallrezept.md).

## 2. Decisions at a glance

| Subject | Decision | Brief rationale | Section |
| --- | --- | --- | --- |
| Lateral boundaries | Offline nesting via the dynamic driver, Dirichlet at all four sides and the top. | A cyclic 100 m domain represents an infinite schoolyard that draws in its own waste heat. Fixed inflow produces no diurnal cycle. | 3 |
| Forcing | Idealised diurnal cycle, T and RH linear between adjustable extremes, constant wind at 10 m and clear sky. | Simplest recognised form, adjustable for scenarios. | 4 |
| Vertical profile | Mixed layer over fixed morning profile, z_i from the parcel method. | Radiation day without advection, consistent with Θ(t). | 4.3 |
| Boundary turbulence | Synthetic turbulence generator (STG) with default settings. | Required for offline nesting. | 5 |
| Domain height | Default at least 7.5 · h_max plus relief, also taking account of minimum height and stretching start. | LES guidance for building-resolving flow. | 6.1 |
| Vertical grid | Default base spacing 1 m. Stretching starts at the greater of 20 m and h_max + relief + 5 m, rounded up to a multiple of the base spacing. Stretch by 8% above this, up to 4 m. | Fine in the roughness sublayer, economical above. | 6.2 |
| Height anchor | A common project anchor can align the minimum heights of cases. The builder also considers the highest top edge of the selected scene. | The analysis checks the actual grids before comparing. | 6.2 |
| Buffer | Grass buffer based on the wind or equal-width; the case records widths and FFT adjustment. The early staged experiments are dated below. | Distance from the boundary and development of inflow turbulence; sensitivity depends on the case. | 6.3 |
| Grid point counts | Case-specific decomposition and FFT adjustment. | Process count by case, choice of FFT adjustment for LES. | 6.4 |

## 3. Lateral boundaries and the rationale for offline nesting

1. **Cyclic boundaries** are the only option without an inlet fetch on 100 m.
   The PALM documentation puts the fetch for turbulent recycling under weak
   winds at about 1000 m ([Gronemeier et al. 2017](../literatur/literatur.md#gronemeier2017),
   cited in `docs/content/Reference/Boundary_Conditions.md`).
   - With cyclic boundaries, the courtyard's outflow returns as its inflow.
   - Under a lid the column warms by H/(ρ c_p h). With H ≈ 200 W/m² and
     h = 120 m, this is about 5 K/h.
   - This setup cannot produce plausible absolute values (discussion of
     11 November 2026).
2. **Fixed inflow** (`dirichlet/radiation`) retains the initial profile
   throughout the day. Starting at 35 °C gives no diurnal cycle (project lead).
3. **Offline nesting** ([Kadasch et al. 2021](../literatur/literatur.md#kadasch2021))
   prescribes time-varying values on all sides and at the top. It is a
   boundary condition (project decision), separate from nudging and large-scale forcing.

Checked against the PALM 25.10.1 source:

- `nesting_offline = .T.` sets `bc_lr`, `bc_ns`, `bc_uv_t`, `bc_pt_t`
  and `bc_q_t` to `'nesting_offline'` (`src/parin.f90`, line 817 onward).
  This excludes a cyclic direction.
- The west, east, south and north boundaries are Dirichlet
  (`src/init_pegrid.f90`, line 709 onward). Outflow follows Dirichlet
  rather than a radiation boundary. The contrary description in section
  1.3 of [Krč et al. 2026](../literatur/literatur.md#krc2026meteo) does not
  apply to this source revision.
- Requirements (`src/nesting_offl_mod.f90`, line 2592 onward):
  - root domain only
  - `initializing_actions = 'read_from_file'` for a cold start;
    `read_restart_data` is allowed for a restart
  - turbulence generator.
- The driver's level heights must match `zu`/`zw` to within 0.1 · min(dz).
  PALM otherwise stops with DRV0005 (`src/netcdf_data_input_mod.f90`,
  line 2266 onward). PALM does no vertical interpolation here.

## 4. Forcing

### 4.1 Configurable inputs

The default is a hot day with the project values in the table. TRY days
provide plausible values, with limited representativeness for urban areas.
[Wienert et al. 2013](../literatur/literatur.md#wienert2013) · [TRY method note (German)](methodennotiz-antrieb-try.md)

| Input | Default |
| --- | --- |
| Tmin and time | 21 °C, 05:00 |
| Tmax and time | 35 °C, 16:00 |
| RH maximum and time | 75%, 04:00 |
| RH minimum and time | 43%, 16:00 |
| Variation | Linear between minimum and maximum, continuing across midnight (fixed). |
| Wind at 10 m, direction, z₀ | 2 m/s, 180° (southerly, easterly at 90° until the evening of 11 November 2026), 0.1 m. A hot day with southeast to southwest wind was considered more realistic (professional judgement agreed 11 November 2026, without a literature reference). |
| Cloud cover | 0 (fixed). PALM calculates clear-sky radiation. |

KlimaCheck uses `antrieb.linearer_tagesgang`. Interpolation gives hourly
values and continues across midnight.

### 4.2 Why this form is sufficient

- On a cloudless radiation day with weak wind, heating from below is almost
  the only driver of the boundary layer.
- Mixed-layer models are designed for such days. CLASS performs best on
  “golden days” and has been tested against radiosondes worldwide.
  [Vilà-Guerau de Arellano et al. 2015](../literatur/literatur.md#vila2015class) · [Wouters et al. 2019](../literatur/literatur.md#wouters2019class4gl)
- The PALM community uses mesoscale models to force realistic days with
  changing weather. Those days are outside this setup.
  [Kadasch et al. 2021](../literatur/literatur.md#kadasch2021) · [Krč et al. 2026](../literatur/literatur.md#krc2026meteo)
- A radiosonde profile is possible. The project decision is to use the
  simpler standard profile.

### 4.3 Profiles at the lateral and upper boundaries (hourly)

- **Θ.**
  - Up to z_i, Θ is the mixed-layer temperature calculated from T(t) and
    case pressure. Above it the profile is Θ₀ + γz. Θ₀ is the daily
    minimum temperature converted using the same pressure.
  - γ = 3.3 K/km follows the standard atmosphere: g/c_p − 6.5 K/km.
  - Applying the intersection method of
    [Holzworth 1964](../literatur/literatur.md#holzworth1964) to the
    linear profile, `antrieb._profile` calculates
    z_i = max(Θ_m − Θ₀, 0)/γ. If Θ_m is below Θ₀, it applies at height
    zero only. The fixed profile Θ₀ + γz applies at positive heights.
  - The slab model of
    [Batchvarova and Gryning 1991](../literatur/literatur.md#batchvarova1991)
    is an alternative. It needs a heat flux, which TRY does not provide.
- **q.** Constant with height, calculated from RH(t), T(t) and the
  case surface pressure. Saturation vapour pressure follows the Magnus
  equation with PALM constants (`basic_constants_and_equations_mod.f90`,
  `magnus_0d`).
- **u and v.** Logarithmic profile through the wind speed at its
  reference height. For measured series use the recorded measurement
  height. Above the logarithmic profile's upper limit the speed is
  constant. Meteorological wind directions are rotated into the model grid
  when building the case. LES can use hourly directions.
- **Documented approximations.**
  - Potential temperature calculated from near-surface temperature
    represents the mixed layer. PALM develops the near-surface layer over
    the courtyard.
  - Calculate Θ from T using case surface pressure:
    Θ = T·(1000 hPa/p)^(R/c_p), R/c_p = 287/1005 as in PALM
    (`basic_constants_and_equations_mod.f90`, `exner_function`,
    `core/klimacheck_core/antrieb.py`, `theta_aus_t`). The ideal day uses
    p = 1000 hPa. A measured series uses the mean over spin-up (S0-4
    window) and the simulation window. The same pressure is passed as
    `p_surf` to PALM-meteo (LES) or as `surface_pressure` to the namelist
    (surface and RANS) and is used for q. PALM recovers the prescribed
    T at the ground as T = Θ·Exner(p) (DECISIONS 21 December, S0-1/S0-2).
    Cases before 21 December 2026 used Θ = T + 273.15. LES with measured
    `p_surf` had air ≈0.5 K too cold at 994 hPa. Surface mode and RANS
    without `surface_pressure` used 1013.25 hPa and were ≈1.1 K too warm.
    These cases are retained as built (S0-7).
  - `boden.anfangszustand` calculates soil temperatures from the annual
    wave for the selected soil source (HOSTRADA, TRY or a measured series
    spanning twelve months), a justified manual value as an exponential
    profile, or the Potsdam monthly mean as a nonlocal substitute for
    the ideal day (DECISIONS 22 December, data reference 7). The research
    setting `soil_temperature_c` overrides calculated values. Initial
    soil moisture defaults to 0.25 m³/m³ unless `soil_moisture` is set.
  - The standard profile produces unrealistically high afternoon z_i
    values (around 4 km). For a roughly 130 m domain, z_i is already
    above the top boundary from around 06:00.
- **Time.** Case local time is converted to UTC for PALM's
  `origin_date_time`. For site packages, the stored time zone determines
  the offset for the date in new recipes, such as CET or CEST. Existing
  recipes retain their stored offset; the case record notes any difference
  from the time zone. Imported hourly series
  retain their separate fixed-CET time axis.

### 4.4 Tool

The dynamic driver uses the `synthetic` plugin of PALM-meteo
([Krč et al. 2026](../literatur/literatur.md#krc2026meteo), section 2.3.9).
The project uses the version supplied with PALM 25.10.1. Two errors
were found, corrected locally and cross-checked (section 8).

### 4.5 Measured forcing (time series)

See [forcing pathways, requirements and adapters (German)](antrieb-wege.md)
for the available pathways and PALM's input requirements.

For real days such as Steinmühle on 26–27 June 2026, a measured series
replaces the linear diurnal cycle:
`fall_bauen.py --antrieb-reihe <name>_protokoll.json`. The record comes
from `antrieb_bauen.py` (station measurements and DWD radiation and
pressure, with model time fixed to CET, UTC+1).
[Forcing, section 4.3 (German)](antrieb-wege.md#43-eigene-messung).

- **Profiles.** As in 4.3, using hourly measured T, RH and wind, with no
  daily repetition. Θ₀ is the minimum T in the preceding 24 h converted
  using case pressure; at the start of the series, only available hours
  count. The current builder uses the same case pressure from spin-up and
  the calculation window for both Θ and q. A fixed wind direction is
  supplied for the school station, which does not record direction. LES
  can use hourly directions when a complete direction series is available.
  *Historical configuration before S0:* p_surf averaged pressure over the
  calculation window alone, and soil initialisation averaged T over the
  preceding 24 h. Soil initialisation now uses the case's soil source.
  [Section 13](#13-defaults-after-s0-and-their-basis).
- **Cross-check.** A series matching the linear diurnal cycle exactly
  produces the same profiles on its second day as the idealised profile
  (`core/tests/test_antrieb.py`, class `Messreihe`). The local-day
  statistics used for spin-up and buffer at Steinmühle agree with
  KlimaCheck's JSON from `antrieb_bauen.py`.
- **Radiation.** `radiation_scheme = 'external'`. `fall_bauen.py` writes
  `<fall>_strahlung.json` with global, diffuse and longwave irradiance in
  W/m² on a horizontal plane, hourly from the start. After `pmeteo`,
  `strahlung_einfuegen.py` inserts `time_rad`, `rad_sw_in`,
  `rad_sw_in_dif` and `rad_lw_in` into the dynamic driver, matching
  PALM-meteo's structure (`lod` 1, f4, fill −9999). It checks common
  UTC origin and endpoint coverage before writing. The batch runner calls
  it after successful driver generation. PALM uses the first value at
  model time zero in the `external` branch. It then interpolates between
  sample times using radiation time plus the current model step, capped at
  the next sample (`radiation_model_mod.f90`, lines 6064–6081).
- **Radiation at low solar elevation.** PALM calculates horizontal direct
  irradiance as global minus diffuse. The default `cache` RTM branch
  moves the part exceeding the solar constant times cosine of zenith from
  direct to diffuse while the sun is above the horizon. For projection
  onto surfaces, PALM bounds the denominator at 0.0262, corresponding
  to about 1.5° of solar elevation and stabilising projection near the
  horizon (`radiation_model_mod.f90`, lines 6233–6243, 8916–8929 and
  9123–9129). The driver's hourly values are retained.
- **Spin-up.** PALM 25.10.1 uses clear sky during spin-up even with
  `external` (`radiation_model_mod.f90`, lines 1641–1646 and 3398–3403,
  without a switch). PALM-meteo can write spin-up radiation
  (`radiation.spinup_length` in `template.yaml`), but this PALM version
  does not read it during spin-up. Measured radiation therefore takes
  effect at calculation start. Surface mode ends with spin-up, so it
  uses the day's summary statistics only. `<fall>_fall.json` records this.
  [Radović et al. (2026)](../literatur/literatur.md#radovic2026) report
  spin-up as a separate mode in PALM 25.04 using external WRF radiation.
  Whether 25.04 differs or was modified still requires comparison with
  its source. The project lead accepted the limitation without patching
  PALM on 13 November 2026. [Project status (German)](../../STATE.md).

**Radiation sources** (checked 13 November 2026):

| Source | Quantities | Resolution | Limitations |
| --- | --- | --- | --- |
| DWD 10 min `solar` ([description](../literatur/literatur.md#dwd_solar_10min)) | Global, diffuse and downward longwave. | Station, 10 min, UTC. | Sparse network (Steinmühle is 20.4 km from 01639). **Used.** |
| DWD hourly `solar` ([description](../literatur/literatur.md#dwd_solar_hourly)) | `FG_LBERG`, `FD_LBERG`, `ATMO_LBERG`. | Station, hourly, from 1945. | 56 stations. Resolve time reference (`MESS_DATUM_WOZ`) before use. |
| LSA SAF ([products](../literatur/literatur.md#lsasaf_radiation)) | MDSSFTD global and diffuse, MDSLF longwave. | 3 km, 15 or 30 min. | Registration. MDSLF operational from 2016 only. |
| CAMS ([dataset](../literatur/literatur.md#cams_solar_timeseries)) | GHI, BHI, DHI, BNI. | Point series, from 1 min, since 2004. | No longwave. Time reference specified only for 1 min mode. |
| ERA5 time series ([dataset](../literatur/literatur.md#era5_sl_timeseries)) | The dataset page does not list the individual quantities. | 0.25°, hourly, from 1940. | Nearest grid point. Coverage of ssrd, fdir and strd unconfirmed. |

## 5. Inlet turbulence

- The STG is enabled in the `&stg_par` namelist
  (`src/synthetic_turbulence_generator_mod.f90`, line 1124 onward).
- Reynolds stresses are parameterised following Rotach et al. (1996) from
  inlet profiles, z_i, u* and heat flux. Turbulence statistics adapt every
  `dt_stg_adjust` = 1800 s, which matters for the diurnal cycle
  (`docs/content/data/namelists/stg_par.yml`).
- **Limitation 1.** The PALM guide gives the fetch for fully developed
  convective turbulence as d = 2 u_h z_i / w*. In a mesoscale context this
  is typically 10–15 km (`docs/content/Guide/Modules/Mesoscale_nesting/index.md`,
  [Kadasch et al. 2021](../literatur/literatur.md#kadasch2021)). With 100 m
  plus buffer, convective turbulence at the inlet is not fully developed.
  Buildings, trees and heating generate turbulence in the courtyard.
- **Limitation 2.** A top boundary capping the convective boundary layer
  reduces TKE by up to 61% for h/5 or 44% for h/10.
  [Grylls et al. 2020](../literatur/literatur.md#grylls2020).
- Include both limitations in every report. They mainly affect turbulent
  quantities and have less effect on radiation-dominated quantities such
  as T_mrt.

## 6. Domain

### 6.1 Height

| Source | Top boundary | Scope |
| --- | --- | --- |
| COST 732 (Franke et al. 2007), as reported in [FAIRMODE WG4](../literatur/literatur.md#fairmode_wg4) | At least 5 H_max above the tallest building. | Urban flow, primarily RANS. |
| AIJ ([Tominaga et al. 2008](../literatur/literatur.md#tominaga2008aij)) | 5H or more. With surroundings, as high as the boundary layer. Blockage <3%. | Pedestrian wind, RANS. |
| LES guidance ([Zheng et al. 2021](../literatur/literatur.md#zheng2021les)) | Total height 7.5H, 5H upstream, 10H downstream. 2.5H is the full width of the laterally periodic street canyon. | Street canyon LES. |

- PALM does not specify a numerical height.
- The rationale for the recommendations is blockage by a rigid top
  boundary. This also applies with wind prescribed at the top.
- PALM nesting literature requires a height scaled to the boundary layer
  and a width of several boundary-layer heights.
  [Hellsten et al. 2021](../literatur/literatur.md#hellsten2021).
  A 100 × 100 m domain cannot meet this, hence the limitation in section 5.
- **Target height.** The default builder takes the maximum of
  7.5 · h_max + relief, the case minimum height and the stretching
  start plus four base layer thicknesses. The LES namelist defaults
  to `rayleigh_damping_factor = 0.01`. With no height specified, PALM
  starts damping at two thirds of the highest scalar grid height
  (`check_parameters.f90`, lines 1192–1197). With a research override, the
  namelist gives the effective height. The grid block of `fall.json`
  still records the calculated default. For damping strength the PALM
  documentation refers to [Khan et al. 2025](../literatur/literatur.md#khan2025wes).

### 6.2 Vertical grid

- **Fine resolution up to stretching.** The builder adds terrain relief,
  the range of terrain values in the clipped package, and the fine buffer
  to h_max. The buffer defaults to 5 m. The 30 December 2026 decision
  sets a minimum height of 20 m above the model origin. The larger value
  is rounded up to a multiple of dz.
  - Between ground and zu(1) = dz/2, PALM uses Monin–Obukhov similarity
    theory (MOST).
  - A smaller spacing also lowers the cap on z₀, which is 0.5 times the
    near-surface layer height.
- **Stretching factor 1.08.** The PALM documentation recommends at most
  1.10–1.12 (`dz_stretch_factor`, citing Kalnay de Rivas 1972).
  dz_max is 4 m.
- **Height anchor.** In the absence of a fixed value, web preparation
  enters a project anchor into the recipe. The builder uses the higher
  of that anchor and the highest top edge of the selected scene. A common
  anchor supports comparisons, which also require compatible relief,
  clipping and grid parameters.
- **PALM and PALM-meteo require the same levels.**
  - PALM-meteo supports the older stretching parameters
    `dz_stretch_level`, `dz_stretch_factor` and `dz_max`. PALM still
    accepts them (`src/init_grid.f90`, line 181 onward).
  - The two programs start stretching under different conditions
    (section 8.2). The local PALM-meteo change follows PALM.
  - `domain.vertikales_gitter` also chooses an integer multiple of dz for
    the stretching height and compares both methods within 0.1 · dz.
    The built case uses a multiple of eight vertical layers.
- **Minimum clearance.** PALM-meteo calculates a surface index from
  terrain, buildings and LAD in the built static driver and requires
  three more layers before stretching (`nscl_free`).

Calculation on 30 December 2026 based on `0e000a3` with the 20 m minimum,
default case-builder settings and flat terrain:

| h_max | nz | Fine up to | Top |
| --- | --- | --- | --- |
| 12 m | 48 | 20 m | 101.9 m |
| 14.8 m | 56 | 20 m | 133.9 m |
| 20 m | 64 | 25 m | 150.9 m |

### 6.3 Buffer

New LES recipes offer **Following the literature** and **Reduced to the minimum** buffer
cards. The wind-based calculation uses hourly inflow, with a default factor
of 2; the uniform buffer uses the same width on every side. FFT adjustment
can change the requested widths. Use the actual widths recorded in the case.
The upwind/downwind ratio follows the cited LES guidance; the lateral
margin is a separate project assumption, not a recommendation from that
source. [Operation and limitations](../web/en/anleitung.md)

The stages and run findings below describe the historical experimental
plan. Stability in one run does not establish stability for other sites,
forcing or buffer choices.

- **Uniform surface.** Short grass (`vegetation_type` 3, `soil_type` 2),
  matching the legacy mapping. The values are configurable.
- **Position.** Wind direction determines upwind and downwind. From ±67.5°
  to a side's normal, it is treated as lateral buffer.
- **Core mask.** The interface uses the mask to hide buffers (project decision).
- **Stages** in multiples of h_max (upwind/downwind/lateral): 1/1/0.5,
  then 2/3/1, then 5/10/2.5. In the last stage, the upwind and downwind
  distances follow the LES guidance; the lateral distance was the project choice.
  The project decision is to check the stages in order for stability
  over the day.
- **Stability criteria:**
  - The run completes.
  - Time step and divergence remain within ordinary behaviour.
  - The mass correction at the top remains small.
  - Core Θ does not drift.
- **Decision of 11 November 2026.** Keep stage 1 if it is stable
  throughout the day, with a mandatory stage 2 comparison to establish
  sensitivity of core values to the buffer. Stage 1 is 136 × 120 m
  (136 × 136 m after FFT rounding). For h_max = 14.8 m the LES guidance
  would give about 322 × 174 m.
- **Comparison result (11 November 2026).** Stage 1 is sufficient in
  this one-hour comparison. The mean absolute cell differences are below the historical thresholds:
  Θ 0.08 K, wind 0.07 m/s, T_mrt 0.26 K and UTCI 0.78 K. UTCI's
  95th percentile is 2.1 K, partly because instantaneous values were
  compared. [Buffer comparison (German)](../../validation/ergebnisse/2026-11-11_puffervergleich/bericht.md).
- **Addendum (evening of 11 November 2026). Stage 1 is too small for
  stability.** With the legacy courtyard package, all stage 1 LES
  cases (136 × 120 cells) aborted at the first LES step (SIGFPE in
  `calc_ol`, `surface_layer_fluxes_mod.f90` line 817), regardless of
  start time (09:00, 10:00 or 12:00), winddamp and transpiration. The
  driver contained no NaN (`treiber_pruefen.py`). Stage 3 ran
  (328 × 176 cells, `kc_legacyho_ist_les_5`). The earlier comparison
  remains valid where stage 1 ran. Factor 5 (stage 3) became the default.
  The decision of 11 November 2026 leaves the minimum stable factor
  undetermined because it depends on model configuration and inflow
  direction. The project lead's stage 2 run (2 h_max upwind, 3 downwind
  and 1 lateral) was stable during the evening of 11 November 2026
  (intermediate observation, case name and completion still to be
  recorded). The default remained factor 5 for the time being.
- **Decision of 14 November 2026 (project lead). Default factor 2.**
  Factor 2 was stable (Burntest D, `kb_d_r180_ist_les`, 459 LES minutes,
  12–13 November 2026) and faster. The interface, the calculation profiles
  (`site/gemeinsam/rechenprofile.json`) and runtime estimate use 2.
- A buffer is **sufficient** if core Θ, wind, T_mrt and UTCI at 1.1 m
  differ from the previous stage by less than predetermined thresholds.
- **Short check with equal-width buffer** (creu, 25 December 2026,
  “faster LES” calculation): Liebig baseline, 14:00 local time, cold
  start, 30 model seconds, equal-width buffer, FFT adjustment **smaller**.
  Strongest updraft (`wmax` from `RUN_CONTROL`, location in the core)
  at the end of 30 seconds:

  | Run | Buffer N × h_max | Points x × y | Strongest updraft (m/s) | Relative to N = 2 |
  | --- | --- | --- | --- | --- |
  | R1 | 2 | 261 × 421 | 2.83 | – |
  | R4 | 1 | 211 × 379 | 2.87 | +1% |
  | R5 | 0.5 | 183 × 353 | 3.02 | +7% |
  | R6 | 0.25 | 169 × 337 | 3.74 | +32% |

  Thirty model seconds after a cold start do not establish the equilibrated
  diurnal cycle (adjustment takes 3 to 6 h, section 14). The table shows
  that a narrow buffer affects the core within the first seconds.
  The size of the wind distortion after adjustment has not been
  studied. The **Reduced to the minimum** card in the case form therefore
  carries a risk notice and **Following the literature** remains the default
  (DECISIONS 25 December).

### 6.4 Grid point counts

Process count belongs to each case. The decomposition rule and default
pressure solver are described in [run management](../laufverwaltung.en.md).
For LES the chosen FFT adjustment determines whether to reduce, increase
or keep the horizontal length. `fft_zellen` and `fft_punkte_anpassen`
implement the choice. For noncyclic boundaries the FFT evaluates the
horizontal point count minus one. The early experiments used a fixed
process count and rounding rule for that setup.
[FFT selection in code](../../core/klimacheck_core/domain.py)

## 7. Run configuration

| Component | Setting | Note |
| --- | --- | --- |
| Turbulence model | `1.5-order` (LES). | |
| Surface spin-up | `spinup_time` = 86400 s in all modes by default (S0-8). Θ mean and amplitude fit the spin-up hours (S0-4, before 21 December 2026 based on the simulation day's Tmin/Tmax). | Offline nesting supports spin-up (`nesting_offl_mod.f90`, lines 407 and 3016). |
| Radiation | Ideal day: `clear-sky`. LES with an available radiation series: `external`. RTM with reflections. | Surface spin-up still uses clear sky with `external`; see 4.5. |
| Plants | PCM via static driver, `canopy_drag_coeff` = 0.15 (PALM default, 0.3 without a source before 6 December 2026), `plant_canopy_transpiration = .T.` (since 11 November 2026, external review E7). PCM requires a canopy (PCM0013). | |
| Comfort | BIO, `thermal_comfort = .T.`, outputs `bio_mrt*`, `bio_utci*`, `bio_perct*`. | |
| Output | The case sets output interval and averaging. LES can output terrain-following masks and 2 m and 10 m diagnostics. The effective output height follows the corresponding level and vertical grid. | Fixed xy slices may be empty in higher terrain. Surface mode prescribes air and wind, so diagnostics above the first level retain the initial profile values. [Analysis and height reference](eigene-physik.en.md#6-analysis) · [Namelist resolution](../../core/klimacheck_core/palm_parameter.py). |
| Georeferencing | `origin_x/y` is the lower-left raster corner after clipping and buffering; `origin_lat/lon` are derived from it. The `crs` variable contains the corresponding full UTM 32N attributes (EPSG:25832 or 32632). `rotation_angle` modulo 360°. | PALM-meteo requires `crs`, and PALM reads the full set of attributes (`netcdf_data_input_mod.f90`, line 1004 onward). Georeferencing and provenance follow the site package; the synthetic geometry of the early experiments is a separate case. |

The experimental record describes the earlier output with 30-minute
averages and slices in the 1 m configuration. For a particular run,
use its namelist, time axis and actual output source.

## 8. Tool changes

The full PALM sources remain outside the repository (GPL). The repository
contains patches and code that generates case-specific source copies. The two original PALM-meteo corrections
are combined in `install/patches/palm_meteo_25.10.1_klimacheck.patch`
(GPL-3.0-or-later). `install/03_palm_meteo.sh` applies the patch and
keeps the originals as `.orig` files. The first individual patches are
under `~/dev/_palm_runs/patches/` on hal2.

The installer also applies
`install/patches/palm_meteo_lad_modellgitter.patch`. It handles LAD explicitly
marked as using model-grid heights in the surface-height check. The current
KlimaCheck static driver does not set that optional attribute.
[Canopy-volume contract (German)](../../spec/standortpaket.md#aufgeloeste-kronenvolumen)

New LES cases also receive the later correction to the `qv_2m` interpolation
branch. Together with the changes described below, this gives six PALM
corrections in three files. Their scope and height restriction are described
under [PALM source corrections](palm-source-corrections.en.md#4-humidity-at-2-m).

1. **PALM-meteo `synthetic.py`, `interp_next_time`.**
   - Error: a list is indexed with a date. From the second time interval,
     the run stops with TypeError. Confirmed in trial `kc_meteo_tag`.
   - Correction: `dt <= self.next_dt`.
2. **PALM-meteo `setup.py`, start of stretching.**
   - Error: PALM-meteo checks `lev + dzs >= dz_stretch_level`. PALM maps
     the stretching height down to the next lower zu level and checks
     at the previous level.
   - Correction: follow PALM. Cross-check at dz = 0.5, 1 and 2 m, with
     stretching heights 2–60 m in 0.1 m steps, gave no differences.
3. **Historical cross-check.** Both errors were also found in PALM-meteo
   2.8.2 (PyPI) at the time. The historical record lists an unsubmitted
   draft at `~/dev/_palm_runs/patches/ISSUE_palmmeteo_entwurf.md`.
   This is not a new check of current package versions or reporting status.
4. **PALM `synthetic_turbulence_generator_mod.f90`, `calc_coeff_matrix`
   (creu, 24 December 2026).**
   - Error: LES `kc_palm_liebig_ist_ist_v0_2_0_1` stopped with SIGFPE at
     the start of part 7 (model time 3:00), line 2383 in the third loop
     of `calc_coeff_matrix` (lines 2380–2387). `SQRT( a33(k) )` is in
     the branch `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 with `-O3` vectorises
     the loop and evaluates the root before the check (`sqrtpd` in the
     object code). For negative `a33`, `-ffpe-trap=invalid` stops the run
     even though the value would be discarded. `a33` is negative for
     certain model-grid wind directions, for example about 21° or −68°
     from the x axis (atan(v/u)). Project lead finding on 24 December 2026.
   - Correction: one line `!GCC$ NOVECTOR` immediately before
     `DO  k = nzb+1, nzt+1` in this loop. This disables vectorisation for
     the loop and preserves the equations. With the line the same run
     continued from its restart files.
   - Deployment: each LES gets a corrected file in `<job>/USER_CODE/`
     instead of patching the installed PALM. palmrun compiles it via
     `%user_source_path` (`core/klimacheck_core/palm_quelltext.py`).
     A test loop with negative `a33` on 24 December 2026, using gfortran
     13.3 and the options from `.palm.config.gfortran_parallel`, stopped
     without the line and returned `10E-8` with it.
     `core/tests/test_palm_quelltext.py` checks the correction.
     PALM source revision is 25.10.1, commit `d0c15822`.
     [Run management](../laufverwaltung.en.md) · [DECISIONS (German)](../../DECISIONS.md) · [PALM source](../literatur/literatur.md#palm_src_docs_25_10).
5. **PALM `nesting_offl_mod.f90`, `nesting_offl_bc`
   (creu, 25 December 2026).**
   - Error: `nesting_offl_bc` sets u and v from the dynamic driver on all
     four sides but leaves the initial wind in ghost corner points
     (for example `u(:,nys-1,nxl)` and `v(:,nyn+1,nxr+1)`). The project
     lead found that this causes artificial shear at the corners, raises
     subgrid turbulent kinetic energy (SGS-TKE, the unresolved turbulence)
     and reduces the time step from 0.35 to 0.23 s.
   - Correction: block “!-- KlimaCheck: update the corner ghost points”
     immediately before “!-- Finally, set second time level.” in
     `nesting_offl_bc`. At each corner with Dirichlet boundaries on both
     sides it sets u and v to the neighbouring cell's current boundary wind.
   - Deployment as in item 4, with `palm_quelltext.korrigieren_ecken` and
     the project lead's `<job>/USER_CODE/nesting_offl_mod.f90` as template.
     The insertion point must occur exactly once inside
     `nesting_offl_bc` or the builder reports an error.
     `core/tests/test_palm_quelltext.py` compiles the block with gfortran
     on a small field, showing all eight u and v corner regions take the
     current boundary wind while the interior retains its values.
6. **PALM `synthetic_turbulence_generator_mod.f90`, seeds
   (creu, 25 December 2026).**
   - Finding: `stg_generate_seed_yz` and `stg_generate_seed_xz` sum,
     for each boundary point, over a rectangle of (2 n_y + 1) ×
     (2 n_z + 1) points, n in eddy sizes. In R1 (14:00 local time),
     `synthetic_turbulence_gen` took 87.6 of 254 s (0.80 s per step),
     including 85.2 s for “STG f_n factors”. Midnight run T1 took
     0.03 s per step. In part 9 of saved run
     `kc_palm_liebig_ist_ist_v0_2_0_1`: 3895 of 16780 s.
   - Correction: the filter is separable at each height
     (b_y(jj,k) · b_z(kk,k)). Summing first over z into `seed_z`,
     then horizontally gives the same result within rounding
     (`palm_quelltext.korrigieren_seed`, project lead's `patch_stg.py`).
     Four source locations are required, one local and one distributed
     in each routine. Both changes apply to the file in item 4.
   - `core/tests/test_palm_quelltext.py` compiles the original PALM
     25.10.1 and corrected routines with palmrun configuration options.
     Relative differences are at most 1E-12 for eddy sizes of 3, 30 and
     90 points, based on the project lead's `stg_vergleich.f90`.
   - Items 4–6 and the two boundary errors (v at the west boundary in
     `stg_main`, humidity `q_p` at the south boundary in
     `nesting_offl_bc`, [DECISIONS](../../DECISIONS.md) 25 December 2026)
     are described with file, routine, line, effect and evidence in
     [PALM source corrections](palm-source-corrections.en.md). That page
     links to `install/patches/palm_25.10.1_klimacheck.patch` against
     the unmodified PALM 25.10.1 source.
7. **`winddamp` (PALM-meteo, corrected 25 December 2026).**
   - The plugin applies to initial LES wind, the variables
     `init_atmosphere_u`, `_v` and `_w` in the dynamic driver
     (`palmmeteo_stdplugins/winddamp.py`, `write_data`). It is intended
     to avoid pressure solver instability in the first time step
     (`WindDampPlugin` docstring). The boundary values during the run
     are unaffected.
   - With KlimaCheck settings (`damping_dist: 2`, `num_zeroed: 1`,
     `stagger_method: minimum`, `core/klimacheck_core/antrieb.py`,
     `_synthetic_text`), the cell factor is 0 in obstacles and one horizontal
     grid step away, 0.5 at two steps and 1 further away. Steps are counted
     along the x and y axes. At staggered wind faces, use the minimum of
     the two neighbouring cells.
   - New LES cases in the form enable `winddamp` with both buffer cards.
     Templates and fixed profiles retain their stored value where the
     selected buffer type permits it. The uniform buffer always requires
     it. Direct case building also enables damping unless
     `--ohne-winddamp` is given. The earlier off default belongs to the
     historical experiment in section 11 and does not apply generally to
     current cases. [DECISIONS (German)](../../DECISIONS.md), creu, 25 December 2026.

## 9. Warnings in the first run and their treatment

The dated runtimes and error messages are historical findings. Current
cases use their recorded FFT choice, installation checks of parallel
NetCDF and documented model adjustments. These do not retrospectively
resolve open questions about old output files.

| Message | Meaning | Treatment |
| --- | --- | --- |
| PAC0203 | FFT length ny = 119 contains prime factor 17. | In `kc_tag_p1`, fft_y took 51 s and fft_x 31 s, about 20 s overhead out of 1144 s (2%). Rounding to 136 points would require 13% more cells. Between 112 and 132 there is no suitable alternative divisible by 4, so the warning was accepted with `FFT_RUNDUNG = False`. **Continuous buffer (creu, 24 December 2026):** In `kc_liebig_ist_v0_2_0_3` the north–south FFT length is prime (480 cells: 479, 488 cells: 487). In `MONITORING` (`_cpu.004`, `.006`, `.008`, `.009`) fft_y at 479 took about 20.5% of runtime and fft_x at 215 = 5 · 43 about 5.8%. General upward rounding would be too costly (296 → 344, +16%). For each axis the continuous buffer therefore takes the next favourable count after rounding up to `VIELFACHES` if it is no more than 6% larger (`domain.fft_punkte`, `FFT_ZUSCHLAG_MAX`, 480 → 496 and 216 stays). The staged buffer retains its rule. **Optional FFT adjustment (creu, 25 December 2026):** New LES recipes use `fft_anpassung` instead of the 6% rule, default smaller (next favourable length downward), allowing any integer count per axis, including odd counts. The difference is shared evenly between opposite sides (`domain.fft_zellen`, DECISIONS 25 December). In test `kc_test_lesschnell_t1_n2_konservativ` (264 × 456, old rule), fft_x of length 263 took roughly 28.4% of runtime. |
| STG0012 | Boundary layer in the driver reaches above the domain top and disturbances can grow. | Consequence of the shallow domain (sections 5 and 6.1). Monitor UMAX, WMAX and divergence. Raise the top if needed. |
| PAC0191 | DOM message when writing DATA_TOPO_SURF. | The source comment (`data_output_topo_and_surface_setup_mod.f90`, line 434) calls it a known spurious message. In `kc_tag_p1` the output file is absent. It contains display geometry only and the analysis does not use it. In `kc_ofl_v1` and `kc_tag_v1_ow` (11 November 2026), the NetCDF reason is “Parallel operation on file opened for non-parallel access”. The file is written in parallel and opened in nonparallel mode. Whether this follows from `netcdf_data_format` or from a NetCDF library without parallel I/O remains to be checked. |
| LSM0048 (abort) | z₀ of a natural surface ≥ 0.5 · z_mo, where z_mo is the first grid level above the surface. For dz = 1 m, z_mo = 0.5 m and the limit is 0.25 m (`land_surface_model_mod.f90`, lines 3868–3913). On 15 November 2026 every `opendata_steinmuehle` case stopped within seconds. Woody vegetation uses `vegetation_type` 16 with z₀ = 0.25 m, exactly at the limit (PALM checks ≥). Forest and tall grass types (4–8, 11, 14, 17, 18) would be well above. | **Project lead decision, 15 November 2026:** Set `allow_roughness_limitation = .T.` (PALM sets z₀ to 0.5 · z_mo) and report it. `fall_bauen.py` checks the same condition first (`palm_treiber.rauigkeit_begrenzt`) and writes each limit, surface type, count, previous and new z₀ to `palm_anpassungen` in `<fall>_fall.json` and to the log (“ACHTUNG Modellanpassung”). The interface shows it in the case list and in the results. At dz = 1 m the woody vegetation value stays 0.25 m. Tall vegetation cannot be represented through z₀ at 1 m spacing. Trees use canopy LAD. |
| SIGFPE `urban_surface_mod.f90:5097` (first spin-up step) | Green roof over a thin, highly conductive outer layer (Liebig: 110 cells over 1–2 cm steel, lambda 45). PALM couples greening directly to the outer roof layer (`usm_wall_heat_model`, lines 3733–3768). The coupling term is absent from the time-step rule (`usm_timestep`, lines 5326–5354), so the explicit calculation amplifies errors up to overflow in T⁴. Isolated with `usm_bisektion.py` (15 November 2026): u0 control aborts, u1 without green roof runs, u2 without glass roof aborts, u3 without both runs, u4 without custom building parameters (green roof over building-type defaults) runs. Follow-up `kc_liebig_test_b` (surface mode, 1 h spin-up, new case build) completes with the fix. | **Project lead decision, 15 November 2026 (option B):** When the outer layer under a green roof has lambda/thickness >100 W/(m²K), take thermal layers from the most common suitable roofing profile in the case domain. Suitable profiles avoid that outer layer condition and have no window fraction. Give precedence to profiles with at least one layer at λ ≤0.1 W/(m K). The selection follows site package clipping (`palm_treiber.gruendach_unterbau`) and is reported in `palm_anpassungen`. Applies to packages with custom building profiles. |

## 10. Measured runtime (`kc_tag_p1`)

Historical experiment of 11 November 2026. The daily duration below was
extrapolated from 30 minutes of LES; it is not a current full-day runtime measurement.

- 136 × 120 × 56 points, 8 processes (2 × 4). 24 h spin-up and 30 min
  LES took 1144 s.
- Spin-up took 111 s. LES uses about 0.5 min runtime per model minute,
  or about 5 h for 08:00–18:00.
- Shares: prognostic equations 41%, pressure solver 16% (FFT x and y
  together 7%), turbulence generator 14%, spin-up 10% and LSM 4%.
- `dt_stg_call` can reduce turbulence generator cost (`stg_par.yml`).
  This was not yet tested.

<a id="11-open-points"></a>

## 11. Historical experiments and open points at the time

This section preserves dated investigations and the work planned at the
time. Current modes, outputs and defaults are described above, in section
13 and in the [project status (German)](../../STATE.md). Read the old open
points in that current context.

- **Comparison with the surface-only mode (decided 11 November 2026, next session):** Case `kc_ofl_v1`.
  - The same static driver as `kc_tag_v1`, the same day (20 July) and location, clear sky with RTM.
  - Sinusoidal spin-up with the same mean and amplitude (28 ± 7 °C), fixed wind of 2 m/s.
  - Spin-up ends at 13:00 local time, with output also written during spin-up.
  - Compare the core with `kc_tag_v1` between 12:00 and 13:00: surface temperatures, T_mrt and UTCI.
  - This shows the effect of resolving the atmosphere rather than prescribing air conditions.
  - Checked on 11 November 2026 against PALM 25.10.1 source: BIO does not run during spin-up.
    `bio_calculate_thermal_index_maps` is called only in `time_integration.f90` (lines 1334 and 1537),
    not in `time_integration_spinup.f90`. The BIO variables appear in the output of `kc_ofl_v1`
    but have not been computed. The comparison therefore uses only surface quantities
    (tsurf, rad_net, shf, qsws) and Θ at the lowest level
    (`validation/palm/les_tag/vergleich_oberflaeche.py`).
  - T_mrt in surface mode (from 11 November 2026, PALM 25.10.1 source):
    `time_integration_spinup.f90` calls `radiation_interaction` (line 386), which computes T_mrt
    for the MRT boxes. `data_output_3d` is also called during spin-up (line 504).
    Surface mode therefore outputs `rtm_mrt` (3D) with `mrt_nlevels = 1` and
    `mrt_minlevel = INT(1.099 m / dz)`, the level set by `bio_init` without a user setting.
    This has not yet been compared with BIO T_mrt from an LES.
  - Result at 13:00 local time, 100 × 100 m core, instantaneous values
    (11 November 2026, `vergleich_kc_ofl_v1_kc_tag_v1.json`), LES minus surface mode:

    | Quantity | Surface mode | LES | Mean LES − surface | Mean absolute difference | P95 |
    | --- | --- | --- | --- | --- | --- |
    | T_surf | 315.17 K | 318.65 K | +3.49 K | 3.89 K | 10.11 K |
    | Sensible heat flux | 133.1 W/m² | 126.8 W/m² | −6.3 | 45.8 | 153.1 |
    | Latent heat flux | 184.8 W/m² | 158.9 W/m² | −25.9 | 25.9 | 76.2 |
    | Net radiation | 424.8 W/m² | 409.5 W/m² | −15.4 | 18.6 | 65.4 |
    | Θ at the lowest output level | 306.85 K | 306.11 K | −0.75 | 1.13 | 2.03 |

    BIO during spin-up: 0 valid cells, confirming the source check. The surfaces are warmer
    in the LES although the near-surface air is cooler, and they evaporate less. This is
    consistent with weaker exchange: during spin-up the fixed wind acts everywhere; in
    the LES, the mean wind in the courtyard is 0.89 m/s at 1.5 m. The lower net radiation
    in the LES is consistent with greater outgoing radiation from the warmer surfaces
    (estimate: 4εσT³·ΔT ≈ 24 W/m² for ε = 0.95, T = 317 K and ΔT = 3.5 K; the remainder is
    presumably offset by stronger incoming longwave radiation from warm neighbouring
    surfaces, unchecked). These causes have not been separated: air temperature
    (sinusoidal versus linear), the wind field and one hour of LES after spin-up all act together.
  - Noise between two LES runs of the same scene (`kc_tag_v1_ow` versus `kc_tag_v1`,
    13:00, instantaneous values; the only difference is `winddamp`, which has no detectable
    effect in the courtyard, 11 November 2026):

    | Quantity | Mean LES − LES | Mean absolute difference | P95 | For comparison, surface versus LES: mean / mean absolute difference |
    | --- | --- | --- | --- | --- |
    | T_surf | −0.04 K | 0.52 K | 1.79 K | +3.49 / 3.89 K |
    | Sensible heat flux | −3.3 W/m² | 22.7 | 102.1 | −6.3 / 45.8 |
    | Latent heat flux | +0.5 W/m² | 4.6 | 20.4 | −25.9 / 25.9 |
    | Net radiation | +0.4 W/m² | 3.8 | 12.3 | −15.4 / 18.6 |
    | Θ at the lowest output level | +0.03 K | 0.45 K | 1.42 K | −0.75 / 1.13 K |

    The differences between surface mode and LES in surface temperature, evaporation,
    net radiation and near-surface air temperature clearly exceed this noise. This does
    not hold for sensible heat flux: the difference in the means cannot be separated from
    the fluctuation, and half the cellwise difference is already present between two LES
    runs. Instantaneous sensible heat flux values in individual cells cannot be interpreted.
    This estimate is provisional and is not used as a threshold: only two runs, one hour
    after LES start (flow not yet adjusted), and one instant in the midday heat.
    Reliable thresholds for the baseline/plan comparison require dedicated sensitivity
    runs with multiple realisations, a longer window and several times of day; this remains open.
  - Interpretation: Both runs produce values within the expected range of their assumptions.
    Their difference expresses sensitivity to the representation of exchange (during spin-up,
    wind is prescribed and uniform everywhere, without resolved turbulence or sheltering
    by buildings; the LES resolves the flow). It is not an error estimate for surface mode.
    Only comparison with measurements can determine which representation is closer to reality.
  - Air temperature during spin-up (`time_integration_spinup.f90`, line 270 onwards): only
    in cells above surfaces, `spinup_pt_mean + spinup_pt_amplitude · cos(zenith angle)`,
    delayed by 1 h. With 28 ± 7 °C on 20 July at 51° N, cases built before 21 December 2026
    produced about 26 to 34 °C instead of 21 to 35 °C (calculation: cos Z between −0.32
    and 0.86). For a measured series, the parameters came from the run day rather than the
    preceding 24 h (Liebig v0_2_0_1: mean +3.04 K, largest difference +9.19 K at 06:00 CEST
    on 9 July; tool results for the old settings are in the table below).
  - Since 21 December 2026 (DECISIONS, S0-4; `antrieb.py`, `vorlauf_luft`), the parameters
    have come from the hours between calculation start − N h and calculation start
    (`origin_date_time`), both endpoints included. N = max(24 h, spin-up duration), giving
    25 values for 24 h (the series hours for measured forcing; the linear daily cycle for
    an idealised day), converted to Θ using the case surface pressure. cos(zenith angle)
    follows PALM `solar_angle` (declination constants from `radiation_model_mod.f90`,
    lines 2490–2492, location from the namelist, time simulated_time − spinup_time − 3600 s).
    The method is set per case (`vorlauf_verfahren`): “extreme” (default) matches Tmin and
    Tmax of the window exactly; “wettergang” fits the hourly values by least squares.
    The case record and run sheet give the method, achieved extremes, mean difference
    and largest difference with local time. PALM's functional form puts the maximum about
    1 h after solar noon. For Liebig on 9/10 July 2015, “extreme” and 25 values up to the
    frozen start (10 July, 07:00 UTC) give a mean difference of −0.17 K and a largest
    difference of −4.4 K at 20:00 CEST on that July day.
  - Method default by forcing type (project lead, 21 December 2026): without an explicit
    choice in the recipe, measured series use “wettergang” and idealised days use “extreme”
    (`fallrezept.VORLAUF_VORGABE`). The case record states the origin (`verfahren_herkunft`).
    Rationale: An idealised day is periodic, with the same conditions every morning;
    “extreme” matches Tmin and Tmax. A measured series spanning several days has varying
    minima. One curve can represent only one minimum; “wettergang” minimises the sum of
    squared differences over all hourly values.
  - What PALM does to the air during spin-up (PALM 25.10.1, `time_integration_spinup.f90`):
    Before spin-up, pt, u and v are saved (lines 197–208). Cells above land and urban
    surfaces receive wind from `u_init`/`v_init`, with a minimum of 0.1 m/s (lines 210–233).
    At every time step PALM sets pt in these cells to `spinup_pt_mean` +
    `spinup_pt_amplitude` · cos(zenith angle), using time simulated_time − spinup_time − 1 h
    (lines 269–298). Air temperature therefore follows solar forcing with a 1 h delay.
    The rest of the atmosphere is not computed; only the surface, wall and soil models
    with radiation are run (lines 318–366, 373 onwards). At the end of spin-up, PALM
    restores pt, pt_p, u and v to the saved initial state (lines 556–559). Only the surface,
    wall and soil temperatures computed during spin-up carry over. The PALM namelist
    documentation states the same: “the near-surface temperatures are reset after the
    spinup to their initial values” (`spinup_time`), and the amplitude “does not match the
    true temperature amplitude during spinup” because solar forcing depends on day and
    location (`spinup_pt_amplitude`; `docs/content/data/namelists/
    initialization_parameters.yml`, lines 2368–2401, source revision d0c15822).
  - Recalculation with `scripts/vorlauf_luft_vergleich.py` (22 December 2026, revision a41e665
    with the changes from follow-up corrections 2 and 3), spin-up ending on 10 July 2015
    at 00:00 CEST (new LES start), 25 hourly values from 8 July, 22:00 to 9 July, 22:00 UTC,
    Liebig location 50.80501° N, 8.76354° E. Model minus hourly value in K:

    | Forcing | Settings | mean/amplitude (K) | Mean | End of spin-up | Last 6 h | Largest (local time) |
    | --- | --- | --- | --- | --- | --- | --- |
    | Measured series `kc_liebig_ist_v0_2_0_1` | extreme | 293.65/13.72 | −0.84 | −5.73 | −5.24 | −5.73 (10 July, 00:00) |
    | | wettergang | 295.12/11.48 | 0.00 | −3.87 | −4.11 | +5.26 (9 July, 07:00) |
    | | old (run day) | 299.27/7.42 | +3.04 | +1.00 | −0.55 | +9.19 (9 July, 06:00) |
    | Idealised day `heisser_tag` (21/35 °C) | extreme | 297.61/11.99 | −0.17 | −4.05 | −2.86 | −4.05 (10 July, 00:00) |
    | | wettergang | 298.86/8.09 | 0.00 | −2.12 | −2.19 | +3.40 (9 July, 05:00) |
    | | old | 301.15/7.00 | +1.99 | +0.37 | −0.05 | +5.87 (9 July, 05:00) |

    The table shows how far prescribed spin-up air differs from the hourly values,
    **not** the error in surface temperatures at LES start; that error has not been
    determined. Pressure for Exner is the same as in case build: for a measured series,
    the mean over spin-up and the calculation window (8 July, 22:00 to 10 July, 20:00 UTC,
    995.85 hPa); 1000 hPa for the idealised day. The old settings are those of cases
    before S0 ((Tmin + Tmax)/2 + 273.15 K, (Tmax − Tmin)/2 of the run day). For Liebig,
    these give the values in the frozen namelist (299.27/7.42 K).
  - Spin-up duration (DECISIONS, S0-8): Default 24 h in every mode, including RANS
    (previously 6 h), configurable through `surface_spinup_h`. According to
    [maronga2020](../literatur/literatur.md#maronga2020), section 4.7, the daily cycle of the
    uppermost material layer converges after 24 h. No spin-up establishes the temperatures
    of deeper soil layers (S0-5).
  - Known difference: Surface-mode air temperature is sinusoidal, whereas the LES driver
    is linear. A linear cycle in surface mode requires the deferred PALM change
    “Weather forcing in surface mode”.

- **Start superseded on 22 December 2026 (project lead, DECISIONS S0-9):** LES starts at
  00:00 local time on the run day; the end remains sunset (1.5°, rounded up). The 24 h
  spin-up precedes it (00:00 to 00:00 on the previous day). Liebig, 10 July 2015:
  00:00–22:00 CEST, 22 h. The same applies to RANS. Surface mode consists only of a
  24 h spin-up ending at sunset and uses no window start. Without a recipe,
  `fall_bauen.py` retains 08:00–18:00. Rationale: According to
  [belda2021](../literatur/literatur.md#belda2021) (section 3, p. 4449), the deviation caused
  by simplified spin-up occurs in the first hours after spin-up and then decays; differences
  between the compared runs mostly emerge after sunrise. Starting at 00:00 allows this
  initial effect to decay before sunrise.
- **Superseded on 21 December 2026 (DECISIONS S0-9; start superseded again on 22 December,
  see above):** LES window from sunrise to sunset, with a threshold of 1.5° solar elevation
  at both ends, based on PALM's lower limit for the zenith cosine
  `min_stable_coszen = 0.0262` (`radiation_model_mod.f90`, line 451). Round the start down
  and the end up to a full hour (`antrieb.py`, `les_fenster`). Rationale for the end:
  values for time spent outdoors in the street up to sunset. Liebig, 10 July 2015, and
  Steinmühle, 26 June 2026: 05:00–22:00 CEST, 17 h instead of 9 h; Cologne, 20 July:
  05:00–22:00. The 30° default was a runtime-saving setting.
- Decision of 11 November 2026 (superseded by S0-9): LES window = period with solar
  elevation above 30°. Runtime and relative scenario comparison take priority over
  absolute accuracy. Computed with PALM's solar formula (`radiation_model_mod.f90`,
  line 2490 onwards and 7983 onwards, without the equation of time) in
  `core/klimacheck_core/antrieb.py` (`sonnenhoehe`, `les_fenster`), rounded to full hours
  because PALM-meteo forcing is hourly. Cologne (50.94° N, 6.96° E), 20 July:
  09:04–18:01 CEST, hence 09:00–18:00. `fall_bauen.py --sonne-ab 30`; web interface: default.
  Tests still use the legacy scene. Default without `winddamp` (no detectable effect,
  see below).
- Completed: Run without `winddamp` (`kc_tag_v1_ow` versus `kc_tag_v1`, 12:00–13:00,
  11 November 2026). Mean absolute difference in the core: Θ 0.082 K (P95 0.195),
  wind 0.065 m/s (P95 0.197), T_mrt 0.10 K (P95 0.30), UTCI 0.63 K (P95 1.68).
  Core means are almost equal (Θ 305.414/305.403 K, wind 0.892/0.892 m/s,
  UTCI 39.78/39.75 °C). All are below the thresholds from 6.3. The differences are of
  the same order as the buffer comparison, at the level of turbulent fluctuations in
  instantaneous values. An effect of `winddamp` on the courtyard is not detectable.
  Runtime (3858 s versus 2113 s with the same number of time steps) is not informative
  because of concurrent load on hal2.
- Completed: Comparison run of level 1 versus level 2 (6.3). Open: runtime for the full
  day and time-averaged output of T_mrt and UTCI. BIO provides `bio_mrt*_xy_av` and
  `bio_utci*_xy_av` (`biometeorology_mod.f90`, line 655 onwards). UTCI is computed from
  averaged inputs rather than as the mean of instantaneous UTCI values.
  `fall_bauen.py` now writes both.
- RANS was excluded in the original method selection. PALM computes RANS with explicit diffusion. The time step is
  limited by 0.125 · min(dx², dz²) / max(K_h, 2 K_m) (`src/timestep.f90`, line 279 onwards).
  Measured at the time at 1 m: 0.034 s (RANS `tke-l`) versus 0.24–0.29 s (LES).
  RANS is now a separate experimental [workflow](experten-referenzfaelle.en.md#experimental-rans-workflow).
- Threshold for buffer convergence.
- Shade sails were planned as an intervention. Since the decision of
  15 November 2026, they have not been offered as a separate intervention
  ([DECISIONS (German)](../../DECISIONS.md), [studies (German)](../studien.md)).
  The decision of 31 December 2026 adds an opaque
  [shade roof](schattendach.en.md) with air space below; permeable fabrics
  and electrical PV output remain outside its scope.
- Import of the Helios site data through `core/klimacheck_core/palm_treiber.py`
  and `domain.mit_puffer` was recorded here as planned work at the time.
  The current package/case workflow is described above. The old entry is
  neither a new import task nor evidence about a particular current dataset.

## 12. Status of source review

The sources fully reviewed include [Hellsten et al. 2021](../literatur/literatur.md#hellsten2021),
[Kadasch et al. 2021](../literatur/literatur.md#kadasch2021),
[Zheng et al. 2021](../literatur/literatur.md#zheng2021les),
[Grylls et al. 2020](../literatur/literatur.md#grylls2020),
[Tominaga et al. 2008](../literatur/literatur.md#tominaga2008aij),
[Batchvarova and Gryning 1991](../literatur/literatur.md#batchvarova1991) and
[Khan et al. 2025](../literatur/literatur.md#khan2025wes).

## 13. Defaults after S0 and their basis

| Setting | Value | Basis | Type |
| --- | --- | --- | --- |
| Θ from T using pressure | Θ = T·(1000 hPa/p)^(287/1005) | PALM `exner_function` (DECISIONS S0-1) | PALM source |
| Surface pressure per case | Idealised day: 1000 hPa; measured series: mean over spin-up and calculation window | DECISIONS S0-2 | Project lead decision |
| Air temperature for UTCI | T = Θ·Exner(p(z)) − 273.15 | PALM (DECISIONS S0-3); polynomial [broede2012](../literatur/literatur.md#broede2012), pp. 489, 491 | PALM source / literature |
| Spin-up air | pt = mean + amplitude · cos(zenith), 1 h delay; method by forcing type (measured series: “wettergang”; idealised day: “extreme”) | PALM `time_integration_spinup.f90:269–298`; [maronga2020](../literatur/literatur.md#maronga2020), Eq. 93; method: DECISIONS S0-4 | PALM source / literature / project lead decision |
| Spin-up duration | 24 h | [maronga2020](../literatur/literatur.md#maronga2020), section 4.7 (ad hoc ≥ 24 h); [belda2021](../literatur/literatur.md#belda2021): 48 h; [resler2021](../literatur/literatur.md#resler2021): 2 d; [kadasch2021](../literatur/literatur.md#kadasch2021): 2 d, each without derivation; 24 h as a minimum because of runtime (DECISIONS S0-8). Contrasting approach: [glocke2025](../literatur/literatur.md#glocke2025), section 2.4, p. 59, two years of soil spin-up “to allow deeper soil layers to adapt” | Literature / project lead decision |
| LES and RANS start | 00:00 local time | [belda2021](../literatur/literatur.md#belda2021), p. 4449; [kadasch2021](../literatur/literatur.md#kadasch2021): 3D start at 00:00 UTC; [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere): evaluation after 15 and 23 h; DECISIONS 22 December | Literature / project lead decision |
| LES end | Sunset, 1.5° | PALM `min_stable_coszen`, `radiation_model_mod.f90:451`; time spent outdoors up to sunset (DECISIONS S0-9) | PALM source / project lead decision |
| Sunshine duration | DNI > 120 W/m², from 3° solar elevation | [wmo_no8_2024](../literatur/literatur.md#wmo_no8_2024), chapter 8.1.1, Eq. 8.3, 8.3(b), Annex 8.B | Literature |
| Mixing-layer depth | z_i by Holzworth's method | [holzworth1964](../literatur/literatur.md#holzworth1964), p. 236 | Literature |
| Soil temperature with an annual series | T(z, t) = Tm + A·e^(−z/d)·cos(ω(t − t_max) − z/d), ω = 2π/365 d, d = √(2κ/ω), κ = λ/C; Tm, A and t_max from the first harmonic (least-squares fit over positions of the days in the year, period 365 d) of daily mean air temperatures. Annual series according to the case's soil source, 12 calendar months ending with the month in which spin-up begins: `hostrada`: tas of the cell; `try`: full series of the TRY run or TRY2015 year of the cell; `messung`: wholly measured months, with remaining months from HOSTRADA of the same cell (identified). Soil source required (preselection by preference only in the form); t = spin-up start; soil surface = annual air-temperature wave without an offset (simplification); temperature in K | λ, C, layers and boundary according to PALM `land_surface_model_mod.f90:3788–3797`, `soil_pars` :498–505, :1474–1484; soil type with the largest area share in the static driver; annual cycle to 1.80 m depth: [jarrah2022](../literatur/literatur.md#jarrah2022); DECISIONS S0-5, data acquisition (7) | PALM source / literature / project lead decision |
| Soil temperature without an annual series (manual value) | Required manual value for the deepest temperature T_deep, with a required justification; T(z) = T_deep + (T_top − T_deep)·exp(−z/d), T_top = mean of the first 24 hourly air-temperature values in the fitting window, d as above. Form suggestions: Potsdam monthly mean at 2 m for the month in which spin-up begins, and 2 m values by surface type | [heissler2021](../literatur/literatur.md#heissler2021), Table B-9, p. 193 (`core/klimacheck_core/boden_potsdam_heissler2021.json`); [glocke2025](../literatur/literatur.md#glocke2025), Table 3, p. 60 (`core/klimacheck_core/boden_glocke2025.json`); DECISIONS data acquisition (7) | Project lead decision / literature (suggestions) |
| Soil temperature on an idealised day | Monthly mean at 2 m depth in Potsdam for the month in which spin-up begins, used for all layers and the boundary; substitute parameterisation from another site; no soil source can be selected | [heissler2021](../literatur/literatur.md#heissler2021), Table B-9, p. 193; DECISIONS S0-5, data acquisition (7) | Literature / project lead decision |
| Forcing from HOSTRADA | Instantaneous values at full UTC hours; global radiation at the full hour = mean of rsds(t) and rsds(t + 1 h); wind at 10 m and temperature/humidity at 2 m according to the dataset description. Diffuse radiation from the direct fraction of TRY for the same cell, by N × solar elevation (< 10°, 10–30°, ≥ 30°); incoming longwave radiation according to Dilley/Unsworth | [dwd_hostrada2024](../literatur/literatur.md#dwd_hostrada2024); [bbsr2017try](../literatur/literatur.md#bbsr2017try), chapter 4.6.2; [flerchinger2009](../literatur/literatur.md#flerchinger2009), Tables 1, 2; DECISIONS data acquisition (4, 5); [Forcing paths, section 8 (German)](antrieb-wege.md#8-hostrada-aus-dem-lokalen-spiegel) | Literature / project lead decision |
| Wind measurement height | Reference height of the logarithmic profile = measurement height of the series (`messhoehen_m.wind` in the record, otherwise 10 m); 10 m wind from the profile | DECISIONS data acquisition (6), S0-6 | Project lead decision |
| Deep boundary | Surface mode and RANS: wave at 3.86 m (`deep_soil_temperature`); LES: equal to the lowest layer, `deep_soil_temperature_c` has no effect | PALM `land_surface_model_mod.f90:1484`, :3290–3296, :3589 | PALM source |
| Soil moisture | 0.25 m³/m³, expert setting `soil_moisture`; also enters κ | DECISIONS 15 November, S0-5 | Project lead decision |
| Wind in surface mode and RANS | Logarithmic profile as in the LES driver (0 below z0, logarithmic up to 200 m, constant above), through `u_profile`, `v_profile`, `uv_heights`; PALM warning PAC0060 | PALM `check_parameters.f90:654–703`; DECISIONS S0-6 | PALM source / project lead decision |
| Flow adjustment time | Two eddy turnover times τ (S0-10) | [kadasch2021](../literatur/literatur.md#kadasch2021), [woo2026james](../literatur/literatur.md#woo2026james), [nazarian2025urbantales](../literatur/literatur.md#nazarian2025urbantales), [nelson2017pof](../literatur/literatur.md#nelson2017pof), [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere) (section 14) | Literature / project lead decision |
| Noise | Ensemble recipe series | DECISIONS 22 December; ensemble size: [keskinen2025](../literatur/literatur.md#keskinen2025); implementation in the [project status (German)](../../STATE.md) | Project lead decision / literature |

Further sources on spin-up and start time from the search of 21 December 2026 will be added
after checking the originals.

## 14. Spin-up, LES start and flow adjustment: literature status (checked 22 December 2026)

**a) Surface spin-up.**

- [maronga2020](../literatur/literatur.md#maronga2020), section 4.7, pp. 1353–1354: The daily
  cycle of the uppermost material layer converges after 24 h; at 0.8 m depth, fluctuations
  are negligible. The recommendation of at least 24 h is explicitly ad hoc.
- [belda2021](../literatur/literatur.md#belda2021), section 2.2.1: 48 h without derivation.
- [resler2021](../literatur/literatur.md#resler2021), section 3.1, p. 4806: 2 d without
  derivation; section 5.1.7, p. 4823: street-canyon test starting at 03:00 after 24 h.
- [kadasch2021](../literatur/literatur.md#kadasch2021), pp. 5449–5450: 2 d of surface spin-up,
  3D start at 00:00 UTC.
- [resler2024](../literatur/literatur.md#resler2024), section 2.4, p. 7519: Surface spin-up
  without dynamics, followed by 6 h of initialisation with the full model. Neither is
  evaluated; the durations are not justified.
- [glocke2025](../literatur/literatur.md#glocke2025), section 2.4, p. 59: Initial soil
  temperatures come from a two-year parameterised soil spin-up without an interactive
  atmosphere. The long spin-up was chosen “to allow deeper soil layers to adapt”.
  In the actual runs, soil spin-up lasts 3 d.

**b) LES start.**

- [belda2021](../literatur/literatur.md#belda2021), p. 4449: The deviation caused by simplified
  spin-up occurs in the first hours after spin-up ends and then decays. Differences
  between the compared runs mostly emerge after sunrise.
- [woo2025atmosphere](../literatur/literatur.md#woo2025atmosphere), section 2.3: A 24 h run
  from 15 LST to 15 LST without surface spin-up because surface temperatures are
  prescribed from measurements. Evaluation at 06 LST (after 15 h) and 14 LST
  (after 23 h). Page 7: No absolute convergence criterion has been established for
  urban LES with inflow turbulence.

**c) Flow adjustment and criteria.**

- [kadasch2021](../literatur/literatur.md#kadasch2021), section 4.3, pp. 5455–5456: The flow
  is fully developed after about two eddy turnover times. Adjustment fetch
  d ≈ 2.0 u_h z_i/w* at 10 and 13 UTC; for the ±10% TKE criterion, 10–15 km
  at 13 UTC and 20–30 km at 10 UTC; no equilibrium at 16 UTC.
- [woo2026james](../literatur/literatur.md#woo2026james), section 2.1: Precursor
  quasi-equilibrium assessed through total TKE vertically integrated up to z_i
  (Kim 2001), 5400 s for unstable conditions and 75 600 s for neutral and stable
  conditions. Main run: 10 800 s, with the last hour evaluated. Section 3.3:
  Adjustment fetch defined as the distance beyond which TKE at 0.5 z_i stays
  within ±10% of equilibrium. At U_g = 10 m/s, unstable: SPM 7.0 km,
  STG 12.32 km, CPM 13.32 km, NOT 21.36 km; neutral: CPM 17.74 km,
  SPM 25.02 km, STG 32.58 km, NOT without convergence within 51.2 km;
  stable: SPM 4.16 km, STG 5.79 km, CPM 7.29 km, NOT without equilibrium
  within 12 km.
- [nazarian2025urbantales](../literatur/literatur.md#nazarian2025urbantales), sections 2a
  and 3: 4 h of flow adjustment (about 140 eddy turnover times H/u_τ), assessed
  from the levelling-off of volume-averaged kinetic energy; neutral conditions,
  periodic boundaries, no adjustment fetch.
- [nelson2017pof](../literatur/literatur.md#nelson2017pof), section II.B: Criterion
  2|P − ε|/(|P| + |ε|) ≤ 0.02, averaged over one eddy turnover time H/u*.
  Sections III–IV: 10 turnovers rather than more than 65 with a constant
  pressure gradient; channel flow, periodic boundaries.

**d) Transferability.** The criteria in c) come from stationary or periodic
simulations (woo2026james, nazarian2025urbantales, nelson2017pof), or from a case
with offline nesting (kadasch2021). For urban LES with inflow turbulence,
woo2025atmosphere states no absolute criterion.
