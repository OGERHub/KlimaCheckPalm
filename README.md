# KlimaCheck

Bildungs- und Partizipationswerkzeug für klimaresilientes, adaptives Verständnis:
Schülerinnen und Schüler untersuchen am eigenen Schulhof, wie Bäume, Beläge und
Gebäude Strahlung, Oberflächen- und Lufttemperatur und die thermische Belastung
verändern – und begründen Maßnahmen mit dem Modell.

**Ziel ab 1.0:** an beliebigen Standorten einsetzbar, physikalisch belastbar und
schlicht, schnell auf einem normalen Mehrkernrechner, mit einfacher Web-Oberfläche.
Kein eigener LES-/RANS-Löser; diagnostischer Wind über URock ist optional.

## Aufbau

| Ordner | Inhalt |
| --- | --- |
| `core/` | Strang A: neuer physikalischer Kern (im Aufbau) |
| `site/` | Strang B: Standortaufbau aus offenen Geodaten und QGIS-Nachdigitalisierung |
| `spec/` | Standortpaket – die einzige Schnittstelle zwischen Strang A und B |
| `web/` | Web-Oberfläche (im Aufbau) |
| `validation/` | Prüfstand: analytische Tests und offene Messdatensätze |
| `legacy/` | KlimaCheck v0.8, eingefroren am 2026-11-10, mit Dokumentation und Prüfberichten |
| `docs/` | Entscheidungen (ADR) und Ausbauliste Physik |

Die beiden Stränge bleiben getrennt: `core/` importiert nichts aus `site/`, und
`site/` liefert nur ein Standortpaket nach `spec/`.

## Stand

Neustart am 2026-11-10, siehe [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md)
und [ROADMAP](ROADMAP.md). Einen lauffähigen neuen Kern gibt es noch nicht.

Das [Modell- und Implementierungsziel](docs/modell-und-implementierungsziel.md)
verknüpft die QGIS-Referenzkette **SOLWEIG + URock + SpatialTC** mit den
offenen Physikbausteinen aus PALM, TEB und microclimc. Die
[Bausteinzuordnung](docs/literatur/zuordnung-bausteine.md) nennt für sämtliche
Kennungen Verfahren, Quellen, Codefundstellen und Prüfungen.

Für den Unterricht steht bis dahin `legacy/klimacheck-v0.8` zur Verfügung
(`bash start.sh`) – mit den Grenzen, die in der Lehrerhandreichung v0.8 und in der
Ausbauliste (Befunde Q1, Q2) beschrieben sind.

## Dokumentation pflegen

Literaturangaben werden in `docs/literatur/literatur.bib` gepflegt. Danach:

```bash
python3 scripts/literatur.py --write
python3 scripts/pruefe_dokumentation.py
```

Die Prüfung vergleicht die Kennungen mit der DOCX und kontrolliert lokale
Verweise und Literaturziele. Legacy wird bei konkreten Übernahmen gezielt
als Referenz herangezogen; es gibt keine erneute Legacy-Abnahme als Vorbedingung.

Die [Umsetzungsfolge](docs/umsetzungsfolge.md) enthält sechs fachlich abhängige,
parallel bearbeitbare Stufen: Minimalstandort/Antrieb, Geometrie/Strahlung mit
frühen Benchmarks, Oberflächenbausteine, dynamische Kopplung, Ist/Plan und
geeignete empirische Validierung. Ein technischer Durchlauf entsteht früh;
URock und die Installation vollständiger Fremdmodelle sind keine Voraussetzung.
