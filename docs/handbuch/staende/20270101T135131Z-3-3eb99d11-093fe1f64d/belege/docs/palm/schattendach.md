# Schattendach

[English](schattendach.en.md)

Stand: 31.12.2026. Umfang und Rasterabbildung sind in
[DECISIONS](../../DECISIONS.md#schattendach-als-maßnahme-mit-freiem-luftraum-darunter-31122026)
festgelegt. Die Maßnahme bildet ein waagerechtes, lichtundurchlässiges Dach
ab. Sie ersetzt weder ein durchlässiges Sonnensegel noch eine elektrische
PV-Bilanz. Eine thermische Messgüte ist damit nicht nachgewiesen.

## Bedienung und Speicherung

In einem bearbeitbaren Szenario das Werkzeug **Schattendach** wählen, die
Unterkante in Metern über lokalem Grund eingeben und ein Rechteck, Polygon
oder einen Kreis zeichnen. Ein vorhandener Paket-Dachaufbau ist auswählbar;
ohne eigenen Aufbau gelten ausdrücklich PALMs Brückenvorgaben. Mit
Unterkante **0** wird das Dach in der gezeichneten Fläche entfernt.
Bestehende Gebäudezellen werden ausgelassen. Ein späterer Neubau ersetzt
dort das Schattendach. Belag und Bodenprofil unter dem Dach bleiben erhalten.

Die Maßnahme wird sofort im Szenario gespeichert und beim Laden erneut
angewendet. Die Karte kennzeichnet Dachzellen blau und zeigt bei der
Ablesung Unterkante und Dachaufbau zusätzlich zum Boden. Diese Kennzeichnung
ist keine berechnete Schattenfläche. Szenariokopie und Rückgängig verwenden
den regulären Maßnahmenweg.

Der Standort führt `schattendach_unterkante` und `schattendach_code` als
eigene Raster. Paketspeicherung, Ausschnitt, horizontale Verfeinerung und
Puffer erhalten die Felder; neue Pufferzellen enthalten kein Dach. Der
eingefrorene Domainexport enthält beide Raster. Die GeoPackage-Modellzellen
verweisen mit `schattendach_ref` auf den gewählten Paketsatz, getrennt von
`boden_ref`. Alte Pakete benötigen keine zusätzlichen Dateien.

## PALM-Abbildung und Grenzen

`palm_treiber.schattendach_geometrie` schreibt bei vorhandenen Dächern
`buildings_3d` mit `lod=2`, die PALM-Höhenachse `z`, eigene `building_id`
und `building_type=7`. Der gebundene
[PALM-Quellstand](../literatur/literatur.md#palm_src_docs_25_10)
`d0c15822` liest diese Schnittstelle in `topography_mod.f90`, Zeilen
767–803. Bei gleichzeitigem 2D-Feld verwendet PALM die 3D-Geometrie.
Zeilen 2034–2073 erhalten unter Typ 7 die Geländeform und setzen den
Körper über dem lokalen Gelände auf, ohne den Luftraum aufzufüllen.
Die Höhenachse folgt `init_grid.f90`, Zeilen 312–315.
Es wird kein PALM-Quellcode übernommen oder verändert (PALM: GPL-3.0).

Die Unterkante wird nach oben auf die nächste vertikale Rastergrenze
abgebildet. Der numerische Dachkörper belegt genau eine Rasterlage. Diese
Dicke ist keine reale Materialdicke; der gewählte thermische Dachaufbau
bleibt davon getrennt. Das Bauprotokoll nennt eingegebene und exportierte
Unterkante, Oberkante, betroffene Zellen und die Verwendung der
Brückenvorgaben. Derselbe Hinweis erscheint über `palm_anpassungen` in der
Oberfläche und in Berichten. Die numerische Dachoberkante geht mit dem
gewählten vertikalen Schichtabstand in die Domainhöhe ein.

Gewöhnliche Gebäude werden im gemischten 3D-Feld weiter als gefüllte
Baukörper abgebildet. Ohne Schattendach werden keine 3D-Gebäudedaten
hinzugefügt. Die Schattendachflächen sind vollständig fest, ohne Fenster-
oder Grünanteil. Die Strahlungs- und Wärmebilanz rechnet PALM; aus der
Darstellung eines massiven Baukörpers folgt keine nachgewiesene thermische
Eignung für ein dünnes Tuch. Der in DECISIONS eingeordnete
[BfS-Bericht](../literatur/literatur.md#suehring2024_uv_sonnenschutz)
liefert dafür keinen übertragbaren thermischen Gütenachweis.

## Nachweise

Das [Prüfrezept](../werkzeuge.md#16-schattendach-prüfen) trennt analytische
Geometrie-, Paket-/Export-, API- und JavaScript-Prüfungen vom echten
Browserweg. Der jeweils ausgeführte Stand und noch fehlende Nachweise
stehen in [STATE](../../STATE.md). Ein erfolgreicher Eingabebau ist weder
ein PALM-Lauf noch eine wissenschaftliche Validierung.
