# web – Weboberfläche (KlimaCheck Web 0.3.0-rc)

Die Administration verwaltet Nutzervorlagen, Abweichungen je Zugang und
die Lernpfadbibliothek. Die Mitgliedschaft am Projekt regelt zusammen mit
dem wirksamen Profil, welche Varianten sichtbar oder bearbeitbar sind.
Die Kursleitung pflegt den Lernpfad ihres Kurses, darunter Arbeitsaufträge,
Aktionen und das Laufpaar. Projektleitung und Kursleitung werden getrennt
zugewiesen. Beim Pfad „Schulhof planen“ sind die Lernzugänge Mitglieder.
Das Laufpaar besteht aus fertigen, kompatiblen Oberflächenläufen desselben
Projekts. Der Ist-Lauf stammt aus dem Ist, der Plan-Lauf aus einer
freigegebenen Variante. [Unterricht vorbereiten](../docs/web/de/unterrichtsprofile.md#unterricht-vorbereiten).

Bedienung in der Oberfläche unter „Hilfe“ und im Repository als [Anleitung auf Deutsch](../docs/web/de/anleitung.md)
oder [User manual (English)](../docs/web/en/anleitung.md).

Lokale Weboberfläche: Standortpaket laden, Szenarien mit Maßnahmen anlegen,
einen Rechenfall vorbereiten, Ergebnisse ansehen und Szenarien vergleichen.
Die Weboberfläche verwendet FastAPI und statisches HTML mit JavaScript.
PALM berechnet die Fälle.

## Unterricht und Zuständigkeiten

| Funktion | Zuständigkeit |
| --- | --- |
| Administration | Verwaltet Lernpfadbibliothek, Zugänge sowie Rollen und individuelle Abweichungen. Richtet Kurse ein und weist Kursleitung und Lernzugänge zu. |
| Kursleitung | Bereitet die zugewiesenen Kurse vor. Wählt das Laufpaar und die Aktionen und kann Aufträge und Belege je Schritt auf Deutsch und Englisch anpassen. |
| Projektleitung | Verwaltet Varianten, Läufe und Freigaben ihres Projekts. Das Kursrecht ergibt sich aus der gesonderten Zuweisung. |
| Lernzugang | Arbeitet mit den Aktionen, die das wirksame Profil und der Projektzugriff zulassen. Der Schulhofpfad setzt Projektmitgliedschaft und bei Vergleichsaktionen ein kompatibles Ist-/Plan-Paar voraus. |

Die Bibliothek unterstützt Vorlagen und eigene Lernpfade. Für den
Schulhofpfad kann die Kursleitung „Selbst ausprobieren“ zuschalten.
Vorbereitete Oberflächenläufe decken den Vergleichsteil ohne zusätzliche
Rechnung im Unterricht ab. Die Prüfung kontrolliert Herkunft des Ist-Laufs,
Planfreigabe, Projektzugehörigkeit, Gitter, Zeit- und Raumbezug.
[Unterrichtsvorbereitung](../docs/web/de/unterrichtsprofile.md#unterricht-vorbereiten)
· [Serverregeln](klimacheck_web/server.py)
· [Laufpaarprüfung](klimacheck_web/lernpfade.py)
· [Projektrollen](klimacheck_web/zugaenge.py).

## Zweisprachige Webhilfe

Die Quellen liegen unter `docs/web/<sprache>/`. Pflege und Ergänzung von Sprachen
sind in der [Übersicht zur Webhilfe](../docs/web/README.md) beschrieben.

## Datenweg

```
Projekt (KC_DATEN/projekte/<p>): basis/ → paket/      Altablage: KC_PAKETE/<id>
   (offene Daten: standortpaket_exportieren.py; site/projekt.sh <p> basis)
                                         │  Standortpaket (spec/standortpaket.md)
web (Szenario = Maßnahmenliste, core/klimacheck_core/szenario.py; Meteo-Profil oder Messreihe)
                                         ▼
validation/palm/les_tag/fall_bauen.py --paket --szenario --hmax  ──▶  PALM-Job (KC_JOBS/<fall>)
                                         │
pmeteo (nur LES) → strahlung_einfuegen.py (gemessene Strahlung) → palmrun (Prozesszahl des Falls)
                                         ▼
web/klimacheck_web/ergebnisse.py ◀── OUTPUT: Maske (geländefolgend), 2-m/10-m-Diagnosen, xy, BIO; UTCI von KlimaCheck
```

- Szenario `ist` ist der unveränderte Standort. Weitere Szenarien sind JSON-Dateien
  `projekte/<standort>/varianten/<name>.json` (Altablage `KC_SZENARIEN/<standort>/<name>.json`) mit einer geordneten Liste von Maßnahmen
  (Belag, Vegetation, Bäume, Fassaden- und Dachbegrünung; Lagen in Metern im
  Paket-CRS). Löschen benennt die Datei in `.geloescht` um.
- Eine Maßnahme wird vor dem Speichern auf den Standort angewendet; ungültige
  Maßnahmen (Baum auf Gebäude, fehlende Maße, unbekanntes Material) werden nicht
  gespeichert.
- h_max wird über alle Szenarien eines Standorts bestimmt und dem Fallbau
  übergeben, damit alle Szenarien dasselbe Gitter und dieselben Puffer bekommen
  (Projektentscheidung, `docs/palm/methode-les-tagesgang.md`). Die Fallliste
  markiert Fälle, deren h_max vom aktuellen Wert abweicht (`≠h_max`): diese sind
  mit neueren Fällen nicht gitter­gleich.
- Neue Fallnamen bestehen aus Projektkürzel, Szenario und Kennung der Rechenparameter.
  Der Fallname bleibt auf 80 Zeichen begrenzt. Ein vorhandener Jobordner bleibt erhalten.
  [Fallname und Herkunft](../docs/ablage.md#standort-und-projekt).
- Vegetation in drei Stufen, frei kombinierbar: Zellvegetation mit Pinsel (Baumzellen, Hecke,
  entfernen; Legacy-Logik), Parameterbaum (Höhe, Ansatz, Radius, Dichte) und PALM-Baum
  (Gattung aus palm_csd, Höhe/Kronendurchmesser/LAI optional, sonst Vorgabe). Die Übersetzung
  nach PALM macht `core/klimacheck_core/vegetation.py`; PALM-Bäume erzeugt palm_csd.
- Der Legacy-Hof steht als Standortpaket bereit: `validation/palm/legacy_standort.py --ziel KC_PAKETE/legacy_hof`.
- Bäume ohne vollständige Maße werden angezeigt (orange gestrichelt), nicht
  ergänzt. Der Fallbau bricht dann ab, außer „unvollständige Bäume weglassen“ ist
  gesetzt; die weggelassenen Bäume stehen in `<fall>_fall.json`.

## Installation und Start

Eine gemeinsame venv für Strang 2 (Import, Export, Fallbau, Web) unter
`~/dev/klimacheck/.venv`; das Systempython bleibt unberührt:

```bash
bash ~/dev/klimacheck/scripts/venv_anlegen.sh --test   # anlegen und alle Tests ausführen
# PALM-Umgebung laden, damit palmrun im PATH ist, dann:
~/dev/klimacheck/web/starten.sh                        # http://127.0.0.1:8008
```

`starten.sh` nutzt immer die Repo-venv (`KC_VENV` überschreibt den Ort), auch wenn
gerade eine andere venv aktiv ist, und prüft vorab die Pakete. Der Fallbau läuft mit demselben Python
(`KC_PYTHON`). PALM-meteo bleibt in seiner eigenen venv (`KC_PMETEO_VENV`).

Umgebungsvariablen (Daten- und Arbeitsordner in `core/klimacheck_core/ablage.py`, übrige in `klimacheck_web/speicher.py`):

| Variable | Vorgabe | Inhalt |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Wurzel des Datenordners ([Ablage](../docs/ablage.md)); die Ordner darunter gelten, solange ihre eigene Variable nicht gesetzt ist |
| `KC_PAKETE` | `$KC_DATEN/pakete` | je Standort ein Paketordner (Altablage; zuerst gilt `$KC_DATEN/projekte/<id>/paket`) |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Szenario-JSON (Altablage; Projekte: `varianten/`) |
| `KC_JOBS` | `$KC_PALM_ARBEIT/JOBS` | PALM-Jobordner (`palmrun` sucht dort; `core/klimacheck_core/ablage.py`) |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Arbeitsordner von `palmrun` |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | venv mit `pmeteo` |
| `KC_PALMRUN_OPTIONEN` | `-c gfortran_parallel -a "d3#" -X 8 -v -z` | `-a` setzt `palmteile` bei LES je Teil selbst; Konfiguration aus `core/klimacheck_core/laufzeit.py` (`PALM_KONFIG`), 0.1 rechnet mit `gfortran_default` |
| `KC_SICHERUNG_MIN` | `60` | Abstand der Sicherungspunkte von LES-Läufen in Minuten Wandzeit ([Laufverwaltung](../docs/laufverwaltung.md#sicherungspunkte-les-in-teilen)) |
| `KC_PYTHON` | Python des Servers | für `fall_bauen.py` (netCDF4, pyproj, rasterio, geopandas) |

Daten liegen außerhalb des Repositorys (CLAUDE.md: keine Geodaten im Repo).

## Webhilfe bauen und prüfen

Die Nutzer-, Admin- und Datenschutzhilfe aus den Repository-Quellen erzeugen:

```bash
python3 web/hilfe_bauen.py
```

Den gespeicherten Ausgabestand ohne Schreiben mit denselben Quellen vergleichen:

```bash
python3 web/hilfe_bauen.py --pruefen
```

Der Hauptaufruf erzeugt zunächst alle Ausgaben im Speicher und weist eine während
der Erzeugung geänderte Quellenbindung vor dem Schreiben zurück
(hilfe_bauen.main zwischen quellstand und erzeuge_ausgaben).
Der Schreibschritt überspringt Dateien mit bereits identischem Inhalt
(hilfe_bauen.schreibe_ausgaben).
Materialfestlegungen in den Repository-Quellen pflegen; alte HTML-Tabellen nicht
als Ersatzquelle verwenden.

## Tests

```bash
python3 -m unittest discover -s web/tests        # Ablage ohne Zusatzpakete, Ergebnisse mit netCDF4
```

Getestet: Szenario anlegen/kopieren/zurücknehmen/löschen, Ist bleibt unverändert,
ungültige Maßnahmen werden nicht gespeichert, h_max über alle Szenarien, Schutz
vor Pfadangaben in Namen, Fallnamen ohne Überschreiben, Laufstatus, Kernausschnitt
und Nord-Süd-Orientierung der PALM-Ausgabe.

## Historischer Umfang der ersten Oberfläche

Die erste Planung enthielt offene Punkte zu Sonnensegeln, Projekt-Reitern,
Gruppensitzungen und Baumdaten. Die aktuelle Weboberfläche verwaltet
Projekte, Lernzugänge, Kurszuordnungen und Szenariofreigaben. Der
mitgelieferte Leitfaden beschreibt die verfügbaren Bearbeitungsschritte
für Standortdaten und Vegetation.
[Bedienung](../docs/web/de/anleitung.md) · [Rollen und Zugänge](../docs/web/de/zugaenge.md).

## Ziel und Prüfanforderungen des ursprünglichen Plans

Ziel der Oberfläche und Gruppenbetrieb aus der Planung vom 10.11.2026: `legacy/planung-eigener-kern/web-ziel-und-pruefanforderungen.md`
(nur im privaten Repository).
