# Vorgelagertes Fallrezept, Version 1

`<fall>_rezept.json` ist die verbindliche Eingabe des Fallbaus. Es liegt vor dem
Lesen der Modellgeometrie und vor dem Schreiben von PALM-Eingaben vor. Das spätere
`<fall>_fall.json` dokumentiert abgeleitete Größen und verweist auf das Rezept.
`projekt.json` plant weiterhin Varianten × Klima × Rechenprofile; jeder daraus
vorbereitete Batchfall erhält dasselbe Fallrezept wie ein Web-Einzelfall.

Der Vertrag wird in `core/klimacheck_core/fallrezept.py` geprüft. Alle Felder der
folgenden Abschnitte sind ausdrücklich vorhanden, einschließlich `null` für
eine nicht gewählte Alternative oder eine benannte automatische Ableitung.
Unbekannte Felder, falsche Typen, ungültige Kombinationen und Versionen werden
vor dem Bau zurückgewiesen.

| Abschnitt | Inhalt |
| --- | --- |
| `version`, `fall`, `jobs` | Vertragsversion, Fallkennung, Jobwurzel |
| `projekt` | Projektkennung, Domain/Basismodell, Szenarioname |
| `eingaben` | Paket oder Legacy-Static, eingefrorenes Szenario, ideales Wetter oder Messreihe |
| `rechnung` | Sämtliche bisherigen Fallbauparameter mit aufgelösten Vorgaben |
| `ausgabe` | ausdrücklich gewähltes Ausgabeprofil `standard-v1` der bisherigen Vorlagen |
| `ausfuehrung` | PALM-Arbeitsordner, palmrun und dessen Optionen, pmeteo-Umgebung; `null` bei reinem CLI-Fallbau ohne Startkonfiguration |
| `laufkennzeichnung` | Domain, Zweck, Tags und deren Herkunft |
| `notizen` | zusätzliche Textmetadaten, keine Überschreibung von Rechenparametern |
| `pruefsummen` | SHA-256 der verwendeten Eingabedateien, einschließlich Abwesenheit optionaler Paketdateien |

Die Rechenvorgaben stehen ausschließlich in `fallrezept.VORGABEN`. Zeitangaben
sind Ortszeit mit ausdrücklichem UTC-Versatz. Räumliche Werte sind Meter,
Pufferfaktoren ausdrücklich Vielfache von h_max. `hmax=null` heißt Maximum aus
der gewählten Szene; bei Web/Projektvorbereitung wird der standortweite Anker
vorab eingetragen. `sonne_ab=null` verwendet `von`/`bis`, sonst wird das konkrete
Fenster erst aus Datum und Lage berechnet. `wasser_temperatur=null` übernimmt
die vorhandene Wetter-/Messreihenregel; erforderliche fehlende Werte bleiben
ein Fehler. `wind_min` dokumentiert eine bereits vorab angewandte
Messreihenaufbereitung, keine zweite Windanhebung im Fallbauer.

JSON-Eingaben werden vor dem Bau neben dem Rezept eingefroren. Basisraster
werden nicht kopiert oder in das Code-Repository aufgenommen: ihre Dateien
werden blockweise gehasht, nicht als Modellfelder geladen. Änderungen oder neu
hinzugekommene optionale Eingaben sperren den betroffenen neuen Bau. Eine
Prüfsumme ersetzt keine Quellen-/Lizenzdokumentation und keine Modellvalidierung.

Ein bereits vorhandenes eingefrorenes Rezept oder eine Eingabekopie wird nicht
mit anderem Inhalt überschrieben. Neue Web-/Batchbefehle binden zusätzlich den
Rezepthash. Ein geändertes Rezept verlangt eine neue Vorbereitung. Altfälle und
alte Startskripte werden nicht umgeschrieben; alte CLI-Argumente sind weiterhin
ein Eingang, der vor dem Bau in den gemeinsamen Vertrag übersetzt wird.

Aufrufe und Beispiele: [Werkzeuge](../docs/werkzeuge.md#vorgelagertes-fallrezept).

In der Weboberfläche: **Rechnen → Fallrezept erstellen und prüfen**. Das Rezept
wird angezeigt und als JSON zum Herunterladen angeboten; PALM-Eingabedateien
entstehen erst mit **Nur Eingaben bauen** oder **Mit diesem Rezept starten**.
Beide Aktionen verwenden ausschließlich das ausgewählte Rezept samt Hash.
Änderungen oben im Formular erfordern ein neues Rezept. Das Dropdown enthält
auch frühere Pläne desselben Projekts; gebaute Fälle haben zusätzlich einen
Rezeptknopf in der Simulationstabelle. Altfälle ohne Rezept werden nicht
nachträglich rekonstruiert. Projekt- und Unterrichtsrechte gelten auf allen Wegen.
Batchrezepte sind hier lesbar; ihr Bau/Start bleibt im Batch. Gleichzeitige
Web-Bauaufträge für denselben Fall werden durch eine Dateisperre zurückgewiesen.
