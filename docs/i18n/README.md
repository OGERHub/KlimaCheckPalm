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
| 3 Bericht | – | – | offen |

## Regeln (entschieden)

- Codes englisch in snake_case; Einheit als Endung (`_m`, `_deg`, `_ms`, `_c`, `_pct`, `_h`, `_min`, `_utc`).
- Namen fremder Formate bleiben (PALM-Namelist und NetCDF, DWD, OSM, WFS, ENVI-met-Kennungen).
- Anzahlen heißen `*_count`, Kennungen `*_id`, Schalter `*_enabled`.
- Freitexte (Herkunftshinweise, Lizenzen, Nachträge) bleiben Freitext und werden nicht übersetzt.
- Szenarioname `ist` wird `baseline`; bestehende Laufkennungen (`kc_liebig_ist_3`) bleiben Namen.

## Zweck und Tags: Basiscodes plus Freitext

Basiscodes (aus der automatischen Kennzeichnung in `core/klimacheck_core/laufkennzeichnung.py`): Zweck
`reference_case`, `intervention_comparison`, `ensemble_spread`; Tags `baseline`, `trees`, `pavements`,
`green_roofs`, `green_facades`, `les_ensemble`, `test_case`. Alles andere ist natursprachlicher Zusatz.

Weil freie Eingaben, die einem Code entsprechen, ständig vorkommen werden, sorgt das System dafür:

1. **Abgleich beim Speichern:** jede freie Eingabe gegen Beschriftungen und Synonyme aller Sprachmodule
   (Groß/klein, Umlaute ä = ae, Einzahl/Mehrzahl vereinheitlicht); Treffer → Code, Rückmeldung in der Oberfläche.
2. **Pflege:** Admin-Bereich zeigt häufige freie Tags; Beförderung zum Code mit Beschriftung und Synonymen,
   Umbildung der vorhandenen Einträge per Skript mit Protokoll. Keine Codes je Projekt.
3. **Auswertung nur über Codes:** Filter, Vergleiche und Berichte zählen Codes; Freitext ist Beschreibung.

Freitext wird mit Sprachkennung gespeichert: `{"text": "…", "lang": "de"}`.
