# Auswertung: gemeinsame Werkzeuge

Ausgangspunkt war der Entwurf vom 15.11.2026. Szenariopakete und Lauf- und Vergleichsberichte sind im Code vorhanden. Diskutiert mit dem Projektleiter am 15.11.2026. Zwei Vorhaben
nutzen diese Werkzeuge mit **unterschiedlicher Stoßrichtung** und werden getrennt geführt:

- Paper: Auswertungen für das Software-Metapaper (internes Archiv): zeigt, dass KlimaCheck seine eigenen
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

**Umgesetzt (0.9.25):** `core/klimacheck_core/szenario_paket.py`, aufgerufen von `fall_bauen.py` für jeden Fall
mit Standortpaket und Szenario; Ordner `<job>/<fall>_szenario_paket/` mit `massnahmen.gpkg` (Ebenen
`massnahmen`, `massnahmen_punkte`, `baeume`, `pflanzen`, `untersuchungsgebiet`), `zustand.tif`,
`unterschied.tif` (Szenario − Basis, Band `geaendert`) und `paket.json` (SHA-256 des Szenarios und aller Dateien,
Code-Stand). Der Static Driver liegt daneben in `INPUT/` und steht mit Prüfsumme im Laufbericht. Ein Fehler beim
Schreiben bricht den Fall nicht ab, er steht als `szenario_paket.fehler` in `<fall>_fall.json`. Noch nicht: Zonen
(Abschnitt 3); das Untersuchungsgebiet ist vorerst der Kern ohne Umgebungsring.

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

**Umgesetzt (0.9.25, erste Stufe):** `web/klimacheck_web/bericht.py` (Aufruf in [Werkzeuge](werkzeuge.md)). HTML
plus JSON als Datenpaket plus `.sha256`; Kennzahlen im Untersuchungsgebiet je Ausgabezeit (Min, P5, Mittel,
Median, P95, Max sowie UTCI-Klassenanteile). Der Vergleichsbericht rechnet **Basislauf − Szenariolauf** (*Base run − Scenario run*) für gegenseitig nächstgelegene lokale Ausgabezeiten innerhalb der Vergleichstoleranz
und schreibt beide HTML-Sprachfassungen (`.de.html`, `.en.html`) neben `.json` und `.sha256`.
Der Bericht zeigt beide Ortszeiten, stellt Standort, Antrieb, Modus und Gitter gegenüber und lässt sich unter „Simulationen vergleichen“ direkt im Browser öffnen. Zellstatistiken setzen
gleiche Rasterform, CRS und Transformation voraus. [Vergleichsbericht](i18n/roadmap-schicht-3.md#3-vergleichsbericht)

Offen sind Zonen, Karten, Tagesganggrafiken, PALM-meteo-Version und PDF/A.

**Sicherung:** Manipulation soll auffallen, verhindern lässt sie sich nicht. Prüfsummen aller Eingaben und des
Datenpakets im Bericht, die Prüfsumme des Berichts im git des Datenordners. Daneben das Datenpaket (GeoTIFF,
GeoPackage, CSV, Herkunft).

## 3. Zonen

Flächen (Aufenthaltsfläche, Bank, Maßnahmenfläche, Innenhof, Hof) als GeoPackage im Projekt, bearbeitbar in
QGIS und in der Oberfläche. Maßnahmenflächen werden nicht digitalisiert: Sie stehen im eingefrorenen Szenario
jedes Falls und kommen über das Szenario-Paket; der Hof aus dem Standortpaket. Digitalisiert werden nur
Nutzungsflächen wie Bank oder Innenhof.

Festlegungen sind dabei immer gesetzt, auch das Untersuchungsgebiet selbst (Projektleiter 15.11.2026); sie
werden deshalb mit Urheber und Datum dokumentiert. Erste Markierung für die Steinmühle (offene Daten):
Szenario `core` vom 15.11.2026 in `projekte/opendata_steinmuehle/varianten/core.json`, nur als Markierung,
nicht zum Rechnen: Maßnahmengebiet grob in Tartan, etwa x 482852–482963, y 5624292–5624407 (EPSG:25832, rund
110 × 115 m); Innenbereich in Sand, x 482889,6–482942,1, y 5624315,8–5624358,7 (rund 52 × 43 m). Wird beim
Anlegen der Zonen in das GeoPackage übernommen. Beschreibende Statistik je Zone und Ausgabezeit: Mittel, Perzentile,
Flächenanteil je UTCI-Klasse ([Bröde et al. 2012](literatur/literatur.md#broede2012)).

**Offen:** eine Leitkennzahl über Fläche und Zeit (etwa Fläche × Stunden über UTCI 32 °C) nur, wenn sie in der
Literatur belegt ist; sonst heißt sie ausdrücklich „beschreibende Summe“. Auch sie muss für den wissenschaftlichen
Zweig aus den Ausgaben ableitbar sein.

**Offen, Personenbezug (Anmerkung Projektleiter 15.11.2026):** UTCI beschreibt eine feste Referenzperson. Andere
Stoffwechsel- und Personentypen, darunter vulnerable Gruppen (Kinder, Ältere), bildet der UTCI so nicht ab. Für
den wissenschaftlichen Zweig braucht es einen Index mit Personenparametern (PET, mPET) oder eine begründete
Übertragung; vorher Literaturrecherche. Bisher rechnet KlimaCheck UTCI und zeigt PALMs PT; PET ist nicht
ausgegeben (externe Prüfung E8).

## 4. Analyseebenen

| Ebene | Frage | Werkzeug |
| --- | --- | --- |
| Vergleichbarkeit | Darf man A − B deuten? | gleiches Gitter, Antrieb, Fenster, Modus; Modellanpassungen offen; Rauschschwelle aus einem Paar gleicher LES mit anderer Zufallsfolge |
| Makro | Wie viel, wo im Großen? | Zonenstatistik, Verteilungen, UTCI-Klassen |
| Prozess | Warum? | UTCI-Zerlegung: in A je eine Eingangsgröße (Luft, T_mrt, Wind, Feuchte) durch die von B ersetzen; Energiebilanz je Zone; Wechselwirkung aus einem 2×2-Plan (kombi − a − b + ist) |
| Mikro | Wie stark, wie weit? | Unterschied über dem Abstand zur Maßnahmenfläche (Ringe) und nach Richtung; Reichweite = Abstand, ab dem der Unterschied unter der Rauschschwelle liegt |

A − B ist schon umgesetzt: Zelle für Zelle zur gleichen Ortszeit (`server.py`, `ergebnis`); unter „Maßnahmen
vergleichen“ ist A die Variante, B die Basis. Die Rauschschwelle wird noch nicht angewandt.

## 5. Projektschritt Meteolage (`wind`)

Vor den Standardfällen eines Projekts. Leitsatz (Projektleiter, 15.11.2026): **Wind nie ohne Temperatur und
Feuchte auswerten.** Diese Kombination braucht jede Modellkonstellation, und sie bildet zusammen mit der
Bewölkung die verfügbare Strahlung ab.

**Gegenstand:** die gemeinsame Verteilung von Temperatur, Feuchte (Taupunkt; genauer als relative Feuchte,
aber nur zusammen mit der Temperatur deutbar) und Windgeschwindigkeit, dazu die Strahlung. Entscheidend ist der
Impuls, also der Bereich 0 bis wenige m/s, nicht die Gradzahl der Richtung; die Richtung nur für die windigeren
Hitzestunden.

**Quelle:** grundsätzlich ERA5-Land am Gitterpunkt des Standorts (einheitlich für jeden Ort, lange Reihe;
Abruf mit eigenem Copernicus-Konto). Nahe DWD-Stationen als örtliche Gegenprobe; für Marburg Cölbe und Gießen
auf derselben Talachse. Stündlich, fester Zeitraum, mit Herkunft.

**Schwellen:**
- *Schwachwind:* alles unterhalb dessen, was RANS-Modelle in der Praxis stabil rechnen (Projektleiter: Vorgabe meist
  um 2 m/s, je niedriger, desto instabiler). Belegt ist bisher: ENVI-met nennt in seiner technischen FAQ bei
  abstürzenden Läufen ausdrücklich die Prüfung, ob der Wind zu schwach (unter 0,8 m/s) oder zu stark (über 5 m/s)
  ist ([ENVI-met Learning Support](literatur/literatur.md#envimet_support)). ENVI-met 5.x startet immer mit 2 m/s als
  Vorgabe; nach Erfahrung des Projektleiters aus Stabilitätsgründen. Beleg: Bildschirmfoto einer neu angelegten
  Simulation in ENVI-Guide („Basic Meteorology“: „Constant wind speed in 10 m height at inflow border (m/s)“ 2,00,
  Richtung 90°, Rauigkeit 0,1 m), aufgenommen vom Projektleiter am 15.11.2026
  (Bildschirmfoto Basic Meteorology; Version ENVI-guide 5.9.0,
  About-Fenster; alle Vorgaben in der Abschrift `envimet_guide_5.9.0_vorgaben.md`; Bilder und Abschrift lokal unter `<KC_DATEN>/gemeinsam/envimet/belege/`, nicht versioniert). Angaben aus Version 3 und 4 sind nicht vergleichbar,
  weil sich das Modell in 5.x stark geändert hat. Die öffentliche Hilfeseite zu den Simulationseinstellungen
  (Stand 23.09.2025) nennt keine Vorgabewerte. Noch offen: die Handbücher von MUKLIMO_3, MITRAS, FITNAH. Die LES rechnet
  grundsätzlich bis 0 m/s ([Antrieb, 4.9](palm/antrieb-wege.md#49-schwachwind-und-windstille)).
- *Untergrenze des Index:* UTCI ist unter 0,5 m/s Wind in 10 m nicht definiert (ENVI-met BIO-met, ebd.); KlimaCheck
  begrenzt den 10-m-Wind für UTCI wie PALM auf 0,5–17 m/s ([Bewertung der externen Prüfung](external-review-bewertung.md)).
  Echte Windstille ist in UTCI damit immer 0,5 m/s; für die Belastung bei Windstille ist das eine Grenze des
  Index, nicht des Modells.
- *Feucht und belastend:* nicht als einzelner Feuchtewert, sondern über die Belastungskurven des Menschen. Die
  Funktionsschar von UTCI, PET und mPET zeigt, wie Feuchte im Zusammenspiel mit Wind und Temperatur belastet.
  Welche Bereiche unter welchen Bedingungen tatsächlich vorkommen, ist aus realen und modellierten Datensätzen
  herauszusuchen. Dafür zuerst Literaturrecherche; das Konzept lässt sich vorher bauen.
- Für den einfachen Modus ist diese Analyse Voraussetzung: Er rechnet nur Lagen, die sie begründet.

**Statistik:** Hitzestunden sind nicht unabhängig (wenige Episoden je Wetterlage): Unsicherheit über Episoden
schätzen, nicht über Stunden.

**Ergebnis:** die Standardlagen des Projekts, eine Schwachwind-Hitzelage als Hauptfall und eine Lage mit der
häufigsten Anströmung bei Hitze als Gegenprobe, jeweils mit Temperatur und Feuchte.

**Später:** objektive Wetterlagenklassifikation des DWD. Voranalyse des Projektleiters (Windrosen aller
Stunden, ohne Hitzebedingung): Repository `gisma/LV-19-d19-006-25-R`,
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
| Meteolage (`wind`) | nein (Demofall idealisiert, als Grenze nennen) | ja, bestimmt die Lagen | nein |

Reihenfolge der Umsetzung (Vorschlag): Szenario-Paket, Bericht, Zonen, Meteolage; Prozess und Mikro, sobald die
ersten LES und die Rauschschwelle vorliegen.
