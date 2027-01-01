<div id="docs-web-de-kurzanleitung--anfang">

</div>

<a id="docs-web-de-kurzanleitung--klimacheck-web-kurzanleitung"></a>

# KlimaCheck Web – Quick guide

Version 0.3.0-rc.

Originally written for 0.2.0 and checked against the development of 0.3. [User manual](#docs-web-de-anleitung--anfang).

Need an account? Select **Request access by email** on the sign-in page. This opens your email application with the recipient and the subject “klimacheck account anfrage”. The project lead provides your account details. If you use webmail, select **Using webmail? Show address** instead. You can copy the contact address and use the displayed subject in your webmail application. If clipboard access is unavailable, select and copy the address manually.

<a id="docs-web-de-kurzanleitung--beispiel-was-bringt-ein-zusätzlicher-baum-am-schulhof"></a>

## Example: What would an extra tree do for the schoolyard?

Compare existing conditions with a proposed change and find out where heat exposure changes in the afternoon. To create your own scenarios and start new simulations, use a project that gives you the necessary editing and simulation permissions. You can also analyse a pair of finished runs that has already been shared with you. If **Open learning path** is available, it takes you to the assignment for your account.

``` ablauf
Baseline and scenario | Use the same project and change only the planned intervention in the scenario.
Two comparable runs | Use the same weather, date, time window and simulation settings.
Afternoon comparison | Select the same variable and local time. Record the finding with both case IDs.
```

1.  **Check your account and open the project.** Sign in with your login and password. The header shows your account and profile. Select your project under **Study area** or **Schoolyard**. If your permissions allow, use **My work → Copy as own project** to create your own project from a shared one. Under **Member of**, you can create your own variants with editing permission. The project lead and administrators can see them; other members can see them after sharing or an explicit assignment.

2.  **Define the baseline and the scenario.** Use `ist` or the confirmed site survey, if the project has one. At Simple, enter, for example, “Tree at the break area” under **Name of your idea**, select the starting point under **Start from**, and click **New idea**. From Teaching, select the starting point under **Scenario → Copy from** and create a scenario such as `tree_break_area` with a suitable type and tags such as “tree, shade”. Under **Interventions**, place a tree where you want it, if your profile offers that tool. The intervention is saved when you place it. Check what went into the model under **Info** or **Interventions of this scenario**.

3.  **Select or prepare two comparable runs.** To start a new simulation, first select the baseline or scenario. Open **Plan simulation**, where the case form is shown. What you can set depends on the **level** at the top. At Simple, weather and computation are fixed. In **Review**, **Compute baseline** or **Compute my idea** saves the inputs and submits the simulation to the queue.

    From Teaching, choose the day and weather. Check the settings and select **Save case recipe**; the form stays afterwards. Only **Start with this recipe** submits the case to the queue. LES is available only at Research. For an LES, choose the margin around the study area in the case form under **Computation**: **Following the literature** (default) or **Reduced to the minimum** (fast, with a risk). The recipe records those settings. Repeat the workflow for the other scenario. If you reuse a baseline run, also check its grid and buffer. Prepare both recipes after mapping so the same model baseline is available to both.

4.  **Record the finding.** Open **Results → Compare interventions**. Choose the baseline run as the **Baseline**, choose the tree run as the scenario, and view, for example, **mean radiant temperature** at the same local time. The difference is scenario minus baseline. Negative values here mean lower mean radiant temperature. Check a seating or play area and see whether the change is confined to the tree crown or extends beyond it. Record the variable, local time, case IDs and finding. The results describe the model conditions chosen for this comparison. Early LES hours may still be affected by initial flow adjustment. The previously stated 3 to 6 hours are a guide, not a demonstrated limit for every case. Choose a later local time and consider the [limits of the adjustment criterion (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22.12.2026).

5.  **File your work.** Keep the scenario and runs that support your finding. Save the scenario JSON and any available reports or results you need, where your profile permits export. Archive your trials when you no longer need them in the active list. You can restore them later. [Keep your work organised](#docs-web-de-betriebsanleitung--ordnung-halten)

<div id="docs-web-de-zugaenge--anfang">

</div>

<a id="docs-web-de-zugaenge--zugangsmodell-3-zugänge-projektleitung-mitglieder-teilen"></a>

# Access model 3: accounts, project leads, members, sharing

English counterpart of [the German source](#docs-web-de-zugaenge--anfang).

Status: 14.12.2026 (user administration step 3b). The rules are in `web/klimacheck_web/zugaenge.py` (without web dependencies, `web/tests/test_zugaenge.py`, `web/tests/test_zugaenge_web.py`). The access file has `"version": 3`; a model 2 file aborts startup with a message and migration command ([access file (Volume 2)](band2.en.md#docs-web-de-zugaenge--zugangsdatei-und-modell-1)).

<a id="docs-web-de-zugaenge--begriffe"></a>

## Terms

- **Account**: login and password (scrypt hash, no plaintext). An account may represent a person or group; groups share their password themselves. Personal logins: first letter of the first name followed by the surname, in lowercase (`mmuster` for Max Muster). Each account has a **role** (tools and permissions, [Admin → Roles (Volume 2)](band2.en.md#docs-web-de-adminhilfe--rolle-bearbeiten-und-einzelne-nutzer-abweichen-lassen)), optionally a **start project** and the **Guest (read only)** switch.
- **Project**: has at most one **project lead** (without a lead: admin only), a list of **members** (the lead is always a member) and **sharing** (`geteilt_mit`: nobody, `"alle"`, or a selection of accounts).
- **Shared**: accounts with which a project is shared are not members. They see only the baseline and its completed runs and may copy it as their own project. “Everyone” does not apply to guests.
- **Ownership and sharing (step 4, 26.12.2026)**: a variant belongs to its creator. Members see the baseline, their own variants and variants shared with the project. Creators and the project lead can share and withdraw sharing.
- **Variant selection (transition)**: an existing selection of visible and editable variants continues to apply additionally. `scripts/varianten_umstellen.py` lists who would lose variants without the selection and proposes sharing; `--anwenden` backs up the access file and applies the proposed sharing.
- **The project lead is in charge (26.12.2026)**: within their project, the lead has the same options for variants and runs as the admin. The creator remains recorded. Groups still do not interfere with each other: members change only their own variants.
- **Maximum heights (26.12.2026)**: each project has a maximum tree height and building height, each 30 m unless configured otherwise (`zugaenge.hoehen`). The lead sets them under “Prepare teaching”, the admin also in project administration. The values apply to members in Simple and Teaching modes and to accounts whose highest mode is Simple, including in their own project (`zugaenge.hoehengrenze_gilt`). They do not apply to the admin, Research mode or the teacher as project lead. The server checks placement and changes (`speicher.hoehen_pruefen`): tree, PALM tree (without a custom height, the genus value counts), vegetation painting, building and building changes; crown width must not exceed the tree limit. Existing content in the baseline and variants remains; a building already above the limit keeps its height but cannot be made taller.

<a id="docs-web-de-zugaenge--wer-sieht-was"></a>

## Who sees what

| Relationship to project | Variants                                                 | Runs                                           | Editing                                                                                                                                                                                                                                                                                                                                                           |
|-------------------------|----------------------------------------------------------|------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Project lead            | All                                                      | All                                            | All variants and runs as admin: change, share, archive, load earlier versions; start, cancel, continue, archive, permanently delete runs (exact case identifier as confirmation, `laeufe_loeschen` permission); also the baseline when the project is shared or a copy, including baseline materials with the material editor (unless the highest mode is Simple) |
| Member                  | Baseline, own, shared and according to variant selection | Own runs and finished runs of visible variants | Own variants (and those **editable** according to selection); create copies of visible content; compute own variants and baseline in every mode; never change baseline; one run at a time in Simple mode; import, upload, plans and batch remain with the lead                                                                                                    |
| Shared                  | Baseline                                                 | Own runs and finished baseline runs            | None; copy to own project                                                                                                                                                                                                                                                                                                                                         |
| Guest as member         | Baseline, shared and according to variant selection      | Finished runs of visible variants              | None                                                                                                                                                                                                                                                                                                                                                              |
| Guest, shared           | Baseline                                                 | Finished baseline runs                         | None                                                                                                                                                                                                                                                                                                                                                              |
| Otherwise               | –                                                        | –                                              | –                                                                                                                                                                                                                                                                                                                                                                 |

A project with the `geteilte_laeufe` list (the former legacy courtyard) shows non-leads only those runs and their own. Admin is a separate login with “View as account X”.

<a id="docs-web-de-zugaenge--anmeldung"></a>

## Login

On the first visit, the login page displays the introduction and form in the first matching browser language (German or English). A saved choice takes precedence.

Login and password at `/anmelden`. The session (`kc_zugang2` cookie, 30 days) is signed with the admin password and the account’s password hash: a new password or switching off “active” ends all sessions for that account. At most ten failed attempts per address per minute. Acknowledgement of the [privacy notices (Volume 2)](band2.en.md#docs-web-de-datenschutz--kenntnisnahme-bei-der-anmeldung) is stored once per version (`hinweise` field on the account: page checksum, date). The checkbox appears only after a correct login and password (response 409), and only while the current version remains unconfirmed; an incorrect password reveals none of this.

<a id="docs-web-de-zugaenge--gemeinsam-im-kurs-arbeiten"></a>

### 2. Work together in a class

The teacher leads the class project. Class accounts (individuals or group logins) are **members**: each group creates and computes its own variants. Other groups see them only after sharing and can then copy them. The teacher sees all variants and runs.

<a id="docs-web-de-zugaenge--getrennte-abgaben"></a>

### 3. Separate submissions

**Share** the template project with the class accounts (selection or everyone). Each person creates their own copy through **My work → Copy as own project** and leads it. Alternatively, the admin creates individual projects and assigns a lead for each copy.

<a id="docs-web-de-zugaenge--szenarien-sichern-und-zurückholen"></a>

### 7. Backing up and retrieving scenarios

| Occasion                                              | Procedure                                                                                                                         |
|-------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------|
| Pass on or store a variant’s current state externally | Select project and variant, open **Scenario → Export** and save the JSON file                                                     |
| Resume earlier editing                                | Open **Scenario → Use saved version as new copy → Load own versions**, select a state and **Create** under a new name             |
| Remove an old variant from the work overview          | **Scenario → Archive**. The variant remains in the **Archive** and can be retrieved there with **Restore**                        |
| Restore operation after storage failure               | Back up project data including site package and history, profiles, private access register and required jobs on a separate medium |

The JSON file from **Export** contains scenario data. A complete backup also needs the base model and, where applicable, the site data referenced by the project. In the MOF-sapflow data directory, variants are under `projekte/mof_sapflow/varianten/` and local history under `varianten/.verlauf/`. When restoring an earlier version, KlimaCheck checks the saved checksum and creates a new variant. Earlier states are available to creators and the admin. [Scenario backup and restoration](#docs-web-de-betriebsanleitung--frühere-szenariostände-sichern-und-wiederverwenden)

<a id="docs-web-de-zugaenge--wenn-ein-projekt-ein-szenario-oder-eine-aktion-fehlt"></a>

### When a project, scenario or action is missing

| Observation                                      | Check first                                                                                                  |
|--------------------------------------------------|--------------------------------------------------------------------------------------------------------------|
| Project missing for the intended login           | Listed under **Members** or **Sharing** in the project? **Member of** on the Users tab shows the projects    |
| Scenario menu shows only **Baseline**            | The project is shared with the login. For own work, use **My work → Copy as own project** or add as a member |
| A member does not see all variants               | **Variants (transition)** column in the members table                                                        |
| Measures, computing or export missing            | Check **Role**, **Guest** and relationship to the project. **View as** provides a read-only check            |
| An earlier scenario missing from the active list | Check **Archive** in scenario selection                                                                      |

<div id="docs-web-de-betriebsanleitung--anfang">

</div>

<a id="docs-web-de-betriebsanleitung--betrieb-eigene-arbeiten-referenzen-und-ergebnisse"></a>

# Operation: your work, references and results

This guide covers use with an account consisting of a username and password (access model 3 since 14 December 2026: project lead, members, sharing).

<a id="docs-web-de-betriebsanleitung--zugang-profil-und-projekt-erkennen"></a>

## Identify your account, profile and project

After signing in, check your account and profile in the header. A group account gives everyone in the group the same workspace. Use **Sign out** to switch to the intended account. Your administrator creates the account, assigns its profile and provides the password.

Your **profile** determines which tools and views you can use. Your **role in the project** (lead, member, shared) determines where you can use them. **Level** (Simple, Teaching, Research) determines how much you can set; it appears only when your account has more than one level. Guest accounts and the administrator’s **View as** preview provide read-only access.

| Group in the project menu       | What you can do                                                                                                                                                                                                  |
|---------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **My projects**                 | Projects you lead: open the project, see its scenarios and runs, and model or simulate as allowed by your profile. Project leads with editing permission and a highest level above Simple can edit the baseline. |
| **Member of**                   | View the baseline, your own and shared variants and their finished runs. Create, edit and share your own variants. With simulation permission, you can run your own variants and the baseline at any level.      |
| **Shared projects (read-only)** | View `ist` and finished baseline runs. With editing permission you can create your own project from it in **My work**.                                                                                           |
| **Archive**                     | Select archived projects manually if you have access. Administrators manage the project archive.                                                                                                                 |

<a id="docs-web-de-betriebsanleitung--mit-einer-eigenen-kopie-beginnen"></a>

## Start with your own copy

1.  Reuse an existing project of your own for the assignment if you have one. Otherwise select an available template and enter a descriptive title under **My work → Copy as own project**. The project uses the site’s base model, plans and weather data. Create scenarios and runs within the new project.
2.  Under **Scenario**, select the starting point in **Copy from**. Enter a new name of up to 24 lowercase letters, digits or underscores, a type, and at least one tag. **Create** makes an editable scenario if you have permission. Interventions are saved automatically. Use **Save** for **Description** and **Learning objective**.
3.  **My work** lists your own active scenarios and runs in projects you own. Open work in an assigned project through the project menu. The actions in **My work** lead to scenario import, JSON export, results or the case recipe. **Results as ZIP** appears when an archive is available and your profile allows exporting.

A scenario contains a model state and its interventions. A case recipe also records the weather, time window, simulation mode and output for a particular run. Results belong to that case. If the scenario changes, create a new case recipe to compare the updated model.

<a id="docs-web-de-betriebsanleitung--gemeinsam-an-einem-zugewiesenen-szenario-arbeiten"></a>

## Work together on an assigned scenario

Open the assigned project and the scenario that your group may edit. Check the account in the header. Changes to the shared original are then visible to other accounts with access. Agree who will make which changes and record the state in the description and learning objective.

For independent designs, create your own variants in the project as a member. You can view and copy variants shared with the project. Editing someone else’s variant requires an explicit editing assignment. With simulation permission, you can run the baseline and your own variants. The project lead or an administrator starts runs for variants owned by other members.

<a id="docs-web-de-betriebsanleitung--mehrere-wetterlagen-nachvollziehbar-vergleichen"></a>

## Compare several weather conditions reproducibly

Use the same scenario state and change the weather selection or date for each case. Record the purpose in the case form in the **Review** step and create a recipe for every set of settings; the form stays after saving. Several cases at once are created as a batch on the command line (`python3 -m klimacheck_web.batch anlegen`).

Check the saved recipes before starting. Later changes in the current form leave an existing recipe as saved. Compare available outputs under **Compare simulations**. A weather comparison answers a different question from the effect of an intervention. Record the changed settings, both case IDs and the local model time in your analysis.

<a id="docs-web-de-betriebsanleitung--frühere-szenariostände-sichern-und-wiederverwenden"></a>

## Save and reuse earlier scenario versions

Before editing an existing scenario file, the server saves its previous bytes with a checksum. If that backup fails, the change is not saved. **Scenario → Use the saved version as a new copy → Load own versions** displays the latest saved versions. Select one, enter a new name, type and tags, then select **Create**. The server checks the checksum. Restoring makes a new copy and preserves the original. Only the creator and administrators can access earlier versions. Old backup files are retained until removed explicitly.

**Export** downloads the current scenario as JSON. **Import** creates a personal variant with a new name, type and tags. A scenario export contains its interventions. Complete site packages and simulation results are separate.

Local versions protect against accidental edits. An operational backup also needs a separate storage device to cover disk failure. The administration and operator must back up projects, access and creator registries, profiles and jobs there. An external backup service is not set up automatically.

<a id="docs-web-de-betriebsanleitung--eine-rechnung-vorbereiten-und-ihre-eingaben-exportieren"></a>

## Prepare a simulation and export its inputs

Open **Plan a case** and check model, weather and simulation settings. The case recipe defines these inputs in advance. Saved recipes serve as templates for new cases. With the required profile permission, **Plan simulation → Download domain and model inputs** offers each export actually available.

| Download                | Contents and limits                                                                                                                                                            |
|-------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Domain for QGIS (.gpkg) | Frozen grid as cell polygons, domain outline, building and material codes, trees and plants, and material tables. Original CAD geometry that has been lost cannot be recovered |
| Domain (.nc)            | Site state after interventions with material assignments and spatial reference                                                                                                 |
| All model inputs (.nc)  | Prepared original inputs with checksums, recipe, weather and available forcing files. Simulation results are separate                                                          |

The export uses the state frozen at case build time. Later scenario edits are excluded. For LES, the input archive is complete once the dynamic forcing has been built. An old case with no saved domain cannot recover this export from current project data. Disabled downloads indicate an unavailable case state or a missing permission. See the [export contract (Volume 2)](band2.en.md#spec-modellexport--anfang).

Completed cases cannot be restarted or overwritten under the same name. For different settings, create a new case from a recipe or your own scenario copy. These operations leave any running simulation in progress.

<a id="docs-web-de-betriebsanleitung--ordnung-halten"></a>

## Keep your work organised

Give the project a title that describes the question, such as “Schoolyard shade at the seating area”. Use short scenario names within the project, for example `tree_seating_area` or `lighter_paving`. Record assumptions and the question in the scenario description. In the case form, **Review** step, enter a purpose and tags. Add a **Note** to your run later to identify the comparison you submitted or record why you discarded a trial.

``` ablauf
Active overview | Keep the scenario and case IDs that support your comparison.
Archive | Archive discarded scenarios and inactive runs individually.
Restore | Open the relevant archive and restore the item you want to use again.
```

| What do you want to take out of the active view? | Where to find it again and what stays available                                                                                                                                                               |
|--------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Your scenario                                    | Select **Scenario → Archive**. To return it to the active list, select it under **Archive** in the scenario menu and choose **Restore**. The base model and runs are retained.                                |
| Your inactive run                                | Find it by case ID under **Plan simulation → Simulations of this site** and select **Archive**. Set **Overview** to **Archive** and select **Restore** beside the run. Queued and running cases are excluded. |
| Entire project                                   | An administrator archives the project. You can still select it under **Archive** while you have access.                                                                                                       |
| Earlier scenario version                         | Under **Scenario → Use the saved version as a new copy**, load one of your earlier versions and give the copy a new name.                                                                                     |

The run list offers **Active overview**, **Own work**, **Shared results**, **Archive** and **All visible**. Search by case ID, scenario, title or run note. **My work** shows your active items. To restore an item, use the relevant archive view.

A saved recipe, a built case and a run with output are different stages. The status in **My work** helps you distinguish an unused recipe or an aborted trial from a result. Archive a scenario and its runs separately. Archived scenarios still contribute to h_max and can affect the grid of new cases. Archiving changes the overview and keeps files, results, storage use and permissions in place. If files need to be removed, give the administrator the project and full case ID. Save any outputs you need first. The [Admin help (Volume 2)](band2.en.md#docs-web-de-adminhilfe--anfang) covers management of case folders.

<a id="docs-web-de-betriebsanleitung--neuigkeiten-nach-der-anmeldung"></a>

## Announcements after sign-in

Signed-in users receive the announcement after the interface loads, once for each publication and browser. If a dialog or drawing tool is open, use **News · new** to open it when ready. **Read · close** stores only the publication ID in the browser. **News** reopens the message. The server collects no readership statistics and sends no email. A shared browser uses one read marker for all its users. Clearing the website data makes the announcement appear again. Publishing leaves active sessions running.

<div id="docs-web-de-unterrichtsprofile--anfang">

</div>

<a id="docs-web-de-unterrichtsprofile--unterricht-vorbereiten"></a>

## Prepare a class

**Admin → Prepare a class** combines a project, level (Simple, Teaching or Research), learning path and existing accounts. Create a course profile or open an existing course. Select **Microclimate observations** and the **HumF** project. When HumF is in the catalogue, both selections are required for the HumF example setup. For an exercise without a new atmospheric simulation, the group can analyse existing results. **Plan and run cases** enables case planning within the learner account’s project permissions.

Under **Actions for each learning step**, individual buttons can be hidden for this course. **Check learning steps** lists outstanding requirements per action, such as a missing tree template, disabled case planning or missing observations. It uses the project access already granted and checks an assigned run pair. Review the wording of assignments separately. After saving, **Learning path preview** opens the path in admin mode. **View as learner** opens the assigned account’s read-only view. Learners use **Open learning path** with their own login.

The course lead is selected explicitly for each course profile. They see **Prepare a class** in the regular interface and can maintain their assigned courses. Changing the course project, assigning accounts and extending the tools or calculation rights reserved by the administrator require admin access. The course lead chooses baseline and plan runs, step tools and custom tasks in German and English under **Text for each step**. Leaving a field blank uses the original. **Restore original** resets the step. For **Planning the schoolyard**, the course lead can enable or disable the **Try it yourself** extension. The page checks each selection immediately. The baseline run must use the baseline scenario, the plan must use a variant shared with the project and every learner must be a member of the course project. The page explains rejected selections and does not save them. If the course lead also manages the course project, they can set maximum tree and building heights in the collapsed project height section and save them with **Save heights** (`POST /api/unterricht/hoehen`, default 30 m each). In a course the form takes all values from the baseline run and locks them for members. The project lead and admin are exempt. Both roles can open the observations view. The course lead can import observations into visible course projects they manage. [Planning the schoolyard: teacher’s guide](#docs-web-de-handreichung-schulhof--anfang)

<a id="docs-web-de-unterrichtsprofile--mikroklima-auf-der-spur"></a>

### Microclimate observations

Five steps connect a question, sensor records, a case recipe, a comparison and an explanation. For practice, **Observations and model → Use example series** creates an explicitly synthetic series at two open model cells in the selected project. Build or supply a baseline run with the appropriate date and time window. The group then uses the same procedure for field-practical data. The synthetic comparison demonstrates the workflow.

**Import observations** takes UTF-8 CSV with the header `sensor,lon_deg,lat_deg,height_m,quantity,unit,time,interval_s,value`. Coordinates use WGS84, height is in metres above ground and unit is `degC`. `tsurf` represents surface temperature with `height_m` set to zero. Provenance describes the target surface. `ta2m` represents air temperature, with model comparison available at two metres above ground. `time` is an ISO timestamp with offset, marking the end of the averaging window for means. `interval_s` is the duration in seconds. Use 3600 for hourly means or 1800 for half-hour means when the measurements match the standard LES output windows. Zero denotes an instantaneous observation. When both outputs exist, the duration of each observation selects its source file. Position and measurement height stay fixed for each sensor ID. The raw CSV, source, permission, receipt and processing are stored with SHA-256 under `KC_DATEN/projekte/<projekt>/beobachtungen/<kennung>/`.

For comparison, coordinates are projected into the stored core grid. The NetCDF time axis determines absolute model time. The comparison uses the nearest output within the selected tolerance and with the same averaging duration. For averages, it compares interval end times. The model value comes from the cell containing the sensor. The table lists both timestamps, their difference, observation, model value and model minus observation. The available fields are surface temperature and 2 m air temperature from LES. PALM references 2 m to the upward-facing model surface at that location. Check the target surface at the sensor when interpreting the result. Observations form a separate dataset. Measured weather series for [model forcing](#docs-web-de-anleitung--wetter-meteo-profil) are still selected under Weather.

The illustration maps sites A and B from the plan of a fictional campus to the PALM grid. The colours identify surfaces and shadow. The drawing was created with the built-in ImageGen tool. The three technical diagrams show sensor reference, UTC conversion and a synthetic comparison. They are reproducible with the [diagram script](belege/scripts/lernpfad_mikroklima_bilder.py).

<a id="docs-web-de-unterrichtsprofile--eigenen-lernpfad-zusammenstellen"></a>

## Assemble a learning path

Create, edit or import your own content under [**Admin → Learning paths** (Volume 2)](band2.en.md#docs-web-de-unterrichtsprofile--eigenständige-lernpfade). **Profiles → Assign learning path** connects a saved path to a project and, where required, a run pair.

**Profiles → Simulation assistant** controls the sequence and labels of the calculation forms. Set the available materials, trees, weather and calculation rights in the profile.

**Presentation → Map title** offers **Study area** and **Schoolyard**. The profile field is `darstellung.kartentitel` with `study_area` or `schoolyard`.

The optional configuration `darstellung.assistent` contains `titel`, `einleitung`, `schritte` (component, title, text, image) and `beschriftungen`. Profiles without this block use the default assistant.

<a id="docs-web-de-unterrichtsprofile--schwebender-lernpfad-für-den-bachelor-kurs"></a>

### Floating learning path for the bachelor’s course

The template **`bachelor_modellieren_2026`** connects satellite LST analysis and physical surface modelling within one class: hotspot and question → process hypothesis → one intervention → finding or prediction → conclusion and limits. Surface mode prescribes air and wind and provides no modelled air-cooling estimate. LES is outside the course path. See the teaching and model limitations in [SCIENCE](#science--anfang).

Each step of a new path can contain a task, **Expected result** and map actions. The bachelor’s course uses all five reasoning and documentation steps. The window is non-modal. Drag it by the header, minimise it, and resume with **Open learning path** in the application header. The map remains usable. Notes, current step and check marks are preserved when switching steps or reopening within the same page. They are local to the open page and do not survive a reload. **Download learning note** saves tasks, notes, self-checks and the latest map hints as local text. Check marks are for self-checking.

The case recipe assistant is fixed under **Plan simulation** and has no close button. Its map actions preserve current inputs. A new copy of the scenario is selected automatically. Clicking **Plan case** again retains the active edits. The path and case form use separate windows.

**Testing as admin.** Under **Admin → Learning paths → Learning path preview**, select a saved path profile and **Open preview**. **Assign learning path → Open preview** in the profile editor leads to the same view. The read-only preview uses the saved profile and associated project map. Learners open the path with **Open learning path** under their own accounts.

The comparison step offers only completed surface-mode cases of the selected project for the baseline and intervention. The mode, grid size, forcing and time reference are compared before opening the pair. The existing results view gives further guidance. Newly drawn ideas are not shown as already calculated variants. Without a run pair, record the expectation as an untested prediction. Learning path buttons do not start model runs.

**Admin → Profiles → Included profile template** copies the course as a new profile. An existing profile with the same ID is preserved. Choose **Save** to write the draft.

The included template starts with **no project access or calculation rights** and creates no user group. Assign an existing Marburg case first, then assign the profile to the chosen accounts. Setting up a group project and copying results are separate steps.

The optional field `darstellung.assistent.lernmodus` adds `abschluss` and `aktionen` per step to the existing text and image modules. Older profiles continue to work. **Load a web instance with the new profile validator before installing such a profile.** Older running processes do not recognise the extra keys. The versioned template alone does not change a local profile file.

<a id="docs-web-de-unterrichtsprofile--aktivieren-und-pflegen"></a>

## Enable and maintain profiles

<a id="docs-web-de-unterrichtsprofile--drei-stufen"></a>

### Three levels

Under **Profiles → Presentation → Highest level**, the teacher sets the highest level. **Switch to lower levels** lets users choose a lower level and move back. Higher levels include lower levels. The level is stored in `darstellung.ablauf` as `entdecken` (Simple), `unterricht` (Teaching) or `wissenschaft` (Research). The old value `wahl` means Research.

| Level    | Interface                                                                                                                                                                | Teacher or administrator preparation                                                                                    |
|----------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------|
| Research | Full case form with LES. Inspect model, weather, calculation and output.                                                                                                 | Select appropriate projects and data and allow the relevant parameters.                                                 |
| Teaching | Surface mode only. Day, weather, surroundings, series, OpenData and materials follow permissions. View the study area, test interventions and compare baseline and plan. | Copy a profile and select its question, templates, weather and editable parameters.                                     |
| Simple   | Surface mode only. Area, scenario and design tools, with other inputs fixed and explained briefly.                                                                       | Assign exactly one demonstration courtyard or project, allow a few tools and materials and set weather and calculation. |

Courses retain their own level switching. A course with one level has no selector.

The supplied configuration also contains `wissenschaft` and `entdecken` templates. Existing local files are preserved. Copy a profile and set the workflow there. The Simple template starts **without project access**, so assign a demonstration courtyard before using it. For this template, allow pavement and trees, a few materials and fixed tree parameters. Omit technical rights such as diagnostics, project management and weather editing. Prepare the baseline and planned comparison runs before the class. New ideas require a calculation to obtain temperature results.

The mode selector lists **Surface simulation first, LES second**. Simple and Teaching use surface mode exclusively. LES is removed from selectors and rejected at the API. For this teaching profile, effective mode is surface and the ensemble ID is set to zero. Existing cases and running processes retain their settings.

The workflow cards use the existing illustrations and link to the courtyard map and results view. The first intervention on the baseline creates a separate `meine_idee…` variant. The baseline is preserved. Presentation changes grant no permissions. The form retains a fixed workflow and the API applies its checks to modified requests as well.

A Research profile can allow editable values and calculation rights. RANS, the Expert choice and detailed PALM parameters also require [PALM expert permission on the account (German) (Volume 2)](band2.en.md#docs-web-de-zugaenge--verwaltung).

<div id="docs-web-de-handreichung-schulhof--anfang">

</div>

<a id="docs-web-de-handreichung-schulhof--handreichung-lernpfad-schulhof-planen"></a>

# Teacher’s guide: learning path “Planning the schoolyard”

Version 0.3.0-rc. For teachers. [User manual](#docs-web-de-anleitung--anfang) · [Course setup and permissions](#docs-web-de-unterrichtsprofile--unterricht-vorbereiten).

<a id="docs-web-de-handreichung-schulhof--ziel"></a>

## Goal

The learners compare a hot summer day in the schoolyard as it is today (the **baseline**) with a plan by the teacher. They check a guess of their own at two places: a sunny one and a shady one. They learn that a model is a calculation under assumptions, not a measurement. The learning path runs at the **Simple** level: the learners design and compare; they do not set the day, the weather or calculation values.

<a id="docs-web-de-handreichung-schulhof--ablauf-in-90-minuten"></a>

## Sequence in 90 minutes

| Time   | Step                        | What the group does                                    |
|--------|-----------------------------|--------------------------------------------------------|
| 15 min | 1 Two places, 2 Guess       | choose a sunny and a shady place, write down the guess |
| 15 min | 3 The day today (baseline)  | read the values over the day at both places            |
| 15 min | 4 The teacher’s plan        | look at what the plan changes                          |
| 20 min | 5 Compare baseline and plan | same time, same places, note the unit                  |
| 15 min | 6 Your answer               | check the guess, name two limits of the model          |
| 10 min | Closing                     | put the groups’ results side by side                   |

Steps 1 to 6 are the required part. Both calculations are finished beforehand; no calculation starts during the lesson. Without steps 7 to 9 the learning path is complete.

**Try it yourself (steps 7 to 9, optional).** The group creates an idea of its own and first changes only one thing, computes it and compares it with the baseline and with the plan. This is only worth it if the calculation fits into the lesson. Check this beforehand with a test run of your own. Per account, at most one calculation waits or runs.

<a id="docs-web-de-handreichung-schulhof--vorbereitung"></a>

## Preparation

1.  **Check the maximum heights:** on **Prepare a class**, **Maximum heights in the project** shows the highest height for trees and for buildings, 30 m each without a setting. The groups set nothing higher. The values also decide the grid of the calculation: the surface calculation sets up the grid for the larger of the two values; only a taller building in the baseline raises it further. So set the values **before** you compute the baseline and the plan. If the selected baseline run was built lower than these values, the page names both heights: taller ideas cannot be compared with it. You can still save.
2.  **Compute two runs:** the baseline and the plan, both as surface calculations (the air is prescribed) with the same day, the same weather, the same grid and **the same maximum heights**. If you change the heights later, compute the baseline and the plan again.
3.  **Share the plan:** in the plan’s variant, switch on **Share with the project**. Otherwise the groups do not see it.
4.  **Set up the course:** the administration creates the course, project, course lead and accounts. On **Prepare a class**, the course lead chooses the baseline run, the plan run, the tools for step 7, texts of their own per step and whether “Try it yourself” is offered. The page reports unsuitable runs at once with the reason and does not save them.
5.  **One account per small group**, without real names, for example “gruppe1”. Each account must be a member of the course project.

KlimaCheck always computes the groups’ ideas with the day, weather and calculation values of the baseline run; the form shows these values locked. With the same maximum heights every allowed idea fits the grid of the baseline. If the baseline was computed with smaller heights and an idea is higher, the calculation does not start; the page then says that the baseline must be computed again. You as project lead compute without this takeover and without a height limit.

Notes and progress stay in the group’s browser tab for the session and are still available there after reloading. They are not sent to the server. The notes can be downloaded for later use.

<a id="docs-web-de-handreichung-schulhof--häufige-fehldeutungen"></a>

## Common misreadings

- **A radiant temperature of 60 °C** does not mean that the air or a person is 60 °C warm. It sums up how much sun and heat from the surfaces around arrives.
- **Grey areas** have no value. They are not cool.
- **UTCI** is the felt load in °C, not a thermometer reading.
- **Air and wind** are prescribed. The model mainly shows sun, shade and ground.
- **The difference at one place** does not hold for the whole schoolyard.

These hints are also in the learning path, each at the matching step.

<a id="docs-web-de-handreichung-schulhof--grenzen"></a>

## Limits

- A simulated day gives model values under prescribed conditions. To isolate the effect of an intervention, keep the other conditions the same. You can also investigate different starting soil temperatures. Record the initial values you chose. The page checks selected forcing, spatial, grid and timing settings. The run reports record soil initialisation.
- If an idea was changed after the calculation, the result belongs to an earlier version. The page says so.
- The surface calculation does not compute airflow. It does not show effects through the wind, such as ventilation.

<div id="docs-web-de-anleitung--anfang">

</div>

<a id="docs-web-de-anleitung--klimacheck-web-anleitung"></a>

# KlimaCheck Web – User manual

Version 0.3.0-rc.

English edition of the [German manual](#docs-web-de-anleitung--anfang), based on the 24 December 2026 edition for version 0.2.0 and subsequently updated section by section for the development of 0.3. [STATE](belege/STATE.md) records the scope of the individual reviews. See the [Quick guide](#docs-web-de-kurzanleitung--anfang) for an overview. The [software status](belege/STATE.md) gives the technical status and tests. The [tools list (Volume 2)](band2.en.md#docs-werkzeuge--anfang) gives the commands for all scripts. The [LES daily cycle method (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--anfang) explains the scientific basis of the LES setup.

<a id="docs-web-de-anleitung--zweck-und-grenzen"></a>

## 1. Purpose and limitations

KlimaCheck uses the PALM urban climate model to compare existing conditions with changes such as extra shade or a different surface material ([Maronga et al. 2020](#lit_maronga2020)). A scenario combines a base model with interventions. To run a simulation, a case recipe also specifies the weather, time window, simulation mode and output.

Compare scenarios under the same model conditions. A run can use an idealised day or an available weather series. The outputs are model results. Conclusions about an actual site also depend on the input quality and a suitable comparison with measurements.

<a id="docs-web-de-anleitung--start"></a>

## 2. Getting started

Open your KlimaCheck instance in the browser. For a personal or group account, sign in with your login and password. Without signing in, KlimaCheck only shows the sign-in page. Check your account and profile in the header. Select a project under **Study area** or **Schoolyard**. The [quick guide](#docs-web-de-kurzanleitung--anfang) takes you through a baseline and scenario comparison. [Projects, sharing and your work](#docs-web-de-betriebsanleitung--anfang) explains what appears in the project menu.

<a id="docs-web-de-anleitung--aufbau-der-oberfläche"></a>

## 3. Interface layout

- The header shows your account and profile. **Help**, **Tools** and **News** are grouped together, followed by administration and language and account controls. The language selection applies to the whole interface, including the simulation assistant; on the main page it switches language without reloading. The embedded assistant has no additional language selector. The work actions sit below: **My work** opens your personal overview when available. In the same group, **Compute idea** (Simple) or **Plan a case** (from Teaching) opens the case form in **Plan simulation** when you can start simulations in the project. **Open learning path** opens your assignment when a path is available. Your account determines which actions appear. The display group contains **Level** and **Help buttons**. **Level** selects Simple, Teaching or Research; it appears only when your account has more than one level.
- In **Study area** or **Schoolyard** on the left, choose a project and scenario. Expand **Scenario** or **Interventions**. **View** chooses which input the map shows: material, soil profiles, provenance, unassigned surfaces or building height. Results are on the right under **Results**. Use the project creation actions available to your account.
- In the centre, open **Plan simulation** for weather, settings and runs. Collapsing the column preserves your inputs. Messages appear at the bottom of the page.
- In **Results** on the right, choose a run, time averages, colour scale and time. The three tabs below are **Selected simulation**, **Compare simulations** and **Compare interventions**, in that order. The selected simulation tab initially shows perceived heat (UTCI, with PT as an option), mean radiant temperature T_mrt and surface temperature. Compare simulations shows A against B. Compare interventions shows the difference between each variant and the baseline. All three tabs have the **Daily cycle** panel with the measurement points. In the default panel order, the simulation comparison places it below the means table and above the maps. Use Ctrl + mouse wheel or the buttons at the top right (−, +, ⟲) to zoom any result map. Move around with the scrollbars. **⤢** opens a floating window over the page. Drag the title bar to move it or the lower right corner to resize it. Use ✕ or Esc to return the map to the page. When several windows are open (for example A, B and A − B), hovering over one places a circle at the same relative image position in maps with approximately the same aspect ratio. The pointer does not check whether the maps show the same geographical location; their spatial reference determines that. Redrawing the same map, for example after setting a measurement point or changing the time, preserves zoom, map position and open windows. A different map or map title can have its own window state.

**Display and permissions.** Your profile controls tools, simulation settings and views. Your role in the project (lead, member, shared) determines where you can make changes. Tools such as new buildings and demolition can also be available at the Simple level.

**Levels.** The level determines how much you can set. Higher levels include the lower ones.

| Level    | What you do                                                                                                                                                                                             | Computation                              |
|----------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------|
| Simple   | Choose the area and scenario and design them with tools and materials; compare with the existing-state run. Day, weather, margin and computation values are fixed and shown as a short text in the form | surface run only                         |
| Teaching | also choose day, weather (ideal day or measurement series) and surroundings; your own measurement series, open data, materials and learning paths as your rights allow                                  | surface run only                         |
| Research | additional technical settings and LES (large-eddy simulation: it computes the air flow itself); PALM parameters and experimental RANS require separate expert access on the account                     | surface and LES; RANS with expert access |

The surface run prescribes air and wind and computes radiation, surfaces and soil. The administration sets the highest level on your account. If you may switch, choose a lower level at the top and switch back again. The browser remembers your choice; if it is no longer allowed, the highest allowed level applies. The choice only changes the view: the server checks what you may save, build and start against your highest level. Results of existing LES runs remain visible at every level, as far as you may see the run.

RANS is a separate experimental workflow. Both RANS and custom PALM parameters require Research and PALM expert access granted to the account; Research alone does not grant that access. [RANS workflow (Volume 2)](band2.en.md#docs-palm-experten-referenzfaelle--experimenteller-rans-rechenweg)

The genus selector uses botanical names at Research. Simple and Teaching add the name in the selected language where the catalogue provides it. Custom tree template names are preserved. Automatically added field help buttons and long explanations appear from Teaching. The i buttons next to result quantities and the level selector are also available at Simple; the explanation window shows the title and diagram there. Use **Help buttons** at the top to hide or show the i buttons together. The browser remembers this choice.

Expert result quantities and spatial sections appear only at Research, where permitted and available. **Tools** and the executed commands additionally require the diagnosis right. **Log** in the run list appears from Teaching with that right.

**Collapse and expand columns.** The **Plan simulation** column starts collapsed on your first visit. Use **Collapse** to reduce a column to its narrow handle. Click the handle with the column name to expand it again. The remaining columns use the available width. For example, you can keep just the editing map open to trace a plan. At least one column is always visible. Drag a column divider to adjust the widths. On narrow screens the sections are stacked, so there is no sideways width control. In a side-by-side layout, widths can also be adjusted with **Plan simulation** collapsed. Double-clicking a divider resets the width saved for that divider in the current column combination. The browser remembers which columns are open and stores widths separately for each combination of open columns.

**Zoom in the Study area.** Use **+** and **−** above the map or Ctrl + mouse wheel to zoom up to 800 %, centred on the pointer. **Fit entire area** shows the whole area again. Use the scrollbars or mouse wheel to move the map. As you zoom in, the server supplies higher-resolution plan images up to 16 pixels per cell.

<a id="docs-web-de-anleitung--standorte"></a>

## 4. Sites

A **site** provides the base model for terrain, buildings, surfaces and vegetation. A **project** uses its own or an existing base model and holds its own scenarios and runs. The projects shown depend on your account. A project copied from a shared template uses the same site, with its own scenarios and cases. [Site package (Volume 2)](band2.en.md#spec-standortpaket--anfang)

Use **View** to switch, for example, among material, provenance and building height. Provenance indicates whether a value was checked or specified, assigned automatically, or supplied as a fallback. The case builder can include modelled surroundings and a simulation buffer. Use the same analysis area in both runs when comparing an intervention.

Material colours for asphalt, granite, concrete, planting beds, grass and gravel follow the Liebig legend. Package surfaces without a catalogue assignment use grey, grass green, water blue or brown for bare soil, depending on their surface type, with a slight variation in brightness by material code. Water, bare soil and other catalogue materials retain their previous colours. The legend continues to list each material separately. Colours affect the display, not the physical material properties.

For digitising, choose **Material – contrast**. Stronger hues and different lightness levels help distinguish surfaces with similar names. Within a model, a material code keeps its colour across scenarios, even when more materials are added. The map, legend and surroundings overview use the same colours. Contrast colours do not indicate physical similarity; use the material name in the legend and the map query to identify a surface.

<a id="docs-web-de-anleitung--standort-aus-offenen-daten-anlegen"></a>

### Create a site from open data

The import is available to administrators and accounts with project management and modelling permissions. In projects under **Member of**, edit shared surveys with the tools your profile permits.

Under **Model building → Import open data**, choose Hesse or North Rhine-Westphalia. Enter the centre in WGS84 coordinates. The width and length in metres define the area to evaluate. KlimaCheck fetches the source data, checks the package and opens the import basis for the new project. Review its buildings, surface materials and data sources before preparing a simulation. The regional adapter imports DGM1 elevations for the study area and mapped surroundings. Pointer values show them as **Terrain height above NHN**.

Buildings and building parts use their own height attributes or a height derived from their own surfaces. A missing part height is not replaced by the parent building’s height. Footprints are two-dimensional projections and should be reviewed together with the heights. [Building geometry and limitations (German) (Volume 2)](band2.en.md#docs-opendata-abruf--gebäudegrundrisse-und-gebäudeteile)

**Model building → Open data import** shows the rasterised study area dimensions, the baseline area assigned to default paving and the download status for each layer. An empty response, a failed download and a dataset whose completeness could not be verified have separate statuses. **Show unassigned surfaces** highlights ground cells with the default surface in orange for the selected scenario. The legend reports their area. You can also choose **View → Unassigned surfaces**. Once you assign a surface, those cells drop out of this view and appear as **Specified in the scenario** under **Provenance**. This is a model assignment. [Sources and modelling assumptions (Volume 2)](band2.en.md#docs-opendata-abruf--anfang)

Open **Imported features** to display OSM or ALKIS areas and tree points in the study area. In an editable scenario, choose a layer and select a feature on the map or in the list. The fields appear below the selected feature. For areas, choose **Surface material** or **Soil profile**. Assigning a surface material affects open ground and preserves buildings, 3D vegetation and the existing soil assignment. PALM uses no soil type for water surfaces. Use **Soil profile** to change the subsoil of land cells. KlimaCheck saves the geometry and source identifier.

For study areas around Cologne, the importer queries the municipal tree inventory as an optional source. Select **Imported features → Tree inventory** to view the city-managed tree points within the study area. Height, crown diameter and stem diameter are available when supplied by the inventory. For a matching genus, the KlimaCheck library and the PALM genus table supply defaults for missing dimensions and LAI. Use the **Crown model** with height, crown base height, radius and density for an unrecognised genus. You can also explicitly select a suitable PALM genus or **Default** to fill missing values. Add trees without a source point under **Interventions** or upload a georeferenced template. Assigning the same source point again updates the model tree in the scenario.

For a tree without an inventory point, choose **Model building → Map PALM tree from surface model** in an editable scenario. Drag from the trunk to the crown edge. The preview shows the estimated height from surface elevation minus terrain elevation and the diameter of the circle. The circle must lie entirely within the study area, with the trunk position outside buildings. Choose the genus and select **Add PALM tree**. You can turn on the aerial image as a drawing guide. The tool is available when the open data import included a complete DOM1 raster.

The automatic version appears as **Import basis**. In **Scenario**, make an editable copy and review automatic assignments, open surfaces, soil profiles and trees. The interface shows the remaining area that uses the default surface material. Under **Model building**, choose **Confirm as existing conditions** when you accept the mapped version. You can then copy it as the starting point for interventions. Changes to the mapping require a fresh confirmation. The ZIP includes the date and checksum of the valid confirmation.

<a id="docs-web-de-anleitung--modellbau"></a>

### Build the model

This example takes an open data site through to a confirmed model of existing conditions. In **Model building**, the flowchart links directly to the site data, mapping, the review of existing conditions and the simulation assistant. When the section opens, **Site data** is highlighted. Selecting a stage moves the highlight.

``` ablauf
Open data import | Check source status and automatic assignments on the import baseline.
Editable copy | Assign surfaces, soil profiles and trees using imported data or your own GeoPackage.
Check existing conditions | Review unassigned surfaces, buildings and vegetation on the map. Confirm the checked baseline.
Plan a simulation | Use the confirmed baseline or an intervention scenario derived from it to prepare the case recipe.
```

1.  **Start from the import basis.** Review the terrain, buildings and automatic surface assignments. In **Scenario**, make an editable copy such as `existing_conditions`.
2.  **Display a mapping template.** Open **Imported features**. Select **Tree inventory** if the open data import supplied this layer. Use **Load GeoPackage** to add your own source. After upload, the layer displays its geometry and pre-fills available model values when you select a feature. An inventory point marks a stem position for mapping. The crown appears when you add the point to the scenario as a model tree.
3.  **Add a tree.** Select the point and review its suggested dimensions. Choose **Add PALM tree** for a matching genus or **Add tree** for the crown model with height, crown base height, radius and density. Switch to the **Material** view to check the crown outline. The saved tree appears under **Interventions in this scenario**. For an area, use **Assign surface material** or **Assign soil profile**. The **Provenance** and **Soil profiles** views show these assignments on the map. To remove an incorrect assignment, select the assignment type at the feature and choose **Clear assignment**. Its geometry remains available as a template.
4.  **Save existing conditions.** Check the remaining default surfaces in **Unassigned surfaces**. In **Model building**, choose **Confirm as existing conditions**. In **Scenario**, select **Download model package with source data**. Make a copy of the confirmed version when you start a proposed intervention.
5.  **Plan a simulation.** Select the existing conditions or your preferred scenario on the map. Under **Model building → Plan a simulation**, open the **Model** step in the simulation assistant. It shows the selected scenario and its confirmation status for open data sites. Choose the weather and simulation settings for the case recipe.

<a id="docs-web-de-anleitung--eigene-geodaten-laden"></a>

### Load your own geodata

Automatic downloads use a selected set of reliable public sources. Add further municipal and project-specific datasets as templates to refine the base map with local data.

1.  Open a project you own with a real-world location. Select **Model building → Imported features → Load GeoPackage** and choose the georeferenced `.gpkg` file. Extract it first if it was downloaded in a ZIP file. Record the provider, data date and licence under **Source details**.
2.  KlimaCheck reprojects the layers to the site map and clips them to the study area. Choose a layer and then a tree or area. Lines serve as drawing references. The importer identifies layers with a missing coordinate reference system or no usable coverage.
3.  Complete the values at the selected feature and confirm the assignment there. For areas, KlimaCheck recognises system catalogue entries in `boden_code` and soil types 0–6 in `boden_typ`. Any `boden_ref` must match the catalogue surface. Package materials and unknown codes are not automatically mapped to system surfaces with the same number. Tree layers can include `hoehe_m`, `kronenansatz_m`, `kronenradius_m` or `kronendurchmesser_m`, and `dichteklasse`. The saved intervention retains the source feature identifier.

Field names are read without regard to case. Surface material and soil type remain separate choices; `boden_typ` 0 uses the material default. Uploading the same file bytes again retains the stored template and its first provenance record.

Subtracting a digital terrain model from a digital surface model gives above-ground object heights. Check tree crowns against aerial imagery and building footprints. Differences in acquisition dates can reflect changes in the trees. Record the source of derived heights in the template.

Under **Scenario → Download model package with source data**, the ZIP contains the edited model as NetCDF, scenario JSON, baseline site package and available source files, including uploaded GeoPackages. `PRUEFSUMMEN.sha256` records every file’s SHA‑256 digest. Run `sha256sum --check PRUEFSUMMEN.sha256` in the extracted folder to verify them.

<a id="docs-web-de-anleitung--bezugsquellen-für-geodaten"></a>

### Geodata sources

| Area                                       | Data and access                                                                                                                                                                                                                                                                                                                                                                                                                      |
|--------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Hesse, Frankfurt am Main**               | Tree positions, species, height, crown diameter and planting year. The portal offers a CSV download. Ask the provider for a georeferenced file for the map. [Tree inventory](https://offenedaten.frankfurt.de/dcat/dataset/de-he-frankfurtam-baumkataster_op.html)                                                                                                                                                                   |
| **Hesse, Marburg**                         | The municipal green spaces office handles inquiries about extracts for project areas. [Municipal green spaces office](https://verwaltungsportal.hessen.de/behoerde?org_id=L100001_360250916)                                                                                                                                                                                                                                         |
| **Hesse, Bad Nauheim**                     | The municipal web map shows individual fruit trees in public orchards. Ask the city for a data extract. [Bad Nauheim orchards](https://www.bad-nauheim.de/streuobstwiesen)                                                                                                                                                                                                                                                           |
| **Hesse, Rhine-Main and Nidda**            | The public map shows orchard areas and fruit types. Authorised users can export CSV files. Nidda documents municipal orchards in its orchard strategy. [Rhine-Main inventory](https://mapview.region-frankfurt.de/maps/resources/apps/streuobstkataster/info.html) · [Nidda strategy](https://www.nidda.de/leben/infrastruktur/klima-umwelt-wasser/umwelt/streuobstwiesen/streuobst-konzept/)                                        |
| **Hesse, other municipalities**            | HLNUG offers mapped habitats, including recorded orchard areas, as shapefiles. The state survey provides surface elevations. [Habitat mapping and downloads](https://www.hlnug.de/themen/naturschutz/lebensraeume-und-biotopkartierungen/biotopkartierungen/hessische-lebensraum-und-biotopkartierung-hlbk-ab-2014) · [Surface models](https://hvbg.hessen.de/landesvermessung/geotopographie/3d-daten/digitale-oberflaechenmodelle) |
| **NRW, Cologne**                           | The municipal WFS covers city-managed trees. KlimaCheck queries it as an optional source within the coverage area. [Cologne tree inventory](https://www.govdata.de/suche/daten/baumkataster-stadt-koln?ids=71a1e8f4-59f9-446e-9c79-d894631e494f)                                                                                                                                                                                     |
| **NRW, Lower Rhine and Schwalmtal**        | Shared WFS including Viersen, Bedburg-Hau, Emmerich, Issum, Moers and Xanten. Schwalmtal publishes public fruit trees with stem and crown diameters. [Lower Rhine tree WFS](https://data.gov.de/suche/daten/baume-stadt-viersen) · [Schwalmtal fruit trees](https://data.gov.de/suche/daten/obstbaume-schwalmtalbb28f)                                                                                                               |
| **NRW, Dortmund and Münster**              | Dortmund offers several download formats for municipal trees. Münster documents data access in the open-data catalogue. [Dortmund](https://open-data.dortmund.de/explore/dataset/baumkataster/export/) · [Münster](https://www.govdata.de/suche/daten/digitales-baumkataster-munster?ids=a563b9ee-8564-471e-8c6e-449706fbc69f&ids=f312c8de-1c08-436a-8ee0-b27d740b9fa6)                                                              |
| **NRW, Wuppertal, Remscheid and Solingen** | Tree crowns and stem positions derived from remote sensing. The metadata link to GeoPackage downloads. [Wuppertal crowns](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-wuppertal) · [Remscheid and Solingen crowns](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-remscheid-und-solingen)                                                                     |
| **NRW, statewide**                         | The public orchard map shows areas. The normalised surface model gives above-ground object heights as GeoTIFF tiles. [Orchard map](https://streuobst.naturschutzinformationen.nrw.de/streuobst/de/karte) · [nDOM50 tiles](https://www.opengeodata.nrw.de/produkte/geobasis/hm/ndom50_tiff/ndom50_tiff/)                                                                                                                              |

If the provider offers a map or map service, ask for a GeoPackage export with a defined coordinate reference system for your project area. For tree data, specify whether you need tree height, crown diameter and crown base height.

Use the **Soil profile** tool to change the subsoil beneath an existing land surface. Building and water cells remain unchanged. When drawing a new surface, you can also select the **PALM soil profile beneath the surface**. **Keep the soil assignment** preserves an explicitly assigned standard soil type. PALM 25.10.1 provides six standard types: coarse, medium, medium fine, fine, very fine and organic. A selected standard type sets the hydraulic soil properties throughout the soil column and replaces a previous custom soil profile assignment. **Use the surface material’s default soil** returns the choice to the effective surface material’s soil. Map values show the effective soil type. Initial temperature and moisture are set in the case configuration.

The tool opens **View → Soil profiles**. Colours show the PALM classes over the surface map, and a dark square marks an explicitly assigned standard soil type, including one already stored in the site package. Buildings and water have no soil class in this view. The colours and numbers describe the PALM class; custom material profiles may contain additional layer values. Zoom in to see the type numbers in the cells. Pointer values show the type at any zoom level.

Where a saved surroundings overview is available, choose **Surroundings** or **−** at 100% to open it. It shows the imported surroundings and the outlined study area. Editing is available on the study area map. **Back to study area**, **+** and **Fit** return to the editable map. Changing the map view, selecting a mapping tool or choosing a layer under **Imported features** also returns to that map.

<a id="docs-web-de-anleitung--szenarien"></a>

## 5. Scenarios

- **Create from Teaching.** Select **Copy from** and provide a unique ID (1–24 characters, a–z, 0–9, underscore), type and at least one tag. `ist` or **Import basis** provides the starting point. A variant saves the interventions present when it is copied and your subsequent changes; later intervention changes to the source are not copied across.
- <a id="varianten"></a>**Variants in a project led by someone else.** With editing permission, members can create their own variants and copy visible scenarios. You see the baseline, your variants, variants shared with the project and explicitly assigned variants. You can edit your own variants and those explicitly assigned for editing. **Share with the project** lets other members view and copy your variant; sharing alone does not grant editing access. Taking sharing back preserves existing copies and explicit assignments. The project lead and administrators can also see the variants. With the appropriate profile permissions, the lead can manage all variants and runs in their project. Permanently deleting a run requires deletion permission and the exact case ID.
- **Baseline and shared model.** The tools add new interventions to variants rather than directly to `ist`. The material editor also allows administrators and project leads with the required permissions to edit baseline materials; this remains unavailable to project leads whose highest level is Simple. Variants use the shared base model with their saved interventions. Changes to this shared basis can affect new simulations of several variants. Cases that have already been built retain their frozen inputs. After changing the basis of a comparison, use matching baseline and variant runs again. For tracked baseline changes, the page shows a notice about existing variants or runs once per session and project.
- **Computing as a member.** With computation permission, you can run the baseline and your own variants. Sharing someone else’s variant or assigning it to you for editing does not by itself let you run it; make your own copy. Allowed computation modes also depend on your profile. At Simple, **Compute my idea** or **Compute baseline** saves the inputs and submits the simulation to the queue. The display then reports whether it is waiting, running or finished. Accounts whose highest permitted level is Simple can have at most one of their own simulations waiting or running. Merely switching the view to Simple does not impose this limit. Reloading the simple view displays an existing waiting or running simulation of your own again.
- <a id="hoehen"></a>**Maximum heights.** The project lead sets limits for trees and buildings; each defaults to 30 m. They apply to accounts whose highest level is Simple and to members whose highest level is Teaching. The highest permitted level determines this, rather than the selected view. For new or edited trees, the tree limit also applies to crown width. An existing dimension above its limit may be retained but not increased further. A new value above the limit produces a message naming the limit. Surface recipes for accounts whose highest level is Simple or Teaching use the larger project limit as the grid anchor unless a fixed value is specified. If the actual scene is taller, its height applies when building. The anchor alone therefore does not guarantee identical grids for arbitrary existing scenarios.
- **New idea at Simple.** Enter, for example, “Trees by the fence” under **Name of your idea**. Umlauts and spaces are allowed. Under **Start from**, choose the baseline or a visible variant and click **New idea**. You do not need to enter the type and tags yourself here.
- **Save and undo.** Interventions are saved automatically. Invalid inputs are rejected. **Undo last intervention** removes the last change. Use **Save** for **Description** and **Learning objective**.
- **Export and import.** With export permission, download the scenario as JSON. With appropriate permissions, project leads and administrators can import. Choose a project with the matching base model and supply the type and tags. If you leave the name blank, the interface takes the last part of the filename after the last underscore as the ID and converts it to lowercase. The ID must be valid and available. Interventions are checked before saving.
- **Archive and versions.** **Archive** removes a variant from the active group while retaining its files. Find it under **Archive** to restore it. Earlier saved versions are accessible to the creator, project lead and administrators. Select a version as the source for a new copy to continue from it. [Keep your work organised](#docs-web-de-betriebsanleitung--ordnung-halten)

<a id="docs-web-de-anleitung--projektkopie-mit-basismodell-und-allen-szenarien"></a>

### Project copy with base model and all scenarios

A **project copy** contains the baseline and all saved variants as an independent copy. It transfers a project between two KlimaCheck servers without simulations or calculation results.

1.  On the source server, select the project and click **Download project copy** under **Scenario**. As with the existing model package, this requires export permission and the project lead role or admin sign-in.
2.  On the destination server, click **Import** in the compact project action row below the site and scenario selectors. Select the ZIP and enter a new, available project identifier. Keep or change the title. Importing requires import and modelling permissions; admins may also import.
3.  Click **Import project copy**. The interface opens the new project’s baseline. Its variants appear in the scenario selector and can be edited and saved again.

The copy has its own base model even if the source project shared a base model with other projects. Existing domains are neither compared nor reused. Changes to the source and copy are independent. The importing account leads the new private project and owns its imported variants. Source accounts and access rights are not transferred.

The ZIP includes the site package, saved baseline, all current scenario files and available project inputs and provenance. Original inputs from a shared base are included when the exporting account also leads that base project or is an admin. Variants retain their interventions, descriptions, learning objectives, types and tags where available. Weather collections, calculation recipes, queues, PALM jobs and result directories are outside this exchange. To run a new calculation on the destination, select weather and calculation settings there.

<a id="docs-web-de-anleitung--maßnahmen-und-vegetation"></a>

## 6. Interventions and vegetation

Positions and dimensions use metres. With **Info** selected, clicking the map shows the coordinates, surface material and PALM type, building height, provenance, vegetation assigned to the cell and nearby trees, including where their values came from. Each tool shows its own input fields.

The material catalogue includes paving, asphalt, concrete, grass, sand, gravel and water, as well as **Tartan**, **artificial turf** and **clay court surfacing**. These are PALM surface types 13, 14 and 15, “tartan (sports)”, “artifical turf (sports)” and “clay (sports)” in `land_surface_model_mod.f90`. They use PALM’s surface parameters. The **i** button beside **Material** explains catalogue materials with their PALM defaults and catalogue overrides (albedo, thermal conductivity, volumetric heat capacity and LAI). The bar charts compare albedo and thermal effusivity √(λ·ρc). For sealed surfaces, the diagram shows the layer structure down to 2.93 m on an axis extending to 3 m. Custom material records show their stored model values. Sand uses the light PALM albedo type “desert, sandy” (0.43, catalogue field `palm_pars`, decision of 14 November 2026). See **Surface materials explained** in Help for the table. Changing the material affects non-building cells whose centres are within the selected area. The new cells are marked with provenance 1 (specified). Painting a sealed surface preserves the trunk cells of existing ground trees.

These quantities explain material differences; surface temperature and evaporation also depend on weather, water availability, layer structure and simulation mode. Initial soil moisture defaults to 0.25 m³/m³ per layer; custom recipe values take precedence and effective values are capped at saturation. Soil temperatures follow the selected soil source or custom settings; effective initial values and provenance appear in the case report.

**Limits for pavements.** On a pavement PALM allows only the evaporation of water lying on the surface, no evaporation from soil and plants (PALM `land_surface_model_mod.f90`, branch `pavement_surface`). PALM 25.10.1 cannot represent the layered heat budget and the moisture-dependent evaporation from the sub-base of unvegetated, partly permeable pavements at the same time. A change from pavement to open soil therefore changes evaporation and heat budget together; do not attribute such a difference to unsealing alone.

Below the tools, **Explanations** offers **i** buttons for surface materials, vegetation, trees, PALM trees, greenery and buildings. Each tool also has its own button beside the input fields. They open an explanation and a schematic diagram. See **Quantities and interventions explained** in Help.

Vegetation can be represented as cell vegetation, a parametric tree or a PALM tree and combined within a site. These are vegetation representations, not assignments to the Simple, Teaching and Research interface levels. Your profile determines which tools you may use. The editing format is independent of PALM. The shared adapter `core/klimacheck_core/vegetation.py` produces leaf area density (LAD) and branch area density (BAD) fields for PALM; it calls `palm_baum.py` and palm_csd for PALM trees and vegetation stands. Cell vegetation and parametric trees produce only LAD, without branch areas; their BAD remains zero.

| Representation  | Tool             | Inputs                                                    | Representation in PALM                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
|-----------------|------------------|-----------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Cell vegetation | Paint vegetation | Tree cells, hedge or remove, height and brush radius      | Legacy rule. Trees use LAD 1.0 m²/m³ from 40 % of the height upwards. Hedges use 2.0 m²/m³ from the ground to the top. These values are assumptions without measurements. If the package has its own hedge LAD raster, new hedges and those with changed height get their LAD after [Pocock et al. (2010)](#lit_pocock2010), class new hedge. Unchanged cells retain their values. Positive custom hedge LAD is distributed over whole layers, preserving the leaf area index; the interface shows the computed height. |
| Parametric tree | Tree             | Height, crown base height, crown radius and density class | Ellipsoid of revolution. The density class in the material catalogue supplies the assumed LAD.                                                                                                                                                                                                                                                                                                                                                                                                                          |
| PALM tree       | PALM tree        | Genus, optional height, crown diameter and LAI            | Tree generator in [palm_csd](#lit_palm_csd_25_10)                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

Vegetation stands already present in a package can supply height and leaf area index; the adapter uses palm_csd to compute an LAD profile, also without BAD. A package with resolved crown volumes instead supplies its density fields directly; additional tree generators require a separate scenario. See [resolved crown volumes](belege/spec/standortpaket.md).

**PALM tree.** PALM reads LAD and BAD from the static driver. The palm_csd generator constructs these fields from individual tree data: height, crown diameter, trunk diameter, crown shape (ellipsoid, cylinder, cone, inverted cone, paraboloid or inverted paraboloid) and LAI ([Heldens et al. 2020](#lit_heldens2020)). The vertical LAD profile follows [Lalic and Mihailovic 2004](#lit_lalic2004) and is normalised to the LAI. For vegetation covering an area, palm_csd also supports the profile from [Markkanen et al. 2003](#lit_markkanen2003). Missing values come, in order, from the intervention, the project tree library (literature values per genus in the materials database `core/klimacheck_core/materialdatenbank.json`), and the palm_csd defaults (`tree_defaults.csv`). The Berlin tree inventory supplies the default crown diameter, height and trunk diameter. LAI, crown ratio and profile parameters are marked “missing” in that source. The case report records provenance in `palm_baeume`, field `herkunft`. For crown shapes 2 to 6, KlimaCheck rounds the height to whole layers so that the crown ends at that height. The case report gives the entered and the computed height (`hoehe_gerechnet`). Where trees overlap, each cell takes the larger density. Foliage above a roof is written as PALM counts it above the roof. KlimaCheck loads the GPLv3 palm_csd generator from the PALM installation at run time.

**Rules for trees when saving.** A tree on the ground needs an open trunk cell: open soil, vegetation, a hedge, water or an open surface (gravel, fine gravel, pebbles, wood chips, clay). On a sealed surface (asphalt, concrete, paving, tartan, artificial turf) and inside buildings it is rejected; open the trunk cell first. The open data import makes one exception: if a tree stands on the merely assumed standard paving, exactly its trunk cell becomes open soil; the import result gives the number, the package lists each tree with its location. Mapped sealed surfaces or those taken from source data are not opened. **On the roof** makes a tree a roof tree: only on an intensive green roof, at most 10 m (limit of the woody plant class for intensive roof greening after [BuGG 2019](#lit_bugg2019_gehoelze)), height above the roof surface. Load capacity and wind anchoring are not checked. If you paint a sealed surface under existing trees, their trunk cells keep their ground; the message gives the number. Demolition removes roof trees; a roof with roof trees may become extensive or lose its greening only after the roof trees are removed. Older scenarios with such trees still load and compute; the case report lists them as a limitation. The map shows the computed crown, clipped at buildings; the map reading gives the computed top and crown base next to the entered dimensions. Only tree crowns are drawn as crowns; hedges, tree cells and stands remain cells. If the crowns cannot be computed, the map shows the circles as entered with the note “Crowns not computed; the circles as entered are shown.”; the server log gives the reason.

Parametric trees missing height, crown base height, crown radius or density class, such as an inventory entry without a crown base height, have dashed orange outlines; these values are not filled in automatically. Building a case requires complete trees or the **Skip trees with incomplete data** option. The case report lists the omitted trees. PALM trees instead use the tree-library and palm_csd defaults described above to fill in missing values.

<a id="docs-web-de-anleitung--schattendach"></a>

### Shade roof

In an editable scenario, select **Shade roof**, enter the underside height in metres above ground and draw a rectangle, polygon or circle. The ground below remains. Existing buildings are skipped; a subsequent new building replaces the roof in its footprint. Height **0** removes the shade roof inside the drawn area. The intervention is saved immediately and shown again after reloading. Blue roof cells mark the model, not computed shadows.

Choose an existing package roof construction or explicitly use **PALM bridge defaults**. The roof is opaque. Its underside is rounded up to the vertical model grid; the numerical body occupies one grid layer. This is not a physical material thickness. The build report records entered and computed underside/top. Permeable shade sails and electrical PV output are outside this scope. [Mapping and limitations](belege/docs/palm/schattendach.en.md).

<a id="docs-web-de-anleitung--gebäude-neubau-abriss-gebäude-ändern"></a>

### Buildings: add, demolish and edit

Open **Model building → Materials, profiles and buildings** to search the available definitions and inspect their values and sources. Admins and users granted **Edit custom materials and profiles** can adapt materials and soil, wall, roof and surface profiles or copy them as new materials. Saving a working copy does not change a model. An admin assigns this permission under **Administration → Profiles → Permissions**. Your role in the project still applies; guest accounts remain read-only.

Under **Library**, choose **Current materials**, read-only **System templates**, or **Custom materials and overrides**. A custom override takes precedence over its template. The name and **Based on: …** show this relationship. **Your changes from the template** compares values; it is not an error message. Names may be identical; stable IDs distinguish the entries internally. **Create / edit custom override** opens an editable copy. **Copy as a new material** creates an independent entry instead. The original database remains read-only in the editor, including for admins. Corrections to system templates require separate administrator maintenance with a reason and source evidence; a user report does not automatically change the template.

Custom edits require the material permission and the relevant project access. Admins and appropriately authorised project leaders may edit the library while the baseline is selected; this exception does not apply to a project leader whose highest level is Simple. Model assignments still require an editable scenario. Custom definitions belong to the installation’s shared material library. Select an entry, edit its properties and layers, provide a source for custom values and choose **Review changes and PALM values**. The preview shows the changes and the PALM input; building albedos also show the actual albedo type used. Missing values remain visible. Provide a reason and select **Save working copy**. This replaces the current working copy without creating a hash revision for every edit. Material hashes belong to the frozen simulation case. **Restore system template** removes the override; previously assigned snapshots retain their values.

**Assign this copy** activates area drawing or building selection. A soil profile retains the existing surface. Wall and roof profiles are assigned separately to an explicitly selected connected building group. **Edit buildings** offers height and type changes; **Draw / extend footprint** and **Remove building area** open the existing drawing tools. Select the group again if it changed after selection. Undo reverses the last intervention.

Later library edits do not update existing assignments. Previously assigned snapshots, old hash revisions and previously built cases retain their values. Teaching-profile restrictions on available materials still apply to system and model surfaces. Custom surfaces are also offered under **Interventions → Surface material** in the group **Own materials**, once per material with its latest saved state; this requires the right to edit custom materials or an unrestricted material selection. Custom materials that cannot be used yet appear there greyed out with the reason; if the account lacks a prerequisite, it is stated below the selection.

A new surface needs: name, area **Surface**, surface kind and the matching PALM type (the PALM pavement type for pavement). Pavement and vegetation additionally require a PALM soil type and either an assigned soil profile or a custom layer structure. The soil type is prefilled with 2 (catalogue assumption for soil below pavements) and can be changed. Water does not require a soil type or soil layers. Unsuitable soil profiles are greyed out and state the reason. After saving, the editor reports “Usable in the model: yes” or “no, missing: …”, preceded by whether this refers to the saved state or to the current inputs. Above the form it shows “Saved” or “Not saved”. Missing entries are marked red at the field, with the message below it. If a button is locked, the reason is shown next to it, for example when the account lacks the right to edit custom materials.

- **Add building.** Select a shape, then drag a rectangle or click the corners of a **polygon**. Double-click to close the polygon or press Esc to discard it. Set the height in metres and select the building type. You can also select wall and roof materials where the site package has its own material records, for example Steinmühle or Liebig. Cells whose centres lie inside the shape become building cells. Cell vegetation and ground trees whose trunk cells lie in the shape are removed. Existing building cells retain their greenery and roof trees; roof trees follow the new roof height. The intervention list gives the number of removed trees.
- **Demolish.** Draw an area. Building cells inside it are replaced with ground of the selected material.
- **Change building.** Specify height, type or material, then click a building. This edits the entire building group connected along cell edges, including parts with different heights or materials. A shared cell corner alone does not connect two groups. KlimaCheck also uses these groups for the building IDs in the PALM driver. A blank field keeps its existing value.
- **Building type** is PALM’s `building_type` 1–6 for residential or office buildings by construction period, defined in `urban_surface_mod.f90`. It determines wall construction, window fraction, albedo and indoor conditions where custom material records do not override these properties. The catalogue default is 5 (office, 1951–2000). Check the type and construction for the specific building.
- A new building or extension can raise the highest elevation and change the grid for new cases. The grid also depends on its height anchor and fixed computation settings (see [Height limits and grid anchor](#docs-web-de-anleitung--szenarien)). Built cases keep their grid. The run list marks a different h_max with “≠h_max”.
- The surface area tool also accepts rectangles and polygons. **Info** shows building height, type and material. The **i** button beside building type explains the effect of these properties.

<a id="docs-web-de-anleitung--fassaden--und-dachbegrünung"></a>

### Green facades and roofs

Use **Green facade** or **Green roof**, draw a rectangle over the buildings and specify the percentage covered. For a facade, choose all floors, the ground floor or the upper floors. For a roof, choose extensive greenery (shallow, LAI 2) or intensive greenery (roof garden, LAI 4). Both LAI values come from PALM. Set the percentage to 0 to remove the greenery. The map fills green roofs in green and outlines green facades in green. **Info** lists the fractions. In PALM, the `building_fraction` values per building column satisfy wall + window + greenery = 1. The custom building profile or the building type determines the window fraction. Facade greenery can cover at most 1 minus the window fraction. See [Greening (Volume 2)](band2.en.md#docs-palm-begruenung--anfang). PALM applies facade greenery to all walls of a column. A larger greening fraction produces an error during the case build. Roof greening must also fit within the area outside roof windows. Facade greening uses the greening type of the same building column: the intensive default (LAI 4) without an extensive roof assignment, or LAI 2 with an extensive roof assignment. PALM takes the soil values of the greenery only from the first building surface of each computing process. If there are only extensive roofs and no facade greenery, KlimaCheck therefore sets all buildings to extensive. If extensive roofs occur together with intensive roofs or facade greening, the case build and the run report point this out.

KlimaCheck checks windows before the run. PALM needs a transmissivity above 0, and albedo plus transmissivity must not exceed 1. Without a transmissivity of its own, the value of the building type applies (0.57 to 0.70). Without a window profile, the window inherits the wall albedo. The materials editor checks a given transmissivity when saving; the case build checks every set with the building types of the model. If a message appears, change the window profile or choose PALM windows.

<a id="docs-web-de-anleitung--schulhof-am-luftbild-kartieren"></a>

### Map a schoolyard from aerial imagery

1.  Under **Study area**, click **Blank** (blank project). Enter a project ID, a title, an optional short name and the centre of the schoolyard in WGS84 decimal degrees. The button appears for accounts with the required permissions. Enter latitude first and longitude second. You can use either a decimal point or a comma.
2.  Enter the full west–east width and south–north length in metres. The default is 100 × 100 m. Each side can range from 10 to 500 m in whole metres. KlimaCheck centres a 1 m grid on the point.
3.  Click **Create project**. KlimaCheck opens the **kartierung** mapping scenario and requests the official aerial image in the background. Services are configured for Hesse and North Rhine-Westphalia. A message beside the map reports missing coverage or an unavailable service. Toggle **Aerial image** and use **Opacity** to view the image and the grid together.
4.  Open **Interventions**. Use the available building, surface and tree tools to trace the schoolyard. The teaching profile determines which tools are available. Record the source or estimate for building heights and tree dimensions.
5.  Under **Model building**, open the **Schoolyard mapping guide**. Check the area, imagery source and mapped objects. Use **Download learning note** to save your observations and **Scenario → Export** to save the mapping variant as JSON.

The starting grid uses level terrain and short grass over medium soil as model defaults. Cells with these defaults carry a fallback marker. The imagery source appears below the map. KlimaCheck saves the mapping in the scenario. Projects created from personal logins belong to those logins and start with sharing set to **None**.

<a id="docs-web-de-anleitung--plan-als-vorlage"></a>

### Use a plan as a drawing guide

Place a georeferenced design, such as a planting, paving or construction plan, beneath the editing map and trace it. The plan is a **drawing guide**. The simulation uses the interventions saved in the scenario JSON.

To check the map or trace features, enable **Aerial image** above the map and set the **Opacity**. Creating a blank project enables it automatically. KlimaCheck requests the model grid area in the background, using the official imagery services for [Hesse](belege/site/gemeinsam/laender/he.json) and [North Rhine-Westphalia](belege/site/gemeinsam/laender/nrw.json). Imagery dates vary by service and location. The source appears below the map. Click the button again to hide the image. The service receives the coordinates of the requested area. The browser and server keep successfully loaded images in memory for up to a day and can reuse them. This does not archive imagery and provenance in the project.

The synthetic legacy courtyard and the fictional example schoolyard show a **Fictional map location** notice, and **Aerial image** is disabled. The coordinates serve as a reference for the model. Use **Choose overlay** to upload and display a GeoTIFF plan aligned with the model grid.

1.  **Georeference in QGIS** (Layer › Georeferencer). Load the plan or photo, place control points at distinct positions (building corners, ALKIS parcel boundaries or kerb corners) and choose the site’s target CRS (usually EPSG:25832). For an oblique photo or a folded plan, use Thin Plate Spline. Export a GeoTIFF. QGIS opens a georeferenced PDF (GeoPDF) without control points. Use Export › Save As › GeoTIFF to convert it.
2.  **Upload.** Open **Choose overlay** in **Study area**, click **Upload plan**, and choose the GeoTIFF. The server checks the CRS and location using a sample of model cell centres: at least one must fall within the plan’s rectangle. The coverage value describes this sample. It stores the file as `projekte/<p>/eingaben/planung/<name>.tif`, with `<name>.herkunft.json` (original name, time, checksum, CRS and overlap) and a line in `PRUEFSUMMEN.sha256`. Record the plan author and revision in `HERKUNFT.md` in the same directory. Provenance and checksums belong in the data Git repository; the GeoTIFF remains outside Git as a raster file in the data directory. A changed file with an existing name gets the suffix `<name>_2`, `_3` and so on. A file with the same checksum is stored once.
3.  **Display.** Open **Choose overlay**, select a **Saved plan**, and set **Opacity**. Choose **None** to hide the plan. The server resamples the plan onto the rotated model grid and reprojects plans in other CRSs. The trees, PALM trees and current polygon draw above it. The drawing guide appears on the editing map; the result maps show run data.
4.  **Trace.** Use the existing tools: click to place a PALM tree of the chosen genus, draw a polygon to set a surface material, or paint vegetation. Intervention checks distinguish ground trees from roof trees on intensive green roofs.

Plans belong to the base site and are visible in project copies. Uploading requires project leadership in the selected project and plan upload permission, or an admin account. Uploading from a project copy also adds the plan to the base site’s shared plan storage. Synthetic model sites without their own site folder use shared storage under `KC_DATEN/gemeinsam/standortplaene/`. Place control points in QGIS.

<a id="docs-web-de-anleitung--schatten-und-sonnenstunden"></a>

### Shade and sun hours

The basis for shade and sun hours is direct radiation from the PALM run (decision of 5 December 2026, [DECISIONS](belege/DECISIONS.md)). After the run they appear under **Results** as **Direct solar radiation (W/m²)**, **Direct sun (%)** and **Sunshine duration (h)** where the profile permits them. KlimaCheck derives the percentage and sun hours from the PALM values. The percentage uses the model domain’s radiation maximum at the selected output time; sun hours count time intervals according to the documented radiation criterion. The sun hours map shows the total over the last available window of up to 24 hours; the daily curve shows the running total. Origin and limits are listed in the [table of result quantities](#docs-web-de-anleitung--laden-und-vergleichen). The case needs the output `rtm_rad_inswdir_up`. Select a run that contains this output; an aerial image or plan overlay does not generate radiation or shade data.

<a id="docs-web-de-anleitung--wetter-meteo-profil"></a>

## 7. Weather profiles

For the idealised day, air temperature and relative humidity are interpolated linearly between minima and maxima at the configured times, continuing across midnight. Wind is prescribed. See the [method, section 4 (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--antrieb) for implementation and profile construction. A mixed layer grows above a standard morning profile. Its height is set by the parcel method ([Holzworth 1964](#lit_holzworth1964)). Wind follows a logarithmic profile anchored at 10 m, with roughness length z0.

| Field        | `heisser_tag` | Meaning                                                                                                                                                                                                              |
|--------------|---------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Tmin, time   | 21 °C, 05:00  | Daily minimum air temperature and local time                                                                                                                                                                         |
| Tmax, time   | 35 °C, 16:00  | Daily maximum                                                                                                                                                                                                        |
| rH min, time | 43 %, 16:00   | Minimum relative humidity                                                                                                                                                                                            |
| rH max, time | 75 %, 04:00   | Maximum                                                                                                                                                                                                              |
| Wind at 10 m | 2 m/s         | Wind speed at 10 m. Zero means calm conditions. Check the forcing and boundary conditions for LES.                                                                                                                   |
| From °       | 180           | Direction from which the wind blows (180 = south, 90 = east, decision of 11 November 2026)                                                                                                                           |
| z0           | 0.1 m         | Roughness length for the wind profile                                                                                                                                                                                |
| Water °C     | blank         | Water surface temperature. The builder checks the case setting, the series’ water sensor, weather profile and site value. Otherwise it uses a documented seasonal assumption. Check the suggestion in the case form. |

The built-in idealised day `heisser_tag` remains available to select. Adjust weather fields allowed by your profile and record them in the case recipe. Administrators manage shared weather profiles.

**Forcing.** The table describes the idealised day. Measured series and prepared test reference years are separate choices under **Weather**, where available for the project.

**Weather series.** Under **Plan simulation → Weather**, idealised days and prepared series share the **Select weather** list. Series can contain measurements, imported CSV values or test reference years. The provenance below the selection shows available stations, dates and radiation sources. Check suitability for your study question and site. An own measured series needs a site and the station location before a case can use it. Without them it carries the note “site and station location missing”. When you select such a series under **Weather**, **Assign site and station location** appears. The button only appears with the permission “Edit weather parameters and save profiles”, for example in the science and research profiles. In the dialog you enter the site (project name), the station location as latitude/longitude (WGS84) or as easting/northing with an EPSG code, the measurement heights per quantity in metres above ground and where these details come from. The server checks the entries and writes them to the protocol and the series’ `HERKUNFT.md`; the case can then be saved using the series. A save attempt before assignment returns to the Weather step. The provenance information also shows the stored station coordinates. If the station lies in a different 1 km cell than the model area, the case marks the own measured series as “standortfremd” (from another site). Such an own measured series remains usable as weather forcing if suitable for the study question. The label describes a grid-cell comparison; the same 1 km cell does not establish that a measurement was taken directly at the study site. Validation of local model results needs comparison measurements at the study site with matching locations, times, quantities and measurement heights. A nearby station’s suitability as forcing is assessed separately; its distance alone does not establish validation at the model site. TRY and HOSTRADA series only apply to the 1 km cell of the site: from the site’s own cell they are not marked, and the case build rejects a series from another cell with a message. The case build also stops when a TRY or HOSTRADA series names no 1 km cell or the cell of the model area cannot be determined from the site package, and when the stored station location of an own measured series does not lie in its stored cell; assign site and station location again in that case. You can only assign series from projects you may edit; shared series are assigned by the administration. If the wind measurement height is missing, the case uses 10 m and records this assumption. For HOSTRADA the radiation is derived ([forcing paths, 8 (Volume 2)](band2.en.md#docs-palm-antrieb-wege--hostrada-aus-dem-lokalen-spiegel)).

Selecting a series replaces the ideal day’s minimum/maximum fields. The selected date must be available as a usable day. **Daily cycle** shows temperature, relative humidity and any global radiation in the stored series. The daily preview and calendar use the series’ model time, CET (UTC+1), including in summer. The case’s local time is determined separately. The preview’s wind summary describes the series; it does not include a case’s minimum wind setting. The case freezes the series it uses. The simulation mode also affects how its radiation is used. In particular, PALM uses clear-sky radiation during surface spin-up even if the series contains measured radiation. Prepare new series with provenance and licence information using the designated tools. [Forcing options (Volume 2)](band2.en.md#docs-palm-antrieb-wege--anfang)

**Upload series.** With the permission “Edit weather parameters and save profiles”, **Upload series** appears next to **Calendar**. You can upload an own hourly CSV into a project you lead; the template in the dialog shows the columns (`zeit_utc` in UTC, `t_c`, `rh`, `wind`, optional `richtung`, `p_hpa`, radiation, `wasser_c`). Required are the name, provider or operator, station or device, place, station location, retrieval date, licence and the processing from the raw file to the CSV; measurement heights are optional. The **time reference** of the values is also required and has no default: “Mean around the full hour or instantaneous value”, “Mean of the hour before” or “Mean of the hour after”. For the two means, KlimaCheck converts to the full hour (mean of two lines, direction as a vector mean); the edge hour without a partner is dropped, and the uploaded file stays unchanged.

<figure>
<img src="grafiken/5683a824b841295b7d93.svg" alt="Time reference of the values: mean around the full hour, mean of the hour before, mean of the hour after" />
<figcaption aria-hidden="true">Time reference of the values: mean around the full hour, mean of the hour before, mean of the hour after</figcaption>
</figure>

The CSV may come from German Excel: semicolon as separator with decimal comma or point, the time also as `DD.MM.YYYY HH:MM` (in UTC), encoding Windows-1252; no thousands separators. Column names ignore case, duplicate columns are rejected. The dialog lists columns that KlimaCheck does not know before the upload; the series is only built after you confirm “Do not use these columns”, and the provenance names them. Without `p_hpa`, or if the column contains no pressure values at all, KlimaCheck assumes 1000 hPa; pressure gaps are filled linearly between measured values, at the edge with the nearest measured value. The dialog reports a missing pressure column before upload. Afterwards it reports assumed or filled values; the provenance gives the count and the longest gap, and the case details and the single run report give the affected hours.

**Wind direction during upload.** KlimaCheck does not invent a direction. If the CSV has hours with wind and direction, do not enter a fixed direction. If it has wind but no direction in any of these hours, a fixed direction is required. If it is calm throughout, no direction is needed. Direction values at wind 0 do not count.

The server checks every line (full hours in ascending order without gaps, no duplicate hour, temperature, humidity and wind filled in; radiation with `sw_global`, `sw_dif` and `lw` in every hour or none; value ranges: wind 0 to 75 m/s, water temperature −2 to 40 °C, longwave radiation 40 to 700 W/m², global and diffuse radiation at most what is physically possible at this sun position) and names the line of an error; nothing is stored then. Global and diffuse radiation may go down to −4 W/m², as instruments deliver at night; the computation then uses 0. If diffuse radiation exceeds global radiation, the server still accepts the series and computes with limited values; the measured values are kept. Measured radiation reaches PALM only in LES; surface mode and RANS use clear-sky radiation. After the upload, a notice with the count, the largest difference and the times (UTC) appears for large deviations and stays until you close it; a short line reports minor deviations. At most 10 MB. The series is built as a full series in the project and is selected afterwards; choose the day in the calendar. If the name already exists in the project, nothing is overwritten. Test reference years are uploaded by the administration.

**Calendar.** **Calendar** shows the available days by month, including for shorter series. A full series may be a whole test reference year built with `reihe_bauen.py … --ganz`. Olive yellow indicates TRY data and green indicates measurements. Grey days are unavailable for case building. Bold red marks Tmax of at least 30 °C. Click a day to select it. For a full series, the case copies only the hours it needs: the spinup before the day, the day itself and the next day until 01:00 model time (CET). A longer configured spinup needs correspondingly more data before the day. An already prepared daily series is copied as a whole. See [Forcing, section 4.10 (Volume 2)](band2.en.md#docs-palm-antrieb-wege--gesamtreihe-und-kalender).

<figure>
<img src="grafiken/1c485139ad48ea646a32.svg" alt="From the weather year to the case day: full series, calendar with marker, case" />
<figcaption aria-hidden="true">From the weather year to the case day: full series, calendar with marker, case</figcaption>
</figure>

The wind direction depends on the computation mode. **LES** uses the direction of every hour from the series. If an hour with wind has no direction, the case interpolates in time between the nearest available directions along the shorter arc of the circle; at an edge it uses the nearest available direction. It records the hours filled in. **Surface** and **RANS** use one direction for the whole run: the mean over 6:00 to 20:00 local time of the day, weighted with the measured wind speed. If no daily mean can be determined, the case tries the mean of the interpolated directions in the daytime window, then in the whole series copy, recording the fallback. If the wind vectors still cancel, this means “winds cancel”, not “calm”. In surface mode only wind speed acts, without a geographic direction; LES uses hourly directions, while RANS needs a determinable fixed direction. If the series prescribes a fixed direction, it applies in all modes. If the whole series has no direction and there is wind after the minimum wind, the interface asks for a **fixed direction for this case**; without it no case is prepared. If it is calm throughout, the case runs without a direction. The period markers of the series, such as “Hitze”, appear above the months: clicking one highlights its days and selects the first day. A marker does not prepare a case; each case remains one day. Markers are added by the administration.

**Series tags.** A series can have tags, that is keywords such as “hitze, dach”. They come before the name in the selection, for example “hitze, dach · schule_2026-06”; a series without tags shows only its name. Anyone who sees the series also sees its tags below the selection. Only the administration can add, change and delete them: in the Weather step, field “Series tags”, several separated by commas, then “Save tags” or Enter. An empty field deletes the tags. The same rules apply as for the tags of a run: 1 to 80 characters per tag, at most 20, lower case, duplicates are dropped. The measured values of the series do not change. When a case is prepared, the tags are frozen with it: they appear in the run list and in the report and stay, even if the administration later changes them on the series. **Minimum wind m/s** applies to the case only and preserves the series.

**Light wind.** Measurement series store only the measured wind. LES always uses the measured wind; there is no minimum wind field for LES. For surface computation and RANS each case sets the minimum wind: if empty, the default of the computation mode applies, surface computation 0.5 m/s, RANS 2 m/s; the hint next to the field shows the value. Hours with lower wind are raised once for this case when it is prepared, so a higher minimum makes the day windier than measured. A template with raised wind cannot be copied as LES; prepare a new case from the series instead. The line below a measurement series shows the mean direction of the series as an overview; the case determines its direction as described above. For an ideal day without wind, set **Wind at 10 m** to 0; the direction field (“from °”) may then stay empty and shows “Calm”. KlimaCheck rejects wind above 0 without a direction. The TRY extracts `try2015_hitze`, `try2015_spitze` and `try2045_hitze` were discontinued with the 0.2 cut; choose the day in the calendar of the full TRY series. Surface mode uses the prescribed air and wind. For LES, check the forcing and boundary conditions under weak wind as well. See [Forcing, section 4.9 (Volume 2)](band2.en.md#docs-palm-antrieb-wege--schwachwind-und-windstille).

<a id="docs-web-de-anleitung--simulation-vorbereiten"></a>

## 8. Prepare a simulation

New cases are created in the **case form** under **Plan simulation**. At **Simple**, **Compute baseline** or **Compute my idea** in **Review** saves the inputs and submits the simulation directly to the queue. Weather and computation settings stay fixed.

From **Teaching**, review weather and settings separately from starting the run. **Save case recipe** in the **Review** step creates the job directory `KC_JOBS/<fall>` and binds the input state by checksums. Case weather or a series extract and any scenario measures are stored with the case. Below the form you can then expand the full recipe to inspect it or download it as JSON. **Build inputs only** generates the model files. **Start with this recipe** builds them and adds the case to the queue ([run management (Volume 2)](band2.en.md#docs-laufverwaltung--anfang), German). The scheduler waits for free cores and memory when the host is busy. Case names follow `<kürzel>_<szenario>_<kennung>`, e.g. `liebi_1_liebig_2027_plan_8e15ec3e`. `<kürzel>` is the project short name (given when the project is created or suggested from its title, shown in brackets after the project name), `<kennung>` a checksum of inputs, computation settings and software state. With the same input and software state, equal computation settings give the same name; if the run already exists, a message appears instead of a second run. Process count and pressure solver do not count. The **Parameters** button after the run selection shows the run’s parameters, for comparisons and for B also the differences. Older runs keep their names, e.g. `kc_liebig_ist_ofl_v0_2_0_1`. Existing job directories are preserved.

**Three computation modes.** The mode decides how PALM treats the airflow.

- **LES** (large-eddy simulation) computes the airflow as it evolves in time. It resolves large eddies directly and represents small ones with a model. The wind comes from the weather every hour.
- **RANS** (Reynolds-averaged Navier–Stokes) computes mean airflow with modelled turbulence. The experimental route uses constant initial profiles and periodic lateral boundaries; it does not follow hourly weather forcing as LES does.
- **Surface computation** does not compute the airflow. A fixed wind, the same everywhere, drives the heat exchange at ground, walls and roofs (PALM `time_integration_spinup.f90`) and later the felt heat (UTCI). Nothing flows around buildings.

<figure>
<img src="grafiken/0289b62b677bd1e98565.svg" alt="Three computation modes: LES, RANS and surface compared" />
<figcaption aria-hidden="true">Three computation modes: LES, RANS and surface compared</figcaption>
</figure>

- **LES mode.** By default, start with 24 h of surface spin-up, then run large-eddy simulation of the airflow within the LES time window. **Flow adjustment:** early hours may still be affected by the initial airflow. The previously stated 3 to 6 hours are a guide, not a demonstrated limit for every case. KlimaCheck does not determine this duration for individual runs. Choose a later local time and consider the [limits of the adjustment criterion (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22.12.2026). The boundaries use offline nesting after [Kadasch et al. 2021](#lit_kadasch2021) (dynamic driver from PALM-meteo). A synthetic turbulence generator supplies the inflow boundary. Outputs include Θ, wind, surfaces and BIO (T_mrt, UTCI, [Fröhlich and Matzarakis 2020](#lit_froehlich2020palm)).
- **Surface mode.** The run consists of spin-up alone, ending at the end of the chosen window. It writes output once per output interval (default 1 h). It uses no resolved airflow and requires no dynamic driver or pmeteo. Air is prescribed in cells above surfaces using mean + amplitude · cos(zenith angle), with a 1 h delay (PALM `time_integration_spinup.f90`). The wind is uniform. PALM skips BIO during spin-up. T_mrt comes from the radiation model running during spin-up (`radiation_interaction` in `time_integration_spinup.f90`). Its 3D output `rtm_mrt` uses the MRT plane of the radiation model. KlimaCheck computes UTCI afterwards using the polynomial of [Bröde et al. 2012](#lit_broede2012) through pythermalcomfort ([Tartarini and Schiavon 2020](#lit_tartarini2020)). The inputs are prescribed air at the lowest level, mixing ratio, T_mrt and the fixed **10 m wind of the weather profile**. Air and wind are practically uniform across the study area, so most spatial differences come from T_mrt. The values describe modelled heat stress under these prescribed conditions. Agreement with a real measurement situation requires separate evidence, including for differences between scenarios. KlimaCheck uses the same UTCI method in both modes. In LES it uses the available local air and wind fields or diagnostics (section 10). Comparisons need to account for these different inputs and model assumptions. PALM-BIO UTCI is available separately as a comparison quantity. Computational cost depends on the domain and settings. Surface mode represents exchange differently from LES. See the [method (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--anfang), comparison of surface mode and LES.
- **Spin-up air.** Mean and amplitude of the prescribed air come from the hours before the start of the computation. The default depends on the forcing: a measured series uses “wettergang” (hourly values fitted by least squares), an idealised day uses “extreme” (matches Tmin and Tmax). You can choose per case in the case form.
- **Soil at the start.** Soil temperature follows the annual wave of air temperature over the twelve months up to the month of the spin-up start. Choose the source of the annual series under **Initial soil from**: HOSTRADA (hourly 1 km grids of the DWD for the cell of the site), test reference year (for a TRY run its whole year, otherwise the TRY 2015 of the cell) or the measured series (missing months from HOSTRADA, marked in the case details). The initial selection follows the weather source: TRY selects TRY, HOSTRADA selects HOSTRADA, and own series use their saved soil preference. Your own selection is retained. If a source or a month is missing, the case build stops with a message. Without an annual series you enter the deepest temperature by hand and give a reason; the form shows reference values from Potsdam and from glocke2025. For an idealised day, all layers take the monthly mean at 2 m depth in Potsdam; the case marks this as a substitute parameterisation from another site. Soil moisture starts at 0.25 m³/m³. You can change both per layer in the expert settings; PALM uses the value at the bottom boundary only in surface mode and RANS.

<figure>
<img src="grafiken/21382884d0dc194d8da3.svg" alt="Soil temperature at the start: annual wave of the air at 1 m and 2 m depth" />
<figcaption aria-hidden="true">Soil temperature at the start: annual wave of the air at 1 m and 2 m depth</figcaption>
</figure>

- **Wind in surface mode and RANS.** The logarithmic profile uses the forcing reference height and stays constant above the profile limit. The default profile limit is 200 m. Prescribed 10 m wind has a reference height of 10 m. A measured series uses the measurement height recorded in the forcing. The case details give the resulting 10 m wind.
- **Window by sun elevation** (default 1.5°). The PALM solar formula gives the window. LES and RANS run with a planned window from midnight local time until the sun drops below the selected elevation, rounded up to the full hour. Without a custom duration, LES uses this window; RANS defaults to only 15 minutes of flow after spin-up. Surface computation ends at the window end, with 24 h of spin-up by default. Without a solar window, **from** and **to** apply. Custom duration and spin-up duration can be set in PALM expert mode.
- **Local time.** KlimaCheck determines it from the time zone of the site and the selected day; there is no input field. The case form shows the value at the Day field, for example “CET, UTC+1” in winter and “CEST, UTC+2” in summer. On the days of the clock change the offset at 12:00 applies; the case details note this. For the test reference year 2045 today’s rules for the clock change apply (assumption). Saved recipes keep their value.

<figure>
<img src="grafiken/53918b746c1377f34787.svg" alt="Which hours are computed: spinup, settling and evaluable hours per mode" />
<figcaption aria-hidden="true">Which hours are computed: spinup, settling and evaluable hours per mode</figcaption>
</figure>

- **Buffer.** For LES, choose the surrounding grass buffer factor from the offered levels on the “Following the literature” card (section 9), default 2. RANS has a factor field from 0.25 to 10. In LES the width of each side follows from the wind of the computed hours; it is shown in the case details after the build. In RANS the inflow side receives factor · h_max, the outflow side twice that distance, and the lateral sides half. Wind direction determines the sides. The builder can enlarge the grid for domain decomposition and the FFT solver, and in LES also reduce it (FFT adjustment). Use the same factor and weather forcing including its wind evolution for both runs in a comparison.
- **Narrow edge (surface run).** The surface run computes no flow and therefore has no buffer and no buffer field. PALM, however, continues the area at its sides like a tile (cyclic boundary): a house directly at the edge would get its wall on the opposite side, and the radiation sees sky instead of ground at the edge. Therefore at least 10 m lie between the study area and the model edge on each side. Real surroundings (field Surroundings) count, the rest is grass, with always at least 2 m at the very outside: grass = max(2 m, 10 m − surroundings). For other cell sizes the builder rounds up to whole cells, at least 2; extra cells for the compute cores go into the grass. A schoolyard of 100 × 100 m without surroundings therefore gets 10 m of grass per side. Run list and report name grass and surroundings per side. Older surface runs with a wind buffer remain valid; if you compare one of them with a new one, the comparison says that the baseline run must be recomputed.
- **Buffer type (LES only).** **from the wind** is the default and follows the rule above. Inflow side and outflow side come from the LES guideline of Zheng et al. (2021): windward 5 H, leeward 10 H ([method (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--anfang)); KlimaCheck uses a smaller factor. The lateral sides with half the factor are our own assumption: in Zheng, 2.5 H is the total width of the cross-periodic street canyon, not a lateral distance. **uniform** is a project choice: all four sides get the same width N × h_max, independent of wind direction and wind speed. The recipe allows N from 0.25 to 6 in steps of 0.25; the case form offers 0.25 to 2 on the card “Reduced to the minimum”, default 1. Below 1 the builder warns. **winddamp** is then always on. The form calls **uniform, factor 1** **Reduced to the minimum · 1**. The parameter display shows `1 (gleichmaessig)`. With otherwise identical saved inputs and the same software version, this is the same case with the same run identifier. The builder splits the extra points for the FFT solver equally between both sides. A narrow buffer can disturb the edge of the evaluated area or make the LES abort. Compare only runs with the same buffer type; otherwise the comparison shows a note. After the run, results, run list and report name the buffer: card, level and the narrowest side in m and building heights, with ⚠ for a risk (below 1 building height). If two runs have the same buffer type but a different level or a different narrowest side, the comparison warns as well. It also warns when two LES runs used different winddamp (initial wind damping). If a fixed profile sets winddamp, the card says “from the profile”. Cases from before the buffer choice are called “by wind (before the buffer choice)”. An LES that ran without the turbulence generator correction carries a note there: its run time is not comparable with new LES runs. New LES runs get the correction when they are prepared and before the start ([run management (Volume 2)](band2.en.md#docs-laufverwaltung--palm-quelltextkorrektur-je-les)). Likewise an LES without the model boundary corrections carries a note: the wind v at the west boundary was distorted when the wind flowed in from the west, and the humidity at the south boundary was set wrongly; its effect has not been quantified (errors in PALM, not confirmed by the PALM developers, [corrections (Volume 2)](band2.en.md#docs-palm-palm-source-corrections--anfang)). If you compare it with a new LES, the comparison warns; do not compare values near these boundaries.
- **FFT adjustment (LES only).** PALM computes the pressure in every time step with a fast Fourier transform (FFT, a method for wave components). It is fast if the number of grid points per direction minus 1 consists only of the factors 2, 3, 5 and 7 and at most once each of 11 and 13. **smaller** (default) takes the next such size below; the buffer becomes slightly narrower. **larger** takes the next one above, **none** computes with the requested size. The difference is shared evenly between opposite sides. In the case form **Fine-tune** shows the three choices side by side: points, FFT length with factors, buffer per side in m and in h_max, cells and an estimated time per time step. With “smaller” up to three further favourable sizes below can be chosen there for each direction. The case details and the report name the choice and the requested and computed number of points.

<figure>
<img src="grafiken/788e6b3cb5bc8349964f.svg" alt="Buffer around the area: width per side as a multiple of the highest top h" />
<figcaption aria-hidden="true">Buffer around the area: width per side as a multiple of the highest top h</figcaption>
</figure>

- **h_max and grid.** The web builder finds the highest building or vegetation top across scenarios in the selected project. The default vertical grid uses 1 m cells up to above that height and the terrain height range, then stretches them up to 4 m. Its height is at least 30 m and accounts for 7.5 · h_max and terrain relief. PALM expert mode lets you change the available grid parameters. A taller intervention can change the grid in new cases. Check both cases’ grids and spatial reference, including the **≠h_max** marker in the run list.

- **Initial wind damping (winddamp).** On **Reduced to the minimum**, this damping is always enabled. It is intended to stabilise the LES start next to obstacles. PALM-meteo uses it to reduce only the initial wind of the LES (`init_atmosphere_u`, `_v`, `_w`), not the wind at the boundary during the run. With KlimaCheck’s values the cell factor is 0 one horizontal grid step from an obstacle, half at two steps and unchanged further away. Staggered wind faces use the smaller factor of the neighbouring cells. This is meant to avoid instabilities of the pressure solver in the first time step (`palmmeteo_stdplugins/winddamp.py`). New LES cases in the form enable damping with both buffer cards. Templates and fixed profiles retain their value where the buffer type permits it; the uniform buffer always requires damping. The earlier comparison with no detectable core effect concerned one scene and is not a general statement about its effect.

- **Surroundings m.** PALM includes a ring of the actual surroundings (neighbouring buildings and surfaces) to account for shade and redirected wind. Results cover the study area only. The ring extends at most as far as the site package. The field is available from the Teaching level (surface and LES), default

  0.  Next to it, the form shows how many metres of surroundings the package has per side; it does not allow more than the smallest side. If the package has no surroundings, the field is off. In the surface run, the narrow grass edge is added outside (at least 2 m per side). Rule of thumb for sun above 30°: east and west up to 1.7 × the height of neighbouring buildings, south 0.6 ×, north almost nothing. See [Shadow context](#docs-palm-schattenkontext--anfang). A larger ring takes longer to compute. Table and rule of thumb were computed for the former evaluation window “sun elevation above 30°” (as of 11 Nov). You still choose the ring yourself (decision of 11 Nov); shade and sunshine hours come from the PALM output (decision of 5 Dec). At low sun, shade from buildings outside the ring is missing.

- **Transpiration.** PALM’s evaporative cooling from tree crowns (`plant_canopy_transpiration`), on by default (external check E7). Turning it off serves diagnostic experiments. PALM computes transpiration with fixed soil moisture; see [Own physics (Volume 2)](band2.en.md#docs-palm-eigene-physik--palm-grenzen-die-klimacheck-übernimmt).

The resulting job directory contains `INPUT/<fall>_static`, `INPUT/<fall>_p3d`, `<fall>.yaml` (LES only), `<fall>_kern.npy`, `<fall>_fall.json` (summary with weather profile, mode, grid, buffers and vegetation report), `<fall>_antrieb.json` for an idealised day or `<fall>_antrieb_reihe.json` for a time series, `<fall>_szenario.json` for scenarios, and `fall_bauen.log`.

<a id="docs-web-de-anleitung--standardfall-und-ausgabeumfang"></a>

### Standard case and output scope

In the **Computation** step, choose a **standard case** if your account can change the computation mode. **No standard case** uses your other settings and their defaults. A standard case sets the calculation mode, output scope and output interval to suit the question ([ADR 0006](belege/docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)):

| Standard case            | Mode              | Output           | Available in                           | Notes                                                                                                   |
|--------------------------|-------------------|------------------|----------------------------------------|---------------------------------------------------------------------------------------------------------|
| School lab               | Surface           | minimal, hourly  | Teaching, Research                     | none                                                                                                    |
| Urban climate adaptation | LES, full physics | standard, hourly | Research (LES is only available there) | Plant canopy model only if the site has crowns                                                          |
| Forest stand climate     | LES, full physics | standard, hourly | Research with PALM expert permission   | Soil moisture as eight layer values in PALM expert mode (required); the case build stops without crowns |
| Expert                   | free              | free             | Research with PALM expert permission   | Your own settings in PALM expert mode; no standard-case defaults                                        |

“Full physics” means offline nesting with the turbulence generator, radiation with reflections, land and urban surfaces, the plant canopy model with transpiration, and biometeorology, without cloud physics or rain. Your own values in PALM expert mode take precedence over the defaults. The chosen standard case’s defaults are already explicit in the recipe when it is saved. Further values derived during the build appear afterwards in **Generated PALM inputs**. The build adds the case summary without rewriting the saved recipe. A soil moisture above the saturation of the soil type is allowed; as in PALM, the saturation is used and the interface points this out.

The **output scope** (`output_level`) sets what PALM stores. **minimal** (surface mode and RANS) stores surfaces, 2 m and 10 m values, radiant temperature and shade. **standard** (LES) also stores 3D flow and thermodynamics, vegetation fields when crowns are active, heat quantities, the soil, and every ground, roof and wall surface through the surface output module. **all** (LES) extends the KlimaCheck output catalogue with additional fluxes, diagnostics, directional radiation and building fields, and wall, window and greening temperatures by layer. This increases storage requirements. Without crowns, the plant canopy outputs are omitted; the build record and the run report say so. The run report also states that PALM computes crown transpiration with a fixed soil moisture ([Own physics (Volume 2)](band2.en.md#docs-palm-eigene-physik--anfang), section 7). The build record lists the resolved outputs and omissions due to inactive models. In Research, LES output intervals of 60 or 30 minutes are available without expert permission where the profile allows this. Other intervals, a custom averaging window and a different output scope need PALM expert permission. Standard-case selections and custom values are checked together.

<a id="docs-web-de-anleitung--palm-parameter-für-forschungsläufe"></a>

### PALM parameters for research runs

PALM parameters are available only at the **Research** level and only if the administration has also enabled **PALM expert mode** for your account. The Computation step then has the collapsed section **PALM parameters in detail**. The first time you open it in a session, a warning asks you to confirm: the settings are experimental and can make runs longer or make them fail. Without confirmation the section stays closed. Administrators have the section in their own account. Each parameter group in it is a collapsed section of its own. For LES it also has the **pressure solver**: automatic (default, `poisfft_sm` from 8 processes, otherwise `poisfft`), `poisfft` or `poisfft_sm`. `poisfft_sm` needs at least 4 computation processes; if the domain runs with fewer, the choice is refused. “Automatic” selects by process count, rather than a timing measurement of this case. The build records the solver and process count. The pressure solver is not part of the run ID.

Long settings are collapsed at every level: **View / edit weather values**, **More computation settings** (with many fields split by topic into groups that open separately), **Fine-tune** and **PALM parameters in detail**. Calculation mode, standard case, day, solar window, minimum wind and the buffer cards stay open. What you open or close stays that way, also when you change the level. The header of a section says how many values differ from the default, for example “2 changed”; this also applies to a loaded recipe. If a value is invalid when saving, its section opens and the field gets the focus. Choose the calculation mode first. Use the small **i** button beside a field label to open its explanation. The buttons appear on weather and calculation fields and under **PALM parameters in detail**.

**RANS (TKE-l, experimental)** is intended for short flow experiments. It uses constant initial profiles and periodic lateral boundaries. If you leave the duration at its default, PALM calculates 15 minutes of flow after the surface spin-up. The input summary lists the values used.

You can set grid parameters, LES numerics, spin-up, output intervals and selected soil, radiation and vegetation parameters. Blank fields follow their documented defaults. Saving records your settings in the case recipe. Surface spin-up adjusts soil and surfaces. Atmospheric spin-up delays the LES output. **Build inputs only** adds the **Generated PALM inputs** table alongside the recipe. It also names each entry’s source, such as the namelist, case build or PALM default. This overview of built inputs stays separate from the saved recipe.

<a id="docs-web-de-anleitung--simulation-starten-und-verfolgen"></a>

## 9. Start and monitor a simulation

Under **Plan simulation → Simulations of this site**, the list shows the cases you can see, with case ID, mode, weather and status. Use **Overview** and search to filter it. Actions depend on your account, the case and its status. **Recipe** opens a saved recipe, **Profiles** shows available boundary profiles, and **Report** opens an existing run report. Use **Note** to add a purpose, tags and observations to a run you can manage; this needs the permission to run simulations. [Your runs and the archive](#docs-web-de-betriebsanleitung--ordnung-halten)

The buttons of a run sit in a row of their own below it and wrap in a narrow column. Their order is fixed: continue or start, stop or cancel, **Report**, **Note**, **Recipe**, **Profiles**, Log, **Why?**, **Archive**.

- **Start and queue.** **Start** submits a built case to the queue. **Restart** is available for an aborted case if a start is permitted. The worker starts runs when cores and memory are available. You can close the browser. If no worker runs (it starts only in operation with `web/starten.sh`), a queued case stays “Waiting in the queue” with the note “Waiting for the resource check.”; it computes only once the worker runs.
- **Progress.** For a waiting case, the status column shows the reason when available. During a run, the percentage refers to the displayed phase. When PALM reports model time and progress, the table shows those values and can later estimate the remaining time.
- **Cancel or pause.** **Cancel** removes a queued request or stops the simulation. **Pause** suspends a run while keeping its memory and reserved cores allocated. **Resume** continues the run.
- **Save points.** A save point is a stored intermediate state from which PALM can continue (restart data). In an LES run set up for save points, **Stop and save** stops the run at a save point and releases the resources. **Continue from save point** queues the case again when a usable save point exists.
- **After an abort.** **Why?** shows the message about the abort, otherwise the error lines at the end of the PALM log. If there is a save point, **Continue from save point** is the first button and highlighted. The run then continues from the saved state, and the time already computed is kept. **Restart**, in contrast, computes from the beginning. For an LES it deletes the save point, the output so far and the PALM logs of the run. The page therefore asks first and names what is lost, for example “3:00 of 22:00 model hours”. Without this confirmation the server refuses a start from the beginning.
- **Model adjustment for LES.** Every LES gets corrected copies of three PALM files. The first has one extra line. It prevents an abort that the compiler triggers for certain wind directions; the formulas stay the same. In the same file the turbulence generator at the inflow boundary computes its random eddies in a different order, with the same result except for rounding. This saves much run time during the day. The second file also sets the boundary wind at the corners of the domain. Otherwise the initial wind stays there and the LES computes with smaller time steps. Further corrections address west-boundary wind and south-boundary humidity. The third file corrects linear interpolation of 2 m humidity for layer spacings other than 1 m. Continuing a run does not change previously saved output. The report lists the corrections under **Model adjustments**. [Run management (Volume 2)](band2.en.md#docs-laufverwaltung--palm-quelltextkorrektur-je-les)
- **Output.** Partial output may become available under **Results** during a run. **Reload** updates the available fields while keeping your selection.

<a id="docs-web-de-anleitung--ressourcenscheduler"></a>

### Resource scheduler

All new individual and batch cases in an instance use the same queue. Several can run at once when admission checks find enough physical cores and memory. Regular requests retain their order. If resources are insufficient for one, later regular requests also wait.

The status column shows the reason for waiting. A paused run keeps its memory and core reservation. Memory requirements are estimated before startup. Additional memory use can delay further starts. Remaining-time estimates depend on the observed pace and phase.

See [Run management (Volume 2)](band2.en.md#docs-laufverwaltung--anfang) for admission rules, memory assumptions and administration commands.

<a id="docs-web-de-anleitung--fallrezept-modellgestaltung-und-rechnung-verbinden"></a>

### Case recipe: connect model design and simulation

The case form follows the **level** selected at the top (Simple, Teaching or Research, see section 3). When you switch the level, the form keeps your input and shows the fields of the new level. At Simple the form also stays fixed under **Plan simulation**, which gives access to the example study area and its actions. **Plant a tree** or **Change the surface material** creates a separate variant if needed. Comparing temperatures requires computed results.

<a id="docs-web-de-anleitung--ein-formular-für-alle-fälle"></a>

#### One form for all cases

The **case form** stays fixed under **Plan simulation**, above the saved recipes and the run list. It has no close button. **Plan a case** in the top toolbar, **Plan simulation** in the model flow, the learning path action **Plan a case**, **Edit as a copy**, **Repeat unchanged** and **Create again with a larger buffer** all lead to this form. Tabs: Overview → Model → Weather → Computation → Review. The fields and lists cover project and scenario, ideal-day weather or measurement series, date and simulation parameters. Additional parameters are under **Details**. Fixed values are shown as locked. At Simple, weather and computation stay in the background; a short sentence in the overview names day, weather and the narrow margin. You can still choose the scenario there. **Next**, **Back** and the tabs preserve input. A summary appears before saving.

- **Starting values:** A new case starts with the server defaults. They come from the simulation profile and the teaching profile of your access, including the weather (without a profile the ideal day `heisser_tag`).
- **One weather choice:** You choose weather and day only in the **Weather** step. It also holds the daily cycle, the calendar with markers, series upload, assigning site and station position, the series details, the notes on radiation and pressure, and the weather profiles. A click in the calendar sets the day in the form.
- **Which weather you can choose:** Without fixed settings in the teaching profile, ideal days and measurement series can be chosen. A fixed profile can set the weather, or allow only ideal days or only measurement series; the other entries are then locked. When you edit a recipe, the template’s weather stays frozen.
- **After saving** the form stays with your input. Saving again creates another recipe; a saved recipe never changes.
- **Changing the scenario:** If you select another scenario of the same project on the left, the form takes over the scenario. Your other input stays.
- **Changing the project:** If you have already entered something, the page asks whether to discard the input. If you say no, the form stays for the previous project; a note names the project the case will be saved in. Without input the form is rebuilt for the new project.
- Without the right to compute in the project the form is not shown; saved recipes and runs stay visible.

A saved recipe has two buttons:

- **Edit as a copy** opens a new case with the values of the recipe; values can be changed within your permissions and profile settings. A note names the template: the current state of the variant, materials and measurement series applies, not the state when the recipe was created. If the recipe’s scenario or weather no longer exists, a note says so and the choice is free.
- **Repeat unchanged** opens the recipe as a template; use **Save as a new recipe** to create a copy.

With **Repeat unchanged** the form shows the template; **New case** at the top of the form leaves it and starts with the defaults. Frozen geometry, source files and the original recipe are preserved. You need permission to edit ideal-day weather values. For a different day or minimum wind from a frozen measurement series, create a new case from that series.

In the list **Saved case recipe**, recipes not yet built are at the top, the newest first; the built ones follow. If you open a recipe with PALM parameters (with **Repeat unchanged** or **Edit as a copy**) and you have Research and PALM expert mode, the page switches to the Research level and opens the recipe with the section **PALM parameters in detail** open. Without this permission a message appears and the form stays as it is. Unsaved input in the open form is discarded only after the usual question. A recipe whose averaging window equals the output interval (for example both 30 minutes) needs no expert mode; a different averaging window does.

<a id="docs-web-de-anleitung--rand-ausgaben-und-modellzeit-im-fallformular"></a>

#### Margin, outputs and model time in the case form

The **model domain** is the study area plus a margin (buffer) on all sides. Only the study area is evaluated. The margin separates evaluation from model boundaries: for flow in LES and RANS, and for radiation in surface computation.

- **Surface run:** Instead of the cards it shows “Narrow edge, needed for the radiation”. The rule is behind the i button; there is nothing to set.
- **Choose the margin (LES only):** In the **Computation** step two cards appear below the calculation mode. You choose the level directly on the card. Each card explains its choice in one sentence; the i button beside its heading opens the full explanation and level-specific test notes. Risk warnings and computed dimensions remain visible.
  - **Following the literature** (default): buffer by wind, factor 1, 1.5, 2, 2.5, 3, 4, 5 or 6, default 2. Windward and leeward follow the LES guideline of Zheng et al. (2021), the lateral sides are our own assumption. Below factor 5 the margin is narrower to save time, at factor 2 about 40 % of that. At factor 5 windward and leeward have the full width of the guideline, at factor 6 it is 120 % as wide, so wider.
  - **Reduced to the minimum**: the same width on all sides, 0.25 to 2 building heights in steps of 0.25, default 1. Fast, but with a risk: at the outer boundary of the model domain the wind is prescribed. If this boundary is close to the buildings, it can distort the wind in the study area. How strongly has not been studied yet. Good for trying things out and quick comparisons with the same setting, not for reliable results.
  - **winddamp** is switched on for new LES cases with both cards; there is no separate switch.
  - Each card shows the buffer per side in m and in building heights, points and cells of the model domain, an estimated run time as a range and the FFT adjustment. The run time is an estimate: time per time step from the time estimate times the model duration divided by a time step of 0.22 to 0.28 s; it only applies to a 1 m grid.
  - **Risk:** If the narrowest side of the computed model domain is below 1 building height, card and level turn orange and show ⚠ with the word “Risk”. A reduction by the FFT adjustment of up to 0.1 building heights below a requested buffer of 1 building height does not count. The level remains selectable.
  - **Fine-tune** contains the FFT adjustment, the table of the three choices and, for “smaller”, “Further down” per direction. This choice is saved in the recipe and kept when you edit the recipe. Below it, “Domain … x … points, … cores” shows how many PALM processes the case gets for this domain, at most the configured number ([Run management (Volume 2)](band2.en.md#docs-laufverwaltung--anfang)).
  - A recipe with values outside the levels (for example uniform 3 building heights or winddamp off) shows these values with the note “from the template” when you edit it and saves them unchanged. RANS keeps the factor field; surface computation shows the fixed narrow edge.
- **Output interval (LES only):** in the basic settings. Default 60 minutes; 30 minutes is also available and gives twice as many outputs (free choice at the Research level). Each output is averaged over the interval. With PALM expert mode enabled any interval from 0.5 to 120 minutes is possible; a separate averaging window is only available under **PALM parameters in detail**. A teaching profile with fixed calculation values locks the field.
- **Model time in the Review step:** With a sun window the step shows the hours the case build computes, for example “0–22” for Liebig on 10 July 2015 with sun above 1.5°. The hours come from the server, not from a separate calculation in the browser. The recipe view and the run list show the same hours, also before the build. The fields “Window start” and “Window end” have no effect with a sun window and are then hidden; they appear with the box “Fixed time window”.
- **Create again with a larger buffer:** For an aborted LES this button in the run list opens the recipe in the case form with the next level of the same card. Before that, the interface explains: the new case runs from the start, the old restart data do not fit the new grid, and this only helps if the boundary caused the abort. A new case is saved; nothing is started. The button does not take over a choice under “Further down”, otherwise it would shrink the larger buffer again; **Repeat unchanged** keeps it. At the largest level the button is not shown.

See [Teaching profiles](#docs-web-de-unterrichtsprofile--drei-stufen) for setting up the three levels. Administrators manage learning paths and account assignments.

A learning path step can offer buttons for map actions; the learning path stays open. **View the place on the map** opens the left column with the Info tool. **Place a tree as an intervention** and **Unseal an area** first create an own variant named “My idea” from the unchanged baseline and open the tool; for unsealing, grass is selected. If another group already has a “My idea”, the new variant gets the next free identifier. **Compare existing results** compares a saved run of the variant with the baseline; it starts no simulation. **Plan a case** opens case planning. **Open observations and model results** opens the “Observations and model” page in a new tab. Actions the teaching profile does not allow are not shown.

The learning path **Planning the schoolyard** (Simple level) has nine steps. Steps 1 to 6 are the required part; both calculations, the baseline and the teacher’s plan, are finished beforehand. **Show baseline** and **Show plan** open the respective result, **Compare baseline and plan** puts both side by side. Steps 7 to 9 are called “Try it yourself” and are optional: **Create or open my idea**, **Compute my idea** (only after a click, never on its own) and **Compare my idea with the baseline** or **Compare my idea with the plan**. The idea is always computed with the day, weather and calculation values of the baseline run; if it is higher than anything in the baseline, the calculation does not start, because the grid would change. Only runs computed under the same conditions are compared; otherwise the path says why not. If the idea was changed after the calculation, the result says that it belongs to an earlier version. Notes and progress stay in the browser window, even after reloading; nothing is sent to the server. Hints for teachers: [Teacher’s guide Planning the schoolyard](#docs-web-de-handreichung-schulhof--anfang). [Admin help (Volume 2)](band2.en.md#docs-web-de-adminhilfe--lernpfad-anlegen-und-einem-kurs-zuweisen).

Surface simulation comes before LES in the selection. Simple and Teaching offer surface mode only; LES is only available at Research, RANS additionally only with PALM expert mode. Existing simulations remain as they are and their results stay visible at every level.

**Site / Scenario** describes the spatial model. **Simulation** sets the weather, date, time window, mode and computation parameters. The selection becomes the definitive input `<fall>_rezept.json` before building the case. Teaching and simulation profiles supply defaults for the selection. The builder reads the complete recipe, so later profile changes do not affect it.

After saving in the case form, **Plan simulation** shows the recipe before model inputs are built. The **Review** step of the form gives the overview before saving; only **Save case recipe** freezes it into the definitive recipe. Recipe details and build actions appear once a plan is saved. Exports require a built case.

The list opens previous recipes for the same project, and the download link retrieves the JSON file. **Build inputs only** and **Start with this recipe** use the displayed recipe and its checksum. To change the settings in the form, create a new recipe. In the simulation table, **Recipe** opens the saved inputs of a built case. Legacy cases keep their existing records. Batches (now only from the command line, see below) get their recipes when the batch is created, even if a case is built later. The project plan `projekt.json` creates recipes through the same batch workflow. Use `--nur-rezept` on the command line to prepare a recipe without building inputs. See [Tools](belege/docs/werkzeuge.md) for commands.

The recipe includes all simulation parameters, site and scenario assignments, copies of weather and scenario data, output profile, purpose and tags. For web and batch preparation, it also includes the PALM launch configuration. Base rasters stay in the data directory and are bound by checksums. Changed source files or a changed recipe checksum block the next build. For different settings, prepare a new case. Existing built cases are preserved. The later `_fall.json` records derived quantities and a recipe reference. The recipe is the control file used before building.

The admin overview shows the recipe and build log together under **Metadata**. New result archives include the recipe and copies of the input files. Existing archives retain their original contents. A command-line recipe can explicitly omit PALM launch configuration when it is intended only for building the case. See the [case recipe specification (Volume 2)](band2.en.md#spec-fallrezept--anfang).

<a id="docs-web-de-anleitung--domain-materialien-und-vollständige-modelleingaben-exportieren"></a>

### Export the domain, materials and complete model inputs

Under **Simulation**, select a saved recipe for a built case and open **Download domain and model inputs**.

- **Domain for QGIS (.gpkg).** Open the file in QGIS. The layer `modellzellen` contains all raster attributes, including building heights and ground, wall and roof codes. The layers `domain`, `baeume` and `pflanzen` add the outline and point features. The table `materialien` contains complete material definitions. Join its `referenz` to the cells’ `boden_ref`, `wand_ref` or `dach_ref`.
- **Domain (.nc).** Saved site after applying the interventions, with all rasters, material definitions, plant parameters and georeferencing.
- **All model inputs (.nc).** Case recipe, build log, all PALM inputs and meteorological data, for LES also the corrected PALM files from `USER_CODE`, including byte-for-byte originals and readable NetCDF groups. For LES, the dynamic driver must already exist. This full export is unavailable while the case is running or waiting. Domain export remains available.

The domain represents the model grid with the chosen surroundings, before extra PALM buffering and case adjustments. It contains cell polygons and building heights. Original CAD geometries are outside this export. Historical cases without a saved domain state have no domain reconstruction. QGIS edits must be applied to cases separately. See the [model export specification (Volume 2)](band2.en.md#spec-modellexport--anfang) for structure and limitations.

<a id="docs-web-de-anleitung--lauf-kennzeichnen"></a>

### Classify a run

In the case form, **Review** step, enter a purpose and comma-separated tags. Blank fields are generated from the scenario, intervention types and ensemble. Changing a surface material counts as unsealing only where the classification supports that interpretation. A batch entry keeps its own classification. Saving freezes the domain (the project’s base model), purpose, tags and provenance in `<fall>_kennzeichnung.json`. The batch and later case build carry this classification in `laufkennzeichnung`. It has no effect on model settings. The API accepts `zweck` and `tags` for the case or batch entry. Use `null` for automatic values and an empty list to specify no tags. The direct case builder accepts `--zweck`, repeated `--lauf-tag`, or `--kennzeichnung` with the frozen JSON file.

<a id="docs-web-de-anleitung--pipelineübersicht-im-adminbereich"></a>

### Simulation pipeline in the admin area

See [Admin help (Volume 2)](band2.en.md#docs-web-de-adminhilfe--pipelineübersicht-im-adminbereich) for the cross-project overview and queue management.

<a id="docs-web-de-anleitung--batch-mehrere-simulationen-planen"></a>

### Batch: plan several simulations

The web interface no longer plans batches; new cases are created one at a time in the case form. Batches are created on the command line: `python3 -m klimacheck_web.batch anlegen datei.json` (structure as in `batch.json`). This reserves the case names and freezes the scenario and weather profile for each case; nothing is built yet. Creating a batch queues its cases. The worker in the web server runs them in order, several at once when cores and RAM allow. If a build, pmeteo or PALM fails, the next case follows. `status`, `liste`, `starten` (older batches that were never started) and `loeschen` are part of the same command; deleting removes the batch folder and cases that were never built, built simulations remain.

The **queue log** (`protokoll.jsonl` in the `warteschlange` directory next to `KC_BATCHES`) records every step with its full command, the end of each case as completed or aborted, and the failure location from the PALM log. To inspect, remove, cancel or move up cases, see [run management (Volume 2)](band2.en.md#docs-laufverwaltung--anfang). The cases of a batch appear under **Simulations of this site** with the same status, profiles, logs and results as individual runs.

<a id="docs-web-de-anleitung--ergebnisse"></a>

## 10. Results

Under **Results**, select a run you can access and an available local model time. The profile, simulation mode, output scope and completed outputs determine which quantities, times and maps are available. KlimaCheck can show available partial output from running or aborted simulations. The preview contains fewer fields than the finished NetCDF output.

**Colour scale:** The default **Fixed** scale uses the same range for each quantity across times, simulations and sites. This makes the maps comparable and prevents an outlier such as cold water from compressing the other values into one colour. The provisional scales set on 14 November 2026 are in `web/klimacheck_web/groessen.json`, with separate scales for difference maps. The data-driven scale uses the 2nd–98th percentiles of the map. The legend gives the share of cells outside the scale. Fixed scales apply to catalogue quantities. Original PALM fields without a matching catalogue scale use a data-derived scale.

**Three tabs** organise the results: **Selected simulation**, **Compare simulations** and **Compare interventions**. The link includes the current tab.

**Selected simulation:** The main maps show UTCI or PT, Tₘᵣₜ and surface temperature, subject to the profile’s permissions. Expand a group below them, such as **Air** or **Energy balance**, to load its maps. Groups stay open when the time or run changes. **Mean** selects means over the output interval or instantaneous values where available. Open **Original PALM fields** to select one field at a time when the run has NetCDF output and your profile permits access. The map uses the stored unit and loads the selected field for the current output time. The **result map** at the top right shows one quantity large and complete; its list contains every quantity allowed for the run and profile. The **Large** button on a small map opens that quantity there. With **Link maps**, a circle marks the same location in the map on the left and in the result map, converted by location. **Values at the cell** lists the model at that location and all loaded result quantities while you move the pointer; **Load all quantities** loads the rest, **Copy** puts the table on the clipboard. The panels in the right column can be reordered with the ⠿ handle or ↑/↓; **Default order** restores the arrangement. The study area map on the left now shows only inputs, no results.

**Run details.** Below the time line of the results column you find the details of the selected run: scenario, mode, weather and model time, the kind of weather (ideal day, test reference year, HOSTRADA or measured series) and, for surface computation and RANS, a sentence on the mode. PALM’s notes on adjustments made when building the case are collapsed; the line gives their number, and a click opens the list. Anything that makes an evaluation invalid stays visible. **What do the maps show?** is collapsed next to the results maps.

<a id="docs-web-de-anleitung--werte-in-karten-und-schnitten-ablesen"></a>

### Reading values on maps and sections

The **Values at pointer** switch in the map tools and the **Values** switch by the result and section zoom buttons control the tooltip and pointer marker for all maps. The switches stay in sync and the browser remembers the choice. While drawing interventions, the floating display on the map pauses automatically. The information tool restores it. A **right-click** copies the reading even when the display is off, without placing an intervention or measurement point.

When enabled, position and values appear beside the pointer and below the map. The copied text includes the quantity and unit, case and available output time. The same applies to the map, shadow maps, single and additional maps, variant and simulation comparisons, and all section axes.

On the material map, the readout shows the cell inputs from the current scenario. This includes the surface material and its recorded properties, terrain height, data source, and any vegetation or building details. Click with the information tool to keep the readout below the map.

Readings distinguish **projected easting and northing with an EPSG code** from **model X/Y** in metres. The map uses the current site’s spatial reference. Result and section maps use the saved INPUT static driver and the core mask for their case, accounting for the buffer and grid rotation. If the case lacks a spatial reference, the display says so explicitly.

Raster maps report cell centres. Model X increases eastward and model Y northward in model coordinates, with the origin at the south-west of the analysed core. Section readouts include all three stored coordinates, including the fixed coordinate of the section. Z refers to the PALM model zero point, with no specified geodetic height reference here. Readings use stored grid positions without interpolation.

Missing values are labelled **no value** and a genuine zero is displayed as 0. Temperature differences use K. Absolute temperatures use °C or the unit of the selected quantity. In a comparison, the copied text gives the direction of subtraction. Hover and right-click operate on values already loaded. If browser clipboard access is blocked, the readout below the map can still be selected and copied.

<a id="docs-web-de-anleitung--räumliche-schnitte-forschung"></a>

### Spatial sections (Research)

At the Research level, the **Spatial section** panel is above the daily cycle and maps under **Selected simulation**. Select the collapsed heading to open its controls and graphic. Fields only load while the panel is open. It reads completed LES cases with a `FERTIG` marker and suitable 3D files. Running, aborted and surface-mode simulations are excluded. For older cases without stored volume fields, the panel names the missing output and the existing maps stay available. An explanation accompanies disabled controls when completion status, surface mode, a missing section module or unsuitable or absent data prevent selection. The selection comes from stored numeric volume fields with time and X/Y/Z coordinates. Files containing only soil or plant fields are also usable when their coordinates are present. Surface, profile and time-series files are not treated as volume fields.

- **Quantity:** All stored volume fields, grouped into air/flow, soil, plant canopy, radiation and building surfaces on the grid. Examples include pressure, turbulence energy, soil moisture, transpiration and radiation components. Other PALM quantities retain their stored names and units. Known temperature quantities stored in kelvin are displayed in °C, and specific humidity q in g/kg. U and V follow the model axes, which can differ from geographic east and north on rotated grids. No additional comfort index is calculated.
- **Section:** XY holds height Z fixed, XZ holds Y fixed, and YZ holds X fixed.
- **Position:** Choose from stored coordinates. X and Y use the core origin, and Z uses the PALM model zero point. Z is an elevation in that system, not a terrain-following height above ground. For soil fields, negative Z instead means depth below the local soil surface; the caption states this reference explicitly. Descending stored soil coordinates remain correctly aligned with values. Plant fields use their own stored height axis. There is no fixed height limit.
- **Time and mean:** Use the existing time slider and mean switch. If the averaged 3D file is missing for a field, its available instantaneous values remain selectable and are explicitly labelled. This includes static leaf and branch area densities. The time matching window used for result comparisons is 0.26 hours. The panel gives the actual selected time and reports missing times.

The caption gives the number of available volume fields and the output level selected when the case was built. `standard` and `all` request different amounts of output. Extending the viewer exposes stored data; it cannot add fields that were not requested. Additional fields from `all` require a new case recipe and run with that output level.

Axes use the actual coordinates and height spacing. Colours use the 2nd–98th percentile of the section. Grey denotes missing values, for example at buildings or terrain. The display uses the native spatial samples, and U, V and W stay on their respective staggered grids, so selectable positions can differ. Display cell boundaries lie between stored coordinates. Nothing is extrapolated beyond them. For XZ and YZ, a dashed line marks the section on the map when cell size, raster shape and rotation match the current site. The line does not establish whether the base model changed after the simulation.

**Drag the section line.** With the Info tool, grab the blue line on the left map and move it perpendicular to its direction. The position snaps to stored grid points of the selected quantity and stays in sync with the position selector. The new section loads on release. Escape or a cancelled pointer drag restores the previous position. Shift + drag still pans the map. Active object or intervention editing retains its pointer actions; the position selector remains available.

**Show vegetation.** This switch overlays vertical sections with green leaf-area outlines and brown dashed branch-area outlines with a subtle fill. It shows positive stored `pcm_lad` and `pcm_bad` densities in the plant cells intersected by the section. These retain their native height grid. For staggered air grids, the intersected plant cell is used without interpolating densities. Pointer readings include available leaf/branch area densities. The legend states their averaging type and time separately from the result field. A green terrain line marks surface vegetation from `vegetation_type`, `surface_fraction` and `zt` in the frozen INPUT static driver. Bare soil (type 1), buildings and natural surfaces without a positive area fraction do not receive this line. No growth height is inferred from the surface type. Missing vegetation data are reported and not reconstructed. The switch is disabled for horizontal sections and soil fields below the local soil surface.

Changing a selection loads the corresponding section. The periodic status check does not read 3D fields. **Reload** also reloads the section. The panel requires the advanced display, and the profile permission for **Additional PALM outputs** applies at the API as well.

**Stored output in new cases.** The builder requests output according to the mode and output level. After a successful run, the worker crops gridded output to the analysis core with a narrow border. The border is at least one cell and extends up to 10 m for finer grids. Atmospheric volume output is normally retained up to the terrain height range plus three times h_max. Soil and canopy axes serve different purposes and are exempt from this height crop.

The **Expert** standard case retains the full stored height. The research setting **Keep full computational domain** retains the entire computational domain including its full height. Choose this in the recipe before running. The output manifest records the subsets. Uncropped files can remain if post-processing fails. The sections panel offers the coordinates actually present in the files.

Check the heights and surroundings you need for later analysis before running. [Output and post-processing](belege/docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)

<a id="docs-web-de-anleitung--laden-und-vergleichen"></a>

### Loading and comparing

**Time reference in comparisons.** A comparison takes the output of the second run nearest in time. If it is more than 0.26 hours (about 15 minutes) away from the selected local time, KlimaCheck reports that this run has no output at that time. Choose both runs with the same output time, and when you record a difference, name the quantity, place, time and both runs.

Changing the simulation, comparison run, time, tab or display options loads the view automatically. Use **Reload** to refresh the same selection. On **Selected simulation**, the button is by the simulation selector. The periodic status update leaves the results view in place. The selection survives a failed status request. Long entries in closed dropdowns are limited to the panel width. If a comparison lacks output at the selected time, the heading remains, with a note and the last available time. For a running case, this can read “not yet available”. The slider stays at the selected time, and missing time steps are distinguished from missing quantities.

**Compare simulations:** A is the simulation selected at the top. Choose B in the tab, for example to compare LES and surface mode, two weather conditions or two buffers. For each available and permitted quantity in the catalogue, the row shows A, B and A − B at the same local time. A and B use the same colour scale. Select the groups and use **Mean** for time means where available. The table gives mean A, mean B, A − B with its 5th–95th percentiles and, for UTCI, the share of the area under strong heat stress (32 °C and above). A note identifies differences between the runs in mode, weather or grid. A different scenario name on its own is expected in a baseline-versus-intervention comparison and triggers no warning. The daily cycle shows B with a dashed line. Warnings have a dark-red label and warning icon. Ordinary context for A, B and time uses regular formatting. When B has no means, the existing backend mapping can supply its instantaneous counterpart, for example `utci_av` → `utci` and `bio_mrt_av` → `bio_mrt`. The B map then says “instantaneous value” and the daily cycle also identifies the difference in time basis. Quantities missing from B, such as PT in surface mode, are left missing. Maps and table rows follow the groups Comfort, Radiation, Surface, Air and Energy balance. The same order applies to the map groups under **Selected simulation**, with the existing order within each group.

**Export for QGIS** exports available quantities from the KlimaCheck catalogue as GeoTIFFs using the case’s stored spatial reference, one band per output time, with local time as the band name. A QML file beside each raster supplies its fixed colour scale. QGIS loads it when adding the layer. With the comparison from the current tab, the export also includes `<größe>_minus_vergleich.tif`. The location comes from the stored case, also for a refined grid; if it is missing, the export names the reason. Band names give the local time with the run’s fixed offset to UTC and, for potential temperature and wind, the height shown on the map (difference rasters: both heights if they differ). The comparison is the baseline in **Compare interventions** or B in **Compare simulations**. Measurement points and areas are in `messpunkte.gpkg`, their daily cycles in `tagesgang.csv`, and the contents are listed in `README.txt`. The web export includes all available catalogue quantities and output times; the time slider and group selection do not restrict it. PALM original fields and spatial volume sections are outside this raster export. Use the raw archive under **Download** for the existing NetCDF files. The export is stored under `KC_DATEN/exporte/` and downloads as a ZIP. On the command line use `python3 -m klimacheck_web.export <fall> [--vergleich <fall>]`. For a whole project, use `site/projekt.sh <projekt> export`. Cases go to `<projekt>/export/<fall>/` and variants compared with the baseline go to `<projekt>/export/<variante>_gegen_ist_<klima>_<rechnung>/`.

**Run report** (command line): `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>` writes `<fall>_bericht.html` once with a table of contents, a summary, PALM adaptations, **Inputs and provenance** (site package with provenance, build warnings and corrections, and weather with the measured series’ `HERKUNFT.md`), **Material sources** (soil and building records from the version of the package used in the run, with values and provenance, and intervention catalogue materials with their PALM values), scenario, forcing, indicators within the study area, **Outputs** (what goes into the archive, analysis and raw packages), and checksums. It also writes JSON and `.sha256` (`web/klimacheck_web/laufmappe.py`). From 22 November 2026 the package version uses `<fall>_paketstand/`, copied during case building. For other cases use the package matching the case recipe checksum, or the package valid at build time (the current package or the first `.sicherung` after the build). If the version cannot be substantiated, the report says so. For earlier runs, `… -m klimacheck_web.bericht <fall>|alle --fassung2` writes a second edition, `<fall>_bericht_v2.*`, alongside the first and copies it to the archive if the run is already there. The **Report** button then shows the second edition. `… -m klimacheck_web.bericht <base_run> --vergleich <scenario_run>` writes the **Base run − Scenario run** comparison as `.de.html`, `.en.html`, `.json` and `.sha256` to `vergleich/` in the base run’s job directory; under **Compare simulations**, the **Comparison report** button generates and opens the same report for A and B in the browser. Positive temperature differences indicate cooling in the scenario run. The table pairs outputs by local time and shows both local times; outputs without a partner are listed without metrics. The comparison checks array shape, the stored coordinate reference system and the affine transformation of the evaluation core. A missing or mismatched spatial reference prevents the comparison report from being written.

**Compare interventions** shows **scenario − baseline** for each selected scenario. Choose the baseline explicitly, particularly if the confirmed site survey is a separate scenario. The initial selection looks for a baseline run and selects scenarios with the same mode and weather. Also check the date, time window, spatial reference, grid, output times and other settings. The initial selection checks only part of these conditions.

All displayed scenarios use the same colour scale. For temperatures, blue means a decrease and red an increase relative to the baseline. The scenario’s learning objective appears below its name when supplied. A message identifies a missing variable or output time.

**Link to the view.** **Copy link** records the project, scenario, selected run, results tab, comparison run, time and display options in the browser address. The recipient needs access to the same instance with the necessary permissions. Measurement points are stored locally in the browser.

**Surface energy balance:** Select this quantity in the daily cycle to see net radiation, sensible and latent heat flux and ground heat flux at the first measurement point through the day (PALM `rad_net*`, `shf*`, `qsws*`, `ghf*` in W/m², using PALM’s sign convention). The chart shows where the incoming energy goes and helps explain surface heating. Ground heat flux is available where the run provides it for natural surfaces in the land surface model.

**Soil temperature by depth:** In the daily cycle under **Combined**, this shows the temperature in the soil or paving below the first point, from the surface to just under 3 m (PALM soil layers, layer centres from 0.5 cm to 2 m). Each output time has a line, from blue early to red late. Black marks the selected time, and a dashed line marks the selected comparison. The depth axis uses a square-root scale to make the thin upper layers legible. Compare how far daytime heat penetrates under, for example, a synthetic sports surface and grass. Values apply to land surface model surfaces (soil, grass, paving and sports surfaces), excluding roofs, walls and water. The source is the 3D `t_soil` output (`land_surface_model_mod.f90`, `lsm_data_output_3d`), when provided by the run. The LES output level **all** also requests wall temperatures for each wall layer and direction, for example `usm_t_wall_2_south`. These building fields belong to the extended output. The **Soil temperature by depth** chart continues to show the soil layers from `t_soil`.

- **Perceived heat (UTCI)** uses the colours of the UTCI heat stress classes, with the share of the area in each class. The thresholds are no heat stress below 26 °C, moderate from 26 °C, strong from 32 °C, very strong from 38 °C and extreme from 46 °C. See [Bröde et al. 2012](#lit_broede2012). PALM’s perceived temperature PT is an alternative in LES. PET is not calculated.
- **Mean radiant temperature (T_mrt)** and **Surface temperature** use a colour scale and show the mean.

Every further output (Θ, wind, fluxes, PALM-BIO UTCI …) is shown below the three results maps in collapsible groups, with tree crowns outlined. Θ and wind carry the height of the output used at the selected time (1.5 m only at 1 m layer thickness). Wind as a time mean is the magnitude of the mean wind vector. PALM-BIO quantities (bio_utci, bio_utci_av, bio_perct) are marked “PALM-BIO, flawed inputs”: PALM-BIO takes the wind as the sum of the component magnitudes, the air temperature without air pressure, and air and wind one cell below the radiant temperature; the values serve for comparison only. The **Original PALM fields** panel provides supported XY and terrain-following mask output fields. Air-volume fields theta, q, u, v and w are available separately under **Spatial section**.

**Measurement points:** Click a result map to set a point (P1, P2 …), or drag to select an area (F1 …, mean across the included cells). Up to eight are saved in this browser for the site, as coordinates on the ground, and available for each simulation, also with a finer grid. If a point lies outside a simulation, it shows “outside this run”. **Daily cycle** shows how values change over time for the selected quantity. It starts collapsed when there are no points and opens when you add the first point or area. The points appear on every result map. With a comparison (B, the baseline, or the selected comparison simulation) choose **A and B** (comparison dashed) or **Difference A − B**. Select chart or table. The chart’s vertical line marks the selected time. Click the chart or drag the marker to choose the nearest available output time. The maps update when you release it. **CSV** downloads the values. For a simulation in progress, the daily cycles grow as new outputs become available, checked every 15 s.

When changing simulation, the slider selects the output nearest 15:00 local time. The slider selects a time of day: each map shows the output of its quantity at that time. If there is none, it shows “No output at hh:mm”. **Means** selects means over the output interval in place of instantaneous values. Values are limited to the core (study area).

| Quantity                              | Inputs and limits                                                                                                                                                                                                                                                                                                                                                                                  |
|---------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Air temperature at 2 m                | PALM’s diagnostic above the local surface. The results view offers it for modes that update this diagnostic.                                                                                                                                                                                                                                                                                       |
| Potential temperature and wind        | Terrain-following mask output when available, otherwise the relevant stored XY level. Labels identify the location. Surface-mode air and wind are prescribed.                                                                                                                                                                                                                                      |
| UTCI from LES                         | KlimaCheck prefers terrain-following mask fields. Otherwise it uses available 2 m/10 m diagnostics, then a fixed XY plane near 1.5 m. The current reader also requires the fixed XY fields when using masks or diagnostics.                                                                                                                                                                        |
| UTCI from averaged inputs             | KlimaCheck computes the index from averaged meteorological fields. Averaging the individual UTCI values over time can give a different result.                                                                                                                                                                                                                                                     |
| UTCI from surface mode                | Computed from prescribed air and humidity, the radiation field and 10 m profile wind. Wind is limited to 0.5–17 m/s for the polynomial.                                                                                                                                                                                                                                                            |
| PALM-BIO quantities and PT            | From the BIO outputs actually available in an LES run. PT and UTCI use different human models.                                                                                                                                                                                                                                                                                                     |
| Surface-mode mean radiant temperature | From PALM’s radiation model. The 3D column evaluation requires suitable stored MRT values. Missing values remain empty.                                                                                                                                                                                                                                                                            |
| Direct solar radiation                | From `rtm_rad_inswdir_up` on ground and roofs.                                                                                                                                                                                                                                                                                                                                                     |
| Direct sun (%)                        | Direct solar radiation divided by the domain reference for the same output time. Cropped runs use the reference stored in the manifest before cropping.                                                                                                                                                                                                                                            |
| Sunshine duration                     | The map counts only the part of each output interval within the last 24 hours. Solar elevation must be at least 3° and direct normal irradiance must exceed 120 W/m². With a known output cadence, missing outputs do not extend the next interval. The daily cycle shows the running total for all outputs. QGIS export writes the map total as a single raster band with `time_aggregation=sum`. |

KlimaCheck limits the 10 m wind for UTCI to the range used by the polynomial. Missing or invalid other inputs can produce empty values. The computational paths are specified in [comfort evaluation](belege/core/klimacheck_core/komfort.py) and [result processing](belege/web/klimacheck_web/ergebnisse.py). See [Bröde et al. 2012](#lit_broede2012) and [Tartarini and Schiavon 2020](#lit_tartarini2020) for the UTCI method.

**Comparison and time reference.** Maps compare the selected output with a partner output at the matching local model time, allowing a difference of up to 0.26 hours. If a partner lacks an averaged value, its corresponding instantaneous value may be used. The display identifies this change in time reference. Missing quantities and incompatible grids are reported.

**Compare interventions** shows scenario − baseline. **Compare simulations** and its comparison report show A − B. If A is the baseline and B the intervention, cooling in the intervention is positive. The report pairs outputs by local time like the maps, at most 936 seconds apart, and lists both local times. It lists outputs without a partner with their time but without metrics. If the runs compute different days, for example today against a test reference year, the map, diurnal cycle, report and QGIS export name both days; the comparison remains possible.

LES instantaneous values can fluctuate with turbulence. Use suitable area means and averaged inputs when comparing. Interpreting a difference requires comparable weather, model and output settings.

<a id="docs-web-de-anleitung--größen-in-der-ergebnisansicht"></a>

### Quantities in the results view

**Illustrated explanations:** Select **i** next to the daily cycle quantity, in **Compare interventions** or in the three map titles. The window explains what the selected quantity measures and what it depends on, with an explanatory diagram. The illustrations are schematic. The same explanations appear under **Quantities explained** at the end of this help page. The topics are registered under `themen` in `web/klimacheck_web/groessen.json`, the current interface and help page use the language catalogues for the explanations, and the diagrams are in `web/klimacheck_web/static/groessen/`.

The quantity list of the daily cycle and the further outputs group the quantities into Comfort, Radiation, Surface, Air and Energy balance. Hover over a quantity for a plain-language explanation. After selection it remains in the list’s tooltip. Groups, units and scales are defined in `web/klimacheck_web/groessen.json`.

The results view hides **Air temperature at 2 m** in surface mode. PALM’s 2 m and 10 m diagnostics stay at their initial profiles during spin-up (see [Methods, outputs (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--anfang)) and are labelled accordingly in the raw output.

The normal view includes T_mrt, UTCI, wind, **air temperature at 2 m** (PALM `ta_2m*`, temperature 2 m above the local surface with pressure at that height), and surface temperature. The Research level adds potential temperature Θ. **Original PALM fields** shows individual fields from the NetCDF output in their stored units. The label identifies how the value is located in space and time.

| Label                                           | Meaning                                                                                                                               |
|-------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------|
| Plane x m above the lowest point                | Horizontal section at a fixed elevation above the lowest point in the area. Where terrain is higher than the plane, there is no value |
| nth grid level above ground (terrain-following) | LES mask output follows terrain. On a 1 m grid, the first level is 0.5 m and the second 1.5 m                                         |
| At the surface or 2 m/10 m above ground         | PALM quantities with `*`, one value per column at the surface (e.g. `tsurf*`) or diagnosed at 2 m or 10 m above it                    |
| Instantaneous value                             | Value at the exact output time, subject to turbulent fluctuations                                                                     |
| Mean over the output interval                   | Mean over the output interval preceding the output time, smoother and more suitable for comparisons                                   |

For water surfaces, the builder first uses your explicit case setting, then an available daily mean from the weather series’ water sensor, the weather profile or the site value, in that order. If none is available, it uses an explicitly documented seasonal assumption. The case records the water temperature.

<a id="docs-web-de-anleitung--logs-und-protokoll"></a>

## 11. Logs and activity history

For an aborted case, **Why?** shows the available error message or the relevant excerpt from the log. When your profile allows diagnostics, **Log** opens the excerpt under **Plan simulation → Logs**. You can reload the view and download an existing log file. Opening an editor on the server is available to eligible local sessions without a signed-in access account. With an access account, the file is downloaded even on the server. KlimaCheck writes its own messages in the language chosen when the operation began. PALM and PALM-meteo write their own logs.

The activity history lists site actions with UTC timestamps and their recorded details. It does not replace detailed build and PALM logs.

See [Admin help (Volume 2)](band2.en.md#docs-web-de-adminhilfe--pipelineübersicht-im-adminbereich) for cross-project logs and queue management.

<a id="docs-web-de-anleitung--schaltflächen"></a>

## 12. Buttons

| Area                        | Control                                                                                                                                                | Action                                                                                                                                    |
|-----------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| Study area                  | Site, Scenario                                                                                                                                         | Load a site package or scenario (`ist` = baseline)                                                                                        |
| My work                     | Copy as own project                                                                                                                                    | Create a project from a template available to your account                                                                                |
| Toolbar                     | Open learning path                                                                                                                                     | Open the assigned learning path                                                                                                           |
| Header                      | Plan a case                                                                                                                                            | Jump to the case form in Plan simulation                                                                                                  |
| Header                      | Level                                                                                                                                                  | Choose Simple, Teaching or Research; only with more than one allowed level                                                                |
| Each column                 | Collapse / edge handle                                                                                                                                 | Collapse the column to the edge or expand it again                                                                                        |
| Header                      | Help                                                                                                                                                   | Open this page                                                                                                                            |
| Header                      | Log out / switch access                                                                                                                                | End the access of this browser; projects and simulations remain                                                                           |
| Header                      | News                                                                                                                                                   | Read a news item from the administration (only when one exists)                                                                           |
| Study area                  | \+ Project                                                                                                                                             | Create a new project at the site of the selected project (own variants, cases, results)                                                   |
| Model building              | Map existing conditions, Review existing conditions                                                                                                    | Open the mapping tools, or check the model state and baseline confirmation                                                                |
| Model building              | Assign to selected feature                                                                                                                             | Take the object selected in the source map (point as tree, area as surface material) with its source into the scenario as an intervention |
| Scenario                    | Save description                                                                                                                                       | Store description and learning objective in the scenario file                                                                             |
| Scenario                    | Load own versions                                                                                                                                      | Load saved states of the variant for selection, to copy one of them                                                                       |
| Simulation                  | Plan, Logs                                                                                                                                             | Tabs for simulation planning and for logs                                                                                                 |
| Weather                     | Save as profile                                                                                                                                        | Save the weather fields as an own profile (`heisser_tag` stays fixed)                                                                     |
| Logs                        | Open in editor                                                                                                                                         | Open the log in an eligible local session without an access account; otherwise Download                                                   |
| Learning path               | View the place on the map, Place a tree as an intervention, Unseal an area, Compare existing results, Plan a case, Open observations and model results | Map actions of a learning path step (section 9)                                                                                           |
| Study area                  | View                                                                                                                                                   | Material, soil profiles, provenance, unassigned surfaces or building height (inputs only)                                                 |
| Study area                  | +, −, Fit entire area (Ctrl + mouse wheel)                                                                                                             | Zoom in, zoom out, show full area                                                                                                         |
| Results maps                | −, +, ⟲, ⤢                                                                                                                                             | Zoom out, zoom in, show full map or open a movable and resizable window (Esc closes it)                                                   |
| Study area                  | Aerial image, Opacity, Choose overlay                                                                                                                  | Show aerial imagery or choose and upload a georeferenced GeoTIFF as a drawing guide                                                       |
| Scenario                    | Create                                                                                                                                                 | Copy the selected scenario to create a new one                                                                                            |
| Scenario                    | Export / Import                                                                                                                                        | Download a scenario as JSON or create one from checked JSON                                                                               |
| Scenario                    | Archive / Restore                                                                                                                                      | Move the variant to the archive or return it to the active list. Files and results remain available.                                      |
| Scenario                    | Description, Learning objective, Save                                                                                                                  | Store the variant text in the scenario file                                                                                               |
| Interventions               | Info                                                                                                                                                   | Click a location for details                                                                                                              |
| Interventions               | Undo last intervention                                                                                                                                 | Undo (formerly in the Scenario tab)                                                                                                       |
| Interventions               | Surface material / Soil profile                                                                                                                        | Choose a rectangle, polygon or circle under **Shape** and map the area                                                                    |
| Interventions               | New building, Demolition, Change building                                                                                                              | Draw a building with height, type and material, demolish it, or change the entire building                                                |
| Interventions               | Paint vegetation                                                                                                                                       | Apply tree cells or hedges, or remove vegetation, in a circle (vegetation level 1)                                                        |
| Interventions               | Tree / Remove tree                                                                                                                                     | Place an ellipsoid tree or remove the nearest one (vegetation level 2)                                                                    |
| Interventions               | PALM tree / Remove PALM tree                                                                                                                           | Use palm_csd for a tree of a given genus (vegetation level 3)                                                                             |
| Case form, Weather step     | Weather, Daily cycle                                                                                                                                   | Choose a weather profile and plot its daily cycle                                                                                         |
| Case form                   | New case                                                                                                                                               | Leave the template and start a new case with the defaults                                                                                 |
| Simulation                  | Edit as a copy                                                                                                                                         | Open a saved recipe as a new case (current state, editable within your permissions)                                                       |
| Simulation                  | Repeat unchanged                                                                                                                                       | Open a saved recipe as a template and save it as a new recipe                                                                             |
| Simulation                  | Build inputs only / Start with this recipe                                                                                                             | Build the displayed recipe and optionally add it to the queue                                                                             |
| Table                       | Continue from save point                                                                                                                               | Queue a saved or aborted LES again from the last save point                                                                               |
| Table                       | Start / Restart                                                                                                                                        | Start a prepared or aborted simulation from the beginning; with a save point only after confirmation                                      |
| Table                       | Create again with a larger buffer                                                                                                                      | Aborted LES: create a new case from the recipe with the next level of the same card in the case form; does not start                      |
| Results                     | Download                                                                                                                                               | Download archived results as ZIP. Pack all run files on the server and download the raw tar archive with its checksum                     |
| Table                       | Profiles                                                                                                                                               | Show hourly boundary profiles for Θ, q and wind as chart or table                                                                         |
| Table                       | Report                                                                                                                                                 | Open an available run report in a new tab                                                                                                 |
| Table                       | Note                                                                                                                                                   | Record purpose, tags and a run note afterwards (`<fall>_notiz.md`)                                                                        |
| Table                       | Log (from Teaching with diagnosis) / Why?                                                                                                              | View logs or error lines explaining an abort                                                                                              |
| Table                       | Archive / Restore                                                                                                                                      | Hide an inactive run of your own or restore it to the active list                                                                         |
| Logs                        | Reload / Download                                                                                                                                      | Update the display or download an existing log if diagnostics are allowed                                                                 |
| Results                     | Simulation, Means, Time                                                                                                                                | Select simulation and time                                                                                                                |
| Results                     | Compare interventions: Quantity, Baseline, Variants, Reload                                                                                            | Show the difference between each variant and the baseline, side by side                                                                   |
| Results                     | i by selectors and map titles                                                                                                                          | Open an illustrated explanation of the selected quantity                                                                                  |
| Results                     | Compare interventions, Compare simulations, Selected simulation tabs                                                                                   | Choose the results view                                                                                                                   |
| Results                     | Compare simulations: B, Groups, Reload                                                                                                                 | Show all selected quantities for A, B and A − B with a table                                                                              |
| Results                     | Export for QGIS                                                                                                                                        | Export GeoTIFF, QML, GeoPackage and CSV as ZIP and under KC_DATEN/exporte                                                                 |
| Results                     | Scale, Copy link                                                                                                                                       | Choose a fixed or data-driven colour scale and copy a link to the current view                                                            |
| Interventions               | Green the facade, Green the roof                                                                                                                       | Drag over buildings to assign a share of green wall or roof cover                                                                         |
| Results                     | Direct solar radiation, Direct sun, Sunshine duration                                                                                                  | Display available PALM radiation and shade output                                                                                         |
| Case form, Computation step | Buffer, Surroundings m, Transpiration                                                                                                                  | LES: buffer cards; RANS: factor · h_max; surface: fixed narrow edge. Set surroundings and crown transpiration where permitted             |
| Columns                     | Drag divider, double-click                                                                                                                             | Adjust or reset column widths                                                                                                             |
| Results maps                | Selector above first map                                                                                                                               | Display UTCI (KlimaCheck) or PT (PALM, LES only)                                                                                          |
| Results maps                | Click / drag on a map                                                                                                                                  | Add a measurement point or area                                                                                                           |
| Measurement points          | Quantity, View, CSV, Remove all, ×                                                                                                                     | Select a daily cycle, view as chart or table, download values and remove points                                                           |

<a id="docs-web-de-anleitung--probleme-lösen"></a>

## Troubleshooting

- **A project or scenario is missing.** Check that you signed in with the right account and look in **Archive**. The project administrator can check access and editing permissions.

- **An action is missing or disabled.** Check your account, your role in the project and your profile. You can copy a shared project into a project of your own in **My work**. In a project where you are a member, you change only your own variants; copy someone else’s variant first ([Variants](belege/docs/web/en/anleitung.md)).

- **A run is waiting or shows no progress.** Check its status in the site’s simulation list. It shows the reason for waiting or the current computation phase as soon as a progress value is available. If “Waiting for resource check” persists, the administration checks whether the worker is running. Closing the browser does not stop the job.

- **A result quantity or output time is missing.** Check the selected run, time and simulation mode. For active runs, select **Reload** to show the outputs available so far.

- **Continue after an interruption.** If an LES offers **Continue from save point**, this uses its latest usable save point. **Restart** begins from scratch and discards previous output and save points after confirmation. A larger buffer needs a new case; the old save point does not fit the new grid.

- **A spatial section is missing.** Check mode, completion status and saved output level. The panel reads finished LES volume fields. A map from XY output cannot replace those fields.

- **The export contains more times than the map.** The QGIS button exports all available catalogue quantities and times. Use the NetCDF files in the raw archive for volume fields.

<a id="docs-web-de-anleitung--bekannte-grenzen"></a>

## 13. Known limitations

- Permeable shade sails are not available as an intervention. An opaque shade roof is available; its grid thickness does not demonstrate thermal accuracy for a thin fabric.
- The tree library includes only values supported by literature. Any missing value uses the palm_csd default.
- Memory requirements are estimated before startup. Unexpected growth in other programs can reduce the available reserve. The scheduler then holds back further cases, while existing simulations continue.
- Assess agreement with measurements for the specific model and study question. An idealised day, measured series or prepared test reference year as forcing alone does not establish agreement between results and measurements.
- Surface computation prescribes air and wind. LES needs a flow adjustment period whose end is not determined per case. RANS remains an experimental short flow test (section 8).
- Extending the output selector exposes existing fields but does not add outputs missing from earlier runs. Subsetting and output level limit later sections (section 10).
- The map follows the model grid. On a rotated grid, model axes differ from geographic east and north. The coordinate readout identifies the stored spatial reference.

<div id="science--anfang">

</div>

<a id="science--science-physikalische-grundlagen-und-zulässige-näherungen"></a>

# SCIENCE – physical basis and permissible approximations

[Deutsch](#science--anfang) · [English documentation (Volume 2)](band2.en.md#readme--deutsch)

This normative summary states what is calculated, which approximations apply and where they are justified. For details and sources, see the [diurnal LES method (Volume 2)](band2.en.md#docs-palm-methode-les-tagesgang--anfang), [forcing pathways, requirements and adapters (German) (Volume 2)](band2.en.md#docs-palm-antrieb-wege--anfang), [greening (Volume 2)](band2.en.md#docs-palm-begruenung--anfang) and [analysis (German) (Volume 2)](band2.en.md#docs-auswertung-konzept--anfang). Decisions are recorded in [DECISIONS.md (German)](belege/DECISIONS.md).

<a id="science--grundsätze"></a>

## Principles

- **PALM solves flow, energy balance and radiation.** KlimaCheck adds its own calculations for weather forcing, initialisation, vegetation representation and analysis. These include temperature and humidity with a consistent pressure reference, the annual soil temperature wave, HOSTRADA radiation, canopy representation, UTCI and sunshine hours. [Calculations and evidence (Volume 2)](band2.en.md#docs-palm-eigene-physik--anfang) · [Weather data interface (Volume 2)](band2.en.md#docs-meteo-schnittstelle--anfang).
- **New LES cases receive six corrections to PALM.** They cover three boundary treatments, vectorisation, the synthetic turbulence generator filter and the 2 m humidity diagnostic. Descriptions, PALM source locations and verification records accompany the [GPL patch (Volume 2)](band2.en.md#docs-palm-palm-source-corrections--anfang).
- **Weather forcing, initialisation and analysis geometry are separate.**
- **Comparisons require matching grids and compatible output times.** The common h_max determines the starting point for the domain height. The analysis checks the actual raster reference and pairs local output times. The forcing and calculation profile must also match to interpret differences as intervention effects. [Comparison report (German) (Volume 2)](band2.en.md#docs-auswertung-konzept--lauf--und-vergleichsbericht).
- **The physical complexity follows the research question.** Every approximation is named and each model adjustment is visible for the case (`palm_anpassungen` in the build record, log, report and interface).

<a id="zwei-rechenarten"></a>

<a id="science--rechenarten"></a>

## Simulation modes

|                                                                       | Diurnal LES (main workflow)                                                                                                                                                                                                                                            | Surface mode (fast)                                                                                                                                                          |
|-----------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Calculation                                                           | Building-resolving LES with offline nesting, Dirichlet conditions at the sides and top, synthetic inlet turbulence, and mixed-layer forcing from diurnal temperature and humidity profiles. [ADR 0003 (German)](belege/docs/adr/0003-les-tagesgang-offline-nesting.md) | PALM spin-up with prognostic surface and radiation processes and prescribed air and wind. Flow is not solved.                                                                |
| Interpretation                                                        | Model values within the method’s scope. Agreement with local observations needs separate evidence.                                                                                                                                                                     | Conditional model estimates of surfaces, T_mrt and derived UTCI under prescribed air and wind. Spatial differences arise almost entirely from T_mrt and surface temperature. |
| Near-surface diagnostics (`ta_2m`, `theta_2m`, `qv_2m`, `wspeed_10m`) | PALM diagnostics, where available. The [restriction for layer spacings other than 1 m (Volume 2)](band2.en.md#docs-palm-eigene-physik--auswertung) applies to the interpolation branch of `qv_2m`.                                                                     | Initial profile values, hidden in the interface.                                                                                                                             |
| Observed radiation                                                    | Used.                                                                                                                                                                                                                                                                  | PALM uses clear-sky radiation during spin-up with `external` configured (accepted in DECISIONS, 13 November 2026).                                                           |

The experimental **RANS mode** uses `TKE-l`, periodic lateral boundaries and a logarithmic initial wind profile. A 15-minute airflow simulation follows the surface spin-up by default. The case builder writes the profiles into the PALM namelist. [RANS workflow (Volume 2)](band2.en.md#docs-palm-experten-referenzfaelle--experimenteller-rans-rechenweg) · [Case recipe (German) (Volume 2)](band2.en.md#spec-fallrezept--anfang).

An absolute numerical model value requires evidence before it can be used as a prediction for a particular measurement situation. Interpretation in surface mode must state the prescribed weather, clear-sky radiation and fixed soil moisture. Taking the difference between variants provides no empirical evidence on its own. This clarification leaves the computation and model assumptions as documented.

<a id="science--nicht-zulässig"></a>

## Prohibited interpretations and practices

- Presenting conditional model values as validated real heat exposure without evidence of agreement, or claiming the surface mode predicts local 2 m air temperature.
- Interpreting differences between cases with different grids, forcing or calculation profiles as intervention effects. The interface displays a warning under **Compare simulations**.
- Describing a successful parity or energy test as validation.
- Applying model adjustments silently. The build record and report list each adjustment.

<div id="docs-palm-schattenkontext--anfang">

</div>

<a id="docs-palm-schattenkontext--schattenkontext-wie-weit-muss-die-umgebung-ins-modell"></a>

# Shadow context: how much of the surroundings must enter the model?

[Deutsch](#docs-palm-schattenkontext--anfang)

Status 11.11.2026, following external review E4. **Implemented in simplified form (decision 11.11.2026):** Surroundings are selected manually. The case builder accepts a surrounding ring (`fall_bauen.py --kontext`, available from the Teaching level under Calculation in the case form). PALM computes the buildings and surfaces in that ring as far as the mapped package extends. Analysis uses the courtyard core. New [browser imports (Volume 2)](band2.en.md#docs-opendata-abruf--anfang) include 100 m of surroundings on each side. “Surroundings m” determines how much enters the calculation. The table below helps select a ring; automatic selection, proposed below, remains deferred.

**Scope (status 22.12.2026):** The table and rule of thumb were calculated for the earlier analysis window with solar elevation above 30° (11.11.2026). The ring is still chosen manually (DECISIONS 11.11.). Shadows and sunshine duration come from PALM output (DECISIONS 05.12.). At low solar elevations, buildings outside the ring may cast missing shadows; at 5°, shadow length is 11.4 H.

<a id="docs-palm-schattenkontext--problem"></a>

## Problem

`fall_bauen.py` clips the package to the core (`dynamik_ausdehnung`) and the selected surrounding ring. Depending on the simulation mode, a uniform grass buffer is added outside. Buildings outside the clipped area cannot shade the courtyard. Including every possible shadow caster is impractical: at 5° elevation a shadow is 11.4 times the building height, so a 20 m building reaches about 230 m.

<a id="docs-palm-schattenkontext--ansatz-die-reichweite-folgt-aus-dem-auswertefenster"></a>

## Approach: reach follows the analysis window

Analysis used solar elevations above 30° (LES window until 21.12.2026). A building of height H at distance d towards the sun shades the courtyard only if d ≤ H / tan(solar elevation). By compass direction, for Cologne (50.94° N, 6.96° E), sampled every 5 minutes (`validation/palm/schattenreichweite.py`):

| Date  | Window (UTC) | East   | South  | West   | North  | H = 20 m: east / south / west |
|-------|--------------|--------|--------|--------|--------|-------------------------------|
| 21.6. | 6.9–16.3 h   | 1.68 H | 0.52 H | 1.72 H | 0.02 H | 34 / 10 / 34 m                |
| 20.7. | 7.2–16.1 h   | 1.70 H | 0.58 H | 1.69 H | 0      | 34 / 12 / 34 m                |
| 1.9.  | 8.1–14.9 h   | 1.55 H | 0.91 H | 1.50 H | 0      | 31 / 18 / 30 m                |

The planning script uses a Fourier approximation for declination and the equation of time. The PALM-compatible solar elevation in `antrieb.py` omits the equation of time. This table is therefore a separate geometric planning aid, rather than a reconstruction of solar positions in a particular PALM run.

Times use UTC as in the tool output. Local summer time on these three dates is two hours later.

For these three dates and the earlier window, the north component reaches about 0.02 H on 21 June and remains zero on the other two dates. East and west reach about 1.7 times the neighbouring building height; south ranges from 0.52 to 0.91 H. Lower sun can require much greater distances.

<a id="docs-palm-schattenkontext--kosten"></a>

## Cost

For a 100 × 100 m legacy courtyard with 20 m neighbours, the July table gives shadow reaches of about 34 m each to the east and west and 12 m to the south. The design of 11.11.2026 compared example grids of 136 × 120 and 188 × 132 cells. Their horizontal areas differ by about 52 %. These figures do not establish current grid planning or a measured runtime increase; vertical resolution, simulation mode and other settings also affect cost. In this window the earlier Helios extent (courtyard + 50 m) covers eastern and western neighbours up to about 29 m tall, provided their buildings lie within the package extent actually used.

<a id="docs-palm-schattenkontext--grenzen"></a>

## Limits

- Shadows are long before the window begins. Surfaces therefore enter the analysis window with a thermal history that omits distant context. PALM runs the surfaces for 24 h during standard spin-up; this discrepancy is not quantified here.
- Terrain such as hills is not included in this geometric estimate.
- The solar equations are approximations. The [external review dated 11.11.2026](belege/docs/external-review.md) reports maximum differences between `antrieb.sonnenhoehe` and NREL-SPA of 1.056° on 20 July and 1.806° on 20 March. The earlier “up to 1.1°” statement thus referred to the July date, rather than the whole set of tested dates. An assumed difference of 1.1° at 30° elevation gives reaches of 1.66 H to 1.81 H instead of 1.73 H, below 5 %. This comparison does not test the planning script’s separate solar equation.

<div id="spec-vergleichsbericht--anfang">

</div>

<a id="spec-vergleichsbericht--vergleichsbericht"></a>

# Comparison report

German source: [vergleichsbericht.md](#spec-vergleichsbericht--anfang).

The command `python -m klimacheck_web.bericht BASIS_LAUF --vergleich SZENARIO_LAUF` defines the roles. The report calculates **Base run − Scenario run**. Positive temperature differences mean lower values (cooling) in the scenario run. Both HTML language versions and the JSON identify the runs and the calculation direction.

<a id="spec-vergleichsbericht--raumbezug"></a>

## Spatial reference

The map API and comparison report check the same stored core grid: raster shape, coordinate reference system and affine raster transformation must match. The basis is the INPUT static file and stored core mask, not the project state, which may have changed since. A missing or differing spatial reference blocks the comparison report. Different computational buffers are allowed if the evaluated core is identical.

<a id="spec-vergleichsbericht--zeit-und-aussage"></a>

## Time and interpretation

The report pairs by local time (since 28 December 2026, `bericht.zeitpaare`): the local time of an output is `ortszeit_null_h + zeit_s/3600`, without modulo 24, as in the map in `server.ergebnis`. A pair is formed only if both outputs are each other’s nearest neighbour (the earlier one in a tie) and no more than `ergebnisse.VERGLEICHSTOLERANZ_S` (936 s) apart; each output is used at most once. Example: base 12:00, 12:15, 12:30, 12:45 versus scenario 12:15, 12:30, 12:45, 13:00 gives three pairs with a gap of 0; 12:00 and 13:00 remain unpaired. The difference bands of the QGIS export pair using the same function. Each row carries both indices (`index_a`, `index_b`) and both model local times. Unpaired outputs receive no metrics; the report lists their number and times for each variable (JSON `unterschiede.ohne_partner`). If there is no pair at all, text appears instead of the table. The same tolerance applies to the map, daily cycle, cross sections, QGIS export and the interface (`/api/groessen`, field `vergleichstoleranz_s`).

If the runs calculate different days (local date of model time 0 from `origin_utc` and `ortszeit.utc_versatz` in `fall.json`, `ergebnisse.lauftag`), the map, daily cycle, comparison report and QGIS export name both days (notice `day_differs`). This is only a notice, not a block; if the information is missing, it is omitted. An assessment of a measure’s effect still requires comparable computational conditions. The interactive map view calculates A − B in the selected order.

<a id="spec-vergleichsbericht--ablage-und-webabruf"></a>

## Storage and web retrieval

New reports are called `<basis>__<szenario>_vergleich.*` and are stored in `vergleich/` of the base run. Both HTML language versions (`.de.html`, `.en.html`), `.json` and `.sha256` are generated together from the same JSON data and are not overwritten. Retrieval makes the report available once the manifest is published. After an interruption, a repeated call resumes publication. Archived reports and older `*_ist_minus_soll.*` files remain unchanged and readable. The JSON metadata `comparison` identifies `base_run`, `scenario_run`, `direction` (`base_minus_scenario`) and `time_pairing` (`local_time`; reports before 28 December 2026: `output_index`).

Under **Compare simulations**, the comparison report for A (base run) and B (scenario run) can be generated when needed (`POST /api/lauf/vergleichsbericht`) and opened in the selected interface language (`GET /api/lauf/vergleichsbericht`, checked against the `.sha256` file). Read-only access (observers, guests, admin view as an access role) opens existing comparison reports without write access.

<a id="spec-vergleichsbericht--grenzen-28.12.2026"></a>

## Limitations (28 December 2026)

The moisture information for each run comes from `<fall>_fall.json`. The report preferentially shows `boden.feuchte_gerechnet_m3m3`. These are the values after limiting to the saturation of the dominant soil type for soil initialisation. If limiting occurred, the report also states the entered values. The actual limiting in PALM occurs per surface and layer. If the information is absent from the case, “not saved” appears (B19). An entered initial profile may come from measurements. The provenance of the entered values cannot be inferred from this report row. If either run has PALM-BIO outputs, the report names their incorrect input values (`comparison_report.limit.palm_bio`, B21).

<a id="groessen"></a>

## Quantities and interventions explained

The **i** button beside selection lists and map titles opens the same texts and diagrams. The diagrams illustrate the concepts.

<a id="thema_utci"></a>

### Perceived heat (UTCI)

<img src="grafiken/26b6017dfe89e483abef.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Perceived heat (UTCI)" />

UTCI combines air temperature, humidity, wind and mean radiant temperature into a temperature index for a reference human model. KlimaCheck uses the UTCI polynomial. For LES it uses available terrain-following fields, otherwise 2 m/10 m diagnostics or a fixed XY plane. Surface mode uses prescribed air and wind. Calculation limits the 10 m wind to 0.5–17 m/s. UTCI computed from averaged inputs can differ from the average of individual UTCI values. Thresholds at 26, 32, 38 and 46 °C indicate increasing heat stress. Values below 26 °C can include cold stress. PALM-BIO values are identified as separate quantities.

Quantities: `utci`, `utci_av`, `bio_utci`, `bio_utci_av`

<a id="thema_pt"></a>

### Perceived temperature PT

<img src="grafiken/26b6017dfe89e483abef.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Perceived temperature PT" />

PALM calculates perceived temperature PT using the Klima-Michel model in LES runs only. Like UTCI, PT combines the effects of air temperature, humidity, wind and radiation on a person. It uses a different model of the human body. Compare PT values with other PT values, and UTCI values with other UTCI values.

Quantities: `bio_perct`

<a id="thema_mrt"></a>

### Radiation affecting the body (T_mrt)

<img src="grafiken/5abc528c0c875be2963a.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Radiation affecting the body (T_mrt)" />

Mean radiant temperature T_mrt describes a uniform environment with the same radiant heat exchange as at the location considered. It includes direct and diffuse solar radiation, reflections and thermal radiation. In the model, shade, surfaces and buildings can change this exchange. Warm surrounding surfaces can still contribute to radiant exposure in shade. Check the change in the computed pair of runs.

Quantities: `bio_mrt`, `bio_mrt_av`

<a id="thema_sonne"></a>

### Direct sun, shade and sunshine duration (PALM)

<img src="grafiken/54eaf8a218d0307035bd.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Direct sun, shade and sunshine duration (PALM)" />

All three quantities are derived from the same 3D output rtm_rad_inswdir_up of PALM's radiation model on ground surfaces and roofs. Direct solar radiation (W/m²) shows the direct solar energy actually reaching each surface: 0 W/m² in full shade behind buildings or terrain, intermediate values beneath tree crowns depending on leaf area density and path length, and the full value on open surfaces. Direct sun (%) divides this value by the unshaded horizontal irradiance at the same time step, so 0% means full shade and 100% means full sun. Sunshine duration (h) sums over the simulated window (at most one 24-hour day) all intervals in which solar elevation is at least 3° and direct normal irradiance (value divided by sin solar elevation) exceeds the WMO threshold of 120 W/m²; in the daily cycle at measurement points, the cumulative increase is shown.

Quantities: `sw_dir`, `direct_sun`, `sun_hours`

<a id="thema_oberflaeche"></a>

### Surface temperature

<img src="grafiken/38c917d262555c70fc0f.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Surface temperature" />

The temperature of the outermost layer of soil, paving, a roof or a wall. It depends on incoming sunlight, surface brightness (dark surfaces absorb more light), available water for evaporation, and how readily heat is conducted and stored at depth. Dark, dry materials get hottest. Grass and moist soil stay cooler. Water temperature changes little over the day. Hot surfaces warm the air above them and emit thermal radiation towards people.

Quantities: `tsurf`

<a id="thema_luft"></a>

### Air temperature

<img src="grafiken/b70b208d2ea604a4205a.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Air temperature" />

Air temperature at 2 m is a PALM diagnostic above the local surface. KlimaCheck hides it in surface mode because spin-up does not update it. LES computes flow and the temperature distribution. Potential temperature theta is a different thermodynamic quantity. The field label states the height and time reference. Assess an intervention using suitable runs at the same local model time.

Quantities: `theta`, `ta2m`

<a id="thema_wind"></a>

### Wind

<img src="grafiken/8cccf1377ca4afcd95c1.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Wind" />

The wind map shows speed with the height and time reference stated in its label. In LES and RANS, buildings and vegetation can alter the flow. Where mask output is available, evaluation follows terrain, otherwise a stored XY plane. Surface mode displays prescribed, spatially uniform 10 m profile wind.

Quantities: `wind`

<a id="thema_bilanz"></a>

### Surface energy balance

<img src="grafiken/7a3e4f94cc4b08e67d13.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Surface energy balance" />

The surface energy balance compares net radiation with sensible, latent and ground heat fluxes. Values come from PALM using its sign convention. Latent heat flux depends, among other factors, on available water. Ground and paved surfaces belong to the land surface model. Roofs and walls have separate building fields. Missing outputs are identified in the analysis.

Quantities: `rad_net`, `shf`, `qsws`, `ghf`

<a id="thema_tiefe"></a>

### Ground temperature by depth

<img src="grafiken/e569e0bc92e830c168de.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Ground temperature by depth" />

Temperature in layers of soil or paving down to almost 3 m. Heat penetrates from the surface during the day. At night the top layer cools first. The daily cycle is already small a few decimetres down, and the temperature stays almost constant below that. The extent and depth of warming depend on thermal conductivity and heat capacity. This allows comparisons such as Tartan and grass.

Daily cycle, under “Combined”: ground temperature by depth

<a id="thema_gebaeude"></a>

### Buildings: height, type and material

<img src="grafiken/634a7a3b142864b5422e.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Buildings: height, type and material" />

Buildings affect the model through their geometry, radiation and surface properties. LES and RANS additionally compute the deflected flow, LES as a time series and RANS as a mean field. The building type supplies PALM defaults for walls, windows and indoor conditions; custom material records can replace properties. Wall and roof profiles can be selected from the site package or assigned through the material library. Change building affects the group connected along cell edges, including parts with different heights; a shared corner alone is insufficient. Taller buildings can change the grid of new cases; built cases keep their grid. Demolition replaces building cells with the selected ground material.

“Interventions” tab: add, demolish or edit a building

<a id="thema_vegetation"></a>

### Paint vegetation: tree cells and hedges

<img src="grafiken/33a1398b1d34c42590aa.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Paint vegetation: tree cells and hedges" />

The tool paints vegetation cell by cell. Tree cells use a leaf area density of 1.0 m²/m³ from 40% to 100% of the height. Hedges use 2.0 m²/m³ from the ground to the top. Both are legacy assumptions without measurements. If the package has its own hedge LAD raster, new hedges and those with changed height receive values after Pocock et al. (2010), class new hedge; unchanged cells retain their values. Positive custom hedge LAD is distributed over whole layers while preserving the leaf area index. This representation produces no branch areas. Ground material is retained. Parametric trees and PALM trees represent individual crowns. Effects on radiation, air and wind also depend on simulation mode and active modules.

“Interventions” tab: paint vegetation

<a id="thema_baum"></a>

### Parametric tree: height, crown base and radius

<img src="grafiken/a48ca05a76e93323d01e.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Parametric tree: height, crown base and radius" />

A parameter tree is built as an ellipsoid from its height, crown base and radius. Density class sets leaf area density. Catalogue values of 0.5, 1.0 and 1.5 m²/m³ for sparse, medium and dense are assumptions without measurements. PALM uses the crown for radiation and, with an active canopy model, drag and transpiration. Surface mode keeps air and wind prescribed. Assess the effect using a suitable pair of runs.

“Interventions” tab: tree, remove tree

<a id="thema_palmbaum"></a>

### PALM tree: tree by genus

<img src="grafiken/54443f0441fe89f8f1c3.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="PALM tree: tree by genus" />

A PALM tree uses the palm_csd tree generator. Genus and supplied dimensions determine the model crown. Missing values are supplied by the material database with recorded sources, then by the palm_csd defaults. The generator produces leaf and branch area densities on the model grid. The map query and case report show provenance and values used. Check dimensions before accepting a tree, especially with incomplete inventory data.

Under “Interventions”: PALM tree

<a id="thema_begruenung"></a>

### Green facades and roofs

<img src="grafiken/bce75b4df019f0762d2f.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Green facades and roofs" />

Facade and roof greening are set as fractions of building surfaces. For facades choose the ground floor, upper floors or both. Window fraction limits the available green area. Extensive and intensive green roofs use the PALM defaults. PALM applies facade greening to all walls of the selected building column. Compare surface temperature and radiation in computed scenarios to assess the selected greening. For facade greening, PALM uses the greening type of the same building column: the intensive default has a leaf area index of 4, while the extensive type has a leaf area index of 2. Model values depend on this assignment.

“Interventions” tab: green facade, green roof

<a id="eingaben"></a>

## Inputs explained

The interface shows the same texts when you hover over a field or select the **i** button beside it. The source identifies a section of the manual or the methods documentation.

<table>
<colgroup>
<col style="width: 25%" />
<col style="width: 25%" />
<col style="width: 25%" />
<col style="width: 25%" />
</colgroup>
<thead>
<tr class="header">
<th>Field</th>
<th>Summary</th>
<th>Explanation</th>
<th>Source</th>
</tr>
</thead>
<tbody>
<tr class="odd">
<td><span id="par_radius"></span>Surface material: radius</td>
<td>Radius in metres of the circle where the material is applied.</td>
<td>All cells with centres inside the circle receive the selected material. Buildings remain unchanged. Changed cells are marked as explicitly set (provenance code 1).</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_vart"></span>Vegetation: type</td>
<td>Tree cells, hedge or vegetation removal.</td>
<td>The tool paints vegetation cell by cell. Tree cells use a leaf area density of 1.0 m²/m³ from 40% to 100% of the height. Hedges use 2.0 m²/m³ from the ground to the top. Both are legacy assumptions without measurements. If the package has its own hedge LAD raster, new hedges and those with changed height receive values after Pocock et al. (2010), class new hedge; unchanged cells retain their values. Positive custom hedge LAD is distributed over whole layers while preserving the leaf area index. This representation produces no branch areas.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_vh"></span>Vegetation: height</td>
<td>Height of the painted vegetation in metres.</td>
<td>Top of painted tree cells or hedges. Taller vegetation can increase h_max and change the grid in newly prepared cases in the project. Existing cases retain their built grid.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_vradius"></span>Vegetation: brush radius</td>
<td>Brush radius in metres.</td>
<td>A click paints or removes vegetation within a circle of this size.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_bh"></span>Tree: height</td>
<td>Total tree height in metres.</td>
<td>A parametric tree has an ellipsoid crown from the crown base to the total tree height. It produces leaf area density, without branch areas. This tree representation is not assigned to a particular interface level; your profile determines tool access.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_ba"></span>Tree: crown base height</td>
<td>Height of the bottom of the crown in metres.</td>
<td>Only the trunk is below the crown base. The crown extends from the crown base to the total tree height.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_br"></span>Tree: crown radius</td>
<td>Horizontal radius of the crown in metres.</td>
<td>Half the crown width of the ellipsoid. The crown can extend across adjacent cells.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_bart"></span>Tree: density</td>
<td>Crown density class (light, medium, dense).</td>
<td>The class sets the model crown’s leaf area density. Catalogue values are assumptions. Shade, wind and transpiration also depend on crown geometry, weather and simulation mode.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_gruengeschoss"></span>Facade greening: floors</td>
<td>Choose which floors to green: all floors, the ground floor or the upper floors.</td>
<td>PALM distinguishes the ground floor from upper floors. Greening applies to all walls in the selected level of a building column. Greening, windows and wall fractions add up to 1. The maximum green fraction is 1 minus the window fraction.</td>
<td class="q" lang="de">palm/begruenung.md</td>
</tr>
<tr class="even">
<td><span id="par_dachart"></span>Green roof: type</td>
<td>Extensive (shallow, LAI 2) or intensive green roof (roof garden, LAI 4).</td>
<td>Values come from PALM (urban_surface_mod.f90): 20 cm of substrate for extensive roofs and 80 cm for intensive roofs. On metal roofs, KlimaCheck replaces the roof layers beneath the greenery and flags this model adjustment.</td>
<td class="q" lang="de">palm/methode-les-tagesgang.md</td>
</tr>
<tr class="odd">
<td><span id="par_ph"></span>PALM tree: height</td>
<td>Tree height in metres. Leave blank for the genus default.</td>
<td>A PALM tree uses the palm_csd tree generator. Values come first from the intervention, then from the tree library (values with literature references only), and finally from the palm_csd defaults table. The case report records the source. This tree representation is not assigned to a particular interface level; your profile determines tool access.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_pk"></span>PALM tree: crown diameter</td>
<td>Crown diameter in metres. Leave blank for the genus default.</td>
<td>As for height, the order of precedence is the intervention, the tree library, then the palm_csd default (Berlin tree statistics).</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_pl"></span>PALM tree: LAI</td>
<td>Leaf area index (LAI) of the crown. Leave blank for the default.</td>
<td>Leaf area per unit ground area in m²/m². The vertical leaf area density profile follows Lalic and Mihailovic (2004) and is normalised to the LAI.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_windmin"></span>Minimum wind speed</td>
<td>Minimum wind for this case in m/s when using a measurement series, only for surface computation and RANS. LES always uses the measured wind.</td>
<td>Hours with lower measured wind are raised for this case: wind = the larger of measured wind and minimum wind. Without a value the default of the computation mode applies: surface computation 0.5 m/s, RANS 2 m/s. LES always uses the measured wind; there is no minimum wind for LES. The series itself stays unchanged. UTCI evaluation still applies its separate wind limit.</td>
<td class="q" lang="de">palm/antrieb-wege.md#49-schwachwind-und-windstille</td>
</tr>
<tr class="odd">
<td><span id="par_modus"></span>Mode</td>
<td>LES computes the airflow as it evolves in time, RANS only its mean. Surface computation does not compute the airflow.</td>
<td>LES (large-eddy simulation) resolves large eddies directly and models small ones; RANS (Reynolds-averaged equations, PALM expert mode only) models all eddies and, without a duration, computes 15 minutes of airflow. Surface computation computes radiation and surfaces under prescribed air; a fixed wind, the same everywhere, drives the heat exchange at the surfaces and the UTCI. All modes use 24 hours of surface spin-up by default, changeable in PALM expert mode. The first hours of the LES (guide value 3 to 6) cannot be evaluated yet, because the airflow still develops. Run time depends on domain, grid, physics and computer.
<figure class="hilfe-bild">
<img src="grafiken/0289b62b677bd1e98565.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Three calculation modes" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_puffer"></span>Buffer</td>
<td>Uniform grass buffer around the study area, sized as a multiple of the maximum obstacle height h_max (default factor: 2).</td>
<td>LES: buffer per side from the wind of the simulated hours, h_max · max(F · inflow, 2 · F · outflow, F/2), relative to the strongest inflow. Surface mode and RANS: the inflow side receives F · h_max, the outflow side twice that distance, and lateral sides half. The builder may enlarge the domain for decomposition and the FFT solver. A larger buffer increases the cell count. Use the same factor and wind direction in an intervention comparison.
<figure class="hilfe-bild">
<img src="grafiken/788e6b3cb5bc8349964f.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Buffer around the study area" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_pufferart"></span>Buffer type</td>
<td>From the wind: width per side from the wind (default). Uniform: N × h_max on all sides, winddamp on. LES only.</td>
<td>“From the wind” takes windward 5 H and leeward 10 H from the LES guideline of Zheng et al. (2021), with a smaller factor. The lateral sides with half the factor are our own assumption: in Zheng, 2.5 H is the total width of the cross-periodic street canyon, not a lateral distance. “Uniform” is a project choice: the same width N × h_max on all four sides, independent of wind direction and wind speed; N is the buffer factor from 0.25 to 6 in steps of 0.25, default 2, and winddamp is always on. Below 1 a warning appears. A narrow buffer can disturb the edge of the evaluated area or make the LES abort. Compare only runs with the same buffer type.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_fft_anpassung"></span>FFT adjustment</td>
<td>Choose the LES grid size so that PALM computes the pressure quickly. Smaller (default), larger or none. LES only.</td>
<td>PALM computes the pressure in every time step with a fast Fourier transform (FFT, a method for wave components). Its speed depends on the number of grid points per direction: the FFT length is the number of points minus 1. A length is favourable if it consists only of the factors 2, 3, 5 and 7 and at most once each of 11 and 13. “Smaller” takes the next favourable length below the requested one; the buffer becomes slightly narrower. “Larger” takes the next one above; the buffer becomes slightly wider. “None” computes with the requested number of points. The difference is shared evenly between the two opposite sides. “Grid size and estimated run time” shows the three choices side by side. The time per time step is an estimate from the number of cells and the measured FFT time.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_kontext"></span>Surroundings</td>
<td>Ring of real surroundings around the study area in metres that is computed as well.</td>
<td>Buildings and trees of the surroundings are computed but not evaluated. They can affect shade and wind in the study area. More surroundings cost computing time. More than the package contains is not possible.</td>
<td class="q" lang="de">palm/schattenkontext.md</td>
</tr>
<tr class="even">
<td><span id="par_sonnefenster"></span>Window based on sun elevation</td>
<td>Use sun elevation to set the LES window in place of fixed times.</td>
<td>LES and RANS start at midnight local time of the run day and end when the sun sinks below the specified angle (PALM formula, rounded up to the full hour). The surface computation is a pure 24 h spin-up until that end. The default of 1.5° matches the direct-radiation threshold of the PALM radiation model. In Cologne on 20 July: 00:00–22:00.
<figure class="hilfe-bild">
<img src="grafiken/53918b746c1377f34787.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Which hours are simulated" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_sonneab"></span>Minimum sun elevation</td>
<td>Minimum sun elevation in degrees for the end of the window (default 1.5 = sunset; LES and RANS start at midnight).</td>
<td>Sets the solar-elevation window. The default of 1.5° is the threshold above which the PALM radiation model computes direct radiation, so LES and RANS run from midnight local time of the run day until sunset, with the end rounded up to the full local hour. The surface computation is a pure 24 h spin-up until sunset. Check the actual window in the case summary.
<figure class="hilfe-bild">
<img src="grafiken/53918b746c1377f34787.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Which hours are simulated" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_von"></span>Window start</td>
<td>Start of the LES window (local time), unless set by sun elevation.</td>
<td>Start in whole local hours when using a fixed time window. Required wall time depends on model configuration and the computer.
<figure class="hilfe-bild">
<img src="grafiken/53918b746c1377f34787.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Which hours are simulated" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_bis"></span>Window end</td>
<td>End of the LES window (local time), unless set by sun elevation.</td>
<td>Whole hour, local time; in surface mode the spin-up ends here.
<figure class="hilfe-bild">
<img src="grafiken/53918b746c1377f34787.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Which hours are simulated" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_tag"></span>Day</td>
<td>Date of the simulated day (sun position); with a measurement series, the day from the series.</td>
<td>Sets the sun position. With a measurement series the day must lie within the series; for a full series the calendar selects the day.
<figure class="hilfe-bild">
<img src="grafiken/1c485139ad48ea646a32.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="From a year of weather to one day" />
</figure></td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_winddamp"></span>winddamp</td>
<td>Damps only the initial LES wind next to obstacles (PALM-meteo). New LES in the case form: on; always on with the uniform buffer.</td>
<td>PALM-meteo reduces only the initial LES wind (init_atmosphere_u, _v, _w), not the boundary wind during the run. The cell factor is 0 one horizontal grid step from an obstacle and half at two steps. Staggered wind faces use the smaller factor of the neighbouring cells. This is meant to avoid pressure solver instabilities in the first time step. New LES cases in the form enable damping with both buffer cards. Templates and fixed profiles retain their value where the buffer type permits it; the uniform buffer always requires damping.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_transpiration"></span>Transpiration</td>
<td>Evaporative cooling of the tree crowns; on by default.</td>
<td>PALM plant_canopy_transpiration. Switch off for diagnosis only: the crowns then release their absorbed energy as sensible heat only.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_weglassen"></span>Skip incomplete trees</td>
<td>Leave out trees with missing dimensions instead of aborting.</td>
<td>Missing tree dimensions are left unspecified (for example, a missing crown base height in the tree inventory). With this option enabled, those trees are omitted and listed in the case report. Otherwise, the case build stops.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_emittel"></span>Time averages</td>
<td>Show means over the output interval in place of instantaneous values.</td>
<td>Selects available averaged inputs or outputs. KlimaCheck recomputes UTCI from averaged meteorological inputs. If the comparison run lacks averages, the display may use a labelled instantaneous value.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="odd">
<td><span id="par_eskala"></span>Colour scale</td>
<td>Fixed colour scale per quantity or a scale from the data (2nd to 98th percentile).</td>
<td>The fixed scale makes maps comparable across times, simulations and sites. The legend shows the share of cells outside that range.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="even">
<td><span id="par_szbeschreibung"></span>Description</td>
<td>What the variant changes.</td>
<td>The description is saved and exported with the scenario.</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="odd">
<td><span id="par_szfokus"></span>Learning objective</td>
<td>What to look for in the variant (learning objective).</td>
<td>Shown with the simulation in the results, for example: “Shade reduces perceived temperature and barely changes air temperature.”</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="even">
<td><span id="par_af_t_min"></span>Tmin</td>
<td>Daily minimum of air temperature in °C.</td>
<td>Temperature and humidity are interpolated linearly each hour between minimum and maximum: rising from the minimum to the time of the maximum, then falling to the next minimum, continuing across midnight. The two times must differ.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_t_min"></span>Time of Tmin</td>
<td>Time (local) of the temperature minimum.</td>
<td>Usually shortly before sunrise (default 05:00 local time).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_t_max"></span>Tmax</td>
<td>Daily maximum of air temperature in °C.</td>
<td>Together with the minimum, it defines the daily cycle. A mixing layer develops above it (parcel method after Holzworth 1964).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_t_max"></span>Time of Tmax</td>
<td>Time (local) of the temperature maximum.</td>
<td>Usually in the afternoon (default 16:00 local time).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_rh_min"></span>RH min</td>
<td>Minimum relative humidity in %.</td>
<td>Usually coincides with the temperature maximum.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_rh_min"></span>Time of RH min</td>
<td>Time of the humidity minimum.</td>
<td>Local time, whole hour.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_rh_max"></span>RH max</td>
<td>Maximum relative humidity in %.</td>
<td>Usually coincides with the temperature minimum.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_rh_max"></span>Time of RH max</td>
<td>Time of the humidity maximum.</td>
<td>Local time, whole hour.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_wind_10m"></span>Wind 10 m</td>
<td>Wind speed at 10 m height in m/s; 0 = calm.</td>
<td>Fixed ideal-day wind with a logarithmic profile through 10 m using roughness z0. Surface mode uses it for prescribed air and UTCI. UTCI evaluation limits the wind separately. Check that forcing and boundary conditions are suitable for LES.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_richtung"></span>Wind direction</td>
<td>Direction the wind comes from in degrees (180 = south, 90 = east).</td>
<td>Also determines on which side the upwind buffer lies. Empty means calm without a direction; this is allowed only with wind 0, because wind 0 has no direction and wind above 0 needs one.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_z0"></span>Roughness length z0</td>
<td>Roughness length of the surroundings in m for the wind profile (default 0.1).</td>
<td>Sets the shape of the wind profile with which KlimaCheck builds the forcing for PALM-meteo: u(z) = u10 · ln(z/z0) / ln(10 m/z0) (<code>core/klimacheck_core/antrieb.py</code>, <code>_profile</code>). Larger z0 means stronger shear near the ground for the same 10 m wind. The surfaces in the model have their own roughness from pavement and buildings; z0 here describes the surroundings the wind comes from.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_wasser_t"></span>Water temperature</td>
<td>Water surface temperature in °C. An entered value applies to the prepared case.</td>
<td>The builder first uses the explicit case setting, then an available daily mean from the series’ water sensor, the weather profile or the site value. If none exists, it uses the documented seasonal assumption. The assistant may suggest that assumption. Check the value before saving.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_plan"></span>Plan overlay for tracing</td>
<td>Georeferenced plan under the map for tracing. It is excluded from the model.</td>
<td>Displays a georeferenced plan (GeoTIFF from projekte/&lt;p&gt;/eingaben/planung/) beneath the trees and interventions, transformed into the rotated model grid for the site. Draw interventions with the tools to save them to the scenario JSON as usual. The plan itself is excluded from the simulation. Use QGIS to georeference it (Layer › Georeferencer, control points at building corners or parcel boundaries from ALKIS, GeoTIFF output in the site CRS, e.g. EPSG:25832). The server transforms other coordinate systems.</td>
<td class="q" lang="de">anleitung.md#plan-als-vorlage</td>
</tr>
<tr class="odd">
<td><span id="par_plandeck"></span>Plan opacity</td>
<td>How much of the input map the plan covers (0.1 to 1).</td>
<td>At 1, the plan fully covers surface materials and buildings. Lower values let the input map show through. Trees, PALM trees and the polygon being drawn are always shown above the plan.</td>
<td class="q" lang="de">anleitung.md#plan-als-vorlage</td>
</tr>
<tr class="even">
<td><span id="par_reihespalten"></span>Unused columns</td>
<td>Columns of the CSV that KlimaCheck does not know; the series is only created after you confirm that they are not used.</td>
<td>Valid are zeit_utc, t_c, rh, wind, richtung, p_hpa, sw_global, sw_dif, lw and wasser_c (surrounding spaces and case do not count). Other columns are never skipped silently: the dialog names them, and “Do not use these columns” leaves them out. HERKUNFT.md of the series names them. If a column only has a different name (such as druck instead of p_hpa), rename it in the CSV.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_reihezeitbezug"></span>Time reference of the values</td>
<td>What the value at the full hour stands for: mean around the hour or instantaneous value, mean of the hour before or of the hour after.</td>
<td>Many weather stations store the mean of the past hour at the end of the hour. KlimaCheck computes with the value around the full hour: for the mean of the hour before, the value at hour h is the mean of rows h and h+1; for the mean of the hour after, the mean of rows h−1 and h; the direction is a vector mean. The hour at the edge without a partner is dropped. Checks and the radiation report apply to the original rows; the uploaded CSV stays unchanged. The entry is required and has no default.
<figure class="hilfe-bild">
<img src="grafiken/5683a824b841295b7d93.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Time reference of the measurements" />
</figure></td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_ortszeittext"></span>Local time of the case</td>
<td>Local time minus UTC on the selected day, determined from the time zone of the site package; no input field.</td>
<td>KlimaCheck determines the offset from the time zone in the site package (paket.json, such as Europe/Berlin) and the run day, as the offset at 12:00 local time: CEST (UTC+2) in summer, CET (UTC+1) in winter. Times such as start and end are in this local time. On the day of the clock change the offset at 12:00 applies; the case notes this. Future years (such as TRY 2045) use today's changeover rules. Saved recipes keep their value.</td>
<td class="q" lang="de">anleitung.md#8-fall-einstellen-und-rechnen</td>
</tr>
<tr class="odd">
<td><span id="par_richtungfest"></span>Fixed wind direction of the case</td>
<td>Only asked if the series has no wind direction and the computed wind is above 0 (for example because of the minimum wind).</td>
<td>If the series has no direction but the case has computed wind above 0, it needs an explicitly given direction (degrees, origin, 180 = south); without it no case is created. It is stored in the series copy of the case with the origin “im Fall vorgegeben”. If the series has a direction, such an entry is rejected. Existing wind directions that cancel in the mean do not mean calm conditions; in surface mode only wind speed then acts, without a geographic direction.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_bodenquelle"></span>Initial soil from</td>
<td>Where the soil temperatures at the start of the spinup come from.</td>
<td>From an annual series of air temperature the annual wave is determined and continued into the soil: “HOSTRADA” uses the hourly gridded values of the German Weather Service for the 1 km cell of the site, twelve calendar months up to the month of the spinup start. “Test reference year” uses the whole year for a TRY run, otherwise the TRY 2015 of the cell. “Measured series” uses the months the measurement covers completely and fills the others from HOSTRADA of the same cell; the case details list the months per source. Without an annual series you enter the deepest temperature by hand and give a reason. If a source or a month is missing, the case build stops with a message. For an ideal day the monthly mean at 2 m depth in Potsdam applies automatically.
<figure class="hilfe-bild">
<img src="grafiken/21382884d0dc194d8da3.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Ground temperature at the start" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_stufe"></span>Level</td>
<td>How much you can set: Simple, Teaching or Research.</td>
<td>Simple: you choose area and scenario and design them with tools and materials. Day, weather, margin and computation values are fixed; you can start surface runs with these settings and compare with the baseline run. Teaching: also day, weather (ideal day or measured series) and surroundings; only the surface computation runs. Research: additional technical settings and LES (large-eddy simulation, which computes the air flow). Custom PALM parameters and experimental RANS require separate expert access on the account. The administration decides which levels you can choose. The choice only changes the view; the server checks what is allowed. Profile and project permissions also apply.</td>
<td class="q" lang="de">anleitung.md#3-aufbau-der-oberfläche</td>
</tr>
<tr class="even">
<td><span id="par_efall"></span>Run</td>
<td>Run whose results appear on the left and in the large view.</td>
<td>Run whose results appear on the left and in the large view. New runs are named &lt;kürzel&gt;_&lt;szenario&gt;_&lt;kennung&gt;, older ones keep their names; the Parameters button next to it shows the run's parameters. While a run is computing, the preview shows the last complete output.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="odd">
<td><span id="par_svb"></span>Run B</td>
<td>Second run for the comparison with run A.</td>
<td>Second run for the comparison with run A selected above. The Parameters button next to it shows B's parameters and the run parameters in which B differs from A.</td>
<td class="q" lang="de">anleitung.md#laden-und-vergleichen</td>
</tr>
<tr class="even">
<td><span id="par_vgbasis"></span>Baseline</td>
<td>Reference of the variant comparison, usually the current state.</td>
<td>Reference of the variant comparison, usually the current state. Shown is variant − baseline at the same local time; variants with the same mode and weather are preselected. The Parameters button shows the baseline's parameters, that of a variant its differences from the baseline.</td>
<td class="q" lang="de">anleitung.md#laden-und-vergleichen</td>
</tr>
<tr class="odd">
<td><span id="par_standort"></span>Site and project</td>
<td>Project you are working on; in brackets the project short name.</td>
<td>Project you are working on. Projects at another site (such as student groups) share its base model, plans and curated climate; variants and results are their own. In brackets is the project short name that starts the names of new runs.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_szenario"></span>Scenario</td>
<td>Current state or variant of the project.</td>
<td>“ist” is the unchanged site, other scenarios are saved lists of measures. The scenario name is part of the name of every new run.</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="odd">
<td><span id="par_projekt_kennung"></span>Project ID</td>
<td>Internal ID of the project, 1–24 characters a–z, 0–9 and _.</td>
<td>Internal ID of the project, unique, 1–24 characters a–z, 0–9 and _. It names the project folder and is not part of run names; those carry the short name.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_projekt_titel"></span>Project title</td>
<td>Name of the project in the selection, 1–100 characters.</td>
<td>Name of the project in the selection, 1–100 characters. If the short name stays empty, it is suggested from the longest word of the title.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="odd">
<td><span id="par_projekt_kuerzel"></span>Project short name</td>
<td>Starts every run name, at most 8 characters a–z, 0–9 and _.</td>
<td>Starts every run name, at most 8 characters a–z, 0–9 and _. Empty: suggested from the title, e.g. liebi_1. Run names: &lt;kürzel&gt;_&lt;szenario&gt;_&lt;kennung&gt;.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_mitte_breite"></span>Latitude (WGS84)</td>
<td>Latitude of the centre in decimal degrees.</td>
<td>Latitude of the centre in WGS84 decimal degrees, in Germany between 47 and 56.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_mitte_laenge"></span>Longitude (WGS84)</td>
<td>Longitude of the centre in decimal degrees.</td>
<td>Longitude of the centre in WGS84 decimal degrees, in Germany between 5 and 16.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="even">
<td><span id="par_ausdehnung_wo"></span>Width west–east (m)</td>
<td>Total extent from west to east in metres.</td>
<td>Total extent from west to east in whole metres, 10 to 500.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_ausdehnung_sn"></span>Length south–north (m)</td>
<td>Total extent from south to north in metres.</td>
<td>Total extent from south to north in whole metres, 10 to 500.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="even">
<td><span id="par_bundesland"></span>Federal state</td>
<td>State whose open geodata provide the base model.</td>
<td>Federal state whose open geodata provide the base model: Hesse or North Rhine-Westphalia.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_projektkopie_datei"></span>Project copy (ZIP)</td>
<td>ZIP file with the base model and all scenarios of the source project.</td>
<td>ZIP file created with “Download project copy” on the source server. It is imported here as a separate project with its own base model. Existing domains are not compared; simulations and results are excluded.</td>
<td class="q" lang="de">anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien</td>
</tr>
<tr class="even">
<td><span id="par_projektkopie_titel"></span>Project copy title</td>
<td>Display name of the new project; leave empty to keep the copied title.</td>
<td>You can give the copy a new display name. If left empty, the source project title is retained. The project identifier determines the new project directory.</td>
<td class="q" lang="de">anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien</td>
</tr>
</tbody>
</table>

<a id="belaege"></a>

## Surface materials explained

The **i** button next to “Material” explains the selected surface material and compares it with the others. It uses the values that PALM applies to the corresponding type. Albedo is the fraction of sunlight reflected. Dark surfaces have lower albedo and get hotter. Thermal conductivity and volumetric heat capacity describe the top layer. Materials with low conductivity, such as Tartan, get very hot at the surface and cool quickly in the evening. Materials with higher conductivity, such as paving, warm less at the surface and release heat into the night. LAI is leaf area per unit of ground area. Plants cool the surface by evaporation. By the decision of 14 November 2026, sand uses PALM’s “desert, sandy” albedo (0.43) in place of the bare-soil default (0.08). The information window also shows thermal effusivity √(λ·ρc) and layers down to 3 m for sealed surfaces, and minimum canopy resistance and effective leaf area for plants. For plants and bare soil, it shows how soil moisture changes thermal effusivity. PALM calculates thermal conductivity and heat capacity from soil type and water content. Drier soil gets hotter at the surface.

| Surface material     | PALM type                     | Type       | Albedo | Thermal conductivity W/(m·K) | Volumetric heat capacity MJ/(m³·K) | LAI |
|----------------------|-------------------------------|------------|--------|------------------------------|------------------------------------|-----|
| Paving (default)     | paving stones                 | sealed     | 0.25   | 2.19                         | 2.25                               |     |
| Bare soil (Cultisol) | bare soil / medium            | bare soil  | 0.08   |                              |                                    | 0.0 |
| Lawn                 | short grass / medium          | vegetation | 0.25   |                              |                                    | 2.0 |
| Asphalt              | asphalt (asphalt concrete)    | sealed     | 0.08   | 0.82                         | 1.94                               |     |
| Concrete             | concrete (Portland concrete)  | sealed     | 0.35   | 1.51                         | 2.11                               |     |
| Paving               | paving stones                 | sealed     | 0.25   | 2.19                         | 2.25                               |     |
| Sand                 | bare soil / coarse            | bare soil  | 0.43   |                              |                                    | 0.0 |
| Gravel               | gravel                        | sealed     | 0.12   | 1.4                          | 1.76                               |     |
| Planting bed         | crops, mixed farming / medium | vegetation | 0.19   |                              |                                    | 3.0 |
| Shrubs               | deciduous shrubs / medium     | vegetation | 0.25   |                              |                                    | 1.5 |
| Water                | pond                          | water      | 0.06   |                              |                                    |     |
| Bare soil            | bare soil / medium            | bare soil  | 0.08   |                              |                                    | 0.0 |
| Tartan               | tartan (sports)               | sealed     | 0.31   | 0.12                         | 2.12                               |     |
| Artificial turf      | artifical turf (sports)       | sealed     | 0.08   | 0.42                         | 0.63                               |     |
| Clay court           | clay (sports)                 | sealed     | 0.33   | 0.84                         | 1.77                               |     |
| Granite roadway      | paving stones                 | sealed     | 0.28   | 2.19                         | 2.25                               |     |
| Granite parking bay  | paving stones                 | sealed     | 0.22   | 2.19                         | 2.25                               |     |

Source: <span lang="de">PALM 25.10.1, Tabellen aus land_surface_model_mod.f90 und radiation_model_mod.f90 (albedo_pars, breitbandig) über die Materialdatenbank (palm:\*, mit Zeilenbelegen); Belag: oberste Schicht 0–1 cm</span>

<a id="literatur"></a>

# References

<div id="lit_briegleb1992">

Briegleb, B. P. (1992). Delta-Eddington approximation for solar radiation in the NCAR community climate model. *Journal of Geophysical Research: Atmospheres, 97*(D7), 7603–7612. https://doi.org/10.1029/92JD00291 — Im PALM-25.10.1-Quelltext genannte Herkunft von radiation_model_mod.f90 albedo_pars (Kommentar Z. 472 “after Briegleb (1992)”; Typ 11 desert, sandy: bb 0,43, lw 0,51, sw 0,35)

</div>

<div id="lit_broede2012">

Bröde, P., Fiala, D., Błażejczyk, K., Holmér, I., Jendritzky, G., Kampmann, B., Tinz, B., & Havenith, G. (2012). Deriving the operational procedure for the Universal Thermal Climate Index (UTCI). *International Journal of Biometeorology, 56*(3), 481–494. https://doi.org/10.1007/s00484-011-0454-1 — Am Original gelesen (Projektleiter, 22.12.2026): Tab. 3 S. 489 Klassen 26/32/38/46 Grad C (maessig/stark/sehr stark/extrem); Polynom 6. Ordnung mit 210 Koeffizienten S. 489; Gueltigkeitsbereich und Wind in 10 m S. 491.

</div>

<div id="lit_bugg2019_gehoelze">

Bundesverband GebäudeGrün e. V. (BuGG) (2019). *Geeignete Gehölze für Dachbegrünungen mit Pflanzlisten*. https://gruenstattgrau.at/wp-content/uploads/2019/01/bugg-fachinformation_geeignete_gehoelze_fuer_dachbegruenungen_mit_pflanzlisten.pdf — BuGG-Fachinformation, Stand 14.10.2019; Tab. 4 (ab 60–70 cm Wurzelraum, Gehölze 5–10 m), Tab. 5 (ab 80–120 cm, über 10 m); Grundlage der Klassengrenze 10 m für Dachbäume (creu 28.12.2026)

</div>

<div id="lit_eickehennig_aussenwaende">

Eicke-Hennig, W. (o. J.). *U-Werte und Einsparmöglichkeiten typischer Außenwände* \[Hessische Energiespar-Aktion / Energieinstitut Hessen, Frankfurt\]. https://www.nei-dt.de/Downloads/Aussenwaende%20Infosystem-Eicke-Hennig-2016.pdf — Am Original geprüft (Claude, 23.12.2026). Ohne Seitenzählung und ohne Jahresangabe im Dokument (2016 nur im Dateinamen); Abschnitt „Stahlbeton-Außenwänden (18 cm) mit Innendämmung“: U IST 1,45, gedämmt 12 cm 0,27 W/(m²K).

</div>

<div id="lit_franceschi2022">

Franceschi, E., Moser-Reischl, A., Rahman, M. A., Pauleit, S., Pretzsch, H., & Rötzer, T. (2022). Crown shapes of urban trees – their dependences on tree species, tree age and local environment, and effects on ecosystem services. *Forests, 13*(5), 748. https://doi.org/10.3390/f13050748 — Tabelle 5: Kronenformen je Art

</div>

<div id="lit_froehlich2020palm">

Fröhlich, D., & Matzarakis, A. (2020). Calculating human thermal comfort and thermal stress in the PALM model system 6.0. *Geoscientific Model Development, 13*, 3055–3065. https://doi.org/10.5194/gmd-13-3055-2020

</div>

<div id="lit_fvwdvs_leitfaden2016">

DBZ Redaktion, & Fachverband Wärmedämm-Verbundsysteme e.V. (2016). *Leitfaden WDVS* \[DBZ Redaktion in Zusammenarbeit mit dem Fachverband Wärmedämm-Verbundsysteme e.V.\]. https://www.dbz.de/media/downloads/leitfaden-wdvs-2016.pdf — Am Original geprüft (Claude, 23.12.2026). S. 29: „Das Putzsystem muss in einer Dicke von mindestens 4mm aufgetragen werden“ (Innenecken im Bereich der Brandriegel).

</div>

<div id="lit_gima_haftmoertel_klar_leicht">

GIMA GmbH & Co. KG (2024). *Technisches Merkblatt GIMA Haftmörtel klar leicht* \[Technisches Merkblatt, Stand 11/2024, Herrieden-Neunstetten\]. https://gima-profi.de/media/pdf/b7/4c/86/2024-11-TM-GIMA-Haftm-rtel-klar-leicht.pdf — Am Original geprüft (Claude, 23.12.2026). S. 3 WDVS-Armierungslage (dünnschichtig) 3–7 mm; S. 3 Oberflächenbeschichtung: Oberputz 2 mm (Abschnitt auf S. 4 fortgesetzt). Herstellermerkblatt für ein bestimmtes Produkt.

</div>

<div id="lit_gmodg_anlage2">

Bundesrepublik Deutschland (o. J.). *Gebäudeenergiegesetz (GEG), Anlage 2: Technische Ausführung des Referenzgebäudes (Nichtwohngebäude)* \[gesetze-im-internet.de\]. https://www.gesetze-im-internet.de/geg/anlage_2.html — Gelesen: Nr. 1.4 Dach U = 0,20 W/(m2 K) (Raum-Solltemperatur \>= 19 C); Nr. 1.1 Aussenwand U = 0,28 W/(m2 K) laut Wiedergaben bei lxgesetze.de und buzer.de; dort heisst das Gesetz inzwischen Gebaeudemodernisierungsgesetz (GModG)

</div>

<div id="lit_heldens2020">

Heldens, W., Burmeister, C., Kanani-Sühring, F., Maronga, B., Pavlik, D., Sühring, M., Zeidler, J., & Esch, T. (2020). Geospatial input data for the PALM model system 6.0: model requirements, data sources and processing. *Geoscientific Model Development, 13*(11), 5833–5873. https://doi.org/10.5194/gmd-13-5833-2020 — Bibliografische Angaben geprueft 2026-11-11 (DLR elib, GMD-Artikelseite). Von palm_csd docs/vegetation.md fuer die Einzelbaumparameter zitiert; Abschnitt 5.3.1–5.3.2 (S. 5851–5853, Abb. 13–14, Tab. 5) gelesen: Einzelbaumgenerator mit Baumhoehe, Kronendurchmesser, Stammdurchmesser, Kronenform (6 Grundformen), Verhaeltnis Kronenhoehe/-breite und LAI, Berliner Gattungstabelle.

</div>

<div id="lit_holzworth1964">

Holzworth, G. C. (1964). Estimates of mean maximum mixing depths in the contiguous United States. *Monthly Weather Review, 92*(5), 235–242. https://doi.org/10.1175/1520-0493(1964)092%3C0235:EOMMMD%3E2.3.CO;2 — Am Original gelesen (Projektleiter, 22.12.2026): Abschnitt 2 S. 236: maximale Mischungshoehe als Schnitt einer Trockenadiabate von der Tageshoechsttemperatur am Boden mit dem zuletzt gemessenen Temperaturprofil (Monatsmittel der Aufstiege 0300 GMT); mechanische Turbulenz, Advektion und Absinken vernachlaessigt. Die Form z_i = (Theta_m - Theta_0)/gamma ist eine Anwendung auf ein lineares Profil und steht nicht im Artikel.

</div>

<div id="lit_hwsd2012">

FAO/IIASA/ISRIC/ISS-CAS/JRC (2012). *Harmonized World Soil Database (version 1.21)* \[FAO, Rom, und IIASA, Laxenburg; Datensatzseite Topsoil Textural Class bei UNEP\]. https://wesr-search.unep.org/ckan/dataset/mapx-topsoil-textural-class — Definition der Texturklassen coarse (unter 18 % Ton, ueber 65 % Sand), medium, fine auf der UNEP-Seite gelesen; HWSD selbst nicht geoeffnet

</div>

<div id="lit_iesve_tabelle6">

Integrated Environmental Solutions (o. J.). *Table 6: Thermal conductivity, specific heat capacity and density* \[IES VE 2026, Online-Hilfe\]. https://help.iesve.com/ve2026/table_6_thermal_conductivity\_\_specific_heat_capacity_and_density.htm — Gelesen: stone chippings (0,96 W/(m K), 1000 J/(kg K), 1800 kg/m3); Primaerquelle der Tabelle nicht angegeben

</div>

<div id="lit_iio2014">

Iio, A., & Ito, A. (2014). *A Global Database of Field-observed Leaf Area Index in Woody Plant Species, 1932–2011* \[Data set, Oak Ridge National Laboratory Distributed Active Archive Center (ORNL DAAC)\]. https://doi.org/10.3334/ORNLDAAC/1231 — Zitierangabe und DOI aus der Datensatzbeschreibung LAI_Woody_Plants.pdf; ausgewertet: LAI_Woody_Plants_Database.csv, Spalten Total_LAI_HSA (sonst Overstory_LAI_HSA), sommergruene Laubbaeume in Europa

</div>

<div id="lit_johra2021">

Johra, H. (2021). *Thermal properties of building materials – Review and database*. Department of the Built Environment, Aalborg University. https://doi.org/10.54337/aau456230861 — Lizenz CC BY-SA 4.0 (Titelblatt des PDF). Datensatz Appendix_data_thermal_properties_building_materials_2021.xlsx, Blaetter Data und References gelesen; Werte dort mit Primaerquelle (u. a. ISO 12524:2000, IEA EBC Annex 14)

</div>

<div id="lit_kadasch2021">

Kadasch, E., Sühring, M., Gronemeier, T., & Raasch, S. (2021). Mesoscale nesting interface of the PALM model system 6.0. *Geoscientific Model Development, 14*(9), 5435–5465. https://doi.org/10.5194/gmd-14-5435-2021 — Geprueft 2026-11-11 an Artikelseite und PDF-Kopf. Offline-Nesting (dynamischer Treiber) mit synthetischer Turbulenz; semi-idealisierter Benchmark eines konvektiven Tages, Antrieb aus COSMO. Quelle der Vorlaufformel d = 2 u_h z_i / w\* im PALM-Guide. PDF erneut gelesen 21.12.2026: Einstroemung nach etwa zwei Wirbelumlaeufen stromab voll entwickelt (Abschnitt 4.3, S. 5456, d etwa 2,0 u_h z_i/w\* um 10 und 13 UTC; TKE um 10 UTC erst 20-30 km stromab konstant, um 16 UTC kein Gleichgewicht); 3-D-Lauf ab 00 UTC nach 2 d Oberflaechen-Vorlauf, Profile ab 09 UTC ausgewertet; wie viele Anfangsstunden verworfen wurden, steht nicht ausdruecklich da.

</div>

<div id="lit_kotthaus2014">

Kotthaus, S., Smith, T. E. L., Wooster, M. J., & Grimmond, C. S. B. (2014). Derivation of an urban materials spectral library through emittance and reflectance spectroscopy. *ISPRS Journal of Photogrammetry and Remote Sensing, 94*, 194–212. https://doi.org/10.1016/j.isprsjprs.2014.05.005

</div>

<div id="lit_lalic2004">

Lalic, B., & Mihailovic, D. T. (2004). An empirical relation describing leaf-area density inside the forest for environmental modeling. *Journal of Applied Meteorology, 43*(4), 641–645. https://doi.org/10.1175/1520-0450(2004)043%3C0641:AERDLD%3E2.0.CO;2 — Bibliografische Angaben geprueft 2026-11-11 (eNauka). LAD-Profil ‘LM2004’ in palm_csd, auch fuer Einzelbaeume (add_tree_to_3d_fields)

</div>

<div id="lit_markkanen2003">

Markkanen, T., Rannik, Ü., Marcolla, B., Cescatti, A., & Vesala, T. (2003). Footprints and fetches for fluxes over forest canopies with varying structure and density. *Boundary-Layer Meteorology, 106*(3), 437–459. https://doi.org/10.1023/A:1021261606719 — Am Original gelesen (Projektleiter, 22.12.2026): Gl. 1 S. 439 Beta-Verteilung des LAD mit Parametern alpha, beta; Abb. 1 S. 440 beta = 3. LAD-Profil ‘Metal2003’ in palm_csd.

</div>

<div id="lit_maronga2020">

Maronga, B., Banzhaf, S., Burmeister, C., Esch, T., Forkel, R., Fröhlich, D., Fuka, V., Gehrke, K. F., Geletič, J., Giersch, S., Gronemeier, T., Groß, G., Heldens, W., Hellsten, A., Hoffmann, F., Inagaki, A., Kadasch, E., Kanani-Sühring, F., Ketelsen, K., … Raasch, S. (2020). Overview of the PALM model system 6.0. *Geoscientific Model Development, 13*(3), 1335–1372. https://doi.org/10.5194/gmd-13-1335-2020 — Vollstaendige Autorenliste und bibliografische Angaben am Verlagsdatensatz bei Crossref geprueft. Abschnitt 4.7 (Surface spinup mechanism) in der Endfassung gelesen (21.12.2026): Tagesgang der obersten Materialschicht konvergiert nach 24 h, in 0,8 m Tiefe vernachlaessigbare Schwankungen, Empfehlung mindestens 24 h Vorlauf, von den Autoren als ad hoc bezeichnet.

</div>

<div id="lit_mosereischl2025">

Moser-Reischl, A., Franceschi, E., Rahman, M. A., Rodrigues-Leite, J., Pretzsch, H., Pauleit, S., & Rötzer, T. (2025). Spatial and temporal dynamics of the leaf area index (LAI) of selected tree species in urban environments. *Urban Forestry & Urban Greening, 107*, Artikel 128795. https://doi.org/10.1016/j.ufug.2025.128795 — CC BY 4.0. Tabelle 1 (Baummaße, Mittelwerte) und Tabelle 3 (LAI = b \* BHD^a, 15 Stadtbaumarten in deutschen Städten)

</div>

<div id="lit_nathers_accurate">

Nationwide House Energy Rating Scheme (NatHERS) (2024). *AccuRate Materials* \[PDF, Stand 01.08.2024\]. https://nathers.gov.au/sites/default/files/2024-08/AccuRate_Materials%2020240801.pdf — Gelesen: Waermekapazitaet fibre-cement sheet (compressed) 1680 kJ/(m3 K)

</div>

<div id="lit_palm_csd_25_10">

PALM Developers (2025). *palm_csd – PALM create static driver, mitgeliefert mit PALM 25.10.1 (packages/static_driver/palm_csd)*. — Lokal gelesen in ~/dev/\_palm_src, Commit d0c15822: palm_csd/vegetation.py (CanopyGenerator.generate_tree, add_tree_to_3d_fields, Tree.shape), data/tree_defaults.csv (Kopf: Kronendurchmesser, Hoehe, Stammdurchmesser aus Berliner Baumstatistik; LAI, Kronenverhaeltnis, Profilparameter als ‘missing’ markiert), docs/vegetation.md. GPLv3, nicht Teil des Repos.

</div>

<div id="lit_palm_source25101">

PALM Model System (o. J.). *PALM Model System* \[Offizielles oeffentliches GitLab-Repository, Version 25.10.1\]. https://gitlab.palm-model.org/releases/palm_model_system/-/tree/d0c15822d0c60a665445286b3036ac04eef7a3d6 — Commit d0c15822d0c60a665445286b3036ac04eef7a3d6. urban_surface_mod.f90 und slurb_mod.f90 direkt gelesen; land_surface_model_mod.f90 (soil_pars, pavement_pars, pavement_subsurface_pars) und radiation_model_mod.f90 (albedo_pars) am 2026-11-12 im lokalen Quellstand desselben Commits gelesen; siehe pruefnotiz-offene-verfahren.md. Keine eigene Ausfuehrung

</div>

<div id="lit_palm_src_docs_25_10">

PALM Developers (2025). *PALM model system 25.10.1, mitgelieferte Dokumentation (packages/palm/model/docs/content) und Quellcode*. — Lokal gelesen in ~/dev/\_palm_src, Commit d0c15822d0c60a665445286b3036ac04eef7a3d6 (git get-tar-commit-id). Zitierte Dateien sind in docs/palm/sparsamer-aufbau-100m.md mit Pfad angegeben. Kein Teil des Repos (GPLv3).

</div>

<div id="lit_pfafferott2021">

Pfafferott, J., Rißmann, S., Sühring, M., Kanani-Sühring, F., & Maronga, B. (2021). Building indoor model in PALM-4U: indoor climate, energy demand, and the interaction between buildings and the urban microclimate. *Geoscientific Model Development, 14*, 3511–3519. https://doi.org/10.5194/gmd-14-3511-2021 — Am Original geprüft (Claude, 23.12.2026). S. 3515, Abschn. 2, heavyweight construction: „mortar plaster – thermal insulation composite system – concrete – plaster (heavyweight construction) from outside to inside“.

</div>

<div id="lit_pocock2010">

Pocock, M. J. O., Evans, D. M., & Memmott, J. (2010). The impact of farm management on species-specific leaf area index (LAI): farm-scale data and predictive models. *Agriculture, Ecosystems & Environment, 135*, 279–287. https://doi.org/10.1016/j.agee.2009.10.006 — Tabelle 1 (mittlerer LAI je Lebensraum), Tabelle 3 (LAI-Regressionen für Gras, halbnatürliche Vegetation und Hecken); Vorzeichen der Heckensteigungen an Tabelle 1 geprüft

</div>

<div id="lit_seai_deap">

Sustainable Energy Authority of Ireland (o. J.). *DEAP Guide: Thermal conductivity* \[Webseite\]. https://deapguide.seai.ie/fabric/heat-loss-u-value/thermal-conductivity — Tabelle Dichte und Waermeleitfaehigkeit; als Quellen genannt TGD L (2022), CIBSE Guide A, IS EN ISO 10456. Gelesen: clay tiles, fibre cement slates, felt bitumen layers

</div>

<div id="lit_steico_wdvs_mineralisch">

STEICO SE (2026). *Verarbeitung WDVS auf mineralischem Untergrund* \[Verarbeitungsanleitung, Version 2, Stand 2026-07-23, Feldkirchen\]. https://www.steico.com/fileadmin/user_upload/importer/downloads/verarbeitungsanleitungen_steico_wdvs/STEICO_handling-instruction_ewi-masonry_DEU_de_i.pdf — Am Original geprüft (Claude, 23.12.2026). S. 5: Armierungsputz 7 mm anzustreben; S. 22: Armierungslage mind. 5, max. 7 mm; S. 24: Oberputz ca. 1 mm. Herstelleranleitung für ein bestimmtes System.

</div>

<div id="lit_tartarini2020">

Tartarini, F., & Schiavon, S. (2020). pythermalcomfort: A Python package for thermal comfort research. *SoftwareX, 12*, Artikel 100578. https://doi.org/10.1016/j.softx.2020.100578

</div>

<div id="lit_ubakus_bitumen">

ubakus.de (o. J.). \*U-Wert-Rechner, Baustoff `Dichtbahn, Bitumen''* [Baustoffdatenbank im U-Wert-Rechner, Kategorie Dichtbahnen, Folien]. https://www.ubakus.de/u-wert-rechner/ — Im Rechner gelesen: 0,23 W/(m K), 1100 kg/m3, 1000 J/(kg K), Emissionsgrad 0,9, mu 50000; Angabe`Technische Daten gemaess DIN EN ISO 10456:2010-05’’; Datensatz zuletzt am 7.12.2013 bearbeitet

</div>

<div id="lit_zheng2021les">

Zheng, X., Montazeri, H., & Blocken, B. (2021). Large-eddy simulation of pollutant dispersion in generic urban street canyons: Guidelines for domain size. *Journal of Wind Engineering and Industrial Aerodynamics, 211*, Artikel 104527. https://doi.org/10.1016/j.jweia.2021.104527 — Geprueft 2026-11-11 an Forschungsportal Heriot-Watt (Abstract), X-MOL (DOI, Datum) und Bibliothekskatalog (Band). LES einer 2,5D-Strassenschlucht, quer periodisch: Mindestbreite 2,5H; empfohlen Hoehe 7,5H, luv 5H, lee 10H (H = Dachhoehe).

</div>
