# KlimaCheck: Homogenisierung, Korrekturen und Arbeitsstand

**Einordnung 31.12.2026:** Dieser Teilbericht überliefert datierte
Entwicklungsschritte. Die damals behandelten Altmodellpakete sind Archiv;
ihr Neuaufbau und ihre Neuberechnung sind keine aktuellen Aufgaben.
Die Projektleitung hat die bereitgestellten Fachquellen als gelesen und
geprüft bestätigt. Ein damaliger Vermerk über eine in einem einzelnen
Aufbereitungsschritt nicht wiederholte Volltextprüfung ist deshalb kein
heutiger Quellenmangel. Maßgeblich sind [STATE](../STATE.md) und die
[Entscheidung zum Quellenstand](../DECISIONS.md#bereitgestellte-quellen-als-grundlage-des-abgleichs-30122026).

Umbenannt am 22.11.2026: früher „V2-Bericht“ (`docs/v2-bericht.md`), Kennungen `V2-…` heißen jetzt `HG-…`. Der Name
„V2“ war irreführend, seit 1.1 die neue Ausgabe mit Trennung von Codes und Sprache meint
([ADR 0005](adr/0005-version-1-0-einfrieren-1-1-sprachtrennung.md)).

Stand: 21.11.2026. Maßgeblich für den Übertrag ENVI-met → PALM ist der Abschnitt
[Übertrag ENVI-met → PALM, Stand 21.11.2026](#übertrag-envi-met--palm-stand-21112026); er beruht auf der
Festlegung vom 21.11. in [DECISIONS](../DECISIONS.md). Die Abschnitte mit Datum 18.11.2026 sind der Stand
dieses Tages und bleiben zur Nachvollziehbarkeit erhalten. Bei Widerspruch gelten DECISIONS und
[STATE](../STATE.md). Gesicherte Ausgangsstände: `0ee8f98` vor Einführung des gemeinsamen Materialbestands und
`5c67c66` mit Materialbestand und sieben Korrekturen. Dieser Bericht trennt implementierte Änderungen,
geprüfte Übereinstimmung und noch offene Nachweise. Die Kennungen bleiben bei Fortschreibungen erhalten.

**Kurzfassung 21.11.2026.** Die KAM-Pakete Liebig und Steinmühle sind mit dem korrigierten Adapter neu gebaut.
Jede dabei gelesene Stoffeigenschaft stammt aus PALM, aus Literatur in `literatur.bib` oder aus einer
ausdrücklichen Festlegung des Projektleiters; ENVI-met-Werte wirken nur noch als Modellaufbau (Geometrie,
Schichtfolgen, Zuordnungen) oder werden durch PALM ersetzt (Prüfung mit dem Werkzeug `paket_herkunft_pruefen.py`, ENVI-met-Weg, (29.12.2026 aus dem Repository entfernt, im git-Verlauf des privaten Repositorys),
0 ungeklärte Werte). Die damals noch genannten Neuberechnungen und Arbeiten
am Datenordner sind hier historische Angaben, keine heutigen Arbeitsaufträge.
Die Lage beider Modelle war bestätigt. Der Referenzzustand (O02/O03/O08/O09) ist ein eigener Strang für einen späteren
zweiten Rechenweg und keine Bedingung für die Rechenbasis.

Fortsetzungsabgleich 19.11.2026 (historisch): Dies ist der HG-Teilbericht, kein vollständiger
Status des inzwischen erweiterten Web-/Dienst-Arbeitsbaums. Aktueller Einstieg
und Reihenfolge stehen in [STATE](../STATE.md#fortsetzung-ab-19112026).
Der zusätzliche synthetische [Exportvergleich](referenz-exportpruefung.md) ist
durchgeführt; er schließt den realen Paket-/Resolver-Fallvergleich O03/O08 nicht ab.

## Gesicherte Umsetzungsschritte

| Commit | Schritt und Grenze |
| --- | --- |
| `5c67c66` | Materialbestand und Korrekturen HG-K01–K07. |
| `90b52ba` | Homogenisierungsbericht mit quantifiziertem Katalogvergleich und offenen Abnahmekriterien. |
| `8328bec` | Referenzvertrag 0.1; Standort und nachgelagerte Fallstufe getrennt. |
| `f682c23` | Unveränderlicher Standort-Resolver, zunächst acht gezielte Tests. |
| `de3f8e2` | Feldweiser Parallelvergleich; gemeinsam zwölf Referenztests. |
| `a20a497` | Testisolierung nach Vorfall HG-T01; zwölf Tests unter externer Zugriffssperre erneut bestanden. |
| `1ed274e` | N01: 29 Tiefenbeschriftungen korrigiert; keine anderen Cachewerte geändert. |
| `3f94e0f` | N02: alle 17 Materialcodes aus Kernkatalog, bestehende Codes erhalten. |
| `bc12a8d` | Drei reale INPUT-Static-Driver untereinander verglichen; Paket-/Resolver-Fallparität weiterhin offen. |
| `fc32630` | 21.11.: Gebäudeflächen erhalten PALMs z0 (0,001 m) statt der ENVI-met-RoughnessLength. |
| `531abe2` | 21.11.: Boden-z0 nach PALM-Vorgabe des Flächentyps statt `z0_Length`. |
| `76958ae` | 21.11.: Fenster nach PALM-Vorgabe des building_type; Emissivität von Vegetation und Wasser nach PALM. |
| `15ea255` | 21.11.: Dokumentation PALM- und Literaturwerte statt ENVI-met-Optik, Rückübertrag nach ENVI-met. |
| `d3db78d` | 21.11.: Materialdatenbank getrennt in offenen Teil (PALM, Literatur) und lokalen ENVI-met-Teil. |

Die zugehörigen Commit-Nachrichten enthalten jeweils Anlass, Änderung, Prüfung
und verbleibende Grenzen. Keine Simulation wurde gestartet, gestoppt oder verändert.

Gemeinsame Abschlussprüfung am 18.11.2026: **37 Tests bestanden**, während
externe palm_csd-Importe, Generator-/Verfügbarkeitsfunktionen und Dateiöffnungen
unter `_palm_src` ausdrücklich gesperrt waren. Geprüft wurden die neuen
Material-, Referenz- und Static-Vergleichskomponenten; kein vollständiger
Gesamttest aller alten Repositorykomponenten. Zusätzlich vollständiges
Materialschema, Syntax, Extraktorhash und Whitespace geprüft. Die Literaturansicht
ist synchron. Die Dokumentationsprüfung meldet weiterhin genau die drei unter
O10 geführten fehlenden Bestandsziele. Keine neue unabhängige Literaturprüfung.

## Zweck und Grenze der Homogenisierung

KlimaCheck besitzt bisher mehrere Parameterwege: Katalogvorgaben, importierte
Paketmaterialien, Baumvorlagen, Maßnahmen und Modellvorgaben. Ein Materialname
allein beschreibt deshalb weder den wirksamen Zellzustand noch dessen Herkunft.
Das Zusammenführen soll nachvollziehbar machen, welche Ausgangsangabe durch
welche Projektkorrektur oder Modellregel ersetzt wird und welche Information
beim Anschluss an PALM, SOLWEIG oder einen möglichen leichteren Kern verloren geht.

Homogenisiert werden Darstellung, Einheiten, Referenzen und Herkunft. PALM-,
SOLWEIG- und Legacy-Parameter bleiben in ihrer Modellbedeutung unterscheidbar.
Identische Namen oder gemeinsame SI-Einheiten belegen keine Modellgleichwertigkeit.
Das Ziel ist zunächst ein überprüfbarer physikalischer Referenzzustand eines
Szenarios; die Wahl oder Entwicklung eines weiteren Rechenkerns ist damit noch
nicht entschieden.

Belege: [Architektur](../ARCHITECTURE.md#gemeinsamer-materialbestand-entwicklung-v2),
[Katalogleser:178](../core/klimacheck_core/standort.py#L178),
[Paketparameter:199](../core/klimacheck_core/palm_treiber.py#L199),
[Katalog und Zellüberschreibungen:348](../core/klimacheck_core/palm_treiber.py#L348),
[Vorrangregel der Bäume:73](../core/klimacheck_core/palm_baum.py#L73).

## Aufteilung offen/lokal (21.11.2026)

Der Bestand enthält keine ENVI-met-Datenbankwerte. Die früher im lokalen Teil
`<KC_DATEN>/gemeinsam/envimet/materialdatenbank_envimet.json` gehaltenen 734 `envimet:*`- und daraus abgeleiteten
Legacy-Einträge, ENVI-met-Regeln und -Quellen sind seit 07.12.2026 entfernt (Entscheidung Projektleiter). Belegte Projektwerte (Literatur aus `literatur.bib` oder
PALM) stehen als flache Einträge `material:`, `aufbau:`, `boden:`, `pflanze_1d:` im offenen Teil, mit
Projekten und Liste als Herkunft. Ein Test prüft, dass der offene Teil, der Bericht und das Repository
(außer dem eingefrorenen `legacy/`) keine ENVI-met-Einträge, -Datenbanken oder -Bildschirmfotos enthalten.

## Übertrag ENVI-met → PALM, Stand 21.11.2026

Festlegung 21.11.2026 ([DECISIONS](../DECISIONS.md)): Parametrisierung für PALM nur aus PALM-Werten und freier
Literatur; ENVI-met-Datenbankwerte und -Belege nur lokal; Gebäude-z0, Fenster und Emissivität von
Vegetation und Wasser nach PALM; nicht belegbare Materialien erhalten die nächste PALM-Klasse. Für einen
späteren Rückweg nach ENVI-met steht je ersetztem Wert der Ausgangswert in
`<KC_DATEN>/gemeinsam/envimet/rueckuebertrag_2026-11-21.csv`.

Umgesetzt: Adapter (`fc32630`, `531abe2`, `76958ae`), Parameterliste `material_quellen.csv` (Ersatzwerte aus
PALM und [Kotthaus et al. 2014](literatur/literatur.md#kotthaus2014)), Pakete `projekte/liebig/paket` und
`projekte/steinmuehle/paket` am 21.11. neu gebaut (im Datenordner, dort noch nicht committet).

**Herkunftsprüfung der Pakete** (Werkzeug `paket_herkunft_pruefen.py`, 21.11.2026, (29.12.2026 aus dem Repository entfernt, im git-Verlauf des privaten Repositorys)): baut beide Pakete wie
`standort_bauen.py`, ohne zu schreiben, und ordnet jeden Wert ein, den der Adapter aus den Listen liest.

| Art | Liebig | Steinmühle | Bedeutung |
| --- | ---: | ---: | --- |
| PALM | 92 | 81 | Quelle PALM 25.10.1 (`[palm_source25101]`) |
| Literatur | 80 | 26 | nur Schlüssel aus `literatur.bib` |
| Festlegung Projektleiter | 1 | 3 | Fensteranteil 20 %; Schichtaufbau Kies, Kunstrasen, Tartan (12.11.) |
| PALM-Klasse | 5 | 6 | Zuordnung zu einem PALM-Vegetationstyp |
| Modellaufbau | 112 | 57 | Pflanzenhöhen und -breiten, Schichtfolgen, Versiegelungsart, Bauteilschichten und -dicken aus dem ENVI-met-Modell; keine Stoffeigenschaft |
| durch PALM ersetzt | 31 | 12 | Gebäude-z0 (`PALM_GEBAEUDE_Z0`), Boden-z0 des PALM-Flächentyps |
| PALM-Typwert | 2 | 5 | Albedo 0 („keine Vorgabe“) und Emissivität des Wasserprofils `–`; im Paket nicht gesetzt |
| undurchlässig | 13 | 2 | Transmission 0 äußerer Materialien (keine Fensterwirkung) |
| Glas | 11 | – | Stoffwerte von `–`, `–`; diese Flächen sind ganz Fenster (Wandanteil 0) mit PALM-Fenster des building_type |
| **ungeklärt** | **0** | **0** | |

Aussagegrenze: Die Prüfung belegt die Quelle jedes gelesenen Werts, nicht die fachliche Richtigkeit der
Literaturwerte und nicht das Rechenergebnis. Die Wirkung der Fenster- und Glasregeln folgt aus
`envimet_standort.gebaeudesatz` und `palm_treiber` (`building_fraction`, leere Fensterfelder).

**Folge für vorhandene Läufe:** `kc_liebig_ist_3`, `kc_liebig_ist_2_u4`, `kc_liebig_kliebig_sz1_1`,
`kc_steinmuehle_ist_1` und `kc_steinmuehle_ist_ofl_1` wurden mit dem überhöhten Wandwärmeübergang gerechnet
(todo-analyse (internes Archiv)); für absolute Aussagen und Validierung mit den neuen Paketen neu rechnen.
OpenData-Läufe sind nicht betroffen.

**Noch offen** (Umsetzung, keine offene Festlegung):

1. KAM-Läufe mit den neuen Paketen rechnen.
2. Datenordner committen (Liste und Pakete vom 21.11.).

Lage: Liebig vom Projektleiter manuell bestätigt; Stonemill auf denselben offenen Daten wie OpenData
Steinmühle, Drehung aus ENVI-met (Angabe 21.11.2026).

## Erledigte Korrekturen

Alle folgenden Punkte sind in `5c67c66` enthalten. Die ausführlichen Einzelwerte,
Quellenangaben und offenen Normalisierungen stehen im
[Materialbericht](materialdatenbank.md#aufbereitung-und-freigegebene-fixliste).

| Kennung | Status | Änderung und Grund | Tatsächlicher Nachweis / verbleibende Grenze |
| --- | --- | --- | --- |
| HG-K01 | erledigt | Zehn hydraulische Vorwerte von fälschlich unverändert als m/s geführten Angaben aus 10⁻⁶ m/s berichtigt. Originalzahlen bleiben erhalten. | Umrechnung, Vorwerthistorie und Wiederholbarkeit getestet; aktuelle Projektwerte werden dadurch nicht ersetzt. |
| HG-K02 | erledigt | ENVI-met-Schichten erhalten getrennte Belege für Materialreferenz und Dicke; obere Tiefe wird als Summe vorheriger Dicken dokumentiert. | Unterschiedliche Quellenzeilen für Material und Dicke sowie die Summenbildung getestet. Keine neue bauliche Schichtung geschätzt. |
| HG-K03 | erledigt mit ausgewiesenen Lücken | Zweite PLANT3D/0000PA-Variante mit sechs eindeutig übersetzbaren Eigenschaften normalisiert; keine automatische Variantenwahl. | Höhe, Albedo und Verzicht auf nicht eindeutig übersetzbare Profile getestet. LAD-, RAD- und Saisonprofil bleiben offen. |
| HG-K04 | Historischer Registerschritt erledigt | Prüfstatus je Eigenschaft/Rohparameter und vorhandene Quellenangaben erfasst. | In diesem einzelnen Aufbereitungsschritt keine erneute unabhängige Volltextprüfung. Zum bestätigten heutigen Quellenstand siehe die Einordnung oben. |
| HG-K05 | Kennzeichnung erledigt; Datenlücken offen | Nullwerte und nicht normalisierte Originalfelder erhalten Gründe. Schicht-/Modellparameterdefinitionen ohne eigene Stoffeigenschaften bleiben erhalten. | Keine vollständig inhaltsleeren Definitionen im untersuchten Ausgangsbestand gefunden. Keine Ersatzwerte ergänzt; der fehlende Nachweis wird nicht zum positiven Befund. |
| HG-K06 | erledigt im angegebenen Prüfumfang | Gezielte Regressionstests und Schema 0.2 ergänzt. | 20 Tests und vollständige Draft-2020-12-Schemaprüfung bestanden. Syntax, Einrückung und Whitespace geprüft; Ruff/Flake8/Pyflakes/Pylint nicht installiert. Keine empirische Modellvalidierung. |
| HG-K07 | erledigt | Datenbank und Bericht aus gespeicherten Rohangaben gemeinsam neu erzeugt; Aufbereitung getrennt von ursprünglicher Extraktion belegt. | Eingangsbestand und Extraktor mit SHA-256 erfasst. In diesem Korrekturschritt keine erneuten externen Quellenzugriffe und keine Modellläufe. |

Codebelege: Aufbereitung, Konsistenzprüfung und Berichtsregister in `materialdatenbank_extrahieren.py` (29.12.2026 aus dem Repository entfernt, im git-Verlauf des privaten Repositorys);
[Tests](../core/tests/test_materialdatenbank.py),
[Schema](../spec/materialdatenbank.schema.json). Die Prüfergebnisse sind außerdem
in [STATE.md](../STATE.md) festgehalten.

## Erste Einschätzung gegenüber den aktuellen Läufen (Stand 18.11.2026)

Überholt für die KAM-Pakete: Seit 21.11. ist der produktive ENVI-met-Adapter geändert (siehe
[Übertrag, Stand 21.11.2026](#übertrag-envi-met--palm-stand-21112026)). Die folgende Aussage gilt für den
Materialbestand (`5c67c66`), der weiterhin nicht von den produktiven Modellpfaden geladen wird.

**Im damaligen Commit ist kein produktiver Physikwechsel implementiert.**
Die neue Datenbank wird noch nicht durch die produktiven Modellpfade geladen.
Das ist von der Frage zu trennen, ob ein später aus ihr aufgelöster Fall dieselben
Eingaben wie ein bestimmter vorhandener Lauf erhält.

### Bereits geprüft am 18.11.2026

| Vergleich | Ergebnis | Aussagegrenze |
| --- | --- | --- |
| `0ee8f98` gegen `5c67c66`: produktiver Treiber, Standortleser, Baumadapter, ENVI-met-Parameter-/Standortadapter, Fallbau und Webmodule | Keine Änderungen in diesen Pfaden. | Kein Beleg für die verwendete Codeversion oder Konfiguration eines konkreten laufenden Prozesses. |
| 17 v2-Katalogoberflächen gegen den bisherigen Web-Parameterabzug `materialien_palm.json`: jeweils Albedo, Emissivität und z0 | 51 von 51 Wertevergleichen gleich; maximale absolute Differenz 0 für jedes der drei Felder. Alle 17 Namen vorhanden. | Vergleich von Referenzvorgaben; kein Vergleich mit Paketüberschreibungen, Zellfeldern oder PALM-Ausgaben. |
| Zehn berichtigte hydraulische Vorwerte | Der Skalierungsfehler betrifft die gespeicherte Herkunftshistorie; spätere Projektangaben hatten die aktuellen Werte bereits ersetzt. | Keine nachgewiesene Änderung der aktuell verwendeten Bodenhydraulik eines realen Falls. |

Reproduzierbare Befehle im Repository:

```bash
git diff 0ee8f98 5c67c66 -- core/klimacheck_core/palm_treiber.py core/klimacheck_core/standort.py core/klimacheck_core/palm_baum.py site/gemeinsam/scripts/envimet_parameter.py site/gemeinsam/scripts/envimet_standort.py validation/palm/les_tag/fall_bauen.py web/klimacheck_web
```

```python
import json
from pathlib import Path

db = json.loads(Path("core/klimacheck_core/materialdatenbank.json").read_text())
web = json.loads(Path("web/klimacheck_web/materialien_palm.json").read_text())["materialien"]
unterschiede = []
for ident, eintrag in db["eintraege"].items():
    if not ident.startswith("klimacheck:oberflaeche:"):
        continue
    for feld, webfeld in [("albedo", "albedo"), ("emissivitaet", "emissivitaet"), ("z0m", "z0_m")]:
        a = eintrag["eigenschaften"][feld]["wert"]
        b = web[eintrag["name"]][webfeld]
        unterschiede.append(abs(a - b))
print(len(unterschiede), max(unterschiede))  # geprüfter Stand: 51, 0.0
```

### Noch nicht geprüfter realer Laufbezug

Paketüberschreibungen, Maßnahmen, Bodenfeuchte, konkrete Baumgeometrien, Antriebe,
gebäudeweise Schichten, Gelände und die tatsächlich verwendeten Static Driver
wurden für diesen ersten Vergleich nicht gelesen. Eine Zahl wie „0 K Unterschied“
oder eine prozentuale Ergebnisabweichung wäre deshalb nicht belegt.

Die bereits dokumentierten Modellreduktionen bleiben relevant: Legacy-Namen werden
als PALM-Klassen übernommen ([R01 im Nutzungsabgleich](materialdatenbank.md#r01-dokumentierte_modellreduktion));
1D-Pflanzen und Begrünungen werden nach eigenen Adapterregeln reduziert, und die wirksame Zelloptik kann von der
isolierten Profiloptik abweichen (frühere Befunde R02, R03 des archivierten Imports, [Materialdatenbank](materialdatenbank.md#historische-befunde-zur-nutzung)).
Diese Unterschiede sind Bestandsverhalten, keine nachgewiesenen neuen Laufänderungen
durch den v2-Commit.

### Ergänzung: tatsächlich gelesene Liebig-Static-Driver

Am 18.11.2026 wurden ausschließlich lesend drei freigegebene INPUT-Dateien
verglichen. Reproduzierbarer Einzelbefund mit SHA-256 jeder Datei, allen
Feldnamen, Formen, Datentypen, Masken, gültigen Wertanzahlen und Maximaldifferenzen:
v2-liebig-static-vergleich.json (internes Archiv).
Die Felder werden nacheinander gelesen; keine drei vollständigen 3D-Datensätze
werden gleichzeitig im Speicher gehalten. Es wurden weder Ausgaben noch
Prozessstatus geprüft.

| Vergleich | Gleich / abweichend / fehlend | Tatsächlicher Befund |
| --- | --- | --- |
| kc_liebig_ist_2_u4 → kc_liebig_ist_3 | 31 / 9 / 0 von 40 Feldern | Die neun Gebäudefelder sind im ersten Input vollständig Füllwert, im zweiten teilweise explizit belegt. Beispielsweise 0 → 312.024 gültige Werte für Gebäudeschichtdicke bzw. Wärmekapazität. Raumbezug und geprüfte globale Metadaten gleich. |
| kc_liebig_ist_3 → kc_liebig_kliebig_sz1_1 | 32 / 8 / 0 von 40 Feldern | Unterschiede in Albedo-, LAD-, Belags-, Boden- und Flächenanteilsfeldern. Zusätzlich origin_time 10:00 → 07:00 UTC am 20.07.2026; die Bedeutung für den tatsächlich gefahrenen zeitlichen Ablauf wurde hier nicht geprüft. |

Füllwerte in optionalen PIDS-Parameterfeldern sind nach dem
[bestehenden Adaptervertrag](../core/klimacheck_core/palm_treiber.py#L199)
Modellvorgaben. Eine unterschiedliche Maskenbelegung ist deshalb ein
Unterschied der expliziten Eingaben, kein Nachweis eines ungültigen Laufs.
Wenn beide Seiten keine gemeinsamen gültigen Zahlen haben, lautet die
Maximaldifferenz im Prüfbericht `null`, nicht 0.

**Einordnung:** Schon die bestehenden Ist-Inputs sind hinsichtlich expliziter
Gebäudeparameter nicht gleich. Das ist ein zusätzlicher Grund für das Einfrieren
des wirksamen Referenzzustands. Der Archivvergleich weist keine Änderung durch
den neuen Resolver und keine Temperatur-/Komfortabweichung nach. Die
Transportparität des aktuellen Liebig-Pakets gegen diese archivierten Inputs
bleibt eine eigene offene Prüfung.

## Offene Schritte und Abnahmekriterien

Die folgende Tabelle hält den damaligen Stand vom 21.11.2026 fest; sie ist
keine aktuelle Aufgabenliste. Die archivierten Altmodellpakete werden nicht
neu aufgebaut oder berechnet. O02, O03, O08 und O09 gehörten zum Referenzzustand,
einem eigenen Strang für einen späteren zweiten Rechenweg. Welche Entwicklung
heute offen ist, steht in [STATE](../STATE.md).

Prüfkorrektur HG-T01: Die ersten Referenztests importierten
`test_paket_materialien.py`. Dessen `skipUnless(palm_baum.verfuegbar())`
ruft schon beim Import eine externe Verfügbarkeitsprüfung auf. Dadurch wurde
vor Freigabe des zusätzlichen palm_csd-Zugriffs ein unzulässiger indirekter
Zugriff versucht; tatsächlich gelesene externe Dateien wurden dabei nicht
protokolliert. Die neuen Tests verwenden stattdessen isolierte synthetische
Standorte aus `core/tests/referenz_prueffaelle.py`. Die Wiederholungsprüfung
sperrt externe palm_csd-Importe und Dateizugriffe ausdrücklich.

| Kennung | Status | Was und warum | Erledigt, wenn … |
| --- | --- | --- | --- |
| HG-O01 | Vertrag 0.1 erstellt und gegen Bestandscode geprüft | [Referenzvertrag](../spec/referenzzustand.md): Standort nach Maßnahmen, Raum-/Höhenbezug, Herkunft, fehlende Laufblöcke und konkrete Adapterreihenfolge. Vollständiger thermischer/meteorologischer Laufzustand bleibt spätere Stufe. | Vertrag enthält Bedeutung und Abnahmegrenzen; Implementierung und Feldparität folgen in O02/O03. |
| HG-O02 | Standortstufe 0.1 implementiert; vollständiger Laufzustand weiterhin offen | `referenzzustand.aufloesen` friert alle Standortfelder nach bestehenden Maßnahmenregeln ein, hält verwendete Katalog-/Paketdefinitionen und Quellen getrennt und markiert fehlende Laufblöcke. Keine externe Installation beim Auflösen. | Acht gezielte Prüffälle: verlustfreier Transport, Drehung, unveränderliche Raster/Metadaten, deterministische Identität, geänderte Eingaben, Maßnahmen, Materialverweise und widersprüchliche Katalogstände. Feldparität folgt in O03; thermische/meteo-Normalisierung ist hier nicht implementiert. |
| HG-O03 | Synthetische Transportparität geprüft; reale Fallparität offen | `referenzvergleich` und `referenz_vergleichen.py`: alle Feldnamen, Formen, Datentypen, Masken und Werte vergleichen; Toleranzen nur explizit. | Zwölf Tests gemeinsam mit O02 bestanden. Vorhandene Prüffälle mit Parameterkrone sowie gedrehten Paket-/Gebäudeschichten exakt gleich; absichtliche Fehler werden erkannt. Derselbe Adapter wird zweimal verwendet: keine unabhängige Modellvalidierung. Reale Static-Driver-Parität folgt in O08. |
| HG-O04 | erledigt; N01 behoben | 29 Tiefenbeschriftungen in Generator und vorhandenem Web-Parameterabzug korrigiert: kumuliert 0,01 / 0,03 / 0,07 / 0,13 / 0,27 / 0,53 / 1,07 / 2,93 m. | Zwei Tests gegen das belegte Bodengitter und alle angezeigten Schichten bestanden. Vorher/Nachher-Prüfung: sämtliche übrigen Cachewerte unverändert. Keine Änderung des Rechengitters oder thermischer Modelleingaben. Der alte N01 im Materialbericht ist als historischer Erstbefund gekennzeichnet. |
| HG-O05 | Code korrigiert; N02 behoben, realer Rasterizerlauf nicht ausgeführt | OpenData-Rasterizer lädt Materialnamen und Codes aus dem vorhandenen Kernkatalog. Die zwölf bisherigen Codes bleiben gleich; fünf weitere Namen sind verfügbar. | Zwei gezielte Tests für alle 17 Namen, feste bisherige Codes und neue Codes 13–17 bestanden. Keine QGIS-/Rasterdatei verändert; keine Aussage über bereits kartierte Zellen. Der Extraktor erkennt die Katalogableitung statisch, ohne den schreibenden Rasterizer zu importieren. |
| HG-O06 | für die Rechenbasis erledigt (21.11.) | Ungeklärte Pflanzenprofile, Variantenwahl und fehlende KC_Klasse für PLANT/– behandeln. | In den KAM-Paketen sind alle Pflanzen zugeordnet (PALM-Vegetationstyp nach Festlegung 12.11., Emissivität nach PALM, `–` als `–`); `–` kommt in keinem Paket vor. Im allgemeinen Materialbestand bleibt `–` ohne KC_Klasse gemeldet, ohne Wirkung auf Rechnungen. |
| HG-O07 | für die Rechenbasis erledigt (21.11.) | Wissenschaftliche Originalbelege gezielt für tatsächlich eingesetzte Eigenschaften prüfen. | Für jede in den KAM-Paketen eingesetzte Eigenschaft festgehalten: PALM-Vorgabe, Literatur mit Schlüssel, Festlegung des Projektleiters oder Modellaufbau; 0 ungeklärt (`scripts/paket_herkunft_pruefen.py`, Tabelle oben). Für den allgemeinen Materialbestand nicht wiederholt. |
| HG-O08 | Archivvergleich erledigt; Paket-/Resolver-Fallvergleich offen | Drei freigegebene INPUT-Static-Driver mit je 40 Feldern paarweise geprüft; genaue Ergebnisse und Herkunft im JSON-Bericht. Metadaten: 312 × 384 Zellen, Gelände 0–4 m, Drehung 74,22694688786993°. | Noch kein vollständiger Abgleich des eingefrorenen Liebig-Pakets gegen den realen Fall inklusive Puffer/Anpassungen. Vollständiges Rasterladen wurde als nicht von der Metadatenfreigabe gedeckt automatisch abgelehnt; zusätzliche Raster- und palm_csd-Freigaben sind angefragt. Keine Ausgaben oder Prozesse geprüft. |
| HG-O09 | später; nicht entschieden | Anschluss eines weiteren Modells bzw. ultraleichten Kerns auf Basis des Referenzzustands abgrenzen. | Benötigte Prozesse, zulässige Reduktionen und ein prüfbarer Laufzeit-/Gütevergleich festgelegt sind. |
| HG-O10 | erledigt (21.11.) | Fehlende Verweisziele. | Die drei Ziele vom 18.11. werden nicht mehr gemeldet; die zuletzt fehlende `docs/palm/granit-fahrbahn.md` (Festlegung 17.11.) aus dem Arbeitsstand übernommen. `scripts/pruefe_dokumentation.py` meldet keine fehlenden Ziele. |

Die damalige Arbeitsweise sah einen eigenen geprüften Commit je
Umsetzungsschritt mit Beschreibung, Prüfumfang und verbleibenden Grenzen vor.
Die damalige Freigabe für den Laufvergleich umfasste ausschließlich lesend
die benannten Liebig-Paketdaten und JOBS-Eingaben; keine Änderung, keinen
Neustart und keinen Abbruch bestehender Simulationen. Daraus entsteht kein
heutiger Auftrag zur Wiederaufnahme dieses historischen Vergleichs.
