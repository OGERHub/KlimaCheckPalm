# Prüfnotiz: offene Implementierungen als Verfahrensbelege

Direktprüfung am 10.11.2026; KlimaCheck-Ausgangscommit
`6075e9350a8b8a60ccb1e27ca7fcd02861730ced`. Die folgenden Quelltexte wurden
geöffnet. Es wurden keine Fremdmodelle ausgeführt und keine neuen
Validierungsergebnisse erzeugt.

**Korrektur der bisherigen Einordnung:** Fehlende Codeverweise in unserer
Zuordnung sind keine fehlenden Verfahren. PALM und TEB enthalten konkrete
offene Implementierungen für Wärmeübergang und Oberflächenphysik. Auch
thermische Materialparameter sind im PALM-Code verfügbar. Die pauschalen
Aussagen „größte fachliche Lücke“ und „offene thermische Tabelle fehlt“ waren
durch unsere bisherige Prüfung nicht gedeckt.

| Modell und geprüfter Stand | Direkt gelesene Fundstelle | Was darin steht |
| --- | --- | --- |
| PALM, Commit `d0c15822d0c60a665445286b3036ac04eef7a3d6` (25.10.1) | [urban_surface_mod.f90, usm_surface_energy_balance, ab Zeile 4636](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/urban_surface_mod.f90#L4636) | Berechnet aerodynamische Widerstände; aufwärts gerichtete Flächen folgen der LSM-Formulierung, vertikale und abwärts gerichtete Flächen einer wind- und rauigkeitsabhängigen TUF-3D-Formulierung. |
| PALM, gleicher Commit, eigenständiges Modul SLUrb | [slurb_mod.f90, slurb_resistance_model, ab Zeile 8823](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/slurb_mod.f90#L8823) | Ausgeführte Zweige für DOE-2, Krayenhoff/Voogt und Rowley an Fassaden; Stabilitätsbehandlung und thermische Rauigkeit für horizontale Flächen. SLUrb und USM sind unterschiedliche Module und dürfen nicht gleichgesetzt werden. |
| PALM, gleicher Commit | [slurb_mod.f90, Materialtabellen ab Zeile 11180](https://gitlab.palm-model.org/releases/palm_model_system/-/blob/d0c15822d0c60a665445286b3036ac04eef7a3d6/packages/palm/model/src/slurb_mod.f90#L11180) | Belagsklassen mit Schichtdicke, volumetrischer Wärmekapazität, Wärmeleitfähigkeit, Rauigkeit und optischen Werten; unter anderem Asphalt und Beton. Kommentare verweisen teilweise auf Masson et al. (2002). |
| TEB, Commit `b685f5f322d2ec55e4d9f8d72716d32f0b5200e9` | [urban_exch_coef.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/urban_exch_coef.F90), [surface_aero_cond.F90](https://github.com/TEB-model/teb/blob/b685f5f322d2ec55e4d9f8d72716d32f0b5200e9/src/teb/surface_aero_cond.F90) | Die erste Routine implementiert die Optionen MASC95, BRUT82 und KAND07. Die zweite berechnet Wärmeleitwert und Widerstand mit getrennten stabilen/instabilen Zweigen. |
| SOLWEIG, Commit `c31c5758236078b6b5f7bc9a931e2fce264bfc88` | [Physikübersicht](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/docs/physics/index.md), [Klarheitsindex-Code](https://github.com/UMEP-dev/solweig/blob/c31c5758236078b6b5f7bc9a931e2fce264bfc88/pysrc/solweig/physics/clearnessindex_2013b.py) | Offen dokumentierte Strahlungsbausteine und ausführbarer meteorologischer Hilfscode. SOLWEIG selbst ist ein Strahlungsmodell; ein eigener RANS-Löser ist keine Voraussetzung für seinen Betrieb. |

Ein konkretes Beispiel aus PALM-USM: Der Kommentar beschreibt den konvektiven
Koeffizienten als `h = r_w * (11.8 + 4.2 * U_eff) - 4.0`. Der ausführbare Code
berechnet daraus `r_a = rho_cp / h`, berücksichtigt einen Mindestwind und
begrenzt anschließend den Widerstand. `U_eff` wird aus lokalen
Geschwindigkeitskomponenten gewonnen. Ein Initialwert von `r_a` an anderer
Stelle ist deshalb kein konstanter Austauschkoeffizient des laufenden Modells.
Dies sind übertragene Codeformeln, keine hier berechneten Ergebnisse.

Die Verfügbarkeit dieser Bausteine erlaubt eine konkrete Auswahl für
KlimaCheck. Zu dokumentieren sind pro gewähltem Baustein: Fundstelle und
Version, Eingangsgrößen samt Bezugsmaßstab, benötigte Abhängigkeiten,
Parameterwerte und der vorgesehene Prüffall. Beispielsweise muss KlimaCheck
festlegen, wie es den lokalen Wind einer PALM-Formel ohne eigenen
Strömungslöser bereitstellt. Daraus folgt kein Bedarf, die Austauschformel
neu zu erfinden.

Weiterhin nicht vollständig geprüft sind sämtliche Varianten der genannten
Modelle, der genaue ENVI-met-5.9-Algorithmus und alle übrigen Bausteine der
Ausbauliste. Daraus wird hier keine Aussage über deren fachliche Abdeckung
abgeleitet.

Literaturkennungen: `palm_source25101`, `teb_source`,
`umep_solweig_validation`, `resler2017`, `krayenhoff2007`, `masson2000` und
`masson2002` in [BibTeX](literatur.bib) und [Literaturübersicht](literatur.md).
