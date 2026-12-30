# KlimaCheck Web – Quick guide

<!-- source-sha256: 0b4748c7ba632e8bc8525c700b5ce8d0866872f3accb94fe30a7d65621c07d47 -->

Version 0.2.0. [User manual](anleitung.md).

Need an account? Select **Request access by email** on the sign-in page.
This opens your email application with the recipient and the subject
“klimacheck account anfrage”. The project lead provides your account details.
If you use webmail, select **Using webmail? Show address** instead.
You can copy the contact address and use the displayed subject in your webmail application.
If clipboard access is unavailable, select and copy the address manually.

## Example: What would an extra tree do for the schoolyard?

Compare existing conditions with a proposed change and find out where heat exposure
changes in the afternoon. To create your own scenarios and start new simulations,
use a project that gives you the necessary editing and simulation permissions.
You can also analyse a pair of finished runs that has already been shared with you.
If **Open learning path** is available, it takes you to the assignment for your account.

```ablauf
Baseline and scenario | Use the same project and change only the planned intervention in the scenario.
Two comparable runs | Use the same weather, date, time window and simulation settings.
Afternoon comparison | Select the same variable and local time. Record the finding with both case IDs.
```

1. **Check your account and open the project.** Sign in with your login and
   password. The header shows your account and profile. Select your project under
   **Study area** or **Schoolyard**. If your permissions allow, use **My work →
   Copy as own project** to create your own project from a shared one. Under
   **Member of**, you create your own variants; others see them only when you
   share them.
2. **Define the baseline and the scenario.** Use `ist` or the
   confirmed site survey, if the project has one. Under **Scenario**, select that
   starting point in **Copy from**. Create a scenario such as `tree_break_area`
   with a suitable type and tags such as “tree, shade”. Under **Interventions**,
   place a tree where you want it, if your profile offers that tool. The
   intervention is saved when you place it. Check what went into the model under
   **Info** or **Interventions of this scenario**.
3. **Select or prepare two comparable runs.** To start a new simulation, first
   select the baseline or scenario. Open **Plan simulation**, where the case form
   is shown. Check the weather and simulation settings and select **Save case recipe**
   in the **Review** step; the form stays afterwards. What you can set there depends on the **level** at the
   top: at Simple, weather and computation are fixed; from Teaching you choose day and weather; LES is only
   available at Research. For an LES,
   choose the margin around the study area in the case form under **Computation**:
   **Following the literature** (default) or **Reduced to the minimum** (fast, with a risk). The
   recipe records those settings. **Start with this recipe** submits the case
   to the queue. Repeat for the other scenario. If you reuse a baseline run, also
   check its grid and buffer. Prepare both recipes after mapping so the same
   model baseline is available to both.
4. **Record the finding.** Open **Results → Compare interventions**. Choose the
   baseline run as the **Baseline**, choose the tree run as the scenario, and
   view, for example, **mean radiant temperature** at the same local time. The
   difference is scenario minus baseline. Negative values here mean lower
   mean radiant temperature. Check a seating or play area and see whether the
   change is confined to the tree crown or extends beyond it. Record the
   variable, local time, case IDs and finding. The results describe the model
   conditions chosen for this comparison. In an LES the first hours cannot be
   evaluated yet, because the airflow still develops (guide value 3 to 6 hours);
   choose a local time after them.
5. **File your work.** Keep the scenario and runs that support your finding.
   Save the scenario JSON and any available reports or results you need.
   Archive your trials when you no longer need them in the active list.
   You can restore them later. [Keep your work organised](betriebsanleitung.md#keep-your-work-organised)
