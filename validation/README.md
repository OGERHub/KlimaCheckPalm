# validation – Fallbau, Prüfläufe und Validierung

Werkzeuge und Prüfunterlagen für KlimaCheck 0.1.0.

Der historische Geometrievergleich benötigt die ursprüngliche `geometry.json` aus v0.8.
Bei Bedarf ihren Pfad als `KC_LEGACY_GEOMETRIE` angeben. Der Test überspringt
diesen Vergleich, wenn die historische Eingabe fehlt.

| Ordner | Inhalt | Doku |
|---|---|---|
| `palm/les_tag/` | Fallbau für PALM (`fall_bauen.py`), gemessene Strahlung in den dynamischen Treiber, Treiber- und NaN-Prüfung, Vergleichsauswertungen | [Methode](../docs/palm/methode-les-tagesgang.md) |
| `palm/burntest/` | Burntest A–D: Robustheit, Rauschen, Sensitivität, Modusvergleich | [Burntest](../docs/palm/burntest.md) |
| `palm/*.py` | Legacy-Hof als Standortpaket, synthetischer Schulhof, Treibervergleich, Karten, NetCDF-Leser, Schattenreichweite | [Werkzeuge](../docs/werkzeuge.md) |
| `ergebnisse/` | abgeschlossene Prüfberichte mit Datum | – |

Ein Vergleich gegen Messungen (Station Steinmühle, 27.06.2026) ist noch nicht gebaut
([Arbeitsstand](../STATE.md)). Nichts hier ist eine Validierung.
