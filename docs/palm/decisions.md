# Wiederverwendungsentscheidungen (P0.4) – vorläufig

Stand: 10.11.2026, nur aus der Codelektüre ([audit.md](audit.md)).
Schlüssel: D = direkt nutzbar, A = mit Adapter, R = begrenztes Refactoring,
E = Ersatz nötig, O = offen. Jede Zeile wird nach dem ersten Build und Lauf
erneut entschieden.

| Fachbaustein | Vorläufig | Weg | Begründung und offene Punkte |
| --- | --- | --- | --- |
| Geometrie und Sichtfaktoren | D | RTM im PALM-Lauf; Sichtfaktoren speichern und laden | Kein Herauslösen nötig. Aufwand der Sichtfaktorberechnung bei 1 m ist zu messen (P2). |
| Kurz- und Langwelle | R | RTM; Antrieb aus Datei im Oberflächenmodus erst nach Eingriff | Im Spinup ersetzt PALM `external` durch Klarhimmel. |
| Wärmeleitung Boden, Wand, Dach | D | USM/BSM und LSM im Oberflächenmodus | Keine Atmosphärengrößen in der Leitung. |
| Konvektiver Austausch | A | USM/LSM-Zweige mit vorgegebenem Wind und Lufttemperatur | Entspricht `reference_exposed`. Vergleich mit TEB-Kette und DOE-2 aus PALM-SLUrb laut [Zustandsvertrag](../../spec/physikalischer-zustandsvertrag.md) bleibt Aufgabe; beide bleiben Kandidaten. |
| Lufttemperatur, Feuchte, Wind als Antrieb | R | Spinup-Zuweisung durch Zeitreihe ersetzen | Bisher Sinusformel für pt, keine Zuweisung für q. |
| Bodenwasser und Verdunstung | D/O | LSM mit `calc_soil_moisture_during_spinup` | Wasserbilanz im Modus nicht geprüft. |
| Kronenstrahlung | D | RTM mit LAD | – |
| Kronenwasser | E | eigener begrenzter Baustein oder bewusst ausgeschlossen | PCM nutzt feste Bodenwasserwerte, keine LSM-Kopplung. |
| Lokale Luft und Wind | E/O | vollständiges PALM (A) oder URock | Im Oberflächenmodus nicht prognostiziert; keine Aussage über lokale Kühlung. |
| Tmrt, PET, UTCI | A/O | BIO; Windformel und Höhenbezug ausweisen | Ausgabe während des Spinups nicht geprüft; Alternative SpatialTC/pythermalcomfort. |
| Lizenz und Kopplung | O | PALM als eigenes Programm über Treiberdateien; Eingriff als GPLv3-Patch | Grenze zwischen Adapter und abgeleitetem Programm prüfen; keine Rechtsberatung. |
| Atmosphärischer Antrieb des LES-Laufs (Stand 11.11.2026) | A | Offline-Nesting, dynamischer Treiber aus PALM-meteo `synthetic`, STG; Eingaben wie ENVI-met Simple Forcing (Tmin/Tmax mit Uhrzeit, rH min/max mit Uhrzeit, linear; Wind in 10 m, Richtung, z0) einstellbar | Festgelegt in [sparsamer-aufbau-100m.md](sparsamer-aufbau-100m.md), Abschnitt 8. Zyklische Ränder sind damit ausgeschlossen. |
