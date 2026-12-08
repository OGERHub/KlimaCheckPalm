# KlimaCheck Web – Quick guide

<!-- source-sha256: 03c55ae493a29e789384eb2e20fdcf385e0d1be4444d22926c04c8051b8f3be0 -->

Version 0.2.0. [User manual](anleitung.md).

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
   Copy as own project** to create a project from a shared template. Under
   **Assigned projects**, you can work with the scenarios and actions granted
   to your account.
2. **Define the baseline and the scenario.** Use `ist` or the
   confirmed site survey, if the project has one. Under **Scenario**, select that
   starting point in **Copy from**. Create a scenario such as `tree_break_area`
   with a suitable type and tags such as “tree, shade”. Under **Interventions**,
   place a tree where you want it, if your profile offers that tool. The
   intervention is saved when you place it. Check what went into the model under
   **Info** or **Interventions of this scenario**.
3. **Select or prepare two comparable runs.** To start a new simulation, first
   select the baseline or scenario. Open **Plan simulation**, check the weather
   and simulation settings, and select **Create and check case recipe**. The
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
   conditions chosen for this comparison.
5. **File your work.** Keep the scenario and runs that support your finding.
   Save the scenario JSON and any available reports or results you need.
   Archive your trials when you no longer need them in the active list.
   You can restore them later. [Keep your work organised](betriebsanleitung.md#keep-your-work-organised)
