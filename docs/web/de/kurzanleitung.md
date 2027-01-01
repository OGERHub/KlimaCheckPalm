# KlimaCheck Web – Kurzanleitung

Version 0.3.0-rc.

Grundfassung für 0.2.0, für den Entwicklungsstand 0.3 abgeglichen.
[Ausführliche Anleitung](anleitung.md).

Noch kein Zugang? Wähle auf der Anmeldeseite **Per E-Mail anfragen**.
Das öffnet dein Mailprogramm mit Empfänger und dem Betreff
„klimacheck account anfrage“. Die Zugangsdaten erhältst du von der Projektleitung.
Wenn du einen Webmailer verwendest, öffne stattdessen **Webmailer: Adresse anzeigen**.
Dort kannst du die Kontaktadresse kopieren und den angezeigten Betreff übernehmen.
Ohne Zugriff auf die Zwischenablage lässt sich die Adresse von Hand markieren und kopieren.

## Beispiel: Was bringt ein zusätzlicher Baum am Schulhof?

Du vergleichst den Bestand mit einer Variante und untersuchst, wo sich die
Wärmebelastung am Nachmittag ändert. Für eigene Varianten und neue Rechnungen
brauchst du ein Projekt mit den passenden Bearbeitungs- und Rechenrechten.
Du kannst auch ein bereits freigegebenes Paar fertiger Läufe auswerten. Ist
**Lernpfad öffnen** verfügbar, findest du dort die für deinen Zugang vorgesehene Aufgabe.

```ablauf
Bestand und Variante | Verwende dasselbe Projekt und ändere in der Variante nur die geplante Maßnahme.
Zwei passende Läufe | Verwende gleiches Wetter, Datum, Zeitfenster und dieselben Recheneinstellungen.
Vergleich am Nachmittag | Wähle dieselbe Größe und Ortszeit. Halte den Befund mit beiden Fallkennungen fest.
```

1. **Richtigen Zugang und Projekt öffnen.** Melde dich mit Login und Passwort an.
   In der Kopfzeile siehst du Zugang und Profil. Wähle unter **Untersuchungsgebiet**
   oder **Schulhof** dein Projekt. Ein geteiltes Projekt kannst du bei
   entsprechender Berechtigung unter **Meine Arbeit → Als eigenes Projekt kopieren**
   als eigenes Projekt mit eigenen Varianten anlegen. Unter **Mitglied in** kannst
   du mit Bearbeitungsrecht eigene Varianten anlegen. Projektleitung und
   Administration können sie sehen; andere Mitglieder nach Freigabe oder
   ausdrücklicher Zuordnung.
2. **Bestand und Variante festlegen.** Benutze `ist` als Ausgangspunkt oder die
   bestätigte Bestandskartierung, falls das Projekt eine hat. In Einfach gibst
   du unter **Name deiner Idee** zum Beispiel „Baum am Pausenplatz“ ein,
   wählst den Ausgangspunkt bei **Start von** und klickst **Neue Idee**.
   Ab Unterricht wählst du unter **Szenario → Kopie von** den Ausgangspunkt
   und legst zum Beispiel `baum_pausenplatz` mit passendem Typ und Tags wie
   „Baum, Schatten“ an. Setze über **Maßnahmen** einen Baum an die geplante Stelle, wenn dein Profil
   das Werkzeug anbietet. Die Maßnahme wird beim Setzen gespeichert. Prüfe mit
   **Info** oder in **Maßnahmen dieses Szenarios**, was ins Modell eingegangen ist.
3. **Zwei vergleichbare Läufe auswählen oder vorbereiten.** Für eine neue Rechnung
   wähle zuerst Bestand oder Variante. Öffne **Simulation planen**: Dort steht das
   Fallformular. Was du dort einstellen kannst, hängt von der **Stufe** oben ab:
   In Einfach sind Wetter und Rechnung fest. Im Schritt **Prüfen** speichert
   **Ist berechnen** oder **Meine Idee berechnen** die Eingaben und übergibt die
   Rechnung an die Warteschlange.

   Ab Unterricht wählst du Tag und Wetter. Prüfe die Einstellungen und wähle
   **Fallrezept speichern**; das Formular bleibt danach stehen. Erst
   **Mit diesem Rezept starten** übergibt den Fall an die Warteschlange.
   Eine LES gibt es nur in Forschung. Bei einer LES
   wählst du im Fallformular unter **Rechnung** den Rand um das Untersuchungsgebiet:
   **Nach Literatur** (Vorgabe) oder **Maximal verkleinert** (schnell, mit Risiko).
   Das Rezept hält die Auswahl fest. Wiederhole den Ablauf für das zweite Szenario. Bei einem
   vorhandenen Basislauf prüfe zuerst auch Gitter und Puffer. Plane die beiden
   Rezepte nach dem Kartieren, damit für beide dieselbe Modellbasis verfügbar ist.
4. **Befund festhalten.** Öffne **Ergebnisse → Maßnahmen vergleichen**. Wähle
   den Bestandslauf als **Basis**, den Baumlauf als Variante und bei gemeinsamer
   Ortszeit zum Beispiel die **Strahlungstemperatur**. Die Differenz ist
   Variante minus Basis. Negative Werte bedeuten hier eine niedrigere
   Strahlungstemperatur. Schau auch auf eine Fläche im Aufenthaltsbereich und
   prüfe, ob die Änderung nur unter der Krone oder darüber hinaus sichtbar ist.
   Halte Größe, Ortszeit, Fallkennungen und den Befund fest. Die Ergebnisse
   beschreiben die gewählten Modellbedingungen für diesen Vergleich. Bei einer
   LES kann die Strömung in den ersten Stunden noch vom Start beeinflusst sein.
   Die bisher genannten 3 bis 6 Stunden sind ein Richtwert, keine für jeden Fall
   nachgewiesene Grenze. Wähle eine spätere Ortszeit und berücksichtige die
   [Grenzen des Einschwingkriteriums](../../palm/methode-les-tagesgang.md#14-vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22122026).
5. **Arbeit ablegen.** Behalte die Variante und die Läufe, auf die sich dein
   Befund stützt. Sichere bei Bedarf die Szenario-JSON und vorhandene Berichte
   oder Ergebnisse, soweit dein Profil den Export erlaubt. Eigene Versuche, die du nicht mehr in der aktiven Liste
   brauchst, kannst du archivieren und später wiederherstellen.
   [Ordnung halten](betriebsanleitung.md#ordnung-halten)
