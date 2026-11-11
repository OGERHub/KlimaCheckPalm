# PALM-Strang: Verlauf 10./11.11.2026

> **Verlauf, nicht mehr fortgeschrieben.** Offene Punkte stehen im [Softwarestand](../softwarestand.md), Abschnitt 5. Die Messwerte unten (Skalierung, Streuung, Kernbindung) gelten weiter.

> **Neuester Stand (11.11.2026, 10 Uhr):** LES-Tagesgang über Offline-Nesting, siehe [methode-les-tagesgang.md](methode-les-tagesgang.md), [ADR 0003](../adr/0003-les-tagesgang-offline-nesting.md) und [Softwarestand](../softwarestand.md). Die Abschnitte unten beschreiben den Stand davor.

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

## Erste Serie ausgewertet (11.11.2026, 01:20)

Bezug `m_x8` (8 Prozesse, 92,2 s CPU). Abweichung der Oberflächentemperatur
über alle Stunden und Zellen:

| Fall | CPU s | RMSE K | max. |ΔT| K |
| --- | --- | --- | --- |
| 16 Prozesse / E-Kerne / Sichtfaktoren aus Datei | 92,7–98,7 | 0,00 | 0,00 |
| Strahlung alle 300 s | 65,9 | 0,21 | 11,8 |
| 1 Reflexion | 88,9 | 0,01 | 0,18 |
| gröberes Raytracing (40/20) | 66,4 | 0,42 | 34,9 |
| 2-m-Gitter (gegen 2 × 2 gemittelten Bezug) | 14,3 | 1,95 | 34,2 |

Ergebnisse sind unabhängig von Prozesszahl und Zerlegung. Atmosphärenfenster
(15 min ab 12 UTC, 8 Prozesse): RANS `tke-l` 1594 s CPU, Zeitschritt 0,03 s;
RANS `tke-e` numerisch kollabiert (Zeitschritt bis 0,0002 s, Ende nach 0,56 s
Modellzeit, trotzdem als ok gemeldet); LES 174 s CPU, Zeitschritt 0,38 s.
In beiden lauffähigen Fenstern steigt θ bodennah in 15 min um rund 3,5 K;
die Fenster sind nicht stationär. Offen: RMSE um 12 UTC (Zeitabgleich in
`auswerten.py` zu eng, Toleranz 1 s gegen Ausgabezeiten mit Versatz).

## Vorbereitet: LES mit offenen Rändern und TRY-Antrieb (11.11.2026, 01:30)

RANS ist für 1 m verworfen (Zeitschritt diffusionsbegrenzt, `tke-e` instabil).
Fälle `kc_les_0720` und `kc_les_0721` in `~/dev/_palm_runs/JOBS/`: Werte aus
`try2015.FOX` (ENVI-met-JSON-Forcing; Datumsangaben 2018, Zeit MEZ), 13 MEZ =
12 UTC. 21.07.: 32,5 °C, 8,2 g/kg, 3,0 m/s aus 187°; 20.07.: 27,6 °C,
8,9 g/kg, 2,1 m/s aus 139°. Offene Ränder auf der Luv- und Leeseite,
LES `1.5-order`, 30 min. Annahmen: höhenkonstantes Anfangs-/Einströmprofil
(nur 2-m- und 10-m-Werte in der TRY), Vorlauf-Sinus an TRY-Min/Max angepasst,
Klarhimmel. Für echte Profile: ERA5.

## Nachtlauf ausgewertet (11.11.2026, 08:30)

- Streuung: Wiederholungen von `m_x8` 99,0 und 98,9 s CPU gegen 92,2 s;
  Felder identisch (RMSE 0,00 K). Laufzeitunterschiede unter rund 10 % sind
  nicht belastbar.
- Skalierung bleibt auch auf 300 × 200 m flach: 778,8 / 789,9 / 750,7 s CPU
  bei 8 / 16 / 24 Prozessen (100 × 100 m: 92,2 s bei 8, 85,2 s bei 20).
  Durchsatz: drei gleichzeitige 8er-Läufe brauchen je 189–206 s statt 92 s;
  zusammen 217 s Wandzeit statt rund 300 s nacheinander. Befund passt zu einer
  gemeinsamen Grenze (Speicherbandbreite oder Leistungsbudget des Laptops);
  welche, ist nicht gemessen (Taktfrequenz während des Laufs mitschreiben).
- Kernbindung wirkungslos: auch mit `mpirun --cpu-set … --bind-to hwthread`
  liefen die P-Prozesse auf E-Kernen (`kerne.txt`); E-Läufe brachen ab. Der
  Vergleich P/E ist damit nicht durchgeführt.
- RMSE um 12 UTC: Strahlung alle 300 s 0,04 K (Fehler entstehen bei schnell
  wandernden Schatten morgens und abends), gröberes Raytracing 0,89 K,
  2-m-Gitter 3,27 K.
- LES mit offenen Rändern in beiden Richtungen lehnt PALM ab (PAC0260).
  Korrigiert: Einströmung von Süden (`bc_ns = 'dirichlet/radiation'`),
  zyklisch in x, `psolver = 'multigrid'`.
