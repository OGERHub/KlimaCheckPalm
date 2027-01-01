<!-- source-sha256: 9b3a2387a10d032ebfe06df32b319574f163b6fca9e66484618b557e2197f253 -->
# Distributed operation: web server, compute node, data storage

English counterpart of [verteilter-betrieb.md](verteilter-betrieb.md).

Concept, status 21.11.2026, for discussion with the project lead. Reason: the
main server has failed; operation should move to a small server, and web server
and model calculation should be able to run on separate machines. Target
architecture and reasons: [ARCHITECTURE](../ARCHITECTURE.en.md#target-architecture-separate-web-server-model-core-and-user-data-decision-of-21112026).
Since 01.12.2026, single-machine operation has used a local queue with
`status.json` and a worker in the web server. In separate operation, the
compute node handles case construction and individual starts from signed
request files in shared storage. [Local run management](laufverwaltung.en.md)

## 1. The units

The table documents the single-machine state at the time of the design. For
current setup and shared directories, the
[installation instructions](../install/README.en.md#separate-operation) apply.

| Unit | Contents | Initial state of the design |
| --- | --- | --- |
| **Data storage** (“Datadisk”) | `KC_DATEN`: projects, packages, variants, climate, result storage (layers 1 and 2, git); `KC_JOBS`: cases with frozen inputs and PALM output, including 3D (layer 3); `KC_BATCHES` | `/datadisk/klimacheck_daten`, `~/dev/_palm_runs/JOBS` on hal2 |
| **Model core** | Build case (`fall_bauen.py`: static driver, palm_csd), PALM-meteo, `palmrun`, resource planner, storage after the run, raw package | hal2 |
| **Web server** | Interface, accounts and permissions, scenarios, case recipes, result display and export, admin | hal2; same process also starts calculations |
| **User database** | `KC_BENUTZER`: accounts with password hashes, ownership, run organisation | `~/.config/klimacheck/` on hal2 |

Each case is already a self-contained directory: recipe, frozen inputs,
`starten.sh` with all commands in plaintext, markers `FERTIG`, `ABGEBROCHEN`,
`WARTET`, `BATCH`, after the run `OUTPUT/` (2D and 3D), and the input archive
as NetCDF. Case directories form the shared interface. Separate operation
adds the request files through which the web node hands a case to the compute
node. [Run workflow and status](laufverwaltung.en.md).

## 2. Target split

```text
 Browser ──HTTPS──► Web node (small)                   Compute node (large, one or several)
                    Interface, accounts, recipes        "kc-rechner" service: fetch requests,
                    Read and display results            build case, PALM-meteo, palmrun,
                    KC_BENUTZER (only here)             mirror progress, store result
                         │ writes requests,                   │ reads requests, writes status,
                         │ reads status and output            │ OUTPUT at run end
                         └──────────► Data storage ◄──────────┘
                                      KC_DATEN, KC_JOBS, KC_BATCHES
                                      (network share, same path on both machines)
```

Rules:

1. **The web node no longer starts processes.** It stores a request as a file
   and reads status from files. No network API between nodes, no SSH from web
   to compute, no compute-node credentials on the web node.
2. **The compute node knows no users.** It sees case identifier, recipe and
   request, never `KC_BENUTZER`. The user database remains on the web node and
   does not belong in shared storage (password hashes).
3. **Identical absolute paths** for `KC_DATEN`, `KC_JOBS` and `KC_BATCHES` on
   both machines. Recipes, `batch.json` and `starten.sh` contain absolute paths;
   with identical paths they remain valid unchanged.
4. **PALM computes locally.** `fast_io_catalog` (`KC_PALM_ARBEIT/tmp`) remains
   on the compute node's local disk; `palmrun` copies output to
   `KC_JOBS/<fall>/OUTPUT` only at run end (`.palm.iofiles`, `out:tr`). Thus the
   network share carries no ongoing PALM input/output.
5. **Only the compute node writes git** in the data directory
   (`klimacheck_web.ablegen` after every run). The web node writes variants and
   recipes as files without git (as it already does today).
6. **One operating switch** `KC_ROLLE` = `gesamt` (default, current single-machine
   behaviour), `web` or `rechner`. This keeps the single-machine setup runnable
   without restructuring, and moving is done by switching.

## 3. The interface: requests and status as files

**Request** (from the web node):
`KC_BATCHES/.auftraege/neu/<zeit>_<art>_<kennung>.json` with type, case or batch,
recipe checksum, timestamp, issuer identifier (opaque id, no name). Types:

| Type | Currently in web process | Afterwards |
| --- | --- | --- |
| `paket_bauen` | (Manual `standort_bauen.py` call) | Compute node for extensive package requests. The small empty project is created directly on the web node |
| `fall_bauen` | `subprocess.run` in request (`Speicher.fall_bauen`) | Compute node |
| `lauf` | `subprocess.Popen` on `starten.sh` (`Speicher._lauf_starten`) | Compute node |
| `batch` | `subprocess.Popen` on batch script (`Batches.starten`) | Compute node; replaces the chain's `.rechner.lock` |
| `rohpaket` | `subprocess.Popen` on `lauf_paket.py` (`lieferung.roh_packen`) | Compute node |
| `stoppen` | – | Compute node terminates the named run |

**Takeover:** the compute node atomically moves the file to `laeuft/<knoten>/`
(`rename` within the same share). Whoever wins the rename owns the request;
this allows several compute nodes to process the same queue later. Afterwards,
`fertig/` or `fehler/` with result and log reference.

**Status** (from compute node): `KC_JOBS/<fall>/status.json`, rewritten every
30 s: phase (waiting, building, pmeteo, palm, copying, finished, aborted),
progress from `RUN_CONTROL` (the web currently reads the file directly in the
local PALM directory), remaining time, node, timestamp. Additionally
`KC_BATCHES/.knoten/<knoten>.json` as a heartbeat with free cores and memory.
If the heartbeat is older than three minutes, the interface shows “Compute
node unreachable”; requests remain queued.

Existing markers (`FERTIG`, `ABGEBROCHEN`, `WARTET`, `BATCH`) remain unchanged;
`status.json` replaces only what currently requires `/proc` and the local PALM
directory on the web side.

## 4. Code changes (effort)

Checked in `web/klimacheck_web`. Locations that assume the compute machine is
their own machine:

| Location | Current | Change |
| --- | --- | --- |
| `speicher.py` `rezept_bauen` (also through `fall_bauen`) | Starts `fall_bauen.py` synchronously in request | `fall_bauen` request, immediate response, poll status; `fall_vorbereiten` (recipe only) stays on web |
| `speicher.py` `fall_vorbereiten`: recipe field `ausfuehrung` | Paths of palmrun, PALM working directory and PALM-meteo on own machine | Stays empty (web node has no palmrun); recipe describes calculation, not machine. Compute node starts with its own configuration and records it in status and build log. For this, `batch.fall_konfig` relaxes “no start without start configuration” for `rechner` role |
| `speicher.py` `_lauf_starten` | `Popen` on `starten.sh`, PID file | `lauf` request; `starten.sh` unchanged, executed by compute node |
| `speicher.py` `lauf_status`, `aktive_laeufe` | `/proc/<pid>`, `KC_PALM_ARBEIT/tmp/*/RUN_CONTROL` | `status.json` and markers |
| `speicher.py` `_fortschritt`, `_teilausgabe`, log path `KC_PALM_ARBEIT/<fall>.log` | Local PALM directory | Mirrored into case directory by compute node |
| `speicher.py` `palmrun_pruefen`, open log with `xdg-open` | Local programs | Omitted on web node (download logs only, as currently for accounts) |
| `batch.py` `starten`, `laeuft` | `Popen`, `/proc` | `batch` request, status from files |
| `pipeline.py` `_palm_jobs` | Searches `/proc` for PALM processes | Heartbeat and `status.json` of all nodes |
| `lieferung.py` `roh_packen` | `Popen` | `rohpaket` request |
| `Konfig.protokoll` | One `web.jsonl` | One file per role (`web.jsonl`, `rechner-<knoten>.jsonl`), no shared writes over network |
| `web/klimacheck_web/rechenknoten.py` | – | The service: queue, takeover, execution through existing components (`lauf_block`, `ressourcen_befehl`, `ablegen`), status, heartbeat |

Unchanged: case recipe and case directory, `fall_bauen.py`, resource planner
(runs only on the compute node), batch format, three-layer storage, result
display and export (web reads `OUTPUT/*.nc`, including 3D, through the share),
access model (model 3 since 14.12.2026).

Assessment: manageable. A little over ten locations in four files plus a new
service of a few hundred lines; no data formats change. The real work is
testing with two machines and error handling (node lost, request stuck, share
briefly unavailable).

The web node needs numpy, netCDF4 and rasterio for result display, plan upload
and export. The PALM tree catalogue uses `palm_csd`. PALM and PALM-meteo run on
the compute node.

## 5. Data storage and network

Hardware determines where the Datadisk physically resides; the concept works
in all three cases:

| Variant | Advantage | Disadvantage |
| --- | --- | --- |
| a) On the small web server, mounted by compute node | Web and data remain accessible if compute machine fails (the current failure) | Small server needs enough disk space (currently 2.1 TB used) |
| b) On compute node, mounted by web node | Short paths for large output | If compute machine fails, interface also stops |
| c) Separate NAS, mounted by both | Failures separated | One more device |

Recommendation after today's failure: a) or c). Share through NFS (Linux to
Linux), same user and group identifiers on both machines, time through NTP.
Request takeover relies only on atomic renaming, not network file locks.

Network data volume: output once at the end of each run (example:
`kc_opendata_steinmuehle_ist_5`, currently 5.9 GB), plus web reads during
display. External network reachability (tunnel) resides only on the web node.

## 6. Keeping machines interchangeable

Hardware (project lead's information, 21.11.): hal2 is the laptop, not the
compute node. The web node will be an older desktop with four cores and
enough RAM and disk; the compute node the large machine or an older
high-performance machine. Both should be interchangeable.

- **The compute node measures itself.** The existing resource planner
  (`core/klimacheck_core/ressourcen.py`) reads physical cores (sysfs) and
  available memory (`/proc/meminfo`) at runtime and admits a run according to
  the core rule of 27.12.2026 (creu, replacing the decision of 18.11.): one
  run and several runs together may use all physical cores; if the sum does
  not fit, the run waits. Only requests for more cores than the machine has
  are rejected. In addition, a RAM reserve of at least 20 % applies. This
  remains unchanged on every machine; its lock file will reside on the node's
  local disk, not the share.
- **Node profile instead of fixed values:** cores per PALM run (`-X` in
  `KC_PALMRUN_OPTIONEN`, currently fixed at 8), palmrun and PALM-meteo paths,
  local PALM working directory are in the node's environment, not the recipe.
  The heartbeat reports cores, RAM and cores per run; before starting, the
  interface shows whether a case fits existing nodes instead of leaving it
  waiting indefinitely.
- **Web node** needs Python with web packages and `palm_csd` for tree selection.

## 7. Protection

**Current state (checked):** the tunnel forwards the public address to the
machine's `127.0.0.1:8008`. Whether a separate Cloudflare access check
(Cloudflare Access) is configured before the tunnel is not in the repository;
according to [network operation](web/en/netzbetrieb.md), the tunnel configuration
was never checked as a public deployment. Protection therefore resides in
the application.

**Correction 22.11.2026:** the first version of this section assumed every
request through the tunnel arrived with sender address `127.0.0.1`. This is
incorrect: for connections from `127.0.0.1` and `::1`, uvicorn (0.54.0 in the
venv) adopts the address from `X-Forwarded-For` (default `proxy_headers=True`,
`FORWARDED_ALLOW_IPS=127.0.0.1,::1`, `uvicorn/config.py`). Accordingly, the web
log shows the public address for requests through the tunnel. The following
three points were therefore in all likelihood **not an open vulnerability**;
they would have applied only if the tunnel did not set this header or uvicorn
were started without proxy headers. Measures 1–3 remain safeguards independent
of this default. Version of 21.11.:

- With `KC_PUBLIC_MODE=1`, every page requires login (token, later login and
  password); the admin area additionally requires the admin password.
- With `KC_PUBLIC_MODE=0`, LAN mode applies: requests from `127.0.0.1` require
  no key (`web/klimacheck_web/zugang.py`, `lokal`). **Every** request through
  the tunnel comes from `127.0.0.1`. If the switch were 0, the interface would
  be usable through the public address without login (admin area still with
  password). `web/starten.sh` does not prevent this because 0 and `127.0.0.1`
  are defaults.
- For the same reason, blocking after five incorrect admin passwords per minute
  sees only one address (`127.0.0.1`): it slows everyone together and does not
  distinguish attackers.

Since 13.12.2026 (DECISIONS, user administration step A), the switch and LAN
mode no longer exist: every request needs an account or admin login, including
from `127.0.0.1`, and `KC_HOST` is fixed at `127.0.0.1`
([network operation](web/en/netzbetrieb.md)).

- The admin password is in plaintext in `umgebung.sh` and is also the key used
  to sign all user sessions.

**Measures** (small, before the move; 1–3 implemented 21.11.2026,
[protection behind the tunnel](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026)):

1. Never treat requests arriving through the tunnel (`Cf-Connecting-Ip` header)
   as local; LAN mode without a key applies only without this header. Protection
   then no longer depends on a switch.
2. Take the sender address for blocking and logging from `Cf-Connecting-Ip` when
   the request comes from the local tunnel.
3. Separate random session key (`KC_SITZUNG_SCHLUESSEL`) instead of the admin
   password; store the admin password only as a hash.
4. Optional at Cloudflare: Access rule only for `/admin` and `/api/admin/*`
   (second login at provider), normal interface without another hurdle for groups.

**Binding compute node to web node:**

- The compute node has **no open port** and cannot be reached externally. It
  talks only to the local-network share; tunnel and public address stay solely
  on the web node.
- The share is exported only to the other machine's address (NFS export to one
  IP, `root_squash`).
- **Requests are signed.** Web and compute nodes share a node key that is not
  on the share (each `~/.config/klimacheck/knoten.schluessel`, transferred once
  during pairing). The web node signs every request (HMAC over contents and
  time); the compute node rejects unsigned or overly old requests.
- **The compute node executes no scripts from the share.** Otherwise anyone
  able to write to the share could execute arbitrary commands on the compute
  node through `starten.sh`. It generates commands itself from the checked
  recipe (`fallrezept.laden`, checksum in signed request) using existing
  components (`lauf_block`, `ressourcen_befehl`); `starten.sh` in the case
  directory remains a readable log.
- Pairing is a one-time step (generate key, place on both machines, mount
  share); replacing a compute node means pairing the new node and deleting
  the old key.

## 8. Sequence

0. **Protection measures 1–3** from section 7, independently of moving.
1. **Interface and service** for `paket_bauen`, `fall_bauen` and `lauf`;
   `KC_ROLLE`; status and heartbeat. Testable on one machine with `gesamt` and
   with `web` + `rechner` side by side before involving two machines.
2. **Empty project with official aerial image** as an application with a shared
   project directory. The compute node can build subsequent case requests
   from the package stored there.
3. **Batches, pipeline overview, raw package, stopping.**
4. **Move**: mount data storage and configure both roles with the
   [installer](../install/README.en.md#separate-operation).

### First vertical slice: individual start

In the first step, a compute node processes one request at a time. Through
its existing individual-start function, the web server accepts a request for
an already built case. This includes a valid case recipe and its associated
build log. The web server signs the case identifier and checksums of both
files. The compute node checks the request, takes it over atomically and
starts existing resource planning. PALM path, process count and working
directory come from the compute node's local configuration; a case with
`palm_prozesse` computes with this smaller number (`batch.prozesse_fuer_fall`).
Commands are generated there from installed code. Startup scripts from the
shared job directory have no function in this workflow.

`KC_ROLLE=gesamt` is single-machine operation. For separate individual starts,
both nodes use the same paths for `KC_DATEN`, `KC_JOBS` and `KC_BATCHES`.
`KC_KNOTENSCHLUESSEL` points to the respective local copy of the shared node
key. The default is `~/.config/klimacheck/knoten.schluessel`. The key is outside
shared data storage. The compute node needs the same PALM and Python state
as single-machine operation.

```bash
bash install/knoten_starten.sh web
bash install/knoten_starten.sh rechner
```

`--einmal` processes at most one request. The web server reads individual-start
status and progress from storage. Waiting requests remain queued on failure.
A request already taken over when failure occurs shows stale status and
requires checking the compute node before restarting. This prevents duplicate
computation while a model process is running.

Batch start, raw-package generation and distributed resource overview follow
separately. Separate case construction uses the same queue.

### Case construction on the compute node

The web server freezes the case recipe. “Build only” and “Build and start”
each store a signed request with recipe checksum. The compute node checks the
recipe and its source files, builds using the existing case builder and
writes the build log and NetCDF inputs to the job directory. For “Build and
start”, it takes over the individual start immediately after construction.
The browser page queries request status and shows construction or the
localised error message. Single-machine operation still builds synchronously.

The check used a temporary site package without external tree templates.
Both variants generated a NetCDF driver that was read back for checking.
In the combined workflow, a test program stood in for PALM. Computational
acceptance on two machines remains outstanding.

### Finding on installation routines

The [interactive installer](../install/README.en.md#separate-operation) checks
the provided storage and sets up the web or compute node according to role.
It uses a local node key per node, adjusts PALM paths on the compute node
and can set up the respective systemd user services. Operational acceptance
on two machines remains outstanding.

## 9. Empty project (first application)

In the web frontend, **Empty project** creates its own site package in the
shared project directory. The school centre comes from entered WGS84
coordinates and is transformed to ETRS89 UTM zone 32 or 33. Extents are full
side lengths from 10 to 500 m, defaulting to 100 m per side. Raster cells are
1 m wide. The empty baseline uses flat terrain and short grass over medium
soil as fallback. It uses catalogue class `rasen` with PALM
`vegetation_type = 3` and `soil_type = 2`.

The web node creates the small package locally in shared storage and publishes
the project directory with checksums. In access model 3, the project lead is
set (not shared) before the project appears in the account's catalogue. The
compute node uses the package for subsequent case requests through the
existing interface. Vertical model grid and buffer are determined during
case construction from the case recipe, as for other sites.

The official aerial image for Hesse and NRW is already georeferenced.
KlimaCheck loads it in the background during creation, aligns it to the model
grid and displays the image source below the map. Digitisation is performed
as measures in the `kartierung` scenario. The
[user help](web/en/anleitung.md#map-a-schoolyard-from-aerial-imagery) and learning path are available in both
interface languages.

The earlier concept for ungeoreferenced image files remains a separate use
case. This includes manual shifting, rotation and uniform scaling using a
known distance, plus source and licence on upload. A separate geocoding
service would need to be selected for address searches.

## 10. Later

Multiple compute nodes on the same queue (takeover by renaming already allows
this). User component local to the user (around V3).
