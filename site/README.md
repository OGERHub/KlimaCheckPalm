# site – Strang B: Standortaufbau

Baut den Standort so weit wie möglich aus offenen Daten auf (LoD2, OSM, ALKIS,
Baumkataster, Luftbild) und lässt den Rest in QGIS nachdigitalisieren. Ziel ist ein
Standortpaket nach `spec/standortpaket.md`.

Übernommen am 2026-11-10, unverändert bis auf entfernte Caches:

| Ordner | Herkunft | Inhalt |
| --- | --- | --- |
| `helios-autoimport/` | Helios QGIS-Autoimport v0.2 | Automatischer Import NRW, QGIS-Projekt, Materialraster, Qualitätsbericht |
| `steinmuehle-autoimport/` | Steinmühle (Marburg) Autoimport v0.1 | Hessen-Adapter: INSPIRE-3D-Gebäude, ALKIS vereinfacht, OSM, DOP-WMS; nutzt die Helios-Skripte über `KC_SITE_ROOT`/`standort.json` |
| `pilotimport-he-nrw/` | Pilotimport HE/NRW v0.1.6 | Pilotgebiete Steinmühle und Heliosschule, Hessen-WFS, CityGML, Befunde |
| `qgis-stand-2026-10-30/` | Helios QGIS v0.1, zuletzt am 2026-10-30 gespeichert | QGIS-Projekt mit deinen letzten Bearbeitungen; verweist auf das v0.1-Datenformat |

Heruntergeladene Daten (`inputs/`, `data/`, LoD2-Kacheln) sind nicht im Repository;
sie entstehen beim Ausführen der Importskripte.

## Export als Standortpaket

`helios-autoimport/scripts/standortpaket_exportieren.py` schreibt aus dem
Kartierungs-GeoPackage ein Standortpaket nach `spec/standortpaket.md`
(siehe [docs/softwarestand.md](../docs/softwarestand.md), Abschnitt 7).
`helios-autoimport/scripts/gpkg_anlegen.py` legt das leere GeoPackage an,
falls es fehlt.

## Bekannte Dubletten

`helios-autoimport/scripts/nrw_lod2/` enthält `citygml_import.py`,
`citygml_batch.py` und `nrw_tile_download.py` bytegleich zu `pilotimport-he-nrw/`.
Sie werden in Phase B1 (ROADMAP) zu einem Paket `site/klimacheck_site` zusammengeführt.

### Mehrere Standorte

Die Skripte unter `helios-autoimport/scripts/` lesen ihre Standortangaben aus
`standort_konfig.py`. Ohne weitere Angaben gelten die Helios-Vorgaben. Ist
`KC_SITE_ROOT` gesetzt, liest das Modul `standort.json` aus diesem Ordner
(Name, Titel, GeoPackage, Hof-Umriss, Puffer, Bundesland, Lizenztext,
Baumquelle). `steinmuehle-autoimport/scripts/autoimport_steinmuehle.py` setzt
die Variable selbst und ersetzt nur die NRW-spezifischen Schritte (LoD2,
ALKIS-Featuretyp) durch Hessen-Abrufe.
