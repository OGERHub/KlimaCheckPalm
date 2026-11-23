# Operation: your work, references and results

<!-- source-sha256: 45a0934a22d98141cb9f9aa26eaa7acd1fcb1bea3c2da8c9b2791ff66c23dea0 -->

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
