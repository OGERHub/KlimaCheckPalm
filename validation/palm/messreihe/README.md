# PALM-Messreihe (P2)

Arbeitskopie liegt in `~/dev/_palm_runs/messreihe/` (außerhalb des Repos, weil
die Läufe PALM-Code und große Ausgaben enthalten). Hier: versionierte Skripte
und Parametervorlagen.

- `faelle.py`: Fälle und ihre Änderungen an den Vorlagen
  - A Skalierung: 8, 16, 20 Prozesse ungebunden (2 Prozesse = `kc_hof100`); 32 geht bei 100 Zellen je Richtung nicht auf. Dazu 8 auf P-Kernen, 8 und 16 auf E-Kernen (taskset, Kerngruppen aus `lscpu`)
  - B Abstriche bei 8 Prozessen: Sichtfaktoren aus Datei, Strahlung alle
    300 s, 1 Reflexion, gröberes Raytracing, 2-m-Gitter
  - C Atmosphärenfenster: 6 h Oberflächenmodus bis 12 UTC, dann 15 min
    RANS (`tke-l`, `tke-e`) oder LES (`1.5-order`)
- `messreihe.sh`: erzeugt die Treiber mit `../schulhof_synthetisch.py`,
  rechnet alle Fälle, schreibt Wandzeiten und Systemdaten nach `ergebnisse/`
- `auswerten.py`: CPU-Zeiten, Abweichungen der Oberflächenfelder gegen
  `m_x8`, Wind- und θ-Kennwerte der Fenster

Antrieb in allen Fällen: Spinup-Sinus (22 °C ± 6 K), Klarhimmel; keine
Validierung, sondern Laufzeit- und Empfindlichkeitsvergleich.
