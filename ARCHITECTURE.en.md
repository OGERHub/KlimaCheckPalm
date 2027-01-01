<!-- source-sha256: c0b82fe8b4332a90556d2d2ea9f89b3330d62cf8499a60e7470138395bd477d1 -->
# ARCHITECTURE – binding structure

English counterpart of [ARCHITECTURE.md](ARCHITECTURE.md).

Architecture summary. Details are in the linked documents. Reasons and rejected alternatives:
[DECISIONS.md](DECISIONS.md). Implementation status: [STATE.md](STATE.md).

This description applies to ongoing development of **KlimaCheck 0.3** on the
public `main` branch. The [changelog](CHANGELOG.md#03--in-entwicklung) lists
the scope of each version.

## Principle

KlimaCheck is an educational and planning tool built around **PALM** as its
computational engine ([ADR 0002](docs/adr/0002-palm-vorrang.md)). KlimaCheck
builds inputs, starts and manages runs, and evaluates results; it prepares
weather forcing, initialisation, the site and vegetation and derives evaluation
quantities. PALM solves flow, the energy balance and radiation. KlimaCheck adds
case-specific PALM source corrections for LES.
[SCIENCE](SCIENCE.en.md) · [Own methods](docs/palm/eigene-physik.en.md)
· [PALM source corrections](docs/palm/palm-source-corrections.en.md).

The upstream `projekt.json` plans cases. Before model construction, every new
individual or batch case uses a complete `<fall>_rezept.json`, checked by
`core/klimacheck_core/fallrezept.py`. It binds computational settings, input
state, output profile, start configuration and organisational labels; web,
project batch and CLI use the same case builder. The later `_fall.json` records
the derivations and recipe hash. Contract: [case recipe](spec/fallrezept.en.md).
The admin pipeline reads this metadata and visibly derives missing legacy
information without writing anything back.

The case form is under **Plan simulation**. Research, teaching and discovery
use the same recipe contract. “Edit as a copy” adopts the settings and resolves
the inputs for a new case. “Repeat unchanged” uses the template's bound inputs.
The API checks profile, project and weather permissions again.
[Using the case form](docs/web/en/anleitung.md)

Profile-specific learning paths can use the same text and graphic components
as floating, non-modal tasks with completion criteria, map actions and local
learning notes. This learning mode does not create or start case recipes;
simulation and learning progress remain separate.
[Teaching profiles](docs/web/en/unterrichtsprofile.md).

New package-based cases additionally freeze the site after measures as
`<fall>_domain.nc`, bound by a hash in the build log. QGIS export is generated
from it without reloading current project data. The complete NetCDF input
archive bundles prepared PALM inputs, meteorology and case control; results
remain separate. Contract: [model export](spec/modellexport.en.md).

The regular [shade-roof measure](docs/palm/schattendach.en.md) uses its own height
and construction rasters, preserved by package, domain and GeoPackage export.
When roofs are present, the PALM adapter adds the 3D building geometry with
type 7 and open air below; without roofs, the 2D export is retained.

## Strands and interfaces

| Strand | Directory | Task | May import |
| --- | --- | --- | --- |
| A Core | `core/klimacheck_core` | Read site package, static driver, vegetation, scenarios, forcing, grid, UTCI, storage paths | Only itself |
| B Site | `site/` | State adapters (open data HE, NRW), site and forcing recipes, project runner, data manifest | `core`; the language module from `web` for output; the project runner additionally `web` (batch, export) |
| C Interface | `web/klimacheck_web` | Web interface, batch runner, results, reports, storage, downloads | `core`; also `fall_bauen.py` from case construction (import in `speicher.py`) and the state adapters from `site/` as separate processes (OpenData import, `opendata.py`) |
| Case construction | `validation/palm/les_tag` | `fall_bauen.py`: PALM drivers, namelist, PALM-meteo configuration | `core`; the language module from `web` for the build log |

- The **interface between site and core** is the site package. Its rasters use
  the coordinate system specified in `paket.json`. The package file also
  describes location and rotation. Custom material sets are in `materialien.json`.
  [Site package contract](spec/standortpaket.en.md)
- **PALM, PALM-meteo and palm_csd** (GPL-3.0) come from the bound PALM source
  version 25.10.1 (`d0c15822`) outside the repository. The installer applies the
  PALM-meteo patches from `install/patches/`. For LES, KlimaCheck creates
  case-specific PALM source copies in `USER_CODE/`. The build records the
  changes applied and their checksums.
  [PALM source corrections](docs/palm/palm-source-corrections.en.md)
- `legacy/` (v0.8) is frozen ([ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md));
  only `legacy/klimacheck-v0.8/app/geometry.json` is published (source of the
  legacy courtyard, `validation/palm/legacy_standort.py`).

### Shared material collection (v2 development)

The integrated [material editor](spec/materialeditor.en.md) separates the
supplied system base from user versions under `KC_DATEN/gemeinsam/materialien/`.
For the same stable identifier, the user definition takes full precedence;
without customisation, the system base applies. Saving replaces only
`entwurf.json` for each identifier, with an edit counter and no new hash
revision. Old hash revisions remain readable. The library does not change any
assignments automatically. Scenario measures bind complete entry states;
older assignments already contain checksums. `materialprofile.py` translates
them into package material sets. Web and CLI use the same scenario core. The
build log names the revisions used; old cases do not reload current library values.

New material assignments contain the complete selected working state without
a revision hash. During resolution, the core generates the checksum for the
model implementation; case construction records it in the specific frozen
simulation case. Transient preview checksums are not stored library revisions.
The web editor has no write path to the original database. Technical system
corrections remain reserved for justified, source-supported and versioned
admin maintenance.

`core/klimacheck_core/materialdatenbank.json` brings existing substances,
constructions, soil/water and 1D/3D plants together in one data model with
provenance for each property. Project corrections, model mappings and original
information remain traceable. The JSON file is the maintained source
([DECISIONS](DECISIONS.md), 07.12., 11.12.2026); the former archive tool
`materialdatenbank_extrahieren.py` was removed on 29.12.2026; contract:
`spec/materialdatenbank.schema.json`; scope, evidence and inconsistencies:
[material database](docs/materialdatenbank.en.md).

Goal (decision of 21.11.2026): the database becomes the sole maintained location
for all parameterisations; PALM is the reference system and takes precedence.
Values from other model families (SOLWEIG, MITRAS as examples) are separate
calibrations and are not transferred 1:1; a lightweight custom core or SOLWEIG
should later read the same parameterisation. Since 07.12.2026, the database has
been the sole source of material values (ADR 0006, decision 9). It contains
PALM tables with row evidence, SOLWEIG, catalogue, legacy, project assumptions
(`annahme:`), tree values with literature evidence and the documented project
materials as flat entries (`material:`, `aufbau:`, `boden:`, `pflanze_1d:`).
Loader, values and precedence: `core/klimacheck_core/materialbestand.py`. Case
construction (`palm_treiber.py`: albedo types, vegetation roughness, window
fraction, surface construction), tree generator (`palm_baum.py`), web interface,
run folder and help read from there; the surface catalogue references entries
with `db:<Kennung>#<Eigenschaft>`. A test reports material values located in
code instead of the database.

Schema 0.2 distinguishes initial creation from all sources (17.11.2026, in git
history) from later processing of the stored collection without external source
access; a new PALM version is compared with `--palm` and adopted only deliberately.
SI source values, layer evidence, variants and open literature/normalisation
questions are explicitly checked or reported; missing data are not replaced.

The additional API `core/klimacheck_core/referenzzustand.py` freezes the site
after measures as immutable reference stage 0.1. It is not called by production
case-building/GUI paths. Forcing and thermal initialisation are therefore not
yet fully resolved physically. The parallel comparison uses the same existing
PALM adapter; transport parity and independent model validation are separate
forms of evidence. Contract and progress:
[reference state](spec/referenzzustand.md),
[homogenisation report](docs/homogenisierung.md).

## From place to result

```text
Site     eingaben/ (provenance) ─ standort_bauen.py ─► paket/ (base model, scenario "ist")
Project  varianten/ (measures) · climate (profile or measurement series) · computational profile
Case     fall_bauen.py → pmeteo (LES) → palmrun        (per scenario × climate × calculation)
Result   report, scenario package, analysis package → projekte/<p>/ergebnisse/<fall>/   (after each run)
```

Details: [storage overview](docs/ablage.en.md#overview-of-inputs-cases-and-outputs), case
path in [STATE.md](STATE.md#software-4-wie-ein-fall-entsteht).

## Data

- **Data directory** `KC_DATEN` outside the code repository, with its own git.
  Text (recipes, provenance, scenarios, reports) in git; large files (rasters,
  NetCDF, archives) excluded via `.gitignore` and recorded with SHA-256 in
  `MANIFEST.sha256` (`daten_manifest.py`). Details: [docs/ablage.en.md](docs/ablage.en.md).
- **Three layers:** (1) inputs in the data directory; (2) results per case in
  `projekte/<p>/ergebnisse/<fall>/`, text in git, rasters with checksums only;
  (3) raw output on the compute machine (`_palm_runs/JOBS`), handed over as a
  raw package checked against the run report (`lauf_paket.py`, “Download” in the interface).
- **Site and project** ([docs/ablage.en.md](docs/ablage.en.md#sites-and-projects)): site = place and
  base model with inputs, plans and **curated meteorology**; project = work at
  a site with its own variants, climate versions, cases and results. Inheriting
  projects reference it with `"standort"` in `projekt.json`. Meteorology is
  mirrored from the site (reference), changed only in the project and returned
  only through curation.
- **Project copy:** ZIP exchange of the baseline model and all scenarios as a new,
  independent project without domain matching or simulations. A local `ist.json`
  also preserves a baseline variant previously inherited from the base project.
  [Storage and format](docs/ablage.en.md#project-copies-between-installations).
- **Base model:** open data through state adapters with QGIS remapping
  (DECISIONS 22.12.2026). No return path from results to QGIS.
- **Case names** `<projektkürzel>_<szenario>_<kennung>`, where the identifier is
  a checksum of the computational parameters (`laufkennung.py`, DECISIONS
  29.12.2026); at most 80 characters (PALM).

## Operation

- Linux only (Debian/Ubuntu); setup with `install/` ([install/README.en.md](install/README.en.md)).
- The classic installer and terminal administration use `install/ablauf.py`
  as their shared step plan. Public configuration, private workflow states
  beside the environment file and explicitly confirmed actions are separate.
  The assistant performs no privilege escalation or automatic data moves.
  [Installation analysis](docs/installationsanalyse.en.md)
- Shared storage has a guided setup dialogue with a local public storage plan,
  manual system steps and cross-checks on both nodes. Stored plans add mount
  and path mapping checks to the start check. SSH trust is a separate optional
  dialogue; it does not encrypt parallel NFS traffic.
  [Guided network setup](docs/installations-netz.en.md)
- Operating instructions do not grant agents permission to install or use
  privileges. The general ban on privileged execution is in
  [AGENTS.md](AGENTS.md#arbeitsweise). The prepared watchdog/service changes
  still need independent security review; their presence confirms neither
  installation nor activation.
- Optional availability monitoring with separate systemd watchdogs for tunnel
  and web service: probes of the local API, tunnel metrics, internet target
  and public API together with a simultaneous load snapshot. Limited restarts
  affect only the respective service, with no PALM/network/machine restarts.
  Setup as a checked package, activation outside the repository only after
  approval of specific paths.
  [Network operation](docs/web/en/netzbetrieb.md#services-and-availability-watchdog).
- One compute machine with web server (`web/starten.sh`); browser on the local
  network with an access key ([docs/web/en/netzbetrieb.md](docs/web/en/netzbetrieb.md)).
- Presentation, teaching selection and web permissions are separate. JSON
  profiles (`KC_PROFILE`) are maintained through a separately password-protected
  admin page and enforced at the API; every profile undergoes the same check,
  only the admin works without a profile. Running jobs and CLI tools remain
  independent. [Teaching profiles](docs/web/en/unterrichtsprofile.md).
- Access: every request needs an account with login and password (access model 2)
  or admin login; the web server listens only on `127.0.0.1`, externally through
  the HTTPS tunnel. Accounts, project ownership, areas, sharing and private
  registers are in the access file `KC_BENUTZER` (`version: 2`); without a valid
  file the web service will not start, and at runtime it blocks everyone except
  the admin. Unauthenticated mode, LAN key (step A) and access model 1 with tokens,
  self-registration and individual sharing (step C) were removed on 13.12.2026.
  Admin “Last seen” overview and persistent visit history from the existing
  profile query, without a new browser timer; separate `benutzer_history.json`
  beside the access file. [Accounts](docs/web/en/zugaenge.md).
- Scenarios receive creator, type and tags beforehand. New work is private;
  per-account sharing separates reading and editing; other people's originals
  are protected by default, joint editing can be explicitly enabled by the admin.
  Private `szenarioeigentum` and `laufordnung` registers in `KC_BENUTZER`, no
  personal identifiers in model geometry. Before changes, byte-exact scenario
  versions under `varianten/.verlauf/`, restored as a new copy. Finished cases
  are immutable; result sharing concerns finished or existing partial outputs,
  not current scenarios. Legacy data without registers remain readable within
  permitted projects. Archiving changes organisation only. Editorial notices
  separately under `KC_DATEN/gemeinsam/neuigkeiten.json`, published by the admin,
  local read markers without server-side statistics.
  [Operating instructions](docs/web/en/betriebsanleitung.md).
- New individual starts and batch cases use the shared resource scheduler:
  parallel execution up to all physical cores (creu 27.12.2026), with a real
  RAM availability check and a reserve to keep free. No automatic memory-driven
  termination. Read-only overall view in the admin area. Existing scripts are
  not retroactively changed. Every command executed appears in the log and
  interface. [Operation and limits](docs/web/en/anleitung.md#resource-scheduler).
- Licence: code AGPL-3.0-or-later, documentation CC BY 4.0.

### Target architecture: separate web server, model core and user data (decision of 21.11.2026)

Three parts should be able to reside separately: the **web server** (interface,
scenarios, access rules), the **model core** (case construction, PALM-meteo,
palmrun, resource planning) and the **user database** (`KC_BENUTZER`: accounts,
ownership, run organisation). Shared network storage (`KC_DATEN`, `KC_JOBS`,
`KC_BATCHES`) remains the pragmatic approach for now and connects the parts.

- **Single machine (`KC_ROLLE=gesamt`):** the web server processes the local
  queue. It checks resources, process session and progress on the same machine.
  [Run management](docs/laufverwaltung.en.md)
- **Separate operation (`KC_ROLLE=web` and `rechner`):** the web server places
  signed case-building and individual-start requests in shared storage. The
  compute node checks resources, builds and computes locally, and writes status
  and progress for the web server. Batches and cancellation remain open in
  separate operation.
- **Later (around V3):** the user component also local to the user.
- Detailed concept with request and status files, roles and sequence:
  [Distributed operation](docs/verteilter-betrieb.en.md).

## Earlier publication practice (04.12.2026)

The first public version 0.1.0 was assembled as a publication copy. Since
29.12.2026, the cleaned public `main` has carried development.
[Publication decisions](DECISIONS.md#öffentliche-entwicklung-und-dokumentation-29122026)

## Archive status and operator notices

The archive status of sites and projects is stored per entry in
`KC_DATEN/gemeinsam/projektarchiv.json`. Archiving changes the selection,
not site packages, scenarios or results. Authorised direct access remains
possible. [Usage](docs/web/en/zugaenge.md#archiving-sites-and-projects)

Operator notices are provided by language through `KC_DATENSCHUTZ`; the
versions delivered determine acknowledgement during login.
[Configuration](docs/web/en/netzbetrieb.md#provider-details-for-your-installation)
