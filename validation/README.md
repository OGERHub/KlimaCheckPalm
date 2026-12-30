# validation – Fallbau, Prüfläufe und Validierung

Übersicht über Fallbau, Prüfwerkzeuge und archivierte Nachweise.

| Ordner | Inhalt | Doku |
|---|---|---|
| `palm/les_tag/` | Fallbau für PALM (`fall_bauen.py`), gemessene Strahlung in den dynamischen Treiber, Treiber- und NaN-Prüfung, Vergleichsauswertungen | [Methode](../docs/palm/methode-les-tagesgang.md) |
| `palm/burntest/` | Burntest A–D: Robustheit, Rauschen, Sensitivität, Modusvergleich | [Burntest](../docs/palm/burntest.md) |
| `palm/messreihe/` | Messreihe des Oberflächenmodus (Laufzeit, Skalierung, Streuung), Verlauf 10./11.11. | [Verlauf](../docs/palm/stand-und-naechste-schritte.md) |
| `palm/*.py` | Legacy-Hof als Standortpaket, synthetischer Schulhof, Treibervergleich, Karten, NetCDF-Leser, Schattenreichweite | [Werkzeuge](../docs/werkzeuge.md) |
| `ergebnisse/` | abgeschlossene Prüfberichte mit Datum | – |

Die Ergebnisarchive gelten für ihre datierten Fälle und Quellstände.
Treiberprüfungen, Parität, Robustheit und Laufzeit belegen jeweils die
geprüfte Eigenschaft. Vergleiche mit Beobachtungen und die Frage nach der
empirischen Modellgüte haben eigene Anforderungen an Daten und Zeitbezug.
[Arbeitsstand](../STATE.md) · [Beobachtungsweg](../docs/web/de/unterrichtsprofile.md#mikroklima-auf-der-spur).

## Prüfplan eines eigenen Kerns

Der Komponenten-, Leistungs- und Validierungsplan für den eigenen Kern ruht mit diesem
(`legacy/planung-eigener-kern/validation-pruefplan.md` (nur im privaten Repository));
seine empirischen Fälle (Göteborg, Lindenberg, Cabauw, Urban-PLUMBER, Landsat) bleiben Kandidaten für
die Validierung der PALM-Kette.
