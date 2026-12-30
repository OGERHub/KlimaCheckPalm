# core – Strang A: Adapter zwischen Standortpaket und PALM

Der Kern übersetzt [Standortpaket](../spec/standortpaket.md), Szenario und
Wetter in die Eingaben von PALM 25.10.1. Er berechnet unter anderem
Wetterprofile, Vorlauf- und Bodenanfangszustände, HOSTRADA-Strahlung und
Komfortgrößen. Für LES schreibt der Fallbauer die dokumentierten
PALM-Quelltextkorrekturen je Fall. Die Strömung, Oberflächenenergiebilanz
und Strahlung im Gebiet berechnet PALM.
[SCIENCE](../SCIENCE.md) · [Verfahren und Belege](../docs/palm/eigene-physik.md)
· [ADR zum PALM-Vorrang](../docs/adr/0002-palm-vorrang.md).

## Module (`klimacheck_core/`)

| Modul | Aufgabe | Tests (`core/tests/`) |
|---|---|---|
| `standort.py` | Standortpaket im Speicher (`Standort`, `Baum`), Prüfung nach der Spezifikation, Lesen und Schreiben (GeoTIFF/GeoPackage, braucht dort rasterio/geopandas), Modell- und Weltkoordinaten | `test_palm_treiber.py`, `test_paket_materialien.py` |
| `materialkatalog_v0_1.json` | Belagkatalog: Materialcodes → PALM-Typen; eigene Werte und Kronendichten als Verweis `db:<Kennung>#<Eigenschaft>` auf die Materialdatenbank (aufgelöst in `standort.lade_katalog`) | ebd., `test_materialhilfe.py` |
| `materialbestand.py`, `materialdatenbank.json` | Materialdatenbank, einzige Quelle der Materialwerte (PALM-Tabellen mit Zeilenbeleg, Projektmaterialien, Baumwerte mit Literatur, Projektannahmen); `wert`, `palm_tabelle`, `oberflaechen` | `test_materialdatenbank.py`, `test_materialwerte_im_code.py` |
| `palm_treiber.py` | Standortpaket → statischer Treiber (PIDS): Orientierung, Materialien, Gebäude-IDs, Kronen, Begrünung, Wasser mit gesetzter Temperatur | `test_palm_treiber.py`, `test_begruenung.py` |
| `vegetation.py` | Vegetation in drei Bearbeitungsstufen und Adapter auf LAD/BAD | `test_vegetation.py` |
| `palm_baum.py` | Einzelbäume über den Baumgenerator von palm_csd (zur Laufzeit aus der PALM-Installation, `KC_PALM_CSD`); Baumbibliothek (Literaturwerte je Gattung) aus der Materialdatenbank | `test_baumbibliothek.py`, `test_vegetation.py` |
| `szenario.py` | Szenario = Ist-Standort + Maßnahmenliste (Belag, Baum, Begrünung); Prüfung je Maßnahme | `test_szenario.py` |
| `antrieb.py` | Antrieb: ideales Meteo-Profil mit linearem Temperatur- und Feuchtetagesgang oder gemessene Reihe (Stationsdaten, Wassertemperatur), stündliche Randprofile, PALM-meteo-Konfiguration, Strahlungsreihe, Sonnenstand und LES-Fenster | `test_antrieb.py` |
| reihen_import.py, messreihe.py, ortszeit.py | Import, Herkunft, Zuordnung und Zeitbezug der Meteoreihen | test_antrieb.py, Webtests zum Reihenimport |
| hostrada.py | Zellreihen, zeitlicher Bezug der Globalstrahlung, Diffus- und Gegenstrahlung | test_hostrada.py |
| boden.py | Bodenanfang aus Jahreswelle, Handwert oder Ersatzwert des Idealtags | test_boden.py |
| materialprofile.py | Auflösen und Binden eigener Material- und Schichtdefinitionen | test_materialprofile.py |
| palm_quelltext.py | Quelltextkorrekturen je LES und Herkunftsprotokoll | test_palm_quelltext.py |
| `domain.py` | vertikales Gitter (LES-Regel, Geländerelief, gleiche Stufen in PALM und PALM-meteo), Puffer, Kernmaske, Zuschnitt | `test_domain.py` |
| `komfort.py` | UTCI in der Nachbearbeitung (Bröde et al. 2012 über pythermalcomfort), Feuchte aus q, Wind auf 10 m | `test_komfort.py` |
| `ablage.py` | Datenwurzel `KC_DATEN`, PALM-Arbeits- und Jobordner; einzige Vorgabe in Python | `test_ablage.py` |
| `laufzeit.py` | Laufzeitschätzung je Puffer sowie Prozesszahl aus Gittergröße und Kernbudget | `test_laufzeit.py` |
| `fft_vorschau.py`, `rechenzeit.py` | Gittervorschau und Laufzeitspanne aus der hinterlegten Eichung | `test_fft_vorschau.py` |
| `fallrezept.py` | Vollständiger vorgelagerter Fallvertrag, Eingabekopien/Prüfsummen, gemeinsame CLI-/Web-/Batchvorgaben | `test_fallrezept.py` |
| `laufkennzeichnung.py` | Organisatorische Domain-/Zweck-/Tagzuordnung; von Rechenparametern getrennt | `test_laufkennzeichnung.py` |
| `ressourcen.py` | Gemeinsame Zulassung bis alle physischen Kerne (creu 27.12.2026), Schätzung von Speicherblöcken und Prüfung real verfügbaren RAMs; keine automatische Speicherbeendigung | `test_ressourcen.py` |
| `referenzzustand.py`, `modellexport.py` | Aufgelöster Modellzustand, Domain-NetCDF, GeoPackage und Archiv der vorbereiteten Falleingaben | `test_referenzzustand.py`, `test_modellexport.py`, `test_referenz_export.py` |
| `zuschnitt.py` | Komprimiert PALM-Ausgaben (NetCDF4-classic, `zlib` Stufe 4). Der Standardzuschnitt nutzt den Kern mit einem auf ganze Zellen abgerundeten 10-m-Rahmen, mindestens eine Zelle. Der Höhenschnitt `relief + 3 · h_max` betrifft die 3D-Atmosphärenachsen. Der Expertenmodus behält die volle Höhe, die entsprechende Forschungsoption die ganze 3D-Domain. Das Manifest enthält Randprofile und Maxima der direkten Einstrahlung. Die Kernmaske bleibt auf dem ursprünglichen Gitter. | `test_zuschnitt.py` |

Wer die Module aufruft: `validation/palm/les_tag/fall_bauen.py` (Fallbau), die Weboberfläche
([web/](../web/README.md)) und die Projektwerkzeuge in `site/gemeinsam/scripts`
([Werkzeuge](../docs/werkzeuge.md)).

## Regeln

- Der Kern importiert nichts aus `site/`, `web/` oder `validation/`.
- PALM liegt außerhalb des Repositorys. Die GPL-Patches stehen unter install/patches/. palm_csd wird zur Laufzeit geladen.
- Annahmen stehen im Materialkatalog und in den Docstrings mit Quelle (PALM-Datei und Zeile oder
  Literatur aus [literatur.bib](../docs/literatur/literatur.md)).

## Tests

```bash
python3 -m unittest discover -s core/tests      # nur numpy; rasterio, palm_csd, pythermalcomfort werden übersprungen
.venv/bin/python -m unittest discover -s core/tests   # vollständig (Repo-venv)
```
