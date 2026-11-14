# ROADMAP – Vorgehensweise

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](docs/arbeitsstand.md); was implementiert ist: [Softwarestand](docs/softwarestand.md).

Stand 10.11.2026, fortgeschrieben nach den Nutzerkorrekturen. Verbindliche
Arbeitsfolge: [umsetzungsfolge.md](docs/umsetzungsfolge.md). Fachliche Bezüge:
[Modellziel](docs/modell-und-implementierungsziel.md),
[Ausbauliste](docs/ausbauliste-physik.md),
[Verfahrenszuordnung](docs/literatur/zuordnung-bausteine.md) und
[ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md) mit
[ADR 0002](docs/adr/0002-palm-vorrang.md) (PALM-Vorrang).
Verbindlich ist die Folge **P0–P5** der Umsetzungsfolge mit PALM-Vorrang.
Die sechs Stufen unten bleiben als fachliche Inhalts- und Prüfgliederung
erhalten: Stufe 1 entspricht P1; Stufen 2–4 entsprechen P3 nach den
Einzelentscheidungen aus P0.4; Stufe 5 entspricht P4, Stufe 6 P5. P0
(PALM-Code- und Entkopplungsprüfung) und P2 (Benchmarks mit PALM-Referenz)
kommen hinzu. Die in den Stufen genannten Verfahren sind Kandidaten; ob sie
als PALM-Routine, über einen Adapter oder als eigene Implementierung
ausgeführt werden, legt P0.4 fest. Zustände, Randbedingungen,
Konvektionsschließung und Aussagegrenzen sind im
[physikalischen Zustandsvertrag](spec/physikalischer-zustandsvertrag.md) festgelegt.

## Arbeitsprinzip

1. Tests sind für die betroffene Komponente verpflichtend. Nur tatsächliche
   technische Abhängigkeiten begrenzen die Bearbeitung; es gibt keine globale
   Freigabekette zwischen allen Arbeiten.
2. Technische Fehler, numerische Ungenauigkeit und empirische Modellabweichung
   werden getrennt beurteilt. Ein ungültiger Zeitbezug oder eine fehlerhafte
   Energiebilanz sperrt die betroffene Rechnung. Ein verfehlter Messgütewert
   begrenzt deren Aussagekraft und sperrt keine unabhängige Entwicklung.
3. Standortaufbereitung und Physik bleiben über `spec/` getrennt. Wetterantrieb,
   physikalische Initialisierung und Auswertegeometrie haben eigene Zuständigkeiten.
4. Kleine definierte Prüffälle und frühe Ist-/Plan-Integration begleiten den
   Aufbau. Die technische Integration mit vorgegebenen Zuständen wird von der
   später dynamisch gekoppelten Simulation unterschieden.
5. Tests und Benchmarks schreiben ihre Metadaten/Ergebnisse automatisiert.
   PALM wird für P0 vollständig eingerichtet (Referenzlauf und
   Entkopplungsprüfung). Andere Fremdmodelle werden nur für den tatsächlich
   benötigten Vergleich eingerichtet.

Legacy-v0.8 ist bereits eingefroren. Ein erneuter Legacy-Testlauf und ein
neuer Einfriertag sind keine Voraussetzung der Entwicklung. Legacy dient bei
konkreten Übernahmen als gezielte Referenz und bleibt unverändert.

## Sechs Stufen mit fachlichen Abhängigkeiten

| Stufe | Konkreter Inhalt | Komponentenprüfung / Ergebnis |
| --- | --- | --- |
| **1 Datenvertrag und Minimalstandort** | Standortvalidator, Georeferenzierung und gemeinsamer meteorologischer Antrieb (Q3, G1, A1–A6); kleine Prüfpakete, anschließend realer Export mit vorhandenen Importern | Rohzeilen/Einheiten/Intervalle, unabhängige Sonnenstandsreferenzen, Raster/CRS/Höhen und Materialzuordnung; lauffähiger Datenweg. A7-Initialisierung gehört separat zu Stufe 4, M2-Auswertegeometrie zu Stufe 2. |
| **2 Geometrie, Vegetation und Strahlung** | Prismen, DDA, Kronen, Randzone und Sichtbeziehungen (G2/G4/G5, V1–V3, Q1/Q2, K/L); empfängerabhängige Flüsse und Tmrt (M1/M2); Wiederverwendung und erster technischer Ist-/Plan-Durchlauf | Analytische Geometrie-/Strahlungsfälle, Reziprozität/Bilanzen, Raster-/Winkelkonvergenz und korrekte Cache-Invalidierung. Unmittelbare Benchmarks für 100 × 100 m und 300 × 200 m bei 1 m Auflösung. Vorgegebene Temperaturen/Wind klar benennen. |
| **3 Oberflächenphysik** | Materialmodell einschließlich niedriger Vegetation (S5/V6); gemeinsame 1D-Leitung für Boden/Gebäude (S1/B1); Konvektion (S2/B2), Wasserhaushalt und Verdunstung (S3/S4) als getrennte Bausteine | Materialwerte gegen Quellen; Perioden-/Mehrschichtlösung; Konvektionsreferenzen und Grenzfälle; eigenständige Wasser-/Verdunstungsprüfungen. Keine obligatorische vorherige Messvalidierung. |
| **4 Dynamischer Modellkern** | Gemeinsamer Zeitschritt, Anfangszustände/Vorlauf (A7), Rückkopplung der Oberflächentemperaturen auf Strahlung und Austausch, Iteration/Residuen und Energie-/Wasserabschluss (N1/N3) | Geschlossene und transiente Fälle, trockene/nasse Zustände, Zeitschritt-/Iterationskonvergenz; Zustände erst nach akzeptiertem Schritt übernehmen; keine Mehrfachentnahme von Wasser je Iteration. |
| **5 Ist-/Plan-Anwendung** | Frühe technische Integration durch vollständig gekoppelte Simulation ersetzen; Komfort (M3–M5) mit Referenzwind, Szenariovergleich, Gruppenzustände und reale Standortläufe | Physikalische Maßnahmenwirkung, echte Indexrechner, Wind-/Zeitbezug, reproduzierbare Szenarien und Gruppenisolation; fortgeführte Benchmarks und Unterrichtslaufzeit. Szenario-/Sitzungsarbeit darf parallel zu frühen Stufen entstehen. |
| **6 Empirische Validierung und Erweiterungen** | Vollständige Tmrt-Prognose gegen Göteborg; gekoppelte Bodenphysik gegen passende DWD-Fälle; Cabauw/Urban-PLUMBER nur mit passendem Flächenbezug oder als begrenzte Parameterisierungsprüfung; optionale Erweiterungen | Güte und Geltungsbereich quantitativ ausweisen. URock (LU3), lokale Luft (LU1/LU2), Kronenverdunstung (V4), Gelände/Saison/Raumknoten/Gründach je nach Bedarf ergänzen; keine automatische Sperre unabhängiger Arbeit bei empirischer Zielverfehlung. |

Niedrige Vegetation gehört zum Material-/Oberflächenmodell. Gemeinsame
Strahlungsfelder liefern für Boden, Fassaden und Personen jeweils passend
orientierte bzw. gewichtete Flüsse. URock ist eine optionale Windquelle;
PET/UTCI und Ist-/Plan-Läufe sind mit definiertem Referenzwind möglich.

## Leistungsprüfung und Wiederverwendung

Die beiden Prüfgebiete bei 1 m Auflösung werden bereits in Stufe 2 gemessen,
nicht erst am fertigen Tageslauf. Geometrieaufbau, Sichtbeziehungen,
Strahlungsschritt, später Zeitintegration, Speicherbedarf und Threadzahl
getrennt berichten. Kalten Erstlauf, wiederholte Rechnung, Materialwechsel
und Geometrieänderung unterscheiden. Geometrie/Sichtbeziehungen nur neu
aufbauen, wenn ihre Eingaben tatsächlich geändert wurden; optische und
empfängerbezogene Änderungen gesondert berücksichtigen.

**Beibehaltene Zielvorschläge, keine Messergebnisse:** Sonnenstand ± 0,01°
bei festgelegtem Winkel-/Refraktionsbezug und Tageslänge ± 2 min;
Periodenlösung mit Amplitudenfehler ≤ 1 % und Phasenfehler ≤ 0,01 rad;
Tmrt RMSE ≤ 4 K und |Bias| ≤ 1,5 K für vorher festgelegte geeignete Messfälle;
DWD-Bodenfall bei 5 cm |Bias| ≤ 1,5 K unter passenden gekoppelten Randbedingungen;
Tageslauf ≤ 10 min auf einem definierten 8-Kern-Rechner. Die frühen
Benchmarkgrößen sind feste Prüfvorgaben, keine zugesagten Laufzeiten.
Für Komponentenresiduen und zusätzliche Messgrößen werden Toleranzen vor der
jeweiligen Prüfung festgelegt. Korrelation oder Bowen-Verhältnis allein
begründen keine empirische Gütefreigabe.

## Strang B – bedarfsgerechte Standortbereitstellung

| Arbeit | Bedarf / Verhältnis zum Modellaufbau | Prüfung |
| --- | --- | --- |
| Realer Export (B2) | Bereits in Stufe 1 aus vorhandenen Importergebnissen ermöglichen | Realpaket gegen Schema und Eingangsdaten; Herkunft und unbekannte Werte erhalten |
| CityGML-Zusammenführung (B1) | Separate Wartung in `site/klimacheck_site` (heute `site/gemeinsam/scripts`); kein vorgeschaltetes Hindernis für den ersten Export | Betroffene bestehende Importtests vor/nach dem Refactoring |
| Hessen-CityGML (B3) | Für den Standort Steinmühle einrichten, sobald dieser gebraucht wird | Keine Nullkoordinaten; geprüftes Standortpaket |
| Nachdigitalisierung (B4) | Reale Unklarheiten bei Belägen, Kronen und Grenzen bearbeiten | Eigenschaftsbezogene Herkunft und Fallback-Anteile |
| Dritter Standort (B5) | Übertragbarkeit nach verfügbarem Exportweg prüfen | Paket ohne standortspezifische Codeänderung |

## Technik

Python-Kern als Bibliothek und Kommandozeile, NumPy/SciPy und nach gemessenem
Bedarf Numba/Parallelisierung; keine Web-Abhängigkeiten im Kern. Oberfläche
mit FastAPI und statischem HTML/JavaScript bleibt der technische Vorschlag.
Kein eigener LES-/RANS-Löser. PALM (Fortran, MPI, GPLv3) ist vorrangige
Physikquelle; Kopplungsform und Sprache der Adapter legt P0.4 fest.
SOLWEIG + URock + SpatialTC ist eine vorhandene
QGIS-Referenzkette, deren benötigte Teile gezielt genutzt werden. Für den
minimalen Datenweg ist keine vollständige Fremdmodellinstallation erforderlich.

Die betroffenen Tests und Benchmarks erzeugen einen gemeinsamen automatischen
Bericht mit Versionen, Eingaben, Toleranzen, Ergebnissen und Ressourcen unter
`validation/ergebnisse/<lauf_id>/`. Dieser Lauf ist einzurichten; manuelle
Paketprotokolle oder die bestehende Dokumentprüfung ersetzen ihn nicht.

Bei fremdem Code sind die konkrete Lizenz und die beabsichtigte Nutzung
maßgeblich: Verwendung, Änderung, Übernahme und Weitergabe werden nach den
jeweils zutreffenden Bedingungen beurteilt. Herkunft, Quellstand und Lizenz
werden dokumentiert; erforderliche Urheber-, Lizenz- und sonstige Hinweise
bleiben erhalten. Eine gesonderte Erlaubnis beim Rechteinhaber wird nur
eingeholt, wenn die beabsichtigte Nutzung nicht bereits abgedeckt ist.
Dies gilt entsprechend für Bibliotheken und Referenzinstallationen; eine
pauschale Pflicht zur Autorenanfrage besteht im Projekt nicht.
