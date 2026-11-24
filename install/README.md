# KlimaCheck auf einem anderen Rechner einrichten

Stand 14.11.2026, Version 0.9.18. **Noch auf keinem frischen Rechner ausgeführt.** Die Skripte bilden die
Einrichtung von hal2 nach (PALM 25.10.1, PALM-meteo mit zwei Korrekturen, KlimaCheck-venv);
`pruefen.sh` lief auf hal2-Ordnern. Bitte beim ersten Einsatz das Protokoll aufheben.

Für den getrennten Betrieb sind die Anforderungen je Rechner und die
Auswirkungen auf die bestehenden Skripte dokumentiert.
[Installationsprüfung](../docs/verteilter-betrieb.md#befund-zu-den-installationsroutinen)

## Kurz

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
| `01_systempakete.sh` | apt-Pakete prüfen; mit `--ja` installieren (sudo) | gfortran, OpenMPI, NetCDF-C/-Fortran, FFTW, cmake, Python mit venv, GDAL |
| `02_palm.sh` | PALM-Archiv des festgelegten Commits holen, SHA-256 prüfen, mit dem PALM-Installer bauen, Arbeitsordner anlegen, dort `palmbuild -c gfortran_default` | `~/dev/_palm_src/…`, `~/dev/_palm_build/bin/palmrun`, `~/dev/_palm_runs/.palm.config.gfortran_default` |
| `03_palm_meteo.sh` | PALM-meteo aus dem PALM-Quelltext kopieren, KlimaCheck-Korrekturen anwenden, venv mit dem PALM-meteo-Skript `setup` | `~/dev/_palm_meteo/.venv/bin/pmeteo` |
| `04_klimacheck.sh` | KlimaCheck-venv (`scripts/venv_anlegen.sh`), Datenordner, Umgebungsdatei mit Zugangsschlüssel `KC_ZUGANG` für Browser im LAN (vorhandener bleibt) | `<repo>/.venv`, `~/.config/klimacheck/umgebung.sh` |
| `pruefen.sh` | Werkzeuge, Kerne, PALM, PALM-meteo, venv, Datenordner (Projekte, Prüfsummen), Tests; mit `--rauchtest` Burntest-Lauf `a_ofl` (neu gerechnet) | Liste ok/FEHLT, Rückgabewert 0 nur ohne Fehlendes |
| `daten_umziehen.sh` | Datenordner an einen neuen Ort verschieben (z. B. `/datadisk/klimacheck_daten`), Umgebungsdatei neu schreiben; bricht ab, wenn ein Batch läuft | `bash install/daten_umziehen.sh <ziel>` |
| `daten_packen.sh` | auf dem alten Rechner: Datenordner packen (Projekte, Gemeinsames, Altablage, git-Verlauf) | `klimacheck_daten_<datum>.tar.gz` |

Jedes Skript lässt Vorhandenes unverändert und kann wiederholt werden. Jeder Befehl steht mit
Zeitstempel (UTC) im Protokoll `$KC_DATEN/protokoll/install_<zeit>.log`.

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
