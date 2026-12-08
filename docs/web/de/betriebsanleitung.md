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

## Administration: Zugänge und Lesefreigaben

Unter **Admin → Nutzerzugänge** den Zugang über Suche/Dropdown auswählen. Im
Projektfeld die jeweilige Szenarioauswahl aufklappen:

- **Standard: eigene Arbeiten und geschützter Altbestand** verwendet die
  Erstellerzuordnung. Fremde neue Arbeiten bleiben unsichtbar.
- **Sichtbar** und **Bearbeitbar** werden getrennt angezeigt. Fremde Szenarien und
  Altbestand sind standardmäßig geschützt. Admins können ausdrücklich gemeinsame
  Bearbeitung freigeben; Ist bleibt unveränderlich. Ein direkter Klick auf ein
  individuelles Häkchen verlässt den Standardmodus automatisch. Bearbeitbar setzt
  sichtbar voraus.
- Startprojekt und Startszenario müssen in der sichtbaren Auswahl liegen.
  Anschließend **Nutzer speichern** wählen. Der vorhandene Sitzungskontext wird
  bei folgenden Anfragen neu geprüft.

**Admin → Simulationen → Vorhandene Ergebnisse und Freigaben** sammelt fertige
Läufe und vorhandene Teilausgaben automatisch. Fallnamen öffnen direkt die
Ergebnisse; alte Tests ohne Projektkennung bleiben als solche erkennbar.
Teilausgaben sind ausdrücklich unvollständig, keine abgeschlossenen Rechnungen.
Projekt, Freigabestatus und Suche nach Typ/Tags
helfen bei der Auswahl. Nur die angezeigten gewünschten Läufe markieren und
**Auswahl lesend freigeben** wählen. Sie sind danach für Zugänge mit diesem
Projekt sichtbar. Die Freigabe betrifft den eingefrorenen Lauf, nicht das heutige
Szenario. **Lesefreigabe der Auswahl entziehen** nimmt die Veröffentlichung zurück.
Ein Filterwechsel verwirft zuvor markierte Auswahlen.

Für alte Arbeiten wird kein Ersteller geraten. Sie sind ausdrücklich Altbestand;
fehlende Typen/Tags heißen „Einordnung offen“. Alte Modellläufe ohne neues
Erstellerregister bleiben innerhalb zulässiger Projekte lesende Beispiele,
einschließlich Teil- und Testläufen. Admins können deren Lesefreigabe entziehen.
Neue registrierte Arbeiten benötigen für andere Zugänge weiterhin eine bewusste
Freigabe. Admins können geschützte Szenarien weiter pflegen;
fertige Fälle bleiben gegen Neustart geschützt. Eine technische Falllöschung
erfordert zusätzlich zum Adminzugang die genaue Fallkennung als Bestätigung und
gehört nicht zur normalen Organisation.

Die Erstellerverwaltung bleibt im privaten Zugangsregister und wird nicht als
Personenkennung in die Modellgeometrie geschrieben. Beim Entfernen eines Zugangs
wird dessen Anzeigename dort durch „Ehemaliger Zugang“ ersetzt; die nichtsprechende
Zuordnung und die Arbeit bleiben erhalten und werden nicht automatisch veröffentlicht.

## Neuigkeiten nach der Anmeldung

**Admin → Neuigkeiten** bietet Titel, Nachricht und einen optionalen Link auf die
Webhilfe. **Vorschau** zeigt den Text, **Entwurf speichern** hält ihn privat.
**Veröffentlichen** erzeugt eine neue Nachricht; jede erneute Veröffentlichung
bekommt eine neue Kennung. Änderungen als Entwurf verändern die bisherige
Veröffentlichung nicht. **Veröffentlichung zurückziehen** nimmt den Hinweis aus
künftigen Abrufen; bereits offene Browserfenster werden nicht fernbedient.

Angemeldete Nutzende erhalten den Hinweis nach dem Laden der Oberfläche einmal
pro Veröffentlichung und Browser. Bei offenem Dialog oder Zeichenwerkzeug bleibt
zunächst der Button **Neuigkeiten · neu** als Einstieg. **Gelesen · schließen**
speichert nur die Veröffentlichungskennung lokal im Browser. **Neuigkeiten** öffnet
den Hinweis erneut. Es gibt keine serverseitige Lesestatistik und keinen
E-Mail-Versand. Bei gemeinsamem Browser gilt die Lesemarkierung für diesen Browser,
nicht getrennt für Personen. Nach Löschen der Website-Daten erscheint der Hinweis
wieder. Aktive Sitzungen werden durch das Veröffentlichen nicht unterbrochen.


## Admin-Befehle und API

Unter **Simulationen** liegen Pipeline und Warteschlange. **Lernpfade** öffnet die
Vorlagenbibliothek. Unter **Profile** stellst du Werkzeuge, Rechte und Kurszuordnungen
ein. **Standorte und Projekte** verwaltet das Archiv. **Nutzerzugänge** bündelt Konten,
Projekt- und Szenariofreigaben, Bereiche und den Legacy-Stamm. Unter **JSON** kannst
du die Profilkonfiguration austauschen. **Neuigkeiten** verwaltet veröffentlichte Hinweise.

### Befehle auf dem Server

Führe die Befehle im Repository der vorgesehenen Instanz aus. `KC_UMGEBUNG` wählt
die Umgebungsdatei für Webstart und Warteschlange. Beim Passwortwerkzeug bestimmt
`KC_BENUTZER` die Zugangsdatei.

| Aufruf aus dem Repository-Stamm | Aufgabe |
| --- | --- |
| `bash web/starten.sh` | Webserver starten |
| `bash install/pruefen.sh` | Die eingerichtete Installation prüfen |
| `.venv/bin/python scripts/pipeline_ansehen.py --jobs <JOBS> --batches <BATCHES> --palm-arbeit <PALM_ARBEIT>` | Pipeline als JSON ausgeben |
| `.venv/bin/python scripts/zugang_passwort.py <login> --eingeben` | Passwort eines Zugangs in Modell 2 setzen. Ohne `--eingeben` wird ein Zufallspasswort erzeugt. |
| `python3 scripts/geheimnisse.py adminpasswort --schreiben` | Adminpasswort setzen |
| `python3 scripts/geheimnisse.py sitzungsschluessel --schreiben` | Sitzungsschlüssel setzen |
| `python3 scripts/zugaenge_migrieren.py --alt <Nutzerdatei> --plan <Plan>` | Migration auf Zugangsmodell 2 prüfen. Erst `--schreiben` übernimmt die Migration. |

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

### HTTP-API verwenden

Die Web-API gehört zur jeweiligen KlimaCheck-Instanz. `/docs` zeigt die interaktive
Übersicht, `/openapi.json` das maschinenlesbare Schema. Für Verwaltungsaufrufe meldest
du dich im Browser unter `/admin` an. Ein Client kann den Anmelde-Endpunkt verwenden
und das erhaltene Sitzungscookie für dieselbe Instanz behalten. Die Sitzungsabfrage
ist auch vor der Admin-Anmeldung verfügbar. Schreibanfragen mit fremdem Ursprung
werden abgelehnt.

Im angemeldeten Browser kannst du `/api/admin/pipeline?sprache=de` öffnen und die
Fallkennung aus der Pipeline in `/api/lauf?fall=FALLKENNUNG` einsetzen. `zustand`
zeigt den Laufstatus. `fortschritt.anteil` liegt zwischen 0 und 1 und bezieht sich
auf die aktuelle Phase. Bei `fortschritt: null` liegt derzeit kein Messwert zur
Rechenphase vor. `sprache=en` wählt für die Pipeline Englisch.

`GET` liest den Stand. `POST` sendet bei Formular- und Konfigurationsaktionen JSON
mit `Content-Type: application/json`. Der Bildimport verwendet Rohdaten.
Wo `revision` verlangt wird, sende den Wert aus der vorausgehenden Leseantwort.
Bei HTTP 409 den aktuellen Stand erneut lesen, bevor du Änderungen übernimmst.
Fachmeldungen liefern, soweit vorhanden, `message.code`, `message.params` und
`message.text`. HTTP 401 weist bei Admin-Aufrufen auf fehlende oder ungültige
Anmeldung hin. HTTP 403 bezeichnet eine verweigerte Aktion oder Herkunft.

### Verwaltungspfade

Die Spalte **Eingabe** nennt Queryparameter bei `GET` und Felder im Request-Body
bei `POST`. Das OpenAPI-Schema enthält die typisierten Felder und Standardwerte.

| Methode und Pfad | Eingabe | Zweck |
| --- | --- | --- |
| `GET /api/admin/session` | – | Sitzung prüfen |
| `POST /api/admin/anmelden` | `passwort` | Admin-Sitzung eröffnen |
| `POST /api/admin/abmelden` | – | Admin-Sitzung im Client beenden |
| `GET /api/admin/zugaenge` | – | Zugänge, Projekte und Bereiche in Modell 2 lesen |
| `POST /api/admin/zugaenge` | `aktion`, `daten`, `revision` | Zugänge und Freigaben ändern. Aktionen stehen unten. |
| `POST /api/admin/ansicht` | `login` (`null` zum Beenden) | Lesevorschau starten oder beenden |
| `GET /api/admin/praesenz` | – | Letzten Kontakt und Besuchsverlauf lesen |
| `GET /api/admin/benutzer` | – | Nutzerkonfiguration von Modell 1 oder Modellkennung lesen |
| `POST /api/admin/benutzer` | `konfiguration`, `revision` | Nutzerkonfiguration von Modell 1 speichern |
| `POST /api/admin/benutzer/token` | – | Token für Modell 1 erzeugen |
| `GET /api/admin/freigaben` | – | Einzelfreigaben für Läufe in Modell 1 lesen |
| `POST /api/admin/freigaben` | `faelle`, `freigegeben` | Lesefreigaben für Läufe in Modell 1 setzen oder entziehen |
| `GET /api/admin/profile` | – | Profilkonfiguration und Revision lesen |
| `POST /api/admin/profile` | `konfiguration`, `revision` | Profilkonfiguration speichern |
| `GET /api/admin/katalog` | `sprache` (optional) | Auswahlwerte und Vorlagen des Admin-Editors lesen |
| `GET /api/admin/lernpfad` | `profil` | Lernpfad-Zuordnung eines Profils lesen |
| `POST /api/admin/lernpfad` | `id`, `inhalt`, `revision` | Eigenen Lernpfad speichern |
| `GET /api/admin/lernpfad/paar` | `projekt`, `basis`, `massnahme` | Paar aus Basis- und Maßnahmenlauf prüfen |
| `GET /api/admin/lernpfad/zugang` | `profil`, `login` | Lernpfad-Zugriff mit den bestehenden Freigaben prüfen |
| `POST /api/admin/lernpfad/bild` | Bildbytes | Bild für einen Lernpfad speichern |
| `GET /api/admin/projektarchiv` | – | Standorte und Projekte mit Archivstatus lesen |
| `POST /api/admin/projektarchiv` | `projekt`, `archiviert` | Projekt archivieren oder wiederherstellen |
| `GET /api/admin/pipeline` | `sprache` (optional) | Pipeline und Ressourcen lesen |
| `POST /api/admin/warteschlange` | `fall`, `aktion` | Warteschlange im Einzelrechnerbetrieb verwalten. Aktionen stehen unten. |
| `GET /api/admin/neuigkeiten` | – | Entwurf, Veröffentlichung und Revision lesen |
| `POST /api/admin/neuigkeiten` | `entwurf`, `revision`, `aktion` | `entwurf` speichern, `veroeffentlichen` oder `zurueckziehen` |
| `POST /api/admin/beobachtungen` | `standort`, `dateiname`, `csv`, `quelle`, `lizenz`, `methode`, `erfasst_am`, `synthetisch` | Beobachtungsreihe mit Herkunft importieren |

`POST /api/admin/warteschlange` akzeptiert `pausieren`, `fortsetzen`, `vorn`,
`hinten`, `entfernen` und `override`. `override` erlaubt den Start ohne
CPU- und RAM-Freigabe. Die Aktionen `pausieren` und `fortsetzen` betreffen
wartende Fälle. Einen laufenden Fall steuerst du mit `POST /api/lauf/anhalten`
und den Feldern `fall` und `angehalten`.

### Aktionen für Zugangsmodell 2

Für `POST /api/admin/zugaenge` enthält `daten` die Felder zur gewählten Aktion.

| Aktion | Pflichtfelder in `daten` | Weitere Felder in `daten` |
| --- | --- | --- |
| `zugang_anlegen` | `login`, `profil` | `bereich`, `alias`, `beobachter`, `gast`, `passwort` |
| `zugang_klonen` | `quelle`, `login` | – |
| `zugang_aendern` | `login` | `profil`, `bereich`, `alias`, `aktiv`, `beobachter`, `nur_zugewiesen`, `gast`, `palm_experte`, `startprojekt` |
| `passwort_neu` | `login` | `passwort` |
| `zugang_entfernen` | `login` | – |
| `projekt_setzen` | `projekt` | `eigentuemer`, `bereich`, `freigabe` |
| `projekt_szenarien_setzen` | `projekt`, `login`, `sichtbar`, `bearbeitbar` | – |
| `bereich_setzen` | `kennung`, `name` | `obergruppe` |
| `bereich_entfernen` | `kennung` | – |
| `legacy_setzen` | – | `stamm_szenarien`, `stamm_laeufe` |

Ein Passwortwechsel beendet die bisherigen Sitzungen des Zugangs. Wenn beim Anlegen
oder Passwortwechsel `passwort` fehlt, enthält die Antwort einmalig das erzeugte
Zufallspasswort in `startpasswort`. Beim Klonen wird immer ein Zufallspasswort erzeugt.
Vor dem Entfernen eines Zugangs mit eigenen Projekten deren Eigentum übertragen.
