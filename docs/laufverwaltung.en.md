# Run management: queue, worker, state

<!-- source-sha256: 1ddf29ea9c92c03daec8787fe1ebd1722384d8762a474e4661269d007aba79a2 -->

English version of the [German page](laufverwaltung.md) dated 6 December 2026. How a simulation run gets from the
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
missing: `cli.env.missing`). Values already set in the shell take precedence.

```mermaid
flowchart LR
  U["umgebung.sh<br/>KC_DATEN, KC_JOBS, KC_BATCHES …"]
  U -->|"source in web/starten.sh"| S["Web server :8008<br/>with worker (KC_ABARBEITER=1)"]
  U -->|"umgebung_laden()"| K["Command line<br/>klimacheck_web.warteschlange / .batch"]
  U -.->|"missing"| V["Defaults ~/klimacheck_daten<br/>(different data folder!)"]
```

## How a run proceeds

```mermaid
flowchart TD
  O["Interface: start or create batch"] --> E["einreihen()"]
  C["Command line: einreihen &lt;case&gt;"] --> E
  E --> Q[("KC_DATEN/warteschlange/<br/>&lt;no&gt;_&lt;case&gt;.json")]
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

Several runs compute at the same time when cores and RAM suffice for all of them. On hal2 (core budget 22) two runs
with `-X 8` fit if there is enough RAM; on hal there is room for one. The PALM processes of a run count towards that
run through its session, even when mpirun puts them into separate process groups. The limits per computer come from
`KC_RECHNER_KERNE`, `KC_LAUF_RAM_GIB` and `KC_RAM_RESERVE_GIB`.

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
  T0["Part 0<br/>palmrun -a 'd3# restart svfout'"] --> W{"60 min wall time<br/>or save"}
  W -->|"DO_STOP_NOW in the working folder"| S[("RESTART/&lt;case&gt;_d3d.NNN<br/>only the latest is kept")]
  S --> T1["Part n<br/>palmrun -a 'd3r restart svfin'<br/>INPUT/&lt;case&gt;_p3dr"]
  T1 --> W
  T0 --> E["end_time reached"]
  T1 --> E
  E --> D["Delete restart data and view factors, FERTIG"]
```

- Every LES part writes restart data (`restart`) and, on the initial run, sky view factors (`svfout`; if
  `SVF/<case>_svf*` already exist, part 0 reuses `svfin`). Because PALM 25.10.1 does not save running RTM averaging
  sums in restart files, save points always lie on spin-up and output-slot boundaries (`average_count_3d == 0`,
  refinement of 8 December 2026): part 0 keeps `INPUT/<case>_p3d` unchanged and saves right after spin-up
  (`DO_STOP_NOW` during spin-up, without `CONTINUE_RUN`).
- Every continuation part reads the latest save point (`d3r`) and the view factors (`svfin`). `INPUT/<case>_p3dr`
  sets `initializing_actions = 'read_restart_data'` and advances `end_time` to the next target multiple of the
  output interval (`dt_data_output_av`, grouping multiple slots up to `KC_SICHERUNG_MIN` minutes of wall time on
  fast domains, default 60); there is no second spin-up (`parin.f90`). `sichern` likewise finishes the current
  output slot first.
- Measured with the [restart test](../validation/palm/restart_test.sh) of 6 December 2026 (HumF 144×224×72,
  4 processes): seamless continuation (output 60/120 s, then 180/240 s), same time step (635 and 632 steps per
  2 min), initialisation 1 s instead of 6.5 s, palmrun about 5 s. One save point is 225 MiB; for MOF
  (320×328×128) roughly 1.3 GiB. One save point per hour therefore costs less than 1 % of computing time.
- Only the latest save point is kept; the older one is deleted only after the new one has been written completely.
  When the run ends, restart data and view factors are deleted. After a cancel, a crash or `sichern`, the last save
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
  along the time axis (`ergebnisse.Dataset`, `netCDF4.MFDataset`). The preview of a running run shows only the
  current part.
- Runs on the compute node (split operation) are also computed in parts; saving and continuing are not yet
  available there.

## Messages and log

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
| Last save point of a run | `ls -l $KC_JOBS/<case>/RESTART/`, field `sicherung` in `status.json` |
| Process the queue without the web server | `$PY -m klimacheck_web.warteschlange abarbeiten` |
| Create a batch (this queues it) | `$PY -m klimacheck_web.batch anlegen batch.json` |
| Queue an older batch that was never started | `$PY -m klimacheck_web.batch starten <name>` |
