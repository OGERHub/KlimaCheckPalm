# STATE – Release 0.1.0

Aktuelle Rechenbasis vor der Release-Bereinigung: `d6917b5`.
Version der öffentlichen Fassung: **0.1.0**. Schema-Versionen der Standortpakete,
Fallrezepte und Berichte bezeichnen ihre jeweiligen Dateiformate.

## Veröffentlichungsumfang

Der Abgleich mit der führenden Entwicklung ist unter `ce8d38c` übernommen.
Freigegeben ist zunächst ausschließlich der Push des bereinigten öffentlichen
Entwicklungsstands. Ein GitHub-Release, ein Versions-Tag und die
Zenodo-Veröffentlichung benötigen eine zusätzliche ausdrückliche Freigabe.
Die internen Git-Verläufe bleiben erhalten; der öffentliche Erststand enthält
nur die geprüften Dateien und keine internen Archivzweige.

Die aktuelle Oberflächenaufnahme ist im README eingebunden. Sie zeigt die vom
Projektleiter am 04.12.2026 aufgenommene Ansicht der vorberechneten Steinmühle-
Ergebnisse. Die statische Online-Demo für GitHub Pages ist vorbereitet. Sie zeigt die
vorberechneten Karten und eine getrennte Ansicht für Maßnahmen-Skizzen.
Die Bereitstellung folgt über `gh-pages`.

Das Lernpaket verwendet jetzt portable Archivverweise statt der drei lokalen
Pfadfelder. Originale und portable Laufmetadaten sind über Prüfsummen zugeordnet.
Drei gezielte Tests prüfen die Metadaten, unveränderte Eingabekopien und die
verlustfreie Auswahl mit NetCDF-Packung, Füllwerten und Koordinaten. Am echten
Lernpaket wurden alle Manifestprüfsummen, alle Pfadziele und die Bytegleichheit
von 22 Eingabe-/Ergebnisdateien geprüft. Keine Rechnerpfade bleiben im Archiv.

## Software

PALM ist der Rechenkern. Standortpakete, Szenarien und Antrieb werden als
Fallrezept eingefroren. Die Software unterstützt Oberflächenmodus und LES,
lokale Warteschlange, Batch, Ergebnisansichten, Einzel- und Vergleichsberichte
sowie QGIS-Export. Der getrennte Betrieb unterstützt Fallbau und Einzelstart;
Batch und Abbruch bleiben dort begrenzt. [Architektur](ARCHITECTURE.md)

Nutzeroberfläche, Hilfe und Lernpfad-Editor verwenden Sprachkataloge. Deutsch
und Englisch sind die mitgelieferten Fassungen. Die aktuellen Prüfungen lesen
Sprachkataloge, Fachdateien und Quellcode direkt. Historische Migrationsinventare
und Generatoren sind nicht Teil der Release-Fassung.

## Abnahme

- **R1, R3, R4:** Autorenbeiträge, Herkunft der archivierten Steinmühle-Läufe
  und Ergebnisprüfung sind bestätigt. Die verbleibende Grenze der ursprünglichen
  Build-Zuordnung steht im Methodenbericht.
- **R5:** Der Projektleiter hat die Installationsabnahme auf dem zweiten Rechner
  am 04.12.2026 als abgeschlossen bestätigt.
- **R8:** Der Projektleiter hat die Abnahme mit normalem Lernzugang am 04.12.2026
  als abgeschlossen bestätigt.

Technische Prüfungen sind keine empirische Validierung. Die Modellannahmen und
Aussagegrenzen bleiben in [SCIENCE.md](SCIENCE.md) dokumentiert.

## Prüfung des öffentlichen Code-Stands

Am 04.12.2026 auf Grundlage von `d6917b5` und dem Abgleich `ce8d38c`
einschließlich der aktuellen Public-Bereinigung geprüft:

| Bereich | Ausgeführt | Bestanden | Übersprungen |
| --- | ---: | ---: | ---: |
| Kern | 207 | 200 | 7 |
| Standortwerkzeuge | 129 | 127 | 2 |
| Installer | 6 | 6 | 0 |
| PALM-Fallbau und Burntest-Werkzeuge | 35 | 33 | 2 |
| Ausgewählte Webtests | 218 | 218 | 0 |
| JavaScript | 8 | 8 | 0 |

118 zusätzliche HTTP-/Browsertests und vier unveränderte Betriebstests wurden
in dieser Sandbox nicht ausgeführt. Die Übersprünge betreffen lokale
ENVI-met-Daten, historische Geometriereferenzen und optionale Standortdaten
oder Pakete. Diese Prüfung ist keine erneute R5-/R8-Abnahme und enthält keine
neuen PALM-Simulationsläufe.

Die Sprachprüfung erfasst 388 Meldungscodes ohne Befund. Alle 223 Python-Dateien,
23 JSON-Dateien und 21 Shellskripte bestanden die Syntaxprüfung. Literatur,
lokale Dokumentverweise und Hilfebau wurden geprüft. Die 407 vorgesehenen
Dateien enthalten keine Roh-Raster, NetCDF-Ausgaben, internen Archivzweige,
Sitzungsprotokolle oder gefundenen Zugangsdaten-/Rechnerpfadmuster.
Beide Methoden-PDFs stimmen mit ihren abgeglichenen Quellen und Prüfsummen
überein. Die nachträgliche README-Aufnahme und die portable Lernpaket-Ergänzung sind oben dokumentiert.

## Vor der Veröffentlichung

- **R7:** Quellstand, beide Methoden-PDFs, Beispiel- und Belegdaten mit Herkunft,
  Lizenzen und Prüfsummen zum finalen Archiv zusammenstellen.
- **R2:** Der bereinigte Erststand `16aea89` ist auf `OGERHub/KlimaCheckPalm`
  gepusht. Ergänzungen und die endgültigen Archivverweise sind noch nachzuführen.
- **R6:** Version `v0.1.0` taggen und das Paket im bestehenden Zenodo-Entwurf
  veröffentlichen. Die reservierte DOI lautet `10.5281/zenodo.24750415` und steht
  in [CITATION.cff](CITATION.cff). Sie wird erst durch Veröffentlichung aktiv.

Vor dem Push wird der bereinigte Bestand geprüft. Der Methodenbericht bleibt
bis zur Freigabe als Entwurf gekennzeichnet. Aktuelle Quellen und PDF-Prüfsummen:
[PDF-Quellen.json](docs/methodenbericht/PDF-Quellen.json).
