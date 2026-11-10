# core – Strang A: physikalischer Kern

Im Aufbau. Geplante Module und die Punkte der Ausbauliste, die sie umsetzen:

| Modul | Aufgabe | Ausbauliste | Phase |
| --- | --- | --- | --- |
| `forcing` | Sonnenstand, Wetterdatei, Clear-Sky, Zerlegung, Gegenstrahlung, Wind, Feuchte | Q3, A1–A7 | 1 |
| `grid` | Raster aus dem Standortpaket, Zellgröße, Nordrichtung, Randzone | G1, G4 | 1 |
| `geometry` | Prismenszene, Fassaden aus Höhensprüngen, exakte Zelltraversierung | G2, G3, G5 | 2 |
| `vegetation` | Vegetationssäulen, LAD-Profile, Clumping, Kronenansatz | V1–V3, V5, V6 | 2 |
| `radiation` | Direktstrahlung, Sichtfaktoren, kurz- und langwellige Radiosity, Fernfeld | K1–K6, L1–L5 | 2 |
| `surface` | 1D-Säule für Boden und Bauteile, Wärmeübergang, Verdunstung, Materialkatalog | S1–S5, B1–B4 | 3 |
| `air` | Einschichtige Luftschicht, Hintergrundluft | LU1, LU2 | 5 |
| `comfort` | Tmrt, PET, UTCI | M1–M5 | 2, 4 |
| `audit` | Energiebilanz je Schritt | N3 | 3 |

Der Kern hat keine Web-Abhängigkeiten und läuft als Bibliothek und Kommandozeile.
