# Gemeinsame Materialdatenbank

Einzige Quelle der Materialwerte (ADR 0006, Entscheidung 9): PALM-Tabellen mit Zeilenbeleg, belegte Projektmaterialien (flache Einträge `material:`, `aufbau:`, `boden:`, `pflanze_1d:`), Baumwerte mit Literaturbeleg (`pflanze:palm:*`), Projektannahmen (`annahme:*`), SOLWEIG, Katalog und Legacy. Der Code liest die Werte über `klimacheck_core.materialbestand`; der Belagkatalog verweist auf Einträge. ENVI-met-Datenbankwerte, ENVI-met-Kennungen und Verweise auf ENVI-met-Skripte gehören nicht dazu (Entscheidungen 07.12.2026 und 23.12.2026; ein Wächtertest prüft das). Den Stand vor der Bereinigung vom 23.12.2026 (SHA-256 `bb16976c…`, auf den die eingefrorenen Paketstände von `palm_liebig_ist` verweisen) bewahrt die Archivkopie `<KC_DATEN>/archiv/envimet/materialdatenbank_bb16976cb48d.json` auf. Die JSON-Datei ist die gepflegte Quelle (Entscheidungen 07.12. und 11.12.2026); das frühere Archivwerkzeug `materialdatenbank_extrahieren.py` ist am 29.12.2026 entfernt.

Extraktion: 2026-11-17T21:42:07.393372+00:00; Ausgangscommit `0ee8f983c64399128e4a5d4169c4dec0f55ecee3`.

Herkunft bleibt je Eigenschaft erhalten. Modelltypen sind Zuordnungen; eine gleiche Bezeichnung behauptet keine physikalische Gleichheit.

## Herkunft in Anzeige und Bericht

Die Herkunftsanzeige übernimmt die gespeicherten Literaturangaben und Quellen
je Parameter aus dem jeweiligen Materialstand. Eigene Materialkennungen und
numerische Werte bleiben erhalten. Sie ordnet keine Quelle anhand einer alten
Modellkennung oder bloßer Wertgleichheit zu. Die früheren Zuordnungslisten mit
gefilterten Schlüsseln sind aus `materialherkunft.py` entfernt.

Bei fehlender Herkunft erscheint „Quelle nicht angegeben“. Verbliebene
Rückverweise auf das Vorläufermodell werden in der Anzeige ausgeblendet. Die Bereinigung
schreibt keine Paketdateien und ändert keine gespeicherten Rechenfälle.
[Anzeigeweg](../core/klimacheck_core/materialherkunft.py)
· [Regressionstests](../core/tests/test_materialherkunft.py).

Die vollstaendige maschinenlesbare Fassung steht in [materialdatenbank.json](../core/klimacheck_core/materialdatenbank.json); Struktur: [Schema](../spec/materialdatenbank.schema.json).

## Umfang

Die folgende Tabelle übernimmt die gespeicherten Abdeckungsangaben der
Extraktion und ihrer Aufbereitung. Die Zahlen sind keine aktuelle Summe
aller Definitionen. Der aktuelle Bestand ist nach Kategorien und im
vollständigen Definitionsverzeichnis darunter ausgewiesen.

| Komponente | Zusaetzliche Eintraege | Tatsaechlicher Umfang |
| --- | ---: | --- |
| PALM/palm_csd | 503 | Alle LSM-/RTM-Typentabellen, Belag- und Gebaeudeschichten, Dachsubstrate, Bodenhydraulik, Wurzeln, Baum- und Profilvorgaben; keine Modellrechnung |
| KlimaCheck-Katalog und Vegetationsregeln | 18 | Alle Katalogoberflaechen mit vollstaendiger PALM-Aufloesung und ausdruecklichen Projektueberschreibungen; vorhandene Reduktionsregeln |
| Eingefrorene Legacy-Verwendung | 23 | Urspruengliche MATERIAL/SPECIAL-Tupel und reduzierte Stoffparameter; kein Eingriff in Legacy |
| SOLWEIG | 35 | UMEP- und UMEP-processing-Referenzparameter sowie experimenteller Port; Materialwerte, homogene Waende, empirische Temperaturkoeffizienten und Baumvorgaben; keine lokale Installation an den geprueften Standardpfaden, feste GitHub-Commits gelesen |
| Belegte Projektmaterialien | 68 | Flache Einträge aus den Projektmodellen, nur Eigenschaften mit Literatur- oder PALM-Beleg; die Belege stehen in den Einträgen selbst |

## Gemeinsame Eintraege

Eigenschaften stehen in SI-Einheiten, soweit ihre Bedeutung geklaert ist.
Quellparameter bleiben daneben mit Originaleinheit erhalten.
`vorherige_angaben` dokumentiert abweichende Ausgangswerte; `schichten`
und `referenzen` beschreiben Aufbauten und ihre Materialbezüge. Das frühere
Feld `adapter_aufgeloest` ist im heutigen Bestand nicht mehr enthalten.
JSON-null bedeutet fehlend/unaufgeloest, nicht den Zahlenwert 0. Nicht
positive thermische Platzhalter bleiben im Originalparameter erhalten,
werden aber nicht als verwendbarer Stoffwert ausgegeben.

| Kategorie | Zahl |
| --- | ---: |
| aufbau | 87 |
| begruenung | 2 |
| boden | 37 |
| initialisierung | 1 |
| material | 279 |
| modellparameter | 14 |
| oberflaeche | 80 |
| optik | 44 |
| pflanze_1d | 3 |
| pflanze_3d | 90 |
| wasser | 7 |

## Aktuelle Katalogoberflaechen

Dies sind aufgeloeste Katalogvorgaben, keine Werte einer bereits gebauten realen Domain. Paketmaterialien, Pflanzenkombinationen und Laufanpassungen koennen sie ersetzen.

| Name | Albedo | Emissivitaet | z0 [m] | Aufbau/Boden |
| --- | ---: | ---: | ---: | --- |
| asphalt | 0.08 | 0.95 | 0.05 | palm:belagaufbau:2; palm:soil_pars:2 |
| beet | 0.19 | 0.95 | 0.1 | palm:soil_pars:2 |
| beton | 0.35 | 0.9 | 0.05 | palm:belagaufbau:3; palm:soil_pars:2 |
| boden_offen | 0.08 | 0.94 | 0.005 | palm:soil_pars:2 |
| gehoelz | 0.25 | 0.97 | 0.25 | palm:soil_pars:2 |
| granit_fahrbahn | 0.28 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| granit_parktasche | 0.22 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| kies | 0.12 | 0.92 | 0.05 | palm:belagaufbau:9; palm:soil_pars:2 |
| kultisol_offen | 0.08 | 0.94 | 0.005 | palm:soil_pars:2 |
| kunstrasen | 0.08 | 0.95 | 0.05 | palm:belagaufbau:14; palm:soil_pars:2 |
| pflaster | 0.25 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| pflaster_standard | 0.25 | 0.93 | 0.05 | palm:belagaufbau:5; palm:soil_pars:2 |
| rasen | 0.25 | 0.95 | 0.03 | palm:soil_pars:2 |
| sand | 0.43 | 0.94 | 0.005 | palm:soil_pars:1 |
| tartan | 0.31 | 0.91 | 0.05 | palm:belagaufbau:13; palm:soil_pars:2 |
| tennenbelag | 0.33 | 0.91 | 0.05 | palm:belagaufbau:15; palm:soil_pars:2 |
| wasser | 0.06 | 0.95 | 0.001 |  |

## Historische Befunde zur Nutzung

Die folgenden Befunde beschreiben den historischen Quellen-/Nutzungsstand
der ursprünglichen Extraktion. Die damalige Entwicklung dokumentiert der
[Homogenisierungsbericht](homogenisierung.md#offene-schritte-und-abnahmekriterien).
Den aktuellen Prüf- und Arbeitsstand führt [STATE](../STATE.md);
historische Befunde sind keine neue Prüfung oder aktuelle Aufgabenliste.

### N02: frühere getrennte Materialcode-Tabelle

Aktuell liest modellkarte_aktualisieren die Materialcodes und Namen über
standort.lade_katalog. Der Paketexport verwendet dieselbe Zuordnung. Der
folgende Befund beschreibt die frühere getrennte Tabelle. Die fünf damals
fehlenden Namen sind heute wie alle übrigen Katalogbeläge enthalten.
[Rasterizer](../site/gemeinsam/scripts/modellkarte_aktualisieren.py)
· [Paketexport](../site/gemeinsam/scripts/standortpaket_exportieren.py).

**Historischer Befund**

Der OpenData-Rasterizer hat eine eigene CODES-Tabelle ohne: tartan, kunstrasen, tennenbelag, granit_fahrbahn, granit_parktasche.

Beleg: [site/gemeinsam/scripts/modellkarte_aktualisieren.py:27](../site/gemeinsam/scripts/modellkarte_aktualisieren.py); [site/gemeinsam/scripts/modellkarte_aktualisieren.py:78](../site/gemeinsam/scripts/modellkarte_aktualisieren.py); [core/klimacheck_core/materialkatalog_v0_1.json:115](../core/klimacheck_core/materialkatalog_v0_1.json).

Konsequenz: Diese Namen sind im Katalog vorhanden, werden beim Nachkartieren ueber diesen Rasterizer aber als unbekannt gemeldet; der dokumentierte Standard bleibt dort bestehen. Die Web-Massnahmen verwenden den Katalog und sind ein anderer Weg. Keine Aussage ueber bereits gebaute konkrete Projekte.

### R01: dokumentierte_Modellreduktion

Legacy-Hof uebernimmt Materialnamen als PALM-Klassen, nicht die urspruenglichen thermischen Koeffizienten und Albedos.

Beleg: [validation/palm/legacy_standort.py:33](../validation/palm/legacy_standort.py); legacy/klimacheck-v0.8/app/core.py:48 (`legacy/klimacheck-v0.8/app/core.py`, nur im privaten Repository).

Konsequenz: Die gleiche Hofgeometrie ist bisher kein Beleg fuer materialgleiche Legacy-/PALM-Rechnungen. Die Datenbank behaelt die Ausgangswerte und diese Zuordnung getrennt nachvollziehbar.

Die früheren Befunde R02 und R03 und die Regel `uebersetzung_schichten` beschrieben den archivierten Modellimport, nicht den Bestand der Datenbank; ihr Wortlaut steht in der Archivkopie `<KC_DATEN>/archiv/envimet/materialdatenbank_bb16976cb48d.json`.

Zahlenweiser Gegencheck: 42 hinterlegte Albedotypen und 18 Rauigkeitspaare stimmen mit den gelesenen PALM-Tabellen ueberein. Das ist ein Konsistenznachweis, keine Modellvalidierung.

## Historische Nachweise der Extraktion

- Keine Rechnung einer realen Domain und kein Vergleich mit Messungen ausgefuehrt. Bestehende Ergebnisdateien oder laufende Pipelines wurden nicht gelesen oder veraendert.
- Beim früheren 3D-Pflanzenkatalog sind skalare Geometrie-/Blatteigenschaften und Metadaten erhalten; die urspruenglichen Voxelmatrizen wurden nicht als neue Pflanzendarstellung uebernommen. PALM-Pflanzen bleiben parametrische Vorlagen mit sechs Formkennungen und versioniertem Generatorbezug.
- Unabhaengige Literaturpruefung aller urspruenglichen Datenbankangaben ist nicht Bestandteil dieser Extraktion. Die Datenstatus der früheren Projektlisten bleiben je Beleg erhalten (`datenstatus`); nicht belegte Annahmen werden nicht aufgewertet.
- Keine automatische Gleichsetzung von Stoffen allein wegen gleicher Namen und keine Behauptung identischer Modellphysik. Effektive PALM-Schichtwerte und reduzierte Legacy-Speichertiefen bleiben entsprechend benannt.
- Wasser: PALM-Oberflaechenvorgaben und thermische Stoffkonstanten sind vorhanden, aber daraus wurde weder eine Wassertiefe noch ein unbelegtes 1D-Wassertemperaturprofil konstruiert.

## Materialwerte im Fall

Für den Fallbau löst materialprofile.paketdefinition die Materialien und
Schichten mit ihren Belegen auf. Der Fallbauer und der Bericht verwenden den
gebundenen Stand. Der Rastercode eines Standardbelags in der Kartierung
bestimmt dessen Katalogzuordnung. Optische Zusatzfelder des
Kartierungs-GeoPackages sind kein Ersatz für die Stoffwerte im Modellpaket.
[Materialauflösung](../core/klimacheck_core/materialprofile.py)
· [PALM-Treiber](../core/klimacheck_core/palm_treiber.py)
· [Fall- und Berichtspakete](ablage.md#überblick-eingabe-fall-ausgabe).

## Aktualisieren

Die Datenbank ist die gepflegte Quelle; sie wird nicht mehr aus allen Quellen neu erzeugt (Entscheidungen 07.12. und 11.12.2026). Die Ersterstellung (17.11.2026) steht im git-Verlauf. Änderungen gehen bewusst in `materialdatenbank.json`; `core/tests/test_materialdatenbank.py` prüft danach alle Einträge mit der Editorprüfung (`materialprofile.pruefe_eintrag`), die Belege und den Wächter gegen ENVI-met-Rückstände. Unveränderte PALM-Vorgaben bestehen die Editorprüfung auch außerhalb der Bereichsgrenzen (z. B. `palm:gruensubstrat:7` vg_alpha = 0), Nutzereinträge nicht. Literaturbelege nennen ihren Schlüssel (`schluessel`); `zeile` ist dessen Kopfzeile in `docs/literatur/literatur.bib` und wird bei Änderungen der Bibliothek nachgeführt, ebenso die Prüfsumme in `quellen`.

Das frühere Archivwerkzeug `materialdatenbank_extrahieren.py` ist am 29.12.2026 aus dem Repository entfernt (im git-Verlauf des privaten Repositorys); der frühere PALM-Tabellenvergleich (`--palm`) ist damit nicht verfügbar.

### Außenwand WDVS (`aufbau:schule_buero_aussenwand_wdvs`)

Schichten und Werte unverändert (Putz 0,01 m, Dämmung 0,12 m, Beton 0,18 m); Belege je Schicht seit 23.12.2026:

- Schichtfolge Außenputz – WDVS – Beton: [pfafferott2021](literatur/literatur.md#pfafferott2021), Abschn. 2, S. 3515 (heavyweight construction; die innere Putzschicht ist im Aufbau nicht enthalten).
- Beton 0,18 m und WDVS 0,12 m: [eickehennig_aussenwaende](literatur/literatur.md#eickehennig_aussenwaende), Abschnitt „Stahlbeton-Außenwänden (18 cm) mit Innendämmung“ (U IST 1,45, gedämmt 12 cm 0,27 W/(m²K)).
- Dämmdicke 0,12 m: [gmodg_anlage2](literatur/literatur.md#gmodg_anlage2) Nr. 1.1, U ≤ 0,28 W/(m²K); nachgerechnet mit den Stoffwerten des Aufbaus und Rsi 0,13, Rse 0,04 (m²K)/W: U ≈ 0,275 W/(m²K).
- Putz 0,01 m (`datenstatus` `projektannahme`): Projektannahme: gerundeter Modellwert 0,01 m für ein zweilagiges WDVS-Putzsystem (Armierungs- und Oberputz). Belegte Ausführungen: Armierungslage 3–7 mm und Oberputz 2 mm, zusammen 5–9 mm ([gima_haftmoertel_klar_leicht](literatur/literatur.md#gima_haftmoertel_klar_leicht), S. 3); Armierungslage 5–7 mm und Oberputz ca. 1 mm, zusammen 6–8 mm ([steico_wdvs_mineralisch](literatur/literatur.md#steico_wdvs_mineralisch), S. 5, 22, 24); Putzsystem mindestens 4 mm ([fvwdvs_leitfaden2016](literatur/literatur.md#fvwdvs_leitfaden2016), S. 29, Brandschutzkontext). Der Modellwert liegt 1 mm über den belegten Ausführungen; thermisch vernachlässigbar (R_Putz ≈ 0,018 (m²K)/W, < 0,5 % von R ≈ 3,63 (m²K)/W).

## Auswahl und Nachweis

Die Herkunftsangaben belegen die Extraktion, nicht die empirische Guete der Werte. Literaturverweise der früheren Projektlisten sind als direkte Belege auf die Originalquelle uebernommen (Literaturschlüssel in `docs/literatur/literatur.bib`, 23.12.2026) und nicht erneut anhand aller Volltexte geprueft. PALM-/SOLWEIG-Zahlen sind Modellvorgaben. Zahlen aus einer fremden Modelldatenbank sind nicht enthalten. Keine fremden Programmdateien wurden ins Repository kopiert.

## Regeln für Materialwerte

Diese Regeln gelten für Pakete, Maßnahmen und den Fallbau; die Zahlen stehen in den Einträgen. Übernommen am
28.12.2026 aus der früheren Beschreibung des Modellimports (Entscheidungen des Projektleiters vom 12.11. und
21.11.2026). Die Datenbank ist die einzige Belegstelle.

**Rangfolge der Quellen.** Die folgende Rangfolge beschreibt die Auswahl
bei der Pflege einer Materialdefinition, keine Quellensuche während der
Rechnung. Zur Laufzeit werden die ausdrücklich gewählten Definitionen,
Referenzen und Paketstände aufgelöst. Eine Nutzerfassung derselben Kennung
ersetzt im Materialeditor die Systemdefinition vollständig; eine bereits
gespeicherte Szenariozuweisung behält ihren gebundenen Definitionsstand.
[Materialeditor](../spec/materialeditor.md)
· [Auflösung](../core/klimacheck_core/materialprofile.py).

Albedo und Emissivität: zuerst die passende PALM-Klasse
([PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101), `pavement_pars`, `albedo_pars`,
`vegetation_pars`, `building_pars`, mit den dort im Code genannten Quellen), sonst Messwerte nach Material und Farbe
aus [Kotthaus et al. 2014](literatur/literatur.md#kotthaus2014), Tab. C.1 (Breitband-Albedo 300–2500 nm, Emissivität
8–14 µm; Mittel über die genannten Proben), sonst die nächste PALM-Klasse mit dem Vermerk „PALM-Klasse, Material nicht
gemessen“. Baustoffwerte (λ, ρ, c) vorrangig aus dem Datensatz von [Johra 2021](literatur/literatur.md#johra2021)
(CC BY-SA 4.0), der je Wert die Primärquelle nennt; fehlt dort ein Material, aus der
[SEAI-Tabelle](literatur/literatur.md#seai_deap), [AccuRate](literatur/literatur.md#nathers_accurate) oder
[IES VE](literatur/literatur.md#iesve_tabelle6), für Abdichtungen aus [ubakus](literatur/literatur.md#ubakus_bitumen).
Datenbankwerte anderer Stadtklimamodelle werden nicht übernommen: Die Modelle sind unterschiedlich kalibriert, und ob
sie ihre Werte intern anpassen, ist ohne Quellcode nicht prüfbar.

**Bitumenbahn.** `material:asphalt_bitumen_dark` und die beiden Flachdachbahnen tragen den ubakus-Datensatz
„Dichtbahn, Bitumen“ (Schweißbahn, Daten nach DIN EN ISO 10456:2010-05, konservativer Mittelwert). Zum Vergleich:
[IBO](literatur/literatur.md#ibo_abdichtungen) führt die Polymerbitumen-Dichtungsbahn mit 0,17 W/(m·K); gemessen an
bitumengetränkter Dachpappe sind es 1496 J/(kg·K) trocken bei 20 °C
([FSRI](literatur/literatur.md#fsri_dachpappe)), ein anderes Produkt (699 kg/m³).

Die drei Definitionen verwenden thermisch 0,23 W/(m·K), 1100 kg/m³ und
1000 J/(kg·K), entsprechend 1,10 MJ/(m³·K). Ihre optischen Belege sind
gesondert gespeichert: die dunkle Bahn nach Kotthaus, die graue und helle
Näherung nach PALM. Der thermische Datensatz allein legt keine Albedo fest.

**Tartan und Kunstrasen.** Die Deckschichten tragen PALMs Werte der `pavement_type` 13 und 14 mit den dort genannten
Quellen: Tartan λ 0,12 W/(m·K), ρc 2,12 MJ/(m³·K) (`boden:tartan_pu_epdm`, dort Heldens 2010), Albedo 0,31,
Emissivität 0,91; Kunstrasen λ 0,42 W/(m·K), ρc 0,63 MJ/(m³·K) (`boden:kunstrasen_fasern_verfuellung`, dort Yaghoobian
et al. 2009), Albedo 0,08, Emissivität 0,95 (`klimacheck:oberflaeche:tartan`, `klimacheck:oberflaeche:kunstrasen`).
Schichtdicken der Aufbauten sind Annahmen.

**Bodenklassen.** Natürliche Bodenschichten erhalten die ganze Bodenklasse aus PALMs `soil_pars`
(`palm:soil_pars:<n>`): van-Genuchten-Parameter, Feldkapazität und Welkepunkt (Entscheidung des Projektleiters,
12.11.2026). PALMs Feldkapazität und Welkepunkt lassen sich für die Klassen 1 und 3–6 näherungsweise als Wassergehalte bei
−10 kPa und −1500 kPa auf ihrer Retentionskurve reproduzieren (größte Abweichung rund 0,0063 m³/m³).
Klasse 2 „medium“ weicht deutlicher ab: 0,347/0,151 in der Tabelle gegen 0,306/0,086 gerechnet. Feldkapazitäten aus anderen Retentionskurven passen nicht zu PALMs Kurven. Die
Zuordnung folgt den FAO-Texturklassen der [HWSD](literatur/literatur.md#hwsd2012) (coarse: unter 18 % Ton und über
65 % Sand): Sand und lehmiger Sand → Klasse 1 coarse, sandiger Lehm und Lehm → Klasse 2 medium, Kies, Schotter und
Tragschicht → Klasse 1 coarse (Ks 6,94 · 10⁻⁶ m/s, θs 0,403; PALM-Klasse, nicht gemessen). Sandiger Lehm ist ein
Grenzfall, weil die USDA-Klasse über die 65-%-Sandgrenze reicht.

**Belag ohne eigene Schichten.** Mit Belagflächen aus dem Treiber nutzt PALM nur die Vorgabeschichtung
`dz_soil_default` (1, 2, 4, 6, 14, 26, 54, 186 cm; eine andere `dz_soil` lehnt PALM dann ab, Meldung LSM0029).
Katalogbeläge in einem Paket haben keine eigenen Schichten. Sobald der Treiber `pavement_subsurface_pars` enthält, setzt
PALM für jede Belagfläche `nzt_pavement` zunächst auf die unterste Bodenschicht und übernimmt nur definierte Werte.
Jede Schicht mit angegebener Wärmeleitung und Wärmekapazität setzt die Belagunterkante auf ihren Index;
am Ende gilt die letzte solche Schicht. Eine Zelle ganz ohne Werte behält λ = 0, und der Lauf bricht im Vorlauf ab (SIGFPE in `lsm_timestep`;
`land_surface_model_mod.f90`, Z. 3217–3263 und 5992, [PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)).
Der Treiber füllt diese Zellen deshalb mit PALMs Vorgabeaufbau ihres `pavement_type` (`palm:belagaufbau:<typ>`,
`palm_treiber.belag_unterbau` und `unterbau_ergaenzen`); der Bericht nennt die Anzahl (`belag_unterbau_ergaenzt`).

**z0 der Gebäude.** Ohne Angabe im Gebäudesatz des Pakets gilt PALMs Wert für Gebäudeflächen, 0,001 m (`building_pars`
Parameter 18/36, in allen sieben `building_type` gleich; `urban_surface_mod.f90`, PALM 25.10.1); der Treiber setzt
`building_roughness_length` nur bei gesetztem `z0` (`palm_treiber.parameterfelder`). Für senkrechte und nach unten
gerichtete Flächen berechnet PALM zunächst den Wärmeübergangskoeffizienten nach TUF3D als
`httc = rw · (11,8 + 4,2 · Ueff) − 4`, mit der relativen Rauigkeit `rw = z0 / roughness_concrete`.
`roughness_concrete` beträgt standardmäßig 0,001 m. PALM hebt die effektive Windgeschwindigkeit bei Bedarf so an,
dass der Koeffizient mindestens 0,1 W/(m² K) beträgt. Den daraus berechneten aerodynamischen Widerstand begrenzt
PALM auf 1 bis 300 s/m. Der Faktor 20 zwischen den Rauigkeiten 0,02 m und 0,001 m bezieht sich auf `rw`.
Der Wärmeübergang hängt zusätzlich von der Windgeschwindigkeit, dem Abzug von 4 W/(m² K) und der Begrenzung
des Widerstands ab. Für nach oben gerichtete Flächen übernimmt das Stadtoberflächenmodell die
Widerstandsformulierung des Landoberflächenmodells (`usm_surface_energy_balance`, Zeilen 4755–4816,
[PALM-Quellstand 25.10.1](literatur/literatur.md#palm_source25101)).

**LAI und Hecken.** Die Materialdatenbank enthält Beziehungen für flächige Vegetation und Hecken nach
[Pocock et al. 2010](literatur/literatur.md#pocock2010), Tab. 3 (Sommermonate); Koeffizienten und Messbereich stehen in
der Regel `pocock_lai`, gerechnet in `core/klimacheck_core/hecken.py`:

| Klasse | Darstellung in PALM | LAI | Messbereich |
| --- | --- | --- | --- |
| `gras` | Oberflächenvegetation, LAI → `vegetation_pars[1]` | 7,06 + 4,05 · log₁₀ h | h 0,05–1,45 m |
| `halbnatuerlich` | Oberflächenvegetation, LAI → `vegetation_pars[1]` | 4,31 + 3,33 · log₁₀ h | h 0,05–1,70 m |
| `hecke_alt` (alt, jährlich geschnitten) | aufgelöste LAD-Säule, LAD = LAI/h | 10,27 − 0,58 · s | s 1,5–5,5 m |
| `hecke_neu` (2–20 Jahre) | aufgelöste LAD-Säule, LAD = LAI/h | 2,54 + 1,34 · s | s 1,0–3,0 m |

s = Höhe + halbe Breite. Der Hecken-LAI bezieht sich auf die senkrechte Projektion der Hecke (dort um 10 % Holzanteil
reduziert). Die Vorzeichen der Steigungen fehlen im Textauszug des Artikels; sie sind an Tab. 1 geprüft (mittlere alte
Hecke 4,1 m hoch, 3,6 m breit → 6,85, Tab. 1: 6,8; neue Hecke 1,9 m, 1,3 m → 5,96, Tab. 1: 5,9).
Das erste Beispiel setzt die Regression nur zur Vorzeichenprüfung ungekappt
fort: s = 5,9 m liegt außerhalb des Messbereichs. Die implementierte
Bereichsregel liefert dafür 7,08 bei s = 5,5 m. Annahmen: konstante
LAD über die Höhe (Pocock gibt kein Profil); die Heckenbreite ist der kürzere
zusammenhängende Lauf gleich hoher Heckenzellen in Zeile bzw. Spalte;
außerhalb des Messbereichs gilt der LAI am Bereichsrand (keine Extrapolation).

Die gespeicherten Beziehungen bedeuten keine automatische Neuberechnung
jeder Vegetationsfläche. Der Szenarioeditor verwendet `hecke_neu` nur für
neue oder in der Höhe geänderte Heckenzellen, wenn das Eingangspaket ein
eigenes `veg_lad` hat. Unveränderte Hecken behalten ihre gespeicherte LAD;
ohne eigenes Feld gilt die bisherige Hecken-LAD von 2,0 m²/m³ als Annahme.
Der Treiber verteilt eine eigene Hecken-LAD auf ganze Höhenschichten und
erhält dabei den eingegebenen Blattflächenindex. Die beiden Grasbeziehungen
sind abrufbar, werden im regulären Fallbau jedoch nicht automatisch aus
einer Wuchshöhe berechnet. Der Liebig-Neuaufbau hat einen ausdrücklichen
Aufruf der Heckenregel; bereits gespeicherte Pakete werden nicht beim Lesen
erneut parametrisiert.

**Baum-LAI.** PALM-Einzelbäume erhalten je Parameter den Wert der Maßnahme, sonst den Literaturwert der Gattung
(`pflanze:palm:<Gattung>`, nur Eigenschaften mit Literaturbeleg), sonst die palm_csd-Vorgabe
(`palm_baum.bibliothek`). Sommer-LAI nach [Moser-Reischl et al. 2025](literatur/literatur.md#mosereischl2025)
(Tab. 3, LAI = b · BHD^a beim mittleren BHD der Stichprobe aus Tab. 1) für *Tilia cordata* (3,64),
*Robinia pseudoacacia* (3,84), *Acer platanoides* (3,03), *Prunus avium* (2,72), *Corylus colurna* (3,05),
*Carpinus betulus* (2,70), *Fagus sylvatica* (3,10), *Gleditsia triacanthos* (1,42) und *Quercus robur* (2,45);
Kronenform Kugel bzw. Ellipsoid für Linde, Robinie und Spitzahorn nach
[Franceschi et al. 2022](literatur/literatur.md#franceschi2022) (Tab. 5). Ohne Literaturwert bisher unter anderem
*Picea*, *Juglans*, *Salix*, *Malus* und *Populus*.

Die aus dem mittleren Stichproben-BHD abgeleiteten Bibliothekswerte sind je
Gattung fest gespeichert. Ein anderer Stammdurchmesser der Maßnahme
berechnet den LAI nicht automatisch neu; ein ausdrücklich gesetzter LAI hat
Vorrang. Parameterbäume der mittleren Bearbeitungsstufe verwenden dagegen
ihre Kronengeometrie und Dichteklasse, nicht diese Gattungs-LAI-Regel.

**Laubstreu als PALM-Näherung.** Laubstreu auf Lehm (MOF-Bodenkarte,
Quellcode 12, im vorhandenen Standortpaket Materialcode 102) rechnet als `vegetation_type` 1 mit
`soil_type` 2. Albedo 0,08, Emissivität 0,94 und z0 0,005 m sind PALMs Werte für unbewachsenen Boden
(`palm:vegetation_pars:1`, bare soil, wie die Katalogoberfläche `kultisol_offen`). Das ist eine Näherung für die
Oberflächenwerte, keine Messung der Streu; ihre Dämmwirkung und Wasserspeicherung sind nicht abgebildet. Das Paket führt
je Wert Quelle, Einheit und räumlichen Geltungsbereich (`parameter_quellen`).

## Verzeichnis aller Definitionen

| Kennung | Kategorie | Name | Eigenschaften | Ausgangsschichten |
| --- | --- | --- | ---: | ---: |
| `annahme:granitpflaster_albedo` | optik | Granitpflaster Parktasche, rot/schwarz (Kotthaus G005) | 1 | 0 |
| `annahme:granitpflaster_fahrbahn_albedo` | optik | Granitpflaster Fahrbahn, grau-rot-bunt mit Fuge (Mittel Kotthaus G002/G005) | 1 | 0 |
| `annahme:kronendichte:dicht` | pflanze_3d | Kronendichteklasse dicht | 1 | 0 |
| `annahme:kronendichte:licht` | pflanze_3d | Kronendichteklasse licht | 1 | 0 |
| `annahme:kronendichte:mittel` | pflanze_3d | Kronendichteklasse mittel | 1 | 0 |
| `aufbau:asphalt_road` | aufbau | Asphalt Road | 2 | 0 |
| `aufbau:basalt_brick_road` | aufbau | Basalt Brick Road | 2 | 0 |
| `aufbau:brick_road_yellow_stones` | aufbau | Brick road (yellow stones) | 2 | 0 |
| `aufbau:concrete_pavement_gray` | aufbau | Concrete Pavement Gray | 2 | 0 |
| `aufbau:concrete_pavement_gray_with_gravel` | aufbau | concrete_pavement_gray_with_gravel | 2 | 0 |
| `aufbau:concrete_pavement_light` | aufbau | Concrete Pavement Light | 2 | 0 |
| `aufbau:dark_basalt_gravel_urban_squares` | aufbau | dark_basalt_gravel_urban_squares | 2 | 0 |
| `aufbau:default_unsealed_soil_sandy_loam` | aufbau | Default Unsealed Soil (Sandy Loam) | 1 | 0 |
| `aufbau:granit_pavement_single_stones` | aufbau | Granit Pavement (single stones) | 2 | 0 |
| `aufbau:gravel` | aufbau | Gravel | 2 | 0 |
| `aufbau:kunstrasen` | aufbau | Kunstrasen | 2 | 0 |
| `aufbau:loamy_soil` | aufbau | Loamy Soil | 1 | 0 |
| `aufbau:naeherung_durchlaessiges_parkplatzpflaster` | aufbau | Naeherung: durchlaessiges Parkplatzpflaster | 2 | 0 |
| `aufbau:naeherung_heller_loser_schotter_kies` | aufbau | Naeherung: heller loser Schotter/Kies | 2 | 0 |
| `aufbau:natural_stone_sealed_red` | aufbau | natural_stone_sealed_red | 2 | 0 |
| `aufbau:pavement_concrete_used_dirty` | aufbau | Pavement (Concrete), used/ dirty | 2 | 0 |
| `aufbau:sandy_soil` | aufbau | Sandy Soil | 1 | 0 |
| `aufbau:schule_buero_aussenwand_wdvs` | aufbau | Schule/Buero Aussenwand WDVS | 0 | 3 |
| `aufbau:schule_buero_flachdach` | aufbau | Schule/Buero Flachdach | 0 | 3 |
| `aufbau:tartarn` | aufbau | Tartarn | 2 | 0 |
| `aufbau:water_bound_surface_urban_squares` | aufbau | water_bound_surface_urban_squares | 2 | 0 |
| `aufbau:wood_planks` | aufbau | Wood Planks | 2 | 0 |
| `boden:asphalt_with_basalt` | boden | Asphalt (with Basalt) | 2 | 0 |
| `boden:basalt` | boden | Basalt | 2 | 0 |
| `boden:brick` | boden | Brick | 2 | 0 |
| `boden:cement_concrete` | boden | Cement Concrete | 2 | 0 |
| `boden:elastikschicht_gummigranulat` | boden | Elastikschicht Gummigranulat | 2 | 0 |
| `boden:granite` | boden | Granite | 2 | 0 |
| `boden:kunstrasen_fasern_verfuellung` | boden | Kunstrasen Fasern+Verfuellung | 2 | 0 |
| `boden:legacy_basalt` | boden | LEGACY: Basalt | 2 | 0 |
| `boden:legacy_cement_concrete` | boden | LEGACY: Cement Concrete | 2 | 0 |
| `boden:legacy_loam` | boden | LEGACY: Loam | 8 | 0 |
| `boden:legacy_loamy_sand` | boden | LEGACY: Loamy Sand | 8 | 0 |
| `boden:legacy_sand` | boden | LEGACY: Sand | 8 | 0 |
| `boden:legacy_sandy_loam` | boden | LEGACY: Sandy Loam | 8 | 0 |
| `boden:legacy_wood_planks` | boden | LEGACY: Wood Planks | 2 | 0 |
| `boden:loam` | boden | Loam | 8 | 0 |
| `boden:loamy_sand` | boden | Loamy Sand | 8 | 0 |
| `boden:mineral_concrete` | boden | Mineral Concrete | 2 | 0 |
| `boden:naeherung_durchlaessiger_kies_schotter` | boden | Naeherung: durchlaessiger Kies/Schotter | 2 | 0 |
| `boden:naeherung_ungebundene_mineralische_tragschicht` | boden | Naeherung: ungebundene mineralische Tragschicht | 2 | 0 |
| `boden:sand` | boden | Sand | 8 | 0 |
| `boden:sandy_loam` | boden | Sandy Loam | 8 | 0 |
| `boden:styrofoam` | boden | Styrofoam | 2 | 0 |
| `boden:tartan_pu_epdm` | boden | Tartan PU/EPDM | 2 | 0 |
| `boden:wood_planks` | boden | Wood Planks | 2 | 0 |
| `klimacheck:laufvorgaben` | initialisierung | KlimaCheck Fallbau: Boden- und Kronenvorgaben | 0 | 0 |
| `klimacheck:oberflaeche:asphalt` | oberflaeche | asphalt | 5 | 0 |
| `klimacheck:oberflaeche:beet` | oberflaeche | beet | 15 | 0 |
| `klimacheck:oberflaeche:beton` | oberflaeche | beton | 5 | 0 |
| `klimacheck:oberflaeche:boden_offen` | oberflaeche | boden_offen | 15 | 0 |
| `klimacheck:oberflaeche:gehoelz` | oberflaeche | gehoelz | 15 | 0 |
| `klimacheck:oberflaeche:granit_fahrbahn` | oberflaeche | granit_fahrbahn | 5 | 0 |
| `klimacheck:oberflaeche:granit_parktasche` | oberflaeche | granit_parktasche | 5 | 0 |
| `klimacheck:oberflaeche:kies` | oberflaeche | kies | 5 | 0 |
| `klimacheck:oberflaeche:kultisol_offen` | oberflaeche | kultisol_offen | 15 | 0 |
| `klimacheck:oberflaeche:kunstrasen` | oberflaeche | kunstrasen | 5 | 0 |
| `klimacheck:oberflaeche:pflaster` | oberflaeche | pflaster | 5 | 0 |
| `klimacheck:oberflaeche:pflaster_standard` | oberflaeche | pflaster_standard | 5 | 0 |
| `klimacheck:oberflaeche:rasen` | oberflaeche | rasen | 15 | 0 |
| `klimacheck:oberflaeche:sand` | oberflaeche | sand | 15 | 0 |
| `klimacheck:oberflaeche:tartan` | oberflaeche | tartan | 5 | 0 |
| `klimacheck:oberflaeche:tennenbelag` | oberflaeche | tennenbelag | 5 | 0 |
| `klimacheck:oberflaeche:wasser` | oberflaeche | wasser | 8 | 0 |
| `legacy:oberflaeche:Asphalt` | oberflaeche | Asphalt | 7 | 0 |
| `legacy:oberflaeche:Offenpflaster` | oberflaeche | Offenpflaster | 7 | 0 |
| `legacy:oberflaeche:Pflaster` | oberflaeche | Pflaster | 7 | 0 |
| `legacy:oberflaeche:Rasen` | oberflaeche | Rasen | 7 | 0 |
| `legacy:oberflaeche:Sand` | oberflaeche | Sand | 7 | 0 |
| `legacy:oberflaeche:Sportbelag` | oberflaeche | Sportbelag | 7 | 0 |
| `legacy:oberflaeche:green-roof` | oberflaeche | green-roof | 7 | 0 |
| `legacy:oberflaeche:hedge` | oberflaeche | hedge | 7 | 0 |
| `legacy:oberflaeche:none` | oberflaeche | none | 7 | 0 |
| `legacy:oberflaeche:normal-roof` | oberflaeche | normal-roof | 7 | 0 |
| `legacy:oberflaeche:tree` | oberflaeche | tree | 7 | 0 |
| `legacy:reduziert:Lehm` | material | Lehm (reduziert) | 8 | 0 |
| `legacy:reduzierter_aufbau:lehm:0` | aufbau | Lehm · ungedämmt | 10 | 1 |
| `legacy:reduzierter_aufbau:lehm:1` | aufbau | Lehm · gedämmt | 10 | 1 |
| `material:asphalt_bitumen_dark` | material | Asphalt Bitumen_dark | 6 | 0 |
| `material:concrete_lightweight` | material | Concrete: lightweight | 4 | 0 |
| `material:default_concrete` | material | Default Concrete | 4 | 0 |
| `material:default_concrete_eternit` | material | default concrete_eternit | 6 | 0 |
| `material:default_insulation` | material | Default Insulation | 4 | 0 |
| `material:default_plaster` | material | Default Plaster | 6 | 0 |
| `material:glas` | material | Glas | 4 | 0 |
| `material:legacy_default_brick_burned` | material | LEGACY: Default Brick: burned | 6 | 0 |
| `material:naeherung_dunkel_beschichtetes_stahlblech` | material | Naeherung: dunkel beschichtetes Stahlblech | 6 | 0 |
| `material:naeherung_graue_flachdachbahn` | material | Naeherung: graue Flachdachbahn | 6 | 0 |
| `material:naeherung_helle_flachdachbahn` | material | Naeherung: helle Flachdachbahn | 6 | 0 |
| `material:naeherung_helles_stahlblech` | material | Naeherung: helles Stahlblech | 6 | 0 |
| `material:naeherung_rohes_stahlblech` | material | Naeherung: rohes Stahlblech | 6 | 0 |
| `material:plexiglass` | material | Plexiglass | 4 | 0 |
| `material:pvc` | material | PVC | 5 | 0 |
| `material:roofing_tile` | material | Roofing: tile | 6 | 0 |
| `material:roofing_tile_dark` | material | roofing_tile_dark | 6 | 0 |
| `material:roofing_tile_slate` | material | roofing_tile_slate | 6 | 0 |
| `material:steel` | material | Steel | 6 | 0 |
| `material:vollziegel` | material | Vollziegel | 4 | 0 |
| `palm:albedo_pars:1` | optik | PALM albedo_pars, Typ 1 | 4 | 0 |
| `palm:albedo_pars:10` | optik | PALM albedo_pars, Typ 10 | 4 | 0 |
| `palm:albedo_pars:11` | optik | PALM albedo_pars, Typ 11 | 4 | 0 |
| `palm:albedo_pars:12` | optik | PALM albedo_pars, Typ 12 | 4 | 0 |
| `palm:albedo_pars:13` | optik | PALM albedo_pars, Typ 13 | 4 | 0 |
| `palm:albedo_pars:14` | optik | PALM albedo_pars, Typ 14 | 4 | 0 |
| `palm:albedo_pars:15` | optik | PALM albedo_pars, Typ 15 | 4 | 0 |
| `palm:albedo_pars:16` | optik | PALM albedo_pars, Typ 16 | 4 | 0 |
| `palm:albedo_pars:17` | optik | PALM albedo_pars, Typ 17 | 4 | 0 |
| `palm:albedo_pars:18` | optik | PALM albedo_pars, Typ 18 | 4 | 0 |
| `palm:albedo_pars:19` | optik | PALM albedo_pars, Typ 19 | 4 | 0 |
| `palm:albedo_pars:2` | optik | PALM albedo_pars, Typ 2 | 4 | 0 |
| `palm:albedo_pars:20` | optik | PALM albedo_pars, Typ 20 | 4 | 0 |
| `palm:albedo_pars:21` | optik | PALM albedo_pars, Typ 21 | 4 | 0 |
| `palm:albedo_pars:22` | optik | PALM albedo_pars, Typ 22 | 4 | 0 |
| `palm:albedo_pars:23` | optik | PALM albedo_pars, Typ 23 | 4 | 0 |
| `palm:albedo_pars:24` | optik | PALM albedo_pars, Typ 24 | 4 | 0 |
| `palm:albedo_pars:25` | optik | PALM albedo_pars, Typ 25 | 4 | 0 |
| `palm:albedo_pars:26` | optik | PALM albedo_pars, Typ 26 | 4 | 0 |
| `palm:albedo_pars:27` | optik | PALM albedo_pars, Typ 27 | 4 | 0 |
| `palm:albedo_pars:28` | optik | PALM albedo_pars, Typ 28 | 4 | 0 |
| `palm:albedo_pars:29` | optik | PALM albedo_pars, Typ 29 | 4 | 0 |
| `palm:albedo_pars:3` | optik | PALM albedo_pars, Typ 3 | 4 | 0 |
| `palm:albedo_pars:30` | optik | PALM albedo_pars, Typ 30 | 4 | 0 |
| `palm:albedo_pars:31` | optik | PALM albedo_pars, Typ 31 | 4 | 0 |
| `palm:albedo_pars:32` | optik | PALM albedo_pars, Typ 32 | 4 | 0 |
| `palm:albedo_pars:33` | optik | PALM albedo_pars, Typ 33 | 4 | 0 |
| `palm:albedo_pars:34` | optik | PALM albedo_pars, Typ 34 | 4 | 0 |
| `palm:albedo_pars:35` | optik | PALM albedo_pars, Typ 35 | 4 | 0 |
| `palm:albedo_pars:36` | optik | PALM albedo_pars, Typ 36 | 4 | 0 |
| `palm:albedo_pars:37` | optik | PALM albedo_pars, Typ 37 | 4 | 0 |
| `palm:albedo_pars:38` | optik | PALM albedo_pars, Typ 38 | 4 | 0 |
| `palm:albedo_pars:39` | optik | PALM albedo_pars, Typ 39 | 4 | 0 |
| `palm:albedo_pars:4` | optik | PALM albedo_pars, Typ 4 | 4 | 0 |
| `palm:albedo_pars:40` | optik | PALM albedo_pars, Typ 40 | 4 | 0 |
| `palm:albedo_pars:41` | optik | PALM albedo_pars, Typ 41 | 4 | 0 |
| `palm:albedo_pars:42` | optik | PALM albedo_pars, Typ 42 | 4 | 0 |
| `palm:albedo_pars:5` | optik | PALM albedo_pars, Typ 5 | 4 | 0 |
| `palm:albedo_pars:6` | optik | PALM albedo_pars, Typ 6 | 4 | 0 |
| `palm:albedo_pars:7` | optik | PALM albedo_pars, Typ 7 | 4 | 0 |
| `palm:albedo_pars:8` | optik | PALM albedo_pars, Typ 8 | 4 | 0 |
| `palm:albedo_pars:9` | optik | PALM albedo_pars, Typ 9 | 4 | 0 |
| `palm:belagaufbau:1` | aufbau | PALM Belagaufbau Typ 1 | 0 | 8 |
| `palm:belagaufbau:10` | aufbau | PALM Belagaufbau Typ 10 | 0 | 8 |
| `palm:belagaufbau:11` | aufbau | PALM Belagaufbau Typ 11 | 0 | 8 |
| `palm:belagaufbau:12` | aufbau | PALM Belagaufbau Typ 12 | 0 | 8 |
| `palm:belagaufbau:13` | aufbau | PALM Belagaufbau Typ 13 | 0 | 8 |
| `palm:belagaufbau:14` | aufbau | PALM Belagaufbau Typ 14 | 0 | 8 |
| `palm:belagaufbau:15` | aufbau | PALM Belagaufbau Typ 15 | 0 | 8 |
| `palm:belagaufbau:2` | aufbau | PALM Belagaufbau Typ 2 | 0 | 8 |
| `palm:belagaufbau:3` | aufbau | PALM Belagaufbau Typ 3 | 0 | 8 |
| `palm:belagaufbau:4` | aufbau | PALM Belagaufbau Typ 4 | 0 | 8 |
| `palm:belagaufbau:5` | aufbau | PALM Belagaufbau Typ 5 | 0 | 8 |
| `palm:belagaufbau:6` | aufbau | PALM Belagaufbau Typ 6 | 0 | 8 |
| `palm:belagaufbau:7` | aufbau | PALM Belagaufbau Typ 7 | 0 | 8 |
| `palm:belagaufbau:8` | aufbau | PALM Belagaufbau Typ 8 | 0 | 8 |
| `palm:belagaufbau:9` | aufbau | PALM Belagaufbau Typ 9 | 0 | 8 |
| `palm:belagstoff:10:0` | material | Effektive PALM-Belagsschicht 10/0 | 2 | 0 |
| `palm:belagstoff:10:1` | material | Effektive PALM-Belagsschicht 10/1 | 2 | 0 |
| `palm:belagstoff:10:2` | material | Effektive PALM-Belagsschicht 10/2 | 2 | 0 |
| `palm:belagstoff:10:3` | material | Effektive PALM-Belagsschicht 10/3 | 2 | 0 |
| `palm:belagstoff:10:4` | material | Effektive PALM-Belagsschicht 10/4 | 2 | 0 |
| `palm:belagstoff:11:0` | material | Effektive PALM-Belagsschicht 11/0 | 2 | 0 |
| `palm:belagstoff:11:1` | material | Effektive PALM-Belagsschicht 11/1 | 2 | 0 |
| `palm:belagstoff:11:2` | material | Effektive PALM-Belagsschicht 11/2 | 2 | 0 |
| `palm:belagstoff:11:3` | material | Effektive PALM-Belagsschicht 11/3 | 2 | 0 |
| `palm:belagstoff:11:4` | material | Effektive PALM-Belagsschicht 11/4 | 2 | 0 |
| `palm:belagstoff:12:0` | material | Effektive PALM-Belagsschicht 12/0 | 2 | 0 |
| `palm:belagstoff:12:1` | material | Effektive PALM-Belagsschicht 12/1 | 2 | 0 |
| `palm:belagstoff:12:2` | material | Effektive PALM-Belagsschicht 12/2 | 2 | 0 |
| `palm:belagstoff:13:0` | material | Effektive PALM-Belagsschicht 13/0 | 2 | 0 |
| `palm:belagstoff:13:1` | material | Effektive PALM-Belagsschicht 13/1 | 2 | 0 |
| `palm:belagstoff:13:2` | material | Effektive PALM-Belagsschicht 13/2 | 2 | 0 |
| `palm:belagstoff:13:3` | material | Effektive PALM-Belagsschicht 13/3 | 2 | 0 |
| `palm:belagstoff:14:0` | material | Effektive PALM-Belagsschicht 14/0 | 2 | 0 |
| `palm:belagstoff:14:1` | material | Effektive PALM-Belagsschicht 14/1 | 2 | 0 |
| `palm:belagstoff:14:2` | material | Effektive PALM-Belagsschicht 14/2 | 2 | 0 |
| `palm:belagstoff:14:3` | material | Effektive PALM-Belagsschicht 14/3 | 2 | 0 |
| `palm:belagstoff:15:0` | material | Effektive PALM-Belagsschicht 15/0 | 2 | 0 |
| `palm:belagstoff:15:1` | material | Effektive PALM-Belagsschicht 15/1 | 2 | 0 |
| `palm:belagstoff:15:2` | material | Effektive PALM-Belagsschicht 15/2 | 2 | 0 |
| `palm:belagstoff:15:3` | material | Effektive PALM-Belagsschicht 15/3 | 2 | 0 |
| `palm:belagstoff:1:0` | material | Effektive PALM-Belagsschicht 1/0 | 2 | 0 |
| `palm:belagstoff:1:1` | material | Effektive PALM-Belagsschicht 1/1 | 2 | 0 |
| `palm:belagstoff:1:2` | material | Effektive PALM-Belagsschicht 1/2 | 2 | 0 |
| `palm:belagstoff:1:3` | material | Effektive PALM-Belagsschicht 1/3 | 2 | 0 |
| `palm:belagstoff:1:4` | material | Effektive PALM-Belagsschicht 1/4 | 2 | 0 |
| `palm:belagstoff:1:5` | material | Effektive PALM-Belagsschicht 1/5 | 2 | 0 |
| `palm:belagstoff:1:6` | material | Effektive PALM-Belagsschicht 1/6 | 2 | 0 |
| `palm:belagstoff:2:0` | material | Effektive PALM-Belagsschicht 2/0 | 2 | 0 |
| `palm:belagstoff:2:1` | material | Effektive PALM-Belagsschicht 2/1 | 2 | 0 |
| `palm:belagstoff:2:2` | material | Effektive PALM-Belagsschicht 2/2 | 2 | 0 |
| `palm:belagstoff:2:3` | material | Effektive PALM-Belagsschicht 2/3 | 2 | 0 |
| `palm:belagstoff:2:4` | material | Effektive PALM-Belagsschicht 2/4 | 2 | 0 |
| `palm:belagstoff:2:5` | material | Effektive PALM-Belagsschicht 2/5 | 2 | 0 |
| `palm:belagstoff:2:6` | material | Effektive PALM-Belagsschicht 2/6 | 2 | 0 |
| `palm:belagstoff:3:0` | material | Effektive PALM-Belagsschicht 3/0 | 2 | 0 |
| `palm:belagstoff:3:1` | material | Effektive PALM-Belagsschicht 3/1 | 2 | 0 |
| `palm:belagstoff:3:2` | material | Effektive PALM-Belagsschicht 3/2 | 2 | 0 |
| `palm:belagstoff:3:3` | material | Effektive PALM-Belagsschicht 3/3 | 2 | 0 |
| `palm:belagstoff:3:4` | material | Effektive PALM-Belagsschicht 3/4 | 2 | 0 |
| `palm:belagstoff:3:5` | material | Effektive PALM-Belagsschicht 3/5 | 2 | 0 |
| `palm:belagstoff:3:6` | material | Effektive PALM-Belagsschicht 3/6 | 2 | 0 |
| `palm:belagstoff:4:0` | material | Effektive PALM-Belagsschicht 4/0 | 2 | 0 |
| `palm:belagstoff:4:1` | material | Effektive PALM-Belagsschicht 4/1 | 2 | 0 |
| `palm:belagstoff:4:2` | material | Effektive PALM-Belagsschicht 4/2 | 2 | 0 |
| `palm:belagstoff:4:3` | material | Effektive PALM-Belagsschicht 4/3 | 2 | 0 |
| `palm:belagstoff:4:4` | material | Effektive PALM-Belagsschicht 4/4 | 2 | 0 |
| `palm:belagstoff:4:5` | material | Effektive PALM-Belagsschicht 4/5 | 2 | 0 |
| `palm:belagstoff:4:6` | material | Effektive PALM-Belagsschicht 4/6 | 2 | 0 |
| `palm:belagstoff:5:0` | material | Effektive PALM-Belagsschicht 5/0 | 2 | 0 |
| `palm:belagstoff:5:1` | material | Effektive PALM-Belagsschicht 5/1 | 2 | 0 |
| `palm:belagstoff:5:2` | material | Effektive PALM-Belagsschicht 5/2 | 2 | 0 |
| `palm:belagstoff:5:3` | material | Effektive PALM-Belagsschicht 5/3 | 2 | 0 |
| `palm:belagstoff:5:4` | material | Effektive PALM-Belagsschicht 5/4 | 2 | 0 |
| `palm:belagstoff:5:5` | material | Effektive PALM-Belagsschicht 5/5 | 2 | 0 |
| `palm:belagstoff:5:6` | material | Effektive PALM-Belagsschicht 5/6 | 2 | 0 |
| `palm:belagstoff:6:0` | material | Effektive PALM-Belagsschicht 6/0 | 2 | 0 |
| `palm:belagstoff:6:1` | material | Effektive PALM-Belagsschicht 6/1 | 2 | 0 |
| `palm:belagstoff:6:2` | material | Effektive PALM-Belagsschicht 6/2 | 2 | 0 |
| `palm:belagstoff:6:3` | material | Effektive PALM-Belagsschicht 6/3 | 2 | 0 |
| `palm:belagstoff:6:4` | material | Effektive PALM-Belagsschicht 6/4 | 2 | 0 |
| `palm:belagstoff:6:5` | material | Effektive PALM-Belagsschicht 6/5 | 2 | 0 |
| `palm:belagstoff:6:6` | material | Effektive PALM-Belagsschicht 6/6 | 2 | 0 |
| `palm:belagstoff:7:0` | material | Effektive PALM-Belagsschicht 7/0 | 2 | 0 |
| `palm:belagstoff:7:1` | material | Effektive PALM-Belagsschicht 7/1 | 2 | 0 |
| `palm:belagstoff:7:2` | material | Effektive PALM-Belagsschicht 7/2 | 2 | 0 |
| `palm:belagstoff:7:3` | material | Effektive PALM-Belagsschicht 7/3 | 2 | 0 |
| `palm:belagstoff:7:4` | material | Effektive PALM-Belagsschicht 7/4 | 2 | 0 |
| `palm:belagstoff:8:0` | material | Effektive PALM-Belagsschicht 8/0 | 2 | 0 |
| `palm:belagstoff:8:1` | material | Effektive PALM-Belagsschicht 8/1 | 2 | 0 |
| `palm:belagstoff:8:2` | material | Effektive PALM-Belagsschicht 8/2 | 2 | 0 |
| `palm:belagstoff:8:3` | material | Effektive PALM-Belagsschicht 8/3 | 2 | 0 |
| `palm:belagstoff:8:4` | material | Effektive PALM-Belagsschicht 8/4 | 2 | 0 |
| `palm:belagstoff:9:0` | material | Effektive PALM-Belagsschicht 9/0 | 2 | 0 |
| `palm:belagstoff:9:1` | material | Effektive PALM-Belagsschicht 9/1 | 2 | 0 |
| `palm:belagstoff:9:2` | material | Effektive PALM-Belagsschicht 9/2 | 2 | 0 |
| `palm:belagstoff:9:3` | material | Effektive PALM-Belagsschicht 9/3 | 2 | 0 |
| `palm:belagstoff:9:4` | material | Effektive PALM-Belagsschicht 9/4 | 2 | 0 |
| `palm:csd:wertebereiche` | modellparameter | palm_csd Wertebereiche und Vorgaben | 0 | 0 |
| `palm:gebaeudeaufbau:wall_agfl:1` | aufbau | PALM wall_agfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:2` | aufbau | PALM wall_agfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:3` | aufbau | PALM wall_agfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:4` | aufbau | PALM wall_agfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:5` | aufbau | PALM wall_agfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:6` | aufbau | PALM wall_agfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_agfl:7` | aufbau | PALM wall_agfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:1` | aufbau | PALM wall_gfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:2` | aufbau | PALM wall_gfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:3` | aufbau | PALM wall_gfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:4` | aufbau | PALM wall_gfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:5` | aufbau | PALM wall_gfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:6` | aufbau | PALM wall_gfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_gfl:7` | aufbau | PALM wall_gfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:1` | aufbau | PALM wall_roof, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:2` | aufbau | PALM wall_roof, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:3` | aufbau | PALM wall_roof, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:4` | aufbau | PALM wall_roof, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:5` | aufbau | PALM wall_roof, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:6` | aufbau | PALM wall_roof, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:wall_roof:7` | aufbau | PALM wall_roof, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:1` | aufbau | PALM win_agfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:2` | aufbau | PALM win_agfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:3` | aufbau | PALM win_agfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:4` | aufbau | PALM win_agfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:5` | aufbau | PALM win_agfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:6` | aufbau | PALM win_agfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_agfl:7` | aufbau | PALM win_agfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:1` | aufbau | PALM win_gfl, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:2` | aufbau | PALM win_gfl, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:3` | aufbau | PALM win_gfl, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:4` | aufbau | PALM win_gfl, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:5` | aufbau | PALM win_gfl, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:6` | aufbau | PALM win_gfl, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_gfl:7` | aufbau | PALM win_gfl, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:1` | aufbau | PALM win_roof, Gebaeudetyp 1 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:2` | aufbau | PALM win_roof, Gebaeudetyp 2 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:3` | aufbau | PALM win_roof, Gebaeudetyp 3 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:4` | aufbau | PALM win_roof, Gebaeudetyp 4 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:5` | aufbau | PALM win_roof, Gebaeudetyp 5 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:6` | aufbau | PALM win_roof, Gebaeudetyp 6 | 3 | 4 |
| `palm:gebaeudeaufbau:win_roof:7` | aufbau | PALM win_roof, Gebaeudetyp 7 | 3 | 4 |
| `palm:gebaeudestoff:wall_agfl:1:0` | material | Effektiver PALM-Baustoff wall_agfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:1` | material | Effektiver PALM-Baustoff wall_agfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:2` | material | Effektiver PALM-Baustoff wall_agfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:1:3` | material | Effektiver PALM-Baustoff wall_agfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:0` | material | Effektiver PALM-Baustoff wall_agfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:1` | material | Effektiver PALM-Baustoff wall_agfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:2` | material | Effektiver PALM-Baustoff wall_agfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:2:3` | material | Effektiver PALM-Baustoff wall_agfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:0` | material | Effektiver PALM-Baustoff wall_agfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:1` | material | Effektiver PALM-Baustoff wall_agfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:2` | material | Effektiver PALM-Baustoff wall_agfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:3:3` | material | Effektiver PALM-Baustoff wall_agfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:0` | material | Effektiver PALM-Baustoff wall_agfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:1` | material | Effektiver PALM-Baustoff wall_agfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:2` | material | Effektiver PALM-Baustoff wall_agfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:4:3` | material | Effektiver PALM-Baustoff wall_agfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:0` | material | Effektiver PALM-Baustoff wall_agfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:1` | material | Effektiver PALM-Baustoff wall_agfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:2` | material | Effektiver PALM-Baustoff wall_agfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:5:3` | material | Effektiver PALM-Baustoff wall_agfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:0` | material | Effektiver PALM-Baustoff wall_agfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:1` | material | Effektiver PALM-Baustoff wall_agfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:2` | material | Effektiver PALM-Baustoff wall_agfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:6:3` | material | Effektiver PALM-Baustoff wall_agfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:0` | material | Effektiver PALM-Baustoff wall_agfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:1` | material | Effektiver PALM-Baustoff wall_agfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:2` | material | Effektiver PALM-Baustoff wall_agfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_agfl:7:3` | material | Effektiver PALM-Baustoff wall_agfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:0` | material | Effektiver PALM-Baustoff wall_gfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:1` | material | Effektiver PALM-Baustoff wall_gfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:2` | material | Effektiver PALM-Baustoff wall_gfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:1:3` | material | Effektiver PALM-Baustoff wall_gfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:0` | material | Effektiver PALM-Baustoff wall_gfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:1` | material | Effektiver PALM-Baustoff wall_gfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:2` | material | Effektiver PALM-Baustoff wall_gfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:2:3` | material | Effektiver PALM-Baustoff wall_gfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:0` | material | Effektiver PALM-Baustoff wall_gfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:1` | material | Effektiver PALM-Baustoff wall_gfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:2` | material | Effektiver PALM-Baustoff wall_gfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:3:3` | material | Effektiver PALM-Baustoff wall_gfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:0` | material | Effektiver PALM-Baustoff wall_gfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:1` | material | Effektiver PALM-Baustoff wall_gfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:2` | material | Effektiver PALM-Baustoff wall_gfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:4:3` | material | Effektiver PALM-Baustoff wall_gfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:0` | material | Effektiver PALM-Baustoff wall_gfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:1` | material | Effektiver PALM-Baustoff wall_gfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:2` | material | Effektiver PALM-Baustoff wall_gfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:5:3` | material | Effektiver PALM-Baustoff wall_gfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:0` | material | Effektiver PALM-Baustoff wall_gfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:1` | material | Effektiver PALM-Baustoff wall_gfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:2` | material | Effektiver PALM-Baustoff wall_gfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:6:3` | material | Effektiver PALM-Baustoff wall_gfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:0` | material | Effektiver PALM-Baustoff wall_gfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:1` | material | Effektiver PALM-Baustoff wall_gfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:2` | material | Effektiver PALM-Baustoff wall_gfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_gfl:7:3` | material | Effektiver PALM-Baustoff wall_gfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:0` | material | Effektiver PALM-Baustoff wall_roof/1/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:1` | material | Effektiver PALM-Baustoff wall_roof/1/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:2` | material | Effektiver PALM-Baustoff wall_roof/1/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:1:3` | material | Effektiver PALM-Baustoff wall_roof/1/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:0` | material | Effektiver PALM-Baustoff wall_roof/2/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:1` | material | Effektiver PALM-Baustoff wall_roof/2/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:2` | material | Effektiver PALM-Baustoff wall_roof/2/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:2:3` | material | Effektiver PALM-Baustoff wall_roof/2/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:0` | material | Effektiver PALM-Baustoff wall_roof/3/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:1` | material | Effektiver PALM-Baustoff wall_roof/3/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:2` | material | Effektiver PALM-Baustoff wall_roof/3/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:3:3` | material | Effektiver PALM-Baustoff wall_roof/3/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:0` | material | Effektiver PALM-Baustoff wall_roof/4/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:1` | material | Effektiver PALM-Baustoff wall_roof/4/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:2` | material | Effektiver PALM-Baustoff wall_roof/4/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:4:3` | material | Effektiver PALM-Baustoff wall_roof/4/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:0` | material | Effektiver PALM-Baustoff wall_roof/5/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:1` | material | Effektiver PALM-Baustoff wall_roof/5/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:2` | material | Effektiver PALM-Baustoff wall_roof/5/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:5:3` | material | Effektiver PALM-Baustoff wall_roof/5/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:0` | material | Effektiver PALM-Baustoff wall_roof/6/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:1` | material | Effektiver PALM-Baustoff wall_roof/6/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:2` | material | Effektiver PALM-Baustoff wall_roof/6/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:6:3` | material | Effektiver PALM-Baustoff wall_roof/6/3 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:0` | material | Effektiver PALM-Baustoff wall_roof/7/0 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:1` | material | Effektiver PALM-Baustoff wall_roof/7/1 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:2` | material | Effektiver PALM-Baustoff wall_roof/7/2 | 2 | 0 |
| `palm:gebaeudestoff:wall_roof:7:3` | material | Effektiver PALM-Baustoff wall_roof/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:0` | material | Effektiver PALM-Baustoff win_agfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:1` | material | Effektiver PALM-Baustoff win_agfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:2` | material | Effektiver PALM-Baustoff win_agfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:1:3` | material | Effektiver PALM-Baustoff win_agfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:0` | material | Effektiver PALM-Baustoff win_agfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:1` | material | Effektiver PALM-Baustoff win_agfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:2` | material | Effektiver PALM-Baustoff win_agfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:2:3` | material | Effektiver PALM-Baustoff win_agfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:0` | material | Effektiver PALM-Baustoff win_agfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:1` | material | Effektiver PALM-Baustoff win_agfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:2` | material | Effektiver PALM-Baustoff win_agfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:3:3` | material | Effektiver PALM-Baustoff win_agfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:0` | material | Effektiver PALM-Baustoff win_agfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:1` | material | Effektiver PALM-Baustoff win_agfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:2` | material | Effektiver PALM-Baustoff win_agfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:4:3` | material | Effektiver PALM-Baustoff win_agfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:0` | material | Effektiver PALM-Baustoff win_agfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:1` | material | Effektiver PALM-Baustoff win_agfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:2` | material | Effektiver PALM-Baustoff win_agfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:5:3` | material | Effektiver PALM-Baustoff win_agfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:0` | material | Effektiver PALM-Baustoff win_agfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:1` | material | Effektiver PALM-Baustoff win_agfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:2` | material | Effektiver PALM-Baustoff win_agfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:6:3` | material | Effektiver PALM-Baustoff win_agfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:0` | material | Effektiver PALM-Baustoff win_agfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:1` | material | Effektiver PALM-Baustoff win_agfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:2` | material | Effektiver PALM-Baustoff win_agfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_agfl:7:3` | material | Effektiver PALM-Baustoff win_agfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:0` | material | Effektiver PALM-Baustoff win_gfl/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:1` | material | Effektiver PALM-Baustoff win_gfl/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:2` | material | Effektiver PALM-Baustoff win_gfl/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:1:3` | material | Effektiver PALM-Baustoff win_gfl/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:0` | material | Effektiver PALM-Baustoff win_gfl/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:1` | material | Effektiver PALM-Baustoff win_gfl/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:2` | material | Effektiver PALM-Baustoff win_gfl/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:2:3` | material | Effektiver PALM-Baustoff win_gfl/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:0` | material | Effektiver PALM-Baustoff win_gfl/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:1` | material | Effektiver PALM-Baustoff win_gfl/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:2` | material | Effektiver PALM-Baustoff win_gfl/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:3:3` | material | Effektiver PALM-Baustoff win_gfl/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:0` | material | Effektiver PALM-Baustoff win_gfl/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:1` | material | Effektiver PALM-Baustoff win_gfl/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:2` | material | Effektiver PALM-Baustoff win_gfl/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:4:3` | material | Effektiver PALM-Baustoff win_gfl/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:0` | material | Effektiver PALM-Baustoff win_gfl/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:1` | material | Effektiver PALM-Baustoff win_gfl/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:2` | material | Effektiver PALM-Baustoff win_gfl/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:5:3` | material | Effektiver PALM-Baustoff win_gfl/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:0` | material | Effektiver PALM-Baustoff win_gfl/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:1` | material | Effektiver PALM-Baustoff win_gfl/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:2` | material | Effektiver PALM-Baustoff win_gfl/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:6:3` | material | Effektiver PALM-Baustoff win_gfl/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:0` | material | Effektiver PALM-Baustoff win_gfl/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:1` | material | Effektiver PALM-Baustoff win_gfl/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:2` | material | Effektiver PALM-Baustoff win_gfl/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_gfl:7:3` | material | Effektiver PALM-Baustoff win_gfl/7/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:0` | material | Effektiver PALM-Baustoff win_roof/1/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:1` | material | Effektiver PALM-Baustoff win_roof/1/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:2` | material | Effektiver PALM-Baustoff win_roof/1/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:1:3` | material | Effektiver PALM-Baustoff win_roof/1/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:0` | material | Effektiver PALM-Baustoff win_roof/2/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:1` | material | Effektiver PALM-Baustoff win_roof/2/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:2` | material | Effektiver PALM-Baustoff win_roof/2/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:2:3` | material | Effektiver PALM-Baustoff win_roof/2/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:0` | material | Effektiver PALM-Baustoff win_roof/3/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:1` | material | Effektiver PALM-Baustoff win_roof/3/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:2` | material | Effektiver PALM-Baustoff win_roof/3/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:3:3` | material | Effektiver PALM-Baustoff win_roof/3/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:0` | material | Effektiver PALM-Baustoff win_roof/4/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:1` | material | Effektiver PALM-Baustoff win_roof/4/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:2` | material | Effektiver PALM-Baustoff win_roof/4/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:4:3` | material | Effektiver PALM-Baustoff win_roof/4/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:0` | material | Effektiver PALM-Baustoff win_roof/5/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:1` | material | Effektiver PALM-Baustoff win_roof/5/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:2` | material | Effektiver PALM-Baustoff win_roof/5/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:5:3` | material | Effektiver PALM-Baustoff win_roof/5/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:0` | material | Effektiver PALM-Baustoff win_roof/6/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:1` | material | Effektiver PALM-Baustoff win_roof/6/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:2` | material | Effektiver PALM-Baustoff win_roof/6/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:6:3` | material | Effektiver PALM-Baustoff win_roof/6/3 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:0` | material | Effektiver PALM-Baustoff win_roof/7/0 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:1` | material | Effektiver PALM-Baustoff win_roof/7/1 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:2` | material | Effektiver PALM-Baustoff win_roof/7/2 | 2 | 0 |
| `palm:gebaeudestoff:win_roof:7:3` | material | Effektiver PALM-Baustoff win_roof/7/3 | 2 | 0 |
| `palm:gebaeudetyp:1` | modellparameter | PALM Gebaeudetyp 1 | 0 | 0 |
| `palm:gebaeudetyp:2` | modellparameter | PALM Gebaeudetyp 2 | 0 | 0 |
| `palm:gebaeudetyp:3` | modellparameter | PALM Gebaeudetyp 3 | 0 | 0 |
| `palm:gebaeudetyp:4` | modellparameter | PALM Gebaeudetyp 4 | 0 | 0 |
| `palm:gebaeudetyp:5` | modellparameter | PALM Gebaeudetyp 5 | 0 | 0 |
| `palm:gebaeudetyp:6` | modellparameter | PALM Gebaeudetyp 6 | 0 | 0 |
| `palm:gebaeudetyp:7` | modellparameter | PALM Gebaeudetyp 7 | 0 | 0 |
| `palm:gruendach:extensiv` | begruenung | PALM Gruendach extensiv | 1 | 4 |
| `palm:gruendach:intensiv` | begruenung | PALM Gruendach intensiv | 1 | 4 |
| `palm:gruensubstrat:1` | boden | PALM USM Gruensubstrat 1 | 8 | 0 |
| `palm:gruensubstrat:2` | boden | PALM USM Gruensubstrat 2 | 8 | 0 |
| `palm:gruensubstrat:3` | boden | PALM USM Gruensubstrat 3 | 8 | 0 |
| `palm:gruensubstrat:4` | boden | PALM USM Gruensubstrat 4 | 8 | 0 |
| `palm:gruensubstrat:5` | boden | PALM USM Gruensubstrat 5 | 8 | 0 |
| `palm:gruensubstrat:6` | boden | PALM USM Gruensubstrat 6 | 8 | 0 |
| `palm:gruensubstrat:7` | boden | PALM USM Gruensubstrat 7 | 8 | 0 |
| `palm:konstanten:land_surface_model_mod` | modellparameter | PALM land_surface_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:plant_canopy_model_mod` | modellparameter | PALM plant_canopy_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:radiation_model_mod` | modellparameter | PALM radiation_model_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:konstanten:urban_surface_mod` | modellparameter | PALM urban_surface_mod: deklarierte numerische Vorgaben | 0 | 0 |
| `palm:pavement_pars:1` | oberflaeche | asphalt/concrete mix | 5 | 0 |
| `palm:pavement_pars:10` | oberflaeche | fine gravel | 5 | 0 |
| `palm:pavement_pars:11` | oberflaeche | pebblestone | 5 | 0 |
| `palm:pavement_pars:12` | oberflaeche | woodchips | 5 | 0 |
| `palm:pavement_pars:13` | oberflaeche | tartan (sports) | 5 | 0 |
| `palm:pavement_pars:14` | oberflaeche | artifical turf (sports) | 5 | 0 |
| `palm:pavement_pars:15` | oberflaeche | clay (sports) | 5 | 0 |
| `palm:pavement_pars:2` | oberflaeche | asphalt (asphalt concrete) | 5 | 0 |
| `palm:pavement_pars:3` | oberflaeche | concrete (Portland concrete) | 5 | 0 |
| `palm:pavement_pars:4` | oberflaeche | sett | 5 | 0 |
| `palm:pavement_pars:5` | oberflaeche | paving stones | 5 | 0 |
| `palm:pavement_pars:6` | oberflaeche | cobblestone | 5 | 0 |
| `palm:pavement_pars:7` | oberflaeche | metal | 5 | 0 |
| `palm:pavement_pars:8` | oberflaeche | wood | 5 | 0 |
| `palm:pavement_pars:9` | oberflaeche | gravel | 5 | 0 |
| `palm:soil_pars:1` | boden | coarse | 8 | 0 |
| `palm:soil_pars:2` | boden | medium | 8 | 0 |
| `palm:soil_pars:3` | boden | medium-fine | 8 | 0 |
| `palm:soil_pars:4` | boden | fine | 8 | 0 |
| `palm:soil_pars:5` | boden | very fine | 8 | 0 |
| `palm:soil_pars:6` | boden | organic | 8 | 0 |
| `palm:stoff:bodenmatrix` | material | Bodenmatrix, thermische PALM-Konstanten | 2 | 0 |
| `palm:stoff:wasser` | material | Wasser, thermische PALM-Konstanten | 2 | 0 |
| `palm:vegetation_pars:1` | oberflaeche | bare soil | 15 | 0 |
| `palm:vegetation_pars:10` | oberflaeche | tundra | 15 | 0 |
| `palm:vegetation_pars:11` | oberflaeche | irrigated crops | 15 | 0 |
| `palm:vegetation_pars:12` | oberflaeche | semidesert | 15 | 0 |
| `palm:vegetation_pars:13` | oberflaeche | ice caps and glaciers | 15 | 0 |
| `palm:vegetation_pars:14` | oberflaeche | bogs and marshes | 15 | 0 |
| `palm:vegetation_pars:15` | oberflaeche | evergreen shrubs | 15 | 0 |
| `palm:vegetation_pars:16` | oberflaeche | deciduous shrubs | 15 | 0 |
| `palm:vegetation_pars:17` | oberflaeche | mixed forest/woodland | 15 | 0 |
| `palm:vegetation_pars:18` | oberflaeche | interrupted forest | 15 | 0 |
| `palm:vegetation_pars:2` | oberflaeche | crops, mixed farming | 15 | 0 |
| `palm:vegetation_pars:3` | oberflaeche | short grass | 15 | 0 |
| `palm:vegetation_pars:4` | oberflaeche | evergreen needleleaf trees | 15 | 0 |
| `palm:vegetation_pars:5` | oberflaeche | deciduous needleleaf trees | 15 | 0 |
| `palm:vegetation_pars:6` | oberflaeche | evergreen broadleaf trees | 15 | 0 |
| `palm:vegetation_pars:7` | oberflaeche | deciduous broadleaf trees | 15 | 0 |
| `palm:vegetation_pars:8` | oberflaeche | tall grass | 15 | 0 |
| `palm:vegetation_pars:9` | oberflaeche | desert | 15 | 0 |
| `palm:water_pars:1` | wasser | lake | 8 | 0 |
| `palm:water_pars:2` | wasser | river | 8 | 0 |
| `palm:water_pars:3` | wasser | ocean | 8 | 0 |
| `palm:water_pars:4` | wasser | pond | 8 | 0 |
| `palm:water_pars:5` | wasser | fountain | 8 | 0 |
| `pflanze:palm:Abies` | pflanze_3d | Abies | 11 | 0 |
| `pflanze:palm:Acer` | pflanze_3d | Acer | 11 | 0 |
| `pflanze:palm:Aesculus` | pflanze_3d | Aesculus | 11 | 0 |
| `pflanze:palm:Ailanthus` | pflanze_3d | Ailanthus | 11 | 0 |
| `pflanze:palm:Alnus` | pflanze_3d | Alnus | 11 | 0 |
| `pflanze:palm:Amelanchier` | pflanze_3d | Amelanchier | 11 | 0 |
| `pflanze:palm:Betula` | pflanze_3d | Betula | 11 | 0 |
| `pflanze:palm:Buxus` | pflanze_3d | Buxus | 11 | 0 |
| `pflanze:palm:Calocedrus` | pflanze_3d | Calocedrus | 11 | 0 |
| `pflanze:palm:Caragana` | pflanze_3d | Caragana | 11 | 0 |
| `pflanze:palm:Carpinus` | pflanze_3d | Carpinus | 11 | 0 |
| `pflanze:palm:Carya` | pflanze_3d | Carya | 11 | 0 |
| `pflanze:palm:Castanea` | pflanze_3d | Castanea | 11 | 0 |
| `pflanze:palm:Catalpa` | pflanze_3d | Catalpa | 11 | 0 |
| `pflanze:palm:Cedrus` | pflanze_3d | Cedrus | 11 | 0 |
| `pflanze:palm:Celtis` | pflanze_3d | Celtis | 11 | 0 |
| `pflanze:palm:Cercidiphyllum` | pflanze_3d | Cercidiphyllum | 11 | 0 |
| `pflanze:palm:Cercis` | pflanze_3d | Cercis | 11 | 0 |
| `pflanze:palm:Chamaecyparis` | pflanze_3d | Chamaecyparis | 11 | 0 |
| `pflanze:palm:Cladrastis` | pflanze_3d | Cladrastis | 11 | 0 |
| `pflanze:palm:Cornus` | pflanze_3d | Cornus | 11 | 0 |
| `pflanze:palm:Corylus` | pflanze_3d | Corylus | 11 | 0 |
| `pflanze:palm:Cotinus` | pflanze_3d | Cotinus | 11 | 0 |
| `pflanze:palm:Crataegus` | pflanze_3d | Crataegus | 11 | 0 |
| `pflanze:palm:Cryptomeria` | pflanze_3d | Cryptomeria | 11 | 0 |
| `pflanze:palm:Cupressocyparis` | pflanze_3d | Cupressocyparis | 11 | 0 |
| `pflanze:palm:Cupressus` | pflanze_3d | Cupressus | 11 | 0 |
| `pflanze:palm:Cydonia` | pflanze_3d | Cydonia | 11 | 0 |
| `pflanze:palm:Davidia` | pflanze_3d | Davidia | 11 | 0 |
| `pflanze:palm:Default` | pflanze_3d | Default | 11 | 0 |
| `pflanze:palm:Elaeagnus` | pflanze_3d | Elaeagnus | 11 | 0 |
| `pflanze:palm:Euodia` | pflanze_3d | Euodia | 11 | 0 |
| `pflanze:palm:Euonymus` | pflanze_3d | Euonymus | 11 | 0 |
| `pflanze:palm:Fagus` | pflanze_3d | Fagus | 11 | 0 |
| `pflanze:palm:Fraxinus` | pflanze_3d | Fraxinus | 11 | 0 |
| `pflanze:palm:Ginkgo` | pflanze_3d | Ginkgo | 11 | 0 |
| `pflanze:palm:Gleditsia` | pflanze_3d | Gleditsia | 11 | 0 |
| `pflanze:palm:Gymnocladus` | pflanze_3d | Gymnocladus | 11 | 0 |
| `pflanze:palm:Hippophae` | pflanze_3d | Hippophae | 11 | 0 |
| `pflanze:palm:Ilex` | pflanze_3d | Ilex | 11 | 0 |
| `pflanze:palm:Juglans` | pflanze_3d | Juglans | 11 | 0 |
| `pflanze:palm:Juniperus` | pflanze_3d | Juniperus | 11 | 0 |
| `pflanze:palm:Koelreuteria` | pflanze_3d | Koelreuteria | 11 | 0 |
| `pflanze:palm:Laburnum` | pflanze_3d | Laburnum | 11 | 0 |
| `pflanze:palm:Larix` | pflanze_3d | Larix | 11 | 0 |
| `pflanze:palm:Ligustrum` | pflanze_3d | Ligustrum | 11 | 0 |
| `pflanze:palm:Liquidambar` | pflanze_3d | Liquidambar | 11 | 0 |
| `pflanze:palm:Liriodendron` | pflanze_3d | Liriodendron | 11 | 0 |
| `pflanze:palm:Lonicera` | pflanze_3d | Lonicera | 11 | 0 |
| `pflanze:palm:Magnolia` | pflanze_3d | Magnolia | 11 | 0 |
| `pflanze:palm:Malus` | pflanze_3d | Malus | 11 | 0 |
| `pflanze:palm:Metasequoia` | pflanze_3d | Metasequoia | 11 | 0 |
| `pflanze:palm:Morus` | pflanze_3d | Morus | 11 | 0 |
| `pflanze:palm:Ostrya` | pflanze_3d | Ostrya | 11 | 0 |
| `pflanze:palm:Parrotia` | pflanze_3d | Parrotia | 11 | 0 |
| `pflanze:palm:Paulownia` | pflanze_3d | Paulownia | 11 | 0 |
| `pflanze:palm:Phellodendron` | pflanze_3d | Phellodendron | 11 | 0 |
| `pflanze:palm:Picea` | pflanze_3d | Picea | 11 | 0 |
| `pflanze:palm:Pinus` | pflanze_3d | Pinus | 11 | 0 |
| `pflanze:palm:Platanus` | pflanze_3d | Platanus | 11 | 0 |
| `pflanze:palm:Populus` | pflanze_3d | Populus | 11 | 0 |
| `pflanze:palm:Prunus` | pflanze_3d | Prunus | 11 | 0 |
| `pflanze:palm:Pseudotsuga` | pflanze_3d | Pseudotsuga | 11 | 0 |
| `pflanze:palm:Ptelea` | pflanze_3d | Ptelea | 11 | 0 |
| `pflanze:palm:Pterocaria` | pflanze_3d | Pterocaria | 11 | 0 |
| `pflanze:palm:Pterocarya` | pflanze_3d | Pterocarya | 11 | 0 |
| `pflanze:palm:Pyrus` | pflanze_3d | Pyrus | 11 | 0 |
| `pflanze:palm:Quercus` | pflanze_3d | Quercus | 11 | 0 |
| `pflanze:palm:Rhamnus` | pflanze_3d | Rhamnus | 11 | 0 |
| `pflanze:palm:Rhus` | pflanze_3d | Rhus | 11 | 0 |
| `pflanze:palm:Robinia` | pflanze_3d | Robinia | 11 | 0 |
| `pflanze:palm:Salix` | pflanze_3d | Salix | 11 | 0 |
| `pflanze:palm:Sambucus` | pflanze_3d | Sambucus | 11 | 0 |
| `pflanze:palm:Sasa` | pflanze_3d | Sasa | 11 | 0 |
| `pflanze:palm:Sequoiadendron` | pflanze_3d | Sequoiadendron | 11 | 0 |
| `pflanze:palm:Sophora` | pflanze_3d | Sophora | 11 | 0 |
| `pflanze:palm:Sorbus` | pflanze_3d | Sorbus | 11 | 0 |
| `pflanze:palm:Syringa` | pflanze_3d | Syringa | 11 | 0 |
| `pflanze:palm:Tamarix` | pflanze_3d | Tamarix | 11 | 0 |
| `pflanze:palm:Taxodium` | pflanze_3d | Taxodium | 11 | 0 |
| `pflanze:palm:Taxus` | pflanze_3d | Taxus | 11 | 0 |
| `pflanze:palm:Thuja` | pflanze_3d | Thuja | 11 | 0 |
| `pflanze:palm:Tilia` | pflanze_3d | Tilia | 11 | 0 |
| `pflanze:palm:Tsuga` | pflanze_3d | Tsuga | 11 | 0 |
| `pflanze:palm:Ulmus` | pflanze_3d | Ulmus | 11 | 0 |
| `pflanze:palm:Zelkova` | pflanze_3d | Zelkova | 11 | 0 |
| `pflanze:palm:Zenobia` | pflanze_3d | Zenobia | 11 | 0 |
| `pflanze_1d:legacy_tree_10_m_medium_dense_leafless_base` | pflanze_1d | LEGACY: Tree 10 m medium dense, leafless base | 1 | 0 |
| `pflanze_1d:legacy_tree_20_m_medium_dense_distinct_crown_layer` | pflanze_1d | LEGACY: Tree 20 m medium dense.,distinct crown layer | 1 | 0 |
| `pflanze_1d:legacy_tree_20_m_very_dense_distinct_crown_layer` | pflanze_1d | LEGACY: Tree 20 m very dense, distinct crown layer | 1 | 0 |
| `solweig:port:Bare_soil` | oberflaeche | Bare_soil | 10 | 0 |
| `solweig:port:Brick_wall` | material | Brick_wall | 11 | 0 |
| `solweig:port:Cobble_stone_2014a` | oberflaeche | Cobble_stone_2014a | 10 | 0 |
| `solweig:port:Concrete_wall` | material | Concrete_wall | 11 | 0 |
| `solweig:port:Dark_asphalt` | oberflaeche | Dark_asphalt | 10 | 0 |
| `solweig:port:Grass_unmanaged` | oberflaeche | Grass_unmanaged | 10 | 0 |
| `solweig:port:Roofs(buildings)` | oberflaeche | Roofs(buildings) | 10 | 0 |
| `solweig:port:Walls` | oberflaeche | Walls | 10 | 0 |
| `solweig:port:Water` | wasser | Water | 10 | 0 |
| `solweig:port:Wood_wall` | material | Wood_wall | 11 | 0 |
| `solweig:port:aufbau:Brick_wall` | aufbau | solweig homogener Wandaufbau Brick_wall | 0 | 1 |
| `solweig:port:aufbau:Concrete_wall` | aufbau | solweig homogener Wandaufbau Concrete_wall | 0 | 1 |
| `solweig:port:aufbau:Wood_wall` | aufbau | solweig homogener Wandaufbau Wood_wall | 0 | 1 |
| `solweig:port:globale_vorgaben` | modellparameter | solweig: globale Vorgaben | 0 | 0 |
| `solweig:processing:Bare_soil` | oberflaeche | Bare_soil | 10 | 0 |
| `solweig:processing:Brick_wall` | material | Brick_wall | 11 | 0 |
| `solweig:processing:Cobble_stone_2014a` | oberflaeche | Cobble_stone_2014a | 10 | 0 |
| `solweig:processing:Concrete_wall` | material | Concrete_wall | 11 | 0 |
| `solweig:processing:Dark_asphalt` | oberflaeche | Dark_asphalt | 10 | 0 |
| `solweig:processing:Grass_unmanaged` | oberflaeche | Grass_unmanaged | 10 | 0 |
| `solweig:processing:Roofs(buildings)` | oberflaeche | Roofs(buildings) | 10 | 0 |
| `solweig:processing:Walls` | oberflaeche | Walls | 10 | 0 |
| `solweig:processing:Water` | wasser | Water | 10 | 0 |
| `solweig:processing:Wood_wall` | material | Wood_wall | 11 | 0 |
| `solweig:processing:aufbau:Brick_wall` | aufbau | UMEP-processing homogener Wandaufbau Brick_wall | 0 | 1 |
| `solweig:processing:aufbau:Concrete_wall` | aufbau | UMEP-processing homogener Wandaufbau Concrete_wall | 0 | 1 |
| `solweig:processing:aufbau:Wood_wall` | aufbau | UMEP-processing homogener Wandaufbau Wood_wall | 0 | 1 |
| `solweig:processing:globale_vorgaben` | modellparameter | UMEP-processing: globale Vorgaben | 0 | 0 |
| `solweig:umep:0` | oberflaeche | Cobble_stone_2014a | 5 | 0 |
| `solweig:umep:1` | oberflaeche | Dark_asphalt | 5 | 0 |
| `solweig:umep:2` | oberflaeche | Roofs(buildings) | 5 | 0 |
| `solweig:umep:5` | oberflaeche | Grass_unmanaged | 5 | 0 |
| `solweig:umep:6` | oberflaeche | bare_soil | 5 | 0 |
| `solweig:umep:7` | oberflaeche | Water | 5 | 0 |
| `solweig:umep:99` | oberflaeche | Walls | 5 | 0 |

## Quellen

Jede Quelle besitzt SHA-256, Version, Pfad und Lizenzstatus in der JSON-Datei. XLSX-Verweise nennen Blatt und Zeile; Code und Text Zeilen; JSON zusaetzlich den Objektpfad.

| Quelle | Version | SHA-256 |
| --- | --- | --- |
| `palm:packages/palm/model/src/land_surface_model_mod.f90` | 25.10.1 | `d9970299f12dcd904d19bd4f897c0bda590160116aafa106e68d4db8ace3d435` |
| `palm:packages/palm/model/src/radiation_model_mod.f90` | 25.10.1 | `98fcab9bf5fc8d7360f3ef5e665d4a68d47a547869ef0d7f8d90def4263e9e2d` |
| `palm:packages/palm/model/src/urban_surface_mod.f90` | 25.10.1 | `f93fa456b2fa4036f29dfe855b36cf0966d142da51dd4b99b7a4b3fe249ffb6e` |
| `palm:packages/palm/model/src/plant_canopy_model_mod.f90` | 25.10.1 | `58111ccc3c26aa6a7e739294285aaecf391ce649dfd2524f22fe376acdb00d54` |
| `palm:packages/static_driver/palm_csd/palm_csd/data/tree_defaults.csv` | 25.10.1 | `3a980089ae3d8a74f89b8ca723e9a34eb5b08d68115d3d81969c126e3f754635` |
| `palm:packages/static_driver/palm_csd/palm_csd/data/value_defaults.csv` | 25.10.1 | `5ff1e5556fb70a32b7858a278530093678131821469f67c606d758ce23b7b968` |
| `repository:core/klimacheck_core/materialkatalog_v0_1.json` | Repository-/Dateistand | `d980a0b6b6ebcf397abf9c79810dd8a058ebc5a0f68629645bcf9493139f048b` |
| `repository:core/klimacheck_core/palm_treiber.py` | Repository-/Dateistand | `54ce3d7455c032b713b70fb0075116f16d5f8bc5ca677c7ae23eca7d00ad81cc` |
| `repository:core/klimacheck_core/palm_baum.py` | Repository-/Dateistand | `a74cb974e9ef10d2130828b9dae50f2cc840bf112e61efe19a8d637cc5390453` |
| `repository:validation/palm/les_tag/fall_bauen.py` | Repository-/Dateistand | `69363db618ad44fccfc860246ab37f52e45fab742c764b8b7207ffb337a15989` |
| `repository:site/gemeinsam/scripts/modellkarte_aktualisieren.py` | Repository-/Dateistand | `f19761fbdfeb470193985c81bfae8ee3b1a6b2cf25fa24b53ead6306a0c43591` |
| `repository:validation/palm/legacy_standort.py` | Repository-/Dateistand | `16ebce0d03c16eed4f3242f4fc08d4fd1df2518d89623dd3d1d7a7baaf412ca7` |
| `repository:legacy/klimacheck-v0.8/app/core.py` | Repository-/Dateistand | `fa8ec01113de2f051009c7f4bc6269487e365f3cb14da338f8b1f319c26d515a` |
| `repository:legacy/klimacheck-v0.8/MATERIALPARAMETER.csv` | Repository-/Dateistand | `2fda1c8cfe4b500c4156605297ac3b75d03dc78f26fc2745d3fa5e9b843f2f69` |
| `repository:legacy/klimacheck-v0.8/app/reduced_materials.py` | Repository-/Dateistand | `34d545d5cefa2af3e30e049a39f5f0e1c57f3de59eab6ade6cd067658a868e87` |
| `solweig_UMEP:SOLWEIG/landcoverclasses_2016a.txt` | 0a4b7f97391ac1b9188ee49aa76f078bb3d389de | `98ca44fe1f4dc9bea17898a880db496ddbc62ed340f5ea9b83768f0ed6187117` |
| `solweig_UMEP-processing:processor/parametersforsolweig.json` | a7798db1698c29fa5ba667e082e7ad564c20e8e8 | `d6c623b56d19b5f83b051c7c70a4a0dc7fd826f8bd806b0553e1536e8618cb98` |
| `solweig_solweig:pysrc/solweig/data/default_materials.json` | c76dacf48dcdac9decda1353348a68df4789482b | `d6b8ecf2ac576b10acac79f4070e2c55a5726655e65268039973cf903e02b23e` |
| `repository:docs/literatur/literatur.bib` | Repository-/Dateistand | `f8537698b134f12f4b8f7c67a3135df0eb334c6f16e35ddaf06716c3195686a3` |
| `repository:core/klimacheck_core/hecken.py` | Repository-/Dateistand | `56db53cc2fbd5877b4c21033ba511a8591a978656839047aa8f70f8f6838d280` |
| `repository:validation/palm/schulhof_synthetisch.py` | Repository-/Dateistand | `4321c51fbf343bef9a30529d8d9b31ac98e8905158129e00d275c6afb143dc4f` |

Wissenschaftliche und Software-Referenzen: [PALM-Quellstand](literatur/literatur.md#palm_source25101), [UMEP-processing](literatur/literatur.md#umep_processing_source), [UMEP-Referenzklassen](literatur/literatur.md#umep_materialquelle2026), [experimenteller SOLWEIG-Port](literatur/literatur.md#solweig_port_materialquelle2026). Die Dateiquellen und Uebertragungen stehen eigenschaftsbezogen in der JSON-Datei.

Diese Prüfsummen bezeichnen die gespeicherten Quellstände der Extraktion
und ihrer Pflege. Bei Repository-Dateien sind sie keine Behauptung, dass
deren heutiger Arbeitsstand noch bytegleich ist. Die PALM-Tabellen beziehen
sich auf den genannten Originalstand, nicht auf fallbezogene USER_CODE-Kopien.

## Aufbereitung und freigegebene Fixliste

Aufbereitung: 2026-12-15T01:08:48.366809+00:00; Modus `gespeicherter_Bestand`; Extraktor-SHA-256 `f8acaf94a8d0dc98784cad8c18d2c614aec41a7fd8243ed9dd0a5f05d917a727`.

Bei einer Bestandsaufbereitung bleiben Datum, Commit und Quellenhashes der ursprünglichen Extraktion erhalten. Keine erneute Sichtung externer Quellen, keine neue Literaturrecherche, keine Modellvalidierung. Der Eingangsbestand ist über seine SHA-256 in `aufbereitung` belegt.

Wiederholen ging mit dem Archivwerkzeug `materialdatenbank_extrahieren.py` (`--bestand core/klimacheck_core/materialdatenbank.json`), das am 29.12.2026 aus dem Repository entfernt ist.

Die folgende Liste hält den damaligen Aufbereitungsauftrag fest. Sie
bedeutet nicht, dass alle damals erfassten Datentypen heute noch zum
offenen Bestand gehören.

- [x] Skalierung von hydro_lf aus der angegebenen Einheit, einschließlich gespeicherter Vorwerte; Rohwerte unverändert.
- [x] Materialreferenz und Schichtdicke getrennt belegt; Tiefenlage als Summe der vorherigen Dicken erklärt.
- [x] Zusätzliche Pflanzenvariante nur bei geklärter Einheit normalisiert; Varianten nicht automatisch ausgewählt.
- [x] Literaturprüfung je Eigenschaft und Rohparameter ausdrücklich als in diesem Arbeitsschritt nicht unabhängig durchgeführt gekennzeichnet; konkrete vorhandene Quellenangaben bleiben erhalten.
- [x] Gründe für Nullwerte und nicht normalisierte Rohparameter ausgewiesen; keine Ersatzwerte eingeführt.
- [x] Gezielte Regressionstests ergänzt; deren Ausführung und Ergebnis sind in STATE.md getrennt dokumentiert.
- [x] Datenbank und dieser Bericht aus demselben aufbereiteten Bestand erzeugt.

Prüfaufruf: `.venv/bin/python -B -m unittest discover -s core/tests -p test_materialdatenbank.py -v`; vollständige Schemaprüfung mit `jsonschema.Draft202012Validator`. Tatsächlich ausgeführte Prüfungen, Datum und Ergebnis stehen in STATE.md. Das Erzeugen dieses Berichts führt keine Tests aus und belegt keine empirische Material- oder Modellvalidierung.

### Tatsächlich korrigierte Einheitenwerte

Im aktuellen Bestand ist die Liste `aufbereitung.einheitenkorrekturen`
leer. Hier sind deshalb keine Einzelumrechnungen aufgeführt. Die historische
Freigabeliste oben bleibt ein Nachweis ihres damaligen Auftrags.

<a id="offene-literaturprüfung-je-eigenschaft"></a>

### Literaturstatus bei der Bestandsaufbereitung

Das folgende Register gibt den gespeicherten Literaturstatus des damaligen
Aufbereitungsschritts wieder. „Nicht unabhängig geprüft“ beschreibt diesen
Schritt und ist kein heutiger Befund fehlender oder ungeprüfter Quellen.
Die Projektleitung hat die bereitgestellten Fachquellen gelesen und geprüft
und dies am 30.12.2026 für den laufenden Abgleich bestätigt
([Entscheidung](../DECISIONS.md#bereitgestellte-quellen-als-grundlage-des-abgleichs-30122026)).
Ihr Fehlen im öffentlichen Arbeitsbereich entwertet die Quellenprüfung nicht.
Namen, Links und Fundstellen stehen je Eigenschaft unter `belege` (auch
`originalquelle`, `literatur`, `literaturlink_ungeprueft`, `weitere_belege`).
Für Rohparameter gilt dieselbe gespeicherte Kennzeichnung unmittelbar in der JSON-Datei.

| Eintrag | Betroffene normalisierte Eigenschaften | Gespeicherte Literaturangaben des Aufbereitungsschritts |
| --- | --- | --- |
| `annahme:granitpflaster_albedo` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Probe G005 (Granite, smooth, red/black), Breitband-Albedo 0,22, Emissivitaet 0,89 |
| `annahme:granitpflaster_fahrbahn_albedo` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Mittel 0,28 aus Probe G002 (0,34, Granite with cement, weathered, white/red) und Probe G005 (0,22, Granite, smooth, red/black) |
| `annahme:kronendichte:dicht` | lad | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: kompakte Stadtbaumkrone Robinia pseudoacacia 1,28 m2/m3; Iio & Ito (2014) [iio2014]: europaeische Laubbaumbestaende 75. Perzentil LAI 6,9 -> Rotationsellipsoid (h_c = 7 m) 1,48 m2/m3; Stufenwert 1,5 m2/m3 |
| `annahme:kronendichte:licht` | lad | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: lichte Stadtbaumkronen auf Rotationsellipsoid (LAD = 1,5*LAI/h_c): Gleditsia triacanthos 0,33, Quercus robur 0,46, Fagus sylvatica 0,47 m2/m3; Stufenwert 0,5 m2/m3 |
| `annahme:kronendichte:mittel` | lad | Moser-Reischl et al. (2025) Tab. 1 & 3 [mosereischl2025]: mittlere Stadtbaumkronen auf Rotationsellipsoid (LAD = 1,5*LAI/h_c): Acer platanoides 0,65, Carpinus betulus 0,68, Tilia cordata 0,78, Prunus avium 0,82, Corylus colurna 0,91, Robinia pseudoacacia 1,28 m2/m3; Stufenwert 1,0 m2/m3 |
| `aufbau:asphalt_road` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 2 (asphalt); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002) |
| `aufbau:asphalt_road` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 2 (asphalt); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `aufbau:basalt_brick_road` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 4 (sett); radiation_model_mod albedo_pars; dort zitiert: own estimation; PALM-Klasse, Material nicht gemessen |
| `aufbau:basalt_brick_road` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 4 (sett); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016) |
| `aufbau:brick_road_yellow_stones` | albedo, emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: B014 Ziegelton gelb/grau, verwittert |
| `aufbau:concrete_pavement_gray` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `aufbau:concrete_pavement_gray` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:concrete_pavement_gray_with_gravel` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `aufbau:concrete_pavement_gray_with_gravel` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:concrete_pavement_light` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: C006 Beton weiß, verwittert (hellster gemessener Beton) |
| `aufbau:concrete_pavement_light` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: C006 Beton weiß, verwittert |
| `aufbau:dark_basalt_gravel_urban_squares` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002) |
| `aufbau:dark_basalt_gravel_urban_squares` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:default_unsealed_soil_sandy_loam` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:granit_pavement_single_stones` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Granit G001–G005, Mittel 0,398 |
| `aufbau:granit_pavement_single_stones` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Granit G001–G005, Mittel 0,912 |
| `aufbau:gravel` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen |
| `aufbau:gravel` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:kunstrasen` | albedo | PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] |
| `aufbau:kunstrasen` | emissivitaet | PALM 25.10.1 pavement_pars/albedo_pars, Kunstrasen (dort: Gustin et al. 2018) [palm_source25101] |
| `aufbau:loamy_soil` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:naeherung_durchlaessiges_parkplatzpflaster` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `aufbau:naeherung_durchlaessiges_parkplatzpflaster` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 5 (paving stones); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:naeherung_heller_loser_schotter_kies` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen |
| `aufbau:naeherung_heller_loser_schotter_kies` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:natural_stone_sealed_red` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Sandstein S001/S003/S005, Mittel 0,373 |
| `aufbau:natural_stone_sealed_red` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Sandstein S001/S003/S005, Mittel 0,917 |
| `aufbau:pavement_concrete_used_dirty` | albedo, emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 3 (concrete); radiation_model_mod albedo_pars; dort zitiert: Yaghoobian et al. (2009) |
| `aufbau:sandy_soil` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod vegetation_pars Typ 1 (bare soil) |
| `aufbau:tartarn` | albedo, emissivitaet | PALM 25.10.1 pavement_pars/albedo_pars, Tartan (dort: Heldens 2010) [palm_source25101] |
| `aufbau:water_bound_surface_urban_squares` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Masson et al. (2002); PALM-Klasse, Material nicht gemessen |
| `aufbau:water_bound_surface_urban_squares` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 9 (gravel); radiation_model_mod albedo_pars; dort zitiert: Göttsche & Hulley (2012) |
| `aufbau:wood_planks` | albedo | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 8 (wood); radiation_model_mod albedo_pars; dort zitiert: Roberts et al. (2006) |
| `aufbau:wood_planks` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 8 (wood); radiation_model_mod albedo_pars; dort zitiert: Oke (1987) |
| `boden:asphalt_with_basalt` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | PALM 25.10.1 pavement_subsurface_pars, pavement_type 2 Asphalt (dort: Masson et al. 2002) [palm_source25101] |
| `boden:basalt` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `boden:brick` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: heavy brick, Quelle [2] IEA Annex 14 (2100 kg/m³, 840 J/(kg·K)) |
| `boden:cement_concrete` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `boden:elastikschicht_gummigranulat` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: cellular rubber, Quelle [4] ISO 12524:2000 (270 kg/m³, 1400 J/(kg·K)); Naeherung |
| `boden:granite` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: granite, Quelle [4] ISO 12524:2000 (2600 kg/m³, 1000 J/(kg·K)) |
| `boden:kunstrasen_fasern_verfuellung` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | PALM 25.10.1 pavement_subsurface_pars, pavement_type 14 Kunstrasen (dort: Yaghoobian et al. 2009) [palm_source25101] |
| `boden:legacy_basalt` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: basalt, Quelle [4] ISO 12524:2000 (2850 kg/m³, 1000 J/(kg·K)) |
| `boden:legacy_cement_concrete` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 (2200 kg/m³, 1000 J/(kg·K)) |
| `boden:legacy_loam` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_loamy_sand` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_sand` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_sandy_loam` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:legacy_wood_planks` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |
| `boden:loam` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:loamy_sand` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:mineral_concrete` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Naeherung ungebundenes Mineralgemisch: stone chippings 1800 kg/m³, 1000 J/(kg·K) [iesve_tabelle6] |
| `boden:naeherung_durchlaessiger_kies_schotter` | wassergehalt_gesaettigt, hydraulische_leitfaehigkeit | PALM 25.10.1 [palm_source25101] land_surface_model_mod soil_pars Klasse 1 coarse; PALM-Klasse, Material nicht gemessen |
| `boden:naeherung_ungebundene_mineralische_tragschicht` | wassergehalt_gesaettigt, hydraulische_leitfaehigkeit | PALM 25.10.1 [palm_source25101] land_surface_model_mod soil_pars Klasse 1 coarse; PALM-Klasse, Material nicht gemessen |
| `boden:sand` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 1 coarse; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:sandy_loam` | wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, hydraulische_leitfaehigkeit, restwasser, vg_alpha, vg_n, vg_l | PALM 25.10.1 land_surface_model_mod soil_pars [palm_source25101], Klasse 2 medium; Zuordnung FAO-Texturklasse [hwsd2012] |
| `boden:styrofoam` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: EPS 5, Quelle [2] IEA Annex 14 (30 kg/m³, 1470 J/(kg·K)) |
| `boden:tartan_pu_epdm` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | PALM 25.10.1 pavement_subsurface_pars, pavement_type 13 Tartan (dort: Heldens 2010) [palm_source25101] |
| `boden:wood_planks` | volumetrische_waermekapazitaet, waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: pine wood 1, Quelle [2] IEA Annex 14 (450 kg/m³, 1880 J/(kg·K)) |
| `klimacheck:oberflaeche:asphalt` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:beet` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:beton` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:boden_offen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:gehoelz` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:granit_fahrbahn` | z0m, z0h, albedo_typ, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:granit_fahrbahn` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Mittel 0,28 aus Probe G002 (0,34, Granite with cement, weathered, white/red) und Probe G005 (0,22, Granite, smooth, red/black) |
| `klimacheck:oberflaeche:granit_parktasche` | z0m, z0h, albedo_typ, emissivitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:granit_parktasche` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Probe G005 (Granite, smooth, red/black), Breitband-Albedo 0,22, Emissivitaet 0,89 |
| `klimacheck:oberflaeche:kies` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:kultisol_offen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:kunstrasen` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:pflaster` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:pflaster_standard` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:rasen` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:sand` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, emissivitaet, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:sand` | albedo_typ | Wahl von PALM albedo_pars Typ 11 'desert, sandy' (bb 0,43, lw 0,51, sw 0,35, uv 0,15) statt Typ 17 ist Projektannahme (trockener heller Sand, Festlegung 14.11.2026); Werte laut PALM-Quelltextkommentar 'after Briegleb (1992)' [briegleb1992] |
| `klimacheck:oberflaeche:sand` | albedo | PALM radiation_model_mod.f90 albedo_pars Typ 11 'desert, sandy' (Spalten bb 0,43, lw 0,51, sw 0,35, uv 0,15), laut Quelltextkommentar 'after Briegleb (1992)' [briegleb1992]; Herkunft der PALM-Vorgabe, kein eigener Projektwert |
| `klimacheck:oberflaeche:tartan` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:tennenbelag` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `klimacheck:oberflaeche:wasser` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Asphalt` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Offenpflaster` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Pflaster` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Rasen` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Sand` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:Sportbelag` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:green-roof` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:hedge` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:none` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:normal-roof` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:oberflaeche:tree` | albedo, emissivitaet, mass, evap, wmax, wetness, initialer_wasseranteil | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `legacy:reduziert:Lehm` | albedo, emissivitaet, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, volumetrische_waermekapazitaet | Lehmbau-Regeln (optics estimated) |
| `legacy:reduzierter_aufbau:lehm:0` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | Lehmbau-Regeln: ρ=1600 kg/m³, λ=0.73 W/(m K), c=1000 J/(kg K); α=0.30, ε=0.93 als vorläufige Oberflächenannahmen |
| `legacy:reduzierter_aufbau:lehm:1` | albedo, emissivitaet, absorption, transmission, dichte, spezifische_waermekapazitaet, waermeleitfaehigkeit, speichertiefe, waermewiderstand, volumetrische_waermekapazitaet | Lehmbau-Regeln: ρ=1600 kg/m³, λ=0.73 W/(m K), c=1000 J/(kg K); α=0.30, ε=0.93 als vorläufige Oberflächenannahmen |
| `material:asphalt_bitumen_dark` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: A007 Dachpappe (tarmac roofing paper), grau, neu |
| `material:asphalt_bitumen_dark` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: A007 Dachpappe, grau, neu |
| `material:asphalt_bitumen_dark` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:concrete_lightweight` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: cellular concrete 2, Quelle [10] CSTB RT 2012 |
| `material:default_concrete` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: medium concrete 3, Quelle [4] ISO 12524:2000 |
| `material:default_concrete_eternit` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen |
| `material:default_concrete_eternit` | emissivitaet | PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) |
| `material:default_concrete_eternit` | spezifische_waermekapazitaet | berechnet: Kapazität 1680 kJ/(m³·K) (fibre-cement sheet, compressed) [nathers_accurate] / 1800 kg/m³ |
| `material:default_concrete_eternit` | waermeleitfaehigkeit, dichte | Fibre cement slates [seai_deap] |
| `material:default_concrete_eternit` | volumetrische_waermekapazitaet | Fibre cement slates [seai_deap]; berechnet: Kapazität 1680 kJ/(m³·K) (fibre-cement sheet, compressed) [nathers_accurate] / 1800 kg/m³ |
| `material:default_insulation` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: rock wool 1, Quelle [2] IEA Annex 14 |
| `material:default_plaster` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 35 (building wall - bright facade; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen |
| `material:default_plaster` | emissivitaet | PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 14 (wall emissivity, alle building_type) |
| `material:default_plaster` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: plaster 1, Quelle [10] CSTB RT 2012 |
| `material:glas` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: Glass 2, Quelle [4] ISO 12524:2000 |
| `material:legacy_default_brick_burned` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Ziegelton rot B004/B011/B013, Mittel 0,327 |
| `material:legacy_default_brick_burned` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Ziegelton rot B004/B011/B013, Mittel 0,937 |
| `material:legacy_default_brick_burned` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: Ziegel, Quelle [2] IEA Annex 14 |
| `material:legacy_default_brick_burned` | waermeleitfaehigkeit, dichte | Johra (2021) Datensatz [johra2021]: brick (25 °C), Messung Aalborg [1] |
| `material:legacy_default_brick_burned` | volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: brick (25 °C), Messung Aalborg [1]; Johra (2021) Datensatz [johra2021]: Ziegel, Quelle [2] IEA Annex 14 |
| `material:naeherung_dunkel_beschichtetes_stahlblech` | albedo, emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Z005 Metall lackiert schiefergrau, neu |
| `material:naeherung_dunkel_beschichtetes_stahlblech` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `material:naeherung_dunkel_beschichtetes_stahlblech` | waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:naeherung_graue_flachdachbahn` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_graue_flachdachbahn` | emissivitaet | PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) |
| `material:naeherung_graue_flachdachbahn` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:naeherung_helle_flachdachbahn` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 41 (building roof - bright; Quelle im Code nicht genannt); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_helle_flachdachbahn` | emissivitaet | PALM 25.10.1 [palm_source25101] urban_surface_mod building_pars Parameter 100 (roof emissivity, building_type 5) |
| `material:naeherung_helle_flachdachbahn` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | ubakus: Dichtbahn, Bitumen (Daten gemaess DIN EN ISO 10456:2010-05) [ubakus_bitumen] |
| `material:naeherung_helles_stahlblech` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_helles_stahlblech` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_helles_stahlblech` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `material:naeherung_helles_stahlblech` | waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:naeherung_rohes_stahlblech` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_rohes_stahlblech` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen |
| `material:naeherung_rohes_stahlblech` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `material:naeherung_rohes_stahlblech` | waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:plexiglass` | waermeleitfaehigkeit, spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: PMMA, Quelle [4] ISO 12524:2000 |
| `material:pvc` | albedo, emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: V002 PVC-Dachbahn hellgrau, neu |
| `material:pvc` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte | Johra (2021) Datensatz [johra2021]: PVC, Quelle IEA Annex 14 |
| `material:roofing_tile` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Keramik rot R001/R004/R010/R012/R013, Mittel 0,198 |
| `material:roofing_tile` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Keramik rot R001/R004/R010/R012/R013, Mittel 0,940 |
| `material:roofing_tile` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `material:roofing_tile` | waermeleitfaehigkeit, dichte | Clay tiles [seai_deap] |
| `material:roofing_tile` | volumetrische_waermekapazitaet | Clay tiles [seai_deap]; Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `material:roofing_tile_dark` | albedo, emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: R007 Keramik schwarz, neu |
| `material:roofing_tile_dark` | spezifische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `material:roofing_tile_dark` | waermeleitfaehigkeit, dichte | Clay tiles [seai_deap] |
| `material:roofing_tile_dark` | volumetrische_waermekapazitaet | Clay tiles [seai_deap]; Johra (2021) Datensatz [johra2021]: gebrannter Ton (heavy brick), Quelle [2] IEA Annex 14 |
| `material:roofing_tile_slate` | albedo | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Schiefer L001u/L001d, Mittel 0,115 |
| `material:roofing_tile_slate` | emissivitaet | Kotthaus et al. (2014) Tab. C.1 [kotthaus2014]: Schiefer L001u/L001d, Mittel 0,915 |
| `material:roofing_tile_slate` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: slate, Quelle [4] ISO 12524:2000 |
| `material:steel` | albedo | PALM 25.10.1 [palm_source25101] radiation_model_mod albedo_pars Typ 24 (metal); dort zitiert: Oke (1987); PALM-Klasse, Material nicht gemessen |
| `material:steel` | emissivitaet | PALM 25.10.1 [palm_source25101] land_surface_model_mod pavement_pars Typ 7 (metal); radiation_model_mod albedo_pars; dort zitiert: Mandanici et al. (2016); PALM-Klasse, Material nicht gemessen |
| `material:steel` | spezifische_waermekapazitaet, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 (45 W/(m·K) bestaetigt) |
| `material:steel` | waermeleitfaehigkeit | Johra (2021) Datensatz [johra2021]: steel 1, Quelle [2] IEA Annex 14 |
| `material:vollziegel` | spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet | Johra (2021) Datensatz [johra2021]: heavy brick, Quelle [2] IEA Annex 14 |
| `palm:albedo_pars:1` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:10` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:11` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:12` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:13` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:14` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:15` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:16` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:17` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:18` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:19` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:2` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:20` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:21` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:22` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:23` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:24` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:25` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:26` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:27` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:28` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:29` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:3` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:30` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:31` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:32` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:33` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:34` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:35` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:36` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:37` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:38` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:39` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:4` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:40` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:41` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:42` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:5` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:6` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:7` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:8` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:albedo_pars:9` | albedo, albedo_langwellig, albedo_kurzwellig, albedo_uv | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:10:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:11:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:12:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:13:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:14:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:15:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:1:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:2:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:3:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:4:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:5:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:5` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:6:6` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:7:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:8:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:belagstoff:9:4` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_agfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_gfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:wall_roof:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_agfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_gfl:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:1` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:2` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:3` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:4` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:5` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:6` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudeaufbau:win_roof:7` | emissivitaet, albedo_typ, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_agfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_gfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:wall_roof:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_agfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_gfl:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:1:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:2:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:3:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:4:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:5:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:6:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:0` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:1` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:2` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gebaeudestoff:win_roof:7:3` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruendach:extensiv` | lai | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruendach:intensiv` | lai | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:1` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:2` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:3` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:4` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:5` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:6` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:gruensubstrat:7` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:1` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:10` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:11` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:12` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:13` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:14` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:15` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:2` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:3` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:4` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:5` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:6` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:7` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:8` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:pavement_pars:9` | z0m, z0h, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:1` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:2` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:3` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:4` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:5` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:soil_pars:6` | vg_alpha, vg_l, vg_n, hydraulische_leitfaehigkeit, wassergehalt_gesaettigt, feldkapazitaet, welkepunkt, restwasser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:stoff:bodenmatrix` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:stoff:wasser` | waermeleitfaehigkeit, volumetrische_waermekapazitaet | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:1` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:10` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:11` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:12` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:13` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:14` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:15` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:16` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:17` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:18` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:2` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:3` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:4` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:5` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:6` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:7` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:8` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:vegetation_pars:9` | minimaler_bestandeswiderstand, lai, bedeckungsgrad, leitfaehigkeit_vpd_faktor, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, strahlungsschwelle, oberflaechenwaermekapazitaet, albedo_typ, emissivitaet, albedo, wurzelanteile_referenzschichten, wurzel_referenztiefen | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:1` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:2` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:3` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:4` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `palm:water_pars:5` | temperatur, z0m, z0h, waermeleitwert_decke_stabil, waermeleitwert_decke_instabil, albedo_typ, emissivitaet, albedo | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Abies` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Acer` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Acer platanoides), ausgewertet beim mittleren BHD 45.3 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform kugelig 44 %, eiförmig 38 % |
| `pflanze:palm:Acer` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Aesculus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ailanthus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Alnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Amelanchier` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Betula` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Buxus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Calocedrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Caragana` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Carpinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Carpinus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Carpinus betulus), ausgewertet beim mittleren BHD 41.1 cm aus Tab. 1 |
| `pflanze:palm:Carya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Castanea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Catalpa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cedrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Celtis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cercidiphyllum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cercis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Chamaecyparis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cladrastis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cornus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Corylus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Corylus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Corylus colurna), ausgewertet beim mittleren BHD 39.3 cm aus Tab. 1 |
| `pflanze:palm:Cotinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Crataegus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cryptomeria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cupressocyparis` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cupressus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Cydonia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Davidia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Default` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Elaeagnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Euodia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Euonymus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Fagus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Fagus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Fagus sylvatica), ausgewertet beim mittleren BHD 65.7 cm aus Tab. 1 |
| `pflanze:palm:Fraxinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ginkgo` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Gleditsia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Gleditsia` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Gleditsia triacanthos), ausgewertet beim mittleren BHD 32.8 cm aus Tab. 1 |
| `pflanze:palm:Gymnocladus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Hippophae` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ilex` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Juglans` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Juniperus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Koelreuteria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Laburnum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Larix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ligustrum` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Liquidambar` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Liriodendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Lonicera` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Magnolia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Malus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Metasequoia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Morus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ostrya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Parrotia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Paulownia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Phellodendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Picea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pinus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Platanus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Populus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Prunus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Prunus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Prunus avium), ausgewertet beim mittleren BHD 35.3 cm aus Tab. 1 |
| `pflanze:palm:Pseudotsuga` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ptelea` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pterocaria` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pterocarya` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Pyrus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Quercus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Quercus` | lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Quercus robur), ausgewertet beim mittleren BHD 54.6 cm aus Tab. 1 |
| `pflanze:palm:Rhamnus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Rhus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Robinia` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Robinia pseudoacacia), ausgewertet beim mittleren BHD 39.8 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform häufigste Klasse kugelig (38 %) |
| `pflanze:palm:Robinia` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Salix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sambucus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sasa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sequoiadendron` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sophora` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Sorbus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Syringa` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tamarix` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Taxodium` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Taxus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Thuja` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tilia` | form, lai | mosereischl2025 Tab. 3: LAI = b*BHD^a (Tilia cordata), ausgewertet beim mittleren BHD 30.9 cm aus Tab. 1; franceschi2022 Tab. 5: Kronenform überwiegend eiförmig (83 %) |
| `pflanze:palm:Tilia` | kronenverhaeltnis, kronendurchmesser, hoehe, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Tsuga` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Ulmus` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Zelkova` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze:palm:Zenobia` | form, kronenverhaeltnis, kronendurchmesser, hoehe, lai, lai_winter, z_max_rel, alpha, beta, bad_scale, stammdurchmesser | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `pflanze_1d:legacy_tree_10_m_medium_dense_leafless_base` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `pflanze_1d:legacy_tree_20_m_medium_dense_distinct_crown_layer` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; mitteldicht: Median (P25 4,5 / Median 5,7 / P75 6,9) |
| `pflanze_1d:legacy_tree_20_m_very_dense_distinct_crown_layer` | lai | Iio & Ito 2014 [iio2014]: Laubbaumbestaende Europa (Fagus, Salix, Alnus, Fraxinus, Populus, Acer, Quercus, Carpinus, Tilia), n = 233, HSA; dicht: 75. Perzentil (P25 4,5 / Median 5,7 / P75 6,9) |
| `solweig:port:Bare_soil` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Brick_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Cobble_stone_2014a` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Concrete_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Dark_asphalt` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Grass_unmanaged` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Roofs(buildings)` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Walls` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Water` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart, volumetrische_waermekapazitaet, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:port:Wood_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, waermeleitfaehigkeit, dichte, volumetrische_waermekapazitaet, wanddicke, TmaxLST, Ts_deg, Tstart, temperaturleitfaehigkeit | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Bare_soil` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Brick_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Cobble_stone_2014a` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Concrete_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Dark_asphalt` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Grass_unmanaged` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Roofs(buildings)` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Walls` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Water` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:processing:Wood_wall` | albedo, emissivitaet, spezifische_waermekapazitaet, volumetrische_waermekapazitaet, waermeleitfaehigkeit, temperaturleitfaehigkeit, dichte, wanddicke, TmaxLST, Ts_deg, Tstart | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:0` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:1` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:2` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:5` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:6` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:7` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |
| `solweig:umep:99` | albedo, emissivitaet, Ts_deg, Tstart, TmaxLST | Keine gesonderte wissenschaftliche Literaturstelle im Eigenschaftsbeleg angegeben; Dateiherkunft vorhanden. |

### Fehlende Werte und Normalisierungslücken

Die Tabelle übernimmt die gespeicherten Gründe, ohne sie zu neuen
Arbeitsaufträgen umzudeuten. Die 41 Eigenschaften mit JSON-null gehören
zu den SOLWEIG-Referenzständen; sie sind keine fehlenden Zahlen des
PALM-Katalogs. Weitere 38 Einträge erläutern Definitionen ohne eigene
normalisierte Stoffeigenschaften, etwa Schichtaufbauten oder Originalparameter.
Das bedeutet nicht, dass deren referenzierte Materialien oder Modellparameter
fehlen. Ein echter fehlender Zahlenwert bleibt von der Zahl null unterschieden.

| Eintrag | Feld | Konkreter Grund |
| --- | --- | --- |
| `aufbau:schule_buero_aussenwand_wdvs` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `aufbau:schule_buero_flachdach` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `klimacheck:laufvorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:belagaufbau:1` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:10` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:11` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:12` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:13` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:14` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:15` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:2` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:3` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:4` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:5` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:6` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:7` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:8` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:belagaufbau:9` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `palm:csd:wertebereiche` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:1` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:2` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:3` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:4` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:5` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:6` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:gebaeudetyp:7` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:land_surface_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:plant_canopy_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:radiation_model_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `palm:konstanten:urban_surface_mod` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `solweig:port:Bare_soil` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Bare_soil` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Bare_soil` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Brick_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Cobble_stone_2014a` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Concrete_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Dark_asphalt` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Grass_unmanaged` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Roofs(buildings)` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Walls` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | waermeleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Water` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:Wood_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:port:aufbau:Brick_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:aufbau:Concrete_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:aufbau:Wood_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:port:globale_vorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
| `solweig:processing:Bare_soil` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Bare_soil` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Brick_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Cobble_stone_2014a` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Cobble_stone_2014a` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Concrete_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Dark_asphalt` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Dark_asphalt` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Grass_unmanaged` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Grass_unmanaged` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Roofs(buildings)` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Roofs(buildings)` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Walls` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Walls` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Water` | spezifische_waermekapazitaet | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Water` | dichte | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:Wood_wall` | temperaturleitfaehigkeit | Quellplatzhalter -9999; kein nutzbarer Zahlenwert überliefert. |
| `solweig:processing:aufbau:Brick_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:aufbau:Concrete_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:aufbau:Wood_wall` | eigenschaften | Schichtdefinition; Eigenschaften liegen bei den referenzierten Materialien. |
| `solweig:processing:globale_vorgaben` | eigenschaften | Modell-/Initialisierungsparameter im Originalformat; keine gemeinsamen Stoffeigenschaften definiert. |
