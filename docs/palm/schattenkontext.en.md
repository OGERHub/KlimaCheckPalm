# Shadow context: how much of the surroundings must enter the model?

[Deutsch](schattenkontext.md)

Status 11.11.2026, following external review E4. **Implemented in simplified
form (decision 11.11.2026):** Surroundings are selected manually. The case
builder accepts a surrounding ring (`fall_bauen.py --kontext`, available
from the Teaching level under Calculation in the case form). PALM computes
the buildings and surfaces in that ring as far as the mapped package extends.
Analysis uses the courtyard core. New [browser imports](../opendata-abruf.md)
include 100 m of surroundings on each side. “Surroundings m” determines
how much enters the calculation. The table below helps select a ring;
automatic selection, proposed below, remains deferred.

**Scope (status 22.12.2026):** The table and rule of thumb were calculated
for the earlier analysis window with solar elevation above 30° (11.11.2026).
The ring is still chosen manually (DECISIONS 11.11.). Shadows and sunshine
duration come from PALM output (DECISIONS 05.12.). At low solar elevations,
buildings outside the ring may cast missing shadows; at 5°, shadow length
is 11.4 H.

## Problem

`fall_bauen.py` clips the package to the core (`dynamik_ausdehnung`) and
the selected surrounding ring. Depending on the simulation mode, a uniform
grass buffer is added outside. Buildings outside the clipped area cannot
shade the courtyard. Including every possible shadow caster is impractical:
at 5° elevation a shadow is 11.4 times the building height, so a 20 m
building reaches about 230 m.

## Approach: reach follows the analysis window

Analysis used solar elevations above 30° (LES window until 21.12.2026).
A building of height H at distance d towards the sun shades the courtyard
only if d ≤ H / tan(solar elevation). By compass direction, for Cologne
(50.94° N, 6.96° E), sampled every 5 minutes
(`validation/palm/schattenreichweite.py`):

| Date | Window (UTC) | East | South | West | North | H = 20 m: east / south / west |
| --- | --- | --- | --- | --- | --- | --- |
| 21.6. | 6.9–16.3 h | 1.68 H | 0.52 H | 1.72 H | 0.02 H | 34 / 10 / 34 m |
| 20.7. | 7.2–16.1 h | 1.70 H | 0.58 H | 1.69 H | 0 | 34 / 12 / 34 m |
| 1.9. | 8.1–14.9 h | 1.55 H | 0.91 H | 1.50 H | 0 | 31 / 18 / 30 m |

The planning script uses a Fourier approximation for declination and the
equation of time. The PALM-compatible solar elevation in `antrieb.py` omits
the equation of time. This table is therefore a separate geometric planning
aid, rather than a reconstruction of solar positions in a particular PALM run.

Times use UTC as in the tool output. Local summer time on these three
dates is two hours later.

For these three dates and the earlier window, the north component reaches
about 0.02 H on 21 June and remains zero on the other two dates. East and
west reach about 1.7 times the neighbouring building height; south ranges
from 0.52 to 0.91 H. Lower sun can require much greater distances.

## Proposal

1. Calculate **reach on each side** in `core`
   (`schattenreichweite(breite, laenge, tag, mindest_hoehe)`), using solar
   positions from `antrieb.py` and factors by compass direction.
2. **Dynamic domain = courtyard + shadow ring:** Use reach for the tallest
   buildings in each side of the ring, iterating until the ring is stable.
   Buildings in the ring remain real buildings.
3. Keep the **outer grass buffer** for the flow, with no buildings at the
   inflow boundary and widths in multiples of h_max as in the existing rule.
4. **Report:** ring area, tallest context building on each side and additional
   runtime.

## Cost

For a 100 × 100 m legacy courtyard with 20 m neighbours, the July table
gives shadow reaches of about 34 m each to the east and west and 12 m
to the south. The design of 11.11.2026 compared example grids of 136 × 120
and 188 × 132 cells. Their horizontal areas differ by about 52 %. These
figures do not establish current grid planning or a measured runtime
increase; vertical resolution, simulation mode and other settings also
affect cost. In this window the earlier Helios extent (courtyard + 50 m)
covers eastern and western neighbours up to about 29 m tall, provided their
buildings lie within the package extent actually used.

## Limits

- Shadows are long before the window begins. Surfaces therefore enter the
  analysis window with a thermal history that omits distant context.
  PALM runs the surfaces for 24 h during standard spin-up; this discrepancy is not
  quantified here.
- Terrain such as hills is not included in this geometric estimate.
- The solar equations are approximations. The [external review dated
  11.11.2026](../external-review.md) reports maximum differences between
  `antrieb.sonnenhoehe` and NREL-SPA of 1.056° on 20 July and 1.806° on
  20 March. The earlier “up to 1.1°” statement thus referred to the July
  date, rather than the whole set of tested dates. An assumed difference
  of 1.1° at 30° elevation gives reaches of 1.66 H to 1.81 H instead of
  1.73 H, below 5 %. This comparison does not test the planning script's
  separate solar equation.

## Running the tool and scope of its tests

`validation/palm/schattenreichweite.py` writes no site data and starts no
PALM run. If no time window reaches the selected minimum elevation, the
command line reports that explicitly. Tests cover geometric identities,
the historical table and the empty-window case. They do not establish
astronomical accuracy or convergence of the surrounding ring.
[Test](../../core/tests/test_schattenreichweite.py).
