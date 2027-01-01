<div id="docs-web-de-kurzanleitung--anfang">

</div>

<a id="docs-web-de-kurzanleitung--klimacheck-web-kurzanleitung"></a>

# KlimaCheck Web – Kurzanleitung

Version 0.3.0-rc.

Grundfassung für 0.2.0, für den Entwicklungsstand 0.3 abgeglichen. [Ausführliche Anleitung](#docs-web-de-anleitung--anfang).

Noch kein Zugang? Wähle auf der Anmeldeseite **Per E-Mail anfragen**. Das öffnet dein Mailprogramm mit Empfänger und dem Betreff „klimacheck account anfrage“. Die Zugangsdaten erhältst du von der Projektleitung. Wenn du einen Webmailer verwendest, öffne stattdessen **Webmailer: Adresse anzeigen**. Dort kannst du die Kontaktadresse kopieren und den angezeigten Betreff übernehmen. Ohne Zugriff auf die Zwischenablage lässt sich die Adresse von Hand markieren und kopieren.

<a id="docs-web-de-kurzanleitung--beispiel-was-bringt-ein-zusätzlicher-baum-am-schulhof"></a>

## Beispiel: Was bringt ein zusätzlicher Baum am Schulhof?

Du vergleichst den Bestand mit einer Variante und untersuchst, wo sich die Wärmebelastung am Nachmittag ändert. Für eigene Varianten und neue Rechnungen brauchst du ein Projekt mit den passenden Bearbeitungs- und Rechenrechten. Du kannst auch ein bereits freigegebenes Paar fertiger Läufe auswerten. Ist **Lernpfad öffnen** verfügbar, findest du dort die für deinen Zugang vorgesehene Aufgabe.

``` ablauf
Bestand und Variante | Verwende dasselbe Projekt und ändere in der Variante nur die geplante Maßnahme.
Zwei passende Läufe | Verwende gleiches Wetter, Datum, Zeitfenster und dieselben Recheneinstellungen.
Vergleich am Nachmittag | Wähle dieselbe Größe und Ortszeit. Halte den Befund mit beiden Fallkennungen fest.
```

1.  **Richtigen Zugang und Projekt öffnen.** Melde dich mit Login und Passwort an. In der Kopfzeile siehst du Zugang und Profil. Wähle unter **Untersuchungsgebiet** oder **Schulhof** dein Projekt. Ein geteiltes Projekt kannst du bei entsprechender Berechtigung unter **Meine Arbeit → Als eigenes Projekt kopieren** als eigenes Projekt mit eigenen Varianten anlegen. Unter **Mitglied in** kannst du mit Bearbeitungsrecht eigene Varianten anlegen. Projektleitung und Administration können sie sehen; andere Mitglieder nach Freigabe oder ausdrücklicher Zuordnung.

2.  **Bestand und Variante festlegen.** Benutze `ist` als Ausgangspunkt oder die bestätigte Bestandskartierung, falls das Projekt eine hat. In Einfach gibst du unter **Name deiner Idee** zum Beispiel „Baum am Pausenplatz“ ein, wählst den Ausgangspunkt bei **Start von** und klickst **Neue Idee**. Ab Unterricht wählst du unter **Szenario → Kopie von** den Ausgangspunkt und legst zum Beispiel `baum_pausenplatz` mit passendem Typ und Tags wie „Baum, Schatten“ an. Setze über **Maßnahmen** einen Baum an die geplante Stelle, wenn dein Profil das Werkzeug anbietet. Die Maßnahme wird beim Setzen gespeichert. Prüfe mit **Info** oder in **Maßnahmen dieses Szenarios**, was ins Modell eingegangen ist.

3.  **Zwei vergleichbare Läufe auswählen oder vorbereiten.** Für eine neue Rechnung wähle zuerst Bestand oder Variante. Öffne **Simulation planen**: Dort steht das Fallformular. Was du dort einstellen kannst, hängt von der **Stufe** oben ab: In Einfach sind Wetter und Rechnung fest. Im Schritt **Prüfen** speichert **Ist berechnen** oder **Meine Idee berechnen** die Eingaben und übergibt die Rechnung an die Warteschlange.

    Ab Unterricht wählst du Tag und Wetter. Prüfe die Einstellungen und wähle **Fallrezept speichern**; das Formular bleibt danach stehen. Erst **Mit diesem Rezept starten** übergibt den Fall an die Warteschlange. Eine LES gibt es nur in Forschung. Bei einer LES wählst du im Fallformular unter **Rechnung** den Rand um das Untersuchungsgebiet: **Nach Literatur** (Vorgabe) oder **Maximal verkleinert** (schnell, mit Risiko). Das Rezept hält die Auswahl fest. Wiederhole den Ablauf für das zweite Szenario. Bei einem vorhandenen Basislauf prüfe zuerst auch Gitter und Puffer. Plane die beiden Rezepte nach dem Kartieren, damit für beide dieselbe Modellbasis verfügbar ist.

4.  **Befund festhalten.** Öffne **Ergebnisse → Maßnahmen vergleichen**. Wähle den Bestandslauf als **Basis**, den Baumlauf als Variante und bei gemeinsamer Ortszeit zum Beispiel die **Strahlungstemperatur**. Die Differenz ist Variante minus Basis. Negative Werte bedeuten hier eine niedrigere Strahlungstemperatur. Schau auch auf eine Fläche im Aufenthaltsbereich und prüfe, ob die Änderung nur unter der Krone oder darüber hinaus sichtbar ist. Halte Größe, Ortszeit, Fallkennungen und den Befund fest. Die Ergebnisse beschreiben die gewählten Modellbedingungen für diesen Vergleich. Bei einer LES kann die Strömung in den ersten Stunden noch vom Start beeinflusst sein. Die bisher genannten 3 bis 6 Stunden sind ein Richtwert, keine für jeden Fall nachgewiesene Grenze. Wähle eine spätere Ortszeit und berücksichtige die [Grenzen des Einschwingkriteriums (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22.12.2026).

5.  **Arbeit ablegen.** Behalte die Variante und die Läufe, auf die sich dein Befund stützt. Sichere bei Bedarf die Szenario-JSON und vorhandene Berichte oder Ergebnisse, soweit dein Profil den Export erlaubt. Eigene Versuche, die du nicht mehr in der aktiven Liste brauchst, kannst du archivieren und später wiederherstellen. [Ordnung halten](#docs-web-de-betriebsanleitung--ordnung-halten)

<div id="docs-web-de-zugaenge--anfang">

</div>

<a id="docs-web-de-zugaenge--zugangsmodell-3-zugänge-projektleitung-mitglieder-teilen"></a>

# Zugangsmodell 3: Zugänge, Projektleitung, Mitglieder, Teilen

Stand: 14.12.2026 (Nutzerverwaltung Schritt 3b). Die Regeln stehen im Modul `web/klimacheck_web/zugaenge.py` (ohne Web-Abhängigkeiten, `web/tests/test_zugaenge.py`, `web/tests/test_zugaenge_web.py`). Die Zugangsdatei trägt `"version": 3`; eine Datei im Modell 2 lässt den Start mit Meldung und Umstellbefehl abbrechen ([Zugangsdatei (Band 2)](band2.de.md#docs-web-de-zugaenge--zugangsdatei-und-modell-1)).

<a id="docs-web-de-zugaenge--begriffe"></a>

## Begriffe

- **Zugang**: Login und Passwort (scrypt-Hash, kein Klartext). Ein Zugang kann eine Person oder eine Gruppe sein; Gruppen teilen ihr Passwort selbst. Login für Personen: erster Buchstabe des Vornamens und Nachname, klein geschrieben (`mmuster` für Max Muster). Jeder Zugang hat eine **Rolle** (Werkzeuge und Rechte, [Admin → Rollen (Band 2)](band2.de.md#docs-web-de-adminhilfe--rolle-bearbeiten-und-einzelne-nutzer-abweichen-lassen)), optional ein **Startprojekt** und den Schalter **Gast (nur lesen)**.
- **Projekt**: hat höchstens eine **Projektleitung** (ohne Leitung: nur Admin), eine Liste von **Mitgliedern** (die Leitung ist immer Mitglied) und **Teilen** (`geteilt_mit`: niemand, `"alle"` oder eine Auswahl von Zugängen).
- **Geteilt**: Geteilte Zugänge sind keine Mitglieder. Sie sehen nur das Ist und seine fertigen Läufe und dürfen es als eigenes Projekt kopieren. „Alle“ gilt nicht für Gäste.
- **Eigentum und Freigabe (Schritt 4, 26.12.2026)**: Eine Variante gehört ihrem Ersteller. Mitglieder sehen das Ist, eigene und für das Projekt freigegebene Varianten. Freigeben und zurücknehmen können Ersteller und Projektleitung.
- **Variantenauswahl (Übergang)**: Eine vorhandene Auswahl sichtbarer und bearbeitbarer Varianten gilt zusätzlich weiter. `scripts/varianten_umstellen.py` nennt, wer ohne Auswahl Varianten verlöre, und schlägt Freigaben vor; `--anwenden` sichert die Zugangsdatei und setzt die vorgeschlagenen Freigaben.
- **Projektleitung ist Chef (26.12.2026)**: Im eigenen Projekt hat die Projektleitung bei Varianten und Läufen dieselben Möglichkeiten wie der Admin. Der Ersteller bleibt vermerkt. Gruppen stören sich trotzdem nicht: Mitglieder ändern nur eigene Varianten.
- **Höchste Höhen (26.12.2026)**: Je Projekt gibt es eine höchste Höhe für Bäume und eine für Gebäude, je 30 m, wenn nichts eingestellt ist (`zugaenge.hoehen`). Die Projektleitung stellt sie auf „Unterricht vorbereiten“ ein, der Admin auch in der Projektverwaltung. Die Werte gelten für Mitglieder in den Stufen Einfach und Unterricht und für Zugänge, deren höchste Stufe Einfach ist, auch im eigenen Projekt (`zugaenge.hoehengrenze_gilt`). Sie gelten nicht für den Admin, für Forschung und für die Lehrkraft als Projektleitung. Der Server prüft beim Setzen und Ändern (`speicher.hoehen_pruefen`): Baum, PALM-Baum (ohne eigene Höhe zählt der Wert der Gattung), Vegetation malen, Gebäude und Gebäude ändern; die Kronenbreite höchstens so groß wie der Wert für Bäume. Was im Ist und in vorhandenen Varianten steht, bleibt; ein schon höheres Gebäude behält seine Höhe, wird aber nicht höher.

<a id="docs-web-de-zugaenge--wer-sieht-was"></a>

## Wer sieht was

| Beziehung zum Projekt | Varianten                                           | Läufe                                         | Bearbeiten                                                                                                                                                                                                                                                                                                                                                                            |
|-----------------------|-----------------------------------------------------|-----------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Projektleitung        | alle                                                | alle                                          | alle Varianten und Läufe wie der Admin: ändern, freigeben, archivieren, frühere Versionen laden; Läufe starten, abbrechen, weiterrechnen, archivieren, endgültig löschen (genaue Fallkennung als Bestätigung, Recht `laeufe_loeschen`); das Ist auch, wenn das Projekt geteilt oder eine Kopie ist, auch Materialien im Ist mit dem Materialeditor (nicht bei höchster Stufe Einfach) |
| Mitglied              | Ist, eigene, freigegebene und laut Variantenauswahl | eigene und fertige Läufe sichtbarer Varianten | eigene Varianten (und laut Auswahl **bearbeitbare**); anlegen als Kopie von Sichtbarem; rechnen für eigene Varianten und das Ist, in jeder Stufe; das Ist ändern nie; in Stufe Einfach ein Lauf zur Zeit; Import, Upload, Pläne und Batch bleiben bei der Leitung                                                                                                                     |
| Geteilt               | Ist                                                 | eigene und fertige Ist-Läufe                  | nichts; kopieren in ein eigenes Projekt                                                                                                                                                                                                                                                                                                                                               |
| Gast als Mitglied     | Ist, freigegebene und laut Variantenauswahl         | fertige Läufe sichtbarer Varianten            | nichts                                                                                                                                                                                                                                                                                                                                                                                |
| Gast, geteilt         | Ist                                                 | fertige Ist-Läufe                             | nichts                                                                                                                                                                                                                                                                                                                                                                                |
| sonst                 | –                                                   | –                                             | –                                                                                                                                                                                                                                                                                                                                                                                     |

Ein Projekt mit der Liste `geteilte_laeufe` (der frühere Legacy-Hof) zeigt Nicht-Leitenden nur diese Läufe und eigene. Admin ist ein eigener Login mit „Ansicht als Zugang X“.

<a id="docs-web-de-zugaenge--anmeldung"></a>

## Anmeldung

Beim ersten Besuch zeigt die Anmeldeseite die Einführung und das Formular in der ersten passenden Browsersprache (Deutsch oder Englisch). Eine gespeicherte Wahl hat Vorrang.

Login und Passwort auf `/anmelden`. Die Sitzung (Cookie `kc_zugang2`, 30 Tage) ist mit dem Adminpasswort und dem Passwort-Hash des Zugangs signiert: ein neues Passwort oder „aktiv“ aus beendet alle Sitzungen dieses Zugangs. Höchstens zehn Fehlversuche je Adresse und Minute. Die Kenntnisnahme der [Datenschutzhinweise (Band 2)](band2.de.md#docs-web-de-datenschutz--kenntnisnahme-bei-der-anmeldung) wird einmal je Fassung gespeichert (Feld `hinweise` am Zugang: Prüfsumme der Seite, Datum). Das Kästchen erscheint erst nach richtigem Login und Passwort (Antwort 409) und nur, solange die aktuelle Fassung nicht bestätigt ist; ein falsches Passwort verrät davon nichts.

<a id="docs-web-de-zugaenge--gemeinsam-im-kurs-arbeiten"></a>

### 2. Gemeinsam im Kurs arbeiten

Die Lehrkraft leitet das Kursprojekt. Die Kurszugänge (Personen oder Gruppenlogins) sind **Mitglieder**: jede Gruppe legt eigene Varianten an und rechnet sie. Andere Gruppen sehen sie erst nach der Freigabe und können sie dann kopieren. Die Lehrkraft sieht alle Varianten und Läufe.

<a id="docs-web-de-zugaenge--getrennte-abgaben"></a>

### 3. Getrennte Abgaben

Das Vorlagenprojekt mit den Kurszugängen **teilen** (Auswahl oder alle). Jede Person legt über **Meine Arbeit → Als eigenes Projekt kopieren** eine eigene Kopie an und leitet diese. Alternativ legt der Admin die Einzelprojekte an und setzt je Kopie die Projektleitung.

<a id="docs-web-de-zugaenge--szenarien-sichern-und-zurückholen"></a>

### 7. Szenarien sichern und zurückholen

| Anlass                                                         | Vorgehen                                                                                                                                               |
|----------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------|
| Aktuellen Stand einer Variante weitergeben oder extern ablegen | Projekt und Variante auswählen, **Szenario → Export** öffnen und die JSON-Datei sichern                                                                |
| Frühere Bearbeitung wieder aufnehmen                           | **Szenario → Gesicherte Version als neue Kopie verwenden → Eigene Versionen laden** öffnen, einen Stand wählen und unter einem neuen Namen **Anlegen** |
| Alte Variante aus der Arbeitsübersicht nehmen                  | **Szenario → Archivieren**. Die Variante bleibt im **Archiv** und kann dort über **Wiederherstellen** zurückgeholt werden                              |
| Betrieb nach einem Datenträgerausfall wiederherstellen         | Projektdaten einschließlich Standortpaket und Verlauf, Profile, privates Zugangsregister und benötigte Jobs auf einem getrennten Medium sichern        |

Die JSON-Datei aus **Export** enthält die Szenariodaten. Für ein vollständiges Backup braucht es auch das Basismodell und gegebenenfalls die vom Projekt referenzierten Standortdaten. Im Datenverzeichnis von MOF-sapflow liegen die Varianten unter `projekte/mof_sapflow/varianten/` und der lokale Verlauf unter `varianten/.verlauf/`. Beim Wiederherstellen einer früheren Version prüft KlimaCheck die gespeicherte Prüfsumme und legt eine neue Variante an. Frühere Stände sind für Ersteller und Admin verfügbar. [Szenariosicherung und Wiederherstellung](#docs-web-de-betriebsanleitung--frühere-szenariostände-sichern-und-wiederverwenden)

<a id="docs-web-de-zugaenge--wenn-ein-projekt-ein-szenario-oder-eine-aktion-fehlt"></a>

### Wenn ein Projekt, ein Szenario oder eine Aktion fehlt

| Beobachtung                                      | Zuerst prüfen                                                                                                                        |
|--------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| Projekt fehlt beim gewünschten Login             | Im Projekt unter **Mitglieder** oder **Teilen** eingetragen? Im Reiter Nutzer zeigt **Mitglied in** die Projekte                     |
| Im Szenariomenü steht nur **Ist**                | Das Projekt ist mit dem Login geteilt. Für eigene Arbeit **Meine Arbeit → Als eigenes Projekt kopieren** oder als Mitglied eintragen |
| Ein Mitglied sieht nicht alle Varianten          | Spalte **Varianten (Übergang)** in der Mitgliedertabelle                                                                             |
| Maßnahmen, Rechnen oder Export fehlen            | **Rolle**, **Gast** und die Beziehung zum Projekt prüfen. **Ansicht als** dient der lesenden Kontrolle                               |
| Ein früheres Szenario fehlt in der aktiven Liste | In der Szenarioauswahl unter **Archiv** nachsehen                                                                                    |

<div id="docs-web-de-betriebsanleitung--anfang">

</div>

<a id="docs-web-de-betriebsanleitung--betrieb-eigene-arbeiten-referenzen-und-ergebnisse"></a>

# Betrieb: eigene Arbeiten, Referenzen und Ergebnisse

Diese Hilfe beschreibt die Bedienung mit einem Zugang aus Login und Passwort (Zugangsmodell 3 seit 14.12.2026: Projektleitung, Mitglieder, Teilen).

<a id="docs-web-de-betriebsanleitung--zugang-profil-und-projekt-erkennen"></a>

## Zugang, Profil und Projekt erkennen

Prüfe nach der Anmeldung den Zugang und das Profil oben in der Kopfzeile. Ein Gruppenzugang verwendet denselben Arbeitsbestand für die ganze Gruppe. Wechsle bei Bedarf über **Abmelden** zum vorgesehenen Zugang. Die Administration richtet den Zugang ein, weist das Profil zu und stellt das Passwort bereit.

Das **Profil** legt fest, welche Werkzeuge und Ansichten du grundsätzlich verwenden kannst. Deine **Rolle im Projekt** (Leitung, Mitglied, geteilt) bestimmt, in welchen Projekten und Varianten du sie nutzen darfst. **Stufe** (Einfach, Unterricht, Forschung) bestimmt, wie viel du einstellen kannst; die Wahl erscheint nur, wenn dein Zugang mehr als eine Stufe hat. Ein Gastzugang und die Admin-Vorschau **Ansicht als** arbeiten lesend.

| Gruppe in der Projektauswahl      | Was du dort tun kannst                                                                                                                                                                                              |
|-----------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Meine Projekte**                | Projekte, die du leitest: öffnen, vorhandene Szenarien und Läufe ansehen und nach Profilrecht modellieren und rechnen. Das Ist kann die Leitung mit Bearbeitungsrecht und einer höchsten Stufe über Einfach ändern. |
| **Mitglied in**                   | Das Ist, eigene und freigegebene Varianten und ihre fertigen Läufe ansehen. Eigene Varianten anlegen, ändern und teilen. Mit Rechenrecht kannst du in jeder Stufe eigene Varianten und das Ist rechnen.             |
| **Geteilte Projekte (nur lesen)** | `ist` und fertige Ist-Läufe ansehen. Mit Bearbeitungsrecht kannst du in **Meine Arbeit** ein eigenes Projekt daraus erstellen.                                                                                      |
| **Archiv**                        | Archivierte Projekte manuell auswählen, sofern du Zugriff hast. Das Projektarchiv verwaltet die Administration.                                                                                                     |

<a id="docs-web-de-betriebsanleitung--mit-einer-eigenen-kopie-beginnen"></a>

## Mit einer eigenen Kopie beginnen

1.  Hast du bereits ein eigenes Projekt für die Aufgabe, verwende es weiter. Andernfalls wähle unter **Meine Arbeit → Als eigenes Projekt kopieren** eine verfügbare Vorlage und gib einen aussagekräftigen Projekttitel ein. Die Kopie verwendet das Basismodell, die Pläne und die Wetterdaten des Standorts. Szenarien und Läufe legst du im neuen Projekt selbst an.
2.  Unter **Szenario** wählst du bei **Kopie von** den Ausgangsstand. Gib einen neuen Namen mit bis zu 24 Kleinbuchstaben, Ziffern oder Unterstrichen, einen Typ und mindestens einen Tag an. **Anlegen** übernimmt den Stand als bearbeitbare Variante, sofern du das Recht dazu hast. Maßnahmen werden automatisch gespeichert. **Beschreibung** und **Lernziel** speicherst du separat mit **Speichern**.
3.  Unter **Meine Arbeit** findest du in deinen Projekten die eigenen, aktiven Szenarien und Läufe. In einem zugewiesenen Projekt öffnest du die Arbeiten über die Projektauswahl. Im Arbeitsdialog führen die verfügbaren Aktionen zum Szenarioimport, zum JSON-Export, zur Ergebnisansicht oder zum Rezept. **Ergebnisse als ZIP** erscheint, sobald ein Ergebnisarchiv vorliegt und das Profil den Export erlaubt.

Ein Szenario enthält den Modellstand und seine Maßnahmen. Das Fallrezept hält für eine konkrete Rechnung auch Wetter, Zeitraum, Rechenart und Ausgabe fest. Ergebnisse gehören zu diesem Fall. Nach einer Änderung des Szenarios brauchst du für einen Vergleich mit dem neuen Stand ein neues Fallrezept.

<a id="docs-web-de-betriebsanleitung--gemeinsam-an-einem-zugewiesenen-szenario-arbeiten"></a>

## Gemeinsam an einem zugewiesenen Szenario arbeiten

Öffne das zugewiesene Projekt und das für die Gruppe bearbeitbare Szenario. Prüfe in der Kopfzeile, mit welchem Zugang du arbeitest. Änderungen am freigegebenen Original sind danach auch für die anderen berechtigten Zugänge sichtbar. Sprecht ab, wer welche Änderung vornimmt, und haltet den Bearbeitungsstand in Beschreibung und Lernziel fest.

Für unabhängige Entwürfe legst du als Mitglied eigene Varianten im Projekt an. Eine für das Projekt freigegebene Variante kannst du ansehen und kopieren. Zum Ändern der fremden Variante brauchst du eine ausdrückliche Bearbeitungszuordnung. Mit Rechenrecht kannst du das Ist und eigene Varianten selbst rechnen. Läufe für Varianten anderer Mitglieder veranlasst die Projektleitung oder die Administration.

<a id="docs-web-de-betriebsanleitung--mehrere-wetterlagen-nachvollziehbar-vergleichen"></a>

## Mehrere Wetterlagen nachvollziehbar vergleichen

Verwende denselben Szenariostand und ändere je Fall gezielt die Wetterwahl oder das Datum. Halte den Zweck im Fallformular im Schritt **Prüfen** fest und erstelle für jede Einstellung ein eigenes Rezept; das Formular bleibt nach dem Speichern stehen. Mehrere Fälle auf einmal legt die Kommandozeile als Batch an (`python3 -m klimacheck_web.batch anlegen`).

Prüfe die gespeicherten Rezepte vor dem Start. Spätere Änderungen an den aktuellen Formularfeldern ändern ein bereits gespeichertes Rezept nicht. Vergleiche danach im Reiter **Simulationen vergleichen** die verfügbaren Größen. Ein solcher Wettervergleich beantwortet eine andere Frage als die Wirkung einer einzelnen Maßnahme. Halte deshalb die veränderten Einstellungen, beide Fallkennungen und die betrachtete Modellortszeit in deiner Auswertung fest.

<a id="docs-web-de-betriebsanleitung--frühere-szenariostände-sichern-und-wiederverwenden"></a>

## Frühere Szenariostände sichern und wiederverwenden

Vor jeder Änderung einer vorhandenen Szenariodatei sichert der Server deren vorherige Bytes mit Prüfsumme. Scheitert die Sicherung, wird die Änderung nicht gespeichert. **Szenario → Gesicherte Version als neue Kopie verwenden → Eigene Versionen laden** zeigt die neuesten gesicherten Stände. Eine Version auswählen, oben einen neuen Namen, Typ und Tags angeben und **Anlegen** wählen. Der Server prüft die Prüfsumme; die Wiederherstellung erzeugt eine neue Kopie und überschreibt das Original nicht. Frühere Versionen sind nur für den Ersteller und Admins zugänglich. Ältere Sicherungsdateien werden nicht automatisch gelöscht.

**Export** sichert das aktuelle Szenario als JSON zum Herunterladen. **Import** erzeugt mit neuem Namen, Typ und Tags eine eigene Variante. Ein Szenarioexport enthält Maßnahmen, aber keine vollständigen Standortpakete oder Simulationsergebnisse.

Die lokalen Versionen schützen vor versehentlichen Änderungen, nicht vor dem Ausfall derselben Festplatte. Für Betriebssicherungen müssen Administration und Betreiber zusätzlich Projekte, Zugangs-/Erstellerregister, Profile und Jobs auf einem getrennten Speichermedium sichern. Das ist kein automatisch eingerichteter externer Sicherungsdienst.

<a id="docs-web-de-betriebsanleitung--eine-rechnung-vorbereiten-und-ihre-eingaben-exportieren"></a>

## Eine Rechnung vorbereiten und ihre Eingaben exportieren

Öffne **Fall planen** und prüfe Modell, Wetter und Rechnung. Das Fallrezept ist die vorgelagerte Steuerung; gespeicherte Rezepte dienen als Vorlage für neue Fälle. Unter **Simulation planen → Domain und Modelleingaben herunterladen** stehen bei entsprechendem Profilrecht die tatsächlich vorhandenen Exporte bereit:

| Download                  | Inhalt und Grenze                                                                                                                                             |
|---------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Domain für QGIS (.gpkg)   | Eingefrorenes Raster als Zellpolygone, Domainumriss, Gebäude-/Materialcodes, Bäume/Pflanzen und Materialtabellen; keine verlorene ursprüngliche CAD-Geometrie |
| Domain (.nc)              | Standortzustand nach Maßnahmen mit Materialzuordnung und Raumbezug                                                                                            |
| Alle Modelleingaben (.nc) | Vorbereitete Originaleingaben samt Prüfsummen, Rezept, Wetter und vorhandenen Antriebsdateien; keine Simulationsergebnisse                                    |

Der Export verwendet den beim Fallbau eingefrorenen Zustand, nicht ein inzwischen geändertes Szenario. Bei LES ist das Eingabearchiv erst mit erzeugtem dynamischem Antrieb vollständig. Alte Fälle ohne gespeicherte Domain können diesen Export nicht nachträglich aus aktuellen Projektdaten erhalten. Ausgegraute Downloads weisen auf fehlenden Fallzustand oder fehlende Berechtigung hin. Einzelheiten: [Exportvertrag (Band 2)](band2.de.md#spec-modellexport--anfang).

Fertige Fälle werden nicht unter demselben Namen neu gestartet oder überschrieben. Für andere Einstellungen einen neuen Fall aus einem Rezept beziehungsweise einer eigenen Szenariokopie anlegen. Diese Funktionen ändern keine laufende Simulation.

<a id="docs-web-de-betriebsanleitung--ordnung-halten"></a>

## Ordnung halten

Gib dem Projekt einen Titel zur Fragestellung, etwa „Schulhof – Schatten am Pausenplatz“. Verwende innerhalb des Projekts kurze Variantenkennungen wie `baum_pausenplatz` und `heller_belag`. Halte Annahmen und Fragestellung in der Szenariobeschreibung fest. Im Fallformular, Schritt **Prüfen**, kannst du Zweck und Tags erfassen. Eine **Notiz** am eigenen Lauf hält später beispielsweise fest, welcher Vergleich als Abgabe dient oder warum ein Probelauf verworfen wurde.

``` ablauf
Aktive Übersicht | Behalte die Variante und die Fallkennungen, auf die sich dein Vergleich stützt.
Archiv | Archiviere ausgesonderte eigene Varianten und inaktive Läufe jeweils einzeln.
Wiederherstellen | Wähle das passende Archiv und hole nur den Stand in die Übersicht zurück, den du wieder brauchst.
```

| Was soll aus der laufenden Arbeit heraus? | Wo du es wiederfindest und was erhalten bleibt                                                                                                                                                                                                        |
|-------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Eigene Variante                           | Unter **Szenario → Archivieren** aus der aktiven Gruppe nehmen. Im Szenariomenü unter **Archiv** auswählen und **Wiederherstellen**. Das Basismodell und ihre Läufe bleiben erhalten.                                                                 |
| Eigener inaktiver Lauf                    | Unter **Simulation planen → Simulationen dieses Standorts** anhand der Fallkennung finden und **Archivieren**. Wähle bei **Übersicht** das **Archiv** und am Lauf **Wiederherstellen**. Wartende und laufende Fälle sind vom Archivieren ausgenommen. |
| Ganzes Projekt                            | Die Administration archiviert das Projekt. Du kannst es mit bestehender Freigabe weiterhin unter **Archiv** öffnen.                                                                                                                                   |
| Früherer Bearbeitungsstand                | Unter **Szenario → Gesicherte Version als neue Kopie verwenden** eine eigene frühere Version laden. Gib der Kopie einen neuen Namen.                                                                                                                  |

Die Laufliste kennt **Aktive Übersicht**, **Eigene Arbeiten**, **Freigegebene Ergebnisse**, **Archiv** und **Alle sichtbaren**. Die Suche findet unter anderem Fallkennung, Szenario, Titel und Laufnotiz. **Meine Arbeit** zeigt eigene aktive Einträge; zum Wiederherstellen verwendest du die jeweilige Archivauswahl.

Ein gespeichertes Rezept, ein gebauter Fall und ein Lauf mit Ausgabe sind verschiedene Arbeitsstände. Bei **Meine Arbeit** hilft dir der Status, ein unbenutztes Rezept oder einen abgebrochenen Versuch von einem Ergebnis zu unterscheiden. Ein Szenario zu archivieren archiviert seine Fälle nicht mit. Archivierte Szenarien werden bei der Ermittlung von h_max weiterhin berücksichtigt und können damit das Gitter neuer Fälle beeinflussen. Archivieren ändert die Übersicht. Dateien, Ergebnisse, Speicherbelegung und Zugriffsrechte bleiben erhalten. Wenn Dateien tatsächlich entfernt werden sollen, gib der Administration Projekt und vollständige Fallkennung an. Sichere vorher die benötigten Ausgaben. Die Verwaltung der Jobordner gehört zur [Admin-Hilfe (Band 2)](band2.de.md#docs-web-de-adminhilfe--anfang).

<a id="docs-web-de-betriebsanleitung--neuigkeiten-nach-der-anmeldung"></a>

## Neuigkeiten nach der Anmeldung

Angemeldete Nutzende erhalten den Hinweis nach dem Laden der Oberfläche einmal pro Veröffentlichung und Browser. Bei offenem Dialog oder Zeichenwerkzeug bleibt zunächst der Button **Neuigkeiten · neu** als Einstieg. **Gelesen · schließen** speichert nur die Veröffentlichungskennung lokal im Browser. **Neuigkeiten** öffnet den Hinweis erneut. Es gibt keine serverseitige Lesestatistik und keinen E-Mail-Versand. Bei gemeinsamem Browser gilt die Lesemarkierung für diesen Browser, nicht getrennt für Personen. Nach Löschen der Website-Daten erscheint der Hinweis wieder. Aktive Sitzungen werden durch das Veröffentlichen nicht unterbrochen.

<div id="docs-web-de-unterrichtsprofile--anfang">

</div>

<a id="docs-web-de-unterrichtsprofile--unterricht-vorbereiten"></a>

## Unterricht vorbereiten

**Admin → Unterricht vorbereiten** bündelt Projekt, Stufe (Einfach, Unterricht oder Forschung), Lernpfad und bestehende Zugänge. Lege ein Kursprofil an oder öffne einen vorhandenen Kurs. Wähle die Vorlage **Mikroklima auf der Spur** und das Projekt **HumF**. Wenn HumF im Katalog steht, setzt **HumF-Beispiel einrichten** beides voraus. Für einen Versuch ohne eigene atmosphärische Rechnung kann die Gruppe vorhandene Ergebnisse auswerten. Der Haken **Fälle planen und rechnen** gibt die Fallplanung frei, soweit der Projektzugriff des Lernzugangs dies erlaubt.

Unter **Aktionen je Lernschritt** kannst du für diesen Kurs einzelne Knöpfe ausblenden. **Lernschritte prüfen** nennt offene Voraussetzungen je Aktion, etwa eine fehlende Baumvorlage, eine gesperrte Fallplanung oder fehlende Beobachtungen. Die Prüfung berücksichtigt den bereits eingeräumten Projektzugang und prüft ein zugeordnetes Laufpaar. Arbeitsaufträge bleiben redaktionell zu prüfen. Nach dem Speichern öffnet **Lernpfad-Vorschau** den Pfad im Admin-Modus. **Ansicht als Lernzugang** öffnet die schreibgeschützte Sicht des zugewiesenen Kontos. Lernende öffnen den Kurs mit ihrem eigenen Login über **Lernpfad öffnen**.

Die Kursleitung wird pro Kursprofil ausdrücklich ausgewählt. Sie sieht **Unterricht vorbereiten** in der normalen Oberfläche und kann ihre zugewiesenen Kurse pflegen. Sie kann weder das Kursprojekt wechseln noch Zugänge zuweisen oder die vom Volladmin freigegebenen Werkzeuge und Rechenrechte erweitern. Sie wählt Ist-Lauf und Plan-Lauf, die Werkzeuge der Schritte und unter **Texte je Schritt** eigene Aufträge in Deutsch und Englisch; leer gelassen gilt das Original, **Original wiederherstellen** setzt einen Schritt zurück. Beim Lernpfad **Schulhof planen** schaltet sie dazu **„Selbst ausprobieren“ anbieten** an oder aus. Die Seite prüft beim Wählen sofort: Der Ist-Lauf muss aus dem Ist stammen, der Plan aus einer für das Projekt freigegebenen Variante, und jeder Lernzugang muss Mitglied des Kursprojekts sein. Sonst nennt sie den Grund und speichert nicht. Leitet sie das Kursprojekt, stellt sie unter **Höchste Höhen im Projekt** (eingeklappt) die höchste Höhe für Bäume und für Gebäude ein und speichert sie mit **Höhen speichern** (`POST /api/unterricht/hoehen`; ohne Einstellung je 30 m). Im Kurs übernimmt das Formular für Mitglieder alle Werte vom Ist-Lauf und zeigt sie gesperrt; für Projektleitung und Admin gilt das nicht. Hinweise für den Unterricht: [Handreichung Schulhof planen](#docs-web-de-handreichung-schulhof--anfang). Beiden Rollen steht die Beobachtungsansicht offen. Die Kursleitung kann Beobachtungen für die von ihr betreuten sichtbaren Kursprojekte importieren.

<a id="docs-web-de-unterrichtsprofile--mikroklima-auf-der-spur"></a>

### Mikroklima auf der Spur

Die fünf Schritte verbinden Frage, Sensorprotokoll, Fallrezept, Vergleich und Erklärung. Als Übung produziert **Messung und Modell → Beispielreihe übernehmen** eine ausdrücklich synthetische Reihe an zwei freien Modellzellen des gewählten Projekts. Für den Ist-Fall wird ein Lauf mit passendem Datum und Zeitfenster gebaut oder bereitgestellt. Mit demselben Ablauf untersucht die Gruppe anschließend die Praktikumsdaten. Der Vergleich mit synthetischen Daten demonstriert die Arbeitsweise.

**Beobachtungen importieren** nutzt UTF-8-CSV mit der Kopfzeile `sensor,lon_deg,lat_deg,height_m,quantity,unit,time,interval_s,value`. Koordinaten stehen in WGS84, die Höhe in Metern über Grund und die Einheit als `degC`. `tsurf` bezeichnet Oberflächentemperatur. Dafür steht `height_m` auf null und die Herkunft beschreibt die Zieloberfläche. `ta2m` bezeichnet Lufttemperatur; ein Modellvergleich ist für zwei Meter über Grund möglich. `time` ist ein ISO-Zeitstempel mit Offset, bei Mittelwerten das Ende des Fensters. `interval_s` ist dessen Dauer in Sekunden. Verwende für die regulären LES-Ausgaben 3600 für Stundenmittel oder 1800 für Halbstundenmittel, passend zum Messfenster. Null steht für eine Momentaufnahme. Liegen beide Ausgaben vor, bestimmt die Dauer jeder Messung, aus welcher Datei der Wert stammt. Sensorposition und Messhöhe bleiben je Sensor-ID gleich. Roh-CSV, Quelle, Nutzungsfreigabe, Erhalt und Aufbereitung stehen mit SHA‑256 unter `KC_DATEN/projekte/<projekt>/beobachtungen/<kennung>/`.

Beim Vergleich werden die Koordinaten ins gespeicherte Kerngitter projiziert. Die NetCDF-Zeitachse bestimmt die absolute Modellzeit. Innerhalb der gewählten Zeittoleranz wird der nächstgelegene Ausgabezeitpunkt mit derselben Mittelungsdauer verwendet. Bei einer mittleren Ausgabe vergleicht der Leser die Enden der Intervalle. Der Modellwert stammt aus der Zelle, in die die Sensorposition fällt. Die Tabelle zeigt beide Zeitstempel, ihren Abstand, Beobachtung und Modellwert sowie Modell minus Beobachtung. Die Feldgrößen sind Oberflächentemperatur und die 2-m-Lufttemperatur einer LES. PALM bezieht die 2-m-Höhe auf die jeweils nach oben gerichtete Modelloberfläche. Prüfe für die Interpretation daher auch die Zieloberfläche an der Sensorposition. Die Beobachtungen sind ein eigener Datenbestand. Gemessene Wetterreihen für den [Modellantrieb](#docs-web-de-anleitung--wetter-meteo-profil) werden weiterhin beim Wetter gewählt.

Die Standortzeichnung zeigt schematisch, wie die Messorte A und B vom Lageplan eines erfundenen Campus ins PALM-Gitter übertragen werden. Die Farben kennzeichnen Flächen und Schatten. Die Zeichnung wurde mit dem eingebauten ImageGen erstellt. Die drei Fachdiagramme zeigen Sensorbezug, UTC-Umrechnung und einen synthetischen Vergleich. Sie sind mit [dem Diagrammskript](belege/scripts/lernpfad_mikroklima_bilder.py) reproduzierbar.

<a id="docs-web-de-unterrichtsprofile--eigenen-lernpfad-zusammenstellen"></a>

## Eigenen Lernpfad zusammenstellen

Unter [**Admin → Lernpfade** (Band 2)](band2.de.md#docs-web-de-unterrichtsprofile--eigenständige-lernpfade) eigene Inhalte anlegen, bearbeiten oder importieren. **Profile → Lernpfad zuordnen** verbindet einen gespeicherten Pfad mit einem Projekt und bei Bedarf mit einem Laufpaar.

Unter **Profile → Simulationsassistent** lässt sich die Abfolge der Rechenformulare und deren Beschriftung anpassen. Verfügbare Materialien, Bäume, Wetterlagen und Rechenrechte werden im Profil festgelegt.

Unter **Darstellung → Kartentitel** stehen **Untersuchungsgebiet** und **Schulhof** zur Wahl. Die Einstellung heißt in der Profildatei `darstellung.kartentitel` und verwendet `study_area` oder `schoolyard`.

Technische Ablage: optional `darstellung.assistent` mit `titel`, `einleitung`, `schritte` (Baustein, Titel, Text, Grafik) und `beschriftungen`. Bestehende Profile ohne diesen Block verwenden den Standardassistenten.

<a id="docs-web-de-unterrichtsprofile--schwebender-lernpfad-für-den-bachelor-kurs"></a>

### Schwebender Lernpfad für den Bachelor-Kurs

Die Profilvorlage **`bachelor_modellieren_2026`** verbindet die vorhandene Satelliten-LST-Auswertung mit physikalischer Oberflächenmodellierung in einer Kurssitzung: Hotspot und Frage → Prozesshypothese → eine Maßnahme → Befund oder Prognose → Urteil und Grenzen. Der Oberflächenmodus gibt Luft und Wind vor; aus ihm wird keine berechnete Luftabkühlung abgeleitet. LES bleibt außerhalb dieses Kurspfads. Didaktische Grundlagen und Modellgrenzen: [SCIENCE](#science--anfang).

Für einen neuen Pfad lassen sich je Schritt ein Arbeitsauftrag, ein **Erwartetes Ergebnis** und Kartenaktionen erfassen. Im Bachelor-Kurs sind alle fünf Denk- und Dokumentationsschritte vorgesehen. Das Fenster ist nicht modal: am Kopf verschieben, verkleinern und über **Lernpfad öffnen** in der Kopfzeile fortsetzen. Die Karte bleibt bedienbar. Notizen, aktuelle Position und eigene Häkchen bleiben beim Schrittwechsel und Wiederöffnen innerhalb derselben geöffneten Seite erhalten. Sie werden weder serverseitig gespeichert noch nach dem Neuladen wiederhergestellt. **Lernnotiz herunterladen** sichert Aufträge, Notizen, Selbstprüfung und letzte Kartenhinweise lokal als Text. Häkchen sind keine fachliche Bewertung.

Der normale Rezeptassistent (das Fallformular) steht dagegen fest unter **Simulation planen** und hat kein Schließen. Seine Kartenaktionen halten die Eingaben; eine neu angelegte Szenariokopie wird in der Auswahl übernommen. Der erneute Klick auf **Fall planen** erhält die laufende Bearbeitung. Lernpfad und Fallformular haben getrennte Fenster und stören sich nicht.

**Als Admin testen.** Unter **Admin → Lernpfade → Lernpfad-Vorschau** ein Profil mit gespeichertem Lernpfad auswählen und **Vorschau öffnen** anklicken. Im Profileditor führt auch **Lernpfad zuordnen → Vorschau öffnen** dorthin. Die schreibgeschützte Vorschau verwendet das gespeicherte Profil und die zugeordnete Projektkarte. Lernende öffnen den Pfad über **Lernpfad öffnen** mit ihrem eigenen Zugang.

Der Vergleichsschritt bietet ausschließlich abgeschlossene Oberflächenfälle des gewählten Projekts als Ist-/Maßnahmenauswahl an. Modus, Gittergröße, Antrieb und Zeitbezug werden vor dem Öffnen verglichen; die vorhandene Ergebnisansicht bleibt für weitere Hinweise zuständig. Neu gezeichnete Ideen werden nicht als berechnete Variante ausgegeben. Fehlt ein Paar, wird die Erwartung ausdrücklich als noch ungeprüfte Prognose dokumentiert. Kein Lernpfadknopf startet ein Modell.

Über **Admin → Profile → Mitgelieferte Profilvorlage** lässt sich der Kurs als neues Profil übernehmen. Ein vorhandenes Profil derselben Kennung wird nicht überschrieben. Erst **Speichern** schreibt den Entwurf.

Die mitgelieferte Profilvorlage hat zunächst **keine Projektfreigabe und keine Rechenrechte** und legt keine Nutzergruppe an. Zuerst einen vorhandenen Marburger Fall zuordnen, anschließend das Profil den gewünschten Zugängen zuweisen. Ein eigenes Gruppenprojekt und Kopien von Ergebnissen sind davon getrennte Einrichtungsschritte.

Technisch ergänzt der optionale Schalter `darstellung.assistent.lernmodus` die vorhandenen Text-/Grafikmodule um `abschluss` und `aktionen` je Schritt. Alte Profile funktionieren unverändert. **Vor Installation eines solchen Profils eine Webinstanz mit der neuen Profilprüfung laden**; ältere laufende Prozesse kennen die zusätzlichen Schlüssel nicht. Die versionierte Vorlage allein ändert keine bestehende lokale Profildatei.

<a id="docs-web-de-unterrichtsprofile--aktivieren-und-pflegen"></a>

## Aktivieren und pflegen

<a id="docs-web-de-unterrichtsprofile--drei-stufen"></a>

### Drei Stufen

Unter **Profile → Darstellung → Höchste Stufe** legt die Lehrkraft die höchste Stufe fest; mit **Wechsel zu niedrigeren Stufen** dürfen Nutzende eine niedrigere Stufe wählen und wieder zurück. Höhere Stufen enthalten die niedrigeren. Gespeichert ist die Stufe in `darstellung.ablauf` (entdecken = Einfach, unterricht = Unterricht, wissenschaft = Forschung; ein alter Wert `wahl` gilt als Forschung).

| Stufe      | Bedienung                                                                                                                                                               | Vorbereitung durch Lehrkraft / Administration                                                                             |
|------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------|
| Forschung  | vollständiges Fallformular mit LES; Modell, Wetter, Rechnung und Ausgabe prüfen                                                                                         | geeignete Projekte/Daten und freigegebene Parameter festlegen                                                             |
| Unterricht | nur Oberflächenrechnung; Tag, Wetter, Umgebung, Reihen, OpenData und Materialien nach Rechten; Untersuchungsgebiet ansehen, Maßnahmen erproben und Ist/Plan vergleichen | Profil kopieren, Fragestellung, Vorlagen, Wetter und veränderbare Parameter auswählen                                     |
| Einfach    | nur Oberflächenrechnung; Gebiet, Szenario und Gestaltungswerkzeuge, alles andere fest mit kurzem Text                                                                   | genau einen Beispielhof/Projektzugang zuweisen, wenige Werkzeuge und Materialien freigeben, Wetter und Rechnung festlegen |

Kurse behalten ihren Wechsel; ein Kurs mit einer Stufe zeigt kein Auswahlfeld.

Die mitgelieferte Konfiguration enthält zusätzlich die Muster `wissenschaft` und `entdecken`. Bestehende lokale Profil-Dateien werden nicht automatisch überschrieben: dort ein vorhandenes Profil kopieren und den Ablauf einstellen. Die Entdecken-Vorlage hat anfangs **keine Projektfreigabe** und kann erst nach Zuweisung eines Beispielhofs verwendet werden. Für diese Vorlage nur Belag/Baum, wenige Materialien und feste Baumparameter freigeben; technische Rechte wie Diagnose, Projekte verwalten und Wetter bearbeiten weglassen. Vor dem Unterricht Ausgangsfall und gewünschte Vergleichsfälle vorbereiten. Neue Ideen brauchen zunächst eine Rechnung; die Oberfläche erzeugt keine fiktiven Temperaturergebnisse.

Die Rechenartauswahl nennt **Oberflächenrechnung zuerst, LES danach**. Einfach und Unterricht verwenden ausschließlich die Oberflächenrechnung: LES wird in den Auswahlen entfernt und auch an der API zurückgewiesen. Für dieses Lehrprofil wird die wirksame Rechenart auf Oberflächenrechnung und die Ensemblekennung auf null gesetzt. Vorhandene Fälle und laufende Prozesse werden nicht umgestellt.

Die Workflowkarten verwenden die vorhandenen Erklärgrafiken; Aktionen führen zur bestehenden Hofkarte und Ergebnisanzeige. Beim ersten Eingriff in den Ist-Zustand entsteht eine eigene Variante `meine_idee…`, der Ausgangshof bleibt erhalten. Präsentationswechsel schaltet keine Rechte frei. Ein festgelegter Ablauf wird im Formular beibehalten; API-Prüfungen gelten auch für manipulierte Aufrufe.

Ein Profil für den Forschungsablauf kann frei einstellbare Rechenwerte und das Rechenrecht anbieten. RANS, die Auswahl „Experte“ und PALM-Detaileinstellungen setzen zusätzlich die [PALM-Expertenfreigabe am einzelnen Zugang (Band 2)](band2.de.md#docs-web-de-zugaenge--verwaltung) voraus.

<div id="docs-web-de-handreichung-schulhof--anfang">

</div>

<a id="docs-web-de-handreichung-schulhof--handreichung-lernpfad-schulhof-planen"></a>

# Handreichung: Lernpfad „Schulhof planen“

Version 0.3.0-rc. Für Lehrkräfte. Bedienung: [Anleitung](#docs-web-de-anleitung--anfang), Einrichtung: [Unterrichtsprofile](#docs-web-de-unterrichtsprofile--unterricht-vorbereiten).

<a id="docs-web-de-handreichung-schulhof--ziel"></a>

## Ziel

Die Lernenden vergleichen einen heißen Sommertag auf dem Schulhof, so wie er heute ist (das **Ist**), mit einem Plan der Lehrkraft. Sie prüfen eine eigene Vermutung an zwei Orten: einem sonnigen und einem schattigen. Sie lernen, dass ein Modell eine Rechnung unter Annahmen ist und keine Messung. Der Lernpfad läuft in der Stufe **Einfach**: Die Lernenden gestalten und vergleichen; Tag, Wetter und Rechenwerte stellen sie nicht ein.

<a id="docs-web-de-handreichung-schulhof--ablauf-in-90-minuten"></a>

## Ablauf in 90 Minuten

| Zeit   | Schritt                    | Was die Gruppe tut                                                     |
|--------|----------------------------|------------------------------------------------------------------------|
| 15 min | 1 Zwei Orte, 2 Vermutung   | einen sonnigen und einen schattigen Ort wählen, Vermutung aufschreiben |
| 15 min | 3 Der Tag heute (Ist)      | Werte über den Tag an beiden Orten ablesen                             |
| 15 min | 4 Der Plan der Lehrkraft   | ansehen, was der Plan ändert                                           |
| 20 min | 5 Ist und Plan vergleichen | dieselbe Uhrzeit, dieselben Orte, Einheit mitschreiben                 |
| 15 min | 6 Eure Antwort             | Vermutung prüfen, zwei Grenzen des Modells nennen                      |
| 10 min | Abschluss                  | Ergebnisse der Gruppen nebeneinanderlegen                              |

Die Schritte 1 bis 6 sind der Pflichtteil. Beide Rechnungen sind vorher fertig; im Unterricht startet keine Rechnung. Ohne die Schritte 7 bis 9 ist der Lernpfad vollständig.

**Selbst ausprobieren (Schritte 7 bis 9, freiwillig).** Die Gruppe legt eine eigene Idee an und ändert zuerst nur eine Sache, rechnet sie und vergleicht mit dem Ist und mit dem Plan. Das lohnt sich nur, wenn die Rechnung in die Stunde passt. Prüfen Sie das vorher mit einem eigenen Probelauf. Je Zugang wartet oder läuft höchstens eine Rechnung.

<a id="docs-web-de-handreichung-schulhof--vorbereitung"></a>

## Vorbereitung

1.  **Höchste Höhen prüfen:** Auf **Unterricht vorbereiten** stehen unter **Höchste Höhen im Projekt** die höchste Höhe für Bäume und für Gebäude, ohne Einstellung je 30 m. Höher setzen die Gruppen nichts. Die Werte bestimmen auch das Raster der Rechnung: Die Oberfläche richtet das Raster nach dem größeren der beiden Werte aus; nur ein höheres Gebäude im Ist hebt es weiter an. Stellen Sie die Werte deshalb ein, **bevor** Sie Ist und Plan rechnen. Ist der gewählte Ist-Lauf niedriger gebaut als diese Werte, nennt die Seite beide Höhen: Höhere Ideen lassen sich mit ihm nicht vergleichen. Speichern geht trotzdem.
2.  **Zwei Läufe rechnen:** das Ist und den Plan, beide als Oberflächenrechnung (die Luft ist vorgegeben) mit demselben Tag, demselben Wetter, demselben Raster und **denselben höchsten Höhen**. Ändern Sie die Höhen später, rechnen Sie Ist und Plan neu.
3.  **Den Plan freigeben:** In der Variante des Plans **Für das Projekt freigeben** einschalten. Sonst sehen die Gruppen ihn nicht.
4.  **Kurs einrichten:** Die Verwaltung legt Kurs, Projekt, Kursleitung und Zugänge an. Die Kursleitung wählt auf **Unterricht vorbereiten** den Ist-Lauf, den Plan-Lauf, die Werkzeuge für Schritt 7, eigene Texte je Schritt und ob „Selbst ausprobieren“ angeboten wird. Ungeeignete Läufe meldet die Seite sofort mit Grund und speichert sie nicht.
5.  **Ein Zugang je Kleingruppe**, ohne echte Namen, zum Beispiel „gruppe1“. Jeder Zugang muss Mitglied des Kursprojekts sein.

Eigene Ideen der Gruppen rechnet KlimaCheck immer mit Tag, Wetter und Rechenwerten des Ist-Laufs; das Formular zeigt diese Werte gesperrt. Mit denselben höchsten Höhen passt jede erlaubte Idee in das Raster des Ist. Wurde das Ist mit kleineren Höhen gerechnet und ist eine Idee höher, startet die Rechnung nicht; die Seite sagt dann, dass das Ist neu gerechnet werden muss. Sie selbst als Projektleitung rechnen ohne diese Übernahme und ohne Höhengrenze.

Notizen und Fortschritt bleiben für die Sitzung im Browser-Tab der Gruppe und sind dort nach dem Neuladen weiter verfügbar. Sie gehen nicht an den Server. Zum Mitnehmen gibt es den Download der Notizen.

<a id="docs-web-de-handreichung-schulhof--häufige-fehldeutungen"></a>

## Häufige Fehldeutungen

- **Strahlungstemperatur 60 °C** heißt nicht, dass die Luft oder ein Mensch 60 °C warm ist. Sie fasst zusammen, wie viel Sonne und Wärme der Flächen ringsum ankommt.
- **Graue Flächen** haben keinen Wert. Sie sind nicht kühl.
- **UTCI** ist die gefühlte Belastung in °C, kein Wert vom Thermometer.
- **Luft und Wind** sind vorgegeben. Das Modell zeigt vor allem Sonne, Schatten und Boden.
- **Der Unterschied an einem Ort** gilt nicht für den ganzen Schulhof.

Diese Hinweise stehen auch im Lernpfad, jeweils beim passenden Schritt.

<a id="docs-web-de-handreichung-schulhof--grenzen"></a>

## Grenzen

- Ein Rechentag liefert Modellwerte unter vorgegebenen Bedingungen. Soll der Vergleich zeigen, was allein die Maßnahme bewirkt, halten Sie die übrigen Bedingungen gleich. Sie können auch eine unterschiedliche Bodentemperatur untersuchen. Halten Sie dann im Vergleich fest, welche Startwerte Sie gewählt haben. Die Seite prüft ausgewählte Angaben zu Antrieb, Raumbezug, Gitter und Zeit. Die Bodeninitialisierung steht in den Laufberichten.
- Wurde eine Idee nach der Rechnung geändert, gehört das Ergebnis zu einer früheren Fassung. Die Seite sagt das.
- Die Oberflächenrechnung berechnet keine Strömung. Wirkungen über den Wind, etwa Durchlüftung, zeigt sie nicht.

<div id="docs-web-de-anleitung--anfang">

</div>

<a id="docs-web-de-anleitung--klimacheck-web-anleitung"></a>

# KlimaCheck Web – Anleitung

Version 0.3.0-rc.

Grundfassung vom 24.12.2026 für Version 0.2.0, seither abschnittsweise für die Entwicklung von 0.3 ergänzt. Den Umfang der Einzelabgleiche führt [STATE](belege/STATE.md). Kurzfassung: [Kurzanleitung](#docs-web-de-kurzanleitung--anfang). Technischer Stand und Tests: [Softwarestand](belege/STATE.md). Alle Skripte mit Aufruf: [Werkzeuge (Band 2)](band2.de.md#docs-werkzeuge--anfang). Fachliche Begründung des LES-Aufbaus: [Methode LES-Tagesgang (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--anfang).

<a id="docs-web-de-anleitung--zweck-und-grenzen"></a>

## 1. Zweck und Grenzen

Mit KlimaCheck vergleichst du den Bestand und geplante Änderungen, etwa mehr Schatten oder einen anderen Bodenbelag, mit dem Stadtklimamodell PALM ([Maronga et al. 2020](#lit_maronga2020)). Ein Szenario verbindet das Basismodell eines Standorts mit Maßnahmen. Eine Rechnung braucht ein Fallrezept mit Wetter, Zeitraum, Rechenart und Ausgaben.

Vergleiche Varianten unter gleichen Modellbedingungen. Die Läufe können einen Idealtag oder eine verfügbare Zeitreihe als Wetterantrieb verwenden. In der Ergebnisansicht siehst du Modellwerte; Aussagen über einen realen Ort hängen auch von der Qualität der Eingaben und einer passenden Messprüfung ab.

<a id="docs-web-de-anleitung--start"></a>

## 2. Start

Öffne die Adresse deiner KlimaCheck-Instanz. Bei einem eingerichteten Personen- oder Gruppenzugang meldest du dich mit Login und Passwort an. Ohne Anmeldung zeigt KlimaCheck nur die Anmeldeseite. Prüfe oben den angezeigten Zugang und das Profil. Wähle unter **Untersuchungsgebiet** oder **Schulhof** ein Projekt. Die [Kurzanleitung](#docs-web-de-kurzanleitung--anfang) führt durch einen Vergleich von Bestand und Variante. [Projekte, Freigaben und eigene Arbeiten](#docs-web-de-betriebsanleitung--anfang) erklärt, was du in der Projektauswahl siehst.

<a id="docs-web-de-anleitung--aufbau-der-oberfläche"></a>

## 3. Aufbau der Oberfläche

- Die Kopfzeile zeigt Zugang und Profil. Rechts stehen **Hilfe**, **Werkzeuge** und **Neuigkeiten** zusammen, daneben die Verwaltung sowie Sprache und Zugang. Die Sprachwahl gilt für die gesamte Oberfläche einschließlich des Simulationsassistenten; auf der Hauptseite wechselt sie die Sprache ohne Seitenneuladen. Im eingebetteten Assistenten gibt es keinen zusätzlichen Sprachwähler. Darunter stehen die Arbeitsaktionen: **Meine Arbeit** öffnet die persönliche Arbeitsübersicht, wenn sie verfügbar ist. In derselben Gruppe springt **Idee berechnen** (Einfach) beziehungsweise **Fall planen** (ab Unterricht) zum Fallformular in **Simulation planen**, sofern du dort rechnen darfst. **Lernpfad öffnen** führt zu deiner Aufgabe, wenn ein zugewiesener Lernpfad verfügbar ist. Welche Aktionen erscheinen, richtet sich nach deinem Zugang. Die Anzeigegruppe enthält **Stufe** und **Hilfeknöpfe**. **Stufe** wählt Einfach, Unterricht oder Forschung; die Wahl erscheint nur, wenn dein Zugang mehr als eine Stufe hat.
- Links in **Untersuchungsgebiet** oder **Schulhof** wählst du Projekt und Szenario. Klappe **Szenario** oder **Maßnahmen** auf. **Ansicht** wählt, welche Eingabe die Karte zeigt: Material, Bodenprofile, Herkunft, offene Belagszuweisungen oder Gebäudehöhe. Ergebnisse stehen rechts unter **Ergebnisse**. Neue Projekte legst du über die für deinen Zugang angebotenen Aktionen an.
- In der Mitte öffnet **Simulation planen** die Spalte für Wetter, Einstellungen und Läufe. Beim Zuklappen bleiben die Eingaben erhalten. Meldungen stehen am unteren Seitenrand.
- Rechts in **Ergebnisse** wählst du Lauf, Mittelwerte, Skala und Uhrzeit. Darunter stehen **Ausgewählte Simulation** (Vorgabe mit drei Hauptkarten, soweit verfügbar: gefühlte Hitze UTCI, wahlweise PT, Strahlung auf den Körper T_mrt, Oberflächentemperatur), **Simulationen vergleichen** (A gegen B) und **Maßnahmen vergleichen** (jede Variante als Unterschied zur Basis); in allen dreien das Feld **Tagesgang** mit den Messpunkten. In der Standardreihenfolge steht es bei „Simulationen vergleichen“ direkt unter der Tabelle der Mittelwerte, vor den Karten. Jede Ergebniskarte lässt sich mit Strg + Mausrad oder den Knöpfen oben rechts (−, +, ⟲) vergrößern; verschoben wird mit den Rollbalken. **⤢** öffnet die Karte in einem eigenen Fenster über der Seite: am Kopf verschieben, an der unteren rechten Ecke größer ziehen, ✕ oder Esc holt sie zurück. Mehrere Fenster nebeneinander (z. B. A, B und A − B) zeigen beim Überfahren einen Kreis an derselben relativen Bildposition in Karten mit ungefähr gleichem Seitenverhältnis. Der Zeiger prüft nicht, ob die Karten tatsächlich denselben geografischen Ort zeigen. Dafür ist der Raumbezug der Karten maßgeblich. Zoom, Ausschnitt und offene Fenster bleiben beim Neuzeichnen derselben Karte erhalten, etwa nach dem Setzen eines Messpunkts oder einem Uhrzeitwechsel. Eine andere Karte oder ein anderer Kartentitel kann einen eigenen Fensterzustand haben.

**Darstellung und Freigaben.** Das Profil steuert Werkzeuge, Recheneinstellungen und Ansichten. Deine Rolle im Projekt (Leitung, Mitglied, geteilt) begrenzt, wo Änderungen möglich sind. Auch in der Stufe Einfach können Werkzeuge wie Neubau oder Abriss freigegeben sein.

**Stufen.** Die Stufe legt fest, wie viel du einstellen kannst. Höhere Stufen enthalten die niedrigeren.

| Stufe      | Was du tust                                                                                                                                                                               | Rechnung                                      |
|------------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------|
| Einfach    | Gebiet und Szenario wählen und mit Werkzeugen und Materialien gestalten; mit dem Ist-Lauf vergleichen. Tag, Wetter, Rand und Rechenwerte sind fest und stehen als kurzer Text im Formular | nur Oberflächenrechnung                       |
| Unterricht | dazu Tag, Wetter (Idealtag oder Messreihe) und Umgebung wählen; eigene Messreihen, offene Daten, Materialien und Lernpfade, soweit deine Rechte es erlauben                               | nur Oberflächenrechnung                       |
| Forschung  | zusätzliche Facheinstellungen und LES (Large-Eddy-Simulation: sie berechnet die Luftströmung selbst); PALM-Parameter und experimentelles RANS mit gesonderter Expertenfreigabe am Zugang  | Oberfläche und LES; RANS mit Expertenfreigabe |

Die Oberflächenrechnung gibt Luft und Wind vor und berechnet Strahlung, Oberflächen und Boden. Die höchste Stufe legt die Administration an deinem Zugang fest. Darfst du wechseln, wählst du oben eine niedrigere Stufe und wieder zurück. Der Browser merkt sich deine Wahl; ist sie nicht mehr erlaubt, gilt die höchste erlaubte. Die Wahl ändert nur die Ansicht: Was du speichern, bauen und starten darfst, prüft der Server nach deiner höchsten Stufe. Ergebnisse vorhandener LES-Läufe siehst du in jeder Stufe, soweit du den Lauf sehen darfst.

RANS ist ein gesonderter experimenteller Rechenweg. Dafür und für eigene PALM-Parameter brauchst du Forschung und die am Zugang erteilte PALM-Expertenfreigabe; Forschung allein erteilt diese Freigabe nicht. [RANS-Rechenweg (Band 2)](band2.de.md#docs-palm-experten-referenzfaelle--experimenteller-rans-rechenweg)

In der Gattungsauswahl stehen in Forschung die botanischen Bezeichnungen. Einfach und Unterricht ergänzen den Namen in der gewählten Sprache, soweit der Katalog ihn enthält. Namen eigener Baumvorlagen bleiben erhalten. Automatisch ergänzte Feldhilfe-Knöpfe und lange Erklärtexte erscheinen ab Unterricht. Die i-Knöpfe an Ergebnisgrößen und an der Stufenwahl sind auch in Einfach verfügbar; das Erklärfenster zeigt dort Titel und Grafik. Mit **Hilfeknöpfe** oben blendest du die i-Knöpfe insgesamt aus oder wieder ein. Der Browser merkt sich diese Wahl.

Expertengrößen der Ergebnisse und räumliche Schnitte erscheinen nur in Forschung, soweit sie freigegeben und vorhanden sind. **Werkzeuge** und die ausgeführten Befehle brauchen zusätzlich das Recht Diagnose. **Log** in der Laufliste erscheint ab Unterricht mit diesem Recht.

**Felder ein- und ausklappen.** Die Spalte **Simulation planen** ist beim ersten Öffnen der Seite eingeklappt. Mit **einklappen** verkleinerst du eine Spalte auf einen schmalen Griff mit ihrem Namen. Ein Klick darauf klappt sie wieder auf. Die übrigen Spalten nutzen dann die ganze Breite, etwa die Bearbeitungskarte allein zum Abzeichnen eines Plans. Eine Spalte bleibt immer sichtbar. Ziehe die Trennlinie zwischen den Spalten, um ihre Breite zu ändern. Auf schmalen Bildschirmen stehen die Bereiche untereinander; dort gibt es keinen seitlichen Breitenregler. Nebeneinander lässt sich die Breite auch bei eingeklapptem „Simulation planen“ ändern. Ein Doppelklick auf einen Trenner setzt die an diesem Trenner gespeicherte Breite für die aktuelle Spaltenkombination zurück. Der Browser merkt sich die offenen Spalten und speichert die Breiten je Kombination geöffneter Spalten getrennt.

**Zoomen in „Untersuchungsgebiet“.** **+** und **−** über der Karte oder Strg + Mausrad (um die Mausposition) vergrößern bis 800 %, **Ganz** zeigt wieder das ganze Gebiet. Verschoben wird mit den Rollbalken oder dem Mausrad. Ein Plan wird beim Hineinzoomen in feinerer Auflösung nachgeladen (bis 16 Pixel je Zelle).

<a id="docs-web-de-anleitung--standorte"></a>

## 4. Standorte

Der **Standort** liefert das Basismodell mit Gelände, Gebäuden, Belägen und Vegetation. Ein **Projekt** verwendet ein eigenes oder ein bereits vorhandenes Basismodell und enthält seine eigenen Varianten und Läufe. Welche Projekte du siehst, hängt vom Zugang ab. Eine Kopie einer freigegebenen Vorlage verwendet denselben Standort mit eigenen Varianten und Fällen. [Standortpaket (Band 2)](band2.de.md#spec-standortpaket--anfang)

**Ansicht** schaltet die Karte beispielsweise zwischen Material, Herkunft und Gebäudehöhe um. Die Herkunft zeigt, ob ein Wert geprüft oder festgelegt, automatisch zugewiesen oder als Vorgabe übernommen wurde. Der Fallbau kann kartierte Umgebung und einen Rechenpuffer hinzufügen. Den Auswertekern wählst du passend zur Fragestellung und behältst ihn für den Vergleich bei.

Die Materialfarben für Asphalt, Granit, Beton, Beete, Rasen und Kies folgen der Liebig-Legende. Paketoberflächen ohne Katalogzuordnung verwenden je Flächenart Grau, Rasengrün, Wasserblau oder Braun für offenen Boden, mit leichter Helligkeitsstreuung nach dem Materialcode. Wasser, offener Boden und weitere Katalogmaterialien behalten ihre bisherigen Farben. Die Legende nennt weiterhin jedes Material einzeln. Die Farben betreffen die Darstellung, nicht die Materialeigenschaften.

Für die Digitalisierung wähle **Material – Kontrast**. Kräftige Farbtöne und unterschiedliche Helligkeiten helfen, ähnlich benannte Beläge zu unterscheiden. Die Farbe eines Materialcodes bleibt innerhalb des Modells über die Szenarien gleich, auch wenn weitere Materialien hinzukommen. Karte, Legende und Umgebungsübersicht verwenden dieselben Farben. Die Kontrastfarben zeigen keine physikalische Ähnlichkeit an; maßgeblich bleibt der Materialname in der Legende und bei der Kartenabfrage.

<a id="docs-web-de-anleitung--standort-aus-offenen-daten-anlegen"></a>

### Standort aus offenen Daten anlegen

Der Import steht der Administration und Zugängen mit Projektverwaltung und Modellierungsrecht offen. In Projekten unter **Mitglied in** bearbeitest du die freigegebenen Kartierungen mit den erlaubten Werkzeugen.

Wähle unter **Modellbau → OpenData importieren** Hessen oder Nordrhein-Westfalen und gib den Mittelpunkt in WGS84-Koordinaten ein. Die Breite und Länge in Metern bestimmen den Auswertekern. Nach dem Quellenabruf prüft KlimaCheck das Paket und öffnet die Importbasis des neuen Projekts. Prüfe danach Gebäude, Bodenbeläge und die Herkunft der Daten. Der Landesadapter übernimmt DGM1-Höhen für Kern und kartierten Rand. In der Kartenabfrage erscheinen sie als **Geländehöhe über NHN**.

Gebäude und Gebäudeteile verwenden jeweils ihre eigenen Höhenangaben oder die aus ihren eigenen Flächen ableitbare Höhe. Fehlende Höhen werden nicht durch den Wert des übergeordneten Gebäudes ersetzt. Grundrisse sind zweidimensionale Projektionen und sollten zusammen mit den Höhen geprüft werden. [Gebäudegeometrie und Grenzen (Band 2)](band2.de.md#docs-opendata-abruf--gebäudegrundrisse-und-gebäudeteile)

Unter **Modellbau → OpenData-Import** stehen die gerasterten Kernmaße, die Fläche mit Standardbelag in der Basis und der Abrufstatus je Ebene. Ein Abruf ohne Treffer, ein fehlgeschlagener Abruf und ein gelieferter Datensatz mit ungeklärter Vollständigkeit werden getrennt angezeigt. **Offene Belagszuweisungen anzeigen** hebt die Freiflächen mit Standardbelag im ausgewählten Szenario orange hervor. Die Legende nennt ihre Fläche. Du kannst diese Ansicht auch direkt unter **Ansicht → Offene Belagszuweisungen** wählen. Nach einer Zuweisung fällt die betroffene Fläche aus dieser Ansicht heraus. Unter **Herkunft** erscheint sie als **im Szenario festgelegt**. Die Angabe bezeichnet die Zuweisung im Modell. [Quellen und Modellannahmen (Band 2)](band2.de.md#docs-opendata-abruf--anfang)

Öffne **Importierte Objekte**, um OSM- oder ALKIS-Flächen und Baumpunkte im Auswertekern einzublenden. Wähle in einem bearbeitbaren Szenario eine Ebene und dann ein Objekt auf der Karte oder in der Liste. Die Eingaben stehen direkt unter dem ausgewählten Objekt. Wähle für Flächen **Belag** oder **Bodenprofil**. Eine Belagszuweisung wirkt auf Freiflächen. Gebäude, 3D-Vegetation und die bisherige Bodenzuweisung bleiben erhalten. Bei einer Wasserfläche setzt PALM keinen Bodentyp. Eine eigene Zuweisung unter **Bodenprofil** ändert den Unterboden von Landzellen gezielt. KlimaCheck speichert die Geometrie und die Quellenkennung.

Für Ausschnitte im Kölner Suchraum lädt der Import das amtliche Baumkataster als optionale Quelle. Die städtisch betreuten Einzelbäume im Auswertekern erreichst du unter **Importierte Objekte → Baumkataster**. Gelieferte Höhe, Kronendurchmesser und Stammdurchmesser stehen für die Übernahme bereit. Bei einer passenden Gattung ergänzen die KlimaCheck-Bibliothek und die PALM-Gattungstabelle fehlende Maße und LAI. Bei unbekannter Gattung kannst du ein **Kronenmodell** mit Höhe, Kronenansatz, Radius und Dichte erfassen. Du kannst auch eine fachlich passende PALM-Gattung oder ausdrücklich **Default** wählen. Dann gelten deren Modellwerte für die fehlenden Angaben. Bäume ohne Quellpunkt ergänzt du über **Maßnahmen** oder eine eigene georeferenzierte Vorlage. Eine erneute Zuweisung desselben Quellpunkts aktualisiert den Baum im Szenario.

Für einen Baum ohne Katasterpunkt wähle im bearbeitbaren Szenario **Modellbau → PALM-Baum aus DOM kartieren**. Ziehe auf der Karte vom Stamm bis zum Kronenrand. Der Kreis muss vollständig im Auswertekern liegen, die Stammposition außerhalb von Gebäuden. Die Vorschau zeigt die geschätzte Höhe aus Oberflächenhöhe minus Geländehöhe und den gezeichneten Kronendurchmesser. Wähle die Gattung und speichere mit **PALM-Baum übernehmen**. Bei Bedarf schalte das Luftbild als Zeichenvorlage ein. Das Werkzeug erscheint, wenn das Standortpaket aus dem OpenData-Import ein vollständiges DOM1-Raster enthält.

Der automatische Stand heißt **Importbasis**. Lege unter **Szenario** eine bearbeitbare Kopie an und prüfe die automatischen Zuweisungen, offene Beläge, Bodenprofile und Bäume. Die Anzeige nennt die verbleibende Fläche mit Standardbelag. Wähle unter **Modellbau** die Schaltfläche **Als Ist-Zustand bestätigen**, wenn du diesen Modellstand als Bestand akzeptierst. Danach kannst du ihn als Vorlage für Maßnahmen kopieren. Nach Änderungen an seiner Kartierung braucht der neue Stand eine neue Bestätigung. Der ZIP-Export führt Datum und Prüfsumme der jeweils gültigen Bestätigung mit.

<a id="docs-web-de-anleitung--modellbau"></a>

### Modellbau

Das Beispiel führt von einem OpenData-Standort zu einem bestätigten Modell des Bestands. Im Bereich **Modellbau** führen die Karten im Ablaufdiagramm direkt zu den Standortdaten, zur Kartierung, zur Prüfung des Bestands und zum Simulationsassistenten. Beim Öffnen ist **Standortdaten** markiert. Jeder Klick markiert die gewählte Station.

``` ablauf
OpenData-Import | Prüfe Ebenenstatus und automatische Zuweisungen in der Importbasis.
Bearbeitbare Kopie | Übernimm Flächen, Bodenprofile und Bäume aus den Importen oder einem eigenen GeoPackage.
Bestand prüfen | Kontrolliere auf der Karte offene Beläge, Gebäude und Vegetation. Bestätige den geprüften Ist-Zustand.
Simulation planen | Verwende den bestätigten Bestand oder eine davon abgeleitete Maßnahme als Grundlage für das Fallrezept.
```

1.  **Mit der Importbasis beginnen.** Prüfe Gelände, Gebäude und automatisch zugewiesene Beläge. Lege unter **Szenario** eine bearbeitbare Kopie an, zum Beispiel `bestand`.
2.  **Vorlage auf der Karte anzeigen.** Öffne **Importierte Objekte**. Wähle etwa **Baumkataster**, wenn der Grundimport diese Ebene geliefert hat. Mit **GeoPackage laden** kannst du eine eigene Quelle ergänzen. Nach dem Laden zeigt die Ebene ihre Geometrien und füllt vorhandene Modellwerte beim Auswählen vor. Ein Katasterpunkt zeigt jetzt den Stammstandort als Vorlage. Die Baumkrone entsteht bei der Übernahme ins Szenario.
3.  **Einen Baum übernehmen.** Wähle den Punkt und prüfe die angebotenen Maße. Wähle **PALM-Baum übernehmen** bei einer passenden Gattung oder **Baum übernehmen** für das Kronenmodell mit Höhe, Kronenansatz, Radius und Dichte. Wechsle zur Ansicht **Material**, um den Kronenumriss zu prüfen. Unter **Maßnahmen dieses Szenarios** siehst du den gespeicherten Baum. Aus einem Flächenobjekt übernimmst du über **Belag zuweisen** das Oberflächenmaterial oder über **Bodenprofil zuweisen** den Unterboden. Die Ansichten **Herkunft** und **Bodenprofile** zeigen die Zuweisungen auf der Karte. Wähle am Objekt die Zuweisungsart und **Zuweisung aufheben**, um eine falsche Zuordnung zu entfernen. Die Quellgeometrie steht weiter als Vorlage bereit.
4.  **Bestand sichern.** Prüfe unter **Offene Belagszuweisungen** die verbleibenden Standardbeläge. Wähle unter **Modellbau** die Schaltfläche **Als Ist-Zustand bestätigen**. Lade anschließend unter **Szenario** das **Modellpaket mit Ursprungsdaten** herunter. Für eine geplante Maßnahme kannst du den bestätigten Bestand kopieren.
5.  **Simulation planen.** Wähle auf der Karte den Bestand oder die gewünschte Variante. Öffne unter **Modellbau → Simulation planen** den Schritt **Modell** im Simulationsassistenten. Dort siehst du das gewählte Szenario und bei OpenData seinen Bestätigungsstand. Wähle anschließend Wetter und Rechenparameter für das Fallrezept.

<a id="docs-web-de-anleitung--eigene-geodaten-laden"></a>

### Eigene Geodaten laden

Der automatische Abruf beschränkt sich auf ausgewählte, robuste öffentliche Quellen. Weitere kommunale und projektspezifische Bestände kommen als eigene Vorlagen hinzu. So kannst du die Grundkarte gezielt mit örtlich erhobenen Daten verfeinern.

1.  Öffne ein eigenes Projekt mit realer Kartenlage und wähle **Modellbau → Importierte Objekte → GeoPackage laden**. Wähle die georeferenzierte `.gpkg`-Datei. Bei einem ZIP-Download entpacke zuerst die Datei. Unter **Angaben zur Quelle** kannst du Anbieter, Datenstand und Lizenz festhalten.
2.  KlimaCheck projiziert die Ebenen in die Standortkarte und schneidet sie auf den Auswertekern zu. Wähle die Ebene und dann den Baum oder die Fläche aus. Linien dienen als Zeichenvorlage. Bei fehlendem Koordinatenbezug oder fehlender Überdeckung nennt der Import die betroffene Ebene.
3.  Ergänze die Modellwerte am ausgewählten Objekt und bestätige die Zuweisung dort. Für Flächen erkennt KlimaCheck bekannte Systemkatalogwerte in `boden_code` und die Bodentypen 0–6 in `boden_typ`. Eine vorhandene `boden_ref` muss zur Katalogoberfläche passen. Paketmaterialien und unbekannte Codes werden nicht automatisch einer gleich nummerierten Systemoberfläche zugeordnet. Baumebenen können mit `hoehe_m`, `kronenansatz_m`, `kronenradius_m` oder `kronendurchmesser_m` und `dichteklasse` vorbelegt sein. Eine zustande gekommene Zuweisung speichert die Quellenkennung mit der Maßnahme.

Die Feldnamen werden unabhängig von Groß-/Kleinschreibung gelesen. Belag und Bodentyp bleiben getrennte Entscheidungen; `boden_typ` 0 bedeutet die Materialvorgabe. Beim erneuten Upload derselben Dateibytes bleibt die bereits gespeicherte Vorlage samt erstem Herkunftsbeleg erhalten.

Die Differenz aus digitalem Oberflächenmodell und digitalem Geländemodell liefert Objekthöhen über Grund. Prüfe Baumkronen mit Luftbild und Gebäudeumrissen. Bei abweichenden Aufnahmezeitpunkten können sich Bäume verändert haben. Halte die Herkunft der daraus abgeleiteten Höhe in der Vorlage fest.

Unter **Szenario → Modellpaket mit Ursprungsdaten herunterladen** erhältst du ein ZIP mit dem bearbeiteten Modell als NetCDF, der Szenario-JSON, dem Basispaket und den verfügbaren eigenen Ursprungsdaten einschließlich hochgeladener GeoPackages. `PRUEFSUMMEN.sha256` enthält den SHA‑256-Wert jeder Datei im ZIP. Im entpackten Ordner kannst du sie mit `sha256sum --check PRUEFSUMMEN.sha256` prüfen.

<a id="docs-web-de-anleitung--bezugsquellen-für-geodaten"></a>

### Bezugsquellen für Geodaten

| Gebiet                                     | Woher kommen die Daten?                                                                                                                                                                                                                                                                                                                                                                                                                            |
|--------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| **Hessen, Frankfurt am Main**              | Baumstandorte mit Art, Höhe, Kronendurchmesser und Pflanzjahr. Das Datenportal bietet einen CSV-Download. Für die Karte kann der Anbieter einen georeferenzierten Export bereitstellen. [Baumkataster OP](https://offenedaten.frankfurt.de/dcat/dataset/de-he-frankfurtam-baumkataster_op.html)                                                                                                                                                    |
| **Hessen, Marburg**                        | Der Fachdienst Stadtgrün ist Ansprechpartner für einen Baumkatasterauszug zum Projektgebiet. [Fachdienst Stadtgrün](https://verwaltungsportal.hessen.de/behoerde?org_id=L100001_360250916)                                                                                                                                                                                                                                                         |
| **Hessen, Bad Nauheim**                    | Das städtische WebGIS zeigt einzelne Obstbäume auf kommunalen Streuobstwiesen. Die Stadt ist Ansprechpartner für einen Dateiauszug. [Streuobstwiesen in Bad Nauheim](https://www.bad-nauheim.de/streuobstwiesen)                                                                                                                                                                                                                                   |
| **Hessen, Rhein-Main und Nidda**           | Die öffentliche Karte zeigt Streuobstflächen und Obstarten. Der CSV-Export ist berechtigten Nutzenden zugänglich. Nidda führt kommunale Streuobstbestände im Streuobst-Konzept. [Kataster Rhein-Main](https://mapview.region-frankfurt.de/maps/resources/apps/streuobstkataster/info.html) · [Nidda](https://www.nidda.de/leben/infrastruktur/klima-umwelt-wasser/umwelt/streuobstwiesen/streuobst-konzept/)                                       |
| **Hessen, weitere Gemeinden**              | Das HLNUG bietet kartierte Biotope einschließlich erfasster Streuobstbestände als Shapefile an. Oberflächenhöhen gibt es bei der Landesvermessung. [HLBK und Download](https://www.hlnug.de/themen/naturschutz/lebensraeume-und-biotopkartierungen/biotopkartierungen/hessische-lebensraum-und-biotopkartierung-hlbk-ab-2014) · [Oberflächenmodelle](https://hvbg.hessen.de/landesvermessung/geotopographie/3d-daten/digitale-oberflaechenmodelle) |
| **NRW, Köln**                              | Amtlicher WFS mit städtisch betreuten Einzelbäumen. KlimaCheck fragt ihn für Ausschnitte im Kölner Quellgebiet optional ab. [Baumkataster Stadt Köln](https://www.govdata.de/suche/daten/baumkataster-stadt-koln?ids=71a1e8f4-59f9-446e-9c79-d894631e494f)                                                                                                                                                                                         |
| **NRW, Niederrhein und Schwalmtal**        | Gemeinsamer WFS unter anderem für Viersen, Bedburg-Hau, Emmerich, Issum, Moers und Xanten. Schwalmtal führt öffentliche Obstbäume mit Stamm- und Kronendurchmesser gesondert. [Baum-WFS am Niederrhein](https://data.gov.de/suche/daten/baume-stadt-viersen) · [Obstbäume Schwalmtal](https://data.gov.de/suche/daten/obstbaume-schwalmtalbb28f)                                                                                                   |
| **NRW, Dortmund und Münster**              | Dortmund bietet mehrere Downloadformate für städtische Bäume. Münster dokumentiert den Datenzugang im Open-Data-Katalog. [Dortmund](https://open-data.dortmund.de/explore/dataset/baumkataster/export/) · [Münster](https://www.govdata.de/suche/daten/digitales-baumkataster-munster?ids=a563b9ee-8564-471e-8c6e-449706fbc69f&ids=f312c8de-1c08-436a-8ee0-b27d740b9fa6)                                                                           |
| **NRW, Wuppertal, Remscheid und Solingen** | Fernerkundlich abgeleitete Baumkronen und Stammpositionen. Die Metadaten verlinken GeoPackage-Downloads. [Kronenumringe Wuppertal](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-wuppertal) · [Kronenumringe Remscheid und Solingen](https://www.govdata.de/suche/daten/einzelbaum-kronenumringe-aus-luftbildern-2025-remscheid-und-solingen)                                                                   |
| **NRW, landesweit**                        | Die öffentliche Streuobstkarte zeigt Bestände als Flächen. Das normalisierte Oberflächenmodell bietet Objekthöhen als GeoTIFF-Kacheln. [Streuobstkarte](https://streuobst.naturschutzinformationen.nrw.de/streuobst/de/karte) · [nDOM50-Kacheln](https://www.opengeodata.nrw.de/produkte/geobasis/hm/ndom50_tiff/ndom50_tiff/)                                                                                                                     |

Wenn eine Quelle einen Kartendienst oder eine Karte anbietet, bitte den Anbieter um einen GeoPackage-Export mit Koordinatenbezugssystem für das Projektgebiet. Gib bei Baumdaten an, ob Baumhöhe, Kronendurchmesser und Kronenansatz im Export enthalten sein sollen.

Mit dem Werkzeug **Bodenprofil** änderst du den Unterboden von Landflächen bei bestehendem Belag. Gebäude- und Wasserflächen bleiben dabei unverändert. Beim Zeichnen eines neuen Belags kannst du das **PALM-Bodenprofil darunter** im selben Schritt wählen. **Bodenzuweisung beibehalten** erhält dabei einen bereits gesetzten Standardbodentyp. PALM 25.10.1 bietet die Standardtypen grob, mittel, mittelfein, fein, sehr fein und organisch. Ein gewählter Standardtyp bestimmt die hydraulischen Bodeneigenschaften über die gesamte Bodentiefe und ersetzt eine vorherige eigene Bodenprofilzuweisung. **Bodenvorgabe des Belags** setzt die Auswahl auf den Boden des wirksamen Belags zurück. Die Kartenabfrage zeigt den wirksamen Bodentyp. Die Anfangswerte für Temperatur und Feuchte gehören zu den Falleinstellungen.

Das Werkzeug öffnet **Ansicht → Bodenprofile**. Die Ansicht zeigt die PALM-Klassen farbig über der Oberfläche; Gebäude und Wasser haben hier keine Bodenklasse. Ein dunkles Quadrat kennzeichnet einen ausdrücklich gesetzten Standardbodentyp, auch wenn er bereits im Standortpaket steht. Die Farben und Typnummern beschreiben die PALM-Klasse; eigene Materialprofile können zusätzliche Schichtwerte enthalten. Beim Heranzoomen erscheint die Typnummer in der Rasterzelle. Die Kartenabfrage zeigt den Typ auch ohne Vergrößerung.

Wenn eine gespeicherte Umgebungsübersicht vorhanden ist, öffnest du sie mit **Umgebung** oder **−** bei 100 %. Sie zeigt die importierte Umgebung mit dem umrandeten Auswertekern. Bearbeiten kannst du den Kern auf der Kernkarte. **Zum Auswertekern**, **+** und **Ganz** öffnen wieder die Kernkarte. Der Wechsel der Kartenansicht, die Wahl eines Kartierwerkzeugs oder einer Ebene unter **Importierte Objekte** führt ebenfalls zurück zur Kernkarte.

<a id="docs-web-de-anleitung--szenarien"></a>

## 5. Szenarien

- **Anlegen ab Unterricht:** Wähle **Kopie von**, eine eindeutige Kennung (1–24 Zeichen, a–z, 0–9, Unterstrich), Typ und mindestens einen Tag. `ist` beziehungsweise **Importbasis** liefert den Ausgangsstand. Eine Variante speichert die beim Kopieren vorhandenen Maßnahmen und deine weiteren Änderungen; spätere Maßnahmenänderungen der Vorlage werden nicht in die Kopie übernommen.
- <a id="varianten"></a>**Varianten im Projekt einer Projektleitung:** Als Mitglied kannst du mit Bearbeitungsrecht eigene Varianten anlegen und sichtbare Szenarien kopieren. Du siehst das Ist, deine Varianten, die für das Projekt freigegebenen und ausdrücklich zugeordneten. Bearbeiten kannst du eigene und ausdrücklich zur Bearbeitung zugeordnete Varianten. Mit **Für das Projekt freigeben** können andere Mitglieder deine Variante ansehen und kopieren; die Freigabe allein gibt ihnen kein Bearbeitungsrecht. Nimmst du sie zurück, bleiben bereits angelegte Kopien und ausdrückliche Zuordnungen bestehen. Projektleitung und Administration können die Varianten ebenfalls sehen; die Projektleitung kann mit den passenden Profilrechten alle Varianten und Läufe ihres Projekts verwalten. Für das endgültige Löschen eines Laufs braucht sie das Löschrecht und die genaue Fallkennung.
- **Ist und gemeinsame Modellbasis:** Neue Maßnahmen setzen die Werkzeuge in Varianten, nicht direkt in `ist`. Der Materialeditor erlaubt der Administration und einer Projektleitung mit den nötigen Rechten auch die Bearbeitung der Ist-Materialien; für eine Projektleitung mit höchster Stufe Einfach bleibt das gesperrt. Varianten verwenden das gemeinsame Basismodell mit ihren gespeicherten Maßnahmen. Änderungen an dieser gemeinsamen Grundlage können neue Rechnungen mehrerer Varianten betreffen. Bereits gebaute Fälle behalten ihre eingefrorenen Eingaben. Nach einer Änderung der Vergleichsgrundlage brauchst du wieder zueinander passende Ist- und Variantenläufe. Bei erfassten Ist-Änderungen weist die Seite einmal je Sitzung und Projekt auf vorhandene Varianten oder Läufe hin.
- **Rechnen als Mitglied:** Mit Rechenrecht kannst du das Ist und eigene Varianten rechnen. Eine freigegebene oder zur Bearbeitung zugeordnete fremde Variante darfst du dadurch noch nicht selbst rechnen; lege dafür eine eigene Kopie an. Welche Rechenart erlaubt ist, hängt zusätzlich von deinem Profil ab. In Einfach heißt der Knopf **Meine Idee berechnen**, beim Ist **Ist berechnen**. Er speichert die Eingaben und übergibt die Rechnung an die Warteschlange. Die Anzeige nennt danach den Stand: wartet, läuft oder fertig. Für Zugänge mit höchster erlaubter Stufe Einfach ist höchstens eine eigene wartende oder laufende Rechnung zugelassen. Nur die Ansicht auf Einfach umzuschalten führt diese Begrenzung nicht ein. Beim Neuladen zeigt die einfache Ansicht eine eigene wartende oder laufende Rechnung wieder an.
- <a id="hoehen"></a>**Höchste Höhen:** Die Projektleitung legt Höchstwerte für Bäume und Gebäude fest; ohne Einstellung sind es je 30 m. Sie gelten für Zugänge mit höchster Stufe Einfach sowie für Mitglieder mit höchster Stufe Unterricht. Maßgeblich ist die höchste erlaubte Stufe, nicht die gewählte Ansicht. Bei neuen oder geänderten Bäumen gilt der Baumwert auch für die Kronenbreite. Ein bereits über der Grenze liegendes Maß darf behalten, aber nicht weiter erhöht werden. Bei einem zu hohen neuen Wert nennt die Meldung die Grenze. Oberflächenrezepte für Zugänge mit höchster Stufe Einfach oder Unterricht verwenden den größeren der beiden Projektwerte als Gitteranker, soweit kein fester Wert vorgegeben ist. Ist die tatsächliche Szene höher, zählt beim Bau die Szene. Der Anker allein garantiert daher nicht für beliebige vorhandene Szenarien identische Gitter.
- **Neue Idee in Einfach:** Gib unter **Name deiner Idee** zum Beispiel „Bäume am Zaun“ ein. Umlaute und Leerzeichen sind erlaubt. Wähle bei **Start von** das Ist oder eine sichtbare Variante und klicke **Neue Idee**. Typ und Tags musst du hier nicht selbst eingeben.
- **Speichern und zurücknehmen:** Maßnahmen werden automatisch gespeichert. Ungültige Eingaben werden abgewiesen. Mit **Letzte Maßnahme zurücknehmen** entfernst du den letzten Schritt. **Beschreibung** und **Lernziel** haben einen eigenen **Speichern**-Knopf.
- **Export / Import:** Mit Exportrecht lädst du den Szenariostand als JSON herunter. Mit passenden Rechten können Projektleitung und Administration importieren. Wähle ein zum Basismodell passendes Zielprojekt und gib Typ und Tags an. Ohne Namenseingabe verwendet die Oberfläche den letzten Teil des Dateinamens nach dem letzten Unterstrich als Kennung und schreibt ihn klein. Die Kennung muss gültig und noch frei sein. Die Maßnahmen werden vor dem Speichern geprüft.
- **Archiv und Versionen:** **Archivieren** entfernt die Variante aus der aktiven Gruppe; ihre Dateien bleiben erhalten. Unter **Archiv** kannst du sie wiederherstellen. Frühere gespeicherte Fassungen sind dem Ersteller, der Projektleitung und der Administration zugänglich. Wähle eine solche Fassung als Vorlage, um mit einer neuen Kopie weiterzuarbeiten. [Ordnung halten](#docs-web-de-betriebsanleitung--ordnung-halten)

<a id="docs-web-de-anleitung--projektkopie-mit-basismodell-und-allen-szenarien"></a>

### Projektkopie mit Basismodell und allen Szenarien

Eine **Projektkopie** enthält den Ist-Zustand und sämtliche gespeicherten Varianten als eigenständige Kopie. Sie ist für den Austausch zwischen zwei KlimaCheck-Servern gedacht und enthält keine Simulationen oder Rechenergebnisse.

1.  Auf dem Quellserver das gewünschte Projekt wählen und unter **Szenario** auf **Projektkopie herunterladen** klicken. Das benötigt das Exportrecht und die Projektleitung oder die Admin-Anmeldung, wie beim bisherigen Modellpaket.
2.  Auf dem Zielserver **Import** in der kompakten Projektreihe unter der Standort- und Szenarioauswahl öffnen. Die ZIP-Datei auswählen und eine neue, freie Projektkennung angeben. Der Titel kann übernommen oder geändert werden. Zum Einladen werden Import- und Modellierungsrecht benötigt; die Administration kann ebenfalls einladen.
3.  **Projektkopie einladen** anklicken. Die Oberfläche öffnet das neue Projekt mit seinem Ist-Zustand. Die Szenarioauswahl enthält seine Varianten. Sie lassen sich bearbeiten und wieder speichern.

Die Kopie hat ein eigenes Basismodell, auch wenn das Quellprojekt bisher ein Basismodell mit anderen Projekten geteilt hat. Vorhandene Domains werden nicht verglichen oder wiederverwendet. Änderungen an Quelle und Kopie sind unabhängig. Der einladende Zugang leitet das neue private Projekt und erhält die importierten Varianten. Konten und Zugangsrechte des Quellservers werden nicht übertragen.

Das ZIP enthält das Standortpaket, den gespeicherten Ist-Zustand, alle aktuellen Szenariodateien sowie vorhandene eigene Eingaben und Herkunftsangaben. Ursprüngliche Eingaben einer gemeinsam genutzten Basis sind enthalten, wenn der exportierende Zugang auch deren Projekt leitet oder Admin ist. Varianten behalten ihre Maßnahmen, Beschreibung, Lernziele, Typen und Tags, soweit diese vorliegen. Wetterbestände, Rechenrezepte, Warteschlangen, PALM-Jobs und Ergebnisordner gehören nicht zu diesem Austausch. Für eine neue Rechnung auf dem Zielserver dort Wetter und Rechnung wählen.

<a id="docs-web-de-anleitung--maßnahmen-und-vegetation"></a>

## 6. Maßnahmen und Vegetation

Lagen und Maße in Metern. Das Werkzeug **Info** zeigt per Klick Koordinate, Belag (mit PALM-Typ), Gebäudehöhe, Herkunft, Zellvegetation und Bäume in der Nähe samt Herkunft ihrer Werte. Zu jedem Werkzeug erscheinen nur seine Eingabefelder.

Beläge aus dem Materialkatalog, darunter neben Pflaster, Asphalt, Beton, Rasen, Sand, Kies, Wasser auch **Tartan**, **Kunstrasen** und **Tenne** (PALM-Belagstypen 13, 14, 15: „tartan (sports)“, „artifical turf (sports)“, „clay (sports)“ in `land_surface_model_mod.f90`; die zugehörigen Oberflächenparameter sind die von PALM). Der Knopf **i** neben „Material“ erklärt Katalogbeläge mit ihren PALM-Vorgaben und Katalogüberschreibungen (Albedo, Wärmeleitung, Wärmespeicher, LAI), vergleicht Albedo und Wärmeeindringzahl √(λ·ρc) als Balken mit den anderen und zeigt bei Belägen den hinterlegten Schichtaufbau bis 2,93 m auf einer Achse bis 3 m. Für eigene Materialsätze zeigt das Fenster die hinterlegten Modellwerte. Sand hat statt PALMs dunkler Vorgabe für offenen Boden den PALM-Albedotyp „desert, sandy“ (0,43, Katalogfeld `palm_pars`, Festlegung 14.11.2026); die Tabelle steht in der Hilfe unter „Beläge erklärt“. Beläge ändern das Material der Zellen, deren Mittelpunkt in der Fläche liegt; Gebäude bleiben unverändert. Geänderte Zellen erhalten die Herkunft 1 (festgelegt). Beim Übermalen mit dichtem Belag bleiben die Stammzellen vorhandener Bäume am Boden erhalten.

Die Kennwerte erklären Materialunterschiede; Oberflächentemperatur und Verdunstung hängen zusätzlich von Wetter, Wasserangebot, Schichtaufbau und Rechenart ab. Die Bodenfeuchte ist mit 0,25 m³/m³ je Schicht vorbelegt; eigene Rezeptwerte haben Vorrang, wirksame Werte werden auf die Sättigung begrenzt. Bodentemperaturen folgen der gewählten Bodenquelle oder eigenen Vorgaben; die wirksamen Startwerte und ihre Herkunft stehen im Fallbericht.

**Grenzen bei Belägen.** Auf einem Belag lässt PALM nur die Verdunstung von Wasser auf der Fläche zu, keine Verdunstung aus Boden und Pflanzen (PALM `land_surface_model_mod.f90`, Zweig `pavement_surface`). PALM 25.10.1 bildet bei unbewachsenen, teildurchlässigen Belägen den geschichteten Wärmehaushalt und die feuchteabhängige Verdunstung aus dem Unterbau nicht gleichzeitig ab. Ein Wechsel von Belag zu offenem Boden ändert deshalb Verdunstung und Wärmehaushalt zugleich; ordne einen solchen Unterschied nicht allein der Entsiegelung zu.

Unter den Werkzeugen steht eine Zeile **Erklärungen** mit Knöpfen **i** für Belag, Vegetation, Baum, PALM-Baum, Begrünung und Gebäude; dieselben Knöpfe stehen bei den Eingabefeldern des jeweiligen Werkzeugs. Sie öffnen Text und Schemazeichnung (Hilfe: „Größen und Gebäude erklärt“).

Vegetation lässt sich als Zellvegetation, Parameterbaum oder PALM-Baum beschreiben und in einem Standort kombinieren. Das sind Darstellungen der Vegetation, keine Zuordnung zu den Bedienungsstufen Einfach, Unterricht und Forschung. Welche Werkzeuge du verwenden darfst, bestimmt dein Profil. Das Bearbeitungsformat ist von PALM unabhängig. Der gemeinsame Adapter `core/klimacheck_core/vegetation.py` erzeugt die PALM-Felder Blattflächendichte (LAD) und Astflächendichte (BAD); für PALM-Bäume und flächigen Bestand ruft er `palm_baum.py` und palm_csd auf. Zellvegetation und Parameterbäume erzeugen nur LAD, keine Astflächen; BAD bleibt für sie null.

| Darstellung    | Werkzeug         | Eingaben                                             | Übersetzung nach PALM                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
|----------------|------------------|------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Zellvegetation | Vegetation malen | Baumzellen, Hecke oder entfernen; Höhe; Pinselradius | Legacy-Regel: Baum LAD 1,0 m²/m³ von 40 % der Höhe bis zur Höhe, Hecke 2,0 m²/m³ vom Boden bis zur Höhe (Annahmen ohne Messgrundlage). Hat das Paket ein eigenes Hecken-LAD-Raster, bekommen neue und in der Höhe geänderte Hecken ihre LAD nach [Pocock et al. (2010)](#lit_pocock2010), Klasse neue Hecke; unveränderte Zellen behalten ihren Wert. Positive eigene Hecken-LAD wird auf ganze Schichten verteilt, der Blattflächenindex bleibt gleich, die Oberfläche nennt die gerechnete Höhe |
| Parameterbaum  | Baum             | Höhe, Kronenansatz, Kronenradius, Dichteklasse       | Rotationsellipsoid, LAD aus der Dichteklasse des Materialkatalogs (Annahme)                                                                                                                                                                                                                                                                                                                                                                                                                       |
| PALM-Baum      | PALM-Baum        | Gattung; optional Höhe, Kronendurchmesser, LAI       | Baumgenerator von palm_csd ([palm_csd](#lit_palm_csd_25_10))                                                                                                                                                                                                                                                                                                                                                                                                                                      |

Bereits im Paket vorhandener flächiger Bestand kann Höhe und Blattflächenindex vorgeben; der Adapter berechnet daraus mit palm_csd ein LAD-Profil, ebenfalls ohne BAD. Ein Paket mit aufgelöstem Kronenvolumen liefert seine Dichtefelder dagegen direkt; zusätzliche Baumgeneratoren brauchen ein getrenntes Szenario. Siehe [aufgelöste Kronenvolumen](belege/spec/standortpaket.md).

**PALM-Baum.** PALM selbst kennt keine Baumobjekte; es liest LAD und BAD aus dem statischen Treiber. Diese Felder erzeugt der zu PALM gehörende Generator palm_csd aus Einzelbaumdaten: Höhe, Kronendurchmesser, Stammdurchmesser, Kronenform (Ellipsoid, Zylinder, Kegel, umgekehrter Kegel, Paraboloid, umgekehrtes Paraboloid) und LAI ([Heldens et al. 2020](#lit_heldens2020)). Das vertikale LAD-Profil folgt [Lalic und Mihailovic 2004](#lit_lalic2004), normiert auf den LAI; für flächige Vegetation kennt palm_csd zusätzlich das Profil nach [Markkanen et al. 2003](#lit_markkanen2003). Fehlende Werte kommen in dieser Reihenfolge aus: Maßnahme, projekteigene Baumbibliothek (Literaturwerte je Gattung in der Materialdatenbank `core/klimacheck_core/materialdatenbank.json`), Vorgabetabelle von palm_csd (`tree_defaults.csv`; Kronendurchmesser, Höhe und Stammdurchmesser dort aus der Berliner Baumstatistik, LAI, Kronenverhältnis und Profilparameter als „missing“ markiert). Woher jeder Wert stammt, steht im Fallbericht (`palm_baeume`, Feld `herkunft`). Bei den Kronenformen 2 bis 6 rundet KlimaCheck die Höhe auf ganze Schichten, damit die Krone an dieser Höhe endet; der Fallbericht nennt eingegebene und gerechnete Höhe (`hoehe_gerechnet`). Überlappen sich Bäume, gilt je Zelle die größere Dichte. Laub über einem Dach steht im Treiber so, wie PALM es über dem Dach zählt. palm_csd wird zur Laufzeit aus der PALM-Installation geladen und ist nicht Teil des Repositorys (GPLv3).

**Regeln für Bäume beim Speichern.** Ein Baum am Boden braucht eine offene Stammzelle: offenen Boden, Vegetation, Hecke, Wasser oder einen offenen Belag (Kies, Splitt, Schotter, Hackschnitzel, Tenne). Auf dichtem Belag (Asphalt, Beton, Pflaster, Tartan, Kunstrasen) und in Gebäuden wird er abgelehnt; zuerst die Stammzelle öffnen. Beim Open-Data-Import gilt eine Ausnahme: Steht ein Baum auf dem nur angenommenen Standardpflaster, wird genau seine Stammzelle offener Boden; das Ergebnis des Imports nennt die Zahl, das Paket jeden Baum mit Ort. Kartierter oder aus Quelldaten übernommener dichter Belag wird nicht geöffnet. Mit **Auf dem Dach** wird ein Baum zum Dachbaum: nur auf einem intensiven Gründach, höchstens 10 m (Grenze der Gehölzklasse für intensive Dachbegrünung nach [BuGG 2019](#lit_bugg2019_gehoelze)), Höhe ab Dachoberkante. Tragfähigkeit und Windsicherung sind nicht geprüft. Malst du dichten Belag unter vorhandene Bäume, behalten deren Stammzellen ihren Boden; die Meldung nennt die Zahl. Ein Abriss entfernt Dachbäume, ein Dach mit Dachbäumen darf erst extensiv werden oder sein Grün verlieren, wenn die Dachbäume entfernt sind. Ältere Szenarien mit solchen Bäumen laden und rechnen weiter; der Fallbericht nennt sie als Einschränkung. Die Karte zeigt die gerechnete Krone, an Gebäuden beschnitten; die Ablesung nennt neben den eingegebenen Maßen die gerechnete Oberkante und Kronenunterkante. Als Krone zeigt die Karte nur Baumkronen; Hecken, Baumzellen und Bestand bleiben Zellen. Lassen sich die Kronen nicht berechnen, zeigt die Karte die eingegebenen Kreise mit dem Hinweis „Kronen nicht berechnet, gezeigt sind die eingegebenen Kreise.“; den Grund nennt das Serverprotokoll.

Parameterbäume ohne vollständige Angaben zu Höhe, Kronenansatz, Kronenradius oder Dichteklasse (z. B. aus dem Baumkataster ohne Kronenansatz) werden orange gestrichelt gezeigt; diese Angaben werden nicht automatisch ergänzt. Der Fallbau bricht dann ab, außer „unvollständige Bäume weglassen“ ist gesetzt; die weggelassenen Bäume stehen im Fallbericht. Für PALM-Bäume gilt stattdessen die oben beschriebene Ergänzung aus Baumbibliothek und palm_csd-Vorgaben.

<a id="docs-web-de-anleitung--schattendach"></a>

### Schattendach

In einem bearbeitbaren Szenario **Schattendach** wählen, die Dachunterkante in Metern über Grund eingeben und ein Rechteck, Polygon oder einen Kreis zeichnen. Der Boden darunter bleibt erhalten. Bestehende Gebäude werden ausgelassen; ein späterer Neubau ersetzt das Dach in seiner Fläche. Unterkante **0** entfernt das Schattendach in der gezeichneten Fläche. Die Maßnahme wird sofort gespeichert und nach erneutem Laden wieder gezeigt. Die blauen Dachzellen sind eine Kennzeichnung des Modells, keine berechneten Schatten.

Ein vorhandener Paket-Dachaufbau ist auswählbar. Ohne eigenen Aufbau gelten ausdrücklich **PALM-Brückenvorgaben**. Das Dach ist undurchlässig. Die Unterkante wird im Modell nach oben auf das vertikale Raster abgebildet; der numerische Dachkörper ist eine Rasterlage dick. Das ist keine reale Materialdicke. Das Bauprotokoll nennt Eingabe und gerechnete Unter-/Oberkante. Durchlässige Sonnensegel und eine elektrische PV-Bilanz sind nicht enthalten. [Abbildung und Grenzen](belege/docs/palm/schattendach.md).

<a id="docs-web-de-anleitung--gebäude-neubau-abriss-gebäude-ändern"></a>

### Gebäude: Neubau, Abriss, Gebäude ändern

Unter **Modellbau → Materialien, Profile und Gebäude** lassen sich die verfügbaren Definitionen durchsuchen und ihre Werte mit Herkunft prüfen. Admins und Nutzer mit der Freigabe **Eigene Materialien und Profile bearbeiten** können Materialien sowie Boden-, Wand-, Dach- und Oberflächenprofile anpassen oder als neues Material kopieren. Das Speichern ändert noch kein Modell. Die Freigabe wird unter **Administration → Profile → Rechte** vergeben. Die Rolle im Projekt gilt zusätzlich; Gastzugänge bleiben schreibgeschützt.

Unter **Bestand** stehen **Aktuelle Materialien**, die unveränderten **Systemvorlagen** und **Eigene Materialien und Anpassungen**. Eine eigene Anpassung hat Vorrang vor ihrer Systemvorlage. Name und **Grundlage: …** zeigen, worauf sie beruht. **Deine Änderungen gegenüber der Vorlage** ist ein Vergleich der Werte, keine Fehlermeldung. Materialnamen dürfen gleich sein; technisch werden Einträge über ihre stabile ID unterschieden. **Eigene Anpassung erstellen / bearbeiten** öffnet eine bearbeitbare Fassung. **Als neues Material kopieren** erzeugt dagegen einen unabhängigen Eintrag. Die originale Datenbank bleibt auch für Admins im Editor schreibgeschützt. Fachliche Korrekturen der Systemvorlagen erfolgen gesondert durch die Adminpflege mit Begründung und Quellenbeleg; eine Nutzermeldung verändert die Vorlage nicht automatisch.

Für eigene Änderungen gelten das Materialrecht und die Projektfreigaben. Die Administration und eine entsprechend berechtigte Projektleitung dürfen die Bibliothek auch im Ist bearbeiten; für die Projektleitung gilt diese Ausnahme nicht bei höchster Stufe Einfach. Eine Modellzuweisung braucht weiterhin ein bearbeitbares Szenario. Die Nutzerfassungen liegen in der gemeinsamen Materialbibliothek der Installation. Im Editor den Eintrag wählen, Eigenschaften und Schichten bearbeiten, jede eigene Angabe mit ihrer Grundlage versehen und **Änderungen und PALM-Werte prüfen** wählen. Die Vorschau zeigt die Änderungen und die PALM-Übergabe; bei Gebäudealbedos auch den tatsächlich verwendeten Albedotyp. Fehlende Angaben bleiben sichtbar. Mit einer Begründung **Nutzerfassung speichern** wählen. Dabei wird nur die aktuelle Arbeitsfassung ersetzt, keine Hashrevision je Bearbeitung angelegt. Der Materialhash gehört zum eingefrorenen Simulationsfall. **Auf Systemvorlage zurücksetzen** nimmt die Anpassung zurück; bereits zugewiesene Materialstände behalten ihre Werte.

**Diese Fassung zuweisen** führt zur Flächenzeichnung oder Gebäudeauswahl. Ein Bodenprofil erhält den bestehenden Belag. Wand und Dach werden getrennt einer ausdrücklich ausgewählten zusammenhängenden Gebäudegruppe zugewiesen. Unter **Gebäude bearbeiten** lassen sich Höhe und Typ ändern; **Grundfläche zeichnen / erweitern** und **Gebäudefläche entfernen** öffnen die vorhandenen Zeichenwerkzeuge. Eine inzwischen geänderte Gebäudegruppe muss erneut ausgewählt werden. Rückgängig nimmt die letzte Szenariomaßnahme zurück.

Spätere Bibliotheksänderungen aktualisieren keine vorhandenen Zuordnungen. Bereits zugewiesene Materialstände, alte Hashrevisionen und gebaute Fälle behalten ihre Werte. Eine eingeschränkte Materialauswahl des Unterrichtszugangs gilt weiterhin für System- und Modelloberflächen. Eigene Oberflächen stehen außerdem unter **Maßnahmen → Belag** in der Gruppe **Eigene Materialien**, je Material einmal mit dem zuletzt gespeicherten Stand; dafür braucht der Zugang das Recht, eigene Materialien zu bearbeiten, oder eine uneingeschränkte Materialauswahl. Noch nicht verwendbare eigene Materialien erscheinen dort ausgegraut mit Grund; fehlt dem Zugang eine Voraussetzung, steht sie unter der Auswahl.

Ein neuer Belag braucht: Name, Bereich **Oberfläche**, Oberflächenart und den passenden PALM-Typ (bei Pflaster den PALM-Belagtyp). Pflaster und Vegetation benötigen außerdem den PALM-Bodentyp sowie ein zugeordnetes Bodenprofil oder einen eigenen Schichtaufbau. Der Bodentyp ist mit 2 vorbelegt (Annahme des Katalogs für den Boden unter Belägen) und lässt sich ändern. Für Wasser sind Bodentyp und Bodenaufbau nicht erforderlich. Bodenprofile, die sich nicht eignen, sind in der Auswahl ausgegraut und nennen den Grund. Nach dem Speichern meldet der Editor „Im Modell verwendbar: ja“ oder „nein, es fehlt: …“; davor steht, ob sich das auf den gespeicherten Stand oder auf die aktuellen Eingaben bezieht. Über dem Formular steht „Gespeichert“ oder „Nicht gespeichert“. Fehlende Angaben sind rot am Feld markiert, mit der Meldung darunter. Ist ein Knopf gesperrt, steht der Grund daneben, etwa wenn dem Zugang das Recht für eigene Materialien fehlt.

- **Neubau:** Form wählen, dann ein Rechteck ziehen oder den Grundriss als **Polygon** klicken (Ecken nacheinander, Doppelklick schließt, Esc verwirft). Dazu Höhe in m, Gebäudetyp und, wenn das Standortpaket eigene Materialsätze hat (z. B. Steinmühle, Liebig), Wand- und Dachmaterial. Alle Zellen, deren Mittelpunkt in der Fläche liegt, werden Gebäude; Zellvegetation und Bäume am Boden mit Stammzelle in der Fläche entfallen. Auf schon bebauten Zellen bleiben Begrünung und vorhandene Dachbäume erhalten; Dachbäume folgen der neuen Dachhöhe. Die Maßnahmenliste nennt die Zahl entfernter Bäume.
- **Abriss:** Fläche ziehen oder klicken; Gebäudezellen darin werden Boden mit dem gewählten Belag.
- **Gebäude ändern:** Höhe, Gebäudetyp oder Material eintragen und auf ein Gebäude klicken; geändert wird die ganze Gebäudegruppe mit gemeinsamen Zellkanten, auch bei unterschiedlichen Höhen oder Materialien. Eine Berührung nur an einer Zellecke verbindet zwei Gruppen nicht. KlimaCheck verwendet diese Gruppen auch für die Gebäude-IDs im PALM-Treiber. Leere Felder bleiben.
- **Gebäudetyp** ist der Gebäudetyp von PALM, `building_type` 1–6 (Wohn- oder Bürogebäude nach Baujahr, `urban_surface_mod.f90`); er legt Wandaufbau, Fensteranteil, Albedo und Innenraumwerte fest, soweit eigene Materialsätze diese Eigenschaften nicht ersetzen. Vorgabe des Katalogs ist 5 (Büro 1951–2000). Prüfe Typ und Aufbau für das konkrete Gebäude.
- Ein Neubau oder Aufstocken kann die höchste Oberkante und damit das Gitter neuer Fälle erhöhen. Ob sich das Gitter ändert, hängt auch vom Gitteranker und festen Rechenvorgaben ab (siehe [Höchstwerte und Gitteranker](#docs-web-de-anleitung--szenarien)). Gebaute Fälle behalten ihr Gitter. Die Laufliste markiert ein abweichendes h_max mit „≠h_max“.
- **Belag** und **Bodenprofil** bieten unter **Form** Rechteck, Polygon und Kreis. Info zeigt bei Gebäuden Höhe, Typ und Material. Der Knopf **i** neben dem Gebäudetyp erklärt, was Höhe, Typ und Material bewirken.

<a id="docs-web-de-anleitung--fassaden--und-dachbegrünung"></a>

### Fassaden- und Dachbegrünung

**Fassade begrünen** und **Dach begrünen**: über Gebäude ziehen (Rechteck), Anteil in Prozent, bei der Fassade die Geschosse (alle, Erdgeschoss, Obergeschosse), beim Dach die Art (extensiv: flach, LAI 2; intensiv: Dachgarten, LAI 4; Werte aus PALM). 0 % entfernt die Begrünung. Die Karte zeigt Gründächer grün gefüllt und begrünte Fassaden mit grünem Rand; die Info nennt die Anteile. Übersetzung nach PALM: `building_fraction` je Gebäudesäule, Wand + Fenster + Grün = 1, Fenster aus dem eigenen Gebäudesatz oder dem Gebäudetyp, Fassadengrün höchstens 1 − Fensteranteil ([Begrünung (Band 2)](band2.de.md#docs-palm-begruenung--anfang)). In PALM gilt die Fassadenbegrünung für alle Wände der Säule. Ein höherer Grünanteil führt beim Fallbau zu einer Fehlermeldung. Auch Dachgrün darf nur die Fläche außerhalb der Dachfenster belegen. Für Fassadengrün gilt die Begrünungsart derselben Gebäudesäule: ohne extensive Dachzuordnung die intensive Vorgabe (LAI 4), mit extensiver Dachzuordnung LAI 2. PALM nimmt die Bodenwerte der Begrünung nur von der ersten Gebäudefläche je Rechenprozess. Gibt es nur extensive Dächer und kein Fassadengrün, setzt KlimaCheck deshalb alle Gebäude auf extensiv. Kommen extensive Dächer zusammen mit intensiven Dächern oder Fassadengrün vor, weisen Fallbau und Laufbericht darauf hin.

Fenster prüft KlimaCheck vor dem Rechnen: PALM braucht einen Durchlass über 0, und Albedo plus Durchlass dürfen höchstens 1 ergeben. Ohne eigenen Durchlass gilt der Wert des Gebäudetyps (0,57 bis 0,70). Ohne Fensterprofil erbt das Fenster die Albedo der Wand. Der Materialeditor prüft beim Speichern einen angegebenen Durchlass, der Fallbau jeden Satz mit den Gebäudetypen des Modells. Ausweg bei einer Meldung: Fensterprofil ändern oder PALM-Fenster wählen.

<a id="docs-web-de-anleitung--schulhof-am-luftbild-kartieren"></a>

### Schulhof am Luftbild kartieren

1.  Klicke unter **Untersuchungsgebiet** auf **Leer** (leeres Projekt). Gib eine Projektkennung, einen Titel, bei Bedarf ein Kürzel und den Schulhofmittelpunkt in WGS84-Dezimalgrad ein. Der Knopf erscheint für entsprechend berechtigte Zugänge. Der Breitengrad steht im ersten Koordinatenfeld, der Längengrad im zweiten. Komma und Punkt sind als Dezimalzeichen möglich.
2.  Gib die volle Breite von West nach Ost und die volle Länge von Süd nach Nord in Metern ein. Die Standardausdehnung ist 100 × 100 m. Jede Seite kann in ganzen Metern 10 bis 500 m lang sein. KlimaCheck legt das 1-m-Raster symmetrisch um den Mittelpunkt.
3.  Klicke auf **Projekt anlegen**. KlimaCheck öffnet das Szenario **kartierung** und fordert das amtliche Luftbild im Hintergrund an. Die vorhandenen Dienste sind für Hessen und NRW eingerichtet; fehlt die Abdeckung oder ist ein Dienst nicht erreichbar, steht ein Hinweis an der Karte. **Luftbild** schaltet die Vorlage um. Mit **Deckkraft** siehst du Raster und Bild gleichzeitig.
4.  Öffne **Maßnahmen**. Zeichne einen Gebäudegrundriss mit **Neubau**, befestigte Flächen mit **Belag** und erkennbare Bäume mit **Baum** oder **PALM-Baum**. Die Werkzeuge richten sich nach dem Profil. Dokumentiere die Herkunft oder Schätzung von Gebäudehöhen und Baummaßen.
5.  Öffne unter **Modellbau** den **Lernpfad Schulhof**. Prüfe das Gebiet, die Bildquelle und die eingezeichneten Objekte. Unter **Lernnotiz herunterladen** sicherst du deine Beobachtungen. Die Kartierung kannst du zusätzlich unter **Szenario → Export** als JSON sichern.

Das Ausgangsraster verwendet ebenes Gelände und kurzen Rasen über mittlerem Boden als Modellvorgaben. Flächen mit dieser Vorgabe sind als Fallback gekennzeichnet. Die Luftbildquelle erscheint unter der Karte. Die Digitalisierungen werden im Szenario gespeichert. Ein Projekt aus einem persönlichen Zugang gehört diesem Zugang und beginnt mit **Freigabe → keine**.

<a id="docs-web-de-anleitung--plan-als-vorlage"></a>

### Plan als Vorlage

Ein georeferenzierter Plan (Pflanz-, Pflaster- oder Bebauungsplan) lässt sich unter die Bearbeitungskarte legen und abzeichnen. Er ist **nur Zeichenvorlage**: In die Simulation gehen allein die Maßnahmen ein, die man mit den Werkzeugen setzt und die in der Szenario-JSON stehen.

Für eine schnelle Kontrolle oder zum Nachdigitalisieren schalte oberhalb der Karte **Luftbild** ein und stelle die **Deckkraft** ein. Beim Anlegen eines leeren Projekts wird es automatisch eingeschaltet. KlimaCheck fordert den Ausschnitt des Modellgitters im Hintergrund über die amtlichen Farbluftbilddienste für [Hessen](belege/site/gemeinsam/laender/he.json) und [Nordrhein-Westfalen](belege/site/gemeinsam/laender/nrw.json) ab. Der Bildstand hängt vom Dienst und vom Ort ab. Die Quelle steht unter der Karte. Ein weiterer Klick blendet das Bild aus. Beim Abruf erhält der jeweilige Dienst die Koordinaten des Ausschnitts. Browser und Server halten erfolgreich geladene Ausschnitte bis zu einem Tag im Arbeitsspeicher und können sie wiederverwenden. Damit wird kein Luftbild mit Herkunft im Projekt archiviert.

Beim synthetischen Legacy-Hof und beim fiktiven Beispielschulhof zeigt die Karte den Hinweis **Fiktiver Kartenbezug** und deaktiviert **Luftbild**. Die Lage dient als Bezug für das Modell. Ein passender Modelllageplan lässt sich über **Overlay wählen** als GeoTIFF hochladen und anzeigen.

1.  **Georeferenzieren in QGIS** (Layer › Georeferenzierer): Plan oder Foto laden, Passpunkte an eindeutige Stellen setzen (Gebäudeecken, Flurstücksgrenzen aus ALKIS, Bordsteinecken), Ziel-KBS des Standorts wählen (meist EPSG:25832), bei schräg fotografierten oder gefalteten Plänen Thin Plate Spline, Ausgabe GeoTIFF. Ein georeferenziertes PDF (GeoPDF) öffnet QGIS ohne Passpunkte; Exportieren › Speichern unter › GeoTIFF.
2.  **Hochladen:** in „Untersuchungsgebiet“ **Overlay wählen** öffnen, **Plan hochladen** anklicken und das GeoTIFF wählen. Der Server prüft Koordinatensystem und Lage anhand einer Stichprobe von Modellzellmittelpunkten: Mindestens einer muss im Rechteck des Plans liegen. Die Überdeckungsangabe beschreibt diese Stichprobe. Er legt den Plan mit Herkunft ab: `projekte/<p>/eingaben/planung/<name>.tif`, dazu `<name>.herkunft.json` (Originalname, Zeit, Prüfsumme, KBS, Überdeckung) und eine Zeile in `PRUEFSUMMEN.sha256`. Planverfasser und Planstand bitte in `HERKUNFT.md` desselben Ordners nachtragen. Herkunft und Prüfsummen gehören ins Daten-git; das GeoTIFF bleibt als Rasterdatei außerhalb von Git im Datenordner. Abgelegte Pläne werden nie überschrieben: Eine geänderte Datei unter belegtem Namen wird `<name>_2`, `_3` …, eine schon vorhandene (gleiche Prüfsumme) wird nicht noch einmal abgelegt.
3.  **Anzeigen:** unter **Overlay wählen** einen **Gespeicherten Plan** auswählen und die **Deckkraft** einstellen. Mit **Keiner** blendest du den Plan aus. Der Server rechnet den Plan auf das (gedrehte) Modellgitter um, andere KBS werden umprojiziert. Bäume, PALM-Bäume und das gerade gezeichnete Polygon liegen darüber. Die Vorlage erscheint auf der Bearbeitungskarte; die Ergebniskarten zeigen die Laufdaten.
4.  **Abzeichnen** mit den vorhandenen Werkzeugen: PALM-Baum je Gattung per Klick, Belag als Polygon, Vegetation malen. Die Prüfung der Maßnahmen unterscheidet Bäume am Boden und Dachbäume auf intensivem Gründach.

Die Standortpläne hängen am Basismodell und sind in Projektkopien sichtbar. Für den Upload brauchst du die Projektleitung im gewählten Projekt und Planrechte oder einen Adminzugang. Auch ein Upload aus einer Projektkopie ergänzt die gemeinsame Planablage des Basisstandorts. Synthetische Modellstandorte ohne eigenen Standortordner nutzen eine gemeinsame Ablage unter `KC_DATEN/gemeinsam/standortplaene/`. Passpunkte setzt du in QGIS.

<a id="docs-web-de-anleitung--schatten-und-sonnenstunden"></a>

### Schatten und Sonnenstunden

Die Grundlage für Schatten und Sonnenstunden ist die direkte Strahlung aus dem PALM-Lauf (Festlegung 05.12.2026, [DECISIONS](belege/DECISIONS.md)). Die Ergebnisse stehen nach dem Lauf unter **Ergebnisse** als **Direkte Sonnenstrahlung (W/m²)**, **Direkte Sonne (%)** und **Sonnenstunden (h)**, soweit das Profil sie freigibt. KlimaCheck leitet den Sonnenanteil und die Sonnenstunden aus den PALM-Werten ab. Der Prozentwert bezieht sich auf das Strahlungsmaximum des Modellgebiets zur jeweiligen Ausgabezeit; die Sonnenstunden zählen die Zeitintervalle nach dem dokumentierten Strahlungskriterium. Ihre Karte zeigt die Summe über das letzte verfügbare Zeitfenster von höchstens 24 Stunden, der Tagesgang die fortlaufende Summe. Herkunft und Grenzen stehen in der [Tabelle der Ergebnisgrößen](#docs-web-de-anleitung--laden-und-vergleichen). Dafür braucht der Fall die Ausgabe `rtm_rad_inswdir_up`. Wähle einen Lauf, der diese Ausgabe enthält; das eingeblendete Luftbild oder ein Plan erzeugt keine Strahlungs- oder Schattendaten.

<a id="docs-web-de-anleitung--wetter-meteo-profil"></a>

## 7. Wetter (Meteo-Profil)

Für den Idealtag werden Lufttemperatur und relative Feuchte zwischen Minimum und Maximum zu den eingestellten Uhrzeiten linear interpoliert, über Mitternacht fortlaufend. Der Wind ist fest (Umsetzung und Profilaufbau: [Methode, Abschnitt 4 (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--antrieb)). Über einem Standardmorgenprofil wächst eine Mischungsschicht, deren Höhe nach der Paketmethode bestimmt wird ([Holzworth 1964](#lit_holzworth1964)); der Wind folgt einem logarithmischen Profil durch 10 m mit der Rauigkeit z0.

| Feld         | `heisser_tag` | Bedeutung                                                                                                                                                                                                          |
|--------------|---------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Tmin, um h   | 21 °C, 5 Uhr  | Tagesminimum der Lufttemperatur, Ortszeit                                                                                                                                                                          |
| Tmax, um h   | 35 °C, 16 Uhr | Tagesmaximum                                                                                                                                                                                                       |
| rH min, um h | 43 %, 16 Uhr  | Minimum der relativen Feuchte                                                                                                                                                                                      |
| rH max, um h | 75 %, 4 Uhr   | Maximum                                                                                                                                                                                                            |
| Wind 10 m    | 2 m/s         | Windgeschwindigkeit in 10 m; 0 = windstill. Prüfe für LES die Eignung des Antriebs und die Randbedingungen.                                                                                                        |
| aus °        | 180           | Herkunftsrichtung (180 = Süd, 90 = Ost; Festlegung 11.11.2026)                                                                                                                                                     |
| z0           | 0,1 m         | Rauigkeitslänge für das Windprofil                                                                                                                                                                                 |
| Wasser °C    | leer          | Wert für Wasserflächen. Der Fallbau prüft Falleingabe, Wassersensor der Reihe, Wetterprofil und Standortwert. Ohne diese Angaben gilt eine dokumentierte Jahreszeitenannahme. Prüfe den Vorschlag im Fallformular. |

Der mitgelieferte Idealtag `heisser_tag` bleibt als Auswahl verfügbar. Ändere Wetterfelder, soweit das Profil sie freigibt, und halte sie im Fallrezept fest. Gemeinsame Wetterprofile verwaltet die Administration.

**Hinweis zum Antrieb.** Die Tabelle beschreibt den Idealtag. Messreihen und aufbereitete Testreferenzjahre stehen separat unter **Wetter**. Ihre Verfügbarkeit hängt von den für das Projekt hinterlegten Reihen ab.

**Zeitreihen.** Unter **Simulation planen → Wetter** stehen Idealtage und aufbereitete Zeitreihen gemeinsam in der Liste **Wetter auswählen**. Zu den Reihen gehören Messreihen, importierte CSV-Dateien und Testreferenzjahre. Die Herkunftsangaben unter der Auswahl zeigen verfügbare Stationen, Zeitraum und Strahlungsquelle. Prüfe, ob die Reihe zur Fragestellung und zum Standort passt. Eine eigene Messreihe braucht einen Standort und die Lage der Station, bevor ein Fall sie verwendet. Ohne diese Angaben trägt sie den Hinweis „Standort und Stationslage fehlen“. Wählst du eine solche Reihe unter **Wetter**, erscheint **Standort und Stationslage zuordnen**. Der Knopf erscheint nur mit dem Recht „Wetterparameter bearbeiten und Profile speichern“, etwa in den Profilen Wissenschaft und Forschung. Im Dialog trägst du den Standort (Projektname), die Lage der Station als Breite/Länge (WGS84) oder als Rechts-/Hochwert mit EPSG-Code, die Messhöhen je Größe in Metern über Grund und die Herkunft dieser Angaben ein. Der Server prüft die Angaben und schreibt sie in das Protokoll und die `HERKUNFT.md` der Reihe; danach kannst du den Fall mit dieser Reihe speichern. Vorher führt der Speicherversuch zurück zum Schritt Wetter. Die Herkunftsangaben zeigen anschließend auch die gespeicherten Stationskoordinaten. Liegt die Station in einer anderen 1-km-Zelle als das Modellgebiet, kennzeichnet der Fall die eigene Messreihe als „standortfremd“. Eine solche eigene Messreihe bleibt als Wetterantrieb verwendbar, wenn sie für die Fragestellung geeignet ist. Die Kennzeichnung beschreibt den Vergleich der Rasterzellen; dieselbe 1-km-Zelle belegt keine Messung direkt am Untersuchungsort. Zur Validierung örtlicher Modellergebnisse brauchst du räumlich, zeitlich und hinsichtlich Messgröße und Messhöhe passende Vergleichsmessungen am Untersuchungsort. Die Eignung einer Station in der Umgebung als Antrieb ist davon getrennt zu beurteilen; ihre Entfernung allein ist kein Nachweis für eine Validierung am Modellstandort. Reihen aus TRY und HOSTRADA gelten nur für die 1-km-Zelle des Standorts: Aus der eigenen Zelle werden sie nicht gekennzeichnet, eine Reihe aus einer anderen Zelle lehnt der Fallbau mit einer Meldung ab. Ebenso bricht der Fallbau ab, wenn eine TRY- oder HOSTRADA-Reihe keine 1-km-Zelle nennt oder die Zelle des Modellgebiets aus dem Standortpaket nicht bestimmbar ist, und wenn die gespeicherte Stationslage einer eigenen Messreihe nicht in ihrer gespeicherten Zelle liegt; dann Standort und Stationslage neu zuordnen. Zuordnen kannst du nur Reihen aus Projekten, die du bearbeiten darfst; gemeinsame Reihen ordnet die Verwaltung zu. Fehlt die Messhöhe des Winds, rechnet der Fall mit 10 m und vermerkt diese Annahme. Bei HOSTRADA ist die Strahlung abgeleitet ([Antriebswege, 8 (Band 2)](band2.de.md#docs-palm-antrieb-wege--hostrada-aus-dem-lokalen-spiegel)).

Bei einer Zeitreihe entfallen die Min-/Max-Felder des Idealtags. Das Datum muss als nutzbarer Tag in der Reihe vorliegen. **Tagesgang** zeigt Temperatur, relative Feuchte und vorhandene Globalstrahlung der gespeicherten Reihe. Die Tagesvorschau und der Kalender verwenden deren Modellzeit, MEZ (UTC+1), auch im Sommer. Die Ortszeit des Falls wird davon getrennt bestimmt. Der Windhinweis der Vorschau beschreibt die Reihe; ein Mindestwind des Falls ist darin nicht eingerechnet. Der Fall friert die verwendete Reihe ein. Die Rechenart entscheidet mit darüber, wie ihre Strahlung verwendet wird. Insbesondere verwendet PALM im Oberflächenvorlauf die wolkenlose Strahlungsrechnung, auch wenn die Reihe Strahlungsmessungen enthält. Neue Reihen werden mit Herkunft und Lizenz über die dafür vorgesehenen Werkzeuge aufbereitet. [Antriebswege (Band 2)](band2.de.md#docs-palm-antrieb-wege--anfang)

**Reihe hochladen.** Mit dem Recht „Wetterparameter bearbeiten und Profile speichern“ erscheint neben **Kalender** der Knopf **Reihe hochladen**. Eine eigene Stunden-CSV lädst du in ein Projekt, das du leitest; die Vorlage im Dialog zeigt die Spalten (`zeit_utc` in UTC, `t_c`, `rh`, `wind`, optional `richtung`, `p_hpa`, Strahlung, `wasser_c`). Pflicht sind Name, Anbieter oder Betreiber, Station oder Gerät, Ort, Lage der Station, Abrufdatum, Lizenz und die Bearbeitung von der Rohdatei zur CSV; Messhöhen sind optional. Pflicht ist auch der **Zeitbezug** der Werte, ohne Vorauswahl: „Mittel um die volle Stunde oder Augenblickswert“, „Mittel der Stunde davor“ oder „Mittel der Stunde danach“. Bei den beiden Mitteln rechnet KlimaCheck auf die volle Stunde um (Mittel zweier Zeilen, die Richtung als Vektormittel); die Randstunde ohne Partner entfällt, die hochgeladene Datei bleibt unverändert.

<figure>
<img src="grafiken/76dd7cfd8f8f0b54e812.svg" alt="Zeitbezug der Messwerte: Mittel um die volle Stunde, Mittel der Stunde davor, Mittel der Stunde danach" />
<figcaption aria-hidden="true">Zeitbezug der Messwerte: Mittel um die volle Stunde, Mittel der Stunde davor, Mittel der Stunde danach</figcaption>
</figure>

Die CSV darf aus deutschem Excel kommen: Semikolon als Trennzeichen mit Dezimalkomma oder -punkt, die Zeit auch als `TT.MM.JJJJ HH:MM` (in UTC), Kodierung Windows-1252; Tausendertrennzeichen nicht. Groß- und Kleinschreibung der Spaltennamen ist egal, doppelte Spalten werden abgelehnt. Spalten, die KlimaCheck nicht kennt, nennt der Dialog schon vor dem Hochladen; die Reihe entsteht erst, wenn du „Diese Spalten nicht verwenden“ bestätigst, und die Herkunft nennt sie. Fehlt `p_hpa` oder enthält die Spalte keinen einzigen Druckwert, nimmt KlimaCheck 1000 hPa an; Lücken im Druck werden zwischen den Messwerten linear gefüllt, am Rand mit dem nächsten Messwert. Eine fehlende Druckspalte nennt der Dialog schon vor dem Hochladen. Danach nennt er angenommene oder ergänzte Werte; die Herkunft nennt Anzahl und längste Lücke, die Fallangaben und der Einzelbericht die betroffenen Stunden.

**Windrichtung beim Upload.** KlimaCheck ergänzt keine frei gewählte Richtung. Hat die CSV Stunden mit Wind und Richtung, trägst du keine feste Richtung ein. Hat sie Wind, aber in keiner dieser Stunden eine Richtung, ist die feste Richtung Pflicht. Ist es durchgehend windstill, brauchst du keine Richtung. Richtungswerte bei Wind 0 zählen nicht.

Der Server prüft jede Zeile (volle Stunden aufsteigend ohne Lücke, keine doppelte Stunde, Temperatur, Feuchte und Wind ausgefüllt; Strahlung mit `sw_global`, `sw_dif` und `lw` in jeder Stunde oder in keiner; Wertebereiche: Wind 0 bis 75 m/s, Wassertemperatur −2 bis 40 °C, langwellige Strahlung 40 bis 700 W/m², Global- und Diffusstrahlung höchstens so viel, wie bei diesem Sonnenstand physikalisch möglich ist) und nennt bei einem Fehler die Zeile; dann wird nichts gespeichert. Global- und Diffusstrahlung dürfen bis −4 W/m² betragen, wie es Messgeräte nachts liefern; gerechnet wird dann mit 0. Liegt die diffuse Strahlung über der globalen, nimmt der Server die Reihe trotzdem an und rechnet mit begrenzten Werten; die Messwerte bleiben erhalten. Gemessene Strahlung geht nur bei LES an PALM; Oberfläche und RANS rechnen mit Klarhimmel-Strahlung (clear-sky). Nach dem Hochladen erscheint bei deutlichen Abweichungen ein Hinweis mit Anzahl, größter Differenz und Uhrzeiten (UTC), der bleibt, bis du ihn schließt; kleine Abweichungen nennt eine kurze Zeile. Höchstens 10 MB. Die Reihe entsteht als Gesamtreihe im Projekt und ist danach gewählt; den Tag wählst du im Kalender. Gibt es den Namen im Projekt schon, wird nichts überschrieben. Testreferenzjahre lädt die Verwaltung hoch.

**Kalender.** „Kalender“ zeigt die vorhandenen Tage der Reihe nach Monaten, auch bei kürzeren Reihen. Eine Gesamtreihe kann etwa ein ganzes Testreferenzjahr sein (`reihe_bauen.py … --ganz`). Farbe nach Herkunft: TRY olivgelb, Messung grün; grau = für einen Fall nicht nutzbar, fett rot = Tmax ab 30 °C. Ein Klick wählt den Tag. Aus einer Gesamtreihe kopiert der Fall nur die benötigten Stunden: den Vorlauf vor dem Tag, den Tag selbst und den Folgetag bis 1 Uhr Modellzeit (MEZ). Ein längerer eingestellter Vorlauf braucht entsprechend mehr Daten vor dem Tag; eine bereits vorbereitete Tagesreihe wird als Ganzes übernommen. [Antrieb, 4.10 (Band 2)](band2.de.md#docs-palm-antrieb-wege--gesamtreihe-und-kalender)

<figure>
<img src="grafiken/ee1192d2d85865fd536c.svg" alt="Vom Wetterjahr zum Falltag: Gesamtreihe, Kalender mit Merker, Fall" />
<figcaption aria-hidden="true">Vom Wetterjahr zum Falltag: Gesamtreihe, Kalender mit Merker, Fall</figcaption>
</figure>

Die Windrichtung hängt von der Rechenart ab. Die **LES** rechnet mit der Richtung jeder Stunde aus der Reihe. Fehlt sie in einer Stunde mit Wind, interpoliert der Fall zeitlich zwischen den nächsten vorhandenen Richtungen über den kürzeren Kreisbogen; am Rand gilt die nächste vorhandene Richtung. Der Fall vermerkt die ergänzten Stunden. **Oberfläche** und **RANS** rechnen mit einer Richtung für den ganzen Lauf: dem Mittel über 6 bis 20 Uhr Ortszeit des Tags, gewichtet mit der gemessenen Windgeschwindigkeit. Fehlt ein bestimmbares Tagesmittel, versucht der Fall das Mittel der zeitlich ergänzten Richtungen im Tagesfenster, danach in der gesamten Reihenkopie, jeweils mit Vermerk. Heben sich die Windvektoren auch dort auf, heißt das „Winde heben sich auf“, nicht „Windstille“. Im Oberflächenmodus wirkt dann nur die Windstärke ohne geografische Richtung; LES verwendet die Stundenrichtungen, RANS braucht eine bestimmbare feste Richtung. Gibt die Reihe eine feste Richtung vor, gilt sie in allen Rechenarten. Hat die ganze Reihe keine Richtung und weht nach dem Mindestwind Wind, fragt die Oberfläche nach einer **festen Richtung für diesen Fall**; ohne sie wird kein Fall angelegt. Ist es durchgehend windstill, rechnet der Fall ohne Richtung. Über den Monaten stehen die Periodenmerker der Reihe, etwa „Hitze“: Ein Klick hebt ihre Tage hervor und wählt den ersten Tag. Ein Merker legt keinen Fall an; jeder Fall bleibt ein Tag. Merker legt die Verwaltung an.

**Tags der Reihe.** Eine Reihe kann Tags haben, also Stichwörter wie „hitze, dach“. Sie stehen in der Auswahl vor dem Namen, etwa „hitze, dach · schule_2026-06“; eine Reihe ohne Tag zeigt nur ihren Namen. Wer die Reihe sieht, sieht auch ihre Tags unter der Auswahl. Anlegen, ändern und löschen kann nur die Verwaltung: im Schritt Wetter, Feld „Tags der Reihe“, mehrere durch Komma, dann „Tags speichern“ oder Enter. Ein leeres Feld löscht die Tags. Es gelten dieselben Regeln wie bei den Tags eines Laufs: je Tag 1 bis 80 Zeichen, höchstens 20, klein geschrieben, doppelte entfallen. Die Messwerte der Reihe ändern sich dabei nicht. Beim Anlegen eines Falls werden die Tags mit eingefroren: Sie stehen in der Laufliste und im Bericht und bleiben, auch wenn die Verwaltung sie später an der Reihe ändert. **Mindestwind m/s** gilt nur für den Fall. Die Quelldatei der Reihe bleibt erhalten.

**Schwacher Wind.** Messreihen speichern nur den gemessenen Wind. LES rechnet immer mit dem gemessenen Wind; dort gibt es kein Feld für den Mindestwind. Bei Oberflächenrechnung und RANS setzt jeder Fall den Mindestwind: Leer gilt die Vorgabe der Rechenart, Oberflächenrechnung 0,5 m/s, RANS 2 m/s; der Hinweis neben dem Feld nennt den Wert. Stunden mit schwächerem Wind werden für diesen Fall einmal beim Anlegen angehoben, ein höherer Mindestwind macht den Tag windiger als gemessen. Eine Vorlage mit angehobenem Wind lässt sich nicht als LES kopieren; lege dafür einen neuen Fall aus der Reihe an. Die Zeile unter einer Messreihe nennt die mittlere Richtung der Reihe als Übersicht; die Richtung im Fall bestimmt der Fallbau wie oben beschrieben. Idealtage ohne Wind entstehen mit „Wind 10 m“ = 0; das Richtungsfeld („aus °“) darf dann leer bleiben und zeigt „Windstille“. Wind über 0 ohne Richtung lehnt KlimaCheck ab. Die TRY-Auszüge `try2015_hitze`, `try2015_spitze` und `try2045_hitze` sind mit dem Schnitt 0.2 entfallen; den Tag wählst du im Kalender der TRY-Gesamtreihe. Der Oberflächenmodus verwendet die vorgegebene Luft und den Wind. Für die LES sind auch bei Schwachwind die Antriebs- und Randbedingungen zu prüfen ([Antrieb, Abschnitt 4.9 (Band 2)](band2.de.md#docs-palm-antrieb-wege--schwachwind-und-windstille)).

<a id="docs-web-de-anleitung--simulation-vorbereiten"></a>

## 8. Simulation vorbereiten

Neue Fälle entstehen im **Fallformular** unter **Simulation planen**. In **Einfach** speichert **Ist berechnen** oder **Meine Idee berechnen** im Schritt **Prüfen** die Eingaben und übergibt die Rechnung direkt an die Warteschlange. Wetter und Rechenwerte bleiben dabei fest.

Ab **Unterricht** prüfst du Wetter und Einstellungen getrennt vom Start. **Fallrezept speichern** im Schritt **Prüfen** legt den Jobordner `KC_JOBS/<fall>` an und bindet den Eingabestand mit Prüfsummen. Fallwetter beziehungsweise Reihenausschnitt und gegebenenfalls Szenariomaßnahmen werden im Fall abgelegt. Das vollständige Rezept lässt sich danach unter dem Formular aufklappen und als JSON herunterladen. **Nur Eingaben bauen** erzeugt daraus die Modelldateien; **Mit diesem Rezept starten** baut sie und reiht den Fall in die Warteschlange ein ([Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--anfang)). Bei belegtem Rechner wartet der Start auf freie Kerne und Arbeitsspeicher. Fallnamen: `<kürzel>_<szenario>_<kennung>`, z. B. `liebi_1_liebig_2027_plan_8e15ec3e`. `<kürzel>` ist das Projektkürzel (beim Anlegen des Projekts angegeben oder aus dem Titel vorgeschlagen, in Klammern hinter dem Projektnamen), `<kennung>` eine Prüfsumme aus Eingaben, Recheneinstellungen und Softwarestand. Bei gleichem Eingabe- und Softwarestand ergeben gleiche Recheneinstellungen denselben Namen; gibt es den Lauf schon, kommt eine Meldung statt eines zweiten Laufs. Prozesszahl und Drucklöser zählen nicht mit. Der Knopf **Parameter** hinter der Laufauswahl zeigt die Parameter des Laufs, beim Vergleich und bei B dazu die Unterschiede. Ältere Läufe behalten ihre Namen, etwa `kc_liebig_ist_ofl_v0_2_0_1`. Ein bestehender Ordner wird nie überschrieben.

**Drei Rechenarten.** Die Rechenart legt fest, wie PALM die Luftströmung behandelt.

- **LES** (Grobstruktursimulation, englisch large-eddy simulation) berechnet die Strömung als zeitlichen Verlauf. Große Wirbel rechnet sie direkt, kleine über ein Modell. Der Wind kommt stündlich aus dem Wetter.
- **RANS** (gemittelte Strömungsgleichungen, englisch Reynolds-averaged Navier–Stokes) berechnet eine gemittelte Strömung mit modellierter Turbulenz. Der experimentelle Rechenweg verwendet konstante Anfangsprofile und periodische Seitenränder; er ist kein zeitlich aufgelöster Wetterantrieb wie in der LES.
- Die **Oberflächenrechnung** berechnet keine Strömung. Ein fester, überall gleicher Wind dient dem Wärmeaustausch an Boden, Wänden und Dächern (PALM `time_integration_spinup.f90`) und später der gefühlten Hitze (UTCI). Um Häuser herum strömt nichts.

<figure>
<img src="grafiken/559ae8ff65d7c4341d3e.svg" alt="Drei Rechenarten: LES, RANS und Oberfläche im Vergleich" />
<figcaption aria-hidden="true">Drei Rechenarten: LES, RANS und Oberfläche im Vergleich</figcaption>
</figure>

- **Modus LES:** standardmäßig 24 h Vorlauf der Oberflächen (PALM-Spinup), danach Grobstruktursimulation der Strömung im LES-Fenster. **Einschwingen:** Die ersten Stunden können noch vom Start der Strömung beeinflusst sein. Die bisher genannten 3 bis 6 Stunden sind ein Richtwert, keine für jeden Fall nachgewiesene Grenze. KlimaCheck bestimmt diese Dauer nicht für den einzelnen Lauf. Wähle eine spätere Ortszeit und berücksichtige die [Grenzen des Einschwingkriteriums (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--vorlauf-les-beginn-und-einschwingen-literaturstand-geprüft-22.12.2026). Ränder über Offline-Nesting nach [Kadasch et al. 2021](#lit_kadasch2021) (dynamischer Treiber aus PALM-meteo), Turbulenz am Einströmrand aus dem synthetischen Turbulenzgenerator. Ergebnisse: Θ, Wind, Oberflächen und BIO (T_mrt, UTCI; [Fröhlich und Matzarakis 2020](#lit_froehlich2020palm)).
- **Modus Oberfläche:** nur der Vorlauf, er endet am Fensterende; Ausgabe je Ausgabeintervall (Vorgabe 1 h) während des Vorlaufs. Keine aufgelöste Strömung, kein dynamischer Treiber (kein pmeteo). Die Luft wird nur in den Zellen über Oberflächen vorgegeben, als Mittel + Amplitude · cos(Zenitwinkel), um 1 h verzögert (PALM `time_integration_spinup.f90`); der Wind ist überall gleich. BIO rechnet PALM im Vorlauf nicht. T_mrt kommt aus dem Strahlungsmodell, das im Vorlauf läuft (`radiation_interaction` in `time_integration_spinup.f90`): 3D-Ausgabe `rtm_mrt` auf der MRT-Ebene des Strahlungsmodells. UTCI wird nachträglich berechnet: Polynom nach [Bröde et al. 2012](#lit_broede2012) über pythermalcomfort ([Tartarini und Schiavon 2020](#lit_tartarini2020)), mit der vorgegebenen Luft (unterste Höhe), dem Mischungsverhältnis, T_mrt und dem **10-m-Wind des Meteo-Profils** (fest). Weil Luft und Wind im Untersuchungsgebiet praktisch gleich sind, kommen die räumlichen Unterschiede fast nur aus T_mrt. Die Werte beschreiben die Modellbelastung unter der vorgegebenen Luft und dem vorgegebenen Wind; ihre Übereinstimmung mit einer realen Messsituation ist gesondert nachzuweisen. Auch Szenariodifferenzen sind nicht automatisch empirisch abgesichert. KlimaCheck berechnet UTCI in beiden Modi mit demselben Verfahren. In der LES verwendet es jedoch die verfügbaren lokalen Luft- und Windfelder beziehungsweise Diagnosen (Abschnitt 10). Diese unterschiedlichen Eingangsfelder und Modellannahmen sind beim Vergleich zu beachten. PALM-BIO-UTCI steht getrennt als Vergleichsgröße bereit. Der Rechenaufwand hängt von Domain und Einstellungen ab. Der Oberflächenmodus stellt den Austausch anders dar als die LES (siehe [Methode (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--anfang), Vergleich Oberflächenmodus gegen LES).
- **Vorlauf-Luft:** Mittel und Amplitude der vorgegebenen Luft kommen aus den Stunden vor Rechenbeginn. Vorgabe nach Antriebsart: Messreihe „wettergang“ (Stundenwerte nach kleinsten Quadraten angeglichen), Idealtag „extreme“ (trifft Tmin und Tmax); je Fall im Fallformular wählbar.
- **Boden zu Beginn:** Die Bodentemperatur folgt der Jahreswelle der Lufttemperatur aus zwölf Monaten bis zum Monat des Vorlaufbeginns. Woher die Jahresreihe kommt, wählst du unter **Bodenstart aus**: HOSTRADA (stündliche 1-km-Raster des DWD für die Zelle des Standorts), Testreferenzjahr (beim TRY-Lauf dessen ganzes Jahr, sonst das TRY 2015 der Zelle) oder die Messreihe (fehlende Monate aus HOSTRADA, in den Fallangaben gekennzeichnet). Die Vorauswahl folgt der Wetterquelle: TRY zu TRY, HOSTRADA zu HOSTRADA, bei eigenen Reihen der gespeicherten Bodenpräferenz. Eine eigene Auswahl bleibt erhalten. Fehlt eine Quelle oder ein Monat, bricht der Fallbau mit einer Meldung ab. Ohne Jahresreihe trägst du die tiefste Temperatur von Hand ein und begründest sie; das Formular zeigt dazu Vergleichswerte aus Potsdam und aus glocke2025. Beim Idealtag gilt in allen Schichten das Monatsmittel in 2 m Tiefe in Potsdam; der Fall kennzeichnet das als standortfremde Ersatzparametrisierung. Die Bodenfeuchte startet mit 0,25 m³/m³. Beides lässt sich in den Experteneinstellungen je Schicht ändern; den Wert am unteren Rand übernimmt PALM nur im Oberflächenmodus und in RANS.

<figure>
<img src="grafiken/ad3f9602cea5a1a8621f.svg" alt="Bodentemperatur zu Beginn: Jahreswelle der Luft in 1 m und 2 m Tiefe" />
<figcaption aria-hidden="true">Bodentemperatur zu Beginn: Jahreswelle der Luft in 1 m und 2 m Tiefe</figcaption>
</figure>

- **Wind im Oberflächenmodus und in RANS:** logarithmisches Profil mit der Bezugshöhe des Antriebs, oberhalb der Profilgrenze konstant. Die Vorgabe für die Profilgrenze ist 200 m. Bei vorgegebenem 10-m-Wind liegt die Bezugshöhe bei 10 m. Für eine Messreihe gilt die im Antrieb dokumentierte Messhöhe. Die Fallangaben nennen den daraus berechneten 10-m-Wind.
- **Fenster nach Sonnenhöhe** (Vorgabe 1,5°): mit der Sonnenformel von PALM berechnet. LES und RANS erhalten ein geplantes Fenster ab 0 Uhr Ortszeit bis zum Unterschreiten der gewählten Sonnenhöhe, Ende auf die volle Stunde aufgerundet. Ohne eigene Dauer nutzt LES dieses Fenster; RANS rechnet standardmäßig nur 15 Minuten Strömung nach dem Vorlauf. Die Oberflächenrechnung endet am Fensterende; ihr Vorlauf beträgt standardmäßig 24 h. Ohne Sonnenfenster gelten „von–bis“. Eine eigene Dauer und Vorlaufdauer lassen sich im PALM-Expertenmodus festlegen.
- **Ortszeit:** KlimaCheck bestimmt sie aus der Zeitzone des Standorts und dem gewählten Tag; es gibt kein Eingabefeld. Das Fallformular zeigt den Wert am Feld Tag, etwa „MEZ, UTC+1“ im Winter und „MESZ, UTC+2“ im Sommer. An den Tagen der Zeitumstellung gilt der Versatz um 12 Uhr; die Fallangaben vermerken das. Für das Testreferenzjahr 2045 gelten die heutigen Umstellungsregeln (Annahme). Gespeicherte Rezepte behalten ihren Wert.

<figure>
<img src="grafiken/94f1b6dc8665c42d2196.svg" alt="Welche Stunden gerechnet werden: Vorlauf, Einschwingen und auswertbare Stunden je Rechenart" />
<figcaption aria-hidden="true">Welche Stunden gerechnet werden: Vorlauf, Einschwingen und auswertbare Stunden je Rechenart</figcaption>
</figure>

- **Puffer:** homogener Rasen um das Modellgebiet. Bei LES wählst du den Faktor auf der Karte „Nach Literatur“ aus den angebotenen Stufen (Abschnitt 9), Vorgabe 2. RANS hat ein Faktorfeld von 0,25 bis 10. In der LES ergibt sich die Breite je Seite aus dem Wind der Rechenstunden; sie steht nach dem Bau in den Fallangaben. In RANS erhält die Anströmseite Faktor · h_max, die Abströmseite das Doppelte und die Seiten die Hälfte. Die Windrichtung bestimmt die Zuordnung. Der Fallbau kann die Domain für die Gitterzerlegung und den FFT-Löser vergrößern, in der LES auch verkleinern (FFT-Anpassung). Wähle für den Vergleich denselben Faktor und denselben Wetterantrieb einschließlich Windverlauf.
- **Schmaler Rand (Oberflächenrechnung):** Die Oberflächenrechnung berechnet keine Strömung und hat darum keinen Puffer und kein Pufferfeld. PALM setzt das Gebiet aber an den Seiten fort wie eine Kachel (zyklischer Rand): Ein Haus direkt am Rand bekäme seine Wand auf der Gegenseite, und die Strahlung sieht am Rand Himmel statt Boden. Darum liegt zwischen Untersuchungsgebiet und Modellrand je Seite mindestens 10 m. Echte Umgebung (Feld Umgebung) zählt mit, der Rest ist Rasen, ganz außen immer mindestens 2 m: Rasen = max(2 m, 10 m − Umgebung). Bei anderen Zellweiten rundet der Fallbau auf volle Zellen auf, mindestens 2; Zusatzzellen für die Rechenkerne gehen in den Rasen. Ein Schulhof von 100 × 100 m ohne Umgebung bekommt also 10 m Rasen je Seite. Laufliste und Bericht nennen Rasen und Umgebung je Seite. Ältere Oberflächenrechnungen mit Windpuffer bleiben gültig; vergleichst du eine solche mit einer neuen, meldet der Vergleich, dass der Ist-Lauf neu gerechnet werden muss.
- **Pufferart (nur LES):** **nach Wind** ist die Vorgabe und folgt der Regel oben. Anströmseite und Abströmseite stammen aus der LES-Richtlinie von Zheng et al. (2021): Luv 5 H, Lee 10 H ([Methode (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--anfang)); KlimaCheck nimmt einen kleineren Faktor. Die Seiten mit dem halben Faktor sind eine eigene Annahme: Bei Zheng ist 2,5 H die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand. **gleichmäßig** ist eine Projektwahl: Auf allen vier Seiten liegt dieselbe Breite N × h_max, unabhängig von Windrichtung und Windgeschwindigkeit. Das Rezept erlaubt N von 0,25 bis 6 in Schritten von 0,25; das Fallformular bietet auf der Karte „Maximal verkleinert“ 0,25 bis 2 an, Vorgabe 1. Unter 1 warnt der Fallbau. Dabei ist **winddamp** immer eingeschaltet. Den Namen **Maximal verkleinert · 1** verwendet das Formular für **gleichmäßig, Faktor 1**. In der Parameteranzeige steht dafür `1 (gleichmaessig)`. Bei sonst identischen gespeicherten Eingaben und gleichem Softwarestand ist es derselbe Fall mit derselben Laufkennung. Den Zuschlag für den FFT-Löser verteilt der Fallbau je zur Hälfte auf beide Seiten. Ein schmaler Puffer kann den Rand der Auswertung stören oder die LES abbrechen lassen. Vergleiche nur Läufe mit derselben Pufferart; sonst zeigt der Vergleich einen Hinweis. Nach dem Lauf nennen Ergebnisse, Laufliste und Bericht den Puffer: Karte, Stufe und die schmalste Seite in m und Haushöhen, mit ⚠ bei Risiko (unter 1 Haushöhe). Haben zwei Läufe dieselbe Pufferart, aber eine andere Stufe oder eine andere schmalste Seite, warnt der Vergleich ebenfalls. Er warnt auch, wenn zwei LES mit verschiedenem winddamp (Startwind dämpfen) gerechnet haben. Legt ein festes Profil winddamp fest, sagt die Karte „aus dem Profil“. Fälle von vor der Pufferwahl heißen „nach Wind (vor der Pufferwahl)“. Eine LES, die ohne die Korrektur des Turbulenzgenerators gerechnet hat, trägt dort einen Hinweis: Ihre Rechenzeit ist nicht mit neuen LES vergleichbar. Neue LES bekommen die Korrektur beim Anlegen und vor dem Start ([Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--palm-quelltextkorrektur-je-les)). Ebenso trägt eine LES ohne die Korrekturen an den Modellrändern einen Hinweis: Dort war der Wind v am Westrand verfälscht, wenn der Wind von Westen einströmte, und die Feuchte am Südrand falsch gesetzt; wie stark das wirkt, ist nicht beziffert (Fehler in PALM, von den PALM-Entwicklern nicht bestätigt, [Korrekturen (Band 2)](band2.de.md#docs-palm-palm-source-corrections--anfang)). Vergleichst du sie mit einer neuen LES, warnt der Vergleich; Werte nahe diesen Rändern nicht vergleichen.
- **FFT-Anpassung (nur LES):** PALM berechnet den Druck in jedem Zeitschritt mit einer schnellen Fourier-Transformation (FFT, ein Rechenverfahren für Wellenanteile). Sie ist schnell, wenn die Zahl der Gitterpunkte je Richtung minus 1 nur aus den Faktoren 2, 3, 5 und 7 und höchstens je einmal 11 und 13 besteht. **kleiner** (Vorgabe) nimmt die nächste solche Größe darunter, der Puffer wird etwas schmaler. **größer** nimmt die nächste darüber, **keine** rechnet mit der gewünschten Größe. Der Unterschied verteilt sich gleichmäßig auf gegenüberliegende Seiten. Im Fallformular stehen unter **Genauer einstellen** die drei Wahlen nebeneinander: Punkte, FFT-Länge mit Faktoren, Puffer je Seite in m und in h_max, Zellen und eine geschätzte Zeit je Zeitschritt. Bei „kleiner“ lassen sich dort je Richtung bis zu drei weitere günstige Größen nach unten wählen. Die Fallangaben und der Bericht nennen Wahl, gewünschte und gerechnete Punktzahl.

<figure>
<img src="grafiken/ea888d895f3520c3f61f.svg" alt="Puffer um das Gebiet: Breite je Seite als Vielfaches der höchsten Oberkante h" />
<figcaption aria-hidden="true">Puffer um das Gebiet: Breite je Seite als Vielfaches der höchsten Oberkante h</figcaption>
</figure>

- **h_max und Gitter:** Der Web-Fallbau ermittelt die höchste Gebäude- oder Vegetationsoberkante über die Szenarien des gewählten Projekts. Das vertikale Standardgitter verwendet 1 m Zellhöhe bis über die höchste Oberkante und den Geländeunterschied, darüber gestreckte Zellen bis 4 m. Die Höhe beträgt mindestens 30 m und berücksichtigt den Faktor 7,5 · h_max und das Relief. Im PALM-Expertenmodus kannst du die angebotenen Gitterparameter ändern. Nach einer höheren Maßnahme können neue Fälle ein anderes Gitter bekommen. Prüfe deshalb Gitter und Raumbezug beider Fälle und die Markierung **≠h_max** in der Laufliste.

- **Startwind dämpfen (winddamp):** Bei **Maximal verkleinert** ist diese Dämpfung immer eingeschaltet. Sie soll den Start der LES neben Hindernissen stabilisieren. PALM-meteo verkleinert damit nur den Startwind der LES (`init_atmosphere_u`, `_v`, `_w`), nicht den Wind am Rand während der Rechnung. Mit den Werten von KlimaCheck ist der zellbezogene Faktor nach einem waagerechten Gitterschritt neben einem Hindernis 0, nach zwei Schritten die Hälfte, weiter weg unverändert. Auf den versetzten Windflächen gilt der kleinere Faktor der Nachbarzellen. Das soll Instabilitäten des Drucklösers im ersten Zeitschritt vermeiden (`palmmeteo_stdplugins/winddamp.py`). Neue LES im Fallformular haben die Dämpfung bei beiden Pufferkarten ein. Vorlagen und feste Profile behalten ihren Wert, soweit die Pufferart ihn zulässt; beim gleichmäßigen Puffer ist die Dämpfung immer ein. Der frühere Vergleich ohne nachweisbare Wirkung im Kern betraf eine einzelne Szene und ist keine allgemeine Wirkungsaussage.

- **Umgebung m:** Ring echter Umgebung um das Untersuchungsgebiet (Nachbargebäude, Flächen), den PALM mitrechnet, damit er Schatten wirft und den Wind umlenkt; ausgewertet wird nur das Untersuchungsgebiet. Nur so weit, wie das Standortpaket reicht. Das Feld gibt es ab der Stufe Unterricht (Oberfläche und LES), Vorgabe 0. Daneben steht, wie viele Meter Umgebung das Paket je Seite hat; mehr als die kleinste Seite lässt das Formular nicht zu. Hat das Paket keine Umgebung, ist das Feld aus. Bei der Oberflächenrechnung kommt außen der schmale Rand aus Rasen dazu (mindestens 2 m je Seite). Faustregel für Sonne über 30°: Ost und West bis 1,7 × Nachbarhöhe, Süd 0,6 ×, Nord fast nichts ([Schattenkontext](#docs-palm-schattenkontext--anfang)). Größer = langsamer. Tabelle und Faustregel gelten für das frühere Auswertefenster „Sonnenhöhe über 30°“ (Stand 11.11.). Den Ring wählst du weiter selbst (Entscheidung 11.11.); Schatten und Sonnenstunden kommen aus der PALM-Ausgabe (Entscheidung 05.12.). Bei tiefer Sonne fehlen Schatten von Gebäuden außerhalb des Rings.

- **Transpiration:** Verdunstungskühlung der Baumkronen in PALM (`plant_canopy_transpiration`), standardmäßig an (externe Prüfung E7). Ausschalten dient Diagnoseversuchen. PALM rechnet die Transpiration mit fester Bodenfeuchte; siehe [Eigene Physik (Band 2)](band2.de.md#docs-palm-eigene-physik--palm-grenzen-die-klimacheck-übernimmt).

Nach dem Fallbau liegen im Jobordner unter anderem `INPUT/<fall>_static`, `INPUT/<fall>_p3d`, `<fall>.yaml` (nur LES), `<fall>_kern.npy`, `<fall>_fall.json` (Zusammenfassung mit Meteo-Profil, Modus, Gitter, Puffern, Vegetationsbericht), `<fall>_antrieb.json` beim Idealtag oder `<fall>_antrieb_reihe.json` bei einer Zeitreihe, bei Szenarien `<fall>_szenario.json` und `fall_bauen.log`.

<a id="docs-web-de-anleitung--standardfall-und-ausgabeumfang"></a>

### Standardfall und Ausgabeumfang

Im Schritt **Rechnung** wählst du einen **Standardfall**, soweit die Rechenart für deinen Zugang änderbar ist. Mit **Kein Standardfall** verwendest du die sonstigen Einstellungen und Vorgaben. Ein Standardfall stellt Rechenart, Ausgabeumfang und Ausgabeintervall passend zur Fragestellung ein ([ADR 0006](belege/docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)):

| Standardfall         | Rechenart         | Ausgabe             | Wählbar                             | Besonderheit                                                                                          |
|----------------------|-------------------|---------------------|-------------------------------------|-------------------------------------------------------------------------------------------------------|
| Schülerlabor         | Oberfläche        | minimal, stündlich  | Unterricht, Forschung               | keine                                                                                                 |
| Klimaanpassung Stadt | LES, volle Physik | standard, stündlich | Forschung (LES gibt es nur dort)    | Pflanzenmodell nur, wenn der Standort Kronen hat                                                      |
| Bestandsklima Wald   | LES, volle Physik | standard, stündlich | Forschung mit PALM-Expertenfreigabe | Bodenfeuchte als acht Schichtwerte im PALM-Expertenmodus (Pflicht); ohne Kronen bricht der Fallbau ab |
| Experte              | frei              | frei                | Forschung mit PALM-Expertenfreigabe | eigene Einstellungen im PALM-Expertenmodus, keine Standardfallvorgaben                                |

„Volle Physik“ heißt: Offline-Nesting mit Turbulenzgenerator, Strahlung mit Reflexionen, Land- und Stadtoberfläche, Pflanzenmodell mit Transpiration und Biometeorologie; ohne Wolkenphysik und Regen. Eigene Werte im PALM-Expertenmodus gehen den Vorgaben vor. Die Vorgaben des gewählten Standardfalls stehen bereits beim Speichern ausdrücklich im Fallrezept. Weitere, erst beim Bau abgeleitete Werte zeigt danach die Tabelle **Erzeugte PALM-Eingabewerte**; der Bau ergänzt die Fallzusammenfassung, ohne das gespeicherte Rezept umzuschreiben. Eine Bodenfeuchte über der Sättigung des Bodentyps ist erlaubt; gerechnet wird wie in PALM mit der Sättigung, die Oberfläche weist darauf hin.

Der **Ausgabeumfang** (`output_level`) legt fest, was PALM speichert: **minimal** (Oberflächenmodus und RANS) speichert Oberflächen, 2-m- und 10-m-Werte, Strahlungstemperatur und Schatten. **standard** (LES) speichert zusätzlich Strömung und Thermik in 3D, Vegetationsfelder bei aktiven Kronen, Hitzegrößen, den Boden und jede Boden-, Dach- und Wandfläche über das Oberflächenmodul. **all** (LES) erweitert den KlimaCheck-Ausgabekatalog um zusätzliche Flüsse, Diagnosen, richtungsabhängige Strahlungs- und Gebäudefelder sowie Wand-, Fenster- und Begrünungstemperaturen nach Schicht. Der Speicherbedarf steigt. Ohne Kronen entfallen die Größen des Pflanzenmodells; das steht im Bauprotokoll und im Einzelbericht. Der Einzelbericht nennt außerdem, dass PALM die Transpiration der Kronen mit fester Bodenfeuchte rechnet ([Eigene Physik (Band 2)](band2.de.md#docs-palm-eigene-physik--anfang), Abschnitt 7). Die aufgelöste Ausgabeliste und Auslassungen wegen nicht aktiver Modelle stehen im Bauprotokoll. Bei LES lässt sich der Ausgabeabstand in Forschung ohne Expertenfreigabe auf 60 oder 30 Minuten setzen, soweit das Profil ihn freigibt. Ein anderer Abstand, ein eigenes Mittelungsfenster und ein anderer Ausgabeumfang brauchen die PALM-Expertenfreigabe. Die Wahl des Standardfalls und eigene Werte werden zusammen geprüft.

<a id="docs-web-de-anleitung--palm-parameter-für-forschungsläufe"></a>

### PALM-Parameter für Forschungsläufe

Die PALM-Parameter gibt es nur in der Stufe **Forschung** und nur, wenn die Administration an deinem Zugang zusätzlich den **PALM-Expertenmodus** freigegeben hat. Dann steht im Schritt Rechnung der zugeklappte Abschnitt **PALM-Parameter im Detail**. Beim ersten Aufklappen in einer Sitzung fragt eine Warnung nach: Die Einstellungen sind experimentell und können Läufe verlängern oder abbrechen lassen. Ohne Zustimmung bleibt der Abschnitt zu. Admins haben den Abschnitt im eigenen Zugang. Jede Parametergruppe darin ist ein eigener zugeklappter Abschnitt. Bei LES steht dort auch der **Drucklöser**: automatisch (Vorgabe, `poisfft_sm` ab 8 Prozessen, sonst `poisfft`), `poisfft` oder `poisfft_sm`. `poisfft_sm` braucht mindestens 4 Rechenprozesse; rechnet das Gebiet mit weniger, wird die Wahl verweigert. „Automatisch“ wählt nach der Prozesszahl, nicht nach einer Zeitmessung dieses Falls. Der Bau dokumentiert Löser und Prozesszahl. Der Drucklöser gehört nicht zur Laufkennung.

Lange Einstellungen sind in jeder Stufe zugeklappt: **Wetterwerte ansehen / bearbeiten**, **Weitere Recheneinstellungen** (bei vielen Feldern nach Thema in einzeln aufklappbare Gruppen geteilt), **Genauer einstellen** und **PALM-Parameter im Detail**. Offen stehen Rechenart, Standardfall, Tag, Sonnenfenster, Mindestwind und die Pufferkarten. Was du auf- oder zuklappst, bleibt so, auch wenn du die Stufe wechselst. Die Kopfzeile eines Abschnitts nennt, wie viele Werte von der Vorgabe abweichen, etwa „2 geändert“; das gilt auch für ein geladenes Rezept. Ist beim Speichern ein Wert ungültig, öffnet sich sein Abschnitt, und das Feld bekommt den Fokus. Wähle zuerst die Rechenart. Die kleine **i**-Schaltfläche neben einer Feldbeschriftung öffnet die Erklärung. Sie steht bei Wetter- und Rechenfeldern sowie unter **PALM-Parameter im Detail** zur Verfügung.

**RANS (TKE-l, experimentell)** ist für kurze Strömungsversuche gedacht. Die Rechnung verwendet konstante Anfangsprofile und periodische Seitenränder. Wenn du die Dauer offenlässt, berechnet PALM 15 Minuten Strömung nach dem Oberflächenvorlauf. Die Eingabeübersicht zeigt die verwendeten Werte.

Hier lassen sich Gitter, LES-Numerik, Vorlauf, Ausgabeabstände und ausgewählte Parameter für Boden, Strahlung und Vegetation festlegen. Leere Felder folgen den jeweils dokumentierten Vorgaben. Beim Speichern entsteht ein Fallrezept mit den gewählten Werten. Der Oberflächenvorlauf wirkt auf Boden und Oberflächen. Die atmosphärische Einlaufphase verschiebt die Ausgabe der LES. Mit **Nur Eingaben bauen** erscheint am Rezept die Tabelle **Erzeugte PALM-Eingabewerte**. Sie nennt auch die Herkunft der Einträge, etwa Namelist, Fallbau oder PALM-Vorgabe. Diese Übersicht der gebauten Eingaben bleibt vom gespeicherten Rezept getrennt.

<a id="docs-web-de-anleitung--simulation-starten-und-verfolgen"></a>

## 9. Simulation starten und verfolgen

Unter **Simulation planen → Simulationen dieses Standorts** findest du die sichtbaren Fälle mit Fallkennung, Verfahren, Wetter und Status. Die Liste bietet **Übersicht** und Suche. Mögliche Aktionen hängen vom Zugang, vom Fall und vom Status ab. **Rezept** öffnet ein gespeichertes Fallrezept, **Profile** zeigt verfügbare Randprofile, **Bericht** öffnet einen vorhandenen Einzelbericht. Mit **Notiz** kannst du bei einem bearbeitbaren Lauf Zweck, Tags und Beobachtungen ergänzen; dafür brauchst du das Recht, Simulationen zu starten. [Eigene Läufe und Archiv](#docs-web-de-betriebsanleitung--ordnung-halten)

Die Knöpfe eines Laufs stehen in einer eigenen Zeile unter ihm und brechen bei schmaler Spalte um. Die Reihenfolge ist fest: Weiterrechnen oder Starten, Anhalten oder Abbrechen, **Bericht**, **Notiz**, **Rezept**, **Profile**, Log, **Warum?**, **Archivieren**.

- **Start und Warteschlange:** **Starten** reiht einen gebauten Fall ein. **Neu starten** steht bei einem abgebrochenen Fall zur Verfügung, wenn der Start zulässig ist. Der Abarbeiter startet Rechnungen, wenn Kerne und Arbeitsspeicher verfügbar sind. Der Browser kann dabei geschlossen werden. Läuft kein Abarbeiter (er startet nur im Betrieb mit `web/starten.sh`), bleibt ein eingereihter Fall „wartet in der Warteschlange“ mit dem Hinweis „Warte auf Ressourcenprüfung“; er rechnet erst, wenn der Abarbeiter läuft.
- **Fortschritt:** Die Statusspalte zeigt bei einem wartenden Fall den Grund, soweit er vorliegt. Während des Laufs bezieht sich die Prozentzahl auf die angezeigte Phase. Wenn PALM Modellzeit und Fortschritt liefert, erscheinen diese Werte und später gegebenenfalls eine Restzeitschätzung.
- **Abbrechen oder pausieren:** **Abbrechen** entfernt einen wartenden Auftrag oder beendet die Rechnung. **Pausieren** unterbricht einen laufenden Fall. Arbeitsspeicher und reservierte Kerne bleiben belegt. **Fortsetzen** lässt ihn weiterrechnen.
- **Sicherungspunkte:** Eine Sicherung ist ein gespeicherter Zwischenstand, ab dem PALM weiterrechnen kann (Restart-Daten). Bei dafür eingerichteten LES-Läufen beendet **Anhalten und sichern** die Rechnung an einem Sicherungspunkt und gibt die Ressourcen frei. **Ab Sicherung weiterrechnen** reiht den Fall erneut ein, wenn ein verwendbarer Sicherungsstand vorliegt.
- **Nach einem Abbruch:** **Warum?** zeigt die Meldung zum Abbruch, sonst die Fehlerzeilen am Ende des PALM-Protokolls. Gibt es eine Sicherung, steht **Ab Sicherung weiterrechnen** als erster Knopf und hervorgehoben. Der Lauf rechnet dann ab dem gesicherten Stand weiter; die schon gerechnete Zeit bleibt erhalten. **Neu starten** rechnet dagegen von vorn. Bei einer LES löscht es dabei die Sicherung, die bisherigen Ausgaben und die PALM-Protokolle des Laufs. Deshalb fragt die Oberfläche vorher nach und nennt, was verloren geht, etwa „3:00 von 22:00 Modellstunden“. Ohne diese Bestätigung lehnt der Server einen Start von vorn ab.
- **Modellanpassung bei LES:** Jede LES bekommt korrigierte Kopien dreier PALM-Dateien. Die erste hat eine zusätzliche Zeile. Sie verhindert einen Abbruch, den der Übersetzer bei bestimmten Windrichtungen auslöst; die Formeln bleiben gleich. In derselben Datei rechnet der Turbulenzgenerator am Einströmrand seine Zufallswirbel in anderer Reihenfolge, mit demselben Ergebnis bis auf Rundung. Das spart tagsüber viel Rechenzeit. Die zweite Datei setzt den Randwind auch an den Ecken des Gebiets. Sonst bleibt dort der Startwind stehen, und die LES rechnet mit kleineren Zeitschritten. Weitere Korrekturen betreffen den Wind am Westrand und die Feuchte am Südrand. Die dritte Datei korrigiert die lineare Interpolation der 2-m-Feuchte bei anderen Schichtabständen als 1 m. Bereits gespeicherte Ausgaben werden beim Weiterrechnen nicht nachträglich geändert. Der Bericht nennt die Korrekturen unter **Modellanpassungen**. [Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--palm-quelltextkorrektur-je-les)
- **Ausgaben:** Vorhandene Teilausgaben können schon während des Laufs in **Ergebnisse** zur Auswahl stehen. **Neu laden** übernimmt die seither verfügbaren Felder, ohne deine Auswahl zu wechseln.

<a id="docs-web-de-anleitung--ressourcenscheduler"></a>

### Ressourcenscheduler

Alle neuen Einzelstarts und Batchfälle der Instanz verwenden dieselbe Warteschlange. Mehrere Fälle können gleichzeitig rechnen, wenn die Zulassung genügend physische Kerne und Arbeitsspeicher meldet. Bei einem regulären wartenden Auftrag bleibt die Reihenfolge erhalten. Reichen die Ressourcen für ihn nicht, warten auch spätere reguläre Aufträge.

Die Statusspalte nennt den Wartegrund. Ein pausierter Lauf belegt weiter Arbeitsspeicher und reservierte Kerne. Der Bedarf wird vor dem Start geschätzt. Zusätzlicher Speicherverbrauch kann weitere Starts verzögern. Laufzeitprognosen hängen vom gemessenen Tempo und der Rechenphase ab.

Technische Regeln, Annahmen der Speicherschätzung und Verwaltungsaufrufe stehen in der [Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--anfang).

<a id="docs-web-de-anleitung--fallrezept-modellgestaltung-und-rechnung-verbinden"></a>

### Fallrezept: Modellgestaltung und Rechnung verbinden

Das Fallformular folgt der oben gewählten **Stufe** (Einfach, Unterricht oder Forschung, siehe Abschnitt 3). Wechselst du die Stufe, bleibt das Formular mit deinen Eingaben stehen und zeigt die Felder der neuen Stufe. Auch in Einfach steht das Formular fest unter **Simulation planen**; das Beispiel-Untersuchungsgebiet und seine Aktionen sind dort erreichbar. **Baum pflanzen** oder **Boden verändern** legt bei Bedarf eine eigene Variante an. Ein Temperaturvergleich braucht tatsächlich berechnete Ergebnisse.

<a id="docs-web-de-anleitung--ein-formular-für-alle-fälle"></a>

#### Ein Formular für alle Fälle

Das **Fallformular** steht fest unter **Simulation planen**, oberhalb der gespeicherten Rezepte und der Laufliste. Es hat keinen Knopf zum Schließen. **Fall planen** in der oberen Werkzeugzeile, **Simulation planen** im Modellfluss, die Lernpfadaktion **Fall planen**, **Als Kopie bearbeiten**, **Unverändert wiederholen** und **Mit größerem Puffer neu anlegen** führen alle zu diesem Formular. Untertabs: Überblick → Modell → Wetter → Rechnung → Prüfen. Projekt und Szenario, ideale Wettertage oder Messreihen, Datum und Rechenparameter werden über Felder und Auswahllisten eingestellt. Weitere Parameter stehen unter Details. Festgelegte Werte sind sichtbar gesperrt. In Einfach bleiben Wetter und Rechnung im Hintergrund; ein kurzer Satz im Überblick nennt Tag, Wetter und den schmalen Rand. Das Szenario wählst du auch dort. **Weiter/Zurück** und die Tabs behalten Eingaben. Vor dem Speichern erscheint eine verständliche Zusammenfassung.

- **Startwerte:** Ein neuer Fall beginnt mit den Vorgaben des Servers. Sie kommen aus dem Rechenprofil und dem Lehrprofil deines Zugangs, auch das Wetter (ohne Profil der Idealtag `heisser_tag`).
- **Eine Wetterwahl:** Wetter und Tag wählst du nur im Schritt **Wetter**. Dort stehen auch Tagesgang, Kalender mit Merkern, Reihe hochladen, Standort und Stationslage zuordnen, die Angaben zur Reihe, die Hinweise zu Strahlung und Druck und die Wetterprofile. Ein Klick in den Kalender setzt den Tag im Formular.
- **Welches Wetter wählbar ist:** Ohne feste Vorgaben im Lehrprofil sind Idealtage und Messreihen wählbar. Ein festes Profil kann das Wetter festlegen oder nur Idealtage oder nur Messreihen freigeben; die anderen Einträge sind dann gesperrt. Beim Bearbeiten eines Rezepts bleibt das Wetter der Vorlage eingefroren.
- **Nach dem Speichern** bleibt das Formular mit deinen Eingaben stehen. Erneutes Speichern legt ein weiteres Rezept an; ein gespeichertes Rezept ändert sich nie.
- **Szenario wechseln:** Wählst du links ein anderes Szenario desselben Projekts, übernimmt das Formular das Szenario. Deine anderen Eingaben bleiben.
- **Projekt wechseln:** Hast du schon etwas eingegeben, fragt die Seite, ob die Eingaben verworfen werden sollen. Sagst du nein, bleibt das Formular für das bisherige Projekt stehen; ein Hinweis nennt das Projekt, in dem gespeichert wird. Ohne Eingaben baut sich das Formular für das neue Projekt neu auf.
- Ohne das Recht, im Projekt zu rechnen, fehlt das Formular; gespeicherte Rezepte und Läufe bleiben sichtbar.

Ein gespeichertes Rezept hat zwei Knöpfe:

- **Als Kopie bearbeiten** öffnet einen neuen Fall mit den Werten des Rezepts; Werte sind im Rahmen deiner Freigaben und Profilvorgaben änderbar. Ein Hinweis nennt die Vorlage: Es gilt der heutige Stand von Variante, Materialien und Messreihen, nicht der Stand beim Anlegen des Rezepts. Gibt es Szenario oder Wetter des Rezepts nicht mehr, steht ein Hinweis da und die Auswahl ist frei.
- **Unverändert wiederholen** öffnet das Rezept als Vorlage; es lässt sich **als neues Rezept speichern**.

Bei **Unverändert wiederholen** zeigt das Formular die Vorlage; **Neuer Fall** oben im Formular verlässt sie und beginnt mit den Vorgaben. Dabei bleiben eingefrorene Geometrie, Quelldateien und das Originalrezept erhalten. Ideale Wetterwerte dürfen nur mit entsprechender Freigabe geändert werden. Für einen anderen Tag/Mindestwind einer eingefrorenen Messreihe einen neuen Fall aus der Reihe anlegen.

Im Auswahlfeld **Gespeichertes Fallrezept** stehen die noch nicht gebauten Rezepte oben, das neueste zuerst; darunter folgen die gebauten. Öffnest du ein Rezept mit PALM-Parametern (über **Unverändert wiederholen** oder **Als Kopie bearbeiten**) und hast du Forschung und den PALM-Expertenmodus, wechselt die Seite in die Stufe Forschung und öffnet das Rezept mit aufgeklapptem Abschnitt **PALM-Parameter im Detail**. Ohne diese Freigabe erscheint eine Meldung, und das Formular bleibt, wie es ist. Ungespeicherte Eingaben im offenen Formular verwirft das erst nach der üblichen Rückfrage. Ein Rezept, dessen Mittelungsfenster gleich dem Abstand der Ausgaben ist (etwa beide 30 Minuten), braucht keinen Expertenmodus; ein anderes Mittelungsfenster schon.

<a id="docs-web-de-anleitung--rand-ausgaben-und-modellzeit-im-fallformular"></a>

#### Rand, Ausgaben und Modellzeit im Fallformular

Die **Modelldomain** ist das Untersuchungsgebiet plus ein Rand (Puffer) auf allen Seiten. Ausgewertet wird nur das Untersuchungsgebiet. Der Rand hält die Auswertung von den Modellgrenzen fern: bei LES und RANS für die Strömung, bei der Oberflächenrechnung für die Strahlung.

- **Oberflächenrechnung:** Statt der Karten steht dort „Schmaler Rand, nötig für die Strahlung“. Die Regel steht hinter dem i-Knopf; einstellen lässt sich nichts.
- **Rand wählen (nur LES):** Im Schritt **Rechnung** stehen unter der Rechenart zwei Karten. Die Stufe wählst du direkt auf der Karte. Jede Karte erklärt ihre Wahl mit einem Satz; der i-Knopf an der Kartenüberschrift öffnet die vollständige Erklärung und stufenabhängige Testhinweise. Risikowarnung und berechnete Maße bleiben sichtbar.
  - **Nach Literatur** (Vorgabe): Puffer nach dem Wind, Faktor 1; 1,5; 2; 2,5; 3; 4; 5 oder 6, Vorgabe 2. Luv und Lee folgen der LES-Richtlinie von Zheng et al. (2021), die Seiten sind eine eigene Annahme. Unter Faktor 5 ist der Rand aus Zeitgründen schmaler, bei Faktor 2 etwa 40 % davon. Bei Faktor 5 haben Luv und Lee die volle Breite der Richtlinie, bei Faktor 6 ist er 120 % so breit, also breiter.
  - **Maximal verkleinert**: auf allen Seiten dieselbe Breite von 0,25 bis 2 Haushöhen in Schritten von 0,25, Vorgabe 1. Schnell, aber mit Risiko: Am äußeren Rand der Modelldomain ist der Wind fest vorgegeben. Liegt dieser Rand nah an den Häusern, kann er den Wind im Untersuchungsgebiet verfälschen. Wie stark, ist noch nicht untersucht. Gut zum Ausprobieren und für schnelle Vergleiche mit derselben Einstellung, nicht für belastbare Ergebnisse.
  - **winddamp** ist bei neuen LES mit beiden Karten eingeschaltet; einen eigenen Schalter gibt es nicht.
  - Jede Karte zeigt den Puffer je Seite in m und in Haushöhen, Punkte und Zellen der Modelldomain, eine geschätzte Rechendauer als Spanne und die FFT-Anpassung. Die Dauer ist eine Schätzung: Zeit je Zeitschritt aus der Zeitschätzung mal Modelldauer geteilt durch einen Zeitschritt von 0,22 bis 0,28 s; sie gilt nur für ein Gitter von 1 m.
  - **Risiko:** Liegt die schmalste Seite der gerechneten Modelldomain unter 1 Haushöhe, werden Karte und Stufe orange und zeigen ⚠ mit dem Wort „Risiko“. Eine Verkleinerung durch die FFT-Anpassung um bis zu 0,1 Haushöhen unter einen gewünschten Puffer von 1 Haushöhe zählt nicht. Die Stufe bleibt wählbar.
  - **Genauer einstellen** enthält die FFT-Anpassung, die Tabelle der drei Wahlen und bei „kleiner“ je Richtung „Weiter nach unten“. Diese Wahl wird im Rezept gespeichert und beim Bearbeiten des Rezepts übernommen. Darunter steht „Gebiet … x … Punkte, … Kerne“: so viele PALM-Prozesse bekommt der Fall bei diesem Gebiet, höchstens die eingestellte Zahl ([Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--anfang)).
  - Ein Rezept mit Werten außerhalb der Stufen (etwa gleichmäßig 3 Haushöhen oder winddamp aus) zeigt diese Werte beim Bearbeiten mit dem Zusatz „aus der Vorlage“ und speichert sie unverändert. RANS behält das Faktorfeld; die Oberflächenrechnung zeigt den festen schmalen Rand.
- **Abstand der Ausgaben (nur LES):** in den Grundeinstellungen. Vorgabe 60 Minuten, wählbar sind auch 30 Minuten; das ergibt doppelt so viele Ausgaben (frei wählbar in der Stufe Forschung). Gemittelt wird jeweils über den Abstand. Mit freigegebenem PALM-Expertenmodus ist jeder Abstand von 0,5 bis 120 Minuten möglich; ein eigenes Mittelungsfenster gibt es nur unter **PALM-Parameter im Detail**. Ein Lehrprofil mit festen Rechenwerten sperrt das Feld.
- **Modellzeit im Schritt Prüfen:** Beim Sonnenfenster nennt der Schritt die Stunden, die der Fallbau rechnet, etwa „0–22 Uhr“ für Liebig am 10.07.2015 bei Sonne über 1,5°. Die Stunden kommen vom Server, nicht aus einer eigenen Rechnung im Browser. Ebenso zeigen die Rezeptansicht und die Laufliste diese Stunden, auch vor dem Bau. Die Felder „Fenster von“ und „Fenster bis“ wirken beim Sonnenfenster nicht und sind dann ausgeblendet; sie erscheinen mit dem Häkchen „Festes Uhrzeitfenster“.
- **Mit größerem Puffer neu anlegen:** Bei einer abgebrochenen LES öffnet dieser Knopf in der Laufliste das Rezept im Fallformular, mit der nächsten Stufe derselben Karte. Vorher sagt die Oberfläche: Der neue Fall rechnet von vorn, die alte Sicherung passt nicht zum neuen Gitter, und das hilft nur, wenn der Rand die Ursache war. Gespeichert wird ein neuer Fall, gestartet wird nichts. Eine Wahl unter „Weiter nach unten“ übernimmt der Knopf nicht, sonst würde sie den größeren Puffer wieder verkleinern; **Unverändert wiederholen** behält sie. Auf der größten Stufe fehlt der Knopf.

Einrichtung der drei Stufen: [Unterrichtsprofile](#docs-web-de-unterrichtsprofile--drei-stufen). Eigene Lernpfade und ihre Zuordnung zu Zugängen verwaltet die Administration.

Ein Lernpfadschritt kann Knöpfe für Kartenaktionen anbieten; der Lernpfad bleibt dabei geöffnet. **Ort auf der Karte ansehen** öffnet die linke Spalte mit dem Info-Werkzeug. **Baum als Maßnahme setzen** und **Fläche entsiegeln** legen im unveränderten Ist-Zustand zuerst eine eigene Variante mit dem Namen „Meine Idee“ an und öffnen das Werkzeug; zum Entsiegeln ist Rasen gewählt. Hat schon eine andere Gruppe eine „Meine Idee“, bekommt die neue Variante die nächste freie Kennung. **Vorhandene Ergebnisse vergleichen** stellt einen gespeicherten Lauf der Variante der Basis gegenüber; es startet keine Simulation. **Fall planen** öffnet die Fallplanung. **Messung und Modell öffnen** öffnet die Seite „Messung und Modell“ in einem neuen Tab. Was das Lehrprofil nicht freigibt, fehlt.

Der Lernpfad **Schulhof planen** (Stufe Einfach) hat neun Schritte. Die Schritte 1 bis 6 sind der Pflichtteil; beide Rechnungen, Ist und Plan der Lehrkraft, sind vorher fertig. **Ist zeigen** und **Plan zeigen** öffnen das jeweilige Ergebnis, **Ist und Plan vergleichen** stellt beide gegenüber. Die Schritte 7 bis 9 heißen „Selbst ausprobieren“ und sind freiwillig: **Meine Idee anlegen oder öffnen**, **Meine Idee berechnen** (erst nach einem Klick, nie von selbst) und **Meine Idee mit dem Ist vergleichen** oder **Meine Idee mit dem Plan vergleichen**. Die Idee rechnet immer mit Tag, Wetter und Rechenwerten des Ist-Laufs; ist sie höher als alles im Ist, startet die Rechnung nicht, weil sich das Raster ändern würde. Verglichen wird nur, was unter gleichen Bedingungen gerechnet wurde; sonst sagt der Pfad, warum nicht. Wurde die Idee nach der Rechnung geändert, steht dabei, dass das Ergebnis zu einer früheren Fassung gehört. Notizen und Fortschritt bleiben im Browserfenster, auch nach dem Neuladen; zum Server geht nichts. Hinweise für Lehrkräfte: [Handreichung Schulhof planen](#docs-web-de-handreichung-schulhof--anfang). [Admin-Hilfe (Band 2)](band2.de.md#docs-web-de-adminhilfe--lernpfad-anlegen-und-einem-kurs-zuweisen) Oberflächenrechnung steht in der Auswahl vor LES. Einfach und Unterricht bieten ausschließlich Oberflächenrechnung an, LES gibt es nur in Forschung, RANS dazu nur mit PALM-Expertenmodus; bestehende Simulationen werden nicht verändert, ihre Ergebnisse bleiben in jeder Stufe sichtbar.

Du verbindest zwei Aufgaben: **Standort/Szenario** beschreibt das räumliche Modell; **Simulation** wählt Wetter, Datum, Zeitfenster, Rechenart und Einstellungen. Ein Szenario ist noch kein Rechenlauf. Aus dieser Auswahl entsteht vor dem Fallbau `<fall>_rezept.json` als verbindlicher Übergabestand. Unterrichts- und Rechenprofile sind Vorgaben für diese Auswahl; beim Bau wird nicht erneut ein inzwischen geändertes Profil eingelesen. Der Fallbauer liest das vollständige Rezept.

Nach dem Speichern im Fallformular zeigt **Simulation planen** das Rezept vor dem Modellbau. Den Überblick vor dem Speichern gibt der Schritt **Prüfen** des Formulars; erst **Fallrezept speichern** friert daraus das verbindliche Rezept ein. Ohne gespeicherten Plan erscheinen keine leeren Rezeptdetails oder Bauaktionen. Exporte werden erst für einen gebauten Fall angeboten. Das Dropdown öffnet frühere Rezepte desselben Projekts, der Link lädt die JSON-Datei herunter. **Nur Eingaben bauen** und **Mit diesem Rezept starten** verwenden genau das angezeigte Rezept einschließlich Prüfsumme. Änderungen im Formular benötigen ein neues Rezept. In der Simulationstabelle öffnet **Rezept** den gespeicherten Stand eines gebauten Falls; Altfälle ohne Rezept bleiben unverändert. Batches (nur noch über die Kommandozeile, siehe unten) erhalten ihr Rezept bereits beim Anlegen, auch wenn der Fall erst später gebaut wird. Die Projektplanung `projekt.json` erzeugt über denselben Batchweg diese Fallrezepte. Für eine reine Rezeptvorbereitung ohne Modellbau gibt es den CLI-Aufruf `--nur-rezept`; Aufrufe stehen bei den [Werkzeugen](belege/docs/werkzeuge.md).

Das Rezept umfasst vollständige Rechenparameter, Standort-/Szenariozuordnung, Wetter-/Szenariokopien, Ausgabeprofil, Zweck/Tags und bei Web-/Batchvorbereitung die PALM-Startkonfiguration. Basisraster bleiben am Datenort und werden per Prüfsumme gebunden. Geänderte Quellen oder ein veränderter Rezepthash sperren den neuen Bau. Ein schon gebauter Fall wird nicht überschrieben. Für andere Einstellungen einen neuen Fall vorbereiten. Die nachträgliche `_fall.json` enthält abgeleitete Größen und den Rezeptbezug; sie ist kein Ersatz für die vorgelagerte Steuerdatei.

In der Adminübersicht lassen sich Rezept und Bauprotokoll gemeinsam unter **Metadaten** öffnen. Neue Ergebnisablagen übernehmen Rezept und Eingabekopien; bestehende Ablagen werden nicht nachträglich verändert. Ein reines CLI-Rezept kann ausdrücklich ohne PALM-Startkonfiguration vorbereitet werden und ist damit nur für den Fallbau bestimmt. Vertrag: [Fallrezept (Band 2)](band2.de.md#spec-fallrezept--anfang).

<a id="docs-web-de-anleitung--domain-materialien-und-vollständige-modelleingaben-exportieren"></a>

### Domain, Materialien und vollständige Modelleingaben exportieren

Unter **Simulation** ein gespeichertes Rezept eines gebauten Falls auswählen und **Domain und Modelleingaben herunterladen** öffnen:

- **Domain für QGIS (.gpkg)**: Datei in QGIS öffnen; `modellzellen` enthält alle Rasterattribute einschließlich Gebäudehöhe und Boden-/Wand-/Dachcodes. `domain`, `baeume` und `pflanzen` ergänzen Umriss und Punktobjekte. Die Tabelle `materialien` enthält vollständige Definitionen; ihre `referenz` lässt sich mit `boden_ref`, `wand_ref` oder `dach_ref` der Zellen verbinden.
- **Domain (.nc)**: gespeicherter Standort nach Maßnahmen, mit allen Rastern, Materialdefinitionen, Pflanzenparametern und Raumbezug.
- **Alle Modelleingaben (.nc)**: Fallrezept, Bauprotokoll, gesamte PALM-Eingaben und Meteo, bei LES auch die korrigierten PALM-Dateien aus `USER_CODE`, als bytegetreue Originaldateien und zusätzlich lesbare NetCDF-Gruppen. Bei LES muss der dynamische Meteotreiber bereits erzeugt sein. Während der Fall läuft oder wartet, ist dieser Gesamtexport gesperrt; Domainexport bleibt möglich.

Die Domain entspricht dem Modellraster einschließlich gewählter Umgebung, vor zusätzlichem PALM-Puffer und Fallanpassungen. Es sind Zellpolygone und Gebäudehöhen, keine wiederhergestellten ursprünglichen CAD-Geometrien. Altfälle ohne gespeicherten Domainzustand erhalten keine erfundene Rekonstruktion. QGIS-Änderungen werden nicht automatisch in Fälle übernommen. Struktur und Grenzen: [Modellexport (Band 2)](band2.de.md#spec-modellexport--anfang).

<a id="docs-web-de-anleitung--lauf-kennzeichnen"></a>

### Lauf kennzeichnen

Im Fallformular, Schritt **Prüfen**, lassen sich ein freier Zweck und mehrere kommagetrennte Tags angeben. Leer gelassene Felder werden aus Szenario, Maßnahmentypen und Ensemble automatisch belegt. Eine Belagsänderung bedeutet dabei nicht automatisch Entsiegelung. Ein Batcheintrag übernimmt seine eigene Angabe; beim Speichern werden Domain (Basismodell des Projekts), Zweck, Tags und Herkunft in `<fall>_kennzeichnung.json` eingefroren. Batch und späterer Fallbau übernehmen dieselbe Kennzeichnung in `laufkennzeichnung`. Sie verändert keine Rechenparameter. Die API akzeptiert `zweck` und `tags` am Fall bzw. Batcheintrag; `null` bedeutet automatisch, eine leere Tagliste ausdrücklich keine Tags. Der direkte Fallbau unterstützt `--zweck`, wiederholtes `--lauf-tag` oder alternativ `--kennzeichnung` mit der eingefrorenen JSON-Datei.

<a id="docs-web-de-anleitung--pipelineübersicht-im-adminbereich"></a>

### Pipelineübersicht im Adminbereich

Die projektübergreifende Übersicht und die Eingriffe in die Warteschlange stehen in der [Admin-Hilfe (Band 2)](band2.de.md#docs-web-de-adminhilfe--pipelineübersicht-im-adminbereich).

<a id="docs-web-de-anleitung--batch-mehrere-simulationen-planen"></a>

### Batch: mehrere Simulationen planen

Die Weboberfläche plant keine Batches mehr; neue Fälle entstehen einzeln im Fallformular. Batches legt die Kommandozeile an: `python3 -m klimacheck_web.batch anlegen datei.json` (Aufbau wie `batch.json`). Dabei werden die Fallnamen reserviert und Szenario und Wetterprofil je Fall eingefroren; gebaut wird noch nichts. Anlegen heißt einreihen: Die Fälle stehen danach in der Warteschlange. Der Abarbeiter im Webserver rechnet sie der Reihe nach, mehrere gleichzeitig, wenn Kerne und RAM reichen. Bricht ein Fall ab (Fallbau, pmeteo oder PALM), folgt der nächste. `status`, `liste`, `starten` (ältere, nie gestartete Batches) und `loeschen` stehen im selben Aufruf; Löschen entfernt den Batchordner und nie gebaute Fälle, gebaute Simulationen bleiben.

Jeder Schritt mit vollständigem Befehl steht im **Protokoll der Warteschlange** (`protokoll.jsonl` im Ordner `warteschlange` neben `KC_BATCHES`), ebenso Ende mit „fertig“ oder „abgebrochen“ und dem Absturzort aus dem PALM-Log. Nachsehen, herausnehmen, abbrechen, vorziehen: [Laufverwaltung (Band 2)](band2.de.md#docs-laufverwaltung--anfang). Die Fälle eines Batchs erscheinen in „Simulationen dieses Standorts“ mit Status, Profilen, Logs und Ergebnissen wie Einzelläufe.

<a id="docs-web-de-anleitung--ergebnisse"></a>

## 10. Ergebnisse

Wähle in **Ergebnisse** einen sichtbaren Lauf und eine verfügbare Modellortszeit. Welche Größen, Zeiten und Karten erscheinen, hängt von Profil, Rechenart, Ausgabeumfang und fertigen Ausgaben ab. Bei laufenden oder abgebrochenen Simulationen kann KlimaCheck vorhandene Teilausgaben anzeigen. Die Vorschau hat einen kleineren Feldumfang als die fertige NetCDF-Ausgabe.

**Farbskala:** „Skala fest“ (Vorgabe) nimmt je Größe dieselbe Skala für alle Zeiten, Simulationen und Standorte, damit Karten vergleichbar sind und ein Ausreißer (etwa kaltes Wasser) die übrigen Werte nicht in einen Farbton staucht. Die Skalen stehen in `web/klimacheck_web/groessen.json` (Festlegung 14.11.2026, vorläufig), Unterschiedskarten haben eine eigene. „Aus den Daten“ nimmt das 2.–98. Perzentil der Karte. Die Legende nennt den Anteil der Zellen außerhalb der Skala. Die feste Skala gilt für katalogisierte Größen. PALM-Originalfelder ohne passende Katalogskala werden aus den Daten skaliert.

**Drei Reiter** gliedern die Ergebnisse: „Ausgewählte Simulation“, „Simulationen vergleichen“ und „Maßnahmen vergleichen“. Der gewählte Reiter steht im Link.

**Ausgewählte Simulation:** Oben stehen UTCI beziehungsweise PT, Tₘᵣₜ und Oberflächentemperatur, soweit im Profil freigegeben. Darunter lassen sich Gruppen wie „Luft“ oder „Energiebilanz“ aufklappen. Erst beim Aufklappen werden ihre Karten geladen. Die Auswahl der Gruppen bleibt beim Wechsel von Uhrzeit oder Lauf erhalten. „Mittel“ wählt je Größe zwischen Mittel über das Ausgabeintervall und Momentanwert, soweit vorhanden. Unter **PALM-Originalfelder** können freigegebene Felder aus den XY- und geländefolgenden Maskenausgaben einzeln gewählt werden, sobald sie vorhanden sind. Die Karte verwendet die gespeicherte Einheit und lädt nur das ausgewählte Feld zur eingestellten Uhrzeit. Die **Ergebniskarte** oben rechts zeigt eine Größe groß und vollständig; die Auswahlliste enthält alle für Lauf und Profil erlaubten Größen. Der Knopf **Groß** an einer kleinen Karte öffnet diese Größe dort. Mit **Karten koppeln** zeigt ein Kreis in der Karte links und in der Ergebniskarte dieselbe Stelle, umgerechnet über die Lage. **Werte an der Zelle** listet beim Überfahren das Modell an dieser Stelle und alle geladenen Ergebnisgrößen; **Alle Größen laden** lädt die übrigen nach, **Kopieren** legt die Tabelle in die Zwischenablage. Die Panels der rechten Spalte lassen sich am Griff ⠿ oder mit ↑/↓ umordnen; **Standardreihenfolge** stellt die Anordnung wieder her. Links bleibt die Bearbeitungskarte; sie zeigt nur Eingaben, keine Ergebnisse.

**Laufangaben.** Unter der Zeitzeile der Ergebnisspalte stehen die Angaben zum gewählten Lauf: Szenario, Rechenart, Wetter und Modellzeit, dazu die Art des Wetters (Idealtag, Testreferenzjahr, HOSTRADA oder Messreihe) und bei Oberfläche und RANS ein Satz zur Rechenart. Die Hinweise von PALM zu Anpassungen beim Fallbau sind eingeklappt; die Zeile nennt ihre Anzahl, ein Klick öffnet die Liste. Was eine Auswertung unzulässig macht, bleibt sichtbar. **Was zeigen die Karten?** steht eingeklappt bei den Ergebniskarten.

<a id="docs-web-de-anleitung--werte-in-karten-und-schnitten-ablesen"></a>

### Werte in Karten und Schnitten ablesen

Der Schalter **Werte am Zeiger** bei den Kartenwerkzeugen und **Werte** neben den Zoomknöpfen der Ergebnis-/Schnittkarten schaltet Tooltip und Zeigermarkierung für alle Karten ein oder aus. Die Schalter sind synchron. Die Auswahl bleibt in diesem Browser erhalten. Beim Zeichnen von Maßnahmen bleibt die schwebende Anzeige auf der Karte zusätzlich automatisch aus; mit dem Infowerkzeug ist sie wieder verfügbar. **Rechtsklick** kopiert die Ablesung auch bei ausgeschalteter Anzeige. Dabei werden weder Maßnahmen noch Messpunkte gesetzt.

Eingeschaltet erscheinen Position und Werte sofort neben dem Zeiger und unter der Karte. Die Textkopie enthält Größe/Einheit, Fall und vorhandene Ausgabezeit. Das gilt für die Karte, Einzel- und Zusatzkarten, Varianten-/ Simulationsvergleiche und alle Schnittachsen.

In der Materialkarte zeigt die Ablesung die Eingaben der Zelle im geöffneten Szenario. Dazu gehören das Bodenmaterial mit seinen hinterlegten Angaben, Gelände, Datenherkunft und gegebenenfalls Vegetation oder Gebäudedetails. Ein Klick mit dem Infowerkzeug hält diese Angaben unter der Karte fest.

Die Ablesung unterscheidet **projizierte Ost-/Nordkoordinaten mit EPSG-Code** von **Modell-X/Y** in Metern. Die Karte verwendet den Raumbezug des aktuellen Standorts. Ergebnis- und Schnittkarten verwenden den gespeicherten INPUT-Static und die Kernmaske ihres Falls: Randpuffer und Gitterdrehung werden berücksichtigt. Ein fehlender Fallraumbezug wird ausdrücklich genannt; die Koordinaten eines anderen, aktuell geöffneten Standorts werden dafür nicht eingesetzt.

Rasterkarten zeigen Zellmitten; Modell-X läuft nach Modell-Ost, Modell-Y nach Modell-Nord, der Ursprung liegt im Südwesten des ausgewerteten Kerns. Schnitte nennen alle drei gespeicherten Koordinaten einschließlich der festen Schnittebene. Z bezieht sich auf den PALM-Modellnullpunkt und hat hier keinen ausgewiesenen geodätischen Höhenbezug. Es wird nicht zwischen Gitterpositionen interpoliert.

Fehlende Werte bleiben **kein Wert**; eine echte Null wird als 0 angezeigt. Temperaturunterschiede stehen in K, absolute Temperaturen in °C bzw. der Einheit der gewählten Größe. Die Kopie nennt bei Vergleichen die Richtung der Differenz. Hover und Rechtsklick verwenden ausschließlich bereits geladene Daten und lösen keine neue Feldabfrage aus. Falls die Zwischenablage im Browser gesperrt ist, bleibt der Text unter der Karte zum Markieren und Kopieren stehen.

<a id="docs-web-de-anleitung--räumliche-schnitte-forschung"></a>

### Räumliche Schnitte (Forschung)

Unter „Ausgewählte Simulation“ steht in der Stufe Forschung oberhalb von Tagesgang und Karten der Bereich **Räumlicher Schnitt**. Er ist anfangs eingeklappt; ein Klick auf die Überschrift öffnet Auswahl und Schnittgrafik. Geschlossen werden keine Schnittfelder geladen. Es liest ausschließlich fertige LES-Fälle mit Abschlussmarker `FERTIG` und passenden 3D-Dateien. Laufende, abgebrochene und Oberflächenläufe werden dafür nicht geöffnet. Bei älteren Fällen ohne gespeicherte Volumenfelder nennt das Panel die fehlende Ausgabe; die bisherigen Karten bleiben verfügbar. Graue Auswahlfelder werden durch einen konkreten Hinweis erklärt: fehlender Abschlussstatus, Oberflächenmodus, nicht geladenes Schnittmodul oder ungeeignete beziehungsweise fehlende Daten. Die Auswahl kommt aus den tatsächlich gespeicherten numerischen Volumenfeldern mit Zeit- und X/Y/Z-Koordinaten. Auch eine Datei mit ausschließlich Boden- oder Pflanzenfeldern ist auswertbar, sofern die jeweiligen Koordinaten vorliegen. Flächen-, Profil- und Zeitreihendateien sind keine Volumenfelder und werden nicht als solche umgedeutet.

- **Größe:** alle gespeicherten Volumenfelder, gruppiert nach Luft/Strömung, Boden, Pflanzen, Strahlung und Gebäudeflächen im Raster. Dazu zählen etwa Druck, Turbulenzenergie, Bodenfeuchte, Transpiration und Strahlungsanteile. Weitere PALM-Größen bleiben mit ihrem gespeicherten Namen und ihrer Einheit zugänglich. Temperaturfelder in Kelvin werden für die bekannten Temperaturgrößen in °C angezeigt, Feuchte q in g/kg. U und V folgen den Modellachsen, bei gedrehten Gebieten nicht den geografischen Ost-/Nordrichtungen. Es wird kein zusätzlicher Komfortindex daraus berechnet.
- **Schnitt:** XY hält die Höhe Z fest, XZ die Position Y, YZ die Position X.
- **Position:** ausschließlich gespeicherte Koordinaten. X/Y beziehen sich auf den Kernursprung, Z auf den PALM-Modellnullpunkt. Z ist keine geländefolgende Höhe über Grund. Bei Bodenfeldern bezeichnet negatives Z dagegen die Tiefe unter der örtlichen Bodenoberfläche; der Hinweis nennt diesen Bezug ausdrücklich. Absteigend gespeicherte Bodentiefen bleiben ihren Werten korrekt zugeordnet. Pflanzenfelder verwenden ihre eigene gespeicherte Höhenachse. Es gibt keine feste Höhenbegrenzung.
- **Zeit und Mittel:** der bestehende Zeitregler und Mittelwertschalter gelten weiter. Fehlt ein Feld in der gemittelten Datei, bleiben seine vorhandenen Momentanwerte auswählbar und werden ausdrücklich als solche bezeichnet. Das betrifft insbesondere statische Blatt- und Astflächen. Der Zeitabgleich verwendet das bereits für Ergebnisvergleiche geltende Fenster von 0,26 Stunden; der tatsächlich verwendete Zeitpunkt steht am Schnitt. Fehlende Zeitpunkte werden gemeldet.

Der Hinweis nennt die Zahl der verfügbaren Volumenfelder und die beim Bau gewählte Ausgabestufe. `standard` und `all` sind unterschiedliche Speicherumfänge. Eine spätere Erweiterung der Anzeige erschließt vorhandene Daten; sie ergänzt keine damals nicht angeforderten Felder. Für zusätzliche Felder aus `all` braucht ein neuer Lauf ein entsprechend vorbereitetes Fallrezept.

Die Achsen verwenden die tatsächlichen Koordinaten und Höhenabstände. Farben verwenden das 2.–98. Perzentil des Schnitts; Grau bezeichnet fehlende Werte, etwa Gebäude oder Gelände. Es gibt keine räumliche Interpolation. U/V/W bleiben auf den jeweils versetzten Originalgittern; ihre auswählbaren Positionen können sich deshalb unterscheiden. Zellgrenzen zur Darstellung liegen zwischen den gespeicherten Koordinaten; außerhalb der Daten wird nicht ergänzt. Bei XZ/YZ erscheint auf der Karte eine gestrichelte Schnittlinie, sofern Zellweite, Rasterform und Drehung mit dem aktuellen Standort übereinstimmen. Die Linie ersetzt keine Prüfung, ob sich das Basismodell seit der Simulation verändert hat.

**Schnittlinie ziehen.** Im Info-Werkzeug lässt sich die blaue Linie auf der linken Karte greifen und quer zu ihrer Richtung verschieben. Die Position rastet auf den gespeicherten Gitterpunkten der ausgewählten Größe ein und wird im Positionsfeld mitgeführt. Der neue Schnitt lädt erst beim Loslassen. Escape oder ein abgebrochener Zeigerzug stellt die vorige Position wieder her. Umschalt + Ziehen verschiebt weiterhin die Karte. Bei aktiver Objekt- oder Maßnahmenbearbeitung übernimmt die Schnittlinie keine Zeigeraktionen; die Positionsauswahl bleibt verfügbar.

**Vegetation anzeigen.** Der Schalter überlagert vertikale Schnitte mit grünen Blattflächenkonturen und braun gestrichelten Astflächenkonturen samt dezenter Füllung. Gezeigt werden die positiven gespeicherten Dichten `pcm_lad` und `pcm_bad` in den tatsächlich geschnittenen Pflanzenzellen. Sie behalten ihr eigenes Höhenraster; bei versetzten Luftgittern wird die geschnittene Pflanzenzelle verwendet, ohne Dichten zu interpolieren. Die Ablesung nennt die vorhandene Blatt-/Astflächendichte. Die Legende weist Mittelungsart und Zeitpunkt dieser Felder getrennt vom Ergebnisfeld aus. Eine grüne Linie am Gelände markiert Bodenbewuchs aus `vegetation_type`, `surface_fraction` und `zt` des eingefrorenen INPUT-Static. Unbewachsener Boden (Typ 1), Gebäude und natürliche Flächen ohne positiven Flächenanteil erhalten diese Linie nicht. Aus dem Oberflächentyp wird keine Wuchshöhe abgeleitet. Fehlende Vegetationsdaten werden gemeldet und nicht ergänzt. Für horizontale Schnitte und Bodenfelder unter der örtlichen Bodenoberfläche ist der Schalter deaktiviert.

Aktive Änderungen laden den betreffenden Schnitt; die periodische Statusabfrage liest keine 3D-Felder nach. „Neu laden“ aktualisiert auch den Schnitt. Das Panel bleibt in der einfachen Darstellung verborgen; die Profilfreigabe „Weitere PALM-Ausgaben“ gilt auch an der API.

**Gespeicherter Umfang neuer Fälle.** Der Fallbau fordert die Ausgaben gemäß Rechenart und Ausgabestufe an. Nach einem erfolgreichen Lauf schneidet der Abarbeiter Gitterausgaben auf den Auswertekern mit einem schmalen Rahmen zu. Der Rahmen umfasst mindestens eine Zelle und bei feinerem Gitter bis zu 10 m. Atmosphärische Volumenausgaben werden standardmäßig bis zur Geländehöhendifferenz plus dem Dreifachen von h_max aufbewahrt. Boden- und Kronenachsen haben andere Aufgaben und bleiben davon ausgenommen.

Beim Standardfall **Experte** bleibt die volle gespeicherte Höhe erhalten. Die Forschungseinstellung **Volle Rechendomain behalten** erhält die gesamte Rechendomain einschließlich voller Höhe. Diese Entscheidung muss im Rezept vor dem Lauf feststehen. Das Ausgabemanifest verzeichnet die Ausschnitte. Wenn die Nachbearbeitung fehlschlägt, können ungeschnittene Dateien zurückbleiben. Die Schnittanzeige bietet die tatsächlich vorhandenen Koordinaten an.

Die gespeicherten Schnitte decken somit den jeweils aufbewahrten Bereich ab. Für die spätere Auswertung solltest du vor dem Lauf prüfen, welche Höhen und Umgebung du brauchst. [Ausgabe und Nachbearbeitung](belege/docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)

<a id="docs-web-de-anleitung--laden-und-vergleichen"></a>

### Laden und Vergleichen

**Zeitbezug beim Vergleich.** Ein Vergleich nimmt die zeitlich nächste Ausgabe des zweiten Laufs. Liegt sie mehr als 0,26 Stunden (rund 15 Minuten) von der gewählten Ortszeit entfernt, meldet KlimaCheck, dass dieser Lauf zu der Zeit keine Ausgabe hat. Wähle beide Läufe mit derselben Ausgabezeit und nenne beim Festhalten eines Unterschieds Größe, Ort, Uhrzeit und beide Läufe.

Aktive Änderungen an Simulation, Vergleichspartner, Uhrzeit, Reiter und Darstellungsoptionen laden die Ansicht automatisch. Zum Aktualisieren einer unveränderten Auswahl gibt es **Neu laden**, bei „Ausgewählte Simulation“ oben bei der Simulationsauswahl. Die periodische Statusaktualisierung baut die Ergebnisse nicht neu auf. Bei einer fehlgeschlagenen Statusabfrage bleibt die vorhandene Auswahl erhalten. Lange Texte in geschlossenen Auswahllisten werden auf die Panelbreite begrenzt. Fehlt in einem Vergleich die Ausgabe zur gewählten Uhrzeit, bleibt die Analyse- beziehungsweise Variantenüberschrift mit einem Hinweis und dem letzten verfügbaren Zeitpunkt stehen. Bei einem laufenden Fall heißt dies gegebenenfalls „noch nicht verfügbar“. Die Auswahl springt deshalb nicht auf eine andere Uhrzeit; fehlende Zeitpunkte werden nicht als fehlende Größen behandelt.

**Simulationen vergleichen:** A ist die oben gewählte Simulation, B wird im Reiter gewählt (etwa LES gegen Oberflächenmodus, zwei Wetterlagen, zwei Puffer). Für verfügbare und freigegebene Größen des Katalogs (Gruppen ankreuzbar; „Mittel“ wählt Zeitmittel, wo es sie gibt) stehen je Zeile A, B und A − B zur gleichen Ortszeit, A und B mit derselben Farbskala. Die Tabelle darüber nennt je Größe Mittel A, Mittel B, A − B mit 5.–95. Perzentil und bei UTCI den Flächenanteil mit starker Wärmebelastung (ab 32 °C). Der Hinweis nennt, worin sich die Läufe außer den Maßnahmen unterscheiden (Modus, Wetter, Gitter). Ein anderer Szenarioname allein löst keine Warnung aus: Ist gegen Maßnahme ist der beabsichtigte Vergleich. Der Tagesgang zeigt in diesem Reiter B gestrichelt. Warnungen erscheinen dunkelrot mit Warnsymbol; normale Angaben zu A, B und Uhrzeit bleiben ohne Warnformat. Hat B keine Mittelwerte, verwendet die Anzeige die bereits vorhandene Backendzuordnung zum entsprechenden Momentanwert, beispielsweise `utci_av` → `utci` und `bio_mrt_av` → `bio_mrt`. Die B-Karte ist dann als „Momentanwert“ beschriftet; der Tagesgang nennt den abweichenden Zeitbezug ebenfalls. Tatsächlich fehlende Größen wie PT im Oberflächenmodus werden nicht ersetzt. Die Karten und Tabellenzeilen folgen der Gruppenwahl: Komfort, Strahlung, Oberfläche, Luft, Energiebilanz. Dieselbe Reihenfolge gilt für die zusätzlichen Expertenkarten unter „Ausgewählte Simulation“. Innerhalb einer Gruppe bleibt die bisherige Größenreihenfolge erhalten.

**Für QGIS exportieren** exportiert verfügbare Größen aus dem KlimaCheck-Größenkatalog als GeoTIFF im gespeicherten Koordinatensystem des Falls, ein Band je Ausgabezeit (Bandname = Ortszeit), dazu je Raster eine QML-Datei mit der festen Farbskala (QGIS lädt sie beim Hinzufügen der Ebene). Mit Vergleich des aktuellen Reiters (Basis bei „Maßnahmen vergleichen“, B bei „Simulationen vergleichen“) zusätzlich `<größe>_minus_vergleich.tif`. Messpunkte und Flächen kommen als `messpunkte.gpkg`, ihre Tagesgänge als `tagesgang.csv`; `README.txt` beschreibt den Inhalt. Der Webexport enthält alle verfügbaren Kataloggrößen und Ausgabezeiten; Zeitregler und Gruppenwahl begrenzen ihn nicht. PALM-Originalfelder und räumliche Volumenschnitte gehören nicht zu diesem Rasterexport. Für die vorhandenen NetCDF-Dateien dient das Rohpaket unter **Herunterladen**. Die Lage kommt aus dem gespeicherten Fall, auch bei verfeinertem Gitter; fehlt sie, meldet der Export den Grund. Die Bandnamen nennen die Ortszeit mit dem festen Versatz des Laufs zu UTC, bei Θ und Wind auch die Höhe wie in der Karte (Differenzraster: beide Höhen, wenn sie verschieden sind). Der Export liegt unter `KC_DATEN/exporte/` und wird als ZIP heruntergeladen. Ohne Oberfläche: `python3 -m klimacheck_web.export <fall> [--vergleich <fall>]` oder für ein ganzes Projekt `site/projekt.sh <projekt> export` (Fälle nach `<projekt>/export/<fall>/`, Varianten gegen Basis nach `<projekt>/export/<variante>_gegen_ist_<klima>_<rechnung>/`).

**Laufbericht** (Kommandozeile): `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>` schreibt einmalig `<fall>_bericht.html` mit Inhaltsverzeichnis, Steckbrief, PALM-Anpassungen, **Eingaben und Herkunft** (Standortpaket mit Herkunft, Warnungen und Korrekturen des Paketbaus; Wetter mit `HERKUNFT.md` der Messreihe), **Materialgrundlagen** (Boden- und Gebäudesätze des Pakets im Stand des Laufs mit Herkunft und Werten; Katalogmaterialien der Maßnahmen mit PALM-Werten), Szenario, Antrieb, Kennzahlen im Untersuchungsgebiet, **Ausgaben** (was in Ablage, Analysepaket und Rohpaket liegt) und Prüfsummen, dazu JSON und `.sha256` (`web/klimacheck_web/laufmappe.py`). Der Stand des Pakets: ab 22.11.2026 die Kopie `<fall>_paketstand/` aus dem Fallbau, sonst der Paketstand mit der Prüfsumme aus dem Fallrezept, sonst der zur Bauzeit gültige (aktuelles Paket oder erste `.sicherung` danach); ohne Beleg steht „nicht mehr belegbar“. Für ältere Läufe schreibt `… -m klimacheck_web.bericht <fall>|alle --fassung2` eine zweite Fassung `<fall>_bericht_v2.*` daneben (die erste bleibt unverändert) und legt sie in die Ablage, falls der Lauf dort schon liegt. Der Knopf „Bericht“ zeigt dann die zweite Fassung. `… -m klimacheck_web.bericht <basislauf> --vergleich <szenariolauf>` schreibt den Vergleich **Basislauf − Szenariolauf** (*Base run − Scenario run*) als `.de.html`, `.en.html`, `.json` und `.sha256` in `vergleich/` des Basislaufs; unter **Simulationen vergleichen** erzeugt und öffnet der Knopf **Vergleichsbericht** denselben Bericht für A und B direkt im Browser. Positive Temperaturdifferenzen bedeuten Abkühlung im Szenariolauf. Die Tabelle paart die Ausgaben nach Ortszeit und zeigt beide Ortszeiten; Ausgaben ohne Partner nennt der Bericht ohne Kennzahlen. Vor dem Vergleich werden Rasterform, gespeichertes Koordinatensystem und affine Transformation des Auswertekerns geprüft. Der Vergleichsbericht setzt für beide Läufe einen passenden Raumbezug voraus.

**Maßnahmen vergleichen** zeigt für jede ausgewählte Variante die Differenz **Variante − Basis**. Wähle die Basis ausdrücklich, besonders wenn ein bestätigter Bestandsstand ein eigenes Szenario ist. Die Vorauswahl sucht einen passenden Ist-Lauf und markiert Varianten mit gleicher Rechenart und gleichem Wetter. Prüfe zusätzlich Datum, Zeitfenster, räumlichen Bezug, Gitter, Ausgabezeiten und sonstige Rechenparameter. Die Vorauswahl prüft diese Vergleichsbedingungen nur teilweise.

Für alle gezeigten Varianten gilt dieselbe Farbskala. Bei Temperaturen bedeutet Blau eine Abnahme und Rot eine Zunahme gegenüber der Basis. Unter dem Szenarionamen steht gegebenenfalls das Lernziel. Fehlt für eine Variante die gewählte Größe oder Ausgabezeit, erscheint ein Hinweis.

**Ansicht als Link.** **Link kopieren** sichert Projekt, Szenario, gewählten Lauf, Ergebnisreiter, Vergleichspartner, Uhrzeit und Darstellungsoptionen in der Browseradresse. Wer ihn öffnet, braucht einen Zugang zu derselben Instanz mit den erforderlichen Freigaben. Messpunkte sind lokal im Browser gespeichert.

**Energiebilanz der Oberfläche:** Im Tagesgang steht unter den Größen „Energiebilanz der Oberfläche“. Sie zeigt am ersten Messpunkt Strahlungsbilanz, fühlbaren und latenten Wärmestrom und Bodenwärmestrom über den Tag (PALM `rad_net*`, `shf*`, `qsws*`, `ghf*` in W/m², Vorzeichen wie PALM sie ausgibt). Daran sieht man, warum eine Fläche heiß wird: wohin die eingestrahlte Energie geht. Der Bodenwärmestrom gehört zu Boden- und Belagsflächen im Landoberflächenmodell. Dach- und Wandflächen haben eigene Gebäudefelder. Die Anzeige setzt die entsprechende Ausgabe voraus.

**Bodentemperatur nach Tiefe:** Im Tagesgang unter „Zusammen“. Sie zeigt unter dem ersten Messpunkt die Temperatur im Boden bzw. Belag von der Oberfläche bis knapp 3 m (PALM-Bodenschichten, Schichtmitten 0,5 cm bis 2 m), je Ausgabezeit eine Linie, früh blau bis spät rot, schwarz die Uhrzeit des Zeitreglers, gestrichelt der gewählte Vergleich. Die Tiefe ist im Wurzelmaßstab gezeichnet, damit die dünnen oberen Schichten lesbar sind. Daran sieht man, wie weit die Tageswärme eindringt, etwa unter Tartan gegen Rasen. Werte gibt es nur auf Flächen des Landoberflächenmodells (Boden, Rasen, Pflaster, Sportbeläge), nicht auf Dächern, Wänden und Wasser. Quelle ist die 3D-Ausgabe `t_soil` (`land_surface_model_mod.f90`, `lsm_data_output_3d`), sofern der jeweilige Fall sie enthält. Die LES-Ausgabestufe **all** fordert zusätzlich die Wandtemperatur für jede Wandschicht und Richtung an, beispielsweise `usm_t_wall_2_south`. Diese Gebäudefelder gehören zur erweiterten Ausgabe. Das Diagramm **Bodentemperatur nach Tiefe** zeigt weiterhin die Bodenschichten aus `t_soil`. - **Gefühlte Hitze (UTCI)** in den Farben der UTCI-Wärmebelastungsklassen (keine Wärmebelastung unter 26 °C, mäßig ab 26 °C, stark ab 32 °C, sehr stark ab 38 °C, extrem ab 46 °C; Klassen nach [Bröde et al. 2012](#lit_broede2012)) mit dem Flächenanteil jeder Klasse. Wahlweise die gefühlte Temperatur PT aus PALM (nur LES). PET wird nicht berechnet. - **Strahlung auf den Körper (T_mrt)** und **Oberflächentemperatur** mit Farbskala und Mittel.

Jede weitere Ausgabe (Θ, Wind, Flüsse, PALM-BIO-UTCI …) steht unter den drei Ergebniskarten in aufklappbaren Gruppen, mit den verfügbaren Kronenumrissen. Θ und Wind tragen die Höhe der zur gewählten Zeit verwendeten Ausgabe (1,5 m nur bei 1 m Schichtdicke). Wind als Zeitmittel ist der Betrag des mittleren Windvektors. PALM-BIO-Größen (bio_utci, bio_utci_av, bio_perct) sind als „PALM-BIO, fehlerhafte Eingangswerte“ gekennzeichnet: PALM-BIO nimmt den Wind als Summe der Komponentenbeträge, die Lufttemperatur ohne Luftdruck und Luft und Wind eine Zelle unter der Strahlungstemperatur; die Werte dienen nur zum Vergleich.

**Messpunkte:** Klick in eine Ergebniskarte setzt einen Messpunkt (P1, P2 …), Ziehen eine Fläche (F1 …, Mittelwert der Zellen). Bis zu acht; sie bleiben für den Standort im Browser gespeichert, als Koordinaten im Gelände, und gelten für jede Simulation, auch bei feinerem Gitter. Liegt ein Punkt außerhalb einer Simulation, steht dort „außerhalb dieses Laufs“. Unter **Tagesgang** siehst du den zeitlichen Verlauf für die gewählte Größe. Das Feld ist ohne Messpunkte anfangs eingeklappt und öffnet sich beim ersten Punkt oder beim Aufziehen einer ersten Fläche. Die Punkte sind in allen Ergebniskarten eingezeichnet. Gibt es einen Vergleich (B, die Basis im Maßnahmenvergleich), wählt man „A und B“ (Vergleich gestrichelt) oder „Unterschied A − B“; als Grafik oder Tabelle. Im Diagramm zeigt die senkrechte Linie die gewählte Modellzeit. Ein Klick in die Grafik oder Ziehen an der Linie wählt die nächste verfügbare Ausgabezeit. Beim Loslassen lädt KlimaCheck die Karten für diese Zeit. „CSV“ lädt die Werte herunter. Läuft die gewählte Simulation noch, wachsen die Tagesgänge mit jeder neuen Ausgabe (alle 15 s geprüft).

Beim Wechsel der Simulation springt der Zeitregler auf die Ausgabe nächst 15 Uhr Ortszeit. Der Zeitregler wählt eine Uhrzeit: Jede Karte zeigt die Ausgabe ihrer Größe zu dieser Zeit. Fehlt sie, steht dort „Keine Ausgabe um hh:mm Uhr“. „Mittelwerte“ wählt die Mittel über das Ausgabeintervall statt der Momentanwerte. Die Werte sind auf den Kern (Untersuchungsgebiet) beschränkt.

| Größe                                    | Verwendete Eingänge und Grenzen                                                                                                                                                                                                                                                                                                                                                                                                |
|------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Lufttemperatur 2 m                       | PALM-Diagnose über der jeweiligen Oberfläche. In der Ergebnisansicht nur für Rechenarten mit fortgeschriebener Diagnose.                                                                                                                                                                                                                                                                                                       |
| Potenzielle Temperatur und Wind          | Bei vorhandener Maskenausgabe geländefolgend über Grund, sonst aus der passenden gespeicherten XY-Ebene. Die Lage steht in der Feldbeschriftung. Im Oberflächenmodus sind Luft und Wind vorgegeben.                                                                                                                                                                                                                            |
| UTCI aus LES                             | KlimaCheck bevorzugt geländefolgende Maskenfelder. Fehlen diese, verwendet es vorhandene 2-m-/10-m-Diagnosen, sonst die feste XY-Ebene nahe 1,5 m. Der aktuelle Leser benötigt auch bei Masken oder Diagnosen die Felder der XY-Ebene.                                                                                                                                                                                         |
| UTCI aus gemittelten Eingängen           | KlimaCheck berechnet den Index aus gemittelten meteorologischen Feldern. Das Ergebnis ist ein Index dieser Eingänge. Eine zeitliche Mittelung der einzelnen UTCI-Werte kann davon abweichen.                                                                                                                                                                                                                                   |
| UTCI aus Oberflächenrechnung             | Nachberechnet aus vorgegebener Luft und Feuchte, dem Strahlungsfeld und dem 10-m-Profilwind. Der Wind wird für das Polynom auf 0,5–17 m/s begrenzt.                                                                                                                                                                                                                                                                            |
| PALM-BIO-Größen und PT                   | Aus den tatsächlich vorhandenen BIO-Ausgaben des LES-Laufs. PT und UTCI verwenden verschiedene Körpermodelle.                                                                                                                                                                                                                                                                                                                  |
| Strahlungstemperatur im Oberflächenmodus | Aus dem PALM-Strahlungsmodell. Die 3D-Spaltenauswertung setzt geeignete gespeicherte MRT-Werte voraus. Fehlende Werte bleiben leer.                                                                                                                                                                                                                                                                                            |
| Direkte Sonnenstrahlung                  | Aus `rtm_rad_inswdir_up` auf Boden und Dächern.                                                                                                                                                                                                                                                                                                                                                                                |
| Direkte Sonne (%)                        | Direkte Sonnenstrahlung geteilt durch den Bezugswert des Gebiets zur selben Ausgabezeit. Bei zugeschnittenen Läufen kommt der vorher gesicherte Bezugswert aus dem Manifest.                                                                                                                                                                                                                                                   |
| Sonnenstunden                            | Die Karte zählt nur den Anteil eines Ausgabeintervalls innerhalb der letzten 24 Stunden. Gezählt wird bei mindestens 3° Sonnenhöhe und über 120 W/m² direkter Normalstrahlung. Fehlende Ausgaben verlängern die nächste Sonnenscheindauer bei bekanntem Ausgabetakt nicht. Der Tagesgang zeigt die laufende Summe aller Ausgaben. Der QGIS-Export liefert die Kartensumme als einzelnes Rasterband mit `time_aggregation=sum`. |

Für UTCI begrenzt KlimaCheck den 10-m-Wind auf den Bereich des verwendeten Polynoms. Ungültige oder fehlende übrige Eingänge können zu leeren Werten führen. Der Rechenweg ist in [der Komfortauswertung](belege/core/klimacheck_core/komfort.py) und [der Ergebnisaufbereitung](belege/web/klimacheck_web/ergebnisse.py) festgelegt. Die Quellen des UTCI-Verfahrens stehen unter [Bröde et al. 2012](#lit_broede2012) und [Tartarini und Schiavon 2020](#lit_tartarini2020).

**Vergleich und Zeitbezug.** Karten vergleichen die gewählte Ausgabe mit einer Ausgabe des Partners zur passenden Modellortszeit. Der Abgleich erlaubt eine Abweichung bis 0,26 Stunden. Fehlt im Partner der Zeitmittelwert, kann der entsprechende Momentanwert verwendet werden. Die Anzeige nennt diesen Wechsel des Zeitbezugs. Fehlende Größen und unpassende Raster werden gemeldet.

Unter **Maßnahmen vergleichen** ist die Kartenrichtung Variante − Basis. Unter **Simulationen vergleichen** und im zugehörigen Vergleichsbericht gilt A − B. Wählst du dort den Bestand als A und die Maßnahme als B, steht eine Abkühlung durch die Maßnahme positiv. Der Bericht paart die Ausgaben nach Ortszeit wie die Karten, höchstens 936 Sekunden auseinander, und nennt beide Ortszeiten. Ausgaben ohne Partner nennt er mit Uhrzeit, aber ohne Kennzahlen. Rechnen die Läufe verschiedene Tage, etwa heute gegen ein Testreferenzjahr, nennen Karte, Tagesgang, Bericht und QGIS-Export beide Tage; der Vergleich bleibt möglich.

LES-Momentanwerte können durch Turbulenz schwanken. Für den Vergleich eignen sich Flächenmittel und passende gemittelte Eingänge. Die Auswertung einer Differenz setzt vergleichbare Wetter-, Modell- und Ausgabevorgaben voraus.

<a id="docs-web-de-anleitung--größen-in-der-ergebnisansicht"></a>

### Größen in der Ergebnisansicht

**Erklärung mit Grafik:** Der Knopf **i** neben der Größe im Tagesgang, bei „Maßnahmen vergleichen“ sowie in den drei Kartentiteln öffnet ein Fenster: was die gewählte Größe ist, wovon sie abhängt, mit einer Schemazeichnung (keine Modellergebnisse). Dieselben Texte stehen am Ende dieser Hilfe unter „Größen erklärt“; Quelle ist `web/klimacheck_web/groessen.json` (`themen`), die Grafiken liegen in `web/klimacheck_web/static/groessen/`.

Die Auswahl der Größe im Tagesgang und die weiteren Ausgaben sind nach Gruppen geordnet: Komfort, Strahlung, Oberfläche, Luft und Energiebilanz. Zeigt der Mauszeiger auf eine Größe, erklärt ein kurzer Text in einfachen Worten, was sie bedeutet; nach der Wahl steht er im Tooltip der Liste. Gruppen, Einheiten, Skalen und Erklärungen stehen in `web/klimacheck_web/groessen.json`.

Die Ergebnisansicht blendet „Lufttemperatur 2 m“ im Oberflächenmodus aus. PALMs 2-m- und 10-m-Diagnosen bleiben im Vorlauf auf dem Anfangsprofil (siehe [Methode, Ausgabe (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--anfang)); in der Rohausgabe sind sie so beschriftet.

Bei passendem Fall und Profil verfügbar sind T_mrt, UTCI, Wind und **Lufttemperatur 2 m** (PALM `ta_2m*`: Temperatur 2 m über der jeweiligen Oberfläche, mit dem Druck dieser Höhe) und Oberflächentemperatur. In der Stufe Forschung zusätzlich die potentielle Temperatur Θ. **PALM-Originalfelder** zeigt die dafür unterstützten XY- und Maskenfelder in ihrer gespeicherten Einheit. Die Luftvolumenfelder theta, q, u, v und w werden separat unter **Räumlicher Schnitt** ausgewertet. Die Bezeichnung nennt Lage und Zeitbezug:

| Zusatz                                       | Bedeutung                                                                                                                           |
|----------------------------------------------|-------------------------------------------------------------------------------------------------------------------------------------|
| „Ebene x m über dem tiefsten Punkt“          | waagerechter Schnitt in fester Höhe über dem tiefsten Punkt des Gebiets; über höherem Gelände liegt die Ebene im Boden und ist leer |
| „n. Gitterebene über Grund (geländefolgend)“ | Maskenausgabe der LES, folgt dem Gelände (1. Ebene = 0,5 m, 2. = 1,5 m bei 1 m Gitter)                                              |
| „an der Oberfläche bzw. 2 m/10 m über Grund“ | PALM-Größen mit `*`: ein Wert je Säule, an der Oberfläche (z. B. `tsurf*`) oder als Diagnose 2 m bzw. 10 m über ihr                 |
| „Momentanwert“                               | Wert genau zum Ausgabezeitpunkt (turbulent, unruhig)                                                                                |
| „Mittel über das Ausgabeintervall“           | Mittel über das Ausgabeintervall vor dem Ausgabezeitpunkt (ruhiger, für Vergleiche besser)                                          |

Für Wasserflächen ermittelt der Fallbau die Wassertemperatur aus der eigenen Falleingabe, einem verfügbaren Tagesmittel des Wassersensors der Messreihe, dem Wetterprofil oder dem Standortwert, in dieser Reihenfolge. Fehlt jeder dieser Werte, verwendet er eine ausdrücklich dokumentierte Jahreszeitenannahme. Die Wassertemperatur wird im Fall festgehalten.

<a id="docs-web-de-anleitung--logs-und-protokoll"></a>

## 11. Logs und Protokoll

Bei einem abgebrochenen Fall zeigt **Warum?** die verfügbare Fehlermeldung oder den relevanten Ausschnitt aus dem Log. Wenn dein Profil die Diagnose erlaubt, öffnet **Log** den Ausschnitt in **Simulation planen → Logs**. Dort kannst du die Anzeige aktualisieren und die vorhandene Datei herunterladen. Das direkte Öffnen im Editor ist nur in zugelassenen lokalen Sitzungen ohne angemeldetes Zugangskonto vorgesehen. Mit Zugangskonto wird die Datei auch am Server heruntergeladen. KlimaCheck speichert seine eigenen Meldungen in der Sprache, in der der Vorgang begonnen hat. PALM und PALM-meteo schreiben ihre Logs selbst.

Das Aktionsprotokoll nennt Vorgänge am Standort mit UTC-Zeit und den gespeicherten Angaben. Es ersetzt die ausführlichen Bau- und PALM-Logs nicht.

Projektübergreifende Protokolle und Warteschlangensteuerung findest du in der [Admin-Hilfe (Band 2)](band2.de.md#docs-web-de-adminhilfe--pipelineübersicht-im-adminbereich).

<a id="docs-web-de-anleitung--schaltflächen"></a>

## 12. Schaltflächen

| Bereich                        | Schaltfläche                                                                                                                                      | Wirkung                                                                                                                              |
|--------------------------------|---------------------------------------------------------------------------------------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------------------------------------|
| Untersuchungsgebiet            | Standort, Szenario                                                                                                                                | Standortpaket bzw. Szenario laden (`ist` = Ist-Zustand)                                                                              |
| Meine Arbeit                   | Als eigenes Projekt kopieren                                                                                                                      | Projekt aus einer erlaubten Vorlage anlegen                                                                                          |
| Werkzeugzeile                  | Lernpfad öffnen                                                                                                                                   | Zugewiesene Aufgabe öffnen                                                                                                           |
| Kopf                           | Fall planen                                                                                                                                       | zum Fallformular in Simulation planen springen                                                                                       |
| Kopf                           | Stufe                                                                                                                                             | Einfach, Unterricht oder Forschung wählen; nur mit mehr als einer erlaubten Stufe                                                    |
| Jede Spalte                    | einklappen / Griff am Rand                                                                                                                        | Spalte an den Rand klappen bzw. wieder aufklappen                                                                                    |
| Kopf                           | Hilfe                                                                                                                                             | diese Seite                                                                                                                          |
| Kopf                           | Abmelden / Zugang wechseln                                                                                                                        | Zugang dieses Browsers beenden; Projekte und Simulationen bleiben erhalten                                                           |
| Kopf                           | Neuigkeiten                                                                                                                                       | Neuigkeit der Administration lesen (nur wenn eine vorliegt)                                                                          |
| Untersuchungsgebiet            | \+ Projekt                                                                                                                                        | neues Projekt am Standort des gewählten Projekts anlegen (eigene Varianten, Fälle, Ergebnisse)                                       |
| Modellbau                      | Bestand kartieren, Bestand prüfen                                                                                                                 | Werkzeuge zum Kartieren öffnen bzw. Modellstand und Ist-Bestätigung prüfen                                                           |
| Modellbau                      | Ausgewähltem Objekt zuweisen                                                                                                                      | das in der Quellkarte gewählte Objekt (Punkt als Baum, Fläche als Belag) mit seiner Quelle als Maßnahme ins Szenario übernehmen      |
| Szenario                       | Beschreibung speichern                                                                                                                            | Beschreibung und Lernziel in der Szenariodatei ablegen                                                                               |
| Szenario                       | Eigene Versionen laden                                                                                                                            | gespeicherte Stände der Variante zur Auswahl laden, um einen davon zu kopieren                                                       |
| Simulation                     | Planen, Logs                                                                                                                                      | Reiter der Simulationsplanung bzw. der Logs                                                                                          |
| Wetter                         | Als Profil speichern                                                                                                                              | Wetterfelder als eigenes Profil speichern (`heisser_tag` bleibt fest)                                                                |
| Logs                           | Im Editor öffnen                                                                                                                                  | Log in einer zugelassenen lokalen Sitzung ohne Zugangskonto im Standardeditor öffnen; sonst Herunterladen                            |
| Lernpfad                       | Ort auf der Karte ansehen, Baum als Maßnahme setzen, Fläche entsiegeln, Vorhandene Ergebnisse vergleichen, Fall planen, Messung und Modell öffnen | Kartenaktionen eines Lernpfadschritts (Abschnitt 9)                                                                                  |
| Untersuchungsgebiet            | Ansicht                                                                                                                                           | Material, Bodenprofile, Herkunft, offene Belagszuweisungen oder Gebäudehöhe (nur Eingaben)                                           |
| Untersuchungsgebiet            | +, −, Ganz (Strg + Mausrad)                                                                                                                       | Karte vergrößern, verkleinern, ganzes Gebiet                                                                                         |
| Ergebniskarten                 | −, +, ⟲, ⤢                                                                                                                                        | vergrößern, verkleinern, ganze Karte; ⤢ eigenes Fenster (verschieben, Größe ziehen, Esc schließt)                                    |
| Untersuchungsgebiet            | Luftbild, Deckkraft, Overlay wählen                                                                                                               | Luftbild einblenden oder ein georeferenziertes GeoTIFF als Zeichenvorlage auswählen und hochladen                                    |
| Szenario                       | Anlegen                                                                                                                                           | neues Szenario als Kopie des gewählten                                                                                               |
| Szenario                       | Export / Import                                                                                                                                   | Szenario als JSON herunterladen bzw. aus JSON anlegen (geprüft)                                                                      |
| Szenario                       | Archivieren / Wiederherstellen                                                                                                                    | Variante in die Gruppe „Archiv“ verschieben oder zurückholen. Dateien und Ergebnisse bleiben erhalten.                               |
| Szenario                       | Beschreibung, Lernziel, Speichern                                                                                                                 | Text zur Variante in der Szenariodatei ablegen                                                                                       |
| Maßnahmen                      | Info                                                                                                                                              | Klick zeigt Details der Stelle                                                                                                       |
| Maßnahmen                      | Letzte Maßnahme zurücknehmen                                                                                                                      | Rückgängig (vorher im Reiter Szenario)                                                                                               |
| Maßnahmen                      | Belag / Bodenprofil                                                                                                                               | Unter **Form** Rechteck, Polygon oder Kreis wählen und die Fläche kartieren                                                          |
| Maßnahmen                      | Neubau, Abriss, Gebäude ändern                                                                                                                    | Gebäude zeichnen (Höhe, Typ, Material), abreißen, ganzes Gebäude ändern                                                              |
| Maßnahmen                      | Vegetation malen                                                                                                                                  | Baumzellen, Hecke oder entfernen im Kreis (Vegetationsstufe 1)                                                                       |
| Maßnahmen                      | Baum / Baum entfernen                                                                                                                             | Ellipsoidbaum setzen bzw. nächsten entfernen (Vegetationsstufe 2)                                                                    |
| Maßnahmen                      | PALM-Baum / PALM-Baum entfernen                                                                                                                   | Baum einer Gattung über palm_csd (Vegetationsstufe 3)                                                                                |
| Fallformular, Schritt Wetter   | Wetter, Tagesgang                                                                                                                                 | Wetterprofil wählen, Tagesgang als Grafik                                                                                            |
| Fallformular                   | Neuer Fall                                                                                                                                        | Vorlage verlassen und einen neuen Fall mit den Vorgaben beginnen                                                                     |
| Simulation                     | Als Kopie bearbeiten                                                                                                                              | gespeichertes Rezept als neuen Fall öffnen (heutiger Stand, im Rahmen der Freigaben änderbar)                                        |
| Simulation                     | Unverändert wiederholen                                                                                                                           | gespeichertes Rezept als Vorlage öffnen und als neues Rezept speichern                                                               |
| Simulation                     | Nur Eingaben bauen / Mit diesem Rezept starten                                                                                                    | angezeigtes Rezept bauen; optional in die Warteschlange einreihen                                                                    |
| Tabelle                        | Ab Sicherung weiterrechnen                                                                                                                        | gesicherte oder abgebrochene LES ab der letzten Sicherung wieder einreihen                                                           |
| Tabelle                        | Starten / Neu starten                                                                                                                             | vorbereitete oder abgebrochene Simulation von vorn starten; mit Sicherung erst nach Rückfrage                                        |
| Tabelle                        | Mit größerem Puffer neu anlegen                                                                                                                   | abgebrochene LES: Rezept mit der nächsten Stufe derselben Karte im Fallformular als neuen Fall anlegen; startet nicht                |
| Ergebnisse                     | Herunterladen                                                                                                                                     | abgelegte Ergebnisse als ZIP; Rohpaket (alle Lauf-Dateien) auf dem Server packen und als tar laden, mit Prüfsumme                    |
| Tabelle                        | Profile                                                                                                                                           | Randprofile Θ, q, Wind je Stunde als Grafik oder Tabelle                                                                             |
| Tabelle                        | Bericht                                                                                                                                           | Vorhandenen Laufbericht in einem neuen Tab öffnen                                                                                    |
| Tabelle                        | Notiz                                                                                                                                             | Zweck, Tags und Text zum Lauf nachträglich festhalten (`<fall>_notiz.md`)                                                            |
| Tabelle                        | Log (ab Unterricht mit Diagnose) / Warum?                                                                                                         | Logs zeigen / Fehlerzeilen eines Abbruchs                                                                                            |
| Tabelle                        | Archivieren / Wiederherstellen                                                                                                                    | Eigene inaktive Läufe ausblenden oder wieder in die aktive Übersicht aufnehmen                                                       |
| Logs                           | Neu laden / Herunterladen                                                                                                                         | Anzeige aktualisieren oder vorhandene Logdatei herunterladen, wenn Diagnose erlaubt ist                                              |
| Ergebnis                       | Simulation, Mittelwerte, Zeit                                                                                                                     | Simulation und Uhrzeit wählen                                                                                                        |
| Ergebnis                       | Maßnahmen vergleichen: Größe, Basis, Varianten, Neu laden                                                                                         | jede Variante als Unterschied zur gewählten Basis nebeneinander                                                                      |
| Ergebnis                       | i neben Auswahllisten und Kartentiteln                                                                                                            | Erklärung der gewählten Größe mit Grafik                                                                                             |
| Ergebnis                       | Reiter Maßnahmen vergleichen, Simulationen vergleichen, Ausgewählte Simulation                                                                    | Ansicht wählen                                                                                                                       |
| Ergebnis                       | Simulationen vergleichen: B, Gruppen, Neu laden                                                                                                   | verfügbare Größen A, B, A − B und Tabelle                                                                                            |
| Ergebnis                       | Für QGIS exportieren                                                                                                                              | GeoTIFF, QML, GeoPackage, CSV als ZIP und unter KC_DATEN/exporte                                                                     |
| Ergebnis                       | Skala, Link kopieren                                                                                                                              | feste oder datenbasierte Farbskala; Link auf die aktuelle Ansicht                                                                    |
| Maßnahmen                      | Fassade begrünen, Dach begrünen                                                                                                                   | Grünanteil an Wänden bzw. Dächern über Gebäude ziehen                                                                                |
| Ergebnis                       | Direkte Sonnenstrahlung, Direkte Sonne, Sonnenstunden                                                                                             | Verfügbare PALM-Ausgaben für Strahlung und Schatten anzeigen                                                                         |
| Fallformular, Schritt Rechnung | Puffer, Umgebung m, Transpiration                                                                                                                 | LES: Pufferkarten; RANS: Faktor · h_max; Oberfläche: fester schmaler Rand. Umgebung und Kronentranspiration nach Freigabe einstellen |
| Spalten                        | Trennlinie ziehen, Doppelklick                                                                                                                    | Spaltenbreite ändern bzw. zurücksetzen                                                                                               |
| Ergebniskarten                 | Auswahl über der ersten Karte                                                                                                                     | UTCI (KlimaCheck) oder PT (PALM, nur LES)                                                                                            |
| Ergebniskarten                 | Klick / Ziehen in eine Karte                                                                                                                      | Messpunkt bzw. Fläche setzen                                                                                                         |
| Messpunkte                     | Größe, Ansicht, CSV, Alle entfernen, ×                                                                                                            | Tagesgang wählen, als Grafik/Tabelle, herunterladen, Punkte entfernen                                                                |

<a id="docs-web-de-anleitung--probleme-lösen"></a>

## Probleme lösen

- **Projekt oder Szenario fehlt.** Prüfe, ob du mit dem richtigen Zugang angemeldet bist und ob der Eintrag unter **Archiv** steht. Die Projektadministration kann Sichtbarkeit und Bearbeitungsrechte prüfen.
- **Eine Aktion fehlt oder ist gesperrt.** Kontrolliere Zugang, Rolle im Projekt und Profil. Ein geteiltes Projekt kannst du über **Meine Arbeit** als eigenes Projekt kopieren. In einem Projekt, in dem du Mitglied bist, änderst du nur eigene Varianten; eine fremde kopierst du zuerst ([Varianten](belege/docs/web/de/anleitung.md)).
- **Der Lauf wartet oder zeigt keinen Fortschritt.** Prüfe die Statusspalte unter **Simulationen dieses Standorts**. Dort stehen der Wartegrund, soweit vorhanden, oder die aktuelle Rechenphase. Bei fehlender PALM-Meldung kann die Fortschrittsanzeige leer bleiben. Bleibt „Warte auf Ressourcenprüfung“ stehen, prüft die Administration, ob der Abarbeiter läuft. Ein geschlossener Browser stoppt den Auftrag nicht.
- **Eine Ergebnisgröße oder Ausgabezeit fehlt.** Prüfe die gewählte Simulation, Uhrzeit und Rechenart. Bei laufenden Fällen aktualisiert **Neu laden** die Ansicht auf den inzwischen verfügbaren Ausgabestand.
- **Nach einer Unterbrechung weiterrechnen.** Bietet eine LES **Ab Sicherung weiterrechnen**, verwendet dies die letzte brauchbare Sicherung. **Neu starten** beginnt von vorn und verwirft nach Bestätigung die bisherigen Ausgaben und Sicherungen. Ein größerer Puffer braucht einen neuen Fall; die alte Sicherung passt nicht zum neuen Gitter.
- **Ein räumlicher Schnitt fehlt.** Prüfe Rechenart, Abschlussstatus und gespeicherten Ausgabeumfang. Das Panel liest fertige LES-Volumenfelder. Eine Karte aus einer XY-Ausgabe ersetzt diese nicht.
- **Der Export enthält mehr Zeiten als die Karte.** Der QGIS-Knopf exportiert alle verfügbaren Kataloggrößen und Zeiten. Für Volumenfelder verwende die NetCDF-Dateien im Rohpaket.

<a id="docs-web-de-anleitung--bekannte-grenzen"></a>

## 13. Bekannte Grenzen

- Durchlässige Sonnensegel fehlen als Maßnahme. Ein undurchlässiges Schattendach ist verfügbar; seine Rasterdicke belegt keine thermische Eignung für ein dünnes Tuch.
- Die Baumbibliothek enthält nur Werte mit Literaturquelle; fehlt ein Wert, gilt die palm_csd-Vorgabe.
- Speicherbedarfe werden vor dem Start geschätzt; unerwartetes Wachstum anderer Programme kann die freie Reserve verringern. In diesem Fall werden keine weiteren Fälle zugelassen; bestehende Simulationen werden nicht automatisch beendet.
- Die Messgüte ist für den konkreten Modellaufbau und die Fragestellung nachzuweisen. Ein Idealtag, eine Messreihe oder eine aufbereitete TRY-Reihe als Antrieb allein belegt noch keine Übereinstimmung der Ergebnisse mit Messungen.
- Die Oberflächenrechnung gibt Luft und Wind vor. LES braucht eine Einlaufphase; deren Ende wird nicht je Fall bestimmt. RANS bleibt ein experimenteller kurzer Strömungsversuch (Abschnitt 8).
- Eine neue Ausgabeauswahl erschließt vorhandene Felder, ergänzt aber keine fehlenden Ausgaben eines früheren Laufs. Zuschnitt und Ausgabestufe begrenzen spätere Schnitte (Abschnitt 10).
- Die Karte folgt dem Modellgitter. Bei einem gedrehten Gitter unterscheiden sich Modellachsen und geografische Ost-/Nordrichtungen. Die Koordinatenabfrage nennt den gespeicherten Raumbezug.

<div id="science--anfang">

</div>

<a id="science--science-physikalische-grundlagen-und-zulässige-näherungen"></a>

# SCIENCE – physikalische Grundlagen und zulässige Näherungen

[English](#science--anfang)

Normative Kurzfassung: was gerechnet wird, welche Näherungen gelten und wo sie begründet sind. Ausführlich und mit Quellen: [Methode LES-Tagesgang (Band 2)](band2.de.md#docs-palm-methode-les-tagesgang--anfang), [Antrieb: Wege, Bedarf, Adapter (Band 2)](band2.de.md#docs-palm-antrieb-wege--anfang), [Begrünung (Band 2)](band2.de.md#docs-palm-begruenung--anfang), [Auswertung (Band 2)](band2.de.md#docs-auswertung-konzept--anfang). Entscheidungen: [DECISIONS.md](belege/DECISIONS.md).

<a id="science--grundsätze"></a>

## Grundsätze

- **PALM löst Strömung, Energiebilanz und Strahlung.** KlimaCheck ergänzt eigene Berechnungen für Wetterantrieb, Initialisierung, Vegetationsabbildung und Auswertung. Dazu zählen Temperatur und Feuchte mit konsistentem Druckbezug, Bodenjahreswelle, HOSTRADA-Strahlung, Kronenabbildung, UTCI und Sonnenstunden. [Eigene Verfahren und Belege (Band 2)](band2.de.md#docs-palm-eigene-physik--anfang) · [Meteodatenschnittstelle (Band 2)](band2.de.md#docs-meteo-schnittstelle--anfang).
- **Neue LES-Fälle erhalten sechs Korrekturen an PALM.** Sie betreffen drei Randwertbehandlungen, die Vektorisierung, den Filter des synthetischen Turbulenzgenerators und die Feuchtdiagnose in 2 m. Beschreibung, PALM-Fundstellen und Prüfnachweise stehen beim [GPL-Patch (Band 2)](band2.de.md#docs-palm-palm-source-corrections--anfang).
- **Wetterantrieb, Initialisierung und Auswertegeometrie bleiben getrennt.**
- **Vergleiche brauchen übereinstimmende Gitter und passende Ausgabezeiten.** Der gemeinsame h_max ist die Ausgangsgröße für die Domainhöhe. Die Auswertung prüft den tatsächlichen Rasterbezug und paart lokale Ausgabezeiten. Für die Interpretation als Maßnahmenwirkung müssen auch Antrieb und Rechenprofil passen. [Vergleichsbericht (Band 2)](band2.de.md#docs-auswertung-konzept--lauf--und-vergleichsbericht).
- **Physik nur so komplex, wie die Fragestellung es verlangt;** jede Näherung ist benannt, jede Modellanpassung je Fall sichtbar (`palm_anpassungen` in Fallangaben, Log, Bericht, Oberfläche).

<a id="zwei-rechenarten"></a>

<a id="science--rechenarten"></a>

## Rechenarten

|                                                                  | LES-Tagesgang (Hauptweg)                                                                                                                                                                                                                           | Oberflächenmodus (schnell)                                                                                                                                                               |
|------------------------------------------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| Was                                                              | gebäudeauflösende LES mit Offline-Nesting (Dirichlet an Seiten und oben, synthetische Turbulenz am Einlass), Mischungsschicht-Antrieb aus dem Temperatur- und Feuchtetagesgang ([ADR 0003](belege/docs/adr/0003-les-tagesgang-offline-nesting.md)) | PALM-Vorlauf: Oberflächen und Strahlung prognostisch, Luft und Wind vorgegeben, keine Strömung                                                                                           |
| Aussage                                                          | Modellwerte im Rahmen der Methode; örtliche Messgüte gesondert nachzuweisen                                                                                                                                                                        | bedingte Modellwerte für Oberflächen, T_mrt und daraus berechneten UTCI bei vorgegebener Luft und vorgegebenem Wind; räumliche Unterschiede fast nur aus T_mrt und Oberflächentemperatur |
| Bodennahe Diagnosen (`ta_2m`, `theta_2m`, `qv_2m`, `wspeed_10m`) | PALM-Diagnosen, soweit ausgegeben. Für den Interpolationszweig von `qv_2m` gilt die [Einschränkung bei Schichtabständen ungleich 1 m (Band 2)](band2.de.md#docs-palm-eigene-physik--auswertung).                                                   | nur Anfangsprofil, in der Oberfläche ausgeblendet                                                                                                                                        |
| Strahlung aus Messung                                            | wirkt                                                                                                                                                                                                                                              | wirkt nicht: PALM rechnet im Vorlauf bei `external` wolkenlos (hingenommen, DECISIONS 13.11.2026)                                                                                        |

Der experimentelle **RANS-Modus** verwendet `TKE-l`, periodische Seitenränder und ein logarithmisches Windprofil zur Initialisierung. Nach dem Oberflächenvorlauf folgt standardmäßig ein 15-minütiges Strömungsfenster. Der Fallbau schreibt die Profile in die PALM-Namelist. [RANS-Rechenweg (Band 2)](band2.de.md#docs-palm-experten-referenzfaelle--experimenteller-rans-rechenweg) · [Fallrezept (Band 2)](band2.de.md#spec-fallrezept--anfang).

Ein absoluter numerischer Modellwert ist keine nachgewiesene Vorhersage einer konkreten Messsituation. Im Oberflächenmodus müssen Wettervorgaben, wolkenlose Strahlung und festgehaltene Bodenfeuchte bei der Interpretation genannt werden. Auch Differenzen zwischen Varianten sind nicht allein durch ihre Bildung empirisch abgesichert. Die Klarstellung ändert keine Rechnung oder Modellannahme.

<a id="science--nicht-zulässig"></a>

## Nicht zulässig

- Bedingte Modellwerte ohne Gütenachweis als validierte reale Hitzebelastung auszugeben oder im Oberflächenmodus eine lokal prognostizierte 2-m-Lufttemperatur zu behaupten.
- Differenzen zwischen Fällen mit verschiedenem Gitter, Antrieb oder Rechenprofil als Maßnahmenwirkung zu deuten (die Oberfläche warnt bei „Simulationen vergleichen“).
- Einen bestandenen Paritäts- oder Energietest als Validierung zu bezeichnen.
- Modellanpassungen still vorzunehmen: Jede steht in den Fallangaben und im Bericht.

<div id="docs-palm-schattenkontext--anfang">

</div>

<a id="docs-palm-schattenkontext--schattenkontext-wie-weit-muss-die-umgebung-ins-modell"></a>

# Schattenkontext: wie weit muss die Umgebung ins Modell?

[English](#docs-palm-schattenkontext--anfang)

Stand 11.11.2026, zur externen Prüfung E4. **Umgesetzt in vereinfachter Form (Entscheidung 11.11.2026):** Die Umgebung wird nicht automatisch bestimmt. Beim Fallbau gibt man selbst einen Ring „Umgebung“ an (`fall_bauen.py --kontext`, ab Stufe Unterricht im Fallformular unter „Rechnung“). In diesem Ring rechnet PALM mit den Gebäuden und Flächen des Standortpakets, soweit der kartierte Rand reicht. Für die Auswertung zählt der Hofkern. Neue [Browserimporte (Band 2)](band2.de.md#docs-opendata-abruf--anfang) legen 100 m Umgebung je Seite an. Wie viel davon in die Rechnung eingeht, bestimmt „Umgebung m“. Die Tabelle unten dient als Faustregel für die Wahl; die automatische Bestimmung (Vorschlag unten) bleibt zurückgestellt.

**Geltungsbereich (Stand 22.12.2026):** Tabelle und Faustregel wurden für das frühere Auswertefenster „Sonnenhöhe über 30°“ gerechnet (Stand 11.11.2026). Der Ring wird weiter von Hand gewählt (DECISIONS 11.11.); Schatten und Sonnenstunden kommen aus der PALM-Ausgabe (DECISIONS 05.12.). Bei tiefer Sonne fehlen Schatten von Gebäuden außerhalb des Rings (siehe Problem: bei 5° Sonnenhöhe 11,4 H).

<a id="docs-palm-schattenkontext--problem"></a>

## Problem

`fall_bauen.py` schneidet das Paket auf den Kern (`dynamik_ausdehnung`) und den gewählten Umgebungsring zu. Je nach Rechenart kommt außen ein homogener Rasenpuffer hinzu. Gebäude außerhalb des Ausschnitts werfen keinen Schatten auf den Hof. Das Gebiet so groß zu machen, wie Gebäude überhaupt Schatten werfen können, ist nicht machbar: Bei 5° Sonnenhöhe ist ein Schatten 11,4-mal so lang wie das Gebäude hoch, ein 20-m-Bau reicht 230 m weit.

<a id="docs-palm-schattenkontext--ansatz-die-reichweite-folgt-aus-dem-auswertefenster"></a>

## Ansatz: die Reichweite folgt aus dem Auswertefenster

Ausgewertet wurde nur bei Sonnenhöhe über 30° (LES-Fenster bis 21.12.2026). Ein Gebäude der Höhe H im Abstand d in Richtung der Sonne beschattet den Hof nur, wenn d ≤ H / tan(Sonnenhöhe). Zerlegt nach Himmelsrichtungen, für Köln (50,94° N, 6,96° O), Sonnenstand in 5-min-Schritten (`validation/palm/schattenreichweite.py`):

| Tag   | Fenster (UTC) | Ost    | Süd    | West   | Nord   | bei H = 20 m: Ost / Süd / West |
|-------|---------------|--------|--------|--------|--------|--------------------------------|
| 21.6. | 6,9–16,3 h    | 1,68 H | 0,52 H | 1,72 H | 0,02 H | 34 / 10 / 34 m                 |
| 20.7. | 7,2–16,1 h    | 1,70 H | 0,58 H | 1,69 H | 0      | 34 / 12 / 34 m                 |
| 1.9.  | 8,1–14,9 h    | 1,55 H | 0,91 H | 1,50 H | 0      | 31 / 18 / 30 m                 |

Das Planungsskript verwendet eine Fourier-Näherung für Deklination und Zeitgleichung. Die PALM-kompatible Sonnenhöhe in `antrieb.py` lässt die Zeitgleichung dagegen weg. Die Tabelle ist daher eine eigenständige geometrische Planungshilfe, keine Wiedergabe der Sonnenposition einer konkreten PALM-Rechnung.

Die Zeiten stehen in UTC wie in der Werkzeugausgabe. Die Sommer-Ortszeit der drei Tabellentage liegt jeweils zwei Stunden später.

Für diese drei Tage und das damalige Zeitfenster erreicht die Nordkomponente am 21. Juni rund 0,02 H. An den anderen beiden Tagen bleibt sie null. Ost und West erreichen rund das 1,7-Fache der Nachbarhöhe, Süd je nach Tag 0,52 bis 0,91 H. Bei tieferer Sonne können die erforderlichen Entfernungen deutlich größer sein.

<a id="docs-palm-schattenkontext--kosten"></a>

## Kosten

Für einen Legacy-Hof von 100 × 100 m mit 20-m-Nachbarn ergeben sich aus der Julitabelle Ost/West je rund 34 m und Süd rund 12 m Schattenreichweite. Der Entwurf vom 11.11.2026 stellte beispielhaft 136 × 120 und 188 × 132 Zellen gegenüber. Diese Raster unterscheiden sich rechnerisch um rund 52 % Grundfläche. Sie sind kein Nachweis einer heutigen Gitterplanung oder einer gemessenen Laufzeitzunahme; vertikale Auflösung, Rechenart und weitere Einstellungen wirken ebenfalls auf die Kosten. Der damalige Helios-Ausschnitt (Hof + 50 m) deckt in diesem Zeitfenster im Osten und Westen Nachbarn bis etwa 29 m Höhe ab, soweit ihre Gebäude im übernommenen Paketausschnitt liegen.

<a id="docs-palm-schattenkontext--grenzen"></a>

## Grenzen

- Morgens vor dem Fenster sind die Schatten lang. Die Oberflächen kommen deshalb mit einer Wärmegeschichte ins Fenster, die den fernen Kontext nicht kennt. Im Standardvorlauf rechnet PALM die Oberflächen über 24 h; diese Abweichung wird hier nicht quantifiziert.
- Gelände (Höhenzüge) ist nicht berücksichtigt.
- Die Sonnenformeln sind Näherungen. Der [externe Prüfbericht vom 11.11.2026](belege/docs/external-review.md) nennt für `antrieb.sonnenhoehe` gegenüber NREL-SPA maximal 1,056° am
  20. Juli und 1,806° am 20. März. Die frühere Angabe „bis 1,1°“ bezog sich damit auf den Julitag, nicht auf den gesamten geprüften Jahreslauf. Eine angenommene Abweichung von 1,1° ergibt bei 30° Sonnenhöhe Reichweiten von 1,66 H bis 1,81 H statt 1,73 H, also unter 5 %. Dieser Vergleich prüft nicht die separate Sonnenformel des Planungsskripts.

<div id="spec-vergleichsbericht--anfang">

</div>

<a id="spec-vergleichsbericht--vergleichsbericht"></a>

# Vergleichsbericht

Der Aufruf `python -m klimacheck_web.bericht BASIS_LAUF --vergleich SZENARIO_LAUF` legt die Rollen fest. Der Bericht rechnet **Basislauf − Szenariolauf** (*Base run − Scenario run*). Positive Temperaturdifferenzen bedeuten niedrigere Werte (Abkühlung) im Szenariolauf. Beide HTML-Sprachfassungen und das JSON weisen die Läufe und die Rechenrichtung aus.

<a id="spec-vergleichsbericht--raumbezug"></a>

## Raumbezug

Karten-API und Vergleichsbericht prüfen dasselbe gespeicherte Kerngitter: Rasterform, Koordinatenreferenzsystem und affine Rastertransformation müssen übereinstimmen. Grundlage sind INPUT-Static und gespeicherte Kernmaske, nicht der inzwischen veränderbare Projektstand. Fehlender oder abweichender Raumbezug sperrt den Vergleichsbericht. Unterschiedliche Rechenpuffer sind zulässig, wenn der ausgewertete Kern identisch ist.

<a id="spec-vergleichsbericht--zeit-und-aussage"></a>

## Zeit und Aussage

Der Bericht paart nach Ortszeit (seit 28.12.2026, `bericht.zeitpaare`): Ortszeit einer Ausgabe ist `ortszeit_null_h + zeit_s/3600`, ohne Modulo 24, wie die Karte in `server.ergebnis`. Ein Paar entsteht nur, wenn beide Ausgaben gegenseitig die nächsten sind (bei Gleichstand die frühere) und höchstens `ergebnisse.VERGLEICHSTOLERANZ_S` (936 s) auseinanderliegen; jede Ausgabe wird höchstens einmal verwendet. Beispiel: Basis 12:00, 12:15, 12:30, 12:45 gegen Szenario 12:15, 12:30, 12:45, 13:00 ergibt drei Paare mit Abstand 0; 12:00 und 13:00 bleiben ohne Partner. Die Differenzbänder des QGIS-Exports paaren mit derselben Funktion. Jede Zeile trägt beide Indizes (`index_a`, `index_b`) und beide Modellortszeiten. Ausgaben ohne Partner bekommen keine Kennzahlen; der Bericht nennt ihre Zahl und Uhrzeiten je Größe (JSON `unterschiede.ohne_partner`). Ohne ein einziges Paar steht ein Text statt der Tabelle. Dieselbe Toleranz gilt für Karte, Tagesgang, Schnitte, QGIS-Export und die Oberfläche (`/api/groessen`, Feld `vergleichstoleranz_s`).

Rechnen die Läufe verschiedene Tage (Ortsdatum der Modellzeit 0 aus `origin_utc` und `ortszeit.utc_versatz` in `fall.json`, `ergebnisse.lauftag`), nennen Karte, Tagesgang, Vergleichsbericht und QGIS-Export beide Tage (Hinweis `day_differs`). Das ist nur ein Hinweis, keine Sperre; fehlt die Angabe, entfällt er. Eine Aussage zur Maßnahmenwirkung setzt weiter vergleichbare Rechenbedingungen voraus. Die interaktive Kartenansicht rechnet A − B in der gewählten Reihenfolge.

<a id="spec-vergleichsbericht--ablage-und-webabruf"></a>

## Ablage und Webabruf

Neue Berichte heißen `<basis>__<szenario>_vergleich.*` und liegen in `vergleich/` des Basislaufs. Aus denselben JSON-Daten werden beide HTML-Sprachfassungen (`.de.html`, `.en.html`), `.json` und `.sha256` gemeinsam erzeugt und nicht überschrieben. Der Abruf sieht den Bericht ab Veröffentlichung des Manifests. Nach einem Abbruch setzt ein erneuter Aufruf die Veröffentlichung fort. Archivierte Berichte sowie ältere `*_ist_minus_soll.*`-Dateien bleiben unverändert und weiter lesbar. Die JSON-Metadaten `comparison` nennen `base_run`, `scenario_run`, `direction` (`base_minus_scenario`) und `time_pairing` (`local_time`; Berichte vor dem 28.12.2026: `output_index`).

Unter **Simulationen vergleichen** lässt sich der Vergleichsbericht für A (Basislauf) und B (Szenariolauf) bei Bedarf erzeugen (`POST /api/lauf/vergleichsbericht`) und in der gewählten Oberflächensprache öffnen (`GET /api/lauf/vergleichsbericht`, geprüft gegen die `.sha256`-Datei). Reine Lesezugänge (Beobachter, Gäste, Admin-Ansicht als Zugang) öffnen vorhandene Vergleichsberichte ohne Schreibzugriff.

<a id="spec-vergleichsbericht--grenzen-28.12.2026"></a>

## Grenzen (28.12.2026)

Die Feuchteangabe je Lauf stammt aus `<fall>_fall.json`. Bevorzugt zeigt der Bericht `boden.feuchte_gerechnet_m3m3` an. Das sind die Werte nach der Begrenzung auf die Sättigung des dominanten Bodentyps für den Bodenstart. Bei Begrenzung nennt der Bericht auch die eingegebenen Werte. Die tatsächliche Begrenzung in PALM erfolgt je Fläche und Schicht. Fehlt die Angabe im Fall, erscheint „nicht gespeichert“ (B19). Ein eingegebenes Startprofil kann aus Messungen stammen. Die Herkunft der eingegebenen Werte lässt sich aus dieser Berichtszeile nicht ablesen. Hat einer der Läufe PALM-BIO-Ausgaben, nennt der Bericht deren fehlerhafte Eingangswerte (`comparison_report.limit.palm_bio`, B21).

<a id="groessen"></a>

## Größen und Maßnahmen erklärt

Dieselben Texte und Grafiken öffnet in der Oberfläche der Knopf **i** neben den Auswahllisten und Kartentiteln. Die Grafiken sind Schemazeichnungen, keine Modellergebnisse.

<a id="thema_utci"></a>

### Gefühlte Hitze (UTCI)

<img src="grafiken/1215f8a2bdaf32f451f6.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Gefühlte Hitze (UTCI)" />

UTCI fasst die Wirkung von Lufttemperatur, Feuchte, Wind und mittlerer Strahlungstemperatur auf ein Referenzmodell des Menschen als Temperaturwert zusammen. KlimaCheck berechnet den Index nach dem UTCI-Polynom. In der LES verwendet es vorhandene geländefolgende Felder, ersatzweise 2-m-/10-m-Diagnosen oder die feste XY-Ebene. Im Oberflächenmodus stammen Luft und Wind aus den Vorgaben. Der 10-m-Wind wird für die Berechnung auf 0,5–17 m/s begrenzt. UTCI aus gemittelten Eingängen kann vom Mittel einzelner UTCI-Werte abweichen. Die Klassen ab 26, 32, 38 und 46 °C bezeichnen zunehmenden Hitzestress. Unter 26 °C kann je nach Wert auch Kältestress vorliegen. PALM-BIO-Werte sind als eigene Größen gekennzeichnet.

Größen: `utci`, `utci_av`, `bio_utci`, `bio_utci_av`

<a id="thema_pt"></a>

### Gefühlte Temperatur PT

<img src="grafiken/1215f8a2bdaf32f451f6.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Gefühlte Temperatur PT" />

Die gefühlte Temperatur PT stammt aus dem Klima-Michel-Modell und wird von PALM berechnet, nur in LES-Läufen. Die Idee ist dieselbe wie bei UTCI (Luft, Feuchte, Wind und Strahlung auf einen Menschen), das Körpermodell ist ein anderes. PT und UTCI daher nicht gleichsetzen, sondern jeweils nur unter sich vergleichen.

Größen: `bio_perct`

<a id="thema_mrt"></a>

### Strahlung auf den Körper (T_mrt)

<img src="grafiken/01b461e7ad92d67d3d54.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Strahlung auf den Körper (T_mrt)" />

Die mittlere Strahlungstemperatur T_mrt beschreibt eine gleichmäßige Umgebung mit demselben Strahlungsaustausch wie am betrachteten Ort. Sie umfasst direkte und diffuse Sonnenstrahlung, Reflexionen und Wärmestrahlung. Im Modell können Verschattung, Oberflächen und Gebäude diesen Austausch verändern. Im Schatten können warme umgebende Flächen weiterhin zur Strahlungsbelastung beitragen. Prüfe die Änderung im berechneten Fallpaar.

Größen: `bio_mrt`, `bio_mrt_av`

<a id="thema_sonne"></a>

### Direkte Sonne, Schatten und Sonnenstunden (PALM)

<img src="grafiken/65c74b3038f5af2bd089.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Direkte Sonne, Schatten und Sonnenstunden (PALM)" />

Alle drei Größen stammen aus derselben 3D-Ausgabe rtm_rad_inswdir_up des PALM-Strahlungsmodells auf Boden und Dächern. Direkte Sonnenstrahlung (W/m²) zeigt die tatsächlich ankommende direkte Sonnenenergie: 0 W/m² im vollen Schatten hinter Gebäuden oder Gelände, abgestufte Zwischenwerte unter Baumkronen (abhängig von Blattdichte und Strahllänge) und den vollen Wert auf freien Flächen. Direkte Sonne (%) teilt diesen Wert durch die unverschattete waagerechte Fläche im selben Zeitschritt: 0 % heißt voller Schatten, 100 % volle Sonne. Sonnenstunden (h) summieren über das gerechnete Zeitfenster (höchstens einen 24-Stunden-Tag) alle Intervalle, in denen die Sonnenhöhe mindestens 3° beträgt und die direkte Strahlung senkrecht zur Sonne (Wert geteilt durch sin Sonnenhöhe) 120 W/m² nach WMO überschreitet; im Tagesgang an Messpunkten wird der kumulative Zuwachs gezeigt.

Größen: `sw_dir`, `direct_sun`, `sun_hours`

<a id="thema_oberflaeche"></a>

### Oberflächentemperatur

<img src="grafiken/325957e8f8265991e207.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Oberflächentemperatur" />

Die Temperatur der äußersten Schicht von Boden, Belag, Dach oder Wand. Sie hängt davon ab, wie viel Sonne ankommt, wie hell die Fläche ist (dunkle Flächen schlucken mehr), ob Wasser verdunsten kann und wie gut die Wärme in die Tiefe geleitet und gespeichert wird. Dunkle, trockene Beläge werden am heißesten, Rasen und feuchter Boden bleiben kühler, Wasser ändert sich am Tag kaum. Heiße Flächen wärmen die Luft darüber und strahlen auf Menschen ab.

Größen: `tsurf`

<a id="thema_luft"></a>

### Lufttemperatur

<img src="grafiken/899e0ac2f0831b44dcd2.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Lufttemperatur" />

Die Lufttemperatur in 2 m Höhe ist eine PALM-Diagnose über der jeweiligen Oberfläche. KlimaCheck blendet sie im Oberflächenmodus aus, weil der Vorlauf diese Diagnose nicht fortschreibt. Die LES berechnet Strömung und Temperaturverteilung. Potenzielle Temperatur Θ ist eine andere thermodynamische Größe. Welche Höhe und welcher Zeitbezug angezeigt werden, steht am Feld. Für die Wirkung einer Maßnahme vergleiche geeignete Läufe zur gleichen Modellortszeit.

Größen: `theta`, `ta2m`

<a id="thema_wind"></a>

### Wind

<img src="grafiken/88f366018f1150ce34a6.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Wind" />

Die Windkarte zeigt die ausgewertete Geschwindigkeit mit dem am Feld genannten Höhen- und Zeitbezug. In LES und RANS können Gebäude und Vegetation die Strömung verändern. Bei vorhandenen Maskenausgaben folgt die Auswertung dem Gelände, sonst einer gespeicherten XY-Ebene. Im Oberflächenmodus ist der dargestellte 10-m-Profilwind vorgegeben und räumlich einheitlich.

Größen: `wind`

<a id="thema_bilanz"></a>

### Energiebilanz der Oberfläche

<img src="grafiken/92e57795971576f55bd3.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Energiebilanz der Oberfläche" />

Die Oberflächenbilanz stellt Strahlungsbilanz sowie fühlbaren, latenten und Bodenwärmestrom gegenüber. Die Werte kommen aus PALM und verwenden dessen Vorzeichen. Der latente Wärmestrom hängt unter anderem von verfügbarem Wasser ab. Boden- und Belagsflächen gehören zum Landoberflächenmodell. Dach- und Wandflächen haben eigene Gebäudefelder. Fehlende Ausgaben bleiben in der Auswertung erkennbar.

Größen: `rad_net`, `shf`, `qsws`, `ghf`

<a id="thema_tiefe"></a>

### Bodentemperatur nach Tiefe

<img src="grafiken/9764c20d1e834b5d2bb7.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Bodentemperatur nach Tiefe" />

Die Temperatur im Boden bzw. Belag in Schichten bis knapp 3 m Tiefe. Tagsüber dringt die Wärme von oben ein, nachts kühlt die oberste Schicht zuerst ab. Schon wenige Dezimeter tief ist der Tagesgang klein, darunter bleibt die Temperatur fast gleich. Wie stark und wie tief sich ein Belag aufheizt, hängt von seiner Wärmeleitung und seinem Wärmespeicher ab; daran lässt sich etwa Tartan mit Rasen vergleichen.

Tagesgang, unter „Zusammen“: Bodentemperatur nach Tiefe

<a id="thema_gebaeude"></a>

### Gebäude: Höhe, Typ, Material

<img src="grafiken/80ad6a510bfb346e0478.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Gebäude: Höhe, Typ, Material" />

Gebäude wirken im Modell über ihre Geometrie, Strahlung und Oberflächeneigenschaften. LES und RANS berechnen zusätzlich die umgelenkte Strömung, die LES als zeitlichen Verlauf, RANS als Mittelwert. Der Gebäudetyp liefert PALM-Vorgaben für Wandaufbau, Fenster und Innenraum; eigene Materialsätze können Eigenschaften ersetzen. Wand- und Dachprofile lassen sich aus dem Standortpaket wählen oder über die Materialbibliothek zuweisen. „Gebäude ändern“ erfasst die über Zellkanten verbundene Gruppe, auch bei verschiedenen Höhen; eine Eckberührung genügt nicht. Eine höhere Bebauung kann das Gitter neuer Fälle ändern, gebaute Fälle behalten ihr Gitter. Abriss ersetzt Gebäudezellen durch Boden mit dem gewählten Belag.

Reiter „Maßnahmen“: Neubau, Abriss, Gebäude ändern

<a id="thema_vegetation"></a>

### Vegetation malen: Baumzellen und Hecke

<img src="grafiken/cd26fee93d4d5548c6bc.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Vegetation malen: Baumzellen und Hecke" />

Das Werkzeug malt Vegetation zellweise. Baumzellen: Blattflächendichte 1,0 m²/m³ von 40 % der Höhe bis zur Höhe; Hecke: 2,0 m²/m³ vom Boden bis zur Höhe. Beide Werte sind Annahmen ohne Messgrundlage (Legacy-Regel). Hat das Paket ein eigenes Hecken-LAD-Raster, erhalten neue und in der Höhe geänderte Hecken Werte nach Pocock et al. (2010), Klasse neue Hecke; unveränderte Zellen behalten ihren Wert. Positive eigene Hecken-LAD wird unter Erhalt des Blattflächenindex auf ganze Schichten verteilt. Diese Darstellung erzeugt keine Astflächen. Der Belag bleibt erhalten. Für Einzelbäume stehen Parameterbaum und PALM-Baum bereit. Welche Wirkung die Vegetation auf Strahlung, Luft und Wind hat, hängt auch von Rechenart und aktivierten Modulen ab.

Reiter „Maßnahmen“: Vegetation malen

<a id="thema_baum"></a>

### Parameterbaum: Krone aus Höhe, Ansatz und Radius

<img src="grafiken/7fa83092208ef1a3c10b.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Parameterbaum: Krone aus Höhe, Ansatz und Radius" />

Ein Parameterbaum wird als Rotationsellipsoid aus Höhe, Kronenansatz und Kronenradius aufgebaut. Die Dichteklasse legt die Blattflächendichte fest. Die Katalogwerte licht 0,5, mittel 1,0 und dicht 1,5 m²/m³ sind Annahmen ohne Messgrundlage. PALM verwendet die Krone im Strahlungsmodell und, bei aktivem Pflanzenmodell, für Strömungswiderstand und Transpiration. In der Oberflächenrechnung bleiben Luft und Wind vorgegeben. Prüfe die Wirkung im passenden Fallpaar.

Reiter „Maßnahmen“: Baum, Baum entfernen

<a id="thema_palmbaum"></a>

### PALM-Baum: Baum einer Gattung

<img src="grafiken/bec02a612358f298d11b.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="PALM-Baum: Baum einer Gattung" />

Ein PALM-Baum verwendet den Baumgenerator palm_csd. Gattung und eigene Maße bestimmen die Modellkrone. Fehlende Angaben ergänzt die Materialdatenbank mit hinterlegten Quellen, danach die Vorgabetabelle von palm_csd. Der Generator erzeugt Blatt- und Astflächendichten für das Modellgitter. Herkunft und verwendete Werte stehen in der Kartenabfrage und im Fallbericht. Prüfe die Maße vor der Übernahme, besonders bei unvollständigen Katasterdaten.

Unter „Maßnahmen“: PALM-Baum

<a id="thema_begruenung"></a>

### Fassaden- und Dachbegrünung

<img src="grafiken/f4a29b7cb2bd38d4b558.svg" style="max-width:480px;width:100%;border:1px solid #d5dfe0;border-radius:6px" alt="Fassaden- und Dachbegrünung" />

Fassaden- und Dachbegrünung werden als Flächenanteile am Gebäude gesetzt. Für Fassaden wählst du Erdgeschoss, Obergeschosse oder beide. Der Fensteranteil begrenzt die verfügbare Grünfläche. Für Dächer stehen extensives und intensives Gründach mit den PALM-Vorgaben bereit. PALM wendet Fassadengrün auf alle Wände der gewählten Gebäudesäule an. Prüfe Oberflächentemperatur und Strahlung in berechneten Varianten, um die Wirkung der gewählten Begrünung zu beurteilen. PALM verwendet für Fassadengrün den Begrünungstyp derselben Gebäudesäule: Die intensive Vorgabe hat Blattflächenindex 4, die extensive Zuordnung Blattflächenindex 2. Die Modellwerte hängen von dieser Zuordnung ab.

Reiter „Maßnahmen“: Fassade begrünen, Dach begrünen

<a id="eingaben"></a>

## Eingaben erklärt

Dieselben Texte zeigt die Oberfläche als Mouseover über dem Feld und im Fenster des kleinen **i** daneben. Quelle: Abschnitt der Anleitung oder Methode.

<table>
<colgroup>
<col style="width: 25%" />
<col style="width: 25%" />
<col style="width: 25%" />
<col style="width: 25%" />
</colgroup>
<thead>
<tr class="header">
<th>Feld</th>
<th>Kurz</th>
<th>Erklärung</th>
<th>Quelle</th>
</tr>
</thead>
<tbody>
<tr class="odd">
<td><span id="par_radius"></span>Radius (Belag)</td>
<td>Radius des Kreises in Metern, in dem der Belag gesetzt wird.</td>
<td>Alle Zellen, deren Mittelpunkt im Kreis liegt, bekommen das gewählte Material. Gebäude bleiben unverändert; geänderte Zellen gelten als festgelegt (Herkunft 1).</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_vart"></span>Vegetation: Art</td>
<td>Baumzellen, Hecke oder Vegetation entfernen.</td>
<td>Das Werkzeug malt Vegetation zellweise. Baumzellen: Blattflächendichte 1,0 m²/m³ von 40 % der Höhe bis zur Höhe; Hecke: 2,0 m²/m³ vom Boden bis zur Höhe. Beide Werte sind Annahmen ohne Messgrundlage (Legacy-Regel). Hat das Paket ein eigenes Hecken-LAD-Raster, erhalten neue und in der Höhe geänderte Hecken Werte nach Pocock et al. (2010), Klasse neue Hecke; unveränderte Zellen behalten ihren Wert. Positive eigene Hecken-LAD wird unter Erhalt des Blattflächenindex auf ganze Schichten verteilt. Diese Darstellung erzeugt keine Astflächen.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_vh"></span>Vegetation: Höhe</td>
<td>Höhe der gemalten Vegetation in Metern.</td>
<td>Oberkante der Baumzellen oder Hecke. Eine höhere Vegetation kann h_max und damit das Gitter neu vorbereiteter Fälle im Projekt erhöhen. Vorhandene Fälle behalten ihr gebautes Gitter.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_vradius"></span>Vegetation: Pinselradius</td>
<td>Pinselradius in Metern.</td>
<td>Größe des Kreises, in dem ein Klick Vegetation malt oder entfernt.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_bh"></span>Baum: Höhe</td>
<td>Gesamthöhe des Baums in Metern.</td>
<td>Beim Parameterbaum ist die Krone ein Rotationsellipsoid zwischen Kronenansatz und Gesamthöhe. Er erzeugt Blattflächendichte, keine Astflächen. Diese Baumdarstellung ist keiner bestimmten Bedienungsstufe zugeordnet; die Werkzeugfreigabe bestimmt dein Profil.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_ba"></span>Baum: Kronenansatz</td>
<td>Höhe der Kronenunterkante in Metern.</td>
<td>Unter dem Kronenansatz ist nur der Stamm; die Krone reicht vom Kronenansatz bis zur Gesamthöhe.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_br"></span>Baum: Kronenradius</td>
<td>Waagerechter Radius der Krone in Metern.</td>
<td>Halbe Kronenbreite des Ellipsoids. Die Krone darf über benachbarte Zellen reichen.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_bart"></span>Baum: Dichte</td>
<td>Dichteklasse der Krone (licht, mittel, dicht).</td>
<td>Die Klasse legt die Blattflächendichte der Modellkrone fest. Die Werte im Materialkatalog sind Annahmen. Schatten, Wind und Transpiration hängen zusätzlich von Kronengeometrie, Wetter und Rechenart ab.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_gruengeschoss"></span>Fassadengrün: Geschosse</td>
<td>Welche Geschosse begrünt werden: alle, Erdgeschoss oder Obergeschosse.</td>
<td>PALM unterscheidet Erdgeschoss und Obergeschosse; die Begrünung gilt für alle Wände der gewählten Ebene einer Gebäudesäule. Grün plus Fenster plus Wand ergeben 1, der Grünanteil ist höchstens 1 − Fensteranteil.</td>
<td class="q" lang="de">palm/begruenung.md</td>
</tr>
<tr class="even">
<td><span id="par_dachart"></span>Gründach: Art</td>
<td>Extensives (flach, LAI 2) oder intensives Gründach (Dachgarten, LAI 4).</td>
<td>Werte aus PALM (urban_surface_mod.f90): extensiv mit 20 cm Substrat, intensiv mit 80 cm. Auf Metalldächern ersetzt KlimaCheck die Dachschichten unter dem Grün (sichtbare Modellanpassung).</td>
<td class="q" lang="de">palm/methode-les-tagesgang.md</td>
</tr>
<tr class="odd">
<td><span id="par_ph"></span>PALM-Baum: Höhe</td>
<td>Baumhöhe in Metern; leer = Vorgabe der Gattung.</td>
<td>Ein PALM-Baum verwendet den Baumgenerator palm_csd. Werte kommen zuerst aus der Maßnahme, danach aus der Baumbibliothek (nur Werte mit Literaturquelle), zuletzt aus der Vorgabetabelle von palm_csd; die Herkunft steht im Fallbericht. Diese Baumdarstellung ist keiner bestimmten Bedienungsstufe zugeordnet; die Werkzeugfreigabe bestimmt dein Profil.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_pk"></span>PALM-Baum: Kronendurchmesser</td>
<td>Kronendurchmesser in Metern; leer = Vorgabe der Gattung.</td>
<td>Wie Höhe: Maßnahme, Baumbibliothek, sonst palm_csd-Vorgabe (Berliner Baumstatistik).</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="odd">
<td><span id="par_pl"></span>PALM-Baum: LAI</td>
<td>Blattflächenindex (LAI) der Krone; leer = Vorgabe.</td>
<td>Blattfläche je Grundfläche in m²/m². Das vertikale Profil der Blattflächendichte folgt Lalic und Mihailovic (2004), normiert auf den LAI.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_windmin"></span>Mindestwind</td>
<td>Mindestwind dieses Falls in m/s bei einer Messreihe, nur bei Oberflächenrechnung und RANS. LES rechnet immer mit dem gemessenen Wind.</td>
<td>Stunden mit schwächerem gemessenem Wind werden für diesen Fall angehoben: Wind = größerer Wert aus gemessenem Wind und Mindestwind. Ohne Angabe gilt die Vorgabe der Rechenart: Oberflächenrechnung 0,5 m/s, RANS 2 m/s. LES rechnet immer mit dem gemessenen Wind; dort gibt es keinen Mindestwind. Die Reihe selbst bleibt unverändert. Die separate Windbegrenzung der UTCI-Auswertung gilt weiter.</td>
<td class="q" lang="de">palm/antrieb-wege.md#49-schwachwind-und-windstille</td>
</tr>
<tr class="odd">
<td><span id="par_modus"></span>Modus</td>
<td>LES berechnet die Strömung als zeitlichen Verlauf, RANS nur ihren Mittelwert. Die Oberflächenrechnung berechnet keine Strömung.</td>
<td>Die LES (Grobstruktursimulation) rechnet große Wirbel direkt und kleine über ein Modell; RANS (gemittelte Strömungsgleichungen, nur im PALM-Expertenmodus) rechnet alle Wirbel über ein Modell und ohne Angabe 15 Minuten Strömung. Die Oberflächenrechnung berechnet Strahlung und Oberflächen bei vorgegebener Luft; ein fester, überall gleicher Wind dient dem Wärmeaustausch an den Flächen und der UTCI. Alle Rechenarten verwenden standardmäßig 24 Stunden Oberflächenvorlauf, im PALM-Expertenmodus änderbar. Die ersten Stunden der LES (Richtwert 3 bis 6) sind noch nicht auswertbar, weil sich die Strömung erst einstellt. Die Laufzeit hängt von Gebiet, Gitter, Physik und Rechner ab.
<figure class="hilfe-bild">
<img src="grafiken/559ae8ff65d7c4341d3e.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Drei Rechenarten" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_puffer"></span>Puffer</td>
<td>Homogener Rasen um das Gebiet, als Vielfaches der höchsten Oberkante (Vorgabe 2).</td>
<td>LES: Puffer je Seite aus dem Wind der Rechenstunden, h_max · max(F · Einstrom, 2 · F · Abstrom, F/2), bezogen auf den stärksten Einstrom. Oberfläche und RANS: anströmseitig F · h_max, abströmseitig das Doppelte, seitlich die Hälfte. Der Fallbau kann die Domain für die Gitterzerlegung und den FFT-Löser vergrößern. Ein größerer Puffer erhöht die Zahl der Rechenzellen. Verwende für einen Maßnahmenvergleich denselben Faktor und dieselbe Windrichtung.
<figure class="hilfe-bild">
<img src="grafiken/ea888d895f3520c3f61f.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Puffer um das Gebiet" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_pufferart"></span>Pufferart</td>
<td>Nach Wind: Breite je Seite aus dem Wind (Vorgabe). Gleichmäßig: N × h_max auf allen Seiten, winddamp ein. Nur LES.</td>
<td>„Nach Wind“ nimmt Luv 5 H und Lee 10 H aus der LES-Richtlinie von Zheng et al. (2021), mit kleinerem Faktor. Die Seiten mit dem halben Faktor sind eine eigene Annahme: Bei Zheng ist 2,5 H die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand. „Gleichmäßig“ ist eine Projektwahl: auf allen vier Seiten dieselbe Breite N × h_max, unabhängig von Windrichtung und Windgeschwindigkeit; N ist der Pufferfaktor von 0,25 bis 6 in Schritten von 0,25, Vorgabe 2, und winddamp ist immer ein. Unter 1 erscheint eine Warnung. Ein schmaler Puffer kann den Rand der Auswertung stören oder die LES abbrechen lassen. Vergleiche nur Läufe mit derselben Pufferart.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_fft_anpassung"></span>FFT-Anpassung</td>
<td>Gittergröße der LES so wählen, dass PALM den Druck schnell berechnet. Kleiner (Vorgabe), größer oder keine. Nur LES.</td>
<td>PALM berechnet den Druck in jedem Zeitschritt mit einer schnellen Fourier-Transformation (FFT, ein Rechenverfahren für Wellenanteile). Wie schnell sie ist, hängt von der Zahl der Gitterpunkte je Richtung ab: Die FFT-Länge ist die Punktzahl minus 1. Günstig ist eine Länge, die nur aus den Faktoren 2, 3, 5 und 7 und höchstens je einmal 11 und 13 besteht. „Kleiner“ nimmt die nächste günstige Länge unter der gewünschten, der Puffer wird etwas schmaler. „Größer“ nimmt die nächste darüber, der Puffer wird etwas breiter. „Keine“ rechnet mit der gewünschten Punktzahl. Der Unterschied verteilt sich gleichmäßig auf die beiden gegenüberliegenden Seiten. Unter „Gittergröße und geschätzte Rechenzeit“ stehen die drei Wahlen nebeneinander. Die Zeit je Zeitschritt ist eine Schätzung aus Zellenzahl und gemessener FFT-Zeit.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_kontext"></span>Umgebung</td>
<td>Ring echter Umgebung um das Untersuchungsgebiet in Metern, der mitgerechnet wird.</td>
<td>Häuser und Bäume der Umgebung werden mitgerechnet, aber nicht ausgewertet. Sie können Schatten und Wind im Untersuchungsgebiet beeinflussen. Mehr Umgebung kostet Rechenzeit. Mehr, als das Paket enthält, ist nicht möglich.</td>
<td class="q" lang="de">palm/schattenkontext.md</td>
</tr>
<tr class="even">
<td><span id="par_sonnefenster"></span>Fenster nach Sonnenhöhe</td>
<td>LES-Fenster aus der Sonnenhöhe statt fester Uhrzeiten.</td>
<td>LES und RANS beginnen um 0 Uhr Ortszeit des Lauftags und enden, wenn die Sonne unter den angegebenen Winkel sinkt (PALM-Formel, auf die volle Stunde aufgerundet). Die Oberflächenrechnung ist ein reiner Vorlauf von 24 h bis zu diesem Ende. Vorgabe 1,5° wie die Direktstrahlungsschwelle des PALM-Strahlungsmodells. Köln, 20. Juli: 0–22 Uhr.
<figure class="hilfe-bild">
<img src="grafiken/94f1b6dc8665c42d2196.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Welche Stunden gerechnet werden" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_sonneab"></span>Mindest-Sonnenhöhe</td>
<td>Mindest-Sonnenhöhe in Grad für das Fensterende (Vorgabe 1,5 = Sonnenuntergang; LES und RANS beginnen um 0 Uhr).</td>
<td>Der Winkel bestimmt das nach Sonnenhöhe gewählte Zeitfenster. Die Vorgabe 1,5° ist dieselbe Schwelle, ab der das PALM-Strahlungsmodell Direktstrahlung rechnet; LES und RANS rechnen damit von 0 Uhr Ortszeit des Lauftags bis Sonnenuntergang, das Ende wird auf die volle Ortsstunde aufgerundet. Die Oberflächenrechnung ist ein reiner Vorlauf von 24 h bis Sonnenuntergang. Prüfe das tatsächliche Fenster in der Fallübersicht.
<figure class="hilfe-bild">
<img src="grafiken/94f1b6dc8665c42d2196.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Welche Stunden gerechnet werden" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_von"></span>Fenster von</td>
<td>Beginn des LES-Fensters (Ortszeit), wenn nicht nach Sonnenhöhe.</td>
<td>Beginn in ganzen Ortsstunden bei einem festen Zeitfenster. Die benötigte Rechenzeit hängt von der Modellkonfiguration und dem Rechner ab.
<figure class="hilfe-bild">
<img src="grafiken/94f1b6dc8665c42d2196.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Welche Stunden gerechnet werden" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_bis"></span>Fenster bis</td>
<td>Ende des LES-Fensters (Ortszeit), wenn nicht nach Sonnenhöhe.</td>
<td>Ganze Stunde Ortszeit; im Oberflächenmodus endet hier der Vorlauf.
<figure class="hilfe-bild">
<img src="grafiken/94f1b6dc8665c42d2196.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Welche Stunden gerechnet werden" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_tag"></span>Tag</td>
<td>Datum des gerechneten Tags (Sonnenstand); bei Messreihen der Tag aus der Reihe.</td>
<td>Bestimmt den Sonnenstand. Mit einer Messreihe muss der Tag in der Reihe liegen; bei einer Gesamtreihe wählt der Kalender den Tag.
<figure class="hilfe-bild">
<img src="grafiken/ee1192d2d85865fd536c.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Vom Wetterjahr zum Falltag" />
</figure></td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_winddamp"></span>winddamp</td>
<td>Dämpft nur den Startwind der LES neben Hindernissen (PALM-meteo). Neue LES im Fallformular: ein; beim gleichmäßigen Puffer immer ein.</td>
<td>PALM-meteo verkleinert nur den Anfangswind der LES (init_atmosphere_u, _v, _w), nicht den Randwind während der Rechnung. Der zellbezogene Faktor ist nach einem waagerechten Gitterschritt neben einem Hindernis 0, nach zwei Schritten die Hälfte. Auf versetzten Windflächen gilt der kleinere Faktor der Nachbarzellen. Das soll Instabilitäten des Drucklösers im ersten Zeitschritt vermeiden. Neue LES im Fallformular haben die Dämpfung bei beiden Pufferkarten ein. Vorlagen und feste Profile behalten ihren Wert, soweit die Pufferart ihn zulässt; beim gleichmäßigen Puffer ist die Dämpfung immer ein.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="even">
<td><span id="par_transpiration"></span>Transpiration</td>
<td>Verdunstungskühlung der Baumkronen; Vorgabe an.</td>
<td>PALM plant_canopy_transpiration. Ausschalten nur zur Diagnose: Die Kronen geben dann ihre aufgenommene Energie nur als fühlbare Wärme ab.</td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_weglassen"></span>Unvollständige Bäume weglassen</td>
<td>Bäume mit fehlenden Maßen auslassen statt abzubrechen.</td>
<td>Bäume ohne vollständige Maße (z. B. aus dem Baumkataster ohne Kronenansatz) werden nicht ergänzt. Ohne diese Option bricht der Fallbau ab; mit ihr stehen die ausgelassenen Bäume im Fallbericht.</td>
<td class="q" lang="de">anleitung.md#6-maßnahmen-und-vegetation</td>
</tr>
<tr class="even">
<td><span id="par_emittel"></span>Mittelwerte</td>
<td>Zeitmittel über das Ausgabeintervall statt Momentanwerte zeigen.</td>
<td>Wählt verfügbare gemittelte Eingänge oder Ausgaben. KlimaCheck-UTCI wird aus den gemittelten meteorologischen Eingängen neu berechnet. Fehlen Mittelwerte im Vergleichslauf, kann die Anzeige auf einen gekennzeichneten Momentanwert zurückgreifen.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="odd">
<td><span id="par_eskala"></span>Farbskala</td>
<td>Feste Farbskala je Größe oder aus den Daten (2.–98. Perzentil).</td>
<td>Die feste Skala macht Karten über Zeiten, Simulationen und Standorte vergleichbar; die Legende nennt den Anteil der Zellen außerhalb.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="even">
<td><span id="par_szbeschreibung"></span>Beschreibung</td>
<td>Was die Variante ändert.</td>
<td>Wird mit dem Szenario gespeichert und exportiert.</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="odd">
<td><span id="par_szfokus"></span>Lernziel</td>
<td>Was man an der Variante sehen soll (Lernziel).</td>
<td>Steht bei der Simulation in der Ergebnisansicht, z. B. „Schatten senkt die gefühlte Temperatur, die Lufttemperatur kaum“.</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="even">
<td><span id="par_af_t_min"></span>Tmin</td>
<td>Tagesminimum der Lufttemperatur in °C.</td>
<td>Temperatur und Feuchte werden stündlich linear zwischen Minimum und Maximum interpoliert: vom Minimum steigend bis zur Uhrzeit des Maximums, danach fallend bis zum nächsten Minimum, über Mitternacht fortlaufend. Die beiden Uhrzeiten müssen verschieden sein.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_t_min"></span>Uhrzeit Tmin</td>
<td>Uhrzeit (Ortszeit) des Temperaturminimums.</td>
<td>Typisch kurz vor Sonnenaufgang (Vorgabe 5 Uhr).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_t_max"></span>Tmax</td>
<td>Tagesmaximum der Lufttemperatur in °C.</td>
<td>Zusammen mit dem Minimum der Tagesgang; darüber wächst eine Mischungsschicht (Paketmethode nach Holzworth 1964).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_t_max"></span>Uhrzeit Tmax</td>
<td>Uhrzeit (Ortszeit) des Temperaturmaximums.</td>
<td>Typisch am Nachmittag (Vorgabe 16 Uhr).</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_rh_min"></span>rH min</td>
<td>Minimum der relativen Feuchte in %.</td>
<td>Fällt meist mit dem Temperaturmaximum zusammen.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_rh_min"></span>Uhrzeit rH min</td>
<td>Uhrzeit des Feuchteminimums.</td>
<td>Ortszeit, ganze Stunde.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_rh_max"></span>rH max</td>
<td>Maximum der relativen Feuchte in %.</td>
<td>Fällt meist mit dem Temperaturminimum zusammen.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_h_rh_max"></span>Uhrzeit rH max</td>
<td>Uhrzeit des Feuchtemaximums.</td>
<td>Ortszeit, ganze Stunde.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_wind_10m"></span>Wind 10 m</td>
<td>Windgeschwindigkeit in 10 m Höhe in m/s; 0 = windstill.</td>
<td>Fester Wind für den Idealtag mit einem logarithmischen Profil durch 10 m und der Rauigkeit z0. Der Oberflächenmodus verwendet ihn für die Luftvorgabe und UTCI. Die UTCI-Auswertung begrenzt den Wind separat. Für LES sind Antrieb und Randbedingungen auf Eignung zu prüfen.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_richtung"></span>Windrichtung</td>
<td>Herkunftsrichtung des Winds in Grad (180 = Süd, 90 = Ost).</td>
<td>Bestimmt auch, wo der Puffer luvseitig liegt. Leer heißt Windstille ohne Richtung; das geht nur bei Wind 0, denn Wind 0 hat keine Richtung und Wind über 0 braucht eine.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_af_z0"></span>Rauigkeitslänge z0</td>
<td>Rauigkeitslänge der Umgebung in m für das Windprofil (Vorgabe 0,1).</td>
<td>Bestimmt die Form des Windprofils, mit dem KlimaCheck den Antrieb für PALM-meteo baut: u(z) = u10 · ln(z/z0) / ln(10 m/z0) (<code>core/klimacheck_core/antrieb.py</code>, <code>_profile</code>). Größeres z0 heißt stärkere Scherung in Bodennähe bei gleichem 10-m-Wind. Die Flächen im Modell haben ihre eigene Rauigkeit aus Belag und Gebäuden; z0 hier beschreibt die Umgebung, aus der der Wind kommt.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_af_wasser_t"></span>Wassertemperatur</td>
<td>Temperatur der Wasserflächen in °C. Eine Eingabe gilt für den vorbereiteten Fall.</td>
<td>Der Fallbau verwendet zuerst die eigene Falleingabe, dann ein verfügbares Tagesmittel des Wassersensors der Messreihe, den Wert im Wetterprofil oder im Standort. Fehlt alles, gilt die dokumentierte Jahreszeitenannahme. Der Assistent kann diese Annahme als Vorschlag eintragen. Prüfe den Wert vor dem Speichern.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_plan"></span>Plan als Vorlage</td>
<td>Georeferenzierter Plan unter der Karte, nur zum Abzeichnen; nicht Teil des Modells.</td>
<td>Zeigt einen georeferenzierten Plan (GeoTIFF aus projekte/&lt;p&gt;/eingaben/planung/) unter Bäumen und Maßnahmen, umgerechnet auf das gedrehte Modellgitter des Standorts. Maßnahmen setzt man darauf mit den Werkzeugen; sie landen wie immer in der Szenario-JSON. Der Plan selbst geht nie in eine Simulation ein. Georeferenzieren in QGIS (Layer › Georeferenzierer, Passpunkte an Gebäudeecken oder Flurstücksgrenzen aus ALKIS, Ausgabe GeoTIFF mit Ziel-KBS des Standorts, z. B. EPSG:25832). Andere KBS rechnet der Server um.</td>
<td class="q" lang="de">anleitung.md#plan-als-vorlage</td>
</tr>
<tr class="odd">
<td><span id="par_plandeck"></span>Deckkraft des Plans</td>
<td>Wie stark der Plan die Eingabekarte überdeckt (0,1 bis 1).</td>
<td>Bei 1 verdeckt der Plan Belag und Gebäude ganz, bei kleinen Werten scheint die Eingabekarte durch. Bäume, PALM-Bäume und das gerade gezeichnete Polygon liegen immer darüber.</td>
<td class="q" lang="de">anleitung.md#plan-als-vorlage</td>
</tr>
<tr class="even">
<td><span id="par_reihespalten"></span>Nicht verwendete Spalten</td>
<td>Spalten der CSV, die KlimaCheck nicht kennt; die Reihe wird erst angelegt, wenn du bestätigst, dass sie nicht verwendet werden.</td>
<td>Gültig sind zeit_utc, t_c, rh, wind, richtung, p_hpa, sw_global, sw_dif, lw und wasser_c (Leerzeichen am Rand und Groß- und Kleinschreibung zählen nicht). Andere Spalten werden nie still übergangen: Der Dialog nennt sie, mit „Diese Spalten nicht verwenden“ lässt du sie weg. HERKUNFT.md der Reihe nennt sie. Heißt eine Spalte nur anders (etwa druck statt p_hpa), benenne sie in der CSV um.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="odd">
<td><span id="par_reihezeitbezug"></span>Zeitbezug der Werte</td>
<td>Wofür der Wert zur vollen Stunde steht: Mittel um die Stunde oder Augenblickswert, Mittel der Stunde davor oder der Stunde danach.</td>
<td>Viele Wetterstationen speichern das Mittel der vergangenen Stunde unter dem Ende der Stunde. KlimaCheck rechnet mit dem Wert um die volle Stunde: Beim Mittel der Stunde davor ist der Wert zur Stunde h das Mittel der Zeilen h und h+1, beim Mittel der Stunde danach das Mittel der Zeilen h−1 und h; die Richtung wird als Vektormittel gebildet. Die Stunde am Rand ohne Partner entfällt. Prüfungen und Strahlungsbericht gelten den Originalzeilen, die hochgeladene CSV bleibt unverändert. Die Angabe ist Pflicht und hat keine Vorauswahl.
<figure class="hilfe-bild">
<img src="grafiken/76dd7cfd8f8f0b54e812.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Zeitbezug der Messwerte" />
</figure></td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_ortszeittext"></span>Ortszeit des Falls</td>
<td>Ortszeit minus UTC am gewählten Tag, bestimmt aus der Zeitzone des Standortpakets; kein Eingabefeld.</td>
<td>KlimaCheck bestimmt den Versatz aus der Zeitzone im Standortpaket (paket.json, etwa Europe/Berlin) und dem Lauftag, als Versatz um 12 Uhr Ortszeit: im Sommer MESZ (UTC+2), im Winter MEZ (UTC+1). Uhrzeiten wie Beginn und Ende gelten in dieser Ortszeit. Am Tag der Zeitumstellung gilt der Versatz um 12 Uhr; der Fall vermerkt das. Für künftige Jahre (etwa TRY 2045) gelten die heutigen Umstellungsregeln. Gespeicherte Rezepte behalten ihren Wert.</td>
<td class="q" lang="de">anleitung.md#8-fall-einstellen-und-rechnen</td>
</tr>
<tr class="odd">
<td><span id="par_richtungfest"></span>Feste Windrichtung des Falls</td>
<td>Nur gefragt, wenn die Messreihe keine Windrichtung hat und der Rechenwind über 0 liegt (etwa durch den Mindestwind).</td>
<td>Hat die Reihe keine Richtung, aber der Fall Rechenwind über 0, braucht er eine ausdrücklich vorgegebene Richtung (Grad, Herkunft, 180 = Süd); ohne sie wird kein Fall angelegt. Sie steht in der Reihenkopie des Falls mit der Herkunft „im Fall vorgegeben“. Hat die Reihe eine Richtung, wird eine solche Angabe abgelehnt. Heben sich vorhandene Windrichtungen im Mittel auf, ist das keine Windstille; im Oberflächenmodus wirkt dann nur die Windstärke ohne geografische Richtung.</td>
<td class="q" lang="de">anleitung.md#7-wetter-meteo-profil</td>
</tr>
<tr class="even">
<td><span id="par_bodenquelle"></span>Bodenstart aus</td>
<td>Woher die Bodentemperaturen zu Beginn des Vorlaufs kommen.</td>
<td>Aus einer Jahresreihe der Lufttemperatur wird die Jahreswelle bestimmt und in den Boden fortgesetzt: „HOSTRADA“ nimmt die stündlichen Rasterwerte des Deutschen Wetterdienstes für die 1-km-Zelle des Standorts, zwölf Kalendermonate bis zum Monat des Vorlaufbeginns. „Testreferenzjahr“ nimmt beim TRY-Lauf dessen ganzes Jahr, sonst das TRY 2015 der Zelle. „Messreihe“ nimmt die Monate, die die Messung ganz abdeckt, und ergänzt die übrigen aus HOSTRADA derselben Zelle; die Fallangaben nennen die Monate je Quelle. Ohne Jahresreihe trägst du die tiefste Temperatur von Hand ein und begründest sie. Fehlt eine Quelle oder ein Monat, bricht der Fallbau mit einer Meldung ab. Beim Idealtag gilt automatisch das Monatsmittel in 2 m Tiefe in Potsdam.
<figure class="hilfe-bild">
<img src="grafiken/ad3f9602cea5a1a8621f.svg" style="max-width:480px;width:100%;height:auto;border:1px solid #d5dfe0;border-radius:6px" loading="lazy" alt="Bodentemperatur zu Beginn" />
</figure></td>
<td class="q" lang="de">anleitung.md#8-simulation-vorbereiten</td>
</tr>
<tr class="odd">
<td><span id="par_stufe"></span>Stufe</td>
<td>Wie viel du einstellen kannst: Einfach, Unterricht oder Forschung.</td>
<td>Einfach: Du wählst Gebiet und Szenario und gestaltest mit Werkzeugen und Materialien. Tag, Wetter, Rand und Rechenwerte sind fest; mit diesen Vorgaben kannst du Oberflächenrechnungen starten und mit dem Ist-Lauf vergleichen. Unterricht: dazu Tag, Wetter (Idealtag oder Messreihe) und Umgebung; gerechnet wird nur die Oberflächenrechnung. Forschung: zusätzliche Facheinstellungen und LES (Large-Eddy-Simulation, sie berechnet die Luftströmung). Eigene PALM-Parameter und experimentelles RANS brauchen eine gesonderte Expertenfreigabe am Zugang. Welche Stufen du wählen kannst, legt die Administration fest. Die Wahl ändert nur die Ansicht; was erlaubt ist, prüft der Server. Profil- und Projektrechte gelten zusätzlich.</td>
<td class="q" lang="de">anleitung.md#3-aufbau-der-oberfläche</td>
</tr>
<tr class="even">
<td><span id="par_efall"></span>Lauf</td>
<td>Lauf, dessen Ergebnisse links und in der Großansicht erscheinen.</td>
<td>Lauf, dessen Ergebnisse links und in der Großansicht erscheinen. Neue Läufe heißen &lt;Kürzel&gt;_&lt;Szenario&gt;_&lt;Kennung&gt;, ältere behalten ihren Namen; der Knopf „Parameter“ daneben zeigt die Parameter des Laufs. Während ein Lauf rechnet, zeigt die Vorschau den letzten vollständigen Ausgabestand.</td>
<td class="q" lang="de">anleitung.md#10-ergebnisse</td>
</tr>
<tr class="odd">
<td><span id="par_svb"></span>Lauf B</td>
<td>Zweiter Lauf für den Vergleich mit Lauf A.</td>
<td>Zweiter Lauf für den Vergleich mit dem oben gewählten Lauf A. Der Knopf „Parameter“ daneben zeigt die Parameter von B und die Rechenparameter, in denen B von A abweicht.</td>
<td class="q" lang="de">anleitung.md#laden-und-vergleichen</td>
</tr>
<tr class="even">
<td><span id="par_vgbasis"></span>Basis</td>
<td>Bezug des Variantenvergleichs, meist der Ist-Zustand.</td>
<td>Bezug des Variantenvergleichs, meist der Ist-Zustand. Gezeigt wird Variante − Basis zur gleichen Ortszeit; vorgewählt sind Varianten mit gleichem Modus und gleichem Wetter. Der Knopf „Parameter“ zeigt die Parameter der Basis, der einer Variante ihre Unterschiede zur Basis.</td>
<td class="q" lang="de">anleitung.md#laden-und-vergleichen</td>
</tr>
<tr class="odd">
<td><span id="par_standort"></span>Standort und Projekt</td>
<td>Projekt, an dem du arbeitest; in Klammern das Projektkürzel.</td>
<td>Projekt, an dem du arbeitest. Projekte an einem fremden Standort (etwa Schülergruppen) teilen dessen Basismodell, Pläne und kuratiertes Klima; Varianten und Ergebnisse sind eigen. In Klammern steht das Projektkürzel, mit dem die Namen neuer Läufe beginnen.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_szenario"></span>Szenario</td>
<td>Ist-Zustand oder Variante des Projekts.</td>
<td>„ist“ ist der unveränderte Standort, andere Szenarien sind gespeicherte Maßnahmenlisten. Der Szenarioname steht im Namen jedes neuen Laufs.</td>
<td class="q" lang="de">anleitung.md#5-szenarien</td>
</tr>
<tr class="odd">
<td><span id="par_projekt_kennung"></span>Projektkennung</td>
<td>Interne Kennung des Projekts, 1–24 Zeichen a–z, 0–9 und _.</td>
<td>Interne Kennung des Projekts, eindeutig, 1–24 Zeichen a–z, 0–9 und _. Sie benennt den Projektordner und steht nicht in Laufnamen; dort steht das Kürzel.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_projekt_titel"></span>Projekttitel</td>
<td>Name des Projekts in der Auswahl, 1–100 Zeichen.</td>
<td>Name des Projekts in der Auswahl, 1–100 Zeichen. Bleibt das Kürzel leer, wird es aus dem längsten Wort des Titels vorgeschlagen.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="odd">
<td><span id="par_projekt_kuerzel"></span>Projektkürzel</td>
<td>Steht vorn in jedem Laufnamen, höchstens 8 Zeichen a–z, 0–9 und _.</td>
<td>Steht vorn in jedem Laufnamen, höchstens 8 Zeichen a–z, 0–9 und _. Leer: Vorschlag aus dem Titel, z. B. liebi_1. Laufnamen: &lt;Kürzel&gt;_&lt;Szenario&gt;_&lt;Kennung&gt;.</td>
<td class="q" lang="de">anleitung.md#4-standorte</td>
</tr>
<tr class="even">
<td><span id="par_mitte_breite"></span>Breitengrad (WGS84)</td>
<td>Breitengrad des Mittelpunkts in Dezimalgrad.</td>
<td>Breitengrad des Mittelpunkts in WGS84-Dezimalgrad, in Deutschland zwischen 47 und 56.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_mitte_laenge"></span>Längengrad (WGS84)</td>
<td>Längengrad des Mittelpunkts in Dezimalgrad.</td>
<td>Längengrad des Mittelpunkts in WGS84-Dezimalgrad, in Deutschland zwischen 5 und 16.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="even">
<td><span id="par_ausdehnung_wo"></span>Breite West–Ost (m)</td>
<td>Gesamtausdehnung von West nach Ost in Metern.</td>
<td>Gesamtausdehnung von West nach Ost in ganzen Metern, 10 bis 500.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_ausdehnung_sn"></span>Länge Süd–Nord (m)</td>
<td>Gesamtausdehnung von Süd nach Nord in Metern.</td>
<td>Gesamtausdehnung von Süd nach Nord in ganzen Metern, 10 bis 500.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="even">
<td><span id="par_bundesland"></span>Bundesland</td>
<td>Land, aus dessen offenen Geodaten das Basismodell kommt.</td>
<td>Bundesland, aus dessen offenen Geodaten das Basismodell abgerufen wird: Hessen oder Nordrhein-Westfalen.</td>
<td class="q" lang="de">anleitung.md#standort-aus-offenen-daten-anlegen</td>
</tr>
<tr class="odd">
<td><span id="par_projektkopie_datei"></span>Projektkopie (ZIP)</td>
<td>ZIP-Datei mit Basismodell und sämtlichen Szenarien des Quellprojekts.</td>
<td>Auf dem Quellserver mit „Projektkopie herunterladen“ erzeugte ZIP-Datei. Sie wird hier als eigenes Projekt mit eigenem Basismodell eingeladen. Vorhandene Modelldomains werden nicht verglichen; Simulationen und Ergebnisse sind nicht enthalten.</td>
<td class="q" lang="de">anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien</td>
</tr>
<tr class="even">
<td><span id="par_projektkopie_titel"></span>Titel der Projektkopie</td>
<td>Anzeigename des neuen Projekts; leer übernimmt den Titel aus der Kopie.</td>
<td>Du kannst der Kopie einen eigenen Anzeigenamen geben. Wenn das Feld leer bleibt, wird der Titel des Quellprojekts übernommen. Der neue Projektordner wird durch die Projektkennung bestimmt.</td>
<td class="q" lang="de">anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien</td>
</tr>
</tbody>
</table>

<a id="belaege"></a>

## Beläge erklärt

Der Knopf **i** neben „Material“ erklärt den gewählten Belag in Worten und zeigt ihn im Vergleich zu den anderen. Grundlage sind die Werte, die PALM für den zugeordneten Typ verwendet. Albedo: Anteil des Sonnenlichts, den die Fläche zurückwirft (dunkel = klein = heißer). Wärmeleitung und Wärmespeicher der obersten Schicht: schlecht leitende Beläge (Tartan) werden oben sehr heiß und kühlen abends schnell ab, gut leitende (Pflaster) heizen sich weniger auf, geben aber bis in die Nacht Wärme ab. LAI: Blattfläche je Bodenfläche; Pflanzen verdunsten und kühlen. Sand bekommt abweichend von PALMs Vorgabe für offenen Boden (Albedo 0,08) den PALM-Albedotyp „desert, sandy“ (0,43), Festlegung 14.11.2026. Das i-Fenster zeigt bei versiegelten Belägen außerdem die Wärmeeindringzahl √(λ·ρc) und den Schichtaufbau bis 3 m, bei Pflanzen den kleinsten Bestandeswiderstand und die wirksame Blattfläche, bei Pflanzen und offenem Boden die Wärmeeindringzahl des Bodens nach Bodenfeuchte (PALM berechnet Wärmeleitung und Wärmespeicher des Bodens aus Bodenart und Wassergehalt; trockener Boden wird oben heißer).

| Belag                    | PALM-Typ                      | Art           | Albedo | Wärmeleitung W/(m·K) | Wärmespeicher MJ/(m³·K) | LAI |
|--------------------------|-------------------------------|---------------|--------|----------------------|-------------------------|-----|
| Pflaster (Standard)      | paving stones                 | versiegelt    | 0,25   | 2,19                 | 2,25                    |     |
| offener Boden (Kultisol) | bare soil / medium            | offener Boden | 0,08   |                      |                         | 0,0 |
| Rasen                    | short grass / medium          | Pflanzen      | 0,25   |                      |                         | 2,0 |
| Asphalt                  | asphalt (asphalt concrete)    | versiegelt    | 0,08   | 0,82                 | 1,94                    |     |
| Beton                    | concrete (Portland concrete)  | versiegelt    | 0,35   | 1,51                 | 2,11                    |     |
| Pflaster                 | paving stones                 | versiegelt    | 0,25   | 2,19                 | 2,25                    |     |
| Sand                     | bare soil / coarse            | offener Boden | 0,43   |                      |                         | 0,0 |
| Kies                     | gravel                        | versiegelt    | 0,12   | 1,4                  | 1,76                    |     |
| Beet                     | crops, mixed farming / medium | Pflanzen      | 0,19   |                      |                         | 3,0 |
| Gehölz                   | deciduous shrubs / medium     | Pflanzen      | 0,25   |                      |                         | 1,5 |
| Wasser                   | pond                          | Wasser        | 0,06   |                      |                         |     |
| offener Boden            | bare soil / medium            | offener Boden | 0,08   |                      |                         | 0,0 |
| Tartan                   | tartan (sports)               | versiegelt    | 0,31   | 0,12                 | 2,12                    |     |
| Kunstrasen               | artifical turf (sports)       | versiegelt    | 0,08   | 0,42                 | 0,63                    |     |
| Tenne                    | clay (sports)                 | versiegelt    | 0,33   | 0,84                 | 1,77                    |     |
| Granit-Fahrbahn          | paving stones                 | versiegelt    | 0,28   | 2,19                 | 2,25                    |     |
| Granit-Parktasche        | paving stones                 | versiegelt    | 0,22   | 2,19                 | 2,25                    |     |

Quelle: <span lang="de">PALM 25.10.1, Tabellen aus land_surface_model_mod.f90 und radiation_model_mod.f90 (albedo_pars, breitbandig) über die Materialdatenbank (palm:\*, mit Zeilenbelegen); Belag: oberste Schicht 0–1 cm</span>

<a id="literatur"></a>

# Literatur

<div id="lit_briegleb1992">

Briegleb, B. P. (1992). Delta-Eddington approximation for solar radiation in the NCAR community climate model. *Journal of Geophysical Research: Atmospheres, 97*(D7), 7603–7612. https://doi.org/10.1029/92JD00291 — Im PALM-25.10.1-Quelltext genannte Herkunft von radiation_model_mod.f90 albedo_pars (Kommentar Z. 472 “after Briegleb (1992)”; Typ 11 desert, sandy: bb 0,43, lw 0,51, sw 0,35)

</div>

<div id="lit_broede2012">

Bröde, P., Fiala, D., Błażejczyk, K., Holmér, I., Jendritzky, G., Kampmann, B., Tinz, B., & Havenith, G. (2012). Deriving the operational procedure for the Universal Thermal Climate Index (UTCI). *International Journal of Biometeorology, 56*(3), 481–494. https://doi.org/10.1007/s00484-011-0454-1 — Am Original gelesen (Projektleiter, 22.12.2026): Tab. 3 S. 489 Klassen 26/32/38/46 Grad C (maessig/stark/sehr stark/extrem); Polynom 6. Ordnung mit 210 Koeffizienten S. 489; Gueltigkeitsbereich und Wind in 10 m S. 491.

</div>

<div id="lit_bugg2019_gehoelze">

Bundesverband GebäudeGrün e. V. (BuGG) (2019). *Geeignete Gehölze für Dachbegrünungen mit Pflanzlisten*. https://gruenstattgrau.at/wp-content/uploads/2019/01/bugg-fachinformation_geeignete_gehoelze_fuer_dachbegruenungen_mit_pflanzlisten.pdf — BuGG-Fachinformation, Stand 14.10.2019; Tab. 4 (ab 60–70 cm Wurzelraum, Gehölze 5–10 m), Tab. 5 (ab 80–120 cm, über 10 m); Grundlage der Klassengrenze 10 m für Dachbäume (creu 28.12.2026)

</div>

<div id="lit_eickehennig_aussenwaende">

Eicke-Hennig, W. (o. J.). *U-Werte und Einsparmöglichkeiten typischer Außenwände* \[Hessische Energiespar-Aktion / Energieinstitut Hessen, Frankfurt\]. https://www.nei-dt.de/Downloads/Aussenwaende%20Infosystem-Eicke-Hennig-2016.pdf — Am Original geprüft (Claude, 23.12.2026). Ohne Seitenzählung und ohne Jahresangabe im Dokument (2016 nur im Dateinamen); Abschnitt „Stahlbeton-Außenwänden (18 cm) mit Innendämmung“: U IST 1,45, gedämmt 12 cm 0,27 W/(m²K).

</div>

<div id="lit_franceschi2022">

Franceschi, E., Moser-Reischl, A., Rahman, M. A., Pauleit, S., Pretzsch, H., & Rötzer, T. (2022). Crown shapes of urban trees – their dependences on tree species, tree age and local environment, and effects on ecosystem services. *Forests, 13*(5), 748. https://doi.org/10.3390/f13050748 — Tabelle 5: Kronenformen je Art

</div>

<div id="lit_froehlich2020palm">

Fröhlich, D., & Matzarakis, A. (2020). Calculating human thermal comfort and thermal stress in the PALM model system 6.0. *Geoscientific Model Development, 13*, 3055–3065. https://doi.org/10.5194/gmd-13-3055-2020

</div>

<div id="lit_fvwdvs_leitfaden2016">

DBZ Redaktion, & Fachverband Wärmedämm-Verbundsysteme e.V. (2016). *Leitfaden WDVS* \[DBZ Redaktion in Zusammenarbeit mit dem Fachverband Wärmedämm-Verbundsysteme e.V.\]. https://www.dbz.de/media/downloads/leitfaden-wdvs-2016.pdf — Am Original geprüft (Claude, 23.12.2026). S. 29: „Das Putzsystem muss in einer Dicke von mindestens 4mm aufgetragen werden“ (Innenecken im Bereich der Brandriegel).

</div>

<div id="lit_gima_haftmoertel_klar_leicht">

GIMA GmbH & Co. KG (2024). *Technisches Merkblatt GIMA Haftmörtel klar leicht* \[Technisches Merkblatt, Stand 11/2024, Herrieden-Neunstetten\]. https://gima-profi.de/media/pdf/b7/4c/86/2024-11-TM-GIMA-Haftm-rtel-klar-leicht.pdf — Am Original geprüft (Claude, 23.12.2026). S. 3 WDVS-Armierungslage (dünnschichtig) 3–7 mm; S. 3 Oberflächenbeschichtung: Oberputz 2 mm (Abschnitt auf S. 4 fortgesetzt). Herstellermerkblatt für ein bestimmtes Produkt.

</div>

<div id="lit_gmodg_anlage2">

Bundesrepublik Deutschland (o. J.). *Gebäudeenergiegesetz (GEG), Anlage 2: Technische Ausführung des Referenzgebäudes (Nichtwohngebäude)* \[gesetze-im-internet.de\]. https://www.gesetze-im-internet.de/geg/anlage_2.html — Gelesen: Nr. 1.4 Dach U = 0,20 W/(m2 K) (Raum-Solltemperatur \>= 19 C); Nr. 1.1 Aussenwand U = 0,28 W/(m2 K) laut Wiedergaben bei lxgesetze.de und buzer.de; dort heisst das Gesetz inzwischen Gebaeudemodernisierungsgesetz (GModG)

</div>

<div id="lit_heldens2020">

Heldens, W., Burmeister, C., Kanani-Sühring, F., Maronga, B., Pavlik, D., Sühring, M., Zeidler, J., & Esch, T. (2020). Geospatial input data for the PALM model system 6.0: model requirements, data sources and processing. *Geoscientific Model Development, 13*(11), 5833–5873. https://doi.org/10.5194/gmd-13-5833-2020 — Bibliografische Angaben geprueft 2026-11-11 (DLR elib, GMD-Artikelseite). Von palm_csd docs/vegetation.md fuer die Einzelbaumparameter zitiert; Abschnitt 5.3.1–5.3.2 (S. 5851–5853, Abb. 13–14, Tab. 5) gelesen: Einzelbaumgenerator mit Baumhoehe, Kronendurchmesser, Stammdurchmesser, Kronenform (6 Grundformen), Verhaeltnis Kronenhoehe/-breite und LAI, Berliner Gattungstabelle.

</div>

<div id="lit_holzworth1964">

Holzworth, G. C. (1964). Estimates of mean maximum mixing depths in the contiguous United States. *Monthly Weather Review, 92*(5), 235–242. https://doi.org/10.1175/1520-0493(1964)092%3C0235:EOMMMD%3E2.3.CO;2 — Am Original gelesen (Projektleiter, 22.12.2026): Abschnitt 2 S. 236: maximale Mischungshoehe als Schnitt einer Trockenadiabate von der Tageshoechsttemperatur am Boden mit dem zuletzt gemessenen Temperaturprofil (Monatsmittel der Aufstiege 0300 GMT); mechanische Turbulenz, Advektion und Absinken vernachlaessigt. Die Form z_i = (Theta_m - Theta_0)/gamma ist eine Anwendung auf ein lineares Profil und steht nicht im Artikel.

</div>

<div id="lit_hwsd2012">

FAO/IIASA/ISRIC/ISS-CAS/JRC (2012). *Harmonized World Soil Database (version 1.21)* \[FAO, Rom, und IIASA, Laxenburg; Datensatzseite Topsoil Textural Class bei UNEP\]. https://wesr-search.unep.org/ckan/dataset/mapx-topsoil-textural-class — Definition der Texturklassen coarse (unter 18 % Ton, ueber 65 % Sand), medium, fine auf der UNEP-Seite gelesen; HWSD selbst nicht geoeffnet

</div>

<div id="lit_iesve_tabelle6">

Integrated Environmental Solutions (o. J.). *Table 6: Thermal conductivity, specific heat capacity and density* \[IES VE 2026, Online-Hilfe\]. https://help.iesve.com/ve2026/table_6_thermal_conductivity\_\_specific_heat_capacity_and_density.htm — Gelesen: stone chippings (0,96 W/(m K), 1000 J/(kg K), 1800 kg/m3); Primaerquelle der Tabelle nicht angegeben

</div>

<div id="lit_iio2014">

Iio, A., & Ito, A. (2014). *A Global Database of Field-observed Leaf Area Index in Woody Plant Species, 1932–2011* \[Data set, Oak Ridge National Laboratory Distributed Active Archive Center (ORNL DAAC)\]. https://doi.org/10.3334/ORNLDAAC/1231 — Zitierangabe und DOI aus der Datensatzbeschreibung LAI_Woody_Plants.pdf; ausgewertet: LAI_Woody_Plants_Database.csv, Spalten Total_LAI_HSA (sonst Overstory_LAI_HSA), sommergruene Laubbaeume in Europa

</div>

<div id="lit_johra2021">

Johra, H. (2021). *Thermal properties of building materials – Review and database*. Department of the Built Environment, Aalborg University. https://doi.org/10.54337/aau456230861 — Lizenz CC BY-SA 4.0 (Titelblatt des PDF). Datensatz Appendix_data_thermal_properties_building_materials_2021.xlsx, Blaetter Data und References gelesen; Werte dort mit Primaerquelle (u. a. ISO 12524:2000, IEA EBC Annex 14)

</div>

<div id="lit_kadasch2021">

Kadasch, E., Sühring, M., Gronemeier, T., & Raasch, S. (2021). Mesoscale nesting interface of the PALM model system 6.0. *Geoscientific Model Development, 14*(9), 5435–5465. https://doi.org/10.5194/gmd-14-5435-2021 — Geprueft 2026-11-11 an Artikelseite und PDF-Kopf. Offline-Nesting (dynamischer Treiber) mit synthetischer Turbulenz; semi-idealisierter Benchmark eines konvektiven Tages, Antrieb aus COSMO. Quelle der Vorlaufformel d = 2 u_h z_i / w\* im PALM-Guide. PDF erneut gelesen 21.12.2026: Einstroemung nach etwa zwei Wirbelumlaeufen stromab voll entwickelt (Abschnitt 4.3, S. 5456, d etwa 2,0 u_h z_i/w\* um 10 und 13 UTC; TKE um 10 UTC erst 20-30 km stromab konstant, um 16 UTC kein Gleichgewicht); 3-D-Lauf ab 00 UTC nach 2 d Oberflaechen-Vorlauf, Profile ab 09 UTC ausgewertet; wie viele Anfangsstunden verworfen wurden, steht nicht ausdruecklich da.

</div>

<div id="lit_kotthaus2014">

Kotthaus, S., Smith, T. E. L., Wooster, M. J., & Grimmond, C. S. B. (2014). Derivation of an urban materials spectral library through emittance and reflectance spectroscopy. *ISPRS Journal of Photogrammetry and Remote Sensing, 94*, 194–212. https://doi.org/10.1016/j.isprsjprs.2014.05.005

</div>

<div id="lit_lalic2004">

Lalic, B., & Mihailovic, D. T. (2004). An empirical relation describing leaf-area density inside the forest for environmental modeling. *Journal of Applied Meteorology, 43*(4), 641–645. https://doi.org/10.1175/1520-0450(2004)043%3C0641:AERDLD%3E2.0.CO;2 — Bibliografische Angaben geprueft 2026-11-11 (eNauka). LAD-Profil ‘LM2004’ in palm_csd, auch fuer Einzelbaeume (add_tree_to_3d_fields)

</div>

<div id="lit_markkanen2003">

Markkanen, T., Rannik, Ü., Marcolla, B., Cescatti, A., & Vesala, T. (2003). Footprints and fetches for fluxes over forest canopies with varying structure and density. *Boundary-Layer Meteorology, 106*(3), 437–459. https://doi.org/10.1023/A:1021261606719 — Am Original gelesen (Projektleiter, 22.12.2026): Gl. 1 S. 439 Beta-Verteilung des LAD mit Parametern alpha, beta; Abb. 1 S. 440 beta = 3. LAD-Profil ‘Metal2003’ in palm_csd.

</div>

<div id="lit_maronga2020">

Maronga, B., Banzhaf, S., Burmeister, C., Esch, T., Forkel, R., Fröhlich, D., Fuka, V., Gehrke, K. F., Geletič, J., Giersch, S., Gronemeier, T., Groß, G., Heldens, W., Hellsten, A., Hoffmann, F., Inagaki, A., Kadasch, E., Kanani-Sühring, F., Ketelsen, K., … Raasch, S. (2020). Overview of the PALM model system 6.0. *Geoscientific Model Development, 13*(3), 1335–1372. https://doi.org/10.5194/gmd-13-1335-2020 — Vollstaendige Autorenliste und bibliografische Angaben am Verlagsdatensatz bei Crossref geprueft. Abschnitt 4.7 (Surface spinup mechanism) in der Endfassung gelesen (21.12.2026): Tagesgang der obersten Materialschicht konvergiert nach 24 h, in 0,8 m Tiefe vernachlaessigbare Schwankungen, Empfehlung mindestens 24 h Vorlauf, von den Autoren als ad hoc bezeichnet.

</div>

<div id="lit_mosereischl2025">

Moser-Reischl, A., Franceschi, E., Rahman, M. A., Rodrigues-Leite, J., Pretzsch, H., Pauleit, S., & Rötzer, T. (2025). Spatial and temporal dynamics of the leaf area index (LAI) of selected tree species in urban environments. *Urban Forestry & Urban Greening, 107*, Artikel 128795. https://doi.org/10.1016/j.ufug.2025.128795 — CC BY 4.0. Tabelle 1 (Baummaße, Mittelwerte) und Tabelle 3 (LAI = b \* BHD^a, 15 Stadtbaumarten in deutschen Städten)

</div>

<div id="lit_nathers_accurate">

Nationwide House Energy Rating Scheme (NatHERS) (2024). *AccuRate Materials* \[PDF, Stand 01.08.2024\]. https://nathers.gov.au/sites/default/files/2024-08/AccuRate_Materials%2020240801.pdf — Gelesen: Waermekapazitaet fibre-cement sheet (compressed) 1680 kJ/(m3 K)

</div>

<div id="lit_palm_csd_25_10">

PALM Developers (2025). *palm_csd – PALM create static driver, mitgeliefert mit PALM 25.10.1 (packages/static_driver/palm_csd)*. — Lokal gelesen in ~/dev/\_palm_src, Commit d0c15822: palm_csd/vegetation.py (CanopyGenerator.generate_tree, add_tree_to_3d_fields, Tree.shape), data/tree_defaults.csv (Kopf: Kronendurchmesser, Hoehe, Stammdurchmesser aus Berliner Baumstatistik; LAI, Kronenverhaeltnis, Profilparameter als ‘missing’ markiert), docs/vegetation.md. GPLv3, nicht Teil des Repos.

</div>

<div id="lit_palm_source25101">

PALM Model System (o. J.). *PALM Model System* \[Offizielles oeffentliches GitLab-Repository, Version 25.10.1\]. https://gitlab.palm-model.org/releases/palm_model_system/-/tree/d0c15822d0c60a665445286b3036ac04eef7a3d6 — Commit d0c15822d0c60a665445286b3036ac04eef7a3d6. urban_surface_mod.f90 und slurb_mod.f90 direkt gelesen; land_surface_model_mod.f90 (soil_pars, pavement_pars, pavement_subsurface_pars) und radiation_model_mod.f90 (albedo_pars) am 2026-11-12 im lokalen Quellstand desselben Commits gelesen; siehe pruefnotiz-offene-verfahren.md. Keine eigene Ausfuehrung

</div>

<div id="lit_palm_src_docs_25_10">

PALM Developers (2025). *PALM model system 25.10.1, mitgelieferte Dokumentation (packages/palm/model/docs/content) und Quellcode*. — Lokal gelesen in ~/dev/\_palm_src, Commit d0c15822d0c60a665445286b3036ac04eef7a3d6 (git get-tar-commit-id). Zitierte Dateien sind in docs/palm/sparsamer-aufbau-100m.md mit Pfad angegeben. Kein Teil des Repos (GPLv3).

</div>

<div id="lit_pfafferott2021">

Pfafferott, J., Rißmann, S., Sühring, M., Kanani-Sühring, F., & Maronga, B. (2021). Building indoor model in PALM-4U: indoor climate, energy demand, and the interaction between buildings and the urban microclimate. *Geoscientific Model Development, 14*, 3511–3519. https://doi.org/10.5194/gmd-14-3511-2021 — Am Original geprüft (Claude, 23.12.2026). S. 3515, Abschn. 2, heavyweight construction: „mortar plaster – thermal insulation composite system – concrete – plaster (heavyweight construction) from outside to inside“.

</div>

<div id="lit_pocock2010">

Pocock, M. J. O., Evans, D. M., & Memmott, J. (2010). The impact of farm management on species-specific leaf area index (LAI): farm-scale data and predictive models. *Agriculture, Ecosystems & Environment, 135*, 279–287. https://doi.org/10.1016/j.agee.2009.10.006 — Tabelle 1 (mittlerer LAI je Lebensraum), Tabelle 3 (LAI-Regressionen für Gras, halbnatürliche Vegetation und Hecken); Vorzeichen der Heckensteigungen an Tabelle 1 geprüft

</div>

<div id="lit_seai_deap">

Sustainable Energy Authority of Ireland (o. J.). *DEAP Guide: Thermal conductivity* \[Webseite\]. https://deapguide.seai.ie/fabric/heat-loss-u-value/thermal-conductivity — Tabelle Dichte und Waermeleitfaehigkeit; als Quellen genannt TGD L (2022), CIBSE Guide A, IS EN ISO 10456. Gelesen: clay tiles, fibre cement slates, felt bitumen layers

</div>

<div id="lit_steico_wdvs_mineralisch">

STEICO SE (2026). *Verarbeitung WDVS auf mineralischem Untergrund* \[Verarbeitungsanleitung, Version 2, Stand 2026-07-23, Feldkirchen\]. https://www.steico.com/fileadmin/user_upload/importer/downloads/verarbeitungsanleitungen_steico_wdvs/STEICO_handling-instruction_ewi-masonry_DEU_de_i.pdf — Am Original geprüft (Claude, 23.12.2026). S. 5: Armierungsputz 7 mm anzustreben; S. 22: Armierungslage mind. 5, max. 7 mm; S. 24: Oberputz ca. 1 mm. Herstelleranleitung für ein bestimmtes System.

</div>

<div id="lit_tartarini2020">

Tartarini, F., & Schiavon, S. (2020). pythermalcomfort: A Python package for thermal comfort research. *SoftwareX, 12*, Artikel 100578. https://doi.org/10.1016/j.softx.2020.100578

</div>

<div id="lit_ubakus_bitumen">

ubakus.de (o. J.). \*U-Wert-Rechner, Baustoff `Dichtbahn, Bitumen''* [Baustoffdatenbank im U-Wert-Rechner, Kategorie Dichtbahnen, Folien]. https://www.ubakus.de/u-wert-rechner/ — Im Rechner gelesen: 0,23 W/(m K), 1100 kg/m3, 1000 J/(kg K), Emissionsgrad 0,9, mu 50000; Angabe`Technische Daten gemaess DIN EN ISO 10456:2010-05’’; Datensatz zuletzt am 7.12.2013 bearbeitet

</div>

<div id="lit_zheng2021les">

Zheng, X., Montazeri, H., & Blocken, B. (2021). Large-eddy simulation of pollutant dispersion in generic urban street canyons: Guidelines for domain size. *Journal of Wind Engineering and Industrial Aerodynamics, 211*, Artikel 104527. https://doi.org/10.1016/j.jweia.2021.104527 — Geprueft 2026-11-11 an Forschungsportal Heriot-Watt (Abstract), X-MOL (DOI, Datum) und Bibliothekskatalog (Band). LES einer 2,5D-Strassenschlucht, quer periodisch: Mindestbreite 2,5H; empfohlen Hoehe 7,5H, luv 5H, lee 10H (H = Dachhoehe).

</div>
