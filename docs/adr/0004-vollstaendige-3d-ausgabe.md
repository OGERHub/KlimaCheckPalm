# ADR 0004 – Vollständige räumliche LES-Ausgabe aufbewahren

**Datum:** 2026-11-17 · **Status:** angenommen · **Entscheidung:** Projektleiter

Ersetzt die am 16.11.2026 zunächst vereinbarte Begrenzung der neuen Luftvolumenausgabe
und Schnittanzeige auf 25 m Modellhöhe; siehe [Entscheidungsindex](../../DECISIONS.md).

## Begründung des Projektleiters

Die folgende Begründung wurde vom Projektleiter ausdrücklich vorgegeben und für
die Dokumentation redaktionell zusammengefasst:

Bei dem hohen Aufwand und den Kosten der Rechenzeit ist es nicht sinnvoll, die
bereits berechneten vollständigen räumlichen Felder ungespeichert zu lassen.
Die Rechnung erzeugt Informationen über die gesamte dreidimensionale Domain.
Werden davon nur bodennahe Ebenen oder ein bis 25 m begrenztes Teilvolumen
gesichert, stehen die übrigen räumlichen Informationen für spätere Auswertungen
nicht zur Verfügung. Für eine nachträglich entstandene Fragestellung müsste
unter Umständen derselbe teure Lauf erneut gerechnet werden.

KlimaCheck soll die Nutzung der Ergebnisse nicht auf die heutige Oberfläche,
UTCI oder die gegenwärtige Schnittauswertung festlegen. Dreidimensionale
Strömungsstrukturen sowie die vertikale und räumliche Verteilung von Temperatur
und Feuchte können auch dann von Interesse sein, wenn eine spätere Untersuchung
andere Fragen stellt. Zum Zeitpunkt einer Rechnung müssen noch nicht sämtliche
zukünftigen Auswertungen feststehen. Die vollständigen räumlichen Felder sollen
daher als weiterverwendbare Ergebnisse erhalten bleiben.

Die zusätzliche Datenmenge wird für diesen Zweck bewusst in Kauf genommen.
Eine räumliche Reduktion soll nicht allein daraus folgen, welche Karten oder
Kennzahlen die aktuelle Weboberfläche gerade anbietet.

## Verbindliche Umsetzung

1. Neu gebaute LES-Fälle fordern `u`, `v`, `w`, `theta` und `q` sowie die zugehörigen
   zeitlichen Mittelwerte als Volumenausgaben über die gesamte Rechendomain an:
   vollständige horizontale Ausdehnung einschließlich Puffer und volle Modellhöhe.
2. Es wird keine künstliche Höhenbegrenzung über `nz_do3d` gesetzt. PALM 25.10
   verwendet dafür standardmäßig `nz + 1` und gibt die vollständige vertikale
   Ausdehnung aus. Beleg: [PALM-Namelists](../literatur/literatur.md#PALMDevelopers25_10Documentation),
   Abschnitt `nz_do3d`, erneut geprüft am 17.11.2026.
3. Die bisherigen Ausgabeintervalle bleiben erhalten, regulär 1800 s. Gespeichert
   werden die genannten Felder zu diesen Ausgabezeitpunkten und die angeforderten
   Mittelwerte. Gitter, Modellphysik und bestehende XY-/Maskenausgaben bleiben gleich.
4. Die Schnittanzeige bietet alle gespeicherten nicht negativen Z-Koordinaten an.
   Ihr horizontaler Kernbeschnitt verändert die vollständigen gespeicherten
   PALM-Ergebnisdateien nicht.
5. Bereits gebaute oder laufende Fälle werden nicht nachträglich geändert oder
   neu gestartet. Noch ungebaute Pipeline-Fälle übernehmen die neue Vorgabe,
   wenn sie den aktualisierten Fallbau unmittelbar vor ihrem Start aufrufen.

## Nachweis und Grenze

Der Namelist-Test vergleicht die neue Konfiguration mit dem bisherigen Template:
Außer den zusätzlichen Volumenausgaben bleibt sie identisch; ein begrenzendes
`nz_do3d` fehlt. Synthetische NetCDF-Felder mit analytischen Werten bis 120 m
prüfen die Extraktion über die gesamte gespeicherte Höhe; ein Browsertest prüft
die Wahl einer Höhe oberhalb von 25 m. Diese technischen Prüfungen sind kein
Nachweis einer bereits erfolgreich abgeschlossenen neuen PALM-Rechnung.

Die Nutzbarkeit für eine konkrete spätere Analyse richtet sich nach den
gespeicherten Größen, ihrer räumlichen und zeitlichen Auflösung und dem
jeweiligen Modellansatz. Die Ablage dieser Felder eröffnet spätere Auswertungen;
sie ersetzt nicht deren fachliche Prüfung.

Implementierung und Tests: `validation/palm/les_tag/fall_bauen.py`,
`validation/palm/les_tag/test_fall_bauen.py`, `web/klimacheck_web/schnitte.py`,
`web/tests/test_schnitte.py` und `web/tests/test_ergebnis_ui.py`.

## Nachtrag 06.12.2026: Umfang

Die Begründung oben zielt darauf, keine gerechnete Information zu verlieren. Die Umsetzung speichert davon nur
`u`, `v`, `w`, `theta` und `q` mit Zeitmitteln; andere PALM-Größen (Turbulenz, Druck, Strahlung, Wand- und
Dachtemperaturen, Vegetation, Bodenfeuchte) blieben ungespeichert. Im Gespräch vom 16.11.2026 wurde „alles“ auf
diese fünf Größen eingegrenzt, ohne Rückfrage, ob weitere gemeint sind. Fortgeführt in
[ADR 0006](0006-palm-konfiguration-und-ausgabekatalog.md).
