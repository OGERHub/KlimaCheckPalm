# core – Strang A: Adapter zwischen Standortpaket und PALM

Der Adapter berechnet unter anderem Wetterprofile, Bodenanfangszustände,
HOSTRADA-Strahlung und Komfortgrößen. Für LES schreibt er die dokumentierten
PALM-Quelltextkorrekturen je Fall. Die Module und ihre Belegketten sind in
[SCIENCE](../SCIENCE.md) und den [eigenen Verfahren](../docs/palm/eigene-physik.md) beschrieben.

Stand 14.11.2026. Der Kern rechnet keine Atmosphäre. Er übersetzt ein Standortpaket
([spec/standortpaket.md](../spec/standortpaket.md)) und einen Antrieb in die Eingaben von PALM 25.10.1,
legt Gitter und Puffer fest und rechnet aus PALM-Ausgaben nach, was PALM selbst nicht liefert
(UTCI im Oberflächenmodus). Grundlage: [ADR 0002](../docs/adr/0002-palm-vorrang.md) (PALM-Vorrang) und
[ADR 0003](../docs/adr/0003-les-tagesgang-offline-nesting.md) (LES-Tagesgang über Offline-Nesting).
Die Planung eines eigenen Kerns (Geometrie, Strahlung, Leitung, Konvektion, Wasser, Kopplung) ruht,
ist aber nicht aufgegeben; ihr Diskussionsstand mit der Modulplanung steht in
`legacy/planung-eigener-kern/README.md` (nur im privaten Repository).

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
| `antrieb.py` | Antrieb: ideales Meteo-Profil (wie ENVI-met Simple Forcing) oder gemessene Reihe (Stationsdaten, Wassertemperatur), stündliche Randprofile, PALM-meteo-Konfiguration, Strahlungsreihe, Sonnenstand und LES-Fenster | `test_antrieb.py` |
| `domain.py` | vertikales Gitter (LES-Regel, Geländerelief, gleiche Stufen in PALM und PALM-meteo), Puffer, Kernmaske, Zuschnitt | `test_domain.py` |
| `komfort.py` | UTCI in der Nachbearbeitung (Bröde et al. 2012 über pythermalcomfort), Feuchte aus q, Wind auf 10 m | `test_komfort.py` |
| `ablage.py` | Datenwurzel `KC_DATEN`, PALM-Arbeits- und Jobordner; einzige Vorgabe in Python | `test_ablage.py` |
| `laufzeit.py` | Laufzeitschätzung je Puffer für Burntest und Batch | `test_laufzeit.py` |
| `fallrezept.py` | Vollständiger vorgelagerter Fallvertrag, Eingabekopien/Prüfsummen, gemeinsame CLI-/Web-/Batchvorgaben | `test_fallrezept.py` |
| `laufkennzeichnung.py` | Organisatorische Domain-/Zweck-/Tagzuordnung; von Rechenparametern getrennt | `test_laufkennzeichnung.py` |
| `ressourcen.py` | Gemeinsame Zulassung bis alle physischen Kerne (creu 27.12.2026), Schätzung von Speicherblöcken und Prüfung real verfügbaren RAMs; keine automatische Speicherbeendigung | `test_ressourcen.py` |
| `zuschnitt.py` | Nachbearbeitung fertiger PALM-Ausgaben (ADR 0006 Schritt 4): Horizontalschnitt auf Kern + Rahmen (`≤ 10 m`), Höhenschnitt `relief + 3 · h_max` (`zs_3d`/`zlad` ungeschnitten), NetCDF4-classic (`zlib` Stufe 4), Manifest `<fall>_ausgabe.json` mit R1-Rand-/Pufferprofilen und `rtm_rad_inswdir_up`-Gebietsmaximum bei unveränderter `<fall>_kern.npy` | `test_zuschnitt.py` |

Wer die Module aufruft: `validation/palm/les_tag/fall_bauen.py` (Fallbau), die Weboberfläche
([web/](../web/README.md)) und die Projektwerkzeuge in `site/gemeinsam/scripts`
([Werkzeuge](../docs/werkzeuge.md)).

## Regeln

- Der Kern importiert nichts aus `site/`, `web/` oder `validation/`.
- PALM-Code (GPLv3) kommt nicht ins Repository; palm_csd wird zur Laufzeit geladen.
- Annahmen stehen im Materialkatalog und in den Docstrings mit Quelle (PALM-Datei und Zeile oder
  Literatur aus [literatur.bib](../docs/literatur/literatur.md)).

## Tests

```bash
python3 -m unittest discover -s core/tests      # nur numpy; rasterio, palm_csd, pythermalcomfort werden übersprungen
.venv/bin/python -m unittest discover -s core/tests   # vollständig (Repo-venv)
```
