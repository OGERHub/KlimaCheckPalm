# Einzelbericht 1.1 – Schema Version 1

Der erste Umsetzungsschritt erzeugt Kennzahlen der Oberflächentemperatur für einen
vorhandenen 1.0-Job. Er speichert einen validierten JSON-Bericht und rendert
Deutsch und Englisch aus derselben gespeicherten Datei. Die Roadmap führt die
weiteren Kennzahlen, Laufmappe, Vergleiche und Webintegration. [Roadmap für Schicht 3](../docs/i18n/roadmap-schicht-3.md)

## Datenvertrag

- Das [JSON-Schema](run-report.schema.json) beschreibt die Struktur. Der Laufzeitvalidator
  prüft zusätzlich die Zuordnung fehlender Werte zu ihren Grundcodes. Die Pflichtfelder
  bleiben auch bei fehlenden Angaben vorhanden.
- `schema_version` bezeichnet das Ausgabeformat. `report_version` bezeichnet die
  Berichtsfassung für den Fall. Ein vorhandenes Quellrezept hat seine eigene Version.
  `run.case` ist ein lesend abgebildeter Auszug aus dem Bauprotokoll. `run.case_recipe`
  führt die Version und den Beleg des vorhandenen 1.0-Rezepts, das Antriebsverfahren,
  das Zeitfenster und das Ausgabeprofil. Fehlt das Rezept, steht dort `null` und
  `case_recipe_reason` nennt den Grund. Ein vorhandenes Rezept wird strukturell
  geprüft. Ein im Bauprotokoll angegebener Rezepthash muss dazu passen.
  [Fallrezept](fallrezept.md) · [Fall- und Rezeptzuordnungen](../docs/i18n/README.md)
- `metrics.quantities.tsurf` identifiziert die verwendete NetCDF-Datei, die
  Variable, die Ausgabeart, die räumliche Auswahl und ihre Kernmaske. Jede
  Stichprobe enthält ihren nullbasierten Ausgabeindex, die Zeit und die
  Kennzahlen der gültigen Kernzellen. Kelvin wird in Grad Celsius umgerechnet.
  Maskierte, nicht endliche und als Füllwert ausgeschlossene Zellen gehen
  aus der Stichprobe heraus. Bei einer leeren Stichprobe steht `statistics`
  auf `null` und `statistics_reason` begründet dies.
- `time_s` gibt die gespeicherte Modellzeit in Sekunden an. Die absolute
  Zeitachse ist durch `axis_origin_utc` und `timestamp_utc` belegt. Die Zeitreferenz
  des Bauprotokolls steht separat unter `run.case.origin_utc`. Die Ortszeit
  folgt, soweit belegt, aus dem UTC-Versatz des Quellrezepts oder der Ortszeit
  der Modellzeit null im Bauprotokoll. Der Bericht erhält einen nachgewiesenen
  numerischen Wert von `0.0`. Ein fehlender Zeitwert steht als `null` im
  Feld und erhält einen feldbezogenen Grund unter `missing`.
- Verwendete Originaldateien werden mit ihrem Pfad relativ zum Jobordner und
  SHA-256 belegt. Die Erzeugung prüft diese Hashes vor dem Lesen und unmittelbar
  vor Ausgabe des Berichts erneut. Der Oberflächenmodus erhält den
  Aussagegrenzencode `surface_mode_relative_only`.

## Aufruf und Artefakte

Aus der Repository-Wurzel:

```bash
PYTHONPATH=web python3 -m klimacheck_web.run_report <fall> --output-dir <ziel>
```

`--jobs` wählt die Jobwurzel, `--report-version` eine Berichtsfassung.
Das Ziel liegt außerhalb des Quelljobs. Der Aufruf erzeugt dort einen Ordner
mit dem Stamm `<case_id>_report_v1_r1` sowie gleichnamige Dateien mit
`.json`, `.de.html`, `.en.html` und `.sha256`. Die drei Inhalte werden in der
Manifestdatei mit SHA-256 nachgewiesen. Beide HTML-Fassungen werden nach
erneuter Validierung des gespeicherten JSON aus diesem erzeugt. Für alle in
dieser Ausgabe verwendeten Schlüssel müssen DE und EN mit passenden
Platzhaltern vollständig vorliegen.

Die Prüfung `python3 -m unittest web.tests.test_run_report` deckt Schema,
Berichtserzeugung, Zeitbezug, Originalprüfsummen und fehlende
Sprachschlüssel ab. [Berichtstests](../web/tests/test_run_report.py)
