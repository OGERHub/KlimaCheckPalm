# ARCHITECTURE – verbindlicher Aufbau

Stand 15.11.2026, Version 0.9.26. Kurzfassung; ausführlich in den verlinkten Dokumenten. Begründungen und
verworfene Alternativen: [DECISIONS.md](DECISIONS.md). Was davon umgesetzt ist: [STATE.md](STATE.md).

## Grundsatz

KlimaCheck ist ein Bildungs- und Planungswerkzeug um **PALM** als Rechenkern
([ADR 0002](docs/adr/0002-palm-vorrang.md)). KlimaCheck baut Eingaben, startet, verwaltet und wertet aus; es
rechnet keine eigene Strömung und keine eigene Oberflächenenergiebilanz. Physik und zulässige Näherungen:
[SCIENCE.md](SCIENCE.md).

## Stränge und Schnittstellen

| Strang | Ordner | Aufgabe | darf importieren |
| --- | --- | --- | --- |
| A Kern | `core/klimacheck_core` | Standortpaket lesen, statischer Treiber, Vegetation, Szenarien, Antrieb, Gitter, UTCI, Schatten, Ablagepfade | nur sich selbst |
| B Standort | `site/` | Landesadapter (offene Daten HE, NRW), ENVI-met-Import, Standort- und Antriebsrezepte, Projektläufer, Datenmanifest | `core`; der Projektläufer zusätzlich `web` (Batch, Export) |
| C Oberfläche | `web/klimacheck_web` | Weboberfläche, Batchläufer, Ergebnisse, Berichte, Ablegen, Herunterladen | `core` |
| Fallbau | `validation/palm/les_tag` | `fall_bauen.py`: PALM-Treiber, Namelist, PALM-meteo-Konfiguration | `core` |

- **Schnittstelle zwischen Standort und Kern** ist allein das Standortpaket ([spec/standortpaket.md](spec/standortpaket.md)):
  Raster in EPSG:25832, `paket.json` (Lage, Drehung), `materialien.json`.
- **PALM, PALM-meteo, palm_csd** (GPL-3.0) laufen außerhalb des Repositorys mit festem Quellstand
  (PALM 25.10.1, Commit `d0c15822`); einzige Änderung ist der PALM-meteo-Patch in `install/patches/`.
- `legacy/` (v0.8) ist eingefroren ([ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md)).

### Gemeinsamer Materialbestand (Entwicklung v2)

`core/klimacheck_core/materialdatenbank.json` führt vorhandene Stoffe, Aufbauten,
Boden/Wasser und 1D-/3D-Pflanzen in einem Datenmodell mit Herkunft je Eigenschaft
zusammen. Projektkorrekturen, Modellzuordnungen und ursprüngliche Angaben bleiben
nachvollziehbar. Wiederholbarer Extraktor: `scripts/materialdatenbank_extrahieren.py`;
Vertrag: `spec/materialdatenbank.schema.json`; Umfang, Belege und Inkonsistenzen:
[Materialdatenbank](docs/materialdatenbank.md).

Dies ist zunächst ein extrahierter Referenzbestand, noch kein vollständiger
Szenenresolver. Produktive Adapter, Fallbau und Weboberfläche nutzen ihre bisherigen
Eingaben. Die Umstellung auf diesen Bestand ist ein eigener späterer Schritt mit
Nachweis unveränderter Modelleingaben; keine neue Modellphysik wird damit eingeführt.

Schema 0.2 unterscheidet ursprüngliche Quellenextraktion und spätere Aufbereitung
gespeicherter Rohangaben (`--bestand`, ohne externe Quellenzugriffe). SI-Vorwerte,
Schichtbelege, Varianten und offene Literatur-/Normalisierungsfragen werden dabei
explizit geprüft beziehungsweise ausgewiesen; fehlende Daten werden nicht ersetzt.

Die zusätzliche API `core/klimacheck_core/referenzzustand.py` friert den Standort
nach Maßnahmen als unveränderliche Referenzstufe 0.1 ein. Sie wird nicht durch
produktive Fallbau-/GUI-Wege aufgerufen. Antrieb und thermische Initialisierung
sind dadurch noch nicht vollständig physikalisch aufgelöst. Der Parallelvergleich
verwendet denselben vorhandenen PALM-Adapter; Transportparität und unabhängige
Modellvalidierung sind getrennte Nachweise. Vertrag und Fortschritt:
[Referenzzustand](spec/referenzzustand.md), [V2-Bericht](docs/v2-bericht.md).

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

- **Datenordner** `KC_DATEN` (hal2: `/datadisk/klimacheck_daten`) außerhalb des Code-Repositorys, mit eigenem git.
  Text (Rezepte, Herkunft, Szenarien, Berichte) in git; große Dateien (Raster, NetCDF, Archive) per `.gitignore`
  ausgeschlossen und mit SHA-256 in `MANIFEST.sha256` (`daten_manifest.py`). Ausführlich: [docs/ablage.md](docs/ablage.md).
- **Drei Schichten:** (1) Eingaben im Datenordner; (2) Ergebnisse je Fall in `projekte/<p>/ergebnisse/<fall>/`,
  Text in git, Raster nur mit Prüfsumme; (3) Rohausgabe auf dem Rechenrechner (`_palm_runs/JOBS`), als Rohpaket
  mit Prüfung gegen den Laufbericht übergeben (`lauf_paket.py`, Oberfläche „Herunterladen“).
- **Standort und Projekt** ([docs/ablage.md](docs/ablage.md#standort-und-projekt)): Standort = Ort und
  Basismodell mit Eingaben, Plänen und **kuratierter Meteorologie**; Projekt = Arbeit an einem Standort mit eigenen
  Varianten, Klimafassungen, Fällen, Ergebnissen. Erbprojekte verweisen mit `"standort"` in `projekt.json`.
  Meteorologie wird vom Standort gespiegelt (Verweis), geändert nur im Projekt, zurück nur durch Kuratieren.
- **Zwei Wege zum Basismodell:** offene Daten (Hauptweg, Landesadapter, QGIS-Nachkartierung) und ENVI-met-INX
  (Sonderweg). Kein Rückweg von Ergebnissen nach QGIS.
- **Fallnamen** tragen das Projekt: `kc_<projekt>_<szenario>[_ofl]_<n>`, höchstens 80 Zeichen (PALM).

## Betrieb

- Nur Linux (Debian/Ubuntu); Einrichtung mit `install/` ([install/README.md](install/README.md)).
- Ein Rechenrechner (hal2) mit Webserver (`web/starten.sh`, Port 8008); Browser im lokalen Netz mit
  Zugangsschlüssel ([docs/web/netzbetrieb.md](docs/web/netzbetrieb.md)).
- Darstellung, Unterrichtsauswahl und Webrechte sind getrennt. JSON-Profile (`KC_PROFILE`) werden
  über eine gesondert passwortgeschützte Adminseite gepflegt und an der API durchgesetzt; zunächst
  gilt das kompatible offene Profil. Laufende Jobs und CLI-Werkzeuge bleiben unabhängig davon.
  [Unterrichtsprofile](docs/web/unterrichtsprofile.md).
- Optionaler öffentlicher Betrieb hinter dem vorhandenen HTTPS-Tunnel: `KC_PUBLIC_MODE=1`,
  Webserver nur auf `127.0.0.1`; individuelle Zugangstokens ordnen Personen oder Gruppen
  vorhandenen Profilen, einer Liste freigegebener Projekte sowie Startprojekt und Startszenario zu.
  Weitere Projekte öffnen mit `ist`; Szenarien gemäß Profil, Projekte außerhalb der Liste auch an der API gesperrt.
  Adminübersicht „Zuletzt gesehen“ und persistenter Besuchsverlauf aus bestehender Profilabfrage,
  ohne neuen Browser-Timer; separate `benutzer_history.json` neben der Nutzerkonfiguration.
  JSON-Pflege im Adminbereich, separate signierte Nutzersitzungen;
  keine Änderung an Jobverwaltung oder Modellverfahren. Der LAN-Modus bleibt unverändert.
  [Tokenzugang](docs/web/unterrichtsprofile.md#individuelle-zugangstokens).
- Läufe nacheinander über Batches und Ketten; jeder ausgeführte Befehl steht im Protokoll und in der Oberfläche.
- Lizenz: Code AGPL-3.0-or-later, Dokumentation CC BY 4.0.
