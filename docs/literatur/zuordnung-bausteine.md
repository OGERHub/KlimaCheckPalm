# Bausteine → Verfahren → offene Implementierung → Prüfung

Historische Zuordnung für den ursprünglichen Entwurf vom 10.11.2026.
Die aktuelle Umsetzung und die angewandten Verfahren beschreiben
[SCIENCE](../../SCIENCE.md) und die [KlimaCheck-Physik](../palm/eigene-physik.md).

Vollständige Zuordnung der 54 Einzelbausteine und der fünf
Querschnittsbefunde aus der archivierten Ausbauliste (`legacy/planung-eigener-kern/vor-palm-prioritaet/ausbauliste-physik.md`, nur im privaten Repository); die führende Übersicht ist die PALM-priorisierte Ausbauliste (`legacy/planung-eigener-kern/palm-prioritaet/ausbauliste-physik.md`, nur im privaten Repository).
Das Modell- und Implementierungsziel (`legacy/planung-eigener-kern/palm-prioritaet/modell-und-implementierungsziel.md`, nur im privaten Repository)
und die Umsetzungsfolge (`legacy/planung-eigener-kern/palm-prioritaet/umsetzungsfolge.md`, nur im privaten Repository) (P0–P5, PALM-Vorrang) legen die Nutzung fest.
Sie beschreiben Abhängigkeiten ohne globale Freigabekette. Der neue Kern ist
noch nicht implementiert; PALM wird für P0 eingerichtet; andere Fremdmodelle nur bei konkretem Bedarf.
Verbindliche KlimaCheck-Eingänge und Näherungen einschließlich Konvektion,
Blatttemperatur, Speicher, Luft-/Windgrenze und Außenkontext:
[physikalischer Zustandsvertrag](../../spec/physikalischer-zustandsvertrag.md).

**Lesart:** Eine Literaturquelle erklärt das Verfahren; eine Codefundstelle
belegt seine Implementierung. Eine Projektentscheidung braucht keine erfundene
Fachquelle. „Festlegen“, „später“ und „ausgeschlossen“ bezeichnen die Planung
von KlimaCheck. Sie behaupten keine fehlenden Verfahren oder Daten.
Die frühere pauschale Rangfolge fachlicher Lücken wird damit ersetzt.

Die Kürzel der Codespalte verlinken auf [geprüfte Dateien, Routinen und
Commits](codefundstellen.md). Literaturkennungen verlinken auf die APA-Ansicht;
alle stehen auch in [BibTeX](literatur.bib). Analytische Tests, Vergleiche mit
Fremdcode und Messvalidierungen werden getrennt ausgewertet.

Die QGIS-Referenz ist **SOLWEIG + URock + SpatialTC**: Strahlung und Tmrt,
diagnostischer Wind, danach thermischer Komfort. PALM-USM, PALM-SLUrb,
TEB und microclimc liefern zusätzliche konkrete Bausteine. SOLWEIG setzt
keinen eigenen RANS-Löser voraus; URock ist diagnostisch.

## Q – Querschnitt

| Nr. | Entscheidung / Verfahren | Quelle und Implementierung | Prüfung / Umsetzung |
| --- | --- | --- | --- |
| Q1 | Gemeinsame Strahlungsfelder mit unterschiedlichen, passend orientierten/gewichteten Empfängerflüssen für Boden, Fassaden und Personen. | [ADR 0001](../adr/0001-neustart-und-einfrieren-v08.md); [resler2017](literatur.md#resler2017), [P-R](codefundstellen.md#p-r). | Flüsse je Fläche genau einmal buchen; Boden-, Fassaden- und Personenprojektion getrennt prüfen. Temperatur-Rückkopplung im dynamischen Kern berücksichtigen. |
| Q2 | Bestands- und Maßnahmenvegetation in derselben Szene abbilden. | Ausbauliste (`legacy/planung-eigener-kern/palm-prioritaet/ausbauliste-physik.md`, nur im privaten Repository); [lindberg2011](literatur.md#lindberg2011), [P-V](codefundstellen.md#p-v). | Identische Kronen wirken unabhängig von ihrer Herkunft identisch auf Strahlung. |
| Q3 | Ein Wetter-/Zeitobjekt für alle Module. | [energyplus_epw](literatur.md#energyplus_epw); QGIS-Kette [U-C](codefundstellen.md#u-c). | Wetterzeile, Sonnenstand und Ergebniszeit stimmen überein; keine mehrfachen synthetischen Tagesgänge. |
| Q4 | Alle räumlichen Parameter in Metern; Auflösung getrennt führen. | Projektentscheidung; [U-W](codefundstellen.md#u-w), [P-R](codefundstellen.md#p-r). | Gleiche metrische Szene mit verschiedenen Rasterweiten; Konvergenz getrennt von Bitgleichheit. |
| Q5 | Legacy bleibt eingefroren; neuer modularer Kern. | [ADR 0001](../adr/0001-neustart-und-einfrieren-v08.md). | Legacy-Hash bleibt erhalten; keine Übernahme des Patchkerns als neue Physik. |

## A – Antrieb und Sonne

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und konkrete Eingaben |
| --- | --- | --- | --- | --- |
| A1 | Sonnenstand aus Ort, Datum und eindeutigem Zeitbezug; Refraktion gesondert. | [meeus1998](literatur.md#meeus1998), [noaa_solcalc](literatur.md#noaa_solcalc). | Sonnenstandsbausteine in [U-S](codefundstellen.md#u-s); eigener gemeinsamer Antrieb. | Geometrische und scheinbare Höhe unterscheiden; Referenzfälle einschließlich Horizont und Zeitzonenwechsel. |
| A2 | EPW/TRY einlesen; vollständigen synthetischen Antrieb nur ausdrücklich als Szenario verwenden. | [energyplus_epw](literatur.md#energyplus_epw), [hottel1976](literatur.md#hottel1976), [liu1960](literatur.md#liu1960), [dwd_try_basis](literatur.md#dwd_try_basis). | QGIS-Metadatenfluss [U-S](codefundstellen.md#u-s), [U-C](codefundstellen.md#u-c). | Rohzeilen, Einheiten, Fehlwerte, Stundenbeginn/-ende; Clear-Sky liefert allein weder T noch Feuchte oder Wind. |
| A3 | Gemessene DNI/DHI bevorzugen; Erbs nur bei fehlender Zerlegung. | [erbs1982](literatur.md#erbs1982). | SOLWEIG-Strahlungsantrieb [U-S](codefundstellen.md#u-s). | GHI = DHI + DNI·sin(h), Nacht und niedrige Sonnenhöhe; dies ist nicht die Perez-Himmelsverteilung K2. |
| A4 | Gemessene L↓ bevorzugen; sonst explizite Klarhimmel-/Wolkenvariante. | [prata1996](literatur.md#prata1996), [brutsaert1975](literatur.md#brutsaert1975), [crawford1999](literatur.md#crawford1999), [flerchinger2009](literatur.md#flerchinger2009). | Prata und Tag-/Nachtbehandlung direkt in [U-S](codefundstellen.md#u-s). | Cabauw L↓, Tag/Nacht getrennt; Bewölkung oder dokumentierte Zustandsfortschreibung. Kein pauschales „nachts kein Verfahren“. |
| A5 | Referenzwind mit Höhe und Richtung; Fußgängerwind per Profil oder diagnostischem Windfeld. | [macdonald1998](literatur.md#macdonald1998), [kanda2007](literatur.md#kanda2007), [bernard2023urock](literatur.md#bernard2023urock). | [U-W](codefundstellen.md#u-w), [T-A](codefundstellen.md#t-a), [P-S](codefundstellen.md#p-s). | Grundvariante reference_exposed: U_eff=U_ref; optionale neutrale Höhenumrechnung nur im gültigen freien Profilbereich. Keine stillschweigende Schluchtwindprognose. Höhen, z0/d und Windschließung getrennt von Austauschformelparität prüfen. |
| A6 | Dampfdruck/spezifische Feuchte aus Datei; RH konsistent zur Temperatur ableiten. | [energyplus_epw](literatur.md#energyplus_epw), [allen1998fao56](literatur.md#allen1998fao56). | Gemeinsame meteorologische Eingabe wie [U-C](codefundstellen.md#u-c). | Einheiten, Sättigung und Rundreise RH↔Dampfdruck; Hintergrundfeuchte zunächst räumlich homogen. |
| A7 | Thermische und hydrologische Anfangszustände explizit; Einschwingen nach Zustandsänderung beurteilen. | [lipson2022](literatur.md#lipson2022), [campbell1998](literatur.md#campbell1998). | Initialisierung in [C-B](codefundstellen.md#c-b), [P-L](codefundstellen.md#p-l). | Eigener Initialisierungs-/Zustandsbaustein im dynamischen Kern, getrennt vom Wettereinleser; Startzustände/Vorlauf vergleichen. Ein Vortag ist keine universelle Regel. |

## G – Geometrie

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| G1 | Variables metrisches Raster mit CRS, Ursprung und Nordrichtung. | [fujiwara2026](literatur.md#fujiwara2026); [Standortvertrag](../../spec/standortpaket.md). | QGIS-Eingaben [U-S](codefundstellen.md#u-s), Raster-/Geometriebausteine [P-R](codefundstellen.md#p-r). | Koordinatenrundreise; Rasterausrichtung und NoData explizit. |
| G2 | Rasterprismen und exponierte Fassaden aus Höhensprüngen. | [krayenhoff2007](literatur.md#krayenhoff2007), [resler2017](literatur.md#resler2017). | Gebäudeoberflächen [P-U](codefundstellen.md#p-u), [P-R](codefundstellen.md#p-r). | Flächenbilanz, Nachbarschaft und analytische Schattenfälle; keine Gleichsetzung mit vollständigem LoD2-Netz. |
| G3 | Gelände als zusätzliche Höheninformation; optionale Erweiterung. | [lindberg2018](literatur.md#lindberg2018), [fujiwara2026](literatur.md#fujiwara2026). | DSM/DEM-Eingaben [U-S](codefundstellen.md#u-s). | Ebenen-/Hangfälle; Gelände und Gebäudehöhen nicht doppelt addieren. |
| G4 | Dynamisches Gebiet, eingelesenen Geometriekontext und Strahlungsreichweite getrennt führen. | Projekt-Randbedingung; [kurc2021](literatur.md#kurc2021). | Rand-/Sichtgeometrie [P-R](codefundstellen.md#p-r); Rasterkontext in QGIS. | Dynamische Maske festhalten und Geometriekontext vergrößern; Schatten/Sichtfaktoren/Tmrt auf Konvergenz prüfen. Kontexttemperaturen und fehlende Außenobjekte als Randbedingungen ausweisen. |
| G5 | Exakte Voxeltraversierung statt festem Strahlschritt. | [amanatides1987](literatur.md#amanatides1987). | Eigener DDA-Baustein; [P-R](codefundstellen.md#p-r) als Vergleich für Strahlungsgeometrie, nicht als Nachweis desselben Algorithmus. | Analytische Schnittpunkte, Achsen-/Kantenfälle und optische Weglängen; feiner Marsch nur zusätzlicher Vergleich. |

## K – Kurzwelle

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| K1 | Direkter Sonnenstrahl; Kronentransmission aus optischer Weglänge. | [lindberg2011](literatur.md#lindberg2011), [campbell1998](literatur.md#campbell1998), [kurc2021](literatur.md#kurc2021). | [U-S](codefundstellen.md#u-s), LAD-Strahlung [P-R](codefundstellen.md#p-r). | Analytische Abschattung und homogene LAD-Säule; Göteborg-Richtungsflüsse [S-V](codefundstellen.md#s-v). |
| K2 | Isotroper Himmel als einfache Variante; anisotrope Variante separat vergleichen. | [perez1990](literatur.md#perez1990), [wallenberg2020sw](literatur.md#wallenberg2020sw). | Himmels-Patches und Richtungsstrahlung [U-S](codefundstellen.md#u-s). | Freier Himmel, Verschattung und isotrop/anisotrop bei gleichem DHI; keine Vermischung mit A3. |
| K3 | Diffuse Flächenreflexionen mit Radiosity/Sichtfaktoren. | [resler2017](literatur.md#resler2017), [kurc2021](literatur.md#kurc2021), [suter2022](literatur.md#suter2022). | [P-R](codefundstellen.md#p-r); Legacy-Verfahren bleibt separate Projektvorlage. | Reziprozität, Normierung, analytische Hohlräume und globaler Energieabschluss. |
| K4 | Glas mit Reflexion, Absorption und Transmission; Transmission als expliziter Export in den Innenraum. | [krayenhoff2007](literatur.md#krayenhoff2007), [karttunen2025slurb](literatur.md#karttunen2025slurb). | Fenster-/Strahlungsgrößen [P-S](codefundstellen.md#p-s), [P-U](codefundstellen.md#p-u). | α+ρ+τ=1, keine verlorene Energie; Spiegelung bleibt außerhalb der Grundvariante. |
| K5 | Absorbierte Bodenkurzwelle aus K1–K3 in die Bodensäule geben. | [resler2017](literatur.md#resler2017), [lindberg2016ground](literatur.md#lindberg2016ground). | [P-R](codefundstellen.md#p-r), [P-L](codefundstellen.md#p-l). | Fluss-Übergabe und Schatteneffekt am Boden; Landsat ist erst ein nachgelagerter Oberflächentemperaturvergleich. |
| K6 | Wandreflexion über K3; zusätzlichen heuristischen Wandterm entfernen. | [resler2017](literatur.md#resler2017). | [P-R](codefundstellen.md#p-r). | Schwarze Wand als Grenzfall; keine Doppelzählung reflektierter Energie. |

## L – Langwelle

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| L1 | Diffuse langwellige Emission/Reflexion derselben Flächen. | [resler2017](literatur.md#resler2017), [kurc2021](literatur.md#kurc2021), [wallenberg2023lw](literatur.md#wallenberg2023lw). | [P-R](codefundstellen.md#p-r), Richtungsvergleich [U-S](codefundstellen.md#u-s). | Isothermer Hohlraum; Kelvin, ε und Sichtfaktoren; vorgeschriebene Temperaturen für isolierte Tests. |
| L2 | Boden-Langwelle aus derselben Rechnung wie L1. | [resler2017](literatur.md#resler2017). | [P-R](codefundstellen.md#p-r), [P-L](codefundstellen.md#p-l). | Freie Fläche und Schlucht mit gleichen Anfangszuständen; identische Flussbilanz im Strahlungs- und Oberflächenmodul. |
| L3 | Blattstrahlung mit dokumentierter Emissivität; im dynamischen Basismodell verbindlich T_leaf=T_air. | [lindberg2011](literatur.md#lindberg2011), [wallenberg2023lw](literatur.md#wallenberg2023lw). | Vegetationsstrahlung [U-S](codefundstellen.md#u-s), [P-R](codefundstellen.md#p-r). | Kronen-Nettoenergie als Randreservoir buchen; Tmrt-Sensitivität gegen vorgegebene Blattabweichungen. Keine behauptete prognostische Blattenergiebilanz. |
| L4 | Optische Materialwerte mit Herkunft und Bandbezug führen. | [kotthaus2014](literatur.md#kotthaus2014), [slum2013](literatur.md#slum2013). | [P-L](codefundstellen.md#p-l), [P-S](codefundstellen.md#p-s), SOLWEIG-Materialklassen. | Zulässige Werte; spektrale Messungen und breitbandige Modellparameter unterscheiden. |
| L5 | Gerichtete Randklassifikation: Himmel, explizite Randgeometrie oder Fernfeldboden. | Strahlungsrandbedingung des Projekts; [kurc2021](literatur.md#kurc2021). | Rand-/virtuelle Flächen [P-R](codefundstellen.md#p-r) als Vergleich, nicht als behauptete identische Fernfeldformel. | Kein abwärts gerichteter Austritt pauschal als Himmel; Vergleich mit erweitertem Gebiet und Temperatur-Sensitivität. |

## V – Vegetation

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| V1 | Kronen aus Höhe, Ansatz und LAD-Profil in gemeinsame Säulen rasterisieren. | [lindberg2011](literatur.md#lindberg2011), [resler2017](literatur.md#resler2017). | [P-V](codefundstellen.md#p-v), CDSM/TDSM als andere Darstellung in [U-S](codefundstellen.md#u-s). | Blattfläche und Kronenvolumen bei Rasterwechsel; Bestandsbäume dürfen nicht fehlen. |
| V2 | Extinktion aus LAD, Blattorientierung und optionalem Clumping; Dichteklassen explizit parametrisieren. | [nilson1971](literatur.md#nilson1971), [campbell1998](literatur.md#campbell1998). | LAD-Eingaben [P-V](codefundstellen.md#p-v), Strahlung [P-R](codefundstellen.md#p-r). | Homogene Säule, GVC-Messwerte; Werte und Doppelberücksichtigung von Clumping/LAD prüfen. Kein universelles Ω-Intervall behaupten. |
| V3 | Kronenansatz separat von Kronenhöhe führen. | [lindberg2011](literatur.md#lindberg2011). | CDSM/TDSM [U-S](codefundstellen.md#u-s), LAD-Profile [P-V](codefundstellen.md#p-v). | Freier Stammraum und Strahl unter der Krone; Baumdaten aus Standortpaket. |
| V4 | Grundvariante mit diagnostischem T_leaf=T_air; keine explizite Blatt-Temperaturlösung. Blattbilanz/Transpiration als eigene spätere Variante. | [grylls2021tree](literatur.md#grylls2021tree), [jarvis1976](literatur.md#jarvis1976). | [P-V](codefundstellen.md#p-v); [C-B](codefundstellen.md#c-b) als alternative Blattbilanz. | Absorbierte Nettoenergie der vorgeschriebenen Krone als Q_leaf_boundary ausweisen. Keine frei erfundene Kronen-Kühlquelle; spätere Blattbilanz ersetzt Randreservoir und legt H/LE gemeinsam fest. |
| V5 | Saison-/Laubzustand als Datumseingabe mit dokumentiertem Profil. | [campbell1998](literatur.md#campbell1998), [lindberg2011](literatur.md#lindberg2011). | Vegetationseingaben [U-S](codefundstellen.md#u-s), [P-V](codefundstellen.md#p-v). | Blattlos/belaubt und Datumswechsel; Arten-/Standortwerte getrennt vom Verfahren. |
| V6 | Niedrige Vegetation in der Grundvariante als Boden-/Widerstandsklasse. | [noilhan1989](literatur.md#noilhan1989), [allen1998fao56](literatur.md#allen1998fao56). | [P-L](codefundstellen.md#p-l), Bodenklassen [U-S](codefundstellen.md#u-s). | Zuständig ist das Material-/Oberflächenmodell. Cabauw nur bei passendem Flächenbezug; Höhen-Schwelle ist Modellauflösung, kein allgemeines Vegetationsgesetz. |

## S – Bodenoberfläche

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| S1 | Zellzentrierte implizite 1D-Leitung; speicherlose Außenfläche, oberste Schichtkapazität genau einmal. | [campbell1998](literatur.md#campbell1998), [maclean2021](literatur.md#maclean2021), [resler2017](literatur.md#resler2017). | `Thomas` in [C-B](codefundstellen.md#c-b), [P-L](codefundstellen.md#p-l), [P-U](codefundstellen.md#p-u). | Halbe Randzellen, harmonische Schichtwiderstände und Boden-Tiefenrand nach Zustandsvertrag. Perioden-/Mehrschichttests sofort; DWD später für gekoppelte Bodenphysik mit geeigneten Randbedingungen. |
| S2 | Vollständige TEB-Austauschkette mit MASC95 als z0h-Option; Windschließung separat definieren. | [louis1979](literatur.md#louis1979), [kanda2007](literatur.md#kanda2007), [defraeye2011](literatur.md#defraeye2011), [palyvos2008](literatur.md#palyvos2008). | Konkrete MASC95/BRUT82/KAND07-Zweige [T-A](codefundstellen.md#t-a); [P-U](codefundstellen.md#p-u), [P-S](codefundstellen.md#p-s). | U_eff, Wind-/Temperaturreferenzhöhen, T_adj=Hintergrund-Ta, Rauigkeiten, Richardson-Zahl, Schwachwindbehandlung und r_aH gemäß Zustandsvertrag. Eigenständig vom Wasserhaushalt prüfen; Urban-PLUMBER nur bei passender Bezugsfläche oder als begrenzte Parameterisierungsprüfung. |
| S3 | Speicherbegrenzte Bulk-Verdunstung aus Film bzw. verfügbarem Bodenvorrat mit r_aq und r_s. | [noilhan1989](literatur.md#noilhan1989), [jarvi2011](literatur.md#jarvi2011), [allen1998fao56](literatur.md#allen1998fao56). | [P-L](codefundstellen.md#p-l), [C-B](codefundstellen.md#c-b); SUEWS als Vergleich. | Nass-/Trockenzeitaufteilung ohne doppelte Verdunstung; realisiertes LE entspricht exakt der Speicherentnahme. Grundvariante r_aq=r_aH, materialabhängige Stressfunktion; Tau und frostfreien Gültigkeitsbereich prüfen. |
| S4 | Film-/Bodenwasserspeicher mit Niederschlag, Bewässerung, Infiltration, Abfluss und Drainage. | [jarvi2011](literatur.md#jarvi2011), [ward2016](literatur.md#ward2016). | Wasserhaushalt [P-L](codefundstellen.md#p-l); SUEWS-Ansatz. | Kapazitäten, Anfangswerte, Feldkapazität und Übergänge gemäß Zustandsvertrag; Entsiegelung aktiviert Speicher ausdrücklich. Keine seitliche Wasserumverteilung oder Kroneninterzeption in der Grundvariante. |
| S5 | Ein Katalog mit optischen und thermischen Schichtwerten sowie Herkunft. | [kotthaus2014](literatur.md#kotthaus2014), [masson2002](literatur.md#masson2002), [palm_source25101](literatur.md#palm_source25101). | Vorhandene thermische Tabellen [P-L](codefundstellen.md#p-l), [P-S](codefundstellen.md#p-s). | Alle Standortcodes abbilden; Einheiten/Schichtdicken prüfen. Modellstandardwerte sind verfügbar, ihre lokale Eignung bleibt eine Eingabeentscheidung. |

## B – Gebäude

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| B1 | Dieselbe zellzentrierte 1D-Leitung wie S1; Dach/Wand mit vorgegebenem Innenraum und innerem Übergangswiderstand. | [resler2017](literatur.md#resler2017), [karttunen2025slurb](literatur.md#karttunen2025slurb). | [P-U](codefundstellen.md#p-u), [P-S](codefundstellen.md#p-s). | Randfluss einschließlich halber letzter Schicht prüfen; Schichtkapazität genau einmal. Analytische Mehrschicht-/Periodenfälle und asymmetrische Schichtenfolge. |
| B2 | Zunächst rah_doe2 aus dem festgelegten PALM-SLUrb-Code; T_adj=Hintergrund-Ta und U_eff aus expliziter Referenzwindschließung. | [krayenhoff2007](literatur.md#krayenhoff2007), [defraeye2011](literatur.md#defraeye2011), [karttunen2025slurb](literatur.md#karttunen2025slurb). | `rah_doe2`, `rah_kray` [P-S](codefundstellen.md#p-s); Wandzweig [P-U](codefundstellen.md#p-u). | Natürliche/erzwungene Konvektion, Wand-/Fensterklasse und Nullfluss prüfen. Keine implizite Übernahme der SLUrb-Schluchtluft-/Turbulenzbilanz. Krayenhoff/Voogt bleibt Vergleichsvariante. |
| B3 | Tageslauf zunächst mit deklarierter innerer Randtemperatur; RC-Raumknoten als spätere Option. | [iso13790](literatur.md#iso13790), [iso52016](literatur.md#iso52016). | Feste Innentemperatur in [P-S](codefundstellen.md#p-s); [jayathissa_rc](literatur.md#jayathissa_rc), [dibs](literatur.md#dibs) als RC-Vorbilder. | Randtemperatur-Sensitivität; RC-Energieerhaltung erst bei aktivierter Raumvariante. |
| B4 | Gründach als Substrat-/Wasser-/Verdunstungsvariante; spätere Erweiterung. | [noilhan1989](literatur.md#noilhan1989), [ward2016](literatur.md#ward2016). | Kombinierbare Bausteine [P-L](codefundstellen.md#p-l), [P-U](codefundstellen.md#p-u); kein unverändert behauptetes Komplettmodell. | Substratleitung, Speicher, H/LE und Lasten getrennt prüfen. |
| B5 | Anthropogene Wärme zunächst optional deaktiviert. | Projektumfang; [masson2000](literatur.md#masson2000), [karttunen2025slurb](literatur.md#karttunen2025slurb). | Externe Wärmequellen in [P-S](codefundstellen.md#p-s) vorhanden. | Nullquelle explizit protokollieren; kein unbelegtes allgemeines Urteil über Abwärme auf Schulhöfen. |

## LU – Luft und diagnostischer Wind

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| LU1 | Optionale einschichtige Luftbilanz mit H-Quellen, Austausch und gegebenenfalls Advektion. | [masson2000](literatur.md#masson2000), [harman2004](literatur.md#harman2004), [karttunen2025slurb](literatur.md#karttunen2025slurb). | Konkretes Widerstands-/Kronenraummodell [P-S](codefundstellen.md#p-s), TEB. | Volumen, Höhe, Randzustände und Austausch getrennt prüfen; Energie-/Transporttests und Sensitivität. Keine pauschale Behauptung einer einzigen freien Größe. |
| LU2 | Hintergrund-Ta aus dem meteorologischen Antrieb; Repräsentativität dokumentieren. | [lipson2022](literatur.md#lipson2022), [energyplus_epw](literatur.md#energyplus_epw). | Gemeinsamer Wetterantrieb [U-S](codefundstellen.md#u-s), [U-C](codefundstellen.md#u-c). | Station, Höhe, Zeit und Stadt-/Umlandbezug angeben; keine zusätzliche unbelegte Wärmeinselkorrektur. |
| LU3 | Optionales räumliches Windfeld über URock/importierte Windraster. | [bernard2023urock](literatur.md#bernard2023urock). | Diagnostischer Wind [U-W](codefundstellen.md#u-w), anschließende Nutzung [U-C](codefundstellen.md#u-c). | AIJ-Windkanalfälle, Massenbilanz und Höhenbezug; kein eigener LES-/RANS-Löser. |
| LU4 | Grundvariante mit homogener Hintergrundfeuchte; lokale Feuchtebilanz später nur bei Bedarf. | Projektentscheidung; [energyplus_epw](literatur.md#energyplus_epw), [karttunen2025slurb](literatur.md#karttunen2025slurb). | Meteorologische Feuchte [U-C](codefundstellen.md#u-c); lokale Schluchtfeuchte als verfügbare Variante [P-S](codefundstellen.md#p-s). | Grundvariante kennzeichnen; Wassertransport erst bei Aktivierung zusätzlich bilanzieren. |

## M – Mensch

| Nr. | Verfahren / Ziel | Primärquelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| M1 | Tmrt aus kurz-/langwelliger Exposition und definierter Körpergeometrie. | [hoeppe1992](literatur.md#hoeppe1992), [thorsson2007](literatur.md#thorsson2007), [lindberg2008](literatur.md#lindberg2008), [froehlich2020palm](literatur.md#froehlich2020palm). | [U-S](codefundstellen.md#u-s), Richtungs-Messwerte [S-V](codefundstellen.md#s-v). | Sofort isotherme/gerichtete Komponentenfälle; Körpergewichtung und Direktprojektion unterscheiden. Göteborg später für die vollständige Tmrt-Prognose unter geeigneten Randbedingungen. |
| M2 | Auswertehöhe als eigener Parameter. | [thorsson2007](literatur.md#thorsson2007), [froehlich2020palm](literatur.md#froehlich2020palm). | Messpunkt-/Rasterhöhe in [U-S](codefundstellen.md#u-s), [U-W](codefundstellen.md#u-w). | Eigene Auswertegeometrie außerhalb des Wettereinlesers; Geometrie-/Wind-/Messhöhe abstimmen. Niedrigere Höhe erzeugt keine Kinderphysiologie. |
| M3 | PET und UTCI mit festgelegter Implementierung und Gültigkeitsgrenzen. | [hoeppe1999](literatur.md#hoeppe1999), [walther2018](literatur.md#walther2018), [broede2012](literatur.md#broede2012), [tartarini2020](literatur.md#tartarini2020). | [U-C](codefundstellen.md#u-c); unabhängige UTCI-Werte [broede_utci_testdata](literatur.md#broede_utci_testdata). | Komponentenreferenzen mit passender Approximationstoleranz; Gültigkeitsmasken und PET-Parameter offenlegen. |
| M4 | PET-Auswertewind und standardisierten UTCI-10-m-Referenzwind getrennt übergeben. | [broede2012](literatur.md#broede2012), [bernard2023urock](literatur.md#bernard2023urock). | [U-C](codefundstellen.md#u-c) belegt unterschiedliche Behandlung. | Keine unmarkierte Umrechnung lokaler Schluchtwindraster zum standardisierten 10-m-Wind. Windmodus und Aussagegrenzen des Komfortvergleichs ausweisen; URock optional. |
| M5 | Dieselbe Feuchte wie im Antrieb; keine eigene Komfort-Sinuskurve. | [broede2012](literatur.md#broede2012), [energyplus_epw](literatur.md#energyplus_epw). | [U-C](codefundstellen.md#u-c). | Identische Zeit-/Feuchtewerte an Punkt und Raster; RH bei geändertem Ta konsistent behandeln. |
| M6 | Historischen Hitzelastindex und alte Tmrt-Näherung nur in Legacy führen. | [ADR 0001](../adr/0001-neustart-und-einfrieren-v08.md). | Eingefrorener Projektcode. | Parität ist Regression, keine Messvalidierung; keine Fachquelle für den Ausschluss nötig. |
| M7 | Keine Aussage über Kinderphysiologie aus Erwachsenenindizes ableiten. | Projektumfang; Referenzpersonen [hoeppe1999](literatur.md#hoeppe1999), [broede2012](literatur.md#broede2012). | Komfortmodule [U-C](codefundstellen.md#u-c) als Referenz, nicht als Freigabe einer Kinderanwendung. | In Handreichung und Ergebnissen eindeutig benennen. |

## N – Numerik und Betrieb

| Nr. | Verfahren / Ziel | Quelle | Offene Umsetzung | Prüfung und Eingaben |
| --- | --- | --- | --- | --- |
| N1 | Gemeinsamer Rückwärts-Euler-Schritt für Schichtwärme und Wasser mit diagnostischer nichtlinearer Außenbilanz. | [campbell1998](literatur.md#campbell1998), [resler2017](literatur.md#resler2017), [karttunen2025slurb](literatur.md#karttunen2025slurb). | Thomas [C-B](codefundstellen.md#c-b); Energiegleichungen [P-U](codefundstellen.md#p-u), [P-S](codefundstellen.md#p-s). | Unbekannte, Randbedingungen und gemeinsam iterierte Flüsse gemäß Zustandsvertrag. Anfangszustand X_n in jeder Iteration unverändert; lokale absolute/relative Residuen, Iterationslimit und Zeitschrittverfeinerung prüfen. |
| N2 | Geometrie-/Winddaten pro Variante wiederverwenden; gezielte Auswertezeiten und Laufzeitmessung. | [lindberg2018](literatur.md#lindberg2018), [bernard2023urock](literatur.md#bernard2023urock). | QGIS-Kette sowie alternative SOLWEIG-Implementierung [S-V](codefundstellen.md#s-v). | Sofort 100 × 100 m und 300 × 200 m bei 1 m Auflösung; Geometrie/Sichtbeziehungen/Strahlung, Speicher und Wiederverwendung bei Szenarioänderung messen; später dynamische Tagesläufe. |
| N3 | Bilanz je Modul und Gesamtgebiet mit Flächen, Speichern und Randexporten. | [resler2017](literatur.md#resler2017), [karttunen2025slurb](literatur.md#karttunen2025slurb). | [P-U](codefundstellen.md#p-u), [P-S](codefundstellen.md#p-s). | Lokale und flächengewichtete Gesamtresiduen prüfen; Kapazitäten einmal zählen. Wärme-/Wasserspeicher, Tiefen-/Innenränder sowie vorgeschriebene Kronen-/Kontextreservoire ausdrücklich buchen. Keine Mehrfachentnahme in Iterationen. |
| N4 | Getrennte Zustände für Unterrichtsgruppen. | [Web-Ziel](../../web/README.md); technische Projektanforderung. | Eigene Sitzungsverwaltung, keine physikalische Methode. | Szenarioverwaltung und Gruppenisolation können parallel entstehen; früher technischer Durchlauf, später gekoppelte Anwendung. Eindeutige Lauf-/Szenariokennungen. |

## Kopplung, Integration und Bewertung

Die Komponentenprüfungen beginnen unmittelbar mit der Implementierung.
Strahlung, Wärmeleitung, Konvektion und Verdunstung werden anschließend im
dynamischen Kern auf einer gemeinsamen Zeitachse gekoppelt. Oberflächentemperaturen
wirken auf die Langwelle und Austauschflüsse zurück. Anfangszustände,
Temperatur-/Energie-/Wasserresiduen, maximale Iterationen und Zeitschrittverfeinerung
gehören zum numerischen Vertrag; Versuchszustände werden erst nach Akzeptanz
übernommen. Konvektion und Wasserhaushalt bleiben getrennt prüfbare Komponenten.

Ein früher Ist-/Plan-Durchlauf unter definierten Temperaturen und Referenzwind
prüft die technische Integration. Er wird mit dynamischer Kopplung zur
vollständigen Simulation erweitert. URock ist keine Bedingung für diesen Lauf.
Geometrie/Sichtbeziehungen werden unter korrekter Invalidierung wiederverwendet.

Empirische Validierung ist danach fachlich einzuordnen: Göteborg für die
vollständige Tmrt-Prognose, DWD für die gekoppelte Bodenphysik. Cabauw und
Urban-PLUMBER benötigen passenden Flächenbezug; andernfalls dienen sie nur
begrenzten Parameterisierungsprüfungen. Technische Fehler und fehlerhafte
Bilanzen sperren betroffene Rechnungen. Ein verfehlter Messgütewert begrenzt
Aussagen, nicht automatisch unabhängige Entwicklungsarbeiten. Ergebnisse
und Benchmarks werden automatisiert protokolliert.

## Nächste konkrete Arbeiten

1. Standortvertrag und meteorologischen Antrieb an kleinen definierten Fällen
   implementieren; anschließend realen Export mit vorhandenen Importern erzeugen.
2. Geometrie/Kronen/Strahlung mit Komponentenprüfungen und den beiden frühen
   Benchmarks aufbauen; ersten technischen Ist-/Plan-Durchlauf herstellen.
3. Materialmodell mit niedriger Vegetation, Leitung, Konvektion und Wasser
   getrennt implementieren und prüfen; danach den dynamischen Kern koppeln.
4. Szenario-/Gruppenverwaltung parallel entwickeln; vollständige Anwendung
   und Komfort zunächst mit Referenzwind ermöglichen.
5. Geeignete empirische Fälle auswerten und Erweiterungen nach ihrem Bedarf
   ergänzen. Fremdmodelle und Messdatensammlungen nur für den benötigten Fall einrichten.

Bibliografisch verbleibende Prüfvermerke stehen automatisch aktuell am Ende
von [literatur.md](literatur.md#verbleibende-prüfvermerke). Sie werden nicht
mehr als vermeintliche Lücken der verfügbaren Verfahren ausgegeben.
