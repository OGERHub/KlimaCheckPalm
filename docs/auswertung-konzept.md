# Auswertung: gemeinsame Werkzeuge

Stand 15.11.2026, Konzept, nichts davon umgesetzt. Diskutiert mit dem Projektleiter am 15.11.2026. Zwei Vorhaben
nutzen diese Werkzeuge mit **unterschiedlicher Stoßrichtung** und werden getrennt geführt:

- [Paper: Auswertungen für das Software-Metapaper](paper/auswertung.md): zeigt, dass KlimaCheck seine eigenen
  Schritte richtig ausführt und nachvollziehbar macht. Keine Forschungsaussage über Modelle oder Maßnahmen.
- [Studie A: Wann reicht welches Modell?](studien.md#2-studie-a-steinmühle-jugend-forscht--wann-reicht-welches-modell)
  (Jugend forscht): eine Forschungsfrage über Modellstufen, Datenstufen, Lagen und Maßstäbe.

Hier steht nur, was beide brauchen.

## 1. Szenario-Paket je Fall

**Referenz** ist die beim Anlegen eingefrorene Szenariobeschreibung für PALM (`<fall>_szenario.json`) und der
daraus gebaute Static Driver. **Die GIS-Fassung** wird beim Fallbau aus genau diesem JSON erzeugt, nie von Hand,
und trägt dessen Prüfsumme; beide liegen zusammen im Paket des Falls:

- GeoPackage: Maßnahmen wie gezeichnet (Typ, Material, Höhe, Krone …), Bäume als Punkte, Zonen, Hofgrenze;
- Raster (GeoTIFF oder CF-NetCDF, EPSG:25832): Modellzustand nach den Maßnahmen (Belag, Vegetation,
  Gebäudehöhe, Blattflächendichte als Säulensumme) und Unterschied zur Basis;
- der Static Driver als eingefrorenes Original.

Kein Rückweg nach QGIS (Entscheidung 15.11.2026): QGIS ist Rohzulieferer oder Quelle des Standortpakets; was dort
geschah, steht in dessen Herkunft (`rezept.json`, `export_bericht.json`, `eingaben.sha256`).

## 2. Lauf- und Vergleichsbericht

Basisdokument zu einem Lauf bzw. einem Vergleich, menschenlesbar, einmal am Ende erzeugt und nicht überschrieben
(PDF/A oder HTML). Inhalt:

- alle PALM-Parameter einschließlich der Vorgaben, zitiert aus `MONITORING/<fall>_parin` und `_header` (PALM
  schreibt beide selbst), statt einer eigenen Liste;
- von KlimaCheck: Standortpaket mit Prüfsumme, Szenario, Antrieb mit Herkunft, Modellanpassungen
  (`palm_anpassungen`, z. B. z0), Code-Stand, PALM- und PALM-meteo-Version, Rechenzeit;
- Ergebnisse je Zone, Karten, Tagesgänge; Grenzen.

**Sicherung:** Manipulation soll auffallen, verhindern lässt sie sich nicht. Prüfsummen aller Eingaben und des
Datenpakets im Bericht, die Prüfsumme des Berichts im git des Datenordners. Daneben das Datenpaket (GeoTIFF,
GeoPackage, CSV, Herkunft).

## 3. Zonen

Digitalisierte Flächen (Aufenthaltsfläche, Bank, Maßnahmenfläche, Innenhof, Hof) als GeoPackage im Projekt,
bearbeitbar in QGIS und in der Oberfläche. Beschreibende Statistik je Zone und Ausgabezeit: Mittel, Perzentile,
Flächenanteil je UTCI-Klasse ([Bröde et al. 2012](literatur/literatur.md#broede2012)).

**Offen:** eine Leitkennzahl über Fläche und Zeit (etwa Fläche × Stunden über UTCI 32 °C) nur, wenn sie in der
Literatur belegt ist; sonst heißt sie ausdrücklich „beschreibende Summe“.

## 4. Analyseebenen

| Ebene | Frage | Werkzeug |
| --- | --- | --- |
| Vergleichbarkeit | Darf man A − B deuten? | gleiches Gitter, Antrieb, Fenster, Modus; Modellanpassungen offen; Rauschschwelle aus einem Paar gleicher LES mit anderer Zufallsfolge |
| Makro | Wie viel, wo im Großen? | Zonenstatistik, Verteilungen, UTCI-Klassen |
| Prozess | Warum? | UTCI-Zerlegung: in A je eine Eingangsgröße (Luft, T_mrt, Wind, Feuchte) durch die von B ersetzen; Energiebilanz je Zone; Wechselwirkung aus einem 2×2-Plan (kombi − a − b + ist) |
| Mikro | Wie stark, wie weit? | Unterschied über dem Abstand zur Maßnahmenfläche (Ringe) und nach Richtung; Reichweite = Abstand, ab dem der Unterschied unter der Rauschschwelle liegt |

A − B ist schon umgesetzt: Zelle für Zelle zur gleichen Ortszeit (`server.py`, `ergebnis`); unter „Maßnahmen
vergleichen“ ist A die Variante, B die Basis. Die Rauschschwelle wird noch nicht angewandt.

## 5. Projektschritt `wind`

Vor den Standardfällen eines Projekts: Häufigkeit der Kombination Hitze, Schwachwind und hohe Feuchte an nahen
DWD-Stationen (Marburg: Cölbe und Gießen, gleiche Achse), stündlich, fester Zeitraum, mit Herkunft. Die Richtung
nur für die windigeren Hitzestunden. Hitzestunden sind nicht unabhängig (wenige Episoden je Wetterlage):
Unsicherheit über Episoden schätzen, nicht über Stunden. Ergebnis: die Standardlagen des Projekts, eine
Schwachwind-Hitzelage als Hauptfall und eine Lage mit der häufigsten Anströmung bei Hitze als Gegenprobe.

**Offen:** Schwellen für „schwach“ und „feucht“ (Wind, Taupunkt oder relative Feuchte) aus der Literatur oder als
benannte Projektfestlegung; Zeitraum. Später optional ERA5-Land am Gitterpunkt (großräumige Anströmung gegen
Kanalisierung im Tal) und die objektive Wetterlagenklassifikation des DWD. Voranalyse des Projektleiters
(Windrosen aller Stunden, ohne Hitzebedingung): Repository `gisma/LV-19-d19-006-25-R`,
`src/S2_features/02-3_processing_burgwald-dwd-windfield.R`.

## 6. Wer braucht was, wann

| Werkzeug | Paper | Studie A | braucht Läufe |
| --- | --- | --- | --- |
| Szenario-Paket | ja (Reuse, Archiv) | ja | nein |
| Bericht | ja (Qualitätskontrolle, Reuse) | ja | ein fertiger Fall |
| Zonen | Hof und Maßnahmenflächen | Bank, Innenhof, Hof | nein |
| Makro | ja | ja | ja |
| Prozess | Demonstration an einem Fall | Kern | LES und Rauschschwelle |
| Mikro | Demonstration an einem Fall | Kern | LES und Rauschschwelle |
| `wind` | nein (Demofall idealisiert, als Grenze nennen) | ja, bestimmt die Lagen | nein |

Reihenfolge der Umsetzung (Vorschlag): Szenario-Paket, Bericht, Zonen, `wind`; Prozess und Mikro, sobald die
ersten LES und die Rauschschwelle vorliegen.
