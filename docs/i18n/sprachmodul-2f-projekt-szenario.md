# Sprachmodul, Meldungen: Bereiche `msg.project.*` und `msg.scenario.*` (Prüfbogen 6)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), B; Regeln der Prüfbögen 2–5 gelten weiter.
Gelesen: `core/klimacheck_core/szenario.py` vollständig (34 `raise`), `szenario_paket.py`; aus
`web/klimacheck_web/speicher.py` Projekte und Szenarien (Z. 250–440, 652–665); aus `server.py` Z. 205–211, 1186–1206,
1302–1308. Läufe (`speicher.py` Z. 159–217, 520–530, 950–975) folgen im Bogen „Lauf und Batch“.

**Laufende Nummer der Maßnahme:** `anwenden` zählt ab 0 (`enumerate`, Z. 234); entschieden ist `index` ab 1
(Runde 8, Z. 72). In den Meldungen heißt der Parameter `index` und zählt ab 1; aus „Maßnahme 0“ wird „Maßnahme 1“.

**Feldnamen in den Meldungen:** Die Maßnahmenprüfung nennt heute die Feldnamen von 1.0 im Text (`baum: kronenansatz
fehlt`). In 1.1 sind sie Feldcodes (`tree.crown_base_height_m`) und erscheinen über `field.<…>.title` (Schicht 4).
Feldcodes, die Schicht 4 noch nicht hat (z. B. `green_facade.fraction`), kommen mit dem Bogen der Oberfläche dazu.

## Vorgeschlagene gemeinsame Codes (neu in `msg.common.*`)

Die Maßnahmenprüfung hat wiederkehrende Muster mit gleicher Bedeutung und gleichem Vertrag (Prüfbogen 1, B2):

| Code | Parameter | Bedeutung |
|---|---|---|
| `msg.common.field_required` | `field` | Pflichtangabe fehlt |
| `msg.common.must_be_positive` | `field` | Wert muss größer 0 sein |
| `msg.common.value_not_allowed` | `field`, `value`, `allowed` (Liste von Codes) | Wert gehört nicht zur erlaubten Menge; die Anzeige übersetzt `allowed` über die Werte-Beschriftungen; `value` wird übersetzt, wenn es ein bekannter Code ist, sonst wörtlich angezeigt |

`msg.common.out_of_range` (vorhanden) gilt für eingeschlossene Grenzen; eine ausgeschlossene Grenze bekommt einen
eigenen Code (B2), hier `building_height_out_of_range`.

## A. Projekte (`speicher.py`, `server.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| speicher 255 | Projektname: 1–24 Zeichen a–z, 0–9, _ | `msg.project.project_name_invalid` | `max_length` = 24 | |
| speicher 258 | Projekt {name} gibt es schon | `msg.project.project_exists` | `project_id` | |
| speicher 309 | Standort {sid!r} unbekannt | `msg.project.project_unknown` | `project_id` (nachgelesen: `_sid` prüft `paket_ordner(sid)`, das über `standort_von` den Projektschlüssel auflöst; `sid` ist also der Projektschlüssel, trotz „Standort“) | |
| server 1306 | Pläne gibt es nur für Standorte im Datenordner ({o} fehlt) | `msg.project.site_folder_missing` | `project_id`; `path` nur Protokoll (lokaler Pfad) | |
| server 211 | Fall ohne lesbare Projekt-/Szenariozuordnung | `msg.project.run_assignment_unknown` | `case_id` (neu) | |
| speicher 383, 390 | Mittelpunkt außerhalb des Eingabebereichs beim Leerprojekt | `msg.project.blank_center_invalid` | – | |
| speicher 385 | Ausdehnung beim Leerprojekt außerhalb der Grenzen | `msg.project.blank_extent_invalid` | `min_m`, `max_m` | |

**Rückwirkung auf Prüfbogen 5:** `profile.py` Z. 431 („Simulation ohne lesbare Projektzuordnung“) hat dieselbe
Bedeutung wie `server.py` Z. 211; beide werden `msg.project.run_assignment_unknown`. Gleicher Parametervertrag:
nachgelesen, an beiden Stellen liegt die Fallkennung vor (`profile.fall_pruefen(sp, p, fall)`, `server.fall_zuordnung(fall)`),
also `case_id` an beiden. Der Status bleibt je Aufrufstelle: 403 in `profile.py`, 400 in `server.py`. Der Code
`msg.teaching_profile.run_project_unknown` entfällt.

## B. Szenarien verwalten (`speicher.py`, `server.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| speicher 323 | Szenarioname: 1–24 Zeichen a–z, 0–9, _ | `msg.scenario.scenario_name_invalid` | `max_length` = 24 | |
| speicher 335 | Szenario {name!r} gibt es nicht | `msg.scenario.scenario_not_found` | `scenario_name` (Runde 8) | |
| speicher 390, 661 | Szenario {name!r} existiert bereits | `msg.scenario.scenario_exists` | `scenario_name` | |
| speicher 348, 368, 381 | Szenariosicherung liegt außerhalb des Projekts | `msg.scenario.backup_outside_project` | – (Schutz gegen Pfade aus der Anfrage) | |
| speicher 378 | Ungültige Szenarioversion | `msg.scenario.version_invalid` | – | |
| speicher 384 | Sicherung verändert: Prüfsumme stimmt nicht | `msg.scenario.backup_checksum_mismatch` | – | |
| speicher 402 | Der Ist-Zustand bekommt keine Beschreibung; eine Variante anlegen | `msg.scenario.baseline_no_description` | – | |
| speicher 404 | Beschreibung höchstens 2000, Lernziel höchstens 300 Zeichen | `msg.common.too_long` (neu) | aufgeteilt in zwei Feldprüfungen: `field` = `scenario.description`, `max_length` 2000; `field` = `scenario.focus`, `max_length` 300 | |
| speicher 414 | Ist-Zustand kann nicht gelöscht werden | `msg.scenario.baseline_not_deletable` | – | |
| server 1203 | Ist bleibt als Referenz erhalten (Archivieren) | `msg.scenario.baseline_not_archivable` | – | |
| server 1190 | Szenarien werden archiviert; Originaldateien bleiben erhalten | `msg.scenario.delete_archives_instead` (403) | – | |
| speicher 421 | Maßnahmen nur in einem Szenario, nicht im Ist-Zustand | `msg.scenario.baseline_no_interventions` | – | |
| speicher 436 | Keine Maßnahme zum Zurücknehmen | `msg.scenario.nothing_to_undo` | – | |
| speicher 657 | Szenario-Datei ohne Liste 'massnahmen' | `msg.scenario.import_without_interventions` | – | |

`speicher.py` Z. 414 ist über die Oberfläche nicht erreichbar (`DELETE /api/szenario` antwortet immer mit Z. 1190); der
Code bleibt für andere Aufrufer.

## C. Maßnahmen prüfen (`szenario.pruefe_massnahme`, `_flaeche`, `_gebaeudewerte`, `_code`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 130 | Unbekannte Maßnahme {typ!r}; erlaubt: {TYPEN} | `msg.scenario.intervention_kind_unknown` | `intervention_kind`, `allowed` | |
| 71 | {typ} braucht genau eines von {formen} | `msg.scenario.intervention_area_one_of` | `intervention_kind`, `allowed` (Flächenformen `circle`, `rectangle`, `quadrilateral`, `polygon`) | |
| 73 | polygon = [[x, y], …] mit mindestens 3 Ecken | `msg.scenario.polygon_invalid` | `min_vertices` = 3 | |
| 75 | viereck = [[x, y], …] (vier Ecken) | `msg.scenario.quadrilateral_invalid` | – | |
| 77 | kreis = [x, y, r] mit r > 0 | `msg.scenario.circle_invalid` | – | |
| 80 | rechteck = [x0, y0, x1, y1] mit x0 < x1, y0 < y1 | `msg.scenario.rectangle_invalid` | – | |
| 124 | Material {name!r} nicht im Katalog {version} | `msg.scenario.material_not_in_catalog` | `material`, `catalog_version` | |
| 137 | vegetation_zellen: art {a!r}; erlaubt {VEG_ARTEN} | `msg.common.value_not_allowed` | `field` = `paint_vegetation.vegetation_kind`, `value`, `allowed` = [`tree`, `hedge`, `none`] | |
| 146 | fassadengruen: geschoss {g!r}; erlaubt {GESCHOSSE} | `msg.common.value_not_allowed` | `field` = `green_facade.floor`, `value` (abgelehnter Wert), `allowed` = [`ground`, `upper`, `both`] | |
| 148 | dachgruen: art {a!r}; erlaubt {DACHARTEN} | `msg.common.value_not_allowed` | `field` = `green_roof.green_roof_kind`, `value`, `allowed` = [`extensive`, `intensive`] | |
| 180 | baum: Dichteklasse {d!r} unbekannt ({dichten}) | `msg.common.value_not_allowed` | `field` = `tree.density`, `value`, `allowed` = Dichteklassen des Katalogs | |
| 139 | vegetation_zellen: hoehe > 0 nötig | `msg.common.must_be_positive` | `field` = `paint_vegetation.height_m` | |
| 167 | palm_baum: {k} muss > 0 sein | `msg.common.must_be_positive` | `field` (`palm_tree.height_m` usw.) | |
| 164 | palm_baum: {k} fehlt | `msg.common.field_required` | `field` | |
| 175 | baum: {k} fehlt | `msg.common.field_required` | `field` | |
| 144 | {typ}: anteil 0 bis 1 | `msg.common.out_of_range` | `field` = `green_facade.fraction` bzw. `green_roof.fraction`, `min` 0, `max` 1 (eingeschlossen) | |
| 169 | palm_baum: form 1–6 | `msg.common.out_of_range` | `field` = `palm_tree.shape`, `min` 1, `max` 6 | |
| 191 | {typ}: gebaeudetyp 1–6 (PALM building_type) | `msg.common.out_of_range` | `field` = `building.palm_building_type` (Runde 8), `min` 1, `max` 6: die tatsächlich geprüfte Grenze (`GEBAEUDETYPEN = range(1, 7)`, Z. 61). Typ 7 ist bewusst ausgeschlossen (Kommentar „7 = Brücke, nicht als Gebäude“); die Materialdatenbank führt `palm:building_type:7`, weil PALM den Typ kennt. Der Unterschied zwischen Szenarioauswahl und Katalog ist in Runde 8, Nachprüfung 1 festgehalten | |
| 189 | {typ}: hoehe über 0 bis {HOEHE_MAX:g} m | `msg.scenario.building_height_out_of_range` | `max_m` = 300 (untere Grenze ausgeschlossen, deshalb nicht `out_of_range`) | |
| 157, 183 | gebaeude_aendern: x und y nötig / {typ}: x und y nötig | `msg.scenario.position_required` | `intervention_kind` | |
| 159 | gebaeude_aendern: mindestens eines von hoehe, gebaeudetyp, wand, dach | `msg.scenario.modify_building_nothing_set` | – | |
| 177 | baum: 0 <= kronenansatz < hoehe und kronenradius > 0 | `msg.scenario.tree_dimensions_invalid` | – (nicht `msg.case_build.tree_dimensions_implausible`: dort mit Baumnummer und Maßen aus dem Paket) | |
| 194 | {typ}: {k} ist ein Materialcode >= 0 | `msg.scenario.material_code_invalid` | `field` (`building.wall_record_id`, `building.roof_record_id`: Gebäudesätze des Standortpakets, Runde 8) | |
| 203 | {typ}: {k} = {c} ist kein Gebäudesatz dieses Standorts ({sätze}) | `msg.scenario.building_set_unknown` | `field` (`building.wall_record_id`, `building.roof_record_id`), `code`, `allowed` | |

## D. Maßnahmen anwenden (`szenario.anwenden`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 255 | Maßnahme {i}: {typ} trifft kein Gebäude | `msg.scenario.intervention_hits_no_building` | `index`, `intervention_kind` | |
| 291 | Maßnahme {i}: Abriss trifft kein Gebäude | `msg.scenario.intervention_hits_no_building` (zusammengelegt mit Z. 255) | `index`, `intervention_kind` = `demolition` | |
| 270 | Maßnahme {i}: Neubau trifft keine Zelle (Fläche kleiner als eine Zelle?) | `msg.scenario.new_building_no_cell` | `index` | |
| 306 | Maßnahme {i}: an dieser Stelle steht kein Gebäude | `msg.scenario.no_building_at_point` | `index` | |
| 317 | Maßnahme {i}: Baum außerhalb des Gebiets | `msg.scenario.tree_outside_domain` | `index` | |
| 319 | Maßnahme {i}: Baumstamm steht auf einem Gebäude | `msg.scenario.tree_on_building` | `index` | |
| 333 | Maßnahme {i}: kein PALM-Baum innerhalb von 2 m | `msg.scenario.no_tree_within` | `index`, `tree_kind` = `palm_tree`, `radius_m` = 2 | |
| 342 | Maßnahme {i}: kein Baum innerhalb von {r} m | `msg.scenario.no_tree_within` | `index`, `tree_kind` = `tree`, `radius_m` | |
| 338 | Maßnahme {i}: kein Baum vorhanden | `msg.scenario.no_tree_present` | `index` | |
| 323, 328 | Herkunft „Szenario: geplant“ (+ „ (Art)“) | kein Meldungstext: Herkunftscode `scenario_planned`; das freie Etikett `art` steht als `species_label` (Runde 8, Z. 60) daneben, nicht im Herkunftstext | – | |

## E. Szenario-Paket (`szenario_paket.py`)

| Z. | Text heute | Behandlung | Parameter | OK? |
|---:|---|---|---|---|
| 165 | {ziel} gibt es schon; ein Szenario-Paket wird nicht überschrieben (`FileExistsError`) | `msg.export.scenario_package_exists` | `package` (Ordnername); `path` nur Protokoll | |
| 183 | GeoTIFF-Etikett „Szenario minus Basis“ | Schicht 3 (Exporte, Runde 10: neue Exporte englisch) | – | |
| 190 | `hinweis` im Manifest | Schicht 3 | – | |

## Abgleich mit früheren Runden (22.11.2026, beim Erstellen dieses Bogens)

Beim Nachlesen der Runden 1 und 4 fielen zwei Abweichungen in früheren Meldungsbögen auf; sie sind dort berichtigt:
- Herkunft der Baumparameter (Prüfbogen 1, E): Feld `provenance.<quantity>`, Wert `intervention` statt
  `scenario_measure`, `palm_csd_tree_defaults` statt `palm_csd_default` (Runde 1, geprüfte Fassung).
- Windrichtung (Prüfbogen 3, D): Feld `wind_direction_method` (Runde 4), Wert `cli_option` statt `cli_override`,
  `vector_mean` mit Parametern statt `vector_mean_speed_weighted` (kürzere Form aus Runde 4, Frage 3).

## Zusammenfassung

| | Anzahl |
|---|---:|
| Meldungsstellen | 5 Projekt, 17 Szenario verwalten, 25 Maßnahmen prüfen, 9 Maßnahmen anwenden, 1 Paket = 57 |
| neue Codes `msg.project.*` | 5 |
| neue Codes `msg.scenario.*` | 33 |
| neue gemeinsame Codes `msg.common.*` | 4 (`field_required`, `must_be_positive`, `value_not_allowed`, `too_long`) |
| Stellen auf `msg.common.*` | 12 (Z. 404 als zwei Feldprüfungen gezählt: 13 Prüfungen) |
| `msg.export.*` | 1 |
| Wertcodes statt Text | 1 (Herkunft `scenario_planned`) |
| Schicht 3 | 2 |
| entfällt durch Zusammenlegung | `msg.teaching_profile.run_project_unknown` (Prüfbogen 5) |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Vier gemeinsame Codes mit den angegebenen Parameterverträgen: `field_required` (`field`), `must_be_positive`
   (`field`), `value_not_allowed` (`field`, `value`, `allowed`), `too_long` (`field`, `max_length`).
2. Projektschlüssel als `project_id`; nachgelesen: `sid` ist an diesen Stellen der Projektschlüssel.
3. Herkunftscode `scenario_planned`; das freie Artetikett bleibt separat als `species_label`.
4. Kennungen und Feldcodes nach Runde 8: `scenario_name`, `palm_building_type`, `wall_record_id`, `roof_record_id`.
5. `run_assignment_unknown` mit `case_id` an beiden Aufrufstellen; Status 400 bzw. 403 bleibt je Stelle.
