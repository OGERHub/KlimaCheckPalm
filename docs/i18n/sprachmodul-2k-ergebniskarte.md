# Prüfbogen 11: Große Ergebniskarte und Kartenbedienung

Stand 05.12.2026, Branch `ergebniskarte`. Auftrag des Projektleiters vom 05.12.2026: rechts als Erstes eine große
Ergebniskarte mit allen erlaubten Größen in einem aufgeklappten Panel, darunter die bisherigen Panels; Klick auf eine
kleine Karte öffnet sie groß; links nur die Modellieransicht; Bedienung in den Karten; Kopplung links/rechts;
Wertetabelle je Zelle; Hilfeknöpfe ein- und ausblendbar. Englisch maschinell übersetzt, Durchsicht offen.

## A. Schritt 1: große Ergebniskarte

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.results.big_map` | Ergebniskarte | Result map | |
| `ui.results.big_map_hint` | Eine Größe groß und vollständig. Der Knopf „Groß“ an einer kleinen Karte unten öffnet sie hier. | One quantity, large and complete. The “Large” button on a small map below opens it here. | |
| `ui.results.big_map_canvas` | Große Ergebniskarte | Large result map | |
| `ui.map_window.big_label` | Groß | Large | |
| `ui.map_window.big` | In der großen Karte öffnen | Open in the large map | |

Klick in eine Karte setzt weiter Messpunkte; deshalb öffnet ein eigener Knopf „Groß“ in der Kartenleiste die große Karte.

## B. Kopplung der Karten

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.results.couple_maps` | Karten koppeln | Link maps | |
| `ui.results.couple_maps_title` | Zeiger der Karte links und der großen Ergebniskarte über die Lage koppeln | Link the pointer of the map on the left and the large result map by location | |

## C. Wertetabelle

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.results.values_table` | Werte an der Zelle | Values at the cell | |
| `ui.results.values_table_hint` | Fahre über die Karte links oder die große Karte. Gezeigt werden das Modell an dieser Stelle und alle geladenen Ergebnisgrößen. | Move the pointer over the map on the left or the large map. The table shows the model at this location and all loaded result quantities. | |
| `ui.results.values_load_all` | Alle Größen laden | Load all quantities | |
| `ui.results.values_copy` | Kopieren | Copy | |
| `ui.results.values_copied` | Tabelle kopiert. | Table copied. | |
| `ui.results.values_model` | Modell (Szenario links) | Model (scenario on the left) | |
| `ui.results.values_column_quantity` | Größe | Quantity | |
| `ui.results.values_column_value` | Wert | Value | |
| `ui.results.values_column_unit` | Einheit | Unit | |
| `ui.results.values_loading` | lade {done} von {total} … | loading {done} of {total} … | |
| `ui.results.values_loaded` | {count} Größen geladen | {count} quantities loaded | |
| `ui.results.values_column_section` | Abschnitt | Section | |

Die kopierte Tabelle (TSV) verwendet dieselben Spaltenköpfe in der Oberflächensprache.

## D. Panels verschieben (rechte Spalte)

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.panels.move_handle` | Ziehen verschiebt das Panel | Drag to move the panel | |
| `ui.panels.move_up` | Nach oben | Move up | |
| `ui.panels.move_down` | Nach unten | Move down | |
| `ui.panels.reset_order` | Standardreihenfolge | Default order | |
| `ui.panels.reset_order_title` | Panels wieder in der Standardreihenfolge anordnen | Arrange the panels in the default order again | |

## E. Hilfeknöpfe

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.page.help_buttons` | Hilfeknöpfe | Help buttons | |
| `ui.page.help_buttons_title` | Blendet die Erklärknöpfe (i) überall ein oder aus | Shows or hides the explanation buttons (i) everywhere | |

## F. Planungsschatten (eigene Geometrie, getrennt vom PALM-Schatten)

Der Schatten in der Modellieransicht ist eine eigene geometrische Vorschau (`core/klimacheck_core/schatten.py`), kein PALM-Ergebnis. Er wird deshalb als Planungsschatten bezeichnet. Geänderte Texte sind mit „geändert“ markiert.

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `ui.map.sun_shade` (geändert) | Planungsschatten (sofort, eigene Geometrie, kein PALM) | Planning shade (instant, own geometry, not PALM) | |
| `ui.map.shade_scope` (geändert) | Planungsschatten aus eigener Geometrie, nicht aus PALM. Nur Geometrie im gezeigten Gebiet, Himmel wolkenlos; Gebäude außerhalb werfen hier keinen Schatten. | Planning shade from KlimaCheck's own geometry, not from PALM. Clear sky. Only geometry within the displayed area is included. Buildings outside this area do not cast shadows here. | |
| `ui.map.shade_shown` | Bild {time} | image {time} | |
| `ui.map.shade_computing` | rechnet … | computing … | |
