# Palm_Liebig: Zusammenführung und Prüfstand vom 11.12.2026

Die [Entscheidung vom 11.12.2026](../../DECISIONS.md#architektur-ablage-betrieb)
führt die bestehenden Planungen R_1 und R_2 als Maßnahmenszenarien im
Projekt `palm_liebig_ist` zusammen. Technische Projektkennung und
IST-Basispaket bleiben erhalten. Die früheren eigenständigen Projekte
`palm_liebig_r_1` und `palm_liebig_r_2` bleiben als Vergleichsbestand erhalten.
Diese Festlegung ergänzt den älteren
[Umsetzungsbericht vom 09.12.2026](palm-liebig-umsetzung.md).

## Tatsächlich geprüfter Stand

Lesende Nachprüfung am 11.12.2026 mit Codecommit
`463ee8f7a20a879bf8b4ac14c34b3a99731beb7d`:
Die Datenübernahme ist vollständig erfolgt. Die beiden neuen Szenariodateien,
`projekt.json` und `MANIFEST.sha256` stimmen mit den Prüfsummen der
vorbereiteten Lieferung überein. Alle drei Projektmanifeste bestehen.
Auch Code, Baumgenerator und Quelldateien passen zu den in der Lieferung
hinterlegten Prüfsummen; für Projektliste und Manifest gilt ihr übernommener
Lieferstand.

Die Lieferung wurde laut `zusammenfuehrung.json` am 11.12.2026 um
01:10:30 UTC auf Basis von `188f75b1a20a258a9e98c40358b75d0834c4af4d`
mit damals uncommittierten Zusammenführungsänderungen erzeugt. Diese
Programmdateien sind durch ihre Prüfsummen identifiziert und inzwischen
in `463ee8f` enthalten.

| Szenario | Belagsmaßnahmen | Neue Einzelbäume | Pflanzen insgesamt | Modellvergleich |
| --- | ---: | ---: | ---: | --- |
| R_1 (`r_1`) | 150 | 18 | 105 | exakt gleich |
| R_2 (`r_2`) | 150 | 18 | 105 | exakt gleich |

Beide gelieferten Maßnahmenlisten wurden bei der Nachprüfung erneut auf
das IST-Paket angewendet und mit dem jeweiligen eigenständigen Paket
verglichen. Der Vergleich prüft alle Felder des gelesenen `Standort` außer
dem Anzeigenamen; Rasterfelder werden exakt verglichen. Er bestätigt
Modellparität, keine empirische Validierung und keine PALM-Simulation.

Die vorhandenen Bearbeitungsszenarien `gehweg`, `ist_v1` und `ist_v2`
sowie ihre 14 Historienstände sind anhand der ursprünglichen
Quellprüfsummen unverändert. Auch die ursprünglichen Basispakete und
Quelldateien der Einzelprojekte sind unverändert. Die Projektliste enthält
zusätzlich `r_1` und `r_2`. Die Nachprüfung hat keine Daten geschrieben.

## Werkzeug und Ablauf

Das Werkzeug [palm_liebig_zusammenfuehren.py](../../scripts/palm_liebig_zusammenfuehren.py)
trennt lesende Vorbereitung und schreibende Übernahme:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/palm_liebig_zusammenfuehren.py \
  --daten "$KC_DATEN" --vorbereiten "$lieferung"

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B scripts/palm_liebig_zusammenfuehren.py \
  --daten "$KC_DATEN" --uebernehmen "$lieferung"
```

`KC_DATEN` bezeichnet die freigegebene Datenwurzel. `lieferung` bezeichnet
bei der Vorbereitung einen noch nicht vorhandenen Zielordner außerhalb
des Code-Repositorys und der Datenwurzel, bei der Übernahme die vorhandene
Lieferung. Der Übernahmeaufruf benötigt normale Schreibrechte auf das
Datenprojekt. Er ist für den oben geprüften Bestand bereits erledigt.

Vor der Übernahme prüft das Werkzeug Quellen, Lieferung, Programmstand,
Baumgenerator und Modellparität erneut. Es sichert die ursprüngliche
Projektliste und das Manifest unter `.sicherung-zusammenfuehrung/`,
ergänzt die beiden Szenarien und ersetzt Projektliste und Manifest.
Namenskonflikte und veränderte Quellen werden abgewiesen. Bereits
abgeschlossene Übernahmen werden erkannt; ein Abbruch nach der ersten
Szenariendatei ist fortsetzbar.

## Komponentenprüfung

Am 11.12.2026 auf Commit `463ee8f` tatsächlich ausgeführt und bestanden:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:scripts .venv/bin/python -B -m unittest \
  core/tests/test_palm_liebig_zusammenfuehren.py \
  core/tests/test_szenario.py core/tests/test_szenario_paket.py \
  web/tests/test_werkzeuge.py

PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=core:web:scripts .venv/bin/python -B \
  -m unittest discover -s install/tests
```

Der erste Aufruf umfasst 39 Tests, der zweite 47 Installationstests.
Die Zusammenführungstests verwenden künstliche Pakete und prüfen Erhalt
vorhandener Dateien, Prüfsummenfehler, Namenskonflikte, Fortsetzung nach
Abbruch, Wiederholung und die Trennung von Lieferung und Datenwurzel.
Das sind Komponentenprüfungen; eine vollständige Installations- oder
Betriebsabnahme ist damit nicht nachgewiesen.
