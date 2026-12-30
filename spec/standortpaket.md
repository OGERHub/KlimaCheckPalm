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
| `paket.json` | Kopfdaten: Name, Breite, Länge, Zeitzone, CRS (EPSG-Code), Rasterursprung, Zellgröße in m, Spalten, Zeilen, Nordrichtung, dynamische Gebietsmaske, Kontextumfang, Erstellungsdatum, Quellen | ja |
| `dynamik_maske.tif` | Aktive dynamische Flächen des Rasters; alternativ explizite vollständige Rasterausdehnung in paket.json | bedingt |
| `gebaeude_hoehe_m.tif` | Gebäudehöhe über Grund, 0 = kein Gebäude | ja |
| `boden_code.tif` | Bodenmaterial als Code des Materialkatalogs oder als Paket-Code aus `materialien.json` (ab 101; über 255 als uint16) | ja |
| `boden_typ.tif` | Ausdrücklich zugewiesener PALM-Standardbodentyp 1–6. 0 folgt der wirksamen Bodenvorgabe. | nein |
| `boden_profil_code.tif` | Material- oder Paketcode des weiterverwendeten Unterbodens nach einer reinen Belagszuweisung. 0 folgt dem aktuellen Material. | nein |
| `herkunft.tif` | Je Zelle: 1 geprüft, 2 automatisch, 3 Fallback | ja |
| `gebaeude.gpkg` | Grundrisse mit Dach- und Fassadenklasse (Ziegel, Beton, Lehm, Glas; gedämmt ja/nein) und Herkunft | ja |
| `baeume.gpkg` | Punkte: Höhe, Kronenansatz, Kronenradius in m, Dichteklasse oder Art, Herkunft | ja (darf leer sein) |
| `gelaende_m.tif` | Geländehöhe. Bei DGM1 in Metern über dem Paketursprung `gelaende_ursprung_m_nhn` | nein |
| `dom_objekthoehe_m.tif` | Objekthöhen in Metern über Gelände (DOM1 minus DGM1) für gezeichnete PALM-Baumkronen. LoD2-Gebäude sind maskiert. `paket.json` enthält unter `dom_baumhoehen` Verfahren und SHA‑256 des Rasters und der beiden Eingangsraster. | nein |
| `veg_typ.tif`, `veg_hoehe_m.tif` | Zellvegetation (Stufe 1): 0 keine, 1 Baum, 2 Hecke, 3 Bestand (Gehölzfläche); Höhe in m | nein (nur gemeinsam) |
| `veg_lad.tif` | Hecken (veg_typ 2): LAD in m²/m³, konstant bis veg_hoehe; 0 = Vorgabe | nein |
| `veg_lai.tif` | Bestände (veg_typ 3): LAI in m²/m², Profil nach palm_csd (Markkanen et al. 2003); Pflicht bei veg_typ 3 | bedingt |
| `pflanzen.json` | PALM-Bäume (Stufe 3): `{"pflanzen": [{"gattung", "x", "y", optional "hoehe", "kronendurchmesser", "stammdurchmesser", "lai", "form", "herkunft"}]}`, Gattung wie palm_csd `tree_defaults.csv` | nein |
| `gebaeude_typ.tif` | PALM `building_type` je Zelle; sonst Vorgabe des Materialkatalogs | nein |
| `materialien.json` | Paket-eigene Materialsätze, z. B. aus einem ENVI-met-Modell: `{"boden": {code: satz}, "gebaeude": {code: satz}}` (Aufbau unten) | nein |
| `wand_code.tif`, `dach_code.tif` | Gebäudezellen: Code aus `materialien.json` „gebaeude“ für Wand bzw. Dach; 0 = Katalogvorgabe | nein |
| `gruen_eg.tif`, `gruen_og.tif`, `gruen_dach.tif`, `gruen_dach_art.tif` | Gebäudebegrünung je Gebäudezelle: Anteil 0–1 der Wand (Erdgeschoss, Obergeschosse) bzw. des Dachs; Dachart 2 extensiv, 1 intensiv (PALM `green_type_roof`) | nein |
| `wetter.epw` oder `wetter_try.dat` | Stündlicher Antrieb | nein (sonst vollständig deklariertes synthetisches Szenario) |
| `initialisierung.json` | Anfangstemperaturen, Wasserzustände und Vorlaufregeln für die dynamische Simulation | nein (für dynamischen Lauf explizite Initialisierungsregel erforderlich) |
| `auswertung.json` | Positionen, Auswertehöhen, Orientierung und Körperparameter | nein (Auswertekonfiguration im Lauf explizit führen) |
| `windpaket.json` | Optionale diagnostische Windraster, etwa aus URock, mit Zeit-/Höhenbezug und Quellstand | nein |

Alle Raster haben dasselbe georeferenzierte Kontextgitter. Das Gitter darf gedreht sein:
`drehung_grad` in `paket.json` ist die Drehung von Modellnord gegen Gitternord des CRS im
Uhrzeigersinn (wie PALM `rotation_angle`); die Raster tragen dann eine gedrehte
Affintransformation, Zeile 0 ist der Modell-Nordrand. Koordinaten in `pflanzen.json` und
`baeume.gpkg` sind Weltkoordinaten im Paket-CRS.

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
null = Vorgabe des Basistyps), `emissivity`, `z0` (null = PALM-Vorgabe des Basistyps; der ENVI-met-Adapter setzt immer null; `emissivity` null ebenso, beim Adapter für Wasser und bewachsene Flächen), Basistyp (`pavement_type`, `vegetation_type`,
`water_type`, `soil_type`), bei Vegetation optional `lai`; außer bei Wasser `schichten` mit genau
8 Einträgen in PALM-Bodenschichten (`dz_soil_default`), je Schicht `art` `pavement` mit
`lambda_h` [W/(m·K)] und `rho_c` [J/(m³·K)] oder `soil` mit den van-Genuchten-Größen von PALM
`soil_pars`. Gebäudesatz: `schichten` (4, außen → innen, je `dicke` [m], `lambda`, `rho_c`),
`albedo`, `emissivity`, `z0` (ENVI-met-Adapter: PALMs 0,001 m), `fenster` (Anteil 0–1), optional `fenster_palm_vorgabe` (true: Fensterflächen bekommen Schichten, Optik und Transmissivität des PALM-`building_type`; dann keine Fensterwerte im Satz), optional `transmissivitaet`, `herkunft`.
 Eine Maske bzw.
explizite Ausdehnung kennzeichnet das dynamische Gebiet. Gebäude/Bäume im
äußeren Kontext bleiben Strahlungsgeometrie, ohne zwingend dynamische
Materialsäulen zu erhalten. Kontextumfang und benötigte Strahlungsreichweite
werden getrennt geführt; eine Randzonenbreite allein beschreibt diese nicht.
Eine spätere gröbere Kontextdarstellung benötigt einen eigenen Rastervertrag.

## Vegetation in Bearbeitungsstufen

Vegetation kann in drei Stufen beschrieben werden, die sich in einem Standort mischen
lassen: Zellvegetation (Pinsel, Legacy-Logik), Parameterbaum (`baeume.gpkg`) und
PALM-Baum (`pflanzen.json`; Gattung und Maße, Erzeugung durch den Baumgenerator von
palm_csd). Das Format ist von PALM unabhängig; die Übersetzung in die LAD- und
BAD-Felder des statischen Treibers macht allein der Adapter
`core/klimacheck_core/vegetation.py` (`lad_bad_feld`). Weitere Stufen oder
Ziele (anderes Modell) brauchen nur einen weiteren Adapter.

<a id="aufgeloeste-kronenvolumen"></a>

### Aufgelöste Kronenvolumen

Ein Paket kann `kronen_lad.tif` und optional `kronen_bad.tif` liefern. Beide
GeoTIFFs verwenden CRS, Ursprung, Rasterweite und Drehung des Standortpakets.
Die Bänder enthalten Zellmittel der Blattflächendichte bzw. basalen Flächendichte
in m²/m³, vom Boden aufwärts. Null ist eine leere Zelle. Alle Werte müssen
endlich und nichtnegativ sein. NoData ist für diese Dateien unzulässig.
`paket.json` gibt in `kronen_dz_m` die Schichtdicke in Metern an. Band 1 beginnt
an der lokalen Geländeoberkante. Für PALM muss die Schichtdicke dem Modell-dz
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
- Bäume ohne Maße werden nicht mit Standardkronen aufgefüllt, sondern gemeldet.
- Der Materialkatalog (Codes, Albedo, Emissionsgrad, Schichtaufbau, z0, z0h,
  Verdunstungsklasse) liegt in `core/` und ist versioniert; `paket.json` nennt die
  Katalogversion.

<a id="erfassungsregeln"></a>

## Erfassungsregeln

Seit 28.12.2026 (creu) prüft jeder Speicherweg dieselben Regeln (`standort.erfassungsbefunde`,
`erfassung_pruefen`); abgelehnt wird nur ein Verstoß, der im gespeicherten Stand noch nicht bestand. Der Fallbau
nennt alte Verstöße als Einschränkung und bricht nicht ab.

- **Stammzelle**: Ein Baum am Boden (`baeume.gpkg`, `pflanzen.json`) steht nicht in einem Gebäude und nicht auf
  dichtem Belag. Dicht sind `pavement_type` 1–8, 13, 14, offen 9, 10, 11, 12, 15; Vegetation und Wasser sind
  offen. Ein Paketmaterial in `materialien.json` kann `"stammzelle": "offen"` oder `"dicht"` tragen; das Merkmal
  gewinnt. Ohne `pavement_type` und ohne Merkmal: Hinweis. Beim Export (`standortpaket_exportieren.py`, creu
  29.12.2026) wird die Stammzelle auf dichtem Belag mit `herkunft` 3 (angenommen, basis_default) `boden_offen`
  (Katalog 12), nur diese Zelle, `herkunft` bleibt 3; `export_bericht.json` (`stammzellen_geoeffnet`: Baum, Ort,
  Zeile, Spalte, alter und neuer Belag) und `paket.json` (`quellen`) nennen sie, der Open-Data-Import gibt die Zahl
  in `opendata_import.stammzellen_geoeffnet` an die Oberfläche. `herkunft` 1 und 2 und Stamm im Gebäude: abgelehnt.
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
- Hessen und NRW: Jeder `BuildingPart` ist ein eigenes Objekt mit eigenem Grundriss, eigener Kennung und Höhe (Angabe
  am Teil, sonst z-Spanne des Teils, sonst Meldung); eigene Flächen des Gebäudes ebenso, nichts doppelt (B13).
- OSM: Geschlossene Wege mit `highway` sind nur mit `area=yes` eine Fläche, sonst nur Weg (B14).
- QGIS-Kartierung: `albedo`, `emissivitaet` (belag_edit, basis_default), `deckungsgrad` (gruen_edit) und `stamm_m`
  (baeume_edit) haben keine Wirkung; ausgefüllte Werte stehen in `qualitaetsbericht.json` unter `ohne_wirkung` (B15).

## Getrennte Zuständigkeiten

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
