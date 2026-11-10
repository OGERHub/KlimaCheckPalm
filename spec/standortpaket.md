# Standortpaket – Entwurf 0.1

Stand 2026-11-10, Entwurf. Das Standortpaket ist die einzige Schnittstelle zwischen
Strang B (`site/`) und Strang A (`core/`). Es enthält genau das, was die Physik
braucht (Ausbauliste, Abschnitt „Datenbedarf an Strang B“).

## Aufbau

Ein Ordner je Standort:

| Datei | Inhalt | Pflicht |
| --- | --- | --- |
| `paket.json` | Kopfdaten: Name, Breite, Länge, Zeitzone, CRS (EPSG-Code), Rasterursprung, Zellgröße in m, Spalten, Zeilen, Nordrichtung, Randzonenbreite in m, Erstellungsdatum, Quellen | ja |
| `gebaeude_hoehe_m.tif` | Gebäudehöhe über Grund, 0 = kein Gebäude | ja |
| `boden_code.tif` | Bodenmaterial als Code des Materialkatalogs | ja |
| `herkunft.tif` | Je Zelle: 1 geprüft, 2 automatisch, 3 Fallback | ja |
| `gebaeude.gpkg` | Grundrisse mit Dach- und Fassadenklasse (Ziegel, Beton, Lehm, Glas; gedämmt ja/nein) und Herkunft | ja |
| `baeume.gpkg` | Punkte: Höhe, Kronenansatz, Kronenradius in m, Dichteklasse oder Art, Herkunft | ja (darf leer sein) |
| `gelaende_m.tif` | Geländehöhe | nein |
| `wetter.epw` oder `wetter_try.dat` | Stündlicher Antrieb | nein (sonst Clear-Sky-Tag) |

Alle Raster haben dasselbe Gitter. Die Randzone gehört zum Gitter und wird in
`paket.json` nur über ihre Breite markiert.

## Regeln

- Keine erfundenen Werte: Was unbekannt ist, wird als Fallback markiert oder fehlt.
- Bäume ohne Maße werden nicht mit Standardkronen aufgefüllt, sondern gemeldet.
- Der Materialkatalog (Codes, Albedo, Emissionsgrad, Schichtaufbau, z0, z0h,
  Verdunstungsklasse) liegt in `core/` und ist versioniert; `paket.json` nennt die
  Katalogversion.

## Offen

- Format des Testreferenzjahrs (TRY) des DWD und Umgang mit Zeitzone und Sommerzeit
- Darstellung von Dachformen: mittlere Höhe je Zelle oder Traufe und First
- Mindestgröße der Randzone
