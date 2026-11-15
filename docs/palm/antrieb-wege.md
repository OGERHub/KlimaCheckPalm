# Antrieb für PALM: Wege, Bedarf, Adapter

Stand 15.11.2026, Version 0.9.18. Analyse vor der Umsetzung: Auf welchen Wegen lässt sich KlimaCheck
antreiben, was braucht PALM dafür in welcher Auflösung und in welchem Format, und welches Futter braucht
jeder Adapter. Gelesen wurden der PALM-Quelltext 25.10.1 (`netcdf_data_input_mod.f90`,
`nesting_offl_mod.f90`, `land_surface_model_mod.f90`, `radiation_model_mod.f90`), PALM-meteo
(`packages/dynamic_driver/palm_meteo`, README und `palmmeteo_stdplugins/`) und der KlimaCheck-Code
(`core/klimacheck_core/antrieb.py`, `validation/palm/les_tag/fall_bauen.py`, `strahlung_einfuegen.py`,
`site/gemeinsam/scripts/antrieb_bauen.py`, `station_antrieb.py`, `dwd_holen.py`). Vertiefung: [Methode
LES-Tagesgang](methode-les-tagesgang.md), Abschnitt 4; [Methodennotiz TRY](methodennotiz-antrieb-try.md);
[ENVI-met-Adapter](../envimet-adapter.md#antrieb-aus-stationsdaten-und-dwd).

## 1. Kurzfassung

| Weg | Futter | Was PALM davon sieht | Stand in KlimaCheck |
| --- | --- | --- | --- |
| 1 Idealtag (Simple Forcing) | Tmin, Tmax, rH min/max mit Uhrzeiten, Wind 10 m, Richtung, z0 | konstruierte, horizontal homogene Profile; Strahlung clear-sky | umgesetzt, in der Oberfläche |
| 2 Testreferenzjahr (TRY) | TRY-Datei der Rasterzelle (2015 oder 2045), gewählte Periode | wie 3, aber synthetische Stundenreihe | nicht umgesetzt; `try2015.FOX` liegt vor |
| 3 Eigene Messung | Stations-CSV (T, rH, Wind) mit Metadaten; DWD-Strahlung und -Druck | konstruierte Profile aus gemessenen Stundenwerten; gemessene Strahlung (`external`) | umgesetzt (Kommandozeile), wählbar in der Oberfläche |
| 4 Adapter zu anderen Modellen | ENVI-met FOX/SIMX (als Quelle) | wie 3 | nur Gegenrichtung umgesetzt (KlimaCheck schreibt FOX/SIMX für ENVI-met) |
| 5 DWD-Stationsnetz (ergänzt) | nächste DWD-Station: T, rH, Wind mit Richtung, Strahlung, Druck | wie 3, mit gemessener Windrichtung | teilweise: `dwd_holen.py` holt nur Strahlung und Lufttemperatur/Druck |
| 6 Wettermodell (ergänzt) | Ausgaben von ICON, WRF oder ALADIN | echte 3D-Anfangs- und Randwerte, Windfeld, Schichtung, ggf. Strahlung | nicht umgesetzt; PALM-meteo kann es nativ |
| 7 Klimaänderung als Delta (ergänzt) | Messung oder Idealtag plus Änderungssignal (z. B. +ΔT) | wie 1 oder 3 | nicht umgesetzt |
| 8 Boden und Wasser (ergänzt) | Bodenfeuchte und -temperatur nach Tiefe, Wassertemperatur | Startwerte der Bodenschichten, Wassertemperatur | Wasser umgesetzt; Boden fest (Abschnitt 2.4) |

Kern der Analyse: Alle Wege außer 6 enden im selben Zwischenformat, einer stündlichen Punktreihe
(Abschnitt 3). Aus ihr konstruiert KlimaCheck die Profile mit denselben Annahmen. Die Wege
unterscheiden sich also im Futter und in dessen Herkunft, nicht in der Physik am Rand. Nur ein
Wettermodell (Weg 6) liefert eine echte dreidimensionale Atmosphäre.

## 2. Was PALM braucht

### 2.1 Drei Eingaben

| Eingabe | Inhalt | Erzeugt von |
| --- | --- | --- |
| Statischer Treiber `<fall>_static` (NetCDF, PIDS) | Gelände, Gebäude, Oberflächen, Boden- und Vegetationstypen, Bäume | `core/klimacheck_core/palm_treiber.py` aus dem Standortpaket |
| Dynamischer Treiber `<fall>_dynamic` (NetCDF, PIDS) | Atmosphäre: Anfangszustand, Randwerte über die Zeit, Bodenstart, optional Strahlung | PALM-meteo (`pmeteo`) aus `<fall>.yaml`; Strahlung danach mit `strahlung_einfuegen.py` |
| Namelist `<fall>_p3d` | Datum und Uhrzeit (`origin_date_time`), Vorlauf, Schemata (`radiation_scheme`), Wassertemperatur | `fall_bauen.py` |

Nur die LES nutzt den dynamischen Treiber (`initializing_actions = 'read_from_file'`, Offline-Nesting).
Der Oberflächenmodus rechnet nur den Vorlauf ohne Treiber (`set_constant_profiles`); die Luft folgt dort
`spinup_pt_mean` und `spinup_pt_amplitude`, die Strahlung ist immer clear-sky ([Methode](methode-les-tagesgang.md), 4.5).

### 2.2 Variablen des dynamischen Treibers

| Variable | Inhalt | Zeit | Raum | Quelle im PALM-Code |
| --- | --- | --- | --- | --- |
| `init_atmosphere_pt`, `_qv`, `_u`, `_v`, `_w` | Anfangszustand: potentielle Temperatur, Mischungsverhältnis, Wind | Startzeitpunkt | `lod` 1: ein Profil über `z`/`zw`; `lod` 2: 3D-Feld | `netcdf_data_input_mod.f90` |
| `ls_forcing_left_*`, `_right_*`, `_south_*`, `_north_*`, `_top_*` (je `pt`, `qv`, `u`, `v`, `w`) | Werte an den vier Seitenrändern und am Oberrand | Zeitachse `time` (s ab `origin_date_time`) | Randflächen auf dem PALM-Gitter (Seite: Höhe × Randlänge, oben: x × y) | `nesting_offl_mod.f90` |
| `surface_forcing_surface_pressure` | Bodendruck | `time` | ein Wert je Zeit | `nesting_offl_mod.f90` |
| `init_soil_t`, `init_soil_m` | Bodentemperatur und Bodenfeuchte (m³/m³) | Start | Bodenschichten `zsoil`; Profil oder 3D | `land_surface_model_mod.f90` |
| `time_rad`, `rad_sw_in`, `rad_sw_in_dif`, `rad_lw_in` (optional) | Global-, Diffus- und langwellige Strahlung, W/m² | eigene Achse `time_rad` | `lod` 1: eine Zeitreihe; `lod` 2: Felder | `radiation_model_mod.f90`, nur mit `radiation_scheme = 'external'` |

**Zeit:** PALM interpoliert zwischen den Zeitpunkten des Treibers linear. KlimaCheck schreibt stündlich
(`timestep: 1 h` in der YAML). Die Strahlung muss die Randzeiten abdecken, sonst bricht PALM ab (RAD0039;
`strahlung_einfuegen.py` prüft das vorher).

**Raum:** Die Randwerte liegen auf dem PALM-Gitter. PALM-meteo interpoliert vertikal von den
Profilhöhen der Quelle auf die PALM-Höhen. Bei synthetischen Profilen sind alle Ränder horizontal
gleich; bei einem Wettermodell interpoliert PALM-meteo horizontal vom Modellgitter (Kilometer)
bilinear, bei ICON über eine Triangulation (README, Stufe 4).

### 2.3 Wer was festlegt

Datum, Uhrzeit und Lage bestimmen den Sonnenstand. Sie stehen in der Namelist und im statischen
Treiber, nicht im dynamischen. Ohne gemessene Strahlung (`clear-sky`) braucht PALM sonst nichts: Die
Sonne folgt aus Ort und Zeit, Wolken gibt es nicht.

### 2.4 Initialisierung in KlimaCheck heute

- **Atmosphäre:** Das erste Stundenprofil ist der Anfangszustand. Vorher läuft ein Vorlauf von 24 h
  (`spinup_time = 86400`), der nur die Oberflächen einschwingt.
- **Boden:** `init_soil_t` ist das Mittel der Lufttemperatur der 24 h vor dem Start, `init_soil_m` ist
  **in beiden Modi fest 0,25 m³/m³** in allen vier Schichten (`_synthetic_text` in `antrieb.py`; im
  Oberflächenmodus `soil_moisture` in der Namelist). Gemessene Bodenwerte gehen nicht ein.
- **Wasser:** Tagesmittel der gemessenen Wassertemperatur, sonst Wert aus dem Meteo-Profil oder dem
  Standortpaket.

## 3. Das Zwischenformat: die Reihe

Alle Wege außer dem Wettermodell laufen über ein Zwischenformat, das `antrieb_bauen.py` als
`<name>_protokoll.json` schreibt und `antrieb.reihe_laden` liest (Klasse `Reihe`):

| Feld | Einheit | Pflicht | Bemerkung |
| --- | --- | --- | --- |
| Zeit | UTC, stündlich, lückenlos | ja | Ortszeit über die Zeitzone der Quelle |
| T | °C in 2 m | ja | |
| rH | % | ja | daraus q mit der Magnus-Formel wie PALM |
| Wind | m/s in 10 m | ja | Mindestwind schon angewandt (heute 2 m/s) |
| Druck | Pa | ja | sonst 1000 hPa |
| Richtung | Grad, meteorologisch | ja | heute **fest** für die ganze Reihe |
| Global, diffus, langwellig | W/m², horizontal | nein | fehlt sie: clear-sky |
| Wassertemperatur | °C | nein | |

Daraus konstruiert `antrieb.py` die Profile mit festen Annahmen. Θ ist bis zur Mischungsschichthöhe z_i
konstant, die Höhe folgt der Parcel-Methode (Holzworth). q ist höhenkonstant. Der Wind folgt einem
logarithmischen Profil bis 200 m, darüber ist er konstant. Die Richtung bleibt fest, die Ränder sind
horizontal homogen. Diese Annahmen gelten für Idealtag, Messung und TRY gleichermaßen. Was das Futter
nicht enthält (Schichtung über 2 m, Windprofil, Wolken außer über die gemessene Strahlung), kommt
immer aus diesen Annahmen.

## 4. Die Wege im Einzelnen

### 4.1 Idealtag

**Futter:** Tmin, Tmax, rH min/max mit Uhrzeiten, Wind in 10 m, Richtung, z0; dazu Datum und Ort.
**Adapter:** `SimpleForcing` → `synthetic_yaml` → PALM-meteo `synthetic`. **Grenzen:** wolkenlos,
periodischer Tag, keine Herkunft nötig, aber auch keine Aussage über einen realen Tag. Zweck:
Vergleich von Maßnahmen unter kontrollierten Bedingungen (Richtungsstudien `heiss37_r*`).

### 4.2 Testreferenzjahr

**Futter:** die TRY-Datei der Rasterzelle des Standorts vom DWD (2015 oder 2045, jeweils mit
Herkunftsangaben) und die gewählte Periode, etwa die heißesten Tage. TRY-Daten sind synthetische, aber
aus Messrastern abgeleitete Stundenreihen und stehen für das Klima einer größeren Fläche, nicht für
die Stadt ([Methodennotiz TRY](methodennotiz-antrieb-try.md), Abschnitt 1). **Adapter (fehlt):**
TRY-Datei → Reihe. Spaltenaufbau und Einheiten sind vor der Umsetzung im DWD-Handbuch nachzulesen.
Alternativ FOX → Reihe aus der vorhandenen `try2015.FOX`, die je Stunde T, Feuchte, Wind mit Richtung und
die Strahlung enthält. **Vorteil:** stündlich wechselnde Windrichtung und Strahlung aus derselben Quelle,
auch für 2045.

### 4.3 Eigene Messung

**Futter:**
- Stationsexport mit T, rH und Wind (Stundenmittel).
- Metadaten: Betreiber, Koordinaten, **Messhöhe**, Zeitzone, Lizenz, Abrufdatum. Für die Steinmühle fehlen
  Koordinaten, Messhöhe und Lizenz (`eingaben/station_2026-06/HERKUNFT.md`).
- Strahlung und Druck vom DWD, weil die Schulstation sie nicht misst.
- Optional die Wassertemperatur.

**Adapter:** `antrieb_bauen.py` (Rezept) → `station_antrieb.py` → Reihe, dazu FOX/SIMX für ENVI-met.

**Grenzen der Steinmühle-Reihe:**
- Wind in allen 48 Stunden auf 2 m/s angehoben.
- Richtung fest 180°, weil die Station keine misst.
- Strahlung aus 20,4 km Entfernung (DWD 01639).
- Die gemessene Bodenfeuchte des Wäldchens geht nicht ein (2.4).

### 4.4 Adapter zu anderen Modellen

Zwei Richtungen:
- **KlimaCheck → ENVI-met (umgesetzt):** Aus derselben Reihe entstehen FOX (Full Forcing) und SIMX.
  Beide Modelle bekommen so nachweislich denselben Antrieb; das ist die Grundlage für einen fairen
  Vergleich.
- **ENVI-met → KlimaCheck (fehlt):** FOX → Reihe. Damit ließe sich jeder vorhandene ENVI-met-Antrieb
  übernehmen, auch der TRY-Antrieb der Liebigstraße. Das Futter ist die FOX-Datei und ihre Herkunft.

### 4.5 DWD-Stationsnetz

Für Standorte ohne eigene Station. **Futter:** die nächste DWD-Station mit T, rH, Wind mit Richtung,
Strahlung und Druck. **Adapter:** `dwd_holen.py` (holt heute `solar` und `air_temperature`) und
`station_antrieb.py`. Zu ergänzen wäre das Windprodukt; dann ändert sich auch die Richtung von Stunde
zu Stunde. **Grenze:** Die Station liegt meist außerhalb der Stadt.

### 4.6 Wettermodell

PALM-meteo verarbeitet nativ die Ausgaben von WRF, ICON und ALADIN, dazu synthetische Profile
([PALM-meteo](../literatur/literatur.md#palmmeteo_code2026), README). Es liefert dreidimensionale
Anfangs- und Randwerte, ein echtes Windfeld und eine echte Schichtung, auch Strahlung, und
gleicht die Massenbilanz an den Rändern aus.

**Futter:** Modellausgaben für den Tag und das Gebiet, einschließlich Boden. Ob und wie lange
ICON-Ausgaben des DWD für zurückliegende Tage frei verfügbar sind, ist vor einer Umsetzung zu prüfen.
ERA5 ist kein Eingang von PALM-meteo; dafür bräuchte es WRF dazwischen. **Aufwand:** hoch (Abruf,
größeres Gebiet, Rechenzeit).

**Gewinn:** der einzige Weg ohne konstruierte Profile. Er wäre auch der natürliche Weg für
Schwachwind: Ein Wettermodell liefert, was die Atmosphäre tatsächlich tat, statt eines angehobenen
Mindestwinds. Ob die LES von KlimaCheck mit synthetischen Profilen bei Wind nahe null stabil läuft,
ist nicht getestet.

### 4.7 Klimaänderung als Delta

**Futter:** eine Messreihe oder ein Idealtag und ein Änderungssignal, etwa +ΔT, mit Quelle.
**Adapter:** Reihe → Reihe mit verschobener Temperatur und angepasster Feuchte. Einfach und transparent,
aber ohne Änderung von Wind, Strahlung und Schichtung. Ergänzung zu TRY 2045, kein Ersatz.

### 4.8 Boden und Wasser

Bodenfeuchte und Bodentemperatur sind eigener Antrieb. Sie bestimmen Verdunstung und Wärmeleitung,
also die Wirkung von Entsiegelung und Grün (siehe Belag-Erklärung in der Oberfläche).

**Futter:** gemessene Werte nach Tiefe zum Starttag. Die Steinmühle hat sie im Wäldchen das ganze
Jahr. **Adapter (fehlt):** Bodenwerte in die Reihe aufnehmen und an `soil_m`/`soil_t` in der YAML
sowie an `soil_moisture` in der Namelist geben. Die Tiefen sind auf die vier Bodenschichten
abzubilden (0,05, 0,25, 0,7, 1,5 m in der YAML).

## 5. Folgerungen

1. **Ein Zwischenformat für alle Punktquellen.** Die Reihe ist der Vertrag zwischen Adaptern und PALM.
   Zu erweitern sind die Richtung je Stunde, Bodenfeuchte und Bodentemperatur nach Tiefe sowie die
   Messhöhen. Ein neuer Weg ist dann nur noch ein Adapter Quelle → Reihe.
2. **Jede Reihe trägt ihre Herkunft und ihre Annahmen** (Mindestwind, feste Richtung, Strahlungsquelle
   und Abstand, fehlende Metadaten). Das steht heute in `HERKUNFT.md` und im Protokoll. Die
   Oberfläche sollte es zeigen; das ist der Vorschlag vom 15.11.2026.
3. **Reihenfolge der Adapter (Vorschlag):**
   1. Boden aus Messung (kleiner Aufwand, direkter Nutzen für Kimos Wäldchen und für Entsiegelung).
   2. FOX → Reihe (öffnet TRY 2015 und jeden ENVI-met-Antrieb).
   3. DWD-Wind mit Richtung.
   4. TRY-Datei direkt.
   5. Wettermodell über PALM-meteo, als eigenes Vorhaben.
4. **Grenze für alle Punktquellen:** Die vertikale Struktur ist konstruiert. Aussagen über Schichtung
   und Windfeld über dem Hof kommen nicht aus den Daten, sondern aus den Annahmen in Abschnitt 3.

## 6. Korrektur

Der Hinweistext im Belag-Fenster der Oberfläche sagte bis 15.11.2026, die LES übernehme die
Bodenfeuchte „aus dem dynamischen Treiber (PALM-meteo)“. Das stimmt technisch, der Wert dort ist aber
der feste Platzhalter 0,25 m³/m³ aus `antrieb.py`. Korrigiert in derselben Änderung wie dieses Dokument.
