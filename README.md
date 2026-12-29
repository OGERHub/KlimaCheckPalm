# KlimaCheck

Version **0.2.0** (14.12.2026, [Release-Notiz](docs/release-0.2.0.md)); alle Versionen unter der Konzept-DOI
`10.5281/zenodo.24750414`, Version 0.1.0 unter `10.5281/zenodo.24750415` (`OGERHub/KlimaCheckPalm`). Dieses Repository bleibt die
führende Entwicklung mit ihrer bisherigen Git-Historie; `klimacheck-public` ist
die Veröffentlichungskopie. Aktueller Stand und offene Arbeiten: [STATE.md](STATE.md).
Beide Methodenberichte liegen unter [docs/methodenbericht/](docs/methodenbericht/README.md).


Bildungs- und Partizipationswerkzeug für klimaresilientes, adaptives Verständnis:
Schülerinnen und Schüler untersuchen am eigenen Schulhof, wie Bäume, Beläge und
Gebäude Strahlung, Oberflächen- und Lufttemperatur und die thermische Belastung
verändern – und begründen Maßnahmen mit dem Modell.

**Ziel:** an beliebigen Standorten einsetzbar, physikalisch belastbar und
schlicht, schnell auf einem normalen Mehrkernrechner, mit einfacher Web-Oberfläche.
Gerechnet wird mit PALM 25.10.1 (LES-Tagesgang über Offline-Nesting oder Oberflächenmodus,
[ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md)); KlimaCheck baut die Eingaben, steuert
die Läufe und bereitet die Ergebnisse auf. Einen eigenen Strömungs- oder Strahlungslöser gibt es nicht.

**Zentrale Dokumente:** [AGENTS.md](AGENTS.md) (Arbeitsregeln), [ARCHITECTURE.md](ARCHITECTURE.md) (Aufbau),
[SCIENCE.md](SCIENCE.md) (Physik und Näherungen), [STATE.md](STATE.md) (Stand), [DECISIONS.md](DECISIONS.md)
(Entscheidungen), [CHANGELOG.md](CHANGELOG.md).

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `core/` | Strang A: Adapter Standortpaket → PALM (Treiber, Gitter, Antrieb, Szenarien, UTCI) ([core/README.md](core/README.md)) |
| `site/` | Strang B: Basismodelle aus offenen Daten (Landesadapter, QGIS), Projektläufer ([site/README.md](site/README.md)) |
| `spec/` | Standortpaket – die einzige Schnittstelle zwischen Strang A und B |
| `web/` | Weboberfläche: Standort, Szenarien, Antrieb, Fälle und Batches, Ergebnisse ([web/README.md](web/README.md)) |
| `validation/` | Fallbau für PALM (`palm/les_tag`), Burntest, Messreihen, Prüfstand |
| `install/` | Einrichtung auf einem Rechner (PALM, PALM-meteo, venv, Prüfung) ([install/README.md](install/README.md)) |
| `scripts/` | Dokumentationspflege und venv |
| `legacy/` | KlimaCheck v0.8 und Planung eines eigenen Kerns (Diskussionsstand 14.11.2026), eingefroren; veröffentlicht ist davon nur `legacy/klimacheck-v0.8/app/geometry.json`, die Quelle des Legacy-Hofs |
| `docs/` | Arbeitsstand, Methode, Entscheidungen (ADR), Werkzeuge, Ablage, Literatur |

Die Daten (Projekte, Basismodelle, Antriebe, Batches) liegen nicht im Code-Repository, sondern im
Datenordner `KC_DATEN` mit eigenem git-Verlauf ([Ablage](docs/ablage.md)). Die PALM-Läufe liegen in
`KC_PALM_ARBEIT` (Vorgabe `~/dev/_palm_runs`). Welches Paket was enthält, von der Eingabe bis zur Ausgabe:
[Ablage, Überblick](docs/ablage.md#überblick-eingabe-fall-ausgabe).

Die beiden Stränge bleiben getrennt: `core/` importiert nichts aus `site/`, und
`site/` liefert nur ein Standortpaket nach `spec/`.

## Stand

Was steht, läuft und offen ist, führt allein der [Arbeitsstand](STATE.md); was im
Repository implementiert ist, der [Softwarestand](STATE.md#software); die Änderungen je Version
das [CHANGELOG](CHANGELOG.md). Entscheidungen: [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md)
(Neustart, v0.8 eingefroren), [ADR 0002](docs/adr/0002-palm-vorrang.md) (PALM-Vorrang),
[ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md) (LES-Tagesgang). Methode:
[methode-les-tagesgang.md](docs/palm/methode-les-tagesgang.md).

Für den Unterricht gibt es Lernpfade und Unterrichtsprofile ([Unterrichtsprofile](docs/web/de/unterrichtsprofile.md)).
Die eingefrorene Vorgängerversion v0.8 bleibt mit den Grenzen der Lehrerhandreichung v0.8 startbar; sie liegt
nur im privaten Repository (`legacy/klimacheck-v0.8`, `bash start.sh`) und ist nicht veröffentlicht.

## Werkzeuge

Alle Skripte mit Zweck, Standardaufruf und Doku: [docs/werkzeuge.md](docs/werkzeuge.md).

## Installation

Einrichtung auf einem anderen Rechner (PALM, PALM-meteo, venv, Prüfung):
[install/README.md](install/README.md), kurz `bash install/installieren.sh --ja`.

Unterstützte Systeme, gleichwertig nebeneinander ([Einzelheiten](install/README.md#unterstützte-systeme)):

| System | Compiler | Python | Stand | Letzter vollständiger Durchlauf |
| --- | --- | --- | --- | --- |
| Debian 13 | GCC 14 | Python 3.13 | in Prüfung | – |
| Ubuntu 24.04 LTS | GCC 13 | Python 3.12 | in Prüfung | – |

## Dokumentation pflegen

Literaturangaben werden in `docs/literatur/literatur.bib` gepflegt; sie ist die Gesamtreferenz (Festlegung
14.11.2026). Weitere BibTeX-Dateien bereitet `scripts/bib_zusammenfuehren.py` vor (Doppelte über DOI oder Titel); neue
Einträge gehen in eine Arbeitsdatei außerhalb von `literatur.bib` und werden erst nach Prüfung am Original
einzeln übernommen. Danach:

```bash
python3 scripts/literatur.py --write
python3 scripts/pruefe_dokumentation.py
```

Die Prüfung kontrolliert Kennungen, lokale Verweise und Literaturziele; liegt eine DOCX mit
Kennungen in `docs/`, vergleicht sie diese mit. Legacy wird bei konkreten Übernahmen gezielt
als Referenz herangezogen; es gibt keine erneute Legacy-Abnahme als Vorbedingung.

Die Planung eines eigenen Kerns (Modellziel, ROADMAP, Umsetzungsfolge P0–P5, Ausbauliste) ruht, ist
aber nicht aufgegeben; ihr Diskussionsstand steht im privaten Repository unter `legacy/planung-eigener-kern/`
(nicht veröffentlicht).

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
