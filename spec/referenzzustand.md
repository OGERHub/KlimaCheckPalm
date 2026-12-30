# Referenzzustand 0.2

Stand 18.11.2026. Vertrag für HG-O01/O02. Ein Referenzzustand ist ein
unveränderlicher, mit Prüfsumme identifizierter Eingabestand; kein neuer Solver.
Die erste Implementierungsstufe friert den **Standort nach Maßnahmen** ein.
Ein vollständiger thermischer/meteorologischer Laufzustand wird dadurch noch
nicht behauptet. Der [Standortvertrag](standortpaket.md) beschreibt das
Eingabeformat. Die aktuelle Modellphysik steht in [SCIENCE](../SCIENCE.md).
Der [frühere Zustandsentwurf](physikalischer-zustandsvertrag.md) dokumentiert
die ursprüngliche Planung.

Version 0.2 speichert Prüfstatus, Grenzen und Materialursprung als
sprachunabhängige Codes. Die kanonische Darstellung und der SHA-256-Wert ändern
sich gegenüber 0.1. Prüfsummen sind innerhalb derselben Version vergleichbar.
[Fallbau-Prüfbogen](../docs/i18n/sprachmodul-2b-fallbau.md#e-modellexport-referenzzustand-referenzzustandpy)

## Inhalt und Bedeutung

| Bereich | Repräsentation | Bedeutung und offene Angaben |
| --- | --- | --- |
| Identität | Versionskennung und SHA-256 über kanonische Metadaten und Rasterhashes | Gleicher Inhalt ergibt gleiche Kennung; keine Uhrzeit als Bestandteil der fachlichen Identität. |
| Standort | Alle Felder der vorhandenen Standort-Datenklasse | Kein Geometrieverlust durch einen zweiten, verkürzten Standorttyp. Arrays bleiben in Kartenorientierung: Zeile 0 Norden, letzte Zeile Süden. |
| Raumbezug | EPSG, x0/y0, Zellgröße, Drehung, geografische Lage | x0/y0 und Baumpositionen in Metern im Paket-CRS; Transformationen wie im bestehenden Standortmodul. Höhen der Gebäude/Vegetation über Grund, Gelände getrennt. Fehlendes Gelände bleibt fehlend, keine still eingeführte Meereshöhe. |
| Raster | Form, Datentyp, Einheit, Inhalt und SHA-256 | Unveränderliche Momentaufnahme; spätere Änderungen des Ursprungsarrays beeinflussen sie nicht. Fließkommawerte endlich, Form wie bestehender Standortvertrag. Keine neue 3D-Voxelkopie allein zum Einfrieren. |
| Katalog und Materialbestand | Eingesetzte Definitionen, Versions-/Inhaltshashes und explizite Herkunft | Katalogcode, Paketcode und Modelltyp werden nicht gleichgesetzt. Die neue Datenbank liefert Modellvorgaben/Quellverweise, aber ersetzt nicht ungeprüft Paketwerte. |
| Maßnahmen | Liste in Ausführungsreihenfolge und bestehender Maßnahmenbericht | Auflösung durch vorhandenes `szenario.anwenden`; gleiche Koordinaten- und Auswahlregeln. |
| Materialien | Benutzte Katalog-/Paketsätze und Verweise auf gemeinsame Definitionen | Paketquellen und unbekannte Eigenschaften ausdrücklich erhalten. Nicht jedes Originalfeld wird zu einer gemeinsamen Stoffeigenschaft erklärt. |
| Pflanzen | Parameterbäume, PALM-Vorlagen und Zellvegetation getrennt | Parametrische Vorlage ist keine gespeicherte Voxelkrone. Gattung/Projekt-/Maßnahmenwerte nach vorhandener Vorrangregel; nicht auflösbare Varianten bleiben offen. |
| Antrieb / Initialisierung / Auswertung | Getrennte optionale Blöcke | Fehlende Blöcke als offen ausweisen. Übergebene Originalkonfigurationen werden eingefroren; deren bloße Anwesenheit ist kein Nachweis physikalischer Vollständigkeit oder einheitlicher Einheiten. |

## Zu erhaltende Vorrangregeln

1. Maßnahmen werden in ihrer vorhandenen Reihenfolge angewendet. Ungültige
   Angaben führen zum bestehenden Fehler; keine Auslassung wegen eines Profils.
2. Katalogmaterialien und Paketmaterialien behalten getrennte Codes. Der
   Standortprüfer meldet Überschneidungen; keine automatische Umnummerierung.
3. Im bestehenden PALM-Treiber werden zunächst Katalogtypen, dann Paket-
   Parameterfelder, dann explizite Katalog-Parameterwerte und schließlich
   Pakettyp-Überschreibungen verarbeitet. Diese konkrete Reihenfolge wird
   wiederverwendet; die allgemeine Formulierung „Paket hat immer Vorrang“ genügt
   nicht für einen Nachweis gleicher Parameterfelder.
4. Gebäudebegrünung überschreibt die betroffenen Flächenanteile nach der
   bestehenden Regel. Ein Dachaufbau bleibt von seiner Begrünung unterscheidbar.
5. PALM-Baumwerte: Maßnahme vor Projekt-Baumbibliothek vor palm_csd-Vorgabe.
   Parametrisierung und erzeugte LAD/BAD-Felder bleiben getrennte Nachweise.
6. Die Fallstufe ergänzt Puffer/Umgebung und kann Rauigkeit sowie
   Wassertemperatur anpassen. Das gehört nicht still in den Standortzustand.

Codebelege: szenario.anwenden, standort.standortbefunde,
palm_treiber.parameterfelder, palm_baum.aufgeloest und fall_bauen.paket_static.
[Maßnahmen](../core/klimacheck_core/szenario.py) ·
[Standortprüfung](../core/klimacheck_core/standort.py) ·
[Treiber](../core/klimacheck_core/palm_treiber.py) ·
[Baumauflösung](../core/klimacheck_core/palm_baum.py) ·
[Fallbau](../validation/palm/les_tag/fall_bauen.py).

## API und Prüfumfang

Die Funktion `aufloesen(standort, katalog, materialdatenbank, ...)` liegt
im Modul [referenzzustand.py](../core/klimacheck_core/referenzzustand.py). Die Datenbank wird
als gelesener Datenbestand übergeben, nicht als automatisch ausgewählte externe
Datei. Es dürfen keine Simulationen oder externen Installationsimporte beim
Auflösen gestartet werden.

Der Rückgabewert stellt Metadaten, Raster und eine unabhängige Kopie des
eingefrorenen Standortes bereit. Der Paralleladapter verwendet die bestehende
PALM-Übersetzung. Der Bestandspfad wird nicht auf den neuen Resolver umgestellt.
Das ist zunächst ein Nachweis verlustfreien Transports und bestehender
Vorrangregeln, keine unabhängige Nachimplementierung von PALM.

Abnahme O02: synthetische Prüffälle für Immutabilität, vollständigen
Standorttransport, Drehung/Nord-Süd-Bezug, Änderungen der Kennung bei geänderten
Eingaben, gemeinsame Materialzuordnung und ungelöste Laufblöcke.

Abnahme O03: alle erzeugten Feldnamen, Formen, Masken und Werte vergleichen;
keine bloßen Mittelwertvergleiche. Standardmäßig exakte Gleichheit, tolerierte
Unterschiede nur als explizite Vergleichseinstellung. Beide Adapteraufrufe
arbeiten auf derselben Stufe mit gleichem dz und gleicher Konfiguration.

Ein realer Static Driver kann zusätzliche Puffer, Rundung und Fallanpassungen
enthalten. Ohne rekonstruierte Zuordnung keine Gleichheit behaupten. Festhalten:
Fallkennung, Konfigurationsstand, geprüfte Felder, ausgeschlossene Felder und
Grund jedes Ausschlusses. Quellen-/Codeversionen des aktuell installierten
Generators sind getrennt von archivierten Laufständen.
