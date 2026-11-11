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
| Bedienoberfläche für PALM (Stand 11.11.2026) | E | eigene Web-Oberfläche (`web/`), Batchläufe mit Klartext-Skripten | Geprüft: palmrungui (im PALM-Quelltext) und PALM-4U GUI (Fraunhofer IBP). Begründung im Abschnitt unten. |

## Bedienoberfläche: palmrungui und PALM-4U GUI (11.11.2026)

Die Prüfung kam nach dem Bau der Web-Oberfläche; sie hätte vorher stattfinden müssen. Ergebnis:

- **PALM-4U ist kein eigenes Modell.** Seit Version 6.0 besteht das PALM-Modellsystem aus dem
  Modellkern und den PALM-4U-Komponenten ([Maronga et al. 2020](../literatur/literatur.md#maronga2020)).
  KlimaCheck nutzt diese Komponenten (LSM, USM, RTM, PCM, BIO) bereits.
- **palmrungui** (PALM 25.10.1, `packages/gui/palmrungui`, GPLv3, Qt): Bedienhilfe für `palmrun`
  (Job, Kerne, Neustart, Übersetzen, Verlauf). Keine Eingabedaten, keine Szenarien, keine
  Auswertung. Ersetzt die KlimaCheck-Oberfläche nicht; als Vorlage für Laufoptionen nicht nötig.
- **PALM-4U GUI** (Fraunhofer IBP, Projekt ProPolis): cloudbasierte Oberfläche für Kommunen und
  Planungsbüros mit Vorlagen, Stadtmodell-Editor, Simulation in der Cloud und Ergebnisansicht
  ([Winkler et al. 2024](../literatur/literatur.md#winkler2024palm4ugui);
  [Fraunhofer IBP 2023](../literatur/literatur.md#fraunhofer2023palm4u)). Nach den Folien von 2024
  betreibt GERICS sie auf Microsoft Azure, Konten gibt es auf Anfrage, freigeschaltet war nur das
  Erstellen von Eingabedaten; sie wird als Open Source bezeichnet, eine Lizenz ist nicht genannt
  ([Winkler 2024](../literatur/literatur.md#winkler2024zka)). Für die Zeit nach der Förderung
  beschreibt GERICS Strategien für einen Betrieb als Software-as-a-Service, ohne Ergebnis
  ([Steuri et al. 2025](../literatur/literatur.md#steuri2025icuc)).
- **Zugang:** Eine Anfrage des Projektleiters 2024 blieb ohne Antwort. Ein Stand für 2026 ist
  nicht auffindbar. Code und Lizenz sind damit nicht verfügbar; auf ihnen lässt sich nicht aufbauen.

**Entscheidung:** eigene Oberfläche (E). Gründe außer dem fehlenden Zugang: KlimaCheck läuft lokal
und offline, jeder Befehl steht im Klartext in Skript und Protokoll (Lehre, Qualifikationsarbeiten),
der Maßstab ist der Schulhof bei 1 m, die Daten kommen aus amtlichen Standortadaptern. Überschneidungen
mit der PALM-4U GUI (Editor, Vorlagen, Ergebnisansicht) sind bekannt. Wird die PALM-4U GUI mit Lizenz
und Quellcode zugänglich, wird diese Zeile neu entschieden.
