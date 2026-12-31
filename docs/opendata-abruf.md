# OpenData-Abruf und Nachkartierung

Grundfassung vom 05.12.2026 auf Ausgangscode `fa12c05` mit OpenData-Import aus
`693fc03`; danach abschnittsweise für die Entwicklung von 0.3 ergänzt.
Die Beschreibungen sind am 31.12.2026 gegen den Code auf Basis `b5f4d0e`
plus Arbeitsstand abgeglichen; Prüfumfang und Grenzen stehen am Ende. Der Browser legt einen
gerasterten Auswertekern und einen kartierten Rand an. Der Standortpaketbauer
prüft das Raster nach dem Abruf. Der kartierte Rand und der später im Fallbau
gewählte homogene PALM-Rechenpuffer haben unterschiedliche Funktionen.
[Standortbau](../site/README.md) · [Paketvertrag](../spec/standortpaket.md)

## Datenebenen und Abschlusskriterien

| Land | Ebene und Quelle | Funktion und Abrufgebiet | Pflicht und Abschlusskriterium |
| --- | --- | --- | --- |
| Hessen | HVBG LoD2, INSPIRE-WFS `bu-core3d:Building` | Grundrisse und Höhen für Kern und kartierten Rand | Pflicht. Der Code prüft die WFS-Mitglieder und Modellgeometrie. Bei Paging-Ausschluss verwendet er den vom Dienst angegebenen Einmalabruf. Ein vorhandener numerischer Trefferzähler muss mit den übernommenen Antwortseiten übereinstimmen. |
| NRW | Geobasis NRW LoD2, CityGML-Kacheln | Grundrisse und Höhen für Kern und kartierten Rand | Pflicht. Alle schneidenden angebotenen Kacheln werden geladen und gelesen. Bei HTTP 404 entscheidet der offizielle Kachelindex, ob eine Kachel angeboten wird. Eine gelistete, aber fehlende Kachel sperrt den Import. |
| Hessen und NRW | OpenStreetMap über Overpass | Wege, Flächen mit den abgefragten Tags und Baumpunkte. OSM-Materialvorschläge gelten für Kern und kartierten Rand. Baumpunkte bleiben Referenzen und werden im bearbeitbaren Kern belegt. | Pflichtabruf der definierten Auswahl von Wegen und Baumpunkten. Leere Antwort ist zulässig. Eine Antwort mit Overpass-Fehlermeldung im Feld `remark` gilt als unvollständig und löst den nächsten Abrufversuch aus. Die Auswahl enthält keine OSM-Relationen. |
| Hessen | ALKIS, vereinfachter HVBG-WFS, Nutzungsflächen | Referenz zur Nachkartierung. Der Adapter ruft das ganze Geodatenfenster ab, der Browser zeigt die Objekte im Kern. | Optional. Featuretyp und Paging-Eigenschaft kommen aus den Capabilities. Bei Paging werden Antwortseiten bis zur belegten Trefferzahl oder bis zum Ende gelesen. Ein Dienst ohne Paging wird mit seiner angegebenen Einmalgröße angefragt. |
| NRW | ALKIS, vereinfachter Geobasis-NRW-WFS `ave:Nutzung` | Referenz zur Nachkartierung, mit demselben Gebietsbezug wie in Hessen | Optional. Dieselbe Vollständigkeitsprüfung wie in Hessen mit den Capabilities des NRW-Diensts. |
| Hessen und NRW | Amtliches DOP per WMS | Hintergrund für die Nachkartierung im gewählten Kartenausschnitt | Separates Browser-Overlay. Ein DOP-Abruf gehört nicht zur Paketprüfung und verändert keine Modelleingabe. |
| Hessen und NRW | DGM1, Hessen `he_dgm1` per WCS, NRW 1-m-GeoTIFF-Kacheln | Geländehöhe für Kern und kartierten Rand | Pflicht für neue Browserimporte. Der Adapter richtet die Höhen auf das Modellraster aus und prüft die lückenlose Abdeckung. |
| Hessen und NRW | DOM1, Hessen per WCS und NRW als amtliche GeoTIFF-Kacheln | Oberflächenhöhe für Kern und kartierten Rand | Optional. Erst nach vollständigem Abruf werden Objekthöhen aus DOM1 und DGM1 berechnet. |
| Hessen und NRW | Amtliche Bodenkarten | Bodeneinheiten und Bodeneigenschaften als Grundlage für die Kartierung des Unterbodens | Noch ohne Importpfad. Die Landesadapter und der DGM1-Paketbau übernehmen keine amtlichen Bodenprofile. |
| Hessen | Kommunales Baumkataster | Potenzielle Positionsreferenz für Bäume | Im aktuellen Adapter gibt es keinen kommunalen Import. OSM-Baumpunkte bleiben die verfügbare Referenz. |
| NRW, Köln | Amtliches Baumkataster der Stadt Köln per WFS | Städtisch betreute Einzelbäume als Positionsreferenz für Kern und kartierten Rand | Optional. Der Dienst liefert Featuretyp und KBS. Der Adapter prüft Trefferzahl, Antwortseiten, Objektkennungen und Punktlage. Im Browser werden die Punkte des Kerns unter **Importierte Objekte → Baumkataster** angeboten. |
| NRW | Historischer Kölner ArcGIS-Spiegel in der Helios-Konfiguration | Optionale Positionsreferenz, soweit für das Abrufgebiet vorhanden | Nur bei konfiguriertem Dienst. Zuerst werden Objekt-IDs ermittelt, danach die Geometrien in begrenzten Blöcken gegen diese Liste geprüft. Das allgemeine Browserformular konfiguriert den historischen Dienst nicht. |

Anbieter, Dienstkennungen, räumliche Abdeckung und Lizenzbelege für die Landesquellen stehen in den [Hessen-](../site/gemeinsam/laender/he.json) und [NRW-Rezepten](../site/gemeinsam/laender/nrw.json). OSM wird als Open Database License 1.0 im Importprotokoll ausgewiesen. Für einen separat bereitgestellten kommunalen Baumdatensatz sind Datumsstand, Abdeckung und Lizenz vor Verwendung festzuhalten.

Der Kölner WFS wird abgefragt, wenn das Abruffenster den Suchraum schneidet. Der Suchraum ist ein großzügiges Rechteck um den Kölner Dom und kann angrenzende Gemeinden umfassen. Abgefragt wird das tatsächliche Geodatenfenster. Rohantworten, Quelle, Lizenz, Abrufzeit und Prüfsummen bleiben im Projekt dokumentiert. Die ausgewählte Baumposition und Quellenkennung gehen bei der Zuweisung ins Szenario ein. Vorhandene Kölner Höhen und Kronenmaße werden als Vorauswahl angeboten; fehlende Maße und Kronenparameter werden beim Kartieren ergänzt. [Amtliches Kataster](literatur/literatur.md#koeln_baumkataster_wfs) · [Kölner Statistisches Jahrbuch](literatur/literatur.md#koeln_statjahrbuch2024_stadtgebiet)

Ein WFS-Trefferzähler wird aus der FeatureCollection oder einer `hits`-Abfrage entnommen. Der Code prüft Mitglieder und Wiederholungen anhand der Antwort und übernimmt die Anfrage-URLs und Dateiprüfsummen in die Herkunft. Dienste ohne Trefferzähler können Daten liefern, deren Vollständigkeit mit der Antwort nicht belegt werden kann. Das gilt auch bei einem technisch erfolgreichen Abruf. [Abrufprüfung](../site/gemeinsam/scripts/wfs_abruf.py) · [Gemeinsame Quellen](../site/gemeinsam/scripts/quellen.py)

| Abrufstatus | Bedeutung für den Projektimport |
| --- | --- |
| `OK` | Abruf der vorgesehenen Abfrage abgeschlossen. Gegebenenfalls davon abweichende Zahl fachlich übernommener Objekte steht im Protokoll. |
| `EMPTY` | Die Quelle hat für die Abfrage keine Objekte geliefert. Daraus folgt keine Aussage über den tatsächlichen Bestand im Gelände. |
| `OUTSIDE_COVERAGE` | Das gesamte Abruffenster liegt außerhalb des vom Kölner WFS gemeldeten Quellgebiets. Die Capabilities und ihre Prüfsumme sind gespeichert. Eine Objektabfrage entfällt. |
| `INCOMPLETE` | Ein Limit, fehlende Antwortteile oder ein Widerspruch sind belegt. Bei einer Pflichtebene wird das Projekt nicht angelegt. |
| `FAILED` | Der Abruf oder die Verarbeitung ist fehlgeschlagen. Bei einer Pflichtebene wird das Projekt nicht angelegt. |
| `UNVERIFIED` | Objekte wurden geliefert, aber die verfügbare Antwort belegt die Vollständigkeit nicht. Der Import zeigt diese Einschränkung an. |
| `NOT_CONFIGURED` | Für die optionale Quelle ist kein Dienst eingerichtet. |
| `NOT_RUN` | Der Import endete, bevor diese Abfrage gestartet wurde. |

Für die Übernahme eines neuen Browserprojekts müssen die Pflichtebenen
`OK`, `EMPTY` oder `UNVERIFIED` melden; für DGM1 gilt gesondert ausschließlich
`OK`. Ein ungeprüfter Vollständigkeitsstatus einer anderen Pflichtebene wird
damit als Einschränkung übernommen, nicht als Vollständigkeitsnachweis.
Der Paketbau und die Erfassungsprüfung müssen ebenfalls erfolgreich sein,
bevor das vorbereitete Projekt registriert und an seinen Zielort übernommen
wird. Ein fehlgeschlagener optionaler DOM1-Abruf verhindert diese Übernahme
bei vollständigem DGM1 nicht; dann fehlt die DOM-gestützte Baumhöhenvorschau.
Die Herkunftsdatei und die gespeicherte Abrufübersicht halten auch die
optionalen Fehler fest. Das betrifft den Projektimport, nicht die Steuerung
einer PALM-Rechnung.

Die Adapter speichern während des Imports die laufende Abfrage als `RUNNING` und jeden abgeschlossenen Ebenenstatus. Der Webserver beendet den Landesabruf nach 180 s ohne Fortschrittsmeldung. Jeder gestartete Verarbeitungsschritt und tatsächlich gelesene HTTP-Antwortblöcke aktualisieren den Fortschritt im Importprotokoll. Ein fortlaufender Abruf hat kein Gesamtzeitlimit. Bei NRW-LoD2 gelten pro Anfrage weiterhin höchstens 10 s für den Verbindungsaufbau und 30 s für einzelne Lese-Wartezeiten. Das Protokoll nennt die angefragte Kachel und die Zahl der gelesenen Bytes. Bei laufender CityGML-Auswertung meldet es die Zahl der gelesenen Gebäude. Der Paketbau nach dem Landesabruf hat eine eigene Frist. [Web-Importer](../web/klimacheck_web/opendata.py) · [Kachelabruf](../site/gemeinsam/scripts/nrw_lod2/nrw_tile_download.py)

Im Importdialog zeigt eine bewegte Kachelreihe den laufenden Auftrag an. Die Textanzeige nennt Quelle und empfangene Menge der letzten HTTP-Antwort. Beim Wechsel zu einer neuen Antwort beginnt deren Zählung neu. Beim anschließenden Paketbau zeigt der Dialog die Bauphase.

Der Importbeleg zeigt pro Ebene Quelle und Abrufgebiet in der Datenablage, ihren Status und die Zahl der übernommenen Objekte. Im Browser zeigt **OpenData-Import** die tatsächlich gerasterten Kernmaße, Abrufstatus und die Fläche mit Standardbelag in der Basis. Ein nach außen eingerastetes Gebiet kann bei ungeraden Seitenmaßen vom eingegebenen Maß abweichen. **Offene Belagszuweisungen** zeigt nur die Freiflächenzellen mit Herkunftscode 3 im ausgewählten Szenario und summiert ihre Fläche. Diese Rasterzellen sind kein Teil der Liste importierter Quellobjekte. Nach Zuweisung eines Belags fällt die Zelle aus der Ansicht heraus und erscheint unter **Herkunft** als **im Szenario festgelegt**. Bestehende Paketwerte behalten ihre Bedeutung. Die spezielle Anzeige ist aus den Szenariomaßnahmen abgeleitet und steht nicht als neuer Code im Standortpaket. [Browser-Importer](../web/klimacheck_web/opendata.py) · [Szenarien](../core/klimacheck_core/szenario.py)

## Grundlage der digitalisierten Maße und Eigenschaften

Eine übernommene OSM-/ALKIS-Geometrie behält ihre Quellenkennung. Ein Quellpolygon kann eine Nutzung darstellen und innerhalb dieser Nutzung mehrere tatsächliche Beläge enthalten. Der gewählte Belag oder die Kronenparameter stammen aus der Szenariozuweisung. Bei frei gezeichneten Flächen ist die Geometrie die gespeicherte Digitalisierung. Quelle und Stand der verwendeten Zeichenvorlage können in der Szenariobeschreibung festgehalten werden. Luftbild, Plan oder Quellengeometrie stehen für die Lage. Eine Schichtfolge, Hydraulik, Dachkonstruktion oder Dämmung erfordert eine eigene fachliche Grundlage.

Flächen ohne konkrete Zuordnung erhalten das im Standortrezept geführte Standardpflaster. Unter befestigten Flächen verwendet der Katalog als Annahme PALMs mittleren Bodentyp. Bei älteren Paketen und CLI-Exporten ohne `gelaende_m.tif` ist das Modellgelände eben. Neue Browserimporte benötigen DGM1. LoD2 liefert Geometrie und Höhe. Das Standardgebäude verwendet den PALM-Typ des Katalogs, wenn kein Gebäudetyp festgelegt ist. Dach- und Wandsätze benötigen eigene gebäudebezogene Materialdefinitionen im Paket. [Katalog](../core/klimacheck_core/materialkatalog_v0_1.json) · [Vertrag für Materialien und Raster](../spec/standortpaket.md)

## Gebäudegrundrisse und Gebäudeteile

Die Landesadapter erfassen Gebäude und Gebäudeteile aus ihren jeweiligen
eigenen Flächen. Untergeordnete `BuildingPart`-Flächen werden nicht noch
einmal als Flächen des Elterngebäudes gelesen. Das bedeutet nicht, dass
alle zweidimensionalen Projektionen untereinander überschneidungsfrei sind.

| Import | Grundriss | Höhe über Grund |
| --- | --- | --- |
| Hessen, INSPIRE-GML | Projektion der eigenen Polygonflächen, Innenringe bleiben Löcher. Sind geeignete höher gelegene Flächen vorhanden, wird deren Projektion verwendet. Die geometrische Einordnung ist heuristisch und bleibt als prüfbedürftig gekennzeichnet. | Vorrangig eigene Angabe `heightAboveGround`, sonst z-Spanne der eigenen Flächen. |
| NRW, CityGML | Eigene `GroundSurface`, ersatzweise projizierte `RoofSurface` mit entsprechendem Prüfhinweis. Innenringe bleiben Löcher. | Vorrangig eigene `measuredHeight`, sonst Differenz zwischen höchstem Dach- und tiefstem Bodenpunkt, sofern beides vorhanden ist. |

Ein Gebäudeteil erbt keine Höhe seines Elterngebäudes. Ohne geeignete
eigene Angabe oder Geometrie bleibt die Höhe fehlend. Der Paketexport
führt solche Objekte in `export_bericht.json` unter `gebaeude_ohne_hoehe`;
er ergänzt keine Ersatzhöhe. Quelle und abgeleiteter Höhenbezug bleiben
in den Importdaten erkennbar. Grundrisse und Höhen vor der Modellierung
an der Ortskenntnis beziehungsweise an geeigneten Referenzen prüfen.
[Hessen-Leser](../site/gemeinsam/scripts/hessen_wfs.py)
· [NRW-Leser](../site/gemeinsam/scripts/nrw_lod2/citygml_import.py)
· [Paketexport](../site/gemeinsam/scripts/standortpaket_exportieren.py).

Beim QGIS-Export bestimmen Materialzuordnung und Katalog die Parameter.
Die Kartierfelder `albedo` und `emissivitaet` in `belag_edit` und
`basis_default`, `deckungsgrad` in `gruen_edit` und `stamm_m` in
`baeume_edit` verändern die Modellwerte nicht. Ausgefüllte Angaben,
einschließlich des Zahlenwerts `0`, stehen in `qualitaetsbericht.json`
unter `ohne_wirkung`. Dieser Zahlenwert ist von einem leeren Feld zu
unterscheiden. Eigene Stoff- oder Vegetationsparameter werden über die
dafür vorgesehenen Materialdefinitionen und Kartierwerkzeuge festgelegt.

## Geländehöhen in Hessen und Nordrhein-Westfalen

Der Hessen-WCS-Probeabruf vom 13.11.2026 ist im Quellenrezept und in Commit `5e59869` dokumentiert. Die Geländeübernahme in den Static Driver wurde für die Steinmühle zuerst auf dem getrennten ENVI-met-Weg geprüft. Der Browser-Patch `693fc03` verwendete noch den OpenData-Standortexport ohne Gelände. [Quellenrezept Hessen](../site/gemeinsam/laender/he.json) · [OpenData-Standortexport](../site/gemeinsam/scripts/standortpaket_exportieren.py)

Der Landesadapter lädt den DGM1-Ausschnitt einschließlich des kartierten Rands. Hessen verwendet die WCS-Coverage `he_dgm1`. In NRW wählt der Adapter mit dem amtlichen Kachelindex je angeschnittener Kachel die jüngste angebotene Datei. Die Höhendaten aus DHHN2016 werden per nächstem Nachbarn auf das EPSG:25832-Modellgitter ausgerichtet. Dateikennungen, Lizenz, Abrufgebiet und SHA-256-Prüfsummen stehen im Abrufbeleg. Der Paketbau prüft die Prüfsumme, Rasterlage und vollständige Abdeckung. Er schreibt `gelaende_m.tif` relativ zum tiefsten Geländepunkt der Paketfläche und hält dessen NHN-Höhe fest. Der Static Driver verschiebt den Nullpunkt auf den tiefsten Punkt der wirklich verwendeten Rechendomäne. `origin_z` enthält die absolute Höhe dieses Punkts, `zt` die relativen Geländehöhen. [Paketvertrag](../spec/standortpaket.md)

Das Kacheljahr in NRW ist der jüngste Eintrag des abgefragten Index je
angeschnittener Kachel, kein einheitliches Aufnahmejahr für das gesamte
Gebiet. Die Rasteraufbereitung erwartet einkanalige 1-m-GeoTIFFs, einen
geeigneten horizontalen Koordinatenbezug und Meter als Höheneinheit.
NoData, der Fehlwert −9999 und nicht abgedeckte Zellen dürfen keine Lücke
im fertigen Raster hinterlassen. Beim anschließenden Paketbau werden
Rasterbytes gegen den gespeicherten SHA-256-Beleg sowie Gitterlage und
Abdeckung erneut geprüft. DOM1 verwendet dieselbe Rasteraufbereitung;
der Paketexport verlangt denselben Höhenbezug wie bei DGM1, bevor er beide
Raster voneinander abzieht.
[Höhenraster-Adapter](../site/gemeinsam/scripts/dgm1.py) ·
[Paketexport](../site/gemeinsam/scripts/standortpaket_exportieren.py).

Bestehende Pakete ohne DGM1 bleiben lesbar. Für bestehende Kommandozeilenrezepte kann `"dgm1": true` in der Standortkonfiguration gesetzt werden. Im Browser werden die absoluten Höhen in der Zellabfrage als **Geländehöhe über NHN** angezeigt.

## Amtliche Bodendaten

Hessen bietet die landesweiten BFD50 des HLNUG als WMS, WFS und Dateidownload an. Die Bodeneinheiten und Bodenhauptgruppen sind regionale Grundlagen. Für Siedlung, Industrie und Verkehr wird eine eigene Darstellung geführt. Die BFD5L-Bodenartendarstellung beruht auf Acker- und Grünlandschätzung. Sie belegt kein gemessenes Profil für einen Schulhof. [HLNUG-Geodienste](literatur/literatur.md#hlnug_geodienste_boden) · [BFD5L, Methode 46](literatur/literatur.md#hlnug_bfd5l_m46). Die BFD50-Dokumentation bezeichnet Profile als idealisiert und die Aussagekraft in Siedlung, Industrie und Verkehr als eingeschränkt; dort geht es um die potenzielle natürliche Bodenausprägung ([BFD50, S. 6](literatur/literatur.md#hlnug_bfd50_bodenkarte)).

Für NRW bietet der Geologische Dienst die landesweite BK50 als WMS und GeoPackage an. Bodenartengruppe des Oberbodens, Bodentyp und hydraulische Kennwerte dürfen nicht gleichgesetzt werden. Eine reproduzierbare Übernahme braucht den Datensatzstand, die Originalattribute und ein Protokoll des Zuschnitts auf das Projektgebiet. Die Produktseite verweist auf den Atom-Feed und das Downloadverzeichnis; dort ist das GeoPackage in EPSG:25832 aufgeführt. Geprüft wurden Produktseite und Verzeichnis, nicht die Attribute der ZIP-Datei. [GD NRW, BK50](literatur/literatur.md#gd_nrw_bk50) · [Downloadverzeichnis](literatur/literatur.md#nrw_isbk50_download).

Für die Übernahme als Zeichenvorlage genügt eine georeferenzierte Ansicht mit Quellenkennzeichnung. Für eine automatische PALM-Vorbelegung müssen die genutzten Attribute, ihre Tiefenbezüge und die Übersetzung auf PALM-Bodentypen für beide Datenmodelle geprüft und dokumentiert werden. Die Bodenpolygone haben eine andere Aussageebene als das 1-m-Modellgitter. Ein Rasterbild ist über die GeoTIFF-Vorlage darstellbar. Ein heruntergeladenes Boden-GeoPackage kann als Vektorreferenz dienen; seine amtlichen Bodenartencodes werden dabei nicht automatisch in PALM-Klassen übersetzt. Fehlende Angaben sowie künstlich überprägte Flächen brauchen einen sichtbaren Status. Der aktuelle Materialkatalog und manuelle Szenariozuweisungen liefern weiterhin die Modellwerte.

## Zeichenvorlagen und Profilkartierung

### GeoPackage im Kartenfenster

Der automatische Import nutzt robuste öffentliche Grunddaten. Kommunale Dienste unterscheiden sich in Formaten, Attributen, Abdeckung und Verfügbarkeit. Projektspezifische Uploads ermöglichen die Verfeinerung des Bestands und halten den automatischen Import auf einen überprüfbaren Quellenumfang begrenzt. Die Webhilfe nennt Dienste, Downloads und Anlaufstellen für Hessen und NRW. [Webanleitung](web/de/anleitung.md#bezugsquellen-für-geodaten)

Beim GeoPackage wählt der Browser nach dem Upload die erste verwendbare
Vektorebene. Der Leser verarbeitet alle räumlichen Ebenen und gruppiert
Flächen, Punkte und Linien getrennt. Er projiziert die Geometrien ins
Modellkoordinatensystem und speichert die auf den Auswertekern zugeschnittenen
Kartierobjekte. Ebenen ohne Koordinatenbezug oder verwendbare Überdeckung
erscheinen im Befund. Die Originaldatei bleibt unverändert am Projekt;
SHA‑256-Prüfsumme, Uploadzeit und Quelle sowie gegebenenfalls Datenstand und
Lizenz stehen im Herkunftsbeleg. Bei erneutem Upload identischer Dateibytes
bleibt der zuerst gespeicherte Vorlagenstand samt Herkunft bestehen.
GeoTIFFs bleiben eigenständige Zeichenvorlagen. Deren Beleg nennt unter
anderem Originalnamen, Prüfsumme, Uploadzeit, Bemerkung und Rasterbezug;
er erzeugt keine Materialzuweisung.
[Vektorvorlagen](../web/klimacheck_web/vektorvorlagen.py) ·
[Rasterdarstellung](../web/klimacheck_web/plan.py).

- **Nachkartieren.** Baumstandorte und Flächen aus einer frei benannten Ebene anzeigen und auswählen. Auswahlgeometrie und Quellenkennung ins Szenario übernehmen. Fehlende Modellparameter können bei der Auswahl ergänzt werden. Ein Streuobstpolygon dient als Flächenreferenz. Einzelbäume brauchen jeweils eine Position.
- **Vorhandene Zuweisungen übernehmen.** Bekannte Katalogoberflächen und gültige PALM-Bodencodes sowie die unten genannten Baumparameter werden bei der Auswahl in die Kartierfelder übernommen. Paketgebundene Materialcodes werden nicht automatisch einer gleich nummerierten Katalogoberfläche zugeordnet. Die Szenariozuweisung entsteht nach dem Bestätigen durch die Nutzerin. Kommunale Feldwerte bleiben in der Originaldatei erhalten.

| GeoPackage-Attribut | Tatsächliche Vorbelegung |
| --- | --- |
| `boden_code`, optional `boden_ref` | Nur eine bekannte Oberfläche des Systemkatalogs. Eine vorhandene Referenz muss `katalog:boden:<Code>` entsprechen; eine fremde oder paketgebundene Referenz wird nicht als Katalogmaterial übernommen. |
| `boden_typ` | PALM-Bodentyp 1–6 oder ausdrücklich 0 für die Materialvorgabe; unabhängig von einer verwendbaren Materialzuordnung. Eine ungültige Zuordnung wird als Hinweis ausgewiesen, nicht stillschweigend ersetzt. |
| `hoehe_m`, `kronenansatz_m`, `kronenradius_m` | Die entsprechend benannten Baummaße in Metern. |
| `krone_m`, ersatzweise `kronendurchmesser_m` | Kronendurchmesser in Metern. |
| `art`, ersatzweise `baumart` oder `botanischer_name` | Bezeichnung für die nachfolgende Baumart-/Gattungsauswahl. |
| `dichteklasse` | Die vorhandenen Klassen `licht`, `mittel` oder `dicht` für das Kronenmodell. |

Die Attributnamen werden ohne Unterschied der Groß-/Kleinschreibung gelesen.
Dieser Vorlagenleser übernimmt keinen Stammdurchmesser und keinen LAI aus
beliebigen GeoPackage-Spalten. Das ist von den ausdrücklich ausgewerteten
Attributen des kommunalen Baumkatasters zu unterscheiden. Ein Materialcode,
der im Quellprojekt gültig war, begründet keine passende Definition im
Systemkatalog des Zielprojekts.

Das Modellpaket enthält den angewendeten Auswertekern als `modell.nc`, das Szenario, das Basispaket und die verfügbaren Ursprungsdateien des eigenen Projekts. Das NetCDF-Modell hält die Katalogdefinitionen mit fest. Für getrennte Basisprojekte gelten die Zugriffsrechte auf deren Ursprungsdateien. `PRUEFSUMMEN.sha256` enthält die SHA‑256-Summe der tatsächlich archivierten Bytes jeder Datei. Der Download liefert zusätzlich die SHA‑256-Summe des ZIP im HTTP-Header. [Standortpaketvertrag](../spec/standortpaket.md) · [Modellpaketexport](../web/klimacheck_web/lieferung.py)

Die Paket-JSONs können dabei die vorhandene Herkunftsaufbereitung durchlaufen;
das Archiv verspricht keine pauschale Bytegleichheit aller Paketdateien mit
der lokalen Basis. Originale GeoPackage-Vorlagen werden unverändert mit ihrer
Prüfsumme übernommen. Eine nicht mehr zum Basispaket, Katalog oder Maßnahmenstand
passende Kartierungsbestätigung wird nicht als gültige Bestätigung exportiert.

### Kartierter Ist-Zustand

Das Modellbau-Tutorial zeigt die Schritte vom Import bis zum ZIP-Export am Beispiel eines Baumpunkts. [Modellbau](web/de/anleitung.md#modellbau)

Die **Importbasis** ist das unter `ist` geführte geschützte Ausgangsszenario. Die automatischen Klassen und der Standardbelag bleiben über die Herkunftskarte unterscheidbar. Bei der Erstkartierung liegen Geometrie, aufgelöste Modellwerte und Zuweisung beim ausgewählten Objekt. Das ALKIS-Nutzungsattribut beschreibt dabei die Nutzung. Die ausgewählte Oberfläche beschreibt das modellierte Material. Eine reine Belagszuweisung schützt Gebäude, 3D-Vegetation und vorhandene hydraulische Bodenschichten. Bei einer ausdrücklichen Bodenprofil-Zuweisung werden die hydraulischen Werte der betroffenen Landzellen durch die PALM-Klasse ersetzt.

Mit **Als Ist-Zustand bestätigen** akzeptiert die kartierende Person den gewählten Modellstand einschließlich der sichtbar ausgewiesenen Standardbeläge. Der Szenarioname und die bestehende Zuordnung früherer Läufe bleiben erhalten. Datum und SHA‑256 über Basispaket, Materialkatalog und Maßnahmen werden gespeichert. Eine spätere Änderung der Kartierung erfordert eine neue Bestätigung. Beim Kopieren werden die Maßnahmen übernommen. Der ZIP-Export führt eine zum Modellstand passende Bestätigung in `szenario.json` mit.

Kölner Baumpunkte liefern Position, Gattung sowie je nach Objekt Höhe, Kronen- und Stammdurchmesser. Bei dokumentierten Maßen bleiben WFS-Original und Quellenkennung verfügbar. Für die PALM-Repräsentation haben übernommene oder eingegebene Maße Vorrang. Offene Werte folgen der KlimaCheck-Bibliothek und dann `palm_csd`. Für Gattungen ohne Treffer stehen eine bewusst ausgewählte Ersatzgattung, **Default** und das parametrisierte **Kronenmodell** zur Wahl. Bäume ohne Quellpunkt lassen sich separat über den Kronenkreis kartieren. [Webanleitung](web/de/anleitung.md#standort-aus-offenen-daten-anlegen)

### Baumhöhe aus dem Kronenkreis

Bei einem neuen OpenData-Projekt lädt KlimaCheck das Oberflächenmodell DOM1 zusätzlich zum Geländemodell DGM1. Beide amtlichen Raster liegen in Metern über NHN (DHHN2016). Der Standortbau richtet sie auf dasselbe 1-m-Raster aus und speichert DOM1 minus DGM1 in `dom_objekthoehe_m.tif`. LoD2-Gebäudegrundrisse werden beim Paketbau einschließlich eines als Annahme gewählten 1-m-Saums ausgeblendet. Der Saum reduziert den Einfluss leicht versetzter Dachkanten. Die Herkunft enthält Abrufbelege, Kacheljahre soweit im Dateinamen verfügbar und Prüfsummen. [Hessische DOM1-Produktinformation](literatur/literatur.md#hvbg_oberflaechenmodelle) · [Hessischer WCS](literatur/literatur.md#hvbg_wcs_qgis) · [NRW-Kacheln](literatur/literatur.md#nrw_dom1)

Wähle im bearbeitbaren Szenario **Modellbau → PALM-Baum aus DOM kartieren**. Ziehe vom Stamm zum Kronenrand, bei Bedarf mit Luftbild. Der Kreis muss vollständig im Auswertekern liegen; die Stammposition darf nicht auf einem Gebäude liegen. Die Vorschau prüft die Rasterdatei gegen ihre gespeicherte Prüfsumme. Die eingezeichnete Lage ordnet die Rasterhöhen dem Baum zu. Der Kronendurchmesser folgt dem gezogenen Kreis. Als Höhe dient das 95. Perzentil der auswertbaren Pixelzentren im Kreis auf Freiflächen. Die angenommenen Schwellen von 2 m Objekthöhe und 3 m² beitragender Pixeloberfläche begrenzen den Einfluss des Bodens und einzelner Ausreißer. Gebäude aus dem aktuellen Szenario werden bei der Vorschau ebenfalls ausgeschlossen. Benachbarte Kronen, andere hohe Objekte und unterschiedliche Aufnahmezeitpunkte können die Schätzung beeinflussen. Gattung und bei Bedarf LAI wählt die kartierende Person.

Erst **PALM-Baum übernehmen** speichert den Baum als Szenariomaßnahme. Kreisradius, geschätzte Höhe, beitragende Fläche, Verfahren und Rasterprüfsumme werden mitgespeichert. Fehlt DOM1 oder konnte der Abruf nicht vollständig abgeschlossen werden, bleibt das Projekt mit DGM1 verwendbar. Für bestehende Pakete ohne DOM1 ist der Kronenkreis nach einem neuen OpenData-Import verfügbar. Die Pipeline wurde mit synthetischen Raster- und Abrufantworten geprüft. Die Live-Abnahme der DOM1-Dienste steht aus.

### Bodenprofile

**PALM-Standardtypen beim Zeichnen.** Kreis, gezeichnete Fläche und übernommenes Quellpolygon können im Szenario Oberflächenmaterial und Unterboden unabhängig festlegen. `boden_typ` speichert die PALM-Kennung 1–6 oder `0` für die Materialvorgabe. Die Typen stammen aus `soil_type_name` in `land_surface_model_mod.f90` des eingebundenen PALM-Quellstands `d0c15822`. Der Static Driver erhält `soil_type` mit `lod = 1`, also dieselbe hydraulische Klasse über die ganze Bodensäule der jeweiligen Zelle. Die ausdrückliche Typwahl ersetzt hydraulische `soil_pars` eines Paketsatzes für die betroffenen Zellen. Die Schichten des befestigten Belags in `pavement_subsurface_pars` bleiben erhalten. Gebäude und Wasser sind von reinen Bodenzuweisungen ausgenommen. Eine spätere Erweiterung kann geprüfte Vorlagen mit wechselnden Bodentypen oder eigenen Schichtwerten anbieten. Für Gebäude bleiben Gebäudetyp, Fassade und Dach eigene Entscheidungen. [Bodensätze und Gebäudesätze](../spec/standortpaket.md) · [Zuordnung im Static Driver](../core/klimacheck_core/palm_treiber.py)

Die Ansicht **Bodenprofile** legt die Typfarbe über die Oberfläche. Bei ausreichend großen Rasterzellen erscheint die PALM-Typnummer. Ein kleines dunkles Quadrat kennzeichnet eine ausdrückliche Szenariozuweisung, auch wenn sie denselben Typ wie die Materialvorgabe hat. Für Paketsätze bezeichnet die Nummer die zugrunde liegende PALM-Klasse. Eigene hydraulische Schichtwerte können diese Vorgabe ergänzen.

**Eigenschaften und Anfangszustand.** Der räumlich zugewiesene Schichtaufbau beschreibt die Eigenschaften von Belag und Untergrund. Starttemperatur und Startfeuchte sind getrennte Größen. Der Expertenmodus kann dafür bereits Werte für acht PALM-Schichten je Fall speichern. Eine räumlich wechselnde Initialisierung ist eine eigene Erweiterung mit passendem Nachweis im Dynamic Driver oder in PALM. Sie sollte im ersten Profil-Editor nicht stillschweigend mit der Bodenzuweisung verbunden werden. [PALM-Parameter](../core/klimacheck_core/palm_parameter.py)

## Dokumentierte Live-Abrufe vom 4. und 5. Dezember 2026

Beide Abrufversuche wurden am 05.12.2026 mit der Arbeitsfassung auf Basis von `fa12c05` gestartet. Die Umgebung konnte die öffentlichen Dienste nicht auflösen. Aus diesem Versuch ergibt sich kein verifiziertes Live-Paket. Die Statusaufnahme zeigte für beide Gebiete die erwartete Sperre nach Pflichtfehlern. In einem offenen Netz denselben Browserimport mit einer neuen Projektkennung je Gebiet wiederholen und je Ebene Abrufgebiet, Status und Objektzahl aus dem Projektbeleg festhalten.

| Prüfgebiet, Auswertekern | WGS84-Mittelpunkt | LoD2 | OSM | ALKIS | Kommunales Kataster |
| --- | --- | --- | --- | --- | --- |
| Steinmühle, Hessen, 100 × 80 m | 50,770526° N, 8,757669° E | DNS, `FAILED` | DNS, `FAILED` | DNS, `FAILED` | Kein Dienst im Adapter |
| Heliosschule, NRW, 100 × 80 m | 50,948961° N, 6,912488° E | DNS, `FAILED` | DNS, `FAILED` | DNS, `FAILED` | `NOT_CONFIGURED` im Standard-Webimport |

Der Projektleiter prüfte am 05.12.2026 den Hessen-Import im Browser der isolierten Testinstanz auf `hal2` mit derselben Arbeitsfassung. Der Abrufbeleg des Projekts `od_steinmuehle` (04.12.2026, 23:18 UTC) dokumentiert das Fenster `482762, 5624185, 483062, 5624485` in EPSG:25832. LoD2 (`OK`, 65 Gebäude), OSM (`OK`, 66 Objekte) und ALKIS (`OK`, 40 Flächen) wurden übernommen. Der Browser zeigte den Kern von 100 × 80 m und 5.813 m² Standardbelag. Der Projektleiter bestätigte danach die Rückkehr zur Kernkarte und die neue Ansicht für offene Belagszuweisungen. Zum damaligen Prüfstand standen der vollständige Zuweisungstest im Browser und der NRW-Live-Import aus. Spätere NRW- und Zuordnungsnachweise folgen unten; eine neue gemeinsame Browserabnahme ist damit nicht belegt.

Der anschließende Browserimport `helios` auf `hal2` brach am 05.12.2026 beim NRW-LoD2-Schritt nach 600 s ab. Der Kern von 100 × 100 m am eingegebenen Mittelpunkt 50,934207° N, 6,920303° E benötigt mit kartiertem Rand die Kacheln `LoD2_32_353_5644_1_NW.gml` und `LoD2_32_354_5644_1_NW.gml`. Dem alten Protokoll lässt sich entnehmen, dass der LoD2-Schritt noch nicht abgeschlossen war. Die konkret betroffene Kachel und der Unterschied zwischen Übertragung und Verarbeitung bleiben aus diesem Versuch offen.

Ein späterer NRW-Browserimport `helios` mit Stillstandsüberwachung war ohne den DGM1-Patch erfolgreich. Der Abrufbeleg vom 05.12.2026, 00:15 UTC, dokumentiert ein Abrufgebiet `353170, 5644434, 353470, 5644734` in EPSG:25832. Der Kern misst 100 × 80 m. Übernommen wurden 169 LoD2-Gebäude, 39 OSM-Objekte und 41 ALKIS-Flächen. Zu diesem Zeitpunkt waren die DGM1-Wege mit simulierten amtlichen Antworten geprüft. Die nachfolgenden NRW-Importe belegen auch den Abruf von DGM1.

Der amtliche Kölner WFS kam nach diesem Test hinzu. Seitenabruf, Speicherung der Referenzpunkte, Herkunft und die Behandlung einer abgebrochenen optionalen Anfrage wurden mit Testantworten geprüft. Der Live-Abruf `helios2` vom 05.12.2026 um 01:02 UTC auf Basis `fa12c05` mit Arbeitsänderungen erreichte den WFS `ms:baumkataster`. Die Quelle lieferte null Treffer. Der Mittelpunkt lag bei 50,770530° N, 6,912484° E. Die gesamte Abfrage lag südlich der in den Capabilities angegebenen Grenze von 50,830435° N. Der Adapter weist solche Fälle jetzt als **Außerhalb des Quellgebiets** aus. DGM1 war bei diesem Import erfolgreich und das 100 × 100 m große Projektpaket enthielt das Geländeraster mit NHN-Bezug.

Der Live-Abruf `helios3` vom 05.12.2026 um 08:47 UTC auf Basis `fa12c05` mit Arbeitsänderungen übernahm DGM1, 129 LoD2-Gebäude, 112 OSM-Objekte, 49 ALKIS-Flächen und 38 Kölner Baumpunkte. Im Auswertekern von 100 × 100 m liegen zwei dieser Baumpunkte. Für `baumkataster.55193` lieferte der WFS 7 m Höhe, 5 m Kronendurchmesser und 40 cm Stammdurchmesser. In einer temporären Kopie desselben Pakets wurden diese Maße als PALM-Baum übernommen, eine ALKIS-Fläche und ein Bodenprofil aus einer auf den Kern zugeschnittenen GeoPackage-Vorlage zugewiesen sowie der Ist-Zustand bestätigt. Die ALKIS-Belagszuweisung betraf 2.981 Freiflächenzellen und übersprang 4.103 Gebäudezellen. Höhen, 3D-Vegetation und wirksame Bodentypen blieben bei dieser Zuweisung gleich. Die anschließende Boden- und Baumzuweisung ging in den NetCDF-Static-Driver ein. Für alle 37 Dateien im Modell-ZIP wurden die SHA‑256-Summen geprüft. Der gemeinsame Browsertest sowie die Live-Abnahme des hessischen DGM1-Imports stehen aus.

Komponententests mit simulierter Zeit belegen, dass die Stillstandsüberwachung Aktivitäten jenseits der Stillstandsfrist weiterlaufen lässt und einen inaktiven Prozess beendet. Im Downloader-Test wurde eine Kachel nach simulierten 601 s mit Bytefortschritt übernommen. Die Bodenprofil-Ansicht ist für Vorgaben, Szenariozuweisungen, Gebäude, Wasser und das Einblenden der Typnummern im Zoom geprüft.

Nach erfolgreichem Import unter **OpenData-Import** die gerasterten Kernmaße und Ebenenstatus kontrollieren. In einem bearbeitbaren Szenario **Offene Belagszuweisungen anzeigen** und einer orangefarbenen Zelle einen Belag zuweisen. Die Zelle soll aus dieser Ansicht verschwinden und unter **Herkunft** als **im Szenario festgelegt** erscheinen. Nach Rückgängig soll sie wieder als offen sichtbar sein. Im Ist muss die ursprüngliche Herkunft erhalten bleiben. Ein lokaler Headless-Chrome-Start scheiterte mit `setsockopt: Operation not permitted`. Die Anzeige und die Herkunftsauswertung werden hier durch JavaScript- und Python-Komponententests abgedeckt. [Browseranleitung](web/de/anleitung.md#standort-aus-offenen-daten-anlegen)

Am 05.12.2026 baute die Arbeitsfassung auf Basis von `fa12c05` in einer temporären Ablage das Standortpaket und die Static Driver für Basis und Szenario aus dem archivierten Steinmühle-GeoPackage. Der angeforderte Kern von 101 × 81 m rasterte zu 102 × 82 m ein. Die Basis hatte 6.490 m² mit Standardbelag. Die Probeänderung belegte genau eine dieser Zellen. Beide Static Driver ließen sich als NetCDF lesen. Der Test prüft Paketbau und Nachkartierung mit vorhandenen Quelldaten.

In einer separaten Kopie des live importierten Steinmühle-Pakets schrieb dieselbe Arbeitsfassung am 05.12.2026 den PALM-Bodentyp 6 für eine Standardbelagzelle als `soil_type` mit `lod = 1` in den NetCDF-Static-Driver. Oberflächenmaterial und Herkunft blieben gleich. Rückgängig entfernte die Szenariozuweisung.


## Gesamtabgleich und verbleibende Nachweise (31.12.2026)

Der beschreibende Abgleich dieses Berichts ist für den vorhandenen Funktionsumfang
auf Basis `b5f4d0e` plus Arbeitsstand abgeschlossen. Geprüft wurden Web-Importer,
Landesadapter, Gebäude- und Rasterleser, Paketexport, GeoPackage-Vorlagen,
Szenariozuweisung, DOM-Vorschau und Modellpaket. Die zugehörigen Bedienhinweise
stehen in Anleitung 4; der lokale Handbuchentwurf übernimmt die Trennung von
Quellenumfang, Modellzuweisung und Nachweis. Wiederholbare Prüfaufrufe und ihre
Grenzen stehen in [Werkzeuge, Abschnitt 15](werkzeuge.md#15-hilfeabschnitte-8-bis-13-und-opendata-prüfen).

Die amtlichen Bodendaten wurden anhand der oben verlinkten Originalseiten
und der BFD50-/BFD5L-Methodenbeschreibung eingeordnet. Ein automatischer Import
von Bodenprofilen oder eine Übersetzung amtlicher Klassen auf PALM ist weiterhin
nicht implementiert. Die Prüfung der Informationsseiten ist kein Datenabruf
für ein Projekt und kein Nachweis passender Bodenwerte am Standort.

Die Live-Befunde im vorigen Abschnitt bleiben historische Berichte mit Datum
und damaligem Quellstand. Ihre Zahlen wurden in diesem Abgleich nicht aus
produktiven Daten neu berechnet. Offen bleiben die dort bezeichneten gemeinsamen
Browserprüfungen, die Live-Abnahme von DOM1 und des hessischen DGM1-Wegs sowie
eine aktuelle Ende-zu-Ende-Abnahme beider Länder. Komponentenprüfungen mit
synthetischen Antworten ersetzen diese Nachweise nicht.
