# Admin-Hilfe

## Admin-Rezepte für den Alltag

Die Pfade beziehen sich auf dieselbe Instanz, in der du angemeldet bist.
In den API-Beispielen ersetzt du Platzhalter wie `PROJEKT` und `FALLKENNUNG`.
Die JSON-Beispiele sind die Daten der jeweils genannten Anfrage.

### Projekt anlegen, Leitung und Mitglieder festlegen

1. Unter **Admin → Nutzer** Login und Rolle wählen, bei Bedarf **Gast (nur lesen)** anhaken
   und **Zugang anlegen**. Bei einem eigenen Passwort beide Felder ausfüllen. Zwei leere
   Felder erzeugen ein einmal angezeigtes Startpasswort.
2. Unter **Admin → Projekte** auf **+ Neues Projekt …** klicken, Titel, Kennung, Standort
   und **Projektleitung** wählen und **Anlegen**. Ein vorhandenes Projekt öffnest du mit
   einem Klick auf seine Zeile.
3. Unter **Mitglieder** mit **+ Mitglied …** weitere Zugänge eintragen. Was ein Mitglied darf, bestimmt seine Rolle:
   Es legt eigene Varianten an, ändert und rechnet sie und rechnet auch das Ist, ändert es aber nicht. Es sieht das
   Ist, eigene und für das Projekt freigegebene Varianten und deren fertige Läufe. Freigeben können der Ersteller und
   die Projektleitung (Schalter **Für das Projekt freigeben** am Szenario). Die Projektleitung ist im Projekt Chef: Sie
   hat bei Varianten und Läufen dieselben Möglichkeiten wie der Admin, auch beim Ist (Materialeditor im Ist, endgültiges
   Löschen von Läufen ihres Projekts mit der genauen Fallkennung). In der Stufe Einfach hat jeder
   Zugang höchstens einen wartenden oder laufenden Lauf. Import, Upload, Pläne und Batch bleiben bei der
   Projektleitung; die mitgelieferte Rolle **Lehrkraft** (`lehrkraft`) darf Pläne hochladen. Bestehende Zugangsdateien: vorher
   `scripts/varianten_umstellen.py` ohne `--anwenden` aufrufen; es zeigt die Liste und schlägt Freigaben vor, damit
   kein Mitglied eine bisher sichtbare Variante verliert. `--anwenden` sichert die Datei und setzt die Freigaben.
   Unter **Höchste Höhen** (eingeklappt) stellst du für das Projekt die höchste Höhe für Bäume und für Gebäude ein,
   ohne Eingabe je 30 m ([Anleitung](anleitung.md#hoehen)).
   Mit **×** trägst du ein Mitglied aus; die Leitung bleibt Mitglied.
4. Unter **Teilen** festlegen, wer den Ist-Stand lesen und als eigenes Projekt kopieren
   darf: **niemand**, **alle** (angemeldete Zugänge ohne Gäste) oder eine **Auswahl**.
   Geteilte sind keine Mitglieder. **Speichern** übernimmt Titel, Leitung und Teilen.
5. Im Reiter **Nutzer** zeigt der Nutzer unter **Mitglied in** seine Projekte. Dort das
   **Startprojekt** wählen und **Nutzer speichern**. **Ansicht als** prüft die Sichtbarkeit;
   Schreibrechte mit der regulären Anmeldung des Kontos prüfen.

<details>
<summary>API-Beispiel</summary>

Mit `GET /api/admin/zugaenge` die Revision lesen. Per `POST /api/admin/zugaenge` mit der
Revision aus der jeweils letzten Antwort die Leitung setzen und ein Mitglied eintragen.

```json
{
  "aktion": "projekt_setzen",
  "revision": "REVISION",
  "daten": {"projekt": "PROJEKT", "titel": "TITEL", "projektleitung": "KONTO", "geteilt_mit": []}
}
```

```json
{"aktion": "mitglied_hinzufuegen", "revision": "REVISION", "daten": {"projekt": "PROJEKT", "login": "KONTO2"}}
```

`geteilt_mit` ist `"alle"` oder eine Liste von Logins. Ein Gast leitet kein Projekt.

</details>

### Rolle bearbeiten und einzelne Nutzer abweichen lassen

1. **Admin → Rollen** öffnen. Die Tabelle zeigt jede Rolle als „Titel (Kennung)“
   mit der Zahl ihrer Nutzer und davon der Nutzer mit Abweichungen. Ein Klick auf
   eine Zeile öffnet darunter **Rolle bearbeiten**.
2. Eine neue Rolle entsteht mit **+ Neue Rolle …**: Der Dialog fragt Vorlage
   (Primarstufe, Beteiligung, Schülerinnen und Schüler, Lehrkraft, Forschung),
   Titel und Kennung ab. Oder **Kopieren** bei der gewählten Rolle. Die Kennung
   bleibt fest. Ein Titel, den schon eine andere Rolle trägt, wird abgewiesen,
   auch in anderer Schreibweise oder mit zusätzlichen Leerzeichen. **Entfernen**
   geht nur bei einer Rolle ohne Nutzer.
3. Im Editor Darstellung, Lernpfad, Auswahl, Bäume, Rechnung und Rechte
   einstellen und unten **Speichern**. Die Meldung darunter nennt je geändertem
   Feld, bei wie vielen Nutzern der Rolle die Änderung sofort wirkt; Nutzer, die
   in diesem Feld abweichen, behalten ihren Wert.
4. Die Tabelle **Felder der Rolle und abweichende Nutzer** nennt je Feld den
   Rollenwert und „weicht ab bei N Nutzern“. **Zeigen** listet diese Nutzer mit
   ihrem Wert. **Rollenwert übernehmen** (je Nutzer oder für alle) nennt vor dem
   **Bestätigen**, welche Rechte hinzukommen oder wegfallen, und wirkt sofort.
   Die Tabelle bezieht sich auf den gespeicherten Stand der Rolle.
5. Für einen einzelnen Nutzer **Admin → Nutzer** öffnen. Die Spalte
   **Abweichungen (Felder)** nennt die Felder, in denen er von seiner Rolle
   abweicht. Ein Klick auf den Nutzer öffnet denselben Editor; die Felder der
   Rolle sind grau, abweichende markiert mit **Abweichung zurücknehmen**.
   **Nutzer speichern** schreibt nur die Abweichungen; die Rolle bleibt
   unverändert.
6. **Höchste Stufe** (Einfach, Unterricht oder Forschung) und **Wechsel zu niedrigeren Stufen** stehen unter
   Darstellung. Höhere Stufen enthalten die niedrigeren. LES gibt es nur in Forschung; der Server prüft immer die
   höchste Stufe, die gewählte ist nur Ansicht. Die Vorlagen: Primarstufe, Beteiligung und SuS Einfach, Lehrkraft
   Unterricht, Forschung Forschung.
7. **Forschung freigeben** in **Admin → Nutzer** gibt einem einzelnen Zugang die Stufe Forschung mit freier
   Rechnung. Nimmt der Admin das Häkchen weg, entfällt nur, was die Freigabe gesetzt hat; andere Abweichungen des
   Zugangs bleiben. Hat die Rolle schon Forschung, ist das Häkchen gesetzt und gesperrt. Der i-Knopf daneben erklärt
   die Freigabe. Vorhandene Ergebnisse bleiben sichtbar, eingereihte Läufe rechnen weiter.
8. Den **PALM-Expertenmodus** vergibt nur der Admin beim Nutzer, nur in einer Rolle mit Expertenmodus und nur mit
   Forschung. Wird Forschung zurückgenommen, entfällt er mit. Der Nutzer sieht die PALM-Parameter zugeklappt; beim
   ersten Aufklappen je Sitzung erscheint eine Warnung.

<details>
<summary>API-Beispiel</summary>

Rolle speichern: `GET /api/admin/profile` liefert Konfiguration und Revision; beides geändert an
`POST /api/admin/profile` senden. Abweichungen eines Nutzers setzt `POST /api/admin/zugaenge` mit
`zugang_aendern`; `profil` ersetzt alle Feldabweichungen, `{}` nimmt sie zurück.

```json
{
  "aktion": "zugang_aendern",
  "revision": "REVISION",
  "daten": {
    "login": "KONTO",
    "profil": {"darstellung": {"modus": "ausfuehrlich"}}
  }
}
```

</details>

### Lernpfad anlegen und einem Kurs zuweisen

1. **Admin → Lernpfade** öffnen. **Leer beginnen** wählen oder eine Vorlage
   als eigenen Pfad kopieren. Im **Geführten Formular** die Inhaltssprache
   wählen und Titel sowie den ersten Auftrag eintragen. Mit **Pfad speichern**
   den Pfad in die Bibliothek übernehmen.
2. Unter **Admin → Rollen → Lernpfad** die Rolle, den Pfad und das
   Projekt wählen. Wenn ein Schritt Ergebnisse vergleicht, einen passenden
   Basis- und Maßnahmenlauf auswählen. Die Paarprüfung beachten und
   **Speichern** wählen.
3. Das gespeicherte Profil über **Einer Person oder Gruppe zuordnen** dem
   vorhandenen Zugang zuweisen. Prüfen, ob der Zugang Projekt und gegebenenfalls
   beide Läufe öffnen kann. Anschließend den Lernpfad mit diesem Zugang öffnen.

<details>
<summary>API-Beispiel</summary>

Mit `GET /api/admin/katalog` eine Struktur aus
`lernpfadvorlagen` holen. Die bearbeitete Kopie mit neuer `id`, `inhalt`
und der Profilrevision an `POST /api/admin/lernpfad` senden. Danach
`GET /api/admin/profile` erneut abrufen. In der gelesenen Konfiguration unter
`profile[PROFIL].darstellung.lernpfad` die Felder `id`, `projekt`, `basis` und
`massnahme` setzen und die vollständige Konfiguration mit `revision` an
`POST /api/admin/profile` senden. Ohne Laufpaar sind `basis` und `massnahme`
`null`. Wahlweise kommen `aktionen`, `texte` (je Schritt `auftrag` und `beleg` in `de` und `en`, fehlend gilt das
Original) und bei Pfaden mit freiwilligen Schritten `ausprobieren` (`true` oder `false`) hinzu (`lernpfade.zuordnung_pruefen`). `POST /api/admin/lernpfad/zugang` mit `{"profil": PROFIL, "login": KONTO}`
im Rumpf prüft, ob der gewählte Zugang die Zuordnung nutzen kann; den Login nie in die URL.

</details>

### Fall finden und Fortschritt lesen

1. Unter **Admin → Simulationen** auf **Übersicht aktualisieren** klicken.
   Unter **Läuft gerade** stehen Fallkennung, Phase und der letzte verfügbare
   Fortschrittsstand. Wartende Fälle stehen darunter mit ihrem Wartegrund.
   Für beendete Fälle **Abgeschlossene Fälle und Eingabeartefakte anzeigen** wählen.
2. In der Hauptoberfläche im passenden Projekt den Fall unter **Simulationen
   dieses Standorts** suchen. **Log** zeigt bei freigegebener Diagnose das
   Laufprotokoll. Für den Bau `fall_bauen.log`, für PALM `palmrun.log` wählen.

<details>
<summary>API-Beispiel</summary>

`GET /api/admin/pipeline?sprache=de` liefert die projektübergreifende
Übersicht mit `faelle`. `GET /api/faelle?standort=PROJEKT` listet sichtbare
Fälle des Projekts. Mit `GET /api/lauf?fall=FALLKENNUNG` einen Fall verfolgen.
`zustand` und `fortschritt.phase` zeigen den Stand. Ein `anteil` von `0.5`
bedeutet 50 % der aktuellen Phase. `rest_h` ist eine Schätzung in Stunden,
sobald genügend Laufzeitbeobachtung vorliegt. Bei `fortschritt: null` zuerst
`zustand`, `schritt` oder den Wartegrund prüfen.

</details>

### Fall einstellen, bauen und steuern

1. In der Hauptoberfläche Projekt und Szenario wählen. **Planen** öffnet den
   Assistenten für Wetter und Rechenart. Das **Fallrezept speichern** und
   die Fallkennung notieren.
2. **Nur Eingaben bauen** wählen, um die Eingaben vorab zu prüfen. **Mit
   diesem Rezept starten** baut die Eingaben und reiht den Fall ein.
   Die Pipeline zeigt, ob der Fall wartet oder bereits läuft.
3. Einen wartenden Fall unter **Admin → Simulationen** pausieren, fortsetzen
   oder aus der Warteschlange nehmen. Einen laufenden Fall in der
   Simulationstabelle **Pausieren** oder **Fortsetzen**. Die Pause belegt
   weiterhin Ressourcen. Bei einem geeigneten LES-Lauf mit **Anhalten und sichern**
   nach einer Sicherung beenden und später **Ab Sicherung weiterrechnen** wählen.

<details>
<summary>API-Beispiel</summary>

`GET /api/fall/formular` liefert `vorgaben` und
`veraenderbar`. `POST /api/fall/formular` speichert ein neues Rezept mit
`standort`, `szenario`, dem Objekt `rechnung` und der gewünschten Wetterwahl
`antrieb` oder `antrieb_reihe`. Die Antwort liefert `fall` und `sha256`.
Zum Vorab-Bau diesen Request an `POST /api/fall/ausfuehren` senden.

```json
{"fall": "FALLKENNUNG", "sha256": "REZEPT_PRUEFSUMME", "starten": false}
```

Mit `starten: true` wird der Fall zum Start vorgesehen. Einen bereits gebauten
Fall kannst du mit `POST /api/lauf` und `{"fall":"FALLKENNUNG"}` einreihen.
Die Endpunkte `POST /api/lauf/sichern` und `POST /api/lauf/weiterrechnen`
erwarten ebenfalls `fall`. Hat der Fall Sicherungsdaten, lehnt `POST /api/lauf`
einen Start von vorn ab, außer mit `"sicherung_verwerfen": true`; das gilt auch für
`override` unter `POST /api/admin/warteschlange`.

</details>

### Fall archivieren oder gezielt löschen

1. In **Simulationen dieses Standorts** den beendeten Fall anhand seiner
   vollständigen Kennung prüfen. Mit **Archivieren** aus der aktiven Übersicht
   nehmen. Unter **Archiv** lässt sich der Fall **Wiederherstellen**.
2. Wenn der Jobordner tatsächlich entfernt werden soll, zuerst benötigte
   Eingaben, Ergebnisse und Logs sichern. Der Fall muss beendet und aus der
   Warteschlange sein. Der Löschaufruf entfernt den Jobordner mit diesen
   Dateien.

Ein **Eingabeartefakt** in der Pipeline hat einen Jobordner, aber weder
gültige Fallmetadaten noch ein lesbares Fallrezept oder einen zugeordneten
Batchauftrag. Ein gültiges Rezept ohne gebauten Fall ist **vorbereitet**.
Solche Ordner können in der Pipeline stehen, obwohl sie in der normalen
Laufliste fehlen. Die Lösch-API setzt die Metadatendatei eines gebauten Falls
voraus. Prüfe bei fehlender Zuordnung den zugehörigen Auftrag, die Metadaten
und eine mögliche Ergebnisablage, bevor du den Ordner betrieblich einordnest.

<details>
<summary>API-Beispiel</summary>

`POST /api/fall/archiv` mit
`{"fall":"FALLKENNUNG","archiviert":true}` blendet den Fall aus der aktiven
Übersicht aus. `false` stellt ihn wieder her. Zum Löschen als Admin
`DELETE /api/fall?fall=FALLKENNUNG&bestaetigung=FALLKENNUNG` verwenden. Beide
Kennungen müssen übereinstimmen. Die Projektleitung darf das ebenso an Läufen
ihres Projekts, mit derselben Bestätigung und dem Recht „Simulationen löschen“
(`laeufe_loeschen`). Der Server prüft, dass der Fall gebaut wurde,
im Jobordner liegt und weder läuft noch wartet.

</details>

### Läufe vergleichen und Kennzahlen auswerten

1. In **Ergebnisse → Simulationen vergleichen** den Basislauf als **A** und den
   Maßnahmenlauf als **B** wählen. Wetter, Rechenart, Gitter und Modellortszeit
   prüfen. Für eine Aussage über die Maßnahme müssen die Rechenbedingungen
   vergleichbar sein.
2. Die Tabelle zeigt je Größe die Mittelwerte von A und B, die Differenz
   **A − B** mit Perzentilen und für UTCI den Flächenanteil mit starker
   Wärmebelastung. Bei Temperatur bedeutet ein positives **A − B**, dass B
   kühler ist. Unter **Vergleichsbericht** den Befund sichern oder unter
   **Für QGIS exportieren** die räumlichen Felder für eigene Analysen herunterladen.
3. Für eine Auswertung über mehrere Läufe je Fall dieselbe Größe, Modellortszeit,
   Zeitmittelung und denselben Auswertekern wählen. Fallkennung, Zweck, Wetter
   und gegebenenfalls Zufallsfolge mitführen. Die Kennzahlen je Lauf vergleichen
   und fehlende Ausgaben in der Auswertung sichtbar lassen.

<details>
<summary>API-Beispiel</summary>

`GET /api/ergebnis/meta?fall=BASISLAUF` zeigt verfügbare
Größen und Ausgabezeiten. `GET /api/lauf/bericht?fall=BASISLAUF&datei=json`
liefert bei einem abgelegten Einzelbericht die Kennzahlen unter
`kennzahlen.groessen`. Jede Größe führt in `zeiten` ihre Modellortszeiten sowie,
soweit verfügbar, `mittel`, `median`, `p5` und `p95`. Für einen Paarvergleich
`POST /api/lauf/vergleichsbericht` mit `{"fall":"BASISLAUF","vergleich":"SZENARIOLAUF"}`
verwenden und den gespeicherten Bericht mit
`GET /api/lauf/vergleichsbericht?fall=BASISLAUF&vergleich=SZENARIOLAUF&datei=json`
abrufen. Der Bericht paart die Ausgaben nach Ortszeit (höchstens 936 s Abstand) und
zeigt beide Modellortszeiten; Ausgaben ohne Partner stehen ohne Kennzahlen darunter.
Rechnen die Läufe verschiedene Tage, nennt der Bericht beide Tage.

</details>

### Besuche und Warteschlangenverlauf nachsehen

1. **Admin → Nutzer → Zuletzt gesehen** öffnen und die Übersicht
   aktualisieren. Unter **Besuchsverlauf** nach Konto oder Gruppe und Zeitraum
   filtern. Die Zeitstempel erfassen Öffnen oder Neuladen und den letzten
   Kontakt des Browsers.
2. Wenn es um einen Lauf geht, in `web/`
   `../.venv/bin/python -m klimacheck_web.warteschlange protokoll FALLKENNUNG -n 50`
   aufrufen. Das Protokoll dokumentiert Warteschlangenereignisse. Rechenschritte
   und Fehlermeldungen des Falls stehen in seinen Lauf-Logs.

<details>
<summary>API-Beispiel</summary>

`GET /api/admin/praesenz` liefert `kontakte` und
`besuche`. Zeitraum und Konto im Client filtern. Für ein PALM-Protokoll
`GET /api/lauf/log?fall=FALLKENNUNG&datei=palmrun.log&zeilen=100` abrufen.

</details>

### Testreferenzjahr hochladen und Periodenmerker setzen

1. Die TRY-Kachel mit dem eigenen Konto im Klimaberatungsmodul des DWD laden (ZIP). Unter **Wetter → Zeitreihen**
   **Reihe hochladen** öffnen und **Testreferenzjahr des DWD** wählen; dieser Teil erscheint nur der Verwaltung.
2. ZIP oder einzelne `.dat` wählen (höchstens 50 MB, entpackt 100 MB), das Abrufdatum eintragen und die zu bauenden
   Gesamtreihen ankreuzen; vorgewählt sind die Sommer-Varianten 2015 und 2045. Genau eine Kachel je Upload. Der
   Server übernimmt nur TRY-Dateien und das Handbuch, legt neue Kacheln wie `try_holen.py` ab und ergänzt vorhandene;
   eine Datei mit anderer Prüfsumme als die abgelegte lehnt er ab, ohne etwas zu ändern. Die vorhandenen Dateien
   prüft er dabei selbst, nicht nur ihren Eintrag in `eingaben.sha256`: Weicht eine Datei von ihrem Eintrag ab,
   meldet er das und ändert nichts; dann den Bestand der Kachel prüfen. Fehlt eine eingetragene Datei, ergänzt er sie
   wieder, wenn der Upload genau ihre eingetragene Prüfsumme hat, sonst lehnt er ab. Liegt eine Datei ohne Eintrag
   vor und hat der Upload denselben Inhalt, trägt er sie nach. Scheitert ein Schritt, haben Dateien,
   `eingaben.sha256` und `HERKUNFT.md` wieder den alten Inhalt. Eine vorhandene
   Gesamtreihe bleibt unverändert und wird gemeldet. Danach ist die neue Reihe gewählt.
3. **Kalender** öffnen. **Merker anlegen** über den Monaten: Name (1–40 Zeichen), erster und letzter Tag und eine
   Bemerkung. Alle Tage müssen im Kalender nutzbar sein. Ein Merker hebt seine Tage hervor; ein Klick darauf wählt
   den ersten Tag. Das ✕ am Merker löscht ihn nach Rückfrage. Merker stehen in `<name>_perioden.json` neben der
   Reihe, das Protokoll bleibt unverändert ([Antrieb, 4.10](../../palm/antrieb-wege.md#410-gesamtreihe-und-kalender)).

<details>
<summary>API-Beispiel</summary>

`POST /api/admin/try/hochladen?datei=TRY.zip&abruf=2026-12-20&reihen=2015_somm,2045_somm` mit der ZIP als Körper
liefert `kachel`, `reihen_gebaut`, `reihen_vorhanden`, `dateien_wiederhergestellt`, `eintraege_nachgetragen`
und `reihen`. `POST /api/admin/messreihe/periode` mit
`{"id": …, "name": "Hitze", "von": "2015-07-08", "bis": "2015-07-10"}` legt einen Merker an. Im Terminal:
`$PY site/gemeinsam/scripts/reihe_bauen.py periode <protokoll> --name Hitze --von 2015-07-08 --bis 2015-07-10`,
löschen mit `… periode <protokoll> --entfernen Hitze`.

</details>

## API-Referenz

Für Verwaltungsaufrufe meldest du dich im Browser unter `/admin` an.
Ein Client kann den Anmelde-Endpunkt verwenden
und das erhaltene Sitzungscookie für dieselbe Instanz behalten. Die Sitzungsabfrage
ist auch vor der Admin-Anmeldung verfügbar. Schreibanfragen mit fremdem Ursprung
werden abgelehnt.

Im angemeldeten Browser kannst du `/api/admin/pipeline?sprache=de` öffnen und die
Fallkennung aus der Pipeline in `/api/lauf?fall=FALLKENNUNG` einsetzen. `zustand`
zeigt den Laufstatus. `fortschritt.anteil` liegt zwischen 0 und 1 und bezieht sich
auf die aktuelle Phase. Bei `fortschritt: null` liegt derzeit kein Messwert zur
Rechenphase vor. `sprache=en` wählt für die Pipeline Englisch.

`GET` liest den Stand. `POST` sendet bei Formular- und Konfigurationsaktionen JSON
mit `Content-Type: application/json`. Der Bildimport und der TRY-Upload verwenden Rohdaten.
Wo `revision` verlangt wird, sende den Wert aus der vorausgehenden Leseantwort.
Bei HTTP 409 den aktuellen Stand erneut lesen, bevor du Änderungen übernimmst.
Fachmeldungen liefern, soweit vorhanden, `message.code`, `message.params` und
`message.text`. HTTP 401 weist bei Admin-Aufrufen auf fehlende oder ungültige
Anmeldung hin. HTTP 403 bezeichnet eine verweigerte Aktion oder Herkunft.

### Verwaltungspfade

Die Spalte **Eingabe** nennt Queryparameter bei `GET` und Felder im Request-Body
bei `POST`. Typen und Standardwerte stehen in den Request-Modellen in
[`server.py`](../../../web/klimacheck_web/server.py).

| Methode und Pfad | Eingabe | Zweck |
| --- | --- | --- |
| `GET /api/admin/session` | – | Sitzung prüfen |
| `POST /api/admin/anmelden` | `passwort` | Admin-Sitzung eröffnen |
| `POST /api/admin/abmelden` | – | Admin-Sitzung im Client beenden |
| `GET /api/admin/zugaenge` | – | Zugänge, Projekte, Mitglieder und Stände im Zugangsmodell 3 lesen |
| `POST /api/admin/zugaenge` | `aktion`, `daten`, `revision` | Zugänge, Projektleitung, Mitglieder und Teilen ändern. Aktionen stehen unten. |
| `POST /api/admin/ansicht` | `login` (`null` zum Beenden) | Lesevorschau starten oder beenden |
| `GET /api/admin/praesenz` | – | Letzten Kontakt und Besuchsverlauf lesen |
| `GET /api/admin/profile` | – | Profilkonfiguration und Revision lesen |
| `POST /api/admin/profile` | `konfiguration`, `revision` | Profilkonfiguration speichern |
| `GET /api/admin/katalog` | `sprache` (optional) | Auswahlwerte und Vorlagen des Admin-Editors lesen |
| `GET /api/admin/lernpfad` | `profil` | Lernpfad-Zuordnung eines Profils lesen |
| `POST /api/admin/lernpfad` | `id`, `inhalt`, `revision` | Eigenen Lernpfad speichern |
| `GET /api/admin/lernpfad/paar` | `projekt`, `basis`, `massnahme` | Paar aus Basis- und Maßnahmenlauf prüfen |
| `POST /api/admin/lernpfad/zugang` | `profil`, `login` im Rumpf | Lernpfad-Zugriff mit den bestehenden Freigaben prüfen |
| `POST /api/admin/lernpfad/bild` | Bildbytes | Bild für einen Lernpfad speichern |
| `GET /api/admin/projektarchiv` | – | Standorte und Projekte mit Archivstatus lesen |
| `POST /api/admin/projektarchiv` | `projekt`, `archiviert` | Projekt archivieren oder wiederherstellen |
| `GET /api/admin/pipeline` | `sprache` (optional) | Pipeline und Ressourcen lesen |
| `GET /api/admin/programmstand` | – | Programmstand von Webserver und Warteschlange gegen die Dateien; Hinweise `server_old`, `queue_old` ([Laufverwaltung](../../laufverwaltung.md#programmstand-von-webserver-und-warteschlange)) |
| `POST /api/admin/messreihe/zuordnen` | `id`, `standort`, `lage` (`breite`/`laenge` oder `rechtswert`/`hochwert`/`epsg`), `messhoehen_m` (optional; fehlt `wind`, rechnet der Fall mit der Annahme 10 m und vermerkt sie in `fall.json` und `HERKUNFT.md`), `angaben` | Standort, Stationslage und Messhöhen einer eigenen Messreihe nachtragen (Pflicht vor der Verwendung im Fall) |
| `POST /api/admin/try/hochladen` | Abfrage `datei`, `abruf` (JJJJ-MM-TT), `reihen` (kommagetrennt, etwa `2015_somm,2045_somm`); Körper ZIP oder `.dat` | DWD-Testreferenzjahr einer Kachel ablegen oder ergänzen und Gesamtreihen bauen |
| `POST /api/admin/messreihe/periode` | `id`, `name`, `von`, `bis`, `bemerkung` (optional) | Periodenmerker einer Gesamtreihe anlegen |
| `POST /api/admin/messreihe/periode/entfernen` | `id`, `name` | Periodenmerker einer Gesamtreihe löschen |
| `POST /api/admin/messreihe/tags` | `id`, `tags` (Text mit Kommas oder Liste; leer löscht) | Tags einer Messreihe setzen, ändern oder löschen; eigene Datei `<name>_tags.json`, Protokoll unverändert |
| `POST /api/admin/warteschlange` | `fall`, `aktion`, `sicherung_verwerfen` (optional) | Warteschlange im Einzelrechnerbetrieb verwalten. Aktionen stehen unten. |
| `GET /api/admin/neuigkeiten` | – | Entwurf, Veröffentlichung und Revision lesen |
| `POST /api/admin/neuigkeiten` | `entwurf`, `revision`, `aktion` | `entwurf` speichern, `veroeffentlichen` oder `zurueckziehen` |
| `POST /api/admin/beobachtungen` | `standort`, `dateiname`, `csv`, `quelle`, `lizenz`, `methode`, `erfasst_am`, `synthetisch` | Beobachtungsreihe mit Herkunft importieren |

`POST /api/admin/warteschlange` akzeptiert `pausieren`, `fortsetzen`, `vorn`,
`hinten`, `entfernen` und `override`. `override` erlaubt den Start ohne
CPU- und RAM-Freigabe. Die Aktionen `pausieren` und `fortsetzen` betreffen
wartende Fälle. Einen laufenden Fall steuerst du mit `POST /api/lauf/anhalten`
und den Feldern `fall` und `angehalten`.

### Aktionen für Zugangsmodell 3

Für `POST /api/admin/zugaenge` enthält `daten` die Felder zur gewählten Aktion.

| Aktion | Pflichtfelder in `daten` | Weitere Felder in `daten` |
| --- | --- | --- |
| `zugang_anlegen` | `login`, `nutzervorlage` | `alias`, `gast`, `passwort` |
| `zugang_aendern` | `login` | `nutzervorlage` (Kennung der Rolle), `rechte` (Abweichungen von der Rolle, z. B. `{"palm_bearbeiten": true}`), `profil` (alle Feldabweichungen, ersetzt die bisherigen, z. B. `{"darstellung": {"modus": "ausfuehrlich"}}`; `{}` nimmt alle zurück), `alias`, `aktiv`, `gast`, `startprojekt` (ein Projekt, in dem der Zugang Mitglied ist oder das mit ihm geteilt ist) |
| `passwort_neu` | `login` | `passwort` |
| `zugang_entfernen` | `login` | – |
| `projekt_setzen` | `projekt` | `titel`, `projektleitung` (Login oder `null`), `geteilt_mit` (`"alle"` oder Liste von Logins) |
| `mitglied_hinzufuegen` | `projekt`, `login` | – |
| `mitglied_entfernen` | `projekt`, `login` | – |

Ein Passwortwechsel beendet die bisherigen Sitzungen des Zugangs. Wenn beim Anlegen
oder Passwortwechsel `passwort` fehlt, enthält die Antwort einmalig das erzeugte
Zufallspasswort in `startpasswort`. Einen Zugang, der Projekte leitet, entfernt die
Verwaltung erst, wenn die Leitung übertragen ist. Die Projektleitung ist immer Mitglied
und lässt sich nicht austragen.

## Terminalbefehle

Den eingerichteten Systemd-Nutzerdienst startest du im Benutzerkonto des
Webdienstes. Die Skriptaufrufe führst du im Repository der vorgesehenen Instanz aus.
`KC_UMGEBUNG` wählt die Umgebungsdatei für den manuellen Webstart und die
Warteschlange. Beim Passwortwerkzeug bestimmt `KC_BENUTZER` die Zugangsdatei.

| Aufruf | Aufgabe |
| --- | --- |
| `systemctl --user start klimacheck-web.service` | Eingerichteten Webdienst starten |
| `bash web/starten.sh` | Webserver manuell im Vordergrund starten |
| `bash install/pruefen.sh` | Die eingerichtete Installation prüfen |
| `.venv/bin/python scripts/pipeline_ansehen.py --jobs <JOBS> --batches <BATCHES> --palm-arbeit <PALM_ARBEIT>` | Pipeline als JSON ausgeben |
| `.venv/bin/python scripts/zugang_passwort.py <login> --eingeben` | Passwort eines Zugangs setzen. Ohne `--eingeben` wird ein Zufallspasswort erzeugt. |
| `python3 scripts/geheimnisse.py adminpasswort --schreiben` | Adminpasswort setzen |
| `python3 scripts/geheimnisse.py sitzungsschluessel --schreiben` | Sitzungsschlüssel setzen |

Für die Warteschlange in `web/` wechseln und den jeweiligen Unterbefehl an
`../.venv/bin/python -m klimacheck_web.warteschlange` anhängen. Die Meldungssprache
lässt sich per `--sprache de` oder `--sprache en` wählen.

| Unterbefehl | Wirkung |
| --- | --- |
| `liste`, `protokoll [<fall>] [-n 50]` | Warteschlange und Verlauf lesen |
| `einreihen <fall>`, `vorn <fall>`, `entfernen <fall>` | Fall einreihen, vorziehen oder aus der Warteschlange nehmen |
| `anhalten <fall>`, `fortsetzen <fall>`, `abbrechen <fall>` | Lauf pausieren, weiterlaufen lassen oder abbrechen |
| `sichern <fall>`, `weiterrechnen <fall>` | LES nach einem Sicherungspunkt beenden oder ab der letzten Sicherung neu einreihen |
| `durchgang`, `abarbeiten` | Warteschlange einmal prüfen oder fortlaufend bearbeiten |
| `lauf <fall>` | Ausführungsbefehl für einen einzelnen eingereihten Lauf. Der Abarbeiter ruft ihn intern auf. |

Weitere Aufrufe stehen im Werkzeugverzeichnis der Oberfläche unter `/werkzeuge`
und in der [Laufverwaltung](../../laufverwaltung.md#nachsehen-und-eingreifen).

### Projektkopie ohne Simulationen einladen

Für Ist-Zustand und alle Szenarien dient in der Oberfläche **Projektkopie
herunterladen** beziehungsweise **Import** unter der Standort- und Szenarioauswahl. Das erzeugt ein eigenes
Projekt mit eigenem Basismodell auf dem Zielserver. Der folgende Falltransfer per
`scp` betrifft dagegen vollständige gerechnete Fälle. Anleitung und Rechte:
[Projektkopie](anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien).

### Vollständigen fertigen Fall per scp kopieren

Auf dem **Quellrechner** den gesamten Fallordner in das vorhandene `KC_JOBS` der
laufenden Zielinstanz kopieren. Quell- und Zielpfad aus deren jeweiliger
Umgebungsdatei übernehmen; sie müssen nicht gleich sein. In diesem Schema die
Platzhalter durch die tatsächlichen Pfade und den SSH-Zugang ersetzen:

```bash
scp -rp /QUELL-JOBS/FALL BENUTZER@ZIELRECHNER:/ZIEL-JOBS/
```

Für den fertigen Liebig-Fall von **hal2 nach Ada** lautet der Aufruf auf hal2:

```bash
scp -rp "$HOME/dev/_palm_runs/JOBS/kc_palm_liebig_v2_liebig_2027_plan_try2015_sommer_20150710_v0_2_0_1" creu@192.168.178.39:/home/creu/dev/_palm_runs/JOBS/
```

Der Quellfall muss fertig sein (`FERTIG`, Status `done`). `-r` kopiert rekursiv,
`-p` erhält Zeitstempel und Dateimodi. Ein gleichnamiger Zielordner wird ergänzt;
vorhandene gleichnamige Dateien können überschrieben werden. Diesen Aufruf nicht
für einen noch schreibenden Lauf verwenden.

Den **ganzen Ordner** übernehmen, einschließlich `INPUT/`, `OUTPUT/`,
`MONITORING/`, vorhandenem `USER_CODE/` und `RESTART/`, Fallangaben,
`<fall>_rezept.json`, Szenario-Paket, Berichten, Protokollen, `status.json` und
`FERTIG`. So bleiben auch das eingefrorene Simulationsrezept und die tatsächlich
verwendeten Modelleingaben beim Ergebnis. Nur `OUTPUT/` zu kopieren reicht nicht.

Die Projektzuordnung stammt aus `standort_id` in `<fall>_fall.json`; das Rezept
enthält ebenfalls Projekt und Szenario. Kennungen, Dateinamen und Rezept nicht
nachträglich umschreiben. Auf Ada ist das Projekt `palm_liebig_v2` bereits vorhanden.
Nach Ende der Kopie dort dieses Projekt und das Szenario `liebig_2027_plan` wählen
und die Fallliste neu laden. Die Liste liest die Fallangaben direkt aus `KC_JOBS`;
ein Webneustart oder erneuter Rechenlauf ist dafür nicht erforderlich.

Ein Jobordner enthält keine außerhalb liegenden Projektdateien oder gemeinsamen
Caches. Fehlt das Projekt auf dem Ziel, auch seinen vollständigen Ordner
`KC_DATEN/projekte/<projekt>` übertragen. Für erneuten Fallbau bzw. erneutes Rechnen
müssen zusätzlich die vom Rezept benötigten Antriebe, HOSTRADA- und anderen
Datenbestände sowie PALM und seine Rechenumgebung auf dem Ziel vorhanden sein.
Absolute Rezeptpfade müssen dort auf die vorgesehenen Daten zeigen. Die einfache
Fallkopie richtet weder diese Umgebung noch neue Zugangskonten ein.

## Betrieb und Verwaltung

Unter **Simulationen** liegen Pipeline und Warteschlange. **Lernpfade** öffnet die
Vorlagenbibliothek. Unter **Rollen** stellst du Werkzeuge, Rechte und Kurszuordnungen
ein. **Standorte und Projekte** verwaltet das Archiv. **Nutzer** bündelt Konten mit ihren
Abweichungen von der Rolle und zeigt, wo sie Mitglied sind. **Projekte** legt Leitung, Mitglieder und Teilen fest. Unter **JSON** kannst
du die Profilkonfiguration austauschen. **Neuigkeiten** verwaltet veröffentlichte Hinweise.

### Pipelineübersicht im Adminbereich

Nach Admin-Anmeldung zeigt **Simulationen · gesamte Pipeline** alle Projekte
gemeinsam: laufende und tatsächlich wartende Fälle, noch nicht gestartete Batches,
vorbereitete Einzelfälle und auf Wunsch abgeschlossene Fälle bzw. Eingabeartefakte.
**Läuft gerade** zeigt Phase, Fortschrittswert und Modellzeit, soweit PALM sie
liefert, sowie den Zeitstempel des letzten Fortschrittswerts. Die Prozentzahl
gilt für die angezeigte Phase. **Wartet oder ist als Nächstes vorgesehen**
unterscheidet Ressourcenwartezeit, offene Batches und Fälle, die erst gestartet
werden müssen. Die Batchposition bezeichnet den Platz in der gespeicherten Liste.
Eine garantierte globale Startreihenfolge gibt es bei der parallelen
Ressourcenzulassung nicht. **Übersicht aktualisieren** erfasst einen neuen Stand.

Im Einzelrechnerbetrieb stehen in dieser Liste **Pausieren**, **Fortsetzen**,
**An den Anfang**, **Ans Ende** und **Aus Warteschlange nehmen**. Für bereits
gebaute oder eingereihte Fälle gibt es **Ohne CPU-/RAM-Prüfung starten**. Die manuelle Freigabe
gilt für den ausgewählten Fall und wird protokolliert. [Laufverwaltung](../../laufverwaltung.md#ablauf-eines-laufs)

Fälle sind nach Domain gruppiert. Domainfarben und beschriftete Chips unterscheiden
Standorte und Inhalte. Die Filter **Domain**, **Zweck** und **Inhalt / Tags** wirken
gemeinsam mit der Archivauswahl auf die geladene Aufnahme, ohne neue Serverabfrage.
Neue Domains, Zwecke und Tags erscheinen automatisch. Farben sind aus der jeweiligen
Kennung bestimmt und bleiben beim Filtern stabil; mehrere Kategorien können dieselbe
Farbe haben. Farben stehen immer neben Text und bewerten keine Ergebnisqualität.

Bei älteren Fällen ohne gespeicherte Einordnung steht **Für die Anzeige
automatisch zugeordnet**. Beim Anlegen automatisch gesetzte Angaben werden
davon unterschieden. Lesbare Lauftitel stehen über den technischen Kennungen.
Die Endnummern der Kennungen sind keine Nummern für Zufallsfolgen oder Versuchsvarianten.
**Laufdetails** gliedert Zuordnung, Modell und Wetter, Gitter und Ausgaben
sowie Ausführung und Herkunft. Roh-JSON ist getrennt aufklappbar.
**Zwei Läufe vergleichen** markiert Unterschiede und fehlende Angaben.
Gleiche Angaben sind kein Nachweis identischer Modelleingaben.
Gitter werden als Zellzahlen plus Zellweite in Metern gezeigt.
Bei noch nicht gebauten Fällen steht ausdrücklich, dass das endgültige Gitter erst
beim Fallbau entsteht; fehlende Angaben alter Metadaten werden ebenfalls benannt.
Es werden dafür keine Modellfelder geöffnet oder Gitter rechnerisch nachgebaut.

**Rollen** gliedert die Bearbeitung in Darstellung, Lernpfad, Auswahl, Bäume, Rechnung und
Rechte. Konten liegen unter **Nutzer**, Projektleitung,
Mitglieder und Teilen unter **Projekte**. Die Verwaltung speichert Änderungen
über die jeweilige Aktion. Unter **Zuletzt gesehen** und **Besuchsverlauf** kannst
du Besuche prüfen. Zeitfilter wirken auf den betrachteten Zeitraum.

**Übersicht aktualisieren** liest ausschließlich Metadaten und Prozesszustände.
Verwaiste Prozessnummern werden nicht als laufende Batches gezählt.
Datenfehler bleiben sichtbar. Die Übersicht zeigt auch physische Kerne, die
Obergrenze für alle Läufe zusammen (alle physischen Kerne), PALM-Prozesszahl sowie aktuell verfügbaren
RAM und dessen Mindestreserve. Die Regel steht in der
[Laufverwaltung](../../laufverwaltung.md#ablauf-eines-laufs). API: `GET /api/admin/pipeline`, nur mit gültiger
Admin-Anmeldung. Eine konkrete Bestandsaufnahme und ihre Grenzen stehen im
[Pipelinebericht](../../pipeline-pruefung.md).

### Ersteller und Altbestand

Wer welche Arbeit sieht, regeln Projektleitung, Mitgliedschaft und Teilen
(siehe das Rezept zu Projekten am Anfang der Admin-Hilfe). Einzelfreigaben einzelner Läufe gibt es nicht mehr; sie gehörten
zum früheren Tokenmodell (Modell 1), das am 13.12.2026 entfallen ist.

Für alte Arbeiten wird kein Ersteller geraten. Sie gelten als Altbestand;
fehlende Typen und Tags heißen „Einordnung offen“. Fertige Fälle bleiben gegen
Neustart geschützt. Eine technische Falllöschung erfordert zusätzlich zum
Adminzugang die genaue Fallkennung als Bestätigung und gehört nicht zur normalen
Organisation.

Die Erstellerverwaltung bleibt in der privaten Zugangsdatei und wird nicht als
Personenkennung in die Modellgeometrie geschrieben. Beim Entfernen eines Zugangs
wird dessen Anzeigename dort durch „Ehemaliger Zugang“ ersetzt; die nichtsprechende
Zuordnung und die Arbeit bleiben erhalten und werden nicht automatisch veröffentlicht.
Einen Zugang, der noch Projekte leitet, entfernt die Verwaltung erst, nachdem die
Leitung übertragen ist.

### Neuigkeiten veröffentlichen

**Admin → Neuigkeiten** bietet Titel, Nachricht und einen optionalen Link auf die
Webhilfe. **Vorschau** zeigt den Text, **Entwurf speichern** hält ihn privat.
**Veröffentlichen** erzeugt eine neue Nachricht; jede erneute Veröffentlichung
bekommt eine neue Kennung. Änderungen als Entwurf verändern die bisherige
Veröffentlichung nicht. **Veröffentlichung zurückziehen** nimmt den Hinweis aus
künftigen Abrufen; bereits offene Browserfenster werden nicht fernbedient.

### Installation und Pfade

Einmalig einrichten: auf einem neuen Rechner `bash install/installieren.sh` (PALM, PALM-meteo,
venv, Prüfung), auf einem Rechner mit PALM `bash install/04_klimacheck.sh`
([Installation](../../../install/README.md)). Das legt `<repo>/.venv` mit allen Paketen an und schreibt
`~/.config/klimacheck/umgebung.sh` mit allen Pfaden; `web/starten.sh` liest diese Datei, damit
`palmrun` auch ohne geladene PALM-Umgebung gefunden wird. PALM wird konservativ übersetzt und läuft so auf jedem
x86-64-Rechner. Eine schnellere Fassung für die CPU dieses Rechners (`v2`, `v3`, `v4` oder `nativ`) baut die
Installation nur nach ausdrücklicher Bestätigung; konservativ bleibt Vorgabe, bis auch das bestätigt ist
([PALM-Übersetzung nach CPU-Stufe](../../../install/README.md#palm-übersetzung-nach-cpu-stufe)). Unterstützt sind
Debian 13 und Ubuntu 24.04 LTS; Stand und Datum der Prüfung stehen unter
[Unterstützte Systeme](../../../install/README.md#unterstützte-systeme). Rechnen geht ohne Internet und ohne
Netzwerkverbindung; das Laufskript stellt Open MPI dafür auf die interne Schnittstelle `lo`, wenn nichts anderes
eingestellt ist, unter Open MPI 5 (Debian 13) auch PMIx (geprüft mit Open MPI 4.1.6; unter Open MPI 5.0.7 ist eine
LES mit Netzausfall noch nicht nachgewiesen;
[Rechnen ohne Netz](../../laufverwaltung.md#rechnen-ohne-netz)). Der Ruhezustand des Rechners hält eine Rechnung an. Dann:

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

**Von anderen Rechnern.** Der Webserver lauscht nur auf `127.0.0.1`; andere Rechner erreichen ihn über einen
HTTPS-Tunnel oder Proxy. Jede Anfrage braucht einen Zugang mit Login und Passwort oder die Admin-Anmeldung, auch am
Server selbst. Der frühere LAN-Betrieb mit `KC_HOST=0.0.0.0` und gemeinsamem Schlüssel `KC_ZUGANG` ist entfallen
(13.12.2026); stehen `KC_PUBLIC_MODE` oder `KC_ZUGANG` noch in der Umgebungsdatei, bricht `starten.sh` mit Datei und
Zeile ab, und `scripts/umgebung_bereinigen.py` entfernt sie. Auf einem anderen Rechner heißt „Im Editor öffnen“ im
Log „Herunterladen“. Schritt für Schritt: [Netzbetrieb](netzbetrieb.md).

`starten.sh` nutzt immer die Repo-venv, auch wenn eine andere venv aktiv ist. Ordner
(Umgebungsvariablen, Vorgaben):

| Variable | Vorgabe | Inhalt |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Wurzel des Datenordners ([Ablage](../../ablage.md)); die Ordner darunter gelten, solange ihre eigene Variable nicht gesetzt ist |
| `KC_PAKETE` | `$KC_DATEN/pakete` | Standortpakete (Altablage; Projekte unter `$KC_DATEN/projekte/<id>/paket`) |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Szenarien je Standort (Altablage; Projekte: `varianten/`); Meteo-Profile in `$KC_DATEN/gemeinsam/klima/meteo` |
| `KC_JOBS` | `$KC_PALM_ARBEIT/JOBS` | PALM-Jobordner |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Arbeitsordner von `palmrun` (mit `tmp/`) |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | venv mit `pmeteo` |
| `KC_PALM_CSD` | `~/dev/_palm_src/palm_model_system-master/packages/static_driver/palm_csd` | Baumgenerator von PALM |
| `KC_PROTOKOLL` | `$KC_DATEN/protokoll/web.jsonl` | Aktionsprotokoll |
| `KC_HOST` | `127.0.0.1` | Adresse des Webservers; nur `127.0.0.1` ist zulässig, andere Werte brechen den Start ab |
| `KC_PORT` | `8008` | Port des Webservers |
| `KC_IMPRESSUM` | `~/.config/klimacheck/impressum.json` | Name, Web und Kontakt für die Fußzeile |

Impressum: `web/starten.sh --name "…" --web "…" --kontakt "…"` schreibt die drei Angaben in
`KC_IMPRESSUM` und zeigt sie in der Fußzeile; fehlende Angaben bleiben, wie sie in der Datei
stehen. In der Stufe Forschung erscheint oben „Werkzeuge“: alle Werkzeuge aus
[docs/werkzeuge.md](../../werkzeuge.md) und die Standort-Rezepte mit kopierbaren Aufrufen, filterbar.
Die Seite startet nichts.
