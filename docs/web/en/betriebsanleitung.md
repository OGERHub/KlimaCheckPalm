# Operation: your work, references and results

<!-- source-sha256: 28ba0a21700ba7e5dfb9461e7505e5680b733b859e2a2e584c617183d63fbc76 -->

This guide applies to the updated web server with scenario protection. If the
interface says the server needs to restart, it remains read-only until the new
server version loads. Reloading the browser alone will not update a server process
that is still running the old version.

## Use a personal account and workspace

1. On the sign-in page, select **Request personal access** and enter your email
   address and alias. An administrator reviews the request, selects a profile and
   approves access. The token is passed to you through an agreed channel. The server
   does not send a message for this.
2. After signing in, **My work** appears in the header. To create a workspace,
   select a shared reference and enter a title. Under **Scenario** in the new
   workspace, create a variant of the **Baseline**. The baseline, shared weather
   profiles and plans are protected.
3. **My work** lists your scenarios, recipes and runs by workspace. Depending on
   your profile permissions, you can open the scenario import, save a scenario as
   JSON, open a recipe with its model inputs or download available results as a ZIP.
   The run list and per-case archive controls are under **Simulation**.

Pending registrations appear in the account dropdown under **Admin → Accounts**.
Check the alias, select a profile, enable **Approve account** and save. **Shared
references** are available in the same section. Personal accounts can see the
shared baselines and associated completed results according to their profiles.
Withdrawing a catalogue entry preserves inherited references to the site package and
weather in existing workspaces. Administration of existing project assignments for
personal and group tokens remains available. These accounts also find scenarios and
cases within their assigned projects under **My work**.

## Start with your own copy

1. Sign in using the assigned personal or group account. A group account has shared
   work, with no distinction between individual group members.
2. Select a site and a visible scenario. The **Baseline** and existing scenarios
   without a recorded creator are protected references.
3. **Assistant** is the first tab in the right-hand controls, followed by **Scenario**,
   **Interventions** and **Simulation**. It opens a floating, movable window that
   stays open while you work on the map. The assigned profile determines the
   learning path offered.
4. To create a variant under **Scenario**, enter a new name, select **Copy from**,
   enter a **Type** and at least one **Tag**, then select **Create**. Names use a–z,
   digits and underscores, up to 24 characters. Example entries are
   “teaching” for the type and “trees, shade” for the tags.
5. Edit your copy. Interventions save automatically and the reference stays available.
   When the reference is protected, the Assistant's map actions create a personal copy
   and label it for the workflow.

New scenarios are initially visible only to your account and administrators. An
administrator can share a scenario with other accounts for reading. Those accounts
can view the original and work in their own copies. For joint editing, an
administrator can explicitly enable **Editable**. The original creator stays on
record. A profile can further restrict features. Read access does not grant permission
to run simulations or edit. The type and tags describe the content and purpose without
granting access.

## Save and reuse earlier scenario versions

Before editing an existing scenario file, the server saves its previous bytes with
a checksum. If that backup fails, the change is not saved. **Scenario → Use the
saved version as a new copy → Load my versions** displays the latest saved versions.
Select one, enter a new name, type and tags, then select **Create**. The server
checks the checksum. Restoring makes a new copy and preserves the original. Only
the creator and administrators can access earlier versions. Old backup files are
retained until removed explicitly.

**Export** downloads the current scenario as JSON. **Import** creates a personal
variant with a new name, type and tags. A scenario export contains its interventions.
Complete site packages and simulation results are separate.

Local versions protect against accidental edits. An operational backup also needs a
separate storage device to cover disk failure. The administration and operator must
back up projects, access and creator registries, profiles and jobs there. An external
backup service is not set up automatically.

## Prepare a simulation and export its inputs

Check the model, weather and simulation in the **Assistant**. The case recipe
defines these inputs in advance. Saved recipes serve as templates for new cases.
With the required profile permission, **Simulation → Download domain and model inputs**
offers each export actually available.

| Download | Contents and limits |
| --- | --- |
| Domain for QGIS (.gpkg) | Frozen grid as cell polygons, domain outline, building and material codes, trees and plants, and material tables. Original CAD geometry that has been lost cannot be recovered |
| Domain (.nc) | Site state after interventions with material assignments and spatial reference |
| All model inputs (.nc) | Prepared original inputs with checksums, recipe, weather and available forcing files. Simulation results are separate |

The export uses the state frozen at case build time. Later scenario edits are
excluded. For LES, the input archive is complete once the dynamic forcing has been
built. An old case with no saved domain cannot recover this export from current
project data. Disabled downloads indicate an unavailable case state or a missing
permission. See the [export contract](../../../spec/modellexport.md).

Completed cases cannot be restarted or overwritten under the same name. For different
settings, create a new case from a recipe or your own scenario copy. These operations
leave any running simulation in progress.

## Organise your work

The scenario selector groups **My work**, **References** and **Archive**.
**Archive** removes your work from the active overview while retaining its files and
results. Use the archive selector to show and restore it. Sharing permissions apply
independently of archive status.

The run list under **Simulation** offers views for active work, your runs, shared
results, the archive and all visible runs. Search matches case, scenario and
displayed creator. You can archive your inactive runs. Running and waiting runs
are unaffected. Regular accounts have no delete button here.

## Administration: accounts and read access

Under **Admin → Accounts**, select the account using the search or dropdown.
Expand the scenario list for the relevant project.

- **Default: own work and protected legacy work** uses the recorded creator. New
  work from other accounts stays hidden.
- **Visible** and **Editable** are shown separately. Other accounts' scenarios and
  legacy work are protected by default. Administrators can explicitly grant joint
  editing. The baseline stays protected. Clicking an individual checkbox switches
  away from the default mode automatically. Editing requires visibility.
- The initial project and scenario must be in the visible selection. Select
  **Save account**. Subsequent requests check the existing session context again.

**Admin → Simulations → Existing results and sharing** automatically lists completed
runs and available partial outputs. Case names open their results directly. Older
tests without a project ID remain identifiable as such. Partial outputs are explicitly
marked as incomplete. Filter by project and sharing status or search by type and tags.
Select the displayed runs you want and **Grant read access to selection**. The runs
become visible to accounts with access to that project. Sharing applies to the frozen
run, independently of the current scenario. **Revoke read access to selection**
withdraws the publication. Changing a filter clears the previous selection.

Earlier work without a recorded creator is labelled legacy work. Missing types and
tags are labelled “classification pending”. Old models outside the new creator registry
remain read-only examples within the permitted projects, including partial and test
runs. Administrators can revoke read access. New registered work still requires
explicit sharing for other accounts. Administrators can maintain protected scenarios.
Completed cases are protected against restarting. Technical deletion of a case
requires admin access and the exact case ID as confirmation and is separate from
day-to-day organisation.

The creator record remains in the private access registry. The model geometry
contains no personal identifier from it. After removing an account, its display name
in the registry becomes “Former account”. Its opaque association and work are
retained and publication still requires an explicit action.

## Announcements after sign-in

**Admin → Announcements** provides fields for a title, message and optional link
to the web help. **Preview** shows the text. **Save draft** keeps it private.
**Publish** creates a new announcement with a new ID each time it is published.
Draft edits leave the current announcement visible. **Withdraw publication** removes
it from future requests, with no remote changes to already open browser windows.

Signed-in users receive the announcement after the interface loads, once for each
publication and browser. If a dialog or drawing tool is open, use
**Announcements · new** to open it when ready. **Read · close** stores only the
publication ID in the browser. **Announcements** reopens the message. The server
collects no readership statistics and sends no email. A shared browser uses one
read marker for all its users. Clearing the website data makes the announcement
appear again. Publishing leaves active sessions running.


## Admin commands and API

**Runs** opens the pipeline and queue. **Learning paths** opens the template library.
**Profiles** controls tools, permissions and course assignments. **Sites and projects**
manages the archive. **User accounts** covers accounts, project and scenario grants,
groups and the legacy collection. Use **JSON** to exchange profile configurations
and **Announcements** to manage published messages.

### Commands on the server

Run the commands from the repository of the intended instance. `KC_UMGEBUNG`
selects the environment file for the web launcher and the queue. For the password
tool, `KC_BENUTZER` selects the account file.

| Command from the repository root | Purpose |
| --- | --- |
| `bash web/starten.sh` | Start the web server |
| `bash install/pruefen.sh` | Check the configured installation |
| `.venv/bin/python scripts/pipeline_ansehen.py --jobs <JOBS> --batches <BATCHES> --palm-arbeit <PALM_ARBEIT>` | Print the pipeline as JSON |
| `.venv/bin/python scripts/zugang_passwort.py <login> --eingeben` | Set a model 2 account password. Omit `--eingeben` to generate a random password. |
| `python3 scripts/geheimnisse.py adminpasswort --schreiben` | Set the admin password |
| `python3 scripts/geheimnisse.py sitzungsschluessel --schreiben` | Set the session key |
| `python3 scripts/zugaenge_migrieren.py --alt <Nutzerdatei> --plan <Plan>` | Preview migration to access model 2. Add `--schreiben` to apply the migration. |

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

### Using the HTTP API

Use the web API of the intended KlimaCheck instance. `/docs` provides the
interactive reference, and `/openapi.json` provides the machine-readable schema.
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
Image upload takes raw bytes. Where `revision` is required, send the value
from the preceding read response. On HTTP 409, read the current state again
before applying any changes. Where available, application messages include
`message.code`, `message.params` and `message.text`. For admin requests,
HTTP 401 indicates missing or invalid sign-in. HTTP 403 indicates that the
action or origin was denied.

### Administration endpoints

The **Input** column lists query parameters for `GET` and body fields for
`POST`. OpenAPI provides the typed fields and their defaults.

| Method and path | Input | Purpose |
| --- | --- | --- |
| `GET /api/admin/session` | – | Check the current session |
| `POST /api/admin/anmelden` | `passwort` | Start an admin session |
| `POST /api/admin/abmelden` | – | Sign out of the admin session in the client |
| `GET /api/admin/zugaenge` | – | Read model 2 accounts, projects and groups |
| `POST /api/admin/zugaenge` | `aktion`, `daten`, `revision` | Manage accounts and permissions. See the actions below. |
| `POST /api/admin/ansicht` | `login` (`null` to stop) | Start or stop a read-only preview |
| `GET /api/admin/praesenz` | – | Read last contact and visit history |
| `GET /api/admin/benutzer` | – | Read model 1 account configuration or the access model identifier |
| `POST /api/admin/benutzer` | `konfiguration`, `revision` | Save model 1 account configuration |
| `POST /api/admin/benutzer/token` | – | Generate a model 1 token |
| `GET /api/admin/freigaben` | – | List individual run grants in model 1 |
| `POST /api/admin/freigaben` | `faelle`, `freigegeben` | Grant or revoke read access to runs in model 1 |
| `GET /api/admin/profile` | – | Read profile configuration and revision |
| `POST /api/admin/profile` | `konfiguration`, `revision` | Save profile configuration |
| `GET /api/admin/katalog` | `sprache` (optional) | Read options and templates for the admin editor |
| `GET /api/admin/lernpfad` | `profil` | Read a profile's learning path assignment |
| `POST /api/admin/lernpfad` | `id`, `inhalt`, `revision` | Save a custom learning path |
| `GET /api/admin/lernpfad/paar` | `projekt`, `basis`, `massnahme` | Check a baseline and intervention run pair |
| `GET /api/admin/lernpfad/zugang` | `profil`, `login` | Check learning path access using the account's existing grants |
| `POST /api/admin/lernpfad/bild` | Raw image bytes | Save an image for a learning path |
| `GET /api/admin/projektarchiv` | – | List sites and projects with their archive status |
| `POST /api/admin/projektarchiv` | `projekt`, `archiviert` | Archive or restore a project |
| `GET /api/admin/pipeline` | `sprache` (optional) | Read the pipeline and compute resources |
| `POST /api/admin/warteschlange` | `fall`, `aktion` | Manage the queue on a single computer. See the actions below. |
| `GET /api/admin/neuigkeiten` | – | Read the draft, published announcement and revision |
| `POST /api/admin/neuigkeiten` | `entwurf`, `revision`, `aktion` | Save a draft (`entwurf`), publish (`veroeffentlichen`) or withdraw (`zurueckziehen`) |
| `POST /api/admin/beobachtungen` | `standort`, `dateiname`, `csv`, `quelle`, `lizenz`, `methode`, `erfasst_am`, `synthetisch` | Import an observation series with its provenance |

`POST /api/admin/warteschlange` accepts `pausieren`, `fortsetzen`, `vorn`,
`hinten`, `entfernen` and `override`. `override` allows a start without CPU and
RAM admission checks. `pausieren` and `fortsetzen` apply to queued cases.
To control an active case, use `POST /api/lauf/anhalten` with `fall` and `angehalten`.

### Actions for access model 2

For `POST /api/admin/zugaenge`, `daten` contains the fields for the selected action.

| Action | Required fields in `daten` | Additional fields in `daten` |
| --- | --- | --- |
| `zugang_anlegen` | `login`, `profil` | `bereich`, `alias`, `beobachter`, `gast`, `passwort` |
| `zugang_klonen` | `quelle`, `login` | – |
| `zugang_aendern` | `login` | `profil`, `bereich`, `alias`, `aktiv`, `beobachter`, `nur_zugewiesen`, `gast`, `palm_experte`, `startprojekt` |
| `passwort_neu` | `login` | `passwort` |
| `zugang_entfernen` | `login` | – |
| `projekt_setzen` | `projekt` | `eigentuemer`, `bereich`, `freigabe` |
| `projekt_szenarien_setzen` | `projekt`, `login`, `sichtbar`, `bearbeitbar` | – |
| `bereich_setzen` | `kennung`, `name` | `obergruppe` |
| `bereich_entfernen` | `kennung` | – |
| `legacy_setzen` | – | `stamm_szenarien`, `stamm_laeufe` |

Changing a password ends the account's existing sessions. When `passwort` is
omitted on creation or reset, the response shows the generated random password
once in `startpasswort`. Cloning always generates a random password. Transfer
ownership of any projects before removing their owner account.
