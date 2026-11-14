# KlimaCheck – Modell- und Implementierungsziel (PALM-priorisierte Planung)

> **Verlauf vom 10.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](arbeitsstand.md); was implementiert ist: [Softwarestand](softwarestand.md).

Stand: 10.11.2026 · Planungsentscheidung, **kein** Implementierungs- oder Validierungsnachweis.

## 1. Auftrag und Vorrangentscheidung

KlimaCheck dient der partizipativen, bildungsorientierten Untersuchung räumlich expliziter Schulhofmaßnahmen. Berechnet und verglichen werden Strahlung/Verschattung, Oberflächentemperaturen, mittlere Strahlungstemperatur (Tmrt) und – mit eindeutig bezeichneten meteorologischen Bezugsgrößen – PET/UTCI. Maßnahmen betreffen Gebäude, Fassaden, Beläge, Bäume/Kronen und gegebenenfalls Bewässerung. Typische *ausgewertete* Fläche: 100 × 100 m; gelegentlich 300 × 200 m, bevorzugt 1 m Raster. Datenbeschaffungsbereich und geometrischer Außenkontext sind keine zusätzlichen voll simulierten Schulhofflächen.

**PALM ist die prioritäre physikalische Grundlage.** Die erste Architekturprüfung betrifft das hochaufgelöste PALM-System mit expliziten urbanen Oberflächen (USM/BSM), RTM, LSM, optional PCM und Biometeorologie (BIO). SLUrb für nicht aufgelöste urbane Strukturen ist **kein** gleichrangiger Ersatz für die explizite 1-m-Schulhofgeometrie. Konkrete Modulnamen und zulässige Kombinationen sind gegen die verwendete PALM-Version/den Quellcode zu prüfen. PALM-RANS und -LES sind Varianten des atmosphärischen Modells, **nicht** Belege dafür, dass Oberflächen- und Strahlungsphysik offline lauffähig ist.

Ziel ist **nicht**, die vollständige wissenschaftliche PALM-Simulationsarchitektur als Schuloberfläche zu reproduzieren. Ziel ist die fachlich korrekte, deutlich vereinfachte und messbar schnelle **PALM-basierte Modellkopplung**. Der Kernauftrag lautet: **verbindlich untersuchen, ob und unter welchen Bedingungen die vorhandenen PALM-Module aus dem vollständigen Modell herausgelöst, mit vorgegebenem atmosphärischem Antrieb betrieben und als leichter Laufzeitkern verbunden werden können**. Die Möglichkeit wird nicht vorausgesetzt.

## 2. Zwingende Entkopplungsanalyse vor Eigenbau

Für USM/BSM, RTM, LSM, PCM und BIO werden bei fixiertem PALM-Release/Commit systematisch erfasst: (a) implementierende Module/Routinen, Lizenz und Build-Abhängigkeiten; (b) Aufrufreihenfolge, Initialisierung, globaler Zustand, MPI/OpenMP, Datenlayouts und Speicherverwaltung; (c) direkte und transitive Eingaben aus Atmosphärenkern, Strömung, Turbulenz, Boden, Vegetation und Strahlung; (d) vom Kern geänderte Zustände/Flüsse und Rückkopplungen; (e) periodisch und geometrieabhängig ausgeführte Rechenschritte; (f) benötigte Rand- und Anfangsbedingungen; (g) mögliche externe Ersatzgrößen samt physikalischer Gültigkeitsgrenze; (h) erforderlicher Refactoring-Aufwand und technische Tests. Kein bloßes Lesen von Modulnamen oder Papern ersetzt diese Codeprüfung.

**Pflicht-Prototyp:** Ein minimaler *tatsächlich ausführbarer* PALM-basierter Offline-/Reduced-Coupling-Versuch an drei Szenen (freie Fläche, Gebäudeschlucht, Krone), mit klar dokumentiertem Wind/Ta/Feuchte/Strahlung, Oberflächen- und Energie-/Wasserzuständen. Wo ein direkter Modulaufruf nicht möglich ist, dokumentiert der Versuch präzise den Blocker mit Quellfundstelle und kleinstem denkbaren Eingriff. Für dieselben Eingaben ist mindestens ein geeigneter vollständiger PALM-Referenzlauf bzw. ein unabhängiger komponentenbezogener Vergleich anzustreben; Abweichungen und Grenzen sind zu protokollieren. Es darf kein nicht ausführbarer Pseudocode als erfolgreiche Entkopplung bezeichnet werden.

**Besonders kritisch:** RTM-Sichtbeziehungen, geometrieabhängige Initialisierung, unterschiedliche SW-/LW-Flüsse an Boden/Wand/Person, Temperatur-Rückkopplung, turbulente Austauschkoeffizienten, die bisher aus dem Atmosphärenkern stammen, Grenzschicht-/Schluchtluft, PCM–LSM-Wasserverbindung und BIO-Windhöhen. Die tatsächliche PCM/LSM-Kopplung ist versionsabhängig zu prüfen; ein gemeinsamer Name bedeutet keine geschlossene Wasserbilanz.

## 3. Optionen und Entscheidungslogik

| Variante | Physikalischer Status | Entscheidung |
|---|---|---|
| A: Vollständiges PALM (vorzugsweise RANS, LES nur falls begründet) | vorhandene gekoppelte Module; Performance auf Zielhardware offen | messen, nicht automatisch als interaktiv einstufen |
| B: PALM-basierter reduzierter Offline-Kern | **Hypothese**; Quellcodeanalyse und lauffähiger Nachweis zwingend | **bevorzugte Entwicklungsrichtung**, sofern technisch tragfähig |
| C: selektive PALM-Übernahme / Adapter / algorithmisch gleichwertige schmale Komponenten | bedarfsbezogen, mit Vertrags- und Referenzprüfungen | nur für nachgewiesene Blocker von B |
| D: eigener vollständiger Physikkern | größter Wartungs- und Prüfaufwand | nur nach belegter Ungeeignetheit von A–C für die Anforderungen |

Kein Übergang zu `radiation.py`, `conduction.py`, `convection.py`, `water.py` oder `model.py` als eigenständigem Neubau ohne dokumentierten PALM-Übernahmeentscheid **je Fachbaustein**. Dateinamen sind mögliche Adapter- oder Schnittstellenbezeichnungen, keine Verpflichtung zum Neuimplementieren. Eine komplette Portierung von PALM wird ebenfalls nicht unterstellt: GPLv3, Weitergabe, Versionspflege und Kompilierung sind zu prüfen, einschließlich der Grenze zwischen Adapter und abgeleitetem Programm.

## 4. Unveränderte Produktarchitektur und Datenverträge

- `site/`, QGIS und Strang B beschaffen und harmonisieren Standorte; CityGML-Refactoring bleibt eine unabhängige Wartungsaufgabe. Minimalstandort und realer Export (z. B. Helios) werden früh hergestellt.
- Ein kanonisches Standortpaket in `spec/` enthält CRS, Rasterursprung/-weite/-orientierung, Höhenbezug, Gelände, Gebäude, exponierte Flächen, Material-IDs, Kronenhöhe/-ansatz, LAD/LAI und Datenherkunft je Eigenschaft. Adapter erzeugen PALM-Static-Driver oder andere benötigte Formate ohne Standortdaten in physikalische Module hineinzucodieren.
- Ein meteorologischer Vertrag enthält Ort, Zeitzone, Intervalle/Einheiten, Ta, RH, Druck, Strahlung, Niederschlag, Wind, Richtung und Mess-/Bezugsniveau; fehlende Werte bleiben sichtbar. PALM-Dynamic-Driver bzw. reduzierte Forcing-Schnittstelle werden daraus erzeugt. `forcing` liest nicht still Initialzustände oder Rezeptorgeometrie ein.
- `initialization`, `receivers`, `scenario`, `audit` und die Ergebnis-/Provenienzschnittstellen bleiben eigenständige Aufgaben. Wetter, thermische Anfangsprofile, Wasserzustände, Empfänger und thermische Randreservoire werden nicht vermischt.
- Webanwendung und Python-/CLI-Zugang verwenden dasselbe Recheninterface. Szenarioversionen, unabhängige Gruppenstände, Änderungshistorie und reproduzierbare Ergebniszuordnung sind von der Entscheidung A/B/C/D unabhängig.
- SOLWEIG + URock + SpatialTC bleiben **externe Referenz-/Diagnosekette**, nicht der neue Haupt-Physikkern. URock bleibt optional; PET/UTCI benötigen sauber deklarierten Referenz- bzw. lokalen Wind und Umrechnungen.

## 5. Physikalische Verträge, unabhängig von Implementierungsquelle

Boden und Gebäudebauteile nutzen die jeweils in PALM dokumentierten Oberflächen-/Schichtbilanzen, Material- und Wasserzustände. Physikalische Flüsse werden an der richtigen Oberfläche und mit einheitlichen Vorzeichen bilanziert; die Strahlungsberechnung erzeugt nicht denselben absorbierten Fluss für alle Empfängertypen. Die lokale Lufttemperatur und der lokale Wind sind **keine** prognostizierten Ergebnisse eines reduzierten Modells, solange nicht ein entsprechend geprüfter Luft-/Strömungszweig tatsächlich aktiv ist. Bäume können Strahlung und – nur bei belegter Modellkopplung – Verdunstung verändern. Eine vorgeschriebene Blatttemperatur oder Referenzanströmung ist ein offengelegter Grenzfall, keine simulierte Rückkopplung.

Temperaturen/Wasserzustände werden bei der dynamischen Kopplung konsistent fortgeschrieben; langwellige Emissionen und Austauschgrößen müssen aktualisiert werden, während unveränderte Sichtgeometrie wiederverwendbar bleibt. Geometrie-, optische, Material- und Empfängeränderungen haben getrennte Cache-Invalidierungsregeln. Nicht konvergierte Schritte und relevante Bilanzfehler sperren die jeweils betroffenen Rechnungen, nicht die gesamte Projektentwicklung.

## 5a. Bestehende Verfahrensentscheidungen bleiben Kandidaten

Die PALM-Priorität verlangt eine Wiederverwendungsprüfung, kein Verwerfen begründeter Erkenntnisse. Der [physikalische Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md), die [Bausteinzuordnung](literatur/zuordnung-bausteine.md) und die [Codefundstellen](literatur/codefundstellen.md) bleiben gültig. Insbesondere bleiben Kandidaten: die DOE-2-Routine `rah_doe2` aus PALM-SLUrb für Fassaden, die TEB-Austauschkette für horizontale Flächen, die Windschließung `reference_exposed` als deklarierte externe Ersatzgröße und `T_leaf = T_air` als Kronengrenzfall. P0.4 entscheidet je Baustein, ob die jeweilige PALM-Routine selbst aufgerufen, über einen Adapter genutzt oder algorithmisch übernommen wird. Dabei ist ausdrücklich zu vergleichen: PALM-USM/BSM rechnet aufwärts gerichtete Flächen mit der LSM-Formulierung und vertikale Flächen mit einer TUF-3D-Formulierung aus lokalem Wind ([Prüfnotiz](literatur/pruefnotiz-offene-verfahren.md)); der Zustandsvertrag wählt bisher TEB bzw. DOE-2. Beide Wege sind PALM- bzw. quelloffene Verfahren; die Wahl wird begründet, nicht stillschweigend gewechselt.

## 6. Maßstab: Rechenzeit, Genauigkeit, Reproduzierbarkeit

Benchmarkpflicht: freie Szene, Gebäudeschlucht und Baumszene, danach ein realer Schulhof; 100 × 100 m und 300 × 200 m bei 1 m; Tagesgang und reproduzierbare Ist-/Plan-Änderung. Auf identischer dokumentierter Hardware messen: Setup/Build, Preprocessing, Initialisierung/RTM-Geometrie, Spin-up, Integration, Ausgabe, Peak-RAM, Erst- und Folgelauf, Materialwechsel versus Baumpflanzung. Vergleich von Voll-PALM-RANS/ggf. LES, reduzierter Variante und Referenzverfahren nur bei konsistenten Eingaben, Modellen und Ausgabegrößen. Unterrichtsziel ≤ 10 min pro Tageslauf auf Zielhardware ist **vorläufiges Produktziel**, kein bereits nachgewiesener Benchmark; interaktive Sekundenantworten sind gesondert zu begründen.

Prüfungen umfassen analytische/numerische Modulprüfungen, Energiebilanz und Wasserbilanz, Reproduzierbarkeit, Zeitschritt- und Rasterkonvergenz sowie passende Messfälle (Göteborg für Tmrt/Kronen; DWD bei passender Bodenphysik). SOLWEIG/ENVI-met sind Modellvergleiche, keine Messvalidierung. Landsat-Thermaldaten dienen nur zur großräumigen Plausibilität, nicht zur Einzelmaßnahme auf 1-m-Zellen.

## 7. Verbindliche Arbeitsreihenfolge

1. PALM-Version, Rechenpfad und Quellabhängigkeiten von USM/BSM + RTM + LSM + PCM + BIO fixieren; Voll-PALM-Konfiguration real ausführbar machen und Performance prüfen.
2. **Entkopplungs-Audit und Offline-Prototyp** durchführen; Ergebnisse als belegte Entscheidungen und Blocker festhalten. Parallel Standortvertrag, Minimalimport, Antrieb, Szenarioverwaltung und gemeinsame Prüfautomatisierung aufbauen.
3. Falls machbar: PALM-basierte reduzierte Kopplung herstellen, einschließlich Wärme-/Wasser-/Strahlungs- und Komfortintegration. Falls nicht: fachbausteinweise begründete Ersatzwege wählen.
4. Ist-/Plan-Läufe, Leistungsprofile, Integrationsprüfungen, empirische Validierung und begründete Erweiterungen durchführen.

Die detaillierte Abfolge steht in [umsetzungsfolge.md](umsetzungsfolge.md). Die Einzelbausteine einschließlich historischer Identifikatoren stehen in [ausbauliste-physik.md](ausbauliste-physik.md). Die unveränderte Vorgängerplanung bleibt als [Legacy-Backup](legacy_planung/) erhalten. **Kein erneuter Legacy-Schritt 0.** ADR 0001 bleibt für das Einfrieren von v0.8 und die Strangtrennung wirksam; Neubau-Vorgaben ersetzt [ADR 0002](adr/0002-palm-vorrang.md).

## Quellgrundlagen und Grenzen

Belege: [Maronga et al. 2020 (PALM 6.0)](literatur/literatur.md#maronga2020); [Resler et al. 2017 (USM)](literatur/literatur.md#resler2017); [Krč et al. 2021 (RTM/PCM)](literatur/literatur.md#kurc2021); [Gehrke et al. 2021 (LSM)](literatur/literatur.md#gehrke2021); [Fröhlich & Matzarakis 2020 (BIO)](literatur/literatur.md#froehlich2020palm); [Karttunen et al. 2025 (SLUrb, nicht gebäudeauflösend)](literatur/literatur.md#karttunen2025slurb); [Krč et al. 2026 (PALM-meteo; „offline“ bezeichnet dort Antriebsdateien für das vollständige Modell)](literatur/literatur.md#krc2026meteo); [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101). Online-Dokumentation und Konferenzabstract: [PALM-Dokumentation](literatur/literatur.md#palm_docs); [technische Dokumentation](literatur/literatur.md#palm_trac_tec); [SLUrb-Dokumentation](literatur/literatur.md#palm_slurb_docs); [PMC26-Abstracts zur PCM/LSM-Kopplung](literatur/literatur.md#pmc26_abstracts) (Inhalte dieser vier Seiten **ZU PRÜFEN**). Diese Quellen begründen den Audit, **nicht** schon die Machbarkeit einer unabhängigen Modulausführung.
