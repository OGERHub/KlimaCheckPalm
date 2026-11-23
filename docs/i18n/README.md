# i18n für 1.1: Codes und Sprachmodule

Umsetzung von [ADR 0005](../adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md). Stand 22.11.2026.

## Vorgehen

1. Bestandsaufnahme: `python3 scripts/codeliste.py --daten "$KC_DATEN"` schreibt [codeliste.csv](codeliste.csv)
   (Schlüssel aus den Daten = Gruppe A, mit Adapter; nur im Code = Gruppe B, ohne Adapter; fremde Formate = C, bleiben).
2. Prüfrunden je Dateiart: Vorschlag mit Beispiel und nachgelesener Bedeutung, Durchsicht durch den Projektleiter,
   Ergebnis als Zuordnungstabelle (Grundlage des Adapters 1.0 → 1.1).

| Runde | Prüfdatei | Zuordnung | Stand |
|---|---|---|---|
| 1 Fall-Datei | [pruefung-1-fall.md](pruefung-1-fall.md), Durchsicht [pruefung-1-fall_kurz_geprueft.md](pruefung-1-fall_kurz_geprueft.md) | [codes-fall.csv](codes-fall.csv) | entschieden |
| 2 Rezepte (Standort, Fall, Antrieb) | [pruefung-2-rezepte.md](pruefung-2-rezepte.md) | [codes-rezepte.csv](codes-rezepte.csv) | entschieden |
| 4 Batch, Antriebsprofile, Antriebsreihen | [pruefung-4-batch-antrieb.md](pruefung-4-batch-antrieb.md) | [codes-batch-antrieb.csv](codes-batch-antrieb.csv) | entschieden |
| 5 Paketmaterialien, Pflanzen | [pruefung-5-materialien-pflanzen.md](pruefung-5-materialien-pflanzen.md) | (Tabelle folgt mit der Runde Materialliste) | entschieden; Wurzelkennungen offen |
| 6 Wurzelkennungen der Materialien | [pruefung-6-materialliste.md](pruefung-6-materialliste.md) | [codes-materialien.csv](codes-materialien.csv) (637 bestehende + 22 neue) | Regeln entschieden; `own:`- und `legacy:`-Namen in Durchsicht |
| 7 Projekt, Paket, Ablage, Unterrichts- und Rechenprofile | [pruefung-7-projekt-paket-ablage-profile.md](pruefung-7-projekt-paket-ablage-profile.md) | – | entschieden (Tabelle F Antriebsnamen, Rasterkonvention, Ablage-Migration) |
| 8 Szenarien und Maßnahmen | [pruefung-8-szenarien.md](pruefung-8-szenarien.md) | – | entschieden |
| 9 Standortkonfiguration und Importberichte | [pruefung-9-standort-importberichte.md](pruefung-9-standort-importberichte.md) | – | in Durchsicht |
| (Zuordnung ENVI-met) | – | [codes-envimet.csv](codes-envimet.csv) (45 Kennungen + 8 Hecken offen) | entschieden außer Hecken |
| 10 Exporte nach QGIS, Kartierungs-GeoPackage | [pruefung-10-exporte-qgis.md](pruefung-10-exporte-qgis.md) | – | entschieden |
| 11 Zugänge, Besuchshistorie, Impressum, Protokoll | [pruefung-11-zugaenge-protokoll.md](pruefung-11-zugaenge-protokoll.md) | – | entschieden |
| 3 Laufbericht | [pruefung-3-bericht.md](pruefung-3-bericht.md) | [codes-bericht.csv](codes-bericht.csv) | entschieden |

## Sprachmodul

[Bestandsaufnahme und Gliederung](sprachmodul-plan.md) (entschieden 22.11.2026; erster Durchlauf: Schicht 4 Wertelisten).

- [i18n-Prüfbericht und offene Arbeiten](i18n-todo.md)
- [Fachprüfung des DE/EN-Transfers und offene Ausgabepfade](transferpruefung.md)
- [Roadmap für Schicht 3 – Berichte und Exporte](roadmap-schicht-3.md)

## Regeln (entschieden)

- **Amerikanische Schreibweise** in allen Codes (`gray`, `fiber`, `color`, `meter`), weil in Fachsoftware üblicher (Entscheid 22.11.2026).
- Codes englisch in snake_case; **Einheit immer als Endung** (`_m`, `_deg`, `_ms`, `_c`, `_pct`, `_h`, `_min`, `_s`, `_utc`, `_wm2`, `_gkg`, `_hpa`, `_octa`, `_w_m2k`); dimensionslose Größen ohne (Anteile, Faktoren, LAI). Ausnahme nur fremde Formate (PALM-Namelist, DWD-Spalten).
- **Einheiten, dreifach abgesichert** (Entscheid 22.11.2026): Einzelwerte tragen die Einheit als Endung (bleibt auch in CSV-Köpfen, GeoPackage-Feldern und GeoTIFF-Tags erhalten); Größen-Objekte mit mehreren Zahlen (Kennzahlen, Spaltenbeschreibungen) bekommen ein Feld `unit` in CF-Schreibweise (`degC`, `m s-1`, `W m-2`); das Datenwörterbuch führt die Einheit je Code, ein Test prüft Endung gegen Eintrag.
- Länge der Codes ist kein Problem für die Oberfläche: dort erscheinen die Beschriftungen aus dem Sprachmodul, nicht die Codes.
- Vollständige IDs (`<namensraum>:<name>`) sind der Schlüssel; gleiche Namen in verschiedenen Namensräumen sind erlaubt.
- Kartierungs-GeoPackages und QGIS-Projekte der Lehrenden bleiben unverändert (Ebenen- und Feldnamen deutsch); gelesen über eine Zuordnungstabelle. Neue Exporte und Pakete sind englisch.
- Namen fremder Formate bleiben (PALM-Namelist und NetCDF, DWD, OSM, WFS, ENVI-met-Kennungen, SOLWEIG-Kennungen wie `solweig:port:Roofs(buildings)`); sie sind von der Schreibregelprüfung ausgenommen.
- **Meldungen** sind `{code, params}`; alte Texte ohne passendes Muster bleiben als `{"code": "legacy_text", "text": {"de": …}}` erhalten.
- **Laufende Nummern ab 1** (Maßnahmen, Batch-Einträge), in Daten und Oberfläche; nur Rasterindizes bleiben 0-basiert.
- Anzahlen heißen `*_count`, Kennungen `*_id`, Schalter `*_enabled`.
- Freitexte (Herkunftshinweise, Lizenzen, Nachträge) bleiben Freitext und werden nicht übersetzt.
- Markerdateien: `FERTIG` → `DONE`, `ABGEBROCHEN` → `ABORTED`, `WARTET` → `WAITING` (seit 22.11.2026, Inhalt JSON mit `reasons`, [Prüfbogen 7](sprachmodul-2g-lauf-batch.md)) (der Adapter setzt auch Dateinamen um); `BATCH` bleibt.
- Antriebsnamen werden mit einer Tabelle umgestellt (`heisser_tag` → `hot_day`, `heiss37_*` → `hot37_*`, `try2015_hitze` → `try2015_heat` …; Runde 7, Tabelle F), gleich an allen Fundstellen.
- Szenarioname `ist` wird `baseline`; bestehende Laufkennungen (`kc_liebig_ist_3`) bleiben Namen.

## Zweck und Tags: Basiscodes plus Freitext

Basiscodes (aus der automatischen Kennzeichnung in `core/klimacheck_core/laufkennzeichnung.py`): Zweck
`reference_case`, `intervention_comparison`, `ensemble_spread`; Tags `baseline`, `trees`, `pavements`,
`green_roofs`, `green_facades`, `les_ensemble`, `test_case`, dazu seit 22.11.2026 `vegetation` und `buildings`
(Tag je Maßnahmentyp: [Prüfbogen 3](sprachmodul-2c-rezept-antrieb.md), Abschnitt B). Alles andere ist natursprachlicher Zusatz.

Weil freie Eingaben, die einem Code entsprechen, ständig vorkommen werden, sorgt das System dafür:

1. **Abgleich beim Speichern:** jede freie Eingabe gegen Beschriftungen und Synonyme aller Sprachmodule
   (Groß/klein, Umlaute ä = ae, Einzahl/Mehrzahl vereinheitlicht); Treffer → Code, Rückmeldung in der Oberfläche.
2. **Pflege:** Admin-Bereich zeigt häufige freie Tags; Beförderung zum Code mit Beschriftung und Synonymen,
   Umbildung der vorhandenen Einträge per Skript mit Protokoll. Keine Codes je Projekt.
3. **Auswertung nur über Codes:** Filter, Vergleiche und Berichte zählen Codes; Freitext ist Beschreibung.

Freitext wird mit Sprachkennung gespeichert, je Sprache ein Feld: `{"de": "…"}` oder `{"de": "…", "en": "…"}`. Die Kennung setzt immer die Eingabemaske (Oberflächensprache, umstellbar), nie die Nutzerin von Hand; fehlt eine Sprache, zeigt die Oberfläche die vorhandene mit Hinweis.

## Für 1.1 vorgemerkte Fehler aus 1.0

- Laufbericht: die Grenze zum Oberflächenmodus steht in jedem Bericht, auch bei LES (`GRENZEN` in `web/klimacheck_web/bericht.py`); in 1.1 nur bei `mode = surface`. In 1.0 bewusst nicht berichtigt (Entscheid 22.11.2026).
