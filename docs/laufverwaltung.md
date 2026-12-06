# Laufverwaltung: Warteschlange, Abarbeiter, Zustand

Stand 01.12.2026. Wie ein Simulationslauf vom Klick bis zum Ergebnis kommt, woher Pfade und Grenzen
stammen und wo man nachsieht. Code: [Warteschlange](../web/klimacheck_web/warteschlange.py),
[Batch](../web/klimacheck_web/batch.py), [Zulassung](../core/klimacheck_core/ressourcen.py).

Die Warteschlange auf dieser Seite gehört zum Einzelrechnerbetrieb (`KC_ROLLE=gesamt`). Bei getrenntem
Betrieb bearbeitet der Rechenknoten Fallbau und Einzelstarts aus Auftragsdateien. [Getrennter Betrieb](verteilter-betrieb.md)

## Woher die Pfade kommen

Alle Teile lesen dieselbe Umgebungsdatei `~/.config/klimacheck/umgebung.sh` (oder `KC_UMGEBUNG`).
Sie legt `KC_DATEN`, `KC_JOBS`, `KC_BATCHES` und weitere Pfade fest. Fehlt sie, gelten Vorgaben unter
`~/klimacheck_daten`, also ein anderer Datenordner als im Betrieb. Die Kommandozeile liest die Datei
selbst und meldet bei jedem Aufruf auf stderr die Quelle, die gesetzten Namen und den Ordner der
Warteschlange (`cli.env.loaded`, fehlt die Datei: `cli.env.missing`). Werte, die schon in der Shell
stehen, gewinnen.

```mermaid
flowchart LR
  U["umgebung.sh<br/>KC_DATEN, KC_JOBS, KC_BATCHES …"]
  U -->|"source in web/starten.sh"| S["Webserver :8008<br/>mit Abarbeiter (KC_ABARBEITER=1)"]
  U -->|"umgebung_laden()"| K["Kommandozeile<br/>klimacheck_web.warteschlange / .batch"]
  U -.->|"fehlt"| V["Vorgaben ~/klimacheck_daten<br/>(anderer Datenordner!)"]
```

## Ablauf eines Laufs

```mermaid
flowchart TD
  O["Oberfläche: Starten oder Batch anlegen"] --> E["einreihen()"]
  C["Kommandozeile: einreihen &lt;fall&gt;"] --> E
  E --> Q[("KC_DATEN/warteschlange/<br/>&lt;nr&gt;_&lt;fall&gt;.json")]
  Q --> A["Abarbeiter alle 5 s:<br/>erster Eintrag zuerst"]
  A --> Z{"Zulassung<br/>physische Kerne, real verfügbarer RAM"}
  Z -->|"reicht nicht"| H["Hinweis in status.json<br/>spätere Einträge warten mit"]
  H --> A
  Z -->|"reicht"| L["Laufprozess (eigene Prozessgruppe)"]
  L --> B["Fall bauen (falls nötig)"] --> P["pmeteo (nur LES)"] --> R["palmrun"] --> G["Ergebnisse ablegen"]
  L --> ST[("&lt;job&gt;/status.json")]
  L --> PR[("warteschlange/protokoll.jsonl")]
  G --> F[("FERTIG oder ABGEBROCHEN<br/>für Ergebnisleser")]
```

Mehrere Läufe rechnen gleichzeitig, wenn Kerne und RAM für alle reichen. Auf hal2 (Kernbudget 22) passen
zwei Läufe mit `-X 8`, sofern der RAM reicht; auf hal reicht es für einen. Die PALM-Prozesse eines Laufs zählen
über seine Sitzung zum Lauf, auch wenn mpirun sie in eigene Prozessgruppen setzt. Die Grenzen je Rechner kommen aus
`KC_RECHNER_KERNE`, `KC_LAUF_RAM_GIB` und `KC_RAM_RESERVE_GIB`.

Unter **Admin → Simulationen → Wartet oder ist als Nächstes vorgesehen** lassen sich Einträge der
lokalen Warteschlange pausieren, fortsetzen, an Anfang oder Ende setzen und entfernen. Pausierte
Einträge behalten ihre Position. Der Abarbeiter überspringt sie und prüft den nächsten Eintrag.
**Aus Warteschlange nehmen** beendet den Auftrag. Der Fall und seine Eingabedateien bleiben verfügbar.

Mit **Ohne CPU-/RAM-Prüfung starten** kann die Administration einen bereits gebauten oder
eingereihten Fall für den nächsten Durchgang des Abarbeiters freigeben. Solche Freigaben kommen vor der regulären
Warteschlange und stehen im Protokoll. Der gestartete Fall zählt bei der Zulassung weiterer Fälle
mit seinem geschätzten Ressourcenbedarf. Pausieren nimmt eine noch vorgemerkte Freigabe zurück.

## Zustände in status.json

```mermaid
stateDiagram-v2
  [*] --> queued: einreihen
  queued --> building: zugelassen
  queued --> cancelled: entfernen
  building --> running: gebaut
  building --> failed: Fallbau fehlgeschlagen
  running --> done: palmrun finished
  running --> failed: PALM oder pmeteo abgebrochen
  building --> cancelled: abbrechen
  running --> cancelled: abbrechen
  running --> running: anhalten / fortsetzen
```

Angehalten (06.12.2026): `anhalten` schickt `SIGSTOP` an alle Prozesse der Sitzung des Laufs (Laufprozess, palmrun,
mpirun, PALM-Ränge), `fortsetzen` `SIGCONT`. Der Zustand bleibt `running` mit `angehalten` (Zeitpunkt) und
`pausen_s` (Summe der Pausen). Kerne und Arbeitsspeicher bleiben reserviert. Ohne Restart-Ausgabe setzt PALM keine
Wanduhr-Grenze durch (`check_for_restart.f90`, `local_tremain.f90`); `abbrechen` beendet auch angehaltene Läufe.

Die Oberfläche zeigt `queued` als „wartet“, `building` als „wird vorbereitet“, `running` als „läuft“,
`done` als „fertig“, `failed` und `cancelled` als „abgebrochen“.

## Meldungen und Protokoll

Gründe stehen in `status.json` nie als Text, sondern als Meldungscode mit Parametern: Wartegründe in
`reasons`, Abbruchgründe in `message` (Codes `msg.run.*`, Prüfbogen
[9](i18n/sprachmodul-2i-warteschlange.md)). Das Protokoll `warteschlange/protokoll.jsonl` enthält je Zeile
`{zeit, fall, code, params}` mit Schlüsseln `log.queue.*`. Oberfläche, Batchstatus und Kommandozeile
setzen den Text erst beim Lesen über das Sprachmodul ein, deutsch oder englisch (`--sprache en`).
Ältere Batches behalten ihr `batch.log`; es wird im Batchstatus vor dem neuen Protokoll gezeigt.

## Nachsehen und eingreifen

In `web/`, mit `$PY = ~/dev/klimacheck/.venv/bin/python`. Die Befehle der Warteschlange nehmen `--sprache de|en`.
Englische Fassung dieser Seite: [Run management](laufverwaltung.en.md).

| Frage | Befehl |
|---|---|
| Was wartet oder läuft? | `$PY -m klimacheck_web.warteschlange liste` |
| Was ist passiert? | `$PY -m klimacheck_web.warteschlange protokoll [<fall>] [-n 50]` |
| Zustand eines Laufs | `cat $KC_JOBS/<fall>/status.json` |
| Fall herausnehmen, abbrechen, vorziehen | `$PY -m klimacheck_web.warteschlange entfernen\|abbrechen\|vorn <fall>` |
| Laufenden Lauf schlafen legen, fortsetzen | `$PY -m klimacheck_web.warteschlange anhalten\|fortsetzen <fall>` |
| Ohne Webserver abarbeiten | `$PY -m klimacheck_web.warteschlange abarbeiten` |
| Batch anlegen (heißt: einreihen) | `$PY -m klimacheck_web.batch anlegen batch.json` |
| Älteren, nie gestarteten Batch einreihen | `$PY -m klimacheck_web.batch starten <name>` |
