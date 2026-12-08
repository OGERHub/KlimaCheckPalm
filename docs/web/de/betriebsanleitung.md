# Betrieb: eigene Arbeiten, Referenzen und Ergebnisse

Diese Anleitung gilt für den aktualisierten Webserver mit Szenarioschutz.
Zeigt die Oberfläche den Hinweis auf einen erforderlichen Serverneustart,
bleibt sie bis zum Laden der neuen Serverfassung lesend. Ein Neuladen des Browsers
allein aktualisiert keinen noch laufenden alten Serverprozess.

## Persönlichen Zugang und Arbeitsraum nutzen

1. Auf der Anmeldeseite unter **Persönlichen Zugang beantragen** die E-Mail-Adresse
   und einen Alias eintragen. Die Administration prüft den Antrag, wählt ein
   Profil und gibt den Zugang frei. Das Token wird auf einem vereinbarten Weg
   übergeben. Der Server versendet dafür keine Nachricht.
2. Nach der Anmeldung steht **Meine Arbeit** in der Kopfzeile. Zum Anlegen
   eines Arbeitsraums eine freigegebene Referenz und einen eigenen Titel wählen.
   Am neuen Arbeitsraum unter **Szenario** eine Variante von **Ist** anlegen.
   Der Ist-Stand und die gemeinsamen Wetterprofile und Pläne bleiben geschützt.
3. **Meine Arbeit** sammelt die eigenen Szenarien, Rezepte und Läufe je Arbeitsraum.
   Mit den jeweiligen Profilrechten von dort zum Szenarioimport wechseln, ein
   Szenario als JSON sichern, ein Rezept mit seinen Modelleingaben öffnen oder
   verfügbare Ergebnisse als ZIP herunterladen. Laufübersicht und
   Archivierungsfunktionen für einzelne Fälle liegen unter **Simulation**.

Unter **Admin → Nutzerzugänge** stehen ausstehende Registrierungen im
Nutzer-Dropdown. Alias prüfen, Profil wählen, **Konto freigeben** setzen und
speichern. Im selben Bereich stehen **Gemeinsame Referenzen** zur Auswahl.
Persönliche Konten sehen die freigegebenen Ist-Stände und dazugehörigen
fertigen Ergebnisse gemäß Profil. Geerbte Verweise auf Standortpaket und Klima
bleiben bei vorhandenen Arbeitsräumen erhalten, wenn ein Katalogeintrag
zurückgenommen wird. Die Verwaltung für vorhandene Personen- und Gruppentokens
mit Projektzuordnung bleibt weiter verfügbar.
Auch diese Zugänge finden unter **Meine Arbeit** ihre Szenarien und Fälle
innerhalb der zugewiesenen Projekte.

## Mit einer eigenen Kopie beginnen

1. Mit dem zugewiesenen Personen- oder Gruppenzugang anmelden. Ein Gruppenzugang
   hat gemeinsame Arbeiten; einzelne Personen innerhalb der Gruppe werden nicht
   unterschieden.
2. Standort und sichtbares Szenario wählen. **Ist** ist geschützt. Bestehende
   Szenarien ohne erfassten Ersteller sind ebenfalls geschützte Referenzen.
3. Im Bedienfenster rechts ist **Assistent** der erste Reiter, vor **Szenario**,
   **Maßnahmen** und **Simulation**. Er öffnet das schwebende, verschiebbare
   Fenster. Es bleibt beim Arbeiten auf der Karte offen; der angebotene Lernpfad
   hängt vom zugewiesenen Profil ab.
4. Für eine eigene Variante unter **Szenario** einen neuen Namen, **Kopie von**,
   einen **Typ** und mindestens einen **Tag** angeben, dann **Anlegen** wählen.
   Namen verwenden a–z, Ziffern und Unterstriche, höchstens 24 Zeichen.
   Beispiel: Typ „unterricht“, Tags „Bäume, Schatten“.
5. Die Kopie bearbeiten. Maßnahmen werden automatisch gespeichert. Die Vorlage
   bleibt erhalten. Kartenaktionen des Assistenten legen bei geschützter Vorlage
   eine eigene Kopie an und kennzeichnen sie passend zum Arbeitsablauf.

Neue Szenarien sind zunächst nur für den eigenen Zugang und Admins sichtbar.
Ein Admin kann anderen Zugängen eine Lesefreigabe geben. Diese sehen das Original
und arbeiten in einer eigenen Kopie. Für gemeinsame Änderungen kann der Admin
ausdrücklich **Bearbeitbar** freigeben; der ursprüngliche Ersteller bleibt erfasst.
Ein Profil kann Funktionen zusätzlich
einschränken; eine Lesefreigabe schaltet keine Rechen- oder Bearbeitungsrechte frei.
Typ und Tags beschreiben Inhalt und Zweck, sie vergeben keine Zugriffsrechte.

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

Im **Assistenten** Modell, Wetter und Rechnung prüfen. Das Fallrezept ist die
vorgelagerte Steuerung; gespeicherte Rezepte dienen als Vorlage für neue Fälle.
Unter **Simulation → Domain und Modelleingaben herunterladen** stehen bei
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

Die Szenarioauswahl unterscheidet **Eigene Arbeiten**, **Referenzen** und
**Archiv**. **Archivieren** nimmt eine eigene Arbeit aus der aktiven Übersicht,
erhält aber Dateien und Ergebnisse. Über die Archivauswahl lässt sie sich
wieder einblenden und zurückholen. Ein Archiv ist keine Zugriffsfreigabe.

Die Laufliste unter **Simulation** bietet Ansichten für aktive Arbeiten, eigene
Läufe, freigegebene Ergebnisse, Archiv und alle sichtbaren Läufe. Das Suchfeld
findet Fall, Szenario und Erstelleranzeige. Eigene inaktive Läufe können archiviert
werden; laufende und wartende Läufe werden damit nicht verändert. Normale Zugänge
haben hier keine Löschen-Schaltfläche.

## Neuigkeiten nach der Anmeldung

Angemeldete Nutzende erhalten den Hinweis nach dem Laden der Oberfläche einmal
pro Veröffentlichung und Browser. Bei offenem Dialog oder Zeichenwerkzeug bleibt
zunächst der Button **Neuigkeiten · neu** als Einstieg. **Gelesen · schließen**
speichert nur die Veröffentlichungskennung lokal im Browser. **Neuigkeiten** öffnet
den Hinweis erneut. Es gibt keine serverseitige Lesestatistik und keinen
E-Mail-Versand. Bei gemeinsamem Browser gilt die Lesemarkierung für diesen Browser,
nicht getrennt für Personen. Nach Löschen der Website-Daten erscheint der Hinweis
wieder. Aktive Sitzungen werden durch das Veröffentlichen nicht unterbrochen.
