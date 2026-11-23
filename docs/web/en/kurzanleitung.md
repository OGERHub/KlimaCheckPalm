# KlimaCheck Web – Quick guide

English version of the [Kurzanleitung](../kurzanleitung.md) (German original, status 20.11.2026, version 1.0.0). Details: [Anleitung](../anleitung.md) (German). All scripts: [Werkzeuge](../../werkzeuge.md).

1. **Start:** set up once with `bash install/installieren.sh` (new computer) or
   `bash install/04_klimacheck.sh` (PALM already installed), see [Installation](../../../install/README.md);
   then `web/starten.sh` and in the browser `http://127.0.0.1:8008`. From another computer in the LAN: set `KC_HOST=0.0.0.0`, open `http://hal2:8008` with the
   access key `KC_ZUGANG` from `~/.config/klimacheck/umgebung.sh` ([Anleitung](../anleitung.md), section 1).
2. **Choose the site** at the top: the projects (`opendata_steinmuehle`, `liebig`, `steinmuehle`) and the
   legacy store (`legacy_hof`); a project is created with `site/projekt.sh` ([Ablage](../../ablage.md)).
3. **Tab “Scenario”:** enter a name (a–z, 0–9, _), **Create**. The baseline `ist` cannot be
   edited.
4. **Tab “Interventions”:** choose a tool (surface, paint vegetation, tree), set values, click or drag in the
   left map. Every intervention is saved immediately. **Info** and a click show
   what lies at a spot. “View” → **Shadow cast** immediately shows the shade at the time
   (with play), “Sun hours” the direct sun over the day.
5. **Tab “Compute”:** choose the weather (default hot day) and **start the simulation**. The table
   shows progress and local time; only one simulation runs at a time. An LES day (9–18 h)
   took about 5–6 h on hal2 (8 cores); other computers measure themselves with the burn test.
   **Several simulations:** under “Batch” tick scenarios, add, **Create batch**,
   **Start batch**. The start script also runs without the interface; `batch.log` shows every command.
6. **Results** (middle): choose a simulation, move the time slider. The maps show perceived
   heat (UTCI classes), radiation on the body (T_mrt), surface temperature and air temperature at
   2 m; with “Advanced” all output quantities of PALM can be chosen. **Compare interventions**
   (right below the selection) shows every computed variant as difference to the baseline, all
   with the same colour scale: this is the main view in teaching. Any two simulations
   (e.g. LES against surface mode) are set side by side with all quantities
   and a table in the tab **Compare simulations**; **One simulation** shows the maps individually. **Export for QGIS**
   writes GeoTIFF with colour scale, measuring points and daily cycles. In the tab “One simulation” a
   click in a map sets a **measuring point**, dragging an area; the daily cycle appears below. More
   outputs on the left under “View”.
7. **Advanced** (top) shows weather fields, mode (LES or surface mode), buffer, window,
   PALM trees, logs and protocol.

Baseline and plan are only fairly comparable if mode, weather and h_max are the same; otherwise
the interface warns.
