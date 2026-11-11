# Bewertung der externen Prüfung

Stand 11.11.2026. Bezug: [externe Prüfung](external-review.md), Basis Commit `72ea59f` bis `2002a21`.
Maßstab dieser Bewertung sind die Projektziele für die PALM-Kette: **Laufzeit** und **relativer
Vergleich von Szenarien** gehen vor absoluter Genauigkeit. Die Prüfung selbst sagt zu Recht,
dass bestandene Code- und Paritätsprüfungen keine empirische Validierung sind.

## Nachgeprüft

Drei Befunde mit Bezug auf PALM wurden im lokalen Quelltext PALM 25.10.1 (`d0c15822`)
nachgelesen und bestätigt:

- **E1** `biometeorology_mod.f90` Zeile 1510–1512 und 1524–1526: Windbetrag als Summe der Beträge
  der gemittelten Komponenten u, v, w, nicht als euklidischer Betrag. Das ist ein Fehler in PALM-BIO,
  nicht im Projektcode.
- **E7** `plant_canopy_model_mod.f90` Zeile 147: `plant_canopy_transpiration = .FALSE.` als Vorgabe;
  `fall_bauen.py` setzt den Schalter nicht.
- **E9** `plant_canopy_model_mod.f90` Zeile 1283–1295: `PCM0013` mit `requested_action = 1`
  (Abbruch, `message.f90` Zeile 23), wenn PCM an ist und LAD überall 0.

## Behoben

| Befund | Änderung | Prüfung |
| --- | --- | --- |
| E5 Raster verschoben oder anderes CRS | `lade_paket` vergleicht CRS jedes Rasters mit `paket.json` und den Ursprung mit dem Gebäuderaster; Abweichung ist ein Fehler | auf hal2 mit den Paket-Tests |
| E6 Innenhöfe gehen verloren | `pilot_import.footprint` übernimmt Innenringe; CityGML-Grundrisse aus `gml:exterior`/`gml:interior` je Polygon (beide Kopien) | neue Tests: 10 × 10 m mit 4 × 4 m Hof = 84 m² |
| E8 PT als PET bezeichnet | Bezeichnung „Gefühlte Temperatur PT“ in Ergebnissen und Anleitung | – |
| E9a LAD-Raster mit Paketweite statt Modell-dz | `paket_static` übergibt `dz` des Modellgitters an `pids_felder` | – |
| E9b PCM ohne Krone | `pcm_anpassen`: ohne LAD > 0 wird `&plant_canopy_parameters` aus dem p3d entfernt; `pcm_aktiv` steht in `<fall>_fall.json` | neuer Test |
| E10 Ergebnisroute 500 | lokaler Import verdeckte `_json` (Commit `85cd4c7`); unerwartete Fehler werden protokolliert und mit Text gemeldet | im Browser gegen den laufenden Server nachvollzogen |
| E11 frühe Startstunde | Ursprungszeit mit `timedelta` statt `replace(hour=…)` | – |
| E12 implizite Füllwerte | `cdf_lesen.py` maskiert ohne `_FillValue` den netCDF-Standardfüllwert | – |

## Folgerungen für den Komfort (E1, Z3)

Für den Szenarienvergleich ist E1 relevant: Der Fehler hängt von der Windrichtung relativ zum
Gitter ab und ist dort am größten, wo u und v ähnlich groß sind und w nicht klein ist, also an
Gebäuden und Kronen. Er hebt sich in einer Differenz Plan − Ist nicht sicher auf, wenn eine
Maßnahme die Strömung lokal umlenkt.

Umgesetzt ist im Oberflächenmodus ein eigener UTCI-Weg (`core/klimacheck_core/komfort.py`):
Polynom nach [Bröde et al. 2012](literatur/literatur.md#broede2012) über pythermalcomfort
([Tartarini und Schiavon 2020](literatur/literatur.md#tartarini2020)), derselbe Weg, den die
Prüfung im Legacy-Strang gegen Brödes Testdaten nachgerechnet hat, mit ausdrücklichem 10-m-Wind
aus dem Meteo-Profil.

**Vorschlag (Entscheidung offen):** denselben Weg auch für die LES verwenden, mit euklidischem
Windbetrag aus der gemittelten Ausgabe und einer dokumentierten Umrechnung auf 10 m. Dann rechnen
beide Modi UTCI gleich, E1 betrifft die Karten nicht mehr, und Z3 ist mit einer Konvention gelöst.
PALM-BIO bliebe als Vergleichsgröße.

## Entscheidungen offen

- **E7 Transpiration:** Für die Wirkung von Bäumen im Szenarienvergleich zählt die Kühlung durch
  Verdunstung. Vorschlag: `plant_canopy_transpiration = .T.` in einem Testlauf gegen den jetzigen
  Stand; Laufzeit und Differenz Ist/Plan vergleichen, dann entscheiden.
- **E4 Kontext außerhalb des Gebiets:** Gebäude außerhalb des dynamischen Gebiets werfen keinen
  Schatten mehr, die Puffer sind homogener Rasen. Für Helios mit hohen Nachbarbauten relevant.
  Möglichkeit: Gebäude im Puffer behalten statt Rasen, mit Laufzeitfolgen prüfen.

## Nur dokumentiert

- **E2, E3** betreffen den eingefrorenen Legacy-Strang (`legacy/`); keine Änderung dort.
- **Z1** Der idealisierte Antrieb ist ein synthetisches Szenario („heißer Tag“), keine Wiedergabe
  eines bestimmten Tages; die Methodenbeschreibung ist so zu lesen.
- **Z2** „Stufe 1 reicht“ gilt für den geprüften Fall (eine Stunde, ein Szenario), nicht allgemein.
- **Fehlende Nachweise** (Messvergleich, Konvergenz, Kinderphysiologie) bleiben offen und sind im
  [Softwarestand](softwarestand.md) geführt.
- Legacy-Test `test_tmrt3d.py` erwartet Version 0.7.0; Legacy bleibt eingefroren.
