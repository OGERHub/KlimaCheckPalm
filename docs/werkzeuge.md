# Werkzeuge – Übersicht mit Standardaufrufen

Stand 14.11.2026, Version 0.9.18. Zentrale Liste aller Skripte im Repository: wozu, wie aufrufen, wo dokumentiert.
Ein Test (`web/tests/test_web.py`, Klasse `Werkzeugliste`) prüft, dass jedes Skript hier steht und
jeder Pfad existiert.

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
| `install/02b_palm_parallel.sh` | KlimaCheck 0.2: paralleles NetCDF für PALM. Baut netcdf-fortran 4.5.4 gegen das parallele NetCDF-C von Ubuntu, prüft paralleles Schreiben mit zwei Prozessen, leitet `.palm.config.gfortran_parallel` aus der seriellen Konfiguration ab und übersetzt PALM damit; der serielle Build `gfortran_default` (0.1) bleibt. Teil von `install/installieren.sh`. Nötig für die PALM-Flächenausgabe ([ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md)) | `sudo apt install libnetcdf-mpi-dev libhdf5-mpi-dev`, dann `bash install/02b_palm_parallel.sh` | [Installation](../install/README.md) |
| `install/umgebung_ableiten.sh` | Zweite KlimaCheck-Instanz auf demselben Rechner (0.2 neben dem Betrieb 0.1): leitet aus der Umgebungsdatei eine eigene ab, mit eigener Warteschlange und eigenem Abarbeiter (`KC_BATCHES` unter `$KC_DATEN/<instanz>/`) und der PALM-Konfiguration dieses Repositorys in `KC_PALMRUN_OPTIONEN`; alles andere bleibt gemeinsam, Werte werden nicht ausgegeben | `bash install/umgebung_ableiten.sh`, dann `KC_UMGEBUNG=~/.config/klimacheck/umgebung-0.2.sh KC_PORT=18008 bash web/starten.sh` | [Installation](../install/README.md) |
| `install/03_palm_meteo.sh` | PALM-meteo mit KlimaCheck-Patch und venv | `bash install/03_palm_meteo.sh` | ebd. |
| `install/beispiel.py` | Synthetisches Testprojekt oder Kopie des KlimaCheck-Schulhofs anlegen | `python3 install/beispiel.py --help` | [Erstinstallation](../install/README.md#erstinstallation-auf-einem-einzelrechner) |
| `install/rauchtest.sh` | PALM-Fall und Bericht zum Beispielprojekt erzeugen | `bash install/pruefen.sh --rauchtest` | [Erstinstallation](../install/README.md#erstinstallation-auf-einem-einzelrechner) |
| `install/04_klimacheck.sh` | KlimaCheck-venv und Umgebungsdatei (auch bei vorhandenem PALM sinnvoll) | `bash install/04_klimacheck.sh` (`KC_KERNE=4` für weniger Kerne) | ebd. |
| `install/pruefen.sh` | Installation der eingerichteten Rolle prüfen. Mit `--installation` nur Komponenten und Grundordner prüfen; ohne Zusatz bei `gesamt` auch Datenmanifest und Tests. | `bash install/pruefen.sh` (bei `gesamt` mit `--rauchtest` zusätzlich Beispielprojekt neu rechnen und Bericht erzeugen) | ebd. |
| `install/knoten_starten.sh` | Eingerichteten Web- oder Rechenknoten starten. Lädt die lokale Umgebungsdatei und prüft die gemeinsame Ablage. | `bash install/knoten_starten.sh web` oder `bash install/knoten_starten.sh rechner` (optional `--einmal` am Rechenknoten) | ebd. |
| `install/konfiguration.py` | Gemeinsame Pfade prüfen und lokale Umgebungs-, PALM- und Dienstdateien einrichten | – (aus den Installationsskripten) | ebd. |
| `install/daten_packen.sh` | Datenordner (Projekte, Gemeinsames, Altablage, git-Verlauf) für einen anderen Rechner packen | `bash install/daten_packen.sh` | ebd. |
| `install/daten_umziehen.sh` | Datenordner `KC_DATEN` an einen neuen Ort verschieben und die Umgebungsdatei neu schreiben; bricht ab, wenn ein Batch läuft | `bash install/daten_umziehen.sh /datadisk/klimacheck_daten` | ebd., [Ablage](ablage.md) |
| `install/lib.sh` | gemeinsame Vorgaben der Installationsskripte (nicht direkt aufrufen) | – | ebd. |
| `scripts/venv_anlegen.sh` | nur die KlimaCheck-venv anlegen bzw. ergänzen | `bash scripts/venv_anlegen.sh --test` | [Softwarestand](../STATE.md#software) |

## 2. Standortdaten

Ein Einstieg für alle Standorte; der Standortordner enthält nur Daten und Konfiguration, `land` in
seiner `standort.json` wählt den Landesadapter ([site/README.md](../site/README.md)). Für Projekte ist
der Standortordner `<KC_DATEN>/projekte/<projekt>/eingaben`; dann gehen `laden`, `hof`, `modellkarte`
und `basis` über `site/projekt.sh` ([Ablage](ablage.md)).

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `site/standort.sh` | Daten laden, Hof eintragen, Materialkarte, Standortpaket exportieren | `site/standort.sh site/helios-autoimport info`, `… laden`, `… laden --mitte X Y --fenster 600`, `… hof`, `… export` (Projekte: `site/projekt.sh <projekt> laden`) | [site/README.md](../site/README.md) |
| `site/gemeinsam/scripts/land_nrw.py` | Landesadapter NRW: LoD2-Kacheln, ALKIS, OSM, optional Baumkataster | über `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--ohne-baeume`, `--force-lod2`) | ebd. |
| `site/gemeinsam/scripts/land_he.py` | Landesadapter Hessen: INSPIRE-WFS-Gebäude, ALKIS, OSM | über `site/standort.sh <ordner> laden` (`--nur-osm`, `--ohne-alkis`, `--force-lod2`) | [Steinmühle](../site/steinmuehle-autoimport/README.md) |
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
| `site/gemeinsam/scripts/envimet_import.py` | eigenes ENVI-met-Modell (INX) über die Parameterliste nach PALM-Größen übersetzen; meldet Lücken und Warnungen | `$PY site/gemeinsam/scripts/envimet_import.py pruefen <KC_DATEN>/projekte/<projekt>/eingaben/<modell>.inx <KC_DATEN>/gemeinsam/listen/<liste>.xlsx [weitere Listen] --bericht bericht.json` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/mof_laubstreu.py` | MOF-Laubstreu-Code in Standortpaket, drei PALM-Static-Driver und je drei ENVI-met-INX und Projekt-EDB für 5.9 und 6.0 übertragen. Ohne `--anwenden` nur prüfen. | `$PY site/gemeinsam/scripts/mof_laubstreu.py --paket <projekt>/paket --static <3 Static-Driver> --inx59 <3 INX> --db59 <3 XML-EDB> --inx60 <3 INX> --db60 <3 JSON-EDB> [--inx-epsg 32632] [--anwenden]` | [ENVI-met-Adapter](envimet-adapter.md#mof-sapflow-laubstreu) |
| `site/gemeinsam/scripts/envimet_wirksamkeit.py` | Beispielrechnung U-Wert, Speicher, Tagesgang je Bauteil: ENVI-met alt, korrigiert, PALM | `$PY site/gemeinsam/scripts/envimet_wirksamkeit.py <KC_DATEN>/projekte/<projekt>/eingaben/<modell>.inx --alt <Listen> --neu <Listen> --csv aus.csv` | [Beispielrechnung](envimet-wirksamkeit.md) |
| `site/gemeinsam/scripts/standort_bauen.py` | Standortpaket aus dem Standortrezept eines Projekts (`<KC_DATEN>/projekte/<projekt>/basis/standort.json`, [Ablage](ablage.md)) bauen, Quelle `download` (Export aus `eingaben/`) oder `envimet` (INX): Eingaben prüfen, Prüfsummen, altes Paket nach `.sicherung/`, Tausch erst nach vollständigem Schreiben; `--trocken` zeigt Änderungen | `$PY site/gemeinsam/scripts/standort_bauen.py <KC_DATEN>/projekte/liebig/basis/standort.json [--trocken]` (meist über `site/projekt.sh <projekt> basis`) | [Ablage](ablage.md), [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/demo_szenarien.py` | Szenarien des Demonstrationsfalls (Studie C, Softwareartikel) in `opendata_steinmuehle` anlegen und in `projekt.json` eintragen: synthetische Maßnahmen, je Art eine Variante (`dc_entsiegelung` … `dc_aufstockung`) und die Gesamtvariante `dc_alle`; in `varianten` stehen nur die gerechneten (`dc_entsiegelung`, `dc_baeume`, `dc_kombi`, `dc_alle`), die übrigen dienen dem Eingabetest; Maßnahmen werden mit `szenario.pruefe_massnahme` geprüft, vorhandene Szenarien bleiben | `$PY site/gemeinsam/scripts/demo_szenarien.py [--projekt opendata_steinmuehle] [--ersetzen] [--trocken]` | [Publikationsstrategie](publikation.md), [Studien](studien.md) |
| `site/gemeinsam/scripts/meteo_richtungen.py` | Meteo-Profile einer Idealstudie je Anströmrichtung anlegen (heißer Tag mit eigenem Tmax, Wind, Richtungsschritt) und optional als Klimabedingungen in `projekt.json` eintragen | `$PY site/gemeinsam/scripts/meteo_richtungen.py heiss37 --t-max 37 --wind 2 --schritt 45 --projekt <projekt> [--trocken]` | [Studien](studien.md) |
| `site/gemeinsam/scripts/antrieb_bauen.py` | Antrieb aus einem Antriebsrezept (`<KC_DATEN>/projekte/<projekt>/klima/<rezept>.json`, je Station und Zeitraum, `modelle` für weitere INX): Stationsexport + DWD-Strahlung und -Druck → FOX, SIMX (Full/Simple), KlimaCheck-JSON; Prüfsummen, `HERKUNFT.md`, altes Ergebnis nach `.sicherung/`; `--trocken` baut in einen Temporärordner | `$PY site/gemeinsam/scripts/antrieb_bauen.py <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json [--holen] [--trocken]` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/projekt.sh` | Einstieg für Projekte: lädt die Umgebungsdatei (`KC_DATEN`, venv) und ruft `projekt.py`; ohne Angabe Liste der Projekte. Offene Daten (Quelle download): `laden`, `hof`, `modellkarte` über `site/standort.sh` mit `eingaben/` als Standortordner | `site/projekt.sh opendata_steinmuehle laden`, `site/projekt.sh opendata_steinmuehle basis`, `site/projekt.sh liebig faelle --trocken` | [Ablage](ablage.md) |
| `site/projekt_neu.sh` | Projekt unbeaufsichtigt neu rechnen: wartet, bis kein PALM-Lauf und kein Batch läuft, baut das Basismodell neu, schreibt das Manifest, löscht den alten Batch, legt die Fälle neu an und startet sie; Protokoll `$KC_PALM_ARBEIT/projekt_neu_<projekt>.log` | `nohup site/projekt_neu.sh steinmuehle --klima messung_20260627 > /dev/null 2>&1 &` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/projekt.py` | Projektläufer: Basis (model_base), Varianten (model_adapted), Klimabedingungen und Rechenprofile (`site/gemeinsam/rechenprofile.json`) eines Projekts; `status` zeigt Fälle und Vergleiche, `faelle` legt den Batch an | `$PY site/gemeinsam/scripts/projekt.py liebig status`, `$PY site/gemeinsam/scripts/projekt.py liebig faelle [--trocken]` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/daten_manifest.py` | Datenordner versionieren: `.gitignore` schreiben, Prüfsummen der großen Dateien je Projekt, `gemeinsam/` und Altpaket in `MANIFEST.sha256` schreiben und prüfen | `$PY site/gemeinsam/scripts/daten_manifest.py gitignore`, `$PY site/gemeinsam/scripts/daten_manifest.py schreiben`, `$PY site/gemeinsam/scripts/daten_manifest.py pruefen` | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/daten.py` | Wurzel des Datenordners (`KC_DATEN`), Projekt- und Gemeinsam-Pfade, Prüfsummen-Schlüssel `daten:` (Modul) | – | [Ablage](ablage.md) |
| `site/gemeinsam/scripts/try_holen.py` | DWD-Testreferenzjahre (TRY 2017) für einen Ort mit dem eigenen Konto aus dem Klimaberatungsmodul holen: fragt Benutzername, Passwort (nicht gespeichert) und die beiden Zustimmungen ab, wählt die 1-km-Zelle, lädt die ZIP und legt sie unter `gemeinsam/klima/try/<kachel>/` mit `HERKUNFT.md` ab; `--zip` legt eine im Browser geladene ZIP ab | `$PY site/gemeinsam/scripts/try_holen.py --lage <breite> <länge> [--trocken]`; `… --zip <datei.zip> [--lage …]` | [Antrieb: Wege, Bedarf, Adapter](palm/antrieb-wege.md), Abschnitt 7 |
| `site/gemeinsam/scripts/reihe_bauen.py` | Messreihe (Antrieb für PALM, Format wie `antrieb_bauen.py`) aus einem DWD-Testreferenzjahr (`try`, Zeitbezug laut TRY-Handbuch) oder aus einer von Hand gebauten Stunden-CSV (`csv`; Ecowitt, Weather Underground, Logger; verlangt `HERKUNFT.md` neben der CSV); Ergebnis `<projekt>/klima/<name>/` erscheint in der Oberfläche unter Messreihen; `--ganz` baut die Gesamtreihe (ganzes Jahr), aus der jeder Fall seinen Tag schneidet (Kalender in der Oberfläche) | `$PY site/gemeinsam/scripts/reihe_bauen.py try <TRY….dat> --von MM-TT --bis MM-TT --ziel <KC_DATEN>/projekte/<p>/klima/<name> [--jahr …] [--richtung …] [--trocken]`; `… try <TRY….dat> --ganz --ziel <KC_DATEN>/gemeinsam/klima/try/<zelle>/reihen/<name>`; `… csv <reihe.csv> --ziel …` | [Antrieb: Wege, Bedarf, Adapter](palm/antrieb-wege.md), Abschnitte 4.2, 4.10 und 7 |
| `site/gemeinsam/scripts/try_envimet_csv.py` | DWD-Testreferenzjahr (TRY) als CSV für den ENVI-met-Import (Detailed Weather → Select CSV, Measured Data; Spalten wie die Importmaske, Strahlung direkt/diffus/langwellig, Temperatur in K); Zeitbezug wie `reihe_bauen.py`, Wind ungeändert, HERKUNFT.md daneben | `$PY site/gemeinsam/scripts/try_envimet_csv.py <KC_DATEN>/gemeinsam/klima/try/<kachel>/TRY2045_<kachel>_Jahr.dat --ziel <KC_DATEN>/gemeinsam/klima/try/<kachel>/envimet/try2045_jahr [--von 07-19 --bis 07-21]` | [Antrieb: Wege](palm/antrieb-wege.md) |
| `site/gemeinsam/scripts/station_antrieb.py` | Baustein von `antrieb_bauen.py`: Stationsexport (Stundenmittel) als Antrieb, optional `--strahlung`/`--druck` aus DWD-ZIPs; alle Annahmen im Protokoll | über `antrieb_bauen.py`; einzeln `$PY site/gemeinsam/scripts/station_antrieb.py <stationsordner> --inx <inx> --vorlage <simx> --tage <tag …> --ziel <ordner> [--strahlung <zip>] [--druck <zip>]` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/dwd_cdc.py` | DWD-CDC-10-min-ZIP lesen und prüfen (Stations-ID, −999), Stundenwerte (Summe → W/m², Augenblickswert), Herkunft; Kommandozeile zeigt Kennzahlen und schreibt Auszüge | `$PY site/gemeinsam/scripts/dwd_cdc.py <KC_DATEN>/gemeinsam/dwd/01639/10minutenwerte_SOLAR_01639_akt.zip --von 2026-06-26 --bis 2026-06-28 [--csv auszug.csv]` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/dwd_holen.py` | DWD-10-min-Daten abrufen: nächste Station mit dem Zeitraum in allen Produkten aus den Stationslisten wählen, ZIPs (recent/, sonst historical/), Stationslisten und Beschreibungs-PDFs laden; `herkunft.json` und `HERKUNFT.md` mit URL, Last-Modified, sha256, Lizenz. Läuft auf deinem Rechner (meine Umgebung erreicht opendata.dwd.de nicht) | `$PY site/gemeinsam/scripts/dwd_holen.py --rezept <KC_DATEN>/projekte/steinmuehle/klima/antrieb_2026-06.json` oder `$PY site/gemeinsam/scripts/antrieb_bauen.py <rezept> --holen` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/envimet_standort.py` | ENVI-met-Modell als Standortpaket bauen, prüfen und schreiben; Anzeigenamen aus `envimet_klartext.csv` | `$PY site/gemeinsam/scripts/envimet_standort.py <KC_DATEN>/projekte/<projekt>/eingaben/<modell>.inx <Listen> --lage lage.json --ziel <ordner>` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/envimet_lage.py` | Drehung und Ursprung einer INX gegen georeferenzierte Punkte (GeoPackage) einpassen | `$PY site/gemeinsam/scripts/envimet_lage.py <KC_DATEN>/projekte/<projekt>/eingaben/<modell>.inx <ref>.gpkg --flaechen roof_sources --json lage.json` | [ENVI-met-Adapter](envimet-adapter.md) |
| `site/gemeinsam/scripts/envimet_inx.py` | INX-Leser ohne ENVI-met-Datenbank (Modul) | – | ebd. |
| `site/gemeinsam/scripts/envimet_parameter.py` | Parameterliste lesen, Übersetzungsregeln je Klasse (Modul) | – | ebd. |
| `validation/palm/legacy_standort.py` | Legacy-Hof v0.8 als Standortpaket | `$PY validation/palm/legacy_standort.py --ziel $KC_DATEN/pakete/legacy_hof` | [Softwarestand](../STATE.md#software) |
| `validation/palm/schulhof_synthetisch.py` | synthetischer Schulhof als statischer Treiber | `$PY validation/palm/schulhof_synthetisch.py hof_static.nc --lx 100 --ly 100 --dx 1` | ebd. |

## 3. Simulation

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `web/starten.sh` | Web-Oberfläche (Szenarien, Simulation, Batch, Ergebnisse); im Modus „Erweitert“ führt „Werkzeuge“ zu dieser Liste mit kopierbaren Aufrufen und den Standort-Rezepten; Impressum in der Fußzeile | `web/starten.sh`, dann `http://127.0.0.1:8008`; `web/starten.sh --name "…" --web "…" --kontakt "…"` schreibt das Impressum nach `~/.config/klimacheck/impressum.json` (`--impressum DATEI` für eine andere) | [Kurzanleitung](web/de/kurzanleitung.md), [Anleitung](web/de/anleitung.md), [Netzbetrieb](web/de/netzbetrieb.md) |
| `scripts/netz_watchdog.py` | Lokalen Webserver, Tunnel, Internet und öffentlichen Zugriff getrennt messen; Last/RAM/PSI mitprotokollieren. Standard nur Beobachtung, explizit begrenzte Dienstneustarts; keine PALM-Signale | `python3 -B scripts/netz_watchdog.py --rolle tunnel --zustand /tmp/klimacheck-watchdog.json`; Rolle `web` für lokale Prüfung; `--anwenden` erst nach Diensteinrichtung | [Watchdog](web/de/netzbetrieb.md#dienste-und-erreichbarkeits-watchdog) |
| `scripts/dienste.sh` | Gemeinsame Bedienung von Website, Cloudflare und Watchdogs; Stoppreihenfolge verhindert automatisches Wiederhochfahren, PALM bleibt erhalten. Erkennt auch bisherigen eigenen Web-Hintergrundprozess | `bash scripts/dienste.sh start`, `stop`, `neustart`, `status`; einmalige Dienstinstallation/-übernahme: `bash scripts/dienste.sh einrichten` | [Gemeinsame Befehle](web/de/netzbetrieb.md#gemeinsame-dienstbefehle) |
| `scripts/laptop_schlafen.sh` | Den lokalen Rechenlaptop für den Transport in den Energiesparmodus schicken | `bash scripts/laptop_schlafen.sh` im Terminal direkt am Laptop | [Transport](#simulationen-beim-transport-pausieren) |
| `scripts/betriebsstand_pruefen.py` | Startsperre des Betriebs: Exit 1 mit Meldung, wenn eine verfolgte Datei des Betriebs-Worktrees vom Commit abweicht oder der Stand nicht prüfbar ist; ungetrackte Dateien zählen nicht; schreibt nichts in `.git`. Läuft als `ExecStartPre` in `klimacheck-web.service`, damit auch vor Watchdog-Neustarts | `python3 -B scripts/betriebsstand_pruefen.py ~/dev/klimacheck-main` | [Startsperre](web/de/netzbetrieb.md#dienste-im-einzelnen) |
| `install/watchdog_einrichten.py` | Konkretes systemd-Dienstpaket vorbereiten oder nach Pfadfreigabe root-eigene Watchdogkopie und System-/Nutzerdienste installieren; startet selbst keine Dienste | `python3 -B install/watchdog_einrichten.py --nutzer creu --vorbereiten /tmp/kc-watchdog-paket`; Installation: `sudo python3 -B install/watchdog_einrichten.py --nutzer creu --installieren` | [Watchdogeinrichtung](web/de/netzbetrieb.md#einrichtung-nach-freigabe) |
| `web/klimacheck_web/batch.py` | Batch ohne Oberfläche anlegen (= Fälle einreihen), ältere Batches einreihen, Status, löschen | `$PY -m klimacheck_web.batch anlegen batch.json` (in `web/`; dann `status <name>`, `liste`, `starten <name>` nur für ältere, nie gestartete Batches, `loeschen <name>`: Batchordner, Einträge der Warteschlange und nie gebaute Fallordner) | [Laufverwaltung](laufverwaltung.md), [Anleitung](web/de/anleitung.md), Abschnitt Batch |
| `web/klimacheck_web/warteschlange.py` | Warteschlange der Simulationsläufe: ansehen, Protokoll lesen, einreihen, herausnehmen, abbrechen, vorziehen, pausieren, LES sichern und ab Sicherung weiterrechnen, ohne Webserver abarbeiten | `$PY -m klimacheck_web.warteschlange liste` (in `web/`; `protokoll [<fall>] [-n 50]`, `einreihen\|entfernen\|abbrechen\|vorn <fall>`, `anhalten\|fortsetzen\|sichern\|weiterrechnen <fall>`, `abarbeiten`; jeweils `--sprache de\|en`) | [Laufverwaltung](laufverwaltung.md) |
| `web/klimacheck_web/palmteile.py` | LES in Teilen mit Sicherungspunkten rechnen (startet die Warteschlange selbst; von Hand nur zur Fehlersuche) | `$PY -m klimacheck_web.palmteile <fall> --job <job> --palm-arbeit <ordner> --palmrun <palmrun> --optionen "<palmrun-Optionen>" [--fortsetzen] [--minuten 60]` | [Laufverwaltung](laufverwaltung.md#sicherungspunkte-les-in-teilen) |
| `validation/palm/les_tag/fall_bauen.py` | einen PALM-Fall bauen (statischer und dynamischer Treiber, Namelist) | `$PY validation/palm/les_tag/fall_bauen.py --paket $KC_DATEN/pakete/legacy_hof --jobs ~/dev/_palm_runs/JOBS --fall kc_test --puffer 5 --sonne-ab 30` (weitere: `--szenario`, `--modus oberflaeche`, `--antrieb`, `--antrieb-reihe <protokoll.json>`, `--kontext`, `--ohne-transpiration`, `--minuten`, `--ensemble`) | [Methode](palm/methode-les-tagesgang.md) |
| `scripts/paket_herkunft_pruefen.py` | Herkunft jedes Werts, den der ENVI-met-Adapter beim Paketbau liest: PALM, Literatur (`literatur.bib`), Festlegung, Modellaufbau, durch PALM ersetzt; schreibt nichts; Exitcode 1 bei ungeklärten Werten | `$PY scripts/paket_herkunft_pruefen.py <KC_DATEN>/projekte/liebig/basis/standort.json <KC_DATEN>/projekte/steinmuehle/basis/standort.json [--json bericht.json] [--alle]` | [Homogenisierungsbericht, Übertrag](homogenisierung.md#übertrag-envi-met--palm-stand-21112026) |
| `scripts/palm_liebig_zusammenfuehren.py` | Aktuelle eigenständige Liebig-Planungen als geprüfte Maßnahmenszenarien in das bestehende IST-Projekt übernehmen; Basispaket, Bearbeitungen und Historie erhalten | `$PY scripts/palm_liebig_zusammenfuehren.py --daten <KC_DATEN> --vorbereiten <neue_lieferung>`; Übernahme mit `--uebernehmen <lieferung>` | [Zusammenführung](palm/palm-liebig-zusammenfuehrung-2026-12-11.md) |
| `scripts/palm_liebig_bauen.py` | Korrigiertes PALM-Datenprojekt aus dem abgeglichenen PALM-Paket, den beiden Szenarien, der gelieferten PDF, der Baumzuordnung und dem gemeinsamen Fallgitter bauen. Prüft Auflösung, Materialfelder, Baumzahlen und Kronenfelder und erstellt ein SHA-256-Manifest. | `$PY -B scripts/palm_liebig_bauen.py --quelle <KC_DATEN>/projekte/liebig --pdf <Lieferung.pdf> --referenz-fall <Fallbeschreibung.json> --ziel <neuer-Pfad>/palm_liebig` | [Palm_Liebig](palm/palm-liebig-umsetzung.md) |
| `scripts/fall_ableiten.py` | neuen Fall aus dem eingefrorenen Rezept eines gebauten Falls ableiten (z. B. Strahlungslauf zu einer LES); prüft die Prüfsummen der Eingaben, ändert nur Fallkennung und `--modus` | `$PY scripts/fall_ableiten.py --von kc_legacy_hof_ist_3 --fall kc_legacy_hof_ist_strahlung --modus oberflaeche` (`--nur-rezept`: nicht bauen) | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/les_tag/strahlung_einfuegen.py` | gemessene Strahlung (`<fall>_strahlung.json` aus `fall_bauen.py --antrieb-reihe`) nach `pmeteo` in den dynamischen Treiber, für `radiation_scheme = 'external'`; prüft Abdeckung; der Batch-Läufer ruft es selbst auf | `python3 validation/palm/les_tag/strahlung_einfuegen.py <job>/INPUT/<fall>_dynamic <job>/<fall>_strahlung.json` (PALM-meteo-venv) | [Methode, 4.5](palm/methode-les-tagesgang.md) |
| PALM-meteo, `palmrun` | Fall rechnen (das schreiben Web und Batch selbst) | `$KC_PMETEO_VENV/bin/pmeteo -c ~/dev/_palm_runs/JOBS/kc_test/kc_test.yaml` und `cd ~/dev/_palm_runs && palmrun -r kc_test $KC_PALMRUN_OPTIONEN` | [Softwarestand](../STATE.md#software), Abschnitt 4 |
| `validation/palm/burntest_f.py` | Burntest F, prüft KlimaCheck selbst: `eingaben` (F1 Eingabetreue, F3 zweimal gebaut identisch; baut ohne PALM in einen Temporärordner), `auswertung` (F2: NetCDF gegen Karten und GeoTIFF), `rauschen` (F4: LES mit anderer Zufallsfolge); Berichte unter `validation/ergebnisse/<datum>_burntest_f/` | `$PY validation/palm/burntest_f.py eingaben <projekt> --szenario <variante> --klima <klima>`, `… auswertung <fall>`, `… rauschen <fall_a> <fall_b> [<fall_c>]` | [Studien](studien.md), Studie C |
| `validation/palm/kerne_test.sh` | Wie viele PALM-Prozesse lohnen sich? Derselbe kurze LES-Fall (12 Uhr, Vorgabe 5 min) nacheinander mit 8, 16 … Prozessen; Wandzeit, Vorlauf, LES je Minute; bricht ab, wenn PALM schon rechnet | `bash validation/palm/kerne_test.sh steinmuehle` (`KERNE="8 16"`, `MINUTEN=5`, `WASSER=<°C>`); Ergebnis `$KC_PALM_ARBEIT/KERNTEST/` | [Arbeitsstand](../STATE.md) |
| `validation/palm/restart_test.sh` | Funktioniert der PALM-Restart? Kurzer LES-Fall (12 Uhr, 1 h Oberflächenvorlauf, Vorgabe 2 min) mit Restart-Ausgabe, danach Fortsetzung aus den Restart-Daten um dieselbe Dauer; Wandzeiten, Größe der Restart-Daten, Ausgabedateien beider Teile mit Zeitachsen | `bash validation/palm/restart_test.sh humf` (`KERNE=4`, `MINUTEN=2`, `VORLAUF_H=1`); Ergebnis `$KC_PALM_ARBEIT/RESTARTTEST/` | [Arbeitsstand](../STATE.md) |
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
| `web/klimacheck_web/ablegen.py` | Ergebnisse eines fertigen Falls einmalig in den Datenordner (Schicht 2): Bericht, Fallangaben, PALM-Namelist, Szenario-Paket, Analysepaket (Export), `ablage.json` mit Prüfsummen; mit `--git` nur dieser Ordner ins Daten-git. Läuft nach jedem fertigen Lauf selbst | `cd web && ../.venv/bin/python -m klimacheck_web.ablegen <fall> --git`, Nachholen `… --batch <name> --git` (mehrfach), `… --projekt <id> --git` oder `… --alle --git` | [Ablage](ablage.md#drei-schichten-eingaben-ergebnisse-rohausgabe) |
| `site/gemeinsam/scripts/faelle_entfernen.py` | Fälle endgültig entfernen: Jobordner, Arbeitsordner in `tmp/`, abgelegte Ergebnisse (im Daten-git als gelöscht eingetragen), beendete Batches ohne Fälle; `--tmp-verwaist` räumt `tmp/` ohne laufenden Fall. Laufende Fälle und Fälle wartender Batches bleiben immer. Ohne `--ausfuehren` nur Anzeige | `python3 site/gemeinsam/scripts/faelle_entfernen.py <fall> …`, dann mit `--ausfuehren`; `… --tmp-verwaist --ausfuehren` | [Ablage](ablage.md#drei-schichten-eingaben-ergebnisse-rohausgabe) |
| `site/gemeinsam/scripts/lauf_paket.py` | Rohausgabe eines Falls als tar übergeben und beim Empfänger gegen die Prüfsummen des Laufberichts prüfen (Schicht 3; nur Standardbibliothek) | `python3 site/gemeinsam/scripts/lauf_paket.py packen ~/dev/_palm_runs/JOBS/<fall>`, `python3 lauf_paket.py pruefen <entpackter_ordner>` | ebd. |
| `web/klimacheck_web/bericht.py` | Lauf- bzw. Vergleichsbericht (HTML, JSON, `.sha256`) eines Falls, einmalig, nie überschrieben: Steckbrief, PALM-Anpassungen, Szenario, Antrieb, PALM-Namelist und -Kopf, Rechenzeit, Kennzahlen im Untersuchungsgebiet je Ausgabezeit (UTCI mit Klassen, T_mrt, Luft, Wind, Oberfläche), Prüfsummen aller Lauf-Dateien; dazu Eingaben und Herkunft, Materialgrundlagen und Ausgaben (`laufmappe.py`). Vergleichsberichte entstehen zweisprachig (`.de.html`, `.en.html`). Kennzahlen brauchen netCDF4 | `cd web && ../.venv/bin/python -m klimacheck_web.bericht <fall>`, `… <basis_lauf> --vergleich <szenario_lauf>` für Basislauf − Szenariolauf, zweite Fassung für ältere Läufe `… <fall>\|alle --fassung2` | [Auswertung](auswertung-konzept.md#2-lauf--und-vergleichsbericht) |
| `web/klimacheck_web/run_report.py` | Einzelbericht 1.1 für ein vorhandenes Jobverzeichnis. Geprüftes JSON, HTML in DE und EN und SHA-256-Manifest. Kennzahlen mit belegtem Zeitbezug sowie Laufmappe mit Eingaben, Materialien und Ausgaben | `PYTHONPATH=web python3 -m klimacheck_web.run_report <fall>` (optional `--output-dir <ziel>`); Tests `python3 -m unittest web.tests.test_run_report` | [Berichtsvertrag](../spec/run-report.md) |
| `web/klimacheck_web/rechenknoten.py` | Signierte Einzelstarts übernehmen, mit lokaler Rechenkonfiguration ausführen und Status in der gemeinsamen Ablage schreiben | `KC_ROLLE=rechner PYTHONPATH=core:web python3 -m klimacheck_web.rechenknoten` (optional `--einmal`) | [Getrennter Einzelstart](verteilter-betrieb.md#erster-durchstich-einzelstart) |
| `web/klimacheck_web/report_data.py` | Datenmodell des Einzelberichts; schreibt das JSON-Schema aus dem Modell neu | `PYTHONPATH=web python3 -m klimacheck_web.report_data --write-schema` | [Berichtsvertrag](../spec/run-report.md) |
| `web/klimacheck_web/report_sheet.py` | Laufmappe des Einzelberichts: sammelt die Angaben einmal und erzeugt daraus die Fassungen in Deutsch und Englisch (Modul; wird von `run_report.py` aufgerufen) | über `… -m klimacheck_web.run_report`; Prüfung `python3 -m unittest discover -s web/tests -p test_run_report*.py` | [Berichtsvertrag](../spec/run-report.md#laufmappe) |
| `scripts/einzelbericht_nachrechnen.py` | Abnahme des Einzelberichts: Zellzahl und Mittel je Ausgabeindex unabhängig aus den NetCDF-Rohdaten (tsurf, bio_mrt, ta2m, Θ, Wind; UTCI nicht) | `python3 scripts/einzelbericht_nachrechnen.py <bericht.json> <jobordner>` | [Berichtsvertrag](../spec/run-report.md) |
| `scripts/seitentexte.py` | Schicht 1: feste Texte einer HTML-Seite für die Sprachwahl markieren (`data-i18n`, `data-i18n-title`, deutsche Texte nach `de.json`), fehlende englische Texte ausgeben und übersetzte übernehmen | `python3 scripts/seitentexte.py markieren web/klimacheck_web/static/<seite>.html`; `… fehlend > fehlend.json`; `… fehlend --alle` für den ganzen Katalog oder `… fehlend permission.` für eine Gruppe; `… uebernehmen uebersetzt.json` | [Stand und Muster](i18n/i18n-todo.md#schicht-1-stand-und-muster-zum-weitermachen) |
| `web/klimacheck_web/laufmappe.py` | Abschnitte des Laufberichts: Eingaben und Herkunft (Standortpaket im Stand des Laufs, Messreihe mit `HERKUNFT.md`), Materialgrundlagen (Sätze des Pakets, Katalogmaterialien der Maßnahmen), Ausgaben (Modul; wird von `bericht.py` aufgerufen) | über `… -m klimacheck_web.bericht <fall>` bzw. `… <fall>\|alle --fassung2`; Prüfung `python3 -m unittest discover -s web/tests -p test_laufmappe.py` | [Anleitung](web/de/anleitung.md) |
| `web/klimacheck_web/laufnotiz.py` | Notiz je Lauf `<fall>_notiz.md`: Zweck, Tags, Text; menschenlesbar, nachträglich änderbar, außerhalb der Prüfsummen (Modul; Knopf „Notiz“ in der Laufliste) | Knopf **Notiz**; Prüfung `python3 -m unittest discover -s web/tests -p test_laufnotiz.py` | [Anleitung](web/de/anleitung.md) |
| `validation/palm/les_tag/vergleich_auswerten.py` | zwei LES-Fälle im Kern vergleichen | `$PY validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS --a kc_tag_v1 --b kc_tag_v2` | [Verlauf](palm/stand-und-naechste-schritte.md), Abschnitt S6 |
| `validation/palm/les_tag/vergleich_oberflaeche.py` | Oberflächenmodus gegen LES im Kern | `$PY validation/palm/les_tag/vergleich_oberflaeche.py --jobs ~/dev/_palm_runs/JOBS --ofl kc_ofl_v1 --tag kc_tag_v1` | ebd. |
| `validation/palm/schattenreichweite.py` | Schattenreichweite je Himmelsrichtung (für den Umgebungsring) | `$PY validation/palm/schattenreichweite.py --breite 50.77 --laenge 8.76 --hoehe 20` | [Schattenkontext](palm/schattenkontext.md) |
| `validation/palm/karte_bodenschnitt.py` | Bodenschnitt eines Laufs als Karten | `$PY validation/palm/karte_bodenschnitt.py <xy.nc> karte.png --stunden 6 12 15` | [Softwarestand](../STATE.md#software) |
| `validation/palm/cdf_lesen.py` | NetCDF ohne netCDF4 lesen (Modul) | – | ebd. |
| `web/klimacheck_web/vorschau.py` | Vorschau laufender Fälle: xy-Schnitte aus den Binärdateien `PLOT2D_XY_*` im temporären Laufordner zusammensetzen (Modul; die Weboberfläche nutzt es, solange es keine NetCDF-Ausgabe gibt) | – | [Anleitung](web/de/anleitung.md) |
| `web/klimacheck_web/schnitte.py` | XY/XZ/YZ aller gespeicherten Volumenfelder fertiger LES-Fälle: Luft, Boden, Pflanzen und Strahlung; native Gitterkoordinaten, Bodentiefen, horizontaler Kernbeschnitt, keine Interpolation (Modul) | Expertenmodus, „Ausgewählte Simulation“ → „Räumlicher Schnitt“; lesende API `/api/ergebnis/schnitte/meta` und `/api/ergebnis/schnitt` | [Anleitung](web/de/anleitung.md#räumliche-schnitte-erweitert) |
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
| `web/klimacheck_web/zugang.py` | Client-Server im lokalen Netz: Browser auf anderen Rechnern brauchen den Zugangsschlüssel `KC_ZUGANG` (Anmeldeseite `/anmelden`, Cookie, oder Kopf `X-KC-Zugang`); der Rechner selbst braucht keinen (Modul) | Server freigeben: `KC_HOST=0.0.0.0` in `~/.config/klimacheck/umgebung.sh`, dann `web/starten.sh`; Skript: `curl -H "X-KC-Zugang: $KC_ZUGANG" http://klimacheck-server:8008/api/health` | [Anleitung](web/de/anleitung.md), Abschnitt 1 |
| `web/klimacheck_web/export.py` | Simulation für QGIS exportieren: GeoTIFF je Größe (Band je Ausgabezeit, Bandname Ortszeit), optional Unterschied zu einer zweiten Simulation, QML-Stil mit fester Skala je Raster, Messpunkte als GeoPackage mit `tagesgang.csv`, `LIESMICH.txt`; auch über den Knopf „Für QGIS exportieren“ (`POST /api/export`) und `site/projekt.sh <projekt> export` | `cd web && ../.venv/bin/python -m klimacheck_web.export <fall> [--vergleich <fall>] [--ziel <ordner>] [--groessen …] [--zeit <index>]` | [Anleitung](web/de/anleitung.md), Abschnitt 10 |
| `scripts/palm_katalog_erzeugen.py` | PALM-Parameter- und Ausgabekatalog (`core/klimacheck_core/palm_katalog.json`) aus der Dokumentationsdatenbank eines PALM-Quellbaums: Parameter je Namelist, Ausgabegrößen, Oberflächengrößen, mit PALM-Version und Prüfsumme je Quelldatei; ohne Zeitstempel. Nach einem PALM-Update erneut; `--pruefen` meldet, ob die Datei zum Quellbaum passt | `.venv/bin/python scripts/palm_katalog_erzeugen.py --palm ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6 [--pruefen]` | [ADR 0006](adr/0006-palm-konfiguration-und-ausgabekatalog.md) |
| `scripts/materialdatenbank_extrahieren.py` | Importwerkzeug der Materialdatenbank (einzige Quelle der Materialwerte): gespeicherten Bestand aufbereiten und prüfen; mit `--palm` die PALM-Tabellen eines Quellbaums vergleichen und mit `--uebernehmen` bewusst übernehmen; schreibt auch `docs/materialdatenbank.md` | `python3 scripts/materialdatenbank_extrahieren.py` (aufbereiten), `python3 scripts/materialdatenbank_extrahieren.py --palm <PALM-Quellbaum>` | [Materialdatenbank](materialdatenbank.md); `--hole-solweig` liest ausschließlich festgehaltene SOLWEIG-Quellstände, kein Installieren oder Modellstart |
| `scripts/referenz_vergleichen.py` | Standort nach Maßnahmen eingefroren gegen denselben bestehenden PALM-Adapter vergleichen; JSON auf stdout, keine Modellrechnung | `.venv/bin/python -B scripts/referenz_vergleichen.py --paket <Paketordner> --dz 1` | [Referenzvertrag](../spec/referenzzustand.md); prüft Transportparität vor Fallanpassungen, nicht archivierte Laufdateien. Externer palm_csd-Zugriff bei PALM-Bäumen nur mit entsprechender Freigabe |
| `scripts/referenz_ausschneiden.py` | Mittigen Ausschnitt bis 50 × 50 m als neues Paket mit Herkunft und Prüfsummen erzeugen; bestehende Eingaben bleiben erhalten | `.venv/bin/python -B scripts/referenz_ausschneiden.py --paket <Quellpaket> --ziel <neuer-Datenordner>`; alternativ `--legacy` statt `--paket` | [Referenzausschnitt](#referenzausschnitt-bis-50--50-m) |
| `scripts/referenz_export_pruefen.py` | Synthetische Domain bis 50 × 50 m: Paketfall nur bauen, Domain-/GeoPackage-/NetCDF-Rundlauf und vorhandenen PALM-Adapter feldweise vergleichen, Bericht mit Quellen-/Codehashes | `.venv/bin/python -B scripts/referenz_export_pruefen.py --ziel /tmp/klimacheck-exportreferenz`; optional `--kante-m 8` bis `50` | [Modellexport](../spec/modellexport.md); kein PALM-/pmeteo-Start, keine externen Pflanzenvorlagen, kein Zeitbenchmark |
| `scripts/ressourcen_starten.py` | Auf dem Rechenknoten Fallbau und PALM-Start nach Prüfung der physischen Kerne und des verfügbaren Arbeitsspeichers zulassen | Interner Aufruf aus `klimacheck_web.rechenknoten` | [Getrennter Einzelstart](verteilter-betrieb.md#erster-durchstich-einzelstart) |
| `scripts/pipeline_ansehen.py` | Gesamte Job-/Batchpipeline rein lesend als JSON aufnehmen | `.venv/bin/python -B scripts/pipeline_ansehen.py --jobs <JOBS> --batches <KC_BATCHES> --palm-arbeit <KC_PALM_ARBEIT>` | [Aufnahme und Einordnung](pipeline-pruefung.md) |
| `web/klimacheck_web/pipeline.py` | Gemeinsame Datenaufnahme für Adminübersicht und Kommandozeile; Status und Zweck ohne Änderungen an Jobs, Logs oder Prozessen | Admin → Simulationen · gesamte Pipeline; `GET /api/admin/pipeline` | [Adminübersicht](web/de/anleitung.md#pipelineübersicht-im-adminbereich) |
| `web/klimacheck_web/materialeditor.py` | Revisionen und Vorschau des gemeinsamen Materialbestands sowie explizite Szenariozuweisung (Modul) | über Modellbau → Materialien, Profile und Gebäude | [Materialeditor](../spec/materialeditor.md) |
| `web/klimacheck_web/installationsstand.py` | Prüft, ob die KlimaCheck-Patches aus `install/patches` in PALM-meteo angewendet sind (wie `install/pruefen.sh`); meldet fehlende beim Serverstart und in der Admin-Pipeline (Modul) | – | [Installation](../install/README.md) |
| Archivvergleich mit demselben Werkzeug | Zwei vorhandene INPUT-Static-Driver feldweise/streamend vergleichen, Quelle über SHA-256 identifizieren; JSON auf stdout | `.venv/bin/python -B scripts/referenz_vergleichen.py --static-a <INPUT_A_static> --static-b <INPUT_B_static>` | [Liebig-Befund](homogenisierung.md#ergänzung-tatsächlich-gelesene-liebig-static-driver); separate Prüfung archivierter Eingaben, kein impliziter Vergleich mit einem neu aufgelösten Szenario |
| `scripts/bib_zusammenfuehren.py` | weitere BibTeX-Dateien in die Gesamtreferenz `literatur.bib` übernehmen: Doppelte über DOI oder Titel, vorhandene Fassung gewinnt, ohne Abstract, Vermerk „ZU PRUEFEN“; Biblatex-Felder und „Vorname Name“ werden umgestellt | `python3 scripts/bib_zusammenfuehren.py a.bib b.bib [--ohne kennung] --schreiben` | [README](../README.md) |
| `scripts/textliste.py` | Bestandsaufnahme der Texte für Menschen im Code (Python, JS, HTML, JSON) als CSV für das Sprachmodul in 1.1; ändert nichts | `python3 scripts/textliste.py --csv docs/i18n/textliste.csv` | [Sprachmodul-Plan](i18n/sprachmodul-plan.md) |
| `scripts/meldungscodes.py` | Aktuelle Meldungscodes und ausdrücklich übergebene Parameter im Python-Quellcode direkt gegen die deutschen und englischen Sprachkataloge prüfen | `python3 scripts/meldungscodes.py --check` | [Sprachprüfung](i18n/README.md#prüfungen) |
| `scripts/meldungsliste.py` | Bestandsaufnahme der Meldungen in Server und Kern (AST: Verwendung, Vorlage mit Platzhaltern, Funktion) als CSV; mit `--daten` Zählung der Vorlagen im gespeicherten Altbestand (nur Zählungen und JSON-Pfade, ohne Protokoll und Zugangsdaten); ändert nichts | `python3 scripts/meldungsliste.py --csv docs/i18n/meldungsliste.csv --daten "$KC_DATEN"` | [Bogen Meldungen](i18n/sprachmodul-2-meldungen.md) |
| `scripts/sprachmodul_schicht4.py` | Übernimmt Schlüssel und deutsche Texte der Schicht 4 (Wertelisten) aus dem geprüften Bogen nach `web/klimacheck_web/i18n/de.json`; `--check` meldet Abweichungen (läuft im Test `test_sprachmodul`) | `python3 scripts/sprachmodul_schicht4.py --write` | [Bogen Schicht 4](i18n/sprachmodul-1-wertelisten.md) |
| `scripts/codeliste.py` | Bestandsaufnahme der Codes aus 1.0 (Schlüssel in JSON-Daten und Schlüssel-Literale im Python-Code) als CSV zur Durchsicht für englische Codes in 1.1; ändert nichts | `python3 scripts/codeliste.py --daten "$KC_DATEN" --csv docs/i18n/codeliste.csv` | [ADR 0005](adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md) |
| `scripts/lernpfad_mikroklima_bilder.py` | Zeichnet die deutschen und englischen Fachdiagramme für „Mikroklima auf der Spur“ | `python3 scripts/lernpfad_mikroklima_bilder.py` (Matplotlib) | [Lernpfad](web/de/unterrichtsprofile.md#mikroklima-auf-der-spur) |
| `scripts/literatur.py` | `literatur.md` aus `literatur.bib` erzeugen | `python3 scripts/literatur.py --write` | [README](../README.md), Dokumentation pflegen |
| `scripts/pruefe_dokumentation.py` | Kennungen, Literatur und Verweise prüfen | `python3 scripts/pruefe_dokumentation.py` | ebd. |
| `scripts/protokolle_sichern.py` | KI-Sitzungsprotokolle (Codex, Claude Code, Antigravity, exportierte `codex-session-*.md`/`agy_export*.md`) sichern und nach Projekt ordnen: KlimaCheck nach `~/dev/ai-logs/klimacheck`, übrige nach `~/dev/ai-logs/others/<Projektordner>`; kopiert nur, löscht und überschreibt nie, `MANIFEST.tsv` mit SHA-256 | `python3 scripts/protokolle_sichern.py --trocken`, dann ohne `--trocken` | Nachvollziehbarkeit der Entwicklung |
| `web/hilfe_bauen.py` | Hilfeseite der Oberfläche aus den Anleitungen | `python3 web/hilfe_bauen.py` | [web/README.md](../web/README.md) |
| `web/klimacheck_web/sprachmodul.py` | Sprachmodul (1.1): Texte nach Schlüssel aus `i18n/<sprache>.json`, Rückfall Deutsch, Grammatik der Platzhalter (Modul) | Prüfung: `python3 -m unittest web.tests.test_sprachmodul` | [Sprachmodul-Plan](i18n/sprachmodul-plan.md) |
| `web/klimacheck_web/wertelisten.py` | Sprachabhängige Titel für stabile Codes in Materiallisten, Werkzeugen, Profilrechten und Auswertungen (Modul) | Prüfung: `python3 -m unittest web.tests.test_sprachmodul` | [Bogen Schicht 4](i18n/sprachmodul-1-wertelisten.md) |
| `web/klimacheck_web/profile.py` | Unterrichtsprofile: JSON-Prüfung, Darstellung, Auswahl, Webrechte und Admin-Anmeldung (Modul; keine eigene Physik) | **Admin** in der Menüleiste; Prüfung: `python3 -m unittest discover -s web/tests -p test_profile.py`, `node web/tests/test_profile_ui.js` | [Unterrichtsprofile](web/de/unterrichtsprofile.md) |
| `web/klimacheck_web/unterricht.py` | Lernschritte eines Kurs-Lernpfads gegen dieselben Profil- und Projektregeln wie die Oberfläche prüfen (Modul) | **Admin** → Unterricht vorbereiten; Prüfung: `python3 -m unittest web.tests.test_profile` | [Unterrichtsprofile](web/de/unterrichtsprofile.md#unterricht-vorbereiten) |
| `web/klimacheck_web/beobachtungen.py` | Projektbezogene Praktikumsbeobachtungen (CSV) prüfen, ablegen und an gespeicherten PALM-Zellen (tsurf, ta2m) mit Zeitabstand vergleichen (Modul) | Oberfläche: **Beobachtungen**; Prüfung: `python3 -m unittest web.tests.test_beobachtungen` | [Unterrichtsprofile](web/de/unterrichtsprofile.md#mikroklima-auf-der-spur) |
| `web/klimacheck_web/benutzer.py` | Individueller Tokenzugang zu vorhandenen Profilen; signierte Nutzersitzungen und atomare JSON-Pflege (Modul, keine Jobverwaltung) | Optional `KC_PUBLIC_MODE=1`, `KC_HOST=127.0.0.1`; **Admin → Nutzerzugänge**; Prüfung: `python3 -m unittest web.tests.test_benutzer` | [Tokenzugang](web/de/unterrichtsprofile.md#individuelle-zugangstokens) |
| `web/klimacheck_web/zugaenge.py` | Zugangsmodell 2: Login und Passwort (scrypt), Projekteigentum, Bereiche, Freigaben, Legacy-Stamm; Sichtbarkeits- und Schreibregeln, Sitzung, Adminaktionen (Modul; der Server nutzt es bei Nutzerdatei `version: 2`) | Prüfung: `cd web && python3 -B -m unittest tests.test_zugaenge`; mit FastAPI: `$KC_PYTHON -m unittest web.tests.test_zugaenge_web` | [Zugangsmodell 2](web/de/zugaenge.md) |
| `scripts/geheimnisse.py` | Sitzungsschlüssel erzeugen, Adminpasswort als scrypt-Hash in die Umgebungsdatei; sichert die alte Datei | `python3 scripts/geheimnisse.py adminpasswort --schreiben`; `… sitzungsschluessel [--schreiben]` | [Schutz hinter dem Tunnel](web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026) |
| `scripts/zugang_passwort.py` | Passwort eines Zugangs (Zugangsmodell 2) am Rechner setzen, ohne Weboberfläche; beendet dessen Sitzungen | `$PY scripts/zugang_passwort.py <login>` (Zufallspasswort, einmal ausgegeben) oder `… <login> --eingeben` | [Zugangsmodell 2](web/de/zugaenge.md#verwaltung) |
| `scripts/betrieb_testspuren_entfernen.py` | Spuren der Testzugänge testzugang1/2 der Belag-Abnahme vom 12./13.12.2026 entfernen; ermittelt sie selbst (Zugänge, ihre Szenarien samt Maßnahmen, Bibliothekseinträge mit ihrem `autor` und „TEST Abnahme – nicht verwenden“); Sicherung mit SHA-256; Abbruch ohne Änderung bei Läufen der Testzugänge oder Materialverwendung außerhalb | `$PY scripts/betrieb_testspuren_entfernen.py --benutzer ~/.config/klimacheck/benutzer_profile.json --daten "$KC_DATEN" --jobs "$KC_JOBS" [--ausfuehren]` | [Materialeditor](../spec/materialeditor.md) |
| `scripts/zugaenge_migrieren.py` | Nutzerdatei nach privatem Plan auf Zugangsmodell 2 umstellen; Trockenlauf mit Vorher/Nachher je Zugang | `python3 scripts/zugaenge_migrieren.py --alt ~/.config/klimacheck/benutzer_profile.json --plan ~/.config/klimacheck/zugaenge_plan.json [--schreiben]` | [Zugangsmodell 2](web/de/zugaenge.md#umstellung) |
| `scripts/zugaenge_nutzervorlage.py` | Zugangsdatei auf Nutzervorlage plus Abweichungen umstellen; vergleicht vorher die wirksamen Rechte jedes Zugangs und schreibt nur bei Gleichheit eine neue Datei; Ausgabe nur Anzahlen | `python3 scripts/zugaenge_nutzervorlage.py vergleichen --alt <zugangsdatei> --profile <profildatei>` oder `… migrieren --alt <zugangsdatei> --neu <zieldatei> --profile <profildatei>` | [Betriebsumstellung](auftrag-nutzerverwaltung.md#betriebsumstellung-der-zugangsdatei-für-schritt-1-übergabe) |
| `web/klimacheck_web/besuche.py` | Persistente Besuchshistorie getrennt von Tokenkonfiguration und Profilrevision; Öffnen/Neuladen und letzter Kontakt, keine einzelnen Arbeitsschritte (Modul) | **Admin → Nutzerzugänge → Zuletzt gesehen / Besuchsverlauf**; Prüfung: `python3 -m unittest web.tests.test_besuche` | [Zuletzt gesehen](web/de/unterrichtsprofile.md#zuletzt-gesehen) |
| `web/klimacheck_web/neuigkeiten.py` | In-App-Neuigkeiten: getrennter Entwurf, ausdrückliche Veröffentlichung, atomare Datei mit Konfliktschutz; keine Lesestatistik oder E-Mails (Modul) | **Admin → Neuigkeiten**; Prüfung: `python3 -m unittest web.tests.test_neuigkeiten`, `node web/tests/test_neuigkeiten_ui.js` | [Betriebsanleitung](web/de/betriebsanleitung.md#neuigkeiten-nach-der-anmeldung) |

Die Dienst-/Installationsbefehle in dieser Tabelle sind Betreiberwerkzeuge.
Sie erlauben Agenten keine privilegierte Ausführung oder Rechteprobe; das
generelle Verbot steht in [AGENTS](../AGENTS.md#arbeitsweise).
Konsolidierter Einstieg und offene Diagnose: [Arbeitsfortsetzung](arbeitsfortsetzung.md).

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
