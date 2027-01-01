# Tools – overview with standard commands

<!-- source-sha256: 229f3ed50799e093afffead04f61aa2fe101ee8b3c08be7bcb392ff4a2e7f359 -->

German source: [werkzeuge.md](werkzeuge.md).

Central list of tools in the public repository with commands and
documentation. [The tool list test](../web/tests/test_werkzeuge.py)
checks the recorded script inventory and the paths listed.

**Before starting:** set paths and `PATH` (for `palmrun`); otherwise the defaults under `~/dev` apply:

```bash
source ~/.config/klimacheck/umgebung.sh      # written by install/04_klimacheck.sh
cd ~/dev/klimacheck                           # all commands below relative to the repository; data under $KC_DATEN
PY=.venv/bin/python                           # KlimaCheck venv (scripts/venv_anlegen.sh)
```

## 1. Setup

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `install/installieren.sh` | Set up a web node, compute node or single machine. Separate nodes can use systemd user services. | `bash install/installieren.sh` (optional `--rolle web`, `--rolle rechner` or `--rolle gesamt`, `--archiv <palm.tar.gz>`) | [Installation](../install/README.en.md) · [Acceptance](../install/README.en.md#acceptance-on-two-machines) |
| `install/assistent.py` | Public configuration, preview, inventory check, step control, private journal and resumption; performs no privilege escalation | `python3 install/assistent.py --plan` (with `--umgebung DATEI`, `--text` or `--sprache en`) | [Installation analysis](installationsanalyse.en.md) |
| `install/assistent_ui.py` | Text-graphic terminal interface and numbered line view of the installation assistant (module) | via `bash install/installieren.sh --assistent` | [Installation](../install/README.en.md#text-based-graphical-installation-assistant) |
| `install/netzablage.py` | Guided storage plan, manual NFS server/client instructions, mount check and cross-check between nodes (module) | via `bash install/installieren.sh --assistent` → Shared storage | [Network setup](installations-netz.en.md) |
| `install/ssh_vertrauen.py` | Optional SSH trust: SHA-256 checking of public host keys, separate client profiles and an explicitly initiated login test (module) | via `bash install/installieren.sh --assistent` → SSH trust | [Network setup](installations-netz.en.md#optional-mutual-ssh-trust) |
| `install/ablauf.py` | Shared step plan for the classic installer and terminal assistant; structured argument transfer to Bash (module) | via `bash install/installieren.sh` | [Installation analysis](installationsanalyse.en.md#roles-and-shared-workflow) |
| `install/01_systempakete.sh` | Check apt packages for the role and optionally install them | `bash install/01_systempakete.sh` (`--ja` installs missing packages) | ibid. |
| `install/02_palm.sh` | Fetch PALM 25.10.1 (checksum), build it and set up the working folder. On the web node, only unpack `palm_csd`. | `bash install/02_palm.sh` (tree generator only with `--nur-csd`) | ibid. |
| `install/02b_palm_parallel.sh` | KlimaCheck 0.2: parallel NetCDF for PALM. Builds netcdf-fortran 4.5.4 against the distribution's parallel NetCDF-C (`libnetcdf-mpi-dev`), checks parallel writing with two processes, derives `.palm.config.gfortran_parallel` from the serial configuration and compiles PALM with it; the serial build `gfortran_default` (0.1) remains. Part of `install/installieren.sh`. Required for PALM surface output ([ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md)) | `sudo apt install libnetcdf-mpi-dev libhdf5-mpi-dev`, then `bash install/02b_palm_parallel.sh` | [Installation](../install/README.en.md) |
| `install/umgebung_ableiten.sh` | Second KlimaCheck instance on the same machine (development alongside production): derives a separate environment file with its own queue and worker (`KC_BATCHES` under `$KC_DATEN/<instanz>/`) and this repository's PALM configuration in `KC_PALMRUN_OPTIONEN`; everything else remains shared, values are not output; reads only the source file, never `KC_*` from the calling shell | `bash install/umgebung_ableiten.sh`, then `KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh KC_PORT=18008 bash web/starten.sh` | [Installation](../install/README.en.md) |
| `install/03_palm_meteo.sh` | PALM-meteo with KlimaCheck patch and venv | `bash install/03_palm_meteo.sh` | ibid. |
| `install/beispiel.py` | Create a synthetic test project or a copy of the KlimaCheck schoolyard | `python3 install/beispiel.py --help` | [Initial installation](../install/README.en.md#first-installation-on-a-single-machine) |
| `install/rauchtest.sh` | Generate a PALM case and report for the example project | `bash install/pruefen.sh --rauchtest` | [Initial installation](../install/README.en.md#first-installation-on-a-single-machine) |
| `install/04_klimacheck.sh` | KlimaCheck venv and environment file (also useful with an existing PALM installation) | `bash install/04_klimacheck.sh` (`KC_KERNE=4` for fewer cores) | ibid. |
| `install/pruefen.sh` | Check installation of the configured role. With `--installation`, check only components and base folders; without an extra option, `gesamt` also checks the data manifest and tests. | `bash install/pruefen.sh` (for `gesamt` with `--rauchtest` also recalculate example project and generate report) | ibid. |
| `install/knoten_starten.sh` | Start a configured web or compute node. Loads the local environment file and checks shared storage. | `bash install/knoten_starten.sh web` or `bash install/knoten_starten.sh rechner` (optional `--einmal` on the compute node) | ibid. |
| `install/konfiguration.py` | Check shared paths and set up local environment, PALM and service files; during initial setup, creates an empty access file in access model 3 if none exists | – (from the installation scripts) | ibid. |
| `install/daten_packen.sh` | Pack the data folder (projects, shared data, old storage, git history) for another machine | `bash install/daten_packen.sh` | ibid. |
| `install/daten_umziehen.sh` | Move data folder `KC_DATEN` to a new location and rewrite the environment file; aborts if a batch is running | `bash install/daten_umziehen.sh /datadisk/klimacheck_daten` | ibid., [Storage](ablage.en.md) |
| `install/lib.sh` | Shared defaults of the installation scripts (do not invoke directly) | – | ibid. |
| `scripts/venv_anlegen.sh` | Create or supplement only the KlimaCheck venv; skipped if requirements lists are unchanged | `bash scripts/venv_anlegen.sh --test` | [Software state](../STATE.md#software) |

## 2. Site data

One entry point for all sites; the site folder contains only data and configuration, and `land` in
its `standort.json` selects the state adapter ([site/README.md](../site/README.en.md)). For projects,
the site folder is `<KC_DATEN>/projekte/<projekt>/eingaben`; `laden`, `hof`, `modellkarte`
and `basis` then use `site/projekt.sh` ([Storage](ablage.en.md)).

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `scripts/steinmuehle_ist_flaechen.py` | Correct the five marked current-state areas in palm_steinmuehle_ist: 1/2 sand surface retaining loam subsoil, 3/4/5 building parts with the connection values. Without a switch, only a read-only plan; execution backs up replaced files under KC_DATEN/.sicherung/, adds provenance and the project manifest. Built cases remain unchanged. | `$PY -B scripts/steinmuehle_ist_flaechen.py --daten <KC_DATEN>`; to adopt, additionally `--ausfuehren` | [Decision](../DECISIONS.md#ist-flächen-der-palm-steinmühle-berichtigen-30122026) · [Test](../core/tests/test_steinmuehle_ist_flaechen.py) |
| `site/standort.sh` | Load data, enter the yard, material map, export site package | `site/standort.sh site/helios-autoimport info`, `… laden`, `… laden --mitte X Y --fenster 600`, `… hof`, `… export` (Projects: `site/projekt.sh <projekt> laden`) | [site/README.md](../site/README.en.md) |
| `site/gemeinsam/scripts/land_nrw.py` | NRW state adapter: LoD2 tiles, ALKIS, OSM, optional tree inventory | via `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--ohne-baeume`, `--force-lod2`) | ibid. |
| `site/gemeinsam/scripts/land_he.py` | Hesse state adapter: INSPIRE WFS buildings, ALKIS, OSM | via `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--force-lod2`) | Steinmühle (`site/steinmuehle-autoimport/README.md`, in the private repository only) |
| `site/gemeinsam/scripts/laender.py` | Read state source recipes (`site/gemeinsam/laender/*.json`); adapters obtain addresses, feature type and tile pattern here (module) | – | [site/README.md](../site/README.en.md) |
| `site/gemeinsam/scripts/laender_pruefen.py` | Check source recipes live: capabilities (title, feature type, layers, licence attribute), download directories (`index.json`, tile pattern); exit code 1 on deviation. Runs on your own machine | `$PY site/gemeinsam/scripts/laender_pruefen.py [he nrw] [--json bericht.json]` | ibid. |
| `site/gemeinsam/scripts/quellen.py` | Shared retrieval: HTTP, OSM, ALKIS WFS, status (module) | – | [site/README.md](../site/README.en.md) |
| `site/gemeinsam/scripts/wfs_abruf.py` | WFS 2.0 hit counting, page checking and detection of incomplete responses (module) | – | [OpenData retrieval](opendata-abruf.en.md) |
| `site/gemeinsam/scripts/abruf_fortschritt.py` | Byte progress for HTTP response blocks during OpenData import (module) | – | [OpenData retrieval](opendata-abruf.en.md) |
| `site/gemeinsam/scripts/texte.py` | Site script output through the language module in the run's language (`KC_SPRACHE`) (module) | – | [Language module plan](i18n/sprachmodul-plan.md) |
| `site/gemeinsam/scripts/dgm1.py` | Retrieve DGM1 via WCS in Hesse and tiles in NRW, align and check it (module) | – | [OpenData retrieval](opendata-abruf.en.md) |
| `site/gemeinsam/scripts/koeln_baumkataster.py` | Retrieve the official Cologne WFS and adopt tree points with provenance into mapping (module) | – | [OpenData retrieval](opendata-abruf.en.md) |
| `web/klimacheck_web/opendata.py` | Control OpenData retrieval and package construction on the web, provide provenance and source objects for the map (module) | – | [OpenData retrieval](opendata-abruf.en.md) |
| `web/klimacheck_web/vektorvorlagen.py` | Check and archive GeoPackage templates and crop their vector layers to the evaluation core (module) | – | [GeoPackage in the map window](opendata-abruf.en.md#geopackage-in-the-map-window) |
| `web/klimacheck_web/anmeldestatistik.py` | Count login attempts per minute and write an aggregate entry without address or login to the action log (module) | – | [Network operation](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `web/klimacheck_web/zugriffsprotokoll.py` | Redirect the web server access log to a separate file, rotate daily and delete after 14 days (module) | – | [Network operation](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `web/klimacheck_web/loeschlauf.py` | Enforce retention periods at startup and daily: action log, visit history, access log, backups; entry with counts only (module); `zaehlen` counts beforehand without changing anything | `PYTHONPATH=web python3 -B -m klimacheck_web.loeschlauf zaehlen DATEI` | [Network operation](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `web/klimacheck_web/sicherungen.py` | Create backups with personal data in `sicherungen/` beside the file (`<UTC>-<anlass>/` with SHA256SUMS), delete after 30 days (cleanup), collect old copies (module, standard library only) | – | [Network operation](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `site/gemeinsam/scripts/standort_mitte.py` | Write centre and window to `standort.json` (adapter module) | – | ibid. |
| `site/gemeinsam/scripts/hof_eintragen.py` | Yard boundary (GeoJSON) into layer `campus_edit` | `site/standort.sh <ordner> hof` | ibid. |
| `site/gemeinsam/scripts/standortpaket_exportieren.py` | Mapping → site package for web and PALM | `site/standort.sh <ordner> export` (= `--ziel $KC_PAKETE/<name> --kern-ebene campus_edit --rand 100`) | ibid., [spec/standortpaket.md](../spec/standortpaket.en.md) |
| `site/gemeinsam/scripts/modellkarte_aktualisieren.py` | Effective ground material map from the QGIS layers | `site/standort.sh <ordner> modellkarte` (also runs during loading and export) | ibid. |
| `site/gemeinsam/scripts/qualitaetskontrolle.py` | Older entry point: model map, standard and test areas, report | `KC_SITE_ROOT=<ordner> $PY site/gemeinsam/scripts/qualitaetskontrolle.py` | ibid. |
| `site/gemeinsam/scripts/gpkg_anlegen.py` | Empty mapping GeoPackage (loading does this itself) | `KC_SITE_ROOT=<ordner> $PY site/gemeinsam/scripts/gpkg_anlegen.py` | ibid. |
| `site/gemeinsam/scripts/import_referenzen.py` | Reference layers into the GeoPackage, import area (module) | – | ibid. |
| `site/gemeinsam/scripts/standort_konfig.py` | Read `standort.json` from the site folder (`KC_SITE_ROOT`) (module) | – | ibid. |
| `site/gemeinsam/scripts/hessen_wfs.py` | Retrieve and read Hesse INSPIRE WFS (module; from the pilot import) | – | ibid. |
| `site/gemeinsam/scripts/nrw_lod2/nrw_tile_download.py`, `citygml_batch.py`, `citygml_import.py` | Download and read NRW LoD2 tiles (NRW adapter modules) | – | ibid. |
| `site/gemeinsam/scripts/standort_bauen.py` | Build site package from a project's site recipe (`<KC_DATEN>/projekte/<projekt>/basis/standort.json`, [Storage](ablage.en.md)), only source `download` (export from `eingaben/`; other sources abort, ENVI-met removal, 22 December 2026): check inputs, checksums, old package to `.sicherung/`, swap only after complete writing; `--trocken` shows changes | `$PY site/gemeinsam/scripts/standort_bauen.py <KC_DATEN>/projekte/opendata_steinmuehle/basis/standort.json [--trocken]` (usually via `site/projekt.sh <projekt> basis`) | [Storage](ablage.en.md) |
| `site/gemeinsam/scripts/demo_szenarien.py` | Create demonstration case scenarios (study C, software article) in `opendata_steinmuehle` and enter them in `projekt.json`: synthetic measures, one variant per kind (`dc_entsiegelung` … `dc_aufstockung`) and combined variant `dc_alle`; `varianten` contains only calculated variants (`dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle`), the others serve input testing; measures are checked with `szenario.pruefe_massnahme`, existing scenarios are retained | `$PY site/gemeinsam/scripts/demo_szenarien.py [--projekt opendata_steinmuehle] [--ersetzen] [--trocken]` | Publication strategy (internal archive), [Studies](studien.md) |
| `site/gemeinsam/scripts/meteo_richtungen.py` | Create meteo profiles of an ideal study per inflow direction (hot day with custom Tmax, wind, direction increment) and optionally enter them as climate conditions in `projekt.json` | `$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt <projekt> [--trocken]` | [Studies](studien.md) |
| `site/gemeinsam/scripts/antrieb_bauen.py` | Forcing from a forcing recipe (`<KC_DATEN>/projekte/<projekt>/klima/<rezept>.json`, per station and period, with `standort`, `station_lage`, `messhoehen_m`): station export + DWD radiation and pressure → log and KlimaCheck JSON, model time fixed to CET (UTC+1); checksums, `HERKUNFT.md` with distance from the DWD station to the station location, old result to `.sicherung/`; `--trocken` builds in a temporary folder | `$PY site/gemeinsam/scripts/antrieb_bauen.py <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json [--holen] [--trocken]` | [Forcing routes](palm/antrieb-wege.en.md#43-own-measurements) |
| `site/projekt.sh` | Entry point for projects: loads the environment file (`KC_DATEN`, venv) and calls `projekt.py`; lists projects if none specified. Open data (source download): `laden`, `hof`, `modellkarte` via `site/standort.sh` with `eingaben/` as site folder | `site/projekt.sh opendata_steinmuehle laden`, `site/projekt.sh opendata_steinmuehle basis`, `site/projekt.sh liebig faelle --trocken` | [Storage](ablage.en.md) |
| `site/projekt_neu.sh` | Recalculate a project unattended: waits until no PALM run or batch is running, rebuilds the base model, writes the manifest, deletes the old batch, recreates cases and starts them; log `$KC_PALM_ARBEIT/projekt_neu_<projekt>.log` | `nohup site/projekt_neu.sh steinmuehle --klima messung_20260627 > /dev/null 2>&1 &` | [Storage](ablage.en.md) |
| `site/gemeinsam/scripts/projekt.py` | Project runner: base (model_base), variants (model_adapted), climate conditions and calculation profiles (`site/gemeinsam/rechenprofile.json`) of a project; `status` shows cases and comparisons, `faelle` creates the batch | `$PY site/gemeinsam/scripts/projekt.py liebig status`, `$PY site/gemeinsam/scripts/projekt.py liebig faelle [--trocken]` | [Storage](ablage.en.md) |
| `site/gemeinsam/scripts/daten_manifest.py` | Version the data folder: write `.gitignore`, write and check checksums of large files per project, `gemeinsam/` and old package in `MANIFEST.sha256` | `$PY site/gemeinsam/scripts/daten_manifest.py gitignore`, `$PY site/gemeinsam/scripts/daten_manifest.py schreiben`, `$PY site/gemeinsam/scripts/daten_manifest.py pruefen` | [Storage](ablage.en.md) |
| `site/gemeinsam/scripts/daten.py` | Data folder root (`KC_DATEN`), project and shared paths, checksum key `daten:` (module) | – | [Storage](ablage.en.md) |
| `site/gemeinsam/scripts/try_holen.py` | Fetch DWD test reference years (TRY 2017) for a location using your own account in the climate advisory module: requests username, password (not saved) and both consents, selects the 1-km cell, downloads the ZIP and stores it under `gemeinsam/klima/try/<kachel>/` with `HERKUNFT.md`; `--zip` stores a ZIP downloaded in the browser | `$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> [--trocken]`; `… --zip <datei.zip> [--lage …]` | [Forcing: routes, requirements, adapters](palm/antrieb-wege.en.md), section 7 |
| `site/gemeinsam/scripts/hostrada_holen.py` | Mirror HOSTRADA monthly files (DWD OpenData, hourly 1-km rasters) unchanged for a month range and parameters to `<KC_DATEN>/gemeinsam/klima/hostrada/<parameterverzeichnis>/`: `wget -c` with retries, download log and `SHA256SUMS` in folder `hostrada/`; existing files with checksums are skipped; aborts if a month is missing on the server | `$PY site/gemeinsam/scripts/hostrada_holen.py --von JJJJ-MM --bis JJJJ-MM [--parameter tas rsds …] [--trocken]` | [Forcing: routes, requirements, adapters](palm/antrieb-wege.en.md), section 8 |
| `site/gemeinsam/scripts/reihe_bauen.py` | Measurement series (forcing for PALM, format as in `antrieb_bauen.py`) from a DWD test reference year (`try`, time reference according to TRY manual), a manually prepared hourly CSV (`csv`; Ecowitt, Weather Underground, logger; requires `HERKUNFT.md` beside the CSV) or the local HOSTRADA mirror for a 1-km cell (`hostrada`; radiation derived, conversions in `HERKUNFT.md`); `zuordnen` adds site, station location and measurement heights to a custom measurement series (required before use in a case); result `<projekt>/klima/<name>/` appears under measurement series in the interface; `--ganz` builds the complete series (whole year), from which each case crops its day (calendar in the interface); `periode` creates or deletes period markers for a complete series (`<name>_perioden.json`, log remains unchanged); TRY and CSV calculation rules in `klimacheck_core.reihen_import`, identical to interface upload; CSV global and diffuse radiation from −4 W/m², calculation uses limited values (measured value retained), deviations in `HERKUNFT.md` and output; CSV with comma or semicolon (German Excel, decimal comma, `TT.MM.JJJJ HH:MM`, Windows-1252), case-insensitive column names, unknown columns only with `--nicht-verwenden <spalte,…>`, time reference `--zeitbezug mittel_um\|mittel_davor\|mittel_danach` (default `mittel_um`, noted in `HERKUNFT.md`), pressure gaps filled linearly, without `p_hpa` 1000 hPa; fixed direction (`--richtung`) only if the CSV has wind but no direction | `$PY site/gemeinsam/scripts/reihe_bauen.py try <TRY….dat> --von MM-TT --bis MM-TT --ziel <KC_DATEN>/projekte/<p>/klima/<name> [--jahr …] [--richtung …] [--trocken]`; `… try <TRY….dat> --ganz --ziel <KC_DATEN>/gemeinsam/klima/try/<zelle>/reihen/<name>`; `… csv <reihe.csv> --ziel … [--zeitbezug mittel_um] [--nicht-verwenden <spalte,…>] [--richtung <grad>] [--standort <p> --lage-wgs84 <breite> <länge>] [--messhoehe wind=8]`; `… hostrada (--zelle <rw> <hw> \| --paket <paket>) --von JJJJ-MM-TT --bis JJJJ-MM-TT [--wind-hoehe <m>] [--direktanteil n] --ziel …` (wind 10 m according to dataset description, direct fraction N × solar elevation as default); `… zuordnen <…_protokoll.json> --standort <p> --lage <rw> <hw> --epsg <code> --angaben "<woher>"`; `… periode <…_protokoll.json> --name <name> --von JJJJ-MM-TT --bis JJJJ-MM-TT [--bemerkung …]` or `--entfernen <name>` | [Forcing: routes, requirements, adapters](palm/antrieb-wege.en.md), sections 4.2, 4.10, 7 and 8 |
| `site/gemeinsam/scripts/station_antrieb.py` | Component of `antrieb_bauen.py`: station export (hourly means) as forcing, optionally `--strahlung`/`--druck` from DWD ZIPs; `--standort` with station location and `--messhoehe` assign the series (required before case use); model time fixed to CET (UTC+1); `--station-utc` (station time relative to UTC) required without a default, `--richtung` required without a default because the station does not measure direction, except when calm throughout (principle W2; provenance “--richtung” as for CSV; missing information aborts with a message in de and en; creu, 24 December 2026); writes only log and `_antrieb.json`; all assumptions in the log | via `antrieb_bauen.py` (recipe fields `station_utc` and `richtung`); individually `$PY site/gemeinsam/scripts/station_antrieb.py <stationsordner> --name <name> --tage <tag …> --ziel <ordner> --station-utc <h> [--richtung <grad>] [--strahlung <zip>] [--druck <zip>]` | [Forcing routes](palm/antrieb-wege.en.md#43-own-measurements) |
| `site/gemeinsam/scripts/dwd_cdc.py` | Read and check DWD CDC 10-minute ZIP (station ID, −999), hourly values (sum → W/m², instantaneous value), provenance; command line shows metrics and writes extracts | `$PY site/gemeinsam/scripts/dwd_cdc.py <KC_DATEN>/gemeinsam/dwd/01639/10minutenwerte_SOLAR_01639_akt.zip --von 2026-06-26 --bis 2026-06-28 [--csv auszug.csv]` | [Forcing routes 4.3](palm/antrieb-wege.en.md#43-own-measurements) |
| `site/gemeinsam/scripts/dwd_holen.py` | Retrieve DWD 10-minute data: choose the nearest station to the recipe's `station_lage` (abort without it) with the period in all products from station lists, download ZIPs (recent/, otherwise historical/), station lists and description PDFs; `herkunft.json` and `HERKUNFT.md` with URL, Last-Modified, sha256, licence. Runs on your machine (my environment cannot reach opendata.dwd.de) | `$PY site/gemeinsam/scripts/dwd_holen.py --rezept <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json` or `$PY site/gemeinsam/scripts/antrieb_bauen.py <rezept> --holen` | [Forcing routes](palm/antrieb-wege.en.md#43-own-measurements) |
| `validation/palm/legacy_standort.py` | Legacy yard v0.8 as a site package | `$PY validation/palm/legacy_standort.py --ziel $KC_DATEN/pakete/legacy_hof` | [Software state](../STATE.md#software) |
| `validation/palm/schulhof_synthetisch.py` | Synthetic schoolyard as static driver | `$PY validation/palm/schulhof_synthetisch.py hof_static.nc --lx 100 --ly 100 --dx 1` | ibid. |

## 3. Simulation

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `web/starten.sh` | Web interface (scenarios, simulation, batch, results); at Research level, “Tools” leads to this list with copyable commands and site recipes; legal notice in the footer | `web/starten.sh`, then `http://127.0.0.1:8008`; `web/starten.sh --name "…" --web "…" --kontakt "…"` writes the legal notice to `~/.config/klimacheck/impressum.json` (`--impressum DATEI` for a different file) | [Quick guide](web/en/kurzanleitung.md), [Guide](web/en/anleitung.md), [Network operation](web/en/netzbetrieb.md) |
| `scripts/netz_watchdog.py` | Measure local web server, tunnel, Internet and public access separately; also log load/RAM/PSI. Observation only by default, explicitly limited service restarts; no PALM signals | `python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/klimacheck-watchdog.json`; role `web` for local checking; `--anwenden` only after service setup | [Watchdog](web/en/netzbetrieb.md#services-and-availability-watchdog) |
| `scripts/dienste.sh` | Shared operation of website, Cloudflare and watchdogs; shutdown order prevents automatic restart, PALM is preserved. Also recognises the previous own web background process | `bash scripts/dienste.sh start`, `stop`, `neustart`, `status`; one-off service installation/adoption: `bash scripts/dienste.sh einrichten` | [Shared commands](web/en/netzbetrieb.md#common-service-commands) |
| `scripts/laptop_schlafen.sh` | Put the local compute laptop into sleep mode for transport | `bash scripts/laptop_schlafen.sh` in the terminal directly on the laptop | [Transport](#pause-simulations-during-transport) |
| `scripts/betriebsstand_pruefen.py` | Production startup block: exit 1 with a message if a tracked file in the production worktree differs from the commit or the state cannot be checked; untracked files do not count; writes nothing to `.git`. Runs as `ExecStartPre` in `klimacheck-web.service`, thus also before watchdog restarts | `python3 -B scripts/betriebsstand_pruefen.py ~/dev/klimacheck-main` | [Startup block](web/en/netzbetrieb.md#individual-services) |
| `install/watchdog_einrichten.py` | Prepare a concrete systemd service package or, after path approval, install a root-owned watchdog copy and system/user services; does not start services itself | `python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --vorbereiten /tmp/kc-watchdog-paket`; Installation: `sudo python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --installieren` | [Watchdog setup](web/en/netzbetrieb.md#setup-after-approval) |
| `web/klimacheck_web/batch.py` | Create a batch without the interface (= enqueue cases), enqueue older batches, status, delete | `$PY -m klimacheck_web.batch anlegen batch.json` (in `web/`; then `status <name>`, `liste`, `starten <name>` only for older batches never started, `loeschen <name>`: batch folder, queue entries and case folders never built) | [Run management](laufverwaltung.en.md), [Guide](web/en/anleitung.md), section Batch |
| `web/klimacheck_web/warteschlange.py` | Simulation run queue: view, read log, enqueue, remove, cancel, prioritise, pause, checkpoint LES and resume from checkpoint, process without a web server | `$PY -m klimacheck_web.warteschlange liste` (in `web/`; `protokoll [<fall>] [-n 50]`, `einreihen\|entfernen\|abbrechen\|vorn <fall>`, `anhalten\|fortsetzen\|sichern\|weiterrechnen <fall>`, `abarbeiten`; each with `--sprache de\|en`) | [Run management](laufverwaltung.en.md) |
| `web/klimacheck_web/programmstand.py` | Web server and queue program state against checkout files (source checksum, `git describe`); the worker writes `warteschlange/abarbeiter.json`, admins see what needs restarting in run management (module, creu, 29 December 2026) | `GET /api/admin/programmstand` | [Run management](laufverwaltung.en.md#program-state-of-web-server-and-queue) |
| `web/klimacheck_web/palmteile.py` | Calculate LES in parts with checkpoints (the queue starts it itself; manual use only for troubleshooting) | `$PY -m klimacheck_web.palmteile <fall> --job <job> --palm-arbeit <ordner> --palmrun <palmrun> --optionen "<palmrun-Optionen>" [--fortsetzen] [--sicherung-verwerfen] [--minuten 60]` | [Run management](laufverwaltung.en.md#save-points-les-in-parts) |
| `validation/palm/les_tag/fall_bauen.py` | Build a PALM case (static and dynamic driver, namelist). The UTC offset follows from the package time zone and day; a different `--utc-versatz` is rejected; without `--paket`, `--utc-versatz` is required. `--richtung-fall` sets a fixed direction only if the series has none and computational wind is above 0 | `$PY validation/palm/les_tag/fall_bauen.py --paket $KC_DATEN/pakete/legacy_hof --jobs ~/dev/_palm_runs/JOBS --fall kc_test --puffer 5 --sonne-ab 30` (further options: `--szenario`, `--modus oberflaeche`, `--antrieb`, `--antrieb-reihe <protokoll.json>`, `--richtung-fall <grad>`, `--utc-versatz <h>`, `--kontext`, `--ohne-transpiration`, `--minuten`, `--ensemble`) | [Method](palm/methode-les-tagesgang.en.md) |
| `scripts/palm_liebig_zusammenfuehren.py` | Adopt current independent Liebig plans as checked measure scenarios into the existing current-state project; retain base package, edits and history | `$PY scripts/palm_liebig_zusammenfuehren.py --daten <KC_DATEN> --vorbereiten <neue_lieferung>`; adopt with `--uebernehmen <lieferung>` | [Consolidation](palm/palm-liebig-zusammenfuehrung-2026-12-11.md) |
| `scripts/palm_liebig_neuaufbau.py` | Rebuild PALM Liebig (decisions, 13 December 2026): new current state from PALM current state and `ist_sym_v1`, existing trees from the correction table, hedges as `hecke_neu` (Pocock et al. 2010) from package mask and height with `klimacheck_core.hecken`, bed in trunk cells fid 71/75, variants `liebig_2027`/`liebig_2047` from r_1/r_2, static driver, package check, MANIFEST, change sketch (SVG maps a–e, CSV/Markdown change table); without a switch, only dry run with deletion list; `--ausfuehren` only with its SHA-256, first backs up as tar with SHA-256 per file under `<KC_DATEN>/.sicherung/` (no automatic deletion) | `$PY scripts/palm_liebig_neuaufbau.py --daten <KC_DATEN> --csv <Korrekturtabelle.csv> --zugangsdatei <Zugangsdatei> --plan <neuer Ordner>`; to execute, additionally `--ausfuehren --freigabe <SHA-256>` | [Palm_Liebig](palm/palm-liebig-umsetzung.md) |
| `scripts/palm_liebig_bauen.py` | Build corrected PALM data project from the reconciled PALM package, both scenarios, supplied PDF, tree assignment and shared case grid. Checks resolution, material fields, tree counts and crown fields and creates a SHA-256 manifest. | `$PY -B scripts/palm_liebig_bauen.py --quelle <KC_DATEN>/projekte/liebig --pdf <Lieferung.pdf> --referenz-fall <Fallbeschreibung.json> --ziel <neuer-Pfad>/palm_liebig` | [Palm_Liebig](palm/palm-liebig-umsetzung.md) |
| `scripts/pakete_palm_bodenaufbauten.py` | **Archive tool** (one-off migration on 15 December 2026; not for new packages): migrate the current state of `palm_liebig_ist` to native 8-layer PALM soil structures (`palm:belagaufbau:*`, `palm:soil_pars:*`) from `materialdatenbank.json`, optionally first incorporate a variant into the current state, and rebuild current-state evidence. In addition to substructure, changes surface/soil type (thus PALM pavement parameters such as roughness) and the kind for individual areas (vegetation → pavement), albedo only for asphalt road (0.08, PALM pavement type 2); geometry, plants, reference grid and variants remain. Dry run builds everything in a working folder and states the approval SHA-256; `--ausfuehren` adopts precisely this state, first backs up as `.tar.gz` under `<KC_DATEN>/.sicherung/`, adds `HERKUNFT.md`, writes `MANIFEST.sha256` and, with `--zugangsdatei`, archives the incorporated variant | `$PY -B scripts/pakete_palm_bodenaufbauten.py --daten <KC_DATEN> --arbeit <neuer Ordner> --ist-aus-variante ist_basalt_neu`; execution `--daten <KC_DATEN> --arbeit <derselbe Ordner> --ausfuehren --freigabe <SHA-256> --zugangsdatei <Zugangsdatei>` | [GUI materials](literatur/gui-materialien.en.md) |
| `scripts/gui_materialliste.py` | Generates the human-readable complete GUI material list `docs/literatur/gui-materialien.md` (parameters and sources per material) from `materialdatenbank.json` and catalogue; all numbers, anchors, line ranges and literature keys from the data, SHA-256 of `materialdatenbank.json` and `materialkatalog_v0_1.json` in the header (additional commission K5, 23 December 2026; test `core/tests/test_gui_materialliste.py`); overwrites the file, therefore execute only on explicit instruction from the project lead | `PYTHONPATH=core:web $PY -B scripts/gui_materialliste.py` (in the repository root), `--ziel <Datei>` writes elsewhere | [GUI material list](literatur/gui-materialien.en.md) |
| `scripts/fall_ableiten.py` | Derive a new case from the frozen recipe of a built case (e.g. radiation run for an LES); checks input checksums, changes only case identifier, `--modus` and `--puffer` (buffer factor 0.25–10; if absent, template factor; for an old buffer stage without a factor, default 2.0 with notice and note in metadata; a surface calculation always receives the narrow margin, `--puffer` has no effect there, `fallrezept.puffer_nach_rechenart`) | `$PY scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche` (`--nur-rezept`: do not build) | [Method](palm/methode-les-tagesgang.en.md) |
| `scripts/legacy_hof_randvergleich.py` | Surface calculation boundary comparison at legacy_hof (part 4a-B): recipe A with wind buffer 2, recipe B with narrow margin, otherwise identical. Without a switch, dry run in an empty copy of job storage with full change list; `--anlegen` creates both recipes (only after creu's approval), nothing is built or started; `--auswerten A B` compares computation time and MRT, UTCI and surface temperature by distance from the evaluated area's boundary (0–5, 5–10, 10–20 m, interior) | `PYTHONPATH=core:web $PY scripts/legacy_hof_randvergleich.py` (`--anlegen`, `--auswerten FALL_A FALL_B`, `--json <datei>`) | [DECISIONS](../DECISIONS.md) |
| `scripts/fft_messen.py` | Measure FFT time per point count as PALM calculates it at non-cyclic boundaries (FFTW_REDFT00, FFTW_ESTIMATE, one core); writes `core/klimacheck_core/fft_zeiten.json` for FFT adjustment time estimation; only on an otherwise idle machine | `taskset -c 2 python3 scripts/fft_messen.py` | [Method](palm/methode-les-tagesgang.en.md) |
| `scripts/rechenzeit_eichen.py` | Calibrate time estimation per LES time step (`klimacheck_core.rechenzeit`) against measured runs (time per step without turbulence generator, fft_x and fft_y from `MONITORING`); writes `core/klimacheck_core/rechenzeit_eichung.json` | `$PY scripts/rechenzeit_eichen.py <jobordner> …` | [Method](palm/methode-les-tagesgang.en.md) |
| `validation/palm/les_tag/strahlung_einfuegen.py` | Insert measured radiation (`<fall>_strahlung.json` from `fall_bauen.py --antrieb-reihe`) into the dynamic driver after `pmeteo`, for `radiation_scheme = 'external'`; checks coverage; the batch runner invokes it itself | `python3 validation/palm/les_tag/strahlung_einfuegen.py <job>/INPUT/<fall>_dynamic <job>/<fall>_strahlung.json` (PALM-meteo-venv) | [Method, 4.5](palm/methode-les-tagesgang.en.md) |
| PALM-meteo, `palmrun` | Calculate the case (web and batch write this themselves) | `$KC_PMETEO_VENV/bin/pmeteo -c ~/dev/_palm_runs/JOBS/kc_test/kc_test.yaml` and `cd ~/dev/_palm_runs && palmrun -r kc_test $KC_PALMRUN_OPTIONEN` | [Software state](../STATE.md#software), section 4 |
| `validation/palm/burntest_f.py` | Burntest F checks KlimaCheck itself: `eingaben` (F1 input fidelity, F3 identical when built twice; builds without PALM in a temporary folder), `auswertung` (F2: NetCDF against maps and GeoTIFF), `rauschen` (F4: LES with another random sequence); reports under `validation/ergebnisse/<datum>_burntest_f/` | `$PY validation/palm/burntest_f.py eingaben <projekt> --szenario <variante> --klima <klima>`, `… auswertung <fall>`, `… rauschen <fall_a> <fall_b> [<fall_c>]` | [Studies](studien.md), Study C |
| `validation/palm/kerne_test.sh` | How many PALM processes are worthwhile? The same short LES case (12:00, default 5 min) sequentially with 8, 16 … processes; wall time, spin-up, LES per minute; aborts if PALM is already computing | `bash validation/palm/kerne_test.sh steinmuehle` (`KERNE="8 16"`, `MINUTEN=5`, `WASSER=<°C>`); result `$KC_PALM_ARBEIT/KERNTEST/` | [Working state](../STATE.md) |
| `validation/palm/restart_test.sh` | Does PALM restart work? Short LES case (12:00, 1 h surface spin-up, default 2 min) with restart output, followed by continuation from restart data for the same duration; wall times, restart data size, output files of both parts with time axes | `bash validation/palm/restart_test.sh humf` (`KERNE=4`, `MINUTEN=2`, `VORLAUF_H=1`); result `$KC_PALM_ARBEIT/RESTARTTEST/` | [Working state](../STATE.md) |
| `validation/palm/wiederanlauf_test.py` | Isolated real PALM short test: example_cbl, save after 60 model seconds, forcibly terminate its own processes and automatically continue through the queue; private web server on port 8011, all test data/source copies under /tmp | `$PY validation/palm/wiederanlauf_test.py` (`--vorbereiten`: prepare files only) | [Recovery](laufverwaltung.en.md#resuming-after-a-system-restart) |
| `validation/palm/ausgabe_test.sh`, `ausgabe_test.py` | Which PALM outputs does PALM accept with our LES configuration, and how large do they become? Short LES case with the output catalogue (`core/klimacheck_core/palm_ausgabe.py`, selection `standard` or `all`); rejected quantities are noted with PALM message, removed and restarted; storage per quantity | `bash validation/palm/ausgabe_test.sh humf standard` (or `all`; optional `SZENARIO=<variante>`, `KOMPRESSION=1`, `KERNE=4`, `MINUTEN=2`, `VORLAUF_H=1`, LES window `VON=12`, `BIS=13` local time); result `$KC_PALM_ARBEIT/AUSGABETEST/` | [Working state](../STATE.md) |
| `validation/palm/burntest/burntest.py` | Burntest: robustness, noise, sensitivity | `$PY validation/palm/burntest/burntest.py plan`, `… laufen --stufen A`, `… status` | [Burntest](palm/burntest.md) |
| `validation/palm/burntest/stufe_d.sh` | Burntest stage D: without an option, only the trial (wind 180°); with `--rest`, the remainder once both trial LES runs are finished; waits for other burntests | `nohup bash validation/palm/burntest/stufe_d.sh > /dev/null 2>&1 &`, `… stufe_d.sh --rest` | [Burntest](palm/burntest.md) |
| `validation/palm/burntest/auswerten.py` | Burntest report | `$PY validation/palm/burntest/auswerten.py` | ibid. |
| `validation/palm/burntest/matrix.py` | Burntest run matrix (module) | `$PY validation/palm/burntest/matrix.py` shows the plan | ibid. |

## 4. Diagnostics and evaluation

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `validation/palm/les_tag/ausgabe_retten.sh` | Recover output of an aborted run: xy sections from `PLOT2D_XY_*` to NetCDF using PALM's `combine_plot_fields.x`, copy to `OUTPUT/` | `bash validation/palm/les_tag/ausgabe_retten.sh <fall>` | [Guide](web/en/anleitung.md), section 10 |
| `core/klimacheck_core/zuschnitt.py` | Crop PALM grid outputs (`_3d`, `_av_3d`, `_xy`, `_av_xy`, `_masked`) of a finished case to core + frame (`≤ 10 m`) and height `relief + 3 · h_max`, compress as NetCDF4-classic (`zlib` level 4) and document in `<fall>_ausgabe.json` with R1 boundary/buffer diagnostics and `rtm_rad_inswdir_up` domain maximum; only compress surface, profile and time series files (`_surf`, `_av_surf`, `_topo_surf`, `_pr`, `_ts`). Runs automatically after each successful run (`batch.lauf_block`, before `FERTIG`); manual use for old runs or measurements (`<fall>_kern.npy` remains unchanged; with `--ziel-ordner`, dry test without overwriting) | `PYTHONPATH=core .venv/bin/python -m klimacheck_core.zuschnitt <jobordner> [--ziel-ordner <kopie>]` | [ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md) |
| `validation/palm/les_tag/treiber_pruefen.py` | Check dynamic driver for NaN, Inf, extreme values | `$PY validation/palm/les_tag/treiber_pruefen.py ~/dev/_palm_runs/JOBS/<fall>/INPUT/<fall>_dynamic` | [Method](palm/methode-les-tagesgang.en.md) |
| `validation/palm/usm_bisektion.py` | Narrow down a building model crash: case variants (control, no green roof, no glass roof, both, no custom building parameters) with shortened spin-up; outputs palmrun commands, calculates nothing | `$PY validation/palm/usm_bisektion.py <fall>` | [Method](palm/methode-les-tagesgang.en.md) |
| `validation/palm/gebaeude_pruefen.py` | Check building parameters of a static driver: fill and non-finite values with a set fraction, fraction sums, surfaces with wall fraction 0, wall layer time step limit against the USM step (trigger: Liebig crash in `urban_surface_mod.f90:5097`) | `$PY validation/palm/gebaeude_pruefen.py ~/dev/_palm_runs/JOBS/<fall>/INPUT/<fall>_static [<vergleich>_static]` | [Method](palm/methode-les-tagesgang.en.md) |
| `validation/palm/les_tag/nan_pruefen.py` | NaN and extreme values per output time of an xy file | `$PY validation/palm/les_tag/nan_pruefen.py <datei_xy.nc>` | ibid. |
| `validation/palm/static_vergleich.py` | Compare two static drivers | `$PY validation/palm/static_vergleich.py A_static B_static` | ibid. |
| `scripts/kennung.py` | Run parameters from its name or identifier (creu, 29 December 2026), same rows as the interface's “Parameters” button and `<fall>_kennung.txt`; with a second run, differing calculation parameters (first → second). Source: recipe in the run folder, otherwise storage, otherwise registry `<KC_DATEN>/laufkennungen/`. Writes nothing. | `PYTHONPATH=core:web python3 scripts/kennung.py <lauf> [<zweiter>]` | [Storage](ablage.en.md) |
| `web/klimacheck_web/ablegen.py` | Store finished case results once in the data folder (layer 2): report, case information, PALM namelist, scenario package, analysis package (export), `ablage.json` with checksums; with `--git`, only this folder into data git. Runs automatically after every completed run | `cd web && ../.venv/bin/python -m klimacheck_web.ablegen <fall> --git`, to complete later `… --batch <name> --git` (repeatable), `… --projekt <id> --git` or `… --alle --git` | [Storage](ablage.en.md#three-layers-inputs-results-and-raw-output) |
| `site/gemeinsam/scripts/faelle_entfernen.py` | Permanently remove cases: job folder, working folder in `tmp/`, stored results (recorded as deleted in data git), finished batches without cases; `--tmp-verwaist` cleans `tmp/` without a running case. Running cases and cases of queued batches are always retained. Without `--ausfuehren`, display only | `python3 site/gemeinsam/scripts/faelle_entfernen.py <fall> …`, then with `--ausfuehren`; `… --tmp-verwaist --ausfuehren` | [Storage](ablage.en.md#three-layers-inputs-results-and-raw-output) |
| `site/gemeinsam/scripts/lauf_paket.py` | Hand over raw case output as tar and check it at the recipient against run report checksums (layer 3; standard library only) | `python3 site/gemeinsam/scripts/lauf_paket.py packen ~/dev/_palm_runs/JOBS/<fall>`, `python3 lauf_paket.py pruefen <entpackter_ordner>` | ibid. |
| `scp` | Copy a complete finished case, including recipe, inputs, outputs and status, from the source computer into the destination instance’s KC_JOBS; preserve identifiers | `scp -rp /QUELL-JOBS/FALL BENUTZER@ZIELRECHNER:/ZIEL-JOBS/` | [Admin help](web/en/adminhilfe.md#copy-a-complete-finished-case-with-scp) |
| `web/klimacheck_web/projektkopie.py` | Download and import an independent ZIP project copy with its base model and all scenarios, without matching domains or including simulation results | Interface: Download project copy / Import project copy | [Guide](web/en/anleitung.md#project-copy-with-base-model-and-all-scenarios) |
| `web/klimacheck_web/bericht.py` | Run or comparison report (HTML, JSON, `.sha256`) of a case, once, never overwritten: fact sheet, PALM adjustments, scenario, forcing, PALM namelist and header, computation time, metrics in the study area per output time (UTCI with classes, T_mrt, air, wind, surface), checksums of all run files; also inputs and provenance, material foundations and outputs (`laufmappe.py`). Comparison reports are bilingual (`.de.html`, `.en.html`). Metrics require netCDF4 | `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>`, `… <basis_lauf> --vergleich <szenario_lauf>` for base run − scenario run, second version for older runs `… <fall>\|alle --fassung2` | [Evaluation](auswertung-konzept.en.md#2-run-and-comparison-report) |
| `web/klimacheck_web/run_report.py` | Single-run report 1.1 for an existing job directory. Checked JSON, HTML in DE and EN and SHA-256 manifest. Metrics with documented time reference and run sheet with inputs, materials and outputs | `PYTHONPATH=web python3 -m klimacheck_web.run_report <fall>` (optional `--output-dir <ziel>`); Tests `python3 -m unittest web.tests.test_run_report` | [Report contract](../spec/run-report.en.md) |
| `web/klimacheck_web/rechenknoten.py` | Accept signed individual starts, execute with local calculation configuration and write status in shared storage | `KC_ROLLE=rechner PYTHONPATH=core:web python3 -m klimacheck_web.rechenknoten` (optional `--einmal`) | [Separate individual start](verteilter-betrieb.en.md#first-vertical-slice-individual-start) |
| `web/klimacheck_web/report_data.py` | Single-run report data model; rewrites JSON schema from the model | `PYTHONPATH=web python3 -m klimacheck_web.report_data --write-schema` | [Report contract](../spec/run-report.en.md) |
| `web/klimacheck_web/report_sheet.py` | Single-run report run sheet: collects information once and generates German and English versions from it (module; called by `run_report.py`) | via `… -m klimacheck_web.run_report`; check `python3 -m unittest discover -s web/tests -p test_run_report*.py` | [Report contract](../spec/run-report.en.md#run-sheet) |
| `scripts/erfassung_pruefen.py` | Entry rules (creu, 28 December 2026) for all projects and scenarios of a data root, read-only, with the same check as during saving (`standort.erfassungsbefunde`): per model and scenario, tree, location, surface with `pavement_type` and class, finding; scenarios only with findings not already in the current state; scenarios that fail to load as findings; CSV only outside the data root | `KC_PALM_CSD=<palm_csd> python3 scripts/erfassung_pruefen.py --daten <KC_DATEN> [--csv <Datei>]` | [Site package](../spec/standortpaket.en.md#erfassungsregeln) |
| `scripts/stammzellen_oeffnen.py` | Open trunk cells of existing trees on sealed pavement in palm_steinmuehle_ist (part B3, creu, 28 December 2026): tree retained, cell under trunk receives an existing open soil from the package (proposal 105 “open loam”); without a switch, only plan with SHA-256 (number, identifier, genus, location, cell, old and new soil); `--ausfuehren --freigabe <SHA-256>` backs up `boden_code.tif` and `paket.json` under `<KC_DATEN>/.sicherung/`, changes only these cells and records this in `paket.json` (`quellen`) | `python3 scripts/stammzellen_oeffnen.py --daten <KC_DATEN> [--material 105]`; to execute, additionally `--ausfuehren --freigabe <SHA-256>` | [Site package](../spec/standortpaket.en.md#erfassungsregeln); Raster and note are prepared first and then replaced together; on error, the old state remains (C1, `scripts/paket_ersetzen.py`) |
| `scripts/stammzelle_merkmal_setzen.py` | Set attribute `"stammzelle": "offen"` on package material 111 “permeable parking pavement” in palm_liebig_v2 (C4, creu, 28 December 2026), only this project; palm_liebig_ist remains; without a switch, only plan with SHA-256 (material, old and new value, violations before and after, trees whose violation disappears); `--ausfuehren --freigabe <SHA-256>` backs up materialien.json and paket.json under `<KC_DATEN>/.sicherung/`, replaces both together and records the change in paket.json under `quellen`; driver fields unchanged |
| `scripts/paket_ersetzen.py` | Helper module for package changes (C1, C4, creu, 28 December 2026): prepare new contents as neighbouring files, back up old files, then replace all using `os.replace`; on error, replaced files are restored from backup; JSON format (indentation, line ending) is preserved |
| `scripts/einzelbericht_nachrechnen.py` | Single-run report acceptance: cell count and mean per reported model time independently from raw NetCDF data (tsurf, bio_mrt, ta2m, Θ, wind; not UTCI) | `python3 scripts/einzelbericht_nachrechnen.py <bericht.json> <jobordner>` | [Report contract](../spec/run-report.en.md) |
| `scripts/vorlauf_luft_vergleich.py` | PALM spin-up air (`time_integration_spinup.f90:269–277`, `antrieb.vorlauf_luft`) for “extreme”, “wettergang” and the old assignment ((Tmin+Tmax)/2, (Tmax−Tmin)/2 of the run day) against spin-up hourly values: mean deviation, deviation at spin-up end, mean of last 6 h, greatest deviation with local time; table or JSON, read-only. Shows deviation of prescribed air, not the surface error at calculation start | `.venv/bin/python -B scripts/vorlauf_luft_vergleich.py --fall $KC_DATEN/0.2/jobs/<fall> --vorlaufende 2015-07-10T00:00` (case measurement series), `.venv/bin/python -B scripts/vorlauf_luft_vergleich.py --idealtag heisser_tag --breite <B> --laenge <L> --tag <JJJJ-MM-TT> --vorlaufende <JJJJ-MM-TTTHH:MM>`, `--json` | [Forcing routes 2.5](palm/antrieb-wege.en.md#25-known-deviations-of-runs-before-s0), [DECISIONS S0-4](../DECISIONS.md) |
| `scripts/seitentexte.py` | Layer 1: mark fixed HTML page text for language selection (`data-i18n`, `data-i18n-title`, German text to `de.json`), output missing English text and adopt translations | `python3 scripts/seitentexte.py markieren web/klimacheck_web/static/<seite>.html`; `… fehlend > fehlend.json`; `… fehlend --alle` for the entire catalogue or `… fehlend permission.` for a group; `… uebernehmen uebersetzt.json` | [State and patterns](i18n/i18n-todo.md#schicht-1-stand-und-muster-zum-weitermachen) |
| `web/klimacheck_web/laufmappe.py` | Run report sections: inputs and provenance (site package at run state, measurement series with `HERKUNFT.md`), material foundations (package sets, catalogue materials of measures), outputs (module; called by `bericht.py`) | via `… -m klimacheck_web.bericht <fall>` or `… <fall>\|alle --fassung2`; check `python3 -m unittest discover -s web/tests -p test_laufmappe.py` | [Guide](web/en/anleitung.md) |
| `web/klimacheck_web/laufnotiz.py` | Note per run `<fall>_notiz.md`: purpose, tags, text; human-readable, editable later, outside checksums (module; “Note” button in run list) | **Note** button; check `python3 -m unittest discover -s web/tests -p test_laufnotiz.py` | [Guide](web/en/anleitung.md) |
| `validation/palm/les_tag/vergleich_auswerten.py` | Compare two LES cases in the core | `$PY validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS --a kc_tag_v1 --b kc_tag_v2` | [History](palm/stand-und-naechste-schritte.md), section S6 |
| `validation/palm/les_tag/vergleich_oberflaeche.py` | Surface mode against LES in the core | `$PY validation/palm/les_tag/vergleich_oberflaeche.py --jobs ~/dev/_palm_runs/JOBS --ofl kc_ofl_v1 --tag kc_tag_v1` | ibid. |
| `validation/palm/schattenreichweite.py` | Geometric shadow reach per compass direction as a planning aid for the surrounding ring; own solar position approximation with equation of time, no automatic area selection. An empty time window is explicitly reported. | `$PY validation/palm/schattenreichweite.py --breite 50.77 --laenge 8.76 --hoehe 20` | [Shadow context](palm/schattenkontext.en.md) · [Test](../core/tests/test_schattenreichweite.py) |
| `validation/palm/karte_bodenschnitt.py` | Soil section of a run as maps | `$PY validation/palm/karte_bodenschnitt.py <xy.nc> karte.png --stunden 6 12 15` | [Software state](../STATE.md#software) |
| `validation/palm/cdf_lesen.py` | Read NetCDF without netCDF4 (module) | – | ibid. |
| `web/klimacheck_web/vorschau.py` | Preview running cases: combine xy sections from binary `PLOT2D_XY_*` files in the temporary run folder (module; web interface uses it while there is no NetCDF output) | – | [Guide](web/en/anleitung.md) |
| `web/klimacheck_web/schnitte.py` | XY/XZ/YZ of all stored volume fields of finished LES cases: air, soil, plants and radiation; native grid coordinates, soil depths, horizontal core cropping, no interpolation (module) | Research level, “Selected simulation” → “Spatial section”; read-only API `/api/ergebnis/schnitte/meta` and `/api/ergebnis/schnitt` | [Guide](web/en/anleitung.md#spatial-sections-research) |
| `web/klimacheck_web/plan.py` | Georeferenced plan (GeoTIFF) as a drawing template in “Edit yard”: checks CRS and location, stores it with provenance and checksum in `projekte/<p>/eingaben/planung/`, converts it to the rotated model grid for display; never part of the model (module) | Interface: **Upload plan**; Script: `curl --data-binary @plan.tif "http://localhost:8008/api/plan?standort=liebig&datei=plan.tif"` | [Plan as template](web/en/anleitung.md#use-a-plan-as-a-drawing-guide) |
| `web/klimacheck_web/lieferung.py` | Download per case: state, pack ZIP of stored results (layer 2), raw package (layer 3) in background and serve (module) | Interface: **Download**; Script: `curl -OJ "http://localhost:8008/api/lieferung/ergebnisse?fall=<fall>"`, raw package: `lauf_paket.py packen` | [Storage](ablage.en.md#three-layers-inputs-results-and-raw-output) |
| `web/klimacheck_web/modellexport.py` | Export stored domain as GeoPackage/NetCDF and complete case inputs as NetCDF; hash checking, no loading of current project geometry (module) | **Simulation → saved case recipe → Download domain and model inputs**; `POST /api/modell/export` with `fall` and `art` (`gpkg`, `domain`, `netcdf`) | [Export contract](../spec/modellexport.en.md) |

## 5. Documentation

Material and profile editor: web entry via **Model construction → Materials,
profiles and buildings**. The contract, storage and repeatable check commands are
under [Material editor](../spec/materialeditor.en.md#verification). Additional API check
if thread startup is blocked: `KC_TEST_OHNE_THREADS=1 PYTHONPATH=core:web:web/tests .venv/bin/python -m unittest discover -s web/tests -p test_materialeditor.py`.
The optional dialog test runs with `node web/tests/test_materialeditor_ui.js --browser`.

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `web/klimacheck_web/zugang.py` | Request provenance: recognise tunnel headers (`lokal`), sender for attempt throttling and logging (`absender`); LAN key `KC_ZUGANG` has been removed since 13 December 2026 (module) | Check: `python3 -m unittest web.tests.test_zugang_tunnel` | [Protection behind the tunnel](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `web/klimacheck_web/export.py` | Export simulation for QGIS: GeoTIFF per quantity (band per output time, band name local time), optional difference from a second simulation, QML style with fixed scale per raster, measurement points as GeoPackage with `tagesgang.csv`, `LIESMICH.txt`; also via “Export for QGIS” button (`POST /api/export`) and `site/projekt.sh <projekt> export` | `cd web && ../.venv/bin/python -m klimacheck_web.export <fall> [--vergleich <fall>] [--ziel <ordner>] [--groessen …] [--zeit <index>]` | [Guide](web/en/anleitung.md), section 10 |
| `scripts/palm_katalog_erzeugen.py` | PALM parameter and output catalogue (`core/klimacheck_core/palm_katalog.json`) from a PALM source tree's documentation database: parameters per namelist, output quantities, surface quantities, with PALM version and checksum per source file; no timestamp. Repeat after a PALM update; `--pruefen` reports whether the file matches the source tree | `.venv/bin/python scripts/palm_katalog_erzeugen.py --palm ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6 [--pruefen]` | [ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md) |
| `scripts/palm_patch_erzeugen.py` | Patch of PALM source corrections (`install/patches/palm_25.10.1_klimacheck.patch`) from `palm_quelltext.KORREKTUREN` against unchanged PALM 25.10.1 sources, without timestamps; do not edit manually. Each location exactly once; an already corrected source is rejected. `--pruefen` writes nothing and reports whether the file in the repository matches the code | `PYTHONPATH=core .venv/bin/python scripts/palm_patch_erzeugen.py [--palm ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6] [--pruefen]` | [PALM source corrections](palm/palm-source-corrections.en.md) |
| `scripts/referenz_vergleichen.py` | Compare frozen site after measures against the same existing PALM adapter; JSON to stdout, no model calculation | `.venv/bin/python -B scripts/referenz_vergleichen.py --paket <Paketordner> --dz 1` | [Reference contract](../spec/referenzzustand.md); checks transport parity before case adjustments, not archived run files. External palm_csd access for PALM trees only with corresponding approval |
| `scripts/referenz_ausschneiden.py` | Generate central subset up to 50 × 50 m as a new package with provenance and checksums; existing inputs are preserved | `.venv/bin/python -B scripts/referenz_ausschneiden.py --paket <Quellpaket> --ziel <neuer-Datenordner>`; alternatively `--legacy` instead of `--paket` | [Reference subset](#reference-subset-up-to-50--50-m) |
| `scripts/referenz_export_pruefen.py` | Synthetic domain up to 50 × 50 m: build package case only, compare domain/GeoPackage/NetCDF round trip and existing PALM adapter field by field, report with source/code hashes | `.venv/bin/python -B scripts/referenz_export_pruefen.py --ziel /tmp/klimacheck-exportreferenz`; optional `--kante-m 8` to `50` | [Model export](../spec/modellexport.en.md); no PALM/pmeteo startup, no external plant templates, no time benchmark |
| `scripts/ressourcen_starten.py` | Permit case construction and PALM start on the compute node after checking physical cores and available memory | Internal call from `klimacheck_web.rechenknoten` | [Separate individual start](verteilter-betrieb.en.md#first-vertical-slice-individual-start) |
| `scripts/pipeline_ansehen.py` | Capture the entire job/batch pipeline read-only as JSON | `.venv/bin/python -B scripts/pipeline_ansehen.py --jobs <JOBS> --batches <KC_BATCHES> --palm-arbeit <KC_PALM_ARBEIT>` | [Capture and assessment](pipeline-pruefung.md) |
| `web/klimacheck_web/pipeline.py` | Shared data collection for admin overview and command line; status and purpose without changes to jobs, logs or processes | Admin → Simulations · entire pipeline; `GET /api/admin/pipeline` | [Admin overview](web/en/anleitung.md#simulation-pipeline-in-the-admin-area) |
| `web/klimacheck_web/materialeditor.py` | Revisions and preview of the shared material collection and explicit scenario assignment (module) | via Model construction → Materials, profiles and buildings | [Material editor](../spec/materialeditor.en.md) |
| `web/klimacheck_web/installationsstand.py` | Checks whether KlimaCheck patches from `install/patches` have been applied in PALM-meteo (as in `install/pruefen.sh`); reports missing ones at server startup and in the admin pipeline (module) | – | [Installation](../install/README.en.md) |
| Archive comparison using the same tool | Compare two existing INPUT static drivers field by field/streaming, identify source by SHA-256; JSON to stdout | `.venv/bin/python -B scripts/referenz_vergleichen.py --static-a <INPUT_A_static> --static-b <INPUT_B_static>` | [Liebig finding](homogenisierung.md#ergänzung-tatsächlich-gelesene-liebig-static-driver); separate check of archived inputs, no implicit comparison with a newly resolved scenario |
| `scripts/bib_zusammenfuehren.py` | Prepare additional BibTeX files for `literatur.bib`: duplicates by DOI or title, existing version wins, without abstract; new entries to a working file outside `literatur.bib`, adoption only after checking the original; Biblatex fields and “First name Last name” are converted | `python3 scripts/bib_zusammenfuehren.py a.bib b.bib [--ohne kennung] --schreiben arbeit.bib` | [README](../README.md) |
| `scripts/textliste.py` | Inventory human-readable texts in code (Python, JS, HTML, JSON) as CSV for the language module in 1.1; changes nothing | `python3 scripts/textliste.py --csv docs/i18n/textliste.csv` | [Language module plan](i18n/sprachmodul-plan.md) |
| `scripts/entscheider_zuordnen.py` | Stage 1: collect decision notes read-only in versioned files outside legacy/; distinguish roles, decisions, unclear and generated locations, write proposals for creu/ammo with sentence context as new CSV. No source changes; existing CSV is not overwritten. Stage 2 with `--anwenden <tabelle>` follows only after creu's review and is not yet implemented. | `python3 -B scripts/entscheider_zuordnen.py --csv docs/intern/entscheider-zuordnung-2026-12-23.csv`; self-test: `python3 -B scripts/entscheider_zuordnen.py --selbsttest` | Commission by creu of 23 December 2026, stage 1 |
| `scripts/meldungscodes.py` | Check current message codes and explicitly passed parameters in Python source directly against German and English language catalogues | `python3 scripts/meldungscodes.py --check` | [Language check](i18n/README.md#prüfungen) |
| `scripts/meldungsliste.py` | Inventory server and core messages (AST: use, template with placeholders, function) as CSV; with `--daten`, count templates in stored old data (counts and JSON paths only, no logs or credentials); changes nothing | `python3 scripts/meldungsliste.py --csv docs/i18n/meldungsliste.csv --daten "$KC_DATEN"` | [Message sheet](i18n/sprachmodul-2-meldungen.md) |
| `scripts/sprachmodul_schicht4.py` | Adopts keys and German texts of layer 4 (value lists) from the checked sheet into `web/klimacheck_web/i18n/de.json`; `--check` reports deviations (runs in test `test_sprachmodul`) | `python3 scripts/sprachmodul_schicht4.py --write` | [Layer 4 sheet](i18n/sprachmodul-1-wertelisten.md) |
| `scripts/codeliste.py` | Inventory codes from 1.0 (JSON data keys and key literals in Python code) as CSV for review for English codes in 1.1; changes nothing. Inventory as of 22 November 2026 (ADR 0005), not part of ongoing documentation scripts; an existing CSV is overwritten only with `--ersetzen`, otherwise abort | `python3 scripts/codeliste.py --daten "$KC_DATEN" --csv <neue Datei>.csv` (existing file only with `--ersetzen`) | [ADR 0005](adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md) |
| `scripts/lernpfad_mikroklima_bilder.py` | Draws German and English subject diagrams for “On the trail of microclimate” | `python3 scripts/lernpfad_mikroklima_bilder.py` (Matplotlib) | [Learning path](web/en/unterrichtsprofile.md#microclimate-observations) |
| `scripts/direktanteil_pruefen.py` | Check direct fraction B/(B + D) per class from a TRY file (classes as in `hostrada.direktanteil_tabelle`): cross-validation of even versus odd days for resolutions constant, month, `n` and `n_sonnenhoehe`, each energy-weighted (ΣB/ΣG) and unweighted (mean B/G), RMSE and bias of diffuse radiation, sum check Σ G·(1 − f) against ΣD and class table (hours, both means, spread); read-only | `.venv/bin/python -B scripts/direktanteil_pruefen.py --try $KC_DATEN/gemeinsam/klima/try/<kachel>/TRY2015_<kachel>_Jahr.dat [--json]` | [Forcing routes 8.2](palm/antrieb-wege.en.md#82-series-from-hostrada), [Own physics](palm/eigene-physik.en.md) |
| `scripts/literatur.py` | Generate `literatur.md` from `literatur.bib` | `python3 scripts/literatur.py --write` | [README](../README.md), Maintain documentation |
| `scripts/palm_literatur_katalog.py` | Research PALM publications 2016–2026 through public metadata sources; reproduce checked working catalogue including retrieval gaps; writes only the two catalogue files in `docs/intern/`, no adoption into `literatur.bib` | `python3 -B scripts/palm_literatur_katalog.py --pruefen`; `--selbsttest`; `--abfragen --seitenlimit 1`; `--rendern` | working catalogue in `docs/intern/palm-literatur-2016-2026.md` (internal) |
| `scripts/pruefe_dokumentation.py` | Check identifiers, literature and references | `python3 scripts/pruefe_dokumentation.py` | ibid. |
| `scripts/pruefe_aktualitaet.py` | Check currency of help and documentation (A1 i buttons, A2 field text, A3 buttons in guide, A4 built help pages, A5 references in valid documents, A6 outdated statements, A7 unused catalogue texts); known findings in `scripts/altlasten.json`, new and resolved findings are red; also runs from `pruefe_dokumentation.py` and the web suite; `--schreiben` only with creu's approval | `python3 scripts/pruefe_aktualitaet.py [--liste]` | ibid. |
| `scripts/protokolle_sichern.py` | Back up AI session logs (Codex, Claude Code, Antigravity, exported `codex-session-*.md`/`agy_export*.md`) and organise by project: KlimaCheck to `~/dev/ai-logs/klimacheck`, others to `~/dev/ai-logs/others/<Projektordner>`; copies only, never deletes or overwrites, `MANIFEST.tsv` with SHA-256 | `python3 scripts/protokolle_sichern.py --trocken`, then without `--trocken` | Development traceability |
| `web/hilfe_bauen.py` | Generate user, admin and privacy help from repository sources entirely in memory; reject source changes during generation before writing, preserve unchanged outputs; `--pruefen` compares without writing (code evidence: `web/hilfe_bauen.py:390–468`) | `python3 web/hilfe_bauen.py`; `python3 web/hilfe_bauen.py --pruefen` | [web/README.md](../web/README.md#webhilfe-bauen-und-prüfen) |
| `web/klimacheck_web/sprachmodul.py` | Language module (1.1): text by key from `i18n/<sprache>.json`, German fallback, placeholder grammar (module) | Check: `python3 -m unittest web.tests.test_sprachmodul` | [Language module plan](i18n/sprachmodul-plan.md) |
| `web/klimacheck_web/wertelisten.py` | Language-dependent titles for stable codes in material lists, tools, profile permissions and evaluations (module) | Check: `python3 -m unittest web.tests.test_sprachmodul` | [Layer 4 sheet](i18n/sprachmodul-1-wertelisten.md) |
| `web/klimacheck_web/profile.py` | Teaching profiles: JSON checking, presentation, selection, web permissions and admin login (module; no physics of its own) | **Admin** in the menu bar; Check: `python3 -m unittest discover -s web/tests -p test_profile.py`, `node web/tests/test_profile_ui.js` | [Teaching profiles](web/en/unterrichtsprofile.md) |
| `web/klimacheck_web/unterricht.py` | Check course learning path steps against the same profile and project rules as the interface (module) | **Admin** → Prepare teaching; Check: `python3 -m unittest web.tests.test_profile` | [Teaching profiles](web/en/unterrichtsprofile.md#prepare-a-class) |
| `web/klimacheck_web/beobachtungen.py` | Check and store project-specific practical observations (CSV) and compare at stored PALM cells (tsurf, ta2m) with time gap (module) | Interface: **Observations**; Check: `python3 -m unittest web.tests.test_beobachtungen` | [Teaching profiles](web/en/unterrichtsprofile.md#microclimate-observations) |
| `web/klimacheck_web/benutzer.py` | Access file (`KC_BENUTZER`) in access model 3: reading, atomic writing, creator and run registry, privacy acknowledgement; startup check for `web/starten.sh` (missing file, model 1 or 2: abort with file and notice; model 2 with migration command). Token model 1 has been removed since 13 December 2026 (module) | **Admin → User access**; Check: `python3 -m unittest web.tests.test_ohne_modell1 web.tests.test_zugaenge_regeln` |
| `web/klimacheck_web/zugaenge.py` | Access model 3: login and password (scrypt), project leadership, members, sharing (`geteilt_mit`), variant selection during transition, `geteilte_laeufe`; visibility and write rules for variants and runs, session, admin actions (module; user file `version: 3`) | Check: `cd web && python3 -B -m unittest tests.test_zugaenge`; with FastAPI: `$KC_PYTHON -m unittest web.tests.test_zugaenge_web` | [Access model 3](web/en/zugaenge.md) |
| `web/klimacheck_web/mitgliedschaft.py` | Model 2 → 3 migration (user administration step 3): model 2 rules for comparison only, migration removing entries without a catalogue project and data, compare visible variants and runs per access before and after; helpers for model-2 files in maintenance scripts (module) | Check: `$KC_PYTHON -m unittest web.tests.test_mitgliedschaft` | User administration commission (internal archive) |
| `scripts/geheimnisse.py` | Generate session key, admin password as scrypt hash into environment file; backs up old file; `--wenn-fehlt` for installer (existing hash retained) | `python3 scripts/geheimnisse.py adminpasswort --schreiben`; `… sitzungsschluessel [--schreiben]` | [Protection behind the tunnel](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `scripts/umgebung_bereinigen.py` | Remove obsolete `KC_PUBLIC_MODE` and `KC_ZUGANG` lines from an environment file (migration step A, 13 December 2026); without `--anwenden`, show only line and name, never values; with `--anwenden`, backup `sicherungen/<UTC>-bereinigung/` beside it (30 days) with same permissions, atomic writing, SHA-256 before and after | `python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh [--anwenden]` | [Removed since 13 December 2026](web/en/netzbetrieb.md#removed-on-13-december-2026) |
| `scripts/profildatei_umstellen.py` | Migrate teaching profile file for step B (13 December 2026): remove obsolete key `aktiv` or create a missing file from template; without `--anwenden`, display only; with `--anwenden`, backup `sicherungen/<UTC>-umstellung/` beside it (30 days) with same permissions, atomic writing, SHA-256 before and after; without DATEI, `KC_PROFILE` applies, otherwise `$KC_DATEN/gemeinsam/unterrichtsprofile.json` | `python3 scripts/profildatei_umstellen.py [DATEI] [--anwenden]` | [File and meaning](web/en/unterrichtsprofile.md#profile-file-and-field-meanings) |
| `scripts/sicherung.py` | Backups with personal data: `sichern` (copies and SHA-256 in `sicherungen/` beside first file), `bestand` (age and size, never contents), `einsammeln` (old `*.vor-*`, `*.modell1-*`, `sicherung-*` into backup location; without `--anwenden`, display only); retention 30 days, deleted by cleanup | `python3 scripts/sicherung.py sichern --anlass wartungsfenster DATEI …` | [Network operation](web/en/netzbetrieb.md#protection-behind-the-tunnel-21-november-2026) |
| `scripts/umgebung_bereitschaft.py` | Read-only readiness check of an environment file before adopting step A in production: for each item `KC_PUBLIC_MODE`, `KC_ZUGANG`, `KC_HOST`, `KC_ADMIN_PASSWORT_HASH`, `KC_SITZUNG_SCHLUESSEL`, `KC_PALMRUN_OPTIONEN` (`-c` equal to `laufzeit.PALM_KONFIG` or a derived instance configuration), only “ok” or “not ok”, never values or line numbers; return 0/1, 2 for missing file or symlink; if system-wide journald lacks `MaxRetentionSec`, only a notice (read without sudo) | `python3 scripts/umgebung_bereitschaft.py ~/.config/klimacheck/umgebung.sh` | User administration commission, production migration (internal archive) |
| `scripts/zugang_passwort.py` | Set an access password on the machine, without the web interface; ends its sessions | `$PY scripts/zugang_passwort.py <login>` (random password, output once) or `… <login> --eingeben` | [Access model 3](web/en/zugaenge.md#administration) |
| `scripts/betrieb_testspuren_entfernen.py` | Remove traces of test accesses testzugang1/2 from surface acceptance on 12/13 December 2026; identifies them itself (accesses, their scenarios including measures, library entries with their `autor` and “TEST Abnahme – nicht verwenden”); backup with SHA-256; abort without changes if test accesses have runs or materials are used elsewhere | `$PY scripts/betrieb_testspuren_entfernen.py --benutzer ~/.config/klimacheck/benutzer_profile.json --daten "$KC_DATEN" --jobs "$KC_JOBS" [--ausfuehren]` | [Material editor](../spec/materialeditor.en.md) |
| `scripts/zugaenge_nutzervorlage.py` | Migrate access file to user template plus deviations; first compares each access's effective permissions and writes a new file only if equal; counts only in output | `python3 scripts/zugaenge_nutzervorlage.py vergleichen --alt <zugangsdatei> --profile <profildatei>` or `… migrieren --alt <zugangsdatei> --neu <zieldatei> --profile <profildatei>` | Production migration (internal archive) |
| `scripts/betriebsdateien.py` | Component for `--betriebsdateien`: names running KlimaCheck web servers whose access or profile file is a given file (resolution as in server: `KC_BENUTZER`, `KC_PROFILE`, otherwise defaults); reads only the own user's `/proc`, outputs no values | from `rollen_zusammenlegen.py` and `mitgliedschaft_umstellen.py` | User administration commission (internal archive) |
| `scripts/rollen_zusammenlegen.py` | Consolidate profiles into Primary, Participation, Pupils, Teacher and Research roles (decision, 14 December 2026); presentation and learning path remain as access-specific deviations, expert mode only in Research; no silent permission increase (previous rights remain as deviations); without a switch, dry run with change list (permissions, change of calculation default per access); `--anwenden` only with its SHA-256, backs up both files in `sicherungen/` (30-day retention); shared profile file and production access file rejected except with `--betriebsdateien` (maintenance window: only without a server running on the files and only if no access gains or loses permissions) | `python3 scripts/rollen_zusammenlegen.py --profile <KC_PROFILE-Kopie> --zugaenge <Zugangsdatei> --plan <neuer Ordner> [--entscheidung <login>=sus\|lehrkraft]`; to apply, additionally `--anwenden --freigabe <SHA-256>` | User administration commission (internal archive) |
| `scripts/stufen_umstellen.py` | Migrate roles and profiles to Simple, Teaching and Research levels (part 4a-C): supplied roles adopt highest level, switching, calculation, weather conditions, evaluations and expert mode from template; other profiles without a course at Simple or Teaching level with fixed LES receive `oberflaeche_standard`; courses are not migrated, only named if they calculate fixed LES; profiles and accesses with “wahl” without Research role are listed individually; access file read-only, list names accesses with gained or lost capabilities (LES, PALM expert mode, free weather); without a switch, dry run; `--anwenden` only with the list's SHA-256, backs up profile file in `sicherungen/`; shared profile file and production access file as in `rollen_zusammenlegen.py` | `python3 scripts/stufen_umstellen.py --profile <KC_PROFILE-Kopie> --zugaenge <Zugangsdatei> --plan <neuer Ordner>`; to apply, additionally `--anwenden --freigabe <SHA-256>` | Commission 4a-C (creu, 25 December 2026) |
| `scripts/varianten_umstellen.py` | Migrate members' variant visibility (user administration step 4, part 4b-1): per access (identifier only on console) and project, list variants today and afterwards (current state, own, shared; existing selection still applies; guests as members likewise, part 4b-1b), and propose sharing exactly the variants for their project that would otherwise disappear; data root read-only, recipes, runs, sources and inputs including checksums unchanged; without a switch, list only; `--anwenden` backs up access file in `sicherungen/` and applies only proposed shares, without SHA approval (creu, 26 December 2026); production access file only with `--betriebsdateien` while server stopped | `python3 scripts/varianten_umstellen.py --zugaenge <Zugangsdatei-Kopie> --daten <KC_DATEN> --plan <neuer Ordner>`; to migrate, additionally `--anwenden` | Commission 4b-1 (creu, 26 December 2026) |
| `scripts/projektkuerzel_vergeben.py` | Project abbreviation for run names `<kürzel>_<szenario>_<kennung>` (creu, 29 December 2026) for projects with `projekt.json`: `--setzen <projekt>=<kürzel>` (repeatable) takes precedence over everything, otherwise existing abbreviation retained; old-storage projects via `projekt.json` beside `paket.json`; `--titel` also sets title; otherwise proposal `<ersten 5 Buchstaben>_<n>`, unique, in order of project identifiers; without `--schreiben`, list only. | `PYTHONPATH=core:web python3 scripts/projektkuerzel_vergeben.py`, to enter, additionally `--setzen <projekt>=<kürzel>`, `--titel <projekt>=<Titel>` and `--schreiben` | [Storage](ablage.en.md) |
| `scripts/projekte_packen.py` | Remove obsolete projects (`_d`, creu, 29 December 2026) from the system as packages: one tar per project with SHA-256 in archive, every target file checked against project folder, entry in `verzeichnis.json`; without `--packen`, only size, free space and referencing runs. Overwrites and deletes nothing, gives the deletion command for the project lead. Restore: `tar -xf <id>.tar -C <KC_DATEN>`. | `PYTHONPATH=core:web python3 scripts/projekte_packen.py <projekt> …`, to pack, additionally `--packen` | [Storage](ablage.en.md) |
| `scripts/mitgliedschaft_umstellen.py` | Migrate access file to membership (access model 3, user administration step 3, decision, 14 December 2026): ownership becomes project leadership, scenario sharing becomes membership with today's variant selection, all/scope sharing becomes `geteilt_mit`, legacy a normal project; without a switch, dry run with change list (visible variants and runs per access before and after, entries without catalogue project and data removed); `--anwenden` only with its SHA-256, backs up in `sicherungen/` (30-day retention); production access file rejected except with `--betriebsdateien` (maintenance window: only without server running on file and only if every access retains the same view) | `python3 scripts/mitgliedschaft_umstellen.py --zugaenge <Zugangsdatei> --daten <KC_DATEN> [--jobs <KC_JOBS>] --plan <neuer Ordner> [--projektleitung <projekt>=<login>]`; to apply, additionally `--anwenden --freigabe <SHA-256>` | User administration commission (internal archive) |
| `web/klimacheck_web/besuche.py` | Persistent visit history separate from token configuration and profile revision; opening/reloading and last contact, no individual working steps (module) | **Admin → User access → Last seen / Visit history**; Check: `python3 -m unittest web.tests.test_besuche` | [Last seen](web/en/unterrichtsprofile.md#last-seen) |
| `web/klimacheck_web/neuigkeiten.py` | In-app news: separate draft, explicit publication, atomic file with conflict protection; no read statistics or emails (module) | **Admin → News**; Check: `python3 -m unittest web.tests.test_neuigkeiten`, `node web/tests/test_neuigkeiten_ui.js` | [Operations guide](web/en/betriebsanleitung.md#announcements-after-sign-in) |

The service/installation commands in this table are operator tools.
They do not permit agents to execute privileged commands or probe privileges; the
general prohibition is in [AGENTS](../AGENTS.md#arbeitsweise).
Consolidated entry point and open diagnostics: work continuation (internal archive).

After every documentation change: `literatur.py --write`, `pruefe_dokumentation.py`, and for the
guides also `hilfe_bauen.py`.

### Pause simulations during transport

Run from the repository in a terminal directly on the Linux laptop:

```bash
bash scripts/laptop_schlafen.sh
```

The machine enters sleep mode. After successful wake-up, local
PALM processes and the run queue continue automatically. The
running model state remains in RAM and needs battery power. Before packing,
wait until the device is actually asleep. If PALM is running on a separate
machine, that machine continues computing while the laptop sleeps.

The script requires an active local session. If Linux refuses
sleep mode, the terminal shows the error message.

### Reference subset up to 50 × 50 m

`scripts/referenz_ausschneiden.py` generates an independent technical test case.
The project lead's specification is at most 50 × 50 m; `--kante-m` permits smaller
subsets. The centre refers to `dynamik_ausdehnung` if specified,
otherwise to the entire raster. Cropping follows the model axes without scaling;
the edge length is rounded down to whole existing raster cells. If the
difference in cell counts is odd, the centre is half a cell towards model north/west.

All raster fields supported by the site reader, material sets, rotation and absolute terrain elevations are
preserved. Latitude/longitude are calculated for the new southwest corner. The existing
tree selection accounts for parameter tree crowns and a blanket 15-m margin
for PALM tree points; the latter is an existing selection rule, not a measured
crown width. Source checksums before and after reading protect against changes
detected during reading. The original package header, including existing
provenance/licence information, is in `paket.json`; `HERKUNFT.md` describes
processing, and `MANIFEST.sha256` identifies the generated files.

Source and target must be separate; existing targets and targets in the
code repository are rejected. External paths require specific approval
under `AGENTS.local.md`. The `--legacy` alternative uses the frozen
synthetic yard geometry through the existing adapter without changing legacy.

The tool creates no PALM case and starts no simulation. Cropped
buildings and missing surroundings limit interpretation to technical checks.
Boundary buffer, forcing, initialisation and short simulation duration must be
specified separately; the later computational domain can exceed 50 × 50 m through buffers.
A short computation time has therefore not yet been measured or guaranteed.

## 6. Completed experimental scripts (for traceability only)

They calculate fixed cases with fixed paths on the development machine and document how the findings of
10/11 November 2026 arose ([History](palm/stand-und-naechste-schritte.md)). Use
batch or burntest for new questions. The LES experimental scripts (`vergleich_starten.sh`, `lauf12_starten.sh`,
`startzeit_test.sh`, `fpe_test.sh`, `isolieren.sh`) were deleted on 14 November 2026. Their findings are in
the method; the scripts are available in git history before commit `e33b5b0`.

| Tool | Finding |
| --- | --- |
| `validation/palm/messreihe/messreihe.sh`, `nacht.sh`, `durchsatz.sh`, `faelle.py`, `auswerten.py` | Runtime, scaling, spread in surface mode |

### Upstream case recipe

`validation/palm/les_tag/fall_bauen.py` uses the same [contract](../spec/fallrezept.en.md) for web, batch and direct
invocations. Recipes and input copies
are in the job folder, never in the code repository. Preparation only, without PALM inputs
or simulation (replace placeholder paths with your own data paths):

```bash
.venv/bin/python -B validation/palm/les_tag/fall_bauen.py --paket /daten/mein_paket --jobs /daten/JOBS --fall kc_mein_test --von 12 --bis 13 --zweck Referenzvergleich --lauf-tag referenz --nur-rezept
```

Custom PALM research parameters can be passed during preparation as a JSON object
with `--palm-parameter DATEI`. For example,
`{"dz_m": 2, "output_interval_s": 900}` sets near-ground vertical resolution to
2 m and the output interval to 15 minutes. Parameter scope is in the
[case recipe](../spec/fallrezept.en.md#palm-parameters-for-research-runs).

The subsequent build requires only the recipe and starts no simulation.

```bash
.venv/bin/python -B validation/palm/les_tag/fall_bauen.py --rezept /daten/JOBS/kc_mein_test/kc_mein_test_rezept.json
```

Additional parameter overrides are excluded when invoking a recipe.
Web/batch commands additionally pass `--rezept-sha256 HASH` to bind the state
agreed during preparation. Different settings require
new preparation with a new case identifier. Unknown fields/versions and changed
inputs are errors before model construction; an existing built case is not
overwritten. Existing individual arguments remain as a draft entry point.

## 7. Methods report

| Tool | Purpose | Standard command | Documentation |
| --- | --- | --- | --- |
| `docs/methodenbericht/scripts/berichte_bauen.py` | Build both methods PDFs from reconciled sources and check source binding and PDF checksums | `python3 docs/methodenbericht/scripts/berichte_bauen.py`, `python3 docs/methodenbericht/scripts/berichte_bauen.py --check` | [Report build](methodenbericht/README.md#berichtsfassungen-und-pdf-bau) |
| `docs/methodenbericht/scripts/extract_evidence.py` | Read metrics from archived PALM runs | `python3 docs/methodenbericht/scripts/extract_evidence.py --help` | [Reproduction](methodenbericht/README.md#reproduktion) |
| `docs/methodenbericht/scripts/pruefe_r4.py` | Check UTCI sample from Steinmühle archives, map value and GeoTIFF | `python3 docs/methodenbericht/scripts/pruefe_r4.py --help` | [R4 sample](methodenbericht/README.md#r4-stichprobe) |
| `docs/methodenbericht/scripts/plot_figures.py` | Generate figures for the report | `python3 docs/methodenbericht/scripts/plot_figures.py --help` | [Reproduction](methodenbericht/README.md#reproduktion) |
| `docs/methodenbericht/scripts/lernpaar_packen.py` | Compact checksum-supported output of both archived Steinmühle cases for the learning path | `python3 docs/methodenbericht/scripts/lernpaar_packen.py --help` | [Learning pair](methodenbericht/README.md#lernpaar) |
| `web/klimacheck_web/lernpfade.py` | Check templates, DE/EN texts and fixed surface case pairs | Admin → Learning paths | [Independent learning paths](web/en/unterrichtsprofile.md#independent-learning-paths) |

## 8. Targeted check of finding corrections

The following recipe checks weather cropping, soil initialisation, crown rasters,
comfort calculation, measurement comparison, reports and export with synthetic data.
It starts neither PALM nor PALM-meteo. `KC_PALM_CSD` must point to the PALM tree generator
available and approved for the tree tests. Python
uses `KC_PYTHON`, or, without this setting, the project environment `.venv`.
A writable Numba cache prevents write attempts in a potentially
read-only Python environment.

```bash
pruef_tmp=$(mktemp -d)
KC_DATEN="$pruef_tmp/daten" KC_JOBS="$pruef_tmp/jobs" \
NUMBA_CACHE_DIR="$pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=validation/palm/les_tag:core:web:site/gemeinsam/scripts:site/gemeinsam/tests:web/tests:core/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  test_komfort test_datenbezug test_run_report test_beobachtungen \
  test_erfassung test_web.Ergebnis test_web.Export test_pruefbefunde_teil3 \
  test_hostrada test_ergebnisse_zuschnitt test_kronenvolumen test_vegetation \
  test_materialherkunft test_materialdatenbank test_materialwerte_im_code \
  test_ablegen test_bericht test_fall_bauen \
  test_pruefbefunde_treiber.LaubUeberDach test_batch
node web/tests/test_fallrezept_ui.js
```

This is a targeted component and integration check. Full
installation checking remains `bash install/pruefen.sh`; it reads the
configured environment and data paths specified there. A passed
test with synthetic data demonstrates neither a PALM reference run nor
production deployment.

## 9. Check output cycles after failed format conversion

This recipe checks T-FORT-01 with synthetic NetCDF files: native,
classic and mixed formats, unwritten time slots, intentionally
interrupted cropping, maps, 3D sections and saved run reports.
Known linear fields and time bounds provide the comparison basis.
Checksums check that reading does not change the input files.
Existing result, export, measurement comparison and section checks
also run. Neither PALM nor services are started, and no production data
are used.

```bash
zyklus_pruef_tmp=$(mktemp -d)
KC_UMGEBUNG="$zyklus_pruef_tmp/keine-umgebung.sh" \
KC_DATEN="$zyklus_pruef_tmp/daten" KC_JOBS="$zyklus_pruef_tmp/jobs" \
KC_PALM_ARBEIT="$zyklus_pruef_tmp/palm" NUMBA_CACHE_DIR="$zyklus_pruef_tmp/numba" \
KC_TEST_OHNE_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:web/tests:core/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  test_ergebnisse_zuschnitt test_zuschnitt test_palmteile test_web.Befehle \
  test_web.Ergebnis test_web.Export \
  test_web.Gelaende.test_netcdf_zugriffe_nacheinander \
  test_beobachtungen test_run_report test_schnitte
```

Without `KC_TEST_OHNE_THREADS=1`, the four HTTP tests in
`test_schnitte.SchnittAPI` reached the ASGI test helper's five-second
time limit on 30 December 2026, even with the unchanged old result reader. This is
the previously documented limitation of the local AnyIO thread pool in this
test environment. The existing test option executes endpoints synchronously only
in the test process; with it, the four tests passed again. The recipe
uses this explicitly marked test condition. It changes
no application or server code and does not replace browser acceptance.
The actual tested state is in
[STATE](../STATE.md#korrektur-t-fort-01-ausgabezyklen-30122026).

## 10. Check new installation through to the first project

The isolated workflow creates empty access and profile files, starts the
application in the test process and checks project creation, project leadership,
membership, login, current state and own scenarios. HOME, data,
jobs and accesses are artificial. Neither PALM nor services are started.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:web/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest install.tests.test_neuinstallation
```

The new installation requests use the ticked variant of the existing
ASGI test helper. Here, an already executed thread function could not
deliver its return to the test loop in time without further events.
The tick keeps only this loop active. Endpoints, actual worker threads,
middleware and access checking are retained; the existing
five-second deadline is not extended. Two cross-checks demonstrate real
thread switching and continued effective cancellation of a hanging endpoint.
This does not replace an operating system installation, real PALM calculation or
full browser acceptance.

## 11. Check material completion and guide 6

From the repository root: check language catalogues, help generation, material explanations,
plan storage and reprojection, saved mapping and derived
solar values with artificial data. The API check uses real
endpoints and threads. `KC_PYTHON` can point to an already configured
KlimaCheck venv; without a setting, `.venv/bin/python` applies. The separate
Numba cache also permits checking with a read-only Python environment.

```bash
hilfe_pruef_tmp=$(mktemp -d)
NUMBA_CACHE_DIR="$hilfe_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PWD/core:$PWD/web" \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  web.tests.test_sprachmodul web.tests.test_hilfebau web.tests.test_kopfzeile \
  core.tests.test_materialhilfe web.tests.test_plan \
  web.tests.test_zugaenge_web.Zugangsmodell.test_leerprojekt_ist_privat_und_kann_kartiert_werden \
  web.tests.test_web.Ergebnis web.tests.test_web.Groessenkatalog \
  web.tests.test_ergebnisse_zuschnitt
node web/tests/test_belag_eigene_ui.js
node web/tests/test_fallrezept_ui.js
node web/tests/test_hilfeknopf_ui.js
```

Then build the literature view and help pages and check their state:

```bash
python3 scripts/literatur.py --write
python3 web/hilfe_bauen.py
python3 scripts/pruefe_dokumentation.py
```

The scope includes no browser or QGIS operating check, no live retrieval
from an aerial imagery service and no PALM run. The respective source state and
result are recorded in [STATE](../STATE.md).

## 12. Check site display and soil profiles

The selection checks guide 4's general statements about material colours,
soil classes, their storage and the surroundings overview. A saved
synthetic site package and its scenario are read again using new stores;
standard soil selection, surface change and return to the surface default
are checked through to PALM input fields. The JavaScript programs execute
the actual map and editor functions with recorded DOM and
Canvas. This is neither browser acceptance nor a check of OpenData sources.

From the repository root, with `KC_PYTHON` as in the previous recipe:

```bash
standort_pruef_tmp=$(mktemp -d)
KC_UMGEBUNG="$standort_pruef_tmp/keine-umgebung.sh" \
KC_DATEN="$standort_pruef_tmp/daten" KC_JOBS="$standort_pruef_tmp/jobs" \
KC_PALM_ARBEIT="$standort_pruef_tmp/palm" KC_PROTOKOLL="$standort_pruef_tmp/web.jsonl" \
NUMBA_CACHE_DIR="$standort_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PWD/core:$PWD/web" \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  web.tests.test_sprachmodul web.tests.test_hilfebau \
  web.tests.test_materialfarben web.tests.test_web.Ablage \
  core.tests.test_palm_treiber core.tests.test_szenario core.tests.test_materialprofile
node web/tests/test_kartenwerte_ui.js
node web/tests/test_materialeditor_ui.js
node web/tests/test_belag_eigene_ui.js
```

Literature, help generation and documentation checks follow as in the previous recipe.

## 13. Check weather help and time series preview

The selection checks guide 7 with artificial hourly series and TRY files:
upload, provenance, calendar, tags, frozen case copy, radiation transfer
and wind handling. A new storage check builds a surface case
with raised wind and then reads the series, daily preview and calendar
using a new store. It also compares original files byte for byte.
The JavaScript programs check actual interface functions with
recorded DOM and Canvas, including both preview translations.

Like the other API checks, binary upload requests use a
short tick for the test loop. Threads, endpoints, binary bodies and the
existing 120-second time limit remain. A first invocation
without a tick was stopped after 45 seconds without a result; with a tick,
the same upload route is checked. The additional assignment test adds information
via the API, loads with a new store, saves the case recipe and
builds PALM inputs. A custom station from another cell also remains
usable as forcing. The programs do not replace browser acceptance.
[STATE](../STATE.md) records scope and results.

From the repository root, with `KC_PYTHON` as in recipe 11:

```bash
(
  wetter_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$wetter_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$wetter_pruef_tmp/daten" KC_JOBS="$wetter_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$wetter_pruef_tmp/palm" KC_PROTOKOLL="$wetter_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$wetter_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web:$PWD/validation/palm/les_tag"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    web.tests.test_sprachmodul web.tests.test_hilfebau web.tests.test_reihen_import \
    core.tests.test_antrieb core.tests.test_strahlung_begrenzung core.tests.test_reihe_tags \
    core.tests.test_lage web.tests.test_web.Projektablage.test_messreihen \
    web.tests.test_profile.ProfilAPI.test_messreihe_zuordnen_mit_recht_wetter_bearbeiten \
    test_fall_bauen.GemessenerAntrieb.test_zuordnung_pflicht_und_standortfremd \
    test_fall_bauen.GemessenerAntrieb.test_standortfremd_nur_eigene_messreihen
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest discover \
    -s site/gemeinsam/tests -p test_reihe_bauen.py
  node web/tests/test_reihe_hochladen_ui.js
  node web/tests/test_reihezuordnung_ui.js
  node web/tests/test_fallrezept_ui.js
)
```

Then literature reconciliation, documentation checking and help generation as in AGENTS.md.
Neither services nor PALM are started; data paths are temporary.

## 14. Check case preparation, standard cases and generated inputs

The selection checks the partial reconciliation of guide 8: standard cases and
output scope, recipe contract, run identifier and solver selection, and the
associated language and help texts. The additional API test saves
a standard case, builds its inputs without starting and loads the recipe
using a new store. Recipe file and checksum are preserved;
the generated PALM input overview is added separately and checked against
the written namelist. The component program also checks
both solver labels and standard case help when switching languages.

From the repository root, with `KC_PYTHON` as in recipe 11:

```bash
(
  vorbereitung_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$vorbereitung_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$vorbereitung_pruef_tmp/daten" KC_JOBS="$vorbereitung_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$vorbereitung_pruef_tmp/palm" KC_PROTOKOLL="$vorbereitung_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$vorbereitung_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    web.tests.test_sprachmodul web.tests.test_hilfebau \
    core.tests.test_standardfaelle core.tests.test_palm_ausgabe core.tests.test_fallrezept.Fallrezept \
    web.tests.test_web.Laufnamen web.tests.test_web.Druckloeser \
    web.tests.test_profile.ProfilAPI.test_palm_forschungsparameter_aus_webformular \
    web.tests.test_profile.ProfilAPI.test_ausgabeabstand_ohne_expertenfreigabe \
    web.tests.test_profile.ProfilAPI.test_rezept_mit_mittelung_gleich_abstand_ohne_expertenmodus \
    web.tests.test_profile.ProfilAPI.test_standardfall_im_unterricht \
    web.tests.test_profile.ProfilAPI.test_standardfall_rezept_und_erzeugte_eingaben_nach_neuladen \
    web.tests.test_profile.ProfilAPI.test_rans_nur_aus_forschungsformular_und_bau_desselben_rezepts \
    web.tests.test_profile.ProfilAPI.test_rezept_vor_bau_anzeigen_download_und_projektgrenze
  node web/tests/test_fallrezept_ui.js
)
```

Literature reconciliation, documentation checking and help generation follow AGENTS.md.
The scope includes no PALM calculation or new browser acceptance.

## 15. Check help sections 8 to 13 and OpenData

This selection belongs to the descriptive reconciliation of 31 December 2026 based on
`b5f4d0e` plus working state. It checks calculation defaults, initialisation,
buffer and grid, queue and continuation, result reader,
sections, model/result export, reports, log messages and
OpenData import and mapping. Temporary data are used.
Queue and restart tests replace PALM and its tools with
test programs. This demonstrates neither a PALM calculation nor
live acceptance of geodata services.

From the repository root, with `KC_PYTHON` as in recipe 11:

```bash
(
  set -e
  resthilfe_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$resthilfe_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$resthilfe_pruef_tmp/daten" KC_JOBS="$resthilfe_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$resthilfe_pruef_tmp/palm" KC_PROTOKOLL="$resthilfe_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$resthilfe_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web:$PWD/validation/palm/les_tag"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    core.tests.test_domain core.tests.test_boden core.tests.test_antrieb \
    core.tests.test_fallrezept core.tests.test_ressourcen \
    web.tests.test_windregel.Pufferart test_fall_bauen.WindregelB1 \
    core.tests.test_modellexport core.tests.test_zuschnitt \
    web.tests.test_pipeline web.tests.test_batch web.tests.test_palmteile \
    web.tests.test_schnitte web.tests.test_ergebnisse_zuschnitt \
    web.tests.test_web.Ergebnis web.tests.test_web.Export \
    web.tests.test_web.ExportFlaecheAusserhalb web.tests.test_web.ExportGespeicherterRaumbezug \
    web.tests.test_run_report web.tests.test_bericht web.tests.test_laufmappe \
    web.tests.test_laufnotiz web.tests.test_opendata web.tests.test_opendata_stammzelle \
    web.tests.test_profile.ProfilAPI.test_dom_kronenkreis_vorschau_und_uebernahme \
    web.tests.test_profile.ProfilAPI.test_laufzeitmeldungen_aus_start_log_und_lieferung \
    web.tests.test_profile.ProfilAPI.test_modellexport_aus_snapshot_ohne_aktuelles_projekt \
    web.tests.test_profile.ProfilAPI.test_wartegruende_und_startfehler_ueber_api \
    web.tests.test_profile.ProfilAPI.test_rans_nur_aus_forschungsformular_und_bau_desselben_rezepts \
    web.tests.test_profile.ProfilAPI.test_rezept_vor_bau_anzeigen_download_und_projektgrenze \
    web.tests.test_sprachmodul web.tests.test_hilfebau
  for resthilfe_modul in test_land_he.py test_land_nrw.py test_standortpaket.py test_importe_teil3.py; do
    "${KC_PYTHON:-.venv/bin/python}" -B -m unittest discover \
      -s site/gemeinsam/tests -p "$resthilfe_modul"
  done
  node web/tests/test_laufknoepfe_ui.js
  node web/tests/test_schnitte_ui.js
  node web/tests/test_kartenwerte_ui.js
  node web/tests/test_fallrezept_ui.js
)
```

Literature reconciliation, documentation checking and help generation follow AGENTS.md.
Help generation must be current for tests of the built language state.

In the first result test run, the expectation of
`SingleRunReport.test_teil4a_winddamp_verschieden_bei_zwei_les` was still set to
“Damp boundary wind” rather than the existing initial wind text. After
explicit approval, the expectation was corrected and now checks the
initial wind label in both languages and in the comparison report. The
buffer checks also check forced winddamp with the uniform
buffer and its transfer to case construction. The additional identifier check
equates “Maximally reduced · 1” with “uniform, factor 1” and reads
the parameter and result information. The final tested state is
in STATE.md. The separate
browser selection `web.tests.test_ergebnis_ui` could not create sockets and required
subprocesses here; it is not part of the above
component recipe and has no successful evidence in this environment.

## 16. Check shade roof

The recipe checks the [shade roof measure](palm/schattendach.en.md), its
raster routes, package/domain/GeoPackage storage, PIDS geometry and the
actual API route through input construction without PALM startup. It uses
artificial data and temporary paths. `KC_PYTHON` can point to an existing
venv. The JavaScript checks use the actual
drawing functions and map readout.

```bash
(
  schattendach_pruef_tmp=$(mktemp -d)
  trap 'rm -rf "$schattendach_pruef_tmp"' EXIT
  export PYTHONPATH="$PWD/core:$PWD/web"
  export KC_DATEN="$schattendach_pruef_tmp/daten" KC_JOBS="$schattendach_pruef_tmp/jobs"
  export KC_PROTOKOLL="$schattendach_pruef_tmp/web.jsonl" KC_BATCHES="$schattendach_pruef_tmp/batches"
  export NUMBA_CACHE_DIR="$schattendach_pruef_tmp/numba" MPLCONFIGDIR="$schattendach_pruef_tmp/mpl"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    core.tests.test_schattendach core.tests.test_szenario \
    core.tests.test_palm_treiber core.tests.test_paket_materialien \
    core.tests.test_modellexport core.tests.test_szenario_paket \
    core.tests.test_materialprofile core.tests.test_materialwerte_im_code \
    core.tests.test_referenz_export core.tests.test_domain core.tests.test_fft_vorschau \
    web.tests.test_profile.ProfilAPI.test_schattendach_speichern_neu_laden_und_fall_bauen \
    web.tests.test_sprachmodul web.tests.test_hilfebau \
    validation.palm.les_tag.test_fall_bauen
  node web/tests/test_schattendach_ui.js
  node web/tests/test_kartenwerte_ui.js
  node web/tests/test_profile_ui.js
  python3 scripts/meldungscodes.py --check
)
```

The independent browser route consists of
`web/tests/test_schattendach_browser.py` and
`web/tests/schattendach_browser.js`. It requires permitted local sockets,
Node, Playwright and Chrome/Chromium. It draws a roof on the real
map, reloads it and removes it by drawing again with height 0:

```bash
PYTHONPATH=core:web "${KC_PYTHON:-.venv/bin/python}" -B -m unittest web.tests.test_schattendach_browser
```

A refused socket or browser startup is not passed browser evidence.
The checked working state and checks performed are recorded in STATE.md.
