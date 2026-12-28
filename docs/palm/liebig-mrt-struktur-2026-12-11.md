# Liebig: kantige Struktur in T_mrt am 11.12.2026 geprüft

## Gegenstand und Laufbezug

Lesende Diagnose vom 11.12.2026 mit Codecommit `1174a2b` am Lauf
`kc_liebig_ist_v0_2_0_3`, Projekt `liebig`, Szenario `ist`, gebaut am
07.12.2026. Untersucht wurde die Ausgabe für 15:00 Uhr, Modellzeit
21600,03 s seit dem Beginn um 9:00 Uhr. Dieser eingefrorene Modellstand
ist vom später korrigierten Projekt `palm_liebig_ist` zu unterscheiden.

Anlass war ein Bildschirmfoto mit kantigen niedrigen Werten um die im
Browser gesetzten Messpunkte. Die Browserpunkte liegen lokal im Browser;
ihre exakten Koordinaten wurden nicht aus dem Bild abgeleitet. Die unten
genannten Beispielstellen sind daher keine Zuordnung zu diesen Messpunkten.

## Technischer Befund

- Das dargestellte Feld ist `bio_mrt*_xy` aus PALM, nicht Lufttemperatur.
  Der Ergebnisleser liefert für diesen Zeitpunkt exakt dieselben Werte
  einschließlich derselben fehlenden Werte wie das direkt gelesene
  NetCDF-Feld nach Kernausschnitt und Umkehr der Zeilenorientierung.
- Die kantige Struktur ist bereits in den Rohdaten vorhanden. Die Oberfläche
  färbt Rasterzellen ein; sie erzeugt keine zusätzliche Kühlungsrechnung.
- Im auffälligen Ausschnitt enthält das Eingabemodell kantige Heckenstreifen
  mit Höhen von 2 und 4 m. Die zugehörigen LAD-Werte betragen etwa
  1,64 bis 3,28 m²/m³. Die SHA-256-Werte von `veg_typ.tif`,
  `veg_hoehe_m.tif` und `veg_lad.tif` stimmen mit den im Fallrezept
  eingefrorenen Prüfsummen überein. Das ist keine nachträgliche
  Änderung der Pflanzengeometrie.
- Die Struktur zeigt sich auch im kurzwelligen Strahlungsanteil der
  MRT-Berechnung und in der direkten Einstrahlung. Die Lufttemperatur
  zeigt das scharfkantige Muster nicht in vergleichbarer Stärke.

Zwei Beispielstellen aus demselben Ausschnitt, in Metern ab linkem und
unterem Rand des gedrehten Modellkerns; keine geografischen Ost-/Nordkoordinaten:

| Beispiel | Modell-x (m) | Modell-y (m) | T_mrt (°C) | Lufttemperatur 2 m (°C) | Kurzwelliger MRT-Anteil (W/m²) |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 45,5 | 216,5 | 33,16 | 33,03 | 38,49 |
| B | 45,5 | 204,5 | 57,32 | 33,37 | 263,62 |

## Fachliche Einordnung und Grenzen

T_mrt beschreibt Strahlungsbelastung. Ein Wechsel zwischen Sonne und
Schatten kann deshalb große Unterschiede erzeugen, ohne dass die Luft
entsprechend abkühlt. PALMs RTM berücksichtigt Gebäude- und
Vegetationsgeometrie sowie die Abschwächung der Strahlung in den
LAD-Rastervolumina; die Strahlungsrechnung und ihre räumliche sowie
Winkeldiskretisierung sind in
[Krč et al. (2021)](../literatur/literatur.md#kurc2021) beschrieben.
Die Eingabeauflösung dieses Laufs beträgt 1 m.

Die grobe kantige Pflanzengeometrie und die zugehörigen Strahlungsunterschiede
sind damit im Modellbestand nachvollziehbar. Das bestätigt weder die
Realitätsnähe der Heckenhöhen und Blattdichten noch die Genauigkeit jedes
Schattenrandes. Die Heckenparameter stammen aus dem
ENVI-met-Adapter und seinen Zuordnungen (Regeln heute in der
[Materialdatenbank](../materialdatenbank.md#regeln-für-materialwerte)), nicht aus
einer Messung dieser konkreten Hecken. Ein zusätzlicher Einfluss der
Strahlungsdiskretisierung ist mit dieser Diagnose nicht quantifiziert.

Vor einer Änderung sind die Heckenlage, ihre Höhen und Dichteannahmen gegen
den fachlich freigegebenen Modellstand zu prüfen. Eine Glättung der Karte
wäre kein Nachweis einer verbesserten Modellrechnung. Der geprüfte Lauf
wurde nicht verändert oder neu gerechnet; die Diagnose ist keine
empirische Validierung und keine vollständige Ergebnisabnahme.
