# Sprachmodul, Meldungen: Bereich `msg.teaching_profile.*` (Prüfbogen 5)

Stand 22.11.2026, nach Durchsicht 1 überarbeitet. Form nach [Prüfbogen 1](sprachmodul-2-meldungen.md), B; gemeinsame Codes aus Prüfbogen 3 und 4
(`msg.access.permission_denied`, `msg.teaching_profile.setting_fixed`, `msg.access.session_key_missing`). Gelesen:
`web/klimacheck_web/profile.py` vollständig (67 Meldungsstellen, so viele `raise` mit Text hat die Datei; das Inventar
zählt nach der Korrektur der Erkennung ebenfalls 67). Die Rechte-, Werkzeug- und
Auswertungstexte aus `profile.py` sind Schicht 4 (erledigt).

Zwei Arten von Prüfungen:
- **Anfrageprüfung** (`pruefe_anfrage`, `massnahmen_pruefen`, `einstellungen`, `fall_pruefen`, `start_pruefen`):
  trifft Lernende und Lehrende bei der Arbeit, Antwort `Verboten` (403). Jede Stelle bekommt einen Code.
- **Profilprüfung** (`pruefe`, `assistent_pruefen`, Z. 118–281): läuft beim Laden der Profildatei (`Profile.lesen`,
  Z. 288–290) und beim Speichern über den Admin-Endpunkt (`Profile.speichern`, Z. 292–293). Ein Teil prüft nur die
  Struktur (Schlüssel, Typen), ein anderer Teil Regeln, die im Editor verletzt werden können (Längen, Bereiche,
  Reihenfolge). Struktur gebündelt (C), Editorregeln einzeln (B).

## A. Anfrageprüfung

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 479 | Nicht freigegeben: {Recht} | `msg.access.permission_denied` | `permission` (Rechtecode, Schicht 4) | |
| 484 | Diagnose ist nicht freigegeben | `msg.access.permission_denied` | `permission` = `diagnostics` | |
| 486 | Export ist nicht freigegeben | `msg.access.permission_denied` | `permission` = `export` | |
| 488 | Batches sind nicht freigegeben | `msg.access.permission_denied` | `permission` = `manage_batches` | |
| 527 | Simulationen vorbereiten ist nicht freigegeben | `msg.access.permission_denied` | `permission` = `run_simulations` (wie `server.py` Z. 1650, Prüfbogen 3) | |
| 533 | Simulationen starten ist nicht freigegeben | `msg.access.permission_denied` | `permission` = `run_simulations` (dasselbe Recht; die Beschriftung lautet „Simulationen vorbereiten und starten“) | |
| 449 | Eigene Wetterwerte sind nicht freigegeben | `msg.access.permission_denied` | `permission` = `edit_weather` (wie `server.py` Z. 1681) | |
| 481 | Diese Aktion ist im Unterrichtsprofil nicht freigegeben | `msg.teaching_profile.action_not_permitted` | – (schreibender Weg ohne zugeordnetes Recht; gesperrt, bis er eingetragen ist) | |
| 492 | Projekt ist nicht freigegeben | `msg.teaching_profile.project_not_selected` | – | |
| 508 | Batch gehört nicht zu einem freigegebenen Projekt | `msg.teaching_profile.batch_project_not_selected` | – | |
| 431 | Simulation ohne lesbare Projektzuordnung | `msg.project.run_assignment_unknown` (zusammengelegt mit `server.py` Z. 211, [Prüfbogen 6](sprachmodul-2f-projekt-szenario.md), A) | `case_id` | |
| 434 | Simulation gehört nicht zu einem freigegebenen Projekt | `msg.teaching_profile.run_project_not_selected` | – | |
| 498 | Auswertung ist nicht freigegeben (Größe) | `msg.teaching_profile.evaluation_not_selected` | `selection` = `{kind: quantity, code}` (neu; Anzeige `quantity.<code>.title`) | |
| 500 | Auswertung ist nicht freigegeben (Bilanz, Tiefe) | `msg.teaching_profile.evaluation_not_selected` | `selection` = `{kind: evaluation, code}` (`energy_balance`, `soil_temperature_profile`; Anzeige `evaluation.<code>`) | |
| 502 | Schattenauswertung ist nicht freigegeben | `msg.teaching_profile.evaluation_not_selected` | `selection` = `{kind: evaluation, code: shade_sun_hours}` | |
| 504 | Wetterlage ist nicht freigegeben (Messreihe) | `msg.teaching_profile.weather_not_selected` | – | |
| 410 | Diese Wetterlage ist im Unterrichtsprofil nicht freigegeben (Recheneinstellungen) | `msg.teaching_profile.weather_not_selected` (zusammengelegt mit Z. 504) | – | |
| 517 | Nur die freigegebene Wetterlage darf angezeigt werden (Vorschau) | `msg.teaching_profile.weather_preview_selected_only` | – | |
| 385 | Dieses Werkzeug ist im Unterrichtsprofil nicht freigegeben | `msg.teaching_profile.tool_not_selected` | `tool` (neu, Werkzeugcode; Anzeige `tool.*`) | |
| 387 | Dieses Material ist im Unterrichtsprofil nicht freigegeben | `msg.teaching_profile.material_not_selected` | `material` (neu, Wurzelkennung; Anzeige `material.<id>.label`) | |
| 392 | Baum oder Parameter sind im Unterrichtsprofil nicht freigegeben | `msg.teaching_profile.tree_not_permitted` | – | |
| 402 | Unbekannte Recheneinstellung {k} | `msg.teaching_profile.setting_unknown` | `setting` (übergebene Kennung, wird wörtlich angezeigt; ein Feldtitel kann es für eine unbekannte Kennung nicht geben) | |
| 404 | Recheneinstellung {k} ist durch das Unterrichtsprofil festgelegt | `msg.teaching_profile.setting_fixed` (Prüfbogen 3, `server.py` Z. 1679) | `field` | |
| 408 | Entdecken verwendet ausschließlich die Oberflächenrechnung | `msg.case_recipe.explore_surface_mode_only` (Prüfbogen 3, `server.py` Z. 1653; hier 403, dort 400) | – | |
| 446 | Vorbereiteter Altfall: Start durch Admin oder im offenen Profil | `msg.teaching_profile.legacy_case_start_restricted` | – | |

**Zwei Arten von „nicht freigegeben“:** `permission_denied` steht für ein fehlendes Recht (`rechte`). Die Codes
`*_not_selected` stehen für eine Auswahl im Profil (`unterricht.projekte`, `.wetter`, `.auswertungen`, `.werkzeuge`,
`.materialien`): Das Recht ist da, aber dieses Projekt, diese Wetterlage usw. gehört nicht zur Auswahl. Getrennte Codes,
weil die Abhilfe verschieden ist.

## B. Profilprüfung: Regeln, die im Admin-Editor verletzt werden können

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 188 | Profilkennung: 1–32 Zeichen a–z, 0–9, _ | `msg.teaching_profile.profile_id_invalid` | `max_length` = 32 | |
| 191 | {name}: Titel nötig (bis 200 Zeichen) | `msg.teaching_profile.title_length` | `profile_id`, `max_length` = 200 | |
| 185 | Aktives Profil fehlt | `msg.teaching_profile.active_missing` | – | |
| 150 | Assistent: Text fehlt oder ist zu lang | `msg.teaching_profile.assistant_text_invalid` | (neu: `max_length`; je Feld 100, 120, 1000 oder 2000) | |
| 154 | Assistent: zwei bis fünf vorhandene Bausteine auswählen | `msg.teaching_profile.assistant_step_count` | `min_count` = 2, `max_count` = 5 | |
| 170 | Assistent: Überblick zuerst, Prüfen zuletzt; jeden Baustein höchstens einmal | `msg.teaching_profile.assistant_step_order` | – | |
| 242 | Rechnung: Puffer 0,25 bis 10 | `msg.common.out_of_range` | `field` = `simulation.buffer_factor`, `min` 0.25, `max` 10 (eingeschlossen, wie `fallrezept.py` Z. 62) | |
| 244 | Rechnung: Umgebung 0 bis 300, Ensemble 0 bis 99 | `msg.common.out_of_range` | `field`, `min`, `max` (aufgeteilt in zwei Feldprüfungen: `simulation.context_m` 0–300 und `simulation.ensemble` 0–99; `pruefe` bricht beim ersten Fehler ab, es erscheint also die erste verletzte Grenze, nach der Korrektur gegebenenfalls die zweite) | |
| 246 | Rechnung: 0 <= von < bis <= 24 | `msg.teaching_profile.time_window_invalid` (nicht `msg.case_recipe.time_window_or_utc_offset_invalid`: andere Bedingung, ohne UTC-Versatz) | – | |
| 235 | Rechnung: tag = JJJJ-MM-TT | `msg.common.date_required` | `field` = `simulation.date` | |
| 240 | Rechnung: modus = les/oberflaeche | `msg.teaching_profile.mode_invalid` | `allowed` = [`les`, `surface`] | |
| 136 | Rechenprofil {profil!r} unbekannt | `msg.teaching_profile.compute_profile_unknown` | `compute_profile` | |
| 257 | Baumvorlage: ungültige oder doppelte id | `msg.teaching_profile.tree_template_id_invalid` | – | |
| 260 | Baumvorlage: Name und massnahme nötig | `msg.teaching_profile.tree_template_incomplete` | – | |
| 273 | PALM-Baumvorlage: Gattung nötig | `msg.teaching_profile.palm_tree_template_genus_missing` | – | |
| 277 | PALM-Baumvorlage: {k} muss > 0 sein | `msg.teaching_profile.palm_tree_template_not_positive` | `field` | |
| 279 | PALM-Baumvorlage: form = 1 bis 6 | `msg.teaching_profile.palm_tree_template_shape_invalid` | `min` 1, `max` 6 | |
| 299 | Profile wurden inzwischen geändert; bitte neu laden | `msg.teaching_profile.changed_reload` (`Konflikt`, 409) | – | |

## C. Profilprüfung: Struktur, gebündelt

Dieselbe Strukturprüfung läuft auf zwei Wegen; der Aufrufer wählt den Code:

| Datei | Zeilen | Weg und Bedeutung für die Anzeige | Schlüssel | Parameter |
|---|---|---|---|---|
| `profile.py` | 120, 127, 129, 147, 165, 167, 174, 183, 197, 199, 203, 208, 211, 217, 219, 221, 224, 230, 238, 250, 263, 267 | Beim Laden (`Profile.lesen`) ist die gespeicherte Profildatei ungültig. Hinweis an die Administration. | `msg.teaching_profile.file_invalid` | `diagnostic_detail` nur Protokoll |
| `profile.py` | 120, 127, 129, 147, 165, 167, 174, 183, 197, 199, 203, 208, 211, 217, 219, 221, 224, 230, 238, 250, 263, 267 | Beim Speichern (`Profile.speichern`) sind die gesendeten Profildaten ungültig. Eingabe prüfen und erneut speichern. | `msg.teaching_profile.save_request_invalid` | `diagnostic_detail` nur Protokoll |

In beiden Fällen steht der englische `diagnostic_detail` (Stelle, Schlüssel) nur im Serverprotokoll; HTTP-`detail` ist
der Meldungstext (Prüfbogen 4, Entscheidung 2).

Die Strukturprüfungen betreffen `_objekt`, `_liste`, Typen und unbekannte Schlüssel. Beim Speichern greifen sie,
wenn die Anfrage strukturell nicht zum Schema passt (Editorfehler, eigener Aufruf des Endpunkts); beim Laden, wenn die
Datei von Hand oder durch ein älteres Programm verändert wurde.

**Anforderung an die Umsetzung:** Nur die 22 Strukturfehler dieses Abschnitts werden in `file_invalid` bzw.
`save_request_invalid` übersetzt. Die Editorregeln aus B (Länge, Wertebereich, Reihenfolge, Baumvorlagen) behalten
beim Speichern ihren eigenen Code mit Parametern und kommen so beim Editor an; sie dürfen nicht in die gebündelte
Meldung fallen. Umsetzung: Die Prüfung meldet Strukturfehler mit einer eigenen Kennzeichnung (z. B. Unterklasse
`StructureError`), die der Aufrufer bündelt; alle anderen Meldungen reicht er unverändert durch. Ein Test speichert je
ein Profil mit Strukturfehler und mit verletzter Editorregel und prüft die beiden Codes.

## D. Sitzungsschlüssel (Bereich Zugang)

| Z. | Text heute | Schlüssel | Parameter | OK? |
|---:|---|---|---|---|
| 87 | Kein Sitzungsschlüssel: KC_SITZUNG_SCHLUESSEL setzen (scripts/geheimnisse.py sitzungsschluessel) | `msg.access.session_key_missing` (Prüfbogen 4) | `env_var` = `KC_SITZUNG_SCHLUESSEL` | |
| 81 | KC_SITZUNG_SCHLUESSEL: mindestens 32 Zeichen (scripts/geheimnisse.py sitzungsschluessel) | `msg.access.session_key_too_short` | `env_var`, `min_length` = 32 | |

Der Hinweis auf `scripts/geheimnisse.py` steht in der Vorlage, nicht als Parameter.

## Zusammenfassung

| | Anzahl |
|---|---:|
| Stellen gesamt | 67 (A 25, B 18, C 22 gebündelt, D 2) |
| neue Codes `msg.teaching_profile.*` | 29 (A 12, B 15, C 2; `setting_fixed` stammt aus Prüfbogen 3; `run_project_unknown` ist in Prüfbogen 6 in `msg.project.run_assignment_unknown` aufgegangen) |
| auf `msg.access.permission_denied` | 7 Stellen |
| auf `setting_fixed`, `explore_surface_mode_only`, `session_key_missing` | je 1 Stelle |
| auf `msg.common.*` | 3 bisherige Aufrufstellen (Z. 242, 244, 235) mit 4 Feldprüfungen nach der Aufteilung von Z. 244 (`out_of_range` dreimal, `date_required` einmal) |
| neuer Code `msg.access.*` | 1 (`session_key_too_short`) |

## Entscheidungen Durchsicht 1 (22.11.2026)

1. Recht und Profilauswahl getrennt: `msg.access.permission_denied` für fehlende Rechte, `*_not_selected` für die
   Auswahl im Profil, weil die Abhilfe verschieden ist.
2. Editorregeln einzeln; Strukturfehler gebündelt, getrennt nach Weg: `file_invalid` (gespeicherte Datei),
   `save_request_invalid` (Speicheranfrage); `diagnostic_detail` intern. Nur Strukturfehler werden gebündelt; die
   Meldungen aus B kommen beim Speichern unverändert beim Editor an.
3. Z. 244 in zwei Feldprüfungen auf `msg.common.out_of_range` aufgeteilt.
4. `evaluation_not_selected` mit einheitlichem Parameter `selection = {kind, code}`.
5. `setting_unknown` zeigt die übergebene Kennung wörtlich.

**Nachtrag 12.12.2026 (Nutzerverwaltung Schritt 1a):** Das Profilmerkmal „offen“ entfällt. Text von
`msg.teaching_profile.legacy_case_start_restricted` jetzt „Diesen vorbereiteten Altfall kann nur ein Admin starten.“ /
„Only an administrator can start this prepared legacy case.“; Ersatztext in `profile.py` „Vorbereiteter Altfall: Start
nur durch Admin“. Keine neuen Codes; die Laufnotiz verwendet `msg.access.permission_denied`.
