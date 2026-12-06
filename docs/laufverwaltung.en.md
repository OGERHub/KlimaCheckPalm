# Run management: queue, worker, state

<!-- source-sha256: cad6920be7c513f86d484cac318329038f4b3758028e34b2e631d97732c22d0c -->

English version of the [German page](laufverwaltung.md) dated 1 December 2026. How a simulation run gets from the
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
  L --> B["Build case (if needed)"] --> P["pmeteo (LES only)"] --> R["palmrun"] --> G["Store results"]
  L --> ST[("&lt;job&gt;/status.json")]
  L --> PR[("warteschlange/protokoll.jsonl")]
  G --> F[("FERTIG or ABGEBROCHEN<br/>for result readers")]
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
```

Paused (6 December 2026): `anhalten` sends `SIGSTOP` to all processes of the run's session (run process, palmrun,
mpirun, PALM ranks), `fortsetzen` sends `SIGCONT`. The state stays `running` with `angehalten` (time) and
`pausen_s` (sum of pauses). Cores and memory stay reserved. Without restart output, PALM does not enforce a
wall-clock limit (`check_for_restart.f90`, `local_tremain.f90`); `abbrechen` also ends paused runs.

The interface shows `queued` as “Waiting in the queue”, `building` as “Preparing”, `running` as “Running”, `done`
as “Complete”, and `failed` and `cancelled` as “Aborted”.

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
| Process the queue without the web server | `$PY -m klimacheck_web.warteschlange abarbeiten` |
| Create a batch (this queues it) | `$PY -m klimacheck_web.batch anlegen batch.json` |
| Queue an older batch that was never started | `$PY -m klimacheck_web.batch starten <name>` |
