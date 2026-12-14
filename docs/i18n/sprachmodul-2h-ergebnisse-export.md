# Sprachmodul, Meldungen: Ergebnisse, Export, Pläne, Neuigkeiten (Prüfbogen 8)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Letzter Meldungsbogen. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), B; Regeln der
Prüfbögen 2–7 gelten weiter. Gelesen: `web/klimacheck_web/ergebnisse.py`, `schnitte.py`, `vorschau.py`, `plan.py`,
`neuigkeiten.py`, `modellexport.py`, `core/klimacheck_core/modellexport.py`, `komfort.py`, `referenzvergleich.py`
vollständig; aus `server.py` die Ergebnis- und Vergleichswege (Z. 1455–1530, 1880–2030).

**Abgrenzung:** Titel, Einheiten und Varianten der Größen sind Schicht 4 (erledigt). Texte, die in exportierte
Dateien geschrieben werden (GeoPackage, NetCDF, GeoTIFF, Manifeste), sind Schicht 3 (Berichte und Exporte) und stehen
unten nur als Verweis. Für Exporte gelten nach Runde 10 drei getrennte Regeln:
- **Technische Bezeichner** (Dateinamen, Feld- und Tagnamen, Codes): englisch und sprachneutral.
- **GeoTIFF-Titel:** zweisprachig im Tag (`title_de`, `title_en`), weil QGIS die Datei ohne Sprachmodul liest.
- **README des Exports** (`README.txt`): in der beim Export gewählten Oberflächensprache, Inhalt aus dem Sprachmodul.

## A. Ergebnisse lesen und vergleichen (`msg.results.*`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| ergebnisse 547 | Größe {groesse!r} unbekannt | `msg.results.quantity_unknown` | `quantity` (wörtlich, da unbekannt) | |
| ergebnisse 202 | Größe {groesse!r} gibt es in der Vorschau nicht | `msg.results.quantity_not_in_preview` | `quantity` | |
| server 1888, 1967 | {fall}: Größe {groesse!r} nicht in der Ausgabe | `msg.results.quantity_not_in_output` | `case_id`, `quantity` | |
| server 1891 | {vergleich}: keine Ausgabe für {groesse} | `msg.results.no_output_for_quantity` | `case_id`, `quantity` | |
| server 1894 | {vergleich} hat keine Ausgabe um {ortszeit:.2f} Uhr Ortszeit | `msg.results.no_output_at_time` | `case_id`, `local_time_h` (Zahl; Anzeige formatiert als Uhrzeit) | |
| server | Die Karten liegen auf unterschiedlichen Gittern. Eine Differenzkarte ist hier nicht möglich. | `msg.results.comparison_grid_mismatch` | – | Englisch maschinell. |
| server 1897 | Kern {shape} und {shape} verschieden: Fälle nicht vergleichbar | `msg.results.cores_differ` | `shape`, `other_shape` | |
| ergebnisse 357 | Ausgabeart {art!r} unbekannt | `msg.common.value_not_allowed` | `field` = `output_kind`, `value`, `allowed` = [`xy`, `av`, `3d`, `mask`, `mask_av`] | |
| ergebnisse 360, 557 | Keine {art}-Ausgabe für {fall} | `msg.results.no_output_kind` | `case_id`, `output_kind` | |
| ergebnisse 365 | {name} fehlt in {datei} | `msg.results.output_variable_missing` | `variable` (PALM-Name, wörtlich), `output_kind` (statt Dateiname; Datei nur Protokoll) | |
| ergebnisse 383 | {fall}: keine gültige Luftvorgabe in der untersten Ausgabehöhe | `msg.results.no_valid_lowest_air` | `case_id` | |
| ergebnisse 399 | {fall}: keine xy-Ausgabe zur T_mrt-Zeit {t:.0f} s | `msg.results.no_xy_at_mrt_time` | `case_id`, `time_s` | |
| ergebnisse 606 | {fall}: keine Bodentemperatur in der Ausgabe (Fall vor Version 0.9.7 gebaut) | `msg.results.no_soil_temperature` | `case_id`, `min_version` = `0.9.7` | |
| server 2003 | {fall}: keine Energiebilanz in der Ausgabe (rad_net*, shf*, qsws*, ghf*) | `msg.results.no_energy_balance` | `case_id` | |
| ergebnisse 515, 522, 530 | Kernmaske fehlt / EPSG-Code fehlt im gespeicherten Static / Raumbezug enthält ungültige Zahlen | `msg.results.georeference_unavailable` | `diagnostic_detail` nur Protokoll (Struktur der gespeicherten Fallausgabe) | |
| ergebnisse 536 | Hinweis „Projizierter Raumbezug dieses Falls nicht verfügbar: {e}“ (Rückgabe statt Fehler) | `msg.results.georeference_unavailable` (derselbe Code wie Z. 515), hier als **Hinweis**: bei erfolgreicher Antwort in `notices` ausgegeben, nicht als Fehler | `diagnostic_detail` nur Protokoll | |
| server 1458 | höchstens 20 Messpunkte | `msg.results.location_count` | `min_count` = 0, `max_count` = 20 | |
| server 2016 | 1 bis 20 Messpunkte oder Flächen | `msg.results.location_count` | `min_count` = 1, `max_count` = 20 | |
| server 2020 | Hinweis: Vergleich {v} hat diese Größe nicht; Tagesgang ohne Vergleich. | `msg.results.comparison_lacks_quantity` (Hinweis, kein Fehler) | `case_id` | |
| server 2024 | Hinweis: Vergleich {v} ohne 30-min-Mittel: dort Momentanwerte. | `msg.results.comparison_instantaneous` (Hinweis) | `case_id` | |
| server 1934 | Uhrzeit 0 bis 24 (Schatten) | `msg.common.out_of_range` | `field` = `shade.local_time_h`, `min` 0, `max` 24 (eingeschlossen) | |
| server 1526 | keine solche Grafik (404) | `msg.results.graphic_not_found` | – | |
| komfort 59 | pythermalcomfort fehlt: in der Projekt-venv pip install -r web/requirements.txt | `msg.results.dependency_missing` (`RuntimeError`, 500) | `package` = `pythermalcomfort`; `diagnostic_detail` nur Protokoll (Installationsbefehl) | |
| referenzvergleich 24 | Toleranzen müssen endlich und nicht negativ sein | englisch im Code (nur `scripts/referenz_vergleichen.py`) | – | |

## B. Schnitte und Vorschau (`schnitte.py`, `vorschau.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| schnitte 26 | Schnitte sind nur für fertig abgeschlossene Simulationen verfügbar | `msg.results.sections_finished_only` | – | |
| schnitte 29 | Räumliche Luftschnitte sind nur für LES-Läufe verfügbar | `msg.results.sections_les_only` | – | |
| schnitte 49 | Keine räumliche 3D-Ausgabe vorhanden; vorhandene XY-Ebenen ergeben kein Luftvolumen | `msg.results.no_3d_output` | – | |
| schnitte 102 | Die gewählte 3D-Datei {name} enthält keines der Luftvolumenfelder theta, q, u, v, w … | `msg.results.no_air_volume_fields` | `fields` = [`theta`, `q`, `u`, `v`, `w`]; Dateiname nur Protokoll | |
| schnitte 118 | Größe oder Schnittachse nicht verfügbar | `msg.results.section_axis_unavailable` | – | |
| schnitte 120 | Position und Zeit müssen endlich sein | `msg.results.section_position_not_finite` | – | |
| schnitte 125 | Diese Größe fehlt in der 3D-Ausgabe | `msg.results.quantity_not_in_3d` | (neu: `quantity`) | |
| schnitte 130 | Diese Position ist kein gespeicherter Gitterpunkt | `msg.results.position_not_grid_point` | – | |
| schnitte 133 | Keine vollständigen Ausgabezeitpunkte | `msg.results.no_complete_times` | – | |
| schnitte 99 | 3D-Ausgabe hat keine eindeutigen vollständigen Zeitpunkte | `msg.results.no_complete_times` (zusammengelegt mit Z. 133) | – | |
| schnitte 136 | Keine 3D-Ausgabe zur gewählten Uhrzeit | `msg.results.no_3d_at_time` | – | |
| schnitte 32, 35, 39, 55, 57, 64, 67, 70, 80, 85 | Zellweite, Kernmaske, Koordinaten, Einheiten, Dimensionen der 3D-Ausgabe | `msg.results.output_structure_invalid` | `diagnostic_detail` nur Protokoll (englisch, wie Prüfbogen 4, D) | |
| vorschau 67, 86 | keine PLOT2D_XY-Dateien in {tmp} / PLOT2D_XY: Reihenfolge passt nicht zur Namelist | `msg.results.preview_unavailable` | `path`, `diagnostic_detail` nur Protokoll | |

## C. Modellexport (`msg.export.*`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| web modellexport 18 | Dieser Fall besitzt keinen eingefrorenen Domainzustand; keine Rekonstruktion aus dem aktuellen Projekt | `msg.export.no_frozen_domain` | – | |
| web modellexport 20, 28 | Gespeicherter Domainzustand verändert; Export gesperrt | `msg.export.domain_changed` | – | |
| web modellexport 22 | Vollständiges Eingabearchiv vor dem Start oder nach Laufende exportieren; … | `msg.export.inputs_while_running` | – | |
| web modellexport 26 | Kein unverändertes, beim Bau gebundenes Fallrezept vorhanden | `msg.export.recipe_changed_or_missing` | – | |
| web modellexport 30 | Unbekanntes Exportformat | `msg.common.value_not_allowed` | `field` = `export_format`, `value`, `allowed` = [`gpkg`, `netcdf`, `domain`] | |
| core modellexport 97 | Kein gespeicherter KlimaCheck-Domainzustand | `msg.export.no_frozen_domain` (gleiche Bedeutung wie web Z. 18) | – | |
| core modellexport 226 | Eingabearchiv unvollständig: {name} fehlt | `msg.export.input_missing` | `input` (Eingabename, nicht Pfad) | |
| core modellexport 229 | LES-Meteotreiber noch nicht erzeugt; vollständiger Export erst nach dessen Vorbereitung | `msg.export.les_driver_not_ready` | – | |
| core modellexport 236 | Eingabeverweis außerhalb des Jobordners; kein Export | `msg.export.input_outside_jobs` | `path` nur Protokoll | |
| core modellexport 264 | Eingabe während Export verändert: {name} | `msg.export.input_changed_during_export` | `input` | |
| core modellexport 37 | {p} bereits vorhanden (`FileExistsError`) | `msg.export.target_exists` | `path` nur Protokoll | |
| core modellexport 57, 59, 199 | Domainraster gleiche Form / nur endliche Werte / NetCDF-Datentyp | `msg.export.data_invalid` | `diagnostic_detail` nur Protokoll | |
| core modellexport 63, 86, 88, 117, 160, 241 | `stufe`, `bedeutung`, `orientierung`, `hinweis` in den exportierten Dateien | Schicht 3 (Runde 10) | – | |
| szenario_paket 165 | Szenario-Paket existiert (Prüfbogen 6, E) | `msg.export.scenario_package_exists` | `package` (öffentlicher Ordnername); `path` nur Protokoll | |

### Analyseexport (`export.py`)

| Datei | Zeilen | Meldung | Schlüssel | Parameter |
|---|---|---|---|---|
| `export.py` | 108 | Standort und Ausgaberaster haben unterschiedliche Formen | `msg.results.georeference_unavailable` | `diagnostic_detail` nur Protokoll |
| `export.py` | 204, 292 | Keine exportierbaren Größen | `msg.qgis.no_exportable_quantities` | `case_id` |
| `export.py` | 235 | Zeitindex außerhalb der Ausgabe | `msg.qgis.time_index_invalid` | `case_id`, `index` |

## D. Pläne (`plan.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 171 | Nur GeoTIFF (.tif). Fotos und PDF erst in QGIS georeferenzieren (Layer › Georeferenzierer …) | `msg.plan.geotiff_only` | – (Vorlage ohne Menüpfad: „Fotos und PDF erst in QGIS mit dem Georeferenzierer vorbereiten und als GeoTIFF speichern“; ein lokalisierter Menüpfad nur, wenn er für die unterstützte QGIS-Version geprüft ist) | |
| 174 | Leere Datei | `msg.plan.empty_file` | – | |
| 176 | Plan größer als {n} MB | `msg.plan.too_large` | `max_mb` | |
| 181 | {datei}: kein Koordinatensystem. Erst in QGIS georeferenzieren (… EPSG:25832) | `msg.plan.no_crs` | `file_name` (gemeinsamer Vertrag mit Z. 119). Die CRS-Empfehlung steht nicht in der Meldung, sondern im Upload-Hinweis der Oberfläche, und zwar das CRS des Standorts (`paket.json` `epsg`) statt fest 25832 | |
| 119 | {name}: kein Koordinatensystem (Plan lesen) | `msg.plan.no_crs` | `file_name` | |
| 184 | {datei}: keine Georeferenz (Einheitstransformation) | `msg.plan.no_georeference` | `file_name` | |
| 189 | {datei}: kein lesbares GeoTIFF ({e}) | `msg.plan.unreadable_geotiff` | `file_name`; `diagnostic_detail` nur Protokoll | |
| 191 | {datei}: Plan überdeckt das Gebiet des Standorts nicht (Koordinatensystem prüfen) | `msg.plan.outside_site` | `file_name` | |
| 32 | Dateiname ohne verwendbare Zeichen | `msg.plan.file_name_unusable` | – | |
| 158 | Planname ungültig | `msg.plan.plan_name_invalid` | – | |
| 163 | Plan {name} nicht vorhanden (`FileNotFoundError`) | `msg.plan.plan_not_found` | `plan_name` | |
| 210 | `verwendung` „nur Zeichenvorlage, nicht Teil des Modells“ | Wertcode `drawing_template_only` (Prüfbogen 1, E) | – | |

`file_name` ist der hochgeladene Dateiname des Nutzers (kein Serverpfad) und darf in der Antwort stehen.

## E. Neuigkeiten (`neuigkeiten.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 17 | Neuigkeit benötigt Titel, Text und Hilfelink | `msg.news.fields_required` | – | |
| 20 | Ungültige Neuigkeit: {feld} (falscher Typ) | `msg.common.text_required` | `field` | |
| 20 | Ungültige Neuigkeit: {feld} (Überlänge) | `msg.common.too_long` | `field`, `max_length` (`news.title` 160, `news.text` 12000, `news.link` 160) | |
| 22 | Titel und Text dürfen nicht leer sein | `msg.common.field_required` | `field` (`news.title`, `news.text`) | |
| 26 | Hilfelink muss auf /hilfe oder einen Hilfeabschnitt verweisen | `msg.news.help_link_invalid` | – | |
| 59 | Unbekannte Neuigkeitenaktion | `msg.news.action_unknown` | `action` | |
| 63 | Neuigkeiten wurden inzwischen geändert; bitte neu laden | `msg.news.changed_reload` (`Konflikt`, 409) | – | |
| 41, 46, 49 | Neuigkeitendatei / Veröffentlichung / Veröffentlichungskennung ungültig | `msg.news.file_invalid` | `diagnostic_detail` nur Protokoll | |
| 36, 37 | Eingebaute erste Neuigkeit (Titel und Text) | vor dem ersten Speichern die Vorlagentexte `ui.news.initial_title` und `ui.news.initial_text`; gespeicherte Neuigkeit als Freitext | – | |

Neuigkeiten selbst sind von Admins verfasster Inhalt: Titel und Text werden Sprachobjekte (Freitext mit Sprachkennung,
README), nicht Modulschlüssel.

## Zusammenfassung

| | Anzahl |
|---|---:|
| neue Codes `msg.results.*` | 30 |
| neue Codes `msg.export.*` | 10 (dazu `scenario_package_exists` aus Prüfbogen 6) |
| neue Codes `msg.plan.*` | 10 |
| neue Codes `msg.news.*` | 5 |
| auf `msg.common.*` | 5 Stellen mit 6 Prüfungen (`value_not_allowed` 2, `out_of_range` 1, `too_long` 1, `text_required` 1, `field_required` 1) |
| neuer gemeinsamer Code | `msg.common.text_required` (`field`: Wert muss Text sein) |
| gebündelt mit `diagnostic_detail` | getrennt nach Vorgang: Ergebnis (`results.output_structure_invalid` 10, `results.georeference_unavailable`: 3 Fehlerstellen + 1 Hinweis in `notices`), Export (`export.data_invalid` 3), Neuigkeiten (`news.file_invalid` 3) |
| Schicht 3 (Exportdateien) | 6 Stellen in `core/klimacheck_core/modellexport.py`, 2 in `referenzvergleich.py` |
| englisch im Code | `referenzvergleich.py` Z. 24 |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Strukturfehler gebündelt, getrennt nach Ergebnis und Export; die öffentliche Meldung benennt den betroffenen
   Vorgang, `diagnostic_detail` bleibt im Serverprotokoll.
2. Hinweise in der erfolgreichen Antwort als `notices: [{code, params}, …]`; die beiden Vergleichshinweise (Z. 2020,
   2024) werden einzeln angezeigt.
3. QGIS: Vorlage ohne Menüpfad („mit dem Georeferenzierer vorbereiten“); ein lokalisierter Menüpfad nur nach Prüfung
   für die unterstützte QGIS-Version.
4. `scenario_package_exists` mit `package`; `no_crs` nur mit `file_name`, CRS-Empfehlung im Upload-Hinweis passend zum
   Standort; Neuigkeiten: `text_required` für falschen Typ, `too_long` nur bei Überlänge.
5. Exportsprachen: technische Bezeichner englisch, GeoTIFF-Titel zweisprachig, README in der Oberflächensprache.
