# validation – Fallbau, Prüfläufe und Validierung

Stand 14.11.2026, Version 0.9.13. Was hier liegt:

| Ordner | Inhalt | Doku |
|---|---|---|
| `palm/les_tag/` | Fallbau für PALM (`fall_bauen.py`), gemessene Strahlung in den dynamischen Treiber, Treiber- und NaN-Prüfung, Vergleichsauswertungen | [Methode](../docs/palm/methode-les-tagesgang.md) |
| `palm/burntest/` | Burntest A–D: Robustheit, Rauschen, Sensitivität, Modusvergleich | [Burntest](../docs/palm/burntest.md) |
| `palm/messreihe/` | Messreihe des Oberflächenmodus (Laufzeit, Skalierung, Streuung), Verlauf 10./11.11. | [Verlauf](../docs/palm/stand-und-naechste-schritte.md) |
| `palm/*.py` | Legacy-Hof als Standortpaket, synthetischer Schulhof, Treibervergleich, Karten, NetCDF-Leser, Schattenreichweite | [Werkzeuge](../docs/werkzeuge.md) |
| `ergebnisse/` | abgeschlossene Prüfberichte mit Datum | – |

Ein Vergleich gegen Messungen (Station Steinmühle, 27.06.2026) ist noch nicht gebaut
([Arbeitsstand](../docs/arbeitsstand.md)). Nichts hier ist eine Validierung.

## Prüfplan eines eigenen Kerns

Der Komponenten-, Leistungs- und Validierungsplan für den eigenen Kern ruht mit diesem
([legacy/planung-eigener-kern/validation-pruefplan.md](../legacy/planung-eigener-kern/validation-pruefplan.md));
seine empirischen Fälle (Göteborg, Lindenberg, Cabauw, Urban-PLUMBER, Landsat) bleiben Kandidaten für
die Validierung der PALM-Kette.
