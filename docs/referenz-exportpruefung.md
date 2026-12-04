# Technischer Exportvergleich vom 18.11.2026

Der hier dokumentierte Vergleich bezieht sich auf die damalige Fassung 0.1
des Referenzzustands. Seit Fassung 0.2 gehen Codes für Prüfstatus, Grenzen
und Materialursprung in die kanonischen Metadaten ein. Derselbe fachliche
Zustand kann in 0.1 und 0.2 unterschiedliche SHA-256-Werte haben.
[Referenzzustand](../spec/referenzzustand.md)

Ausgeführt mit `scripts/referenz_export_pruefen.py` auf einer vollständig
synthetischen Domain von 50 × 50 m bei 1 m Rasterweite, um 90° gedreht.
Geometrie, Gelände, Parameterbaum, Hecke, Gründach und Wetter sind Prüfvorgaben,
keine Messdaten. Nur Eingabedateien wurden gebaut; PALM und pmeteo wurden nicht
gestartet. Keine Laufzeitbenchmarks.

Codebasis: Commit `cc5189503a99832d44b343048df75dcbc07ffb0b` mit den ergänzten
uncommittierten Exportfunktionen. Der JSON-Bericht identifiziert die verwendeten
Code-/Materialdateien zusätzlich durch SHA-256. Zeitpunkt:
18.11.2026, 18:47:19 UTC. Lokale Artefakte:
`/tmp/klimacheck-exportreferenz-20261118/` mit `bericht.json`, `domain.gpkg`,
`modelleingaben.nc` und dem gebauten synthetischen Fall unter `jobs/`.

| Prüfung | Ergebnis dieses Durchlaufs |
| --- | --- |
| Referenzzustand gegen vorhandenen PALM-Adapter | 15 Felder gleich, keine abweichend oder fehlend |
| Ursprüngliche synthetische Vorgabe gegen Domain-NetCDF-Rundlauf | 15 Adapterfelder gleich, keine abweichend oder fehlend |
| GeoPackage-Rundlauf | 8 Rasterattribute gleich, keine abweichend oder fehlend |
| Zellgeometrie | 2500 eindeutige Zellen, Gesamtfläche 2500 m², Positionsabweichung zur analytischen 90°-Geometrie 0 m |
| Native Static-Gruppe im Eingabearchiv | 19 Variablen gleich, keine abweichend oder fehlend |
| Bytegetreue Originaldateien | 7 vorbereitete Eingabedateien vollständig, alle Hashes gleich |
| Quelldateien vor/nach Export | unverändert |

Die Referenz nutzt den Oberflächen-Fallbau, damit ein vollständiges Eingabearchiv
ohne vorgeschalteten pmeteo-Lauf geprüft werden kann. Die Übernahme von Dynamic-
Variablen, Zeitdimensionen, Packparametern und Füllwerten wird separat mit kleinen
künstlichen NetCDF-3/4-Dateien getestet. Ein tatsächlich erzeugter LES-Meteotreiber
oder reale Standortgeometrien wurden hier nicht geprüft.

Das Ergebnis belegt Export- und Transportparität. Beide Adapterpfade verwenden
denselben vorhandenen PALM-Übersetzer. Es ist keine unabhängige physikalische
Validierung und kein Nachweis gleicher Simulationsergebnisse.

Wiederholung mit neuem Zielordner:

```bash
.venv/bin/python -B scripts/referenz_export_pruefen.py --ziel /tmp/klimacheck-exportreferenz-neu
```

Vorhandene Ziele werden nicht überschrieben. Vertrag und Webzugang:
[Modellexport](../spec/modellexport.md); Aufruf im [Werkzeugverzeichnis](werkzeuge.md).
