# Prüfbogen 10: Ausgaben der Projektwerkzeuge (Kommandozeile)

Stand 01.12.2026. Eingebaut 01.12.2026; Englisch maschinell übersetzt nach Vorgabe vom 01.12. (siehe [Plan](sprachmodul-plan.md)), Durchsicht offen. Anlass: Entscheidung zu Prüfbogen 9, H4.3. Was Admins auf der Kommandozeile lesen,
geht über das Sprachmodul wie Oberfläche und Protokoll der Warteschlange.

Nachgelesen: `site/gemeinsam/scripts/projekt.py` (alle `print`, `SystemExit`, `zeile`), `faelle_entfernen.py`,
`site/projekt_neu.sh` (`log`), `site/projekt.sh` (`echo`). Pfade, Befehle, Fallnamen und Zahlen bleiben Parameter
und werden nicht übersetzt. Begriffe wie in den Prüfbögen 2 und 7: Standortpaket = site package, Standortrezept = site
recipe, Basis = base model, Variante = variant, Maßnahme = intervention, Klimabedingung = weather condition,
Meteo-Profil = weather profile, Messreihe = measurement series, Rechnung = simulation profile.

## A. Umsetzung

1. `projekt.py` und `faelle_entfernen.py` bekommen `--sprache de|en`, wie `klimacheck_web.warteschlange`. Fehlt die
   Angabe, gilt `KC_SPRACHE` aus der Umgebungsdatei, sonst Deutsch. `site/projekt.sh` reicht `--sprache` durch.
2. Shellskripte holen ihre Zeilen mit `$PY -m klimacheck_web.sprachmodul <schlüssel> name=wert …` (neuer kleiner
   Aufruf im Sprachmodul).
3. Die Hilfetexte von argparse (`--help`) bleiben in diesem Bogen außen vor. Offene Frage in D.

## B. Statusmarken (`projekt.py status`, erste Spalte)

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `cli.project.mark.ok` | ok | ok | |
| `cli.project.mark.missing` | fehlt | missing | |
| `cli.project.mark.outdated` | veraltet | outdated | |
| `cli.project.mark.empty` | leer | empty | |
| `cli.project.mark.note` | Hinweis | Note | |
| `cli.project.mark.warning` | WARNUNG | WARNING | |
| `cli.project.mark.ready` | bereit | ready | |
| `cli.project.mark.waiting` | wartet | waiting | |
| `cli.project.mark.export` | export | export | |
| `cli.project.mark.complete` | fertig | complete | |
| `cli.project.mark.aborted` | abgebr. | aborted | |
| `cli.project.mark.open` | offen | open | |

## C. Zeilen

### projekt.py

| Z. | Schlüssel | Parameter | Deutsch (wie bisher) | Englisch (maschinell) | OK? |
|---|---|---|---|---|---|
| 76 | `cli.project.recipe_missing` | `file` | kein Projektrezept {file} | No project recipe {file} | |
| 85 | `cli.project.base_and_site` | `file`, `site` | {file}: 'basis' und 'standort' zugleich; die Basis gehört zum Standort {site} | {file}: 'basis' and 'standort' are both set; the base model belongs to site {site} | |
| 106 | `cli.project.recipe_invalid` | `file`, `detail` | {file}: {detail} | {file}: {detail} | |
| 137 | `cli.project.base_legacy` | `site`, `package` | Basis (model_base): Standort {site} ohne Standortrezept (Altablage), Paket {package} | Base model (model_base): site {site} without site recipe (legacy storage), package {package} | |
| 145 | `cli.project.base` | `site`, `title`, `source` | Basis (model_base): Standort {site} ({title}), Quelle {source} | Base model (model_base): site {site} ({title}), source {source} | |
| 150 | `cli.project.recipe_target_differs` | `target`, `package` | Standortrezept baut nach {target}, die Weboberfläche liest {package} | The site recipe builds into {target}; the web interface reads {package} | |
| 152 | `cli.project.package_missing` | `package` | Paket {package}; Schritt: basis | Package {package}; step: basis | |
| 155 | `cli.project.package` | `package` | Paket {package} | Package {package} | |
| 155 | `cli.project.package_changed` | `package`, `files` | Paket {package}; seit dem Bau geändert oder ohne Prüfsummen: {files} | Package {package}; changed since the build or without checksums: {files} | |
| 161 | `cli.project.variants_heading` | – | Varianten (model_adapted) | Variants (model_adapted) | |
| 163 | `cli.project.no_variants_base_only` | – | keine; nur die Basis wird gerechnet | none; only the base model is simulated | |
| 167 | `cli.project.variant_missing` | `variant`, `file` | {variant}: {file} (in der Weboberfläche anlegen) | {variant}: {file} (create it in the web interface) | |
| 170 | `cli.project.variant` | `variant`, `count`, `sha256` | {variant}: {count} Maßnahmen, sha256 {sha256} | {variant}: {count} interventions, sha256 {sha256} | |
| 170 | `cli.project.variant_empty` | `variant`, `sha256` | {variant}: 0 Maßnahmen, sha256 {sha256} (gleich der Basis, Vergleich ergibt null) | {variant}: 0 interventions, sha256 {sha256} (same as the base model; the comparison is zero) | |
| 182 | `cli.project.open_data_only` | `step`, `source` | {step}: nur für Basismodelle aus offenen Daten (Quelle download), hier {source} | {step}: only for base models from open data (source download); here {source} | |
| 191 | `cli.project.run_at_site` | `step`, `site` | {step}: Das Basismodell gehört zum Standort {site}; dort ausführen: site/projekt.sh {site} {step} | {step}: the base model belongs to site {site}; run it there: site/projekt.sh {site} {step} | |
| 221 | `cli.project.weather_heading` | – | Klimabedingungen | Weather conditions | |
| 226 | `cli.project.weather_ideal` | `name`, `profile`, `date` | {name}: ideal, Meteo-Profil {profile}, Tag {date} | {name}: ideal, weather profile {profile}, day {date} | |
| 230 | `cli.project.series_missing` | `name`, `file` | {name}: Messreihe {file}; Schritt: klima | {name}: measurement series {file}; step: klima | |
| 234 | `cli.project.series` | `name`, `series`, `kind`, `date`, `raised`, `hours`, `wind_min` | {name}: Messreihe {series} ({kind}), Tag {date}; Wind in {raised} von {hours} Stunden auf {wind_min} m/s angehoben | {name}: measurement series {series} ({kind}), day {date}; wind raised to {wind_min} m/s in {raised} of {hours} hours | |
| 244 | `cli.project.weather_error` | `name`, `detail` | {name}: {detail} | {name}: {detail} | |
| 246 | `cli.project.series_short` | `name`, `series`, `date` | {name}: Messreihe {series}, Tag {date} | {name}: measurement series {series}, day {date} | |
| 246 | `cli.project.series_changed` | `name`, `series`, `date`, `files` | {name}: Messreihe {series}, Tag {date}; seit dem Bau geändert: {files} | {name}: measurement series {series}, day {date}; changed since the build: {files} | |
| 255 | `cli.project.profile_nothing_to_build` | `name`, `profile` | {name}: Meteo-Profil {profile} (Weboberfläche), nichts zu bauen | {name}: weather profile {profile} (web interface), nothing to build | |
| 258 | `cli.project.series_ready` | `name`, `series` | {name}: fertige Messreihe {series} (reihe_bauen.py), nichts zu bauen | {name}: measurement series {series} already built (reihe_bauen.py), nothing to build | |
| 334 | `cli.project.cases_summary` | `variants`, `weather`, `profiles`, `total`, `batch` | Fälle: (Basis + {variants} Varianten) x {weather} Klima x {profiles} Rechnungen = {total}; Batch {batch} | Cases: (base model + {variants} variants) × {weather} weather conditions × {profiles} simulation profiles = {total}; batch {batch} | |
| 337 | `cli.project.batch_missing` | – | Batch nicht angelegt; Schritt: faelle | Batch not created; step: faelle | |
| 347 | `cli.project.surface_measured_note` | – | * Messung im Oberflächenmodus: nur die Tageskennwerte wirken (Min/Max), Strahlung wolkenlos; gemessene Strahlung und Stundenwerte erst in der LES (docs/palm/methode-les-tagesgang.md, 4.5) | * Measurement in surface mode: only the daily values (min/max) take effect, radiation is clear-sky; measured radiation and hourly values only in the LES (docs/palm/methode-les-tagesgang.md, 4.5) | |
| 353 | `cli.project.comparisons_heading` | – | Vergleiche (Variante gegen Basis, gleiche Klimabedingung und Rechnung) | Comparisons (variant against base model, same weather condition and simulation profile) | |
| 355 | `cli.project.no_variants` | – | keine Varianten | no variants | |
| 359 | `cli.project.comparison` | `variant`, `base`, `weather`, `profile` | {variant} gegen {base}, {weather}, {profile} | {variant} against {base}, {weather}, {profile} | |
| 359 | `cli.project.comparison_ready` | `variant`, `base`, `weather`, `profile`, `case`, `comparison` | {variant} gegen {base}, {weather}, {profile}: Weboberfläche Fall {case}, Vergleich {comparison} | {variant} against {base}, {weather}, {profile}: web interface case {case}, comparison {comparison} | |
| 368 | `cli.project.no_matching_cases` | `profile`, `weather`, `profiles`, `weathers` | keine Fälle mit Rechnung {profile} und Klima {weather}; im Projekt: Rechnungen {profiles}, Klima {weathers} | No cases with simulation profile {profile} and weather condition {weather}; the project has simulation profiles {profiles} and weather conditions {weathers} | |
| 381 | `cli.project.skip_complete` | `scenario`, `weather`, `profile`, `case` | fertig, übersprungen: {scenario} {weather} {profile} ({case}) | complete, skipped: {scenario} {weather} {profile} ({case}) | |
| 383 | `cli.project.skip_queued` | `batch`, `scenario`, `weather`, `profile` | in Batch {batch} (läuft oder wartet), übersprungen: {scenario} {weather} {profile} | in batch {batch} (running or queued), skipped: {scenario} {weather} {profile} | |
| 385 | `cli.project.skip_not_queued` | `batch`, `scenario`, `weather`, `profile` | in Batch {batch} (angelegt, nicht eingereiht), übersprungen: {scenario} {weather} {profile}; mit klimacheck_web.batch starten {batch} einreihen | in batch {batch} (created, not queued), skipped: {scenario} {weather} {profile}; queue it with klimacheck_web.batch starten {batch} | |
| 390 | `cli.project.nothing_new` | – | Alle ausgewählten Fälle sind fertig oder schon eingeplant; kein neuer Batch. | All selected cases are complete or already planned; no new batch. | |
| 394 | `cli.project.too_many_cases` | `count`, `max_count`, `weathers`, `profiles` | {count} Fälle, ein Batch fasst höchstens {max_count}. Mit --szenario, --klima und --rechnung eingrenzen (Klima: {weathers}; Rechnungen: {profiles}); Aufrufe je Studie in docs/studien.md, Abschnitt 5. | {count} cases; a batch holds at most {max_count}. Narrow the selection with --szenario, --klima and --rechnung (weather conditions: {weathers}; simulation profiles: {profiles}); commands for each study in docs/studien.md, section 5. | |
| 405 | `cli.project.batch_plan` | `batch`, `count` | Batch {batch}: {count} Fälle | Batch {batch}: {count} cases | |
| 409 | `cli.project.dry_run` | `json` | trocken: nichts angelegt. Ohne Projektläufer: python3 -m klimacheck_web.batch anlegen <datei.json> mit {json} | Dry run: nothing created. Without the project runner: python3 -m klimacheck_web.batch anlegen <file.json> with {json} | |
| 413 | `cli.project.batch_queued` | `batch`, `count`, `command` | angelegt und eingereiht: Batch {batch}, {count} Fälle. Der Abarbeiter des Webservers rechnet sie nacheinander (docs/laufverwaltung.md); Stand: {command} | Created and queued: batch {batch}, {count} cases. The web server’s worker runs them in order (docs/laufverwaltung.md); status: {command} | |
| 432 | `cli.project.no_output` | – | kein Fall mit Ausgabe; erst rechnen (Schritt faelle) | No case with output; run the simulations first (step faelle) | |
| 438 | `cli.project.qgis_hint` | – | In QGIS: Ebene hinzufügen → Raster, die .tif-Dateien wählen; die Stile (.qml) kommen mit. | In QGIS: Add Layer → Raster, select the .tif files; the styles (.qml) are included. | |
| 455 | `cli.project.header` | `project`, `folder`, `title` | Projekt {project} ({folder}): {title} | Project {project} ({folder}): {title} | |
| 461 | `cli.project.profiles` | `profiles` | Rechnungen: {profiles} | Simulation profiles: {profiles} | |
| 468 | `cli.project.export_status` | `count`, `folder` | Export nach QGIS: {count} Ordner in {folder} (Schritt: export) | Export to QGIS: {count} folders in {folder} (step: export) | |

`cli.project.base` ohne Titel: dieselbe Zeile ohne „({title})“ als `cli.project.base_untitled`.

### faelle_entfernen.py

| Z. | Schlüssel | Parameter | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|---|---|
| 85 | `cli.cleanup.protected` | `case_id` | GESCHÜTZT {case_id} (wartet oder läuft) | PROTECTED {case_id} (queued or running) | |
| 91, 97, 115 | `cli.cleanup.deleting` | `path` | lösche {path} | deleting {path} | |
| 91, 97, 115 | `cli.cleanup.would_delete` | `path` | würde löschen {path} | would delete {path} | |
| 97 | `cli.cleanup.batch` | `path` | Batch {path} | batch {path} | |
| 105 | `cli.cleanup.data_git` | `count` | Daten-git: {count} Ergebnisordner als gelöscht eingetragen | Data git: {count} result folders recorded as deleted | |
| 113 | `cli.cleanup.kept` | `name` | bleibt {name} | kept {name} | |

Die Commit-Nachricht im Daten-git („Ergebnisse entfernt: … Fälle“) bleibt deutsch wie alle Commit-Nachrichten dort.

### site/projekt_neu.sh und site/projekt.sh

| Ort | Schlüssel | Parameter | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|---|---|
| projekt_neu.sh 17 | `cli.rerun.failed` | – | FEHLER, abgebrochen | ERROR, aborted | |
| projekt_neu.sh 24 | `cli.rerun.start` | `project`, `batch`, `pid`, `code` | Start: Projekt {project}, Batch {batch}, pid {pid}, Code {code} | Start: project {project}, batch {batch}, pid {pid}, code {code} | |
| projekt_neu.sh 28 | `cli.rerun.host_free` | – | Rechner frei | Computer free | |
| projekt_neu.sh 33 | `cli.rerun.delete_failed` | – | FEHLER beim Löschen | ERROR while deleting | |
| projekt_neu.sh 36 | `cli.rerun.queued` | `batch`, `command` | Batch {batch} eingereiht; Verlauf: {command} | Batch {batch} queued; progress: {command} | |
| projekt.sh 24 | `cli.project_sh.venv_missing` | `venv`, `command` | projekt.sh: venv fehlt ({venv}): {command} | projekt.sh: venv missing ({venv}): {command} | |
| projekt.sh 27 | `cli.project_sh.projects_in` | `folder` | Projekte in {folder}/projekte: | Projects in {folder}/projekte: | |
| projekt.sh 27 | `cli.project_sh.kc_daten_unset` | – | (KC_DATEN nicht gesetzt) | (KC_DATEN not set) | |

## C2. Prüfung des Projektrezepts (Teil von `cli.project.recipe_invalid`, `detail`)

| Schlüssel | Parameter | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|---|
| `cli.project.check.missing` | `field` | {field} fehlt | {field} is missing | |
| `cli.project.check.variants_without_base` | `base` | varianten ohne '{base}' (die Basis ist das Projekt) | varianten without '{base}' (the base model is the project) | |
| `cli.project.check.ideal_values` | `name` | klima[{name}]: Werte gehören ins Meteo-Profil, hier nur 'profil' | klima[{name}]: values belong in the weather profile; only 'profil' here | |
| `cli.project.check.weather_kind` | `name` | klima[{name}]: art ideal (profil) oder messung (rezept oder reihe) | klima[{name}]: art ideal (profil) or messung (rezept or reihe) | |
| `cli.project.check.wind_min` | `name` | klima[{name}]: wind_min 0–10 m/s, nur bei art messung | klima[{name}]: wind_min 0–10 m/s, only with art messung | |
| `cli.project.check.unknown_profiles` | `profiles` | rechnung: unbekannte Rechenprofile {profiles} (site/gemeinsam/rechenprofile.json) | rechnung: unknown simulation profiles {profiles} (site/gemeinsam/rechenprofile.json) | |

Dazu `cli.project.mark.none` („–“) für Zeilen ohne Zustand.

Die englischen Werkzeugbeschreibungen für `mof_laubstreu.py` und `ressourcen_starten.py` sind maschinell übersetzt.

## D. Offene Fragen

1. `--help`-Texte (argparse) von `projekt.py`, `faelle_entfernen.py`, `klimacheck_web.batch` und
   `klimacheck_web.warteschlange`: auch über das Sprachmodul, oder deutsch lassen?
2. Fehlt `KC_SPRACHE` in der Umgebungsdatei, gilt Deutsch. Soll `install/04_klimacheck.sh` die Variable anlegen?

## E. Protokollsicherung (`scripts/protokolle_sichern.py`, 05.12.2026; Englisch maschinell, Durchsicht offen)

| Schlüssel | Parameter | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|---|
| `cli.sessions.copy` | `source`, `target` | sichere {source} → {target} | backing up {source} → {target} | |
| `cli.sessions.help` | – | KI-Sitzungsprotokolle sichern und nach Projekt ordnen: KlimaCheck nach ai-logs/klimacheck, übrige nach ai-logs/others/<Projektordner>; kopiert nur, löscht und überschreibt nie | Back up AI session logs sorted by project: KlimaCheck to ai-logs/klimacheck, others to ai-logs/others/<project folder>; only copies, never deletes or overwrites | |
| `cli.sessions.help_source` | – | weiterer Ordner mit Protokollen (mehrfach möglich) | additional directory with logs (repeatable) | |
| `cli.sessions.help_target` | – | Zielordner (Vorgabe ~/dev/ai-logs) | Target directory (default ~/dev/ai-logs) | |
| `cli.sessions.summary` | `new`, `target`, `unchanged`, `versions` | {new} neu, {versions} neue Fassungen, {unchanged} unverändert; Ziel {target} | {new} new, {versions} new versions, {unchanged} unchanged; target {target} | |
| `cli.sessions.would_copy` | `source`, `target` | würde sichern {source} → {target} | would back up {source} → {target} | |
