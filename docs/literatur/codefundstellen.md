# Codefundstellen der Verfahrenszuordnung

Stand: 10.11.2026. „Gelesen“ bezeichnet eine Quelltextprüfung, keinen
ausgeführten Modelllauf. Die Links sind auf den tatsächlich gelesenen Commit
festgelegt. Umfang und Eingabedaten bleiben je Baustein zu berücksichtigen.

<a id="u-s"></a>

**U-S – SOLWEIG in UMEP-Processing.** Quelle
[`umep_processing_source`](literatur.md#umep_processing_source), Commit
`a7798db1698c29fa5ba667e082e7ad564c20e8e8`.
Gelesen: [Solweig_2025a_calc_forprocessing.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/SOLWEIGpython/Solweig_2025a_calc_forprocessing.py),
[emissivity_models.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/SOLWEIGpython/emissivity_models.py)
und [ground_surface.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/SOLWEIGpython/ground_surface.py).
Die Hauptrechnung enthält Prata-Klarhimmel-Emissivität und Tag-/Nachtzweige;
die experimentelle Bodenroutine ist eine eigene Verfahrensvariante. Der
SOLWEIG-Bodenansatz wird nicht mit der geplanten 1D-Leitung gleichgesetzt.

<a id="u-w"></a>

**U-W – URock.** Gleicher Commit und gleiche Literaturkennung wie U-S.
Gelesen: [MainCalculation.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/URock/MainCalculation.py)
und [WindSolver.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/functions/URock/WindSolver.py).
Röckle-Zonen initialisieren das Feld, anschließend folgt ein
Massenbilanzlöser. Primärbeschreibung und Windkanalfälle:
[`bernard2023urock`](literatur.md#bernard2023urock). Dies ist ein
diagnostisches Windmodell, kein RANS-/LES-Löser.

<a id="u-c"></a>

**U-C – SpatialTC.** Gleicher Commit und gleiche Literaturkennung wie U-S.
Gelesen: [postprocessor/spatialtc_algorithm.py](https://github.com/UMEP-dev/UMEP-processing/blob/a7798db1698c29fa5ba667e082e7ad564c20e8e8/postprocessor/spatialtc_algorithm.py).
Der Code bietet PET, UTCI und COMFA; er verarbeitet SOLWEIG-Tmrt, ein
URock-Windraster und `metforcing.txt`. Für PET wird das Windraster direkt
übergeben; für UTCI wird eine Potenzprofil-Umrechnung verwendet. Die
Sensorhöhe ist im gelesenen Stand auf 1,5 m gesetzt und als nachzutragende
URock-Metainformation kommentiert. KlimaCheck muss Höhe und Umrechnung
explizit führen. Das ältere
[Handbuch](literatur.md#umep_spatialtc_manual) nennt noch nur PET.

<a id="p-u"></a>

**P-U – PALM-USM.** Quelle [`palm_source25101`](literatur.md#palm_source25101),
Commit `d0c15822d0c60a665445286b3036ac04eef7a3d6`.
Gelesen: [urban_surface_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/urban_surface_mod.f90),
insbesondere `usm_surface_energy_balance` und die Initialisierung der
Materialparameter. Der laufende Widerstand ist wind-/zustandsabhängig;
ein Initialwert ist kein Beleg für einen konstanten Wärmeübergang.

<a id="p-s"></a>

**P-S – PALM-SLUrb.** Gleicher Commit wie P-U; Primärbeschreibung
[`karttunen2025slurb`](literatur.md#karttunen2025slurb).
Gelesen: [slurb_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/slurb_mod.f90),
insbesondere `slurb_resistance_model`, `rah_doe2`, `rah_kray`,
`calc_canyon_resistances` sowie Gebäude-/Belagtabellen am Modulende.
USM löst Gebäudeoberflächen auf; SLUrb parametrisiert nicht aufgelöste
Schluchten. Eine Quelle für Bausteine ist noch kein unveränderter
Modelltransfer auf einen Schulhof.

<a id="p-r"></a>

**P-R – PALM-Strahlung.** Gleicher Commit wie P-U. Gelesen und gezielt
durchsucht: [radiation_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/radiation_model_mod.f90),
unter anderem `radiation_interaction`, `radiation_calc_svf` und Einträge
zu Rand- und virtuellen Flächen. Primärbeschreibung:
[`kurc2021`](literatur.md#kurc2021). Die konkrete Fernfeld-Randbedingung
für KlimaCheck wird gesondert definiert.

<a id="p-l"></a>

**P-L – PALM-LSM und Materialwerte.** Gleicher Commit wie P-U.
Gelesen und gezielt durchsucht:
[land_surface_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/land_surface_model_mod.f90).
Enthält `lsm_energy_balance`, Boden-/Belagparameter und ausdrücklich
Tabellen für Wärmeleitfähigkeit und volumetrische Wärmekapazität.
Zusätzliche schichtweise Tabellen stehen in P-S. Diese sind nutzbare
Parametrisierungen; ihre Abbildung auf lokale Beläge muss dokumentiert werden.

<a id="p-v"></a>

**P-V – PALM-Vegetation.** Gleicher Commit wie P-U.
Gelesen und gezielt durchsucht:
[plant_canopy_model_mod.f90](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/plant_canopy_model_mod.f90).
Enthält LAD-Initialisierung, Kronenwiderstand und
`pcm_calc_transpiration_rate`. Die Vegetationswirkung auf Wind in URock
und ihre Wirkung auf Strahlung sind getrennte Parametrisierungen.

<a id="t-a"></a>

**T-A – TEB-Austausch.** Quelle [`teb_source`](literatur.md#teb_source),
Commit `b685f5f322d2ec55e4d9f8d72716d32f0b5200e9`.
Gelesen: [urban_exch_coef.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/urban_exch_coef.F90)
und [surface_aero_cond.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/surface_aero_cond.F90).
Zusätzlich gelesen:
[surface_ri.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/surface_ri.F90)
und [wind_threshold.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/wind_threshold.F90).
MASC95 setzt das Verhältnis z0/z0h; erst Richardson-Zahl, Austausch- und
Widerstandsroutinen bilden die vollständige Austauschrechnung. BRUT82 und
KAND07 sind andere Zweige. Stabile/instabile Schichtung, getrennte Wind-/
Temperaturhöhen und Schwachwindregularisierung sind konkrete Eingänge bzw.
Verfahrensbestandteile. KlimaChecks Windschließung steht separat im
[Zustandsvertrag](../../spec/physikalischer-zustandsvertrag.md).

<a id="c-b"></a>

**C-B – microclimc-Boden/Numerik.** Quelle
[`microclimc_source`](literatur.md#microclimc_source), Commit
`b28e81ea2dedbd7c4201b65267fbee65a44c4a8b`.
Gelesen: [R/code.R](https://github.com/ilyamaclean/microclimc/blob/b28e81ea2dedbd7c4201b65267fbee65a44c4a8b/R/code.R),
unter anderem `Thomas`, `ThomasV`, `leaftemp` und `soilinit`.
Der Thomas-Algorithmus ist im Code explizit benannt. Die Wahl eines
Newton-Verfahrens in KlimaCheck ist separat zu begründen und zu prüfen.

<a id="s-v"></a>

**S-V – SOLWEIG-Messvergleich.** Quelle
[`umep_solweig_validation`](literatur.md#umep_solweig_validation), Commit
`c31c5758236078b6b5f7bc9a931e2fce264bfc88`.
[Dateibelege und Prüfgrenzen für Göteborg](pruefnotiz-goeteborg.md).
Das Repository ist eine weitere SOLWEIG-Implementierung; die QGIS-Referenz
U-S/U-W/U-C wird davon getrennt versioniert.
