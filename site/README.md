# site – Strang B: Standortaufbau

Baut den Standort so weit wie möglich aus offenen Daten auf (LoD2, OSM, ALKIS,
Baumkataster, Luftbild) und lässt den Rest in QGIS nachdigitalisieren. Ziel ist ein
Standortpaket nach `spec/standortpaket.md`.

## Aufbau

Über **Untersuchungsgebiet → OpenData importieren** können Zugänge mit
Projektverwaltungsrecht ein Standortpaket für Hessen oder Nordrhein-Westfalen
anlegen. Gib den Mittelpunkt in WGS84-Koordinaten ein. Breite und Länge geben den Auswertekern in Metern an. Der
Paketbau ergänzt auf jeder Seite 100 m Kontext und schreibt das neue Projekt
nach erfolgreicher Prüfung in die Datenablage. Eine vorhandene Projektkennung
wird nicht überschrieben.

Der Webimport verwendet die gleichen Landesadapter und den gleichen Paketbau
wie der Kommandozeilenweg. Der Herkunftsnachweis und der Abrufbericht stehen im
Projekt. Pflichtfehler beim Abruf oder beim Export verhindern die Freigabe.
Fehlende optionale Geodaten werden gemeldet. Die Materialkarte enthält
automatische Vorschläge und gegebenenfalls Standardbeläge. Der Paketbau
berücksichtigt derzeit Höhen über Grund. Ein digitales Geländemodell und
vollständige Baumparameter können separat ergänzt werden.
[Quellenmatrix und Abrufstatus](../docs/opendata-abruf.md)

| Ordner | Inhalt |
| --- | --- |
| `standort.sh` | **ein Einstieg für alle Standorte** (siehe unten) |
| `gemeinsam/scripts/` | alle Skripte: Landesadapter `land_nrw.py`, `land_he.py`; gemeinsame Teile `quellen.py` (OSM, ALKIS, HTTP), `import_referenzen.py`, `gpkg_anlegen.py`, `modellkarte_aktualisieren.py`, `standortpaket_exportieren.py`, `hof_eintragen.py`, `standort_konfig.py`, `standort_mitte.py`; Leser `hessen_wfs.py`, `nrw_lod2/` |
| `gemeinsam/tests/` | Tests der Skripte (GIS-Teile brauchen fiona, rasterio, geopandas) |
| `helios-autoimport/` | **Standortordner** Heliosschule Köln (Land NRW): `standort.json`, Hofgrenze, QGIS-Projekt, `data/`, `inputs/` |
| `steinmuehle-autoimport/` | nur noch README zum Hessen-Adapter; Standortordner und Paket sind seit 14.11.2026 das Projekt `opendata_steinmuehle` im Datenordner |
| `qgis-stand-2026-10-30/` | Helios QGIS v0.1, zuletzt am 2026-10-30 gespeichert (verweist auf das v0.1-Datenformat) |

Ein Standortordner enthält nur Daten und Konfiguration, keinen Code. Er gehört in den Datenordner:
für Projekte ist er `<KC_DATEN>/projekte/<projekt>/eingaben`, gesteuert über `site/projekt.sh <projekt>
laden | hof | modellkarte | basis` (Quelle `download` im Standortrezept, [Ablage](../docs/ablage.md)).
`helios-autoimport/` ist noch nicht umgezogen. `land` in seiner
`standort.json` wählt den Landesadapter. Ein neuer Standort in NRW oder Hessen braucht nur einen
neuen Ordner; ein neues Bundesland ein Quellenrezept und einen Adapter `gemeinsam/scripts/land_<land>.py`.

## Quellenrezepte der Länder

`gemeinsam/laender/<land>.json` (vorhanden: `he.json`, `nrw.json`) hält je Land die Quellen fest:
LoD2, ALKIS-Nutzung, DOP (Luftbild im QGIS-Projekt) und DGM1. Für jede Quelle stehen dort Art,
Adresse, Titel, Featuretyp, Ebenen oder Kachelmuster, Lizenz und ein Beleg mit Lesedatum.
Die Adapter und ihre Module (`hessen_wfs.py`, `nrw_lod2/nrw_tile_download.py`) lesen Adressen,
Featuretyp und Kachelmuster aus dem Rezept (`gemeinsam/scripts/laender.py`); im Code stehen keine
Dienstadressen mehr. `gemeinsam/tests/test_laender.py` prüft zusätzlich, dass die QGIS-Projekte
dieselben DOP-Adressen und -Ebenen verwenden.

Live-Prüfung gegen die Dienste, auf dem eigenen Rechner:

```bash
$PY site/gemeinsam/scripts/laender_pruefen.py [he nrw] [--json bericht.json]
```

Geprüft werden Erreichbarkeit, Titel, Featuretyp bzw. Ebenen, das Lizenzmerkmal in den
Capabilities und bei Download-Verzeichnissen die `index.json` mit Kacheln nach dem Muster.
Stand 13.11.2026: alle Quellen bestehen, auch das DGM1 beider Länder (Hessen als WCS `he_dgm1`,
NRW als GeoTIFF-Kacheln). Neue Browserimporte übernehmen DGM1 für den Kern samt Rand.
Im bestehenden Kommandozeilenweg aktiviert `"dgm1": true` in `standort.json` den Abruf
und die Übernahme beim nächsten Paketbau. Das Raster muss die gesamte Paketfläche abdecken.
Heruntergeladene Daten (`inputs/`, `data/`) sind nicht im Repository.

## Bedienung

```bash
# Projekte (Standortordner = <KC_DATEN>/projekte/<projekt>/eingaben)
site/projekt.sh opendata_steinmuehle laden                        # Daten holen, QGIS öffnen
site/projekt.sh opendata_steinmuehle laden --mitte 482911.9 5624335.3 --fenster 600
site/projekt.sh opendata_steinmuehle hof                          # Hof-GeoJSON nach campus_edit
site/projekt.sh opendata_steinmuehle basis                        # Paket bauen, prüfen, sicher ersetzen
# Standortordner ohne Projekt (Helios, noch nicht umgezogen)
site/standort.sh site/helios-autoimport info                      # Land, Adapter, Mitte, Fenster, QGIS-Projekt
site/standort.sh site/helios-autoimport laden --ohne-baeume       # Adapteroptionen werden durchgereicht
site/standort.sh site/helios-autoimport export                    # Standortpaket nach $KC_PAKETE/<name>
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
| `baumquelle`, `baumkataster_arcgis` | Herkunft der Bäume, optional ein städtisches Baumkataster (ArcGIS, nur NRW-Adapter); Lizenz und Beleg der Gebäudedaten kommen aus dem Länderrezept (`gemeinsam/laender/<land>.json`, Quelle `lod2`) |

## Pilotimport HE/NRW

Der Pilotimport v0.1.6 (Oktober 2026) ist durch die Landesadapter in `gemeinsam/scripts` abgelöst
und am 14.11.2026 gelöscht; er steht im git-Verlauf vor Commit `e38e93b` unter
`site/pilotimport-he-nrw`. Die CityGML-Leser gibt es nur noch in `gemeinsam/scripts/nrw_lod2/`.
