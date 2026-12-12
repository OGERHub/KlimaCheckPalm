# Admin-Hilfe

## Admin-Rezepte für den Alltag

Die Pfade beziehen sich auf dieselbe Instanz, in der du angemeldet bist.
In den API-Beispielen ersetzt du Platzhalter wie `PROJEKT` und `FALLKENNUNG`.
Die JSON-Beispiele sind die Daten der jeweils genannten Anfrage.

### Zugang anlegen und Projekte zuweisen

1. Unter **Admin → Nutzerzugänge → Zugänge bearbeiten** Login, Profil und
   Bereich wählen und **Zugang anlegen**. Bei einem eigenen Passwort beide
   Felder ausfüllen. Zwei leere Felder erzeugen ein einmal angezeigtes Startpasswort.
2. Unter **Projekte** die passende Zuordnung wählen. Für ein eigenes Projekt
   den Zugang als **Eigentümer** speichern. Für eine gemeinsame Ist-Vorlage
   **Freigabe → Bereich** wählen und beim Zugang denselben Bereich setzen.
   Für einzelne Varianten **Szenariofreigaben** öffnen und für den Zugang
   **Sichtbar** und bei Bedarf **Bearbeitbar** wählen. Das Profil muss die
   gewünschte Aktion ebenfalls erlauben.
3. Bei Bedarf **Nur zugewiesene Projekte** einstellen, das **Startprojekt**
   wählen und in der Zugangszeile speichern. **Ansicht als** prüft die
   Sichtbarkeit. Schreibrechte mit der regulären Anmeldung des Kontos prüfen.

<details>
<summary>API-Beispiel</summary>

Mit `GET /api/admin/zugaenge` die Revision lesen. Per
`POST /api/admin/zugaenge` einen Zugang mit `zugang_anlegen` erstellen. Mit
der Revision aus der Antwort im selben Endpunkt eine Szenariofreigabe setzen.

```json
{
  "aktion": "projekt_szenarien_setzen",
  "revision": "REVISION",
  "daten": {
    "projekt": "PROJEKT",
    "login": "KONTO",
    "sichtbar": ["ist", "variante"],
    "bearbeitbar": ["variante"]
  }
}
```

Die Listen ersetzen die bisherige Szenariofreigabe dieses Zugangs für das Projekt.

</details>

### Lernpfad anlegen und einem Kurs zuweisen

1. **Admin → Lernpfade** öffnen. **Leer beginnen** wählen oder eine Vorlage
   als eigenen Pfad kopieren. Im **Geführten Formular** die Inhaltssprache
   wählen und Titel sowie den ersten Auftrag eintragen. Mit **Pfad speichern**
   den Pfad in die Bibliothek übernehmen.
2. Unter **Admin → Profile → Lernpfad zuordnen** das Profil, den Pfad und das
   Projekt wählen. Wenn ein Schritt Ergebnisse vergleicht, einen passenden
   Basis- und Maßnahmenlauf auswählen. Die Paarprüfung beachten und
   **Speichern und anwenden** wählen.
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
`null`. `GET /api/admin/lernpfad/zugang?profil=PROFIL&login=KONTO` prüft,
ob der gewählte Zugang die Zuordnung nutzen kann.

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
erwarten ebenfalls `fall`.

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
Kennungen müssen übereinstimmen. Der Server prüft, dass der Fall gebaut wurde,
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
abrufen. Der Bericht zeigt beide Modellortszeiten pro Ausgabeindex. Vor der
Interpretation prüfen, ob sie übereinstimmen.

</details>

### Besuche und Warteschlangenverlauf nachsehen

1. **Admin → Nutzerzugänge → Zuletzt gesehen** öffnen und die Übersicht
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

## API-Referenz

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
| `zugang_anlegen` | `login`, `nutzervorlage` | `bereich`, `alias`, `beobachter`, `gast`, `passwort` |
| `zugang_klonen` | `quelle`, `login` | – |
| `zugang_aendern` | `login` | `nutzervorlage`, `rechte` (Abweichungen von der Nutzervorlage, z. B. `{"palm_bearbeiten": true}`), `bereich`, `alias`, `aktiv`, `beobachter`, `nur_zugewiesen`, `gast`, `startprojekt` |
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

## Betrieb und Verwaltung

Unter **Simulationen** liegen Pipeline und Warteschlange. **Lernpfade** öffnet die
Vorlagenbibliothek. Unter **Profile** stellst du Werkzeuge, Rechte und Kurszuordnungen
ein. **Standorte und Projekte** verwaltet das Archiv. **Nutzerzugänge** bündelt Konten,
Projekt- und Szenariofreigaben, Bereiche und den Legacy-Stamm. Unter **JSON** kannst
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

**Profile** gliedert die Bearbeitung in Darstellung, Auswahl, Bäume, Rechnung und
Rechte. In Zugangsmodell 2 liegen Konten und Projektzuordnungen unter
**Nutzerzugänge → Zugänge bearbeiten**. Die Verwaltung speichert Änderungen
über die jeweilige Aktion. Unter **Zuletzt gesehen** und **Besuchsverlauf** kannst
du Besuche prüfen. Zeitfilter wirken auf den betrachteten Zeitraum.

**Übersicht aktualisieren** liest ausschließlich Metadaten und Prozesszustände.
Verwaiste Prozessnummern werden nicht als laufende Batches gezählt.
Datenfehler bleiben sichtbar. Die Übersicht zeigt auch physische Kerne, die
Obergrenze nach Abzug von zwei Kernen, PALM-Prozesszahl sowie aktuell verfügbaren
RAM und dessen Mindestreserve. API: `GET /api/admin/pipeline`, nur mit gültiger
Admin-Anmeldung. Eine konkrete Bestandsaufnahme und ihre Grenzen stehen im
[Pipelinebericht](../../pipeline-pruefung.md).

### Zugänge und Einzelfreigaben in Modell 1

Dieser Abschnitt gilt für Installationen mit den früheren Personen- und
Gruppentokens. In Zugangsmodell 2 werden fertige Ergebnisse über das
Projekteigentum, Ist-Vorlagen und gezielte Szenariofreigaben sichtbar.
Siehe das Rezept zur Projektzuweisung am Anfang der Admin-Hilfe.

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
`palmrun` auch ohne geladene PALM-Umgebung gefunden wird. Dann:

```bash
~/dev/klimacheck/web/starten.sh        # http://127.0.0.1:8008
```

**Im lokalen Netz (Client-Server).** PALM und der Webserver laufen auf dem Rechenrechner, der
Browser auf einem beliebigen Rechner im LAN. In `~/.config/klimacheck/umgebung.sh` die Zeile
`# export KC_HOST=0.0.0.0` einkommentieren (oder `KC_HOST=0.0.0.0 web/starten.sh`), im Firewall
Port 8008/tcp für das lokale Netz öffnen (`sudo ufw allow from 192.168.0.0/16 to any port 8008 proto tcp`,
Netz anpassen) und im Browser `http://klimacheck-server:8008` aufrufen. Beim ersten Aufruf fragt die Seite nach dem
Zugangsschlüssel `KC_ZUGANG` aus derselben Datei (`install/04_klimacheck.sh` erzeugt ihn und behält einen
vorhandenen); danach merkt sich der Browser die Anmeldung 30 Tage. Am Server selbst
(`http://127.0.0.1:8008`) braucht es keinen Schlüssel. Ohne Schlüssel startet `starten.sh` mit einer
anderen Adresse als 127.0.0.1 nicht. Alle Nutzer teilen einen Schlüssel und sehen dieselben Projekte;
die Verbindung ist unverschlüsseltes HTTP, also nur für ein vertrauenswürdiges lokales Netz. Auf einem
anderen Rechner heißt „Im Editor öffnen“ im Log „Herunterladen“. Ein neuer Schlüssel: Zeile `KC_ZUGANG`
in `umgebung.sh` ändern und den Server neu starten; alte Anmeldungen verfallen damit. Schritt für Schritt: [Netzbetrieb](netzbetrieb.md).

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
| `KC_HOST` | `127.0.0.1` | Adresse des Webservers; `0.0.0.0` macht ihn im lokalen Netz erreichbar |
| `KC_PORT` | `8008` | Port des Webservers |
| `KC_ZUGANG` | (von `install/04_klimacheck.sh`) | Zugangsschlüssel für Browser auf anderen Rechnern |
| `KC_IMPRESSUM` | `~/.config/klimacheck/impressum.json` | Name, Web und Kontakt für die Fußzeile |

Impressum: `web/starten.sh --name "…" --web "…" --kontakt "…"` schreibt die drei Angaben in
`KC_IMPRESSUM` und zeigt sie in der Fußzeile; fehlende Angaben bleiben, wie sie in der Datei
stehen. Mit „Erweitert“ erscheint oben „Werkzeuge“: alle Werkzeuge aus
[docs/werkzeuge.md](../../werkzeuge.md) und die Standort-Rezepte mit kopierbaren Aufrufen, filterbar.
Die Seite startet nichts.
