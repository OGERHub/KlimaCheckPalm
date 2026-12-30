# KlimaCheck calculations and their evidence

[Deutsch: vollständiges Verfahrensinventar](eigene-physik.md) · [Science](../../SCIENCE.en.md)

This guide follows the equations used in the code and links them to the
sources and case records. The German inventory also records historical
examples, parameter decisions and detailed source locations.

## Air profiles and pressure

- **Temperature.** Exner Π = (p/p₀)^(R_d/c_p). Potential temperature
  Θ = T_K / Π and air temperature T_K = Θ·Π. For diagnostics above the
  surface, the hydrostatic pressure is computed from the case surface
  pressure, reference temperature and height. Archived cases without a
  pressure record have a separate documented fallback.
- **Humidity.** Relative humidity and the Magnus saturation pressure give
  vapour pressure e. The mixing ratio is q = (R_d/R_v)·e/(p−e), with inverse
  e = q·p/(R_d/R_v+q). New case profiles use the case pressure. The result
  reader uses the pressure at the evaluation height for humidity recovery.
- **Mixed layer.** Θ equals Θ_m through z_i = max(Θ_m−Θ₀, 0)/γ and follows
  Θ₀+γz above that height. When Θ_m is below Θ₀, only the value at zero
  height comes from the weather series. KlimaCheck applies Holzworth's
  intersection method to the selected linear profile with a lower limit of
  zero for the intersection height.
- **Wind.** The logarithmic profile passes through the given wind at the
  reference height and stays constant above its configured top. The case
  rotates meteorological directions into the model grid. LES can use
  hourly directions. Surface and RANS cases use a fixed direction and apply
  their minimum-wind rule to the case copy.
- **Spin-up air.** The case supplies PALM with a mean and amplitude in
  potential temperature. The available methods match extremes or fit the
  documented sun-shaped reference curve to the preceding weather window.

[Profile and pressure functions](../../core/klimacheck_core/antrieb.py) ·
[Temperature and humidity recovery](../../core/klimacheck_core/komfort.py) ·
[PALM sources](../literatur/literatur.md#palm_src_docs_25_10) ·
[Holzworth (1964)](../literatur/literatur.md#holzworth1964).

## Soil temperature

The first harmonic of daily temperatures gives the mean T_m, amplitude A
and phase t_max. With κ = λ/C and d = √(2κ/ω), the initial temperature at
depth z is T_m + A·exp(−z/d)·cos(ω(t−t_max)−z/d). The calculation uses the
midpoints of the soil layers at the start of spin-up. For this initial
temperature profile, KlimaCheck selects the most frequent soil type in the
static driver, including buffer cells. It caps each of the eight moisture
values at that type's saturation and takes their arithmetic mean. It uses
the PALM conductivity and heat-capacity formulas with that mean to calculate
one damping depth for the case. The PALM inputs retain the supplied layer
values. PALM limits moisture by surface and layer during initialisation and
uses the local soil properties or the pavement layer properties for heat
conduction.
The measured-data path can supplement missing months with HOSTRADA under
the documented selection rules. With the manual option, the exponential
temperature profile approaches the supplied deep value as depth increases.
Its surface value uses the first 24 hourly temperatures of the spin-up air
fitting window. This window can begin before spin-up itself.
The idealised day uses the documented Potsdam monthly substitute.

[Soil implementation](../../core/klimacheck_core/boden.py) ·
[Analytical and source selection tests](../../core/tests/test_boden.py) ·
[PALM soil model](../literatur/literatur.md#palm_src_docs_25_10) ·
[Source and hand-value selection (German)](antrieb-wege.md#24-initialisierung-in-klimacheck-heute).

## Radiation inputs

Measured global and diffuse shortwave radiation are bounded for calculation.
Global irradiance is at least zero, diffuse irradiance is between zero and
global, and horizontal direct irradiance is their difference. Raw values and
the quality checks remain documented.

For HOSTRADA, G(t) = (rsds(t) + rsds(t+1 h))/2. In each class of cloud cover
and solar elevation, f = ΣB/Σ(B+D) in the TRY for the same grid cell.
Diffuse irradiance is D = G·(1−f). Longwave irradiance combines a clear-sky
expression with a cloud correction. For air temperature T₀ in K and vapour
pressure e₀ in kPa from dew point, w = 4650·e₀/T₀ is the numeric value used
in L_clr = 59.38 + 113.7·(T₀/273.16)^6 + 96.96·√(w/25). With cloud fraction
c = clt/8, L = (1−0.84c)·L_clr + 0.84c·σT₀^4. The German inventory explains
the reading of the units in the published expression.

[Weather interface](../meteo-schnittstelle.en.md) ·
[HOSTRADA implementation](../../core/klimacheck_core/hostrada.py) ·
[Flerchinger et al., Tables 1 and 2](../literatur/literatur.md#flerchinger2009) ·
[TRY handbook](../literatur/literatur.md#bbsr2017try) ·
[BSRN checks](../literatur/literatur.md#long_dutton2002_bsrn_qc).

## Grid and buffer

The vertical grid uses the greater of the case's tallest object and its common
scenario height parameter. The case builder adds terrain relief and a fine-grid
buffer to this height. Stretching starts at 20 m or at the calculated height,
whichever is higher, rounded up to a multiple of the base layer thickness.
The domain top also respects the case's minimum height.
The case builder rounds the number of layers up to a multiple of eight. PALM-meteo
separately checks the clearance above the surface canopy. The comparison tools
check the actual grid. The buffer
adds a homogeneous short-grass surface outside the mapped area used in
the calculation. The surface mode uses a short strip with a minimum
distance to the evaluation area. For LES the case records the selected
wind-dependent or uniform buffer and the FFT adjustment. These controls
affect the domain that PALM solves.

[Grid and buffer implementation](../../core/klimacheck_core/domain.py) ·
[LES method, domain section (German)](methode-les-tagesgang.md#6-domain).

## Materials and vegetation

The material catalogue resolves surface and vegetation codes to documented
database entries or PALM types. Case packages bind their material and layer
definitions. The static driver records the values sent to PALM. The granite
roadway and parking bay albedos come from the Kotthaus literature values.
Earlier photographic estimates are historical.

For a green roof over a highly conductive outer layer, the static driver
substitutes the thermal roof layers. It selects the most frequent suitable
roof assembly in the case domain, giving priority to insulated assemblies.
The original roof's albedo type, emissivity and roughness length are retained.
The case metadata records the substituted assembly under `palm_anpassungen`.
If the driver includes
custom pavement layers, it also fills otherwise empty pavement layer profiles
from the PALM defaults for each pavement type.

Vegetation can use legacy cell rules, parameterised trees or the PALM
`palm_csd` canopy model. Parameterised crowns use documented density classes
and idealised geometry. PALM trees use their resolved species and geometry
parameters. For hedges, KlimaCheck derives leaf area from the documented
Pocock relationship and maps it to the model layers. Resolved canopy
volumes keep their layer positions above local ground in the static driver.
PALM accounts for terrain when placing them on its vertical grid. The
adapter accounts for building layers separately. PALM uses the greening
type of the building column for both roofs and façades. During initialisation
it overwrites the leaf area index of 1.5 from the building table. Its extensive
branch uses 2 and a substrate depth of 0.20 m. Its intensive branch uses 4 and
0.80 m. The first building surface of each process sets the default hydraulic
substrate values for that process. With extensive roofs alone, the case builder
assigns the extensive type to all building columns. When extensive roofs are
combined with intensive roofs or façade greening, the run report flags the
dependence on the first surface.

[Material and layer definitions](../../core/klimacheck_core/materialprofile.py) ·
[Granite values](granit-fahrbahn.en.md) ·
[Vegetation implementation](../../core/klimacheck_core/vegetation.py) ·
[Hedge calculation](../../core/klimacheck_core/hecken.py) ·
[Pocock et al. (2010)](../literatur/literatur.md#pocock2010) ·
[PALM limits and their sources (German)](eigene-physik.md#7-palm-grenzen-die-klimacheck-übernimmt).

## Thermal comfort and sunshine

KlimaCheck computes UTCI with the operational polynomial using air
temperature, humidity, mean radiant temperature and wind in 10 m. In LES,
the output reader prefers the terrain-following mask, then the 2-m/10-m
diagnostics and then a fixed slice near 1.5 m. When wind is derived from
components it uses their Euclidean magnitude. The conversion from height z
uses u₁₀ = u(z)·ln(10/z₀)/ln(z/z₀), with z₀ = 0.01 m. The 10-m wind input
is bounded to 0.5–17 m/s for the UTCI calculation. The surface mode uses
the prescribed air and the 10-m wind recorded for the case.
[Comfort functions](../../core/klimacheck_core/komfort.py) ·
[Output reader](../../web/klimacheck_web/ergebnisse.py) ·
[Bröde et al. (2012)](../literatur/literatur.md#broede2012).

The interpolation branch for the PALM 25.10.1 humidity diagnostic
`qv_2m` multiplies the distance above the lower level by the level
spacing. Linear interpolation divides by that spacing. The factors
coincide numerically at 1 m spacing. For other spacings, the diagnostic
can differ from the linear interpolation. KlimaCheck uses this PALM
value when its UTCI reader falls back to the 2-m/10-m diagnostics.
For new LES outputs the case-specific PALM source divides by the
spacing. The terrain-following mask supplies its own `q` value.
[Correction, test values and recalculation](palm-source-corrections.md#4-humidity-at-2-m)

Sunshine duration is derived from PALM's direct horizontal shortwave
irradiance and solar elevation. An interval counts when direct normal
irradiance exceeds 120 W/m² and solar elevation is at least 3°. Each
sample represents the time since the preceding output. For the first
sample the reader uses the median positive interval. For a single
output it uses `dt_data_output`, with 1800 seconds as the fallback.
The map uses outputs within the final 24-hour window and counts an
interval in full even if it extends beyond the start of the window.
[Result calculations](../../web/klimacheck_web/ergebnisse.py) ·
[WMO-No. 8 (2024)](../literatur/literatur.md#wmo_no8_2024).

## PALM source corrections

The LES case builder writes three corrected source copies to `USER_CODE` and
records the source and result checksums. The six changes address west
boundary crosswind, south boundary humidity, offline-nesting corner values,
vectorisation of the a33 loop, the separable turbulence seed filter and
interpolation of the 2-m humidity diagnostic.
The detailed patch notes give the original locations and the scope of
the evidence for each change.
[PALM corrections](palm-source-corrections.md).
