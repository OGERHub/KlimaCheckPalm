# Sparsamster PALM-Aufbau für einen Schulhof auf 100 × 100 m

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
4. **Sichtfaktoren wiederverwenden:** `svfout`/`svfin`, bereits genutzt.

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
