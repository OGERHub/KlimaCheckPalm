# Sprachmodul, Meldungen: Bereiche `msg.case_recipe.*` und `msg.forcing.*` (Prüfbogen 3)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), Abschnitt B; Regeln aus
[Prüfbogen 2](sprachmodul-2b-fallbau.md) gelten weiter (Sammelmeldungen, lokale Pfade nur im Serverprotokoll).
Vollständig gelesen: `core/klimacheck_core/fallrezept.py`, `laufkennzeichnung.py`, `antrieb.py`; aus
`web/klimacheck_web/speicher.py` die Abschnitte Messreihen und Meteo-Profile (Z. 585–645), Fall vorbereiten
(Z. 732–790), Rezept prüfen, kopieren und bauen (Z. 834–945); aus `server.py` die Rezeptformular-Route
`formular_speichern` (Z. 1638–1690) und die Freigabeprüfung für `/api/antrieb` (Z. 158).

Zuordnung nach fachlichem Vorgang (Prüfbogen 1, B1): Alles zum Wetter (Meteo-Profil, Messreihe, ideale Wetterwerte,
Mindestwind) steht unter `msg.forcing.*`, auch wenn es aus `fallrezept.py` oder `speicher.py` kommt. Gegenüber der
Probe in Prüfbogen 1, Abschnitt D ändert sich damit ein Code: `fallrezept.py` Z. 96 heißt `msg.forcing.wind_min_requires_series`
statt `msg.case_recipe.…`.

## A. Fallrezept (`fallrezept.py`): Stand aus Prüfbogen 1, D

Die 37 Stellen und 35 Codes aus Prüfbogen 1, D gelten unverändert, mit zwei Anpassungen:

| Z. | Änderung | OK? |
|---:|---|---|
| 96 | `msg.forcing.wind_min_requires_series` (Bereich nach Vorgang); zusammengelegt mit `speicher.py` Z. 780 (gleicher Satz, gleiche Prüfung) | |
| 62 | `msg.common.out_of_range` gilt auch für `wasser_temperatur` (0–40) und `wind_min` (0–10); dieselben Grenzen prüfen `speicher.py` Z. 639, 843 und `antrieb.py` Z. 175, alle eingeschlossen. Diese drei Stellen werden ebenfalls `msg.common.out_of_range` (`field` = `forcing.water_temperature_c` bzw. `simulation.wind_min_ms`, `min`, `max`) | |

Die drei Stellen ausdrücklich:

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| speicher 639 | Wassertemperatur: 0 bis 40 °C | `msg.common.out_of_range` | `field`, `min`, `max` (`forcing.water_temperature_c`, 0–40) | |
| speicher 843 | Wassertemperatur: 0–40 °C | `msg.common.out_of_range` | `field`, `min`, `max` (`forcing.water_temperature_c`, 0–40) | |
| antrieb 175 | Mindestwind: 0 bis 10 m/s | `msg.common.out_of_range` | `field`, `min`, `max` (`simulation.wind_min_ms`, 0–10) | |

## B. Laufkennzeichnung (`laufkennzeichnung.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 9 | {feld}: 1–80 Zeichen erforderlich | `msg.case_recipe.run_label_text_length` | `field` (`purpose`, `tag`), `max_length` = 80 | |
| 11 | {feld}: keine Steuerzeichen oder HTML | `msg.case_recipe.run_label_text_invalid` | `field` | |
| 20 | Tags: Liste mit höchstens 20 Einträgen | `msg.case_recipe.run_label_too_many_tags` | `max_count` = 20 | |
| 46 | Ungültige Laufkennzeichnung | `msg.case_recipe.run_label_invalid` | – | |
| 48 | Laufkennzeichnung ohne Zweck oder Tags | `msg.case_recipe.run_label_incomplete` | – | |

**Automatische Kennzeichnung (Z. 27–39) ist kein Meldungstext:** Zweck und Tags werden Codes nach README „Zweck und
Tags“: `Bezugsfall` → `reference_case`, `Maßnahmenvergleich` → `intervention_comparison`, `Streuungsanalyse` →
`ensemble_spread`; `istzustand` → `baseline`, `bäume` → `trees`, `beläge` → `pavements`, `dachbegrünung` → `green_roofs`,
`fassadenbegrünung` → `green_facades`, `les-streuung` → `les_ensemble`, `prüffall` → `test_case`.
**Tag je Maßnahmentyp** (entschieden 22.11.): Für jeden Typ aus Runde 8 ist festgelegt, welchen Tag die automatische
Kennzeichnung erzeugt. Heute gehen Typen ohne Eintrag in der Namenstabelle (Z. 31–32) roh als Tag durch.

| Typ 1.0 | Typ 1.1 (Runde 8) | Tag heute | Tag 1.1 | OK? |
|---|---|---|---|---|
| `belag` | `pavement` | `beläge` | `pavements` | |
| `baum` | `tree` | `bäume` | `trees` | |
| `palm_baum` | `palm_tree` | `bäume` | `trees` | |
| `baum_entfernen` | `remove_tree` | roh `baum_entfernen` | `trees` | entschieden 22.11. |
| `palm_baum_entfernen` | `remove_palm_tree` | roh `palm_baum_entfernen` | `trees` | entschieden 22.11. |
| `vegetation_zellen` | `paint_vegetation` | roh `vegetation_zellen` | `vegetation` (neu) | |
| `fassadengruen` | `green_facade` | `fassadenbegrünung` | `green_facades` | |
| `dachgruen` | `green_roof` | `dachbegrünung` | `green_roofs` | |
| `gebaeude` | `new_building` | roh `gebaeude` | `buildings` (neu) | entschieden 22.11. |
| `abriss` | `demolition` | roh `abriss` | `buildings` | entschieden 22.11. |
| `gebaeude_aendern` | `modify_building` | roh `gebaeude_aendern` | `buildings` | entschieden 22.11. |

Ein unbekannter Typ ohne Zuordnung wird beim automatischen Tagging ausgelassen; ein Test prüft, dass jeder Typ aus
`szenario.TYPEN` eine Zeile in der Tabelle hat. Frei vergebene Tags bleiben davon unberührt.
`quelle: "hinterlegt"` → Wertcode `stored`.

**Altbestand Laufkennzeichnung:** nur automatische Werte (`automatisch.zweck`/`.tags` = true), dort eindeutig über die
Tabelle oben: im Datenordner `Bezugsfall` 15-mal, `Maßnahmenvergleich` 2-mal; Tags `istzustand` 15, `bäume` 1,
`beläge` 1, `vegetation_zellen` 1 (in `*_fall.json`, `*_rezept.json`, `*_bericht*.json`, `batch.json`,
`*_kennzeichnung.json`). Freie Werte gibt es im Bestand nicht; sie würden Freitext mit Sprachkennung `de`.

| Gespeicherter Wert (automatisch) | Migration | Vorkommen |
|---|---|---:|
| Zweck `Bezugsfall` | `reference_case` | 15 |
| Zweck `Maßnahmenvergleich` | `intervention_comparison` | 2 |
| Tag `istzustand` | `baseline` | 15 |
| Tag `bäume` | `trees` | 1 |
| Tag `beläge` | `pavements` | 1 |
| Tag `vegetation_zellen` (roher Typ) | `vegetation` | 1 |

Die übrigen Werte der Tabellen oben (`Streuungsanalyse`, `dachbegrünung`, `fassadenbegrünung`, `les-streuung`,
`prüffall`, rohe Typnamen) werden gleich abgebildet, kommen im Bestand aber nicht vor.

## C. Fall aus Rezept vorbereiten und bauen (`speicher.py`, `server.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| speicher 738 | Fallname {fall} länger als 80 Zeichen (PALM run_identifier) | `msg.case_recipe.case_id_too_long` | `case_id`, `max_length` = 80 | |
| speicher 893 | Rezept gehört nicht zu diesem Jobordner | `msg.case_recipe.recipe_wrong_job_folder` | – | |
| speicher 912 | Abgeschlossener Lauf bleibt unverändert; ein neues Fallrezept verwenden | `msg.case_recipe.run_finished_unchanged` | – | |
| speicher 917 | Dieser Fall wird bereits gebaut | `msg.case_recipe.build_in_progress` | – | |
| speicher 924 | Fall bereits gebaut; Starten in der Simulationstabelle | `msg.case_recipe.already_built` | – | |
| speicher 929 | Dieser Fall gehört zu einem Batch; bitte dort bauen und starten | `msg.case_recipe.belongs_to_batch` | (neu: `batch_id`, steht in `notizen.batch`) | |
| speicher 942 | fall_bauen fehlgeschlagen: + stderr | `msg.case_build.build_failed` (Bereich Fallbau) | `case_id` (öffentlich); `stderr` und `command` **nur Protokoll** (enthalten lokale Pfade) | |
| server 1645 | Unbekannter Arbeitsablauf | `msg.case_recipe.workflow_unknown` | (neu: `workflow`) | |
| server 1653 | Entdecken verwendet ausschließlich die Oberflächenrechnung | `msg.case_recipe.explore_surface_mode_only` | – | |
| server 1658 | Prüfsumme der Rezeptvorlage fehlt | `msg.case_recipe.template_checksum_missing` | – | |
| server 1661 | Vorlage gehört zu einem anderen Projekt/Szenario; neuen Fall einstellen | `msg.case_recipe.template_other_project` | – | |

Die Freigabe- und Profilprüfungen derselben Route (`server.py` Z. 1650, 1679, 1681) stehen in E.

## D. Wetter: Meteo-Profil, Messreihe, ideale Werte (`msg.forcing.*`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| antrieb 64 | Uhrzeiten von Min und Max müssen verschieden sein und in 0–23 liegen | `msg.forcing.min_max_hours_invalid` | – | |
| antrieb 131 | Antriebsreihe deckt {t} UTC nicht ab ({von} bis {bis}) | `msg.forcing.series_time_not_covered` | `time_utc`, `series_start_utc`, `series_end_utc` (ISO-Zeiten; Anzeige formatiert) | |
| antrieb 164 | Reihe deckt {tag} mit Vortag und Folgetag nicht lückenlos ab | `msg.forcing.series_day_not_covered` | `date` | |
| antrieb 177 | Mindestwind neu setzen geht nur mit wind_gemessen in jeder Stunde | `msg.forcing.wind_min_requires_measured_wind` | – | |
| antrieb 194 | {pfad}: Stunden nicht lückenlos | `msg.forcing.series_hours_not_contiguous` | `series` (Kennung); `path` nur Protokoll | |
| antrieb 340 | Antriebsreihe ohne Strahlung | `msg.forcing.series_without_radiation` | – | |
| antrieb 389 | Sonne erreicht {mindest_hoehe}° an diesem Tag nicht | `msg.forcing.sun_below_min_elevation` | `sun_elevation_min_deg`, (neu: `date`) | |
| speicher 593 | Messreihe {kennung!r} gibt es nicht (gebaut mit antrieb_bauen.py oder reihe_bauen.py) | `msg.forcing.series_not_found` | `series` (Reihenkennung, siehe unten); `path` nur Protokoll | |
| speicher 783 | Messreihe {reihe} gibt es nicht (Protokoll aus antrieb_bauen.py) | `msg.forcing.series_not_found` (zusammengelegt mit Z. 593) | `series` (Reihenkennung, siehe unten); `path` nur Protokoll | |
| speicher 601 | Messreihe {kennung}: keine Stunden am {tag} | `msg.forcing.series_no_hours_on_date` | `series`, `date` | |
| speicher 628 | Meteo-Profil {name!r} gibt es nicht | `msg.forcing.profile_not_found` | `forcing_name` (Name des Meteo-Profils, Runde 2) | |
| speicher 632 | Profilname: 1–24 Zeichen a–z, 0–9, _ (nicht 'heisser_tag') | `msg.forcing.profile_name_invalid` | `max_length` = 24, `reserved_name` = `hot_day` (Antriebsname nach Tabelle F) | |
| speicher 644 | Profil: t_min < t_max, rh_min < rh_max, Wind >= 0 (0 = windstill), z0 > 0 | `msg.forcing.profile_values_inconsistent` | – | |
| speicher 841 | Wetter: Min < Max, Feuchte 0–100 %, Wind ≥ 0, Rauigkeit > 0, Richtung 0–360° | `msg.forcing.weather_values_invalid` | – (prüft mehr als Z. 644: Feuchte- und Richtungsgrenzen; deshalb eigener Code) | |
| speicher 845 | Wetterzeitpunkte müssen ganze Stunden sein | `msg.forcing.weather_times_whole_hours` | – | |
| speicher 776 | Messreihe kann nicht durch ideale Wetterwerte ersetzt werden | `msg.forcing.series_not_replaceable_by_ideal` | – | |
| speicher 778 | Meteo-Profil oder Messreihe, nicht beides | `msg.forcing.profile_or_series` | – | |
| speicher 780 | Mindestwind nur mit Messreihe | `msg.forcing.wind_min_requires_series` (mit `fallrezept.py` Z. 96) | – | |
| speicher 857 | Tag/Mindestwind der eingefrorenen Messreihe bleiben fest; … neuen Fall aus der Reihe anlegen | `msg.forcing.frozen_series_date_wind_fixed` | – | |
| speicher 861 | Messreihe besitzt keine idealen Wetterparameter | `msg.forcing.series_has_no_ideal_values` | – | |
| fallrezept 176 | Unbekannte Felder im idealen Wetter | `msg.forcing.ideal_day_unknown_fields` (Prüfbogen 1) | `fields` | |
| fallrezept 178 | Wetterparameter müssen endliche Zahlen sein | `msg.forcing.values_not_finite` (Prüfbogen 1) | – | |

**Reihenkennung `series`:** überall die Kennung, die `/api/messreihen` liefert und `speicher.messreihe_pfad` annimmt:
der Pfad der Protokolldatei relativ zum Datenordner (`projekte/<projekt>/klima/…/<name>_protokoll.json` bzw.
`gemeinsam/klima/…`). Z. 593 hat sie schon. Z. 783 bekommt einen Pfad, den `server.py` Z. 1558–1560 aus dieser Kennung
gebildet hat; die Meldung bildet ihn zurück auf die Kennung (`relative_to(KC_DATEN)`). Liegt der Pfad außerhalb des
Datenordners (nur bei Aufrufen ohne Oberfläche möglich), ist `series` leer und der Pfad steht nur im Protokoll. Ebenso
`antrieb.py` Z. 194.

**Wertstellen statt Meldungstext:**
- `antrieb.py` Z. 171 und `site/gemeinsam/scripts/reihe_bauen.py` Z. 198, 324 schreiben `richtung_herkunft` als Satz
  in die Reihe. Feld `wind_direction_method` (Name aus Runde 4); Werte `cli_option` (heute `--richtung`, Wert aus
  Runde 4), `vector_mean` mit `window_local_h` und `days` (`case_day` bzw. `selected_days`) als Parameter (die kürzere
  Form aus Runde 4, Frage 3, statt `speed_weighted_vector_mean_6_20_local`; gewichtet ist immer mit der
  Geschwindigkeit), `vector_mean_all_days` (Übersicht). Abgeglichen mit Runde 4 am 22.11.2026. Zeitfenster und Tagesbezug
  kommen aus den tatsächlich verwendeten Einstellungen (heute fest 6–20 Uhr, im Code Stunden 5–19 der Modellzeit;
  Z. 168). Beide Erzeuger schreiben dieselbe strukturierte Angabe (entschieden 22.11.); freie Ausgaben auf der
  Kommandozeile von `reihe_bauen.py` dürfen englisch bleiben. Im Datenordner: 7-mal „Vektormittel der Richtung,
  gewichtet …“, 4-mal „Vektormittel über alle Tage …“, 5 Reihen ohne Angabe.
- `antrieb.py` Z. 166 `ausschnitt.aus: "Gesamtreihe"` → Wertcode `full_series`.
- `antrieb.py` Z. 311, 328: Kommentarkopf der erzeugten PALM-meteo-YAML (`# Erzeugt von …`) → englisch im Code
  (Fremdformat, Regel Plan).

## E. Freigaben und Profilvorgaben auf diesen Wegen

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 1650 | Simulationen vorbereiten ist nicht freigegeben | `msg.access.permission_denied` | `permission` = `run_simulations` | |
| server 1681 | Eigene Wetterwerte sind nicht freigegeben | `msg.access.permission_denied` | `permission` = `edit_weather` | |
| server 1679 | Diese Detaileinstellung ist im Unterrichtsprofil festgelegt: + Feld | `msg.teaching_profile.setting_fixed` | `field` (Feldcode, Anzeige über Schicht 4) | |

**Vorschlag für alle Bereiche:** „… ist nicht freigegeben“ wird überall `msg.access.permission_denied` mit dem Code des
Rechts (Schicht 4, `permission.*`); die Anzeige setzt die Beschriftung des Rechts ein. Entschieden 22.11.: `permission_denied` löst die Beschriftung über
`permission.<code>` auf. `msg.access.admin_only` mit `resource` ist reserviert und hat in 1.1 keine Aufrufstelle: Die
früheren Stellen (`server.py` Z. 158, 160) gehören zu Zugangsmodell 1, das entfällt ([Prüfbogen 4](sprachmodul-2d-zugang.md), A).
Ressourcenbezeichnungen `resource.<code>` gibt es für `owner_only` (`site_plans`, Prüfbogen 4).

## Zusammenfassung

| | Anzahl |
|---|---:|
| neue Codes `msg.case_recipe.*` (B, C) | 15 |
| Codes in D (`msg.forcing.*`) | 21 eindeutige: 18 neu, 2 unverändert aus Prüfbogen 1, 1 umbenannt (`fallrezept.py` Z. 96 → `msg.forcing.wind_min_requires_series`) |
| Stellen auf `msg.common.out_of_range` | 3 (`speicher.py` Z. 639, 843; `antrieb.py` Z. 175) |
| `msg.access.*`, `msg.teaching_profile.*` | 2 Codes für 3 Stellen (`admin_only` reserviert, Prüfbogen 4) |
| Fallbau (`msg.case_build.build_failed`) | 1 |
| Wertcodes statt Text | 4 Stellen (Zweck/Tags, `quelle`, `richtung_herkunft` → `wind_direction_method`, `ausschnitt.aus`) |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Tags: `vegetation` für `paint_vegetation`; für jeden Maßnahmentyp aus Runde 8 ist der Tag festgelegt (Tabelle B);
   unbekannte Typen werden beim automatischen Tagging ausgelassen; frei vergebene Tags unberührt. Altbestand
   `vegetation_zellen` → `vegetation`.
2. Freigaben: `msg.access.permission_denied` mit Rechtecode (Beschriftung über `permission.*`); `msg.access.admin_only`
   reserviert, ohne Aufrufstelle in 1.1 (Prüfbogen 4).
3. `richtung_herkunft`: strukturierte Angabe für alle Erzeuger, auch `reihe_bauen.py`; Zeitfenster und Tagesbezug aus
   den verwendeten Einstellungen.
4. `build_failed` mit öffentlichem `case_id`; `stderr`, `command` nur im Protokoll.
5. Eine Reihenkennung für `series` an allen Stellen (relativer Pfad der Protokolldatei im Datenordner).

6. `remove_tree`, `remove_palm_tree` → `trees`; `new_building`, `demolition`, `modify_building` → `buildings` (neu).
   Ein Tag beschreibt, was die Maßnahme betrifft, deshalb gilt er auch beim Entfernen oder Abreißen.
