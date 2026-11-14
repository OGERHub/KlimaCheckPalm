# KlimaCheck

Bildungs- und Partizipationswerkzeug für klimaresilientes, adaptives Verständnis:
Schülerinnen und Schüler untersuchen am eigenen Schulhof, wie Bäume, Beläge und
Gebäude Strahlung, Oberflächen- und Lufttemperatur und die thermische Belastung
verändern – und begründen Maßnahmen mit dem Modell.

**Ziel ab 1.0:** an beliebigen Standorten einsetzbar, physikalisch belastbar und
schlicht, schnell auf einem normalen Mehrkernrechner, mit einfacher Web-Oberfläche.
Kein eigener LES-/RANS-Löser; diagnostischer Wind über URock ist optional.
PALM-basierte Physik hat Vorrang. Ob PALM-Module ohne vollständige
atmosphärische Simulation betrieben werden können, wird zuerst am Quellcode geprüft.

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `core/` | Strang A: neuer physikalischer Kern (im Aufbau) |
| `site/` | Strang B: Standortaufbau aus offenen Geodaten und QGIS-Nachdigitalisierung |
| `spec/` | Standortpaket – die einzige Schnittstelle zwischen Strang A und B |
| `web/` | Weboberfläche 0.1: Standort, Szenarien, PALM-Fälle bauen/starten, Ergebnisse im Kern ([web/README.md](web/README.md)) |
| `validation/` | Prüfstand: analytische Tests und offene Messdatensätze |
| `legacy/` | KlimaCheck v0.8, eingefroren am 2026-11-10, mit Dokumentation und Prüfberichten |
| `docs/` | Entscheidungen (ADR) und Ausbauliste Physik |

Die beiden Stränge bleiben getrennt: `core/` importiert nichts aus `site/`, und
`site/` liefert nur ein Standortpaket nach `spec/`.

## Stand

Neustart am 2026-11-10, siehe [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md),
[ADR 0002](docs/adr/0002-palm-vorrang.md)
und [ROADMAP](ROADMAP.md).
Am 2026-11-11 kam [ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md) hinzu: ein LES-Tagesgang mit PALM über Offline-Nesting. Die Methode steht in [docs/palm/methode-les-tagesgang.md](docs/palm/methode-les-tagesgang.md), was implementiert ist, in [docs/softwarestand.md](docs/softwarestand.md).

Stand 11.11.2026: PALM 25.10.1 läuft als LES-Tagesgang aus Standortpaketen (Puffer-Faktor 5), dazu
der Oberflächenmodus. Die Web-Oberfläche (Version 0.6.1) bearbeitet Szenarien, rechnet einzeln oder als
Batch und zeigt UTCI, T_mrt und Oberflächentemperatur mit Messpunkten und Differenzkarten. Standortadapter
gibt es für NRW (Heliosschule) und Hessen (Steinmühle, Hof-Umriss noch provisorisch). Nicht gegen
Messungen geprüft; Burntest (Robustheit, Rauschen, Sensitivität) vorbereitet, noch nicht gerechnet.
Installation auf anderen Rechnern: [install/README.md](install/README.md).

Das [Modell- und Implementierungsziel](docs/modell-und-implementierungsziel.md)
legt PALM (USM/BSM, RTM, LSM, PCM, BIO) als vorrangige physikalische Grundlage
fest. Die QGIS-Kette **SOLWEIG + URock + SpatialTC** bleibt Referenz;
begründete Bausteine aus TEB, PALM-SLUrb und microclimc bleiben Kandidaten. Die
[Bausteinzuordnung](docs/literatur/zuordnung-bausteine.md) nennt für sämtliche
Kennungen Verfahren, Quellen, Codefundstellen und Prüfungen.

Für den Unterricht steht bis dahin `legacy/klimacheck-v0.8` zur Verfügung
(`bash start.sh`) – mit den Grenzen, die in der Lehrerhandreichung v0.8 und in der
Ausbauliste (Befunde Q1, Q2) beschrieben sind.

## Werkzeuge

Alle Skripte mit Zweck, Standardaufruf und Doku: [docs/werkzeuge.md](docs/werkzeuge.md).

## Installation

Einrichtung auf einem anderen Rechner (PALM, PALM-meteo, venv, Prüfung):
[install/README.md](install/README.md), kurz `bash install/installieren.sh --ja`.

## Dokumentation pflegen

Literaturangaben werden in `docs/literatur/literatur.bib` gepflegt. Danach:

```bash
python3 scripts/literatur.py --write
python3 scripts/pruefe_dokumentation.py
```

Die Prüfung vergleicht die Kennungen mit der DOCX und kontrolliert lokale
Verweise und Literaturziele. Legacy wird bei konkreten Übernahmen gezielt
als Referenz herangezogen; es gibt keine erneute Legacy-Abnahme als Vorbedingung.

Die [Umsetzungsfolge](docs/umsetzungsfolge.md) beginnt mit der
PALM-Bestandsaufnahme und Entkopplungsprüfung (P0). Datenvertrag und
Minimalstandort (P1) sowie Benchmarks (P2) laufen parallel; danach folgen der
PALM-basierte Physikpfad (P3), Ist/Plan mit Gruppenbetrieb (P4) und
Validierung (P5). Die sechs fachlichen Stufen der [ROADMAP](ROADMAP.md) bleiben
als Inhalts- und Prüfgliederung erhalten. URock ist keine Voraussetzung; eine
PALM-Installation ist Teil von P0.

## Lizenz

Entscheidung des Projektleiters, 14.11.2026:

- **Code** (`core/`, `site/`, `web/`, `validation/`, `install/`, `scripts/`, `legacy/`): GNU Affero
  General Public License, Version 3 oder später (AGPL-3.0-or-later), Text in [LICENSE](LICENSE).
  Wer KlimaCheck verändert und als Webdienst betreibt, muss den geänderten Quelltext den Nutzern
  anbieten.
- **Dokumentation** (`docs/`, `spec/`, README-Dateien): Creative Commons Namensnennung 4.0
  International (CC BY 4.0), Text in [LICENSE-DOKU](LICENSE-DOKU).
- **Fremde Inhalte** behalten ihre Lizenz: PALM und PALM-meteo (GPLv3, nicht im Repository, nur als
  eigenständige Programme aufgerufen), DWD-Daten (CC BY 4.0), Geobasisdaten der Länder (laut
  Länderrezept), Stationsdaten der Technikerschule Steinmühle (siehe deren `HERKUNFT.md`), zitierte
  Literatur.

Lizenztexte unverändert aus github/choosealicense.com (Commit 687dabb, ohne Kopfdaten).
