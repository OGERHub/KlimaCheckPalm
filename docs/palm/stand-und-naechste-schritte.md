# PALM-Strang: Verlauf 10./11.11.2026

> **Verlauf, nicht mehr fortgeschrieben.** Offene Punkte stehen im [Arbeitsstand](../../STATE.md). Am Ende: die Abschnitte 3–7 des Softwarestands vom 11.11.2026, am 14.11.2026 hierher verschoben. Die Messwerte unten (Skalierung, Streuung, Kernbindung) gelten weiter.

> **Neuester Stand (11.11.2026, 10 Uhr):** LES-Tagesgang über Offline-Nesting, siehe [methode-les-tagesgang.md](methode-les-tagesgang.md), [ADR 0003](../adr/0003-les-tagesgang-offline-nesting.md) und [Softwarestand](../../STATE.md#software). Die Abschnitte unten beschreiben den Stand davor.

Stand: 11.11.2026, 01 Uhr. Übergabe für die nächste Arbeitssitzung.

## Erreicht

- PALM 25.10.1 (Commit `d0c15822`) auf hal2 gebaut (`~/dev/_palm_build`, Quelle
  `~/dev/_palm_src`, Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` wegen CMake 4).
  `palmtest urban_environment` besteht den Referenzvergleich.
- Oberflächenmodus (Spinup ohne Atmosphäre) ist der Weg für Variante B
  ([Audit](audit.md), [Entscheidungen](decisions.md)).
- Legacy-Szene v0.8 auf 100 × 100 m bei 1 m: ein Tag in 92 s CPU-Zeit mit
  8 Prozessen (401,8 s mit 2). Mehr als 8 Prozesse bringen bei dieser Größe
  nichts. Strahlung alle 300 s statt 60 s: 65,9 s. Sichtfaktoren aus Datei:
  Initialisierung 0,3 statt 8,6 s. Bericht:
  [validation/ergebnisse/2026-11-10_palm_oberflaechenmodus](../../validation/ergebnisse/2026-11-10_palm_oberflaechenmodus/bericht.md).
- Ergebnisse geprüft: Tagesgang und Schatten plausibel; ein Punktwert
  (309,091 K) mit ncview unabhängig bestätigt. Modelltag ist der 30. Juni,
  nicht der 1. Juli (Spinup endet am Startzeitpunkt).
- RANS `tke-l` bei 1 m: Zeitschritt 0,034 s, diffusionsbegrenzt; rund
  0,28-fache Echtzeit auf 2 Kernen.
- Werkzeuge im Repo: `validation/palm/schulhof_synthetisch.py` (Treiber aus
  Legacy-Szene), `cdf_lesen.py` (NetCDF ohne netCDF4), `karte_bodenschnitt.py`,
  `messreihe/` (Fälle, Nachtlauf, Durchsatz, Auswertung).
- Datenschnittstelle: `core/klimacheck_core/` (Standortpaket prüfen,
  Materialkatalog 0.1, Adapter zum Static Driver), 9 Tests;
  `spec/standortpaket.schema.json`.

## Läuft / liegt bereit

- Nachtlauf (`~/dev/_palm_runs/messreihe/nacht.sh`, Log `nacht.log`): erst
  RANS-/LES-Fenster, dann Kernbindung P/E, Wiederholungen, 300 × 200 m,
  Durchsatz, Auswertung. Fertig, wenn `ergebnisse/NACHTLAUF_FERTIG` existiert.
- Vor dem Nachtlauf beendete Fälle: `m_x8`, `m_x16`, `m_svfin`, `m_rad300`,
  `m_ref1`, `m_ray`, `m_dx2` (22 s Wandzeit).

## Nächste Schritte (Reihenfolge)

1. Nachtlauf auswerten: `zusammenfassung.md/.json` lesen, Differenzkarten der
   Abstriche gegen `m_x8` zeichnen, RANS/LES-Fenster bewerten, Messbericht
   und `messwerte.json` nachführen.
2. Annahmen der Prüfszene ersetzen: Gebäudetyp Schule (office 1951–2000),
   Kronendichte aus Katalog statt 1,0 m²/m³ über die ganze Krone.
3. Ersten echten Standort rechnen: Helios-Import (`site/helios-autoimport`)
   als Standortpaket exportieren (GeoTIFF + `paket.json` nach Schema), dann
   `core/klimacheck_core/palm_treiber.py` → Static Driver → Oberflächenmodus.
   Läuft in der Helios-Umgebung (rasterio, geopandas, netCDF4).
4. Wetterantrieb: Patch an `time_integration_spinup.f90` (pt, q, Wind aus
   Zeitreihe statt Sinusformel) und `radiation_control` (`external` auch im
   Spinup), dazu Einleser für TRY/EPW. GPLv3-Patch, getrennt im Repo führen. **Überholt:** Entscheidung
   13.11.2026, PALM wird nicht gepatcht ([Arbeitsstand](../../STATE.md), Merkzettel).
5. Szenariomanager auf dem Standortpaket, danach Oberfläche (asynchrone
   Läufe; Server mit mehreren 8-Kern-Läufen parallel).

## Bekannte Grenzen

- Oberflächenmodus: Luft und Wind vorgegeben; keine lokale Kühlung durch
  Bäume, kein Windschutz. RANS-/LES-Fenster oder URock als Ergänzung.
- PCM-Transpiration ohne Kopplung an den LSM-Bodenspeicher (feste Werte).
- RTM unterstützt zyklische Ränder nicht (Warnung RAD0031). LES und RANS behalten ihren Puffer; die Oberflächenrechnung hat seit 25.12.2026 einen schmalen Rasenrand (mindestens 10 m bis zur ausgewerteten Fläche, außen mindestens 2 m Rasen; DECISIONS „Schmaler Rand“, domain.rand_oberflaeche).
- Kernbindung: `taskset` wird von mpirun übergangen; Bindung über
  `mpirun --cpu-set` in eigenen Konfigurationen (`gfortran_P`, `gfortran_E`).

## Erste Serie ausgewertet (11.11.2026, 01:20)

Bezug `m_x8` (8 Prozesse, 92,2 s CPU). Abweichung der Oberflächentemperatur
über alle Stunden und Zellen:

| Fall | CPU s | RMSE K | max. |ΔT| K |
| --- | --- | --- | --- |
| 16 Prozesse / E-Kerne / Sichtfaktoren aus Datei | 92,7–98,7 | 0,00 | 0,00 |
| Strahlung alle 300 s | 65,9 | 0,21 | 11,8 |
| 1 Reflexion | 88,9 | 0,01 | 0,18 |
| gröberes Raytracing (40/20) | 66,4 | 0,42 | 34,9 |
| 2-m-Gitter (gegen 2 × 2 gemittelten Bezug) | 14,3 | 1,95 | 34,2 |

Ergebnisse sind unabhängig von Prozesszahl und Zerlegung. Atmosphärenfenster
(15 min ab 12 UTC, 8 Prozesse): RANS `tke-l` 1594 s CPU, Zeitschritt 0,03 s;
RANS `tke-e` numerisch kollabiert (Zeitschritt bis 0,0002 s, Ende nach 0,56 s
Modellzeit, trotzdem als ok gemeldet); LES 174 s CPU, Zeitschritt 0,38 s.
In beiden lauffähigen Fenstern steigt θ bodennah in 15 min um rund 3,5 K;
die Fenster sind nicht stationär. Offen: RMSE um 12 UTC (Zeitabgleich in
`auswerten.py` zu eng, Toleranz 1 s gegen Ausgabezeiten mit Versatz).

## Vorbereitet: LES mit offenen Rändern und TRY-Antrieb (11.11.2026, 01:30)

RANS ist für 1 m verworfen (Zeitschritt diffusionsbegrenzt, `tke-e` instabil).
Fälle `kc_les_0720` und `kc_les_0721` in `~/dev/_palm_runs/JOBS/`: Werte aus
`try2015.FOX` (ENVI-met-JSON-Forcing; Datumsangaben 2018, Zeit MEZ), 13 MEZ =
12 UTC. 21.07.: 32,5 °C, 8,2 g/kg, 3,0 m/s aus 187°; 20.07.: 27,6 °C,
8,9 g/kg, 2,1 m/s aus 139°. Offene Ränder auf der Luv- und Leeseite,
LES `1.5-order`, 30 min. Annahmen: höhenkonstantes Anfangs-/Einströmprofil
(nur 2-m- und 10-m-Werte in der TRY), Vorlauf-Sinus an TRY-Min/Max angepasst,
Klarhimmel. Für echte Profile: ERA5.

## Nachtlauf ausgewertet (11.11.2026, 08:30)

- Streuung: Wiederholungen von `m_x8` 99,0 und 98,9 s CPU gegen 92,2 s;
  Felder identisch (RMSE 0,00 K). Laufzeitunterschiede unter rund 10 % sind
  nicht belastbar.
- Skalierung bleibt auch auf 300 × 200 m flach: 778,8 / 789,9 / 750,7 s CPU
  bei 8 / 16 / 24 Prozessen (100 × 100 m: 92,2 s bei 8, 85,2 s bei 20).
  Durchsatz: drei gleichzeitige 8er-Läufe brauchen je 189–206 s statt 92 s;
  zusammen 217 s Wandzeit statt rund 300 s nacheinander. Befund passt zu einer
  gemeinsamen Grenze (Speicherbandbreite oder Leistungsbudget des Laptops);
  welche, ist nicht gemessen (Taktfrequenz während des Laufs mitschreiben).
- Kernbindung wirkungslos: auch mit `mpirun --cpu-set … --bind-to hwthread`
  liefen die P-Prozesse auf E-Kernen (`kerne.txt`); E-Läufe brachen ab. Der
  Vergleich P/E ist damit nicht durchgeführt.
- RMSE um 12 UTC: Strahlung alle 300 s 0,04 K (Fehler entstehen bei schnell
  wandernden Schatten morgens und abends), gröberes Raytracing 0,89 K,
  2-m-Gitter 3,27 K.
- LES mit offenen Rändern in beiden Richtungen lehnt PALM ab (PAC0260).
  Korrigiert: Einströmung von Süden (`bc_ns = 'dirichlet/radiation'`),
  zyklisch in x, `psolver = 'multigrid'`.

## Softwarestand vom 11.11.2026, Abschnitte 3–7 (Verlauf)

Relative Verweise unten gelten ab `docs/`; Befehle mit `--quelle` und die Versuchsskripte sind überholt.

### S3. Ablauf eines LES-Tagesfalls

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
  --jobs ~/dev/_palm_runs/JOBS --fall kc_tag_p1 --puffer 2
pmeteo -c ~/dev/_palm_runs/JOBS/kc_tag_p1/kc_tag_p1.yaml
cd ~/dev/_palm_runs
palmrun -c gfortran_default -r kc_tag_p1 -a "d3#" -X 8 -v -z < /dev/null > kc_tag_p1.log 2>&1
```

Aus einem Standortpaket (Strang 2, siehe Abschnitt 7):

```bash
python3 ~/dev/klimacheck/validation/palm/les_tag/fall_bauen.py \
  --paket <paketordner> [--szenario plan.json] --hmax <h_max aller Szenarien> \
  --jobs ~/dev/_palm_runs/JOBS --fall kc_hel_ist_1 --puffer 2
```

Optionen von `fall_bauen.py`:

- `--puffer F`: Pufferfaktor, Vorgabe 2,0; LES je Seite aus dem Wind, Oberfläche und RANS luv F, lee 2F, seitlich F/2 · h_max
  (DECISIONS W3, creu 23.12.2026; die Pufferstufe `--stufe` entfällt, die Läufe in S4 rechneten noch mit ihr);
- `--tag`, `--von`, `--bis`: LES-Fenster in Ortszeit, Vorgabe 8–18 Uhr;
- `--utc-versatz`: Vorgabe 2 (MESZ);
- `--sonne-ab 30`: LES-Fenster = Sonnenhöhe über 30° (Projektentscheidung 11.11.2026), mit der
  Sonnenformel von PALM (`antrieb.sonnenhoehe`), auf volle Stunden gerundet. Köln, 20. Juli: 09:04–18:01 MESZ → 9–18 Uhr;
- `--ohne-winddamp`;
- `--paket`, `--szenario`, `--hmax`: Szene aus Standortpaket, Maßnahmen, h_max über alle Szenarien;
- `--unvollstaendige-baeume-weglassen`: sonst Abbruch bei Bäumen ohne vollständige Maße;
- `--antrieb profil.json`: Meteo-Profil (SimpleForcing-Felder), sonst heißer Tag;
- `--modus oberflaeche`: nur Vorlauf bis Fensterende mit Ausgabe im Vorlauf, kein dynamischer Treiber.

### S4. Stand der Läufe

| Lauf | Zweck | Ergebnis |
|---|---|---|
| `kc_meteo_tag` | PALM-meteo `synthetic` mit stündlichem Tagesgang | nach Patch fehlerfrei; Θ, q und u am Rand geprüft (u unter 7 m durch `winddamp` gedämpft; berichtigt 25.12.2026: `winddamp` wirkt nur auf den Startwind neben Hindernissen, `palmmeteo_stdplugins/winddamp.py`) |
| `kc_tag_p1` (30 min LES ab 08 Uhr) | erster LES-Tagesfall, Puffer Stufe 1, 136 × 120 × 56 | lief; Vorlauf 24 h in rund 2 min, Zeitschritt 0,24–0,29 s |
| `kc_tag_v1`, `kc_tag_v2` | Puffervergleich Stufe 1 gegen 2 (Legacy-Static-Driver) | Kernmittel unter den Schwellen (Abschnitt 6) |
| `kc_legacyho_ist_les_1` … `_4` | LES aus dem Standortpaket, Puffer Stufe 1 | Abbruch mit SIGFPE im ersten LES-Schritt; Ursache: Puffer zu klein |
| `kc_legacyho_ist_les_5` | LES aus dem Standortpaket, Puffer Stufe 3 (= Faktor 5), 328 × 176 | stabil; 26 min LES gerechnet (etwa 2,1 min Wandzeit je LES-Minute), dann vom Projektleiter beendet |
| `kc_legacyho_*_ofl_1` | Oberflächenmodus Ist und Pläne | fertig; T_mrt und UTCI erst in neu gebauten Fällen |

### S5. Offene Punkte (Stand 11.11.2026, 22 Uhr)

Erledigt seit der letzten Fassung: Puffer-Testreihe und Ursache der LES-Abbrüche (Puffer zu klein,
Vorgabe jetzt Faktor 5); Lauf ohne `winddamp` (kein nachweisbarer Einfluss im Hof); T_mrt und UTCI im
Oberflächenmodus; Begrünung, Umgebungsring, Schatten, Batch, Installation, Hessen-Adapter.

Offen:

- **Burntest rechnen** (Stufe A etwa 6 h, B 11 h, C 18 h; [palm/burntest.md](burntest.md)). Erst danach
  Rauschschwellen für Differenzkarten; erste PALM-Läufe mit Fassaden- und Dachbegrünung.
- **Voller LES-Tag aus einem Standortpaket** mit Puffer-Faktor 2 (Vorgabe seit 14.11.; Laufzeit, Stabilität über 9 h).
- **Steinmühle:** echter Hof-Umriss, Import auf hal2 ausführen, Gelände (DGM) noch nicht übernommen.
- **Helios:** realer Export und erster Lauf aus dem Paket.
- **Installation** auf einem frischen Rechner noch nicht ausgeführt ([install/README.md](../../install/README.md)).
- **Tests mit Zusatzpaketen** (site, `test_fall_bauen.py`, Batch gegen echtes palmrun) auf hal2 ausführen.
- Oberflächenmodus: T_mrt (`rtm_mrt`) und nachberechnete UTCI noch nicht gegen BIO einer LES verglichen.
- Flächige Vegetation (Vegetationshöhenraster, LAD-Profil nach palm_csd) noch nicht angebunden;
  Baumbibliothek mit Literaturquellen füllen; Sonnensegel im statischen Treiber.
- Wetterzeitreihe im Oberflächenmodus (Eingriff in PALM), zurückgestellt.
- Unabhängige Gegenprobe des statischen Treibers mit SanDyPALM (optional, [palm/decisions.md](decisions.md)).
- PALM-meteo-Korrekturen an die PALM-Gruppe melden.
- ENVI-met-Pflanzendaten bleiben nur in `legacy/`.
- **ENVI-met-Adapter** ([envimet-adapter.md](../envimet-adapter.md)): INX-Leser und Regeln für alle Klassen stehen, das Liebig-Modell wird lückenlos übersetzt; Korrekturen der Materialliste stehen auch in der ENVI-met-Projektdatenbank, das Stonemill-Modell hat Schul-/Bürobauteile, Ufergehölz als frei belegbare Gehölzfläche und wird vollständig übersetzt ([Beispielrechnung](../envimet-wirksamkeit.md)); Drehsinn bestätigt und Liebig-Ursprung eingepasst (15,6 m Versatz in der INX korrigiert), beide Modelle als Standortpaket gebaut und geprüft; offen sind Literatur-LAI für Picea, Juglans, Salix, Malus, Schreiben des statischen Treibers auf hal2 und ein PALM-Prüflauf.

### S6. Vergleichslauf Puffer (Stand 11.11.2026, 10:30)

- Start (Skript am 14.11.2026 gelöscht, im git-Verlauf): `validation/palm/les_tag/vergleich_starten.sh` baut `kc_tag_v1` (Stufe 1) und `kc_tag_v2` (Stufe 2) mit LES von 12–13 Uhr und rechnet beide nacheinander.
- Auswertung: `validation/palm/les_tag/vergleich_auswerten.py --jobs ~/dev/_palm_runs/JOBS`. Sie vergleicht im Kern Θ, Windbetrag (1,5 m, Mittel über das letzte Intervall), T_mrt und UTCI (BIO) mit den Schwellen 0,2 K, 0,1 m/s, 1 K und 1 K (Projektentscheidung).
- Der erste Startversuch brach ab. Ursache war ein Fehler in `fall_bauen.py`: Die Hilfsvariable der Rundungsschleife hieß wie der Ausgabepfad und überschrieb ihn, sodass der Treiber unter dem Namen der Punktzahl (z. B. `120`) ins aktuelle Verzeichnis geschrieben wurde. Behoben.
- Ausgabenamen: In der Datei `*_av_xy` heißen die Mittelwerte `theta_xy`, `u_xy`, `v_xy`, ohne den Zusatz `_av`.
- `kc_tag_v1` (Stufe 1, LES 12–13 Uhr) ist fertig: über die ganze Stunde stabil, Zeitschritt um 0,24 s, maximale Geschwindigkeiten unter 4 m/s. Die Ergebnisse sind laut Sichtprüfung des Projektleiters plausibel. Der Lauf war etwa 12 % schneller als nach `kc_tag_p1` erwartet. `kc_tag_v2` (Stufe 2) folgt automatisch.
- Puffervergleich ausgewertet: Stufe 1 reicht für die Ergebnisse, alle Kernmittel unter den Schwellen; für die Stabilität der Tages-LES mit Standortpaket aber zu klein (Nachtrag in der Methode), Vorgabe jetzt Faktor 5. Bericht: [validation/ergebnisse/2026-11-11_puffervergleich](../../validation/ergebnisse/2026-11-11_puffervergleich/bericht.md).
- **Vorbereitet (11.11.2026, 13:25; Skript am 14.11.2026 gelöscht):** `validation/palm/les_tag/lauf12_starten.sh` rechnet nacheinander:
  - `kc_ofl_v1`: Oberflächenmodus-Referenz zu `kc_tag_v1` mit gleichem statischem Treiber und Tag, Spinup-Sinus 28 ± 7 °C, Wind fest 2 m/s, Boden 301,15 K und 0,25 wie im Treiber, Ende 13 Uhr MESZ;
  - `kc_tag_v1_ow`: wie `kc_tag_v1`, aber ohne `winddamp`.
  - Wenn beide fertig sind, legt das Skript `~/dev/_palm_runs/LAUF12_FERTIG` an.
  - Danach folgt separat der Tageslauf `kc_tag_tag` (08–18 Uhr). Ob er mit oder ohne `winddamp` rechnet, entscheidet `kc_tag_v1_ow`.

### S7. Strang 2: Datenweg und Weboberfläche (Stand 11.11.2026)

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
