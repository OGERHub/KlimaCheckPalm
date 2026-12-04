# CityTherm (EPFL): Ideen für unseren Ergebnisexplorer

Stand 14.11.2026. Gelesen: [CityTherm-Repository](literatur/literatur.md#citytherm_repo), Commit
75cd511, vollständig geklont. Lizenz GPLv3: Wir übernehmen Ideen, keinen Code.

## Was CityTherm ist

Eine Lehrplattform der EPFL („Urban Climate Education“) mit zwei Teilen:

- **Aufbereitung** (`processing/simulation/process_netcdf.py`, 1225 Zeilen, Python mit xarray): liest
  je Szenario eine ENVI-met-NetCDF-Datei und schreibt kleine JSON-Dateien: Schnitte an sechs
  Zeitpunkten, Zeitreihen an festen Punkten, Tiefenverläufe im Boden, Variablenattribute.
- **Frontend** (`frontend/`, Vue 3, Vuetify, Pinia, MapLibre, three.js): statische Seite ohne
  Server, die nur diese JSON-Dateien lädt.

Inhaltlich: 19 Idealszenarien eines 4 × 4-Baublocks (LCZ 5), gegliedert in sieben Gruppen (Basis,
Stadtform, Baustoffe, Boden, Vegetation, Wasser, Kombinationen); je Szenario Beschreibung,
Analyseschwerpunkt und zugehörige Vorlesung (`processing/simulation/static_assets/scenarios.json`).

## Werkzeuge im Explorer

| Ansicht | Inhalt | Ort im Code |
|---|---|---|
| Szenarien erkunden | eine Größe, viele Szenarien nebeneinander | `graphKinds/heatmap/HeatmapExplorer.vue` |
| Größen erkunden | ein Szenario, viele Größen nebeneinander | `HeatmapVariablesExplorer.vue` |
| Zwei Szenarien vergleichen | Differenz A − B für viele Größen zugleich | `HeatmapComparator.vue` |
| Daten erkunden | Zeitreihen an Punkten, viele Szenarien und Größen | `timeSeries/TimeSeriesExplorer.vue` |
| Zeitreihen vergleichen | Differenz A − B an einem Punkt | `TimeSeriesComparator.vue` |
| Größengruppen | ein Szenario, ganze Gruppen (z. B. alle Wärmeflüsse) an einem Punkt | `TimeSeriesCategoryExplorer.vue` |
| Tiefenverlauf | Bodentemperatur über Tiefe und Zeit | `DepthExplorer.vue`, `charts/DepthChart.vue` |
| Diagramm-Assistent | Schritt für Schritt: Art → Szenarien → Größen → Ort | `ChartDesignerStepper.vue` |
| 3D-Vorschau | Baukörper, Bäume, Wasser des Szenarios | `ScenarioPreview.vue`, `lib/3d/` |

Weitere Bausteine:

- **Größenkatalog in Gruppen**: Wärmeflüsse (fühlbar, latent, Boden), kurzwellig, langwellig,
  Komfort (UTCI, PET), Atmosphäre (T, Feuchte, Wind, T_mrt), Fassade (Strahlung, Wandtemperatur,
  Wärmeübergangskoeffizient), Boden (`process_netcdf.py`, `variable_categories`).
- **Feste Werteskalen je Größe** (`valid_min`, `valid_max`, eigene für Differenzen), umschaltbar
  auf „aus den Daten“ (`HeatmapSettings.vue`). Karten verschiedener Szenarien sind so direkt
  vergleichbar.
- **Lesbare Namen** je Größe (`hardcoded_overrides`) und eigene Farbskalen (`simulationVariablesConfig.ts`).
- **Vertikale Schnitte** (Mitte Straßenschlucht, Mitte Gebäude) neben den horizontalen in Boden-,
  Personen- und Dachhöhe.
- **Adressen je Ansicht**: Szenario, Ebene, Zeit und Größe stehen in der URL
  (`router/index.ts`), Ansichten lassen sich teilen.

## Einschätzung

**Was gut ist und zu uns passt**

1. **Gruppierter Größenkatalog mit Namen, Einheit, Skala.** *(Umgesetzt 14.11.2026 in `groessen.json` mit Erklärungen für Nicht-Meteorologen, Version 0.9.5.)* Unser Erweitert-Modus listet seit heute
   alle Felder roh. Ein Katalog macht daraus Gruppen (Strahlung, Wärmeflüsse, Luft, Boden, Komfort)
   mit deutschen Namen und Einheiten. Er gehört als Datei neben `ergebnisse.py`, nicht in den Code
   (CityTherm hat ihn hart codiert und vermerkt das selbst als offen).
2. **Feste Skalen je Größe, getrennt für Differenzen.** *(Umgesetzt 14.11.2026, `groessen.json`, Version 0.9.3.)* Das löst direkt unser Problem mit
   Ausreißern (Wasser bei 9,85 °C stauchte die Dächer in einen hellen Ton). Vorschlag: feste Skala
   als Vorgabe, „aus den Daten“ (2.–98. Perzentil) als Schalter.
3. **Viele Größen oder viele Varianten nebeneinander.** *(Varianten gegen Basis umgesetzt 14.11.2026, Version 0.9.6, als Hauptansicht „Maßnahmen vergleichen“ 0.9.11; „ein Fall, mehrere Größen“ offen.)* Für unser Projektmodell (Basis gegen
   Varianten je Klima und Rechnung) ist das die natürliche Ansicht: eine Größe, alle Varianten als
   Differenz zur Basis in einem Raster, gleiche Skala.
4. **Größengruppen als Zeitreihe an einem Punkt.** *(Umgesetzt 14.11.2026 als Energiebilanz im Tagesgang, Version 0.9.3.)* Energiebilanz an einem Messpunkt
   (Strahlungsbilanz, fühlbar, latent, Boden) über den Tag zeigt Schülerinnen und Schülern, warum
   eine Fläche heiß wird. PALM liefert die Größen (`rad_net*`, `shf*`, `qsws*`, `ghf*`).
5. **Tiefenverlauf im Boden und in Wänden.** *(Boden umgesetzt 14.11.2026, 3D-Ausgabe `t_soil`, Version 0.9.7. Wände nicht: PALM gibt sie nur als je Schicht und Richtung eigenes 3D-Feld `usm_t_wall_<0–3>` aus, `urban_surface_mod.f90` Z. 292–293, 875–885, 1883–1890; Schicht 0 ist die Innenseite. Offen, ob der Mehraufwand lohnt.)* Gerade für Tartan, Sand, Rasen, Pflaster (Burntest D,
   Steinmühle) aussagekräftig. PALM gibt Boden- und Wandtemperaturen aus; welche Größen im
   Oberflächenmodus kommen, ist im Quelltext zu prüfen, bevor wir es zusagen.
6. **Szenariobeschreibung mit Lernziel.** *(Umgesetzt 14.11.2026 in der Szenariodatei, Version 0.9.4.)* Unsere Varianten (`varianten/<name>.json`) bekommen
   Felder `beschreibung` und `fokus`; die Oberfläche zeigt sie an. Passt zum Schülerlabor.
7. **Ansicht in der Adresse.** *(Umgesetzt 14.11.2026, Version 0.9.4.)* Ein Link auf genau diese Karte zu dieser Zeit ist für Unterricht
   und Berichte nützlich und in unserer Oberfläche mit wenig Aufwand machbar (Zustand in den
   Hash der URL).

**Was nicht passt**

- **Statische Vorab-Aufbereitung in sechs Zeitpunkte.** CityTherm braucht sie, weil es ohne
  Server läuft. Wir lesen NetCDF auf Abruf und sind damit genauer und flexibler; sinnvoll ist bei
  uns höchstens ein Zwischenspeicher je Feld und Zeit.
- **Hart codierte Szenariogeometrie.** Punkte, Schnittlagen und Dachhöhen stehen je Szenarioname
  im Code (`get_plane_slicers_for_scenario`, `make_horizontal_time_series_points`). Bei uns kommen
  Orte aus den Messpunkten der Nutzer und aus dem Paket.
- **Technikstapel.** Vue, Vuetify, MapLibre, three.js und ein Build-Schritt widersprechen dem Ziel,
  KlimaCheck leicht zu halten. Wir bauen die Ideen in die bestehende Seite ohne Framework.
- **ENVI-met-Größen.** Namen und Bedeutungen (`QSWDirHor`, `$Fac_…`) sind ENVI-met. Unsere
  Entsprechungen müssen aus der PALM-Ausgabe kommen und einzeln belegt werden.
- **Keine Tests.** Vitest ist eingerichtet, Testdateien gibt es nicht; die Aufbereitung ist
  ungetestet. Wir übernehmen nichts ungeprüft.

**Vorschlag zur Reihenfolge**

1. Größenkatalog als Datei (Gruppe, Name, Einheit, Skala, Differenzskala, Herkunft in PALM), feste
   Skalen als Vorgabe in allen Karten.
2. Rasteransicht „Varianten gegen Basis“ für eine Größe, dazu „ein Fall, mehrere Größen“.
3. Energiebilanz als Zeitreihe am Messpunkt (Gruppe statt Einzelgröße).
4. Beschreibung und Lernziel je Variante.
5. Ansicht in der Adresse.
6. Tiefenverläufe Boden und Wand (nach Quelltextprüfung der PALM-Ausgabe im Oberflächenmodus).
7. Vertikalschnitt (PALM `section_yz` bzw. aus 3D-Ausgabe), wenn Bedarf besteht.

Nicht übernehmen: statische Aufbereitung, 3D-Vorschau, Framework-Wechsel.
