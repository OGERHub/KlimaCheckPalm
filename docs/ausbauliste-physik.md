# KlimaCheck – Ausbauliste Physik (PALM-priorisierter Strang A)

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](arbeitsstand.md); was implementiert ist: [Softwarestand](softwarestand.md).

Stand: 10.11.2026. Verbindlich gemeinsam mit [Modellziel](modell-und-implementierungsziel.md) und [Umsetzungsfolge](umsetzungsfolge.md) zu lesen. Die vollständige historische Ausbauliste mit den ursprünglichen 54 Einzelkennungen und ihren Einzelverfahren ist **wortgleich** unter [legacy_planung/ausbauliste-physik.md](legacy_planung/ausbauliste-physik.md) archiviert. Diese neue Ausbauliste ist die führende Entscheidungsübersicht. Sie behauptet keine erfolgreichen PALM-Extraktionen, Benchmarks oder Validierungen.

## Neue Leitentscheidung

PALM-USM/BSM + RTM + LSM + gegebenenfalls PCM + BIO hat Vorrang als verfügbare physikalische Modellkette für explizite Oberflächen und Gebäude bei Schulhofauflösung. Die **zwingend zu prüfende technische Kernhypothese** lautet, dass ein Teil dieser implementierten Physik außerhalb des vollständigen PALM-Atmosphärenmodells als leichter, zeitlich gekoppelter Laufzeitkern betrieben werden kann. **Weder die bloße Modularität noch RANS-Unterstützung beweisen dies.** Die Übernahmeprüfung wird vor jedem fachgleichen Eigenbau durchgeführt und gegen konkrete PALM-Routinen/Versionen dokumentiert. SLUrb ist wegen seiner nicht expliziten urbanen Hindernisse keine gleichwertige Grundarchitektur, aber historische Verfahren daraus können nach Prüfung weiterhin Vergleichsquellen sein.

Unverändert: ADR 0001 friert v0.8 ein; kein Legacy-Schritt 0. Standortvertrag, Strang B/QGIS, Datenherkunft, meteorologischer Antrieb, Szenario- und Gruppenverwaltung, Validierung und Ergebnisnachweis sind weiterzuführen. Die frühere SOLWEIG + URock + SpatialTC-Kette bleibt Referenz, nicht verpflichtende Primärarchitektur.

## A. Obligatorischer PALM-Verfügbarkeits- und Entkopplungskatalog

Für **jede** Zeile ist die Antwort `D = direkt / A = Adapter / R = Refactoring / E = Ersatz nötig / O = offen` samt Commit, genauer Routine und nachweisbarem Test zu führen; ein Name in einer Tabelle ist kein Prüfergebnis.

| Bereich | PALM-Ziel / mögliche Quelle | Zwingende Codefrage vor Implementierung | Minimaler unabhängiger Nachweis |
| --- | --- | --- | --- |
| Antrieb und Sonne (A1–A7) | PALM-Driver/Sonnen-/Forcing-Routinen; Standort-Adapter | Welche Zeit-/Strahlungsgrößen benötigt RTM/LSM/USM; wie werden externe Ta/u/RH/Strahlung eingeführt? | Zeit-/Einheitentest, Energie GHI/DHI/DNI, klare Initialzustände |
| Geometrie (G1–G5) | PALM-Topographie/Static-Driver und RTM-Geometrie | Benötigt die Geometrie das komplette PALM-Raster, Halos, MPI; können externe Randobjekte ohne vollständige Dynamik eingelesen werden? | freie Ebene/Schlucht, Flächenorientierung, Randzone, 1-m-Raster |
| Kurz- und Langwelle (K1–K6, L1–L5) | **RTM**, ggf. Strahlungsantrieb | Wo sind Sichtgeometrie, Blatttransmission, direkte/diffuse Anteile, Mehrfachreflexionen und Oberflächentemperaturen gebunden? Kann RTM mit externen Ts und erneuter LW-Iteration laufen? | Energieabschluss, Nachtfall, Boden/Fassade/Person; Baum-Schatten auf Boden |
| Vegetation (V1–V6) | **PCM + RTM + LSM** | Abbildung Bestandsbäume und Maßnahmen auf LAD/LAI/Kronenansatz; Kopplung Blatt/Strahlung/Wasser/Boden pro Release tatsächlich vorhanden? | Schatten, Tmrt, Massen-/Energiefluss mit und ohne Krone; Wasserkopplung getrennt |
| Bodenmaterial / Leitung (S1, S5, B1) | **LSM + USM/BSM** | Schichtprofil, Materialparameter, prognostische Zustände, Geometriebindung, untere/innere Randwerte und Integration aus PALM extrahierbar? | analytischer Leitungstest, Schicht-/Zeitschrittvergleich, Bilanz |
| Austausch / Konvektion (S2, B2) | **LSM + USM/BSM**; bestehende Kandidaten laut Zustandsvertrag: TEB-Kette (horizontal), DOE-2 aus PALM-SLUrb (Fassaden) | Welche Turbulenz-, Stabilitäts-, Rauigkeits- und Windgrößen werden vom Atmosphärenkern bereitgestellt? Welche externen Schließungen sind physikalisch vertretbar? | H unter definiertem Ta/u/z0/z0h, schwacher Wind, Höhenbezüge |
| Wasser und Verdunstung (S3–S4, B4) | **LSM + ggf. PCM** | Können Wasserreservoir, Niederschlag/Bewässerung, LE, Evapotranspiration und Oberflächenzustand gemeinsam fortgeschrieben werden? Ist PCM↔LSM tatsächlich gekoppelt? | trockene/nasse Fälle, Wasserabschluss, kein doppelt gezählter LE |
| Lokale Luft / Wind (LU1–LU4) | PALM-RANS/LES als vollständige Referenz; URock optional | Was verliert der reduzierte Ansatz ohne prognostische Strömung und lokale Ta? Sind externe Windfelder und atmosphärische Austauschraten ausreichend? | explizit deklarierter Geltungsbereich; keine behauptete lokale Kühlung |
| Tmrt/PET/UTCI (M1–M7) | **RTM + BIO**, sonst unabhängige Komfortbibliothek | Welche PALM-Rezeptorgrößen braucht BIO, welchen 10-m-/Fußgängerwind, welche Körper- und Höhenparameter? | veröffentlichte Referenzfälle, Richtungs-/Höhenbezug, plausible Unterschiede |
| Numerik, Bilanz, Leistung (N1–N4) | PALM-Zeitschleife, Ausgabe-/Diagnoseroutinen; reduzierter Koppler nur nach Audit | Welche Zustände besitzt die PALM-Zeitschleife, welche Solver/Parallelstrukturen sind unverzichtbar? | Konvergenz, Speicher-/Wasser-/Energierest, Erst-/Folgelauf und RAM |

**Keine neue Physikdatei ist durch die alte Tabelle bereits genehmigt.** `radiation.py`, `conduction.py`, `convection.py`, `water.py`, `model.py` können bei Nachweis einer Wiederverwendung nur Adapter und Tests enthalten. Für jede nicht übernommene Funktion ist die fehlende Wiederverwendbarkeit zu belegen; bloß schneller neu zu schreiben genügt nicht.

## B. Bewahrte fachliche Defizite von v0.8 und neue Lösungszuordnung

- **Q1 Zwei Strahlungswelten:** Der Boden muss die zur selben 3D-Szene gehörenden absorbierten Flüsse erhalten; RTM-Einbindung bzw. deren explizit validierter Ersatz muss alle Empfänger konsistent versorgen.
- **Q2 Bestandsvegetation fehlt der 3D-Szene:** Bestands- und neu gepflanzte Kronen müssen dieselben Eingabeverträge/RTM-Interaktionen verwenden; Nachweis im Ist-Zustand vor Maßnahmenvergleich.
- **Q3 Mehrfach implementierte Sonne/Wetter:** ein validierter Zeit-/Antriebsvertrag, PALM-Driver-Adapter und einheitliche Referenzhöhen.
- **Q4 Patchzahlen statt Meter:** verbindlich metrische Geometrie, Rasterweitensensitivität und korrekter Außenkontext.
- **Q5 Neustart:** v0.8/NetLogo bleibt eingefroren; die **neue** PALM-Analyse ändert daran nichts und reaktiviert keinen Legacy-Kern. Die Neubau-Vorgaben von ADR 0001 (Punkte 2, 3, 5) ersetzt [ADR 0002](adr/0002-palm-vorrang.md).

## C. Benötigte Daten bleiben verbindlich

Standort: CRS, Ursprung, Zellgröße, Orientierung, Geländehöhen/-bezug, exponierte Boden-/Dach-/Fassadenflächen, Gebäudegeometrie, Materialien/Schichten samt Herkunft, Bestands-/Planvegetation mit Kronenansatz, LAD/LAI oder gekennzeichnetem Ersatz, Randgeometrie und Qualitätsmasken. Wetter: Datum, Zeitzone, Druck, Ta, RH, Niederschlag, SW/LW, Wind samt Richtung/Bezugshöhe und Herkunft. Initialisierung: Temperaturen, Boden-/Filmwasser, Vorlauf und thermische Randwerte. Empfänger: Auswertehöhe, Form/Orientierung, Komfortparameter. Technischer PALM-Static-/Dynamic-Driver-Export darf den kanonischen Standortvertrag nicht ersetzen.

Die bisherigen Datenqualitätsregeln bleiben: Unbekannte Kronengeometrie nicht erfinden; Materialfallback je Zelle sichtbar; getrennte Datenbeschaffung/Geometrie-Randzone/dynamisches Gebiet. Häufig 100 × 100 m, gelegentlich 300 × 200 m dynamisch ausgewertet, jeweils 1 m als Prüfkonfiguration. Ein großer Importausschnitt ist kein automatisch großes PALM-Rechengebiet.

## D. Neu priorisierte Arbeitsaufträge

| Priorität | Konkretes Ergebnis | Unzulässiger Kurzschluss |
| --- | --- | --- |
| P0a – sofort | PALM-Commit, tatsächlich aktive Modulkonfiguration, ausführbare Minimal-RANS-Referenz, dokumentierte Modulpfade | 'RANS ist schnell, also ist Offline möglich' |
| **P0b – zwingend** | Transitive Quellcode-Abhängigkeitsmatrix und lauffähiger minimaler **Entkopplungsprototyp** oder präzise nachgewiesene Blocker | 'PALM ist modular, also kann man Module direkt importieren' |
| P0c – zwingend | funktionsweise Entscheidung Übernehmen/Adapter/Refactoring/Ersatz mit Aufwand, Korrektheit, Lizenz und Wartung | Aus P0b-Fehlschlag unmittelbaren Totalneubau folgern |
| P1 – parallel | Datenvertrag, QGIS/`site/`, Minimal- und Realstandort, Forcing, Szenario-/Gruppenschnittstelle | Datenaufbereitung von PALM-Extraktion abhängig machen |
| P2 – früh | Erst-/Folgelauf, RTM-Setup, Tagesintegration, RAM, Maßnahmenänderung für die beiden Gebietsklassen | nur einen Komplettlauf ohne Einzelzeiten messen |
| P3 – nach Einzelentscheidung | minimal erforderliche PALM-basierte reduzierte Kopplung und geprüfte Ergänzungen | alten Eigenkern 1:1 in neue Dateien übertragen |
| P4/P5 – fortlaufend | Ist/Plan, Komfort, automatische Prüfberichte und empirische Validierung | Modellübereinstimmung als Messvalidierung ausgeben |

## E. Ausschlüsse und offene Annahmen werden neu bewertet

Eigener LES-/RANS-Löser bleibt **kein Entwicklungsziel**; vorhandenes vollständiges PALM-RANS/LES wird aber als Referenz und gegebenenfalls Rechenoption ausdrücklich untersucht. Ohne prognostische lokale Luft-/Windphysik sind Änderungen von Ta, Wind und daraus abgeleiteter advektiver Kühlung nicht Ergebnis des reduzierten Kerns. Isotroper/anisotroper Himmel, Blattenergie, Stofftransport, Innenklima und andere bislang ausgeschlossene Verfahren bleiben bedarfsbezogen – **nicht** durch eine pauschale alte Liste verboten, sofern eine übernommene PALM-Kopplung sie begründet benötigt. Ebenso keine stillschweigende Annahme, dass PCM in jeder Version den LSM-Bodenwasserzustand für Transpiration verwendet.

## F. Prüfstand und Leistungsentscheidung

1. **Funktion:** Antrieb, Metrik, Kronengeometrie, Sichtfaktoren, Strahlungs-/Energie-/Wasserbilanzen, Schichtleitung, Konvektion, PET/UTCI und Referenzhöhen.
2. **Referenztreue:** reduzierte PALM-basierte Konfiguration gegen geeigneten Voll-PALM-Lauf, bei identischem Wetter, Materialien und Bezugsgrößen; Differenzen nach Mechanismen dokumentieren.
3. **Performance:** getrennt Build, Treiber, RTM-Geometrie/Initialisierung, Spin-up, Integration, Auswertung; Gesamtzeit, Peak-RAM, CPU und Cache. 100 × 100 m und 300 × 200 m bei 1 m, Tagesgang plus Baum-/Materialänderung.
4. **Empirie:** Göteborg (Tmrt, Kronen, passende Wetterdaten), gekoppelte DWD-Bodenfälle, geeignete Urban-PLUMBER/Cabauw-Konstellationen. SOLWEIG/ENVI-met sind ergänzende Vergleiche; Landsat nicht für 1-m-Einzelmaßnahmen.
5. **Entscheidung:** Ziel etwa ≤ 10 min pro Tageslauf auf Schulhardware als **zu bestätigende** Vorgabe; interaktive Sekundenlatenz gesondert evaluieren. Nicht erfüllte Performance führt erst zu Profiling/Entkopplungs- oder Caching-Optionen, nicht automatisch zu unvalidierten Ersatzgleichungen.

Jeder Lauf erstellt maschinenlesbar: Commit, Version, Hardware, Datensätze, Parameter, Toleranzen, Abhängigkeiten, Fehlerklasse, Speicher und Zeiten. Numerische/technische Fehler sperren betroffene Rechnungen; empirische Fehlanpassungen begrenzen die Aussagen, nicht sämtliche unabhängige Entwicklung.

## G. Herkunft und weiterführende Nachweise

Die historischen Einzelvorschläge, Referenzwerte und Prüfstandkandidaten bleiben **unverändert** in [legacy_planung/ausbauliste-physik.md](legacy_planung/ausbauliste-physik.md), dazu der historische Kurzbericht, das Modellziel und die frühere Umsetzungsfolge. Für die Übernahme in die neue Planung werden Verfahren und Quellen einzeln geprüft. Weiter gültig und fortzuführen sind [Bausteinzuordnung](literatur/zuordnung-bausteine.md), [Codefundstellen](literatur/codefundstellen.md), [Prüfnotiz offene Verfahren](literatur/pruefnotiz-offene-verfahren.md), [Prüfnotiz Göteborg](literatur/pruefnotiz-goeteborg.md), [Literatur](literatur/literatur.md), [Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md), [ROADMAP](../ROADMAP.md) und [ADR 0001](adr/0001-neustart-und-einfrieren-v08.md). Deren Verfahrensentscheidungen sind Kandidaten der Wiederverwendungsprüfung (siehe [Modellziel, Abschnitt 5a](modell-und-implementierungsziel.md#5a-bestehende-verfahrensentscheidungen-bleiben-kandidaten)).

Belege: [Maronga et al. 2020 (PALM 6.0)](literatur/literatur.md#maronga2020); [Resler et al. 2017 (USM)](literatur/literatur.md#resler2017); [Krč et al. 2021 (RTM/PCM)](literatur/literatur.md#kurc2021); [Gehrke et al. 2021 (LSM)](literatur/literatur.md#gehrke2021); [Fröhlich & Matzarakis 2020 (BIO)](literatur/literatur.md#froehlich2020palm); [Karttunen et al. 2025 (SLUrb, nicht gebäudeauflösend)](literatur/literatur.md#karttunen2025slurb); [Krč et al. 2026 (PALM-meteo; „offline“ bezeichnet dort Antriebsdateien für das vollständige Modell)](literatur/literatur.md#krc2026meteo); [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101). Online-Dokumentation und Konferenzabstract: [PALM-Dokumentation](literatur/literatur.md#palm_docs); [technische Dokumentation](literatur/literatur.md#palm_trac_tec); [SLUrb-Dokumentation](literatur/literatur.md#palm_slurb_docs); [PMC26-Abstracts zur PCM/LSM-Kopplung](literatur/literatur.md#pmc26_abstracts) (Inhalte dieser vier Seiten **ZU PRÜFEN**). Quellen belegen Existenz und Modellkontext, nicht isolierte Lauffähigkeit.
