# Wählbare Materialien der Oberfläche

Erzeugt mit `scripts/gui_materialien.py` aus `core/klimacheck_core/materialdatenbank.json` und `core/klimacheck_core/materialkatalog_v0_1.json` (Katalog 0.1). Nicht von Hand bearbeiten.

Albedo und Emissivität sind die Werte, die KlimaCheck an PALM übergibt. Die Zuordnung eines Materials zu einem PALM-Typ ist eine KlimaCheck-Annahme; alle Werte, die das Material nicht selbst setzt, stammen aus diesem PALM-Typ. Belege nennen Kurzzitat und Schlüssel in [literatur.bib](literatur.bib); steht ein Schlüssel dort nicht, heißt es „ohne Beleg“. Bodenaufbauten (Schichten) stehen in der [Materialdatenbank](../materialdatenbank.md).

## Oberflächen

| Code | Material | Art | Albedo | Emissivität | PALM-Typ | Status Albedo | Beleg Albedo |
| ---: | --- | --- | ---: | ---: | --- | --- | --- |
| 1 | Pflaster (Standard) (`pflaster_standard`) | Belag | 0,25 | 0,93 | `pavement_type` 5 (paving stones) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 2 | offener Boden (Kultisol) (`kultisol_offen`) | offener Boden | 0,08 | 0,94 | `vegetation_type` 1, `soil_type` 2 (bare soil / medium) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 3 | Rasen (`rasen`) | Vegetation | 0,25 | 0,95 | `vegetation_type` 3, `soil_type` 2 (short grass / medium) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 4 | Asphalt (`asphalt`) | Belag | 0,08 | 0,95 | `pavement_type` 2 (asphalt (asphalt concrete)) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 5 | Beton (`beton`) | Belag | 0,35 | 0,9 | `pavement_type` 3 (concrete (Portland concrete)) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 6 | Pflaster (`pflaster`) | Belag | 0,25 | 0,93 | `pavement_type` 5 (paving stones) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 7 | Sand (`sand`) | offener Boden | 0,43 | 0,94 | `vegetation_type` 1, `soil_type` 1 (bare soil / coarse) | projektannahme (Albedotyp 11 statt 17) | PALM 25.10.1 (Quelltext) [palm_source25101], `albedo_pars` Typ 11; Wahl von PALM albedo_pars Typ 11 'desert, sandy' (bb 0,43, lw 0,51, sw 0,35, uv 0,15) statt Typ 17 ist Projektannahme (trockener heller Sand, Festlegung 14.11.2026); Werte laut PALM-Quelltextkommentar 'after Briegleb (1992)' [briegleb1992] |
| 8 | Kies (`kies`) | Belag | 0,12 | 0,92 | `pavement_type` 9 (gravel) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 9 | Beet (`beet`) | Vegetation | 0,19 | 0,95 | `vegetation_type` 2, `soil_type` 2 (crops, mixed farming / medium) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 10 | Gehölz (`gehoelz`) | Vegetation | 0,25 | 0,97 | `vegetation_type` 16, `soil_type` 2 (deciduous shrubs / medium) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 11 | Wasser (`wasser`) | Wasser | 0,06 | 0,95 | `water_type` 4 (pond) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 12 | offener Boden (`boden_offen`) | offener Boden | 0,08 | 0,94 | `vegetation_type` 1, `soil_type` 2 (bare soil / medium) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 13 | Tartan (`tartan`) | Belag | 0,31 | 0,91 | `pavement_type` 13 (tartan (sports)) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 14 | Kunstrasen (`kunstrasen`) | Belag | 0,08 | 0,95 | `pavement_type` 14 (artifical turf (sports)) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 15 | Tenne (`tennenbelag`) | Belag | 0,33 | 0,91 | `pavement_type` 15 (clay (sports)) | modellvorgabe | PALM 25.10.1 (Quelltext) [palm_source25101], PALM-Vorgabe des Typs |
| 16 | Granit-Fahrbahn (`granit_fahrbahn`) | Belag | 0,28 | 0,93 | `pavement_type` 5 (paving stones) | literaturgestuetzter_projektwert | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Mittel 0,28 aus Probe G002 (0,34, Granite with cement, weathered, white/red) und Probe G005 (0,22, Granite, smooth, red/black) |
| 17 | Granit-Parktasche (`granit_parktasche`) | Belag | 0,22 | 0,93 | `pavement_type` 5 (paving stones) | literaturgestuetzter_projektwert | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Probe G005 (Granite, smooth, red/black), Breitband-Albedo 0,22, Emissivitaet 0,89 |

Boden unter Belägen: PALM `soil_type` 2.

## Kronendichte (Stufe 2)

| Klasse | LAD (m²/m³) | Status | Beleg |
| --- | ---: | --- | --- |
| licht | 0,5 | literaturgestuetzter_projektwert | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: lichte Stadtbaumkronen auf Rotationsellipsoid (LAD = 1,5*LAI/h_c): Gleditsia triacanthos 0,33, Quercus robur 0,46, Fagus sylvatica 0,47 m2/m3; Stufenwert 0,5 m2/m3 |
| mittel | 1 | literaturgestuetzter_projektwert | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: mittlere Stadtbaumkronen auf Rotationsellipsoid (LAD = 1,5*LAI/h_c): Acer platanoides 0,65, Carpinus betulus 0,68, Tilia cordata 0,78, Prunus avium 0,82, Corylus colurna 0,91, Robinia pseudoacacia 1,28 m2/m3; Stufenwert 1,0 m2/m3 |
| dicht | 1,5 | literaturgestuetzter_projektwert | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: kompakte Stadtbaumkrone Robinia pseudoacacia 1,28 m2/m3; Iio & Ito (2014) [iio2014]: europaeische Laubbaumbestaende 75. Perzentil LAI 6,9 -> Rotationsellipsoid (h_c = 7 m) 1,48 m2/m3; Stufenwert 1,5 m2/m3 |
