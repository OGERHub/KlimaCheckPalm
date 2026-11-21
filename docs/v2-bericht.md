# KlimaCheck V2: Homogenisierung, Korrekturen und Arbeitsstand

Stand: 18.11.2026. Gesicherte Ausgangsstände: `5064e52` vor Einführung des
gemeinsamen Materialbestands und `26acce9` mit Materialbestand und sieben
Korrekturen. Dieser Bericht trennt implementierte Änderungen, geprüfte
Übereinstimmung und noch offene Nachweise. Die Kennungen bleiben bei
Fortschreibungen erhalten.

Fortsetzungsabgleich 19.11.2026: Dies ist der V2-Teilbericht, kein vollständiger
Status des inzwischen erweiterten Web-/Dienst-Arbeitsbaums. Aktueller Einstieg
und Reihenfolge stehen in [STATE](../STATE.md#fortsetzung-ab-19112026).
Der zusätzliche synthetische [Exportvergleich](referenz-exportpruefung.md) ist
durchgeführt; er schließt den realen Paket-/Resolver-Fallvergleich O03/O08 nicht ab.

## Gesicherte Umsetzungsschritte

| Commit | Schritt und Grenze |
| --- | --- |
| `26acce9` | Materialbestand und Korrekturen V2-K01–K07. |
| `25a446d` | V2-Bericht mit quantifiziertem Katalogvergleich und offenen Abnahmekriterien. |
| `90707f7` | Referenzvertrag 0.1; Standort und nachgelagerte Fallstufe getrennt. |
| `d637202` | Unveränderlicher Standort-Resolver, zunächst acht gezielte Tests. |
| `2198aae` | Feldweiser Parallelvergleich; gemeinsam zwölf Referenztests. |
| `6540394` | Testisolierung nach Vorfall V2-T01; zwölf Tests unter externer Zugriffssperre erneut bestanden. |
| `68859b7` | N01: 29 Tiefenbeschriftungen korrigiert; keine anderen Cachewerte geändert. |
| `c680191` | N02: alle 17 Materialcodes aus Kernkatalog, bestehende Codes erhalten. |
| `1c5c23f` | Drei reale INPUT-Static-Driver untereinander verglichen; Paket-/Resolver-Fallparität weiterhin offen. |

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

Der versionierte Bestand enthält keine ENVI-met-Datenbankwerte mehr. Die 734 `envimet:*`- und daraus
abgeleiteten Legacy-Einträge, ENVI-met-Regeln und -Quellen stehen im lokalen Teil
`<KC_DATEN>/gemeinsam/envimet/materialdatenbank_envimet.json`; `klimacheck_core.materialbestand.laden(lokal=True)`
führt beide Teile nur zum Nachvollzug zusammen. Belegte Projektwerte (Literatur aus `literatur.bib` oder
PALM) stehen als flache Einträge `material:`, `aufbau:`, `boden:`, `pflanze_1d:` im offenen Teil, mit
Projekten und Liste als Herkunft. Ein Test prüft, dass der offene Teil, der Bericht und das Repository
(außer dem eingefrorenen `legacy/`) keine ENVI-met-Einträge, -Datenbanken oder -Bildschirmfotos enthalten.

## Erledigte Korrekturen

Alle folgenden Punkte sind in `26acce9` enthalten. Die ausführlichen Einzelwerte,
Quellenangaben und offenen Normalisierungen stehen im
[Materialbericht](materialdatenbank.md#aufbereitung-und-freigegebene-fixliste).

| Kennung | Status | Änderung und Grund | Tatsächlicher Nachweis / verbleibende Grenze |
| --- | --- | --- | --- |
| V2-K01 | erledigt | Zehn hydraulische Vorwerte von fälschlich unverändert als m/s geführten Angaben aus 10⁻⁶ m/s berichtigt. Originalzahlen bleiben erhalten. | Umrechnung, Vorwerthistorie und Wiederholbarkeit getestet; aktuelle Projektwerte werden dadurch nicht ersetzt. |
| V2-K02 | erledigt | ENVI-met-Schichten erhalten getrennte Belege für Materialreferenz und Dicke; obere Tiefe wird als Summe vorheriger Dicken dokumentiert. | Unterschiedliche Quellenzeilen für Material und Dicke sowie die Summenbildung getestet. Keine neue bauliche Schichtung geschätzt. |
| V2-K03 | erledigt mit ausgewiesenen Lücken | Zweite PLANT3D/0000PA-Variante mit sechs eindeutig übersetzbaren Eigenschaften normalisiert; keine automatische Variantenwahl. | Höhe, Albedo und Verzicht auf nicht eindeutig übersetzbare Profile getestet. LAD-, RAD- und Saisonprofil bleiben offen. |
| V2-K04 | Register erledigt; Literaturprüfung offen | Prüfstatus je Eigenschaft/Rohparameter und vorhandene Quellenangaben erfasst. | Keine neue unabhängige Volltextprüfung; weder Verfügbarkeit noch fachliche Richtigkeit aller zitierten Originalbelege nachgewiesen. |
| V2-K05 | Kennzeichnung erledigt; Datenlücken offen | Nullwerte und nicht normalisierte Originalfelder erhalten Gründe. Schicht-/Modellparameterdefinitionen ohne eigene Stoffeigenschaften bleiben erhalten. | Keine vollständig inhaltsleeren Definitionen im untersuchten Ausgangsbestand gefunden. Keine Ersatzwerte ergänzt; der fehlende Nachweis wird nicht zum positiven Befund. |
| V2-K06 | erledigt im angegebenen Prüfumfang | Gezielte Regressionstests und Schema 0.2 ergänzt. | 20 Tests und vollständige Draft-2020-12-Schemaprüfung bestanden. Syntax, Einrückung und Whitespace geprüft; Ruff/Flake8/Pyflakes/Pylint nicht installiert. Keine empirische Modellvalidierung. |
| V2-K07 | erledigt | Datenbank und Bericht aus gespeicherten Rohangaben gemeinsam neu erzeugt; Aufbereitung getrennt von ursprünglicher Extraktion belegt. | Eingangsbestand und Extraktor mit SHA-256 erfasst. In diesem Korrekturschritt keine erneuten externen Quellenzugriffe und keine Modellläufe. |

Codebelege: [Aufbereitung:786](../scripts/materialdatenbank_extrahieren.py#L786),
[Konsistenzprüfung:751](../scripts/materialdatenbank_extrahieren.py#L751),
[Berichtsregister:957](../scripts/materialdatenbank_extrahieren.py#L957),
[Tests](../core/tests/test_materialdatenbank.py),
[Schema](../spec/materialdatenbank.schema.json). Die Prüfergebnisse sind außerdem
in [STATE.md](../STATE.md) festgehalten.

## Erste Einschätzung gegenüber den aktuellen Läufen

**Im bisherigen Commit ist kein produktiver Physikwechsel implementiert.**
Die neue Datenbank wird noch nicht durch die produktiven Modellpfade geladen.
Das ist von der Frage zu trennen, ob ein später aus ihr aufgelöster Fall dieselben
Eingaben wie ein bestimmter vorhandener Lauf erhält.

### Bereits geprüft am 18.11.2026

| Vergleich | Ergebnis | Aussagegrenze |
| --- | --- | --- |
| `5064e52` gegen `26acce9`: produktiver Treiber, Standortleser, Baumadapter, ENVI-met-Parameter-/Standortadapter, Fallbau und Webmodule | Keine Änderungen in diesen Pfaden. | Kein Beleg für die verwendete Codeversion oder Konfiguration eines konkreten laufenden Prozesses. |
| 17 v2-Katalogoberflächen gegen den bisherigen Web-Parameterabzug `materialien_palm.json`: jeweils Albedo, Emissivität und z0 | 51 von 51 Wertevergleichen gleich; maximale absolute Differenz 0 für jedes der drei Felder. Alle 17 Namen vorhanden. | Vergleich von Referenzvorgaben; kein Vergleich mit Paketüberschreibungen, Zellfeldern oder PALM-Ausgaben. |
| Zehn berichtigte hydraulische Vorwerte | Der Skalierungsfehler betrifft die gespeicherte Herkunftshistorie; spätere Projektangaben hatten die aktuellen Werte bereits ersetzt. | Keine nachgewiesene Änderung der aktuell verwendeten Bodenhydraulik eines realen Falls. |

Reproduzierbare Befehle im Repository:

```bash
git diff 5064e52 26acce9 -- core/klimacheck_core/palm_treiber.py core/klimacheck_core/standort.py core/klimacheck_core/palm_baum.py site/gemeinsam/scripts/envimet_parameter.py site/gemeinsam/scripts/envimet_standort.py validation/palm/les_tag/fall_bauen.py web/klimacheck_web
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
als PALM-Klassen übernommen; 1D-Pflanzen und Begrünungen werden nach eigenen
Adapterregeln reduziert; die wirksame Zelloptik kann von der isolierten Profiloptik
abweichen. Siehe [Nutzungsabgleich R01–R03](materialdatenbank.md#konsistenz-der-aktuellen-nutzung).
Diese Unterschiede sind Bestandsverhalten, keine nachgewiesenen neuen Laufänderungen
durch den v2-Commit.

### Ergänzung: tatsächlich gelesene Liebig-Static-Driver

Am 18.11.2026 wurden ausschließlich lesend drei freigegebene INPUT-Dateien
verglichen. Reproduzierbarer Einzelbefund mit SHA-256 jeder Datei, allen
Feldnamen, Formen, Datentypen, Masken, gültigen Wertanzahlen und Maximaldifferenzen:
[v2-liebig-static-vergleich.json](v2-liebig-static-vergleich.json).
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

Prüfkorrektur V2-T01: Die ersten Referenztests importierten
`test_paket_materialien.py`. Dessen `skipUnless(palm_baum.verfuegbar())`
ruft schon beim Import eine externe Verfügbarkeitsprüfung auf. Dadurch wurde
vor Freigabe des zusätzlichen palm_csd-Zugriffs ein unzulässiger indirekter
Zugriff versucht; tatsächlich gelesene externe Dateien wurden dabei nicht
protokolliert. Die neuen Tests verwenden stattdessen isolierte synthetische
Standorte aus `core/tests/referenz_prueffaelle.py`. Die Wiederholungsprüfung
sperrt externe palm_csd-Importe und Dateizugriffe ausdrücklich.

| Kennung | Status | Was und warum | Erledigt, wenn … |
| --- | --- | --- | --- |
| V2-O01 | Vertrag 0.1 erstellt und gegen Bestandscode geprüft | [Referenzvertrag](../spec/referenzzustand.md): Standort nach Maßnahmen, Raum-/Höhenbezug, Herkunft, fehlende Laufblöcke und konkrete Adapterreihenfolge. Vollständiger thermischer/meteorologischer Laufzustand bleibt spätere Stufe. | Vertrag enthält Bedeutung und Abnahmegrenzen; Implementierung und Feldparität folgen in O02/O03. |
| V2-O02 | Standortstufe 0.1 implementiert; vollständiger Laufzustand weiterhin offen | `referenzzustand.aufloesen` friert alle Standortfelder nach bestehenden Maßnahmenregeln ein, hält verwendete Katalog-/Paketdefinitionen und Quellen getrennt und markiert fehlende Laufblöcke. Keine externe Installation beim Auflösen. | Acht gezielte Prüffälle: verlustfreier Transport, Drehung, unveränderliche Raster/Metadaten, deterministische Identität, geänderte Eingaben, Maßnahmen, Materialverweise und widersprüchliche Katalogstände. Feldparität folgt in O03; thermische/meteo-Normalisierung ist hier nicht implementiert. |
| V2-O03 | Synthetische Transportparität geprüft; reale Fallparität offen | `referenzvergleich` und `referenz_vergleichen.py`: alle Feldnamen, Formen, Datentypen, Masken und Werte vergleichen; Toleranzen nur explizit. | Zwölf Tests gemeinsam mit O02 bestanden. Vorhandene Prüffälle mit Parameterkrone sowie gedrehten Paket-/Gebäudeschichten exakt gleich; absichtliche Fehler werden erkannt. Derselbe Adapter wird zweimal verwendet: keine unabhängige Modellvalidierung. Reale Static-Driver-Parität folgt in O08. |
| V2-O04 | erledigt; N01 behoben | 29 Tiefenbeschriftungen in Generator und vorhandenem Web-Parameterabzug korrigiert: kumuliert 0,01 / 0,03 / 0,07 / 0,13 / 0,27 / 0,53 / 1,07 / 2,93 m. | Zwei Tests gegen das belegte Bodengitter und alle angezeigten Schichten bestanden. Vorher/Nachher-Prüfung: sämtliche übrigen Cachewerte unverändert. Keine Änderung des Rechengitters oder thermischer Modelleingaben. Der alte N01 im Materialbericht ist als historischer Erstbefund gekennzeichnet. |
| V2-O05 | Code korrigiert; N02 behoben, realer Rasterizerlauf nicht ausgeführt | OpenData-Rasterizer lädt Materialnamen und Codes aus dem vorhandenen Kernkatalog. Die zwölf bisherigen Codes bleiben gleich; fünf weitere Namen sind verfügbar. | Zwei gezielte Tests für alle 17 Namen, feste bisherige Codes und neue Codes 13–17 bestanden. Keine QGIS-/Rasterdatei verändert; keine Aussage über bereits kartierte Zellen. Der Extraktor erkennt die Katalogableitung statisch, ohne den schreibenden Rasterizer zu importieren. |
| V2-O06 | offen | Ungeklärte Pflanzenprofile, Variantenwahl und fehlende KC_Klasse für PLANT/– behandeln. | Quellen-/Projektentscheidung liegt vor oder die konkrete Nichtauflösbarkeit wird weiterhin gemeldet; keine ungeprüfte Standardwahl. |
| V2-O07 | offen | Wissenschaftliche Originalbelege gezielt für tatsächlich eingesetzte Eigenschaften prüfen. | Je Eigenschaft ist festgehalten: geprüfte Originalstelle, reine Modellvorgabe, Annahme, nicht geprüft oder Quelle nicht verfügbar. Das Register allein erfüllt dieses Kriterium nicht. |
| V2-O08 | Archivvergleich erledigt; Paket-/Resolver-Fallvergleich offen | Drei freigegebene INPUT-Static-Driver mit je 40 Feldern paarweise geprüft; genaue Ergebnisse und Herkunft im JSON-Bericht. Metadaten: 312 × 384 Zellen, Gelände 0–4 m, Drehung 74,22694688786993°. | Noch kein vollständiger Abgleich des eingefrorenen Liebig-Pakets gegen den realen Fall inklusive Puffer/Anpassungen. Vollständiges Rasterladen wurde als nicht von der Metadatenfreigabe gedeckt automatisch abgelehnt; zusätzliche Raster- und palm_csd-Freigaben sind angefragt. Keine Ausgaben oder Prozesse geprüft. |
| V2-O09 | später; nicht entschieden | Anschluss eines weiteren Modells bzw. ultraleichten Kerns auf Basis des Referenzzustands abgrenzen. | Benötigte Prozesse, zulässige Reduktionen und ein prüfbarer Laufzeit-/Gütevergleich festgelegt sind. |
| V2-O10 | offen; Dokumentationsbestand | Drei bestehende fehlende Verweisziele (Liebigstrasse_Literatur.bib und zwei Entwicklungsgrafiken). | Originalziele verfügbar oder Verweise anhand des tatsächlich vorhandenen Bestands korrigiert sind; keine Ersatzquellen erfinden. |

Jeder Umsetzungsschritt erhält einen eigenen geprüften Commit mit Beschreibung,
Prüfumfang und verbleibenden Grenzen. Die Freigabe für den späteren Laufvergleich
umfasst ausschließlich lesend die benannten Liebig-Paketdaten und JOBS-Eingaben;
keine Änderung, kein Neustart und kein Abbruch bestehender Simulationen.
