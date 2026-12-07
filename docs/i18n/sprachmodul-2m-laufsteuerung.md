# Prüfbogen 13: Pausieren, Sicherungspunkte und Fortsetzen von Läufen

Festlegungen des Projektleiters vom 06.12.2026: Ein laufender Lauf lässt sich schlafen legen; Kerne und Arbeitsspeicher
bleiben reserviert (Pausieren). LES-Läufe rechnen in Teilen mit Sicherungspunkten (PALM-Restart, Vorgabe alle 60 min
Wandzeit); „Anhalten und sichern“ beendet einen Lauf nach einer Sicherung und gibt Kerne und Arbeitsspeicher frei;
„Ab Sicherung weiterrechnen“ reiht ihn wieder ein, auch nach Abbruch oder Absturz. Code: `warteschlange.py`,
`palmteile.py`, `speicher.py`, `server.py`, `static/index.html`. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.runs.suspend` | Pausieren | Pause | |
| `ui.runs.resume` | Fortsetzen | Resume | |
| `ui.runs.suspend_help` | Lauf schlafen legen: rechnet nicht weiter, Arbeitsspeicher und Reservierung bleiben belegt | Put the run to sleep: it stops computing, memory and the reservation stay allocated | |
| `ui.runs.resume_help` | Angehaltenen Lauf weiterrechnen lassen | Let the paused run continue | |
| `ui.runs.suspended_since` | angehalten seit {time} | paused since {time} | |
| `ui.runs.suspended` | {run} angehalten; Arbeitsspeicher bleibt belegt. | {run} paused; memory stays allocated. | |
| `ui.runs.resumed` | {run} rechnet weiter. | {run} continues. | |
| `log.queue.suspended` | {case_id}: Lauf angehalten (Kerne und Arbeitsspeicher bleiben reserviert) | {case_id}: run paused (cores and memory stay reserved) | |
| `log.queue.continued` | {case_id}: angehaltener Lauf fortgesetzt | {case_id}: paused run resumed | |
| `msg.run.not_running` | Fall {case_id} läuft nicht | Case {case_id} is not running | |
| `ui.runs.state.gesichert` | gesichert | saved | |
| `ui.runs.save_requested` | Sicherung angefordert | save requested | |
| `ui.runs.saved_at` | letzte Sicherung: {done} von {total} LES-Minuten | last save point: {done} of {total} LES minutes | |
| `ui.runs.save` | Anhalten und sichern | Stop and save | |
| `ui.runs.save_help` | Lauf nach einer Sicherung beenden: Kerne und Arbeitsspeicher werden frei, später ab der Sicherung weiterrechnen | End the run after a save point: cores and memory are released; continue from the save point later | |
| `ui.runs.continue` | Ab Sicherung weiterrechnen | Continue from save point | |
| `ui.runs.continue_help` | Ab der letzten Sicherung weiterrechnen; der Lauf kommt wieder in die Warteschlange | Continue from the last save point; the run is queued again | |
| `ui.runs.save_confirm` | {run} sichern und beenden? PALM schreibt Restart-Daten und endet; Kerne und Arbeitsspeicher werden frei. Weiterrechnen später über „Ab Sicherung weiterrechnen“. | Save and end {run}? PALM writes restart data and stops; cores and memory are released. Continue later with “Continue from save point”. | |
| `ui.runs.save_started` | {run}: Sicherung angefordert; der Lauf endet, sobald sie geschrieben ist. | {run}: save requested; the run ends as soon as the restart data are written. | |
| `ui.runs.continue_queued` | {run} rechnet ab der Sicherung weiter (Warteschlange). | {run} continues from the save point (queue). | |
| `msg.run.saved` | Gesichert; Fortsetzung ab der Sicherung möglich | Saved; can be continued from the save point | |
| `msg.run.no_restart_data` | Fall {case_id}: keine Sicherung zum Fortsetzen | Case {case_id}: no save point to continue from | |
| `msg.run.save_les_only` | Sichern ist nur für LES-Läufe möglich | Saving is only possible for LES runs | |
| `log.queue.saved` | {case_id}: gesichert bei Modellzeit {model_time_s} s; Kerne und Arbeitsspeicher frei | {case_id}: saved at model time {model_time_s} s; cores and memory released | |
| `log.queue.save_requested` | {case_id}: Sichern und Beenden angefordert | {case_id}: save and stop requested | |
| `log.queue.queued_resume` | {case_id}: eingereiht, Fortsetzung ab Sicherung bei Modellzeit {model_time_s} s | {case_id}: queued, continuing from the save point at model time {model_time_s} s | |
| `log.queue.step.palm_resume` | PALM ab Sicherung | PALM from save point | |
| `log.palm_parts.part_start` | === KlimaCheck: PALM-Teil {part}, Sicherung alle {minutes} min: {command} | === KlimaCheck: PALM part {part}, save point every {minutes} min: {command} | |
| `log.palm_parts.saved` | === KlimaCheck: Teil {part} gesichert bei Modellzeit {model_time} s von {end_time} s ({file}) | === KlimaCheck: part {part} saved at model time {model_time} s of {end_time} s ({file}) | |
| `log.palm_parts.restart_missing` | === KlimaCheck: Teil {part} beendet, aber keine neuen Restart-Daten; Lauf abgebrochen | === KlimaCheck: part {part} ended without new restart data; run aborted | |
| `log.palm_parts.no_restart_data` | === KlimaCheck: keine Restart-Daten zum Fortsetzen | === KlimaCheck: no restart data to continue from | |
| `cli.palm_parts.description` | PALM-LES in Teilen mit Sicherungspunkten rechnen (docs/laufverwaltung.md) | Run a PALM LES in parts with save points (docs/laufverwaltung.md) | |
| `cli.palm_parts.case` | Fallname | Case name | |
| `cli.palm_parts.job` | Jobordner des Falls | Job folder of the case | |
| `cli.palm_parts.palm_work` | PALM-Arbeitsordner (palmrun wird dort gestartet) | PALM working folder (palmrun is started there) | |
| `cli.palm_parts.palmrun` | palmrun mit Pfad | palmrun with path | |
| `cli.palm_parts.options` | palmrun-Optionen des Falls; -a wird je Teil gesetzt | palmrun options of the case; -a is set per part | |
| `cli.palm_parts.resume` | ab der letzten Sicherung fortsetzen | continue from the last save point | |
| `cli.palm_parts.minutes` | Abstand der Sicherungspunkte in Minuten (Vorgabe KC_SICHERUNG_MIN oder 60) | Interval between save points in minutes (default KC_SICHERUNG_MIN or 60) | |
| `msg.run.save_not_possible` | Lauf wurde ohne Sicherungspunkte gestartet; Sichern nicht möglich | Run was started without save points; it cannot be saved | |

## Nachtrag 06.12.2026: Ausgabeumfang (ADR 0006)

Fallrezept-Parameter `output_level` im PALM-Expertenmodus (Stufen minimal, standard, all). Code: `core/klimacheck_core/palm_parameter.py`, `palm_ausgabe.py`. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.palm.parameter.output_level` | Ausgabeumfang | Output scope | |
| `ui.palm.parameter_help.output_level` | Welche PALM-Größen gespeichert werden. minimal: Oberflächen, 2-m- und 10-m-Werte, Strahlungstemperatur und Schatten (Oberflächenmodus und RANS). standard: Stadtklima mit Strömung in 3D, voller Vegetation, Hitze und Mensch, Boden und allen Boden-, Dach- und Wandflächen (LES). all: alles, was PALM in diesem Fall ausgeben kann (LES, deutlich mehr Speicher). | Which PALM quantities are stored. minimal: surfaces, 2 m and 10 m values, radiant temperature and shade (surface mode and RANS). standard: urban climate with 3D flow, full vegetation, heat and people, soil, and all ground, roof and wall surfaces (LES). all: everything PALM can output for this case (LES, considerably more storage). | |

## Nachtrag 06.12.2026: Ausgabeintervall 1 h (ADR 0006)

Vorgabe des Ausgabeintervalls 1 h statt 30 min; Texte nennen das Ausgabeintervall statt fester 30 min. Umbenannt: `quantity_raw.mean_30min` → `quantity_raw.mean_output_interval`, `ui.page.t_30_minuten_mittel_ruhiger_oder` → `ui.page.t_zeitmittel_ruhiger_oder`. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `field.results.averages_enabled.short` | Zeitmittel über das Ausgabeintervall statt Momentanwerte zeigen. | Show means over the output interval in place of instantaneous values. | |
| `msg.results.comparison_instantaneous` | Vergleich {case_id} ohne Zeitmittel: dort Momentanwerte. | Case {case_id} has no time averages. The comparison uses its instantaneous values. | |
| `ui.page.efall_title` | Simulationen mit Ausgabe. Während eines Laufs zeigt die Vorschau den letzten vollständigen Ausgabestand (je Ausgabeintervall, Vorgabe 1 h Modellzeit); die vollständige Ausgabe mit Maske gibt es erst am Ende. | Simulations with output. During a run the preview shows the last complete output state (per output interval, default 1 h model time); the complete output with mask is available only at the end. | |
| `ui.results.first_les_output` | Läuft – Karten ab der ersten Ausgabe der LES (je Ausgabeintervall, Vorgabe 1 h Modellzeit), im Vorlauf noch keine. | Running. Maps are available from the first LES output (per output interval, default 1 h of model time). Maps are unavailable during spin-up. | |
| `quantity_raw.mean_output_interval` | Mittel über das Ausgabeintervall | mean over the output interval | |
| `ui.page.t_zeitmittel_ruhiger_oder` | Zeitmittel über das Ausgabeintervall (ruhiger) oder Momentanwert | Mean over the output interval (less variable) or instantaneous value | |
| `quantity.bio_mrt_av.explanation` | Wie stark Sonne und warme Wände und Böden einen Menschen aufheizen, als Temperatur ausgedrückt. In der Sonne oft 20–30 °C über der Luft, im Schatten nahe der Luft. Zeitmittel über das Ausgabeintervall, ruhiger als der Momentanwert. | How strongly sunlight and warm walls and ground heat a person, expressed as a temperature. In sunlight it is often 20–30 °C above air temperature. In shade it is close to air temperature. A mean over the output interval varies less than an instantaneous value. | |
| `quantity.bio_utci_av.explanation` | Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress. Zeitmittel über das Ausgabeintervall, ruhiger als der Momentanwert. Von PALM berechnet (Wind etwas anders gebildet als bei KlimaCheck). | Heat stress in people from air, sunlight, warm surfaces, wind and humidity combined, expressed as a temperature. Heat stress begins at 26 °C. A mean over the output interval varies less than an instantaneous value. Calculated by PALM, which derives wind speed slightly differently from KlimaCheck. | |
| `quantity.utci_av.explanation` | Wie belastend die Hitze für Menschen ist: Luft, Sonne, warme Flächen, Wind und Feuchte zusammen, als Temperatur ausgedrückt. Ab 26 °C beginnt Hitzestress. Zeitmittel über das Ausgabeintervall, ruhiger als der Momentanwert. | Heat stress in people from air, sunlight, warm surfaces, wind and humidity combined, expressed as a temperature. Heat stress begins at 26 °C. A mean over the output interval varies less than an instantaneous value. | |

## Nachtrag 07.12.2026: Standardfälle (ADR 0006)

PALM-Parameter `standard_case` (`school_lab`, `urban_adaptation`, `forest_stand`, `expert`) mit Prüfung im Fallrezept und im Fallbau. Code: `core/klimacheck_core/standardfaelle.py`, `validation/palm/les_tag/fall_bauen.py`. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `msg.case_recipe.standard_case_invalid` | Standardfall {standard_case} gibt es nicht oder passt nicht zur Rechenart {mode}. | Standard case {standard_case} does not exist or does not match the simulation mode {mode}. | |
| `msg.case_recipe.standard_case_requires` | Standardfall {standard_case} verlangt den PALM-Parameter {parameter}. | Standard case {standard_case} requires the PALM parameter {parameter}. | |
| `msg.case_build.standard_case_requires_canopy` | Standardfall {standard_case} braucht Bäume mit Kronen; der statische Treiber enthält keine. | Standard case {standard_case} needs trees with crowns; the static driver contains none. | |

## Nachtrag 07.12.2026: Standardfall im Fallformular

Auswahl „Standardfall“ unter Rechenart (`static/fallformular.js`); Schülerlabor und Klimaanpassung Stadt auch im Unterricht, Wald und Experte nur in der Forschung. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.case_form.standard_case` | Standardfall | Standard case | |
| `ui.case_form.standard_case.none` | Kein Standardfall (Einstellungen selbst wählen) | No standard case (choose settings yourself) | |
| `ui.case_form.standard_case.help` | Ein Standardfall stellt Rechenart, Ausgabeumfang und Ausgabeintervall passend zur Fragestellung ein. Eigene Werte im PALM-Expertenmodus gehen vor. Nach dem Bau stehen alle Vorgaben im Fallrezept. | A standard case sets the simulation mode, output scope and output interval to suit the question. Your own values in PALM expert mode take precedence. After the build, all defaults are recorded in the case recipe. | |
| `ui.case_form.standard_case.school_lab.title` | Schülerlabor | School lab | |
| `ui.case_form.standard_case.school_lab.text` | Oberflächenrechnung: Oberflächentemperaturen, Strahlung und gefühlte Hitze im Tagesgang. Kleine Ausgabe (minimal), stündlich. | Surface calculation: surface temperatures, radiation and perceived heat over the day. Small output (minimal), hourly. | |
| `ui.case_form.standard_case.urban_adaptation.title` | Klimaanpassung Stadt | Urban climate adaptation | |
| `ui.case_form.standard_case.urban_adaptation.text` | LES mit voller Physik: Strömung, Strahlung, Gebäude, Boden und Bäume. Speichert die Stadtklima-Auswahl (standard), stündlich. Für Schulhöfe und Straßenräume. | LES with full physics: airflow, radiation, buildings, soil and trees. Stores the urban climate selection (standard), hourly. For schoolyards and street spaces. | |
| `ui.case_form.standard_case.forest_stand.title` | Bestandsklima Wald | Forest stand climate | |
| `ui.case_form.standard_case.forest_stand.text` | LES mit voller Physik für Waldbestände; speichert die Auswahl standard, stündlich. Verlangt Bäume mit Kronen und die gemessene Bodenfeuchte als acht Schichtwerte im PALM-Expertenmodus. PALM rechnet die Transpiration der Kronen mit fester Bodenfeuchte. | LES with full physics for forest stands; stores the standard selection, hourly. Requires trees with crowns and the measured soil moisture as eight layer values in PALM expert mode. PALM computes crown transpiration with a fixed soil moisture. | |
| `ui.case_form.standard_case.expert.title` | Experte | Expert | |
| `ui.case_form.standard_case.expert.text` | Keine Vorgaben: alle Einstellungen im PALM-Expertenmodus. | No defaults: all settings in PALM expert mode. | |

## Nachtrag 07.12.2026: Einzelbericht und Standardfall

Grenzen im Einzelbericht (`report_data.py`, `run_report.py`) und Beschriftung des Parameters `standard_case`. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `report.limitation.pcm_transpiration_fixed_soil_moisture` | PALM rechnet die Transpiration der Baumkronen mit fester Bodenfeuchte (0,4 m³/m³); die Bodenfeuchte des Landoberflächenmodells wirkt nur auf Boden, Kraut und Streu, nicht auf die Kronen. | PALM computes crown transpiration with a fixed soil moisture (0.4 m³/m³); the soil moisture of the land surface model affects only soil, herbs and litter, not the crowns. | |
| `report.limitation.plant_canopy_outputs_omitted` | Der Fall enthält keine Baumkronen; die Ausgaben des Pflanzenmodells (pcm_*) fehlen. | The case contains no tree crowns; the plant canopy model outputs (pcm_*) are missing. | |
| `ui.palm.parameter.standard_case` | Standardfall | Standard case | |

## Nachtrag 07.12.2026: Installationsstand PALM-meteo

Meldung beim Serverstart (Kommandozeile, Protokoll) und in der Admin-Pipeline, wenn ein Patch aus `install/patches` in PALM-meteo nicht angewendet ist (`installationsstand.py`). Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `msg.install.pmeteo_patch_missing` | Der KlimaCheck-Patch {patch} ist in PALM-meteo nicht angewendet; Läufe können abbrechen oder abweichen. Nachholen mit: bash install/03_palm_meteo.sh | The KlimaCheck patch {patch} is not applied to PALM-meteo; runs may fail or deviate. Apply it with: bash install/03_palm_meteo.sh | |

## Nachtrag 07.12.2026: Materialdatenbank als einzige Quelle

Meldung, wenn ein Eintrag der Materialdatenbank einen Wert nicht hat (`materialbestand.wert`, `quellwert`). Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `msg.case_build.material_value_missing` | Materialdatenbank: Der Eintrag {id} hat keinen Wert für {property}. | Materials database: entry {id} has no value for {property}. | |

## Nachtrag 07.12.2026: PALM-Expertenfreigabe je Zugang und eigene Passwortvergabe

Texte in der Zugangsverwaltung, bei eigener Passwortvergabe mit Doppeleingabe und bei fehlender Freigabe am Fall. Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.access_admin.palm_expert` | PALM-Expertenmodus | PALM expert mode | |
| `ui.access_admin.palm_expert_account` | PALM-Expertenmodus für {login} | PALM expert mode for {login} | |
| `ui.access_admin.help_palm_expert` | Die Freigabe gilt für einen aktiven Zugang mit Rechenrecht und frei einstellbarer Rechnung im Forschungsablauf. Gäste und Beobachter arbeiten lesend. | The grant applies to an active account with permission to run simulations and an editable computation profile in the research workflow. Guests and observers have read-only access. | |
| `msg.case_recipe.expert_access_required` | Für diesen PALM-Fall muss der Expertenmodus am Zugang freigegeben sein. | This PALM case requires expert mode to be enabled for your account. | |
| `ui.access_admin.new_password_hint` | Das bisherige Passwort gilt nach dem Speichern nicht mehr | Saving invalidates the previous password | |
| `ui.access_admin.own_password` | Eigenes Passwort (optional) | Custom password (optional) | |
| `ui.access_admin.password_optional_hint` | Beide Felder leer lassen für ein Zufallspasswort | Leave both fields blank to generate a random password | |
| `ui.access_admin.repeat_password` | Passwort wiederholen | Repeat password | |
| `ui.access_admin.password_mismatch` | Die beiden Passwörter stimmen nicht überein. | The two passwords do not match. | |
| `ui.access_admin.set_password` | Passwort setzen | Set password | |
| `msg.access.password_characters` | Verwende A–Z, a–z, 0–9 und {special_chars}. Das Passwort braucht mindestens ein Zeichen aus jeder Gruppe. | Use A–Z, a–z, 0–9 and {special_chars}. Include at least one character from each group. | |

## Nachtrag 07.12.2026: Volle Rechendomain behalten

Schalter `keep_full_domain` (`palm_parameter.FELDER`) für Forschungsfälle: Die Ausgabe wird nicht zugeschnitten (`zuschnitt.py`). Englisch maschinell übersetzt.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.palm.parameter.keep_full_domain` | Volle Rechendomain behalten (Forschungsfall) | Keep the full computational domain (research case) | |
| `ui.palm.parameter_help.keep_full_domain` | Schaltet den Zuschnitt der Ausgabe ab: 3D-, xy- und Maskenausgaben behalten die volle Rechendomain und die volle Höhe statt Auswertekern mit Rahmen bis zum Dreifachen des höchsten Gebäudes. Komprimiert wird weiter. Nur für Forschungsfragen, die Puffer, Ränder oder die Luft oberhalb auswerten; die Ausgabe wird deutlich größer. | Turns off the trimming of the output: 3D, xy and mask outputs keep the full computational domain and full height instead of the analysis core with a frame up to three times the tallest building. The output is still compressed. Only for research questions that evaluate buffers, boundaries or the air above; the output becomes considerably larger. | |
