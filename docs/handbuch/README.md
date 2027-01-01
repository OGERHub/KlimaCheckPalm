# Handbücher bauen und nachführen

Der Bau führt die 38 registrierten Fachquellen, die vorhandenen Sprachkataloge
und Grafiken zu zwei Bänden zusammen. Band 1 ist das Nutzerhandbuch; Band 2
enthält zusätzlich Administration, Installation und Methoden. Jeder Band
erscheint in Deutsch und Englisch als Markdown und PDF. Die Onlinehilfe wird
weiterhin über `web/hilfe_bauen.py` gebaut. [English](README.en.md)

## Bauen und prüfen

Aus der Repository-Wurzel mit Python 3 und den Modulen `jsonschema` und
`fitz` (PyMuPDF). Außerdem werden `pandoc`, `xelatex`, `rsvg-convert`,
`pdfinfo` und `fc-match` sowie die Schriften DejaVu Serif, Sans und Sans Mono
benötigt. Python muss auch die bestehenden Abhängigkeiten des Hilfebaus und
der Materialliste laden können. Das Bauwerkzeug installiert keine Pakete.

```bash
python3 scripts/handbuch_quellen.py
python3 scripts/handbuch_bauen.py --streng-sprache
python3 scripts/handbuch_bauen.py --pruefen
```

`--streng-sprache` verlangt für jeden ausgewählten deutschen Block eine
aktuelle englische Gegenfassung. Ohne diese Option bleibt bei fehlender oder
veralteter Gegenfassung der deutsche Text mit sichtbarem Hinweis erhalten;
der Rückfall steht im Manifest. `--sprache de` oder `--sprache en` baut nur
die gewählte Sprache; die reguläre Auslieferung wird ohne Sprachbeschränkung
gebaut. `--ziel /anderer/ordner` verwendet eine andere Ausgabewurzel.

Erfolgreiche Generationen stehen unter `staende/<Laufkennung>-<Quellhash>/`.
Der relative Symlink `aktuell` verweist auf die zuletzt vollständig gebaute
Generation. Darin liegen `band1.de.md`, `band1.de.pdf`, `band1.en.md`,
`band1.en.pdf` und die entsprechenden vier Dateien für Band 2. Zum Weitergeben
die ganze Generation einschließlich `grafiken/`, `belege/`, Lizenzen und
`handbuch_manifest.json` kopieren. Die Markdown-Dateien verwenden diese
relativen Grafik- und Belegpfade.

Der Bau verwendet einen temporären Quellsnapshot. Änderungen während des
Baus verhindern die Übernahme. Eine Dateisperre serialisiert Bauten am selben
Ziel; Leser der Manifestprüfung warten auf den schreibenden Bau. Bei einem
Fehler bleibt `aktuell` auf der vorherigen Generation. Fremde Arbeitsordner
werden nicht entfernt. Nach einem harten Abbruch können `.gen-*`-Ordner
zur Prüfung zurückbleiben. Die Sperrdatei `.handbuch.lock` selbst bleibt
stehen; ihre Existenz bedeutet keine laufende Sperre.

## Inhalte dieser Nachführung

Die Quellfassungen enthalten die Projektkopie mit eigenem Ist-Basismodell und
allen Szenarien ohne Domainabgleich und ohne Simulationsergebnisse, den
vollständigen Falltransfer per `scp` sowie Wiederanlauf und Sicherungsbelege.
Die neuen Eingabefelder sind in beiden Sprachen erklärt. Den tatsächlichen
Bau- und Prüfstand jeder Generation nennt ihr Manifest; STATE unterscheidet
Implementierung, Tests und Bereitstellung. Nach der Beanstandung überlaufender
Tabellen werden alle vier PDFs mit der technischen Satz- und Seitenprüfung
gebaut. Eine vollständige fachliche und redaktionelle Abnahme bleibt offen.

Links auf frühere versionierte Handbuchgenerationen werden im Buch als
commitgebundene GitHub-Belege geführt. Die alten PDF-/Markdown-Ausgaben werden
nicht in neue Generationen kopiert.

## PDF-Satz und Titelblatt

Jede PDF-Fassung erhält ein eigenes Titelblatt mit dem bestehenden KlimaCheck-Logo,
Bandtitel, Produktversion, Quellstand und Datum. Das Originalbild
`docs/logo/kc_logo.png` wird unverändert eingebettet und im Manifest gebunden.

Lange Kennungen, Dateipfade und URLs dürfen im Druck umbrechen, ohne dass Zeichen
ersetzt oder Werte gekürzt werden. Kompakte Vergleichstabellen bleiben Tabellen;
passende breitere Tabellen stehen im Querformat. Textreiche oder sehr breite
Tabellen erscheinen zeilenweise als beschriftete Einträge. Deren Absätze können
über Seiten umbrechen, damit auch eine einzelne lange Zelle vollständig lesbar
bleibt. Die Markdown-Ausgabe behält die ursprüngliche Tabellenstruktur.

Die Satzprobe in `web/tests/test_handbuch_renderer.py` rendert eine mehrseitige
Tabellenzelle, lange Kennungen, eine Querformattabelle und das Titelblatt mit Logo
als echtes PDF. Sie prüft die abschließenden Textmarken, die Seitengrenzen,
Schriftzeichen und Überlaufwarnungen. Die Seitenprüfung berücksichtigt die
Drehung von Querformatseiten. PDF-Sprungziele werden mit der tatsächlichen
Bezeichnerkodierung des verwendeten Pandoc-Writers verglichen, einschließlich
Umlauten. Befehlsblöcke werden ohne untrennbare Syntaxfarbgruppen gesetzt;
auch ihre langen Zeilen dürfen umbrechen. Das Inhaltsverzeichnis bekommt Platz
für mehrstellige Seitenzahlen und bei Bedarf einen dritten XeLaTeX-Lauf.

## Quellen und Übersetzungen pflegen

`handbuch_quellen.json` bindet jede Datei und jeden Inhaltsblock über SHA-256
und exakte Textgrenzen. Jeder Block gehört zu einem oder beiden Bänden oder
ist mit Grund ausdrücklich ausgelassen. Deutsch und Englisch besitzen eigene
Blockadressen. Die Zuordnung wird vor dem Rendern gespeichert; der Renderer
errät die Sprache nicht aus einer Überschrift. Das betrifft insbesondere die
gemischtsprachigen Installationshinweise.

Nach einer fachlichen Änderung zuerst die deutsche Quelle und ihre englische
Gegenfassung abgleichen. Neue Gegenfassungen liegen neben der deutschen Datei
als `*.en.md`, für die Webhilfe unter `docs/web/en/`. Der Kommentar
`source-sha256` in der englischen Datei nennt den SHA-256 der vollständigen
deutschen Quelldatei. Diesen Kommentar erst nach dem Inhaltsabgleich erneuern.
Das Verfahren und die vollständige Dateiliste stehen in
[Sprache und Meldungen](../i18n/README.md#englische-handbuchquellen).

Die GUI-Materialliste wird aus denselben unveränderten Daten für beide
Sprachen erzeugt:

```bash
PYTHONPATH=core:web python3 scripts/gui_materialliste.py --sprache de
PYTHONPATH=core:web python3 scripts/gui_materialliste.py --sprache en
python3 scripts/handbuch_quellen.py --schreiben
python3 scripts/handbuch_quellen.py
```

`--schreiben` erzeugt die expliziten Blockgrenzen und Sprachpaare anhand des
redaktionellen Registers in `scripts/handbuch_quellen.py`. Den Diff der
Konfiguration prüfen, besonders nach Änderungen an Überschriften oder
Gliederungen. Erneuerte Prüfsummen allein belegen keinen fachlichen Abgleich.
Danach Literaturabgleich, Dokumentationsprüfung, Hilfebau und Handbuchbau
ausführen; Prüfrezept: [Werkzeuge](../werkzeuge.md).

## Nachweise und Grenzen

Das Manifest enthält Quellcommit, abweichenden Arbeitsbaum, Produktversion
aus `web/klimacheck_web/version.py`, Baudatum, Quell- und Ausgabeprüfsummen,
Blockzuordnungen, Sprachrückfälle, Literaturfundstellen, Grafikpaare,
Werkzeugversionen, Schriftprüfsummen und die PDF-Prüfergebnisse. Literatur
wird aus den ausgewählten Markdown-Blöcken und den strukturierten Material-
und Parameterkatalogen gesammelt, bevor ersetzte Literaturabschnitte entfallen.
Die vier Laufverwaltungsdiagramme werden aus ihren redaktionellen
Draw.io-/SVG-Paaren eingebunden; das eingebettete Modell wird verglichen.

Die Prüfung untersucht Buchanker, lokale Verweise, PDF-Sprungziele,
fehlende Druckzeichen und Text außerhalb der Seite. Satzwarnungen bleiben im
Manifest und in `*.druck.log` sichtbar. Eine technische Bauprüfung ist keine
wissenschaftliche Validierung und ersetzt keine vollständige redaktionelle
Abnahme. Der aktuelle Nachweis steht in [STATE.md](../../STATE.md).
