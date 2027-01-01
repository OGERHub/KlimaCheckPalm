# Standortpaket – Schnittstellenvertrag

Ursprünglicher Entwurf vom 12.11.2026. Das Standortpaket verbindet
Standortbau und Rechenkern. Der aktuelle Stand dieses Formats ist im
[Kopfdaten-Schema](standortpaket.schema.json),
[Standortleser](../core/klimacheck_core/standort.py) und
[PALM-Adapter](../core/klimacheck_core/palm_treiber.py) verankert.
Wetterdaten und Fallinitialisierung haben eigene Verträge.
[Meteodaten](../docs/meteo-schnittstelle.md) · [Fallrezept](fallrezept.md).

## Aufbau

Ein Ordner je Standort. Der Export baut die Kopfdaten und Raster
aus den Standortquellen. Ein Fall bindet den übernommenen Paketstand
über das Fallrezept.

| Datei | Inhalt | Pflicht |
| --- | --- | --- |
| `paket.json` | Kopfdaten: Name, Breite, Länge, Zeitzone, CRS (EPSG-Code), Zellgröße in m, Spalten, Zeilen, Nordrichtung, optional rechteckiger Gebietsausschnitt und Kontextumfang, Erstellungsdatum, Quellen. Rasterursprung und Drehung stehen in der Georeferenz der Raster. | ja |
| `gebaeude_hoehe_m.tif` | Gebäudehöhe über Grund, 0 = kein Gebäude | ja |
| `boden_code.tif` | 0 in Gebäudezellen; sonst Code des Materialkatalogs oder ein überschneidungsfreier Paket-Code aus `materialien.json`. Der gemeinsame Schreiber verwendet bis 255 uint8, darüber uint16. | ja |
| `boden_typ.tif` | Ausdrücklich zugewiesener PALM-Standardbodentyp 1–6. 0 folgt der wirksamen Bodenvorgabe. | nein |
| `boden_profil_code.tif` | Material- oder Paketcode des weiterverwendeten Unterbodens nach einer reinen Belagszuweisung. 0 folgt dem aktuellen Material. | nein |
| `herkunft.tif` | Je Zelle: 1 geprüft, 2 automatisch, 3 Fallback | ja |
| `gebaeude.gpkg` | Zusätzliche Grundrisse zur Kartierung. Der aktuelle Standortleser verwendet für Gebäude die Raster und liest diese Datei nicht ein. | nein |
| `baeume.gpkg` | Parameterbäume: Punkte mit Höhe, Kronenansatz, Kronenradius in m, Dichteklasse und Herkunft | nur bei Parameterbäumen; ohne Datei keine Parameterbäume |
| `gelaende_m.tif` | Geländehöhe. Bei DGM1 in Metern über dem Paketursprung `gelaende_ursprung_m_nhn` | nein |
| `dom_objekthoehe_m.tif` | Objekthöhen in Metern über Gelände (DOM1 minus DGM1) für gezeichnete PALM-Baumkronen. LoD2-Gebäude sind maskiert. `paket.json` enthält unter `dom_baumhoehen` Verfahren und SHA‑256 des Rasters und der beiden Eingangsraster. | nein |
| `veg_typ.tif`, `veg_hoehe_m.tif` | Zellvegetation (Stufe 1): 0 keine, 1 Baum, 2 Hecke, 3 Bestand (Gehölzfläche); Höhe in m | nein (nur gemeinsam) |
| `veg_lad.tif` | Hecken (veg_typ 2): eingegebene LAD in m²/m³ bezogen auf veg_hoehe; 0 = Vorgabe. Der PALM-Adapter erhält den Blattflächenindex beim Verteilen auf ganze Höhenschichten. | nein |
| `veg_lai.tif` | Bestände (veg_typ 3): LAI in m²/m², Profil nach palm_csd (Markkanen et al. 2003); Pflicht bei veg_typ 3 | bedingt |
| `pflanzen.json` | PALM-Bäume (Stufe 3): `{"pflanzen": [{"gattung", "x", "y", optional "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form", "herkunft"}]}`, Gattung wie palm_csd `tree_defaults.csv` | nein |
| `gebaeude_typ.tif` | PALM `building_type` je Zelle; sonst Vorgabe des Materialkatalogs | nein |
| `materialien.json` | Paket-eigene Materialsätze: `{"boden": {code: satz}, "gebaeude": {code: satz}}` (Aufbau unten) | nein |
| `wand_code.tif`, `dach_code.tif` | Gebäudezellen: Code aus `materialien.json` „gebaeude“ für Wand bzw. Dach; 0 = Katalogvorgabe | nein |
| `schattendach_unterkante.tif` | Schattendachunterkante in Metern über lokalem Grund; 0 = kein Dach. Boden und Gebäudehöhe bleiben eigene Felder. | nein |
| `schattendach_code.tif` | Schattendachzellen: Dachaufbau aus `materialien.json` „gebaeude“; 0 = PALM-Brückenvorgabe (Typ 7). | nein |
| `gruen_eg.tif`, `gruen_og.tif`, `gruen_dach.tif`, `gruen_dach_art.tif` | Gebäudebegrünung je Gebäudezelle: Anteil 0–1 der Wand (Erdgeschoss, Obergeschosse) bzw. des Dachs; Dachart 2 extensiv, 1 intensiv (PALM `green_type_roof`) | nein |

### Kopfdaten und ihre Leser

Schattendächer werden beim [PALM-Export](../docs/palm/schattendach.md) als
dreidimensionale Baukörper mit freiem Luftraum darunter abgebildet. Ohne
Schattendächer bleibt der bisherige zweidimensionale Gebäudeexport erhalten.

Das JSON-Schema beschreibt die Kopfdaten, nicht den gesamten Inhalt des
Ordners. Der Standortleser führt keine automatische JSON-Schema-Prüfung
durch. Seine Rasterprüfung und die anschließenden fachlichen Prüfungen
haben die unten beschriebenen Aufgaben. Ein erfolgreiches Laden allein
bestätigt deshalb noch kein verwendbares Paket.

| Feld im Kopfdaten-Schema | Bedeutung und tatsächliche Verwendung |
| --- | --- |
| `schema_version` | Pflicht, Formatstand `0.1`; unabhängig von der Anwendungsfassung. |
| `name` | Pflicht, nichtleerer Standortname; wird ins Standortobjekt übernommen. |
| `breite`, `laenge` | Pflicht, geografische Breite und Länge. Der QGIS-Exporter schreibt die untere linke Rasterecke; der gemeinsame Paketschreiber übernimmt die Angaben des Standortobjekts. Die tatsächliche Gebietsmitte und die PALM-Ursprungskoordinaten werden aus der Georeferenz berechnet. |
| `zeitzone` | Pflicht, IANA-Name. Der Ortszeitleser verwendet ihn für den UTC-Versatz am Lauftag; das Standortobjekt selbst hat kein Zeitzonenfeld. Der gemeinsame Paketschreiber verwendet ohne zusätzliche Kopfdaten `Europe/Berlin`. |
| `epsg`, `zelle_m` | Pflicht, EPSG-Code und positive Zellgröße in Metern; gehen in Standortobjekt und Rasterabgleich ein. |
| `spalten`, `zeilen` | Pflicht, positive ganze Rastermaße als Kopfangabe. Das Standortobjekt erhält seine Form aus dem Gebäudehöhenraster; der Leser gleicht die beiden Kopfangaben nicht gesondert dagegen ab. |
| `nordrichtung_grad` | Pflicht, im Schema fest `0` als Bezug auf Gitternord. Eine Rasterdrehung steht separat in `drehung_grad`. |
| `drehung_grad` | Optional, Modellnord gegen Gitternord im Uhrzeigersinn, im Schema −180 bis 180 Grad; ohne Angabe liest der Standortleser `0`. |
| `zelle_3034` | Optional, Rechts- und Hochwert der 1-km-Zellmitte des TRY-/HOSTRADA-Gitters. Für die Antriebszuordnung wird die Zelle erneut aus der tatsächlichen Gebietsmitte bestimmt. |
| `hoehenbezug` | Pflicht, beschreibender Höhenbezug. Die Geländeverschiebung im Treiber folgt dem eigenen Zahlenfeld `gelaende_ursprung_m_nhn`, nicht einer Auswertung dieses Textes. |
| `katalog_version` | Pflicht im Schema. Der Standortleser verwendet bei fehlendem Feld den bisherigen Katalogstand `0.1`; die fachliche Prüfung vergleicht ihn mit dem geladenen Katalog. |
| `kronen_dz_m` | Optionales positives Schichtmaß; bei aufgelösten Kronenvolumen nach deren unten beschriebenem Vertrag erforderlich. |
| `dynamik_ausdehnung` | Optionaler rechteckiger Kern als vier ganze Zahlen. Der Kernzuschnitt erfolgt in Web- und Falllesern; `lade_paket` lädt zunächst das vollständige Raster. |
| `kontext` | Optionales beschreibendes Objekt mit `umfang_m` und `strahlungsreichweite_m`. Die im Fall tatsächlich übernommene Umgebung wird über den Fallvertrag gewählt. |
| `erstellt` | Pflicht, Zeitangabe mit Schemaformat `date-time`. Der Standortleser prüft dieses Datum nicht; auch ein gesonderter Schemaaufruf prüft Datumsformate nur mit eingerichtetem Formatprüfer. |
| `quellen` | Pflicht, Liste von Belegen mit `inhalt` und `quelle`; `stand` und `lizenz` sind optionale Schemafelder. Der gemeinsame Schreiber übernimmt die ausdrücklich übergebene Liste. |

Das Schema erlaubt weitere Schlüssel. Dazu zählen die tatsächlich verwendeten
Erweiterungen `gelaende_ursprung_m_nhn`, `lage_synthetisch` und `dom_baumhoehen`.
Der Standortleser übernimmt den Geländeursprung. Der Webleser erkennt die
synthetische Lage, und das DOM-Kartierwerkzeug liest den Rasterbeleg;
`dom_objekthoehe_m.tif` ist kein direktes Eingabefeld des PALM-Treibers.
Export-, Herkunfts- und Qualitätsberichte können weitere Metadaten ergänzen.
Das Schema prüft diese zusätzlichen Inhalte nicht näher.

### Rasterprüfung und Speicherung

Alle Raster haben dasselbe georeferenzierte Kontextgitter. Das Gitter darf gedreht sein:
`drehung_grad` in `paket.json` ist die Drehung von Modellnord gegen Gitternord des CRS im
Uhrzeigersinn (wie PALM `rotation_angle`); die Raster tragen dann eine gedrehte
Affintransformation, Zeile 0 ist der Modell-Nordrand. Koordinaten in `pflanzen.json` und
`baeume.gpkg` sind Weltkoordinaten im Paket-CRS.

Bei zweidimensionalen Kartenrastern liest `lade_paket` jeweils Band 1 und
vergleicht Zellgröße, Drehung und oberen linken Ursprung mit den Kopfdaten
beziehungsweise dem Gebäudehöhenraster. Ein als EPSG-Code erkennbarer
Rasterbezug wird mit `epsg` verglichen; fehlender oder nicht als EPSG-Code
erkannter Bezug wird auf diesem Weg nicht als vollständiger CRS-Nachweis
bestätigt. Gleiche Arrayformen und zulässige Modellwerte prüft anschließend
`standortbefunde`, das auch der PALM-Treiber aufruft. Die strengere
Volumenprüfung der Kronen ist unten gesondert beschrieben.

Der gemeinsame Paketschreiber speichert Höhen, LAD/LAI und Begrünungsanteile
als float32; Vegetations-, Gebäude- und Dachbegrünungstyp sowie Herkunft
als uint8, `wand_code`, `dach_code`, `boden_typ` und `boden_profil_code` als
int32. Die zweidimensionalen Raster haben ein Band. Beim erneuten Schreiben
entfernt er zuvor vorhandene optionale eigene Raster, Material- und
Baumdateien, die das neue Standortobjekt nicht mehr enthält. Zusätzliche
Quellbeigaben wie Gebäudegrundrisse oder das DOM-Arbeitsraster gehören nicht
zu dieser Löschliste. Zusätzliche Kopfdaten und Quellen muss der Aufrufer
ausdrücklich übergeben; der Schreiber ist kein unveränderter Kopiervorgang
des Quellordners.

Enthält `paket.json` den optionalen Zahlenwert `gelaende_ursprung_m_nhn`, muss das Geländeraster
die gesamte Paketfläche mit gültigen Höhen abdecken. Der Wert gibt die absolute Höhe des
Paketursprungs in m NHN (DHHN2016) an. Für den Static Driver wird der tiefste Punkt des
tatsächlich verwendeten Ausschnitts zu `origin_z`. `zt` enthält die Höhen relativ dazu.
Gebäudehöhen bleiben über dem jeweiligen lokalen Gelände angegeben.

Für rein synthetische Szenen kennzeichnet der optionale Schlüssel `"lage_synthetisch": true`
in `paket.json` eine fiktive Verortung. Rastertransformation und Ortsparameter bleiben für
die Modellrechnung verfügbar. Die Weboberfläche ruft für diese Pakete keine amtlichen Luftbilder ab.

**Paket-Materialsätze** (`materialien.json`): Codes dürfen den Katalog nicht überschneiden.
Die Webauswahl zeigt alle Bodensätze des geladenen Pakets neben den
Systemoberflächen an, einschließlich einfacher Flächenvegetation. Neue
Belags- und Abrissmaßnahmen speichern die Auswahl als `paket:<Code>` bzw.
`katalog:<Code>`. Die Kennung verweist auf die vorhandene Definition und
ändert deren Werte nicht. Frühere Materialnamen bleiben unterstützt.
Die Unterrichtsauswahl prüft Systemeinträge weiterhin anhand ihres bisherigen
Namens; Paketkennungen benötigen eine eigene Freigabe, sofern die Materialliste
eingeschränkt ist. Das Infofenster zeigt gespeicherte Paketwerte und Schichten;
fehlende Werte folgen gemäß dem Paketvertrag dem PALM-Basistyp.

Bodensatz: `art` (`pavement`, `vegetation`, `water`), `herkunft`, optional `albedo` (fehlt oder
null = Vorgabe des Basistyps), `emissivity`, `z0` (null = PALM-Vorgabe des Basistyps), Basistyp (`pavement_type`, `vegetation_type`,
`water_type`, `soil_type`), bei Vegetation optional `lai`. Eine eigene Schichtliste ist optional;
ohne sie gelten die PALM-Vorgaben des wirksamen Basistyps. Eine angegebene nichtleere
Liste `schichten` hat außer bei Wasser genau 8 Einträge in PALM-Bodenschichten (`dz_soil_default`), je Schicht `art` `pavement` mit
`lambda_h` [W/(m·K)] und `rho_c` [J/(m³·K)] oder `soil` mit den van-Genuchten-Größen von PALM
`soil_pars`. Gebäudesatz: `schichten` (4, außen → innen, je `dicke` [m], `lambda`, `rho_c`),
`albedo`, `emissivity`, `z0`, `fenster` (Anteil 0–1), optional `fenster_palm_vorgabe` (true: Fensterflächen bekommen Schichten, Optik und Transmissivität des PALM-`building_type`; dann keine Fensterwerte im Satz), optional `transmissivitaet`, `herkunft`.

Das aktuelle Untersuchungsgebiet ist der rechteckige Ausschnitt
`dynamik_ausdehnung` in `paket.json`: `[z0, z1, s0, s1]`, halboffen,
Zeile 0 = Norden. Ohne Angabe gilt das ganze Paketraster. Die früher
vorgesehene Datei `dynamik_maske.tif` wird vom aktuellen Leser nicht
ausgewertet. Die Webkarte zeigt den Ausschnitt. Der Fallbau kann ihn um
einen gewählten Umgebungsring erweitern, soweit das Paket reicht.
Der übernommene Ring gehört zur berechneten Domain; die Kernmaske nimmt ihn
aus der Kernauswertung heraus. Er ist kein gesondertes, ausschließlich für
Strahlung gerechnetes Modellgebiet. Eine spätere gröbere oder rein radiative
Kontextdarstellung benötigt einen eigenen Raster- und Rechenvertrag.
[Gebietszuschnitt](../validation/palm/les_tag/fall_bauen.py) ·
[Webleser](../web/klimacheck_web/speicher.py).

## Vegetation in Bearbeitungsstufen

Vegetation kann in drei Darstellungen beschrieben werden, die sich in einem Standort mischen
lassen: Zellvegetation (Pinsel, Legacy-Logik), Parameterbaum (`baeume.gpkg`) und
PALM-Baum (`pflanzen.json`; Gattung und Maße, Erzeugung durch den Baumgenerator von
palm_csd). Diese Darstellungen sind unabhängig von den Bedienungsstufen Einfach,
Unterricht und Forschung; die Werkzeugfreigabe bestimmt das Profil. Das Format ist von
PALM unabhängig. Der gemeinsame Adapter `core/klimacheck_core/vegetation.py`
(`lad_bad_feld`) erzeugt die LAD- und BAD-Felder des statischen Treibers und ruft für
PALM-Bäume und flächigen Bestand `palm_baum.py` und palm_csd auf. Zellvegetation,
flächiger Bestand und Parameterbäume erzeugen nur LAD; BAD bleibt für sie null.
Der folgende Abschnitt beschreibt den getrennten Eingabeweg für aufgelöste Kronenvolumen.

<a id="aufgeloeste-kronenvolumen"></a>

### Aufgelöste Kronenvolumen

Ein Paket kann `kronen_lad.tif` und optional `kronen_bad.tif` liefern. Beide
GeoTIFFs verwenden CRS, Ursprung, Rasterweite und Drehung des Standortpakets.
Die Bänder enthalten Zellmittel der Blattflächendichte bzw. basalen Flächendichte
in m²/m³, vom Boden aufwärts. Null ist eine leere Zelle. Alle Werte müssen
endlich und nichtnegativ sein. NoData ist für diese Dateien unzulässig.
Der Leser lehnt bereits eine gesetzte NoData-Kennung ab, auch wenn im
Raster keine Zelle diesen Wert enthält. Die fachliche Volumenprüfung
prüft zusätzlich Wertebereich, Form, zusammenpassende LAD/BAD-Bänder und
Gebäudekollisionen. Ein Dichteband mit Unterkante unterhalb der Gebäudehöhe
darf in dieser Säule keine positive Dichte tragen.
`paket.json` gibt in `kronen_dz_m` die Schichtdicke in Metern an. Band 1 beginnt
an der lokalen Geländeoberkante; sein Zellmittel gehört zur halben
Schichtdicke. Der Adapter ergänzt für PALM eine leere Ebene bei Höhe null.
Für PALM muss die Schichtdicke dem Modell-dz
entsprechen. Der Treiber schreibt die Schichten unverschoben über lokalem Boden:
PALM zählt LAD und BAD ab der Oberkante der Topografie, das Gelände geht damit
genau einmal ein (creu 28.12.2026, B5). In Gebäudesäulen rückt das Laub um die
Schichten nach unten, die PALM dort mit Gebäude füllt (B1).

Das gelieferte Volumen bestimmt die Vegetation des Szenarios. `veg_typ` und
`veg_hoehe_m` können denselben Bestand für die Karte beschreiben.
Einzelbaumgeneratoren verwenden eigene Szenarien. Eine Maßnahme, die die
Vegetation geometrisch ändert, braucht ein neues Volumen. Die GeoTIFFs gehen
in die Fallrezept-Prüfsummen ein. Der NetCDF-Domainexport umfasst die Volumen
und der GeoPackage-Export die zweidimensionalen Kartenlayer.

Seit 28.12.2026 schreibt der Static Driver kein `lad_vertical_reference` mehr.
PALM-meteo addiert das Gelände bei der Kronenoberkante dann genau einmal. Der
KlimaCheck-Installationspatch für PALM-meteo bleibt installiert, wirkt aber nur
bei diesem Attribut und damit bei neuen Fällen nicht.

## Regeln

- Keine erfundenen Werte: Was unbekannt ist, wird als Fallback markiert oder fehlt.
- Parameterbäume aus `baeume.gpkg` ohne erforderliche Maße werden gemeldet.
  PALM-Bäume aus `pflanzen.json` lösen fehlende Parameter dagegen nach der
  dokumentierten Rangfolge auf: Eintrag des Baums, belegte Baumbibliothek,
  palm_csd-Vorgabe. Die Herkunft wird je Parameter mitgeführt.
- Der Materialkatalog (Codes, Albedo, Emissionsgrad, Schichtaufbau, z0, z0h,
  Verdunstungsklasse) liegt in `core/` und ist versioniert; `paket.json` nennt die
  Katalogversion.

<a id="erfassungsregeln"></a>

## Erfassungsregeln

Die gemeinsamen Speicherwege für Pakete und Szenariozuweisungen prüfen
seit 28.12.2026 (creu) dieselben Regeln (`standort.erfassungsbefunde`,
`erfassung_pruefen`). Gegenüber einem lesbaren vorherigen Stand werden nur
neue Verstöße abgelehnt. Ohne vorherigen Stand wird vollständig geprüft.
Beim Baumvergleich zählt eine geänderte Baumangabe als neue Eingabe; eine
geänderte Herkunftsbeschreibung allein nicht. Der Fallbau
führt alte Erfassungsbefunde als Einschränkung weiter. Seine unabhängigen Struktur- und
Parameterprüfungen, etwa auf ungültige Fensteroptik, gelten weiterhin.

- **Stammzelle**: Ein Baum am Boden (`baeume.gpkg`, `pflanzen.json`) steht nicht in einem Gebäude und nicht auf
  dichtem Belag. Dicht sind `pavement_type` 1–8, 13, 14, offen 9, 10, 11, 12, 15; Vegetation und Wasser sind
  offen. Ein Paketmaterial in `materialien.json` kann `"stammzelle": "offen"` oder `"dicht"` tragen; das Merkmal
  gewinnt. Ohne `pavement_type` und ohne Merkmal: Hinweis. Beim Export (`standortpaket_exportieren.py`, creu
  29.12.2026) wird die Stammzelle auf dichtem Belag mit `herkunft` 3 (angenommen, basis_default) `boden_offen`
  (Katalog 12), nur diese Zelle, `herkunft` bleibt 3; `export_bericht.json` (`stammzellen_geoeffnet`: Baum, Ort,
  Zeile, Spalte, alter und neuer Belag) und `paket.json` (`quellen`) nennen sie, der Open-Data-Import gibt die Zahl
  in `opendata_import.stammzellen_geoeffnet` an die Oberfläche. Bei `herkunft`
  1 und 2 und bei Stämmen im Gebäude erfolgt keine automatische Korrektur.
  Der QGIS-Exporter schreibt die Befunde ins Paket und setzt im Exportbericht
  `verwendbar` auf false. Die Webimport-Pipeline prüft vor der Projektanlage
  und übernimmt einen Stand mit Erfassungsverstößen nicht.
- **Dachbaum**: `auf_dach: true` (Spalte in `baeume.gpkg`, Feld in `pflanzen.json`, Maßnahmen `baum` und
  `palm_baum`). Nur auf Zellen mit `gruen_dach` > 0 und `gruen_dach_art` 1 (intensiv), Höhe höchstens 10 m. Höhe
  und Kronenansatz zählen ab der Dachoberkante der Stammzelle, gerundet auf die Gebäudeschichten von PALM.
- **Belagsmaßnahme** mit `"stammzellen": "behalten"` (beim Speichern gesetzt): Stammzellen vorhandener Bäume am
  Boden behalten bei dichtem Belag ihren Boden.
- **Fensteroptik**: wie im Fallbau (B20), auch ohne angegebenen Durchlass mit dem Wert des Gebäudetyps.
- **Merkmal `stammzelle`** am Paketmaterial (`"offen"` oder `"dicht"`) gewinnt über die Einstufung nach
  `pavement_type`; es bleibt beim Laden, Schreiben, im Materialeditor (`paket_zusatz`) und in neuen Szenarien
  erhalten (C4, 28.12.2026).

### Importe (creu 28.12.2026, nur neue Importe)

- Hessen (INSPIRE-GML): Innenringe (`gml:interior`) sind Löcher ihres Polygons (B12).
- Hessen und NRW: `BuildingPart` wird aus seinen eigenen Flächen und
  Angaben übernommen; die Höhe des übergeordneten Gebäudes wird nicht
  vererbt. In Hessen dient ersatzweise die z-Spanne der eigenen Flächen,
  in NRW die Höhendifferenz aus eigenem Dach und Boden. Ohne Ableitung bleibt
  die Höhe fehlend. Eigene Flächen des Gebäudes werden getrennt erfasst;
  Teilflächen werden nicht zusätzlich dem Elternobjekt zugeschlagen (B13).
- OSM: Geschlossene Wege mit `highway` sind nur mit `area=yes` eine Fläche,
  sonst nur Weg. Auch mit `area=yes` bleiben sie zusätzlich als Weg erhalten;
  ein offener Weg wird dadurch nicht zum Polygon (B14).
- QGIS-Kartierung: `albedo`, `emissivitaet` (belag_edit, basis_default), `deckungsgrad` (gruen_edit) und `stamm_m`
  (baeume_edit) haben keine Wirkung; ausgefüllte Werte stehen in `qualitaetsbericht.json` unter `ohne_wirkung` (B15).

Diese Regeln ändern keine bereits gespeicherten Pakete. Die Grundrisse sind
zweidimensionale Projektionen; die getrennte Behandlung von Gebäudeteilen
garantiert keine überschneidungsfreien Projektionen. Herkunft und Grenzen:
[Importierte Gebäudegeometrie](../docs/opendata-abruf.md#gebäudegrundrisse-und-gebäudeteile).

<a id="getrennte-zuständigkeiten"></a>

## Historischer Entwurf getrennter Zuständigkeiten

Der folgende Teil hält den früheren modellneutralen Entwurf fest. Die
genannten zusätzlichen Dateien und Modulrollen sind keine Aussage, dass
alle diese Schnittstellen im heutigen PALM-Weg implementiert sind.
Für den aktuellen Fallbau gelten [Fallrezept](fallrezept.md),
[Wettervertrag](../docs/meteo-schnittstelle.md) und die oben genannten
Standortdateien. Der verlinkte physikalische Zustandsvertrag ist ebenfalls
als historischer Entwurf eingeordnet.

Die dort vorgesehenen Beigaben `wetter.epw`, `wetter_try.dat`,
`initialisierung.json`, `auswertung.json` und `windpaket.json` werden vom
aktuellen Standortleser nicht eingelesen. Die ursprünglichen Rollen waren:

| Vorgesehene Datei | Rolle im Entwurf |
| --- | --- |
| `wetter.epw` oder `wetter_try.dat` | Stündlicher Antrieb |
| `initialisierung.json` | Anfangstemperaturen, Wasserzustände und Vorlaufregeln |
| `auswertung.json` | Positionen, Auswertehöhen, Orientierung und Körperparameter |
| `windpaket.json` | Diagnostische Windraster mit Zeit-/Höhenbezug und Quellstand |

Standortdaten, meteorologischer Antrieb, physikalische Initialisierung und
Auswertegeometrie haben getrennte Verträge. Sie werden im Lauf zusammengeführt;
kein einzelner Wettereinleser verwaltet all diese Aufgaben. Siehe
Modellziel (`legacy/planung-eigener-kern/palm-prioritaet/modell-und-implementierungsziel.md`, nur im privaten Repository).
Temperatur-/Wasserzustände, Windübertragung, Außenrandwerte und Cache-Regeln
richten sich nach dem [physikalischen Zustandsvertrag](physikalischer-zustandsvertrag.md).

**Standort und Materialien:** `paket.json` führt `schema_version` und den
Bezug absoluter Höhen. Gebäudehöhen über Grund bleiben von Geländehöhen
getrennt. Materialien enthalten Schichten, optische/thermische Werte,
Rauigkeits-/Verdunstungsklasse und Herkunft. Niedrige Vegetation gehört zum
Boden-/Materialmodell; sie wird nicht als zusätzliches Kronenvolumen verlangt.
Eigenschaftsbezogene Quellen, Unsicherheiten und Überschreibungen bleiben
möglich. Ein geprüfter Grundriss macht seine Materialannahme nicht zur Messung.

**Meteorologie:** Quelldatei, Zeitzone/UTC-Versatz, Intervalllänge,
Stundenbeginn/-ende, Strahlungsgrößen samt Einheiten, Wind- und
Temperaturmesshöhe führen.
Druck, Richtung und Niederschlag sind entsprechend den aktivierten Verfahren
verfügbar. Der Adapter liest/konvertiert Wetterwerte; er erzeugt keine
Bodentemperaturprofile, Wasserspeicher oder Beobachterpositionen. Ein
synthetisches Prüfszenario definiert seine benötigten Größen ausdrücklich;
die Bezeichnung „Clear-Sky“ allein genügt dafür nicht.

**Initialisierung:** `initialisierung.json` oder die explizite
Initialisierungskonfiguration des dynamischen Laufs beschreibt Temperaturprofile,
Wasserzustände, Tiefen-/Innenrandwerte und Vorlauf. Das ist eine Aufgabe von
`initialization` und `model` in Stufe 4. Der frühe technische Durchlauf darf
vorgegebene Oberflächen-/Blatttemperaturen verwenden und kennzeichnet sie als
Randbedingungen, nicht als berechnete Temperaturprognose.
Für den dynamischen Basismodus gehören Schichttemperaturen, Film- und
Bodenspeicher, Boden-Tiefenrand sowie Gebäude-Innentemperatur und innerer
Übergangskoeffizient dazu. Blatttemperaturen folgen dann `T_leaf = T_air`.
Thermisch nicht gelöste Kontextflächen benötigen eine Temperaturregel,
beispielsweise die ausdrücklich bezeichnete Näherung `T_context = T_air`.

**Auswertegeometrie:** `auswertung.json` oder die Laufkonfiguration nennt
Position, Höhe über Grund, Orientierung und Empfängertyp. Boden, Fassaden und
Personen nutzen dieselbe Strahlungsbasis, benötigen aber ihre jeweiligen
Flächennormalen, Absorptions-/Emissionswerte bzw. Körperprojektionen. Diese
Angaben werden in `receivers` verarbeitet und nicht aus der Wetterdatei abgeleitet.

**Optionale Windfelder:** `windpaket.json` nennt Quelle/Version, Raster,
Windgeschwindigkeit oder Komponenten, Bezugshöhe, Referenzwind und Zeit bzw.
stationären Windfall. Rasterpfade und NoData gehören dazu. Ein reines
Geschwindigkeitsraster liefert noch keine Advektionsrichtung. Für gemeinsame
Auswertung müssen Wind- und Tmrt-Raster deckungsgleich bzw. ausdrücklich
angeglichen sein. PET-Windhöhe und UTCI-10-m-Bezug bleiben getrennt.
Vorgegebener Referenzwind genügt für die erste Komfort-/Ist-/Plan-Anwendung;
URock ist optional und kein Pflichtteil des Minimalstandorts.

Das Kopfdaten-Schema liegt im Repository. Eingaben für Rechenmodi und
optionale Ausgaben folgen dem jeweiligen Fallvertrag.

## Offen

- TRY-Quellformat und Zeitbezug sind im [Wettervertrag](../docs/meteo-schnittstelle.md)
  dokumentiert. Die Fallortszeit ergibt sich aus dem Standort und Lauftag.
- Darstellung von Dachformen: mittlere Höhe je Zelle oder Traufe und First
- Standortabhängigen Kontextbedarf anhand von Hindernissen, Sonnenständen
  und Konvergenz prüfen; keine pauschale Mindestbreite als Ersatz dafür
- Maschinenlesbare Schemas und Exportadapter für Standort-, Wetter- und Windpaket.
  Erledigt: Kopfdaten-Schema [standortpaket.schema.json](standortpaket.schema.json)
  und Adapter zum PALM-Static-Driver (`core/klimacheck_core/palm_treiber.py`).
  Erster Export aus `site/`: `site/gemeinsam/scripts/standortpaket_exportieren.py` (Aufruf `site/standort.sh <ordner> export`)
  (Helios, `dynamik_ausdehnung` halboffen [z0, z1, s0, s1], Zeile 0 = Norden;
  `breite`/`laenge` = Südwestecke des Rasters).
  Offen: Wetter- und Windpaket. Die Standortskripte liegen gemeinsam in `site/gemeinsam/scripts` (B1 erledigt).
