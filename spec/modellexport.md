# Domain- und Modelleingabeexport, Version 1

Neue paketbasierte Fälle speichern beim Bau `<fall>_domain.nc`. Dieser Zustand
enthält den Standort **nach Maßnahmen und expliziter Baumauswahl**, einschließlich
des gewählten Umgebungsrings, vor PALM-Puffer und Fallanpassungen. Das Bauprotokoll
bindet die Datei per SHA-256. Export liest diesen Stand; spätere Projektänderungen
wirken nicht darauf. Altfälle und direkte Legacy-Static-Fälle ohne Standortzustand
werden nicht aus aktuellen Projektdateien rekonstruiert.

## Domain-NetCDF

Formatkennung `KlimaCheck-Domain-1`, vollständige skalare Standortfelder,
Parameterbäume, Pflanzen, Paketmaterialien, Katalog und Kontext als JSON-Attribute.
Alle vorhandenen Standortarrays liegen mit ursprünglichem numerischem Datentyp
unter `/domain`; fehlende optionale Felder bleiben `null`. Boolean wird als
`uint8` mit Ursprungsdatentyp markiert. Gebäude-/Vegetationshöhen sind über Grund;
Geländehöhen behalten den Bezug des Pakets. Es wird kein Höhenbezug erfunden.

Zellmitten `/ost` und `/nord` in Metern, EPSG/WKT und affine Transformation in
`/crs`; Drehung wie im Standortvertrag. Zeile 0 ist Modell-Norden. Kennungen sind
ausdrücklich Codes, keine Stoffeigenschaften. Das ist eine benannte eigene
NetCDF-Struktur, keine Zusage vollständiger CF-Konformität oder eines PALM-Drivers.

## GeoPackage für QGIS

| Ebene/Tabelle | Inhalt |
| --- | --- |
| `modellzellen` | Polygon pro Rasterzelle; sämtliche gespeicherten Rasterattribute, Zeile/Spalte und Materialverweise für Boden, Wand und Dach |
| `domain` | vollständiger Umriss des gespeicherten Gebiets einschließlich Kontext |
| `baeume`, `pflanzen` | Punktpositionen und vollständige Parameter als JSON, auch leere Ebenen |
| `materialien` | nicht räumliche Tabelle; eindeutige Referenz, Bereich, Code, Name, Herkunft und vollständiger Definitionssatz als JSON |
| `metadaten` | skalare Standortangaben, Katalog und eingefrorener Kontext als JSON |

Materialreferenzen unterscheiden `katalog:boden:…`, `paket:boden:…` und
`paket:gebaeude:…`; Vorgaben und unbekannte Zuordnungen sind ausdrücklich benannt.
Zuordnung in QGIS über `boden_ref`, `wand_ref`, `dach_ref` auf `materialien.referenz`.
Die Polygone erhalten jede Rasterkante, ohne Glättung oder Zusammenfassung.
Gebäudehöhe plus Gelände und Wand-/Dachcodes ergeben eine 2,5D-Beschreibung;
ursprüngliche CAD-Fassaden oder verlorene Importgeometrie werden nicht erfunden.
Änderungen in QGIS werden nicht automatisch in gespeicherte Fälle zurückgespielt.

## Vollständiges NetCDF-Eingabearchiv

Formatkennung `KlimaCheck-Eingabearchiv-1`. **Vollständig bezieht sich auf die
vorbereiteten Falleingaben**, nicht auf sämtliche Rohdatenquellen oder Ausgaben.
Enthalten sind alle Dateien unter `INPUT/` und, sofern vorhanden,
die fallbezogenen Quellen unter `USER_CODE/`. Dazu kommen Rezept,
Bauprotokoll, eingefrorenes
Wetter/Szenario, Kennzeichnung, Domainzustand, Kernmaske, Meteo-YAML sowie gegebenenfalls
Strahlungsaufbereitung und Webprofil. Die vorhandenen Dateien unter
`<fall>_paketstand/` und das Analysepaket gehören zum Ausgabe- und Ablageweg
des [Laufs](../docs/ablage.md#pakete-zum-auswerten-und-nachrechnen).
Originaldateien des Eingabearchivs liegen bytegetreu unter
`/dateien/datei_…/inhalt` mit relativem Pfad und SHA-256; `manifest_json` zählt sie auf.
Rezept und Bauprotokoll stehen zusätzlich als lesbare JSON-Attribute bereit.

NetCDF-Static, Dynamic und Domain stehen zusätzlich als native Gruppen unter
`/modell/static`, `/modell/dynamic`, `/modell/domain`. Dimensionen einschließlich
unbegrenzter Zeitachsen, Variablen, Füllwerte, Packparameter und Attribute bleiben
erhalten; absolute Koordinatenverweise werden auf den Gruppenpfad umgesetzt.
Die bytegetreuen Originale erhalten auch das ursprüngliche Dateiformat. Diese
Doppelablage kostet Speicherplatz, hält das Archiv aber direkt lesbar und exakt
extrahierbar. Nicht unterstützte komplexe Typen führen zu einem sichtbaren Fehler.

Eine LES ohne fertigen Dynamic Driver wird als unvollständig zurückgewiesen.
Während laufender/wartender Fälle ist der Gesamtexport gesperrt, weil die
Vorbereitung Eingaben schreiben könnte; Domainexport bleibt möglich.
Fehlendes/verändertes Fallrezept beziehungsweise ein veränderter Domainhash
sperrt den betreffenden Export. Dateien außerhalb des Jobordners werden nicht
über Symlinks verfolgt. Das Archiv ist kein direkt startbares PALM-Verzeichnis;
absolute Quellenpfade im Originalrezept werden nicht heimlich umgeschrieben.

Alle Schreiber veröffentlichen erst fertig geschlossene Dateien und überschreiben
kein vorhandenes Ziel. GeoPackage-Zellen werden gestreamt; NetCDF-Kopierblöcke und
Originaldateiblöcke sind auf 1 MiB begrenzt. Im Web gilt dieselbe NetCDF-Sperre wie
für Ergebniszugriffe. Synthetische Rundlauf-, Raumbezugs-, Material-, Hash- und
Rechtetests prüfen diese Verträge; keine physikalische Modellvalidierung.

Webzugang: **Simulation → gespeichertes Fallrezept → Domain und Modelleingaben
herunterladen**. Siehe [Fallrezept](fallrezept.md).
