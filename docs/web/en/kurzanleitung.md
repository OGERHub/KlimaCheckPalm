# KlimaCheck Web – Quick guide

<!-- source-sha256: 899043bae5752c3f5e62b3ddadd4d2587dcd50a049d779b149d88a45180b47bb -->

English version of the [German quick guide](../de/kurzanleitung.md) from 1 December 2026, version 0.1.0.
See the [user manual](anleitung.md) for details and the [tools list](../../werkzeuge.md) for script commands.

1. **Start:** set up once with `bash install/installieren.sh` (new computer) or
   `bash install/04_klimacheck.sh` (PALM already installed), see [Installation](../../../install/README.md);
   then `web/starten.sh` and in the browser `http://127.0.0.1:8008`. From another computer in the LAN: set `KC_HOST=0.0.0.0`, open `http://klimacheck-server:8008` with the
   access key `KC_ZUGANG` from `~/.config/klimacheck/umgebung.sh`. See [Getting started](anleitung.md#2-getting-started).
2. **Study area** or **Schoolyard** contains the site selection. It lists the projects (`opendata_steinmuehle`, `liebig`, `steinmuehle`) and the
   legacy store (`legacy_hof`). Use **+ Project** to create a project at the same site ([Data storage](../../ablage.md)).
3. Expand **Scenario**. Enter a name (a–z, 0–9, _), type and tags, then select **Create**. The baseline `ist` cannot be
   edited.
4. Expand **Interventions**, choose a tool (surface, paint vegetation, tree), set values, click or drag in the
   left map. Every intervention is saved immediately. **Info** and a click show
   what lies at a spot. “View” → **Shadow cast** immediately shows the shade at the time
   (with play), “Sun hours” the direct sun over the day.
5. Open **Plan simulation** in the centre. Choose the weather, select **Create and check case recipe**, then **Start with this recipe**. The table
   shows progress and local time; how many simulations run at once depends on the cores and RAM of the computer. An LES day (9–18 h)
   took about 5–6 h on the benchmark host (8 cores); other computers measure themselves with the burn test.
   **Several simulations:** under “Batch” tick scenarios, add, **Create batch**,
   which queues the cases. The web server runs them in order; the queue log shows every command.
6. Under **Results** on the right, choose a run and move the time slider. The maps show perceived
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
