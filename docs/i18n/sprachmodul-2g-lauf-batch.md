# Sprachmodul, Meldungen: Bereiche `msg.run.*` und `msg.batch.*` (Prüfbogen 7)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), B; Regeln der Prüfbögen 2–6 gelten weiter
(lokale Pfade nur im Protokoll, gemeinsame Codes, `index` und laufende Nummern ab 1). Gelesen: `web/klimacheck_web/batch.py`,
`pipeline.py`, `laufnotiz.py`, `lieferung.py`, `ablegen.py`, `core/klimacheck_core/ressourcen.py` vollständig; aus
`speicher.py` die Laufverwaltung (Z. 155–220, 518–530, 948–975); aus `server.py` Z. 1500–1508 und 1828–1835.

## A. Grundsatz: Projektwissen im Code

`pipeline.py` enthält zwei Tabellen mit festem Text zu einzelnen Projekten und Studien:
- `lauftitel` (Z. 66–80): Anzeigenamen für Projekte (`liebig` → „Liebigstraße“, `opendata_steinmuehle`, `steinmuehle`,
  `legacy_hof`) und Szenarien (`dc_baeume` → „Bäume“ usw.).
- `_zweck` (Z. 126–150): Zweck und Empfehlung je Lauf für die Admin-Pipeline, mit Bezug auf Studie C (C1, F4), den
  50-m-Referenzfall und die Liebigstraße.

**Entschieden 22.11.:** Diese Texte sind Projektdaten, keine Oberflächentexte; sie gehören nicht ins Sprachmodul.
- Projekttitel: aus `projekt.json` (`titel`, Runde 7).
- Szenariotitel: Runde 8 hat `scenario_name` und `description`, aber kein Titelfeld; die Beschreibung kann mehrere Sätze
  lang sein und taugt nicht als Kurztitel. Die Szenariodaten bekommen deshalb ein Feld `title` (Freitext mit
  Sprachkennung). Die vorhandenen kurzen Anzeigenamen (`dc_baeume` → „Bäume“, `dc_entsiegelung` → „Entsiegelung“,
  `dc_kombi` → „Bäume und Entsiegelung“, `dc_alle` → „Gesamtvariante“) werden als `title` mit `de` in die betroffenen
  Szenarien übernommen. Ohne Titel zeigt die Oberfläche `scenario_name`. Nachtrag zu Runde 8.
- Zweck: aus der Laufkennzeichnung (`purpose`, Prüfbogen 3).
- Die fallspezifischen Empfehlungen aus `_zweck` (Z. 131–150) bleiben erhalten, als Notizen der betroffenen Läufe bzw.
  als Notiz der Studie (Freitext mit Sprachkennung `de`).

Ins Modul kommen nur die allgemeinen Teile:

| Z. | Text heute | Schlüssel | OK? |
|---:|---|---|---|
| pipeline 76 | Ohne Projekt | `run.title.no_project` | |
| pipeline 77 | Szenario unbekannt | `run.title.scenario_unknown` | |
| pipeline 73 | Ist-Zustand, LES, Oberflächenrechnung, Verfahren unbekannt (`szenarien["ist"]`, `verfahren`) | `scenario.baseline.label`, `run.mode.les`, `run.mode.surface`, `run.mode.unknown` | |
| pipeline 80 | Zufallsfolge {n} | `run.title.ensemble_member` mit `{member}` | |
| pipeline 254–257, 311 | Empfehlung und Grenzen der Pipelineübersicht (fester Text) | `run.pipeline.recommendation_default`, `run.pipeline.grid_from_metadata`, `run.pipeline.grid_not_built`, `run.pipeline.grid_unknown`, `run.pipeline.limitations` (Beschriftungen, Schicht 1/3) | |

In 1.1 bleibt kein projektbezogener Text im Code.

## B. Lauf verwalten (`speicher.py`, `server.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| speicher 951 | Fall {fall!r} unbekannt | `msg.run.case_unknown` | `case_id` | |
| speicher 969 | Fall {fall!r} nicht gebaut | `msg.run.case_not_built` | `case_id` | |
| speicher 971 | Fall {fall!r} läuft bereits oder ist fertig | `msg.run.case_running_or_done` | `case_id` | |
| speicher 967 | Abgeschlossener Lauf bleibt unverändert; für eine neue Rechnung eine Kopie verwenden | `msg.case_recipe.run_finished_unchanged` (Prüfbogen 3, gleiche Bedeutung) | – | |
| speicher 957 | palmrun nicht gefunden: Server mit PALM im PATH starten, KC_PALMRUN setzen oder … ausführen | `msg.run.palmrun_not_found` | `env_var` = `KC_PALMRUN`; `path` nur Protokoll | |
| speicher 522 | {fall!r} ist kein mit KlimaCheck gebauter Fall; nicht gelöscht | `msg.run.delete_not_klimacheck_case` | `case_id` | |
| speicher 524 | {fall!r} liegt nicht im Jobordner | `msg.run.delete_outside_jobs` | `case_id` | |
| speicher 526 | {fall!r} läuft noch; erst nach Ende oder Abbruch löschen | `msg.run.delete_while_running` | `case_id` | |
| server 1833 | Laufende oder wartende Simulationen bleiben in der aktiven Übersicht | `msg.run.archive_while_running` | – | |
| speicher 174 | Log {datei!r} unbekannt; erlaubt {LOGDATEIEN} | `msg.common.value_not_allowed` (Prüfbogen 6) | `field` = `log_file`, `value`, `allowed` | |
| speicher 159 | {pfad} gibt es noch nicht (Log öffnen) | `msg.run.log_not_yet_written` | `log_file`; `path` nur Protokoll | |
| server 1768 | {name} gibt es noch nicht (Log herunterladen) | `msg.run.log_not_yet_written` (zusammengelegt mit `speicher.py` Z. 159) | `log_file`; `path` nur Protokoll | |
| speicher 217 | Zu {fall} gibt es noch keinen Bericht; er entsteht beim Ablegen nach dem Lauf | `msg.run.report_not_yet_created` | `case_id` | |

## C. Notiz zum Lauf (`laufnotiz.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 70 | Notiz zu lang ({n} Zeichen, höchstens {TEXT_MAX}) | `msg.common.too_long` (Prüfbogen 6) | `field` = `run_note.text`, `max_length` (gemeinsamer Vertrag; die tatsächliche Zeichenzahl zeigt bei Bedarf der Editor selbst) | |
| 72 | Zweck zu lang (höchstens {ZWECK_MAX} Zeichen) | `msg.common.too_long` | `field` = `run_note.purpose`, `max_length` | |
| 74 | Höchstens {TAGS_MAX} Tags mit je bis zu {TAG_MAX} Zeichen, ohne Komma | `msg.run.note_tags_invalid` | `max_count`, `max_length` | |

## D. Ressourcen und Start (`ressourcen.py`)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 119 | Kernzahl muss eine positive ganze Zahl sein | `msg.run.core_count_invalid` | – | |
| 126 | {kerne} Kerne angefordert, Rechnerbudget nur {budget} | `msg.run.cores_exceed_budget` | `cores`, `budget` | |
| 128 | Geschätzter RAM-Bedarf passt grundsätzlich nicht neben die Mindestreserve | `msg.run.ram_never_sufficient` | – | |
| 131 | Kerne: {belegt} belegt, {n} benötigt, Budget {budget} (Wartegrund) | `msg.run.wait_cores` | `cores_busy`, `cores`, `budget` | |
| 133 | RAM: real verfügbarer Speicher reicht … nicht (Wartegrund) | `msg.run.wait_ram` | – | |
| 134 | Kerne und RAM verfügbar | `msg.run.resources_available` | – | |
| 162 | Dieser Lauf ist bereits reserviert | `msg.run.already_reserved` | – | |
| 180 | palmrun-Optionen benötigen genau eine positive Prozesszahl -X | `msg.run.palmrun_process_count_invalid` | – | |
| 31, 72, 80, 151 | Ungültige Ressourcengrenzen / Gitter / Oberflächenangaben / Reservierungstabelle | `msg.run.resource_state_invalid` | `diagnostic_detail` nur Protokoll (englisch, wie Prüfbogen 4, D) | |
| 90 | „Angenommene Feldzahlen; keine gemessene … Obergrenze“ (`grundlage`) | Wertcode `assumed_field_counts`, Anzeige `run.resources.basis.assumed_field_counts` | – | |
| 194, 238 | Kommandozeile (`ressourcen.py` als Werkzeug) | englisch im Code | – | |

**Wartegründe als Liste (entschieden 22.11.):** `zulassung` gibt heute `hinweis` als zusammengefügten Text zurück
(`"; ".join(gruende)`, Z. 134). In 1.1 trägt die Antwort `reasons: [{code, params}, …]` (Z. 131, 133); bei verfügbaren
Ressourcen bleibt `reasons` leer, und `resources_available` ist eine eigene Statusmeldung. Die Anzeige rendert jeden
Grund (Regel Sammelmeldungen, Prüfbogen 2).

Nachgelesen, wo der Hinweis landet: `ressourcen.py` Z. 222–224 schreibt ihn in die Markerdatei `WARTET` im Jobordner
(`--wartedatei`, gesetzt in `batch.ressourcen_befehl`, Z. 46) und auf die Konsole; `pipeline.py` Z. 262 liest die Datei für
die Übersicht; `speicher.py` Z. 987 legt sie beim Start mit „Warte auf Ressourcenprüfung“ an (Code
`msg.run.waiting_for_check`). Die Datei existiert nur, solange ein Lauf wartet, und wird danach gelöscht (Z. 227).
In 1.1 enthält sie JSON mit `reasons`; ein alter Text darin wird als `legacy_text` angezeigt. Dateiname in 1.1:
`WAITING` (entschieden 22.11., README, Markerdateien).

## E. Batch (`batch.py`, `pipeline.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| batch 158 | Batchname: a–z, 0–9, _ (höchstens 32 Zeichen) | `msg.batch.batch_name_invalid` | `max_length` = 32 | |
| batch 164 | Batch {name!r} unbekannt | `msg.batch.batch_unknown` | `batch_id` | |
| batch 180 | Batch {name!r} gibt es schon | `msg.batch.batch_exists` | `batch_id` | |
| batch 182 | Batch ohne Einträge | `msg.batch.no_entries` | – | |
| batch 185 | höchstens {MAX} Einträge je Batch | `msg.batch.too_many_entries` | `max_count` | |
| batch 193 | unbekannte Einstellungen {fremd} | `msg.batch.settings_unknown` | `settings` (Liste, wörtlich wie `setting_unknown`, Prüfbogen 5) | |
| batch 308 | Batch {name!r} läuft schon | `msg.batch.already_running` | `batch_id` | |
| batch 311 | Batch wurde schon gestartet; für einen neuen Durchgang neuen Batch anlegen | `msg.batch.already_started` | – | |
| batch 356 | Batch {name!r} läuft; erst abbrechen (Befehl im Skriptkopf) | `msg.batch.delete_while_running` | `batch_id` | |
| batch 57 | Zugeordnetes Fallrezept fehlt | `msg.batch.case_recipe_missing` | (neu: `case_id`) | |
| batch 61 | Fallrezept gehört zu einem anderen Job | `msg.batch.case_recipe_other_job` | (neu: `case_id`) | |
| batch 65 | Fallrezept enthält keine Startkonfiguration; neuen Fall mit Ausführung vorbereiten | `msg.batch.case_recipe_no_start_config` | (neu: `case_id`) | |
| batch 323 | Aktiv: {n}; Batchfälle starten bei freien Kernen und ausreichendem RAM (Status) | `msg.batch.status_active` | `active_count` | |
| speicher 987 | Warte auf Ressourcenprüfung (Inhalt der Markerdatei beim Start) | `msg.run.waiting_for_check` | – | |
| pipeline 159, 173, 177, 189, 197 | {datei}: ungültige Batchstruktur / ungültiger Batcheintrag / ungültiger Fallname / ungültige Fallmetadaten / ungültiges Fallrezept: {e} | `msg.batch.overview_item_invalid` | `item` (Batch- oder Fallname), `kind` (`batch_structure`, `batch_entry`, `case_name`, `case_metadata`, `case_recipe`; die Anzeige übersetzt `kind`); `diagnostic_detail` (heute `{e}`) nur Protokoll. Gleiche Abhilfe in allen fünf Fällen: Die Übersicht überspringt den Eintrag, die Datei ist zu prüfen (Admin) | |
| pipeline 298 | RAM-Status nicht lesbar: {e} | `msg.run.ram_status_unreadable` | `diagnostic_detail` nur Protokoll | |

**Erzeugtes Batchskript** (`batch.py` Z. 124–284): Kommentarkopf und Shellzeilen eines Skripts, das auf dem Server
läuft; englisch im Code (wie Kommentarköpfe der PALM-meteo-YAML, Prüfbogen 3). Ebenso die Kommandozeile von `batch.py`
(Z. 375, 384) und `ablegen.py` (Z. 158–168).

## F. Ablegen und Lieferung (`ablegen.py`, `lieferung.py`, `server.py`)

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| lieferung 63 | {fall}: noch nicht abgelegt (python -m klimacheck_web.ablegen {fall}) | `msg.run.not_yet_archived` | `case_id`, `command` (Befehl wörtlich, nicht übersetzt) | |
| lieferung 78 | {fall}: kein Laufbericht; zuerst python -m klimacheck_web.bericht {fall} | `msg.run.report_missing` | `case_id`, `command` | |
| lieferung 80 | {fall} läuft noch | `msg.run.case_still_running` | `case_id` | |
| server 1506 | {fall}: Rohpaket noch nicht gepackt | `msg.run.raw_package_not_ready` | `case_id` | |
| ablegen 142 | Batch {b}: {d} fehlt (`SystemExit`, Kommandozeile) | englisch im Code | – | |
| ablegen 57, 84 | „kein git im Datenordner“, „nicht fertig, übersprungen“ (Rückgabe der Kommandozeile und der Ablage) | Wertcodes `no_git`, `skipped_not_finished` | – | |
| ablegen 119 | `hinweis` in `ablage.json` (Meldungsfeld, Prüfbogen 1, E) | Wertcode `read_only_mirror` (Runde 7: `note_code: read_only_mirror`), Anzeige `run.archive.notice.read_only_mirror`; Migration der 25 Alttexte nach Prüfbogen 1, E | – | |

**Korrektur gegenüber Prüfbogen 1, E:** Dort ist `ablage.json` `hinweis` als Meldungsfeld mit Vorlage `ablegen.py`
Z. 119 geführt. Der Text hat keine Platzhalter (fester Satz); die Migration ersetzt ihn durch den Wertcode, wenn er
zeichengenau übereinstimmt, sonst `legacy_text`. Nachgezählt am 22.11.2026: 25 `ablage.json` im Datenordner, alle 25
zeichengenau gleich dem Satz in `ablegen.py` Z. 119–120.

## Zusammenfassung

| | Anzahl |
|---|---:|
| neue Codes `msg.run.*` | 26 (mit `waiting_for_check`) |
| neue Codes `msg.batch.*` | 14 |
| auf vorhandene Codes | `msg.case_recipe.run_finished_unchanged` 1, `msg.common.value_not_allowed` 1, `msg.common.too_long` 2 |
| Beschriftungen statt Meldungen (Pipeline) | 12 Schlüssel |
| Projektwissen aus dem Code in Projektdaten | `lauftitel`-Tabellen, `_zweck` (A) |
| englisch im Code (Skript, Kommandozeile) | Batchskript, `batch.py`, `ablegen.py`, `ressourcen.py` als Werkzeug |
| Wertcodes statt Text | 4 (`assumed_field_counts`, `no_git`, `skipped_not_finished`, `read_only_mirror`) |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Projekt- und Studienwissen in die Daten: Projekttitel aus `projekt.json`, Szenariotitel als neues Feld `title`
   (Sprachobjekt; bisherige Anzeigenamen übernommen, sonst `scenario_name`), Empfehlungen als Lauf- oder Studiennotizen.
2. Wartegründe als `reasons: [{code, params}, …]`; bei verfügbaren Ressourcen leer, `resources_available` als eigene
   Statusmeldung.
3. `overview_item_invalid` mit `kind` gebündelt (gleiche Abhilfe); Anzeige übersetzt `kind`, Detail nur im Protokoll.
4. `too_long` mit dem gemeinsamen Vertrag `field`, `max_length`.
5. Ablagehinweis durchgängig `read_only_mirror` (Runde 7).

6. Markerdatei `WARTET` heißt in 1.1 `WAITING`, passend zu `DONE` und `ABORTED`. Sie existiert nur während des
   Wartens; der Adapter liest beim Übergang auch eine noch vorhandene `WARTET`.

## Meldungen beim getrennten Einzelstart

| Datei | Zeilen | Schlüssel | Parameter | Auslöser |
| --- | --- | --- | --- | --- |
| `rechenknoten.py` | 114 | `msg.run.building_on_node` | – | Der Rechenknoten baut die Modelleingaben. |
| `rechenknoten.py` | 295 | `msg.run.queued_on_node` | – | Der Rechenknoten ist erreichbar und der Auftrag wartet auf Übernahme. |
| `rechenknoten.py` | 296 | `msg.run.node_unreachable` | – | Herzschlag fehlt oder Status eines übernommenen Auftrags ist veraltet. |
| `rechenknoten.py` | 142, 165 | `msg.run.node_precondition_failed` | `case_id`; nur Protokoll `diagnostic_detail` | Der Fall oder die Knotenkopplung erlaubt keinen Auftrag. |
| `rechenknoten.py` | 124 | `msg.run.node_execution_failed` | `case_id` | Der Rechenknoten hat den Auftrag abgelehnt oder die Ausführung beendet. |
| `rechenknoten.py` | 25 | `msg.run.not_available_in_web_role` | – | Ein Startbefehl ist in dieser Etappe nur im Einzelrechnerbetrieb verfügbar. |

[Getrennter Einzelstart](../verteilter-betrieb.md#erster-durchstich-einzelstart)
