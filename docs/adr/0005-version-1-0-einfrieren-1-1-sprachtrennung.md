# ADR 0005 – Version 1.0 als deutsches Pre-Release einfrieren, Version 1.1 mit Trennung von Codes und Sprache

**Datum:** 2026-11-22 · **Status:** angenommen · **Entscheidung:** Projektleiter

Begriffe: „1.0“ und „1.1“ sind Ausgaben von KlimaCheck. Der frühere Strang „V2“ (Übertrag ENVI-met → PALM,
Referenzzustand) heißt seit 22.11.2026 [Homogenisierung](../homogenisierung.md) mit Kennungen `HG-…` und gehört zu 1.0.

## Begründung des Projektleiters

KlimaCheck war deutlich bescheidener geplant und ist gewachsen. Alle Ausgaben sind deutsch, auch Inhaltskarten,
Exporte und Berichte; mit internationalen Studierenden (es gibt Rückmeldungen) und der Fachszene wird das zunehmend
zum Problem. Das Grundgerüst gilt als sehr solide und nachvollziehbar (Prüfsummen, Herkunft, Berichte), steht aber
noch im Prototypbereich. Qualifikationsarbeiten, Studierende und Schulen arbeiten auf dem jetzigen deutschen Stand;
er ist die richtige Grundlage dafür und bleibt es.

## Entscheidung

1. **1.0 = deutsches Pre-Release, eingefroren.** Hinein gehört, was schon in Arbeit und behoben ist (Stand 22.11.2026:
   Kartenfenster, Datenschutzbestätigung je Fassung, Bericht mit Laufmappe und Notiz, Belag-Unterbau-Fix,
   KAM-Neuläufe, Berichte nachgezogen, STATE und Aufgabenliste auf dem echten Stand, alle Tests grün). Danach Tag
   `v1.0.0-pre1` und Pflegezweig `release/1.0.x`: nur noch Fehlerbehebungen, gepflegt bis höchstens Ende des
   Wintersemesters 2026/27.
2. **1.1 im selben Repository** trennt Codes und Sprache von Grund auf. Alle Codes (Schlüssel, Kennungen, Werte in
   Daten und Ausgaben) sind englisch. Jeder Text für Menschen kommt aus Sprachmodulen (i18n), je Sprache getrennt.
3. **Sprachen:** Englisch ist die Kernsprache für die internationale wissenschaftliche Nutzung; **Deutsch bleibt
   Kernsprache** und ist zwingend dabei. Das deutsche Sprachmodul wird einmal aus 1.0 gezogen und danach mit 1.1
   weitergeführt. Weitere Sprachen (zum Beispiel Standardchinesisch) müssen als eigenes Modul hinzukommen können,
   ohne Code zu ändern.
4. **Ein dokumentierter Adapter übersetzt die Codes von 1.0 nach 1.1**, nachvollziehbar mit Prüfsummen (Quelle und
   Ergebnis). Daten und Ergebnisse aus 1.0 bleiben in 1.1 nutzbar.
5. **Trennung von Webserver und Rechenknoten** und damit das Leerprojekt (ihre geplante erste Anwendung,
   [Verteilter Betrieb](../verteilter-betrieb.md)) kommen in 1.1, nicht mehr in 1.0. Der Branch `getrennter-betrieb`
   (`core/klimacheck_core/auftraege.py`) ruht bis dahin; 1.0 läuft auf einem Rechner (hal2).

## Folgen

- Bis zum Einfrieren keine neuen Funktionen mehr in 1.0.
- Die Regel „Oberflächentexte auf Deutsch“ ([AGENTS.md](../../AGENTS.md#sprache)) gilt für 1.0; für 1.1 gilt diese
  Festlegung.
- Für 1.1 zuerst festzulegen (Befund 22.11.2026): Gruppen- und Größentitel als Code plus Beschriftung;
  sprachneutrale Exporte (GeoTIFF-Tags und Bandnamen, Werte im GeoPackage, CSV-Köpfe, LIESMICH); Laufbericht als
  geprüftes JSON mit HTML je Sprache; Meldungscodes statt Freitext; Fachglossar je Sprache mit fachlicher Durchsicht.

## Name für 1.1 (Vorschlag 22.11.2026)

**Aktueller Stand:** Die Plattform heißt vorerst **KlimaCheck** in allen Sprachen.
Der Name eignet sich für den Bildungseinsatz und kann für mehrere Modelloptionen
stehen. Die folgenden Absätze dokumentieren den früheren Namensvorschlag.
[Entscheidung](../../DECISIONS.md#architektur-ablage-betrieb)

**Microclimate Check**, deutsch **Mikroklima-Check**, mit Untertitel *scenario lab for local climate adaptation and
research* bzw. *Szenarienlabor für lokale Klimaanpassung und Forschung* (Untertitel im Sprachmodul, der Name ist in
allen Sprachen gleich). 1.0 behält „KlimaCheck“.

Gründe: knüpft an KlimaCheck an; „Microclimate“ deckt Stadt, Hof, Wald und Vegetation ab, nicht nur die Stadt;
beschreibend und damit rechtlich der vorsichtigste Weg. Maßstab des Projektleiters: keine eingetragene Marke im
eigenen Bereich verletzen (Klassen 9 Software, 41 Bildung, 42 Wissenschaft/IT); gleichnamige Abkürzungen in fremden
Feldern sind unerheblich.

Befunde der Websuche vom 22.11.2026 (keine Rechtsprüfung):
- „Microclimate Check“ als Produkt oder Projekt nicht gefunden.
- „ClimateCheck®“ ist Marke eines Klimarisiko-Dienstes für Immobilien (USA/Kanada); „ClimaCheck“ ist eine Firma im
  Bereich Gebäudetechnik. Die Nähe zu „ClimateCheck®“ soll die Rechtsabteilung oder Transferstelle kurz einschätzen.
- Verworfen nach Markenlage in den Klassen 9/41/42 oder wegen Verwechslung im Fach: SCOLA (US-Marke, Klassen 9 und
  41; PyPI `scola` belegt), UMBRA (US-Marken in 9/42, u. a. ein Erdbeobachtungsunternehmen), SLICE (US-Marken in
  9/42, britische Anmeldung 2026 auch für Simulations- und Bildungssoftware), Colab/COLA (Google Colab; Klimaforschungs-
  zentrum gleichen Kürzels), SALSA (Aerosolmodul von PALM), ClimateCheck (Marke, s. o.). Canopy Climate Lab,
  Boundary Layer Lab und Microclimate Lab verworfen, weil zu eng (Stadt) oder zu austauschbar.

Offen: kurze rechtliche Einschätzung; Paket- und Kurznamen für Code (englische Codes in 1.1).
