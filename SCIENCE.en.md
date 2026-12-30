# Science: physical basis and limits

[Deutsch](SCIENCE.md) · [English documentation](README.en.md)

PALM solves flow, energy balance and radiation. KlimaCheck adds its own
calculations for weather forcing, initial conditions, vegetation and
evaluation. These include the pressure-consistent conversion of temperature
and humidity, the annual soil temperature wave, HOSTRADA radiation inputs,
canopy representation, UTCI and sunshine duration. For each LES, KlimaCheck
applies six corrections to copies of three PALM source files, including
the 2 m humidity diagnostic. The case record
lists the model adjustments and the checksums of the PALM source copies.

[KlimaCheck calculations and evidence](docs/palm/eigene-physik.en.md) ·
[Weather interface](docs/meteo-schnittstelle.en.md) ·
[PALM corrections and GPL patch](docs/palm/palm-source-corrections.md).

## Simulation modes

| | Large-eddy simulation (LES) | Surface mode |
| --- | --- | --- |
| What PALM calculates | Building-resolving flow with offline nesting, prescribed side and top boundaries, and synthetic turbulence at inflow. | Surface and radiative processes during spin-up under prescribed air conditions and wind. |
| What results support | Model estimates under the documented forcing and geometry. Comparison against observations is needed to establish fit for a particular site. | Conditional comparisons of surface temperature, mean radiant temperature and UTCI under the prescribed air and wind conditions. |
| Near-surface air diagnostics | Use the output field and its recorded height. | PALM's 2-m outputs retain the initial profile. The interface hides these as air-temperature results. |
| Measured radiation | External radiation can be included in the dynamic driver. | PALM uses clear-sky radiation at spin-up, including with external radiation configured. |

The experimental **RANS mode** uses `TKE-l`, periodic lateral boundaries and
a prescribed logarithmic wind profile. A short airflow simulation follows
the surface spin-up. The default airflow duration is 15 minutes. The builder
writes the profiles into the PALM namelist.
[Case recipe (German)](spec/fallrezept.md) ·
[RANS workflow (German)](docs/palm/experten-referenzfaelle.md#experimenteller-rans-rechenweg) ·
[LES method (German)](docs/palm/methode-les-tagesgang.md).

## Main approximations

- An idealised clear-sky day interpolates temperature and relative humidity
  between their daily extrema, with prescribed wind. Site and station
  metadata identify where measured weather applies. TRY and HOSTRADA are
  matched to the case's grid cell. [Weather interface](docs/meteo-schnittstelle.en.md).
- Soil temperature and soil moisture are separate initial conditions. The
  selected soil temperature source, any justified manual deep temperature and
  the ideal-day substitute are recorded. Soil moisture starts at 0.25 m³/m³
  in each of the eight soil layers by default. You can enter a starting
  profile by layer, including values derived from measurements. The forest
  standard case requires an entered profile. Surface spin-up keeps soil
  moisture fixed. For soil heat conduction at initialisation, KlimaCheck caps these
  values at the saturation of the dominant soil type. The PALM inputs retain
  the entered values. PALM applies saturation limits for each relevant
  surface and soil layer during its own initialisation.
  [Soil initialisation and sources](docs/palm/eigene-physik.en.md#soil-temperature).
- The static driver maps surfaces and vegetation to PALM properties. PALM
  can limit roughness length. Some combinations of green roofs and façades use
  shared, process-level parameters in PALM. The reported method also identifies
  substitutions below green roofs and the limitations of trunk and canopy
  representation. [Materials and vegetation](docs/palm/eigene-physik.en.md#materials-and-vegetation).
- New surface cases set the model boundary at least 10 m from each side of
  the evaluation area. Mapped surroundings count towards this distance.
  The outer grass strip is at least 2 m wide and two cells thick. LES and
  RANS use separate buffer rules recorded in the build metadata.
  [Grid and buffer](docs/palm/eigene-physik.en.md#grid-and-buffer).
- UTCI is derived by KlimaCheck from the selected output source. The height
  comes from a terrain-following mask, near-surface diagnostics or a fixed
  horizontal slice. [Thermal comfort](docs/palm/eigene-physik.en.md#thermal-comfort-and-sunshine).

The full list of current and historical approximations, including specific
parameter values and method decisions, is in the
[German scientific reference](SCIENCE.md#zulässige-näherungen).

## Interpreting comparisons

Compare the actual grids and local output times. To attribute a difference to
an intervention, compare runs with matching weather and calculation settings.
The report records unmatched times and checks spatial alignment. In surface
mode, describe the prescribed air and wind, clear-sky radiation and fixed
soil moisture when interpreting results. Technical checks, parity comparisons
and energy tests answer specific numerical questions. Evidence of empirical
accuracy comes from a comparison with suitable observations.
[Comparison method (German)](docs/auswertung-konzept.md#2-lauf--und-vergleichsbericht) ·
[Reproducible cases and packages](docs/ablage.en.md).
