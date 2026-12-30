---
title: "KlimaCheck 0.2.0"
subtitle: "Methoden und Arbeitsabläufe des Releases vom 14. Dezember 2026"
lang: de-DE
documentclass: article
papersize: a4
fontsize: 11pt
geometry: "margin=23mm,top=21mm,bottom=22mm"
mainfont: "DejaVu Serif"
sansfont: "DejaVu Sans"
monofont: "DejaVu Sans Mono"
colorlinks: true
linkcolor: teal
urlcolor: teal
header-includes:
  - \usepackage{fancyhdr}
  - \pagestyle{fancy}
  - \fancyhf{}
  - \fancyhead[L]{\small\sffamily KlimaCheck 0.2.0}
  - \fancyhead[R]{\small\sffamily Methoden und Arbeitsabläufe}
  - \fancyfoot[R]{\small\thepage}
  - \setlength{\headheight}{15pt}
  - \setlength{\emergencystretch}{2em}
---

Dieser Bericht fasst den veröffentlichten Funktionsstand 0.2.0 zusammen. Er
stützt sich auf die Release-Dokumentation im öffentlichen Commit `cf19aa0`,
die dortigen Spezifikationen und die jeweils datierten Prüfnachweise.

## Vom Standort zur untersuchbaren Variante

1. **Standort kartieren.** Der Import für Hessen und Nordrhein-Westfalen
   kombiniert Gebäude, Gelände und weitere Geodaten. Amtliche Luftbilder
   unterstützen die Kartierung. Gelände und Oberfläche können aus DGM1 und
   DOM1 stammen. Bei verfügbarem DOM1 lässt sich eine Baumhöhe aus
   Oberflächen- und Geländehöhe im gezogenen Kronenkreis schätzen. Der
   Importbeleg hält die verwendeten Quellen und ihren Abrufstatus fest.
2. **Ist-Zustand und Maßnahme festlegen.** Die Kartierung bildet den
   Ausgangsstand. In der Variante wird etwa ein Belag ersetzt oder ein Baum
   ergänzt. Der Materialeditor hält eigene Definitionen in einer
   Arbeitsfassung. Eine Zuweisung bindet die gewählte Definition an die
   Variante. Beim Fallbau wird der verwendete Stand eingefroren.
3. **Zwei Fälle vorbereiten.** Für einen Maßnahmenvergleich erhalten beide
   Fälle denselben Wetterantrieb, dasselbe Auswertefenster und dasselbe
   Auswertegitter. Das Rezept sichert die Eingaben, die Rechenart und die
   gewünschte Ausgabe je Fall. Die Ergebnisse gehören zur so vorbereiteten
   Fassung der Variante.

## Unterricht und Zuständigkeiten

Die Administration legt Zugänge an, pflegt Rollen und ordnet Projekte zu.
Zugangsmodell 3 führt Projektleitung, Mitgliedschaft und geteilte Projekte.
Rolle, Projektzuordnung und gegebenenfalls einzelne Abweichungen bestimmen
die verfügbaren Werkzeuge. Die Kursleitung pflegt ihre zugewiesenen Kurse
und bereitet Lernschritte und vorhandene Laufpaare vor.

Der in 0.2.0 dokumentierte Pfad **Mikroklima auf der Spur** verbindet
Fragestellung, Sensorprotokoll, Fallrezept, Vergleich und Erklärung. Eine
synthetische Reihe an zwei freien Modellzellen demonstriert den Umgang mit
Zeitstempeln, Messhöhe und Modellwerten. Richtige Messreihen können in
demselben Ablauf ausgewertet werden. Der Beobachtungsimport gehört zum
Vergleich. Wetterdaten für den Modellantrieb werden gesondert gewählt.

\newpage

## Rechenweg und Aussagegrenzen

**KlimaCheck bereitet die PALM-Eingaben vor.** Der Fallbau übersetzt
Standort und Variante in den statischen Treiber mit Gelände, Gebäuden,
Oberflächen, Boden und Vegetation. Aus einem idealisierten Tagesgang oder
der gewählten Wetterreihe leitet er zeitliche und vertikale Profile ab.
In 0.2.0 setzt der Fallbau den Profilwert der potenziellen Temperatur
in der Mischungsschicht gleich der Lufttemperatur in Kelvin.
Temperatur, relative Feuchte und Druck gehen in das Mischungsverhältnis
ein. Der Wind folgt einem logarithmischen Profil. Messwerte nahe dem
Boden legen damit Bezugswerte für die konstruierten Höhenprofile fest.

**PALM 25.10.1 rechnet die gewählte Modellvariante.** Im Oberflächenmodus
werden Oberflächen und Strahlung bei vorgegebener Hintergrundluft
untersucht. Für Untersuchungen der aufgelösten Strömung steht die LES
zur Verfügung. Beim LES-Tagesgang liefert PALM-meteo den dynamischen
Treiber für das Offline-Nesting. Der Release-Quellstand dokumentiert
Eingriffe an PALM-meteo für die zeitliche Interpolation, die vertikale
Gitterstreckung und die Zuordnung der Blattflächendichte zum Modellgitter.
LES-Läufe können in Teilen rechnen und aus einer Sicherung fortgesetzt
werden.

**Die Auswertung hält Raum, Zeit und Rechenrichtung fest.** Die
Sonnenstunden beruhen auf der direkten Einstrahlung aus der PALM-Ausgabe.
Schnitte verwenden die tatsächlich gespeicherten Volumenfelder und ihre
jeweiligen Achsen. Der Vergleichsbericht in 0.2.0 prüft das gespeicherte
Kerngitter und berechnet **Basislauf minus Szenariolauf**. Positive
Temperaturdifferenzen bedeuten niedrigere Werte in der Variante. Der
Bericht paart Daten nach Ausgabeindex und zeigt beide Modellortszeiten.
Vor einer Aussage zur Maßnahme müssen diese Ortszeiten und die übrigen
Rechenbedingungen übereinstimmen.

## Anwendung auf eine synthetische Unterrichtsfrage

Eine Lerngruppe untersucht, wie sich zusätzliche Verschattung auf einem
erfundenen Schulhof auswirken könnte. Sie formuliert zuerst eine Hypothese
für eine sonnige und eine bereits schattige Stelle. Sie vergleicht den
Ist-Fall und die Variante mit einem zusätzlichen Baum bei gleichem Wetter,
an denselben Orten und zur selben Modellortszeit. Sie dokumentiert etwa
die mittlere Strahlungstemperatur, deren Einheit und die Fallkennungen.
Bei einer Oberflächenrechnung kann die Gruppe so einen modellierten
Strahlungseffekt einordnen. Aussagen zur Änderung der Durchlüftung
erfordern einen passenden Strömungslauf. Das Beispiel beschreibt einen
Lernablauf ohne neu erhobene Messwerte oder neu gerechnete Ergebnisse.

\newpage

## Reproduktion und Beleggrenzen

Für eine Nachrechnung gehören zusammen das Standortpaket, die
Szenariofassung, die Wetterdaten und das gespeicherte Fallrezept. Das
Bauprotokoll und der Laufbericht dokumentieren die abgeleiteten Eingaben,
verwendeten Softwarestände und Fallbedingungen. Die Nachrechnung benötigt
die passende PALM- und PALM-meteo-Umgebung einschließlich der für den Fall
dokumentierten Anpassungen.

| Artefakt | Verwendung |
|---|---|
| Standortpaket | Georeferenziertes Basismodell mit Rasterdaten, Materialdefinitionen und Herkunft. |
| Fallrezept und Bauprotokoll | Festgelegte Eingaben, Zeitbezug, Rechenart und Ausgabe sowie die beim Bau abgeleiteten Größen. |
| Exportierter Domainzustand | Modell nach den Maßnahmen und vor dem äußeren PALM-Puffer. Als NetCDF gespeichert und für QGIS als GeoPackage ausgebbar. |
| NetCDF-Eingabearchiv | Vorbereitete Eingabedateien, eingefrorene Fallunterlagen und ein Manifest mit Dateiprüfsummen. Eine LES benötigt ihren fertigen dynamischen Treiber. |
| Bericht und Ergebnisdaten | Auswertung des gespeicherten Laufs. Sprache und Zuständigkeiten sind von Geometrie, Modellzeit und Einheit unabhängig. |

Der synthetische Exportvergleich vom **18.11.2026** prüfte unter anderem
ein um 90 Grad gedrehtes Gitter von 50 mal 50 Metern mit einem Meter
Rasterweite. Alle 2.500 Zellgeometrien stimmten laut Prüfbericht mit ihrer
analytischen Lage überein. Für sieben vorbereitete Eingabedateien stimmten
die Prüfsummen nach dem Export. Das belegt den Transport der Eingaben in
diesem Prüffall. Die Güte einer Mikroklimasimulation wird anhand von
geeigneten Beobachtungen und vergleichbaren Randbedingungen beurteilt.

Die Übergabe vom 14.12.2026 verzeichnet die Browser-Abnahme für
Zugangsmodell 3 in der Testinstanz. Diese Abnahme betrifft die
Nutzerverwaltung. Der vorliegende Bericht fasst bestehende Belege
zusammen. Die technischen Versuche behalten Datum und Quellstand.

### Quellen zum Release-Stand

- [Release-Notiz](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/release-0.2.0.md) · [Changelog](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/CHANGELOG.md) · [Arbeitsstand](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/STATE.md)
- [LES-Methode und Eingriffe in PALM-meteo](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/palm/methode-les-tagesgang.md#8-eingriffe-in-werkzeuge)
- [Temperatur-, Feuchte- und Windprofile im Quellcode](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/core/klimacheck_core/antrieb.py#L89)
- [Unterrichtsvorbereitung](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/web/de/unterrichtsprofile.md#unterricht-vorbereiten)
- [Modell- und Eingabeexport](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/spec/modellexport.md) · [Vergleichsbericht](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/spec/vergleichsbericht.md) · [Technischer Exportvergleich](https://github.com/OGERHub/KlimaCheckPalm/blob/cf19aa0a0b071d66392aa90bbd80d09db1b973d5/docs/referenz-exportpruefung.md)
- [Veröffentlichungen auf Zenodo, gemeinsamer Konzept-DOI](https://doi.org/10.5281/zenodo.24750414)
