# DECISIONS – gültige Festlegungen

Diese Datei fasst die für KlimaCheck 0.1 geltenden Entscheidungen zusammen.
Die Entwicklung vor der öffentlichen Fassung bleibt im internen Repository.





## Online-Demo zum Steinmühle-Fallpaar (04.12.2026)

Die Demo wird als statische GitHub-Pages-Seite auf `gh-pages` bereitgestellt.
Sie zeigt Kartenbilder der vorberechneten Ist- und Entsiegelungsfälle, sechs
Ausgabezeiten und die Differenz Ist minus Soll. Die getrennte Entwurfsansicht
erlaubt Belagsflächen und Bäume im Browser. Der Datenexport liest das vorhandene
Lernpaar. Der Pages-Branch enthält die gerenderten Abbildungen und ihre Herkunft.
Geodaten, numerische Raster und PALM-Ausgaben bleiben in der getrennten Datenablage.


## Portables Lernpaar und README-Abbildung (04.12.2026)

Das README übernimmt die vom Projektleiter erzeugte Aufnahme der tatsächlichen
Oberfläche mit den vorberechneten Steinmühle-Ergebnissen. Die Aufnahme ist eine
Illustration; eine auf GitHub erreichbare Online-Demo bleibt eine eigene offene
Aufgabe und wurde nicht gestrichen.

Die Laufmetadaten des Lernpakets ersetzen lokale Rechnerpfade durch Verweise
relativ zur Archivwurzel. Original und portable Fassung werden über getrennte
Prüfsummen zugeordnet; die geänderten Felder sind im Auswahlmanifest benannt.
Numerische Eingaben und Ergebnisse bleiben unverändert. Die Quellarchive werden
nur gelesen. Release, Versions-Tag und DOI-Veröffentlichung bleiben gesperrt.

## Zunächst ausschließlich Code-Push (04.12.2026)

Der Projektleiter hat den Push des bereinigten Public-Entwicklungsstands
freigegeben. GitHub-Release, Versions-Tag und DOI-Veröffentlichung erfolgen erst
nach einer weiteren ausdrücklichen Freigabe. Die GitHub-Anmeldung wird auf das
Repository `OGERHub/KlimaCheckPalm` begrenzt; ein breiter Account-Zugang ist nicht
vorgesehen. Fehlender Netzwerkzugriff der Sandbox wird nicht umgangen.

## Finalisierung von 0.1.0 (04.12.2026)

Die Entwicklungsübernahme ist in `main` unter `ce8d38c` erfolgt. Dessen gesamte
Abstammung und die bisherigen Public-Arbeitsstände bleiben intern erhalten.
Der öffentliche Erststand wird aus einem explizit geprüften Dateibaum mit neuer
Git-Wurzel erstellt; interne Archivzweige werden nicht veröffentlicht.

Vor Veröffentlichung werden Paketinhalt, Installationsbeispiel, Berichte,
Prüfungen und Herkunft zusammen geprüft. Das README erhält einen Screenshot
der tatsächlichen Oberfläche mit isolierten Beispieldaten. Ein möglicher
Demo-Modus verwendet dieselbe Oberfläche und kennzeichnet vorbereitete oder
synthetische Ergebnisse ausdrücklich; er startet keine PALM-Simulation.
R7 ist das geprüfte Archiv, R2 der kontrollierte Push und R6 die anschließende
Versionierung und DOI-Veröffentlichung. Ein fehlender Online-Zugang wird nicht
als erfolgreich veröffentlichter Schritt verbucht.

## Release 0.1

- Erste öffentliche Produktversion ist **0.1.0**. Der öffentliche Quellstand wird
  mit einer frischen Git-Historie aus dem geprüften Dateibaum erstellt.
- Rieke Ammoneit und Christoph Reudenbach verantworten Konzeption, Design und
  Umsetzung gemeinsam. Die alphabetische Autorenreihenfolge und die
  Offenlegung des KI-Einsatzes stehen im Methodenbericht und in den Zitierdaten.
- Die reservierte DOI lautet `10.5281/zenodo.24750415`. Vor dem Push wird der
  bereinigte Bestand geprüft. Die Zenodo-Veröffentlichung folgt gesondert.
- Der Projektleiter hat Installationsabnahme (R5) und Lernzugangsabnahme (R8)
  am 04.12.2026 als abgeschlossen bestätigt.
- Erweiterungen der Physikkonfiguration werden nach 0.1 ausgearbeitet.

## Release-Bestand

Am 04.12.2026 wurde beschlossen, alte i18n-Inventare, Migrationsprüfbögen und
Einmalgeneratoren zu entfernen. Sprachprüfungen lesen die aktuellen Kataloge,
Fachdateien und Meldungsaufrufe direkt. Die beiden KI-Prüfberichte,
Homogenisierungsverläufe und historischen Rechnerprotokolle gehören nicht zur
Release-Fassung. Laufende Funktionen und ihre Tests bleiben erhalten.

## Modell und Eingaben

- PALM ist der Rechenkern; PALM, PALM-meteo und palm_csd bleiben externe
  Abhängigkeiten. [PALM-Vorrang](docs/adr/0002-palm-vorrang.md)
- Der LES-Tagesgang verwendet Offline-Nesting und einen dynamischen Treiber.
  Der Oberflächenmodus rechnet den Vorlauf bei vorgegebener Luft und Wind.
  Annahmen und Grenzen stehen in [SCIENCE.md](SCIENCE.md).
- Standortpaket, Szenario, Antrieb und Fall bleiben getrennt. Daten liegen
  außerhalb des Code-Repositories. [Architektur](ARCHITECTURE.md)
- Die experimentelle Referenzzustands-Schnittstelle ist kein produktiver
  Szenenresolver. [Vertrag](spec/referenzzustand.md)
- Vollständige 3D-Ausgaben bleiben für wissenschaftliche Auswertung verfügbar.
  [Ausgabevertrag](docs/adr/0004-vollstaendige-3d-ausgabe.md)

## Vergleich und Ergebnisansicht

- Alle Szenarien eines Standorts verwenden ein gemeinsames Rechengitter.
  Karten-API und Vergleichsbericht prüfen gespeicherte Rasterform, CRS und
  affine Transformation des Auswertekerns vor der Subtraktion.
- Der Vergleichsbericht rechnet **Ist − Soll**, paart nach Ausgabeindex und
  nennt beide Ortszeiten. Die interaktive Karte rechnet A − B in der gewählten
  Reihenfolge und ordnet nach Modellortszeit zu.
  [Vergleichsvertrag](spec/vergleichsbericht.md)
- Zusätzliche Ergebniskarten sind in aufklappbaren Gruppen verfügbar.
  PALM-Originalfelder haben eine eigene Auswahl am Lauf. Tagesgang und
  räumlicher Schnitt sind separat aufklappbar.
- Der Zeitmarker im Tagesgang wählt gespeicherte Ausgaben. Beim Loslassen
  werden die Karten nachgeladen. [Bedienung](docs/web/de/anleitung.md)

## Zugänge und Organisation

- Im Standardzugriff hat Eigentum im eigenen Projekt Vorrang vor gezielten
  Szenariofreigaben. Der ausdrücklich aktivierte Modus „Nur zugewiesene
  Projekte“ verwendet die gezielte Freigabe auch im eigenen Projekt.
- Archivierung und Wiederherstellung ändern den Status des gewählten
  Standort-/Projekteintrags; Daten und Läufe bleiben erhalten. Projekte,
  die dasselbe Standortpaket nutzen, behalten ihren eigenen Status.
  [Zugänge](docs/web/de/zugaenge.md)
- Synthetische Standorte führen `lage_synthetisch`. Ihr fiktiver Kartenbezug
  darf nicht zum Abruf eines amtlichen Luftbilds verwendet werden. Lagepläne
  der Altablage liegen bei Bedarf unter `gemeinsam/standortplaene/<id>/`.

## Sprache und Lernpfade

- Die Nutzeroberfläche ist internationalisierbar. Deutsch und Englisch sind
  die mitgelieferten Sprachfassungen. Der Lernpfad-Editor verwendet ebenfalls
  das Sprachmodul; für das übrige Admin-Interface genügt Englisch.
  [Sprachmodul](docs/i18n/README.md)
- Lernpfade werden unabhängig von Projekt, Profil und Zugang erstellt.
  Die Zuordnung zu Projekt und gegebenenfalls Laufpaar erfolgt anschließend.
  Vorlagen, Formular, Markdown-Import und eigene Bilder unterstützen die
  Erstellung. Der Pfadtitel ist der Name in der Bibliothek.
- Der Zugang zum Lernpfad steht in **Untersuchungsgebiet**. Der
  Simulationsassistent gehört zur Simulationsplanung.

## Methodenbericht

Die aktuelle deutsche Redaktion einschließlich neuerer lokaler Änderungen
ist die Grundlage für Englisch. Frühere temporäre Fassungen dürfen sie nicht
ersetzen. Eindeutige Tippfehler dürfen korrigiert werden; eine Umformulierung
der Redaktion erfordert einen ausdrücklichen Auftrag. Beide PDFs werden aus
den abgeglichenen Quellen gebaut; Quell- und PDF-Prüfsummen halten den Stand
fest. [Berichtsbau](docs/methodenbericht/README.md#berichtsfassungen-und-pdf-bau)
