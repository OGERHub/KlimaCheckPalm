<!-- source-sha256: 7e7c14a155d1c45235f4692f31eba44332bc6cb5f39806b2629647e1b4af25eb -->
# Installation logic and terminal administration

English counterpart of [installationsanalyse.md](installationsanalyse.md).

Base version: 10.12.2026; extended with guided network setup on 11.12.2026
and parameter questions on 31.12.2026. The code review at the time was based
on `50ebab7` and changes on working branch `feat/installationsassistent`.
The comparison of statements against current code was continued on
31.12.2026 based on `33ebfdd`; the dated test results below remain historical
evidence. This report describes the repository state. It is not evidence of
an installation performed on the production machine. Scope and boundaries
are in [DECISIONS](../DECISIONS.md).

## Entry point and use

Start in the selected KlimaCheck checkout as the ordinary service user:

```bash
bash install/installieren.sh
```

Without arguments at a terminal, the text-based graphical interface opens.
Explicit invocation, custom configuration and line-based view:

```bash
bash install/installieren.sh --assistent --umgebung /absoluter/pfad/umgebung.sh
bash install/installieren.sh --assistent --text --umgebung /absoluter/pfad/umgebung.sh
```

The assistant requires Python 3 with its standard library and Bash. The
graphical terminal view uses `curses`; `--text` uses numbered menus. Arrow
keys and Enter open menu items; `q` or Escape goes back. Long plans can be
read with arrow keys and Page Up/Down.

1. **Configure role and paths:** first choose the correct environment file,
   then check role, data storage, PALM paths, web address, port and worker.
   The existing file supplies values; `--setzen NAME=WERT` overrides them.
   Other inherited `KC_` path values are not silently adopted as selections.
   Form changes are initially held only in memory.
2. **Show existing files and system packages:** reports existing paths and
   reads Debian package status. Presence is not a functional check.
3. **View installation plan only:** shows all effective public settings,
   steps, exact commands, effects and the plan's SHA-256. Preview writes
   neither configuration nor journal.
4. **Execute checked installation plan:** after preview, explicitly enter
   `AUSFUEHREN`; in English, `APPLY`. Without this input, nothing is installed.
   Missing operating-system packages stop the workflow.
5. **Check and resume interrupted workflow:** loads the saved selection,
   shows it again and requires the same explicit confirmation. Changed
   installation sources or settings block resumption of this plan. Start a
   new workflow for the changed selection.

Before the offered smoke test, the configuration actually used by the existing
smoke-test script is checked against the selected job paths. With a derived
parallel environment using different job paths, this pre-check may reject the
smoke test; use a separate full test installation then. The assistant does not
rewrite a main configuration for this purpose.

Individual components, checks and tools also show their plan before execution.
Opening does not start a full installation. Pressing `q` during an installation
step schedules a stop after that step. The current compiler, package or check
process runs to completion.

## Roles and shared workflow

`install/ablauf.py` contains the step sequence for both interfaces:

| Role | Steps before the final check |
| --- | --- |
| `gesamt` | System-package check → PALM → parallel NetCDF/PALM → PALM-meteo → KlimaCheck and environment → set up missing admin password |
| `web` | Path/role pre-check → system-package check → palm_csd → KlimaCheck and environment → set up missing admin password |
| `rechner` | Path/role pre-check → system-package check → PALM → parallel NetCDF/PALM → PALM-meteo → KlimaCheck and environment |

All roles finish with `install/pruefen.sh --installation`. Optionally followed
by service file, reloading the user service manager, enable/start and status
check. The default is **no service action**. `enable --now` starts a service
that is not yet active; it does not restart an already running service. A
restart is a separate action that must be selected explicitly.

The classic invocation with `--rolle`, `--archiv`, `--dienst` and the previous
question-and-answer dialogue with `--interaktiv` remain available. The step
plan is passed to Bash with NUL separators; arguments execute as an array.
There is no `eval` for plan text. Classic package-installation options remain
in the existing script but are inaccessible through the assistant.

## Component inventory

| File | Task and effect |
| --- | --- |
| `install/installieren.sh` | Entry point; terminal assistant without arguments, otherwise classic interface and shared step plan |
| `install/lib.sh` | Shared path defaults, roles, package list, loading the selected shell configuration and installation log |
| `install/01_systempakete.sh` | Debian package status per role; assistant calls check mode only |
| `install/02_palm.sh` | Use existing PALM installation or check/extract fixed archive; build serial PALM or supply only palm_csd |
| `install/02b_palm_parallel.sh` | NetCDF-Fortran against parallel NetCDF-C, MPI write probe, parallel PALM configuration and binary |
| `install/03_palm_meteo.sh` | Adopt PALM-meteo, check/apply both repository patches and set up separate Python environment |
| `scripts/venv_anlegen.sh` | KlimaCheck Python environment with web and site-tool requirements; uses package installation and can update packages |
| `install/04_klimacheck.sh` | Invoke Python environment, create missing storage directories, write local environment |
| `install/konfiguration.py` | Path, role and key checks, write environment, adjust PALM paths, prepare user service and check its association |
| `install/pruefen.sh` | Check installed components; without an extra option, for `gesamt` also projects, data manifest and tests |
| `install/rauchtest.sh`, `install/beispiel.py` | Example project and real PALM run with result report; explicitly separate actions |
| `install/knoten_starten.sh`, `web/starten.sh` | Load environment and start selected node/web server; operation and background worker |
| `install/umgebung_ableiten.sh` | Further environment, own jobs/batches and derived PALM configuration; projects, scenarios and login data remain shared |
| `install/daten_packen.sh` | Archive projects, shared collection, legacy storage and data git; not a complete operational backup |
| `install/daten_umziehen.sh` | Move data root and rewrite environment; separate manual intervention, not executed in the assistant |
| `scripts/geheimnisse.py` | Optionally set KlimaCheck admin password or renew session key; only after separate confirmation |
| `install/watchdog_einrichten.py` | Assistant allows only preparation of a package in a new directory |
| `scripts/dienste.sh` | Existing combined administration of web, tunnel and watchdogs with system actions; not called by assistant |
| `install/systemd/*.in` | Templates for user and system services; assistant writes only the selected user unit or an unactivated watchdog package |
| `install/assistent.py`, `install/assistent_ui.py` | Selection, preview, fingerprint, inventory display, journal, lock and terminal interaction |

This assistant does not redefine the PALM source version, archive checksum,
NetCDF version or PALM-meteo patches. Existing component scripts remain
authoritative; their provenance and licences are in
[installation](../install/README.en.md#provenance-and-licence).

## Paths and configuration

`KC_UMGEBUNG` is local configuration, `KC_REPO` the current checkout.
`KC_DATEN` contains the scientific/project data collection. Without their own
defaults, `KC_PAKETE`, `KC_SZENARIEN`, `KC_BATCHES` and `KC_PROTOKOLL` are derived
from it. Before a full installation plan, the assistant asks for essential
values through a guided sequence; the same dialogue is available under
configuration. The data directory is freely selectable, with the existing
default `~/klimacheck_daten`. The classic dialogue now also covers `gesamt`,
including data/job path, process count, port and worker. The
[installation guide](../install/README.en.md) contains German and English
descriptions of these questions. Changing the data root discards such derived
old file defaults; explicitly entered paths remain visible. This changes path
assignments and moves no data.

For `gesamt`, `KC_JOBS` defaults to the PALM working directory; for separate
nodes, to `KC_DATEN/JOBS`. Both separate nodes need identical resolved shared
paths. The operator provides the data share and file permissions using the
guided storage dialogue. Before setup, compute nodes need the local copy of
the node key generated on the web node. The assistant does not copy keys
between machines.

Preview reads known public assignments with a parser. Shell expressions are
not executed. Public values that cannot be evaluated must be supplied
explicitly. Secret values appear in neither plan nor journal. Only after
execution confirmation do the existing component scripts load the selected
configuration as a shell script. Therefore select only personally checked,
trusted environment files.

Changing role in the same existing file is rejected. For a separate installation
test, use new data, PALM, Python and configuration paths. A **parallel
configuration**, by contrast, is not an isolated test: it shares project data
and separates only jobs and batches. The worker is disabled there; choose a
separate port before a manual web start. The assistant rejects existing
instance directories and derived PALM configuration names.

## Journal, resumption and backup

The journal is under `installation/` beside the selected environment file.
Its filename contains that file's name and a path hash. It contains public
selection values, source checksums, step states, UTC timestamps, return values
and log paths. Journal, output log and configuration backup are readable only
by the executing user. An existing environment file is backed up before a
writing step. Like the original, this backup contains credentials and does
not belong in the repository. Even a plan containing only reading steps
creates a journal and output log when executed.

A file lock prevents concurrent workflows for the same configuration. The
executed child process retains the lock even if the assistant ends unexpectedly.
The lock is not global maintenance coordination: different configurations can
use shared PALM installations or data; perform such maintenance steps sequentially.

On resumption, read checks run again. Completed installation components are
skipped only if file metadata of their associated artefacts is unchanged;
from the first writing step needed again, subsequent steps are rerun. This
is technical resumption, not scientific validation or a complete integrity
check of all installed packages. The final check remains mandatory.

An aborted step may already have written files. The assistant performs no
automatic rollback. Archives and other new destinations are not overwritten;
for an incomplete destination, choose a new path or inspect the old collection manually.

## Services and adopting a code update

User units are named `klimacheck-web.service` for `gesamt`/`web` and
`klimacheck-rechenknoten.service` for `rechner`. They are not automatically
multiply named instance services. Before an individual service action, the
file is compared with the template for the selected environment and this
repository. If it differs, no start, stop or restart occurs. Already installed
systemd drop-ins and global settings are also separate operator configuration;
the file check does not replace checking those.

**Prepare** writes the file and starts no service. Unrelated or differing
units are rejected. Units managed by this installer may be updated when
preparation is explicitly selected for the same environment file. Taking over
a service name from another environment is rejected even for managed files.
Templates use `KillMode=process` so service restarts do not also signal PALM
children. This does not guarantee conflict-free restarting during active
request processing.

A merge updates files, not the running Python process. After a checked merge
in the target checkout:

1. Select the environment file belonging to the running instance.
2. Run **Update Python packages** for changed requirements and **Set up
   PALM-meteo** for new PALM-meteo patches.
3. Run **Check installed components**.
4. Check the associated service file or explicitly prepare it, then select
   **Explicitly restart user service**. Account for running requests before maintenance.
5. Reload the browser and check the changed function.

The assistant performs no `git pull`, merge, checkout or reset. NFS/storage
setup and optional SSH trust have been guided and checked through separate
dialogues since the 11.12. extension. System administration manually performs
system-package work, actual mounts, SSH-server setup, user service-manager
setup and watchdog activation. [Network setup](installations-netz.en.md)

## Inconsistencies identified and corrected

| Finding | Change |
| --- | --- |
| Fresh single-machine installation was treated as an existing checked data collection: manifest and all tests were part of installation completion. | `--installation` checks components and basic directories; data manifest, project check and full tests remain available without this option. |
| Rewriting the environment regenerated PALM invocation options and lost derived configuration names. | Explicitly set or loaded `KC_PALMRUN_OPTIONEN` remain. If the core count is deliberately changed, also check visible options. |
| Explicit worker and MPI build parameters could be overridden when loading the file. | These public parameters are now in `lib.sh`'s precedence list; the worker is saved in the web environment. |
| System-package list and installation sequence otherwise needed duplication for a second entry point. | Shared package function and shared step plan. |
| Classic installer offered service preparation only for separate nodes. | Existing single-machine web template is also accessible through explicit service preparation. |
| A service name alone does not identify a main or test environment. | Additional service-file check before individual service actions. |
| Descriptions of parallel derivation did not always agree on separate jobs. | Documentation corrected: projects/scenarios shared, jobs/batches separate, worker off. |

The manual move script checks the older queue and batch PIDs, but not all
current `.auftraege` or freely configured batch storage. It is therefore
**not an automatic administration action**. Data archives are snapshots
without a consistency lock against running model changes; stop writing in
an orderly manner beforehand for consistent backups. A new parallel
configuration adopts login data; explicitly separate them afterwards if
needed. None of these findings means production data were changed here.

## Reproducible checks and limits

Component tests use temporary paths and substitute programs for apt, PALM,
package installation and service management. No real services are changed
and no existing models modified:

```bash
PYTHONPATH=web:core .venv/bin/python -m unittest install.tests.test_assistent install.tests.test_installer install.tests.test_umgebung_ableiten
PYTHONPATH=web:core .venv/bin/python -m unittest web.tests.test_sprachmodul web.tests.test_werkzeuge
```

Non-interactive preview and repetition use the same plan control:

```bash
python3 install/assistent.py --umgebung /absoluter/pfad/umgebung.sh --plan --json > /tmp/klimacheck-installationsplan.json
python3 install/assistent.py --aus-plan /tmp/klimacheck-installationsplan.json --plan
```

Only after checking may the operator start the same plan with `--ausfuehren`
and `--bestaetigen PLAN_SHA256`; additionally `--fortsetzen` for resumption.
Commands from an imported JSON file are not executed, but rebuilt from role,
action and current repository. The fingerprint binds public settings and
installation sources, not credentials or the complete external data/package collection.

Check status 10.12.2026, base commit `50ebab7` with uncommitted changes: the
tests listed above passed together (75 tests), including an interface in a
pseudoterminal. Shell syntax and `git diff --check` also passed. Literature
comparison, local documentation links and building both help-language
versions were checked.

### Statement comparison on 31.12.2026

Guide and analysis are compared against code based on `33ebfdd` plus working
tree: entry point, role sequence, path defaults, components, compiler,
resumption, archive, move and service adoption. The dated test results above
remain historical statements; they are not a new system acceptance. German
and English sections of the guide have been aligned in content.

PALM compiler options exactly match the two `default` lists of the original
PALM 25.10.1 test-build template without `-Werror`. An existing configuration
retains its compiler options; the compute node can adjust its storage paths.
Both PALM-meteo patches are checked even for an existing installation. A
skipped build demonstrates existing artefact checks, not a complete substantive
rebuild check.

Three new tests in `install/tests/test_installer.py` actually archive and move
temporary files. They check archive scope, unchanged test bytes, newly derived
storage paths, the retained old job path and aborting when the older queue is
occupied. The subsequent setup step is a substitute program. This is not a
migration of production data or a check of all current requests.

The current selection passed with 177 tests: assistant, installer, derivation,
legacy lines, access file, fresh installation, network dialogue, compiler
options, system list, CPU levels, language module, help build and tool list.
The five fresh-installation checks include the actual isolated user workflow
with real endpoints and threads; the startup-script test still uses a substitute
server. `test_betriebsstand` is not part of this selection because its temporary
git write commands are reserved for project management.

A real fresh installation, distribution across two machines and a PALM smoke
test are separate acceptance procedures according to the
[installation instructions](../install/README.en.md). They were not performed
as part of this comparison. Delivery in the running service and browser
acceptance were not checked here either.
