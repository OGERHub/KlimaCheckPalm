# Admin help

<!-- source-sha256: 80912031cfcd0adda4bb3122ef445726a9ff8aa894409fcffa48246c5be84b46 -->

## Everyday admin recipes

Use paths on the same instance where you signed in. Replace placeholders such as
`PROJECT` and `CASE_ID` in the API examples. The JSON examples are the request
bodies for the indicated endpoints.

### Create a project and set its lead and members

1. Under **Admin → Users**, choose a login and role, tick **Guest (read-only)** if needed
   and select **Create account**. Enter a chosen password in both fields. Leaving both
   fields empty generates an initial password shown once.
2. Under **Admin → Projects**, select **+ New project …**, choose title, ID, site and
   **Project lead**, then select **Create**. Click a row to open an existing project.
3. Under **Members**, add further accounts with **+ Member …**. The role decides what a member may do: it creates its
   own variants, changes and computes them and also computes the baseline, but does not change it. It sees the
   baseline, its own variants, variants shared with the project and their finished runs. The creator and the project
   lead can share (switch **Share with the project** at the scenario). The project lead is in charge of the project:
   for variants and runs they have the same options as the admin, including the baseline (material editor in the
   baseline, permanent deletion of runs of their project with the exact case ID). At the Simple level each
   account has at most one waiting or running run. Import, upload, plans and batch stay with the project lead; the
   shipped role **Lehrkraft** (teacher, ID `lehrkraft`) may upload plans. Existing account files: first run `scripts/varianten_umstellen.py`
   without `--anwenden`; it shows the list and proposes shares so that no member loses a variant it sees today.
   `--anwenden` backs up the file and sets the shares. Under **Maximum heights** (collapsed) you set the highest height
   for trees and for buildings in the project, 30 m each without a value ([Guide](anleitung.md#hoehen)). **×** removes a member; the lead always stays a member.
4. Under **Share**, decide who may read the baseline and copy it into a project of their
   own: **nobody**, **all** (signed-in accounts except guests) or a **selection**. Shared
   accounts are not members. **Save** stores title, lead and sharing.
5. On the **Users** tab, **Member of** lists the user's projects. Choose the **Start
   project** there and select **Save user**. Use **View as** to check visibility. Check
   editing rights by signing in normally with the account.

<details>
<summary>API example</summary>

Read the revision with `GET /api/admin/zugaenge`. With `POST /api/admin/zugaenge` and the
revision from the latest response, set the lead and add a member.

```json
{
  "aktion": "projekt_setzen",
  "revision": "REVISION",
  "daten": {"projekt": "PROJECT", "titel": "TITLE", "projektleitung": "ACCOUNT", "geteilt_mit": []}
}
```

```json
{"aktion": "mitglied_hinzufuegen", "revision": "REVISION", "daten": {"projekt": "PROJECT", "login": "ACCOUNT2"}}
```

`geteilt_mit` is `"alle"` or a list of logins. A guest cannot lead a project.

</details>

### Edit a role and let individual users deviate

1. Open **Admin → Roles**. The table shows each role as “Title (ID)” with the
   number of its users and of those with deviations. Clicking a row opens
   **Edit role** below.
2. Create a new role with **+ New role …**: the dialog asks for template
   (Primary school, Participation, Pupils, Teacher, Research), title and ID. Or
   use **Copy** on the selected role. The ID stays fixed. A title already used by
   another role is rejected, also in different capitalisation or with extra
   spaces. **Remove** works only for a role without users.
3. In the editor, set display, learning path, selection, trees, simulation and
   permissions, then select **Save** below. The message underneath states for
   each changed field how many users of the role the change affects immediately;
   users who deviate in that field keep their value.
4. The table **Role fields and deviating users** lists the role value of each
   field and “deviates for N users”. **Show** lists these users with their value.
   **Apply role value** (per user or for all) states before **Confirm** which
   permissions are added or removed, and takes effect immediately. The table
   refers to the saved state of the role.
5. For an individual user, open **Admin → Users**. The column **Deviations
   (fields)** names the fields in which the user deviates from the role. Clicking
   the user opens the same editor; the role's fields are grey, deviating ones are
   marked with **Revert deviation**. **Save user** saves only the deviations; the
   role stays unchanged.
6. **Highest level** (Simple, Teaching or Research) and **Users can switch to lower levels** are under Display. Higher
   levels include the lower ones. LES is only available at Research; the server always checks the highest level,
   the selected one is only a view. The templates: Primary school, Participation and Students Simple, Teacher
   Teaching, Research Research.
7. **Release Research** in **Admin → Users** gives a single account the Research level with free computation
   settings. Unticking it removes only what the release set; other deviations of the account stay. If the role
   already has Research, the box is ticked and locked. The i button next to it explains the release. Existing results stay visible and queued runs keep running.
8. Only the admin grants **PALM expert mode** to a user, only in a role with expert mode and only with Research.
   If Research is taken back, expert mode goes with it. The user sees the PALM parameters collapsed; a warning
   appears the first time they are opened in a session.

<details>
<summary>API example</summary>

Save a role: `GET /api/admin/profile` returns the configuration and revision; send both, changed, to
`POST /api/admin/profile`. Set a user's deviations with `POST /api/admin/zugaenge` and
`zugang_aendern`; `profil` replaces all field deviations, `{}` reverts them.

```json
{
  "aktion": "zugang_aendern",
  "revision": "REVISION",
  "daten": {
    "login": "KONTO",
    "profil": {"darstellung": {"modus": "ausfuehrlich"}}
  }
}
```

</details>

### Create a learning path and assign it to a course

1. Open **Admin → Learning paths**. Select **Start from scratch** or copy a
   template as a new path. In the **Guided form**, choose the content language
   and enter a title and the first task. Select **Save path** to add it to the library.
2. Under **Admin → Roles → Learning path**, select the role, path and
   project. If a step compares results, choose a suitable baseline and intervention
   run. Check the pair validation and select **Save**.
3. Use **Assign to a person or group** to assign the saved profile to an existing
   account. Check that the account can open the project and both runs where
   applicable. Then open the learning path while signed in as that account.

<details>
<summary>API example</summary>

Get a template structure from `lernpfadvorlagen` with
`GET /api/admin/katalog`. Send an edited copy as `inhalt`, with a new `id`
and the profile revision, to `POST /api/admin/lernpfad`. Fetch
`GET /api/admin/profile` again. In the returned configuration, set
`id`, `projekt`, `basis` and `massnahme` in
`profile[PROFILE].darstellung.lernpfad`, then send the full configuration and
`revision` to `POST /api/admin/profile`. Use `null` for `basis` and
`massnahme` when no pair is needed. Optional keys are `aktionen`, `texte` (per step `auftrag` and `beleg` in `de` and
`en`; where missing, the original applies) and, for paths with optional steps, `ausprobieren` (`true` or `false`)
(`lernpfade.zuordnung_pruefen`). Use
`POST /api/admin/lernpfad/zugang` with `{"profil": PROFILE, "login": ACCOUNT}`
in the body to check access for the account; never put the login in the URL.

</details>

### Find a case and read its progress

1. Under **Admin → Simulations**, select **Refresh overview**. **Running now**
   shows case IDs, phases and the latest available progress. Queued cases
   appear below with their wait reason. To find completed cases, enable
   **Show completed cases and input artefacts**.
2. In the main interface, select the project and find the case in the site's
   simulation list. **Log** opens the run log when diagnostics are available.
   Use `fall_bauen.log` for input preparation and `palmrun.log` for PALM.

<details>
<summary>API example</summary>

`GET /api/admin/pipeline?sprache=en` returns the cross-project
overview with `faelle`. `GET /api/faelle?standort=PROJECT` lists the project's
visible runs. Track one run using `GET /api/lauf?fall=CASE_ID`. Check
`zustand` and `fortschritt.phase`. An `anteil` of `0.5` means 50% of the
current phase. `rest_h` is an estimate in hours once there is enough timing data.
If `fortschritt` is `null`, check the run status, current step or wait reason.

</details>

### Prepare, build and control a case

1. In the main interface, select a project and scenario. **Plan** opens the
   assistant for weather and simulation settings. Save the case recipe and
   record the case ID.
2. **Build inputs only** prepares the inputs for inspection. **Start with this
   recipe** builds the inputs and submits the case to the queue. Check the
   pipeline to see whether it is waiting or running.
3. Under **Admin → Simulations**, pause, resume or remove a queued case. For a
   running case, use **Pause** or **Resume** in the main simulation table. A
   paused run still occupies resources. For a supported LES run, use
   **Stop and save** to stop at a checkpoint and **Continue from save point**
   to resume later.

<details>
<summary>API example</summary>

`GET /api/fall/formular` returns `vorgaben` and
`veraenderbar`. To create a recipe, send `standort`, `szenario`, a
`rechnung` object and your chosen `antrieb` or `antrieb_reihe` to
`POST /api/fall/formular`. The response contains `fall` and `sha256`.
To build the inputs first, send this request to `POST /api/fall/ausfuehren`.

```json
{"fall": "CASE_ID", "sha256": "RECIPE_HASH", "starten": false}
```

Set `starten` to `true` to submit the case for execution. To queue a case
whose inputs have already been built, send `{"fall":"CASE_ID"}` to
`POST /api/lauf`. `POST /api/lauf/sichern` and
`POST /api/lauf/weiterrechnen` also take `fall`. If the case has saved restart
data, `POST /api/lauf` refuses a start from the beginning unless you send
`"sicherung_verwerfen": true`; this also applies to `override` under
`POST /api/admin/warteschlange`.

</details>

### Archive or delete a case

1. In the site's simulation list, check the completed case's full ID. Choose
   **Archive** to remove it from the active overview. In the **Archive** view,
   choose **Restore** to bring it back.
2. To remove the job directory, first back up the inputs, outputs and logs
   you need. Finish or cancel the case and clear it from the queue. Deleting
   the case removes the job directory and these files.

An **input artefact** in the pipeline has a case folder but no valid case
metadata, readable recipe or associated batch request. A valid recipe whose
case has yet to be built is **prepared**. These folders can appear in the
pipeline while absent from the regular run list. The deletion API requires the
metadata file of a built case. If the association is missing, check the
request, metadata and any result archive before deciding how to handle the
folder.

<details>
<summary>API example</summary>

`POST /api/fall/archiv` with
`{"fall":"CASE_ID","archiviert":true}` removes the case from the active
overview. Set `archiviert` to `false` to restore it. To delete the job
directory as an administrator, use
`DELETE /api/fall?fall=CASE_ID&bestaetigung=CASE_ID`. Both IDs must match.
The project lead may do the same for runs of their project, with the same
confirmation and the permission “Delete simulations” (`laeufe_loeschen`).
The server checks that the case was built, is in the jobs directory and is
neither running nor queued.

</details>

### Compare runs and analyse statistics

1. Under **Results → Compare simulations**, choose the baseline as **A** and
   the intervention run as **B**. Check weather, simulation mode, grid and
   model local time. Attributing a change to the intervention requires comparable
   simulation conditions.
2. The table shows each run's mean, **A − B** with percentiles, and for UTCI
   the area share exposed to strong heat stress. A positive temperature
   difference **A − B** means B is cooler. Save the findings with
   **Comparison report** or download the spatial fields with
   **Export for QGIS** for further analysis.
3. Across multiple runs, select the same quantity, model local time, time
   averaging and analysis area. Record each case ID, purpose, weather and
   random realisation where applicable. Compare the statistics per run and
   flag missing outputs.

<details>
<summary>API example</summary>

`GET /api/ergebnis/meta?fall=BASE_RUN` lists the available
quantities and output times. For a saved single-run report,
`GET /api/lauf/bericht?fall=BASE_RUN&datei=json` returns the statistics under
`kennzahlen.groessen`. For each quantity, `zeiten` contains model local times
and, where available, `mittel`, `median`, `p5` and `p95`. To generate a
paired report, send `{"fall":"BASE_RUN","vergleich":"SCENARIO_RUN"}` to
`POST /api/lauf/vergleichsbericht`. Retrieve it with
`GET /api/lauf/vergleichsbericht?fall=BASE_RUN&vergleich=SCENARIO_RUN&datei=json`.
The report pairs outputs by local time (at most 936 s apart) and shows both model
local times; outputs without a partner are listed below without metrics. If the
runs compute different days, the report names both days.

</details>

### Review visits and queue history

1. Open **Admin → Users → Last seen** and refresh. Under **Visit history**,
   filter by account or group and time range. The timestamps record when the
   page was opened or reloaded and the last browser contact.
2. To inspect a run, change to `web/` and run
   `../.venv/bin/python -m klimacheck_web.warteschlange protokoll CASE_ID -n 50`.
   The queue log records scheduling events. See the case logs for computation
   steps and errors.

<details>
<summary>API example</summary>

`GET /api/admin/praesenz` returns `kontakte` and `besuche`.
Filter by account and period in the client. To inspect the PALM log, use
`GET /api/lauf/log?fall=CASE_ID&datei=palmrun.log&zeilen=100`.

</details>

### Upload a test reference year and set period markers

1. Download the TRY tile with your own account from the DWD climate advisory module (ZIP). Under
   **Weather → Time series**, open **Upload series** and choose **DWD test reference year**; only administrators
   see this part.
2. Choose the ZIP or a single `.dat` (at most 50 MB, 100 MB unpacked), enter the retrieval date and tick the full
   series to build; the summer variants 2015 and 2045 are preselected. One tile per upload. The server keeps only
   TRY files and the handbook, files a new tile like `try_holen.py` and extends an existing one; a file whose
   checksum differs from the filed one is rejected and nothing changes. The server checks the existing files
   themselves, not only their entries in `eingaben.sha256`: if a file differs from its entry, it reports this and
   changes nothing; then check the stored tile. If a listed file is missing, it is restored when the upload has
   exactly its listed checksum, otherwise the upload is rejected. If a file without an entry is present and the
   upload has the same content, the entry is added. If a step fails, the files, `eingaben.sha256` and `HERKUNFT.md`
   are back to their previous content. An existing full series stays unchanged and
   is reported. The new series is then selected.
3. Open **Calendar**. Use **Add marker** above the months: name (1–40 characters), first and last day and a remark.
   All days must be usable in the calendar. A marker highlights its days; clicking it selects the first day. The ✕
   on a marker deletes it after confirmation. Markers are stored in `<name>_perioden.json` next to the series; the
   protocol stays unchanged ([Forcing, 4.10](../../palm/antrieb-wege.md#410-gesamtreihe-und-kalender)).

<details>
<summary>API example</summary>

`POST /api/admin/try/hochladen?datei=TRY.zip&abruf=2026-12-20&reihen=2015_somm,2045_somm` with the ZIP as body
returns `kachel`, `reihen_gebaut`, `reihen_vorhanden`, `dateien_wiederhergestellt`, `eintraege_nachgetragen` and `reihen`. `POST /api/admin/messreihe/periode` with
`{"id": …, "name": "Hitze", "von": "2015-07-08", "bis": "2015-07-10"}` adds a marker. In the terminal:
`$PY site/gemeinsam/scripts/reihe_bauen.py periode <protocol> --name Hitze --von 2015-07-08 --bis 2015-07-10`,
delete with `… periode <protocol> --entfernen Hitze`.

</details>

## API reference

For administrative requests, sign in at `/admin`. An API client can use the
sign-in endpoint and keep the returned session cookie for requests to the same
instance. Session status is also available before admin sign-in.
Cross-origin write requests are rejected.

In the signed-in browser, open `/api/admin/pipeline?sprache=en` and insert a case ID
from the pipeline into `/api/lauf?fall=CASE_ID`. `zustand` shows the run status.
`fortschritt.anteil` ranges from 0 to 1 and refers to the current computation phase.
`fortschritt: null` means a progress value is currently unavailable.
`sprache=de` selects German for the pipeline.

`GET` reads the current state. `POST` uses JSON with
`Content-Type: application/json` for form and configuration actions.
Image and TRY uploads take raw bytes. Where `revision` is required, send the value
from the preceding read response. On HTTP 409, read the current state again
before applying any changes. Where available, application messages include
`message.code`, `message.params` and `message.text`. For admin requests,
HTTP 401 indicates missing or invalid sign-in. HTTP 403 indicates that the
action or origin was denied.

### Administration endpoints

The **Input** column lists query parameters for `GET` and body fields for
`POST`. The request models in [`server.py`](../../../web/klimacheck_web/server.py)
define the field types and defaults.

| Method and path | Input | Purpose |
| --- | --- | --- |
| `GET /api/admin/session` | – | Check the current session |
| `POST /api/admin/anmelden` | `passwort` | Start an admin session |
| `POST /api/admin/abmelden` | – | Sign out of the admin session in the client |
| `GET /api/admin/zugaenge` | – | Read access model 3 accounts, projects, members and states |
| `POST /api/admin/zugaenge` | `aktion`, `daten`, `revision` | Manage accounts, project lead, members and sharing. See the actions below. |
| `POST /api/admin/ansicht` | `login` (`null` to stop) | Start or stop a read-only preview |
| `GET /api/admin/praesenz` | – | Read last contact and visit history |
| `GET /api/admin/profile` | – | Read profile configuration and revision |
| `POST /api/admin/profile` | `konfiguration`, `revision` | Save profile configuration |
| `GET /api/admin/katalog` | `sprache` (optional) | Read options and templates for the admin editor |
| `GET /api/admin/lernpfad` | `profil` | Read a profile's learning path assignment |
| `POST /api/admin/lernpfad` | `id`, `inhalt`, `revision` | Save a custom learning path |
| `GET /api/admin/lernpfad/paar` | `projekt`, `basis`, `massnahme` | Check a baseline and intervention run pair |
| `POST /api/admin/lernpfad/zugang` | `profil`, `login` in the body | Check learning path access using the account's existing grants |
| `POST /api/admin/lernpfad/bild` | Raw image bytes | Save an image for a learning path |
| `GET /api/admin/projektarchiv` | – | List sites and projects with their archive status |
| `POST /api/admin/projektarchiv` | `projekt`, `archiviert` | Archive or restore a project |
| `GET /api/admin/pipeline` | `sprache` (optional) | Read the pipeline and compute resources |
| `GET /api/admin/programmstand` | – | Program state of web server and queue compared with the files; hints `server_old`, `queue_old` ([run management](../../laufverwaltung.en.md#program-state-of-web-server-and-queue)) |
| `POST /api/admin/messreihe/zuordnen` | `id`, `standort`, `lage` (`breite`/`laenge` or `rechtswert`/`hochwert`/`epsg`), `messhoehen_m` (optional; without `wind` the case assumes 10 m and records this in `fall.json` and `HERKUNFT.md`), `angaben` | Add site, station location and measurement heights to an own measured series (required before a case uses it) |
| `POST /api/admin/try/hochladen` | Query `datei`, `abruf` (YYYY-MM-DD), `reihen` (comma-separated, e.g. `2015_somm,2045_somm`); body ZIP or `.dat` | File or extend the DWD test reference year of a tile and build full series |
| `POST /api/admin/messreihe/periode` | `id`, `name`, `von`, `bis`, `bemerkung` (optional) | Add a period marker to a full series |
| `POST /api/admin/messreihe/periode/entfernen` | `id`, `name` | Delete a period marker of a full series |
| `POST /api/admin/messreihe/tags` | `id`, `tags` (text with commas or a list; empty deletes) | Set, change or delete the tags of a measurement series; own file `<name>_tags.json`, protocol unchanged |
| `POST /api/admin/warteschlange` | `fall`, `aktion`, `sicherung_verwerfen` (optional) | Manage the queue on a single computer. See the actions below. |
| `GET /api/admin/neuigkeiten` | – | Read the draft, published announcement and revision |
| `POST /api/admin/neuigkeiten` | `entwurf`, `revision`, `aktion` | Save a draft (`entwurf`), publish (`veroeffentlichen`) or withdraw (`zurueckziehen`) |
| `POST /api/admin/beobachtungen` | `standort`, `dateiname`, `csv`, `quelle`, `lizenz`, `methode`, `erfasst_am`, `synthetisch` | Import an observation series with its provenance |

`POST /api/admin/warteschlange` accepts `pausieren`, `fortsetzen`, `vorn`,
`hinten`, `entfernen` and `override`. `override` allows a start without CPU and
RAM admission checks. `pausieren` and `fortsetzen` apply to queued cases.
To control an active case, use `POST /api/lauf/anhalten` with `fall` and `angehalten`.

### Actions for access model 3

For `POST /api/admin/zugaenge`, `daten` contains the fields for the selected action.

| Action | Required fields in `daten` | Additional fields in `daten` |
| --- | --- | --- |
| `zugang_anlegen` | `login`, `nutzervorlage` | `alias`, `gast`, `passwort` |
| `zugang_aendern` | `login` | `nutzervorlage` (role ID), `rechte` (deviations from the role, e.g. `{"palm_bearbeiten": true}`), `profil` (all field deviations, replaces the previous ones, e.g. `{"darstellung": {"modus": "ausfuehrlich"}}`; `{}` reverts all), `alias`, `aktiv`, `gast`, `startprojekt` (a project the account is a member of or that is shared with it) |
| `passwort_neu` | `login` | `passwort` |
| `zugang_entfernen` | `login` | – |
| `projekt_setzen` | `projekt` | `titel`, `projektleitung` (login or `null`), `geteilt_mit` (`"alle"` or a list of logins) |
| `mitglied_hinzufuegen` | `projekt`, `login` | – |
| `mitglied_entfernen` | `projekt`, `login` | – |

Changing a password ends the account's existing sessions. When `passwort` is
omitted on creation or reset, the response shows the generated random password
once in `startpasswort`. An account that leads projects can only be removed after the
lead has been transferred. The project lead is always a member and cannot be removed.

## Terminal commands

Start the configured systemd user service from the account that runs the web
service. Run the scripts from the repository of the intended instance.
`KC_UMGEBUNG` selects the environment file for the manual web launcher and the
queue. For the password tool, `KC_BENUTZER` selects the account file.

| Command | Purpose |
| --- | --- |
| `systemctl --user start klimacheck-web.service` | Start the configured web service |
| `bash web/starten.sh` | Start the web server manually in the foreground |
| `bash install/pruefen.sh` | Check the configured installation |
| `.venv/bin/python scripts/pipeline_ansehen.py --jobs <JOBS> --batches <BATCHES> --palm-arbeit <PALM_ARBEIT>` | Print the pipeline as JSON |
| `.venv/bin/python scripts/zugang_passwort.py <login> --eingeben` | Set an account password. Omit `--eingeben` to generate a random password. |
| `python3 scripts/geheimnisse.py adminpasswort --schreiben` | Set the admin password |
| `python3 scripts/geheimnisse.py sitzungsschluessel --schreiben` | Set the session key |

For queue commands, change to `web/` and append the subcommand to
`../.venv/bin/python -m klimacheck_web.warteschlange`. Select the message
language with `--sprache en` or `--sprache de`.

| Subcommand | Effect |
| --- | --- |
| `liste`, `protokoll [<fall>] [-n 50]` | Read the queue and its log |
| `einreihen <fall>`, `vorn <fall>`, `entfernen <fall>` | Queue, prioritise or remove a case |
| `anhalten <fall>`, `fortsetzen <fall>`, `abbrechen <fall>` | Pause, resume or cancel an active run |
| `sichern <fall>`, `weiterrechnen <fall>` | Stop an LES after a checkpoint or requeue it from the latest checkpoint |
| `durchgang`, `abarbeiten` | Run one scheduling pass or process the queue continuously |
| `lauf <fall>` | Run one queued case in its own process. The queue worker calls this command internally. |

Further commands are listed in the web tool directory at `/werkzeuge` and in
[Run management](../../laufverwaltung.en.md).

### Import a project copy without simulations

Use **Download project copy** and **Import** below the site/scenario selectors to
transfer the baseline and all scenarios. This creates a separate project with its
own base model on the destination server. The case transfer with `scp` below
covers complete calculated cases. Steps and permissions:
[Project copy](anleitung.md#project-copy-with-base-model-and-all-scenarios).

### Copy a complete finished case with scp

On the **source computer**, copy the entire case directory into the existing
`KC_JOBS` of the running destination instance. Read the source and destination
paths from their respective environment files; the paths may differ. Replace
the placeholders below with the actual paths and SSH account:

```bash
scp -rp /SOURCE-JOBS/CASE USER@DESTINATION:/DESTINATION-JOBS/
```

For the finished Liebig case from **hal2 to Ada**, run this on hal2:

```bash
scp -rp "$HOME/dev/_palm_runs/JOBS/kc_palm_liebig_v2_liebig_2027_plan_try2015_sommer_20150710_v0_2_0_1" creu@192.168.178.39:/home/creu/dev/_palm_runs/JOBS/
```

The source case must have finished (`FERTIG`, status `done`). `-r` copies
recursively and `-p` preserves timestamps and file modes. An existing destination
directory with the same name is supplemented; existing files with matching names
may be overwritten. Do not use this command for a run that is still writing files.

Copy the **entire directory**, including `INPUT/`, `OUTPUT/`, `MONITORING/`, any
`USER_CODE/` and `RESTART/`, case metadata, `<case>_rezept.json`, the scenario
package, reports, logs, `status.json` and `FERTIG`. This keeps the frozen simulation
recipe and the actual model inputs with the results. Copying only `OUTPUT/` is
insufficient.

Project association comes from `standort_id` in `<case>_fall.json`; the recipe also
records the project and scenario. Preserve identifiers, filenames and the recipe.
Project `palm_liebig_v2` already exists on Ada. When copying has finished, select
that project and scenario `liebig_2027_plan` there and reload the case list. The
list reads case metadata directly from `KC_JOBS`; displaying the copied case does
not require restarting the web server or rerunning the simulation.

A job directory does not include external project files or shared caches. If the
project is missing at the destination, also transfer its complete
`KC_DATEN/projekte/<project>` directory. Rebuilding or rerunning a case additionally
requires the forcing data, HOSTRADA and other data referenced by the recipe, plus
PALM and its execution environment on the destination. Absolute recipe paths must
resolve to the intended data there. Copying a case alone does not configure this
environment or create accounts.

## Operations and administration

**Runs** opens the pipeline and queue. **Learning paths** opens the template library.
**Roles** controls tools, permissions and course assignments. **Sites and projects**
manages the archive. **Users** covers accounts with their deviations from the role and shows
where they are members. **Projects** sets lead, members and sharing. Use **JSON** to exchange profile configurations
and **Announcements** to manage published messages.

### Simulation pipeline in the admin area

After admin sign-in, **Simulations · full pipeline** shows all projects together, including
running and waiting cases, batches awaiting a start, prepared individual cases and, optionally,
completed cases or input artefacts. **Running now** shows the phase, progress, model time
where PALM provides it, and the timestamp of the latest progress reading. The percentage refers
to the displayed phase. **Waiting or scheduled next** includes cases waiting for resources,
active batches with cases still to run, and cases that need to be started. Batch position is the
position in the saved list. Parallel admission has no guaranteed global start order.
Use **Refresh overview** to take a new snapshot.

On a single-machine installation, use **Pause**, **Resume**, **Move to front**,
**Move to end**, or **Remove from queue** in this list. For a built or queued
case, choose **Start without CPU/RAM check** to release that
case for the next worker cycle. The action is recorded in the queue log. [Run management](../../laufverwaltung.md#ablauf-eines-laufs)

Runs are grouped by domain. Coloured labels distinguish sites and case content. **Domain**,
**Purpose**, **Content / tags** and the archive filter combine on the loaded snapshot. New domains,
purposes and tags appear automatically. Each colour is derived from the category ID and stays fixed
when filtering. Several categories can share a colour. Colours always accompany text and carry
no quality rating.

Older cases without a saved classification show **Assigned automatically for display**.
Values generated when the case was created have a separate provenance label. Readable run titles
appear above technical IDs. The trailing sequence numbers identify runs and have no meaning as
random-sequence or experimental-variant numbers. **Run details** groups classification, model and
weather, grid and outputs, and execution and provenance. Expand the separate JSON view for technical
data. **Compare two runs** highlights differences and missing values. Matching displayed values
alone are insufficient evidence of identical model inputs. Grid details are shown as cell counts
and cell width in metres. For pending builds, the page indicates that the final grid is created
during the build. It also identifies missing historical grid details. This view reads metadata
without opening model fields or reconstructing grids.

**Roles** groups the display, learning path, selection, tree, simulation and permission
settings. Accounts are under **Users**; project lead, members and sharing
are under **Projects**. Changes are saved through the relevant action.
Use **Last seen** and **Visit history** to review visits. Time filters apply to
the selected period.

**Refresh overview** reads metadata and process states only. An orphaned process ID is excluded
from the running-batch count.
Data errors remain visible. The overview also shows physical cores, the limit for all runs
together (all physical cores), the number of PALM processes, available RAM and the minimum reserve. The rule is described in
[run administration](../../laufverwaltung.en.md#how-a-run-proceeds). The endpoint
`GET /api/admin/pipeline` requires a valid admin sign-in. See the
[pipeline assessment](../../pipeline-pruefung.md) for an inventory and its limitations.

### Creators and legacy work

Project lead, membership and sharing determine who can see which work (see the
project recipe at the top of this help). Individual run grants no longer exist; they belonged to the earlier
token model (model 1), which was removed on 13 December 2026.

Earlier work without a recorded creator is labelled legacy work. Missing types and
tags are labelled “classification pending”. Completed cases are protected against
restarting. Technical deletion of a case requires admin access and the exact case ID
as confirmation and is separate from day-to-day organisation.

The creator record remains in the private account file. The model geometry contains
no personal identifier from it. After removing an account, its display name in the
file becomes “Former account”. Its opaque association and work are retained and
publication still requires an explicit action. An account that still leads projects
can only be removed after the lead has been transferred.

### Publish announcements

**Admin → Announcements** provides fields for a title, message and optional link
to the web help. **Preview** shows the text. **Save draft** keeps it private.
**Publish** creates a new announcement with a new ID each time it is published.
Draft edits leave the current announcement visible. **Withdraw publication** removes
it from future requests, with no remote changes to already open browser windows.

### Installation and paths

For initial setup on a new computer, use `bash install/installieren.sh` to set up PALM, PALM-meteo and the Python
virtual environment and check the installation. On a computer that already has PALM, use
`bash install/04_klimacheck.sh`. See [Installation](../../../install/README.md). The setup installs the packages in
`<repo>/.venv` and writes the paths to `~/.config/klimacheck/umgebung.sh`. The `web/starten.sh` script reads this
file, so it can find `palmrun` even when the PALM environment has yet to be loaded. PALM is compiled conservatively
and so runs on every x86-64 computer. The installation builds a faster version for this computer’s CPU (`v2`, `v3`,
`v4` or `nativ`) only after explicit confirmation; conservative stays the default until that is confirmed as well
([PALM compilation by CPU level](../../../install/README.md#palm-compilation-by-cpu-level-english)).
Debian 13 and Ubuntu 24.04 LTS are supported; status and date of testing are listed under
[Supported systems](../../../install/README.md#supported-systems-english). Computing works without the internet
and without a network connection; for this, the run script sets Open MPI to the internal interface `lo` unless
something else is set, under Open MPI 5 (Debian 13) also PMIx (tested with Open MPI 4.1.6; under Open MPI 5.0.7 a
LES with a network outage is not yet shown;
[Computing without a network](../../laufverwaltung.en.md#computing-without-a-network)). Suspending the computer pauses
a run.

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

**From other computers.** The web server listens on `127.0.0.1` only; other computers reach it through an HTTPS
tunnel or proxy. Every request needs an account with username and password or the admin sign-in, including on the
server itself. The former LAN operation with `KC_HOST=0.0.0.0` and the shared key `KC_ZUGANG` was removed on
13 December 2026. If `KC_PUBLIC_MODE` or `KC_ZUGANG` is still in the environment file, `starten.sh` stops and names
the file and line; `scripts/umgebung_bereinigen.py` removes them. On another computer, the log action appears as
**Download**. See [Network operation](netzbetrieb.md) for the full procedure.

The `starten.sh` script always uses the repository’s Python virtual environment, even if another one is active.
The following environment variables set the directories and other defaults.

| Variable | Default | Contents |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Root of the [data directory](../../ablage.md). The standard subdirectories apply wherever their own environment variable is unset. |
| `KC_PAKETE` | `$KC_DATEN/pakete` | Site packages in the legacy layout. Projects use `$KC_DATEN/projekte/<id>/paket`. |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Scenarios by site in the legacy layout. Projects use `varianten/`. Weather profiles are in `$KC_DATEN/gemeinsam/klima/meteo`. |
| `KC_JOBS` | `$KC_PALM_ARBEIT/JOBS` | PALM job directory |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Working directory for `palmrun`, including `tmp/` |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | Python virtual environment with `pmeteo` |
| `KC_PALM_CSD` | `~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd` | PALM tree generator |
| `KC_PROTOKOLL` | `$KC_DATEN/protokoll/web.jsonl` | Action log |
| `KC_HOST` | `127.0.0.1` | Web server address. Only `127.0.0.1` is allowed; other values stop the start. |
| `KC_PORT` | `8008` | Web server port |
| `KC_IMPRESSUM` | `~/.config/klimacheck/impressum.json` | Name, website and contact information for the footer |

The command `web/starten.sh --name "…" --web "…" --kontakt "…"` writes the operator’s details to
`KC_IMPRESSUM` and shows them in the footer. The file retains existing values for any omitted options.
At the Research level the **Tools** link appears at the top. The tools page lists commands from
[docs/werkzeuge.md](../../werkzeuge.md) and from site recipes. Use the filter to find and copy a command.
Commands run separately from this page.
