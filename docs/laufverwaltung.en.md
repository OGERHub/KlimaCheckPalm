# Run management: queue, worker, state

<!-- source-sha256: 8be624b362933c2798c5a64930d0f3af6239b1ae5ea2e5608f53ddee104533d6 -->

English version of the [German page](laufverwaltung.md). How a simulation run gets from the
click to the result, where paths and limits come from, and where to look. Code:
[queue](../web/klimacheck_web/warteschlange.py), [batch](../web/klimacheck_web/batch.py),
[admission](../core/klimacheck_core/ressourcen.py).

The queue described here is for single-machine operation (`KC_ROLLE=gesamt`). In a split setup the compute
node processes case builds and individual runs from request files. [Split operation](verteilter-betrieb.md)

## Where the paths come from

All parts read the same environment file `~/.config/klimacheck/umgebung.sh` (or `KC_UMGEBUNG`). It sets
`KC_DATEN`, `KC_JOBS`, `KC_BATCHES` and further paths. Without it, defaults under `~/klimacheck_daten` apply, which
is a different data folder from the one used in operation. The command line reads the file itself and reports on
stderr, at every call, the source, the names it set and the queue folder (`cli.env.loaded`; if the file is
missing: `cli.env.missing`). The command line keeps values already in its
environment. `web/starten.sh` sources the file as a shell script. The queue lives
in the `warteschlange` directory next to `KC_BATCHES`, under `KC_DATEN` by default.

```mermaid
flowchart LR
  U["umgebung.sh<br/>KC_DATEN, KC_JOBS, KC_BATCHES …"]
  U -->|"source in web/starten.sh"| S["Web server :8008<br/>with worker (KC_ABARBEITER=1)"]
  U -->|"umgebung_laden()"| K["Command line<br/>klimacheck_web.warteschlange / .batch"]
  U -.->|"missing"| V["Defaults ~/klimacheck_daten<br/>(different data folder!)"]
```

## How a run proceeds

Each run has its own job directory `KC_JOBS/<fall>/`. New runs are named `<kürzel>_<szenario>_<kennung>` (creu
29.12.2026, `speicher._kennung_vergeben`; layout in [storage](ablage.md), German). Older runs keep their names. The run's
parameters are in `<fall>_kennung.txt` and at the start of `fall_bauen.log` and `lauf.log`; `palmrun.log` names the ID
for every part.

```mermaid
flowchart TD
  O["Interface: start; command line: create batch"] --> E["einreihen()"]
  C["Command line: einreihen &lt;case&gt;"] --> E
  E --> Q[("warteschlange next to KC_BATCHES<br/>&lt;no&gt;_&lt;case&gt;.json")]
  Q --> A["Worker every 5 s:<br/>first entry first"]
  A --> Z{"Admission<br/>physical cores, actually available RAM"}
  Z -->|"not sufficient"| H["Reason in status.json<br/>later entries wait as well"]
  H --> A
  Z -->|"sufficient"| L["Run process (own process group)"]
  L --> B["Build case (if needed)"] --> P["pmeteo (LES only)"] --> R["palmrun<br/>LES in parts with save points"] --> ZS["Cropping and compression<br/>only after success (zuschnitt.py)"] --> G["Store results"]
  L --> ST[("&lt;job&gt;/status.json")]
  L --> PR[("warteschlange/protokoll.jsonl")]
  G --> F[("FERTIG, GESICHERT or ABGEBROCHEN<br/>for result readers")]
```

**Core rule** (creu 27.12.2026, replaces the rule of 18.11.; `ressourcen.zulassung`): one run and also several runs
together may use all physical cores. Physical cores are the real compute cores without hyperthreads. If the sum does
not fit, a further run waits (`msg.run.wait_cores`) until cores are free. A run is rejected only if it asks for more cores than the machine has
(`msg.run.cores_exceed_budget`). A set `KC_RECHNER_KERNE` is a fixed upper limit for both. The RAM rules stay as
they are.

**Core count by domain size** (creu 28.12.2026; `laufzeit.kerne_fuer_gebiet`): the case build writes the field
`palm_prozesse` into `<fall>_fall.json`. It is the largest power of two up to the number at `-X` for which every
process keeps at least `PUNKTE_JE_PROZESS` = 4000 grid points (nx · ny), at least 1. The value is a starting value
from recalculating the decomposition, not from the literature; a measurement follows. The start replaces only the
number at `-X` (`batch.prozesse_fuer_fall`, never larger); queue, batch and compute node reserve this number. Cases
without the field run as before, also when resuming. Reason: with too small subdomains PALM aborts while writing the
view factors ([Known platform issues](palm/palm-source-corrections.md#known-platform-issues)). The grid preview in
the case form shows the domain and the core count.

**Pressure solver** (creu 28.12.2026; `fallrezept.druckloeser_waehlen`): new LES recipes carry `druckloeser` =
`nach_prozessen`. The case build writes `psolver = 'poisfft_sm'` into the namelist when `palm_prozesse` is at least 8,
otherwise `'poisfft'`; without a known process count `'poisfft'`. Solver, rule and process count are recorded in
`<fall>_fall.json` under `druckloeser`. `npex` and `npey` stay unset; PALM chooses the decomposition itself. Surface,
RANS, old recipes, built cases and resumed runs stay as they are. A copy of an old LES recipe explicitly gets
`poisfft` (`fallrezept.druckloeser_kopie`). In PALM expert mode (`palm_bearbeiten`, Research level) the solver can be
chosen (creu 29.12.2026): automatic, `poisfft` or `poisfft_sm`; without expert mode the server rejects any value other
than the default or the template's solver (`profile.druckloeser_recht`). An explicit `poisfft_sm` is refused by the
form (core count of the grid preview) and the build below 4 processes or without a known process count
(`fallrezept.druckloeser_prozesse_pruefen`, `msg.case_recipe.pressure_solver_too_few_processes`). If a case with
`poisfft_sm` starts with fewer processes than the build
assumed (`batch.prozesse_fuer_fall`), the solver stays: with 4 processes PALM runs, below 4 it aborts (PAC0231), and
also when the processes per node are not a multiple of 4 (PAC0306).

Several runs compute at the same time when cores and RAM suffice for all of them. On hal2 (core budget 24) two runs
with `-X 8` (with fewer processes for a small domain, see above) fit if there is enough RAM; on hal there is room for one. The PALM processes of a run count towards that
run through its session, even when mpirun puts them into separate process groups. The limits per computer come from
`KC_RECHNER_KERNE`, `KC_LAUF_RAM_GIB` and `KC_RAM_RESERVE_GIB`.

Under **Admin → Simulations**, waiting queue items can be paused, resumed,
moved to the front or end, or removed. Pausing keeps the item's position and
the worker skips it. Removing the request leaves the case and its inputs
available.

An administrator can override CPU and RAM checks for a built or queued
case on the next worker pass. These requests are logged and considered
before the ordinary queue. Once the run starts, it still counts towards
the admission of subsequent cases. Pausing withdraws a pending override.

## States in status.json

```mermaid
stateDiagram-v2
  [*] --> queued: queue
  queued --> building: admitted
  queued --> cancelled: remove
  building --> running: built
  building --> failed: case build failed
  running --> done: palmrun finished
  running --> failed: PALM or pmeteo aborted
  building --> cancelled: cancel
  running --> cancelled: cancel
  running --> running: pause / resume
  running --> saved: save
  saved --> queued: continue
  failed --> queued: continue (with save point)
  cancelled --> queued: continue (with save point)
```

Paused (6 December 2026): `anhalten` sends `SIGSTOP` to all processes of the run's session (run process, palmrun,
mpirun, PALM ranks), `fortsetzen` sends `SIGCONT`. The state stays `running` with `angehalten` (time) and
`pausen_s` (sum of pauses). Cores and memory stay reserved. PALM's wall-clock limit (`check_for_restart.f90`,
`local_tremain.f90`) counts the pause, but for interactive runs it is 10,000,000 s (palmrun: `cputime`);
`abbrechen` also ends paused runs.

The interface shows `queued` as “Waiting in the queue”, `building` as “Preparing”, `running` as “Running”, `done`
as “Complete”, `saved` as “Saved”, and `failed` and `cancelled` as “Aborted”.

## Save points: LES in parts

Decision of 6 December 2026: losing a run after days of computing must not happen. LES runs are therefore computed
in parts by [palmteile](../web/klimacheck_web/palmteile.py). Surface and RANS runs remain a single part.

```mermaid
flowchart LR
  T0["Part 0<br/>palmrun -a 'd3# restart'"] --> W{"60 min wall time<br/>or save"}
  W -->|"DO_STOP_NOW in the working folder"| S[("RESTART/&lt;case&gt;_d3d.NNN<br/>only the latest is kept")]
  S --> T1["Part n<br/>palmrun -a 'd3r restart'<br/>INPUT/&lt;case&gt;_p3dr"]
  T1 --> W
  T0 --> E["end_time reached"]
  T1 --> E
  E --> D["Delete restart data and old view factor files, FERTIG"]
```

- Every LES part writes restart data (`restart`). Every part computes the view factors itself; no part gets
  `svfout` or `svfin`, even if old files lie under `SVF/` (creu 28.12.2026, `palmteile.aktivierung`). Reason:
  `radiation_presimulate_solar_pos` counts the sun positions up to `end_time`. Part 0 has the full `end_time`, the
  continuation parts a shortened one (`_p3dr`); the number differs depending on the day, and reading the view factor
  file then aborts with `RAD0058` (`ndsidir`) (`kc_palm_liebig_ist_ist_v0_2_0_5`, part 1; recalculated for Marburg,
  21 h run, May to September: 126 of 153 days affected). Because PALM 25.10.1 does not save running RTM averaging
  sums in restart files, save points always lie on spin-up and output-slot boundaries (`average_count_3d == 0`,
  refinement of 8 December 2026): part 0 keeps `INPUT/<case>_p3d` unchanged and saves right after spin-up
  (`DO_STOP_NOW` during spin-up, without `CONTINUE_RUN`).
- Every continuation part reads the latest save point (`d3r`). `INPUT/<case>_p3dr`
  sets `initializing_actions = 'read_restart_data'` and advances `end_time` to the next target multiple of the
  output interval (`dt_data_output_av`, grouping multiple slots up to `KC_SICHERUNG_MIN` minutes of wall time on
  fast domains, default 60); there is no second spin-up (`parin.f90`). `sichern` likewise finishes the current
  output slot first.
- The original run end time in `_p3d` is the upper limit for every generated continuation namelist
  (correction of 11 December 2026). The rounding increment of at most 1 ms is retained for intermediate
  save points, but must not exceed the regular end time, either in the calculation or when formatting
  `end_time`. At the regular end, the original numerical value is kept unchanged. For example, 18:00
  remains the end time; the dynamic weather forcing need not be extended artificially. The Liebig run
  `kc_liebig_ist_v0_2_0_3` previously failed before its last section with PALM `MSN0005` because `_p3dr`
  requested 32400.001 s while `_p3d` and the dynamic driver ended at 32400 s. This is a technical error
  in time control, not an empirical model discrepancy.
- Measured with the [restart test](../validation/palm/restart_test.sh) of 6 December 2026 (HumF 144×224×72,
  4 processes): seamless continuation (output 60/120 s, then 180/240 s), same time step (635 and 632 steps per
  2 min), initialisation 1 s instead of 6.5 s, palmrun about 5 s. One save point is 225 MiB; for MOF
  (320×328×128) roughly 1.3 GiB. One save point per hour therefore costs less than 1 % of computing time.
  This short test uses a separate start path with `svfout`/`svfin` and extends the end time for
  continuation. It documents the restart mechanism at that time, not the current automatic multipart workflow.
- Only the latest save point is kept; the older one is deleted only after the new one has been written completely.
  When the run ends, restart data and old view factor files under `SVF/` are deleted. After a cancel, a crash or `sichern`, the last save
  point remains.
- `sichern` (interface: “Stop and save”) ends a running LES run after the next save point; unlike `anhalten`, cores
  and memory are released. `weiterrechnen` (“Continue from save point”) queues it again from the last save point,
  without pmeteo; this also works after a cancel or crash. `sichern` applies only to runs started through
  `palmteile` (`teile: true` in `status.json`). Older runs write no restart data; `DO_STOP_NOW` would end them
  without a save point.
- The estimate of the remaining time starts anew whenever `angehalten` or `pausen_s` changes, so that pauses do not
  enter the observed pace.
- PALM 25.10 restart data are tied to the number of processes (`restart_data_format = 'mpi_shared_memory'`); the
  continuation uses the case's frozen palmrun options.
- Every part writes its own output files (`<case>_3d.000.nc`, `.001.nc` …). After the run, `zuschnitt.py` drops
  unwritten time slots from parallel NetCDF-4 cycles and converts them to `NETCDF4_CLASSIC`; the readers join them
  along the time axis (`ergebnisse.Dataset`). The preview of a running run shows only the
  current part.
- The result reader joins classic, native `NETCDF4` and mixed output cycles, omitting unwritten
  time slots. The grid of the requested file is the reference for its core mask. Already cropped
  and full grids are matched through their stored coordinates; cropped-away cells remain without
  values. The reader does not interpolate or modify files. For the direct-sun fraction, cropped
  cycles retain their saved open-area reference; for unchanged cycles, it is read from their output.
- If post-processing fails, the run script logs the error, retains the affected raw files and still
  sets `FERTIG` after a successful PALM calculation (`batch.lauf_block`). Valid native or partially
  converted outputs remain jointly readable; the failed post-processing itself remains unresolved.
  The correction affects subsequent analysis, not the values computed by PALM.
- Runs on the compute node (split operation) are also computed in parts; saving and continuing are not yet
  available there.
- **Starting over when a save point exists** (creu 24.12.2026): when a start from the beginning is allowed,
  `palmteile._altlasten_bereinigen` removes the save point, output and `MONITORING`. It keeps `SVF/`.
  If a case has saved restart data (`palmteile.sicherungen`), `speicher.sicherung_pruefen` refuses every
  start from the beginning unless the call sets `sicherung_verwerfen` (`POST /api/lauf`, admin start `override`). The
  message names the saved model time from `status.json` (`msg.run.restart_discards_backup`, without a time
  `msg.run.restart_discards_backup_time_unknown`) and points to “Continue from save point”. This also applies to
  `batch starten` and, in split operation, already on the web node. The interface asks before “Restart” and names
  what is lost. `warteschlange einreihen <case>` checks the same (`--sicherung-verwerfen`). `palmteile` itself also
  aborts a restart when a save point exists and deletes nothing, except with `--sicherung-verwerfen`; the queue sets
  the switch only when discarding was confirmed (entry `sicherung_verwerfen`, 29.12.2026).

## Resuming after a system restart

New LES runs record the Linux boot ID in `status.json`. After a system restart,
the queue automatically schedules a previously active run with an acknowledged
save point for continuation. Restarting only the web server does not trigger
this mechanism; live run processes continue. Intentionally paused runs, runs
with a save-and-stop request, saved, cancelled and completed runs are not
automatically restarted. The existing entry's execution configuration and
resource management still apply.

After a successful PALM part, `.sicherung.json` is durably written to the job
directory before deleting the preceding save point. It records the restart
file name, size, model time and completed output and monitoring cycles.
Continuation uses this state; a later RUN_CONTROL entry from interrupted work
must not advance the saved time. Unacknowledged subsequent cycles are preserved
under `.unterbrochen/<identifier>/`, outside the regular reader paths.
Once PALM has finished, `.palm_fertig.json` bridges the interval until
post-processing completes; a power failure in this phase does not rerun PALM.

These durable records are written by the new run process. Restarting the web
server alone does not add them to computations already running older code.
Such runs can be saved normally and then continued with the new code. Old
save points remain available for manual continuation; automatic continuation
requires an acknowledged record.

The isolated [short test](../validation/palm/wiederanlauf_test.py) uses the
installed PALM `example_cbl`, retaining its grid and physical settings. Only
timing is shortened: a save point after 60 model seconds and completion after
120 model seconds. It uses one MPI process, private source/build copies and
data under `/tmp`, and port 8011. Between PALM parts the test forcibly terminates
only its own processes, changes the boot ID only in its test status, and
restarts its web instance. This simulates recovery, rather than demonstrating
an actual power failure.

```bash
"${KC_VENV:-$HOME/dev/klimacheck/.venv}/bin/python" validation/palm/wiederanlauf_test.py
```

Before starting PALM, a tiny C-MPI probe checks the window operation needed
for restart data. If the default selection fails, it tries `osc=pt2pt`.
Only a successful variant is applied to the private test environment;
results are recorded in `mpi_probe.json`. Production MPI settings are
unchanged. Continuation parts reuse the case-specific build (`-V`).
The first stop flag is set once through PALM's `IC:` command before model
startup, so even this very short reference case reaches an intermediate
stop. If it finishes without reaching the interruption phase, the test
reports an error immediately. Failures and cancellation are recorded in `test.json`.

`--vorbereiten` only prepares the isolated test files. See [STATE.md](../STATE.md)
for the current test status and remaining technical limitations.
The private copy includes the installed `.palm.iofiles`; its restart path
points to its own jobs. `--wiederholen <test-directory>` reuses an existing
test setup. The previous job and test report are preserved under
`fehlversuche/`, and the existing executable is reused. A live test job is
not replaced.

The real test passed on hal2 on 1 January 2027, using `004de50` plus working
changes: the actual checkpoint was at 80 model seconds. After forcibly terminating
the test processes and simulating a new boot ID, automatic continuation reached
120 seconds with `done` and `FERTIG`. Report:
`/tmp/kc-wiederanlauf-3cqqyfyr/test.json`. The 60-second threshold is a target;
the actual checkpoint time depends on the time steps. A physical power failure
and deployment on Ada remain untested.

## PALM source correction for each LES

Finding of 24 December 2026 (project lead): PALM 25.10.1 aborted the LES `kc_palm_liebig_ist_ist_v0_2_0_1` at the start
of part 7 (model time 3:00) with SIGFPE in `synthetic_turbulence_generator_mod.f90` line 2383, third loop of
`calc_coeff_matrix`. The square root there sits in the branch `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 vectorises the loop
with `-O3` and computes the root before the test; with a negative `a33`, `-ffpe-trap=invalid` fires although the result
would be discarded. `a33` becomes negative for certain wind directions in the model grid. Details:
[method, section 8](palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge); PALM location PALM 25.10.1, commit
`d0c15822` ([PALM source and documentation](literatur/literatur.md#palm_src_docs_25_10)).

Second finding of 25 December 2026 (project lead): `nesting_offl_bc` in `nesting_offl_mod.f90` does not set u and v at
the corner points outside the domain; the initial wind stays there. Result: artificial shear at the corners, growing
SGS TKE and a smaller time step ([method, section 8](palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge)). Since
then the correction covers two files; each one is added on its own if it is missing.

Third finding of 25 December 2026 (project lead): the turbulence generator at the inflow boundary
(`stg_generate_seed_yz` and `stg_generate_seed_xz` in `synthetic_turbulence_generator_mod.f90`) sums over a rectangle
of eddy size for every boundary point. During the day the eddies are large: in test run R1 (14:00) the generator took
0.80 s per time step, at midnight 0.03 s. The filter is separable per height. The correction first sums over height,
then horizontally; this gives the same result except for rounding. It is in the same file as the a33 correction, and
both work together. A case whose `USER_CODE` already has the file keeps it unchanged, also when it continues. If the
record in `fall.json` is missing, `palm_quelltext.nachtragen` checks the content (review C7, 25 Dec 2026): if the file
contains all corrections, the record is added (`zustand` “vorhanden”); if one is missing, the start reports
`msg.palm_source.user_code_mismatch` and nothing is overwritten. Older LES without the boundary corrections thus do
not continue silently; create them again. All corrections in English with a patch:
[PALM source corrections](palm/palm-source-corrections.md).

Correction: `core/klimacheck_core/palm_quelltext.py` reads the file from `MAKE_DEPOSITORY_<conf>` of the palmrun
configuration (`-c` in the palmrun options, in the PALM work folder `KC_PALM_ARBEIT`), inserts exactly one line
`!GCC$ NOVECTOR` before `DO  k = nzb+1, nzt+1` with `a33(k) = r33(k) - a31(k)**2 - a32(k)**2` and writes the result to
`<job>/USER_CODE/`. For `nesting_offl_mod.f90` it inserts the block “!-- KlimaCheck: update the corner ghost points”
before “!-- Finally, set second time level.” in `nesting_offl_bc`. In `synthetic_turbulence_generator_mod.f90` it also
rearranges the four seed loops (mark “!--    KlimaCheck: the filter is separable”, one helper array `seed_z` per
routine); exactly four locations, otherwise message `msg.palm_source.location_count`. Since 30 December 2026,
`diagnostic_output_quantities_mod.f90` also includes corrected linear interpolation of 2-m humidity.
palmrun compiles the three case-specific files through `%user_source_path`.
The installed PALM stays unchanged.
`fall.json` `palm_quelltext` records for each correction file, reason, palmrun configuration and the SHA-256 of the source and of the
corrected file; the report shows this under “Model adjustments”. “All model inputs” includes `USER_CODE`.
When an existing LES is continued after the source copy is added, the
correction applies to the new outputs. Earlier files retain their stored fields.

| Path | When | Configuration |
|---|---|---|
| Web (single computer), batch, `projekt.py` | case build (`fall_bauen.py --rezept`) | start configuration of the recipe (`ausfuehrung`) |
| Split operation | case build on the compute node; before the start (`rechenknoten`) | configuration of the compute node (`--palm-arbeit`, `--palmrun-optionen`) |
| Command line `fall_bauen.py` | case build, only with `--palm-arbeit` and `--palmrun-optionen` | as given |
| Start and “Continue from save point” in the interface | before queueing, for built LES without the file | start configuration of the case |

A source or target file that is already corrected counts as done. If the location is missing or occurs more than once,
the source is missing or `%user_source_path` does not point to `<job>/USER_CODE`, the path stops with a message
(`msg.palm_source.*`). If the palmrun configuration is unknown at build time or its file is missing (no PALM at this
place, tests), the case is built and `fall.json` gives the reason in `palm_quelltext_offen`; the correction follows
before the start. `warteschlange einreihen` and `warteschlange weiterrechnen` on the command line also add missing
files before the start script (since 25 December 2026); with an existing save point `einreihen` requires
`--sicherung-verwerfen`. By hand: `PYTHONPATH=../core $PY -m klimacheck_core.palm_quelltext <job> --palm-arbeit <KC_PALM_ARBEIT> --optionen "<KC_PALMRUN_OPTIONEN>"`. RANS and surface runs stay unchanged. Reasons: [DECISIONS](../DECISIONS.md).

## Computing without a network

A run needs neither the internet nor a network connection. When `mpirun` starts, Open MPI 4.1 looks for a network
interface and does not accept the internal interface `lo` on its own; without a network the start fails (“No network
interfaces were found for out-of-band communications”). An LES starts PALM anew for each part and would be affected
at every part. The run script therefore sets `OMPI_MCA_oob_tcp_if_include=lo` before the PALM start if the value is
not set yet; a value already set stays (`core/klimacheck_core/laufzeit.py`, `MPI_OHNE_NETZ`;
`web/klimacheck_web/batch.py`, `lauf_block`). This applies to LES, RANS, surface runs, batches and continued runs.
Tested with Open MPI 4.1.6 (creu, 27 December 2026). Under Open MPI 5 (Debian 13) the PALM processes otherwise keep
their PMIx connection to `prterun` over the network card, and a run fails at its end if the network goes off
meanwhile; the run script therefore also sets `PMIX_MCA_ptl_tcp_if_include=lo` (`MPI_PMIX_OHNE_NETZ`,
creu 27.12.2026). A run started before
this change keeps its run script until it is continued. Suspending the computer pauses a run.

## Checking the PALM build

Besides the conservative build, PALM can be compiled in a faster build for the CPU
([Installation](../install/README.md#palm-compilation-by-cpu-level-english)). The build a run uses follows from
`-c <configuration>` in the palmrun options; its details are in `MAKE_DEPOSITORY_<configuration>.stufe.json`
(no file: conservative). Before every start `palm_stufe.vor_start` checks in the queue and on the compute node; start
and **Continue from save point** in the interface check before queueing:

- If this computer’s CPU cannot run the level, `msg.palm_level.cpu_unsupported` appears and the run does not start.
- A save point is only continued with the same level and options, otherwise `msg.palm_level.backup_other_build`.
  Older cases without this information count as conservative.
- On a start from the beginning, `fall.json` records the build in `palm_fassung`; the report names it as
  “PALM build”.

By hand: `PYTHONPATH=../core $PY -m klimacheck_core.palm_stufe pruefen <KC_PALM_ARBEIT> <configuration>`.

## Program state of web server and queue

Since 29.12.2026 (`web/klimacheck_web/programmstand.py`). When the worker takes the lock it writes
`warteschlange/abarbeiter.json` with PID, start ID, checkout, program state (checksum of the Python and JSON sources
in `core/klimacheck_core`, `web/klimacheck_web` without `static/`, `validation/palm/les_tag`; plus `git describe`) and
start time. Every 5 minutes it compares its state with the files and reports a change once in the log
(`log.queue.old_code`). The web server records its state at start; `GET /api/admin/programmstand` compares both with
the files. Admins see a hint in run management: "restart the web server", or for a separately started queue that holds
the lock, "stop the process (PID), then restart the web server". Nothing is stopped or restarted. Running runs are
separate processes and continue with their start state when the web server restarts; the new worker takes them over
via `status.json`.

## Messages and log

When a run process starts, it inherits the effective data root and the paths
for packages, scenarios, jobs, batches and logs. This also applies when
the worker starts with a configuration file through `--konfig`. Report and archive processes must not
fall back to another user-default directory when the paths are provided only in the configuration file.

Reasons are never stored as text in `status.json`, but as a message code with parameters: reasons for waiting in
`reasons`, reasons for aborting in `message` (codes `msg.run.*`, review sheet
[9](i18n/sprachmodul-2i-warteschlange.md)). Each line of the log `warteschlange/protokoll.jsonl` holds
`{zeit, fall, code, params}` with keys `log.queue.*`. The interface, the batch status and the command line insert
the text only when reading, through the language module, in German or English (`--sprache en`). Older batches keep
their `batch.log`; the batch status shows it before the new log.

## Inspecting and intervening

In `web/`, with `$PY = ~/dev/klimacheck/.venv/bin/python`. The queue commands accept `--sprache de|en`.

| Question | Command |
|---|---|
| What is waiting or running? | `$PY -m klimacheck_web.warteschlange liste` |
| What happened? | `$PY -m klimacheck_web.warteschlange protokoll [<case>] [-n 50]` |
| State of a run | `cat $KC_JOBS/<case>/status.json` |
| Remove, cancel or move up a case | `$PY -m klimacheck_web.warteschlange entfernen\|abbrechen\|vorn <case>` |
| Pause or resume a running case | `$PY -m klimacheck_web.warteschlange anhalten\|fortsetzen <case>` |
| End an LES run after a save point (frees cores) | `$PY -m klimacheck_web.warteschlange sichern <case>` |
| Continue from the last save point | `$PY -m klimacheck_web.warteschlange weiterrechnen <case>` |
| Add the PALM source correction to a built LES | `PYTHONPATH=../core $PY -m klimacheck_core.palm_quelltext $KC_JOBS/<case> --palm-arbeit $KC_PALM_ARBEIT --optionen "$KC_PALMRUN_OPTIONEN"` |
| Last save point of a run | `ls -l $KC_JOBS/<case>/RESTART/`, field `sicherung` in `status.json` |
| Process the queue without the web server | `$PY -m klimacheck_web.warteschlange abarbeiten` |
| Create a batch (this queues it) | `$PY -m klimacheck_web.batch anlegen batch.json` |
| Queue an older batch that was never started | `$PY -m klimacheck_web.batch starten <name>` |
