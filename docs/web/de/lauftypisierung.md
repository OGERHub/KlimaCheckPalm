# Entwurf für verständliche Laufanzeigen

Die Kurzansicht, gegliederten Details und der Vergleich sind im Arbeitsstand
umgesetzt. Die Eingabefelder für eine erweiterte Serien- und Zwecktypisierung
bleiben ein Entwurf. Die
Analyse beruht auf Fallbuilder, Rezeptvertrag, Pipelinecode und dokumentierter
Bestandsaufnahme. Laufende Dienste und aktuelle Jobdaten wurden dafür nicht
abgefragt.

## Ausgangslage des Entwurfs

Neue Laufnamen verwenden Projektkürzel, Szenario und die Kennung der
Recheneingaben. Den Aufbau beschreibt die [Laufverwaltung](../../laufverwaltung.md#ablauf-eines-laufs).
Die folgenden Punkte beschreiben den Ausgangsstand des Entwurfs.

- Ältere Web-Einzelfälle erhielten technisch eine Kennung aus Projekt, Szenario,
  optional `ofl` und der ersten freien Nummer. Aus `_1`, `_2` oder `_3` lassen sich weder
  das Erstellungsdatum noch Einstellungen, Wiederholungen oder Zufallsfolgen
  zuverlässig ablesen. Dieselbe Kennung verbindet Dateien, Links, Batchverweise
  und Ergebnisse.
- Der Zweck und die Tags stehen bereits im Fallrezept. Das Rezept kann sie beim
  Anlegen automatisch setzen. Die Pipeline ergänzt bei älteren Läufen ohne diese
  Angaben eine Zuordnung für die Anzeige. Beide Vorgänge sind heute sprachlich
  schwer zu unterscheiden. Außerdem sagt „Bezugsfall“ allein noch nicht, für
  welchen Vergleich ein Lauf verwendet werden soll.
- Status, Einstellungen und Rohdaten sind vermischt. „Vorbereitet“ kann bereits
  bei einem gespeicherten Rezept erscheinen, obwohl noch keine Modelleingaben
  gebaut wurden. Der technische Referenzvergleich bestimmt die wiederkehrende
  Empfehlungsspalte, auch wenn ein Lauf einem anderen Studienziel dient.
- Unter „Metadaten“ zeigt die Oberfläche Fall, Rezept und Batchdaten als JSON.
  Damit sind die Angaben vorhanden, ihre Bedeutung und Unterschiede zu anderen
  Läufen bleiben aber schwer zu erkennen.

## Vorschlag für Titel und Typisierung

Die Fallkennung bleibt der technische Schlüssel. Die Oberfläche zeigt einen
lesbaren Titel und darunter die eindeutige Kennung. Ein vorgeschlagener Titel
entsteht aus Projekt oder Standort, Szenario, Verfahren und dem entscheidenden
Unterschied. Ein kurzer manuell vergebener Titel ist optional. Lange Parameterlisten
gehören in die Details.

| Angabe | Bedeutung und Beispiele |
| --- | --- |
| Projekt und Szenario | Wo und welche Variante, etwa „OpenData Steinmühle · Ist-Zustand“. Der Standort des Basismodells ist eine eigene Angabe, falls er vom Projekt abweicht. |
| Verfahren | „Oberflächenrechnung“ oder „LES“. Wetter und Modellzeit separat anzeigen. |
| Zweck | Kontrollierte Auswahl „Bezugsfall“, „Maßnahmenvergleich“, „Streuungsanalyse“, „Technischer Test“, „Lehrbeispiel“ oder „Sonstiger Zweck“. Dazu bei Bedarf die konkrete Fragestellung als kurzer Text. |
| Zugehörigkeit | Vergleichsserie oder Studie, Rolle in der Serie und gegebenenfalls Bezugslauf. Batch separat anzeigen, er beschreibt die Ausführung mehrerer Fälle. |
| Variante | Tatsächliche Änderung gegenüber der Vorlage, zum Beispiel Wetter, Zeitfenster, Szenario oder Zeitpunkt der Ausgabe. Zufallsfolge als eigenes Zahlenfeld anzeigen, wenn sie gespeichert ist. |
| Tags | Frei nutzbare Schlagwörter wie „Bäume“, „Entsiegelung“ oder „Unterricht“. Sie ergänzen den Zweck und dienen als Filter. |
| Herkunft | „Manuell eingetragen“, „Beim Anlegen automatisch gesetzt“, „Für die Anzeige automatisch zugeordnet“ oder „Keine Angabe“. Herkunft je Feld nur anzeigen, wenn die Kennzeichnung sie belegt. |

Aus der dokumentierten Bestandsaufnahme ergeben sich beispielsweise **„OpenData
Steinmühle · Ist · LES · Zufallsfolge 1“** für `ist_5` und **„OpenData Steinmühle ·
Ist · LES · Zufallsfolge 2“** für `ist_6`. Die Zuordnung stammt aus der Aufnahme
und der dort beschriebenen Serie. Beim Legacy-Hof lassen sich die Nummern aus
dem Screenshot dagegen nicht fachlich unterscheiden. Bei fehlendem Wetter
sollte „Wetter nicht in den Metadaten vorhanden“ erscheinen. „Wetter noch nicht
gewählt“ ist ausschließlich passend, wenn dieser Zustand ausdrücklich belegt ist.
[Bestandsaufnahme](../../pipeline-pruefung.md#welche-und-wofür)

## Vorschlag für Tabelle und Details

Die Übersicht beantwortet je Zeile vier Fragen: **Welcher Lauf? Wo steht er?
Wofür ist er gedacht? Worin unterscheidet er sich?** Status wie „Rezept
gespeichert“, „Modelleingaben gebaut“, „Wartet auf Ressourcen“, „Läuft“,
„Fertig“ und „Abgebrochen · Teilausgabe vorhanden“ brauchen jeweils einen
eigenen Nachweis. „Fertig“ und „Ausgabe vorhanden“ sind getrennte Informationen.
Die Empfehlung zum technischen Referenzvergleich gehört in dessen Kontext,
etwa als eigener Filter oder Hinweis bei ausgewählten Fällen.

„Laufdetails“ öffnet beschriftete Gruppen mit verständlichen Feldnamen und
Einheiten:

- **Zuordnung:** Projekt, Standort, Szenario, Zweck, Studie, Bezugslauf und Batch.
- **Wetter und Modellzeit:** Wetterquelle, Datum, Start, Ende und gegebenenfalls
  Sonnenhöhenregel. Zeitfenster ausdrücklich als Modellzeit beschriften.
- **Rechengitter und Ausgaben:** Anzahl Zellen, horizontale Zellweite,
  Höhe oder vertikale Staffelung, Puffer und Ausgabeprofil, soweit gespeichert.
  Unterscheiden, ob das Gitter geplant oder bereits gebaut ist.
- **Ausführung:** Startzeit, Zustand, Prozesszahl, Fortschritt und vorhandene
  Ergebnisse, soweit aus verlässlichen Daten ermittelbar.
- **Herkunft und Dateien:** Fallkennung, Rezeptversion, Prüfsummen und Quelle
  der Angaben. „Technische Rohdaten“ als getrennte aufklappbare Diagnoseansicht.

Für ähnliche Fälle eine Auswahl **„Läufe vergleichen“** anbieten. Nebeneinander
stehen insbesondere Szenario, Wetter, Datum, Zeitfenster, Gitter, Puffer,
Zufallsfolge und Ausgabeprofil. Die Ansicht markiert belegte Unterschiede und
weist unbekannte Werte aus. Gleichheit wird nur für tatsächlich vergleichbare
Angaben angezeigt. Falls zwei Läufe sich nicht aus den vorhandenen Daten
unterscheiden lassen, lautet die Aussage genau so.

## Reihenfolge der Umsetzung

1. **Umgesetzt:** Vorhandene Metadaten einheitlich in Kurzansicht und Laufdetails übersetzen.
   Beginn in der Adminpipeline, danach dieselben Titel und Begriffe bei
   Simulationen, Ergebniswahl und Freigaben verwenden.
2. **Offen:** Beim Anlegen Zweck, optionale Fragestellung, Titel und Bezug erfassen. Die
   Angaben gemeinsam mit den Eingaben im Rezept speichern. Alte Rezepte
   weiterhin lesen und fehlende Angaben im Anzeigeformat offen lassen.
3. **Teilweise umgesetzt:** Die Vergleichsansicht zeigt belegte Unterschiede und
   fehlende Angaben. Reihen und Wiederholungen künftig aus ausdrücklichen
   Zuordnungen bilden. Eine Endnummer ist kein Ersatz für eine Serienkennung.
