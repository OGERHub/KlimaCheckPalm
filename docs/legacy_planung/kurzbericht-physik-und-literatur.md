# Kurzbericht: vervollständigte Physikdokumentation

Stand: 10.11.2026; Ausgangscommit
`6075e9350a8b8a60ccb1e27ca7fcd02861730ced`, ergänzt um die DOCX und die
Dokumentationsänderungen im Arbeitsbaum. Keine neuen Modellläufe durchgeführt.

Die DOCX enthält die ausführliche Ausbauliste. Sie liegt jetzt vollständig als
[Markdown](ausbauliste-physik.md) vor. Die [Zuordnung](literatur/zuordnung-bausteine.md)
führt alle 54 Einzelkennungen und Q1–Q5 mit Verfahren, Quellen,
Implementierungsbezug und Prüfaufgabe. Das
[Modell- und Implementierungsziel](modell-und-implementierungsziel.md) legt
den Zusammenhang zur ROADMAP und zu den Modulen fest.

**Korrigierte fachliche Einordnung:** Die offenen Codes bilden zahlreiche
Verfahren konkret ab. Aus zuvor nicht gelesenen Quellen durfte keine
allgemeine fachliche Lücke abgeleitet werden. PALM-USM berechnet den
Wärmeübergang zustandsabhängig; PALM-SLUrb bietet mehrere Fassadenvarianten;
TEB enthält konkrete Austauschzweige. Thermische Materialtabellen stehen
in PALM-LSM/SLUrb. Die [Codefundstellen](literatur/codefundstellen.md)
enthalten Dateien, Routinen, geprüfte Commits und den jeweiligen Prüfumfang.

Die konkrete QGIS-Referenzkette ist **SOLWEIG + URock + SpatialTC**:
Strahlung/Tmrt, diagnostischer Wind und Komfort. URock benötigt keinen eigenen
LES-/RANS-Löser in KlimaCheck. Der geprüfte SpatialTC-Code unterstützt PET,
UTCI und COMFA, obwohl die ältere Handbuchseite noch nur PET nennt. Die
Windhöhe und die UTCI-Umrechnung werden als ausdrückliche Eingaben behandelt.

Auch die Göteborg-Verfügbarkeit ist konkret belegt: Für Kronenhuset, Gustav
Adolfs torg und GVC wurden öffentliche Mess-CSVs geöffnet. Die
[Prüfnotiz](literatur/pruefnotiz-goeteborg.md) nennt Dateien und Quellstand.
Aufbereitung, Zeitbezug und Nutzungsbedingungen gehören zur Einrichtung des
Prüffalls. Sie rechtfertigen keine Behauptung, es gebe keine verfügbaren Daten.

Die [Bibliothek](literatur/literatur.md) wurde um zentrale Primärbeschreibungen
und Implementierungsbelege ergänzt. Zahlreiche veraltete Metadatenvermerke
wurden anhand von Verlags-/Projektquellen berichtigt. BibTeX und APA-Ansicht
werden nun gemeinsam gepflegt; verbleibende Prüfvermerke entstehen aus den
tatsächlich noch offenen Feldern und sind am Ende der Literaturdatei verlinkt.
Bibliografische Vollständigkeit wird nicht mit Volltextprüfung gleichgesetzt.

**Fortgeschriebene Umsetzung nach den Nutzerkorrekturen:**

1. Datenvertrag und Minimalstandort: kleine Prüffälle, meteorologischer Antrieb
   und realer Export. CityGML-Refactoring läuft unabhängig; Initialisierung und
   Auswertegeometrie bleiben eigene Aufgaben.
2. Geometrie, Kronen und Strahlung: sofortige analytische Tests und Benchmarks
   für 100 × 100 m sowie 300 × 200 m bei 1 m Auflösung; Wiederverwendung und
   empfängerabhängige Flüsse; früher technischer Ist-/Plan-Durchlauf.
3. Materialmodell einschließlich niedriger Vegetation, Leitung, Konvektion
   und Wasserhaushalt als getrennt prüfbare Komponenten entwickeln.
4. Dynamischen Kern mit gemeinsamem Zeitschritt, Temperatur-Rückkopplung,
   Anfangszuständen, Iterationskriterien und Energie-/Wasserabschluss ergänzen.
5. Vollständige Ist-/Plan-Anwendung mit Komfort und Referenzwind herstellen;
   Szenarioverwaltung/Gruppenisolation kann parallel entstehen. URock ist optional.
6. Vollständige Tmrt-Prognose gegen Göteborg und gekoppelte Bodenphysik gegen
   passende DWD-Fälle validieren. Cabauw/Urban-PLUMBER nur bei passendem
   Flächenbezug, sonst als begrenzte Parameterisierungsprüfung nutzen.

Dies ist keine globale Freigabekette. Es gibt keinen erneuten Legacy-Schritt 0.
Tests und Benchmarks erhalten automatische gemeinsame Protokolle. Technische
Fehler und fehlerhafte Bilanzen sperren betroffene Rechnungen. Numerische
Ungenauigkeiten werden gegen Toleranzen beurteilt; verfehlte empirische
Gütewerte begrenzen den Aussagebereich und stoppen keine unabhängige Arbeit.
Details: [Umsetzungsfolge](umsetzungsfolge.md).

**Weitere fachliche Präzisierung:** Der
[Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md) beschreibt jetzt
die meteorologischen Eingänge der vollständigen TEB-Austauschkette und der
versionierten DOE-2-Routine. Die erste Windschließung ist ausdrücklich eine
ungeschützte Referenzanströmung; Hintergrund-Ta ersetzt vorerst Schlucht-Ta.
Blätter folgen auch im dynamischen Modell zunächst `T_leaf = T_air`, mit
eigener Randenergiebuchung und Sensitivitätsprüfung. Prognostische
Schichttemperaturen, speicherlose Außengrenzfläche, untere Randbedingungen,
Anfangszustände und Film-/Bodenwasserspeicher sind gemeinsam spezifiziert.
Lokale Luftabkühlung und Ventilationsänderungen werden damit nicht behauptet.
Dynamisches Gebiet, Geometriekontext und Strahlungsreichweite sind getrennt;
Temperaturänderungen erfordern neue Flüsse, keine neuen Sichtfaktoren.
Landsat ist wegen der nativen thermischen 100-m-Auflösung auf größere
homogene Flächen bzw. großräumige Plausibilität beschränkt. Die sechs Stufen
und die frühe Leistungsprüfung bleiben bestehen.

Die Dokumentation beschreibt damit vorhandene Verfahren und die noch zu
leistende Integration. Ein neuer lauffähiger oder messvalidierter
KlimaCheck-Kern wird nicht behauptet. Legacy-Code und DOCX blieben unverändert.
