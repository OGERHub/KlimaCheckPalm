# Sprachmodul, Meldungen: Gesamtkontrolle der Prüfbögen 1–8

Stand 22.11.2026. Zusammenführung der acht Meldungsbögen (Schichten 2 und 5a) mit
`python3 scripts/meldungscodes.py --csv docs/i18n/meldungscodes.csv` → [meldungscodes.csv](meldungscodes.csv)
(Code, Bereich, öffentliche Parameter, Parameter nur im Protokoll, Fundstellen, Bögen). Zwei Prüfungen laufen im Test
`web/tests/test_sprachmodul.py` mit:

- `--check`: gleicher Code hat in allen Bögen denselben Parametervertrag; Schreibweise `msg.<bereich>.<name>`; kein
  lokaler Pfad (`path`) als öffentlicher Parameter.
- `--abdeckung`: jede Meldungsstelle aus [meldungsliste.csv](meldungsliste.csv) (542) ist in einem Bogen behandelt
  (Code, Bündel, Wertcode, englisch im Code oder entfällt mit Modell 1).

## Ergebnis

| Bereich | Codes |
|---|---:|
| `msg.access.*` | 62 |
| `msg.batch.*` | 14 |
| `msg.case_build.*` | 54 |
| `msg.case_recipe.*` | 39 |
| `msg.common.*` | 15 |
| `msg.export.*` | 11 |
| `msg.forcing.*` | 21 |
| `msg.news.*` | 5 |
| `msg.plan.*` | 10 |
| `msg.project.*` | 5 |
| `msg.results.*` | 30 |
| `msg.run.*` | 26 |
| `msg.scenario.*` | 33 |
| `msg.teaching_profile.*` | 30 |
| **zusammen** | **355** |

Reserviert, ohne Aufrufstelle: `msg.access.admin_only`. Beide Prüfungen: 0 Befunde.

## Nachtrag: allgemeine Fehlermeldung

Die Abdeckung fand eine Stelle ohne Code: `server.py` Z. 351, die Antwort auf unerwartete Programmfehler. Die Bögen 2
und 4 setzen eine „allgemeine 500-Meldung“ voraus, ohne sie zu benennen.

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 351 | Programmfehler {Typ}: {Text} (HTTP 500) | `msg.common.internal_error` | –; Ausnahmetyp und Text nur Protokoll (`diagnostic_detail`; der Text kann Pfade und Daten enthalten) | |

Heute steht der Ausnahmetext in der Antwort; künftig nur im Serverprotokoll (Regel Prüfbogen 2, Entscheidung 7).

## Bei der Gesamtkontrolle berichtigt

| Bogen | Stelle | Berichtigung |
|---|---|---|
| 1 | `fallrezept.py` Z. 96 | Code in der Tabelle auf `msg.forcing.wind_min_requires_series` nachgezogen (Prüfbogen 3 hatte ihn verschoben) |
| 1 | `fallrezept.py` Z. 166, 236, 252 | `file` war der volle Serverpfad: öffentlich jetzt `file_name`, `path` nur Protokoll |
| 1 | `fallrezept.py` Z. 66 | `max_min` → `max_duration_min` (verwechselbar mit `min`/`max`) |
| 1 | `fallrezept.py` Z. 104 | `profile` → `output_profile` (Ausgabeprofil, nicht Unterrichtsprofil) |
| 2 | `palm_baum.py` Z. 36 | `path` stand als öffentlicher Parameter in der Tabelle; jetzt nur Protokoll, wie im Text des Bogens |
| 2 | `standort.py` Z. 206 | `x`, `y` → `origin_x`, `origin_y`, `reference_origin_x`, `reference_origin_y` (Koordinaten im CRS) |
| 3 | `speicher.py` Z. 628 | `profile` → `forcing_name` (Runde 2) |
| 4 | `zugaenge.py` Z. 366 | `profile` → `profile_id` (Runde 11) |
| 4 | `zugaenge.py` Z. 342 | `project` → `project_id` |
| 4 | `zugaenge.py` Z. 92–128 | Bündel `user_file_invalid` als Tabellenzeile (stand nur im Text) |
| 4 | `zugaenge.py` Z. 482–524 | Migrationswerkzeug ausdrücklich als „englisch im Code“ aufgeführt |
| 5 | `profile.py` Z. 191 | `profile` → `profile_id` |
| 5 | `profile.py` C | 22 Strukturprüfungen als Tabellenzeile; `out_of_range` Z. 244 mit ausdrücklichem Vertrag |

**Parameternamen danach einheitlich:** Kennungen `case_id`, `project_id`, `scenario_name`, `batch_id`, `profile_id`,
`forcing_name`, `output_profile`; Dateien öffentlich nur als `file_name` (vom Nutzer hochgeladen) bzw. Ordner- und
Eingabenamen (`package`, `input`, `log_file`), Serverpfade nur als `path` im Protokoll; Grenzen `min`/`max`,
`min_length`/`max_length`, `min_count`/`max_count`, Einheiten als Endung (`radius_m`, `max_mb`, `time_s`).

## Beobachtung, keine Änderung

`msg.access.user_file_invalid` (Prüfbogen 4) gilt für Laden und Speichern der Nutzerdatei. Anders als beim
Unterrichtsprofil (Prüfbogen 5, C) gibt es dort keinen Editor, der ganze Strukturen sendet: Admin-Aktionen haben eigene
Prüfungen mit eigenen Codes; `zugaenge.pruefe` greift nach einer Aktion nur bei einem Programmfehler. Eine Trennung in
Datei- und Anfragecode ist deshalb nicht nötig.
