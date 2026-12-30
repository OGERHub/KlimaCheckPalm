# Reference cases for PALM research mode

[Deutsch](experten-referenzfaelle.md)

Status as of 4 December 2026. This plan accompanies [research mode](../web/en/anleitung.md).
PALM, its test inputs and reference outputs come from the specified external
source revision. KlimaCheck documents the PALM commit, data provenance and
licence, checksums, comparison quantities and tolerances for each reference case.

## Selection of official cases

| Case | Question |
| --- | --- |
| `example_cbl` | Introduction to a convective boundary layer with traceable geometry, heating and wind profiles. |
| `urban_environment` and, where needed, `urban_environment_restart` | Technical check of urban surfaces and the outputs used by the case. The restart variant also checks continuation. |
| `rans_tkee` | Technical reference for PALM's TKE-ε workflow. The included case uses 10 m grid spacing, 1D profile initialisation and a specified initial turbulent kinetic energy. |
| A suitable case from the PALM evaluation under VDI 3783 Part 9 | Comparison of modelled wind profiles with independent reference data for flow around buildings. The published PALM results use revision 4113. The current source revision requires a new comparison. |

The included case names were checked in the local PALM revision
`d0c15822d0c60a665445286b3036ac04eef7a3d6` under
`packages/palm/model/tests/cases`. The previous successful
`urban_environment` run is recorded in the [11 November 2026 log (German)](stand-und-naechste-schritte.md#erreicht).
See the [PALM installation documentation](../literatur/literatur.md#PALMDevelopers25_10GetStarted)
for setup and running the tests, and the [PALM evaluation](../literatur/literatur.md#PALMDevelopersEvaluationVDI)
for earlier building-flow cases.

## Integration sequence

1. **Check the installation.** Run selected cases with `palmtest` against
   the reference outputs shipped with the specified source revision. This
   checks the PALM installation.
2. **Check the case builder.** Build a KlimaCheck case with matching inputs.
   Compare the resulting namelist, drivers, time axis and quantities with an
   independent reference. The conversion by KlimaCheck needs this evidence in
   addition to the direct `palmtest` result.
3. **Make cases available in the web interface.** Under **Reference cases**,
   show the checked configurations, inputs, quantities and recorded results.
   A user's run from a reference case receives a new case ID. The existing run
   management system handles execution, permissions and resources.

## Experimental RANS workflow

PALM 25.10 provides RANS with `tke-l` and `tke-e`. Both differ from the
LES closures. A RANS configuration includes a turbulence closure, initial
turbulence quantities, compatible boundaries, a time step and output
criteria. LES turbulence generator settings are treated separately.
[PALM namelist reference](../literatur/literatur.md#PALMDevelopers25_10Documentation)

The courtyard experiment of 11 November 2026 used PALM 25.10.1, a 1 m grid,
`set_constant_profiles` and no explicit `e_init` or `e_min` values. The
`tke-e` run stopped with PALM code `PAC0318` after 0.56 s of model time.
Its log records a diffusion limit of 0.000216 s and an advection limit of
0.136 s. Warning `PAC0191` during parallel access to `DATA_TOPO_SURF`
also occurred in both complete comparison runs. The `tke-l` run reached
15 minutes with a time step of around 0.03 s.
[Historical run comparison (German)](stand-und-naechste-schritte.md#erste-serie-ausgewertet-11112026-0120)

The official `rans_tkee` case uses 10 m resolution, 1D profiles with
prognostic dissipation, `e_init=0.1`, `e_min=0.001` and a different
boundary and surface configuration. A finer grid imposes a tighter
diffusion limit at the same diffusivity. PALM also documents that `e_init`
can prevent very small initial time steps with `tke-e`. This comparison
supports the explanation involving the grid and turbulence initialisation.
Controlled comparisons are needed to identify the dominant factor in the
courtyard experiment. [PALM namelist reference](../literatur/literatur.md#PALMDevelopers25_10Documentation)

KlimaCheck offers **RANS (TKE-l, experimental)** in the research workflow.
The builder uses the site and writes the initial profiles and PALM's
clear-sky radiation setting into the namelist. The lateral boundaries
follow PALM's periodic default. The logarithmic initial profile uses the
reference height of the forcing data. For an observed series, it uses the
mean wind speed over the entire local calendar day. Wind referenced to
10 m determines the geostrophic components. The pressure average from
the series covers spin-up and the selected window, which also sets the
simulation start time. PALM evolves the flow from the initial profiles
without an hourly dynamic driver. The default is 24 hours of surface
spin-up followed by 15 minutes of flow. The case recipe and build record
contain the configured run duration. [Case recipe (German)](../../spec/fallrezept.md)

KlimaCheck configures run control to report every integration step. Wind
maps and instantaneous wind profiles have a default output interval of
five minutes. At completion, KlimaCheck checks the model time reached in
the log and looks for wind maps and profiles with recent file timestamps,
the required variables and at least one time record. This check covers
file freshness and structure. The timestamps and values inside NetCDF
are outside its scope.

Maps use the calculated wind components. Mean radiant temperature is
available from the radiation model output. Standard RANS output does
not include BIO radiant temperature for UTCI. The surface-mode UTCI
calculation with prescribed wind is disabled in RANS. A complete RANS
reference run through the KlimaCheck workflow and a comparison of its
wind profiles and time steps remain pending.
