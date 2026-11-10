# Ausbauliste Physik (Strang A)

Arbeitsfassung vom 10.11.2026. Aus der DOCX-Ausbauliste übernommen; die DOCX
bleibt als Herkunftsdokument erhalten. Diese Markdown-Fassung wird weitergeführt.
Die aktuellen Verfahrensentscheidungen und Umsetzungsschritte stehen im
[Modell- und Implementierungsziel](modell-und-implementierungsziel.md);
die vollständigen Belege in der [Bausteinzuordnung](literatur/zuordnung-bausteine.md).

**Fortschreibung:** Q5 ist durch ADR 0001 entschieden. Die QGIS-Kette SOLWEIG +
URock + SpatialTC ist Referenz für Strahlung, diagnostischen Wind und Komfort.
Ein optionales diagnostisches Windfeld ergänzt damit den ursprünglichen
Verzicht auf ein räumliches Windfeld (LU3). Ein eigener LES-/RANS-Löser bleibt
außerhalb des Ziels. Parameterbeispiele der Vorlage sind noch keine
standortübergreifend freigegebenen Standardwerte. Die sechs aktuellen
Umsetzungsstufen stehen in [umsetzungsfolge.md](umsetzungsfolge.md); sie sind
fachliche Abhängigkeiten ohne globale Freigabekette. Legacy bleibt eingefroren.
Komponentenprüfungen und frühe Benchmarks beginnen sofort; vollständige
empirische Validierung folgt unter geeigneten Randbedingungen.
Die Eingangsgrößen, Temperatur-/Wasserzustände, Wind- und Kronennäherungen
sowie Gebiets-/Cache-Regeln legt der
[physikalische Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md) fest.

Nov 10, 2026 · @gisma

## Zweck und Lesart

Diese Liste geht jeden physikalischen Baustein von KlimaCheck v0.8 durch und sagt, was bleibt, was durch ein einfaches Standardverfahren ersetzt wird und woran es sich prüfen lässt. Ziel ist ein Modell, das an beliebigen Standorten läuft und schlicht bleibt: kein Strömungslöser, keine Komplexität ohne nachweisbaren Gewinn.

Maßstab: Komponenten erhalten unabhängige analytische/numerische Prüfungen. Empirische Modellgüte wird bei geeigneten Randbedingungen beurteilt und begrenzt den belegten Aussagebereich. Ein verfehlter Messgütewert stoppt keine unabhängige Entwicklung. Mehr Physik ist kein Ziel an sich.

## Kürzel

B behalten · E ersetzen durch ein Standardverfahren · N neu ergänzen · W bewusst weglassen

P1 Voraussetzung für Standortunabhängigkeit · P2 deutliche Verbesserung · P3 später oder optional

Aufwand: klein (Tage), mittel (1–2 Wochen), groß (mehr)

Quellenstand: Quelltext klimacheck-python-v0.8 (aus dem ZIP vom 28.10.2026), Prüfberichte v0.5/v0.6b/Schritt 2, technisches Handbuch v0.8. Die ursprünglichen Ersatzvorschläge werden in dieser Arbeitsfassung mit offenen Implementierungen und Primärquellen verknüpft; maßgebend sind Verfahrenszuordnung und Implementierungsziel.

## Querschnittsbefunde

Fünf Befunde betreffen das Modell als Ganzes und gehen den Einzelbausteinen vor. Q1 und Q2 sind die größten fachlichen Schwächen von v0.8; Q5 ist durch ADR 0001 entschieden.

Q1 · Zwei Strahlungswelten (E, P1). Die Bodentemperatur rechnet weiter der NetLogo-Kern (core.thermal_step): Kurzwelle als 850 · solar · (0,18 + 0,82 · (1 − shadow)) · (1 − albedo) mit 2D-Schattenprojektion, Bäume als Scheiben fester „Stärke“ (0,72, Hecken 0,58), Langwelle ohne Himmelssichtfaktor. Die 3D-Radiosity (solve_radiosity) berechnet absorbierte Kurzwelle und Netto-Langwelle auch für jede Bodenfläche, nutzt sie aber nur für Gebäude und Tmrt. Die Bodentemperaturen kommen aus einer unveränderten Kopie des Kerns (ground_timeline). Folge: Ein neu gesetzter 3D-Baum verschattet die Person, aber nicht den Boden unter sich; ein Schluchtboden kühlt nachts aus wie freies Feld. Abhilfe: eine Strahlungswelt, die Bodenbilanz wird von den 3D-Flüssen angetrieben.

Q2 · Bestandsvegetation fehlt in der 3D-Rechnung (E, P1). geometry.json ergibt nach dem Überlagern 8 Baum- und 359 Heckenpatches. Die 3D-Szene (build_scene) kennt nur Gebäude, und trace schwächt Strahlen nur an neu gesetzten LAD-Bäumen (zu Beginn leer) und zugewiesenen Simple Plants. Tmrt, PET und UTCI des Ausgangsschulhofs sind also ohne dessen Vegetation gerechnet. Die Bodentemperatur darunter kommt dagegen verschattet aus dem Kern. Abhilfe: siehe V1.

Q3 · Wetter und Sonne vierfach implementiert (E, P1). Denselben synthetischen Tag rechnen core.update_solar, envelope.weather, lad_radiation.solar_at und comfort.rh_at_hour jeweils selbst. Abhilfe: ein einziges Antriebsmodul, das alle anderen lesen (A1–A6).

Q4 · Räumliche Parameter in Patcheinheiten (E, P1). Der Kern rechnet viele Größen über Nachbarschaften fester Patchzahl: Vegetationseinfluss mit Radius 1,5 und 3,5 Patches, Wandnähe 2, Umschlossenheit 3, die Luftkopplung über direkte Nachbarn, die Schattenlänge in Patches. Bei 1 m/Patch heißt das 1,5–3,5 m, bei 2 m das Doppelte. Auf realen Rastern müssen alle diese Größen in Meter umgestellt oder durch die 3D-Geometrie ersetzt werden.

Q5 · Grundsatzentscheidung zum NetLogo-Kern (entschieden). ADR 0001 friert v0.8 unter legacy/ ein und legt den Neubau des standortfähigen Kerns fest. Die folgenden Bausteine werden auf dieser Grundlage ausgewählt und geprüft.

## A · Antrieb und Sonne

Der Antrieb ist der Baustein, der den Standortwechsel trägt: Ohne echte Sonnenbahn und echtes Wetter ist jeder Ort derselbe synthetische Tag. Alle sieben Punkte sind einfache, gut dokumentierte Standardverfahren.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| A1 Sonnenstand | Jahreszeit statt Datum; Sommer: Höhe 60° · sin, Azimut linear 90→270°, Tag fest 14 h | NOAA/Meeus aus Breite, Länge, Datum, Zeitzone, mit Refraktion | E · P1 · klein | Deklination an den Sonnenwenden, Tageslänge gegen Referenz |
| A2 Wetter | T und RH als Sinus je Jahreszeit (Sommer 25 ± 7 °C), GHI = 850 W/m² · sin | Stündliche Wetterdatei (EPW, DWD-Testreferenzjahr); Fallback Clear-Sky-Modell (z. B. Hottel mit Liu & Jordan) | E · P1 · mittel | Leser gegen Rohzeilen und Jahressummen |
| A3 Direkt/diffus | Erbs-Zerlegung der synthetischen GHI | Direkt- und Diffusstrahlung aus der Datei; Erbs nur als Fallback | B · P2 · klein | Energiekonsistenz GHI = DHI + DNI · sin h |
| A4 Gegenstrahlung | Kern: T_Himmel = T_Luft − (18 − 10 · solar); 3D: Brutsaert-ähnlich, ohne Wolken – zwei Formeln | Eine Formel: gemessene Gegenstrahlung aus der Datei, wo vorhanden, sonst Prata (1996) mit Bewölkung | E · P1 · klein | Gegen gemessene Gegenstrahlung (Lindenberg, Cabauw) |
| A5 Wind | Ein Skalar 2 m/s im Kern; PET 1,0 m/s und UTCI 2,0 m/s separat gesetzt | Stündlicher Referenzwind mit Höhe und Richtung; Fußgängerwind per dokumentiertem Profil oder diagnostischem URock-Windfeld | E · P2 · klein | Profil-/Höhenprüfung; bei URock die veröffentlichten Windkanalfälle und Massenbilanz |
| A6 Feuchte | RH-Sinus, räumlich homogen | Feuchte aus der Datei, weiter räumlich homogen | E · P2 · klein | mit A2 |
| A7 Start | Ein Tageslauf setzt um 0 Uhr alle Temperaturen auf die Lufttemperatur (prepare); Tiefentemperatur fest 24 °C (Sommer) | Vorlauf und Tiefentemperatur als Initialisierungsverfahren festlegen; ein Vortag ist eine zu prüfende Konfiguration | E · P2 · klein | Sensitivität gegenüber Anfangszuständen und Vorlauf prüfen; reale Folgetage müssen nicht periodisch sein |

Zu A4: Gemessene Gegenstrahlung ist jeder Parametrisierung vorzuziehen, wo die Wetterdatei sie führt. Welche Formel als Ersatz dient, entscheidet der Vergleich mit gemessener Gegenstrahlung (Lindenberg, Cabauw).

## G · Geometrie und Szene

Die 2,5D-Rasterwelt kann bleiben; sie passt zu dem, was Strang B liefern kann. Fest verdrahtet ist dagegen die Rastergröße, und die Strahlverfolgung hängt an einer Schrittweite.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| G1 Raster | N = 51 im Kern, von radiative_geometry und lad_radiation importiert; Indizes −25…+25 an vielen Stellen | Variables nx × ny, Zellgröße, Nordrichtung und CRS aus dem Standortpaket | E · P1 · mittel | Geometrie, Einheiten und analytische Fälle bei unterschiedlichen Rasterweiten prüfen |
| G2 Gebäude | Rasterprismen, Flachdach, Höhe je Zelle; Fassaden aus Höhensprüngen | Beibehalten; Dachform nur als Höhe je Zelle (aus LoD2 bzw. nDOM), keine Dreiecksnetze | B | Flächenbilanz der Szene |
| G3 Gelände | Eben, z = 0 | Optional Geländehöhe je Zelle als Teil der Prismengeometrie | N · P3 · mittel | SVF am Hang gegen analytischen Fall |
| G4 Gebietsrand | Strahlen, die das Gebiet verlassen, sehen freien Himmel; Gebäude außerhalb fehlen | Randzone mit Geometrie, nur für Verschattung und Sichtfaktoren, nicht ausgewertet; Breite nach Gebäudehöhe und tiefster ausgewerteter Sonnenhöhe | N · P2 · klein | SVF und Tmrt am Rand gegen Lauf mit breiterer Zone |
| G5 Strahlverfolgung | Punktmarsch mit Schritt 0,35 m, Quadratur 24 × 12; Konvergenz an 4 Punkten geprüft | Exakte Zelltraversierung (Voxel-DDA nach Amanatides & Woo 1987) statt Marsch: keine Schrittweite, keine übersprungenen schmalen Hindernisse | E · P1 · mittel | Treffer gegen feinen Marsch; Konvergenz von SVF und Tmrt auf einer realen Szene |

G5 ist zugleich eine Frage der Rechenzeit (N2): Die Kosten wachsen mit der Zahl der Zellen, und reale Schulhöfe haben ein Vielfaches der heutigen 2.601.

## K · Kurzwelle

Die 3D-Kurzwelle von v0.6b/v0.7 liefert eine Projektvorlage; ihre Verfahren werden im neuen Kern geprüft. Zu ersetzen ist die parallele NetLogo-Kurzwelle am Boden (Q1).

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| K1 Direktstrahlung | Ein Strahl je Fläche zur Sonne; Gebäude undurchsichtig, Kronen nach Beer-Lambert | Beibehalten | B | Göteborg: Kdown und Seitensensoren |
| K2 Diffuser Himmel | Isotrop über den Himmelssichtfaktor | Beibehalten; anisotroper Himmel (Perez) höchstens als Option | B · Perez P3 | Sensitivitätslauf isotrop gegen Perez |
| K3 Mehrfachreflexion | Lambert-Radiosity, iterativ (bis 80 Schritte, Toleranz 1e-7) | Beibehalten | B | Energieabschluss (Audit v0.6b) |
| K4 Glas | Transmission verlässt die Außenbilanz ins Gebäude; Reflexion diffus | Beibehalten; gerichtete Spiegelung nicht | B | – |
| K5 Bodenkurzwelle | Kern-Heuristik mit 2D-Schatten (Q1) | Absorbierte Kurzwelle je Bodenfläche aus solve_radiosity (absorbed_short) | E · P1 · mittel | Gleiche Szene: Summe absorbiert ≤ Einstrahlung; Schatten unter 3D-Baum am Boden sichtbar |
| K6 Wandstrahlung am Boden | Pauschal 38 · wall_exposure · solar · … W/m² auf wandnahe Patches | Entfällt mit K5: Reflexion von Wänden steckt in der Radiosity | E · P1 · mit K5 | – |

## L · Langwelle

Auch die 3D-Langwelle bleibt. Zu ersetzen ist die Langwelle des Kerns am Boden; zu ergänzen ist eine Kleinigkeit am Gebietsrand.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| L1 3D-Radiosity | Materialspezifische Emission, gegenseitiger Austausch, Himmel und Blätter als Quellen | Beibehalten | B | Isothermer Hohlraum: Netto null, Tmrt = Wandtemperatur |
| L2 Bodenlangwelle | Kern: ε σ (T_Himmel⁴ − T_s⁴), ohne Himmelssichtfaktor und ohne Wandstrahlung | Netto-Langwelle je Bodenfläche aus der 3D-Radiosity (net_long) | E · P1 · mit K5 | Nächtliche Abkühlung Schlucht gegen freie Fläche |
| L3 Blattstrahlung | Blätter strahlen schwarz bei meteorologischer Hintergrundluft | Im dynamischen Basismodell T_leaf = Hintergrund-Ta; dokumentierte Emissivität und Kronen-Randenergiebuchung | E · P3 · klein | – |
| L4 Emissionsgrade | NetLogo-Tabelle für Boden (0,92–0,98), ENVI-met-Werte für Gebäude | Beibehalten, in einem gemeinsamen Materialkatalog (S5) | B | – |
| L5 Fernfeld-Boden | Ein abwärts gerichteter Strahl, der das Gebiet verlässt, zählt als Himmel (trace: außerhalb → kein Treffer → Himmel) | Solche Strahlen als Fernfeld-Boden bei Boden- oder Lufttemperatur werten | N · P2 · klein | Dach am Gebietsrand: Langwellenbilanz mit und ohne Randzone |

L5 betrifft vor allem Dächer und Fassaden in Randnähe: Sie sehen heute nach unten einen kalten Himmel statt eines warmen Bodens.

## V · Vegetation

v0.8 hat drei Vegetationsdarstellungen nebeneinander, die nicht dieselbe Strahlung sehen. Der wichtigste Schritt ist eine einzige; der größte Hebel danach ist die Kronendichte als Eingabe, nicht das Verfahren.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| V1 Eine Darstellung | NetLogo-Bäume und -Hecken (2D-Schattenscheiben), 334 ENVI-met-3D-Profile, 36 Simple Plants mit 10 LAD-Schichten je Zelle | Je Zelle eine Vegetationssäule (Höhe, Kronenansatz, LAD-Profil oder -Klasse); Bibliotheksbäume werden in diese Säulen gerastert; alles wirkt in derselben Strahlverfolgung | E · P1 · mittel | Ausgangsschulhof: Tmrt unter Bestandsbäumen sinkt (Q2) |
| V2 Kronendichte | Extinktion LAD · 0,5, kein Clumping | Optionalen Clumping-Faktor Ω mit begründetem Wertebereich führen; Dichteklassen mit expliziter LAD/LAI und Herkunft festlegen | E · P1 · klein | Göteborg GVC (Hof mit Bäumen) |
| V3 Kronenansatz | In ENVI-met-Voxeln enthalten; Simple Plants: 10 gleiche Schichten ab Boden | Kronenansatzhöhe explizit je Säule | N · P2 · klein | Göteborg GVC mit und ohne Kronenansatz |
| V4 Blattenergie | Keine Blattbilanz in 3D; Baumverdunstung im Kern heuristisch | Verbindlich T_leaf = vorgegebene Hintergrund-Ta auch im dynamischen Basismodell; Nettoenergie als Randreservoir; spätere Blattbilanz/Transpiration ersetzt diese Näherung | B/E · P3 · klein | – |
| V5 Jahreszeit | ENVI-met-Saisonfaktoren importiert; Zuordnung fest (Sommer = Juli, Frühling/Herbst = April, Winter = Januar) | Monat aus dem Datum des Antriebs; Laubverlust im Winter über die Faktoren | E · P3 · klein | – |
| V6 Niedrige Vegetation | Rasen als Bodenmaterial; Simple Plants unter 0,8 m als 3D-Volumen | Unter etwa 1 m nur als Bodeneigenschaft (Albedo, Verdunstung, Rauigkeit), nicht als Volumen | E · P2 · klein | Cabauw: Grasbilanz |

Zu V2 und V6: Kronendichte ist eine wichtige, explizit zu führende Eingabe für Schatten und Tmrt. Niedrige Vegetation wird in der Grundvariante als Bodeneigenschaft parametrisiert. Das ist eine Modellvereinfachung und kein allgemeiner Fehlernachweis gegen volumetrische Vegetationsmodelle.

## S · Bodenoberfläche

Die Bodenbilanz des Kerns ist der schwächste physikalische Teil von v0.8: frei gewählte Wärmekapazitäten, ein sehr kleiner Wärmeübergang und Ratenbegrenzer, die das ausgleichen. Für alles gibt es einfache Standardverfahren.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| S1 Wärmeleitung | Zwei Knoten: Oberfläche mit 300–480 kJ/(m² K), Substrat relaxiert in 46–64 h auf feste Tiefentemperatur; Änderungsraten gekappt (Erwärmung 2,2–5,4 K/h, Abkühlung 2,8–7,8 K/h) | Implizite 1D-Leitung mit 8–12 Knoten, geometrisch gestreckt, Thomas-Algorithmus; Schichten je Belag (Belag, Unterbau, Boden); keine Kappung | E · P1 · mittel | Analytische Periodenlösung (Amplitude, Phase); Lindenberg Bodentemperatur 5–50 cm |
| S2 Wärmeübergang | ρ c_p · (0,0020 + 0,0015 √(u + 0,2)) / (1 + 0,55 · enclosed), also rund 5 W/(m² K) bei 2 m/s auf freier Fläche | Vollständige TEB-Austauschkette mit MASC95 als z0h-Option; explizite Referenzwindschließung, Messhöhen, Stabilität und Widerstand gemäß Zustandsvertrag; Kanda als Vergleich | E · P1 · klein | Urban-PLUMBER (H); Lindenberg |
| S3 Verdunstung | Eimermodell; Verdunstung heuristisch, gedeckelt auf 92 % der Strahlung, nachts × 0,35 | Eimer beibehalten; Verdunstung als Bulk-Formel ρ L β (q_sat(T_s) − q_a) / r_a, β aus dem Wasserstand, für Rasen mit Oberflächenwiderstand | E · P2 · mittel | Cabauw (H, LE, Bowen-Verhältnis) |
| S4 Wasserzufuhr | Niederschlag und Grundwasser standardmäßig 0 | Niederschlag aus dem Antrieb; Bewässerung in mm/h als Option | E · P3 · klein | Wasserbilanz geschlossen |
| S5 Materialkatalog | Kern: 6 Bodenmaterialien plus Sonderfälle; Strang B: 12 Codes; Gebäude: 4 Klassen | Ein Katalog: je Code Albedo, ε, Schichtaufbau (Dicke, λ, ρc), z0, Verdunstungsklasse, Herkunft; Wasser als einfache Mischschicht | E · P1 · klein | Jeder Code von Strang B hat einen Eintrag |

Zu S2: Historische Jürges-/McAdams-/Watmuff-Korrelationen werden nicht ohne Prüfung ihrer Messbedingungen und des enthaltenen Strahlungsanteils als reine Konvektion übernommen. Konkrete offene Austauschformeln und ihre Eingaben stehen in der Bausteinzuordnung und den PALM-/TEB-Codefundstellen. Eine pauschale Konstante für z0h wird nicht als allgemein belegter Materialwert ausgegeben.

## B · Gebäude

Ziel ist dieselbe 1D-Säule für Gebäudebauteile und Boden (S1). Die Wirkung der Schichtfolge wird unter passenden asymmetrischen Randbedingungen geprüft; der neue Löser ist noch nicht implementiert.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| B1 Bauteilthermik | Zwei Knoten: Oberfläche ≤ 10 mm und Speicher, aktive Tiefe 8–10 cm (Glas 12 mm), semi-implizit in 5-min-Schritten | Dieselbe 1D-Säule wie S1, Schichten aus Materialklasse plus Dämmschicht; die vier Klassen und der Dämmschalter bleiben | E · P2 · klein (mit S1) | Analytische Mehrschichtfälle; vertauschte Schichten unter asymmetrischen Randbedingungen; Legacy-check_layers ergänzend |
| B2 Wärmeübergang Fassade | 5 + 3 · u W/(m² K), unabhängig von Höhe und Lage | DOE-2 aus dem versionierten PALM-SLUrb-Code mit Hintergrund-Ta und explizitem U_eff aus Referenzwindschließung; keine implizite Schluchtluftprognose; Krayenhoff/Voogt als Vergleich | E · P2 · klein | Plausibilität; Konsistenz Höhe/Wind |
| B3 Innenraum | Fest 23 °C | Für 1-Tages-Läufe beibehalten; für mehrtägige Läufe ein Raumknoten je Gebäude (Einzonen-RC-Modell) | B · P3 | – |
| B4 Begrünung | Kern kennt Gründach und Grünwand (Heuristik); die vier 3D-Klassen nicht | Gründach als Materialklasse mit Substrat und Verdunstung wie S3; Grünfassade vorerst nicht | N · P3 · mittel | – |
| B5 Abwärme | Keine | In der Grundvariante deaktivieren und dokumentieren; bei relevanter Quelle als ausdrückliche Wärmezufuhr ergänzen | W | – |

Zu B2: Wind und Austauschbeiwert müssen auf dieselbe Höhe bezogen sein. Ein Fehler dort stürzt nicht ab, sondern verschiebt still alle fühlbaren Wärmeströme; ein Test prüft die Konsistenz.

## LU · Lokale Luft

Eine lokale Luftbilanz ist eine optionale Erweiterung ohne eigenen LES-/RANS-Löser. Verfügbare TEB-/PALM-SLUrb-Verfahren liefern Vorlagen; Schichthöhe, Austausch, Randwerte und gegebenenfalls Advektion müssen für die gewählte Variante festgelegt werden.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| LU1 Luftschicht | Relaxation je Patch: Kopplung an den Oberflächen-Fußabdruck, Laplace zu Nachbarpatches, vertikal zur Hintergrundluft; Zusatzterme für Wandlast, Wand- und Rasenkühlung; Rate gekappt auf 1,4–3,2 K/h | Optionale einschichtige Luftbilanz nach TEB/PALM-SLUrb-Konzepten; Volumen, Austausch und Randwerte festlegen; Advektion nur mit definiertem Wind-/Randfeld | E · P2 · mittel | Energieerhaltung; Sensitivität des Austauschkoeffizienten; Steinmühle gegen ENVI-met |
| LU2 Hintergrundluft | Synthetischer Tagesgang | Aus dem Antrieb, möglichst von einer städtischen Station | E · P2 · mit A2 | – |
| LU3 Windfeld | Keines | Optional diagnostisches Windfeld über URock bzw. importierte Windraster; kein eigener LES-/RANS-Löser. Bezugshöhen explizit führen. | N · Ausbauoption | URock-Windkanalfälle und Massenbilanz; gemeinsame Raster/Zeiten mit SOLWEIG und SpatialTC |
| LU4 Lokale Feuchte | Keine, Feuchte homogen | Weglassen; Feuchte homogen aus dem Antrieb | W | – |

Zu LU1: Absolutwerte und Szenariodifferenzen hängen von Austausch, Volumen und Randbedingungen ab. Ob die Differenzen robuster sind, wird durch Parametersensitivität geprüft und nicht vorausgesetzt.

Zu LU2: Die nächtliche Wärmeinsel entsteht im Maßstab der Stadt, über Kilometer, nicht auf Schulhofgröße. Die Hintergrundluft muss deshalb aus dem Antrieb kommen, möglichst von einer städtischen Station.

## M · Mensch: Tmrt, PET, UTCI

Die Tmrt-Rechnung von v0.7/v0.8 entspricht dem üblichen Verfahren und bleibt. Offen sind die numerische Prüfung von PET/UTCI und ihre Eingaben, die heute noch aus dem synthetischen Tag stammen.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| M1 Tmrt | Aus derselben Radiosity; Körpergewichtung 0,22 seitlich, 0,06 oben/unten; Direktstrahl über Projektionsfläche nach Jendritzky/VDI; α 0,70, ε 0,97; 1,1 m | Beibehalten | B | Göteborg: drei Orte, gemessene Tmrt und sechs Strahlungsrichtungen |
| M2 Bezugshöhe | Fest 1,1 m | Als Parameter; 1,1 m bleibt Standard, niedrigere Höhe für Kinder als dokumentierte Option | N · P3 · klein | – |
| M3 PET und UTCI | pythermalcomfort: PET nach MEMI (stehend, 1,2 met, 0,5 clo), UTCI; Referenzprüfung BLOCKED_DEPENDENCY | Beibehalten; Referenzprüfung auf dem Zielrechner nachholen; UTCI zusätzlich gegen veröffentlichte Referenzwerte prüfen | B · P1 · klein | check_pet_utci_v08.py; veröffentlichte UTCI-Referenzwerte |
| M4 Wind für PET/UTCI | Beide getrennt fest eingestellt (1,0 und 2,0 m/s) | UTCI mit 10-m-Wind aus dem Antrieb, PET mit daraus abgeleitetem Fußgängerwind (A5) | E · P2 · klein | – |
| M5 Feuchte für PET/UTCI | Eigener Sinus in comfort.rh_at_hour | Aus dem Antrieb (A6) | E · P2 · mit A6 | – |
| M6 Historische Größen | Hitzelastindex und alte Tmrt-Näherung | Nur im historischen Modus (Q5) | W im neuen Kern | Paritätstest |
| M7 Kinderphysiologie | Erwachsene Referenzperson | Weglassen, in der Handreichung benennen | W | – |

## N · Numerik und Rechenzeit

Für reale Standorte ist die Rechenzeit eine harte Randbedingung. Das für die Datenbeschaffung betrachtete Gebiet ist nicht mit der dynamisch simulierten Fläche gleichzusetzen. KlimaCheck modelliert in der Regel etwa 100 × 100 m (10.000 Zellen bei 1 m, 2.500 bei 2 m Rasterweite), gelegentlich etwa 300 × 200 m (60.000 bzw. 15.000 Zellen). Größere Ausschnitte können für die Datenbeschaffung sowie als geometrische Randzone für Verschattung und Sichtfaktoren benötigt werden, ohne dass dort die vollständige Oberflächen- und Luftphysik berechnet wird. Die Laufzeit für diese Modellgebiete ist noch zu messen.

| Nr | v0.8 heute | Empfehlung | Einstufung | Prüfung |
| --- | --- | --- | --- | --- |
| N1 Zeitschritt | Kern explizit 15 min; Bauteile semi-implizit 5 min; Radiosity alle 5 min neu gelöst | Gemeinsamer konfigurierbarer Rückwärts-Euler-Schritt; prognostische Schichttemperaturen, speicherlose Außenbilanz und Wasserzustände nach Zustandsvertrag; lokale Residuen und Iterationslimit | E · P1 · klein | Zeitschrittkonvergenz 15 / 5 / 1 min |
| N2 Rechenzeit | Sichtfaktoren einmal je Szene, Radiosity je Schritt, Tmrt je Abruf für alle Zellen | An der Helios-Szene messen; Zellgröße als Stellgröße; Sichtfaktoren speichern; Tmrt nur zu Auswertezeiten | N · P1 · mittel | Tageslauf in Unterrichtszeit (Vorschlag: ≤ 10 min auf einem Schulrechner) |
| N3 Energieaudit | Prüfungen von v0.6b für Strahlung | Lokale und Gesamtbilanz für Strahlung, Schichtwärme und Wasser; Kapazitäten einmal zählen; Innen-/Tiefenränder und vorgeschriebene Kronen-/Kontextreservoire buchen; lokale Luft erst in eigener Variante | B/N · P1 · klein | Restfehler je Schritt berichtet |
| N4 Sitzungen | Ein gemeinsamer Serverzustand | Keine Physik, aber Voraussetzung für Gruppenarbeit; gesondert lösen | – | – |

Zu N1: Linearisierung und nichtlineare Iteration werden anhand von Residuum und Zeitschrittkonvergenz beurteilt. Eine universelle Notwendigkeit von genau ein bis zwei Newton-Schritten bei einer bestimmten Schrittweite wird nicht behauptet.

## Bewusst weglassen

Diese Verfahren sind in ENVI-met oder PALM-4U vorhanden, würden KlimaCheck aber komplexer machen, ohne die Lehrfragen am Schulhof wesentlich zu verbessern. Sie bleiben draußen und werden in der Handreichung als Grenze benannt.

Eigener prognostischer Strömungslöser (LES, RANS). Ein diagnostisches räumliches Windfeld über URock oder importierte Raster ist dagegen als Ausbauoption vorgesehen.

Anisotroper Himmel als Vorgabe (höchstens Option, K2), spektrale Aufspaltung PAR/NIR, spiegelnde Glasreflexion

Blattenergiebilanz, Photosynthese (A-gs), Stomatadynamik, Streuung in Kronen

Mehrschichtiger Bodenwasserhaushalt nach Darcy bzw. Clapp-Hornberger (Eimermodell reicht für Tagesläufe)

Innenraumklima und Energiebedarf, Abwärme, Phasenwechselmaterialien

Grünfassade als eigene Bilanz, Wasserflächen mit Strahlungsdurchgang

Stoffausbreitung und Chemie

Kindgerechte Thermophysiologie

Wenn eine Prüfung (Abschnitt Prüfstand) zeigt, dass einer dieser Punkte ein Kriterium verfehlen lässt, wird er neu bewertet.

## Prüfstand

Analytische und numerische Komponententests werden sofort durchgeführt; Messdaten dienen der fachlich passenden Modellvalidierung. Die Kriterien sind Vorschläge zum Festlegen, bevor gerechnet wird. Die genannten Fälle sind Prüfkandidaten. Für Göteborg sind öffentliche Messdateien konkret nachgewiesen (siehe Prüfnotiz); Zugang, Version, Messaufbau und Nutzungsbedingungen werden je Fall dokumentiert.

| Baustein | Datensatz | Messgrößen | Kriterium (Vorschlag) |
| --- | --- | --- | --- |
| A1 Sonnenstand | Analytisch | Deklination, Tageslänge | ± 0,01°, ± 2 min |
| S1/B1 Leitung | Analytische Periodenlösung | Amplitude, Phase | ≤ 1 %, ≤ 0,01 rad |
| N3 Energie | Jede Rechnung | Restfehler der Bilanz | Relative Zieltoleranz ≤ 1e-6 mit definiertem Nenner; absolute Toleranz vor dem Lauf ergänzen |
| K, L, M1 vollständige Tmrt-Prognose | Göteborg: Kronenhuset (Hof), Gustav Adolfs torg (Platz) | Tmrt, sechs Richtungen, thermische Zustände und Antrieb | Ziel RMSE ≤ 4 K, Bias im Bereich ± 1,5 K; geeignete Randbedingungen erforderlich |
| V1–V3 Bäume | Göteborg GVC (Hof mit Bäumen) | Kdown im Kronenschatten, Tmrt | Kdown unter der Krone im gemessenen Bereich |
| S1 gekoppelte Bodenphysik | Lindenberg (DWD), Sommer | Bodentemperatur 5–50 cm und Oberflächenrandbedingungen | Ziel: Betrag des Bias bei 5 cm ≤ 1,5 K für einen passenden gekoppelten Bodenfall; zusätzlich RMSE, Amplitude und Phase |
| S2/S3 Wärmeströme | Urban-PLUMBER: London-KingsCollege, Helsinki-Kumpula | H, LE, Rn | Nur bei passendem Flächenbezug Modellvalidierung; sonst begrenzte Parameterisierungsprüfung. Bias/RMSE und Tag/Nacht berichten |
| S3 Gras | Cabauw (KNMI), geeigneter Zeitraum | H, LE, G, Bodentemperatur | Passenden Gras-/Boden-/Wasserfall prüfen; sonst begrenzte Parameterisierungsprüfung; kein pauschaler Bowen-Sollwert |
| Gesamt, Helios | Landsat-Oberflächentemperatur Köln (externes Datenprodukt; Aufnahme und Qualitätsmasken festlegen) | Oberflächentemperatur tags | Nur großräumige Plausibilität bzw. größere homogene Flächen; 100 m thermisch nativ, 30 m resampelt; keine Einzelmaßnahmenvalidierung des Schulhofs |
| Gesamt, Steinmühle | Modellvergleich KlimaCheck gegen ENVI-met | Tmrt, Oberfläche, Luft; Szenariodifferenz Baum ja/nein | Szenarioeffekte gleiche Richtung und Größenordnung |

Die Steinmühle ist ein Modellvergleich, keine Messvalidierung: Beide Modelle können denselben Fehler teilen. Messwerte gibt es dort bisher nicht.

## Reihenfolge

Die P1–P3-Einstufungen der Tabellen stammen aus der DOCX. Die fortgeschriebene
Umsetzung verwendet die folgende Folge nach den Nutzerkorrekturen:

1. Datenvertrag und Minimalstandort: Georeferenzierung, meteorologischer
   Antrieb, kleine Prüfpakete und realer Export.
2. Geometrie, Kronenvegetation und Strahlung: Komponentenprüfungen, sofortige
   Benchmarks für 100 × 100 m und 300 × 200 m bei 1 m Auflösung sowie erster
   technischer Ist-/Plan-Durchlauf unter definierten Randbedingungen.
3. Oberflächenphysik: Materialparameter einschließlich niedriger Vegetation,
   gemeinsame Wärmeleitung, getrennte Konvektions- und Wasserbausteine.
4. Dynamischer Modellkern: gemeinsame Zeitintegration, Anfangsbedingungen,
   Rückkopplung der Oberflächentemperaturen, numerische Konvergenz sowie
   Energie-/Wasserbilanz.
5. Ist-/Plan-Anwendung: gekoppelte Simulation, Komfort mit Referenzwind,
   Szenariovergleich, Gruppenisolation und Laufzeitprüfung. Szenarien und
   Sitzungen können schon parallel zu frühen Stufen entstehen.
6. Empirische Validierung unter geeigneten Randbedingungen und danach
   begründete Erweiterungen. URock ist optional, kein Pflichtschritt vor PET/UTCI.

Die Folge bildet Abhängigkeiten ab, keine zwingend serielle Bearbeitung.
Gemeinsame Strahlungsfelder bedeuten passende, unterschiedliche Flüsse für
Boden, Fassaden und Personen. Geometrie/Sichtbeziehungen werden bei geeigneten
Szenarioänderungen wiederverwendet. Die dynamische Kopplung verbindet Strahlung,
Leitung, Konvektion und Verdunstung ausdrücklich über Temperatur und Wasserzustand.
Details und automatische Prüfprotokolle: [Umsetzungsfolge](umsetzungsfolge.md).

## Datenbedarf an Strang B

Aus der Liste folgt, was ein Standortpaket enthalten muss. Mehr braucht die Physik nicht; alles, was Strang B darüber hinaus erhebt, bleibt dort. Die Stränge bleiben damit getrennt und haben eine klare Schnittstelle.

| Größe | Form | Für | Fallback, wenn unbekannt |
| --- | --- | --- | --- |
| Lage: Breite, Länge, Zeitzone, CRS, Nordrichtung, Zellgröße | Kopfdaten | A1, G1 | keiner, Pflicht |
| Wetterdatei | stündlich, EPW oder TRY | A2–A6 | Vollständig deklarierter synthetischer Antrieb; Initialisierung A7 getrennt führen |
| Gebäudehöhe | Raster, m über Grund | G2 | keiner für amtliche Gebäude; ergänzte ohne Höhe markiert |
| Geländehöhe | Raster, m (optional) | G3 | eben |
| Bodenmaterial | Raster, Code aus dem Katalog (S5) | S1–S3, K, L | Standardbelag, als Fallback markiert |
| Dach- und Fassadenklasse | je Gebäude: Ziegel, Beton, Lehm, Glas; gedämmt ja/nein | B1 | dokumentierte Voreinstellung |
| Vegetationssäulen | je Baum: Lage, Höhe, Kronenansatz, Kronenradius, Dichteklasse oder Art | V1–V3 | keine erfundene Krone; Baum ohne Maße wird gemeldet |
| Niedrige Vegetation | als Bodencode (Rasen, Beet, Gehölz unter 1 m) | V6 | – |
| Randzone | Gebäude und Bäume im Puffer um das Gebiet | G4, L5 | ohne Randzone, Randzellen markiert |
| Herkunft je Zelle | geprüft, automatisch, Fallback | Ergebnisdarstellung | – |

Die Herkunft je Zelle schreibt der Qualitätsbericht von Strang B schon heute. Ergebnisse über Fallback-Flächen (an der Heliosschule derzeit 92,7 % der Bodenfläche) lassen sich damit in der Oberfläche kennzeichnen.

## Literatur

Die Verfahren, Datensätze und offenen Implementierungen sind in der Bausteinzuordnung verknüpft; bibliografische und fachliche Prüftiefe werden getrennt geführt. Die Bibliothek liegt unter: docs/literatur/literatur.bib (BibTeX) und docs/literatur/literatur.md (APA 7). Angaben ohne Primärbeleg sind dort als „ZU PRÜFEN“ markiert.
