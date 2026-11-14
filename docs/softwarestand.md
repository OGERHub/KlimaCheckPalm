# Softwarestand

Stand: 11.11.2026. Diese Datei beschreibt, was im Repo implementiert und
getestet ist, welche externen Programme in welcher Version und mit welchen
Eingriffen verwendet werden und wie ein Lauf entsteht. Die fachliche
Begründung steht in [docs/palm/methode-les-tagesgang.md](palm/methode-les-tagesgang.md).

## 1. Repo: implementierte Bausteine

Aufrufe aller Skripte: [Werkzeuge](werkzeuge.md).

| Datei | Zweck | Tests |
|---|---|---|
| `core/klimacheck_core/standort.py` | Standortpaket im Speicher (`Standort`, `Baum`), Prüfung nach [spec/standortpaket.md](../spec/standortpaket.md), Einlesen aus Dateien | `core/tests/test_palm_treiber.py` |
| `core/klimacheck_core/materialkatalog_v0_1.json` | Materialcodes → PALM-Typen, Kronendichten (Annahmen gekennzeichnet) | ebd. |
| `core/klimacheck_core/palm_treiber.py` | Standortpaket → Felder des statischen Treibers (PIDS) | ebd. |
| `core/klimacheck_core/antrieb.py` | Antrieb wie ENVI-met Simple Forcing: `SimpleForcing` (einstellbare Eingaben), `linearer_tagesgang`, `stundenprofile` (Θ, q, u, v), `synthetic_yaml` (Konfiguration für PALM-meteo) | `core/tests/test_antrieb.py` (Sollwerte der ENVI-met-Dialoge, Parcel-Methode, Feuchte, Wind) |
| `core/klimacheck_core/domain.py` | `h_max` über Szenarien, `vertikales_gitter` (LES-Regel, Gleichheit PALM/PALM-meteo), `puffer_zellen` (Pufferbreiten, Punktzahl auf Vielfaches von 8, Rest auf Lee), `mit_puffer` (homogene Puffer, Kernmaske), `ausschneiden` (dynamisches Gebiet) | `core/tests/test_domain.py` |
| `core/klimacheck_core/vegetation.py` | Vegetation in drei Bearbeitungsstufen (Zellen nach Legacy-Logik, Parameterbaum, PALM-Baum) und Adapter `lad_bad_feld` → PALM-LAD/BAD | `core/tests/test_vegetation.py` (abgezählte Ebenen, kein Laub in Gebäuden; PALM-Baum gleich direktem palm_csd-Aufruf) |
| `core/klimacheck_core/palm_baum.py`, `baumbibliothek.json` | PALM-Bäume über den Baumgenerator von palm_csd [@palm_csd_25_10], zur Laufzeit aus der PALM-Installation (`KC_PALM_CSD`); Vorrang Maßnahme > Baumbibliothek (nur mit Literaturquelle, anfangs leer) > palm_csd-Vorgabe, Herkunft je Parameter | ebd. (braucht scipy, pydantic) |
| `validation/palm/legacy_standort.py` | Legacy-Hof v0.8 (`geometry.json`) → Standort/Standortpaket im Bearbeitungsformat | `validation/palm/test_legacy_standort.py`: PALM-Felder identisch mit `szene_legacy` (Treiber der bisherigen Läufe) |
| `core/klimacheck_core/szenario.py` | Szenario = Ist-Standort + Maßnahmenliste (Belag Kreis/Rechteck, Baum setzen/entfernen), Prüfung je Maßnahme | `core/tests/test_szenario.py` (abgezählte Zellen, Ist unverändert, Fehlerfälle) |
| `validation/palm/schulhof_synthetisch.py` | statischer Treiber der Legacy-Szene v0.8 bzw. einer synthetischen Szene | – |
| `validation/palm/les_tag/fall_bauen.py` | LES-Tagesfall aus Legacy-Static-Driver (`--quelle`) oder Standortpaket (`--paket`, optional `--szenario`, `--hmax`): Puffer, `crs`, Namelist, PALM-meteo-Konfiguration, Kernmaske, `<fall>_fall.json` | `validation/palm/les_tag/test_fall_bauen.py` (netCDF4, pyproj; Lauf `kc_tag_p1`) |
| `site/gemeinsam/scripts/gpkg_anlegen.py` | leeres Kartierungs-GeoPackage mit allen Ebenen (rekonstruiert aus QGIS-Projekt und Importskripten) | `site/gemeinsam/tests/` |
| `site/gemeinsam/scripts/standortpaket_exportieren.py` | Kartierung → Standortpaket (GeoTIFFs, `gebaeude.gpkg`, `baeume.gpkg`, `paket.json`, `export_bericht.json`), Prüfung mit `standort.pruefe` | `site/gemeinsam/tests/test_standortpaket.py` (fiona, rasterio, geopandas) |
| `install/installieren.sh`, `01_`–`04_*.sh`, `pruefen.sh`, `daten_packen.sh` | Einrichtung auf einem anderen Rechner: Systempakete, PALM 25.10.1 (Prüfsumme), PALM-meteo mit Patch, venv, Umgebungsdatei, Prüfung mit Rauchtest ([install/README.md](../install/README.md)); noch auf keinem frischen Rechner ausgeführt | `install/pruefen.sh` |
| `web/klimacheck_web/batch.py` | Batchläufe: Fälle reservieren, Szenario/Wetter einfrieren, Startskript mit Klartext-Befehlen, `batch.log`, Status; CLI `python3 -m klimacheck_web.batch` | `web/tests/test_batch.py` (Ablauf mit Attrappen für fall_bauen, pmeteo, palmrun) |
| `validation/palm/burntest/burntest.py`, `matrix.py`, `auswerten.py` | Burntest: Matrix kurzer PALM-Läufe (Robustheit, Rauschen über `ensemble_member_nr`, Sensitivität), Läufer mit Warten auf belegten Rechner, Bericht ([palm/burntest.md](palm/burntest.md)) | `validation/palm/burntest/test_burntest.py` |
| `site/standort.sh`, `site/gemeinsam/scripts/standort_konfig.py` | ein Einstieg für alle Standorte; Landesadapter nach `land` in `standort.json` ([site/README.md](../site/README.md)) | `site/gemeinsam/tests/test_standort_sh.py`, `test_land_he.py` |
| `site/gemeinsam/scripts/land_he.py`, `land_nrw.py`, `quellen.py` | Landesadapter HE (Steinmühle): INSPIRE-3D-Gebäude (WFS), ALKIS vereinfacht (Featuretyp aus Capabilities), OSM; Hof-Umriss noch provisorisch | `site/gemeinsam/tests/test_land_he.py`, `test_land_nrw.py` (Teile brauchen fiona, geopandas) |
| `web/klimacheck_web/` | Weboberfläche 0.6.1 (Versionsnummer nur in `server.py`, Test prüft Titel und Anleitungen): Standort, Szenarien (Export/Import), drei Vegetationsstufen, Meteo-Profile, Modus LES oder Oberfläche, Fallbau/-start (ein Lauf zur Zeit, Fortschritt aus `RUN_CONTROL`), Ergebnisse und Differenzen zur gleichen Ortszeit, Aktionsprotokoll und Lauf-Logs ([Anleitung](web/anleitung.md)) | `web/tests/test_web.py` |
| `validation/palm/les_tag/vergleich_auswerten.py`, `vergleich_oberflaeche.py` | Kernvergleich zweier LES-Fälle; Oberflächenmodus (Vorlauf) gegen LES | – |
| `validation/palm/cdf_lesen.py`, `karte_bodenschnitt.py`, `messreihe/` | Auswertung, Messreihe des Oberflächenmodus | – |
| `scripts/literatur.py`, `scripts/pruefe_dokumentation.py` | Literaturliste aus `literatur.bib`; Prüfung von Kennungen und Verweisen | – |

Gemeinsame venv für Strang 2: `bash scripts/venv_anlegen.sh --test` (Repo-`.venv`, führt alle Tests aus);
`bash install/pruefen.sh` prüft zusätzlich PALM, PALM-meteo und Pfade.

Tests, gezählt am 11.11.2026 in einer Umgebung nur mit numpy (übersprungen = braucht Zusatzpakete):

| Suite | Tests | ohne Zusatzpakete |
|---|---|---|
| `core/tests` | 45 | 41 bestanden, 4 übersprungen (rasterio, palm_csd) |
| `web/tests` | 21 | 17 bestanden, 4 übersprungen (netCDF4, pythermalcomfort) |
| `validation/palm/burntest/test_burntest.py` | 14 | 13 bestanden, 1 übersprungen (palm_csd) |
| `validation/palm/les_tag/test_fall_bauen.py`, `validation/palm/test_legacy_standort.py` | – | brauchen netCDF4, pyproj |
| `site/*/tests` | – | brauchen fiona, rasterio, geopandas |

Die Suiten mit Zusatzpaketen laufen mit der Repo-venv auf dem Rechenrechner (`install/pruefen.sh`).

## 2. Externe Programme (außerhalb des Repos)

| Programm | Version | Ort | Eingriffe |
|---|---|---|---|
| PALM | 25.10.1, Commit `d0c15822` | Quelle `~/dev/_palm_src`, Build `~/dev/_palm_build`, Läufe `~/dev/_palm_runs` | keine; Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` (CMake 4) |
| PALM-meteo | Version aus PALM 25.10.1 (`packages/dynamic_driver/palm_meteo`), installiert als `0+palm25.10.1` | `~/dev/_palm_meteo` mit `.venv` | zwei Patches, siehe unten |
| PALM-meteo 2.8.2 (PyPI) | nur zum Vergleich entpackt | `~/dev/_palm_meteo_282` | – ; beide Fehler auch dort vorhanden |

Patches unter `~/dev/_palm_runs/patches/`:

- `palmmeteo_synthetic_interp_next_time.patch`: behebt den TypeError bei
  Zeitreihen mit mehr als zwei Zeitpunkten.
- `palmmeteo_setup_stretch_wie_palm.patch`: Beginn der Streckung wie in PALM
  (`init_grid.f90`).
- `ISSUE_palmmeteo_entwurf.md`: Entwurf der Meldung an die Entwickler, nicht eingereicht.

Installation von PALM-meteo (Kopie aus dem PALM-Baum, ohne Git):

```bash
cp -r ~/dev/_palm_src/palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/dynamic_driver/palm_meteo ~/dev/_palm_meteo
cd ~/dev/_palm_meteo && python3 -m venv .venv && . .venv/bin/activate
pip install --upgrade pip
SETUPTOOLS_SCM_PRETEND_VERSION=0+palm25.10.1 pip install -e .
# danach die beiden Patches einspielen (patch -p0 im Ordner palmmeteo_stdplugins)
```

PALM-Code (GPLv3) und PALM-meteo (GPL-3.0) bleiben außerhalb des Repos
([ADR 0002](adr/0002-palm-vorrang.md)).

## 3. Ablauf eines LES-Tagesfalls

```text
statischer Treiber (Legacy-Szene)          SimpleForcing (Tmin/Tmax, rH, Wind)
            │                                        │
            ▼                                        ▼
  fall_bauen.py ── Puffer, crs, Gitter (domain.py) ── synthetic_yaml (antrieb.py)
            │                                        │
            ├── INPUT/<fall>_static                  └── <fall>.yaml
            ├── INPUT/<fall>_p3d                              │
            └── <fall>_kern.npy                               ▼
                                                     pmeteo  →  INPUT/<fall>_dynamic
                                      │
                                      ▼
                    palmrun -c gfortran_default -r <fall> -a "d3#" -X 8
```

```bash
cd ~/dev/_palm_meteo && . .venv/bin/activate
python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
  --quelle ~/dev/_palm_runs/JOBS/kc_les_0721/INPUT/kc_les_0721_static \
  --jobs ~/dev/_palm_runs/JOBS --fall kc_tag_p1 --stufe 1
pmeteo -c ~/dev/_palm_runs/JOBS/kc_tag_p1/kc_tag_p1.yaml
cd ~/dev/_palm_runs
palmrun -c gfortran_default -r kc_tag_p1 -a "d3#" -X 8 -v -z < /dev/null > kc_tag_p1.log 2>&1
```

Aus einem Standortpaket (Strang 2, siehe Abschnitt 7):

```bash
python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
  --paket <paketordner> [--szenario plan.json] --hmax <h_max aller Szenarien> \
  --jobs ~/dev/_palm_runs/JOBS --fall kc_hel_ist_1 --stufe 1
```

Optionen von `fall_bauen.py`:

- `--stufe 1|2|3`: Puffer 1/1/0,5, 2/3/1 oder 5/10/2,5 · h_max;
- `--tag`, `--von`, `--bis`: LES-Fenster in Ortszeit, Vorgabe 8–18 Uhr;
- `--utc-versatz`: Vorgabe 2 (MESZ);
- `--sonne-ab 30`: LES-Fenster = Sonnenhöhe über 30° (Projektentscheidung 11.11.2026), mit der
  Sonnenformel von PALM (`antrieb.sonnenhoehe`), auf volle Stunden gerundet. Köln, 20. Juli: 09:04–18:01 MESZ → 9–18 Uhr;
- `--ohne-winddamp`;
- `--paket`, `--szenario`, `--hmax`: Szene aus Standortpaket, Maßnahmen, h_max über alle Szenarien;
- `--unvollstaendige-baeume-weglassen`: sonst Abbruch bei Bäumen ohne vollständige Maße;
- `--antrieb profil.json`: Meteo-Profil (SimpleForcing-Felder), sonst heißer Tag;
- `--modus oberflaeche`: nur Vorlauf bis Fensterende mit Ausgabe im Vorlauf, kein dynamischer Treiber.

## 4. Stand der Läufe

| Lauf | Zweck | Ergebnis |
|---|---|---|
| `kc_meteo_tag` | PALM-meteo `synthetic` mit stündlichem Tagesgang | nach Patch fehlerfrei; Θ, q und u am Rand geprüft (u unter 7 m durch `winddamp` gedämpft) |
| `kc_tag_p1` (30 min LES ab 08 Uhr) | erster LES-Tagesfall, Puffer Stufe 1, 136 × 120 × 56 | lief; Vorlauf 24 h in rund 2 min, Zeitschritt 0,24–0,29 s |
| `kc_tag_v1`, `kc_tag_v2` | Puffervergleich Stufe 1 gegen 2 (Legacy-Static-Driver) | Kernmittel unter den Schwellen (Abschnitt 6) |
| `kc_legacyho_ist_les_1` … `_4` | LES aus dem Standortpaket, Puffer Stufe 1 | Abbruch mit SIGFPE im ersten LES-Schritt; Ursache: Puffer zu klein |
| `kc_legacyho_ist_les_5` | LES aus dem Standortpaket, Puffer Stufe 3 (= Faktor 5), 328 × 176 | stabil; 26 min LES gerechnet (etwa 2,1 min Wandzeit je LES-Minute), dann vom Projektleiter beendet |
| `kc_legacyho_*_ofl_1` | Oberflächenmodus Ist und Pläne | fertig; T_mrt und UTCI erst in neu gebauten Fällen |

## 5. Offene Punkte (Stand 11.11.2026, 22 Uhr)

Erledigt seit der letzten Fassung: Puffer-Testreihe und Ursache der LES-Abbrüche (Puffer zu klein,
Vorgabe jetzt Faktor 5); Lauf ohne `winddamp` (kein nachweisbarer Einfluss im Hof); T_mrt und UTCI im
Oberflächenmodus; Begrünung, Umgebungsring, Schatten, Batch, Installation, Hessen-Adapter.

Offen:

- **Burntest rechnen** (Stufe A etwa 6 h, B 11 h, C 18 h; [palm/burntest.md](palm/burntest.md)). Erst danach
  Rauschschwellen für Differenzkarten; erste PALM-Läufe mit Fassaden- und Dachbegrünung.
- **Voller LES-Tag aus einem Standortpaket** mit Puffer-Faktor 5 (Laufzeit, Stabilität über 9 h).
- **Steinmühle:** echter Hof-Umriss, Import auf hal2 ausführen, Gelände (DGM) noch nicht übernommen.
- **Helios:** realer Export und erster Lauf aus dem Paket.
- **Installation** auf einem frischen Rechner noch nicht ausgeführt ([install/README.md](../install/README.md)).
- **Tests mit Zusatzpaketen** (site, `test_fall_bauen.py`, Batch gegen echtes palmrun) auf hal2 ausführen.
- Oberflächenmodus: T_mrt (`rtm_mrt`) und nachberechnete UTCI noch nicht gegen BIO einer LES verglichen.
- Flächige Vegetation (Vegetationshöhenraster, LAD-Profil nach palm_csd) noch nicht angebunden;
  Baumbibliothek mit Literaturquellen füllen; Sonnensegel im statischen Treiber.
- Wetterzeitreihe im Oberflächenmodus (Eingriff in PALM), zurückgestellt.
- Unabhängige Gegenprobe des statischen Treibers mit SanDyPALM (optional, [palm/decisions.md](palm/decisions.md)).
- PALM-meteo-Korrekturen an die PALM-Gruppe melden.
- ENVI-met-Pflanzendaten bleiben nur in `legacy/`.
- **ENVI-met-Adapter** ([envimet-adapter.md](envimet-adapter.md)): INX-Leser und Regeln für alle Klassen stehen, das Liebig-Modell wird lückenlos übersetzt; Korrekturen der Materialliste stehen auch in der ENVI-met-Projektdatenbank, das Stonemill-Modell hat Schul-/Bürobauteile, Ufergehölz als frei belegbare Gehölzfläche und wird vollständig übersetzt ([Beispielrechnung](envimet-wirksamkeit.md)); Drehsinn bestätigt und Liebig-Ursprung eingepasst (15,6 m Versatz in der INX korrigiert), beide Modelle als Standortpaket gebaut und geprüft; offen sind Literatur-LAI für Picea, Juglans, Salix, Malus, Schreiben des statischen Treibers auf hal2 und ein PALM-Prüflauf.

## 6. Vergleichslauf Puffer (Stand 11.11.2026, 10:30)

- Start (Skript am 14.11.2026 gelöscht, im git-Verlauf): `validation/palm/les_tag/vergleich_starten.sh` baut `kc_tag_v1` (Stufe 1) und `kc_tag_v2` (Stufe 2) mit LES von 12–13 Uhr und rechnet beide nacheinander.
- Auswertung: `validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS`. Sie vergleicht im Kern Θ, Windbetrag (1,5 m, Mittel über das letzte Intervall), T_mrt und UTCI (BIO) mit den Schwellen 0,2 K, 0,1 m/s, 1 K und 1 K (Projektentscheidung).
- Der erste Startversuch brach ab. Ursache war ein Fehler in `fall_bauen.py`: Die Hilfsvariable der Rundungsschleife hieß wie der Ausgabepfad und überschrieb ihn, sodass der Treiber unter dem Namen der Punktzahl (z. B. `120`) ins aktuelle Verzeichnis geschrieben wurde. Behoben.
- Ausgabenamen: In der Datei `*_av_xy` heißen die Mittelwerte `theta_xy`, `u_xy`, `v_xy`, ohne den Zusatz `_av`.
- `kc_tag_v1` (Stufe 1, LES 12–13 Uhr) ist fertig: über die ganze Stunde stabil, Zeitschritt um 0,24 s, maximale Geschwindigkeiten unter 4 m/s. Die Ergebnisse sind laut Sichtprüfung des Projektleiters plausibel. Der Lauf war etwa 12 % schneller als nach `kc_tag_p1` erwartet. `kc_tag_v2` (Stufe 2) folgt automatisch.
- Puffervergleich ausgewertet: Stufe 1 reicht für die Ergebnisse, alle Kernmittel unter den Schwellen; für die Stabilität der Tages-LES mit Standortpaket aber zu klein (Nachtrag in der Methode), Vorgabe jetzt Faktor 5. Bericht: [validation/ergebnisse/2026-11-11_puffervergleich](../validation/ergebnisse/2026-11-11_puffervergleich/bericht.md).
- **Vorbereitet (11.11.2026, 13:25; Skript am 14.11.2026 gelöscht):** `validation/palm/les_tag/lauf12_starten.sh` rechnet nacheinander:
  - `kc_ofl_v1`: Oberflächenmodus-Referenz zu `kc_tag_v1` mit gleichem statischem Treiber und Tag, Spinup-Sinus 28 ± 7 °C, Wind fest 2 m/s, Boden 301,15 K und 0,25 wie im Treiber, Ende 13 Uhr MESZ;
  - `kc_tag_v1_ow`: wie `kc_tag_v1`, aber ohne `winddamp`.
  - Wenn beide fertig sind, legt das Skript `~/dev/_palm_runs/LAUF12_FERTIG` an.
  - Danach folgt separat der Tageslauf `kc_tag_tag` (08–18 Uhr). Ob er mit oder ohne `winddamp` rechnet, entscheidet `kc_tag_v1_ow`.

## 7. Strang 2: Datenweg und Weboberfläche (Stand 11.11.2026)

```text
helios-autoimport (LoD2, OSM, ALKIS, Bäume) → QGIS-Nachdigitalisierung (_edit-Ebenen)
   → modellkarte_aktualisieren.py (modell_materialien)
   → standortpaket_exportieren.py  →  Standortpaket
   → web: Szenarien (core.szenario)  →  fall_bauen.py --paket --szenario --hmax
   → pmeteo, palmrun  →  web: Ergebnisse im Kern, Differenz Plan − Ist
```

- Das Kartierungs-GeoPackage `data/helios_kartierung.gpkg` war nie im Repository
  (`data/` ist ignoriert); Importer und Tests setzten es voraus. `gpkg_anlegen.py`
  legt es aus dem Ebenen-/Feldbestand des QGIS-Projekts
  `site/qgis-stand-2026-10-30` an; `land_nrw.py` ruft es auf, wenn die
  Datei fehlt. Ein vorhandenes GeoPackage wird nie überschrieben.
- Zuordnung beim Export: Herkunft 1/2/3 aus dem Status in `modell_materialien`;
  Gebäudezellen Code 0 mit Herkunft 2 (amtliche LoD2-Geometrie, ungeprüft);
  Gebäudehöhe = LoD2 `measuredHeight` je Gebäude (keine Dachform);
  Kronen aus `kronen_edit` (Radius des flächengleichen Kreises), Punkte aus
  `baeume_edit` (`krone_m` als Durchmesser gelesen, Annahme). Referenzbäume nur auf
  Wunsch. Fehlendes (Höhe, Kronenansatz, Dichte) wird gemeldet, nicht ergänzt.
  `baeume_edit` hat kein Feld für den Kronenansatz; Punktbäume sind daher
  unvollständig, bis sie als Krone in `kronen_edit` erfasst sind.
- Lage `breite`/`laenge` = Südwestecke des Rasters (PALM `origin_lat/lon`); beim Fallbau
  wird sie für die gepufferte Domain aus `origin_x/y` neu berechnet.
- Ausgeführt in dieser Sitzung: `core`-Tests (30) und Ablage-Tests der Weboberfläche (3).
  Nicht ausgeführt, weil fiona/rasterio/geopandas/netCDF4/fastapi in den
  verfügbaren Umgebungen fehlen: `test_standortpaket.py`, `test_autoimport.py`,
  `test_fall_bauen.py`, der Ergebnis-Test und der Serverstart. Diese sind auf hal2
  auszuführen, bevor ein Ergebnis darauf aufbaut.
