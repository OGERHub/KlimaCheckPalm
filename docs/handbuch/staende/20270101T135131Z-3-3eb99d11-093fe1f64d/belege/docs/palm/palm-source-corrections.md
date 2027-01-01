# PALM-Quelltextkorrekturen in KlimaCheck

[English](palm-source-corrections.en.md)

Stand 30.12.2026. KlimaCheck ändert für jede LES drei Quelldateien von PALM 25.10.1
(Commit `d0c15822d0c60a665445286b3036ac04eef7a3d6`). Diese Korrekturen sind
**von den PALM-Entwicklern nicht bestätigt**.

KlimaCheck liest die drei Dateien für jede LES aus dem Bauverzeichnis
`MAKE_DEPOSITORY_<configuration>` und schreibt die bearbeiteten Kopien nach
`<job>/USER_CODE/`. palmrun übersetzt sie über `%user_source_path`.
Der Code prüft die erwarteten Fundstellen aller sechs Korrekturen. Der separable
Filter betrifft vier Schleifen; bereits korrigierte Quellen werden erkannt.
Fehlende oder mehrdeutige Fundstellen beenden den Fallbau mit einer Meldung.
Die Falldatei `fall.json` erfasst jede Korrektur unter `palm_quelltext`, mit Grund
und SHA-256-Prüfsummen der gelesenen Quelle und der resultierenden USER_CODE-Datei.
Der Laufbericht führt die Korrekturen unter Modellanpassungen auf.

Zeilennummern beziehen sich auf `packages/palm/model/src/` von PALM 25.10.1.

## Die sechs Änderungen im Überblick

Eine Geisterzelle ist eine Hilfszelle unmittelbar außerhalb des Rechengitters.
PALM hinterlegt dort Randwerte für die Rechnung in den benachbarten
Gitterzellen. Der Liebig-Vergleich unten belegt das Fehlerbild der
Querwindkomponente am Westrand. Der Fehler in der Feuchtezuweisung am
Südrand wurde im PALM-Quelltext gefunden.

| Änderung | Wirkung |
| --- | --- |
| Querwind am Westrand | Der Turbulenzgenerator verwendet in der westlichen Geisterzelle den Randwert der Querkomponente. |
| Feuchte am Südrand | Beim Offline-Nesting wird die zweite Feuchte-Zeitebene in die südliche Geisterzelle geschrieben. |
| Ecken beim Offline-Nesting | Wo zwei Dirichlet-Ränder zusammentreffen, übernimmt die Ecke die aktuellen benachbarten Randwerte für u und v. |
| Wurzel im a33-Zweig | Die betroffene Schleife wird von der GCC-Vektorisierung ausgenommen. Damit bleibt die Wurzel im vorgesehenen Zweig. |
| Filter der Zufallsfelder | Der Filter wird als zwei eindimensionale Summen berechnet. Die geänderte Summationsfolge kann Rundungsunterschiede ergeben. |
| Feuchtdiagnose in 2 m | Die lineare Interpolation von `qv_2m` teilt durch den Höhenabstand der Stützstellen. |

Der Fallbauer erzeugt die geänderten Kopien in USER_CODE und protokolliert
die Originale und Korrekturen. Die Abschnitte unten nennen die PALM-Fundstellen,
das Fehlerbild und die vorhandenen Nachweise für jede Änderung.
[Implementierung](../../core/klimacheck_core/palm_quelltext.py)
· [Tests](../../core/tests/test_palm_quelltext.py).

## Patch

[`install/patches/palm_25.10.1_klimacheck.patch`](../../install/patches/palm_25.10.1_klimacheck.patch)
enthält alle sechs Korrekturen gegenüber den unveränderten Dateien.
`scripts/palm_patch_erzeugen.py` erzeugt ihn aus `palm_quelltext.KORREKTUREN`.
Der Test `core/tests/test_palm_quelltext.py` (`PatchDatei`) prüft, dass Patch und Code
übereinstimmen. Anwendung in einem PALM-25.10.1-Quellverzeichnis:

```bash
cd palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6
patch -p1 --dry-run < <klimacheck>/install/patches/palm_25.10.1_klimacheck.patch   # check first
patch -p1 < <klimacheck>/install/patches/palm_25.10.1_klimacheck.patch
```

Danach PALM mit `palmbuild` neu bauen. KlimaCheck selbst benötigt diesen Schritt
nicht, weil es je Fall `USER_CODE` verwendet. PALM ist freie Software unter der
GNU General Public License, Version 3 oder neuer. Der Patch enthält PALM-Code und
steht unter derselben Lizenz.

<a id="1-boundary-errors"></a>

## 1. Randfehler

Die drei Randkorrekturen ändern Randwerte, wenn ihre jeweiligen Bedingungen
zutreffen. Ergebnisansicht, Laufliste und Bericht kennzeichnen LES-Läufe,
die ohne die Korrekturen gerechnet wurden.

**1a. v am linken Westrand** — `synthetic_turbulence_generator_mod.f90`, `stg_main`,
Zeile 1526, Zweig für Offline-Nesting und untergeordnete Gebiete.
Grund in `fall.json`: `stg_west_boundary_v`.

- In PALM: `v(k,j,-1) = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) * …`. Der Randwert
  von v wird durch den Wert bei `nxr+1` ersetzt. Für u und w am selben Rand
  verwendet PALM den Randwert selbst.
- Änderung: `v(k,j,-1) = ( v(k,j,-1) + dist_yz(k,j,2) ) * …`. Die ähnliche
  Zeile am rechten Rand (Zeile 1563, `nxr+1` auf beiden Seiten) ist richtig
  und bleibt erhalten.
- Folge: `nxr` ist der letzte lokale Index des äußersten linken Prozesses.
  Bei mehreren Prozessen in x-Richtung liegt `nxr+1` im Modellgebiet. Der
  Wert von v am linken Rand stammt dann aus dem Inneren; dessen Lage hängt
  von der Gebietszerlegung ab. Bei Einstrom aus Westen gelangt dieser
  verfälschte Wert in das Gebiet.
- Nachweis: LES `kc_palm_liebig_ist_ist_v0_2_0_3` (211 × 379 × 88 Gitterpunkte,
  dx = 1 m, 8 Prozesse, 2 × 4, Offline-Nesting, Gebäude). Das linke Teilgebiet
  hat 106 Spalten, `nxr+1` ist daher x-Index 106. In den 30-min-Mitteln von v
  in 14,5 m korreliert v bei x = 0 während des Einstroms aus Westen mit v
  bei x = 106 mit 0,99. Unter den Positionen x = 40 bis 204 liegt das Maximum
  genau bei x = 106; u und w zeigen dort kein solches Maximum. Mittel von v
  von 1:30 bis 2:00 h: Vorgabe etwa −0,56 m/s, rechter Rand −0,60 m/s,
  linker Rand −0,33 m/s, x = 106 −0,29 m/s.
- Nachweis mit Korrektur: LES `kc_palm_liebig_ist_ist_v0_2_0_4` mit den fünf
  am 25. Dezember verfügbaren Korrekturen, sonst gleich wie
  `kc_palm_liebig_ist_ist_v0_2_0_3`. Mittel von v in 14,5 m bei Einstrom aus
  Westen, ohne Korrektur (`v0_2_0_3`) und mit ihr (`v0_2_0_4`):

  | Mittel | Linker Rand | Rechter Rand | Korrelation des linken Rands mit x = 106 |
  |---|---|---|---|
  | 0:00 bis 0:30 h, Vorgabe 0,99 m/s | 0,67 → 0,99 m/s | 1,04 → 1,06 m/s | 0,99 → −0,17 |
  | 1:30 bis 2:00 h, Vorgabe −0,56 m/s | −0,33 → −0,56 m/s | −0,60 → −0,64 m/s | 0,99 → −0,18 |

  Mit Korrektur trifft der linke Westrand die Vorgabe auf zwei
  Nachkommastellen; v folgt dort nicht mehr dem Wert bei x = 106. Dies ist
  eine Prüfung durch KlimaCheck, keine Bestätigung der PALM-Entwickler.

**1b. q_p am Südrand** — `nesting_offl_mod.f90`, `nesting_offl_bc`, Zeile 2172.
Grund: `nesting_offl_south_q_p`.

- In PALM: `IF ( humidity )  q_p(:,nys+1,:) = q(:,nys-1,:)`. u, w und pt
  verwenden im selben Block `nys-1`.
- Änderung: `q_p(:,nys-1,:) = q(:,nys-1,:)`.
- Folge: Die zweite Feuchte-Zeitebene wird in eine Zeile innerhalb des
  Gebiets geschrieben. Mit Korrektur erhält die südliche Geisterzeile
  diesen Wert. Die Auswirkung auf die Ergebnisse ist nicht quantifiziert.
- Nachweis: beim Lesen des Quelltexts gefunden; die anderen drei Ränder
  sind konsistent.

**1c. Eck-Geisterpunkte von u und v** — `nesting_offl_mod.f90`,
`nesting_offl_bc`, eingefügt vor Zeile 2141
(`!-- Finally, set second time level.`). Grund: `nesting_offl_corner_ghost_points`.

- In PALM: `nesting_offl_bc` setzt u und v an den vier Seiten, aber nicht an
  den Eckpunkten außerhalb des Gebiets, etwa `u(:,nys-1,nxl)` oder
  `v(:,nyn+1,nxr+1)`. Dort bleiben die Anfangswerte erhalten.
- Änderung: Ein Block setzt an jeder Ecke mit Dirichlet-Rändern auf beiden
  Seiten die Eckwerte von u und v auf den aktuellen Randwert der Nachbarzelle.
  Weitere Änderungen enthält der Block nicht.
- Folge: Bei drehendem Wind erzeugt der alte Eckwert eine künstliche
  Scherung in der Eckzelle. Die nicht aufgelöste turbulente kinetische
  Energie wächst, und das Diffusionskriterium senkt den Zeitschritt für das
  ganze Gebiet.
- Nachweis: Befund der Projektleitung, Zeitschritt 0,23 s statt 0,35 s. Der
  Test `core/tests/test_palm_quelltext.py` übersetzt den Block mit gfortran
  für ein kleines Feld: Alle acht Eckbereiche erhalten den Randwert, das
  Innere bleibt unverändert.

## 2. Compiler

**a33 bei GCC-Vektorisierung** — `synthetic_turbulence_generator_mod.f90`,
`calc_coeff_matrix`, Schleife in Zeile 2380. Grund: `stg_a33_sqrt_vectorized`.

- In PALM steht `SQRT( a33(k) )` (Zeile 2383) innerhalb von
  `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 vektorisiert die Schleife mit `-O3`
  und berechnet die Wurzel vor der Bedingung (`sqrtpd`). Bei negativem `a33`
  beendet `-ffpe-trap=invalid` den Lauf, obwohl das Ergebnis verworfen würde.
- Änderung: Eine Zeile `!GCC$ NOVECTOR` unmittelbar vor
  `DO  k = nzb+1, nzt+1`. Die Formeln bleiben gleich.
- Folge: Ohne diese Zeile bricht der Lauf mit SIGFPE ab. Die Ergebnisse
  ändern sich nicht.
- Nachweis: LES `kc_palm_liebig_ist_ist_v0_2_0_1` brach zu Beginn von Teil 7
  (Modellzeit 3:00) mit SIGFPE ab und wurde mit dieser Zeile ab der Sicherung
  fortgesetzt. Eine Testschleife mit negativem `a33`, übersetzt mit gfortran
  13.3 und den Optionen der palmrun-Konfiguration, brach ohne die Zeile ab
  und ergab mit ihr `10E-8`.

<a id="3-speed-only"></a>

## 3. Nur Rechenzeit

**Separabler Filter der Zufallsfelder** — `synthetic_turbulence_generator_mod.f90`,
`stg_generate_seed_yz` (Zeilen 1920, 1933) und `stg_generate_seed_xz`
(Zeilen 2094, 2107). Grund: `stg_seed_separable_filter`.

- In PALM summiert der Ansatz für jeden Randpunkt über ein Rechteck von
  Wirbelgröße: `b_y(jj,k) * b_z(kk,k) * rand_it(k+kk,j+jj)`.
- Änderung: Der Filter ist je Höhe separabel. Die vier Schleifen, lokal und
  verteilt in beiden Routinen, summieren zuerst in z-Richtung in das Hilfsfeld
  `seed_z`, danach waagerecht. Jede Routine erhält eine Deklaration von `seed_z`.
- Folge: Bis auf Rundung dasselbe Ergebnis bei geringerer Rechenzeit,
  besonders für große Wirbel.
- Nachweis: In einem Testlauf um 14 Uhr Ortszeit benötigte
  `synthetic_turbulence_gen` 87,6 von 254 s, davon entfielen 85,2 s auf
  `STG f_n factors`. Der Test `core/tests/test_palm_quelltext.py` übersetzt die
  alte und die neue Routine mit den Optionen der palmrun-Konfiguration und
  vergleicht Wirbelgrößen von 3, 30 und 90 Punkten: höchstens 1E-12 relative
  Abweichung.

<a id="4-humidity-at-2-m"></a>

## 4. Feuchte in 2 m

Der lineare Zweig von `calc_2m_mixing_ratio` in PALM 25.10.1,
`diagnostic_output_quantities_mod.f90` (Zeilen 4635–4636), multipliziert
den Höhenabstand mit der Schichtweite der benachbarten Ebenen. Die
fallbezogene Quellkopie teilt durch die Schichtweite. Der Zweig für das
Ähnlichkeitsprofil der bodennahen Schicht bleibt unverändert. Der Nachweis
in `fall.json` verwendet den Grund `diagnostic_2m_mixing_ratio_spacing`.

Bei einem Ebenenabstand von 1 m stimmen beide Formen zahlenmäßig überein.
Bei größerem Abstand vergrößert die ursprüngliche Formel den Betrag des
Interpolationszuwachses. Eine Rechnung vom 30. Dezember 2026 mit
synthetischen Feuchtewerten von 8 und 10 g/kg, deren Ebenen symmetrisch
um 2 m liegen, ergibt bei 2 m Ebenenabstand ursprünglich 12 g/kg und
korrigiert 9 g/kg. Mit KlimaChecks UTCI-Rechnung, 2 m/s Bezugswind,
1000 hPa Bodendruck und den Paaren aus Luft- und Strahlungstemperatur
30/55 °C und 35/60 °C beträgt die Differenz +0,60 beziehungsweise
+0,49 °C. Dies ist eine Rechnung mit synthetischen Profilen und dem
Komfortcode auf `acb3cb6`, ohne PALM-Lauf.

Die fallbezogene Änderung betrifft künftige PALM-Ausgaben. Wird sie vor
einer Fortsetzung ergänzt, gilt sie nur für deren neue Ausgaben. KlimaCheck
berechnet UTCI beim Lesen der gespeicherten Dateien und verwendet bevorzugt
die zeitlich passende geländefolgende Maske, soweit vorhanden. Um den
genauen linearen 2-m-Feuchtewert aus gespeicherten Feldern nachzurechnen,
müssen die beiden ursprünglichen Wasserdampf-Mischungsverhältnisse und
die Höhen bekannt sein, zwischen denen die Zielebene liegt. Ein einzelner
gespeicherter `qv_2m`-Wert reicht dafür nicht.

<a id="known-platform-issues"></a>

## Bekannte Plattformprobleme

Dies sind keine PALM-Fehler. Sie sind hier dokumentiert und wurden den
PALM-Entwicklern nicht gemeldet (creu 27.12.2026 und 28.12.2026).

- **SIGFPE in `MPI_INIT` unter Debian 13 (Open MPI 5.0.7).** Open MPI 5.0.7
  lädt libxml2 über hwloc. libxml2 teilt beim Einrichten durch null
  (open-mpi/ompi #13291). PALM ist mit `-ffpe-trap=invalid,zero,overflow`
  übersetzt (`install/konfiguration.py`, `PALM_COMPILEROPTIONEN`). Deshalb
  beendet sich jeder Prozess mit SIGFPE in `MPI_INIT`, bevor PALM Ausgaben
  schreibt (Rauchtest `kc_klimacheck_testhof_rauchtest_20261227101630_156534`,
  16 von 16 Prozessen an derselben Adresse).
  **Abhilfe:** `HWLOC_LIBXML=0` lässt hwloc seinen eigenen XML-Leser nutzen.
  Laufskript und Shellskripte setzen dies vor jedem MPI-Start; ein bereits
  gesetzter Wert bleibt erhalten (`laufzeit.MPI_HWLOC_XML`,
  `laufzeit.mpi_ohne_netz`). Geprüft durch creu am 27.12.2026 unter Debian 13
  (Rauchtest `kc_klimacheck_testhof_rauchtest_20261227102348_162903`).
- **`MPI_FINALIZE` hängt nach einem Netzausfall (Open MPI 5.0.7).** Unter
  Open MPI 5 halten die PALM-Prozesse ihre PMIx-Verbindung zu `prterun` über
  die Netzwerkkarte, auch mit `OMPI_MCA_oob_tcp_if_include=lo`. Fällt das Netz
  während des Laufs aus, hängt `MPI_FINALIZE` etwa 940 s; der Lauf endet mit
  „exiting improperly“ (`kc_palm_liebig_ist_ist_v0_2_0_5`, von creu mit 5.0.7
  reproduziert). **Abhilfe:** `PMIX_MCA_ptl_tcp_if_include=lo` vor jedem
  MPI-Start; ein bereits gesetzter Wert bleibt erhalten
  (`laufzeit.MPI_PMIX_OHNE_NETZ`, `laufzeit.mpi_ohne_netz`). Open MPI 4.1.6
  läuft ebenfalls damit. Bei einer LES am 27.12.2026 liefen alle
  PALM–`prterun`-Verbindungen über 127.0.0.1 (`ss -tnp`); eine LES mit
  Netzausfall ist noch nicht nachgewiesen.
- **Zwei Läufe auf denselben Kernen (Open MPI 5.0.7).** Open MPI 5 bindet jeden
  Lauf an die ersten Kerne. Zwei nebeneinander gestartete Läufe teilen sich
  daher dieselben Kerne (von creu mit 5.0.7 reproduziert).
  **Abhilfe:** `PRTE_MCA_hwloc_default_binding_policy=none`; Linux verteilt
  die Prozesse dann selbst. Ein bereits gesetzter Wert bleibt erhalten
  (`laufzeit.MPI_OHNE_BINDUNG`). Open MPI 4.1.6 läuft ebenfalls damit.
  Zwei LES mit jeweils 16 Prozessen liefen am 27.12.2026 auf 32 verschiedenen
  physischen Kernen mit jeweils etwa 100 % Auslastung.
- **Abbruch mit `MPI_ERR_ARG` in `MPI_Type_create_subarray` beim Schreiben
  der Sichtfaktoren: unbehandelter Randfall bei kleineren Teilgebieten als
  in PALM vorgesehen.** Sind die Teilgebiete zu klein, erhält ein Prozess
  in `rd_mpi_io_surface_filetypes` (`restart_data_mpi_io_mod.f90`) keine
  Oberflächenelemente und übergibt die Größe 0
  (`kc_klimacheck_testhof_ist_v0_2_0_3` und `_5`, 129 x 129 Punkte,
  16 Prozesse). Tritt mit Open MPI 4.1.6 und 5.0.7 auf. Nur dokumentiert,
  den PALM-Entwicklern nicht gemeldet (creu 28.12.2026).
  **Abhilfe:** Die Prozesszahl folgt der Gebietsgröße
  (`laufzeit.kerne_fuer_gebiet`, [Laufverwaltung](../laufverwaltung.md)).
  Seit 28.12.2026 wird die Sichtfaktordatei gar nicht mehr geschrieben:
  Jeder Teil berechnet die Sichtfaktoren selbst (`palmteile.aktivierung`,
  RAD0058 in Fortsetzungsteilen). Die Kernzahl nach Gebietsgröße bleibt bestehen.

<a id="notes"></a>

## Hinweise

- Der Beleglauf für die Randfehler, `kc_palm_liebig_ist_ist_v0_2_0_3`,
  enthielt bereits die drei älteren Korrekturen 1c, 2 und 3. Die Zeilen für
  1a und 1b waren dort unverändert wie in PALM.
- Die Auswirkung von 1b auf die Ergebnisse ist nicht quantifiziert.
- Jede Korrektur wird je Fall protokolliert. Eine LES ohne eine der
  Randkorrekturen wird gekennzeichnet; ihr Vergleich mit einer LES mit
  diesen Korrekturen zeigt einen Warnhinweis.
- Dieselben Entscheidungen: [DECISIONS](../../DECISIONS.md)
  (24.12. und 25.12.2026),
  [Methode, Abschnitt 8](methode-les-tagesgang.md#8-eingriffe-in-werkzeuge),
  [Laufverwaltung](../laufverwaltung.md#palm-quelltextkorrektur-je-les).
