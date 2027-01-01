# ARCHITECTURE – verbindlicher Aufbau

Kurzfassung der Architektur. Einzelheiten stehen in den verlinkten Dokumenten. Begründungen und
verworfene Alternativen: [DECISIONS.md](DECISIONS.md). Was davon umgesetzt ist: [STATE.md](STATE.md).

Die Beschreibung gilt für die laufende Entwicklung von **KlimaCheck 0.3** auf
dem öffentlichen Zweig `main`. Den Umfang der Versionen führt der
[Changelog](CHANGELOG.md#03--in-entwicklung).

## Grundsatz

KlimaCheck ist ein Bildungs- und Planungswerkzeug um **PALM** als Rechenkern
([ADR 0002](docs/adr/0002-palm-vorrang.md)). KlimaCheck baut Eingaben, startet, verwaltet und wertet aus; es
bereitet Wetterantrieb, Initialisierung, Standort und Vegetation auf und
leitet Auswertegrößen ab. PALM löst Strömung, Energiebilanz und Strahlung.
KlimaCheck ergänzt dazu fallbezogene PALM-Quelltextkorrekturen für LES.
[SCIENCE](SCIENCE.md) · [Eigene Verfahren](docs/palm/eigene-physik.md)
· [PALM-Quelltextkorrekturen](docs/palm/palm-source-corrections.md).

Die vorgelagerte `projekt.json` plant Fälle. Jeder neue Einzel-/Batchfall
verwendet vor dem Modellbau ein vollständiges `<fall>_rezept.json`, geprüft durch
`core/klimacheck_core/fallrezept.py`. Recheneinstellungen, Eingabestand,
Ausgabeprofil, Startkonfiguration und organisatorische Kennzeichnung sind darin
gebunden; Web, Projektbatch und CLI verwenden denselben Fallbauer. Das spätere
`_fall.json` protokolliert die Ableitungen und den Rezepthash.
Vertrag: [Fallrezept](spec/fallrezept.md). Die Adminpipeline liest diese Metadaten
und leitet fehlende Altangaben sichtbar ab, ohne etwas zurückzuschreiben.

Das Fallformular steht unter **Simulation planen**. Forschung, Unterricht und
Entdecken nutzen denselben Rezeptvertrag. „Als Kopie bearbeiten“ übernimmt
die Einstellungen und löst die Eingaben für einen neuen Fall auf.
„Unverändert wiederholen“ verwendet die gebundenen Eingaben der Vorlage.
Die API prüft Profil-, Projekt- und Wetterrechte erneut.
[Bedienung des Fallformulars](docs/web/de/anleitung.md)

Profilgebundene Lernpfade können dieselben Text-/Grafikbausteine als schwebende,
nicht modale Aufträge mit Abschlusskriterien, Kartenaktionen und lokalen
Lernnotizen nutzen. Dieser Lernmodus erzeugt und startet keine Fallrezepte;
Simulation und Lernfortschritt bleiben getrennt. [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md).

Neue paketbasierte Fälle frieren zusätzlich den Standort nach Maßnahmen als
`<fall>_domain.nc` ein, per Hash im Bauprotokoll gebunden. QGIS-Export entsteht
daraus, ohne aktuelle Projektdaten nachzuladen. Das vollständige NetCDF-Eingabearchiv
bündelt vorbereitete PALM-Eingaben, Meteo und Fallsteuerung; Ergebnisdaten bleiben
getrennt. Vertrag: [Modellexport](spec/modellexport.md).

Die reguläre [Schattendachmaßnahme](docs/palm/schattendach.md) verwendet
eigene Höhen-/Aufbauraster, die Paket-, Domain- und GeoPackage-Export erhalten.
Der PALM-Adapter ergänzt bei vorhandenen Dächern die 3D-Gebäudegeometrie
mit Typ 7 und freiem Luftraum darunter; ohne Dächer bleibt der 2D-Export erhalten.

## Stränge und Schnittstellen

| Strang | Ordner | Aufgabe | darf importieren |
| --- | --- | --- | --- |
| A Kern | `core/klimacheck_core` | Standortpaket lesen, statischer Treiber, Vegetation, Szenarien, Antrieb, Gitter, UTCI, Ablagepfade | nur sich selbst |
| B Standort | `site/` | Landesadapter (offene Daten HE, NRW), Standort- und Antriebsrezepte, Projektläufer, Datenmanifest | `core`; das Sprachmodul aus `web` für Ausgaben; der Projektläufer zusätzlich `web` (Batch, Export) |
| C Oberfläche | `web/klimacheck_web` | Weboberfläche, Batchläufer, Ergebnisse, Berichte, Ablegen, Herunterladen | `core`; dazu `fall_bauen.py` aus dem Fallbau (Import in `speicher.py`) und die Landesadapter aus `site/` als eigene Prozesse (OpenData-Import, `opendata.py`) |
| Fallbau | `validation/palm/les_tag` | `fall_bauen.py`: PALM-Treiber, Namelist, PALM-meteo-Konfiguration | `core`; das Sprachmodul aus `web` für das Baulog |

- **Schnittstelle zwischen Standort und Kern** ist das Standortpaket. Seine
  Raster verwenden das in `paket.json` angegebene Koordinatensystem. Die
  Paketdatei beschreibt auch Lage und Drehung. Eigene Materialsätze stehen in
  `materialien.json`. [Vertrag des Standortpakets](spec/standortpaket.md)
- **PALM, PALM-meteo und palm_csd** (GPL-3.0) stammen aus dem gebundenen
  PALM-Quellstand 25.10.1 (`d0c15822`) außerhalb des Repositorys. Der Installer
  wendet die PALM-meteo-Patches aus `install/patches/` an. Für LES erstellt
  KlimaCheck fallbezogene PALM-Quellkopien in `USER_CODE/`. Der Bau protokolliert
  die angewandten Änderungen und ihre Prüfsummen.
  [PALM-Quelltextkorrekturen](docs/palm/palm-source-corrections.md)
- `legacy/` (v0.8) ist eingefroren ([ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md)); veröffentlicht ist davon nur
  `legacy/klimacheck-v0.8/app/geometry.json` (Quelle des Legacy-Hofs, `validation/palm/legacy_standort.py`).

### Gemeinsamer Materialbestand (Entwicklung v2)

Der integrierte [Materialeditor](spec/materialeditor.md) trennt die mitgelieferte
Systembasis und Nutzerfassungen unter `KC_DATEN/gemeinsam/materialien/`.
Bei gleicher stabiler Kennung gewinnt die Nutzerdefinition vollständig; ohne
Anpassung gilt die Systembasis. Speichern ersetzt nur `entwurf.json` je Kennung
mit einem Bearbeitungszähler, ohne neue Hashrevision. Alte Hashrevisionen bleiben lesbar.
Die Bibliothek ändert keine Zuordnungen automatisch.
Szenariomaßnahmen binden vollständige Eintragsstände; ältere Zuweisungen enthalten bereits Prüfsummen.
`materialprofile.py` übersetzt diese in Paket-Materialsätze. Web und CLI
verwenden denselben Szenariokern. Das Bauprotokoll nennt die eingesetzten
Revisionen; alte Fälle laden keine aktuellen Bibliothekswerte nach.

Neue Materialzuweisungen enthalten den vollständigen gewählten Arbeitsstand ohne
Revisionshash. Beim Auflösen erzeugt der Kern die Prüfsumme für die Modellumsetzung;
der Fallbau hält sie im konkreten eingefrorenen Simulationsfall fest. Flüchtige
Vorschauprüfsummen sind keine gespeicherten Bibliotheksrevisionen.
Der Webeditor hat keinen Schreibweg zur Originaldatenbank. Fachliche Systemkorrekturen
bleiben der begründeten, quellenbelegten und versionierten Adminpflege vorbehalten.

`core/klimacheck_core/materialdatenbank.json` führt vorhandene Stoffe, Aufbauten,
Boden/Wasser und 1D-/3D-Pflanzen in einem Datenmodell mit Herkunft je Eigenschaft
zusammen. Projektkorrekturen, Modellzuordnungen und ursprüngliche Angaben bleiben
nachvollziehbar. Die JSON-Datei ist die gepflegte Quelle ([DECISIONS](DECISIONS.md) 07.12., 11.12.2026);
das frühere Archivwerkzeug `materialdatenbank_extrahieren.py` ist am 29.12.2026 entfernt;
Vertrag: `spec/materialdatenbank.schema.json`; Umfang, Belege und Inkonsistenzen:
[Materialdatenbank](docs/materialdatenbank.md).

Ziel (Festlegung 21.11.2026): Die Datenbank wird der einzige gepflegte Ort aller
Parametrisierungen; PALM ist das Referenzsystem und hat Vorrang. Werte anderer Modellfamilien
(SOLWEIG, MITRAS als Beispiel) sind eigene Kalibrierungen und werden nicht 1:1
übertragen; ein leichter eigener Kern oder SOLWEIG soll später dieselbe Parametrisierung lesen.
Seit 07.12.2026 ist die Datenbank die einzige Quelle der Materialwerte (ADR 0006, Entscheidung 9). Sie
enthält PALM-Tabellen mit Zeilenbeleg, SOLWEIG, Katalog, Legacy, Projektannahmen (`annahme:`), Baumwerte mit
Literaturbeleg und die belegten Projektmaterialien als flache Einträge (`material:`, `aufbau:`, `boden:`,
`pflanze_1d:`). Lader, Werte und Vorrang: `core/klimacheck_core/materialbestand.py`. Fallbau
(`palm_treiber.py`: Albedotypen, Vegetationsrauigkeit, Fensteranteil, Belagaufbau), Baumgenerator (`palm_baum.py`),
Weboberfläche, Laufmappe und Hilfe lesen von dort; der Belagkatalog verweist mit `db:<Kennung>#<Eigenschaft>` auf
Einträge. Ein Test meldet Materialwerte, die im Code stehen statt in der Datenbank.

Schema 0.2 unterscheidet die Ersterstellung aus allen Quellen (17.11.2026, im git-Verlauf) und die spätere
Aufbereitung des gespeicherten Bestands ohne externe Quellenzugriffe; eine neue PALM-Version wird mit `--palm`
verglichen und nur bewusst übernommen. SI-Vorwerte,
Schichtbelege, Varianten und offene Literatur-/Normalisierungsfragen werden dabei
explizit geprüft beziehungsweise ausgewiesen; fehlende Daten werden nicht ersetzt.

Die zusätzliche API `core/klimacheck_core/referenzzustand.py` friert den Standort
nach Maßnahmen als unveränderliche Referenzstufe 0.1 ein. Sie wird nicht durch
produktive Fallbau-/GUI-Wege aufgerufen. Antrieb und thermische Initialisierung
sind dadurch noch nicht vollständig physikalisch aufgelöst. Der Parallelvergleich
verwendet denselben vorhandenen PALM-Adapter; Transportparität und unabhängige
Modellvalidierung sind getrennte Nachweise. Vertrag und Fortschritt:
[Referenzzustand](spec/referenzzustand.md), [Homogenisierungsbericht](docs/homogenisierung.md).

## Vom Ort zum Ergebnis

```text
Standort  eingaben/ (Herkunft) ─ standort_bauen.py ─► paket/ (Basismodell, Szenario "ist")
Projekt   varianten/ (Maßnahmen) · klima (Profil oder Messreihe) · Rechenprofil
Fall      fall_bauen.py → pmeteo (LES) → palmrun        (je Szenario × Klima × Rechnung)
Ergebnis  Bericht, Szenario-Paket, Analysepaket → projekte/<p>/ergebnisse/<fall>/   (nach jedem Lauf)
```

Ausführlich: [Ablage, Überblick](docs/ablage.md#überblick-eingabe-fall-ausgabe), Fallweg in
[STATE.md](STATE.md#software-4-wie-ein-fall-entsteht).

## Daten

- **Datenordner** `KC_DATEN` außerhalb des Code-Repositorys, mit eigenem git.
  Text (Rezepte, Herkunft, Szenarien, Berichte) in git; große Dateien (Raster, NetCDF, Archive) per `.gitignore`
  ausgeschlossen und mit SHA-256 in `MANIFEST.sha256` (`daten_manifest.py`). Ausführlich: [docs/ablage.md](docs/ablage.md).
- **Drei Schichten:** (1) Eingaben im Datenordner; (2) Ergebnisse je Fall in `projekte/<p>/ergebnisse/<fall>/`,
  Text in git, Raster nur mit Prüfsumme; (3) Rohausgabe auf dem Rechenrechner (`_palm_runs/JOBS`), als Rohpaket
  mit Prüfung gegen den Laufbericht übergeben (`lauf_paket.py`, Oberfläche „Herunterladen“).
- **Standort und Projekt** ([docs/ablage.md](docs/ablage.md#standort-und-projekt)): Standort = Ort und
  Basismodell mit Eingaben, Plänen und **kuratierter Meteorologie**; Projekt = Arbeit an einem Standort mit eigenen
  Varianten, Klimafassungen, Fällen, Ergebnissen. Erbprojekte verweisen mit `"standort"` in `projekt.json`.
  Meteorologie wird vom Standort gespiegelt (Verweis), geändert nur im Projekt, zurück nur durch Kuratieren.
- **Projektkopie:** ZIP-Austausch von Ist-Basismodell und allen Szenarien als neues,
  eigenständiges Projekt ohne Domainabgleich und ohne Simulationen. Ein lokales
  `ist.json` hält auch eine bisher vom Basisprojekt bezogene Ist-Variante fest.
  [Ablage und Format](docs/ablage.md#projektkopie-zwischen-installationen).
- **Basismodell:** offene Daten über Landesadapter mit QGIS-Nachkartierung (DECISIONS 22.12.2026). Kein Rückweg von Ergebnissen nach QGIS.
- **Fallnamen** `<projektkürzel>_<szenario>_<kennung>`, die Kennung eine Prüfsumme der Rechenparameter
  (`laufkennung.py`, DECISIONS 29.12.2026); höchstens 80 Zeichen (PALM).

## Betrieb

- Nur Linux (Debian/Ubuntu); Einrichtung mit `install/` ([install/README.md](install/README.md)).
- Klassischer Installer und Terminalverwaltung verwenden `install/ablauf.py`
  als gemeinsamen Schrittplan. Öffentliche Konfiguration, private Ablaufstände
  neben der Umgebungsdatei und ausdrücklich bestätigte Aktionen sind getrennt.
  Der Assistent führt keine Rechteerhöhung und keine automatischen Datenumzüge
  aus. [Installationsanalyse](docs/installationsanalyse.md)
- Die gemeinsame Ablage hat einen geführten Einrichtungsdialog mit lokalem
  öffentlichem Ablageplan, manuellen Systemschritten und Gegenprobe beider
  Knoten. Hinterlegte Pläne ergänzen die Startprüfung um Einbindungs- und
  Pfadzuordnung. SSH-Vertrauensstellung ist ein eigener optionaler Dialog;
  sie verschlüsselt keinen daneben laufenden NFS-Verkehr.
  [Geführte Netzeinrichtung](docs/installations-netz.md)
- Betriebsanleitungen erteilen Agenten keine Installations- oder Rechtefreigabe.
  Das generelle Verbot privilegierter Ausführung steht in [AGENTS.md](AGENTS.md#arbeitsweise).
  Die vorbereiteten Watchdog-/Dienständerungen sind noch unabhängig auf Sicherheit
  zu prüfen; ihr Vorhandensein bestätigt keine Installation oder Aktivierung.
- Erreichbarkeit optional mit getrennten systemd-Wächtern für Tunnel und Webdienst:
  Proben von lokaler API, Tunnelmetriken, Internetziel und öffentlicher API samt
  zeitgleichem Lastbild. Begrenzte Wiederanläufe betreffen ausschließlich den
  jeweiligen Dienst, keine PALM-/Netzwerk-/Rechnerneustarts. Einrichtung als
  geprüftes Paket, Aktivierung außerhalb des Repositorys erst nach konkreter
  Pfadfreigabe. [Netzbetrieb](docs/web/de/netzbetrieb.md#dienste-und-erreichbarkeits-watchdog).
- Ein Rechenrechner mit Webserver (`web/starten.sh`); Browser im lokalen Netz mit
  Zugangsschlüssel ([docs/web/de/netzbetrieb.md](docs/web/de/netzbetrieb.md)).
- Darstellung, Unterrichtsauswahl und Webrechte sind getrennt. JSON-Profile (`KC_PROFILE`) werden
  über eine gesondert passwortgeschützte Adminseite gepflegt und an der API durchgesetzt; jedes
  Profil durchläuft dieselbe Prüfung, nur der Admin arbeitet ohne Profil. Laufende Jobs und CLI-Werkzeuge bleiben unabhängig davon.
  [Unterrichtsprofile](docs/web/de/unterrichtsprofile.md).
- Zugang: Jede Anfrage braucht einen Zugang mit Login und Passwort (Zugangsmodell 2) oder die Admin-Anmeldung;
  der Webserver lauscht nur auf `127.0.0.1`, von außen über den HTTPS-Tunnel. Zugänge, Projekteigentum, Bereiche,
  Freigaben und die privaten Register stehen in der Zugangsdatei `KC_BENUTZER` (`version: 2`); ohne gültige Datei
  startet der Webdienst nicht, zur Laufzeit sperrt sie alle außer dem Admin. Modus ohne Anmeldung, LAN-Schlüssel
  (Schritt A) und Zugangsmodell 1 mit Tokens, Selbstregistrierung und Einzelfreigaben (Schritt C) sind am
  13.12.2026 entfallen. Adminübersicht „Zuletzt gesehen“ und persistenter Besuchsverlauf aus der bestehenden
  Profilabfrage, ohne neuen Browser-Timer; separate `benutzer_history.json` neben der Zugangsdatei.
  [Zugänge](docs/web/de/zugaenge.md).
- Szenarien erhalten vorgelagert Ersteller, Typ und Tags. Neue Arbeiten privat;
  Freigaben je Zugang trennen Lesen und Bearbeiten; fremde Originale im Standard
  geschützt, gemeinsame Bearbeitung ausdrücklich durch Admin freigebbar.
  Private Register `szenarioeigentum` und `laufordnung` in `KC_BENUTZER`, keine
  personenbezogenen Kennungen in Modellgeometrie. Vor Änderungen bytegetreue
  Szenarioversionen unter `varianten/.verlauf/`, Wiederherstellung als neue Kopie.
  Fertige Fälle unveränderlich; Ergebnisfreigaben betreffen fertige oder vorhandene
  Teilausgaben, keine aktuellen Szenarien. Altbestand ohne Register bleibt innerhalb
  zulässiger Projekte lesend erreichbar. Archivierung verändert nur die Organisation.
  Redaktionelle Hinweise getrennt unter `KC_DATEN/gemeinsam/neuigkeiten.json`,
  Veröffentlichung durch Admin, lokale Lesemarkierung ohne Serverseitenstatistik.
  [Betriebsanleitung](docs/web/de/betriebsanleitung.md).
- Neue Einzelstarts und Batchfälle über gemeinsamen Ressourcenscheduler: parallele Ausführung bis alle physischen Kerne (creu 27.12.2026),
  mit realer RAM-Verfügbarkeitsprüfung und freizuhaltender Reserve. Keine automatische Speicherbeendigung.
  Rein lesende Gesamtübersicht im Adminbereich. Bestehende Skripte werden nicht nachträglich geändert.
  Jeder ausgeführte Befehl steht im Protokoll und in der Oberfläche. [Betrieb und Grenzen](docs/web/de/anleitung.md#ressourcenscheduler).
- Lizenz: Code AGPL-3.0-or-later, Dokumentation CC BY 4.0.


### Zielbild: Webserver, Modellkern und Nutzerdaten getrennt (Festlegung 21.11.2026)

Drei Teile sollen getrennt liegen können: der **Webserver** (Oberfläche, Szenarien, Zugangsregeln), der
**Modellkern** (Fall bauen, PALM-meteo, palmrun, Ressourcenplanung) und die **Nutzerdatenbank**
(`KC_BENUTZER`: Zugänge, Eigentum, Laufordnung). Der gemeinsame Speicher im Netz (`KC_DATEN`, `KC_JOBS`,
`KC_BATCHES`) bleibt vorerst der pragmatische Weg und verbindet die Teile.

- **Einzelrechner (`KC_ROLLE=gesamt`):** Der Webserver arbeitet die lokale Warteschlange ab. Er prüft
  Ressourcen, Prozesssitzung und Fortschritt auf demselben Rechner. [Laufverwaltung](docs/laufverwaltung.md)
- **Getrennter Betrieb (`KC_ROLLE=web` und `rechner`):** Der Webserver stellt signierte Aufträge für Fallbau
  und Einzelstart in die gemeinsame Ablage. Der Rechenknoten prüft Ressourcen, baut und rechnet lokal und
  schreibt Status und Fortschritt für den Webserver. Batches und Abbrechen sind im getrennten Betrieb offen.
- **Später (etwa V3):** der Nutzerteil auch lokal beim Nutzer.
- Ausgearbeitetes Konzept mit Auftrags- und Statusdateien, Rollen und Reihenfolge:
  [Verteilter Betrieb](docs/verteilter-betrieb.md).


## Frühere Veröffentlichungspraxis (04.12.2026)

Die erste öffentliche Fassung 0.1.0 wurde als Veröffentlichungskopie
zusammengestellt. Seit dem 29.12.2026 trägt das bereinigte öffentliche `main`
die Entwicklung. [Entscheidungen zur Veröffentlichung](DECISIONS.md#öffentliche-entwicklung-und-dokumentation-29122026)

## Archivstatus und Betreiberhinweise

Der Archivstatus von Standorten und Projekten liegt pro Eintrag in
`KC_DATEN/gemeinsam/projektarchiv.json`. Archivieren verändert die Auswahl,
nicht Standortpakete, Szenarien oder Ergebnisse. Berechtigte Direktzugriffe
bleiben möglich. [Bedienung](docs/web/de/zugaenge.md#standorte-und-projekte-archivieren)

Betreiberhinweise werden über `KC_DATENSCHUTZ` sprachabhängig bereitgestellt;
ihre ausgelieferten Fassungen bestimmen die Kenntnisnahme bei der Anmeldung.
[Konfiguration](docs/web/de/netzbetrieb.md#betreiberangaben-für-die-eigene-installation)
