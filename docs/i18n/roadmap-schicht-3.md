# Roadmap für Schicht 3 – Berichte und Exporte

Planungsstand 22.11.2026, Ausgangscommit `2e6cf41`. Die erste Umsetzung betraf den Einzelbericht. Die Laufmappe wurde als eigenes Ticket umgesetzt. Die folgenden Etappen betreffen Vergleichsberichte, QGIS-Analyseexport sowie Web, Ablage und Altbestand. [Sprachmodul-Plan](sprachmodul-plan.md#reihenfolge) · [i18n-Prüfbericht](i18n-todo.md) · [ADR 0005](../adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md)

## 1. Berichtsvertrag vor dem ersten Ticket

Die Zuordnungstabellen liefern die 1.1-Feldnamen. Der vor der Umsetzung zu prüfende Vertragsentwurf ergänzt Typen, Pflichtfelder, Einheiten, die Bedeutung fehlender Werte und die Regeln für Zeitbezug und Herkunft. [Berichtszuordnung](codes-bericht.csv) · [Fallzuordnung](codes-fall.csv)

| Gegenstand | Vorschlag für den Vertrag |
| --- | --- |
| Versionen | `schema_version` kennzeichnet die Berichtsstruktur. `report_version` kennzeichnet die Berichtsfassung für einen Lauf. `run.case` enthält die Berichtsabbildung des Bauprotokolls. `run.case_recipe` enthält einen eigenen Abschnitt mit der Version des Quellrezepts oder `null` mit einem Grundcode. [Fallrezept-Vertrag](../../spec/fallrezept.md) |
| Kennzahlen | Je Kennzahl Größencode, Einheit, Ausgabeart, räumliche Auswahl und Ausgabehöhe ausweisen. Zur räumlichen Auswahl gehören der verwendete Gebietsausschnitt oder die Kernmaske und die Zahl der einbezogenen Zellen. |
| Zeitbezug | Je Kennzahl Modellzeit in Sekunden, Referenz der verwendeten NetCDF-Zeitachse, abgeleiteten Zeitstempel und Zeitpunkt oder Mittelungsintervall ausweisen. Die Ortszeit wird aus einer belegten Zeitzone oder dem dokumentierten UTC-Versatz abgeleitet. Bei Mittelwerten Anfang und Ende aus den Ausgabemetadaten oder der belegten PALM-Ausgabekonfiguration bestimmen. Eine fehlende Teilangabe bekommt `null` und einen Grundcode. [Kennzahlenermittlung](../../web/klimacheck_web/bericht.py) |
| Herkunft | Tatsächlich verwendete Dateien mit relativem Pfad und SHA-256 identifizieren. Bei Modellausgaben Variable und Ausgabeindex angeben. Bei abgeleiteten Größen die verwendeten Eingaben und die Ableitung benennen. |
| Fehlende Werte | Im Schema kennzeichnen, wo `null` zulässig ist. Zu einer fehlenden Kennzahl oder Angabe gehört ein Grundcode. Ein nachgewiesener Nullwert bleibt eine Zahl. |
| Ausgabedateien | Gemeinsamer Stamm `<case_id>_report_v2_r1` mit den Endungen `.json`, `.de.html`, `.en.html` und `.sha256`. `v2` bezeichnet die Schemaversion und `r1` die Berichtsfassung. Schemaversion 1 des ersten Durchstichs bleibt lesbar. [Berichtsvertrag](../../spec/run-report.md) |

### Eingaben der beiden Referenzläufe

Lesende Bestandsprüfung am 22.11.2026 auf `2e6cf41` in den Jobordnern der dokumentierten Läufe. Die Ergebnisablage enthält ihre Berichte und Fallangaben. Für die Kennzahlen stammen NetCDF-Ausgaben und Kernmasken aus den Jobordnern oder einer vollständigen Rohpaketkopie. [Dokumentierte Läufe](../../STATE.md) · [Ablagevertrag](../ablage.md)

| Lauf | Tatsächlich vorliegende Eingaben für den Einzelbericht |
| --- | --- |
| `kc_steinmuehle_ist_ofl_3` · Oberflächenmodus | `<fall>_fall.json`, `<fall>_rezept.json`, `<fall>_antrieb_reihe.json`, `<fall>_kern.npy`, die NetCDF-Ausgaben `*_xy.000.nc` und `*_3d.000.nc` sowie die PALM-Namelist. Das vorhandene Rezept erfüllt den aktuellen 1.0-Rezeptvertrag der Version 1. Sein Hash stimmt mit `fallrezept.sha256` im Bauprotokoll überein. |
| `kc_liebig_ist_3` · LES | `<fall>_fall.json`, `<fall>_antrieb.json`, `<fall>_kern.npy`, die Momentan- und Mittelausgaben `*_xy.000.nc` und `*_av_xy.000.nc`, die maskierten Ausgaben `*_masked_M001.000.nc` und `*_av_masked_M001.000.nc`, `*_3d.000.nc` sowie die PALM-Namelist. Für diesen Lauf fehlt `<fall>_rezept.json`. |

**Zeitbefund.** Bei Steinmühle nennt das Bauprotokoll `origin_utc` mit 07:00 UTC. Die gespeicherte PALM-Namelist und die NetCDF-Ausgaben verankern ihre Achse dagegen bei 16:00 UTC. Die Ausgaben enthalten negative Modellzeiten bis zum gültigen Wert `0.0`. Bei Liebig stimmen `origin_utc` und die Achsenreferenz bei 10:00 UTC überein. Die gemittelte `av`-Ausgabe besitzt keine Zeitgrenzen in ihrer NetCDF-Zeitvariable. Die zum Lauf gehörende Namelist weist ein Mittelungsintervall von 1800 s aus. Für den Bericht den Zeitstempel aus der tatsächlich ausgewerteten Achse ableiten und den Bezug des Bauprotokolls getrennt ausweisen. Bei der Abnahme die Ableitung des Mittelungsfensters gegen die Ausgabekonfiguration prüfen. [Ergebnisleser](../../web/klimacheck_web/ergebnisse.py) · [Fallbau](../../validation/palm/les_tag/fall_bauen.py)

### Lesender Eingang für 1.0-Läufe

- `<fall>_fall.json` anhand der für den Bericht benötigten Felder lesen und nach `codes-fall.csv` in `run.case` abbilden. Fallkennung, Modus und die verwendeten Felder auf Typ und Bedeutung prüfen. Der neue Berichtsvertrag prüft die Abbildung. [Fallzuordnung](codes-fall.csv)
- Ein vorhandenes `<fall>_rezept.json` strukturell nach dem bestehenden 1.0-Rezeptvertrag prüfen und an den im Bauprotokoll hinterlegten Hash binden, sofern er vorhanden ist. In `run.case_recipe` die Quellversion, den Dateibeleg und den für den Bericht benötigten Auszug aus Fallkennung, Antrieb, Rechenzeitfenster und Ausgabeprofil übernehmen. Für den Auszug gelten die englischen Berichtsfelder und die Rezeptzuordnung. Bei Liebig steht `run.case_recipe` auf `null` mit einem Grundcode für das fehlende Rezept. [Rezeptvertrag](../../spec/fallrezept.md) · [Rezeptzuordnung](codes-rezepte.csv)
- Ausgaben, Kernmaske und Namelist liefern die Kennzahlen, den Zeitbezug und die Auswahl. Antrieb und vorhandene Rezept- oder Fallangaben belegen den Bezugsrahmen. Bereits archivierte HTML- und JSON-Berichte dienen dem Abgleich der Ablage, während die Kennzahlen für die Abnahme aus den Modellausgaben ermittelt werden. [Berichtserzeugung](../../web/klimacheck_web/bericht.py)
- Die Abbildung ist auf die Berichtserzeugung begrenzt und schreibt nur neue Berichtsdateien in ein gesondertes Ziel. Vor und nach der Erzeugung SHA-256 aller verwendeten Originaldateien vergleichen und die Gleichheit als Abnahmebedingung prüfen. Die allgemeine 1.0→1.1-Bestandsmigration folgt in Etappe 5. [Migrationsstand](i18n-todo.md#migration-des-bestands-aus-10)

## 2. Einzelbericht und Laufmappe

### Erstes Ticket – Einzelbericht in JSON, Deutsch und Englisch

Den JSON-Bericht erzeugen, speichern und validieren. Beide HTML-Fassungen aus genau diesem gespeicherten JSON rendern. Die Ausgabesprache wird für das erste Ticket am Berichtsgenerator und in der CLI gewählt. Webintegration und Ablage folgen in Etappe 5. [Berichtserzeugung](../../web/klimacheck_web/bericht.py) · [Sprachmodul](sprachmodul-plan.md)

Schemaversion 2 deckt `tsurf`, `bio_mrt` und `ta2m` ab. Die LES-2-m-Lufttemperatur belegt ihre Ausgabeart und bei Zeitmitteln ihr Fenster. Beim Oberflächenvorlauf ist diese Größe mit Grundcode als unverfügbar ausgewiesen. Schemaversion 3 ergänzt Θ, Wind und UTCI über den Leser der Ergebniskarte und belegt Weg, Eingangsgrößen, Dateien und Zeitachse. Abnahme am 22.11.2026 mit `kc_liebig_ist_3` (LES, Bericht `v3_r2`) und `kc_steinmuehle_ist_ofl_3` (Oberflächenmodus, `v3_r1`): Zellzahl und Mittel aller Ausgabeindizes von tsurf, bio_mrt, ta2m, Θ und Wind unabhängig aus den NetCDF-Rohdaten nachgerechnet, 0 Abweichungen; DE und EN mit identischen Zahlen; Hinweis zum Oberflächenmodus nur im Oberflächenlauf; Manifeste geprüft. UTCI ist nur über `klimacheck_core.komfort` belegt, nicht unabhängig nachgerechnet. [Nachrechnung](../../scripts/einzelbericht_nachrechnen.py) [Berichtsvertrag](../../spec/run-report.md)

**Fachliche Abnahme.** Die beiden geprüften Eingabebestände dienen als Referenz. Der Meilenstein kann freigegeben werden, sobald der Eingabevertrag und die Prüferwartungen für beide Läufe geklärt sind.

- Je Lauf liegt ein validierter JSON-Bericht mit zwei daraus erzeugten HTML-Fassungen vor.
- Die erwarteten Kennzahlen werden anhand der vorhandenen Modellausgaben und der vorgesehenen räumlichen Auswahl unabhängig vom neuen Berichtscode ermittelt. Der Abnahmenachweis hält Laufkennung, Quelle, Zeitbezug, erwarteten Wert und Prüfergebnis fest.
- Beide HTML-Fassungen zeigen dieselben Werte, Zeitbezüge und Belege. Überschriften, Einheitenanzeige und Aussagegrenzen sind lokalisiert.
- Jeder im Einzelbericht verwendete Sprachschlüssel ist in beiden Katalogen vorhanden und hat dieselben Platzhalter. Das umfasst Überschriften, Feldbezeichnungen, Einheitenanzeige, Größentitel, gegebenenfalls UTCI-Klassen, Aussagegrenzen und Meldungen zu fehlenden Werten. Ein fehlender englischer Schlüssel lässt die Abnahme scheitern. Belege, zitierter Freitext und Originalbezeichnungen dürfen in ihrer Quellsprache stehen. [Sprachdateitests](../../web/tests/test_sprachmodul.py)
- Der Hinweis auf vorgegebene Luft und vorgegebenen Wind erscheint beim Oberflächenlauf in beiden Sprachen. Ein gezielter Test prüft, dass der Hinweis beim LES-Lauf in beiden Sprachen fehlt. [Berichtszuordnung](codes-bericht.csv)
- Ein Negativtest entfernt die Zeitangabe oder macht sie unlesbar. Das betroffene JSON-Zeitfeld enthält `null` mit einem Grundcode. Eine aus der Ausgabe nachgewiesene Modellzeit von `0.0` bleibt dagegen ein gültiger Zahlenwert, auch wenn eine andere Angabe zum Ortszeitbezug fehlt.
- Die SHA-256-Werte aller verwendeten Originaldateien stimmen vor und nach der Berichtserzeugung überein.

**Referenzstichprobe für die Abnahme.** Am 22.11.2026 auf `2e6cf41` wurden direkt aus der Variable `tsurf*_xy` in `<fall>_xy.000.nc` der letzte Ausgabezeitpunkt und das räumliche Mittel berechnet. Die Stichprobe verwendet `<fall>_kern.npy`, schließt maskierte und nicht endliche Zellen aus und rechnet Kelvin in Grad Celsius um. Die Werte sind in der Tabelle gerundet. Die vollständige Abnahme vergleicht die für das Ticket vereinbarten Kennzahlen zusätzlich mit ihren jeweiligen Quellausgaben.

| Lauf | Ausgabeindex (ab 0) | Modellzeit (s) | Zeitstempel (UTC) | Gültige Kernzellen | Mittel `tsurf` (°C) |
| --- | ---: | ---: | --- | ---: | ---: |
| `kc_steinmuehle_ist_ofl_3` | 47 | 0,0 | 2026-06-27T16:00:00Z | 22 765 | 35,564309 |
| `kc_liebig_ist_3` | 5 | 10800,269 | 2026-07-20T13:00:00.269Z | 53 298 | 45,220738 |

**Regressionsbasis.** Am 22.11.2026 bestanden auf `2e6cf41` im damaligen Arbeitsstand 17 Tests mit folgendem Aufruf aus der Repository-Wurzel. Die fachliche Abnahme des neuen 1.1-Berichts erfolgt zusätzlich mit den beiden Referenzläufen.

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest \
  web.tests.test_bericht web.tests.test_laufmappe web.tests.test_web.Export \
  web.tests.test_ablegen core.tests.test_modellexport
```

### Folge-Ticket – Laufmappe

Schemaversion 4 speichert Paketstand, Wetterherkunft, Materialgrundlagen und Ausgaben im Bericht und rendert daraus beide Sprachfassungen. Der Ablagebefehl erzeugt das Paket automatisch für neue Läufe. Für vorhandene Läufe kann der Bericht mit dem gleichen Generator erstellt werden. [Laufmappe im Berichtsvertrag](../../spec/run-report.md#laufmappe) · [Berichtszuordnung](codes-bericht.csv)

Die Erzeugung wurde ausgehend von `5658785` mit den Berichtserweiterungen an `kc_liebig_ist_3` (LES, Zuordnung nach Bauzeit) und `kc_steinmuehle_ist_ofl_3` (Oberflächenmodus, Material-Prüfsumme und Herkunft der Messreihe aus dem gespeicherten Webprofil) geprüft. Für beide Fälle wurden JSON und beide HTML-Fassungen als `v4_r1` erzeugt und anhand der Paketmanifeste geprüft.

## 3. Vergleichsbericht

Vor dem Umbau einen gemeinsamen Vertrag für Vergleichsbericht und Rastervergleich festlegen. Heute berechnet der Bericht `B − A` anhand des Zeitindex. Der Rasterexport berechnet erster Lauf minus Vergleichslauf und sucht nach einer nahen Ortszeit. [Berichtsvergleich](../../web/klimacheck_web/bericht.py) · [Rastervergleich](../../web/klimacheck_web/export.py)

Die Karten-API prüft das gespeicherte Kerngitter auf gleiche Rasterform, gleiches CRS und gleiche affine Transformation, bevor sie Zellwerte subtrahiert. Einzelkarten bleiben auch bei fehlendem Raumbezug abrufbar. Die gemeinsame Zeitpaarung für Karten, Bericht und Export bleibt offen.

**Vorschlag für den Vergleichsvertrag.** Beide Ausgaben weisen Primärlauf A, Vergleichslauf B und `A − B` ausdrücklich aus. Für Läufe desselben Ereignisses werden UTC-Zeitstempel gepaart. Ein Vergleich nach lokaler Tageszeit bei unterschiedlichen Daten ist ein ausdrücklich gewählter Modus. Er dokumentiert je Lauf Datum und Zeitzone oder UTC-Versatz. Die maximale Zeitabweichung in Sekunden wird vor dem Vergleich explizit angegeben und in beiden Ausgaben dokumentiert. Die Toleranzgrenze ist eingeschlossen. Zeitpunkte werden mit Zeitpunkten gepaart. Mittelungsintervalle müssen gleich lang sein und an beiden Intervallgrenzen innerhalb der Toleranz liegen. Bei gleich nahen Kandidaten gilt der frühere Zeitstempel im gewählten Bezugsrahmen. Bei doppelten Zeitstempeln, die damit mehrdeutig bleiben, wird die Paarung als solche ausgewiesen.

**Abnahme.** Bericht und Rasterexport verwenden dieselben Testfälle für Vorzeichen, Bezugsrahmen, Mittelungsintervalle, gleich nahe Treffer, einen Treffer an der Toleranzgrenze und einen Zeitpunkt ohne gültiges Paar. Die Gitterprüfung umfasst CRS, vollständige affine Transformation und Rasterform sowie die räumliche Auswahl. Ein eigenes Gegenbeispiel verwendet gleich große, räumlich versetzte Gitter. Bei inkompatiblen Gittern oder fehlendem Zeitpaar sind die betroffenen Zellvergleiche in beiden Ausgaben als unverfügbar erkennbar.

## 4. QGIS-Analyseexport

Die Vorbereitung kann parallel zum Bericht erfolgen. GeoTIFF-Tags, QML-Dateinamen, Messpunkt-GeoPackage und CSV folgen der Prüfrunde 10. GeoTIFFs erhalten `title_de` und `title_en`. Bandnamen bleiben sprachneutral. Zeitbasis und Zeitzone stehen in den Metadaten und im sprachabhängigen `README.txt`. Vor der Umsetzung ist festzulegen, auf welchen Zeitpunkt sich der Bandname bezieht und wie bei gemittelten Größen das Intervall ausgewiesen wird. [QGIS-Prüfrunde](pruefung-10-exporte-qgis.md)

**Abnahme.** GeoTIFF, GeoPackage und CSV zurücklesen. Rasterwerte, Nodata, CRS, Zeitangaben und Messpunktgeometrien prüfen. Für einen gedrehten Rasterfall die vollständige affine Transformation prüfen. In QGIS ein neues Basispaket, einen Vergleichsexport und ein vorhandenes 1.0-Exportpaket öffnen. Prüfen, dass Basis- und Differenzraster ihre jeweils gleichnamige `.qml` erhalten, der Messpunkt-Layer den Namen aus Prüfrunde 10 trägt und das Altformat lesbar bleibt. [Exporttest](../../web/tests/test_web.py) · [QGIS-Ebenen und Öffnungstest](pruefung-10-exporte-qgis.md#ebenen-und-qgis-öffnungstest)

## 5. Web, Ablage und Altbestand

Das im ersten Ticket festgelegte Dateischema an Berichtsauswahl, Ablage und Lieferung anbinden. Für die Abnahme drei Fälle unterscheiden. [Berichtsauswahl](../../web/klimacheck_web/speicher.py) · [Ablage](../../web/klimacheck_web/ablegen.py) · [Ablage und Prüfsummen](pruefung-7-projekt-paket-ablage-profile.md)

Der erste Schritt bindet veröffentlichte Einzelberichte an die bestehende Webroute an.
HTML, JSON und das Manifest sind darüber abrufbar. Die beiden Sprachfassungen
verwenden denselben Berichtsstand. Der Ergebnis-ZIP-Download fügt das veröffentlichte
Paket samt Manifest bei. Für die Archivdateien gilt weiterhin ihr ursprüngliches
Manifest. Der gemeinsame Ablageweg erzeugt und archiviert das Paket jetzt
automatisch für fertige Einzel- und Batchläufe. [Bericht beim Ablegen](../../spec/run-report.md#bericht-beim-ablegen)

Die Abnahme auf Basis von `22e6615` mit lokalem Änderungsstand hat
`kc_liebig_ist_3` über den Einzelaufruf und `kc_steinmuehle_ist_ofl_3` über
`--batch` in einen separaten Datenordner abgelegt. Beide HTML-Fassungen,
JSON und Manifest kamen aus dem Web-Endpunkt und aus dem Ergebnis-ZIP.
Die Dateiprüfsummen im ZIP stimmen mit `ablage.json` überein. Die neuen
Ablagen und die Berichte wurden aus den vorhandenen Jobdaten erzeugt.
Die SHA-256-Werte der ursprünglichen Jobs und Ergebnisarchive waren
vor und nach der Abnahme identisch.

| Fall | Abnahme |
| --- | --- |
| Archivierter 1.0-Lauf | Vorhandene Berichte über ihren ursprünglichen Archivpfad abrufen und ihre SHA-256-Werte gegen `ablage.json` prüfen. Der lesende Vorabcheck vom 22.11.2026 auf `2e6cf41` bestätigt die Manifest-Hashes von JSON, HTML und `.sha256` der ersten Berichtsfassung für beide Referenzläufe. Der Abruf über die integrierten Leser gehört zur späteren Abnahme. |
| Migrierter 1.0→1.1-Lauf | Einen vollständig migrierten Lauf über die 1.1-Leser öffnen und daraus das QGIS-Analysepaket erzeugen. Die Abnahme prüft `migrated_from`, Quell- und Ziel-Hashes sowie konsistente Pfade und Verweise. Dieser Fall setzt den allgemeinen Bestandsadapter voraus. |
| Neuer 1.1-Lauf | Den Bericht in DE und EN über die Web-Berichtsansicht öffnen. Das validierte JSON, beide HTML-Fassungen und die Prüfsummen über die Ergebnislieferung abrufen und gegen das Manifest prüfen. Das Analysepaket über den vorgesehenen Exportweg abrufen, öffnen und mit dem Bericht desselben Laufs abgleichen. [Web-Endpunkte](../../web/klimacheck_web/server.py) · [Ergebnislieferung](../../web/klimacheck_web/lieferung.py) |

Der Domain- und Modelleingabeexport bleibt ein eigenes Arbeitspaket mit seinem bestehenden versionierten Vertrag. [Modellexport-Vertrag](../../spec/modellexport.md)
