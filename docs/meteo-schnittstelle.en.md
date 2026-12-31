# Weather data interface

[Deutsch](meteo-schnittstelle.md) · [English documentation](../README.md#english)

## Import

Upload a CSV file in the weather section. The required columns are
`zeit_utc`, `t_c`, `rh` and `wind`. Optional fields are
`richtung` (wind direction), `p_hpa` (pressure) and `wasser_c`
(water temperature). If radiation is included, provide all three columns
`sw_global`, `sw_dif` and `lw`. Use ordered, consecutive whole
hours in UTC. The parser accepts ISO timestamps with or without `Z`,
without a numeric offset, and German dates interpreted as UTC. Metadata
record the provider, station, place, station coordinates, retrieval date,
licence, processing and time reference. Measurement heights are optional.
A series with wind and no usable direction values requires a fixed direction.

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

An own measured series from another 1 km cell remains usable as forcing
and is labelled “standortfremd” in the case. The same cell does not establish
that measurements were taken directly at the study site. Suitability as
weather forcing is assessed separately from suitability as comparison
measurements for validation of local model results. The stored station
coordinates and measurement heights remain relevant; the cell comparison
does not grant validation suitability.

## Time and measurement height

| Time reference | Value used at hour h |
| --- | --- |
| `mittel_um` | The supplied value at h. |
| `stunde_davor` | Average of the adjacent means in rows h and h+1. |
| `stunde_danach` | Average of the adjacent means in rows h−1 and h. |

Wind direction is averaged using wind-weighted direction vectors. At the
series edge, an hour is dropped if it lacks the necessary partner. Stored
series use fixed Central European Time (UTC+1) as model time. The case
uses the local noon offset on its calculation date, including on days with
a clock change. Pressure gaps are filled before the alignment to whole
hours. Between measurements the parser interpolates. At the edges it
uses the nearest measurement. If the series contains no pressure values,
the documented default is 1000 hPa. The series records the source of the
filled values. The surface pressure is the mean over the spin-up hours
and, for LES and RANS, the hours of the selected calculation window.

LES rotates hourly directions into the model grid. Gaps between known
directions are interpolated along the shorter arc. The measurement height
sets the reference for the vertical wind profile. If the height is missing,
the case records an assumed height of 10 m. The raw file keeps the reported
wind speeds. The processed series contains the values aligned to whole
hours. The case copy applies the minimum wind for surface and RANS runs.
The recipe binds this copy by checksum. For a full series, the run date,
UTC offset and spin-up duration determine the extract.

## Radiation and soil

For the calculation, global shortwave irradiance is at least zero and
diffuse is bounded between zero and global. Raw values are retained. The CSV
import applies the documented BSRN checks. PALM uses the radiation series
only in LES from the start of the main calculation. The append step checks
the UTC origin and time coverage against the dynamic driver.
Spin-up, surface and RANS calculations use the clear-sky approach. Case building can use water
temperatures from the series if the bound copy has one value for every
hour. Soil moisture is set separately for the case. Its default is
0.25 m³/m³ per layer and an entered starting profile can be based on
measurements.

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
