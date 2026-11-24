# KlimaCheck auf einem anderen Rechner einrichten

Die Installationsskripte unterstützen KlimaCheck auf einem Einzelrechner oder getrennt als Web- und
Rechenknoten. Zielsysteme sind Debian und Ubuntu.

## Linux-Empfehlung

Für eine Neuinstallation auf x86-64 empfehlen wir **Ubuntu Server 24.04 LTS (Noble Numbat)** auf beiden
Knoten. Für einen Rechenknoten, der auch als grafischer Arbeitsplatz dient, eignet sich **Ubuntu Desktop
24.04 LTS** mit derselben Paketbasis. Die Empfehlung orientiert sich an der Noble-Toolchain des
bisherigen Arbeitsrechners. Ubuntu 24.04 LTS erhält reguläre Sicherheitswartung bis Mai 2029.
[Ubuntu-Veröffentlichungshinweise](../docs/literatur/literatur.md#ubuntu2404release)

## Getrennter Betrieb

Auf jedem Knoten im jeweiligen KlimaCheck-Checkout den Dialog starten.

```bash
bash install/installieren.sh
```

1. Die gemeinsame Ablage auf beiden Rechnern vorab bereitstellen. Für `KC_DATEN`, `KC_JOBS` und
   `KC_BATCHES` dieselben absoluten, aufgelösten Pfade wählen. Standardmäßig liegen die Jobs in
   `KC_DATEN/JOBS` und Aufträge und Batches in `KC_DATEN/batches`. Beide Dienstbenutzer brauchen
   Lese- und Schreibzugriff. Bei NFS müssen Benutzer- und Gruppenkennung zusammenpassen.
2. **Webknoten einrichten.** `web` wählen und die Pfade bestätigen. Der Installer prüft die Systempakete,
   richtet die Python-Umgebung ein und verwendet für den PALM-Baumkatalog `palm_csd` aus dem geprüften
   PALM-Archiv oder aus der vorhandenen lokalen Installation (`KC_PALM_CSD`). Der Webdienst bindet
   standardmäßig an `127.0.0.1:8008`. Die Nutzerdatenbank liegt lokal auf dem Webknoten.
3. **Koppeln.** Die auf dem Webknoten erzeugte Schlüsseldatei vertraulich auf den Rechenknoten kopieren.
   Die Vorgabe auf jedem Rechner ist `knoten.schluessel` neben der lokalen `umgebung.sh`. Beide Dateien
   brauchen den gleichen Inhalt. Die lokale Kopie muss dem Dienstbenutzer gehören und Modus `600` haben.
4. **Rechenknoten einrichten.** `rechner` wählen und dieselben Ablagepfade angeben. Der Installer prüft
   die lokale Schlüsseldatei und richtet PALM und PALM-meteo ein. Er stellt die PALM-Pfade auf den
   gemeinsamen Jobordner und den lokalen Arbeits- und Temporärordner ein. Bei einer vorhandenen
   PALM-Konfiguration sichert er die ursprüngliche Datei als `.palm.config.gfortran_default.vor-knoten`.
5. **Dienst wählen.** `vorbereiten` schreibt die systemd-Benutzereinheit, `starten` aktiviert und startet
   sie über `systemctl --user`. `nein` richtet nur die Installation ein. Die Einheiten heißen
   `klimacheck-web.service` und `klimacheck-rechenknoten.service`. Der Benutzer-Dienstmanager muss
   verfügbar sein. Ob er schon beim Systemstart läuft, hängt von der Rechnerkonfiguration ab.
   Laufende Dienste übernehmen geänderte Einstellungen beim nächsten Neustart. Vor einem Wechsel
   der gemeinsamen Pfade laufende Aufträge abschließen lassen und beide Dienste beenden.

Der Installer prüft die Debian-/Ubuntu-Pakete der gewählten Rolle. Fehlende Pakete können mit dem
ausgegebenen apt-Befehl oder mit `bash install/installieren.sh --interaktiv --ja` eingerichtet werden.
Auf dem Rechenknoten gehören dazu Compiler, CMake, Make, MPI, NetCDF-C und -Fortran, FFTW, GDAL und
Python. PALM-meteo und KlimaCheck erhalten eigene Python-Umgebungen. Vorhandene lokale Einstellungen und der
Knotenschlüssel werden bei gleicher Rolle wiederverwendet. Für eine zweite Rolle im selben Benutzerkonto
eine eigene Datei über `KC_UMGEBUNG` wählen. Lokale PALM-, Python- und Dienstkonfiguration gehören
außerhalb der gemeinsamen Ablage. Bei einem Ausfall der Freigabe prüft der Startbefehl die erwarteten
Verzeichnisse erneut. Welche Freigabe unter dem gemeinsamen Pfad eingehängt ist, stellt der Betrieb sicher.

Ohne Dialog lassen sich Pfade vorgeben und die Rolle explizit auswählen.

```bash
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle web --dienst vorbereiten
KC_DATEN=/srv/klimacheck_daten bash install/installieren.sh --rolle rechner --dienst vorbereiten
bash install/pruefen.sh
```

`--archiv DATEI` verwendet ein lokales PALM-Archiv. Ohne Dienst im Vordergrund mit
`bash install/knoten_starten.sh web` oder `bash install/knoten_starten.sh rechner` starten. Bei einer
abweichenden Umgebungsdatei `KC_UMGEBUNG` auch vor diesen Aufrufen und vor `install/pruefen.sh` setzen.
Die Webprüfung ruft den deutschen Sprachkatalog in der Webanwendung ab und prüft HTTP-Status und Inhalt.
Für einen einzelnen Abfragetakt des Rechenknotens `--einmal` anhängen. Dieser Aufruf kann einen wartenden
Auftrag übernehmen.

[Verteilter Betrieb](../docs/verteilter-betrieb.md#erster-durchstich-einzelstart)

### Abnahme auf zwei Rechnern

1. Auf beiden Rechnern denselben KlimaCheck-Arbeitsstand verwenden und eine gemeinsame **Testablage**
   mit einem bekannten, kleinen Standortpaket unter demselben absoluten Pfad bereitstellen. Vom einen
   Rechner eine Testdatei anlegen und vom anderen lesen. Auf beiden als jeweiliger Dienstbenutzer
   Lese- und Schreibzugriff prüfen.
2. Den Installer zuerst als `web` und nach der Schlüsselübertragung als `rechner` ausführen. Für eine
   Neuinstallationsprüfung frische lokale Arbeitsordner (`KC_DEV`), eine frische KlimaCheck-venv
   (`KC_VENV`) und bei bestehenden Installationen eine eigene Umgebungsdatei (`KC_UMGEBUNG`) nutzen.
   Der Aufruf `bash install/installieren.sh --interaktiv --ja` umfasst die Einrichtung fehlender
   Systempakete. Die lokale Schlüsseldatei aus dem vom Webinstaller genannten Pfad vertraulich in
   die lokale Konfiguration des Rechenknotens kopieren. Modus `600` setzen. Im Dialog für diesen Test
   `Benutzerdienst: nein` wählen. Auf beiden Rechnern muss `bash install/pruefen.sh` mit Rückgabewert 0 enden.
3. Auf dem Webknoten `bash install/knoten_starten.sh web` starten. Mit den Standardwerten muss
   `curl -fsS http://127.0.0.1:8008/api/sprache/de` auf dem Webknoten den Sprachkatalog liefern.
   Wenn der Browser auf einem anderen Rechner läuft, dort `ssh -N -L 18008:127.0.0.1:8008 BENUTZER@WEBKNOTEN`
   ausführen und `http://127.0.0.1:18008` öffnen.
4. Im Browser beim kleinen Teststandort und der Variante **Ist** ein neues Rezept im **Oberflächenmodus**
   speichern und **Mit diesem Rezept starten** wählen. Der Rechenknoten bleibt zunächst aus. Der Auftrag
   muss unter `$KC_BATCHES/.auftraege/neu/` liegen und die Oberfläche zeigt, dass der Rechenknoten sich
   noch nicht meldet. Dann auf dem Rechenknoten `bash install/knoten_starten.sh rechner` starten.
   In `.auftraege/knoten/` muss eine aktuelle Herzschlagdatei erscheinen. Der wartende Auftrag soll
   selbstständig übernommen und der Fall gebaut und gerechnet werden.
5. Nach dem Lauf muss der Browser die Ergebnisansicht für diesen Fall laden. Im gemeinsamen Jobordner
   `$KC_JOBS/<fall>` müssen `FERTIG`, `palmrun.log` und NetCDF-Ausgaben in `OUTPUT/` vorliegen. Im
   Auftragsspeicher muss die Auftragsdatei unter `.auftraege/fertig/` liegen. Bei einem Abbruch zuerst
   `.auftraege/fehler/` sowie `fall_bauen.log`, `starten.log` und `palmrun.log` im Jobordner prüfen.
6. Anschließend einen bekannten **LES-Fall** mit derselben Vorgehensweise rechnen. Für die Abnahme von
   PALM-meteo zusätzlich prüfen, dass `pmeteo.log` und `INPUT/<fall>_dynamic` entstanden sind und der
   Lauf mit Ergebnis abschließt. Der Oberflächenmodus verwendet den dynamischen Treiber nicht.

Bei eigener Umgebungsdatei `KC_UMGEBUNG` für Installation, Prüfung und Start im jeweiligen Terminal
exportieren. Wer den Betrieb als Benutzerdienste abnimmt, beendet nach dem ersten Durchlauf die
Vordergrundprozesse, wählt im Installer auf den Testknoten `starten` und prüft den Dienststatus mit
`systemctl --user is-active klimacheck-web.service` auf dem Webknoten bzw. mit
`systemctl --user is-active klimacheck-rechenknoten.service` auf dem Rechenknoten. Danach einen neuen
Auftrag über den Browser starten und bis zum sichtbaren Ergebnis verfolgen.

## Einzelrechnerbetrieb

Im Dialog die Rolle `gesamt` wählen oder wie bisher die vollständige Einrichtung direkt aufrufen.

```bash
git clone <repo> ~/dev/klimacheck && cd ~/dev/klimacheck
bash install/installieren.sh --ja          # Systempakete (sudo), PALM, PALM-meteo, venv, Prüfung
# Daten vom alten Rechner: dort  bash install/daten_packen.sh  , hier  tar -xzf … -C ~   (Elternordner von KC_DATEN)
bash install/pruefen.sh --rauchtest        # alles prüfen, dazu ein PALM-Lauf im Oberflächenmodus
web/starten.sh                             # Oberfläche auf http://127.0.0.1:8008
```

Ohne Internetzugang zu gitlab.palm-model.org das PALM-Archiv vom alten Rechner mitnehmen
(`~/dev/_palm_src/palm_model_system-d0c15822….tar.gz`) und
`bash install/installieren.sh --ja --archiv <datei>` aufrufen.

**Betriebssystem:** nur Linux (Debian/Ubuntu, apt). Windows mit WSL2 ist verworfen (Entscheidung 15.11.2026).
Erste Prüfung der Skripte auf einem frischen Rechner: der Arbeitsrechner des Projektleiters nach der
Neuinstallation mit Linux; ENVI-met läuft dort unter Wine weiter.

## Schritte

| Skript | Was | Ergebnis |
| --- | --- | --- |
| `01_systempakete.sh` | Rollenabhängige apt-Pakete prüfen, mit `--ja` installieren (sudo) | Python mit venv, auf Rechen- und Einzelknoten zusätzlich Compiler, MPI, NetCDF, FFTW, CMake und GDAL |
| `02_palm.sh` | PALM-Archiv des festgelegten Commits holen, SHA-256 prüfen, mit dem PALM-Installer bauen und `palmbuild -c gfortran_default` ausführen. `--nur-csd` entpackt den Baumgenerator für den Webknoten. | Quelltext, `palmrun` und lokale PALM-Konfiguration oder `palm_csd` |
| `03_palm_meteo.sh` | PALM-meteo aus dem PALM-Quelltext kopieren, KlimaCheck-Korrekturen anwenden, venv mit dem PALM-meteo-Skript `setup` | `~/dev/_palm_meteo/.venv/bin/pmeteo` |
| `04_klimacheck.sh` | KlimaCheck-venv (`scripts/venv_anlegen.sh`), Datenordner, Umgebungsdatei mit Zugangsschlüssel `KC_ZUGANG` für Browser im LAN (vorhandener bleibt) | `<repo>/.venv`, `~/.config/klimacheck/umgebung.sh` |
| `pruefen.sh` | Werkzeuge und Datenpfade der eingerichteten Rolle prüfen. Bei `gesamt` zusätzlich Datenmanifest, Burntest-Bestand und Tests, optional `--rauchtest` für einen neu gerechneten Lauf `a_ofl`. | Liste ok/FEHLT, Rückgabewert 0 nur ohne Fehlendes |
| `daten_umziehen.sh` | Datenordner an einen neuen Ort verschieben (z. B. `/datadisk/klimacheck_daten`), Umgebungsdatei neu schreiben; bricht ab, wenn ein Batch läuft | `bash install/daten_umziehen.sh <ziel>` |
| `daten_packen.sh` | auf dem alten Rechner: Datenordner packen (Projekte, Gemeinsames, Altablage, git-Verlauf) | `klimacheck_daten_<datum>.tar.gz` |

Die Einrichtung ist wiederholbar. Das UTC-Protokoll `install_<zeit>.log` liegt bei getrenntem Betrieb
in `protokoll/` neben der Umgebungsdatei und bei `gesamt` unter `$KC_DATEN/protokoll/`.

## Pfade

Vorgaben wie auf hal2, alle über Umgebungsvariablen vor dem Aufruf änderbar (`install/lib.sh`):
`KC_DEV` (`~/dev`), `KC_PALM_SRC`, `KC_PALM_BUILD`, `KC_PALM_ARBEIT` (`~/dev/_palm_runs`),
`KC_PMETEO`, `KC_DATEN` (`~/klimacheck_daten`, auf hal2 `/datadisk/klimacheck_daten`; Wurzel des Datenordners, frei wählbar; [Ablage](../docs/ablage.md)), `KC_VENV`, `KC_KERNE` (8, Zahl der
PALM-Prozesse). `04_klimacheck.sh` schreibt sie nach `~/.config/klimacheck/umgebung.sh`
(`KC_UMGEBUNG`); `web/starten.sh` liest diese Datei, damit gelten sie auch für Batchläufe.
Für Burntest und Hand-Starts vorher `source ~/.config/klimacheck/umgebung.sh`.

Auf hal2 selbst genügt `bash install/04_klimacheck.sh`: die Datei hält dann die bestehenden Pfade
fest und setzt `PATH` für `palmrun`.

## Unterschiede zu hal2

- **Compileroptionen:** Auf hal2 stammt `.palm.config.gfortran_default` aus dem `palmtest`-Lauf
  vom 10.11.2026 (u. a. `-ffpe-trap=invalid,zero,overflow -Werror`). `02_palm.sh` nimmt die
  Konfiguration des PALM-Installers und ändert nur die Pfade. Laufzeiten und das Verhalten bei
  Gleitkommafehlern können deshalb abweichen. Wer hal2 genau nachbilden will, kopiert dessen
  Datei und passt die Pfadzeilen an.
- **Kerne:** `KC_KERNE` ist ohne Angabe die Zahl der physischen Leistungskerne (Hybrid-Prozessoren: nur
  P-Kerne, abgerundet auf eine Zweierpotenz, ohne Erkennung 8; `core/klimacheck_core/laufzeit.py`), auf
  hal2 8. Mit weniger Kernen `KC_KERNE` setzen
  und `04_klimacheck.sh` wiederholen; die Gebietszerlegung muss zur Gittergröße passen.
- **palm_csd:** Die Vorgabe in `core/klimacheck_core/palm_baum.py` zeigt auf
  `palm_model_system-master`; die Umgebungsdatei setzt `KC_PALM_CSD` auf den festgelegten Commit.
- **CMake 4:** Der Installer übergibt beim PALM-Bau `CMAKE_POLICY_VERSION_MINIMUM=3.5`, wie für hal2
  im [Softwarestand](../STATE.md#software) dokumentiert.

## Herkunft und Lizenz

- **PALM 25.10.1**, Commit `d0c15822d0c60a665445286b3036ac04eef7a3d6`, GPL-3.0
  ([Quellstand](../docs/literatur/literatur.md#palm_source25101)). Das Archiv lädt `02_palm.sh` über
  die Archivfunktion des GitLab-Servers; die Adresse folgt dem Muster von GitLab und ist nicht
  einzeln geprüft. Sie ist abgesichert durch die SHA-256-Prüfsumme des auf hal2 verwendeten
  Archivs. Stimmt die Summe nicht, bricht das Skript ab.
- **PALM-meteo** liegt im PALM-Quelltext (`packages/dynamic_driver/palm_meteo`), GPL-3.0-or-later.
  `patches/palm_meteo_25.10.1_klimacheck.patch` enthält die zwei lokalen Korrekturen
  ([sparsamer-aufbau-100m.md](../docs/palm/sparsamer-aufbau-100m.md), 8.3 und 8.7). Der Patch steht
  selbst unter GPL-3.0-or-later und enthält wenige Kontextzeilen von PALM-meteo; sonst liegt kein
  PALM-Code im Repository.
