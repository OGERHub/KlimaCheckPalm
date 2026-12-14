# Nutzer, Arbeitsräume und Referenzen

**Historisch.** Diese Referenz beschreibt Zugangsmodell 1, das am 13.12.2026
entfallen ist ([Zugangsdatei und Modell 1](zugaenge.md#zugangsdatei-und-modell-1)).
Registrierung, Tokens und Einzelfreigaben gibt es nicht mehr. Für Konten mit
Login und Passwort gilt [Zugangsmodell 3](zugaenge.md); die Bedienung steht in der
[Nutzerhilfe](betriebsanleitung.md).

Der Arbeitsstand unterstützt beantragte persönliche Konten mit E-Mail,
Alias und Adminfreigabe. Die Administration legt gemeinsame Referenzstandorte
fest. Deren Ist-Stand sowie fertige Ist-Rechnungen des Altbestands und
ausdrücklich freigegebene fertige Läufe aus dem Referenzprojekt sind dort
lesbar. Eigene Arbeitsräume halten die Szenarien und Läufe des Kontos und
verweisen auf ein vorhandenes Standortpaket. **Meine Arbeit** bündelt die
Arbeitsräume sowie profilabhängige Import- und Exportwege. Bei vorhandenen
projektbezogenen Zugängen zeigt dieselbe Ansicht nur die eigenen Arbeiten
innerhalb der zugewiesenen Projekte. Die frühere Einrichtung über Token und
Einzelfreigaben ist entfallen; siehe [Ersteller und Altbestand](adminhilfe.md#ersteller-und-altbestand).
Für die Entwicklung wurden künstliche Konten und Projekte
verwendet.

## Woran Rechte bei vorhandenen projektbezogenen Zugängen hängen

| Ebene | Aktuelle Regel | Folge |
| --- | --- | --- |
| Zugang | Das Token identifiziert einen Personen- oder Gruppenzugang. Eine dauerhafte `zugangs_id` ist bereits vorhanden. Anmeldung und Profilauflösung brauchen ein gültiges zugewiesenes Startprojekt und Startszenario. | Eine fachliche Zuordnung entscheidet mit darüber, ob der Zugang überhaupt funktioniert. |
| Projekt | Der Zugang erhält eine Projektliste. Das Unterrichtsprofil kann Projekte und Aktionen zusätzlich begrenzen. Die Middleware prüft den Projektbezug auch bei Zugriff auf Fall und Vergleich. | Ein Eigentumseintrag allein reicht nicht, wenn die Projektzuordnung fehlt. Ein Projekt kann das Standortpaket eines anderen Projekts verwenden. |
| Szenario | Eigentümer und Tags stehen im Nutzerregister unter `projekt/szenario`. Ohne individuelle Liste sind eigene Arbeiten, Ist und Altbestand sichtbar. Eine explizite Liste ersetzt diesen Standard. | Eine Lesefreigabe oder eine Profiländerung kann mit weiteren Listen kombiniert werden. Ist kann in einer expliziten Sichtbarkeitsliste fehlen. |
| Modelllauf | Eigenes Register mit Ersteller, Archiv und Lesefreigabe. Neue fremde Läufe brauchen eine Freigabe und vorhandene Ausgabe. Ältere Fälle ohne Registereintrag sind lesend erreichbar, sofern ihr Projekt zulässig ist. | Sichtbarkeit des bearbeitbaren Szenarios und Sichtbarkeit seiner eingefrorenen Ausgaben können auseinanderfallen. |
| Admin | Separates Admin-Cookie und Adminpfade. Adminzugriff kann die normalen Projekt- und Szenariogrenzen für die Verwaltung aufheben. Fachliche Schutzregeln bleiben sinnvoll, etwa Ist als unveränderlicher Stand. | Adminzugriff bedeutet Verwaltungsbefugnis. Er muss die ursprüngliche Erstellerschaft nicht überschreiben. |

Bei den bisherigen Zugängen ist die logische Wurzel verteilt. Der Zugang ist die Wurzel der
Identität, das Projekt die äußere Zugangsgrenze und die Register entscheiden über
einzelne Szenarien und Läufe. Rechte für Bedienfunktionen kommen aus dem Profil.
Der Standort ist aktuell **nicht** selbst der Eigentümer. Dass ein Projekt sogar
das Standortpaket eines anderen Projekts nutzen kann, ist im Datenmodell bereits
angelegt. In der Bedienung erscheinen Standort, Projekt, Startszenario und
Rechte dennoch eng gekoppelt.

Die Zuordnung ist aufgeteilt zwischen `benutzer.py`, den Middlewareprüfungen
`projekt_anfrage_pruefen` und `szenario_anfrage_pruefen` in `server.py`, den
Profilregeln in `profile.py` und der Dateiauswahl in `speicher.py`. Szenarien
liegen projektbezogen, Fälle zentral in `KC_JOBS`. Der Fallname ist bereits der
Schlüssel für die Ausgabe. [Ablage heute](../../ablage.md)

## Nutzerkonto und Ausbau der Referenzbibliothek

**Das Konto ist die Wurzel der eigenen Arbeit. Die Referenzbibliothek ist die
Wurzel gemeinsamer Grundlagen.** Ein Arbeitsraum gruppiert Szenarien, Rezepte
und Modellläufe eines Kontos. Gruppenarbeit kann zunächst beim bestehenden
Gruppenzugang bleiben. Eine Domain ist eine referenzierte, versionierte
Rechengrundlage. Sie entscheidet nicht darüber, wem daraus gebaute Arbeit gehört.

| Bereich | Lesen | Ändern |
| --- | --- | --- |
| Meine Arbeit | Eigentümerkonto und Admin | Eigentümerkonto nach seinen Profilrechten. Admin darf verwalten. Gebaute Läufe bleiben als Rechenstand erhalten. |
| Gemeinsame Referenzen | Alle angemeldeten Zugänge, soweit die Daten zur gemeinsamen Bibliothek gehören | Admin pflegt neue Referenzversionen. Nutzer können eine Arbeitskopie anlegen. |
| Geteilte Ergebnisse | Alle angemeldeten Zugänge nach Veröffentlichung im Katalog | Veröffentlichung und Rücknahme sind getrennte Aktionen. Eine Freigabe überträgt weder Eigentum noch Zugriff auf das Arbeitsszenario. |
| Altbestand ohne gesicherten Eigentümer | Bis zur Prüfung bisherige Lesesicht beibehalten | Admin klärt Eigentum oder ordnet den Bestand der Bibliothek zu. Keine Zuordnung aus Namen oder Endnummern. |

Das Nutzerprofil bestimmt künftig, **was ein Zugang tun darf**, etwa
modellieren, rechnen oder exportieren. Es braucht dafür keine zweite Liste
einzelner Szenarien. Ein Startstandort oder ein Beispiel erleichtert den Einstieg.
Ein entfernter Einstiegspunkt sollte auf „Meine Arbeit“ oder auf den Katalog
zurückfallen. Die Anmeldung hängt dann am gültigen Konto, nicht am Startobjekt.

Wenn gemeinsame Änderungen erforderlich sind, lässt sich später ein
Gruppenarbeitsraum mit Mitgliedern ergänzen. Eine Ausnahme pro Objekt und pro
Nutzer würde die heutige Matrix erneut aufbauen. Vorhandene Bearbeitungsfreigaben
müssen bei einem Umstieg sichtbar geprüft werden, damit echte Zusammenarbeit
erhalten bleibt.

## Was in die Referenzbibliothek gehört

| Objekt | Umgang damit |
| --- | --- |
| Domains und Initialisierungsdaten | Als versionierte Referenzpakete mit Herkunft und Prüfsummen führen. Aus dem Arbeitsraum auf eine konkrete Version zeigen. Klima und Initialisierung können separat auswählbar bleiben. |
| Ist-Szenarien | Einen gepflegten Ist-Stand je Referenz und Version anbieten. Beim Bearbeiten eine private Maßnahmenkopie mit Herkunftsverweis anlegen. Raster und Basismaterialien müssen dafür nicht kopiert werden. |
| Klimadaten und Parameterdatenbank | Gemeinsam pflegen, im Katalog nach Version oder Datensatz auswählbar machen. Ein Fall bindet konkrete Versionen und speichert die tatsächlich verwendeten Eingaben im Rezept bzw. Fall. |
| Gerechnete Ist-Referenzen | Verfügbare und fachlich freigegebene Ist-Ergebnisse gemeinsam auffindbar machen. Wetter, Modellzeit, Verfahren und Gitter weisen aus, wofür sie als Vergleich taugen. |
| Andere Ergebnisse | Fertige Läufe eignen sich als Beispiele. Veröffentlichung entweder ausdrücklich nach Fertigstellung oder schon beim Anlegen als gemeinsamer Lauf. Damit können Ergebnisse ohne Einzelvergabe pro Zugang geteilt werden. |

Der gemeinsame Katalog sollte pro Domain einen empfohlenen Ist-Vergleich zeigen,
weitere Ergebnisse sind nach Zweck, Wetter, Verfahren und Serienzugehörigkeit
filterbar. Rohdaten können im vorhandenen Jobordner bleiben. Die Referenz enthält
ihren Herkunftsverweis und Prüfsummen. Eine kuratierte Version kann separat
archiviert werden, wenn sie dauerhaft erhalten werden muss. Private Modelle
automatisch nach Fertigstellung zu veröffentlichen, könnte unveröffentlichte
Entwürfe oder vertrauliche Projektinhalte preisgeben.

## Weiterer Ausbau

Die persönliche Registrierung, die Projektadapter für Arbeitsräume und die
zentrale Auswahl der Ist-Referenzen bilden die erste Stufe. Die physische
Ablage bleibt beim vorhandenen Standortpaket und beim Jobordner. Vorhandene
projektbezogene Zugänge bleiben in ihrer eigenen Verwaltung. Für die
Veröffentlichung privater Ergebnisse braucht der Katalog einen eigenen
Verweis auf die freigegebene Ausgabe ohne Zugriff auf die Originalarbeit.
Die Anmeldung nutzt das bestehende Tokenverfahren mit Adminfreigabe.
Eine automatische Adressbestätigung und Tokenzustellung sind mögliche
spätere Erweiterungen.

1. Einen gemeinsamen Entscheidungsweg für **Konto → Aktion → Objekt** festlegen
   und mit künstlichen Daten prüfen. Die vorhandene stabile `zugangs_id` und die
   Fallkennungen bleiben erhalten. Adminzugriff ist eine Rolle. Eigentum bleibt
   ein Merkmal des Arbeitsobjekts.
2. Aus vorhandenen Dateien und Registern lesend einen Vorschaukatalog für
   „Meine Arbeit“ und „Referenzen“ bilden. Ungeklärten Bestand und bereits
   vorhandene Freigaben ausweisen. Noch keine Dateien verschieben und keine
   Sichtbarkeit ändern.
3. Einen Standort als Pilot wählen. Basispaket, Ist-Stand, Wetter und eine fertige
   Vergleichsrechnung gemeinsam katalogisieren. Prüfen, ob sich daraus eine
   private Kopie erzeugen und mit nachvollziehbarem Rezept rechnen lässt und ob
   ein fremder Zugang mit direkter Kennung die private Kopie weiterhin nicht sieht.
4. Erst nach Bestandsabgleich die alte Einzelmatrix abbauen. Ausdrückliche
   Gruppenfreigaben zu Arbeitsräumen abbilden und diese Umstellung getrennt
   prüfen. Die physische Umordnung von Dateien ist optional.

Vor dem Pilot ist vor allem eine Entscheidung nötig: Welche belegten heutigen
Ist-Ergebnisse dürfen **allen angemeldeten Nutzenden** offenstehen und gibt es
Standorte, die weiterhin auf eine Teilnehmergruppe begrenzt bleiben müssen?
Diese Grenze gehört gegebenenfalls an die Bibliothek oder deren Sammlungen,
nicht in jeden einzelnen Nutzerzugang.
