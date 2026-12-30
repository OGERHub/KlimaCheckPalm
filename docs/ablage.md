# Datenablage: Projekte

[English: reproducibility and packages](ablage.en.md)

Für eine Reproduktion beginnt man beim Fallrezept, den gebundenen
Eingaben und dem Laufbericht. Der Bericht hält Wetter, Materialgrundlagen,
Quellstände, PALM-Anpassungen und Prüfsummen fest. Für erneutes Rechnen
braucht man die passende PALM- und KlimaCheck-Umgebung sowie die
vollständigen Eingaben des Falls. Das NetCDF-Eingabearchiv enthält die
vorbereiteten Eingaben und Kontext. Das Analysepaket dient der
Weiterarbeit an Ergebnissen. Das Lernpaar enthält ausgewählte Ausgaben für
den Unterricht. [Eingabearchiv](../spec/modellexport.md) · [Lernpaar](methodenbericht/README.md#lernpaar).

Stand 14.11.2026. Entscheidung des Projektleiters: Studien liegen in Datenordnern, getrennt vom Code,
und sind für wissenschaftliche Nutzung zusätzlich versionierbar.

## Überblick: Eingabe, Fall, Ausgabe

```
EINGABE (KC_DATEN/projekte/<p>/)          RECHNEN (Server)                  AUSGABE
eingaben/  Rohdaten mit HERKUNFT.md
   │ standort_bauen.py
   ▼
paket/     Standortpaket ──────────┐
varianten/ Szenario (Maßnahmen) ───┼─► fall_bauen.py ─► KC_JOBS/<fall>/ ─► PALM ─► OUTPUT/*.nc
Antrieb    Profil oder Reihe ──────┘   friert alles ein                             │
                                                                                     ▼
                         Szenario-Paket · Laufbericht · Analysepaket · Rohpaket (auf Abruf)
```

| Paket | Inhalt | Ort | Entsteht |
| --- | --- | --- | --- |
| Standortpaket | Raster des Basismodells (Gebäudehöhe, Gelände, Belag, Vegetation, Wand-/Dachcode, Grün), `materialien.json`, `paket.json` (Lage, EPSG, Drehung), `bericht.json` (Warnungen des Imports) | `projekte/<p>/paket/` | `standort_bauen.py` (`projekt.py basis`) |
| Szenario | Maßnahmen gegenüber dem Basismodell | `projekte/<p>/varianten/<name>.json` | Weboberfläche oder Hand |
| Antrieb | Meteo-Profil oder Mess-/TRY-Reihe mit Herkunft | `gemeinsam/klima/…`, `projekte/<p>/klima/…` | `antrieb_bauen.py`, `reihe_bauen.py` |
| Fall | gebundenes Rezept, `INPUT/` (statischer Treiber, Namelist, bei LES nach der Antriebsvorbereitung dynamischer Treiber), fallbezogene Quellen in `USER_CODE/` sowie eingefrorenes Szenario, Antrieb und Bauprotokoll; nach dem Lauf `OUTPUT/`, `MONITORING/` | `KC_JOBS/<fall>/` | `fall_bauen.py`, PALM-meteo, PALM |
| Szenario-Paket | Maßnahmen als GeoPackage, Modellzustand und Unterschied zur Basis als GeoTIFF, Manifest mit Prüfsumme des Szenarios | `KC_JOBS/<fall>/<fall>_szenario_paket/` | `fall_bauen.py` |
| Laufbericht | HTML, JSON, `.sha256`: Steckbrief, Eingaben und Herkunft, Materialgrundlagen, Ausgaben, PALM-Anpassungen, Namelist, Kennzahlen, Prüfsummen aller Lauf-Dateien; ältere Läufe ggf. zweite Fassung `<fall>_bericht_v2.*`; Paketstand als `<fall>_paketstand/` | `KC_JOBS/<fall>/<fall>_bericht.*` | `klimacheck_web.bericht` |
| Einzelbericht 1.1 | Versioniertes JSON, HTML auf Deutsch und Englisch, SHA-256-Manifest. Über die Laufliste und einzeln über die Web-API abrufbar. | `ergebnisse/<fall>/berichte/` im jeweiligen Projekt oder in der allgemeinen Ergebnisablage. Nachträgliche Veröffentlichung über `KC_REPORTS` oder `KC_DATEN/berichte/`. | `klimacheck_web.ablegen` und `klimacheck_web.run_report`. [Berichtsvertrag](../spec/run-report.md#bericht-beim-ablegen) |
| Analysepaket | GeoTIFF je Größe und Ausgabezeit, QML, GPKG, CSV; nur Untersuchungsgebiet | `ergebnisse/<fall>/analyse/` | `klimacheck_web.export` |
| Ergebnisablage (Schicht 2) | Bericht, `lauf/` (mit Zuschnitt-Manifest `<fall>_ausgabe.json`), `szenario_paket/`, `analyse/`, `ablage.json`, `notiz.md` (änderbar, nicht in `ablage.json`) | `projekte/<p>/ergebnisse/<fall>/` | `klimacheck_web.ablegen`, nach jedem Lauf selbst |
| Rohpaket (Schicht 3) | tar des Jobordners, prüfbar gegen den Bericht | `KC_PALM_ARBEIT/LIEFERUNG/` | `lauf_paket.py packen`, auf Abruf |

Was wo gespiegelt und versioniert wird: Abschnitt [Drei Schichten](#drei-schichten-eingaben-ergebnisse-rohausgabe).

## Pakete zum Auswerten und Nachrechnen

| Gegenstand | Enthält | Verwendung und Herkunftsnachweis |
| --- | --- | --- |
| Standortpaket | Modellraster, Materialdefinitionen, Georeferenz und Importbericht | Ausgangspunkt, um einen Fall mit Szenario und Wetter zu bauen. Eingabeherkunft im Projekt und im Paketbericht. |
| Fallordner | gebundenes Rezept, Wetter und Szenario, erzeugte Dateien unter INPUT sowie fallbezogene Konfiguration | Nachrechnen mit dokumentierten Softwareständen, benötigten PALM-Quellen und Prozesskonfiguration. Der Laufbericht enthält Eingaben und Prüfsummen. |
| Domain und Eingabearchiv | Die Domain hält den eingefrorenen Modellzustand nach Maßnahmen und vor dem PALM-Puffer fest. Das Eingabearchiv enthält die vorbereiteten Treiber, vorhandene USER_CODE-Dateien und Rezeptdateien mit Prüfsummen sowie die Domain, falls vorhanden. | Modelleingaben prüfen und extrahieren. Für einen Start muss daraus die passende PALM-Arbeitsumgebung hergestellt werden. |
| Szenario- und Analysepaket | Maßnahmen, Modellzustand oder abgeleitete Karten und Tabellen je nach Export | Ortsbezogene Auswertung und QGIS. Ausgabeumfang und Zuschnitt ergeben sich aus dem jeweiligen Export. |
| Ergebnis-ZIP | Abgelegte Ergebnisse samt `ablage.json`. Eine jüngere, separat veröffentlichte Fassung des Einzelberichts kann zusätzlich enthalten sein. | Die Ablagedateien stehen in `ablage.json`. Jede Fassung des Einzelberichts hat eine eigene Prüfsummendatei. |
| Rohpaket | TAR des Jobordners mit Laufbericht. Vergleichsordner und PID-Dateien auf oberster Ebene entfallen. Der Server legt die Prüfsumme neben dem TAR ab. | Archivtransfer. TAR und berichtete Laufdateien lassen sich getrennt prüfen. |
| Lernpaar | Auswahl von Zeitpunkten und Ergebnisfeldern aus zwei vorbereiteten Läufen | Unterricht ohne neue Rechnung. AUSWAHL.json und SHA256SUMS dokumentieren Auswahl und Herkunft. |

[Fallrezept](../spec/fallrezept.md) · [Eingabearchiv](../spec/modellexport.md)
· [Rohpaketwerkzeug](../site/gemeinsam/scripts/lauf_paket.py)
· [Lernpaar](methodenbericht/README.md#lernpaar).

## Wurzel und Aufbau

Wurzel ist `KC_DATEN`, frei wählbar (Vorgabe `~/klimacheck_daten` in `core/klimacheck_core/ablage.py`,
für die Shell in `install/lib.sh`, `web/starten.sh`, `site/standort.sh`; auf hal2 `/datadisk/klimacheck_daten`). Alle Ordner darunter, auch
`pakete`, `szenarien`, `batches` und `protokoll`, folgen ihr, solange ihre eigene Variable nicht gesetzt
ist. `install/04_klimacheck.sh` schreibt `KC_DATEN` in die Umgebungsdatei. Die Wurzel ist ein eigenes
git-Repository.

```
<KC_DATEN>/
  projekte/<projekt>/            ein Projekt = ein Basismodell (model_base, Szenario "ist")
    projekt.json                 Projektrezept: Basis, Varianten, Klima, Rechnungen (projekt.py)
    basis/standort.json          Standortrezept (standort_bauen.py), Quelle download (offene Daten)
    basis/bericht.json           Bericht des letzten Paketbaus
    eingaben/                    Rohdaten mit HERKUNFT.md; bei Quelle download zugleich Standortordner
                                 (standort.json, Hof, QGIS-Projekt, data/, inputs/); dazu Stationsdaten
    paket/                       gebautes Basismodell (Standortpaket)
    varianten/<name>.json        angepasste Modelle (model_adapted): Szenarien mit Maßnahmen
    klima/<rezept>.json          Antriebsrezepte (antrieb_bauen.py), gebaut nach klima/<rezept>/
    klima/<name>/                Messreihen (reihe_bauen.py, antrieb_bauen.py): <name>_protokoll.json, HERKUNFT.md
    export/                      Ergebnisse für QGIS
    MANIFEST.sha256              Prüfsummen der großen Dateien
  gemeinsam/                     von mehreren Projekten genutzt
    klima/meteo/<name>.json      Meteo-Profile (ideale Antriebe, Weboberfläche)
    klima/try/<zelle>/           DWD-TRY-Dateien einer Zelle mit HERKUNFT.md
    dwd/<station>/               DWD-Rohdaten (dwd_holen.py)
    MANIFEST.sha256
  batches/                       Batches (vorerst gemeinsam für alle Projekte)
  archiv/envimet/                ENVI-met-Dateien, am 23.12.2026 verschoben (ENVI-met-Ausbau 22.12.2026); alter Ort
                                 und sha256 in archiv/envimet/HERKUNFT.md; nicht in git, von keinem Werkzeug gelesen
  protokoll/                     Protokoll der Weboberfläche
```

## Standort und Projekt

Entscheidung 15.11.2026 (Projektleiter), schlanke Fassung ohne Umzug:

- **Standort** = Ort und Basismodell: Lage, Eingaben mit Herkunft, Standortrezept, Paket, Vorlagen
  (`eingaben/planung/`) und **kuratierte Meteorologie** (`klima/`). Ein Projekt mit eigenem `paket/` ist zugleich
  Standort; das sind die bisherigen Projekte (`liebig`, `steinmuehle`, `opendata_steinmuehle`) und die Pakete der
  Altablage (`legacy_hof`).
- **Projekt** = Arbeit an einem Standort mit eigener Fragestellung, z. B. eine Schülergruppe. Ein Projekt ohne
  `paket/` verweist in `projekt.json` mit `"standort": "<standort>"` auf seinen Standort:

  ```
  projekte/sus1/
    projekt.json      {"titel", "standort": "legacy_hof", "varianten", "klima", "rechnung", "batch"}
    varianten/        eigene Varianten
    klima/<name>/     eigene, geänderte Fassungen von Messreihen (mit Abstammung und Änderung)
    ergebnisse/       eigene Fälle (Fallnamen tragen das Projektkürzel: sus1_…)
  ```

  Dazu `projekt.json` mit `titel` und `kuerzel` (Projektkürzel der Laufnamen, creu 29.12.2026) und
  `<KC_DATEN>/laufkennungen/<kennung>.json` (Register der Laufkennungen). Ein Projekt der Altablage
  (`KC_PAKETE/<id>/`, etwa `legacy_hof`) trägt Titel und Kürzel in `projekt.json` neben `paket.json`; die Datei gehört
  nicht zu den Paketdateien und ändert keine Laufkennung.

Fallname und Jobordner (creu 29.12.2026, `speicher._kennung_vergeben`): `<kürzel>_<szenario>_<kennung>`, z. B.
`liebi_1_liebig_2027_plan_8e15ec3e`. `<kürzel>` ist das Projektkürzel aus `projekt.json` (höchstens 8 Zeichen a–z, 0–9 und `_`,
beim Anlegen angegeben oder als `<ersten 5 Buchstaben des Titelworts>_<n>` vorgeschlagen), `<kennung>` die Prüfsumme der Rechenparameter
(`core/klimacheck_core/laufkennung.py`, ohne Prozesszahl und Drucklöser). Gleiche Parameter ergeben denselben Namen; einen
zweiten Lauf mit gleichen Parametern gibt es nicht. Die Parameter zu einem Namen zeigt der Knopf „Parameter“ hinter der Laufauswahl,
`scripts/kennung.py` und `<fall>_kennung.txt`; das Register `laufkennungen/<kennung>.json` hält sie auch ohne Laufordner
fest. Läufe vor dem 29.12.2026 behalten ihre Namen (`kc_<projekt>_<szenario>[_ofl|_rans][_<wetter>_<JJJJMMTT>]_<fallkennung>_<n>`).

- **Lageplan für fiktive Standorte in der Altablage.** Der GeoTIFF-Plan liegt in
  `gemeinsam/standortplaene/<standort>/eingaben/planung/`. Projekte am selben Standort
  zeigen diesen Plan ebenfalls.
- **Meteorologie:** gehört kuratiert zum Standort. Ein Projekt verweist auf sie (`"reihe": "../<standort>/klima/…"`),
  kopiert sie nicht; wer sie ändert, legt eine Fassung im Projekt an. Zurück zum Standort nur durch Kuratieren
  (bewusster Schritt mit Herkunftsprüfung), nie automatisch.
- **Anlegen:** in der Weboberfläche **+ Projekt** (Kopfzeile) am Standort des gewählten Projekts; übernimmt
  Klimabedingungen und Rechnungen des Standort-Projekts als Verweise. Basis, Laden und Hof eines Projekts an
  fremdem Standort führt `projekt.py` nicht aus, sondern verweist auf den Standort.
- **Später möglich:** Standorte nach `standorte/` verschieben; am Konzept ändert das nichts.

Im Code-Repository bleiben Werkzeuge, Länderrezepte (`site/gemeinsam/laender/`), die
Standard-Rechenprofile, Tests und Doku. Die Läufe (`~/dev/_palm_runs/JOBS`) bleiben außerhalb; ein
Projekt kennt seine Fälle über den Batch, Auswertungen landen in `export/` und `ergebnisse/`.

## Drei Schichten: Eingaben, Ergebnisse, Rohausgabe

Festlegung des Projektleiters, 15.11.2026. Der Datenordner darf dezentral liegen (Klon des git). Die Hoheit
hat der Server: Nur er rechnet und legt Ergebnisse ab; dezentrale Kopien sind Spiegel zum Lesen.

| Schicht | Inhalt | Ort | dezentral |
| --- | --- | --- | --- |
| 1 Eingaben | Paket, Varianten, Reihen, Batches | `KC_DATEN`, git | Klon |
| 2 Ergebnis je Fall | Zweisprachiges Einzelberichtspaket, Laufbericht für die Rohpaketprüfung, Fallangaben und PALM-Namelist, Szenario-Paket, Analysepaket des Untersuchungsgebiets (GeoTIFF je Größe und ein Band je Ausgabezeit, GPKG, CSV) | `projekte/<p>/ergebnisse/<fall>/`, ohne Projekt `ergebnisse/<fall>/`. Text in git, Raster und GeoPackages mit Prüfsumme in `ablage.json`. | gespiegelt |
| 3 Rohausgabe | `OUTPUT/*.nc`, Treiber, Logs (GB je Fall) | nur Server, `KC_JOBS/<fall>/` | auf Abruf |

- **Schicht 2** schreibt `python -m klimacheck_web.ablegen <fall> --git`, einmalig. Jeder Lauf ruft es nach
  `FERTIG` selbst auf, ob einzeln oder im Batch gestartet ([Laufverwaltung](laufverwaltung.md)). Für Batches,
  die vor 0.9.25 angelegt wurden, von Hand nachholen:
  `… ablegen --batch <name> --git` (mehrfach), `--projekt <id>` oder `--alle`. Eingetragen werden nur die Dateien dieses Ordners; andere Änderungen im
  Datenordner bleiben unberührt. Damit steht auch die Prüfsumme des Berichts im git.
- **Schicht 3** übergibt `site/gemeinsam/scripts/lauf_paket.py packen <jobordner>` als tar nach
  `KC_PALM_ARBEIT/LIEFERUNG/`. Unter **Ergebnisse → Herunterladen** bietet die Oberfläche
  das Ergebnis-ZIP und das Rohpaket an. Der Rechenserver packt das Rohpaket. Der Dialog zeigt
  den Anfang der TAR-Prüfsumme. Die vollständige SHA-256 steht im Lieferstatus und in der
  serverseitigen Datei `<fall>_roh.sha256`. Im entpackten Jobordner vergleicht
  `lauf_paket.py pruefen <ordner>` die Dateien mit `lauf.pruefsummen` aus
  `<fall>_bericht.json`. Für eine vollständige Übereinstimmung muss die Ausgabe
  null fehlende und null abweichende Dateien melden. Bei ausschließlich fehlenden
  Dateien ist der Rückgabewert derzeit 0.
- **Raster nie in git**, auch nicht über git-lfs (Festlegung 15.11.2026): schon ein Oberflächenfall legt etwa
  84 MB GeoTIFF ab, eine Kette hat Dutzende Fälle. Ein Klon des Datenordners bringt aus Schicht 2 nur die
  Textdateien (Bericht, Kennzahlen, Fallangaben, `ablage.json`); die Raster kommen auf demselben Weg wie
  Schicht 3 und werden gegen `ablage.json` geprüft.

## Bedienung

Ein Einstieg, ohne Pfade und Umgebung von Hand: `site/projekt.sh` lädt die Umgebungsdatei und ruft
den Projektläufer.

```bash
site/projekt.sh                     # Projekte auflisten
site/projekt.sh liebig              # Status
site/projekt.sh opendata_steinmuehle laden   # offene Daten laden, QGIS öffnen (Quelle download)
site/projekt.sh opendata_steinmuehle hof     # Hofgrenze nach campus_edit
site/projekt.sh liebig basis        # Basismodell aus basis/standort.json bauen
site/projekt.sh liebig klima        # Antriebe aus Messreihen bauen
site/projekt.sh liebig faelle       # Batch mit allen Fällen anlegen
site/projekt.sh liebig faelle --rechnung oberflaeche_standard   # nur die kurzen Oberflächenläufe
site/projekt.sh steinmuehle faelle --klima messung_20260627    # nur der gemessene Tag
```

## Zwei Wege zum Basismodell

Das Standortrezept `basis/standort.json` nennt die Quelle. Einzige Quelle ist seit dem ENVI-met-Ausbau
(Entscheidung 22.12.2026, löst 14.11.2026 ab) `download`, die offenen Daten des Landes; ein Rezept mit
anderer Quelle bricht in `standort_bauen.py` ab. Die Überschrift bleibt wegen älterer Verweise.

| | `download` |
|---|---|
| Eingaben | Standortordner `eingaben/`: `standort.json` (Land, Mitte, Fenster, Hof, GeoPackage), Hof-GeoJSON, QGIS-Projekt, `data/`, `inputs/` |
| Daten holen | `site/projekt.sh <p> laden` (Landesadapter), in QGIS nachkartieren, `site/projekt.sh <p> hof` |
| Bauen | `site/projekt.sh <p> basis` → `standortpaket_exportieren.py` (Optionen unter `export`) |
| Ergebnis | `paket/` mit `rezept.json`, `eingaben.sha256`, `bericht.json`; altes Paket nach `.sicherung/` |
| Projekte | `opendata_steinmuehle` |

Die Pakete von `liebig` und `steinmuehle` bleiben, wie sie gebaut sind; ihre Standortrezepte nennen noch die
alte Quelle und lassen sich nicht neu bauen (`site/projekt.sh <p> basis` bricht ab).

Mit aktiviertem DGM1 übernimmt der Paketbau `gelaende_m.tif` und den NHN-Bezug in
das Standortpaket. Der Export erfasst die DGM1-Herkunft und die Prüfsumme der
Eingabe. Beim Bau des statischen Treibers bleibt der absolute Höhenbezug über
`origin_z` erhalten. [Standortpaket](../spec/standortpaket.md)

## Regeln

- **Name:** Projektordner = `name` im Standortrezept = Standort-ID der Weboberfläche. `titel` ist der
  Anzeigename im Paket.
- **Pfade in Rezepten** gelten ab dem Ordner der Rezeptdatei. Gemeinsames erreicht ein Rezept über
  `../../gemeinsam/…` (aus `basis/` oder `klima/` eines Projekts: `../../../gemeinsam/…`), andere
  Projekte über `../../<projekt>/…`. „~“ ist das Home.
- **Ein Ort je Sache:** Varianten und Meteo-Profile liegen nur im Datenordner; das Projektrezept
  nennt sie beim Namen. Ein Antriebsrezept gibt es je Station und Zeitraum; andere Projekte
  verweisen darauf.
- **Fertige Reihe statt Antriebsrezept:** Im Projektrezept darf eine Messung auch direkt eine mit
  `reihe_bauen.py` gebaute Reihe nennen: `{"name": "try2015_hitze", "art": "messung", "reihe":
  "klima/try2015_hitze/try2015_hitze_protokoll.json", "tag": "2015-07-09"}` (genau eines von `rezept` oder `reihe`).
  Eine Gesamtreihe (`reihe_bauen.py --ganz`) geht ebenso, etwa
  `"reihe": "../../gemeinsam/klima/try/508068087732/reihen/try2015_somm_508068087732/try2015_somm_508068087732_protokoll.json"`;
  der Fall schneidet den Tag aus. `"wind_min": 0` setzt den Mindestwind des Falls
  ([Antrieb, 4.10](palm/antrieb-wege.md#410-gesamtreihe-und-kalender)).
- **Herkunft:** jede Eingabe mit `HERKUNFT.md` oder `herkunft.json` (Anbieter, Kennung, Zeitraum,
  Abrufdatum, Lizenz, Verarbeitung).

## Versionierung

- In git: alle Textdateien (JSON, Markdown, CSV, Prüfsummen).
- Nicht in git: große und binäre Dateien (`.gitignore` im Datenordner: Raster, Archive,
  GeoPackages, Tabellenkalkulation, PDF) und `archiv/`. Für sie hält
  `MANIFEST.sha256` je Projekt und in `gemeinsam/` Pfad und Prüfsumme fest:

  ```bash
  $PY site/gemeinsam/scripts/daten_manifest.py gitignore   # einmalig: .gitignore aus dem Werkzeug
  $PY site/gemeinsam/scripts/daten_manifest.py schreiben   # nach Änderungen an großen Dateien
  $PY site/gemeinsam/scripts/daten_manifest.py pruefen     # stimmt der Bestand mit dem Repo?
  ```

- Zur Veröffentlichung kommen die großen Dateien mit dem Manifest in ein Archiv (z. B. Zenodo); das
  Manifest belegt, dass es dieselben sind.

## Übergang

- Die Weboberfläche liest Paket und Varianten zuerst aus `projekte/<id>/`, sonst aus der alten
  Ablage (`pakete/<id>`, `szenarien/<id>`). `legacy_hof` (Burntest) und Helios bleiben vorerst dort;
  `OpenData_Steinmuehle` ist seit 14.11.2026 das Projekt `opendata_steinmuehle`.
- **Namen der Basismodelle** (Entscheidung 14.11.2026): `KAM_` steht für Klimaadaptationsmaßnahme
  und kennzeichnet die Modelle aus dem ENVI-met-Vorläufer (`KAM_Liebigstrasse`, `KAM_Steinmuehle`).
  Das Steinmühle-Modell aus offenen Daten (Projekt `opendata_steinmuehle`, Landesadapter Hessen) heißt
  `OpenData_Steinmuehle` (vorher `steinmuehle_marburg`). Der Schlüssel
  `steinmuehle_marburg` steht nur noch im gelöschten Pilotimport (git-Verlauf vor `e38e93b`).
- **Liebigstraße und Steinmühle** (`liebig`, `steinmuehle`) waren die ersten Projekte; ihre Basismodelle stammten aus
  dem Vorläufer-Skript des Projektleiters, ohne Herkunft aus Download und QGIS-Nachkartierung (bewusste Lücke,
  Entscheidung 13.11.2026). Seit 29.12.2026 liegen beide, dazu `palm_liebig_ist`, gepackt in
  `kc_archiv_v1v2/projekte/` (`scripts/projekte_packen.py`) und sind aus `projekte/` entfernt; die Messung vom
  27.06.2026 gehört jetzt zu `opendata_steinmuehle`.
- Arbeitsstände der ENVI-met-Korrektur vom 11./12.11.2026 (früher unversioniert in `docs/data`, verschoben
  15.11.2026, Entscheidung Projektleiter): Datenbanken, Korrekturskripte, Korrekturpaket, Übergabe und
  Wirksamkeits-CSVs lagen in `gemeinsam/envimet/`, Original-INX und Zwischenstände in `projekte/<p>/eingaben/historie/`;
  seit 23.12.2026 liegen sie mit allen übrigen ENVI-met-Dateien unter `archiv/envimet/<alter Ort>` (ENVI-met-Ausbau,
  Entscheidung 22.12.2026). Volltexte und Tabellen Dritter in `gemeinsam/quellen/` (nur lokal, nur Prüfsumme). Je
  Ordner `HERKUNFT.md`.
