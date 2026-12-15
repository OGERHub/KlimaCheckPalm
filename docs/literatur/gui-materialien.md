# Vollständige GUI-Materialliste mit Parametern und Quellen

Automatisch aus den maßgeblichen Repository-Quellen erzeugt (Schema-Version `0.2`, Katalog `0.1`, Stand `2026-11-11`, Datenbank-Commit `5064e5278840ac182ae3109a39686f7039d8ec3a`).

**Maßgebliche Datenquellen im Repository:**
- [materialdatenbank.json](../../core/klimacheck_core/materialdatenbank.json) (einzige autoritative Wertedatenbank gemäß ADR 0006)
- [materialkatalog_v0_1.json](../../core/klimacheck_core/materialkatalog_v0_1.json) (GUI-Auswahlkatalog der 17 Oberflächen, Belag-Unterbauten, Kronendichten und Gebäudeklassen)
- [wertelisten.py](../../web/klimacheck_web/wertelisten.py) (lokalisierte GUI-Bezeichnungen Deutsch/Englisch)
- [literatur.md](literatur.md) und [literatur.bib](literatur.bib) (vollständige bibliografische Nachweise in APA 7)

## Inhalt
1. [GUI-Materialkatalog (17 Oberflächen)](#1-gui-materialkatalog-17-oberflächen)
   - [1.1 PALM-Belagaufbauten (15 Typen, je 8 Bodenschichten)](#11-palm-belagaufbauten-15-typen-je-8-bodenschichten)
   - [1.2 PALM-Vegetationsklassen (18 Typen)](#12-palm-vegetationsklassen-18-typen)
   - [1.3 PALM-Wasserklassen (5 Typen) und Wassertemperatur-Annahme](#13-palm-wasserklassen-5-typen-und-wassertemperatur-annahme)
2. [Böden und Gründachsubstrate](#2-böden-und-gründachsubstrate)
   - [2.1 PALM-Bodentypen (`soil_pars`, 6 Typen)](#21-palm-bodentypen-soil_pars-6-typen)
   - [2.2 PALM-Gründachsubstrate (`gruensubstrat`, 7 Typen)](#22-palm-gründachsubstrate-gruensubstrat-7-typen)
3. [Gebäude und Gründächer](#3-gebäude-und-gründächer)
   - [3.1 PALM-Gebäudetypen (7 Typen, `building_pars`)](#31-palm-gebäudetypen-7-typen-building_pars)
   - [3.2 PALM-Gebäudeaufbauten (42 Wand-/Dach-/Fensteraufbauten, je 4 Schichten)](#32-palm-gebäudeaufbauten-42-wand-dach-fensteraufbauten-je-4-schichten)
   - [3.3 PALM-Gründach-Vorgaben (extensiv / intensiv)](#33-palm-gründach-vorgaben-extensiv--intensiv)
4. [Vegetation und 3D-Bäume](#4-vegetation-und-3d-bäume)
   - [4.1 Kronendichte-Annahmen und Legacy-Regeln (Stufe 1–2)](#41-kronendichte-annahmen-und-legacy-regeln-stufe-12)
   - [4.2 87 Baumgattungen (`palm_csd` + Literatur-Korrekturen, Stufe 3)](#42-87-baumgattungen-palm_csd--literatur-korrekturen-stufe-3)
5. [System-Vorlagen im Materialeditor (67 belegte Projektvorlagen)](#5-system-vorlagen-im-materialeditor-67-belegte-projektvorlagen)
   - [5.1 Baustoffe (`material:*`, 18 Einträge)](#51-baustoffe-material-18-einträge)
   - [5.2 Aufbauten (`aufbau:*`, 22 Einträge)](#52-aufbauten-aufbau-22-einträge)
   - [5.3 Boden- und Untergrundstoffe (`boden:*`, 24 Einträge)](#53-boden--und-untergrundstoffe-boden-24-einträge)
   - [5.4 1D-Pflanzenprofile (`pflanze_1d:*`, 3 Einträge)](#54-1d-pflanzenprofile-pflanze_1d-3-einträge)
6. [Quellenverzeichnis und dokumentierte Befunde](#6-quellenverzeichnis-und-dokumentierte-befunde)

## 1. GUI-Materialkatalog (17 Oberflächen)

Diese 17 Oberflächen stehen in der Web-GUI für Maßnahmenflächen und Nachkartierungen zur Auswahl. Alle Werte stammen aus `materialkatalog_v0_1.json` und `klimacheck:oberflaeche:*` in `materialdatenbank.json`.

| Code | Schlüssel | GUI-Name (DE) | GUI-Name (EN) | PALM-Zuordnung | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | Status / Quelle |
| ---: | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | --- |
| 1 | `pflaster_standard` | Pflaster (Standard) | Paving (default) | `pavement_type=5` | paving stones | 0.25 | 0.93 | 0.05 | 0.0005 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.6; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.516 |
| 2 | `kultisol_offen` | offener Boden (Kultisol) | Bare soil (Cultisol) | `vegetation_type=1, soil_type=2` | bare soil / medium | 0.08 | 0.94 | 0.005 | 5e-05 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.14; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.448 |
| 3 | `rasen` | Rasen | Lawn | `vegetation_type=3, soil_type=2` | short grass / medium | 0.25 | 0.95 | 0.03 | 3e-05 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.23; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.450 |
| 4 | `asphalt` | Asphalt | Asphalt | `pavement_type=2` | asphalt (asphalt concrete) | 0.08 | 0.95 | 0.05 | 0.0005 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.32; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.513 |
| 5 | `beton` | Beton | Concrete | `pavement_type=3` | concrete (Portland concrete) | 0.35 | 0.9 | 0.05 | 0.0005 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.40; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.514 |
| 6 | `pflaster` | Pflaster | Paving | `pavement_type=5` | paving stones | 0.25 | 0.93 | 0.05 | 0.0005 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.48; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.516 |
| 7 | `sand` | Sand | Sand | `vegetation_type=1, soil_type=1` | bare soil / coarse | 0.43 | 0.94 | 0.005 | 5e-05 | modellvorgabe; Annahme; Spielsand, Sprunggrube, Beachfeld: PALM bare soil (vegetation_type 1) mit grober Körnung (soil_type 1); Albedotyp 11 'desert, sandy' (Breitband 0,43, radiation_model_mod.f90 albedo_pars nach Briegleb 1992) statt der Vorgabe 17 'bare soil' (0,08) für offenen Boden, Festlegung 14.11.2026; Annahme: trockener heller Sand; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.56; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.448 |
| 8 | `kies` | Kies | Gravel | `pavement_type=9` | gravel | 0.12 | 0.92 | 0.05 | 0.0005 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.71; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.520 |
| 9 | `beet` | Beet | Planting bed | `vegetation_type=2, soil_type=2` | crops, mixed farming / medium | 0.19 | 0.95 | 0.1 | 0.001 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.79; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.449 |
| 10 | `gehoelz` | Gehölz | Shrubs | `vegetation_type=16, soil_type=2` | deciduous shrubs / medium | 0.25 | 0.97 | 0.25 | 0.0025 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.88; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.463 |
| 11 | `wasser` | Wasser | Water | `water_type=4` | pond | 0.06 | 0.95 | 0.001 | 1e-05 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.97; palm:packages/palm/model/src/land_surface_model_mod.f90 (water_pars) Z.577 |
| 12 | `boden_offen` | offener Boden | Bare soil | `vegetation_type=1, soil_type=2` | bare soil / medium | 0.08 | 0.94 | 0.005 | 5e-05 | modellvorgabe; Annahme; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.105; palm:packages/palm/model/src/land_surface_model_mod.f90 (vegetation_pars) Z.448 |
| 13 | `tartan` | Tartan | Tartan | `pavement_type=13` | tartan (sports) | 0.31 | 0.91 | 0.05 | 0.0005 | modellvorgabe; Annahme; Kunststoffbelag Laufbahn/Sportplatz; PALM pavement_type 13 (land_surface_model_mod.f90, pavement_type_name); repository:core/klimacheck_core/materialkatalog_v0_1.json Z.114; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.524 |
| 14 | `kunstrasen` | Kunstrasen | Artificial turf | `pavement_type=14` | artifical turf (sports) | 0.08 | 0.95 | 0.05 | 0.0005 | modellvorgabe; Annahme; Kunstrasen; PALM pavement_type 14 (Schreibweise wie im Quelltext); repository:core/klimacheck_core/materialkatalog_v0_1.json Z.123; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.525 |
| 15 | `tennenbelag` | Tenne | Clay court | `pavement_type=15` | clay (sports) | 0.33 | 0.91 | 0.05 | 0.0005 | modellvorgabe; Annahme; Tenne/Ascheplatz; PALM pavement_type 15; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.132; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.526 |
| 16 | `granit_fahrbahn` | Granit-Fahrbahn | Granite roadway | `pavement_type=5` | paving stones | 0.22 | 0.93 | 0.05 | 0.0005 | projektannahme; Annahme; Geschätzte Breitband-Albedo 0,22 für gemischtes Granitpflaster mit dunklen Fugen; Foto mit 1 × 1 m Referenzfläche, keine Albedomessung. Übrige Parameter unverändert aus PALM paving stones (Typ 5), Näherung für Granitpflaster.; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.141; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.516 |
| 17 | `granit_parktasche` | Granit-Parktasche | Granite parking bay | `pavement_type=5` | paving stones | 0.22 | 0.93 | 0.05 | 0.0005 | projektannahme; Annahme; Geschätzte Breitband-Albedo 0,22 für Granitpflaster der Parktasche mit dunklen Fugen; Foto mit 1 × 1 m Referenzfläche, keine Albedomessung. Kein belastbarer Albedounterschied zur Fahrbahn aus den unkalibrierten Fotos ableitbar. Übrige Parameter unverändert aus PALM paving stones (Typ 5), Näherung für Granitpflaster.; repository:core/klimacheck_core/materialkatalog_v0_1.json Z.155; palm:packages/palm/model/src/land_surface_model_mod.f90 (pavement_pars) Z.516 |

### 1.1 PALM-Belagaufbauten (15 Typen, je 8 Bodenschichten)

PALM verwendet für alle 15 Belagtypen (`pavement_type` 1–15) ein festes 8-Schicht-Bodengitter (`land_surface_model_mod.f90` Z.213): Schichtdicken **1, 2, 4, 6, 14, 26, 54, 186 cm** (Untergrenzen 1, 3, 7, 13, 27, 53, 107, 293 cm, Gesamttiefe 2,93 m). Für jede Schicht sind effektive Wärmeleitfähigkeit $\lambda$ [W/(m·K)] und volumetrische Wärmekapazität $C$ [MJ/(m³·K)] aus `pavement_subsurface_pars_1` und `pavement_subsurface_pars_2` hinterlegt.

| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | Schichten 1–8: λ [W/(m·K)] / C [MJ/(m³·K)] |
| ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | asphalt/concrete mix | 0.25 | 0.93 | 0.05 | 0.0005 | S1(1cm): 1/2; S2(2cm): 1/2; S3(4cm): 1/2; S4(6cm): 2.1/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 2 | asphalt (asphalt concrete) | 0.08 | 0.95 | 0.05 | 0.0005 | S1(1cm): 0.82/1.94; S2(2cm): 0.82/1.94; S3(4cm): 0.82/1.94; S4(6cm): 2.1/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 3 | concrete (Portland concrete) | 0.35 | 0.9 | 0.05 | 0.0005 | S1(1cm): 1.51/2.11; S2(2cm): 1.51/2.11; S3(4cm): 1.51/2.11; S4(6cm): 2.1/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 4 | sett | 0.3 | 0.95 | 0.05 | 0.0005 | S1(1cm): 2.19/2.25; S2(2cm): 2.19/2.25; S3(4cm): 2.19/2.25; S4(6cm): 2.19/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 5 | paving stones | 0.25 | 0.93 | 0.05 | 0.0005 | S1(1cm): 2.19/2.25; S2(2cm): 2.19/2.25; S3(4cm): 2.19/2.25; S4(6cm): 2.19/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 6 | cobblestone | 0.3 | 0.94 | 0.05 | 0.0005 | S1(1cm): 2.19/2.25; S2(2cm): 2.19/2.25; S3(4cm): 2.19/2.25; S4(6cm): 2.19/2; S5(14cm): 2.1/2; S6(26cm): 0.4/1.4; S7(54cm): 0.4/1.4; S8(186cm): –/– |
| 7 | metal | 0.15 | 0.7 | 0.05 | 0.0005 | S1(1cm): 53.3/3.93; S2(2cm): 53.3/3.93; S3(4cm): 53.3/3.93; S4(6cm): 53.3/3.93; S5(14cm): 53.3/3.93; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 8 | wood | 0.2 | 0.9 | 0.05 | 0.0005 | S1(1cm): 0.12/0.66; S2(2cm): 0.12/0.66; S3(4cm): 0.12/0.66; S4(6cm): 0.12/0.66; S5(14cm): 0.12/0.66; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 9 | gravel | 0.12 | 0.92 | 0.05 | 0.0005 | S1(1cm): 1.4/1.76; S2(2cm): 1.4/1.76; S3(4cm): 1.4/1.76; S4(6cm): 1.4/1.76; S5(14cm): 1.4/1.76; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 10 | fine gravel | 0.12 | 0.92 | 0.05 | 0.0005 | S1(1cm): 1.4/1.76; S2(2cm): 1.4/1.76; S3(4cm): 1.4/1.76; S4(6cm): 1.4/1.76; S5(14cm): 1.4/1.76; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 11 | pebblestone | 0.12 | 0.95 | 0.05 | 0.0005 | S1(1cm): 1.4/1.76; S2(2cm): 1.4/1.76; S3(4cm): 1.4/1.76; S4(6cm): 1.4/1.76; S5(14cm): 1.4/1.76; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 12 | woodchips | 0.2 | 0.88 | 0.05 | 0.0005 | S1(1cm): 0.2/0.5; S2(2cm): 0.2/0.5; S3(4cm): 0.2/0.5; S4(6cm): –/–; S5(14cm): –/–; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 13 | tartan (sports) | 0.31 | 0.91 | 0.05 | 0.0005 | S1(1cm): 0.12/2.12; S2(2cm): 0.12/2.12; S3(4cm): 0.12/2.12; S4(6cm): 0.12/2.12; S5(14cm): –/–; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 14 | artifical turf (sports) | 0.08 | 0.95 | 0.05 | 0.0005 | S1(1cm): 0.42/0.63; S2(2cm): 0.42/0.63; S3(4cm): 0.42/0.63; S4(6cm): 0.42/0.63; S5(14cm): –/–; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |
| 15 | clay (sports) | 0.33 | 0.91 | 0.05 | 0.0005 | S1(1cm): 0.84/1.77; S2(2cm): 0.84/1.77; S3(4cm): 0.84/1.77; S4(6cm): 0.84/1.77; S5(14cm): –/–; S6(26cm): –/–; S7(54cm): –/–; S8(186cm): –/– |

**Unterbau-Optionen in `materialkatalog_v0_1.json` (`unterbau_belag`):**
- `soil_type`: 2
- `hinweis`: "Boden unter Belaegen: medium (Annahme)"

### 1.2 PALM-Vegetationsklassen (18 Typen)

Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`vegetation_pars`, Z.471 ff.) und `radiation_model_mod.f90` (`albedo_pars`).

| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | LAI [m²/m²] | Bedeckung | r_min [s/m] | C_skin [J/(m²·K)] | λ_stab [W/(m²·K)] | λ_instab [W/(m²·K)] | VPD-Fakt. | Wurzelanteile (Referenzschichten) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | bare soil | 0.08 | 0.94 | 0.005 | 5e-05 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1/0/0/0 |
| 2 | crops, mixed farming | 0.19 | 0.95 | 0.1 | 0.001 | 3 | 1 | 180 | 0 | 10 | 10 | 0 | 0.24/0.41/0.31/0.04 |
| 3 | short grass | 0.25 | 0.95 | 0.03 | 3e-05 | 2 | 1 | 110 | 0 | 10 | 10 | 0 | 0.35/0.38/0.23/0.04 |
| 4 | evergreen needleleaf trees | 0.14 | 0.97 | 2 | 2 | 5 | 1 | 500 | 0 | 20 | 15 | 0.03 | 0.26/0.39/0.29/0.06 |
| 5 | deciduous needleleaf trees | 0.19 | 0.97 | 2 | 2 | 5 | 1 | 500 | 0 | 20 | 15 | 0.03 | 0.26/0.38/0.29/0.07 |
| 6 | evergreen broadleaf trees | 0.14 | 0.97 | 2 | 2 | 5 | 1 | 175 | 0 | 20 | 15 | 0.03 | 0.24/0.38/0.31/0.07 |
| 7 | deciduous broadleaf trees | 0.17 | 0.97 | 2 | 2 | 6 | 0.99 | 240 | 0 | 20 | 15 | 0.03 | 0.25/0.34/0.27/0.14 |
| 8 | tall grass | 0.18 | 0.97 | 0.47 | 0.0047 | 2 | 0.7 | 100 | 0 | 10 | 10 | 0 | 0.27/0.27/0.27/0.09 |
| 9 | desert | 0.43 | 0.94 | 0.013 | 0.00013 | 0.05 | 0 | 250 | 0 | 15 | 15 | 0 | 1/0/0/0 |
| 10 | tundra | 0.19 | 0.97 | 0.034 | 0.00034 | 1 | 0.5 | 80 | 0 | 10 | 10 | 0 | 0.47/0.45/0.08/0 |
| 11 | irrigated crops | 0.19 | 0.97 | 0.5 | 0.005 | 3 | 1 | 180 | 0 | 10 | 10 | 0 | 0.24/0.41/0.31/0.04 |
| 12 | semidesert | 0.43 | 0.97 | 0.17 | 0.0017 | 0.5 | 0.1 | 150 | 0 | 10 | 10 | 0 | 0.17/0.31/0.33/0.19 |
| 13 | ice caps and glaciers | 0.77 | 0.97 | 0.0013 | 0.00013 | 0 | 0 | 0 | 0 | 58 | 58 | 0 | 0/0/0/0 |
| 14 | bogs and marshes | 0.23 | 0.97 | 0.83 | 0.0083 | 4 | 0.6 | 240 | 0 | 10 | 10 | 0 | 0.25/0.34/0.27/0.11 |
| 15 | evergreen shrubs | 0.23 | 0.97 | 0.1 | 0.001 | 3 | 0.5 | 225 | 0 | 10 | 10 | 0 | 0.23/0.36/0.3/0.11 |
| 16 | deciduous shrubs | 0.25 | 0.97 | 0.25 | 0.0025 | 1.5 | 0.5 | 225 | 0 | 10 | 10 | 0 | 0.23/0.36/0.3/0.11 |
| 17 | mixed forest/woodland | 0.18 | 0.97 | 2 | 2 | 5 | 1 | 250 | 0 | 20 | 15 | 0.03 | 0.19/0.35/0.36/0.1 |
| 18 | interrupted forest | 0.17 | 0.97 | 1.1 | 1.1 | 2.5 | 1 | 175 | 0 | 20 | 15 | 0.03 | 0.19/0.35/0.36/0.1 |

### 1.3 PALM-Wasserklassen (5 Typen) und Wassertemperatur-Annahme

Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`water_pars`, Z.575 ff.) und `radiation_model_mod.f90` (`albedo_pars`).

| Typ | PALM-Bezeichnung | Albedo | Emissivität | z0m [m] | z0h [m] | PALM-Standard-T [K] | λ_Decke [W/(m²·K)] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | lake | 0.06 | 0.95 | 0.001 | 1e-05 | 283 | 1e+10 |
| 2 | river | 0.06 | 0.95 | 0.003 | 3e-05 | 283 | 1e+10 |
| 3 | ocean | 0.06 | 0.95 | 0.001 | 1e-05 | 283 | 1e+10 |
| 4 | pond | 0.06 | 0.95 | 0.001 | 1e-05 | 283 | 1e+10 |
| 5 | fountain | 0.06 | 0.95 | 0.01 | 0.001 | 283 | 1e+10 |

**KlimaCheck-Annahme zur Wassertemperatur:** In `fall_bauen.py` wird für Wasserflächen eine saisonal geschätzte Wassertemperatur gesetzt, sofern keine Messdaten vorliegen (Dokumentation als Annahme im Fallrezept).

## 2. Böden und Gründachsubstrate

### 2.1 PALM-Bodentypen (`soil_pars`, 6 Typen)

Quelle: `palm:packages/palm/model/src/land_surface_model_mod.f90` (`soil_pars`, Z.499–505). Die Boden-Thermik berechnet PALM zustandsabhängig aus der aktuellen Bodenfeuchte $\theta$ nach `regeln.boden_thermik` (`land_surface_model_mod.f90` Z.3788): $\rho c = \rho c_{\text{soil}}(1-\theta_{\text{sat}}) + \rho c_{\text{water}}\theta$, $\lambda_{\text{sat}} = \lambda_{\text{sm}}^{1-\theta_{\text{sat}}}\lambda_{\text{water}}^{\theta}$, $K_e = 1 + \log_{10}(\max(0.1, \theta/\theta_{\text{sat}}))$, $\lambda = K_e(\lambda_{\text{sat}} - \lambda_{\text{dry}}) + \lambda_{\text{dry}}$.

| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | coarse | 0.403 | 0.244 | 0.059 | 0.025 | 6.94e-06 | 3.83 | 1.25 | 1.38 |
| 2 | medium | 0.439 | 0.347 | 0.151 | 0.01 | 1.16e-06 | 3.14 | -2.342 | 1.28 |
| 3 | medium-fine | 0.43 | 0.383 | 0.133 | 0.01 | 2.6e-07 | 0.83 | -0.588 | 1.25 |
| 4 | fine | 0.52 | 0.448 | 0.279 | 0.01 | 2.87e-06 | 3.67 | -1.977 | 1.1 |
| 5 | very fine | 0.614 | 0.541 | 0.335 | 0.01 | 1.74e-06 | 2.65 | 2.5 | 1.1 |
| 6 | organic | 0.766 | 0.663 | 0.267 | 0.01 | 9.3e-07 | 1.3 | 0.4 | 1.2 |

*Hinweis zu `soil_type=2` (medium):* PALM 25.10.1 setzt in `land_surface_model_mod.f90` $\theta_{\text{sat}}=0{,}439$, $\theta_{\text{fc}}=0{,}347$, $\theta_{\text{wp}}=0{,}151$. In der KlimaCheck-Fallkonfiguration muss eine gewählte Anfangs-Bodenfeuchte konsistent innerhalb $[\theta_{\text{wp}}, \theta_{\text{sat}}]$ liegen.

### 2.2 PALM-Gründachsubstrate (`gruensubstrat`, 7 Typen)

Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.248–259, USM van-Genuchten-Substrate für Gründächer und Fassadenbegrünung).

| Typ | Name | θ_sat [m³/m³] | Feldkapazität θ_fc [m³/m³] | Welkepunkt θ_wp [m³/m³] | Restwasser θ_res [m³/m³] | K_sat [m/s] | vg_α [1/m] | vg_l [-] | vg_n [-] |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | PALM USM Gruensubstrat 1 | 0.403 | 0.244 | 0.059 | 0.025 | 6.94e-06 | 3.83 | 1.25 | 1.38 |
| 2 | PALM USM Gruensubstrat 2 | 0.439 | 0.347 | 0.151 | 0.01 | 1.16e-06 | 3.14 | -2.342 | 1.28 |
| 3 | PALM USM Gruensubstrat 3 | 0.43 | 0.383 | 0.133 | 0.01 | 2.6e-07 | 0.83 | -0.588 | 1.25 |
| 4 | PALM USM Gruensubstrat 4 | 0.52 | 0.448 | 0.279 | 0.01 | 2.87e-06 | 3.67 | -1.977 | 1.1 |
| 5 | PALM USM Gruensubstrat 5 | 0.614 | 0.541 | 0.335 | 0.01 | 1.74e-06 | 2.65 | 2.5 | 1.1 |
| 6 | PALM USM Gruensubstrat 6 | 0.766 | 0.663 | 0.267 | 0.01 | 9.3e-07 | 1.3 | 0.4 | 1.2 |
| 7 | PALM USM Gruensubstrat 7 | 0.472 | 0.323 | 0.171 | 0 | 5.7e-07 | 0 | 0 | 0 |

## 3. Gebäude und Gründächer

### 3.1 PALM-Gebäudetypen (7 Typen, `building_pars`)

Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.6140 ff., PALM-Standardtypen 1–7 nach Baujahr/Nutzung: 1–3 Wohngebäude vor 1950 / 1950–2000 / ab 2000, 4–6 Büro/Gewerbe/Schule vor 1950 / 1950–2000 / ab 2000, 7 Altbau/Sonderbau). KlimaCheck verwendet für Schulen/Büros standardmäßig `building_type=5` (`materialkatalog_v0_1.json`: `gebaeude`).

| Typ | Wandanteil OG/EG | Fensteranteil OG/EG | Grünanteil Wand/Dach | ε Wand / Fenster / Grün | τ Fenster | z0m / z0h [m] | Albedo-Typ Wand / Fenster / Grün | T_innen Sommer / Winter [K] | EG-Höhe [m] |
| ---: | --- | --- | --- | --- | ---: | --- | --- | --- | ---: |
| 1 | 0.82 / 0.82 | 0.18 / 0.18 | 0 / 0 | 0.93 / 0.91 / 0.86 | 0.7 | 0.001 / 0.0001 | 36 / 37 / 5 | 299.15 / 293.15 | 2.9 |
| 2 | 0.75 / 0.75 | 0.25 / 0.25 | 0 / 0 | 0.93 / 0.87 / 0.86 | 0.65 | 0.001 / 0.0001 | 36 / 37 / 5 | 299.15 / 293.15 | 2.5 |
| 3 | 0.71 / 0.71 | 0.29 / 0.29 | 0 / 0 | 0.93 / 0.8 / 0.86 | 0.57 | 0.001 / 0.0001 | 36 / 38 / 5 | 299.15 / 293.15 | 2.7 |
| 4 | 0.82 / 0.82 | 0.18 / 0.18 | 0 / 0 | 0.93 / 0.91 / 0.86 | 0.7 | 0.001 / 0.0001 | 36 / 37 / 5 | 299.15 / 293.15 | 2.9 |
| 5 | 0.75 / 0.75 | 0.25 / 0.25 | 0 / 0 | 0.93 / 0.87 / 0.86 | 0.65 | 0.001 / 0.0001 | 36 / 37 / 5 | 299.15 / 293.15 | 2.5 |
| 6 | 0.71 / 0.71 | 0.29 / 0.29 | 0 / 0 | 0.93 / 0.8 / 0.86 | 0.57 | 0.001 / 0.0001 | 36 / 38 / 5 | 299.15 / 293.15 | 2.7 |
| 7 | 1 / 1 | 0 / 0 | 0 / 0 | 0.93 / 0.8 / 0.86 | 0.7 | 0.001 / 0.0001 | 2 / 37 / 5 | 372.15 / 293.15 | 4 |

### 3.2 PALM-Gebäudeaufbauten (42 Wand-/Dach-/Fensteraufbauten, je 4 Schichten)

Für jeden der 7 Gebäudetypen definiert PALM 6 vier-schichtige Bauteilaufbauten (`wall_gfl`, `wall_agfl`, `wall_roof`, `win_gfl`, `win_agfl`, `win_roof`) in `urban_surface_mod.f90`. Die nachfolgende Tabelle listet alle 42 Aufbauten mit Albedo, Emissivität und den 4 effektiven Materialschichten (außen nach innen: Dicke [cm], $\lambda$ [W/(m·K)], $C$ [kJ/(m³·K)] — Rohwert aus `building_hcap` in `urban_surface_mod.f90` Z.6789, in `building_pars` entsprechend als $10^3 \times$ in J/(m³·K) geführt).

| Aufbau-ID | Albedo (Typ) | Emissivität | Schicht 1 (außen) | Schicht 2 | Schicht 3 | Schicht 4 (innen) |
| --- | --- | ---: | --- | --- | --- | --- |
| `palm:gebaeudeaufbau:wall_agfl:1` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 18cm: λ=0.81, C=1512 | 18cm: λ=0.81, C=1512 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:2` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 6cm: λ=0.046, C=79.2 | 24cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:3` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 20cm: λ=0.035, C=79.2 | 36cm: λ=0.68, C=1344 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:4` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 18cm: λ=0.81, C=1512 | 18cm: λ=0.81, C=1512 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:5` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 6cm: λ=0.046, C=79.2 | 24cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:6` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 20cm: λ=0.035, C=79.2 | 36cm: λ=0.68, C=1344 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_agfl:7` | 0.35 (T2) | 0.93 | 29cm: λ=0.7, C=1950.4 | 11cm: λ=1, C=1848 | 29.5cm: λ=1, C=1848 | 29cm: λ=1, C=1848 |
| `palm:gebaeudeaufbau:wall_gfl:1` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 18cm: λ=0.81, C=1512 | 18cm: λ=0.81, C=1512 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:2` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 6cm: λ=0.046, C=79.2 | 24cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:3` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 20cm: λ=0.035, C=79.2 | 36cm: λ=0.68, C=1344 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:4` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 18cm: λ=0.81, C=1512 | 18cm: λ=0.81, C=1512 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:5` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 6cm: λ=0.046, C=79.2 | 24cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:6` | 0.07 (T36) | 0.93 | 2cm: λ=0.93, C=1520 | 20cm: λ=0.035, C=79.2 | 36cm: λ=0.68, C=1344 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_gfl:7` | 0.35 (T2) | 0.93 | 29cm: λ=0.7, C=1950.4 | 11cm: λ=1, C=1848 | 29.5cm: λ=1, C=1848 | 29cm: λ=1, C=1848 |
| `palm:gebaeudeaufbau:wall_roof:1` | 0.07 (T42) | 0.9 | 2cm: λ=0.52, C=1512 | 4cm: λ=0.12, C=709.6 | 2cm: λ=0.12, C=709.6 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:2` | 0.07 (T42) | 0.93 | 2cm: λ=0.16, C=1700 | 15cm: λ=0.046, C=79.2 | 20cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:3` | 0.07 (T42) | 0.93 | 2cm: λ=0.52, C=3753.6 | 4cm: λ=0.12, C=709.6 | 30cm: λ=0.035, C=79.2 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:4` | 0.07 (T42) | 0.9 | 2cm: λ=0.52, C=1512 | 4cm: λ=0.12, C=709.6 | 2cm: λ=0.12, C=709.6 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:5` | 0.07 (T42) | 0.93 | 2cm: λ=0.16, C=1700 | 15cm: λ=0.046, C=79.2 | 20cm: λ=2.1, C=2112 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:6` | 0.07 (T42) | 0.93 | 2cm: λ=0.52, C=3753.6 | 4cm: λ=0.12, C=709.6 | 30cm: λ=0.035, C=79.2 | 2cm: λ=0.7, C=1526 |
| `palm:gebaeudeaufbau:wall_roof:7` | 0.08 (T19) | 0.93 | 29cm: λ=0.7, C=1950.4 | 11cm: λ=1, C=1848 | 29.5cm: λ=1, C=1848 | 29cm: λ=1, C=1848 |
| `palm:gebaeudeaufbau:win_agfl:1` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:2` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:3` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:4` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:5` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:6` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_agfl:7` | 0.12 (T37) | 0.8 | 0.3cm: λ=0.57, C=1736 | 0.3cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:1` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:2` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:3` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:4` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:5` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:6` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_gfl:7` | 0.12 (T37) | 0.8 | 0.3cm: λ=0.57, C=1736 | 0.3cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 |
| `palm:gebaeudeaufbau:win_roof:1` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_roof:2` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_roof:3` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_roof:4` | 0.12 (T37) | 0.91 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 | 2cm: λ=0.45, C=1736 |
| `palm:gebaeudeaufbau:win_roof:5` | 0.12 (T37) | 0.87 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 | 2cm: λ=0.19, C=1736 |
| `palm:gebaeudeaufbau:win_roof:6` | 0.17 (T38) | 0.8 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 | 3cm: λ=0.11, C=1736 |
| `palm:gebaeudeaufbau:win_roof:7` | 0.12 (T37) | 0.8 | 0.3cm: λ=0.57, C=1736 | 0.3cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 | 0.6cm: λ=0.57, C=1736 |

### 3.3 PALM-Gründach-Vorgaben (extensiv / intensiv)

Quelle: `palm:packages/palm/model/src/urban_surface_mod.f90` (Z.2106–2120).

| ID | Bezeichnung | LAI [m²/m²] | Substratschichten (Dicke [cm] & Substrat-Referenz) |
| --- | --- | ---: | --- |
| `palm:gruendach:extensiv` | PALM Gruendach extensiv | 2 | S1: 5cm (`palm:gruensubstrat:3`); S2: 5cm (`palm:gruensubstrat:3`); S3: 5cm (`palm:gruensubstrat:3`); S4: 5cm (`palm:gruensubstrat:3`) |
| `palm:gruendach:intensiv` | PALM Gruendach intensiv | 4 | S1: 5cm (`palm:gruensubstrat:6`); S2: 5cm (`palm:gruensubstrat:6`); S3: 30cm (`palm:gruensubstrat:6`); S4: 40cm (`palm:gruensubstrat:6`) |

*Betrieblicher Hinweis (Gründach-Stabilität in PALM 25.10.1):* Bei Maßnahmen mit Gründach (`gruendach`) in der Web-GUI ist zu beachten, dass extrem trockene oder numerisch steife USM-Gründachkonfigurationen in PALM 25.10.1 ohne passende Substratfeuchte-/Zeitschritt-Abstimmung instabil werden können (vgl. PALM-Setup-Crosscheck).

## 4. Vegetation und 3D-Bäume

### 4.1 Kronendichte-Annahmen und Legacy-Regeln (Stufe 1–2)

Für vereinfachte Maßnahmenbäume ohne artspezifisches Profil nutzt die GUI die drei Kronendichte-Klassen aus `materialkatalog_v0_1.json` (`kronendichte_lad_m2_m3`) bzw. `annahme:kronendichte:*` in `materialdatenbank.json`.

| Schlüssel | Bezeichnung | LAD [m²/m³] | Status | Quelle / Hinweis |
| --- | --- | ---: | --- | --- |
| `annahme:kronendichte:dicht` | Kronendichteklasse dicht | 1.5 | projektannahme_ohne_primaerbeleg | repository:docs/external-review.md Z.117 |
| `annahme:kronendichte:licht` | Kronendichteklasse licht | 0.5 | projektannahme_ohne_primaerbeleg | repository:docs/external-review.md Z.117 |
| `annahme:kronendichte:mittel` | Kronendichteklasse mittel | 1 | projektannahme_ohne_primaerbeleg | repository:docs/external-review.md Z.117 |

**Dokumentierte Vegetations-Regeln in `materialdatenbank.json` (`regeln`):**
- `LEGACY_BAUM_LAD`: Wert `1.0` — repository:validation/palm/schulhof_synthetisch.py Z.16
- `LEGACY_BAUM_ANSATZ`: Wert `0.4` — repository:validation/palm/schulhof_synthetisch.py Z.16
- `LEGACY_HECKE_LAD`: Wert `2.0` — repository:validation/palm/schulhof_synthetisch.py Z.17

### 4.2 87 Baumgattungen (`palm_csd` + Literatur-Korrekturen, Stufe 3)

Quelle: `palm:packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` (PALM 25.10.1) mit projektspezifischen Literatur-Korrekturen aus Moser-Reischl et al. (2025) [`mosereischl2025`] und Franceschi et al. (2022) [`franceschi2022`] für ausgewählte Stadtbaumgattungen. Bei geänderten Werten ist die Literaturquelle explizit genannt.

| Gattung | Form | Kronenverh. | Höhe [m] | Kronen-Ø [m] | BHD [m] | LAI Sommer [m²/m²] | LAI Winter [m²/m²] | z_max_rel [-] | α [-] | β [-] | bad_scale [-] | Quellen |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `Abies` | 3 | 1 | 12 | 4 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Acer` | 1 | 1 | 12 | 7 | 0.8 | 3.03 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; form: mosereischl2025 Tab. 3: LAI = b*BHD^a (Acer platanoides), ausgewertet beim mittleren BHD 45.3 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform kugelig 44 %, eiförmig 38 %; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Acer platanoides), ausgewertet beim mittleren BHD 45.3 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform kugelig 44 %, eiförmig 38 % |
| `Aesculus` | 1 | 1 | 12 | 7 | 1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ailanthus` | 1 | 1 | 13.5 | 8.5 | 1.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Alnus` | 3 | 1 | 16 | 6 | 1.2 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Amelanchier` | 1 | 1 | 4 | 3 | 1.2 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Betula` | 1 | 1 | 14 | 6 | 0.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Buxus` | 1 | 1 | 4 | 4 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Calocedrus` | 3 | 1 | 10 | 5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Caragana` | 1 | 1 | 6 | 3.5 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Carpinus` | 1 | 1 | 10 | 6 | 0.7 | 2.7 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Carpinus betulus), ausgewertet beim mittleren BHD 41.1 cm aus Tab. 1 |
| `Carya` | 1 | 1 | 17 | 5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Castanea` | 1 | 1 | 7 | 4.5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Catalpa` | 1 | 1 | 6.5 | 5.5 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cedrus` | 1 | 1 | 13 | 8 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Celtis` | 1 | 1 | 9 | 6 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cercidiphyllum` | 1 | 1 | 6.5 | 3 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cercis` | 1 | 1 | 7.5 | 2.5 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Chamaecyparis` | 5 | 1 | 9 | 3.5 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cladrastis` | 1 | 1 | 10 | 5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cornus` | 1 | 1 | 6.5 | 4.5 | 1.2 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Corylus` | 1 | 1 | 9 | 5 | 0.4 | 3.05 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Corylus colurna), ausgewertet beim mittleren BHD 39.3 cm aus Tab. 1 |
| `Cotinus` | 1 | 1 | 4 | 4 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Crataegus` | 3 | 1 | 6 | 3.5 | 1.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cryptomeria` | 3 | 1 | 10 | 5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cupressocyparis` | 3 | 1 | 8 | 3 | 0.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cupressus` | 3 | 1 | 7 | 5 | 0.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Cydonia` | 1 | 1 | 3 | 2 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Davidia` | 1 | 1 | 14 | 10 | 0.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Default` | 1 | 1 | 12 | 4 | 0.35 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Elaeagnus` | 1 | 1 | 6 | 6.5 | 1.2 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Euodia` | 1 | 1 | 6 | 4.5 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Euonymus` | 1 | 1 | 6 | 4.5 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Fagus` | 1 | 1 | 12.5 | 10 | 0.5 | 3.1 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Fagus sylvatica), ausgewertet beim mittleren BHD 65.7 cm aus Tab. 1 |
| `Fraxinus` | 1 | 1 | 10.5 | 5.5 | 1.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ginkgo` | 3 | 1 | 8.5 | 4 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Gleditsia` | 1 | 1 | 10.5 | 6.5 | 0.6 | 1.42 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Gleditsia triacanthos), ausgewertet beim mittleren BHD 32.8 cm aus Tab. 1 |
| `Gymnocladus` | 1 | 1 | 10 | 5.5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Hippophae` | 1 | 1 | 8.5 | 9.5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ilex` | 1 | 1 | 7.5 | 4 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Juglans` | 1 | 1 | 9 | 7 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Juniperus` | 5 | 1 | 7 | 3 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Koelreuteria` | 1 | 1 | 5.5 | 3.5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Laburnum` | 1 | 1 | 6 | 3 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Larix` | 3 | 1 | 16.5 | 7 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ligustrum` | 1 | 1 | 6 | 3 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Liquidambar` | 3 | 1 | 7 | 3 | 0.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Liriodendron` | 3 | 1 | 9.5 | 4.5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Lonicera` | 1 | 1 | 9 | 7 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Magnolia` | 1 | 1 | 5 | 3 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Malus` | 1 | 1 | 5 | 4.5 | 0.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Metasequoia` | 5 | 1 | 12 | 4.5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Morus` | 1 | 1 | 11.5 | 7.5 | 1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ostrya` | 1 | 1 | 6 | 2 | 1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Parrotia` | 1 | 1 | 7 | 7 | 0.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Paulownia` | 1 | 1 | 8 | 4 | 0.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Phellodendron` | 1 | 1 | 13.5 | 13.5 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Picea` | 3 | 1 | 13 | 3 | 0.9 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Pinus` | 3 | 1 | 16 | 6 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Platanus` | 1 | 1 | 14.5 | 10 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Populus` | 1 | 1 | 20 | 9 | 1.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Prunus` | 1 | 1 | 7 | 5 | 1.6 | 2.72 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Prunus avium), ausgewertet beim mittleren BHD 35.3 cm aus Tab. 1 |
| `Pseudotsuga` | 3 | 1 | 17.5 | 6 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ptelea` | 1 | 1 | 4 | 5 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Pterocaria` | 1 | 1 | 12 | 10 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Pterocarya` | 1 | 1 | 14.5 | 11.5 | 1.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Pyrus` | 3 | 1 | 6 | 3 | 1.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Quercus` | 1 | 1 | 14 | 8 | 0.4 | 2.45 | 0.1 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Quercus robur), ausgewertet beim mittleren BHD 54.6 cm aus Tab. 1 |
| `Rhamnus` | 1 | 1 | 4.5 | 4.5 | 1.3 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Rhus` | 1 | 1 | 5.5 | 7 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Robinia` | 1 | 1 | 13.5 | 4.5 | 0.5 | 3.84 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv; form: mosereischl2025 Tab. 3: LAI = b*BHD^a (Robinia pseudoacacia), ausgewertet beim mittleren BHD 39.8 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform häufigste Klasse kugelig (38 %); lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Robinia pseudoacacia), ausgewertet beim mittleren BHD 39.8 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform häufigste Klasse kugelig (38 %) |
| `Salix` | 1 | 1 | 14 | 7 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Sambucus` | 1 | 1 | 6 | 8 | 1.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Sasa` | 1 | 1 | 25 | 10 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Sequoiadendron` | 5 | 1 | 10.5 | 5.5 | 1.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Sophora` | 1 | 1 | 10 | 7.5 | 1.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Sorbus` | 1 | 1 | 7 | 4 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Syringa` | 1 | 1 | 5 | 4.5 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Tamarix` | 1 | 1 | 7 | 6 | 0.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Taxodium` | 5 | 1 | 16.5 | 6 | 0.6 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Taxus` | 2 | 1 | 7.5 | 5 | 1.5 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Thuja` | 3 | 1 | 9 | 3.5 | 0.7 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Tilia` | 1 | 1 | 12.5 | 7 | 0.7 | 3.64 | 0.8 | 0.6 | 5 | 3 | 0.025 | form: mosereischl2025 Tab. 3: LAI = b*BHD^a (Tilia cordata), ausgewertet beim mittleren BHD 30.9 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform überwiegend eiförmig (83 %); palm_csd tree_defaults.csv; lai: mosereischl2025 Tab. 3: LAI = b*BHD^a (Tilia cordata), ausgewertet beim mittleren BHD 30.9 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform überwiegend eiförmig (83 %) |
| `Tsuga` | 3 | 1 | 10.5 | 6 | 1.1 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Ulmus` | 1 | 1 | 14 | 7.5 | 0.8 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Zelkova` | 1 | 1 | 5.5 | 4 | 1.2 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |
| `Zenobia` | 1 | 1 | 5 | 5 | 0.4 | 3 | 0.8 | 0.6 | 5 | 3 | 0.025 | palm_csd tree_defaults.csv |

## 5. System-Vorlagen im Materialeditor (67 belegte Projektvorlagen)

Diese 67 Einträge (`material:*`, `aufbau:*`, `boden:*`, `pflanze_1d:*`) bilden die mit Literatur und Projektlisten belegten System-Vorlagen im Materialeditor (`materialdatenbank.json`). Werte aus proprietären ENVI-met-Datenbanken sind bewusst nicht enthalten.

### 5.1 Baustoffe (`material:*`, 18 Einträge)

| ID | Name | Eigenschaften (Wert & Einheit, Status) | Herkunft & Originalquellen |
| --- | --- | --- | --- |
| `material:asphalt_bitumen_dark` | Asphalt Bitumen_dark | albedo=0.07 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.23 W/(m K) [Korrektur]; dichte=1100 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.1e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: A007 Dachpappe (tarmac roofing paper), grau, neu // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: A007 Dachpappe, grau, neu // ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:concrete_lightweight` | Concrete: lightweight | spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.21 W/(m K) [Korrektur]; dichte=600 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=600000 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: cellular concrete 2, Quelle [10] CSTB RT 2012 |
| `material:default_concrete` | Default Concrete | spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=1.65 W/(m K) [Korrektur]; dichte=2200 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=2.2e+06 J/(m3 K) [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 |
| `material:default_concrete_eternit` | default concrete_eternit | albedo=0.3 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=933 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.45 W/(m K) [Korrektur]; dichte=1800 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.68e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) // berechnet: Kapazität 1680 kJ/(m³·K) (fibre-cement sheet, compressed) [nathers_accurate] / 1800 kg/m³ // Fibre cement slates [seai_deap] |
| `material:default_insulation` | Default Insulation | spezifische_waermekapazitaet=840 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.036 W/(m K) [Korrektur]; dichte=140 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=117600 J/(m3 K) [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: rock wool 1, Quelle [2] IEA Annex 14 |
| `material:default_plaster` | Default Plaster | albedo=0.3 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.56 W/(m K) [Korrektur]; dichte=1350 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.35e+06 J/(m3 K) [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 35 (building wall - bright facade; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 14 (wall emissivity, alle building_type) // Johra (2021) Datensatz [johra2021]: plaster 1, Quelle [10] CSTB RT 2012 |
| `material:legacy_default_brick_burned` | LEGACY: Default Brick: burned | albedo=0.33 [Korrektur]; emissivitaet=0.94 [Korrektur]; spezifische_waermekapazitaet=840 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.398 W/(m K) [Korrektur]; dichte=1612 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.35e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Ziegelton rot B004/B011/B013, Mittel 0,327 // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Ziegelton rot B004/B011/B013, Mittel 0,937 // Johra (2021) Datensatz [johra2021]: Ziegel, Quelle [2] IEA Annex 14 // Johra (2021) Datensatz [johra2021]: brick (25 °C), Messung Aalborg [1] |
| `material:naeherung_dunkel_beschichtetes_stahlblech` | Naeherung: dunkel beschichtetes Stahlblech | albedo=0.12 [Korrektur]; emissivitaet=0.94 [Korrektur]; spezifische_waermekapazitaet=480 J/(kg K) [Korrektur]; waermeleitfaehigkeit=45 W/(m K) [Korrektur]; dichte=7800 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=3.74e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Z005 Metall lackiert schiefergrau, neu // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:naeherung_graue_flachdachbahn` | Naeherung: graue Flachdachbahn | albedo=0.3 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.23 W/(m K) [Korrektur]; dichte=1100 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.1e+06 J/(m3 K) [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) // ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:naeherung_helle_flachdachbahn` | Naeherung: helle Flachdachbahn | albedo=0.3 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.23 W/(m K) [Korrektur]; dichte=1100 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.1e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) // ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:naeherung_helles_stahlblech` | Naeherung: helles Stahlblech | albedo=0.15 [Korrektur]; emissivitaet=0.7 [Korrektur]; spezifische_waermekapazitaet=480 J/(kg K) [Korrektur]; waermeleitfaehigkeit=45 W/(m K) [Korrektur]; dichte=7800 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=3.74e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:naeherung_rohes_stahlblech` | Naeherung: rohes Stahlblech | albedo=0.15 [Korrektur]; emissivitaet=0.7 [Korrektur]; spezifische_waermekapazitaet=480 J/(kg K) [Korrektur]; waermeleitfaehigkeit=45 W/(m K) [Korrektur]; dichte=7800 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=3.74e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:plexiglass` | Plexiglass | waermeleitfaehigkeit=0.18 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: PMMA, Quelle [4] ISO 12524:2000 |
| `material:pvc` | PVC | albedo=0.43 [Korrektur]; emissivitaet=0.93 [Korrektur]; spezifische_waermekapazitaet=1470 J/(kg K) [Korrektur]; waermeleitfaehigkeit=0.19 W/(m K) [Korrektur]; dichte=1200 kg/m3 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: V002 PVC-Dachbahn hellgrau, neu // Johra (2021) Datensatz [johra2021]: PVC, Quelle IEA Annex 14 |
| `material:roofing_tile` | Roofing: tile | albedo=0.2 [Korrektur]; emissivitaet=0.94 [Korrektur]; spezifische_waermekapazitaet=840 J/(kg K) [Korrektur]; waermeleitfaehigkeit=1 W/(m K) [Korrektur]; dichte=2000 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.68e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Keramik rot R001/R004/R010/R012/R013, Mittel 0,198 // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Keramik rot R001/R004/R010/R012/R013, Mittel 0,940 // Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 // Clay tiles [seai_deap] |
| `material:roofing_tile_dark` | roofing_tile_dark | albedo=0.16 [Korrektur]; emissivitaet=0.92 [Korrektur]; spezifische_waermekapazitaet=840 J/(kg K) [Korrektur]; waermeleitfaehigkeit=1 W/(m K) [Korrektur]; dichte=2000 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=1.68e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: R007 Keramik schwarz, neu // Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 // Clay tiles [seai_deap] |
| `material:roofing_tile_slate` | roofing_tile_slate | albedo=0.12 [Korrektur]; emissivitaet=0.92 [Korrektur]; spezifische_waermekapazitaet=1000 J/(kg K) [Korrektur]; waermeleitfaehigkeit=2.2 W/(m K) [Korrektur]; dichte=2400 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=2.4e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Schiefer L001u/L001d, Mittel 0,115 // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Schiefer L001u/L001d, Mittel 0,915 // Johra (2021) Datensatz [johra2021]: slate, Quelle [4] ISO 12524:2000 |
| `material:steel` | Steel | albedo=0.15 [Korrektur]; emissivitaet=0.7 [Korrektur]; spezifische_waermekapazitaet=480 J/(kg K) [Korrektur]; waermeleitfaehigkeit=45 W/(m K) [Korrektur]; dichte=7800 kg/m3 [Korrektur]; volumetrische_waermekapazitaet=3.74e+06 J/(m3 K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) // Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |

### 5.2 Aufbauten (`aufbau:*`, 22 Einträge)

| ID | Name | Eigenschaften (Wert & Einheit, Status) | Herkunft & Originalquellen |
| --- | --- | --- | --- |
| `aufbau:asphalt_road` | Asphalt Road | albedo=0.08 [Korrektur]; emissivitaet=0.95 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 2 (asphalt); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 2 (asphalt); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `aufbau:basalt_brick_road` | Basalt Brick Road | albedo=0.3 [Korrektur]; emissivitaet=0.95 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 4 (sett); radiation_model_mod albedo_pars; dort zitiert: own estimation; PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 4 (sett); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016) |
| `aufbau:brick_road_yellow_stones` | Brick road (yellow stones) | albedo=0.43 [Korrektur]; emissivitaet=0.96 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: B014 Ziegelton gelb/grau, verwittert |
| `aufbau:concrete_pavement_gray` | Concrete Pavement Gray | albedo=0.25 [Korrektur]; emissivitaet=0.93 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:concrete_pavement_gray_with_gravel` | concrete_pavement_gray_with_gravel | albedo=0.25 [Korrektur]; emissivitaet=0.93 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:concrete_pavement_light` | Concrete Pavement Light | albedo=0.42 [Korrektur]; emissivitaet=0.95 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: C006 Beton weiß, verwittert (hellster gemessener Beton) // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: C006 Beton weiß, verwittert |
| `aufbau:dark_basalt_gravel_urban_squares` | dark_basalt_gravel_urban_squares | albedo=0.12 [Korrektur]; emissivitaet=0.92 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:default_unsealed_soil_sandy_loam` | Default Unsealed Soil (Sandy Loam) | emissivitaet=0.94 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:granit_pavement_single_stones` | Granit Pavement (single stones) | albedo=0.4 [Korrektur]; emissivitaet=0.91 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Granit G001–G005, Mittel 0,398 // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Granit G001–G005, Mittel 0,912 |
| `aufbau:gravel` | Gravel | albedo=0.12 [Korrektur]; emissivitaet=0.92 [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:kunstrasen` | Kunstrasen | albedo=0.08 [Korrektur]; emissivitaet=0.95 [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] // PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Gustin et al. 2018) [palm_source25101] |
| `aufbau:loamy_soil` | Loamy Soil | emissivitaet=0.94 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:naeherung_durchlaessiges_parkplatzpflaster` | Naeherung: durchlaessiges Parkplatzpflaster | albedo=0.25 [Korrektur]; emissivitaet=0.93 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:naeherung_heller_loser_schotter_kies` | Naeherung: heller loser Schotter/Kies | albedo=0.12 [Korrektur]; emissivitaet=0.92 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:natural_stone_sealed_red` | natural_stone_sealed_red | albedo=0.37 [Korrektur]; emissivitaet=0.92 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Sandstein S001/S003/S005, Mittel 0,373 // Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Sandstein S001/S003/S005, Mittel 0,917 |
| `aufbau:pavement_concrete_used_dirty` | Pavement (Concrete), used/ dirty | albedo=0.35 [Korrektur]; emissivitaet=0.9 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 3 (concrete); radiation_model_mod albedo_pars; dort zitiert: Yaghoobian et al. (2009) |
| `aufbau:sandy_soil` | Sandy Soil | emissivitaet=0.94 [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:schule_buero_aussenwand_wdvs` | Schule/Buero Aussenwand WDVS | Schichten: 3 | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv |
| `aufbau:schule_buero_flachdach` | Schule/Buero Flachdach | Schichten: 3 | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv |
| `aufbau:tartarn` | Tartarn | albedo=0.31 [Korrektur]; emissivitaet=0.91 [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 pavement_pars/albedo_pars, Tartan (dort: Heldens 2010) [palm_source25101] |
| `aufbau:water_bound_surface_urban_squares` | water_bound_surface_urban_squares | albedo=0.12 [Korrektur]; emissivitaet=0.92 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:wood_planks` | Wood Planks | albedo=0.2 [Korrektur]; emissivitaet=0.9 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 8 (wood); radiation_model_mod albedo_pars; dort zitiert: Roberts et al. (2006) // PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 8 (wood); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |

### 5.3 Boden- und Untergrundstoffe (`boden:*`, 24 Einträge)

| ID | Name | Eigenschaften (Wert & Einheit, Status) | Herkunft & Originalquellen |
| --- | --- | --- | --- |
| `boden:asphalt_with_basalt` | Asphalt (with Basalt) | volumetrische_waermekapazitaet=1.94e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=0.82 W/(m K) [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 pavement_subsurface_pars, pavement_type 2 Asphalt (dort: Masson et al. 2002) [palm_source25101] |
| `boden:basalt` | Basalt | volumetrische_waermekapazitaet=2.85e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=3.5 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `boden:brick` | Brick | volumetrische_waermekapazitaet=1.76e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=1.1 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: heavy brick, Quelle [2] IEA Annex 14 (2100 kg/m³, 840 J/(kg·K)) |
| `boden:cement_concrete` | Cement Concrete | volumetrische_waermekapazitaet=2.2e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=1.65 W/(m K) [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `boden:elastikschicht_gummigranulat` | Elastikschicht Gummigranulat | waermeleitfaehigkeit=0.1 W/(m K) [Korrektur]; volumetrische_waermekapazitaet=378000 J/(m3 K) [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: cellular rubber, Quelle [4] ISO 12524:2000 (270 kg/m³, 1400 J/(kg·K)); Naeherung |
| `boden:granite` | Granite | volumetrische_waermekapazitaet=2.6e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=2.8 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: granite, Quelle [4] ISO 12524:2000 (2600 kg/m³, 1000 J/(kg·K)) |
| `boden:kunstrasen_fasern_verfuellung` | Kunstrasen Fasern+Verfuellung | waermeleitfaehigkeit=0.42 W/(m K) [Korrektur]; volumetrische_waermekapazitaet=630000 J/(m3 K) [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 pavement_subsurface_pars, pavement_type 14 Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] |
| `boden:legacy_basalt` | LEGACY: Basalt | volumetrische_waermekapazitaet=2.85e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=3.5 W/(m K) [Korrektur] | Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `boden:legacy_cement_concrete` | LEGACY: Cement Concrete | volumetrische_waermekapazitaet=2.2e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=1.65 W/(m K) [Korrektur] | Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `boden:legacy_loam` | LEGACY: Loam | wassergehalt_gesaettigt=0.439 m3/m3 [Korrektur]; feldkapazitaet=0.347 m3/m3 [Korrektur]; welkepunkt=0.151 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=1.16e-06 m/s [Korrektur]; restwasser=0.01 m3/m3 [Korrektur]; vg_alpha=3.14 1/m [Korrektur]; vg_n=1.28 [Korrektur]; vg_l=-2.342 [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_loamy_sand` | LEGACY: Loamy Sand | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; feldkapazitaet=0.244 m3/m3 [Korrektur]; welkepunkt=0.059 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur]; restwasser=0.025 m3/m3 [Korrektur]; vg_alpha=3.83 1/m [Korrektur]; vg_n=1.38 [Korrektur]; vg_l=1.25 [Korrektur] | Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_sand` | LEGACY: Sand | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; feldkapazitaet=0.244 m3/m3 [Korrektur]; welkepunkt=0.059 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur]; restwasser=0.025 m3/m3 [Korrektur]; vg_alpha=3.83 1/m [Korrektur]; vg_n=1.38 [Korrektur]; vg_l=1.25 [Korrektur] | Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_sandy_loam` | LEGACY: Sandy Loam | wassergehalt_gesaettigt=0.439 m3/m3 [Korrektur]; feldkapazitaet=0.347 m3/m3 [Korrektur]; welkepunkt=0.151 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=1.16e-06 m/s [Korrektur]; restwasser=0.01 m3/m3 [Korrektur]; vg_alpha=3.14 1/m [Korrektur]; vg_n=1.28 [Korrektur]; vg_l=-2.342 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_wood_planks` | LEGACY: Wood Planks | volumetrische_waermekapazitaet=846000 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=0.12 W/(m K) [Korrektur] | Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |
| `boden:loam` | Loam | wassergehalt_gesaettigt=0.439 m3/m3 [Korrektur]; feldkapazitaet=0.347 m3/m3 [Korrektur]; welkepunkt=0.151 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=1.16e-06 m/s [Korrektur]; restwasser=0.01 m3/m3 [Korrektur]; vg_alpha=3.14 1/m [Korrektur]; vg_n=1.28 [Korrektur]; vg_l=-2.342 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:loamy_sand` | Loamy Sand | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; feldkapazitaet=0.244 m3/m3 [Korrektur]; welkepunkt=0.059 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur]; restwasser=0.025 m3/m3 [Korrektur]; vg_alpha=3.83 1/m [Korrektur]; vg_n=1.38 [Korrektur]; vg_l=1.25 [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:mineral_concrete` | Mineral Concrete | volumetrische_waermekapazitaet=1.8e+06 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=0.96 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Naeherung ungebundenes Mineralgemisch: stone chippings 1800 kg/m³, 1000 J/(kg·K) [iesve_tabelle6] |
| `boden:naeherung_durchlaessiger_kies_schotter` | Naeherung: durchlaessiger Kies/Schotter | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod soil_pars Klasse 1 coarse; PALM-Klasse, Material nicht gemessen |
| `boden:naeherung_ungebundene_mineralische_tragschicht` | Naeherung: ungebundene mineralische Tragschicht | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 [palm_source25101] land_surface_model_mod soil_pars Klasse 1 coarse; PALM-Klasse, Material nicht gemessen |
| `boden:sand` | Sand | wassergehalt_gesaettigt=0.403 m3/m3 [Korrektur]; feldkapazitaet=0.244 m3/m3 [Korrektur]; welkepunkt=0.059 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=6.94e-06 m/s [Korrektur]; restwasser=0.025 m3/m3 [Korrektur]; vg_alpha=3.83 1/m [Korrektur]; vg_n=1.38 [Korrektur]; vg_l=1.25 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:sandy_loam` | Sandy Loam | wassergehalt_gesaettigt=0.439 m3/m3 [Korrektur]; feldkapazitaet=0.347 m3/m3 [Korrektur]; welkepunkt=0.151 m3/m3 [Korrektur]; hydraulische_leitfaehigkeit=1.16e-06 m/s [Korrektur]; restwasser=0.01 m3/m3 [Korrektur]; vg_alpha=3.14 1/m [Korrektur]; vg_n=1.28 [Korrektur]; vg_l=-2.342 [Korrektur] | Projekte: liebig, steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:styrofoam` | Styrofoam | volumetrische_waermekapazitaet=44100 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=0.037 W/(m K) [Korrektur] | Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: EPS 5, Quelle [2] IEA Annex 14 (30 kg/m³, 1470 J/(kg·K)) |
| `boden:tartan_pu_epdm` | Tartan PU/EPDM | waermeleitfaehigkeit=0.12 W/(m K) [Korrektur]; volumetrische_waermekapazitaet=2.12e+06 J/(m3 K) [Korrektur] | Projekte: steinmuehle; Listen: projektlisten:material_quellen.csv // PALM 25.10.1 pavement_subsurface_pars, pavement_type 13 Tartan (dort: Heldens 2010) [palm_source25101] |
| `boden:wood_planks` | Wood Planks | volumetrische_waermekapazitaet=846000 J/(m3 K) [Korrektur]; waermeleitfaehigkeit=0.12 W/(m K) [Korrektur] | Projekte: liebig; Listen: projektlisten:material_quellen.csv // Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |

### 5.4 1D-Pflanzenprofile (`pflanze_1d:*`, 3 Einträge)

| ID | Name | Eigenschaften (Wert & Einheit, Status) | Herkunft & Originalquellen |
| --- | --- | --- | --- |
| `pflanze_1d:legacy_tree_10_m_medium_dense_leafless_base` | LEGACY: Tree 10 m medium dense, leafless base | lai=5.7 m2/m2 [Zuordnung] | Listen: projektlisten:pflanzen_zuordnung.csv // Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `pflanze_1d:legacy_tree_20_m_medium_dense_distinct_crown_layer` | LEGACY: Tree 20 m medium dense.,distinct crown layer | lai=5.7 m2/m2 [Zuordnung] | Listen: projektlisten:pflanzen_zuordnung.csv // Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `pflanze_1d:legacy_tree_20_m_very_dense_distinct_crown_layer` | LEGACY: Tree 20 m very dense, distinct crown layer | lai=6.9 m2/m2 [Zuordnung] | Listen: projektlisten:pflanzen_zuordnung.csv // Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; dicht: 75. Perzentil (P25 4,5 / Median 5,7 / P75 6,9) |

## 6. Quellenverzeichnis und dokumentierte Befunde

### 6.1 Datenquellen aus `materialdatenbank.json` (27 Einträge)

| Quellen-ID | Familie | Version / Commit | Pfad / URL | Lizenz |
| --- | --- | --- | --- | --- |
| `palm:packages/palm/model/src/land_surface_model_mod.f90` | palm | 25.10.1 | `packages/palm/model/src/land_surface_model_mod.f90` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `palm:packages/palm/model/src/plant_canopy_model_mod.f90` | palm | 25.10.1 | `packages/palm/model/src/plant_canopy_model_mod.f90` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `palm:packages/palm/model/src/radiation_model_mod.f90` | palm | 25.10.1 | `packages/palm/model/src/radiation_model_mod.f90` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `palm:packages/palm/model/src/urban_surface_mod.f90` | palm | 25.10.1 | `packages/palm/model/src/urban_surface_mod.f90` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `palm:packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` | palm | 25.10.1 | `packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `palm:packages/static_driver/palm_csd/palm_csd/data/value_defaults.csv` | palm | 25.10.1 | `packages/static_driver/palm_csd/palm_csd/data/value_defaults.csv` | GPL-3.0 (PALM LICENSE; Zahlenextraktion, keine Codeuebernahme) |
| `projektlisten:material_quellen.csv` | projektlisten | – | `material_quellen.csv` | Projektparameter; jeweilige Originalquelle je Wert |
| `projektlisten:pflanzen_zuordnung.csv` | projektlisten | – | `pflanzen_zuordnung.csv` | Projektparameter; jeweilige Originalquelle je Wert |
| `repository:DECISIONS.md` | repository | – | `DECISIONS.md` | Projektdokumentation |
| `repository:core/klimacheck_core/materialkatalog_v0_1.json` | repository | – | `core/klimacheck_core/materialkatalog_v0_1.json` | nicht gesondert geklaert |
| `repository:core/klimacheck_core/palm_baum.py` | repository | – | `core/klimacheck_core/palm_baum.py` | nicht gesondert geklaert |
| `repository:core/klimacheck_core/palm_treiber.py` | repository | – | `core/klimacheck_core/palm_treiber.py` | nicht gesondert geklaert |
| `repository:core/klimacheck_core/vegetation.py` | repository | – | `core/klimacheck_core/vegetation.py` | nicht gesondert geklaert |
| `repository:docs/external-review.md` | repository | – | `docs/external-review.md` | Projektdokumentation |
| `repository:docs/literatur/literatur.bib` | repository | – | `docs/literatur/literatur.bib` | Projektdokumentation |
| `repository:legacy/klimacheck-v0.8/MATERIALPARAMETER.csv` | repository | – | `legacy/klimacheck-v0.8/MATERIALPARAMETER.csv` | nicht gesondert geklaert |
| `repository:legacy/klimacheck-v0.8/app/core.py` | repository | – | `legacy/klimacheck-v0.8/app/core.py` | nicht gesondert geklaert |
| `repository:legacy/klimacheck-v0.8/app/reduced_materials.py` | repository | – | `legacy/klimacheck-v0.8/app/reduced_materials.py` | nicht gesondert geklaert |
| `repository:site/gemeinsam/scripts/envimet_parameter.py` | repository | – | `site/gemeinsam/scripts/envimet_parameter.py` | nicht gesondert geklaert |
| `repository:site/gemeinsam/scripts/envimet_standort.py` | repository | – | `site/gemeinsam/scripts/envimet_standort.py` | nicht gesondert geklaert |
| `repository:site/gemeinsam/scripts/modellkarte_aktualisieren.py` | repository | – | `site/gemeinsam/scripts/modellkarte_aktualisieren.py` | nicht gesondert geklaert |
| `repository:validation/palm/legacy_standort.py` | repository | – | `validation/palm/legacy_standort.py` | nicht gesondert geklaert |
| `repository:validation/palm/les_tag/fall_bauen.py` | repository | – | `validation/palm/les_tag/fall_bauen.py` | nicht gesondert geklaert |
| `repository:validation/palm/schulhof_synthetisch.py` | repository | – | `validation/palm/schulhof_synthetisch.py` | Projektdokumentation |
| `solweig_UMEP-processing:processor/parametersforsolweig.json` | solweig_UMEP-processing | a7798db1698c29fa5ba667e082e7ad564c20e8e8 | `processor/parametersforsolweig.json` | GPL-3.0; Zahlenextraktion, keine Codeuebernahme |
| `solweig_UMEP:SOLWEIG/landcoverclasses_2016a.txt` | solweig_UMEP | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `SOLWEIG/landcoverclasses_2016a.txt` | GPL-3.0; Zahlenextraktion, keine Codeuebernahme |
| `solweig_solweig:pysrc/solweig/data/default_materials.json` | solweig_solweig | c76dacf48dcdac9decda1353348a68df4789482b | `pysrc/solweig/data/default_materials.json` | GPL-3.0; Zahlenextraktion, keine Codeuebernahme |

### 6.2 Dokumentierte Befunde aus `materialdatenbank.json` (`befunde`)

- **N02 (nachgewiesene_Inkonsistenz):** Der OpenData-Rasterizer hat eine eigene CODES-Tabelle ohne: tartan, kunstrasen, tennenbelag, granit_fahrbahn, granit_parktasche. *Konsequenz:* Diese Namen sind im Katalog vorhanden, werden beim Nachkartieren ueber diesen Rasterizer aber als unbekannt gemeldet; der dokumentierte Standard bleibt dort bestehen. Die Web-Massnahmen verwenden den Katalog und sind ein anderer Weg. Keine Aussage ueber bereits gebaute konkrete Projekte.
- **R01 (dokumentierte_Modellreduktion):** Legacy-Hof uebernimmt Materialnamen als PALM-Klassen, nicht die urspruenglichen thermischen Koeffizienten und Albedos. *Konsequenz:* Die gleiche Hofgeometrie ist bisher kein Beleg fuer materialgleiche Legacy-/PALM-Rechnungen. Die Datenbank behaelt die Ausgangswerte und diese Zuordnung getrennt nachvollziehbar.
- **R02 (dokumentierte_Modellreduktion):** Saeulenpflanzen nutzen im aktuellen PALM-Import abhaengig von KC_Klasse Pocock-LAI, konstante Hecken-LAD oder palm_csd-Profil. GREENING ersetzt ENVI-met-Substrat/Pflanze durch PALM-Gruendachvorgaben. *Konsequenz:* Urspruengliche Blatt-/Wurzelprofile und Begruenungsstoffe sind fuer die gemeinsame Referenz erhalten; Modellgleichwertigkeit folgt aus dem bestehenden Import nicht.
- **R03 (dokumentierte_Modellreduktion):** Bei flaechenhafter Pflanze bzw. Gehölz ersetzt der Standortadapter die Profil-Albedo durch die Vegetationsklasse; Albedo 0 wird bewusst als keine Vorgabe behandelt. *Konsequenz:* Profilwerte allein beschreiben nicht die wirksame Zelloptik. Der spaetere Szenenresolver muss Profil/Pflanze gemeinsam auswerten und Nullwert-Semantik explizit erhalten.

### 6.3 Bibliografische Vollzitate

Alle Literaturkürzel in den Tabellen (u. a. `kotthaus2014`, `mosereischl2025`, `franceschi2022`, `iio2014`, `palm_source25101`) sind vollständig in APA 7 in [literatur.md](literatur.md) und maschinenlesbar in [literatur.bib](literatur.bib) nachgewiesen.
