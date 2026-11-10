# validation – Prüfstand

Jeder Baustein wird gegen etwas geprüft, das nicht aus dem eigenen Code stammt.
Messdaten liegen nicht im Repository; je Fall gibt es ein Ladeskript und eine
Auswertung. Ergebnisse kommen mit Datum und Commit nach `ergebnisse/`.

## Stufen

| Stufe | Fall | Prüft | Kriterium (Vorschlag) |
| --- | --- | --- | --- |
| 0 | Analytisch: Sonnenstand, Periodenlösung der Wärmeleitung, SVF Straßenschlucht, isothermer Hohlraum | Antrieb, Leitung, Geometrie, Radiosity | siehe ROADMAP |
| 1 | Göteborg: Kronenhuset, Gustav Adolfs torg (SOLWEIG-Validierungsdaten) | Strahlung, Tmrt | Tmrt RMSE ≤ 4 K, Bias ≤ ± 1,5 K |
| 1 | Göteborg GVC (Hof mit Bäumen) | Kronen | Kdown im Kronenschatten im gemessenen Bereich |
| 1 | Lindenberg (DWD), Sommer | Bodensäule | Bias 5 cm ≤ ± 1,5 K, Tagesgang ≥ 70 % |
| 2 | Urban-PLUMBER: London-KingsCollege, Helsinki-Kumpula | Wärmeströme | H tags r ≥ 0,9 |
| 2 | Cabauw (KNMI), Juli 2006 | Gras, H/LE | Bowen-Verhältnis < 1 |
| 2 | Steinmühle: KlimaCheck, ENVI-met, Micro-Klima | Gesamtsystem (Modellvergleich) | Szenarioeffekte gleiche Richtung und Größenordnung |
| 2 | Heliosschule gegen Landsat-Oberflächentemperatur (Daten im Schülerlabor-Ordner `lst-koeln/`) | Oberfläche tags | Rangfolge der Flächenarten wie Landsat |

## Herkunft der Testfälle

Die Testfälle sind bekannte, öffentlich zugängliche Datensätze und
Referenzlösungen. Zugang und Lizenz jedes Datensatzes werden beim Einrichten des
Falls geprüft und hier verlinkt.

Einleser und Auswertungen werden in diesem Repository selbst geschrieben. Wird
Code aus einem anderen Projekt übernommen, etwa aus dem Jugend-forscht-Projekt Micro-Klima, wird
vorher der Autor gefragt und die Herkunft im Code vermerkt.
