# Teaching profiles and administrative access

[Deutsch](../de/unterrichtsprofile.md) · [Quick guide](kurzanleitung.md) · [Admin help](adminhilfe.md)

Presentation, teaching profiles and permissions are separate. The file
`web/klimacheck_web/unterrichtsprofile.json` supplies the defaults. The
**Admin** page in the menu edits the same structure through forms. The
profile editor has subtabs for presentation, choices, trees, calculations
and permissions. Use the search and dropdown to edit accounts individually.
The contact overview and visit history have separate subtabs. History
filters cover users and time (local time and overlapping visits).
Changing tabs or selections preserves unsaved input.
`web/klimacheck_web/profile.py` implements server checks, with integration in
`server.py`.

Sign in on `/anmelden` with a login and password. The former direct link
`/anmelden#token=…` was retired with the token model on 13 December 2026.
[Account reference (German)](../de/zugaenge.md)

## Prepare a class

**Admin → Prepare a class** combines a project, level (Simple, Teaching or
Research), learning path and existing accounts. Create a course profile
or open an existing course. Select **Microclimate observations** and the
**HumF** project. When HumF is in the catalogue, both selections are
required for the HumF example setup. For an exercise without a new
atmospheric simulation, the group can analyse existing results. **Plan and
run cases** enables case planning within the learner account's project
permissions.

Under **Actions for each learning step**, individual buttons can be hidden
for this course. **Check learning steps** lists outstanding requirements
per action, such as a missing tree template, disabled case planning or
missing observations. It uses the project access already granted and
checks an assigned run pair. Review the wording of assignments separately.
After saving, **Learning path preview** opens the path in admin mode.
**View as learner** opens the assigned account's read-only view. Learners
use **Open learning path** with their own login.

The course lead is selected explicitly for each course profile. They see
**Prepare a class** in the regular interface and can maintain their assigned
courses. Changing the course project, assigning accounts and extending the
tools or calculation rights reserved by the administrator require admin
access. The course lead chooses baseline and plan runs, step tools and
custom tasks in German and English under **Text for each step**. Leaving
a field blank uses the original. **Restore original** resets the step.
For **Planning the schoolyard**, the course lead can enable or disable
the **Try it yourself** extension. The page checks each selection
immediately. The baseline run must use the baseline scenario, the plan
must use a variant shared with the project and every learner must be a
member of the course project. The page explains rejected selections and
does not save them. If the course lead also manages the course project,
they can set maximum tree and building heights in the collapsed project
height section and save them with **Save heights**
(`POST /api/unterricht/hoehen`, default 30 m each). In a course the form
takes all values from the baseline run and locks them for members. The
project lead and admin are exempt. Both roles can open the observations
view. The course lead can import observations into visible course
projects they manage. [Planning the schoolyard: teacher's guide](handreichung-schulhof.md)

### Microclimate observations

Five steps connect a question, sensor records, a case recipe, a comparison
and an explanation. For practice, **Observations and model → Use example
series** creates an explicitly synthetic series at two open model cells
in the selected project. Build or supply a baseline run with the
appropriate date and time window. The group then uses the same procedure
for field-practical data. The synthetic comparison demonstrates the workflow.

**Import observations** takes UTF-8 CSV with the header
`sensor,lon_deg,lat_deg,height_m,quantity,unit,time,interval_s,value`.
Coordinates use WGS84, height is in metres above ground and unit is `degC`.
`tsurf` represents surface temperature with `height_m` set to zero.
Provenance describes the target surface. `ta2m` represents air temperature,
with model comparison available at two metres above ground. `time` is an
ISO timestamp with offset, marking the end of the averaging window for
means. `interval_s` is the duration in seconds. Use 3600 for hourly means
or 1800 for half-hour means when the measurements match the standard LES
output windows. Zero denotes an instantaneous observation. When both outputs
exist, the duration of each observation selects its source file.
Position and measurement height stay fixed for each sensor ID.
The raw CSV, source, permission, receipt and processing are stored with
SHA-256 under `KC_DATEN/projekte/<projekt>/beobachtungen/<kennung>/`.

For comparison, coordinates are projected into the stored core grid.
The NetCDF time axis determines absolute model time. The comparison uses
the nearest output within the selected tolerance and with the same
averaging duration. For averages, it compares interval end times.
The model value comes from the cell containing the sensor. The table
lists both timestamps, their difference, observation, model value and
model minus observation. The available fields are surface temperature
and 2 m air temperature from LES. PALM references 2 m to the upward-facing
model surface at that location. Check the target surface at the sensor
when interpreting the result. Observations form a separate dataset.
Measured weather series for [model forcing](anleitung.md#7-weather-profiles)
are still selected under Weather.

The illustration maps sites A and B from the plan of a fictional campus
to the PALM grid. The colours identify surfaces and shadow. The drawing
was created with the built-in ImageGen tool. The three technical diagrams
show sensor reference, UTC conversion and a synthetic comparison. They
are reproducible with the [diagram script](../../../scripts/lernpfad_mikroklima_bilder.py).

<details><summary>Site diagram prompt</summary>

> Scientific-educational diagram as a replacement for the referenced fictional campus illustration in a bilingual school microclimate learning path and a software README. Wide landscape 3:2, clean flat technical cartography, matte near-white background, large high-contrast shapes. Two side-by-side panels. Left: a simple campus plan with one neutral gray rectangular building along the top, warm light ochre paved courtyard below to the left, light green lawn with one round green tree crown below to the right, dark muted green patch at tree indicating shade. Mark exactly two circular, bold, contrasting A and B observation markers, centered on the pavement and beside the tree under the crown, respectively. Right: repeat the exact same top-down orientation and layout as a regular open square PALM model grid. Render building, pavement, grass and tree footprint as clearly gridded shapes in the same colors and repeated positions. Put A and B in the corresponding grid cells. A single prominent dark teal left-to-right arrow in the white gutter shows the transition from site to model. The only headline on the right is 'PALM', and the only other text anywhere is A and B once per panel. Every marker goes on an outdoor patch, never in the building. Equal panel sizes, generous margins. Strong readability on mobile, no decorative apparatus, naturalistic rendering, numerical values, heatmap, logos, simulation output or claims about a real location. The referenced image only establishes the same two environmental conditions, sunny paved ground and shade beside a tree.

</details>

## Assemble a learning path

Create, edit or import your own content under [**Admin → Learning paths**](#independent-learning-paths).
**Profiles → Assign learning path** connects a saved path to a project
and, where required, a run pair.

**Profiles → Simulation assistant** controls the sequence and labels of
the calculation forms. Set the available materials, trees, weather and
calculation rights in the profile.

**Presentation → Map title** offers **Study area** and **Schoolyard**.
The profile field is `darstellung.kartentitel` with `study_area` or
`schoolyard`.

The optional configuration `darstellung.assistent` contains `titel`,
`einleitung`, `schritte` (component, title, text, image) and
`beschriftungen`. Profiles without this block use the default assistant.

### Floating learning path for the bachelor's course

The template **`bachelor_modellieren_2026`** connects satellite LST analysis
and physical surface modelling within one class: hotspot and question →
process hypothesis → one intervention → finding or prediction → conclusion
and limits. Surface mode prescribes air and wind and provides no modelled
air-cooling estimate. LES is outside the course path. See the teaching
and model limitations in [SCIENCE](../../../SCIENCE.en.md).

Each step of a new path can contain a task, **Expected result** and map
actions. The bachelor's course uses all five reasoning and documentation
steps. The window is non-modal. Drag it by the header, minimise it, and
resume with **Open learning path** in the application header. The map
remains usable. Notes, current step and check marks are preserved when
switching steps or reopening within the same page. They are local to the
open page and do not survive a reload. **Download learning note** saves
tasks, notes, self-checks and the latest map hints as local text. Check
marks are for self-checking.

The case recipe assistant is fixed under **Plan simulation** and has no
close button. Its map actions preserve current inputs. A new copy of the
scenario is selected automatically. Clicking **Plan case** again retains
the active edits. The path and case form use separate windows.

**Testing as admin.** Under **Admin → Learning paths → Learning path
preview**, select a saved path profile and **Open preview**.
**Assign learning path → Open preview** in the profile editor leads to
the same view. The read-only preview uses the saved profile and associated
project map. Learners open the path with **Open learning path** under
their own accounts.

The comparison step offers only completed surface-mode cases of the
selected project for the baseline and intervention. The mode, grid size,
forcing and time reference are compared before opening the pair.
The existing results view gives further guidance. Newly drawn ideas are
not shown as already calculated variants. Without a run pair, record
the expectation as an untested prediction. Learning path buttons do not
start model runs.

**Admin → Profiles → Included profile template** copies the course as a
new profile. An existing profile with the same ID is preserved. Choose
**Save** to write the draft.

The included template starts with **no project access or calculation
rights** and creates no user group. Assign an existing Marburg case first,
then assign the profile to the chosen accounts. Setting up a group project
and copying results are separate steps.

The optional field `darstellung.assistent.lernmodus` adds `abschluss`
and `aktionen` per step to the existing text and image modules. Older
profiles continue to work. **Load a web instance with the new profile
validator before installing such a profile.** Older running processes do
not recognise the extra keys. The versioned template alone does not change
a local profile file.

## Enable and maintain profiles

### Three levels

Under **Profiles → Presentation → Highest level**, the teacher sets the
highest level. **Switch to lower levels** lets users choose a lower level
and move back. Higher levels include lower levels. The level is stored
in `darstellung.ablauf` as `entdecken` (Simple), `unterricht` (Teaching)
or `wissenschaft` (Research). The old value `wahl` means Research.

| Level | Interface | Teacher or administrator preparation |
| --- | --- | --- |
| Research | Full case form with LES. Inspect model, weather, calculation and output. | Select appropriate projects and data and allow the relevant parameters. |
| Teaching | Surface mode only. Day, weather, surroundings, series, OpenData and materials follow permissions. View the study area, test interventions and compare baseline and plan. | Copy a profile and select its question, templates, weather and editable parameters. |
| Simple | Surface mode only. Area, scenario and design tools, with other inputs fixed and explained briefly. | Assign exactly one demonstration courtyard or project, allow a few tools and materials and set weather and calculation. |

Courses retain their own level switching. A course with one level has no
selector.

The supplied configuration also contains `wissenschaft` and `entdecken`
templates. Existing local files are preserved. Copy a profile and set the
workflow there. The Simple template starts **without project access**, so
assign a demonstration courtyard before using it. For this template, allow
pavement and trees, a few materials and fixed tree parameters. Omit
technical rights such as diagnostics, project management and weather editing.
Prepare the baseline and planned comparison runs before the class. New
ideas require a calculation to obtain temperature results.

The mode selector lists **Surface simulation first, LES second**. Simple
and Teaching use surface mode exclusively. LES is removed from selectors
and rejected at the API. For this teaching profile, effective mode is
surface and the ensemble ID is set to zero. Existing cases and running
processes retain their settings.

The workflow cards use the existing illustrations and link to the courtyard
map and results view. The first intervention on the baseline creates a
separate `meine_idee…` variant. The baseline is preserved. Presentation
changes grant no permissions. The form retains a fixed workflow and the
API applies its checks to modified requests as well.

A Research profile can allow editable values and calculation rights.
RANS, the Expert choice and detailed PALM parameters also require
[PALM expert permission on the account (German)](../de/zugaenge.md#verwaltung).

### Set up access

1. On the server, store the admin password as a hash.
   `python3 scripts/geheimnisse.py adminpasswort --schreiben` prompts for it
   and writes `KC_ADMIN_PASSWORT_HASH` and, if needed, `KC_SITZUNG_SCHLUESSEL`
   to the environment file. There is no default or plaintext password.
   Both settings are required to start the web server. The server reads
   them at the next regular start. Running PALM jobs are independent of
   the web server.
2. Open **Admin** and enter the password. Sign-in lasts eight hours in the
   current browser. **Sign out** ends it there. A password change invalidates
   previous admin cookies once the server takes up the new value.
3. Edit or copy a profile in **Profiles**. A new ID is optional. When
   blank, the copy button generates an unused name such as
   `unterricht_kopie`. Feedback shows the name and reminds you to save.
   Select tools, materials, weather, analysis groups and projects. In Trees,
   select templates from the full PALM catalogue and any saved custom
   templates. Search filters the list. Selecting trees also enables their
   tools. Adding custom parameter sets is optional under the new-template
   control. Rights are separate. **Allow free tree parameters** allows
   modifications to selected templates without adding more templates.
   With this off, their parameters are fixed. **Allow all tree templates**
   opens the entire catalogue with free parameters. RiekeBaum and
   ChristBaum are at the end of the lists. Repository templates are green
   and labelled as library values, also in the regular interface. Simple
   mode shows German names from `web/klimacheck_web/baumnamen.json` first,
   for example “Lärche (Larix)”, while preserving the botanical identifier.
4. Choose **Save** at the top. The API applies the profile to subsequent
   requests immediately. Signed-in browsers refresh the interface by the
   next profile lookup (every 20 seconds). The account's assigned template
   determines the profile. The former active teaching profile was removed
   on 13 December 2026 because with access required for every request it
   only applied to the administrator. [Accounts (German)](../de/zugaenge.md)

Admin rights remain in the regular interface until sign-out or cookie
expiry. There the admin works without a teaching profile. The title bar
shows “Admin”, all three levels can be selected (Research if there is no
previous choice, `profile.stufe`), and calculation settings are the server
defaults. **View as** in account management shows that account's interface.
Admin access enables all analysis groups. Simple still shows the three
existing map positions under **Selected simulation**, where available.
Further map panels are available in Research. After saving, **Sign out**
returns directly to the regular interface. To try the learner view, use
another browser or a private window. An account does not grant admin
rights. Admin actions on localhost also require the separate password.

## Profile file and field meanings

The edited file is selected by `KC_PROFILE` and defaults to
`$KC_DATEN/gemeinsam/unterrichtsprofile.json`. The installer creates it from
the supplied template during first setup. When it is missing, invalid or
still contains the removed key `aktiv`, `web/starten.sh` stops with the
file path and a message in German and English. At runtime the same check
blocks requests. The server does not fall back to the template or open
permissions. `scripts/profildatei_umstellen.py` removes `aktiv` from an
existing file (dry run first, `--anwenden` for backup and checksums) or
creates a missing file from the template. Direct edits are read on the
next request. Repair a damaged file directly.

| Field | Meaning |
| --- | --- |
| `version` | Structure version, currently `1`. |
| `profile` | Named profiles with IDs using a–z, 0–9 and underscore. |
| `darstellung.ablauf` | Highest level: `entdecken` (Simple), `unterricht` (Teaching), `wissenschaft` (Research). |
| `darstellung.wechsel` | Whether users can switch to lower levels. |
| `unterricht.werkzeuge` | Intervention types in the existing scenario module. |
| `unterricht.materialien` | Permitted ground materials from the existing catalogue. |
| `unterricht.baumvorlagen` | Named parameterised or PALM trees without position. The user chooses position on the map. |
| `unterricht.baumparameter_frei` | Optional Boolean. Allows changes to template parameters. A list without this key uses fixed values. |
| `unterricht.wetter` | Names of idealised profiles or IDs of existing measured series. |
| `unterricht.auswertungen` | Groups such as `utci`, `pt`, `mrt`, `ofl`, `luft`, `wind`, `bilanz`, `tiefe`, `weitere`. |
| `unterricht.projekte` | Permitted project or site IDs. |
| `rechnung.profil` | Existing entry from `site/gemeinsam/rechenprofile.json`. |
| `rechnung.werte` | Overrides such as day or weather ID. |
| `rechnung.veraenderbar` | Calculation parameters the user can change. |
| `rechte` | Explicitly allowed web actions. |

In choice lists, `null` means all entries, including future additions,
and `[]` means none. For `baumvorlagen`, `null` still means all trees
with free parameters. A list specifies the templates offered.
`baumparameter_frei: true` permits adjustment. For PALM trees the genus
is fixed to the selected template, while height, crown diameter and LAI
are editable in the existing fields. For parameterised trees, height,
crown base, crown radius, density and type are prefilled and editable.
The API accepts changes only with a reference to an allowed template.
Existing unchanged interventions remain valid without it. The existing
parameter checks apply. In the full catalogue, genera with literature
values in `core/klimacheck_core/materialdatenbank.json` are highlighted
green. Other catalogue entries remain selectable. The display uses the
existing resolution, giving repository values precedence and falling
back to PALM for missing parameters. It stores the genus reference without
invented or additionally fixed parameters. Previously saved custom
parameter sets remain selectable as saved. The interface states when the
external catalogue is unavailable. PALM genera are resolved against
palm_csd on use. Saved templates and other profile editing remain
available without a local installation. When several weather types
are available, allow changing `antrieb` and `antrieb_reihe`. Starting
weather can be set separately in the form. For a series, use a prescribed
day within its period or allow users to choose the day. Weather, project
and profile IDs are identifiers rather than file paths.

The Admin page also provides JSON display, adoption, file import and
download. Before saving, it checks structure and known IDs. It replaces
the file atomically. If another browser or a direct edit changed it in
the meantime, reload before saving.

## Included profiles

- **offen:** all rights and no choice restrictions. Since 12 December
  2026 it has been an ordinary profile. Requests undergo the same
  checks as in other profiles. New cases receive the profile defaults,
  and only the admin can start older prepared cases without a web
  profile. Profile management requires the admin password.
- **unterricht:** brief presentation without a user-enabled detail mode.
  Pavements, a parameterised tree from a template, tree removal,
  greening, new buildings, demolition and changes to buildings.
  UTCI, PT and Tₘᵣₜ, idealised hot day and fixed LES calculation profile.
  Scenario editing and starting simulations are enabled. Management,
  import, export, batch, diagnostics and deletion of runs are disabled
  initially.

PT is the implemented Perceived Temperature from PALM-BIO. Simple mode
keeps the existing information illustrations and help accessible, with
shorter explanations and tooltips. It is a presentation mode and grants
no rights or changes to model physics.

## Enforcement and compatibility

The web API checks rights, projects, intervention types, ground materials,
tree templates and parameter permissions, weather and analysis groups.
Imports and copies undergo the same checks. Before preparing a
simulation it checks the entire intervention list against the account
profile. Hidden or modified browser fields cannot override fixed
calculation settings.

Each write route is bound to a right. Routes without the required right
are blocked. Sign-in, read-only analysis, admin routes and course leads
checking their own courses are exceptions. Writing a run note requires
both **Prepare and start simulations** and write access to the run.
Read-only access permits no notes.

New cases prepared with a web profile also get `<fall>_webprofil.json`
in their job folder. On later single or batch start, the API checks the
frozen settings and interventions again. Only the admin can start old
cases without this record. Running jobs and batch scripts continue with
their frozen inputs when a profile is edited.

Existing case, scenario, result and batch formats, PALM namelists,
calculation profiles, CLI tools and start scripts retain their interfaces.
Profile validation applies to web requests. Local trusted commands
continue to use their existing access model. Export rights enable the
existing full data exports and downloads.

This is a shared profile setting for browsers without admin sign-in.
Individual and group accounts are managed separately. The existing
protection of the baseline and parameter checks continue to apply.
The profile introduces no calculation quotas or volume limits.

## Accounts, sessions and presence

The admin creates password-based accounts under **User accounts**.
[Accounts (German)](../de/zugaenge.md) explains roles, project leads,
membership and sharing. Model 1, with personal and group tokens,
self-registration, the former user table and self-deletion, was retired
on 13 December 2026. Only the admin can remove an account. Projects,
scenarios, results, visit history and existing simulations are preserved.

### Sign out or switch account

The header's **Sign out / switch account** ends the account session for
that browser and opens `/anmelden`. It clears the account, admin and
view cookies and the former `kc_nutzer` (tokens) and `kc_zugang` (LAN key)
cookies. This prevents a concurrent admin session bypassing the sign-in.
Sign-out remains accessible if the user assignment becomes invalid.
Protection against writes from foreign origins still applies. Other
browsers remain signed in, and passwords, projects, visit history and
running simulations are preserved. The server itself has no exception
since 13 December 2026.

[Legal notice and privacy](datenschutz.md) are available at `/datenschutz`
before sign-in. The operator sets localised notices for their instance.
[Configuration](netzbetrieb.md). At first sign-in for each revision the
backend requires `hinweise_gelesen: true`. Visits are cleared on access
once 90 days have passed since their last contact. Technical server log
retention depends on the deployment.

Each request has needed an account since 13 December 2026. Anonymous
mode (`KC_PUBLIC_MODE=0`), the LAN key and the `KC_PUBLIC_MODE` setting
were retired. [Network operation](netzbetrieb.md). The web server listens
on `127.0.0.1` and external access uses an HTTPS tunnel. KlimaCheck does
not read or change the tunnel or its credentials and does not need a
Cloudflare login. The actual tunnel configuration and a public end-to-end
test are outside this evidence.

Before starting, `web/starten.sh` checks the account file (`KC_BENUTZER`,
default `~/.config/klimacheck/benutzer_profile.json`). A missing file or
one in model 1 or 2 stops startup with the file path and explanation.
At runtime, a readable model 3 account file is required for protected
requests. Without it they return HTTP 403, while admin sign-in remains
accessible. [Network operation](netzbetrieb.md)

### Last seen

**User accounts → Last seen** shows login, projects and the latest successful
profile lookup. **Refresh overview** reads the latest state. The admin
overview has no periodic timer. Regular browsers already request profiles
every 20 seconds. That request updates the timestamp without loading
additional result data.

The overview supports coordination of development work. Because a closed
or paused browser cannot report reliable sign-out, it does not demonstrate
a continuous connection. It shows no individual steps, IP addresses or
browser characteristics. Multiple browsers on one group account appear
as one login.

**Visit history** persists across web server restarts. A visit starts when
the interface opens or reloads, including with a valid sign-in cookie.
The existing profile request updates the last contact of that visit.
It neither adds a new row nor changes the profile revision or results.
Multiple windows can represent separate visits for the same login.
Removed accounts disappear from the contact overview while their past
visits remain in history.

The record contains a technical visit ID, login, projects accessible on
opening, start and last contact. The separate `benutzer_history.json`
is stored beside the account file selected by `KC_BENUTZER`, by default
under `~/.config/klimacheck/benutzer_history.json`. It contains no passwords,
is atomically saved with mode 0600 and is excluded in `.gitignore`.
Application data and profile configuration are separate. Profile lookups
and opening the admin overview remove visits from memory and file 90 days
after each last contact, including after a restart. There is no separate
purge service while the application is idle. History is a limited
indicator of group-account use. It does not show academic performance.

The file is created on first contact. Opening the admin overview alone
does not create it. A damaged history file is preserved. Read or write
errors are shown in Admin. Users can continue working and current contacts
stay temporarily in memory. After repairing a read error, restart the web
server normally. Visits prior to introduction of history cannot be
reconstructed.

## Verification

`web/tests/test_zugaenge_web.py` and `web/tests/test_zugaenge_regeln.py`
cover sign-in, cookie features, separation of admin and account, separate
work, attempted unauthorised writes leaving data intact, granting and
revoking access without new sign-in, archiving without data loss,
revision backup, rollback on write errors, account removal, last seen
and visit history. `web/tests/test_ohne_modell1.py` checks startup and
runtime rejection of missing or legacy account files and removal of
retired routes. `web/tests/test_benutzer.py` checks browser profile
polling without an extra timer, contacts and history filters.
`web/tests/test_besuche.py` checks the separate history file, write errors,
corrupt files and retention of visits after account removal. These tests
run independently of the real tunnel and PALM.

`web/tests/test_profile.py` exercises the ASGI API with synthetic sites
and jobs. It covers admin protection on localhost, sign-in and expiry,
rights and choice lists, import and copying, calculation defaults,
prepared batch cases, compatible legacy calls and untouched job files.
When Chrome or Chromium is available it also tests the editor and simple
interface on a short-lived local instance, without running PALM.

`node web/tests/test_profile_ui.js` covers presentation and selection
decisions. These checks do not establish physical validation or
behaviour on real running jobs.

`web/tests/test_ergebnis_ui.py` exercises the browser results interface
with synthetic fields. It covers admin access despite a restricted
profile, UTCI/PT/Tₘᵣₜ, both comparisons, missing and later available output
times, active switches, manual reloads and status requests without
reloading the map. Extra maps are available in Research and hidden in
other levels and in locked mode. PALM is not started.

## Independent learning paths

**Admin → Learning paths** manages reusable learning content. Create a
new path, generate it from a template or import it before selecting a
profile or project. Templates for exploration, participation and research
supply an editable structure. Each step has a title, content or task and
optional evidence. A new path can start in German or English, with
translation added later. Add, move or remove steps as needed. Text is
managed separately from the calculation form.

With the optional **Plan case** action, a learning step opens the
simulation assistant. Participants with planning rights can prepare a
case recipe. **Open learning path** returns to the previous step.

Under **Profiles → Assign learning path**, select the saved path and
project. For a comparison select a baseline and an intervention run.
The editor shows the pair check. Saving applies the assignment.
**Assign to a person or group** assigns the saved profile to an existing
individual or group account. Project lead, membership and sharing
rules still apply. The preview leaves the map unchanged. To accept the
setup, also complete the path using a learner account.

Existing profiles with embedded paths can still be used. A new
assignment gives precedence to the independent path. **Map the
schoolyard** and the two teaching templates come from the same
collection. The unsealing action needs grass to be available.

### Form or Markdown content

In **Learning paths**, **Open saved path** selects an existing path.
**Start empty**, **Browse templates** and **Import file** offer different
starting points. **Browse templates** lets you read the introduction and
steps before copying or downloading the template as Markdown.
**From hotspot to intervention** is selected by default. Its first
illustrated step opens in the preview, and further images appear when
their steps are expanded.

Included templates are in
[`web/klimacheck_web/lernpfade.json`](../../../web/klimacheck_web/lernpfade.json).
A copy is an independent path. **Save path** stores it under `lernpfade`
in the profile file selected by `KC_PROFILE`.

In the guided form, choose the content language and enter the path title.
Each step needs at least a title and content. Saving displays the path
title in the library. You can add expected results, images and map
actions. Steps show their title and can be reordered.

The **Markdown** editor can edit all steps at once. The toolbar inserts
bold and italic text, lists and links. Source highlighting marks
headings, formatting and links. File import help describes the structure
and provides a valid example file. Start a path with `# DE: Titel` or
`# EN: Title`, and a step with `## kennung: Step title`. Step IDs and
order match across translations. Use `### Beleg` or `### Evidence` for
the expected work where relevant. Images in transferred Markdown refer
to the image store of the current installation.

Upload PNG and JPEG files as step illustrations. In Markdown the
upload inserts an image reference at the cursor. Add specific alt text
there. Uploaded images are stored as PNG without original metadata in
the data folder. The account must have the path profile assigned and
access to the learning project for the illustration to appear.

The **Simulation assistant** controls the case recipe form's sequence.
Learning content management leaves calculation defaults and access rights
as configured. **Assign to a person or group** checks visibility of the
course project and both runs for the selected account. **View as selected
account** opens the read-only user view.
