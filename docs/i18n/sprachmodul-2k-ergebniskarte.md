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

## F. Planungsschatten (entfernt)

Der Planungsschatten (`core/klimacheck_core/schatten.py`, `/api/schatten`) wurde mit `d59775b` entfernt
(DECISIONS 05.12.2026). Seine Texte sind aus beiden Katalogen gestrichen: `ui.map.shade`, `ui.map.shade_scope`,
`ui.map.shade_shown`, `ui.map.shade_computing`, `ui.map.sun_shade`, `ui.map.sun_direction`, `ui.map.sun_below`,
`ui.map.sun_hours`, `ui.map.clock`, `ui.map.cell.direct_sun`, `ui.map.cell.sun_hours`,
`ui.page.t_schattenwurf_zur_uhrzeit`, `ui.page.t_sonnenstunden_am_tag`, `ui.page.schattenplay_title`,
`ui.page.t_uhrzeit_ortszeit_sommerzeit_am_tag`, `ui.js.abspielen`, `ui.js.anhalten`. Nichts zu prüfen.

## G. Direkte Sonne und Sonnenstunden aus PALM (`rtm_rad_inswdir_up`)

Alle drei Größen in der Gruppe „Strahlung“ stammen aus derselben 3D-Ausgabe `rtm_rad_inswdir_up` (W/m², Boden und Dächer).

| Schlüssel | Deutsch | Englisch (maschinell) | OK? |
|---|---|---|---|
| `quantity.sw_dir.title` | Direkte Sonnenstrahlung | Direct solar radiation | |
| `quantity.sw_dir.explanation` | Direkte Sonnenstrahlung auf Boden und Dächer aus dem PALM-Strahlungsmodell. Im vollen Gebäudeschatten 0 W/m², unter Baumkronen je nach Blattdichte reduziert, auf offenen Flächen maximal. | Direct solar radiation reaching the ground and roofs from the PALM radiation model. It is 0 W/m² in full building shade, reduced beneath tree crowns according to leaf density, and maximal on open surfaces. | |
| `quantity.direct_sun.title` | Direkte Sonne | Direct sun | |
| `quantity.direct_sun.explanation` | Anteil der direkten Sonne auf Boden und Dächer im Vergleich zu einer unverschatteten waagerechten Fläche zur selben Uhrzeit: 0 % im vollen Schatten, 100 % in voller Sonne, dazwischen Teilschatten durch Baumkronen. | Share of direct sun reaching the ground and roofs relative to an unshaded horizontal surface at the same time: 0% in full shade, 100% in full sun, with partial shade beneath tree crowns in between. | |
| `quantity.sun_hours.title` | Sonnenstunden | Sunshine duration | |
| `quantity.sun_hours.explanation` | Summe der Stunden im Lauf (höchstens ein 24-Stunden-Tag), in denen die direkte Strahlung senkrecht zur Sonne 120 W/m² überschreitet (Schwelle nach WMO; unter 3° Sonnenhöhe zählt keine Sonne). Gezählt wird je Ausgabezeit; ein Wechsel Sonne/Schatten ist um bis zu ein halbes Ausgabeintervall unsicher. In der LES nur das Lauffenster. (geändert) | Sum of hours in the run (at most one 24-hour day) during which direct normal irradiance exceeds 120 W/m² (WMO threshold; no sunshine is counted below 3° solar elevation). Counted per output time; a change between sun and shade is uncertain by up to half an output interval. In LES only the simulated window. | |
| `quantity.variant.run_sum_wmo` | Summe über den Lauf, WMO > 120 W/m² ab 3° | sum over the run, WMO > 120 W/m² from 3° | |
| `ui.results.old_palm_shade` | Direkte Sonne und Sonnenstunden (PALM): nicht ausgegeben, neuer Lauf nötig. | Direct sun and sunshine duration (PALM): not in output; a new run is required. | |
| `msg.results.missing_origin_time` | Lauf {case_id}: Referenzzeit (origin_time) für den Sonnenstand fehlt. | Run {case_id}: reference time (origin_time) for solar position is missing. | |
| `msg.results.missing_origin_location` | Lauf {case_id}: geografische Lage (origin_lat, origin_lon) für den Sonnenstand fehlt. | Run {case_id}: geographic location (origin_lat, origin_lon) for solar position is missing. | |
| `ui.topic.sonne.title` | Direkte Sonne, Schatten und Sonnenstunden (PALM) | Direct sun, shade and sunshine duration (PALM) | |
