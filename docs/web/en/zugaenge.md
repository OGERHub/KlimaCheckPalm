<!-- source-sha256: 755d07dbe97d7b2de314f159148a4b6d69e622abd505eaee551f24e6be6408f1 -->
# Access model 3: accounts, project leads, members, sharing

English counterpart of [the German source](../de/zugaenge.md).

Status: 14.12.2026 (user administration step 3b). The rules are in
`web/klimacheck_web/zugaenge.py` (without web dependencies,
`web/tests/test_zugaenge.py`, `web/tests/test_zugaenge_web.py`). The access file
has `"version": 3`; a model 2 file aborts startup with a message and migration
command ([access file](#access-file-and-model-1)).

## Terms

- **Account**: login and password (scrypt hash, no plaintext). An account may
  represent a person or group; groups share their password themselves. Personal
  logins: first letter of the first name followed by the surname, in lowercase
  (`mmuster` for Max Muster). Each account has a **role** (tools and permissions,
  [Admin → Roles](adminhilfe.md#edit-a-role-and-let-individual-users-deviate)), optionally a **start project** and the
  **Guest (read only)** switch.
- **Project**: has at most one **project lead** (without a lead: admin only), a
  list of **members** (the lead is always a member) and **sharing** (`geteilt_mit`:
  nobody, `"alle"`, or a selection of accounts).
- **Shared**: accounts with which a project is shared are not members. They see
  only the baseline and its completed runs and may copy it as their own project.
  “Everyone” does not apply to guests.
- **Ownership and sharing (step 4, 26.12.2026)**: a variant belongs to its creator.
  Members see the baseline, their own variants and variants shared with the
  project. Creators and the project lead can share and withdraw sharing.
- **Variant selection (transition)**: an existing selection of visible and
  editable variants continues to apply additionally. `scripts/varianten_umstellen.py`
  lists who would lose variants without the selection and proposes sharing;
  `--anwenden` backs up the access file and applies the proposed sharing.
- **The project lead is in charge (26.12.2026)**: within their project, the lead
  has the same options for variants and runs as the admin. The creator remains
  recorded. Groups still do not interfere with each other: members change only
  their own variants.
- **Maximum heights (26.12.2026)**: each project has a maximum tree height and
  building height, each 30 m unless configured otherwise (`zugaenge.hoehen`).
  The lead sets them under “Prepare teaching”, the admin also in project
  administration. The values apply to members in Simple and Teaching modes and
  to accounts whose highest mode is Simple, including in their own project
  (`zugaenge.hoehengrenze_gilt`). They do not apply to the admin, Research mode
  or the teacher as project lead. The server checks placement and changes
  (`speicher.hoehen_pruefen`): tree, PALM tree (without a custom height, the
  genus value counts), vegetation painting, building and building changes;
  crown width must not exceed the tree limit. Existing content in the baseline
  and variants remains; a building already above the limit keeps its height
  but cannot be made taller.

## Who sees what

| Relationship to project | Variants | Runs | Editing |
| --- | --- | --- | --- |
| Project lead | All | All | All variants and runs as admin: change, share, archive, load earlier versions; start, cancel, continue, archive, permanently delete runs (exact case identifier as confirmation, `laeufe_loeschen` permission); also the baseline when the project is shared or a copy, including baseline materials with the material editor (unless the highest mode is Simple) |
| Member | Baseline, own, shared and according to variant selection | Own runs and finished runs of visible variants | Own variants (and those **editable** according to selection); create copies of visible content; compute own variants and baseline in every mode; never change baseline; one run at a time in Simple mode; import, upload, plans and batch remain with the lead |
| Shared | Baseline | Own runs and finished baseline runs | None; copy to own project |
| Guest as member | Baseline, shared and according to variant selection | Finished runs of visible variants | None |
| Guest, shared | Baseline | Finished baseline runs | None |
| Otherwise | – | – | – |

A project with the `geteilte_laeufe` list (the former legacy courtyard) shows
non-leads only those runs and their own. Admin is a separate login with
“View as account X”.

## Login

On the first visit, the login page displays the introduction and form in the
first matching browser language (German or English). A saved choice takes precedence.

Login and password at `/anmelden`. The session (`kc_zugang2` cookie, 30 days)
is signed with the admin password and the account's password hash: a new
password or switching off “active” ends all sessions for that account. At most
ten failed attempts per address per minute. Acknowledgement of the
[privacy notices](datenschutz.md#acknowledgement-at-sign-in) is stored once per version (`hinweise` field
on the account: page checksum, date). The checkbox appears only after a correct
login and password (response 409), and only while the current version remains
unconfirmed; an incorrect password reveals none of this.

## Administration

**Admin → Projects** shows the project table at the top: project (identifier),
project lead, number of members and variants, baseline confirmed (date · SHA).
Clicking a row opens **Edit project** with title, project lead, members (user,
role, transitional variant selection, **×**), sharing and states (baseline and
variant tree with creator, display only; editing in step 4). **+ New project …**
creates an empty project and assigns its lead.

**Admin → Users** shows the user table (login, alias, role as “Title
(identifier)”, number of overrides, active, PALM expert mode). Clicking a user
opens role, alias, start project, **Member of**, guest, active, expert mode,
new password, view as and remove, plus the role's profile editor. Role fields
are grey there; a changed field is an override for this user. **Save user**
writes only overrides, never the role. The start project is one of the projects
in which the account is a member or which are shared with it; without a
selection, it starts in the first project it leads. Every action takes effect
immediately. Initial passwords appear only in the action response and are not stored.

- **Set your own password**: when creating an account or under **New password**,
  enter the password in both fields. Entries must match. Allowed: 8 to 200
  characters from `A–Z`, `a–z`, `0–9` and `_-!"§$%&/()=?+#`. Each of these four
  groups must occur at least once. Two empty fields generate a random password.
  Self-chosen passwords are not displayed after saving.
- **View as account**: the admin sees the interface in this browser as the
  account would, read only; “End view” in the admin area or logging out ends it.
- **PALM expert mode**: initially disabled for every account. Only the admin
  grants it, and only in a role with expert mode (Research template). The user
  can hide it and show it again after a warning. It applies to a personal login
  with an active account whose profile permits computation and freely adjustable
  computational values. The profile must specify or offer the Research workflow.
  Admins can use the mode in their own account. Guests and “View as” use the
  interface read only. After permission is withdrawn, visible expert recipes
  and results remain readable. Building, starting and re-queuing from a
  checkpoint require permission. Already queued and running requests continue
  under the existing rules.
- **New project** (interface: My work → “Copy as own project”): copy of the
  baseline of a shared project or one you lead; the person copying leads the
  copy. The new project shares the site's base model, plans and climate;
  variants and runs are its own. **Empty project** creates its own site package
  with a mapping scenario and official aerial image as a template.
  [Mapping a schoolyard](anleitung.md#map-a-schoolyard-from-aerial-imagery)

## Everyday administration tutorial

| What you want to achieve | Where to configure it |
| --- | --- |
| A person or group should lead a project and create variants | **Projects → Project lead** |
| Further people should collaborate in the project | **Projects → + Member …** |
| A class should see and copy the same initial state | **Projects → Sharing → Selection** with the class accounts, or **everyone** |
| An account should be allowed to compute or export | **Users → Role** or an override under **Permissions** in the editor |
| An account should use RANS or custom PALM parameters | Research role, check **Users → PALM expert mode**, then **Save user** |
| Someone should only read | **Users → Guest**, then add as a project member or share the project with them |
| You want to check their view | **Users → View as**, then **End view** |

### 1. Create a new project for a person

1. **Admin → Projects → + New project …**: select title, identifier (such as
   `mof_auswertung`), site and **project lead**, then **Create**. If the account
   is missing, create it first under **Admin → Users** and pass on the initial
   password displayed once through an agreed channel.
2. Use **View as** to check whether the project appears under **My projects**.
3. To work, the person selects **Scenario** in the project, enters a name,
   selects the initial state under **Copy of**, sets **Type** and at least one
   **Tag**, then clicks **Create**.

### 2. Work together in a class

The teacher leads the class project. Class accounts (individuals or group
logins) are **members**: each group creates and computes its own variants.
Other groups see them only after sharing and can then copy them. The teacher
sees all variants and runs.

### 3. Separate submissions

**Share** the template project with the class accounts (selection or everyone).
Each person creates their own copy through **My work → Copy as own project**
and leads it. Alternatively, the admin creates individual projects and assigns
a lead for each copy.

### 4. Pause an account, replace a password, transfer leadership

- **Temporarily block.** Uncheck **active** for the user and save. Sessions end;
  leadership and memberships remain.
- **Replace password.** Open **New password**, enter it twice or leave both
  fields empty for a random password. Previous sessions end.
- **Transfer leadership.** Select another **project lead** in the project and
  save. The previous lead remains a member until removed with **×**.
- **Remove account.** First transfer leadership of every project it leads, then
  click **Remove** for the user. Files remain; the account disappears from
  members and sharing.

### External specialist guests

1. Under **Admin → Users**, create the login, such as `palm_gast`, with the
   **Research** role and **Guest (read only)**. Pass on the initial password
   displayed once separately from the login link.
2. Under **Admin → Projects**, add the guest as a **member** of projects to be
   reviewed, or **share** those projects with them (then they see only the
   baseline). “Sharing → everyone” does not apply to guests.
3. Choose a **start project** and check the project list with **View as**.

Guests can view and compare existing results and open saved run reports. The
API blocks computational requests, changes, batches, exports and diagnostic
downloads. Together, guests can perform up to four concurrent map and evaluation
requests per web process. Further requests receive HTTP 429. A time-series
query is limited to 16 locations. After the appointment, switching off
**Active** ends current guest sessions.

### Targeted project and scenario sharing

Removed with step 3b (14.12.2026). Project lead, membership and sharing now cover
what scenario sharing, areas, baseline sharing, legacy root, observers and
“Assigned projects only” previously controlled. Migration adopted existing
sharing as membership with variant selection (see below).

### Archiving sites and projects

**Admin → Sites and projects** shows active entries and the archive.
**Archive** moves the selected entry to the **Archive** group in site selection.
An active project is preferred when opening. Existing direct links and manual
selection in the archive continue to work for authorised accounts. **Restore**
returns the entry to the active list.

Archive status applies to each individual entry. If an active project uses an
archived site's base model, it can still load it. Project files, running
requests, results, leadership and members remain. Status is stored in
`KC_DATEN/gemeinsam/projektarchiv.json` and belongs in the installation backup.

### Importing completed sites and scenarios

Copy a completed **site package** into a new directory
`KC_DATEN/projekte/<kennung>/paket/`. `paket.json` and the associated rasters
are directly inside this directory. If a complete project with `projekt.json`,
`paket/` and `varianten/` already exists, place the project directory as a whole
under `KC_DATEN/projekte/`. KlimaCheck detects new site packages when the web
interface reloads. In an installation with user accounts, configure the new
project's lead, members and sharing under **Admin → Projects**.
[Contents of a site package](../../../spec/standortpaket.en.md#structure)

Import a **scenario JSON** through **Study area → Scenario → Import**. First
select the target project at the appropriate site at the top. Enter the desired
new name in the field above **Create**. If left empty, KlimaCheck uses the last
part of the filename after the final underscore. Specify a type and at least
one tag before import. The JSON file contains measures and their coordinates.
The selected site package provides the associated base model.

### 7. Backing up and retrieving scenarios

| Occasion | Procedure |
| --- | --- |
| Pass on or store a variant's current state externally | Select project and variant, open **Scenario → Export** and save the JSON file |
| Resume earlier editing | Open **Scenario → Use saved version as new copy → Load own versions**, select a state and **Create** under a new name |
| Remove an old variant from the work overview | **Scenario → Archive**. The variant remains in the **Archive** and can be retrieved there with **Restore** |
| Restore operation after storage failure | Back up project data including site package and history, profiles, private access register and required jobs on a separate medium |

The JSON file from **Export** contains scenario data. A complete backup also
needs the base model and, where applicable, the site data referenced by the
project. In the MOF-sapflow data directory, variants are under
`projekte/mof_sapflow/varianten/` and local history under `varianten/.verlauf/`.
When restoring an earlier version, KlimaCheck checks the saved checksum and
creates a new variant. Earlier states are available to creators and the admin.
[Scenario backup and restoration](betriebsanleitung.md#save-and-reuse-earlier-scenario-versions)

### When a project, scenario or action is missing

| Observation | Check first |
| --- | --- |
| Project missing for the intended login | Listed under **Members** or **Sharing** in the project? **Member of** on the Users tab shows the projects |
| Scenario menu shows only **Baseline** | The project is shared with the login. For own work, use **My work → Copy as own project** or add as a member |
| A member does not see all variants | **Variants (transition)** column in the members table |
| Measures, computing or export missing | Check **Role**, **Guest** and relationship to the project. **View as** provides a read-only check |
| An earlier scenario missing from the active list | Check **Archive** in scenario selection |

## Access file and model 1

Access model 1 has been removed since 13.12.2026; since 14.12.2026 (step 3b),
the server reads access model 3 only ([decision](../../../DECISIONS.md)).
`web/starten.sh` and the readiness check (`install/pruefen.sh`, web and gesamt
roles) check the access file (`KC_BENUTZER`, default
`~/.config/klimacheck/benutzer_profile.json`) before startup. If missing, invalid
or in model 1 or 2, startup aborts with the file and a hint in German and English,
without file contents. There is no silent fallback to an empty file. Initial
setup (`bash install/04_klimacheck.sh`) creates an empty access file in access
model 3 (file permissions 0600); an existing file remains untouched.
`install/tests/test_neuinstallation.py` demonstrates the path from an empty
installation to the first project with a member.

`scripts/mitgliedschaft_umstellen.py` migrates a model 2 file, first as a plan
with a change list, then after approval of its checksum:

```bash
.venv/bin/python scripts/mitgliedschaft_umstellen.py --zugaenge DATEI --daten DATENWURZEL --jobs JOBORDNER \
  --plan NEUER_ORDNER
.venv/bin/python scripts/mitgliedschaft_umstellen.py --zugaenge DATEI --daten DATENWURZEL --jobs JOBORDNER \
  --plan NEUER_ORDNER --anwenden --freigabe SHA256
```

The change list compares visible variants and runs before and after for each
account; entries without a catalogue project and without data are removed.
For model 1, the migration script is in version history:
`git show fb9106e:scripts/zugaenge_migrieren.py`.
