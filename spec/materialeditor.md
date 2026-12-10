# Material- und Profileditor

Auftrag und Freigabe: 10.12.2026, siehe `DECISIONS.md`.

Der Editor im Modellbau verwendet den gemeinsamen Materialbestand. Eigene
Revisionen liegen unter `KC_DATEN/gemeinsam/materialien/`. Einträge behalten
das Datenmodell der Materialdatenbank: Eigenschaften mit Wert, Einheit,
Status und Herkunft, Schichten mit Materialreferenzen. Systemeinträge sind
Vorlagen; ihre Bearbeitung erzeugt eine eigene Definition.

Speichern einer Bibliotheksrevision verändert keine Modellzuweisung. Die
Übernahme erfolgt ausdrücklich in einem bearbeitbaren Szenario. Jede
Zuweisung bindet einen unveränderlichen vollständigen Definitionsstand
einschließlich referenzierter Materialien und dessen SHA-256. Der Kern
übersetzt diesen Stand in Paket-Materialsätze; Web und CLI verwenden
denselben Weg. Das Standortpaket wird nicht überschrieben.

Die Oberfläche zeigt Eingabewerte, Herkunft, Änderungen, Verwendungen und
die tatsächliche PALM-Umsetzung. Unvollständige Definitionen können als
Entwurf gespeichert, aber nicht zugewiesen werden. Für den bestehenden
Adapter gelten acht Bodenschichten und vier Wand-/Dachschichten; andere
Schichtzahlen oder abweichende Bodentiefen werden nicht still reduziert.

Gebäude werden über die bestehenden Szenariomaßnahmen bearbeitet. Die
Auswahl benennt die zusammenhängende Gebäudegruppe und deren Umfang.
Grundflächen werden mit den vorhandenen Neubau- und Abrisswerkzeugen
gezeichnet. Die Importbasis und bereits gebaute Fälle bleiben unverändert.

## Bedienung

**Modellbau → Materialien, Profile und Gebäude** öffnet die gemeinsame
Bibliothek. Lesen ist mit dem bestehenden Projektzugang möglich; eigene
Bibliotheksrevisionen speichern nur angemeldete Admins. Eine eingeschränkte
Materialauswahl eines Unterrichtsprofils wird durch Bibliothekszuweisungen
nicht erweitert. Die Zuweisung benötigt ein bearbeitbares Szenario und das
jeweilige Werkzeugrecht. `ist` bleibt geschützt.

Links stehen Suche und Bereiche. Rechts werden Name, Eigenschaften mit
SI-Einheit und Herkunft sowie die Schichten bearbeitet. Eine Schicht kann
ein Bibliotheksmaterial referenzieren oder ausdrücklich kopierte eigene
Werte enthalten. Eigene Materialreferenzen enthalten die ausgewählte
Revision (`id@sha256`). Die Vorschau stellt alte und neue wirksame Werte
gegenüber. Gebäudealbedos werden zusätzlich mit dem vom vorhandenen Adapter
gewählten PALM-Albedotyp und dem tatsächlich übergebenen Albedowert angezeigt.

Speichern verlangt eine Begründung und erzeugt eine neue Revision. Erst
**Diese Revision zuweisen** aktiviert eine Flächenzeichnung oder die
Auswahl einer zusammenhängenden Gebäudegruppe. Die Fläche und der Umfang
der Gebäudegruppe werden angezeigt. Eine zwischenzeitlich geänderte
Gebäudegruppe wird beim Schreiben abgewiesen. Die Rückgängig-Funktion des
Szenarios nimmt eine erfolgte Zuweisung zurück.

Ein Bodenprofil ändert die hydraulischen Bodenschichten unter der Fläche,
während der vorhandene Belag erhalten bleibt. Ein Oberflächensatz überträgt
seinen vollständigen Aufbau. Wand und Dach werden getrennt zugewiesen.
Fensteranteil und Transmission stehen im Wand-/Dachprofil. Ein eigenes
Fensterprofil kann als weiterer Vier-Schicht-Aufbau referenziert werden;
alternativ bleibt die ausdrücklich angezeigte Fensteraufbauvorgabe des
PALM-Gebäudetyps wirksam. Bei neuen Bibliotheksprofilen ohne Fensteranteil
bleibt die Typvorgabe erhalten (`fensteranteil_palm_vorgabe`). Für alte
Paketsätze ohne dieses Merkmal gilt weiterhin das bisherige Verhalten.

## Ablage und gemeinsamer Rechenweg

`core/klimacheck_core/materialprofile.py` übersetzt das Datenmodell des
gemeinsamen Materialbestands. Der Revisionsspeicher in
`web/klimacheck_web/materialeditor.py` ergänzt die ausgelieferten Definitionen
um eigene Einträge desselben Modells. Er schreibt unveränderliche JSON-Dateien
unter `gemeinsam/materialien/<Hash der Kennung>/<Revisionshash>.json`.
Schreibvorgänge sind gesperrt und atomar; eine veraltete Elternrevision wird
abgewiesen. Frühere Revisionen bleiben lesbar.

Die normalen Szenariomaßnahmen erhalten `materialbindungen` mit Rolle,
Paketcode und vollständigem eingefrorenem Bestand einschließlich aller
referenzierten Materialien. `szenario.anwenden` prüft die Hashes und bindet
die Definitionen ausschließlich in die Szenariokopie ein. Der PALM-Adapter
liest die entstandenen Paket-Materialsätze. Das gilt auch beim CLI-Fallbau.
Die vorhandene Ablage des Szenarios und der Domain hält Werte und Herkunft
fest; das Bauprotokoll nennt zusätzlich die verwendeten Materialrevisionen.
Alte Materialnamen werden für bestehende Szenarien weiter unterstützt.

API: `GET /api/materialien`, `GET /api/materialien/eintrag`,
`GET /api/materialien/gebaeude`, `POST /api/admin/materialien/vorschau`,
`POST /api/admin/materialien`. Die Zuweisung verwendet den bestehenden
Endpunkt `POST /api/massnahme` mit zusätzlicher `materialauswahl`.

## Prüfung

```bash
PYTHONPATH=core:web .venv/bin/python -m unittest core.tests.test_materialprofile core.tests.test_szenario core.tests.test_paket_materialien core.tests.test_materialwerte_im_code
PYTHONPATH=core:web:web/tests .venv/bin/python -m unittest discover -s web/tests -p test_materialeditor.py
node web/tests/test_materialeditor_ui.js
node web/tests/test_materialeditor_ui.js --browser
```

Die API-Tests laufen regulär über ASGI einschließlich der Middleware.
Falls die Laufumgebung den AnyIO-Threadstart blockiert, kann derselbe Test
mit `KC_TEST_OHNE_THREADS=1` ausgeführt werden. Dann laufen synchrone Handler
im Testprozess; das ist kein Nachweis des regulären Threadbetriebs.
Der optionale Browsertest benötigt Playwright und Chrome/Chromium mit
funktionsfähiger Sandbox. Eine fehlende Browserabnahme wird gesondert
ausgewiesen. Kein Test startet PALM oder verwendet produktive Projekte.

Ausgeführt am 10.12.2026 auf Basiscommit `2069938` mit uncommittierten
Editoränderungen: 42 Kernprüfungen, 12 Editor-/API-Prüfungen mit
`KC_TEST_OHNE_THREADS=1`, JavaScript-Syntax, Editor-DOM-Testdouble und
bestehende Profil-UI-Prüfungen bestanden. Der DOM-Testdouble prüft Öffnen,
Werteübergabe, Speicherung ohne Modelländerung, Bodenprofilzuweisung und
Leseschutz. Er prüft kein Browserlayout. Der reguläre ASGI-Lauf endete hier
im Zeitlimit. Der Browserstart scheiterte mit `setsockopt: Operation not
permitted`; zusätzlich meldete das installierte Playwright einen
`rimraf: callback function required`-Fehler bei der Bereinigung. Diese
beiden regulären Abnahmen bleiben offen.
