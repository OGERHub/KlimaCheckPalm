# Pipeline: Bestand und Zweck

Aufnahme: 2026-11-18T16:28:21+00:00. Ausgeführt auf Basiscommit `fb0389593bd1d9b9d65fe0731a0bc3746059b8b0` mit dem uncommittierten Arbeitsstand auf `scheduler-ressourcen`.

Rein lesend geprüft: Fall-/Batch-JSON, Statusmarken, Prozessidentität und PALM-Arbeitsordner. Keine Modelle gestartet, gestoppt oder verändert; keine Ergebnisfelder gelesen.

## Wie viele?

30 vorhandene Jobordner. 9 offene Fälle: 1 laufend, 2 tatsächlich wartend, 4 noch nicht gestartete Batchfälle und 2 vorbereitete Einzelfälle. Außerdem 20 abgeschlossene Fälle, ein reines Eingabeartefakt und ein weiterer Batchverweis auf einen fehlenden Jobordner. Nur drei Batches haben zuordenbare lebende Prozesse.

## Welche und wofür?

Die Empfehlungen beziehen sich auf den aktuellen technischen 50-m-Referenzvergleich. Die Studienziele sind davon getrennt.

| Fall | Tatsächlicher Status | Zweck | Für das aktuelle Referenzziel nötig? |
| --- | --- | --- | --- |
| `kc_liebig_ist_3` | läuft | Liebig-Istzustand unter der festgelegten Wetterlage | Laufenden Fall fertig rechnen lassen; keine Voraussetzung für den technischen 50-m-Vergleich. |
| `kc_opendata_steinmuehle_dc_entsiegelung_2` | wartet tatsächlich | Wirkung der Entsiegelung (Studie C/C1) | Für Eingabeparität nicht erforderlich; für den dokumentierten Maßnahmenvergleich begründet. |
| `kc_opendata_steinmuehle_ist_5` | wartet tatsächlich | LES-Streuung, Zufallsfolge 1 (Studie C/F4) | Für Eingabeparität nicht erforderlich; für Streuungsabschätzung neben dem Ist-Lauf begründet. |
| `kc_legacy_hof_ist_les2_ofl_1` | Einzelfall vorbereitet | Älterer synthetischer Demonstrationsfall | Für den neuen 50-m-Referenzfall kein zusätzlicher Langlauf nötig. |
| `kc_liebig_kliebig_sz1_1` | Einzelfall vorbereitet | Standortvariante: kliebig_sz1 | Fachlicher Zweck gesondert; vor Maßnahmenvergleich gleichen Antrieb, Zeitraum und Gitter sicherstellen. |
| `kc_opendata_steinmuehle_dc_alle_2` | Batch nicht gestartet | Gesamtvariante einschließlich Gebäudeänderungen und Begrünung (Studie C/C1) | Für Eingabeparität nicht erforderlich; für den dokumentierten Maßnahmenvergleich begründet. |
| `kc_opendata_steinmuehle_dc_baeume_3` | Batch nicht gestartet | Wirkung sechs zusätzlicher Parameterbäume (Studie C/C1) | Für Eingabeparität nicht erforderlich; für den dokumentierten Maßnahmenvergleich begründet. |
| `kc_opendata_steinmuehle_dc_kombi_2` | Batch nicht gestartet | Gemeinsame Wirkung von Entsiegelung und sechs Bäumen (Studie C/C1) | Für Eingabeparität nicht erforderlich; für den dokumentierten Maßnahmenvergleich begründet. |
| `kc_opendata_steinmuehle_ist_6` | Batch nicht gestartet | LES-Streuung, Zufallsfolge 2 (Studie C/F4) | Für Eingabeparität nicht erforderlich; für Streuungsabschätzung neben dem Ist-Lauf begründet. |

Die vier OpenData-Maßnahmenfälle sind keine Duplikate: ein Belagseingriff, sechs Bäume, deren Kombination sowie eine Gesamtvariante mit zusätzlichen Gebäude- und Begrünungseingriffen. Quelle: eingefrorene Szenario-JSON dieser Fälle. Der abgeschlossene OpenData-Istfall `kc_opendata_steinmuehle_ist_4` ist die vorhandene Basis; die beiden weiteren Istfälle unterscheiden sich durch die Zufallsfolge.

Für [Studie C, Abschnitt 4](studien.md#4-studie-c-methodenfall-für-den-softwareartikel-burntest-f) sind Maßnahmenwirkung und Rauschen eigene Nachweise. Die Ensemblefälle sind deshalb keine Zeitbenchmarks. Für den reinen Nachweis identischer Resolvereingaben sind diese langen Modellläufe keine Voraussetzung.

## Konkrete Vergleichsgrenze

Der laufende `kc_liebig_ist_3` nutzt `heiss37_still`, 12–15 Uhr. Der vorbereitete `kc_liebig_kliebig_sz1_1` nutzt `heisser_tag`, 9–18 Uhr. Diese beiden Fälle sind damit kein unmittelbar gleich parametriertes Ist-/Maßnahmenpaar. Vor einer Maßnahmenauswertung Antrieb und Zeitfenster angleichen; nicht aus dem gleichen Gitter auf Vergleichbarkeit schließen. Der laufende Fall bleibt unangetastet.

## Adminübersicht und reproduzierbarer Aufruf

Im Adminbereich stehen offene Fälle, Archivfilter, Status, Projekt, Batch, Gitter, Wetter, Zeitraum, Maßnahmentypen, Zweck und Empfehlung. Die Aufnahme umgeht bewusst die bestehenden Statusfunktionen, die Abschlussmarken oder Protokolle schreiben können. Fehlende und fehlerhafte Metadaten werden sichtbar ausgewiesen.

```bash
.venv/bin/python -B scripts/pipeline_ansehen.py --jobs /home/creu/dev/_palm_runs/JOBS --batches /datadisk/klimacheck_daten/batches --palm-arbeit /home/creu/dev/_palm_runs
```

Die Übersicht selbst startet oder stoppt nichts. Alte Batchprozesse und ihre Sperren werden nicht nachträglich verändert. Die reine Bestandsaufnahme führte keinen Neustart aus. Danach wurde die Adminübersicht aktiviert: ausschließlich Webserver-PID 2571419 geordnet beendet und als PID 2583571 mit derselben Konfiguration neu gestartet. Die authentifizierte Admin-Pipelineabfrage lieferte HTTP 200 und dieselben neun offenen Fälle. Die acht PALM-PIDs einschließlich ihrer Startzeiten waren davor und danach identisch. Aktivierungsnachweis: 2026-11-18T16:35:22+00:00.

## Ressourcen zum Aufnahmezeitpunkt

24 physische Kerne, Budget nach Abzug von zwei Kernen: 22. 8 PALM-Prozesse. Vom Kernel gemeldeter verfügbarer RAM: 49.36 GiB; 20 % davon: 9.87 GiB. Dies ist eine Momentaufnahme, keine Zusage über späteren Speicherverbrauch.
