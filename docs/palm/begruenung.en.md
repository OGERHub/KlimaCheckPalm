# Façade and roof greening

[Deutsch](begruenung.md)

KlimaCheck represents façade and roof greening as interventions. The site
rasters `gruen_eg`, `gruen_og`, `gruen_dach` and `gruen_dach_art` are translated
into PALM surface fractions and the green roof type. Component tests check
the transfer of the rasters. The method note on a green roof over steel
roofing documents the specific failure and the substituted substructure.
[Interventions](../../core/klimacheck_core/szenario.py) ·
[PALM driver](../../core/klimacheck_core/palm_treiber.py) ·
[Component test](../../core/tests/test_begruenung.py) ·
[Greening–roof coupling](methode-les-tagesgang.en.md#9-warnings-in-the-first-run-and-their-treatment).

## How PALM reads greening on buildings

Source: locally read [PALM 25.10.1 source code](../literatur/literatur.md#palm_source25101)
(`urban_surface_mod.f90`, commit d0c15822).

- **Static driver variable:** `building_fraction(building_surface_type, y, x)`
  (read in `usm_init`, lines 2308–2310). One fraction per building column
  (x, y) and surface category.
- **Indices** (lines 300–310):

  | Index | Surface category | Index | Surface category | Index | Surface category |
  | --- | --- | --- | --- | --- | --- |
  | 0 | Ground-floor wall | 3 | Ground-floor window | 6 | Ground-floor greening |
  | 1 | Upper-floor wall | 4 | Upper-floor window | 7 | Upper-floor greening |
  | 2 | Roof | 5 | Roof window | 8 | Green roof |

- **Sum requirement:** Wall + greening + window must sum to 1 for each
  surface. A deviation above 0.00001 produces PALM message USM0011
  (lines 3011–3026). Missing values (fill values) retain building-type defaults.
- **Building-type defaults** (lines 6610–6627): Wall window fractions are
  0.18 (types 1, 4), 0.25 (types 2, 5), 0.29 (types 3, 6), and 0 (type 7).
  All default greening fractions are 0.
- **Green roof type:** `building_general_pars`, index 1, `green_type_roof`
  (line 317; read at lines 2600–2601). Value 2 selects extensive greening
  (LAI 2, substrate to 0.20 m); other values select intensive greening
  (LAI 4, substrate to 0.80 m). All building types default to 1
  (lines 2104–2124 and 6634–6635).
- PALM applies façade greening to all walls of a building column, without
  distinguishing their compass direction.
- Heat capacity, conductivity and layer thickness of the greening layers
  have separate lists (`building_heat_capacity`, `building_heat_conductivity`,
  indices 6–8). Missing settings retain PALM defaults.

## Interventions and translation

- **Façade greening:** Fractions can be set for the ground floor and upper
  floors. Window fractions come from the custom building profile or the
  building type. PALM receives the wall fraction remaining after windows
  and greening. If the requested greening exceeds the available area,
  the normal case build rejects the input with an error message.
- **Roof greening:** The window fraction from the selected roof profile is
  retained. Greening may cover at most the remaining roof area; exceeding
  this also causes an error in the normal case build. The roof kind sets
  `green_type_roof`. The build and report identify a substituted roof
  substructure when required by the documented thermal coupling limit.

## Water content and exchange in PALM

On a fresh start, PALM initializes water content of building greening at field
capacity and calculates moisture exchange of the vegetation. This does not
establish irrigation or moisture conditions of a particular real green roof.
PALM's hydraulic defaults depend on the first building surface of each
process. When all green roofs are extensive and there is no façade greening,
KlimaCheck therefore assigns the extensive type to all building cells.
If extensive roofs occur together with intensive roofs or façade greening,
the case build records this limitation in the report. For both roof and
façade greening, PALM uses the greening type of the corresponding building
column. The intensive default gives LAI 4 and 0.80 m substrate; the extensive
type gives LAI 2 and 0.20 m. This initialization overwrites the table value
LAI 1.5 on façades as well (`usm_init_wall_heat_model`, lines 2104–2124;
DECISIONS B3 and B8).
[PALM 25.10.1](../literatur/literatur.md#palm_src_docs_25_10), urban_surface_mod.f90,
greening initialization and moisture exchange ·
[Physical limits](../../SCIENCE.en.md#permissible-approximations).
