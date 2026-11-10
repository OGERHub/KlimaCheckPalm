# Konkrete Umsetzungsfolge

Fortgeschrieben am 10.11.2026 nach den Nutzerkorrekturen. Verbindliche Bezüge:
[ROADMAP](../ROADMAP.md), [Modellziel](modell-und-implementierungsziel.md),
[Bausteinzuordnung](literatur/zuordnung-bausteine.md).
Die Eingangsgrößen, Zustände, Gleichungen und Näherungen legt der
[physikalische Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md) fest.
Die genannten neuen Module und Prüfläufe sind Umsetzungsvorhaben.

Die sechs Stufen beschreiben fachliche Abhängigkeiten. Sie bilden keine
projektweite Freigabekette. Komponenten mit erfüllten Eingangsverträgen können
unabhängig entwickelt werden. Legacy ist eingefroren; es gibt keinen erneuten
Legacy-Schritt 0. Eine konkrete Übernahme wird gezielt gegen ihre Quelle geprüft.

## 1 – Datenvertrag und Minimalstandort

**Arbeitsergebnisse:**

- `spec/standortpaket.schema.json` und Validator in `core/klimacheck/io/`:
  CRS, Rasterursprung, Zellgröße, Nordrichtung, absolute/relative Höhen,
  Materialien und Datenherkunft nach dem Standortvertrag prüfen.
- Kleine, vollständig definierte Prüfpakete mit freier Fläche, Gebäude und
  Krone. Ihre Zahlen sind deklarierte Testeingaben, keine Messungen.
- `forcing.py`: vorhandene Wetter-/Sonnenstandsroutinen an den Vertrag
  anbinden; zuerst den festgelegten Eingang unterstützen, weitere Formate
  über getrennte Adapter. Intervalle, Strahlungseinheiten, Feuchte, Druck
  und Windbezug explizit führen.
- Mit einem vorhandenen Standortimport einen realen Export erzeugen und
  prüfen, beispielsweise für Helios. Dafür ist kein vorheriger Umbau aller
  CityGML-Module erforderlich. Deren Zusammenführung bleibt eine unabhängige
  Wartungsarbeit in Strang B.

**Komponententests:** Gültiges Minimalpaket; falsches CRS, Rasterversatz,
fehlende Pflichtmetadaten, Materialzuordnung und NoData. Wetterwerte gegen
Rohzeilen, Intervallenergie gegen mittleren Fluss, Zeitzonen-/Nachtfälle und
unabhängige Sonnenstandsreferenzen prüfen.

**Schnittstellengrenzen:** Der Wettereinleser liefert Meteorologie.
Anfangstemperaturen, Wasserzustände und Vorlauf gehören zu `initialization.py`
und später zum dynamischen Kern. Position, Höhe, Orientierung und Körperform
von Auswertepunkten gehören zu `receivers.py`. Windmesshöhe bleibt dagegen
notwendige Metainformation des meteorologischen Eingangs.

**Ergebnis:** Lesbarer Minimalstandort und Antrieb sowie anschließend ein
realer Export. Ein fehlender Realexport blockiert dessen Integrationstest,
aber nicht analytische Komponentenprüfungen auf definierten Prüfszenen.

## 2 – Geometrie, Vegetation und Strahlung

**Arbeitsergebnisse:**

- `grid.py`, `geometry.py`: variable metrische Raster, exponierte Boden-,
  Dach- und Fassadenflächen, DDA-Strahlwege und explizite Randklassifikation.
  Dynamische Flächenmaske, geometrischen Außenkontext und Strahlungsreichweite
  getrennt führen. Außenobjekte verschatten den Schulhof, ohne selbst zwingend
  dynamisch berechnet zu werden; ihre Temperaturen sind deklarierte Randwerte.
- `vegetation.py`: Kronenansatz, LAD und optionales Clumping in einer
  gemeinsamen Darstellung für Bestand und Maßnahmen. Niedrige Vegetation
  gehört zum Material-/Oberflächenmodell, nicht zu zusätzlichen Kronenvolumina.
- `radiation.py` und `receivers.py`: gemeinsame Strahlungsfelder,
  Sichtbeziehungen und Flächentemperaturquellen. Boden und Fassaden erhalten
  die zu ihrer Orientierung und ihren Materialeigenschaften gehörenden
  Flüsse; Personen erhalten Körpergewichtung, Absorption und Direktprojektion.
  Gemeinsam genutzte Strahlung bedeutet nicht identische Empfängerflüsse.
- Wiederverwendung von Geometrie und Sichtbeziehungen: Bei unveränderter
  Geometrie bleiben diese erhalten. Materialänderung, veränderte LAD,
  Beobachterhöhe und Baum-/Gebäudeeingriffe invalidieren die jeweils
  betroffenen optischen, empfängerbezogenen oder geometrischen Daten.
  Temperaturänderungen erhalten die Sichtbeziehungen, erfordern aber neue
  LW-Quellen und Flüsse; Sonnenstände bestimmen die direkte Abschattung.

**Kronenzustand:** Im dynamischen Basismodell gilt `T_leaf = T_air` aus dem
Antrieb, mit dokumentierter Emissivität. Die Nettoenergie der vorgeschriebenen
Krone wird als Randreservoir gebucht. Blatt-Temperatursensitivität prüfen;
keine stillschweigende prognostische Blattbilanz oder Transpiration annehmen.

**Sofortige Tests:** Analytische Strahl-/Prismenschnitte, Flächenbilanz,
Beer-Lambert-Säule, Blattflächenerhaltung, freie Ebene, Schlucht und isothermer
Hohlraum. SW/LW-Abschluss, Reziprozität, Winkel-/Rasterkonvergenz sowie
unterschiedliche Flüsse für horizontale Fläche, Fassade und Person prüfen.
Cache-Ergebnisse gegen vollständige Neuberechnung vergleichen.

**Unmittelbare Leistungsprüfung:** Sobald Geometrie und Strahlung ausführbar
sind, Benchmarks für **100 × 100 m** und **300 × 200 m**, jeweils **1 m
Auflösung**, ausführen. Festgelegte Szenen, Richtungsauflösung, Hardware,
Threadzahl, Laufzeit und Spitzen-Arbeitsspeicher automatisch speichern.
Geometrieaufbau, Sichtbeziehungen und Strahlungsschritt getrennt messen;
Erstlauf, Wiederholung, Materialwechsel und Geometrieeingriff unterscheiden.
Die Maße sind Prüfvorgaben, keine bereits gemessenen Ergebnisse.

**Frühe Integration:** Auf dem Minimalstandort bereits Ist und Plan durch
Einlesen → Geometrie → Strahlung → Empfängerauswertung → Vergleich führen.
Vorgegebene Oberflächen-/Blatttemperaturen und Referenzwind sind ausdrücklich
Randbedingungen des technischen Tests. Dieser Lauf ist noch keine dynamische
Temperaturprognose oder empirische Validierung. PET/UTCI können mit echtem
Komfortrechner und vorgegebenem Referenzwind bereits angeschlossen werden.

## 3 – Oberflächenphysik

Die folgenden Bausteine werden getrennt entwickelt und geprüft:

- `materials.py`: PALM-LSM-/SLUrb-Parameter und optische Quellen in den
  Katalog übernehmen beziehungsweise zuordnen. Schichten, Wärmeleitfähigkeit,
  volumetrische Wärmekapazität, Emissivität, Albedo und niedrige Vegetation
  mit Herkunft führen; gegen Originaltabellen und Einheiten prüfen.
- `conduction.py`: gemeinsamer impliziter 1D-Löser für Boden und Bauteile
  nach den zugeordneten microclimc-/PALM-Verfahren. Periodenlösung mit den
  ROADMAP-Zielen sowie asymmetrische Mehrschicht- und Zeitschrittfälle prüfen.
- `convection.py`: für horizontale Flächen die vollständige TEB-Kette
  `SURFACE_RI`/`SURFACE_CD`/`SURFACE_AERO_COND` mit MASC95 als Option für
  `z0h`; für Fassaden `rah_doe2` aus dem festgelegten PALM-SLUrb-Code.
  Windschließung, virtuelle Referenzhöhen, Hintergrundluft statt Schluchtluft,
  Widerstandsberechnung und Schwachwindbehandlung gemäß Zustandsvertrag
  implementieren. Der Basismodus nutzt `U_eff = U_ref` als ausdrücklich
  ungeschützte Referenzanströmung; er prognostiziert keine lokale Abschirmung.
  Gegen unabhängige
  Referenzberechnung bzw. Originalroutine und Grenzfälle für Wind,
  Temperaturdifferenz und Stabilität prüfen. Wärmeübergang benötigt keine
  vorherige Implementierung des Wasserhaushalts.
- `water.py`: Speicherung, Niederschlag/Bewässerung, Abfluss und
  wasserbegrenzte Verdunstung. Definierte Zuflüsse, trockene/nasse Grenzfälle
  und Wasserabschluss prüfen. Für isolierte Prüfungen sind vorgegebene
  meteorologische und aerodynamische Randwerte zulässig.

**Ergebnis:** Geprüfte Komponenten mit expliziten Fluss-/Zustandsverträgen.
Ihre getrennte Prüfung ersetzt noch nicht die Prüfung der dynamischen Kopplung.
Cabauw oder Urban-PLUMBER sind dafür keine obligatorischen Vorbedingungen.

## 4 – Dynamischer Modellkern

**Arbeitsergebnis:** `model.py` führt Strahlung, Wärmeleitung, Konvektion und
Verdunstung auf einer gemeinsamen Zeitachse zusammen. `initialization.py`
setzt Temperaturprofile, Wasserspeicher und gegebenenfalls Vorlauf;
`audit.py` bewertet Residuen und Gesamtbilanzen.

**Verbindlicher Zustand:** Prognostisch sind zellzentrierte
Materialschichttemperaturen sowie geeignete Film-/Bodenwasserspeicher.
Die äußere Grenzfläche ist speicherlos: `0 = R_n - H - LE - G`.
Die oberste Materialschicht enthält ihre Wärmekapazität genau einmal.
Schichtgleichungen werden mit Rückwärts-Euler gelöst; Boden erhält einen
deklarierten Tiefenrand, Wand/Dach einen Innenrand mit Übergangswiderstand.
Blätter bleiben an `T_air` gebunden. Initialisierung, Vorlauf, verfügbare
Wassermengen und gemeinsam iterierte Gleichungen sind im
[Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md) vollständig zugeordnet.

**Ein tatsächlicher Zeitschritt:**

1. Antriebswerte für das gemeinsame Zeitintervall lesen und mit der korrekten
   Energie-/Zeitkonvention aufbereiten. Geometrie/Sichtbeziehungen wiederverwenden,
   soweit der Szenariostand das erlaubt.
2. Mit einer Temperatur-/Wasserzustandsschätzung die Strahlungsflüsse je
   Oberfläche berechnen. Langwellige Emissionen hängen von den aktuellen
   Oberflächentemperaturen ab.
3. Konvektion, Verdunstung und implizite Wärmeleitung mit diesen Zuständen
   auswerten; neue Oberflächentemperaturen bestimmen. Verdunstung ist durch
   den konsistenten verfügbaren Wasservorrat begrenzt.
4. Mit den geänderten Temperaturen die Langwelle und zustandsabhängigen
   Flüsse erneut berechnen. Bis zu den vorgegebenen Temperatur-, Energie-
   und Wasserresiduen iterieren. Je Iteration werden Versuchszustände vom
   selben akzeptierten Anfangszustand abgeleitet; Wasser wird nicht mehrfach
   pro Iteration entnommen.
5. Erst den konvergierten Zustand für das Intervall übernehmen und die
   Empfänger-/Komfortgrößen für dessen definierten Auswertezeitpunkt berechnen.

Der konfigurierbare Zeitschritt `dt_s`, maximale Iterationszahl,
Temperaturänderungstoleranz sowie absolute und relative Energie-/Wassertoleranzen
gehören zur Laufkonfiguration. Relative Residuen haben einen definierten
Nenner, damit Nullflussfälle sinnvoll prüfbar bleiben. Speicherterme,
Leitungsflüsse, fühlbare/latente Flüsse und Randexporte werden mit einheitlichen
Vorzeichen und Flächen-/Volumenbezügen genau einmal bilanziert.

**Tests:** Geschlossener isothermer Fall, definierte transiente Anregung,
Feuchte-/Trockenfall, unterschiedliche Anfangszustände und Verfeinerung des
gemeinsamen Zeitschritts. Temperatur-, Wasser- und Energieentwicklung gegen
analytische Lösungen/Identitäten prüfen, soweit diese für den Fall gelten;
gekoppelte Ergebnisse zusätzlich auf numerische Konvergenz prüfen.
Nicht konvergierte Schritte werden gekennzeichnet und nicht still als
freigegebene Simulation ausgegeben. Das betrifft den Lauf und abhängige
Ergebnisse, nicht unabhängige Entwicklungsarbeiten.

## 5 – Ist-/Plan-Anwendung

**Arbeitsergebnis:** Den frühen technischen Durchlauf aus Stufe 2 auf die
dynamisch gekoppelte Simulation umstellen. Tagesläufe, Tmrt, PET/UTCI,
Oberflächentemperaturen und Szenariodifferenzen gemeinsam ausgeben.

Szenariokennungen, Änderungshistorie, Ergebniszuordnung und getrennte
Gruppenzustände können schon parallel zu Stufe 1/2 entstehen. Sie warten
nicht auf empirische Modellvalidierung. Ihre frühen Tests arbeiten mit
klar bezeichneten Eingaben und prüfen keine erfundenen Physikwerte.

**Tests:** Baumänderung wirkt auf Boden und Person, jedoch mit ihren
jeweiligen Flüssen; Material-/Vegetationsänderung wirkt über Strahlung,
Speicherung und gegebenenfalls Verdunstung. Identische Eingaben liefern
reproduzierbare Ergebnisse. Gruppen verändern einander nicht. Komforttests
verwenden die tatsächliche Indeximplementierung und dokumentierte Windhöhen.

**Leistung:** Die beiden frühen Benchmarks fortführen und zusätzlich den
vollständigen realen Standortlauf messen; Kosten der Zeitintegration und von
Szenarioänderungen ausweisen. PET/UTCI können Referenzwind nutzen. URock ist
eine optionale spätere Windquelle und keine Bedingung für diesen Durchlauf.

**Aussagegrenze:** Lufttemperatur und Feuchte bleiben vorgegeben; die
Grundvariante prognostiziert deren lokale Maßnahmenänderung nicht. UTCI nutzt
standardmäßig meteorologischen 10-m-Referenzwind, PET den deklarierten
Auswertewind. Komfortänderungen dürfen nicht als mitberechnete lokale
Luftabkühlung oder veränderte Ventilation ausgegeben werden.

## 6 – Empirische Validierung und Erweiterungen

Messdaten werden eingesetzt, wenn die zu prüfenden Randbedingungen und
Modellgrößen fachlich zusammenpassen:

- **Göteborg:** vollständige Tmrt-Prognose aus Antrieb, Geometrie,
  Vegetation und thermischen Oberflächenzuständen prüfen. Ein isolierter
  Strahlungstest mit vorgegebenen Temperaturen ist kein Ersatz dafür.
- **DWD-Bodentemperaturen:** gekoppelte Bodenphysik einschließlich
  Oberflächenenergiebilanz und passender Boden-/Wasserzustände prüfen;
  nicht nur einen Leiter bei vorgegebener Oberfläche mit Messdaten vergleichen.
- **Cabauw und Urban-PLUMBER:** nur bei passendem Landbedeckungs-/Fluss-Fußabdruck
  für Modellvalidierung verwenden. Andernfalls auf ausdrücklich begrenzte
  Parameterisierungsprüfungen beschränken und den Aussageumfang benennen.
- Steinmühle/ENVI-met bleibt ein Modellvergleich. Landsat 8/9 liefert wegen
  etwa 100 m nativer thermischer Auflösung (auf 30 m resampelt) keine
  räumlich differenzierte Maßnahmenvalidierung eines 100 × 100-m-Schulhofs.
  Helios/Landsat kommt nur bei ausreichend großem homogenem Flächenbezug
  als bedingter Vergleich oder großräumige Plausibilisierung infrage.
  Einzelne Beläge/Maßnahmen benötigen lokale Temperaturmessungen;
  [USGS-Beleg und Vergleichsregeln](../spec/physikalischer-zustandsvertrag.md).

Bias, Fehlerbetrag, zeitlicher Verlauf und relevante Wetter-/Schattenklassen
berichten. Erreichte und verfehlte Messgüteziele begrenzen die belastbaren
Modellaussagen; ein verfehlter Zielwert blockiert nicht automatisch unabhängige
Entwicklung. Zusätzliche lokale Luftphysik, URock-Anbindung, Kronenverdunstung
und weitere Komplexität werden nach dem jeweiligen Bedarf ergänzt.

## Automatisierung und Fehlerklassen

Tests und Benchmarks erhalten einen gemeinsamen automatischen Berichtslauf
unter `validation/`: Metadaten einmal erfassen, Ergebnisse der betroffenen
Komponenten zuordnen und maschinenlesbaren Bericht sowie lesbare Kurzfassung
unter `validation/ergebnisse/<lauf_id>/` erzeugen. Datum, Commit/Arbeitsbaum,
Parameter, Eingaben/Referenzen, Versionen, Prüfsummen, Toleranzen, gemessene
Werte und Ressourcen werden automatisch aufgenommen. Keine manuelle
Wiederholung desselben Protokolls pro Arbeitspaket. Dieser Berichtslauf ist
noch zu implementieren; die bestehende Dokumentprüfung ist kein Physikprüfer.

| Befund | Konsequenz |
| --- | --- |
| Technischer Fehler: etwa falscher Zeitbezug, Rasterversatz, falsche Einheit oder fehlende notwendige Daten. | Betroffene Rechnung und darauf beruhende Aussagen nicht freigeben; unabhängige Komponentenarbeit fortsetzen. |
| Numerische Ungenauigkeit: etwa fehlende Konvergenz, zu grober Zeitschritt oder fehlerhafter Energie-/Wasserabschluss. | Betroffene Rechnung nachbessern oder ihren Genauigkeitsbereich begrenzen; keine kaschierenden Kappungen oder globale Entwicklungssperre. |
| Empirische Modellabweichung trotz technisch/numerisch korrektem Lauf. | Güte, Geltungsbereich und mögliche Ursachen ausweisen; Aussagen und Anwendung einschränken, unabhängige Arbeiten nicht automatisch blockieren. |

Eine wesentliche fehlerhafte Energiebilanz verhindert die Freigabe der
betroffenen Rechnung. Innerhalb der vorab definierten Toleranzen bewertete
numerische Restfehler werden quantitativ berichtet. Fehlende empirische
Eignung darf weder als technischer Fehler kaschiert noch als Validierungserfolg
umgedeutet werden.
