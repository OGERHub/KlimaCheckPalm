# Zugangsmodell 2: Zugänge, Projekte, Bereiche

Stand: 25.11.2026. Die Regeln stehen im Modul `web/klimacheck_web/zugaenge.py` (ohne Web-Abhängigkeiten,
`web/tests/test_zugaenge.py`). Der Server wählt das Modell nach der Nutzerdatei: Steht dort `"version": 2`,
gelten Login und Passwort und die Regeln unten (`web/tests/test_zugaenge_web.py`); sonst weiter das
Tokenmodell aus [Unterrichtsprofile](unterrichtsprofile.md). Die gezielte Freigabe in Modell 2
wird in der jeweiligen Projektzeile verwaltet. Freigaben fertiger Läufe folgen den Szenarien.

## Begriffe

- **Zugang**: Login und Passwort (scrypt-Hash, kein Klartext). Ein Zugang kann eine Person oder eine Gruppe
  sein; Gruppen teilen ihr Passwort selbst. Login für Personen: erster Buchstabe des Vornamens und
  Nachname, klein geschrieben (`mmuster` für Max Muster). Jeder Zugang hat ein **Profil** (nur Fähigkeiten: Assistent,
  Lernpfad, Rechnen …), einen **Bereich** und optional den Schalter **Beobachter**.
- **Projekt**: hat genau einen Eigentümer-Zugang (oder keinen: dann nur Admin), einen Bereich und eine
  **Freigabe** seines Ist-Zustands für einen Bereich oder alle angemeldeten Zugänge. **Szenariofreigaben**
  legen zusätzlich je Zugang eine Liste sichtbarer Szenarien und eine Auswahl bearbeitbarer Szenarien fest.
- **Bereich**: Gruppe von Zugängen und Projekten mit optionaler Obergruppe (z. B. `steinmuehle` unter
  `lehre_schule`; `lehre_uni`). Das Feld ist für spätere Unteradmins je Bereich vorgesehen.
- **Legacy** (`legacy_hof`): gehört zum Standardzugriff. Der **Stamm** (Ist und ausgewählte Läufe) ist schreibgeschützt;
  alles, was ein Zugang davon ableitet, gehört nur ihm.

## Wer sieht was

| Rolle im Projekt | Szenarien | Läufe | Bearbeiten |
| --- | --- | --- | --- |
| Eigentümer | alle | alle | alles; das Ist nur, solange es nicht freigegeben und keine Kopie ist |
| Legacy | Stamm und eigene | Stammläufe und eigene | nur eigene Ableitungen |
| Vorlage (Ist freigegeben für alle oder für den eigenen Bereich) | Ist | fertige Ist-Läufe | nichts; kopieren in ein eigenes Projekt |
| Gezielte Szenariofreigabe | unter **Sichtbar** gewählt | fertige Läufe dieser Szenarien | unter **Bearbeitbar** gewählt und vom Profil erlaubt |
| Beobachter | alle | alle | nichts |
| sonst | – | – | – |

Bei Standardzugriff sieht ein Zugang auch eigene Läufe. Bei gezielter Freigabe bestimmt die
Szenarioliste, welche Läufe des Projekts sichtbar sind. Admin ist ein eigener Login mit „Ansicht als
Zugang X“. **Nur zugewiesene Projekte** beschränkt die Projektliste auf die gezielten Freigaben.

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

Admin → Nutzer zeigt im Modell 2 die Nutzertabelle (Login, Alias, Rolle als „Titel (Kennung)“, Zahl der
Abweichungen, aktiv, PALM-Expertenmodus), darunter Projekte (Eigentümer, Bereich, Freigabe), Bereiche (mit
Obergruppe) und den Legacy-Stamm. Ein Klick auf einen Nutzer öffnet Rolle, Alias, Bereich, Zugriffsmodus,
Startprojekt, Beobachter, aktiv, Expertenmodus, Passwort neu, Ansicht als und Entfernen sowie den Profileditor
der Rolle (seit 14.12.2026, Schritt 2). Felder der Rolle sind dort grau; ein geändertes Feld ist eine Abweichung
dieses Nutzers und lässt sich je Feld zurücknehmen. **Nutzer speichern** schreibt nur die Abweichungen, nie die
Rolle; eine Änderung der Rolle unter **Admin → Rollen** wirkt bei allen ihren Nutzern außer in abweichenden
Feldern. Jede Aktion gilt sofort. Startpasswörter erscheinen nur in der Antwort der
Aktion und werden nicht gespeichert.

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
  Zugang verwenden. Gäste, Beobachter und „Ansicht als“ verwenden die Oberfläche lesend.
  Nach dem Entzug lassen sich sichtbare Expertenrezepte und Ergebnisse weiter lesen. Für Bau, Start und
  erneutes Einreihen ab einer Sicherung ist die Freigabe erforderlich. Bereits eingereihte und laufende
  Aufträge folgen weiter den bestehenden Regeln.
- **Neues Projekt** (Oberfläche: Meine Arbeit → „Als eigenes Projekt kopieren“): Kopie eines sichtbaren Ist
  (Vorlage, Legacy oder eigenes Projekt). Das neue Projekt teilt Basismodell, Pläne und Klima des Standorts;
  Varianten und Läufe sind eigen. **Leeres Projekt** erzeugt ein eigenes Standortpaket mit
  Kartierungsszenario und amtlichem Luftbild als Vorlage. [Schulhof kartieren](anleitung.md#schulhof-am-luftbild-kartieren)

## Verwaltungstutorial für den Alltag

Öffne **Admin → Nutzer → Zugänge bearbeiten**. In der oberen Tabelle wählst du einen Nutzer und stellst
Rolle, Zugang und Abweichungen ein. In der Tabelle **Projekte** darunter legst du fest, wer ein Projekt bearbeitet und wer
seine Vorlage sieht. Weiter unten pflegst du die **Bereiche**. Speichere einen Nutzer mit **Nutzer speichern**,
Projekte und Bereiche mit dem Knopf in der jeweiligen Zeile. Die neue Zuordnung gilt ab der nächsten Anfrage.

| Was du erreichen willst | Wo du es einstellst |
| --- | --- |
| Eine Person oder Gruppe soll Varianten bearbeiten | **Projekte → Eigentümer** |
| Ein Kurs soll denselben Ausgangszustand sehen | **Projekte → Bereich** und **Freigabe → Bereich**. Beim Kurszugang denselben Bereich setzen |
| Alle angemeldeten Zugänge sollen den Ausgangszustand sehen | **Projekte → Freigabe → alle** |
| Ein Zugang soll rechnen oder exportieren dürfen | **Nutzer → Rolle** oder im Editor unter **Rechte** als Abweichung. Das Projekt muss für den Zugang verfügbar sein |
| Ein Zugang soll RANS oder eigene PALM-Parameter verwenden | Rolle Forschung, **Nutzer → PALM-Expertenmodus** anhaken und **Nutzer speichern** |
| Jemand soll projektübergreifend prüfen können | **Nutzer → Beobachter**. Der Zugang verwendet die Oberfläche lesend |
| Du willst eine Freigabe kontrollieren | **Nutzer → Ansicht als** und anschließend **Ansicht beenden** |

### Gezielte Projekt- und Szenariofreigaben

Beispiel. Ein Zugang soll **P1** und **P17** sehen, mit den Szenarien **X**, **Y** und **Z** im
jeweiligen Projekt. Er soll **Z** bearbeiten und in **P17** starten.

1. Öffne **Admin → Nutzer → Zugänge bearbeiten → Projekte**. Bei **P1** auf
   **Szenariofreigaben** klicken und den Zugang auswählen.
2. Für **X**, **Y** und **Z** die Spalte **Sichtbar** ankreuzen. Für **Z** zusätzlich
   **Bearbeitbar** ankreuzen und mit **Szenariofreigaben speichern** übernehmen.
3. In der Zeile von **P17** entsprechend einstellen. Jedes Projekt hat seine eigene Liste.
   **Ist** kannst du als lesbare Referenz hinzufügen. Der Ist-Stand bleibt geschützt.
4. Oben in der Zugangszeile als **Zugriffsmodus** **Nur zugewiesene Projekte** wählen, als **Startprojekt**
   **P17** wählen und **Speichern**. Beim Öffnen verwendet KlimaCheck **Ist**, falls es
   sichtbar ist, sonst das erste freigegebene Szenario des Startprojekts.
5. Mit **Ansicht als** kontrollierst du die Projekt- und Szenarioauswahl. Prüfe das
   Bearbeiten beim normalen Login mit einem Profil, das **Szenarien bearbeiten** erlaubt,
   und ausgeschaltetem **Beob.**-Schalter.

Im Standardzugriff gilt im eigenen Projekt die Eigentümerrolle auch bei einer zusätzlichen
Szenariofreigabe. Für fremde Projekte bestimmt die gezielte Freigabe, welche Szenarien sichtbar
oder bearbeitbar sind. Mit **Nur zugewiesene Projekte** gilt diese Einschränkung auch im eigenen
Projekt, und die Projektliste enthält ausschließlich gezielt freigegebene Projekte. Im Standardzugriff
gelten außerdem die klassischen Ist-Freigaben und Legacy. Wenn du alle Sichtbar-Häkchen löschst
und speicherst, greift im Standardzugriff wieder die sonstige Projektrolle. Im Modus **Nur zugewiesene
Projekte** verschwindet das Projekt aus der Liste.

**Bearbeitbar** erlaubt das Ändern von Beschreibung und Lernziel sowie das Setzen und
Zurücknehmen von Maßnahmen im ausgewählten Szenario. Diese Freigabe hält das Original im
selben Projekt. Projektanlage, Planpflege und Rechenaufträge stehen im Zugriffsbereich
des Eigentümers und des Admins. Fertige Läufe zu sichtbaren Szenarien können mit den
entsprechenden Profilrechten gelesen werden.

### Externe Fachgäste

1. Unter **Admin → Nutzer → Zugang anlegen** den Login `palm_gast` mit dem Profil
   **Forschung** und **Gast (nur lesen)** anlegen. Das einmal angezeigte Startpasswort getrennt
   vom Anmeldelink weitergeben. Der Gastmodus beschränkt die Profilrechte automatisch.
2. Unter **Projekte → Szenariofreigaben** bei **Liebigstraße** das Szenario `ist` und bei
   **OpenData Steinmühle** die Szenarien `ist` und `dc_entsiegelung` als **Sichtbar** speichern.
   Der Legacy-Hof erscheint automatisch mit seinen kuratierten Szenarien und fertigen Stammläufen.
   Projekte wie der Liebigstraßen-Kurs brauchen für diese Begutachtung keine Freigabe.
3. **OpenData Steinmühle** als Startprojekt speichern. Mit **Ansicht als** die drei Einträge
   kontrollieren. Danach mit dem Gastkonto in einer privaten Browsersitzung die Anmeldung, die
   Ergebniskarten und die verfügbaren Laufberichte prüfen.
4. Für den Einstieg eignet sich das dokumentierte OpenData-Paar
   `kc_opendata_steinmuehle_ist_ofl_3` und `kc_opendata_steinmuehle_dc_entsiegelung_ofl_3`.
   In Liebigstraße zeigt `kc_liebig_ist_3` einen fertigen LES-Lauf. Die fachliche Einordnung
   dieses älteren Falls steht in der [Entwicklungsanalyse](../../todo-analyse.md).

Gäste können vorhandene Ergebnisse betrachten, vergleichen und gespeicherte Laufberichte öffnen.
Die API sperrt Rechenaufträge, Änderungen, Batches, Exporte und Diagnosedownloads. Pro Webprozess
können Gäste zusammen bis zu vier Karten- und Auswertungsanfragen gleichzeitig ausführen. Weitere
Anfragen erhalten HTTP 429. Eine Zeitreihenabfrage ist auf 16 Orte begrenzt. Nach dem Termin
beendet **Aktiv** ausschalten die laufenden Gastsitzungen.

### 1. Ein neues Projekt für eine Person anlegen

Beispiel für eine eigene Auswertung am Standort MOF-sapflow.

1. Öffne als Admin **Untersuchungsgebiet**, wähle **MOF-sapflow** und klicke auf **+ Projekt**.
   Vergib eine Kennung, etwa `mof_auswertung`, und einen Titel, etwa „MOF · Auswertung“.
2. Öffne **Admin → Nutzer → Zugänge bearbeiten**. Lege den Zugang bei Bedarf unter
   **Zugang anlegen** mit Login, Profil und Bereich an. Gib das einmal angezeigte Startpasswort
   der vorgesehenen Person auf einem vereinbarten Weg weiter.
3. Wähle in **Projekte** in der Zeile des neuen Projekts den vorgesehenen Login, etwa `gisma`,
   als **Eigentümer**. Setze **Freigabe** auf **keine** und speichere die Zeile.
4. Prüfe über **Ansicht als**, ob das Projekt unter **Meine Projekte** erscheint. Der Eigentümer
   kann mit einem passenden Profil im Projekt ein Szenario anlegen und bearbeiten.
5. Zum Arbeiten wählt die Person im Projekt **Szenario**, vergibt einen Namen, wählt unter
   **Kopie von** den Ausgangsstand, setzt **Typ** und mindestens einen **Tag** und klickt auf
   **Anlegen**. Maßnahmen in dieser Variante werden automatisch gespeichert.

Das neue Projekt erbt Basismodell, Pläne und kuratiertes Klima vom Standort. Eigene Varianten
und Läufe entstehen im neuen Projekt. Wenn die Person die bereits vorhandenen Varianten des
**Originalprojekts** bearbeiten soll, setze sie als Eigentümer in dessen Zeile ein.

### 2. MOF-sapflow als geschützte Vorlage bereitstellen

1. Wähle in **Projekte** die Zeile **MOF-sapflow (mof_sapflow)**.
2. Setze **Eigentümer** auf **— nur Admin —**. Damit bleibt die Pflege des Originals beim Admin.
3. Wähle **Freigabe → alle** und speichere. Angemeldete Nutzer sehen **Ist** und fertig gerechnete
   Ist-Läufe als Vorlage. Die Varianten `palm_baeume` und `saeulen_3d` bleiben beim Original und
   sind für Nutzer mit Vorlagenzugriff ausgeblendet.
4. Wer selbst arbeiten soll, öffnet **Meine Arbeit**, wählt **MOF-sapflow** als Vorlage, gibt einen
   Titel ein und klickt auf **Als eigenes Projekt kopieren**. Das zugewiesene Profil muss das
   Anlegen von Szenarien erlauben. Danach steht die Kopie unter **Meine Projekte**.

Eine solche Projektkopie beginnt mit dem Ist-Stand der Vorlage. Soll eine bereits ausgearbeitete
Variante in einem anderen Projekt am selben Standort weiterverwendet werden, exportiere diese
Variante unter **Szenario → Export** als JSON und importiere sie im Zielprojekt unter neuem
Namen. KlimaCheck prüft die Maßnahmen gegen dessen Basismodell.

### 3. Eine Vorlage nur für einen Kurs oder eine Schule freigeben

1. Lege unter **Bereiche** bei Bedarf einen Bereich an, zum Beispiel „Lehre Universität“.
2. Wähle in der Tabelle **Zugänge** für die teilnehmenden Logins den vorgesehenen Bereich.
   Speichere jede geänderte Zeile.
3. Wähle in der Zeile des Vorlagenprojekts denselben **Bereich** und **Freigabe → Bereich**.
   Setze den Eigentümer auf den für die Vorlage verantwortlichen Zugang oder auf
   **— nur Admin —** und speichere.
4. Prüfe mit **Ansicht als** einen passenden Zugang und danach einen Zugang aus einem anderen
   Bereich ohne Eigentum oder Beobachterrechte. In der ersten Ansicht erscheint die Vorlage,
   in der zweiten bleibt sie außerhalb der Projektliste.

KlimaCheck vergleicht die direkt zugewiesenen Bereiche von Projekt und Zugang. Eine
**Obergruppe** organisiert die Bereichsliste. Die Freigabe **Bereich** gilt für die Mitglieder
des jeweils eingestellten Bereichs.

### 4. Gemeinsam oder getrennt im Kurs arbeiten

**Gemeinsam in einem Projekt.** Lege einen Gruppenzugang an, etwa `bachelor2026`, und mache ihn
zum Eigentümer eines eigenen Kursprojekts. Alle, die sich mit diesem Login anmelden, arbeiten
im selben Projekt und können die dortigen Varianten mit entsprechendem Profil bearbeiten.
Mit **Freigabe → keine** bleibt die Kursarbeit beim Gruppenzugang und beim Admin, zuzüglich
etwaiger Beobachter. Im Beispiel **Liebigstraße: Uni-Kurs 2026** ist das genau die Rolle des
Gruppenzugangs. Das ursprüngliche Projekt **KAM_Liebigstrasse** bleibt separat verwaltet.

**Getrennte Abgaben.** Lege für jede Person oder Kleingruppe einen eigenen Login an und gib
allen dieselbe **Ist**-Vorlage über den Bereich frei. Jede Person oder Gruppe legt über
**Meine Arbeit → Als eigenes Projekt kopieren** ihre private Kopie an. Alternativ legt der
Admin die Einzelprojekte an und ordnet jeder Kopie genau einen Eigentümer zu. Der Bereich
steuert die Sicht auf die Vorlage. Die Schreibrechte folgen dem jeweiligen Eigentümer.

### 5. Ergebnisse lesend prüfen

- Für eine **Ist-Vorlage mit fertigen Läufen** verwende die Projektfreigabe **Bereich** oder **alle**.
- Für eine **projektübergreifende Prüfung** aktiviere beim vorgesehenen Login **Beob.** und speichere.
  Beobachter erhalten zusätzlich lesenden Zugriff auf Projekte, die ihnen sonst verborgen wären.
  Bei Projekten, für die der Login bereits Vorlagenzugriff hat, bleibt die Auswahl auf den Ist-Stand
  beschränkt. Prüfe die genaue Sicht über **Ansicht als**.
- Für die **gezielte Übergabe eines Variantenlaufs** exportiere das Ergebnis als ZIP, sofern es
  fertig und in der Oberfläche verfügbar ist und das Profil den Export erlaubt. Die
  Projektfreigabe im Zugangsmodell 2 ist auf **Ist** und dessen fertige Läufe zugeschnitten.

Die gemeinsame Basis **Legacy** ist ein Sonderfall. Alle Zugänge sehen den Stamm mit den dafür
ausgewählten Szenarien und Läufen. Eigene Ableitungen dort bleiben dem jeweiligen Zugang
zugeordnet. Die Stammliste verwaltest du unter **Legacy-Stamm**.

### 6. Zugang pausieren, Passwort ersetzen oder Projekt übergeben

- **Vorübergehend sperren.** Entferne in der Zugangszeile den Haken bei **aktiv** und speichere.
  Die bestehenden Sitzungen enden. Das Konto und sein Projekteigentum bleiben erhalten.
- **Passwort ersetzen.** Öffne in der richtigen Zeile **Passwort neu**, gib dein gewähltes Passwort zweimal ein
  und klicke **Passwort setzen**. Für ein Zufallspasswort lass beide Felder leer. Ein Zufallspasswort
  wird einmal angezeigt. Mit dem Speichern enden die bisherigen Sitzungen.
- **Projekt übergeben.** Wähle in der Projektzeile den neuen **Eigentümer** und speichere.
  Prüfe danach, welche **Freigabe** für den bisherigen Zugang gelten soll. Die Projektdateien
  bleiben am selben Ort.
- **Konto entfernen.** Übertrage zuerst jedes Projekt aus **Eigene Projekte** oder stelle es auf
  **— nur Admin —**. Klicke dann in der Zugangszeile auf **Entfernen** und bestätige. Die Dateien
  bleiben erhalten. Ein später neu angelegter Login erhält eine neue interne Kennung.

### Standorte und Projekte archivieren

**Admin → Standorte und Projekte** zeigt die aktiven Einträge und das Archiv.
Mit **Archivieren** wird der gewählte Eintrag in die Gruppe **Archiv** der
Standortauswahl verschoben. Beim Öffnen wird ein aktives Projekt bevorzugt.
Vorhandene Direktlinks und die manuelle Auswahl im Archiv funktionieren für
berechtigte Zugänge weiter. Mit **Wiederherstellen** kommt der Eintrag zurück
in die aktive Liste.

Der Archivstatus gilt für den einzelnen Eintrag. Verwendet ein aktives Projekt
das Basismodell eines archivierten Standorts, kann es dieses weiter laden.
Projektdateien, laufende Aufträge, Ergebnisse und Freigaben bleiben erhalten.
Der Status steht in `KC_DATEN/gemeinsam/projektarchiv.json` und gehört zur Sicherung
der Installation.

### Fertige Standorte und Szenarien übernehmen

Ein fertiges **Standortpaket** in einen neuen Ordner
`KC_DATEN/projekte/<kennung>/paket/` kopieren. `paket.json` und die
zugehörigen Raster liegen direkt in diesem Ordner. Wenn bereits ein
vollständiges Projekt mit `projekt.json`, `paket/` und `varianten/`
vorliegt, den Projektordner als Ganzes unter `KC_DATEN/projekte/` ablegen.
KlimaCheck erkennt neue Standortpakete beim Neuladen der Weboberfläche.
In einer Installation mit Nutzerkonten die Freigabe des neuen Projekts
unter **Admin → Nutzer → Projekte** einstellen.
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
| Projekt fehlt beim gewünschten Login | **Eigentümer** in der Projektzeile. Bei **Freigabe → Bereich** zusätzlich prüfen, ob Projekt und Login exakt denselben Bereich haben |
| Das Projekt erscheint, aber im Szenariomenü steht nur **Ist** | Der Login sieht das Projekt als Vorlage. Für eigene Arbeit **Meine Arbeit → Als eigenes Projekt kopieren** wählen |
| Maßnahmen, Rechnen oder Export fehlen | **Profil**, Rolle im Projekt und **Beob.** prüfen. **Ansicht als** dient der lesenden Kontrolle. Die Schreibprobe erfolgt mit dem vorgesehenen Zugang |
| Ein erwarteter Lauf erscheint beim Vorlage-Nutzer nicht | Im Original prüfen, ob der Lauf zu **Ist** gehört und fertig ist |
| Ein früheres Szenario fehlt in der aktiven Liste | In der Szenarioauswahl unter **Archiv** nachsehen. Für eine frühere Fassung **Eigene Versionen laden** öffnen |

## Zugangsdatei und Modell 1

Seit 13.12.2026 gibt es nur das Zugangsmodell 2 ([Entscheidung](../../../DECISIONS.md)). Das frühere Modell 1
(Tokens je Person oder Gruppe, Selbstregistrierung, Direktlink `/anmelden#token=…`, alte Nutzertabelle,
Einzelfreigabe von Läufen) ist entfallen, ebenso `scripts/zugaenge_migrieren.py`. Die Zugangsdateien von Betrieb und
Entwicklungsinstanz waren vorher umgestellt (21.11.2026).

`web/starten.sh` prüft vor dem Start die Zugangsdatei (`KC_BENUTZER`, standardmäßig
`~/.config/klimacheck/benutzer_profile.json`). Fehlt sie, liegt sie im Modell 1 vor oder ist sie ungültig, bricht der
Start mit Datei und Hinweis ab, auf Deutsch und Englisch, ohne Inhalte der Datei. Einen stillen Rückfall auf eine
leere Datei gibt es nicht. Die Ersteinrichtung (`bash install/04_klimacheck.sh`) legt eine leere Zugangsdatei im
Zugangsmodell 2 an (Dateirechte 0600); eine vorhandene Datei bleibt unberührt.

Eine noch vorhandene Datei im Modell 1 lässt sich mit dem Migrationsskript aus dem letzten Stand vor der Entfernung
umstellen; es liegt in der Versionsgeschichte:

```bash
git show 4cca3f5:scripts/zugaenge_migrieren.py > /tmp/zugaenge_migrieren.py
```

Die Beschreibung von Plan und Ablauf steht in derselben Fassung dieser Seite:
`git show 4cca3f5:docs/web/de/zugaenge.md`.
