# Sprachmodul, Meldungen: Gesamtkontrolle der Prüfbögen 1–8

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Zusammenführung der acht Meldungsbögen (Schichten 2 und 5a) mit
`python3 scripts/meldungscodes.py --csv docs/i18n/meldungscodes.csv` → [meldungscodes.csv](meldungscodes.csv)
(Code, Bereich, öffentliche Parameter, Parameter nur im Protokoll, Fundstellen als Datei:Zeile, Bögen).

**Grundlage sind ausschließlich Tabellenzeilen.** Jede Zeile ordnet Fundstellen (Datei, Zeile) einem oder mehreren
Codes zu oder nennt eine Behandlung ohne Code (entfällt, englisch im Code, Schicht 1/3/6, Wertcode, Modulschlüssel).
Querverweise im Fließtext zählen nicht. CSV, Vertragsprüfung und Abdeckung verwenden dieselben Zuordnungen; eine
zusammengelegte Stelle nennt ihren Zielcode deshalb in der eigenen Zeile. Beide Prüfungen laufen im Test
`web/tests/test_sprachmodul.py` mit, dazu ein Test mit Gegenbeispielen für das Skript selbst:

- `--check` verlangt je Codezeile einen ausdrücklich angegebenen Parametervertrag und vergleicht öffentliche und
  Protokollparameter einschließlich leerer Verträge. Es prüft die Schreibweise `msg.<bereich>.<name>`, öffentliche
  Pfadparameter und fehlende oder widersprüchliche Zuordnungen.
- `--abdeckung` prüft die Meldungsstellen aus [meldungsliste.csv](meldungsliste.csv) (542). Eine Fundstelle zählt mit
  einem gültigen Meldungscode oder einer Behandlung in der Zuordnungsspalte.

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

Reserviert, ohne Aufrufstelle: `msg.access.admin_only`. Beide Prüfungen mit den Fassungen dieses Commits: 0 Befunde.

## Nachtrag zur Vollständigkeit der Verträge

Stand 22.11.2026, Basis `d7fa49e` mit lokalem Arbeitsstand. Die zuvor unbekannten Verträge stehen je Code in der
Spalte „Parameter“. Auch die Rauigkeitsmeldung für unverändertes z0 enthält nun ihre Parameter im eigenen Eintrag.
Bei `msg.common.internal_error` steht `diagnostic_detail` im Protokollvertrag. Ein Verweis auf eine andere Zeile
reicht für `--check` als Vertragsangabe nicht aus. Die Tests prüfen die erzeugte CSV und ihren Gleichstand mit
der versionierten Datei. In der Gegenprobe meldet `--abdeckung` Zeilen ohne gültige Zuordnung und liefert Status 1.

## Nachtrag: allgemeine Fehlermeldung

Die Abdeckung fand eine Stelle ohne Code: `server.py` Z. 351, die Antwort auf unerwartete Programmfehler. Die Bögen 2
und 4 setzen eine „allgemeine 500-Meldung“ voraus, ohne sie zu benennen.

| Datei, Z. | Text heute | Schlüssel | Parameter | OK? |
|---|---|---|---|---|
| server 351 | Programmfehler {Typ}: {Text} (HTTP 500) | `msg.common.internal_error` | `diagnostic_detail` nur Protokoll (Ausnahmetyp und Text, gegebenenfalls mit Pfaden und Daten) | |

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

## Durchsicht 1: Skript und Bögen nachgeschärft

Die erste Fassung des Skripts las Querverweise im Text als Behandlung, verglich leere Verträge und Protokollparameter
nicht und verwarf falsch geschriebene Codes beim Einlesen (Gegenbeispiele des Projektleiters). Behoben; die
Gegenbeispiele stehen als Test im Skripttest. Die strengere Prüfung fand danach in den Bögen:

| Bogen | Stelle | Berichtigung |
|---|---|---|
| 1, 3, 4, 5, 6, 7, 8 | zusammengelegte Zeilen (Z. 197, 236; `speicher.py` 783; `server.py` 744; `profile.py` 410; `szenario.py` 291; `server.py` 1768; `schnitte.py` 99) | Zielcode steht jetzt in der Zeile |
| 3 | `speicher.py` 593/783, Prüfbogen 7 `speicher.py` 159/`server.py` 1768 | Protokollparameter `path` an allen Stellen desselben Codes |
| 3 | `speicher.py` 639, 843; `antrieb.py` 175 | eigene Tabellenzeilen statt Verweis im Text |
| 4 | `server.py` 561, `zugaenge.py` 282, 284 | Fundstellen aus der Klammer in die Zelle |
| 4 | `benutzer.py` 203 | Zielcode `user_file_invalid` statt „entfällt“ (stand doppelt und widersprüchlich) |
| 4 | Modell-1-Tabelle | Spalte „Behandlung“ je Zeile |
| 5 | `profile.py` 244 | Erläuterung in Klammern, damit sie nicht als Parameter gelesen wird |
| 5 | Strukturprüfungen | Zielcodes in der Tabellenzeile |
| 7 | Pipeline-Beschriftungen | Dateiname in der Zeile (vorher der Standarddatei des Bogens zugeordnet) |

## Beobachtung, keine Änderung

`msg.access.user_file_invalid` (Prüfbogen 4) gilt für Laden und Speichern der Nutzerdatei. Anders als beim
Unterrichtsprofil (Prüfbogen 5, C) gibt es dort keinen Editor, der ganze Strukturen sendet: Admin-Aktionen haben eigene
Prüfungen mit eigenen Codes; `zugaenge.pruefe` greift nach einer Aktion nur bei einem Programmfehler. Eine Trennung in
Datei- und Anfragecode ist deshalb nicht nötig.
