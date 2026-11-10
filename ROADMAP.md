# ROADMAP – Vorgehensweise

Stand 2026-11-10. Grundlage: [Ausbauliste Physik](docs/ausbauliste-physik.md)
(Kennungen wie A1, Q1, S1 beziehen sich darauf) und
[ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md).

## Grundsätze

1. **Prüfung vor Physik.** Ein Baustein kommt erst in den Kern, wenn sein Test steht –
   gegen eine analytische Lösung oder eine Messung, nie gegen den eigenen Code.
2. **Abnahme je Phase.** Eine Phase gilt als abgeschlossen, wenn ihre Kriterien
   erfüllt und die Zahlen mit Lauf und Datum in `validation/` festgehalten sind.
3. **Getrennte Stränge.** Strang A und B arbeiten nur über das Standortpaket (`spec/`).
4. **Rechenzeit ist eine Anforderung.** Jede Phase misst sie an der Helios-Szene.
5. **Kern vor Oberfläche.** Der Kern läuft zuerst als Bibliothek und Kommandozeile;
   die Web-Oberfläche kommt, wenn der Kern abgenommen ist.

## Strang A – Physik

| Phase | Inhalt | Abnahme |
| --- | --- | --- |
| **0 Neustart** (2026-11-10) | v0.8 eingefroren, Struktur, ADR 0001 | Legacy-Tests auf dem Zielrechner mit installiertem `pythermalcomfort`; Tag `v0.8-frozen` |
| **1 Antrieb und Raster** | Antriebsmodul: Sonnenstand, EPW/TRY-Leser, Clear-Sky-Fallback, Gegenstrahlung (Q3, A1, A2, A4); variables Raster mit Zellgröße und Nordrichtung (G1) | Sonnenstand gegen analytische Werte (± 0,01°, Tageslänge ± 2 min); Leser gegen Rohzeilen und Jahressummen |
| **2 Geometrie und Strahlung** | Exakte Zelltraversierung (G5), Vegetationssäulen mit Clumping (V1, V2), Radiosity und Tmrt auf variablem Raster (K1–K6, L1–L2, M1) | Energieabschluss; SVF Straßenschlucht analytisch; Göteborg Kronenhuset und Gustav Adolfs torg: Tmrt RMSE ≤ 4 K, Bias ≤ ± 1,5 K; Rechenzeit Helios gemessen |
| **3 Oberfläche** | 1D-Säule für Boden und Gebäude (S1, B1), Wärmeübergang (S2), Materialkatalog (S5), Zeitschritt mit Newton (N1), Energieaudit (N3) | Analytische Periodenlösung (Amplitude ≤ 1 %, Phase ≤ 0,01 rad); Lindenberg 5 cm Bias ≤ ± 1,5 K |
| **4 Mensch und Web** | PET/UTCI-Referenzprüfung (M3); Web-Oberfläche: Standortpaket laden, Maßnahme setzen, Ist/Plan vergleichen, getrennte Sitzungen (N4) | Referenzwerte PET/UTCI; Tageslauf Helios ≤ 10 min auf einem 8-Kern-Rechner (Zielwert, zu bestätigen); zwei Gruppen parallel |
| **5 Ausbau** | Luftschicht (LU1, LU2), Verdunstung (S3), Randzone und Fernfeld (G4, L5), Antriebsgrößen für PET/UTCI (A5, A6, M4, M5), Kronenansatz und niedrige Vegetation (V3, V6) | Urban-PLUMBER (H tags r ≥ 0,9), Cabauw (Bowen < 1), Steinmühle gegen ENVI-met und Micro-Klima, Helios gegen Landsat |

P3-Punkte der Ausbauliste werden erst nach Phase 5 bewertet.

## Strang B – Standort

| Phase | Inhalt | Abnahme |
| --- | --- | --- |
| **B1 Zusammenführen** | Helios-Autoimport und Pilotimport HE/NRW in ein Paket `site/klimacheck_site`; doppelte LoD2-Module auflösen | Alle bisherigen Tests laufen im neuen Paket |
| **B2 Exporter** | Standortpaket nach `spec/` schreiben, mit Herkunft je Zelle | Helios-Paket besteht die Schemaprüfung |
| **B3 Hessen** | LoD2 aus CityGML-Kacheln statt aus dem WFS (Befund Nullkoordinaten) | Steinmühle-Paket besteht die Schemaprüfung |
| **B4 Nachdigitalisieren** | QGIS-Formulare und Anleitung für Schülerinnen und Schüler: Beläge, Kronen, Campusgrenze | Ein Schulhof vollständig nachkartiert; Fallback-Anteil im Qualitätsbericht |
| **B5 Transfertest** | Dritter Standort ohne eigenes Projekt, anderes Bundesland | Paket ohne Codeänderung erzeugt |

## Technik (Vorschlag, zu bestätigen als ADR 0002)

- Python ≥ 3.11, NumPy, SciPy (dünn besetzte Matrizen), Numba für Strahlverfolgung
  und Säulenlöser – parallel auf allen CPU-Kernen, keine GPU nötig; Rechnung in fp64.
- Kern ohne Web-Abhängigkeiten, nutzbar als Bibliothek und über eine Kommandozeile.
- Web: FastAPI und eine statische HTML/JavaScript-Oberfläche ohne Build-Pipeline,
  ein Modellzustand je Sitzung.
- Tests mit pytest; Prüfstandsläufe schreiben ihre Zahlen nach `validation/ergebnisse/`.

## Micro-Klima

Aus dem Jugend-forscht-Projekt Micro-Klima werden nur Testfälle und die Idee der offenen
Datenexperimente übernommen, kein Code. Das Repository enthält keine Lizenzdatei;
Einleser und Auswertungen werden deshalb aus der Dokumentation der Datensätze neu
geschrieben. Das Jugend-forscht-Projekt wird als Quelle der Testfallauswahl genannt und vorher gefragt.
