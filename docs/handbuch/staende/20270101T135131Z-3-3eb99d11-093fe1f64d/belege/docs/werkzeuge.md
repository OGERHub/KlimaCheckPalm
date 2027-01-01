# Werkzeuge – Übersicht mit Standardaufrufen

Zentrale Liste der Werkzeuge im öffentlichen Repository mit Aufrufen und
Dokumentation. [Der Werkzeuglisten-Test](../web/tests/test_werkzeuge.py)
prüft den erfassten Skriptbestand und die genannten Pfade.

**Vorher:** Pfade und `PATH` (für `palmrun`) setzen, sonst gelten die Vorgaben unter `~/dev`:

```bash
source ~/.config/klimacheck/umgebung.sh      # geschrieben von install/04_klimacheck.sh
cd ~/dev/klimacheck                           # alle Aufrufe unten relativ zum Repository; Daten unter $KC_DATEN
PY=.venv/bin/python                           # KlimaCheck-venv (scripts/venv_anlegen.sh)
```

## 1. Einrichtung

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `install/installieren.sh` | Webknoten, Rechenknoten oder Einzelrechner einrichten. Für getrennte Knoten sind systemd-Benutzerdienste möglich. | `bash install/installieren.sh` (optional `--rolle web`, `--rolle rechner` oder `--rolle gesamt`, `--archiv <palm.tar.gz>`) | [Installation](../install/README.md) · [Abnahme](../install/README.md#abnahme-auf-zwei-rechnern) |
| `install/assistent.py` | Öffentliche Konfiguration, Vorschau, Bestandsprüfung, Schrittsteuerung, privates Journal und Wiederaufnahme; führt keine Rechteerhöhung aus | `python3 install/assistent.py --plan` (mit `--umgebung DATEI`, `--text` oder `--sprache en`) | [Installationsanalyse](installationsanalyse.md) |
| `install/assistent_ui.py` | Textgrafische Terminaloberfläche und nummerierte Zeilenansicht des Installationsassistenten (Modul) | über `bash install/installieren.sh --assistent` | [Installation](../install/README.md#textgrafischer-installationsassistent) |
| `install/netzablage.py` | Geführter Ablageplan, manuelle NFS-Server-/Clientanleitung, Einbindungsprüfung und Gegenprobe zwischen den Knoten (Modul) | über `bash install/installieren.sh --assistent` → Gemeinsame Ablage | [Netzeinrichtung](installations-netz.md) |
| `install/ssh_vertrauen.py` | Optionale SSH-Vertrauensstellung: SHA-256-Prüfung öffentlicher Hostschlüssel, eigene Clientprofile und ausdrücklich gestarteter Anmeldetest (Modul) | über `bash install/installieren.sh --assistent` → SSH-Vertrauensstellung | [Netzeinrichtung](installations-netz.md#optionale-gegenseitige-ssh-vertrauensstellung) |
| `install/ablauf.py` | Gemeinsamer Schrittplan für klassischen Installer und Terminalassistenten; strukturierte Argumentübergabe an Bash (Modul) | über `bash install/installieren.sh` | [Installationsanalyse](installationsanalyse.md#rollen-und-gemeinsamer-ablauf) |
| `install/01_systempakete.sh` | apt-Pakete passend zur Rolle prüfen und optional installieren | `bash install/01_systempakete.sh` (`--ja` installiert fehlende Pakete) | ebd. |
| `install/02_palm.sh` | PALM 25.10.1 holen (Prüfsumme), bauen und den Arbeitsordner einrichten. Auf dem Webknoten nur `palm_csd` entpacken. | `bash install/02_palm.sh` (nur Baumgenerator mit `--nur-csd`) | ebd. |
| `install/02b_palm_parallel.sh` | KlimaCheck 0.2: paralleles NetCDF für PALM. Baut netcdf-fortran 4.5.4 gegen das parallele NetCDF-C der Distribution (`libnetcdf-mpi-dev`), prüft paralleles Schreiben mit zwei Prozessen, leitet `.palm.config.gfortran_parallel` aus der seriellen Konfiguration ab und übersetzt PALM damit; der serielle Build `gfortran_default` (0.1) bleibt. Teil von `install/installieren.sh`. Nötig für die PALM-Flächenausgabe ([ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md)) | `sudo apt install libnetcdf-mpi-dev libhdf5-mpi-dev`, dann `bash install/02b_palm_parallel.sh` | [Installation](../install/README.md) |
| `install/umgebung_ableiten.sh` | Zweite KlimaCheck-Instanz auf demselben Rechner (Entwicklung neben dem Betrieb): leitet aus der Umgebungsdatei eine eigene ab, mit eigener Warteschlange und eigenem Abarbeiter (`KC_BATCHES` unter `$KC_DATEN/<instanz>/`) und der PALM-Konfiguration dieses Repositorys in `KC_PALMRUN_OPTIONEN`; alles andere bleibt gemeinsam, Werte werden nicht ausgegeben; liest nur die Quelldatei, nie `KC_*` der aufrufenden Shell | `bash install/umgebung_ableiten.sh`, dann `KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh KC_PORT=18008 bash web/starten.sh` | [Installation](../install/README.md) |
| `install/03_palm_meteo.sh` | PALM-meteo mit KlimaCheck-Patch und venv | `bash install/03_palm_meteo.sh` | ebd. |
| `install/beispiel.py` | Synthetisches Testprojekt oder Kopie des KlimaCheck-Schulhofs anlegen | `python3 install/beispiel.py --help` | [Erstinstallation](../install/README.md#erstinstallation-auf-einem-einzelrechner) |
| `install/rauchtest.sh` | PALM-Fall und Bericht zum Beispielprojekt erzeugen | `bash install/pruefen.sh --rauchtest` | [Erstinstallation](../install/README.md#erstinstallation-auf-einem-einzelrechner) |
| `install/04_klimacheck.sh` | KlimaCheck-venv und Umgebungsdatei (auch bei vorhandenem PALM sinnvoll) | `bash install/04_klimacheck.sh` (`KC_KERNE=4` für weniger Kerne) | ebd. |
| `install/pruefen.sh` | Installation der eingerichteten Rolle prüfen. Mit `--installation` nur Komponenten und Grundordner prüfen; ohne Zusatz bei `gesamt` auch Datenmanifest und Tests. | `bash install/pruefen.sh` (bei `gesamt` mit `--rauchtest` zusätzlich Beispielprojekt neu rechnen und Bericht erzeugen) | ebd. |
| `install/knoten_starten.sh` | Eingerichteten Web- oder Rechenknoten starten. Lädt die lokale Umgebungsdatei und prüft die gemeinsame Ablage. | `bash install/knoten_starten.sh web` oder `bash install/knoten_starten.sh rechner` (optional `--einmal` am Rechenknoten) | ebd. |
| `install/konfiguration.py` | Gemeinsame Pfade prüfen und lokale Umgebungs-, PALM- und Dienstdateien einrichten; legt bei der Ersteinrichtung eine leere Zugangsdatei im Zugangsmodell 3 an, wenn keine vorhanden ist | – (aus den Installationsskripten) | ebd. |
| `install/daten_packen.sh` | Datenordner (Projekte, Gemeinsames, Altablage, git-Verlauf) für einen anderen Rechner packen | `bash install/daten_packen.sh` | ebd. |
| `install/daten_umziehen.sh` | Datenordner `KC_DATEN` an einen neuen Ort verschieben und die Umgebungsdatei neu schreiben; bricht ab, wenn ein Batch läuft | `bash install/daten_umziehen.sh /datadisk/klimacheck_daten` | ebd., [Ablage](ablage.md) |
| `install/lib.sh` | gemeinsame Vorgaben der Installationsskripte (nicht direkt aufrufen) | – | ebd. |
| `scripts/venv_anlegen.sh` | nur die KlimaCheck-venv anlegen bzw. ergänzen; bei unveränderten Anforderungslisten übersprungen | `bash scripts/venv_anlegen.sh --test` | [Softwarestand](../STATE.md#software) |

## 2. Standortdaten

Ein Einstieg für alle Standorte; der Standortordner enthält nur Daten und Konfiguration, `land` in
seiner `standort.json` wählt den Landesadapter ([site/README.md](../site/README.md)). Für Projekte ist
der Standortordner `<KC_DATEN>/projekte/<projekt>/eingaben`; dann gehen `laden`, `hof`, `modellkarte`
und `basis` über `site/projekt.sh` ([Ablage](ablage.md)).

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `scripts/steinmuehle_ist_flaechen.py` | Die fünf markierten Ist-Flächen in palm_steinmuehle_ist berichtigen: 1/2 Sandoberfläche mit erhaltenem Lehm-Unterboden, 3/4/5 Gebäudeteile mit den Anschlusswerten. Ohne Schalter nur lesender Plan; Ausführung sichert ersetzte Dateien unter KC_DATEN/.sicherung/, ergänzt Herkunft und Projektmanifest. Gebaute Fälle bleiben unverändert. | `$PY -B scripts/steinmuehle_ist_flaechen.py --daten <KC_DATEN>`; Übernahme zusätzlich `--ausfuehren` | [Entscheidung](../DECISIONS.md#ist-flächen-der-palm-steinmühle-berichtigen-30122026) · [Test](../core/tests/test_steinmuehle_ist_flaechen.py) |
| `site/standort.sh` | Daten laden, Hof eintragen, Materialkarte, Standortpaket exportieren | `site/standort.sh site/helios-autoimport info`, `… laden`, `… laden --mitte X Y --fenster 600`, `… hof`, `… export` (Projekte: `site/projekt.sh <projekt> laden`) | [site/README.md](../site/README.md) |
| `site/gemeinsam/scripts/land_nrw.py` | Landesadapter NRW: LoD2-Kacheln, ALKIS, OSM, optional Baumkataster | über `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--ohne-baeume`, `--force-lod2`) | ebd. |
| `site/gemeinsam/scripts/land_he.py` | Landesadapter Hessen: INSPIRE-WFS-Gebäude, ALKIS, OSM | über `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--force-lod2`) | Steinmühle (`site/steinmuehle-autoimport/README.md`, nur im privaten Repository) |
| `site/gemeinsam/scripts/laender.py` | Quellenrezepte der Länder (`site/gemeinsam/laender/*.json`) lesen; Adapter holen Adressen, Featuretyp und Kachelmuster von hier (Modul) | – | [site/README.md](../site/README.md) |
| `site/gemeinsam/scripts/laender_pruefen.py` | Quellenrezepte live prüfen: Capabilities (Titel, Featuretyp, Ebenen, Lizenzmerkmal), Download-Verzeichnisse (`index.json`, Kachelmuster); Exitcode 1 bei Abweichung. Läuft auf dem eigenen Rechner | `$PY site/gemeinsam/scripts/laender_pruefen.py [he nrw] [--json bericht.json]` | ebd. |
| `site/gemeinsam/scripts/quellen.py` | gemeinsame Abrufe: HTTP, OSM, ALKIS-WFS, Status (Modul) | – | [site/README.md](../site/README.md) |
| `site/gemeinsam/scripts/wfs_abruf.py` | WFS-2.0-Trefferzählung, Seitenprüfung und Erkennung unvollständiger Antworten (Modul) | – | [OpenData-Abruf](opendata-abruf.md) |
| `site/gemeinsam/scripts/abruf_fortschritt.py` | Bytefortschritt bei HTTP-Antwortblöcken für den OpenData-Import (Modul) | – | [OpenData-Abruf](opendata-abruf.md) |
| `site/gemeinsam/scripts/texte.py` | Ausgaben der Standortskripte über das Sprachmodul in der Sprache des Laufs (`KC_SPRACHE`) (Modul) | – | [Sprachmodul-Plan](i18n/sprachmodul-plan.md) |
| `site/gemeinsam/scripts/dgm1.py` | DGM1 per WCS in Hessen und über Kacheln in NRW abrufen, ausrichten und prüfen (Modul) | – | [OpenData-Abruf](opendata-abruf.md) |
| `site/gemeinsam/scripts/koeln_baumkataster.py` | Amtlichen Kölner WFS abrufen und Baumpunkte mit Herkunft in die Kartierung übernehmen (Modul) | – | [OpenData-Abruf](opendata-abruf.md) |
| `web/klimacheck_web/opendata.py` | OpenData-Abruf und Paketbau im Web steuern, Herkunft und Quellobjekte für die Karte bereitstellen (Modul) | – | [OpenData-Abruf](opendata-abruf.md) |
| `web/klimacheck_web/vektorvorlagen.py` | GeoPackage-Vorlagen prüfen und archivieren sowie ihre Vektorebenen auf den Auswertekern zuschneiden (Modul) | – | [GeoPackage im Kartenfenster](opendata-abruf.md#geopackage-im-kartenfenster) |
| `web/klimacheck_web/anmeldestatistik.py` | Anmeldeversuche je Minute zählen und als Sammeleintrag ohne Adresse und Login ins Aktionsprotokoll schreiben (Modul) | – | [Netzbetrieb](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `web/klimacheck_web/zugriffsprotokoll.py` | Zugriffsprotokoll des Webservers in eigene Datei umleiten, täglich wechseln und nach 14 Tagen löschen (Modul) | – | [Netzbetrieb](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `web/klimacheck_web/loeschlauf.py` | Speicherfristen beim Start und täglich durchsetzen: Aktionsprotokoll, Besuchsverlauf, Zugriffsprotokoll, Sicherungen; Eintrag nur mit Anzahlen (Modul); `zaehlen` zählt vorab, ohne zu ändern | `PYTHONPATH=web python3 -B -m klimacheck_web.loeschlauf zaehlen DATEI` | [Netzbetrieb](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `web/klimacheck_web/sicherungen.py` | Sicherungen mit personenbezogenen Daten in `sicherungen/` neben der Datei anlegen (`<UTC>-<anlass>/` mit SHA256SUMS), nach 30 Tagen löschen (Löschlauf), alte Kopien einsammeln (Modul, nur Standardbibliothek) | – | [Netzbetrieb](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `site/gemeinsam/scripts/standort_mitte.py` | Mitte und Fenster in `standort.json` schreiben (Modul der Adapter) | – | ebd. |
| `site/gemeinsam/scripts/hof_eintragen.py` | Hofgrenze (GeoJSON) in die Ebene `campus_edit` | `site/standort.sh <ordner> hof` | ebd. |
| `site/gemeinsam/scripts/standortpaket_exportieren.py` | Kartierung → Standortpaket für Web und PALM | `site/standort.sh <ordner> export` (= `--ziel $KC_PAKETE/<name> --kern-ebene campus_edit --rand 100`) | ebd., [spec/standortpaket.md](../spec/standortpaket.md) |
| `site/gemeinsam/scripts/modellkarte_aktualisieren.py` | effektive Bodenmaterialkarte aus den QGIS-Ebenen | `site/standort.sh <ordner> modellkarte` (läuft auch beim Laden und Export) | ebd. |
| `site/gemeinsam/scripts/qualitaetskontrolle.py` | älterer Einstieg: Modellkarte, Standard- und Prüfflächen, Bericht | `KC_SITE_ROOT=<ordner> $PY site/gemeinsam/scripts/qualitaetskontrolle.py` | ebd. |
| `site/gemeinsam/scripts/gpkg_anlegen.py` | leeres Kartierungs-GeoPackage (macht das Laden selbst) | `KC_SITE_ROOT=<ordner> $PY site/gemeinsam/scripts/gpkg_anlegen.py` | ebd. |
| `site/gemeinsam/scripts/import_referenzen.py` | Referenzebenen ins GeoPackage, Importgebiet (Modul) | – | ebd. |
| `site/gemeinsam/scripts/standort_konfig.py` | `standort.json` des Standortordners (`KC_SITE_ROOT`) lesen (Modul) | – | ebd. |
| `site/gemeinsam/scripts/hessen_wfs.py` | Hessen-INSPIRE-WFS abrufen und lesen (Modul; aus dem Pilotimport) | – | ebd. |
| `site/gemeinsam/scripts/nrw_lod2/nrw_tile_download.py`, `citygml_batch.py`, `citygml_import.py` | NRW-LoD2-Kacheln laden und lesen (Module des NRW-Adapters) | – | ebd. |
| `site/gemeinsam/scripts/standort_bauen.py` | Standortpaket aus dem Standortrezept eines Projekts (`<KC_DATEN>/projekte/<projekt>/basis/standort.json`, [Ablage](ablage.md)) bauen, nur Quelle `download` (Export aus `eingaben/`; andere Quellen brechen ab, ENVI-met-Ausbau 22.12.2026): Eingaben prüfen, Prüfsummen, altes Paket nach `.sicherung/`, Tausch erst nach vollständigem Schreiben; `--trocken` zeigt Änderungen | `$PY site/gemeinsam/scripts/standort_bauen.py <KC_DATEN>/projekte/opendata_steinmuehle/basis/standort.json [--trocken]` (meist über `site/projekt.sh <projekt> basis`) | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/demo_szenarien.py` | Szenarien des Demonstrationsfalls (Studie C, Softwareartikel) in `opendata_steinmuehle` anlegen und in `projekt.json` eintragen: synthetische Maßnahmen, je Art eine Variante (`dc_entsiegelung` … `dc_aufstockung`) und die Gesamtvariante `dc_alle`; in `varianten` stehen nur die gerechneten (`dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle`), die übrigen dienen dem Eingabetest; Maßnahmen werden mit `szenario.pruefe_massnahme` geprüft, vorhandene Szenarien bleiben | `$PY site/gemeinsam/scripts/demo_szenarien.py [--projekt opendata_steinmuehle] [--ersetzen] [--trocken]` | Publikationsstrategie (internes Archiv), [Studien](studien.md) |
| `site/gemeinsam/scripts/meteo_richtungen.py` | Meteo-Profile einer Idealstudie je Anströmrichtung anlegen (heißer Tag mit eigenem Tmax, Wind, Richtungsschritt) und optional als Klimabedingungen in `projekt.json` eintragen | `$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt <projekt> [--trocken]` | [Studien](studien.md) |
| `site/gemeinsam/scripts/antrieb_bauen.py` | Antrieb aus einem Antriebsrezept (`<KC_DATEN>/projekte/<projekt>/klima/<rezept>.json`, je Station und Zeitraum, mit `standort`, `station_lage`, `messhoehen_m`): Stationsexport + DWD-Strahlung und -Druck → Protokoll und KlimaCheck-JSON, Modellzeit fest MEZ (UTC+1); Prüfsummen, `HERKUNFT.md` mit Abstand der DWD-Station zur Stationslage, altes Ergebnis nach `.sicherung/`; `--trocken` baut in einen Temporärordner | `$PY site/gemeinsam/scripts/antrieb_bauen.py <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json [--holen] [--trocken]` | [Antriebswege](palm/antrieb-wege.md#43-eigene-messung) |
| `site/projekt.sh` | Einstieg für Projekte: lädt die Umgebungsdatei (`KC_DATEN`, venv) und ruft `projekt.py`; ohne Angabe Liste der Projekte. Offene Daten (Quelle download): `laden`, `hof`, `modellkarte` über `site/standort.sh` mit `eingaben/` als Standortordner | `site/projekt.sh opendata_steinmuehle laden`, `site/projekt.sh opendata_steinmuehle basis`, `site/projekt.sh liebig faelle --trocken` | [Ablage](ablage.md) |
| `site/projekt_neu.sh` | Projekt unbeaufsichtigt neu rechnen: wartet, bis kein PALM-Lauf und kein Batch läuft, baut das Basismodell neu, schreibt das Manifest, löscht den alten Batch, legt die Fälle neu an und startet sie; Protokoll `$KC_PALM_ARBEIT/projekt_neu_<projekt>.log` | `nohup site/projekt_neu.sh steinmuehle --klima messung_20260627 > /dev/null 2>&1 &` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/projekt.py` | Projektläufer: Basis (model_base), Varianten (model_adapted), Klimabedingungen und Rechenprofile (`site/gemeinsam/rechenprofile.json`) eines Projekts; `status` zeigt Fälle und Vergleiche, `faelle` legt den Batch an | `$PY site/gemeinsam/scripts/projekt.py liebig status`, `$PY site/gemeinsam/scripts/projekt.py liebig faelle [--trocken]` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/daten_manifest.py` | Datenordner versionieren: `.gitignore` schreiben, Prüfsummen der großen Dateien je Projekt, `gemeinsam/` und Altpaket in `MANIFEST.sha256` schreiben und prüfen | `$PY site/gemeinsam/scripts/daten_manifest.py gitignore`, `$PY site/gemeinsam/scripts/daten_manifest.py schreiben`, `$PY site/gemeinsam/scripts/daten_manifest.py pruefen` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/daten.py` | Wurzel des Datenordners (`KC_DATEN`), Projekt- und Gemeinsam-Pfade, Prüfsummen-Schlüssel `daten:` (Modul) | – | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/try_holen.py` | DWD-Testreferenzjahre (TRY 2017) für einen Ort mit dem eigenen Konto aus dem Klimaberatungsmodul holen: fragt Benutzername, Passwort (nicht gespeichert) und die beiden Zustimmungen ab, wählt die 1-km-Zelle, lädt die ZIP und legt sie unter `gemeinsam/klima/try/<kachel>/` mit `HERKUNFT.md` ab; `--zip` legt eine im Browser geladene ZIP ab | `$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> [--trocken]`; `… --zip <datei.zip> [--lage …]` | [Antrieb: Wege, Bedarf, Adapter](palm/antrieb-wege.md), Abschnitt 7 |
| `site/gemeinsam/scripts/hostrada_holen.py` | HOSTRADA-Monatsdateien (DWD OpenData, stündliche 1-km-Raster) für einen Monatsbereich und Parameter unverändert nach `<KC_DATEN>/gemeinsam/klima/hostrada/<parameterverzeichnis>/` spiegeln: `wget -c` mit Wiederholungen, Download-Protokoll und `SHA256SUMS` im Ordner `hostrada/`; vorhandene Dateien mit Prüfsumme werden übersprungen; fehlt ein Monat auf dem Server, Abbruch | `$PY site/gemeinsam/scripts/hostrada_holen.py --von JJJJ-MM --bis JJJJ-MM [--parameter tas rsds …] [--trocken]` | [Antrieb: Wege, Bedarf, Adapter](palm/antrieb-wege.md), Abschnitt 8 |
| `site/gemeinsam/scripts/reihe_bauen.py` | Messreihe (Antrieb für PALM, Format wie `antrieb_bauen.py`) aus einem DWD-Testreferenzjahr (`try`, Zeitbezug laut TRY-Handbuch), aus einer von Hand gebauten Stunden-CSV (`csv`; Ecowitt, Weather Underground, Logger; verlangt `HERKUNFT.md` neben der CSV) oder aus dem lokalen HOSTRADA-Spiegel für eine 1-km-Zelle (`hostrada`; Strahlung abgeleitet, Umrechnungen in `HERKUNFT.md`); `zuordnen` trägt Standort, Stationslage und Messhöhen einer eigenen Messreihe nach (Pflicht vor der Verwendung im Fall); Ergebnis `<projekt>/klima/<name>/` erscheint in der Oberfläche unter Messreihen; `--ganz` baut die Gesamtreihe (ganzes Jahr), aus der jeder Fall seinen Tag schneidet (Kalender in der Oberfläche); `periode` legt Periodenmerker einer Gesamtreihe an oder löscht sie (`<name>_perioden.json`, Protokoll bleibt unverändert); Rechenregeln für TRY und CSV in `klimacheck_core.reihen_import`, dieselben wie beim Upload in der Oberfläche; CSV-Strahlung global und diffus ab −4 W/m², gerechnet wird mit begrenzten Werten (Messwert bleibt), Abweichungen stehen in `HERKUNFT.md` und in der Ausgabe; CSV mit Komma oder Semikolon (deutsches Excel, Dezimalkomma, `TT.MM.JJJJ HH:MM`, Windows-1252), Spaltennamen ohne Groß-/Kleinschreibung, unbekannte Spalten nur mit `--nicht-verwenden <spalte,…>`, Zeitbezug `--zeitbezug mittel_um\|mittel_davor\|mittel_danach` (Vorgabe `mittel_um`, in `HERKUNFT.md` vermerkt), Druck-Lücken linear gefüllt, ohne `p_hpa` 1000 hPa; feste Richtung (`--richtung`) nur, wenn die CSV Wind, aber keine Richtung hat | `$PY site/gemeinsam/scripts/reihe_bauen.py try <TRY….dat> --von MM-TT --bis MM-TT --ziel <KC_DATEN>/projekte/<p>/klima/<name> [--jahr …] [--richtung …] [--trocken]`; `… try <TRY….dat> --ganz --ziel <KC_DATEN>/gemeinsam/klima/try/<zelle>/reihen/<name>`; `… csv <reihe.csv> --ziel … [--zeitbezug mittel_um] [--nicht-verwenden <spalte,…>] [--richtung <grad>] [--standort <p> --lage-wgs84 <breite> <länge>] [--messhoehe wind=8]`; `… hostrada (--zelle <rw> <hw> \| --paket <paket>) --von JJJJ-MM-TT --bis JJJJ-MM-TT [--wind-hoehe <m>] [--direktanteil n] --ziel …` (Wind 10 m laut Datensatzbeschreibung, Direktanteil N × Sonnenhöhe als Vorgabe); `… zuordnen <…_protokoll.json> --standort <p> --lage <rw> <hw> --epsg <code> --angaben "<woher>"`; `… periode <…_protokoll.json> --name <name> --von JJJJ-MM-TT --bis JJJJ-MM-TT [--bemerkung …]` oder `--entfernen <name>` | [Antrieb: Wege, Bedarf, Adapter](palm/antrieb-wege.md), Abschnitte 4.2, 4.10, 7 und 8 |
| `site/gemeinsam/scripts/station_antrieb.py` | Baustein von `antrieb_bauen.py`: Stationsexport (Stundenmittel) als Antrieb, optional `--strahlung`/`--druck` aus DWD-ZIPs; `--standort` mit Stationslage und `--messhoehe` ordnen die Reihe zu (Pflicht vor der Verwendung im Fall); Modellzeit fest MEZ (UTC+1); `--station-utc` (Stationszeit gegen UTC) Pflicht ohne Vorgabe, `--richtung` Pflicht ohne Vorgabe, weil die Station keine Richtung misst, außer bei durchgehender Windstille (Grundsatz W2; Herkunft „--richtung“ wie bei CSV; fehlt eine Angabe, Abbruch mit Meldung de und en; creu 24.12.2026); schreibt nur Protokoll und `_antrieb.json`; alle Annahmen im Protokoll | über `antrieb_bauen.py` (Rezeptfelder `station_utc` und `richtung`); einzeln `$PY site/gemeinsam/scripts/station_antrieb.py <stationsordner> --name <name> --tage <tag …> --ziel <ordner> --station-utc <h> [--richtung <grad>] [--strahlung <zip>] [--druck <zip>]` | [Antriebswege](palm/antrieb-wege.md#43-eigene-messung) |
| `site/gemeinsam/scripts/dwd_cdc.py` | DWD-CDC-10-min-ZIP lesen und prüfen (Stations-ID, −999), Stundenwerte (Summe → W/m², Augenblickswert), Herkunft; Kommandozeile zeigt Kennzahlen und schreibt Auszüge | `$PY site/gemeinsam/scripts/dwd_cdc.py <KC_DATEN>/gemeinsam/dwd/01639/10minutenwerte_SOLAR_01639_akt.zip --von 2026-06-26 --bis 2026-06-28 [--csv auszug.csv]` | [Antriebswege 4.3](palm/antrieb-wege.md#43-eigene-messung) |
| `site/gemeinsam/scripts/dwd_holen.py` | DWD-10-min-Daten abrufen: nächste Station zur `station_lage` des Rezepts (ohne sie Abbruch) mit dem Zeitraum in allen Produkten aus den Stationslisten wählen, ZIPs (recent/, sonst historical/), Stationslisten und Beschreibungs-PDFs laden; `herkunft.json` und `HERKUNFT.md` mit URL, Last-Modified, sha256, Lizenz. Läuft auf deinem Rechner (meine Umgebung erreicht opendata.dwd.de nicht) | `$PY site/gemeinsam/scripts/dwd_holen.py --rezept <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json` oder `$PY site/gemeinsam/scripts/antrieb_bauen.py <rezept> --holen` | [Antriebswege](palm/antrieb-wege.md#43-eigene-messung) |
| `validation/palm/legacy_standort.py` | Legacy-Hof v0.8 als Standortpaket | `$PY validation/palm/legacy_standort.py --ziel $KC_DATEN/pakete/legacy_hof` | [Softwarestand](../STATE.md#software) |
| `validation/palm/schulhof_synthetisch.py` | synthetischer Schulhof als statischer Treiber | `$PY validation/palm/schulhof_synthetisch.py hof_static.nc --lx 100 --ly 100 --dx 1` | ebd. |

## 3. Simulation

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `web/starten.sh` | Web-Oberfläche (Szenarien, Simulation, Batch, Ergebnisse); in der Stufe Forschung führt „Werkzeuge“ zu dieser Liste mit kopierbaren Aufrufen und den Standort-Rezepten; Impressum in der Fußzeile | `web/starten.sh`, dann `http://127.0.0.1:8008`; `web/starten.sh --name "…" --web "…" --kontakt "…"` schreibt das Impressum nach `~/.config/klimacheck/impressum.json` (`--impressum DATEI` für eine andere) | [Kurzanleitung](web/de/kurzanleitung.md), [Anleitung](web/de/anleitung.md), [Netzbetrieb](web/de/netzbetrieb.md) |
| `scripts/netz_watchdog.py` | Lokalen Webserver, Tunnel, Internet und öffentlichen Zugriff getrennt messen; Last/RAM/PSI mitprotokollieren. Standard nur Beobachtung, explizit begrenzte Dienstneustarts; keine PALM-Signale | `python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/klimacheck-watchdog.json`; Rolle `web` für lokale Prüfung; `--anwenden` erst nach Diensteinrichtung | [Watchdog](web/de/netzbetrieb.md#dienste-und-erreichbarkeits-watchdog) |
| `scripts/dienste.sh` | Gemeinsame Bedienung von Website, Cloudflare und Watchdogs; Stoppreihenfolge verhindert automatisches Wiederhochfahren, PALM bleibt erhalten. Erkennt auch bisherigen eigenen Web-Hintergrundprozess | `bash scripts/dienste.sh start`, `stop`, `neustart`, `status`; einmalige Dienstinstallation/-übernahme: `bash scripts/dienste.sh einrichten` | [Gemeinsame Befehle](web/de/netzbetrieb.md#gemeinsame-dienstbefehle) |
| `scripts/laptop_schlafen.sh` | Den lokalen Rechenlaptop für den Transport in den Energiesparmodus schicken | `bash scripts/laptop_schlafen.sh` im Terminal direkt am Laptop | [Transport](#simulationen-beim-transport-pausieren) |
| `scripts/betriebsstand_pruefen.py` | Startsperre des Betriebs: Exit 1 mit Meldung, wenn eine verfolgte Datei des Betriebs-Worktrees vom Commit abweicht oder der Stand nicht prüfbar ist; ungetrackte Dateien zählen nicht; schreibt nichts in `.git`. Läuft als `ExecStartPre` in `klimacheck-web.service`, damit auch vor Watchdog-Neustarts | `python3 -B scripts/betriebsstand_pruefen.py ~/dev/klimacheck-main` | [Startsperre](web/de/netzbetrieb.md#dienste-im-einzelnen) |
| `install/watchdog_einrichten.py` | Konkretes systemd-Dienstpaket vorbereiten oder nach Pfadfreigabe root-eigene Watchdogkopie und System-/Nutzerdienste installieren; startet selbst keine Dienste | `python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --vorbereiten /tmp/kc-watchdog-paket`; Installation: `sudo python3 -B install/watchdog_einrichten.py --nutzer kcbetrieb --installieren` | [Watchdogeinrichtung](web/de/netzbetrieb.md#einrichtung-nach-freigabe) |
| `web/klimacheck_web/batch.py` | Batch ohne Oberfläche anlegen (= Fälle einreihen), ältere Batches einreihen, Status, löschen | `$PY -m klimacheck_web.batch anlegen batch.json` (in `web/`; dann `status <name>`, `liste`, `starten <name>` nur für ältere, nie gestartete Batches, `loeschen <name>`: Batchordner, Einträge der Warteschlange und nie gebaute Fallordner) | [Laufverwaltung](laufverwaltung.md), [Anleitung](web/de/anleitung.md), Abschnitt Batch |
| `web/klimacheck_web/warteschlange.py` | Warteschlange der Simulationsläufe: ansehen, Protokoll lesen, einreihen, herausnehmen, abbrechen, vorziehen, pausieren, LES sichern und ab Sicherung weiterrechnen, ohne Webserver abarbeiten | `$PY -m klimacheck_web.warteschlange liste` (in `web/`; `protokoll [<fall>] [-n 50]`, `einreihen\|entfernen\|abbrechen\|vorn <fall>`, `anhalten\|fortsetzen\|sichern\|weiterrechnen <fall>`, `abarbeiten`; jeweils `--sprache de\|en`) | [Laufverwaltung](laufverwaltung.md) |
| `web/klimacheck_web/programmstand.py` | Programmstand von Webserver und Warteschlange gegen die Dateien im Checkout (Prüfsumme der Quellen, `git describe`); der Abarbeiter schreibt `warteschlange/abarbeiter.json`, Admins sehen in der Laufverwaltung, was neu zu starten ist (Modul, creu 29.12.2026) | `GET /api/admin/programmstand` | [Laufverwaltung](laufverwaltung.md#programmstand-von-webserver-und-warteschlange) |
| `web/klimacheck_web/palmteile.py` | LES in Teilen mit Sicherungspunkten rechnen (startet die Warteschlange selbst; von Hand nur zur Fehlersuche) | `$PY -m klimacheck_web.palmteile <fall> --job <job> --palm-arbeit <ordner> --palmrun <palmrun> --optionen "<palmrun-Optionen>" [--fortsetzen] [--sicherung-verwerfen] [--minuten 60]` | [Laufverwaltung](laufverwaltung.md#sicherungspunkte-les-in-teilen) |
| `validation/palm/les_tag/fall_bauen.py` | einen PALM-Fall bauen (statischer und dynamischer Treiber, Namelist). Der UTC-Versatz folgt aus der Zeitzone des Pakets und dem Tag; ein abweichender `--utc-versatz` wird abgelehnt, ohne `--paket` ist `--utc-versatz` Pflicht. `--richtung-fall` setzt eine feste Richtung nur, wenn die Reihe keine hat und der Rechenwind über 0 ist | `$PY validation/palm/les_tag/fall_bauen.py --paket $KC_DATEN/pakete/legacy_hof --jobs ~/dev/_palm_runs/JOBS --fall kc_test --puffer 5 --sonne-ab 30` (weitere: `--szenario`, `--modus oberflaeche`, `--antrieb`, `--antrieb-reihe <protokoll.json>`, `--richtung-fall <grad>`, `--utc-versatz <h>`, `--kontext`, `--ohne-transpiration`, `--minuten`, `--ensemble`) | [Methode](palm/methode-les-tagesgang.md) |
| `scripts/palm_liebig_zusammenfuehren.py` | Aktuelle eigenständige Liebig-Planungen als geprüfte Maßnahmenszenarien in das bestehende IST-Projekt übernehmen; Basispaket, Bearbeitungen und Historie erhalten | `$PY scripts/palm_liebig_zusammenfuehren.py --daten <KC_DATEN> --vorbereiten <neue_lieferung>`; Übernahme mit `--uebernehmen <lieferung>` | [Zusammenführung](palm/palm-liebig-zusammenfuehrung-2026-12-11.md) |
| `scripts/palm_liebig_neuaufbau.py` | Neuaufbau PALM Liebig (Entscheidungen 13.12.2026): neues IST aus PALM-Ist und `ist_sym_v1`, Bestandsbäume aus der Korrekturtabelle, Hecken als `hecke_neu` (Pocock et al. 2010) aus Maske und Höhe des Pakets mit `klimacheck_core.hecken`, Beet in den Stammzellen fid 71/75, Varianten `liebig_2027`/`liebig_2047` aus r_1/r_2, Static Driver, Paketprüfung, MANIFEST, Veränderungsskizze (SVG-Karten a–e, Änderungstabelle CSV/Markdown); ohne Schalter nur Trockenlauf mit Löschliste; `--ausfuehren` nur mit deren SHA-256, sichert vorher als tar mit SHA-256 je Datei unter `<KC_DATEN>/.sicherung/` (keine automatische Löschung) | `$PY scripts/palm_liebig_neuaufbau.py --daten <KC_DATEN> --csv <Korrekturtabelle.csv> --zugangsdatei <Zugangsdatei> --plan <neuer Ordner>`; Ausführung zusätzlich `--ausfuehren --freigabe <SHA-256>` | [Palm_Liebig](palm/palm-liebig-umsetzung.md) |
| `scripts/palm_liebig_bauen.py` | Korrigiertes PALM-Datenprojekt aus dem abgeglichenen PALM-Paket, den beiden Szenarien, der gelieferten PDF, der Baumzuordnung und dem gemeinsamen Fallgitter bauen. Prüft Auflösung, Materialfelder, Baumzahlen und Kronenfelder und erstellt ein SHA-256-Manifest. | `$PY -B scripts/palm_liebig_bauen.py --quelle <KC_DATEN>/projekte/liebig --pdf <Lieferung.pdf> --referenz-fall <Fallbeschreibung.json> --ziel <neuer-Pfad>/palm_liebig` | [Palm_Liebig](palm/palm-liebig-umsetzung.md) |
| `scripts/pakete_palm_bodenaufbauten.py` | **Archivwerkzeug** (einmalige Umstellung am 15.12.2026; nicht für neue Pakete): Ist von `palm_liebig_ist` auf die nativen 8-schichtigen PALM-Bodenaufbauten (`palm:belagaufbau:*`, `palm:soil_pars:*`) aus `materialdatenbank.json` umstellen, optional vorher eine Variante ins Ist einarbeiten, und den Ist-Nachweis neu bauen. Ändert neben dem Unterbau Belag-/Bodentyp (damit PALM-Belagparameter wie die Rauigkeit) und bei einzelnen Flächen die Art (Vegetation → Belag), Albedo nur bei Asphaltstraße (0,08, PALM-Belagtyp 2); Geometrie, Pflanzen, Referenzgitter und Varianten bleiben. Trockenlauf baut alles in einem Arbeitsordner und nennt die Freigabe-SHA-256; `--ausfuehren` übernimmt genau diesen Stand, sichert vorher als `.tar.gz` unter `<KC_DATEN>/.sicherung/`, ergänzt `HERKUNFT.md`, schreibt `MANIFEST.sha256` und archiviert mit `--zugangsdatei` die eingearbeitete Variante | `$PY -B scripts/pakete_palm_bodenaufbauten.py --daten <KC_DATEN> --arbeit <neuer Ordner> --ist-aus-variante ist_basalt_neu`; Ausführung `--daten <KC_DATEN> --arbeit <derselbe Ordner> --ausfuehren --freigabe <SHA-256> --zugangsdatei <Zugangsdatei>` | [GUI-Materialien](literatur/gui-materialien.md) |
| `scripts/gui_materialliste.py` | Erzeugt die menschenlesbare vollständige GUI-Materialliste `docs/literatur/gui-materialien.md` (je Material Parameter und Quellen) aus `materialdatenbank.json` und Katalog; alle Zahlen, Anker, Zeilenbereiche und Literaturschlüssel aus den Daten, im Kopf die SHA-256 von `materialdatenbank.json` und `materialkatalog_v0_1.json` (Nachauftrag K5, 23.12.2026; Test `core/tests/test_gui_materialliste.py`); überschreibt die Datei, daher nur auf ausdrückliche Anweisung des Projektleiters ausführen | `PYTHONPATH=core:web $PY -B scripts/gui_materialliste.py` (im Repo-Wurzelordner), `--ziel <Datei>` schreibt woandershin | [GUI-Materialliste](literatur/gui-materialien.md) |
| `scripts/fall_ableiten.py` | neuen Fall aus dem eingefrorenen Rezept eines gebauten Falls ableiten (z. B. Strahlungslauf zu einer LES); prüft die Prüfsummen der Eingaben, ändert nur Fallkennung, `--modus` und `--puffer` (Pufferfaktor 0,25–10; ohne Angabe der Faktor der Vorlage, bei alter Pufferstufe ohne Faktor die Vorgabe 2,0 mit Hinweis und Vermerk in den Notizen; eine Oberflächenrechnung bekommt immer den schmalen Rand, `--puffer` wirkt dort nicht, `fallrezept.puffer_nach_rechenart`) | `$PY scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche` (`--nur-rezept`: nicht bauen) | [Methode](palm/methode-les-tagesgang.md) |
| `scripts/legacy_hof_randvergleich.py` | Randvergleich der Oberflächenrechnung am legacy_hof (Teil 4a-B): Rezept A mit Windpuffer 2, Rezept B mit schmalem Rand, sonst gleich. Ohne Schalter Trockenlauf in einer leeren Kopie der Jobablage mit vollständiger Änderungsliste; `--anlegen` legt beide Rezepte an (nur nach Freigabe von creu), gebaut und gestartet wird nichts; `--auswerten A B` vergleicht Rechenzeit und MRT, UTCI und Oberflächentemperatur nach Abstand zum Rand der ausgewerteten Fläche (0–5, 5–10, 10–20 m, innen) | `PYTHONPATH=core:web $PY scripts/legacy_hof_randvergleich.py` (`--anlegen`, `--auswerten FALL_A FALL_B`, `--json <datei>`) | [DECISIONS](../DECISIONS.md) |
| `scripts/fft_messen.py` | FFT-Zeit je Punktzahl messen, wie PALM sie bei nichtzyklischen Rändern rechnet (FFTW_REDFT00, FFTW_ESTIMATE, ein Kern); schreibt `core/klimacheck_core/fft_zeiten.json` für die Zeitschätzung der FFT-Anpassung; nur auf ruhigem Rechner | `taskset -c 2 python3 scripts/fft_messen.py` | [Methode](palm/methode-les-tagesgang.md) |
| `scripts/rechenzeit_eichen.py` | Zeitschätzung je LES-Zeitschritt (`klimacheck_core.rechenzeit`) an gemessenen Läufen eichen (Zeit je Schritt ohne Turbulenzgenerator, fft_x und fft_y aus `MONITORING`); schreibt `core/klimacheck_core/rechenzeit_eichung.json` | `$PY scripts/rechenzeit_eichen.py <jobordner> …` | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/les_tag/strahlung_einfuegen.py` | gemessene Strahlung (`<fall>_strahlung.json` aus `fall_bauen.py --antrieb-reihe`) nach `pmeteo` in den dynamischen Treiber, für `radiation_scheme = 'external'`; prüft Abdeckung; der Batch-Läufer ruft es selbst auf | `python3 validation/palm/les_tag/strahlung_einfuegen.py <job>/INPUT/<fall>_dynamic <job>/<fall>_strahlung.json` (PALM-meteo-venv) | [Methode, 4.5](palm/methode-les-tagesgang.md) |
| PALM-meteo, `palmrun` | Fall rechnen (das schreiben Web und Batch selbst) | `$KC_PMETEO_VENV/bin/pmeteo -c ~/dev/_palm_runs/JOBS/kc_test/kc_test.yaml` und `cd ~/dev/_palm_runs && palmrun -r kc_test $KC_PALMRUN_OPTIONEN` | [Softwarestand](../STATE.md#software), Abschnitt 4 |
| `validation/palm/burntest_f.py` | Burntest F, prüft KlimaCheck selbst: `eingaben` (F1 Eingabetreue, F3 zweimal gebaut identisch; baut ohne PALM in einen Temporärordner), `auswertung` (F2: NetCDF gegen Karten und GeoTIFF), `rauschen` (F4: LES mit anderer Zufallsfolge); Berichte unter `validation/ergebnisse/<datum>_burntest_f/` | `$PY validation/palm/burntest_f.py eingaben <projekt> --szenario <variante> --klima <klima>`, `… auswertung <fall>`, `… rauschen <fall_a> <fall_b> [<fall_c>]` | [Studien](studien.md), Studie C |
| `validation/palm/kerne_test.sh` | Wie viele PALM-Prozesse lohnen sich? Derselbe kurze LES-Fall (12 Uhr, Vorgabe 5 min) nacheinander mit 8, 16 … Prozessen; Wandzeit, Vorlauf, LES je Minute; bricht ab, wenn PALM schon rechnet | `bash validation/palm/kerne_test.sh steinmuehle` (`KERNE="8 16"`, `MINUTEN=5`, `WASSER=<°C>`); Ergebnis `$KC_PALM_ARBEIT/KERNTEST/` | [Arbeitsstand](../STATE.md) |
| `validation/palm/restart_test.sh` | Funktioniert der PALM-Restart? Kurzer LES-Fall (12 Uhr, 1 h Oberflächenvorlauf, Vorgabe 2 min) mit Restart-Ausgabe, danach Fortsetzung aus den Restart-Daten um dieselbe Dauer; Wandzeiten, Größe der Restart-Daten, Ausgabedateien beider Teile mit Zeitachsen | `bash validation/palm/restart_test.sh humf` (`KERNE=4`, `MINUTEN=2`, `VORLAUF_H=1`); Ergebnis `$KC_PALM_ARBEIT/RESTARTTEST/` | [Arbeitsstand](../STATE.md) |
| `validation/palm/wiederanlauf_test.py` | Getrennter echter PALM-Kurztest: example_cbl, Sicherung nach 60 Modellsekunden, harte Unterbrechung der eigenen Prozesse und automatische Fortsetzung über die Warteschlange; eigener Webserver auf Port 8011 und sämtliche Testdaten/Quellkopien unter /tmp | `$PY validation/palm/wiederanlauf_test.py` (`--vorbereiten`: nur Testbestand anlegen) | [Wiederanlauf](laufverwaltung.md#wiederaufnahme-nach-einem-rechnerneustart) |
| `validation/palm/ausgabe_test.sh`, `ausgabe_test.py` | Welche PALM-Ausgaben nimmt PALM mit unserer LES-Konfiguration an, und wie groß werden sie? Kurzer LES-Fall mit dem Ausgabekatalog (`core/klimacheck_core/palm_ausgabe.py`, Auswahl `standard` oder `all`); abgewiesene Größen werden mit PALM-Meldung notiert, entfernt und neu gestartet; Speicher je Größe | `bash validation/palm/ausgabe_test.sh humf standard` (oder `all`; optional `SZENARIO=<variante>`, `KOMPRESSION=1`, `KERNE=4`, `MINUTEN=2`, `VORLAUF_H=1`, LES-Fenster `VON=12`, `BIS=13` Ortszeit); Ergebnis `$KC_PALM_ARBEIT/AUSGABETEST/` | [Arbeitsstand](../STATE.md) |
| `validation/palm/burntest/burntest.py` | Burntest: Robustheit, Rauschen, Sensitivität | `$PY validation/palm/burntest/burntest.py plan`, `… laufen --stufen A`, `… status` | [Burntest](palm/burntest.md) |
| `validation/palm/burntest/stufe_d.sh` | Burntest Stufe D: ohne Angabe nur die Probe (Wind 180°), mit `--rest` der Rest, wenn beide Probe-LES fertig sind; wartet auf andere Burntests | `nohup bash validation/palm/burntest/stufe_d.sh > /dev/null 2>&1 &`, `… stufe_d.sh --rest` | [Burntest](palm/burntest.md) |
| `validation/palm/burntest/auswerten.py` | Burntest-Bericht | `$PY validation/palm/burntest/auswerten.py` | ebd. |
| `validation/palm/burntest/matrix.py` | Matrix der Burntest-Läufe (Modul) | `$PY validation/palm/burntest/matrix.py` zeigt den Plan | ebd. |

## 4. Diagnose und Auswertung

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `validation/palm/les_tag/ausgabe_retten.sh` | Ausgabe eines abgebrochenen Laufs retten: xy-Schnitte aus `PLOT2D_XY_*` mit PALMs `combine_plot_fields.x` nach NetCDF, Kopie nach `OUTPUT/` | `bash validation/palm/les_tag/ausgabe_retten.sh <fall>` | [Anleitung](web/de/anleitung.md), Abschnitt 10 |
| `core/klimacheck_core/zuschnitt.py` | PALM-Gitterausgaben (`_3d`, `_av_3d`, `_xy`, `_av_xy`, `_masked`) eines fertigen Falls auf Kern + Rahmen (`≤ 10 m`) und Höhe `relief + 3 · h_max` zuschneiden, als NetCDF4-classic (`zlib` Stufe 4) komprimieren und mit R1-Rand-/Pufferdiagnose sowie `rtm_rad_inswdir_up`-Gebietsmaximum in `<fall>_ausgabe.json` belegen; Flächen-, Profil- und Zeitreihendateien (`_surf`, `_av_surf`, `_topo_surf`, `_pr`, `_ts`) nur komprimieren. Läuft nach jedem erfolgreichen Lauf selbst (`batch.lauf_block`, vor `FERTIG`); von Hand für alte Läufe oder Messungen (`<fall>_kern.npy` bleibt unverändert; mit `--ziel-ordner` Trockentest ohne Überschreiben) | `PYTHONPATH=core .venv/bin/python -m klimacheck_core.zuschnitt <jobordner> [--ziel-ordner <kopie>]` | [ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md) |
| `validation/palm/les_tag/treiber_pruefen.py` | dynamischen Treiber auf NaN, Inf, Extremwerte prüfen | `$PY validation/palm/les_tag/treiber_pruefen.py ~/dev/_palm_runs/JOBS/<fall>/INPUT/<fall>_dynamic` | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/usm_bisektion.py` | Absturz im Gebäudemodell eingrenzen: Varianten eines Falls (Kontrolle, ohne Gründach, ohne Glasdach, beides, ohne eigene Gebäudeparameter) mit verkürztem Vorlauf; gibt die palmrun-Aufrufe aus, rechnet nichts | `$PY validation/palm/usm_bisektion.py <fall>` | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/gebaeude_pruefen.py` | Gebäudeparameter eines Static Drivers prüfen: Füllwerte und nicht endliche Werte bei gesetztem Anteil, Anteilsummen, Flächen mit Wandanteil 0, Zeitschrittgrenze der Wandschichten gegen den USM-Schritt (Anlass: Absturz Liebig in `urban_surface_mod.f90:5097`) | `$PY validation/palm/gebaeude_pruefen.py ~/dev/_palm_runs/JOBS/<fall>/INPUT/<fall>_static [<vergleich>_static]` | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/les_tag/nan_pruefen.py` | NaN und Extremwerte je Ausgabezeit einer xy-Datei | `$PY validation/palm/les_tag/nan_pruefen.py <datei_xy.nc>` | ebd. |
| `validation/palm/static_vergleich.py` | zwei statische Treiber vergleichen | `$PY validation/palm/static_vergleich.py A_static B_static` | ebd. |
| `scripts/kennung.py` | Parameter eines Laufs aus seinem Namen oder seiner Kennung (creu 29.12.2026), dieselben Zeilen wie der Knopf „Parameter“ der Oberfläche und `<fall>_kennung.txt`; mit einem zweiten Lauf die abweichenden Rechenparameter (erster → zweiter). Quelle: Rezept im Laufordner, sonst in der Ablage, sonst das Register `<KC_DATEN>/laufkennungen/`. Schreibt nichts. | `PYTHONPATH=core:web python3 scripts/kennung.py <lauf> [<zweiter>]` | [Ablage](ablage.md) |
| `web/klimacheck_web/ablegen.py` | Ergebnisse eines fertigen Falls einmalig in den Datenordner (Schicht 2): Bericht, Fallangaben, PALM-Namelist, Szenario-Paket, Analysepaket (Export), `ablage.json` mit Prüfsummen; mit `--git` nur dieser Ordner ins Daten-git. Läuft nach jedem fertigen Lauf selbst | `cd web && ../.venv/bin/python -m klimacheck_web.ablegen <fall> --git`, Nachholen `… --batch <name> --git` (mehrfach), `… --projekt <id> --git` oder `… --alle --git` | [Ablage](ablage.md#drei-schichten-eingaben-ergebnisse-rohausgabe) |
| `site/gemeinsam/scripts/faelle_entfernen.py` | Fälle endgültig entfernen: Jobordner, Arbeitsordner in `tmp/`, abgelegte Ergebnisse (im Daten-git als gelöscht eingetragen), beendete Batches ohne Fälle; `--tmp-verwaist` räumt `tmp/` ohne laufenden Fall. Laufende Fälle und Fälle wartender Batches bleiben immer. Ohne `--ausfuehren` nur Anzeige | `python3 site/gemeinsam/scripts/faelle_entfernen.py <fall> …`, dann mit `--ausfuehren`; `… --tmp-verwaist --ausfuehren` | [Ablage](ablage.md#drei-schichten-eingaben-ergebnisse-rohausgabe) |
| `site/gemeinsam/scripts/lauf_paket.py` | Rohausgabe eines Falls als tar übergeben und beim Empfänger gegen die Prüfsummen des Laufberichts prüfen (Schicht 3; nur Standardbibliothek) | `python3 site/gemeinsam/scripts/lauf_paket.py packen ~/dev/_palm_runs/JOBS/<fall>`, `python3 lauf_paket.py pruefen <entpackter_ordner>` | ebd. |
| `scp` | Vollständigen fertigen Fall einschließlich Rezept, Eingaben, Ausgaben und Status vom Quellrechner in das KC_JOBS der Zielinstanz kopieren; Kennungen erhalten | `scp -rp /QUELL-JOBS/FALL BENUTZER@ZIELRECHNER:/ZIEL-JOBS/` | [Adminhilfe](web/de/adminhilfe.md#vollständigen-fertigen-fall-per-scp-kopieren) |
| `web/klimacheck_web/projektkopie.py` | Eigenständige Projektkopie mit Basismodell und allen Szenarien als ZIP herunterladen und einladen, ohne Domainabgleich und ohne Simulationsergebnisse | Oberfläche: Projektkopie herunterladen / Projektkopie einladen | [Anleitung](web/de/anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien) |
| `web/klimacheck_web/bericht.py` | Lauf- bzw. Vergleichsbericht (HTML, JSON, `.sha256`) eines Falls, einmalig, nie überschrieben: Steckbrief, PALM-Anpassungen, Szenario, Antrieb, PALM-Namelist und -Kopf, Rechenzeit, Kennzahlen im Untersuchungsgebiet je Ausgabezeit (UTCI mit Klassen, T_mrt, Luft, Wind, Oberfläche), Prüfsummen aller Lauf-Dateien; dazu Eingaben und Herkunft, Materialgrundlagen und Ausgaben (`laufmappe.py`). Vergleichsberichte entstehen zweisprachig (`.de.html`, `.en.html`). Kennzahlen brauchen netCDF4 | `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>`, `… <basis_lauf> --vergleich <szenario_lauf>` für Basislauf − Szenariolauf, zweite Fassung für ältere Läufe `… <fall>\|alle --fassung2` | [Auswertung](auswertung-konzept.md#2-lauf--und-vergleichsbericht) |
| `web/klimacheck_web/run_report.py` | Einzelbericht 1.1 für ein vorhandenes Jobverzeichnis. Geprüftes JSON, HTML in DE und EN und SHA-256-Manifest. Kennzahlen mit belegtem Zeitbezug sowie Laufmappe mit Eingaben, Materialien und Ausgaben | `PYTHONPATH=web python3 -m klimacheck_web.run_report <fall>` (optional `--output-dir <ziel>`); Tests `python3 -m unittest web.tests.test_run_report` | [Berichtsvertrag](../spec/run-report.md) |
| `web/klimacheck_web/rechenknoten.py` | Signierte Einzelstarts übernehmen, mit lokaler Rechenkonfiguration ausführen und Status in der gemeinsamen Ablage schreiben | `KC_ROLLE=rechner PYTHONPATH=core:web python3 -m klimacheck_web.rechenknoten` (optional `--einmal`) | [Getrennter Einzelstart](verteilter-betrieb.md#erster-durchstich-einzelstart) |
| `web/klimacheck_web/report_data.py` | Datenmodell des Einzelberichts; schreibt das JSON-Schema aus dem Modell neu | `PYTHONPATH=web python3 -m klimacheck_web.report_data --write-schema` | [Berichtsvertrag](../spec/run-report.md) |
| `web/klimacheck_web/report_sheet.py` | Laufmappe des Einzelberichts: sammelt die Angaben einmal und erzeugt daraus die Fassungen in Deutsch und Englisch (Modul; wird von `run_report.py` aufgerufen) | über `… -m klimacheck_web.run_report`; Prüfung `python3 -m unittest discover -s web/tests -p test_run_report*.py` | [Berichtsvertrag](../spec/run-report.md#laufmappe) |
| `scripts/erfassung_pruefen.py` | Erfassungsregeln (creu 28.12.2026) für alle Projekte und Szenarien einer Datenwurzel, nur lesend, mit derselben Prüfung wie beim Speichern (`standort.erfassungsbefunde`): je Modell und Szenario Baum, Ort, Belag mit `pavement_type` und Klasse, Befund; Szenarien nur mit Befunden, die nicht schon im Ist stehen; Szenarien, die nicht laden, als Befund; CSV nur außerhalb der Datenwurzel | `KC_PALM_CSD=<palm_csd> python3 scripts/erfassung_pruefen.py --daten <KC_DATEN> [--csv <Datei>]` | [Standortpaket](../spec/standortpaket.md#erfassungsregeln) |
| `scripts/stammzellen_oeffnen.py` | Stammzellen der Bestandsbäume auf dichtem Belag in palm_steinmuehle_ist öffnen (Teil B3, creu 28.12.2026): Baum bleibt, Zelle unter dem Stamm bekommt einen vorhandenen offenen Boden des Pakets (Vorschlag 105 „offener Lehm“); ohne Schalter nur Plan mit SHA-256 (Nummer, Kennung, Gattung, Ort, Zelle, alter und neuer Boden); `--ausfuehren --freigabe <SHA-256>` sichert `boden_code.tif` und `paket.json` unter `<KC_DATEN>/.sicherung/`, ändert nur diese Zellen und vermerkt das in `paket.json` (`quellen`) | `python3 scripts/stammzellen_oeffnen.py --daten <KC_DATEN> [--material 105]`; Ausführung zusätzlich `--ausfuehren --freigabe <SHA-256>` | [Standortpaket](../spec/standortpaket.md#erfassungsregeln); Raster und Vermerk werden zuerst vorbereitet und dann gemeinsam ersetzt, bei einem Fehler bleibt der alte Stand (C1, `scripts/paket_ersetzen.py`) |
| `scripts/stammzelle_merkmal_setzen.py` | Merkmal `"stammzelle": "offen"` am Paketmaterial 111 „durchlässiges Parkplatzpflaster“ in palm_liebig_v2 setzen (C4, creu 28.12.2026), nur dieses Projekt, palm_liebig_ist bleibt; ohne Schalter nur Plan mit SHA-256 (Material, alter und neuer Wert, Verstöße vorher und nachher, Bäume, deren Verstoß entfällt); `--ausfuehren --freigabe <SHA-256>` sichert materialien.json und paket.json unter `<KC_DATEN>/.sicherung/`, ersetzt beide gemeinsam und vermerkt die Änderung in paket.json unter `quellen`; Treiberfelder unverändert |
| `scripts/paket_ersetzen.py` | Hilfsmodul für Paketänderungen (C1, C4, creu 28.12.2026): neue Inhalte als Nachbardateien vorbereiten, alte Dateien sichern, dann alle mit `os.replace` ersetzen; bei einem Fehler werden ersetzte Dateien aus der Sicherung zurückgeholt; JSON-Format (Einrückung, Zeilenende) bleibt |
| `scripts/einzelbericht_nachrechnen.py` | Abnahme des Einzelberichts: Zellzahl und Mittel je berichteter Modellzeit unabhängig aus den NetCDF-Rohdaten (tsurf, bio_mrt, ta2m, Θ, Wind; UTCI nicht) | `python3 scripts/einzelbericht_nachrechnen.py <bericht.json> <jobordner>` | [Berichtsvertrag](../spec/run-report.md) |
| `scripts/vorlauf_luft_vergleich.py` | PALM-Vorlauf-Luft (`time_integration_spinup.f90:269–277`, `antrieb.vorlauf_luft`) für „extreme“, „wettergang“ und die alte Belegung ((Tmin+Tmax)/2, (Tmax−Tmin)/2 des Lauftags) gegen die Stundenwerte des Vorlaufs: mittlere Abweichung, Abweichung am Vorlaufende, Mittel der letzten 6 h, größte Abweichung mit Ortszeit; Tabelle oder JSON, nur lesen. Zeigt die Abweichung der vorgegebenen Luft, nicht den Fehler der Oberflächen zu Rechenbeginn | `.venv/bin/python -B scripts/vorlauf_luft_vergleich.py --fall $KC_DATEN/0.2/jobs/<fall> --vorlaufende 2015-07-10T00:00` (Messreihe des Falls), `.venv/bin/python -B scripts/vorlauf_luft_vergleich.py --idealtag heisser_tag --breite <B> --laenge <L> --tag <JJJJ-MM-TT> --vorlaufende <JJJJ-MM-TTTHH:MM>`, `--json` | [Antriebswege 2.5](palm/antrieb-wege.md#25-bekannte-abweichungen-der-läufe-vor-s0), [DECISIONS S0-4](../DECISIONS.md) |
| `scripts/seitentexte.py` | Schicht 1: feste Texte einer HTML-Seite für die Sprachwahl markieren (`data-i18n`, `data-i18n-title`, deutsche Texte nach `de.json`), fehlende englische Texte ausgeben und übersetzte übernehmen | `python3 scripts/seitentexte.py markieren web/klimacheck_web/static/<seite>.html`; `… fehlend > fehlend.json`; `… fehlend --alle` für den ganzen Katalog oder `… fehlend permission.` für eine Gruppe; `… uebernehmen uebersetzt.json` | [Stand und Muster](i18n/i18n-todo.md#schicht-1-stand-und-muster-zum-weitermachen) |
| `web/klimacheck_web/laufmappe.py` | Abschnitte des Laufberichts: Eingaben und Herkunft (Standortpaket im Stand des Laufs, Messreihe mit `HERKUNFT.md`), Materialgrundlagen (Sätze des Pakets, Katalogmaterialien der Maßnahmen), Ausgaben (Modul; wird von `bericht.py` aufgerufen) | über `… -m klimacheck_web.bericht <fall>` bzw. `… <fall>\|alle --fassung2`; Prüfung `python3 -m unittest discover -s web/tests -p test_laufmappe.py` | [Anleitung](web/de/anleitung.md) |
| `web/klimacheck_web/laufnotiz.py` | Notiz je Lauf `<fall>_notiz.md`: Zweck, Tags, Text; menschenlesbar, nachträglich änderbar, außerhalb der Prüfsummen (Modul; Knopf „Notiz“ in der Laufliste) | Knopf **Notiz**; Prüfung `python3 -m unittest discover -s web/tests -p test_laufnotiz.py` | [Anleitung](web/de/anleitung.md) |
| `validation/palm/les_tag/vergleich_auswerten.py` | zwei LES-Fälle im Kern vergleichen | `$PY validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS --a kc_tag_v1 --b kc_tag_v2` | [Verlauf](palm/stand-und-naechste-schritte.md), Abschnitt S6 |
| `validation/palm/les_tag/vergleich_oberflaeche.py` | Oberflächenmodus gegen LES im Kern | `$PY validation/palm/les_tag/vergleich_oberflaeche.py --jobs ~/dev/_palm_runs/JOBS --ofl kc_ofl_v1 --tag kc_tag_v1` | ebd. |
| `validation/palm/schattenreichweite.py` | Geometrische Schattenreichweite je Himmelsrichtung als Planungshilfe für den Umgebungsring; eigene Sonnenstandsnäherung mit Zeitgleichung, keine automatische Gebietswahl. Ein leeres Zeitfenster wird ausdrücklich gemeldet. | `$PY validation/palm/schattenreichweite.py --breite 50.77 --laenge 8.76 --hoehe 20` | [Schattenkontext](palm/schattenkontext.md) · [Test](../core/tests/test_schattenreichweite.py) |
| `validation/palm/karte_bodenschnitt.py` | Bodenschnitt eines Laufs als Karten | `$PY validation/palm/karte_bodenschnitt.py <xy.nc> karte.png --stunden 6 12 15` | [Softwarestand](../STATE.md#software) |
| `validation/palm/cdf_lesen.py` | NetCDF ohne netCDF4 lesen (Modul) | – | ebd. |
| `web/klimacheck_web/vorschau.py` | Vorschau laufender Fälle: xy-Schnitte aus den Binärdateien `PLOT2D_XY_*` im temporären Laufordner zusammensetzen (Modul; die Weboberfläche nutzt es, solange es keine NetCDF-Ausgabe gibt) | – | [Anleitung](web/de/anleitung.md) |
| `web/klimacheck_web/schnitte.py` | XY/XZ/YZ aller gespeicherten Volumenfelder fertiger LES-Fälle: Luft, Boden, Pflanzen und Strahlung; native Gitterkoordinaten, Bodentiefen, horizontaler Kernbeschnitt, keine Interpolation (Modul) | Stufe Forschung, „Ausgewählte Simulation“ → „Räumlicher Schnitt“; lesende API `/api/ergebnis/schnitte/meta` und `/api/ergebnis/schnitt` | [Anleitung](web/de/anleitung.md#räumliche-schnitte-forschung) |
| `web/klimacheck_web/plan.py` | Georeferenzierter Plan (GeoTIFF) als Zeichenvorlage in „Hof bearbeiten“: prüft KBS und Lage, legt ihn mit Herkunft und Prüfsumme in `projekte/<p>/eingaben/planung/` ab, rechnet ihn für die Anzeige auf das gedrehte Modellgitter um; nie Teil des Modells (Modul) | Oberfläche: **Plan hochladen**; Skript: `curl --data-binary @plan.tif "http://localhost:8008/api/plan?standort=liebig&datei=plan.tif"` | [Plan als Vorlage](web/de/anleitung.md#plan-als-vorlage) |
| `web/klimacheck_web/lieferung.py` | Herunterladen je Fall: Stand, ZIP der abgelegten Ergebnisse (Schicht 2), Rohpaket (Schicht 3) im Hintergrund packen und ausliefern (Modul) | Oberfläche: **Herunterladen**; Skript: `curl -OJ "http://localhost:8008/api/lieferung/ergebnisse?fall=<fall>"`, Rohpaket: `lauf_paket.py packen` | [Ablage](ablage.md#drei-schichten-eingaben-ergebnisse-rohausgabe) |
| `web/klimacheck_web/modellexport.py` | Gespeicherte Domain als GeoPackage/NetCDF sowie vollständige Falleingaben als NetCDF exportieren; Hashprüfung, keine aktuelle Projektgeometrie nachladen (Modul) | **Simulation → gespeichertes Fallrezept → Domain und Modelleingaben herunterladen**; `POST /api/modell/export` mit `fall` und `art` (`gpkg`, `domain`, `netcdf`) | [Exportvertrag](../spec/modellexport.md) |

## 5. Dokumentation

Material- und Profileditor: Einstieg im Web über **Modellbau → Materialien,
Profile und Gebäude**. Vertrag, Ablage und wiederholbare Prüfaufrufe stehen
unter [Materialeditor](../spec/materialeditor.md#prüfung). API-Zusatzprüfung
bei blockiertem Threadstart: `KC_TEST_OHNE_THREADS=1 PYTHONPATH=core:web:web/tests .venv/bin/python -m unittest discover -s web/tests -p test_materialeditor.py`.
Der optionale Dialogtest läuft mit `node web/tests/test_materialeditor_ui.js --browser`.

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `web/klimacheck_web/zugang.py` | Herkunft einer Anfrage: Tunnelköpfe erkennen (`lokal`), Absender für Versuchsbremsen und Protokoll (`absender`); der LAN-Schlüssel `KC_ZUGANG` ist seit 13.12.2026 entfallen (Modul) | Prüfung: `python3 -m unittest web.tests.test_zugang_tunnel` | [Schutz hinter dem Tunnel](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `web/klimacheck_web/export.py` | Simulation für QGIS exportieren: GeoTIFF je Größe (Band je Ausgabezeit, Bandname Ortszeit), optional Unterschied zu einer zweiten Simulation, QML-Stil mit fester Skala je Raster, Messpunkte als GeoPackage mit `tagesgang.csv`, `LIESMICH.txt`; auch über den Knopf „Für QGIS exportieren“ (`POST /api/export`) und `site/projekt.sh <projekt> export` | `cd web && ../.venv/bin/python -m klimacheck_web.export <fall> [--vergleich <fall>] [--ziel <ordner>] [--groessen …] [--zeit <index>]` | [Anleitung](web/de/anleitung.md), Abschnitt 10 |
| `scripts/palm_katalog_erzeugen.py` | PALM-Parameter- und Ausgabekatalog (`core/klimacheck_core/palm_katalog.json`) aus der Dokumentationsdatenbank eines PALM-Quellbaums: Parameter je Namelist, Ausgabegrößen, Oberflächengrößen, mit PALM-Version und Prüfsumme je Quelldatei; ohne Zeitstempel. Nach einem PALM-Update erneut; `--pruefen` meldet, ob die Datei zum Quellbaum passt | `.venv/bin/python scripts/palm_katalog_erzeugen.py --palm ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6 [--pruefen]` | [ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md) |
| `scripts/palm_patch_erzeugen.py` | Patch der PALM-Quelltextkorrekturen (`install/patches/palm_25.10.1_klimacheck.patch`) aus `palm_quelltext.KORREKTUREN` gegen die unveränderten Quellen von PALM 25.10.1, ohne Zeitstempel; nicht von Hand ändern. Jede Fundstelle genau einmal, eine schon korrigierte Quelle wird abgelehnt. `--pruefen` schreibt nichts und meldet, ob die Datei im Repo zum Code passt | `PYTHONPATH=core .venv/bin/python scripts/palm_patch_erzeugen.py [--palm ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6] [--pruefen]` | [PALM source corrections](palm/palm-source-corrections.md) |
| `scripts/referenz_vergleichen.py` | Standort nach Maßnahmen eingefroren gegen denselben bestehenden PALM-Adapter vergleichen; JSON auf stdout, keine Modellrechnung | `.venv/bin/python -B scripts/referenz_vergleichen.py --paket <Paketordner> --dz 1` | [Referenzvertrag](../spec/referenzzustand.md); prüft Transportparität vor Fallanpassungen, nicht archivierte Laufdateien. Externer palm_csd-Zugriff bei PALM-Bäumen nur mit entsprechender Freigabe |
| `scripts/referenz_ausschneiden.py` | Mittigen Ausschnitt bis 50 × 50 m als neues Paket mit Herkunft und Prüfsummen erzeugen; bestehende Eingaben bleiben erhalten | `.venv/bin/python -B scripts/referenz_ausschneiden.py --paket <Quellpaket> --ziel <neuer-Datenordner>`; alternativ `--legacy` statt `--paket` | [Referenzausschnitt](#referenzausschnitt-bis-50--50-m) |
| `scripts/referenz_export_pruefen.py` | Synthetische Domain bis 50 × 50 m: Paketfall nur bauen, Domain-/GeoPackage-/NetCDF-Rundlauf und vorhandenen PALM-Adapter feldweise vergleichen, Bericht mit Quellen-/Codehashes | `.venv/bin/python -B scripts/referenz_export_pruefen.py --ziel /tmp/klimacheck-exportreferenz`; optional `--kante-m 8` bis `50` | [Modellexport](../spec/modellexport.md); kein PALM-/pmeteo-Start, keine externen Pflanzenvorlagen, kein Zeitbenchmark |
| `scripts/ressourcen_starten.py` | Auf dem Rechenknoten Fallbau und PALM-Start nach Prüfung der physischen Kerne und des verfügbaren Arbeitsspeichers zulassen | Interner Aufruf aus `klimacheck_web.rechenknoten` | [Getrennter Einzelstart](verteilter-betrieb.md#erster-durchstich-einzelstart) |
| `scripts/pipeline_ansehen.py` | Gesamte Job-/Batchpipeline rein lesend als JSON aufnehmen | `.venv/bin/python -B scripts/pipeline_ansehen.py --jobs <JOBS> --batches <KC_BATCHES> --palm-arbeit <KC_PALM_ARBEIT>` | [Aufnahme und Einordnung](pipeline-pruefung.md) |
| `web/klimacheck_web/pipeline.py` | Gemeinsame Datenaufnahme für Adminübersicht und Kommandozeile; Status und Zweck ohne Änderungen an Jobs, Logs oder Prozessen | Admin → Simulationen · gesamte Pipeline; `GET /api/admin/pipeline` | [Adminübersicht](web/de/anleitung.md#pipelineübersicht-im-adminbereich) |
| `web/klimacheck_web/materialeditor.py` | Revisionen und Vorschau des gemeinsamen Materialbestands sowie explizite Szenariozuweisung (Modul) | über Modellbau → Materialien, Profile und Gebäude | [Materialeditor](../spec/materialeditor.md) |
| `web/klimacheck_web/installationsstand.py` | Prüft, ob die KlimaCheck-Patches aus `install/patches` in PALM-meteo angewendet sind (wie `install/pruefen.sh`); meldet fehlende beim Serverstart und in der Admin-Pipeline (Modul) | – | [Installation](../install/README.md) |
| Archivvergleich mit demselben Werkzeug | Zwei vorhandene INPUT-Static-Driver feldweise/streamend vergleichen, Quelle über SHA-256 identifizieren; JSON auf stdout | `.venv/bin/python -B scripts/referenz_vergleichen.py --static-a <INPUT_A_static> --static-b <INPUT_B_static>` | [Liebig-Befund](homogenisierung.md#ergänzung-tatsächlich-gelesene-liebig-static-driver); separate Prüfung archivierter Eingaben, kein impliziter Vergleich mit einem neu aufgelösten Szenario |
| `scripts/bib_zusammenfuehren.py` | weitere BibTeX-Dateien für `literatur.bib` vorbereiten: Doppelte über DOI oder Titel, vorhandene Fassung gewinnt, ohne Abstract; neue Einträge in eine Arbeitsdatei außerhalb von `literatur.bib`, Übernahme erst nach Prüfung am Original; Biblatex-Felder und „Vorname Name“ werden umgestellt | `python3 scripts/bib_zusammenfuehren.py a.bib b.bib [--ohne kennung] --schreiben arbeit.bib` | [README](../README.md) |
| `scripts/textliste.py` | Bestandsaufnahme der Texte für Menschen im Code (Python, JS, HTML, JSON) als CSV für das Sprachmodul in 1.1; ändert nichts | `python3 scripts/textliste.py --csv docs/i18n/textliste.csv` | [Sprachmodul-Plan](i18n/sprachmodul-plan.md) |
| `scripts/entscheider_zuordnen.py` | Stufe 1: Entscheidungsvermerke in versionierten Dateien außerhalb von legacy/ lesend sammeln; Rollen, Entscheidungen, unklare und erzeugte Stellen unterscheiden, Vorschläge für creu/ammo mit Satzkontext als neue CSV schreiben. Keine Quellenänderung; bestehende CSV wird nicht überschrieben. Stufe 2 mit `--anwenden <tabelle>` folgt erst nach Durchsicht durch creu und ist noch nicht implementiert. | `python3 -B scripts/entscheider_zuordnen.py --csv docs/intern/entscheider-zuordnung-2026-12-23.csv`; Selbsttest: `python3 -B scripts/entscheider_zuordnen.py --selbsttest` | Auftrag von creu vom 23.12.2026, Stufe 1 |
| `scripts/meldungscodes.py` | Aktuelle Meldungscodes und ausdrücklich übergebene Parameter im Python-Quellcode direkt gegen die deutschen und englischen Sprachkataloge prüfen | `python3 scripts/meldungscodes.py --check` | [Sprachprüfung](i18n/README.md#prüfungen) |
| `scripts/meldungsliste.py` | Bestandsaufnahme der Meldungen in Server und Kern (AST: Verwendung, Vorlage mit Platzhaltern, Funktion) als CSV; mit `--daten` Zählung der Vorlagen im gespeicherten Altbestand (nur Zählungen und JSON-Pfade, ohne Protokoll und Zugangsdaten); ändert nichts | `python3 scripts/meldungsliste.py --csv docs/i18n/meldungsliste.csv --daten "$KC_DATEN"` | [Bogen Meldungen](i18n/sprachmodul-2-meldungen.md) |
| `scripts/sprachmodul_schicht4.py` | Übernimmt Schlüssel und deutsche Texte der Schicht 4 (Wertelisten) aus dem geprüften Bogen nach `web/klimacheck_web/i18n/de.json`; `--check` meldet Abweichungen (läuft im Test `test_sprachmodul`) | `python3 scripts/sprachmodul_schicht4.py --write` | [Bogen Schicht 4](i18n/sprachmodul-1-wertelisten.md) |
| `scripts/codeliste.py` | Bestandsaufnahme der Codes aus 1.0 (Schlüssel in JSON-Daten und Schlüssel-Literale im Python-Code) als CSV zur Durchsicht für englische Codes in 1.1; ändert nichts. Bestandsaufnahme Stand 22.11.2026 (ADR 0005), kein Teil der laufenden Doku-Skripte; eine vorhandene CSV wird nur mit `--ersetzen` überschrieben, sonst Abbruch | `python3 scripts/codeliste.py --daten "$KC_DATEN" --csv <neue Datei>.csv` (vorhandene Datei nur mit `--ersetzen`) | [ADR 0005](adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md) |
| `scripts/lernpfad_mikroklima_bilder.py` | Zeichnet die deutschen und englischen Fachdiagramme für „Mikroklima auf der Spur“ | `python3 scripts/lernpfad_mikroklima_bilder.py` (Matplotlib) | [Lernpfad](web/de/unterrichtsprofile.md#mikroklima-auf-der-spur) |
| `scripts/direktanteil_pruefen.py` | Direktanteil B/(B + D) je Klasse aus einer TRY-Datei prüfen (Klassen wie `hostrada.direktanteil_tabelle`): Kreuzvalidierung gerade gegen ungerade Tage für die Auflösungen konstant, Monat, `n` und `n_sonnenhoehe`, je energiegewichtet (ΣB/ΣG) und ungewichtet (Mittel B/G), RMSE und Bias der Diffusstrahlung, Summenprobe Σ G·(1 − f) gegen ΣD und Klassentabelle (Stunden, beide Mittel, Streuung); nur lesen | `.venv/bin/python -B scripts/direktanteil_pruefen.py --try $KC_DATEN/gemeinsam/klima/try/<kachel>/TRY2015_<kachel>_Jahr.dat [--json]` | [Antriebswege 8.2](palm/antrieb-wege.md#82-reihe-aus-hostrada), [Eigene Physik](palm/eigene-physik.md) |
| `scripts/literatur.py` | `literatur.md` aus `literatur.bib` erzeugen | `python3 scripts/literatur.py --write` | [README](../README.md), Dokumentation pflegen |
| `scripts/palm_literatur_katalog.py` | PALM-Veröffentlichungen 2016–2026 über öffentliche Metadatenquellen recherchieren; geprüften Arbeitskatalog samt Abruflücken reproduzieren; schreibt ausschließlich die beiden Katalogdateien in `docs/intern/`, keine Übernahme nach `literatur.bib` | `python3 -B scripts/palm_literatur_katalog.py --pruefen`; `--selbsttest`; `--abfragen --seitenlimit 1`; `--rendern` | Arbeitskatalog in `docs/intern/palm-literatur-2016-2026.md` (intern) |
| `scripts/pruefe_dokumentation.py` | Kennungen, Literatur und Verweise prüfen | `python3 scripts/pruefe_dokumentation.py` | ebd. |
| `scripts/pruefe_aktualitaet.py` | Aktualität von Hilfe und Dokumentation prüfen (A1 i-Knöpfe, A2 Feldtexte, A3 Knöpfe in der Anleitung, A4 gebaute Hilfeseiten, A5 Verweise in gültigen Dokumenten, A6 überholte Aussagen, A7 unbenutzte Katalogtexte); bekannte Befunde in `scripts/altlasten.json`, neue und erledigte sind rot; läuft auch aus `pruefe_dokumentation.py` und der Websuite; `--schreiben` nur mit Freigabe von creu | `python3 scripts/pruefe_aktualitaet.py [--liste]` | ebd. |
| `scripts/protokolle_sichern.py` | KI-Sitzungsprotokolle (Codex, Claude Code, Antigravity, exportierte `codex-session-*.md`/`agy_export*.md`) sichern und nach Projekt ordnen: KlimaCheck nach `~/dev/ai-logs/klimacheck`, übrige nach `~/dev/ai-logs/others/<Projektordner>`; kopiert nur, löscht und überschreibt nie, `MANIFEST.tsv` mit SHA-256 | `python3 scripts/protokolle_sichern.py --trocken`, dann ohne `--trocken` | Nachvollziehbarkeit der Entwicklung |
| `web/hilfe_bauen.py` | Nutzer-, Admin- und Datenschutzhilfe aus den Repository-Quellen vollständig im Speicher erzeugen; Quelländerungen während der Erzeugung vor dem Schreiben zurückweisen, unveränderte Ausgaben erhalten; `--pruefen` vergleicht ohne Schreiben (Codebeleg: `web/hilfe_bauen.py:390–468`) | `python3 web/hilfe_bauen.py`; `python3 web/hilfe_bauen.py --pruefen` | [web/README.md](../web/README.md#webhilfe-bauen-und-prüfen) |
| `web/klimacheck_web/sprachmodul.py` | Sprachmodul (1.1): Texte nach Schlüssel aus `i18n/<sprache>.json`, Rückfall Deutsch, Grammatik der Platzhalter (Modul) | Prüfung: `python3 -m unittest web.tests.test_sprachmodul` | [Sprachmodul-Plan](i18n/sprachmodul-plan.md) |
| `web/klimacheck_web/wertelisten.py` | Sprachabhängige Titel für stabile Codes in Materiallisten, Werkzeugen, Profilrechten und Auswertungen (Modul) | Prüfung: `python3 -m unittest web.tests.test_sprachmodul` | [Bogen Schicht 4](i18n/sprachmodul-1-wertelisten.md) |
| `web/klimacheck_web/profile.py` | Unterrichtsprofile: JSON-Prüfung, Darstellung, Auswahl, Webrechte und Admin-Anmeldung (Modul; keine eigene Physik) | **Admin** in der Menüleiste; Prüfung: `python3 -m unittest discover -s web/tests -p test_profile.py`, `node web/tests/test_profile_ui.js` | [Unterrichtsprofile](web/de/unterrichtsprofile.md) |
| `web/klimacheck_web/unterricht.py` | Lernschritte eines Kurs-Lernpfads gegen dieselben Profil- und Projektregeln wie die Oberfläche prüfen (Modul) | **Admin** → Unterricht vorbereiten; Prüfung: `python3 -m unittest web.tests.test_profile` | [Unterrichtsprofile](web/de/unterrichtsprofile.md#unterricht-vorbereiten) |
| `web/klimacheck_web/beobachtungen.py` | Projektbezogene Praktikumsbeobachtungen (CSV) prüfen, ablegen und an gespeicherten PALM-Zellen (tsurf, ta2m) mit Zeitabstand vergleichen (Modul) | Oberfläche: **Beobachtungen**; Prüfung: `python3 -m unittest web.tests.test_beobachtungen` | [Unterrichtsprofile](web/de/unterrichtsprofile.md#mikroklima-auf-der-spur) |
| `web/klimacheck_web/benutzer.py` | Zugangsdatei (`KC_BENUTZER`) im Zugangsmodell 3: Lesen, atomares Schreiben, Ersteller- und Laufregister, Datenschutz-Kenntnisnahme; Startprüfung für `web/starten.sh` (fehlende Datei, Modell 1 oder 2: Abbruch mit Datei und Hinweis; bei Modell 2 mit Umstellbefehl). Das Tokenmodell 1 ist seit 13.12.2026 entfallen (Modul) | **Admin → Nutzerzugänge**; Prüfung: `python3 -m unittest web.tests.test_ohne_modell1 web.tests.test_zugaenge_regeln` |
| `web/klimacheck_web/zugaenge.py` | Zugangsmodell 3: Login und Passwort (scrypt), Projektleitung, Mitglieder, Teilen (`geteilt_mit`), Variantenauswahl im Übergang, `geteilte_laeufe`; Sichtbarkeits- und Schreibregeln für Varianten und Läufe, Sitzung, Adminaktionen (Modul; Nutzerdatei `version: 3`) | Prüfung: `cd web && python3 -B -m unittest tests.test_zugaenge`; mit FastAPI: `$KC_PYTHON -m unittest web.tests.test_zugaenge_web` | [Zugangsmodell 3](web/de/zugaenge.md) |
| `web/klimacheck_web/mitgliedschaft.py` | Umstellung Modell 2 → 3 (Nutzerverwaltung Schritt 3): Regeln des Modells 2 nur für den Vergleich, Umstellung mit entfallenden Einträgen ohne Katalogprojekt und Daten, Vergleich der sichtbaren Varianten und Läufe je Zugang vorher und nachher; Helfer für Modell-2-Dateien der Wartungsskripte (Modul) | Prüfung: `$KC_PYTHON -m unittest web.tests.test_mitgliedschaft` | Auftrag Nutzerverwaltung (internes Archiv) |
| `scripts/geheimnisse.py` | Sitzungsschlüssel erzeugen, Adminpasswort als scrypt-Hash in die Umgebungsdatei; sichert die alte Datei; `--wenn-fehlt` für den Installer (vorhandener Hash bleibt) | `python3 scripts/geheimnisse.py adminpasswort --schreiben`; `… sitzungsschluessel [--schreiben]` | [Schutz hinter dem Tunnel](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `scripts/umgebung_bereinigen.py` | Entfallene Zeilen `KC_PUBLIC_MODE` und `KC_ZUGANG` aus einer Umgebungsdatei entfernen (Umstellung Schritt A, 13.12.2026); ohne `--anwenden` nur Anzeige von Zeile und Name, nie Werte; mit `--anwenden` Sicherung `sicherungen/<UTC>-bereinigung/` daneben (30 Tage) mit gleichen Rechten, atomares Schreiben, SHA-256 vorher und nachher | `python3 scripts/umgebung_bereinigen.py ~/.config/klimacheck/umgebung.sh [--anwenden]` | [Entfallen seit 13.12.2026](web/de/netzbetrieb.md#entfallen-seit-13122026) |
| `scripts/profildatei_umstellen.py` | Unterrichtsprofildatei für Schritt B umstellen (13.12.2026): entfallenen Schlüssel `aktiv` entfernen oder eine fehlende Datei aus der Vorlage anlegen; ohne `--anwenden` nur Anzeige; mit `--anwenden` Sicherung `sicherungen/<UTC>-umstellung/` daneben (30 Tage) mit gleichen Rechten, atomares Schreiben, SHA-256 vorher und nachher; ohne DATEI gilt `KC_PROFILE`, sonst `$KC_DATEN/gemeinsam/unterrichtsprofile.json` | `python3 scripts/profildatei_umstellen.py [DATEI] [--anwenden]` | [Datei und Bedeutung](web/de/unterrichtsprofile.md#datei-und-bedeutung) |
| `scripts/sicherung.py` | Sicherungen mit personenbezogenen Daten: `sichern` (Kopien und SHA-256 in `sicherungen/` neben der ersten Datei), `bestand` (Alter und Größe, nie Inhalte), `einsammeln` (alte `*.vor-*`, `*.modell1-*`, `sicherung-*` in den Sicherungsort; ohne `--anwenden` nur Anzeige); Frist 30 Tage, gelöscht vom Löschlauf | `python3 scripts/sicherung.py sichern --anlass wartungsfenster DATEI …` | [Netzbetrieb](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `scripts/umgebung_bereitschaft.py` | Nur lesende Bereitschaftsprüfung einer Umgebungsdatei vor der Übernahme von Schritt A in den Betrieb: je Punkt `KC_PUBLIC_MODE`, `KC_ZUGANG`, `KC_HOST`, `KC_ADMIN_PASSWORT_HASH`, `KC_SITZUNG_SCHLUESSEL`, `KC_PALMRUN_OPTIONEN` (`-c` gleich `laufzeit.PALM_KONFIG` oder einer davon abgeleiteten Instanzkonfiguration) nur „ok“ oder „nicht ok“, nie Werte oder Zeilennummern; Rückgabe 0/1, 2 bei fehlender Datei oder Symlink; fehlt im systemweiten journald `MaxRetentionSec`, nur ein Hinweis (ohne sudo gelesen) | `python3 scripts/umgebung_bereitschaft.py ~/.config/klimacheck/umgebung.sh` | Auftrag Nutzerverwaltung, Betriebsumstellung (internes Archiv) |
| `scripts/zugang_passwort.py` | Passwort eines Zugangs am Rechner setzen, ohne Weboberfläche; beendet dessen Sitzungen | `$PY scripts/zugang_passwort.py <login>` (Zufallspasswort, einmal ausgegeben) oder `… <login> --eingeben` | [Zugangsmodell 3](web/de/zugaenge.md#verwaltung) |
| `scripts/betrieb_testspuren_entfernen.py` | Spuren der Testzugänge testzugang1/2 der Belag-Abnahme vom 12./13.12.2026 entfernen; ermittelt sie selbst (Zugänge, ihre Szenarien samt Maßnahmen, Bibliothekseinträge mit ihrem `autor` und „TEST Abnahme – nicht verwenden“); Sicherung mit SHA-256; Abbruch ohne Änderung bei Läufen der Testzugänge oder Materialverwendung außerhalb | `$PY scripts/betrieb_testspuren_entfernen.py --benutzer ~/.config/klimacheck/benutzer_profile.json --daten "$KC_DATEN" --jobs "$KC_JOBS" [--ausfuehren]` | [Materialeditor](../spec/materialeditor.md) |
| `scripts/zugaenge_nutzervorlage.py` | Zugangsdatei auf Nutzervorlage plus Abweichungen umstellen; vergleicht vorher die wirksamen Rechte jedes Zugangs und schreibt nur bei Gleichheit eine neue Datei; Ausgabe nur Anzahlen | `python3 scripts/zugaenge_nutzervorlage.py vergleichen --alt <zugangsdatei> --profile <profildatei>` oder `… migrieren --alt <zugangsdatei> --neu <zieldatei> --profile <profildatei>` | Betriebsumstellung (internes Archiv) |
| `scripts/betriebsdateien.py` | Baustein für `--betriebsdateien`: nennt laufende KlimaCheck-Webserver, deren Zugangs- oder Profildatei eine gegebene Datei ist (Auflösung wie im Server: `KC_BENUTZER`, `KC_PROFILE`, sonst die Vorgaben); liest nur `/proc` des eigenen Benutzers, gibt keine Werte aus | aus `rollen_zusammenlegen.py` und `mitgliedschaft_umstellen.py` | Auftrag Nutzerverwaltung (internes Archiv) |
| `scripts/rollen_zusammenlegen.py` | Profile zu den Rollen Primarstufe, Beteiligung, SuS, Lehrkraft und Forschung zusammenlegen (Entscheidung 14.12.2026); Darstellung und Lernpfad bleiben als Abweichung am Zugang, der Expertenmodus nur in Forschung; kein stiller Rechtezuwachs (bisherige Rechte bleiben als Abweichung); ohne Schalter Trockenlauf mit Änderungsliste (Rechte, Wechsel der Rechnungsvorgabe je Zugang); `--anwenden` nur mit deren SHA-256, sichert beide Dateien in `sicherungen/` (Frist 30 Tage); gemeinsame Profildatei und Betriebs-Zugangsdatei werden abgewiesen, außer mit `--betriebsdateien` (Wartungsfenster: nur ohne laufenden Server auf den Dateien und nur, wenn kein Zugang Rechte gewinnt oder verliert) | `python3 scripts/rollen_zusammenlegen.py --profile <KC_PROFILE-Kopie> --zugaenge <Zugangsdatei> --plan <neuer Ordner> [--entscheidung <login>=sus\|lehrkraft]`; Anwenden zusätzlich `--anwenden --freigabe <SHA-256>` | Auftrag Nutzerverwaltung (internes Archiv) |
| `scripts/stufen_umstellen.py` | Rollen und Profile auf die Stufen Einfach, Unterricht und Forschung umstellen (Teil 4a-C): mitgelieferte Rollen übernehmen höchste Stufe, Wechsel, Rechnung, Wetterlagen, Auswertungen und Expertenmodus aus der Vorlage; übrige Profile ohne Kurs mit Stufe Einfach oder Unterricht und fester LES bekommen `oberflaeche_standard`; Kurse werden nicht umgestellt, nur genannt, wenn sie fest LES rechnen; Profile und Zugänge mit „wahl“ ohne Rolle Forschung stehen einzeln in der Liste; die Zugangsdatei wird nur gelesen, die Liste nennt Zugänge mit gewonnenen oder verlorenen Fähigkeiten (LES, PALM-Expertenmodus, freies Wetter); ohne Schalter Trockenlauf; `--anwenden` nur mit dem SHA-256 der Liste, sichert die Profildatei in `sicherungen/`; gemeinsame Profildatei und Betriebs-Zugangsdatei wie bei `rollen_zusammenlegen.py` | `python3 scripts/stufen_umstellen.py --profile <KC_PROFILE-Kopie> --zugaenge <Zugangsdatei> --plan <neuer Ordner>`; Anwenden zusätzlich `--anwenden --freigabe <SHA-256>` | Auftrag 4a-C (creu 25.12.2026) |
| `scripts/varianten_umstellen.py` | Sicht der Mitglieder auf Varianten umstellen (Nutzerverwaltung Schritt 4, Teil 4b-1): nennt je Zugang (Konsole nur Kennung) und Projekt die Varianten heute und danach (Ist, eigene, freigegebene; vorhandene Auswahl gilt weiter; Gäste als Mitglied ebenso, Teil 4b-1b) und schlägt vor, genau die Varianten für ihr Projekt freizugeben, die sonst wegfielen; Datenwurzel nur gelesen, Rezepte, Läufe, Quellen und Eingaben samt Prüfsummen unverändert; ohne Schalter nur die Liste; `--anwenden` sichert die Zugangsdatei in `sicherungen/` und setzt nur die vorgeschlagenen Freigaben, ohne SHA-Freigabe (creu 26.12.2026); Betriebs-Zugangsdatei nur mit `--betriebsdateien` bei angehaltenem Server | `python3 scripts/varianten_umstellen.py --zugaenge <Zugangsdatei-Kopie> --daten <KC_DATEN> --plan <neuer Ordner>`; Umstellen zusätzlich `--anwenden` | Auftrag 4b-1 (creu 26.12.2026) |
| `scripts/projektkuerzel_vergeben.py` | Projektkürzel der Laufnamen `<kürzel>_<szenario>_<kennung>` (creu 29.12.2026) für Projekte mit `projekt.json`: `--setzen <projekt>=<kürzel>` (mehrfach) gilt vor allem, sonst bleibt ein vorhandenes Kürzel; Projekte der Altablage über `projekt.json` neben `paket.json`; `--titel` setzt den Titel mit; sonst der Vorschlag `<ersten 5 Buchstaben>_<n>`, eindeutig, in der Reihenfolge der Projektkennungen; ohne `--schreiben` nur die Liste. | `PYTHONPATH=core:web python3 scripts/projektkuerzel_vergeben.py`, Eintragen zusätzlich `--setzen <projekt>=<kürzel>`, `--titel <projekt>=<Titel>` und `--schreiben` | [Ablage](ablage.md) |
| `scripts/projekte_packen.py` | Veraltete Projekte (`_d`, creu 29.12.2026) gepackt aus dem System nehmen: je Projekt ein tar mit SHA-256 im Archiv, jede Datei am Ziel gegen den Projektordner geprüft, Eintrag in `verzeichnis.json`; ohne `--packen` nur Größe, freier Platz und verweisende Läufe. Überschreibt und löscht nichts, nennt den Löschbefehl für den Projektleiter. Zurück: `tar -xf <id>.tar -C <KC_DATEN>`. | `PYTHONPATH=core:web python3 scripts/projekte_packen.py <projekt> …`, Packen zusätzlich `--packen` | [Ablage](ablage.md) |
| `scripts/mitgliedschaft_umstellen.py` | Zugangsdatei auf Mitgliedschaft umstellen (Zugangsmodell 3, Nutzerverwaltung Schritt 3, Entscheidung 14.12.2026): Eigentum wird Projektleitung, Szenariofreigabe Mitgliedschaft mit der heutigen Variantenauswahl, Freigabe alle/Bereich wird `geteilt_mit`, Legacy ein normales Projekt; ohne Schalter Trockenlauf mit Änderungsliste (sichtbare Varianten und Läufe je Zugang vorher und nachher, Einträge ohne Katalogprojekt und ohne Daten entfallen); `--anwenden` nur mit deren SHA-256, sichert in `sicherungen/` (Frist 30 Tage); die Betriebs-Zugangsdatei wird abgewiesen, außer mit `--betriebsdateien` (Wartungsfenster: nur ohne laufenden Server auf der Datei und nur, wenn jeder Zugang dieselbe Sicht behält) | `python3 scripts/mitgliedschaft_umstellen.py --zugaenge <Zugangsdatei> --daten <KC_DATEN> [--jobs <KC_JOBS>] --plan <neuer Ordner> [--projektleitung <projekt>=<login>]`; Anwenden zusätzlich `--anwenden --freigabe <SHA-256>` | Auftrag Nutzerverwaltung (internes Archiv) |
| `web/klimacheck_web/besuche.py` | Persistente Besuchshistorie getrennt von Tokenkonfiguration und Profilrevision; Öffnen/Neuladen und letzter Kontakt, keine einzelnen Arbeitsschritte (Modul) | **Admin → Nutzerzugänge → Zuletzt gesehen / Besuchsverlauf**; Prüfung: `python3 -m unittest web.tests.test_besuche` | [Zuletzt gesehen](web/de/unterrichtsprofile.md#zuletzt-gesehen) |
| `web/klimacheck_web/neuigkeiten.py` | In-App-Neuigkeiten: getrennter Entwurf, ausdrückliche Veröffentlichung, atomare Datei mit Konfliktschutz; keine Lesestatistik oder E-Mails (Modul) | **Admin → Neuigkeiten**; Prüfung: `python3 -m unittest web.tests.test_neuigkeiten`, `node web/tests/test_neuigkeiten_ui.js` | [Betriebsanleitung](web/de/betriebsanleitung.md#neuigkeiten-nach-der-anmeldung) |

Die Dienst-/Installationsbefehle in dieser Tabelle sind Betreiberwerkzeuge.
Sie erlauben Agenten keine privilegierte Ausführung oder Rechteprobe; das
generelle Verbot steht in [AGENTS](../AGENTS.md#arbeitsweise).
Konsolidierter Einstieg und offene Diagnose: Arbeitsfortsetzung (internes Archiv).

Nach jeder Änderung an der Doku: `literatur.py --write`, `pruefe_dokumentation.py`, bei den
Anleitungen auch `hilfe_bauen.py`.

### Simulationen beim Transport pausieren

Im Terminal direkt am Linux-Laptop aus dem Repository ausführen:

```bash
bash scripts/laptop_schlafen.sh
```

Der Rechner geht in den Energiesparmodus. Bei erfolgreichem Aufwachen laufen
lokale PALM-Prozesse und die Warteschlange der Läufe automatisch weiter. Der
laufende Modellzustand bleibt im RAM und braucht Akku. Vor dem Einpacken
abwarten, bis das Gerät tatsächlich schläft. Läuft PALM auf einem separaten
Rechner, rechnet dieser beim Schlafen des Laptops weiter.

Das Skript setzt eine aktive lokale Sitzung voraus. Wenn Linux den
Energiesparmodus ablehnt, zeigt das Terminal die Fehlermeldung.

### Referenzausschnitt bis 50 × 50 m

`scripts/referenz_ausschneiden.py` erzeugt einen eigenständigen technischen Prüffall.
Die Vorgabe des Projektleiters ist höchstens 50 × 50 m; `--kante-m` erlaubt kleinere
Ausschnitte. Die Mitte bezieht sich auf `dynamik_ausdehnung`, sofern angegeben,
sonst auf das ganze Raster. Ausschnitt entlang der Modellachsen, ohne Skalierung;
die Kantenlänge wird auf volle vorhandene Rasterzellen abgerundet. Bei ungerader
Zellzahldifferenz liegt die Mitte eine halbe Zelle nach Modell-Nord/West.

Alle vom Standortleser unterstützten Rasterfelder, Materialsätze, die Drehung und absolute Geländehöhen bleiben
erhalten. Breite/Länge werden für die neue Südwestecke berechnet. Die bestehende
Baumauswahl berücksichtigt Parameterbaumkronen und einen pauschalen 15-m-Rand
für PALM-Baumpunkte; letzterer ist eine bestehende Auswahlregel, keine gemessene
Kronenweite. Quellprüfsummen vor und nach dem Lesen sichern gegen dabei erkannte
Änderungen. Die ursprünglichen Paketkopfdaten einschließlich vorhandener
Herkunfts-/Lizenzangaben stehen in `paket.json`; `HERKUNFT.md` beschreibt die
Verarbeitung, `MANIFEST.sha256` identifiziert die erzeugten Dateien.

Quelle und Ziel müssen getrennt liegen; bestehende Ziele und Ziele im
Code-Repository werden abgelehnt. Externe Pfade benötigen die konkrete Freigabe
nach `AGENTS.local.md`. Die Alternative `--legacy` verwendet die eingefrorene
synthetische Hofgeometrie über den vorhandenen Adapter, ohne Legacy zu ändern.

Das Werkzeug erzeugt keinen PALM-Fall und startet keine Simulation. Abgeschnittene
Gebäude und fehlende Umgebung begrenzen die Aussage auf technische Prüfungen.
Randpuffer, Antrieb, Initialisierung und kurze Simulationsdauer sind separat
festzulegen; die spätere Rechendomain kann durch Puffer größer als 50 × 50 m werden.
Kurze Rechenzeit ist damit noch nicht gemessen oder zugesichert.

## 6. Abgeschlossene Versuchsskripte (nur zum Nachvollziehen)

Sie rechnen feste Fälle mit festen Pfaden des Entwicklungsrechners und dokumentieren, wie die Befunde vom
10./11.11.2026 entstanden ([Verlauf](palm/stand-und-naechste-schritte.md)). Für neue Fragen
Batch oder Burntest verwenden. Die LES-Versuchsskripte (`vergleich_starten.sh`, `lauf12_starten.sh`,
`startzeit_test.sh`, `fpe_test.sh`, `isolieren.sh`) wurden am 14.11.2026 gelöscht. Ihre Befunde stehen in
der Methode; die Skripte liegen im git-Verlauf vor Commit `e33b5b0`.

| Werkzeug | Befund |
| --- | --- |
| `validation/palm/messreihe/messreihe.sh`, `nacht.sh`, `durchsatz.sh`, `faelle.py`, `auswerten.py` | Laufzeit, Skalierung, Streuung im Oberflächenmodus |

### Vorgelagertes Fallrezept

`validation/palm/les_tag/fall_bauen.py` verwendet für Web, Batch und direkte
Aufrufe denselben [Vertrag](../spec/fallrezept.md). Rezepte und Eingabekopien
liegen im Jobordner, nie im Code-Repository. Reine Vorbereitung, ohne PALM-Eingaben
oder Simulation (Platzhalterpfade durch eigene Datenpfade ersetzen):

```bash
.venv/bin/python -B validation/palm/les_tag/fall_bauen.py --paket /daten/mein_paket --jobs /daten/JOBS --fall kc_mein_test --von 12 --bis 13 --zweck Referenzvergleich --lauf-tag referenz --nur-rezept
```

Eigene PALM-Forschungsparameter lassen sich bei der Vorbereitung als JSON-Objekt
mit `--palm-parameter DATEI` übergeben. Beispielsweise setzt
`{"dz_m": 2, "output_interval_s": 900}` die bodennahe Vertikalauflösung auf
2 m und das Ausgabeintervall auf 15 Minuten. Der Parameterumfang steht im
[Fallrezept](../spec/fallrezept.md#palm-parameter-für-forschungsläufe).

Der anschließende Bau benötigt nur das Rezept und startet keine Simulation.

```bash
.venv/bin/python -B validation/palm/les_tag/fall_bauen.py --rezept /daten/JOBS/kc_mein_test/kc_mein_test_rezept.json
```

Zusätzliche Parameterüberschreibungen sind beim Rezeptaufruf ausgeschlossen.
Web-/Batchbefehle übergeben zusätzlich `--rezept-sha256 HASH`, um den beim
Vorbereiten vereinbarten Stand festzuhalten. Andere Einstellungen erfordern eine
neue Vorbereitung mit neuer Fallkennung. Unbekannte Felder/Versionen und geänderte
Eingaben sind Fehler vor dem Modellbau; ein vorhandener gebauter Fall wird nicht
überschrieben. Die vorhandenen Einzelargumente bleiben als Entwurfseingang erhalten.

## 7. Methodenbericht

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `docs/methodenbericht/scripts/berichte_bauen.py` | Beide Methoden-PDFs aus abgeglichenen Quellen bauen und Quellbezug sowie PDF-Prüfsummen prüfen | `python3 docs/methodenbericht/scripts/berichte_bauen.py`, `python3 docs/methodenbericht/scripts/berichte_bauen.py --check` | [Berichtsbau](methodenbericht/README.md#berichtsfassungen-und-pdf-bau) |
| `docs/methodenbericht/scripts/extract_evidence.py` | Kennzahlen aus archivierten PALM-Läufen auslesen | `python3 docs/methodenbericht/scripts/extract_evidence.py --help` | [Reproduktion](methodenbericht/README.md#reproduktion) |
| `docs/methodenbericht/scripts/pruefe_r4.py` | UTCI-Stichprobe aus den Steinmühle-Archiven, Kartenwert und GeoTIFF prüfen | `python3 docs/methodenbericht/scripts/pruefe_r4.py --help` | [R4-Stichprobe](methodenbericht/README.md#r4-stichprobe) |
| `docs/methodenbericht/scripts/plot_figures.py` | Abbildungen für den Bericht erzeugen | `python3 docs/methodenbericht/scripts/plot_figures.py --help` | [Reproduktion](methodenbericht/README.md#reproduktion) |
| `docs/methodenbericht/scripts/lernpaar_packen.py` | Kompakte, prüfsummengestützte Ausgabe der beiden archivierten Steinmühle-Fälle für den Lernpfad | `python3 docs/methodenbericht/scripts/lernpaar_packen.py --help` | [Lernpaar](methodenbericht/README.md#lernpaar) |
| `web/klimacheck_web/lernpfade.py` | Vorlagen, DE/EN-Texte und feste Oberflächen-Fallpaare prüfen | Admin → Lernpfade | [Eigenständige Lernpfade](web/de/unterrichtsprofile.md#eigenständige-lernpfade) |

## 8. Gezielte Prüfung der Befundbereinigung

Das folgende Rezept prüft Wetterzuschnitt, Bodenstart, Kronenraster,
Komfortrechnung, Messvergleich, Berichte und Export mit synthetischen Daten.
Es startet weder PALM noch PALM-meteo. `KC_PALM_CSD` muss auf den für die
Baumtests verfügbaren und freigegebenen PALM-Baumgenerator zeigen. Als Python
dient `KC_PYTHON`, ohne diese Vorgabe die Projektumgebung `.venv`.
Ein beschreibbarer Numba-Cache verhindert Schreibversuche in die gegebenenfalls
nur lesbare Python-Umgebung.

```bash
pruef_tmp=$(mktemp -d)
KC_DATEN="$pruef_tmp/daten" KC_JOBS="$pruef_tmp/jobs" \
NUMBA_CACHE_DIR="$pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH=validation/palm/les_tag:core:web:site/gemeinsam/scripts:site/gemeinsam/tests:web/tests:core/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  test_komfort test_datenbezug test_run_report test_beobachtungen \
  test_erfassung test_web.Ergebnis test_web.Export test_pruefbefunde_teil3 \
  test_hostrada test_ergebnisse_zuschnitt test_kronenvolumen test_vegetation \
  test_materialherkunft test_materialdatenbank test_materialwerte_im_code \
  test_ablegen test_bericht test_fall_bauen \
  test_pruefbefunde_treiber.LaubUeberDach test_batch
node web/tests/test_fallrezept_ui.js
```

Das ist eine gezielte Komponenten- und Integrationsprüfung. Die vollständige
Installationsprüfung bleibt `bash install/pruefen.sh`; sie liest die
eingerichtete Umgebung und die dort angegebenen Datenpfade. Ein bestandener
Test mit synthetischen Daten belegt keinen PALM-Referenzlauf und keine
Bereitstellung im Betrieb.

## 9. Ausgabezyklen nach fehlgeschlagener Formatwandlung prüfen

Dieses Rezept prüft T-FORT-01 mit synthetischen NetCDF-Dateien: native,
klassische und gemischte Formate, ungeschriebene Zeitslots, einen absichtlich
abgebrochenen Zuschnitt, Karten, 3D-Schnitte und gespeicherte Laufberichte.
Bekannte lineare Felder und Zeitgrenzen sind die Vergleichsgrundlage.
Prüfsummen prüfen, dass das Lesen die Eingabedateien nicht verändert.
Die bestehenden Ergebnis-, Export-, Messvergleichs- und Schnittprüfungen
laufen mit. Es werden weder PALM noch Dienste gestartet oder Betriebsdaten
verwendet.

```bash
zyklus_pruef_tmp=$(mktemp -d)
KC_UMGEBUNG="$zyklus_pruef_tmp/keine-umgebung.sh" \
KC_DATEN="$zyklus_pruef_tmp/daten" KC_JOBS="$zyklus_pruef_tmp/jobs" \
KC_PALM_ARBEIT="$zyklus_pruef_tmp/palm" NUMBA_CACHE_DIR="$zyklus_pruef_tmp/numba" \
KC_TEST_OHNE_THREADS=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:web/tests:core/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  test_ergebnisse_zuschnitt test_zuschnitt test_palmteile test_web.Befehle \
  test_web.Ergebnis test_web.Export \
  test_web.Gelaende.test_netcdf_zugriffe_nacheinander \
  test_beobachtungen test_run_report test_schnitte
```

Ohne `KC_TEST_OHNE_THREADS=1` endeten die vier HTTP-Tests in
`test_schnitte.SchnittAPI` am 30.12.2026 am Fünf-Sekunden-Zeitlimit der
ASGI-Testhilfe, auch mit dem unveränderten alten Ergebnisleser. Das ist
die bereits dokumentierte Grenze des lokalen AnyIO-Threadpools dieser
Testumgebung. Die vorhandene Testoption führt nur im Testprozess die
Endpunkte synchron aus; damit bestanden die vier Tests erneut. Das Rezept
verwendet diese ausdrücklich gekennzeichnete Testbedingung. Es verändert
keinen Anwendungs- oder Servercode und ersetzt keine Browserabnahme.
Der tatsächliche Prüfstand steht in
[STATE](../STATE.md#korrektur-t-fort-01-ausgabezyklen-30122026).

## 10. Neuinstallation bis zum ersten Projekt prüfen

Der isolierte Ablauf legt leere Zugangs- und Profildateien an, startet die
Anwendung im Testprozess und prüft Projektanlage, Projektleitung,
Mitgliedschaft, Anmeldung, Ist-Zustand und eigene Szenarien. HOME, Daten,
Jobs und Zugänge sind künstlich. Es werden weder PALM noch Dienste gestartet.

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:web/tests \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest install.tests.test_neuinstallation
```

Die Neuinstallationsanfragen verwenden die getaktete Variante der vorhandenen
ASGI-Testhilfe. Hier konnte eine bereits ausgeführte Threadfunktion ihre
Rückgabe ohne weitere Ereignisse nicht rechtzeitig an die Testschleife liefern.
Der Takt hält nur diese Schleife aktiv. Endpunkte, tatsächliche Workerthreads,
Middleware und Zugangsprüfung bleiben erhalten; die bestehende Frist von
fünf Sekunden wird nicht verlängert. Zwei Gegenproben belegen den echten
Threadwechsel und den weiterhin wirksamen Abbruch eines hängenden Endpunkts.
Das ersetzt keine Betriebssysteminstallation, reale PALM-Rechnung oder
vollständige Browserabnahme.

## 11. Materialabschluss und Anleitung 6 prüfen

Vom Repository-Stamm aus: Sprachkataloge, Hilfebau, Materialerklärungen,
Planablage und Umprojektion, gespeicherte Kartierung sowie abgeleitete
Sonnenwerte mit künstlichen Daten prüfen. Die API-Prüfung verwendet echte
Endpunkte und Threads. `KC_PYTHON` kann auf eine bereits eingerichtete
KlimaCheck-venv zeigen; ohne Angabe gilt `.venv/bin/python`. Der eigene
Numba-Cache erlaubt die Prüfung auch mit einer nur lesbaren Python-Umgebung.

```bash
hilfe_pruef_tmp=$(mktemp -d)
NUMBA_CACHE_DIR="$hilfe_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PWD/core:$PWD/web" \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  web.tests.test_sprachmodul web.tests.test_hilfebau web.tests.test_kopfzeile \
  core.tests.test_materialhilfe web.tests.test_plan \
  web.tests.test_zugaenge_web.Zugangsmodell.test_leerprojekt_ist_privat_und_kann_kartiert_werden \
  web.tests.test_web.Ergebnis web.tests.test_web.Groessenkatalog \
  web.tests.test_ergebnisse_zuschnitt
node web/tests/test_belag_eigene_ui.js
node web/tests/test_fallrezept_ui.js
node web/tests/test_hilfeknopf_ui.js
```

Danach die Literaturansicht und Hilfeseiten bauen und deren Stand prüfen:

```bash
python3 scripts/literatur.py --write
python3 web/hilfe_bauen.py
python3 scripts/pruefe_dokumentation.py
```

Der Umfang umfasst keine Browser- oder QGIS-Bedienprüfung, keinen Liveabruf
eines Luftbilddienstes und keinen PALM-Lauf. Den jeweiligen Quellstand und
das Ergebnis hält [STATE](../STATE.md) fest.

## 12. Standortdarstellung und Bodenprofile prüfen

Die Auswahl prüft die allgemeinen Aussagen von Anleitung 4 zu Materialfarben,
Bodenklassen, ihrer Speicherung und der Umgebungsübersicht. Ein gespeichertes
synthetisches Standortpaket und dessen Szenario werden mit neuen Speichern
erneut gelesen; Standardbodenwahl, Belagwechsel und Rückkehr zur Belagsvorgabe
werden bis zu den PALM-Eingabefeldern geprüft. Die JavaScript-Programme führen
die tatsächlichen Karten- und Editorfunktionen mit aufgezeichnetem DOM und
Canvas aus. Das ist keine Browserabnahme oder Prüfung der OpenData-Quellen.

Vom Repository-Stamm aus, mit `KC_PYTHON` wie im vorherigen Rezept:

```bash
standort_pruef_tmp=$(mktemp -d)
KC_UMGEBUNG="$standort_pruef_tmp/keine-umgebung.sh" \
KC_DATEN="$standort_pruef_tmp/daten" KC_JOBS="$standort_pruef_tmp/jobs" \
KC_PALM_ARBEIT="$standort_pruef_tmp/palm" KC_PROTOKOLL="$standort_pruef_tmp/web.jsonl" \
NUMBA_CACHE_DIR="$standort_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1 \
PYTHONPATH="$PWD/core:$PWD/web" \
"${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
  web.tests.test_sprachmodul web.tests.test_hilfebau \
  web.tests.test_materialfarben web.tests.test_web.Ablage \
  core.tests.test_palm_treiber core.tests.test_szenario core.tests.test_materialprofile
node web/tests/test_kartenwerte_ui.js
node web/tests/test_materialeditor_ui.js
node web/tests/test_belag_eigene_ui.js
```

Literatur-, Hilfebau- und Dokumentationsprüfung folgen wie im vorherigen Rezept.

## 13. Wetterhilfe und Zeitreihenvorschau prüfen

Die Auswahl prüft Anleitung 7 mit künstlichen Stundenreihen und TRY-Dateien:
Upload, Herkunft, Kalender, Tags, eingefrorene Fallkopie, Strahlungsübergabe
und Windbehandlung. Eine neue Speicherprüfung baut einen Oberflächenfall
mit angehobenem Wind und liest danach Reihe, Tagesvorschau und Kalender
mit einem neuen Speicher. Sie vergleicht auch die Originaldateien byteweise.
Die JavaScript-Programme prüfen tatsächliche Oberflächenfunktionen mit
aufgezeichnetem DOM und Canvas, einschließlich beider Vorschauübersetzungen.

Die binären Uploadanfragen verwenden wie die übrigen API-Prüfungen einen
kurzen Takt für die Testschleife. Threads, Endpunkte, Binärkörper und das
bisherige Zeitlimit von 120 Sekunden bleiben erhalten. Ein erster Aufruf
ohne Takt wurde nach 45 Sekunden ohne Ergebnis beendet; mit Takt wird
derselbe Uploadweg geprüft. Der zusätzliche Zuordnungstest ergänzt Angaben
über die API, lädt mit einem neuen Speicher, speichert das Fallrezept und
baut PALM-Eingaben. Auch eine eigene Station aus einer anderen Zelle bleibt
als Antrieb verwendbar. Die Programme ersetzen keine Browserabnahme.
Umfang und Ergebnisse führt [STATE](../STATE.md).

Vom Repository-Stamm aus, mit `KC_PYTHON` wie in Rezept 11:

```bash
(
  wetter_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$wetter_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$wetter_pruef_tmp/daten" KC_JOBS="$wetter_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$wetter_pruef_tmp/palm" KC_PROTOKOLL="$wetter_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$wetter_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web:$PWD/validation/palm/les_tag"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    web.tests.test_sprachmodul web.tests.test_hilfebau web.tests.test_reihen_import \
    core.tests.test_antrieb core.tests.test_strahlung_begrenzung core.tests.test_reihe_tags \
    core.tests.test_lage web.tests.test_web.Projektablage.test_messreihen \
    web.tests.test_profile.ProfilAPI.test_messreihe_zuordnen_mit_recht_wetter_bearbeiten \
    test_fall_bauen.GemessenerAntrieb.test_zuordnung_pflicht_und_standortfremd \
    test_fall_bauen.GemessenerAntrieb.test_standortfremd_nur_eigene_messreihen
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest discover \
    -s site/gemeinsam/tests -p test_reihe_bauen.py
  node web/tests/test_reihe_hochladen_ui.js
  node web/tests/test_reihezuordnung_ui.js
  node web/tests/test_fallrezept_ui.js
)
```

Danach Literaturabgleich, Dokumentationsprüfung und Hilfebau wie in AGENTS.md.
Es werden weder Dienste noch PALM gestartet; die Datenpfade sind temporär.

## 14. Fallvorbereitung, Standardfälle und erzeugte Eingaben prüfen

Die Auswahl prüft den Teilabgleich von Anleitung 8: Standardfälle und
Ausgabeumfang, Rezeptvertrag, Laufkennung und Löserwahl sowie die
zugehörigen Sprach- und Hilfetexte. Der zusätzliche API-Test speichert
einen Standardfall, baut dessen Eingaben ohne Start und lädt das Rezept
mit einem neuen Speicher. Rezeptdatei und Prüfsumme bleiben erhalten;
die erzeugte PALM-Eingabeübersicht kommt getrennt hinzu und wird gegen
die geschriebene Namelist geprüft. Das Komponentenprogramm prüft auch
die beiden Löserbeschriftungen und Standardfallhilfen beim Sprachwechsel.

Vom Repository-Stamm aus, mit `KC_PYTHON` wie in Rezept 11:

```bash
(
  vorbereitung_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$vorbereitung_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$vorbereitung_pruef_tmp/daten" KC_JOBS="$vorbereitung_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$vorbereitung_pruef_tmp/palm" KC_PROTOKOLL="$vorbereitung_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$vorbereitung_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    web.tests.test_sprachmodul web.tests.test_hilfebau \
    core.tests.test_standardfaelle core.tests.test_palm_ausgabe core.tests.test_fallrezept.Fallrezept \
    web.tests.test_web.Laufnamen web.tests.test_web.Druckloeser \
    web.tests.test_profile.ProfilAPI.test_palm_forschungsparameter_aus_webformular \
    web.tests.test_profile.ProfilAPI.test_ausgabeabstand_ohne_expertenfreigabe \
    web.tests.test_profile.ProfilAPI.test_rezept_mit_mittelung_gleich_abstand_ohne_expertenmodus \
    web.tests.test_profile.ProfilAPI.test_standardfall_im_unterricht \
    web.tests.test_profile.ProfilAPI.test_standardfall_rezept_und_erzeugte_eingaben_nach_neuladen \
    web.tests.test_profile.ProfilAPI.test_rans_nur_aus_forschungsformular_und_bau_desselben_rezepts \
    web.tests.test_profile.ProfilAPI.test_rezept_vor_bau_anzeigen_download_und_projektgrenze
  node web/tests/test_fallrezept_ui.js
)
```

Literaturabgleich, Dokumentationsprüfung und Hilfebau folgen wie in AGENTS.md.
Der Umfang umfasst keine PALM-Rechnung oder neue Browserabnahme.

## 15. Hilfeabschnitte 8 bis 13 und OpenData prüfen

Diese Auswahl gehört zum beschreibenden Abgleich vom 31.12.2026 auf Basis
`b5f4d0e` plus Arbeitsstand. Sie prüft Rechenvorgaben, Initialisierung,
Puffer und Gitter, Warteschlange und Fortsetzung, Ergebnisleser,
Schnitte, Modell-/Ergebnisexport, Berichte, Protokollmeldungen sowie
OpenData-Import und Kartierung. Es werden temporäre Daten verwendet.
Warteschlangen- und Restarttests ersetzen PALM und seine Werkzeuge durch
Testprogramme. Das ist kein Nachweis einer PALM-Rechnung oder einer
Live-Abnahme von Geodiensten.

Vom Repository-Stamm aus, mit `KC_PYTHON` wie in Rezept 11:

```bash
(
  set -e
  resthilfe_pruef_tmp=$(mktemp -d)
  export KC_UMGEBUNG="$resthilfe_pruef_tmp/keine-umgebung.sh"
  export KC_DATEN="$resthilfe_pruef_tmp/daten" KC_JOBS="$resthilfe_pruef_tmp/jobs"
  export KC_PALM_ARBEIT="$resthilfe_pruef_tmp/palm" KC_PROTOKOLL="$resthilfe_pruef_tmp/web.jsonl"
  export NUMBA_CACHE_DIR="$resthilfe_pruef_tmp/numba" PYTHONDONTWRITEBYTECODE=1
  export PYTHONPATH="$PWD/core:$PWD/web:$PWD/validation/palm/les_tag"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    core.tests.test_domain core.tests.test_boden core.tests.test_antrieb \
    core.tests.test_fallrezept core.tests.test_ressourcen \
    web.tests.test_windregel.Pufferart test_fall_bauen.WindregelB1 \
    core.tests.test_modellexport core.tests.test_zuschnitt \
    web.tests.test_pipeline web.tests.test_batch web.tests.test_palmteile \
    web.tests.test_schnitte web.tests.test_ergebnisse_zuschnitt \
    web.tests.test_web.Ergebnis web.tests.test_web.Export \
    web.tests.test_web.ExportFlaecheAusserhalb web.tests.test_web.ExportGespeicherterRaumbezug \
    web.tests.test_run_report web.tests.test_bericht web.tests.test_laufmappe \
    web.tests.test_laufnotiz web.tests.test_opendata web.tests.test_opendata_stammzelle \
    web.tests.test_profile.ProfilAPI.test_dom_kronenkreis_vorschau_und_uebernahme \
    web.tests.test_profile.ProfilAPI.test_laufzeitmeldungen_aus_start_log_und_lieferung \
    web.tests.test_profile.ProfilAPI.test_modellexport_aus_snapshot_ohne_aktuelles_projekt \
    web.tests.test_profile.ProfilAPI.test_wartegruende_und_startfehler_ueber_api \
    web.tests.test_profile.ProfilAPI.test_rans_nur_aus_forschungsformular_und_bau_desselben_rezepts \
    web.tests.test_profile.ProfilAPI.test_rezept_vor_bau_anzeigen_download_und_projektgrenze \
    web.tests.test_sprachmodul web.tests.test_hilfebau
  for resthilfe_modul in test_land_he.py test_land_nrw.py test_standortpaket.py test_importe_teil3.py; do
    "${KC_PYTHON:-.venv/bin/python}" -B -m unittest discover \
      -s site/gemeinsam/tests -p "$resthilfe_modul"
  done
  node web/tests/test_laufknoepfe_ui.js
  node web/tests/test_schnitte_ui.js
  node web/tests/test_kartenwerte_ui.js
  node web/tests/test_fallrezept_ui.js
)
```

Literaturabgleich, Dokumentationsprüfung und Hilfebau folgen wie in AGENTS.md.
Der Hilfebau muss für Tests des gebauten Sprachstands aktuell sein.

Beim ersten Ergebnisprüflauf war die Erwartung von
`SingleRunReport.test_teil4a_winddamp_verschieden_bei_zwei_les` noch auf
„Randwind dämpfen“ statt des vorhandenen Startwind-Texts gestellt. Nach
ausdrücklicher Freigabe ist die Erwartung korrigiert und prüft jetzt die
Startwind-Bezeichnung in beiden Sprachen und im Vergleichsbericht. Die
Pufferprüfungen kontrollieren auch das erzwungene winddamp beim gleichmäßigen
Puffer und dessen Übergabe an den Fallbau. Die zusätzliche Kennungsprüfung
setzt „Maximal verkleinert · 1“ mit „gleichmäßig, Faktor 1“ gleich und liest
die Parameter- und Ergebnisangabe aus. Der abschließende Prüfstand steht
in STATE.md. Die separate
Browserauswahl `web.tests.test_ergebnis_ui` konnte hier Sockets und benötigte
Unterprozesse nicht anlegen; sie ist kein Bestandteil des obigen
Komponentenrezepts und hat in dieser Umgebung keinen erfolgreichen Nachweis.

## 16. Schattendach prüfen

Das Rezept prüft die [Schattendachmaßnahme](palm/schattendach.md), ihre
Rasterwege, Paket-/Domain-/GeoPackage-Speicherung, PIDS-Geometrie und den
tatsächlichen API-Weg bis zum Eingabebau ohne PALM-Start. Es verwendet
künstliche Daten und temporäre Pfade. `KC_PYTHON` kann auf eine bestehende
venv zeigen. Die JavaScript-Prüfungen verwenden die tatsächlichen
Zeichenfunktionen und die Kartenablesung.

```bash
(
  schattendach_pruef_tmp=$(mktemp -d)
  trap 'rm -rf "$schattendach_pruef_tmp"' EXIT
  export PYTHONPATH="$PWD/core:$PWD/web"
  export KC_DATEN="$schattendach_pruef_tmp/daten" KC_JOBS="$schattendach_pruef_tmp/jobs"
  export KC_PROTOKOLL="$schattendach_pruef_tmp/web.jsonl" KC_BATCHES="$schattendach_pruef_tmp/batches"
  export NUMBA_CACHE_DIR="$schattendach_pruef_tmp/numba" MPLCONFIGDIR="$schattendach_pruef_tmp/mpl"
  "${KC_PYTHON:-.venv/bin/python}" -B -m unittest \
    core.tests.test_schattendach core.tests.test_szenario \
    core.tests.test_palm_treiber core.tests.test_paket_materialien \
    core.tests.test_modellexport core.tests.test_szenario_paket \
    core.tests.test_materialprofile core.tests.test_materialwerte_im_code \
    core.tests.test_referenz_export core.tests.test_domain core.tests.test_fft_vorschau \
    web.tests.test_profile.ProfilAPI.test_schattendach_speichern_neu_laden_und_fall_bauen \
    web.tests.test_sprachmodul web.tests.test_hilfebau \
    validation.palm.les_tag.test_fall_bauen
  node web/tests/test_schattendach_ui.js
  node web/tests/test_kartenwerte_ui.js
  node web/tests/test_profile_ui.js
  python3 scripts/meldungscodes.py --check
)
```

Der eigenständige Browserweg besteht aus
`web/tests/test_schattendach_browser.py` und
`web/tests/schattendach_browser.js`. Er benötigt erlaubte lokale Sockets,
Node, Playwright und Chrome/Chromium. Er zeichnet ein Dach auf der echten
Karte, lädt es erneut und entfernt es durch erneutes Zeichnen mit Höhe 0:

```bash
PYTHONPATH=core:web "${KC_PYTHON:-.venv/bin/python}" -B -m unittest web.tests.test_schattendach_browser
```

Ein verweigerter Socket- oder Browserstart ist kein bestandener Browsernachweis.
Der geprüfte Arbeitsstand und die ausgeführten Prüfungen stehen in STATE.md.
