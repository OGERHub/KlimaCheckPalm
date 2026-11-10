# PALM-Strang: Stand und nächste Schritte

Stand: 11.11.2026, 01 Uhr. Übergabe für die nächste Arbeitssitzung.

## Erreicht

- PALM 25.10.1 (Commit `d0c15822`) auf hal2 gebaut (`~/dev/_palm_build`, Quelle
  `~/dev/_palm_src`, Build mit `CMAKE_POLICY_VERSION_MINIMUM=3.5` wegen CMake 4).
  `palmtest urban_environment` besteht den Referenzvergleich.
- Oberflächenmodus (Spinup ohne Atmosphäre) ist der Weg für Variante B
  ([Audit](audit.md), [Entscheidungen](decisions.md)).
- Legacy-Szene v0.8 auf 100 × 100 m bei 1 m: ein Tag in 92 s CPU-Zeit mit
  8 Prozessen (401,8 s mit 2). Mehr als 8 Prozesse bringen bei dieser Größe
  nichts. Strahlung alle 300 s statt 60 s: 65,9 s. Sichtfaktoren aus Datei:
  Initialisierung 0,3 statt 8,6 s. Bericht:
  [validation/ergebnisse/2026-11-10_palm_oberflaechenmodus](../../validation/ergebnisse/2026-11-10_palm_oberflaechenmodus/bericht.md).
- Ergebnisse geprüft: Tagesgang und Schatten plausibel; ein Punktwert
  (309,091 K) mit ncview unabhängig bestätigt. Modelltag ist der 30. Juni,
  nicht der 1. Juli (Spinup endet am Startzeitpunkt).
- RANS `tke-l` bei 1 m: Zeitschritt 0,034 s, diffusionsbegrenzt; rund
  0,28-fache Echtzeit auf 2 Kernen.
- Werkzeuge im Repo: `validation/palm/schulhof_synthetisch.py` (Treiber aus
  Legacy-Szene), `cdf_lesen.py` (NetCDF ohne netCDF4), `karte_bodenschnitt.py`,
  `messreihe/` (Fälle, Nachtlauf, Durchsatz, Auswertung).
- Datenschnittstelle: `core/klimacheck_core/` (Standortpaket prüfen,
  Materialkatalog 0.1, Adapter zum Static Driver), 9 Tests;
  `spec/standortpaket.schema.json`.

## Läuft / liegt bereit

- Nachtlauf (`~/dev/_palm_runs/messreihe/nacht.sh`, Log `nacht.log`): erst
  RANS-/LES-Fenster, dann Kernbindung P/E, Wiederholungen, 300 × 200 m,
  Durchsatz, Auswertung. Fertig, wenn `ergebnisse/NACHTLAUF_FERTIG` existiert.
- Vor dem Nachtlauf beendete Fälle: `m_x8`, `m_x16`, `m_svfin`, `m_rad300`,
  `m_ref1`, `m_ray`, `m_dx2` (22 s Wandzeit).

## Nächste Schritte (Reihenfolge)

1. Nachtlauf auswerten: `zusammenfassung.md/.json` lesen, Differenzkarten der
   Abstriche gegen `m_x8` zeichnen, RANS/LES-Fenster bewerten, Messbericht
   und `messwerte.json` nachführen.
2. Annahmen der Prüfszene ersetzen: Gebäudetyp Schule (office 1951–2000),
   Kronendichte aus Katalog statt 1,0 m²/m³ über die ganze Krone.
3. Ersten echten Standort rechnen: Helios-Import (`site/helios-autoimport`)
   als Standortpaket exportieren (GeoTIFF + `paket.json` nach Schema), dann
   `core/klimacheck_core/palm_treiber.py` → Static Driver → Oberflächenmodus.
   Läuft in der Helios-Umgebung (rasterio, geopandas, netCDF4).
4. Wetterantrieb: Patch an `time_integration_spinup.f90` (pt, q, Wind aus
   Zeitreihe statt Sinusformel) und `radiation_control` (`external` auch im
   Spinup), dazu Einleser für TRY/EPW. GPLv3-Patch, getrennt im Repo führen.
5. Szenariomanager auf dem Standortpaket, danach Oberfläche (asynchrone
   Läufe; Server mit mehreren 8-Kern-Läufen parallel).

## Bekannte Grenzen

- Oberflächenmodus: Luft und Wind vorgegeben; keine lokale Kühlung durch
  Bäume, kein Windschutz. RANS-/LES-Fenster oder URock als Ergänzung.
- PCM-Transpiration ohne Kopplung an den LSM-Bodenspeicher (feste Werte).
- RTM unterstützt zyklische Ränder nicht (Warnung RAD0031): Randpuffer lassen.
- Kernbindung: `taskset` wird von mpirun übergangen; Bindung über
  `mpirun --cpu-set` in eigenen Konfigurationen (`gfortran_P`, `gfortran_E`).
