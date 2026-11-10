# Modell- und Implementierungsziel

Arbeitsziel vom 10.11.2026. Grundlage sind [ADR 0001](adr/0001-neustart-und-einfrieren-v08.md),
die [Ausbauliste](ausbauliste-physik.md) und die
[vollständige Verfahrenszuordnung](literatur/zuordnung-bausteine.md).
Dieses Dokument beschreibt die beabsichtigte Umsetzung. Es behauptet keinen
bereits lauffähigen oder validierten neuen Kern.
Verbindliche Eingänge, Temperatur-/Wasserspeicher, Randbedingungen,
Windschließung und Modellgrenzen stehen im
[physikalischen Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md).
Die [sechs Stufen](umsetzungsfolge.md) bilden fachliche Abhängigkeiten,
keine globale Freigabekette. Legacy ist eingefroren und wird nur bei konkreter
Übernahme als Referenz benötigt.

## Ergebnis für die Nutzung

KlimaCheck soll für einen Schulhof einen zeitlich bestimmten Ist-Zustand und
Maßnahmen wie Bäume, Beläge oder veränderte Fassaden vergleichen. Es berechnet
Strahlung, Oberflächentemperaturen, Tmrt und ausgewählte Komfortindizes. Alle
Varianten verwenden denselben Wetterantrieb und dokumentierte Parameter.
Das Ergebnis zeigt auch, welche Flächen und Eingaben geprüft, automatisch
ermittelt oder vorläufig gesetzt sind.

Der Kern bleibt als Python-Bibliothek und über eine Kommandozeile nutzbar.
Standortaufbereitung erfolgt über `site/` und QGIS; die Web-Oberfläche nutzt
denselben Kern. Der Standortvertrag in `spec/` ist die gemeinsame Schnittstelle.
Legacy-v0.8 bleibt als historischer Unterrichtsstand eingefroren.

## Konkrete Referenzkette in QGIS

Die Referenz für den Arbeitsablauf ist **SOLWEIG + URock + SpatialTC** in
UMEP-Processing. Das ist eine vorhandene offene Prozesskette:

```mermaid
flowchart LR
  S[Standortgeometrie und Materialien] --> R[SOLWEIG: Strahlung und Tmrt]
  S --> W[URock: diagnostisches Windfeld]
  F[Gemeinsamer Wetterantrieb] --> R
  F --> W
  R --> C[SpatialTC: Komfortkarten]
  W --> C
  F --> C
```

Die Referenzkette wird bedarfsgerecht eingerichtet. Für KlimaChecks erste
Komfort- und Ist-/Plan-Läufe genügt vorgegebener Referenzwind; URock ist eine
optionale Erweiterung. Weder diese vollständige QGIS-Kette noch Installationen
von PALM, TEB und microclimc sind pauschale Entwicklungsvoraussetzungen.

Der direkt geprüfte SpatialTC-Code verarbeitet Tmrt, Fußgängerwind und die
meteorologische Datei. Er enthält PET, UTCI und COMFA; die Handbuchseite ist
bei der Indexauswahl älter als der geprüfte Code. Maßgebend für einen
reproduzierbaren Vergleich sind deshalb Version und Parameter des tatsächlich
ausgeführten Codes. Quellen:
[`umep_processing_source`](literatur/literatur.md#umep_processing_source),
[`umep_spatialtc_manual`](literatur/literatur.md#umep_spatialtc_manual),
[`bernard2023urock`](literatur/literatur.md#bernard2023urock).

SOLWEIG berechnet Strahlung; URock ergänzt diagnostischen Wind aus
Hindernisgeometrie und Referenzwind. URock verwendet empirische Röckle-Zonen
mit anschließender Massenbilanz. Damit setzt die Kette keinen eigenen
LES-/RANS-Löser in KlimaCheck voraus. Der frühere pauschale Ausschluss jedes
räumlichen Windfelds wird als Ausschluss eines eigenen prognostischen
Strömungslösers präzisiert. Das importierte diagnostische Feld ist eine
ausdrückliche Ausbauoption von A5/LU3/M4.

## Physikalische Bausteine des neuen Kerns

| Bereich | Implementierungsziel | Konkrete Vorlage und Entscheidung |
| --- | --- | --- |
| Antrieb | Ein Objekt mit Zeitintervall, Ort, Druck, Temperatur, Feuchte, Strahlung, Niederschlag und Wind samt Bezugshöhe. | EPW-Formatdokumentation und SOLWEIG-Antrieb. Gemessene Strahlung bevorzugen; synthetischen Wettertag vollständig und als Szenario deklarieren. |
| Geometrie | Variable metrische Raster, exponierte Flächen, genaue Strahl-/Voxelwege und wiederverwendbare Sichtbeziehungen. | DDA nach Amanatides/Woo; analytische Fälle und unmittelbare Benchmarks für 100 × 100 m sowie 300 × 200 m bei 1 m Auflösung. Cache-Abhängigkeiten für Material, Vegetation und Geometrie unterscheiden. |
| Strahlung | Gemeinsame Strahlungsfelder mit empfängerabhängigen Flüssen für Boden, Fassaden und Personen; dynamische Rückkopplung der Oberflächentemperaturen. | PALM-RTM/USM als Vorlage; SOLWEIG für Richtungsstrahlung/Tmrt. Flächennormalen, Absorption und Körperprojektion gesondert behandeln; gemeinsame Strahlung ist keine Gleichsetzung der Empfängerflüsse. |
| Vegetation | Kronenansatz, LAD/Blattfläche und Extinktion für Bestand/Maßnahmen; niedrige Vegetation dem Materialmodell zuordnen. | PALM-Vegetation und SOLWEIG-Kronendarstellung. Zusätzliches Clumping getrennt von effektiver LAD; niedrige Vegetation benötigt keine zusätzliche Kronenvolumengeometrie. |
| Boden und Gebäude | Gemeinsamer impliziter 1D-Schichtlöser und nichtlineare Oberflächenbilanz. | microclimc-Thomas-Solver als Numerikvorlage; PALM-LSM/USM und SLUrb für Bilanz und Parameterstruktur. Kein Ersatz der 1D-Leitung durch die empirische SOLWEIG-Oberflächentemperatur. |
| Horizontale Konvektion | Bulk-Austausch mit Rauigkeit und Stabilität. | Vollständige TEB-Austauschkette mit MASC95 als z0h-Option; Kanda als Vergleichsvariante. Meteorologische Eingänge, virtuelle Referenzhöhen, Feuchteauftriebsnäherung und Schwachwindregularisierung gemäß Zustandsvertrag; MASC95 allein ist kein Konvektionslöser. |
| Fassadenkonvektion | Eigener Flächentyp mit Temperatur-/Wind-/Rauigkeitsbezug. | DOE-2-Zweig des festgelegten PALM-SLUrb-Codes; Grundvariante mit vorgegebener Hintergrund-Ta und ungeschützter Referenzanströmung statt prognostischer Schluchtluft/-strömung. PALM-USM/Krayenhoff-Voogt als Vergleich. |
| Materialien | Ein versionierter Katalog mit Schichten, λ, volumetrischer Wärmekapazität, optischen Werten, niedriger Vegetation und Herkunft. | PALM-LSM-/SLUrb-Tabellen und SLUM als Quellen; lokale Überschreibungen erhalten. |
| Wasser | Eigener prüfbarer Baustein für Speicher, Zufluss, Abfluss und begrenzte Verdunstung. | PALM-LSM, SUEWS und ISBA; FAO-56 als definierter Referenzgrasfall. Konvektion und Wasserhaushalt getrennt entwickeln, anschließend dynamisch koppeln. |
| Dynamischer Kern | Gemeinsame Zeitachse/Zeitschritte, Anfangszustände, Temperatur-Rückkopplung, nichtlineare Iteration und Energie-/Wasserabschluss. | Die Komponenten liefern Zustands-/Flussverträge. Der Kern aktualisiert langwellige Emission, Konvektion und Verdunstung mit den iterierten Temperaturen und akzeptiert einen Schritt erst nach numerischen Konvergenzkriterien. |
| Luft | Zunächst meteorologische Hintergrund-Ta; optionale lokale Luftbilanz als eigene Modellvariante. | PALM-SLUrb/TEB liefern verfügbare Kronenraum- und Austauschverfahren. Vor Aktivierung Volumen, Mischungshöhe, Austausch, Randwerte und Advektion festlegen. |
| Wind | Vorgegebener Referenzwind bzw. Profilvariante für die Grundanwendung; diagnostische Raster optional. | URock ist ein ergänzender Referenz-/Importweg, keine Voraussetzung. Kein eigener prognostischer LES-/RANS-Löser. |
| Mensch | Tmrt, PET und UTCI mit expliziten Personen-, Feuchte- und Windannahmen, technisch früh anschließbar. | SOLWEIG/SpatialTC und pythermalcomfort; unabhängige UTCI-Testdaten. Referenzwind genügt. COMFA bleibt Vergleichsoption. |

Die Codes und Primärbeschreibungen sind in
[codefundstellen.md](literatur/codefundstellen.md) und für jede Kennung in der
[Bausteinzuordnung](literatur/zuordnung-bausteine.md) verlinkt. PALM-USM und
PALM-SLUrb sind unterschiedliche Modelle innerhalb von PALM. Einzelne
Bausteine werden samt Eingaben betrachtet; die LES-Umgebung von PALM muss
dafür nicht Bestandteil des neuen Kerns werden.

## Gemeinsame Daten und Schnittstellen

- Das Standortpaket nennt Raster, CRS, Gelände-/Gebäudehöhen, Kronengeometrie,
  Bodencode und Katalogversion. Provenienz bleibt je Eigenschaft erhalten.
- Der Wetterlauf nennt Datum, Zeitzone, Intervallkonvention, Quellstation und
  Bezugshöhen. Stündliche Strahlungsenergie wird korrekt in den benötigten
  mittleren Fluss umgerechnet. Fehlwerte werden nicht als Messungen behandelt.
- Ein optionales Windpaket enthält Zeit/Referenzrichtung, Gitter, Auswertehöhe,
  Windgröße und Quelle/Version. Verschiedene Höhen werden nicht durch einen
  stillen Standardwert ersetzt. Es ist eine zusätzliche Eingabe an den Kern,
  kein Import von `site/` in `core/`.
- PET nutzt den gewählten Fußgängerwind. UTCI verlangt den definierten
  10-m-Windbezug. Eine aus URock umgerechnete lokale Ersatzgröße braucht einen
  benannten Umrechnungsmodus und bleibt von gemessenem Referenzwind unterscheidbar.
- Jeder Lauf speichert Variante, Softwarestände, Parameter, Wetter-/Datenherkunft,
  Anfangszustände und Ergebniszeiten. Geometrie und Strahlungsdaten dürfen nur
  bei passenden Szenario- und Parametern wiederverwendet werden.
- Wettereinlesen, physikalische Initialisierung und Auswertegeometrie sind
  getrennte Aufgaben. `forcing` verwaltet keine Boden-/Wasserzustände und
  legt keine Personenpositionen oder Auswertehöhen fest.

## Dynamische Kopplung

Die Grundvariante verwendet prognostische Schichttemperaturen und eine
speicherlose äußere Grenzfläche. Deren Bilanz lautet `0 = R_n - H - LE - G`;
die Wärmekapazität der obersten Schicht wird einmal in ihrer Schichtgleichung
geführt. Boden-Tiefentemperatur und Gebäude-Innenrand sind deklarierte
Randbedingungen. `T_leaf = T_air` bleibt auch im dynamischen Lauf eine
ausdrückliche Näherung; die Kronen-Nettoenergie erhält eine Randreservoirbuchung.
Film-/Bodenwasserspeicher, verdunstende Flächen und Entnahmen sind im
[Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md) definiert.

Ein gemeinsamer konfigurierbarer Zeitschritt führt Strahlung, Leitung,
Konvektion und Verdunstung zusammen. Aus den Anfangsprofilen und dem
Wasservorrat werden Versuchszustände berechnet; ihre Oberflächentemperaturen
ändern die langwellige Emission und die zustandsabhängigen Austauschflüsse.
Die Kopplung iteriert bis zu festgelegten Temperatur-, Energie- und
Wasserresiduen. Absolute/relative Toleranzen, Skalierung und maximale
Iterationszahl sind Teil der Laufkonfiguration. Wasser wird in Iterationen
nicht mehrfach vom akzeptierten Anfangszustand abgezogen. Erst ein numerisch
akzeptierter Schritt wird übernommen. Zeitschrittverfeinerung,
Anfangszustandssensitivität und geschlossene Bilanzfälle prüfen die Kopplung.

Das dynamische Gebiet ist von eingelesenem Geometriekontext und
Strahlungsreichweite getrennt. Außenobjekte erhalten thermische Randwerte.
Sichtfaktoren bleiben bei Temperaturwechsel erhalten; LW-Quellen und aktuelle
Flüsse werden neu gerechnet. Die Grundvariante prognostiziert kein lokales
Lufttemperatur-/Feuchtefeld und keine geänderte Ventilation durch Maßnahmen.
Diese Einschränkungen begleiten auch PET-/UTCI-Szenarioergebnisse.

## Umsetzung, Integration und Bewertung

1. **Datenvertrag und Minimalstandort:** kleine definierte Prüfpakete,
   meteorologischen Antrieb und realen Export mit vorhandenen Importern aufbauen.
   CityGML-Refactoring unabhängig behandeln; Fremdmodelle nur nach Bedarf.
2. **Geometrie, Vegetation und Strahlung:** Komponentenprüfungen und die beiden
   frühen Benchmarks; technischer Ist-/Plan-Lauf mit deklarierten Zuständen.
3. **Oberflächenphysik:** Materialien einschließlich niedriger Vegetation,
   Leitung, Konvektion und Wasser als getrennt prüfbare Komponenten umsetzen.
4. **Dynamischer Kern:** gemeinsame Zeitintegration und Rückkopplungen wie
   oben beschrieben implementieren und numerisch prüfen.
5. **Ist-/Plan-Anwendung:** technische Integration durch gekoppelte Simulation
   ersetzen; Komfort mit Referenzwind, Szenariovergleich und Laufzeit prüfen.
   Szenarioverwaltung/Gruppenisolation kann parallel zu frühen Stufen entstehen.
6. **Empirische Validierung und Erweiterungen:** vollständige Tmrt-Prognose
   gegen Göteborg und gekoppelte Bodenphysik gegen passende DWD-Fälle prüfen.
   Cabauw/Urban-PLUMBER nur bei geeignetem Flächenbezug, sonst als begrenzte
   Parameterisierungsprüfung. Zusätzliche Komplexität nach ihrem Bedarf ergänzen.

Die numerischen Grenzwerte in [ROADMAP](../ROADMAP.md) sind Zielvorschläge,
keine nachgewiesene Genauigkeit. Messvergleiche berichten mindestens Zeitraum,
Fallzahl, Bias, Fehlerbetrag und relevante Tag-/Nacht- oder Schattenklassen.
Ein Modellvergleich gegen SOLWEIG oder ENVI-met ergänzt die Prüfung;
unabhängige Messungen werden dadurch nicht ersetzt.

Komponententests und reproduzierbare Benchmarks erzeugen gemeinsame
automatische Prüfberichte. Ein technischer Fehler oder eine fehlerhafte
Energiebilanz verhindert die Freigabe der betroffenen Rechnung; numerische
Restfehler werden gegen definierte Toleranzen bewertet. Ein verfehlter
empirischer Gütewert begrenzt den belastbaren Anwendungs-/Aussagebereich,
stoppt aber keine unabhängigen Entwicklungsarbeiten. Eine Freigabe wird
deshalb für die jeweilige Komponente, Rechnung und Aussage beurteilt.
