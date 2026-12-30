# PALM source corrections in KlimaCheck

[English](palm-source-corrections.en.md)

Status 30.12.2026. KlimaCheck changes three source files of PALM 25.10.1 (commit
`d0c15822d0c60a665445286b3036ac04eef7a3d6`) for every LES. These corrections are **not confirmed by the PALM
developers**.

For each LES, KlimaCheck reads the three files from the build directory
`MAKE_DEPOSITORY_<configuration>`. It writes the resulting copies to
`<job>/USER_CODE/`, which palmrun compiles via `%user_source_path`.
The code checks the expected locations for all six corrections. The
separable filter affects four loops, and an already corrected source is
recognised. Missing or ambiguous locations stop the case build with a
message. The case file `fall.json` records each correction under
`palm_quelltext`, including the reason and the SHA-256 hashes of the
source file read and of the resulting USER_CODE file. The run report
lists the corrections under model adjustments.

Line numbers refer to `packages/palm/model/src/` of PALM 25.10.1.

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

[`install/patches/palm_25.10.1_klimacheck.patch`](../../install/patches/palm_25.10.1_klimacheck.patch) contains all
six corrections against the unchanged files. It is generated from `palm_quelltext.KORREKTUREN` by
`scripts/palm_patch_erzeugen.py`; the test `core/tests/test_palm_quelltext.py` (`PatchDatei`) checks that the patch
matches the code. To apply it in a PALM 25.10.1 source tree:

```bash
cd palm_model_system-d0c15822d0c60a665445286b3036ac04eef7a3d6
patch -p1 --dry-run < <klimacheck>/install/patches/palm_25.10.1_klimacheck.patch   # check first
patch -p1 < <klimacheck>/install/patches/palm_25.10.1_klimacheck.patch
```

Then rebuild PALM (`palmbuild`). KlimaCheck itself does not need this; it uses `USER_CODE` per case. PALM is free
software under the GNU General Public License, version 3 or later. The patch contains PALM code and is under the same
licence.

## 1. Boundary errors

The three boundary corrections change boundary values where their respective
conditions apply. The result view, run list and report identify LES runs
computed without the corrections.

**1a. v at the left (west) boundary** — `synthetic_turbulence_generator_mod.f90`, `stg_main`, line 1526, branch for
offline nesting and child domains. Reason in `fall.json`: `stg_west_boundary_v`.

- In PALM: `v(k,j,-1) = ( v(k,j,nxr+1) + dist_yz(k,j,2) ) * …`. The boundary value of v is replaced by the value at
  `nxr+1`. For u and w at the same boundary, PALM uses the boundary value itself.
- Change: `v(k,j,-1) = ( v(k,j,-1) + dist_yz(k,j,2) ) * …`. The similar line at the right boundary (line 1563,
  `nxr+1` on both sides) is correct and stays.
- Consequence: `nxr` is the last local index of the left-most process. With more than one process along x, `nxr+1`
  lies inside the model domain, so v at the left boundary comes from the interior, and the place depends on the domain
  decomposition. With inflow from the west, this distorted v enters the domain.
- Evidence: LES `kc_palm_liebig_ist_ist_v0_2_0_3` (211 × 379 × 88 grid points, dx = 1 m, 8 processes, 2 × 4, offline
  nesting, buildings). The left subdomain has 106 columns, so `nxr+1` is x index 106. 30-min means of v at 14.5 m:
  during inflow from the west, v at x = 0 correlates with v at x = 106 with 0.99, and the correlation over x = 40 to
  204 is highest exactly at x = 106; u and w show no such maximum. Mean v 1:30 to 2:00 h: prescribed about
  −0.56 m/s, right boundary −0.60 m/s, left boundary −0.33 m/s, x = 106 −0.29 m/s.
- Evidence with the correction: LES `kc_palm_liebig_ist_ist_v0_2_0_4` with the five corrections available on 25 December, otherwise the same as
  `kc_palm_liebig_ist_ist_v0_2_0_3`. Means of v at 14.5 m during inflow from the west, without the correction
  (`v0_2_0_3`) and with it (`v0_2_0_4`):

  | Mean | Left boundary | Right boundary | Correlation of the left boundary with x = 106 |
  |---|---|---|---|
  | 0:00 to 0:30 h, prescribed 0.99 m/s | 0.67 → 0.99 m/s | 1.04 → 1.06 m/s | 0.99 → −0.17 |
  | 1:30 to 2:00 h, prescribed −0.56 m/s | −0.33 → −0.56 m/s | −0.60 → −0.64 m/s | 0.99 → −0.18 |

  With the correction, the left (west) boundary meets the prescribed value to two decimal places, and v there no
  longer follows x = 106. This is a check by KlimaCheck; the PALM developers have not confirmed the correction.

**1b. q_p at the south boundary** — `nesting_offl_mod.f90`, `nesting_offl_bc`, line 2172. Reason:
`nesting_offl_south_q_p`.

- In PALM: `IF ( humidity )  q_p(:,nys+1,:) = q(:,nys-1,:)`. u, w and pt use `nys-1` in the same block.
- Change: `q_p(:,nys-1,:) = q(:,nys-1,:)`.
- Consequence: the second time level of humidity is written to a row inside
  the domain. The southern ghost row receives the value with the correction.
  The effect on the results is not quantified.
- Evidence: found by reading the code; the other three boundaries are consistent.

**1c. Corner ghost points of u and v** — `nesting_offl_mod.f90`, `nesting_offl_bc`, inserted before line 2141
(`!-- Finally, set second time level.`). Reason: `nesting_offl_corner_ghost_points`.

- In PALM: `nesting_offl_bc` sets u and v on the four sides, but not at the corner points outside the domain (for
  example `u(:,nys-1,nxl)` or `v(:,nyn+1,nxr+1)`). These keep their initial value.
- Change: one block that sets, for each corner with Dirichlet boundaries on both sides, the u and v corner points to
  the current boundary value of the neighbouring cell. Nothing else changes.
- Consequence: with turning wind, the old corner value creates artificial shear in the corner cell, the subgrid
  turbulent kinetic energy grows, and the diffusion criterion lowers the time step of the whole domain.
- Evidence: finding of the project lead, time step 0.23 s instead of 0.35 s. The test
  `core/tests/test_palm_quelltext.py` compiles the block with gfortran on a small field: all eight corner regions get
  the boundary value, the interior stays unchanged.

## 2. Compiler

**a33 with GCC vectorisation** — `synthetic_turbulence_generator_mod.f90`, `calc_coeff_matrix`, loop at line 2380.
Reason: `stg_a33_sqrt_vectorized`.

- In PALM: `SQRT( a33(k) )` (line 2383) stands inside `IF ( a33(k) > 10E-6_wp )`. GCC 13.3 with `-O3` vectorises the
  loop and computes the square root before the test (`sqrtpd`). With negative `a33`, `-ffpe-trap=invalid` stops the
  run, although the result would be discarded.
- Change: one line `!GCC$ NOVECTOR` directly before `DO  k = nzb+1, nzt+1`. The formulas stay the same.
- Consequence: without it, the run stops with SIGFPE. Results do not change.
- Evidence: LES `kc_palm_liebig_ist_ist_v0_2_0_1` stopped with SIGFPE at the start of part 7 (model time 3:00) and
  continued from the restart with the line. A test loop with negative `a33`, compiled with gfortran 13.3 and the
  options of the palmrun configuration, stopped without the line and gave `10E-8` with it.

## 3. Speed only

**Separable filter of the seeds** — `synthetic_turbulence_generator_mod.f90`, `stg_generate_seed_yz` (lines 1920,
1933) and `stg_generate_seed_xz` (lines 2094, 2107). Reason: `stg_seed_separable_filter`.

- In PALM: for each boundary point, the seed sums over a rectangle of eddy size, `b_y(jj,k) * b_z(kk,k) *
  rand_it(k+kk,j+jj)`.
- Change: the filter is separable per height. The four loops (local and distributed, in both routines) first sum along
  z into a helper array `seed_z`, then along the horizontal direction; one declaration of `seed_z` per routine.
- Consequence: same result except rounding; less computing time, most of all when the eddies are large.
- Evidence: in a test run at 14 h local time, `synthetic_turbulence_gen` took 87.6 of 254 s, of which 85.2 s were
  `STG f_n factors`. The test `core/tests/test_palm_quelltext.py` compiles the old and the new routines with the
  options of the palmrun configuration and compares them for eddy sizes of 3, 30 and 90 points: at most 1E-12 relative
  difference.

## 4. Humidity at 2 m

In PALM 25.10.1, the linear branch of `calc_2m_mixing_ratio` in
`diagnostic_output_quantities_mod.f90` (lines 4635–4636) multiplies the
height difference by the spacing of the two adjacent levels. The
case-specific source divides by the spacing. The surface-layer
similarity branch is untouched. The record in `fall.json` uses the
reason `diagnostic_2m_mixing_ratio_spacing`.

The two forms coincide numerically when the levels are 1 m apart.
For wider spacing, the original formula increases the magnitude of
the interpolation increment. In a calculation on 30 December 2026
with synthetic humidity values of 8 and 10 g/kg centred on 2 m,
the original expression at 2 m level spacing yields 12 g/kg and
the corrected one 9 g/kg. Using the KlimaCheck UTCI calculation,
with 2 m/s reference wind, 1000 hPa surface pressure and the
air/radiant temperature pairs 30/55 °C and 35/60 °C, the difference
is +0.60 and +0.49 °C respectively. This is a calculation with
synthetic profiles using the comfort code at `acb3cb6`, without
a PALM run.

The case-local change affects future PALM output. A correction added
before a continuation applies to the new output only. KlimaCheck
calculates UTCI when reading the stored files. It preferentially uses
the matching terrain-following mask where available. To reconstruct
the exact linear 2-m humidity from stored fields, the two original
vapour mixing ratios and the heights that bound the target level
must be known. A stored `qv_2m` value alone gives insufficient
information for that reconstruction.

## Known platform issues

Not errors in PALM; documented here, not reported to the PALM developers (creu 27.12.2026 and 28.12.2026).

- **SIGFPE in `MPI_INIT` under Debian 13 (Open MPI 5.0.7).** Open MPI 5.0.7 loads libxml2 through hwloc. libxml2
  divides by zero while it sets itself up (open-mpi/ompi #13291). PALM is compiled with
  `-ffpe-trap=invalid,zero,overflow` (`install/konfiguration.py`, `PALM_COMPILEROPTIONEN`), so every process stops
  with SIGFPE inside `MPI_INIT`, before PALM writes any output (smoke test
  `kc_klimacheck_testhof_rauchtest_20261227101630_156534`, 16 of 16 processes at the same address).
  **Remedy:** `HWLOC_LIBXML=0` makes hwloc use its own XML reader. The run script and the shell scripts set it before
  every MPI start; a value that is already set is kept (`laufzeit.MPI_HWLOC_XML`, `laufzeit.mpi_ohne_netz`). Checked
  by creu on 27.12.2026 under Debian 13 (smoke test `kc_klimacheck_testhof_rauchtest_20261227102348_162903`).
- **`MPI_FINALIZE` hangs after a network outage (Open MPI 5.0.7).** Under Open MPI 5 the PALM processes keep their
  PMIx connection to `prterun` over the network card, even with `OMPI_MCA_oob_tcp_if_include=lo`. If the network
  goes down during the run, `MPI_FINALIZE` hangs for about 940 s and the run ends with “exiting improperly”
  (`kc_palm_liebig_ist_ist_v0_2_0_5`, reproduced by creu with 5.0.7). **Remedy:** `PMIX_MCA_ptl_tcp_if_include=lo`
  before every MPI start; a value that is already set is kept (`laufzeit.MPI_PMIX_OHNE_NETZ`,
  `laufzeit.mpi_ohne_netz`). Open MPI 4.1.6 also runs with it. During a LES on 27.12.2026 all palm–`prterun`
  connections ran over 127.0.0.1 (`ss -tnp`); a LES with a network outage is not yet shown.
- **Two runs on the same cores (Open MPI 5.0.7).** Open MPI 5 binds every run to the first cores, so two runs
  started next to each other share the same cores (reproduced by creu with 5.0.7). **Remedy:**
  `PRTE_MCA_hwloc_default_binding_policy=none`; Linux then distributes the processes. A value that is already set is
  kept (`laufzeit.MPI_OHNE_BINDUNG`). Open MPI 4.1.6 also runs with it. Two LES with 16 processes each ran on
  27.12.2026 on 32 different physical cores at about 100 % each.
- **Abort with `MPI_ERR_ARG` in `MPI_Type_create_subarray` while writing the view factors (unhandled edge case:
  subdomains smaller than PALM provides for).** If the subdomains are too small, one process gets no surface
  elements in `rd_mpi_io_surface_filetypes` (`restart_data_mpi_io_mod.f90`) and passes the size 0
  (`kc_klimacheck_testhof_ist_v0_2_0_3` and `_5`, 129 x 129 points, 16 processes). Occurs with Open MPI 4.1.6 and
  5.0.7. Only documented, not reported to the PALM developers (creu 28.12.2026). **Remedy:** the number of processes follows the domain size
  (`laufzeit.kerne_fuer_gebiet`, [run management](../laufverwaltung.en.md)). Since 28.12.2026 the view factor file
  is no longer written at all: every part computes the view factors itself (`palmteile.aktivierung`, RAD0058 in
  continuation parts). The core count by domain size stays.

## Notes

- The evidence run for the boundary errors, `kc_palm_liebig_ist_ist_v0_2_0_3`, already contained the three older
  corrections (1c, 2 and 3). The lines of 1a and 1b were unchanged there, as in PALM.
- The effect of 1b on the results is not quantified.
- Each correction is recorded per case. A LES started without one of the boundary corrections is marked; comparing it
  with a LES that has them gives a warning.
- The same decisions in German: [DECISIONS](../../DECISIONS.md) (24.12. and 25.12.2026),
  [Method, section 8](methode-les-tagesgang.md#8-eingriffe-in-werkzeuge),
  [Run management](../laufverwaltung.md#palm-quelltextkorrektur-je-les).
