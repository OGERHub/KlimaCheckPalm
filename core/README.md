# core – Strang A: physikalischer Kern

Im Aufbau. Maßgebend sind [Modellziel](../docs/modell-und-implementierungsziel.md),
[Umsetzungsfolge](../docs/umsetzungsfolge.md) und
[Verfahrens-/Codezuordnung](../docs/literatur/zuordnung-bausteine.md).
Die Stufen bezeichnen fachliche Abhängigkeiten und keine globale Freigabekette.
Die Module sind geplant, nicht bereits implementiert. Sie sind
Schnittstellen: Ob ein Modul eine PALM-Routine aufruft, einen Adapter enthält
oder eine eigene Implementierung, entscheidet P0.4 der Umsetzungsfolge. Eine
eigene Implementierung braucht eine dokumentierte Begründung. Die Spalte
„Stufe“ bezieht sich auf die fachlichen Stufen der [ROADMAP](../ROADMAP.md).

| Modul | Vorrangig zu prüfende PALM-Quelle | Bestehende Kandidaten |
| --- | --- | --- |
| `geometry`, `radiation`, `receivers` | RTM | Prismen/DDA und Strahlungsfeld laut Zustandsvertrag |
| `vegetation` | PCM mit RTM | LAD-Säulen, `T_leaf = T_air` |
| `materials`, `conduction` | USM/BSM, LSM | gemeinsame implizite 1D-Leitung |
| `convection` | USM/BSM (LSM-Formulierung waagrecht, TUF-3D vertikal) | TEB-Kette waagrecht, DOE-2 aus PALM-SLUrb für Fassaden |
| `water` | LSM, ggf. PCM | Wasserfilm/Bodenspeicher laut Zustandsvertrag |
| `comfort` | BIO | SpatialTC, pythermalcomfort |
Verbindliche Eingangsgrößen, Zustände, Gleichungen und Näherungen:
[physikalischer Zustandsvertrag](../spec/physikalischer-zustandsvertrag.md).

| Modul | Klare Zuständigkeit | Kennungen / Stufe |
| --- | --- | --- |
| `io`, `grid` | Standortvertrag, Raster/CRS/Höhen, Materialien und Herkunft einlesen/prüfen | G1/Q4; 1 |
| `forcing` | Meteorologie, Zeitintervalle und Sonnenstand; Windmesshöhe als Eingabemetadatum | Q3, A1–A6; 1 |
| `receivers` | Auswertepositionen, Bezugshöhe, Orientierung und Personenprojektion | M1/M2; 2 |
| `geometry` | Exponierte Prismenflächen, DDA, Randzone und wiederverwendbare Sichtbeziehungen | G2/G4/G5; 2, Gelände G3 bei Bedarf |
| `vegetation` | Kronen und LAD für Bestand/Maßnahmen; optische Parameter und Cache-Abhängigkeiten | Q2, V1–V3; 2 |
| `radiation` | Gemeinsames SW/LW-Strahlungsfeld; getrennte Flüsse für Boden, Fassaden und Personen; Temperatur-Rückkopplung | Q1, K1–K6, L1–L5; 2/4 |
| `materials` | Versionierter Katalog, Schichten und niedrige Vegetation als Bodeneigenschaft | S5/V6; 3, minimale Eingaben ab 1 |
| `conduction` | Gemeinsame implizite 1D-Leitung für Boden und Bauteile | S1/B1; 3 |
| `convection` | TEB-/PALM-Austauschvarianten; eigenständig vom Wasserhaushalt prüfbar | S2/B2; 3 |
| `water` | Speicherung, Zufluss, Abfluss und wasserbegrenzte Verdunstung; Flussvertrag mit dem Kern | S3/S4; 3 |
| `initialization` | Temperaturprofile, Wasserzustände und Vorlauf; keine Aufgabe des Wettereinlesers | A7; 4 |
| `model` | Gemeinsamer Zeitschritt, iterative Kopplung, Zustandsübernahme und numerische Konvergenz | N1/N3 und Flüsse aus Strahlung/Oberfläche; 4 |
| `comfort` | Tmrt, PET und UTCI aus expliziten Eingaben; Referenzwind reicht für die erste Anwendung | M1/M3–M5; technisch ab 2, vollständig 5 |
| `scenarios` | Ist/Plan, Änderungen, Ergebnis-/Cache-Zuordnung; parallel zum Physikaufbau | technisch ab 2, Anwendung 5 |
| `audit` | Komponentenresiduen, Energie-/Wasserabschluss und automatische Prüf-/Benchmarkmetadaten | N1–N3; ab 2, gekoppelt 4 |
| `wind` | Optionale URock-/Windraster-Anbindung samt Höhe und Zeit | A5/LU3/M4; Erweiterung 6 |
| `air` | Optionale lokale Luftbilanz mit definierten Volumen-/Randbezügen | LU1/LU2; Erweiterung 6 |

## Implementiert (Stand 11.11.2026)

- `klimacheck_core/standort.py`: Standortpaket im Speicher, Prüfung nach
  [spec/standortpaket.md](../spec/standortpaket.md), Einlesen aus Dateien
  (GeoTIFF/GeoPackage; braucht dort rasterio und geopandas).
- `klimacheck_core/materialkatalog_v0_1.json`: Codes wie im Helios-Import,
  Zuordnung zu PALM-Typen und Kronendichten, als Annahmen gekennzeichnet.
- `klimacheck_core/palm_treiber.py`: Standortpaket → PALM-Static-Driver
  (Orientierung, Materialien, Gebäude-IDs, ellipsoidische Kronen).
- `klimacheck_core/antrieb.py`: Antrieb wie ENVI-met Simple Forcing (einstellbare
  Tmin/Tmax, rH, Wind) → stündliche Randprofile und PALM-meteo-Konfiguration.
- `klimacheck_core/domain.py`: vertikales Gitter nach LES-Regel (gleiche Höhenstufen
  in PALM und PALM-meteo), homogene Puffer mit Kernmaske, Zuschnitt auf das
  dynamische Gebiet.
- `klimacheck_core/szenario.py`: Szenario als Maßnahmenliste auf dem Ist-Standort
  (Belag, Baum setzen/entfernen); Grundlage der Weboberfläche ([web/](../web/README.md)).
- Überblick über Bausteine, externe Programme und Ablauf: [Softwarestand](../docs/softwarestand.md).
- Tests: `python3 -m unittest discover -s core/tests -v` (nur numpy).
- Kopfdaten-Schema: [spec/standortpaket.schema.json](../spec/standortpaket.schema.json).

Geometrie und Strahlung werden unmittelbar auf 100 × 100 m und 300 × 200 m
bei 1 m Auflösung gemessen. Cache-Wiederverwendung wird gegen vollständige
Neuberechnung geprüft. Der erste technische Ist-/Plan-Lauf nutzt definierte
Temperaturen/Wind; Stufe 4 ergänzt die dynamische Kopplung.

Der Kern importiert nichts aus `site/` und hat keine Web-Abhängigkeiten.
Die QGIS-Kette SOLWEIG + URock + SpatialTC dient bei Bedarf als Referenz;
ihre komplette Installation ist keine Voraussetzung aller Module.
N4 liegt bei Szenarioverwaltung und Web-Sitzungen und kann parallel entstehen.
Legacy ist eingefrorene Referenz bei konkretem Bedarf, kein vorgeschaltetes
Entwicklungspaket. Ein Fehler sperrt betroffene Rechnungen, keine unabhängigen
Entwicklungszweige.
