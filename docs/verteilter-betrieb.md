# Verteilter Betrieb: Webserver, Rechenknoten, Datenablage

Konzept, Stand 21.11.2026, zur Abstimmung mit dem Projektleiter. Anlass: Der Hauptserver ist ausgefallen; der
Betrieb soll auf einen kleinen Server umziehen, und Webserver und Modellrechnung sollen auf getrennten Rechnern
laufen können. Zielbild und Begründung: [ARCHITECTURE](../ARCHITECTURE.md#zielbild-webserver-modellkern-und-nutzerdaten-getrennt-festlegung-21112026).
Alle Aussagen über den Bestand beruhen auf dem Code von `main` (Stand `ca90e29`); die Fundstellen stehen in
Abschnitt 4.

## 1. Die Einheiten

| Einheit | Inhalt | Heute |
| --- | --- | --- |
| **Datenablage** („Datadisk“) | `KC_DATEN`: Projekte, Pakete, Varianten, Klima, Ergebnisablage (Schicht 1 und 2, git); `KC_JOBS`: Fälle mit eingefrorenen Eingaben und PALM-Ausgabe, auch 3D (Schicht 3); `KC_BATCHES` | `/datadisk/klimacheck_daten`, `~/dev/_palm_runs/JOBS` auf hal2 |
| **Modellkern** | Fall bauen (`fall_bauen.py`: Static Driver, palm_csd), PALM-meteo, `palmrun`, Ressourcenplaner, Ablage nach dem Lauf, Rohpaket | hal2 |
| **Webserver** | Oberfläche, Zugänge und Rechte, Szenarien, Fallrezepte, Anzeige und Export der Ergebnisse, Admin | hal2, gleicher Prozess startet auch die Rechnungen |
| **Nutzerdatenbank** | `KC_BENUTZER`: Zugänge mit Passwort-Hashes, Eigentum, Laufordnung | `~/.config/klimacheck/` auf hal2 |

Schon heute ist jeder Fall ein abgeschlossener Ordner: Rezept, eingefrorene Eingaben, `starten.sh` mit allen
Befehlen im Klartext, Marker `FERTIG`, `ABGEBROCHEN`, `WARTET`, `BATCH`, nach dem Lauf `OUTPUT/` (2D und 3D)
und das Eingabearchiv als NetCDF. Diese Ordner sind die Schnittstelle. Was fehlt, ist nur die Trennung von
„Auftrag erteilen“ (Web) und „Auftrag ausführen“ (Rechner).

## 2. Zielaufteilung

```
 Browser ──HTTPS──► Webknoten (klein)                  Rechenknoten (groß, ein oder mehrere)
                    Oberfläche, Zugänge, Rezepte        Dienst „kc-rechner“: Aufträge holen,
                    Ergebnisse lesen und zeigen         Fall bauen, PALM-meteo, palmrun,
                    KC_BENUTZER (nur hier)              Fortschritt spiegeln, Ergebnis ablegen
                         │  schreibt Aufträge,                │  liest Aufträge, schreibt Status,
                         │  liest Status und Ausgabe          │  OUTPUT am Laufende
                         └──────────► Datenablage ◄───────────┘
                                      KC_DATEN, KC_JOBS, KC_BATCHES
                                      (Netzfreigabe, auf beiden Rechnern unter gleichem Pfad)
```

Regeln:

1. **Der Webknoten startet keine Prozesse mehr.** Er legt einen Auftrag als Datei ab und liest den Status aus
   Dateien. Keine Netzwerk-API zwischen den Knoten, kein SSH vom Web zum Rechner, keine Zugangsdaten des
   Rechners auf dem Webknoten.
2. **Der Rechenknoten kennt keine Nutzer.** Er sieht Fallkennung, Rezept und Auftrag, nie `KC_BENUTZER`.
   Die Nutzerdatenbank bleibt auf dem Webknoten und gehört nicht auf die gemeinsame Ablage (Passwort-Hashes).
3. **Gleiche absolute Pfade** für `KC_DATEN`, `KC_JOBS` und `KC_BATCHES` auf beiden Rechnern. Rezepte,
   `batch.json` und `starten.sh` enthalten absolute Pfade; mit gleichen Pfaden bleiben sie unverändert gültig.
4. **PALM rechnet lokal.** `fast_io_catalog` (`KC_PALM_ARBEIT/tmp`) bleibt auf der lokalen Platte des
   Rechenknotens; `palmrun` kopiert die Ausgabe erst am Laufende nach `KC_JOBS/<fall>/OUTPUT`
   (`.palm.iofiles`, `out:tr`). Die Netzfreigabe trägt also keine laufende PALM-Ein-/Ausgabe.
5. **Nur der Rechenknoten schreibt git** im Datenordner (`klimacheck_web.ablegen` nach jedem Lauf). Der
   Webknoten schreibt Varianten und Rezepte als Dateien, ohne git (so ist es heute schon).
6. **Ein Betriebsschalter** `KC_ROLLE` = `gesamt` (Vorgabe, heutiges Verhalten auf einem Rechner), `web`
   oder `rechner`. Damit bleibt der Einzelrechner ohne Umbau lauffähig, und der Umzug geschieht durch
   Umschalten.

## 3. Die Schnittstelle: Aufträge und Status als Dateien

**Auftrag** (vom Webknoten): `KC_BATCHES/.auftraege/neu/<zeit>_<art>_<kennung>.json` mit Art, Fall oder
Batch, Rezept-Prüfsumme, Zeitpunkt, Erteiler-Kennung (nichtsprechende id, kein Name). Arten:

| Art | Heute im Webprozess | Danach |
| --- | --- | --- |
| `paket_bauen` | (Handaufruf `standort_bauen.py`) | Rechenknoten; erster Einsatz: Leerprojekt |
| `fall_bauen` | `subprocess.run` im Request (`Speicher.fall_bauen`) | Rechenknoten |
| `lauf` | `subprocess.Popen` auf `starten.sh` (`Speicher._lauf_starten`) | Rechenknoten |
| `batch` | `subprocess.Popen` auf Batchskript (`Batches.starten`) | Rechenknoten; ersetzt die Sperre `.rechner.lock` der Kette |
| `rohpaket` | `subprocess.Popen` auf `lauf_paket.py` (`lieferung.roh_packen`) | Rechenknoten |
| `stoppen` | – | Rechenknoten beendet den genannten Lauf |

**Übernahme:** Der Rechenknoten verschiebt die Datei atomar nach `laeuft/<knoten>/` (`rename` innerhalb
derselben Freigabe). Wer die Umbenennung gewinnt, hat den Auftrag; so können später mehrere Rechenknoten
dieselbe Warteschlange abarbeiten. Danach `fertig/` oder `fehler/` mit Ergebnis und Logverweis.

**Status** (vom Rechenknoten): `KC_JOBS/<fall>/status.json`, alle 30 s neu geschrieben: Phase (wartet,
baut, pmeteo, palm, kopiert, fertig, abgebrochen), Fortschritt aus `RUN_CONTROL` (heute liest das Web die
Datei direkt im lokalen PALM-Ordner), Restzeit, Knoten, Zeitstempel. Zusätzlich
`KC_BATCHES/.knoten/<knoten>.json` als Herzschlag mit freien Kernen und Speicher. Ist der Herzschlag älter als
drei Minuten, zeigt die Oberfläche „Rechenknoten nicht erreichbar“; Aufträge bleiben in der Warteschlange.

Die vorhandenen Marker (`FERTIG`, `ABGEBROCHEN`, `WARTET`, `BATCH`) bleiben, wie sie sind; `status.json`
ersetzt nur das, wofür das Web heute `/proc` und den lokalen PALM-Ordner braucht.

## 4. Was sich im Code ändert (Aufwand)

Nachgelesen in `web/klimacheck_web`. Die Stellen, die den Rechenrechner als den eigenen voraussetzen:

| Stelle | Heute | Änderung |
| --- | --- | --- |
| `speicher.py` `rezept_bauen` (auch über `fall_bauen`) | startet `fall_bauen.py` synchron im Request | Auftrag `fall_bauen`, Antwort sofort, Status pollen; `fall_vorbereiten` (nur Rezept) bleibt im Web |
| `speicher.py` `fall_vorbereiten`: Rezeptfeld `ausfuehrung` | Pfade von palmrun, PALM-Arbeitsordner und PALM-meteo des eigenen Rechners | bleibt leer (der Webknoten hat kein palmrun); das Rezept beschreibt die Rechnung, nicht den Rechner. Der Rechenknoten startet mit seiner eigenen Konfiguration und hält sie im Status und im Bauprotokoll fest. Dafür lockert `batch.fall_konfig` die Regel „ohne Startkonfiguration kein Start“ für die Rolle `rechner` |
| `speicher.py` `_lauf_starten` | `Popen` auf `starten.sh`, PID-Datei | Auftrag `lauf`; `starten.sh` unverändert, der Rechenknoten führt es aus |
| `speicher.py` `lauf_status`, `aktive_laeufe` | `/proc/<pid>`, `KC_PALM_ARBEIT/tmp/*/RUN_CONTROL` | `status.json` und Marker |
| `speicher.py` `_fortschritt`, `_teilausgabe`, Logpfad `KC_PALM_ARBEIT/<fall>.log` | lokaler PALM-Ordner | vom Rechenknoten in den Fallordner gespiegelt |
| `speicher.py` `palmrun_pruefen`, Log mit `xdg-open` öffnen | lokale Programme | auf dem Webknoten entfallen (Logs nur herunterladen, wie bei Konten heute) |
| `batch.py` `starten`, `laeuft` | `Popen`, `/proc` | Auftrag `batch`, Status aus Dateien |
| `pipeline.py` `_palm_jobs` | durchsucht `/proc` nach PALM-Prozessen | Herzschlag und `status.json` aller Knoten |
| `lieferung.py` `roh_packen` | `Popen` | Auftrag `rohpaket` |
| `Konfig.protokoll` | ein `web.jsonl` | je Rolle eine Datei (`web.jsonl`, `rechner-<knoten>.jsonl`), keine gemeinsamen Schreibzugriffe über das Netz |
| neu: `scripts/rechenknoten.py` | – | der Dienst: Warteschlange, Übernahme, Ausführung über die vorhandenen Bausteine (`lauf_block`, `ressourcen_befehl`, `ablegen`), Status, Herzschlag |

Unverändert bleiben: Fallrezept und Fallordner, `fall_bauen.py`, Ressourcenplaner (läuft nur noch auf dem
Rechenknoten), Batchformat, Ablage in drei Schichten, Anzeige und Export der Ergebnisse (das Web liest
`OUTPUT/*.nc` einschließlich 3D über die Freigabe), Zugangsmodell 2.

Einschätzung: überschaubar. Gut zehn Stellen in vier Dateien plus ein neuer Dienst von einigen hundert
Zeilen; keine Datenformate ändern sich. Die eigentliche Arbeit liegt im Testen mit zwei Rechnern und in der
Fehlerbehandlung (Knoten weg, Auftrag hängt, Freigabe kurz weg).

Paketbedarf: Der Webknoten braucht weiter numpy, netCDF4 und rasterio (Ergebnisanzeige, Plan-Upload, Export),
aber kein PALM, kein PALM-meteo und kein palm_csd. Der Rechenknoten braucht alles wie heute.

## 5. Datenablage und Netz

Wo die Datadisk physisch liegt, entscheidet die Hardware; das Konzept funktioniert in allen drei Fällen:

| Variante | Vorteil | Nachteil |
| --- | --- | --- |
| a) Auf dem kleinen Webserver, Rechenknoten bindet sie ein | Web und Daten bleiben erreichbar, wenn der Rechner ausfällt (der heutige Schadensfall) | Kleiner Server braucht genug Platte (heute 2,1 TB belegt) |
| b) Auf dem Rechenknoten, Webknoten bindet sie ein | Kurze Wege für große Ausgaben | Fällt der Rechner aus, steht auch die Oberfläche |
| c) Eigenes NAS, beide binden ein | Ausfälle getrennt | Ein Gerät mehr |

Empfehlung nach dem heutigen Ausfall: a) oder c). Freigabe als NFS (Linux zu Linux), gleiche Benutzer- und
Gruppenkennung auf beiden Rechnern, Uhrzeit über NTP. Die Übernahme der Aufträge verlässt sich nur auf
atomares Umbenennen, nicht auf Dateisperren über das Netz.

Datenmenge über das Netz: je Lauf einmal die Ausgabe am Ende (Beispiel: `kc_opendata_steinmuehle_ist_5`
derzeit 5,9 GB), dazu Lesezugriffe des Webs beim Anzeigen. Die Netzwerk-Erreichbarkeit nach außen
(Tunnel) liegt nur am Webknoten.

## 6. Reihenfolge

1. **Schnittstelle und Dienst** für `paket_bauen`, `fall_bauen` und `lauf`; `KC_ROLLE`; Status und
   Herzschlag. Auf einem Rechner mit `gesamt` und mit `web` + `rechner` nebeneinander prüfbar, bevor zwei
   Rechner im Spiel sind.
2. **Leerprojekt** als erster Nutzer der Schnittstelle (siehe unten): braucht nur `paket_bauen`, kein PALM.
3. **Batches, Pipeline-Übersicht, Rohpaket, Stoppen.**
4. **Umzug**: Datenablage einbinden, Webknoten mit `web`, Rechenknoten mit `rechner`.

## 7. Leerprojekt (erste Anwendung)

Ein neues Projekt ohne Open Data: Quadrat 100 × 100 m mit leerem Ist. Der Zugang lädt ein Luftbild hoch und
schiebt es im Quadrat zurecht, dann digitalisiert er darauf. Im Konzept:

- Webknoten: Upload und Lage des Bildes speichern (`projekte/<p>/eingaben/luftbild/` mit `HERKUNFT.md`:
  Datei, Hochlader-id, Datum, Lizenzangabe des Zugangs), Auftrag `paket_bauen` mit Art `leer`.
- Rechenknoten: leeres Standortpaket bauen (Gitter, Bodenvorgabe, keine Gebäude), wie jedes Paket mit
  Prüfsummen.

Vor der Umsetzung zu klären: Gitterweite, ob neben Verschieben auch Drehen und Maßstab nötig sind, Ortsangabe
für den Sonnenstand (Breite und Länge), Bodenvorgabe des leeren Ist, Rechte am hochgeladenen Bild.

## 8. Später

Mehrere Rechenknoten an derselben Warteschlange (die Übernahme durch Umbenennen erlaubt das bereits). Der
Nutzerteil lokal beim Nutzer (etwa V3).
