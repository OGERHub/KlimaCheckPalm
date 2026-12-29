# Zugangsmodell 3: Zugänge, Projektleitung, Mitglieder, Teilen

Stand: 14.12.2026 (Nutzerverwaltung Schritt 3b). Die Regeln stehen im Modul `web/klimacheck_web/zugaenge.py`
(ohne Web-Abhängigkeiten, `web/tests/test_zugaenge.py`, `web/tests/test_zugaenge_web.py`). Die Zugangsdatei trägt
`"version": 3`; eine Datei im Modell 2 lässt den Start mit Meldung und Umstellbefehl abbrechen
([Zugangsdatei](#zugangsdatei-und-modell-1)).

## Begriffe

- **Zugang**: Login und Passwort (scrypt-Hash, kein Klartext). Ein Zugang kann eine Person oder eine Gruppe
  sein; Gruppen teilen ihr Passwort selbst. Login für Personen: erster Buchstabe des Vornamens und
  Nachname, klein geschrieben (`mmuster` für Max Muster). Jeder Zugang hat eine **Rolle** (Werkzeuge und Rechte,
  [Admin → Rollen](adminhilfe.md#rolle-bearbeiten-und-einzelne-nutzer-abweichen-lassen)), optional ein
  **Startprojekt** und den Schalter **Gast (nur lesen)**.
- **Projekt**: hat höchstens eine **Projektleitung** (ohne Leitung: nur Admin), eine Liste von **Mitgliedern**
  (die Leitung ist immer Mitglied) und **Teilen** (`geteilt_mit`: niemand, `"alle"` oder eine Auswahl von Zugängen).
- **Geteilt**: Geteilte Zugänge sind keine Mitglieder. Sie sehen nur das Ist und seine fertigen Läufe und dürfen
  es als eigenes Projekt kopieren. „Alle“ gilt nicht für Gäste.
- **Eigentum und Freigabe (Schritt 4, 26.12.2026)**: Eine Variante gehört ihrem Ersteller. Mitglieder sehen das Ist,
  eigene und für das Projekt freigegebene Varianten. Freigeben und zurücknehmen können Ersteller und Projektleitung.
- **Variantenauswahl (Übergang)**: Eine vorhandene Auswahl sichtbarer und bearbeitbarer Varianten gilt zusätzlich
  weiter. `scripts/varianten_umstellen.py` nennt, wer ohne Auswahl Varianten verlöre, und schlägt Freigaben vor;
  `--anwenden` sichert die Zugangsdatei und setzt die vorgeschlagenen Freigaben.
- **Projektleitung ist Chef (26.12.2026)**: Im eigenen Projekt hat die Projektleitung bei Varianten und Läufen
  dieselben Möglichkeiten wie der Admin. Der Ersteller bleibt vermerkt. Gruppen stören sich trotzdem nicht: Mitglieder
  ändern nur eigene Varianten.
- **Höchste Höhen (26.12.2026)**: Je Projekt gibt es eine höchste Höhe für Bäume und eine für Gebäude, je 30 m, wenn
  nichts eingestellt ist (`zugaenge.hoehen`). Die Projektleitung stellt sie auf „Unterricht vorbereiten“ ein, der Admin
  auch in der Projektverwaltung. Die Werte gelten für Mitglieder in den Stufen Einfach und Unterricht und für Zugänge,
  deren höchste Stufe Einfach ist, auch im eigenen Projekt (`zugaenge.hoehengrenze_gilt`). Sie gelten nicht für den
  Admin, für Forschung und für die Lehrkraft als Projektleitung. Der Server prüft beim Setzen und Ändern
  (`speicher.hoehen_pruefen`): Baum, PALM-Baum (ohne eigene Höhe zählt der Wert der Gattung), Vegetation malen,
  Gebäude und Gebäude ändern; die Kronenbreite höchstens so groß wie der Wert für Bäume. Was im Ist und in
  vorhandenen Varianten steht, bleibt; ein schon höheres Gebäude behält seine Höhe, wird aber nicht höher.

## Wer sieht was

| Beziehung zum Projekt | Varianten | Läufe | Bearbeiten |
| --- | --- | --- | --- |
| Projektleitung | alle | alle | alle Varianten und Läufe wie der Admin: ändern, freigeben, archivieren, frühere Versionen laden; Läufe starten, abbrechen, weiterrechnen, archivieren, endgültig löschen (genaue Fallkennung als Bestätigung, Recht `laeufe_loeschen`); das Ist auch, wenn das Projekt geteilt oder eine Kopie ist, auch Materialien im Ist mit dem Materialeditor (nicht bei höchster Stufe Einfach) |
| Mitglied | Ist, eigene, freigegebene und laut Variantenauswahl | eigene und fertige Läufe sichtbarer Varianten | eigene Varianten (und laut Auswahl **bearbeitbare**); anlegen als Kopie von Sichtbarem; rechnen für eigene Varianten und das Ist, in jeder Stufe; das Ist ändern nie; in Stufe Einfach ein Lauf zur Zeit; Import, Upload, Pläne und Batch bleiben bei der Leitung |
| Geteilt | Ist | eigene und fertige Ist-Läufe | nichts; kopieren in ein eigenes Projekt |
| Gast als Mitglied | Ist, freigegebene und laut Variantenauswahl | fertige Läufe sichtbarer Varianten | nichts |
| Gast, geteilt | Ist | fertige Ist-Läufe | nichts |
| sonst | – | – | – |

Ein Projekt mit der Liste `geteilte_laeufe` (der frühere Legacy-Hof) zeigt Nicht-Leitenden nur diese Läufe und eigene.
Admin ist ein eigener Login mit „Ansicht als Zugang X“.

## Anmeldung

Beim ersten Besuch zeigt die Anmeldeseite die Einführung und das Formular in der ersten
passenden Browsersprache (Deutsch oder Englisch). Eine gespeicherte Wahl hat Vorrang.

Login und Passwort auf `/anmelden`. Die Sitzung (Cookie `kc_zugang2`, 30 Tage) ist mit dem Adminpasswort und dem
Passwort-Hash des Zugangs signiert: ein neues Passwort oder „aktiv“ aus beendet alle Sitzungen dieses Zugangs.
Höchstens zehn Fehlversuche je Adresse und Minute.
Die Kenntnisnahme der [Datenschutzhinweise](datenschutz.md#kenntnisnahme-bei-der-anmeldung) wird einmal je Fassung
gespeichert (Feld `hinweise` am Zugang: Prüfsumme der Seite, Datum). Das Kästchen erscheint erst nach richtigem
Login und Passwort (Antwort 409) und nur, solange die aktuelle Fassung nicht bestätigt ist; ein falsches Passwort
verrät davon nichts.

## Verwaltung

**Admin → Projekte** zeigt oben die Projekttabelle: Projekt (Kennung), Projektleitung, Zahl der Mitglieder und
Varianten, Ist bestätigt (Datum · SHA). Ein Klick auf eine Zeile öffnet **Projekt bearbeiten** mit Titel,
Projektleitung, Mitgliedern (Nutzer, Rolle, Variantenauswahl im Übergang, **×**), Teilen und den Ständen (Ist und
Variantenbaum mit Ersteller, nur Anzeige; Bearbeitung in Schritt 4). **+ Neues Projekt …** legt ein leeres Projekt an
und setzt die Leitung.

**Admin → Nutzer** zeigt die Nutzertabelle (Login, Alias, Rolle als „Titel (Kennung)“, Zahl der Abweichungen, aktiv,
PALM-Expertenmodus). Ein Klick auf einen Nutzer öffnet Rolle, Alias, Startprojekt, **Mitglied in**, Gast, aktiv,
Expertenmodus, Passwort neu, Ansicht als und Entfernen sowie den Profileditor der Rolle. Felder der Rolle sind dort
grau; ein geändertes Feld ist eine Abweichung dieses Nutzers. **Nutzer speichern** schreibt nur die Abweichungen,
nie die Rolle. Das Startprojekt ist eines der Projekte, in denen der Zugang Mitglied ist oder die mit ihm geteilt
sind; ohne Wahl startet er im ersten geleiteten Projekt. Jede Aktion gilt sofort. Startpasswörter erscheinen nur in
der Antwort der Aktion und werden nicht gespeichert.

- **Eigenes Passwort setzen**: Beim Anlegen oder unter **Passwort neu** das Passwort in beide Felder eingeben.
  Die Eingaben müssen übereinstimmen. Erlaubt sind 8 bis 200 Zeichen aus `A–Z`, `a–z`, `0–9` und
  `_-!"§$%&/()=?+#`. Jede dieser vier Gruppen muss mindestens einmal vorkommen.
  Zwei leere Felder erzeugen ein Zufallspasswort. Selbst gewählte Passwörter werden nach dem Speichern
  nicht angezeigt.
- **Ansicht als Zugang**: Der Admin sieht die Oberfläche in diesem Browser wie der Zugang, nur lesend; „Ansicht
  beenden“ im Adminbereich oder Abmelden hebt das auf.
- **PALM-Expertenmodus**: Die Freigabe ist für jeden Zugang zunächst aus. Nur der Admin vergibt sie, und nur in
  einer Rolle mit Expertenmodus (Vorlage Forschung). Der Nutzer kann ihn ausblenden und nach einer Warnung wieder
  einblenden. Sie gilt bei einer persönlichen
  Anmeldung mit einem aktiven Zugang, dessen Profil Rechnen und frei einstellbare Rechenwerte erlaubt.
  Das Profil muss den Forschungsablauf vorgeben oder zur Wahl stellen. Admins können den Modus im eigenen
  Zugang verwenden. Gäste und „Ansicht als“ verwenden die Oberfläche lesend.
  Nach dem Entzug lassen sich sichtbare Expertenrezepte und Ergebnisse weiter lesen. Für Bau, Start und
  erneutes Einreihen ab einer Sicherung ist die Freigabe erforderlich. Bereits eingereihte und laufende
  Aufträge folgen weiter den bestehenden Regeln.
- **Neues Projekt** (Oberfläche: Meine Arbeit → „Als eigenes Projekt kopieren“): Kopie des Ist eines geteilten
  oder selbst geleiteten Projekts; wer kopiert, leitet die Kopie. Das neue Projekt teilt Basismodell, Pläne und Klima des Standorts;
  Varianten und Läufe sind eigen. **Leeres Projekt** erzeugt ein eigenes Standortpaket mit
  Kartierungsszenario und amtlichem Luftbild als Vorlage. [Schulhof kartieren](anleitung.md#schulhof-am-luftbild-kartieren)


## Verwaltungstutorial für den Alltag

| Was du erreichen willst | Wo du es einstellst |
| --- | --- |
| Eine Person oder Gruppe soll ein Projekt führen und Varianten anlegen | **Projekte → Projektleitung** |
| Weitere Personen sollen im Projekt mitarbeiten | **Projekte → + Mitglied …** |
| Ein Kurs soll denselben Ausgangszustand sehen und kopieren | **Projekte → Teilen → Auswahl** mit den Kurszugängen, oder **alle** |
| Ein Zugang soll rechnen oder exportieren dürfen | **Nutzer → Rolle** oder im Editor unter **Rechte** als Abweichung |
| Ein Zugang soll RANS oder eigene PALM-Parameter verwenden | Rolle Forschung, **Nutzer → PALM-Expertenmodus** anhaken und **Nutzer speichern** |
| Jemand soll nur lesen | **Nutzer → Gast** und im Projekt als Mitglied eintragen oder das Projekt mit ihm teilen |
| Du willst die Sicht kontrollieren | **Nutzer → Ansicht als** und anschließend **Ansicht beenden** |

### 1. Ein neues Projekt für eine Person anlegen

1. **Admin → Projekte → + Neues Projekt …**: Titel, Kennung (etwa `mof_auswertung`), Standort und
   **Projektleitung** wählen und **Anlegen**. Fehlt der Zugang, vorher unter **Admin → Nutzer** anlegen und das
   einmal angezeigte Startpasswort auf einem vereinbarten Weg weitergeben.
2. Mit **Ansicht als** prüfen, ob das Projekt unter **Meine Projekte** erscheint.
3. Zum Arbeiten wählt die Person im Projekt **Szenario**, vergibt einen Namen, wählt unter **Kopie von** den
   Ausgangsstand, setzt **Typ** und mindestens einen **Tag** und klickt auf **Anlegen**.

### 2. Gemeinsam im Kurs arbeiten

Die Lehrkraft leitet das Kursprojekt. Die Kurszugänge (Personen oder Gruppenlogins) sind **Mitglieder**: jede Gruppe
legt eigene Varianten an und rechnet sie. Andere Gruppen sehen sie erst nach der Freigabe und können sie dann kopieren.
Die Lehrkraft sieht alle Varianten und Läufe.

### 3. Getrennte Abgaben

Das Vorlagenprojekt mit den Kurszugängen **teilen** (Auswahl oder alle). Jede Person legt über **Meine Arbeit → Als
eigenes Projekt kopieren** eine eigene Kopie an und leitet diese. Alternativ legt der Admin die Einzelprojekte an und
setzt je Kopie die Projektleitung.

### 4. Zugang pausieren, Passwort ersetzen, Leitung übergeben

- **Vorübergehend sperren.** Beim Nutzer **aktiv** abwählen und speichern. Die Sitzungen enden; Leitung und
  Mitgliedschaften bleiben.
- **Passwort ersetzen.** **Passwort neu** öffnen, das Passwort zweimal eingeben oder beide Felder für ein
  Zufallspasswort leer lassen. Die bisherigen Sitzungen enden.
- **Leitung übergeben.** Im Projekt eine andere **Projektleitung** wählen und speichern. Die bisherige Leitung bleibt
  Mitglied, bis du sie mit **×** austrägst.
- **Konto entfernen.** Zuerst die Leitung jedes geleiteten Projekts übergeben, dann beim Nutzer **Entfernen**. Die
  Dateien bleiben erhalten; der Zugang verschwindet aus Mitgliedern und Teilen.

### Externe Fachgäste

1. Unter **Admin → Nutzer** den Login, etwa `palm_gast`, mit der Rolle **Forschung** und **Gast (nur lesen)**
   anlegen. Das einmal angezeigte Startpasswort getrennt vom Anmeldelink weitergeben.
2. Unter **Admin → Projekte** den Gast in den zu begutachtenden Projekten als **Mitglied** eintragen oder diese
   Projekte mit ihm **teilen** (dann sieht er nur das Ist). „Teilen → alle“ gilt nicht für Gäste.
3. Ein **Startprojekt** wählen und mit **Ansicht als** die Projektliste kontrollieren.

Gäste können vorhandene Ergebnisse betrachten, vergleichen und gespeicherte Laufberichte öffnen.
Die API sperrt Rechenaufträge, Änderungen, Batches, Exporte und Diagnosedownloads. Pro Webprozess
können Gäste zusammen bis zu vier Karten- und Auswertungsanfragen gleichzeitig ausführen. Weitere
Anfragen erhalten HTTP 429. Eine Zeitreihenabfrage ist auf 16 Orte begrenzt. Nach dem Termin
beendet **Aktiv** ausschalten die laufenden Gastsitzungen.

### Gezielte Projekt- und Szenariofreigaben

Entfallen mit Schritt 3b (14.12.2026). Was früher Szenariofreigaben, Bereiche, Ist-Freigabe, Legacy-Stamm, Beobachter
und „Nur zugewiesene Projekte“ regelten, regeln jetzt Projektleitung, Mitgliedschaft und Teilen. Bestehende
Freigaben hat die Umstellung als Mitgliedschaft mit Variantenauswahl übernommen (siehe unten).

### Standorte und Projekte archivieren

**Admin → Standorte und Projekte** zeigt die aktiven Einträge und das Archiv.
Mit **Archivieren** wird der gewählte Eintrag in die Gruppe **Archiv** der
Standortauswahl verschoben. Beim Öffnen wird ein aktives Projekt bevorzugt.
Vorhandene Direktlinks und die manuelle Auswahl im Archiv funktionieren für
berechtigte Zugänge weiter. Mit **Wiederherstellen** kommt der Eintrag zurück
in die aktive Liste.

Der Archivstatus gilt für den einzelnen Eintrag. Verwendet ein aktives Projekt
das Basismodell eines archivierten Standorts, kann es dieses weiter laden.
Projektdateien, laufende Aufträge, Ergebnisse, Leitung und Mitglieder bleiben erhalten.
Der Status steht in `KC_DATEN/gemeinsam/projektarchiv.json` und gehört zur Sicherung
der Installation.

### Fertige Standorte und Szenarien übernehmen

Ein fertiges **Standortpaket** in einen neuen Ordner
`KC_DATEN/projekte/<kennung>/paket/` kopieren. `paket.json` und die
zugehörigen Raster liegen direkt in diesem Ordner. Wenn bereits ein
vollständiges Projekt mit `projekt.json`, `paket/` und `varianten/`
vorliegt, den Projektordner als Ganzes unter `KC_DATEN/projekte/` ablegen.
KlimaCheck erkennt neue Standortpakete beim Neuladen der Weboberfläche.
In einer Installation mit Nutzerkonten Leitung, Mitglieder und Teilen des neuen
Projekts unter **Admin → Projekte** einstellen.
[Inhalt eines Standortpakets](../../../spec/standortpaket.md#aufbau)

Eine **Szenario-JSON** über **Untersuchungsgebiet → Szenario → Import**
einlesen. Zuerst oben das Zielprojekt am passenden Standort auswählen.
Den gewünschten neuen Namen im Feld über **Anlegen** eingeben. Bleibt
das Feld leer, verwendet KlimaCheck den letzten Teil des Dateinamens nach
dem letzten Unterstrich. Vor dem Import einen Typ und mindestens einen Tag
angeben. Die JSON-Datei enthält
die Maßnahmen und ihre Koordinaten. Das ausgewählte Standortpaket liefert
das zugehörige Basismodell.

### 7. Szenarien sichern und zurückholen

| Anlass | Vorgehen |
| --- | --- |
| Aktuellen Stand einer Variante weitergeben oder extern ablegen | Projekt und Variante auswählen, **Szenario → Export** öffnen und die JSON-Datei sichern |
| Frühere Bearbeitung wieder aufnehmen | **Szenario → Gesicherte Version als neue Kopie verwenden → Eigene Versionen laden** öffnen, einen Stand wählen und unter einem neuen Namen **Anlegen** |
| Alte Variante aus der Arbeitsübersicht nehmen | **Szenario → Archivieren**. Die Variante bleibt im **Archiv** und kann dort über **Wiederherstellen** zurückgeholt werden |
| Betrieb nach einem Datenträgerausfall wiederherstellen | Projektdaten einschließlich Standortpaket und Verlauf, Profile, privates Zugangsregister und benötigte Jobs auf einem getrennten Medium sichern |

Die JSON-Datei aus **Export** enthält die Szenariodaten. Für ein vollständiges Backup braucht es
auch das Basismodell und gegebenenfalls die vom Projekt referenzierten Standortdaten. Im
Datenverzeichnis von MOF-sapflow liegen die Varianten unter
`projekte/mof_sapflow/varianten/` und der lokale Verlauf unter `varianten/.verlauf/`.
Beim Wiederherstellen einer früheren Version prüft KlimaCheck die gespeicherte Prüfsumme und
legt eine neue Variante an. Frühere Stände sind für Ersteller und Admin verfügbar.
[Szenariosicherung und Wiederherstellung](betriebsanleitung.md#frühere-szenariostände-sichern-und-wiederverwenden)

### Wenn ein Projekt, ein Szenario oder eine Aktion fehlt

| Beobachtung | Zuerst prüfen |
| --- | --- |
| Projekt fehlt beim gewünschten Login | Im Projekt unter **Mitglieder** oder **Teilen** eingetragen? Im Reiter Nutzer zeigt **Mitglied in** die Projekte |
| Im Szenariomenü steht nur **Ist** | Das Projekt ist mit dem Login geteilt. Für eigene Arbeit **Meine Arbeit → Als eigenes Projekt kopieren** oder als Mitglied eintragen |
| Ein Mitglied sieht nicht alle Varianten | Spalte **Varianten (Übergang)** in der Mitgliedertabelle |
| Maßnahmen, Rechnen oder Export fehlen | **Rolle**, **Gast** und die Beziehung zum Projekt prüfen. **Ansicht als** dient der lesenden Kontrolle |
| Ein früheres Szenario fehlt in der aktiven Liste | In der Szenarioauswahl unter **Archiv** nachsehen |

## Zugangsdatei und Modell 1

Seit 13.12.2026 gibt es kein Zugangsmodell 1 mehr, seit 14.12.2026 (Schritt 3b) liest der Server nur das
Zugangsmodell 3 ([Entscheidung](../../../DECISIONS.md)). `web/starten.sh` und die Bereitschaftsprüfung
(`install/pruefen.sh`, Rollen web und gesamt) prüfen vor dem Start die Zugangsdatei (`KC_BENUTZER`, standardmäßig
`~/.config/klimacheck/benutzer_profile.json`). Fehlt sie, ist sie ungültig oder liegt sie im Modell 1 oder 2 vor,
bricht der Start mit Datei und Hinweis ab, auf Deutsch und Englisch, ohne Inhalte der Datei. Einen stillen Rückfall
auf eine leere Datei gibt es nicht. Die Ersteinrichtung (`bash install/04_klimacheck.sh`) legt eine leere
Zugangsdatei im Zugangsmodell 3 an (Dateirechte 0600); eine vorhandene Datei bleibt unberührt.
`install/tests/test_neuinstallation.py` belegt den Weg von der leeren Installation zum ersten Projekt mit Mitglied.

Eine Datei im Modell 2 stellt `scripts/mitgliedschaft_umstellen.py` um, erst als Plan mit Änderungsliste, dann
nach Freigabe ihrer Prüfsumme:

```bash
.venv/bin/python scripts/mitgliedschaft_umstellen.py --zugaenge DATEI --daten DATENWURZEL --jobs JOBORDNER \
  --plan NEUER_ORDNER
.venv/bin/python scripts/mitgliedschaft_umstellen.py --zugaenge DATEI --daten DATENWURZEL --jobs JOBORDNER \
  --plan NEUER_ORDNER --anwenden --freigabe SHA256
```

Die Änderungsliste vergleicht je Zugang die sichtbaren Varianten und Läufe vorher und nachher; Einträge ohne
Katalogprojekt und ohne Daten entfallen. Für Modell 1 liegt das Migrationsskript in der Versionsgeschichte:
`git show fb9106e:scripts/zugaenge_migrieren.py`.
