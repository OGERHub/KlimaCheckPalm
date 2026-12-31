<!-- source-sha256: 8641f556a754627145ed77382fbe67b326e6b5b07bf874f8fbb3c023335428e3 -->
# site – Strand B: site construction

English counterpart of [README.md](README.md).

Builds the site from open data as far as possible (LoD2, OSM, ALKIS, tree
register, aerial image) and leaves the rest for digitising in QGIS. The goal
is a site package according to [spec/standortpaket.en.md](../spec/standortpaket.en.md).

## Structure

Through **Study area → Import OpenData**, accounts with project-administration
permission can create a site package for Hesse or North Rhine-Westphalia.
Enter the centre in WGS84 coordinates. Width and length specify the evaluation
core in metres. Package construction adds 100 m of context on each side and
writes the new project to data storage after a successful check. An existing
project identifier is not overwritten.

Web import uses the same state adapters and package construction as the
command-line path. Provenance evidence and retrieval report are in the
project. Mandatory retrieval or export errors prevent release. Missing
optional geodata are reported. The material map contains automatic suggestions
and, where applicable, default surfaces. Package construction adopts DGM1 for
core and margin. Building heights are above ground. Where DOM1 with a matching
vertical reference is available, the package can include a normalised surface
model for tree suggestions.
[OpenData request](../web/klimacheck_web/opendata.py)
· [Package export](gemeinsam/scripts/standortpaket_exportieren.py).
[Source matrix and retrieval status](../docs/opendata-abruf.en.md)

| Directory | Contents |
| --- | --- |
| `standort.sh` | **One entry point for all sites** (see below) |
| `gemeinsam/scripts/` | All scripts: state adapters `land_nrw.py`, `land_he.py`; shared parts `quellen.py` (OSM, ALKIS, HTTP), `import_referenzen.py`, `gpkg_anlegen.py`, `modellkarte_aktualisieren.py`, `standortpaket_exportieren.py`, `hof_eintragen.py`, `standort_konfig.py`, `standort_mitte.py`; readers `hessen_wfs.py`, `nrw_lod2/` |
| `gemeinsam/tests/` | Script tests (GIS parts need fiona, rasterio, geopandas) |

A site directory contains data and configuration and resides under
`KC_DATEN/projekte/<projekt>/eingaben`. The project invocation in
`site/projekt.sh` uses the site recipe. In `standort.json`, `land` selects
the state adapter. Earlier site directories and QGIS projects are kept in the
private archive. [Storage](../docs/ablage.en.md).

## State source recipes

`gemeinsam/laender/<land>.json` (available: `he.json`, `nrw.json`) records the
sources per state: LoD2, ALKIS land use, DOP (aerial image in QGIS project)
and DGM1. Each source has type, address, title, feature type, layers or tile
pattern, licence and evidence with reading date. Adapters and their modules
(`hessen_wfs.py`, `nrw_lod2/nrw_tile_download.py`) read addresses, feature type
and tile pattern from the recipe (`gemeinsam/scripts/laender.py`); service
addresses are no longer in code. `gemeinsam/tests/test_laender.py` additionally
checks that QGIS projects use the same DOP addresses and layers.

Live check against services, on your own machine:

```bash
$PY site/gemeinsam/scripts/laender_pruefen.py [he nrw] [--json bericht.json]
```

Checks cover reachability, title, feature type or layers, licence attribute
in capabilities and, for download directories, `index.json` with tiles matching
the pattern. Status 13.11.2026: all sources pass, including DGM1 for both
states (Hesse as WCS `he_dgm1`, NRW as GeoTIFF tiles). New browser imports
adopt DGM1 for core and margin. In the existing command-line path,
`"dgm1": true` in `standort.json` enables retrieval and adoption at the next
package build. The raster must cover the entire package area. Downloaded
data (`inputs/`, `data/`) are not in the repository.

## Usage

```bash
# Projekte (Standortordner = <KC_DATEN>/projekte/<projekt>/eingaben)
site/projekt.sh opendata_steinmuehle laden                        # Daten holen, QGIS öffnen
site/projekt.sh opendata_steinmuehle laden --mitte 482911.9 5624335.3 --fenster 600
site/projekt.sh opendata_steinmuehle hof                          # Hof-GeoJSON nach campus_edit
site/projekt.sh opendata_steinmuehle basis                        # Paket bauen, prüfen, sicher ersetzen
```

`export` without arguments uses
`--ziel $KC_PAKETE/<name> --kern-ebene campus_edit --rand 100`; custom arguments
replace the respective default. `--kein-qgis` loads data only.

## standort.json

| Field | Meaning |
| --- | --- |
| `name`, `titel` | Package name, display name |
| `land` | `NRW` or `HE`, selects `land_nrw.py` or `land_he.py` |
| `gpkg`, `hof`, `qgis_projekt` | Mapping GeoPackage, courtyard GeoJSON, QGIS project (relative to directory) |
| `puffer_m` | Margin around courtyard in import area |
| `mitte_epsg25832`, `fenster_m` | Optional: import area additionally as square around centre (`laden --mitte`, `--fenster`) |
| `baumquelle`, `baumkataster_arcgis` | Tree provenance, optionally a municipal tree register (ArcGIS, NRW adapter only); licence and evidence for building data come from the state recipe (`gemeinsam/laender/<land>.json`, `lod2` source) |

## HE/NRW pilot import

Pilot import v0.1.6 (October 2026) was replaced by the state adapters in
`gemeinsam/scripts` and deleted on 14.11.2026; it is in git history before
commit `e38e93b` under `site/pilotimport-he-nrw`. CityGML readers now exist
only in `gemeinsam/scripts/nrw_lod2/`.
