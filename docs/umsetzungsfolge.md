# KlimaCheck – Konkrete Umsetzungsfolge (PALM-Priorität)

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](arbeitsstand.md); was implementiert ist: [Softwarestand](softwarestand.md).

Stand: 10.11.2026 · Diese Fassung ersetzt die bisherige Eigenkern-Reihenfolge; die unveränderte Fassung liegt in [legacy_planung/umsetzungsfolge.md](legacy_planung/umsetzungsfolge.md). Keine behauptete Implementierung. Stufen sind Abhängigkeiten, **keine globale Freigabekette**. Das Einfrieren von v0.8 nach ADR 0001 gilt unverändert; die PALM-Priorität hält [ADR 0002](adr/0002-palm-vorrang.md) fest.

## P0 – Verbindliche PALM-Bestandsaufnahme und Entkopplungsprüfung (Physik-Priorität 1)

**P0.1 Release und Ausgangspunkt:** PALM-Release/Commit, Lizenz, Build-Toolchain, Konfiguration, Modulnamen (USM/BSM, RTM, LSM, PCM, BIO), Ausgabegrößen und aktivierbare Kombinationen erfassen. SLUrb nur als dokumentierte Alternative für andere Skalen beurteilen, nicht still mit USM gleichsetzen. Einen reproduzierbaren vollständigen PALM-RANS-Lauf für eine Minimalgeometrie anlegen, LES nur als begründeten Vergleich. Prüfen, dass alle angefragten Oberflächen-/Strahlungskomponenten tatsächlich eingeschaltet sind; ohne aktive Module ist ein schneller Lauf irrelevant.

**P0.2 Source-Audit (zwingend, kein Literatur-Surrogat):** Für jedes Zielmodul eine Aufruf-/Datenflussmatrix: Start/Init/Zeitschritt/Output, Datei und Routine am fixierten Commit, Input/Output/Einheiten, Zustandseigentümer, Austausch mit Atmo/Strömung/Turbulenz, dynamische/geometrische Abhängigkeit, Parallelisierung, erforderliche Treiber-/Randdaten, mögliche externe Vorgaben, methodische Konsequenz des Ersatzes. Transitive Abhängigkeiten, globale Felder und versteckte Seiteneffekte erfassen. Besonders RTM-Initialisierung, Sichtfaktoren, Pflanzen-/Bodenwasser, Konvektionsaustausch, prognostische Ta/u und BIO prüfen.

**P0.3 Tatsächlicher Entkopplungsversuch:** Minimal ausführbaren Offline- oder Reduced-Coupling-Harness ausbauen: fest definierte meteorologische Zeitreihe, Raster, Gebäudeflächen, Boden, eine Krone; Aufruf der möglichst unveränderten PALM-Routinen, wiederholte Zeitintegration, exportierte SW/LW, H, LE, G, Ts, Tmrt und Komfortgrößen, soweit das betreffende Modul dies unterstützt. Geometrie- und Temperaturschleife getrennt messen. Falls unmöglich, Blocker *konkret* mit Fundstelle und Aufwand dokumentieren – nicht pauschal 'nicht modular'. Prüfen, ob eine indirekte Kopplung/Adapter oder gezielte Routineextraktion günstiger ist als Neuschreiben.

**P0.4 Entscheidung pro Fachfunktion:** `direkt nutzbar / mit Adapter / mit begrenztem Refactoring / nicht sinnvoll entkoppelbar / noch unklar`, jeweils Belege, physikalische Ersatzannahmen, Tests, Wartung/Lizenz und Laufzeit. Vor jedem neuen `radiation.py`, `conduction.py`, `convection.py`, `water.py`, `model.py` eine entsprechende Entscheidung vermerken. Bestehende Entscheidungen des [Zustandsvertrags](../spec/physikalischer-zustandsvertrag.md) (u. a. DOE-2 aus PALM-SLUrb, TEB-Kette, `reference_exposed`) gehen als Kandidaten in diese Entscheidung ein. **Kein allgemeiner Freibrief zum Eigenbau**, aber unabhängige Daten-/UI-Arbeit wird nicht blockiert.

**Stand 10.11.2026:** Codelektüre am Commit `d0c15822` liegt vor ([Audit](palm/audit.md), [Abhängigkeiten](palm/dependencies.csv), [vorläufige Entscheidungen](palm/decisions.md)). Hauptbefund: PALM enthält mit dem Oberflächen-Spinup bereits einen Modus ohne Atmosphärenprognose; für KlimaCheck fehlen dort Wetterzeitreihe, Feuchte und Messstrahlung. Build, Lauf und Messung stehen aus.

**Stand 11.11.2026:** Build auf hal2 erfolgreich, Oberflächenmodus und LES-Tagesgang gemessen ([Stand und Verlauf](palm/stand-und-naechste-schritte.md), [Methode](palm/methode-les-tagesgang.md)); Entscheidung für PALM als Rechenkern über Treiberdateien ([ADR 0003](adr/0003-les-tagesgang-offline-nesting.md)). Offene Punkte führt der [Softwarestand](softwarestand.md), Abschnitt 5.

**P0-Artefakte:** `docs/palm/audit.md`, `docs/palm/dependencies.csv`, `docs/palm/decisions.md`, `validation/palm/` mit reproduzierbarem Build/Run/Benchmark, minimalem Input und maschinenlesbarem Ergebnis; Pfade sind Zielvorschläge und müssen nicht schon existieren.

## P1 – Datenvertrag und Minimalstandort (parallel zu P0)

- `spec/standortpaket.schema.json`: CRS, Ursprünge, Rasterweite, Nordrichtung, Höhenbezug, Gebäude-/Gelände-/Kronengeometrie, Materialien, NoData und Herkunft; gültige und absichtlich ungültige Prüfpakete.
- `site/`/QGIS erzeugen aus bestehenden Importern ein reales Standortpaket (z. B. Helios), ohne auf vollständiges CityGML-Refactoring zu warten; dessen Pflege bleibt unabhängig.
- Meteorologischer Vertrag/`forcing` für Intervalle, Sonnenstand, RH/Ta, Druck, Strahlung, Niederschlag, Referenzwindhöhe und Richtung. Gegebenenfalls PALM-Static-/Dynamic-Driver-Adapter. Prüfungen: Einheiten, Zeit/Zeitzone, Intervallenergie, fehlende Werte, Strahlungskonsistenz.
- `initialization` für thermische Profile/Vorlauf/Wasserzustände und `receivers` für Empfängerhöhe/-form und Ergebnispositionen, unabhängig vom Forcing.

**Ergebnis:** Minimalstandort und reale Datenpipeline, die sowohl vollständiges PALM als auch reduzierten Rechenkern versorgen können. Geometrischer Kontext ist vom dynamisch berechneten Gebiet getrennt.

## P2 – Benchmarks und PALM-Referenzfälle (parallel zu P0/P1)

Definierte Fälle: ebene Fläche, Wand-/Straßenschlucht, Baumkrone sowie realer Schulhof. Zwei ausgewertete Größen 100 × 100 m / 300 × 200 m bei 1 m; Randpuffer nach Geometriebedarf, nicht als automatisch voll dynamisches Gebiet. Referenzzustand und Änderungen: Material-/Albedowechsel; Baum hinzufügen/entfernen; bei Bedarf Bewässerung. Voll-PALM-RANS und gegebenenfalls LES; reduzierten Prototyp sobald vorhanden.

**Pflichtmesswerte:** Setup-/Buildzeit, Treibervorbereitung, RTM-Sichtgeometrie/Initialisierung, Spin-up, Zeitintegration, Ausgabe, Gesamt-Walltime, RAM-Spitze, Kerne/Threads/Hardware, physikalische Felder, numerische Stabilität; zuerst vollständiger Erstlauf, danach Wiederholung, Materialwechsel und Geometrieänderung mit nachweislich korrekter Cache-Invalidierung. Keine lineare Hochrechnung aus nicht vergleichbaren PALM-Benchmarks.

**Produktmaß:** Ein Tageslauf in Unterrichtszeit, anfänglich ≤ 10 min auf deklariertem Schulrechner als Vorschlag; interaktive Planänderungen als eigenes Latenzziel messen. Auch bei nicht erreichter Zielzeit werden wissenschaftlich gültige Resultate und mögliche Vorausberechnung getrennt ausgewiesen.

## P3 – PALM-basierter Physikpfad statt pauschalem Neubau

Die Reihenfolge folgt **P0.4**; die nachstehenden Dateinamen sind Schnittstellen, keine Code-Neubauaufträge:

1. `geometry`/`vegetation`: exponierte Boden-, Dach-, Fassadenflächen; Kronenansatz, LAD, Bestands- und Maßnahmenvegetation; geometrischer Kontext; referenzkonformer PALM-Eingabeadapter.
2. `radiation`/`receivers`: bevorzugt RTM wiederverwenden/abtrennen; SW/LW und Mehrfachreflexionen, direkte/sichtbezogene Kronenverschattung, getrennte Flüsse für Flächen und Personen; LW-Neuberechnung bei Temperaturänderung, Sichtfaktoren-Caching bei gleicher Geometrie.
3. `materials`, thermische Oberflächen und Wasser: bevorzugt USM/BSM + LSM-Routinen samt Schichten, Konvektion, Speicherung und Wasserzuständen. PCM nur mit nachgewiesener Modulkopplung; andernfalls Blatt-/Transpirationsannahmen ausdrücklich begrenzen. Ersatzroutinen erst nach Einzelentscheid.
4. `model`/Kopplungsadapter: gemeinsamer Zeitbezug, meteorologischer Hintergrund, Randwerte, reproduzierbare Initialisierung, konsistente Flüsse, Iteration und Zustandsübernahme. Ein Offline-Kern darf ohne prognostischen Strömungslöser keine lokalen Ta-/Windänderungen versprechen.
5. `comfort`: Tmrt, PET, UTCI über PALM-BIO soweit technisch geeignet, alternativ geprüfte unabhängige Routine (z. B. SpatialTC/pythermalcomfort). Messhöhen, meteorologischer Wind und Personenannahmen protokollieren.

Jeder übernommene oder ersetzte Baustein erhält Referenztest, Fluss-/Zustandsvertrag und klare Gültigkeitsgrenze. PALM-Konvergenz und Energie-/Wasserbilanz dürfen nicht durch Kappung oder stillen Parameterersatz vorgetäuscht werden.

## P4 – Ist-/Plan-Anwendung, Gruppenbetrieb und Ergebnisnachweis (parallel entwickelbar)

Früher technischer Durchlauf: Standort → gemeinsame Forcing-Daten → Variante → aktive Physik/gegebenenfalls deklarierte Temperaturfelder → Tmrt/Komfort → Differenzkarte. Technische Läufe mit vorgeschriebenen Zuständen werden sichtbar von dynamischen Prognosen getrennt.

Szenarioversionen, Maßnahmentypen, Provenienz je Zelle, unabhängige Gruppensitzungen, Vergleichsanzeige, CLI/API/Web und Caches werden unabhängig vom Physikpfad umgesetzt. Keine Berechnung mit unterschiedlichen Wetterbedingungen als reiner Maßnahmenvergleich ausgeben. Jede Ausgabe trägt Modellversion, Variante, Annahmen, Zeit, Höhen, Warnungen und Rechenkosten.

## P5 – Validierung, Grenzen und Ausbau

- Analytisch/numerisch: Ray-/Voxel-Schnitt, freie Ebene/Schlucht, isotermes Strahlungsgehäuse, SW/LW-Abschluss, Reziprozität, Schichtleitung, Speicher und Wasserabschluss, Zeitschritt-/Rasterkonvergenz und Initialisierungssensitivität.
- PALM-intern: reduzierter Lauf gegen vollständigen Lauf unter *vergleichbaren Randbedingungen*; Abweichung nach Ausgabefeld und Mechanismus, nicht nur Gesamtkorrelation.
- Empirisch: Göteborg für Tmrt/Kronen bei vollständigen Randdaten; geeignete DWD-Bodenfälle für gekoppelte Bodenphysik. Cabauw/Urban-PLUMBER nur bei passendem Flächenbezug oder begrenzt als Parameterprüfungen. ENVI-met/SOLWEIG nur Modellvergleich; Landsat nicht als Validierung einzelner 1-m-Schulhofmaßnahmen.
- Geltungsbereich dokumentieren: lokale Luft-/Wind-/Feuchteänderungen, unvollständige Pflanzenwasser-Rückkopplung, vorgegebene Oberflächen- oder Blatttemperaturen, unsichere Materialien/Kronendichten.

## Gemeinsame Prüfautomation und Fehlerpolitik

`validation/ergebnisse/<lauf_id>/`: Datum, Commit/Arbeitsbaum, PALM-Version, Build, Inputs/Hashes, Rechengitter, Parametrisierung, Hardware, Zeiten, RAM, Sollwerte/Toleranzen, Fehlerklassen und Ergebnisse als maschinenlesbarer und lesbarer Bericht. Ein technischer Fehler oder unzulässiger Bilanzfehler sperrt die **betroffene Berechnung**; empirische Abweichungen begrenzen die Aussage, ohne die parallele Entwicklung global zu stoppen.

## Nicht umdeuten

P0 ist **keine** Wiedereröffnung des eingefrorenen NetLogo-v0.8-Legacy. P0 ist eine neue, verpflichtende **PALM-Code- und Entkopplungsanalyse**. Kein erfolgreicher PALM-RANS-Test belegt automatisch die Tragfähigkeit von P3; kein fehlgeschlagener Prototyp allein legitimiert den vollständigen Eigenbau ohne dokumentierte Alternativen.
