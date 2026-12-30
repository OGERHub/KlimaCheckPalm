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
| Buffer | Uniform short grass upwind, downwind and laterally, enlarged in steps and checked for stability, hidden in the interface. | Keeps buildings away from the boundary and allows turbulence to develop. | 6.3 |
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
  - `initializing_actions = 'read_from_file'`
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
- **Time.** Local time (CEST) is converted to UTC for PALM's
  `origin_date_time`.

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

- **Profiles.** As in 4.3, using hourly measured T, RH, pressure and wind,
  with no daily repetition. Θ₀ comes from the minimum T in the preceding
  24 h at each hour. Direction is fixed because the station does not
  measure it. *Historical configuration before S0:* p_surf averaged
  pressure in the window, and soil initialisation averaged T over the
  preceding 24 h. The current case surface pressure uses spin-up and the
  calculation window, and soil initialisation uses the case's soil source.
  [Section 13 (German)](methode-les-tagesgang.md#13-vorgaben-nach-s0-und-ihre-grundlage).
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

- **Uniform surface.** Short grass (`vegetation_type` 3, `soil_type` 2),
  matching the legacy mapping. The values are configurable.
- **Position.** Wind direction determines upwind and downwind. From ±67.5°
  to a side's normal, it is treated as lateral buffer.
- **Core mask.** The interface uses the mask to hide buffers (project decision).
- **Stages** in multiples of h_max (upwind/downwind/lateral): 1/1/0.5,
  then 2/3/1, then 5/10/2.5. The last stage matches the LES guidance.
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
  this comparison. All core mean differences are below thresholds:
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
  studied. The **Maximum reduction** card in the case form therefore
  carries a risk notice and **Literature-based** remains the default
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
| Radiation | `clear-sky`, RTM with reflections. | |
| Plants | PCM via static driver, `canopy_drag_coeff` = 0.15 (PALM default, 0.3 without a source before 6 December 2026), `plant_canopy_transpiration = .T.` (since 11 November 2026, external review E7). PCM requires a canopy (PCM0013). | |
| Comfort | BIO, `thermal_comfort = .T.`, outputs `bio_mrt*`, `bio_utci*`, `bio_perct*`. | |
| Output | The case sets output interval and averaging. LES can output terrain-following masks and 2 m and 10 m diagnostics. The effective output height follows the corresponding level and vertical grid. | Fixed xy slices may be empty in higher terrain. Surface mode prescribes air and wind, so diagnostics above the first level retain the initial profile values. [Analysis and height reference](eigene-physik.en.md#6-analysis) · [Namelist resolution](../../core/klimacheck_core/palm_parameter.py). |
| Georeferencing | `crs` variable with all attributes PALM reads (UTM 32N, EPSG:25832). `origin_x/y` from the scene's `origin_lat/lon`. `rotation_angle` modulo 360°. | PALM-meteo requires `crs`, and PALM reads the full set of attributes (`netcdf_data_input_mod.f90`, line 1004 onward). These are not real-world data. |

The experimental record describes the earlier output with 30-minute
averages and slices in the 1 m configuration. For a particular run,
use its namelist, time axis and actual output source.

## 8. Tool changes

The PALM code remains outside the repository (GPL). The repository
contains the corrections as patches. The two PALM-meteo corrections
are combined in `install/patches/palm_meteo_25.10.1_klimacheck.patch`
(GPL-3.0-or-later). `install/03_palm_meteo.sh` applies the patch and
keeps the originals as `.orig` files. The first individual patches are
under `~/dev/_palm_runs/patches/` on hal2.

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
3. **Both errors** are also present in PALM-meteo 2.8.2 (PyPI).
   The draft report to the developers is at
   `~/dev/_palm_runs/patches/ISSUE_palmmeteo_entwurf.md` and has not been filed.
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
     PALM source revision is 25.10.1, commit `d0c15822).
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
     `_synthetic_text`), the factor is 0 in obstacles and in the first
     adjacent cell, 0.5 in the second and 1 further away. At cell faces,
     take the minimum of the two neighbouring cells.
   - Off by default (runs with and without, section 11) and always on
     with an equal-width buffer. [DECISIONS (German)](../../DECISIONS.md),
     creu, 25 December 2026.

## 9. Warnings in the first run and their treatment

| Message | Meaning | Treatment |
| --- | --- | --- |
| PAC0203 | FFT length ny = 119 contains prime factor 17. | In `kc_tag_p1`, fft_y took 51 s and fft_x 31 s, about 20 s overhead out of 1144 s (2%). Rounding to 136 points would require 13% more cells. Between 112 and 132 there is no suitable alternative divisible by 4, so the warning was accepted with `FFT_RUNDUNG = False`. **Continuous buffer (creu, 24 December 2026):** In `kc_liebig_ist_v0_2_0_3` the north–south FFT length is prime (480 cells: 479, 488 cells: 487). In `MONITORING` (`_cpu.004`, `.006`, `.008`, `.009`) fft_y at 479 took about 20.5% of runtime and fft_x at 215 = 5 · 43 about 5.8%. General upward rounding would be too costly (296 → 344, +16%). For each axis the continuous buffer therefore takes the next favourable count after rounding up to `VIELFACHES` if it is no more than 6% larger (`domain.fft_punkte`, `FFT_ZUSCHLAG_MAX`, 480 → 496 and 216 stays). The staged buffer retains its rule. **Optional FFT adjustment (creu, 25 December 2026):** New LES recipes use `fft_anpassung` instead of the 6% rule, default smaller (next favourable length downward), allowing any integer count per axis, including odd counts. The difference is shared evenly between opposite sides (`domain.fft_zellen`, DECISIONS 25 December). In test `kc_test_lesschnell_t1_n2_konservativ` (264 × 456, old rule), fft_x of length 263 took roughly 28.4% of runtime. |
| STG0012 | Boundary layer in the driver reaches above the domain top and disturbances can grow. | Consequence of the shallow domain (sections 5 and 6.1). Monitor UMAX, WMAX and divergence. Raise the top if needed. |
| PAC0191 | DOM message when writing DATA_TOPO_SURF. | The source comment (`data_output_topo_and_surface_setup_mod.f90`, line 434) calls it a known spurious message. In `kc_tag_p1` the output file is absent. It contains display geometry only and the analysis does not use it. In `kc_ofl_v1` and `kc_tag_v1_ow` (11 November 2026), the NetCDF reason is “Parallel operation on file opened for non-parallel access”. The file is written in parallel and opened in nonparallel mode. Whether this follows from `netcdf_data_format` or from a NetCDF library without parallel I/O remains to be checked. |
| LSM0048 (abort) | z₀ of a natural surface ≥ 0.5 · z_mo, where z_mo is the first grid level above the surface. For dz = 1 m, z_mo = 0.5 m and the limit is 0.25 m (`land_surface_model_mod.f90`, lines 3868–3913). On 15 November 2026 every `opendata_steinmuehle` case stopped within seconds. Woody vegetation uses `vegetation_type` 16 with z₀ = 0.25 m, exactly at the limit (PALM checks ≥). Forest and tall grass types (4–8, 11, 14, 17, 18) would be well above. | **Project lead decision, 15 November 2026:** Set `allow_roughness_limitation = .T.` (PALM sets z₀ to 0.5 · z_mo) and report it. `fall_bauen.py` checks the same condition first (`palm_treiber.rauigkeit_begrenzt`) and writes each limit, surface type, count, previous and new z₀ to `palm_anpassungen` in `<fall>_fall.json` and to the log (“ACHTUNG Modellanpassung”). The interface shows it in the case list and in the results. At dz = 1 m the woody vegetation value stays 0.25 m. Tall vegetation cannot be represented through z₀ at 1 m spacing. Trees use canopy LAD. |
| SIGFPE `urban_surface_mod.f90:5097` (first spin-up step) | Green roof over a thin, highly conductive outer layer (Liebig: 110 cells over 1–2 cm steel, lambda 45). PALM couples greening directly to the outer roof layer (`usm_wall_heat_model`, lines 3733–3768). The coupling term is absent from the time-step rule (`usm_timestep`, lines 5326–5354), so the explicit calculation amplifies errors up to overflow in T⁴. Isolated with `usm_bisektion.py` (15 November 2026): u0 control aborts, u1 without green roof runs, u2 without glass roof aborts, u3 without both runs, u4 without custom building parameters (green roof over building-type defaults) runs. Follow-up `kc_liebig_test_b` (surface mode, 1 h spin-up, new case build) completes with the fix. | **Project lead decision, 15 November 2026 (option B):** When the outer layer under a green roof has lambda/thickness >100 W/(m²K), take thermal layers from the most common suitable roofing profile in the case domain. Suitable profiles avoid that outer layer condition and have no window fraction. Give precedence to profiles with at least one layer at λ ≤0.1 W/(m K). The selection follows site package clipping (`palm_treiber.gruendach_unterbau`) and is reported in `palm_anpassungen`. Applies to packages with custom building profiles. |

## 10. Measured runtime (`kc_tag_p1`)

- 136 × 120 × 56 points, 8 processes (2 × 4). 24 h spin-up and 30 min
  LES took 1144 s.
- Spin-up took 111 s. LES uses about 0.5 min runtime per model minute,
  or about 5 h for 08:00–18:00.
- Shares: prognostic equations 41%, pressure solver 16% (FFT x and y
  together 7%), turbulence generator 14%, spin-up 10% and LSM 4%.
- `dt_stg_call` can reduce turbulence generator cost (`stg_par.yml`).
  This was not yet tested.
