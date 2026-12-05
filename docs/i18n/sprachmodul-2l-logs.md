# Prüfbogen 12: Logs und Ausgaben in der Sprache des Laufs

Festlegung des Projektleiters vom 05.12.2026 (Weg 1): Was KlimaCheck in Logs und Projektdateien schreibt, steht in der
Sprache der Person, die den Lauf oder Import startet. Der Webserver gibt die Oberflächensprache (Cookie `kc_sprache`)
als `KC_SPRACHE` an Fallbau, Warteschlange, Rechenknoten, Ablage und OpenData-Import weiter
(`sprachmodul.ANFRAGE`, `startsprache()`, `mit_sprache()`). PALM- und PALM-meteo-Logs bleiben im Original.
Englisch maschinell übersetzt.

Betroffene Ausgaben: `fall_bauen.log` (`validation/palm/les_tag/fall_bauen.py`), Import-Log und `HERKUNFT.md`
(`web/klimacheck_web/opendata.py`, Landesadapter, `standort_bauen.py` über `site/gemeinsam/scripts/texte.py`).
`ablegen.log` und die Warteschlange liefen schon über das Sprachmodul; sie erhalten jetzt die Sprache des Laufs.

Kommandozeile, erster Teil: `--help` und Meldungen von `fall_bauen.py`, `bericht.py`, `rechenknoten.py`, `ablegen.py`.
Noch nicht umgestellt: Wartezeilen in `starten.log` aus `core/klimacheck_core/ressourcen.py` (Kern ohne Sprachmodul,
nur Rechenknoten und alte Startskripte), `--help` und Ausgaben der Standort-, Verwaltungs- und Entwicklungswerkzeuge.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `cli.case_build.recipe_written` | Fallrezept: {path} | Case recipe: {path} | |
| `cli.case_build.grid_rotated` |   Gitter um {angle}° gedreht: Wind aus {direction_geo}° geografisch = {direction_model}° im Modell |   Grid rotated by {angle}°: wind from {direction_geo}° geographic = {direction_model}° in the model | |
| `cli.case_build.scenario_package` |   Szenario-Paket: {path} |   Scenario package: {path} | |
| `cli.case_build.scenario_package_failed` |   Szenario-Paket nicht geschrieben: {error} |   Scenario package not written: {error} | |
| `cli.case_build.case_in` | Fall {case_id} in {path} | Case {case_id} in {path} | |
| `cli.case_build.model_adjustment` |   ACHTUNG Modellanpassung: {text} |   NOTE model adjustment: {text} | |
| `cli.case_build.buffer` |   h_max {h_max} m; Puffer luv/lee/seite {windward}/{leeward}/{side} m ({roles}) |   h_max {h_max} m; buffer windward/leeward/side {windward}/{leeward}/{side} m ({roles}) | |
| `cli.case_build.side_role` | {side}: {role} | {side}: {role} | |
| `cli.case_build.side.nord` | Nord | north | |
| `cli.case_build.side.ost` | Ost | east | |
| `cli.case_build.side.sued` | Süd | south | |
| `cli.case_build.side.west` | West | west | |
| `cli.case_build.role.luv` | luv | windward | |
| `cli.case_build.role.lee` | lee | leeward | |
| `cli.case_build.role.seite` | seitlich | side | |
| `cli.case_build.grid` |   Gitter {nx} x {ny} x {nz}, fein bis {fine_to} m, Oberrand {top} m |   Grid {nx} x {ny} x {nz}, fine up to {fine_to} m, model top {top} m | |
| `cli.case_build.grid_relief` | , Gelände {relief} m Unterschied | , terrain {relief} m difference | |
| `cli.case_build.surface_mode` |   Oberflächenmodus: Vorlauf {hours} h bis {hour} Uhr Ortszeit, Ausgabe im Vorlauf; kein pmeteo nötig |   Surface mode: spin-up {hours} h until {hour}:00 local time, output during spin-up; pmeteo not needed | |
| `cli.case_build.les_window` |   LES {start}–{end} Uhr Ortszeit, origin {origin} UTC, Oberflächenvorlauf {hours} h |   LES {start}–{end} h local time, origin {origin} UTC, surface spin-up {hours} h | |
| `doc.provenance.title` | # Herkunft der Standortdaten | # Provenance of the site data | |
| `doc.provenance.retrieved` | Abruf und Verarbeitung: {datetime} (UTC). | Retrieval and processing: {datetime} (UTC). | |
| `doc.provenance.intro` | Der Webimport lädt die Landesdaten und OpenStreetMap für das gewählte Gebiet. Der Standortpaketbau rastert Gebäudemodelle und die daraus und aus OSM abgeleitete Materialkarte auf 1 m. Fehlende Belagsinformationen können als Modellvorgabe ergänzt sein. Der Import ersetzt keine Nachkartierung. Die Geländehöhen stammen aus DGM1. Referenzbäume brauchen eine Nachkartierung. | The web import loads the state data and OpenStreetMap for the selected area. Building the site package rasterises the building models and the material map derived from them and from OSM at 1 m. Missing surface information may be filled with model defaults. The import does not replace field mapping. Terrain heights come from DGM1. Reference trees need field mapping. | |
| `doc.provenance.osm` | - OpenStreetMap (Overpass), Lizenz ODbL 1.0, Landnutzung, Wege und Baumpositionen. | - OpenStreetMap (Overpass), licence ODbL 1.0, land use, paths and tree positions. | |
| `doc.provenance.source_line` | - {agency}, {title} ({identifier}), {url}, {licence}. | - {agency}, {title} ({identifier}), {url}, {licence}. | |
| `doc.provenance.table_head` | \| Ebene \| Quelle \| Pflicht \| Abrufstatus \| Übernommene Objekte \| | \| Layer \| Source \| Required \| Retrieval status \| Objects taken over \| | |
| `doc.provenance.see_recipe` | siehe Quellenrezept | see source recipe | |
| `doc.provenance.yes` | ja | yes | |
| `doc.provenance.no` | nein | no | |
| `doc.provenance.area` | Abrufgebiet in EPSG:25832: `{area}`. | Retrieval area in EPSG:25832: `{area}`. | |
| `doc.provenance.closing` | Ein erfolgreicher Abruf kann ungeprüfte Standardbeläge im Modell hinterlassen. Abrufstatus und Verarbeitungsergebnisse stehen in `eingaben/data/autoimport_status.json`. Die Quellenaufnahme verwendet den Abrufzeitpunkt. Ein Veröffentlichungszeitraum der Geodaten ist nur bekannt, soweit er in den Anbietermetadaten dokumentiert ist. | A successful retrieval can leave unchecked default surfaces in the model. Retrieval status and processing results are stored in `eingaben/data/autoimport_status.json`. The source record uses the retrieval time. A publication period of the geodata is only known where the provider metadata document it. | |
| `cli.site.import_area` | Importgebiet {area} ({width} x {height} m), Mitte {centre} | Import area {area} ({width} x {height} m), centre {centre} | |
| `cli.site.gpkg_created` | GeoPackage fehlt, leere Vorlage angelegt: {path} | GeoPackage missing, empty template created: {path} | |
| `cli.site.study_area_set` | Untersuchungsgebiet auf {area} gesetzt | Study area set to {area} | |
| `cli.site.status_file` | STATUS: {path} | STATUS: {path} | |
| `cli.site.nrw_tiles` | NRW-LoD2: {count} Kacheln werden im Abrufgebiet ausgewertet | NRW LoD2: evaluating {count} tiles in the retrieval area | |
| `cli.site.overpass_round` | Overpass: Runde {round} nach {pause_s} s Pause | Overpass: attempt {round} after a {pause_s} s pause | |
| `cli.site.overpass_request` | Overpass: Abruf bei {url} | Overpass: request to {url} | |
| `cli.site.osm_saved` | OSM gespeichert: {path} {count} Elemente | OSM saved: {path} {count} elements | |
| `cli.site.request` | Abruf {host} | Request {host} | |
| `cli.site.progress_not_updated` | Abrufstatus konnte nicht aktualisiert werden: {error} | Retrieval status could not be updated: {error} | |
| `cli.site.bytes_read` | Abruf {source}: {bytes} Bytes gelesen | Request {source}: {bytes} bytes read | |
| `cli.site.created` | angelegt: {path} | created: {path} | |
| `cli.site.error` | FEHLER: {error} | ERROR: {error} | |
| `cli.site.inputs_missing` | Abbruch, Eingaben fehlen (Ziel unberührt): | Aborted, inputs missing (target unchanged): | |
| `cli.site.changed_since_package` |   geändert seit letztem Paket: {name} |   changed since the last package: {name} | |
| `cli.site.new_since_package` |   neu gegenüber letztem Paket: {name} |   new compared with the last package: {name} | |
| `cli.site.envimet_summary` | {name}: {nx}×{ny} Zellen, Bodensätze {soil_sets}, Gebäudesätze {building_sets}, Zellen {cells}, Bäume {trees}, Warnungen {warnings} | {name}: {nx}×{ny} cells, soil sets {soil_sets}, building sets {building_sets}, cells {cells}, trees {trees}, warnings {warnings} | |
| `cli.site.cells_before` |   Zellen vorher: {cells} |   Cells before: {cells} | |
| `cli.site.finding` |   BEFUND: {text} |   FINDING: {text} | |
| `cli.site.aborted_findings` | Abbruch wegen Befunden (Ziel unberührt). | Aborted because of findings (target unchanged). | |
| `cli.site.dry_run` | trocken: nichts geschrieben. | dry run: nothing written. | |
| `cli.site.written` | geschrieben: {path} | written: {path} | |
| `cli.site.old_package_saved` | altes Paket gesichert: {path} | previous package saved: {path} | |
| `cli.site.export_aborted` | Abbruch: Export Code {code}, Befunde {findings} (Ziel unberührt). | Aborted: export code {code}, findings {findings} (target unchanged). | |
| `cli.site.download_summary` | {name}: {nx}×{ny} Zellen, Gebäude {buildings}, Bäume {trees}, Herkunft {origin} | {name}: {nx}×{ny} cells, buildings {buildings}, trees {trees}, origin {origin} | |
| `cli.case_build.help.description` | PALM-Fall bauen (LES-Tagesgang oder Oberflächenmodus): Standortpaket oder Legacy-Treiber -> PALM-Job. | Build a PALM case (LES daily cycle or surface mode): site package or legacy driver -> PALM job. | |
| `cli.case_build.help.source` | Legacy-Static-Driver (netCDF) | legacy static driver (netCDF) | |
| `cli.case_build.help.package` | Standortpaket-Ordner | site package folder | |
| `cli.case_build.help.case` | Fallname, höchstens 80 Zeichen (PALM run_identifier) | case name, at most 80 characters (PALM run_identifier) | |
| `cli.case_build.help.buffer` | Puffer stufenlos: luv FAKTOR · h_max, lee doppelt, seitlich die Hälfte (FAKTOR 5 = Stufe 3); ersetzt --stufe | continuous buffer: windward FACTOR · h_max, leeward twice that, sides half (FACTOR 5 = level 3); replaces --stufe | |
| `cli.case_build.help.context` | Umgebung in m um das dynamische Gebiet als echte Gebäude/Flächen mitrechnen (Schatten und Wind der Nachbarn), nur so weit das Paket reicht; nicht ausgewertet | surroundings in m around the dynamic domain computed as real buildings/surfaces (shade and wind from neighbours), as far as the package reaches; not evaluated | |
| `cli.case_build.help.no_transpiration` | plant_canopy_transpiration aus (Kronen ohne Verdunstungskühlung) | plant_canopy_transpiration off (crowns without evaporative cooling) | |
| `cli.case_build.help.hmax` | h_max über alle Szenarien des Standorts [m]; sonst aus der Szene | h_max over all scenarios of the site [m]; otherwise from the scene | |
| `cli.case_build.help.start` | LES-Beginn, Ortszeit | LES start, local time | |
| `cli.case_build.help.end` | LES-Ende, Ortszeit | LES end, local time | |
| `cli.case_build.help.utc_offset` | MESZ = 2 | CEST = 2 | |
| `cli.case_build.help.sun_above` | LES-Fenster = Sonnenhöhe über GRAD (PALM-Sonnenformel), auf volle Stunden gerundet; ersetzt --von/--bis | LES window = solar elevation above DEGREES (PALM solar formula), rounded to full hours; replaces --von/--bis | |
| `cli.case_build.help.mode` | les: Vorlauf + LES im Fenster; oberflaeche: nur Vorlauf bis Fensterende, Ausgabe im Vorlauf | les: spin-up + LES in the window; oberflaeche: spin-up only until the end of the window, output during spin-up | |
| `cli.case_build.help.forcing` | JSON mit SimpleForcing-Feldern (Meteo-Profil); sonst heißer Tag | JSON with SimpleForcing fields (weather profile); otherwise hot day | |
| `cli.case_build.help.water` | Wassertemperatur der Wasserflächen (°C); sonst aus der Messreihe (Tagesmittel wasser_c) oder dem Meteo-Profil (wasser_t) oder dem Standortwert; sonst Annahme nach Jahreszeit (Winter 4, Frühjahr 9,85, Sommer 19, Herbst 14,43 °C) | water temperature of water surfaces (°C); otherwise from the measurement series (daily mean wasser_c), the weather profile (wasser_t) or the site value; otherwise a seasonal assumption (winter 4, spring 9.85, summer 19, autumn 14.43 °C) | |
| `cli.case_build.help.forcing_series` | gemessener Antrieb: <name>_protokoll.json aus antrieb_bauen.py (stündlich T, rH, Wind, Druck, optional Strahlung); LES-Profile aus der Reihe, Strahlung extern; statt --antrieb | measured forcing: <name>_protokoll.json from antrieb_bauen.py (hourly T, RH, wind, pressure, optional radiation); LES profiles from the series, radiation external; instead of --antrieb | |
| `cli.case_build.help.scenario` | Szenario-JSON (Maßnahmenliste, core.szenario); nur mit --paket | scenario JSON (list of interventions, core.szenario); only with --paket | |
| `cli.case_build.help.purpose` | Zweck des Laufs, freie Kategorie | purpose of the run, free category | |
| `cli.case_build.help.tag` | Inhaltliches Tag, mehrfach möglich | content tag, may be repeated | |
| `cli.case_build.help.labels` | Eingefrorene Laufkennzeichnung aus der Vorbereitung | frozen run labels from the preparation | |
| `cli.case_build.help.note` | zusätzlicher Eintrag in <fall>_fall.json (Text), z. B. standort_id=helios; mehrfach | additional entry in <fall>_fall.json (text), e.g. standort_id=helios; may be repeated | |
| `cli.case_build.help.ensemble` | PALM ensemble_member_nr (1–99): andere Zufallsfolge der Anfangsstörungen, sonst gleich; 0 = PALM-Vorgabe | PALM ensemble_member_nr (1–99): different random sequence of the initial perturbations, otherwise identical; 0 = PALM default | |
| `cli.case_build.help.minutes` | LES nach M Minuten beenden (end_time), der Treiber deckt weiter --von bis --bis ab | end the LES after M minutes (end_time); the driver still covers --von to --bis | |
| `cli.case_build.help.skip_trees` | Bäume mit fehlenden Maßen auslassen statt abzubrechen (wird in <fall>_fall.json vermerkt) | omit trees with missing dimensions instead of aborting (recorded in <fall>_fall.json) | |
| `cli.case_build.help.recipe_only` | Nur vollständiges Fallrezept einfrieren, keine PALM-Eingaben bauen | only freeze the complete case recipe, do not build PALM inputs | |
| `cli.case_build.help.palm_parameters` | Forschungsparameter als geprüfte JSON-Werte | research parameters as validated JSON values | |
| `cli.case_build.help.epilog` | Alternativ: --rezept DATEI [--rezept-sha256 HASH] [--nur-rezept]; keine Parameterüberschreibung. | Alternatively: --rezept FILE [--rezept-sha256 HASH] [--nur-rezept]; parameters cannot be overridden. | |
| `cli.case_build.help.err_scenario` | --szenario nur zusammen mit --paket | --szenario only together with --paket | |
| `cli.case_build.help.err_note` | --notiz {value}: SCHLUESSEL=WERT, Schlüssel klein mit _ | --notiz {value}: KEY=VALUE, key in lower case with _ | |
| `cli.case_build.help.err_forcing` | --antrieb und --antrieb-reihe schließen sich aus | --antrieb and --antrieb-reihe are mutually exclusive | |
| `cli.case_build.help.err_labels` | --kennzeichnung nicht mit --zweck/--lauf-tag kombinieren | do not combine --kennzeichnung with --zweck/--lauf-tag | |
| `cli.case_build.help.description_recipe` | Fall aus vorgelagertem Rezept bauen | build a case from a prepared recipe | |
| `cli.case_build.help.err_buffer` | --puffer: 0,25 bis 10 (Vielfache von h_max) | --puffer: 0.25 to 10 (multiples of h_max) | |
| `cli.archive.batch_missing` | Batch {batch_id}: {path} fehlt | Batch {batch_id}: {path} missing | |
| `cli.batch.rans_output_missing` | RANS: frische {kind}-Ausgabe für {variables} fehlt | RANS: fresh {kind} output for {variables} missing | |
| `cli.store.log_not_writable` | Protokoll nicht schreibbar: {error} | Log not writable: {error} | |
| `cli.node.description` | Dateibasierter Fallbau und Einzelstart mit lokaler Rechenkonfiguration. | File-based case building and single start with the local compute configuration. | |
| `cli.node.once` | Höchstens einen Auftrag abarbeiten | Process at most one job | |
| `cli.node.role_required` | KC_ROLLE=rechner erforderlich | KC_ROLLE=rechner required | |
| `cli.report.description` | Lauf- und Vergleichsbericht eines PALM-Falls. | Run and comparison report of a PALM case. | |
| `cli.report.case` | Lauf für den Einzelbericht oder Ist-Lauf für den Vergleich | run for the single report, or the baseline run for the comparison | |
| `cli.report.comparison` | Soll-Lauf für den Vergleichsbericht Ist − Soll | plan run for the comparison report baseline minus plan | |
| `cli.report.jobs` | Jobordner (Vorgabe: KC_JOBS bzw. Ablage) | job folder (default: KC_JOBS or the storage layout) | |
| `cli.report.version2` | zweite Fassung <fall>_bericht_v2.* neben der ersten (ältere Läufe); FALL 'alle' = alle fertigen | second version <fall>_bericht_v2.* next to the first (older runs); FALL 'alle' = all completed runs | |
| `cli.report.error` | Fehler: {error} | Error: {error} | |
| `cli.report.job_missing` | Jobordner fehlt: {path} | Job folder missing: {path} | |
