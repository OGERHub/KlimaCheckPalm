# Wiederverwendungsentscheidungen (P0.4) – vorläufig

> **Verlauf vom 10./11.11.2026, nicht fortgeschrieben.** Was steht und offen ist: [Arbeitsstand](../../STATE.md); was implementiert ist: [Softwarestand](../../STATE.md#software).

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

Die Prüfung kam nach dem Bau der Web-Oberfläche; sie hätte vorher stattfinden müssen. Eine erste
Fassung dieses Abschnitts hielt Code und Lizenz der PALM-4U GUI fälschlich für nicht verfügbar;
korrigiert nach gezielter Recherche am selben Tag.

- **PALM-4U ist kein eigenes Modell.** Seit Version 6.0 besteht das PALM-Modellsystem aus dem
  Modellkern und den PALM-4U-Komponenten ([Maronga et al. 2020](../literatur/literatur.md#maronga2020)).
  KlimaCheck nutzt diese Komponenten (LSM, USM, RTM, PCM, BIO) bereits.
- **palmrungui** (PALM 25.10.1, `packages/gui/palmrungui`, GPLv3, Qt): Bedienhilfe für `palmrun`
  (Job, Kerne, Neustart, Übersetzen, Verlauf). Keine Eingabedaten, keine Szenarien, keine Auswertung.
- **PALM-4U GUI** (Fraunhofer IBP mit EC&SD, Projekt ProPolis 2019–2023): Web-Anwendung auf Azure,
  Simulation über Azure Batch, Kartenmodul für Stadtmodelle, Vorlagen für thermischen Komfort,
  Windkomfort und Feinstaub ([Winkler et al. 2023](../literatur/literatur.md#winkler2024palm4ugui)).
  - **Code:** öffentlich unter GNU AGPLv3, Repository seit September 2023
    ([palm4u_gui](../literatur/literatur.md#palm4u_gui_repo)); laut Handbuch in einer eigenen Cloud
    selbst betreibbar ([Handbuch](../literatur/literatur.md#palm4u_gui_handbuch)). Begleitwerkzeug
    PALMClassify (QGIS-Plugin, GPL-3.0-or-later). Wie aktiv das Repository ist, war am 11.11.2026
    nicht prüfbar.
  - **Betrieb:** GERICS betreibt die Instanz; Konto kostenfrei auf Anfrage, Rechnen über ein
    Cloud-Budget bzw. kostenpflichtige Rechenzeit ([Winkler 2024](../literatur/literatur.md#winkler2024zka);
    [PALM-4U Hub](../literatur/literatur.md#palm4u_hub)). Ein Setup lässt sich herunterladen und lokal
    rechnen, braucht dafür aber mindestens eine Rechenzeitstunde in der Cloud; Ergebnisse gehen nicht
    zurück in die GUI ([Knowledge Base 2025](../literatur/literatur.md#palm4u_kb_lokal)). Für den
    Dauerbetrieb nennt GERICS Strategien, ohne Ergebnis ([Steuri et al. 2025](../literatur/literatur.md#steuri2025icuc));
    der Hub ist laut eigener Angabe im Aufbau.
  - **Erfahrung:** Eine Anfrage des Projektleiters 2024 blieb ohne Antwort.
  - **Erreichbarkeit 11.11.2026:** Laut Prüfung des Projektleiters ist keiner der Links auf die
    Fraunhofer-GitLab-Projekte (`palm4u_gui`, `palmclassify`) erreichbar; der Name
    `gitlab.cc-asp.fraunhofer.de` wird noch aufgelöst (192.102.154.77), der Server antwortet aber
    weder auf ping noch auf HTTPS (Verbindungsaufbau bricht nach 15 s ab, `curl` Fehler 28); ebenso
    das Handbuch unter `palm_gui.pages.fraunhofer.de`. Der Rechner ist also abgeschaltet oder
    vollständig abgeschottet. Aus der KlimaCheck-Umgebung war er ebenfalls nicht abrufbar. In Software
    Heritage und Wayback Machine noch nicht gesucht. Der zugesagte offene Code ist damit praktisch nicht
    verfügbar. rPALM (Stadler, Fraunhofer IBP; GitHub) ist erreichbar: 102 Commits, davon 50 aus 2019,
    die meisten Dateien seit 2019 unverändert, letzter Commit 29.05.2024 (Abhängigkeit `rgdal` entfernt);
    Lizenzangaben widersprüchlich (`DESCRIPTION`: CC0, `LICENSE`: MIT).
  - **Was vom Code bleibt:** Laut [Vogel et al. 2025](../literatur/literatur.md#vogel2025sandypalm)
    stammt der Großteil des Codes für den statischen Treiber in SanDyPALM aus der PALM-4U GUI.
    Das SanDyPALM-Repository lag auf demselben, nicht mehr erreichbaren Server; Version 1.0.0 ist aber
    auf Zenodo archiviert (AGPL-3.0-only, [Zenodo](../literatur/literatur.md#sandypalm_zenodo)).
    Eine Kopie der GUI selbst auf Zenodo oder in Software Heritage war nicht auffindbar.
- **Weitere Werkzeuge für Treiber und Gebiet** (geprüft 11.11.2026): SanDyPALM (Python, ohne
  Oberfläche; statischer Treiber, WRF-Antrieb, OSM- und LCZ-Verfahren), GEO4PALM
  ([Lin et al. 2024](../literatur/literatur.md#lin2024geo4palm); GPL-3.0, letzter Commit 24.11.2025,
  kleine Panel-Oberfläche zum Abstecken von Gebieten), PALM-GeM (Czech Academy of Sciences, Zenodo 2024; UrbanAtlas, OSM, EU-DEM, für 5–10 m), palmpy (Fluck), im PALM-Quelltext `gridfinder`, `palmrungui`,
  `watchdog` (PyQt). Keines bildet Szenarien, Antrieb ohne Mesoskalenmodell und Auswertung für
  KlimaCheck ab; sie bringen nichts, was KlimaCheck mit palm_csd und dem eigenen Treiberbau nicht
  schon hat. SanDyPALM taugt als unabhängige Gegenprobe für den eigenen statischen Treiber
  (als externes Programm, nicht im Repository).

**Entscheidung:** eigene, leichte Oberfläche (E), PALM-4U GUI als Referenz und Ideengeber.
Gründe: Die PALM-4U GUI ist an eine Cloud (Azure Batch, Nutzerverwaltung, Budget) gebunden; ein
Selbstbetrieb verlangt eine eigene Cloud-Umgebung. KlimaCheck soll auf einem Rechner ohne Konto und
offline laufen, jeder Befehl steht im Klartext in Skript und Protokoll, und die Fälle bleiben
gewöhnliche PALM-Fälle (statischer und dynamischer Treiber nach PIDS, Namelist), die jede
PALM-Installation rechnen kann. Code wird nicht übernommen: AGPL-Teile würden die Lizenz der
KlimaCheck-Oberfläche bestimmen; das wäre eine eigene Entscheidung des Projektleiters. Übernehmen
lassen sich Ideen und die fachlichen Vorlagen des Anwendungskatalogs mit Quellenangabe. Neu zu
entscheiden, wenn KlimaCheck größere Gebiete oder Cloud-Rechnen braucht.
