# Einzelbericht 1.1 – Schemaversionen 1 bis 6

Der Bericht erzeugt Kennzahlen für vorhandene KlimaCheck-Jobs. Er speichert einen
validierten JSON-Bericht und rendert Deutsch und Englisch aus derselben Datei.
Schemaversion 1 enthält die Oberflächentemperatur. Schemaversion 2 ergänzt die
mittlere Strahlungstemperatur und die Lufttemperatur in 2 m Höhe. Schemaversion 3
ergänzt Θ, Wind und UTCI. Schemaversion 4 ergänzt die zweisprachige Laufmappe.
Schemaversion 5 ergänzt die angewandte Wind- und Pufferregel (`run.case.wind_rule`).
Schemaversion 6 ergänzt die begrenzte Strahlung (`run.case.radiation_limit`), die Angaben zu
gefülltem oder angenommenem Druck in der Laufmappe und zwei Gründe der Windregel.
Alle Fassungen lassen sich einlesen. [Roadmap für Schicht 3](../docs/i18n/roadmap-schicht-3.md)

## Datenvertrag

- Das [JSON-Schema](run-report.schema.json) beschreibt die Struktur. Der Laufzeitvalidator
  prüft zusätzlich die Zuordnung fehlender Werte zu ihren Grundcodes. Die Pflichtfelder
  bleiben auch bei fehlenden Angaben vorhanden.
- `schema_version` bezeichnet das Ausgabeformat. `report_version` bezeichnet die
  Berichtsfassung für den Fall. Ein vorhandenes Quellrezept hat seine eigene Version.
  `run.case` ist ein lesend abgebildeter Auszug aus dem Bauprotokoll. `run.case_recipe`
  führt die Version und den Beleg des vorhandenen Rezepts, das Antriebsverfahren,
  das Zeitfenster, das Ausgabeprofil und gegebenenfalls die eingestellten
  PALM-Forschungsparameter. Fehlt das Rezept, steht dort `null` und
  `case_recipe_reason` nennt den Grund. Ein vorhandenes Rezept wird strukturell
  geprüft. Ein im Bauprotokoll angegebener Rezepthash muss dazu passen.
  [Fallrezept](fallrezept.md) · [Fall- und Rezeptzuordnungen](../docs/i18n/README.md)
- Jede Größe unter `metrics.quantities` identifiziert die verwendete NetCDF-Datei,
  die Variable, die Ausgabeart, den Höhenbezug und die Kernmaske. Jede Stichprobe
  enthält ihren nullbasierten Ausgabeindex, die Zeit und die Kennzahlen der
  gültigen Kernzellen. Kelvin wird in Grad Celsius umgerechnet. Maskierte,
  nicht endliche und als Füllwert ausgeschlossene Zellen verlassen die Stichprobe.
  Bei einer leeren Stichprobe steht `statistics` auf `null` und `statistics_reason`
  begründet dies. `metrics.unavailable` begründet fehlende zusätzliche Größen.
- `tsurf` stammt aus `tsurf*_xy`. `bio_mrt` verwendet `bio_mrt*_xy`, wenn die
  PALM-Biometeorologie-Ausgabe vorhanden ist. Für den Oberflächenvorlauf liefert
  `rtm_mrt` aus der 3D-Ausgabe die Strahlungstemperatur. Pro Rastersäule wird wie
  im Ergebnisleser das Maximum der gültigen Strahlungsgitterzellen verwendet.
  `ta2m` bezeichnet die Lufttemperatur in 2 m Höhe aus `ta_2m*_xy` für LES
  und RANS, soweit sie gespeichert ist. Bei vorhandener `av`-Datei
  verwendet der Bericht diese, andernfalls die `xy`-Datei.
  Im Oberflächenmodus erhält `ta2m` den Grundcode `surface_mode_initial_profile`.
  [Ergebnisleser](../web/klimacheck_web/ergebnisse.py) · [LES und Oberflächenmodus](../docs/palm/methode-les-tagesgang.md)
- `theta`, `wind` und `utci` werden über denselben Leser wie die Ergebniskarte
  (`ergebnisse.feld`) berechnet. `method` nennt den gewählten Weg:
  geländefolgende Maskenausgabe, feste xy-Ebene, 2-m- und 10-m-Diagnosen oder
  die Vorgaben des Oberflächenmodus. `inputs` belegt jede verwendete Variable mit
  Datei, SHA-256 und gegebenenfalls Ebenenindex. Im Oberflächenmodus stammt der
  Wind aus `antrieb.wind_10m` des Bauprotokolls. Fehlt der Eintrag, steht dort
  `default_wind_10m` für den Ersatzwert des Ergebnislesers. `utci` trägt
  `algorithm: klimacheck_komfort_utci`. Zeit und Mittelungsfenster stammen aus der
  Zeitachse der Datei unter `output`. Die Maske gilt nach `ergebnisse.maske_zeitindex`
  (höchstens 60 s Abstand). Bei passender Maske für alle Ausgabezeiten
  führen `method` und `inputs` den Maskenweg. Bei einer teilweise passenden
  Maske führt `mask_times` (`used`, `total`) die Anzahl der betroffenen
  Zeiten. Die Stichproben verwenden den Feldleser und damit zu diesen Zeiten
  die Maske. Die gemeinsame Liste `inputs` beschreibt in diesem Fall den
  Ausweichweg und führt die teilweise gelesene Maskendatei nicht als
  Eingabe der Kennzahl auf.
- `time_s` gibt die gespeicherte Modellzeit in Sekunden an. Die absolute
  Zeitachse ist durch `axis_origin_utc` und `timestamp_utc` belegt. Die Zeitreferenz
  des Bauprotokolls steht separat unter `run.case.origin_utc`. Die Ortszeit
  folgt, soweit belegt, aus dem UTC-Versatz des Quellrezepts oder der Ortszeit
  der Modellzeit null im Bauprotokoll. Für zusätzliche Ausgabeachsen wird dieser
  Ortszeitanker über die UTC-Zeitstempel der jeweiligen Achsen übertragen.
  Der Bericht erhält einen nachgewiesenen
  numerischen Wert von `0.0`. Ein fehlender Zeitwert steht als `null` im
  Feld und erhält einen feldbezogenen Grund unter `missing`.
- Bei gemittelten Ausgaben enthält `averaging` Start und Ende in Modellsekunden
  und den Dateibeleg. Vorrang haben explizite Zeitgrenzen aus dem NetCDF.
  Andernfalls belegt `time_avg` der NetCDF-Ausgabe oder `averaging_interval` der
  gespeicherten PALM-Namelist die nominelle Fensterdauer vor dem Ausgabezeitpunkt.
  Bei fehlenden oder ungültigen Angaben begründet `averaging_reason` das fehlende
  Fenster. PALM 25.10.1 (`d0c15822`), `netcdf_interface_mod.f90`, Abschnitt `xy`,
  schreibt `time_avg` direkt aus der konfigurierten `averaging_interval`.
  [Zeitangaben in der Anleitung](../docs/web/de/anleitung.md)
- Originaldateien der Kennzahlen werden mit ihrem Pfad relativ zum Jobordner und
  SHA-256 belegt. Die Laufmappe nennt zusätzlich den Bezug für relative Pfade
  außerhalb des Jobordners. Die Erzeugung ermittelt diese Hashes vor dem Lesen
  und prüft sie unmittelbar vor Ausgabe des Berichts erneut. Der Oberflächenmodus
  erhält den Aussagegrenzencode `surface_mode_relative_only`.

## Wind- und Pufferregel

`run.case.wind_rule` ist ab Schemaversion 5 Pflicht und fehlt in älteren Fassungen
(DECISIONS W2/W3, creu 23.12.2026). Die Werte stammen aus `windregel` im Bauprotokoll
(`fall.json`); Fälle ohne Angabe, auch ohne Rezept, gelten als feste Richtung mit
stufigem Puffer.

- `direction`: `hourly` (Richtung je Stunde, Rezeptfeld `richtung_regel` „var“) oder
  `fixed` („fix“).
- `direction_reason`: nur bei `fixed`, sonst `null`: `ideal_day`,
  `series_without_direction`, `direction_given` (`--richtung`), `simulation_mode`
  (Oberfläche, RANS), `recipe_without_rule` (LES-Rezept ohne die Felder, vor dem 23.12.2026);
  ab Schemaversion 6 auch `direction_in_case` (feste Richtung im Fall, `richtung_fest` bzw.
  `--richtung-fall`) und `calm_without_direction` (LES bei Windstille ohne Richtung; Grundsatz W2,
  creu 24.12.2026).
- `buffer`: `continuous` (Puffer stetig je Seite aus dem Wind, `puffer_regel` „stetig“)
  oder `stepped` (Puffer stufig nach einer Richtung, „stufig“).
- `buffer_note`: `calm`, wenn ein stetiger Puffer mangels Wind auf den stufigen
  zurückfiel; `calm_without_direction` (ab Schemaversion 6), wenn ohne Richtung jede Seite die
  größte Stufenbreite erhält; sonst `null`.

## Begrenzte Strahlung

`run.case.radiation_limit` gibt es ab Schemaversion 6 (Block C, creu 24.12.2026). Es steht nur
bei LES-Fällen, deren Reihenkopie in den an PALM übergebenen Stunden einen begrenzten Rechenwert
hat (`fall.json` `antrieb_reihe.strahlung_begrenzt`; global ≥ 0, diffus zwischen 0 und global, die
Messwerte bleiben in der Reihe); sonst und in älteren Fassungen `null`.

- `hours`, `negative`, `limited`, `diffuse_over_global`: Stunden der übergebenen Strahlung,
  negative Messwerte, Stunden mit begrenztem Rechenwert, Stunden diffus über global.
- `max_difference_w_m2`: größte Differenz diffus − global.
- `classification`: `bsrn_hourly` (Einstufung mit dem Zenitwinkel nach BSRN, auf Stundenwerte
  angewendet) oder `no_location`; `location`: `station` oder `case` (Lage des Falls).
- `minimal`, `large`, `large_max_difference_w_m2`, `large_times_utc` (höchstens 10),
  `large_more`: Einstufung der Stunden diffus über global.

## Druck in der Laufmappe

Ab Schemaversion 6 nennt `run_sheet.weather.fields` neben `surface_pressure_hpa` und
`pressure_source` die Stunden, aus denen der Bodendruck des Falls gemittelt ist, sobald
darunter gefüllte oder angenommene Werte sind (`fall.json` `druck`, Punkt 2, creu 24.12.2026):
`pressure_hours`, `pressure_filled_hours` (zwischen Messwerten linear gefüllt oder am Rand der
nächste Messwert) und `pressure_assumed_hours` (1000 hPa, weil die Reihe keinen Druck hat).
`pressure_source` ist dann `series_mean_filled` oder, wenn alle Stunden angenommen sind,
`series_assumed`; sonst wie bisher `series_mean` oder `ideal_1000_hpa`.

## Laufmappe

`run_sheet` ist ab Schemaversion 4 Pflicht. Das Feld ergänzt den Bericht um die
Eingaben, die Materialgrundlagen und eine Übersicht der Ausgaben.

- `package` nennt den Standortpaketstand und die Belegart. Vorrang hat die beim
  Fallbau abgelegte Paketkopie. Für historische Fälle kann die Prüfsumme aus
  dem Fallrezept den Stand der `materialien.json` bestätigen. Sie gilt für diese
  Datei. Eine Zuordnung nach Bauzeit ist eine Rekonstruktion. Kann kein Stand
  zugeordnet werden, nennt der Bericht den Grund.
- `weather` enthält den Antriebstyp und die vorhandenen Wetterparameter. Bei
  Messreihen stehen dort auch Station, Zeitraum und die zugeordnete Herkunft,
  soweit verfügbar. Die Zuordnung erfolgt über das gespeicherte Webprofil oder
  einen eindeutigen Namen der Messreihe. Die Kopie der Messreihe im Job belegt
  die verwendeten Werte. Übernommene Herkunftstexte und Paketnotizen erscheinen
  in der Originalsprache. `wind_direction_deg` ist seit 28.12.2026 die geografische
  Windrichtung (`richtung_geografisch`), `wind_direction_model_deg` zusätzlich die
  Richtung im Modellrahmen. In Berichten vor dem 28.12.2026 bedeutet
  `wind_direction_deg` die Modellrichtung; erkennbar am fehlenden
  `wind_direction_model_deg`.
- `materials` enthält die Materialangaben des zugeordneten Paketstands und
  gegebenenfalls ausgewiesene Referenzwerte aus dem Materialkatalog. Der
  gespeicherte PALM-Treiber ist der Beleg für die verwendeten Modellwerte.
  Fallbezogene Ersetzungen wie der thermische Unterbau eines Gründachs stehen
  in `fall.json` unter `palm_anpassungen`.
- `output_files` listet die vorgefundenen NetCDF-Dateien. `archive_contents`
  erklärt die Ablagestruktur. Welche Bestandteile tatsächlich abgelegt wurden,
  steht im Ablagemanifest.
- `sources` belegt die zusätzlich gelesenen Dateien mit SHA-256 und relativem
  Pfad. `context` bestimmt den Bezugspunkt (`job`, `project_data` oder `repository`).
- `model_adjustments` übernimmt die fallbezogenen PALM-Quelltextkorrekturen
  aus `fall.json` (`palm_quelltext`). Je Korrektur stehen Datei im Jobordner,
  Grundcode und die SHA-256 der PALM-Quelle und der korrigierten Datei.
  Die palmrun-Konfiguration wird aufgeführt, sofern sie gespeichert ist.
  Die HTML-Fassungen zeigen die Angaben unter
  „Modellanpassungen“ bei den Eingaben. Das Feld ist optional, auch für
  ältere Berichte in Schema 6. [Korrekturen und ihre Fundstellen](../docs/palm/palm-source-corrections.md#die-sechs-änderungen-im-überblick)

Beide HTML-Fassungen lesen die Laufmappe aus dem gespeicherten JSON. Die
Überschriften, Feldnamen, Einheitenanzeigen und Einordnungen stammen aus den
Sprachkatalogen. Ein fehlender Schlüssel in DE oder EN bricht die Erzeugung ab.

## Aufruf und Artefakte

Aus der Repository-Wurzel:

```bash
PYTHONPATH=web python3 -m klimacheck_web.run_report <fall>
```

`--jobs` wählt die Jobwurzel, `--report-version` eine Berichtsfassung.
`--output-dir <ziel>` setzt das Ziel für den Aufruf. Die Vorgabe ist `KC_REPORTS`,
sonst `KC_DATEN/berichte/`.
Das Ziel liegt außerhalb des Quelljobs. Der Aufruf erzeugt dort einen Ordner
mit dem Stamm `<case_id>_report_v4_r1` sowie gleichnamige Dateien mit
`.json`, `.de.html`, `.en.html` und `.sha256`. Die drei Inhalte werden in der
Manifestdatei mit SHA-256 nachgewiesen. Beide HTML-Fassungen werden nach
erneuter Validierung des gespeicherten JSON aus diesem erzeugt. Für alle in
dieser Ausgabe verwendeten Schlüssel müssen DE und EN mit passenden
Platzhaltern vollständig vorliegen. Das JSON-Schema schreibt
`PYTHONPATH=web python3 -m klimacheck_web.report_data --write-schema` neu.

## Bericht beim Ablegen

Der gemeinsame Ablagebefehl für fertig markierte Einzel- und Batchläufe
erzeugt und prüft den Einzelbericht in einem temporären Ergebnisordner. Die
vier Paketdateien liegen unter `berichte/<berichtsstamm>/` im Ergebnisordner
und stehen mit ihren SHA-256-Werten in `ablage.json`. Existiert bereits ein
publiziertes Paket mit derselben Schemaversion, erhält die neu erzeugte
Fassung die nächste Revisionsnummer.

Der Ergebnisordner erscheint am Zielpfad erst mit dem geprüften Paket und
dem Ablagemanifest. Bei einem Fehler in der Berichtserzeugung protokolliert
der Ablagebefehl den Fehler und meldet einen Fehlerstatus. Der Lauf behält
seinen Abschlussmarker `FERTIG`. Ein erneuter Aufruf kann die Ablage
nachholen. Bereits abgelegte Läufe behalten ihren Archivstand.

## Webabruf

Die Laufliste und die Laufnotiz zeigen den Berichtslink, wenn ein vollständiges
Berichtspaket oder ein älterer Laufbericht vorliegt. Der Webserver sucht im
Ergebnisarchiv und im Publikationsordner `KC_REPORTS`, sonst
`KC_DATEN/berichte/`. Je Fall gewinnt unter den vollständigen Paketen die
höchste unterstützte Schemaversion und darin die höchste Berichtsfassung.
Bei gleicher Fassung gilt das archivierte Paket. Beim Abruf prüft der Server
das Paketmanifest sowie das JSON mit Fallkennung und Version.

- `GET /api/lauf/bericht?fall=<fall>` öffnet die gespeicherte HTML-Fassung anhand
  der Sprachwahl. `sprache=de` beziehungsweise `sprache=en` kann ausdrücklich
  gewählt werden. Der HTTP-Kopf `Content-Language` nennt die gelieferte Sprache.
- `datei=json` liefert das Berichts-JSON und `datei=sha256` das dazugehörige
  Manifest. Dieselben Leserechte des Modelllaufs gelten für alle Dateien.
- Steht nur ein 1.0-Bericht zur Verfügung, liefert die HTML-Route die vorhandene
  deutsche Datei aus Job oder Archiv. Die Laufübersicht weist in diesem Fall auf
  die deutsche Fassung hin.

## Ergebnis-ZIP

Beim Download abgelegter Ergebnisse enthält das ZIP das Einzelberichtspaket
unter `<fall>/berichte/<berichtsstamm>/`. Enthalten sind das
JSON, beide HTML-Fassungen und ihr SHA-256-Manifest. Vor dem Packen prüft der
Server die Fallkennung, die Berichtsversion und die Prüfsummen der Dateien, die
er ins ZIP schreibt.

Das Ergebnisarchiv liefert die abgelegten Dateien und ihr Manifest
`ablage.json`. Ein nachträglich publizierter Einzelbericht kann zusätzlich
ins ZIP aufgenommen werden. Er ist über sein eigenes Manifest prüfbar.

Die Prüfung `python3 -m unittest web.tests.test_run_report` deckt Schema,
Berichtserzeugung, Zeitbezug, Originalprüfsummen und fehlende
Sprachschlüssel ab. [Berichtstests](../web/tests/test_run_report.py)
