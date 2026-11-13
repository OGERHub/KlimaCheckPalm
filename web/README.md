# web – Ist-/Plan-Oberfläche (KlimaCheck Web 0.6.1)

Bedienung: [Kurzanleitung](../docs/web/kurzanleitung.md) und [Anleitung](../docs/web/anleitung.md)
(in der Oberfläche unter „Hilfe“; `static/hilfe.html` wird mit `python3 web/hilfe_bauen.py`
aus beiden erzeugt).

Lokale Weboberfläche: Standortpaket laden, Szenarien mit Maßnahmen anlegen,
daraus PALM-LES-Fälle bauen und starten, Ergebnisse im Hof ansehen und
Szenarien vergleichen. Aufbau nach `legacy/klimacheck-v0.8/app` (FastAPI, ein
Prozess, statisches HTML/JavaScript), Rechenkern ist PALM.

## Datenweg

```
site/helios-autoimport  ──standortpaket_exportieren.py──▶  Standortpaket (spec/standortpaket.md)
                                                                 │
web (Szenario = Maßnahmenliste, core/klimacheck_core/szenario.py)│
                                                                 ▼
validation/palm/les_tag/fall_bauen.py --paket --szenario --hmax  ──▶  PALM-Job (KC_JOBS/<fall>)
                                                                 │
pmeteo (Offline-Nesting-Treiber) → palmrun (8 Kerne)             ▼
web/klimacheck_web/ergebnisse.py  ◀── OUTPUT/<fall>_xy, _av_xy (Kern, Puffer ausgeblendet)
```

- Szenario `ist` ist der unveränderte Standort. Weitere Szenarien sind JSON-Dateien
  `KC_SZENARIEN/<standort>/<name>.json` mit einer geordneten Liste von Maßnahmen
  (Belag als Kreis oder Rechteck, Baum setzen, Baum entfernen; Lagen in Metern im
  Paket-CRS). Löschen benennt die Datei in `.geloescht` um.
- Eine Maßnahme wird vor dem Speichern auf den Standort angewendet; ungültige
  Maßnahmen (Baum auf Gebäude, fehlende Maße, unbekanntes Material) werden nicht
  gespeichert.
- h_max wird über alle Szenarien eines Standorts bestimmt und dem Fallbau
  übergeben, damit alle Szenarien dasselbe Gitter und dieselben Puffer bekommen
  (Projektentscheidung, `docs/palm/methode-les-tagesgang.md`). Die Fallliste
  markiert Fälle, deren h_max vom aktuellen Wert abweicht (`≠h_max`): diese sind
  mit neueren Fällen nicht gitter­gleich.
- Fallnamen `kc_<standort>_<szenario>_<n>`; ein bestehender Jobordner wird nie
  überschrieben.
- Vegetation in drei Stufen, frei kombinierbar: Zellvegetation mit Pinsel (Baumzellen, Hecke,
  entfernen; Legacy-Logik), Parameterbaum (Höhe, Ansatz, Radius, Dichte) und PALM-Baum
  (Gattung aus palm_csd, Höhe/Kronendurchmesser/LAI optional, sonst Vorgabe). Die Übersetzung
  nach PALM macht `core/klimacheck_core/vegetation.py`; PALM-Bäume erzeugt palm_csd.
- Der Legacy-Hof steht als Standortpaket bereit: `validation/palm/legacy_standort.py --ziel KC_PAKETE/legacy_hof`.
- Bäume ohne vollständige Maße werden angezeigt (orange gestrichelt), nicht
  ergänzt. Der Fallbau bricht dann ab, außer „unvollständige Bäume weglassen“ ist
  gesetzt; die weggelassenen Bäume stehen in `<fall>_fall.json`.

## Installation und Start (hal2)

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

Umgebungsvariablen (Vorgaben in `klimacheck_web/speicher.py`, Datenwurzel in `core/klimacheck_core/ablage.py`):

| Variable | Vorgabe | Inhalt |
| --- | --- | --- |
| `KC_DATEN` | `~/klimacheck_daten` | Wurzel des Datenordners ([Ablage](../docs/ablage.md)); die Ordner darunter gelten, solange ihre eigene Variable nicht gesetzt ist |
| `KC_PAKETE` | `$KC_DATEN/pakete` | je Standort ein Paketordner (Altablage) |
| `KC_SZENARIEN` | `$KC_DATEN/szenarien` | Szenario-JSON (Altablage) |
| `KC_JOBS` | `~/dev/_palm_runs/JOBS` | PALM-Jobordner (muss `KC_PALM_ARBEIT/JOBS` sein) |
| `KC_PALM_ARBEIT` | `~/dev/_palm_runs` | Arbeitsordner von `palmrun` |
| `KC_PMETEO_VENV` | `~/dev/_palm_meteo/.venv` | venv mit `pmeteo` |
| `KC_PALMRUN_OPTIONEN` | `-c gfortran_default -a "d3#" -X 8 -v -z` | |
| `KC_PYTHON` | Python des Servers | für `fall_bauen.py` (netCDF4, pyproj, rasterio, geopandas) |

Daten liegen außerhalb des Repositorys (CLAUDE.md: keine Geodaten im Repo).

## Tests

```bash
python3 -m unittest discover -s web/tests        # Ablage ohne Zusatzpakete, Ergebnisse mit netCDF4
```

Getestet: Szenario anlegen/kopieren/zurücknehmen/löschen, Ist bleibt unverändert,
ungültige Maßnahmen werden nicht gespeichert, h_max über alle Szenarien, Schutz
vor Pfadangaben in Namen, Fallnamen ohne Überschreiben, Laufstatus, Kernausschnitt
und Nord-Süd-Orientierung der PALM-Ausgabe.

## Noch nicht enthalten

Sonnensegel (folgen mit dem Static-Driver-Ausbau), Fassaden-/Dachmaßnahmen,
Gruppensitzungen (getrennter Zustand je Gruppe), Datenkorrektur unvollständiger
Bäume in der Oberfläche (gehört zur Nachdigitalisierung in QGIS).

## Ziel und Prüfanforderungen (ursprünglicher Plan)

Im Aufbau. Der technische Vorschlag bleibt FastAPI mit statischem
HTML/JavaScript. Szenarioverwaltung, Ergebniszuordnung und Gruppenisolation
können parallel zum frühen Kernaufbau entstehen; sie warten nicht auf eine
vollständige empirische Modellvalidierung.

Ab Stufe 2 der [ROADMAP](../ROADMAP.md) (P3/P4 der [Umsetzungsfolge](../docs/umsetzungsfolge.md)) ist ein technischer Ist-/Plan-Durchlauf
mit definierten Temperaturen und Referenzwind vorgesehen. In Stufe 5 wird er
mit der dynamisch gekoppelten Simulation verbunden. Vorgegebene Randzustände
und numerische/empirische Prüfergebnisse bleiben für die Nutzung erkennbar.

Kernfunktionen: Standort laden, Baum-/Belags-/Fassadenmaßnahme setzen,
Ist und Plan vergleichen (Oberfläche, Tmrt, PET/UTCI), Datenherkunft anzeigen
und je Gruppe einen getrennten Zustand führen. URock ist eine optionale
Windquelle und keine Voraussetzung für Komfortkarten.

Tests betreffen Szenariokennungen, unveränderten Ausgangszustand, richtige
Cache-/Ergebniszuordnung und unabhängige Gruppen. Physikalische Komponenten-
und Kopplungstests liegen beim Modellkern; ihre automatischen Berichte werden
für die jeweils betroffenen Ergebnisse übernommen.
