# Betrieb: eigene Arbeiten, Referenzen und Ergebnisse

Diese Hilfe beschreibt die Bedienung mit einem Zugang aus Login und Passwort
(Zugangsmodell 3 seit 14.12.2026: Projektleitung, Mitglieder, Teilen).

## Zugang, Profil und Projekt erkennen

Prüfe nach der Anmeldung den Zugang und das Profil oben in der Kopfzeile.
Ein Gruppenzugang verwendet denselben Arbeitsbestand für die ganze Gruppe.
Wechsle bei Bedarf über **Abmelden** zum vorgesehenen Zugang. Die Administration
richtet den Zugang ein, weist das Profil zu und stellt das Passwort bereit.

Das **Profil** legt fest, welche Werkzeuge und Ansichten du grundsätzlich
verwenden kannst. Deine **Rolle im Projekt** (Leitung, Mitglied, geteilt) bestimmt, in welchen
Projekten und Varianten du sie nutzen darfst. **Stufe** (Einfach, Unterricht, Forschung) bestimmt, wie viel du
einstellen kannst; die Wahl erscheint nur, wenn dein Zugang mehr als eine Stufe hat.
Ein Gastzugang und die Admin-Vorschau **Ansicht als** arbeiten lesend.

| Gruppe in der Projektauswahl | Was du dort tun kannst |
| --- | --- |
| **Meine Projekte** | Projekte, die du leitest: öffnen, vorhandene Szenarien und Läufe ansehen und nach Profilrecht modellieren und rechnen. Das Ist kann die Leitung mit Bearbeitungsrecht und einer höchsten Stufe über Einfach ändern. |
| **Mitglied in** | Das Ist, eigene und freigegebene Varianten und ihre fertigen Läufe ansehen. Eigene Varianten anlegen, ändern und teilen. Mit Rechenrecht kannst du in jeder Stufe eigene Varianten und das Ist rechnen. |
| **Geteilte Projekte (nur lesen)** | `ist` und fertige Ist-Läufe ansehen. Mit Bearbeitungsrecht kannst du in **Meine Arbeit** ein eigenes Projekt daraus erstellen. |
| **Archiv** | Archivierte Projekte manuell auswählen, sofern du Zugriff hast. Das Projektarchiv verwaltet die Administration. |

## Mit einer eigenen Kopie beginnen

1. Hast du bereits ein eigenes Projekt für die Aufgabe, verwende es weiter.
   Andernfalls wähle unter **Meine Arbeit → Als eigenes Projekt kopieren** eine
   verfügbare Vorlage und gib einen aussagekräftigen Projekttitel ein. Die Kopie
   verwendet das Basismodell, die Pläne und die Wetterdaten des Standorts.
   Szenarien und Läufe legst du im neuen Projekt selbst an.
2. Unter **Szenario** wählst du bei **Kopie von** den Ausgangsstand. Gib einen
   neuen Namen mit bis zu 24 Kleinbuchstaben, Ziffern oder Unterstrichen, einen
   Typ und mindestens einen Tag an. **Anlegen** übernimmt den Stand als
   bearbeitbare Variante, sofern du das Recht dazu hast. Maßnahmen werden
   automatisch gespeichert. **Beschreibung** und **Lernziel** speicherst du
   separat mit **Speichern**.
3. Unter **Meine Arbeit** findest du in deinen Projekten die eigenen, aktiven
   Szenarien und Läufe. In einem zugewiesenen Projekt öffnest du die Arbeiten
   über die Projektauswahl. Im Arbeitsdialog führen die verfügbaren Aktionen
   zum Szenarioimport, zum JSON-Export, zur Ergebnisansicht oder zum Rezept.
   **Ergebnisse als ZIP** erscheint, sobald ein Ergebnisarchiv vorliegt und
   das Profil den Export erlaubt.

Ein Szenario enthält den Modellstand und seine Maßnahmen. Das Fallrezept hält
für eine konkrete Rechnung auch Wetter, Zeitraum, Rechenart und Ausgabe fest.
Ergebnisse gehören zu diesem Fall. Nach einer Änderung des Szenarios brauchst
du für einen Vergleich mit dem neuen Stand ein neues Fallrezept.

## Gemeinsam an einem zugewiesenen Szenario arbeiten

Öffne das zugewiesene Projekt und das für die Gruppe bearbeitbare Szenario.
Prüfe in der Kopfzeile, mit welchem Zugang du arbeitest. Änderungen am
freigegebenen Original sind danach auch für die anderen berechtigten Zugänge
sichtbar. Sprecht ab, wer welche Änderung vornimmt, und haltet den
Bearbeitungsstand in Beschreibung und Lernziel fest.

Für unabhängige Entwürfe legst du als Mitglied eigene Varianten im Projekt an.
Eine für das Projekt freigegebene Variante kannst du ansehen und kopieren.
Zum Ändern der fremden Variante brauchst du eine ausdrückliche Bearbeitungszuordnung.
Mit Rechenrecht kannst du das Ist und eigene Varianten selbst rechnen. Läufe für
Varianten anderer Mitglieder veranlasst die Projektleitung oder die Administration.

## Mehrere Wetterlagen nachvollziehbar vergleichen

Verwende denselben Szenariostand und ändere je Fall gezielt die Wetterwahl
oder das Datum. Halte den Zweck im Fallformular im Schritt **Prüfen** fest und
erstelle für jede Einstellung ein eigenes Rezept; das Formular bleibt nach dem
Speichern stehen. Mehrere Fälle auf einmal legt die Kommandozeile als Batch an
(`python3 -m klimacheck_web.batch anlegen`).

Prüfe die gespeicherten Rezepte vor dem Start. Spätere Änderungen an den
aktuellen Formularfeldern ändern ein bereits gespeichertes Rezept nicht.
Vergleiche danach im Reiter **Simulationen vergleichen** die verfügbaren
Größen. Ein solcher Wettervergleich beantwortet eine andere Frage als die
Wirkung einer einzelnen Maßnahme. Halte deshalb die veränderten Einstellungen,
beide Fallkennungen und die betrachtete Modellortszeit in deiner Auswertung fest.

## Frühere Szenariostände sichern und wiederverwenden

Vor jeder Änderung einer vorhandenen Szenariodatei sichert der Server deren
vorherige Bytes mit Prüfsumme. Scheitert die Sicherung, wird die Änderung nicht
gespeichert. **Szenario → Gesicherte Version als neue Kopie verwenden → Eigene
Versionen laden** zeigt die neuesten gesicherten Stände. Eine Version auswählen,
oben einen neuen Namen, Typ und Tags angeben und **Anlegen** wählen. Der Server
prüft die Prüfsumme; die Wiederherstellung erzeugt eine neue Kopie und überschreibt
das Original nicht. Frühere Versionen sind nur für den Ersteller und Admins
zugänglich. Ältere Sicherungsdateien werden nicht automatisch gelöscht.

**Export** sichert das aktuelle Szenario als JSON zum Herunterladen. **Import**
erzeugt mit neuem Namen, Typ und Tags eine eigene Variante. Ein Szenarioexport
enthält Maßnahmen, aber keine vollständigen Standortpakete oder Simulationsergebnisse.

Die lokalen Versionen schützen vor versehentlichen Änderungen, nicht vor dem
Ausfall derselben Festplatte. Für Betriebssicherungen müssen Administration und
Betreiber zusätzlich Projekte, Zugangs-/Erstellerregister, Profile und Jobs auf
einem getrennten Speichermedium sichern. Das ist kein automatisch eingerichteter
externer Sicherungsdienst.

## Eine Rechnung vorbereiten und ihre Eingaben exportieren

Öffne **Fall planen** und prüfe Modell, Wetter und Rechnung. Das Fallrezept ist die
vorgelagerte Steuerung; gespeicherte Rezepte dienen als Vorlage für neue Fälle.
Unter **Simulation planen → Domain und Modelleingaben herunterladen** stehen bei
entsprechendem Profilrecht die tatsächlich vorhandenen Exporte bereit:

| Download | Inhalt und Grenze |
| --- | --- |
| Domain für QGIS (.gpkg) | Eingefrorenes Raster als Zellpolygone, Domainumriss, Gebäude-/Materialcodes, Bäume/Pflanzen und Materialtabellen; keine verlorene ursprüngliche CAD-Geometrie |
| Domain (.nc) | Standortzustand nach Maßnahmen mit Materialzuordnung und Raumbezug |
| Alle Modelleingaben (.nc) | Vorbereitete Originaleingaben samt Prüfsummen, Rezept, Wetter und vorhandenen Antriebsdateien; keine Simulationsergebnisse |

Der Export verwendet den beim Fallbau eingefrorenen Zustand, nicht ein inzwischen
geändertes Szenario. Bei LES ist das Eingabearchiv erst mit erzeugtem dynamischem
Antrieb vollständig. Alte Fälle ohne gespeicherte Domain können diesen Export
nicht nachträglich aus aktuellen Projektdaten erhalten. Ausgegraute Downloads
weisen auf fehlenden Fallzustand oder fehlende Berechtigung hin. Einzelheiten:
[Exportvertrag](../../../spec/modellexport.md).

Fertige Fälle werden nicht unter demselben Namen neu gestartet oder überschrieben.
Für andere Einstellungen einen neuen Fall aus einem Rezept beziehungsweise einer
eigenen Szenariokopie anlegen. Diese Funktionen ändern keine laufende Simulation.

## Ordnung halten

Gib dem Projekt einen Titel zur Fragestellung, etwa „Schulhof – Schatten am
Pausenplatz“. Verwende innerhalb des Projekts kurze Variantenkennungen wie
`baum_pausenplatz` und `heller_belag`. Halte Annahmen und Fragestellung in der
Szenariobeschreibung fest. Im Fallformular, Schritt **Prüfen**, kannst du Zweck und
Tags erfassen. Eine **Notiz** am eigenen Lauf hält später beispielsweise fest,
welcher Vergleich als Abgabe dient oder warum ein Probelauf verworfen wurde.

```ablauf
Aktive Übersicht | Behalte die Variante und die Fallkennungen, auf die sich dein Vergleich stützt.
Archiv | Archiviere ausgesonderte eigene Varianten und inaktive Läufe jeweils einzeln.
Wiederherstellen | Wähle das passende Archiv und hole nur den Stand in die Übersicht zurück, den du wieder brauchst.
```

| Was soll aus der laufenden Arbeit heraus? | Wo du es wiederfindest und was erhalten bleibt |
| --- | --- |
| Eigene Variante | Unter **Szenario → Archivieren** aus der aktiven Gruppe nehmen. Im Szenariomenü unter **Archiv** auswählen und **Wiederherstellen**. Das Basismodell und ihre Läufe bleiben erhalten. |
| Eigener inaktiver Lauf | Unter **Simulation planen → Simulationen dieses Standorts** anhand der Fallkennung finden und **Archivieren**. Wähle bei **Übersicht** das **Archiv** und am Lauf **Wiederherstellen**. Wartende und laufende Fälle sind vom Archivieren ausgenommen. |
| Ganzes Projekt | Die Administration archiviert das Projekt. Du kannst es mit bestehender Freigabe weiterhin unter **Archiv** öffnen. |
| Früherer Bearbeitungsstand | Unter **Szenario → Gesicherte Version als neue Kopie verwenden** eine eigene frühere Version laden. Gib der Kopie einen neuen Namen. |

Die Laufliste kennt **Aktive Übersicht**, **Eigene Arbeiten**, **Freigegebene
Ergebnisse**, **Archiv** und **Alle sichtbaren**. Die Suche findet unter anderem
Fallkennung, Szenario, Titel und Laufnotiz. **Meine Arbeit** zeigt eigene aktive
Einträge; zum Wiederherstellen verwendest du die jeweilige Archivauswahl.

Ein gespeichertes Rezept, ein gebauter Fall und ein Lauf mit Ausgabe sind
verschiedene Arbeitsstände. Bei **Meine Arbeit** hilft dir der Status, ein
unbenutztes Rezept oder einen abgebrochenen Versuch von einem Ergebnis zu
unterscheiden. Ein Szenario zu archivieren archiviert seine Fälle nicht mit. Archivierte
Szenarien werden bei der Ermittlung von h_max weiterhin berücksichtigt und
können damit das Gitter neuer Fälle beeinflussen.
Archivieren ändert die Übersicht. Dateien, Ergebnisse, Speicherbelegung und
Zugriffsrechte bleiben erhalten. Wenn Dateien tatsächlich entfernt werden
sollen, gib der Administration Projekt und vollständige Fallkennung an. Sichere
vorher die benötigten Ausgaben. Die Verwaltung der Jobordner gehört zur
[Admin-Hilfe](adminhilfe.md).

## Neuigkeiten nach der Anmeldung

Angemeldete Nutzende erhalten den Hinweis nach dem Laden der Oberfläche einmal
pro Veröffentlichung und Browser. Bei offenem Dialog oder Zeichenwerkzeug bleibt
zunächst der Button **Neuigkeiten · neu** als Einstieg. **Gelesen · schließen**
speichert nur die Veröffentlichungskennung lokal im Browser. **Neuigkeiten** öffnet
den Hinweis erneut. Es gibt keine serverseitige Lesestatistik und keinen
E-Mail-Versand. Bei gemeinsamem Browser gilt die Lesemarkierung für diesen Browser,
nicht getrennt für Personen. Nach Löschen der Website-Daten erscheint der Hinweis
wieder. Aktive Sitzungen werden durch das Veröffentlichen nicht unterbrochen.
