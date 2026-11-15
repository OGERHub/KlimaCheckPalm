# DECISIONS – Entscheidungen

Index aller verbindlichen Entscheidungen, neueste zuerst. Eine Zeile je Entscheidung: was gilt, warum, was
verworfen wurde, wo es ausführlich steht. Grundsatzentscheidungen haben eine Langfassung als ADR in
[docs/adr/](docs/adr/). Regel ([AGENTS.md](AGENTS.md)): Wer eine Entscheidung trifft oder ändert, trägt sie zuerst
hier ein. „PL“ = Projektleiter.

| Datum | Entscheidung | Begründung | Verworfen | Ausführlich |
| --- | --- | --- | --- | --- |
| 15.11.2026 | Zentrale Dokumente AGENTS, ARCHITECTURE, SCIENCE, STATE, DECISIONS im Wurzelordner; Arbeits- und Softwarestand in STATE zusammengeführt | eine Stelle je Frage statt verstreuter Fassungen | weitere Dateien neben den alten | dieser Index, [AGENTS.md](AGENTS.md) |
| 15.11.2026 (PL) | Standort und Projekt getrennt, schlanke Fassung: Erbprojekte verweisen mit `"standort"`, kein Umzug | Schülergruppen am selben Hof mit eigenen Varianten und Ergebnissen | voller Umbau mit `standorte/` (Aufwand; später möglich) | [Ablage](docs/ablage.md#standort-und-projekt) |
| 15.11.2026 (PL) | Meteorologie: kuratiert beim Standort, im Projekt gespiegelt (Verweis), Änderungen als Fassung im Projekt, zurück nur durch Kuratieren | Meteorologie ist ortsgebunden, darf aber verbessert werden, ohne andere Projekte zu ändern | Kopie je Projekt; Projekte schreiben in den Standort | [Ablage](docs/ablage.md#standort-und-projekt) |
| 15.11.2026 (PL) | Nur Linux; Windows mit WSL2 verworfen | Zielrechner werden mit Linux neu aufgesetzt; ENVI-met läuft unter Wine | WSL2 | [install/README.md](install/README.md) |
| 15.11.2026 (PL) | Pläne nur als Zeichenvorlage (georeferenziertes GeoTIFF), nie Teil des Modells; abgelegte Pläne werden nie überschrieben | Szenario-JSON bleibt die Referenz; Herkunft nachvollziehbar | Plan direkt ins Modell übernehmen; Georeferenzieren im Browser (vorerst) | [Anleitung, Plan als Vorlage](docs/web/anleitung.md#plan-als-vorlage) |
| 15.11.2026 (PL) | Gründach auf sehr leitfähigem Dach: Unterbau aus dem häufigsten gedämmten Dachsatz (Option B), sichtbar als Modellanpassung | PALM-Kopplung Grün–Dach instabil (SIGFPE, eingegrenzt mit Bisektion) | Gründach dort weglassen (A); PALM patchen | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| 15.11.2026 (PL) | Rauigkeitsgrenze von PALM zulassen (`allow_roughness_limitation`), aber je Fall ausweisen | LSM0048 brach jeden OpenData-Fall ab; hohe Vegetation gehört in die Kronen | stille Begrenzung; z0 im Paket senken | [Methode 9](docs/palm/methode-les-tagesgang.md#9-warnungen-im-ersten-lauf-und-ihr-umgang) |
| 15.11.2026 (PL) | Raster und PALM-Ausgaben nie in git (auch nicht git-lfs); Ablage in drei Schichten, Ablegen nach jedem Lauf automatisch | git bleibt schlank, Prüfsummen sichern die Daten | Raster im Daten-git | [Ablage](docs/ablage.md) |
| 15.11.2026 | Bodenfeuchte: 0,25 m³/m³ als Startwert aller LSM-Schichten, PALM-Standardprofil statt ENVI-met-Schichten | Vergleichbarkeit; ENVI-met nutzt den Boden als Randbedingung, PALM hat ein gekoppeltes LSM | ENVI-met-Bodenschichten als Wahrheit übernehmen | [Antrieb 2.4](docs/palm/antrieb-wege.md) |
| 15.11.2026 (PL) | Kein Rückweg von Ergebnissen nach QGIS; QGIS ist Zulieferer des Standortpakets | Herkunft bleibt im Paket | Ergebnisse in QGIS weiterbearbeiten und zurückspielen | [Auswertung](docs/auswertung-konzept.md) |
| 15.11.2026 (PL) | Sonnensegel nicht als eigene Maßnahme | | | [Studien](docs/studien.md) |
| 15.11.2026 (PL) | ENVI-met-Arbeitsstände aus `docs/data` in den Datenordner verschoben | Daten nicht im Code-Repo | | [Ablage](docs/ablage.md) |
| 14.11.2026 (PL) | Offene Daten sind der Hauptweg zum Basismodell, ENVI-met der Sonderweg | übertragbar auf jeden Standort in HE und NRW | ENVI-met als Hauptweg | [Ablage](docs/ablage.md#zwei-wege-zum-basismodell) |
| 14.11.2026 (PL) | Namen der Basismodelle: `KAM_` für ENVI-met-Vorläufer, `OpenData_` für offene Daten | Herkunft im Namen erkennbar | | [Ablage](docs/ablage.md) |
| 13.11.2026 (PL) | PALM wird nicht gepatcht; Strahlung im Oberflächenmodus bleibt wolkenlos | Eingriff in PALM vermeiden; LES nutzt die Messung | PALM-Patch für den Vorlauf | [Methode 4.5](docs/palm/methode-les-tagesgang.md#45-gemessener-antrieb-messreihe), [STATE, Merkzettel](STATE.md#merkzettel-bewusst-hingenommene-einschränkungen) |
| 13.11.2026 (PL) | Herkunftslücke der Basismodelle Liebig und Steinmühle (ENVI-met) hingenommen | Modelle waren in ENVI-met operationell | Nachkartierung | [Ablage](docs/ablage.md) |
| 12.11.2026 (PL) | ENVI-met-Import: Gras auf Boden; Wandmaterial korrigiert | Fehler der Vorläufer-INX | | [ENVI-met-Adapter](docs/envimet-adapter.md) |
| 11.11.2026 | Puffer: kein kleinster stabiler Faktor bestimmt | hängt von Konfiguration und Anströmung ab | Faktor optimieren | [Methode 6.3](docs/palm/methode-les-tagesgang.md#63-puffer) |
| 11.11.2026 | LES-Tagesgang über Offline-Nesting mit vereinfachtem Antrieb | zyklisches Gebiet saugt eigene Abwärme an; fester Einstrom ohne Tagesgang | zyklische Ränder, fester Einstrom | [ADR 0003](docs/adr/0003-les-tagesgang-offline-nesting.md) |
| 10.11.2026 | PALM-basierte Physik hat Vorrang vor eigenem Kern | geprüfte Physik statt Eigenentwicklung | eigener Kern (ruht) | [ADR 0002](docs/adr/0002-palm-vorrang.md) |
| 10.11.2026 | Neustart, v0.8 eingefroren | | Weiterbau von v0.8 | [ADR 0001](docs/adr/0001-neustart-und-einfrieren-v08.md) |

Frühere Wiederverwendungsentscheidungen (10./11.11.2026, nicht fortgeschrieben):
[docs/palm/decisions.md](docs/palm/decisions.md).
