# CHANGELOG

Eine Versionsnummer für das ganze Repository; die Weboberfläche trägt dieselbe
(`web/klimacheck_web/version.py`, `VERSION`). Vorgänger ist KlimaCheck v0.8 (eingefroren in `legacy/`,
git-Tag `v0.8-frozen`). Einzelheiten stehen im git-Verlauf; was offen ist, im
[Arbeitsstand](STATE.md).


<a id="03--in-entwicklung"></a>

## 0.3.0-rc – 01.01.2027

Änderungen vom 01.01.2027:

- Aktuellen Stand formal als 0.3 RC (`0.3.0-rc`) kennzeichnen; Programm,
  Oberfläche, Anleitung, Zitiermetadaten und Handbücher gemeinsam nachführen.

- PDF-Satz der Handbücher nachführen: umbrechbare Kennungen und URLs,
  seitenübergreifende Darstellung langer Tabellenzellen sowie eigenes Titelblatt
  mit bestehendem KlimaCheck-Logo. Neue echte PDF-Satzprobe; tatsächlicher Bau-
  und Prüfstand in STATE.md.

- Projektkopie als ZIP herunterladen und auf einem anderen KlimaCheck-Server als
  eigenes Projekt mit eigenem Basismodell und allen Szenarien einladen. Kein
  Abgleich vorhandener Domains, keine Simulationsergebnisse; Oberfläche und
  Anleitung in Deutsch und Englisch. Nachweis und Grenzen stehen in STATE.md.

- Wiederaufnahme zuvor aktiver LES-Läufe nach einem Rechnerneustart über die
  bestehende Warteschlange ergänzt: dauerhafte Sicherungsbelege, Bootkennung,
  getrennte Aufbewahrung unvollständiger Folgezyklen und Wiederaufnahme der
  Nachbearbeitung nach PALM-Rechenende. Ein getrennter kleiner PALM-Test für
  Port 8011 bestand auf hal2 mit echtem PALM: Fortsetzung ab 80 bis 120
  Modellsekunden nach simuliertem Bootwechsel und hartem Testprozessabbruch.
  Ein physischer Stromausfall wurde nicht geprüft. Umfang und Grenzen:
  [Arbeitsstand](STATE.md#palm-wiederanlauf-im-getrennten-kurztest-bestanden-01012027).
- Vollständigen Falltransfer per `scp -rp` einschließlich Simulationsrezepten,
  Eingaben, Ausgaben, Projektzuordnung und getrennt liegenden Datenbeständen in
  Adminwerkzeugen und Adminhilfe auf Deutsch und Englisch dokumentiert.

Änderungen vom 31.12.2026:

- Ein undurchlässiges Schattendach lässt sich als Szenariomaßnahme zeichnen,
  speichern und entfernen. Belag und Luftraum darunter bleiben erhalten.
  Paket-/Domain-/GeoPackage-Export und PALM-3D-Eingaben enthalten die
  Dachgeometrie und den gewählten Dachaufbau. Rasterabbildung und
  PALM-Brückenvorgaben stehen im Bauprotokoll; Hilfe und Methodenhinweise
  sind in Deutsch und Englisch ergänzt. Nachweise und Grenzen stehen in STATE.md.

- `README.md` nennt beim LES-Fallbau in Deutsch und Englisch jetzt drei
  korrigierte PALM-Quelldateien passend zum implementierten Stand.

- Der Vergleichstest prüft nach Freigabe die Dämpfung des **Startwinds**
  in Deutsch und Englisch einschließlich Vergleichsbericht. Die Hilfe
  hebt die bestehende Kopplung an den maximal verkleinerten Puffer hervor;
  laufender Randantrieb und Rechenregeln bleiben unverändert. Ein weiterer
  Test prüft die Gleichheit von „Maximal verkleinert · 1“ und „gleichmäßig,
  Faktor 1“ in Kennung, Parameteranzeige und Ergebnisangabe.

- Die verbleibende Hilfe zu Rechenarten, Antrieb, Initialisierung, Gitter,
  Laufsteuerung, Ergebnissen, Schnitten, Export und Problemlösung ist in
  Deutsch und Englisch gegen die vorhandenen Wege abgeglichen. RANS-Dauer,
  Bodenquellenwahl, drei PALM-Quellkopien, voller Exportumfang und Log-Download
  sind präzisiert. Der OpenData-Bericht trennt amtliche Bodenkarten von
  PALM-Zuordnungen und historische Live-Berichte von aktuellen Nachweisen.
  Das lokale Handbuchkonzept wird parallel fortgeschrieben; ein Handbuchbau
  ist damit nicht eingeführt.

- Die Hilfe zur Fallvorbereitung trennt gespeicherte Rezeptvorgaben von
  erst beim Bau erzeugten PALM-Eingabewerten. Standardfallwahl,
  Ausgabeabstände und Expertenfreigabe sind in Deutsch und Englisch
  präzisiert. Die automatische Löserwahl heißt „nach Prozesszahl“;
  Rechenregel und Grenzwerte bleiben erhalten. Ein API-Test prüft
  Speichern, Eingabebau und Neuladen bei unveränderter Rezeptdatei.
- Eigene Wetterreihen mit fehlender Zuordnung lassen sich auswählen, um
  Standort und Stationslage zu ergänzen. Das Fallformular speichert sie
  nach erfolgter Zuordnung; übrige Eingaben bleiben beim Neuladen erhalten.
  Gespeicherte Stationskoordinaten sind sichtbar. Die Hilfe unterscheidet
  den Einsatz einer Umgebungsstation als Antrieb von einer örtlichen
  Vergleichsmessung zur Validierung; der bestehende Zellvergleich bleibt.
- Wetterhilfe und Vorschau unterscheiden gespeicherte Reihenwerte in MEZ
  von Ortszeit und Mindestwind des Falls. CSV-Pflichtwerte, Drucklücken,
  Kalender und Windrichtungen sind in Deutsch und Englisch präzisiert.
  Ein Speichertest prüft Vorschau und Originaldateien nach einem Fallbau
  mit angehobenem Wind und erneutem Laden; Rechenregeln bleiben erhalten.
- Die allgemeinen Standorthinweise erläutern Materialfarben, gespeicherte
  Bodenklassen, Belagwechsel und die verfügbare Umgebungsübersicht genauer.
  Die Bodenlegende nennt ausdrücklich gesetzte Bodentypen einschließlich
  solcher aus dem Standortpaket. Deutsch und Englisch sind abgeglichen;
  ein Paket-/Szenariorundlauf prüft die Speicherung bis zu den PALM-Feldern.
  Zuordnungen, Rechenwerte und Darstellungsregeln bleiben unverändert.
- Die Hilfe zu Kartierung, Luftbild, Planvorlagen und Schatten ist in Deutsch
  und Englisch gegen die vorhandenen Bedienwege abgeglichen. Gemeinsame
  Planablage, Rechte, Überdeckungsstichprobe sowie abgeleitete Sonnenwerte
  sind präzisiert. Tests ergänzen das erneute Laden einer Kartierung,
  Planumprojektion und die Sonnenstundensumme. Rechenwege und Werte bleiben
  unverändert; der Material-/Pufferabschluss ist dem vorhandenen Commit zugeordnet.
- Die Pufferkarten zeigen je einen Erklärungssatz; vollständige Texte und
  stufenabhängige Testhinweise öffnen sich über den vorhandenen i-Knopf.
  Risiken, Maße, gewählte Faktoren und Rechenwerte bleiben erhalten.
- Materialerklärungen unterscheiden Oberflächenwasserverdunstung, Feuchte-
  vorbelegung und eigene Rezeptwerte sowie Kennwerte und tatsächliche
  Temperaturwirkung. Deutsch, Englisch und Rückfalltexte sind abgeglichen;
  numerische Materialwerte und Berechnung bleiben unverändert.
- Der eingebettete Simulationsassistent verwendet die zentrale Sprachwahl im
  Seitenkopf. Reguläre Knöpfe, Auswahllisten und Sprachwahl teilen dieselben
  Grundstile. Die Kopfzeile ordnet Hilfe, Verwaltung und Zugang sowie
  Arbeitsaktionen und Anzeigeeinstellungen in beschriftete Gruppen.
  Struktur- und Komponentenprüfungen sichern vorhandene Aktionen und den
  Sprachwechsel mit erhaltenen Eingaben; die Browser-Sichtprüfung bleibt offen.
- Die Gebäudehilfe unterscheidet Bibliothek und Modellzuweisung, Wasser und
  Bodenaufbauten, über Kanten verbundene Gruppen sowie erhaltene Dachbegrünung
  und Dachbäume beim Aufstocken. Gitteranker und Gebäudetypen sind präzisiert,
  Deutsch, Englisch und Themen-/Werkzeughinweise abgeglichen. Zusätzliche Tests
  prüfen gespeicherte Wasserzuweisung, Zellnachbarschaft und erhaltenes Dachgrün.
  Rechenlogik, Werte und Zugriffsregeln bleiben unverändert.
- Die Vegetationshilfe trennt Baumdarstellungen von Bedienungsstufen und
  benennt die tatsächlich erzeugten Blatt- und Astflächen. Heckenänderungen,
  unvollständige Parameterbäume und ergänzte PALM-Baumwerte sind präzisiert.
  Deutsch, Englisch, Feld-/Themenhilfe, Grafiktitel und Paketvertrag sind
  abgeglichen. Zwei neue Tests prüfen Astflächen und die Überlagerung gemischter
  Darstellungen; Rechenlogik, Werte und Werkzeugfreigaben bleiben unverändert.
- Das Szenarienkapitel unterscheidet Kopierstand und gemeinsame Modellbasis,
  Sichtbarkeit, Bearbeiten und Rechnen sowie die höchste erlaubte Stufe und
  die gewählte Ansicht. Ist-Bearbeitung, Import, Versionen, Höchstwerte und
  Gitteranker sind präzisiert, Deutsch und Englisch abgeglichen. Der
  Ist-Hinweis verspricht keine pauschale Übernahme späterer Vorlagenänderungen.
  Ein neuer Test prüft gespeicherte Kopien nach Vorlagenänderung und erneutem
  Öffnen des Speichers. Speicher-, Rechte- und Rechenlogik bleiben unverändert.
- Die Einstiegshilfe beschreibt die tatsächlich verfügbaren i-Knöpfe und
  Knopfnamen je Stufe, Baumnamen nach Oberflächensprache sowie Experten- und
  Diagnosefreigaben. Kartenzeiger, Fensterzustand und Spaltenbreiten sind
  präzisiert. Deutsch, Englisch und drei Stufenhinweise einschließlich
  Feldhilfe sind abgeglichen. Ein zusätzlicher Komponententest prüft die
  Baumbeschriftungen und erhält eigene Vorlagennamen. Bedienung und Rechnung
  bleiben unverändert; der künftige Handbuchbau wird dadurch nicht eingeführt.
- Kurzanleitung und Anleitung unterscheiden in Deutsch und Englisch die
  Ideenanlage und den Rechenstart je Stufe, benennen Sichtbarkeit und
  RANS-Expertenfreigabe genauer und begrenzen den Einschwingrichtwert.
  Zwei Oberflächenhinweise zur Sichtbarkeit sind berichtigt; die englische
  LES-Methode nennt die tatsächlichen Pufferkarten. Ein neuer Test prüft
  gespeicherte Freigabe und Rücknahme mit echten Endpunkten. Vorhandene
  API-Prüfungen verwenden die bereits geprüfte getaktete Testhilfe bei
  gleicher Frist und unveränderten Zusicherungen. Rechenwege und
  Zugriffsregeln bleiben unverändert.
- LES-Methode und Bedienhinweise trennen heutige Puffer- und Startwindvorgaben
  von historischen Versuchen. Alte Laufzeitprognose, RANS-Ausschluss und
  damalige Aufgaben sind eingeordnet; der Puffervergleich benennt seine
  unveränderten Zahlen als mittlere absolute Zellabweichungen. Deutsch,
  Englisch und Parameterhilfe sind abgeglichen. Die Beschriftung nennt
  Startwind statt Randwind; Rechnung und Fallvorgaben bleiben unverändert.
- Der Grundlagenabgleich trennt Schulstation und DWD-Quelle und präzisiert
  beide Zweige der PALM-Stammabbildung. LES-Methode und Gegenfassung
  unterscheiden Falldruck, Zeitbezug, Strahlungswahl, Rasterecke und die
  aktuellen Patches. Der Hilfetext zur Fassadenbegrünung nennt die
  tatsächlich wirksame Zuordnung mit Blattflächenindex 2 oder 4; der
  Dokumentationstest ist daran angeglichen. Die Rechnung ist unverändert.
- Installationsleitfaden und Analysebericht sind gegen die tatsächlichen
  Rollen-, Compiler-, Wiederholungs-, Umzugs- und Betriebsabläufe abgeglichen.
  Archivumfang und Grenzen des manuellen Datenumzugs sind präzisiert und
  mit temporären Dateien geprüft; die englischen Leitfadenabschnitte sind
  nachgeführt. Installations- und Betriebslogik bleiben unverändert.
- GeoPackage-Vorlagen sind hinsichtlich Katalogreferenzen, getrennter
  Bodenklasse, Baumfeldern und wiederholtem Upload präzisiert, in Deutsch
  und Englisch abgeglichen und getestet. Der Modellpaket-Nachweis umfasst
  auch eine nach Katalogänderung nicht mehr gültige Kartierungsbestätigung;
  die Zuordnungs- und Rechenlogik bleibt unverändert.
- Der isolierte Neuinstallationsablauf bis zu Projekt, Leitung, Mitglied und
  eigenen Szenarien ist mit echten Endpunkten und Threads nachgewiesen.
  Eine getaktete Testhilfe behält die bisherige Fünf-Sekunden-Frist bei;
  Gegenproben prüfen Threadwechsel und tatsächlichen Abbruch. Die veraltete
  Meldung zum Zugangsmodell nennt nun die unverändert geschriebene Version 3.
- Die Installation fragt wichtige Parameter mit geladenen Vorgaben ab,
  im Assistenten vor dem Plan und im klassischen Dialog nun auch für
  Einzelrechner. Der Datenordner bleibt frei wählbar; die bisherige Vorgabe
  ist ~/klimacheck_daten. Freie Pfade, Speicherung und erneute Nutzung sind
  mit künstlichen Installationen geprüft. Der anschließend ergänzte
  Neuinstallationsnachweis mit echten Threads ist oben getrennt beschrieben.
- Der Standortvertrag ordnet Kopfdaten und Rasterprüfung ihren tatsächlichen
  Lesern zu und beschreibt Speicherung und Entfernen optionaler Felder.
  Der OpenData-Bericht präzisiert bestehende Abschlusskriterien, optionale
  DOM-Ausfälle und die Höhenrasterprüfung; vier neue Tests ergänzen den
  Nachweis. Eingabe- und Rechenlogik bleiben unverändert.
- Der Kronenvolumenvertrag unterscheidet NoData-Kennung, fachliche
  Volumenprüfung und die PALM-Schichten über lokalem Gelände beziehungsweise
  Gebäuden. Zusätzliche Tests prüfen auch zulässige Volumen oberhalb eines
  Gebäudes; Rechenwege und Eingabedaten bleiben unverändert.
- Der Standortvertrag präzisiert Höhen und Grundrisse aus Hessen und NRW,
  OSM-Flächenregeln, wirkungslose QGIS-Kartierfelder und die getrennten
  Prüfstellen von Export, Paket-/Szenariospeicherung und Projektübernahme.
  Bedienhinweise sind in Deutsch und Englisch abgeglichen; Import- und
  Rechenlogik bleiben unverändert.
- „Material – Kontrast“ ergänzt die Basisfarben für Digitalisierung und
  Visualisierung. Farben bleiben je Materialcode stabil; Karte, Legende
  und Umgebungsübersicht verwenden dieselbe Zuordnung.
- Der historische Homogenisierungsbericht kennzeichnet damalige offene
  Schritte als historischen Stand und berücksichtigt die bestätigte
  Quellenprüfung. Er erzeugt keine neuen Aufträge für archivierte Pakete.
- Der vollständige Materialbericht ist gegen Definitionen, Belegtexte und
  Lückentabelle abgeglichen. Quellenrangfolge als Pflegeregel und die Bindung
  gespeicherter Materialien sind präzisiert. Quell- und Paketcode der
  Laubstreu-Näherung werden unterschieden; Rechenwerte bleiben unverändert.
- Der Materialabgleich präzisiert die tatsächliche Anwendung der
  Heckenbeziehungen und den festen Gattungs-LAI der PALM-Baumbibliothek.
  Das unbegrenzte Vorzeichenbeispiel wird vom begrenzten Heckenwert
  unterschieden; Rechenwege und Parameter sind unverändert.
- Die Materialkarte verwendet für Asphalt, Beton, Granit, Beete, Rasen und
  Kies die Basisfarben der bereitgestellten Liebig-Legende. Auch die graue
  und grüne Grundfarbe paket-eigener Oberflächen folgt dieser Vorlage.
  Materialwerte und Ergebnisfarbskalen ändern sich dadurch nicht.
- Das Schattenreichweiten-Werkzeug meldet Tage ohne Zeitfenster oberhalb
  der Mindesthöhe ohne Absturz. Sonnenformel und Reichweitenrechnung
  bleiben unverändert. Deutsche und englische Beschreibung trennen
  historische Planungstabelle, Sonnenstandsnäherungen und Laufzeitbelege.

Änderungen vom 30.12.2026:

- Der Standortpaket-Vertrag beschreibt optionale GeoPackages, optionale
  Bodenschichtlisten und den tatsächlich verwendeten rechteckigen
  Gebietsausschnitt. Der mitgerechnete Umgebungsring und historische
  Modellentwürfe sind genauer eingeordnet; das Schema erklärt denselben
  bestehenden Ablauf.
- Materialtabellen sind gegen alle gespeicherten Definitionen und die
  aktuellen Katalogwerte geprüft; die veraltete Bibliografie-Prüfsumme
  in der Dokumentation ist berichtigt. Historische Aufbereitungsvermerke
  werden vom bestätigten Quellenstand der Projektleitung unterschieden.
- Die Begrünungsdokumentation unterscheidet den regulären Fehler bei zu
  großen Grünanteilen von der internen Begrenzung für Diagnoseaufrufe.
  Fassadengrün verwendet den Begrünungstyp der Gebäudesäule; die intensive
  Vorgabe gilt bei extensiver Dachzuordnung nicht. Deutsche und englische
  Anleitung sind abgeglichen, die englische Detailbeschreibung ist ergänzt.
- Ein Einspielwerkzeug berichtigt die fünf markierten Ist-Flächen der
  PALM-Steinmühle: zwei Sandoberflächen bei erhaltenem Lehm-Unterboden
  und drei ergänzte Gebäudeteile mit den Werten des Anschlussgebäudes.
  Die Übernahme sichert die ersetzten Dateien und führt Herkunft und
  Projektmanifest nach; vorhandene Fälle werden nicht verändert.
- Die Herkunftsanzeige verwendet die gespeicherten Literaturherkünfte.
  Die unbrauchbaren Zuordnungslisten mit gefilterten Kennungen und die
  darauf beruhende Quellenrekonstruktion sind entfernt. Vorhandene
  Materialwerte und eigene Kennungen bleiben erhalten.
- Der fachliche Abgleich präzisiert den Boden-Handwert im deutschen und
  englischen Methodenabschnitt. Die deutsche Seite der PALM-Korrekturen
  ist vollständig übersetzt; vorhandene Sprungmarken bleiben gültig.
- Auf der Anmeldeseite lässt sich die Kontaktadresse für Webmailer anzeigen
  und kopieren. Der Betreff ist sichtbar; bei fehlender Zwischenablage bleibt
  die Adresse von Hand kopierbar. Der Aufruf des lokalen Mailprogramms bleibt
  zusätzlich verfügbar.
- Der Empfänger für Zugangsanfragen ist auf die neue Kontaktadresse
  umgestellt; Maskierung und Betreff bleiben erhalten.
- Der Ergebnisleser setzt auch native und gemischte NetCDF-Ausgabezyklen
  nach fehlgeschlagener Formatwandlung zusammen. Ungeschriebene Zeitslots
  entfallen; teilweise zugeschnittene Gitter werden über ihre Koordinaten
  zugeordnet. Der gespeicherte Freiflächenbezug für den Sonnenanteil bleibt
  erhalten. Das Lesen verändert keine Ausgabedateien.
- Der Arbeitsstand trennt bestätigte Befunde, Korrekturen, Prüfnachweise,
  Commits und Bereitstellung. Überholte Commitangaben sind nachgeführt;
  offene Teilprüfungen gelten nicht als vollständiger Dateiabschluss.
- Die Laufverwaltung erklärt die Formatvoraussetzung beim gemeinsamen Lesen
  mehrerer Ausgabeteile und die Grenze nach fehlgeschlagener Nachbearbeitung.
  Deutscher und englischer Text unterscheiden den historischen Restart-Test
  vom heutigen Mehrteilablauf; die englische Endzeitkorrektur ist nachgetragen.
- Auf der Anmeldeseite lässt sich ein Zugang per E-Mail anfragen. Der
  Empfänger wird erst beim Klick zusammengesetzt; Betreff und Texte in
  Deutsch und Englisch sind vorbereitet. Die Projektleitung vergibt die Zugänge.
- Die englische LES-Methode ist um die Abschnitte 11–14 aus der aktuellen
  deutschen Fassung ergänzt, einschließlich datierter Vergleichsläufe,
  S0-Vorgaben und Literaturstand zu Vorlauf und Einschwingen.
- Der Bodenfeuchtebericht bezeichnet das begrenzte Profil als Referenz für
  den häufigsten Bodentyp und erläutert die örtliche Begrenzung in PALM.
  Die Rohpaketprüfung meldet auch fehlende Dateien mit Rückgabewert 1.
  Der Download-Dialog zeigt die vollständige TAR-Prüfsumme.
- HOSTRADA liefert am ersten gewählten Tag den Vorlauf auch ab Mitternacht
  Sommerzeit. Der Messvergleich liest Zeitmittel und Momentanwerte passend
  zur Messdauer. Sonnenstunden berücksichtigen Ausgabelücken und den
  Fensterrand. Im GeoTIFF trägt die Summe die Kennzeichnung `sum`.
- Zwischen zwei Schichtmitten liegende Parameterkronen erhalten eine
  Ersatzschicht. Die Blattfläche je erfasster Säule bleibt dabei erhalten.
  Dachbäume behalten die Dachoberkante an der Stammzelle als Bezug.
- Die UTCI-Karte liest vollständige Diagnosefelder auch ohne feste Schnitte.
  Unendliche Windwerte bleiben in der Komfortrechnung leer. Bei wechselnder
  Nutzung der bodenfolgenden Maske nennt die Laufmappe beide Quellen.

- Die LES-Quellkopien korrigieren den linearen Interpolationszweig
  der PALM-Feuchtdiagnose `qv_2m`. Die Laufmappe belegt die
  Quelltextkorrektur. [PALM-Korrekturen](docs/palm/palm-source-corrections.md#4-humidity-at-2-m).
- Neu gebaute Fälle beginnen die vertikale Gitterstreckung frühestens bei
  20 m. Objekthöhe, Relief und feiner Puffer können einen höheren Beginn
  ergeben. [Vertikales Gitter](docs/palm/methode-les-tagesgang.md#62-vertikales-gitter)

Änderungen vom 15.–25.12.2026:

- Wetter und Initialisierung mit gemeinsamem Falldruck für Temperatur und
  Feuchte, angepasst berechneter Vorlaufluft und eigener Bodeninitialisierung
  aus Jahresreihe oder Handwert.
- HOSTRADA-Antrieb mit TRY-basierter Strahlungszerlegung und berechneter
  Gegenstrahlung. Stündliche LES-Windrichtung, Wind im Modellrahmen und
  windabhängiger Puffer. Mindestwind erst in der Fallkopie.
- Fünf PALM-Quelltextkorrekturen je LES. Der Fall dokumentiert ihre Anwendung
  und Prüfsummen. [Quelltextkorrekturen und Patch](docs/palm/palm-source-corrections.md).
- Gemeinsames Fallformular mit Wetterwahl, Puffer- und FFT-Vorschau sowie
  fortgeführter Pflege der deutschen und englischen Webhilfe.

Änderungen vom 26.–29.12.2026:

- Entfernt (29.12.2026, DECISIONS 22.12. „ENVI-met-Ausbau“: kein Code liest ENVI-met-Dateien): der ENVI-met-Lesecode
  (`site/gemeinsam/scripts/envimet_*`, `try_envimet_csv.py`, `mof_laubstreu.py`) mit Tests, die Archivwerkzeuge
  `materialdatenbank_extrahieren.py`, `paket_herkunft_pruefen.py` und `paket_envimet_bereinigen.py` mit Tests sowie
  `docs/i18n/codes-envimet.csv`. Die entfernten Dateien fehlen auch in der gefilterten öffentlichen History. Werkzeugliste, Verweise und Altlastenliste (373 → 365)
  nachgezogen; der Werkzeuglisten-Test übergeht `out/`.
- Doku und Hilfe (29.12.2026, Altlasten Phase A, DECISIONS): i-Knöpfe und Hilfe aus einer Quelle für alle Seiten.
  `parameter.json` trägt je Feld die Seite (`hauptseite`, `verwaltung`); `static/hilfeknopf.js` setzt die Knöpfe an
  Elemente mit passender id oder `data-hilfe` (auch in später erzeugten Dialogen), in Dialogen klappt der Text unter dem
  Knopf auf, mit Verweis auf `/hilfe#par_<id>` bzw. `/hilfe/admin#par_<id>`; die Admin-Hilfe hat dafür „Eingaben erklärt“.
  Neu erklärt: Lauf, B, Basis, Standort und Szenario sowie die Felder der Dialoge „Neues Projekt“ (Hauptseite,
  Verwaltung) und „Schulhofprojekt“/„Standort aus offenen Daten“. Kürzelfeld im Verwaltungsdialog „Neues Projekt“; dessen Kennung höchstens 24 Zeichen wie
  beim Server (vorher 40 erlaubt, der Server lehnte ab). `eigene-physik.md` nennt Funktionen statt Zeilen von
  `fall_bauen.py` und `fallrezept.py`; Werkzeuglisten-Test beachtet die Ausschlussliste. Altlastenliste 402 → 373.
- Neu (29.12.2026, DECISIONS): Drucklöser im PALM-Expertenmodus wählbar (automatisch, `poisfft`, `poisfft_sm`);
  `poisfft_sm` unter 4 Prozessen verweigern Formular und Bau statt eines Abbruchs von PALM.
- Neu (29.12.2026): Webserver und Warteschlange mit älterem Programmstand als die Dateien werden erkannt; Admins sehen
  in der Laufverwaltung, was neu zu starten ist (Webserver, oder zuerst eine getrennt laufende Warteschlange), der
  Abarbeiter meldet es im Protokoll (`log.queue.old_code`). Nur Hinweis, laufende Läufe rechnen weiter.
- Neu (29.12.2026, DECISIONS): Laufnamen `<projektkürzel>_<szenario>_<kennung>`; die Kennung ist eine Prüfsumme der
  Rechenparameter ohne Name, Pfade, Prozesszahl und Drucklöser (`laufkennung.py`). Gleiche Parameter ergeben denselben
  Namen, einen zweiten Lauf gibt es nicht (`msg.run.same_run_exists`), auch nicht, wenn nur noch die Ablage da ist.
  Projektkürzel (höchstens 8 Zeichen a–z, 0–9, `_`) beim Anlegen oder vorgeschlagen als `<5 Buchstaben>_<n>`, in
  `projekt.json`, hinter dem Projektnamen;
  bestehende Projekte über `scripts/projektkuerzel_vergeben.py`. Rückwandlung: Knopf „Parameter“ hinter der Laufauswahl (mit
  Unterschieden beim Vergleich und bei B), `scripts/kennung.py`, `<fall>_kennung.txt`, Kopf von `fall_bauen.log` und
  `lauf.log`, Zeile je Teil in `palmrun.log`, Register `laufkennungen/`. Das Rezept hält den Code-Stand fest, `fall.json`
  zusätzlich den beim Bau (`code_stand_bau`). Vorhandene Läufe behalten ihre Namen.
- Fehlerbehebung (29.12.2026): Liegt unter einem Namen die Ablage eines anderen Laufs, meldet `ablegen` das (Status
  „anderer Lauf unter diesem Namen abgelegt“, Rückgabe 1) statt still „schon abgelegt“; die Ablage bleibt unverändert.
  Ohne Laufordner findet die Ablage den Ergebnisordner im Projekt (Herunterladen, Bericht).
- Fehlerbehebung (29.12.2026): `palmteile` löscht bei einem Start von vorn eine vorhandene Sicherung samt Ausgaben
  und MONITORING nur noch mit `--sicherung-verwerfen`; ohne bricht es ab und löscht nichts. Die Warteschlange setzt
  den Schalter nur nach bestätigtem Verwerfen, auch `warteschlange einreihen --sicherung-verwerfen`.
- Fehlerbehebung (29.12.2026): Alle Ansichten (linke Karte, große Karte, Zusatzkarten, Wertetabelle, Vergleich zweier
  Läufe, Variantenvergleich) nennen bei Θ und Wind die Höhe der zur gewählten Zeit verwendeten Quelle, der Vergleich
  je Lauf die eigene. Bericht, Vergleichsbericht und QGIS-Export nennen dieselben Höhen wie die Karte (Titel, bei
  wechselnder Quelle Höhenspalte, Bandname); Werte unverändert. `pruefe_aktualitaet.py` (A5) liefert dasselbe Ergebnis, ob private Dateien auf dem Rechner
  liegen oder nicht.
- Nachbesserung (29.12.2026): Beim Open-Data-Import wird die Stammzelle eines Baums auf angenommenem Belag offener
  Boden (nur diese Zelle, Hinweis mit der Zahl); kartierter und automatischer Belag wird weiter abgelehnt. Titel von Θ
  und Wind nennen die Höhe der zur gewählten Zeit verwendeten Quelle.
- Erfassung abschließen und Prüfbefunde Teil 3 (28.12.2026): Paketskripte ersetzen alle Dateien gemeinsam oder gar nicht; Merkmal offene Stammzelle für das durchlässige Parkplatzpflaster in palm_liebig_v2 (Skript, Ausführung auf hal2). Die Karte zeigt als Krone nur Baumkronen, nicht berechnete Kronen mit Hinweis. Innenhöfe und BuildingParts im Gebäudeimport, OSM-Ringstraßen nur mit area=yes als Fläche, wirkungslose QGIS-Felder im Qualitätsbericht. Feuchte über 100 % wie PALM begrenzt, Wind als Zeitmittel als Betrag des mittleren Vektors benannt, Θ und Wind mit tatsächlicher Höhe, Bodenfeuchte im Bericht aus dem Fall, PALM-BIO-Werte als fehlerhafte Eingangswerte gekennzeichnet, RANS-Text 24 h Vorlauf.
- Saubere Erfassung (28.12.2026): Jeder Speicherweg prüft dieselben Regeln für Bäume: Stamm am Boden nicht auf
  dichtem Belag (nach `pavement_type`) und nicht im Gebäude, Dachbäume nur auf intensivem Gründach und höchstens
  10 m, Fensteroptik wie im Fallbau. Nur neue Verstöße werden abgelehnt; ältere Szenarien laden und rechnen
  unverändert, der Fallbericht nennt sie als Einschränkung. Die Karte zeigt die gerechnete, an Gebäuden
  beschnittene Krone. Neue Werkzeuge `scripts/erfassung_pruefen.py` (lesend) und `scripts/stammzellen_oeffnen.py`
  (Plan, Ausführung nur mit Freigabe).
- Prüfbefunde Teil 2 (28.12.2026): Laub über Dächern sitzt an der richtigen Höhe, Kronenformen 2 bis 6 enden an
  der gerechneten Höhe, überlappende PALM-Bäume als Maximum, Gelände bei `kronen_lad.tif` genau einmal (kein
  `lad_vertical_reference`), extensives Gründach mit extensivem Boden, geänderte Hecken mit LAD nach Pocock, Heckenhöhe
  mit gleichem Blattflächenindex, Startfeuchte höchstens Sättigung, Prüfung der Fensteroptik in Fallbau und
  Materialeditor. Neue Läufe sind in diesen Fällen mit älteren nicht vergleichbar.
- Vergleiche nach Ortszeit (28.12.2026): Der Vergleichsbericht und die Differenzbänder des QGIS-Exports paaren
  die Ausgaben nach Ortszeit (gegenseitig nächste Ausgabe, höchstens 936 s, jede einmal) statt nach Listenposition
  und nennen Ausgaben ohne Partner; `time_pairing` heißt `local_time`. Im selben Lauf wählt der Zeitregler nur
  Ausgaben höchstens 60 s von der Reglerzeit. Flächen speichern ihre Außenkanten und meinen in jedem Gitter dieselbe
  Fläche. Heben sich gemessene Winde auf, heißt das nicht mehr Windstille. Der Export-Begleittext nennt bei festem
  Versatz „UTC+x“. Karte, Tagesgang, Bericht und QGIS-Export weisen darauf hin, wenn die Läufe verschiedene Tage rechnen
  (keine Sperre). Der QGIS-Export nimmt die Lage nur aus dem gespeicherten Fall (sonst Meldung mit Grund), läuft
  auch bei verfeinertem Gitter und rechnet die Ortszeit mit dem festen Versatz des Laufs. Der Zeitregler meint eine
  Uhrzeit: fehlt eine Größe zu dieser Zeit, steht „keine Ausgabe um hh:mm Uhr“ statt eines Nachbarwerts. Messpunkte
  werden in Weltkoordinaten gespeichert und je Lauf umgerechnet. Heben sich Windvektoren auf, gibt es kein
  Richtungsmittel. Der Steckbrief zeigt die geografische Windrichtung (Modellrichtung zusätzlich) und auch
  Materialien mit Kennung `katalog:<code>`. Der Laufbericht nennt die Methode nach derselben Maskenregel wie die
  Karte (auch 60 s).
  [Vergleichsbericht](spec/vergleichsbericht.md#zeit-und-aussage)
- Materialdatenbank als einzige Belegstelle (28.12.2026): neue Einträge Glas und Vollziegel, Dichte und
  Wärmekapazität für Plexiglas (Johra 2021); die geltenden Regeln für Materialwerte stehen in
  [docs/materialdatenbank.md](docs/materialdatenbank.md#regeln-für-materialwerte). Die Dokumente zum ENVI-met-Adapter
  und zur Materialwirksamkeit entfallen (Git-Geschichte).
- Schneller Drucklöser für neue LES (28.12.2026): Neue LES-Rezepte rechnen ab 8 Prozessen mit
  `psolver = 'poisfft_sm'`, darunter mit `poisfft`. Das Verfahren ist dasselbe, `poisfft_sm` braucht 2 statt 6
  Transpositionen. Der Bau schreibt den Löser in die Namelist und nach `<fall>_fall.json`; Laufbericht und Laufdetails
  nennen ihn. Messung 28.12.2026 mit zwei Läufen ohne Kernbindung, Einzelmessung: etwa 4 % mehr Durchsatz, Druckanteil
  je Lauf 7 bis 20 % schneller, Abweichung in RUN_CONTROL höchstens 0,74 %. Alte Rezepte, gebaute Fälle und
  Fortsetzungen bleiben unverändert.
- Wetter und Tag im Laufnamen (28.12.2026): neue Läufe heißen
  `kc_<projekt>_<szenario>[_ofl|_rans]_<wetter>_<JJJJMMTT>_<fallkennung>_<n>`, etwa
  `kc_palm_liebig_ist_ist_try2045_sommer_20450812_v0_2_0_1`; vorhandene Läufe behalten ihre Namen. Laufliste und
  Laufauswahl zeigen den gerechneten Tag hinter dem Wetter.
- Oberflächenläufe schneller (28.12.2026): `dt_averaging_input_pr` = 60 s (höchstens die Hälfte des
  Mittelungsintervalls); bisher rief PALM `flow_statistics` in jedem Schritt auf (20 bis 46 % der Rechenzeit).
- Fortsetzungsteile ohne Sichtfaktordatei (28.12.2026): Jeder LES-Teil berechnet die Sichtfaktoren selbst, kein Teil
  liest oder schreibt sie (sonst `RAD0058` in Fortsetzungsteilen, `kc_palm_liebig_ist_ist_v0_2_0_5`).
- Sicherungen im Fallordner (28.12.2026): Die Installation setzt `%restart_data_path` auf `KC_JOBS`, damit
  Fortsetzungsteile die Sicherung finden; vorher endete jede LES nach Teil 0. Rolle rechner unverändert.
- Kernzahl nach Gebietsgröße (28.12.2026): Jeder neue Fall rechnet mit so vielen Prozessen, dass jeder mindestens
  4000 Gitterpunkte behält (Zweierpotenz, höchstens `-X`); die Gittervorschau nennt Gebiet und Kernzahl.
- Zwei Läufe nebeneinander (27.12.2026): Mehrere Läufe zusammen dürfen alle physischen Kerne nutzen; der MPI-Start
  setzt zusätzlich `PRTE_MCA_hwloc_default_binding_policy=none` (Open MPI 5 heftete jeden Lauf an die ersten Kerne).
- Open MPI 5 ohne Netz (27.12.2026): Das Laufskript setzt zusätzlich `PMIX_MCA_ptl_tcp_if_include=lo`, wenn kein
  Wert gesetzt ist; sonst hing `MPI_FINALIZE` nach Netzausfall rund 940 s und brach ab
  (`kc_palm_liebig_ist_ist_v0_2_0_5`). Debian 13 wieder in Prüfung, bis eine LES durchgelaufen ist.
- Fallformular (27.12.2026): Rezept „Als Kopie bearbeiten“ (frei änderbar, heutiger Stand) oder „Unverändert
  wiederholen“; Bodenquelle folgt dem Wetter (TRY, HOSTRADA); ein abgebrochener Bau räumt seine Reste vor dem nächsten
  Versuch weg; Startknopf immer sichtbar, grau mit Grund.
- Spaltenbreiten (27.12.2026): ab 821 px zwischen je zwei offenen Spalten ein Trenner in jeder Kombination, Breite je
  Kombination gemerkt, Doppelklick setzt zurück, mit Pfeiltasten bedienbar.
- Kernregel und Debian 13 (27.12.2026): Der MPI-Start setzt zusätzlich `HWLOC_LIBXML=0` (SIGFPE in `MPI_INIT` unter Open MPI 5.0.7). Frage nach
  der PALM-Stufe ohne Abbruch, Datenordner bei der Einrichtung zuerst angelegt, Umzug per rsync in
  `install/README.md`.
- PALM ohne Netzwerkverbindung (27.12.2026): Das Laufskript setzt vor dem PALM-Start
  `OMPI_MCA_oob_tcp_if_include=lo`, wenn kein Wert gesetzt ist (Open MPI 4.1.6 brach ohne Netz beim Start ab, LES
  `kc_palm_liebig_ist_ist_v0_2_0_4` Teil 14); ebenso Probe in `02b_palm_parallel.sh`, `rauchtest.sh` und
  `validation/palm/ausgabe_test.sh`. Einstellung an einer Stelle (`laufzeit.MPI_OHNE_NETZ`).
- Compileroptionen der Neuinstallation (26.12.2026): Eine neue `.palm.config.gfortran_default` erhält die
  Optionen aus PALMs Testbau-Vorlage `tests/builds/gfortran_default/build_config.yml` (`-O3`,
  `-ffpe-trap=invalid,zero,overflow`, Warnoptionen) ohne `-Werror`, statt `-Ofast`; Include-Pfade bleiben, das
  Installationsprotokoll nennt die Optionen. `%cpp_options` erhält `-D__netcdf4 -D__netcdf4_parallel`, falls sie
  fehlen (sonst bricht die NetCDF-Flächenausgabe ab, SDO0004); in den Linkerzeilen entfällt `-Ofast`
  (`crtfastmath.o`). Vorhandene Konfigurationen bleiben unverändert. Englischer Abschnitt
  „Supported systems“ in install/README.md.
- Unterstützte Systeme (26.12.2026): Debian 13 und Ubuntu 24.04 LTS gleichwertig, ohne Empfehlung. Tabelle in
  README.md und install/README.md aus der Liste `install/systeme.txt`; `installieren.sh` und `pruefen.sh` zeigen
  System und Stand aus `/etc/os-release`, ein anderes System nur mit Hinweis. Der Abschnitt „Linux-Empfehlung“
  entfällt; Hinweis für Debian ohne sudo-Recht.

## 0.2.0 – 14.12.2026 (alles seit der Veröffentlichungskopie 0.1.0; Release-Notiz: [docs/release-0.2.0.md](docs/release-0.2.0.md))

- Installer (Installationstest 0.2.0-rc1): `installieren.sh` liest den Schrittplan über einen eigenen
  Deskriptor; vorher verbrauchte `mpirun` in `02b_palm_parallel.sh` den Rest des Plans, und PALM-meteo,
  KlimaCheck-venv, Umgebung, Zugangsdatei und Prüfung entfielen trotz Meldung „Installation geprüft“. Die
  Meldung kommt jetzt nur nach vollständigem Plan und bestandener `pruefen.sh --installation`. Neuer Schritt
  Adminpasswort (`scripts/geheimnisse.py --wenn-fehlt`); `pruefen.sh` prüft Hash und Sitzungsschlüssel.
  Vorhandenes PALM wird nach Build-Prüfung übersprungen, die venv bei unveränderten Anforderungen.
  PALM-meteo erhält eine eigene venv ohne Systempakete (numpy, cftime, netCDF4 aus der venv; vorher brach
  cftime aus /usr/lib gegen NumPy 2.1 ab), pip mit Timeout 120 s und 10 Wiederholungen, Importtest danach.
- Zugangsmodell 3 (Mitgliedschaft): Projekte haben eine Projektleitung, Mitglieder und eine Teilen-Einstellung
  (niemand, alle ohne Gäste, Auswahl). Geteilte sehen nur das Ist und können es kopieren. Admin → **Projekte**
  zeigt die Projekttabelle mit Leitung, Mitgliedern, Varianten und Ist-Bestätigung, legt Projekte über
  **+ Neues Projekt …** an und bearbeitet Leitung, Mitglieder und Teilen; der Reiter **Nutzer** zeigt
  „Mitglied in“, das Gast-Häkchen und das Startprojekt ohne „Automatisch“. Bereiche, Projektfreigaben,
  Szenariofreigaben, Beobachter, „Nur zugewiesene Projekte“, der Legacy-Stamm und das Klonen von Zugängen
  entfallen. Eine Zugangsdatei im Modell 2 lässt den Start mit dem Umstellbefehl
  (`scripts/mitgliedschaft_umstellen.py`, Plan mit Änderungsliste, dann Freigabe) abbrechen; neue Installationen
  beginnen im Modell 3.
- Rollen statt Profile: Die Admin-Reiter **Rollen** und **Nutzer** teilen einen Profileditor. Rollen erscheinen
  als „Titel (Kennung)“, doppelte Titel werden abgewiesen, neue Rollen entstehen aus den Vorlagen Primarstufe,
  Beteiligung, Schülerinnen und Schüler, Lehrkraft und Forschung. Ein Nutzer weicht je Feld von seiner Rolle ab;
  Speichern ändert nie die Rolle. Die Rollenübersicht ist eine Tabelle mit Nutzerzahlen; je Feld
  zeigt sie, bei welchen Nutzern es abweicht, und übernimmt den Rollenwert nach einer Bestätigung mit den
  betroffenen Rechten. Den PALM-Expertenmodus gibt der Admin nur in Rollen mit Expertenmodus frei, der
  Nutzer blendet ihn nach einer Warnung ein. `scripts/rollen_zusammenlegen.py` legt bestehende Profile mit
  Änderungsliste und Freigabe zu Rollen zusammen. [Admin-Hilfe](docs/web/de/adminhilfe.md#rolle-bearbeiten-und-einzelne-nutzer-abweichen-lassen)
- Härtung: Der Start verlangt `KC_ADMIN_PASSWORT_HASH` und `KC_SITZUNG_SCHLUESSEL`; ein Klartext-Adminpasswort
  gilt nicht mehr. Keine API-Dokumentation (`/docs`), `/kartenwerte.js` nur mit Anmeldung. Das Zugriffsprotokoll
  liegt in eigener Datei und wird nach 14 Tagen gelöscht; Anmeldeversuche werden je Minute ohne Adresse gezählt.
  Der Watchdog prüft öffentlich `/api/sprache/de`. Die Datenschutzhinweise sind ergänzt und werden einmal neu
  bestätigt. [Netzbetrieb](docs/web/de/netzbetrieb.md#adminbereich-hinter-cloudflare-access)
- Speicherfristen werden automatisch eingehalten: Ein Löschlauf beim Start und täglich löscht Anmeldungen und
  Kenntnisnahmen 90 Tage nach der letzten Anmeldung des Zugangs, Besuche nach 90 Tagen und Zugriffsprotokolle nach
  14 Tagen; Fehler zeigt die Admin-Übersicht. Das Sprachcookie entsteht nur noch beim Umstellen der Sprache, sonst
  gilt die Browsersprache. Die Datenschutzhinweise nennen Daten, Cookies, Empfänger und Fristen knapp.
  [Datenschutz](docs/web/de/datenschutz.md#welche-daten-gespeichert-werden-und-wie-lange)
- Sicherungen mit personenbezogenen Daten liegen nur noch in `sicherungen/` neben der Datei und werden nach 30
  Tagen automatisch gelöscht; `scripts/sicherung.py` sichert im Wartungsfenster und sammelt alte Kopien ein. Das
  Sprachcookie heißt jetzt `kc_sprache2`, das alte wird bei der nächsten Anfrage gelöscht. Ein Test belegt, dass
  der Server keine Adressen und Logins ins Journal schreibt.
  [Netzbetrieb](docs/web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026)
- Keine Kennungen mehr in URLs: Die Besuchskennung geht als Kopfzeile mit, die Lernpfadprüfung der Administration
  nimmt den Login im Rumpf, und das Zugriffsprotokoll schreibt nur den Pfad ohne Parameter. Die Bereitschaftsprüfung
  weist auf eine fehlende Zeitgrenze des Systemjournals hin.
  [Netzbetrieb](docs/web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026)
- Das „aktive Unterrichtsprofil“ entfällt: Welches Profil gilt, bestimmt die Nutzervorlage des Zugangs; der Admin
  arbeitet ohne Profil, die Titelleiste zeigt „Admin“. Fehlt die Profildatei oder enthält sie noch `aktiv`, bricht
  der Start mit Datei und Hinweis ab; `scripts/profildatei_umstellen.py` stellt sie mit Sicherung um, die
  Ersteinrichtung legt sie an. [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md#datei-und-bedeutung)
- Nur noch Zugangsmodell 2: Tokenanmeldung, Selbstregistrierung, alte Nutzertabelle, Sammelfreigabe von Läufen,
  Selbstlöschung und der Direktlink `/anmelden#token=…` entfallen, ebenso `scripts/zugaenge_migrieren.py`. Fehlt
  die Zugangsdatei oder liegt sie noch im Modell 1 vor, bricht der Start mit Datei und Hinweis ab; die
  Ersteinrichtung legt eine leere Zugangsdatei an. Die Datenschutzhinweise sind angepasst und werden einmal neu
  bestätigt. [Zugänge](docs/web/de/zugaenge.md#zugangsdatei-und-modell-1)
- Jede Anfrage braucht einen Zugang mit Login und Passwort oder die Admin-Anmeldung, auch am Rechner selbst. Der
  Modus ohne Anmeldung (`KC_PUBLIC_MODE`) und der LAN-Schlüssel (`KC_ZUGANG`) entfallen; der Webserver lauscht nur
  auf `127.0.0.1`. Stehen die alten Variablen noch in der Umgebung, bricht der Start mit Datei und Zeile ab;
  `scripts/umgebung_bereinigen.py` entfernt sie mit Sicherung.
  [Netzbetrieb](docs/web/de/netzbetrieb.md#entfallen-seit-13122026)
- Startsperre: Der Webdienst startet, auch beim Neustart durch den Watchdog, nur bei sauberem git-Stand des
  Betriebs-Worktrees; sonst nennt das Journal die abweichenden Dateien.
  [Netzbetrieb](docs/web/de/netzbetrieb.md#dienste-im-einzelnen)
- Eigene Oberflächen aus dem Materialeditor sind unter Maßnahmen → Belag in der Gruppe „Eigene Materialien“
  wählbar, je Material einmal mit dem zuletzt gespeicherten Stand. Mit dem Recht zum Bearbeiten eigener
  Materialien gilt die Materialauswahl eines Profils nur noch für System- und Modelloberflächen. Nichts wird
  still ausgeblendet: Noch nicht verwendbare eigene Materialien stehen ausgegraut mit Grund in der Gruppe,
  fehlende Voraussetzungen des Zugangs werden genannt, und der Editor meldet nach dem Speichern, ob das
  Material im Modell verwendbar ist und was fehlt. Bei Belägen ist der PALM-Bodentyp mit der Katalogannahme
  vorbelegt.
- Korrektur: Ein Bodenprofil als Referenz eines Belags verlangte einen eigenen Vegetationstyp; 31 der 37
  angebotenen Profile (darunter alle Gründachsubstrate) machten einen Belag damit unzuweisbar, auch über
  „Diese Fassung zuweisen“ im Betrieb. Einzelne Bodenstoffe mit vollständiger Hydraulik gelten nun als
  gleichförmiges Profil; ungeeignete stehen in der Auswahl ausgegraut mit Grund.
- Materialeditor: Gesperrte Schreibknöpfe nennen ihren Grund sichtbar am Knopf, der Editor zeigt „Gespeichert“ oder
  „Nicht gespeichert“ und den Bezug von „Im Modell verwendbar“, fehlende Angaben und abgelehntes Speichern stehen rot
  am betroffenen Feld.
- Zugänge verweisen auf eine Nutzervorlage (ein Unterrichtsprofil) und tragen eigene Abweichungen bei den Rechten;
  ein Recht lässt sich so einem einzelnen Zugang erteilen oder entziehen. Der PALM-Expertenmodus ist das Recht
  „PALM-Einstellungen im Expertenmodus bearbeiten“ am Zugang. Die Zugangsdatei wird mit
  `scripts/zugaenge_nutzervorlage.py` umgestellt; das alte Format wird nicht mehr gelesen. [Unterrichtsprofile]
- Lernpfade mit Aktionen öffnen wieder (seit dem Sprachwechsel brach das Öffnen ab, auch in der Kursvorschau). Der
  Kartenzustand eines Szenarios liest den Paketkopf nur noch einmal und stammt so aus einem Paketstand.
- Das Unterrichtsprofil „offen“ ist ein gewöhnliches Profil ohne Sonderbehandlung: Jede Anfrage eines Zugangs
  läuft durch dieselbe Rechte- und Auswahlprüfung, neue Fälle erhalten die Rechenvorgaben des Profils, und
  vorbereitete Altfälle ohne Webprofil startet nur der Admin. Jeder schreibende API-Weg ist an ein Recht gebunden.
  Laufnotizen verlangen „Simulationen vorbereiten und starten“ und Schreibzugriff auf den Lauf. Behebt, dass
  Zugänge in Modell 2 keine Laufnotiz schreiben konnten; ein Batch-Start ohne Namen führt nicht mehr zu einem
  Serverfehler. [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md#durchsetzung-und-kompatibilität)
- Eigenes Profilrecht für Nutzer zum Bearbeiten eigener Materialien und Profile; die Freigabe
  ist in der Profilverwaltung zuweisbar. Projekt- und Szenariogrenzen gelten zusätzlich.
- Materialeditor mit getrennter Systembasis und Nutzerkomponente. Nutzeranpassungen haben bei
  gleicher ID Vorrang; Vorlage, eigene Fassung und eigene Änderungen sind sichtbar. Speichern
  ersetzt eine Arbeitsfassung ohne Hashhistorie. Zurücksetzen erhält bestehende Zuweisungen;
  alte Hashrevisionen bleiben lesbar. Neue Materialzuweisungen erhalten ihren Hash beim Auflösen
  für den eingefrorenen Simulationsfall.
- Vertikale Schnittlinien lassen sich im Info-Werkzeug direkt auf der Modellkarte verschieben;
  Positionen rasten auf gespeicherten Gitterpunkten ein, der Schnitt lädt beim Loslassen.
  Vegetation kann aus gespeicherten Blatt-/Astflächen sowie den eingefrorenen Oberflächentypen
  überlagert werden. Eigene Pflanzengitter und die Zeit-/Mittelungsangaben bleiben erhalten.
- Räumliche Schnitte erschließen alle gespeicherten Volumenfelder statt einer festen Auswahl aus
  fünf Luftgrößen. Boden-, Pflanzen- und Strahlungsfelder behalten ihre Gitter, Einheiten und
  Mittelungsart; die Anzeige nennt Feldzahl und Ausgabestufe. Laufprozesse übernehmen die Datenpfade
  aus ihrer Konfiguration, damit die Ergebnisablage auch bei Start über `--konfig` die richtige
  Datenwurzel verwendet. [Räumliche Schnitte](docs/web/de/anleitung.md#räumliche-schnitte-forschung)

- LES-Fortsetzungen überschreiten die ursprüngliche Laufendzeit auch durch den Rundungsaufschlag
  an Ausgabeslots nicht mehr. Behebt `MSN0005` vor dem letzten Abschnitt, wenn der dynamische
  Wetterantrieb genau bis zum regulären Laufende reicht. [Sicherungspunkte](docs/laufverwaltung.md#sicherungspunkte-les-in-teilen)

- Geführte gemeinsame Ablage mit konkreten manuellen NFS-Server-/Clientschritten,
  Prüfung der Einbindung und Gegenprobe zwischen den Knoten. Optionale
  gegenseitige SSH-Vertrauensstellung mit SHA-256-Hostprüfung und eigenen
  Clientprofilen. [Netzeinrichtung](docs/installations-netz.md)

- Textgrafischer Installationsassistent mit Rollenauswahl, Pfaden, Vorschau,
  Einzelkomponenten, Protokoll, Wiederaufnahme und geprüfter Zuordnung von
  Benutzerdiensten. Gemeinsamer Ablauf mit klassischem Installer; getrennte
  Komponenten- und Datenprüfung. Abgeleitete PALM-Aufrufoptionen und der
  abgeschaltete Abarbeiter bleiben bei erneuter Einrichtung erhalten.
  [Installationsanalyse](docs/installationsanalyse.md)

- Material- und Profileditor im Modellbau: gemeinsame Bibliothek, eigene Revisionen,
  Eigenschaften mit Herkunft, Boden-, Wand- und Dachaufbauten, einfache
  Flächenvegetation sowie explizite Flächen- und Gebäudezuweisung. Rechenfälle
  behalten ihre gebundenen Definitionsstände. [Vertrag und Prüfung](spec/materialeditor.md)

- Laufübersicht und Admin-Pipeline finden den Fortschritt auch bei einem in der PALM-Konfiguration abweichend gesetzten temporären Arbeitsordner (`%fast_io_catalog`).

- Für Zugänge in Modell 2 können Admins beim Anlegen und unter **Passwort neu** ein eigenes Passwort in zwei Feldern eingeben. Die Serverprüfung verlangt Groß- und Kleinbuchstaben, Ziffern und ein Sonderzeichen aus der festgelegten Liste.

- PALM-Expertenmodus je Zugang in der Administration freigeben. Die Freigabe ist standardmäßig aus und wird auch beim Bau und Einreihen gespeicherter Expertenrezepte geprüft.

- Fallnamen tragen die Version mit Unterversion vor der Laufnummer (`kc_liebig_ist_v0_2_0_1`); Läufe verschiedener Stände bleiben auch in der gemeinsamen Ergebnisablage getrennt; Versionsnummer zentral in `web/klimacheck_web/version.py`

- PALM-Ausgabe nach jedem erfolgreichen Lauf auf Auswertekern mit Rahmen (höchstens 10 m) und das Dreifache der höchsten Gebäude zugeschnitten und als NetCDF4-classic komprimiert (Liebig: 4,0 → 0,51 GiB); Manifest `<fall>_ausgabe.json` mit Ausschnitt, Prüfsummen und Randprofilen; Leser, Einzelbericht und Nachrechnen nehmen je Datei den passenden Kernausschnitt; Schalter `keep_full_domain` für Forschungsfälle (ADR 0006, Schritte 4 und 5)

- Standardfall im Simulationsassistenten unter **Rechenart** (Schülerlabor und Klimaanpassung Stadt auch im Unterricht, Wald und Experte in der Forschung); der Einzelbericht nennt die feste Bodenfeuchte der Kronentranspiration und fehlende Pflanzengrößen als Grenzen. Anleitung de/en: Abschnitt „Standardfall und Ausgabeumfang“.
- Standardfälle im Fallrezept (`standard_case`): Schülerlabor (Oberfläche, minimal), Klimaanpassung Stadt und Bestandsklima Wald (LES, volle Physik, standard), Experte; der Wald verlangt Bodenfeuchte-Startwerte und Kronen. Auswahl in der Weboberfläche folgt.
- Ausgabeintervall Vorgabe 1 h (vorher 30 min) für LES und Oberflächenmodus, Zeitmittel über dasselbe Intervall; einstellbar über `output_interval_s`. Texte nennen das Ausgabeintervall statt fester 30 min.
- Ausgabeumfang je Fall (`output_level`: minimal, standard, all): LES-Fälle speichern nach Stufe standard Strömung und Thermik in 3D, volle Vegetation, Hitzegrößen, Boden und alle Flächen über das Oberflächenmodul; ohne Kronen entfallen die Pflanzengrößen mit Vermerk im Bauprotokoll (`<fall>_fall.json`, Feld `ausgabe`).
- PALM-Katalog `core/klimacheck_core/palm_katalog.json` (874 Parameter in 31 Namelists, 352 Ausgabegrößen, 53 Oberflächengrößen) aus der PALM-Dokumentationsdatenbank, erzeugt mit `scripts/palm_katalog_erzeugen.py`; Ausgabestufen minimal, Standard, alles mit Beleg jeder Größe ([ADR 0006](docs/adr/0006-palm-konfiguration-und-ausgabekatalog.md)).
- Kronenwiderstand `canopy_drag_coeff` = 0,15 (PALM-Vorgabe) statt 0,3 ohne Quelle; gilt für neu gebaute Fälle.
- Neues Inventar [Wo KlimaCheck selbst Physik macht](docs/palm/eigene-physik.md): Annahmen, eigene Verfahren und übernommene PALM-Grenzen mit Fundstellen.
- Laufende Simulationen lassen sich pausieren und fortsetzen (Laufliste und `warteschlange anhalten|fortsetzen`);
  Kerne und Arbeitsspeicher bleiben während der Pause reserviert.
- LES-Läufe rechnen in Teilen mit Sicherungspunkten (PALM-Restart, Vorgabe stündlich, `KC_SICHERUNG_MIN`):
  nach Abbruch oder Absturz **Ab Sicherung weiterrechnen**, **Anhalten und sichern** gibt Kerne und Arbeitsspeicher
  frei (`warteschlange sichern|weiterrechnen`). Die Ergebnisleser setzen die Ausgabezyklen der Teile zusammen.
  Kurztest: `validation/palm/restart_test.sh`. „Anhalten und sichern“ nur für Läufe, die mit Sicherungspunkten
  gestartet wurden; die Restzeitschätzung beginnt nach Pause oder Wecken neu.
- Vergleichsbericht zweisprachig und im Browser: `klimacheck_web.bericht <basis> --vergleich <szenario>` schreibt
  **Basislauf − Szenariolauf** (*Base run − Scenario run*) als `.de.html`, `.en.html`, `.json` und `.sha256`
  (ältere Berichte bleiben lesbar). Unter **Simulationen vergleichen** erzeugt und öffnet der Knopf
  **Vergleichsbericht** den Bericht für A und B in der gewählten Oberflächensprache. [Vergleichsbericht](spec/vergleichsbericht.md)
- Logs und Projektdateien in der Sprache des Laufs: Baulog (`fall_bauen.log`), Ablage, Import-Log und `HERKUNFT.md`
  des OpenData-Imports entstehen in der Oberflächensprache der Person, die startet; auch auf dem Rechenknoten.
- Kommandozeile zweisprachig (`KC_SPRACHE` oder `--sprache`): `--help` und Meldungen von `fall_bauen.py`,
  `bericht.py`, `rechenknoten.py`, `ablegen.py` und `export.py` sowie der Verwaltungs- und Installationswerkzeuge
  (`geheimnisse.py`, `zugang_passwort.py`, `zugaenge_migrieren.py`, `fall_ableiten.py`, `beispiel.py`,
  `konfiguration.py`).
- Schatten und Sonnenstunden kommen aus PALM: neue Fallrezepte geben `rtm_rad_inswdir_up` aus (direkte Sonne
  auf Boden und Dächer); daraus die Ergebnisgrößen Direkte Sonnenstrahlung (W/m²), Direkte Sonne (%) und
  Sonnenstunden (h, WMO-Schwelle). Der eigene Planungsschatten (`schatten.py`, `/api/schatten`) ist entfernt.
- Korrekturen aus der Konsistenzprüfung vom 05.12.2026: Fensteranteil von Gebäuden ohne eigenen Gebäudesatz
  bleibt bei Begrünung erhalten; Burntest setzt `FERTIG` nur nach erfolgreichem PALM-Lauf; F2 vergleicht die
  Lage der Fehlwerte; `projekt_neu.sh` bildet den Batchnamen wie `projekt.py`; Sonnenstunden ohne Lagedaten
  melden einen Fehler statt mit einer Ersatzlage zu rechnen; Fallnamen bis 80 Zeichen werden überall gelesen;
  ein neu geschriebenes Standortpaket hinterlässt keine optionalen Dateien des früheren Stands; der
  Jobordner folgt in `web/starten.sh` dem PALM-Arbeitsordner.
- Wassertemperatur: Statt PALMs stiller Vorgabe 9,85 °C gilt ohne Messung, Meteo-Profil oder Standortwert eine Annahme nach Jahreszeit (Winter 4, Frühjahr 9,85, Sommer 19, Herbst 14,43 °C). Der Simulationsassistent zeigt das Feld sichtbar und belegt es damit vor; der Fallbericht nennt Wert und Quelle. [Fallbau, Prüfbogen H](docs/i18n/sprachmodul-2b-fallbau.md)

- OpenData protokolliert Abrufstatus je Ebene und blockiert die Projektanlage bei nachweislich unvollständigen oder fehlgeschlagenen Pflichtabrufen. Der Projektbeleg zeigt gerasterte Kernmaße und Standardbeläge. Die Herkunftskarte kennzeichnet Szenariozuweisungen. [OpenData-Abruf und Nachkartierung](docs/opendata-abruf.md)
- Landesabrufe laufen bei übertragenen Daten oder dokumentierten Verarbeitungsschritten weiter. Der Webserver beendet den Abruf bei Stillstand und zeigt die betroffene Datenebene.
- Der OpenData-Dialog zeigt Aktivität sowie Quelle und empfangene Datenmenge der letzten HTTP-Antwort.
- Neue OpenData-Projekte können DOM1 laden. Im **Modellbau** lässt sich ein PALM-Baum über einen gezogenen Kronenkreis mit geschätzter Höhe aus DOM1 minus DGM1 kartieren.
- Neue OpenData-Projekte übernehmen DGM1 in Hessen per WCS und in NRW aus amtlichen GeoTIFF-Kacheln. Der Static Driver erhält das Relief mit NHN-Bezug.
- Neue OpenData-Projekte im Kölner Suchraum laden das amtliche Baumkataster optional als Referenz für die Nachkartierung.
- Der Importbeleg zeigt Ausschnitte außerhalb des vom Kölner Baumkataster gemeldeten Quellgebiets an. Beim Übernehmen einer Quellfläche nennt die Schaltfläche die ausgewählte Fläche als Ziel.
- GeoPackage-Vorlagen lassen sich direkt im Kartenfenster laden. KlimaCheck projiziert und schneidet die Geometrien auf den Auswertekern zu. Die Hilfe listet Bezugsquellen für Hessen und NRW.
- Der Modellpaket-Download enthält Modell, Szenario, Basispaket und Ursprungsdaten mit SHA‑256-Prüfsummen.
- Belags-, Boden- und Baumzuweisungen stehen direkt am ausgewählten Quellobjekt. Eine reine Belagszuweisung erhält den Unterboden samt hydraulischen Paketschichten, Gebäude und 3D-Vegetation. Gelieferte Maße aus dem Kölner Baumkataster werden vorbelegt.
- Der aufklappbare Bereich **Modellbau** bündelt Import, Quellobjekte, Tutorial und Ist-Bestätigung. Belags-, Bodenprofil- und Baumzuweisungen lassen sich am ausgewählten Quellobjekt gezielt aufheben.
- Das Ablaufdiagramm im Modellbau führt mit dem ausgewählten Szenario direkt in den Modellschritt des Simulationsassistenten.
- Der Modellbau beginnt bei **Standortdaten** und markiert die gewählte Station. Lernpfade werden über **Lernpfad öffnen** aufgerufen. Die Vorschau liegt unter **Admin → Lernpfade**. Lernschritte können gezielt in die Fallplanung führen.
- Eine aus der Importbasis erarbeitete Kartierung kann als Ist-Zustand bestätigt werden. Datum und Modellstand-Prüfsumme der gültigen Bestätigung stehen im Szenario und im ZIP.
- Die Karte zeigt offene Belagszuweisungen für das ausgewählte Szenario und bietet beim Kartieren die sechs PALM-Standardbodentypen unabhängig vom Belag an.
- Die Bodentypenkarte zeigt die Klassen über der Oberfläche, markiert Szenariozuweisungen und schreibt Typnummern in ausreichend große Rasterzellen.
- Belag und Bodenprofil bieten Rechteck, Polygon und Kreis im Formmenü.
- Bei entsprechender Profilfreigabe sind **PALM-Baum** und **PALM-Baum entfernen** direkt unter **Maßnahmen** sichtbar.
- **Unterricht vorbereiten** bündelt Kursprofile, Lernschritte und Zugänge. **Mikroklima auf der Spur** führt über Herkunft, Sensorlagen und Fallplanung in den Vergleich von Beobachtungen und PALM-Ausgaben.
- Die Admin-Pipeline kann lokale Warteschlangeneinträge pausieren, fortsetzen, verschieben und entfernen. Für gebaute oder eingereihte Fälle ist ein protokollierter Start ohne CPU-/RAM-Prüfung möglich.
- Tagesgangdifferenzen setzen kompatible Kerngitter voraus. Externe Strahlung setzt denselben UTC-Ursprung wie der Dynamic Driver voraus.

- Vergleichsberichte rechnen Basislauf − Szenariolauf (zuvor „Ist − Soll“). HTML und JSON nennen die Rollen und die Zeitzuordnung. Beide Ortszeiten stehen in der Tabelle.

- In der lokalen Warteschlange sind Einreihen, Start und Abbruch gegeneinander gesperrt. Je Fall wird höchstens ein Auftrag eingereiht. Der Laufprozess beginnt erst, wenn der Abarbeiter seine PID und Startzeit gespeichert hat.

- Die Karten-API prüft Rasterform, Koordinatensystem und Lage der gespeicherten Kerngitter vor der Berechnung von Differenzkarten. Einzelkarten bleiben unabhängig abrufbar.

- Die Anmeldeseite führt kurz in KlimaCheck ein und verwendet beim ersten Besuch die Browsersprache für Deutsch oder Englisch.

- Projektverwaltung mit gezielten Sicht- und Bearbeitungsrechten je Szenario und Zugang, optionaler Begrenzung auf zugewiesene Projekte und wählbarem Startprojekt.

- Schulhof-Leerprojekt aus WGS84-Mittelpunkt und Ausdehnung anlegen, amtliches Luftbild im Hintergrund laden und die erste Variante mit Lernpfad und Hilfe auf Deutsch und Englisch kartieren.

- „Luftbild“ blendet den amtlichen Ausschnitt für Hessen und NRW direkt ein. Gespeicherte Pläne und der Upload stehen unter „Overlay wählen“. KlimaCheck lädt das Luftbild beim Klick im Hintergrund und verwendet es bis zu einem Tag wieder.

- Standortpakete können aufgelöste LAD/BAD an den bestehenden PALM-Treiber liefern.

- Interaktiver Installer für Web- und Rechenknoten mit gemeinsamer Ablage, lokalem Knotenschlüssel,
  Rollenprüfung und optionalen systemd-Benutzerdiensten. [Installation](install/README.md#getrennter-betrieb)

- Laufverwaltung im Einzelrechnerbetrieb: Einzelstarts und Batchfälle stehen in einer gemeinsamen Warteschlange, die ein Abarbeiter im Webserver streng der Reihe nach abarbeitet; Kern- und RAM-Zulassung je Rechner bleiben. Ein Batch wird mit dem Anlegen eingereiht. Warte- und Abbruchgründe sowie das Protokoll sind Meldungscodes und erscheinen in Deutsch oder Englisch. Startskripte je Batch, `batch.pid`, `starten.pid` und `site/batches_kette.sh` entfallen dort für neue Läufe. Der Dialog „Meine Arbeit“, die Ausgaben der Projektwerkzeuge (`projekt.py`, `faelle_entfernen.py`, `projekt.sh`, `projekt_neu.sh`, Schalter `--sprache` bzw. `KC_SPRACHE`) und die Admin-Doku laufen zweisprachig; Englisch zunächst maschinell. [Laufverwaltung](docs/laufverwaltung.md) · [Prüfbogen 9](docs/i18n/sprachmodul-2i-warteschlange.md) · [Prüfbogen 10](docs/i18n/sprachmodul-2j-projektwerkzeuge.md)

- Die Laufmappe des Einzelberichts wird ab Schemaversion 4 automatisch aus dem gespeicherten JSON in Deutsch und Englisch erzeugt. Beide Fassungen enthalten den belegten Paketstand, die Wetterherkunft, die Materialgrundlagen und eine Übersicht der Ausgaben. [Laufmappe](spec/run-report.md#laufmappe)

- Fallbau: strukturierte Fachmeldungen in Deutsch und Englisch für Einzel- und Batchläufe. Der Referenzzustand 0.2 bezieht sprachunabhängige Codes für Prüfstatus, Grenzen und Materialursprung in seine Prüfsumme ein. [Fallbau](docs/i18n/sprachmodul-2b-fallbau.md#umsetzung-und-abnahme) · [Referenzzustand](spec/referenzzustand.md)

- Oberflächensprache (Schicht 1, erster Ablauf): Sprachwahl DE/EN im Fallformular für Tag, Modus, Sonnenhöhe und LES-Fenster mit Kurz- und Langhilfe und gleicher Zahlenprüfmeldung; Katalog über `/api/sprache/<code>` (`static/sprache.js`). [Stand und Muster](docs/i18n/i18n-todo.md#schicht-1-stand-und-muster-zum-weitermachen)

- Einzelbericht 1.1 für vorhandene Läufe mit JSON, HTML in Deutsch und Englisch und SHA-256-Manifest. Schemaversion 2 ergänzt die mittlere Strahlungstemperatur und die LES-Lufttemperatur in 2 m Höhe samt belegtem Mittelungsfenster. Schemaversion 3 ergänzt Θ, Wind und UTCI mit Herleitung und Eingangsgrößen. [Berichtsvertrag](spec/run-report.md)

- Anmeldung: Kenntnisnahme der Datenschutzhinweise einmal je Fassung (Datum und Prüfsumme der Seite beim Zugang);
  das Kästchen erscheint erst nach geprüftem Login bzw. Token und nur, wenn die aktuelle Fassung noch nicht bestätigt ist
  ([Datenschutzhinweise](docs/web/de/datenschutz.md#kenntnisnahme-bei-der-anmeldung)).

- Laufbericht bündelt Eingaben mit Herkunft (Paket, Messreihe mit `HERKUNFT.md`), Materialgrundlagen (Sätze des Pakets im
  Stand des Laufs, Katalogmaterialien der Maßnahmen) und Ausgaben, mit Inhaltsverzeichnis (`laufmappe.py`). Der Fallbau
  kopiert die Textdateien des Pakets nach `<fall>_paketstand/`; ältere Läufe bekommen mit `bericht … --fassung2` eine
  zweite Fassung neben der unveränderten ersten.

- Laufliste: Knopf **Bericht** (Laufbericht im Browser) und **Notiz** (Zweck, Tags, Text je Lauf als `<fall>_notiz.md`,
  nachträglich änderbar, außerhalb der Prüfsummen; `web/klimacheck_web/laufnotiz.py`, [Anleitung](docs/web/de/anleitung.md)).

- Ergebniskarten im eigenen Fenster (⤢): verschiebbar, in der Größe ziehbar, mehrere nebeneinander mit gemeinsamem
  Zeiger; Zoom, Ausschnitt und Fenster bleiben beim Neuzeichnen erhalten (`web/klimacheck_web/static/kartenfenster.js`,
  [Anleitung](docs/web/de/anleitung.md)).

- Absturz bei Belagmaßnahmen auf ENVI-met-Paketen behoben (SIGFPE im LSM-Spinup): Katalogbeläge ohne eigene
  Schichten bekommen im Treiber PALMs Vorgabeaufbau ihres `pavement_type`.
  Alte Fälle mit solchen Maßnahmen neu bauen.

- Schutz hinter dem Tunnel: Anfragen mit Tunnelköpfen gelten nie als lokal; Sperren und Protokoll mit der
  Absenderadresse aus `Cf-Connecting-Ip`; eigener Sitzungsschlüssel und Adminpasswort als Hash
  (`scripts/geheimnisse.py`, [Netzbetrieb](docs/web/de/netzbetrieb.md#schutz-hinter-dem-tunnel-21112026)).

- Zugangsmodell 2 im Server: Login und Passwort, ein Eigentümer je Projekt, Bereiche mit Obergruppe, Freigabe
  des Ist (keine/Bereich/alle), Legacy-Stamm für alle, Beobachter, „Ansicht als Zugang“, Projekt als Kopie
  einer Vorlage; Adminbereich mit Zugängen, Projekten, Bereichen und Legacy-Stamm
  ([Zugangsmodell 2](docs/web/de/zugaenge.md)). Das Tokenmodell gilt weiter, bis die Nutzerdatei umgestellt ist.
- Kopfzeile: die drei Feldknöpfe entfallen; Spalten klappen über ihren eigenen Knopf und Griff.

- ENVI-met-Adapter: Gebäudeflächen bekommen PALMs z0 = 0,001 m statt der ENVI-met-`RoughnessLength`
  (0,01–0,02 m). PALM verwendet z0 an senkrechten Wänden linear als relative Rauigkeit im
  TUF3D-Wärmeübergang; die übertragenen Werte erhöhten den konvektiven Übergang an den Fassaden
  etwa um den Faktor 10–20. Betroffen: die KAM-Pakete Liebig und Steinmühle und alle daraus
  gebauten Fälle (`kc_liebig_*`, `kc_steinmuehle_*`); OpenData-Fälle ohne Gebäudesätze nicht.
  Pakete neu bauen, betroffene Läufe neu rechnen.
- ENVI-met-Adapter: Bodenprofile überschreiben z0 nicht mehr mit `z0_Length`; es gilt PALMs Vorgabe
  des gewählten `pavement_`/`vegetation_`/`water_type` (KAM-Beläge bisher 0,01 m, PALM-Belag 0,05 m).
- ENVI-met-Adapter: Fensterflächen (Fensteranteil, Glasdächer) bekommen PALMs Fenster des `building_type`
  statt der ENVI-met-Glaswand `–` (3 cm massives Glas, Transmission 0,9: Einfachscheibe). Bewachsene
  Flächen und Wasser bekommen PALMs Emissivität statt der des Bodenprofils. Fallbauer: Satzfeld
  `fenster_palm_vorgabe` lässt die Fensterfelder des Static Drivers leer.
- Materialdatenbank (Homogenisierung) geteilt: Der versionierte Teil enthält keine ENVI-met-Datenbankwerte mehr; belegte
  Projektwerte stehen als flache Einträge `material:`/`aufbau:`/`boden:`/`pflanze_1d:` (ENVI-met-Kennung nur
  als Zuordnung), alle `envimet:*`-Einträge, ENVI-met-Regeln und -Quellen lokal unter
  `<KC_DATEN>/gemeinsam/envimet/`. Lader `klimacheck_core.materialbestand`; Extraktor schreibt beide Teile,
  `--bestand ... --listen` liest den ENVI-met-Teil neu. ENVI-met-Belegbilder aus `docs/palm/belege/`
  nach `<KC_DATEN>/gemeinsam/envimet/belege/` verschoben. Test gegen ENVI-met-Inhalte im Repository.
- Materialliste (lokal): 65 Albedo-, Emissivitäts- und Kies-Hydraulikwerte der KAM-Modelle aus der
  ENVI-met-Datenbank durch PALM-Werte bzw. Kotthaus et al. (2014) ersetzt, nicht belegbare durch die
  nächste PALM-Klasse; Rückübertragungstabelle für ENVI-met lokal.

## 0.1.0 – veröffentlicht

Nach den internen Entwicklungsständen bis 1.0 begann die öffentliche Versionsreihe mit 0.1.0.

- Zusätzliche Funktionen der Veröffentlichungskopie in die Entwicklung übernommen:
  Projektarchivierung ohne Datenlöschung und sprachabhängige Betreiberhinweise.
- Synthetisches Installationsbeispiel und Rauchtest unabhängig von lokalen
  Bestandsdaten; fehlgeschlagene Installationsprüfung liefert einen Fehlerstatus.
- Sprachprüfungen lesen aktuelle Kataloge und Fachdateien direkt. Historische
  Migrationsnachweise bleiben im Entwicklungsrepository erhalten.
- Methodenbericht in Deutsch und Englisch mit abgesichertem gemeinsamen PDF-Bau,
  Quellenbindung und DOI `10.5281/zenodo.24750415`.
- Entwicklungsabstammung und datierte Entscheidungen bleiben erhalten. Die
  folgenden früheren Versionsnummern sind interne historische Bezeichnungen.

## 1.0.0 – 20.11.2026

Die Version bündelt zentrale Fallrezepte, den schwebenden Simulationsassistenten
und Lernpfade, die Verwaltung eigener Arbeiten und gemeinsamer Referenzen
sowie die Anzeige und den Export von Modellläufen. Betriebswerkzeuge ergänzen
die Verwaltung. Prüfstand und offene Facharbeiten stehen im [Arbeitsstand](STATE.md).

- `scripts/laptop_schlafen.sh` versetzt den lokalen Linux-Rechenlaptop
  für den Transport in den Energiesparmodus.
- Adminpipeline mit eigener Ansicht für aktuelle und vorgesehene Läufe.
  Fortschritt je Rechenphase, Modellzeit, Wartegründe und Batchpositionen.
  Lesbare Lauftitel auch in Simulation und Ergebniswahl. Laufdetails und
  paarweiser Vergleich mit Kennzeichnung fehlender Angaben.
- Persönliche Registrierung per E-Mail und Alias mit Adminfreigabe. Private
  Arbeitsräume gehen vom Konto aus und nutzen zentrale, lesbare Ist-Referenzen.
  „Meine Arbeit“ bündelt die eigenen Szenarien, Rezepte, Simulationen und
  verfügbare Importe und Exporte. Bestehende Gruppenzugänge bleiben nutzbar.

- Arbeitsregeln um das generelle Verbot privilegierter Agentenausführung und
  Rechteproben ergänzt. Arbeitsstand/Roadmap konsolidiert, technische Exportprüfung
  als durchgeführt eingeordnet und Rechtevorfall von ungeklärten Thread-Aussetzern
  getrennt dokumentiert; spätere Hauptthreadantwort ausdrücklich festgehalten.
- Aussagegrenze des Oberflächenmodus in Wissenschaft, Webhilfe, Parameterhilfe
  und UTCI-Beschriftung präzisiert: bedingte Modellwerte bei vorgegebener Luft
  und Wind, Messgüte separat nachzuweisen. Keine Änderung der Berechnung.

- Erreichbarkeits-Watchdog mit getrennten Web-/Tunnelrollen, HTTP-/Metrikproben,
  Zeitabständen und CPU/RAM/I/O-Druck. Begrenzte Dienstneustarts nach Fehlerfolge,
  keine Eingriffe in PALM oder Netzwerkverbindungen. Eigener systemd-Nutzerwebdienst
  und Watchdogtimer als geprüftes Einrichtungspaket, Aktivierung separat.
- Gemeinsames Shellkommando `scripts/dienste.sh start|stop|neustart|status` sowie
  ausdrückliche einmalige Einrichtung. Vor bewusstem Stopp zuerst Watchdogs
  anhalten; keine PALM-Signale oder unkontrollierten Web-Doppelstarts.
  Korrekte Nutzerzuordnung auch beim sudo-Aufruf; ausdrückliche Auswahl über
  `--nutzer LOGIN` für Root-Shells ohne ursprüngliche Nutzerkennung.

- Private Szenarien mit beständiger Erstellerzuordnung, Pflichttyp und Tags.
  Sichtbarkeit und Bearbeitbarkeit je Zugang getrennt; gemeinsame Bearbeitung
  ausdrücklich durch Admin freigebbar, Ist unveränderlich. Automatische Szenarioversionen, Wiederherstellung als
  neue Kopie, Archivorganisation und Schutz fertiger Läufe vor Neustart.
- Admin-Ergebniskatalog für fertige Ergebnisse und Teilausgaben, einschließlich
  projektloser Alttests, mit Direktlinks, gefilterter Sammelfreigabe und Rücknahme.
  Altbestand bleibt innerhalb zulässiger Projekte lesend verfügbar.
  Assistent als erster Reiter im Bedienfenster. Redaktionelle
  In-App-Neuigkeiten mit getrenntem Entwurf, Vorschau und Veröffentlichung;
  lokale Lesemarkierung, kein E-Mail-Versand. Neue Betriebsanleitung in der Hilfe.

- Auch normale Rezeptassistenten schwebend und verschiebbar, mit erhaltener
  Kartennutzung und Szenariokopie. Gespeicherte Lernpfade als gekennzeichnete,
  schreibgeschützte Admin-Vorschau unter Simulation und aus dem Profileditor.

- Schwebender Bachelor-Lernpfad `bachelor_modellieren_2026`: Hotspot, Hypothese,
  Maßnahme, Befund/Prognose und Modellkritik. Verschieben, Verkleinern, Notizen,
  Selbstprüfung und Textexport; vorhandene Oberflächenpaare gezielt auswählen.
  Aufträge, Abschlusskriterien und Kartenaktionen im Admin-Baukasten editierbar.
  Profilvorlage zunächst ohne Projekt- oder Rechenfreigabe; keine Modellstarts.

- Anmeldelink `/anmelden#token=…`: vorhandene Token-/Cookie-Anmeldung im Browser
  übernehmen, URL bereinigen; persönliche Hinweisbestätigung bleibt erhalten.

- Admin → Profile → Assistent: eigener Lernpfad aus vorhandenen Bausteinen mit
  Auswahl/Reihenfolge, eigenen Überschriften, Aufgaben, Grafiken und Feldnamen.
  Profilgebundene Inhalte und erhaltene Einheiten; Rechte bleiben getrennt.
- Oberflächenrechnung vor LES; Entdecken ausschließlich mit Oberflächenrechnung,
  auch an der API. Keine Umstellung vorhandener Fälle oder laufender Prozesse.

- Fallbezogene GUI mit geführten Tabs, verständlichen Eingaben, Auswahllisten und
  Prüfung vor dem Speichern; gespeicherte Rezepte ohne JSON-Handarbeit als neue
  Fassung bearbeiten. Serverseitige Parameter-, Wetter- und Projektgrenzen.
- Drei anklickbare Abläufe mit vorhandenen Grafiken: Forschung, Unterricht
  und Entdecken. Einstieg über Simulation → Assistent, Logs als Untertab.
  Entdecken öffnet ebenfalls ein eigenes Fenster. Arbeitsablauf im Lehrprofil
  festlegbar; Beispielhof, eigene Ideen und wenige freigegebene Kartenaktionen.
  Neue Musterprofile bleiben ohne automatische Umstellung bestehender Zugänge.

- Neue Paketfälle speichern den vollständigen Domainzustand nach Maßnahmen.
  Fallbezogener GeoPackage-Export mit Rasterzellen, Gebäude-/Boden-/Wand-/Dachcodes,
  Bäumen und Materialtabellen; Domain-NetCDF sowie vollständiges NetCDF-Eingabearchiv
  mit Rezept, Meteo, PALM-Eingaben und Prüfsummen. Kein Nachbauen historischer
  Geometrien aus aktuellen Projekten; blockweises Schreiben ohne Modellstart.

- Rechnen zeigt das vorgelagerte Fallrezept vor dem Bau, mit JSON-Download und
  Auswahl gespeicherter Rezepte. Eingaben bauen und starten verwenden genau
  diesen Plan samt Hash; nachträgliche Formularänderungen benötigen ein neues Rezept.
  Die aktuelle Auswahl ist vorher als Vorschau lesbar; leere Details und unbrauchbare
  Aktionen bleiben verborgen. Batchrezepte sind hier lesend, doppelte Bauaufträge gesperrt.

- Abschaltbare Positions-/Wertablesung mit Zeigermarkierung in Schnitt- und Rasterkarten;
  beim Digitalisieren automatisch unterdrückt. Projizierte Koordinaten mit EPSG aus
  dem gespeicherten Fallraumbezug zusätzlich zu Modell-X/Y; Drehung/Puffer berücksichtigt.
  Rechtsklick kopiert Koordinaten, Einheit, Fall und Zeit ohne Zeichen-/Messpunktaktion.
  Alle drei Schnittachsen, Zusatz- und Vergleichskarten; keine Feldabfragen beim Ablesen.

- Gemeinsames vorgelagertes Fallrezept für Web, Projektbatch und CLI: vollständige
  Einstellungen vor Modellbau, eingefrorene JSON-Eingaben, Quell-/Rezepthashes,
  explizites Ausgabeprofil und festgehaltene Startkonfiguration. Reine Rezeptvorbereitung
  mit `--nur-rezept`, Bau über `--rezept`; Bauprotokoll und Ergebnisablage erhalten den
  Bezug. Keine Migration bestehender Fälle und kein Überschreiben gebauter Fälle.

- Laufkennzeichnung mit freiem Zweck und mehreren Tags beim Vorbereiten einfrieren;
  dynamische Kategorien/Filter, stabile Farben und sichtbar abgeleitete Altfälle.
  Metadaten je Pipelinefall aufklappbar, fehlende Rasterangaben erklärt.
- Profil-Untertabs, Nutzerformulare über Suchdropdown statt breiter Tabelle;
  Kontaktübersicht und Besuchsverlauf getrennt, Verlauf nach Nutzer und Zeitraum filtern.

- Adminseite mit Tabs Simulationen, Profile, Nutzerzugänge und JSON; Tastaturbedienung
  und ungespeicherte Eingaben bleiben beim Wechsel erhalten. Fallliste nach Domain
  gruppiert, Domain-/Inhaltsfarben mit Textlabels sowie kombinierte Filter ergänzt.
- Rein lesende Pipelineübersicht im Adminbereich: tatsächliche laufende/wartende
  Prozesse, geplante und vorbereitete Fälle, Archiv, Zweck und Empfehlung für
  den technischen Referenzvergleich. Keine Start-/Abbruch-/Löschaktionen.
- Gemeinsamer Ressourcenscheduler statt pauschaler Ein-Lauf-Sperre: physische
  Kerne minus zwei, real verfügbarer RAM und mindestens 20 % davon als Reserve,
  angenommene Speicherblöcke mit Zuschlag. Keine automatische Speicherbeendigung
  und keine Live-Abbruchtests. Laufende Altfälle unverändert; Git-Ergebnisablage
  gegen gleichzeitige Indexzugriffe geschützt. Keine neuen Laufzeitbenchmarks.
- Technische Referenzpakete: mittigen Ausschnitt bis 50 × 50 m aus vorhandenen
  Standortpaketen oder synthetischer Legacy-Geometrie erzeugen, ohne Skalierung
  oder Änderungen an laufenden Fällen. Herkunft, Quellprüfsummen und neues
  Dateimanifest; kein Modellstart und keine zugesicherte Rechenzeit.
- Referenzvertrag und paralleler Standort-Resolver: vollständige Momentaufnahme
  nach Maßnahmen, unveränderliche Raster/Metadaten, Herkunft und gemeinsame
  Materialverweise; keine produktive Umstellung und noch kein vollständiger Laufzustand.
- Feldweiser Transportvergleich sowie lesender, speichersparsamer Vergleich
  archivierter INPUT-Static-Driver. Reale Liebig-Befunde mit Dateihashes und
  klarer Trennung von Eingabeunterschieden, Maßnahmen und Ergebnisvalidierung.
- Materialhilfe: 29 Tiefenbeschriftungen berichtigt; übrige Cachewerte unverändert.
  OpenData-Rasterizer lädt alle 17 Materialcodes aus dem Kernkatalog; Codes 1–12 erhalten.
- Referenztests nach erkanntem unzulässigem indirektem Verfügbarkeitszugriff
  auf isolierte synthetische Fixtures umgestellt; Vorfall HG-T01 dokumentiert.
- Materialdatenbank Schema 0.2: zehn falsch skalierte hydraulische Vorwerte
  aus unveränderten Rohangaben korrigiert, getrennte Schichtbelege und Tiefenableitung,
  sechs normalisierte Eigenschaften der zweiten Pflanzenvariante und drei explizite
  Profil-Lücken. Literaturprüfstatus und Nullwertgründe je Eigenschaft; Wiederaufbereitung
  ohne externe Quellenzugriffe. 20 gezielte Tests und vollständige Schema-Prüfung bestanden.
- Gemeinsame Materialdatenbank für Entwicklung v2: vorhandene Materialien, Aufbauten,
  Boden/Wasser und Pflanzenprofile/-parameter aus aktuellen Projektlisten,
  PALM/palm_csd, SOLWEIG und eingefrorenem Legacy extrahiert; Quellen je Eigenschaft,
  Korrekturen, Modellreduktionen und Konsistenzbefunde dokumentiert. Bestehende
  produktive Adapter und GUI lesen weiterhin ihre bisherigen Parameterdateien.
- Zweite Oberfläche `granit_parktasche` mit derselben geschätzten Albedo 0,22;
  getrennte Auswahl und Kartenfarbe, übrige PALM-Pflasterparameter unverändert.
- Oberfläche `granit_fahrbahn`: geschätzte Albedo 0,22 für gemischtes Granitpflaster,
  übrige Werte aus der vorhandenen PALM-Pflasterparametrisierung (Typ 5). Über den
  bestehenden Katalog im Interface und als Albedo-Parameter im Static Driver verfügbar.
- Öffentliche Seite „Impressum und Datenschutz“ vor Tokenanmeldung, mit Pflicht-Checkbox
  zur Kenntnisnahme und serverseitiger Prüfung. LAN-Anmeldung bleibt unverändert.
- Besuchshistorie auf 90 Tage ab letztem Kontakt je Besuch begrenzt; Bereinigung
  bei Profilabfrage und Adminübersicht, aus Datei und Arbeitsspeicher, auch nach
  Neustart. Keine Änderung an Projekten, Simulationen oder Profilrevisionen.
- „Abmelden / Zugang wechseln“ beendet Nutzer-, Admin- und LAN-Sitzung im aktuellen
  Browser; Projekte und laufende Simulationen bleiben erhalten. Datenschutzentwurf
  für eigenständigen persönlichen Betrieb vorbereitet: Rechtsgrundlage und
  Interessenabwägung, Cloudflare-Standardverträge, bundeslandübergreifende Schulrollen
  und Minderjährigenschutz mit Primärquellen dokumentiert. Aufbewahrung technischer
  Serverprotokolle gesondert zu bestimmen.
- Nutzende können ihren eigenen Personen-/Gruppenzugang nach Bestätigung löschen.
  Andere Zugänge, Projektdaten und laufende Simulationen bleiben erhalten; die
  offenen Projektlizenzen gelten weiter. Löschung und Adminpflege nutzen dieselbe
  Dateisperre und atomare Speicherung.
- Tokenzugang bindet Personen/Gruppen an ein oder mehrere per Häkchen freigegebene
  Projekte mit festgelegtem Startprojekt und Startszenario;
  URL-Hash oder Browserzustand überschreiben diese Startzuordnung nicht. Weitere
  Projekte öffnen beim Wechsel mit `ist`, ihre Szenarien bleiben gemäß Profil nutzbar. Auch offene Profile erhalten
  die zusätzliche Projektgrenze an der API. Bestehende Tokens bleiben erhalten;
  Altzuordnungen ohne Projekt sind im Adminformular ergänzbar und bis dahin gesperrt.
  Adminübersicht „Zuletzt gesehen“ mit Kennung, Projekt und letztem Profilabruf;
  mit separater, atomar gespeicherter Besuchshistorie über Webserverneustarts hinweg.
  Öffnen oder Neuladen eröffnet einen Besuch; vorhandene Profilabfragen aktualisieren
  seinen letzten Kontakt. Manuell aktualisierbare Adminansicht, kein zusätzlicher
  Browser-Timer und keine Änderung der Profilrevision durch Kontaktzeitstempel.

- Optionaler individueller Tokenzugang (`KC_PUBLIC_MODE=1`): Kennung zu vorhandenem
  Unterrichtsprofil, zusätzliche Nutzertabelle im Adminbereich, POST-Anmeldung und
  separate signierte Cookies mit acht Stunden Laufzeit. Profilwechsel gelten bei
  der nächsten Anfrage; Entfernen und Tokenwechsel sperren bisherige Nutzersitzungen.
  Öffentlicher Start ausschließlich auf `127.0.0.1`, ohne Localhost-/LAN-Schlüssel-Umgehung.
  Standard-LAN-Modus, Ergebnisoberfläche und Laufverwaltung bleiben unverändert.
  ASGI- und isolierte Browsertests mit künstlichen Daten; kein Deployment oder Serverneustart.

- Schnittpanel im Expertenmodus für fertige LES-Fälle: XY/XZ/YZ und gespeicherte
  X/Y/Z-Positionen wählen, Zeitregler und Mittelwertschalter weiterverwenden.
  Die Auswahl steht oberhalb der Grafiken und ist einklappbar; geschlossen werden
  keine Schnittfelder geladen. Sperrhinweise unterscheiden Laufstatus, Oberflächenmodus,
  fehlendes Schnittmodul und fehlende Luftvolumenfelder in der gewählten 3D-Datei.
  Neue LES-Fälle geben u/v/w, Θ und q als Momentan- und Mittelwerte über die volle
  Rechendomain einschließlich Puffer und vollständiger Höhe aus. Die zunächst vereinbarte
  25-m-Grenze wurde am 17.11. aufgehoben; auch die Schnittanzeige zeigt alle gespeicherten
  nicht negativen Höhen. Keine horizontale Ausdünnung und keine Interpolation;
  ausdrückliche Begründung des Projektleiters: Die Kosten der Rechenzeit rechtfertigen,
  vollständige räumliche Ergebnisse auch für spätere Fragestellungen jenseits von UTCI
  und Schnittauswertung aufzubewahren ([ADR 0004](docs/adr/0004-vollstaendige-3d-ausgabe.md)).
  versetzte Komponentengitter bleiben erhalten. Bestehende Fälle werden nicht verändert.
  Leser, API und Oberfläche mit künstlichen NetCDF-Feldern geprüft; PALM-Endlauf mit
  dieser Ausgabeerweiterung noch nicht ausgeführt.

- Web: Steuerung am rechten Rand, Ergebnisse in der Mitte, Hof links. Einklappen,
  Spaltenbreiten und Zugrichtung des rechten Trenners an die neue Anordnung angepasst.

- Web: UTCI und Tₘᵣₜ bleiben beim Vergleich LES-Mittel gegen Oberflächen-Momentanwert
  sichtbar. Die Anzeige verwendet die bestehende Backendzuordnung statt einer abweichenden
  Namensprüfung; B ist gegebenenfalls als Momentanwert beschriftet. Dieselbe Prüfung gilt
  für den Tagesgang. Fehlende PT-/PALM-BIO-Größen werden nicht ersetzt.

- Web: Warnungen dunkelrot mit Warnsymbol; normale A/B- und Uhrzeitangaben im
  Simulationsvergleich ohne Warnformat. Bereits vorhandene Warnsymbole werden nicht verdoppelt.

- Web: Vergleichskarten, Vergleichstabelle und zusätzliche Expertenkarten folgen der
  Gruppenwahl: Komfort, Strahlung, Oberfläche, Luft, Energiebilanz. Die Auswahl von
  Größen und Mittel-/Momentanwerten bleibt unverändert.

- Web: Der Vergleich Ist gegen Maßnahme warnt nicht mehr allein wegen verschiedener
  Szenarionamen. Warnungen zu verschiedenem Rechenmodus, Wetterantrieb und Gitter bleiben bestehen.

- Web: „Eine Simulation“ heißt „Ausgewählte Simulation“. Im einfachen Modus bleiben
  die drei bisherigen Kartenplätze (UTCI/PT, Tₘᵣₜ, Oberfläche); nur „Erweitert“ ergänzt
  weitere Karten des Größenkatalogs mit Gruppenwahl, bestehenden Skalen, Zoom und Messpunkten.
  Profilrechte gelten weiterhin. Kartencontainer sind unabhängig von der Zoom-Verschachtelung;
  benannte aktive Profile erscheinen auch bei vollständig offener Auswahl im Titel.
  In Vergleichen bleibt eine noch fehlende Ausgabe zur gewählten Uhrzeit als Hinweis mit
  Analyse- beziehungsweise Variantenüberschrift sichtbar, ohne eine Kartenanfrage dafür.

- Web: Periodische Laufstatus-Abfragen laden keine Karten, Vergleiche oder Tagesgänge neu.
  Neue Ausgabezeitpunkte bleiben verfügbar, die gewählte Uhrzeit bleibt stehen. Aktive Wechsel
  von Szenario, Simulation, Vergleich, Reiter und Uhrzeit laden weiterhin automatisch.
  „Neu laden“ erneuert denselben gewählten Datenstand einschließlich Metadaten und Tagesgang.
  Statusabfragen teilen sich einen Timer; Abfragefehler erhalten die vorhandene Auswahl.
  Geschlossene Dropdowns bleiben auch mit langen Texten innerhalb ihrer Panels.

- Baumvorlagen und freie Parameter getrennt: Angehakte Vorlagen bleiben die Auswahl,
  auch wenn ihre Parameter verändert werden dürfen. Die Web-API prüft die ausgewählte
  Vorlage und PALM-Gattung weiterhin. Der gesamte Katalog wird nur über eine separate
  Freigabe geöffnet. RiekeBaum und ChristBaum stehen am Ende der Auswahllisten.

- Admin: alle Baumvorlagen des vorhandenen PALM-Katalogs ankreuzen und
  durchsuchen; Werte werden über den bestehenden PALM-Adapter aufgelöst. Gespeicherte
  eigene Vorlagen bleiben auswählbar. Eigene Neuanlagen sind optional.
  Bibliothekswerte sind in Liste und Auswahlboxen grün gekennzeichnet; die normale
  Gattungsauswahl zeigt ebenfalls die aufgelösten Werte.
  Im einfachen Modus erscheinen deutsche Anzeigenamen aus einer Lookup-Tabelle.
  Nach dem Abmelden geht es zurück zur Oberfläche. Der Profilname steht mittig in
  der Kopfleiste, gleich groß wie der Titel, normal gewichtet; die übrigen Schriftgrößen
  der Kopfleiste sind vereinheitlicht.

- Admin: Profilkopien erhalten bei leerer Kennung automatisch einen freien Namen.
  Eine Rückmeldung direkt am Kopierbereich nennt die Kopie und den noch nötigen Speicherschritt;
  Kopieren, Speichern und Neuladen sind im Browsertest abgedeckt.

- Unterrichtsprofile als JSON mit gesondertem Adminpasswort (`KC_ADMIN_PASSWORT`), Adminlink in der
  Menüleiste und Formularen für Darstellung, Unterrichtsauswahl und Rechte. Die API prüft Freigaben
  einschließlich Import, Kopieren und späterem Batchstart. Zunächst bleibt der offene Arbeitsmodus
  aktiv; bestehende Jobs und Rechenwege werden nicht umgestellt. Einfacher Modus mit weniger
  Erklärungstext und langen Tooltips, vorhandenen i-Grafiken und frei konfigurierbaren Werkzeugen.
  [Bedienung und Kompatibilität](docs/web/de/unterrichtsprofile.md).

- Punktmaßnahmen berücksichtigen die Drehung des Standortgitters: Baum und PALM-Baum setzen,
  bestehende Gebäude per Punkt ändern und überbaute Bäume bei Neubauten entfernen nutzen jetzt
  die vorhandene Rücktransformation von Welt- in Modellkoordinaten. Zuvor konnten gültige Baumpositionen
  fälschlich als „außerhalb des Gebiets“ abgewiesen werden. Regressionstests prüfen beide Drehrichtungen,
  Gebiet und Gebäude, überbaute Bäume sowie einen gerundeten Punkt bei 74,23° Drehung.

## 0.9.26 – 15.11.2026

- Ergebnisreiter neu geordnet: Eine Simulation (Vorgabe), Simulationen vergleichen, Maßnahmen vergleichen.
  Messpunkte erscheinen in allen Karten und lassen sich überall setzen; der Tagesgang steht in jedem Reiter, mit
  Vergleich wahlweise als „A und B“ oder „Unterschied A − B“.
- Ergebniskarten zoombar (Strg + Mausrad, Knöpfe −, +, ⟲); bei „Simulationen vergleichen“ steht der Tagesgang
  direkt unter der Mittelwerttabelle.
- Zentrale Dokumente im Wurzelordner: AGENTS (Regeln, versioniert; Lokales in `AGENTS.local.md`), ARCHITECTURE,
  SCIENCE, STATE (Arbeits- und Softwarestand zusammengeführt), DECISIONS (Index aller Entscheidungen); CLAUDE.md
  verweist auf AGENTS.md. `pruefe_dokumentation.py` prüft sie mit.
- Standort und Projekt getrennt (schlank, ohne Umzug; [Ablage](docs/ablage.md#standort-und-projekt)): Ein
  Projekt kann mit `"standort"` auf das Basismodell eines anderen verweisen und hat eigene Varianten, Klimafassungen
  und Ergebnisse; kuratierte Meteorologie und Pläne bleiben beim Standort. Anlegen mit **+ Projekt**.
- Plan als Zeichenvorlage: In „Hof bearbeiten“ lässt sich ein georeferenziertes GeoTIFF (z. B. aus dem
  QGIS-Georeferenzierer) hochladen und mit einstellbarer Deckkraft unter die Karte legen. Der Server prüft
  Koordinatensystem und Lage, legt den Plan mit Herkunft und Prüfsumme in `projekte/<p>/eingaben/planung/` ab
  und rechnet ihn auf das gedrehte Modellgitter um (`klimacheck_web/plan.py`, `/api/plan`). Der Plan ist nie
  Teil des Modells; abgezeichnet wird mit den vorhandenen Werkzeugen in die Szenario-JSON.
- Zoom in „Hof bearbeiten“ (+, −, Ganz, Strg + Mausrad, bis 800 %); der Plan wird dabei feiner nachgeladen.
- Spalten an den Rand klappen: „einklappen“ über jeder Spalte, ein Griff mit dem Namen bleibt stehen; dasselbe
  über „Felder“ in der Kopfzeile. Die übrigen Spalten nutzen die ganze Breite.
- Herunterladen je Fall (Knopf „Herunterladen“ bei den Ergebnissen, `klimacheck_web/lieferung.py`): abgelegte
  Ergebnisse als ZIP, Rohpaket über `lauf_paket.py packen` im Hintergrund, dann als tar mit Prüfsumme.
- Vergleiche mit Oberflächenläufen fragen Größen, die dem Vergleichsfall fehlen (Mittel, PALM-BIO), nicht mehr
  beim Server an, sondern sagen es gleich; Standorte ohne Projekt melden bei Plänen keinen Fehler mehr.

## 0.9.25 – 15.11.2026

- Parameterhilfe: alle Eingabefelder mit Mouseover und i-Fenster (Text, Quelle), Hilfe-Abschnitt „Eingaben erklärt“;
  eine Quelle `web/klimacheck_web/parameter.json` (`/api/parameter`).
- **Liebig-Absturz behoben** (SIGFPE `urban_surface_mod.f90:5097`): Gründach auf Stahldach macht die Kopplung Grün–Dach
  in PALM instabil. Unter Gründach nimmt der Treiber jetzt die Schichten des häufigsten unkritischen Dachsatzes
  (Entscheidung Projektleiter, Option B), ausgewiesen als Modellanpassung. Eingegrenzt mit `usm_bisektion.py`.
- **Fehler behoben, Gebäudeschichten aus Paket-Materialien (ENVI-met-Import: KAM Steinmühle, Liebig):**
  `building_thickness` enthielt die kumulierte Tiefe statt der Dicke je Schicht. PALM addiert die Werte selbst
  (`urban_surface_mod.f90`, Z. 2624–2645), die Wände und Dächer waren also zu dick und zu träge. Betroffen sind
  alle Fälle aus Paketen mit `materialien.json` (`kc_steinmuehle_ist_1`, `kc_steinmuehle_ist_ofl_1`,
  `kc_liebig_*`); OpenData Steinmühle (Gebäudetypen) nicht.
- Szenario-Paket je Fall: `fall_bauen.py` schreibt `<fall>_szenario_paket/` (GeoPackage der Maßnahmen, Bäume,
  Untersuchungsgebiet; GeoTIFF Zustand und Unterschied zur Basis; Manifest mit Prüfsummen). Fehler brechen den
  Fall nicht ab.
- Lauf- und Vergleichsbericht: `python -m klimacheck_web.bericht <fall> [--vergleich <fall_B>]`, einmalig, mit
  PALM-Namelist, Anpassungen, Kennzahlen und Prüfsummen.
- Ablage in drei Schichten (docs/ablage.md): Jeder fertige Lauf legt Bericht, Fallangaben, Szenario-Paket und
  Analysepaket in `projekte/<p>/ergebnisse/<fall>/` ab und trägt sie ins Daten-git ein (`klimacheck_web.ablegen`);
  Rohausgabe bleibt auf dem Server, Übergabe mit Prüfung über `lauf_paket.py`.
- Bodenfeuchte richtiggestellt: 0,25 m³/m³ ist der Startwert in allen Schichten (PALM-LSM: 8 Schichten,
  zusammen 2,93 m); im Vorlauf fest, danach prognostisch. Vorher stand „fest“.
- ENVI-guide-5.9.0-Beleg um General und Radiation Settings ergänzt.
- Oberflächenmodus: „Lufttemperatur 2 m“ war das Anfangsprofil (PALMs 2-m-/10-m-Diagnosen werden im Vorlauf
  nicht fortgeschrieben, `theta_2m*` überall 29,00 °C). Die Größe fehlt dort jetzt, die Rohausgabe ist so
  beschriftet; der Laufbericht nennt den Grund. UTCI des Oberflächenmodus war nicht betroffen (nutzt die
  vorgegebene Luft der untersten Höhe).

## 0.9.24 – 15.11.2026

- „Letzte Maßnahme zurücknehmen“ steht jetzt im Reiter „Maßnahmen“ (vorher „Szenario“).
- Konzepte: Untersuchungsgebiet `opendata_steinmuehle` ist `campus_edit` (Festlegung Projektleiter), das
  100 × 100-m-Quadrat nur noch Vorgabe für geführte einfache Projekte; Zonen-Markierung im Szenario `core`;
  Sonnensegel nicht als eigene Maßnahme.

## 0.9.23 – 15.11.2026

- PALM brach jeden Fall von `opendata_steinmuehle` nach Sekunden mit LSM0048 ab: Gehölz (`vegetation_type` 16,
  z0 0,25 m) liegt bei dz 1 m genau auf PALMs Grenze 0,5 · z_mo. Jetzt `allow_roughness_limitation = .T.` (in `&initialization_parameters`; zuerst falsch in `&land_surface_parameters`, PAC0247)
  (Entscheidung Projektleiter), und jede Begrenzung wird sichtbar: `fall_bauen.py` prüft vorab
  (`palm_treiber.rauigkeit_begrenzt`), schreibt `palm_anpassungen` in `<fall>_fall.json` und ins Log, die Oberfläche
  zeigt „⚠ PALM-Anpassung“ in der Fallliste und bei den Ergebnissen.
  [Methode, Abschnitt 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang)

## 0.9.22 – 15.11.2026

- Webserver: Lesezugriffe auf NetCDF-Dateien laufen nacheinander (Sperre in `ergebnisse.py`). „Simulationen
  vergleichen“ schickt viele Anfragen zugleich, FastAPI bearbeitet sie in mehreren Threads; netCDF-C/HDF5 sind dafür
  nicht ausgelegt, der Server brach am 15.11.2026 dabei zweimal ohne Traceback ab. `web/starten.sh` setzt
  `PYTHONFAULTHANDLER=1`, damit ein solcher Absturz künftig den Python-Stack zeigt.

## 0.9.21 – 15.11.2026

- Ergebnisse im Oberflächenmodus: „Wind“ zeigt den vorgegebenen 10-m-Wind des Meteo-Profils (einheitlich), mit dem
  auch die UTCI dieses Modus gerechnet wird. Vorher zeigte die Karte u_xy/v_xy der festen 1,5-m-Ebene: im Vorlauf nur
  das Startfeld (PALM `time_integration_spinup.f90` setzt u, v nur in der ersten Schicht über den Oberflächen und
  danach zurück) und über höherem Gelände Füllwerte (grau). Der Vergleich LES gegen Oberfläche zeigt bei Wind damit
  „LES 1,5 m minus Vorgabe“.

## 0.9.20 – 15.11.2026

- Gesamtreihe und Kalender: `reihe_bauen.py … --ganz` baut eine Quelle ganz (z. B. ein TRY-Jahr); unter „Wetter“
  zeigt „Kalender“ die Tage nach Herkunft und Nutzbarkeit, ein Klick wählt den Tag. Der Fall schneidet Vortag bis
  Folgetag aus (`klimacheck_core.antrieb.reihe_ausschnitt`) und mittelt die Richtung für PALM über den Tag.
  Gebaut: TRY 2015 und 2045 extremer Sommer für Steinmühle und Liebigstraße.
  [Antrieb, 4.10](docs/palm/antrieb-wege.md#410-gesamtreihe-und-kalender)
- Mindestwind je Fall (`wind_min`, Oberfläche und Projektrezept), die Reihe bleibt unverändert.
- Behoben: „Simulation starten“, „Nur vorbereiten“ und im Browser angelegte Batches brachen ab. Seit 0.9.17 fehlte
  dem Anfragemodell das Feld `ensemble`, seit 0.9.18 verdeckte eine zweite Funktion `_reihe` im Server die
  Übersetzung der Messreihen-Kennung. Die Server-Tests laufen ohne FastAPI nicht; neue Quelltextprüfung
  `web/tests/test_struktur.py` läuft immer. Batches aus `projekt.py` waren nicht betroffen.
- Messreihen-Kennung wird geprüft, ohne alle Reihen zu lesen (Gesamtreihen sind einige MB groß).

## 0.9.19 – 15.11.2026

- Schwachwind: Meteo-Profile mit Wind 0 (windstill) werden angenommen; Beispiel `heiss37_still`. Die Oberfläche zeigt
  bei Messreihen, in wie vielen Stunden der Wind auf den Mindestwind angehoben wurde und die feste Richtung für PALM.
  Erklärung, Grenze und Probe in [Antrieb, Abschnitt 4.9](docs/palm/antrieb-wege.md#49-schwachwind-und-windstille).
  LES bei Windstille ist noch nicht geprüft.
- Projektrezept: Klima `art: messung` kann statt eines Antriebsrezepts eine fertige Reihe nennen (`reihe`, z. B. aus
  `reihe_bauen.py try`).
- Rechenprofil `les_mittag` (LES 12–15 Uhr Ortszeit) für kurze Stabilitätsproben.
- Bodenfeuchte bleibt fest 0,25 m³/m³; begründet in Abschnitt 4.9.

## 0.9.18 – 14.11.2026

- Client-Server im lokalen Netz: Webserver und PALM auf dem Rechenrechner, Browser auf einem anderen Rechner.
  `web/starten.sh` liest `KC_HOST` (Vorgabe 127.0.0.1) und `KC_PORT`; mit einer anderen Adresse nur mit
  Zugangsschlüssel `KC_ZUGANG`, den `install/04_klimacheck.sh` erzeugt (Umgebungsdatei jetzt nur für den
  Besitzer lesbar). Anmeldeseite `/anmelden`, Cookie mit abgeleitetem Merkmal, Kopf `X-KC-Zugang` für
  Skripte (`klimacheck_web/zugang.py`); der Rechner selbst braucht keinen Schlüssel.
- Log: auf einem anderen Rechner „Herunterladen“ (`GET /api/lauf/log/datei`) statt „Im Editor öffnen“.
- Anleitung [Netzbetrieb](docs/web/de/netzbetrieb.md), auch in der Hilfe.
- `site/gemeinsam/scripts/try_holen.py`: TRY-Kachel für einen Ort mit dem eigenen DWD-Konto aus dem Klimaberatungsmodul
  holen und mit Herkunft ablegen (REST-Ablauf des Portals, gelesen 15.11.2026).
- Antrieb aus Testreferenzjahr und eigener CSV: `site/gemeinsam/scripts/reihe_bauen.py` (`try`, `csv`); Windrichtung je
  Stunde im Protokoll; Ablage der Rohdaten und Pflichtangaben in [Antrieb: Wege, Bedarf, Adapter](docs/palm/antrieb-wege.md).
- Messreihen in der Oberfläche: „Wetter“ bietet neben den Idealtagen die mit `antrieb_bauen.py` gebauten Messreihen
  an (`GET /api/messreihen`, `/api/messreihe/tag`), mit Herkunft, Tagesgang der gemessenen Werte und Tag auf den
  Messzeitraum begrenzt; für einzelne Läufe und Batches. Befehlsblock unter den Maßnahmen zugeklappt.
- `projekt.py faelle` setzt nach einem Abbruch fort: fertige und schon eingeplante Fälle werden übersprungen,
  der Rest kommt in einen neuen Durchgang; Batchnamen über 32 Zeichen werden mit Prüfsumme gekürzt (vorher
  scheiterten lange Namen wie `<batch>_<szenario>_<klima>_<rechnung>`).
- Batches rechnen nacheinander, auch wenn mehrere gleichzeitig gestartet sind: Sperre `KC_BATCHES/.rechner.lock`
  (`flock`) für die ganze Dauer eines Batches; vorher konnte ein wartender Batch in die Pause zwischen zwei
  Fällen eines anderen (pmeteo, Fallbau) springen.
- Belag-Erklärung für Pflanzen und offenen Boden: Bestandeswiderstand, wirksame Blattfläche, Wärmeeindringzahl
  des Bodens nach Bodenfeuchte (PALM `soil_pars` und Bodenformeln, `scripts/palm_materialwerte.py`).
- Publikationsstrategie (internes Archiv): Demonstrationsfall auf `opendata_steinmuehle` mit Szenarien
  `dc_*` (`site/gemeinsam/scripts/demo_szenarien.py`), Beitrag und KI-Offenlegung.

## 0.9.17 – 14.11.2026

- Erklärungen zu den Maßnahmen: Themen Vegetation (Stufe 1), Baum (Stufe 2), PALM-Baum (Stufe 3) und
  Begrünung mit Schemazeichnung; Knöpfe „i“ an den Eingabefeldern der Werkzeuge und eine Zeile
  „Erklärungen“ unter den Werkzeugen (Belag, Vegetation, Baum, PALM-Baum, Begrünung, Gebäude).
- Rechenprofile `les_rauschen_e1/e2` (andere Zufallsfolge, `ensemble`) und `projekt.py faelle --szenario`;
  `meteo_richtungen.py` legt Meteo-Profile je Anströmrichtung an.

## 0.9.16 – 14.11.2026

- Ergebnisse in drei Reitern: „Maßnahmen vergleichen“, „Simulationen vergleichen“ (neu: alle Größen des
  Katalogs als A, B, A − B mit gemeinsamer Skala, Tabelle mit Mitteln, Perzentilen, UTCI-Anteil stark),
  „Eine Simulation“. Reiter im Link.
- Export für QGIS (`klimacheck_web/export.py`, `POST /api/export`, Knopf „Für QGIS exportieren“,
  `site/projekt.sh <projekt> export`): GeoTIFF je Größe mit einem Band je Uhrzeit und Lage aus dem
  Standort (auch gedreht), Unterschied zum Vergleich, QML-Stil mit fester Skala, Messpunkte als GeoPackage,
  Tagesgänge als CSV, LIESMICH.txt.
- `ergebnisse.entsprechung` (Vergleichsgröße) gemeinsam für Server und Export.

## 0.9.15 – 14.11.2026

- UTCI der LES ohne Maskenausgabe (Vorschau laufender Läufe, gerettete Läufe): aus den geländefolgenden
  Diagnosen `ta_2m*`, `qv_2m*`, `wspeed_10m*` statt aus der festen 1,5-m-Ebene, die über höherem Gelände im
  Boden liegt (Steinmühle: Karte fast nur grau). Reihenfolge: Maske 1,5 m, sonst Diagnosen, sonst feste Ebene.
- Rückfragen (Löschen, alle Messpunkte entfernen) im Fenster statt `confirm()`, das der eingebaute Browser
  der Desktop-App nicht anzeigt; „Alle entfernen“ tat dort deshalb nichts.
- Sand: PALM-Albedotyp 11 „desert, sandy“ (0,43) statt der Vorgabe für offenen Boden (0,08), über das neue
  Katalogfeld `palm_pars` (je Zelle `vegetation_pars`, `palm_treiber.pids_felder`).
- Belags-Erklärung: Wärmeeindringzahl √(λ·ρc) im Vergleich und Schichtaufbau bis 3 m aus den PALM-Tabellen.
- „Maßnahmen vergleichen“ nennt leere Karten statt „Spanne Infinity“.

## 0.9.14 – 14.11.2026

- Beläge erklärt: Knopf „i“ neben „Material“ mit Text in einfachen Worten und Balkenvergleich (Albedo,
  bei Belägen Wärmeleitung) aus den Werten, die PALM für den zugeordneten Typ nimmt; Hilfe-Abschnitt
  „Beläge erklärt“ mit Tabelle. Werte aus dem PALM-Quelltext mit `scripts/palm_materialwerte.py`
  (`web/klimacheck_web/materialien_palm.json`, `GET /api/materialwerte`).

## 0.9.13 – 14.11.2026

- Gebäude digitalisieren: Maßnahmen `gebaeude` (Neubau mit Höhe, PALM-Gebäudetyp 1–6, Wand-/Dachsatz
  aus den Paket-Materialien), `abriss` (Gebäudezellen werden Boden) und `gebaeude_aendern` (ganzes
  zusammenhängendes Gebäude); in der Oberfläche die Werkzeuge Neubau, Abriss, Gebäude ändern.
- Flächen auch als Polygon (`polygon`, Strahlverfahren), in der Oberfläche Ecken klicken, Doppelklick
  schließt; gilt für Neubau, Abriss und „Belag Fläche“.
- Erklärfenster und Hilfe: Thema „Gebäude“ mit Grafik.

## 0.9.12 – 14.11.2026

- Puffer-Vorgabe Faktor 2 statt 5 (Festlegung Projektleiter 14.11.2026: läuft stabil, Burntest D
  `kb_d_r180_ist_les` über 459 LES-Minuten, und schneller). Weboberfläche, Rechenprofile
  (`les_standard`, `oberflaeche_standard`), Batch- und Laufzeitschätzung; Anleitung und Methode.
  `kerne_test.sh` folgt, sobald der laufende Kerntest beendet ist.

## 0.9.11 – 14.11.2026

- „Maßnahmen vergleichen“ (bisher „Varianten gegen Basis“) ist die Hauptansicht: direkt unter der
  Auswahl, offen, lädt selbst, Karten größer (zwei je Reihe), Lernziel je Variante. Basis ist der
  Ist-Zustand mit Modus und Wetter der gewählten Simulation; vorgewählt sind alle Varianten mit
  gleichem Modus und Wetter.
- „Vergleich mit Simulation“ und „Zeigen“ nur noch mit „Erweitert“ (zwei beliebige Simulationen,
  etwa LES gegen Oberflächenmodus); ohne „Erweitert“ zurückgesetzt.

## 0.9.10 – 14.11.2026

- Erklärfenster „i“ neben den Auswahllisten der Ergebnisgrößen und in den Kartentiteln: Text in
  einfachen Worten und Schemazeichnung je Thema (UTCI, PT, T_mrt, Oberfläche, Luft, Wind,
  Energiebilanz, Bodentemperatur). Quelle `groessen.json` (`themen`, je Größe `thema`), Grafiken in
  `static/groessen/*.svg`, ausgeliefert über `GET /groessen/<name>.svg`. Die Hilfe hat dazu den
  Abschnitt „Größen erklärt“.

## 0.9.9 – 14.11.2026

- Fehler behoben: Mit einem Vergleich im Oberflächenmodus brach jeder Tagesgang an Messpunkten und
  Flächen ab („Größe 'utci_av' nicht in der Ausgabe“), weil der Vergleich keine 30-min-Mittel hat.
  Jetzt nimmt der Vergleich den Momentanwert; fehlt die Größe ganz, kommt der Tagesgang ohne
  Vergleich mit Hinweis. Gilt auch für die Unterschiedskarten.

## 0.9.8 – 14.11.2026

- Rohausgabe (Erweitert) eindeutig bezeichnet: Lage (Ebene über dem tiefsten Punkt, geländefolgend,
  Oberfläche bzw. 2 m/10 m) und Zeitbezug (Momentanwert oder 30-min-Mittel) statt „Schnitt“ und
  „Schnitt, Mittel“; Tabelle der Zusätze in der Anleitung.

## 0.9.7 – 14.11.2026

- Bodentemperatur nach Tiefe im Tagesgang (erster Messpunkt, alle Ausgabezeiten, Vergleich
  gestrichelt, CSV). Neue Fälle geben dafür in beiden Modi die 3D-Ausgabe `t_soil` aus
  (`fall_bauen.py`); `POST /api/ergebnis/tiefe`. Wandtemperaturen nach Tiefe bleiben aus (Größe der
  Ausgabe), siehe CityTherm-Bewertung Punkt 5.

## 0.9.6 – 14.11.2026

- Varianten gegen Basis: eine Größe für mehrere Varianten nebeneinander, jede als Unterschied zur
  Basis zur gleichen Ortszeit, gemeinsame Skala (fest oder 98. Perzentil aller Karten).

## 0.9.5 – 14.11.2026

- Größenkatalog mit Gruppen und Erklärungen: Die Auswahllisten der Ergebnisgrößen sind nach Komfort,
  Strahlung, Oberfläche, Luft, Energiebilanz und Rohausgabe gegliedert; jede Größe hat einen
  erklärenden Text für Nicht-Meteorologen als Tooltip (`groessen.json`, Felder `gruppen`, `erklaerung`).

## 0.9.4 – 14.11.2026

- Beschreibung und Lernziel je Szenario (`beschreibung`, `fokus` in der Szenariodatei,
  `POST /api/szenario/beschreibung`); das Lernziel steht bei der Simulation in der Ergebnisansicht.
- Ansicht in der Adresse: Standort, Szenario, Simulation, Vergleich, Anzeige, Skala, Mittel und
  Uhrzeit stehen nach `#` in der URL; „Link kopieren“ legt den Link in die Zwischenablage.

## 0.9.3 – 14.11.2026

- Feste Farbskalen je Größe, eigene Skala für Unterschiede, Schalter „aus den Daten“ (2.–98.
  Perzentil); Katalog `web/klimacheck_web/groessen.json` (Festlegung, vorläufig).
- Energiebilanz der Oberfläche im Tagesgang (Strahlungsbilanz, fühlbar, latent, Boden), auch in der
  Vorschau; neue Fälle geben dafür zusätzlich `ghf*` aus.
- Vorschau gegen PALM geprüft: Die mit `ausgabe_retten.sh` erzeugte NetCDF-Datei von
  `kc_steinmuehle_ist_3` (combine_plot_fields) und die eigene Lesung der Binärdateien weichen um
  höchstens 1,5·10⁻⁵ K ab (Rundung auf float32).

## 0.9.2 – 14.11.2026

- Vorschau laufender und abgebrochener PALM-Läufe: Die xy-Schnitte werden aus den Binärdateien
  `PLOT2D_XY_*` zusammengesetzt (`web/klimacheck_web/vorschau.py`, Format nachgelesen in PALM 25.10.1,
  Test mit nachgebauter Ausgabe). Bisher zeigte die Oberfläche während einer LES nichts.
- Fortschritt je Phase (Vorlauf, LES) mit Restzeit aus dem beobachteten Tempo; bisher zählte der
  24-h-Vorlauf mit, und eine LES stand ab Beginn über 70 %.
- `validation/palm/les_tag/ausgabe_retten.sh`: Ausgabe abgebrochener Läufe mit PALMs
  `combine_plot_fields.x` nach NetCDF retten.
- Kernregel: physische Leistungskerne (Hybrid: nur P-Kerne), Zweierpotenz, höchstens `KC_KERNE`, ohne
  Erkennung 8 (`core/klimacheck_core/laufzeit.py`); `validation/palm/kerne_test.sh` misst, ob mehr
  Prozesse lohnen.
- Hinweistext der Karten berichtigt, Karten unten bündig.
- Zwei veraltete Tests berichtigt (UTCI-Windgrenze, Baumbibliothek für Acer); sie scheiterten nur
  auf hal2, wo pythermalcomfort und palm_csd vorhanden sind.

## 0.9.1 – 14.11.2026

- Planung eines eigenen Kerns: Der Plan ruht, ist aber nicht aufgegeben (Projektleiter). Sein
  Diskussionsstand steht in `legacy/planung-eigener-kern/README.md` (nur im privaten Repository):
  Modellziel, ROADMAP, Umsetzungsfolge, Ausbauliste, Kurzbericht (vor und nach der PALM-Priorität),
  Modulplanung des Kerns, Prüfplan, Ziel der Oberfläche. Die Verlaufshinweise aus 0.9.0, die den Plan
  als abgelöst bezeichneten, sind zurückgenommen.
- Pilotimport HE/NRW gelöscht statt nach `legacy/` verschoben (git-Verlauf vor `e38e93b`).
- Erster Bau von `opendata_steinmuehle` mit dem Projektläufer auf hal2 (Datenordner `6044a23`).

## 0.9.0 – 14.11.2026

Erster konsistenter Stand nach dem Neustart vom 10.11.2026 (Commits `v0.8-frozen..` bis zu diesem
Eintrag).

**Rechenkern und Methode**
- PALM 25.10.1 als Rechenkern ([ADR 0002](docs/adr/0002-palm-vorrang.md)): LES-Tagesgang über
  Offline-Nesting mit PALM-meteo und Oberflächenmodus ([ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md),
  [Methode](docs/palm/methode-les-tagesgang.md)); Puffer-Faktor 5, LES-Fenster nach Sonnenhöhe,
  `winddamp` aus.
- Antrieb ideal (Meteo-Profil wie ENVI-met Simple Forcing) oder gemessen (Station plus DWD-Strahlung
  und -Druck, Strahlung `external` in der LES); Wassertemperatur Pflicht.
- Geländefolgende Ausgabe (Maske, 2-m/10-m-Diagnosen), Lufttemperatur 2 m, Gitter über Gelände.
- UTCI von KlimaCheck in beiden Modi, T_mrt aus dem Strahlungsmodell; Schattenwurf ohne PALM-Lauf.
- PALM-Bäume über palm_csd mit Baumbibliothek (nur mit Literatur); Fassaden- und Dachbegrünung.

**Standorte und Projekte**
- Standortpaket ([spec](spec/standortpaket.md)) als einzige Schnittstelle; gedrehte Pakete.
- Basismodelle aus offenen Daten (Hauptweg: Landesadapter Hessen und NRW mit Quellenrezepten, QGIS)
  oder aus ENVI-met (Sonderweg: INX über Parameterlisten, Lage einpassen).
- Projekte im Datenordner `KC_DATEN` mit eigenem git-Verlauf und Prüfsummen
  ([Ablage](docs/ablage.md)); Projektläufer `site/projekt.sh` (laden, hof, basis, klima, faelle,
  vergleich). Projekte: `liebig`, `steinmuehle` (ENVI-met), `opendata_steinmuehle` (offene Daten).
- Alle Pakete in EPSG:25832.

**Weboberfläche** (vorher als 0.2–0.7 gezählt, zuletzt 0.6.1)
- Szenarien, Meteo-Profile, Modus LES oder Oberfläche, Batches, Ergebnisse mit Messpunkten,
  Tagesgang und Differenzkarten; Expertenansicht mit allen Ausgabegrößen; alle ausgeführten Befehle
  im Erweitert-Modus; Projektablage vor Altablage.

**Prüfung und Betrieb**
- Burntest (Robustheit, Rauschen, Sensitivität, Modusvergleich), Stufe A gerechnet, nicht ausgewertet.
- Installation auf anderen Rechnern (`install/`), Installationsprüfung mit Projekten.
- Laufzeitschätzung, Daten- und Arbeitsordner je an einer Stelle (`core/klimacheck_core/{laufzeit,ablage}.py`).
- Lizenz: Code AGPL-3.0-or-later, Doku CC BY 4.0.
- Aufgeräumt: LES-Versuchsskripte gelöscht.

**Grenzen dieses Stands:** nicht gegen Messungen geprüft; Strahlung im Oberflächenmodus wolkenlos
(PALM-Vorlauf); Download-Weg ohne Geländemodell; Installation auf einem frischen Rechner nie ausgeführt.
