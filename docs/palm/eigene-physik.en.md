# KlimaCheck calculations and their evidence

[Deutsch](eigene-physik.md)

The tables list KlimaCheck's calculations, mappings and analysis procedures
along with the available evidence. Dated examples identify the revision
examined at the time. [Physical basis](../../SCIENCE.en.md) · [Weather data interface](../meteo-schnittstelle.en.md) · [PALM corrections](palm-source-corrections.en.md) · [References](../literatur/literatur.md).

The Exner and humidity equations in `antrieb.py` and `komfort.py` can be traced
to the PALM source. The annual soil temperature wave uses the first harmonic
of the annual series and a damping depth based on PALM's thermal conductivity
and heat capacity. The references in the forcing section document the variables
and approximations. The [material database (German)](../materialdatenbank.md)
records the provenance of material and layer values.

Categories are **assumption** (value not based on measurement or literature),
**method** (KlimaCheck calculation with a source), **mapping** (conversion to
PALM inputs) and **analysis** (calculation on PALM outputs).

## Equations and source locations

These equations describe the implemented calculation. The inventory below
adds provenance, parameter values and limitations.

| Quantity | Equation and application | Source locations |
| --- | --- | --- |
| Potential temperature and mixing ratio | Exner Π = (p/p₀)^(R_d/c_p). Θ = T_K / Π. Relative humidity and the Magnus saturation vapour pressure give e, then q = (R_d/R_v) · e/(p − e). New cases use the case pressure. The inverse is e = q·p/(R_d/R_v + q). | [Forcing and pressure](../../core/klimacheck_core/antrieb.py), [humidity conversion](../../core/klimacheck_core/komfort.py), [PALM source](../literatur/literatur.md#palm_src_docs_25_10) |
| Atmospheric profile | Θ_m applies up to and including z_i. Above it the profile is Θ₀ + γz. KlimaCheck sets z_i = max(Θ_m − Θ₀, 0)/γ. If Θ_m is below Θ₀, the value from the series is retained only at height zero. Observed T is converted to Θ first. | [Profile code](../../core/klimacheck_core/antrieb.py), [Holzworth](../literatur/literatur.md#holzworth1964), [LES method](methode-les-tagesgang.en.md#43-profiles-at-the-lateral-and-upper-boundaries-hourly) |
| Soil temperature | κ = λ/C, d = √(2κ/ω). The first harmonic of daily means gives T_m, amplitude A and time of maximum t_max. At depth z, T = T_m + A·exp(−z/d)·cos(ω(t − t_max) − z/d). Evaluated at the layer centres at spin-up start. | [Soil calculation](../../core/klimacheck_core/boden.py), [hand calculation test](../../core/tests/test_boden.py), [PALM soil model](../literatur/literatur.md#palm_src_docs_25_10) |
| HOSTRADA shortwave input | G(t) = (rsds(t) + rsds(t+1 h))/2. The direct fraction f = ΣB/Σ(B+D) comes from TRY in the same cell for the cloud-cover and solar-elevation class. Diffuse radiation is D = G·(1 − f). | [Calculation](../../core/klimacheck_core/hostrada.py), [HOSTRADA](../literatur/literatur.md#dwd_hostrada2024), [TRY manual](../literatur/literatur.md#bbsr2017try) |
| HOSTRADA downward longwave radiation | Dew point gives e₀ in kPa. Air temperature T₀ in K and e₀ give the numerical value w = 4650·e₀/T₀. Clear sky gives L_clr = 59.38 + 113.7·(T₀/273.16)^6 + 96.96·√(w/25). With c = clt/8, L = (1 − 0.84c)·L_clr + 0.84c·σT₀^4. The inventory below explains the interpretation of units. | [Calculation](../../core/klimacheck_core/hostrada.py), [hand calculation test](../../core/tests/test_hostrada.py), [Flerchinger et al., Tables 1 and 2](../literatur/literatur.md#flerchinger2009) |
| Wind height for UTCI | u₁₀ = u(z)·ln(10/z₀)/ln(z/z₀), with z₀ = 0.01 m. The analysis uses the height associated with the selected output and then bounds the 10 m wind for the UTCI calculation. | [Thermal comfort](../../core/klimacheck_core/komfort.py), [analysis data sources](../../web/klimacheck_web/ergebnisse.py), [PALM-BIO](../literatur/literatur.md#palm_src_docs_25_10) |

### Heat conduction for soil initialisation

KlimaCheck counts all valid `soil_type` cells in the prepared static driver,
including the buffer. A tie is resolved in favour of the lower type number.
The selected type gives the saturation m_sat from the PALM soil table. The
temperature calculation caps each of the eight moisture values at m_sat.
Their arithmetic mean is m. The volumetric heat capacity C and thermal
conductivity λ use the PALM equations:

- C = ρc_soil · (1 − m_sat) + ρc_water · m
- λ_sat = λ_matrix^(1 − m_sat) · λ_water^m
- Ke = 1 + log₁₀(max(0.1, m/m_sat))
- λ = λ_dry + Ke · (λ_sat − λ_dry)

The annual wave and manually referenced profile use a single damping depth
from λ/C across all layers in the case. PALM receives the eight entered
moisture values. It caps them during initialisation separately for each
surface and layer, and calculates conduction from local properties. The
thermal pavement layers use their own values. Sources are `boden.bodentyp`,
`boden.anfangszustand`, `boden.waermeleitung` and `land_surface_model_mod.f90`
(PALM 25.10.1, lines 204–210, 498–505, 3611–3627 and 3779–3797).
[PALM soil model](../literatur/literatur.md#palm_source25101)

## 1 Forcing

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| Daily T and RH (weather profile) | `core/klimacheck_core/antrieb.py` (`linearer_tagesgang`) | Linear between minimum and maximum, periodic across midnight. | KlimaCheck method (DECISIONS 11 November). | Clear sky without weather evolution. |
| Default hot day | `antrieb.py` (`SimpleForcing`) | 21/35 °C, 43/75%, 2 m/s from 180°, z₀ = 0.1 m. | Assumption (project lead, 11 November). Direction has no literature reference. | One idealised day. |
| Θ profile | `antrieb.py` (`_profile`) | Θ constant up to z_i = max(Θ_m − Θ₀, 0)/γ. Above it Θ₀ + γz, with γ = 0.0033 K/m. | KlimaCheck applies the intersection method of [Holzworth 1964](../literatur/literatur.md#holzworth1964) to the linear profile and restricts it to nonnegative heights. | T at 2 m represents mixed-layer temperature. |
| Θ from T | `antrieb.py` (`exner`, `theta_aus_t`, `druck_hoehe`) | Θ = T·(1000 hPa/p)^(287/1005) at case surface pressure. Ideal day 1000 hPa. For measured forcing, the mean over spin-up and the window (`fall_bauen.main`). | PALM `exner_function` and `barometric_formula` (DECISIONS 21 December, S0-1/S0-2). | One pressure per case. |
| Humidity profile | `antrieb.py` (`magnus`, `mischungsverhaeltnis`, `_profile`), and `reihenprofile` (`q_druck`) for measured forcing. | Mixing ratio constant with height, Magnus with PALM constants. All modes use case pressure, including measured LES from Block A, 23 December 2026 (`druck.q` = `p_boden` in `fall.json`). Older measured LES used hourly pressure. The profile view shows q as calculated. | Method (PALM `magnus_0d`, DECISIONS 21 December, S0-2). | No vertical humidity stratification. |
| Wind profile | `antrieb.py` (`windform`, `wind_in_10m`, `_profile`). For surface and RANS, `windprofil_namelist`, `fall_bauen.windprofil_text`, `fall_bauen.P3D_PROFILE`. | Logarithmic through the reference-height wind, zero below z₀ and constant from 200 m. The reference height is the measured wind height in `messhoehen_m.wind` or 10 m (`SimpleForcing.wind_hoehe_m`, `wind_in_10m`). Surface and RANS use `u_profile`/`v_profile`/`uv_heights` with `uv_heights(1) = 0` (PALM `check_parameters.f90:654–703`, warning PAC0060). | Method (DECISIONS S0-6, data reference (6) on 22 December 2026 for measurement height). | Assumes neutral stratification. The minimum wind applies at measurement height. |
| Morning profile for measured forcing | `antrieb.py` (`reihenprofile`) | Θ₀ is Θ of the minimum T in the previous 24 h at case pressure. | Assumption. | |
| Spin-up air | `antrieb.py` (`vorlauf_fenster_h`, `vorlauf_stunden`, `vorlauf_luft`), `fall_bauen.P3D_PROFILE` (`spinup_pt_mean`, `spinup_pt_amplitude`), `fall_bauen.main`, `fallrezept.VORGABEN`, `fallrezept.vorlauf_verfahren`. | Mean and amplitude in Θ from start − max(24 h, spin-up duration) through start, inclusive. Spin-up defaults to 24 h in all modes (S0-8). `extreme` matches Tmin/Tmax, `wettergang` fits least squares. The defaults are `wettergang` for a series and `extreme` for an ideal day. PALM uses cos(zenith) delayed by 1 h and resets pt, u and v after spin-up (`time_integration_spinup.f90:556–559`). | Method (DECISIONS 21 December, S0-4). | PALM determines the form. Maximum roughly 1 h after solar noon. |
| Weather station values | `station_antrieb.py`, `antrieb.reihenprofile` | Adjacent hourly means give the value on the hour. The station adapter requires a fixed direction when direction values are absent. LES uses hourly directions where available after converting to the model frame. | [Time reference, measurement heights and provenance](../meteo-schnittstelle.en.md) | Consult the recipe for the station's relation to the site. |
| Observed radiation | `station_antrieb.zur_vollen_stunde`, `station_antrieb.main`, `antrieb.reihe_laden`, `antrieb.strahlung_rechenwerte`, `antrieb.strahlung_reihe` | Direct = global − diffuse, on the horizontal. PALM `external` interpolates linearly between hourly values. Spin-up uses clear sky. | Method using DWD quantities. | Measured radiation is not applied during spin-up. |
| Radiation limits | `antrieb.py` (`strahlung_rechenwerte` in `reihe_laden`, `strahlung_pruefen`, `diffus_einstufen`), `reihen_import.py` (`sw_dir_begrenzt`, `strahlung_obergrenzen`, `mu0_max`) | Used global = max(global, 0), diffuse = min(max(diffuse, 0), global), for all series and modes. The record, saved input series and raw CSV retain observed values. `sw_dir` comes from the bounded values. Upload rejects global or diffuse below −4 W/m² and over BSRN limits (global ≤ Sa·1.5·µ₀^1.2 + 100, diffuse ≤ Sa·0.95·µ₀^1.2 + 50, Sa = 1368 W/m² · 1.034, µ₀ largest cosine of the zenith angle within ±1 h). Diffuse above global is classified only (zenith <75°: <1.05, 75° through <93°: <1.10 for global >50 W/m²). | PALM calculates direct = global − diffuse with no lower bound (`radiation_model_mod.f90`, `radiation_external`). Limits from [long_dutton2002_bsrn_qc](../literatur/literatur.md#long_dutton2002_bsrn_qc). Sa from PALM `solar_constant` (`basic_constants_and_equations_mod.f90`). | Classification is applied to hourly values (BSRN does not specify an averaging interval). Classifying differences up to 5 W/m² as minimal is a project assumption. |
| Location and cell | `standort.py` (`lage_aus_paket`, `zelle_3034`, `zelle_aus_lage`, `ecke_wgs84`), `palm_treiber.py` (`pids_felder`), `fall_bauen.py` (`paket_static`, `reihe_zuordnung`) | Domain centre is the transform of `gebaeude_hoehe_m.tif` · (W/2, H/2) for the solar window and cell. Cells are 1 km in EPSG:3034 with centres at …500 m. A boundary point goes to the eastern or northern cell. `origin_lat`/`origin_lon` and namelist use the bottom-left corner. Only custom series may be labelled off-site when their cell differs. TRY and HOSTRADA must use the case cell (`msg.forcing.series_cell_mismatch`). | Mapping (DECISIONS, data reference (3), (6), PALM `netcdf_data_input_mod.f90:454`, `check_parameters.f90:764–767`). | One cell per case, selected at the domain centre. |
| HOSTRADA forcing | `core/klimacheck_core/hostrada.py` (`zellwerte`), `site/gemeinsam/scripts/reihe_bauen.py` (`hostrada_bauen`) | Instantaneous values on the UTC hour: t_c = tas, rh = hurs, wind = sfcWind at 10 m (English dataset abstract, `hostrada.WIND_HOEHE_M`, `--wind-hoehe` to override), richtung = sfcWind_direction, p_hpa = ps (hPa despite the “Pa” units attribute). tas already includes uhi. | Method (DECISIONS data reference (4), (5)), [dwd_hostrada2024](../literatur/literatur.md#dwd_hostrada2024). | 1 km cell data in place of a local measurement. |
| HOSTRADA radiation | `hostrada.py` (`global_um_stunde`, `direktanteil_tabelle`, `diffus`, `gegenstrahlung`) | `rsds(t)` is the mean over [t − 1 h, t), despite incorrect file `time_bnds`. sw_global(t) = (rsds(t) + rsds(t + 1 h))/2. “Version 2” uses sw_dif = sw_global·(1 − direct fraction), with direct fraction ΣB/Σ(B + D) from TRY2015 for the same cell and class N × solar elevation (previous hour midpoint, <10°, 10–30°, ≥30°, default `n_sonnenhoehe`, project lead 22 December 2026, `n` as override). Energy-weighted class value (project lead, 22 December 2026): For class k and hours i, f_k = ΣB_i/ΣG_i and G_i = B_i + D_i, so ΣG_i·(1 − f_k) = ΣG_i − f_k·ΣG_i = ΣG_i − ΣB_i = ΣD_i. Total class diffuse radiation is conserved. The unweighted mean f̄_k = (1/n)·Σ(B_i/G_i) does this only if B_i/G_i is independent of G_i. In the TRY, f̄_k is lower than ΣB/ΣG in all 27 classes (B/G rises with G), so it overestimates D. Cross-validation (`scripts/direktanteil_pruefen.py`, full-year TRY2015 in the Liebig cell, even versus odd days, 4543 hours, mean D 124.4 W/m², run of 22 December 2026) gave RMSE/bias of D in W/m², energy-weighted versus unweighted: constant 82.3/0.0 vs 123.6/+47.0, N 47.8/+0.5 vs 64.9/+22.6, N × 3 classes 45.1/+0.6 vs 48.8/+8.7. Smallest class 37 h. The script outputs the class table. Structure follows [bbsr2017try](../literatur/literatur.md#bbsr2017try), section 4.6.2. Downward longwave radiation follows [flerchinger2009](../literatur/literatur.md#flerchinger2009), Tables 1 and 2: Dilley and O'Brien for clear sky, Unsworth and Monteith with c = clt/8, eo from tdew (Magnus as in PALM), σ as in PALM. Use w = 4650·eo/To as printed. The Table 1 footnote labels w in cm, but the numerical value with eo in kPa and To in K corresponds to mm or kg/m². The printed formula gives plausible values at 20 °C and 10 °C dew point: Lclr ≈318 W/m² and εclr ≈0.76 (260 W/m² and 0.62 if read as cm). Compared with DWD's TRY downward longwave for N = 0 in the Liebig cell, bias is +13.6 instead of −36.3 W/m². The original Dilley and O'Brien (1998) was not consulted (project lead, 22 December 2026). TRY manual Eq. 4.10 is not used. TRY confirms ea in Pa, but the coefficients cannot be reproduced (fitted a ≈0.61–0.63 and b ≈0.12–0.14; manual equation gives +18 to +21 W/m² versus DWD's TRY longwave for N = 0), plausibly because DWD calculates SDLcs from COSMO-CLM values (TRY manual Eq. 4.11). | Project derivation (direct fraction), literature (longwave), DECISIONS data reference (5). | Direct fraction from a representative year rather than the individual hour. Compared with DWD-calculated TRY only. Measurement comparison awaits Gießen. SARAH-3 diffuse input is planned. |
| Water temperature without measurements | `antrieb.py` (`wasser_annahme`, `wasser_tagesmittel`), `fall_bauen.main` when temperature is unspecified. | Value by meteorological season instead of PALM's 283 K default. | Assumption (decision of 5 December). | |
| Initial soil values | `core/klimacheck_core/boden.py`, `fall_bauen.boden_anfang`, `fall_bauen.main`, `antrieb.py` (`_synthetic_text`), `fallrezept.py` (`_bodenquellen`, annual data checksums). | At spin-up start, T(z, t) = Tm + A·e^(−z/d)·cos(ω(t − t_max) − z/d) from the annual series for the case soil source (HOSTRADA, TRY or observations complemented with HOSTRADA, 12 months ending with the month of spin-up start). κ = λ/C follows PALM (`land_surface_model_mod.f90:3788–3797`, `soil_pars`:498–505) for the most common soil class and case moisture. For a justified manual value, T(z) = T_deep + (T_top − T_deep)·exp(−z/d). T_deep is the deep boundary and T_top is the mean of the first 24 hourly values in the fitting window. The ideal day uses Potsdam monthly means at 2 m for all layers and the boundary ([heissler2021](../literatur/literatur.md#heissler2021), Table B-9, p. 193). Default initial moisture 0.25 m³/m³. LES driver has eight values at layer centres. | DECISIONS S0-5, data reference (7). Moisture placeholder from DECISIONS 15 November. Per-layer research settings take precedence. | Soil surface follows the annual air-temperature wave without a phase shift. One wave also applies under pavements. `deep_soil_temperature_c` has no effect in LES, where the bottom layer sets the boundary (`land_surface_model_mod.f90:3589`). Spin-up retains the initial moisture. |
| Solar elevation and LES window | `antrieb.py` (`cos_zenit`, `sonnenhoehe`, `rechenbeginn`, `les_fenster`), `fall_bauen.main` (`rechenbeginn`). | PALM's equation without the equation of time. The LES and RANS windows start at 00:00 local time (project lead, 22 December 2026). The end is the last minute above the configured elevation, rounded up to the next whole hour. Surface-mode spin-up ends there. Default solar elevation is 1.5° from PALM `min_stable_coszen` (`radiation_model_mod.f90`, line 451). | PALM method. Window in DECISIONS 21 December, S0-9 (superseding 30° from 11 November, start superseded on 22 December). | Error in actual solar elevation due to the equation of time. |
| Rotated grid | `fall_bauen.main` (`drehung_grad`), `antrieb.richtung_modellrahmen` | Wind direction converted into the model frame. | Mapping. | |

## 2 Grid and domain

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| `turbulence_closure` (LES) | `palm_parameter.FELDER`, `fall_bauen.P3D`, `fall_bauen.P3D_PROFILE`, parameter help. | Default `1.5-order`, optional `1.5-order-dai`. | Dai closure [dai2021](../literatur/literatur.md#dai2021): the Deardorff (1980) mixing length is replaced by 1/λ = 1/(κz) + 1/L_b (D80-R), tested on stable GABLS1 with DALES and PALM at 1–12.5 m. | Stable boundary-layer sensitivity in PALM: [maronga2021](../literatur/literatur.md#maronga2021) (GABLS1, 12.5 to 1 m). The SGS options, including D80-R, do not fully remove grid dependence. |
| Vertical grid | `domain.vertikales_gitter` and `palm_parameter.FELDER`. | Stretching begins no lower than 20 m. The builder takes the larger of 20 m and h_max + relief + fine buffer (default 5 m) and rounds up to a multiple of dz. Default factor 1.08 up to 4 m maximum layer thickness. Target height is at least 7.5 · h_max + relief, the case minimum height, and four initial layer thicknesses above stretching start. The builder rounds the layer count up to a multiple of eight. | [Zheng et al. (2021)](../literatur/literatur.md#zheng2021les) · [Case builder](../../core/klimacheck_core/domain.py) | The builder checks prepared vertical levels. PALM-meteo also checks the free region above the surface layer. |
| Buffer | `fall_bauen.main`, `paket_static`, `domain.puffer_stetig`, `puffer_gleichmaessig`, `fft_zellen`. | Short grass at the edge. Width follows the wind rule or the equal-width choice. For LES the recipe controls FFT adjustment. | [Buffer rules](methode-les-tagesgang.en.md#63-buffer) · [FFT adjustment](methode-les-tagesgang.en.md#64-grid-point-counts) | Homogeneous edge surface. The build record includes width and direction. |

## 3 Surfaces and materials

Material values and layers come from the material database and bound package
definitions. Granite carriageway, granite parking bays and the three canopy
density classes use literature-based project values with references. The
historical prefix `annahme:` is part of the ID. The record, its source and
the revision selected by the case builder determine the values used.
[Material database (German)](../materialdatenbank.md) · [Granite paving](granit-fahrbahn.en.md).

The documented source priority is a rule for maintaining definitions.
The case builder uses the selected, bound material definitions; it does
not search for a different literature source during a simulation. In the
editor, a user definition fully replaces the system definition with the
same identifier. Previously saved assignments retain their bound definition.
[Material editor (German)](../../spec/materialeditor.md).

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| Building albedo | `palm_treiber.albedo_typ`, `parameterfelder` | Closest PALM albedo type. | Mapping, deviations in report. | Rounding to 42 types. |
| Façade greening | `palm_treiber.begruenung` | Wall, window and greening fractions add to 1. The window fraction comes from the custom building profile or PALM's default. | Mapping (PALM window fractions). | Greening is limited to the area outside windows. |
| Green roof over a metal roof | `palm_treiber.gruendach_unterbau`, `parameterfelder` | Thermal layers from the most common suitable roof profile in the case domain, giving precedence to insulated profiles. | Decision of 15 November (option B). | Replacement recorded in `palm_anpassungen`. Roof albedo type, emissivity and roughness length retain their values. |
| Pavement without custom layers | `palm_treiber.unterbau_ergaenzen` | Once a driver contains custom pavement layers, other cells without layer values are filled from their PALM type defaults. | [Material database (German)](../materialdatenbank.md) | The driver report gives the number of completed cells. |
| Catalogue paving with custom PALM values | `palm_treiber.pids_felder` | For example, sand uses albedo type “desert, sandy”. | Mapping. | |
| Default pavement | `gpkg_anlegen.anlegen`, `modellkarte_aktualisieren.effective_and_report`, `standortpaket_exportieren.exportieren`, `palm_treiber.pids_felder`. | Mapping marks unidentified surfaces with the default pavement code. The GeoPackage also contains optical attributes for mapping. The ground raster stores the code, which the builder resolves from the catalogue and material definitions. | [Material database (German)](../materialdatenbank.md) · [Export](../../site/gemeinsam/scripts/standortpaket_exportieren.py) | The unchecked flag concerns the mapping and on-site identification. |
| Roughness | `palm_treiber.rauigkeit_begrenzt`, namelist templates `fall_bauen.P3D` and `fall_bauen.P3D_PROFILE`. | PALM bounds z₀ (`allow_roughness_limitation = .T.`). KlimaCheck reports the limit for each case. | PALM, decision of 15 November. | |
| Hedges (Liebig rebuild) | `hecken.pocock_lai`, `heckenbreite`, `hecken_lad`, `palm_liebig_neuaufbau.hecken`. | Mask and height from the package (`veg_typ == 2`, `veg_hoehe_m.tif`). LAI from [Pocock et al. 2010](../literatur/literatur.md#pocock2010), Table 3, class `hecke_neu`, coefficients from `materialdatenbank.json` (`regeln/pocock_lai`), clamped to domain of the relation. LAD = max(LAI, 0)/h. Width = shorter contiguous run of equal-height hedge cells along row or column × cell size. | Method (DECISIONS 22 December). | Width estimated from the raster. |
| MOF leaf litter | `mof_laubstreu.py` (removed 29 December 2026). | PALM default “bare soil, medium”. | Mapping. | Litter has no separate model. |

The Pocock relations in the material database are not automatically applied
to every vegetation surface. New hedges and hedges with a changed height
use `hecke_neu` when the input package has its own `veg_lad`; unchanged hedges
retain their value. Without that field, the hedge LAD of 2.0 m²/m³ remains
an assumption. When distributing custom hedge LAD across whole vertical
layers, the driver preserves the leaf area index. The Liebig rebuild calls
the hedge relation explicitly.

For each PALM tree parameter, the intervention takes precedence over a cited
library value and then the palm_csd default. Literature-derived library LAI
values are stored per genus; a different stem diameter does not recalculate
them. An explicitly specified LAI takes precedence. Parameter trees instead
use their density class and crown geometry.
[Material rules and limits (German)](../materialdatenbank.md#regeln-für-materialwerte).

For roof and façade surfaces PALM uses the greening type of the corresponding
building column. During initialisation it overrides the LAI of 1.5 from the
building table. The extensive branch uses 2 at 0.20 m of substrate, and the
intensive branch 4 at 0.80 m. PALM sets substrate hydraulic defaults once per
process using its first building face. When green roofs are exclusively
extensive and there is no façade greening, the builder sets the extensive type
in all building cells. If extensive roofs are combined with intensive roofs
or façade greening, the run report notes the dependence on the first face
(DECISIONS 28 December 2026, B3 and B8, `urban_surface_mod.f90` 2104–2173,
2497–2500, 2597–2602 and 6640–6645).
[PALM 25.10.1 source](../literatur/literatur.md#palm_source25101)

## 4 Vegetation

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| Cell vegetation (legacy) | `vegetation.lad_bad_feld` | Tree LAD 1.0 m²/m³ from 40% of its height, hedge LAD 2.0 m²/m³. | Assumptions without measurements. | |
| Parameterised tree | `vegetation.lad_bad_feld` and the canopy density classes in the material catalogue. | Rotational ellipsoid for the crown. LAD follows the selected canopy density class. If no layer centre samples the crown, the nearest free layer receives the class density times the unobstructed crown length in that column divided by layer thickness. Roof trees use the roof height at the stem once. | [Material database and evidence (German)](../materialdatenbank.md) | Simplified crown geometry. The class record identifies its evidence. |
| PALM tree | `palm_baum.aufgeloest`, `lad_bad` | `palm_csd` tree generator. Precedence: intervention, documented tree library, `palm_csd` default. | PALM. | |
| Tree proposal from DSM | `dom_baum.vorschlag` | Thresholds of 2 m height, 3 m² area and 95th percentile. | Assumptions. | |
| Overlap and terrain | `vegetation.lad_bad_feld`, `kronenvolumen.lagen_ueber_grund`, `palm_treiber.pids_felder`. | The tree adapter takes the maximum of overlapping crowns per cell and layer. Resolved crown volumes give layer values directly over local ground. The static driver retains this terrain reference and assigns the vertical positions in building columns. | [Site package, resolved crown volumes (German)](../../spec/standortpaket.md#aufgeloeste-kronenvolumen), DECISIONS 28 December 2026 (B5). | Overlapping crowns are combined by maximum rather than sum. |
| Canopy drag | `fall_bauen.P3D`, `fall_bauen.P3D_PROFILE`, `palm_parameter.FELDER`. | `canopy_drag_coeff` = 0.15. | PALM default (decision of 6 December, previous value 0.3 without a source). | Species-dependent according to PALM documentation. |
| Canopy transpiration | Namelist templates `fall_bauen.P3D` and `fall_bauen.P3D_PROFILE`. | `plant_canopy_transpiration = .T.` | Decision of 11 November (external review E7). | Fixed soil moisture, see section 7. |

## 5 Surface mode

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| Calculation | Template `fall_bauen.P3D_PROFILE` (`spinup_time`, `spinup_pt_mean`, `spinup_pt_amplitude`). | PALM spin-up with Θ = mean + amplitude · cos(zenith), solar position delayed by one hour. Uniform q averaged over hourly values derived from the linear daily cycles of temperature and humidity at case pressure. | PALM spin-up. | No flow or air exchange. |
| Wind for UTCI | `ergebnisse._ofl_wind`, `ergebnisse._utci_oberflaeche`. | 10 m wind is in the build record. The reader uses a documented fallback for older cases without it. | `antrieb.wind_10m` in build record, fallback `OFL_WIND_ANNAHME_MS`. | Spatially uniform wind in surface mode. |
| Fill values above terrain | `ergebnisse.homogen`, `ergebnisse._utci_oberflaeche`. | Median of valid cells. | Mapping (homogeneous air in spin-up). | |

## 6 Analysis

| Item | Source location | Method or value | Provenance | Limitation |
| --- | --- | --- | --- | --- |
| UTCI | `komfort.utci`, `ergebnisse._utci_les`, `ergebnisse._utci_oberflaeche`. | Polynomial of [Bröde et al. 2012](../literatur/literatur.md#broede2012) via `pythermalcomfort` ([Tartarini and Schiavon 2020](../literatur/literatur.md#tartarini2020)). | Method. | |
| Air temperature | `komfort.lufttemperatur`, `ergebnisse.bodendruck`, `ergebnisse._utci_les`. | T = Θ·Exner(p(z)) − 273.15, p(z) hydrostatic from case surface pressure (`ergebnisse.bodendruck`). | PALM method (DECISIONS 21 December, S0-3). | Cases with no pressure record before S0 retain Θ − 0.0098 K/m · z as in PALM-BIO. |
| Wind for UTCI | `ergebnisse._maske` and `_utci_les`, `komfort.wind_auf_10m`, `komfort.utci`. | The LES analysis uses the terrain-following mask first, then 2 m and 10 m diagnostics, then the fixed xy plane near 1.5 m. Wind from components is the Euclidean magnitude. Height conversion and limits follow the UTCI rule above. | [Comfort calculation](../../core/klimacheck_core/komfort.py) · [PALM-BIO](../literatur/literatur.md#palm_src_docs_25_10), comparison E1. | The effective output height depends on source and grid. |
| Relative humidity | `komfort.rh_aus_q`, `druck_aus_t`, `ergebnisse._utci_les`. | From q at the air temperature's p(z). For the `qv_2m` and `ta_2m` diagnostics, use the pressure at 2 m calculated from `ta_2m` and case surface pressure (`druck_aus_t`, since Block A, 23 December 2026). | Method (S0-3). | Pre-S0 cases use 1000 hPa. |
| Sunshine hours | `ergebnisse.sonnenstunden_daten`, `ergebnisse._schrittweiten_s`. | DNI = value/sin(h) > 120 W/m². Below 3° there is no sunshine. Each output counts at most the interval set by `dt_data_output`. If this is missing, use the median positive spacing or the existing 1800 s fallback for a single output. Duplicate timestamps count once. | Threshold from [WMO-No. 8](../literatur/literatur.md#wmo_no8_2024), section 8.1.1 p. 336 and Eq. 8.3 p. 340 (“exceeds”, >). The 3° calculation limit comes from Annex 8.B p. 349 (h < 3° → SD = 0). [WMDR](../literatur/literatur.md#wmo_wmdr_sunshine) uses “equal to or more than”. KlimaCheck follows WMO-No. 8. | The map counts only the overlap with the last 24 hours. The curve covers the whole run. |
| T_mrt and direct sun per column | `ergebnisse.mrt_spalten`, `ergebnisse.inswdir_spalten`. | Maximum of valid values per column. | Mapping. | |
| Wind direction map from output | Map design (DECISIONS 7 December), independent of the LES forcing rotating each hour. | From `u_av` and `v_av` at cell centre: atan2(u, v) · 180/π + 180 in meteorological convention (direction from which the wind blows), as in PALM `diagnostic_output_quantities_mod.f90` lines 1348–1352. | PALM equation. PALM output `wdir` stops with SIGFPE (DECISIONS 7 December). | Missing value for u = v = 0. Grid rotation `drehung_grad`. |

**Humidity diagnostic at 2 m.** The interpolation branch of
`calc_2m_mixing_ratio` in PALM 25.10.1 multiplies the distance above the lower
level by the layer spacing Δz. Linear interpolation divides by Δz. Both
factors agree numerically for 1 m spacing. For other spacings, `qv_2m` can
differ. The case-local PALM source divides by Δz for new LES output.
KlimaCheck reads the stored `qv_2m` when UTCI falls back to the 2 m and 10 m
diagnostics. The terrain-following mask supplies its own humidity from
`q`. See `calc_2m_mixing_ratio` in `diagnostic_output_quantities_mod.f90`
in PALM revision `d0c15822` and `ergebnisse._utci_les`.
[Correction, numerical example and recalculation](palm-source-corrections.en.md#4-humidity-at-2-m)

## 7 PALM limitations retained by KlimaCheck

| Limitation | Source location in PALM 25.10.1 | Effect | Treatment |
| --- | --- | --- | --- |
| Canopy transpiration with fixed soil moisture | `plant_canopy_model_mod.f90` lines 331–336, 400–407, called by `radiation_model_mod.f90` lines 5789, 9568, 10562. | `m_soil` 0.4, `m_wilt` 0.01 and `m_sat` 0.51 are `PARAMETER`. Water stress factor f4 ≈0.92, so trees transpire almost without stress. Measured soil moisture affects LSM surfaces (herbaceous vegetation, litter, bare soil, soil heat), while canopies use the fixed value. The source comment says “needs to adjust or take from LSM”. | Limitation recorded in the run report. Coupling to LSM soil moisture is planned as a further PALM change (decision of 6 December). |
| Rain requires cloud physics | `land_surface_model_mod.f90` line 1984 onward. | Precipitation comes only from the bulk model's `prr`. | Precipitation is outside the documented forcing workflow. |
| BIO not used during spin-up | `time_integration.f90` lines 1334, 1537. | PALM does not yield UTCI in surface mode. | Calculate UTCI during analysis (section 6). |
| Output list limit | `modules.f90` line 609. | At most 500 entries in `data_output`. | Output catalogue (ADR 0006). |
| Missing values in topography | `data_output_3d.f90` lines 764–779. | 3D fields are empty inside building and soil cells. | Analyse by column. |

PALM sources: [PALM source code and documentation](../literatur/literatur.md#palm_src_docs_25_10).
