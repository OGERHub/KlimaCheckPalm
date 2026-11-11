# site – Strang B: Standortaufbau

Baut den Standort so weit wie möglich aus offenen Daten auf (LoD2, OSM, ALKIS,
Baumkataster, Luftbild) und lässt den Rest in QGIS nachdigitalisieren. Ziel ist ein
Standortpaket nach `spec/standortpaket.md`.

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `standort.sh` | **ein Einstieg für alle Standorte** (siehe unten) |
| `gemeinsam/scripts/` | alle Skripte: Landesadapter `land_nrw.py`, `land_he.py`; gemeinsame Teile `quellen.py` (OSM, ALKIS, HTTP), `import_referenzen.py`, `gpkg_anlegen.py`, `modellkarte_aktualisieren.py`, `standortpaket_exportieren.py`, `hof_eintragen.py`, `standort_konfig.py`, `standort_mitte.py`; Leser `hessen_wfs.py`, `nrw_lod2/` |
| `gemeinsam/tests/` | Tests der Skripte (GIS-Teile brauchen fiona, rasterio, geopandas) |
| `helios-autoimport/` | **Standortordner** Heliosschule Köln (Land NRW): `standort.json`, Hofgrenze, QGIS-Projekt, `data/`, `inputs/` |
| `steinmuehle-autoimport/` | **Standortordner** Steinmühle Marburg (Land HE), gleich aufgebaut |
| `pilotimport-he-nrw/` | Pilotimport HE/NRW v0.1.6 (Befunde, eigene Tests; nutzt `gemeinsam/scripts/hessen_wfs.py`) |
| `qgis-stand-2026-10-30/` | Helios QGIS v0.1, zuletzt am 2026-10-30 gespeichert (verweist auf das v0.1-Datenformat) |

Ein Standortordner enthält nur Daten und Konfiguration, keinen Code. `land` in seiner
`standort.json` wählt den Landesadapter. Ein neuer Standort in NRW oder Hessen braucht nur einen
neuen Ordner; ein neues Bundesland einen neuen Adapter `gemeinsam/scripts/land_<land>.py`.
Heruntergeladene Daten (`inputs/`, `data/`) sind nicht im Repository.

## Bedienung

```bash
site/standort.sh site/steinmuehle-autoimport info                 # Land, Adapter, Mitte, Fenster, QGIS-Projekt
site/standort.sh site/steinmuehle-autoimport laden                # Daten holen, QGIS öffnen
site/standort.sh site/steinmuehle-autoimport laden --mitte 482911.9 5624335.3 --fenster 600
site/standort.sh site/steinmuehle-autoimport hof                  # Hof-GeoJSON nach campus_edit
site/standort.sh site/steinmuehle-autoimport export               # Standortpaket nach $KC_PAKETE/<name>
site/standort.sh site/helios-autoimport laden --ohne-baeume       # Adapteroptionen werden durchgereicht
```

`export` ohne Angaben nimmt `--ziel $KC_PAKETE/<name> --kern-ebene campus_edit --rand 100`;
eigene Angaben ersetzen die jeweilige Vorgabe. `--kein-qgis` lädt nur Daten.

## standort.json

| Feld | Bedeutung |
| --- | --- |
| `name`, `titel` | Paketname, Anzeigename |
| `land` | `NRW` oder `HE`, wählt `land_nrw.py` bzw. `land_he.py` |
| `gpkg`, `hof`, `qgis_projekt` | Kartierungs-GeoPackage, Hof-GeoJSON, QGIS-Projekt (relativ zum Ordner) |
| `puffer_m` | Rand um den Hof im Importgebiet |
| `mitte_epsg25832`, `fenster_m` | optional: Importgebiet zusätzlich als Quadrat um die Mitte (`laden --mitte`, `--fenster`) |
| `lizenz_geobasis`, `baumquelle`, `baumkataster_arcgis` | Lizenztext, Herkunft der Bäume, optional ein städtisches Baumkataster (ArcGIS, nur NRW-Adapter) |

## Bekannte Dubletten

`gemeinsam/scripts/nrw_lod2/` enthält `citygml_import.py`, `citygml_batch.py` und
`nrw_tile_download.py`; der Pilotimport hat eigene Kopien. Zusammenführen in Phase B1 (ROADMAP).
