# Material and profile editor

<!-- source-sha256: 8db030b1d4f86bdac7f360526c0aa732101dca39bdcdf2d647c9846c95f3dd00 -->

German source: [materialeditor.md](materialeditor.md).

Commission and approval: 10 December 2026, extended with system/user separation and working versions
on 11 December 2026, see `DECISIONS.md`.

The editor in model construction uses the shared material collection. The system baseline
comes from the supplied material database, surface catalogue and unchanged
site package. User versions are stored under `KC_DATEN/gemeinsam/materialien/`. Entries retain
the material database's data model: properties with value, unit,
status and provenance, and layers with material references. System entries are
templates. Editing them saves a user version under the same stable ID;
this takes complete precedence over the system definition. Names are not references.
An explicitly new copy receives its own `eigen:<UUID>` ID.

The original database remains read-only in the web editor, including for admins. System corrections
are separate admin maintenance in the versioned collection, with justification and source evidence
or a documented error. Users can submit a correction notice; it does not automatically change any
system values. This change does not add a ticket system.

Saving a user version does not change any model assignment.
Application takes place explicitly in an editable scenario. Every
assignment records the complete selected definition state, including
referenced materials, in the scenario. New working states are saved there without a
material revision hash. When resolving for preview and case construction, the core checks
the definition and calculates a checksum; its permanent place is in the frozen
simulation case, not in every library editing step. The core
translates this state into package material sets; web and CLI use
the same route. The site package is not overwritten.

The interface shows input values, provenance, changes, uses and
the actual PALM implementation. Incomplete definitions can be saved as
drafts but cannot be assigned. The existing
adapter requires eight soil layers and four wall/roof layers; other
layer counts or differing soil depths are not silently reduced.

Buildings are edited through the existing scenario measures. The
selection names the building group connected along cell edges and its extent.
Footprints are drawn with the existing new building and demolition tools.
The import baseline and already built cases remain unchanged.

## Operation

**Model construction → Materials, profiles and buildings** opens the shared
library. Reading is possible with existing project access; admins and users with the profile permission
**Edit own materials and profiles** can edit their own
user versions. This permission is granted under
**Administration → Profiles → Permissions**. Project and
scenario permissions also apply; observers and read-only access cannot write.
The new permission also permits assignment of custom library profiles. Without it,
the restricted material selection remains binding. Assignment still requires
an editable scenario and the
relevant tool permission. Model assignments in `ist` are not possible.
Library changes are allowed for admins even when the current state is selected;
the same applies to a project lead with the corresponding permission if their highest
level is not Simple (addendum by creu, 26 December 2026). The user library is
shared across the installation; existing model assignments remain frozen.

Search, categories and the views **Current materials**, **System templates**
and **Own materials and customisations** appear on the left. System templates are read-only.
**Create / edit own customisation** opens the effective version.
The entry identifies **System template**, **Own customisation** or **Own material**;
**Based on: …** and **Your changes compared with the template** explain changed values
without marking them as errors. The ID is in the technical details; entries with the same name
but different IDs receive an addition in the list.
Name, properties with
SI unit and provenance, and layers are edited on the right. A layer can
reference a library material or explicitly contain copied custom
values. New library references use stable IDs and resolve the current
user version. Old explicit hash references (`id@sha256`) remain readable.
The preview compares old and new effective
values. Building albedos are additionally shown with the PALM albedo type
selected by the existing adapter and the albedo value actually passed.

Saving requires a justification and replaces the current working version.
An edit counter protects against stale browser states; no
hash history is created for each save. **Reset to system template** deactivates the
customisation; the counter continues so that stale browsers cannot restore it.
Previously assigned material states are preserved. Only
**Assign this version** activates area drawing or
selection of a connected building group. The area and extent
of the building group are displayed. A building group that has changed in the meantime
is rejected when writing. The scenario's undo function
reverses an assignment.

A soil profile changes the hydraulic soil layers under the area,
while the existing surface remains. A surface set transfers
its complete structure. Walls and roofs are assigned separately.
Custom surfaces also appear in the **Measures → Surface** tool (and demolition), in the
**Own materials** group, once per identifier with the most recently saved state. Nothing is silently hidden
(DECISIONS, 13 December): `GET /api/materialien/belaege` responds with `{eintraege, voraussetzung}`. Each entry carries
`zuweisbar` and `befunde`; entries that cannot be assigned appear greyed out with a reason in the group, followed by a notice
that they can be corrected under “Materials, profiles and buildings”. `voraussetzung` names what the access lacks
(`ist`, `projekt`, `szenario`, `recht_szenarien`, `werkzeug`, `recht_materialien` for the library permission
`materialien_bearbeiten` or a profile without material selection); the interface shows the reason. A
profile's material selection restricts only system and model surfaces. As in the
material editor, the choice is sent as `materialauswahl` to `POST /api/massnahme` and checked again after binding.

Required information for an assignable surface: kind (pavement, vegetation, water), the appropriate PALM type and,
except for water, the PALM soil type, plus either a soil profile or 8 layers at the PALM soil depths. The
soil type for pavement and vegetation is prefilled with the catalogue assumption (`unterbau_belag`, soil_type 2) and
marked as an assumption; a soil profile does not replace it because PALM requires it at every pavement and
vegetation cell. Suitable soil profiles are custom profiles with 8 layers and individual soil materials with
complete hydraulics (uniform column, assumption according to DECISIONS, 13 December). `GET /api/materialien` returns
`als_bodenprofil` for each soil profile (empty or a finding); the editor selection shows unusable entries greyed out with a
reason. After checking and saving, the editor reports “Usable in the model: yes” or “no, missing: …” and names
the reference: saved state or current inputs that have not yet been saved.

Editor operating state (DECISIONS, 13 December): alongside `schreiben`, `GET /api/materialien` returns the reason for a block
(`schreibgrund`: `recht`, `ist`, `projekt`, `szenario`; empty if writable). Each blocked write button shows
the reason visibly beside it (`aria-describedby`); the system view shows its own reason; assignment and
building editing name the missing editable scenario. A line above the form shows “Saved”,
“Not saved: inputs changed” or “Not saved: new material”. Check findings and rejected
saves (missing justification, server error code in `message.params.reason`) appear in red at the relevant field
(`aria-invalid`, message via `aria-describedby`); findings without their own field (layers, hydraulics) appear at the soil profile
or layer structure.
Window fraction and transmission are in the wall/roof profile. A custom
window profile can be referenced as another four-layer structure;
alternatively, the explicitly displayed default window structure of the
PALM building type remains effective. For new library profiles without a window fraction,
the type default is retained (`fensteranteil_palm_vorgabe`). For old
package sets without this feature, previous behaviour continues to apply.

## Storage and shared calculation route

`core/klimacheck_core/materialprofile.py` translates the data model of the
shared material collection. The user store in
`web/klimacheck_web/materialeditor.py` adds custom entries of the same model
to the supplied definitions. It atomically replaces the file
`gemeinsam/materialien/<Hash der Kennung>/entwurf.json`. The folder hash represents only
the stable ID and is not a material revision hash. The file contains the entry,
edit counter, time, author, justification and withdrawal status, with no frozen
collection or revision hash. Write operations are locked; a stale counter is
rejected. Existing `<Revisionshash>.json` files remain unchanged and readable.

The normal scenario measures receive `materialbindungen` with role,
package code and complete frozen collection including all
referenced materials. `szenario.anwenden` checks existing hashes; new assignments explicitly
marked as working versions receive a checksum when resolved. It binds
the definitions exclusively into the scenario copy. The PALM adapter
reads the resulting package material sets. This also applies to CLI case construction.
The existing scenario and domain storage records values and provenance;
the build log additionally identifies the material revisions used.
Old material names continue to be supported for existing scenarios.

API: `GET /api/materialien`, `GET /api/materialien/eintrag`, `GET /api/materialien/belaege`,
`GET /api/materialien/gebaeude`, `POST /api/materialien/vorschau`,
`POST /api/materialien`. The old admin paths remain protected as compatible aliases.
Assignment uses the existing
endpoint `POST /api/massnahme` with additional `materialauswahl`. The read endpoints
accept `komponente=wirksam|system|nutzer`; `zuruecksetzen=true` on the write endpoint
also requires a justification and the current editing state.

## Verification

```bash
PYTHONPATH=core:web .venv/bin/python -m unittest core.tests.test_materialprofile core.tests.test_szenario core.tests.test_paket_materialien core.tests.test_materialwerte_im_code
PYTHONPATH=core:web:web/tests .venv/bin/python -m unittest discover -s web/tests -p test_materialeditor.py
node web/tests/test_materialeditor_ui.js
node web/tests/test_materialeditor_ui.js --browser
```

The API tests normally run through ASGI including middleware.
If the runtime environment blocks AnyIO thread startup, the same test can
be run with `KC_TEST_OHNE_THREADS=1`. Synchronous handlers then run
in the test process; this does not demonstrate normal threaded operation.
The optional browser test requires Playwright and Chrome/Chromium with a
working sandbox. Missing browser acceptance is reported separately.
No test starts PALM or uses production projects.

Executed on 10 December 2026 on base commit `c69a3f5` with uncommitted
editor changes: 42 core checks, 12 editor/API checks with
`KC_TEST_OHNE_THREADS=1`, JavaScript syntax, editor DOM test double and
existing profile UI checks passed. The DOM test double checks opening,
value transfer, saving without a model change, soil profile assignment and
read protection. It does not check browser layout. The regular ASGI run ended here
at the time limit. Browser startup failed with `setsockopt: Operation not
permitted`; the installed Playwright additionally reported a
`rimraf: callback function required` error during cleanup. These
two regular acceptance checks remain open.
