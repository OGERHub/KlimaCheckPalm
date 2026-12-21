# PALM-Entkopplungsaudit (P0.2) – Codelektüre

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](../../STATE.md); was implementiert ist: [Softwarestand](../../STATE.md#software).

Stand: 10.11.2026. **Codelektüre, kein Build, kein Lauf.** PALM wurde nicht
übersetzt; Laufzeiten, Speicherbedarf und Lauffähigkeit sind nicht gemessen.

**Quellstand:** Archiv `palm_model_system-master.tar.gz` vom offiziellen
GitLab, SHA-256 `a50bd93a…c22e3`; `git get-tar-commit-id` ergibt Commit
`d0c15822d0c60a665445286b3036ac04eef7a3d6`, `VERSION` = 25.10.1. Das ist der
Stand der [Prüfnotiz](../literatur/pruefnotiz-offene-verfahren.md)
([palm_source25101](../literatur/literatur.md#palm_source25101)). Gegengeprüft am
Archiv `palm_model_system-d0c15822….tar.gz`: Verzeichnis `packages/palm/model/src`
mit `diff -r` identisch (186 Dateien). Der Code liegt außerhalb des Repositorys
(`~/dev/_palm_src/`, GPLv3). Zeilenangaben beziehen sich auf diesen Commit.
Einzelbefunde: [dependencies.csv](dependencies.csv); Entscheidungen:
[decisions.md](decisions.md).

## Hauptbefund: PALM hat bereits einen Oberflächenmodus ohne Atmosphärenprognose

[`time_integration_spinup.f90`](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/time_integration_spinup.f90) ist ein
eingebauter reduzierter Kopplungsmodus. Er wird vor der eigentlichen
Simulation aufgerufen, wenn `spinup_time > 0` gesetzt ist; das ist nur mit
LSM oder USM zulässig. In seiner Schleife werden **keine** Strömungs-,
Druck- oder Turbulenzgleichungen gelöst. Ausgeführt werden:

1. Zeitschritt aus dem Diffusionskriterium der Oberflächenmodelle,
   `dt_3d = MIN( dt_lsm, dt_usm )` (Z. 256);
2. vorgegebene Luft an allen oberflächennahen Gitterpunkten:
   `pt_spinup = spinup_pt_mean + spinup_pt_amplitude * cos(Zenitwinkel)`,
   um eine Stunde verschoben (Z. 277); KlimaCheck setzt beide Werte seit dem
   21.12.2026 in Θ aus den Stunden Beginn − max(24 h, Vorlaufdauer) bis
   Beginn, beide Enden eingeschlossen (DECISIONS, S0-4 und S0-8;
   `core/klimacheck_core/antrieb.py`, `vorlauf_luft`);
3. vorgegebener wandnaher Wind: `u_init`/`v_init` mit erhaltenem Vorzeichen
   und mindestens 0,1 m/s (Z. 220, 230). Der Kommentar sagt, die
   Oberflächenschemata stürzten sonst ab; die Ursache sei unbekannt;
4. `surface_layer_fluxes` → `lsm_energy_balance` → `usm_energy_balance`
   (Z. 346–364);
5. alle `dt_radiation`: `radiation_control` → `radiation_interaction`,
   also RTM mit Mehrfachreflexion und Kronenabsorption (Z. 383–386).

Damit stellt PALM selbst die Ersatzgrößen bereit, die eine Entkopplung braucht
(Lufttemperatur und Wind am Wandnachbarpunkt). Die Grundvariante des
[Zustandsvertrags](../../spec/physikalischer-zustandsvertrag.md) macht
dieselbe Art von Annahme (`reference_exposed`, `T_adj = T_air`). Das
offizielle Testfallpaket `tests/cases/urban_environment` nutzt den Modus mit
USM, LSM, RTM und PCM (`spinup_time = 1200.0`).

**Was der Modus für KlimaCheck nicht kann (Codebefunde):**

- Die Lufttemperatur folgt einer Sinusformel, nicht einer Wetterdatei.
- Die Feuchte `q` wird nicht gesetzt; sie bleibt das Anfangsprofil.
- Bei `radiation_scheme = 'external'` verwendet PALM während des Spinups
  das Klarhimmelmodell ([radiation_model_mod.f90, Z. 1641](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/radiation_model_mod.f90#L1641)).
  Gemessene Strahlung ist in diesem Modus also nicht nutzbar.
- Die Bodenfeuchte wird nur mit `calc_soil_moisture_during_spinup`
  prognostiziert ([land_surface_model_mod.f90, Z. 1516](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/land_surface_model_mod.f90#L1516)).
- Der Code enthält eine als `HACK` markierte Zuweisung von `surf_usm%pt1`
  (Z. 297). Der Modus ist als Vorlauf gedacht, nicht als eigenständige
  Simulationsart.

Kleinster erkennbarer Eingriff: Lufttemperatur, Feuchte und Wind im Spinup
aus einer Zeitreihe setzen und den Strahlungszweig für `external` im
Spinup zulassen. Das betrifft `time_integration_spinup.f90` und eine
Bedingung in `radiation_control`. Ob das ohne weitere Folgen läuft, ist erst
mit einem Build zu prüfen. Eine solche Änderung ist eine Änderung an PALM und
unterliegt der GPLv3.

## Module einzeln

**USM/BSM** ([urban_surface_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/urban_surface_mod.f90)). Aufwärts
gerichtete Flächen: `r_a = (pt1 − pt_surface) / (ts · us)` aus dem
Monin-Obukhov-Schritt (Z. 4758). Senkrechte und abwärts gerichtete Flächen:
TUF-3D-Form `h = rw · (11,8 + 4,2 U_eff) − 4,0` mit `U_eff` aus u, v, w am
Wandnachbarpunkt (Z. 4773–4797). Danach Begrenzung auf 1–300 s/m
(Z. 4806 f.). Eingänge aus dem Atmosphärenkern: `pt`, `q`, `u`, `v`, `w`,
`exner`, `hyp`. Für die Wärmeleitung in Wand, Dach und Fenster werden keine
Atmosphärengrößen gebraucht.

**LSM** ([land_surface_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/land_surface_model_mod.f90)). Widerstand
über `surface_layer_fluxes` (Monin-Obukhov an der ersten Gitterebene); für
senkrechte Flächen optional `aero_resist_kray`. Kopplung an Bodenwasser im
Spinup schaltbar.

**RTM** ([radiation_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/radiation_model_mod.f90)). Sichtfaktoren
werden in `radiation_calc_svf` (Z. 11613) aus dem PALM-Gitter mit Gebäuden
und LAD berechnet; `radiation_write_svf`/`radiation_read_svf` (Z. 16464,
15819) speichern und laden sie. Das passt zur KlimaCheck-Regel, Sichtbeziehungen
bei unveränderter Geometrie wiederzuverwenden. Voreinstellungen: 3
Reflexionsschritte, 40 Höhen- und 80 Azimutstufen (Z. 875–877). MPI-RMA ist
voreingestellt (Z. 886); die Präprozessorzweige `#else` und die Meldung in
Z. 2223 sehen einen Betrieb ohne Parallelisierung vor. RTM ist an das
PALM-Gitter, die Oberflächenstrukturen (`surface_mod`) und den
Treiberleser gebunden. Ein Herauslösen als Bibliothek wäre ein großer Umbau;
ein Aufruf über einen PALM-Lauf im Oberflächenmodus braucht keinen.

**PCM** ([plant_canopy_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/plant_canopy_model_mod.f90)).
Die Transpiration rechnet mit festen Bodenwasserwerten `m_soil = 0.4`,
`m_wilt = 0.01`, `m_sat = 0.51`; der Kommentar sagt „needs to adjust or take
from LSM“ (Z. 334–336). Im Stand 25.10.1 ist die Kronentranspiration also nicht
an den LSM-Bodenspeicher gekoppelt. Im Spinup wird `pcm_tendency` nicht
aufgerufen; die Krone wirkt dort über RTM auf die Strahlung, aber nicht auf
die Luft. Das entspricht der Grenze des Zustandsvertrags (kein lokales
Luftfeld).

**BIO** ([biometeorology_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/biometeorology_mod.f90)). Tmrt aus dem
RTM-Gitter für Personen; Lufttemperatur, Feuchte und Wind aus der Gitterzelle
in rund 1,1 m (`bio_cell_level = INT(1.099/dz)`, Z. 1044). Der Wind ist die
**Summe der Beträge** von u, v und w, nicht der Vektorbetrag (Z. 1524). Für
UTCI wird er mit einem log-Profil (z0 = 0,01 m) auf 10 m umgerechnet (Z. 1791).
Beides gehört in jeden Komfortbericht. Ob BIO-Ausgaben während des Spinups
erzeugt werden (`data_output_during_spinup`), ist nicht geprüft.

## Build und Aufwand

Das Installationsskript verlangt einen Fortran-Compiler, `mpirun`, `make`,
`cmake` und NetCDF (`nf-config`/`nc-config`). In der zunächst genutzten,
abgeschotteten Shell waren Fortran und MPI nicht sichtbar; gebaut wurde danach
direkt auf hal2 (siehe Nachtrag).
Rechenaufwand ist **nicht gemessen**. Er setzt sich im Oberflächenmodus aus
Initialisierung (Gitter, 3D-Felder, Sichtfaktoren) und den Schritten von
`surface_layer_fluxes`, LSM, USM und RTM zusammen; der Atmosphärenkern
entfällt. Die Messung gehört zu P2.

## Ergebnis für die Varianten

- **A (vollständiges PALM)** bleibt Referenz; Aufwand offen.
- **B (reduzierter Kern)** ist nicht als Herauslösen einzelner Module
  angelegt, sondern liegt als **PALM-Lauf im Oberflächenmodus** vor. Für
  KlimaCheck fehlen Wetterzeitreihe, Feuchte und Messstrahlung im Modus.
- **C/D** werden nur für Bausteine nötig, die der Modus nicht abdeckt:
  Kronenwasser an den Bodenspeicher, lokale Luft und Wind.

**Nachtrag 10.11.2026 (gemessen):** Build auf hal2 erfolgreich; der Testfall
`urban_environment` besteht `palmtest`. Ein Tag nur im Oberflächenmodus lief
in 9,3 s CPU-Zeit (4162 Schritte, 40 × 40 m bei 2 m, 2 Prozesse). Bericht:
[validation/ergebnisse/2026-11-10_palm_oberflaechenmodus](../../validation/ergebnisse/2026-11-10_palm_oberflaechenmodus/bericht.md).

Nächster Schritt: Tagesgang ausgeben und prüfen, dann 1-m-Gebiete messen und
den Antriebseingriff als Patch versuchen.
