# Prüfbericht: PALM-Oberflächenmodus, erste Laufzeitmessung

Datum 10.11.2026. PALM 25.10.1 (Commit `d0c15822`), Build `gfortran_default`,
2 MPI-Prozesse, Rechner hal2 (Intel Core i9-14900HX). Werte aus den
CPU-Messdateien von PALM; maschinenlesbar in [messwerte.json](messwerte.json).
Fall: offizieller Testfall `urban_environment` (40 × 40 m, 2 m Gitterweite,
USM, LSM, RTM, PCM, RRTMG, Chemie). **Kein KlimaCheck-Standort, keine
Validierung, Ausgaben nicht inhaltlich geprüft.**

| Lauf | Simulierte Zeit | Schritte | CPU-Zeit |
| --- | --- | --- | --- |
| palmtest, Oberflächen-Spinup | 1200 s | 58 | 0,110 s |
| palmtest, Atmosphäre | 70 s | 93 | 2,179 s |
| `kc_spinup_day`, nur Oberflächenmodus | 86 400 s | 4162 | 9,308 s |
| `kc_spinup_day`, Initialisierung (davon Strahlung 0,341 s) | – | – | 0,408 s |

Befunde:

- Der offizielle Testfall läuft mit diesem Build und besteht den Vergleich mit
  der Referenzausgabe (`palmtest`: checks ok).
- Ein ganzer Tag im Oberflächenmodus ist mit `spinup_time = 86400` und
  `end_time = 0` lauffähig; der Zeitschritt lag im Mittel bei rund 21 s.
- Je simulierter Sekunde kostet der Oberflächenmodus hier rund 0,1 ms, die
  Atmosphäre rund 31 ms (palmtest-Lauf). Das gilt nur für diesen Fall; die
  Übertragung auf 1 m und 100 × 100 m ist nicht gemessen.

Offen: Ausgabe des Tagesgangs (`data_output_during_spinup`), inhaltliche
Prüfung der Oberflächentemperaturen, Messung bei 1 m auf 100 × 100 m und
300 × 200 m, Antrieb aus Wetterdatei statt Sinusformel.
