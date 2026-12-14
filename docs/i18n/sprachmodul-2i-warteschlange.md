# Sprachmodul, Meldungen: Warteschlange der Läufe (Prüfbogen 9)

Stand 01.12.2026, durchgesehen und freigegeben 01.12.2026 (Englisch einschließlich). Form nach [Prüfbogen 7](sprachmodul-2g-lauf-batch.md). Anlass: Die Laufverwaltung
wird vereinfacht. Eine Warteschlange mit Abarbeiter ersetzt Startskripte je Batch und Lauf, `starten.pid`, `batch.pid`,
`ENDE`, die Rechnersperre und die Reservierungstabelle. Die Kern- und RAM-Prüfung (`ressourcen.zulassung`) bleibt
unverändert, ihre Wartegründe (`msg.run.wait_cores`, `msg.run.wait_ram`) auch. Grundlage gelesen: `batch.py`,
`speicher.py` (Laufverwaltung, `wartestatus`, `laufabbruchmeldung`), `pipeline.py`, `ressourcen.py` im Stand
`i18n/einzelbericht` (9129ee4). Englisch in dieser Fassung ist **Vorschlag, nicht durchgesehen**.

## A. Weiterverwendete Codes (unverändert)

| Verwendung in der Warteschlange | Code |
|---|---|
| Lauf eingereiht, noch nicht geprüft | `msg.run.waiting_for_check` |
| Wartegrund Kerne / RAM | `msg.run.wait_cores`, `msg.run.wait_ram` |
| Anforderung nie erfüllbar (Lauf endet mit Grund statt zu hängen) | `msg.run.cores_exceed_budget`, `msg.run.ram_never_sufficient` |
| Ungültige Grenzen oder Gitterangaben | `msg.run.resource_state_invalid` |
| Fallbau fehlgeschlagen | `msg.case_build.build_failed` (`case_id`) und die Fachmeldungen aus `fall_bauen.log` wie bisher |
| Fall unbekannt, nicht gebaut, läuft oder fertig | `msg.run.case_unknown`, `msg.run.case_not_built`, `msg.run.case_running_or_done` |
| Fertiger Lauf bleibt unverändert | `msg.case_recipe.run_finished_unchanged` |

## B. Neue Codes

| Anlass | Schlüssel | Parameter | Deutsch | Englisch (Vorschlag) | OK? |
|---|---|---|---|---|---|
| Einreihen, obwohl schon eingereiht | `msg.run.already_queued` | `case_id` | Der Fall {case_id} steht bereits in der Warteschlange. | Case {case_id} is already in the queue. | |
| Entfernen oder Vorziehen, aber nicht eingereiht | `msg.run.not_queued` | `case_id` | Der Fall {case_id} steht nicht in der Warteschlange. | Case {case_id} is not in the queue. | |
| Abbrechen, aber weder wartend noch laufend | `msg.run.not_queued_or_running` | `case_id` | Der Fall {case_id} wartet nicht und läuft nicht. | Case {case_id} is neither queued nor running. | |
| Entfernen eines laufenden Falls | `msg.run.running_cancel_instead` | `case_id` | Der Fall {case_id} läuft. Abbrechen statt aus der Warteschlange nehmen. | Case {case_id} is running. Cancel it instead of removing it from the queue. | |
| Grund im Status: entfernt | `msg.run.removed_from_queue` | – | Aus der Warteschlange genommen. | Removed from the queue. | |
| Grund im Status: abgebrochen | `msg.run.cancelled_by_hand` | – | Von Hand abgebrochen. | Cancelled by hand. | |
| Laufprozess beendet ohne Abschluss (z. B. Neustart des Rechners) | `msg.run.process_ended_unfinished` | `log_file` | Der Laufprozess endete ohne Abschluss. Einzelheiten stehen in {log_file}. | The run process ended without finishing. See {log_file} for details. | |
| PALM bricht ab, Stelle im Quelltext bekannt | `msg.run.palm_aborted_at` | `source_location` | PALM hat abgebrochen ({source_location}). Einzelheiten stehen in palmrun.log. | PALM aborted ({source_location}). See palmrun.log for details. | |
| PALM bricht ab, Stelle unbekannt | `msg.run.palm_aborted` | – | PALM hat abgebrochen. Einzelheiten stehen in palmrun.log. | PALM aborted. See palmrun.log for details. | |
| pmeteo oder Strahlung fehlgeschlagen | `msg.run.pmeteo_failed` | – | pmeteo oder das Einfügen der gemessenen Strahlung ist fehlgeschlagen. Einzelheiten stehen in pmeteo.log. | pmeteo or inserting the measured radiation failed. See pmeteo.log for details. | |
| „Batch starten“ bei einem Batch ohne geplante Fälle | `msg.batch.nothing_planned` | `batch_id` | Der Batch {batch_id} hat keine geplanten Fälle. Neue Batches werden beim Anlegen eingereiht. | Batch {batch_id} has no planned cases. New batches are queued when they are created. | |

`source_location` ist eine Stelle der Form `datei.f90:zeile` aus palmrun.log, kein lokaler Pfad.

## C. Geänderte Texte

| Schlüssel | Parameter | Deutsch heute | Deutsch neu | Englisch neu (Vorschlag) | OK? |
|---|---|---|---|---|---|
| `msg.batch.delete_while_running` | `batch_id` | Der Batch {batch_id} läuft noch. Zuerst mit dem Befehl im Skriptkopf abbrechen. | Der Batch {batch_id} rechnet noch. Zuerst den laufenden Fall abbrechen. | Batch {batch_id} is still computing. Cancel the running case first. | |

## D. Entfallende Codes

Nicht mehr erzeugt; bleiben im Katalog, solange ältere Protokolle sie enthalten können:
`msg.batch.already_running`, `msg.batch.already_started`, `msg.batch.status_active`, `msg.run.already_reserved`.

## E. Offene Frage: Sprache von Protokoll und Kommandozeile

Das Warteschlangenprotokoll `warteschlange/protokoll.log` und die Ausgaben der Kommandozeile (`klimacheck_web.warteschlange`,
Hinweis auf die geladene Umgebungsdatei) erscheinen nicht in der Oberfläche. In `status.json` stehen Codes mit Parametern,
kein Text. Offen ist, in welcher Sprache Protokoll und Kommandozeile schreiben: Deutsch, Englisch oder über das
Sprachmodul. Der [Sprachmodul-Plan](sprachmodul-plan.md) nennt für Schicht 5b „Englisch für neue und überarbeitete
Ausgaben“ und führt die Frage als entschieden (Commit b742150, 22.11.2026). Diese Entscheidung ist nicht bestätigt und
wird hier neu gestellt.

**Entschieden 01.12.2026: über das Sprachmodul.** Folgen für die Umsetzung:
- Das Protokoll wird `warteschlange/protokoll.jsonl`: je Zeile Zeit (UTC), Fall, Code und Parameter, dazu bei Befehlen
  der Befehl selbst als Parameter `command` (bleibt wörtlich, wird nicht übersetzt). Gelesen und angezeigt wird es in der
  gewählten Sprache: in der Oberfläche nach der Sprachwahl, auf der Kommandozeile nach `--sprache de|en`
  (Vorgabe Deutsch, Rückfall Deutsch).
- Die Kommandozeile gibt ihre Hinweise ebenfalls über das Modul aus.

Neue Schlüssel dafür:

| Anlass | Schlüssel | Parameter | Deutsch | Englisch (Vorschlag) | OK? |
|---|---|---|---|---|---|
| Protokoll: eingereiht | `log.queue.queued` | `case_id` | {case_id}: eingereiht | {case_id}: queued | |
| Protokoll: eingereiht im Batch | `log.queue.queued_batch` | `case_id`, `batch_id` | {case_id}: eingereiht (Batch {batch_id}) | {case_id}: queued (batch {batch_id}) | |
| Protokoll: gestartet | `log.queue.started` | `case_id`, `pid`, `cores`, `ram_gib` | {case_id}: gestartet, Prozess {pid}, {cores} Kerne, RAM geplant {ram_gib} GiB | {case_id}: started, process {pid}, {cores} cores, planned RAM {ram_gib} GiB | |
| Protokoll: Schritt mit Befehl | `log.queue.step` | `case_id`, `step`, `command` | {case_id}: {step}: {command} | {case_id}: {step}: {command} | |
| Schrittnamen (Wert von `step`) | `log.queue.step.build`, `.pmeteo_palm`, `.palm` | – | Fall bauen / pmeteo und PALM / PALM | Build case / pmeteo and PALM / PALM | |
| Protokoll: fertig | `log.queue.done` | `case_id` | {case_id}: fertig | {case_id}: finished | |
| Protokoll: fehlgeschlagen oder abgebrochen | `log.queue.ended` | `case_id`, `reason` | {case_id}: beendet – {reason} | {case_id}: ended – {reason} | |
| Protokoll: nach vorn | `log.queue.moved_up` | `case_id` | {case_id}: nach vorn gezogen | {case_id}: moved to the front | |
| Protokoll: Fehler im Abarbeiter | `log.queue.worker_error` | – (Einzelheiten nur im Serverprotokoll) | Fehler im Abarbeiter; Einzelheiten im Serverprotokoll | Error in the worker; details in the server log | |
| Kommandozeile: Umgebung geladen | `cli.env.loaded` | `file`, `names`, `queue_dir`, `doc` | Umgebung aus {file}; gesetzt: {names}. Warteschlange: {queue_dir} · Überblick: {doc} | Environment from {file}; set: {names}. Queue: {queue_dir} · Overview: {doc} | |
| Kommandozeile: keine Umgebungsdatei | `cli.env.missing` | `file`, `queue_dir`, `doc` | Keine Umgebungsdatei ({file}); es gelten die Vorgaben. Warteschlange: {queue_dir} · Überblick: {doc} | No environment file ({file}); defaults apply. Queue: {queue_dir} · Overview: {doc} | |

`reason` ist der Text eines Codes aus B oder A in derselben Sprache. Lokale Pfade (`file`, `queue_dir`) erscheinen nur
auf der Kommandozeile des Rechners selbst, nicht in der Oberfläche.

## F. Noch nicht durchgesehene englische Texte aus dem Kronen-Fix (01.12.2026)

Beim Umbau von „Baum entfernen“ und „PALM-Baum entfernen“ (Klick in die Krone trifft) sind diese englischen Texte ohne
Durchsicht in `en.json` gekommen:

| Schlüssel | Deutsch | Englisch (Vorschlag) | OK? |
|---|---|---|---|
| `ui.intervention.hint.entfernen` | Klick in die Krone entfernt diesen Baum; liegen Kronen übereinander, den mit dem nächsten Stamm. | Click inside the crown to remove this tree; where crowns overlap, the one with the nearest trunk. | |
| `ui.intervention.hint.p3dweg` | Klick in die Krone entfernt diesen PALM-Baum; liegen Kronen übereinander, den mit dem nächsten Stamm. | Click inside the crown to remove this PALM tree; where crowns overlap, the one with the nearest trunk. | |
| `ui.page.t_nachsten_baum_stufe_2_im` | Baum (Stufe 2) entfernen: in die Krone klicken. | Remove a tree (level 2): click inside the crown. | |
| `ui.page.t_nachsten_palm_baum_im_umkreis` | PALM-Baum entfernen: in die Krone klicken. | Remove a PALM tree: click inside the crown. | |

Offen dazu: `msg.scenario.no_tree_within` sagt weiter „innerhalb von {radius_m} m“, obwohl jetzt die Krone zählt.
Vorschlag: neuer Code `msg.scenario.no_tree_crown_hit` mit `tree_kind`: „Maßnahme {index}: Der Klick trifft keine Krone
eines {tree_kind}.“ – oder den Text belassen. Entscheidung offen.

## G. Werkzeugliste (Zweck der Kommandozeilenwerkzeuge), durchgesehen 01.12.2026

Die Werkzeugliste ([werkzeuge.md](../werkzeuge.md)) hat je Werkzeug einen englischen Zweck in
`web/klimacheck_web/i18n/werkzeuge/en.json`; `test_werkzeuge` verlangt ihn. Die Vorschläge stehen dort, bis sie
durchgesehen sind. Die Zeilen zu `scripts/ressourcen_starten.py` und `site/batches_kette.sh` entfallen mit den Skripten.

| Werkzeug | Deutsch (werkzeuge.md) | Englisch (Vorschlag) | OK? |
|---|---|---|---|
| `web/klimacheck_web/batch.py` (geändert) | Batch ohne Oberfläche anlegen (= Fälle einreihen), ältere Batches einreihen, Status, löschen | Create a batch from the command line (this queues its cases), queue older batches, show the status or delete a batch. | |
| `web/klimacheck_web/warteschlange.py` (neu) | Warteschlange der Simulationsläufe: ansehen, Protokoll lesen, einreihen, herausnehmen, abbrechen, vorziehen, ohne Webserver abarbeiten | Queue of simulation runs: list it, read the log, queue, remove, cancel or move up a case, process the queue without the web server. | |

## H. Oberfläche und Admin nach dem Umbau, H1–H3 durchgesehen 01.12.2026

Nachgelesen in `static/index.html` (Batchbereich, Laufliste „Meine Arbeit“), `static/pipeline.js` (Adminübersicht),
`server.py` (`meine_arbeit`). Diese Texte beschreiben noch Startskripte und Ressourcenscheduler oder sind nur deutsch.

### H1. Geänderte Texte

| Schlüssel | Deutsch alt | Deutsch neu | Englisch neu | OK? |
|---|---|---|---|---|
| `ui.batch.saved` | Batch {batch_id} mit {count} Simulationen angelegt. Über „Batch starten“ oder mit dem Startbefehl starten. | Batch {batch_id} mit {count} Simulationen angelegt und eingereiht. | Created batch {batch_id} with {count} simulations and added them to the queue. | |
| `ui.batch.started` | Batch {batch_id} gestartet. | Batch {batch_id} eingereiht. | Batch {batch_id} added to the queue. | |
| `ui.page.bdstart` | Batch starten | Älteren Batch einreihen | Queue older batch | |
| `ui.page.bdstart_title` | Fälle im Hintergrund zum Ressourcenscheduler geben; … | Nur für Batches, die vor der Warteschlange angelegt und nie gestartet wurden. Neue Batches werden beim Anlegen eingereiht. | Only for batches that were created before the queue existed and never started. New batches are queued when they are created. | |
| `ui.page.rechnen_title` | Genau das ausgewählte Rezept bauen und beim Ressourcenscheduler anmelden. | Genau das ausgewählte Rezept bauen und in die Warteschlange einreihen. | Build exactly the selected recipe and add it to the queue. | |
| `ui.runs.state.wartet` | wartet auf Kerne / Arbeitsspeicher | wartet in der Warteschlange | Waiting in the queue | |
| `ui.pipeline.status.wartet` | Wartet auf Ressourcen | Wartet in der Warteschlange | Waiting in the queue | |
| `ui.pipeline.status.geplant` | Batch noch nicht gestartet | Nicht eingereiht (älterer Batch) | Not queued (older batch) | |
| `ui.js.startbefehl_kopiert` | Startbefehl kopiert. | Befehl kopiert. | Command copied. | |

Grund für „wartet in der Warteschlange“: Ein Fall wartet jetzt auch, weil ein früherer Eintrag noch nicht zugelassen
ist. Der konkrete Grund steht wie bisher darunter (Codes aus A).

Der Kasten unter dem Batch (`bdbefehl`) zeigt statt Startbefehl und `tail -f` die beiden Befehle
`… warteschlange liste` und `… warteschlange protokoll`; Befehle bleiben unübersetzt.

### H2. Nur deutsch, neu als Schlüssel: Stand in „Meine Arbeit“

`server.py` (`meine_arbeit`) liefert den Stand bisher als deutschen Text; die Oberfläche zeigt ihn unverändert. Neu
liefert der Server einen Code `stand`, die Oberfläche setzt den Text ein.

| Schlüssel | Deutsch (wie bisher) | Englisch (Vorschlag) | OK? |
|---|---|---|---|
| `ui.my_work.stand.fertig` | Fertig | Complete | |
| `ui.my_work.stand.teilausgabe` | Teilausgabe vorhanden | Partial output available | |
| `ui.my_work.stand.abgebrochen` | Abgebrochen | Aborted | |
| `ui.my_work.stand.eingereiht` | In der Warteschlange (neu) | In the queue | |
| `ui.my_work.stand.im_batch` | Im Batch vorgesehen (älterer Batch) | Planned in an older batch | |
| `ui.my_work.stand.gebaut` | Modell gebaut | Model built | |
| `ui.my_work.stand.rezept` | Rezept gespeichert | Recipe saved | |
| `ui.my_work.stand.ohne_eingaben` | Fall ohne Eingaben | Case without inputs | |

### H3. Entfallen

| Schlüssel | Grund |
|---|---|
| `ui.pipeline.status.batch_offen` | Zustand wird nicht mehr erzeugt |
| `ui.page.t_startskript_ansehen` | kein Startskript mehr; Abschnitt „Startskript ansehen“ fällt weg |

### H4. Offene Fragen

Entschieden 01.12.2026:

1. `ui.pipeline.paused` und `ui.pipeline.batch_paused` bleiben. Pausieren kommt als Funktion der Warteschlange
   (bisher: Batchskript per Signal angehalten).
2. Englische Fassung der Admin-Doku: `docs/laufverwaltung.en.md`, zur Durchsicht.
3. Ausgaben der Projektwerkzeuge gehören dazu: eigener [Prüfbogen 10](sprachmodul-2j-projektwerkzeuge.md).

### H5. Beim Einbau gefunden: weitere veraltete Texte (eingebaut 01.12.2026; Englisch maschinell, Durchsicht offen)

| Schlüssel | Deutsch alt | Deutsch neu | Englisch neu | OK? |
|---|---|---|---|---|
| `ui.page.t_szenarien_ankreuzen_und_mit_den` | … „Batch anlegen“ friert Szenarien und Wetter ein und schreibt ein Startskript mit allen Befehlen im Klartext; es läuft auch ohne Web-Oberfläche weiter. Jeder Schritt steht mit Zeit und Befehl im Batch-Protokoll. | … „Batch anlegen“ friert Szenarien und Wetter ein und reiht die Fälle in die Warteschlange ein; der Webserver rechnet sie der Reihe nach. Jeder Schritt steht mit Zeit und Befehl im Protokoll der Warteschlange. | … “Create batch” freezes scenarios and weather and adds the cases to the queue; the web server runs them in order. Every step is recorded with time and command in the queue log. | |
| `ui.page.batchanlegen_title` | Fälle reservieren, Szenarien einfrieren, Startskript und Protokoll anlegen (noch nicht starten) | Fälle reservieren, Szenarien einfrieren und in die Warteschlange einreihen | Reserve cases, freeze scenarios and add them to the queue | |
| `ui.page.t_von_hand_starten_oder_auf` | Von Hand starten oder auf einem anderen Terminal verfolgen: | Warteschlange auf einem Terminal ansehen: | View the queue in a terminal: | |
| `ui.page.t_batch_protokoll_letzte_zeilen_utc` | Batch-Protokoll (letzte Zeilen, UTC): | Protokoll der Fälle dieses Batches (letzte Zeilen, UTC): | Log of this batch’s cases (last lines, UTC): | |
| `ui.page.logdatei_title` | palmrun.log: PALM; pmeteo.log: dynamischer Treiber; fall_bauen.log: Eingaben; starten.log: Startskript | palmrun.log: PALM; pmeteo.log: dynamischer Treiber; fall_bauen.log: Eingaben; lauf.log: Laufprozess der Warteschlange; starten.log: Startskript älterer Läufe | palmrun.log: PALM; pmeteo.log: dynamic driver; fall_bauen.log: inputs; lauf.log: queue run process; starten.log: start script of older runs | |

Zur letzten Zeile: Die Abbruchmeldung `msg.run.process_ended_unfinished` verweist auf `lauf.log`, die Logauswahl bot
diese Datei bisher nicht an. Sie kommt in die Auswahl.

### H6. Dialog „Meine Arbeit“ (eingebaut 01.12.2026; Englisch maschinell, Durchsicht offen)

Bisher feste deutsche Texte in `index.html`. Überschrift und „Als eigenes Projekt kopieren“ nutzen die vorhandenen
Schlüssel `ui.header.my_work`-Text bzw. `ui.page.referenzarbeit`.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.my_work.title` | Meine Arbeit | My work | |
| `ui.my_work.loading` | Übersicht wird geladen … | Loading overview … | |
| `ui.my_work.no_workspace` | Für diesen Zugang ist noch kein Arbeitsbereich verfügbar. | No workspace is available for this access yet. | |
| `ui.my_work.create_workspace` | Arbeitsraum anlegen | Create workspace | |
| `ui.my_work.reference_site` | Referenzstandort | Reference site | |
| `ui.my_work.new_project_title` | Titel des neuen Projekts | Title of the new project | |
| `ui.my_work.workspace_title` | Titel des Arbeitsraums | Title of the workspace | |
| `ui.my_work.scenarios` | Szenarien | Scenarios | |
| `ui.my_work.no_scenarios` | Noch keine eigenen Szenarien. | No scenarios of your own yet. | |
| `ui.my_work.recipes_and_runs` | Rezepte und Läufe | Recipes and runs | |
| `ui.my_work.results_zip` | Ergebnisse als ZIP | Results as ZIP | |
| `ui.my_work.no_runs` | Noch keine eigenen Läufe. | No runs of your own yet. | |
| `ui.my_work.unavailable` | Die Arbeitsübersicht ist auf diesem Webserver noch nicht verfügbar. | The work overview is not yet available on this web server. | |

### H7. Laufliste: Abbrechen und Fortschritt (eingebaut 01.12.2026; Englisch maschinell, Durchsicht offen)

Knopf „Abbrechen“ für wartende und laufende Läufe (`POST /api/lauf/abbrechen`, Recht `rechnen`, nur eigene Läufe
oder Admin). Der Fortschrittstext der Laufliste war fest deutsch.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.runs.cancel` | Abbrechen | Cancel | |
| `ui.runs.cancel_help` | Wartenden Lauf aus der Warteschlange nehmen oder laufenden Lauf beenden | Remove a queued run from the queue or stop a running run | |
| `ui.runs.cancel_confirm` | {run} abbrechen? Ein laufender PALM-Lauf wird beendet; bereits geschriebene Ausgaben bleiben erhalten. | Cancel {run}? A running PALM run is stopped; output written so far is kept. | |
| `ui.runs.cancelled` | {run} abgebrochen. | {run} cancelled. | |
| `ui.runs.progress` | läuft · {phase} {percent} % · {time} | Running · {phase} {percent} % · {time} | |
| `ui.runs.phase_spinup` | Vorlauf | Spin-up | |
| `ui.runs.phase_les` | LES | LES | |
| `ui.runs.remaining_min` | · noch ca. {minutes} min | · about {minutes} min left | |
| `ui.runs.remaining_h` | · noch ca. {hours} h | · about {hours} h left | |
| `ui.runs.in_progress` | Laufend: {runs}. Weitere Simulationen starten der Reihe nach aus der Warteschlange, sobald Kerne und Arbeitsspeicher reichen. | Running: {runs}. Further simulations start from the queue in order once enough CPU cores and memory are free. | |
