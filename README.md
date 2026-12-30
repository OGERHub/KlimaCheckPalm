# KlimaCheck

**[Anwendung öffnen](https://palm.spatialmodeling.org/)** · **[English](README.en.md)** · [English user guide](docs/web/en/anleitung.md) · [English methods report (0.1.0)](docs/methodenbericht/Bericht.md)

KlimaCheck ist eine Browseranwendung für Mikroklima in Schule, Lehre und
Planung. Lernende und Planende untersuchen, wie Bäume, Beläge oder Gebäude
Strahlung, Temperatur und thermische Belastung verändern. Standorte entstehen
aus Geodaten oder eigener Kartierung. Mit PALM berechnete Karten und
Zeitreihen lassen sich vergleichen und für QGIS ausgeben.

## Unterricht

Im Lernpfad **Schulhof planen** bilden Lernende Hypothesen und vergleichen
vorbereitete Ist- und Plan-Ergebnisse im Tagesgang. Eigene Varianten und
Rechnungen sind eine zuschaltbare Vertiefung. Lehrkräfte bereiten Laufpaar und
Aufträge vor. Die Administration verwaltet Lernzugänge, Rollen und die
zweisprachige Lernpfadbibliothek.

[Handreichung Schulhof planen](docs/web/de/handreichung-schulhof.md) · [Kursvorbereitung und Rollen](docs/web/de/unterrichtsprofile.md)

![Zwei Messorte im Lageplan und ihre Zuordnung zum PALM-Gitter](web/klimacheck_web/static/lernpfad-illustrationen/kursort.png)

*Messpunkt A liegt auf dem sonnigen Belag, B im Baumschatten. Rechts sind dieselben Orte im PALM-Gitter markiert. [Herkunft der schematischen Illustration](docs/web/de/unterrichtsprofile.md#mikroklima-auf-der-spur).*

## Physik und PALM

PALM 25.10.1 rechnet die Strömung in der LES und die Oberflächen- und
Strahlungsprozesse. Im Oberflächenmodus bleiben Luft und Wind vorgegeben.
KlimaCheck berechnet Wetterprofile, Vorlauf- und Bodenanfangszustände,
bildet Materialien und Vegetation ab und leitet Auswertegrößen wie UTCI ab.
Für LES erstellt der Fallbauer korrigierte Kopien von zwei PALM-Quelldateien.
Die Fallangaben protokollieren die Herkunft und Prüfsummen.

[Physikalische Grundlagen](SCIENCE.md) · [Eigene Verfahren und Belege](docs/palm/eigene-physik.md) · [Fünf PALM-Korrekturen und Patch](docs/palm/palm-source-corrections.md)

## Reproduzierbarkeit

Das Standortpaket liefert das Basismodell. Ein Rechenfall friert Szenario,
Wetter, Einstellungen und abgeleitete Eingaben ein. Laufbericht und
Prüfsummen legen Herkunft und Stand offen. Für die Ergebnisanalyse gibt es
Analysepakete und für ausgewählte Unterrichtsschritte ein vorbereitetes
Lernpaar. Zum Nachrechnen gehören die vollständigen Falleingaben, passende
Softwarestände und die dokumentierte Rechenumgebung.

[Ablage und Pakete](docs/ablage.md#überblick-eingabe-fall-ausgabe) · [Eingabearchiv](spec/modellexport.md) · [Lernpaar](docs/methodenbericht/README.md#lernpaar)

## Installation

Für die bereitgestellte Anwendung genügt ein Browser. Für eigene Läufe reicht
ein einzelner x86-64-Linux-Rechner mit mehreren physischen CPU-Kernen. PALM nutzt
MPI auf diesem Rechner. Die nötige Rechenzeit, der Arbeitsspeicher und der
Plattenbedarf hängen von Gebiet, Gitter, Rechenart und Ausgaben ab.

| System | Compiler | Python | Stand | Letzter vollständiger Durchlauf |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung | – |

[Installation und Systemprüfung](install/README.md)

## Dokumentation und Versionen

[Kurzanleitung](docs/web/de/kurzanleitung.md) · [Methodenbericht 0.1.0](docs/methodenbericht/README.md) · [Architektur](ARCHITECTURE.md) · [Arbeitsstand](STATE.md) · [Entscheidungen](DECISIONS.md) · [Changelog](CHANGELOG.md)

0.2.0 erschien am 14.12.2026. Main enthält die weitere Entwicklung.
Die Veröffentlichungen sind unter dem Konzept-DOI 10.5281/zenodo.24750414
zusammengefasst. [Release-Notiz 0.2.0](docs/release-0.2.0.md).

## Lizenz

Die [Software](LICENSE) steht unter AGPL-3.0-or-later, die
[Dokumentation](LICENSE-DOKU) unter CC BY 4.0. Für PALM, PALM-meteo und
externe Daten gelten die Lizenzen der jeweiligen Quellen.
