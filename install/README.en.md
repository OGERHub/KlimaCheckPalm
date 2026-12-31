<!-- source-sha256: bdf64f8dc328b4c4556bfbe76f1e862e88d37b390059b586a051747c126f8319 -->
# Setting up KlimaCheck on another machine

English counterpart of [README.md](README.md), with the inline translations
consolidated into one continuous English version.

The installation scripts support KlimaCheck on a single machine or separately
as web and compute nodes. Debian 13 and Ubuntu 24.04 LTS are supported
([supported systems](#supported-systems)).

## Text-based graphical installation assistant

At a terminal, `bash install/installieren.sh` without options opens
administration for single-machine, web and compute nodes. First choose the
**environment file**, then check role, paths, port and worker. **View installation
plan only** shows effects and commands without changes. Execution requires
entering `AUSFUEHREN`; missing system packages stop the workflow. The assistant
uses no privilege escalation.

Before the full installation plan, the assistant asks for the essential settings
with loaded values as defaults: role, data directory, job and batch directories
and, depending on the role, PALM working directory, process count, web port,
worker and node key file. It also asks for an optional PALM archive and the
existing service selection. **Configure role and paths → Ask for essential
settings with defaults** opens this sequence separately. Further paths remain
individually configurable.

**The data directory is freely selectable.** Without a saved or explicitly set
value, `~/klimacheck_daten` applies; a separate disk or a directory named
`/datadisk` is not required. Press Enter to retain the displayed value. New
derived storage paths follow the selected data root; explicitly set paths
remain visible. Enter custom paths as absolute paths. Answering the questions
does not move existing data. The classic `--interaktiv` dialogue now also asks
for basic settings for the `gesamt` role; `--rolle` without `--interaktiv`
remains the controllable command line without questions.

```bash
bash install/installieren.sh --assistent --umgebung /absoluter/pfad/umgebung.sh
bash install/installieren.sh --assistent --text --umgebung /absoluter/pfad/umgebung.sh
python3 install/assistent.py --umgebung /absoluter/pfad/umgebung.sh --plan
```

The menu offers an inventory, individual components, resumption, separate
installation/data checks and explicit management of the associated user
service. Before start, stop and restart, the service file is checked against
the selected environment. A merge does not restart the Python web server;
explicitly restart the matching service after the component check.

The previous question-and-answer dialogue remains available with `--interaktiv`,
the classic command line with `--rolle`. System packages, data shares and
tunnels are operator tasks. Complete inventory, changes, logs, resumption and
limits: [installation analysis](../docs/installationsanalyse.en.md).

## Shared storage and optional SSH trust

After selecting the local `web` or `rechner` role, **Guided shared-storage
setup** covers storage location, server, export path, permitted client
addresses, accounts and file permissions. The dialogue generates specific
manual server/client steps including persistent mounting. It installs no
system services and changes no system files.

Then save the identical storage plan on both nodes and run the cross-check:
web prepares → compute responds → web confirms → compute checks. An incorrect
NFS mount is rejected. The stored plan also applies to the additional checks
in separate installation and node-start calls. Existing installations without
a plan retain their previous directory checks.

**Set up optional SSH trust** guides key login and SHA-256 comparison of the
public host key. Both login directions are configured and tested on the
respective node. SSH login alone does not protect parallel NFS traffic. NFS is
intended for a trusted internal network; external access requires explicitly
defined secure transport.

Complete procedure and limits: [network setup](../docs/installations-netz.en.md).

## Supported systems

KlimaCheck supports Debian 13 and Ubuntu 24.04 LTS on x86-64 on equal terms.
Neither is recommended over the other.

| System | Compiler | Python | Status | Last complete run |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung (being tested) | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung (being tested) | – |

**Geprüft** (tested) is used only after a complete installation with
`bash install/pruefen.sh --installation` and `bash install/rauchtest.sh`, with
the date of that run; otherwise the status is **in Prüfung** (being tested).
Compiler and Python are distribution packages. The table follows
`install/systeme.txt`. `installieren.sh` and `pruefen.sh` read `/etc/os-release`
and show the system and status from this list. On another system they show
only a note; setup continues.

**System packages:** without `--ja`, the classic installer checks packages and
prints the installation command for missing packages; the assistant also uses
this check mode. Only an explicitly selected classic call with `--ja` invokes
`sudo apt-get`. System administration provides the necessary packages and
permissions. Installation does not obtain privileges.

**Computing without a network:** a run needs neither internet nor a network
connection; the run script sets `OMPI_MCA_oob_tcp_if_include=lo` unless something
else is set ([computing without a network](../docs/laufverwaltung.en.md#computing-without-a-network)).
Tested with Open MPI 4.1.6. For Open MPI 5 (Debian 13), it additionally sets
`PMIX_MCA_ptl_tcp_if_include=lo`, otherwise a run aborts at its end if the network
goes off meanwhile, and `PRTE_MCA_hwloc_default_binding_policy=none`, so two
runs are not bound to the same cores. Test with the network disconnected
(NetworkManager):

```bash
nmcli networking off; sleep 3; OMPI_MCA_oob_tcp_if_include=lo mpirun -n 2 hostname; nmcli networking on
```

If `mpirun` starts and prints the hostname twice, starting without a network works.

## Separate operation

Start the assistant in the respective KlimaCheck checkout on each node. Add
`--interaktiv` for the following classic question sequence.

```bash
bash install/installieren.sh
```

1. Open **Guided shared-storage setup** and perform the displayed server/client
   steps on both machines. Choose identical absolute, resolved paths for
   `KC_DATEN`, `KC_JOBS` and `KC_BATCHES`. Jobs default to `KC_DATEN/JOBS`,
   requests and batches to `KC_DATEN/batches`. Both service users need read and
   write access. For NFS, user and group identifiers must match.
2. **Set up the web node.** Choose `web` and confirm paths. The installer checks
   system packages, sets up the Python environment and uses `palm_csd` from the
   checked PALM archive or existing local installation (`KC_PALM_CSD`) for the
   PALM tree catalogue. The web service binds to `127.0.0.1:8008` by default.
   The user database resides locally on the web node.
3. **Pair the nodes.** Copy the key file generated on the web node confidentially
   to the compute node. The default on each machine is `knoten.schluessel`
   beside the local `umgebung.sh`. Both files need identical contents. The
   local copy must belong to the service user and have mode `600`.
4. **Set up the compute node.** Choose `rechner` and specify the same storage
   paths. The installer checks the local key file and sets up PALM and
   PALM-meteo. It sets PALM paths to the shared job directory and local working
   and temporary directories. For an existing PALM configuration, it backs up
   the original as `.palm.config.gfortran_default.vor-knoten`.
5. **Choose a service.** `vorbereiten` writes the systemd user unit, `starten`
   enables and starts it through `systemctl --user`. `nein` only sets up the
   installation. Units are named `klimacheck-web.service` and
   `klimacheck-rechenknoten.service`. The user service manager must be available.
   Whether it runs from system startup depends on machine configuration.
   Running services adopt changed settings on their next restart. Before
   changing shared paths, let running requests finish and stop both services.

The installer checks Debian/Ubuntu packages for the selected role. Missing
packages can be installed with the printed apt command or with
`bash install/installieren.sh --interaktiv --ja`. On the compute node these
include compiler, CMake, Make, MPI, NetCDF-C and Fortran, FFTW, GDAL and Python.
PALM-meteo and KlimaCheck get separate Python environments. Existing local
settings and the node key are reused for the same role. For a second role in
the same user account, select a separate file through `KC_UMGEBUNG`. Local PALM,
Python and service configuration belong outside shared storage. If the share
fails, the start command checks expected directories again. Operations must
ensure which share is mounted at the shared path.

Paths and an explicit role can be supplied without a dialogue.

```bash
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle web --dienst vorbereiten
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle rechner --dienst vorbereiten
bash install/pruefen.sh
```

`--archiv DATEI` uses a local PALM archive. Without a service, start in the
foreground with `bash install/knoten_starten.sh web` or
`bash install/knoten_starten.sh rechner`. For a different environment file, set
`KC_UMGEBUNG` before these calls and before `install/pruefen.sh` as well. The
web check requests the German language catalogue from the web application and
checks HTTP status and contents. Append `--einmal` for one compute-node polling
cycle. This call can take over a waiting request.

[Distributed operation](../docs/verteilter-betrieb.en.md#first-vertical-slice-individual-start)

### Acceptance on two machines

1. Use the same KlimaCheck working state on both machines and provide shared
   **test storage** with a known small site package at the same absolute path.
   Create a test file on one machine and read it on the other. Check read and
   write access as the respective service user on both.
2. Run the installer first as `web`, then after key transfer as `rechner`. For
   a fresh-installation check, use fresh local working directories (`KC_DEV`),
   a fresh KlimaCheck venv (`KC_VENV`) and a separate environment file
   (`KC_UMGEBUNG`) where installations exist. The call
   `bash install/installieren.sh --interaktiv --ja` includes installing missing
   system packages. Confidentially copy the local key file from the path named
   by the web installer into the compute node's local configuration. Set mode
   `600`. Select `Benutzerdienst: nein` in the dialogue for this test. On both
   machines, `bash install/pruefen.sh` must end with return value 0.
3. Start `bash install/knoten_starten.sh web` on the web node. With defaults,
   `curl -fsS http://127.0.0.1:8008/api/sprache/de` must return the language
   catalogue on the web node. If the browser runs on another machine, run
   `ssh -N -L 18008:127.0.0.1:8008 BENUTZER@WEBKNOTEN` there and open
   `http://127.0.0.1:18008`.
4. In the browser, save a new recipe in **surface mode** at the small test site
   and **baseline** variant, then select **Start with this recipe**. Initially
   leave the compute node off. The request must be under
   `$KC_BATCHES/.auftraege/neu/`, and the interface shows that the compute node
   has not yet reported. Then start `bash install/knoten_starten.sh rechner`
   on the compute node. A current heartbeat file must appear in
   `.auftraege/knoten/`. The waiting request should be taken over automatically
   and the case built and computed.
5. After the run, the browser must load the result view for this case. In the
   shared job directory `$KC_JOBS/<fall>`, `FERTIG`, `palmrun.log` and NetCDF
   outputs in `OUTPUT/` must exist. In request storage, the request file must
   be under `.auftraege/fertig/`. If aborted, first check `.auftraege/fehler/`
   and `fall_bauen.log`, `starten.log` and `palmrun.log` in the job directory.
6. Then compute a known **LES case** using the same procedure. For PALM-meteo
   acceptance, additionally check that `pmeteo.log` and `INPUT/<fall>_dynamic`
   were generated and the run finishes with a result. Surface mode does not
   use the dynamic driver.

For a custom environment file, export `KC_UMGEBUNG` in the respective terminal
for installation, checking and startup. To accept operation as user services,
stop foreground processes after the first run, select `starten` in the
installer on the test nodes and check service status with
`systemctl --user is-active klimacheck-web.service` on the web node or
`systemctl --user is-active klimacheck-rechenknoten.service` on the compute
node. Then start a new browser request and follow it through to a visible result.

## First installation on a single machine

Run in the local KlimaCheck checkout. For an independent test, use separate
data, PALM working and configuration paths. Instructions for separate operation
are above.

```bash
bash install/installieren.sh --rolle gesamt --ja
bash install/pruefen.sh --installation
bash install/rauchtest.sh
bash web/starten.sh
```

After KlimaCheck setup and before the final check, the installer asks for a
still-missing admin password (at least 12 characters, twice) and creates
`KC_ADMIN_PASSWORT_HASH` and a session key in the environment file. An existing
hash remains; for unattended installation, a ready-made hash can be supplied
in `KC_ADMIN_PASSWORT_HASH`. It reports “Installation checked” only when all
steps ran and `pruefen.sh --installation` finds nothing missing. It recognises
existing PALM (source, `MAKE_DEPOSITORY_gfortran_default` and
`_gfortran_parallel`, parallel netcdf-fortran) by version and build check
(`ldd`) and reports “PALM present, skipped”. A second run can skip these
components if existing artefacts pass their respective checks. The KlimaCheck
venv is skipped only if the requirements checksum and import check match.
PALM-meteo still checks its patches and separate Python environment.

The smoke test creates the synthetic **KlimaCheck test courtyard** if needed
and computes a PALM case in surface mode there. It stores the result report
in data storage and prints the run identifier. In the browser at
`http://127.0.0.1:8008`, open the run under **Results** and check map and report.
For a test beside a running instance, use a separate `KC_UMGEBUNG` with its
own `KC_DATEN`, `KC_PALM_ARBEIT`, `KC_JOBS` and `KC_BENUTZER`. Set another port
for the test web server there, for example `KC_PORT=18008`.

The **KlimaCheck schoolyard** project derived from KlimaCheck v0.8 is a second
option. If installed in data storage, the smoke test uses this project. It
can be created separately from an existing package. Replace the placeholder
with the path to the previous package directory.

```bash
"$KC_VENV/bin/python" install/beispiel.py --quelle /pfad/zum/legacy_hof
```

Load the environment file belonging to the target before this call. The
separately available project archive can be unpacked directly under
`$KC_DATEN/projekte/`. The copy has project identifier `klimacheck_schulhof`,
receives the previous package's rasters and documents their provenance.
[Earlier teaching resource](https://github.com/OGERHub/KlimaCheck-Schulhof)

### Taking over an existing installation and data

On the old machine, load the appropriate environment file yourself so that
`KC_DATEN` is set; `daten_packen.sh` does not load it itself. Then call
`bash install/daten_packen.sh /absoluter/pfad/zum/archiv.tar.gz` and unpack the
archive on the new machine in the parent directory of the desired `KC_DATEN`.
Set installer paths for the existing data storage. The archive includes the
existing `projekte`, `gemeinsam`, `pakete`, `szenarien`, `antriebe`, `.git` and
`.gitignore` subtrees. External storage, jobs, batches, queues, instance
directories and logs are not fully backed up this way. Capture uses no
consistency lock; stop writing in an orderly manner beforehand for a coherent backup.

`daten_umziehen.sh` is a separate manual tool. It moves the data root and then
calls KlimaCheck setup. It checks an older queue and batch PIDs under the
previous default storage, not all current requests or freely chosen batch
paths. It is therefore not a complete check for active work. Default derived
paths for packages, scenarios, batches and logs are reset; other saved paths,
especially a custom job path, must be checked after moving. The move actually
changes data and is neither a preview nor an archive call.

If the checked PALM archive is available locally, the installer can use it with
`--archiv DATEI`. Source version and checksum are fixed.

#### Moving from the old to the new machine with rsync

Instead of the archive, data can also be fetched with `rsync` (creu 27.12.2026).
The commands run on the new machine after its installer has finished and its
environment has been loaded. `ALT` is the login to the old machine,
`ALTE_DATEN` its `KC_DATEN`, `ALTE_JOBS` its job directory (`KC_JOBS`) and
`ALTE_BENUTZERDATEI` its access file. `KC_DATEN`, `KC_JOBS` and `KC_BENUTZER`
are in the new machine's environment. Set the old paths explicitly; neither
data directory has to be `/datadisk`.

```bash
ALT=benutzer@alter-rechner
ALTE_DATEN=/pfad/zur/alten/datenablage
ALTE_JOBS=/pfad/zum/alten/jobordner
ALTE_BENUTZERDATEI=/absoluter/pfad/zur/alten/benutzer_profile.json
# Projekte und gemeinsame Daten, ohne die Sicherungen
rsync -a "$ALT:$ALTE_DATEN/projekte/" "$KC_DATEN/projekte/"
rsync -a --exclude=/sicherungen/ "$ALT:$ALTE_DATEN/gemeinsam/" "$KC_DATEN/gemeinsam/"
# Zugangsdatei (KC_BENUTZER)
rsync -a "$ALT:$ALTE_BENUTZERDATEI" "$KC_BENUTZER"
# ausgewählte Läufe, ohne Sicherungsdaten
rsync -a --exclude=RESTART/ "$ALT:$ALTE_JOBS/FALL" "$ALT:$ALTE_JOBS/FALL_*" "$KC_JOBS/"
```

Do not copy instance directories (such as `0.2`), `warteschlange`, `batches`,
`protokoll` and `gemeinsam/sicherungen`; they belong to the old machine's
operation. `FALL` is a run identifier; files beginning with that identifier
belong to it. Without `RESTART/`, an imported run cannot be continued, only
viewed or restarted.

The commands explicitly copy only projects, the selected shared collection,
the specified access file and selected jobs. They do not replace all contents
of the data archive; separate legacy storage, forcing directories and data
git history are not additionally included here. Before `daten_packen.sh`, load
the old environment yourself; it archives existing project, shared,
package/scenario/forcing storage and data git files without a consistency
lock. The separate `daten_umziehen.sh` actually moves data; its checks cover
older queue and batch locations, not all current or customised work queues,
and custom job paths are not automatically rewritten.

- Do **not** copy `~/.config/klimacheck/umgebung.sh`: it describes paths, PALM
  version and core count of the old machine. The installer writes it afresh
  on the new machine.
- The old machine remains valid until switchover. Anything created there after
  copying is missing on the new machine.
- A case retains the core count from its recipe. On a machine with more cores,
  an imported case therefore computes with the old count.

## PALM compiler options

A new `.palm.config.gfortran_default` takes compiler options from PALM's test
build template (PALM 25.10.1,
`packages/palm/model/tests/builds/gfortran_default/build_config.yml`), as on
the previous working machine:

- `%compiler_options`: `options.default`, meaning `-cpp -O3 -ffpe-trap=invalid,zero,overflow -fimplicit-none -g
  -fbacktrace` with all warning options (`-Wall -Wextra -pedantic -Wno-…`) and `-ffree-line-length-none`;
- `%compiler_options_rrtmg`: `rrtmg_options.default`, meaning `-cpp -O3 -ffpe-trap=invalid,zero,overflow -g -fbacktrace`.

PALM's own installer instead writes `-Ofast` in `.palm.config.default`. It is
removed from both lines; the machine's include paths (`-I …`) remain. With
`-ffpe-trap`, PALM aborts on an invalid computational operation (division by
zero, overflow, invalid value) instead of continuing. **`-Werror` is removed**:
it turns every compiler warning into an error; newer GCC versions may report
new warnings, and warnings do not change results. The options are defined in
one place (`PALM_COMPILEROPTIONEN` in `install/konfiguration.py`); the installation
log names them. Also as on the working machine:

- `%cpp_options` receives `-D__netcdf4` and `-D__netcdf4_parallel` if missing;
  other settings remain. Without `__netcdf4_parallel`, PALM aborts as soon as
  surface output writes to NetCDF (message `SDO0004`); every KlimaCheck LES
  requests this output.
- `-Ofast` is removed from `%linker_options` and `%linker_options_rrtmg`;
  libraries remain. With `-Ofast`, gcc links `crtfastmath.o`, which sets very
  small numbers to zero.

`%c_compiler_options` remains. `02b_palm_parallel.sh` and CPU levels derive
from this. Compiler options of an existing configuration are not changed;
the compute node can adjust its storage paths with a backup.

## PALM compilation by CPU level

The default remains conservative compilation: gfortran without `-march`,
meaning its default `-march=x86-64 -mtune=generic`. The instruction set stays
at the x86-64 baseline; compatible runtime libraries remain necessary.
Additionally, `02b_palm_parallel.sh` can build a CPU-specific version
(`core/klimacheck_core/palm_stufe.py`, creu 25.12.2026):

| Level | Compiler option | Requires |
| --- | --- | --- |
| `konservativ` | None (gfortran default) | Any x86-64 CPU |
| `v2` | `-march=x86-64-v2` | SSE4.2, POPCNT |
| `v3` | `-march=x86-64-v3` | AVX2, FMA |
| `v4` | `-march=x86-64-v4` | AVX-512 |
| `nativ` | `-march=native` | All instructions of the CPU used for compilation |

- **Query.** Before setting compiler options, the script reads `/proc/cpuinfo`
  and queries gfortran. It offers only levels supported by all cores (the
  intersection for P and E cores on hybrid CPUs) and for which a probe program
  compiles and runs with the options. `nativ` is omitted if cores have different
  features. Query only: `PYTHONPATH=core python3 -m klimacheck_core.palm_stufe abfragen`.
- **Confirmation.** At a terminal, the script asks for the level. Before an
  optimised level it names CPU, options and consequences: the build does not
  run on older CPUs, results differ in the last digits and vectorisation may
  cause new aborts. Confirm by entering the level's name. Without a terminal,
  without an answer or with an unknown CPU, it remains conservative. Unattended:
  `bash install/installieren.sh --rolle gesamt --palm-stufe nativ --palm-stufe-bestaetigt` or
  `KC_PALM_STUFE=nativ KC_PALM_STUFE_BESTAETIGT=1 bash install/02b_palm_parallel.sh`.
  In the assistant: **Configuration → PALM compilation by CPU**.
- **Separate build.** The level gets `.palm.config.gfortran_parallel_<stufe>`
  (options are appended to `%compiler_options` and `%compiler_options_rrtmg`)
  and its own `MAKE_DEPOSITORY_gfortran_parallel_<stufe>`, never a link.
  Alongside is `MAKE_DEPOSITORY_gfortran_parallel_<stufe>.stufe.json` with CPU,
  level, options and compiler version. The conservative configuration and its
  depository remain unchanged.
- **Default.** Conservative remains the default until the level is additionally
  confirmed: `--palm-stufe-vorgabe` or `KC_PALM_STUFE_VORGABE=1`; then
  `04_klimacheck.sh` writes `KC_PALMRUN_OPTIONEN` with
  `-c gfortran_parallel_<stufe>`. Revert without recompiling:
  `KC_PALM_STUFE_VORGABE=0 bash install/04_klimacheck.sh`.
- **Before every start** (queue, compute node, smoke test), KlimaCheck checks
  whether the CPU supports the level; otherwise it reports
  `msg.palm_level.cpu_unsupported` instead of aborting with SIGILL. A checkpoint
  can be continued only with the same build (`msg.palm_level.backup_other_build`).
  `fall.json` (`palm_fassung`) and the report name configuration, level and
  options. `pruefen.sh` checks the level build and default build;
  `rauchtest.sh` computes the level build with `KC_PALM_STUFE`,
  `umgebung_ableiten.sh` an instance on it with `STUFE=<stufe>`. The PALM source
  correction per LES reads source from the depository of the respective configuration.

## Steps

| Script | What | Result |
| --- | --- | --- |
| `01_systempakete.sh` | Check role-specific apt packages, install with `--ja` (sudo) | Python with venv; on compute and single nodes also compiler, MPI, NetCDF (serial and parallel: `libnetcdf-mpi-dev`, `libhdf5-mpi-dev`), FFTW, CMake and GDAL |
| `02_palm.sh` | Fetch the PALM archive of the specified commit, check SHA-256, build with the PALM installer and run `palmbuild -c gfortran_default`. `--nur-csd` extracts the tree generator for the web node. Existing source and build passing `ldd` are skipped (“PALM present, skipped”). | Source, `palmrun` and local PALM configuration or `palm_csd` |
| `02b_palm_parallel.sh` | Since 0.2, called by `installieren.sh` after `02_palm.sh`: build netcdf-fortran against parallel NetCDF-C (`libnetcdf-mpi-dev`, `libhdf5-mpi-dev`), check parallel writing, derive `.palm.config.gfortran_parallel` and `palmbuild -c gfortran_parallel`. For PALM surface output; runs, `pruefen.sh` and smoke test use this configuration (`core/klimacheck_core/laufzeit.py`). Afterwards, optionally another build by CPU level (section above). | `~/dev/_palm_libs/netcdf-fortran-4.5.4-mpi`, `MAKE_DEPOSITORY_gfortran_parallel/palm`, optionally `MAKE_DEPOSITORY_gfortran_parallel_<stufe>/palm` |
| `03_palm_meteo.sh` | Copy missing PALM-meteo from PALM source, check/apply both KlimaCheck patches, import test. If setup is needed, separate venv (numpy, cftime, netCDF4 inside; pip timeout 120 s, 10 retries); an existing venv with system packages is recreated only after a failed import test. | `~/dev/_palm_meteo/.venv/bin/pmeteo` |
| `04_klimacheck.sh` | KlimaCheck venv (`scripts/venv_anlegen.sh`), data directory, environment file (`KC_HOST=127.0.0.1`; aborts while `KC_PUBLIC_MODE` or `KC_ZUGANG` remain in it) | `<repo>/.venv`, `~/.config/klimacheck/umgebung.sh` |
| `pruefen.sh` | Check tools and data paths for the configured role; run after every repository update because only `03_palm_meteo.sh` applies new PALM-meteo patches (the web server also reports missing ones at startup and in the admin pipeline). For `gesamt` without `--installation`, additionally data manifest and tests. `--installation` checks components and basic directories even with empty data storage. `--rauchtest` computes an example and generates the report. | ok/MISSING list, return value 0 only if nothing is missing |
| `daten_umziehen.sh` | Actually move data directory and rewrite environment; checks older queue/batch paths, not all current work. Check custom job paths separately. | `bash install/daten_umziehen.sh <ziel>` |
| `daten_packen.sh` | On the old machine: pack data directory (projects, shared data, legacy storage, git history) | `klimacheck_daten_<datum>.tar.gz` |
| `umgebung_ableiten.sh` | Second instance on the same machine (development beside operation): separate environment file with own queue and worker (`KC_BATCHES` under `$KC_DATEN/<instanz>/`) and this repository's PALM configuration in `KC_PALMRUN_OPTIONEN`; projects, scenarios and access remain shared; jobs and batches are separate and `KC_ABARBEITER=0`. Without a separate file, both instances share queue and worker; the first server started then also starts the other one's cases. | `~/.config/klimacheck/umgebung-0.2.sh`; start with `KC_UMGEBUNG=… KC_PORT=18008 bash web/starten.sh` |

Full setup ends with `pruefen.sh --installation`. The complete test with data
manifest remains separate: `bash install/pruefen.sh`; an empty new data
directory has no such manifest yet. Setup is repeatable. UTC log
`install_<zeit>.log` is in `protokoll/` beside the environment file for separate
operation, and under `$KC_DATEN/protokoll/` for `gesamt`.

## Paths

Defaults can be changed through environment variables before invocation
(`install/lib.sh`): `KC_DEV` (`~/dev`), `KC_PALM_SRC`, `KC_PALM_BUILD`,
`KC_PALM_ARBEIT` (`~/dev/_palm_runs`), `KC_PMETEO`, `KC_DATEN`
(`~/klimacheck_daten`; freely selectable data-directory root;
[storage](../docs/ablage.en.md)), `KC_VENV`, `KC_KERNE` (power of two derived
from physical performance cores, 8 if detection fails; highest PALM process
count per run; small domains use fewer, [run management](../docs/laufverwaltung.en.md)).
`04_klimacheck.sh` writes them to `~/.config/klimacheck/umgebung.sh`
(`KC_UMGEBUNG`); `web/starten.sh` reads this file, so they also apply to batch
runs. Before burn tests and manual starts, use
`source ~/.config/klimacheck/umgebung.sh`.

`KC_REPO` must be the repository containing the script: `installieren.sh`,
`knoten_starten.sh`, `rauchtest.sh`, `pruefen.sh`, `03_palm_meteo.sh`,
`04_klimacheck.sh` and `daten_umziehen.sh` otherwise abort before any write and
name both paths and the environment file (`repo_pruefen` in `install/lib.sh`,
creu 23.12.2026). For a second instance select its own environment file
(`KC_UMGEBUNG=…`, `umgebung_ableiten.sh`).

`KC_KERNE` defaults to the number of physical performance cores rounded down
to a power of two. Domain decomposition must match grid size. A different
PALM compiler configuration may change runtimes and floating-point error behaviour.

## Provenance and licence

- **PALM 25.10.1**, commit `d0c15822d0c60a665445286b3036ac04eef7a3d6`, GPL-3.0
  ([source version](../docs/literatur/literatur.md#palm_source25101)).
  `02_palm.sh` downloads the archive through the GitLab server's archive
  function; the address follows GitLab's pattern and has not been individually
  checked. It is secured by the SHA-256 checksum of the checked archive.
  A mismatched checksum aborts the script.
- **PALM-meteo** is in the PALM source
  (`packages/dynamic_driver/palm_meteo`), GPL-3.0-or-later. Installation uses
  `patches/palm_meteo_25.10.1_klimacheck.patch` for the two basic corrections
  and `patches/palm_meteo_lad_modellgitter.patch` for the documented crown-height
  reference ([method](../docs/palm/methode-les-tagesgang.en.md#8-tool-changes),
  [crown volumes](../spec/standortpaket.en.md#resolved-crown-volumes)). Both patches are under
  GPL-3.0-or-later. Complete PALM sources are outside the repository; further
  case-specific adaptations and their GPL relationship are documented under
  [PALM source corrections](../docs/palm/palm-source-corrections.en.md).
