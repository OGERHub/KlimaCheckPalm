# Course setup, roles and permissions

[Deutsch: vollständige Profil- und Adminreferenz](../de/unterrichtsprofile.md) ·
[Quick guide](kurzanleitung.md) · [Admin help](adminhilfe.md)

## Who can do what

| Role | Scope |
| --- | --- |
| Administrator | Manages accounts, role templates, per-account overrides and the learning path library. Creates courses and assigns a course lead and learner accounts. |
| Course lead | Maintains assigned courses in **Prepare a class**. Chooses the run pair and available actions and adapts step tasks and evidence in German and English. |
| Project lead | Manages project variants, runs and sharing. Course management requires a separate assignment. |
| Learner | Uses the actions permitted by the effective account profile and project access. The schoolyard path requires learner accounts to be project members. |

The levels **Simple**, **Teaching** and **Research** control which workflows
an account can open. They work alongside the account's rights and the
relationship to each project. Project members can work with their own
variants and view variants shared with the project, subject to their rights.
The account's role can have individual overrides. The administrator's
**View as learner** mode shows the assigned account's view with editing
disabled.
[Account and project recipes](adminhilfe.md#create-a-project-and-set-its-lead-and-members) ·
[Role rules](../../../web/klimacheck_web/zugaenge.py).

## Set up Planning the schoolyard

1. In **Admin → Prepare a class**, select the project, course level and
   learning path. Assign the course lead and learner accounts to the course.
   Give learner accounts membership of the course project.
2. For the comparison steps, choose two completed, compatible surface runs
   from the same project. The baseline uses the project's baseline scenario.
   The plan uses a variant shared with the project. Grid, position, weather
   and time reference have to match the required metadata.
3. Use **Actions for each learning step** to select the available actions.
   Course-specific task and evidence text can be written in both languages.
   Leaving a field blank uses the template text.
4. Use **Check learning steps** to see unmet prerequisites. Save the course
   and verify the learner view. The optional **Try it yourself** section lets
   learners develop and compare their own intervention when their rights
   permit it. The prepared runs cover the required comparison without a new
   run in class.

[Teacher's guide and teaching sequence](handreichung-schulhof.md) ·
[Course API](../../../web/klimacheck_web/server.py) ·
[Run-pair check](../../../web/klimacheck_web/lernpfade.py).

## Microclimate observations

The measurement learning path connects a question, sensor records, a case
recipe, a comparison and an explanation. The example series is synthetic.
Real observations are imported separately from weather forcing. The
observation CSV records sensor, location, height, quantity, unit, time,
averaging interval and value. Time includes its UTC offset. For mean
values it marks the end of the averaging window. The comparison projects
sensor coordinates into the stored grid and reads the model cell at each
sensor position. It selects the nearest output within the chosen time
tolerance and with the same averaging duration. For averages it compares
the end times of the intervals. The table shows both times and the model
value minus the observation. The available fields are surface temperature
and 2-m air temperature from LES. PALM measures the 2-m height from the
upward-facing model surface. Check which surface the sensor is above when
interpreting the comparison.

The site diagram maps observation points A and B from the plan of a
fictional campus to the PALM grid. The colours indicate surfaces and
shade. The diagram was made with the built-in ImageGen tool.

[Observation reference (German)](../de/unterrichtsprofile.md#mikroklima-auf-der-spur) ·
[Weather forcing interface](../../meteo-schnittstelle.en.md).

## Reuse and adapt a learning path

In the admin library, copy a template or create an independent learning
path. The editor supports bilingual task and evidence text and Markdown
import and export. Assign the saved path to a profile and, where required,
to a project and run pair. A course lead can adjust the steps for their
assigned course within the permissions set by the administrator.

[Project and course implementation](../../../web/klimacheck_web/static/admin.html) ·
[Full library reference (German)](../de/unterrichtsprofile.md#eigenständige-lernpfade).
