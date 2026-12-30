# Weather data interface

[Deutsch](meteo-schnittstelle.md) · [English documentation](../README.en.md)

## Import

Upload a CSV file in the weather section. The required columns are
`zeit_utc`, `t_c`, `rh` and `wind`. Optional fields are
`richtung` (wind direction), `p_hpa` (pressure) and `wasser_c`
(water temperature). If radiation is included, provide all three columns
`sw_global`, `sw_dif` and `lw`. Use ordered, consecutive whole
hours in UTC. Metadata record the provider, station, station location,
retrieval date, licence, processing and time reference. Measurement heights
and an explicit fixed direction are available where applicable.

The weather API supplies the CSV template and handles upload. The parser
checks columns, values, timestamps and metadata. The project keeps the raw
CSV with its provenance and stores the processed series separately.
A case uses a bound copy. Sensor observations for teaching have their own
import format.
[CSV parser](../core/klimacheck_core/reihen_import.py) ·
[API](../web/klimacheck_web/server.py) ·
[Storage](../web/klimacheck_web/speicher.py) ·
[Teaching observations](web/en/unterrichtsprofile.md#microclimate-observations).

TRY can be imported from DAT or ZIP. HOSTRADA series are built from the
local mirror. Both use the grid cell of the case. A separate station
series retains its recorded station location.
[Forcing options (German)](palm/antrieb-wege.md) · [Packages and provenance](ablage.en.md).

## Time and measurement height

| Time reference | Value used at hour h |
| --- | --- |
| `mittel_um` | The supplied value at h. |
| `stunde_davor` | Average of the adjacent means in rows h and h+1. |
| `stunde_danach` | Average of the adjacent means in rows h−1 and h. |

Wind direction is averaged using wind-weighted direction vectors. At the
series edge, an hour is dropped if it lacks the necessary partner. Stored
series use fixed Central European Time (UTC+1) as model time. The case
determines local time from site and date. Missing pressure is interpolated
between measurements and filled from the nearest measurement at the edge.
If the series contains no pressure values, the documented default is 1000 hPa.

LES rotates hourly directions into the model grid. Gaps between known
directions are interpolated along the shorter arc. The measurement height
sets the reference for the vertical wind profile. The raw file keeps the
reported wind speeds. The processed series contains the values aligned to
whole hours. The case copy applies the minimum wind for surface and RANS runs.

## Radiation and soil

For the calculation, global shortwave irradiance is at least zero and
diffuse is bounded between zero and global. Raw values are retained. The CSV
import applies the documented BSRN checks. PALM uses the radiation series
only in LES from the start of the main calculation. Spin-up, surface and
RANS calculations use the clear-sky approach.

HOSTRADA total irradiance around the whole hour is the mean of `rsds`
for that hour and the next. Direct fractions are the ratio of summed direct
irradiance to summed global irradiance in TRY samples from the same cell.
The default groups samples by cloud cover and solar elevation. The `n`
option groups them by cloud cover alone. The downwelling longwave
calculation uses air temperature, dew point and cloud fraction following the
equations reproduced by Flerchinger et al. The soil initialisation source
is selected separately in the case.
[Calculations and sources](palm/eigene-physik.en.md) ·
[HOSTRADA implementation](../core/klimacheck_core/hostrada.py) ·
[Flerchinger et al. (2009)](literatur/literatur.md#flerchinger2009).
