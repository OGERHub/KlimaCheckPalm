# Operation: your work, references and results

<!-- source-sha256: 4b7964ce180ffbe69be65173df7b1c02b156d1d117a4acc228197ee864451258 -->

This guide covers use with an account consisting of a username and password
(access model 3 since 14 December 2026: project lead, members, sharing).

## Identify your account, profile and project

After signing in, check your account and profile in the header. A group account
gives everyone in the group the same workspace. Use **Sign out** to switch to
the intended account. Your administrator creates the account, assigns its
profile and provides the password.

Your **profile** determines which tools and views you can use. Your **role in the
project** (lead, member, shared) determines where you can use them. **Level** (Simple, Teaching, Research)
determines how much you can set; it appears only when your account has more than one level. Guest accounts and the administrator’s
**View as** preview provide read-only access.

| Group in the project menu | What you can do |
| --- | --- |
| **My projects** | Projects you lead: open the project, see its scenarios and runs, and model or simulate as allowed by your profile. Project leads with editing permission and a highest level above Simple can edit the baseline. |
| **Member of** | View the baseline, your own and shared variants and their finished runs. Create, edit and share your own variants. With simulation permission, you can run your own variants and the baseline at any level. |
| **Shared projects (read-only)** | View `ist` and finished baseline runs. With editing permission you can create your own project from it in **My work**. |
| **Archive** | Select archived projects manually if you have access. Administrators manage the project archive. |

## Start with your own copy

1. Reuse an existing project of your own for the assignment if you have one.
   Otherwise select an available template and enter a descriptive title under
   **My work → Copy as own project**. The project uses the site’s base model,
   plans and weather data. Create scenarios and runs within the new project.
2. Under **Scenario**, select the starting point in **Copy from**. Enter a
   new name of up to 24 lowercase letters, digits or underscores, a type,
   and at least one tag. **Create** makes an editable scenario if you have
   permission. Interventions are saved automatically. Use **Save** for
   **Description** and **Learning objective**.
3. **My work** lists your own active scenarios and runs in projects you own.
   Open work in an assigned project through the project menu. The actions in
   **My work** lead to scenario import, JSON export, results or the case recipe.
   **Results as ZIP** appears when an archive is available and your profile
   allows exporting.

A scenario contains a model state and its interventions. A case recipe also
records the weather, time window, simulation mode and output for a particular
run. Results belong to that case. If the scenario changes, create a new case
recipe to compare the updated model.

## Work together on an assigned scenario

Open the assigned project and the scenario that your group may edit.
Check the account in the header. Changes to the shared original are then
visible to other accounts with access. Agree who will make which changes
and record the state in the description and learning objective.

For independent designs, create your own variants in the project as a member.
You can view and copy variants shared with the project. Editing someone else's
variant requires an explicit editing assignment. With simulation permission,
you can run the baseline and your own variants. The project lead or an
administrator starts runs for variants owned by other members.

## Compare several weather conditions reproducibly

Use the same scenario state and change the weather selection or date for
each case. Record the purpose in the case form in the **Review** step and create a
recipe for every set of settings; the form stays after saving. Several cases at
once are created as a batch on the command line
(`python3 -m klimacheck_web.batch anlegen`).

Check the saved recipes before starting. Later changes in the current form
leave an existing recipe as saved. Compare available outputs under
**Compare simulations**. A weather comparison answers a different question
from the effect of an intervention. Record the changed settings, both case
IDs and the local model time in your analysis.

## Save and reuse earlier scenario versions

Before editing an existing scenario file, the server saves its previous bytes with
a checksum. If that backup fails, the change is not saved. **Scenario → Use the
saved version as a new copy → Load own versions** displays the latest saved versions.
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

Open **Plan a case** and check model, weather and simulation settings. The case recipe
defines these inputs in advance. Saved recipes serve as templates for new cases.
With the required profile permission, **Plan simulation → Download domain and model inputs**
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

## Keep your work organised

Give the project a title that describes the question, such as “Schoolyard shade
at the seating area”. Use short scenario names within the project, for example
`tree_seating_area` or `lighter_paving`. Record assumptions and the question
in the scenario description. In the case form, **Review** step, enter a purpose and
tags. Add a **Note** to your run later to identify the comparison you submitted
or record why you discarded a trial.

```ablauf
Active overview | Keep the scenario and case IDs that support your comparison.
Archive | Archive discarded scenarios and inactive runs individually.
Restore | Open the relevant archive and restore the item you want to use again.
```

| What do you want to take out of the active view? | Where to find it again and what stays available |
| --- | --- |
| Your scenario | Select **Scenario → Archive**. To return it to the active list, select it under **Archive** in the scenario menu and choose **Restore**. The base model and runs are retained. |
| Your inactive run | Find it by case ID under **Plan simulation → Simulations of this site** and select **Archive**. Set **Overview** to **Archive** and select **Restore** beside the run. Queued and running cases are excluded. |
| Entire project | An administrator archives the project. You can still select it under **Archive** while you have access. |
| Earlier scenario version | Under **Scenario → Use the saved version as a new copy**, load one of your earlier versions and give the copy a new name. |

The run list offers **Active overview**, **Own work**, **Shared results**,
**Archive** and **All visible**. Search by case ID, scenario, title or run note.
**My work** shows your active items. To restore an item, use the relevant
archive view.

A saved recipe, a built case and a run with output are different stages.
The status in **My work** helps you distinguish an unused recipe or an
aborted trial from a result. Archive a scenario and its runs separately. Archived scenarios still
contribute to h_max and can affect the grid of new cases.
Archiving changes the overview and keeps files, results, storage use and
permissions in place. If files need to be removed, give the administrator the
project and full case ID. Save any outputs you need first. The
[Admin help](adminhilfe.md) covers management of case folders.

## Announcements after sign-in

Signed-in users receive the announcement after the interface loads, once for each
publication and browser. If a dialog or drawing tool is open, use
**News · new** to open it when ready. **Read · close** stores only the
publication ID in the browser. **News** reopens the message. The server
collects no readership statistics and sends no email. A shared browser uses one
read marker for all its users. Clearing the website data makes the announcement
appear again. Publishing leaves active sessions running.
