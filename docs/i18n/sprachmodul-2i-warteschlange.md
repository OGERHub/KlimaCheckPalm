# Sprachmodul, Meldungen: Warteschlange der Läufe (Prüfbogen 9)

Stand 01.12.2026, zur Durchsicht. Form nach [Prüfbogen 7](sprachmodul-2g-lauf-batch.md). Anlass: Die Laufverwaltung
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

| Schlüssel | Deutsch heute | Deutsch neu | Englisch neu (Vorschlag) | OK? |
|---|---|---|---|---|
| `msg.batch.delete_while_running` | Der Batch {batch_id} läuft noch. Zuerst mit dem Befehl im Skriptkopf abbrechen. | Der Batch {batch_id} rechnet noch. Zuerst den laufenden Fall abbrechen. | Batch {batch_id} is still computing. Cancel the running case first. | |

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
