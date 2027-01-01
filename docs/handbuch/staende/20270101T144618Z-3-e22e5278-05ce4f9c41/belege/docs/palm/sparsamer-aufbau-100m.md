# Sparsamster PALM-Aufbau für einen Schulhof auf 100 × 100 m

> **Arbeitsprotokoll.** Die bereinigte Methode mit Begründungen steht in [methode-les-tagesgang.md](methode-les-tagesgang.md), der Softwarestand in [../softwarestand.md](../../STATE.md#software). Abschnitte 1–6 sind durch die Abschnitte 7–8 teilweise überholt (zyklische Ränder, Testmatrix A/B/C).

Stand 2026-11-11. Recherche in der Dokumentation und im Quelltext von PALM 25.10.1 (Commit `d0c15822`, [@palm_src_docs_25_10]). Pfade sind relativ zu `packages/palm/model/` im Quellbaum. Es wurde nichts gerechnet. Die Fälle `kc_cpu_h800` und `kc_cpu_h1500` sind damit verworfen (siehe Abschnitt 6).

Ziel: ein Schulhof bei schwacher Anströmung, Bäume und Sonnensegel als Maßnahmen, mit minimalem Rechenaufwand und so, wie PALM es selbst vorsieht. Ohne Nudging und ohne Large-Scale-Forcing.

## 1. Seitenränder: auf 100 m bleibt nur zyklisch

- PALM erlaubt nicht-zyklische Ränder nur in einer Richtung. Die andere muss zyklisch bleiben (`docs/content/Reference/Boundary_Conditions.md`, Abschnitt Basics).
- Ein laminarer Einstrom braucht eine Anlaufstrecke, bis Turbulenz entsteht.
  - Turbulentes Recycling verlangt einen Abstand `x_recycle`, der deutlich größer ist als die integrale Längenskala.
  - Die Doku nennt für schwachen Wind und eine große Stadtdomain einen Abstand in der Größenordnung von 1000 m ([@gronemeier2017], zitiert in `Boundary_Conditions.md`, Abschnitt Turbulence recycling).
  - Auf 100 m ist das nicht unterzubringen.
- **Folge: zyklisch in x und y.**
  - Der Hof wiederholt sich dadurch periodisch. Das ist eine bewusste Idealisierung.
  - Das RTM warnt dabei mit RAD0031. Laut Text in `src/radiation_model_mod.f90`, Zeile 2363 ff., und im Log-Katalog führt der Raytracer keine expliziten zyklischen Ränder. Strahlungsflüsse nahe den Rändern sind deshalb vorsichtig zu bewerten.
  - Für uns heißt das: einen Randstreifen nicht auswerten.

## 2. Antrieb in einer zyklischen Domain: drei dokumentierte Wege

| Weg | Parameter | Was er festlegt | Einschränkung laut Doku/Code |
|---|---|---|---|
| Geostrophischer Wind | `ug_surface`, `omega` > 0 | großräumiger Druckgradient, Ekman-Profil | braucht eine Grenzschicht, die sich ausbilden kann |
| Externer Druckgradient | `dp_external = .T.`, `dpdxy`, `omega = 0.0` | treibende Kraft | Werte für eine gewünschte Windstärke "usually have to be determined by test runs" (`dpdxy`) |
| Volumenstromerhaltung | `conserve_volume_flow = .T.`, Modus `bulk_velocity` mit `u_bulk`, oder `initial_profiles` | mittlerer Volumenstrom durch die Querschnitte | nur zyklisch; Warnung: wirkt unphysikalisch auf die Strömung, kann falsche Windprofile erzeugen (`conserve_volume_flow`) |

Alle drei stehen in `docs/content/data/namelists/initialization_parameters.yml`.

- Der Windregler `geostrophic_wind_controller` (Zielwind in Zielhöhe) entfällt. `src/flow_control_mod.f90`, Zeilen 260–285, verlangt flache Topographie und keine Rayleigh-Dämpfung.
- Das **1D-Modell** (`set_1d-model_profiles`) gehört zum ersten Weg.
  - Es rechnet stationäre Profile mit Coriolis.
  - Die Mischungslänge nach Blackadar ist umgekehrt proportional zum Coriolisparameter f (`docs/content/Reference/Modules/1D-Model/index.md`).
  - Θ und q bleiben darin zeitlich konstant.
  - Für eine flache Domain ohne Coriolis ist es nicht gedacht. Genau das war der Denkfehler in `kc_cpu_h*`.

Die PALM-Testfälle für städtische Situationen sind technische Tests mit sehr kurzen Laufzeiten (`end_time` 70–1200 s), keine validierten Studienaufbauten. Sie zeigen aber, welche Kombinationen die Entwickler für flache, kleine Domains vorsehen (`tests/cases/*/INPUT/*_p3d`):

| Testfall | Domain | Oberrand | Antrieb |
|---|---|---|---|
| `urban_environment` | 40 × 40 m, dx 2 m | 120 m | `ug_surface = 1.0` (Coriolis an), `spinup_time = 1200` |
| `street_canyon` | 80 × 80 m, dx 2 m | 80 m | `conserve_volume_flow = .T.`, `omega = 0.0`, `bc_uv_t = 'neumann'` |
| `dispersion_eulerian_and_lpm` | 80 × 80 m, dx 2 m | 80 m | `dp_external`, `dpdxy = -0.0002, 0.0`, `omega = 0.0`, `bc_uv_t = 'neumann'` |

## 3. Oberrand und Domainhöhe

- PALM selbst schreibt **keine Mindesthöhe** vor.
- Die Dokumentation verlangt, dass die Rayleigh-Dämpfung nur in der freien Atmosphäre ohne Turbulenz liegt (`Boundary_Conditions.md`, Abschnitt Basics).
  - Standardmäßig wirkt sie im oberen Drittel (`rayleigh_damping_height`).
  - Für die Stärke verweist die Doku auf [@khan2025wes]: Daempfungskoeffizient normiert mit Brunt-Väisälä-Frequenz zwischen 1 und 10, Schichtdicke etwa eine vertikale Wellenlänge. Diese Studie ist linear geschichtet, ohne Inversion, im Windpark-Kontext.
- Die Literatur zum PALM-Nesting formuliert die Regel physikalisch, nicht als Zahl ([@hellsten2021], Einleitung):
  - Die vertikale Ausdehnung einer LES-Domain soll mit der Grenzschichthöhe skalieren.
  - Die horizontale soll mehrere Grenzschichthöhen umfassen.
- Daraus folgt kein fester Wert. Wie hoch, hängt davon ab, wie tief die Mischungsschicht am betrachteten Tag ist. Das gehört in das Anfangsprofil, also in Daten, und nicht in eine Faustzahl.
- Für 100 × 100 m entsteht ein Zielkonflikt, den PALM nicht auflöst:
  - Eine hohe zyklische Domain von 100 m Breite kann die großen konvektiven Strukturen nicht abbilden.
  - Eine flache Domain sperrt die Oberflächenwärme in eine geschlossene Säule ein. Der Deckel aus der ersten Serie hat das gezeigt: Erwärmung ≈ H/(ρ c_p h).

## 4. Sparmechanismen, die PALM mitbringt

1. **Vertikale Streckung**
   - Parameter: `dz_stretch_level_start/_end`, mehrere Bereiche möglich.
   - Der Faktor soll höchstens bei etwa 1,10–1,12 liegen (`dz_stretch_factor`, mit Verweis auf Kalnay de Rivas 1972).
2. **Rein vertikales Self-Nesting** (`nesting_bounds = 'vertical_only'`, `docs/content/Guide/Modules/Nesting/self_nesting.md`)
   - Aufbau: Root-Domain grob und hoch, Kind-Domain fein und flach, beide mit derselben horizontalen Ausdehnung und zyklisch.
   - Nur der Oberrand des Kindes wird genestet. Empfohlen ist Zweiwege-Kopplung.
   - Das Gitterverhältnis muss ganzzahlig sein.
   - Streckung ist nur in der Root-Domain oberhalb des Kind-Oberrands erlaubt.
   - Hellsten et al. nennen bis zu 80 % CPU-Ersparnis gegenüber feinen Referenzläufen ([@hellsten2021], Kurzfassung).
   - Zum Spinup:
     - Laut Guide ist ein Spinup in Kindern nicht erlaubt.
     - Der Code verbietet ihn aber nur für Kinder, die in einem Restart-Lauf erstmals aktiviert werden (`src/parin.f90`, Zeile 760 ff., PAC0357).
     - Die Spinup-Routine selbst hat einen Pfad für genestete Läufe (`src/time_integration_spinup.f90`, Zeile 576).
     - Wie es sich tatsächlich verhält, muss ein Test zeigen.
3. **Oberflächen-Spinup wiederverwenden**
   - Mechanismus: `palmrun -a "... spinout"`, danach `initializing_actions = '... read_spinup_data'` mit `spinup_time = 0` (`initializing_actions`).
   - Damit spart man den Spinup bei Läufen mit gleicher Geometrie, etwa bei Varianten der Anströmung.
   - Bei einer neuen Maßnahme (Baum, Segel) ändert sich die Verschattung. Dann ist ein neuer Spinup nötig. Er kostet allerdings nur Sekunden bis Minuten (Messreihe 2026-11-10).
4. **Sichtfaktoren wiederverwenden:** `svfout`/`svfin` wird seit 28.12.2026 nicht mehr genutzt; jeder Teil berechnet die Sichtfaktoren selbst, weil Fortsetzungsteile mit gelesener Sichtfaktordatei mit `RAD0058` (`ndsidir`) abbrachen.

## 5. Vorschlag: kleine Testmatrix statt Festlegung

Allen Läufen gemeinsam:
- 8 Prozesse auf den P-Kernen von hal2 (Projektfestlegung: schnellster Weg auf diesem Rechner, Messreihe 2026-11-10; die Kernzahl wird nicht weiter untersucht);
- 100 × 100 m, dx 2 m, zyklisch;
- `omega = 0.0`, `set_constant_profiles` statt 1D-Modell;
- derselbe Oberflächen-Spinup;
- Auswertung im Hofinneren mit Randstreifen.

| Lauf | Vertikal | Antrieb | Zweck |
|---|---|---|---|
| A | flach wie die PALM-Testfälle (rund 120 m), `bc_uv_t = 'neumann'` | `conserve_volume_flow`, `u_bulk` oder Anfangsprofil mit 2 m/s in 10 m | Kostenuntergrenze; Erwärmung der geschlossenen Säule messen |
| B | gestreckt bis über die Inversion des Anfangsprofils, Rayleigh darüber | wie A | gleicher Antrieb, freie Atmosphäre vorhanden |
| C | `vertical_only`-Nesting: Root dx 10 m bis über die Inversion, Kind dx 2 m bis knapp über Baumhöhe | wie A, im Root | PALM-eigener Sparweg |

- Verglichen werden Lufttemperatur, Wind, T_mrt und UTCI in 1,1 m sowie die CPU-Zeit.
- Die CPU-Untergrenze ist dann die billigste Variante, deren Hofergebnisse sich von der nächst aufwendigeren nicht mehr wesentlich unterscheiden. Die Schwelle legen wir vorher fest.

Offen für B und C: Woher kommen Inversionshöhe und Gradient für den TRY-Tag? TRY liefert kein Profil. Kandidaten sind ERA5 oder Radiosonde, siehe Methodennotiz. Diese Wahl ist eine Projektentscheidung und soll mit der Quelle dokumentiert werden.

## 6. Was an `kc_cpu_h800` / `kc_cpu_h1500` falsch war

- Sie verbanden das Coriolis-basierte 1D-Modell und `ug = 2 m/s` mit einer flachen Gradientenvorgabe, die ich aus der geschätzten Grenzschichthöhe abgeleitet hatte.
  - Damit wurde eine Erfahrungsschätzung als Modellparameter fest eingebaut.
  - Außerdem ist `ug` nicht die Anströmung von 2 m/s in 10 m Höhe, die ENVI-met verwendet.
- Die Fälle liegen unberührt in `~/dev/_palm_runs/JOBS/`. Sie werden nicht gerechnet und können gelöscht werden.

## 7. Nachtrag 2026-11-11: Weg a) mit dynamischem Treiber

Projektentscheidungen aus der Diskussion:
- Antrieb über den dynamischen Treiber (Offline-Nesting) mit Tagesgang an den Rändern. Er gilt als Randbedingung und nicht als das ausgeschlossene Forcing.
- Ein luvseitiger Puffer ist zulässig.
- Gitter 1 m wie in den bisherigen Läufen. PALM kennt kein Mindest-dx. Die einzige Gitterbedingung im Code ist, dass z0 höchstens das 0,5-Fache der Höhe der bodennahen Schicht betragen darf.

### 7.1 Geprüft im Code von PALM 25.10.1

| Frage | Befund | Beleg |
|---|---|---|
| Offline-Nesting mit einer zyklischen Richtung? | nein. `nesting_offline = .T.` setzt `bc_lr`, `bc_ns`, `bc_uv_t`, `bc_pt_t` und `bc_q_t` auf `'nesting_offline'` | `src/parin.f90`, Zeile 817 ff. |
| Ausstrom als Radiation-Rand? | nein. Bei `'nesting_offline'` sind links und rechts (ebenso Süd und Nord) Dirichlet-Ränder. Der Guide nennt Dirichlet an allen Seiten und oben, für den Druck Neumann. Die Aussage "Radiation on the outflow" in [@krc2026meteo], Abschnitt 1.3, gilt für diesen Code nicht | `src/init_pegrid.f90`, Zeilen 709–725; `Guide/Modules/Mesoscale_nesting/index.md` |
| Weitere Pflichten | nur in der Root-Domain; `initializing_actions = 'read_from_file'`; synthetischer Turbulenzgenerator | `src/nesting_offl_mod.f90`, Zeilen 2592–2615 (MSN0001, MSN0002, MSN0006) |
| Einschalten des Turbulenzgenerators | über die Namelist `&stg_par`, nicht über einen Schalter `use_stg` | `src/synthetic_turbulence_generator_mod.f90`, Zeile 1124 ff. |
| Höhenstufen des Treibers | müssen auf 0,1 · min(dz) genau den PALM-Höhen `zu` und `zw` entsprechen, sonst bricht PALM ab (DRV0005). PALM interpoliert nicht vertikal | `src/netcdf_data_input_mod.f90`, Zeile 2266 ff. |
| Variablennamen (PIDS) | `init_atmosphere_pt`/`_qv`/`_u`/`_v`/`_w`, Form (z, y, x), bei `lod` = 1 als Profil; `ls_forcing_{left,right,north,south}_{pt,qv,u,v,w}`, bei `lod` = 1 Form (time, z) bzw. (time, zw); `ls_forcing_top_*`; `surface_forcing_surface_pressure`; Attribute `lod` und `_FillValue` sind Pflicht | `docs/content/data/drivers/dynamic.yml` |
| Vorlauf für Turbulenz | Der Guide nennt d = 2 u_h z_i / w* [@kadasch2021]. Mit Turbulenzgenerator liegt der Wert im Mesoskalenkontext typischerweise bei 10–15 km. Auf 100 m plus Puffer ist die konvektive Turbulenz am Einlass also nicht entwickelt. Das ist eine bekannte Grenze des Aufbaus und als Unsicherheit zu dokumentieren | `Guide/Modules/Mesoscale_nesting/index.md` |

### 7.2 Werkzeug

- PALM-meteo enthält das Plugin `synthetic` (`packages/dynamic_driver/palm_meteo/palmmeteo_stdplugins/synthetic.py`, Konfiguration `synthetic:prof_vars`, Beispiel `tests/integration_tests/synthetic/synthetic.yaml`).
  - Man gibt Profile für u, v, w, pt, qv, soil_t und soil_m mit Höhen und optional Zeitpunkten an. Dazwischen wird linear in der Zeit interpoliert.
  - Die vertikale Interpolation auf das PALM-Gitter übernimmt das Werkzeug.
  - [@krc2026meteo], Abschnitt 2.3.9, nennt ausdrücklich mehrfache Tagesgänge als Anwendung.
- Einen eigenen NetCDF-Schreiber brauchen wir damit nicht.
- `palm_csd` ist der Generator für den statischen Treiber, nicht für den dynamischen.
- Auffälligkeit im Code:
  - `ProfileInterpolator.interp_next_time` vergleicht `dt <= self.times[self.next_dt]`. Hier wird eine Liste mit einem Datum indiziert. Das ist vermutlich ein Fehler, gemeint ist wohl `dt <= self.next_dt`.
  - Der Testfall mit zwei Zeitpunkten über 3 h erreicht diesen Zweig nicht. Ein stündlicher Tagesgang würde ihn erreichen.
  - Erst ein Probelauf zeigt, ob das stimmt. Gegebenenfalls ist der Fehler an die Entwickler zu melden.

### 7.3 Vertikalprofil im Tagesgang: Kandidaten

Die PALM-Community treibt realistische Tagesgänge fast immer mit Mesoskalenmodellen an: COSMO über INIFOR, WRF/ICON über PALM-meteo, PROMET [@kadasch2021; @krc2026meteo]. Für Profile aus Bodendaten gibt es kein PALM-eigenes Verfahren. Die Profile müssen also von außen kommen.

| Methode | Eingaben | Bemerkung |
|---|---|---|
| Parcel-Methode [@holzworth1964] | Bodentemperatur im Tagesgang (TRY), ein gemessenes oder vorgegebenes Temperaturprofil bzw. Gradient der freien Atmosphäre | einfachste Form: die Mischungsschicht wächst in ein festes stabiles Profil hinein; z_i und Θ sind konsistent |
| Slab-Modell nach Batchvarova und Gryning [@batchvarova1991] | u*, kinematischer Wärmestrom am Boden, Gradient der freien Atmosphäre | TRY enthält keinen Wärmestrom. Er müsste aus Strahlung, Bewölkung, Temperatur und Wind abgeschätzt werden |
| CLASS [@vila2015class] | Morgenprofil, Strahlung, Land- und Bodenparameter | offenes Mischungsschichtmodell mit Landoberfläche; gegen Radiosonden validiert [@wouters2019class4gl] |

Allen gemeinsam: Gradient bzw. Morgenprofil der freien Atmosphäre sind eine Annahme. TRY liefert sie nicht.

### 7.4 Prüfung eines extern vorgeschlagenen Treiber-Skripts (2026-11-11)

Geprüft wurde ein Skript, das die Treiberdatei direkt mit netCDF4 schreibt, samt Begleittext.

- **Formale Fehler:**
  - Variablennamen `ls_u`, `ls_v`, `boundary_pt`, `boundary_q` und `init_atmosphere_q` gibt es im PIDS nicht.
  - Es fehlen die Attribute `lod` und `_FillValue`, die versetzten Dimensionen `xu`, `yv` und `zw`, die Randwerte für w und die `ls_forcing_top_*`.
  - Die Initialprofile haben fälschlich eine Zeitdimension.
  - Die Höhenstufen (10 m und 20 m Abstand) passen nicht zu `zu`, PALM bricht daher ab. Die Behauptung "PALM interpoliert vertikal" ist falsch.
  - `bc_lr = 'dirichlet_0'` ist kein gültiger Wert für bc_lr, `'dirichlet_0'` gibt es nur bei `bc_uv_t`.
  - Der Ausstrom ist kein Radiation-Rand.
  - `use_stg` existiert nicht.
  - `palm_csd` ist kein Werkzeug für dynamische Treiber.
- **Physikalische Fehler:**
  - Die freie Atmosphäre wird stündlich mit der Bodentemperatur verschoben: Θ = T_Boden + γ(z − z_i). Damit erwärmt und kühlt sich die gesamte Säule bis 2 km im Tagesgang. Richtig wäre ein festes Profil, in das die Mischungsschicht hineinwächst.
  - z_i (Sinusansatz) und Θ sind voneinander unabhängig. Die Energiebilanz ist damit nicht geschlossen.
  - Nachts ist das Profil bis 100 m neutral statt stabil.
  - Abends "schrumpft" die Mischungsschicht. Tatsächlich bleibt eine Restschicht stehen, und am Boden bildet sich eine stabile Schicht.
  - T (2 m) wird unmittelbar als potentielle Temperatur verwendet.
  - Die Feuchte ist konstant bei 5 g/kg, obwohl TRY Feuchtewerte liefert.
  - Der Wind ist bis 10 m Höhe konstant 2 m/s, ohne Grenzschichtprofil. PALM-meteo bietet dafür das Plugin `winddamp`.
- **Richtig:** Die Grundidee einer wachsenden Mischungsschicht über einer stabilen freien Atmosphäre. Außerdem die Aussagen, dass das Offline-Nesting keine zyklischen Ränder zulässt und dass der Turbulenzgenerator Pflicht ist.

### 7.5 Prüfung eingefügter Hinweise zum Turbulenzgenerator (2026-11-11)

Quellen: `src/synthetic_turbulence_generator_mod.f90`, Zeile 1112 ff.; `docs/content/data/namelists/stg_par.yml`; `docs/content/Reference/Modules/Synthetic_turbulence/index.md`.

- **Namelist:** Die Parameter stehen in einer eigenen Namelist `&stg_par`, nicht in `&initialization_parameters`. Sie kennt nur sieben Parameter: `boundary_layer_depth`, `compute_velocity_seeds_local`, `disturb_theta`, `dt_stg_adjust`, `dt_stg_call`, `switch_off_module`, `theta_amplitude`.
  - `use_stg`, `param_stg`, `stg_profile_heights`, `stg_uu/vv/ww_profile` und `stg_length_scale` gibt es nicht. PALM würde mit einem Namelistfehler abbrechen.
- **Reynolds-Spannungen:** Sie werden entweder aus der ASCII-Datei `STG_PROFILES` gelesen oder automatisch nach Rotach et al. (1996) parametrisiert. Grundlage sind dann die Einstromprofile, die Grenzschichthöhe, die Rauigkeit, u* und der fühlbare Wärmestrom.
  - Ohne Eintrag ist der Generator also nicht wirkungslos.
  - `dt_stg_adjust` (Vorgabe 1800 s) ist das Intervall, in dem diese Statistik neu angepasst wird. Die Doku nennt das ausdrücklich als wichtig für Tagesgänge.
  - `dt_stg_call` (Vorgabe 0 s) bedeutet einen Aufruf in jedem Zeitschritt.
- **Ränder:** Beim Offline-Nesting wirkt der Generator an allen Seitenrändern zugleich, weil Einstrom und Ausstrom wechseln können. `bc_lr` und `bc_ns` setzt PALM selbst (siehe 7.1). `'dirichlet_0'` ist dafür kein gültiger Wert.
- **Puffer:** Die genannten 200–500 m haben keinen Beleg in PALM. Der Guide nennt d = 2 u_h z_i / w* und typischerweise 10–15 km im Mesoskalenkontext.
  - `disturb_theta = .T.` verkürzt laut Doku die Anlaufstrecke deutlich. Die Funktion ist aber noch in der Testphase.

## 8. Projektentscheidung 2026-11-11: Antrieb wie ENVI-met "Simple Forcing"

Entschieden mit dem Projektleiter. Ziel ist der wolkenlose, windarme Strahlungstag in der einfachsten Form.

**Aufbau**
- Offline-Nesting mit dynamischem Treiber, erzeugt mit PALM-meteo `synthetic`.
- Synthetischer Turbulenzgenerator über `&stg_par` mit den Standardwerten.
- Gitter 1 m, luvseitiger Puffer.
- Strahlung aus der Clear-Sky-Rechnung von PALM.

**Einstellbare Eingaben**, Vorgabewerte für einen heißen Tag nach dem ENVI-met-Dialog "Basic Meteorology" (Werte vom Projektleiter, 2026-11-11):

| Eingabe | Vorgabe | einstellbar |
|---|---|---|
| Tmin, Uhrzeit | 21 °C, 05 Uhr | ja |
| Tmax, Uhrzeit | 35 °C, 16 Uhr | ja |
| rH max, Uhrzeit | 75 %, 04 Uhr | ja |
| rH min, Uhrzeit | 43 %, 16 Uhr | ja |
| Verlauf zwischen Min und Max | linear, wie ENVI-met | festgelegt |
| Wind in 10 m, Richtung | 2 m/s, 90° | ja |
| z0 für das Windprofil am Rand | 0,1 m | ja |
| Bewölkung | 0 | festgelegt (Clear-Sky) |

Durch Verändern von Tmin und Tmax sowie der beiden Uhrzeiten verschieben sich die linearen Verläufe. Für rH gilt das ebenso. Die Werte sind Szenarioparameter und keine Messdaten. TRY-Tage dienen als Quelle für plausible Tmin- und Tmax-Werte.

**Profilannahme am Rand und am Oberrand**
- **Tagsüber:**
  - Θ ist über die Höhe konstant und gleich der stündlichen Temperatur nach dem linearen Verlauf. Die Mischungsschicht reicht damit über den Oberrand.
  - q ist höhenkonstant und wird aus rH(t), T(t) und dem Druck berechnet.
  - u folgt einem logarithmischen Profil mit z0 durch den Wert in 10 m.
- **Freie Atmosphäre (nur morgens wirksam):**
  - Standardgradient der potentiellen Temperatur aus der Normatmosphäre, 6,5 K/km Temperaturabnahme, ergibt etwa 3,3 K/km für Θ.
  - Die Höhe der Mischungsschicht folgt aus der Parcel-Methode [@holzworth1964].
  - Bei einem Oberrand um 100 m übersteigt die Mischungsschicht ihn schon nach rund 0,3 K Erwärmung. Danach hat die Annahme keinen Einfluss mehr.
- **Benannte Vereinfachung:**
  - T in 2 m wird als Θ der Mischungsschicht gesetzt. Tagsüber liegt die echte Mischungsschicht etwa 1–2 K darunter. Die überadiabatische Bodenschicht bildet PALM über dem Hof selbst aus.
  - Die feste Feuchte von ENVI-met in 2500 m (8 g/kg) wird nicht gebraucht, weil der Oberrand tief liegt.

**Offen**
- Höhe der Domain und Dämpfungsschicht (Faustregeln für gebäudeauflösende Modelle recherchieren).
- LES-Fenster etwa 08–18 Uhr nach dem Oberflächen-Vorlauf.
- Probelauf von PALM-meteo `synthetic` mit stündlichem Tagesgang (Verdacht auf Fehler, siehe 7.2).

### 8.1 Umsetzung und Abgleich mit geodata2ENVI-met (2026-11-11)

- Erzeugt wird der Antrieb in `core/klimacheck_core/antrieb.py`:
  - `SimpleForcing` hält die einstellbaren Eingaben;
  - `linearer_tagesgang` rechnet den Verlauf;
  - `stundenprofile` und `synthetic_yaml` erzeugen die Konfiguration für PALM-meteo.
- Tests stehen in `core/tests/test_antrieb.py`. Sie prüfen die Sollwerte aus beiden ENVI-met-Dialogen auf 0,01 genau, etwa 26,38 °C um 0 Uhr beim heißen Tag.
- **QGIS-Plugin geodata2ENVI-met 5.2** (H. Simon, GPL-2.0, `~/.local/share/QGIS/QGIS3/profiles/default/python/plugins/geodata2envimet`), nur gelesen, kein Code übernommen:
  - Simple Forcing (`geodata2ENVImet.py`, `update_temp_and_hum_simpleforcing`): Der Verlauf ist stückweise linear zwischen Min und Max, mit Übergang über Mitternacht. Die eigene Umsetzung liefert dieselben Werte.
  - Nur als Kontext, nicht zu übernehmen (ENVI-met-spezifisch): Domain-Vorgaben im Dialog (`geodata2ENVImet_dialog_base.ui`, `Worker.previewdz`): dz 3 m, 30 Schichten. Die unterste Zelle ist in 5 Teile geteilt, ab 20 m wird um 20 % je Schicht gestreckt. Daraus ergeben sich 34 Schichten und ein Oberrand bei etwa 1196 m.
  - Ab 2500 m Oberrand warnt der Dialog. Darüber reicht das 1D-Randmodell von ENVI-met.
  - Die Domain wird erst in ENVI-met selbst geprüft.
- **Befund zum Standardgradienten:** Mit 3,3 K/km wächst z_i nach der Parcel-Methode bis 16 Uhr auf rund 4,2 km. Absolut ist das unrealistisch.
  - Für eine Domain von etwa 100 m Höhe spielt das keine Rolle, denn z_i liegt ab etwa 6 Uhr über dem Oberrand.
  - Für tiefere Domains müsste das Morgenprofil stabiler gewählt werden.
- **Probelauf PALM-meteo:** Fall `~/dev/_palm_runs/JOBS/kc_meteo_tag`, stündlich 0–24 Uhr, statischer Treiber aus dem PALM-meteo-Test `simple_wrf`. Er prüft den Fehlerverdacht aus 7.2.

### 8.2 Übertragbares Konzept: fein am Boden, grob darüber (PALM statt ENVI-met)

Projektleiter 2026-11-11: Gefragt ist nicht die Kopie der ENVI-met-Vorgaben. Gefragt ist das Konzept, die unterste Box aufzuteilen bzw. nach oben zu teleskopieren, übertragen auf PALM und PALM-meteo.

- **Kein Aufteilen der untersten Zelle.** PALM kennt kein Aufteilen der untersten Zelle. Zwischen Oberfläche und erster Gitterebene zu(1) = dz/2 gilt MOST.
  - Ein feineres dz am Boden ist nicht automatisch besser: z0 wird auf das 0,5-Fache der Höhe der bodennahen Schicht begrenzt, also auf dz/4. Bei dz = 1 m liegt die Grenze bei 0,25 m (Abschnitt 7).
- **Entsprechung in PALM:** gleichmäßiges dz vom Boden bis über das höchste Hindernis, darüber vertikal gestreckt (Abschnitt 4).
  - Die Gebäudekanten müssen im gleichmäßigen Bereich auf Gitterlinien liegen.
- **Einschränkung durch PALM-meteo** (`palmmeteo_stdplugins/setup.py`, Zeilen 67–84; Konfiguration `domain:`):
  - Es kennt nur die alte Streckung mit einem Bereich: `dz_stretch_level`, `dz_stretch_factor`, `dz_max`. Die neuen Felder `dz_stretch_level_start/_end` kennt es nicht.
  - PALM 25.10.1 nimmt die alten Parameter noch an (`src/init_grid.f90`, Zeile 181 ff., abgebildet auf `dz_stretch_level_start(1)`).
  - Ob die Höhenstufen von PALM-meteo auf 0,1 · dz genau denen von PALM entsprechen (DRV0005), prüft der erste Lauf.
- **Mindestabstand nach oben:** PALM-meteo verlangt mindestens 3 freie Schichten über Gebäuden und Bewuchs (`nscl_free: 3`). Das ist eine Mindestprüfung, keine Empfehlung für die Höhe.
- **Vorschlag, noch nicht entschieden:**
  - dz = 1 m bis einige Meter über die höchste Krone oder das höchste Gebäude;
  - darüber Streckung mit Faktor ≤ 1,08–1,10 (Doku: höchstens etwa 1,10–1,12) bis dz_max etwa 4–5 m;
  - Oberrand rund 100–150 m, Dämpfungsschicht im oberen Teil.

### 8.3 Fehler in PALM-meteo `synthetic` bestätigt und lokal behoben (2026-11-11)

- **Probelauf:** `kc_meteo_tag`, stündlich 0–24 Uhr. Bei Zeitschritt 2 bricht der Lauf ab: `TypeError: list indices must be integers or slices, not datetime.datetime` in `synthetic.py`, Zeile 249 (`interp_next_time`). Der Verdacht aus 7.2 ist damit bestätigt.
- **Ursache:** Die Zeitreihen-Interpolation versagt, sobald mehr als ein Intervall durchlaufen wird. Der mitgelieferte Integrationstest (zwei Zeitpunkte über 3 h) erreicht diesen Zweig nicht.
- **Lokale Korrektur:** `if dt <= self.times[self.next_dt]:` wird zu `if dt <= self.next_dt:`.
  - Geändert ist nur die Kopie in `~/dev/_palm_meteo`, das Original liegt daneben als `synthetic.py.orig`.
  - Der Patch liegt unter `~/dev/_palm_runs/patches/palmmeteo_synthetic_interp_next_time.patch`.
  - PALM-meteo ist GPL-3.0 und bleibt außerhalb des Repos.
- **Meldung an die Entwickler:** Ein Issue unter https://github.com/PALM-tools/palmmeteo/issues ist vorgesehen, aber noch nicht gestellt. Vorher prüfen, ob eine neuere Version den Fehler schon behebt.

### 8.4 Oberrand und Abstände: Regeln aus der Literatur (2026-11-11)

Projektentscheidung: Der Anker h_max ist das Maximum über alle Szenarien eines Standorts. Alle Szenarien eines Standorts haben dasselbe Gitter.

| Quelle | Oberrand über dem höchsten Objekt | weitere Abstände | Geltungsbereich |
|---|---|---|---|
| COST 732 (Franke et al. 2007), wiedergegeben in [@fairmode_wg4] | mindestens 5 H_max | – | gebäudeauflösende Stadtströmung, vorwiegend RANS |
| AIJ [@tominaga2008aij] | 5H oder mehr; mit Umgebung so hoch wie die Grenzschicht | Blockierungsgrad unter 3 % | Fußgängerwind, RANS |
| ENVI-met KB05 [@envimet_kb05] | Gesamthöhe mindestens 2 H_max und mindestens 30 m | Telescoping erst über dem höchsten Gebäude | ENVI-met mit 1D-Randmodell |

- PALM selbst nennt keine solche Zahl. Die Regeln stammen aus der Windtechnik. Ihr Kern ist der Blockierungseffekt: Ein zu niedriger Oberrand zwingt die Strömung über die Hindernisse. Bei PALM mit vorgegebenem u am Oberrand (Dirichlet aus dem Treiber) gilt dieselbe Logik.
- Für h_max = 20 m ergäbe COST/AIJ einen Oberrand von etwa 120 m und ENVI-met von 40 m.

### 8.5 LES statt RANS: Regeln für LES (2026-11-11)

Einwand des Projektleiters: Wir rechnen LES mit Turbulenzgenerator und nicht RANS. Die Regeln aus 8.4 stammen überwiegend aus der RANS-Praxis.

| Quelle | Aussage | Geltungsbereich |
|---|---|---|
| [@zheng2021les] | Höhe der Domain 7,5H, luv 5H, lee 10H; 2,5H ist die gesamte Breite der quer periodischen Straßenschlucht, kein Seitenabstand | LES, 2,5D-Straßenschlucht, isotherm, quer periodisch |
| [@grylls2020] | Ein Oberrand, der eine konvektive Grenzschicht auf h/5 oder h/10 deckelt, senkt die TKE um bis zu 61 % bzw. 44 % | LES, konvektive Stadtgrenzschicht |
| Übersichten zur Rauigkeitsunterschicht | Die Rauigkeitsunterschicht reicht etwa 2–5H. Nach Coceal et al. (2006) hängt die Strömung dort nur schwach von der Domainhöhe ab | neutral, periodisch; Primärquelle nicht geprüft |

**Folgerungen**
- Für LES ist die Höhenregel eher strenger als für RANS: Gesamthöhe 7,5H statt etwa 6H.
- Eine Domain von etwa 100–150 m deckelt die konvektive Grenzschicht. Die konvektive Turbulenz wird dadurch systematisch unterschätzt [@grylls2020]. Das ist dieselbe Grenze wie der fehlende Vorlauf in 7.1 und muss im Bericht stehen.
- Die Seitenabstände nach LES-Richtlinie (luv 5H, lee 10H) gehen weit über 100 × 100 m hinaus. Ob und wie weit wir ihnen folgen, entscheidet der Projektleiter.

### 8.6 Projektentscheidung 2026-11-11: Höhe nach LES-Regel, Puffer schrittweise

**Festlegungen**
- Gesamthöhe mindestens 7,5 · h_max [@zheng2021les].
- Feines Gitter (dz) bis h_max + 5 m, darüber Streckung mit Faktor 1,08 bis dz_max 4 m.
- Rayleigh-Dämpfung im oberen Drittel, wie in PALM voreingestellt.
- Luvseitige, leeseitige und seitliche Puffer erhalten eine homogene Oberfläche. Sie werden schrittweise erweitert und auf Stabilität über den Tag getestet. In der GUI sind sie ausgeblendet (Kernmaske).

**Umsetzung** in `core/klimacheck_core/domain.py`, getestet in `core/tests/test_domain.py`:
- `h_max(standorte)`, `vertikales_gitter(h_max, …)`, `mit_puffer(standort, richtung, luv, lee, seite, boden_code)`.
- PALM (`init_grid.f90`, Zeile 330 ff.) und PALM-meteo (`setup.py`, Zeile 79 ff.) beginnen die Streckung nach unterschiedlichen Bedingungen. Die Höhenstufen stimmen nur überein, wenn `dz_stretch_level` ein ganzzahliges Vielfaches von dz ist.
  - Die Funktion bildet beide Verfahren nach und bricht ab, wenn sie abweichen.
  - Ein Test belegt den Versatz bei 25,5 m.

| h_max | nz | fein bis | Oberrand | Dämpfung ab |
|---|---|---|---|---|
| 8 m | 33 | 13 m | 63 m | 41 m |
| 12 m | 43 | 17 m | 91 m | 59 m |
| 20 m | 64 | 25 m | 151 m | 99 m |
| 25 m | 77 | 30 m | 188 m | 124 m |

**Testreihe Puffer**, Vorschlag; Stufen in Vielfachen von h_max:
- Puffer: luv/lee/seitlich 1/1/0,5 → 2/3/1 → 5/10/2,5, die letzte Stufe entspricht der LES-Richtlinie.
- LES 08–18 Uhr nach dem Oberflächen-Vorlauf, 8 Kerne.
- **Stabilität:** Der Lauf endet ohne Abbruch, Zeitschritt und Divergenz bleiben unauffällig, die Massenkorrektur am Oberrand bleibt klein, es gibt keinen Drift von Θ im Kern.
- **Konvergenz:** Θ, Wind, T_mrt und UTCI in 1,1 m im Kern ändern sich gegenüber der vorigen Stufe weniger als eine vorher festgelegte Schwelle.

### 8.7 Streckung in PALM-meteo an PALM angeglichen (2026-11-11)

- **Befund:** PALM-meteo 2.8.2 (PyPI, heruntergeladen nach `~/dev/_palm_meteo_282`) enthält beide Fehler unverändert: den TypeError in `interp_next_time` (8.3) und die von PALM abweichende Bedingung für den Beginn der Streckung (8.6). Ein Umstieg behebt nichts. Wir bleiben bei der Version aus PALM 25.10.1.
- **Lokale Korrektur:** In `~/dev/_palm_meteo/palmmeteo_stdplugins/setup.py` wird die Streckhöhe wie in PALM auf die nächsttiefere zu-Ebene abgebildet. Geprüft wird dann `lev >= stretch_start`.
  - Das Original liegt als `setup.py.orig` daneben.
  - Der Patch liegt unter `~/dev/_palm_runs/patches/palmmeteo_setup_stretch_wie_palm.patch`.
  - Gegenprobe gegen die Nachbildung von PALM: dz = 0,5, 1 und 2 m, Streckhöhen 2–60 m in Schritten von 0,1 m, Abweichung 0.
- **Meldung:** Ein Entwurf für ein gemeinsames Issue zu beiden Fehlern liegt unter `~/dev/_palm_runs/patches/ISSUE_palmmeteo_entwurf.md`. Er ist nicht eingereicht.
- **Absicherung im Repo:** `domain.py` hält die Regel „ganzzahliges Vielfaches von dz“ und die Vergleichsprüfung bei. Damit stimmt das Gitter auch mit einer ungepatchten PALM-meteo-Version.
