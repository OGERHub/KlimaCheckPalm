# Sprache und Meldungen

KlimaCheck 0.1 verwendet Sprachkataloge für die Nutzeroberfläche. Deutsch und
Englisch sind die mitgelieferten vollständigen Fassungen. Die aktuellen Quellen
sind `web/klimacheck_web/i18n/`, die Fachdateien im Webmodul und der Quellcode.
Historische Migrationsinventare und Prüfbögen sind keine Eingabe der Anwendung.

## Geltungsbereich der Internationalisierung

Alle von KlimaCheck verfassten Bedientexte, Hinweise und Meldungen der
Nutzeroberfläche müssen über Sprachkataloge austauschbar sein. Das umfasst auch
Lernpfad-Editor, Berichte, Hilfen und Meldungen aus Hintergrundprozessen, die im
Browser erscheinen. Das übrige Admin-Interface darf englisch sein.

## Sprachkataloge

`de.json` und `en.json` ordnen stabilen Schlüsseln ihre Texte zu. Zusätzliche
Wörterbücher unter `i18n/werkzeuge/` übersetzen die Werkzeugübersicht.
`parameter.json`, `groessen.json` und `wertelisten.py` verbinden Fachparameter
und bestehende Kennungen mit ihren Textschlüsseln. Diese Zuordnungen bleiben
Teil der Software und werden direkt gegen die Kataloge geprüft.

Platzhalter stehen als `{name}` im Text und müssen in den Sprachfassungen
übereinstimmen. `sprachmodul.py` lädt die Kataloge und rendert Texte mit
Parametern; `sprache.js` übernimmt die Sprachwahl im Browser. Die deutsche
Fassung dient als Rückfall bei unvollständigen zusätzlichen Sprachen.

## Meldungen

Fachmeldungen verwenden `{code, params}` mit einem Code wie
`msg.results.comparison_grid_mismatch`. Öffentliche Parameter enthalten die zur
Erklärung nötigen Werte. Interne Diagnoseangaben stehen getrennt unter
`nur_protokoll`. Der Code bleibt unabhängig von der Sprache.

`scripts/meldungscodes.py --check` liest die aktuellen Meldungscodes direkt aus
dem Python-Quellcode. Es prüft vorhandene Texte in Deutsch und Englisch,
gleiche Platzhalter und die Parameter ausdrücklich formulierter Meldungsaufrufe.
Dynamisch gebildete Meldungen werden zusätzlich in ihren Komponenten- und
API-Tests geprüft. Eine bestandene statische Prüfung ersetzt keinen Browsertest.

## Berichte und Exporte

Einzelberichte verwenden einen sprachunabhängigen Datenvertrag und getrennte
Textfassungen. Der [Vergleichsbericht](../../spec/vergleichsbericht.md) dokumentiert
Rechenrichtung, Raumbezug und Zeitpaarung. Fremde Formatkennungen, etwa
PALM-Variablen und Koordinatenreferenzen, bleiben unverändert. Herkunftsangaben
und zitierter Freitext behalten ihre Originalsprache.

## Zusätzliche Sprachen

Eine weitere Katalogdatei mit `language.name` wird von der Sprachwahl erkannt.
Alle vorhandenen Schlüssel werden aus der deutschen Fassung übernommen und
übersetzt; die Platzhalter bleiben erhalten. Für die Webhilfe liegen die
Markdown-Quellen unter `docs/web/<sprache>/`. Vor der Freigabe müssen Inhalt,
Fachbegriffe und der vollständige Arbeitsablauf geprüft werden.

## Unterricht in jeder freigegebenen Sprache

Ein Lernpfad kann zunächst einsprachig erstellt werden. Oberflächensprache und
Inhaltssprache sind getrennt. Für jede freigegebene Unterrichtssprache muss der
vorgesehene Ablauf mit einem normalen Lernzugang funktionieren: Projekt und
Laufpaar öffnen, Ergebnisse ablesen und Lernnotiz herunterladen.

## Prüfungen

Aus der Repository-Wurzel:

```bash
python3 scripts/meldungscodes.py --check
python3 -m unittest web.tests.test_sprachmodul web.tests.test_lernpfade
```

Die Tests prüfen Katalogform, Platzhalter, Sprachrückfall, Wertelisten,
Bedientexte und Meldungscodes direkt an den aktuellen Quellen. Die Webhilfe
wird mit `python3 web/hilfe_bauen.py` erzeugt. Die englischen Hilfequellen
führen einen Quellhash der jeweils abgeglichenen deutschen Fassung.

## Englische Handbuchquellen

Die ergänzten Gegenfassungen liegen an ihren kanonischen Pfaden neben der
deutschen Quelle als `*.en.md`, für Zugangshinweise unter
`docs/web/en/zugaenge.md`. `install/README.en.md` ist die durchgehende
englische Installationsfassung. Das vollständige Dateiinventar mit
Blockzuordnungen und Inhaltsprüfsummen steht in
`docs/handbuch/handbuch_quellen.json` unter M01–M38.

Ein `source-sha256`-Kommentar bindet die englische Datei an die vollständige
deutsche Quelldatei. Nach Änderungen erst den Inhalt abgleichen, dann den
Quellhash erneuern und das Quellenregister nachführen. Bei fehlender oder
veralteter Gegenfassung kann der Handbuchbau einen sichtbaren deutschen
Blockrückfall ausgeben; `--streng-sprache` verlangt aktuelle Gegenfassungen.
Die Materialreferenz wird mit `scripts/gui_materialliste.py --sprache en`
aus denselben Daten erzeugt; ihre Ursprungsbelege behalten die Originalsprache.
Die Pflegefolge steht in [Handbücher bauen](../handbuch/README.md).

## Historische Migrationsunterlagen im Entwicklungsrepository

Der frühere [Sprachmodul-Plan](sprachmodul-plan.md), die Prüfbögen und CSV-Inventare
bleiben hier als datierte Entwicklungsnachweise erhalten. Ihre früheren
Generatoraufrufe und Meldungsregister beschreiben den damaligen Stand. Für die
aktuelle Prüfung gelten die oben genannten Aufrufe; sie benötigen diese Dateien
nicht. Die Veröffentlichungskopie kann die historischen Unterlagen auslassen.

## Regeln (entschieden)

Die unveränderte Migrationsübersicht vom 22.11.2026 (internes Archiv)
erhält die damals beschlossenen Code- und Datenregeln einschließlich ihrer
Fundstellen. Umsetzung und aktueller Prüfstand ergeben sich aus Code, Verträgen
und den oben genannten Prüfungen; frühere Planungsstände gelten nicht als neue
Abnahme.
