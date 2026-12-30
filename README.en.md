# KlimaCheck

**[Open the application](https://palm.spatialmodeling.org/)** · **[Deutsch](README.md)** · [User guide](docs/web/en/anleitung.md)

KlimaCheck is a browser application for studying microclimates in schools,
higher education and planning. Compare how trees, paving and buildings change
radiation, temperature and thermal stress. Set up a site from open geodata or
your own mapping, then explore PALM maps and time series or export them to QGIS.

## Teaching

In **Planning the schoolyard**, learners form a hypothesis and compare prepared
baseline and plan results over the day. They can then design and calculate
their own interventions as an optional extension. The course lead prepares
the run pair and tasks. Administrators manage accounts, roles and the
bilingual learning path library.

[Teacher's guide](docs/web/en/handreichung-schulhof.md) · [Course setup, roles and permissions](docs/web/en/unterrichtsprofile.md)

![Two measurement sites on the site plan and their positions in the PALM grid](web/klimacheck_web/static/lernpfad-illustrationen/kursort.png)

*Site A is on sunlit paving and B is in the tree's shade. The panel on the right marks the same locations in the PALM grid. [Image provenance](docs/web/en/unterrichtsprofile.md#microclimate-observations).*

## Physics and PALM

PALM 25.10.1 solves atmospheric flow in large-eddy simulations (LES) and
computes the surface and radiation processes. The surface mode uses prescribed
air conditions and wind. KlimaCheck computes weather profiles, initial air
and soil states, material and vegetation mappings, and derived quantities
such as UTCI. During case build, KlimaCheck prepares corrected copies of two
PALM source files for LES and records their provenance and checksums.

[Science](SCIENCE.en.md) · [KlimaCheck calculations and evidence](docs/palm/eigene-physik.en.md) · [Weather data interface](docs/meteo-schnittstelle.en.md) · [Five PALM source corrections](docs/palm/palm-source-corrections.md)

## Reproducibility

A site package supplies the base model. The case recipe binds the scenario,
weather, settings and prepared inputs. The run report records provenance
and checksums. Analysis packages support work in QGIS, and prepared pairs of
runs support teaching. Rerunning a case requires its complete inputs and the
documented software and build environment.

[Reproduction guide and package contents](docs/ablage.en.md) · [Methods report and reproduction of version 0.1.0](docs/methodenbericht/Bericht.md)

## Installation

The hosted application needs a web browser. For local simulations, use an
x86-64 Linux workstation with multiple physical CPU cores. PALM uses MPI on
that machine. Runtime, memory and disk usage depend on domain size, grid
spacing, simulation mode and output.

| System | Compiler | Python | Status | Last complete installation check |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | under review | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | under review | – |

[Supported systems and installation guide](install/README.md#supported-systems-english)

## Documentation and releases

[Quick guide](docs/web/en/kurzanleitung.md) · [Admin help](docs/web/en/adminhilfe.md) · [Run management](docs/laufverwaltung.en.md) · [Project status (German)](STATE.md) · [Changelog (German)](CHANGELOG.md)

Version 0.2.0 was released on 14 December 2026. Development continues on
`main`. Releases are grouped under concept DOI 10.5281/zenodo.24750414.
[0.2.0 release notes (German)](docs/release-0.2.0.md).

## Licence

The [software](LICENSE) is licensed under AGPL-3.0-or-later and the
[documentation](LICENSE-DOKU) under CC BY 4.0. PALM, PALM-meteo and external
data retain their respective licences.
