# KlimaCheck

**[Anwendung öffnen / Open the application](https://palm.spatialmodeling.org/)** · [Deutsch](#deutsch) · [English](#english) · [Dokumentation / Documentation](#dokumentation--documentation)

## Deutsch

KlimaCheck ist eine Browseranwendung für Mikroklima in Schule, Lehre und
Planung. Lernende und Planende untersuchen, wie Bäume, Beläge oder Gebäude
Strahlung, Temperatur und thermische Belastung verändern. Standorte entstehen
aus Geodaten oder eigener Kartierung. Mit PALM berechnete Karten und
Zeitreihen lassen sich vergleichen und für QGIS ausgeben.

Im Lernpfad **Schulhof planen** bilden Lernende Hypothesen und vergleichen
vorbereitete Ist- und Plan-Ergebnisse im Tagesgang. Eigene Varianten und
Rechnungen sind eine zuschaltbare Vertiefung. Lehrkräfte bereiten Laufpaar und
Aufträge vor. Die Administration verwaltet Lernzugänge, Rollen und die
zweisprachige Lernpfadbibliothek.

PALM 25.10.1 rechnet die Strömung in der LES und die Oberflächen- und
Strahlungsprozesse. Im Oberflächenmodus bleiben Luft und Wind vorgegeben.
KlimaCheck berechnet Wetterprofile, Vorlauf- und Bodenanfangszustände,
bildet Materialien und Vegetation ab und leitet Auswertegrößen wie UTCI ab.
Für LES erstellt der Fallbauer korrigierte Kopien von drei PALM-Quelldateien.
Die Fallangaben protokollieren die Herkunft und Prüfsummen.

Das Standortpaket liefert das Basismodell. Ein Rechenfall friert Szenario,
Wetter, Einstellungen und abgeleitete Eingaben ein. Laufbericht und
Prüfsummen legen Herkunft und Stand offen. Für die Ergebnisanalyse gibt es
Analysepakete und für ausgewählte Unterrichtsschritte ein vorbereitetes
Lernpaar. Zum Nachrechnen gehören die vollständigen Falleingaben, passende
Softwarestände und die dokumentierte Rechenumgebung.

Projekte lassen sich mit Ist-Basismodell und allen Szenarien als eigenständige
Projektkopie zwischen KlimaCheck-Servern übertragen. Die Kopie enthält keine
Simulationsergebnisse und wird nicht mit vorhandenen Modelldomains abgeglichen.
[Projektkopie herunterladen und einladen](docs/web/de/anleitung.md#projektkopie-mit-basismodell-und-allen-szenarien).

Für die bereitgestellte Anwendung genügt ein Browser. Für eigene Läufe reicht
ein einzelner x86-64-Linux-Rechner mit mehreren physischen CPU-Kernen. PALM nutzt
MPI auf diesem Rechner. Die nötige Rechenzeit, der Arbeitsspeicher und der
Plattenbedarf hängen von Gebiet, Gitter, Rechenart und Ausgaben ab.

## English

KlimaCheck is a browser application for studying microclimates in schools,
higher education and planning. Compare how trees, paving and buildings change
radiation, temperature and thermal stress. Set up a site from geodata or your
own mapping, then explore PALM maps and time series or export them to QGIS.

In **Planning the schoolyard**, learners form hypotheses and compare prepared
baseline and plan results throughout the day. They can design and calculate
their own variants as an optional extension. The teacher prepares the run
pair and tasks. Administrators manage learner accounts, roles and the
bilingual learning path library.

PALM 25.10.1 solves atmospheric flow in large-eddy simulations (LES) and
computes surface and radiation processes. The surface mode uses prescribed
air conditions and wind. KlimaCheck computes weather profiles and initial
conditions for spin-up and soil, maps materials and vegetation, and derives
quantities such as UTCI. During case build, KlimaCheck prepares corrected
copies of three PALM source files for LES. The build record logs provenance
and checksums.

A site package supplies the base model. The saved case freezes the scenario,
weather, settings and prepared inputs. The run report and checksums identify
provenance and revisions. Analysis packages support work in QGIS, and prepared
run pairs support selected teaching steps. Rerunning a case requires complete
inputs, matching software versions and the documented computing environment.

Transfer a project between KlimaCheck servers as an independent copy with its
baseline model and all scenarios. The copy excludes simulation results and is not
matched against existing model domains.
[Download and import a project copy](docs/web/en/anleitung.md#project-copy-with-base-model-and-all-scenarios).

The hosted application needs a web browser. For local simulations, a single
x86-64 Linux workstation with multiple physical CPU cores is sufficient. PALM
uses MPI on that machine. Runtime, memory and disk usage depend on domain,
grid, simulation mode and output.

![Zwei Messorte im Lageplan und im PALM-Gitter / Two measurement sites on the site plan and in the PALM grid](web/klimacheck_web/static/lernpfad-illustrationen/kursort.png)

*Messpunkt A liegt auf dem sonnigen Belag, B im Baumschatten. Rechts sind dieselben Orte im PALM-Gitter markiert. [Bildherkunft](docs/web/de/unterrichtsprofile.md#mikroklima-auf-der-spur).*

*Site A is on sunlit paving and B is in the tree's shade. The panel on the right marks the same locations in the PALM grid. [Image provenance](docs/web/en/unterrichtsprofile.md#microclimate-observations).*

## Dokumentation / Documentation

| Deutsch | English |
| --- | --- |
| **Nutzerhandbuch, Band 1:** [PDF](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band1.de.pdf) · [Markdown](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band1.de.md) | **User manual, volume 1:** [PDF](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band1.en.pdf) · [Markdown](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band1.en.md) |
| **Administrations- und Methodenhandbuch, Band 2:** [PDF](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band2.de.pdf) · [Markdown](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band2.de.md) | **Administration and methods manual, volume 2:** [PDF](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band2.en.pdf) · [Markdown](docs/handbuch/staende/20270101T144618Z-3-e22e5278-05ce4f9c41/band2.en.md) |
| [Handbücher bauen und nachführen](docs/handbuch/README.md); Tabellensatz, Titelblätter und Seiten technisch geprüft; redaktionelle Abnahme offen ([Stand](STATE.md#pdf-tabellensatz-und-logo-titelblatt-geprüft-01012027)) | [Building and maintaining the manuals](docs/handbuch/README.en.md); table layout, title pages and page bounds technically checked; editorial acceptance pending ([status, German](STATE.md#pdf-tabellensatz-und-logo-titelblatt-geprüft-01012027)) |
| [Kurzanleitung](docs/web/de/kurzanleitung.md) · [Webanleitung](docs/web/de/anleitung.md) · [Adminhilfe](docs/web/de/adminhilfe.md) | [Quick guide](docs/web/en/kurzanleitung.md) · [User guide](docs/web/en/anleitung.md) · [Admin help](docs/web/en/adminhilfe.md) |
| [Lernpfad Schulhof planen](docs/web/de/handreichung-schulhof.md) · [Unterrichtsprofile, Rollen und Rechte](docs/web/de/unterrichtsprofile.md) | [Planning the schoolyard](docs/web/en/handreichung-schulhof.md) · [Teaching profiles, roles and permissions](docs/web/en/unterrichtsprofile.md) |
| [Physikalische Grundlagen](SCIENCE.md) · [Eigene KlimaCheck-Physik und Belege](docs/palm/eigene-physik.md) | [Physical basis](SCIENCE.en.md) · [KlimaCheck calculations and evidence](docs/palm/eigene-physik.en.md) |
| [PALM-Quelltextkorrekturen](docs/palm/palm-source-corrections.md) · [LES-Tagesgang](docs/palm/methode-les-tagesgang.md) · [RANS und Referenzfälle](docs/palm/experten-referenzfaelle.md) | [PALM source corrections](docs/palm/palm-source-corrections.en.md) · [Diurnal LES](docs/palm/methode-les-tagesgang.en.md) · [RANS and reference cases](docs/palm/experten-referenzfaelle.en.md) |
| [Meteodaten-Schnittstelle](docs/meteo-schnittstelle.md) | [Weather data interface](docs/meteo-schnittstelle.en.md) |
| [Ablage und Pakete](docs/ablage.md) · [Laufverwaltung](docs/laufverwaltung.md) | [Data storage and packages](docs/ablage.en.md) · [Run management](docs/laufverwaltung.en.md) |
| [Eingabearchiv](spec/modellexport.md) · [Methodenberichte und Lernpaar](docs/methodenbericht/README.md#lernpaar) | [Model input archive (German)](spec/modellexport.md) · [Archived methods report and reproduction: 0.1.0](docs/methodenbericht/Bericht.md) |
| [Installation und Systemprüfung](install/README.md) | [Supported systems and installation guide](install/README.md#supported-systems-english) |
| [Architektur](ARCHITECTURE.md) · [Arbeitsstand](STATE.md) · [Entscheidungen](DECISIONS.md) · [Changelog](CHANGELOG.md) | [Architecture](ARCHITECTURE.md) · [Project status](STATE.md) · [Decisions](DECISIONS.md) · [Changelog](CHANGELOG.md) (German) |

| System | Compiler | Python | Stand / Status | Letzte vollständige Systemprüfung / Last complete installation check |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung | – |

„in Prüfung“ / “under review”: Eine vollständige Systemprüfung ist noch
nicht belegt. A complete installation check has not yet been documented.

## Versionen und Lizenz / Releases and licence

0.2.0 erschien am 14.12.2026. Aktueller Stand ist **0.3 RC (`0.3.0-rc`)**
vom 01.01.2027 auf `main`.
Die Veröffentlichungen sind unter dem Konzept-DOI 10.5281/zenodo.24750414
zusammengefasst. [Release-Notiz 0.2.0](docs/release-0.2.0.md).

Version 0.2.0 was released on 14 December 2026. The current version is
**0.3 RC (`0.3.0-rc`)**, dated 1 January 2027, on `main`. Releases are
grouped under concept DOI 10.5281/zenodo.24750414.
[0.2.0 release notes (German)](docs/release-0.2.0.md).

Die [Software](LICENSE) steht unter AGPL-3.0-or-later, die
[Dokumentation](LICENSE-DOKU) unter CC BY 4.0. Für PALM, PALM-meteo und
externe Daten gelten die Lizenzen der jeweiligen Quellen.

The [software](LICENSE) is licensed under AGPL-3.0-or-later and the
[documentation](LICENSE-DOKU) under CC BY 4.0. PALM, PALM-meteo and external
data retain their respective licences.
