# Werkzeuge – Übersicht mit Standardaufrufen

Stand 11.11.2026. Zentrale Liste aller Skripte im Repository: wozu, wie aufrufen, wo dokumentiert.
Ein Test (`web/tests/test_web.py`, Klasse `Werkzeugliste`) prüft, dass jedes Skript hier steht und
jeder Pfad existiert.

**Vorher:** Pfade und `PATH` (für `palmrun`) setzen, sonst gelten die Vorgaben unter `~/dev`:

```bash
source ~/.config/klimacheck/umgebung.sh      # geschrieben von install/04_klimacheck.sh
cd ~/dev/klimacheck                           # alle Aufrufe unten relativ zum Repository
PY=.venv/bin/python                           # KlimaCheck-venv (scripts/venv_anlegen.sh)
```

## 1. Einrichtung

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `install/installieren.sh` | alles auf einem neuen Rechner: Systempakete, PALM, PALM-meteo, venv, Prüfung | `bash install/installieren.sh --ja` (ohne Netz zu PALM: `--archiv <palm.tar.gz>`) | [install/README.md](../install/README.md) |
| `install/01_systempakete.sh` | apt-Pakete prüfen bzw. installieren | `bash install/01_systempakete.sh` (`--ja` installiert) | ebd. |
| `install/02_palm.sh` | PALM 25.10.1 holen (Prüfsumme), bauen, Arbeitsordner mit `gfortran_default` | `bash install/02_palm.sh` | ebd. |
| `install/03_palm_meteo.sh` | PALM-meteo mit KlimaCheck-Patch und venv | `bash install/03_palm_meteo.sh` | ebd. |
| `install/04_klimacheck.sh` | KlimaCheck-venv und Umgebungsdatei (auch auf hal2 sinnvoll) | `bash install/04_klimacheck.sh` (`KC_KERNE=4` für weniger Kerne) | ebd. |
| `install/pruefen.sh` | Installation prüfen, ohne etwas zu ändern | `bash install/pruefen.sh` (`--rauchtest`: ein PALM-Lauf, etwa 10 min) | ebd. |
| `install/daten_packen.sh` | Standortpakete, Szenarien, Wetterprofile für den Umzug packen | `bash install/daten_packen.sh` | ebd. |
| `install/lib.sh` | gemeinsame Vorgaben der Installationsskripte (nicht direkt aufrufen) | – | ebd. |
| `scripts/venv_anlegen.sh` | nur die KlimaCheck-venv anlegen bzw. ergänzen | `bash scripts/venv_anlegen.sh --test` | [Softwarestand](softwarestand.md) |

## 2. Standortdaten

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `site/helios-autoimport/daten_laden_und_qgis_starten.sh` | Heliosschule: NRW-LoD2, OSM, ALKIS, Bäume laden, QGIS öffnen | `cd site/helios-autoimport && ./daten_laden_und_qgis_starten.sh` | [site/README.md](../site/README.md) |
| `site/helios-autoimport/scripts/autoimport_helios.py` | der Import dahinter | `$PY site/helios-autoimport/scripts/autoimport_helios.py` (`--nur-osm`, `--ohne-alkis`, `--ohne-baeume`, `--force-lod2`) | ebd. |
| `site/steinmuehle-autoimport/daten_laden_und_qgis_starten.sh` | Steinmühle: Hessen-WFS, OSM, ALKIS laden, QGIS öffnen | `cd site/steinmuehle-autoimport && ./daten_laden_und_qgis_starten.sh` (`--mitte X Y`, `--mitte-ll B L`, `--fenster M`) | [Steinmühle](../site/steinmuehle-autoimport/README.md) |
| `site/steinmuehle-autoimport/scripts/autoimport_steinmuehle.py` | der Hessen-Adapter dahinter | wie oben, ohne QGIS | ebd. |
| `site/steinmuehle-autoimport/scripts/standort_mitte.py` | Mitte und Fenster in `standort.json` schreiben (vom Adapter genutzt) | – | ebd. |
| `site/helios-autoimport/scripts/hof_eintragen.py` | Hofgrenze (GeoJSON) in die Ebene `campus_edit` schreiben | `KC_SITE_ROOT=$PWD/site/steinmuehle-autoimport $PY site/helios-autoimport/scripts/hof_eintragen.py` (ohne `KC_SITE_ROOT`: Helios) | [site/README.md](../site/README.md) |
| `site/helios-autoimport/scripts/standortpaket_exportieren.py` | Kartierung → Standortpaket für Web und PALM | `KC_SITE_ROOT=… $PY site/helios-autoimport/scripts/standortpaket_exportieren.py --ziel ~/dev/klimacheck_daten/pakete/<name> --kern-ebene campus_edit --rand 50` | ebd., [spec/standortpaket.md](../spec/standortpaket.md) |
| `site/helios-autoimport/scripts/modellkarte_aktualisieren.py` | effektive Bodenmaterialkarte aus den QGIS-Ebenen | `KC_SITE_ROOT=… $PY site/helios-autoimport/scripts/modellkarte_aktualisieren.py` (läuft auch im Export) | ebd. |
| `site/helios-autoimport/scripts/qualitaetskontrolle.py` | älterer Einstieg: Modellkarte, Standard- und Prüfflächen, Bericht | `$PY site/helios-autoimport/scripts/qualitaetskontrolle.py` | ebd. |
| `site/helios-autoimport/scripts/gpkg_anlegen.py` | leeres Kartierungs-GeoPackage (macht der Import selbst) | `$PY site/helios-autoimport/scripts/gpkg_anlegen.py` | ebd. |
| `site/helios-autoimport/scripts/import_referenzen.py` | Referenzebenen ins GeoPackage (Modul, vom Import genutzt) | – | ebd. |
| `site/helios-autoimport/scripts/standort_konfig.py` | Standortangaben aus `KC_SITE_ROOT/standort.json` (Modul) | – | ebd. |
| `site/helios-autoimport/scripts/nrw_lod2/nrw_tile_download.py`, `citygml_batch.py`, `citygml_import.py` | NRW-LoD2-Kacheln laden und lesen (Module des Helios-Imports) | – | ebd. |
| `site/pilotimport-he-nrw/pilot_import.py` | Pilotimport beider Standorte (Stand Oktober 2026) | `$PY site/pilotimport-he-nrw/pilot_import.py --site both` | [site/README.md](../site/README.md) |
| `site/pilotimport-he-nrw/hessen_wfs.py`, `citygml_batch.py`, `citygml_import.py`, `nrw_tile_download.py` | Hessen-WFS und CityGML (Module, auch vom Steinmühle-Adapter genutzt) | – | ebd. |
| `validation/palm/legacy_standort.py` | Legacy-Hof v0.8 als Standortpaket | `$PY validation/palm/legacy_standort.py --ziel ~/dev/klimacheck_daten/pakete/legacy_hof` | [Softwarestand](softwarestand.md) |
| `validation/palm/schulhof_synthetisch.py` | synthetischer Schulhof als statischer Treiber | `$PY validation/palm/schulhof_synthetisch.py hof_static.nc --lx 100 --ly 100 --dx 1` | ebd. |

## 3. Rechnen

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `web/starten.sh` | Web-Oberfläche (Szenarien, Rechnen, Batch, Ergebnisse) | `web/starten.sh`, dann `http://127.0.0.1:8008` | [Kurzanleitung](web/kurzanleitung.md), [Anleitung](web/anleitung.md) |
| `web/klimacheck_web/batch.py` | Batch ohne Oberfläche anlegen, starten, Status | `$PY -m klimacheck_web.batch anlegen batch.json` (in `web/`; dann `starten <name>`, `status <name>`, `liste`) | [Anleitung](web/anleitung.md), Abschnitt Batch |
| `validation/palm/les_tag/fall_bauen.py` | einen PALM-Fall bauen (statischer und dynamischer Treiber, Namelist) | `$PY validation/palm/les_tag/fall_bauen.py --paket ~/dev/klimacheck_daten/pakete/legacy_hof --jobs ~/dev/_palm_runs/JOBS --fall kc_test --puffer 5 --sonne-ab 30` (weitere: `--szenario`, `--modus oberflaeche`, `--antrieb`, `--kontext`, `--ohne-transpiration`, `--minuten`, `--ensemble`) | [Methode](palm/methode-les-tagesgang.md) |
| PALM-meteo, `palmrun` | Fall rechnen (das schreiben Web und Batch selbst) | `$KC_PMETEO_VENV/bin/pmeteo -c ~/dev/_palm_runs/JOBS/kc_test/kc_test.yaml` und `cd ~/dev/_palm_runs && palmrun -r kc_test $KC_PALMRUN_OPTIONEN` | [Softwarestand](softwarestand.md), Abschnitt 3 |
| `validation/palm/burntest/burntest.py` | Burntest: Robustheit, Rauschen, Sensitivität | `$PY validation/palm/burntest/burntest.py plan`, `… laufen --stufen A`, `… status` | [Burntest](palm/burntest.md) |
| `validation/palm/burntest/auswerten.py` | Burntest-Bericht | `$PY validation/palm/burntest/auswerten.py` | ebd. |
| `validation/palm/burntest/matrix.py` | Matrix der Burntest-Läufe (Modul) | `$PY validation/palm/burntest/matrix.py` zeigt den Plan | ebd. |

## 4. Diagnose und Auswertung

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `validation/palm/les_tag/treiber_pruefen.py` | dynamischen Treiber auf NaN, Inf, Extremwerte prüfen | `$PY validation/palm/les_tag/treiber_pruefen.py ~/dev/_palm_runs/JOBS/<fall>/INPUT/<fall>_dynamic` | [Methode](palm/methode-les-tagesgang.md) |
| `validation/palm/les_tag/nan_pruefen.py` | NaN und Extremwerte je Ausgabezeit einer xy-Datei | `$PY validation/palm/les_tag/nan_pruefen.py <datei_xy.nc>` | ebd. |
| `validation/palm/static_vergleich.py` | zwei statische Treiber vergleichen | `$PY validation/palm/static_vergleich.py A_static B_static` | ebd. |
| `validation/palm/les_tag/vergleich_auswerten.py` | zwei LES-Fälle im Kern vergleichen | `$PY validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS --a kc_tag_v1 --b kc_tag_v2` | [Softwarestand](softwarestand.md), Abschnitt 6 |
| `validation/palm/les_tag/vergleich_oberflaeche.py` | Oberflächenmodus gegen LES im Kern | `$PY validation/palm/les_tag/vergleich_oberflaeche.py --jobs ~/dev/_palm_runs/JOBS --ofl kc_ofl_v1 --tag kc_tag_v1` | ebd. |
| `validation/palm/schattenreichweite.py` | Schattenreichweite je Himmelsrichtung (für den Umgebungsring) | `$PY validation/palm/schattenreichweite.py --breite 50.77 --laenge 8.76 --hoehe 20` | [Schattenkontext](palm/schattenkontext.md) |
| `validation/palm/karte_bodenschnitt.py` | Bodenschnitt eines Laufs als Karten | `$PY validation/palm/karte_bodenschnitt.py <xy.nc> karte.png --stunden 6 12 15` | [Softwarestand](softwarestand.md) |
| `validation/palm/cdf_lesen.py` | NetCDF ohne netCDF4 lesen (Modul) | – | ebd. |

## 5. Dokumentation

| Werkzeug | Zweck | Standardaufruf | Doku |
| --- | --- | --- | --- |
| `scripts/literatur.py` | `literatur.md` aus `literatur.bib` erzeugen | `python3 scripts/literatur.py --write` | [README](../README.md), Dokumentation pflegen |
| `scripts/pruefe_dokumentation.py` | Kennungen, Literatur und Verweise prüfen | `python3 scripts/pruefe_dokumentation.py` | ebd. |
| `web/hilfe_bauen.py` | Hilfeseite der Oberfläche aus den Anleitungen | `python3 web/hilfe_bauen.py` | [web/README.md](../web/README.md) |

Nach jeder Änderung an der Doku: `literatur.py --write`, `pruefe_dokumentation.py`, bei den
Anleitungen auch `hilfe_bauen.py`.

## 6. Abgeschlossene Versuchsskripte (hal2, nur zum Nachvollziehen)

Sie rechnen feste Fälle mit festen Pfaden auf hal2 und dokumentieren, wie die Befunde vom
10./11.11.2026 entstanden ([Verlauf](palm/stand-und-naechste-schritte.md)). Für neue Fragen
Batch oder Burntest verwenden.

| Werkzeug | Befund |
| --- | --- |
| `validation/palm/messreihe/messreihe.sh`, `nacht.sh`, `durchsatz.sh`, `faelle.py`, `auswerten.py` | Laufzeit, Skalierung, Streuung im Oberflächenmodus |
| `validation/palm/les_tag/vergleich_starten.sh` | Puffervergleich Stufe 1 gegen 2 |
| `validation/palm/les_tag/lauf12_starten.sh` | Oberflächenmodus gegen LES, Lauf ohne `winddamp` |
| `validation/palm/les_tag/startzeit_test.sh`, `fpe_test.sh`, `isolieren.sh` | Eingrenzung der LES-Abbrüche (Ursache: Puffer zu klein) |
