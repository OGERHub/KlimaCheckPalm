# Material- und Profileditor

Auftrag und Freigabe: 10.12.2026, ergänzt um System-/Nutzertrennung und Arbeitsfassungen
am 11.12.2026, siehe `DECISIONS.md`.

Der Editor im Modellbau verwendet den gemeinsamen Materialbestand. Die Systembasis
kommt aus der ausgelieferten Materialdatenbank, dem Belagkatalog und dem unveränderten
Standortpaket. Nutzerfassungen liegen unter `KC_DATEN/gemeinsam/materialien/`. Einträge behalten
das Datenmodell der Materialdatenbank: Eigenschaften mit Wert, Einheit,
Status und Herkunft, Schichten mit Materialreferenzen. Systemeinträge sind
Vorlagen. Ihre Bearbeitung speichert eine Nutzerfassung unter derselben stabilen ID;
diese gewinnt vollständig vor der Systemdefinition. Namen sind keine Referenzen.
Eine ausdrücklich neue Kopie erhält eine eigene `eigen:<UUID>`-ID.

Die Originaldatenbank bleibt auch für Admins im Webeditor schreibgeschützt. Systemkorrekturen
sind eine gesonderte Adminpflege im versionierten Bestand, mit Begründung und Quellenbeleg
oder dokumentiertem Fehler. Nutzer können einen Korrekturhinweis melden; er verändert keine
Systemwerte automatisch. Dieser Eingriff ergänzt kein Ticketsystem.

Speichern einer Nutzerfassung verändert keine Modellzuweisung. Die
Übernahme erfolgt ausdrücklich in einem bearbeitbaren Szenario. Jede
Zuweisung hält den vollständigen gewählten Definitionsstand einschließlich
referenzierter Materialien im Szenario fest. Neue Arbeitsstände werden dort ohne
Material-Revisionshash gespeichert. Beim Auflösen für Vorschau und Fallbau prüft der Kern
die Definition und bildet eine Prüfsumme; dauerhaft gehört sie zum eingefrorenen
Simulationsfall, nicht zu jedem Bearbeitungsschritt der Bibliothek. Der Kern
übersetzt diesen Stand in Paket-Materialsätze; Web und CLI verwenden
denselben Weg. Das Standortpaket wird nicht überschrieben.

Die Oberfläche zeigt Eingabewerte, Herkunft, Änderungen, Verwendungen und
die tatsächliche PALM-Umsetzung. Unvollständige Definitionen können als
Entwurf gespeichert, aber nicht zugewiesen werden. Für den bestehenden
Adapter gelten acht Bodenschichten und vier Wand-/Dachschichten; andere
Schichtzahlen oder abweichende Bodentiefen werden nicht still reduziert.

Gebäude werden über die bestehenden Szenariomaßnahmen bearbeitet. Die
Auswahl benennt die über Zellkanten zusammenhängende Gebäudegruppe und deren Umfang.
Grundflächen werden mit den vorhandenen Neubau- und Abrisswerkzeugen
gezeichnet. Die Importbasis und bereits gebaute Fälle bleiben unverändert.

## Bedienung

**Modellbau → Materialien, Profile und Gebäude** öffnet die gemeinsame
Bibliothek. Lesen ist mit dem bestehenden Projektzugang möglich; eigene
Nutzerfassungen bearbeiten Admins sowie Nutzer mit dem Profilrecht
**Eigene Materialien und Profile bearbeiten**. Die Freigabe steht unter
**Administration → Profile → Rechte**. Zusätzlich gelten die Projekt- und
Szenariofreigaben; Beobachter und reine Lesezugänge schreiben nicht.
Das neue Recht erlaubt auch die Zuweisung eigener Bibliotheksprofile. Ohne dieses Recht
bleibt die eingeschränkte Materialauswahl verbindlich. Die Zuweisung benötigt weiterhin
ein bearbeitbares Szenario und das
jeweilige Werkzeugrecht. Modellzuweisungen im `ist` sind nicht möglich.
Bibliotheksänderungen sind für Admins auch bei ausgewähltem Ist erlaubt;
für eine entsprechend berechtigte Projektleitung ebenso, wenn ihre höchste
Stufe nicht Einfach ist (Nachtrag creu 26.12.2026). Die Nutzerbibliothek ist
gemeinsam für die Installation, vorhandene Modellzuweisungen bleiben eingefroren.

Links stehen Suche, Bereiche und die Ansichten **Aktuelle Materialien**, **Systemvorlagen**
und **Eigene Materialien und Anpassungen**. Systemvorlagen sind schreibgeschützt.
**Eigene Anpassung erstellen / bearbeiten** öffnet die wirksame Fassung.
Der Eintrag nennt **Systemvorlage**, **Eigene Anpassung** oder **Eigenes Material**;
**Grundlage: …** und **Deine Änderungen gegenüber der Vorlage** erklären geänderte Werte,
ohne sie als Fehler zu markieren. Die ID steht in den technischen Details; gleichnamige
Einträge unterschiedlicher ID erhalten einen Zusatz in der Liste.
Rechts werden Name, Eigenschaften mit
SI-Einheit und Herkunft sowie die Schichten bearbeitet. Eine Schicht kann
ein Bibliotheksmaterial referenzieren oder ausdrücklich kopierte eigene
Werte enthalten. Neue Bibliotheksreferenzen verwenden stabile IDs und lösen die aktuelle
Nutzerfassung auf. Alte explizite Hashreferenzen (`id@sha256`) bleiben lesbar.
Die Vorschau stellt alte und neue wirksame Werte
gegenüber. Gebäudealbedos werden zusätzlich mit dem vom vorhandenen Adapter
gewählten PALM-Albedotyp und dem tatsächlich übergebenen Albedowert angezeigt.

Speichern verlangt eine Begründung und ersetzt die aktuelle Arbeitsfassung.
Ein Bearbeitungszähler schützt gegen veraltete Browserstände; es entsteht keine
Hashhistorie je Speichervorgang. **Auf Systemvorlage zurücksetzen** deaktiviert die
Anpassung; der Zähler wird weitergeführt, damit veraltete Browser sie nicht wiederherstellen.
Bereits zugewiesene Materialstände bleiben erhalten. Erst
**Diese Fassung zuweisen** aktiviert eine Flächenzeichnung oder die
Auswahl einer zusammenhängenden Gebäudegruppe. Die Fläche und der Umfang
der Gebäudegruppe werden angezeigt. Eine zwischenzeitlich geänderte
Gebäudegruppe wird beim Schreiben abgewiesen. Die Rückgängig-Funktion des
Szenarios nimmt eine erfolgte Zuweisung zurück.

Ein Bodenprofil ändert die hydraulischen Bodenschichten unter der Fläche,
während der vorhandene Belag erhalten bleibt. Ein Oberflächensatz überträgt
seinen vollständigen Aufbau. Wand und Dach werden getrennt zugewiesen.
Eigene Oberflächen erscheinen zusätzlich im Werkzeug **Maßnahmen → Belag** (und Abriss) in der Gruppe
**Eigene Materialien**, je Kennung einmal mit dem zuletzt gespeicherten Stand. Nichts wird still ausgeblendet
(DECISIONS 13.12.): `GET /api/materialien/belaege` antwortet mit `{eintraege, voraussetzung}`. Jeder Eintrag trägt
`zuweisbar` und `befunde`; nicht zuweisbare stehen ausgegraut mit Grund in der Gruppe, darunter der Hinweis,
dass sie unter „Materialien, Profile und Gebäude“ behoben werden. `voraussetzung` nennt, was dem Zugang fehlt
(`ist`, `projekt`, `szenario`, `recht_szenarien`, `werkzeug`, `recht_materialien` für das Bibliotheksrecht
`materialien_bearbeiten` oder ein Profil ohne Materialauswahl); die Oberfläche zeigt den Grund. Die
Materialauswahl eines Profils schränkt nur System- und Modelloberflächen ein. Die Wahl geht wie aus dem
Materialeditor als `materialauswahl` an `POST /api/massnahme` und wird nach dem Binden erneut geprüft.

Pflichtangaben eines zuweisbaren Belags: Art (Pflaster, Vegetation, Wasser), der passende PALM-Typ und außer
bei Wasser der PALM-Bodentyp, dazu entweder ein Bodenprofil oder 8 Schichten in den PALM-Bodentiefen. Der
Bodentyp ist bei Pflaster und Vegetation mit der Katalogannahme vorbelegt (`unterbau_belag`, soil_type 2) und
als Annahme gekennzeichnet; ein Bodenprofil ersetzt ihn nicht, weil PALM ihn an jeder Belags- und
Vegetationszelle verlangt. Als Bodenprofil taugen eigene Profile mit 8 Schichten und einzelne Bodenstoffe mit
vollständiger Hydraulik (gleichförmige Säule, Annahme laut DECISIONS 13.12.). `GET /api/materialien` liefert je
Bodenprofil `als_bodenprofil` (leer oder Befund); die Auswahl im Editor zeigt nicht verwendbare ausgegraut mit
Grund. Nach Prüfung und Speichern meldet der Editor „Im Modell verwendbar: ja“ oder „nein, es fehlt: …“ und nennt
den Bezug: gespeicherter Stand oder aktuelle, noch nicht gespeicherte Eingaben.

Bedienzustand im Editor (DECISIONS 13.12.): `GET /api/materialien` liefert neben `schreiben` den Grund einer Sperre
(`schreibgrund`: `recht`, `ist`, `projekt`, `szenario`; leer, wenn schreibbar). Jeder gesperrte Schreibknopf zeigt
den Grund sichtbar daneben (`aria-describedby`), die Systemansicht ihren eigenen Grund; Zuweisen und
Gebäudeänderung nennen das fehlende bearbeitbare Szenario. Eine Zeile über dem Formular zeigt „Gespeichert“,
„Nicht gespeichert: Eingaben geändert“ oder „Nicht gespeichert: neues Material“. Befunde der Prüfung und abgelehntes
Speichern (Begründung fehlt, Fehlercode des Servers in `message.params.reason`) stehen rot am betroffenen Feld
(`aria-invalid`, Meldung per `aria-describedby`); Befunde ohne eigenes Feld (Schichten, Hydraulik) am Bodenprofil
oder am Schichtaufbau.
Fensteranteil und Transmission stehen im Wand-/Dachprofil. Ein eigenes
Fensterprofil kann als weiterer Vier-Schicht-Aufbau referenziert werden;
alternativ bleibt die ausdrücklich angezeigte Fensteraufbauvorgabe des
PALM-Gebäudetyps wirksam. Bei neuen Bibliotheksprofilen ohne Fensteranteil
bleibt die Typvorgabe erhalten (`fensteranteil_palm_vorgabe`). Für alte
Paketsätze ohne dieses Merkmal gilt weiterhin das bisherige Verhalten.

## Ablage und gemeinsamer Rechenweg

`core/klimacheck_core/materialprofile.py` übersetzt das Datenmodell des
gemeinsamen Materialbestands. Der Nutzerspeicher in
`web/klimacheck_web/materialeditor.py` ergänzt die ausgelieferten Definitionen
um eigene Einträge desselben Modells. Er ersetzt atomar die Datei
`gemeinsam/materialien/<Hash der Kennung>/entwurf.json`. Der Ordnerhash bildet nur
die stabile ID ab und ist kein Material-Revisionshash. Die Datei enthält Eintrag,
Bearbeitungszähler, Zeit, Autor, Begründung und den Rücknahmestatus, keinen eingefrorenen
Bestand oder Revisionshash. Schreibvorgänge sind gesperrt; ein veralteter Zähler wird
abgewiesen. Bestehende `<Revisionshash>.json` bleiben unverändert und lesbar.

Die normalen Szenariomaßnahmen erhalten `materialbindungen` mit Rolle,
Paketcode und vollständigem eingefrorenem Bestand einschließlich aller
referenzierten Materialien. `szenario.anwenden` prüft vorhandene Hashes; neue, ausdrücklich
als Arbeitsfassung markierte Zuweisungen erhalten beim Auflösen eine Prüfsumme. Es bindet
die Definitionen ausschließlich in die Szenariokopie ein. Der PALM-Adapter
liest die entstandenen Paket-Materialsätze. Das gilt auch beim CLI-Fallbau.
Die vorhandene Ablage des Szenarios und der Domain hält Werte und Herkunft
fest; das Bauprotokoll nennt zusätzlich die verwendeten Materialrevisionen.
Alte Materialnamen werden für bestehende Szenarien weiter unterstützt.

API: `GET /api/materialien`, `GET /api/materialien/eintrag`, `GET /api/materialien/belaege`,
`GET /api/materialien/gebaeude`, `POST /api/materialien/vorschau`,
`POST /api/materialien`. Die alten Adminpfade bleiben geschützt als kompatible Aliase.
Die Zuweisung verwendet den bestehenden
Endpunkt `POST /api/massnahme` mit zusätzlicher `materialauswahl`. Die Leseendpunkte
akzeptieren `komponente=wirksam|system|nutzer`; `zuruecksetzen=true` am Schreibendpunkt
verlangt ebenfalls Begründung und den aktuellen Bearbeitungsstand.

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

Ausgeführt am 10.12.2026 auf Basiscommit `c69a3f5` mit uncommittierten
Editoränderungen: 42 Kernprüfungen, 12 Editor-/API-Prüfungen mit
`KC_TEST_OHNE_THREADS=1`, JavaScript-Syntax, Editor-DOM-Testdouble und
bestehende Profil-UI-Prüfungen bestanden. Der DOM-Testdouble prüft Öffnen,
Werteübergabe, Speicherung ohne Modelländerung, Bodenprofilzuweisung und
Leseschutz. Er prüft kein Browserlayout. Der reguläre ASGI-Lauf endete hier
im Zeitlimit. Der Browserstart scheiterte mit `setsockopt: Operation not
permitted`; zusätzlich meldete das installierte Playwright einen
`rimraf: callback function required`-Fehler bei der Bereinigung. Diese
beiden regulären Abnahmen bleiben offen.
