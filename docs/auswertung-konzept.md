# Auswertung: gemeinsame Werkzeuge

Ausgangspunkt war der Entwurf vom 15.11.2026. Szenariopakete und Lauf- und Vergleichsberichte sind im Code vorhanden. Diskutiert mit dem Projektleiter am 15.11.2026. Zwei Vorhaben
nutzen diese Werkzeuge mit **unterschiedlicher Stoßrichtung** und werden getrennt geführt:

- Paper: Auswertungen für das Software-Metapaper (internes Archiv): zeigt, dass KlimaCheck seine eigenen
  Schritte richtig ausführt und nachvollziehbar macht. Keine Forschungsaussage über Modelle oder Maßnahmen.
- [Studie A: Wann reicht welches Modell?](studien.md#2-studie-a-steinmühle-jugend-forscht--wann-reicht-welches-modell)
  (Jugend forscht): eine Forschungsfrage über Modellstufen, Datenstufen, Lagen und Maßstäbe.

Hier steht nur, was beide brauchen.

## 1. Szenario-Paket je Fall

Referenz sind das gebundene Szenario und der daraus gebaute Static Driver.
Der Fallbau erzeugt aus dem Szenario ein GIS-Paket und speichert dessen
Prüfsumme im Paketmanifest. Für die vollständigen vorbereiteten
Modelleingaben steht zusätzlich das NetCDF-Eingabearchiv zur Verfügung.
[Szenariopaket im Code](../core/klimacheck_core/szenario_paket.py) ·
[Modelleingabeexport](../spec/modellexport.md).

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

Der Einzelbericht verbindet Fallsteckbrief, Eingaben, Herkunft und
Prüfsummen mit Modellanpassungen und Kennzahlen. HTML und JSON beschreiben
denselben Fall. Die gespeicherten Angaben zur PALM-Version, zu Namelist,
Eingabedateien und Ausgabegrundlagen ergeben sich aus dem Berichtsvertrag.
[Einzelbericht](../spec/run-report.md) · [Laufbericht im Code](../web/klimacheck_web/bericht.py).

Der Vergleichsbericht rechnet **Basislauf − Szenariolauf**. Er prüft das
gespeicherte Kerngitter und paart gegenseitig nächstgelegene lokale
Ausgabezeiten innerhalb der Vergleichstoleranz. Ergebnisse ohne Zeitpartner
werden angezeigt und fließen nicht in Differenzkennzahlen ein. Der Bericht
liegt je Vergleich als HTML auf Deutsch und Englisch, JSON und Prüfsumme
vor. Karten, Tagesgang und QGIS-Export haben eigene Ausgabewege.
[Vergleichsvertrag](../spec/vergleichsbericht.md) · [Reproduktionspakete](ablage.md#pakete-zum-auswerten-und-nachrechnen).

### Wind und Wärmebelastung

Die Ergebniskarte und der Einzelbericht verwenden denselben Feldleser für
Wind, potentielle Temperatur und den von KlimaCheck berechneten UTCI.
Die Windkarte aus geländefolgender Maskenausgabe verwendet den Betrag
des aus den Komponenten interpolierten Windvektors. Aus der festen
xy-Ebene zeigt die Windkarte den horizontalen Betrag aus u und v. Bei
gemittelten Komponenten sind das Beträge des mittleren Vektors. Die
UTCI-Berechnung in der festen Ebene interpoliert die Komponenten zur
Zellmitte und berücksichtigt w, wenn dessen Ausgabe verfügbar ist.

Für UTCI wird Wind aus Komponenten aus seiner Ausgabehöhe auf das
10-m-Referenzniveau umgerechnet. Liegen für UTCI die benötigten
2-m- und 10-m-Diagnosen vor und greift die Maske zur Ausgabezeit nicht,
verwendet der Leser deren Lufttemperatur, Mischungsverhältnis und
10-m-Wind. Der Oberflächenmodus verwendet den 10-m-Wind des Fallprofils.
KlimaCheck begrenzt den Wind für das UTCI-Polynom auf 0,5 bis 17 m/s.

Die PALM-BIO-Felder für UTCI und die gefühlte Temperatur (PT) sind eigene
Ausgaben. PALM 25.10.1 verwendet dafür eine Summe von
Komponentenbeträgen und rechnet die Lufttemperatur aus der potentiellen
Temperatur ohne den Falldruck zurück. Die Ergebnisansicht kennzeichnet
die betroffenen PALM-BIO-Felder. Die mittlere Strahlungstemperatur aus
PALM ist eine Eingangsgröße des KlimaCheck-UTCI.
[Formeln und Quellen](palm/eigene-physik.md#6-auswertung)
· [Einzelbericht](../spec/run-report.md#datenvertrag).

Die Zonen und darüber hinausgehenden Kennzahlen in den folgenden
Abschnitten stammen aus dem Studienentwurf. Sie sind als fachlicher
Plan zu lesen.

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

Der Kartenvergleich berechnet A − B für die Auswahl in der Oberfläche.
Der separate Vergleichsbericht verwendet die Rollen Basislauf − Szenariolauf.
In beiden Fällen bestimmen Kerngitter und Ausgabezeiten die Zuordnung.
Die Rauschschwelle gehört zum Studienkonzept.
[Karten-API und Vergleichsbericht](../spec/vergleichsbericht.md).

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
