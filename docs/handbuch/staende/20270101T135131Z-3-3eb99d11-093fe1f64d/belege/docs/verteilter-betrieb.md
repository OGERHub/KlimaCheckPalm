# Verteilter Betrieb: Webserver, Rechenknoten, Datenablage

Konzept, Stand 21.11.2026, zur Abstimmung mit dem Projektleiter. Anlass: Der Hauptserver ist ausgefallen; der
Betrieb soll auf einen kleinen Server umziehen, und Webserver und Modellrechnung sollen auf getrennten Rechnern
laufen können. Zielbild und Begründung: [ARCHITECTURE](../ARCHITECTURE.md#zielbild-webserver-modellkern-und-nutzerdaten-getrennt-festlegung-21112026).
Der Einzelrechnerbetrieb verwendet seit 01.12.2026 eine lokale Warteschlange mit `status.json` und einem
Abarbeiter im Webserver. Im getrennten Betrieb übernimmt der Rechenknoten Fallbau und Einzelstart aus den
signierten Auftragsdateien in der gemeinsamen Ablage. [Lokale Laufverwaltung](laufverwaltung.md)

## 1. Die Einheiten

Die Tabelle dokumentiert den damaligen Einzelrechnerstand des Entwurfs.
Für die aktuelle Einrichtung und die gemeinsamen Verzeichnisse gilt die
[Installationsanleitung](../install/README.md#getrennter-betrieb).

| Einheit | Inhalt | Ausgangsstand des Entwurfs |
| --- | --- | --- |
| **Datenablage** („Datadisk“) | `KC_DATEN`: Projekte, Pakete, Varianten, Klima, Ergebnisablage (Schicht 1 und 2, git); `KC_JOBS`: Fälle mit eingefrorenen Eingaben und PALM-Ausgabe, auch 3D (Schicht 3); `KC_BATCHES` | `/datadisk/klimacheck_daten`, `~/dev/_palm_runs/JOBS` auf hal2 |
| **Modellkern** | Fall bauen (`fall_bauen.py`: Static Driver, palm_csd), PALM-meteo, `palmrun`, Ressourcenplaner, Ablage nach dem Lauf, Rohpaket | hal2 |
| **Webserver** | Oberfläche, Zugänge und Rechte, Szenarien, Fallrezepte, Anzeige und Export der Ergebnisse, Admin | hal2, gleicher Prozess startet auch die Rechnungen |
| **Nutzerdatenbank** | `KC_BENUTZER`: Zugänge mit Passwort-Hashes, Eigentum, Laufordnung | `~/.config/klimacheck/` auf hal2 |

Schon heute ist jeder Fall ein abgeschlossener Ordner: Rezept, eingefrorene Eingaben, `starten.sh` mit allen
Befehlen im Klartext, Marker `FERTIG`, `ABGEBROCHEN`, `WARTET`, `BATCH`, nach dem Lauf `OUTPUT/` (2D und 3D)
und das Eingabearchiv als NetCDF. Die Fallordner bilden die gemeinsame
Schnittstelle. Der getrennte Betrieb ergänzt die Auftragsdateien, mit denen
der Webknoten einen Fall an den Rechenknoten übergibt.
[Ablauf und Status eines Laufs](laufverwaltung.md).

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
| `paket_bauen` | (Handaufruf `standort_bauen.py`) | Rechenknoten für umfangreiche Paketaufträge. Das kleine Leerprojekt entsteht direkt am Webknoten |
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
| `web/klimacheck_web/rechenknoten.py` | – | der Dienst: Warteschlange, Übernahme, Ausführung über die vorhandenen Bausteine (`lauf_block`, `ressourcen_befehl`, `ablegen`), Status, Herzschlag |

Unverändert bleiben: Fallrezept und Fallordner, `fall_bauen.py`, Ressourcenplaner (läuft nur noch auf dem
Rechenknoten), Batchformat, Ablage in drei Schichten, Anzeige und Export der Ergebnisse (das Web liest
`OUTPUT/*.nc` einschließlich 3D über die Freigabe), Zugangsmodell (seit 14.12.2026 Modell 3).

Einschätzung: überschaubar. Gut zehn Stellen in vier Dateien plus ein neuer Dienst von einigen hundert
Zeilen; keine Datenformate ändern sich. Die eigentliche Arbeit liegt im Testen mit zwei Rechnern und in der
Fehlerbehandlung (Knoten weg, Auftrag hängt, Freigabe kurz weg).

Der Webknoten braucht numpy, netCDF4 und rasterio für Ergebnisanzeige, Plan-Upload und Export. Der
PALM-Baumkatalog verwendet `palm_csd`. PALM und PALM-meteo laufen auf dem Rechenknoten.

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

## 6. Rechner austauschbar halten

Hardware (Angabe des Projektleiters 21.11.): hal2 ist der Laptop und nicht der Rechenknoten. Webknoten wird
ein älterer Desktop mit vier Kernen und ausreichend RAM und Platte; Rechenknoten der große Rechner oder ein
älterer Hochleistungsrechner. Beide sollen austauschbar sein.

- **Der Rechenknoten misst sich selbst.** Der vorhandene Ressourcenplaner (`core/klimacheck_core/ressourcen.py`)
  liest zur Laufzeit die physischen Kerne (sysfs) und den verfügbaren Speicher (`/proc/meminfo`) und lässt
  einen Lauf nach der Kernregel vom 27.12.2026 (creu, ersetzt die Festlegung vom 18.11.) zu: Ein Lauf und auch
  mehrere Läufe zusammen dürfen alle physischen Kerne nutzen; passt die Summe nicht, wartet der Lauf. Abgelehnt wird nur, wer mehr Kerne verlangt, als
  der Rechner hat. Dazu kommt eine RAM-Reserve von mindestens 20 %. Das gilt unverändert auf jedem Rechner; seine
  Sperrdatei liegt künftig auf der lokalen Platte des Knotens, nicht auf der Freigabe.
- **Knotenprofil statt fester Werte:** Kerne je PALM-Lauf (`-X` in `KC_PALMRUN_OPTIONEN`, heute fest 8),
  Pfade zu palmrun und PALM-meteo, lokaler PALM-Arbeitsordner stehen in der Umgebung des Knotens, nicht im
  Rezept. Der Herzschlag meldet Kerne, RAM und Kerne je Lauf; die Oberfläche zeigt vor dem Start, ob ein Fall
  auf den vorhandenen Knoten passt, statt ihn endlos warten zu lassen.
- **Webknoten** braucht Python mit den Webpaketen und `palm_csd` für die Baumauswahl.

## 7. Schutz

**Ist-Zustand (nachgelesen):** Der Tunnel leitet die öffentliche Adresse auf `127.0.0.1:8008` des Rechners
weiter. Ob vor dem Tunnel bei Cloudflare eine eigene Zugangsprüfung (Cloudflare Access) eingerichtet ist,
steht nicht im Repository; die Tunnelkonfiguration wurde laut [Netzbetrieb](web/de/netzbetrieb.md) nie als
öffentliches Deployment geprüft. Der Schutz liegt damit in der Anwendung.

**Korrektur 22.11.2026:** Die erste Fassung dieses Abschnitts nahm an, über den Tunnel komme jede Anfrage mit
der Absenderadresse `127.0.0.1` an. Das stimmt nicht: uvicorn (0.54.0 in der venv) übernimmt bei Verbindungen
von `127.0.0.1` und `::1` die Adresse aus `X-Forwarded-For` (Voreinstellung `proxy_headers=True`,
`FORWARDED_ALLOW_IPS=127.0.0.1,::1`, `uvicorn/config.py`). Das Webprotokoll zeigt für Abrufe über den Tunnel
entsprechend die öffentliche Adresse. Die drei folgenden Punkte waren daher nach aller Wahrscheinlichkeit
**keine offene Lücke**; sie hätten nur gegolten, wenn der Tunnel diesen Kopf nicht setzt oder uvicorn ohne
Proxyköpfe gestartet würde. Die Maßnahmen 1–3 bleiben als Absicherung unabhängig von dieser Voreinstellung.
Fassung vom 21.11.:

- Mit `KC_PUBLIC_MODE=1` verlangt jede Seite eine Anmeldung (Token, künftig Login und Passwort), der
  Adminbereich zusätzlich das Adminpasswort.
- Mit `KC_PUBLIC_MODE=0` gilt der LAN-Modus: Anfragen von `127.0.0.1` brauchen keinen Schlüssel
  (`web/klimacheck_web/zugang.py`, `lokal`). Über den Tunnel kommt **jede** Anfrage von `127.0.0.1`. Stünde der
  Schalter auf 0, wäre die Oberfläche über die öffentliche Adresse ohne Anmeldung bedienbar (Adminbereich
  weiter mit Passwort). `web/starten.sh` verhindert das nicht, weil 0 und `127.0.0.1` die Vorgaben sind.
- Aus demselben Grund sieht die Sperre nach fünf falschen Adminpasswörtern je Minute nur eine Adresse
  (`127.0.0.1`): Sie bremst alle zugleich und unterscheidet keine Angreifer.

Seit 13.12.2026 (DECISIONS, Nutzerverwaltung Schritt A) gibt es den Schalter und den LAN-Modus nicht mehr: Jede
Anfrage braucht einen Zugang oder die Admin-Anmeldung, auch von `127.0.0.1`, und `KC_HOST` ist fest `127.0.0.1`
([Netzbetrieb](web/de/netzbetrieb.md#entfallen-seit-13122026)).
- Das Adminpasswort steht im Klartext in `umgebung.sh` und ist zugleich der Schlüssel, mit dem alle
  Nutzersitzungen signiert werden.

**Maßnahmen** (klein, vor dem Umzug; 1–3 umgesetzt 21.11.2026, [Schutz hinter dem Tunnel](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026)):

1. Anfragen, die über den Tunnel kommen (Kopf `Cf-Connecting-Ip`), nie als lokal behandeln; der LAN-Modus
   ohne Schlüssel gilt nur ohne diesen Kopf. Damit hängt der Schutz nicht mehr an einem Schalter.
2. Die Absenderadresse für Sperren und Protokoll aus `Cf-Connecting-Ip` nehmen, wenn die Anfrage vom lokalen
   Tunnel kommt.
3. Eigenen zufälligen Sitzungsschlüssel (`KC_SITZUNG_SCHLUESSEL`) statt des Adminpassworts; das Adminpasswort
   nur noch als Hash speichern.
4. Optional bei Cloudflare: Access-Regel nur für `/admin` und `/api/admin/*` (zweite Anmeldung beim Anbieter),
   die normale Oberfläche bleibt ohne zusätzliche Hürde für Gruppen.

**Rechenknoten an den Webknoten binden:**

- Der Rechenknoten hat **keinen offenen Port** und ist von außen nicht erreichbar. Er spricht nur mit der
  Freigabe im lokalen Netz; Tunnel und öffentliche Adresse bleiben allein am Webknoten.
- Die Freigabe wird nur für die Adresse des jeweils anderen Rechners exportiert (NFS-Export auf eine IP,
  `root_squash`).
- **Aufträge sind signiert.** Webknoten und Rechenknoten teilen einen Knotenschlüssel, der nicht auf der
  Freigabe liegt (je `~/.config/klimacheck/knoten.schluessel`, beim Koppeln einmal übertragen). Der Webknoten
  unterschreibt jeden Auftrag (HMAC über Inhalt und Zeit); der Rechenknoten verwirft unsignierte oder zu alte
  Aufträge.
- **Der Rechenknoten führt keine Skripte von der Freigabe aus.** Wer auf die Freigabe schreiben kann, könnte
  sonst über `starten.sh` beliebige Befehle auf dem Rechenknoten ausführen. Er erzeugt die Befehle selbst aus
  dem geprüften Rezept (`fallrezept.laden`, Prüfsumme im signierten Auftrag) mit den vorhandenen Bausteinen
  (`lauf_block`, `ressourcen_befehl`); `starten.sh` im Fallordner bleibt als lesbares Protokoll.
- Koppeln ist ein einmaliger Schritt (Schlüssel erzeugen, auf beide Rechner, Freigabe einbinden); einen
  Rechenknoten tauschen heißt: neuen Knoten koppeln, alten Schlüssel löschen.

## 8. Reihenfolge

0. **Schutzmaßnahmen 1–3** aus Abschnitt 7, unabhängig vom Umzug.
1. **Schnittstelle und Dienst** für `paket_bauen`, `fall_bauen` und `lauf`; `KC_ROLLE`; Status und
   Herzschlag. Auf einem Rechner mit `gesamt` und mit `web` + `rechner` nebeneinander prüfbar, bevor zwei
   Rechner im Spiel sind.
2. **Leerprojekt mit amtlichem Luftbild** als Anwendung mit gemeinsamem Projektordner. Der Rechenknoten kann spätere Fallaufträge aus dem dort abgelegten Paket bauen.
3. **Batches, Pipeline-Übersicht, Rohpaket, Stoppen.**
4. **Umzug**: Datenablage einbinden und beide Rollen mit dem [Installer](../install/README.md#getrennter-betrieb) einrichten.

### Erster Durchstich: Einzelstart

Im ersten Schritt bearbeitet ein Rechenknoten einen Auftrag zur Zeit. Der Webserver
nimmt über den vorhandenen Einzelstart einen Auftrag für einen bereits gebauten
Fall an. Dazu gehören ein gültiges Fallrezept und das zugehörige Bauprotokoll. Der
Webserver signiert die Fallkennung und die Prüfsummen beider Dateien. Der
Rechenknoten prüft den Auftrag, übernimmt ihn atomar und startet die vorhandene
Ressourcenplanung. PALM-Pfad, Prozesszahl und Arbeitsordner stammen aus der
lokalen Konfiguration des Rechenknotens; ein Fall mit `palm_prozesse` rechnet mit dieser kleineren Zahl
(`batch.prozesse_fuer_fall`). Die Befehle werden dort aus dem
installierten Code erzeugt. Startskripte aus dem gemeinsamen Jobordner sind
für diesen Ablauf ohne Funktion.

`KC_ROLLE=gesamt` ist der Einzelrechnerbetrieb. Für den getrennten Einzelstart
verwenden beide Knoten dieselben Pfade für `KC_DATEN`, `KC_JOBS` und `KC_BATCHES`.
`KC_KNOTENSCHLUESSEL` verweist auf die jeweilige lokale Kopie des gemeinsamen
Knotenschlüssels. Die Vorgabe ist `~/.config/klimacheck/knoten.schluessel`. Der
Schlüssel liegt außerhalb der gemeinsamen Datenablage. Der Rechenknoten benötigt
den PALM- und Python-Stand wie im Einzelrechnerbetrieb.

```bash
bash install/knoten_starten.sh web
bash install/knoten_starten.sh rechner
```

`--einmal` verarbeitet höchstens einen Auftrag. Der Webserver liest Status und
Fortschritt des Einzelstarts aus der Ablage. Wartende Aufträge bleiben bei einem
Ausfall in der Warteschlange. Ein beim Ausfall bereits übernommener Auftrag zeigt
einen veralteten Status und erfordert vor einem erneuten Start eine Prüfung des
Rechenknotens. Das verhindert eine Doppelrechnung bei laufendem Modellprozess.

Batchstart, Rohpaket-Erzeugung und die verteilte Ressourcenübersicht folgen
separat. Der getrennte Fallbau verwendet dieselbe Warteschlange.

### Fallbau auf dem Rechenknoten

Der Webserver friert das Fallrezept ein. „Nur bauen“ und „Bauen und starten“
legen je einen signierten Auftrag mit Rezeptprüfsumme ab. Der Rechenknoten
prüft das Rezept und seine Quelldateien, baut mit dem vorhandenen Fallbauer
und schreibt das Bauprotokoll und die NetCDF-Eingaben in den Jobordner.
Bei „Bauen und starten“ übernimmt er den Einzelstart direkt nach dem Bau.
Die Browserseite fragt den Auftragsstatus ab und zeigt den Bau oder die
lokalisierte Fehlermeldung. Der Einzelrechnerbetrieb baut wie bisher synchron.

Die Prüfung verwendete ein temporäres Standortpaket ohne externe Baumvorlagen.
Beide Varianten erzeugten einen NetCDF-Treiber, der für die Kontrolle wieder
eingelesen wurde. Im kombinierten Ablauf stand ein Testprogramm anstelle von
PALM. Eine Rechenabnahme auf zwei Rechnern steht aus.

### Befund zu den Installationsroutinen

Der [interaktive Installer](../install/README.md#getrennter-betrieb) prüft die bereitgestellte Ablage
und richtet den Web- oder Rechenknoten passend zur Rolle ein. Er verwendet einen lokalen
Knotenschlüssel pro Knoten, passt die PALM-Pfade auf dem Rechenknoten an und kann die jeweiligen
systemd-Benutzerdienste einrichten. Die Betriebsabnahme auf zwei Rechnern steht aus.

## 9. Leerprojekt (erste Anwendung)

Im Webfrontend legt **Leeres Projekt** ein eigenes Standortpaket im gemeinsamen Projektordner an.
Der Schulmittelpunkt kommt aus eingegebenen WGS84-Koordinaten und wird in die ETRS89-UTM-Zone 32
oder 33 übertragen. Die Ausdehnungen sind volle Seitenlängen von 10 bis 500 m, mit 100 m je
Seite als Vorgabe. Die Rasterzellen sind 1 m breit. Das leere Ist führt ebenes Gelände und
kurzen Rasen über mittlerem Boden als Fallback. Es verwendet die Katalogklasse `rasen`
mit PALM `vegetation_type = 3` und `soil_type = 2`.

Der Webknoten erzeugt das kleine Paket lokal in der gemeinsamen Ablage und veröffentlicht den
Projektordner mit Prüfsummen. Im Zugangsmodell 3 ist die Projektleitung gesetzt (nicht geteilt),
bevor das Projekt für den Zugang im Katalog erscheint. Der Rechenknoten verwendet das Paket bei
späteren Fallaufträgen über die bestehende Schnittstelle. Vertikales Modellgitter und Puffer
werden beim Fallbau wie für die anderen Standorte aus dem Fallrezept bestimmt.

Das amtliche Luftbild für Hessen und NRW ist bereits georeferenziert. KlimaCheck lädt es beim
Anlegen im Hintergrund, richtet es am Modellgitter aus und zeigt die Bildquelle unter der
Karte. Die Digitalisierung erfolgt als Maßnahmen im Szenario `kartierung`. Die
[Bedienhilfe](web/de/anleitung.md#schulhof-am-luftbild-kartieren) und der Lernpfad stehen in
beiden Oberflächensprachen bereit.

Das frühere Konzept für ungeoreferenzierte Bilddateien bleibt ein eigener Anwendungsfall.
Dazu gehören manuelles Verschieben, Drehen und gleichmäßiges Skalieren anhand einer bekannten
Strecke sowie Quelle und Lizenz beim Upload. Ein eigener Geokodierungsdienst wäre für eine
Adresssuche gesondert auszuwählen.

## 10. Später

Mehrere Rechenknoten an derselben Warteschlange (die Übernahme durch Umbenennen erlaubt das bereits). Der
Nutzerteil lokal beim Nutzer (etwa V3).
